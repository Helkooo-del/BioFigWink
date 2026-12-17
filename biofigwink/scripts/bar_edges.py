"""Decide categorical bar boundaries at final print size, preserving the estimand."""

from collections import defaultdict
from statistics import median
import math
import numpy as np
from matplotlib.container import BarContainer
from matplotlib.collections import PathCollection
from matplotlib.colors import to_hex
from matplotlib.patches import Rectangle

MODES = ("auto", "on", "off", "preserve")
CONTINUOUS = {"histogram", "pixels", "geometry", "variability"}
BIN_VIEWS = {
    ("paired", "change_hist"),
    ("classification", "scores"),
    ("contact", "degree"),
}


def validate(mode):
    if mode not in MODES:
        raise ValueError("bar_outline must be auto, on, off or preserve")
    return mode


def _over(rgba, base):
    return np.array(rgba[:3]) * rgba[3] + np.array(base) * (1 - rgba[3])


def _light(rgb):
    c = np.asarray(rgb)
    return float(
        np.dot(
            np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4),
            [0.2126, 0.7152, 0.0722],
        )
    )


def _contrast(a, b):
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)


def _decision(
    mode, family, view, thin, stacked, continuous, low, summary, grouped, near
):
    if mode != "auto":
        return mode == "on", "explicit " + mode
    if continuous or family in CONTINUOUS or (family, view) in BIN_VIEWS:
        return False, "continuous bins or sequence"
    if thin:
        return False, "insufficient printed bar width"
    if stacked:
        return (
            low or near,
            "low-contrast segments" if low or near else "distinct stacked fills",
        )
    if low:
        return True, "low contrast with background"
    if summary:
        return True, "discrete summary with uncertainty or individual observations"
    if grouped:
        return True, "adjacent experimental groups"
    return False, "distinct, separated fills"


def _paint(rect):
    return (rect.get_edgecolor(), rect.get_linewidth(), rect.get_joinstyle())


def _restore(rect):
    state = getattr(rect, "_bfw_outline", None)
    if state is not None:
        original, computed = state
        if _paint(rect) == computed:
            rect.set_edgecolor(original[0])
            rect.set_linewidth(original[1])
            rect.set_joinstyle(original[2])
        del rect._bfw_outline


def _style(rect, color, width):
    original = _paint(rect)
    rect.set_edgecolor(color)
    rect.set_linewidth(width)
    if width:
        rect.set_joinstyle("miter")
    rect._bfw_outline = (original, _paint(rect))


