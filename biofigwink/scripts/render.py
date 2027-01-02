"""BioFigWink portable renderer. Run: python render.py job.json new-folder"""

import argparse
import csv
import hashlib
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
    from .fluorescence import channel_views
    from .adapt import adapt, choose_kind, field_layout
    from .audit_labels import audit as audit_labels
    from .comparisons import VIEWS as comparison_views
    from .decide import decide, paired_review, change_view
    from .figure_data import verify_points
    from .information import plan
    from .publication import apply_style, export_figure, new_figure
    from .studies import VIEWS as base_views
    from .visual_qc import palette_check
else:
    from fluorescence import channel_views
    from adapt import adapt, choose_kind, field_layout
    from audit_labels import audit as audit_labels
    from comparisons import VIEWS as comparison_views
    from decide import decide, paired_review, change_view
    from figure_data import verify_points
    from information import plan
    from publication import apply_style, export_figure, new_figure
    from studies import VIEWS as base_views
    from visual_qc import palette_check


VIEWS = base_views | comparison_views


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


def draw_change_distribution(pairs, job, w):
    """Keep the full empirical distribution when individual bars would merge."""
    if not isinstance(job.get("change_label"), str) or not job["change_label"].strip():
        raise ValueError("Missing change_label")
    values = np.sort(np.array([b - a for _, a, b in pairs], dtype=float))
    if not np.isfinite(values).all():
        raise ValueError("Nonfinite paired change")
    x, counts = np.unique(values, return_counts=True)
    lo, hi = min(x[0], 0), max(x[-1], 0)
    pad = (hi - lo) * 0.05 or 1.0
    edges = np.r_[lo - pad, x, hi + pad]
    fig = new_figure(w, max(51, 0.68 * w), layout="constrained")
    ax = fig.subplots()
    ax.axvline(0, color="black", ls="--", lw=0.6)
    (line,) = ax.step(
        edges,
        np.r_[0.0, counts.cumsum() / len(values), 1.0],
        where="post",
        color=job["accent"],
    )
    verify_points(
        line,
        np.column_stack(
            [edges, np.searchsorted(values, edges, side="right") / len(values)]
        ),
    )
    ax.set(
        xlim=(edges[0], edges[-1]),
        ylim=(0, 1.04),
        xlabel=job["change_label"],
        ylabel="Cumulative proportion",
    )
    return fig, dict(
        pairs=len(values),
        positive=int(sum(values > 0)),
        negative=int(sum(values < 0)),
        equal=int(sum(values == 0)),
    )


def draw_changes(pairs, job, w):
    """Show signed within-pair differences in the input units."""
    for key in ("change_label", "unit_label"):
        if not isinstance(job.get(key), str) or not job[key].strip():
            raise ValueError(f"Missing {key} for paired change")
    ordered = sorted(pairs, key=lambda p: p[2] - p[1], reverse=True)
    values = np.array([after - before for _, before, after in ordered])
    if not np.isfinite(values).all():
        raise ValueError("Nonfinite paired change")
    rows = np.arange(len(values))
    height = max(43, (w - 17) / 1.94 + 13)
    fig = new_figure(w, height, layout="constrained")
    ax = fig.subplots()
    ax.spines["bottom"].set_visible(False)
    ax.set_xticks([])
    ax.set_xlim(-0.7, len(rows) - 0.3)
    ax.set_xlabel(job["unit_label"], labelpad=3)
    ax.set_ylabel(job["change_label"])
    ax.axhline(0, color="black", lw=0.6, zorder=3)
    bars = ax.bar(rows, values, width=0.77, color=job["accent"], linewidth=0)
    for row, (bar, (_, first, second)) in enumerate(zip(bars, ordered, strict=True)):
        center = bar.get_x() + bar.get_width() / 2
        if (
            not math.isclose(center, row, rel_tol=0, abs_tol=1e-9)
            or bar.get_y() != 0
            or bar.get_height() != second - first
        ):
            raise ValueError("Ranked change disagrees with matched values")
    equal = values == 0
    if equal.any():
        ax.hlines(
            np.zeros(equal.sum()),
            rows[equal] - 0.35,
            rows[equal] + 0.35,
            color="black",
            linewidth=2,
            zorder=4,
        )
    if equal.all():
        ax.set_yticks([0])
    ax.use_sticky_edges = False
    ax.margins(y=0.085)
    return fig, {
        "pairs": len(pairs),
        "positive": int(sum(values > 0)),
        "negative": int(sum(values < 0)),
        "equal": int(equal.sum()),
    }


