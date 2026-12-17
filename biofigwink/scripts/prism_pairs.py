"""Validate matched series in a known Prism export, add a separate editable label layer."""

import json, re, argparse
from pathlib import Path
from xml.etree import ElementTree as ET
import numpy as np
from scipy.optimize import linear_sum_assignment

if __package__:
    from .prism import table, digest
else:
    from prism import table, digest

NS = "{http://www.w3.org/2000/svg}"


def check(t, m):
    if not t:
        raise ValueError(m)


def geometry(svg, pairs):
    ticks = sorted(
        float(x.text) for x in svg.iter(NS + "tspan") if x.text and x.text.isdigit()
    )
    check(
        len(ticks) >= 3 and ticks[0] == 0 and len(set(np.diff(ticks))) == 1,
        "Expected a linear, zero-based axis",
    )
    clip = svg.find(".//" + NS + "clipPath/" + NS + "path")
    check(clip is not None, "No plot extent")
    rect = np.array(
        list(map(float, re.findall(r"-?\d+(?:\.\d+)?", clip.get("d"))))
    ).reshape(-1, 2)
    top, bottom = min(rect[:, 1]), max(rect[:, 1])
    segments = []
    for item in svg.iter(NS + "path"):
        values = item.get("d", "").split()
        if len(values) == 6 and values[0] == "M" and values[3] == "L":
            x, y, u, v = [float(values[n]) for n in (1, 2, 4, 5)]
            if x > u and x - u > 10:
                segments.append((u, v, x, y))
    check(len(segments) == len(pairs), "Missing or extra matched lines")
    s = np.array(segments)
    check(np.max(np.ptp(s[:, [0, 2]], axis=0)) < 0.01, "Inconsistent endpoints")
    expected = bottom - np.array(pairs, float) / ticks[-1] * (bottom - top)
    check(expected.min() >= top and expected.max() <= bottom, "Clipped data")
    cost = np.max(abs(expected[:, None, :] - s[None, :, [1, 3]]), axis=2)
    r, c = linear_sum_assignment(cost)
    err = float(cost[r, c].max())
    check(err < 0.15, "Link endpoints do not agree with source pairs")
    return s[0, 0], s[0, 2], err


def layered(source, dest, axis):
    root = Path(source)
    audit = json.loads((root / "audit.json").read_text(encoding="utf8"))
    check(
        audit["template_sha256"]
        == "52f19196572b809be477e1a45d4602f73ad25349f6ee046569436e304b2d2b5d"
        and digest(root / "source.pzt") == audit["template_sha256"],
        "Unverified template",
    )
    labels, pairs = table(root / "input.tsv")
    check(
        (labels, pairs) == table(root / "readback.txt")
        and audit["input_sha256"] == digest(root / "input.tsv"),
        "Changed import",
    )
    check(
        axis.strip() and len(axis) < 32 and len(max(labels, key=len)) < 16,
        "Review long labels manually",
    )
    ET.register_namespace("", NS[1:-1])
    svg = ET.parse(root / "figure.svg").getroot()
    left, right, err = geometry(svg, pairs)
    extras = [t.text for t in svg.iter(NS + "tspan") if not t.text.isdigit()]
    check(extras == ["Drug A", "Drug B", "Drug C"], "Unknown annotations")
    for parent in list(svg.iter()):
        for node in list(parent):
            if node.tag == NS + "text" and "".join(node.itertext()) in extras:
                parent.remove(node)
    _, _, w, h = map(float, svg.get("viewBox").split())
    tr = next(svg.iter(NS + "text")).get("transform")
    offset = float(
        tr.replace("matrix(", "").replace(")", "").replace(",", " ").split()[4]
    )
    svg.set("viewBox", f"-14 0 {w + 14} {h + 4}")
    svg.set("width", f"{w + 14}pt")
    svg.set("height", f"{h + 4}pt")
    svg.insert(
        0,
        ET.Element(
            NS + "rect",
            x="-14",
            y="0",
            width=str(w + 14),
            height=str(h + 4),
            fill="white",
        ),
    )
    layer = ET.SubElement(
        svg,
        NS + "g",
        id="verified-labels",
        attrib={"font-family": "Arial", "font-size": "10", "text-anchor": "middle"},
    )
    for x, label in zip((left, right), labels):
        ET.SubElement(layer, NS + "text", x=str(x + offset), y=str(h - 3)).text = label
    ET.SubElement(
        layer, NS + "text", transform=f"translate(-4 {h / 2}) rotate(-90)"
    ).text = axis
    out = Path(dest)
    out.mkdir(parents=True, exist_ok=False)
    data = ET.tostring(svg, encoding="unicode")
    (out / "figure.svg").write_text(data, encoding="utf8")
    import resvg_py

    (out / "figure.png").write_bytes(
        resvg_py.svg_to_bytes(svg_string=data.replace('pt"', '"'), width=1550)
    )
    result = dict(
        state="Prism paths with external labels",
        pairs=len(pairs),
        max_error_pt=err,
        native_page="hold_for_template_review",
        source_svg=digest(root / "figure.svg"),
        derived=digest(out / "figure.svg"),
    )
    (out / "audit.json").write_text(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for x in ("source", "dest", "axis"):
        parser.add_argument(x)
    print(layered(**vars(parser.parse_args())))
