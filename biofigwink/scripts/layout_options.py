"""Arrange existing measurements without altering statistics. No linguistic inference."""

import math
from matplotlib.lines import Line2D
import numpy as np


def settings(job):
    return job.get("_v4", {}).get("art_direction", {}).get("brief", {})


def alternatives(job, base):
    if "_v4" not in job or not job["_v4"].get("art_direction"):
        return base
    prefs = settings(job)
    where = prefs.get("legend", "auto")
    if set(base) == {"top", "side"} and where != "auto":
        return ["side" if where == "right" else "top"]
    if len(base) > 1:
        return base
    if where != "auto":
        return ["key_" + where]
    if len(job.get("groups", [])) >= 2 and job["family"] in {
        "ecdf",
        "survival",
        "association",
        "grouped",
        "histogram",
        "composition",
        "classification",
        "box",
        "paired",
        "violin",
        "column",
        "kinetics",
        "trajectory",
        "dose",
        "availability",
        "parent",
        "followup",
    }:
        return ["key_top", "key_right"]
    return base


def legend_columns(labels, renderer, fp, room_pt):
    if not labels:
        return 1
    lengths = [
        renderer.get_text_width_height_descent(x, fp, False)[0] * 72 / renderer.dpi
        for x in labels
    ]
    for n in range(len(labels), 1, -1):
        blocks = np.array_split(lengths, n)
        width = (
            sum(max(b) for b in blocks)
            + (n - 1) * fp.get_size_in_points() * 0.95
            + n * fp.get_size_in_points() * 2.35
        )
        if width < room_pt:
            return n
    return 1


def arrange(fig, job, layout, metrics):
    direction = job.get("_v4", {}).get("art_direction", {})
    if not direction:
        return
    prefs = direction["brief"]
    axes = [a for a in fig.axes if a.get_visible() and not hasattr(a, "_colorbar")]
    labels = prefs.get("axis_labels", {})
    if labels:
        if len(axes) != 1 or not axes[0].axison:
            raise ValueError(
                "Assign explicit labels to the intended axis in an authored layout"
            )
        a = axes[0]
        for key, name in labels.items():
            old = getattr(a, "get_" + key + "label")()
            getattr(a, "set_" + key + "label")(name)
            metrics.setdefault("label_edits", []).append(
                {"axis": key, "from": old, "to": name}
            )
    for a in axes:
        legend = a.get_legend()
        if legend is None:
            continue
        names = [q.get_text() for q in legend.get_texts()]
        handles, lab = a.get_legend_handles_labels()
        # Custom proxies have their own keys. Preserve their semantics.
        if names != lab or len(set(names)) != len(names):
            continue
        lines = [x for x in handles if isinstance(x, Line2D)]
        if (
            len(lines) == len(handles)
            and 1 < len(lines) <= 5
            and all(
                z.get_linestyle() == "-" and z.get_marker() in (None, "", "None")
                for z in lines
            )
        ):
            if (
                direction["color_check"].get("gray_pairs")
                or job["_v4"].get("facts", {}).get("monochrome")
                or job.get("declarations", {}).get("monochrome")
            ):
                patterns = [
                    "-",
                    (0, (4, 1.6)),
                    (0, (1, 1.5)),
                    (0, (5, 1.4, 1, 1.4)),
                    (0, (2, 1.5)),
                ]
                for i, (curve, handle) in enumerate(zip(lines, legend.legend_handles)):
                    curve.set_linestyle(patterns[i])
                    handle.set_linestyle(patterns[i])
                metrics["redundant_line_keys"] = list(names)
        if not layout.startswith("key_") or len(axes) != 1:
            continue
        pos = layout[4:]
        fp = legend.get_texts()[0].get_fontproperties()
        count = legend_columns(
            names, fig.canvas.get_renderer(), fp, fig.get_figwidth() * 72 - 36
        )
        a.legend(
            handles,
            names,
            title=legend.get_title().get_text() or None,
            ncol=count if pos == "top" else 1,
            prop=fp,
            frameon=False,
            loc="lower center" if pos == "top" else "center left",
            bbox_to_anchor=(0.5, 1.01) if pos == "top" else (1.01, 0.5),
            columnspacing=0.95,
            handlelength=1.65,
            handletextpad=0.55,
            borderaxespad=0.25,
        )
        metrics["key_placement"] = pos


def pressure(fig):
    """Physical constraints only. The operator decides what actually reads better."""
    out = []
    loss = 0
    for a in fig.axes:
        if not a.get_visible() or not a.axison or hasattr(a, "_colorbar"):
            continue
        b = a.get_window_extent()
        width, height = np.array([b.width, b.height]) * 25.4 / fig.dpi
        text = a.get_xticklabels() + a.get_yticklabels()
        em = max([t.get_fontsize() for t in text] + [6]) * 25.4 / 72
        # Prefer preserving usable reading space to bringing the frame near the page edge.
        loss += max(0, 12 * em - width) / max(width, 1) + max(0, 8 * em - height) / max(
            height, 1
        )
        out.append(
            dict(width_mm=round(float(width), 2), height_mm=round(float(height), 2))
        )
    return out, float(loss)
