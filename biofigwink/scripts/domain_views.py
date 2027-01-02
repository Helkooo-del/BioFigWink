"""Visual conventions keyed to measurement structure. This layer receives no prose."""

import numpy as np
from matplotlib.ticker import MaxNLocator
from matplotlib.collections import LineCollection
from matplotlib.colors import to_rgba
from matplotlib.container import BarContainer


def ordered_trace(ax, x, y, color, step=1):
    x, y = np.asarray(x), np.asarray(y)
    if len(x) < 2:
        return
    if np.any(np.diff(x) <= 0):
        raise ValueError("Unordered sequence")
    adjacent = np.diff(x) == step
    xy = np.stack((x, y), axis=1)
    segments = np.stack((xy[:-1], xy[1:]), axis=1)[adjacent]
    if len(segments):
        line = LineCollection(
            segments, colors=color, linewidths=0.52, alpha=0.68, zorder=1
        )
        line.set_gid("adjacent-observations")
        ax.add_collection(line)
    ax.margins(x=0.02)
    ax.xaxis.set_major_locator(MaxNLocator(7, integer=True))


def state_marks(ax, x, y, state, names, colors, meta, background=False):
    """One colour per state, draw less prevalent states last. Keep all points and zero states."""
    from matplotlib.lines import Line2D

    counts = np.bincount(state, minlength=len(names))
    if len(counts) != len(names) or int(sum(counts)) != len(x):
        raise ValueError("Unmapped state")
    levels = ["#B7BDC4", colors[0], colors[1], "#684196"]
    majority = int(np.argmax(counts))
    if counts[majority] > 0.80 * len(state):
        levels[majority] = "#89929D" if majority == 0 else "#827899"
        if majority != 0:
            levels[0] = "#1A2531"
    width = ax.figure.get_figwidth() * 72
    size = np.clip(0.22 * (width * 0.77) ** 2 / len(state), 1, 13)
    handles = []
    for i in np.argsort(-counts, kind="stable"):
        subset = state == i
        small = counts[i] < 0.03 * len(state)
        z = ax.scatter(
            x[subset],
            y[subset],
            s=size * (1.32 if small else 1),
            edgecolors="none",
            c=levels[i],
            alpha=0.62 if background and not small else 1,
            rasterized=len(x) > 2000,
            zorder=2 + int(small),
        )
        z.set_gid(f"state-{i}")
        z._keep_visual_size = True
        if subset.any():
            np.testing.assert_allclose(z.get_offsets(), np.c_[x[subset], y[subset]])
            if small and len(state) > 150 and counts[i] <= max(3, 0.01 * len(state)):
                ring = ax.scatter(
                    x[subset],
                    y[subset],
                    s=max(size * 3.4, 22),
                    facecolors="none",
                    edgecolors=levels[i],
                    linewidths=0.65,
                    zorder=4,
                )
                ring._keep_visual_size = True
                ring.set_gid(f"locators-{i}")
                meta.setdefault("display_notes", []).append(
                    "Open locator rings mark existing "
                    + str(names[i])
                    + " sites, not extra observations."
                )
    for i, name in enumerate(names):
        if i in (1, 2):
            name = str(name) + " only"
        if not counts[i]:
            name += " (absent)"
        handles.append(
            Line2D(
                [],
                [],
                marker="o",
                linestyle="",
                mec="none",
                mfc=levels[i],
                markersize=4.4,
                label=name,
            )
        )
    ax.legend(
        handles=handles,
        loc="lower center",
        bbox_to_anchor=(0.5, 1),
        ncol=min(len(handles), 4 if width >= 300 else 2),
        handlelength=0.65,
        columnspacing=1,
        handletextpad=0.45,
        frameon=False,
    )
    meta["states"] = {n: int(c) for n, c in zip(names, counts)}
    meta.setdefault("display_notes", []).append(
        "Detection counts: "
        + ", ".join(f"{k} {c}" for k, c in meta["states"].items())
        + "."
    )


