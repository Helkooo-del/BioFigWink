"""Render seven independent examples from prepared, measured data."""
from pathlib import Path
import sys
import csv
import numpy as np
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap as Gradient
from matplotlib.lines import Line2D
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'biofigwink'/'scripts'))
from conditions import condition_labels
from fluorescence import channel_views
from publication import apply_style, export_figure, new_figure

data=Path('data')
draft='--draft' in sys.argv
alternate='--alternate' in sys.argv
out=Path('alt' if alternate else 'draft' if draft else 'figures')
out.mkdir(exist_ok=True)
apply_style()
mpl.rcParams.update({'mathtext.fontset':'custom','mathtext.rm':'Arial','mathtext.it':'Arial:italic',
                     'mathtext.bf':'Arial:bold','mathtext.cal':'Arial','mathtext.sf':'Arial',
                     'mathtext.tt':'Arial','mathtext.bfit':'Arial:bold:italic'})
mpl.rcParams.update({'font.size':7.6,'axes.labelsize':7.6,'axes.titlesize':8,
                     'xtick.labelsize':7,'ytick.labelsize':7,'legend.fontsize':7.3,
                     'xtick.major.size':2.6,'ytick.major.size':2.6,'xtick.major.pad':2,
                     'ytick.major.pad':2,'svg.hashsalt':'biofigwink','figure.dpi':160})
def rows(name):
    with (data/name).open(encoding='utf8') as f:
        return list(csv.DictReader(f))

def col(d,k):
    return np.array([float(r[k]) for r in d])

def page(w,h):
    global fig,W,H
    W,H=w,h
    fig=new_figure(w,h,constrained_layout=False)

def box(x,y,w,h,hidden=False):
    a=fig.add_axes([x/W,y/H,w/W,h/H])
    if hidden:
        a.set_axis_off()
    return a

def text(x,y,s,**kw):
    return fig.text(x/W,y/H,s,ha=kw.pop('ha','center'),va='center',**kw)

def tag(x,s):
    text(x,H-3.6,s,fontsize=10,fontweight='bold')

def finish(name):
    if not (draft or alternate):
        export_figure(fig,out/name,(W,H),dpi=600)
    fig.savefig(out/(name+'-view.png'),dpi=152 if draft or alternate else 235)
    plt.close(fig)

def colorbar(x,y,w,h,cmap,low,high,ticks,label):
    c=fig.colorbar(mpl.cm.ScalarMappable(norm=mpl.colors.Normalize(low,high),cmap=cmap),
                   cax=box(x,y,w,h),orientation='horizontal',ticks=ticks)
    c.outline.set_visible(False)
    c.ax.tick_params(length=1.5,pad=1)
    c.ax.set_title(label,fontsize=7.1,pad=3)

def spatial():
    d=rows('spatial.csv')
    x,y=col(d,'x'),col(d,'y')
    page(174,70)
    cmap='magma' if not alternate else 'Spectral_r'
    for i,g in enumerate(['H&E','Hpca','Mbp','Gad1']):
        a=box(1.2+i*43.2,11.5,41.8,51.5,True)
        if i==0:
            a.imshow(Image.open(data/'tissue.png'),interpolation='antialiased')
        else:
            v=np.log1p(1e4*col(d,g)/col(d,'total'))
            if alternate:
                a.imshow(Image.open(data/'tissue.png'),alpha=.45)
            a.scatter(x,y,c=v,s=3.55,linewidth=0,cmap=cmap,vmin=0,vmax=6.5)
        a.set(xlim=(269,1525),ylim=(1750,162),aspect='equal')
        text(22.1+i*43.2,66,g,fontstyle='italic' if i else 'normal',fontsize=8.5)
    colorbar(80,6.3,38,2,cmap,0,6.5,[0,2,4,6],'')
    text(76,7.3,'ln(1 + counts per 10,000)',ha='right',fontsize=7.2)
    finish('spatial')

