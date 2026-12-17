"""Audit final printed graphics, separate observations from policy, no submission certification."""

from pathlib import Path
import json, re, argparse
import numpy as np
from PIL import Image
from pypdf import PdfReader
from xml.etree import ElementTree as ET
from matplotlib.colors import to_rgb
from colorspacious import cspace_convert

SOURCES = {
    "nature": "https://research-figure-guide.nature.com/figures/preparing-figures-our-specifications/",
    "science": "https://www.science.org/content/page/instructions-preparing-initial-manuscript",
    "cell": "https://www.cell.com/figureguidelines",
}


def palette_audit(palette):
    if not palette:
        return []
    rgb = np.array([to_rgb(i) for i in palette])
    gray = rgb @ np.array([0.2126, 0.7152, 0.0722])
    flags = []
    for name in ("protanomaly", "deuteranomaly", "tritanomaly"):
        sim = np.clip(
            cspace_convert(
                rgb, dict(name="sRGB1+CVD", cvd_type=name, severity=100), "sRGB1"
            ),
            0,
            1,
        )
        lab = cspace_convert(sim, "sRGB1", "CIELab")
        for i, j in zip(range(len(rgb) - 1), range(1, len(rgb))):
            if np.linalg.norm(lab[i] - lab[j]) < 12 or abs(gray[i] - gray[j]) < 0.05:
                flags.append([name, i, j])
    return flags


def audit(
    folder, journal="nature", stage="production", article="research", stem="figure"
):
    p = Path(folder)
    if (
        journal not in SOURCES
        or stage not in ("initial", "revision", "production")
        or not article.strip()
    ):
        raise ValueError("Specify journal, stage and article type")
    svg = ET.parse(p / (stem + ".svg"))
    with (p / (stem + ".pdf")).open("rb") as f:
        bounds = PdfReader(f).pages[0].mediabox
        size = np.array([float(bounds.width), float(bounds.height)]) * 25.4 / 72
    with Image.open(p / (stem + ".png")) as im:
        dpi = min(np.array(im.size) / size * 25.4)
    font = []
    for text in svg.iter("{http://www.w3.org/2000/svg}text"):
        for t in text.iter():
            sizes = re.findall(
                r"(?:font-size|font)\s*:\s*(?:[^;]*?\s)?([0-9.]+)px", t.get("style", "")
            )
            font.extend(map(float, sizes))
    decision = p / "decision.json"
    j = json.loads(decision.read_text(encoding="utf8")) if decision.exists() else {}
    matched = j.get("_v4", {}).get("palette", [])
    limits = []
    checks = []
    if journal == "nature" and stage == "production" and article == "research":
        if font:
            checks.append(
                {"body_text_5_to_7pt_screen": min(font) >= 5 and max(font) <= 7}
            )
        else:
            limits.append("Check live text geometry after transforms")
        limits.extend(
            [
                "Panel letters and symbols require visual review",
                "Check native source image resolution at placed size",
            ]
        )
    elif journal == "science" and stage == "initial":
        caption = p / ("caption.txt" if stem == "figure" else stem + ".txt")
        checks.append(
            {"caption_present": caption.exists() and caption.stat().st_size > 0}
        )
        limits.append(
            "Verify figure number, order and placement in the assembled manuscript"
        )
    else:
        limits.append("Current article and stage instructions need verification")
    return dict(
        journal=journal,
        stage=stage,
        article=article,
        source=SOURCES[journal],
        reviewed="2026-12-17" if checks else None,
        size_mm=size.round(2).tolist(),
        export_dpi=round(float(dpi), 1),
        text_size_range=[min(font), max(font)] if font else None,
        adjacent_palette_review=palette_audit(matched),
        automated=checks,
        manual=limits,
        status="requires review",
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder")
    for name, default in [
        ("journal", "nature"),
        ("stage", "production"),
        ("article", "research"),
        ("stem", "figure"),
    ]:
        p.add_argument("--" + name, default=default)
    print(json.dumps(audit(**vars(p.parse_args())), indent=2))
