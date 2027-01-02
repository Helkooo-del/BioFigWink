"""Audited open layouts. Call from a local, reviewed plotting script, never a data file.
A design can have any number of axes. Each option must preserve the source measurements.
"""

from pathlib import Path
import warnings
import json, tempfile, shutil, hashlib
from dataclasses import dataclass
import numpy as np
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.collections import PathCollection, LineCollection, QuadMesh
from matplotlib.lines import Line2D
from matplotlib.image import AxesImage
from matplotlib.container import BarContainer
from PIL import Image, ImageOps

if __package__:
    from . import cns_atlas, proof_review, publication, printproof, mark_record, studio
else:
    import cns_atlas, proof_review, publication, printproof, mark_record, studio


@dataclass(frozen=True)
class Option:
    name: str
    rationale: str
    height_mm: float
    draw: object


def arr(x):
    a = np.ma.asarray(x, dtype=float).filled(np.nan)
    if not a.size or not np.isfinite(a).any() or np.isinf(a).any():
        raise ValueError("Empty or invalid observations")
    return a


def fingerprint(x):
    a = np.ascontiguousarray(arr(x), dtype="<f8")
    return hashlib.sha256(str(a.shape).encode() + a.tobytes()).hexdigest()


def extract(mark, measure, fig):
    # No raw arrays are admitted in place of displayed evidence.
    artists = list(mark.patches) if isinstance(mark, BarContainer) else [mark]
    for a in artists:
        if (
            a.axes not in fig.axes
            or a not in a.axes.get_children()
            or not a.get_visible()
            or not a.axes.get_visible()
            or a.get_alpha() == 0
        ):
            raise ValueError("Datum missing from visible artboard")
    if isinstance(mark, BarContainer):
        if measure == "values":
            return arr(
                [
                    p.get_height() if mark.orientation == "vertical" else p.get_width()
                    for p in artists
                ]
            )
        if measure == "bounds":
            return arr(
                [
                    [
                        p.get_x(),
                        p.get_y(),
                        p.get_x() + p.get_width(),
                        p.get_y() + p.get_height(),
                    ]
                    for p in artists
                ]
            )
    if isinstance(mark, (QuadMesh, AxesImage)) and measure == "values":
        return arr(mark.get_array())
    if isinstance(mark, LineCollection) and measure == "segments":
        return arr(mark.get_segments())
    if isinstance(mark, PathCollection) and measure == "values":
        return arr(mark.get_array())
    if isinstance(mark, (PathCollection, Line2D)):
        if isinstance(mark, Line2D):
            coords = arr(mark.get_xydata())
            if mark.get_linestyle() in ("None", None, "") and mark.get_marker() in (
                "None",
                None,
                "",
            ):
                raise ValueError("Invisible line")
        else:
            coords = arr(mark.get_offsets())
            if np.any(mark.get_sizes() <= 0):
                raise ValueError("Invisible points")
        if measure in ("x", "y", "xy"):
            if measure != "xy" and np.any(
                np.isfinite(coords[:, int(measure == "y")])
                & ~np.isfinite(coords).all(axis=1)
            ):
                raise ValueError("A finite value has no displayed position")
            pos = coords[np.isfinite(coords).all(axis=1)]
            if not len(pos):
                raise ValueError("No complete coordinates")
            tr = (
                mark.get_offset_transform()
                if isinstance(mark, PathCollection)
                else mark.get_transform()
            )
            physical = tr.transform(pos)
            if not np.isfinite(physical).all():
                raise ValueError("Off-scale point")
            bounds = mark.axes.get_window_extent()
            if np.any(physical < np.array([bounds.x0, bounds.y0]) - 1) or np.any(
                physical > np.array([bounds.x1, bounds.y1]) + 1
            ):
                raise ValueError("Observation outside plotted range")
            return coords if measure == "xy" else coords[:, int(measure == "y")]
    raise ValueError(
        "Incompatible measure and artist. Supply an independent native check for other layers."
    )


class Ledger:
    """Explicitly name the measurements the comparison depends on. Never infer them from the graph."""

    def __init__(self, expected):
        if not expected or any(
            not isinstance(k, str) or not k.strip() for k in expected
        ):
            raise ValueError("Name the evidence.")
        self.expected = {k: arr(x).copy() for k, x in expected.items()}
        self.hashes = {k: fingerprint(x) for k, x in self.expected.items()}

    def compare(self, fig, bindings):
        if set(bindings) != set(self.expected):
            raise ValueError(
                "Missing or extra evidence: " + str(set(bindings) ^ set(self.expected))
            )
        checks = {}
        for key, value in bindings.items():
            mark, measure = value
            actual = extract(mark, measure, fig)
            expected = self.expected[key]
            if (
                fingerprint(expected) != self.hashes[key]
                or actual.shape != expected.shape
                or not np.allclose(
                    actual, expected, rtol=1e-9, atol=1e-11, equal_nan=True
                )
            ):
                raise ValueError("Data or row order changed: " + key)
            checks[key] = {
                "measure": measure,
                "shape": list(expected.shape),
                "source": self.hashes[key],
                "artist": fingerprint(actual),
            }
        return checks


