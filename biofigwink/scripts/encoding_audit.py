"""Reconcile encoding channels and live artist handles with source data."""

import numpy as np
from matplotlib import colors as mc

if __package__:
    from .intent import need
    from .visual_qc import luminance
else:
    from intent import need
    from visual_qc import luminance


def same(actual, expected, where):
    a, b = np.asarray(actual), np.asarray(expected)
    need(
        not np.ma.is_masked(actual)
        and a.shape == b.shape
        and np.allclose(a, b, rtol=1e-10, atol=1e-10),
        where,
    )


def visible(artist, where):
    need(
        artist.get_visible() and artist.axes.get_visible() and artist.get_alpha() != 0,
        where,
    )


def classes(artist, xy, ix, codes, palette, keys, labels):
    visible(artist, "Hidden identity map")
    same(artist.get_offsets(), xy[ix], "Identity coordinates changed")
    same(np.sort(ix), np.arange(len(xy)), "Identity membership changed")
    colors = np.array([mc.to_rgba(c) for c in palette])
    same(
        artist.get_facecolors(),
        colors[codes[ix]],
        "Identity colors do not match source classes",
    )
    need(
        [a.get_text() for a in keys] == labels and all(a.get_visible() for a in keys),
        "Identity labels mismatch",
    )
    return dict(
        kind="class",
        labels=labels,
        colors=[mc.to_hex(c) for c in colors],
        points=len(ix),
    )


def gradient(artists, bar, ramp, limits, unit):
    expected = mc.LinearSegmentedColormap.from_list("reference", ramp)
    u = np.linspace(0, 1, 256)
    need(np.all(np.diff(luminance(expected(u))) <= 1e-8), "Nonmonotone displayed ramp")
    need(
        bar.mappable in artists
        and bar.ax.get_visible()
        and bar.ax.get_xlabel() == unit,
        "Colorbar linked to wrong map or unit",
    )
    same(bar.ax.get_xlim(), limits, "Colorbar axis limits")
    for artist in [*artists, bar.solids]:
        visible(artist, "Hidden continuous encoding")
        same(artist.get_cmap()(u), expected(u), "Actual color ramp differs from design")
        same(artist.get_clim(), limits, "Mismatched color limits")
        need(type(artist.norm) is mc.Normalize, "Unexpected transform")
        arr = artist.get_array()
        same(
            artist.get_facecolors(),
            expected(mc.Normalize(*limits)(np.asarray(arr).ravel())),
            "Displayed intensity colors",
        )
    return dict(
        kind="continuous",
        unit=unit,
        limits=list(map(float, limits)),
        stops=[mc.to_hex(c) for c in ramp],
    )


def matrix(im, leg, scale, mean, fraction, genes, labels):
    visible(im, "Hidden matrix")
    visible(leg, "Hidden size key")
    n, m = mean.shape
    x, y = np.meshgrid(range(m), range(n))
    same(im.get_offsets(), np.c_[x.ravel(), y.ravel()], "Matrix coordinate drift")
    same(im.get_array().ravel(), mean.ravel(), "Group mean drift")
    same(im.get_sizes(), fraction.ravel() * scale**2, "Bubble area drift")
    same(leg.get_sizes(), np.array([0.1, 0.5, 0.9]) * scale**2, "Area key drift")
    need(
        [v.get_text() for v in leg.axes.texts] == ["10%", "50%", "90%"]
        and all(v.get_visible() for v in leg.axes.texts),
        "Area key labels",
    )
    same(
        leg.get_offsets()[:, 0],
        np.array([t.get_position()[0] for t in leg.axes.texts]),
        "Area key order",
    )
    for ticks, names in [
        (im.axes.get_xticklabels(), genes),
        (im.axes.get_yticklabels(), labels),
    ]:
        need(
            [t.get_text() for t in ticks] == names
            and all(t.get_visible() for t in ticks),
            "Matrix label mismatch",
        )
    return dict(
        kind="fraction",
        combinations=n * m,
        legend_percent=[10, 50, 90],
        max_area_pt2=float(scale**2),
    )
