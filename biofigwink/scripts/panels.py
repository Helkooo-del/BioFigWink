"""Reusable v2 panels. Regions use physical mm from the top left."""

from dataclasses import dataclass
import numpy as np
from matplotlib import colors as mc
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
from PIL import Image

if __package__:
    from .intent import need
    from .column_scatter import column_scatter
    from .conditions import condition_labels
    from .fluorescence import channel_views
else:
    from intent import need
    from column_scatter import column_scatter
    from conditions import condition_labels
    from fluorescence import channel_views


@dataclass
class Box:
    fig: object
    x: float
    y: float
    w: float
    h: float

    def child(self, x, y, w, h):
        return Box(self.fig, self.x + x, self.y + y, w, h)

    def axis(self, l=0, t=0, r=0, b=0, off=False):
        w, h = self.fig.get_size_inches() * 25.4
        need(
            self.w - l - r > 1 and self.h - t - b > 1,
            "Not enough room for data; reflow panels",
        )
        ax = self.fig.add_axes(
            [
                (self.x + l) / w,
                1 - (self.y + self.h - b) / h,
                (self.w - l - r) / w,
                (self.h - t - b) / h,
            ]
        )
        if off:
            ax.axis("off")
        return ax

    def text(self, x, y, s, ha="center", **kw):
        w, h = self.fig.get_size_inches() * 25.4
        return self.fig.text(
            (self.x + x) / w, 1 - (self.y + y) / h, s, ha=ha, va="center", **kw
        )


def key(ax, labels, colors, n=4, loc=(0.5, 1.02)):
    ax.legend(
        handles=[
            Line2D([], [], ls="", marker="o", ms=4.4, mec="none", color=c, label=t)
            for t, c in zip(labels, colors)
        ],
        loc="lower center",
        ncol=n,
        bbox_to_anchor=loc,
        handlelength=0.8,
        handletextpad=0.32,
        columnspacing=1,
        borderaxespad=0,
    )


def names(j, order):
    if "group_details" in j:
        need(set(j["group_details"]) == set(order), "Provide every condition")
        res = condition_labels(
            [j["group_details"][g] for g in order], compare=j.get("compare", [])
        )
        need(
            all(
                v in j["caption"]
                for row in res["caption_details"]
                for v in row.values()
            ),
            "Include fixed dose/time in the caption",
        )
        return res["labels"]
    mapping = j.get("labels", {})
    need(set(mapping) <= set(order), "Labels must match groups")
    out = [mapping.get(q, q) for q in order]
    need(
        len(set(out)) == len(out) and all(str(x).strip() for x in out),
        "Ambiguous group labels",
    )
    return out


def bar_scale(ax, image, label):
    cb = ax.figure.colorbar(image, cax=ax, orientation="horizontal")
    cb.outline.set_visible(False)
    ax.tick_params(length=1.5, pad=1, labelsize=6)
    cb.set_label(label, fontsize=6.5, labelpad=0.7)


def paired_positions(a, pair, diameter):
    """Resolve local ties horizontally. Keep both measured heights and IDs fixed."""
    a.set_xlim(-0.35, 1.35)
    a.update_datalim(np.c_[np.tile([0, 1], pair.shape[1]), pair.T.ravel()])
    a.autoscale_view(scalex=False)
    a.apply_aspect()
    result = np.zeros(pair.shape)
    dx, dy = np.abs(a.transData.transform((1, 1)) - a.transData.transform((0, 0)))
    gap = (diameter + 0.8) * a.figure.dpi / 72
    for k, arr in enumerate(pair):
        order = np.argsort(arr, kind="stable")
        for ix in np.split(order, np.flatnonzero(np.diff(arr[order]) * dy >= gap) + 1):
            ix = ix[np.argsort(pair[1 - k, ix], kind="stable")]
            step = gap / dx
            need(
                (len(ix) - 1) * step < 0.48,
                "Dense matched points. Use more width or a paired difference view",
            )
            result[k, ix] = k + (np.arange(len(ix)) - (len(ix) - 1) / 2) * step * (
                1 if k == 0 else -1
            )
    return result


