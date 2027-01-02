"""Fixed-canvas exports and structural QC. Does not perform statistics or visual review."""
from pathlib import Path
import hashlib
import json
import math
import platform
import xml.etree.ElementTree as ET

import matplotlib as mpl
from matplotlib import font_manager
from matplotlib.figure import Figure
from matplotlib.text import Text

def apply_style(journal='cell', chinese=False, palette=None):
    """Local style defaults; caller must verify current target-journal requirements."""
    if journal not in ('cell', 'nature', 'science', 'custom'):
        raise ValueError('Choose cell, nature, science, or custom.')
    fonts = ['Arial'] + (['SimSun'] if chinese else [])
    resolved = {name: font_manager.findfont(
        font_manager.FontProperties(family=name), fallback_to_default=False)
        for name in fonts}
    if palette is not None:
        if not palette:
            raise ValueError('Empty palette')
        mpl.rcParams['axes.prop_cycle'] = mpl.cycler(color=list(palette.values()))
    else:
        mpl.rcParams['axes.prop_cycle'] = mpl.rcParamsDefault['axes.prop_cycle']
    mpl.rcParams.update({
        'text.color': '#000000', 'axes.labelcolor': '#000000',
        'xtick.color': '#000000', 'ytick.color': '#000000',
        'legend.labelcolor': '#000000', 'axes.titlecolor': '#000000',
        'axes.edgecolor': '#000000',
        'font.family': fonts, 'font.size': 7, 'axes.labelsize': 7,
        'axes.titlesize': 7, 'xtick.labelsize': 6.5, 'ytick.labelsize': 6.5,
        'legend.fontsize': 6.5, 'legend.frameon': False,
        'axes.linewidth': 0.6, 'lines.linewidth': 1,
        'lines.markersize': 3, 'axes.spines.top': False,
        'axes.spines.right': False, 'axes.grid': False,
        'xtick.major.width': 0.6, 'ytick.major.width': 0.6,
        'xtick.major.size': 2.5, 'ytick.major.size': 2.5,
        'pdf.fonttype': 42, 'ps.fonttype': 42, 'svg.fonttype': 'none',
        'axes.unicode_minus': True, 'savefig.bbox': None,
        'savefig.facecolor': 'white', 'figure.facecolor': 'white',
        'savefig.transparent': False, 'text.usetex': False,
        'mathtext.fontset': 'custom', 'mathtext.rm': 'Arial',
        'mathtext.it': 'Arial:italic', 'mathtext.bf': 'Arial:bold',
        'mathtext.cal': 'Arial', 'mathtext.sf': 'Arial', 'mathtext.tt': 'Arial',
    })
    return {'journal_working_preset': journal, 'fonts': resolved, 'palette': palette,
            'panel_size_pt': 8 if journal == 'nature' else 9,
            'panel_case': 'lower' if journal == 'nature' else 'upper'}


def new_figure(width_mm, height_mm, **kwargs):
    if not all(math.isfinite(x) and x > 0 for x in (width_mm, height_mm)):
        raise ValueError('Physical dimensions must be finite and positive.')
    import matplotlib.pyplot as plt
    if 'layout' not in kwargs:
        kwargs.setdefault('constrained_layout', True)
    return plt.figure(figsize=(width_mm / 25.4, height_mm / 25.4),
                      **kwargs)


def panel_label(fig, label, x, y, journal='cell'):
    """Place in explicit figure fractions chosen to align panel labels."""
    return fig.text(x, y, label, fontsize=8 if journal == 'nature' else 9,
                    weight='bold', ha='left', va='top', family='Arial')


def _sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def pdf_fonts(resources, seen=None):
    """Inspect simple and composite font streams, including nested form XObjects."""
    if seen is None:
        seen = set()
    result = []
    fonts = resources["/Font"] if "/Font" in resources else {}
    for ref in fonts.values():
        root = ref.get_object()
        descendants = root["/DescendantFonts"] if "/DescendantFonts" in root else [root]
        for child in descendants:
            font = child.get_object()
            desc = font["/FontDescriptor"] if "/FontDescriptor" in font else {}
            embedded = any(key in desc and bool(desc[key].get_data())
                           for key in ("/FontFile", "/FontFile2", "/FontFile3"))
            result.append(dict(name=str(font.get("/BaseFont", "")),
                               type=str(font.get("/Subtype","")),embedded=embedded))
    objects = resources["/XObject"] if "/XObject" in resources else {}
    for ref in objects.values():
        obj = ref.get_object()
        if obj.get("/Subtype") == "/Form" and "/Resources" in obj and id(obj) not in seen:
            seen.add(id(obj))
            result.extend(pdf_fonts(obj["/Resources"], seen))
    return result


