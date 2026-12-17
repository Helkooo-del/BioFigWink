"""Trace a graphical abstract from article and controls to editable objects.

The graph comes from reading the paper. A caption match verifies provenance,
never the direction of a scientific effect. No network or external assets.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import struct
import sys
import zlib
import textwrap
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1] / "references" / "ga-review"
CASES = ("exercise", "retina", "fgf21", "sleep", "p62", "auxin")
NS = "{http://www.w3.org/2000/svg}"
KINDS = {
    "comparison": "align without an arrowhead",
    "detail": "use unheaded leaders to locate the enlargement",
    "association": "use a dashed unheaded line",
    "transfer": "identify the material and the recipient",
    "sequence": "show chronological order only",
    "intervention": "show a controlled perturbation",
    "rescue": "show the matched impaired state and restoration",
    "causal": "require a controlled test and a stated mechanistic basis",
}
PATTERNS = {
    "comparison": "Align states on a common scale. Keep the decisive control. Omit repeated anatomy labels.",
    "detail": "Pair an identifiable parent object with its enlarged feature. Keep orientation. Omit unrelated anatomy.",
    "scene": "Keep the site of action and its immediate consequence. Move assay logistics outside the scene.",
    "sequence": "Connect necessary steps in reading order. Drop intermediate assays that do not change the inference.",
    "branches": "Identify the shared starting point. Keep each outcome on its own branch. Never join parallel readouts with a causal arrow.",
}


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def discover(query, pattern=None, limit=5):
    """Find compositional precedents. Terms from text are distinct from visual cues."""
    if pattern is not None and pattern not in PATTERNS:
        raise ValueError("Unknown composition")
    terms = set(re.findall(r"[\w-]+", query.casefold()))
    hits = []
    with (ROOT / "index.csv").open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            if pattern and pattern != row["pattern"]:
                continue
            cues = set(row["centre"].casefold().split())
            match = terms.intersection(cues | set(row["shared_terms"].casefold().split()))
            if terms and not match:
                continue
            hits.append((len(match) + len(cues & match), {
                **row, "matched": sorted(match), "adapt": PATTERNS[row["pattern"]],
                "arrows": "Consult the case graph" if row["review"] == "case" else "Unresolved. Check the paper before assigning direction.",
            }))
    return [x[1] for x in sorted(hits, key=lambda x: -x[0])[:max(0, limit)]]


def _article(raw):
    if raw.lstrip().startswith((b"[", b"{")):
        doc = json.loads(raw)
        entry = (doc[0] if isinstance(doc, list) else doc)["documents"][0]
        passages = entry["passages"]
        doi = passages[0]["infons"]["article-id_doi"]
        captions = {}
        for p in passages:
            meta = p["infons"]
            if meta.get("section_type") == "FIG" and "id" in meta:
                key = meta["id"]
                captions[key] = captions.get(key, "") + " " + p["text"]
        return str(entry["id"]).removeprefix("PMC"), doi, captions
    doc = ET.fromstring(raw)
    ids = {i.get("pub-id-type"): i.text or "" for i in doc.findall("./front/article-meta/article-id")}
    pmc = ids.get("pmcid") or ids.get("pmc") or ids.get("pmcaid", "")
    captions = {i.get("id"): " ".join(i.find("caption").itertext())
                for i in doc.iter("fig") if i.find("caption") is not None}
    return pmc.removeprefix("PMC"), ids["doi"], captions


def _assert(ok, message):
    if not ok:
        raise ValueError(message)


def _required(record, names):
    _assert(isinstance(record, dict), "Expected object")
    for field in names.split():
        value = record.get(field)
        _assert(isinstance(value, str) and value.strip() and
                not re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", value), f"Missing or invalid {field}")


def _marks():
    return {node.get("id"): node for node in ET.parse(ROOT / "marks.svg").getroot().findall(NS + "g")}


def validate(story, xml=None):
    """Reject malformed evidence or stale references. Return the tested boundaries."""
    _required(story, "id pmc doi claim question methods scope omit")
    _assert(re.fullmatch(r"[A-Za-z][\w-]{0,49}", story["id"]), "Invalid story id")
    _assert(re.fullmatch(r"[0-9]+", story["pmc"]) and
            re.fullmatch(r"10\.\d{4,9}/\S+", story["doi"]), "Expected numeric PMC and DOI")
    items, links = story.get("nodes"), story.get("links")
    _assert(isinstance(items, list) and 2 <= len(items) <= 8, "Choose 2–8 evidence nodes")
    _assert(isinstance(links, list) and 1 <= len(links) <= 12, "Choose 1–12 links")
    nodes, marks = {}, _marks()
    for n in items:
        _required(n, "id mark label system finding figure anchor control")
        key = n["id"]
        _assert(re.fullmatch(r"[A-Za-z][\w-]{0,49}", key) and key not in nodes, "Duplicate or invalid node")
        _assert(n["mark"] in marks, "Unknown mark. Draw a custom object for this system.")
        _assert(len(n["anchor"].strip()) >= 3, "Caption anchor too short")
        nodes[key] = n
    pairs = set()
    reachable = {next(iter(nodes))}
    for link in links:
        _required(link, "start end kind label basis")
        start, end, kind = (link[k] for k in ("start", "end", "kind"))
        _assert(start in nodes and end in nodes and start != end, "Invalid endpoints")
        _assert((start, end) not in pairs and (end, start) not in pairs, "Repeated or reversed link")
        _assert(kind in KINDS and link["basis"] in (start, end), "Unbound relation")
        pairs.add((start, end))
        _assert(list(nodes).index(start) < list(nodes).index(end), "Reverse the node order or review direction")
        if kind in ("intervention", "causal", "rescue"):
            _assert(nodes[end]["control"].strip().lower() not in {"none", "na", "n/a", "unknown", "-", "missing"},
                    "A controlled comparison is required")
            _assert(link["basis"] == end, "Use the controlled outcome as evidence")
        if kind == "causal":
            _required(link, "mechanism perturbation")
            _assert(nodes[start]["system"] == nodes[end]["system"], "Causal inference crosses experimental systems")
        if kind == "rescue":
            _assert(nodes[start]["system"] == nodes[end]["system"] and
                    any(e.get("end") == start and e.get("kind") == "intervention" for e in links if isinstance(e, dict)),
                    "Rescue requires prior disruption in the same system")
        if kind == "transfer":
            _assert(nodes[start]["system"] == nodes[end]["system"] or link.get("cross_system_protocol"),
                    "Cross-system transfer requires a protocol reference")
    for _ in nodes:
        for a, b in pairs:
            if a in reachable or b in reachable:
                reachable.update((a, b))
    _assert(len(reachable) == len(nodes), "Disconnected evidence")
    if re.search(r"\b(humans?|patients?|clinical)\b|人类|患者|临床", story["claim"], re.I):
        _assert(any(re.search(r"\b(humans?|patients?|clinical)\b|人类|患者|临床", n["system"], re.I) for n in items),
                "Human claim without human evidence")
    checked = []
    if xml is not None:
        raw = Path(xml).read_bytes()
        pmc, doi, captions = _article(raw)
        _assert(story["pmc"] == pmc and story["doi"].lower() == doi.lower(), "Article identity mismatch")
        for n in items:
            caption = " ".join(captions.get(n["figure"], "").casefold().split())
            _assert(n["anchor"].casefold() in caption, "Missing caption anchor " + n["id"])
            checked.append(n["id"])
        _assert(not story.get("source_sha256") or hashlib.sha256(raw).hexdigest() == story["source_sha256"],
                "Source changed. Recheck claims and update source_sha256.")
    digest = hashlib.sha256(json.dumps(story, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    return {"story_sha256": digest, "caption_matches": checked, "article_checked": xml is not None,
            "interpretation": "Author review required for causal direction, terminology and organism scope.",
            "links": [{**link, "figure": nodes[link["basis"]]["figure"], "draw": KINDS[link["kind"]]}
                      for link in links]}


def _text(layer, x, y, value, size, width):
    lines = textwrap.wrap(value, width=width)
    _assert(len(lines) <= 2, "Shorten this label before drawing: " + value)
    for i, row in enumerate(lines):
        ET.SubElement(layer, NS+"text", x=str(x), y=str(y+i*(size+4)),
                      fill="#111111", **{"font-size":str(size), "text-anchor":"middle"}).text = row


def _draft(story, report):
    """Compose new symbolic scenes by graph depth. Require custom art for crowded graphs."""
    marks = _marks()
    nodes = story["nodes"]
    links = story["links"]
    depths = {}
    for n in nodes:
        key = n["id"]
        depths[key] = max([depths[e["start"]] + 1 for e in links
                           if e["end"] == key and e["start"] in depths] or [0])
    columns = max(depths.values()) + 1
    rows = max(list(depths.values()).count(i) for i in range(columns))
    _assert(columns <= 5 and rows <= 3 and all(depths[e["end"]] == 1+depths[e["start"]] for e in links),
            "Use a custom composition for skip links or crowded graphs")
    width, height = columns*450-130, rows*355+120
    svg = ET.Element(NS+"svg", width=str(width), height=str(height), viewBox=f"0 0 {width} {height}",
                     **{"font-family":"Arial", "data-story": report["story_sha256"]})
    svg.append(ET.parse(ROOT / "marks.svg").getroot().find(NS+"defs"))
    ET.SubElement(svg, NS+"rect", width="100%", height="100%", fill="white")
    ET.SubElement(svg, NS+"metadata", id="evidence").text = json.dumps(report, ensure_ascii=False)
    objects, edges, labels = [ET.SubElement(svg, NS+"g", id=id_) for id_ in ("objects","connections","labels")]
    _text(labels, width//2, 43, story["claim"], 30, width//24)
    positions = {}
    for n in nodes:
        name = n["id"]
        col = depths[name]
        group = [key for key in depths if depths[key] == col]
        x = 160 + col*450
        y = 240 + (group.index(name) + (rows - len(group))/2)*355
        positions[name] = x, y
        node = ET.SubElement(objects, NS+"g", id="node-"+name, transform=f"translate({x} {y})",
                             **{"data-figure": n["figure"]})
        for part in marks[n["mark"]]:
            node.append(part)
        _text(labels, x, y+132, n["label"], 24, 17)
    for i, link in enumerate(links):
        x, y = positions[link["start"]]
        u, v = positions[link["end"]]
        x, u = x+139, u-139
        kind = link["kind"]
        line = ET.SubElement(edges, NS+"g", id=f"edge-{i}", **{"data-kind":kind})
        style = {"stroke":"#344963", "stroke-width":"3"}
        if kind == "association":
            style["stroke-dasharray"] = "7 6"
        _assert(not any(e != link and e["end"] == link["end"] for e in links),
                "Converging endpoints need a custom composition")
        if kind != "comparison":
            path = f"M{x} {y}H{x+22}V{v}H{u}" if v != y else f"M{x} {y}H{u}"
            ET.SubElement(line, NS+"path", d=path, fill="none", **style)
        if kind not in ("detail", "comparison", "association"):
            ET.SubElement(line, NS+"path", d="M0 0L-15 6V-6Z", fill="#344963",
                          transform=f"translate({u} {v})")
        _text(labels, (x+u)/2+11, v-45, link["label"], 18, 10)
    return svg


def _physical_png(data):
    """Set 600 ppi on the print file. Preview dimensions are screen pixels."""
    _assert(data[:8] == b"\x89PNG\r\n\x1a\n" and data[12:16] == b"IHDR", "Invalid raster")
    ppm = round(600/0.0254)
    chunk = b"pHYs" + struct.pack(">IIB", ppm, ppm, 1)
    result = data[:33] + struct.pack(">I", 9) + chunk + struct.pack(">I", zlib.crc32(chunk))
    offset = 33
    while offset < len(data):
        length = int.from_bytes(data[offset:offset+4], "big") + 12
        if data[offset+4:offset+8] != b"pHYs":
            result += data[offset:offset+length]
        offset += length
    return result


def render(story, out, xml=None, width_mm=178):
    report = validate(story, xml)
    _assert(50 <= width_mm <= 400, "Use a physical width from 50 to 400 mm")
    name = story["id"]
    if name in CASES:
        svg = ET.parse(ROOT / (name+".svg")).getroot()
        _assert(svg.get("data-story") == report["story_sha256"], "Changed story requires new artwork and a new id")
        report["composition"] = "case"
    else:
        svg = _draft(story, report)
        report["composition"] = "draft"
    ET.register_namespace("", NS[1:-1])
    target = Path(out)
    target.mkdir(exist_ok=True, parents=True)
    width, height = map(float, svg.get("viewBox").split()[2:])
    svg.set("width", f"{width_mm}mm")
    svg.set("height", f"{width_mm*height/width:.5f}mm")
    data = ET.tostring(svg, encoding="unicode")
    outputs = {name+".svg": data.encode("utf8")}
    report["exports"] = ["svg"]
    report["width_mm"] = width_mm
    try:
        import resvg_py
    except ImportError:
        report["png"] = "Install resvg-py to inspect raster proofs"
    else:
        svg.set("width", str(int(width)))
        svg.set("height", str(int(height)))
        raster = ET.tostring(svg, encoding="unicode")
        for suffix, size in [("", round(width_mm*600/25.4)), ("-360",360)]:
            png = resvg_py.svg_to_bytes(svg_string=raster, width=size)
            outputs[name+suffix+".png"] = png if suffix else _physical_png(png)
        report["exports"].append("png")
    report["sha256"] = {k: hashlib.sha256(v).hexdigest() for k, v in outputs.items()}
    for suffix, record in [(".json", story), (".review.json", report)]:
        outputs[name+suffix] = json.dumps(record, indent=2, ensure_ascii=False).encode("utf8")
    for filename, raw in outputs.items():
        (target/filename).write_bytes(raw)
    return report


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="command", required=True)
    sub.add_parser("list")
    find = sub.add_parser("find")
    find.add_argument("query")
    find.add_argument("--pattern", choices=sorted(PATTERNS))
    for name in ("check", "render", "examples"):
        p = sub.add_parser(name)
        if name != "examples":
            p.add_argument("story")
            p.add_argument("--xml", help="JATS XML or PMC BioC JSON")
        if name != "check":
            p.add_argument("out")
            p.add_argument("--width-mm", type=float, default=178)
    args = cli.parse_args(argv)
    if args.command == "list":
        result = list(CASES)
    elif args.command == "find":
        result = discover(args.query, args.pattern)
    elif args.command == "examples":
        result = {name:render(read(ROOT/(name+".json")), args.out, width_mm=args.width_mm)["exports"] for name in CASES}
    elif args.command == "check":
        result = validate(read(args.story), args.xml)
    else:
        result = render(read(args.story), args.out, args.xml, args.width_mm)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, IndexError, TypeError, OSError, ET.ParseError) as error:
        print(f"Cannot build graphical abstract. {error}", file=sys.stderr)
        sys.exit(2)
