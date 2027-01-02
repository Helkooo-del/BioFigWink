"""Launch R only when requested or appropriate, and verify the native result."""

from pathlib import Path
import os
import json
import shutil
import subprocess
import tempfile
import hashlib
import xml.etree.ElementTree as ET

from PIL import Image, ImageOps
from pypdf import PdfReader

if __package__:
    from .study_contract import need, read
else:
    from study_contract import need, read

VIEWS = frozenset(
    """column.mean_sd column.median_range paired.slope paired.difference
grouped.bars grouped.interaction grouped.contrast trajectory.individual trajectory.mean
trajectory.delta dose.curves dose.response identity.classes feature.signal markers.dots
composition.share composition.counts volcano.effect cluster.rows cluster.columns
survival.km survival.risk forest.wilson roc.curve""".split()
)


def locate():
    override = os.environ.get("BFW_RSCRIPT")
    if override:
        return Path(override) if Path(override).is_file() else None
    exe = shutil.which("Rscript")
    if exe:
        return Path(exe)
    if os.name == "nt":
        return next(
            iter(
                sorted(
                    (
                        Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "R"
                    ).glob("R-*/bin/Rscript.exe"),
                    reverse=True,
                )
            ),
            None,
        )


def select(req, k, v):
    key = k + "." + v
    engine = req.get("backend", "auto").casefold()
    if engine in ("r", "ggplot2", "rscript"):
        need(
            key in VIEWS,
            "No verified R renderer for this view. No conversion performed.",
        )
        return "r", "Explicit R request"
    if engine in ("matplotlib", "python"):
        return "matplotlib", "Explicit Python request"
    need(engine == "auto", "Requested native engine requires its own verified bridge")
    if req.get("facts", {}).get("project_engine", "").casefold() in (
        "r",
        "seurat",
        "ggplot2",
    ):
        if key in VIEWS and locate():
            return "r", "Continue existing R project"
        return (
            "matplotlib",
            "No local R route for this project view. Preserving analysis in Python.",
        )
    return "matplotlib", "Portable renderer for supplied material"


def dump(p, o):
    p.write_text(
        json.dumps(o, ensure_ascii=False, allow_nan=False, indent=2), encoding="utf8"
    )


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def invoke(src, job, out, reopen=False):
    cmd = locate()
    need(cmd, "Rscript unavailable. Set BFW_RSCRIPT. No native result created.")
    env = os.environ.copy()
    if os.name == "nt":
        env.update(LC_ALL=".UTF-8", LANG=".UTF-8", LC_CTYPE=".UTF-8")
    if env.get("BFW_R_LIB"):
        env["R_LIBS"] = env["BFW_R_LIB"] + os.pathsep + env.get("R_LIBS", "")
    cp = subprocess.run(
        [str(cmd), "--vanilla", str(src), str(job), str(out)]
        + (["--reopen"] if reopen else []),
        env=env,
        timeout=360,
        encoding="utf8",
        errors="replace",
        capture_output=True,
    )
    need(cp.returncode == 0, "R execution failed. " + (cp.stderr + cp.stdout)[-1800:])
    return cp.stderr + cp.stdout


def verify(job, out):
    if __package__:
        from .source_check import native
    else:
        from source_check import native
    import pandas as pd

    j = json.loads(job.read_bytes())
    d = pd.read_csv(job.parent / j["table"], dtype=str, keep_default_na=False)
    a = json.loads((out / "readback.json").read_bytes())
    need(
        a["reopened"] and (a["family"], a["view"]) == (j["family"], j["view"]),
        "Wrong R object or unverified reopen",
    )
    checks = native(j, d, a)
    xml = ET.parse(out / "figure.svg")
    labels = ["".join(el.itertext()) for el in xml.findall(".//{*}text")]
    need(any(x.strip() for x in labels), "No editable SVG labels")
    pdf = PdfReader(out / "figure.pdf")
    need(len(pdf.pages) == 1, "Multiple artboards")
    box = pdf.pages[0].mediabox
    w, h = float(box.width), float(box.height)
    need(
        abs(w * 25.4 / 72 - j["width_mm"]) < 0.5, "R width differs from requested width"
    )
    with Image.open(out / "figure.png") as im:
        need(min(im.width / w, im.height / h) * 72 >= 599, "R bitmap below 600 dpi")
        im.thumbnail((860, 860))
        need(im.convert("L").getextrema()[0] < 180, "Blank R export")
    return dict(
        science=checks,
        svg_labels=labels,
        width_mm=w * 25.4 / 72,
        height_mm=h * 25.4 / 72,
        pdf_live_text=bool((pdf.pages[0].extract_text() or "").strip()),
        raster_layers=len(xml.findall(".//{*}image")),
    )


