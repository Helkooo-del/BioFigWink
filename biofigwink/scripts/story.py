"""Compose two independently verifiable readouts of one research question at print size."""

from copy import deepcopy
from pathlib import Path
import tempfile, shutil
import xml.etree.ElementTree as ET
import numpy as np

if __package__:
    from . import studio, proof_review
else:
    import studio, proof_review

MM = 72 / 25.4
SVG = "{http://www.w3.org/2000/svg}"
XLINK = "{http://www.w3.org/1999/xlink}"
ET.register_namespace("", SVG[1:-1])
ET.register_namespace("xlink", XLINK[1:-1])


def split(req):
    first = deepcopy(req)
    second = first["analysis"].pop("companion")
    if not isinstance(second, dict) or "companion" in second:
        raise ValueError("Provide one complementary scientific readout")
    if "clarify" in second or not str(second.get("purpose", "")).strip():
        raise ValueError(
            second.get("clarify", "State which additional evidence is needed.")
        )
    if first["analysis"].get("operation") == second.get("operation"):
        raise ValueError("Duplicate comparison. Keep a single panel.")
    other = deepcopy(first)
    other["analysis"] = second
    # Panel-specific labels and legends have independent scopes.
    other.pop("art_direction", None)
    if "art_direction" in second:
        other["art_direction"] = second.pop("art_direction")
    if "backend" in second:
        other["backend"] = second.pop("backend")
    # A subset of explicitly mapped features is permitted; the observations,
    # measured values, original field, denominator and filtering must be shared.
    if "features" in second:
        names = second.pop("features")
        if not names or not set(names) <= set(first["data"].get("features", [])):
            raise ValueError("Unmapped companion feature")
        other["data"]["features"] = names
    return [first, other]


def demands(p):
    k = p["family"]
    profile = p["_v4"].get("visual", {})
    # Near-square scenes and categorical labels compete for horizontal space.
    n = len(p["groups"])
    minimum = 48.0
    if k in (
        "identity",
        "feature",
        "cluster",
        "similarity",
        "markers",
        "forest",
        "composition",
        "grouped",
        "survival",
    ):
        minimum = 57.0 + min(25, max(0, n - 3) * 2)
    if (
        k in ("identity", "feature")
        and profile.get("data_aspect")
        and profile["data_aspect"] > 1.45
    ):
        minimum = max(47, minimum - 6)
    if (
        k in ("trajectory", "availability", "dose")
        and profile.get("scheduled_or_observed_levels", 0) > 7
    ):
        minimum = 65
    if p["backend"] == "r":
        minimum = max(75, minimum)
    return minimum


def plan_pair(req, base):
    children = split(req)
    total = float(req.get("width_mm", 170))
    if not 75 <= total <= 210:
        raise ValueError("Select a supported multi-panel print width.")
    for c in children:
        c["width_mm"] = total
    specs = [studio.plan(c, base) for c in children]
    hashes = [{k: d["sha256"] for k, d in z["observations"].items()} for z in specs]
    if hashes[0] != hashes[1]:
        raise ValueError("Panels do not share the verified source.")
    if any(s.get("state") for s in specs):
        raise ValueError("Reopen native panels before assembly.")
    thresholds = list(map(demands, specs))
    aspect = [p["_v4"]["style"].get("aspect", 0.7) for p in specs]
    gap = 5
    horizontal = total >= sum(thresholds) + gap
    canvas = req.get("art_direction", {}).get("canvas", "auto")
    if canvas == "stack":
        horizontal = False
    if canvas == "row" and not horizontal:
        raise ValueError("Insufficient allocated width for the requested row")
    if horizontal:
        w = total - gap
        share = np.clip(aspect[1] / sum(aspect), 0.405, 0.595)
        x = round(float(np.clip(w * share, thresholds[0], w - thresholds[1])), 2)
        widths = [x, round(w - x, 2)]
    else:
        widths = [total, total]
    palette = {}
    a, b = specs
    if (
        a["groups"]
        and b["groups"]
        and (
            a["data"].get("group")
            or a["family"] == b["family"]
            or {a["family"], b["family"]} <= {"survival", "followup"}
        )
    ):
        if set(a["groups"]) != set(b["groups"]):
            raise ValueError(
                "Different group identities require explicit reconciliation."
            )
        # Never transfer categorical inks to a continuous measurement.
        shared = {
            "identity",
            "composition",
            "box",
            "violin",
            "histogram",
            "ecdf",
            "column",
            "trajectory",
            "grouped",
            "dose",
            "survival",
            "followup",
            "paired",
        }
        if a["family"] in shared and b["family"] in shared:
            colors = max([a["_v4"]["palette"], b["_v4"]["palette"]], key=len)
            if len(colors) < len(a["groups"]):
                if __package__:
                    from .paper_rules import _INKS, _EXTRA
                else:
                    from paper_rules import _INKS, _EXTRA
                colors = list(_INKS["groups"] + _EXTRA)
            palette = req.get("colors") or dict(zip(a["groups"], colors))
            for c in children:
                c["colors"] = dict(palette)
    for c, width in zip(children, widths):
        c["width_mm"] = width
        c["source_hashes"] = hashes[0]
    return dict(
        version=5,
        design="pair",
        width_mm=total,
        layout="row" if horizontal else "stack",
        widths_mm=widths,
        requests=children,
        colors=palette,
        observations=a["observations"],
        purposes=[c["analysis"]["purpose"] for c in children],
        alternatives=(
            (["row"] if canvas == "row" else ["row", "stack"])
            if horizontal
            else ["stack"]
        ),
    )


