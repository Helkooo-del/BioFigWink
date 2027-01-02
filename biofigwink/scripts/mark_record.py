"""Save compact measured geometry, never use rendered marks as expected values."""

import json
import numpy as np
from matplotlib.collections import LineCollection, PathCollection, PolyCollection
from matplotlib.patches import Rectangle,Polygon,StepPatch,PathPatch


def capture(fig, folder):
    layers = {}
    records = []

    def store(name, values):
        values = np.ma.asarray(values, dtype=float).filled(np.nan)
        if values.size:
            layers[name] = values

    for ai, a in enumerate(fig.axes):
        key = str(ai) + "_"
        row = dict(
            xlabel=a.get_xlabel(),
            ylabel=a.get_ylabel(),
            title=a.get_title(),
            xlim=list(map(float, a.get_xlim())),
            ylim=list(map(float, a.get_ylim())),
            xscale=a.get_xscale(),
            yscale=a.get_yscale(),
            xlabels=[t.get_text() for t in a.get_xticklabels()],
            ylabels=[t.get_text() for t in a.get_yticklabels()],
            labels=[x.get_text() for x in a.texts if x.get_visible()],
            series=[],
            legend=[q.get_text() for q in a.legend_.get_texts()] if a.legend_ else [],
        )
        for i, b in enumerate(a.lines):
            if not b.get_visible():
                continue
            store(key + "line" + str(i), b.get_xydata())
            row["series"].append(dict(type="line", name=str(b.get_label()), i=i))
        bars = [
            [r.get_x(), r.get_y(), r.get_width(), r.get_height()]
            for r in a.patches
            if isinstance(r, Rectangle) and r.get_visible()
        ]
        store(key + "bars", bars)
        for i,patch in enumerate(a.patches):
            if not patch.get_visible():continue
            if isinstance(patch,(Polygon,StepPatch,PathPatch)):
                store(key+f"shape{i}_vertices",patch.get_path().vertices)
        for i, c in enumerate(a.collections):
            if not c.get_visible():
                continue
            col = key + "c" + str(i) + "_"
            row["series"].append(
                dict(type=type(c).__name__, name=str(c.get_label()), i=i)
            )
            if isinstance(c, PathCollection):
                store(col + "points", c.get_offsets())
                store(col + "area", c.get_sizes())
                store(col + "color", c.get_facecolors())
            if isinstance(c, LineCollection):
                parts = c.get_segments()
                if parts:
                    store(col + "lengths", [len(t) for t in parts])
                    store(col + "paths", np.vstack([t.reshape(-1, 2) for t in parts]))
            if isinstance(c,PolyCollection) and not isinstance(c,PathCollection):
                vertices=[p.vertices for p in c.get_paths()]
                if vertices and sum(map(len,vertices))<=250000:
                    store(col+'polygon_sizes',list(map(len,vertices)))
                    store(col+'polygons',np.vstack(vertices))
            if c.get_array() is not None:
                store(col + "values", c.get_array())
        for i, im in enumerate(a.images):
            if im.get_array().ndim == 2 and im.get_array().size < 250000:
                store(key + "image" + str(i), im.get_array())
            row.setdefault("images", []).append(
                dict(
                    shape=list(im.get_array().shape),
                    extent=list(map(float, im.get_extent())),
                )
            )
        records.append(row)
    np.savez_compressed(folder / "artists.npz", **layers)
    (folder / "axes.json").write_text(
        json.dumps(records, ensure_ascii=False, allow_nan=False, indent=2),
        encoding="utf8",
    )
    return len(layers)
