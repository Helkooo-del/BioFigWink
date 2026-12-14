"""Offline figure decisions for the assistant. Inputs are semantic roles, never chart names."""

import argparse
import json
from pathlib import Path

LIBRARY = Path(__file__).resolve().parents[1] / "references" / "decisions.json"


def decide(design, goal=None):
    """Return a reading list, a competing layout and limits. No text-mined visual claims."""
    index = json.loads(LIBRARY.read_text(encoding="utf-8"))
    candidates = []
    for item in index["routes"]:
        if item["design"] != design or (goal and item["goal"] != goal):
            continue
        entry = dict(item)
        refs = []
        for citation in entry.pop("panels"):
            code, figure = citation.split(" ", 1)
            refs.append({"url": index["sources"][code], "figure": figure})
        candidates.append({**entry, "references": refs})
    return {
        "status": "inspect_panels" if candidates else "search_required",
        "candidates": candidates,
        "visual_review": "pending",
    }


def paired_review(pairs, width_mm, goal):
    """Check scale, density and ambiguities before selecting a draft."""
    record = decide("paired", goal)
    if not record["candidates"]:
        raise ValueError("Unknown paired reader goal")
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
    args = parser.parse_args()
    print(json.dumps(decide(args.design, args.goal), ensure_ascii=False, indent=2))
