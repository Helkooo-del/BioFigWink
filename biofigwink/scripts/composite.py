"""Import finished plates without cutting margins, relabelling evidence or stretching."""

import math
import re
from pathlib import Path
from xml.etree import ElementTree as ET


def require(condition, message):
    if not condition:
        raise ValueError(message)


def vector(path):
    import pymupdf as pdf

    ext = path.suffix.lower()
    if ext == ".pdf":
        doc = pdf.open(path)
        require(
            doc.is_pdf and not doc.needs_pass and len(doc) == 1,
            "Supply an unlocked single-page PDF",
        )
        require(
            not doc[0].rotation
            and not list(doc[0].annots() or [])
            and not list(doc[0].widgets() or []),
            "Flatten annotations or rotation in the source application",
        )
        return doc
    if ext == ".svg":
        raw = path.read_text(encoding="utf8")
        require(
            not re.search(
                r"<!ENTITY|@import|<\?xml-stylesheet|<!DOCTYPE[^>]*\[", raw, re.IGNORECASE
            ),
            "Unsafe SVG declaration",
        )
        tree = ET.fromstring(raw)
        for el in tree.iter():
            tag = el.tag.split("}")[-1].lower()
            require(
                tag
                not in (
                    "script",
                    "foreignobject",
                    "image",
                    "style",
                    "iframe",
                    "animate",
                    "set",
                ),
                "Supply a standalone static vector SVG or export PDF",
            )
            for k, v in el.attrib.items():
                require(
                    not k.lower().startswith("on")
                    and (not k.endswith("href") or v.startswith("#"))
                    and not re.search(r"url\((?!#)", v, re.IGNORECASE),
                    "External SVG content",
                )
        with pdf.open(stream=raw.encode(), filetype="svg") as svg:
            return pdf.open(stream=svg.convert_to_pdf(), filetype="pdf")
    require(ext in (".jpg", ".jpeg", ".png", ".tif", ".tiff"), "Unsupported plate type")
    with pdf.open(path) as src:
        require(len(src) == 1, "Select a single image plane")
        return pdf.open(stream=src.convert_to_pdf(), filetype="pdf")


def spans(page):
    return [
        s
        for b in page.get_text("dict", flags=0)["blocks"]
        for line in b.get("lines", [])
        for s in line["spans"]
        if s["text"].strip()
    ]


def normalize(s):
    return "".join(s.split()).replace("−", "-")


def inspect_page(page):
    import pymupdf as pdf

    text = spans(page)
    bounds = page.rect + (-1, -1, 1, 1)
    require(
        all(bounds.contains(pdf.Rect(s["bbox"])) for s in text), "Clipped text in plate"
    )
    require(all("\ufffd" not in s["text"] for s in text), "Unmapped PDF glyph")
    fonts = {
        font[3]: bool(page.parent.extract_font(font[0])[-1])
        for font in page.get_fonts(full=True)
        if font[0]
    }
    rasters = []
    for i in page.get_image_info():
        a, b, c, d, *_ = i["transform"]
        if min(math.hypot(a, b), math.hypot(c, d)) > 0:
            rasters.append(
                round(
                    min(
                        i["width"] * 72 / math.hypot(a, b),
                        i["height"] * 72 / math.hypot(c, d),
                    ),
                    1,
                )
            )
    return dict(
        text=[s["text"] for s in text],
        min_pt=round(min((s["size"] for s in text), default=0), 3),
        fonts=fonts,
        raster_dpi=rasters,
        paths=len(page.get_drawings()),
    )


