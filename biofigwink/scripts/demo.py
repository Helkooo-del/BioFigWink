"""Offline smoke demo. Two matched-data layouts using invented unit IDs and values."""
import argparse
from pathlib import Path
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
from publication import apply_style, new_figure, export_figure
from figure_data import profile, verify_points
from visual_qc import proofs


def main(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    if any(folder.iterdir()):
        raise ValueError("Choose an empty demo directory")
    data = folder / "synthetic.csv"
    data.write_text("id,condition,y\n" + "".join(
        f"{i},before,{a}\n{i},after,{b}\n" for i,(a,b) in enumerate(
            [(3,4.4),(4,5.7),(4.6,4.1),(5.4,6.1),(5.9,7.9),(7,8.6)],1)),encoding="utf-8")
    info = profile(data, "y", group="condition", unit="id", design="paired")
    (folder/"profile.json").write_text(json.dumps(info, indent=2),encoding="utf-8")
    assert not info["warnings"] and info["ids_in_all_conditions"] == 6
    d = np.genfromtxt(data, names=True, delimiter=",", dtype=None, encoding="utf-8")
    paired = {}
    for uid, condition, value in d:
        paired.setdefault(uid, {})[condition] = value
    values = np.array([[a["before"],a["after"]] for a in paired.values()])
    try:
        font_manager.findfont("Arial",fallback_to_default=False)
    except ValueError:
        print("Demo only: Arial unavailable, using DejaVu Sans")
        plt.rcParams.update({"font.family":"DejaVu Sans","font.size":7})
    else:
        apply_style()
    palette = {"measurement":"#29323A", "connection":"#9099A0"}
    for variant in ["paired", "changes"]:
        fig = new_figure(85, 65, constrained_layout=False)
        ax = fig.add_axes([.22,.20,.73,.72])
        for side in ("top","right"):
            ax.spines[side].set_visible(False)
        if variant == "paired":
            for i, row in enumerate(values):
                line, = ax.plot([0,1],row,marker="o",color=palette["connection"],
                                markeredgecolor=palette["measurement"],
                                markerfacecolor=palette["measurement"],lw=.8,ms=3)
                verify_points(line,[[0,paired[i+1]["before"]],[1,paired[i+1]["after"]]])
            ax.set_xticks([0,1])
            ax.set_xticklabels(["Before","After"])
            ax.set_xlim(-.3,1.3)
            ax.set_ylim(2.5,9)
            ax.set_ylabel("Signal (a.u.)")
        else:
            ax.axvline(0, color=palette["connection"], lw=.7, ls="--")
            pts = ax.scatter(values[:,1]-values[:,0], list(paired),s=12,
                             color=palette["measurement"])
            verify_points(pts,[[v["after"]-v["before"],i] for i,v in paired.items()])
            ax.set_yticks(list(paired))
            ax.set_ylim(.4,6.6)
            ax.set_ylabel("Unit ID")
            ax.set_xlabel("After − before (a.u.)")
        fig.text(.95,.982,"Synthetic data",fontsize=6.5,ha="right",va="top")
        stem = folder/variant
        exported = export_figure(fig,stem,(85,65),sources=[data],
                            config={"synthetic":True,"colors":palette},
                            review={"palette":palette})
        print(variant, exported["structural_status"],exported["screening"]["flags"])
        proofs(str(stem)+".png",stem,max_px=640)
        plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder")
    main(parser.parse_args().folder)
