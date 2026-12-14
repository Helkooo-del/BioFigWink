"""Prepare compact, traceable rendering tables. Run after fetch.py."""
import csv
import io
import json
import tarfile
from pathlib import Path
import h5py
import numpy as np
from scipy.io import mmread
from scipy.sparse import csc_matrix
from PIL import Image
import xlrd

src = Path('input')
out = Path('data')
out.mkdir(exist_ok=True)

def write(name, head, rows):
    with (out/name).open('w', encoding='utf8', newline='') as f:
        w = csv.writer(f)
        w.writerow(head)
        w.writerows(rows)

def pbmc():
    with h5py.File(src/'pbmc.h5ad') as h:
        obs = h['obs'][:]
        xy = h['obsm']['X_umap']
        types = h['uns/louvain_categories'].asstr()[:]
    with tarfile.open(src/'pbmcraw.tar.gz') as tar:
        def read(file):
            return tar.extractfile('filtered_gene_bc_matrices/hg19/'+file)
        bc = read('barcodes.tsv').read().splitlines()
        genes = [line.decode().strip().split('\t')[1] for line in read('genes.tsv')]
        counts = csc_matrix(mmread(read('matrix.mtx')))
    assert counts.shape == (len(genes),len(bc)) == (32738,2700)
    assert counts.min()>=0 and np.isfinite(xy).all()
    assert len(set(bc)) == len(bc) and len(set(obs['index'])) == 2638
    idx = {b:i for i,b in enumerate(bc)}
    matched = counts[:,[idx[b] for b in obs['index']]]
    markers = 'IL7R LTB CD8A CD8B NKG7 GNLY MS4A1 CD79A CD14 S100A8 FCGR3A MS4A7 FCER1A CST3 PPBP PF4'.split()
    assert all(genes.count(g)==1 for g in markers)
    v = matched[[genes.index(g) for g in markers]].toarray().T
    total = np.asarray(matched.sum(axis=0)).ravel()
    assert np.all(total>0)
    write('pbmc.csv',['barcode','group','x','y','total']+markers,
          ([o['index'].decode(),types[o['louvain']],*pt,n,*a] for o,pt,n,a in zip(obs,xy,total,v,strict=True)))
    print('PBMC',len(obs),types, np.bincount(obs['louvain']), np.median(total))

def brain():
    with h5py.File(src/'spatial.h5') as h:
        g = h['matrix']
        bc = list(g['barcodes'].asstr()[:])
        genes = list(g['features/name'].asstr()[:])
        assert set(g['features/feature_type'].asstr()[:]) == {'Gene Expression'}
        m = csc_matrix(tuple(g[k][:] for k in ['data','indices','indptr']),shape=g['shape'][:])
    with tarfile.open(src/'positions.tar.gz') as t:
        pos = list(csv.reader(io.TextIOWrapper(t.extractfile('spatial/tissue_positions_list.csv'))))
        d = {r[0]:[int(r[5]),int(r[4])] for r in pos if r[1]=='1'}
        scale = json.load(t.extractfile('spatial/scalefactors_json.json'))
        img = t.extractfile('spatial/tissue_hires_image.png').read()
    assert len(d)==len(set(bc))==len(bc)==2702 and set(bc)==set(d)
    xy = np.array([d[b] for b in bc])*scale['tissue_hires_scalef']
    (out/'tissue.png').write_bytes(img)
    assert np.all(xy>=0) and np.all(xy<np.array(Image.open(out/'tissue.png').size))
    keys = ['Hpca','Mbp','Gad1','Slc17a7','Pcp4','Ttr','Prox1','Plp1','Camk2a']
    assert all(genes.count(k)==1 for k in keys)
    a = m[[genes.index(k) for k in keys]].toarray().T
    n = np.asarray(m.sum(axis=0)).ravel()
    assert n.min()>0
    write('spatial.csv',['barcode','x','y','total']+keys,([b,*pt,j,*v] for b,pt,j,v in zip(bc,xy,n,a,strict=True)))
    print('Spatial',xy.min(0),xy.max(0),np.median(n),np.round(np.log1p(a*1e4/n[:,None]).max(0),2))

def images():
    w = xlrd.open_workbook(str(src/'plate.xls'),formatting_info=True)
    s = w.sheet_by_name('PlateLayout')
    def color(r,c):
        return w.xf_list[s.cell_xf_index(r,c)].background.pattern_colour_index
    for row,line,key in [(2,'MCF7',1),(6,'A549',3)]:
        assert s.cell_value(11,key+1)==line and color(row,1)==color(11,key)
        assert s.cell_value(row,1)==-7 and s.cell_value(row,12)==-13 and '-13' in s.cell_value(12,5)
        for col in [1,12]:
            for channel in [1,2]:
                label = f'{s.cell_value(row,0)}{col:02d}{channel}'
                im = Image.open(src/(label+'.bmp')).convert('L')
                assert im.size==(1360,1024)
                im.save(out/(label+'.png'))
pbmc()
brain()
images()
(out/'penguins.csv').write_bytes((src/'penguins.csv').read_bytes())
