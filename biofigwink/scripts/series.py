"""Measured time, dose and attrition. Never connect unsampled visits."""

import numpy as np
from math import ceil
from matplotlib.ticker import MaxNLocator


def draw_series(f, a, j, d, colors):
    o = j["data"]
    v = j["view"]
    by = o.get("group")
    groups = o["order"] if by else ["All"]
    if len(groups) > len(colors):
        raise ValueError("Too many groups for one panel")
    x, y, i = o["x"], o["y"], o["id"]
    visits = np.asarray(o.get("visits", sorted(d[x].unique())), float)
    n = len(groups)
    summary = v in ("mean", "response")
    layout = j.get("layout", "overlay")
    small = layout == "facets" and n > 1
    if small:
        a.remove()
        nc = min(n, max(2, int(j["width_mm"] // 43)))
        nc = ceil(n / ceil(n / nc))
        nr = ceil(n / nc)
        f.set_figheight(max(1.8, (j["width_mm"] / nc * 0.7 + 9) * nr / 25.4))
        axs = f.subplots(nr, nc, sharex=True, sharey=True, squeeze=False)
        for p in axs.flat[n:]:
            p.remove()
        f.supxlabel(o["xlabel"], fontsize=7)
        f.supylabel(o["ylabel"], fontsize=7)
    records = []
    for index, name in enumerate(groups):
        ax = axs.flat[index] if small else a
        if small:
            ax.set_title(
                (o.get("group_label", by) + " " if name.isnumeric() else "") + name,
                fontsize=7,
                pad=4,
            )
        block = d[d[by].astype(str) == name] if by else d
        tab = block.pivot(index=i, columns=x, values=y).reindex(columns=visits)
        data = tab.to_numpy(float)
        ob = tab.count().to_numpy(int)
        lab = name if by and not small else "_nolegend_"
        if summary:
            if (ob == 1).any():
                raise ValueError(
                    "Cannot estimate sample SD for a single unit at a visit"
                )
            mean, sd = tab.mean().to_numpy(), tab.std(ddof=1).to_numpy()
            style = ["o", "s", "^", "D", "v", "p", "h", "X"][index % 8]
            line = ax.errorbar(
                visits,
                mean,
                yerr=sd,
                color=colors[index],
                lw=1.02,
                elinewidth=0.62,
                capsize=1.65,
                capthick=0.62,
                fmt="-",
                marker=style,
                ms=2.9,
                markeredgewidth=0.55,
                label=lab,
            )
            line.lines[0].set_gid(f"series-{index}")
        else:
            tx = visits
            if v == "delta":
                if not np.isfinite(data[:, 0]).all():
                    raise ValueError("Baseline missing for at least one subject")
                data = data - data[:, [0]]
                ax.set_ylabel("Change in " + o["ylabel"])
                ax.axhline(0, color=".6", ls="--", lw=0.55)
            if v == "increment":
                data = np.diff(data, axis=1)
                tx = visits[1:]
                ax.set_ylabel("Step change in " + o["ylabel"])
            for l, row in enumerate(data):
                (art,) = ax.plot(
                    tx,
                    row,
                    color=colors[index],
                    alpha=max(0.22, min(0.88, 10 / len(data))),
                    lw=0.75,
                    marker="o" if len(tx) <= 30 or not np.isfinite(row).all() else None,
                    ms=1.9,
                    mew=0,
                    label=lab if not l else "_nolegend_",
                )
                art.set_gid(f"series-{index}-{l}")
        records.append(dict(group=name, observed=ob.tolist(), units=len(data)))
        if len(visits) <= 6 and (
            len(visits) < 4 or np.min(np.diff(visits)) > 0.07 * np.ptp(visits)
        ):
            ax.set_xticks(visits)
        elif small:
            if (visits % 1 == 0).all():
                ax.set_xticks(
                    np.unique(
                        visits[np.round(np.linspace(0, len(visits) - 1, 4)).astype(int)]
                    )
                )
            else:
                ax.xaxis.set_major_locator(MaxNLocator(4))
        ax.margins(x=0.045, y=0.085)
    if not small and by:
        a.legend(
            loc="lower center",
            bbox_to_anchor=(0.5, 1),
            ncol=min(n, j["_v4"]["style"].get("legend_columns", 3)),
            handlelength=1.45,
            columnspacing=1.1,
        )
    return {"series": records, "visits": visits.tolist(), "layout": layout}
