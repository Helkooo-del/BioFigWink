"""Render a selection from prepared public jobs and keep all failed attempts."""

import argparse
import json
import sys
import time
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("data", type=Path)
parser.add_argument("out", type=Path)
parser.add_argument("--only", nargs="+")
parser.add_argument("--width", type=int)
parser.add_argument(
    "--skill", type=Path, default=Path(__file__).resolve().parents[2] / "biofigwink"
)
args = parser.parse_args()
sys.path.insert(0, str(args.skill / "scripts"))
import render

jobs = sorted(
    p
    for p in args.data.glob("*-[12].json")
    if not args.only or p.stem.rsplit("-", 1)[0] in args.only
)
if not jobs:
    raise ValueError("No matching jobs")
args.out.mkdir(exist_ok=False, parents=True)
errors = []
for file in jobs:
    name = file.stem
    if args.width:
        job = json.loads(file.read_text(encoding="utf8"))
        job["width_mm"] = args.width
        file = file.with_name(name + f"-{args.width}.json")
        if file.exists():
            if json.loads(file.read_text(encoding="utf8")) != job:
                raise ValueError("Conflicting revision " + file.name)
        else:
            file.write_text(
                json.dumps(job, indent=2, ensure_ascii=False), encoding="utf8"
            )
    t = time.perf_counter()
    try:
        rec = render.run(file, args.out / name)
        row = dict(
            name=name, structure=rec["structure"], flags=rec["flags"], mm=rec["size_mm"]
        )
        if rec["flags"]:
            errors.append(name)
    except Exception as e:
        row = dict(name=name, error=str(e))
        errors.append(name)
    row["seconds"] = round(time.perf_counter() - t, 2)
    print(row, flush=True)
    with (args.out / "runs.jsonl").open("a", encoding="utf8") as f:
        print(json.dumps(row, ensure_ascii=False), file=f)
if errors:
    raise SystemExit("Inspect " + str(errors))
