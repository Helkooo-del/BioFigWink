"""Independent checks of prepared values, image identity and output sizes."""
import csv
import json
from pathlib import Path
import numpy as np
from PIL import Image
import h5py

def rows(name):
    with Path(name).open(encoding="utf8") as f:
        return list(csv.DictReader(f))

def check():
    regions=rows('figures/regions.csv')
    assert [r['well'] for r in regions]==['A12','A01','E12','E01']
    for row in regions:
        x,y,w,h=[int(row[k]) for k in ['x','y','width','height']]
        assert x>=0 and y>=0 and x+w<=1360 and y+h<=1024
        for ch in ['1','2']:
            name=row['well']+ch
            source=Image.open('input/'+name+'.bmp').convert('L')
            converted=Image.open('data/'+name+'.png')
            assert source.size==converted.size and source.tobytes()==converted.tobytes()
    pb=rows('data/pbmc.csv')
    with h5py.File('input/pbmc.h5ad') as h:
        assert [r['barcode'] for r in pb]==[b.decode() for b in h['obs']['index']]
        np.testing.assert_array_equal([[float(r['x']),float(r['y'])] for r in pb],h['obsm']['X_umap'])
    spatial=rows('data/spatial.csv')
    assert len(spatial)==2702 and np.median([int(r['total']) for r in spatial])==28943.5
    with h5py.File('input/spatial.h5') as h:
        g=h['matrix']
        ind=g['indptr'][:]
        genes=list(g['features/name'].asstr()[:])
        idx=[genes.index(k) for k in ['Hpca','Mbp','Gad1']]
        keys=g['barcodes'].asstr()[:]
        indexes=g['indices'][:]
        counts=g['data'][:]
        for j,r in enumerate(spatial):
            assert r['barcode']==keys[j]
            sl=slice(ind[j],ind[j+1])
            c=dict(zip(indexes[sl],counts[sl]))
            assert sum(map(int,c.values()))==int(r['total'])
            assert [int(r[k]) for k in ['Hpca','Mbp','Gad1']]==[c.get(k,0) for k in idx]
    dex=rows('data/dex.csv')
    sig=[r for r in dex if r['padj']!='NA' and float(r['padj'])<.05]
    assert len(dex)==63677 and len(sig)==4028 and sum(float(r['log2FoldChange'])>0 for r in sig)==2211
    assert len(rows('data/grass.csv'))==84 and len(rows('data/penguins.csv'))==344
    for name in 'pbmc airway microscopy hemoglobin grass penguins spatial'.split():
        base=Path('figures')/name
        qc=json.loads(base.with_suffix('.qc.json').read_text(encoding='utf8'))
        assert qc['structural_status']=='pass' and qc['dpi']==600
        size=Image.open(base.with_suffix('.png')).size
        np.testing.assert_allclose(np.array(size)*25.4/600,qc['expected_mm'],atol=.05)
        assert '<text' in base.with_suffix('.svg').read_text(encoding='utf8')
    print('Validated fields, barcodes, spatial counts, DE totals and seven figure exports.')

if __name__=='__main__':
    check()
