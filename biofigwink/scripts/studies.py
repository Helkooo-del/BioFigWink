"""Specialized views for approved tables. No model fitting or inferred units."""

import csv
from pathlib import Path

import numpy as np
from matplotlib import ticker
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize
from matplotlib.patches import Rectangle
from PIL import Image

if __package__:
    from .figure_data import verify_points
    from .information import risk_placement
    from .publication import new_figure
else:
    from figure_data import verify_points
    from information import risk_placement
    from publication import new_figure


def need(ok, message):
    if not ok:
        raise ValueError(message)


def table(path, keys=()):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        head = reader.fieldnames or []
        need(
            len(head) == len(set(head)) and set(keys) <= set(head),
            "Missing or duplicate headers",
        )
        rows = list(reader)
    need(
        rows and all(None not in row and None not in row.values() for row in rows),
        "Malformed table",
    )
    need(
        all(
            all(r[k].strip() not in ("", "NA", "NaN", "null") for k in keys)
            for r in rows
        ),
        "Missing required value",
    )
    return rows


def numbers(values):
    a = np.asarray(list(values), dtype=float)
    need(a.size and np.isfinite(a).all(), "Nonfinite or empty measurement")
    return a


def unique(rows, col):
    need(len({r[col] for r in rows}) == len(rows), "Duplicate " + col)


def curve(times, events):
    t, e = map(numbers, (times, events))
    need(
        t.ndim == e.ndim == 1
        and len(t) == len(e)
        and (t >= 0).all()
        and np.isin(e, [0, 1]).all(),
        "Invalid right-censoring data",
    )
    x, ix, n = np.unique(t, return_inverse=True, return_counts=True)
    risk = len(t) - np.r_[0, np.cumsum(n)[:-1]]
    d = np.bincount(ix, weights=e).astype(int)
    s = np.cumprod(1 - d / risk)
    return x, risk, d, n - d, s


def survival(files, j, w):
    rows = table(files["data"], ["id", "days", "event", "arm"])
    unique(rows, "id")
    groups = j["arms"]
    need(
        set(groups) == {r["arm"] for r in rows} and len(groups) == len(set(groups)),
        "Specify each stratum once",
    )
    colors = j["palette"]
    need(set(colors) == set(groups) and len(groups) <= 4, "Supply up to four strata")
    inline = risk_placement(j) == "inline"
    fig = new_figure(w, 62 + (5 * len(groups) if inline else 0), layout="constrained")
    if inline:
        ax, tab = fig.subplots(2, 1, sharex=True, height_ratios=[43, len(groups) * 5])
    else:
        ax = fig.subplots()
    end = max(float(r["days"]) for r in rows)
    need(end > 0, "No follow-up")
    ticks = ticker.MaxNLocator(nbins=4 if w < 120 else 6, integer=True).tick_values(
        0, end
    )
    ticks = ticks[(ticks >= 0) & (ticks <= end)]
    stats = {}
    for k, g in enumerate(groups):
        z = [r for r in rows if r["arm"] == g]
        times = numbers(r["days"] for r in z)
        x, risk, d, c, s = curve(times, [r["event"] for r in z])
        (line,) = ax.step(
            np.r_[0, x],
            np.r_[1, s],
            where="post",
            color=colors[g],
            label=g,
            ls=["-", "--", "-.", ":"][k],
        )
        verify_points(line, np.column_stack((np.r_[0, x], np.r_[1, s])))
        ax.plot(x[c > 0], s[c > 0], "|", color=colors[g], ms=4, mew=0.8)
        at = [int((times >= t).sum()) for t in ticks]
        if inline:
            for t, v in zip(ticks, at):
                tab.text(t, k, str(v), ha="center", va="center", size=6.5)
        stats[g] = dict(
            n=len(z), events=int(d.sum()), censored=int(c.sum()), at_risk=at
        )
    ax.set(
        xlabel="Days",
        ylabel=j.get("endpoint_label", "Survival probability"),
        ylim=(-0.04, 1.04),
        xlim=(-0.035 * end, 1.04 * end),
    )
    ax.set_xticks(ticks)
    ax.tick_params(labelbottom=True)
    from matplotlib.lines import Line2D
    handles, labels = ax.get_legend_handles_labels()
    if any(v["censored"] for v in stats.values()):
        handles.append(Line2D([], [], ls="none", marker="|", color="black", ms=4))
        labels.append("Censored")
    ax.legend(
        handles, labels,
        bbox_to_anchor=(0.5, 1.02),
        loc="lower center",
        ncol=len(labels) if w >= 110 and len(labels) <= 3 else min(2, len(groups)),
        borderaxespad=0,
    )
    if __package__:
        from .readout import check
    else:
        from readout import check
    check(fig, groups=labels, required=[ax.get_ylabel(), "Days"], allow_table=inline)
    if inline:
        tab.set_yticks(range(len(groups)), groups)
        tab.set_ylim(len(groups) - 0.5, -0.5)
        tab.tick_params(length=0, labelbottom=False)
        tab.spines[:].set_visible(False)
        tab.set_title("Number at risk", loc="left", pad=2)
    return fig, dict(arms=stats, days=ticks.tolist(), time_origin=j["time_origin"])


