"""python morphology.py output-dir with BioFigWink scripts on PYTHONPATH."""

from pathlib import Path as P
import sys
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from figure_book import Option, compose

here = P(__file__).resolve().parent
req = dict(
    prompt="How do absolute and relative rear widths vary by sex and colour morph?",
    source="MASS::crabs. Campbell & Mahon (1974), Australian Journal of Zoology 22, 417–425. https://stat.ethz.ch/R-manual/R-devel/library/MASS/html/crabs.html",
    width_mm=178,
    files={"table": "morphology.csv"},
    art_direction=dict(
        intent="association",
        unit="individual crab",
        reader="Read the bivariate measurement and its per-animal ratio together.",
        comparison="Compare sexes within morph, then morphs within sex.",
        references=["S-7617331", "N-12804074"],
        transfer="Retain consistent group identity across primary and secondary views. Adapt the cool and warm contrast to the two morphs. Avoid interpreting ratios as adjusted effects.",
    ),
)


def measure(files):
    d = pd.read_csv(files["table"]).set_index(["sex", "sp", "index"]).sort_index()
    assert d.index.is_unique and (d.CW > 0).all()
    expected = {}
    for (sex, morph), g in d.groupby(level=[0, 1]):
        assert len(g) == 50
        expected[sex + morph] = g.loc[:, ["CW", "RW"]].values
        ratio = 100 * g.RW / g.CW
        expected[sex + morph + "%"] = ratio.values
        expected[sex + morph + " IQR"] = ratio.quantile([0.25, 0.75]).values
        expected[sex + morph + " median"] = np.repeat(ratio.median(), 2)
    return expected


def offsets(y):
    # A deterministic symmetric swarm along the categorical axis only.
    used = []
    a = np.zeros(len(y))
    for i in np.argsort(y):
        nearby = [x for x, z in used if abs(z - y[i]) < 0.42]
        k = next(
            n
            for n in [0] + [k * s for k in range(1, 51) for s in [1, -1]]
            if n not in nearby
        )
        used.append((k, y[i]))
        a[i] = k * 0.034
    if abs(a).max() > 0.205:
        raise ValueError("Need more space for the units")
    return a


def design(by_sex):
    def draw(fig, files, style):
        raw = pd.read_csv(files["table"]).sort_values("index")
        a, b, c = fig.subplots(1, 3, width_ratios=[1, 1, 0.94])
        b.sharey(a)
        b.tick_params(labelleft=False)
        fig.get_layout_engine().set(w_pad=0.045, h_pad=0.045, wspace=0.05)
        c.set(
            xlim=(-0.51, 1.51),
            ylim=(27.8, 42.1),
            ylabel="Rear / carapace width (%)",
            yticks=[28, 32, 36, 40],
        )
        c.set_xticks([0, 1], ["Female", "Male"])
        c.tick_params(axis="x", length=0)
        colour = ["#274F9E", "#DA5A17"]
        shape = ["o", "^"]
        marks = {}
        for i, (sex, label) in enumerate(zip(["F", "M"], ["Female", "Male"])):
            for j, (morph, tag) in enumerate(zip(["B", "O"], ["Blue", "Orange"])):
                g = raw[(raw.sex == sex) & (raw.sp == morph)]
                ax = (a, b)[i if by_sex else j]
                ax.set_title(
                    label if by_sex else tag + " morph",
                    fontsize=8,
                    weight="bold",
                    pad=4,
                )
                ax.set(
                    xlim=(14, 57),
                    ylim=(5, 21),
                    xticks=[20, 30, 40, 50],
                    yticks=[6, 10, 14, 18],
                    xlabel="Carapace width (mm)",
                )
                sym = shape[j if by_sex else i]
                key = sex + morph
                marks[key] = (
                    ax.scatter(
                        g.CW,
                        g.RW,
                        s=10 if sym == "o" else 13,
                        c=colour[j],
                        marker=sym,
                        edgecolors="none",
                        alpha=0.77,
                    ),
                    "xy",
                )
                ratio = (g.RW.to_numpy() / g.CW.to_numpy()) * 100
                centre = i + [-0.225, 0.225][j]
                marks[key + "%"] = (
                    c.scatter(
                        centre + offsets(ratio),
                        ratio,
                        s=6 if sym == "o" else 8,
                        marker=sym,
                        c=colour[j],
                        edgecolors="none",
                        alpha=0.60,
                    ),
                    "y",
                )
                low, mid, hi = np.percentile(ratio, [25, 50, 75])
                marks[key + " IQR"] = (
                    c.plot([centre] * 2, [low, hi], color="black", lw=0.78)[0],
                    "y",
                )
                marks[key + " median"] = (
                    c.plot(
                        [centre - 0.097, centre + 0.097],
                        [mid, mid],
                        color="black",
                        lw=1.12,
                    )[0],
                    "y",
                )
        a.set_ylabel("Rear width (mm)")
        labels = ["Blue morph", "Orange morph"] if by_sex else ["Female", "Male"]
        handles = [
            Line2D(
                [],
                [],
                marker=shape[i],
                mew=0,
                ls="none",
                color=colour[i] if by_sex else "black",
                ms=4,
                label=labels[i],
            )
            for i in range(2)
        ]
        if not by_sex:
            handles.extend(
                Line2D(
                    [], [], marker="s", mew=0, ls="none", color=colour[i], ms=4, label=t
                )
                for i, t in enumerate(["Blue morph", "Orange morph"])
            )
        fig.legend(
            handles=handles,
            loc="outside upper center",
            ncol=len(handles),
            frameon=False,
            handletextpad=0.1,
            columnspacing=1.2,
            fontsize=7,
            borderaxespad=0.05,
        )
        for letter, ax in zip("abc", [a, b, c]):
            ax.text(-0.05, 1.048, letter, transform=ax.transAxes, size=9, weight="bold")
        return marks

    return draw


options = [
    Option(
        "sex",
        "Separate sexes. Retain a single shared key for both dimensions of the morph code.",
        61,
        design(True),
    ),
    Option(
        "morph",
        "Separate morphs. Show sex by shape to compare female and male size ranges directly.",
        61,
        design(False),
    ),
]
if __name__ == "__main__":
    r = compose(
        req,
        here / "data" if (here / "data").exists() else here,
        here / sys.argv[1],
        measure=measure,
        options=options,
        recipe=__file__,
        legend="Rock crab morphology (Leptograpsus variegatus). Each point represents one animal, 50 per sex and colour morph. Panels a and b show the two raw measurements. Panel c shows rear width divided by carapace width per animal, expressed as a percentage. Horizontal strokes mark medians and vertical strokes the middle 50%. Horizontal displacement in c separates points. Ratios describe shape and do not adjust for allometry.",
        alt="Rear width increases with carapace width. Females have higher median rear-to-carapace width ratios than males in both morphs.",
    )
    print([(k, o["state"]) for k, o in r["options"].items()])
