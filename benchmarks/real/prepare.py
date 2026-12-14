"""Prepare separate public-data fixtures. No bundled datasets are required."""

import csv
import io
import json
import shutil
import sys
import tarfile
from pathlib import Path

import h5py
import numpy as np
from PIL import Image
from scipy.sparse import csc_matrix, csr_matrix

atlas, pilot, raw, out = map(Path, sys.argv[1:])
out.mkdir(parents=True, exist_ok=True)
for f in [
    "dex.csv",
    "heat.csv",
    "libraries.csv",
    "grass.csv",
    "penguins.csv",
    "pbmc.csv",
    "spatial.csv",
    "tissue.png",
    "A011.png",
    "A012.png",
    "E011.png",
    "E012.png",
]:
    shutil.copyfile(atlas / "data" / f, out / f)
for f in [
    "geo.csv",
    "sleep.csv",
    "cgm5.csv",
    "cgmhall.csv",
    "field.tif",
    "reduced.csv",
]:
    shutil.copyfile(pilot / f, out / f)
for f in pilot.glob("*-[12].json"):
    shutil.copyfile(f, out / f.name)
for f in [
    out / "paired-1.json",
    out / "paired-2.json",
    out / "embedding-1.json",
    out / "embedding-2.json",
    out / "trace-1.json",
    out / "trace-2.json",
]:
    d = json.loads(f.read_text(encoding="utf8"))
    d.pop("palette", None)
    d.pop("accent", None)
    f.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf8")


def save(name, kind, files, source, caption, **kwargs):
    record = dict(
        version=1,
        kind=kind,
        width_mm=145,
        source=source,
        caption=caption,
        files=files,
        **kwargs,
    )
    (out / (name + ".json")).write_text(
        json.dumps(record, indent=2, ensure_ascii=False), encoding="utf8"
    )


