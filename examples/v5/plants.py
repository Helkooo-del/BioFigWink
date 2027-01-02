"""python plants.py output-dir with the BioFigWink scripts on PYTHONPATH."""

from pathlib import Path as P
import sys
import matplotlib as mpl
import pandas as pd
import numpy as np
from figure_book import Option, compose
import cns_atlas

here = P(__file__).resolve().parent
req = dict(
    prompt="How do chilled and control uptake curves differ within each population?",
    source="R datasets::CO2. Units verified against Potvin, Lechowicz & Tardif (1990), Ecology 71, Table 1. https://biology.mcgill.ca/faculty/potvin/articles/PotvinLech_90.pdf#page=4",
    width_mm=147,
    files={"table": "plants.csv"},
    art_direction=dict(
        intent="trajectory",
        encoding="categorical",
        unit="plant",
        reader="Follow the response to increasing concentration within each population.",
        comparison="Chilled and control curves stratified by population.",
        references=["N-12804074", "N-12527942"],
        transfer="Keep group identity and axis scales stable, using distinct shapes as well as hue. Concentration is continuous. Do not use step curves or a stimulus window.",
    ),
)


def measure(files):
    data = pd.read_csv(files["table"])
    wide = data.pivot(
        index=["Type", "Treatment", "Plant"], columns="conc", values="uptake"
    )
    assert wide.shape == (12, 7) and not wide.isna().any().any()
    out = {
        plant: np.column_stack((wide.columns, row))
        for (_, _, plant), row in wide.iterrows()
    }
    for (origin, treatment), block in wide.groupby(level=[0, 1]):
        assert len(block) == 3
        out[origin + treatment] = np.column_stack((wide.columns, block.mean(axis=0)))
    return out


def design(split):
    def draw(fig, files, style):
        data = pd.read_csv(files["table"])
        mpl.rcParams.update(
            {
                "mathtext.fontset": "custom",
                "mathtext.rm": "Arial",
                "mathtext.it": "Arial:italic",
                "mathtext.bf": "Arial:bold",
            }
        )
        ink = cns_atlas.inks(style["candidates"][0], 2) or ["#780D9D", "#18667E"]
        axes = fig.subplots(1 + split, 2, squeeze=False, sharex=True, sharey=True)
        evidence = {}
        for j, origin in enumerate(["Quebec", "Mississippi"]):
            axes[0, j].set_title(
                ["Québec", "Mississippi"][j], size=8, pad=4, weight="bold"
            )
            for i, (treatment, label, marker, colour) in enumerate(
                zip(
                    ["nonchilled", "chilled"],
                    ["Control", "Chilled"],
                    ["o", "^"],
                    ink[::-1],
                )
            ):
                ax = axes[i * split, j]
                block = data[(data.Type == origin) & (data.Treatment == treatment)]
                for plant, g in block.groupby("Plant"):
                    g = g.sort_values("conc")
                    (line,) = ax.plot(
                        g.conc,
                        g.uptake,
                        color=colour,
                        alpha=0.48,
                        lw=0.55,
                        ls="-" if not i else (0, (5, 2.7)),
                        zorder=1,
                    )
                    evidence[plant] = (line, "xy")
                m = block.groupby("conc").uptake.mean()
                (mean,) = ax.plot(
                    m.index,
                    m,
                    color=colour,
                    lw=1.05,
                    marker=marker,
                    ms=3.4 if not i else 4,
                    mew=0,
                    zorder=2,
                    ls="-" if not i else "--",
                    label=label if not j else "_nolegend_",
                )
                evidence[origin + treatment] = (mean, "xy")
                ax.set(
                    xlim=(40, 1035),
                    ylim=(4, 48),
                    xticks=[100, 250, 500, 750, 1000],
                    yticks=[10, 20, 30, 40],
                )
        fig.legend(
            loc="outside upper center",
            ncols=2,
            frameon=False,
            fontsize=7,
            handlelength=2.4,
            borderaxespad=0,
        )
        fig.supxlabel("Ambient CO$_2$ (µL/L)", fontsize=8)
        fig.supylabel("CO$_2$ uptake (µmol m$^{-2}$ s$^{-1}$)", fontsize=8)
        return evidence

    return draw


options = [
    Option(
        "overlay",
        "Superpose treatments for a direct vertical comparison within origin.",
        62,
        design(False),
    ),
    Option(
        "split",
        "Separate the treatments to keep each record traceable.",
        91,
        design(True),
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
        legend="Photosynthetic response of Echinochloa crus-galli. Thin lines connect repeated measurements of each plant across seven ambient concentrations. Symbols and heavier lines show the arithmetic mean of three plants per treatment and population. Controls and chilled plants were matched in advance within each population. Lines interpolate observed concentrations, with no fitted model.",
        alt="Uptake rises with ambient carbon dioxide. The two treatment means separate more strongly among plants from Mississippi than among those from Québec.",
    )
    print([(k, o["state"]) for k, o in r["options"].items()])
