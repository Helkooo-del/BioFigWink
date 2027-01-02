"""Quantitative study plates, imported plates and decision-library jobs."""

import csv
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

if __package__:
    from . import composite, publication
else:
    import composite
    import publication
need = composite.require


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def window(path, box):
    with Image.open(path) as im:
        need(
            len(box) == 4
            and all(type(i) == int for i in box)
            and 0 <= box[0] < box[2] <= im.width
            and 0 <= box[1] < box[3] <= im.height,
            "Invalid contiguous crop",
        )
        need(im.mode in ("L", "I;16", "I;16B", "I"), "Use a single measured plane")
        return np.array(im.crop(box))


def blot(files, j, w):
    data = rows(files["values"])
    groups = j["order"]
    regions = j["regions"]
    need(
        np.isfinite(j["display"]).all() and j["display"][0] < j["display"][1],
        "Invalid blot display interval",
    )
    need(
        2 <= len(groups) <= 5
        and len(set(groups)) == len(groups)
        and groups[0] == j["reference"],
        "Reference group must come first",
    )
    need(
        set(r["region"] for r in data) == set(regions) and 1 <= len(regions) <= 4,
        "Region mismatch",
    )
    need(set(r["group"] for r in data) == set(groups), "Group mismatch")
    colors = ["#42464C", "#A74265", "#316BA3", "#E48832", "#237B57"]
    fig, axes = plt.subplots(
        len(regions),
        2,
        squeeze=False,
        figsize=(w / 25.4, len(regions) * 1.44),
        width_ratios=[1.35, 1],
        layout="constrained",
    )
    evidence = {}
    for i, (name, box) in enumerate(regions.items()):
        section = [r for r in data if r["region"] == name]
        need(
            len(set(r["sample"] for r in section if r["sample"].strip()))
            == len(section),
            "Duplicate or missing sample",
        )
        image = window(files[name], box)
        ref = np.mean([float(r["value"]) for r in section if r["group"] == groups[0]])
        need(np.isfinite(ref) and ref > 0, "Invalid reference")
        a, b = axes[i]
        a.imshow(
            image,
            cmap="gray",
            vmin=j["display"][0],
            vmax=j["display"][1],
            interpolation="none",
        )
        a.set(xticks=[], yticks=[], title=name)
        a.spines[:].set_visible(True)
        evidence[name] = dict(reference_mean=ref, crop=box, groups={})
        for k, g in enumerate(groups):
            part = [r for r in section if r["group"] == g]
            v = np.array([float(r["value"]) / ref for r in part])
            need(
                len(v) >= 2
                and np.all(np.isfinite(v))
                and np.all(v >= 0)
                and np.allclose(v, [float(r["normalized"]) for r in part], rtol=1e-5),
                "Check n, source normalization and reference",
            )
            sd = v.std(ddof=1)
            evidence[name]["groups"][g] = dict(
                n=len(v), mean=float(v.mean()), sd=float(sd), values=v.tolist()
            )
            b.errorbar(
                k, v.mean(), yerr=sd, lw=0.8, capsize=2.7, color="black", fmt="none"
            )
            b.hlines(v.mean(), k - 0.17, k + 0.17, lw=1.1, color="black")
            offset = np.resize([-0.105, 0.105, -0.2, 0.2], len(v))
            b.scatter(
                k + offset,
                v[np.argsort(v)],
                s=13,
                c=colors[k],
                edgecolors="none",
                zorder=4,
            )
        b.set(
            xticks=range(len(groups)),
            xticklabels=[j.get("labels", {}).get(g, g) for g in groups],
            ylabel=j["ylabel"],
            xlim=(-0.5, len(groups) - 0.5),
        )
        b.margins(y=0.15)
        b.set_ylim(bottom=min(0, b.get_ylim()[0]))
    return fig, evidence


