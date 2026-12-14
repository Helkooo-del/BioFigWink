"""Reopen public proofs and compare key readouts against separate source calculations."""

import csv
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from math import isclose
from pathlib import Path

import numpy as np
from PIL import Image
from pypdf import PdfReader

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "biofigwink/scripts"))
from studies import curve


def check(test, context):
    if not test:
        raise ValueError(context)


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def rows(file):
    with file.open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def source_checks(data, job, m):
    family = job["kind"]
    files = {k: data / v for k, v in job.get("files", {}).items()}
    if "file" in job:
        files["data"] = data / job["file"]
    if family == "survival":
        r = rows(files["data"])
        oracle = rows(files["data"].with_name(files["data"].stem + "-check.csv"))
        for g in job["arms"]:
            src = [v for v in r if v["arm"] == g]
            ref = [v for v in oracle if v["arm"] == g]
            x, n, d, c, s = curve([v["days"] for v in src], [v["event"] for v in src])
            for col, vector in zip(
                ["time", "at_risk", "events", "survival"], (x, n, d, s)
            ):
                np.testing.assert_allclose(
                    vector, [float(v[col]) for v in ref], rtol=1e-12, atol=1e-12
                )
            check(
                [sum(float(v["days"]) >= t for v in src) for t in m["days"]]
                == m["arms"][g]["at_risk"],
                "risk set",
            )
            check(int(c.sum()) == m["arms"][g]["censored"], "censor count")
    elif family == "field":
        x, y, b, h = job["roi"]
        check(len(m["raw_profiles"]) == len(job["channels"]), "missing channel")
        for c, profile in zip(job["channels"], m["raw_profiles"]):
            with Image.open(data / c["file"]) as im:
                im.seek(c.get("frame", 0))
                raw = im.crop((x, y, x + b, y + h))
                np.testing.assert_allclose(
                    [
                        sum(raw.getpixel((col, r)) for r in range(h)) / h
                        for col in range(b)
                    ],
                    profile,
                )
    elif family == "paired":
        d = defaultdict(dict)
        for row in rows(files["data"]):
            d[row[job["id"]]][row[job["condition"]]] = float(row[job["value"]])
        a, b = job["conditions"]
        check(
            len(d) == m["pairs"]
            and sum(r[b] > r[a] for r in d.values()) == m["positive"]
            and sum(r[b] == r[a] for r in d.values()) == m["equal"],
            "matched changes",
        )
    elif family == "trace":
        times = defaultdict(list)
        for r in rows(files["data"]):
            times[r[job["id"]]].append(float(r[job["time"]]))
        check(set(times) == set(m["series"]), "series identity")
        for k, t in times.items():
            t.sort()
            check(
                m["series"][k]
                == dict(
                    observations=len(t),
                    breaks=sum(b - a > job["max_gap"] for a, b in zip(t, t[1:])),
                ),
                "gaps",
            )
    elif family == "embedding":
        check(
            Counter(r[job["group"]] for r in rows(files["data"])) == m["groups"],
            "UMAP groups",
        )
    elif family == "markers":
        src = rows(files["data"])
        check(len(src) == m["cells"], "cell count")
        for i, k in enumerate(m["groups"]):
            a = [r for r in src if r["group"] == k]
            for t, g in enumerate(m["genes"]):
                vals = [float(r[g]) for r in a]
                check(
                    len(vals) == m["n"][i]
                    and isclose(sum(vals) / len(vals), m["means"][i][t])
                    and isclose(
                        sum(v > 0 for v in vals) / len(vals), m["fraction"][i][t]
                    ),
                    "marker summary",
                )
    elif family == "flow":
        src = rows(files["counts"])
        check(
            m["positive"] == [int(r["count"]) for r in src]
            and m["parent"] == [int(r["parent"]) for r in src],
            "gate fractions",
        )
        check(m["overlay"] == (job["population"] == "CD4+"), "gate verification status")
    elif family == "differential":
        r = rows(files["data"])
        eligible = [v for v in r if v["padj"] != "NA" and v["log2FoldChange"] != "NA"]
        check(
            len(eligible) == m["finite"] and len(r) - len(eligible) == m["omitted"],
            "volcano missing values",
        )
        gene = next(v for v in rows(files["heat"]) if v["id"] == m["gene"])
        check([float(gene[c]) for c in m["samples"]] == m["values"], "gene data")
        for key, sign in [("up", 1), ("down", -1)]:
            check(
                m[key]
                == sum(
                    float(v["padj"]) < job["alpha"]
                    and float(v["log2FoldChange"]) * sign > 0
                    for v in eligible
                ),
                "contrast direction",
            )
    elif family == "sensor":
        for group in m["readouts"]:
            check(
                len(rows(files[group])) == m["readouts"][group]["points"], "sensor rows"
            )
    elif family == "distribution":
        src = rows(files["data"])
        check(sum(g["rows"] for g in m["groups"].values()) == len(src), "all species")
    elif family == "spatial":
        check(
            len(rows(files["data"])) == m["spots"] and m["origin"] == "top left",
            "spatial frame",
        )
    elif family == "structure":
        check(
            m["oxygen_heteroatoms"] == {"1HHO": 2, "4HHB": 0}[job["pdb"]],
            "oxygen coordinates",
        )
    elif family in ("blot", "histology"):
        with Image.open(files["image"]) as f:
            check(list(f.size) == m["pixels"], "pixel bounds")
        if family == "blot":
            check(
                m["lanes"] == job["lanes"] and m["kda"] == job.get("kda", []),
                "lane map",
            )
        else:
            check(
                m["roi"] == job["roi"] and m["scale_px"] is None,
                "unverified calibration",
            )
    else:
        raise ValueError(family)