def draw_levels(pairs, job, labels, w):
    """Marginal empirical distributions. Never interpret them as individual changes."""
    if not isinstance(job.get("ylabel"), str) or not job["ylabel"].strip():
        raise ValueError("Supply a label with measurement units")
    a, b = np.array([p[1:] for p in pairs]).T
    fig = new_figure(w, max(51, 0.68 * w), layout="constrained")
    ax = fig.subplots()
    left, right = min(a.min(), b.min()), max(a.max(), b.max())
    pad = (right - left) * 0.05 or abs(left) * 0.05 or 1
    for values, label, color, style in zip(
        (a, b), labels, (job["accent"], "black"), ("-", "--"), strict=True
    ):
        x, counts = np.unique(values, return_counts=True)
        edges = np.r_[left - pad, x, right + pad]
        cumulative = np.r_[0, counts.cumsum() / len(values), 1]
        (line,) = ax.step(
            edges, cumulative, where="post", color=color, ls=style, label=label
        )
        expected = np.searchsorted(np.sort(values), edges, side="right") / len(values)
        verify_points(line, np.column_stack([edges, expected]))
    ax.set_xlim(left - pad, right + pad)
    ax.set_ylim(0, 1.04)
    ax.set_xlabel(job["ylabel"])
    ax.set_ylabel("Cumulative proportion")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1), ncol=2)
    return fig, {
        "pairs": len(pairs),
        "positive": int(sum(b > a)),
        "negative": int(sum(b < a)),
        "equal": int(sum(b == a)),
    }


