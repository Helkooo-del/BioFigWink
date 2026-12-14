"""Generate fully synthetic biology figures and audit tables. No research inputs."""
import argparse
from pathlib import Path
import sys
import numpy as np
from scipy.ndimage import gaussian_filter
import matplotlib
matplotlib.use("Agg")
from matplotlib import font_manager
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.cm import ScalarMappable
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"biofigwink"/"scripts"))
from publication import apply_style, new_figure, export_figure
from visual_qc import proofs
from figure_data import verify_points

INK = "#233446"
BLUE = "#0072B2"
RED = "#CC5173"
COLORS = [BLUE, "#E69F00", "#009E73", "#CC79A7", "#7355A6", "#D55E00"]
FONT = "Arial"
try:
    font_manager.findfont(FONT, fallback_to_default=False)
except ValueError:
    FONT = "DejaVu Sans"
    print("Demo only: Arial unavailable, using DejaVu Sans")
else:
    apply_style()
plt.rcParams.update({"font.family":FONT,"font.size":7.5,"axes.labelsize":8,
    "xtick.labelsize":7,"ytick.labelsize":7,"text.color":INK,
    "axes.spines.top":False,"axes.spines.right":False,"axes.edgecolor":INK,
    "axes.labelcolor":INK,"xtick.color":INK,"ytick.color":INK,
    "axes.linewidth":.65,"xtick.major.width":.65,"ytick.major.width":.65})


def canvas(height, labels):
    fig = new_figure(174,height,constrained_layout=False)
    for lab,x,y in labels:
        fig.text(x,y,lab,weight="bold",fontsize=10,va="center")
    fig.text(.972,.958,"Simulated data",ha="right",va="center",fontsize=7,color="#55667A")
    return fig


def finish(fig,folder,stem,seed):
    report=export_figure(fig,folder/stem,(174,round(fig.get_figheight()*25.4)),
        sources=list(folder.glob("*.csv")),config={"simulation":True,"seed":seed},
        review={})
    print(stem,report["screening"]["flags"][:8])
    proofs(folder/(stem+".png"),folder/stem,max_px=960)
    fig.savefig(folder/"preview.png",dpi=205)
    plt.close(fig)


