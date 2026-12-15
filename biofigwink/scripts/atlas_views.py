"""Biological question driven views of a single annotated embedding."""

import math
import numpy as np
from matplotlib import colors as mc
from matplotlib import pyplot as plt
from matplotlib.font_manager import FontProperties

if __package__:
    from . import encoding_audit as audit, panels
    from .feature_check import audit_features
    from .intent import need
else:
    import encoding_audit as audit, panels
    from feature_check import audit_features
    from intent import need


def grid(n, width, aspect):
    def score(cols):
        rows = math.ceil(n / cols)
        return (
            abs(math.log(width / cols / 35))
            + 0.42 * (rows * cols - n) / n
            + max(0, rows * width / cols * aspect - 132) / 80
        )

    candidates = list(range(1, min(n, max(1, int(width / 25))) + 1))
    cols = min(candidates, key=score)
    # A complete rectangle is preferable to an unpaired final facet.
    if n == 4:
        cols = 2
    if n == 2 and width < 80:
        cols = 1
    return cols, math.ceil(n / cols)


def layout(w, items, extra):
    j, d, o, _ = items[0]
    tall = np.clip(np.ptp(d["y"]) / np.ptp(d["x"]), 0.66, 1.18)
    compact = w < 142 and len(items) == 3
    if compact:
        tall = min(tall, 0.66)
    elif w < 142 and len(items) > 1:
        tall = min(tall, 0.98)
    maxlabel = max(map(len, panels.names(j, o)))
    rects = []
    y = 0
    has_side = (
        len(items) > 1 and w >= 142 and items[1][0]["goal"] in ("focus", "expression")
    )
    for k, (job, _, order, r) in enumerate(items):
        g = job["goal"]
        x = 0
        width = w
        if g == "markers":
            left = max(13, min(68, maxlabel * 1.55 + 4))
            pitch = (w - left - 4) / len(job["features"])
            need(pitch >= 3, "Split marker panel into gene modules or increase width")
            h = 34 + len(order) * np.clip(pitch * 0.77, 4.1, 6.45) + extra
        elif g == "identity":
            if has_side:
                width = w * (0.58 if items[1][0]["goal"] == "focus" else 0.465)
            h = width * tall + (6 if compact else 10) + extra
        else:
            n = len(job["features"] if g == "expression" else job["highlight"])
            if has_side:
                x = rects[0][2] + 4
                width = w - x
            cols, rows = grid(n, width, tall)
            h = (
                (width / cols * tall + 5) * rows
                + (15 if g == "expression" else 5)
                + extra
            )
            if has_side and n <= 2:
                h = min(h, rects[0][3] + 6)
            if has_side:
                h = max(h, rects[0][3])
                rects[0][3] = h
                y = 0
        rects.append([float(x), float(y), float(width), float(h)])
        y += h + 4
    need(y <= 355, "Split large sets into more than one figure")
    return float(y - 4), rects


def direction(box, method, bottom=0):
    """An orientation key in physical units. No numerical distance scale is implied."""
    from matplotlib.patches import FancyArrowPatch

    b = box.child(1.25, box.h - bottom - 15.5, 14, 14)
    key = b.axis(off=True)
    key.set(xlim=(0, 14), ylim=(0, 14))
    key.set_gid("projection-directions")
    arrows = []
    for end in ((13.5, 3.65), (3.65, 13.5)):
        mark = FancyArrowPatch(
            (3.65, 3.65),
            end,
            arrowstyle="-|>",
            mutation_scale=6,
            lw=0.72,
            color="black",
            shrinkA=0,
            shrinkB=0,
        )
        key.add_patch(mark)
        arrows.append(mark)
    labels = [
        key.text(
            x,
            y,
            f"{method} {i}",
            ha="center",
            va="center",
            rotation=r,
            fontsize=6.5,
            color="black",
        )
        for i, (x, y, r) in enumerate(((8.5, 1.48, 0), (1.48, 8.5, 90)), 1)
    ]

    def check():
        names = [t.get_text() for t in labels]
        need(
            names == [method + " 1", method + " 2"]
            and all(t.get_visible() and t in key.texts for t in labels),
            "Projection labels changed",
        )
        for n, mark in enumerate(arrows):
            path = mark.get_transform().transform_path(mark.get_path()).vertices
            delta = path[2] - path[0]
            need(
                mark in key.patches
                and mark.get_visible()
                and delta[n] > 0
                and abs(delta[1 - n]) < 0.01,
                "Projection direction changed",
            )
        return names

    return check


