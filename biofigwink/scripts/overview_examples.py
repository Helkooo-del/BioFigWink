"""Retrieve open article locations by visual task. Never infer a causal relation from layout."""

import argparse
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "references"
FAMILIES = (
    "matched views",
    "single scene",
    "context and detail",
    "ordered path",
    "multiple modules",
)


def find(layout, journal="", aspect=1.0, limit=3):
    if layout not in FAMILIES or not (0 < aspect < 10) or not (1 <= limit <= 30):
        raise ValueError("Check layout, target aspect and result count")
    cards = json.loads((ROOT / "overview-patterns.json").read_bytes())
    notes = {r["doi"]: r for r in cards["examples"].values()}
    with (ROOT / "overview-index.csv").open(encoding="utf8", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["layout"] == layout]
    group = cards["groups"][layout]
    if len(rows) != group["n"]:
        raise ValueError("Incomplete source index")

    def rank(row):
        return (
            bool(journal) and journal.casefold() != row["journal"].casefold(),
            row["doi"] not in notes,
            abs(math.log(float(row["aspect"]) / aspect))
            + abs(float(row["ink"]) - group["ink"][1]),
            row["doi"],
        )

    results = []
    for row in sorted(rows, key=rank)[:limit]:
        ref = notes.get(row["doi"])
        if ref and ref["sha"] != row["sha"]:
            raise ValueError("Source mismatch")
        results.append(
            dict(
                doi=row["doi"],
                article="https://pmc.ncbi.nlm.nih.gov/articles/PMC" + row["pmc"] + "/",
                journal=row["journal"],
                layout=layout,
                review=ref["review"]
                if ref
                else "Thumbnail classification only. Inspect before transferring details.",
            )
        )
    return results


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("layout", choices=FAMILIES)
    cli.add_argument("--journal", default="")
    cli.add_argument("--aspect", type=float, default=1)
    cli.add_argument("--limit", type=int, default=3)
    print(json.dumps(find(**vars(cli.parse_args())), indent=2))
