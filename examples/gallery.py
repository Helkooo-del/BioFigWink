"""Reproducible sensor example. All measurements are simulated."""
from pathlib import Path
import argparse
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "biofigwink" / "scripts"))
from figure_data import verify_points
from publication import apply_style, new_figure, export_figure
from visual_qc import proofs


def simulate():
    rng = np.random.default_rng(173)
    t = np.arange(181)
    level = np.array([0, 5, 10, 20, 30, 40])
    dose = level[np.minimum(t // 30, len(level)-1)]
    current = np.zeros((6, len(t)))
    for i in range(len(current)):
        plateau = (0.295 + rng.normal(0, .014)) * dose + rng.uniform(.15, .38)
        current[i,0] = plateau[0]
        for j in range(1,len(t)):
            current[i,j] = current[i,j-1] + .33*(plateau[j]-current[i,j-1])
        current[i] += rng.normal(0, .065, len(t))
    return t, level, dose, current


def main(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    if any(folder.iterdir()):
        raise ValueError("Select an empty output folder")
    try:
        font_manager.findfont("Arial",fallback_to_default=False)
    except ValueError:
        print("Demo only: Arial unavailable, using DejaVu Sans")
        plt.rcParams.update({"font.family":"DejaVu Sans"})
    else:
        apply_style()
    ink, blue, orange = "#243345", "#0072B2", "#D55E00"
    plt.rcParams.update({"font.size":7.5,"axes.labelsize":8,"xtick.labelsize":7,
                         "ytick.labelsize":7,"axes.spines.top":False,"axes.spines.right":False,
                         "text.color":ink,"axes.edgecolor":ink,"axes.labelcolor":ink,
                         "xtick.color":ink,"ytick.color":ink,"axes.linewidth":.65,
                         "xtick.major.width":.65,"ytick.major.width":.65})
    t,level,dose,current = simulate()
    table = folder / "signals.csv"
    np.savetxt(table,np.column_stack((t,dose,current.T)),delimiter=",",
               header="time_s,dose_uM,S1,S2,S3,S4,S5,S6",comments="",fmt="%.12g")
    raw = np.loadtxt(table,delimiter=",",skiprows=1)
    means = np.array([current[:,k+20:k+30].mean(axis=1)
                      for k in range(0,180,30)])
    check = raw[:180,2:].reshape(6,30,6)[:,20:,:].mean(axis=1)
    np.testing.assert_allclose(means,check,rtol=0,atol=1e-9)
    fig = new_figure(174,97,constrained_layout=False)
    a,b,c,d = [fig.add_axes(rect) for rect in (
        [.095,.615,.377,.293],[.603,.615,.36,.293],
        [.095,.143,.377,.293],[.603,.143,.36,.293])]
    for label,x,y in zip("ABCD",[.021,.525,.021,.525],[.962,.962,.491,.491]):
        fig.text(x,y,label,fontsize=10,weight="bold",va="center")
    fig.text(.965,.96,"Synthetic data",color="#55667A",ha="right",va="center",fontsize=7)
    for i,row in reversed(list(enumerate(current))):
        line, = a.plot(t,row,color=blue if not i else "#ABCFE5",lw=1 if not i else .65)
        verify_points(line, raw[:,[0,i+2]],atol=1e-9)
    a.set(xlim=(0,180),ylim=(-.5,14.5),xticks=np.arange(0,181,30),
          yticks=[0,4,8,12],xlabel="Time (s)",ylabel="Current (nA)")
    for i in range(6):
        pts = b.scatter(level,means[:,i],s=8,fc="white",ec=blue,lw=.65,zorder=3)
        verify_points(pts,np.column_stack((level,check[:,i])),atol=1e-9)
    b.plot(level,means.mean(axis=1),lw=1,color=blue)
    b.set(xlim=(-2,42),ylim=(-.5,14.5),xticks=[0,10,20,30,40],yticks=[0,4,8,12],
          xlabel="Concentration (μM)",ylabel="Plateau current (nA)")
    residual = (means-means.mean(axis=1,keepdims=True)).T
    bound = np.ceil(np.abs(residual).max()*10)/10
    cmap = matplotlib.colors.LinearSegmentedColormap.from_list("deviation",[blue,"#F6F7FA",orange])
    mesh = c.pcolormesh(np.arange(7),np.arange(7),residual,cmap=cmap,
                        vmin=-bound,vmax=bound,edgecolors="white",lw=.55)
    c.set_xticks(np.arange(6)+.5,labels=level)
    c.set_yticks(np.arange(6)+.5,labels=["S"+str(i) for i in range(1,7)])
    c.invert_yaxis()
    c.tick_params(length=0)
    c.set_xlabel("Concentration (μM)")
    for spine in c.spines.values():
        spine.set_visible(False)
    c.set_xlim(0,7.55)
    cb = fig.colorbar(mesh,cax=fig.add_axes([.414,.143,.012,.293]),ticks=[-bound,0,bound])
    cb.set_ticks([-bound,0,bound],labels=[f"−{bound:g}","0",f"{bound:g}"])
    cb.outline.set_visible(False)
    cb.set_label("Deviation (nA)",labelpad=2,fontsize=7)
    delta = means[-1]-means[0]
    d.axvline(delta.mean(),ls='--',lw=.7,color=ink)
    for i,v in enumerate(delta):
        d.plot([delta.mean(),v],[i,i],color="#B9C7D1",lw=.8)
    pts = d.scatter(delta,np.arange(6),s=20,c=ink,zorder=3)
    verify_points(pts,np.column_stack((check[-1]-check[0],np.arange(6))),atol=1e-9)
    d.set_yticks(np.arange(6),labels=["S"+str(i) for i in range(1,7)])
    d.set(xlim=(min(delta)-.45,max(delta)+.45),ylim=(5.5,-.5),
          xlabel="Current change from 0 to 40 μM (nA)")
    stem = folder / "sensor"
    report = export_figure(fig,stem,(174,97),sources=[table],
             config={"simulation":True,"seed":173},review={"aligned":[("y0",[0,1]),("y0",[2,3])]})
    print(report["screening"]["flags"])
    proofs(str(stem)+".png",stem,max_px=920)
    fig.savefig(folder/"preview.png",dpi=200)
    plt.close(fig)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder")
    main(parser.parse_args().folder)
