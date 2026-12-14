"""Three manuscript-level development exercises. Use prepared public fixtures."""

import csv
import json
import sys
from copy import deepcopy
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "biofigwink/scripts"))
from project import build, read

root, output = map(Path, sys.argv[1:3])
output.mkdir(exist_ok=False, parents=True)


def csvrows(name):
    with (root / name).open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def job(name):
    return read(root / (name + ".json"))


def make_paper(key, figures, attr=None):
    project = {
        "version": 1,
        "figures": dict(zip(["Fig1", "Fig2", "FigS1"], figures, strict=True)),
    }
    for f in figures:
        f["width_mm"] = 145
    if attr:
        project["shared"] = [dict(attribute=attr, figures=["Fig1", "Fig2", "FigS1"])]

    def render(suffix, data, previous=None, fields=()):
        p = root / f"{key}-{suffix}.json"
        p.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf8")
        return build(p, output / (key + "-" + suffix), previous, fields)

    draft = render("draft", project)
    revise = deepcopy(project)
    revise["figures"]["Fig2"]["width_mm"] = 122
    changed = render("revision", revise, output / (key + "-draft"), ["Fig2.width_mm"])
    for name in ["Fig1", "FigS1"]:
        if changed["figures"][name] != draft["figures"][name]:
            raise ValueError("Unrequested revision")
    dest = deepcopy(revise)
    for f in dest["figures"].values():
        f["width_mm"] = 89
    final = render(
        "single",
        dest,
        output / (key + "-revision"),
        [f"{k}.width_mm" for k in dest["figures"]],
    )
    print(
        json.dumps(
            {
                "study": key,
                "untouched": ["Fig1", "FigS1"],
                "revision": changed["changes"],
                "reflow": final["changes"],
                "input_and_metric_checks": "pass",
            }
        ),
        flush=True,
    )


def airway():
    main = job("differential-1")
    main["labels"] = ["Control", "DEX"]
    pair = job("paired-1")
    extra = deepcopy(pair)
    target = main["gene"]
    record = next(row for row in csvrows("heat.csv") if row["id"] == target)
    with (root / "sparcl1.csv").open("w", encoding="utf8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["cell", "dex", "count"])
        for sample in csvrows("libraries.csv"):
            w.writerow([sample["cell"], sample["dex"], record[sample["Run"]]])
    extra.update(
        file="sparcl1.csv",
        value="count",
        ylabel="SPARCL1 (normalized counts)",
        change_label="Change (counts)",
        caption="SPARCL1 in the same matched lines as the overview. DESeq2 normalized counts and within-line differences, DEX minus control.",
    )
    make_paper("airway", [main, pair, extra], "labels")


def singlecell():
    umap = job("embedding-1")
    lymph = job("markers-1")
    support = deepcopy(lymph)
    lymph["genes"] = lymph["genes"][:8]
    support["genes"] = support["genes"][8:]
    lymph["caption"] = "Lymphocyte markers. " + lymph["caption"]
    support["caption"] = "Additional lineage markers. " + support["caption"]
    make_paper("pbmc", [umap, lymph, support], "file" if "file" in lymph else None)


def engineering():
    original = job("sensor-1")
    variants = []
    for k, text in [
        (
            "calibration",
            "Background-corrected peak current after cyclic voltammetry, Fig. 5B. No curve was fitted.",
        ),
        (
            "chrono",
            "Chronoamperometry at +0.30 V versus Ag/AgCl, Fig. 6A. Recorded times only.",
        ),
        (
            "interference",
            "Interference experiment, Fig. 7. The trace alone does not identify the introduced compounds.",
        ),
    ]:
        jobcopy = deepcopy(original)
        jobcopy.update(
            files={k: original["files"][k]},
            readouts={k: original["readouts"][k]},
            caption=text + " Current converted from A to µA.",
        )
        variants.append(jobcopy)
    make_paper("sensor", variants, "source")


for func in [airway, singlecell, engineering]:
    if len(sys.argv) == 3 or func.__name__ in sys.argv[3:]:
        func()
