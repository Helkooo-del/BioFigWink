"""Inspect the exported page and bind an assistant's independent reading to its bytes."""

from pathlib import Path
from hashlib import sha256
import json, argparse
import numpy as np
from PIL import Image


def digest(p):
    return sha256(Path(p).read_bytes()).hexdigest()


def write(p, obj):
    p.write_text(
        json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False), encoding="utf8"
    )


def inspect_page(folder, width):
    """Triage the exported PNG and PDF. Occupancy is diagnostic, never an aesthetic grade."""
    import pymupdf

    folder = Path(folder)
    names = ["figure.png", "figure.pdf", "figure.svg", "caption.txt"]
    hashes = {n: digest(folder / n) for n in names}
    warnings = []
    with Image.open(folder / "figure.png") as im:
        px = im.size
        im.thumbnail((950, 950))
        a = np.asarray(im.convert("RGB"))
        m = np.any(a < 228, axis=2)
        if not m.any():
            raise ValueError("Empty page")
        y, x = np.where(m)
        borders = [
            int(x.min()),
            int(y.min()),
            int(m.shape[1] - 1 - x.max()),
            int(m.shape[0] - 1 - y.max()),
        ]
        grid = np.array(
            [
                [np.mean(b) for b in np.array_split(row, 6, axis=1)]
                for row in np.array_split(m, 6)
            ]
        )
        concentration = float(np.sort(grid.flatten())[-4:].sum() / grid.sum())
        if min(borders) <= 0:
            warnings.append("Content touches the edge. Inspect final crop.")
        if concentration > 0.73:
            warnings.append(
                "Most ink lies in a small area. Check empty space and compressed signal."
            )
    with pymupdf.open(str(folder / "figure.pdf")) as doc:
        if len(doc) != 1:
            raise ValueError("Expected one page per figure")
        page = doc[0]
        mm = np.asarray((page.rect.width, page.rect.height)) * 25.4 / 72
        spans = [
            s
            for b in page.get_text("dict", flags=0)["blocks"]
            for l in b.get("lines", [])
            for s in l["spans"]
            if s["text"].strip()
        ]
        fonts = [round(float(s["size"]), 2) for s in spans]
        if fonts and min(fonts) < 5.45:
            warnings.append("Inspect small labels and units at final size.")
        if abs(mm[0] - width) > 0.7:
            raise ValueError("Wrong physical width after export")
        dpi = 25.4 * np.array(px) / mm
        if dpi.min() < 298:
            raise ValueError("Low file resolution")
        if any(
            s["bbox"][0] < -1
            or s["bbox"][2] > page.rect.width + 1
            or s["bbox"][1] < -1
            or s["bbox"][3] > page.rect.height + 1
            for s in spans
        ):
            warnings.append("Check possible clipping of text at page boundaries.")
    return dict(
        sha256=hashes,
        width_mm=float(mm[0]),
        height_mm=float(mm[1]),
        png_dpi=dpi.round(1).tolist(),
        live_text_spans=len(spans),
        smallest_pt=min(fonts, default=None),
        occupied_grid=int((grid > 0.002).sum()),
        ink_fraction=round(float(m.mean()), 4),
        dominant_four_tiles=round(concentration, 4),
        inspect=warnings,
    )


def prepare(folder, req, plan, r):
    folder = Path(folder)
    profile = plan.get("_v4", {}).get("visual", {})
    output = inspect_page(folder, plan["width_mm"])
    inputs = plan.get("observations", {})
    for path in sorted(folder.rglob("*")):
        if (
            path.is_file()
            and path.name
            not in ("reading.json", "editorial.json", "visual_review.json")
            and "__pycache__" not in path.parts
        ):
            output["sha256"][path.relative_to(folder).as_posix()] = digest(path)
    native = r.get("objects", {}).get("science", {})
    direction = plan.get("art_direction", plan.get("_v4", {}).get("art_direction", {}))
    output["design_brief"] = direction.get("brief", {})
    output["reference_candidates"] = [x["id"] for x in direction.get("candidates", [])]
    if plan.get("design") == "pair":
        output["panels"] = [
            json.loads((folder / k / "visual_review.json").read_bytes())[
                "reference_candidates"
            ]
            for k in "ab"
        ]
    output.update(
        question=req["prompt"],
        purpose=plan.get("purposes")
        or req.get("analysis", {}).get("purpose")
        or direction.get("brief", {}).get("comparison"),
        source_hashes={k: a["sha256"] for k, a in inputs.items()},
        engine=plan.get("backend", r.get("backend")),
        data_checks=r.get("metrics", {}).get("source_audit", {}).get("checks", [])
        or ["R readback: " + str(k) for k in native],
        review_state="pending",
        notes=profile.get("review", []),
        flags=r.get("flags", []),
        decisions=r.get("metrics", {}).get("display_notes", []),
    )
    write(folder / "visual_review.json", output)
    return output


def record(folder, review):
    """A review is never created by an automatic test or inferred from image statistics."""
    folder = Path(folder)
    report = json.loads((folder / "visual_review.json").read_bytes())
    if review.get("png_sha256") != report["sha256"]["figure.png"] or any(
        digest(folder / n) != h for n, h in report["sha256"].items()
    ):
        raise ValueError("Files changed. Open the current page and review it again.")
    for key in ("reviewer", "comparison", "evidence", "layout", "color", "decision"):
        if not isinstance(review.get(key), str) or not review[key].strip():
            raise ValueError("Review required: " + key)
    if review["decision"] not in ("retain", "reflow", "withhold"):
        raise ValueError("Unknown review decision")
    if review.get("role") not in ("assistant", "researcher"):
        raise ValueError("Identify the reader role.")
    if (
        (report["flags"] or report["inspect"])
        and review["decision"] == "retain"
        and not review.get("flag_resolution")
    ):
        raise ValueError("Document unresolved technical constraints.")
    with (folder / "reading.json").open("x", encoding="utf8") as f:
        json.dump(
            dict(review=review, sha256=report["sha256"]),
            f,
            indent=2,
            ensure_ascii=False,
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("review", type=Path)
    a = parser.parse_args()
    record(a.folder, json.loads(a.review.read_text(encoding="utf-8-sig")))