def matrix(fig, a, raw, scaled, samples, genes, view, width, report):
    """Render dendrogram segments on the actual heatmap coordinate system."""
    from scipy.cluster.hierarchy import linkage, leaves_list, dendrogram

    genes = np.asarray(genes)
    samples = np.asarray(samples)
    rv = linkage(scaled, method="average")
    ri = leaves_list(rv)
    ci = np.arange(len(samples))
    col_tree = view == "columns"
    if col_tree:
        cv = linkage(scaled.T, method="average")
        ci = leaves_list(cv)
    values = (raw if view == "raw" else scaled)[ri][:, ci]
    props = (
        {"cmap": "magma"}
        if view == "raw"
        else {
            "cmap": "RdBu_r",
            "vmin": -np.max(abs(scaled)),
            "vmax": np.max(abs(scaled)),
        }
    )
    dense = len(ri) > min(65, max(18, int(fig.get_figheight() * 25.4 / 3.05)))
    art = a.pcolormesh(
        np.arange(len(ci) + 1) - 0.5,
        np.arange(len(ri) + 1) - 0.5,
        values,
        **props,
        rasterized=values.size > 6000,
    )
    a.set_ylim(len(ri) - 0.5, -0.5)
    a.set_xlim(-0.5, len(ci) - 0.5)
    a.spines[:].set_visible(False)
    a.tick_params(length=0, pad=2)
    if len(ci) < max(10, width / 3):
        a.set_xticks(range(len(ci)), samples[ci])
        if max(map(len, samples)) * len(ci) * 1.4 > width * 0.56:
            for t in a.get_xticklabels():
                t.set_rotation(55)
                t.set_ha("right")
    else:
        a.set_xticks([])
        a.set_xlabel(f"Samples (n = {len(ci)})")
    if not dense:
        a.set_yticks(range(len(ri)), genes[ri], fontsize=6.2)
        a.yaxis.tick_right()
    else:
        a.set_yticks([])
        a.set_ylabel(f"Features (n = {len(ri)})")
        a.yaxis.set_label_position("right")
    for tree, left, order in [(rv, True, ri)] + ([(cv, False, ci)] if col_tree else []):
        seg = dendrogram(tree, no_plot=True)
        if list(order) != seg["leaves"]:
            raise ValueError("Clustering and displayed order disagree")
        side = a.inset_axes([-0.19, 0, 0.178, 1] if left else [0, 1.014, 1, 0.16])
        links = []
        for ic, dc in zip(seg["icoord"], seg["dcoord"]):
            pos = (np.array(ic) - 5) / 10
            links.append(np.c_[dc, pos] if left else np.c_[pos, dc])
        side.add_collection(
            LineCollection(links, colors="#303338", linewidths=0.38 if dense else 0.54)
        )
        span = max(float(tree[:, 2].max()), 1e-9)
        if left:
            side.set(xlim=(span * 1.04, 0), ylim=a.get_ylim())
        else:
            side.set(xlim=a.get_xlim(), ylim=(0, span * 1.04))
        side.set_axis_off()
    cb = fig.colorbar(art, ax=a, location="bottom", pad=0.09, shrink=0.56, aspect=24)
    cb.locator = MaxNLocator(nbins=4)
    cb.update_ticks()
    cb.set_label("log2(1 + abundance)" if view == "raw" else "Row z score", labelpad=1)
    cb.ax.tick_params(labelsize=6.5, length=2, pad=2)
    cb.outline.set_visible(False)
    if not np.allclose(art.get_array(), values):
        raise ValueError("Matrix values changed")
    report["matrix_order"] = {
        "rows": genes[ri].tolist(),
        "columns": samples[ci].tolist(),
        "dense": bool(dense),
    }
    report.setdefault("display_notes", []).append(
        "Rows clustered by average linkage on Euclidean distances of row z scores. "
        + (
            "Samples clustered separately."
            if col_tree
            else "Original sample order retained."
        )
        + " Row and column keys accompany the figure."
    )


def bounded_pair(a, x, y, full, meta):
    if __package__:
        from .measurement_profile import probability_window
    else:
        from measurement_profile import probability_window
    low, high = probability_window(x, y, full)
    a.set(xlim=(low, high), ylim=(low, high), aspect="equal")
    if (low, high) != (0.0, 1.0):
        meta.setdefault("display_notes", []).append(
            f"Matched probability axes display {low:g}–{high:g}. All observed bins are shown."
        )
    for axis in (a.xaxis, a.yaxis):
        axis.set_major_locator(MaxNLocator(5, steps=[1, 2, 2.5, 5, 10]))
    meta["probability_limits"] = [low, high]


