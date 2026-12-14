"""Independent development check of the two output sizes. Requires PyMuPDF."""

import csv
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

import pymupdf


def require(test, context):
    if not test:
        raise ValueError(context)


def fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def counts(job, folder):
    if "channels" in job:
        return dict(roi=job["roi"], channels=len(job["channels"]))
    with (folder / job["file"]).open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    key = job["id"]
    if "condition" in job:
        a, b = job["conditions"]

        def arm(group):
            return {
                r[key]: float(r[job["value"]])
                for r in rows
                if r[job["condition"]] == group
            }

        x, y = arm(a), arm(b)
        require(x.keys() == y.keys() and len(rows) == 2 * len(x), "Invalid matching")
        return dict(
            pairs=len(x),
            positive=sum(y[k] > v for k, v in x.items()),
            negative=sum(y[k] < v for k, v in x.items()),
            equal=sum(y[k] == v for k, v in x.items()),
        )
    if "time" in job:
        series = defaultdict(list)
        for row in rows:
            series[row[key]].append(float(row[job["time"]]))
        result = {}
        for k, ts in series.items():
            times = sorted(ts)
            require(len(set(ts)) == len(ts), "Repeated timestamp")
            result[k] = dict(
                observations=len(ts),
                breaks=sum(b - a > job["max_gap"] for a, b in zip(times, times[1:])),
            )
        return dict(series=result)
    require(len({r[key] for r in rows}) == len(rows), "Repeated barcode")
    return dict(cells=len(rows), groups=dict(Counter(r[job["group"]] for r in rows)))


def audit(root, folder, name, width):
    out = folder / name
    spec = root / f"{name}-{width}.json"
    job = json.loads(spec.read_text(encoding="utf8"))
    result = json.loads((out / "result.json").read_text(encoding="utf8"))
    require(result["job_sha256"] == fingerprint(spec), name + " job")
    require(result["kind"] == name.split("-")[0], name + " role detection")
    require(result["structure"] == "pass" and not result["flags"], name + " screening")
    for k, v in counts(job, root).items():
        require(result["metrics"][k] == v, name + " " + k)
    files = {c["file"] for c in job["channels"]} if "channels" in job else {job["file"]}
    require(
        {n: fingerprint(root / n) for n in files} == result["inputs"],
        name + " fingerprint",
    )
    for ext in ("svg", "pdf", "png"):
        require(
            fingerprint(out / f"figure.{ext}") == result["outputs"][ext],
            name + " " + ext,
        )
    svg = ET.parse(out / "figure.svg").getroot()
    require(
        abs(float(svg.attrib["width"].removesuffix("pt")) * 25.4 / 72 - width) < 0.01,
        name + " SVG width",
    )
    png = pymupdf.Pixmap(str(out / "figure.png"))
    require(abs(png.width - width * 600 / 25.4) < 1.1, name + " PNG width")
    summary = dict(
        name=name,
        width_mm=width,
        verified_counts=True,
        colors=result["design"]["color_source"],
    )
    with pymupdf.open(out / "figure.pdf") as doc:
        page = doc[0]
        require(
            len(doc) == 1 and abs(page.rect.width * 25.4 / 72 - width) < 0.01,
            name + " PDF width",
        )
        require(page.get_text().strip(), name + " PDF text")
        if "channels" in job:
            images = page.get_image_info()
            cols = len(job["channels"]) + 1
            expected = [tuple(result["metrics"]["pixels"]), tuple(job["roi"][2:])]
            require(
                Counter((x["width"], x["height"]) for x in images)
                == Counter(expected * cols),
                name + " PDF native pixels",
            )
            dpi = []
            for x in images:
                rect = pymupdf.Rect(x["bbox"])
                dpi.append(
                    min(x["width"] * 72 / rect.width, x["height"] * 72 / rect.height)
                )
            require(min(dpi) >= job.get("min_native_dpi", 300), name + " PDF dpi")
            summary.update(
                layout=result["metrics"]["layout"], pdf_min_dpi=round(min(dpi), 1)
            )
    if "palette" in result["design"]:
        checks = result["design"]["color_checks"]
        if checks:
            key = result["group_key"]
            require(
                key["structure"] == "pass" and not key["flags"], name + " group key"
            )
            for ext, sha in key["outputs"].items():
                require(
                    fingerprint(out / f"groups.{ext}") == sha,
                    name + " group key " + ext,
                )
            with pymupdf.open(out / "groups.pdf") as doc:
                labels = "".join(doc[0].get_text().split())
                require(
                    all(
                        "".join(g.split()) in labels
                        for g in result["metrics"]["groups"]
                    ),
                    name + " labels",
                )
            summary["group_key_checked"] = True
        summary.update(
            simulation_warnings=sum(x["mode"] != "original" for x in checks),
            original_view_warnings=sum(x["mode"] == "original" for x in checks),
        )
    return summary, result["inputs"], result["metrics"], result["design"]


if __name__ == "__main__":
    root, narrow, wide = map(Path, sys.argv[1:])
    for kind in ("paired", "trace", "embedding", "field"):
        for number in (1, 2):
            name = f"{kind}-{number}"
            a, b = [
                audit(root, folder, name, width)
                for folder, width in [(narrow, 85), (wide, 174)]
            ]
            for record in (a, b):
                for field in ("layout", "initial_dpi"):
                    record[2].pop(field, None)
                record[3].pop("reading_order", None)
            require(a[1:] == b[1:], name + " changed inputs, metrics or mapping")
            for row in (a, b):
                print(json.dumps(row[0]))
