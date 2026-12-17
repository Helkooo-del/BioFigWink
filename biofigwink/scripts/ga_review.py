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
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1] / "references" / "ga-review"
CASES = ("exercise", "retina", "fgf21", "sleep", "p62", "auxin")
NS = "{http://www.w3.org/2000/svg}"
REFLOW = ("sucrose", "capillary")
RULES = {
    "model": "Label models as proposed. Find the experimental panel before assigning direction.",
    "structure": "Preserve interfaces and orientation. Distinguish modeled domains from measured positions.",
    "response": "Label the stimulus separately from the measured response. Check timing.",
    "genotype": "Align matched genotypes at the same scale. Verify tissue specificity and baseline.",
    "drug": "Keep the matched vehicle or mock arm. Verify treatment and comparator.",
    "rescue": "Check baseline, disruption and restoration. Identify the endpoint rescued.",
    "time": "Check time origin and duration. Only connect observations in verified order.",
    "anatomy": "Check compartment, magnification and orientation before drawing a detail.",
    "transfer": "Label donor, transferred material and recipient. Verify each separately.",
    "state": "Separate expression or clusters from functional tests. Omit inferred transitions.",
    "binding": "Check direct binding versus complex membership. Avoid a regulatory arrow.",
    "observation": "Check for observational comparisons. Keep association unheaded.",
    "variability": "Check the independent unit. Distinguish a representative image from group data.",
    "control": "Identify the matched baseline and retain it in the visual comparison.",
}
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
    traces = {row["pmc"]: row for row in read(ROOT / "checks.json")}
    with (ROOT / "index.csv").open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            if pattern and pattern != row["pattern"]:
                continue
            cues = set(row["centre"].casefold().split())
            match = terms.intersection(cues | set(row["shared_terms"].casefold().split()))
            if terms and not match:
                continue
            trace = traces[row["pmc"]]
            _assert(trace["figure"] == row["anchor"], "Stale evidence trace")
            checks = [{**q, "verify": RULES[q["cue"]]} for q in trace["checks"]]
            hits.append((len(match) + len(cues & match), {
                **row, "checks": checks, "matched": sorted(match), "adapt": PATTERNS[row["pattern"]],
                "arrows": "Consult the case graph" if row["review"] in ("case", "scene") else "Unresolved. Check the paper before assigning direction.",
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
    return {node.get("id"): node for filename in ("marks.svg", "scenes.svg")
            for node in ET.parse(ROOT / filename).getroot().findall(NS + "g")}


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


def _measure(text, size, bold):
    """Width in viewBox units. Use conservative advances when Arial is absent."""
    try:
        from PIL import ImageFont
        face = ImageFont.truetype("arialbd.ttf" if bold else "arial.ttf", size)
        return max(face.getlength(text), face.getbbox(text)[2], size * sum(ord(c)>255 for c in text))
    except (ImportError, OSError, AttributeError):
        return size * sum(1 if c in "WwMm@" or ord(c) > 255 else
                          .34 if c in " ilI.,'" else .78 if c.isupper() else .58 for c in text)


def _reserve(boxes, name, rect, size):
    x, y, u, v = rect
    _assert(0 <= x < u <= size[0] and 0 <= y < v <= size[1], "Out of bounds " + name)
    for key, (a, b, c, d) in boxes.items():
        _assert(max(x, a) >= min(u, c) or max(y, b) >= min(v, d),
                f"Overlap between {key} and {name}. Recompose the scene.")
    boxes[name] = rect


def _draft(story, report, width_mm):
    """Use tree topology for routing and evidence type for the visible relationship."""
    nodes, links = story["nodes"], story["links"]
    depths = {}
    for n in nodes:
        key = n["id"]
        parents = [e["start"] for e in links if e["end"] == key]
        _assert(len(parents) < 2, "Converging endpoints need a custom composition")
        depths[key] = depths[parents[0]] + 1 if parents else 0
    columns = max(depths.values()) + 1
    rows = max(list(depths.values()).count(i) for i in range(columns))
    _assert(columns <= 5 and rows <= 3, "Use a custom composition for crowded graphs")
    kinds = {e["kind"] for e in links}
    layout = ("branches" if rows > 1 else "detail" if "detail" in kinds else
              "comparison" if "comparison" in kinds else
              "scene" if columns == 2 and not kinds & {"sequence", "transfer"} else "sequence")
    matches = discover(" ".join(n["mark"].replace("-", " ") + " " + n["label"] for n in nodes), layout)
    report["layout"] = layout
    report["guidance"] = PATTERNS[layout]
    report["precedents"] = [h["pmc"] for h in matches if h["pmc"] != story["pmc"]][:3]
    span = 465 if layout != "comparison" else 411
    width, height = 320 + span*(columns-1), 438 + (rows-1)*320
    size, boxes = (width, height), {}
    svg = ET.Element(NS+"svg", viewBox=f"0 0 {width} {height}",
                     **{"font-family":"Arial, sans-serif", "data-story": report["story_sha256"]})
    defs = ET.SubElement(svg, NS+"defs")
    for asset in ("marks.svg", "scenes.svg"):
        defs.extend(ET.parse(ROOT / asset).getroot().find(NS+"defs"))
    ET.SubElement(svg, NS+"rect", width="100%", height="100%", fill="white")
    objects, edges, labels = [ET.SubElement(svg, NS+"g", id=id_) for id_ in ("objects","connections","labels")]

    def text(key, x, y, value, point, available, bold=False):
        words = value.split()
        _assert(len(words) <= 24, "Shorten the label " + key)
        choices = [[value]] + [[" ".join(words[:i]), " ".join(words[i:])] for i in range(1, len(words))]
        scores = [(max(_measure(row, point, bold) for row in lines), lines) for lines in choices]
        length, lines = scores[0] if scores[0][0] <= available else min(scores)
        _assert(length <= available, "Shorten the label " + key)
        half = length/2 + 4
        _reserve(boxes, key, (x-half, y-point, x+half, y+point*.3+(point+4)*(len(lines)-1)), size)
        group = ET.SubElement(labels, NS+"g", id=key)
        for i, row in enumerate(lines):
            ET.SubElement(group, NS+"text", x=str(x), y=str(y+i*(point+4)), fill="#111111",
                          **{"font-weight":"bold" if bold else "normal", "font-size":str(point),
                             "text-anchor":"middle"}).text = row

    text("claim", width/2, 42, story["claim"], 31, width-30, True)
    marks, positions = _marks(), {}
    for n in nodes:
        name = n["id"]
        col = depths[name]
        group = [key for key in depths if depths[key] == col]
        x = 160 + col*span
        y = 225 + (group.index(name)+(rows-len(group))/2)*320
        positions[name] = x, y
        _reserve(boxes, "node-"+name, (x-141,y-103,x+141,y+103), size)
        node = ET.SubElement(objects, NS+"g", id="node-"+name, transform=f"translate({x} {y})",
                             **{"data-figure":n["figure"], "data-mark": n["mark"]})
        ET.SubElement(node, NS+"title").text = n["finding"]
        mark = marks[n["mark"]]
        artwork = ET.SubElement(node, NS+"g", {k:v for k,v in mark.attrib.items() if k != "id"})
        artwork.extend(mark)
        text("label-"+name, x, y+145, n["label"], 26, 296, True)
    for i, e in enumerate(links):
        x, y = positions[e["start"]]
        u, v = positions[e["end"]]
        x, u = x+150, u-150
        kind, key = e["kind"], f"edge-{i}"
        line = ET.SubElement(edges, NS+"g", id=key, **{"data-kind":kind,"data-basis":e["basis"]})
        style = {"stroke":"#344963", "stroke-width":"3", "fill":"none"}
        if kind == "association":
            style["stroke-dasharray"] = "7 6"
        siblings = [edge for edge in links if edge["start"] == e["start"]]
        if len(siblings) > 1:
            _assert(len({edge["kind"] for edge in siblings}) == 1,
                    "Mixed relation styles need separate connector routes")
        bend = 34 if v != y or len(siblings)>1 else 0
        if kind != "comparison":
            clearance = 36 if kind == "detail" and not bend else 9
            _reserve(boxes, key, (x+bend, v-clearance, u+2, v+clearance), size)
            if bend:
                # Parallel outcomes share one trunk. The text and arrowheads stay outside it.
                trunk = "trunk-"+e["start"]
                old = boxes.pop(trunk,(x-2,y-2,x+bend,v+2))
                _reserve(boxes, trunk, (x-2,min(y-2,v-2,old[1]),x+bend,max(y+2,v+2,old[3])), size)
            path = f"M{x} {y}H{x+bend}V{v}H{u}" if bend else f"M{x} {y}H{u}"
            if kind == "detail" and not bend:
                for d in (-1,1):
                    ET.SubElement(line, NS+"path", d=f"M{x} {y+9*d}L{u} {v+34*d}", **style)
            else:
                ET.SubElement(line, NS+"path", d=path, **style)
        if kind not in ("detail","comparison","association"):
            ET.SubElement(line, NS+"path", d="M0 0L-15 6V-6Z", fill="#344963", transform=f"translate({u} {v})")
        offset = {"comparison":0, "detail":82}.get(kind, 51)
        if kind == "comparison" and rows == 1:
            # Place the comparison result with its state, not halfway between two alternatives.
            _assert(_measure(e["label"], 22, False) <= 290, "Shorten the comparison label")
            text("relation-"+str(i), u+150, v-115, e["label"], 22, 290)
        else:
            text("relation-"+str(i), (x+u+bend)/2, v-offset, e["label"], 22, u-x-bend-10)
    point = round(22 * width_mm/25.4 * 72/width, 2)
    _assert(point >= 5, "Labels under 5 pt. Increase width or simplify this story.")
    report["geometry"] = {"bounds":boxes,"min_type_pt":point, "viewBox":size,
                          "review":"Check final font substitution, anatomy and relation semantics in the proof."}
    ET.SubElement(svg, NS+"metadata", id="evidence").text = json.dumps(
        {"record":story,"review":report},ensure_ascii=False)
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


def composition_review(story,layout,aspect):
    """Compare with the same narrative structure. Numerical envelopes are advisory."""
    import statistics
    all_rows=read(ROOT/"composition.json")
    own=next((r for r in all_rows if r["pmc"]==story.get("pmc")),None)
    layout=layout or (own or {}).get("layout")
    refs=[r for r in all_rows if r["layout"]==layout and r!=own]
    if len(refs)<4:
        return dict(peers=len(refs),review="Use a custom layout and check controls independently.")
    def envelope(key):
        return statistics.quantiles([r[key] for r in refs],n=4,method='inclusive')
    band=envelope('aspect')
    terms=set(re.findall(r"[a-z0-9]+",story.get("claim","").lower()))
    near=sorted(refs,key=lambda r:(-len(terms.intersection(r["centre"].lower().split())),abs(aspect-r["aspect"])))
    return dict(layout=layout,peers=len(refs),aspect=aspect,aspect_quartiles=band,ink_quartiles=envelope("ink"),
                saturation_quartiles=envelope("saturation"),examples=near[:3],
                recheck="Inspect whitespace and label density at 360 px" if not band[0]<=aspect<=band[-1] else "Check principal comparison without a title",
                limit="Composition only. Do not transfer mechanisms, direction of effect or numerical results.")

def render(story, out, xml=None, width_mm=178):
    report = validate(story, xml)
    _assert(50 <= width_mm <= 400, "Use a physical width from 50 to 400 mm")
    name = story["id"]
    if name in CASES:
        svg = ET.parse(ROOT / (name+".svg")).getroot()
        _assert(svg.get("data-story") == report["story_sha256"], "Changed story requires new artwork and a new id")
        report["composition"] = "case"
    else:
        svg = _draft(story, report, width_mm)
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
    report["composition_review"] = composition_review(story,report.get("layout"),width/height)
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


def audit_traces(source_dir):
    """Replay indexed literal anchors against hash-pinned, local JATS snapshots."""
    rows = discover("", limit=100000)
    seen = set()
    checks = 0
    for row in rows:
        pmc, figure = row["pmc"], row["anchor"]
        _assert(pmc not in seen, "Duplicate article in index")
        seen.add(pmc)
        raw = (Path(source_dir) / (pmc+".xml")).read_bytes()
        _assert(hashlib.sha256(raw).hexdigest() == row["xml_sha256"], "Changed snapshot "+pmc)
        root = ET.fromstring(raw)

        def content(elem):
            return " ".join("".join(elem.itertext()).split())

        panels = {f.get("id"):content(f.find("caption")) for f in root.iter("fig")
                  if f.get("id") and f.find("caption") is not None}
        refs = [content(p) for p in root.findall("./body//p")
                if any(figure in x.get("rid","").split() for x in p.iter("xref"))]
        methods = [content(section) for section in root.iter("sec") if section.find("title") is not None
                   and "method" in content(section.find("title")).lower()]
        _assert(figure in panels and refs and row["checks"], "Missing evidence for "+pmc)
        for check in row["checks"]:
            _assert(check["caption"] in panels[figure] and all(f in panels for f in check["also"]),
                    "Caption mismatch in "+pmc)
            for key, corpus in (("referring_text",refs),("methods",methods)):
                if check[key]:
                    _assert(any(check[key] in entry for entry in corpus), "Missing "+key+" cue in "+pmc)
            checks += 1
    return {"articles":len(seen),"caption_cues":checks,"scope":"Lexical checks only"}


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="command", required=True)
    sub.add_parser("list")
    sub.add_parser("audit").add_argument("source_dir")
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
        result = list(CASES + REFLOW)
    elif args.command == "audit":
        result = audit_traces(args.source_dir)
    elif args.command == "find":
        result = discover(args.query, args.pattern)
    elif args.command == "examples":
        result = {name:render(read(ROOT/(name+".json")), args.out, width_mm=args.width_mm)["exports"] for name in CASES + REFLOW}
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
