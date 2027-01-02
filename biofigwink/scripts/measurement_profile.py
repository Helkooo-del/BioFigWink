"""Describe real measurements and the final drawing surface. Never parse the prompt."""

import json
from pathlib import Path
from functools import lru_cache
import numpy as np

DOMAINS = {
    "structure": {"contact", "geometry", "residue", "backbone"},
    "matrix": {
        "cluster",
        "similarity",
        "pca",
        "intersection",
        "markers",
        "ma",
        "ranking",
        "volcano",
        "multiplicity",
    },
    "spatial": {
        "field",
        "registration",
        "spatial",
        "coexpression",
        "feature",
        "identity",
        "blot",
        "pixels",
        "profile",
        "composition",
    },
}


@lru_cache(maxsize=1)
def evidence():
    p = Path(__file__).resolve().parents[1] / "references" / "panel_guidance.json"
    return json.loads(p.read_bytes()) if p.is_file() else []


def extent(values):
    """Full limits plus a robust central span. No trimming of plotted data."""
    x = np.asarray(values, float).ravel()
    x = x[np.isfinite(x)]
    if not len(x):
        return {"finite": 0}
    lo, q1, mid, q3, hi = np.quantile(x, [0, 0.25, 0.5, 0.75, 1])
    return dict(
        finite=int(len(x)),
        limits=[float(lo), float(hi)],
        median=float(mid),
        iqr=float(q3 - q1),
        zero_fraction=float(np.mean(x == 0)),
        central_fraction=float((q3 - q1) / (hi - lo)) if hi > lo else None,
        repeated_fraction=1 - len(np.unique(x)) / len(x),
    )


def profile(k, op, data, o, width, files, facts):
    domain = next((name for name, ks in DOMAINS.items() if k in ks), "experimental")
    report = dict(
        domain=domain,
        width_mm=float(width),
        measures={},
        review=[],
        operations=[],
        references=[
            {
                key: r[key]
                for key in ("doi", "panel", "url", "apply", "avoid")
                if key in r
            }
            for r in evidence()
            if r["domain"] == domain
        ],
        scope="Domain analogues; inspect before transferring a design.",
    )
    flags = report["review"]
    if data is None:
        if "image" in files:
            report["image_pixels"] = files["image"].get("shape")
        return report
    report["rows"] = len(data)
    for role in ["x", "y", "total"]:
        if o.get(role) and o[role] in data:
            info = extent(data[o[role]])
            report["measures"][role] = info
            if (
                info.get("central_fraction") is not None
                and info["central_fraction"] < 0.05
            ):
                flags.append(
                    role
                    + " concentrated relative to full extent. Preserve extremes and inspect the occupied region."
                )
    if o.get("group") in data:
        g = data[o["group"]].astype(str)
        counts = g.value_counts()
        report["groups"] = {str(n): int(val) for n, val in counts.items()}
        report["dominant_share"] = float(counts.max() / len(g))
        if len(counts) > 1 and counts.max() > 8 * counts.min():
            flags.append(
                "Uneven groups. Check sparse classes and retain the actual denominators."
            )
    if o.get("id") in data:
        ids = data[o["id"]]
        report["distinct_units"] = int(ids.nunique())
        if o.get("x") in data and k in (
            "trajectory",
            "dose",
            "availability",
            "kinetics",
        ):
            levels = len(o.get("visits", data[o["x"]].unique()))
            report["scheduled_or_observed_levels"] = levels
            report["missing_unit_levels"] = int(
                ids.nunique() * levels - len(data.drop_duplicates([o["id"], o["x"]]))
            )
    if (
        k in ("identity", "feature", "spatial", "coexpression", "association")
        and o.get("x")
        and o.get("y")
    ):
        xy = data[[o["x"], o["y"]]].to_numpy(float)
        dx, dy = np.ptp(xy, axis=0)
        report["data_aspect"] = float(dy / dx) if dx else None
        # Physical occupancy of a 2.5 mm grid. This is diagnostic; never subsample.
        bins = int(np.clip(width / 2.5, 12, 100))
        grid = np.histogram2d(*xy.T, bins=bins)[0]
        report["bin_occupancy"] = float(np.mean(grid > 0))
        report["max_points_per_bin"] = int(grid.max())
    if k in ("markers", "spatial", "identity", "coexpression", "feature") and o.get(
        "features"
    ):
        ft = data[o["features"]].to_numpy(float)
        report["detected_per_feature"] = dict(
            zip(o["features"], map(int, (ft > 0).sum(0)))
        )
        if len(o["features"]) == 2 and op in ("joint", "coincident"):
            states = np.bincount(
                (ft[:, 0] > 0).astype(int) + 2 * (ft[:, 1] > 0), minlength=4
            )
            report["detection_states"] = states.tolist()
            if max(states) / len(ft) > 0.8:
                flags.append(
                    "One state dominates. Inspect minority positions and zero categories."
                )
    if k in ("cluster", "intersection", "pca", "similarity"):
        report["matrix_shape"] = [len(data), len(data.columns) - 1]
        if k == "cluster":
            if len(data) > 5000:
                raise ValueError(
                    "Dense all-pairs hierarchical clustering needs a reviewed feature set or a scalable specialist workflow. Keep the source intact."
                )
            if len(data) > 65:
                flags.append("Use a row key table instead of crowding all row labels.")
    if facts.get("full_domain") is True:
        report["full_domain"] = True
    return report