def singlecell(folder):
    from sklearn.decomposition import PCA
    from umap import UMAP
    rng=np.random.default_rng(78)
    names=["CD4 T","CD8 T","NK","B","Monocytes","Platelets"]
    genes="IL7R CCR7 CD8A CD8B NKG7 GNLY MS4A1 CD79A LYZ S100A8 PPBP PF4".split()
    ids=np.repeat(np.arange(6),[900,660,490,630,690,230])
    rng.shuffle(ids)
    n=len(ids)
    # Marker pairs plus 6 blocks of 12 simulated genes and 36 background genes.
    mu=np.full((6,120),.058)
    for i in range(6):
        mu[i,2*i:2*i+2]=[3.6,1.55]
        mu[i,12+i*12:24+i*12]=rng.uniform(.24,1.05,12)
    mu[1,4]=1.2
    mu[2,2]=.55
    mu[:2,12:18]=1.35
    mu[1:3,36:40]=.88
    mu[:,84:]=rng.uniform(.12,.75,36)
    rate=mu[ids]*rng.lognormal(0,.39,(n,1))
    counts=rng.poisson(rng.gamma(2.3,rate/2.3))
    x=np.log1p(1e4*counts/counts.sum(1,keepdims=True))
    pc=PCA(n_components=18,svd_solver="full").fit_transform(x)
    xy=UMAP(n_neighbors=22,min_dist=.56,n_epochs=120,compatibility_layout=True,metric="cosine",random_state=78,
            n_jobs=1,init="random").fit_transform(pc)
    assert np.isfinite(xy).all()
    np.savetxt(folder/"counts.csv",counts,fmt="%d",delimiter=",",comments="",
        header=",".join(genes+[f"Sim{i}" for i in range(108)]))
    np.savetxt(folder/"cells.csv",np.column_stack([np.arange(n),ids,xy]),
        fmt=["%d","%d","%.8g","%.8g"],delimiter=",",comments="",
        header="row,population_0based,UMAP1,UMAP2")
    freq=np.stack([(counts[ids==i,:12]>0).mean(0) for i in range(6)])
    means=np.stack([x[ids==i,:12].mean(0) for i in range(6)])
    np.savetxt(folder/"markers.csv",np.c_[freq,means],delimiter=",",comments="",
        header=",".join(k+g for k in ["fraction_","mean_"] for g in genes))
    fig=canvas(114,[("A",.02,.958),("B",.50,.958),("C",.02,.36)])
    fig.text(.053,.958,"Cell populations",va="center",weight="bold",fontsize=8.5)
    fig.text(.533,.958,"Marker expression",va="center",weight="bold",fontsize=8.5)
    fig.text(.053,.36,"Gene expression",va="center",weight="bold",fontsize=8.5)
    ax=fig.add_axes([.035,.437,.427,.448])
    def mapview(a):
        a.set_aspect("equal")
        a.set_axis_off()
        a.set_xlim(xy[:,0].min()-1,xy[:,0].max()+1)
        a.set_ylim(xy[:,1].min()-1,xy[:,1].max()+1)
    mapview(ax)
    cloud=ax.scatter(*xy.T,s=1.65,c=np.array(COLORS)[ids],lw=0,rasterized=True)
    verify_points(cloud,xy)
    for i,name in enumerate(names):
        xx,yy=np.median(xy[ids==i],axis=0)
        ax.annotate(name,(xx,yy),xytext=((-23 if xx<xy[:,0].mean() else 23),0),textcoords="offset points",ha="right" if xx<xy[:,0].mean() else "left",va="center",fontsize=7,weight="bold",
            bbox=dict(boxstyle="round,pad=.18",fc="white",alpha=.9,ec="none"))
    for x1,y1,title in [(-.10,.02,"UMAP 1"),(-.25,.20,"UMAP 2")]:
        ax.annotate("",xy=(x1,y1),xytext=(-.25,.02),xycoords="axes fraction",
            annotation_clip=False,arrowprops=dict(arrowstyle="->",lw=.7,color=INK))
        ax.text((x1-.25)/2 if y1==.02 else -.285,
                -.028 if y1==.02 else .115,title,transform=ax.transAxes,
                ha="center",va="center",rotation=0 if y1==.02 else 90,fontsize=5.8)
    dot=fig.add_axes([.602,.604,.36,.283])
    yy,xx=np.indices(freq.shape)
    cm=LinearSegmentedColormap.from_list("gene",["#E3E8F0","#87BADC","#225D9C","#35245F"])
    norm=Normalize(0,np.ceil(means.max()))
    dot.scatter(xx,yy,s=91*freq,c=means,cmap=cm,norm=norm,lw=.35,ec="#9DAFC2")
    dot.set(xticks=range(12),yticks=range(6),xlim=(-.6,11.6),ylim=(5.6,-.6))
    dot.set_xticklabels(genes,rotation=90,ha="center",fontsize=6.4)
    dot.set_yticklabels(names,fontsize=6.8)
    dot.tick_params(length=0,pad=3)
    for spine in dot.spines.values():
        spine.set_visible(False)
    fig.text(.627,.46,"Detected (%)",ha="center",fontsize=6.6)
    key=fig.add_axes([.532,.397,.19,.054])
    key.set_axis_off()
    for j,f in enumerate([.25,.5,.75,1.]):
        key.scatter([j],[0],s=91*f,color=INK)
        key.text(j,-1.45,str(int(100*f)),ha="center",fontsize=6.2)
    key.set(xlim=(-.5,3.5),ylim=(-1,1))
    fig.text(.87,.46,"Mean log expression",ha="center",fontsize=6.6)
    cb=fig.colorbar(ScalarMappable(norm,cm),cax=fig.add_axes([.79,.417,.16,.02]),
                    orientation="horizontal",ticks=[0,norm.vmax/2,norm.vmax])
    cb.outline.set_visible(False)
    cb.ax.tick_params(length=2,labelsize=6)
    selected=[0,4,6,8]
    fn=Normalize(0,np.ceil(x[:,selected].max()))
    for j,i in enumerate(selected):
        sub=fig.add_axes([.025+j*.218,.038,.203,.235])
        mapview(sub)
        order=np.argsort(x[:,i])
        sub.scatter(*xy[order].T,c=x[order,i],s=1.06,cmap=cm,norm=fn,lw=0,rasterized=True)
        sub.set_title(genes[i],fontsize=7.6,fontstyle="italic",pad=2)
    cb=fig.colorbar(ScalarMappable(fn,cm),cax=fig.add_axes([.915,.068,.011,.17]),
                    ticks=[0,fn.vmax/2,fn.vmax])
    cb.outline.set_visible(False)
    cb.set_label("Log expression",fontsize=6.3,labelpad=2)
    cb.ax.tick_params(length=2,labelsize=6)
    finish(fig,folder,"singlecell",78)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--only",choices=list(TASKS))
    args=parser.parse_args()
    for name,func in TASKS.items():
        if args.only and args.only!=name:
            continue
        folder=args.folder/name
        folder.mkdir(parents=True,exist_ok=True)
        if any(folder.iterdir()):
            raise ValueError("Select an empty output directory")
        func(folder)


