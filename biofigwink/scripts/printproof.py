"""Measure labels at print scale and fingerprint exported plotting primitives."""

import numpy as np

if __package__:
    from . import tick_layout
else:
    import tick_layout
from matplotlib.collections import PathCollection, LineCollection
from matplotlib.text import Text
from hashlib import sha256
from itertools import combinations


def swarm(ax, artist, center):
    xy = artist.get_offsets().copy()
    scale = artist.get_sizes()[0] ** 0.5 * ax.figure.dpi / 72
    xp, yp = ax.transData.transform(xy).T
    unit = abs(ax.transData.transform((1, 0))[0] - ax.transData.transform((0, 0))[0])
    if not unit:
        return 0
    # Reserve the central stem, both caps and the summary in physical coordinates.
    ymid = []
    for mark in ax.collections:
        if not isinstance(mark, LineCollection):
            continue
        for segment in mark.get_segments():
            if (
                len(segment) == 2
                and abs(segment[:, 0].mean() - center) < 1e-5
                and segment[0, 1] == segment[1, 1]
            ):
                ymid.append(
                    (
                        ax.transData.transform(segment[0])[1],
                        np.ptp(segment[:, 0]) * unit / 2,
                    )
                )
    overlaps = 0
    for size in np.linspace(scale, min(scale, 2.45 * ax.figure.dpi / 72), 6):
        placed = []
        overlaps = 0
        radius = size * 1.075
        for rank, i in enumerate(np.argsort(yp, kind="stable")):
            y = yp[i]
            sign = 1 if rank % 2 else -1
            margin = max(
                [0.67 * radius]
                + [w + 0.7 * radius for h, w in ymid if abs(h - y) < 0.7 * radius]
            )
            near = [(px, py) for px, py in placed if y - py < radius]
            options = {margin, -margin}
            for px, py in near:
                dx = np.sqrt(max(0, radius**2 - (y - py) ** 2))
                options.update([px + dx, px - dx])
            good = [
                x
                for x in options
                if margin - 1e-6 <= abs(x) <= unit * 0.46 - size * 0.5
                and all(
                    (x - px) ** 2 + (y - py) ** 2 >= radius**2 - 1e-5 for px, py in near
                )
            ]
            if not good:
                overlaps += 1
                x = sign * min(margin, unit * 0.42)
            else:
                x = min(good, key=lambda x: (round(abs(x), 4), -sign * x))
            xy[i, 0] = center + x / unit
            placed.append((x, y))
        if not overlaps:
            break
    artist.set_sizes([(size * 72 / ax.figure.dpi) ** 2])
    artist.set_offsets(xy)
    return overlaps


def measure(fig, *, redraw=True):
    if redraw:
        fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    hidden = set()
    # Locators include guard ticks outside the plotted range. Only score drawn labels.
    for ax in fig.axes:
        for axis in (ax.xaxis, ax.yaxis):
            live = (
                set(axis._update_ticks())
                if ax.get_visible() and ax.axison and axis.get_visible()
                else set()
            )
            for tick in axis.get_major_ticks() + axis.get_minor_ticks():
                if tick not in live or not tick.get_visible():
                    hidden.update([tick.label1, tick.label2])
            if not ax.axison or not axis.get_visible():
                hidden.update([axis.label, axis.offsetText])
    labels = []
    outside = []
    for text in fig.findobj(Text):
        if (
            text in hidden
            or not text.get_visible()
            or not text.get_text().strip()
            or (text.axes and not text.axes.get_visible())
        ):
            continue
        box = text.get_window_extent(renderer)
        if box.width < 1 or box.height < 1:
            continue
        if min(box.x0, box.y0, fig.bbox.width - box.x1, fig.bbox.height - box.y1) < -1:
            outside.append(text.get_text())
        labels.append((text, box))
    hits = []
    for (a, b), (c, d) in combinations(labels, 2):
        w = min(b.x1, d.x1) - max(b.x0, d.x0)
        h = min(b.y1, d.y1) - max(b.y0, d.y0)
        if (
            w > 1
            and h > 1
            and w * h > 0.12 * min(b.width * b.height, d.width * d.height)
            and not tick_layout.separated(a, b, c, d, renderer)
        ):
            hits.append([a.get_text(), c.get_text()])
    return dict(
        collision_candidates=hits,
        overflow=outside,
        labels=len(labels),
        height_mm=round(fig.get_figheight() * 25.4, 2),
    )


