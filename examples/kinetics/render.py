"""Reproduce the paired-width enzyme kinetics example with R's Puromycin data."""
import argparse
import csv
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "biofigwink" / "scripts"))
from publication import apply_style, export_figure, new_figure
from evidence import ordered_summary


def render(source, destination, width):
    with source.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != 23 or {r["state"] for r in rows} != {"treated", "untreated"}:
        raise ValueError("Expected the 23 original Puromycin observations")
    narrow = width == 89
    height = 97 if narrow else 67
    fig = new_figure(width, height)
    rates, gap = fig.subplots(*((2, 1) if narrow else (1, 2)))
    means = []
    for state, color, marker in (("treated", "#913959", "o"), ("untreated", "#256457", "^")):
        sample = [r for r in rows if r["state"] == state]
        x = [float(r["conc"]) for r in sample]
        y = [float(r["rate"]) for r in sample]
        doses, mean, counts = ordered_summary(x, y)
        np.testing.assert_allclose(doses, [.02, .06, .11, .22, .56, 1.1])
        if counts != [2] * 5 + [2 if state == "treated" else 1]:
            raise ValueError("Check the number of readings per concentration")
        means.append(mean)
        rates.plot(doses, mean, color=color, lw=1.1, label=state.capitalize())
        rates.scatter(x, y, marker=marker, s=12, c=color, linewidth=0, zorder=4)
    delta = means[0] - means[1]
    np.testing.assert_allclose(delta, [2.5, 17, 24.5, 28, 45, 43.5])
    gap.plot(doses, delta, "o-", color="black", mew=0)
    gap.axhline(0, color="gray", lw=.5)
    for label, ax, name in (("a", rates, "Rate"), ("b", gap, "Treated − untreated")):
        ax.set(xlabel="Substrate concentration (ppm)", ylabel=f"{name} (counts/min/min)",
               xlim=(-.025, 1.16))
        ax.set_title(label, loc="left", weight="bold", size=8)
    rates.legend(loc="lower right")
    gap.set_ylim(-3, 52)
    stem = destination / f"kinetics-{width}"
    export_figure(fig, stem, (width, height), sources=[source])
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    args.destination.mkdir(parents=True, exist_ok=True)
    apply_style("nature")
    for size in (89, 180):
        render(args.source, args.destination, size)
