"""Run the portable CLI jobs without changing inputs. Keep failed first drafts."""

import argparse
import json
import sys
from pathlib import Path
from time import perf_counter

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("inputs", type=Path)
parser.add_argument("output", type=Path)
parser.add_argument(
    "--skill", type=Path, default=Path(__file__).resolve().parents[2] / "biofigwink"
)
parser.add_argument("--width", type=int)
args = parser.parse_args()
sys.path.insert(0, str(args.skill / "scripts"))
from render import run

args.output.mkdir(exist_ok=False, parents=True)
errors = 0
for kind in ("paired", "trace", "embedding", "field"):
    for index in (1, 2):
        name = f"{kind}-{index}"
        job = args.inputs / (name + ".json")
        if args.width is not None:
            spec = json.loads(job.read_text(encoding="utf8"))
            spec["width_mm"] = args.width
            job = args.inputs / (name + f"-{args.width}.json")
            if job.exists():
                if json.loads(job.read_text(encoding="utf8")) != spec:
                    raise ValueError(f"Existing width override differs: {job.name}")
            else:
                with job.open("x", encoding="utf8") as f:
                    json.dump(spec, f, ensure_ascii=False)
        start = perf_counter()
        try:
            result = run(job, args.output / name)
            row = {k: result[k] for k in ("metrics", "flags", "structure")}
        except Exception as error:
            row = {"error": str(error)}
            errors += 1
        row.update(name=name, seconds=round(perf_counter() - start, 3))
        print(row, flush=True)
        with (args.output / "runs.jsonl").open("a", encoding="utf8") as f:
            print(json.dumps(row, ensure_ascii=False), file=f)
if errors:
    raise SystemExit(1)
