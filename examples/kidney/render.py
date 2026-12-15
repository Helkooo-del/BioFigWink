"""Render six feature maps from the published kidney H5AD, without refitting UMAP."""

import sys
from pathlib import Path
import h5py
import numpy as np
import pandas as pd
import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from scipy.sparse import csr_matrix

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "biofigwink" / "scripts"))
from feature_check import audit_features

genes = ["LRP2", "SLC12A3", "UMOD", "EMCN", "AQP2", "NPHS1"]
with h5py.File(sys.argv[1], "r") as f:
    xy = f["obsm/X_umap"][:]
    d = pd.DataFrame(xy, columns=["x", "y"])
    group = f["obs/subclass.l1"]
    codes = group["codes"][:]
    assert len(d) == 172847 and codes.min() >= 0
    d["type"] = group["categories"].asstr()[:][codes]
    var = f["raw/var/feature_name"]
    symbols = pd.Index(var["categories"].asstr()[:][var["codes"][:]])
    assert all((symbols == g).sum() == 1 for g in genes)
    cols = [symbols.get_loc(g) for g in genes]
    raw = f["raw/X"]
    assert raw.attrs["encoding-type"] == "csr_matrix"
    ptr = raw["indptr"][:]
    chunks = []
    for i in range(0, len(d), 6000):
        end = min(i + 6000, len(d))
        sl = slice(ptr[i], ptr[end])
        mat = csr_matrix(
            (raw["data"][sl], raw["indices"][sl], ptr[i : end + 1] - ptr[i]),
            shape=(end - i, len(symbols)),
        )
        size = mat.sum(axis=1).A1
        assert size.min() > 0
        chunks.append(np.log1p(mat[:, cols].toarray() * (1e4 / size[:, None])))
    d[genes] = np.vstack(chunks)

mpl.rcParams.update(
    {"font.family": "Arial", "svg.fonttype": "none", "legend.frameon": False}
)
fig = plt.figure(figsize=(18, 7.2))


def A(t, off, pad):
    j = 0 if t not in genes else genes.index(t) + 1
    x = 0 if not j else 720 + 360 * ((j - 1) // 2)
    y = 0 if not j else 360 * ((j - 1) % 2)
    width, height = (360, 360) if j else (720, 720)
    left, r, u, b = pad if j else (8, 8, 82, 101)
    a = fig.add_axes(
        [
            (x + left) / 1800,
            1 - (y + height - b) / 720,
            (width - left - r) / 1800,
            (height - b - u) / 720,
        ]
    )
    a.axis("off")
    fig.text(
        (x + width / 2) / 1800,
        1 - (y + (20 if j else 34)) / 720,
        t,
        ha="center",
        va="center",
        size=14 if j else 18,
        weight="normal" if j else "bold",
    )
    return a


Knames = "POD PEC PT DTL ATL TAL DCT CNT PC IC PapE EC FIB VSM/P IMM NEU".split()
assert set(d.type) == set(Knames)
features = {}
Kcolors = [
    "#9F225E",
    "#DD669D",
    "#F05B45",
    "#4782DF",
    "#7DC9ED",
    "#119E88",
    "#7851CD",
    "#C354CC",
    "#F6A41D",
    "#4650AE",
    "#97482C",
    "#2085A2",
    "#E33879",
    "#6D9542",
    "#43336D",
    "#302932",
]
palette = dict(zip(Knames, Kcolors))
genes = ["LRP2", "SLC12A3", "UMOD", "EMCN", "AQP2", "NPHS1"]


def mapaxes(a):
    a.set(xlim=(-16.65, 12.62), ylim=(-8.75, 14.68))
    a.set_aspect("equal")


a = A("Human kidney snRNA-seq UMAP", True, (8, 8, 40, 77))
mapaxes(a)
t = d.sample(frac=1, random_state=731)
main = a.scatter(t.x, t.y, c=t.type.map(palette), s=0.78, lw=0, rasterized=True)
a.legend(
    handles=[
        Line2D([], [], ls="", marker="o", ms=8, mec="none", c=c, label=k)
        for k, c in palette.items()
    ],
    loc="upper center",
    bbox_to_anchor=(0.5, -0.02),
    ncol=8,
    handlelength=0.9,
    columnspacing=1.05,
    handletextpad=0.3,
    borderaxespad=0,
    fontsize=10,
)
expr = mpl.colors.LinearSegmentedColormap.from_list(
    "expression", ["#D9DBE1", "#B7A0EA", "#8252DC", "#5219AB", "#36045E"]
)
for j, k in enumerate(genes):
    a = A(k, True, (9, 9, 44, 65))
    mapaxes(a)
    fig.texts[-1].set(fontstyle="italic", fontsize=14)
    v = d.sort_values(k)
    im = a.scatter(
        v.x, v.y, c=v[k], s=0.39, cmap=expr, lw=0, rasterized=True, vmin=0, vmax=5
    )
    features[k] = (im, v.index.astype(str), d[k])
    if j == 5:
        cb = fig.colorbar(
            im,
            cax=fig.add_axes([1105 / 1800, 1 - 674 / 720, 310 / 1800, 9 / 720]),
            orientation="horizontal",
            ticks=range(6),
            extend="max",
        )
        cb.outline.set_visible(False)
        cb.ax.tick_params(length=2, labelsize=9)
        cb.ax.set_xlabel("ln(1 + counts per 10,000)", size=9)

print(
    audit_features(
        d.index.astype(str),
        xy,
        (main, t.index.astype(str)),
        features,
        unit="ln(1 + counts per 10,000)",
        limits=(0, 5),
    )
)
fig.savefig("kidney.png", dpi=165)
fig.savefig("kidney.svg", dpi=225)
