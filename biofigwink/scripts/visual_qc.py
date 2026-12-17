"""Heuristic review of rendered Matplotlib artists. Never certifies a figure."""
import itertools
import json
from pathlib import Path
import numpy as np

if __package__:
    from . import tick_layout
else:
    import tick_layout
from PIL import Image
from matplotlib.colors import to_rgba
from matplotlib.collections import PathCollection
from matplotlib.text import Text
from matplotlib.transforms import Bbox


def luminance(rgb):
    v = np.array(rgb, dtype=float)[..., :3]
    return np.where(v <= .04045, v/12.92, ((v+.055)/1.055)**2.4) @ [.2126, .7152, .0722]


def contrast(a, b):
    u, v = sorted([luminance(a), luminance(b)])
    return float((v+.05)/(u+.05))


def simulations(rgb):
    from colorspacious import cspace_convert
    for kind in ("protanomaly", "deuteranomaly"):
        mode = dict(name="sRGB1+CVD", cvd_type=kind, severity=100)
        yield kind, np.clip(cspace_convert(rgb, mode, "sRGB1"), 0, 1)


def proofs(png, prefix, max_px=1600):
    """Downscaled soft proofs. Input assumed sRGB."""
    prefix = Path(prefix)
    prefix.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(png) as img:
        img.thumbnail((max_px, max_px))
        image = img.convert("RGB")
    a = np.asarray(image, dtype=float)/255.
    gray = luminance(a)
    gray = np.where(gray <= .0031308, 12.92*gray, 1.055*gray**(1/2.4)-.055)
    paths = {}
    def save(name, pixels):
        dst = str(prefix) + "." + name + ".png"
        Image.fromarray(np.rint(pixels*255).astype("uint8")).save(dst)
        paths[name] = dst
    save("gray", gray)
    for name, rgb in simulations(a):
        save(name, rgb)
    return paths


def palette_check(palette):
    from colorspacious import cspace_convert
    keys = list(palette)
    a = np.array([to_rgba(palette[k]) for k in keys])
    rgb = a[:, :3]*a[:, 3:] + (1-a[:, 3:])
    alerts = []
    for mode, values in itertools.chain([("original", rgb)], simulations(rgb)):
        lab = cspace_convert(values, "sRGB1", "CIELab")
        for i, j in itertools.combinations(range(len(keys)), 2):
            d = np.linalg.norm(lab[i]-lab[j])
            if d < 12 or (mode == "original" and abs(lab[i,0]-lab[j,0]) < 8):
                alerts.append(dict(mode=mode, pair=[keys[i], keys[j]],
                                   deltaE76=round(float(d), 2),
                                   lightness_gap=round(float(abs(lab[i,0]-lab[j,0])), 2)))
    return alerts


def _texts(fig, renderer):
    hidden = set()
    for ax in fig.axes:
        if not ax.get_visible():
            hidden.update(ax.findobj(Text))
        for axis in (ax.xaxis, ax.yaxis):
            if not ax.axison or not axis.get_visible():
                hidden.update(axis.findobj(Text))
                continue
            lo, hi = sorted(axis.get_view_interval())
            for tick in axis.get_major_ticks() + axis.get_minor_ticks():
                if not lo <= tick.get_loc() <= hi:
                    hidden.update((tick.label1, tick.label2))
    for artist in fig.findobj(Text):
        if (artist in hidden or not artist.get_visible() or not artist.get_text().strip()
                or artist.get_alpha() == 0):
            continue
        bb = artist.get_window_extent(renderer)
        if bb.width > 0 and bb.height > 0:
            yield artist, bb


