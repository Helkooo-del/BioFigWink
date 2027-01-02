"""Task-specific readers. One semantic endpoint per view, never change analysis silently."""

import matplotlib.pyplot as plt
import numpy as np

if __package__:
    from . import tick_layout
else:
    import tick_layout
from matplotlib.colors import ListedColormap
from matplotlib.patches import Rectangle
from PIL import Image

# Reader task -> admissibility, then distinct questions answered by each rendering.
CATALOG = {
    "column": (
        "Independent units only, at least two per group",
        "mean_sd:individuals and mean with sample SD",
        "median_range:median with full observed extent",
    ),
    "grouped": (
        "Factorial design with all cells represented",
        "bars:compare means and SD",
        "interaction:factor profiles across ordered levels",
        "contrast:within-level mean difference between two groups",
    ),
    "box": (
        "Independent groups, at least five observations per group",
        "quartiles:median, hinges and Tukey outliers",
        "letter:outer quantiles through the 10th and 90th percentiles",
    ),
    "violin": (
        "Continuous variable with variation, at least ten per group",
        "density:within-group shape with median",
        "rain:half density and raw observations",
        "ridge:shared-scale density across groups",
    ),
    "association": (
        "Matched measurements of two different quantities",
        "scatter:individual covariation",
        "hex:local joint density for large tables",
        "rank:monotonic association in ranks",
        "conditional:median and IQR across equal-count strata",
    ),
    "paired": (
        "Unique matched units, complete pairs",
        "slope:matched values",
        "difference:ranked individual differences",
        "change_cdf:fraction below each change",
        "change_hist:distribution of changes",
    ),
    "change": (
        "Same measure twice with a meaningful baseline",
        "baseline:change versus baseline",
        "mean_delta:change versus pair mean",
        "percent:relative change for strictly positive baselines",
    ),
    "trajectory": (
        "Identified subjects on a shared time scale",
        "individual:per-subject paths with gaps",
        "mean:available-case means and SD",
        "delta:change from common first observation",
        "matrix:individual response heatmap",
    ),
    "availability": (
        "Known scheduled time grid, absent rows are missing",
        "observed:individual availability mask",
        "coverage:observed number by time",
        "retention:complete-through-time percentage",
    ),
    "dose": (
        "Ordered concentrations with identified experimental units",
        "curves:unit curves",
        "response:observed means and SD by concentration",
        "increment:successive observed differences",
    ),
    "histogram": (
        "Continuous observations with a common unit",
        "count:common bins in counts",
        "probability:within-group percent per bin",
        "pooled:total distribution and group contributions",
    ),
    "ecdf": (
        "Comparable raw outcomes",
        "below:empirical cumulative probability",
        "above:upper-tail frequency on logarithmic survival scale",
        "quantile:observed quantile curves",
    ),
    "cytometry": (
        "Transformed event pairs and verified axis domains, no inferred gate",
        "bins:joint event density",
        "contours:smoothed density contours",
        "margins:joint events with marginal distributions",
    ),
    "channel": (
        "Single transformed flow channel",
        "frequency:event frequency bins",
        "cumulative:cumulative event share",
        "peak:relative smoothed density with modal position",
    ),
    "parent": (
        "Actual parent and child counts per file, no donor inference",
        "fraction:percent of parent",
        "nested:child and remaining parent counts",
        "load:population fraction against acquired parent count",
    ),
    "identity": (
        "Supplied two-dimensional embedding with unique cells",
        "classes:all annotated populations",
        "facets:each population against the reference cloud",
        "focus:one population highlighted in context",
    ),
    "feature": (
        "Measured feature on supplied common embedding",
        "signal:continuous nonnegative expression",
        "positive:detected cells versus background",
        "paired_maps:two markers in the same frame",
        "coincident:four detection states",
    ),
    "markers": (
        "Expression matrix with measured zeros and identities",
        "dots:average and detection fraction",
        "specificity:within-marker relative expression",
        "detection:fraction detected alone",
    ),
    "composition": (
        "Disjoint annotated identities from one dataset",
        "share:part-to-whole segment composition",
        "counts:sampled cell counts",
        "dominance:cumulative contribution ordered by abundance",
    ),
    "spatial": (
        "Registered tissue pixels and measured spots only",
        "registered:gene overlay on registered tissue",
        "locations:expression on measured coordinates",
        "split:tissue and matched spot map",
    ),
    "coexpression": (
        "Two features measured at each spot",
        "joint:four-state detection map",
        "balance:log-normalized expression difference",
        "relationship:paired spot values",
    ),
    "volcano": (
        "Finite adjusted probabilities and signed effects",
        "direction:significant directions",
        "effect:effect threshold plus adjusted probability",
        "density:joint density of evidence and effect",
    ),
    "ma": (
        "Positive base mean, finite log2 fold changes",
        "abundance:effect against abundance",
        "bands:central 80 percent within abundance bins",
        "dispersion:median absolute effect against abundance",
    ),
    "multiplicity": (
        "Original and adjusted probabilities from the same analysis",
        "qq:raw probability quantile plot",
        "adjustment:raw and adjusted evidence",
        "discoveries:discovery count over adjusted thresholds",
    ),
    "ranking": (
        "Unique tested features with signed effects",
        "strongest:top adjusted hits by signed effect",
        "waterfall:ordered effects",
        "tails:opposing tails with feature identities",
    ),
    "pca": (
        "Variable feature by sample matrix, descriptive PCA only",
        "scores:sample projections",
        "variance:variance per component",
        "loadings:leading feature loadings",
    ),
    "cluster": (
        "At least three variable genes and samples",
        "rows:hierarchical row ordering on standardized values",
        "columns:sample dendrogram over the matrix",
        "raw:log expression with hierarchical row order",
    ),
    "similarity": (
        "Shared variable features across samples",
        "correlation:sample correlation matrix",
        "distance:Euclidean sample distances",
        "tree:average-linkage sample tree",
    ),
    "intersection": (
        "Sets of measured identifiers at prespecified thresholds",
        "exclusive:exclusive set memberships",
        "inclusive:pairs compared by shared gene counts",
        "jaccard:normalized pairwise overlap",
    ),
    "survival": (
        "Time and right censoring with no competing events",
        "km:product-limit curves with censor marks",
        "risk:survival with aligned numbers at risk",
        "loss:one minus survival",
        "hazard:Nelson-Aalen cumulative hazard",
    ),
    "followup": (
        "Observed durations and right-censor indicators",
        "reverse:reverse Kaplan-Meier",
        "rug:follow-up by individual and endpoint",
        "exit:event and censor counts over time",
    ),
    "roc": (
        "Independent binary outcomes and held-out scores, both classes",
        "curve:sensitivity against false positive rate",
        "threshold:sensitivity and specificity by cutoff",
        "youden:Youden index by threshold",
    ),
    "calibration": (
        "Held-out probabilities on the unit interval",
        "reliability:observed against predicted, quantile bins preserving tied scores",
        "error:observed minus expected by bin",
        "cumulative:cumulative observed minus expected",
    ),
    "classification": (
        "Binary outcomes with prespecified cutoff",
        "confusion:counts by truth and prediction",
        "rates:conditional classification proportions",
        "scores:predicted score distributions by truth",
    ),
    "forest": (
        "Nonempty independent strata with binary events",
        "wilson:proportion with Wilson intervals",
        "observed:observed versus mean predicted risk by stratum",
        "residual:observed minus mean predicted risk with conditional interval",
    ),
    "precision": (
        "Both classes and held-out positive scores",
        "pr:precision recall curve",
        "lift:precision over prevalence by fraction selected",
        "gain:cumulative positive capture by fraction selected",
    ),
    "field": (
        "Original single-plane images with fixed display range",
        "full:entire field",
        "detail:contiguous identified region",
        "context:overview and linked region",
    ),
    "profile": (
        "Unscaled native intensities with known orientation",
        "mean:column means",
        "vertical:row medians",
        "envelope:column median and interquartile envelope",
    ),
    "pixels": (
        "One intensity plane, no object inference",
        "bins:intensity histogram",
        "spatial:row intensity distributions",
        "tails:pixel exceedance by intensity",
    ),
    "blot": (
        "Contiguous recorded strip with checked ROI and display limits",
        "framed:bounded strip",
        "linked:source with crop location and framed strip",
        "projection:strip and column intensity trace",
    ),
    "registration": (
        "Pixel-aligned planes or channels from the same original field",
        "separate:matched windows",
        "merge:additive channel composite",
        "joint:pixel-pair intensity density",
    ),
    "backbone": (
        "PDB chain with resolved alpha carbons",
        "trace:orthographic chain trace",
        "views:orthogonal projections",
        "ends:sequence direction with terminal labels",
    ),
    "residue": (
        "Verified residue in resolved chain",
        "neighborhood:local residue positions within radius",
        "distances:distance from site by sequence",
        "nearest:closest nonadjacent residues",
    ),
    "contact": (
        "Resolved residues in a single chain",
        "matrix:pairwise distance matrix",
        "binary:nonlocal contacts within radius",
        "degree:nonlocal contact count per residue",
    ),
    "geometry": (
        "Sequential C-alpha positions, gaps excluded",
        "step:successive C-alpha separation",
        "bend:virtual bond angle",
        "torsion:virtual dihedral distribution",
    ),
    "response": (
        "Chronological signal with declared maximal sampling gap",
        "trace:observed time course",
        "change:offset from first reading",
        "slope:finite differences at time midpoints",
    ),
    "standard": (
        "Ordered reference levels and matched instrument readings",
        "levels:observed calibration points",
        "sensitivity:local change per unit reference",
        "residual:descriptive deviations from a straight line",
    ),
    "cycle": (
        "Measured potential and current in acquisition order",
        "loop:cyclic voltammogram",
        "branch:ascending and descending sweeps",
        "history:potential and current versus acquisition index",
    ),
    "variability": (
        "Ordered sensor measurements with recorded units",
        "moving:rolling sample SD",
        "lag:lag-one return plot",
        "increments:successive difference distribution",
    ),
    "kinetics": (
        "Multiple subjects with measured post-dose observations",
        "peak:individual observed peak concentrations",
        "peak_time:time to measured maximum",
        "exposure:trapezoidal area over each observed interval",
    ),
}


