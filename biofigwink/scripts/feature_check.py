"""Validate Matplotlib embedding panels before export. No file reads or uploads."""

import numpy as np


def audit_features(ids, xy, identity, features, *, unit, limits):
    """Check plotted points against the source rows, including draw-order changes.

    identity is (scatter, ids_in_draw_order). features maps a gene name to
    (scatter, ids_in_draw_order, expression_in_source_order). Supply a shared
    linear scale and unit for comparable quantities. Raises ValueError on drift.
    """
    from matplotlib.colors import Normalize

    ids = list(ids)
    index = {k: i for i, k in enumerate(ids)}
    xy = np.asarray(xy, dtype=float)
    if (
        not ids
        or len(index) != len(ids)
        or any(not isinstance(k, str) or not k.strip() for k in ids)
    ):
        raise ValueError("Provide unique, nonempty string IDs")
    if xy.shape != (len(ids), 2) or not np.isfinite(xy).all():
        raise ValueError("Expected finite n by 2 coordinates")
    if (
        not features
        or not unit.strip()
        or len(limits) != 2
        or not np.isfinite(limits).all()
        or limits[0] >= limits[1]
    ):
        raise ValueError("Expected features, unit and increasing finite color limits")

    def verify(name, artist, order):
        order = list(order)
        if len(order) != len(ids) or set(order) != set(index):
            raise ValueError(f"{name}: mismatched IDs")
        rows = [index[k] for k in order]
        offsets = artist.get_offsets()
        if np.ma.is_masked(offsets) or not np.array_equal(offsets, xy[rows]):
            raise ValueError(f"{name}: shifted or missing points")
        ax = artist.axes
        bounds = np.array([ax.get_xlim(), ax.get_ylim()])
        if (
            ax.get_aspect() != 1
            or (bounds[:, 0] > xy.min(0)).any()
            or (bounds[:, 1] < xy.max(0)).any()
        ):
            raise ValueError(f"{name}: use equal aspect and include every point")
        return rows, bounds

    _, ref = verify("identity", *identity)
    palette = None
    clipped = {}
    for gene, (artist, order, values) in features.items():
        rows, bounds = verify(gene, artist, order)
        if not np.array_equal(bounds, ref):
            raise ValueError(f"{gene}: axis limits differ")
        values = np.asarray(values, dtype=float)
        shown = artist.get_array()
        if (
            values.shape != (len(ids),)
            or not np.isfinite(values).all()
            or np.ma.is_masked(shown)
            or not np.array_equal(shown, values[rows])
        ):
            raise ValueError(f"{gene}: expression does not match source IDs")
        colors = artist.get_cmap()(np.linspace(0, 1, 256))
        if (
            type(artist.norm) is not Normalize
            or tuple(artist.get_clim()) != tuple(limits)
            or (palette is not None and not np.array_equal(colors, palette))
        ):
            raise ValueError(f"{gene}: shared color scale differs")
        palette = colors
        clipped[gene] = int(((values < limits[0]) | (values > limits[1])).sum())
    return {"observations": len(ids), "unit": unit, "outside_scale": clipped}
