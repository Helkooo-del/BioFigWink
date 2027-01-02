"""Retrieve verified panel decisions by reading task, not paper name or natural language."""

from functools import lru_cache
import json, itertools
from pathlib import Path
import numpy as np

INTENTS = (
    "comparison",
    "distribution",
    "trajectory",
    "association",
    "composition",
    "matrix",
    "localization",
    "mechanism",
)
STRUCTURES = ("aligned", "overlay", "facets", "context", "paired", "direct")
ENCODINGS = ("categorical", "sequential", "diverging", "neutral", "channels")
ATLAS = Path(__file__).resolve().parents[1] / "references" / "cns_atlas.json"


@lru_cache(maxsize=1)
def entries():
    return json.loads(ATLAS.read_bytes())["panels"]


def retrieve(intent, encoding=None, structure=None, limit=4):
    """Prioritize equivalent reading tasks. On sparse coverage, identify analogies explicitly."""
    for val, legal in [
        (intent, INTENTS),
        (encoding, ENCODINGS),
        (structure, STRUCTURES),
    ]:
        if val is not None and val not in legal:
            raise ValueError("Unknown visual role: " + str(val))
    if not intent or not 1 <= limit <= 30:
        raise ValueError("Select an intent and 1–30 references")
    ranked = []
    for card in entries():
        matches = [
            k
            for k, z in dict(
                intent=intent, encoding=encoding, structure=structure
            ).items()
            if z and card[k] == z
        ]
        if "intent" not in matches and len(matches) < 2:
            continue
        ranked.append(dict(card, matches=matches, analogy="intent" not in matches))
    result = []
    seen = set()
    layouts = set()
    while ranked and len(result) < limit:
        best = max(
            ranked,
            key=lambda r: (
                not r["analogy"],
                r["structure"] not in layouts,
                len(r["matches"]),
                r["journal"] not in seen,
            ),
        )
        result.append(best)
        seen.add(best["journal"])
        layouts.add(best["structure"])
        ranked.remove(best)
    return result


def _defaults(family, view, n):
    task = next(
        (
            role
            for role, ks in [
                ("matrix", {"cluster", "similarity", "markers", "contact"}),
                (
                    "localization",
                    {
                        "identity",
                        "feature",
                        "spatial",
                        "blot",
                        "field",
                        "registration",
                        "coexpression",
                        "backbone",
                        "residue",
                    },
                ),
                (
                    "trajectory",
                    {
                        "trajectory",
                        "dose",
                        "kinetics",
                        "cycle",
                        "survival",
                        "response",
                        "profile",
                        "variability",
                        "followup",
                        "availability",
                    },
                ),
                ("distribution", {"box", "histogram", "ecdf", "violin", "pixels"}),
                (
                    "association",
                    {
                        "association",
                        "ma",
                        "pca",
                        "roc",
                        "precision",
                        "volcano",
                        "calibration",
                        "standard",
                        "change",
                    },
                ),
                ("composition", {"composition", "parent", "intersection"}),
            ]
            if family in ks
        ),
        "comparison",
    )
    if family == "registration":
        encoding = "channels"
    elif family == "cluster" and view != "raw":
        encoding = "diverging"
    elif family in {"markers", "similarity", "feature", "cluster", "spatial"}:
        encoding = "sequential"
    elif family in {"field", "blot"}:
        encoding = "neutral"
    else:
        encoding = "categorical" if n > 1 else "neutral"
    return task, encoding


def lightness(colors):
    x = np.array([[int(c[k : k + 2], 16) for k in (1, 3, 5)] for c in colors]) / 255.0
    y = np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
    return y @ np.array([0.2126, 0.7152, 0.0722])


def palette_report(colors):
    # A triage signal, not a pass mark or a substitute for actual colour proofs.
    if not colors:
        return {}
    from matplotlib.colors import to_hex

    colors = list(map(to_hex, colors))
    L = lightness(colors)
    out = dict(
        white_contrast=[round(float(x), 2) for x in 1.05 / (L + 0.05)], gray_pairs=[]
    )
    for i, j in itertools.combinations(range(len(colors)), 2):
        if abs(L[i] - L[j]) < 0.065:
            out["gray_pairs"].append([i, j])
    return out