def inspect_figure(fig, min_pt=5, min_dpi=300, aligned=(), palette=None):
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    texts = list(_texts(fig, renderer))
    items, rasters, areas = [], [], []
    def flag(code, **detail):
        items.append(dict(code=code, **detail))
    for artist, bb in texts:
        label = artist.get_text()
        if artist.get_fontsize() < min_pt:
            flag("small_text", text=label, pt=artist.get_fontsize())
        if not fig.bbox.padded(1).contains(bb.x0, bb.y0) or not fig.bbox.padded(1).contains(bb.x1, bb.y1):
            flag("outside", text=label)
        bg = artist.axes.get_facecolor() if artist.axes else fig.get_facecolor()
        fg = to_rgba(artist.get_color(), artist.get_alpha())
        ratio = contrast(np.array(fg[:3])*fg[3]+np.array(bg[:3])*(1-fg[3]), bg)
        if ratio < 3:
            flag("check_background", text=label, contrast=round(ratio, 2))
    by_left = sorted(texts, key=lambda item: item[1].x0)
    for i, (a, b) in enumerate(by_left):
        for j in range(i+1, len(by_left)):
            other, rect = by_left[j]
            if rect.x0 >= b.x1:
                break
            overlap = Bbox.intersection(b, rect)
            if overlap and min(overlap.width, overlap.height) > fig.dpi/144:
                if tick_layout.separated(a, b, other, rect, renderer):
                    continue
                flag("text_collision", labels=[a.get_text(), other.get_text()])
    for index, ax in enumerate(fig.axes):
        if not ax.get_visible():
            continue
        areas.append([round(float(v), 4) for v in ax.get_position().bounds])
        leg = ax.get_legend()
        boxes = [(a.get_text(), b) for a,b in texts if b.overlaps(ax.bbox)]
        if leg and leg.get_visible():
            boxes.append(("<legend>", leg.get_window_extent(renderer)))
        def test_points(points, name):
            if not len(points):
                return
            x, y = np.asarray(points).T
            inside = (x >= ax.bbox.x0) & (x <= ax.bbox.x1) & (y >= ax.bbox.y0) & (y <= ax.bbox.y1)
            for label, b in boxes:
                n = int(np.count_nonzero(inside & (x >= b.x0) & (y >= b.y0) &
                                         (x <= b.x1) & (y <= b.y1)))
                if n:
                    flag("data_overlap", axes=index, artist=name, label=label, count=n)
        for coll in ax.collections:
            if isinstance(coll, PathCollection) and coll.get_visible():
                pts = np.ma.asarray(coll.get_offsets(), dtype=float).filled(np.nan)
                rendered = coll.get_offset_transform().transform(pts)
                test_points(rendered, "scatter")
                if (coll.get_clip_on() and len(pts) and len(coll.get_sizes())
                        and len(coll.get_paths()) == 1):
                    bounds = coll.get_paths()[0].get_extents()
                    radius = np.sqrt(np.resize(coll.get_sizes(), len(pts))) * fig.dpi / 72
                    stroke = np.resize(coll.get_linewidths(), len(pts)) * fig.dpi / 144
                    x,y = rendered.T
                    cut = ((x+bounds.x0*radius-stroke < ax.bbox.x0-.5) |
                           (x+bounds.x1*radius+stroke > ax.bbox.x1+.5) |
                           (y+bounds.y0*radius-stroke < ax.bbox.y0-.5) |
                           (y+bounds.y1*radius+stroke > ax.bbox.y1+.5))
                    if np.any(cut):
                        flag("clipped_marker", axes=index, count=int(cut.sum()))
        for line in ax.lines:
            if line.get_visible():
                path = line.get_transform().transform_path(line.get_path())
                for label, b in boxes:
                    if path.intersects_bbox(b, filled=False):
                        flag("data_overlap", axes=index, artist="line", label=label)
        for image in ax.images:
            if not image.get_visible():
                continue
            bb = image.get_window_extent(renderer)
            h,w = image.get_array().shape[:2]
            if min(bb.width, bb.height) <= 0:
                flag("unknown_raster_size", axes=index)
                continue
            dpi = min(w*fig.dpi/bb.width, h*fig.dpi/bb.height)
            rasters.append(dict(axes=index, native_pixels=[int(w),int(h)], dpi=round(float(dpi),1)))
            if dpi < min_dpi:
                flag("check_raster", **rasters[-1])
    for edge, ids in aligned:
        vals = [getattr(fig.axes[i].bbox, edge) for i in ids]
        gap = (max(vals)-min(vals))*72/fig.dpi
        if gap > 1:
            flag("alignment", edge=edge, axes=list(ids), gap_pt=round(float(gap),2))
    colors = "not_supplied"
    if palette:
        try:
            colors = palette_check(palette)
            if colors:
                flag("palette_similarity", pairs=colors)
        except ImportError:
            colors = "colorspacious_missing"
            flag("color_review_unavailable")
    return dict(status="inspect_flags" if items else "no_heuristic_flags",
                flags=items, raster_estimates=rasters, palettes=colors,
                axes_bounds=areas, text_box_area_fraction=round(float(
                sum(b.width*b.height for _,b in texts)/(fig.bbox.width*fig.bbox.height)),4),
                review="Requires final-size human or agent review; estimates only.")


def write_report(fig, path, **options):
    result = inspect_figure(fig, **options)
    Path(path).write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    return result