def quantitative(box, j, d, order, colors, root):
    goal = j["goal"]
    labels = names(j, order)
    n = len(order)
    y = d["value"]
    group = d.get("group", np.repeat("all", len(y)))
    need(j["unit"] in j["ylabel"], "Include the confirmed unit in ylabel")
    if goal == "grid":
        ticks = np.unique(d["time"])
        need(len(ticks) > 1, "Time series required")
        ids = [
            (k, q)
            for k in order
            for q in sorted(set(d["id"][group == k]), key=lambda x: (len(x), x))
        ]
        col = {v: i for i, (_, v) in enumerate(ids)}
        row = {v: i for i, v in enumerate(ticks)}
        z = np.full((len(ticks), len(ids)), np.nan)
        for t, i, v in zip(d["time"], d["id"], y):
            z[row[t], col[i]] = v
        a = box.axis(15, 10, 32, 5)
        cmap = mc.LinearSegmentedColormap.from_list(
            "amount",
            j.get(
                "_ramp",
                ["#FCF4DE", "#FAC568", "#F17C50", "#BE2C5A", "#601A54", "#26173D"],
            ),
        )
        cmap = cmap.with_extremes(bad="#D6D9DF")
        im = a.pcolormesh(
            np.arange(len(ids) + 1) - 0.5,
            np.arange(len(ticks) + 1) - 0.5,
            np.ma.masked_invalid(z),
            cmap=cmap,
            antialiased=False,
        )
        a.set(xlim=(-0.5, len(ids) - 0.5), ylim=(len(ticks) - 0.5, -0.5))
        a.set(xticks=[], ylabel=j["xlabel"])
        a.set_yticks(range(len(ticks)), [f"{t:g}" for t in ticks])
        a.yaxis.labelpad = 4
        a.tick_params(length=0)
        a.spines[:].set_visible(False)
        start = 0
        for g, c, t in zip(order, colors, labels):
            size = sum(k == g for k, _ in ids)
            a.add_patch(
                Rectangle(
                    (start - 0.5, -1.09), size, 0.38, color=c, lw=0, clip_on=False
                )
            )
            a.text(
                start + (size - 1) / 2, -1.39, t, ha="center", va="bottom", fontsize=6.5
            )
            if start:
                a.axvline(start - 0.5, color="white", lw=1.15)
            start += size
        cb = box.fig.colorbar(im, cax=box.child(box.w - 26, 14, 2.2, box.h - 31).axis())
        cb.outline.set_visible(False)
        cb.ax.tick_params(labelsize=6, pad=1, length=2)
        cb.set_label(j["ylabel"], labelpad=1.5)
        if np.isnan(z).any():
            box.text(box.w - 16, box.h - 9, "Missing", size=6.5)
            box.child(box.w - 28, box.h - 10.5, 3, 3).axis().set(
                xticks=[], yticks=[], facecolor="#D6D9DF"
            )
            box.fig.axes[-1].spines[:].set_visible(False)
        return dict(
            units=len(ids), unobserved=int(np.isnan(z).sum()), observations=len(y)
        )
    rotate = max(map(len, labels)) * 1.3 * n > box.w - 23 and goal not in (
        "course",
        "response",
    )
    a = box.axis(
        15,
        9 if goal in ("response", "course") and n > 1 else 6,
        4,
        19 if rotate else 12,
    )
    a.set_ylabel(j["ylabel"])
    if goal in ("course", "response"):
        x = d["time" if goal == "course" else "dose"]
        a.set_xlabel(j["xlabel"])
        ticks = np.unique(x)
        need(len(ticks) > 1, "Multiple levels required")
        out = {}
        for i, (g, c, name) in enumerate(zip(order, colors, labels)):
            values = [y[(x == v) & (group == g)] for v in ticks]
            means = np.array([v.mean() if len(v) else np.nan for v in values])
            runs = np.split(
                np.arange(len(ticks)),
                np.flatnonzero(np.diff(ticks) > j.get("max_gap", np.inf)) + 1,
            )
            for r, ix in enumerate(runs):
                (line,) = a.plot(
                    ticks[ix],
                    means[ix],
                    marker="os^DvP<>X"[i % 9],
                    mec="none",
                    ms=3.5,
                    lw=1.12,
                    c=c,
                    label=name if not r else "_nolegend_",
                )
                need(
                    np.array_equal(line.get_ydata(), means[ix], equal_nan=True),
                    "Incorrect series",
                )
            out[g] = [
                dict(level=float(t), n=len(v), mean=float(v.mean()) if len(v) else None)
                for t, v in zip(ticks, values)
            ]
        if n > 1:
            a.legend(
                loc="lower center",
                bbox_to_anchor=(0.5, 1.04),
                ncol=min(4, n),
                borderaxespad=0,
                handlelength=1.35,
                columnspacing=1.1,
                handletextpad=0.35,
            )
        if j.get("xticks"):
            a.set_xticks(j["xticks"])
        a.margins(x=0.045, y=0.08)
        return dict(series=out)
    if goal == "paired":
        ids = sorted(set(d["id"]))
        pair = np.array(
            [[y[(d["id"] == k) & (d["condition"] == q)][0] for k in ids] for q in order]
        )
        xx = (
            paired_positions(a, pair, 4)
            if j.get("version") == 3
            else np.broadcast_to([[0], [1]], pair.shape)
        )
        a.plot(xx, pair, lw=0.72, color="#818690", zorder=1)
        for i, c in enumerate(colors):
            a.scatter(xx[i], pair[i], s=16, c=c, lw=0, zorder=2)
        a.set_xlim(-0.35, 1.35)
        out = {"pairs": len(ids), "mean_difference": float(np.mean(pair[1] - pair[0]))}
    elif goal == "summary":
        take = [list(d["group"]).index(k) for k in order]
        v = y[take]
        a.bar(range(n), v, width=0.65, color=colors)
        out = dict(statistic=j["statistic"], supplied=v.tolist())
        if "low" in d:
            lower = d["low"][take]
            upper = d["high"][take]
            need(
                np.all((lower <= v) & (upper >= v)) and j["interval"] in j["caption"],
                "Verify interval bounds and define in caption",
            )
            a.errorbar(
                range(n),
                v,
                yerr=[v - lower, upper - v],
                fmt="none",
                ecolor="black",
                elinewidth=0.7,
                capsize=2,
            )
            out.update(
                interval=j["interval"], lower=lower.tolist(), upper=upper.tolist()
            )
    elif goal == "frequency":
        raise ValueError("Use count panel")
    else:
        series = [y[group == k] for k in order]
        need(
            min(map(len, series)) >= 2,
            "Need two independent values per group for sample SD",
        )
        limits = [v.mean() + i * v.std(ddof=1) for v in series for i in (-1, 1)]
        lo, hi = min(min(limits), min(y)), max(max(limits), max(y))
        margin = 0.1 * (hi - lo) or max(abs(lo) * 0.1, 1)
        a.set(xlim=(-0.5, n - 0.5), ylim=(lo - margin, hi + margin))
        out = {}
        for i, (k, c, v) in enumerate(zip(order, colors, series)):
            out[k] = column_scatter(a, i, v, c, diameter=j.get("diameter", 3.6))
            points = a.collections[-1].get_offsets()
            need(np.array_equal(points[:, 1], v), "Individual values changed")
    a.set_xticks(
        range(n),
        labels,
        rotation=38 if rotate else 0,
        ha="right" if rotate else "center",
    )
    if j.get("xlabel"):
        a.set_xlabel(j["xlabel"])
    return out