def _safe(name):
    if (
        not isinstance(name, str)
        or not name
        or not all(c.isalnum() or c in "_-" for c in name)
        or len(name) > 60
    ):
        raise ValueError("Use a short, local option name")
    return name


def _preview(folder):
    with Image.open(folder / "figure.png") as im:
        im.thumbnail((1150, 1100))
        im.convert("RGB").save(folder / "proof.png")
        ImageOps.grayscale(im).save(folder / "grayscale.png")


def _deduplicate(book, index):
    """Different layout names can resolve to the same pixels. Show such a proof once."""
    seen = {}
    for key, entry in index["options"].items():
        if entry["state"] != "inspect":
            continue
        with Image.open(book / key / "figure.png") as im:
            rgb = im.convert("RGB")
            digest = hashlib.sha256(str(rgb.size).encode() + rgb.tobytes()).hexdigest()
        if digest in seen:
            entry.update(state="identical", same_as=seen[digest])
        else:
            seen[digest] = key
    index["distinct_proofs"] = len(seen)


def _archive(src, folder, recipe):
    out = folder / "source"
    out.mkdir()
    for role, p in src.items():
        if (
            p.name.casefold() in ("request.json", "recipe.py")
            or (out / p.name).exists()
        ):
            raise ValueError("Use distinct source names")
        shutil.copyfile(p, out / p.name)
    shutil.copyfile(recipe, out / "recipe.py")


def compose(req, base, target, *, measure, options, recipe, legend, alt, validate=None):
    """measure(files) returns expected arrays keyed by biological identity.
    draw(fig,files,design) returns the actual (artist, measure) for each key.
    validate(fig,files) checks scientific constraints beyond those arrays.
    """
    dest = Path(target).resolve()
    base = Path(base).resolve()
    if dest.exists():
        raise ValueError("Use a new book directory")
    if not req.get("files") or not all(
        str(z or "").strip()
        for z in [req.get("source"), req.get("prompt"), legend, alt]
    ):
        raise ValueError(
            "Supply the source, research question, caption and alternative text."
        )
    direction = req.get("art_direction", {})
    if not all(
        str(direction.get(k, "")).strip()
        for k in ("intent", "reader", "unit", "comparison")
    ):
        raise ValueError(
            "State reading intent, target observation, unit and comparison"
        )
    style = cns_atlas.plan(direction)
    options = list(options)
    if not options or len({_safe(x.name).casefold() for x in options}) != len(options):
        raise ValueError("Give each design its own name")
    recipe = Path(recipe).resolve(strict=True)
    files = studio.local(base, req["files"])
    sha = proof_review.digest
    matches = {k: sha(f) for k, f in files.items()}
    width = float(req["width_mm"])
    if not 30 <= width <= 400:
        raise ValueError("Check physical width")
    ledger = Ledger(measure(dict(files)))
    index = dict(
        source=matches,
        expected=ledger.hashes,
        recipe=sha(recipe),
        design=style,
        options={},
    )
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as temp:
        top = Path(temp) / "book"
        top.mkdir()
        for opt in options:
            if not opt.rationale.strip() or not 20 <= opt.height_mm <= 400:
                raise ValueError("Describe the layout and specify its height")
            folder = top / opt.name
            folder.mkdir()
            with mpl.rc_context(), warnings.catch_warnings():
                warnings.filterwarnings("error", message="Glyph .* missing from font.*")
                publication.apply_style(chinese=bool(req.get("chinese")))
                fig = plt.figure(
                    figsize=(width / 25.4, opt.height_mm / 25.4), layout="constrained"
                )
                try:
                    from copy import deepcopy

                    marks = opt.draw(fig, dict(files), deepcopy(style))
                    fig.canvas.draw()
                    checks = ledger.compare(fig, marks)
                    extras = validate(fig, dict(files)) if validate else []
                    if validate and (
                        not isinstance(extras, list)
                        or not all(isinstance(x, str) and x for x in extras)
                    ):
                        raise ValueError(
                            "Return names of actually completed validations"
                        )
                    layout = printproof.measure(fig)
                    if layout["overflow"] or layout["collision_candidates"]:
                        index["options"][opt.name] = dict(
                            state="reflow", layout=layout, rationale=opt.rationale
                        )
                        fig.savefig(folder / "reflow.png", dpi=150)
                        continue
                    if fig.get_layout_engine():
                        fig.set_layout_engine("none")
                    qc = publication.export_figure(
                        fig,
                        folder / "figure",
                        (width, opt.height_mm),
                        sources=files.values(),
                        bar_outline=req.get("bar_outline", "preserve"),
                        review={"min_pt": 6, "min_dpi": 300},
                    )
                    fig.canvas.draw()
                    if checks != ledger.compare(fig, marks):
                        raise ValueError("Geometry changed after export")
                    if validate and validate(fig, dict(files)) != extras:
                        raise ValueError("Native checks changed after export")
                    mark_record.capture(fig, folder)
                    _preview(folder)
                    (folder / "caption.txt").write_text(
                        legend.strip() + "\n" + req["source"].strip() + "\n",
                        encoding="utf8",
                    )
                    (folder / "alt.txt").write_text(alt.strip() + "\n", encoding="utf8")
                    _archive(files, folder, recipe)
                    request = dict(req, files={k: p.name for k, p in files.items()})
                    proof_review.write(folder / "source/request.json", request)
                    plan = dict(
                        width_mm=width,
                        observations={k: dict(sha256=x) for k, x in matches.items()},
                        backend="authored",
                        art_direction=style,
                    )
                    result = dict(
                        design="authored",
                        layout=layout,
                        checks=checks,
                        flags=qc["screening"]["flags"],
                        metrics=dict(source_audit=dict(checks=list(checks) + extras)),
                        rationale=opt.rationale,
                    )
                    proof_review.write(folder / "decision.json", plan)
                    proof_review.write(folder / "result.json", result)
                    page = proof_review.prepare(folder, req, plan, result)
                    index["options"][opt.name] = dict(
                        state="inspect",
                        rationale=opt.rationale,
                        files=page["sha256"],
                        height_mm=opt.height_mm,
                    )
                finally:
                    plt.close(fig)
        if matches != {k: sha(p) for k, p in files.items()} or index["recipe"] != sha(
            recipe
        ):
            raise ValueError("Source changed while composing.")
        _deduplicate(top, index)
        proof_review.write(top / "book.json", index)
        top.rename(dest)
    return index


