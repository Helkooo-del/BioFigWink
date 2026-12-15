"""Single-scene visual summaries with a measured comparison or atlas as the result."""

import numpy as np
from matplotlib import colors as mc
from matplotlib import pyplot as plt
from matplotlib.patches import ConnectionPatch

if __package__:
    from . import atlas_views, intent, panels
    from . import illustrations as ill
else:
    import atlas_views
    import illustrations as ill
    import intent
    import panels
need = intent.need
ICONS = {
    "airway": ill.airway,
    "smooth_muscle": ill.muscle,
    "kidney": ill.kidney,
    "nuclei": ill.nuclei,
}


def plan(spec, root):
    j = dict(spec)
    need(
        j.get("question") in ("paired_readout", "class_markers"),
        "Confirm one supported abstract comparison",
    )
    need(
        all(
            j.get(k, "").strip()
            for k in ("caption", "source", "unit", "context", "method")
        ),
        "Specify biological context, assay and evidence source",
    )
    need(
        not set(j) & {"panels", "goal", "height_mm", "features", "mechanism"},
        "One descriptive scene only. Do not add causal steps",
    )
    need(set(j["files"]) == {j["table"]}, "Use one aligned evidence table")
    art = j.get("illustrations", [])
    need(
        len(art) == 2
        and all(key in ICONS for key in art)
        and j.get("context_confirmed") is True,
        "Confirm the depicted source and detail with the study",
    )
    target = j.get("format", "square" if j["question"] == "class_markers" else "wide")
    need(target in ("wide", "square"), "Choose a verified target format")
    width = float(j.get("width_mm", 139.7 if target == "square" else 178))
    need(132 <= width <= 200, "Recheck type at this size")
    if j["question"] == "paired_readout":
        need(
            set(j["roles"]) == {"id", "condition", "value"}
            and j["unit"] in j["ylabel"],
            "Pair IDs, measured values and units required",
        )
        d = intent.read(j, root)
        intent.check_units(d, "paired", j)
        order = intent.categories(dict(j, goal="paired"), d)
        need(2 <= len(set(d["id"])) <= 10, "Summarize larger paired cohorts separately")
        need(len(set(panels.names(j, order))) == 2, "Check treatment labels")
        j["goal"] = "paired_readout"
    else:
        genes = j["markers"]
        need(
            2 <= len(genes) <= 4 and len(set(genes)) == len(genes),
            "Use 2–4 distinct assayed genes",
        )
        need(
            set(j["roles"]) == {"id", "x", "y", "group"}
            and j.get("projection") in ("UMAP", "t-SNE", "PC", "Dim", "PHATE"),
            "Check embedding identity and axes",
        )
        d = intent.read(dict(j, features=genes), root)
        intent.check_units(d, "identity", j)
        need(
            min(np.ptp(d[q]) for q in ("x", "y")) > 0, "Need a nondegenerate embedding"
        )
        order = intent.categories(dict(j, goal="identity"), d)
        j["goal"] = "class_markers"
    ref = {
        "task": j["question"],
        "encoding": "descriptive comparison",
        "inference": "none",
        "guidance": "https://crosstalk.cell.com/hubfs/Files/GA_guide.pdf",
    }
    return width, [(j, d, order, ref)]


def connect(fig, start, end, arrow=False, ls="-"):
    obj = ConnectionPatch(
        start,
        end,
        "figure fraction",
        arrowstyle="-|>" if arrow else "-",
        mutation_scale=11,
        shrinkA=0,
        shrinkB=0,
        color="#55606E",
        lw=1.05 if arrow else 0.7,
        linestyle=ls,
    )
    fig.add_artist(obj)


