"""Run in the directory containing GSE52778.csv and prism.tsv."""
from pathlib import Path
import csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager

font_manager.findfont("Arial",fallback_to_default=False)
with open("GSE52778.csv",encoding="utf-8") as stream:
    rows=list(csv.DictReader(stream))
groups={}
for row in rows:
    cpm=int(row["counts"])*1e6/int(row["total"])
    assert abs(float(row["CPM"])-cpm)<1e-8
    dest=groups.setdefault(row["cell"],{})
    assert row["dex"] not in dest
    dest[row["dex"]]=cpm
paired=np.array([[item["untrt"],item["trt"]] for item in groups.values()])
assert paired.shape==(4,2)
y=np.loadtxt("prism.tsv",skiprows=1)
np.testing.assert_allclose(paired,y,atol=.00005,rtol=0)
plt.rcParams.update({"font.family":"Arial","font.size":9,"pdf.fonttype":42,"svg.fonttype":"none",
 "axes.linewidth":.85,"text.color":"black","xtick.major.width":.8,
 "ytick.major.width":.8,"xtick.major.size":4,"ytick.major.size":4})
fig=plt.figure(figsize=(252.24/72,208.08/72))
ax=fig.add_axes([.214,.120,.678,.692])
ax.spines[["right","top"]].set_visible(False)
for a,b in y:
    ax.plot([0,1],[a,b],color="#656565",lw=.8,zorder=1)
for j in range(2):
    ax.scatter(np.full(4,j),y[:,j],s=20,facecolors="none" if j==0 else "#E8A761",
        edgecolors="black" if j==0 else "#A26525",lw=.8,zorder=2)
ax.set(xlim=(-.33,1.33),ylim=(0,400),yticks=[0,100,200,300,400])
ax.set_xticks([0,1],labels=["Ctrl","DEX"],fontsize=10)
ax.set_ylabel("CRISPLD2 (CPM)",fontsize=10,labelpad=6)
for ext in ["png","svg","pdf"]:
    fig.savefig("Python."+ext,dpi=600,facecolor="white")
