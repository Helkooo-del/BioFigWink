"""Physical measurements and artist-level typography checks for a rendered figure."""
import math
import re
from matplotlib.colors import to_rgba


def artwork_checks(texts):
    nonblack, notes = [], []
    for artist in texts:
        s = artist.get_text().strip()
        color = to_rgba(artist.get_color(), artist.get_alpha())
        if color != (0.,0.,0.,1.):
            nonblack.append(s)
        if re.fullmatch(r"(simulated|synthetic|demo|mock) (data|dataset|example)[.!]?",s,re.I):
            notes.append(s)
    return {"nonblack_labels":nonblack, "move_to_caption":notes}


def dimensions(fig):
    """Return actual panel dimensions after layout, never a universal aspect target."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    scale = 25.4/fig.dpi
    result=[]
    for index, ax in enumerate(fig.axes):
        if not ax.get_visible():
            continue
        box = ax.get_window_extent(renderer)
        tight = ax.get_tightbbox(renderer)
        if tight is None or min(box.width,box.height)<=0:
            continue
        pad = [box.x0-tight.x0,tight.x1-box.x1,tight.y1-box.y1,box.y0-tight.y0]
        result.append(dict(index=index, width_mm=round(box.width*scale,2),
            height_mm=round(box.height*scale,2),aspect=round(box.width/box.height,3),
            label_margins_LRTB_mm=[round(max(0,p)*scale,2) for p in pad]))
    return result


def sizes(width_mm, reference_aspects, margins_mm, max_height_mm=None):
    """Derive canvases from inner panel aspect ratios measured in comparable figures."""
    if len(margins_mm)!=4 or any(not math.isfinite(m) or m<0 for m in margins_mm):
        raise ValueError("Need nonnegative left, right, top and bottom margins in mm")
    l,r,t,b=margins_mm
    inner=width_mm-l-r
    if not math.isfinite(inner) or inner<=0:
        raise ValueError("Margins exhaust the available width")
    out=[]
    for aspect in reference_aspects:
        if not math.isfinite(aspect) or aspect<=0:
            raise ValueError("Expected positive reference width / height")
        h=inner/aspect+t+b
        out.append(dict(width_mm=width_mm,height_mm=round(h,2),inner_aspect=aspect,
                        fits_height=max_height_mm is None or h<=max_height_mm))
    return out


def paired_collisions(values, limits, height_mm, marker_pt):
    """Flag overlapping vertical point centers in aligned categorical columns."""
    lo,hi=limits
    if not hi>lo or min(marker_pt,height_mm)<=0:
        raise ValueError("Invalid axis or dimensions")
    rows=list(values)
    if not rows or any(len(row)!=2 for row in rows):
        raise ValueError("Expected pairs")
    result=[]
    for j in (0,1):
        v=sorted((float(row[j]),i) for i,row in enumerate(rows))
        for (a,i),(b,k) in zip(v,v[1:]):
            gap=(b-a)/(hi-lo)*height_mm*72/25.4
            if gap<marker_pt:
                result.append(dict(column=j, rows=[i,k],center_gap_pt=round(gap,3)))
    return result