def draw_pairs(paths, job, w):
    pairs = paired(paths[0], job)
    review = plan("paired", job)
    labels = review["group_plan"]["labels"] if "group_plan" in review else job["labels"]
    if not isinstance(labels, list) or len(labels) != 2 or labels[0] == labels[1]:
        raise ValueError("Need two distinct condition labels")
    if review["paired_focus"] == "change":
        if change_view(len(pairs), w, job.get("change_view", "auto")) == "ecdf":
            return draw_change_distribution(pairs, job, w)
        return draw_changes(pairs, job, w)
    if review["paired_focus"] == "levels":
        return draw_levels(pairs, job, labels, w)
    a, b = np.array([p[1:] for p in pairs]).T
    y = np.arange(len(pairs))
    wrap = job.get("_wrap", 0)
    h = max(46, len(pairs) * 4.1 + 22) + (16 if wrap else 0)

    def fit(label, n):
        if not wrap:
            return label
        import textwrap

        return "\n".join(
            textwrap.fill(
                line,
                width=max(9, int(n * w / 85)),
                break_long_words=False,
                break_on_hyphens=False,
            )
            for line in label.split("\n")
        )

    fig = new_figure(w, h, layout="constrained")
    ax, delta = fig.subplots(1, 2, sharey=True, width_ratios=[1.35, 1])
    links = ax.hlines(y, a, b, lw=0.9, color="#898989")
    expected_links = [
        [(i_before, row), (i_after, row)]
        for row, (_, i_before, i_after) in enumerate(pairs)
    ]
    if not np.array_equal(links.get_segments(), expected_links):
        raise ValueError("Connector endpoints disagree with matched pairs")
    for k, vals in enumerate([a, b]):
        points = ax.scatter(
            vals,
            y,
            s=[28, 6][k],
            edgecolors="k",
            facecolors=["white", "k"][k],
            linewidth=0.7,
            label=fit(labels[k], 22),
            zorder=4 + k,
        )
        verify_points(points, [(pair[k + 1], row) for row, pair in enumerate(pairs)])
    ax.legend(
        loc="lower center",
        bbox_to_anchor=(0.5, 1.01),
        ncol=1 if wrap else 2,
        handlelength=1,
        columnspacing=1,
        borderaxespad=0,
        handletextpad=0.35,
    )
    if review["row_ids"] == "visible":
        ax.set_yticks(y, [p[0] for p in pairs])
    else:
        ax.set_yticks([])
    ax.set_ylim(len(pairs) - 0.45, -0.55)
    ax.set_xlabel(fit(job["ylabel"], 23))
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.margins(x=0.12)
    delta.spines["left"].set_visible(False)
    delta.tick_params(left=False)
    delta.axvline(0, lw=0.7, color="k")
    delta.set_title(fit(f"{labels[1]} − {labels[0]}", 18), pad=5)
    delta.set_xlabel(fit(job["change_label"], 18))
    bars = delta.barh(y, b - a, height=0.44, color=job["accent"])
    for row, (bar, (_, before, after)) in enumerate(zip(bars, pairs, strict=True)):
        center = bar.get_y() + bar.get_height() / 2
        if (
            bar.get_x() != 0
            or not math.isclose(center, row, rel_tol=0, abs_tol=1e-9)
            or bar.get_width() != after - before
        ):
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
    strip_mm = min(34, max(19, (w - 20) / job.get("_aspect", 4.87)))
    if len(groups) > 6:
        strip_mm = min(strip_mm, 198 / len(groups))
        if strip_mm < 13:
            raise ValueError("Split series into readable panels")
    fig = new_figure(w, strip_mm * len(groups) + 13, layout="constrained")
    axes = fig.subplots(len(groups), 1, sharex=True, sharey=True, squeeze=False)[:, 0]
    stats = {}
    for ax, (uid, parts) in zip(axes, groups):
        for xy in parts:
            (line,) = ax.plot(
                *xy.T,
                color=job["accent"],
                lw=0.8,
                marker="o" if len(xy) == 1 else None,
                ms=1.45,
                mew=0,
            )
            verify_points(line, xy)
        ax.margins(x=0.015, y=0.1)
        ax.set_ylabel(uid, rotation=0, va="center", labelpad=8)
        ax.spines["bottom"].set_visible(ax is axes[-1])
        ax.tick_params(bottom=ax is axes[-1])
        stats[uid] = {"observations": sum(map(len, parts)), "breaks": len(parts) - 1}
    fig.supylabel(job["ylabel"], fontsize=7)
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
    from matplotlib.textpath import TextPath

    longest = (
        max(
            TextPath(
                (0, 0),
                label,
                size=mpl.rcParams["ytick.labelsize"]
                if isinstance(mpl.rcParams["ytick.labelsize"], (int, float))
                else 6.5,
            )
            .get_extents()
            .width
            for label in palette
        )
        * 25.4
        / 72
    )
    counts = job.get("show_counts", False)
    tall = w < 92 + longest
    if not counts:
        # The identity key is sufficient. Area and count would change the question.
        cols = max(1, min(len(n), int((w-12)/(longest+10))))
        rows_key = (len(n)+cols-1)//cols
        base = min(96, w-10) if tall else min(108, w-longest-25)
        fig = new_figure(w, base + (rows_key*5+9 if tall else 0), layout="constrained")
        ax = fig.subplots()
        from matplotlib.lines import Line2D
        handles = []
        for label in sorted(palette, key=lambda name: -n[name]):
            pts = xy[group == label]
            artist = ax.scatter(*pts.T, s=max(1.4, min(5, 5500/len(xy))),
                                color=palette[label], edgecolors="none", lw=0)
            verify_points(artist, pts)
            handles.append(Line2D([], [], color=palette[label], marker="o",
                                  markeredgewidth=0, markersize=4, linewidth=0, label=label))
        ax.set_aspect("equal", adjustable="box")
        ax.set(xlabel=job["xlabel"], ylabel=job["ylabel"], xticks=[], yticks=[])
        ax.spines[["right","top"]].set_visible(False)
        ax.legend(handles=handles, loc="upper center" if tall else "center left",
                  bbox_to_anchor=(.5,-.10) if tall else (1.03,.5), ncol=cols if tall else 1,
                  frameon=False, handlelength=.8, handletextpad=.35, columnspacing=1)
        return fig, {"cells":len(rows),"groups":n}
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
        if job.get("show_counts", False):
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
    key.set_xlim(0, max(n.values()) * (1.36 if job.get("show_counts") else 1.05))
    key.set_xlabel("Cells")
    key.tick_params(axis="y", length=0)
    key.locator_params(axis="x", nbins=3)
    return fig, {"cells": len(rows), "groups": n}


