"""Small deterministic layout helpers. Opt in only for labels with known anchors."""
import numpy as np
from matplotlib.transforms import Bbox


def panel_grid(fig, row_mm, col_mm, margin=(13, 5, 5, 11), gap=(10, 11)):
    """Use relative content needs and fixed outer margins/gutters in mm.

    Returns a GridSpec. Margin order: left, right, top, bottom. Gap: x, y.
    """
    w,h = fig.get_size_inches()*25.4
    left,right,top,bottom = margin
    dx,dy = gap
    rows,cols = len(row_mm),len(col_mm)
    if (not rows or not cols or not np.isfinite([*row_mm,*col_mm,*margin,*gap]).all()
            or min(*row_mm,*col_mm)<=0 or min(*margin,*gap)<0):
        raise ValueError("Invalid panel sizes or margins")
    aw,ah = w-left-right-dx*(cols-1), h-top-bottom-dy*(rows-1)
    if aw <= 0 or ah <= 0:
        raise ValueError("Gutters and margins exceed canvas. Reflow panels.")
    if fig.get_constrained_layout() or fig.get_tight_layout():
        raise ValueError("Use constrained_layout=False without tight layout for a fixed grid")
    return fig.add_gridspec(rows,cols,left=left/w,right=1-right/w,top=1-top/h,
        bottom=bottom/h,wspace=dx*cols/aw,hspace=dy*rows/ah,
        width_ratios=col_mm,height_ratios=row_mm)


def place_labels(ax, anchors, avoid_xy=(), pad_pt=2):
    """Try eight offsets. Returns added annotations and unresolved labels.

    Data coordinates only. Caller must redraw if transforms or size change.
    No data mutation. For sparse point plots with unique, unambiguous targets.
    """
    fig = ax.figure
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    anchors = list(anchors)
    obstacles = [v.get_window_extent(renderer) for v in ax.texts if v.get_visible()]
    if ax.get_legend() is not None:
        obstacles.append(ax.get_legend().get_window_extent(renderer))
    pad = pad_pt * fig.dpi/72
    coords = list(avoid_xy) + [(x,y) for x,y,_ in anchors]
    if coords:
        for x,y in ax.transData.transform(coords):
            if not np.isfinite([x,y]).all():
                raise ValueError("Invalid anchor position")
            obstacles.append(Bbox.from_extents(x-pad,y-pad,x+pad,y+pad))
    placed, retry = [], []
    offsets = [(6,6),(-6,6),(6,-6),(-6,-6),(0,7),(0,-7),(8,0),(-8,0)]
    for x,y,name in anchors:
        for dx,dy in offsets:
            ann = ax.annotate(name,(x,y),xytext=(dx,dy),textcoords="offset points",
                annotation_clip=False,ha="left" if dx>0 else "right" if dx<0 else "center",
                va="bottom" if dy>0 else "top" if dy<0 else "center")
            b = ann.get_window_extent(renderer).padded(pad)
            if (ax.bbox.contains(b.x0,b.y0) and ax.bbox.contains(b.x1,b.y1)
                    and not any(b.overlaps(bb) for bb in obstacles)):
                obstacles.append(b)
                placed.append(ann)
                break
            ann.remove()
        else:
            retry.append(name)
    return placed,retry
