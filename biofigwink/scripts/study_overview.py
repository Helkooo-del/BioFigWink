"""One matched marker finding from reopening a Seurat project. No mechanism inferred."""

from pathlib import Path
import argparse
import pandas as pd
import matplotlib.pyplot as plt

if __package__:
    from .manuscript import read, verify, save, sha, require
    from . import publication
else:
    from manuscript import read, verify, save, sha, require
    import publication


def build(project, target, group, gene):
    root = Path(project)
    verify(root)
    native = root / "Native"
    config = read(native / "settings.json")
    spec = read(root / "project.json")
    frames = read(root / "Identity" / "decision.json")
    require(
        sha(native / "data.csv") == frames["observations"]["table"]["sha256"],
        "Embedding is from another input",
    )
    e = pd.read_csv(native / "embedding.csv", dtype={"id": str})
    d = pd.read_csv(native / "data.csv", dtype={config["id"]: str})
    require(
        list(d[config["id"]]) == list(e.id)
        and list(d[config["group"]]) == list(e.group),
        "Reordered cell identities",
    )
    mask = e.group == group
    require(
        mask.any() and (~mask).any() and gene in config["features"],
        "Unknown group or feature",
    )
    require((d[gene] >= 0).all(), "Check expression layer")
    detected = d[gene] > 0
    rates = [float(100 * detected[g].mean()) for g in (mask, ~mask)]
    m = pd.read_csv(native / "summaries.csv")
    hit = m.loc[(m["features.plot"] == gene) & (m.id == group), "pct.exp"]
    require(
        len(hit) == 1 and abs(hit.iloc[0] - rates[0]) < 1e-6,
        "Seurat and source detection disagree",
    )
    color = spec["colors"][group]
    out = Path(target)
    out.mkdir(parents=True, exist_ok=False)
    publication.apply_style()
    fig = plt.figure(figsize=(7.05, 2.92))
    noun = (
        "nuclei"
        if "nuclei" in config["source"].lower() or config["layer"] == "ln1p_cp10k"
        else "cells"
    )
    for n, layer in enumerate([mask, detected]):
        a = fig.add_axes([0.04 + 0.335 * n, 0.19, 0.268, 0.655])
        a.scatter(
            e.x,
            e.y,
            c="#DCDDE3",
            s=min(3, 10500 / len(d)),
            edgecolors="none",
            rasterized=True,
        )
        a.scatter(
            e.x[layer],
            e.y[layer],
            c=[color, "#A44365"][n],
            s=min(4, 22000 / len(d)),
            edgecolors="none",
            rasterized=True,
        )
        a.set_aspect("equal", "box")
        a.set_title([group, gene + " detected"][n], fontsize=10, fontweight="bold")
        a.set(xticks=[], yticks=[], xlabel="UMAP 1", ylabel="UMAP 2")
    a = fig.add_axes([0.748, 0.27, 0.224, 0.5])
    a.bar([0, 1], rates, width=0.64, color=[color, "#A8AAB6"])
    a.set(
        xticks=[0, 1],
        xticklabels=[group, "Other " + noun],
        ylim=[0, 100],
        yticks=[0, 50, 100],
        ylabel="Detected (%)",
    )
    a.set_title(gene, fontsize=10, fontweight="bold")
    a.tick_params(axis="x", length=0, pad=5)
    if __package__:
        from .bar_edges import apply
    else:
        from bar_edges import apply
    fig.canvas.draw()
    apply(fig)
    fig.savefig(out / "overview.png", dpi=500, facecolor="white")
    fig.savefig(out / "overview.pdf", dpi=450)
    fig.savefig(out / "overview.svg", dpi=450)
    plt.close(fig)
    save(
        out / "evidence.json",
        dict(
            parent=sha(root / "lock.json"),
            unit=noun,
            gene=gene,
            group=group,
            denominators=[int(mask.sum()), int((~mask).sum())],
            detected_pct=rates,
            source=spec["panels"]["Identity"]["source"],
            scope="Descriptive observation. No between-donor inference or causal link.",
        ),
    )
    return rates


if __name__ == "__main__":
    c = argparse.ArgumentParser(description=__doc__)
    for v in ("project", "target", "group", "gene"):
        c.add_argument(v)
    print(build(**vars(c.parse_args())))
