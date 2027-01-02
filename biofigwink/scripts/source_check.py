"""Independent reconstruction from the immutable table and post-render objects."""

import numpy as np
import pandas as pd
from statistics import mean, median, stdev
from math import sqrt

if __package__:
    from .study_contract import need, read
else:
    from study_contract import need, read


def same(a, b, what="Values"):
    x = np.asarray(a, dtype=float)
    y = np.asarray(b, dtype=float)
    need(
        x.shape == y.shape and np.allclose(x, y, rtol=1e-8, atol=1e-9, equal_nan=True),
        f"{what} differ from source",
    )


def summary(data, med=False):
    vals = list(map(float, data))
    if med:
        return median(vals), min(vals), max(vals)
    y = mean(vals)
    return y, y - stdev(vals), y + stdev(vals)


def native(job, d, a):
    """Compare every keyed record. Paper order and artist order may differ."""
    k, v, o = job["family"], job["view"], job["data"]
    actual = pd.DataFrame(a["records"])
    expect = []
    counts = {}

    def verify(source, obs, key, measures, tag="records"):
        target = pd.DataFrame(source)
        need(
            set(key + measures) <= set(obs) and len(obs) == len(target) > 0,
            tag + " has missing fields or rows",
        )
        for entry in (target, obs):
            for field in key:
                if field in ("x", "threshold"):
                    try:
                        entry[field] = pd.to_numeric(entry[field]).round(12)
                    except ValueError:
                        pass
                else:
                    entry[field] = entry[field].astype(str)
            need(not entry.duplicated(key).any(), tag + " has duplicate keys")
        joint = target.merge(
            obs, on=key, suffixes=("_src", "_out"), validate="one_to_one"
        )
        need(len(joint) == len(target), tag + " has incorrect identities")
        for field in measures:
            e, t = joint[field + "_src"], joint[field + "_out"]
            if field == "state":
                need(e.equals(t), "Incorrect threshold membership or direction")
            else:
                same(e, t, tag + "." + field)
        counts[tag] = len(joint)

    x, y = o.get("x"), o.get("y")
    group = o.get("group")
    ids = (
        d[o["id"]].astype(str)
        if o.get("id")
        else pd.Series(np.arange(1, len(d) + 1)).astype(str)
    )
    gs = d[group].astype(str) if group else pd.Series(["All"] * len(d))
    if k == "column":
        for g, b in d.groupby(gs):
            mid, lo, hi = summary(b[y], v == "median_range")
            expect.append(dict(group=g, n=len(b), y=mid, low=lo, high=hi))
        verify(expect, actual, ["group"], ["n", "y", "low", "high"])
        pts = pd.DataFrame(a["points"])
        verify(
            pd.DataFrame(dict(group=gs, id=ids, y=d[y].astype(float))),
            pts,
            ["group", "id"],
            ["y"],
            "points",
        )
        order = list(map(str, a["groups"]))
        need(
            (
                abs(pts.x - pts.group.astype(str).map(lambda g: order.index(g) + 1))
                < 0.5
            ).all(),
            "Crossed category boundary",
        )
    elif k == "paired":
        before = d[x].astype(float)
        after = d[y].astype(float)
        verify(
            pd.DataFrame(dict(id=ids, x=before, y=after, delta=after - before)),
            actual,
            ["id"],
            ["x", "y", "delta"],
        )
    elif k in ("grouped", "trajectory", "dose"):
        try:
            xx = pd.to_numeric(d[x])
        except ValueError:
            xx = d[x].astype(str)
        yy = d[y].astype(float)
        if v == "contrast":
            g, h = map(str, o.get("order", sorted(gs.unique())))
            for z, b in d.groupby(xx):
                u, t = [
                    b.loc[gs.loc[b.index] == name, y].astype(float) for name in (g, h)
                ]
                expect.append(dict(x=z, n1=len(u), n2=len(t), y=mean(t) - mean(u)))
            verify(expect, actual, ["x"], ["n1", "n2", "y"])
        elif v in ("bars", "interaction", "response", "mean"):
            for (g, z), b in d.groupby([gs, xx]):
                mid, lo, hi = summary(b[y])
                expect.append(dict(group=g, x=z, n=len(b), y=mid, low=lo, high=hi))
            verify(
                expect,
                actual,
                ["group", "x"],
                ["n", "y"] + ([] if v == "interaction" else ["low", "high"]),
            )
        else:
            if v == "delta":
                baseline = yy[xx == xx.min()]
                need(len(baseline) == ids.nunique(), "Incomplete baseline")
                yy = yy - ids.map(dict(zip(ids[baseline.index], baseline)))
            verify(
                pd.DataFrame(dict(group=gs, id=ids, x=xx, y=yy)),
                actual,
                ["group", "id", "x"],
                ["y"],
            )
        if k in ("dose", "trajectory"):
            levels = o.get("visits", sorted(xx.unique()))
            units = ["group"] + (["id"] if "id" in actual else [])
            for _, b in actual.sort_values("x").groupby(units):
                delta = np.diff([levels.index(z) for z in b.x])
                need(
                    np.array_equal(delta != 1, np.diff(b["segment"].to_numpy()) != 0),
                    "Line crosses a missing visit or breaks within a series",
                )
    elif k in ("identity", "feature"):
        expect = pd.DataFrame(
            dict(id=ids, group=gs, x=d[x].astype(float), y=d[y].astype(float))
        )
        if k == "feature":
            expect["value"] = d[o["features"][0]].astype(float)
        verify(
            expect,
            actual,
            ["id", "group"],
            ["x", "y"] + (["value"] if k == "feature" else []),
        )
    elif k == "composition":
        donors = d[o["donor"]] if o.get("donor") else pd.Series(["All"] * len(d))
        for donor, b in d.groupby(donors):
            for g in gs.unique():
                n = int((gs[b.index] == g).sum())
                expect.append(
                    dict(
                        donor=donor,
                        group=g,
                        n=n,
                        total=len(b),
                        y=100 * n / len(b) if v == "share" else n,
                    )
                )
        verify(expect, actual, ["donor", "group"], ["n", "total", "y"])
    elif k == "markers":
        for g, b in d.groupby(gs):
            for c in o["features"]:
                values = b[c].to_numpy(float)
                expect.append(
                    dict(
                        group=g,
                        feature=c,
                        n=len(b),
                        mean=mean(values),
                        fraction=np.count_nonzero(values > 0) / len(b),
                    )
                )
        verify(expect, actual, ["group", "feature"], ["n", "mean", "fraction"])
        area = actual["size"].to_numpy(float) ** 2
        same(
            area / (area.max() or 1),
            actual.fraction / (actual.fraction.max() or 1),
            "Dot area",
        )
    elif k == "cluster":
        mat = np.log2(1 + d.iloc[:, 1:].to_numpy(float))
        z = (mat - mat.mean(axis=1, keepdims=True)) / mat.std(axis=1, keepdims=True)
        for i, row in enumerate(z):
            for h, val in enumerate(row):
                expect.append(dict(id=d.iloc[i, 0], sample=d.columns[h + 1], y=val))
        verify(expect, actual, ["id", "sample"], ["y"])
        for key, index in [("id", "row"), ("sample", "column")]:
            sizes = actual.groupby(key)[index].nunique()
            need(
                sizes.eq(1).all()
                and set(actual[index]) == set(range(1, len(sizes) + 1)),
                "Inconsistent heatmap order",
            )
        if v == "rows":
            need(
                actual.sort_values("column")["sample"].unique().tolist()
                == list(d.columns[1:]),
                "Unexpected column reordering",
            )
    elif k == "volcano":
        q = pd.to_numeric(d.padj, errors="coerce")
        fc = pd.to_numeric(d.log2FoldChange, errors="coerce")
        ok = (q > 0) & (q <= 1) & np.isfinite(fc)
        mask = (q.le(o["alpha"]) if o.get("alpha_inclusive") else q.lt(o["alpha"])) & (
            fc.abs().ge(o["effect"])
            if o.get("effect_inclusive", True)
            else fc.abs().gt(o["effect"])
        )
        verify(
            pd.DataFrame(
                dict(
                    id=d.id,
                    x=fc,
                    y=-np.log10(q),
                    state=np.where(mask, np.where(fc > 0, "up", "down"), "other"),
                )
            )[ok],
            actual,
            ["id"],
            ["x", "y", "state"],
        )
    elif k == "forest":
        for g, b in d.groupby("group"):
            n = len(b)
            event = int(b.y.astype(float).sum())
            z = 1.96
            center = (event + 0.5 * z * z) / (n + z * z)
            margin = z * sqrt(event * (n - event) / n + z * z / 4) / (n + z * z)
            expect.append(
                dict(
                    group=g,
                    n=n,
                    event=event,
                    y=event / n,
                    low=center - margin,
                    high=center + margin,
                )
            )
        verify(expect, actual, ["group"], ["event", "n", "low", "high", "y"])
    elif k == "roc":
        target = d.y.astype(float) == float(o.get("positive", 1))
        scores = d.score.astype(float)
        expect.append(dict(threshold=None, x=0, y=0))
        for t in sorted(
            scores.unique(), reverse=o.get("direction", "higher") == "higher"
        ):
            sel = (
                scores >= t if o.get("direction", "higher") == "higher" else scores <= t
            )
            expect.append(
                dict(threshold=t, x=sel[~target].mean(), y=sel[target].mean())
            )
        verify(expect, actual, ["threshold"], ["x", "y"])
        same(actual[["x", "y"]], pd.DataFrame(expect)[["x", "y"]], "ROC direction")
    elif k == "survival":
        risk = []
        for g, b in d.groupby("arm"):
            tm = b.days.astype(float)
            status = b.event.astype(float)
            surv = 1.0
            for t in sorted(tm.unique()):
                n = int((tm >= t).sum())
                events = int(status[tm == t].sum())
                surv *= 1 - events / n
                expect.append(
                    dict(
                        group=g,
                        x=t,
                        n=n,
                        event=events,
                        censor=int((tm == t).sum()) - events,
                        y=surv,
                    )
                )
            if v == "risk":
                ticks = sorted(set(row["x"] for row in a["risk"]))
                need(len(ticks) > 1 and ticks[0] == 0, "Missing risk time")
                if o.get("ticks"):
                    same(ticks, o["ticks"], "Risk visits")
                for t in ticks:
                    risk.append(dict(group=g, x=t, n=int((tm >= t).sum())))
        verify(expect, actual, ["group", "x"], ["n", "event", "censor", "y"])
        if v == "risk":
            verify(risk, pd.DataFrame(a["risk"]), ["group", "x"], ["n"], "risk")
    else:
        raise ValueError("No source audit for this R representation")
    return counts


