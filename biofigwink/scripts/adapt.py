"""Choose layouts from explicit data roles, native pixels and reviewed references."""

import json
from pathlib import Path

import numpy as np
from matplotlib.colors import to_hex, to_rgb

if __package__:
    from .visual_qc import simulations
else:
    from visual_qc import simulations

REFS = Path(__file__).resolve().parents[1] / "references" / "panels.json"
ROLES = {
    "paired": {"id", "value", "condition", "conditions"},
    "trace": {"id", "value", "time", "max_gap"},
    "embedding": {"id", "x", "y", "group"},
    "field": {"channels", "roi"},
}


def choose_kind(job):
    if job.get("kind") != "auto":
        return job["kind"]
    options = [key for key, names in ROLES.items() if names <= job.keys()]
    # Resolve existing v1 multi-file jobs by file roles and metadata together.
    # Never assume an unlabelled table is survival or an image is a blot.
    signatures = {
        'blot': ({'image'}, {'lanes','orientation','image_size'}),
        'differential': ({'data','heat','samples'}, {'conditions','gene','alpha'}),
        'distribution': ({'data'}, {'x','y','group','palette'}),
        'flow': ({'counts','events'}, {'sample','parent','population','transform','bounds'}),
        'histology': ({'image'}, {'roi'}),
        'markers': ({'data'}, {'genes','groups','units','donors'}),
        'sensor': ({'chrono','calibration','interference'}, {'readouts'}),
        'spatial': ({'image','data'}, {'genes','stain','image_size','diameter_px'}),
        'structure': ({'coordinates','overview','detail'}, {'pdb','chain'}),
        'survival': ({'data'}, {'arms','time_origin','palette'}),
    }
    if 'files' in job:
        if options or 'file' in job or not isinstance(job['files'],dict):
            raise ValueError("Mixed file and explicit roles. Resolve the design first.")
        options = [name for name,(files,roles) in signatures.items()
                   if files == set(job['files']) and roles <= job.keys()]
    if len(options) != 1:
        raise ValueError("Supply one unambiguous set of data roles or specify kind")
    return options[0]


def distinct_colors(labels, source):
    """Choose tones of sampled hues by worst-case separation in three views."""
    from colorspacious import cspace_convert

    base = np.array([to_rgb(color) for color in source])
    samples = np.vstack([base * level for level in (1, 0.84, 0.68, 0.52)])
    labs = np.array(
        [
            cspace_convert(rgb, "sRGB1", "CIELab")
            for rgb in [samples] + [rgb for _, rgb in simulations(samples)]
        ]
    )
    distances = np.linalg.norm(labs[:, :, None, :] - labs[:, None, :, :], axis=-1).min(
        axis=0
    )
    lightness = labs[0, :, 0]
    gaps = np.abs(lightness[:, None] - lightness[None, :])
    # Near-equal lightness is a separate grayscale warning, not color blindness.
    score = distances + np.minimum(gaps, 9) * 0.55
    used = []
    for _ in labels:
        candidate = (
            score[:, used].min(axis=1)
            if used
            else np.minimum(lightness, 100 - lightness)
        )
        for index in used:
            candidate[index % len(source) :: len(source)] = -1
        used.append(int(np.argmax(candidate)))
    return {label: to_hex(samples[k]) for label, k in zip(labels, used)}


def adapt(job, groups=None):
    kind = choose_kind(job)
    focus = job.get("reader_goal") if kind == "paired" else None
    ref = next(
        item
        for item in json.loads(REFS.read_text(encoding="utf8"))
        if item["kind"] == kind
        and item.get("focus") == (focus if focus in ("change", "levels") else None)
    )
    if __package__:
        from .evidence import art_direction
    else:
        from evidence import art_direction
    goal = {"paired":focus or "levels_and_change", "embedding":"identity",
            "trace":"course", "field":"localization"}[kind]
    if kind == "paired" and goal not in {"change","levels","levels_and_change"}:
        goal = "levels_and_change"
    facts = {"width_mm":job.get("width_mm")}
    if kind == "embedding" and groups is not None:
        facts["groups"] = len(set(groups))
    plan = art_direction(kind,goal,facts)
    colors = ref["colors"]
    additions = {}
    if kind in ("paired", "trace") and "accent" not in job:
        additions["accent"] = colors[0]
    if kind == "embedding" and "palette" not in job:
        labels = sorted(set(groups))
        if not labels or len(labels) > len(colors):
            raise ValueError(
                "No matching reference palette. Supply a complete group palette"
            )
        if len(labels) <= 5:
            additions["palette"] = dict(zip(labels, plan["adapted_colours"], strict=True))
        else:
            additions["palette"] = distinct_colors(labels, colors)
    if kind == "field" and not all("color" in c for c in job["channels"]):
        if len(job["channels"]) != 2 or any("color" in c for c in job["channels"]):
            raise ValueError(
                "Specify all channel colors for partial mappings or three channels"
            )
        # Assign by verified stain identity, never by the position of DAPI.
        names = [c.get("label", "").strip().casefold() for c in job["channels"]]
        if "dapi" in names and set(names) & {"fitc", "nf-κb", "nf-kb", "nfκb", "nfkb", "gfp", "egfp"}:
            colors = ["#285aff" if name == "dapi" else "#00ff00" for name in names]
            ref = dict(ref, panel="NF-κB localization, Fig 5b",
                       url="https://pmc.ncbi.nlm.nih.gov/articles/PMC4707368/#fig5",
                       notes="Display adaptation only. DAPI blue, second signal green. Confirm stain identity.",
                       colors=colors)
        additions["channels"] = [
            dict(c, color=color) for c, color in zip(job["channels"], colors)
        ]
    if kind == "embedding":
        rgb = [
            to_rgb(color)
            for color in additions.get("palette", job.get("palette", {})).values()
        ]
        if len(set(rgb)) != len(rgb):
            raise ValueError("Indistinguishable group colors")
    selection = {"kind": kind, "color_source": "job", "automatic": list(additions)}
    selection["art"] = plan
    if kind == "embedding" and "palette" in additions and len(additions["palette"]) <= 5:
        selection["palette_basis"] = plan["evidence"]
    if kind in ("paired","trace") and "accent" in additions:
        selection["rendered_accent_source"] = ref["panel"]
    if additions or kind == "trace":
        selection["reference"] = ref
    if additions:
        selection["color_source"] = "reference adaptation"
    resolved = {**job, **additions, "kind": kind}
    if kind == "trace":
        resolved["_aspect"] = ref["aspect"]
    return resolved, selection


def field_layout(w, cols, width, height, r, s, minimum):
    """Physical sizes for full and detail images. Keep all input pixels."""
    if minimum <= 0 or not np.isfinite(minimum):
        raise ValueError("Invalid minimum native dpi")
    margin, gap = 1.5, 1.5
    cell = (w - 2 * margin - gap * (cols - 1)) / cols

    def dpi(a, b):
        return min(25.4 * width / a, 25.4 * r / b)

    stacked = dpi(cell, cell)
    if stacked >= minimum:
        return "rows", cell, cell, stacked
    span = (w - 2 * margin - (cols - 1) * 3.2) / cols - 1
    # Pair each image with its crop. Keep the original magnification order.
    detail = min(span * (r / s) / (width / height + r / s), 25.4 * r / (minimum + 1))
    full = span - detail
    if (
        detail >= 10
        and full >= 10
        and detail / r > full / width
        and dpi(full, detail) > stacked
    ):
        return "pairs", full, detail, stacked
    return "rows", cell, cell, stacked