def flow(files, j, w):
    rows = table(files["counts"], ["sample", "parent", "count"])
    unique(rows, "sample")
    with np.load(files["events"], allow_pickle=False) as d:
        xy, poly = d["xy"], d["vertices"]
    n = numbers(z["parent"] for z in rows)
    pos = numbers(z["count"] for z in rows)
    need(
        (n > 0).all()
        and (pos >= 0).all()
        and (pos <= n).all()
        and np.equal(n, n.astype(int)).all()
        and np.equal(pos, pos.astype(int)).all(),
        "Invalid gate denominator",
    )
    names = [r["sample"] for r in rows]
    i = names.index(j["sample"])
    need(
        len(xy) == n[i] and xy.shape == (len(xy), 2) and np.isfinite(xy).all(),
        "Event and parent counts differ",
    )
    need(
        j["parent"] and j["population"] and j["transform"],
        "Specify parent, target and transform",
    )
    fig = new_figure(w, 59 if w < 120 else 72, layout="constrained")
    ax, bar = fig.subplots(1, 2, width_ratios=[1.45, 1])
    x0, x1, y0, y1 = numbers(j["bounds"])
    need(x1 > x0 and y1 > y0, "Invalid event bounds")
    H, _, _ = np.histogram2d(*xy.T, bins=170, range=[[x0, x1], [y0, y1]])
    from matplotlib.colors import LogNorm

    ax.pcolormesh(
        np.linspace(x0, x1, 171),
        np.linspace(y0, y1, 171),
        np.ma.masked_equal(H.T, 0),
        norm=LogNorm(vmin=1, vmax=max(2, H.max())),
        cmap="viridis",
        rasterized=True,
    )
    if len(poly):
        need(
            poly.ndim == 2
            and poly.shape[1] == 2
            and len(poly) >= 3
            and np.isfinite(poly).all(),
            "Invalid polygon",
        )
        from matplotlib.path import Path as MplPath

        need(
            int(MplPath(poly).contains_points(xy).sum()) == pos[i],
            "Polygon disagrees with count",
        )
        ax.plot(*np.vstack((poly, poly[0])).T, color="black", lw=0.85)
    ax.set(
        xlabel=j["xlabel"],
        ylabel=j["ylabel"],
        title=j["sample"],
        xlim=(x0, x1),
        ylim=(y0, y1),
    )
    ax.locator_params(nbins=3)
    if x1 > 10000:
        for axis in [ax.xaxis, ax.yaxis]:
            axis.set_major_formatter(
                ticker.FuncFormatter(lambda x, p: f"{x / 1000:g}k" if x else "0")
            )
    pct = 100 * pos / n
    if len(names) <= 6 and max(map(len, names)) <= 10:
        bars = bar.bar(range(len(rows)), pct, width=0.64, color="0.86",
                       edgecolor="black", linewidth=0.65)
        need(np.allclose([b.get_height() for b in bars], pct), "Wrong frequency")
        bar.set_xticks(range(len(names)), names,
                       rotation=45 if len(names) > 3 or max(map(len,names)) > 4 else 0)
        bar.set(ylim=(0, 100), ylabel="% of " + j["parent"], title=j["population"])
        bar.tick_params(axis="x", length=0)
    else:
        points = bar.scatter(pct, range(len(rows)), s=16, c="black", lw=0)
        verify_points(points, np.column_stack([pct, np.arange(len(rows))]))
        bar.set_yticks(range(len(rows)), names)
        bar.set_ylim(len(rows) - 0.45, -0.55)
        bar.set(xlim=(-6, 106), xlabel="% of " + j["parent"], title=j["population"])
        bar.set_xticks([0, 50, 100])
        bar.spines["left"].set_visible(False)
        bar.tick_params(axis="y", length=0)
    return fig, dict(
        parent=n.astype(int).tolist(),
        positive=pos.astype(int).tolist(),
        samples=names,
        shown=j["sample"],
        outside_view=int(len(xy) - H.sum()),
        overlay=bool(len(poly)),
        transform=j["transform"],
    )