def cells():
    d=rows('pbmc.csv')
    head=list(d[0])[4:]
    v=np.array([[float(r[k]) for k in head] for r in d])
    markers=head[1:]
    expr=np.log1p(1e4*v[:,1:]/v[:,:1])
    groups=['CD4 T cells','CD8 T cells','NK cells','B cells','CD14+ Monocytes',
            'FCGR3A+ Monocytes','Dendritic cells','Megakaryocytes']
    labels=['CD4 T','CD8 T','NK','B','CD14+ Mono','FCGR3A+ Mono','DC','Megakaryocytes']
    palette=['#E76D62','#6475C5','#AA53A7','#32A568','#E89E2A','#3196B5','#853E73','#47464B']
    idx=np.array([groups.index(r['group']) for r in d])
    x,y=col(d,'x'),col(d,'y')
    page(174,78)
    tag(2.8,'A')
    tag(80,'B')
    a=box(1,4,73,71,True)
    a.scatter(x,y,c=np.array(palette)[idx],s=2.55,lw=0,alpha=.92)
    a.set(xlim=(-12.6,5.4),ylim=(-7,10.9),aspect='equal')
    positions=[(1.55,5.7),(-1.1,-2.35),(.15,-5.15),(2.4,8.7),(-8.3,8.45),(-9.68,-.22),(-4,6.96),(-5.95,-1.95)]
    for i,(u,t) in enumerate(positions):
        a.text(u,t,labels[i] if not alternate else str(i+1),ha='center',va='center',fontsize=7.1)
    a.plot([-9.2,-8.9],[.24,1.58],lw=.48,c='k')
    a.plot([-5.81,-6.47],[-1.53,.46],lw=.48,c='k')
    for dx,dy in [(2.35,0),(0,2.35)]:
        a.annotate('',xy=(-10+dx,-5.75+dy),xytext=(-10,-5.75),arrowprops=dict(arrowstyle='->',shrinkA=0,shrinkB=0,lw=.7))
    a.text(-8.7,-6.2,'UMAP 1',ha='center',va='top',size=6.5)
    a.text(-10.5,-4.45,'UMAP 2',ha='right',va='center',rotation=90,size=6.5)
    b=box(102,28,70,39)
    b.spines[:].set_visible(False)
    b.tick_params(length=0)
    for i,g in enumerate(groups):
        f=expr[idx==i]
        b.scatter(np.arange(len(markers)),np.full(len(markers),i),
                  s=85*(f>0).mean(0),c=f.mean(0),cmap='Purples',vmin=0,vmax=6,
                  edgecolor='#827A93',linewidth=.28)
        b.scatter([-1.02],[i],s=21,color=palette[i],lw=0)
    b.set(xticks=np.arange(16),yticks=np.arange(8),xlim=(-1.62,15.6),ylim=(7.6,-.6))
    b.set_xticklabels(markers,rotation=62,ha='right',rotation_mode='anchor',fontstyle='italic')
    b.set_yticklabels([f'{i+1}  {l}' if alternate else l for i,l in enumerate(labels)])
    colorbar(137,7,30,2.3,'Purples',0,6,[0,2,4,6],'Mean log expression')
    text(103,11.7,'Cells expressing (%)',fontsize=7.1)
    k=box(83,2,40,8,True)
    for j,q in enumerate([25,50,75,100]):
        k.scatter(j,1,s=85*q/100,color='#595959',linewidths=0)
        k.text(j,0,str(q),va='center',ha='center',fontsize=6.8)
    k.set(xlim=(-.5,3.5),ylim=(-.35,1.45))
    finish('pbmc')

