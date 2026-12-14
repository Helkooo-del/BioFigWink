"""Extract PDF image streams at native resolution. Run with PyMuPDF separately."""

import sys
from pathlib import Path

import pymupdf

root, out = map(Path, sys.argv[1:])
out.mkdir(parents=True, exist_ok=True)
with pymupdf.open(root / "blot.pdf") as d:
    info = d[0].get_image_info(xrefs=True)
    assert [x["xref"] for x in info] == [12, 13, 14, 15]
    images = [pymupdf.Pixmap(d, i) for i in [12, 13, 14]]
    assert all(
        abs(a["bbox"][3] - b["bbox"][1]) < 0.001 for a, b in zip(info, info[1:3])
    )
    assert all(i.width == 2057 and i.n == 3 for i in images)
    data = b"".join(x.samples for x in images)
    pymupdf.Pixmap(pymupdf.csRGB, 2057, 1091, data, False).save(str(out / "flag.png"))
    pymupdf.Pixmap(d, 15).save(str(out / "load.png"))
with pymupdf.open(root / "wb2.pdf") as d:
    assert d[0].get_image_info(xrefs=True)[0]["xref"] == 7
    full = pymupdf.Pixmap(d, 7)
    assert (full.width, full.height, full.n, full.stride) == (1368, 1100, 3, 4104)
    full.save(str(out / "zc3h4.png"))
    # Blot 2 is shifted relative to blot 1. Keep the entire width and source x positions.
    lower = pymupdf.Pixmap(pymupdf.csRGB, 1368, 500, full.samples[600 * full.stride:], False)
    lower.save(str(out / "zc3h4-lower.png"))