def plan(direction, family=None, view=None, n=0):
    d = dict(direction or {})
    allowed = {
        "intent",
        "encoding",
        "structure",
        "reader",
        "comparison",
        "unit",
        "context",
        "references",
        "transfer",
        "axis_labels",
        "legend",
        "palette_from",
        "canvas",
        "focus",
    }
    if set(d) - allowed:
        raise ValueError(
            "Unknown art direction field: " + str(sorted(set(d) - allowed))
        )
    intent, color = _defaults(family, view, n)
    task = d.get("intent", intent)
    role = d.get("encoding", color)
    layout = d.get("structure")
    cards = retrieve(task, role, layout)
    chosen = d.get("references", [])
    if chosen:
        if not isinstance(chosen, list) or not str(d.get("transfer") or "").strip():
            raise ValueError("State the transferable design and its limit.")
        refs = {a["id"]: a for a in entries()}
        if not set(chosen) <= set(refs):
            raise ValueError("Unknown reference ID")
        cards = [dict(refs[i], analogy=refs[i]["intent"] != task) for i in chosen]
    if d.get("legend", "auto") not in ("auto", "right", "top"):
        raise ValueError("Choose top, right or auto for the key")
    labels = d.get("axis_labels", {})
    if (
        not isinstance(labels, dict)
        or set(labels) - {"x", "y"}
        or any(
            not isinstance(text, str) or not text.strip() for text in labels.values()
        )
    ):
        raise ValueError(
            "Display labels must be non-empty. Preserve units and direction."
        )
    if d.get("canvas", "auto") not in ("auto", "row", "stack"):
        raise ValueError("Unknown sheet placement")
    return dict(
        intent=task,
        encoding=role,
        structure=layout,
        brief=d,
        candidates=cards,
        use="Consult the involved panel and method. Transfer only what the measurement supports.",
        missing_analogue=not any(not c["analogy"] for c in cards),
    )


def inks(card, n):
    """Only use explicitly identified categorical data inks. Never use a plot background as a swatch."""
    if card["encoding"] != "categorical" or n < 2:
        return []
    pool = card.get("data_inks", [])
    if len(pool) < n:
        return []
    pool = [c for c in pool if palette_report([c])["white_contrast"][0] >= 2.6]
    if len(pool) < n:
        return []

    def separation(subset):
        from matplotlib.colors import to_rgb

        rgb = np.array([to_rgb(c) for c in subset])
        # Compare distances in original RGB, approximated red-green deficiencies and gray.
        try:
            from colorspacious import cspace_convert

            sets = [cspace_convert(rgb, "sRGB1", "CAM02-UCS")]
            for cv in ["deuteranomaly", "protanomaly"]:
                sim = cspace_convert(
                    rgb, {"name": "sRGB1+CVD", "cvd_type": cv, "severity": 90}, "sRGB1"
                )
                sets.append(cspace_convert(np.clip(sim, 0, 1), "sRGB1", "CAM02-UCS"))
            return min(
                float(np.linalg.norm(s[i] - s[j]))
                for s in sets
                for i, j in itertools.combinations(range(n), 2)
            )
        except ImportError:
            return min(
                100 * float(np.linalg.norm(rgb[i] - rgb[j]))
                for i, j in itertools.combinations(range(n), 2)
            )

    best = max(itertools.combinations(pool, n), key=separation)
    return list(best) if separation(best) > 10 else []


def bind(design, direction, k, v, groups, width, locked, monochrome, engine):
    record = plan(direction, k, v, len(groups))
    design["art_direction"] = record
    d = record["brief"]
    if d.get("palette_from"):
        if locked or monochrome or record["encoding"] != "categorical":
            raise ValueError(
                "Do not recolor a locked, monochrome or noncategorical scale"
            )
        chosen = next(
            (a for a in record["candidates"] if a["id"] == d["palette_from"]), None
        )
        if not chosen or not d.get("transfer"):
            raise ValueError(
                "Choose a documented reference and explain colour transfer"
            )
        colors = inks(chosen, len(groups))
        if not colors:
            raise ValueError(
                "Insufficient distinct data inks. Select a different reference or encoding."
            )
        design["palette"] = colors
        design["transferred"].append("verified categorical data inks")
    if engine == "r" and (
        d.get("axis_labels") or d.get("legend") or d.get("palette_from")
    ):
        raise ValueError(
            "Set native labels through data and native colours through colors. Reopen the R object to check."
        )
    record["color_check"] = palette_report(design.get("palette", []))
    if record["color_check"].get("gray_pairs"):
        design["visual"]["review"].append(
            "Inspect legend mapping in grayscale. Use position, direct labels, line patterns or distinct marks."
        )
    record["width_mm"] = float(width)
    return record


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("intent", choices=INTENTS)
    ap.add_argument("--encoding", choices=ENCODINGS)
    ap.add_argument("--structure", choices=STRUCTURES)
    ap.add_argument("--limit", type=int, default=4)
    print(json.dumps(retrieve(**vars(ap.parse_args())), indent=2, ensure_ascii=False))
