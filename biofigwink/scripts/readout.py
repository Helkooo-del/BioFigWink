"""Check the live Matplotlib figure, including legend handles, before export."""
import re
import numpy as np
from matplotlib.collections import PathCollection
from matplotlib.colors import to_rgba
from matplotlib.lines import Line2D
from matplotlib.text import Text


# Match reported values, not units, condition names or biological identifiers.
_RESULT = re.compile(
    r"(?:\b(?:mean|median|average)(?:\s+(?:daily|weight|body|growth|fold|gain|rate|"
    r"change|speed|slope|value|expression|response|difference|increase|decrease|level|score)){0,4}"
    r"|\b(?:gain|slope|growth rate|fold change)|(?:平均|均值|中位数|增速|斜率)"
    r"(?:每日|每天|日|体重|增重|增长|变化|速度|速率|值|量|率){0,4})"
    r"\s*(?:[=:：≈]|为|是|was|is)?\s*[+−-]?(?:\d+(?:\.\d+)?|\.\d+)(?![\w-])",
    re.I,
)


def result_text(value):
    return bool(_RESULT.search(" ".join(value.split())))


def white(color):
    r, g, b, a = to_rgba(color)
    return a > 0 and min(r, g, b) >= 0.98


def check(fig, *, groups=(), required=(), allow_table=False, strict=True, independent_axes=()):
    """Supply exact legend names and visible strings independently from the source.
    Pass independent_axes for categorical panels where groups cannot be joined.
    This inspects artists, not flattened images, statistics or arbitrary custom paths.
    """
    import warnings
    from matplotlib.text import Annotation
    with warnings.catch_warnings():
        warnings.filterwarnings("error", message="Glyph .* missing from font.*")
        try:
            fig.canvas.draw()
        except UserWarning as exc:
            raise ValueError(f"Resolve missing glyph before export: {exc}") from exc
    errors = set()
    renderer = fig.canvas.get_renderer()
    for axis in fig.axes:
        if not axis.get_visible():
            continue
        for arrow in axis.texts:
            if not isinstance(arrow, Annotation) or not arrow.get_visible() or arrow.arrow_patch is None:
                continue
            path = arrow.arrow_patch.get_path().transformed(arrow.arrow_patch.get_transform())
            for label in axis.texts:
                if label is arrow or not label.get_visible() or not label.get_text() or isinstance(label, Annotation):
                    continue
                if path.intersects_bbox(label.get_window_extent(renderer), filled=False):
                    errors.add("arrow intersects annotation: " + label.get_text())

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
    if not allow_table:
        annotations = list(fig.texts)
        for ax in fig.axes:
            if ax.get_visible():
                annotations.extend([ax.title, ax._left_title, ax._right_title, *ax.texts])
        if any(t.get_visible() and result_text(t.get_text()) for t in annotations):
            errors.add("numeric result annotation: encode visually or move to caption")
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
                if (ax in independent_axes and line.get_visible() and len(line.get_xdata()) > 1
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