def apply(fig, mode="auto", family="", view=""):
    """Run after layout. Never replace data, point edges, explicit strokes or hatches."""
    validate(mode)
    result = []
    if mode == "preserve":
        return result
    for legend in [*fig.legends, *(ax.get_legend() for ax in fig.axes)]:
        if legend:
            for rect in legend.get_patches():
                _restore(rect)
    for ai, ax in enumerate(fig.axes):
        if not ax.get_visible():
            continue
        containers = [c for c in ax.containers if isinstance(c, BarContainer)]
        if not containers:
            continue
        backdrop = _over(ax.get_facecolor(), _over(fig.get_facecolor(), [1, 1, 1]))
        bg = _light(backdrop)
        for orient in ("vertical", "horizontal"):
            horizontal = orient == "horizontal"
            batches = [c for c in containers if c.orientation == orient]
            entries = []
            for c in batches:
                for b in c.patches:
                    _restore(b)
                    if not b.get_visible() or b.get_alpha() == 0:
                        continue
                    box = b.get_window_extent()
                    short, long = (
                        (box.height, box.width)
                        if horizontal
                        else (box.width, box.height)
                    )
                    if not math.isfinite(short + long) or min(short, long) <= 1e-8:
                        continue
                    left = box.y0 if horizontal else box.x0
                    face = _over(b.get_facecolor(), backdrop)
                    entries.append(
                        (float(left), float(left + short), b, c, _light(face))
                    )
            if not entries:
                continue
            entries.sort(key=lambda t: t[0])
            widths = [(right - left) * 72 / fig.dpi for left, right, *_ in entries]
            width = median(widths)
            gaps = [(t[0] - s[1]) * 72 / fig.dpi for s, t in zip(entries, entries[1:])]
            stacked = any(
                abs(l - x) < 0.01 and abs(r - y) < 0.01 and c is not d
                for (l, r, _, c, _), (x, y, _, d, _) in zip(entries, entries[1:])
            )
            joined = bool(gaps) and not stacked and all(abs(g) < 0.02 for g in gaps)
            low = min(_contrast(row[4], bg) for row in entries) < 1.85
            near = any(
                a[3] is not b[3]
                and abs(a[0] - b[0]) < 0.01
                and _contrast(a[4], b[4]) < 1.4
                for a, b in zip(entries, entries[1:])
            )
            summary = any(c.errorbar is not None for c in batches) or any(
                isinstance(x, PathCollection)
                and x.get_visible()
                and len(x.get_offsets()) > 1
                for x in ax.collections
            )
            grouped = (family, view) in {
                ("grouped", "bars"),
                ("forest", "observed"),
            } or (len(batches) > 1 and any(-0.02 <= g < 0.22 * width for g in gaps))
            show, reason = _decision(
                mode,
                family,
                view,
                width < 3.0,
                stacked,
                joined and not grouped,
                low,
                summary,
                grouped,
                near,
            )
            # Use a consistent stroke for all comparable categories. The axis remains heavier.
            edge = "#222222" if bg > 0.24 else "#F2F2F2"
            spine = min(
                (
                    s.get_linewidth()
                    for s in ax.spines.values()
                    if s.get_visible() and s.get_linewidth() > 0
                ),
                default=0.6,
            )
            stroke = round(
                min(0.38 if stacked else 0.55, spine, max(0.28, 0.055 * width)), 2
            )
            if mode == "auto" and grouped and not stacked:
                positive = [g for g in gaps if g > 0.02]
                if positive:
                    stroke = round(min(stroke, max(0.28, min(positive) * 0.62)), 2)
            if mode == "on":
                stroke = round(min(stroke, max(0.1, width * 0.15)), 2)
            keyed = defaultdict(list)
            changed = []
            preserved = 0
            for _, _, b, c, _ in entries:
                # Keep custom borders, transparent locks and texture coding in automatic mode.
                if b.get_hatch() or (
                    mode == "auto"
                    and (b.get_linewidth() == 0 or b.get_edgecolor()[3] > 0)
                ):
                    preserved += 1
                    continue
                if not show and mode == "auto":
                    continue
                _style(b, edge if show else "none", stroke if show else 0)
                changed.append(b)
                keyed[c.get_label()].append(b)
            legend_count = 0
            for legend in [ax.get_legend(), *fig.legends]:
                if legend is None or not keyed:
                    continue
                handles = getattr(
                    legend, "legend_handles", getattr(legend, "legendHandles", [])
                )
                for text, handle in zip(legend.get_texts(), handles):
                    if not isinstance(handle, Rectangle):
                        continue
                    bars = keyed.get(text.get_text(), [])
                    if (
                        bars
                        and not handle.get_hatch()
                        and all(
                            np.allclose(b.get_facecolor(), handle.get_facecolor())
                            for b in bars
                        )
                    ):
                        _style(handle, edge if show else "none", stroke if show else 0)
                        legend_count += 1
            active = [
                b
                for _, _, b, _, _ in entries
                if b.get_edgecolor()[3] > 0 and b.get_linewidth() > 0
            ]
            result.append(
                dict(
                    axis=ai,
                    orientation=orient,
                    mode=mode,
                    reason=reason,
                    visible_bars=len(entries),
                    outlined=len(active),
                    preserved=preserved,
                    legend_keys=legend_count,
                    median_width_pt=round(width, 2),
                    min_contrast=round(
                        min(_contrast(row[4], bg) for row in entries), 2
                    ),
                    color=to_hex(changed[0].get_edgecolor())
                    if show and changed
                    else None,
                    stroke_pt=stroke if show and changed else 0,
                    ids=[
                        b.get_gid()
                        for b in (
                            changed
                            if changed
                            else [
                                b
                                for _, _, b, _, _ in entries
                                if not b.get_hatch() and b.get_edgecolor()[3] == 0
                            ]
                        )
                        if b.get_gid() and not b.get_rasterized()
                    ],
                    review="Check pale fill at final size"
                    if low and not active
                    else None,
                )
            )
    return result


def verify(svg, records):
    """Check real SVG paint for the vector bars touched by this policy."""
    import xml.etree.ElementTree as ET

    if not any(rec["ids"] for rec in records):
        return
    groups = {
        g.get("id"): g
        for g in (svg if isinstance(svg, ET.Element) else ET.parse(svg)).iter()
        if g.get("id")
    }
    for rec in records:
        seen = 0
        for gid in rec["ids"]:
            group = groups.get(gid)
            path = None if group is None else group.find(".//{*}path")
            if path is None:
                raise ValueError("Missing SVG bar " + gid)
            style = dict(
                x.strip().split(":", 1)
                for x in path.get("style", "").split(";")
                if ":" in x
            )
            actual = style.get("stroke", "none").strip().lower()
            if actual != (rec["color"] or "none").lower() or (
                rec["stroke_pt"]
                and abs(float(style.get("stroke-width", "1")) - rec["stroke_pt"])
                > 0.001
            ):
                raise ValueError(
                    "SVG bar outline differs from the approved style: " + gid
                )
            seen += 1
        rec["svg_checked"] = seen