def draw_group_key(embedding, stats, w):
    """Reuse the verified artists. Black cells belong to the named group."""
    import textwrap

    order = sorted(stats["groups"], key=lambda g: -stats["groups"][g])
    layers = [
        np.asarray(layer.get_offsets()) for layer in embedding.axes[0].collections
    ]
    if [len(layer) for layer in layers] != [stats["groups"][g] for g in order]:
        raise ValueError("Inconsistent group layers")
    ncol = 2 if w < 120 else (5 if len(order) == 10 else 4)
    ncol = min(ncol, len(order))
    nrow = math.ceil(len(order) / ncol)
    h = nrow * (min(32, w / ncol * 0.74) + 10)
    fig = new_figure(w, h, layout="constrained")
    grid = fig.subplots(nrow, ncol, squeeze=False, sharex=True, sharey=True)
    for i, axis in enumerate(grid.flat):
        axis.set_axis_off()
        if i >= len(order):
            continue
        axis.set_aspect("equal", adjustable="box")
        for k in sorted(range(len(order)), key=lambda k: k == i):
            xy = layers[k]
            artist = axis.scatter(
                *xy.T,
                s=1.4 if k == i else 1,
                color="black" if k == i else "#D5D5D5",
                lw=0,
                rasterized=len(order) * stats["cells"] > 4800,
            )
            verify_points(artist, xy)
        label = textwrap.fill(
            order[i], width=max(15, int(w / ncol / 1.65)), break_long_words=False
        )
        axis.set_title(label, fontsize=6.5, pad=2)
    return fig


