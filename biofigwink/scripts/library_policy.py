"""Map a reader's intent to a program. Keep manually checked analogies separate from retrieval."""

import json
from functools import lru_cache
from pathlib import Path

RULES = [
    (
        "parent",
        "fraction nested load",
        6,
        "Keep the recorded parent denominator for every file.",
    ),
    (
        "identity",
        "facets classes",
        105,
        "Lock projected coordinates. Split long legends.",
    ),
    (
        "composition",
        "share counts",
        132,
        "Same category order and color as the identity layer.",
    ),
    (
        "feature",
        "signal paired_maps",
        145,
        "Use a continuous expression key independent of identity colors.",
    ),
    ("paired", "slope", 248, "Connect only genuinely matched units."),
    ("survival", "km risk", 187, "Retain group order and common time domain."),
    (
        "roc",
        "curve",
        190,
        "Keep the diagonal reference and separate the evaluation sample.",
    ),
    (
        "cluster",
        "columns rows",
        124,
        "Within-feature standardization for cross-column pattern comparison.",
    ),
    (
        "similarity",
        "correlation",
        65,
        "Use half a symmetric correlation matrix and fix limits at minus one and one.",
    ),
    (
        "spatial",
        "registered split",
        259,
        "Lock extent and direction in the tissue coordinate system.",
    ),
]


@lru_cache(maxsize=1)
def readings():
    return {
        r["id"]: r
        for r in json.loads(
            (
                Path(__file__).resolve().parents[1] / "references" / "readings.json"
            ).read_text(encoding="utf8")
        )
    }


def trace(family, view):
    for f, views, idx, action in RULES:
        if f == family and view in views.split():
            row = readings()[idx]
            if row["review_flags"] or not row["panel"]:
                raise ValueError("Recheck the design reference")
            return dict(
                scope="design only",
                record=idx,
                doi=row["doi"],
                figure=row["fig"],
                panel=row["panel"],
                action=action,
                boundary=row["avoid"],
            )
    return {"scope": "engineering default"}


def choose(family, goal, facts):
    if __package__:
        from .library_views import catalog
    else:
        from library_views import catalog
    spec = catalog()[family]
    if not isinstance(goal, str) or not goal.strip():
        raise ValueError("Supply the intended comparison")
    if family == "paired" and goal == "change":
        if facts.get("matched") is not True:
            raise ValueError("Pair identity is required")
        n = facts["units"]
        if n < 2:
            raise ValueError("Check paired units")
        return "slope" if n <= 20 else "difference" if n <= 60 else "change_cdf"
    if family == "trajectory" and goal == "growth":
        return (
            "matrix"
            if facts.get("missingness")
            else "individual"
            if facts["units"] <= 10
            else "mean"
        )
    if family == "association" and goal == "relationship":
        return "hex" if facts["units"] >= 700 else "scatter"
    if family == "feature" and goal == "localization":
        if facts["markers"] not in (1, 2):
            raise ValueError("Split larger panels or use a marker matrix")
        return "signal" if facts["markers"] == 1 else "paired_maps"
    if family == "identity" and goal == "annotation":
        return (
            "focus"
            if facts.get("focus")
            else "facets"
            if facts.get("overlap")
            else "classes"
        )
    if family == "field" and goal == "location":
        return "context" if facts.get("roi") else "full"
    if family == "survival" and goal == "probability":
        return "risk" if facts.get("risk_table") else "km"
    for name, question in spec["views"].items():
        if question.casefold() == goal.strip().casefold():
            return name
    raise ValueError(
        f"Select the reader question from {family}: {list(spec['views'].values())}"
    )


if __name__ == "__main__":
    if __package__:
        from .library_views import catalog
    else:
        from library_views import catalog
    print(json.dumps(catalog(), ensure_ascii=False, indent=2))
