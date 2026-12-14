"""Cache only the versioned additional public files needed by the real-data suite."""

from pathlib import Path
import hashlib
import json
import time
import argparse
from urllib.request import Request, urlopen


def fetch(root, offline=False):
    root.mkdir(parents=True, exist_ok=True)
    for name, row in json.loads(
        Path(__file__).with_name("sources.json").read_text()
    ).items():
        path = root / name
        cached = path.exists()
        if not cached and offline:
            raise FileNotFoundError(name)
        if cached:
            data = path.read_bytes()
        else:
            for attempt in range(3):
                try:
                    with urlopen(
                        Request(row["url"], headers={"User-Agent": "BioFigWink/1.0"}),
                        timeout=90,
                    ) as response:
                        data = response.read(150_000_001)
                    break
                except OSError:
                    if attempt == 2:
                        raise
                    time.sleep(2 + attempt)
        if hashlib.sha256(data).hexdigest() != row["sha256"]:
            raise ValueError("Unexpected source revision for " + name)
        if not cached:
            path.write_bytes(data)
        print(name, "verified")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--offline", action="store_true")
    args = p.parse_args()
    fetch(args.folder, args.offline)
