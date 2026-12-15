"""Linked readouts using stored contrasts, lane maps, structures and calibrated axes."""

import numpy as np
from PIL import Image

if __package__:
    from .figure_data import verify_points
    from .information import lane_labels, plan
    from .publication import new_figure
    from .studies import need, numbers, table, unique
else:
    from figure_data import verify_points
    from information import lane_labels, plan
    from publication import new_figure
    from studies import need, numbers, table, unique


def differential(files, j, w):
    data = table(files["data"], ["id"])
    unique(data, "id")
    ref = {r["id"]: r for r in data}
    selected = table(files["heat"], ["id"])
    unique(selected, "id")
    metadata = table(files["samples"], ["Run", "dex"])
    unique(metadata, "Run")
    arms = j["conditions"]
    need(
        len(arms) == 2
        and len(set(arms)) == 2
        and set(arms) == {r["dex"] for r in metadata},
        "Contrast mismatch",
    )
    metadata.sort(key=lambda r: arms.index(r["dex"]))
    cols = [r["Run"] for r in metadata]
    need(
        set(cols) == set(selected[0]) - {"id"}
        and all(r["id"] in ref for r in selected),
        "Heatmap sample or gene mismatch",
    )
    ids = [r["id"] for r in selected]
    gene = j["gene"]
    need(gene in ids, "Target absent from normalized table")
    rows = [
        r
        for r in data
        if r["padj"] not in ["NA", ""] and r["log2FoldChange"] not in ["NA", ""]
    ]
    lfc = numbers(r["log2FoldChange"] for r in rows)
    q = numbers(r["padj"] for r in rows)
    need(
        ((q > 0) & (q <= 1)).all(),
        "Invalid or zero adjusted p. Provide an explicit censoring convention",
    )
    y = -np.log10(q)
    norm = numbers([r[k] for k in cols] for r in selected)
    need((norm >= 0).all(), "Negative normalized counts")
    a = np.log2(norm + 1)
    sd = a.std(1, ddof=1)
    need((sd > 0).all(), "Constant rows cannot be standardized")
    z = (a - a.mean(1, keepdims=True)) / sd[:, None]
    cutoff = float(j["alpha"])
    need(0 < cutoff < 1, "Unusable adjusted p threshold")
    mask = q < cutoff
    hi = mask & (lfc > 0)
    lo = mask & (lfc < 0)
    full = w >= 132
    fig = new_figure(w, 76 if full else 173, layout="constrained")
    ax, heat, spot = (
        fig.subplots(1, 3, width_ratios=[1.25, 1, 0.82])
        if full
        else fig.subplots(3, 1, height_ratios=[1, 1.55, 0.86])
    )
    for group, c in [(~(hi | lo), "#BEBEBE"), (lo, "#426189"), (hi, "#B04B35")]:
        if not group.any():
            continue
        pts = ax.scatter(lfc[group], y[group], s=2.3, c=c, lw=0, rasterized=True)
        verify_points(pts, np.column_stack([lfc[group], y[group]]))
    ax.set(xlabel="log2 fold change", ylabel="−log10 adjusted P")
    ax.axhline(-np.log10(cutoff), color=".35", lw=0.55, ls="--")
    ax.margins(x=0.07, y=0.06)
    limit = float(np.max(abs(z)))
    # Numerical cells, not a raster photograph.
    mesh = heat.pcolormesh(z, cmap="RdBu_r", vmin=-limit, vmax=limit)
    heat.invert_yaxis()
    labels = [
        ref[k]["symbol"] if ref[k].get("symbol") not in ("", "NA", None) else k
        for k in ids
    ]
    need(len(set(labels)) == len(labels), "Resolve duplicate symbols")
    heat.set_yticks(np.arange(len(ids)) + 0.5, labels)
    n = sum(r["dex"] == arms[0] for r in metadata)
    heat.set_xticks(
        [n / 2, n + (len(cols) - n) / 2], j["labels"], rotation=35, ha="right"
    )
    heat.axvline(n, color="white", lw=1)
    heat.spines[:].set_visible(False)
    heat.tick_params(length=0)
    fig.colorbar(
        mesh,
        ax=heat,
        orientation="horizontal",
        shrink=0.95,
        aspect=15,
        pad=0.04,
        label="Row z score",
    )
    vals = norm[ids.index(gene)]
    matched = "cell" in metadata[0]
    if matched:
        pairs = {}
        for meta, v in zip(metadata, vals):
            rec = pairs.setdefault(meta["cell"], {})
            need(meta["dex"] not in rec, "Duplicate matched library")
            rec[meta["dex"]] = v
        offsets = dict(
            zip(
                pairs, np.linspace(-0.17, 0.17, len(pairs)) if len(pairs) > 1 else [0.0]
            )
        )
        for cell, rec in pairs.items():
            need(set(rec) == set(arms), "Incomplete pair")
            spot.plot(
                np.array([0, 1]) + offsets[cell],
                [rec[k] for k in arms],
                lw=0.6,
                color=".6",
            )
    for k in range(2):
        part = vals[:n] if k == 0 else vals[n:]
        x = (
            k + np.linspace(-0.21, 0.21, len(part))
            if "cell" not in metadata[0] and len(part) > 1
            else np.full(len(part), k)
        )
        if matched:
            x = np.array(
                [k + offsets[r["cell"]] for r in metadata if r["dex"] == arms[k]]
            )
        pt = spot.scatter(
            x,
            part,
            s=18,
            facecolors="#3F4953" if k == 0 else "#AB3C56",
            edgecolors="none",
            lw=0,
            zorder=3,
        )
        verify_points(pt, np.column_stack([x, part]))
    spot.set_xticks([0, 1], j["labels"], rotation=35, ha="right")
    spot.set(
        xlim=(-0.38, 1.38), ylabel="Normalized counts", title=labels[ids.index(gene)]
    )
    spot.margins(y=0.09)
    return fig, dict(
        input_rows=len(data),
        finite=len(q),
        omitted=len(data) - len(q),
        up=int(hi.sum()),
        down=int(lo.sum()),
        alpha=cutoff,
        comparison=arms[::-1],
        samples=cols,
        gene=gene,
        values=vals.tolist(),
        heat_ids=ids,
        heat_limit=limit,
    )