def table(name, header, rows):
    with (out / name).open("w", newline="", encoding="utf8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def node():
    with h5py.File(raw / "node_filtered_feature_bc_matrix.h5") as h:
        g = h["matrix"]
        bc = g["barcodes"].asstr()[:]
        symbols = list(g["features/name"].asstr()[:])
        m = csc_matrix(
            tuple(g[k][:] for k in ["data", "indices", "indptr"]), shape=g["shape"][:]
        )
    with tarfile.open(raw / "node_spatial.tar.gz") as t:
        pos = list(
            csv.reader(
                io.TextIOWrapper(t.extractfile("spatial/tissue_positions_list.csv"))
            )
        )
        scale = json.load(t.extractfile("spatial/scalefactors_json.json"))
        (out / "node.png").write_bytes(
            t.extractfile("spatial/tissue_hires_image.png").read()
        )
    coords = {r[0]: (int(r[5]), int(r[4])) for r in pos if r[1] == "1"}
    assert (
        len(set(bc)) == len(bc) == 4035
        and set(coords) == set(bc)
        and sum(r[1] == "1" for r in pos) == len(bc)
    )
    xy = np.array([coords[b] for b in bc]) * scale["tissue_hires_scalef"]
    genes = ["CD3D", "MS4A1"]
    assert all(symbols.count(g) == 1 for g in genes)
    data = m[[symbols.index(g) for g in genes]].toarray().T
    totals = np.asarray(m.sum(axis=0)).ravel()
    table(
        "node.csv",
        ["barcode", "x", "y", "total", *genes],
        ([b, *pt, n, *v] for b, pt, n, v in zip(bc, xy, totals, data, strict=True)),
    )
    return scale


def reduced():
    genes = "IL7R LTB CD8A CD8B NKG7 GNLY MS4A1 CD79A LYZ FCGR3A FCER1A CST3".split()
    with h5py.File(pilot / "68k.h5ad") as h:
        g = h["raw.X"]
        m = csr_matrix(
            tuple(g[k][:] for k in ["data", "indices", "indptr"]),
            shape=g.attrs["h5sparse_shape"],
        )
        symbols = list(h["raw.var"]["index"].astype(str))
        assert all(symbols.count(x) == 1 for x in genes)
        mat = m[:, [symbols.index(x) for x in genes]].toarray()
        bc = list(h["obs"]["index"].astype(str))
    with (pilot / "reduced.csv").open() as f:
        r = list(csv.DictReader(f))
    assert len(set(bc)) == len(r) == 700 and bc == [z["barcode"] for z in r]
    table(
        "markers-b.csv",
        ["barcode", "group", *genes],
        ([z["barcode"], z["group"], *v] for z, v in zip(r, mat, strict=True)),
    )
    return genes


node_scale = node()
with tarfile.open(atlas / "input/positions.tar.gz") as archive:
    brain_scale = json.load(archive.extractfile("spatial/scalefactors_json.json"))
for i, (source, image, data, genes, scale, roi) in enumerate(
    [
        (
            "Mouse brain, 10x Genomics Visium V1_Adult_Mouse_Brain",
            "tissue.png",
            "spatial.csv",
            ["Mbp", "Hpca"],
            brain_scale,
            [440, 380, 850, 850],
        ),
        (
            "Human lymph node, 10x Genomics Visium V1_Human_Lymph_Node",
            "node.png",
            "node.csv",
            ["CD3D", "MS4A1"],
            node_scale,
            [530, 520, 840, 840],
        ),
    ],
    1,
):
    src = source + ", CC BY 4.0. Space Ranger 1.1.0 files."
    with Image.open(out / image) as im:
        dims = list(im.size)
    save(
        f"spatial-{i}",
        "spatial",
        dict(image=image, data=data),
        src,
        "One section with a common spatial frame and expression scale. Counts divided by total spot counts, multiplied by 10,000 and transformed by log1p. Display only.",
        genes=genes,
        stain="H&E",
        image_size=dims,
        diameter_px=scale["spot_diameter_fullres"] * scale["tissue_hires_scalef"],
    )
    save(
        f"histology-{i}",
        "histology",
        dict(image=image),
        src,
        "H&E overview and matching crop. No calibrated microscope pixel size available. No physical scale drawn.",
        roi=roi,
    )
genes = reduced()
for i, (file, src, units) in enumerate(
    [
        ("pbmc.csv", "PBMC3k processed with 10x raw counts", "Mean UMI"),
        (
            "markers-b.csv",
            "Scanpy pbmc68k_reduced, raw.X stored expression",
            "Mean value",
        ),
    ],
    1,
):
    with (out / file).open(encoding="utf8") as f:
        groups = list(dict.fromkeys(r["group"] for r in csv.DictReader(f)))
    save(
        f"markers-{i}",
        "markers",
        dict(data=file),
        src + ", 10x Genomics, CC BY 4.0.",
        "Dot area is the fraction of cells above zero in the specified matrix. Color is the group mean including zeros. Cell counts describe the displayed dataset. No donor comparison.",
        units=units,
        genes=[g if i == 2 or g != "LYZ" else "CD14" for g in genes],
        groups=groups,
        donors=1 if i == 1 else "unknown",
        labels={
            "CD4+/CD45RA+/CD25- Naive T": "Naive CD4+ T",
            "CD8+/CD45RA+ Naive Cytotoxic": "Naive CD8+ T",
            "CD4+/CD45RO+ Memory": "Memory CD4+ T",
        },
    )
for i, (name, groups, src) in enumerate(
    [
        ("lung", ["Male", "Female"], "NCCTG lung cancer study"),
        ("veteran", ["Standard", "Test"], "Veterans Administration lung cancer trial"),
    ],
    1,
):
    save(
        f"survival-{i}",
        "survival",
        dict(data=name + ".csv"),
        "R survival::" + name + ", " + src,
        "Kaplan-Meier estimates of survival since study entry. Vertical ticks indicate censoring times. Tied events precede censoring. Risk counts are immediately before each indicated time. Descriptive curves only.",
        arms=groups,
        time_origin="recorded study follow-up, days",
        palette=dict(zip(groups, ["#333333", "#995C32"])),
    )
save(
    "flow-1",
    "flow",
    dict(counts="flow-a.csv", events="flow-a.npz"),
    "RGLab flowWorkspaceData, A2004Analysis.xml and original FCS files.",
    "A01 scatter density on linear acquisition axes. Dots summarize stored Live percentages of all events. No gate overlay because polygon replay disagreed with archived counts. 35 of 61,832 A01 events lie outside the acquisition axes and remain in the denominator.",
    sample="A01",
    parent="All events",
    population="Live",
    transform="raw linear",
    bounds=[0, 262144, 0, 262144],
    xlabel="FSC-A",
    ylabel="SSC-A",
)
save(
    "flow-2",
    "flow",
    dict(counts="flow-b.csv", events="flow-b.npz"),
    "White et al., FlowKit 8_color_ICS.wsp with corresponding FCS files.",
    "CD4-positive events as a percentage of the CD3-positive parent gate. Event density is log-scaled per bin. The representative polygon uses the stored workspace transformation and was checked against event membership. Files are not assumed to be independent donors.",
    sample="E01",
    parent="CD3+",
    population="CD4+",
    transform="FlowJo workspace",
    bounds=[0, 1, 0, 1],
    xlabel="CD4",
    ylabel="CD8",
)
for i, (file, heat, samples, conditions, labels, gene, src) in enumerate(
    [
        (
            "dex",
            "heat",
            "libraries",
            ["untrt", "trt"],
            ["Ctrl", "DEX"],
            "ENSG00000152583",
            "GSE52778 via Bioconductor airway, DESeq2 with cell line blocking",
        ),
        (
            "pasilla",
            "pasilla-heat",
            "pasilla-libraries",
            ["untreated", "treated"],
            ["Ctrl", "RNAi"],
            "FBgn0003360",
            "DESeq2 pasilla example, DESeq2 with sequencing layout adjustment",
        ),
    ],
    1,
):
    save(
        f"differential-{i}",
        "differential",
        dict(data=file + ".csv", heat=heat + ".csv", samples=samples + ".csv"),
        src,
        f"{conditions[1]} versus {conditions[0]}. Adjusted P below 0.05 highlighted by direction. Missing adjusted P or effects excluded from the volcano plot only. Top 16 genes by adjusted P. Within-gene sample z scores of log2(normalized count + 1). The target panel uses the same libraries, without independent validation.",
        conditions=conditions,
        labels=labels,
        gene=gene,
        alpha=0.05,
    )
for i, pid in enumerate(["4HHB", "1HHO"], 1):
    shutil.copyfile(
        (atlas / "input" if i == 1 else raw) / (pid + ".pdb"), out / (pid + ".pdb")
    )
    save(
        f"structure-{i}",
        "structure",
        dict(
            coordinates=pid + ".pdb",
            overview=pid + "-chain.png",
            detail=pid + "-heme.png",
        ),
        "RCSB PDB " + pid + ", https://www.rcsb.org/structure/" + pid,
        "Human hemoglobin chain A and its heme environment. Deposited coordinates rendered with PyMOL, including His58 and His87 in the detail. No fitted interaction or mechanistic claim.",
        pdb=pid,
        chain="A",
    )
for i, (key, group, x, y, xlab, ylab, labels, src) in enumerate(
    [
        (
            "penguins",
            "species",
            "bill_length_mm",
            "bill_depth_mm",
            "Bill length (mm)",
            "Bill depth (mm)",
            ["Adelie", "Chinstrap", "Gentoo"],
            "Palmer Penguins, Horst et al.",
        ),
        (
            "iris",
            "Species",
            "Sepal.Length",
            "Sepal.Width",
            "Sepal length (cm)",
            "Sepal width (cm)",
            ["setosa", "versicolor", "virginica"],
            "R datasets::iris, Anderson data",
        ),
    ],
    1,
):
    save(
        f"distribution-{i}",
        "distribution",
        dict(data=key + ".csv"),
        src,
        "Marker area encodes the number of observations sharing both coordinates within species. Only rows with both measurements are plotted. Incomplete rows are counted in the report.",
        group=group,
        x=x,
        y=y,
        xlabel=xlab,
        ylabel=ylab,
        palette=dict(zip(labels, ["#5C5396", "#B85D2F", "#3076A0"])),
    )
for i, (key, unit, x, y, xlab, ylab, src) in enumerate(
    [
        (
            "grass",
            "Plant",
            "conc",
            "uptake",
            "CO$_{2}$ concentration (µL/L)",
            "CO$_{2}$ uptake (µmol m$^{-2}$ s$^{-1}$)",
            "R datasets::CO2, Echinochloa crus-galli",
        ),
        (
            "orange",
            "Tree",
            "age",
            "circumference",
            "Age (days)",
            "Trunk circumference (mm)",
            "R datasets::Orange",
        ),
    ],
    1,
):
    save(
        f"plant-{i}",
        "trace",
        dict(data=key + ".csv"),
        src,
        "Each strip follows the same plant across measured positions. No fitted curves. Repeated measurements remain linked by plant ID.",
        id=unit,
        time=x,
        value=y,
        ylabel=ylab,
        xlabel=xlab,
        max_gap=350 if i == 1 else 420,
        accent="#414141",
    )
    p = out / f"plant-{i}.json"
    data = json.loads(p.read_text(encoding="utf8"))
    data["file"] = data.pop("files")["data"]
    p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf8")


def lane(xs, labels):
    return [
        dict(id=str(i), x=x, label=label)
        for i, (x, label) in enumerate(zip(xs, labels, strict=True), 1)
    ]


save(
    "blot-1",
    "blot",
    dict(image="flag.png"),
    "F. Licausi, Fig. 1f, doi:10.5281/zenodo.18074079, CC BY 4.0.",
    "Anti-FLAG scan. The four lanes annotated in the source are labeled by condition and oxygen percentage. UT denotes untransformed. Other lanes retain their original positions. Three contiguous PDF image tiles were reassembled in source order. Marker labels follow the original scale. No densitometry supplied.",
    lanes=lane([224, 371, 623, 757], ["UT 21%", "UT 1%", "HIF 21%", "HIF 1%"]),
    orientation="as supplied",
    image_size=[2057, 1091],
    kda=[
        [250, 97],
        [130, 296],
        [100, 410],
        [70, 494],
        [55, 583],
        [35, 754],
        [25, 843],
        [15, 1016],
    ],
)
save(
    "blot-2",
    "blot",
    dict(image="zc3h4-lower.png"),
    "H. Vlaming et al., Fig. 3B source, doi:10.5281/zenodo.15330521, CC BY 4.0.",
    "ZC3H4 lower gel from the paired scan, original rows 600 through 1099. Lanes follow the source order on blot 2. Marker positions are estimated from the companion scan. No molecular mass or quantification inferred.",
    lanes=lane(
        [218, 301, 383, 470, 555, 643, 725, 809, 891, 973, 1055, 1138],
        [
            "Marker",
            "Ctrl 50%",
            "Ctrl 100%",
            "A6 DMSO",
            "A6 dTAG",
            "A9 DMSO",
            "A9 dTAG",
            "D7 DMSO",
            "D7 dTAG",
            "Ctrl 100%",
            "Ctrl 50%",
            "Marker",
        ],
    ),
    orientation="as supplied",
    image_size=[1368, 500],
)

from zipfile import ZipFile

with ZipFile(raw / "sensor.zip") as z:
    for k, prefix, skip in [
        ("chrono", "Fig_6_A_", 33),
        ("calibration", "Fig_5_B", 0),
        ("interference", "Fig_7_", 40),
    ]:
        [member] = [x for x in z.namelist() if x.startswith(prefix)]
        lines = z.read(member).decode("ascii").splitlines()
        assert all(t.startswith("--") or t.startswith(",") for t in lines[:skip])
        xy = [line.split("\t")[:2] for line in lines[skip:]]
        table(k + ".csv", ["x", "y"], [(x, float(y) * 1e6) for x, y in xy])
save(
    "sensor-1",
    "sensor",
    dict(
        chrono="chrono.csv",
        calibration="calibration.csv",
        interference="interference.csv",
    ),
    "T. Rębiś et al. doi:10.5281/zenodo.22942809, CC BY 4.0.",
    "Separate source measurements. Chronoamperometry (Fig. 6A), background-corrected anodic peak response from cyclic voltammetry (Fig. 5B), and interference trace (Fig. 7). Current converted from A to µA. Leading placeholders omitted. No calibration fit, replicate assignment or identification of individual interferents.",
    readouts=dict(
        chrono=dict(
            mode="trace",
            max_gap=0.21,
            xlabel="Time (s)",
            ylabel="Current (µA)",
            color="#385FA2",
        ),
        calibration=dict(mode="points", xlabel="Glucose (mM)", ylabel="Peak ΔI (µA)"),
        interference=dict(
            mode="trace",
            max_gap=0.51,
            xlabel="Time (s)",
            ylabel="Current (µA)",
            color="#385FA2",
        ),
    ),
)

for i in [1, 2]:
    p = out / f"field-{i}.json"
    d = json.loads(p.read_text(encoding="utf8"))
    d["roi_profile"] = True
    p.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf8")