def artists(fig, j, m, files):
    """Audit actual Matplotlib marks, independently of renderer summaries."""
    from matplotlib.container import ErrorbarContainer
    from matplotlib.text import Text
    from PIL import Image

    k, v, o = j["family"], j["view"], j["data"]
    axes = fig.axes
    a = axes[0]
    tags = {t.get_text().strip() for t in fig.findobj(Text) if t.get_visible()}
    checks = []
    if "table" in files:
        d = read(files["table"], o)
        need(m["n"] == len(d), "Changed measurement count")
        checks.append("rows")
    if k in ("trajectory", "dose") and v != "matrix":
        visits = np.asarray(o.get("visits", sorted(d[o["x"]].unique())), float)
        groups = o["order"] if o.get("group") else ["All"]
        need(len(m["series"]) == len(groups), "Unrepresented strata")
        means = v in ("mean", "response")
        lines = [
            bar
            for axis in axes
            for bar in axis.containers
            if isinstance(bar, ErrorbarContainer)
        ]
        unit_lines = {
            stroke.get_gid(): stroke
            for axis in axes
            for stroke in axis.lines
            if str(stroke.get_gid()).startswith("series-")
        }
        need(
            len(unit_lines) == (len(groups) if means else d[o["id"]].nunique()),
            "Incomplete series",
        )
        if means:
            need(len(lines) == len(groups), "Number of summaries differs from source")
        for n, g in enumerate(groups):
            sub = d.loc[d[o["group"]].astype(str) == g] if o.get("group") else d
            if o.get("group"):
                need(
                    g in tags or o.get("group_label", o["group"]) + " " + g in tags,
                    "Missing group label",
                )
            strata = {z: b[o["y"]].tolist() for z, b in sub.groupby(o["x"])}
            need(
                m["series"][n]["group"] == g
                and m["series"][n]["observed"]
                == [len(strata.get(q, [])) for q in visits],
                "Incorrect denominators",
            )
            if means:
                line, _, bars = lines[n].lines
                need(
                    line.get_visible() and len(bars) and bars[0].get_visible(),
                    "Hidden trend or error bars",
                )
                same(visits, line.get_xdata(), "Visit spacing")
                target = [
                    summary(strata[t]) if t in strata else (np.nan,) * 3 for t in visits
                ]
                same([p[0] for p in target], line.get_ydata(), "Grouped means")
                seg = bars[0].get_segments()
                need(len(seg) == len(visits), "Missing intervals")
                for t, triplet, path in zip(visits, target, seg):
                    if t not in strata:
                        need(len(path) == 0, "Imaginary observation")
                    else:
                        same(path, [[t, triplet[1]], [t, triplet[2]]], "SD endpoints")
            else:
                for h, (_, b) in enumerate(sub.groupby(o["id"], sort=True)):
                    line = unit_lines[f"series-{n}-{h}"]
                    lookup = dict(zip(b[o["x"]], b[o["y"]]))
                    yy = np.array([lookup.get(t, np.nan) for t in visits])
                    if v == "delta":
                        yy = yy - yy[0]
                    if v == "increment":
                        yy = np.diff(yy)
                    same(
                        visits[1:] if v == "increment" else visits,
                        line.get_xdata(),
                        "Individual visits",
                    )
                    same(yy, line.get_ydata(), "Individual path with gaps")
        checks += [
            "group coverage",
            "observed n by time",
            "time spacing",
            "mean and sample SD" if means else "ID and gap mapping",
        ]
    if k == "column":
        for i, g in enumerate(o["order"]):
            b = d.loc[d[o["group"]].astype(str) == g, o["y"]]
            eff, low, high = summary(b, v == "median_range")
            stem, caps, dots = a.collections[3 * i : 3 * i + 3]
            need(g in tags and dots.get_visible(), "Missing observations or label")
            same(stem.get_segments()[0], [[i, low], [i, high]], "Interval")
            same(
                [p[0, 1] for p in caps.get_segments()],
                [low, eff, high],
                "Summary and caps",
            )
            points = dots.get_offsets()
            same(sorted(points[:, 1]), sorted(b), "Individual observations")
            need((np.abs(points[:, 0] - i) < 0.5).all(), "Incorrect unit placement")
        checks += ["per-group observations", "summary endpoints"]
    if k == "paired":
        diff = d[o["y"]] - d[o["x"]]
        if v == "slope":
            same(
                [line.get_ydata() for line in a.lines],
                d[[o["x"], o["y"]]],
                "Pair identity",
            )
        elif v == "difference":
            same(sorted(diff), [b.get_height() for b in a.patches], "Change direction")
        same(diff, m["delta"], "Differences")
        checks.append("pair deltas")
    if k == "grouped":
        order = o["order"]
        levels = sorted(d[o["x"]].unique())
        rows = []
        for g in order:
            b = d[d[o["group"]].astype(str) == g]
            rows.append([mean(b[b[o["x"]] == z][o["y"]].astype(float)) for z in levels])
        if v == "interaction":
            same(rows, [line.get_ydata() for line in a.lines], "Interactions")
            for line in a.lines:
                same(levels, line.get_xdata(), "Factor levels")
        elif v == "bars":
            same(np.ravel(rows), [b.get_height() for b in a.patches], "Factor means")
        else:
            same(
                np.subtract(rows[1], rows[0]),
                [b.get_height() for b in a.patches],
                "Contrast direction",
            )
        checks.append("factor levels and means")
    if j.get("_v4", {}).get("visual") is not None:
        if k == "calibration" and v in ("reliability", "error"):
            x = d.score.to_numpy(float)
            y = d.y.to_numpy(float)
            seen = np.zeros(len(d), int)
            expected = []
            for b in m["risk_bins"]:
                mask = (x >= b["low"]) & (x <= b["high"])
                seen += mask
                need(int(sum(mask)) == b["n"] > 0, "Risk bin denominator changed")
                expected.append([mean(x[mask]), mean(y[mask])])
            need((seen == 1).all(), "Tied predictions split across bins")
            if v == "reliability":
                same(a.lines[1].get_xydata(), expected, "Calibration coordinates")
                same(a.get_xlim(), a.get_ylim(), "Equal risk scales")
                low, high = a.get_xlim()
                need(low <= np.min(expected) and high >= np.max(expected), "Hidden bin")
            else:
                same(
                    [p.get_height() for p in a.patches],
                    [y - x for x, y in expected],
                    "Signed calibration error",
                )
            checks.append("tied scores, risk denominators and estimates")
        if k == "coexpression" and v == "joint":
            u, w = o["features"]
            state = (d[u] > 0).to_numpy(int) + 2 * (d[w] > 0).to_numpy(int)
            arts = {c.get_gid(): c for c in a.collections}
            for i in range(4):
                same(
                    arts[f"state-{i}"].get_offsets(),
                    d.loc[state == i, [o["x"], o["y"]]],
                    "Joint state registration",
                )
            checks.append("registered locations of all four detection states")
        if k == "cluster":
            order = m["matrix_order"]
            ids = [order["original_ids"][z] for z in order["rows"]]
            samples = [m["samples"][z] for z in order["columns"]]
            need(
                sorted(ids) == sorted(d.id.astype(str))
                and sorted(samples) == sorted(d.columns[1:]),
                "Incomplete matrix keys",
            )
            x = d.set_index(d.id.astype(str)).loc[ids, samples].astype(float)
            mat = np.log2(x + 1)
            if v != "raw":
                mat = mat.sub(mat.mean(axis=1), axis=0).div(
                    mat.std(axis=1, ddof=0), axis=0
                )
            same(a.collections[0].get_array(), mat, "Reordered feature matrix")
            checks.append("row and sample identity, transformed matrix values")
        if k == "geometry" and v in ("step", "bend"):
            marks = a.collections[0].get_offsets()
            segs = [
                s
                for c in a.collections
                if c.get_gid() == "adjacent-observations"
                for s in c.get_segments()
            ]
            same(
                segs,
                [[x, y] for x, y in zip(marks, marks[1:]) if y[0] == x[0] + 1],
                "Missing sequence boundaries",
            )
            checks.append("no connection over gaps")
        if k == "association" and v in ("scatter", "rank"):
            subsets = [d]
            if o.get("group") and "separate" in j["constraints"]["requested"]:
                subsets = [d[d[o["group"]].astype(str) == g] for g in o["order"]]
            need(len(a.collections) == len(subsets), "Incorrect number of groups")
            for artist, sub in zip(a.collections, subsets):
                vals = sub[[o["x"], o["y"]]].astype(float)
                same(
                    artist.get_offsets(),
                    vals.rank() if v == "rank" else vals,
                    "Association coordinates",
                )
            checks.append("paired coordinates and rank populations")
    if k == "association" and v == "conditional":
        bins = m["bins"]
        x = d[o["x"]].to_numpy()
        idx = np.searchsorted(bins["edges"][1:-1], x, side="right")
        need(sum(bins["n"]) == len(d), "Incomplete bins")
        same(
            a.lines[0].get_ydata(),
            [median(d.loc[idx == i, o["y"]]) for i in sorted(set(idx))],
            "Conditional medians",
        )
        checks.append("bin membership and medians")
    if k == "markers" and v == "dots":
        points = a.collections[0]
        values = []
        fractions = []
        for g in o["order"]:
            sub = d.loc[d[o["group"]].astype(str) == g]
            for gene in o["features"]:
                values.append(mean(sub[gene].astype(float)))
                fractions.append(np.count_nonzero(sub[gene].values > 0) / len(sub))
        same(points.get_array(), values, "Expression including zeros")
        area = points.get_sizes()
        need(max(fractions) > 0 and max(area) > 0, "No detected expression")
        same(area / max(area), np.asarray(fractions) / max(fractions), "Marker area")
        need(
            {"Cells expressing (%)", "Mean " + o["ylabel"]} <= tags,
            "Unlabelled marker key",
        )
        checks += ["detection denominator", "area", "mean and layer"]
    if k in ("identity", "feature"):
        need(
            {o.get("embedding", "UMAP") + i for i in (" 1", " 2")} <= tags,
            "Missing embedding axis labels",
        )
        if v == "classes":
            need(len(a.collections) == len(o["order"]), "Missing class")
            for g, art in zip(o["order"], a.collections):
                same(
                    art.get_offsets(),
                    d.loc[d[o["group"]].astype(str) == g, [o["x"], o["y"]]],
                    "Class coordinates",
                )
            checks.append("cell class coordinates")
        elif v in ("signal", "paired_maps"):
            for index, ax in enumerate(axes[: 2 if v == "paired_maps" else 1]):
                gene = o["features"][index]
                obs = ax.collections[0]
                data = np.c_[obs.get_offsets(), obs.get_array()]
                src = d[[o["x"], o["y"], gene]].to_numpy(float)
                same(
                    data[np.lexsort(data.T)],
                    src[np.lexsort(src.T)],
                    "Embedding and expression",
                )
            checks.append("embedding and expression")
    if k == "composition" and v in ("counts", "share"):
        grouped = d[o["group"]].astype(str)
        donors = (
            d[o["donor"]].astype(str) if o.get("donor") else pd.Series(["All"] * len(d))
        )
        heights = []
        for g in o["order"]:
            for key in sorted(set(donors)):
                sub = grouped[donors == key]
                n = (sub == g).sum()
                heights.append(n * 100 / len(sub) if v == "share" else n)
        same(
            heights,
            [
                b.get_width() if not o.get("donor") and v == "share" else b.get_height()
                for b in a.patches
            ],
            "Composition denominator",
        )
        checks.append("class denominators")
    if k == "volcano" and v == "effect":
        b = d[["pvalue", "padj", "baseMean", "log2FoldChange"]].dropna()
        keep = (
            b.padj.le(o["alpha"]) if o.get("alpha_inclusive") else b.padj.lt(o["alpha"])
        ) & (
            b.log2FoldChange.abs().ge(o["effect"])
            if o.get("effect_inclusive", True)
            else b.log2FoldChange.abs().gt(o["effect"])
        )
        need(m["highlighted"] == int(keep.sum()), "Wrong dual threshold")
        xy = np.array(a.collections[0].get_offsets())
        expected = np.c_[b.log2FoldChange, -np.log10(b.padj)]
        same(
            expected[np.lexsort(expected.T)],
            xy[np.lexsort(xy.T)],
            "Effect and significance",
        )
        checks.append("both thresholds and coordinates")
    if k == "survival":
        need(len(a.lines) == len(o["order"]), "Missing study arm")
        for line, g in zip(a.lines, o["order"]):
            b = d[d.arm.astype(str) == g]
            need(g in tags, "Missing arm key")
            y = 0 if v == "hazard" else 1
            values = [0 if v in ("loss", "hazard") else 1]
            times = sorted(set(b.days))
            for t in times:
                hazard = b.loc[b.days == t, "event"].sum() / (b.days >= t).sum()
                y = y + hazard if v == "hazard" else y * (1 - hazard)
                values.append(1 - y if v == "loss" else y)
            same([0] + times, line.get_xdata(), "Event times")
            same(values, line.get_ydata(), "Survival function")
        checks.append("risk sets and survival")
    if k == "roc" and v == "curve":
        truth = d.y.to_numpy() == o.get("positive", 1)
        p = d.score.to_numpy()
        path = a.lines[-1].get_xydata()
        thresholds = sorted(set(p), reverse=o.get("direction", "higher") == "higher")
        same(path[0], [0, 0], "ROC origin")
        need(len(path) == len(thresholds) + 1, "Incomplete threshold sweep")
        # Independent sum of pairwise wins including half-credit for ties.
        neg = np.sort(p[~truth])
        auc = np.mean(
            np.searchsorted(neg, p[truth], "left")
            + np.searchsorted(neg, p[truth], "right")
        ) / (2 * len(neg))
        if o.get("direction") == "lower":
            auc = 1 - auc
        same(
            auc,
            np.dot(np.diff(path[:, 0]), (path[:-1, 1] + path[1:, 1]) / 2),
            "ROC direction and ties",
        )
        checks.append("positive direction and ties")
    if k == "forest" and v == "wilson":
        for g, dots, interval in zip(
            d.group.unique(), a.collections[1::2], a.collections[::2]
        ):
            z = d.loc[d.group == g, "y"]
            n = len(z)
            p = z.mean()
            h = 1.96**2 / n
            mid = (p + 0.5 * h) / (1 + h)
            span = 1.96 * sqrt((p * (1 - p) + 0.25 * h) / n) / (1 + h)
            same([p], dots.get_offsets()[:, 0], "Proportion")
            same(
                [mid - span, mid + span],
                interval.get_segments()[0][:, 0],
                "Wilson interval",
            )
        checks.append("binomial intervals")
    if k in ("cytometry", "channel"):
        with np.load(files["events"], allow_pickle=False) as src:
            events = src["xy"]
        need(m["events"] == len(events), "Lost events")
        if k == "cytometry" and v != "contours":
            l, r, b, t = o["bounds"]
            count = np.histogram2d(*events.T, bins=110, range=[[l, r], [b, t]])[0]
            same(
                np.log10(1 + count.T),
                np.ma.filled(a.collections[0].get_array(), 0).reshape(count.T.shape),
                "Joint histogram",
            )
        checks.append("event coverage")
    if k in ("field", "blot", "registration", "pixels", "profile"):

        def plane(key, name):
            with Image.open(files[key]) as im:
                raw = np.asarray(im)
            return raw if raw.ndim == 2 else raw[:, :, o[name]]

        raw = plane("image", "plane")
        l, b, r, t = o.get("box", [0, 0, raw.shape[1], raw.shape[0]])
        crop = raw[b:t, l:r]
        if k in ("field", "blot"):
            show = [ax.images[0] for ax in axes if ax.images]
            if v in ("linked", "context"):
                same(raw, show[0].get_array(), "Full field")
            same(raw if v == "full" else crop, show[-1].get_array(), "Continuous crop")
            if k == "blot":
                need(
                    all(x.get_visible() for x in show[-1].axes.spines.values()),
                    "Unframed crop",
                )
            checks.append("contiguous crop and frame")
        if k == "profile":
            mids = (
                np.median(crop, axis=1 if v == "vertical" else 0)
                if v != "mean"
                else crop.mean(0)
            )
            same(
                mids,
                a.lines[0].get_xdata() if v == "vertical" else a.lines[0].get_ydata(),
                "Source intensity",
            )
            checks.append("intensity profile")
        if k == "registration" and v in ("separate", "merge"):
            sec = plane("other", "other_plane")[b:t, l:r]
            channels = []
            for img, span, color in zip(
                [crop, sec], [o["range"], o["second_range"]], o["rgb"]
            ):
                lo, hi = span
                channels.append(
                    np.clip((img.astype(float) - lo) / (hi - lo), 0, 1)[:, :, None]
                    * np.array(color)
                )
            for ax, expected in zip(
                axes, [np.clip(sum(channels), 0, 1)] if v == "merge" else channels
            ):
                same(ax.images[0].get_array(), expected, "Channel transformation")
            checks.append("registration and channel transfer")
    if (
        m["print"]["final"]["overflow"]
        or m["print"]["final"]["collision_candidates"]
        or m["print"]["crowded_points"]
    ):
        raise ValueError(
            "Layout unresolved at final size. Reflow before delivery: "
            + str(m["print"]["final"])
        )
    return dict(
        checks=checks,
        scope="numeric checks listed only. Visual and domain review remain separate.",
    )
