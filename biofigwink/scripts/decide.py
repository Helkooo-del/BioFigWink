"""Offline figure decisions for the assistant. Inputs are semantic roles, never chart names."""

import argparse
import json
from pathlib import Path

if __package__:
    from .atlas import lookup
    from .evidence import contract, retrieve, art_direction
    from .workflow import workflow
else:
    from atlas import lookup
    from evidence import contract, retrieve, art_direction
    from workflow import workflow

LIBRARY = Path(__file__).resolve().parents[1] / "references" / "decisions.json"


def decide(design, goal=None, files=(), *, verified=False, export_only=False, width_mm=None, groups=None, terms=None):
    """Return a reading list, a competing layout and limits. No text-mined visual claims."""
    if design == "distribution":
        design = "independent"
    index = json.loads(LIBRARY.read_text(encoding="utf-8"))
    candidates = []
    for item in index["routes"]:
        if item["design"] != design or (goal and item["goal"] != goal):
            continue
        entry = dict(item)
        if design == "embedding":
            entry["feature_review"] = {
                "when": "Multiple features on one embedding",
                "check": "For feature maps on one embedding, match coordinates and expression by unique ID even after reordering points. Lock limits and aspect. Share a color scale for magnitude comparisons only with matching units and transforms. Disclose clipping. Label independent scales and compare spatial patterns only.",
                "helper": "scripts/feature_check.py::audit_features",
            }
        entry["decision_rule"] = contract(design, item["goal"])
        facts = {k:v for k,v in {"width_mm":width_mm,"groups":groups,"terms":terms}.items() if v is not None}
        entry["art"] = art_direction(design, item["goal"], facts)
        refs = []
        for citation in entry.pop("panels"):
            code, figure = citation.split(" ", 1)
            refs.append({"url": index["sources"][code], "figure": figure})
        candidates.append({**entry, "references": refs})
    return {
        "workflow": workflow(design, files, verified=verified, export_only=export_only),
        "readout": [r["readout"] for r in candidates],
        "status": "inspect_panels" if candidates else "search_required",
        "candidates": candidates,
        "related_figures": lookup(design) if candidates else [],
        "region_leads": retrieve(design=design, limit=2) if candidates else [],
        "scope": "Check the panel, units, denominator and scale before transfer.",
        "visual_review": "pending",
    }


def change_view(count, width_mm, requested="auto"):
    """Conservative draft heuristic, not a publisher standard."""
    if requested not in {"auto", "ranked", "ecdf"} or count < 1:
        raise ValueError("Expected complete pairs and auto, ranked or ecdf")
    if requested != "auto":
        return requested
    return "ecdf" if (width_mm - 17) / count < 0.6 else "ranked"


def paired_review(pairs, width_mm, goal):
    """Check scale, density and ambiguities before selecting a draft."""
    record = decide("paired", goal)
    if not record["candidates"]:
        raise ValueError("Unknown paired reader goal")
    if not pairs:
        raise ValueError("No complete observations")
    changes = [b - a for _, a, b in pairs]
    notes = []
    if len(set(changes)) == 1:
        notes.append("No variation in change. A ranked view has no ordering advantage.")
    if any(len({row[j] for row in pairs}) < len(pairs) for j in (1, 2)):
        notes.append(
            "Tied endpoints. Check multiplicity and do not move measured values."
        )
    if goal == "change" and (width_mm - 17) / len(pairs) < 0.6:
        notes.append(
            "Small estimated bar pitch. Compare a distribution of differences at final size."
        )
    if goal == "levels_and_change" and 4.1 * len(pairs) + 22 > 200:
        notes.append("Long paired rows. Compare an alternative with a shared scale.")
    record["review"] = notes
    return record


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("design")
    parser.add_argument("goal", nargs="?")
    parser.add_argument("--files", nargs="*", default=[])
    parser.add_argument("--export-only", action="store_true")
    parser.add_argument("--verified", action="store_true")
    parser.add_argument("--width-mm", type=float)
    parser.add_argument("--groups", type=int)
    parser.add_argument("--terms", nargs="+")
    args = parser.parse_args()
    print(json.dumps(decide(**vars(args)), ensure_ascii=False, indent=2))