def catalog():
    return {
        k: {"requires": r[0], "views": dict(s.split(":", 1) for s in r[1:])}
        for k, r in CATALOG.items()
    }


def need(ok, message="Incompatible data for this question"):
    if not ok:
        raise ValueError(message)


def scale(values):
    v = np.asarray(values, float)
    need(v.size and np.isfinite(v).all(), "Expected finite observations")
    return v


def cdf(a, x, color=None, tail=False, label=None):
    x = np.sort(x)
    y = np.arange(1, len(x) + 1) / len(x)
    a.step(x, 1 - y if tail else y, where="post", color=color, label=label)


def grid(f, n):
    return f.subplots(1, n, squeeze=False)[0]


def tidy(a, names):
    tick_layout.categories(a, names)


def field(a, m, names, labels, cmap="magma", **kw):
    art = a.pcolormesh(
        np.arange(m.shape[1] + 1) - 0.5,
        np.arange(m.shape[0] + 1) - 0.5,
        m,
        cmap=cmap,
        **kw,
    )
    a.invert_yaxis()
    if names is not None:
        a.set_xticks(range(len(names)), names, rotation=55, ha="right")
    if labels is not None:
        a.set_yticks(range(len(labels)), labels)
    a.tick_params(length=0)
    a.spines[:].set_visible(False)
    return art


def line(a, x, y, gap, **kw):
    need(np.all(np.diff(x) > 0) and gap > 0)
    for i, ind in enumerate(
        np.split(np.arange(len(x)), np.where(np.diff(x) > gap)[0] + 1)
    ):
        a.plot(
            x[ind], y[ind], **{k: v for k, v in kw.items() if i == 0 or k != "label"}
        )