def chain(path, letter):
    lines = path.read_text().splitlines()
    coords = {}
    for row in lines:
        if row.startswith("ENDMDL"):
            break
        if (
            row.startswith("ATOM  ")
            and row[21] == letter
            and row[12:16].strip() == "CA"
            and row[16] in " A"
            and row[26] == " "
        ):
            k = int(row[22:26])
            need(k not in coords, "Ambiguous C-alpha")
            coords[k] = (
                row[17:20],
                np.array([float(row[n : n + 8]) for n in (30, 38, 46)]),
            )
    need(len(coords) >= 10, "Missing resolved chain")
    return coords


def structure(files, j, w):
    from matplotlib.collections import LineCollection

    data = rows(files["values"])
    variants = list(j["residues"])
    need(
        len(variants) == 2 and [r["variant"] for r in data] == variants,
        "Match each chain to the assay",
    )
    n = j["site"]
    models = [chain(files[k], j["chain"]) for k in variants]
    common = sorted(set(models[0]) & set(models[1]))
    need(n in common and len(common) >= 10, "Missing site or alignment")
    raw = np.array([[m[k][1] for k in common] for m in models])
    need(np.isfinite(raw).all(), "Invalid atomic coordinates")
    x, y = raw - raw.mean(axis=1, keepdims=True)
    u, _, vt = np.linalg.svd(y.T @ x)
    y = y @ u @ np.diag([1, 1, np.linalg.det(u @ vt)]) @ vt
    pos = common.index(n)
    z = x[pos] / np.linalg.norm(x[pos])
    vertical = np.eye(3)[np.argmin(abs(z))]
    a = np.cross(z, vertical)
    a /= np.linalg.norm(a)
    view = np.stack([a, np.cross(z, a), z]).T
    fig, (full, site, bar) = plt.subplots(
        1,
        3,
        figsize=(w / 25.4, 2.13),
        width_ratios=[1.1, 1, 0.96],
        layout="constrained",
    )
    colors = ["#345F99", "#C45243"]
    for i, pts in enumerate((x, y)):
        need(models[i][n][0] == j["residues"][variants[i]], "Residue identity mismatch")
        p = pts @ view
        edges = np.stack([p[:-1], p[1:]], axis=1)
        mask = (np.diff(common) == 1) & (
            np.linalg.norm(np.diff(p, axis=0), axis=1) < 4.5
        )
        if i == 0:
            depth = edges[:, :, 2].mean(axis=1)
            order = np.argsort(depth[mask])
            full.add_collection(
                LineCollection(
                    edges[mask][order, :, :2],
                    colors=plt.cm.Blues(
                        0.32
                        + 0.61 * (np.sort(depth[mask]) - depth.min()) / np.ptp(depth)
                    ),
                    linewidths=2.2,
                    capstyle="round",
                )
            )
            full.scatter(*p[pos, :2], s=38, c=colors[1], zorder=5)
            full.annotate(
                str(n),
                p[pos, :2],
                xytext=(0.95, 0.92),
                textcoords="axes fraction",
                ha="right",
                arrowprops=dict(arrowstyle="-", lw=0.6, color="black"),
            )
        nearby = (np.abs(np.array(common) - n) <= 6) & (
            np.linalg.norm(x - x[pos], axis=1) < 9
        )
        local = mask & nearby[:-1] & nearby[1:]
        site.add_collection(
            LineCollection(
                edges[local, :, :2], colors=colors[i], linewidths=1.65, capstyle="round"
            )
        )
        site.scatter(*p[pos, :2], s=20, c=colors[i], zorder=5)
    for ax, title in zip(
        (full, site), (j["protein"] + "   " + j["chain"], "Site " + str(n))
    ):
        ax.autoscale()
        ax.set_aspect("equal")
        ax.set_title(title)
        ax.axis("off")
    values = np.array([[float(r[k]) for k in j["readouts"]] for r in data])
    need(
        np.all(np.isfinite(values)) and np.min(values) >= 0,
        "Expected nonnegative efficiency",
    )
    ticks = np.arange(values.shape[1])
    for i, v in enumerate(values):
        bar.bar(
            ticks + (i - 0.5) * 0.36, v, width=0.34, color=colors[i], label=variants[i]
        )
    bar.set(
        xticks=ticks,
        xticklabels=j["readouts"],
        ylabel=j["ylabel"],
        ylim=(0, values.max() * 1.42),
    )
    bar.yaxis.label.set_size(9)
    bar.legend(loc="upper right")
    return fig, dict(
        common=len(common),
        site=n,
        chain=j["chain"],
        rmsd_A=float(np.sqrt(np.sum((x - y) ** 2) / len(x))),
        values=values.tolist(),
        local_residues=np.array(common)[nearby].tolist(),
    )


