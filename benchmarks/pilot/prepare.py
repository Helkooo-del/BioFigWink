"""Create eight public-data development jobs in a dedicated working directory."""

import argparse
import csv
import hashlib
import json
import shutil
import subprocess
import urllib.request
from pathlib import Path
from zipfile import ZipFile

import h5py

here = Path(__file__).resolve().parent
repo = here.parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("folder", type=Path)
parser.add_argument(
    "atlas_data", type=Path, help="Prepared data from examples/atlas/prepare.py"
)
parser.add_argument("--rscript", default="Rscript")
args = parser.parse_args()
root = args.folder
root.mkdir(parents=True, exist_ok=True)
for name, rec in json.loads((here / "sources.json").read_text()).items():
    p = root / name
    raw = (
        p.read_bytes()
        if p.exists()
        else urllib.request.urlopen(rec["url"], timeout=90).read()
    )
    if hashlib.sha256(raw).hexdigest() != rec["sha256"]:
        raise ValueError("Source revision mismatch for " + name)
    if not p.exists():
        p.write_bytes(raw)
subprocess.run([args.rscript, str(here / "prepare.R"), str(root)], check=True)
for name in ["A011.png", "A012.png", "pbmc.csv"]:
    shutil.copyfile(args.atlas_data / name, root / name)
shutil.copyfile(repo / "examples/geo/GSE52778.csv", root / "geo.csv")
with ZipFile(root / "sample.zip") as z:
    (root / "field.tif").write_bytes(z.read("FluorescentCells.tif"))
with (
    h5py.File(root / "68k.h5ad") as h,
    (root / "reduced.csv").open("w", newline="", encoding="utf8") as f,
):
    names = list(h["uns/bulk_labels_categories"].asstr()[:])
    obs, xy = h["obs"][:], h["obsm"]["X_umap"]
    assert len(obs) == len(xy) == 700
    writer = csv.writer(f)
    writer.writerow(["barcode", "group", "x", "y"])
    for row, pt in zip(obs, xy):
        i = int(row["bulk_labels"])
        assert 0 <= i < len(names)
        writer.writerow([row["index"].decode(), names[i], *pt])


def save(name, kind, width, source, caption, **extra):
    job = dict(
        version=1, kind=kind, width_mm=width, source=source, caption=caption, **extra
    )
    (root / (name + ".json")).write_text(
        json.dumps(job, ensure_ascii=False, indent=2), encoding="utf8"
    )


save(
    "paired-1",
    "paired",
    85,
    "GSE52778, Bioconductor airway subset. Himes et al. 2014.",
    "CRISPLD2 in four matched airway smooth muscle lines. The right panel shows DEX minus control in CPM.",
    file="geo.csv",
    id="cell",
    condition="dex",
    value="CPM",
    conditions=["untrt", "trt"],
    labels=["Control", "DEX"],
    ylabel="CRISPLD2 (CPM)",
    change_label="Change (CPM)",
    accent="#BF762A",
)
save(
    "paired-2",
    "paired",
    85,
    "R datasets::sleep. Student’s Sleep Data.",
    "Change in sleep duration relative to control for 10 subjects. Matched by ID after reversing the order of drug 2. The open symbol in the difference panel denotes zero.",
    file="sleep.csv",
    id="ID",
    condition="group",
    value="extra",
    conditions=["1", "2"],
    labels=["Drug 1", "Drug 2"],
    ylabel="Extra sleep (h)",
    change_label="Difference (h)",
    accent="#505050",
)
save(
    "field-1",
    "field",
    114,
    "Ilya Ravkin, BBBC014v1, CC BY 3.0. https://bbbc.broadinstitute.org/BBBC014",
    "MCF7 well A01 at 100 ng/mL TNF-α. Field and matched crop. DAPI in green and NF-κB in magenta, with linear limits 6–215 and 9–177. No spatial calibration supplied.",
    roi=[72, 628, 452, 340],
    channels=[
        dict(file="A012.png", label="DAPI", range=[6, 215], color="#00ff47"),
        dict(file="A011.png", label="NF-κB", range=[9, 177], color="#ff00b8"),
    ],
)
save(
    "field-2",
    "field",
    85,
    "ImageJ FluorescentCells.tif, https://imagej.net/ij/images/FluorescentCells.zip",
    "Three planes shown as grayscale and an additive RGB display. Full field above the same central crop. Channel identities and physical calibration are not assigned. The lower-right note is part of the source.",
    roi=[128, 128, 256, 256],
    channels=[
        dict(
            file="field.tif",
            frame=i,
            label=f"Channel {i + 1}",
            range=[0, 255],
            color=c,
            indexed_intensity=True,
        )
        for i, c in enumerate(["#ff0000", "#00ff00", "#0000ff"])
    ],
)
for k, (file, lab) in enumerate(
    [
        ("5", "iglu example_data_5_subject"),
        ("hall", "Hall et al. 2018, iglu example_data_hall"),
    ],
    1,
):
    save(
        "trace-" + str(k),
        "trace",
        114,
        lab,
        "Three series, first three sorted IDs and first 24 h per subject. Elapsed time starts at each first observation. Gaps over 7.5 min break lines. IDs are local to this display.",
        file="cgm" + file + ".csv",
        id="subject",
        time="hours",
        value="glucose",
        max_gap=0.125,
        xlabel="Hours since first reading",
        ylabel="Sensor glucose (mg/dL)",
        accent="#3367A1",
    )
palette = {
    "CD4 T cells": "#E76D62",
    "CD8 T cells": "#6475C5",
    "NK cells": "#AA53A7",
    "B cells": "#32A568",
    "CD14+ Monocytes": "#E89E2A",
    "FCGR3A+ Monocytes": "#3196B5",
    "Dendritic cells": "#853E73",
    "Megakaryocytes": "#47464B",
}
for k, (file, colors, credit) in enumerate(
    [
        ("pbmc.csv", palette, "Scanpy PBMC3k processed"),
        (
            "reduced.csv",
            dict(
                zip(
                    names,
                    [
                        "#B64B78",
                        "#E68562",
                        "#E2AD36",
                        "#5765A6",
                        "#52B2CC",
                        "#8B6245",
                        "#52A16A",
                        "#808080",
                        "#9260A7",
                        "#207D83",
                    ],
                )
            ),
            "Scanpy pbmc68k_reduced, bulk_labels, Zheng et al.",
        ),
    ],
    1,
):
    save(
        "embedding-" + str(k),
        "embedding",
        160,
        credit + " 10x Genomics, CC BY 4.0.",
        "Published UMAP and provided labels. Each point is a cell. Bars count displayed cells, not biological replicates. Compare populations only within this dataset.",
        file=file,
        id="barcode",
        group="group",
        x="x",
        y="y",
        xlabel="UMAP 1",
        ylabel="UMAP 2",
        palette=colors,
    )