def frequency(box, j, d, order, colors, root):
    n, positive = d["parent"], d["count"]
    need(
        len(set(d["sample"])) == len(n)
        and np.all(
            (n > 0)
            & (positive >= 0)
            & (positive <= n)
            & (n % 1 == 0)
            & (positive % 1 == 0)
        ),
        "Invalid parent counts or sample IDs",
    )
    a = box.axis(15, 6, 3, 12)
    a.bar(d["sample"], 100 * positive / n, width=0.63, color=colors[0])
    a.set(ylim=(0, 100), ylabel=j["ylabel"])
    return dict(parent=n.tolist(), positive=positive.tolist(), gate="not reconstructed")


def profiles(box, j, d, order, colors, root):
    channels = j["channels"]
    rows = j["fields"]
    n = len(rows)
    m = len(channels)
    need(2 <= m <= 3 and n > 0, "Need registered fields and 2–3 channels")
    need(len({q["label"] for q in channels}) == m, "Duplicate channel")
    names = [r["sample"] for r in rows]
    labels = [r["condition"] for r in rows]
    need(len(set(zip(names, labels))) == n, "Resolve field and treatment identities")
    summary = {}
    start = max(22, 2.0 * max(map(len, names + labels)) + 4)
    with_profile = j.get("profile", False)
    gap = 1.2
    side = (box.w - start - (47 if with_profile else 0) - gap * m) / (m + 1)
    height = (box.h - 10 - gap * (n - 1)) / n
    need(side > 12 and height > 10, "Use a wider field layout")
    curves = []
    axes = []
    maxval = 0
    for i, row in enumerate(rows):
        y = 8 + (height + gap) * i
        box.text(
            start - 2, y + height / 2 - 2.1, names[i], ha="right", size=7, weight="bold"
        )
        box.text(start - 2, y + height / 2 + 2.3, labels[i], ha="right", size=6.6)
        need(len(row["planes"]) == m, "Incomplete channel set")
        raw = []
        scaled = []
        source_shape = None
        for k, ch in zip(row["planes"], channels):
            arr = np.asarray(Image.open(root / j["files"][k]))
            need(
                arr.ndim == 2
                and np.isfinite(arr).all()
                and (source_shape is None or arr.shape == source_shape),
                "Check raw planes",
            )
            source_shape = arr.shape
            left, top, w, h = row.get(
                "roi", j.get("roi", [0, 0, arr.shape[1], arr.shape[0]])
            )
            need(
                0 <= left < left + w <= arr.shape[1]
                and 0 <= top < top + h <= arr.shape[0],
                "ROI outside source",
            )
            need(
                w == j["roi"][2] and h == j["roi"][3],
                "Matched fields require common window dimensions",
            )
            raw.append(arr[top : top + h, left : left + w].astype(float))
            lo, hi = ch["range"]
            need(hi > lo, "Invalid channel window")
            scaled.append(np.clip((raw[-1] - lo) / (hi - lo), 0, 1))
        need(
            max(w / side, h / height) * 25.4 >= 300,
            "Use a larger source ROI or smaller printed field",
        )
        singles, merge = channel_views(scaled, [c["color"] for c in channels])
        for r, (a, name) in enumerate(
            zip([*singles, merge], [c["label"] for c in channels] + ["Merge"])
        ):
            x = start + r * (side + gap)
            ax = box.child(x, y, side, height).axis(off=True)
            ax.imshow(a, interpolation="none")
            if not i:
                box.text(x + side / 2, 4, name, fontsize=7.5)
        if with_profile:
            path = box.child(box.w - 47, y, 47, height)
            ax = path.axis(10, 1.7, 2, 8.3 if i == n - 1 else 2)
            if not i:
                box.text(box.w - 20, 4, "Mean intensity (a.u.)", size=7)
            vals = []
            for a, c in zip(raw, channels):
                curve = a.mean(axis=0)
                vals.append(curve.tolist())
                maxval = max(maxval, float(curve.max()))
                ax.plot(np.arange(w), curve, lw=0.65, color=c.get("line", c["color"]))
            if i == n - 1:
                ax.set_xlabel("Position (px)", fontsize=6.5, labelpad=1.8)
            else:
                ax.tick_params(labelbottom=False)
            ax.tick_params(labelsize=6, pad=1.5, length=2)
            ax.locator_params(axis="y", nbins=3)
            ax.set_xlim(0, w - 1)
            axes.append(ax)
            curves.append(vals)
        summary[str(i)] = dict(
            sample=names[i],
            condition=labels[i],
            roi=[left, top, w, h],
            planes=row["planes"],
        )
    for ax in axes:
        ax.set_ylim(0, maxval * 1.07 or 1)
    return dict(fields=summary, windows=channels, raw_column_means=curves)


