"""Before drawing, choose only those panel analogies supported for this exact view.

The caller owns data validation and entity locks. This module never changes values,
coordinates, units, intervals, tests, censoring, image LUTs or gate geometry.
"""

import json
import math
import re
from functools import lru_cache
from pathlib import Path

_REF = Path(__file__).resolve().parents[1] / "references"

# These are print-oriented implementations of color roles, not colors sampled from
# a paper. Keep identity keys in the same order across identity and composition.
_INKS = {
    "identity": ("#276CAE", "#C03F69", "#178766", "#CE781E", "#8156AE", "#388C9F"),
    "block": ("#494F59", "#3978B5", "#BC5244", "#247F67", "#8555A8", "#B5741B"),
    "distribution": ("#8252A3", "#23846B", "#C85152", "#4C6BAA", "#BB781F", "#964E74"),
    "outcome": ("#AF395B", "#1F7892", "#9F6418", "#684F98", "#32834B", "#4C5364"),
    "groups": ("#295D92", "#B33E52", "#228263", "#74579D", "#B56920", "#397F9E"),
}
_EXTRA = (
    "#79622C",
    "#D07299",
    "#4A6323",
    "#474968",
    "#AD572A",
    "#626C72",
    "#579DC3",
    "#673943",
    "#9882BE",
    "#508E32",
)
# These views use discrete x labels. Their final angle belongs to the
# rendered proof, since a request alone gives neither glyph widths nor limits.
_AUTO_TICKS = {
    "column": "mean_sd median_range",
    "grouped": "bars contrast",
    "box": "quartiles letter",
    "violin": "density rain",
    "paired": "slope",
    "composition": "counts",
    "availability": "coverage",
    "parent": "nested fraction",
    "intersection": "exclusive inclusive jaccard",
    "classification": "rates",
    "forest": "observed",
    "residue": "nearest",
}

_CATEGORICAL = {
    "column": "mean_sd median_range",
    "grouped": "bars interaction",
    "box": "quartiles letter",
    "violin": "density rain ridge",
    "paired": "slope",
    "histogram": "count probability pooled",
    "ecdf": "below above quantile",
    "identity": "classes facets",
    "composition": "share counts",
    "pca": "scores",
    "survival": "km risk loss hazard",
    "followup": "reverse rug exit",
    "classification": "scores",
}

# An explicit contradiction always defeats a visual analogy, even with an exact
# search term. Unknown facts do not establish data validity. The owning reader
# still checks its input contract before drawing.
_REQUIRE = {
    "independent": "column grouped violin box",
    "matched": "paired change association",
    "shared_times": "trajectory availability",
    "ordered": "dose response standard cycle variability",
    "transformed": "cytometry channel",
    "verified_domain": "cytometry channel",
    "parent_verified": "parent",
    "shared_coordinates": "identity feature",
    "disjoint": "composition",
    "measured_zeros": "markers",
    "registered": "spatial registration",
    "symmetric": "similarity",
    "adjusted": "volcano",
    "standardized": "cluster",
    "held_out": "roc precision classification calibration",
    "roi": "field blot",
    "contiguous": "blot",
}
_FORBID = {
    "paired": "column grouped violin box",
    "competing_events": "survival followup",
    "interpolated": "spatial",
    "pooled": "parent",
}


@lru_cache(maxsize=1)
def _rules():
    rows = json.loads((_REF / "paper-rules.json").read_bytes())
    index = {}
    for row in rows:
        for view in row["views"]:
            key = (row["family"], view)
            if key in index:
                raise ValueError(f"Duplicate panel rule {key}")
            index[key] = row
    return index


@lru_cache(maxsize=1)
def _keywords():
    items = json.loads((_REF / "regions.json").read_bytes())["records"]
    return {r["id"]: _words(r["terms"]) for r in items}


def _words(value):
    if isinstance(value, str):
        value = [value]
    return set(re.findall(r"[\w-]{2,}", " ".join(map(str, value or ())).casefold()))


def _source_list(rule, facts):
    words = _words(facts.get("terms"))
    # The short list has already passed view and input checks. Rerank within
    # this list only. Do not introduce papers via a shared word or software name.
    rows = list(rule["sources"])
    if words:
        rows.sort(key=lambda row: -len(_keywords()[row["id"]] & words))
    return [
        dict(
            r,
            property=rule["property"],
            avoid=rule["avoid"],
            basis=rule["basis"],
            requires=list(rule["requires"]),
        )
        for r in rows
    ]


def _conflicts(family, view, facts):
    problems = []
    for table, bad in ((_REQUIRE, False), (_FORBID, True)):
        for key, families in table.items():
            if (key, family, view) in {
                ("roi", "field", "full"),
                ("standardized", "cluster", "raw"),
                ("symmetric", "similarity", "tree"),
            }:
                continue
            if family in families.split() and facts.get(key) is bad:
                problems.append(f"{key}={bad}")
    if family == "paired" and facts.get("paired") is False:
        problems.append("paired=False")
    return problems


def _inputs(facts):
    width = float(facts.get("width_mm", 89))
    if not math.isfinite(width) or width <= 0:
        raise ValueError("width_mm must be finite and positive")
    groups = facts.get("groups", 1)
    names = []
    if isinstance(groups, (list, tuple)):
        names = [str(name) for name in groups]
        groups = len(names)
    if isinstance(groups, bool) or not isinstance(groups, int) or groups < 1:
        raise ValueError("groups must be a positive integer or a list of names")
    labels = facts.get("labels") or names
    if isinstance(labels, str):
        labels = [labels]
    longest = max((len(str(n)) for n in labels), default=6)
    density = facts.get("density", 0.45)
    if isinstance(density, str):
        density = {
            "high": 0.9,
            "dense": 0.9,
            "medium": 0.45,
            "normal": 0.45,
            "low": 0.15,
            "sparse": 0.15,
        }.get(density.casefold(), density)
    density = float(density)
    if not math.isfinite(density) or not 0 <= density <= 1:
        raise ValueError("density must be low, medium, high or between 0 and 1")
    return width, groups, longest, density