def magnify_tail(a, meta):
    """Only inset a small positive tail when an unoccupied corner exists."""
    bars = [c for c in a.containers if isinstance(c, BarContainer)]
    if len(bars) != 1 or bars[0].orientation != "vertical":
        return
    bars = bars[0]
    n = len(bars)
    if not 3 <= n <= 14:
        return
    z = np.array([p.get_height() for p in bars], float)
    if min(z) < 0 or max(z) <= 0 or any(p.get_y() != 0 for p in bars):
        return
    peak = int(np.argmax(z))
    sel = np.flatnonzero(np.arange(n) != peak)
    if peak not in (0, n - 1) or max(z[sel]) > 0.06 * max(z) or not np.any(z[sel] > 0):
        return
    labels = [q.get_text() for q in a.get_xticklabels()]
    if len(labels) != n or max(map(len, labels)) > 10 or a.get_legend() or len(a.lines):
        return
    if len(sel) > 6:
        return
    loc = [0.49 if peak == 0 else 0.18, 0.43, 0.44, 0.47]
    p = a.inset_axes(loc)
    shown = p.bar(
        range(len(sel)),
        z[sel],
        width=0.62,
        color=[bars[i].get_facecolor() for i in sel],
    )
    p.set_xticks(range(len(sel)), [labels[i] for i in sel])
    p.yaxis.set_major_locator(MaxNLocator(3))
    p.set_ylim(0, max(z[sel]) * 1.18)
    p.tick_params(labelsize=6.1, length=2, pad=2)
    p.set_title("Expanded scale", fontsize=6.5, pad=3)
    np.testing.assert_allclose([b.get_height() for b in shown], z[sel])
    meta["detail_indices"] = sel.tolist()
    meta.setdefault("display_notes", []).append(
        "Inset repeats the smaller categories in the same units with its own zero-based scale."
    )


def finish(fig, j, meta):
    """Apply typographic and dimensional conventions after application of a literature style."""
    k, v = j["family"], j["view"]
    from matplotlib.collections import PathCollection

    for a in fig.axes:
        if a.get_label() == "<colorbar>":
            a.tick_params(labelsize=6.5, length=2, width=0.5, pad=2)
            continue
        a.tick_params(which="major", direction="out", width=0.62)
        if k in {"association", "volcano", "ma", "change", "pca", "response"}:
            for p in a.collections:
                if isinstance(p, PathCollection) and len(p.get_offsets()) >= 700:
                    p.set_rasterized(True)
                    if p.get_array() is None and len(p.get_offsets()) >= 2000:
                        p.set_alpha(0.78)
        if k in (
            "calibration",
            "classification",
            "availability",
            "histogram",
            "kinetics",
            "parent",
            "composition",
            "contact",
            "channel",
            "pixels",
            "intersection",
            "followup",
            "pca",
            "ranking",
        ):
            # Separate discrete bins at visible resolution. Continuous histograms
            # and stacked components must meet exactly.
            if (
                k
                in {
                    "composition",
                    "contact",
                    "kinetics",
                    "availability",
                    "pca",
                    "intersection",
                    "calibration",
                }
                and len(a.containers) == 1
                and isinstance(a.containers[0], BarContainer)
            ):
                patches = a.containers[0]
                if patches.orientation == "vertical" and len(patches) > 1:
                    centres = np.array([p.get_x() + p.get_width() / 2 for p in patches])
                    pitch = np.min(np.diff(centres))
                    if pitch > 0:
                        target = pitch * (
                            0.61
                            if len(patches) < 6
                            else 0.74 if len(patches) < 35 else 0.8
                        )
                        for p, x in zip(patches, centres):
                            p.set_width(target)
                            p.set_x(x - target / 2)
                    if not hasattr(a, "_bfw_categories") and k in {
                        "kinetics",
                        "calibration",
                        "contact",
                        "availability",
                    }:
                        a.xaxis.set_major_locator(MaxNLocator(7, integer=True))
            if k in {
                "composition",
                "pca",
                "kinetics",
                "intersection",
                "availability",
                "parent",
            }:
                magnify_tail(a, meta)
        if k in ("geometry", "residue", "contact") and v in (
            "bend",
            "step",
            "degree",
            "distances",
        ):
            a.xaxis.set_major_locator(MaxNLocator(7, integer=True))
        if k == "geometry" and v in ("bend", "step"):
            for p in list(a.collections):
                if isinstance(p, PathCollection):
                    x, y = p.get_offsets().T
                    size = float(
                        np.clip((j["width_mm"] * 1.6 / max(1, len(x))) ** 2, 1.0, 6.5)
                    )
                    p.set_sizes([size])
                    ordered_trace(a, x, y, p.get_facecolors()[0])
        if (
            k in ("trajectory", "dose", "grouped", "survival", "roc")
            and len(a.lines) > 1
        ):
            # Make group identity legible in grayscale without changing point positions.
            for i, curve in enumerate(
                [
                    ln
                    for ln in a.lines
                    if ln.get_linestyle() == "-"
                    and len(ln.get_xdata()) >= 2
                    and ln.get_marker() in ("None", None, "")
                ]
            ):
                if k == "roc" and v == "threshold" and i == 1:
                    curve.set_linestyle((0, (4, 2)))
            if k == "roc" and v == "threshold" and a.get_legend():
                handles = a.get_legend().legend_handles
                if len(handles) > 1:
                    handles[1].set_linestyle("--")