def draw(files, j, w):
    import pandas as pd
    from scipy import stats
    from scipy.cluster.hierarchy import dendrogram, leaves_list, linkage
    from scipy.ndimage import gaussian_filter
    from scipy.spatial.distance import cdist

    k = j["family"]
    spec = catalog()[k]
    opts = j["data"]
    v = j.get("view")
    if "question" in j:
        if __package__:
            from .library_policy import choose
        else:
            from library_policy import choose
        facts = dict(j.get("facts", {}))
        if "table" in files:
            data = pd.read_csv(files["table"])
            facts["units"] = data[opts["id"]].nunique() if "id" in opts else len(data)
            if k == "paired":
                facts["matched"] = (
                    data[opts["id"]].is_unique and data[opts["id"]].notna().all()
                )
        if k == "feature":
            facts["markers"] = len(opts["features"])
        if k == "identity":
            facts["focus"] = opts.get("focus")
        if k == "field":
            facts["roi"] = "box" in opts
        auto = choose(k, j["question"], facts)
        need(v is None or v == auto, "Question and recipe conflict")
        v = auto
    need(v in spec["views"], spec["requires"])
    colors = [
        "#2C5692",
        "#BC445D",
        "#258561",
        "#A36723",
        "#7354A5",
        "#DE7F3B",
        "#3E8BB3",
        "#A73F8A",
        "#7A8333",
        "#6E3A2F",
        "#495055",
        "#D48199",
        "#00A59B",
        "#F0AC21",
        "#645A83",
        "#87684A",
    ]
    decision = j.get("_v4", {})
    visual = decision.get("visual")
    if visual is not None:
        if __package__:
            from . import domain_views
        else:
            import domain_views
    style = decision.get("style", {})
    palette = decision.get("palette", [])
    colors[: len(palette)] = palette
    blue, red, green = colors[:3]
    f = plt.figure(
        figsize=(
            w / 25.4,
            w
            / 25.4
            * (
                0.82
                if v
                in (
                    "facets",
                    "matrix",
                    "joint",
                    "counts",
                    "share",
                    "context",
                    "linked",
                    "risk",
                )
                else 0.63
            ),
        ),
        layout="constrained",
    )
    if style:
        f.set_figheight(w / 25.4 * style["aspect"])
    a = f.subplots()

    def axes(n=2, vertical=False):
        a.remove()
        return f.subplots(n, 1) if vertical else grid(f, n)

    def key(axis=a):
        axis.legend(
            loc="lower center",
            bbox_to_anchor=(0.5, 1),
            ncol=style.get("legend_columns", 3),
            handlelength=1.3,
            columnspacing=0.9,
        )

    def bar(im, label):
        f.colorbar(im, ax=im.axes, label=label, shrink=0.8)

    def label(x, y):
        a.set(xlabel=x, ylabel=y)

    def rotate(axis):
        axis.tick_params(axis="x", labelrotation=style.get("tick_angle") or 55)
        for t in axis.get_xticklabels():
            t.set_ha("right")

    xl = opts.get("xlabel", "")
    yl = opts.get("ylabel", "")
    meta = dict(family=k, view=v, meaning=spec["views"][v], requires=spec["requires"])
    if "table" in files:
        if j.get("version") == 5:
            if __package__:
                from .study_contract import read
            else:
                from study_contract import read
            d = read(files["table"], opts)
        else:
            d = pd.read_csv(files["table"])
        need(len(d) > 1)
        meta["n"] = len(d)

        def col(role):
            return scale(d[opts[role]])

    if k in ("column", "grouped", "box", "violin", "histogram", "ecdf"):
        names = opts.get("order") or list(map(str, d[opts["group"]].unique()))
        need(1 < len(names) <= 8 and not d[opts["group"]].isna().any())
        y = col("y")
        mask = d[opts["group"]].astype(str)
        groups = [y[mask == g] for g in names]
        t = np.arange(len(groups))
        meta["sizes"] = list(map(len, groups))
        a.set_ylabel(yl)
        if k == "column":
            for i, s in enumerate(groups):
                need(len(s) > 1)
                mid = s.mean() if v == "mean_sd" else np.median(s)
                low, high = (
                    (mid - s.std(ddof=1), mid + s.std(ddof=1))
                    if v == "mean_sd"
                    else (s.min(), s.max())
                )
                a.vlines(i, low, high, color="k", lw=0.75)
                a.hlines(
                    [low, mid, high],
                    i - np.array([0.065, 0.2, 0.065]),
                    i + np.array([0.065, 0.2, 0.065]),
                    color="k",
                    lw=[0.65, 1.1, 0.65],
                )
                a.scatter(
                    i + np.resize([-0.13, 0.13, -0.24, 0.24, -0.31, 0.31], len(s)),
                    np.sort(s),
                    color=colors[i],
                    s=14,
                    edgecolors="none",
                )
            tidy(a, names)
            a.set_xlim(-0.55, len(names) - 0.45)
            if all(x.isnumeric() for x in names):
                a.set_xlabel(opts.get("group_label", opts["group"]))
        elif k == "grouped":
            x = col("x")
            levels = np.unique(x)
            need(len(levels) > 1)
            values = [[y[(mask == g) & (x == z)] for z in levels] for g in names]
            need(all(len(s) >= 2 for row in values for s in row))
            means = np.array([[s.mean() for s in row] for row in values])
            if v == "contrast":
                need(len(names) == 2)
                a.bar(range(len(levels)), means[1] - means[0], color=green, width=0.65)
                a.axhline(0, color="black", lw=0.6)
                a.set_ylabel(names[1] + " − " + names[0] + " (" + yl + ")")
            for i, row in enumerate(values):
                if v == "interaction":
                    a.plot(
                        levels, means[i], color=colors[i], marker="o", label=names[i]
                    )
                elif v == "bars":
                    a.bar(
                        np.arange(len(levels))
                        + (i - (len(names) - 1) / 2) * 0.8 / len(names),
                        means[i],
                        width=0.76 / len(names),
                        yerr=[s.std(ddof=1) for s in row],
                        capsize=2,
                        error_kw={"elinewidth": 0.7},
                        color=colors[i],
                        label=names[i],
                    )
            if v != "interaction":
                tidy(a, [f"{z:g}" for z in levels])
            if v != "contrast":
                key()
            a.set_xlabel(xl)
        elif k == "box":
            need(min(map(len, groups)) >= 5)
            if v == "quartiles":
                bp = a.boxplot(
                    groups,
                    positions=t,
                    patch_artist=True,
                    medianprops={"color": "black"},
                    flierprops={"markersize": 3},
                )
                for p, c in zip(bp["boxes"], colors):
                    p.set_facecolor(c)
                    p.set_alpha(0.55)
            else:
                for i, s in enumerate(groups):
                    for q, width in [(0.1, 0.32), (0.25, 0.59)]:
                        lo, hi = np.quantile(s, [q, 1 - q])
                        a.bar(
                            i,
                            hi - lo,
                            bottom=lo,
                            width=width,
                            color=colors[i],
                            alpha=0.8,
                        )
                    a.hlines(np.median(s), i - 0.29, i + 0.29, color="black")
            tidy(a, names)
        elif k == "violin":
            need(min(map(len, groups)) >= 10)
            for i, s in enumerate(groups):
                gridx = np.linspace(s.min(), s.max(), 180)
                dens = stats.gaussian_kde(s)(gridx)
                amp = 0.4 * dens / dens.max()
                if v == "ridge":
                    a.fill_between(gridx, i, i + 1.9 * amp, color=colors[i], alpha=0.83)
                    continue
                a.fill_betweenx(
                    gridx,
                    i - amp,
                    i + amp if v == "density" else i,
                    color=colors[i],
                    alpha=0.78,
                )
                if v == "rain":
                    a.scatter(
                        i + 0.07 + np.arange(len(s)) % 7 * 0.04,
                        s,
                        s=4,
                        color=colors[i],
                        edgecolors="none",
                    )
                a.hlines(np.median(s), i - 0.2, i + 0.2, color="k")
            if v == "ridge":
                a.set(yticks=t, yticklabels=names, ylabel="", xlabel=yl)
            else:
                tidy(a, names)
        elif k == "histogram":
            bins = np.histogram_bin_edges(y, bins="fd")
            if v == "pooled":
                a.hist(
                    groups, bins, stacked=True, label=names, color=colors[: len(names)]
                )
            else:
                for i, s in enumerate(groups):
                    a.hist(
                        s,
                        bins,
                        weights=(
                            np.full(len(s), 100 / len(s))
                            if v == "probability"
                            else None
                        ),
                        color=colors[i],
                        label=names[i],
                        histtype="step",
                    )
            label(yl, "Within group (%)" if v == "probability" else "Count")
            key()
        else:
            for i, s in enumerate(groups):
                if v == "quantile":
                    a.plot(
                        np.linspace(0, 1, len(s)),
                        np.sort(s),
                        label=names[i],
                        color=colors[i],
                    )
                elif v == "above":
                    xx, nn = np.unique(s, return_counts=True)
                    a.step(
                        xx,
                        (len(s) - np.cumsum(nn) + nn) / len(s),
                        where="pre",
                        color=colors[i],
                        label=names[i],
                    )
                    a.set_yscale("log")
                else:
                    cdf(a, s, colors[i], False, names[i])
            (
                label("Quantile", yl)
                if v == "quantile"
                else label(
                    yl,
                    "Fraction at or above" if v == "above" else "Cumulative fraction",
                )
            )
            key()
    elif k in ("association", "paired", "change"):
        x, y = col("x"), col("y")
        label(xl, yl)
        if k == "association":
            if (
                v in ("scatter", "rank")
                and opts.get("group")
                and "separate" in j.get("constraints", {}).get("requested", [])
            ):
                for ci, g in enumerate(opts["order"]):
                    ix = (d[opts["group"]].astype(str) == g).to_numpy()
                    xx, yy = x[ix], y[ix]
                    if v == "rank":
                        xx, yy = stats.rankdata(xx), stats.rankdata(yy)
                    a.scatter(
                        xx,
                        yy,
                        s=9,
                        c=colors[ci],
                        alpha=0.76,
                        edgecolors="none",
                        label=g,
                    )
                if v == "rank":
                    label("Within-group rank of " + xl, "Within-group rank of " + yl)
                key()
            elif v == "scatter":
                a.scatter(x, y, s=9, c=blue, alpha=0.7, edgecolors="none")
            elif v == "rank":
                a.scatter(
                    stats.rankdata(x),
                    stats.rankdata(y),
                    s=8,
                    color=green,
                    edgecolors="none",
                )
                label("Rank of " + xl, "Rank of " + yl)
            if v == "hex":
                need(len(x) >= 80)
                bar(a.hexbin(x, y, gridsize=16, mincnt=1, cmap="viridis"), "Count")
            if v == "conditional":
                edges = np.unique(np.quantile(x, np.linspace(0, 1, 7)))
                need(len(edges) > 2)
                b = np.digitize(x, edges[1:-1])
                strata = np.unique(b)
                xs = [np.median(x[b == i]) for i in strata]
                lo, m, hi = np.array(
                    [np.quantile(y[b == i], [0.25, 0.5, 0.75]) for i in strata]
                ).T
                meta["bins"] = dict(
                    edges=edges.tolist(),
                    index=strata.tolist(),
                    n=[int((b == i).sum()) for i in strata],
                    median=m.tolist(),
                )
                a.fill_between(xs, lo, hi, color=blue, alpha=0.2)
                a.plot(xs, m, color=blue)
        else:
            need(d[opts["id"]].is_unique and d[opts["id"]].notna().all())
            dy = y - x
            unit = opts["unit"]
            delta = "Change (" + unit + ")"
            if v == "slope":
                a.plot([0, 1], np.stack([x, y]), color=".57", lw=0.65)
                for i, t in enumerate([x, y]):
                    a.scatter(
                        np.full(len(x), i),
                        t,
                        s=10,
                        c=colors[i],
                        edgecolors="none",
                        zorder=4,
                    )
                tidy(a, [xl, yl])
                a.set(xlim=(-0.3, 1.3), xlabel="", ylabel=unit)
            elif v == "difference":
                a.bar(
                    np.arange(len(x)) + 1,
                    np.sort(dy),
                    width=0.87,
                    color=np.where(np.sort(dy) < 0, blue, red),
                )
                label("Pair rank", delta)
            elif v == "change_cdf":
                cdf(a, dy, green)
                label(delta, "Cumulative fraction")
            elif v == "change_hist":
                a.hist(dy, bins="auto", color=blue)
                label(delta, "Pairs")
            else:
                if v == "percent":
                    need(np.all(x > 0))
                    dy = dy / x * 100
                a.scatter(
                    (x + y) / 2 if v == "mean_delta" else x,
                    dy,
                    color=blue,
                    s=11,
                    edgecolors="none",
                )
                a.axhline(0, color=".45", ls="--", lw=0.7)
                label(
                    ("Pair mean" if v == "mean_delta" else xl) + " (" + unit + ")",
                    "Change (%)" if v == "percent" else delta,
                )
    elif k in ("trajectory", "dose", "availability", "kinetics"):
        x, y = col("x"), col("y")
        ids = d[opts["id"]]
        need(ids.notna().all())
        tab = d.pivot(index=opts["id"], columns=opts["x"], values=opts["y"]).sort_index(
            axis=1
        )
        times = scale(tab.columns)
        m = tab.to_numpy(float)
        need(len(times) >= 2)
        meta.update(units=len(m), observed=np.isfinite(m).sum(0).tolist())
        label(xl, yl)
        if k in ("trajectory", "dose") and j.get("version") == 5 and v != "matrix":
            if __package__:
                from .series import draw_series
            else:
                from series import draw_series
            meta.update(draw_series(f, a, j, d, colors))
            tab = tab.reindex(columns=meta["visits"])
        elif k == "kinetics":
            val = []
            for uid in ids.unique():
                i = np.where(ids == uid)[0]
                i = i[np.argsort(x[i])]
                need(len(i) > 1)
                pos = i[np.argmax(y[i])]
                val.append(
                    y[pos]
                    if v == "peak"
                    else (
                        x[pos]
                        if v == "peak_time"
                        else np.sum(np.diff(x[i]) * (y[i[:-1]] + y[i[1:]]) / 2)
                    )
                )
            a.bar(np.arange(len(val)) + 1, val, color=blue)
            label(
                "Subject index",
                {
                    "peak": "Peak " + yl,
                    "peak_time": xl + " to peak",
                    "exposure": opts["area"],
                }[v],
            )
        elif k == "availability":
            observed = ~np.isnan(m)
            if v == "observed":
                field(
                    a,
                    observed,
                    [f"{x:g}" for x in times],
                    None,
                    ListedColormap(["#ECECEF", blue]),
                    vmin=0,
                    vmax=1,
                )
                label(xl, "Subject index")
                if decision:
                    if len(tab.index) <= 24:
                        a.set_yticks(range(len(tab.index)), [str(z) for z in tab.index])
                        a.set_ylabel(opts["id"])
                    a.set_xticks(range(len(times)), [f"{x:g}" for x in times])
                    a.set_xticks(np.arange(len(times) + 1) - 0.5, minor=True)
                    a.set_yticks(np.arange(len(tab.index) + 1) - 0.5, minor=True)
                    a.grid(which="minor", color="white", linewidth=0.45)
                    a.tick_params(which="minor", length=0)
                    from matplotlib.patches import Patch

                    a.legend(
                        handles=[
                            Patch(facecolor=blue, label="Observed"),
                            Patch(facecolor="#ECECEF", label="Missing"),
                        ],
                        loc="lower center",
                        bbox_to_anchor=(0.5, 1),
                        ncol=2,
                    )
            elif v == "coverage":
                a.bar(range(len(times)), observed.sum(0), color=green)
                tidy(a, [f"{x:g}" for x in times])
                label(xl, "Observed subjects")
            else:
                a.step(
                    times,
                    100 * np.cumprod(observed, axis=1).mean(0),
                    where="post",
                    color=red,
                )
                a.set_ylim(0, 105)
                label(xl, "Complete to date (%)")
        elif v == "matrix":
            bar(field(a, m, [f"{x:g}" for x in times], None, "viridis"), yl)
            label(xl, "Subject index")
        elif v in ("mean", "response"):
            need((np.isfinite(m).sum(0) > 1).all())
            a.errorbar(
                times,
                np.nanmean(m, axis=0),
                np.nanstd(m, axis=0, ddof=1),
                color=blue,
                capsize=2,
                fmt="o-",
                lw=1,
                elinewidth=0.75,
            )
        else:
            if v == "increment":
                m = np.diff(m, axis=1)
                times = times[1:]
                a.set_ylabel("Step change in " + yl)
            if v == "delta":
                need(np.isfinite(m[:, 0]).all())
                m = m - m[:, [0]]
                a.set_ylabel("Change in " + yl)
            a.plot(times, m.T, alpha=min(1, 10 / len(m)), lw=0.8, color=blue)

    elif k in ("cytometry", "channel"):
        with np.load(files["events"], allow_pickle=False) as z:
            xy = scale(z["xy"])
        x, y = xy.T
        l, r, b, t = opts["bounds"]
        meta["outside"] = int(((x < l) | (x > r) | (y < b) | (y > t)).sum())
        meta["events"] = len(x)
        if k == "channel":
            h, e = np.histogram(x, 80, range=(l, r))
            if v == "cumulative":
                need(l < r and ((x >= l) & (x <= r)).any(), "No visible events")
                cdf(a, x, blue)
                a.set_xlim(l, r)
                meta["outside_channel"] = int(((x < l) | (x > r)).sum())
                meta["denominator"] = len(x)
                label(xl, "Cumulative fraction")
            else:
                if v == "frequency":
                    a.stairs(h, e, color=blue, fill=True, alpha=0.86)
                else:
                    density = gaussian_filter(h.astype(float), 1.2)
                    need(density.max() > 0)
                    centers = (e[1:] + e[:-1]) / 2
                    a.plot(centers, density / density.max(), color=green)
                    a.axvline(centers[density.argmax()], color=".35", lw=0.7, ls="--")
                label(xl, "Events" if v == "frequency" else "Relative frequency")
        else:
            h, edges, ey = np.histogram2d(x, y, bins=110, range=[[l, r], [b, t]])
            if v == "contours":
                smooth = gaussian_filter(h.T, 1.4)
                a.contour(
                    (edges[1:] + edges[:-1]) / 2,
                    (ey[1:] + ey[:-1]) / 2,
                    smooth,
                    levels=smooth.max() * np.geomspace(0.012, 0.91, 11),
                    cmap="viridis",
                    linewidths=0.8,
                )
            else:
                art = a.pcolormesh(
                    edges,
                    ey,
                    np.ma.masked_equal(np.log10(1 + h.T), 0),
                    cmap="magma",
                    rasterized=True,
                )
                bar(art, "log10(1 + events)")
                if v == "margins":
                    from mpl_toolkits.axes_grid1 import make_axes_locatable

                    div = make_axes_locatable(a)
                    top = div.append_axes("top", size="22%", pad=0.04, sharex=a)
                    right = div.append_axes("right", size="22%", pad=0.04, sharey=a)
                    top.stairs(h.sum(1), edges, color=blue, fill=True)
                    right.stairs(
                        h.sum(0), ey, orientation="horizontal", color=blue, fill=True
                    )
                    top.axis("off")
                    right.axis("off")
            a.set(xlim=(l, r), ylim=(b, t))
            label(xl, yl)
    elif k == "parent":
        den, num = col("x"), col("y")
        need(
            (
                (den > 0) & (num >= 0) & (num <= den) & (den % 1 == 0) & (num % 1 == 0)
            ).all()
            and d["sample"].is_unique
        )
        if v == "load":
            a.scatter(den, 100 * num / den, color=red, s=25, edgecolors="none")
            label(xl, yl)
        else:
            t = range(len(d))
            if v == "fraction":
                a.bar(t, 100 * num / den, color=blue, width=0.6)
                a.set_ylabel(yl)
            else:
                a.bar(t, num, label=opts["child"], color=blue, width=0.6)
                a.bar(
                    t,
                    den - num,
                    bottom=num,
                    label="Other parent events",
                    color="#D0D5DF",
                    width=0.6,
                )
                key()
                a.set_ylabel(xl)
            tidy(a, list(d["sample"]))
    elif k in ("identity", "feature", "markers", "composition"):
        need(d[opts["id"]].is_unique and d[opts["group"]].notna().all())
        groups = d[opts["group"]].astype(str)
        names = opts.get("order") or list(groups.unique())
        need(1 < len(names) <= len(colors))
        counts = groups.value_counts()
        feats = opts["features"]
        vals = scale(d[feats])
        need(vals.min() >= 0)
        x, y = col("x"), col("y")
        s = max(0.08, min(4, 8500 / len(x)))

        def scatter(axis, c, idx=None, **kw):
            if idx is None:
                idx = slice(None)
            axis.set_aspect("equal")
            coord = opts.get("embedding", "UMAP")
            axis.set(xticks=[], yticks=[], xlabel=coord + " 1", ylabel=coord + " 2")
            if j.get("version") == 5:
                axis.spines[:].set_visible(False)
                axis.set_xlabel(coord + " 1", loc="left", labelpad=3)
                axis.set_ylabel(coord + " 2", loc="bottom", labelpad=3)
                for end in [(0.19, 0), (0, 0.19)]:
                    axis.annotate(
                        "",
                        xy=end,
                        xytext=(0, 0),
                        xycoords="axes fraction",
                        arrowprops=dict(
                            arrowstyle="->",
                            linewidth=0.7,
                            shrinkA=0,
                            shrinkB=0,
                            mutation_scale=6,
                            color="black",
                        ),
                    )
            axis.set_xlim(x.min() - 0.05 * np.ptp(x), x.max() + 0.05 * np.ptp(x))
            axis.set_ylim(y.min() - 0.05 * np.ptp(y), y.max() + 0.05 * np.ptp(y))
            return axis.scatter(
                x[idx], y[idx], s=s, c=c, edgecolors="none", rasterized=True, **kw
            )

        if k == "identity":
            if v == "facets":
                a.remove()
                n = int(np.ceil(len(names) / 4))
                f.set_figheight(w / 25.4 * 0.32 * n)
                axs = f.subplots(n, 4, squeeze=False, sharex=True, sharey=True)
                for i, p in enumerate(axs.flat):
                    if i >= len(names):
                        p.axis("off")
                        continue
                    scatter(p, "#DDDFE2")
                    scatter(p, colors[i], groups == names[i])
                    p.set_title(names[i], fontsize=6.5)
                    if i % 4:
                        p.set_ylabel("")
                    if i // 4 < n - 1:
                        p.set_xlabel("")
            elif v == "focus":
                name = opts["focus"]
                need(name in names)
                scatter(a, "#DBDDE0")
                scatter(a, red, groups == name)
                a.set_title(name)
            else:
                for i, name in enumerate(names):
                    scatter(a, colors[i], groups == name, label=name)
                a.legend(
                    ncol=(
                        min(4, len(names))
                        if j.get("layout") == "top"
                        else 2 if len(names) > 10 else 1
                    ),
                    loc="lower center" if j.get("layout") == "top" else "center left",
                    bbox_to_anchor=(0.5, 1) if j.get("layout") == "top" else (1, 0.5),
                    markerscale=3 if s >= 1 else 10,
                    handlelength=0.75,
                )
        elif k == "feature":
            if v == "coincident":
                state = (vals[:, 0] > 0).astype(int) + 2 * (vals[:, 1] > 0)
                for i, name in enumerate(["Neither", *feats[:2], "Both"]):
                    scatter(
                        a, ["#DDDDE3", blue, red, "#7B3092"][i], state == i, label=name
                    )
                a.legend(
                    loc="center left",
                    bbox_to_anchor=(1, 0.5),
                    markerscale=4 if s >= 1 else 12,
                )
            elif v == "positive":
                scatter(a, "#D7DADF")
                scatter(a, green, vals[:, 0] > 0)
                a.set_title(feats[0] + " detected")
            else:
                limit = opts.get(
                    "saturation", vals[:, : 2 if v == "paired_maps" else 1].max()
                )
                need(limit > 0)
                meta["saturation"] = float(limit)
                for i, p in enumerate(axes() if v == "paired_maps" else [a]):
                    order = vals[:, i].argsort()
                    art = scatter(
                        p,
                        vals[order, i],
                        order,
                        cmap=ListedColormap(plt.cm.Purples(np.linspace(0.19, 1, 256))),
                        vmin=0,
                        vmax=limit,
                    )
                    p.set_title(feats[i])
                f.colorbar(
                    art,
                    ax=f.axes,
                    label=yl,
                    shrink=0.75,
                    extend=(
                        "max"
                        if vals[:, : 2 if v == "paired_maps" else 1].max() > limit
                        else "neither"
                    ),
                )
        elif k == "markers":
            m = np.array([vals[groups == name].mean(0) for name in names])
            fraction = np.array([(vals[groups == name] > 0).mean(0) for name in names])
            if v == "dots":
                xi, yi = np.meshgrid(range(len(feats)), range(len(names)))
                art = a.scatter(
                    xi, yi, s=78 * fraction, c=m, cmap="viridis", edgecolors="none"
                )
                if j.get("layout") == "side":
                    cbar = f.colorbar(
                        art,
                        ax=a,
                        orientation="horizontal",
                        shrink=0.67,
                        aspect=30,
                        pad=0.09,
                    )
                    cbar.set_label("Mean " + yl)
                else:
                    bar(art, "Mean " + yl)
                for t in (0.1, 0.5, 1):
                    a.scatter(
                        [],
                        [],
                        s=78 * t,
                        c=".3",
                        label=f"{100 * t:g}",
                        edgecolors="none",
                    )
                a.legend(
                    loc="center left" if j.get("layout") == "side" else "lower center",
                    bbox_to_anchor=(
                        (1.02, 0.5) if j.get("layout") == "side" else (0.5, 1)
                    ),
                    ncol=1 if j.get("layout") == "side" else 3,
                    handlelength=1,
                    handletextpad=0.35,
                    columnspacing=1.1,
                    title="Cells expressing (%)",
                    title_fontsize=7,
                )
                a.set(
                    yticks=range(len(names)),
                    yticklabels=names,
                    xlim=(-0.55, len(feats) - 0.45),
                    ylim=(len(names) - 0.45, -0.55),
                )
                a.set_xticks(range(len(feats)), feats, rotation=50, ha="right")
            else:
                if v == "specificity":
                    need(np.all(m.std(0) > 0))
                    bar(
                        field(
                            a,
                            stats.zscore(m),
                            feats,
                            names,
                            "RdBu_r",
                            vmin=-np.max(abs(stats.zscore(m))),
                            vmax=np.max(abs(stats.zscore(m))),
                        ),
                        "Column z score",
                    )
                else:
                    bar(
                        field(a, fraction, feats, names, "Purples", vmin=0, vmax=1),
                        "Fraction detected",
                    )
        else:
            if opts.get("donor") and v in ("share", "counts"):
                units = sorted(set(d[opts["donor"]].astype(str)))
                tbl = pd.crosstab(d[opts["donor"]].astype(str), groups).reindex(
                    index=units, columns=names, fill_value=0
                )
                if v == "share":
                    tbl = tbl.div(tbl.sum(axis=1), axis=0) * 100
                off = np.zeros(len(tbl))
                for i, g in enumerate(names):
                    a.bar(
                        np.arange(len(tbl)),
                        tbl[g],
                        bottom=off.copy(),
                        width=0.73,
                        color=colors[i],
                        label=g,
                    )
                    off += tbl[g].to_numpy()
                tidy(a, units)
                label(opts["donor"], "Cells (%)" if v == "share" else "Cells")
                key()
            elif v == "dominance":
                a.step(
                    np.arange(len(names)) + 1,
                    counts.cumsum() / len(d),
                    color=red,
                    where="mid",
                )
                label("Abundance rank", "Cumulative fraction")
            else:
                if v == "share":
                    left = 0
                    for i, n in enumerate(names):
                        value = counts[n] * 100 / len(d)
                        a.barh(
                            0, value, left=left, height=0.44, color=colors[i], label=n
                        )
                        left += value
                    a.set(
                        xlim=(0, 100),
                        ylim=(-0.45, 0.45),
                        yticks=[],
                        xlabel="Fraction (%)",
                    )
                    a.spines.left.set_visible(False)
                    a.legend(
                        loc="lower center",
                        bbox_to_anchor=(0.5, 1.0),
                        ncol=2,
                        handlelength=1.25,
                    )
                else:
                    a.bar(
                        range(len(names)),
                        [counts[n] for n in names],
                        color=colors[: len(names)],
                    )
                if v == "counts":
                    tidy(a, names)
                    a.set_ylabel(
                        "Number of cells"
                        if visual is not None and k == "composition"
                        else "Observations"
                    )
    elif k in ("spatial", "coexpression"):
        x, y = col("x"), col("y")
        den = col("total")
        need((den > 0).all() and d["barcode"].is_unique)
        need(
            opts["features"] and (k == "spatial" or len(opts["features"]) == 2),
            "Identify the required spatial feature(s)",
        )
        u = np.log1p(1e4 * scale(d[opts["features"][0]]) / den)
        if k == "coexpression":
            z = np.log1p(1e4 * scale(d[opts["features"][1]]) / den)
        with Image.open(files["image"]) as original:
            im = original.copy()
        W, H = im.size
        need(
            [W, H] == opts["shape"]
            and x.min() >= 0
            and y.min() >= 0
            and x.max() < W
            and y.max() < H
        )
        if v == "relationship":
            bar(a.hexbin(u, z, gridsize=26, cmap="inferno", mincnt=1), "Spots")
            label(*opts["features"][:2])
        else:
            if v == "split":
                pic, a = axes()
                pic.imshow(im)
                pic.axis("off")
            if v == "registered":
                a.imshow(im)
            elif visual is not None and v in ("joint", "balance"):
                a.imshow(im, alpha=0.47, zorder=0)
                meta.setdefault("display_notes", []).append(
                    "Original registered tissue image displayed at 47% opacity behind the measurements."
                )
            a.set(xlim=(0, W), ylim=(H, 0), aspect="equal")
            a.axis("off")
            if v == "joint":
                state = (u > 0).astype(int) + 2 * (z > 0)
                if visual is not None:
                    domain_views.state_marks(
                        a,
                        x,
                        y,
                        state,
                        ["Neither", *opts["features"][:2], "Both"],
                        colors,
                        meta,
                        True,
                    )
                else:
                    for i, name in enumerate(
                        ["Neither", *opts["features"][:2], "Both"]
                    ):
                        a.scatter(
                            x[state == i],
                            y[state == i],
                            s=5,
                            color=["#CACDCF", blue, red, "#5C2584"][i],
                            label=name,
                            edgecolors="none",
                        )
                    key(a)
            elif v == "balance":
                lim = np.max(abs(u - z))
                bar(
                    a.scatter(
                        x,
                        y,
                        c=u - z,
                        s=5,
                        cmap="PuOr",
                        vmin=-lim,
                        vmax=lim,
                        edgecolors="none",
                    ),
                    " − ".join(opts["features"][:2]),
                )
            else:
                bar(
                    a.scatter(
                        x,
                        y,
                        c=u,
                        s=3 if v == "split" else 5,
                        cmap="viridis",
                        edgecolors="none",
                    ),
                    opts["features"][0] + "  ln(1 + CP10k)",
                )
        im.close()
    elif k in ("volcano", "ma", "multiplicity", "ranking"):
        need(d.id.is_unique)
        if v == "qq" and j.get("_v4"):
            d = d.copy()
            d["padj"] = d["pvalue"]
        valid = d[["padj", "pvalue", "baseMean", "log2FoldChange"]].notna().all(axis=1)
        meta["excluded"] = int((~valid).sum())
        d = d[valid].reset_index(drop=True)
        q, p, mu, fc = [
            scale(d[c]) for c in ("padj", "pvalue", "baseMean", "log2FoldChange")
        ]
        need(((q > 0) & (q <= 1) & (p > 0) & (p <= 1) & (mu > 0)).all())
        cut = (
            opts.get("alpha", 0.05)
            if k in ("multiplicity", "ranking")
            else opts["alpha"]
        )
        need(0 < cut < 1)
        e = -np.log10(q)
        mask = q <= cut if opts.get("alpha_inclusive") else q < cut
        if v == "effect":
            mask &= (
                abs(fc) >= opts["effect"]
                if opts.get("effect_inclusive", True)
                else abs(fc) > opts["effect"]
            )
        c = np.where(mask, np.where(fc > 0, red, blue), "#C7CBD2")
        if k in ("ma", "volcano"):
            meta.update(highlighted=int(mask.sum()))
        if k == "volcano":
            if v == "density":
                bar(
                    a.hexbin(fc, e, gridsize=54, mincnt=1, bins="log", cmap="magma"),
                    "Genes",
                )
            else:
                idx = mask.argsort()
                a.scatter(
                    fc[idx], e[idx], c=c[idx], s=3, rasterized=True, edgecolors="none"
                )
                a.axhline(-np.log10(cut), color=".25", lw=0.6, ls="--")
                if v == "effect":
                    for limit in [-opts["effect"], opts["effect"]]:
                        a.axvline(limit, color=".45", lw=0.6, ls="--")
            label("log2 fold change", "−log10 adjusted P")
        elif k == "ma":
            x = np.log10(mu)
            if v == "abundance":
                idx = mask.argsort()
                a.scatter(
                    x[idx], fc[idx], c=c[idx], s=3, rasterized=True, edgecolors="none"
                )
                a.axhline(0, c=".3", lw=0.6)
            else:
                bins = np.array_split(
                    x.argsort(kind="stable"), min(36, max(1, len(x) // 5))
                )
                centers = [np.median(x[i]) for i in bins]
                if v == "bands":
                    lo, m, hi = np.array(
                        [np.quantile(fc[i], [0.1, 0.5, 0.9]) for i in bins]
                    ).T
                    a.fill_between(centers, lo, hi, color=blue, alpha=0.25)
                    a.plot(centers, m, color=blue)
                else:
                    a.plot(centers, [np.median(abs(fc[i])) for i in bins], color=green)
            label(
                "log10 mean normalized count",
                (
                    "Median absolute log2 fold change"
                    if v == "dispersion"
                    else "log2 fold change"
                ),
            )
        elif k == "multiplicity":
            if v == "discoveries":
                th = np.linspace(0, 0.2, 200)
                a.step(th, np.searchsorted(np.sort(q), th), color=blue)
                label("Adjusted P cutoff", "Genes below cutoff")
            else:
                x = (
                    -np.log10((np.arange(len(q)) + 0.5) / len(q))
                    if v == "qq"
                    else -np.log10(p)
                )
                y = -np.log10(np.sort(p)) if v == "qq" else e
                a.plot([0, x.max()], [0, x.max()], color=".4", ls="--", lw=0.7)
                a.scatter(x, y, color=green, edgecolors="none", s=4, rasterized=True)
                label(
                    "Expected −log10 P" if v == "qq" else "−log10 P",
                    "Observed −log10 P" if v == "qq" else "−log10 adjusted P",
                )
        elif v == "waterfall":
            ordered = np.sort(fc)
            a.fill_between(np.arange(len(fc)), 0, ordered, color=blue)
            label("Gene rank", "log2 fold change")
        else:
            idx = (
                np.argsort(q)[:8]
                if v == "strongest"
                else np.r_[fc.argsort()[:4], fc.argsort()[-4:]]
            )
            names = d.symbol.fillna(d.id).iloc[idx] if "symbol" in d else d.id.iloc[idx]
            a.barh(range(len(idx)), fc[idx], color=np.where(fc[idx] > 0, red, blue))
            a.set_yticks(range(len(idx)), names)
            a.set_xlabel("log2 fold change")
    elif k in ("pca", "cluster", "similarity", "intersection"):
        need(d.id.is_unique)
        cols = d.columns[1:]
        names = ["S" + str(i + 1) for i in range(len(cols))]
        if visual is not None:
            mapped = opts.get("sample_labels", {})
            if mapped:
                need(
                    set(mapped) == set(cols) and len(set(mapped.values())) == len(cols),
                    "Ambiguous sample labels",
                )
                names = [str(mapped[c]) for c in cols]
            elif max(map(len, cols)) <= 14 and len(cols) <= 18:
                names = list(cols)
            if len(names) != len(set(names)):
                raise ValueError("Sample identity collision")
            meta.setdefault("display_notes", []).append(
                "Samples: "
                + ", ".join(
                    f"{n} = {c}" if n != c else str(c) for n, c in zip(names, cols)
                )
                + "."
            )
        meta["samples"] = dict(zip(names, cols))
        raw = scale(d[cols])
        need(raw.min() >= 0 and min(raw.shape) >= 3)
        m = np.log2(1 + raw)
        if k != "intersection":
            need((m.std(1) > 0).all())
            z = stats.zscore(m, axis=1)
        if k == "pca":
            u, s, t = np.linalg.svd(z.T, full_matrices=False)
            exp = s**2 / (s @ s)
            if v == "scores":
                xy = u[:, :2] * s[:2]
                if visual is not None and len(names) > len(colors):
                    raise ValueError(
                        "Provide sample grouping for this many scores, or use a labelled PCA workflow."
                    )
                for n, pt, c in zip(names, xy, colors):
                    a.scatter(*pt, c=c, s=22, edgecolors="none", label=n)
                a.legend(loc="center left", bbox_to_anchor=(1, 0.5), handlelength=1)
                for adj, fn in enumerate((a.set_xlim, a.set_ylim)):
                    x = u[:, adj] * s[adj]
                    fn(min(x) - 0.15 * np.ptp(x), max(x) + 0.15 * np.ptp(x))
                label(
                    *[f"PC{i + 1} ({100 * val:.1f}%)" for i, val in enumerate(exp[:2])]
                )
            elif v == "variance":
                a.bar(np.arange(len(s)) + 1, 100 * exp, color=blue)
                label("Principal component", "Explained variance (%)")
                if visual is not None:
                    stride = max(1, int(np.ceil(len(s) / (w / 10))))
                    ticks = np.arange(1, len(s) + 1, stride)
                    a.set_xticks(ticks, [f"PC{u}" for u in ticks])
                    a.set_xlabel("")
                    meta["variance_percent"] = (exp * 100).tolist()
            else:
                idx = np.argsort(abs(t[0]))[-8:]
                a.barh(
                    range(len(idx)), t[0, idx], color=np.where(t[0, idx] > 0, red, blue)
                )
                a.set_yticks(range(len(idx)), d.id.iloc[idx])
                a.set_xlabel("PC1 loading")
        elif k == "cluster" and visual is not None:
            gene_labels = opts.get("feature_labels", {})
            aliases = [str(gene_labels.get(str(g), g)) for g in d.id]
            need(
                len(set(aliases)) == len(aliases) and all(s.strip() for s in aliases),
                "Duplicate or empty feature labels",
            )
            domain_views.matrix(f, a, m, z, names, aliases, v, w, meta)
            meta["matrix_order"]["original_ids"] = dict(zip(aliases, map(str, d.id)))
        elif k == "cluster":
            rows = leaves_list(linkage(z, method="average"))
            idx = np.arange(len(cols))
            if v == "columns":
                a.remove()
                tree, a = f.subplots(2, 1, height_ratios=[1, 5])
                idx = dendrogram(
                    linkage(z.T, method="average"),
                    ax=tree,
                    no_labels=True,
                    above_threshold_color="black",
                    color_threshold=0,
                )["leaves"]
                tree.axis("off")
            values = (m if v == "raw" else z)[rows][:, idx]
            art = field(
                a,
                values,
                np.array(names)[idx],
                d.id.iloc[rows],
                "magma" if v == "raw" else "RdBu_r",
                **({} if v == "raw" else dict(vmin=-abs(z).max(), vmax=abs(z).max())),
            )
            if v == "columns":
                f.colorbar(art, ax=[tree, a], label="Row z score", shrink=0.7)
            else:
                bar(art, "log2(1 + count)" if v == "raw" else "Row z score")
        elif k == "similarity":
            if v == "tree":
                dendrogram(
                    linkage(m.T, method="average"),
                    ax=a,
                    labels=names,
                    leaf_font_size=7,
                    color_threshold=0,
                    above_threshold_color=blue,
                )
                a.set_ylabel("Euclidean distance")
            elif v == "correlation":
                bar(
                    field(
                        a,
                        np.ma.array(
                            np.corrcoef(m.T),
                            mask=np.triu(np.ones((len(names), len(names)), bool), 1),
                        ),
                        names,
                        names,
                        "PuOr_r",
                        vmin=-1,
                        vmax=1,
                    ),
                    "Pearson r",
                )
            else:
                bar(
                    field(a, cdist(m.T, m.T), names, names, "viridis"),
                    "Euclidean distance",
                )
        else:
            sets = (raw[:, :3] >= opts["threshold"]).astype(int)
            names = names[:3]
            if v == "exclusive":
                nums = sets @ np.array([1, 2, 4])
                a.bar(range(7), np.bincount(nums, minlength=8)[1:], color=green)
                tidy(
                    a,
                    [
                        "+".join(n for i, n in enumerate(names) if 2**i & k0)
                        for k0 in range(1, 8)
                    ],
                )
                a.set_ylabel("Exclusive genes")
            else:
                both = sets.T @ sets
                either = sets.sum(0)[:, None] + sets.sum(0) - both
                need(either.min() > 0)
                a.bar(
                    range(3),
                    [
                        (both if v == "inclusive" else both / either)[i, j]
                        for i, j in [(0, 1), (0, 2), (1, 2)]
                    ],
                    color=blue if v == "inclusive" else green,
                    width=0.64,
                )
                tidy(
                    a,
                    [f"{names[u]}, {names[vv]}" for u, vv in [(0, 1), (0, 2), (1, 2)]],
                )
                a.set_ylabel("Shared genes" if v == "inclusive" else "Jaccard index")

    elif k in ("survival", "followup"):
        days, event = scale(d.days), scale(d.event)
        need(
            d.id.is_unique
            and np.min(days) >= 0
            and set(event) <= {0, 1}
            and d.arm.notna().all()
        )
        names = opts.get("order") or list(d.arm.unique())
        from matplotlib.ticker import MaxNLocator

        ticks = MaxNLocator(nbins=5, integer=True).tick_values(0, days.max())
        ticks = ticks[(ticks >= 0) & (ticks <= days.max())].astype(int)
        need(len(ticks) > 1, "Choose a finer time unit")
        if v == "risk":
            a.remove()
            a, table = f.subplots(2, 1, height_ratios=[4, 1], sharex=True)
            a.tick_params(labelbottom=True)
            table.axis("off")
            table.set_xlim(-0.02 * ticks[-1], days.max() * 1.05)
            table.set_ylim(-0.4, len(names) + 0.3)
            table.text(0, len(names), "Number at risk")
        offset = 0
        for i, name in enumerate(names):
            ix = d.arm == name
            x, y = days[ix], event[ix]
            if v == "reverse":
                y = 1 - y
            times = np.unique(x)
            n = np.array([(x >= t).sum() for t in times])
            events = np.array([y[x == t].sum() for t in times])
            surv = np.cumprod(1 - events / n)
            if v == "exit":
                edges = np.linspace(0, days.max(), 13)
                a.stairs(
                    np.histogram(x[y == 1], edges)[0],
                    edges,
                    color=colors[i],
                    label=name + " events",
                )
                a.stairs(
                    np.histogram(x[y == 0], edges)[0],
                    edges,
                    color=colors[i],
                    ls="--",
                    label=name + " censored",
                )
                continue
            if v == "rug":
                ix = x.argsort()
                for u, r in enumerate(ix):
                    a.hlines(
                        u + offset,
                        0,
                        x[r],
                        colors=colors[i],
                        label=name if u == 0 else None,
                        lw=0.45,
                    )
                a.scatter(
                    x[ix],
                    offset + np.arange(len(ix)),
                    c=colors[i],
                    s=np.where(y[ix] == 1, 6, 0),
                    edgecolors="none",
                )
                offset += len(ix)
                continue
            out = (
                np.cumsum(events / n)
                if v == "hazard"
                else 1 - surv if v == "loss" else surv
            )
            a.step(
                np.r_[0, times],
                np.r_[0 if v in ("loss", "hazard") else 1, out],
                where="post",
                color=colors[i],
                label=name,
            )
            if v in ("km", "risk"):
                pos = np.searchsorted(times, x[y == 0])
                a.scatter(
                    times[pos],
                    out[pos],
                    marker="+",
                    linewidths=0.65,
                    s=13,
                    color=colors[i],
                )
            if v == "risk":
                table.text(
                    -0.055 * ticks[-1],
                    len(names) - i - 1,
                    name,
                    ha="right",
                    clip_on=False,
                )
                for t in ticks:
                    table.text(t, len(names) - i - 1, str((x >= t).sum()), ha="center")
                a.set_xticks(ticks)
        key(a)
        label(
            "Time (" + opts.get("time_unit", "days") + ")",
            dict(
                reverse="Follow-up probability",
                exit="Exits per interval",
                rug="Participant index",
                loss="1 − survival probability",
                hazard="Cumulative hazard",
            ).get(v, "Survival probability"),
        )
    elif k in ("roc", "calibration", "classification", "forest", "precision"):
        y, p = scale(d.y), scale(d.score)
        need(set(y) == {0, 1} and np.min(p) >= 0 and np.max(p) <= 1)
        reverse_score = k == "roc" and opts.get("direction") == "lower"
        if k == "roc" and opts.get("positive", 1) == 0:
            y = 1 - y
        idx = np.argsort(p if reverse_score else -p)
        x = p[idx]
        take = np.r_[x[1:] != x[:-1], True]
        tp = np.cumsum(y[idx])[take]
        fp = np.cumsum(1 - y[idx])[take]
        sens = tp / tp[-1]
        fpr = fp / fp[-1]
        ppv = tp / (fp + tp)
        share = (fp + tp) / len(y)
        if k == "roc":
            if v == "curve":
                a.plot([0, 1], [0, 1], ls="--", c=".5", lw=0.7)
                a.plot(np.r_[0, fpr], np.r_[0, sens], color=blue)
                label("False positive rate", "Sensitivity")
            elif v == "threshold":
                a.step(x[take], sens, color=blue, label="Sensitivity", where="pre")
                a.step(x[take], 1 - fpr, color=red, label="Specificity", where="pre")
                label("Score threshold", "Fraction")
                key()
            else:
                a.plot(x[take], sens - fpr, color=green)
                label("Score threshold", "Youden index")
        elif k == "precision":
            if v == "pr":
                a.step(sens, ppv, where="pre", color=blue)
                a.axhline(y.mean(), color=".4", ls="--", lw=0.6)
                label("Recall", "Precision")
            elif v == "lift":
                a.plot(share, ppv / y.mean(), color=green)
                label("Selected fraction", "Lift")
            else:
                a.plot([0, 1], [0, 1], color=".4", ls="--")
                a.plot(np.r_[0, share], np.r_[0, sens], color=red)
                label("Selected fraction", "Positive fraction captured")
        elif k == "calibration":
            bins = np.array_split(idx[::-1], min(10, max(1, len(p) // 10)))
            if visual is not None and v in ("reliability", "error"):
                # An equal score must always go into one bin. Collapse coincident boundaries.
                order = np.argsort(p, kind="stable")
                cuts = np.searchsorted(
                    p[order],
                    p[order][np.cumsum(list(map(len, bins)))[:-1] - 1],
                    side="right",
                )
                bins = np.split(order, np.unique(cuts[cuts < len(p)]))
                meta["risk_bins"] = [
                    dict(n=len(b), low=float(p[b].min()), high=float(p[b].max()))
                    for b in bins
                ]
                meta.setdefault("display_notes", []).append(
                    "Risk bins are ordered by predicted probability. Equal predictions share a bin."
                )
            x = np.array([p[i].mean() for i in bins])
            z = np.array([y[i].mean() for i in bins])
            if v == "reliability":
                a.plot([0, 1], [0, 1], c=".45", ls="--", lw=0.65)
                a.plot(x, z, marker="o", c=blue)
                label("Mean predicted probability", "Observed proportion")
                if visual is not None:
                    domain_views.bounded_pair(
                        a, x, z, visual.get("full_domain", False), meta
                    )
            elif v == "error":
                a.bar(np.arange(len(z)) + 1, z - x, color=np.where(z > x, red, blue))
                label("Predicted risk bin", "Observed − expected")
            else:
                a.plot(p[idx[::-1]], np.cumsum((y - p)[idx[::-1]]), color=green)
                label("Predicted probability", "Cumulative residual")
        elif k == "classification":
            cutoff = opts["cutoff"]
            need(0 < cutoff < 1)
            pred = p >= cutoff
            m = np.array(
                [[(pred[y == i] == j0).sum() for j0 in range(2)] for i in range(2)]
            )
            if v == "scores":
                for i in range(2):
                    a.hist(
                        p[y == i],
                        np.linspace(0, 1, 16),
                        histtype="step",
                        label=["Negative", "Positive"][i],
                        color=colors[i],
                    )
                a.axvline(cutoff, color="black", ls="--")
                label("Predicted probability", "Observations")
                key()
            elif v == "rates":
                t = m[:, 1] / m.sum(1)
                a.bar([0, 1], t, color=red, label="Predicted positive")
                a.bar([0, 1], 1 - t, bottom=t, color=blue, label="Predicted negative")
                tidy(a, ["Negative", "Positive"])
                label("Observed class", "Proportion")
                key()
            else:
                bar(
                    field(
                        a, m, ["Negative", "Positive"], ["Negative", "Positive"], "PuBu"
                    ),
                    "Count",
                )
                label("Predicted class", "Observed class")
        else:
            names = list(d.group.unique())
            for i, g in enumerate(names):
                sub = d.group == g
                n = sub.sum()
                prop = y[sub].mean()
                mu = p[sub].mean()
                h = 1.96**2 / n
                center = (prop + h / 2) / (1 + h)
                half = 1.96 * np.sqrt(prop * (1 - prop) / n + h / (4 * n)) / (1 + h)
                if v == "observed":
                    a.bar(
                        i - 0.19,
                        prop,
                        width=0.36,
                        color=blue,
                        label="Observed" if i == 0 else None,
                    )
                    a.bar(
                        i + 0.19,
                        mu,
                        width=0.36,
                        color=red,
                        label="Predicted" if i == 0 else None,
                    )
                else:
                    base = mu if v == "residual" else 0
                    a.hlines(i, center - half - base, center + half - base, color=blue)
                    a.scatter(
                        prop - base, i, marker="s", color=blue, s=20, edgecolors="none"
                    )
            if v == "observed":
                tidy(a, names)
                key()
                a.set_ylabel("Proportion")
            else:
                a.set_yticks(range(len(names)), names)
                a.set_ylim(-0.6, len(names) - 0.4)
                a.set_xlabel(
                    ("Observed − expected" if v == "residual" else "Proportion")
                    + " (95% CI)"
                )
                if v == "residual":
                    a.axvline(0, color=".4", ls="--")
    elif k in ("field", "profile", "pixels", "blot", "registration"):
        raw = np.asarray(Image.open(files["image"]))
        if raw.ndim == 3:
            raw = raw[:, :, opts["plane"]]
        x0, y0, x1, y1 = opts.get("box", [0, 0, raw.shape[1], raw.shape[0]])
        need(0 <= x0 < x1 <= raw.shape[1] and 0 <= y0 < y1 <= raw.shape[0])
        crop = raw[y0:y1, x0:x1]
        low, high = opts["range"]
        need(high > low)

        def plate(ax, picture, border=False):
            if picture.ndim == 2:
                ax.imshow(
                    picture, cmap="gray", vmin=low, vmax=high, interpolation="none"
                )
            else:
                ax.imshow(picture, interpolation="none")
            ax.set(xticks=[], yticks=[])
            ax.spines[:].set_visible(border)

        if v in ("framed", "full", "detail", "merge", "separate"):
            data = raw if v == "full" else crop
            f.set_figheight(
                w / 25.4 * data.shape[0] / data.shape[1] / (2 if v == "separate" else 1)
                + (0.38 if k == "registration" else 0.12)
            )
        if k in ("field", "blot"):
            if v in ("context", "linked"):
                big, detail = axes(vertical=v == "linked")
                plate(big, raw)
                big.add_patch(
                    Rectangle(
                        (x0 - 0.5, y0 - 0.5),
                        x1 - x0,
                        y1 - y0,
                        fill=False,
                        lw=0.75,
                        ec=red,
                    )
                )
                plate(detail, crop, k == "blot")
            elif v == "projection":
                big, curve = axes(vertical=True)
                plate(big, crop, True)
                curve.plot(np.arange(x0, x1), crop.mean(0), color=blue)
                curve.set(xlabel="Column (px)", ylabel="Mean intensity")
            else:
                plate(a, raw if v == "full" else crop, k == "blot")
        elif k == "profile":
            if v == "vertical":
                a.plot(np.median(crop, axis=1), np.arange(y0, y1), color=blue)
                a.invert_yaxis()
                label("Median intensity", "Row (px)")
            else:
                t = np.arange(x0, x1)
                if v == "envelope":
                    q = np.quantile(crop, [0.25, 0.5, 0.75], axis=0)
                    a.fill_between(t, q[0], q[2], color=blue, alpha=0.25)
                    a.plot(t, q[1], color=blue)
                else:
                    a.plot(t, crop.mean(0), color=blue)
                label(
                    "Column (px)",
                    "Mean intensity" if v == "mean" else "Median intensity",
                )
        elif k == "pixels":
            if v == "bins":
                a.hist(crop.flatten(), bins=64, color=blue)
                label("Intensity", "Pixels")
            elif v == "spatial":
                h = np.array(
                    [
                        np.histogram(row, 64, range=(raw.min(), raw.max()))[0]
                        for row in crop
                    ]
                )
                bar(
                    a.pcolormesh(
                        np.linspace(raw.min(), raw.max(), 65),
                        np.arange(y0, y1 + 1),
                        h,
                        cmap="inferno",
                        rasterized=True,
                    ),
                    "Pixels per bin",
                )
                a.invert_yaxis()
                label("Intensity", "Row (px)")
            else:
                cdf(a, crop.flatten(), red, True)
                label("Intensity", "Fraction above")
        else:
            sec = np.asarray(Image.open(files["other"]))
            if sec.ndim == 3:
                sec = sec[:, :, opts["other_plane"]]
            need(opts["registered"] is True and raw.shape == sec.shape)
            b = sec[y0:y1, x0:x1]
            otherlow, otherhigh = opts["second_range"]
            need(otherhigh > otherlow)
            u = np.clip((crop.astype(float) - low) / (high - low), 0, 1)
            z = np.clip((b.astype(float) - otherlow) / (otherhigh - otherlow), 0, 1)
            first = u[:, :, None] * np.array(opts["rgb"][0])
            second = z[:, :, None] * np.array(opts["rgb"][1])
            if v == "separate":
                for p, im, t in zip(axes(), [first, second], (xl, yl)):
                    plate(p, im)
                    p.set_title(t)
            elif v == "merge":
                plate(a, np.minimum(1, first + second))
                if j.get("version") == 5:
                    # Adjacent channel names use measured channel hues. No extra key boxes.
                    for text, x, c, align in [
                        (xl, 0.485, opts["rgb"][0], "right"),
                        (yl, 0.515, opts["rgb"][1], "left"),
                    ]:
                        c = np.asarray(c, float)
                        ink = c * min(
                            1, 0.45 / max(0.05, float(c @ [0.2126, 0.7152, 0.0722]))
                        )
                        a.text(
                            x,
                            1.02,
                            text,
                            transform=a.transAxes,
                            ha=align,
                            va="bottom",
                            color=ink,
                            fontsize=7,
                            fontweight="bold",
                        )
                else:
                    a.set_title(xl + "   " + yl)
            else:
                bar(
                    a.hexbin(
                        crop.ravel(),
                        b.ravel(),
                        gridsize=50,
                        mincnt=1,
                        bins="log",
                        cmap="inferno",
                    ),
                    "Pixels",
                )
                label(xl, yl)
    elif k in ("backbone", "residue", "contact", "geometry"):
        if __package__:
            from .plates import chain
        else:
            from plates import chain
        coords = chain(files["pdb"], opts["chain"])
        ids = np.array(sorted(coords))
        m = scale([coords[n][1] for n in ids])
        i = opts["site"]
        need(coords[i][0] == opts["residue"])
        D = cdist(m, m)
        allowed = np.abs(ids[:, None] - ids[None, :]) > 1
        neighbors = (D < opts["radius"]) & allowed
        if k == "backbone":
            for p, j0 in zip(axes() if v == "views" else [a], [0, 1]):
                from matplotlib.collections import LineCollection

                xy = m[:, j0 : j0 + 2]
                seg = np.stack([xy[:-1], xy[1:]], axis=1)
                keep = np.diff(ids) == 1
                p.add_collection(
                    LineCollection(
                        seg[keep],
                        colors=plt.cm.viridis(np.linspace(0.08, 0.93, keep.sum())),
                        lw=1.55,
                    )
                )
                p.autoscale()
                p.axis("off")
                p.set_aspect("equal")
                if v == "ends":
                    order = np.argsort([xy[0, 0], xy[-1, 0]])
                    for t, txt in [(0, "First"), (-1, "Last")]:
                        p.annotate(
                            txt + " " + str(ids[t]),
                            xy[t],
                            xytext=(
                                (-0.06 if order[0] == abs(t) else 1.06),
                                np.clip(
                                    (xy[t, 1] - p.get_ylim()[0]) / np.ptp(p.get_ylim()),
                                    0.06,
                                    0.94,
                                ),
                            ),
                            ha="right" if order[0] == abs(t) else "left",
                            va="center",
                            textcoords="axes fraction",
                            arrowprops={"arrowstyle": "-", "lw": 0.7},
                        )
        elif k == "residue":
            dist = D[ids == i][0]
            if v == "distances":
                for piece in np.split(
                    np.arange(len(ids)), np.where(np.diff(ids) > 1)[0] + 1
                ):
                    a.plot(ids[piece], dist[piece], c=blue)
                label("Residue number", "Distance to " + str(i) + " (Å)")
            elif v == "nearest":
                idx = np.argsort(np.where(abs(ids - i) > 1, dist, np.inf))[:8]
                a.bar(range(len(idx)), dist[idx], color=green)
                tidy(a, [coords[x][0] + str(x) for x in ids[idx]])
                a.set_ylabel("Distance to " + str(i) + " (Å)")
            else:
                mask = dist < opts["radius"]
                x, y, z = m[mask].T
                art = a.scatter(x, y, c=z, s=32, cmap="viridis", edgecolors="none")
                a.scatter(*coords[i][1][:2], c=red, s=60, marker="*", edgecolors="none")
                bar(art, "Z (Å)")
                label("X (Å)", "Y (Å)")
                a.set_aspect("equal")
        elif k == "contact":
            if v == "degree":
                a.bar(ids, neighbors.sum(1), width=1, color=green)
                label("Residue number", "Nonlocal contacts")
            else:
                pic = field(
                    a,
                    D if v == "matrix" else neighbors,
                    None,
                    None,
                    "magma_r" if v == "matrix" else "Greys",
                )
                a.set_aspect("equal")
                if v == "matrix":
                    bar(pic, "Distance (Å)")
                label("Resolved index", "Resolved index")
        else:
            delta = np.diff(m, axis=0)
            ok = np.diff(ids) == 1
            unit = delta / np.linalg.norm(delta, axis=1)[:, None]
            if v == "step":
                a.scatter(
                    ids[:-1][ok],
                    np.linalg.norm(delta, axis=1)[ok],
                    s=6,
                    c=blue,
                    edgecolors="none",
                )
                label("Residue number", "Cα separation (Å)")
            elif v == "bend":
                use = ok[1:] & ok[:-1]
                angle = np.degrees(
                    np.arccos(np.clip((-unit[1:] * unit[:-1]).sum(1), -1, 1))
                )
                a.scatter(ids[1:-1][use], angle[use], s=6, c=green, edgecolors="none")
                label("Residue number", "Virtual bond angle (°)")
            else:
                use = ok[:-2] & ok[1:-1] & ok[2:]
                normals = np.cross(unit[:-1], unit[1:])
                angles = np.degrees(
                    np.arctan2(
                        (np.cross(normals[:-1], normals[1:]) * unit[1:-1]).sum(1),
                        (normals[:-1] * normals[1:]).sum(1),
                    )
                )
                a.hist(angles[use], bins=np.arange(-180, 181, 15), color=blue)
                label("Virtual dihedral (°)", "Count")
    elif k in ("response", "standard", "cycle", "variability"):
        x, y = col("x"), col("y")
        label(xl, yl)
        dx = np.diff(x)
        if k == "cycle":
            need(dx.min() < 0 < dx.max())
            if v == "loop":
                a.plot(x, y, c=blue, lw=0.7)
            elif v == "branch":
                from matplotlib.collections import LineCollection

                arr = np.column_stack([x, y])
                segments = np.stack([arr[:-1], arr[1:]], axis=1)
                for mask, c, n in (
                    (dx >= 0, blue, "Forward"),
                    (dx < 0, red, "Reverse"),
                ):
                    a.add_collection(
                        LineCollection(segments[mask], colors=c, lw=0.8, label=n)
                    )
                a.autoscale()
                key()
            else:
                p, b = axes(vertical=True)
                for axis, s, lab in ((p, x, xl), (b, y, yl)):
                    axis.plot(s, c=blue, lw=0.75)
                    axis.set_ylabel(lab)
                b.set_xlabel("Acquisition index")
        elif k == "standard":
            need(dx.min() > 0)
            if v == "levels":
                a.scatter(x, y, s=14, color=blue, edgecolors="none")
            elif v == "sensitivity":
                a.bar(
                    (x[1:] + x[:-1]) / 2, np.diff(y) / dx, width=0.92 * dx, color=green
                )
                a.set_ylabel(opts["ratio"])
            else:
                slope, offset = np.polyfit(x, y, 1)
                meta.update(slope=float(slope), intercept=float(offset))
                a.scatter(x, y - (slope * x + offset), c=red, s=18, edgecolors="none")
                a.axhline(0, c=".45", lw=0.6)
                a.set_ylabel("Residual in " + yl)
        else:
            gap = opts["maxgap"]
            need(dx.min() > 0 and gap > 0)
            use = dx <= gap
            if v in ("trace", "change"):
                line(a, x, y if v == "trace" else y - y[0], gap, lw=0.78, c=blue)
                if v == "change":
                    a.set_ylabel("Change in " + yl)
            elif v == "slope":
                a.scatter(
                    ((x[:-1] + x[1:]) / 2)[use],
                    (np.diff(y) / dx)[use],
                    s=4,
                    color=blue,
                    edgecolors="none",
                )
                a.set_ylabel(opts["ratio"])
            elif v == "lag":
                a.scatter(
                    x=y[:-1][use],
                    y=y[1:][use],
                    s=5,
                    c=green,
                    edgecolors="none",
                    alpha=0.67,
                )
                label(yl + " at t", yl + " at next reading")
            elif v == "increments":
                a.hist(np.diff(y)[use], bins=45, color=blue)
                label("Change in " + yl, "Count")
            else:
                span = opts["window"]
                for piece in np.split(np.arange(len(y)), np.where(~use)[0] + 1):
                    if len(piece) >= span:
                        a.plot(
                            x[piece],
                            pd.Series(y[piece]).rolling(span).std(),
                            lw=0.8,
                            color=green,
                        )
                a.set_ylabel("Rolling SD of " + yl)
    else:
        raise ValueError("Unknown family")
    # LogFormatterMathtext reduces exponents below the working point-size floor.
    # Use true numeric tick labels at the same locations, including colorbars.
    from matplotlib.ticker import FuncFormatter, NullFormatter

    for axis in f.axes:
        for scale_axis in (axis.xaxis, axis.yaxis):
            if scale_axis.get_scale() == "log":
                scale_axis.set_major_formatter(
                    FuncFormatter(lambda value, _: f"{value:g}")
                )
                scale_axis.set_minor_formatter(NullFormatter())
    if __package__:
        from .library_policy import trace
    else:
        from library_policy import trace
    meta["basis"] = trace(k, v)
    if decision and "table" in files:
        if k == "markers":
            meta["fraction_detected"] = fraction.tolist()
            meta["feature_order"] = feats
            meta["group_order"] = names
            meta["group_sizes"] = [int(counts[n]) for n in names]
        if k in ("paired", "change"):
            meta["pairs"] = len(d)
            meta["direction"] = [xl, yl]
            meta["delta"] = dy.tolist()
        if k in ("composition", "identity", "feature"):
            meta["counts"] = {str(n): int(counts[n]) for n in names}
        if k == "column":
            meta["summaries"] = [
                dict(
                    mean=float(g.mean()),
                    sd=float(g.std(ddof=1)),
                    median=float(np.median(g)),
                    low=float(g.min()),
                    high=float(g.max()),
                )
                for g in groups
            ]
        if k in ("trajectory", "availability", "dose", "kinetics"):
            meta["time_or_dose"] = tab.columns.tolist()
            meta["denominator"] = len(tab)
        if k in ("response", "variability"):
            meta["gaps"] = np.flatnonzero(~use).tolist()
    if decision:
        from matplotlib.collections import PathCollection

        applied = []
        for i, ax in enumerate(f.axes):
            if ax.get_label() == "<colorbar>":
                continue
            if k == "blot":
                for edge in ax.spines.values():
                    edge.set_linewidth(style["line_width_pt"])
            for n, stroke in enumerate(ax.lines):
                if (
                    stroke.get_linestyle() == "-"
                    and len(stroke.get_xdata()) > 1
                    and stroke.get_linewidth() >= 0.6
                ):
                    stroke.set_linewidth(style["line_width_pt"])
                    applied.append([i, "stroke", n, stroke.get_linewidth()])
            for n, art in enumerate(list(ax.collections) + list(ax.images)):
                from matplotlib.collections import LineCollection

                if isinstance(art, LineCollection) and (k, v) in (
                    ("backbone", "trace"),
                    ("backbone", "ends"),
                    ("similarity", "tree"),
                ):
                    art.set_linewidth(style["line_width_pt"])
                    applied.append([i, "collection stroke", n, style["line_width_pt"]])
                if (
                    style.get("cmap")
                    and art.get_array() is not None
                    and np.ndim(art.get_array()) <= 2
                ):
                    if k == "markers" and v == "dots":
                        art.set_cmap(
                            ListedColormap(
                                plt.get_cmap(style["cmap"])(np.linspace(0.27, 1, 256)),
                                name=style["cmap"] + "_trimmed",
                            )
                        )
                    else:
                        if not (visual is not None and k == "cluster"):
                            art.set_cmap(style["cmap"])
                    applied.append([i, "cmap", n, art.get_cmap().name])
                if (
                    isinstance(art, PathCollection)
                    and len(art.get_sizes()) == 1
                    and k
                    in (
                        "column",
                        "association",
                        "identity",
                        "feature",
                        "spatial",
                        "paired",
                        "change",
                        "standard",
                        "kinetics",
                        "ma",
                        "multiplicity",
                        "volcano",
                        "pca",
                        "coexpression",
                        "geometry",
                        "response",
                        "variability",
                        "parent",
                    )
                ):
                    size = style["point_area_pt2"]
                    if k in ("identity", "feature"):
                        if visual is None:
                            size = min(size, max(0.08, 8500 / len(d)))
                    if getattr(art, "_keep_visual_size", False):
                        continue
                    art.set_sizes([size])
                    art.set_edgecolor("none")
                    applied.append([i, "points", n, float(art.get_sizes()[0])])
            if (
                not hasattr(ax, "_bfw_categories")
                and style.get("tick_angle")
                and k
                in (
                    "cluster",
                    "similarity",
                    "markers",
                    "intersection",
                )
            ):
                rotate(ax)
        meta["basis"] = {
            "type": decision["basis"],
            "objects": applied,
            "actual_aspect": f.get_figheight() / f.get_figwidth(),
        }
    if visual is not None:
        domain_views.finish(f, j, meta)
    if not decision:
        tick_layout.fit(f)
    return f, meta
