"""Check the live Matplotlib figure, including legend handles, before export."""
import re
import numpy as np
from matplotlib.collections import PathCollection
from matplotlib.colors import to_rgba
from matplotlib.lines import Line2D
from matplotlib.text import Text


def white(color):
    r, g, b, a = to_rgba(color)
    return a > 0 and min(r, g, b) >= 0.98


def check(fig, *, groups=(), required=(), allow_table=False, strict=True):
    """Supply exact legend names and visible strings independently from the source.
    This inspects artists, not flattened images, statistics or arbitrary custom paths.
    """
    fig.canvas.draw()
    errors = set()
    for obj in fig.findobj():
        if not obj.get_visible():
            continue
        if isinstance(obj, PathCollection):
            if max(obj.get_linewidths(), default=0) > 0 and any(
                white(c) for c in obj.get_edgecolors()
            ):
                errors.add("white scatter edge")
        elif isinstance(obj, Line2D):
            if obj.get_marker() in (None, "", "None", " "):
                continue
            if obj.get_markeredgewidth() > 0 and white(obj.get_markeredgecolor()):
                errors.add("white marker edge")
        else:
            continue
        for effect in obj.get_path_effects() or ():
            if white(getattr(effect, "_gc", {}).get("foreground", "none")):
                errors.add("white halo")
    if strict:
        legends = list(fig.legends) + [a.get_legend() for a in fig.axes]
        keys = {t.get_text() for k in legends if k and k.get_visible()
                for t in k.get_texts() if t.get_visible()}
        labels = {t.get_text() for t in fig.findobj(Text)
                  if t.get_visible() and t.get_text().strip()}
        for group in groups:
            if group not in keys:
                errors.add("missing legend: " + group)
        for label in required:
            if label not in labels:
                errors.add("missing reading key: " + label)
        for ax in fig.axes:
            for line in ax.lines:
                if (line.get_visible() and len(line.get_xdata()) > 1
                    and line.get_linestyle() != "None" and line.get_linewidth() > 0
                    and line.get_marker() in ("o","s","^","v","D","d","p","h","*",".")):
                    errors.add("connected markers")
            if any(type(c).__name__ == "StemContainer" for c in ax.containers):
                errors.add("stem plot")
            if any(t.get_text() in groups for t in ax.texts if t.get_visible()):
                errors.add("curve labels duplicate group key")
        numbers = [t for t in [*fig.texts, *(t for a in fig.axes for t in a.texts)]
                   if t.get_visible() and re.fullmatch(r"[-+−]?\d+(?:[.,]\d+)?%?", t.get_text().strip())]
        if not allow_table and (len(numbers) >= 6 or any(
            table.get_visible() for a in fig.axes for table in a.tables
        )):
            errors.add("inspect numeric block or table; move lookup values to supplement")
    if errors:
        raise ValueError(", ".join(sorted(errors)))
    return True
