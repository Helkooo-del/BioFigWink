"""Category ticks in display coordinates and the exported SVG."""

from copy import copy
from math import sqrt
import re

from matplotlib.text import Text

COUNT_ANGLE = 45


def set_count_ticks(ax):
    ax.tick_params(axis="x", labelrotation=COUNT_ANGLE, pad=4)
    for i, label in enumerate(ax.get_xticklabels()):
        label.set(
            rotation_mode="anchor", ha="right", va="center", gid=f"bfw-count-tick-{i}"
        )


def separated(a, b, other, rect, renderer):
    """Test the two axes of parallel 45 degree text rectangles.

    Rotation preserves the centre shared by an oriented rectangle and its
    enclosing box. Read unrotated extents from copies, leaving the plot intact.
    """
    if any(
        type(t) is not Text
        or t.get_rotation() != COUNT_ANGLE
        or t.get_bbox_patch() is not None
        for t in (a, other)
    ):
        return False

    def size(t):
        probe = copy(t)
        probe.stale_callback = None
        probe.set_rotation(0)
        return probe.get_window_extent(renderer)

    p, q = size(a), size(other)
    dx = (b.x0 + b.x1 - rect.x0 - rect.x1) / 2
    dy = (b.y0 + b.y1 - rect.y0 - rect.y1) / 2
    return abs(dx + dy) > (p.width + q.width) / sqrt(2) or abs(dy - dx) > (
        p.height + q.height
    ) / sqrt(2)


def check_count_ticks(svg, metrics):
    if (metrics.get("family"), metrics.get("view")) != (
        "composition",
        "counts",
    ) or "counts" not in metrics:
        return
    groups = [n for n in svg.iter() if n.get("id", "").startswith("bfw-count-tick-")]
    if len(groups) != len(metrics["counts"]):
        raise ValueError("Missing or duplicate category ticks")
    for i, (group, name) in enumerate(zip(groups, metrics["counts"])):
        labels = group.findall(".//{*}text")
        if (
            group.get("id") != f"bfw-count-tick-{i}"
            or len(labels) != 1
            or "".join(labels[0].itertext()) != name
        ):
            raise ValueError(f"Category tick mismatch at {i}: {name}")
        angles = re.findall(r"rotate\(\s*([-+.\d]+)", labels[0].get("transform", ""))
        if len(angles) != 1 or float(angles[0]) != -COUNT_ANGLE:
            raise ValueError(f"Expected a {COUNT_ANGLE} degree category tick: {name}")