def export_figure(fig: Figure, stem, expected_mm, dpi=600,
                  sources=(), config=None, review=None, *, allow_table=False,
                  bar_outline="auto", bar_context=("", "")):
    """Write PNG, PDF, SVG, QC JSON. Raise if structural checks fail.

    Caller must visually inspect outputs and validate data, statistics, overlap,
    source image resolution, mathematical glyphs, and accessibility separately.
    """
    from PIL import Image
    import pypdf
    if __package__:
        from .readout import check
    else:
        from readout import check
    check(fig, strict=False, allow_table=allow_table)
    if not math.isfinite(dpi) or dpi <= 0:
        raise ValueError('DPI must be finite and positive.')
    width, height = map(float, expected_mm)
    if not all(math.isfinite(x) and x > 0 for x in (width, height)):
        raise ValueError('Expected dimensions must be finite and positive.')
    actual = tuple(float(x) * 25.4 for x in fig.get_size_inches())
    if any(abs(a - b) > 0.01 for a, b in zip(actual, (width, height))):
        raise ValueError(f'Canvas {actual} mm differs from expected_mm.')
    inputs = []
    for item in sources:
        p = Path(item).resolve(strict=True)
        inputs.append({'path': str(p), 'sha256': _sha256(p)})
    stem = Path(stem)
    stem.parent.mkdir(parents=True, exist_ok=True)
    paths = {ext: Path(str(stem) + '.' + ext) for ext in ('png', 'pdf', 'svg')}
    import warnings
    with warnings.catch_warnings():
        warnings.filterwarnings("error", message="Glyph .* missing from font.*")
        try:
            fig.canvas.draw()
        except UserWarning as error:
            raise ValueError(f"Resolve missing glyph before export: {error}") from error
    if __package__:
        from . import bar_edges
    else:
        import bar_edges
    outlines = bar_edges.apply(fig, bar_outline, *bar_context)
    renderer = fig.canvas.get_renderer()
    visible_labels = []
    outside = []
    text_fonts = []
    hidden_tick_ids = set()
    for ax in fig.axes:
        if not ax.get_visible():
            hidden_tick_ids.update(map(id, ax.findobj(Text)))
        for axis in (ax.xaxis, ax.yaxis):
            if not ax.axison or not axis.get_visible():
                hidden_tick_ids.update(map(id, axis.findobj(Text)))
                continue
            lo, hi = sorted(axis.get_view_interval())
            for tick in list(axis.get_major_ticks()) + list(axis.get_minor_ticks()):
                if tick.get_loc() < lo or tick.get_loc() > hi:
                    hidden_tick_ids.update((id(tick.label1), id(tick.label2)))
    for artist in fig.findobj(match=Text):
        if not artist.get_visible() or artist.get_alpha() == 0 or not artist.get_text() or id(artist) in hidden_tick_ids:
            continue
        visible_labels.append(artist)
        bounds = artist.get_window_extent(renderer)
        canvas = fig.bbox
        if (bounds.x0 < canvas.x0 - 1 or bounds.y0 < canvas.y0 - 1 or
                bounds.x1 > canvas.x1 + 1 or bounds.y1 > canvas.y1 + 1):
            outside.append(artist.get_text())
        text_fonts.append({'text': artist.get_text(), 'size_pt': artist.get_fontsize(),
                           'font_path': font_manager.findfont(
                               artist.get_fontproperties(), fallback_to_default=False)})
    with warnings.catch_warnings(), mpl.rc_context({'savefig.bbox': None, 'pdf.fonttype': 42,
                         'svg.fonttype': 'none', 'savefig.transparent': False}):
        warnings.filterwarnings("error", message="Glyph .* missing from font.*")
        for ext, path in paths.items():
            try:
                fig.savefig(path, format=ext, dpi=dpi, bbox_inches=None,
                            facecolor='white', transparent=False)
            except UserWarning as error:
                raise ValueError(f"Resolve missing glyph in {ext} export: {error}") from error
    checks = []

    def check(name, passed, observed):
        checks.append({'name': name, 'passed': bool(passed), 'observed': observed})

    check('visible_text_inside_canvas', not outside, outside)
    with Image.open(paths['png']) as im:
        target_px = (width / 25.4 * dpi, height / 25.4 * dpi)
        check('png_pixels', all(abs(a-b) <= 1 for a,b in zip(im.size, target_px)),
              {'pixels': im.size, 'target_unrounded': target_px})
        check('png_rgb', im.mode in ('RGB', 'RGBA'), im.mode)
        observed_dpi = im.info.get('dpi', (0, 0))
        check('png_dpi', all(abs(v - dpi) < 0.1 for v in observed_dpi), observed_dpi)
    with paths["pdf"].open("rb") as stream:
        reader = pypdf.PdfReader(stream)
        page = reader.pages[0]
        pdf_mm = [float(x)*float(page.user_unit)*25.4/72
                  for x in (page.mediabox.width, page.mediabox.height)]
        check("pdf_size_mm", all(abs(a-b)<0.02 for a,b in zip(pdf_mm,(width,height))),pdf_mm)
        font_info = pdf_fonts(page["/Resources"])
        check("pdf_fonts_embedded_no_type3",
              (bool(font_info) or not text_fonts) and all(f["embedded"] and
              f["type"] != "/Type3" for f in font_info),font_info)
        content = page.extract_text().strip()
        check("pdf_text_retained", bool(content) or not text_fonts,
              {"text_characters":len(content)})
    root = ET.parse(paths['svg']).getroot()
    svg_mm = tuple(float(root.attrib[key][:-2]) * 25.4/72
                   for key in ('width', 'height'))
    check('svg_size_mm', all(abs(a-b)<0.01 for a,b in zip(svg_mm, (width,height))), svg_mm)
    text_count = len(list(root.iter('{http://www.w3.org/2000/svg}text')))
    check('svg_text_retained', text_count > 0 or not text_fonts, text_count)
    bar_edges.verify(root, outlines)
    report = {
        'bar_outlines': outlines,
        'structural_status': 'pass' if all(x['passed'] for x in checks) else 'fail',
        'expected_mm': [width, height], 'dpi': dpi, 'checks': checks,
        'visual_review': 'not_performed_by_exporter',
        'scientific_review': 'not_performed_by_exporter',
        'accessibility_review': 'not_performed_by_exporter',
        'source_image_effective_dpi': 'not_checked_by_exporter',
        'text_fonts': text_fonts, 'sources': inputs, 'config': config or {},
        'versions': {'python': platform.python_version(), 'matplotlib': mpl.__version__,
                     'pypdf': pypdf.__version__},
        'files': {key: {'path': str(path.resolve()), 'sha256': _sha256(path)}
                  for key, path in paths.items()},
    }
    if review is not None:
        if __package__:
            from .visual_qc import inspect_figure
        else:
            from visual_qc import inspect_figure
        report['screening'] = inspect_figure(fig, **review)
        report['source_image_effective_dpi'] = 'axes_images_only_see_screening'
        report['visual_review'] = 'automated_screen_only'
        if review.get('palette') and isinstance(report['screening']['palettes'],list):
            report['accessibility_review'] = 'palette_screen_only'
    if __package__:
        from .design_review import artwork_checks, dimensions
    else:
        from design_review import artwork_checks, dimensions
    report["panels_mm"] = dimensions(fig)
    report["artwork_review"] = artwork_checks(visible_labels)
    report["review_required"] = bool(any(report["artwork_review"].values())
                                     or report.get("screening",{}).get("flags"))
    report_path = Path(str(stem) + '.qc.json')
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    if report['structural_status'] != 'pass':
        raise RuntimeError(f'Export QC failed; inspect {report_path}')
    return report
