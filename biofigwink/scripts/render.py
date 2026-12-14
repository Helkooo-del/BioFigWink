"""BioFigWink portable renderer. Run: python render.py job.json new-folder"""

import argparse
import csv
import json
import math
import time
from pathlib import Path

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import to_rgb
from matplotlib.patches import Rectangle
from PIL import Image

if __package__:
    from .figure_data import verify_points
    from .publication import apply_style, export_figure, new_figure
else:
    from figure_data import verify_points
    from publication import apply_style, export_figure, new_figure


def read_table(path, names):
    if len(names) != len(set(names)):
        raise ValueError("Assign distinct columns to each role")
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        header = reader.fieldnames or []
        if len(header) != len(set(header)) or not set(names).issubset(header):
            raise ValueError("Missing or duplicate column")
        for i, row in enumerate(reader, 2):
            if (
                None in row
                or None in row.values()
                or any(not row[n].strip() for n in names)
            ):
                raise ValueError(f"Missing or malformed field at line {i}")
            yield tuple(row[n].strip() for n in names)
        if reader.line_num < 2:
            raise ValueError("Empty data")


def number(x):
    v = float(x)
    if not math.isfinite(v):
        raise ValueError("Nonfinite coordinate")
    return v


def paired(path, job):
    keys = job["conditions"]
    if not isinstance(keys, list) or len(keys) != 2 or len(set(keys)) != 2:
        raise ValueError("Specify two distinct ordered conditions")
    groups = {}
    for uid, group, val in read_table(
        path, [job["id"], job["condition"], job["value"]]
    ):
        if group not in keys:
            raise ValueError("Unexpected condition")
        pair = groups.setdefault(uid, {})
        if group in pair:
            raise ValueError("Duplicate ID and condition")
        pair[group] = number(val)
    if not groups or any(len(v) != 2 for v in groups.values()):
        raise ValueError(
            "Incomplete pairs. Verify missing observations before plotting"
        )
    order = sorted(groups)
    if all(s.isdecimal() for s in order):
        order.sort(key=int)
    return [(u, groups[u][keys[0]], groups[u][keys[1]]) for u in order]


def draw_pairs(paths, job, w):
    pairs = paired(paths[0], job)
    labels = job["labels"]
    if not isinstance(labels, list) or len(labels) != 2 or labels[0] == labels[1]:
        raise ValueError("Need two distinct condition labels")
    a, b = np.array([p[1:] for p in pairs]).T
    y = np.arange(len(pairs))
    h = max(46, len(pairs) * 4.1 + 22)
    fig = new_figure(w, h, layout="constrained")
    ax, delta = fig.subplots(1, 2, sharey=True, width_ratios=[1.35, 1])
    ax.hlines(y, a, b, lw=0.9, color="#898989")
    for k, vals in enumerate([a, b]):
        points = ax.scatter(
            vals,
            y,
            s=[28, 6][k],
            edgecolors="k",
            facecolors=["white", "k"][k],
            linewidth=0.7,
            label=labels[k],
            zorder=4 + k,
        )
        verify_points(points, np.column_stack([vals, y]))
    ax.legend(
        loc="lower center",
        bbox_to_anchor=(0.5, 1.01),
        ncol=2,
        handlelength=1,
        columnspacing=1,
        borderaxespad=0,
        handletextpad=0.35,
    )
    ax.set_yticks(y, [p[0] for p in pairs])
    ax.set_ylim(len(pairs) - 0.45, -0.55)
    ax.set_xlabel(job["ylabel"])
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.margins(x=0.12)
    delta.spines["left"].set_visible(False)
    delta.tick_params(left=False)
    delta.axvline(0, lw=0.7, color="k")
    delta.set_title(f"{labels[1]} − {labels[0]}", pad=5)
    delta.set_xlabel(job["change_label"])
    bars = delta.barh(y, b - a, height=0.44, color=job["accent"])
    for bar, (uid, before, after) in zip(bars, pairs):
        if bar.get_width() != after - before:
            raise ValueError("Delta disagrees with matched values")
    if np.any(a == b):
        delta.use_sticky_edges = False
        delta.margins(x=0.09)
    for k in np.flatnonzero(a == b):
        delta.scatter(
            [0], [k], s=10, facecolor="white", edgecolor="k", lw=0.65, zorder=4
        )
    return fig, {
        "pairs": len(pairs),
        "equal": int(np.sum(a == b)),
        "positive": int(np.sum(b > a)),
        "negative": int(np.sum(b < a)),
    }