def _insert_svg(parent, p, box, tag):
    tree = ET.parse(p).getroot()
    prefix = tag + "-"
    ids = {n.get("id") for n in tree.iter() if n.get("id")}
    for node in tree.iter():
        if node.get("id"):
            node.set("id", prefix + node.get("id"))
        for key, val in list(node.attrib.items()):
            if val.startswith("#") and val[1:] in ids:
                node.set(key, "#" + prefix + val[1:])
            if "url(#" in val:
                node.set(key, val.replace("url(#", "url(#" + prefix))
    # Preserve live text and transforms. Do not rasterise an entire source page.
    tree.set("x", str(box.x0))
    tree.set("y", str(box.y0))
    tree.set("width", str(box.width))
    tree.set("height", str(box.height))
    tree.set("id", "panel-" + tag)
    parent.append(tree)


def assemble(parent, folders, width, layout):
    import pymupdf as fitz
    from matplotlib.font_manager import FontProperties, findfont

    font = findfont(FontProperties(family="Arial", weight="bold"))
    docs = [
        fitz.open(stream=(d / "figure.pdf").read_bytes(), filetype="pdf")
        for d in folders
    ]
    try:
        sizes = [d[0].rect for d in docs]
        W = width * MM
        cap = 14
        gap = 5 * MM
        if layout == "row":
            if sum(u.width for u in sizes) + gap > W + 1.5:
                raise ValueError("Row exceeds allocated width")
            H = max(u.height for u in sizes) + cap + 2
            pos = [(0.0, cap), (W - sizes[1].width, cap)]
        else:
            H = sum(u.height for u in sizes) + cap * 2 + gap + 2
            pos = [
                ((W - z.width) / 2, cap + n * (sizes[0].height + gap + cap))
                for n, z in enumerate(sizes)
            ]
        if H > 260 * MM:
            raise ValueError(
                "Reflow to a wider artboard. Panel text must remain at print size."
            )
        page_svg = ET.Element(
            SVG + "svg", width=f"{W}pt", height=f"{H}pt", viewBox=f"0 0 {W} {H}"
        )
        doc = fitz.open()
        page = doc.new_page(width=W, height=H)
        boxes = []
        for n, (p, sub, source, (x, y)) in enumerate(zip(folders, docs, sizes, pos)):
            label = chr(97 + n)
            x = max(x, 0)
            rect = fitz.Rect(x, y, x + source.width, y + source.height)
            if rect.x1 > W + 1:
                raise ValueError("Source wider than the sheet")
            page.show_pdf_page(rect, sub, 0)
            page.insert_text(
                (x + 1, y - 4),
                label,
                fontname="PanelArial",
                fontfile=str(font),
                fontsize=9,
            )
            _insert_svg(page_svg, p / "figure.svg", rect, label)
            letter = ET.SubElement(
                page_svg,
                SVG + "text",
                x=str(x + 1),
                y=str(y - 4),
                style="font: bold 9px Arial; fill: #000000",
            )
            letter.text = label
            boxes.append([round(t / MM, 3) for t in rect])
        ET.ElementTree(page_svg).write(
            parent / "figure.svg", encoding="utf-8", xml_declaration=True
        )
        doc.subset_fonts()
        doc.save(str(parent / "figure.pdf"), garbage=4, deflate=True)
        page.get_pixmap(dpi=600).save(str(parent / "figure.png"))
        page.get_pixmap(
            matrix=fitz.Matrix(min(2.25, 920 / W), min(2.25, 920 / W))
        ).save(str(parent / "proof.png"))
        page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5), colorspace=fitz.csGRAY).save(
            str(parent / "grayscale.png")
        )
        doc.close()
        for name in ["caption.txt", "alt.txt"]:
            (parent / name).write_text(
                "\n\n".join(
                    chr(97 + i) + "  " + (p / name).read_text(encoding="utf8").strip()
                    for i, p in enumerate(folders)
                ),
                encoding="utf8",
            )
        return boxes
    finally:
        for d in docs:
            d.close()