def lanes(box, j, d, order, colors, root):
    im = np.asarray(Image.open(root / j["files"][j["image"]]))
    l, t, r, b = j["crop"]
    xs = np.array([q["x"] for q in j["lanes"]])
    need(
        0 <= l < r <= im.shape[1]
        and 0 <= t < b <= im.shape[0]
        and len(xs) > 0
        and np.all((xs >= l) & (xs < r))
        and np.all(np.diff(xs) > 0)
        and not j.get("splices"),
        "Require contiguous crop with ordered source lane centers",
    )
    need(
        max((r - l) / (box.w - 17), (b - t) / (box.h - 22)) * 25.4 >= 300,
        "Increase crop resolution or reduce blot size",
    )
    a = box.axis(14, 8, 3, 14)
    a.imshow(
        im[t:b, l:r],
        interpolation="none",
        cmap="gray",
        vmin=0,
        vmax=255 if im.dtype == np.uint8 else np.iinfo(im.dtype).max,
    )
    for spine in a.spines.values():
        spine.set(visible=True, linewidth=0.65)
    a.set_title(j["target"])
    a.set_xticks(xs - l, [q["label"] for q in j["lanes"]])
    a.tick_params(length=0)
    marks = j.get("kda", [])
    need(all(t <= y < b for mass, y in marks), "Marker outside crop")
    a.set_yticks(
        [y - t for mass, y in marks], [str(mass) + " kDa" for mass, y in marks]
    )
    return dict(crop=j["crop"], lane_centers=xs.tolist(), target=j["target"], kda=marks)