def airway():
    d=[r for r in rows('dex.csv') if r['padj']!='NA']
    q=col(d,'padj')
    v=col(d,'log2FoldChange')
    assert (q>0).all() and len(q)==16782
    page(174,84)
    tag(3,'A')
    tag(100,'B')
    a=box(15,13,77,63)
    cool,hot='#3267A0','#C44435'
    x,y=(np.log10(col(d,'baseMean')),v) if alternate else (v,-np.log10(q))
    for color,mask in [('#BFC2C5',q>=.05),(cool,(q<.05)&(v<0)),(hot,(q<.05)&(v>=0))]:
        a.scatter(x[mask],y[mask],s=2.4,alpha=.6,color=color,linewidths=0,rasterized=True)
    if alternate:
        a.set(xlabel='log$_{10}$ mean count',ylabel='log$_2$ fold change')
    else:
        a.axhline(-np.log10(.05),color='k',lw=.48,ls='--')
        a.set(xlim=(-6.7,10.3),ylim=(-2,148),xticks=[-6,-4,-2,0,2,4,6,8,10],
              xlabel='log$_2$ fold change (DEX / control)',ylabel='−log$_{10}$ adjusted P')
        for g,x1,y1 in [('SPARCL1',6.4,140),('DUSP1',.45,137),('VCAM1',-4.7,94),('KLF15',6.4,87)]:
            i=next(i for i,r in enumerate(d) if r['symbol']==g)
            a.annotate(g,(x[i],y[i]),xytext=(x1,y1),fontsize=7,ha='center',fontstyle='italic',
                       arrowprops={'arrowstyle':'-','lw':.5,'shrinkB':1.5})
    b=box(104,13,42,60)
    heat=rows('heat.csv')
    libs=rows('libraries.csv')
    order=[r['Run'] for cond in ('untrt','trt') for r in libs if r['dex']==cond]
    assert [r['cell'] for r in libs[::2]]==[r['cell'] for r in libs[1::2]]
    names={r['id']:r['symbol'] for r in d}
    assert [r['id'] for r in heat]==[r['id'] for r in sorted(d,key=lambda r:float(r['padj']))[:16]]
    m=np.log2(1+np.array([[float(r[k]) for k in order] for r in heat]))
    z=(m-m.mean(1)[:,None])/m.std(1)[:,None]
    assert np.max(abs(z))<=2.5
    grad=Gradient.from_list('z',['#215897','#91BCD7','#FAF9F4','#F09B78','#AD2C31'])
    b.imshow(z,cmap=grad,vmin=-2.5,vmax=2.5,interpolation='nearest',aspect='auto')
    b.axvline(3.5,color='white',lw=1.6)
    b.spines[:].set_visible(False)
    b.yaxis.tick_right()
    b.set_yticks(range(16),[names[r['id']] for r in heat],fontstyle='italic')
    b.set_xticks(range(8),list('12341234'))
    b.tick_params(length=0,pad=2.7)
    b.set_xlabel('Cell line',labelpad=1.8)
    for i,s in enumerate(['Control','DEX']):
        text(114.5+i*21,76.4,s)
    c=fig.colorbar(mpl.cm.ScalarMappable(norm=mpl.colors.Normalize(-2.5,2.5),cmap=grad),
                   cax=box(163,33,2.3,24),ticks=[-2,0,2])
    c.outline.set_visible(False)
    c.ax.tick_params(length=1.5)
    c.ax.set_title('Row z',size=7,pad=4)
    finish('airway')

def protein():
    page(156,76)
    tag(3,'A')
    tag(81,'B')
    a=box(2,4,76,71,True)
    a.imshow(Image.open(data/'tetramer.png'),extent=(0,400,400,0),interpolation='antialiased')
    a.set(xlim=(8,392),ylim=(380,20))
    for x,y,s in [(85,50,'α2'),(333,60,'β1'),(51,347,'β2'),(332,345,'α1')]:
        a.text(x,y,s,ha='center',va='center',fontsize=8.5)
    b=box(83,5,70,70,True)
    b.imshow(Image.open(data/'site.png'),extent=(0,400,400,0),interpolation='antialiased')
    b.set(xlim=(44,356),ylim=(356,44))
    if alternate:
        b.set(xlim=(0,400),ylim=(400,0))
    for x,y,s in [(259,77,'His58'),(174,309,'His87')]:
        b.text(x,y,s,ha='center',va='center',fontsize=8)
    for x,y,u,v,s in [(158,209,96,235,'Fe'),(209,192,256,167,'Heme')]:
        b.annotate(s,(x,y),xytext=(u,v),ha='center',va='center',fontsize=8,
                   arrowprops=dict(arrowstyle='-',lw=.54,shrinkB=0))
    text(40,4,'Deoxyhemoglobin',fontsize=8)
    text(118,4,'α1 heme pocket',fontsize=8)
    finish('hemoglobin')