def render_pair(req, base, destination):
    dest = Path(destination).resolve()
    dest.parent.mkdir(exist_ok=True, parents=True)
    if dest.exists():
        raise ValueError("Use a fresh destination")
    pair = plan_pair(req, base)
    errors = []
    for layout in pair["alternatives"]:
        with tempfile.TemporaryDirectory(dir=dest.parent) as temp:
            root = Path(temp) / "art"
            root.mkdir()
            panels = [root / name for name in ("a", "b")]
            jobs = deepcopy(pair["requests"])
            if layout == "stack":
                for j in jobs:
                    j["width_mm"] = pair["width_mm"]
            try:
                results = [studio.run_request(c, base, p) for c, p in zip(jobs, panels)]
                boxes = assemble(root, panels, pair["width_mm"], layout)
            except ValueError as e:
                if layout != "row" or not any(
                    x in str(e).lower()
                    for x in (
                        "layout",
                        "reflow",
                        "label",
                        "width",
                        "collision",
                        "outside",
                        "crowd",
                    )
                ):
                    raise
                errors.append(str(e)[:300])
                continue
            flags = [
                dict(panel=n, issue=issue)
                for n, r in zip("ab", results)
                for issue in r.get("flags", [])
            ]
            pair.update(
                layout=layout,
                boxes_mm=boxes,
                reflow=errors,
                requests=jobs,
                widths_mm=[j["width_mm"] for j in jobs],
            )
            results_meta = [
                dict(
                    operation=c["analysis"]["operation"],
                    engine=r.get("backend", "python"),
                    n=r["metrics"].get("n"),
                    status="check" if r["flags"] else "rendered",
                )
                for c, r in zip(jobs, results)
            ]
            r = dict(
                version=5,
                backend="composed",
                design="pair",
                flags=flags,
                metrics=dict(
                    panels=results_meta,
                    layout=layout,
                    source_audit={
                        "checks": [
                            label + ": " + check
                            for label, sub in zip("ab", results)
                            for check in sub["metrics"]
                            .get("source_audit", {})
                            .get("checks", [])
                        ]
                    },
                ),
            )
            studio.save(root / "decision.json", pair)
            studio.save(root / "result.json", r)
            src = root / "source"
            src.mkdir()
            for role, p in studio.local(Path(base).resolve(), req["files"]).items():
                copy = src / req["files"][role]
                copy.parent.mkdir(exist_ok=True, parents=True)
                shutil.copyfile(p, copy)
                if studio.sha(copy) != pair["observations"][role]["sha256"]:
                    raise ValueError("Source changed during assembly")
            studio.save(src / "request.json", req)
            proof_review.prepare(root, req, pair, r)
            root.rename(dest)
            return r
    raise ValueError("Unable to preserve both panels")