def paired(box, j, d, order, scale):
    ids = sorted(set(d["id"]))
    vals = np.array(
        [
            [d["value"][(d["condition"] == g) & (d["id"] == i)][0] for i in ids]
            for g in order
        ]
    )
    names = panels.names(j, order)
    colors = ["#315B87", "#C23E59"]
    ax = box.axis(16 * scale, 5 * scale, 4 * scale, 9 * scale)
    ax.set_gid("paired-measurements")
    ax.set_ylabel(j["ylabel"], size=10 * scale)
    ax.tick_params(labelsize=9.3 * scale)
    ax.set_xticks([0, 1], names)
    ax.yaxis.set_major_locator(plt.MaxNLocator(nbins=4))
    low, high = vals.min(), vals.max()
    gap = (high - low) * 0.12 or max(0.1, abs(high) * 0.06)
    ax.set_ylim(min(low - gap, 0) if 0 <= low < gap * 3 else low - gap, high + gap)
    xx = panels.paired_positions(ax, vals, 6 * scale)
    for i in range(len(ids)):
        ax.plot(xx[:, i], vals[:, i], color="#788599", lw=1.1 * scale, zorder=1)
    for i, col in enumerate(colors):
        ax.scatter(xx[i], vals[i], s=(6 * scale) ** 2, lw=0, color=col, zorder=2)
    for i, line in enumerate(ax.lines):
        need(
            np.array_equal(line.get_ydata(), vals[:, i]),
            "Broken pair in graphical abstract",
        )
    for k, m in enumerate(ax.collections):
        need(np.array_equal(m.get_offsets()[:, 1], vals[k]), "Changed measurements")
    change = vals[1] - vals[0]
    direction = (
        "higher" if np.all(change > 0) else "lower" if np.all(change < 0) else "mixed"
    )
    need(j["finding"] == direction, "Claim contradicts the paired measurements")
    return {
        "pairs": ids,
        "levels": order,
        "values": vals.tolist(),
        "finding": direction,
    }, dict(zip(order, colors))


def atlas(box, j, d, order, scale):
    genes = j["markers"]
    means = np.array([[d[g][d["group"] == c].mean() for c in order] for g in genes])
    groups = [order[k] for k in means.argmax(1)]
    need(
        all((a == a.max()).sum() == 1 for a in means)
        and len(set(groups)) == len(groups),
        "Tied or shared peaks. Use a full marker matrix",
    )
    need(j["peak_groups"] == groups, "Marker claims do not match measured class means")
    colors = dict(zip(groups, ["#6F4AA6", "#CC3455", "#157CA6", "#BA6905"]))
    ax = box.axis(12, 1, 1, 4, off=True)
    ax.set_gid("observed-projection")
    ax.set_aspect("equal")
    other = ~np.isin(d["group"], groups)
    for mask, col in [(other, "#D1D7DE")] + [
        (d["group"] == g, colors[g]) for g in groups
    ]:
        im = ax.scatter(
            d["x"][mask], d["y"][mask], s=0.5 * scale, lw=0, c=col, rasterized=True
        )
        need(
            np.array_equal(im.get_offsets(), np.c_[d["x"][mask], d["y"][mask]])
            and np.allclose(im.get_facecolors()[0], mc.to_rgba(col)),
            "Atlas changes coordinates or identities",
        )
    ax.margins(0.06)
    ax.apply_aspect()
    direction = atlas_views.direction(box, j["projection"])
    ax.figure.canvas.draw()
    # A separate key avoids data/axis overlaps on unknown embeddings.
    key = box.fig.axes[-1].bbox
    x, y = ax.transData.transform(np.c_[d["x"], d["y"]]).T
    need(
        not ((x < key.x1 + 3) & (y < key.y1 + 3)).any(),
        "Axis key too close. Reflow the atlas",
    )
    return {
        "n": len(d["id"]),
        "axes": direction(),
        "genes": genes,
        "groups": order,
        "means": means.tolist(),
        "peaks": groups,
    }, colors