def paired(ax,values,ylabel,ticks):
    offsets=np.linspace(-.064,.064,len(values))
    for i,v in enumerate(values):
        ln,=ax.plot([offsets[i],1+offsets[i]],v,color="#A0AFC0",lw=.8,zorder=1)
        verify_points(ln,[[offsets[i],values[i,0]],[1+offsets[i],values[i,1]]])
    for j,color in enumerate([BLUE,RED]):
        ax.scatter(j+offsets,values[:,j],s=15,marker=["o","s"][j],
            color=color,lw=.5,edgecolors="white",zorder=2)
    ax.set(xlim=(-.25,1.25),xticks=[0,1],ylabel=ylabel)
    ax.set_xticklabels(ticks)


def flow(folder):
    rng=np.random.default_rng(44)
    pairs=[]
    events=[]
    for i in range(8):
        base=.28+rng.uniform(-.08,.09)
        change=rng.uniform(.05,.2) if i!=4 else -.025
        row=[]
        for j in [0,1]:
            p=base+j*change
            group=rng.choice(4,6500,p=[.066,.91-p,p,.024])
            mu=np.array([[1.35,1.18],[3.75,1.23],[1.29,3.65],[3.55,3.78]])
            xy=mu[group]+rng.multivariate_normal([0,0],[[.105,.012],[.012,.093]],len(group))
            q=(xy[:,0]>=2.5).astype(int)+2*(xy[:,1]>=2.5)
            row.append(100*(q==2).mean())
            events.append(np.column_stack([np.full(len(q),i+1),np.full(len(q),j),xy,q]))
        pairs.append(row)
    events=np.concatenate(events)
    np.savetxt(folder/"events.csv",events,header="unit,condition,CD4_log10,CD8_log10,quadrant",
               fmt=["%d","%d","%.12g","%.12g","%d"],delimiter=",",comments="")
    pairs=np.array(pairs)
    np.savetxt(folder/"pairs.csv",pairs,comments="",header="A_percent,B_percent",delimiter=",")
    fig=canvas(73,[("A",.018,.946),("B",.691,.946)])
    fig.text(.052,.946,"CD3+ T cells",weight="bold",fontsize=8.5,va="center")
    cm=LinearSegmentedColormap.from_list("flow",["#BBDAF0","#508BC2","#30447F","#962755","#EB7141","#FFD95F"])
    for j in [0,1]:
        a=fig.add_axes([.082+.303*j,.197,.266,.635])
        obs=events[(events[:,0]==1)&(events[:,1]==j)]
        x,y=obs[:,2],obs[:,3]
        v,xe,ye=np.histogram2d(x,y,bins=95,range=[[-.5,5.5],[-.5,5.5]])
        density=gaussian_filter(v,1.6)
        ii=np.clip(np.searchsorted(xe,x)-1,0,94)
        jj=np.clip(np.searchsorted(ye,y)-1,0,94)
        z=density[ii,jj]
        order=np.argsort(z)
        a.scatter(x[order],y[order],c=z[order],s=1.4,cmap=cm,lw=0,vmin=0,vmax=19,rasterized=True)
        a.axvline(2.5,lw=.65,color=INK)
        a.axhline(2.5,lw=.65,color=INK)
        for k,(u,vv) in enumerate([(.05,.08),(.95,.08),(.05,.92),(.95,.92)]):
            a.text(u,vv,f"{100*np.mean(obs[:,4]==k):.1f}%",transform=a.transAxes,
                   va="center",ha="left" if u<.5 else "right",fontsize=7)
        a.set(xlim=(-.5,5.5),ylim=(-.5,5.5),xticks=[0,2.5,5],yticks=[0,2.5,5],xlabel="CD4 (log$_{10}$ a.u.)")
        if not j:
            a.set_ylabel("CD8 (log$_{10}$ a.u.)")
        else:
            a.tick_params(labelleft=False)
        a.set_title(["Condition A","Condition B"][j],fontsize=8,weight="bold",pad=5)
        assert abs(pairs[0,j]-100*np.mean(obs[:,4]==2))<1e-8
    ax=fig.add_axes([.771,.197,.198,.635])
    paired(ax,pairs,"CD8+ CD4− (% of CD3+)",["A","B"])
    ax.set_xlabel("Condition")
    ax.set_title("Matched samples",fontsize=8,weight="bold",pad=5)
    finish(fig,folder,"flow",44)


