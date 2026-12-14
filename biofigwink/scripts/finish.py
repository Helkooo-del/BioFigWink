"""Inspect inline Matplotlib SVG at its exported width or a specified width."""
import argparse
import json
import re
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

if __package__:
    from .readout import result_text
else:
    from readout import result_text


def measure(file, width_mm=None):
    root = ET.parse(file).getroot()
    width = re.fullmatch(r"([\d.]+)(pt|mm|in|px)", root.get("width", ""))
    if width_mm is None:
        if not width:
            raise ValueError("Supply the intended width in mm")
        width_mm = float(width[1]) * {"pt": 25.4/72, "mm": 1, "in": 25.4, "px": 25.4/96}[width[2]]
    if not 0 < width_mm < float("inf"):
        raise ValueError("Use a finite positive width")
    scale = width_mm * 72 / 25.4 / float(root.attrib["viewBox"].split()[2])
    sizes, colors, strokes, fonts = (Counter() for _ in range(4))
    results, warnings = [], set()
    for el in root.iter():
        tag = el.tag.split("}")[-1]
        if re.search(r"scale\(|matrix\(", el.get("transform", "")):
            warnings.add("Check local transforms manually")
        css = dict(el.attrib)
        css.update(dict(re.findall(r"([\w-]+)\s*:\s*([^;]+)", el.get("style", ""))))
        if tag == "text":
            label = " ".join("".join(el.itertext()).split())
            if result_text(label):
                results.append(label)
            size = re.search(r"([\d.]+)px", css.get("font-size", css.get("font", "")))
            if size:
                sizes[round(float(size[1]) * scale, 2)] += 1
            else:
                warnings.add("Some text sizes unresolved")
            colors[css.get("fill", "default")] += 1
            fonts[css.get("font-family", "unspecified").strip("'\"")] += 1
        elif tag in ("line", "path", "polyline", "use", "rect") and css.get("stroke", "none") != "none":
            sw = css.get("stroke-width", "1")
            if re.fullmatch(r"[\d.]+", sw):
                strokes[round(float(sw) * scale, 2)] += 1
    if not colors:
        warnings.add("No editable text detected")
    if len(sizes) > 3:
        warnings.add("Compare type roles and consolidate sizes")
    if len(strokes) > 4:
        warnings.add("Check stroke hierarchy")
    return dict(width_mm=round(width_mm, 2), text_pt=sizes, stroke_pt=strokes,
                fonts=fonts, text_fill=colors, result_annotations=results,
                review=sorted(warnings))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--width-mm", type=float)
    print(json.dumps(measure(**vars(parser.parse_args())), indent=2, ensure_ascii=False))