def segments(path, job):
    gap = number(job["max_gap"])
    if gap <= 0:
        raise ValueError("Supply a positive maximum interval in x units")
    groups = {}
    for uid, t, v in read_table(path, [job["id"], job["time"], job["value"]]):
        series = groups.setdefault(uid, {})
        x = number(t)
        if x in series:
            raise ValueError("Duplicate series and timestamp")
        series[x] = number(v)
    if not groups:
        raise ValueError("Empty data")
    for uid, s in sorted(groups.items()):
        xy = np.array(sorted(s.items()))
        cuts = np.flatnonzero(np.diff(xy[:, 0]) > gap) + 1
        yield uid, np.split(xy, cuts)


def draw_traces(paths, job, w):
    groups = list(segments(paths[0], job))
    fig = new_figure(w, 24 * len(groups) + 11, layout="constrained")
    axes = fig.subplots(len(groups), 1, sharex=True, sharey=True, squeeze=False)[:, 0]
    stats = {}
    for ax, (uid, parts) in zip(axes, groups):
        for xy in parts:
            (line,) = ax.plot(
                *xy.T, color=job["accent"], lw=0.88, marker="o", ms=1.55, mew=0
            )
            verify_points(line, xy)
        ax.margins(x=0.015, y=0.1)
        ax.set_ylabel(uid, rotation=0, va="center", labelpad=8)
        ax.spines["bottom"].set_visible(ax is axes[-1])
        ax.tick_params(bottom=ax is axes[-1])
        stats[uid] = {"observations": sum(map(len, parts)), "breaks": len(parts) - 1}
    fig.supylabel(job["ylabel"], fontsize=7.5)
    axes[-1].set_xlabel(job["xlabel"])
    return fig, {"series": stats}


def draw_embedding(paths, job, w):
    rows = list(read_table(paths[0], [job["id"], job["x"], job["y"], job["group"]]))
    if not rows or len({r[0] for r in rows}) != len(rows):
        raise ValueError("Empty data or duplicated cell ID")
    xy = np.array([(number(x), number(y)) for _, x, y, _ in rows])
    group = np.array([r[3] for r in rows])
    palette = job["palette"]
    if set(group) != set(palette):
        raise ValueError("Palette must identify all and only the displayed groups")
    n = {g: int(np.sum(group == g)) for g in palette}
    tall = w < 120
    h = max(44, min(79, w * 0.55)) if tall else max(w * 0.43, len(n) * 5.4 + 12)
    fig = new_figure(w, h + len(n) * 5 + 14 if tall else h, layout="constrained")
    ax, key = (
        fig.subplots(2, 1, height_ratios=[h, len(n) * 5 + 6])
        if tall
        else fig.subplots(1, 2, width_ratios=[1.4, 1])
    )
    items = sorted(palette, key=lambda g: -n[g])
    for k, g in enumerate(items):
        color = palette[g]
        points = xy[group == g]
        artist = ax.scatter(
            *points.T, s=max(1.4, min(5, 5500 / len(xy))), color=color, lw=0
        )
        verify_points(artist, points)
        key.barh(k, n[g], color=color, height=0.62)
        key.annotate(
            str(n[g]),
            (n[g], k),
            xytext=(3, 0),
            textcoords="offset points",
            va="center",
            size=6.5,
        )
    ax.set_aspect("equal", adjustable="box")
    ax.set(xlabel=job["xlabel"], ylabel=job["ylabel"])
    ax.locator_params(axis="both", nbins=4)
    key.set_yticks(range(len(items)), items)
    key.set_ylim(len(items) - 0.4, -0.6)
    key.set_xlim(0, max(n.values()) * 1.36)
    key.set_xlabel("Cells")
    key.tick_params(axis="y", length=0)
    key.locator_params(axis="x", nbins=3)
    return fig, {"cells": len(rows), "groups": n}