def markers(files, j, w):
    genes = j["genes"]
    need(len(genes) == len(set(genes)) and genes, "Use unique markers")
    rows = table(files["data"], ["barcode", "group", *genes])
    unique(rows, "barcode")
    keys = j["groups"]
    g = np.array([r["group"] for r in rows])
    need(len(keys) == len(set(keys)) and set(keys) == set(g), "Group mismatch")
    raw = numbers([r[k] for k in genes] for r in rows)
    need((raw >= 0).all(), "Expected nonnegative expression")
    need(j["units"], "State the expression units")
    labels = j.get("labels", {})
    shown = [labels.get(key, key) for key in keys]
    need(len(set(shown)) == len(keys), "Conflicting display labels")
    a = np.array([raw[g == k].mean(0) for k in keys])
    pct = np.array([(raw[g == k] > 0).mean(0) for k in keys])
    fig = new_figure(w, max(66, len(keys) * 5.5 + 35), layout="constrained")
    ax, guide = fig.subplots(2, 1, height_ratios=[len(keys) * 5.4, 15])
    iy, ix = np.indices(a.shape)
    p = ax.scatter(
        ix.ravel(),
        iy.ravel(),
        s=75 * pct.ravel(),
        c=a.ravel(),
        vmin=0,
        cmap="viridis",
        lw=0,
    )
    ax.set_xticks(
        range(len(genes)),
        genes,
        rotation=60 if w < 115 else 45,
        ha="right",
        rotation_mode="anchor",
    )
    ax.set_yticks(range(len(keys)), shown)
    ax.set(xlim=(-0.65, len(genes) - 0.35), ylim=(len(keys) - 0.45, -0.55))
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0)
    guide.set_axis_off()
    guide.set_xlim(0, 1)
    guide.set_ylim(0, 1)
    guide.text(0.265, 0.96, "Cells expressing (%)", ha="center", va="top", fontsize=6.5)
    for k, f in enumerate([0.1, 0.5, 1]):
        x = 0.12 + 0.145 * k
        guide.scatter(x, 0.49, s=f * 75, c="k", lw=0)
        guide.text(x, 0.05, f"{f:.0%}", ha="center", va="center", fontsize=6)
    scale = guide.inset_axes([0.55, 0.45, 0.41, 0.32])
    fig.colorbar(
        p, cax=scale, orientation="horizontal", ticks=ticker.MaxNLocator(nbins=3)
    )
    scale.set_title(j["units"], fontsize=6.5, pad=2)
    return fig, dict(
        cells=len(rows),
        groups=keys,
        genes=genes,
        n=[int((g == k).sum()) for k in keys],
        fraction=pct.tolist(),
        means=a.tolist(),
        donors=j.get("donors", "unknown"),
    )


