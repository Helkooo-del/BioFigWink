"""Transactional paper revisions. Build immutable, self-contained local snapshots."""

from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import hashlib
import json
import shutil
import re

if __package__:
    from .studio import local, save, sha, require, run_request
else:
    from studio import local, save, sha, require, run_request


def read(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def fingerprint(x):
    return hashlib.sha256(
        json.dumps(x, ensure_ascii=False, sort_keys=True, allow_nan=False).encode()
    ).hexdigest()


def index(path):
    return {
        f.relative_to(path).as_posix(): sha(f)
        for f in sorted(path.rglob("*"))
        if f.is_file() and f != path / "lock.json"
    }


def safe(name):
    require(
        re.fullmatch("[A-Za-z][A-Za-z0-9_-]{0,60}", name) is not None,
        "Invalid panel ID",
    )
    return name


def verify(path):
    path = Path(path)
    require(
        not any(p.is_symlink() for p in path.rglob("*")), "Linked files not allowed"
    )
    old = read(path / "lock.json")
    require(
        index(path) == old["hashes"],
        "Previous release was modified. Restore or branch explicitly.",
    )
    return old


def copy_seurat(base, out, request):
    src = local(base, {"audit": request["audit"]})["audit"].parent
    a = read(src / "audit.json")
    require(
        a["engine"] == "seurat" and a["state"] == "native_reopened",
        "Require reopened Seurat output",
    )
    require(
        sha(local(base, request["files"])["table"]) == a["hashes"]["data.csv"],
        "Regenerate Seurat after data revision",
    )
    require(
        read(src / "settings.json")["source"] == request["source"], "Cross-study join"
    )
    out.mkdir()
    for name in (
        "markers.pdf",
        "markers.png",
        "markers.rds",
        "summaries.csv",
        "areas.csv",
        "session.txt",
        "bfw_seurat.R",
        "data.csv",
        "settings.json",
        "map.rds",
        "embedding.csv",
    ):
        require(sha(src / name) == a["hashes"][name], "Changed Seurat artifact " + name)
        shutil.copyfile(src / name, out / name.replace("markers.", "figure."))
    shutil.copyfile(src / "audit.json", out / "audit.json")
    save(
        out / "result.json",
        dict(
            version=5,
            metrics={"family": "markers", "view": "dots", "cells": a["cells"]},
            flags=[],
            state=a["state"],
        ),
    )
    (out / "caption.txt").write_text(
        "Marker detection by annotated population. Symbol area encodes the percentage of detected cells. Color encodes ln(1 + mean CP10k). Display units are cells or nuclei.\n"
        + request["source"],
        encoding="utf8",
    )
    (out / "alt.txt").write_text(
        "Marker expression and detection among " + str(a["cells"]) + " observations.",
        encoding="utf8",
    )


def sheet(path, name, rows, page_width=183):
    """Stack panel rows while retaining vector labels. Use PDF form objects for native pages."""
    import pymupdf as fitz

    require(hasattr(fitz, "open"), "Install PyMuPDF in an isolated environment")
    mm = 72 / 25.4
    pdf = fitz.open()
    require(75 <= page_width <= 210, "Unsupported final paper width")
    boxes = []
    y = 0
    for row in rows:
        require(1 <= len(row) <= 4, "One to four panels per row")
        width = (page_width - 4 * (len(row) - 1)) / len(row) * mm
        h = 0
        for i, key in enumerate(row):
            doc = fitz.open(str(path / key / "figure.pdf"))
            require(len(doc) == 1, "Expected one PDF artboard")
            size = doc[0].rect
            scale = min(1, width / size.width)
            # Narrowing a sheet must not silently shrink type or line weights.
            require(
                scale >= 0.985,
                "Reflow panel " + key + " to its allocated width before assembly",
            )
            height = scale * size.height
            boxes.append(
                (
                    key,
                    doc,
                    fitz.Rect(
                        i * (width + 4 * mm) + (width - size.width * scale) / 2,
                        y + 12,
                        i * (width + 4 * mm) + (width + size.width * scale) / 2,
                        y + 12 + height,
                    ),
                )
            )
            h = max(h, height)
        y += h + 18
    require(y <= 260 * mm and len(boxes) <= 26, "Split the sheet to retain legibility")
    page = pdf.new_page(width=page_width * mm, height=y)
    for i, (key, doc, box) in enumerate(boxes):
        page.show_pdf_page(box, doc, 0)
        page.insert_text((box.x0, box.y0 - 4), chr(i + 97), fontname="hebo", fontsize=8)
        doc.close()
    pdf.save(str(path / (name + ".pdf")), garbage=4, deflate=True)
    page.get_pixmap(dpi=600).save(str(path / (name + ".png")))
    (path / (name + ".svg")).write_text(
        page.get_svg_image(text_as_path=False), encoding="utf8"
    )
    pdf.close()
    (path / (name + ".txt")).write_text(
        "\n\n".join(
            chr(i + 97) + "  " + (path / k / "caption.txt").read_text(encoding="utf8")
            for i, (k, _, _) in enumerate(boxes)
        ),
        encoding="utf8",
    )
    return {
        "width_mm": page_width,
        "height_mm": y / mm,
        "panels": {k: list(b) for k, _, b in boxes},
        "review": "Inspect fonts and source scales in placed panels. Edit native sources.",
    }


def build(config, target, previous=None):
    config = Path(config).resolve()
    base = config.parent
    spec = read(config)
    target = Path(target).resolve()
    require(not target.exists(), "Choose a new snapshot")
    target.parent.mkdir(parents=True, exist_ok=True)
    prior = (
        verify(previous)
        if previous
        else dict(ids={}, frozen=[], papers={}, study=spec["study"])
    )
    require(prior["study"] == spec["study"], "Wrong study lineage")
    panels = spec["panels"]
    domains = dict(prior.get("color_domains", {}))
    domains.update(spec.get("color_domains", {}))
    decisions = {}
    ids = {}
    rebuild = []
    for key, item in panels.items():
        safe(key)
        j = dict(item)
        domain = j.pop("color_domain", None)
        if domain:
            safe(domain)
            if domain not in domains:
                if __package__:
                    from .studio import plan
                else:
                    from studio import plan
                proposal = plan(j, base)
                names = proposal["groups"]
                colors = proposal["_v4"]["palette"]
                require(
                    names and len(names) == len(colors),
                    "Need a categorical project palette",
                )
                domains[domain] = dict(zip(names, colors))
            require(
                not j.get("colors") or j["colors"] == domains[domain],
                "Inconsistent color mapping",
            )
            j["colors"] = domains[domain]
        if j.pop("shared_colors", False):
            j["colors"] = spec["colors"]
        files = local(base, j["files"])
        if "audit" in j:
            files.update(local(base, {"audit": j["audit"]}))
        ids[key] = fingerprint([j, {k: sha(p) for k, p in files.items()}])
        require(
            list(ids.values()).count(ids[key]) == 1,
            "Duplicate panel without new evidence",
        )
        decisions[key] = j
        if ids[key] != prior["ids"].get(key):
            rebuild.append(key)
    sheets = spec.get("sheets", {})
    for name, rows in sheets.items():
        safe(name)
        keys = sum(rows, [])
        require(
            name not in panels
            and keys
            and len(keys) == len(set(keys))
            and set(keys) <= panels.keys(),
            "Missing or repeated evidence",
        )
    conflict = set(prior["frozen"]) & (
        set(rebuild) | (prior["ids"].keys() - panels.keys())
    )
    require(not conflict, "Frozen dependencies: " + str(sorted(conflict)))
    require(
        not set(prior["frozen"]) - set(spec.get("frozen", []))
        or spec.get("unfreeze_reason", "").strip(),
        "Document unfreeze in a separate snapshot",
    )
    require(set(spec.get("frozen", [])) <= panels.keys(), "Unknown frozen panel")
    with TemporaryDirectory(dir=target.parent) as tmp:
        stage = Path(tmp) / "build"
        stage.mkdir()
        for key, j in decisions.items():
            if key not in rebuild:
                shutil.copytree(Path(previous) / key, stage / key)
            elif "audit" in j:
                copy_seurat(base, stage / key, j)
            else:
                run_request(j, base, stage / key)
        papers = {}
        for name, rows in sheets.items():
            page_width = spec.get("sheet_widths", {}).get(name, 183)
            if (
                prior["papers"].get(name, {}).get("width_mm") == page_width
                and not (set(sum(rows, [])) & set(rebuild))
                and prior["papers"].get(name, {}).get("layout") == rows
            ):
                for ext in [".png", ".pdf", ".svg", ".txt"]:
                    shutil.copyfile(Path(previous) / (name + ext), stage / (name + ext))
                papers[name] = prior["papers"][name]
            else:
                papers[name] = dict(layout=rows, **sheet(stage, name, rows, page_width))
        save(stage / "project.json", spec)
        events = {}
        for k in rebuild:
            new = read(stage / k / "result.json")["metrics"]
            old = (
                read(Path(previous) / k / "result.json")["metrics"]
                if k in prior["ids"]
                else {}
            )
            events[k] = dict(
                changed_fields=sorted(
                    i for i in set(old) | set(new) if old.get(i) != new.get(i)
                ),
                before=prior["ids"].get(k),
                after=ids[k],
            )
            if k in prior["ids"]:
                from PIL import Image, ImageOps

                proof = Image.new("RGB", (1000, 500), "white")
                for n, src in enumerate([Path(previous), stage]):
                    with Image.open(src / k / "figure.png") as im:
                        proof.paste(
                            ImageOps.pad(im.convert("RGB"), (500, 500), color="white"),
                            (500 * n, 0),
                        )
                proof.save(stage / (k + "-diff.png"))
        save(
            stage / "changes.json",
            dict(
                rebuilt=rebuild,
                reused=sorted(panels.keys() - set(rebuild)),
                diff=events,
                removed=sorted(prior["ids"].keys() - panels.keys()),
            ),
        )
        if __package__:
            from .revision import dependencies
        else:
            from revision import dependencies
        dependencies(stage, spec, read(stage / "changes.json"))
        save(
            stage / "lock.json",
            dict(
                study=spec["study"],
                color_domains=domains,
                ids=ids,
                papers=papers,
                hashes=index(stage),
                frozen=spec.get("frozen", []),
                parent=sha(Path(previous) / "lock.json") if previous else None,
            ),
        )
        verify(stage)
        stage.rename(target)
    return rebuild


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("project")
    p.add_argument("dest")
    p.add_argument("--previous")
    a = p.parse_args()
    print(build(a.project, a.dest, a.previous))
