"""Translate confirmed biological questions into panel roles. No feature inference."""

from functools import lru_cache

import numpy as np
from matplotlib.colors import to_rgb, to_hex

if __package__:
    from . import evidence, intent, visual_qc
else:
    import evidence, intent, visual_qc
need = intent.need


def panel(record, letter, applied):
    region = evidence.read("regions")["records"][record]
    detail = evidence.read("readings")[record]
    need(
        region["doi"] == detail["doi"] and not detail["review_flags"],
        "Check reference before use",
    )
    return dict(
        doi=region["doi"],
        figure=detail["fig"],
        panel=letter,
        applied=applied,
        url="https://pmc.ncbi.nlm.nih.gov/articles/"
        + region["accession"]
        + "/#"
        + region["anchor"],
    )


def role(goal, n, groups, field_mm):
    # Eligibility is a local design policy, never a claim about an author's threshold.
    policy = {
        "expression": "dense" if n / (field_mm**2) >= 5 else "sparse",
        "markers": "long" if groups > 10 else "short",
    }.get(goal)
    cards = [
        c
        for c in evidence.read("atlas-choices")
        if c["target"] == goal and c.get("condition") == policy
    ]
    need(cards, "Missing reviewed mapping")
    refs = []
    for c in cards:
        ref = panel(c["record"], c["letter"], c["applied"])
        record = evidence.read("regions")["records"][c["record"]]
        need(
            (c["doi"], c["figure"], c["sha256"])
            == (ref["doi"], ref["figure"], record["figure_sha256"]),
            "Source identity drift",
        )
        refs.append(ref)
    result = dict(
        encoding=cards[0]["encoding"],
        references=refs,
        selection=policy or "annotated",
        expected_facet_width_mm=round(field_mm, 2),
    )
    if "ramp" in cards[0]:
        result["ramp"] = cards[0]["ramp"]
    return result


@lru_cache(maxsize=1)
def candidates():
    from colorspacious import cspace_convert

    # Spread multiple brightness tiers around a hue circle. Use actual peak separation.
    l, c, h = np.meshgrid([30, 39, 48, 57, 66, 75], [39, 54, 70], np.arange(0, 360, 7))
    a = np.deg2rad(h)
    lab = np.c_[l.ravel(), (c * np.cos(a)).ravel(), (c * np.sin(a)).ravel()]
    rgb = cspace_convert(lab, "CIELab", "sRGB1")
    rgb = rgb[np.all((rgb > 0.018) & (rgb < 0.97), axis=1)]
    rgb = np.round(rgb * 255) / 255
    light = cspace_convert(rgb, "sRGB1", "CIELab")[:, 0]
    distances = []
    for x in [rgb] + [t for _, t in visual_qc.simulations(rgb)]:
        lab = cspace_convert(x, "sRGB1", "CIELab")
        distances.append(np.linalg.norm(lab[:, None, :] - lab[None, :, :], axis=-1))
    contrast = np.abs(light[:, None] - light[None, :])
    worst = np.minimum.reduce(distances)
    benefit = 0.52 * np.minimum(distances[0], 80) + 0.48 * worst
    # Minimize ambiguous pairs across every simulated view and greyscale.
    cost = 14 * (contrast < 8).astype(float) + sum(
        19 * (d < 12).astype(float) for d in distances
    )
    return rgb, benefit, cost


def categorical(d, order):
    """Prioritize separation of groups co-located on the actual projection."""
    rgb, dist, cost = candidates()
    need(len(order) <= len(rgb), "Facet very large class sets")
    h = np.array(
        [
            np.histogram2d(
                d["x"][d["group"] == g],
                d["y"][d["group"] == g],
                bins=22,
                range=[[d[k].min(), d[k].max()] for k in ("x", "y")],
            )[0].ravel()
            for g in order
        ]
    )
    weight = h.sum(1)
    overlap = np.sqrt(h / weight[:, None])
    overlap = overlap @ overlap.T
    slots = np.argsort(-weight, kind="stable")
    chosen = []
    for k, g in enumerate(slots):
        if not k:
            ix = np.argmin(np.linalg.norm(rgb - to_rgb("#B32155"), axis=1))
        else:
            priority = 1 + 2 * overlap[g, slots[:k]]
            fitness = (dist[:, chosen] / priority).min(1) - (
                cost[:, chosen] * priority
            ).sum(1)
            fitness[chosen] = -np.inf
            ix = np.argmax(fitness)
        chosen.append(int(ix))
    return {order[g]: to_hex(rgb[v]) for g, v in zip(slots, chosen)}