def style(j, report, k, op, groups, width):
    """Scale with physical display and information density, not study identity."""
    s = j["style"]
    edits = report["operations"]
    base = float(s["aspect"])
    if k in {
        "column",
        "violin",
        "histogram",
        "box",
        "association",
        "classification",
        "paired",
        "parent",
        "grouped",
        "roc",
        "precision",
        "forest",
        "ecdf",
        "composition",
        "change",
        "kinetics",
        "survival",
        "standard",
    }:
        # Allow enough height for points, labels and intervals without a poster-sized plot.
        s["aspect"] = float(np.clip(base, 0.53, 0.92 if width < 100 else 0.72))
    if k in {
        "trajectory",
        "dose",
        "response",
        "variability",
        "followup",
        "availability",
    }:
        s["aspect"] = float(np.clip(base, 0.48, 0.76 if width < 115 else 0.61))
    if k in {"geometry", "contact", "residue", "backbone"}:
        if op in ("step", "bend", "degree", "distances"):
            s["aspect"] = float(np.clip(51 / width, 0.37, 0.66))
    if (
        k in {"identity", "feature"}
        and report.get("data_aspect")
        and op not in {"facets", "paired_maps"}
    ):
        s["aspect"] = float(np.clip(report["data_aspect"] * 0.85 + 0.12, 0.55, 1.05))
    if k == "cluster":
        nr, nc = report["matrix_shape"]
        s["aspect"] = float(
            np.clip((18 + min(156, 3.45 * nr)) / width, 0.53, min(2.3, 190 / width))
        )
    if k in {"intersection", "pca"} and op in {
        "variance",
        "jaccard",
        "inclusive",
        "exclusive",
    }:
        s["aspect"] = float(np.clip(54 / width, 0.42, 0.74))
    if k in {"calibration", "roc", "precision"} and op in {
        "reliability",
        "curve",
        "pr",
        "gain",
    }:
        s["aspect"] = 0.95
    if k == "composition" and op == "share" and not groups:
        s["aspect"] = 0.46
    if base != s["aspect"]:
        edits.append("Height fitted to physical width and mark structure.")
    if k in (
        "association",
        "volcano",
        "ma",
        "multiplicity",
        "change",
        "standard",
    ) and report.get("rows"):
        n = report["rows"]
        limit = (width * 2.8346) ** 2 * s["aspect"] * 0.13 / n
        s["point_area_pt2"] = float(min(s["point_area_pt2"], max(0.35, limit)))
    if k in {"identity", "feature"}:
        n = report["rows"]
        s["point_area_pt2"] = float(np.clip(width**2 * 0.8 / n, 0.18, 9))
    if k == "composition" and op == "share" and len(groups) <= 5:
        s["aspect"] = float(np.clip(0.24 + len(groups) * 0.052, 0.4, 0.7))
    if k in ("cluster", "similarity") and op not in ("tree",):
        s["tick_angle"] = 0


def probability_window(x, y, full=False):
    """Joint bounds for fractions related by the identity function. All values stay visible."""
    vals = np.r_[x, y]
    if not np.isfinite(vals).all() or np.any((vals < 0) | (vals > 1)):
        raise ValueError("Expected finite probabilities in [0, 1].")
    lo, hi = float(vals.min()), float(vals.max())
    if full or hi - lo > 0.56:
        return (0.0, 1.0)
    pad = max(0.035, 0.09 * (hi - lo))
    left = max(0.0, np.floor((lo - pad) * 20) / 20)
    right = min(1.0, np.ceil((hi + pad) * 20) / 20)
    return float(left), float(right)