def render(root, spec, width, items, space):
    j, d, order, ref = items[0]
    square = (
        j.get("format", "square" if j["question"] == "class_markers" else "wide")
        == "square"
    )
    h = width if square else width * 0.425
    scale = width / (139.7 if square else 178)
    fig = plt.figure(figsize=(width / 25.4, h / 25.4), dpi=144)
    page = panels.Box(fig, 0, 0, width, h)

    def rect(x, y, w, ht):
        return page.child(x * width, y * h, w * width, ht * h)

    def label(x, y, s, sz=11, **kw):
        return page.text(x * width, y * h, s, fontsize=sz * scale, **kw)

    marker = j["goal"] == "class_markers"
    if square:
        start = rect(0.05, 0.087, 0.375, 0.353)
        detail = rect(0.57, 0.093, 0.32, 0.32)
        result = (
            rect(0.015, 0.514, 0.54, 0.46) if marker else rect(0.26, 0.501, 0.53, 0.43)
        )
        label(0.24, 0.052, j["context"], 12.4, weight="bold")
        label(0.74, 0.052, j["method"], 12.4, weight="bold")
    else:
        start = rect(0.008, 0.172, 0.272, 0.64)
        detail = rect(0.327, 0.211, 0.238, 0.56)
        result = (
            rect(0.624, 0.168, 0.36, 0.72)
            if not marker
            else rect(0.52, 0.16, 0.275, 0.66)
        )
        label(0.145, 0.103, j["context"], 10.9, weight="bold")
        label(0.447, 0.103, j["method"], 10.9, weight="bold")
    for name, box in zip(j["illustrations"], (start, detail)):
        ICONS[name](box)
    if j["illustrations"][0] == "airway":
        for side in (-1, 1):
            connect(
                fig,
                (
                    (start.x + 0.90 * start.w) / width,
                    1 - (start.y + (0.50 + side * 0.053) * start.h) / h,
                ),
                (
                    (detail.x + 0.1 * detail.w) / width,
                    1 - (detail.y + (0.52 + side * 0.32) * detail.h) / h,
                ),
                False,
                (0, (3, 3)),
            )
    else:
        connect(
            fig,
            ((start.x + 0.95 * start.w) / width, 1 - (start.y + 0.5 * start.h) / h),
            ((detail.x + 0.03 * detail.w) / width, 1 - (detail.y + 0.5 * detail.h) / h),
            True,
        )
    if marker:
        stats, colors = atlas(result, j, d, order, scale)
        x = 0.775 if square else 0.895
        label(
            x,
            0.54 if square else 0.1,
            "Highest mean",
            11 if square else 9.2,
            weight="bold",
        )
        for k, (gene, group) in enumerate(zip(stats["genes"], stats["peaks"])):
            y = (0.62 + k * 0.09) if square else (0.26 + k * 0.185)
            label(
                x,
                y,
                gene,
                12 if square else 10,
                style="italic",
                color=colors[group],
                weight="bold",
            )
            label(
                x,
                y + (0.04 if square else 0.077),
                j["labels"][group],
                10.5 if square else 8.3,
            )
        label(0.5, 0.463 if square else 0.909, j["assay"], 11.4 if square else 10.2)
    else:
        stats, colors = paired(result, j, d, order, scale)
        if not square:
            connect(fig, (0.57, 0.51), (0.615, 0.51), True)
        label(
            0.523 if square else 0.80,
            0.462 if square else 0.103,
            j["assay"],
            11,
            weight="bold",
        )
        label(
            0.50 if square else 0.31,
            0.95 if square else 0.921,
            j["conclusion"],
            12.2 if square else 10.6,
            weight="bold",
        )
    fig.canvas.draw()
    need(
        all(t.get_window_extent().width < fig.bbox.width * 0.96 for t in fig.texts),
        "Shorten long abstract labels",
    )
    obs = {
        "scene": j["illustrations"],
        "claim": j["goal"],
        "interpretation": "schematic context and measured data",
        "layout": "square" if square else "wide",
    }
    return (
        fig,
        h,
        [stats],
        [
            {
                "goal": j["goal"],
                "reference": ref,
                "colors": colors,
                "engine": "Matplotlib",
                "box_mm": [0, 0, width, h],
                "observed": obs,
            }
        ],
    )