def plan(spec, root):
    need(
        spec.get("design") == "embedding" and spec.get("version") == 3,
        "v3 alpha expects an embedding job",
    )
    need(
        spec.get("source", "").strip() and spec.get("caption", "").strip(),
        "Supply source and caption",
    )
    need(
        set(spec["roles"]) == {"group", "id", "x", "y"},
        "Confirm identity, coordinates and groups",
    )
    need(set(spec["files"]) == {spec["table"]}, "Use one aligned source table")
    need(
        not set(spec) & {"panels", "goal", "height_mm", "features", "ramp"},
        "Use a question, not panel overrides",
    )
    width = float(spec.get("width_mm", 178))
    need(80 <= width <= 240, "Choose a supported width (80–240 mm)")
    q = spec.get("question")
    goals = {
        "populations": ["identity"],
        "rare": ["identity", "focus"],
        "localization": ["identity", "expression"],
        "support": ["markers"],
        "atlas": ["identity", "expression", "markers"],
    }
    need(q in goals, "Confirm which biological comparison matters")
    if "identity" in goals[q]:
        need(
            spec.get("projection") in ("UMAP", "t-SNE", "PC", "Dim", "PHATE"),
            "Confirm projection method or use Dim for unnamed components",
        )
    genes = spec.get("genes", []) if "expression" in goals[q] else []
    markers = spec.get("markers", []) if "markers" in goals[q] else []
    for target, f in [("expression", genes), ("markers", markers)]:
        if target in goals[q]:
            need(
                isinstance(f, list)
                and f
                and len(set(f)) == len(f)
                and all(isinstance(x, str) and x.strip() for x in f),
                "Supply unique measured genes",
            )
            need(spec.get("unit", "").strip(), "Identify the expression layer")
    features = list(dict.fromkeys(genes + markers))
    need(
        not set(features) & {"time", "value", "condition", "dose", "low", "high"},
        "Reserved column role",
    )
    d = intent.read(dict(spec, features=features), root)
    intent.check_units(d, "identity", spec)
    idx = np.argsort(d["id"], kind="stable")
    d = {k: a[idx] for k, a in d.items()}
    need(all(np.ptp(d[k]) > 0 for k in ("x", "y")), "Degenerate embedding")
    need(
        all(np.min(d[g]) >= 0 for g in features),
        "Signed data need a different scale and detection definition",
    )
    order = intent.categories(dict(spec, goal="identity"), d)
    n = len(d["id"])
    need(
        set(spec.get("scales", {})) <= set(goals[q]) & {"expression", "markers"},
        "Unexpected scale override",
    )
    need(set(spec.get("labels", {})) <= set(order), "Unknown class label")
    palette = {}
    if "identity" in goals[q]:
        palette = spec.get("palette") or categorical(d, order)
        need(
            set(order) == set(palette),
            "Supply complete project colours or leave unspecified",
        )
        palette = {k: to_hex(v) for k, v in palette.items()}
        need(
            len(set(palette.values())) == len(order)
            and "#ffffff" not in palette.values(),
            "Invisible or duplicated class colours",
        )
    items = []
    for target in goals[q]:
        j = dict(spec, goal=target, features=[], palette=palette)
        facet = width
        if target == "expression":
            if __package__:
                from .atlas_views import grid
            else:
                from atlas_views import grid
            facet = width * 0.535 - 4 if width >= 142 else width
            cols, _ = grid(len(genes), facet, np.ptp(d["y"]) / np.ptp(d["x"]))
            facet /= cols
        r = role(target, n, len(order), facet)
        r["task"] = target
        r["conditions"] = dict(width_mm=width, n=n, groups=len(order))
        if target == "focus":
            if "highlight" in spec:
                selected = spec["highlight"]
            else:
                p = spec.get("rare_below")
                need(
                    p is not None and 0 < p <= 1,
                    "Confirm a fraction threshold or named groups",
                )
                selected = [g for g in order if np.mean(d["group"] == g) < p]
            need(
                isinstance(selected, list)
                and 0 < len(selected) <= 8
                and len(set(selected)) == len(selected)
                and set(selected) <= set(order),
                "No matching classes or more than eight. Check target or split the figure.",
            )
            j.update(highlight=selected)
        elif target == "expression":
            need(1 <= len(genes) <= 12, "Split into pages of at most twelve genes")
            j.update(
                features=genes,
                limits=spec.get("limits", [0, max(float(d[k].max()) for k in genes)]),
            )
            need(
                len(j["limits"]) == 2
                and j["limits"][0] == 0
                and np.isfinite(j["limits"]).all()
                and j["limits"][1] > 0,
                "Need nonnegative scale starting at 0",
            )
        elif target == "markers":
            j["features"] = markers
            t = j.get("detected_above")
            need(
                t is not None and np.isfinite(t) and t >= 0,
                "Confirm detection threshold for this layer",
            )
        if "ramp" in r:
            ramp = spec.get("scales", {}).get(target, r["ramp"])
            need(
                len(ramp) >= 2
                and np.all(np.diff(visual_qc.luminance([to_rgb(c) for c in ramp])) < 0),
                "Scale must darken with expression",
            )
            r["ramp"] = list(ramp)
            r["origin"] = (
                "project"
                if target in spec.get("scales", {})
                else "adapted hues and local contrast"
            )
        if target == "identity":
            r["origin"] = (
                "project"
                if spec.get("palette")
                else "local palette optimized for nearby classes"
            )
        items.append((j, d, order, r))
    return width, items