def _fit(style, width, n, longest, density):
    tight = width < 85
    # Fit legend columns from the longest label, not just the category count.
    columns = max(1, min(n, 5, int((width - 10) / (9 + longest * 1.4))))
    mark_factor = 0.71 if density >= 0.75 else 1.10 if density <= 0.2 else 1
    point = style["point_area_pt2"] * mark_factor * (0.88 if tight else 1)
    stroke = style["line_width_pt"] * (0.91 if density >= 0.75 else 1)
    result = dict(style)
    result.update(
        point_area_pt2=round(max(0.3, point), 3),
        line_width_pt=round(max(0.48, stroke), 3),
        legend_columns=columns,
        tick_angle=max(
            style["tick_angle"], 45 if n * longest * 1.45 > width - 15 else 0
        ),
        aspect=round(
            style["aspect"] * (1.10 if tight else 0.94 if width >= 165 else 1), 3
        ),
    )
    return result


def select(family, view, facts=None):
    """Return JSON-safe visual defaults, references and limits for one reader.

    Call after semantic routing and before figure construction. A conflict is
    reported separately from absence of an analogue. It needs correction at
    the reader, not a cosmetic fallback.
    """
    facts = dict(facts or {})
    width, n, longest, density = _inputs(facts)
    rule = _rules().get((family, view))
    problems = _conflicts(family, view, facts)
    reasons = []
    refs = []
    if rule:
        for key in rule["requires"]:
            if facts.get(key) is False and f"{key}=False" not in problems:
                problems.append(f"{key}=False")
        if rule["basis"] == "analogy" and facts.get("allow_analogy") is False:
            reasons.append("Cross-view styling disabled by the project.")
            rule = None
    locks = facts.get("style_locks", ())
    if not isinstance(locks, (list, tuple, set)) or not set(locks) <= {
        "aspect",
        "tick_angle",
        "point_area_pt2",
        "line_width_pt",
        "scheme",
        "cmap",
    }:
        raise ValueError("style_locks must list supported style attributes")
    categorical = view in _CATEGORICAL.get(family, "").split()
    s = {
        "point_area_pt2": 8.0,
        "line_width_pt": 0.85,
        "aspect": 0.79,
        "scheme": "groups" if categorical else None,
        "tick_angle": 0,
        "cmap": None,
    }
    if family in ("identity", "composition") and categorical:
        s["scheme"] = "identity"
    if family in ("survival", "followup"):
        s["scheme"] = "outcome"
    if family in ("cluster", "similarity", "contact", "cytometry", "roc", "pca"):
        s["aspect"] = 1.0
    elif family in ("response", "cycle", "trajectory", "dose", "variability"):
        s["aspect"] = 0.64
    if family in ("identity", "feature", "volcano", "ma"):
        s["point_area_pt2"] = 3.0
    fit = (width, n, longest, density)
    default = _fit(s, *fit)
    if problems:
        reasons.append(
            "Check these input constraints before drawing — " + ", ".join(problems)
        )
    elif rule:
        refs = _source_list(rule, facts)
        s.update({k: v for k, v in rule["changes"].items() if k not in locks})
        if rule["basis"] == "analogy":
            reasons.append(
                "Visual analogy only. Preserve the reader’s measurements and analysis."
            )
        reasons.append(rule["property"])
        if len(refs) == 1:
            reasons.append(
                "Single-paper precedent. Limit reuse to the stated visual property."
            )
    elif not reasons:
        reasons.append(
            "No approved analogy for this exact view. Use reader conventions."
        )
    fitted = _fit(s, *fit)
    if view in _AUTO_TICKS.get(family, "").split():
        default["tick_angle"] = fitted["tick_angle"] = None
        reasons.append("Fit category ticks at print size by measured label clearance.")
    if facts.get("palette_locked") or facts.get("monochrome"):
        fitted["scheme"] = None
        default["scheme"] = None
        reasons.append("Preserve the project color constraint.")
    if facts.get("cmap_locked") or facts.get("monochrome"):
        fitted["cmap"] = None
        reasons.append("Preserve the measured scale.")
    if categorical and n > 16:
        reasons.append(
            "Split or directly label categories beyond sixteen. Never recycle hues."
        )
    palette = []
    if categorical and not problems and 1 < n <= 16 and fitted["scheme"]:
        palette = list((_INKS[fitted["scheme"]] + _EXTRA)[:n])
    if density >= 0.75:
        reasons.append("Use smaller marks at high density.")
    if width < 85 or n > fitted["legend_columns"]:
        reasons.append("Allow more height or wrap long keys at final width.")
    changes = {
        k: {"default": default[k], "selected": fitted[k]}
        for k in default
        if fitted[k] != default[k]
    }
    # A matching paper is not a design basis if all of its changes were vetoed.
    if refs and not changes:
        refs = []
        reasons = ["Project constraints left no transferable panel change."]
    return {
        "family": family,
        "view": view,
        "palette": palette,
        "style": fitted,
        "references": refs,
        "reasons": reasons,
        "changes": changes,
        "conflicts": problems,
        "basis": "blocked" if problems else rule["basis"] if refs else "engineering",
        "requires": list(rule["requires"]) if rule else [],
    }
