"""Find independent paper leads. Overview tags never verify a specific panel."""

import argparse
import json
from pathlib import Path

ATLAS = Path(__file__).resolve().parents[1] / "references" / "atlas.json"
ALIASES = {"independent": "distribution", "composite": "design"}
# Link a reviewed region to a specific purpose only where it was checked.
DETAILS = {
    "paired": {("10501318", 4), ("7772752", 4)},
    "dose": {("11779641", 4)},
    "forest": {("12092251", 4)},
    "flow": {("7267778", 2), ("11147770", 3), ("7445430", 1)},
    "mechanism": {("7617692", 7), ("13097791", 1)},
    "differential": {("10518256", 2), ("12847955", 4)},
    "blot": {("7612807", 2), ("11864979", 4), ("9912939", 1)},
    "survival": {("7008247", 2), ("9455620", 2), ("7655621", 4)},
    "field": {("12830778", 2), ("8260207", 6), ("10940163", 5)},
    "structure": {("12727532", 5), ("7617805", 2)},
    "correlation": {("7927916", 2)},
    "embedding": {("10212768", 2), ("9684070", 1)},
    "markers": {("7618239", 1), ("12416883", 4)},
    "histology": {("10119023", 1)},
    "spatial": {("11978512", 2), ("10555836", 4)},
    "distribution": {("8989647", 1), ("11628400", 1)},
}


def lookup(design, limit=3, *, journal=None, year=None):
    if not isinstance(limit, int) or not 1 <= limit <= 1000:
        raise ValueError("Use a limit between 1 and 1000")
    key = ALIASES.get(design, design)
    checks = {(r["doi"],r["fig"]): r for r in json.loads((ATLAS.parent / "readings.json").read_bytes())}
    matches = []
    for paper in json.loads(ATLAS.read_bytes()):
        if journal and paper["journal"].casefold() != journal.casefold():
            continue
        if year and paper["year"] != year:
            continue
        for figure in paper["figures"]:
            pair = (paper["pmc"][3:], figure["number"])
            panel = pair in DETAILS.get(key, set()) or key == figure.get("purpose", "") and bool(key)
            if not panel and key not in figure["crosscheck"]:
                continue
            link = f"https://pmc.ncbi.nlm.nih.gov/articles/{paper['pmc']}/#{figure['anchor']}"
            rec = {
                "doi": paper["doi"],
                "journal": paper["journal"],
                "year": paper["year"],
                "url": link,
                "figure": figure["number"],
                "whole_figure_samples": figure["ink"],
                "evidence": "figure_lead",
            }
            if "cues" in figure:
                rec["caption_cues"] = figure["cues"]
            if panel:
                rec.update(figure["detail"], evidence="panel_observation")
            inspected = checks.get((paper["doi"],figure["number"]))
            if inspected:
                rec["separate_panel_reading"] = {k:inspected[k] for k in
                    ("panel","question","style","transfer","avoid","review_flags")}
            matches.append(rec)
    # Prefer specific observations. Diversify journals without demoting stronger evidence.
    picks, seen, journals = [], set(), set()
    for strength in ("panel_observation", "figure_lead"):
        for diversify in (True, False):
            for row in matches:
                if row["doi"] in seen or row["evidence"] != strength:
                    continue
                if diversify and row["journal"] in journals:
                    continue
                picks.append(row)
                seen.add(row["doi"])
                journals.add(row["journal"])
                if len(picks) == limit:
                    return picks
    return picks


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("design")
    parser.add_argument("--limit", type=int, default=3)
    parser.add_argument("--journal")
    parser.add_argument("--year", type=int)
    print(json.dumps(lookup(**vars(parser.parse_args())), indent=2, ensure_ascii=False))
