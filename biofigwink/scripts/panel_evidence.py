"""Verified panel pointers and conditional, non-binding layout proposals."""
from copy import deepcopy
from functools import lru_cache
import json
import math
from pathlib import Path

INDEX = Path(__file__).resolve().parents[1] / 'references' / 'panel_evidence_v5.json'


@lru_cache(maxsize=1)
def _index():
    return json.loads(INDEX.read_text(encoding='utf-8'))


def _count(value):
    if value is None:
        return 0
    if isinstance(value, dict):
        value = list(value.values())
    if isinstance(value, (list, tuple, set)):
        return max((_count(x) for x in value), default=0)
    return max(int(value), 0)


def _ink(color):
    # Keep the source swatch intact. Derive a darker print candidate where needed.
    rgb = [int(color[i:i + 2], 16) for i in (1, 3, 5)]
    while True:
        lin = [(x / 255 / 12.92 if x < 11 else ((x / 255 + 0.055) / 1.055)**2.4) for x in rgb]
        if sum(a*b for a,b in zip(lin,(0.2126,0.7152,0.0722))) <= 0.26:
            return '#%02X%02X%02X' % tuple(rgb)
        rgb = [round(x*.92) for x in rgb]


def recommend(view, width_mm=85, groups=None, n=None):
    """Use a qualified view key. n is the largest group or a sequence of sizes.

    Absolute point settings are original trial defaults. The source measurements
    are documented separately in the index. Locked geometry and colours prevail.
    A short or absent palette is never a request to recycle category colours.
    """
    data = _index()['views'].get(view)
    if data is None:
        return {}
    result = deepcopy(data)
    width = float(85 if width_mm is None else width_mm)
    if not math.isfinite(width) or width <= 0:
        raise ValueError("width_mm must be a finite positive width")
    g = len(groups) if isinstance(groups, (dict, set, list, tuple)) else _count(groups)
    count = _count(n)
    style = result['style']
    family = view.split('.')[0]
    narrow = width <= 90
    cutoff = result['crowding']
    dense = count > cutoff['n'] or g > max(1, int(cutoff['groups'] * width / 85))
    equal = family in {'field', 'registration', 'identity', 'feature', 'roc', 'contact', 'residue'}
    style.update(
        width_mm=width, preserve_aspect=equal, dense=dense,
        label_pt=7.5 if narrow else 8.0,
        secondary_line_pt=round(max(.4,style['line_pt']*.68),2),
        reference_line_pt=.42,
        proof='复查最终宽度、最密点、灰度和色觉差异。'
    )
    if dense:
        if family in {'identity','feature'}:
            style['point_pt'] = max(.42, round(style['point_pt'] * math.sqrt(cutoff['n'] / max(count, cutoff['n'])), 2))
        elif family in {'cluster','markers','forest'}:
            style['layout'] = '增加行距或分页，标尺和分组次序保持一致。' + style['layout']
        elif family in {'column','paired','grouped','dose','trajectory'}:
            style['point_pt'] = max(2.6, round(style['point_pt']*.88,2))
            style['layout'] = '按独立分组试排并复查遮挡。' + style['layout']
        if narrow and g >= 4 and family in {'grouped','dose','trajectory','survival','roc'}:
            style['legend'] = '共用上方图例，按实测字宽换行'
    if not equal and family in {'column','paired','grouped','composition'} and g >= 4:
        style['aspect'] = round(min(2.,style['aspect']*1.18),2)
    # Only offer an adequate palette for indexed categorical series.
    palette = style['palette']
    if g > len(palette) and family not in {'volcano','cycle'}:
        palette = []
    style['palette'] = [_ink(c) for c in palette]
    style['palette_origin'] = ('位图局部取样，按白底对比度调暗浅色。' if palette else '沿用项目色义或另选适合的配色。')
    return result


if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('view',nargs='?')
    p.add_argument('--width-mm',type=float,default=85)
    p.add_argument('--groups',type=int)
    p.add_argument('--n',type=int)
    args = p.parse_args()
    out = recommend(args.view,args.width_mm,args.groups,args.n) if args.view else {k:v['status'] for k,v in _index()['views'].items()}
    print(json.dumps(out,indent=2,ensure_ascii=False))