def explore(request, base, target):
    """Compare layouts using one frozen measurement, processing method and table."""
    from copy import deepcopy

    req = deepcopy(request)
    variants = req.pop("alternatives")
    if len(variants) < 2 or not req.get("analysis"):
        raise ValueError(
            "Declare the comparison and at least two alternatives before exploring placement."
        )
    # The caller cannot override the scientific question, method or data per design.
    dst = Path(target).resolve()
    if dst.exists():
        raise ValueError("Use a fresh output")
    dst.parent.mkdir(exist_ok=True, parents=True)
    names = [_safe(v["name"]).casefold() for v in variants]
    if len(set(names)) != len(names):
        raise ValueError("Duplicate option names")
    fixed = {
        k: proof_review.digest(p)
        for k, p in studio.local(Path(base).resolve(), req["files"]).items()
    }
    index = dict(source=fixed, analysis=req["analysis"], options={})
    requests = []
    for variant in variants:
        if (
            set(variant) != {"name", "rationale", "layout"}
            or not variant["rationale"].strip()
        ):
            raise ValueError("Each alternative needs a name, rationale and layout")
        layout = variant["layout"]
        if not layout or set(layout) - {"legend", "canvas", "structure"}:
            raise ValueError(
                "Change placement only. Keep source, labels, scales and method fixed."
            )
        job = deepcopy(req)
        job.setdefault("art_direction", {}).update(layout)
        if "canvas" in layout and "companion" not in job["analysis"]:
            raise ValueError("A sheet placement needs a companion")
        if job in requests:
            raise ValueError("These requests are identical")
        requests.append(job)
    with tempfile.TemporaryDirectory(dir=dst.parent) as tmp:
        book = Path(tmp) / "proofs"
        book.mkdir()
        for item, job in zip(variants, requests):
            leaf = book / item["name"]
            try:
                r = studio.run_request(job, base, leaf)
            except ValueError as exc:
                if not any(
                    s in str(exc).lower()
                    for s in (
                        "allocated width",
                        "layout needs reflow",
                        "layout unresolved",
                        "preserve both panels",
                        "legend placement",
                        "reflow to a wider",
                    )
                ):
                    raise
                index["options"][item["name"]] = dict(
                    state="reflow", error=str(exc), rationale=item["rationale"]
                )
                continue
            record = json.loads((leaf / "visual_review.json").read_bytes())
            if record["source_hashes"] != fixed:
                raise ValueError("Inputs changed")
            index["options"][item["name"]] = dict(
                state="inspect",
                files=record["sha256"],
                rationale=item["rationale"],
                height_mm=record["height_mm"],
            )
        _deduplicate(book, index)
        proof_review.write(book / "book.json", index)
        book.rename(dst)
    return index