def verify(data, folder, width, name):
    jobfile = data / f"{name}-{width}.json"
    folder = folder / name
    job = json.loads(jobfile.read_text(encoding="utf8"))
    result = json.loads((folder / "result.json").read_text(encoding="utf8"))
    check(not result["flags"] and result["structure"] == "pass", "screen " + name)
    check(result["job_sha256"] == digest(jobfile), "job identity")
    for key, value in result["inputs"].items():
        check(digest(data / key) == value, "source identity " + key)
    for ext in ["png", "svg", "pdf"]:
        path = folder / ("figure." + ext)
        check(digest(path) == result["outputs"][ext], "export changed")
    svg = ET.parse(folder / "figure.svg").getroot()
    check(abs(float(svg.get("width")[:-2]) * 25.4 / 72 - width) < 0.01, "SVG size")
    with Image.open(folder / "figure.png") as image:
        check(abs(image.width - 600 * width / 25.4) < 1.1, "PNG width")
        image.verify()
    with (folder / "figure.pdf").open("rb") as f:
        pages = PdfReader(f).pages
        check(
            len(pages) == 1
            and abs(float(pages[0].mediabox.width) * 25.4 / 72 - width) < 0.01,
            "PDF width",
        )
    check(
        job["source"] in (folder / "caption.txt").read_text(encoding="utf8"),
        "source attribution",
    )
    source_checks(data, job, result["metrics"])
    return result


def main(data, first, second):
    names = {p.stem for p in data.glob("*-[12].json")}
    check(
        names
        == {p.name for p in first.iterdir() if p.is_dir()}
        == {p.name for p in second.iterdir() if p.is_dir()},
        "Incomplete batch",
    )
    for name in sorted(names):
        pair = [
            verify(data, folder, width, name)
            for folder, width in [(first, 85), (second, 174)]
        ]
        for item in pair:
            for key in ("initial_dpi", "layout", "days"):
                item["metrics"].pop(key, None)
            for v in item["metrics"].get("arms", {}).values():
                v.pop("at_risk", None)
            item["design"].pop("reading_order", None)
        for k in ["inputs", "metrics", "design"]:
            check(pair[0][k] == pair[1][k], name + " drift " + k)
        print(
            json.dumps(
                dict(
                    job=name,
                    verified_widths=[85, 174],
                    kind=pair[0]["kind"],
                    min_native_dpi=min(
                        (r["dpi"] for item in pair for r in item["rasters"]),
                        default=None,
                    ),
                )
            ),
            flush=True,
        )


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