def distribution(files, j, w):
    rows = table(files["data"], [j["group"]])
    groups = j["palette"]
    need(set(groups) == {r[j["group"]] for r in rows}, "Group mismatch")
    fig = new_figure(w, 65 if w < 120 else 77, layout="constrained")
    ax = fig.subplots()
    counts = {}
    sizes = []
    for i, (key, c) in enumerate(groups.items()):
        subset = [r for r in rows if r[j["group"]] == key]
        valid = [
            r for r in subset if all(r[k] not in ("NA", "") for k in [j["x"], j["y"]])
        ]
        xy = numbers([r[j["x"]], r[j["y"]]] for r in valid)
        data, mult = np.unique(xy, axis=0, return_counts=True)
        radius = 12 * mult
        sizes.extend(mult.tolist())
        p = ax.scatter(
            *data.T,
            s=radius,
            marker=["o", "^", "s", "D"][i % 4],
            facecolors=c,
            edgecolors="none",
            lw=0,
            label=key,
        )
        verify_points(p, data)
        counts[key] = dict(rows=len(subset), complete=len(valid), locations=len(data))
    ax.margins(x=0.09, y=0.09)
    ax.legend(
        loc="lower center",
        bbox_to_anchor=(0.5, 1.01),
        ncol=min(len(groups), 3),
        handletextpad=0.3,
        columnspacing=0.8,
        markerscale=0.9,
    )
    ax.set(xlabel=j["xlabel"], ylabel=j["ylabel"])
    return fig, dict(groups=counts, max_multiplicity=max(sizes))


def blot(files, j, w):
    im = np.asarray(Image.open(files["image"]).convert("RGB"))
    h, b = im.shape[:2]
    need(
        [b, h] == j["image_size"] and j["orientation"] == "as supplied",
        "Unexpected image dimensions or orientation",
    )
    lanes = j["lanes"]
    x = numbers(a["x"] for a in lanes)
    need(
        (np.diff(x) > 0).all()
        and x[0] >= 0
        and x[-1] < b
        and all(a["label"].strip() for a in lanes),
        "Check lane order and labels",
    )
    need(len({a["id"] for a in lanes}) == len(lanes), "Duplicate lane ID")
    marks = j.get("kda", [])
    if marks:
        mass, ys = numbers(marks).T
        need(
            (np.diff(mass) < 0).all()
            and (mass > 0).all()
            and (np.diff(ys) > 0).all()
            and ys.min() >= 0
            and ys.max() < h,
            "Ladder order",
        )
    if j.get("splices"):
        raise ValueError(
            "Provide a continuous source image or annotate each separate acquisition"
        )
    width = min(w - 13 if marks else w - 5, b * 25.4 / 301)
    height = width * h / b
    plan("blot", j)
    runs = lane_labels(
        [dict(a, x=float(v)) for a, v in zip(lanes, x)], j.get("group_runs", False)
    )
    centers = [(lo + hi) / 2 for lo, hi, _ in runs]
    names = [label for _, _, label in runs]
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextToPath

    # Check the actual font at print size before rotating dense lane labels.
    font = FontProperties(size=7)
    path = TextToPath()

    def span(label):
        return (
            max(
                path.get_text_width_height_descent(line, font, False)[0]
                for line in label.splitlines()
            )
            * 25.4
            / 72
            + 1.2
        )

    def fits(lines):
        sizes = [span(label) for label in lines]
        return all(
            gap >= (a + c) / 2
            for gap, a, c in zip(np.diff(centers) * width / b, sizes, sizes[1:])
        ) and all(
            min(v + 0.5, b - 0.5 - v) * width / b >= size / 2
            for v, size in zip(centers, sizes)
        )

    rotate = not fits(names)
    if rotate and all("\n" not in v for v in names):
        wrapped = [label.replace(" ", "\n", 1) for label in names]
        if fits(wrapped):
            names, rotate = wrapped, False
    head = (
        max(12, max(map(span, names)) + 5)
        if rotate
        else 5 + 3.2 * max(len(v.splitlines()) for v in names)
    )
    top = 5 if marks else 2
    fig = new_figure(w, height + head + top, layout="none")
    ax = fig.add_axes(
        [
            ((w - width) / 2 + (3 if marks else 0)) / w,
            head / (height + head + top),
            width / w,
            height / (height + head + top),
        ]
    )
    ax.imshow(im, interpolation="none")
    ax.set_xticks(centers, names, rotation=90 if rotate else 0, va="top", fontsize=7)
    ax.tick_params(axis="x", pad=4, length=0)
    for lo, hi, _ in runs:
        if hi > lo:
            ax.plot(
                [lo, hi],
                [-0.9 / height] * 2,
                transform=ax.get_xaxis_transform(),
                color="black",
                linewidth=0.6,
                clip_on=False,
            )
    if marks:
        ax.set_yticks(ys, [f"{v:g}" for v in mass])
        ax.text(
            -0.015,
            1.02,
            "kDa",
            transform=ax.transAxes,
            ha="right",
            va="bottom",
            size=6.5,
        )
    else:
        ax.set_yticks([])
    ax.spines[:].set_visible(False)
    return fig, dict(
        pixels=[b, h],
        lanes=lanes,
        kda=marks,
        quantification="not supplied",
        orientation="as supplied",
    )