def draw_field(paths, job, w):
    channels = job["channels"]
    labels = [c["label"].strip().casefold() for c in channels]
    if not all(labels) or len(set(labels)) != len(labels) or "merge" in labels:
        raise ValueError("Use distinct channel labels")
    rgb_keys = [to_rgb(c["color"]) for c in channels]
    if len(set(rgb_keys)) != len(channels) or (0.0, 0.0, 0.0) in rgb_keys:
        raise ValueError("Channel colors would hide or conflate signal")
    roi = job["roi"]
    if len(roi) != 4 or not all(type(a) is int for a in roi):
        raise ValueError("Use integer x, y, width, height")
    x, y, r, s = roi
    if min(x, y) < 0 or min(r, s) <= 0:
        raise ValueError("Invalid crop")
    if not 2 <= len(channels) <= 3:
        raise ValueError("Supply two or three monochrome channels")
    planes, inputs, profiles = [], set(), []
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
        if job.get("roi_profile"):
            need_y, need_x = y + s, x + r
            if need_y > a.shape[0] or need_x > a.shape[1]:
                raise ValueError("Crop exceeds field")
            profiles.append(a[y:need_y, x:need_x].mean(axis=0))
        planes.append(np.clip((a - lo) / (hi - lo), 0, 1))
    height, width = shape
    if x + r > width or y + s > height:
        raise ValueError("Crop exceeds field")
    display = job.get("single_channel_mode", "matched")
    planes, merged = channel_views(planes, rgb_keys, display)
    cols = len(channels) + 1
    minimum = number(job.get("min_native_dpi", 300))
    mode, full, crop, initial = field_layout(w, cols, width, height, r, s, minimum)
    compact = (
        job.get("reader_goal") == "localization"
        and not profiles
        and not job.get("detail_channels", False)
    )
    cell = (w - 3 - cols * 1.5) / (cols + 1)
    if compact and min(r, width) * 25.4 / cell >= minimum and r < width and cell >= 16:
        mode, full, crop = "overview", cell, cell
    fh, ch = full * height / width, crop * s / r
    offset = 43 if profiles else 0
    canvas_h = (fh + ch + 1.5 if mode == "rows" else max(fh, ch)) + 8 + offset
    fig = new_figure(w, canvas_h, layout="none")

    def panel(x0, y0, dx, dy):
        return fig.add_axes([x0 / w, (y0 + offset) / canvas_h, dx / w, dy / canvas_h])

    for i, (label, plane) in enumerate(
        zip([c["label"] for c in channels] + ["Merge"], planes + [merged])
    ):
        if mode == "overview":
            left = 1.5 + i * (full + 1.5)
            ax = panel(left, 1.5 + (max(fh, ch) - fh) / 2, full, fh)
            mid = left + full / 2
            detail = None
            if i == cols - 1:
                detail = panel(
                    left + full + 1.5, 1.5 + (max(fh, ch) - ch) / 2, crop, ch
                )
                fig.text(
                    (mid + full + 1.5) / w,
                    1 - 3.25 / canvas_h,
                    "Detail",
                    ha="center",
                    va="center",
                )
        elif mode == "rows":
            left = 1.5 + i * (full + 1.5)
            ax = panel(left, 1.5 + ch + 1.5, full, fh)
            detail = panel(left, 1.5, crop, ch)
            mid = left + full / 2
        else:
            left = 1.5 + i * (full + 1 + crop + 3.2)
            ax = panel(left, 1.5 + (max(fh, ch) - fh) / 2, full, fh)
            detail = panel(left + full + 1, 1.5 + (max(fh, ch) - ch) / 2, crop, ch)
            mid = left + (full + crop + 1) / 2
        for target, arr in [(ax, plane), (detail, plane[y : y + s, x : x + r])]:
            if target is None:
                continue
            target.set_axis_off()
            target.imshow(arr, interpolation="none", cmap="gray", vmin=0, vmax=1)
        if i == cols - 1:
            ax.add_patch(
                Rectangle(
                    (x - 0.5, y - 0.5), r, s, edgecolor="white", lw=0.65, fill=False
                )
            )
        fig.text(mid / w, 1 - 3.25 / canvas_h, label, ha="center", va="center")
    if profiles:
        profile_ax = fig.add_axes([14 / w, 11 / canvas_h, (w - 20) / w, 24 / canvas_h])
        for i, (channel, profile) in enumerate(zip(channels, profiles)):
            (line,) = profile_ax.plot(
                np.arange(r),
                profile,
                label=channel["label"],
                lw=0.75,
                color=["#111111", "#656565", "#303030"][i],
                ls=["-", "--", ":"][i],
            )
            verify_points(line, np.column_stack((np.arange(r), profile)))
        profile_ax.legend(
            ncol=len(channels),
            loc="lower center",
            bbox_to_anchor=(0.5, 1),
            borderaxespad=0,
            columnspacing=0.9,
            handletextpad=0.4,
        )
        profile_ax.set(xlabel="Column in crop (px)", ylabel="Mean intensity (a.u.)")
        profile_ax.locator_params(nbins=4)
    return fig, {
        "single_channel_mode": display,
        "raw_profiles": [v.tolist() for v in profiles],
        "layout": mode,
        "initial_dpi": round(initial, 1),
        "minimum_dpi": minimum,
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
    if job.get("version") in (4, 5):
        if __package__:
            from .studio import run as run4
        else:
            from studio import run as run4
        return run4(config, destination)
    if job.get("version") == 3 and job.get("design") in ("composite", "matched_blot", "structure_function", "library"):
        if __package__:
            from .plates import build
        else:
            from plates import build
        return build(config, destination)
    if job.get("version") in (2,3):
        if __package__:
            from .assembly import build
        else:
            from assembly import build
        return build(config, destination)
    kind = choose_kind(job)
    if job.get("version") != 1 or kind not in DRAW and kind not in VIEWS:
        raise ValueError("Unknown job type or version")
    job["kind"] = kind
    information = plan(kind, job)
    if not all(
        isinstance(job.get(k), str) and job[k].strip() for k in ("source", "caption")
    ):
        raise ValueError("Provide source and caption")
    w = number(job["width_mm"])
    if not 70 <= w <= 240:
        raise ValueError("Pilot width must be between 70 and 240 mm")
    files = (
        [c["file"] for c in job["channels"]]
        if kind == "field"
        else ([] if kind in VIEWS else [job["file"]])
    )
    if kind in VIEWS:
        files = list(job["files"].values())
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
        groups = None
        if kind == "embedding" and "palette" not in job:
            groups = [row[0] for row in read_table(paths[0], [job["group"]])]
        if kind in VIEWS:
            design = {"kind": kind, "color_source": "job or method preset"}
        else:
            job, design = adapt(job, groups)
        if kind == "paired":
            design["decision"] = paired_review(
                paired(paths[0], job), w, information["paired_focus"]
            )
            if information["paired_focus"] == "change":
                count = len(paired(paths[0], job))
                view = change_view(count, w, job.get("change_view", "auto"))
                design["decision"].update(
                    draft=view, estimated_pitch_mm=round((w - 17) / count, 3)
                )
                if view == "ecdf":
                    information["canvas"] = (
                        "signed change, units, zero and cumulative proportion"
                    )
                    information["caption"] = (
                        "second minus first, paired denominator and empirical cumulative distribution"
                    )
                    if any(
                        s in job["caption"].casefold()
                        for s in (
                            "one bar",
                            "each bar",
                            "ranked bar",
                            "每根柱",
                            "排序柱",
                        )
                    ):
                        raise ValueError(
                            "Update caption to match the empirical distribution"
                        )
        else:
            design["decision"] = decide(kind, job.get("reader_goal"), files=paths)
        if kind == "embedding":
            design["palette"] = job["palette"]
            design["color_checks"] = palette_check(job["palette"])
        if kind == "field":
            design["channel_colors"] = [c["color"] for c in job["channels"]]
        if kind in ("paired", "trace"):
            design["accent"] = job["accent"]
        job.pop("_wrap", None)
        if kind in VIEWS:
            fig, stats = VIEWS[kind](dict(zip(job["files"], paths)), job, w)
        else:
            fig, stats = DRAW[kind](paths, job, w)
        try:
            dest.mkdir(parents=True, exist_ok=False)
            attempts = []
            for attempt in range(2):
                size = tuple(fig.get_size_inches() * 25.4)
                try:
                    qc = export_figure(
                        fig,
                        dest / "figure",
                        size,
                        sources=[config] + paths,
                        review={"min_pt": 6, "min_dpi": stats.get("minimum_dpi", 300)},
                    )
                except RuntimeError:
                    if not (dest / "figure.qc.json").exists():
                        raise
                    qc = json.loads(
                        (dest / "figure.qc.json").read_text(encoding="utf8")
                    )
                    if qc["structural_status"] != "fail" or any(
                        not c["passed"] and c["name"] != "visible_text_inside_canvas"
                        for c in qc["checks"]
                    ):
                        raise
                issues = sorted({item["code"] for item in qc["screening"]["flags"]})
                attempts.append(
                    dict(issues=issues, width_mm=w, structure=qc["structural_status"])
                )
                if (
                    attempt == 0
                    and kind == "paired"
                    and set(issues) & {"text_collision", "outside", "data_overlap"}
                ):
                    plt.close(fig)
                    fig, after = draw_pairs(paths, dict(job, _wrap=True), w)
                    if after != stats:
                        raise RuntimeError("Repair changed the evidence")
                    continue
                if qc["structural_status"] != "pass":
                    raise RuntimeError("Text does not fit. Inspect figure.qc.json")
                break
            csv_inputs = [p for p in paths if p.suffix.lower() == ".csv"]
            if csv_inputs:
                information["source_label_review"] = audit_labels(
                    dest / "figure.svg", csv_inputs
                )
            report = dict(
                version=1,
                kind=kind,
                job_sha256=qc["sources"][0]["sha256"],
                inputs=dict(zip(files, [f["sha256"] for f in qc["sources"][1:]])),
                metrics=stats,
                information_review=information,
                attempts=attempts,
                design=design,
                rasters=qc["screening"]["raster_estimates"],
                size_mm=[round(float(s), 3) for s in size],
                structure=qc["structural_status"],
                flags=qc["screening"]["flags"],
                versions=qc["versions"],
                visual_review="pending",
                scientific_review="pending",
                outputs={k: v["sha256"] for k, v in qc["files"].items()},
                elapsed_seconds=round(time.perf_counter() - start, 3),
            )
            if (
                kind == "embedding"
                and design["color_checks"]
                and len(stats["groups"]) <= 10
            ):
                proof = draw_group_key(fig, stats, w)
                try:
                    key = export_figure(
                        proof,
                        dest / "groups",
                        tuple(proof.get_size_inches() * 25.4),
                        sources=[config] + paths,
                        review={"min_pt": 6},
                    )
                    report["group_key"] = {
                        "structure": key["structural_status"],
                        "flags": key["screening"]["flags"],
                        "outputs": {k: v["sha256"] for k, v in key["files"].items()},
                    }
                    (dest / "groups.txt").write_text(
                        "Each panel highlights the named group in black. Remaining cells are gray. Coordinates and scale are shared.\n"
                        + job["source"]
                        + "\n",
                        encoding="utf8",
                    )
                finally:
                    plt.close(proof)
            if kind == "field":
                reading = (
                    "Each channel shows the field above its matching crop."
                    if stats["layout"] == "rows"
                    else "Each pair shows the field on the left and its matching crop on the right."
                )
                if stats["layout"] == "overview":
                    reading = "Individual channels are followed by their merge. The final image enlarges the boxed region of the merge."
                if job.get("roi_profile"):
                    reading += " Lines show mean raw intensity per column of the marked crop, before display scaling. Pixels are not biological replicates."
                if stats["single_channel_mode"] == "grayscale":
                    reading += " Individual channels are grayscale."
                else:
                    reading += " Single channels use the same colors as the merge."
                design["reading_order"] = reading
            risk_note = ""
            change_note = ""
            if information.get("paired_focus") == "levels":
                change_note = (
                    "Curves show the fraction at or below each value for the same "
                    f"{stats['pairs']} paired units at both conditions.\n"
                )
            if information.get("paired_focus") == "change":
                labels = (
                    information.get("group_plan", {}).get("labels") or job["labels"]
                )
                change_note = (
                    f"Each bar shows one paired change ({labels[1]} minus {labels[0]}), "
                    "ordered from largest to smallest.\n"
                )
                if design["decision"]["draft"] == "ecdf":
                    change_note = (
                        f"The curve shows the fraction of {stats['pairs']} paired changes "
                        f"({labels[1]} minus {labels[0]}) at or below each value. The dashed line marks zero.\n"
                    )
                elif stats["equal"]:
                    change_note += (
                        "Short black marks at zero indicate unchanged pairs.\n"
                    )
            if kind == "survival" and information["risk_table"] == "supplement":
                with (dest / "risk.csv").open(
                    "w", encoding="utf8", newline=""
                ) as stream:
                    writer = csv.writer(stream)
                    writer.writerow(["arm", "days", "at_risk"])
                    for group, summary in stats["arms"].items():
                        for day, count in zip(
                            stats["days"], summary["at_risk"], strict=True
                        ):
                            writer.writerow([group, day, count])
                report["outputs"]["risk_csv"] = hashlib.sha256(
                    (dest / "risk.csv").read_bytes()
                ).hexdigest()
                risk_note = "Numbers at risk just before each time point are provided in risk.csv.\n"
            (dest / "caption.txt").write_text(
                job["caption"]
                + "\n"
                + (design["reading_order"] + "\n" if kind == "field" else "")
                + change_note
                + risk_note
                + job["source"]
                + "\n",
                encoding="utf-8",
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