def assemble(files, job, folder):
    from contextlib import ExitStack

    import matplotlib.font_manager as fm
    import pymupdf as pdf
    from PIL import Image

    width = job["width_mm"] * 72 / 25.4
    keys = list(files)
    require(2 <= len(keys) <= 12, "Supply 2–12 named plates in reading order")
    require(
        set(job["panels"]) == set(keys),
        "Every plate requires a role and a readback contract",
    )
    metrics = {}
    with ExitStack() as stack:
        docs = [stack.enter_context(vector(path)) for path in files.values()]
        for k, doc in zip(keys, docs):
            contract = job["panels"][k]
            require(
                contract["role"] in ("image", "measurement", "diagram", "design"),
                "Missing scientific role",
            )
            info = inspect_page(doc[0])
            require(info["paths"] or info["raster_dpi"] or info["text"], "Empty plate")
            if contract["role"] == "measurement":
                require(
                    contract.get("check") and info["text"],
                    "Export labelled measurement axes as live text",
                )
            for label in contract.get("check", []):
                require(
                    label.strip()
                    and normalize(label) in normalize(" ".join(info["text"])),
                    "Missing source label " + label,
                )
            metrics[k] = dict(
                role=contract["role"],
                labels=info["text"],
                source_size=list(doc[0].rect),
                paths=info["paths"],
                raster_count=len(info["raster_dpi"]),
            )
        gap = 10
        head = 13
        candidates = []
        for cols in range(1, min(len(keys), 4) + 1):
            rows = []
            for first in range(0, len(keys), cols):
                plates = docs[first : first + cols]
                ratios = [doc[0].rect.width / doc[0].rect.height for doc in plates]
                height = (width - gap * (len(plates) - 1)) / sum(ratios)
                if rows and len(plates) < cols:
                    height = min(height, rows[0][0])
                rows.append((height, ratios))
            h = sum(y + head + gap for y, _ in rows)
            if h > 235 * 72 / 25.4:
                continue
            boxes = []
            y = 0
            for height, ratios in rows:
                x = (width - height * sum(ratios) - gap * (len(ratios) - 1)) / 2
                for r in ratios:
                    boxes.append(
                        pdf.Rect(x, y + head, x + r * height, y + head + height)
                    )
                    x += r * height + gap
                y += height + gap + head
            scales = [b.width / d[0].rect.width for b, d in zip(boxes, docs)]
            if any(
                s["size"] * scale < 5.95
                for d, scale in zip(docs, scales)
                for s in spans(d[0])
            ):
                continue
            if any(
                v / scale < 299
                for d, scale in zip(docs, scales)
                for v in inspect_page(d[0])["raster_dpi"]
            ):
                continue
            candidates.append((abs(h / width - 0.74) + 0.04 * cols, h, boxes))
        require(
            candidates,
            "No layout preserves 6 pt labels, 300 dpi and available height. Split the figure or re-export the source.",
        )
        _, height, boxes = min(candidates, key=lambda x: x[0])
        out = stack.enter_context(pdf.open())
        page = out.new_page(width=width, height=height)
        font = fm.findfont(
            fm.FontProperties(family="Arial", weight="bold"), fallback_to_default=False
        )
        for i, (k, doc, box) in enumerate(zip(keys, docs, boxes)):
            page.insert_text(
                (max(0, box.x0), box.y0 - 3),
                chr(97 + i),
                fontname="PanelBold",
                fontfile=Path(font).as_posix(),
                fontsize=9,
            )
            page.show_pdf_page(box, doc, 0, keep_proportion=True)
        out.subset_fonts()
        out.save(folder / "figure.pdf", garbage=4, deflate=True)
        with pdf.open(folder / "figure.pdf") as final:
            page = final[0]
            qc = inspect_page(page)
            require(
                all(qc["fonts"].values()) and qc["min_pt"] >= 5.95,
                "Missing embedded font or small text",
            )
            require(
                min(qc["raster_dpi"], default=600) >= 299,
                "Insufficient final image resolution",
            )
            for k, b in zip(keys, boxes):
                target = normalize(page.get_text(clip=b + (-1, -1, 1, 1)))
                require(
                    all(normalize(t) in target for t in metrics[k]["labels"]),
                    "Imported text changed in " + k,
                )
            svg = page.get_svg_image(text_as_path=False)
            require("<text" in svg and "<script" not in svg, "SVG conversion failed")
            (folder / "figure.svg").write_text(svg, encoding="utf8")
            page.get_pixmap(dpi=600).save(folder / "figure.png")
            with Image.open(folder / "figure.png") as png:
                require(
                    all(
                        abs(a - b * 600 / 72) < 1.1
                        for a, b in zip(png.size, (width, height))
                    ),
                    "Raster dimensions changed",
                )
            qc["boxes_pt"] = [list(b) for b in boxes]
            qc["editable"] = (
                "PDF text and vector layers retained. Raster sources stay raster. Check SVG font substitution."
            )
            return metrics, qc