def structure(files, j, w):
    pid = j["pdb"].upper()
    lines = files["coordinates"].read_text(encoding="ascii").splitlines()
    need(lines[0][62:66].strip() == pid, "Wrong PDB accession")
    chain = j["chain"]
    atoms = [r for r in lines if r.startswith("HETATM") and r[21] == chain]
    iron = [r for r in atoms if r[17:20] == "HEM" and r[12:16].strip() == "FE"]
    need(len(iron) == 1, "Expected one heme iron")
    oxy = sum(r[17:20] == "OXY" for r in atoms)
    fig = new_figure(w, w / 2 + 6, layout="constrained")
    axes = fig.subplots(1, 2)
    for ax, k, label in zip(
        axes, ["overview", "detail"], [pid + "   Chain " + chain, "Heme pocket"]
    ):
        with Image.open(files[k]) as im:
            ax.imshow(np.asarray(im.convert("RGB")), interpolation="none")
        ax.set_axis_off()
        ax.set_title(label)
    return fig, dict(
        pdb=pid, chain=chain, heme_id=iron[0][22:27].strip(), oxygen_heteroatoms=oxy
    )


def sensor(files, j, w):
    charts = j["readouts"]
    need(1 <= len(charts) <= 3, "Choose 1 to 3 panels")
    horiz = w >= 130 and len(charts) > 1
    fig = new_figure(w, 55 if horiz else 43 * len(charts), layout="constrained")
    axes = (
        fig.subplots(1, len(charts), squeeze=False).ravel()
        if horiz
        else fig.subplots(len(charts), 1, squeeze=False).ravel()
    )
    stats = {}
    for ax, k in zip(axes, charts):
        cfg = charts[k]
        rows = table(files[k], ["x", "y"])
        xy = numbers([r["x"], r["y"]] for r in rows)
        need(cfg["xlabel"] and cfg["ylabel"], "Supply units")
        need(
            cfg["mode"] in ("points", "trace"),
            "Select a measured trace or unconnected observations",
        )
        if cfg["mode"] == "points":
            p = ax.scatter(*xy.T, s=15, lw=0.7, edgecolors="black", facecolors="white")
            breaks = 0
            verify_points(p, xy)
        else:
            need(
                (np.diff(xy[:, 0]) > 0).all() and 0 < float(cfg["max_gap"]) < np.inf,
                "Check time order and gap",
            )
            cuts = np.flatnonzero(np.diff(xy[:, 0]) > cfg["max_gap"]) + 1
            for seg in np.split(xy, cuts):
                (p,) = ax.plot(
                    *seg.T,
                    color=cfg["color"],
                    lw=0.8,
                    marker="o" if len(seg) == 1 else None,
                )
                verify_points(p, seg)
            breaks = len(cuts)
        ax.margins(x=0.09, y=0.09)
        ax.set(xlabel=cfg["xlabel"], ylabel=cfg["ylabel"])
        ax.locator_params(nbins=4)
        stats[k] = dict(
            points=len(rows),
            breaks=breaks,
            x_range=[float(xy[:, 0].min()), float(xy[:, 0].max())],
        )
    return fig, dict(readouts=stats)


VIEWS = {
    "differential": differential,
    "distribution": distribution,
    "blot": blot,
    "structure": structure,
    "sensor": sensor,
}