def spatial(files, j, w):
    features = j["genes"]
    need(
        len(features) == 2 and features[0] != features[1],
        "Choose two different features",
    )
    rows = table(files["data"], ["barcode", "x", "y", "total", *features])
    unique(rows, "barcode")
    xy = numbers([r["x"], r["y"]] for r in rows)
    counts = numbers([r[k] for k in features] for r in rows)
    total = numbers(r["total"] for r in rows)
    need(
        (total > 0).all()
        and (counts >= 0).all()
        and (counts.sum(axis=1) <= total).all(),
        "Check denominators",
    )
    image = np.asarray(Image.open(files["image"]).convert("RGB"))
    h, b = image.shape[:2]
    need(
        (xy >= 0).all() and (xy < [b, h]).all() and list(j["image_size"]) == [b, h],
        "Coordinate frame mismatch",
    )
    v = np.log1p(counts * 1e4 / total[:, None])
    upper = float(j.get("maximum", v.max()))
    need(
        upper > 0 and np.isfinite(upper) and upper >= v.max(),
        "Shared maximum would clip values",
    )
    diameter = float(j["diameter_px"])
    need(0 < diameter <= min(h, b), "Check the native spot diameter")
    canvas = w / 3 * h / b + 21
    fig = new_figure(w, canvas, layout="none")
    axes = [
        fig.add_axes(
            [
                (1.3 + k * w / 3) / w,
                13 / canvas,
                (w / 3 - 2.6) / w,
                (w / 3 - 2.6) * h / b / canvas,
            ]
        )
        for k in range(3)
    ]
    norm = Normalize(0, upper)
    for k, ax in enumerate(axes):
        if k == 0:
            ax.imshow(image, interpolation="none")
        else:
            # Preserve spot centres and footprint. Dark neutral separates signal from gaps.
            ax.add_patch(
                Rectangle((-0.5, -0.5), b, h, facecolor="#202020", lw=0, zorder=0)
            )
            artist = ax.scatter(
                *xy.T,
                c=v[:, k - 1],
                s=((w / 3 - 2.6) * 72 / 25.4 * diameter / b) ** 2,
                cmap="viridis",
                norm=norm,
                lw=0,
                rasterized=True,
            )
            verify_points(artist, xy)
        ax.set(
            xlim=(-0.5, b - 0.5),
            ylim=(h - 0.5, -0.5),
            aspect="equal",
            title=([j["stain"]] + features)[k],
        )
        ax.set_axis_off()
    fig.colorbar(
        ScalarMappable(norm=norm, cmap="viridis"),
        cax=fig.add_axes([0.37, 10 / canvas, 0.57, 1.8 / canvas]),
        orientation="horizontal",
        label="ln(1 + counts per 10,000)",
    )
    return fig, dict(
        spots=len(rows),
        image_size=[b, h],
        genes=features,
        maximum=upper,
        origin="top left",
    )


def histology(files, j, w):
    a = np.asarray(Image.open(files["image"]).convert("RGB"))
    h, b = a.shape[:2]
    x, y, r, s = j["roi"]
    need(
        all(type(t) == int for t in j["roi"])
        and min(x, y) >= 0
        and min(r, s) > 0
        and x + r <= b
        and y + s <= h,
        "Invalid tissue ROI",
    )
    minimum = float(j.get("min_native_dpi", 300))
    need(np.isfinite(minimum) and minimum > 0, "Check target DPI")
    span = w - 6
    dw = min(span / 2, r * 25.4 / (minimum + 2))
    fw = min(span - dw, b * 25.4 / (minimum + 2))
    need(
        min(fw, dw) >= 12 and dw / r > fw / b,
        "Crop is too small or no larger than overview",
    )
    fh, dh = fw * h / b, dw * s / r
    height = max(fh, dh) + 4
    fig = new_figure(w, height, layout="none")
    left = (w - fw - dw - 2) / 2
    full = fig.add_axes([left / w, (height - fh) / 2 / height, fw / w, fh / height])
    detail = fig.add_axes(
        [(left + fw + 2) / w, (height - dh) / 2 / height, dw / w, dh / height]
    )
    full.imshow(a, interpolation="none")
    full.add_patch(
        Rectangle((x - 0.5, y - 0.5), r, s, fill=False, edgecolor="black", lw=0.8)
    )
    detail.imshow(a[y : y + s, x : x + r], interpolation="none")
    length = None
    if "um_per_pixel" in j:
        um, target = numbers([j["um_per_pixel"], j["bar_um"]])
        length = target / um if um > 0 else -1
        need(
            j.get("calibration_source", "").strip() and 0 < length < 0.7 * r,
            "Check calibration or requested bar",
        )
        detail.plot(
            [0.08 * r, 0.08 * r + length],
            [0.91 * s] * 2,
            color="black",
            lw=1.4,
            solid_capstyle="butt",
        )
        detail.text(
            0.08 * r,
            0.86 * s,
            f"{target:g} μm",
            ha="left",
            va="bottom",
            bbox=dict(fc="white", ec="none", pad=0.5),
        )
    for ax in (full, detail):
        ax.set_axis_off()
    return fig, dict(
        minimum_dpi=minimum,
        pixels=[b, h],
        roi=j["roi"],
        scale_px=length,
        calibration=j.get("calibration_source", "unavailable"),
    )


VIEWS = {
    "survival": survival,
    "flow": flow,
    "markers": markers,
    "spatial": spatial,
    "histology": histology,
}