def build(config, target):
    j = json.loads(config.read_text(encoding="utf-8-sig"))
    target = Path(target)
    need(not target.exists(), "Use a fresh destination")
    need(
        j["source"].strip()
        and j["caption"].strip()
        and (38 if j["design"] == "library" else 75) <= j["width_mm"] <= 210,
        "Supply source, legend and final width",
    )
    files = {}
    for key, name in j["files"].items():
        p = (config.parent / name).resolve(strict=True)
        need(
            not Path(name).anchor and p.is_relative_to(config.parent) and p.is_file(),
            "Supply local project files",
        )
        files[key] = p

    def hashes():
        return {
            j["files"][k]: hashlib.sha256(p.read_bytes()).hexdigest()
            for k, p in files.items()
        }

    inputs = hashes()
    target.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=target.parent) as tmp, mpl.rc_context():
        folder = Path(tmp) / "render"
        folder.mkdir()
        publication.apply_style()
        kind = j["design"]
        if kind == "composite":
            m, qc = composite.assemble(files, j, folder)
            flags = []
        else:
            if kind == "library":
                if __package__:
                    from .library_views import draw
                else:
                    from library_views import draw
            else:
                draw = {"matched_blot": blot, "structure_function": structure}[kind]
            before = set(plt.get_fignums())
            try:
                if j.get("version") == 5 and kind == "library":
                    if __package__:
                        from .v5_style import drafts
                    else:
                        from v5_style import drafts
                    fig, m = drafts(draw, files, j, folder)
                    if __package__:
                        from .source_check import artists
                    else:
                        from source_check import artists
                    m["source_audit"] = artists(fig, j, m, files)
                    if __package__:
                        from .mark_record import capture
                    else:
                        from mark_record import capture
                    m["recorded_arrays"] = capture(fig, folder)
                else:
                    fig, m = draw(files, j, j["width_mm"])
                if "_v4" in j and "print" not in m:
                    if __package__:
                        from .printproof import proof
                    else:
                        from printproof import proof
                    m["print"] = proof(fig, j)
                fig.canvas.draw()
                size = fig.get_size_inches() * 25.4
                if fig.get_layout_engine():
                    fig.set_layout_engine("none")
                if "_v4" in j and (
                    j["family"] == "column"
                    or (j["family"], j["view"]) == ("paired", "slope")
                ):
                    ax = fig.axes[0]
                    m["print"]["axis_y_pt"] = [
                        float((fig.bbox.height - y) * 72 / fig.dpi)
                        for y in ax.transData.transform([[0, 0], [0, 1]])[:, 1]
                    ]
                qc = publication.export_figure(
                    fig,
                    folder / "figure",
                    tuple(size),
                    sources=list(files.values()),
                    bar_outline=j.get("_v4", {}).get(
                        "bar_outline",
                        j.get("bar_outline", "auto" if "_v4" in j else "preserve"),
                    ),
                    bar_context=(j.get("family", ""), m.get("view", "")),
                    review={"min_pt": 6, "min_dpi": 300},
                )
                if qc.get("bar_outlines"):
                    m["bar_outlines"] = qc["bar_outlines"]
                flags = qc["screening"]["flags"]
            finally:
                for num in set(plt.get_fignums()) - before:
                    plt.close(num)
        need(inputs == hashes(), "Changed input")
        report = dict(
            version=3,
            design=kind,
            inputs=inputs,
            metrics=m,
            flags=flags,
            structure="pass",
            readback=qc,
            visual_review="pending",
        )
        (folder / "result.json").write_text(
            json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2),
            encoding="utf8",
        )
        (folder / "caption.txt").write_text(
            j["caption"] + "\n" + j["source"] + "\n", encoding="utf8"
        )
        folder.rename(target)
        return report