def draw_field(paths, job, w):
    channels = job["channels"]
    roi = job["roi"]
    if len(roi) != 4 or not all(type(a) is int for a in roi):
        raise ValueError("Use integer x, y, width, height")
    x, y, r, s = roi
    if min(x, y) < 0 or min(r, s) <= 0:
        raise ValueError("Invalid crop")
    if not 2 <= len(channels) <= 3:
        raise ValueError("Supply two or three monochrome channels")
    planes, inputs = [], set()
    shape = None
    for spec, path in zip(channels, paths):
        frame = spec.get("frame", 0)
        if (path, frame) in inputs:
            raise ValueError("Repeated source channel")
        inputs.add((path, frame))
        with Image.open(path) as image:
            image.seek(frame)
            if image.mode not in ("P", "L", "I", "I;16", "F") or (
                image.mode == "P" and not spec.get("indexed_intensity")
            ):
                raise ValueError("Verify monochrome channel encoding")
            a = np.asarray(image, dtype=float)
        if shape is None:
            shape = a.shape
        if shape != a.shape or not np.isfinite(a).all():
            raise ValueError("Channel geometry mismatch or nonfinite intensities")
        lo, hi = map(number, spec["range"])
        if hi <= lo:
            raise ValueError("Invalid intensity range")
        planes.append(np.clip((a - lo) / (hi - lo), 0, 1))
    height, width = shape
    if x + r > width or y + s > height:
        raise ValueError("Crop exceeds field")
    rgb = sum(a[..., None] * to_rgb(c["color"]) for a, c in zip(planes, channels))
    merged = np.clip(rgb, 0, 1)
    cols = len(channels) + 1
    unit = (w - 12) / cols
    fig = new_figure(w, unit * (height / width + s / r) + 14, layout="constrained")
    axes = fig.subplots(2, cols, height_ratios=[height / width, s / r])
    for i, (label, plane) in enumerate(
        zip([c["label"] for c in channels] + ["Merge"], planes + [merged])
    ):
        ax, detail = axes[:, i]
        for target, arr in [(ax, plane), (detail, plane[y : y + s, x : x + r])]:
            target.set_axis_off()
            target.imshow(arr, interpolation="none", cmap="gray", vmin=0, vmax=1)
        if i == cols - 1:
            ax.add_patch(
                Rectangle(
                    (x - 0.5, y - 0.5), r, s, edgecolor="white", lw=0.65, fill=False
                )
            )
        ax.set_title(label)
    return fig, {
        "pixels": [width, height],
        "roi": roi,
        "calibration": "no physical scale drawn",
        "channels": len(channels),
    }


DRAW = {
    "paired": draw_pairs,
    "trace": draw_traces,
    "embedding": draw_embedding,
    "field": draw_field,
}


def run(config, destination):
    start = time.perf_counter()
    config = Path(config).resolve()
    dest = Path(destination)
    job = json.loads(config.read_text(encoding="utf-8-sig"))
    kind = job["kind"]
    if job.get("version") != 1 or kind not in DRAW:
        raise ValueError("Unknown job type or version")
    if not job.get("source") or not job.get("caption"):
        raise ValueError("Provide source and caption")
    w = number(job["width_mm"])
    if not 70 <= w <= 240:
        raise ValueError("Pilot width must be between 70 and 240 mm")
    files = [c["file"] for c in job["channels"]] if kind == "field" else [job["file"]]
    paths = [(config.parent / n).resolve(strict=True) for n in files]
    if any(
        Path(n).is_absolute() or not p.is_relative_to(config.parent)
        for n, p in zip(files, paths)
    ):
        raise ValueError("Use local inputs within the job folder")
    if dest.exists():
        raise FileExistsError("Choose a new destination")
    with mpl.rc_context():
        apply_style(chinese=bool(job.get("chinese")))
        mpl.rcParams.update({"figure.dpi": 144, "svg.hashsalt": "biofigwink"})
        fig, stats = DRAW[kind](paths, job, w)
        try:
            dest.mkdir(parents=True, exist_ok=False)
            size = tuple(fig.get_size_inches() * 25.4)
            qc = export_figure(
                fig,
                dest / "figure",
                size,
                sources=[config] + paths,
                review={"min_pt": 6},
            )
            report = dict(
                version=1,
                kind=kind,
                job_sha256=qc["sources"][0]["sha256"],
                inputs=dict(zip(files, [f["sha256"] for f in qc["sources"][1:]])),
                metrics=stats,
                size_mm=[round(float(s), 3) for s in size],
                structure=qc["structural_status"],
                flags=qc["screening"]["flags"],
                versions=qc["versions"],
                visual_review="pending",
                scientific_review="pending",
                outputs={k: v["sha256"] for k, v in qc["files"].items()},
                elapsed_seconds=round(time.perf_counter() - start, 3),
            )
            (dest / "caption.txt").write_text(
                job["caption"] + "\n" + job["source"] + "\n", encoding="utf-8"
            )
            (dest / "result.json").write_text(
                json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False),
                encoding="utf-8",
            )
            return report
        finally:
            plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job")
    parser.add_argument("destination")
    args = parser.parse_args()
    print(json.dumps(run(args.job, args.destination), ensure_ascii=False))