def proof(fig, j):
    categories = tick_layout.fit(fig)
    trials = [measure(fig, redraw=not categories)]

    def count(t):
        return len(t["collision_candidates"]) + 2 * len(t["overflow"])

    h = fig.get_figheight()
    initial = [(ax, ax.get_position().frozen()) for ax in fig.axes]
    labels = [
        t
        for ax in fig.axes
        for t in ax.get_xticklabels()
        if len(t.get_text()) > 2
        and t.get_rotation() == 0
        and not hasattr(ax, "_bfw_categories")
    ]
    if (
        count(trials[0])
        and fig.get_layout_engine()
        and not set(j["files"]) & {"image", "pdb", "other"}
    ):
        for step in (1, 2):
            fig.set_figheight(h * (1 + 0.13 * step))
            if step == 2:
                for label in labels:
                    label.set_rotation(50)
            trials.append(measure(fig))
            if not count(trials[-1]):
                break
        best = min(range(len(trials)), key=lambda i: count(trials[i]))
        if best != len(trials) - 1:
            for label in labels:
                label.set_rotation(0)
            fig.set_figheight(h * (1 + 0.13 * best))
            for ax, pos in initial:
                ax._set_position(pos)
            fig.canvas.draw()
    marks = {}
    crowding = 0
    for ai, ax in enumerate(fig.axes):
        artists = [*ax.lines, *ax.collections, *ax.images, *ax.patches]
        for n, a in enumerate(artists):
            if not a.get_visible():
                continue
            ident = f"bfw-{ai}-{n}"
            if a.get_gid() is None:
                a.set_gid(ident)
            row = dict(kind=type(a).__name__, raster=bool(a.get_rasterized()))
            arr = None
            if isinstance(a, PathCollection):
                if j["family"] == "column" and len(a.get_offsets()):
                    crowding += swarm(
                        ax,
                        a,
                        round(float(np.median(np.asarray(a.get_offsets())[:, 0]))),
                    )
                arr = a.get_offsets()
            elif isinstance(a, LineCollection):
                pieces = [seg for seg in a.get_segments() if len(seg)]
                arr = np.vstack(pieces) if pieces else None
            elif hasattr(a, "get_xydata"):
                arr = a.get_xydata()
            elif hasattr(a, "get_array"):
                arr = a.get_array()
            if arr is not None:
                row.update(
                    shape=list(arr.shape),
                    digest=sha256(np.ascontiguousarray(arr).tobytes()).hexdigest(),
                )
            marks[a.get_gid()] = row
    final = measure(fig)
    tick_layout.verify(fig, categories)
    return dict(
        trials=trials,
        final=final,
        marks=marks,
        crowded_points=crowding,
        category_ticks=categories,
    )


def numeric(svg_path, table, j, scale):
    """Compare visible Y coordinates with rescaled raw observations at 0.02 pt."""
    from xml.etree import ElementTree as ET
    import re

    groups = {t.get("id"): t for t in ET.parse(svg_path).iter() if t.get("id")}
    opts = j["data"]
    residuals = []

    def paths(i):
        return [
            np.array(re.findall(r"-?[0-9]+[.]?[0-9]*", p.get("d")), float).reshape(
                -1, 2
            )
            for p in groups[f"bfw-0-{i}"].findall("./{*}path")
        ]

    def check(expected, observed):
        e = scale[0] + np.asarray(expected) * (scale[1] - scale[0])
        if np.shape(e) != np.shape(observed):
            raise ValueError("Unexpected exported mark count")
        residuals.extend(np.abs(e - observed).flatten().tolist())

    if j["family"] == "column":
        for i, g in enumerate(opts.get("order") or table[opts["group"]].unique()):
            values = table.loc[
                table[opts["group"]].astype(str) == str(g), opts["y"]
            ].to_numpy(float)
            dots = groups[f"bfw-0-{3 * i + 2}"].findall(".//{*}use")
            check(
                np.sort(values),
                sorted([float(dot.get("y")) for dot in dots], reverse=True),
            )
            mid = values.mean() if j["view"] == "mean_sd" else np.median(values)
            ends = (
                [mid - values.std(ddof=1), mid + values.std(ddof=1)]
                if j["view"] == "mean_sd"
                else [values.min(), values.max()]
            )
            check(ends, paths(i * 3)[0][:, 1])
            check([ends[0], mid, ends[1]], [line[0, 1] for line in paths(i * 3 + 1)])
    else:
        for i, row in enumerate(table[[opts["x"], opts["y"]]].to_numpy(float)):
            line = paths(i)[0]
            if line[-1, 0] <= line[0, 0]:
                raise ValueError("Reversed comparison")
            check(row, line[:, 1])
    if not residuals or not np.isfinite(residuals).all() or max(residuals) > 0.02:
        raise ValueError("SVG and source differ")
    return dict(
        coordinates=len(residuals), max_error_pt=max(residuals), tolerance_pt=0.02
    )


def crosscheck(svg, folder, m):
    from pypdf import PdfReader
    from PIL import Image

    tick_layout.check_category_ticks(svg, m)
    ids = {node.get("id") for node in svg.iter()}
    marks = m.get("print", {}).get("marks", {})
    unmatched = [k for k, v in marks.items() if k not in ids and not v["raster"]]
    page = PdfReader(folder / "figure.pdf").pages[0]
    page_text = page.extract_text() or ""
    labels = ["".join(t.itertext()) for t in svg.findall(".//{*}text")]
    norm = lambda x: "".join(x.split()).replace("−", "-")
    with Image.open(folder / "figure.png") as im:
        dpi = [
            round(px * 72 / float(pt), 1)
            for px, pt in zip(im.size, [page.mediabox.width, page.mediabox.height])
        ]
    if min(dpi) < 299 or abs(dpi[0] - dpi[1]) > 3:
        raise ValueError("Export geometry or resolution mismatch")
    return dict(
        pdf_live_text=bool(page_text.strip()),
        png_effective_dpi=dpi,
        unmatched_text=[t for t in labels if norm(t) not in norm(page_text)],
        svg_groups_matched=len(set(marks) & ids),
        unresolved_groups=unmatched,
    )
