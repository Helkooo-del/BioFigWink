"""Scope-limited, offline paper checks. Never certifies submission readiness."""

import argparse
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import re
from pypdf import PdfReader

if __package__:
    from .project import validate_bundle, read
    from .publication import pdf_fonts
else:
    from project import validate_bundle, read
    from publication import pdf_fonts


def audit(root):
    root = Path(root).resolve()
    lock = validate_bundle(root)
    reports = {}
    for key, spec in lock["spec"]["figures"].items():
        item = root / key
        result = read(item / "result.json")
        w, h = result["size_mm"]
        svg = ET.parse(item / "figure.svg")
        sizes = []
        for text in svg.iter("{http://www.w3.org/2000/svg}text"):
            for elem in text.iter():
                values = re.findall(
                    r"(?:font-size|font)\s*:\s*(?:[^;]*?\s)?([0-9.]+)px",
                    elem.attrib.get("style", ""),
                )
                sizes.extend(float(s) for s in values)
        with (item / "figure.pdf").open("rb") as f:
            page = PdfReader(f).pages[0]
            pdf_width = float(page.mediabox.width) * 25.4 / 72
            fonts = pdf_fonts(page["/Resources"])
        if abs(pdf_width - w) > 0.02:
            raise ValueError("Incorrect PDF size for " + key)
        dpi = min((x["dpi"] for x in result["rasters"]), default=None)
        reports[key] = dict(
            size_mm=[w, h],
            fonts_embedded=bool(fonts) and all(r["embedded"] for r in fonts),
            detected_text_range_pt=[min(sizes), max(sizes)] if sizes else None,
            minimum_axes_raster_dpi=dpi,
            nature=dict(
                standard_width=w in (89, 183) or 120 <= w <= 136,
                within_page_depth=h <= 247,
                detected_text_outside_body_range=sorted(
                    {v for v in sizes if not 5 <= v <= 7}
                ),
                raster_450_target=None if not dpi else dpi >= 450,
            ),
            science=dict(
                caption_present=bool(spec["caption"].strip()),
                source_present=bool(spec["source"].strip()),
            ),
            cell=dict(rules="unverified"),
        )
    return dict(
        version=1,
        guide_snapshot="2026-12-14",
        figures=reports,
        sources={
            "nature": [
                "https://www.nature.com/nature/for-authors/final-submission",
                "https://research-figure-guide.nature.com/figures/preparing-figures-our-specifications/",
            ],
            "science": [
                "https://www.science.org/content/page/instructions-preparing-initial-manuscript"
            ],
            "cell": ["https://www.cell.com/figureguidelines"],
        },
        manual_checks=[
            "Nature panel letters, symbols, source rasters, visual dimensions and legend space",
            "Science initial manuscript panel letters, caption order, statistics and placement in text",
            "Cell current article-specific instructions and all technical limits",
            "Biological interpretation, permissions and all unparsed typography",
        ],
        submission_review="pending",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    print(json.dumps(audit(parser.parse_args().folder), indent=2))
