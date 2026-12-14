"""Copy prepared inputs into a new folder and remove hand-set layout choices."""

import json
import shutil
import sys
from pathlib import Path

root, out = map(Path, sys.argv[1:])
out.mkdir(exist_ok=False, parents=True)
for kind in ("paired", "trace", "field", "embedding"):
    for i in (1, 2):
        name = f"{kind}-{i}.json"
        job = json.loads((root / name).read_text(encoding="utf8"))
        job["kind"] = "auto"
        job.pop("accent", None)
        if kind == "embedding":
            job.pop("palette")
        if kind == "field" and i == 1:
            for channel in job["channels"]:
                channel.pop("color")
        files = (
            [c["file"] for c in job["channels"]] if kind == "field" else [job["file"]]
        )
        for path in set(files):
            shutil.copyfile(root / path, out / path)
        (out / name).write_text(
            json.dumps(job, indent=2, ensure_ascii=False), encoding="utf8"
        )