def render(j, req, base, destination):
    dest = Path(destination).resolve()
    need(not dest.exists(), "Use a fresh destination")
    dest.parent.mkdir(exist_ok=True, parents=True)
    need(set(j["files"]) == {"table"}, "R studio requires one mapped table")
    table = (base / j["files"]["table"]).resolve()
    need(table.is_relative_to(base), "Use a local source")
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        root = Path(tmp)
        src = root / "source"
        src.mkdir()
        raw = src / j["files"]["table"]
        raw.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(table, raw)
        need(digest(raw) == j["observations"]["table"]["sha256"], "Source changed")
        dump(src / "request.json", req)
        d = read(raw, j["data"])
        d.to_csv(root / "measurements.csv", index=False, float_format="%.17g")
        spec = {k: j[k] for k in ("family", "view", "data", "width_mm", "source")}
        spec.update(
            table="measurements.csv",
            panel_reference=j["_v4"].get("panel_reference", {}),
        )
        if req.get("height_mm"):
            spec["height_mm"] = float(req["height_mm"])
        if (
            j["family"] == "column"
            and j["groups"]
            and all(g.isnumeric() for g in j["groups"])
            and not j["data"].get("xlabel")
        ):
            spec["data"] = dict(
                j["data"], xlabel=j["data"].get("group_label", j["data"]["group"])
            )
        if j["_v4"]["palette"]:
            spec["palette"] = j["_v4"]["palette"]
        job = root / "job.json"
        dump(job, spec)
        code = root / "native_r"
        shutil.copytree(
            Path(__file__).with_name("native_r"),
            code,
            ignore=shutil.ignore_patterns("__pycache__"),
        )
        folder = root / "panel"
        log = invoke(code / "render.R", job, folder)
        objects = verify(job, folder)
        for name in ("source", "measurements.csv", "native_r", "job.json"):
            (root / name).rename(folder / name)
        (folder / "run.log").write_text(log, encoding="utf8")
        with Image.open(folder / "figure.png") as im:
            im.thumbnail((800, 800))
            im.convert("RGB").save(folder / "proof.png")
            ImageOps.grayscale(im).save(folder / "grayscale.png")
        (folder / "source.txt").write_text(j["source"] + "\n", encoding="utf8")
        (folder / "alt.txt").write_text(j["caption"], encoding="utf8")
        dump(folder / "decision.json", j)
        result = dict(
            version=5,
            backend="r",
            design="library",
            objects=objects,
            structure="pass",
            flags=[],
            metrics=dict(family=j["family"], view=j["view"], n=len(d)),
            visual_review="pending",
        )
        dump(folder / "result.json", result)
        if req.get("journal"):
            if __package__:
                from .figure_check import audit
            else:
                from figure_check import audit
            dump(
                folder / "journal.json",
                audit(
                    folder,
                    req["journal"],
                    req.get("stage", "initial"),
                    req.get("article", "research"),
                ),
            )
        need(
            digest(table)
            == digest(raw if raw.exists() else folder / "source" / j["files"]["table"]),
            "Source changed",
        )
        dump(
            folder / "native.lock.json",
            {
                str(p.relative_to(folder).as_posix()): digest(p)
                for p in folder.rglob("*")
                if p.is_file()
            },
        )
        folder.rename(dest)
        return result


def reopen(folder):
    folder = Path(folder).resolve()
    for name, expected in json.loads(
        (folder / "native.lock.json").read_bytes()
    ).items():
        p = (folder / name).resolve()
        need(
            p.is_relative_to(folder) and p.is_file() and digest(p) == expected,
            "Changed native output " + name,
        )
    # Use the installed, trusted renderer, not arbitrary scripts from an imported archive.
    invoke(
        Path(__file__).with_name("native_r") / "render.R",
        folder / "job.json",
        folder,
        True,
    )
    return verify(folder / "job.json", folder)