def projection_axis(box, xy, factory, bottom=0):
    # Reserve a small corner only if observations would fall under the arrows.
    h = box.h - bottom - 7
    ax = factory(box.child(2, 5, box.w - 4, h))
    ax.apply_aspect()
    f = box.fig.dpi / 25.4
    x, y = ax.transData.transform(xy).T / f
    boundary = box.fig.get_size_inches()[1] * 25.4 - box.y - box.h + bottom + 17
    if np.any((x < box.x + 17) & (y < boundary)):
        ax.remove()
        ax = factory(box.child(17, 5, box.w - 19, h))
    return ax, np.array([(box.x + 17) * f, boundary * f])


def attach_labels(ax, xy, codes, labels, points, corner=None):
    """Place text outside dense regions, with a short connection to a real observation."""
    ax.apply_aspect()
    pixels = ax.transData.transform(xy)
    rect = ax.bbox
    dpi = ax.figure.dpi
    inch = dpi / 72
    # Occupancy table makes label fitting independent of observation count.
    shape = (math.ceil(rect.width) + 3, math.ceil(rect.height) + 3)
    px = np.floor(pixels - rect.p0).astype(int)
    occ = np.zeros(shape, dtype=int)
    occ[tuple(px.T)] = 1
    sat = np.pad(occ.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    from matplotlib.path import Path
    from matplotlib.transforms import Bbox

    existing = []
    connectors = []
    keys = [None] * len(labels)
    font = FontProperties(size=6.6)
    renderer = ax.figure.canvas.get_renderer()
    locs = []
    for k, t in enumerate(labels):
        p = pixels[codes == k]
        hist, xe, ye = np.histogram2d(
            *p.T, bins=14, range=[[rect.x0, rect.x1], [rect.y0, rect.y1]]
        )
        a, b = np.unravel_index(hist.argmax(), hist.shape)
        center = [(xe[a] + xe[a + 1]) / 2, (ye[b] + ye[b + 1]) / 2]
        locs.append(p[np.argmin(np.sum((p - center) ** 2, axis=1))])
    for k in sorted(range(len(labels)), key=lambda z: -len(labels[z])):
        label = labels[k]
        anchor = locs[k]
        tx, ty, _ = renderer.get_text_width_height_descent(label, font, ismath=False)
        half = np.array([tx / 2, max(ty, 6.6 * inch) / 2]) + inch * (
            1.1 + np.sqrt(points) / 2
        )
        chosen = None
        for radius in np.arange(6, 90, 2.5) * inch:
            angles = np.arange(32) * np.pi / 16
            choices = anchor + radius * np.stack(
                (np.cos(angles), np.sin(angles)), axis=1
            )
            for p in choices:
                low, high = p - half, p + half
                if np.any(low < rect.p0) or np.any(high > rect.p1):
                    continue
                if corner is not None and np.all(low < corner):
                    continue
                i, j = (low - rect.p0).astype(int)
                u, v = np.ceil(high - rect.p0).astype(int)
                if sat[u, v] + sat[i, j] - sat[i, v] - sat[u, j] > 0:
                    continue
                if any(np.all(low < b) and np.all(high > a) for a, b in existing):
                    continue
                line = Path([anchor, p])
                if corner is not None and line.intersects_bbox(Bbox([[0, 0], corner])):
                    continue
                if any(
                    line.intersects_bbox(Bbox([a, b]), filled=False)
                    for a, b in existing
                ):
                    continue
                occupied = Bbox([low, high])
                if any(
                    line.intersects_path(prev, filled=False)
                    or prev.intersects_bbox(occupied, filled=False)
                    for prev in connectors
                ):
                    continue
                connectors.append(line)
                chosen = p
                existing.append((low, high))
                break
            if chosen is not None:
                break
        if chosen is None:
            return None
        keys[k] = (
            ax.transData.inverted().transform(anchor),
            ax.transData.inverted().transform(chosen),
        )
    result = []
    from matplotlib.patches import FancyArrowPatch

    for label, (a, p) in zip(labels, keys):
        txt = ax.text(*p, label, ha="center", va="center", fontsize=6.6)
        # Cut the connector at the outside of the label's bounding rectangle.
        delta = ax.transData.transform(a) - ax.transData.transform(p)
        span = np.array(txt.get_window_extent(renderer).size) / 2 + inch
        trim = float(np.linalg.norm(delta) / np.max(np.abs(delta / span)) / inch)
        ax.add_patch(
            FancyArrowPatch(
                a, p, arrowstyle="-", shrinkA=1, shrinkB=trim, lw=0.4, color="#292929"
            )
        )
        result.append(txt)
    return result


def scale(ax, im, name):
    cb = ax.figure.colorbar(im, cax=ax, orientation="horizontal")
    cb.outline.set_visible(False)
    ax.tick_params(length=1.8, pad=1.5, labelsize=6.2)
    cb.set_label(name, fontsize=6.5, labelpad=0.8)
    return cb


def dotplot(box, j, d, order, labels, ref, checks):
    genes = j["features"]
    a = np.array([d[f] for f in genes]).T
    masks = [d["group"] == g for g in order]
    mean = np.array([a[m].mean(0) for m in masks])
    frac = np.array([(a[m] > j["detected_above"]).mean(0) for m in masks])
    high = float(mean.max())
    need(high > 0, "No positive group means in selected features")
    left = max(13, min(68, max(map(len, labels)) * 1.55 + 4))
    ax = box.axis(left, 4, 4, 30)
    p = (box.w - left - 4) / len(genes)
    cap = min(12, (box.h - 34) * 2.83 / len(order) * 0.78, p * 2.83 * 0.78)
    need(cap >= 3, "Increase marker spacing")
    x, y = np.meshgrid(range(len(genes)), range(len(order)))
    im = ax.scatter(
        x,
        y,
        s=cap**2 * frac,
        c=mean.ravel(),
        vmin=0,
        vmax=high,
        cmap=mc.LinearSegmentedColormap.from_list("mean", ref["ramp"]),
        lw=0,
    )
    angle = next(
        (
            i
            for i in (48, 60, 72, 80)
            if 2.9 + max(map(len, genes)) * 1.3 * np.cos(np.deg2rad(i)) < p
        ),
        86,
    )
    ax.set_xticks(
        range(len(genes)),
        genes,
        rotation=angle,
        ha="right",
        rotation_mode="anchor",
        fontstyle="italic",
    )
    ax.set_yticks(range(len(labels)), labels)
    ax.set(xlim=(-0.55, len(genes) - 0.45), ylim=(len(labels) - 0.45, -0.55))
    ax.tick_params(length=0, pad=2.2, labelsize=6.8)
    ax.spines[:].set_visible(False)
    # Two keys placed on the same baseline below the matrix.
    unit = j["unit"]
    bx = box.w * 0.26
    box.text(bx, box.h - 12.8, "Mean expression", fontsize=6.6)
    bar = scale(box.child(bx - 13, box.h - 10.6, 26, 1.6).axis(), im, unit)
    box.text(box.w * 0.735, box.h - 12.8, "Detected", fontsize=6.6)
    leg = box.child(box.w * 0.735 - 15, box.h - 10.6, 30, 10).axis(off=True)
    leg.set(xlim=(-0.5, 2.5), ylim=(0, 1))
    dots = leg.scatter(
        range(3),
        [0.66] * 3,
        s=np.array([0.1, 0.5, 0.9]) * cap**2,
        lw=0,
        color="#34343B",
    )
    for i, v in enumerate([10, 50, 90]):
        leg.text(i, 0.16, f"{v}%", ha="center", va="center", fontsize=6.2)

    def review():
        return dict(
            intensity=audit.gradient([im], bar, ref["ramp"], [0, high], unit),
            area=audit.matrix(im, dots, cap, mean, frac, genes, labels),
        )

    checks.append(review)
    return dict(
        group_order=order,
        features=genes,
        means=mean.tolist(),
        fraction=frac.tolist(),
        denominator=[int(m.sum()) for m in masks],
        detected_above=j["detected_above"],
    )


def render(root, spec, width, items, space):
    h, boxes = layout(width, items, space)
    fig = plt.figure(figsize=(width / 25.4, h / 25.4), dpi=144)
    _, d, order, _ = items[0]
    xy = np.stack([d["x"], d["y"]], axis=1)
    span = np.ptp(xy, axis=0)
    aspect = np.clip(span[1] / span[0], 0.66, 1.18)
    lookup = {g: i for i, g in enumerate(order)}
    codes = np.array([lookup[g] for g in d["group"]])
    groups = {g: int((codes == i).sum()) for i, g in enumerate(order)}
    ids = d["id"]
    idx = np.random.default_rng(31).permutation(len(ids))

    def axes(b):
        ax = b.axis(off=True)
        ax.set(
            xlim=(xy[:, 0].min() - 0.05 * span[0], xy[:, 0].max() + 0.05 * span[0]),
            ylim=(xy[:, 1].min() - 0.05 * span[1], xy[:, 1].max() + 0.05 * span[1]),
            aspect="equal",
        )
        return ax

    design = []
    results = []
    checks = []
    for i, ((j, _, _, ref), rect) in enumerate(zip(items, boxes)):
        goal = j["goal"]
        box = panels.Box(fig, *rect)
        labels = panels.names(j, order)
        if len(items) > 1:
            box.text(0.65, 2.6, chr(97 + i), ha="left", weight="bold", fontsize=9)
        info = dict(
            goal=goal, reference=ref, box_mm=rect, colors={}, engine="Matplotlib"
        )
        size = float(np.clip(2.35 * box.w / np.sqrt(len(ids)), 0.24, 6.2))
        stats = dict(n=len(ids), groups=groups)
        if goal == "identity":
            colors = [j["palette"][g] for g in order]
            info["colors"] = dict(zip(order, colors))
            rgb = np.array([mc.to_rgba(c) for c in colors])[codes]
            bottom = 0
            ax, corner = projection_axis(box, xy, axes)
            dots = ax.scatter(*xy[idx].T, c=rgb[idx], s=size, lw=0, rasterized=True)
            keys = (
                attach_labels(ax, xy, codes, labels, size, corner)
                if not space
                else None
            )
            if not keys:
                cols = max(1, int((box.w - 5) // (max(map(len, labels)) * 1.45 + 6)))
                bottom = math.ceil(len(order) / cols) * 4.7 + 3
                need(box.h > bottom + 30, "More height needed for identity legend")
                ax.remove()
                ax, corner = projection_axis(box, xy, axes, bottom)
                dots = ax.scatter(*xy[idx].T, c=rgb[idx], s=size, lw=0, rasterized=True)
                panels.key(
                    ax, labels, colors, cols, loc=(0.5, -bottom / (box.h - bottom - 5))
                )
                keys = ax.get_legend().texts
                info["labelling"] = "legend"
            else:
                info["labelling"] = "direct"
            identity = (dots, ids[idx])
            check_axes = direction(box, j["projection"], bottom)

            def check_classes():
                out = audit.classes(dots, xy, idx, codes, colors, keys, labels)
                if dots.axes.get_legend():
                    actual = [
                        mc.to_rgba(v.get_color())
                        for v in dots.axes.get_legend().get_lines()
                    ]
                    audit.same(actual, mc.to_rgba_array(colors), "Color key changed")
                out["axes"] = check_axes()
                return out

            checks.append(check_classes)
        elif goal == "focus":
            selected = j["highlight"]
            cols, rows = grid(len(selected), box.w, aspect)
            w = box.w / cols
            height = (box.h - 4) / rows
            artists = []
            for k, g in enumerate(selected):
                xshift = (
                    (cols - len(selected) % cols) * w / 2
                    if len(selected) % cols and k // cols == rows - 1
                    else 0
                )
                tile = box.child(
                    xshift + k % cols * w, 4 + k // cols * height, w, height
                )
                name = labels[order.index(g)]
                title = tile.text(w / 2, 2, name, fontsize=7)
                ax = axes(tile.child(0.8, 5, w - 1.6, height - 6))
                mask = d["group"] == g
                bg = ax.scatter(
                    *xy[~mask].T, c="#D9DADE", s=size * 0.63, lw=0, rasterized=True
                )
                fg = ax.scatter(
                    *xy[mask].T,
                    c=j["palette"][g],
                    s=min(10, max(1, size * 2.6, 14 / math.sqrt(int(mask.sum())))),
                    lw=0,
                    rasterized=True,
                )
                artists.append((bg, fg, g, title, name))
            stats["highlight"] = selected

            def highlights():
                for bg, fg, g, title, name in artists:
                    mask = d["group"] == g
                    audit.same(bg.get_offsets(), xy[~mask], "Background membership")
                    audit.same(fg.get_offsets(), xy[mask], "Highlight membership")
                    audit.same(
                        fg.get_facecolors(),
                        [mc.to_rgba(spec_palette[g])],
                        "Highlight color",
                    )
                    need(title.get_text() == name, "Wrong foreground class")
                return dict(kind="foreground", selected=selected, context="#D9DADE")

            spec_palette = j["palette"]
            checks.append(highlights)
        elif goal == "expression":
            genes = j["features"]
            limits = j["limits"]
            ramp = ref["ramp"]
            cols, rows = grid(len(genes), box.w, aspect)
            w = box.w / cols
            height = (box.h - 15) / rows
            feat = {}
            titles = []
            for k, g in enumerate(genes):
                tile = box.child(k % cols * w, 3 + k // cols * height, w, height)
                titles.append(tile.text(w / 2, 2, g, fontstyle="italic", fontsize=7.5))
                ax = axes(tile.child(0.6, 5, w - 1.2, height - 5.6))
                ix = np.lexsort((ids, d[g]))
                im = ax.scatter(
                    *xy[ix].T,
                    c=d[g][ix],
                    s=max(0.18, size / cols * 0.89),
                    lw=0,
                    cmap=mc.LinearSegmentedColormap.from_list("signal", ramp),
                    vmin=limits[0],
                    vmax=limits[1],
                    rasterized=True,
                )
                feat[g] = (im, ids[ix], d[g])
            unit = j["unit"]
            key = scale(
                box.child(box.w * 0.5 - 18, box.h - 10, 36, 1.65).axis(), im, unit
            )
            stats.update(features=genes, scale=limits)
            stats["audit"] = audit_features(
                ids, xy, identity, feat, unit=unit, limits=limits
            )

            def continuous():
                need([t.get_text() for t in titles] == genes, "Wrong feature title")
                return audit.gradient(
                    [v[0] for v in feat.values()], key, ramp, limits, unit
                )

            checks.append(continuous)
        else:
            stats = dotplot(box, j, d, order, labels, ref, checks)
        design.append(info)
        results.append(stats)
    fig.canvas.draw()
    for record, check in zip(design, checks):
        record["observed"] = check()
    return fig, h, results, design
