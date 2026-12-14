"""Probe the legacy tidy-table profiler. No LLM or custom chart authoring here."""

import json
import sys
from pathlib import Path
from time import perf_counter

root, skill = map(Path, sys.argv[1:])
sys.path.insert(0, str(skill / "scripts"))
from figure_data import profile

for k in ("paired", "trace", "embedding", "field"):
    for i in (1, 2):
        name = f"{k}-{i}"
        job = json.loads((root / (name + ".json")).read_text(encoding="utf8"))
        row = {"case": name}
        start = perf_counter()
        if k == "field":
            row["status"] = "outside CSV profiler"
        else:
            kwargs = dict(
                paired=dict(design="paired", group=job.get("condition")),
                trace=dict(design="longitudinal", x=job.get("time")),
                embedding=dict(design="unknown", x="x", group="group"),
            )[k]
            result = profile(
                root / job["file"], job.get("value", "y"), unit=job["id"], **kwargs
            )
            row.update(
                rows=result["rows"],
                warnings=result["warnings"],
                shared=result["ids_in_all_conditions"],
                seconds=round(perf_counter() - start, 5),
            )
        print(json.dumps(row))
