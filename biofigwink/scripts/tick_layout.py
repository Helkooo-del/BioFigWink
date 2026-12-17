"""Measure category labels at print size and verify live text in SVG."""

from copy import copy
from itertools import combinations
from math import cos, radians, sin
import re

from matplotlib.text import Text

ANGLES = (0, 30, 45, 60)
PREFIX = "bfw-category-"


def categories(ax, names):
    """Defer orientation until limits, fonts and final panel size are known."""
    ax.set_xticks(range(len(names)), names)
    ax._bfw_categories = [str(n) for n in names]


def _box(t, bounds, renderer):
    # The bounding rectangle and its rotated original share a centre.
    probe = copy(t)
    probe.stale_callback = None
    probe.set_rotation(0)
    size = probe.get_window_extent(renderer)
    theta = radians(t.get_rotation())
    u, v = cos(theta), sin(theta)
    return (
        (bounds.x0 + bounds.x1) / 2,
        (bounds.y0 + bounds.y1) / 2,
        size.width / 2,
        size.height / 2,
        ((u, v), (-v, u)),
    )


def _clearance(a, b):
    """Largest separating gap along the four local rectangle axes, in pixels."""

    def radius(box, x, y):
        (u, v), (w, z) = box[4]
        return box[2] * abs(x * u + y * v) + box[3] * abs(x * w + y * z)

    dx, dy = a[0] - b[0], a[1] - b[1]
    return max(
        abs(x * dx + y * dy) - radius(a, x, y) - radius(b, x, y) for x, y in a[4] + b[4]
    )


def separated(a, b, other, rect, renderer):
    if not (a.get_rotation() or other.get_rotation()):
        return False
    if any(type(t) is not Text or t.get_bbox_patch() is not None for t in (a, other)):
        return False
    return _clearance(_box(a, b, renderer), _box(other, rect, renderer)) > 0


def _orient(ax, index, angle):
    ax.tick_params(axis="x", labelrotation=angle, pad=4 if angle else 3.5)
    for i, t in enumerate(ax.get_xticklabels()):
        t.set(
            rotation_mode="anchor",
            ha="right" if angle else "center",
            va="center" if angle else "top",
            gid=f"{PREFIX}{index}-{i}",
        )


def _inspect(ax, index, angle, renderer):
    fig = ax.figure
    labels = ax.get_xticklabels()
    if not labels or [t.get_text() for t in labels] != ax._bfw_categories:
        raise ValueError("Missing or reordered category labels")
    if any(t.get_rotation() != angle for t in labels):
        raise ValueError("Category angle changed during layout")
    bounds = [t.get_window_extent(renderer) for t in labels]
    boxes = [_box(t, b, renderer) for t, b in zip(labels, bounds)]
    pt = renderer.points_to_pixels(1)
    # Keep a third of an em clear, including a small margin for font metrics
    # changing between the raster and vector backends.
    minimum = max(1.5, max(t.get_fontsize() for t in labels) / 3)
    gap = min((_clearance(a, b) / pt for a, b in combinations(boxes, 2)), default=None)
    if gap is not None and gap < minimum:
        return None
    if any(
        min(b.x0, b.y0, fig.bbox.width - b.x1, fig.bbox.height - b.y1) < 0
        for b in bounds
    ):
        return None
    if ax.bbox.height < 0.52 * fig.bbox.height and len(fig.axes) == 1:
        return None
    for tick in ax.yaxis._update_ticks():
        t = tick.label1
        if t.get_visible() and t.get_text():
            rect = t.get_window_extent(renderer)
            if any(
                b.overlaps(rect) and not separated(label, b, t, rect, renderer)
                for label, b in zip(labels, bounds)
            ):
                return None
    return dict(
        axis=index,
        labels=ax._bfw_categories,
        angle=angle,
        gap_pt=None if gap is None else round(float(gap), 2),
        minimum_pt=round(float(minimum), 2),
    )


def fit(fig):
    axes = [(i, ax) for i, ax in enumerate(fig.axes) if hasattr(ax, "_bfw_categories")]
    if not axes:
        return []
    # A shared orientation keeps adjacent panels comparable. Never shrink text
    # or change the supplied width to force a candidate to fit.
    height = fig.get_figheight()
    for factor in (1, 1.13, 1.26) if fig.get_layout_engine() else (1,):
        if factor != 1:
            fig.set_figheight(height * factor)
        for angle in ANGLES:
            for i, ax in axes:
                _orient(ax, i, angle)
            fig.canvas.draw()
            renderer = fig.canvas.get_renderer()
            rows = [_inspect(ax, i, angle, renderer) for i, ax in axes]
            if all(rows):
                return rows
    fig.set_figheight(height)
    raise ValueError(
        "Crowded category labels at print size. Widen the panel or split categories and render again."
    )


def verify(fig, rows):
    if not rows:
        return
    renderer = fig.canvas.get_renderer()
    for row in rows:
        i = row["axis"]
        final = _inspect(fig.axes[i], i, row["angle"], renderer)
        if not final:
            raise ValueError("Category labels lost clearance in final layout")
        row.update(final)


def check_category_ticks(svg, metrics):
    rows = metrics.get("print", {}).get("category_ticks", [])
    groups = [n for n in svg.iter() if n.get("id", "").startswith(PREFIX)]
    if (metrics.get("family"), metrics.get("view")) == (
        "composition",
        "counts",
    ) and "counts" in metrics:
        if len(rows) != 1 or rows[0]["labels"] != list(metrics["counts"]):
            raise ValueError("Count labels differ from the source order")
    expected = [
        (f"{PREFIX}{row['axis']}-{i}", name, row["angle"])
        for row in rows
        for i, name in enumerate(row["labels"])
    ]
    if len(groups) != len(expected):
        raise ValueError("Missing or duplicate category ticks")
    for group, (key, name, angle) in zip(groups, expected):
        labels = group.findall(".//{*}text")
        if (
            group.get("id") != key
            or not labels
            or "".join("".join(t.itertext()) for t in labels) != name.replace("\n", "")
        ):
            raise ValueError(f"Category tick mismatch at {key}: {name}")
        for t in labels:
            angles = re.findall(r"rotate\(\s*([-+.\d]+)", t.get("transform", ""))
            if angle not in ANGLES or [float(x) for x in (angles or ["0"])] != [-angle]:
                raise ValueError(f"Expected a {angle} degree category tick: {name}")