def field(rng,ratio):
    # Procedural intensity fields, 0.08 micrometres per pixel by construction.
    h,w=600,672
    y,x=np.indices((h,w))/2
    nuclear=np.zeros((h,w))
    reporter=nuclear.copy()
    labels=np.zeros((h,w),dtype=int)
    texture=gaussian_filter(rng.normal(size=(h,w)),4.5)
    for k in range(12):
        cy=52+98*(k//4)+rng.uniform(-15,15)
        cx=42+84*(k%4)+rng.uniform(-10,10)
        a=rng.uniform(0,np.pi)
        u=(x-cx)*np.cos(a)+(y-cy)*np.sin(a)
        v=(y-cy)*np.cos(a)-(x-cx)*np.sin(a)
        angle=np.arctan2(v,u)
        r=np.hypot(u/35,v/29)*(1+.07*np.sin(3*angle+a)+.08*np.sin(5*angle))
        nucleus=np.hypot((u+4)/17,(v-3)/13)<1+.03*np.sin(4*angle)
        cyt=(r<1)&~nucleus&(labels==0)
        if (labels[nucleus]!=0).any():
            raise ValueError("Overlapping nuclei")
        labels[nucleus]=2*k+1
        labels[cyt]=2*k+2
        nuclear[nucleus]=rng.uniform(95,140)
        level=rng.uniform(69,92)
        reporter[cyt]=level*(1-r[cyt]*.55)
        reporter[nucleus]=level*.62*ratio*rng.uniform(.88,1.12)
    def measure(a):
        return rng.poisson(gaussian_filter(a*np.clip(1+texture*3.6,.4,2),2.5)+3).astype(float)
    nuclear,reporter=measure(nuclear),measure(reporter)
    ratios=[(reporter[labels==2*i+1].mean()-3)/(reporter[labels==2*i+2].mean()-3)
             for i in range(12)]
    return nuclear,reporter,labels,np.array(ratios)


def imaging(folder):
    rng=np.random.default_rng(204)
    fig=canvas(86,[("A",.016,.958),("B",.738,.958)])
    pairs=[]
    rows=[]
    for i in range(6):
        factor=rng.uniform(.72,1.32)
        pair=[]
        for j in (0,1):
            n,r,labels,ratios=field(rng,factor*[.68,1.78][j]*rng.uniform(.86,1.15))
            pair.append(np.median(ratios))
            rows.extend((i+1,j,k+1,val) for k,val in enumerate(ratios))
            np.savez_compressed(folder/f"pair{i+1}_{j}.npz",dna=n,reporter=r,labels=labels)
            if i:
                continue
            dna=np.clip((n-3)/180,0,1)
            protein=np.clip((r-3)/140,0,1)
            merged=np.stack([protein,dna*.78+protein*.32,dna+protein*.31],axis=-1)
            for k,image in enumerate([dna,protein,np.clip(merged,0,1)]):
                a=fig.add_axes([.056+k*.221,.498-j*.415,.214,.388])
                a.imshow(image,cmap="gray",vmin=0,vmax=1,interpolation="nearest")
                a.set(xticks=[],yticks=[])
                for spine in a.spines.values():
                    spine.set_visible(False)
                if j==0:
                    a.set_title(["DNA","Reporter","Merge"][k],fontsize=8,pad=5,weight="bold")
                if not k:
                    a.set_ylabel(["Control","Stimulus"][j],fontsize=8)
                if k==2:
                    a.plot([507,632],[582,582],color="white",lw=2,solid_capstyle="butt")
        pairs.append(pair)
    np.savetxt(folder/"cell_ratios.csv",rows,delimiter=",",comments="",
        header="pair,condition,cell,nuclear_to_cytoplasm",fmt=["%d","%d","%d","%.9g"])
    np.savetxt(folder/"field_medians.csv",pairs,delimiter=",",header="control,stimulus",comments="")
    ax=fig.add_axes([.821,.162,.151,.69])
    paired(ax,np.array(pairs),"Nuclear / cytoplasmic signal",["Control","Stimulus"])
    ax.set_ylim(0,max(np.ravel(pairs))*1.16)
    finish(fig,folder,"imaging",204)

TASKS={"singlecell":singlecell,"flow":flow,"imaging":imaging}
if __name__=="__main__":
    main()