def embedding(box, j, d, order, colors, root):
    goal = j["goal"]
    labels = names(j, order)
    genes = j.get("features", [])
    if goal == "markers":
        need(len(genes) >= 1, "Specify markers")
        mean = []
        fr = []
        for g in order:
            ix = d["group"] == g
            mean.append([float(d[k][ix].mean()) for k in genes])
            fr.append([float(np.mean(d[k][ix] > j["detected_above"])) for k in genes])
        a = box.axis(14, 6, 30, 15)
        cap = min(
            9,
            (box.w - 44) * 2.83 / len(genes) * 0.82,
            (box.h - 21) * 2.83 / len(order) * 0.84,
        )
        need(cap >= 3, "Split dense marker panel or increase size")
        x, y = np.meshgrid(np.arange(len(genes)), np.arange(len(order)))
        im = a.scatter(
            x,
            y,
            c=np.array(mean),
            s=cap**2 * np.array(fr),
            cmap=mc.LinearSegmentedColormap.from_list(
                "mean", j.get("ramp", ["#F0D9C6", "#EA7758", "#B81F51", "#580743"])
            ),
            lw=0,
        )
        pitch = (box.w - 44) / len(genes)
        angle = next(
            (
                angle
                for angle in (52, 62, 72, 78, 82)
                if max(map(len, genes)) * 1.38 * np.cos(np.radians(angle)) + 2.6 < pitch
            ),
            84,
        )
        a.set_xticks(
            range(len(genes)), genes, rotation=angle, ha="right", fontstyle="italic"
        )
        a.set_yticks(range(len(order)), labels)
        a.set(xlim=(-0.6, len(genes) - 0.4), ylim=(len(order) - 0.4, -0.6))
        a.spines[:].set_visible(False)
        a.tick_params(length=0)
        bx = box.w - 23
        box.text(bx + 7, box.h * 0.19, "Mean", size=6.7)
        bar_scale(
            box.child(bx - 3, box.h * 0.25, 20, 1.7).axis(),
            im,
            j.get("scale_label", j["unit"]),
        )
        box.text(bx + 7, box.h * 0.63, "Detected", size=6.7)
        leg = box.child(bx - 4, box.h * 0.67, 22, 10).axis(off=True)
        leg.set(xlim=(-0.5, 2.5), ylim=(0, 1))
        leg.scatter(
            range(3),
            [0.68] * 3,
            s=np.array([0.1, 0.5, 0.9]) * cap**2,
            lw=0,
            color="#41434A",
        )
        for i, p in enumerate([10, 50, 90]):
            leg.text(i, 0.1, str(p) + "%", ha="center", va="center", fontsize=6)
        return dict(
            group_order=order,
            features=genes,
            means=mean,
            fraction=fr,
            denominator=[int(sum(d["group"] == g)) for g in order],
        )
    xy = np.stack([d["x"], d["y"]], axis=1)
    ids = d["id"]
    lo = xy.min(0)
    hi = xy.max(0)
    pad = (hi - lo) * 0.037
    need(np.all(pad > 0), "Degenerate embedding")

    def mapax(b):
        a = b.axis(off=True)
        a.set(
            xlim=(lo[0] - pad[0], hi[0] + pad[0]),
            ylim=(lo[1] - pad[1], hi[1] + pad[1]),
            aspect="equal",
        )
        return a

    sort = np.argsort(ids)
    idx = np.random.default_rng(31).permutation(sort)
    color_map = dict(zip(order, colors))
    rgb = np.array([color_map[g] for g in d["group"]])
    size = np.clip(2.1 * box.w / np.sqrt(len(ids)), 0.27, 5.5)

    meta = dict(n=len(ids), groups={g: int(sum(d["group"] == g)) for g in order})
    if goal == "identity":
        a = mapax(box.child(1, 4, box.w - 2, box.h - 17))
        main = a.scatter(*xy[idx].T, c=rgb[idx], s=size, lw=0, rasterized=True)
        cols = min(
            len(order),
            max(1, int((box.w - 6) // max(9, max(map(len, labels)) * 1.4 + 5))),
        )
        need(len(order) <= cols * 3, "Widen identity panel or shorten group keys")
        a.legend(
            handles=[
                Line2D([], [], ls="", marker="o", ms=4.5, mec="none", color=c, label=t)
                for t, c in zip(labels, colors)
            ],
            loc="upper center",
            ncol=cols,
            bbox_to_anchor=(0.5, -0.028),
            handlelength=0.8,
            handletextpad=0.35,
            columnspacing=1,
            borderaxespad=0,
        )
        need(np.array_equal(main.get_offsets(), xy[idx]), "Identity point drift")
        return dict(**meta, _identity=(main, ids[idx]))
    cols = int(np.ceil(len(genes) / 2)) if len(genes) > 2 else len(genes)
    rows = int(np.ceil(len(genes) / cols))
    w = box.w / cols
    h = (box.h - 13) / rows
    need(w >= 19 and h > 19, "Split dense expression panel")
    feat = {}
    unit = j["unit"]
    limits = j["limits"]
    cmap = mc.LinearSegmentedColormap.from_list(
        "signal", j.get("ramp", ["#D7DBE1", "#A9A4F4", "#6956D7", "#4714A0", "#230341"])
    )
    for k, g in enumerate(genes):
        b = box.child(k % cols * w, k // cols * h, w, h)
        b.text(w / 2, 3.3, g, fontstyle="italic", fontsize=7.5)
        ax = mapax(b.child(1, 6, w - 2, h - 6))
        ix = np.lexsort((ids, d[g]))
        im = ax.scatter(
            *xy[ix].T,
            c=d[g][ix],
            s=max(0.16, size * 0.5),
            cmap=cmap,
            vmin=limits[0],
            vmax=limits[1],
            lw=0,
            rasterized=True,
        )
        feat[g] = (im, ids[ix], d[g])
    bar_scale(
        box.child(box.w * 0.29, box.h - 10.5, box.w * 0.42, 1.45).axis(), im, unit
    )
    return dict(**meta, features=genes, scale=limits, _features=feat)