def microscopy():
    from matplotlib.patches import Rectangle
    page(174,132)
    # Both cell lines have a verified control and a single active dose.
    groups = condition_labels([{"name":"Control","dose":"0 ng/mL"},
                               {"name":"TNF-α","dose":"100 ng/mL"}])
    colors = ["#285aff", "#00ff00"]  # DAPI and FITC
    details=[]
    for i,r in enumerate(['A','E']):
        left=16+79.1*i
        text(left+38.3,128,['MCF7','A549'][i],fontweight='bold',fontsize=9)
        for j,c in enumerate(['12','01']):
            x=left+j*38.6
            text(x+18.9,122.4,groups['labels'][j],fontsize=8)
            def channel(k):
                return np.asarray(Image.open(data/(r+c+k+'.png')),dtype=float)
            n=channel('2')
            f=channel('1')
            # Rank tiles only by nuclear-channel occupancy. Use the median.
            tiles=[]
            for y0 in [56,342,628]:
                for x0 in [72,454,836]:
                    area=(n[y0:y0+340,x0:x0+452]>25).sum()
                    tiles.append((area,x0,y0))
            _,x0,y0=sorted(tiles)[4]
            details.append([r+c,x0,y0,452,340])
            n=np.clip((n-6)/209,0,1)
            f=np.clip((f-9)/168,0,1)
            singles,rgb=channel_views([n,f],colors)
            for k,im in enumerate([rgb,*singles,rgb]):
                y=120-(k+1)*28.5-k*.88
                a=box(x,y,37.8,28.5,True)
                if k:
                    im=im[y0:y0+340,x0:x0+452]
                a.imshow(im,interpolation='none')
                if not k:
                    a.add_patch(Rectangle((x0-.5,y0-.5),452,340,edgecolor='white',lw=.65,fill=False))
                if not i and not j:
                    text(13.8,y+14.25,['Field','DAPI','NF-κB','Merge'][k],ha='right')
    # Check actual rendered headers and planes, not just the job configuration.
    headers=[t.get_text() for t in fig.texts if t.get_position()[1] == 122.4/H]
    if headers != groups["labels"]*2 or any("ng/mL" in t.get_text() for t in fig.texts):
        raise ValueError("Check treatment labels and move fixed doses to the caption")
    for col in range(4):
        planes=[np.asarray(ax.images[0].get_array()) for ax in fig.axes[4*col:4*col+4]]
        field,dapi,fitc,merged=planes
        _,x0,y0,dx,dy=details[col]
        if any(p.ndim != 3 for p in planes):
            raise ValueError("Unexpected grayscale fluorescence panel")
        np.testing.assert_allclose(merged,np.clip(dapi+fitc,0,1))
        np.testing.assert_array_equal(merged,field[y0:y0+dy,x0:x0+dx])
    with (out/'regions.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['well','x','y','width','height'])
        w.writerows(details)
    finish('microscopy')

def ecology():
    d=rows('penguins.csv')
    good=[r for r in d if 'NA' not in (r['bill_length_mm'],r['bill_depth_mm'],r['flipper_length_mm'],r['body_mass_g'])]
    assert len(d)==344 and len(good)==342
    page(164,77)
    palette=['#DF8507','#984EBA','#168F91']
    for i,(xkey,ykey,xlabel,ylabel) in enumerate([
            ('bill_length_mm','bill_depth_mm','Bill length (mm)','Bill depth (mm)'),
            ('flipper_length_mm','body_mass_g','Flipper length (mm)','Body mass (kg)')]):
        text(3+i*82,66,'AB'[i],fontweight='bold',fontsize=10)
        x0=13+i*82
        a=box(x0,12,57,48)
        t=box(x0,60.8,57,10,True)
        s=box(x0+57.8,12,10,48,True)
        xr,yr=[((30,62),(12.5,22.5)),((168,234),(2.4,6.6))][i]
        a.set(xlim=xr,ylim=yr,xlabel=xlabel,ylabel=ylabel)
        t.set_xlim(xr)
        s.set_ylim(yr)
        for k,g in enumerate(['Adelie','Chinstrap','Gentoo']):
            group=[r for r in good if r['species']==g]
            x,y=col(group,xkey),col(group,ykey)/(1000 if i else 1)
            color=palette[k]
            a.scatter(x,y,marker='o^s'[k],s=[12,16,11][k],lw=.28,ec='white',fc=color,alpha=.89,label=g.replace('Adelie','Adélie'))
            for ax,values,lim in [(t,x,xr),(s,y,yr)]:
                if alternate:
                    ax.hist(values,bins=np.linspace(*lim,18),histtype='step',orientation='vertical' if ax==t else 'horizontal',color=color)
                else:
                    from scipy.stats import gaussian_kde
                    p=np.linspace(*lim,220)
                    den=gaussian_kde(values)(p)
                    if ax==t:
                        ax.fill_between(p,0,den,color=color,alpha=.18,lw=0)
                        ax.plot(p,den,color=color,lw=.9)
                    else:
                        ax.fill_betweenx(p,0,den,color=color,alpha=.18,lw=0)
                        ax.plot(den,p,color=color,lw=.9)
    fig.legend(*a.get_legend_handles_labels(),loc='upper center',bbox_to_anchor=(.5,1.015),
               ncols=3,handletextpad=.3,columnspacing=1.6,markerscale=1.25)
    finish('penguins')

def plant():
    d=rows('grass.csv')
    assert len(d)==84 and len({r['Plant'] for r in d})==12
    page(144,66)
    for i,g in enumerate(['Quebec','Mississippi']):
        a=box(16+i*65,13,59,43)
        a.set(xlim=(50,1040),ylim=(0,49),xticks=[100,250,500,750,1000],yticks=range(0,50,10))
        text(45.5+i*65,60,g,fontweight='bold',fontsize=8)
        if not i:
            a.set_ylabel('CO$_2$ uptake (µmol m$^{-2}$ s$^{-1}$)')
        else:
            a.tick_params(labelleft=False)
        for k,cond in enumerate(['nonchilled','chilled']):
            group=[r for r in d if r['Type']==g and r['Treatment']==cond]
            ids=sorted({r['Plant'] for r in group})
            mat=[]
            for key in ids:
                plant=[r for r in group if r['Plant']==key]
                x,y=col(plant,'conc'),col(plant,'uptake')
                assert x.tolist()==[95,175,250,350,500,675,1000]
                mat.append(y)
            assert len(mat)==3
            color=['#101010','#686868'][k]
            if alternate:
                for series in mat:
                    a.plot(x,series,color=color,lw=.6,linestyle=['-','--'][k],marker='os'[k],ms=2)
            else:
                for series in mat:
                    a.scatter(x,series,marker='os'[k],s=6,ec=color,lw=.45,fc='none',alpha=.77)
            a.plot(x,np.mean(mat,axis=0),color=color,lw=1.1,marker='os'[k],ms=3.6,
                   markerfacecolor=['black','white'][k],linestyle=['-','--'][k],label=['Nonchilled','Chilled'][k])
        if i:
            a.legend(loc='upper right',ncol=2,handlelength=1.7,columnspacing=1)
    text(78,3.5,'Ambient CO$_2$ (µL/L)')
    finish('grass')

if __name__=='__main__':
    for func in [spatial,cells,airway,protein,microscopy,ecology,plant]:
        if not [x for x in sys.argv[1:] if not x.startswith('--')] or func.__name__ in sys.argv:
            func()
