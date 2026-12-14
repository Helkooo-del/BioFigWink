"""Compare reviewed designs on the same evidence. No inferred review scores."""
import math
import json
import argparse
from pathlib import Path

WEIGHTS = {"message":25, "data_fit":20, "legibility":20, "economy":15,
           "layout":10, "color":10}
GATES = ("science", "complete", "honest", "readable")


def choose(rows):
    if not rows:
        raise ValueError("No candidates")
    ranked, blocked, names = [], [], set()
    for row in rows:
        name = row["name"]
        if not name or name in names:
            raise ValueError("Provide unique names")
        names.add(name)
        failed = [k for k in GATES if row.get(k) is not True]
        if failed:
            blocked.append({"name":name, "unresolved":failed})
            continue
        scores = row["scores"]
        if not row.get("reason", "").strip():
            raise ValueError("Provide visual evidence for each eligible candidate")
        if set(scores) != set(WEIGHTS) or not all(type(v) in (int,float)
                and math.isfinite(v) and 0 <= v <= 5 for v in scores.values()):
            raise ValueError("Each design criterion needs a score from 0 to 5")
        total = sum(scores[k]*weight for k,weight in WEIGHTS.items())/5
        ranked.append({"name":name, "total":round(total,2),
                       "reason":row["reason"], "scores":scores})
    ranked.sort(key=lambda r:(-r["total"],-r["scores"]["data_fit"],
                              -r["scores"]["legibility"]))
    return dict(ranked=ranked, blocked=blocked, action="review" if ranked else "redesign")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("json_file")
    print(json.dumps(choose(json.loads(Path(p.parse_args().json_file).read_text(
        encoding="utf-8-sig"))), indent=2, ensure_ascii=False))
