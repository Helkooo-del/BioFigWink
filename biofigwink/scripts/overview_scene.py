"""Compose a single finding at print and thumbnail scale, with evidence outside the art."""

import json
from pathlib import Path

import numpy as np
from matplotlib import pyplot as plt
from matplotlib.patches import Ellipse, FancyArrowPatch
from matplotlib.path import Path as Curve

if __package__:
    from . import illustrations as art
    from . import panels, overview_examples
    from . import paper_overview as symbols
    from .intent import need
else:
    import illustrations as art
    import panels, overview_examples
    import paper_overview as symbols
    from intent import need


def select(d):
    claims = {c["id"]: c for c in d["claims"]}
    focus = d.get("focus", next(iter(claims)) if len(claims) == 1 else None)
    need(focus in claims, "Resolve one central finding from the manuscript")
    c = claims[focus]
    need(
        c["evidence"] == "measured",
        "Keep an observed claim primary and mark hypotheses separately",
    )
    paired = c.get("relation", "response") == "contrast"
    need(
        c.get("relation", "response") in ("response", "contrast"),
        "No implied pathway or direct binding",
    )
    if paired:
        need(c.get("shared", "").strip(), "Confirm the shared context for both arms")
    need(
        c["condition"].strip().casefold() != c["comparator"].strip().casefold(),
        "Indistinguishable conditions",
    )
    cards = json.loads(
        (
            Path(__file__).resolve().parents[1] / "references/overview-patterns.json"
        ).read_bytes()
    )
    codes = [107, 264, 170] if paired else [1, 4]
    if d["illustrations"] == ["airway", "smooth_muscle"]:
        codes.append(23)
    refs = [cards["examples"][str(k)] for k in codes]
    return c, paired, refs


def twin(box, tag, state):
    """Schematic, same cell and nucleus on both sides. Repeated motifs have no count meaning."""
    ax = box.axis(off=True)
    ax.set(xlim=(0, 100), ylim=(39, 0))
    ax.set_gid(tag)
    shape = [
        (1, 33),
        (20, 26),
        (18, 6),
        (43, 5),
        (67, 4),
        (75, 9),
        (96, 2),
        (80, 11),
        (85, 28),
        (57, 32),
        (36, 36),
        (24, 27),
        (1, 33),
    ]
    art.curve(ax, shape, "#FCE2CF", "#AC574D", 0.97)
    for y in [0, 1.45, 2.9]:
        art.curve(
            ax,
            [(10, 30), (27, 21 + y), (19, 4 + y), (55, 6 + y)],
            ec="#F2AD8D",
            lw=0.75,
        )
        art.curve(
            ax,
            [(30, 28 - y), (68, 41 - y), (72, 23 - y), (85, 10)],
            ec="#ED9E7D",
            lw=0.75,
        )
    ax.add_patch(
        Ellipse((34, 20), 24, 12, angle=-12, fc="#8F6498", ec="#68416F", lw=0.65)
    )
    ax.add_patch(Ellipse((33, 19.5), 19, 9, angle=-12, fc="#B798BA"))
    ax.add_patch(Ellipse((37, 19), 6, 4, angle=-11, fc="#784979"))
    for x, y in [(27, 19), (30, 22), (32, 17.5), (33, 20), (38, 16.5), (41, 19.5)]:
        ax.add_patch(Ellipse((x, y), 1.7, 1.1, fc="#906795"))
    color = {"higher": "#C12749", "lower": "#47538C"}.get(state, "#235F80")
    for x, y in [(49, 16), (53, 24)]:
        pts = [
            (x, y),
            (x + 3, y + 5),
            (x + 5, y - 4),
            (x + 10, y - 1),
            (x + 15, y + 2),
            (x + 14, y - 6),
            (x + 21, y - 4),
        ]
        art.curve(ax, pts, ec=color, lw=1.85 if state == "higher" else 1.4)
        ax.add_patch(Ellipse((x, y), 1.9, 1.9, fc=color))
        for k in range(3):
            ax.add_patch(Ellipse((x + 22 + k * 1.3, y - 4), 0.83, 0.83, fc=color))
    return ax


def fibers(box, tag):
    """Aligned smooth muscle bundle. Hold geometry constant across comparisons."""
    a = box.axis(off=True)
    a.set(xlim=(0, 100), ylim=(54, 0))
    a.set_gid(tag)
    for k, (cx, y, w) in enumerate([(50, 12, 0.78), (49, 27, 1), (54, 42, 0.78)]):
        from matplotlib.transforms import Affine2D

        tr = (
            Affine2D()
            .scale(w, 0.87 if k != 1 else 1.1)
            .skew_deg(0, -12)
            .translate(cx, y)
        )
        pts = [
            (-46, 0),
            (-27, 1),
            (-18, -9.4),
            (-2, -9.4),
            (18, -9.4),
            (28, 0),
            (46, 0),
            (28, 0),
            (13, 9.4),
            (0, 9.4),
            (-17, 9.4),
            (-25, -0.5),
            (-46, 0),
        ]
        art.curve(a, pts, "#FAD1B9" if k != 1 else "#F4A285", "#B75148", 0.78, tr)
        for sign in (-1, 1):
            for j in (4.6, 6.6):
                art.curve(
                    a,
                    [(-31, 0), (-10, j * sign * 1.45), (10, j * sign * 1.45), (31, 0)],
                    ec="#FFF1D8",
                    lw=0.85,
                    tf=tr,
                )
        a.add_patch(Ellipse((0, 0), 23, 7.7, fc="#75436C", transform=tr + a.transData))
        a.add_patch(
            Ellipse((-2, -0.4), 13, 3.8, fc="#A77596", transform=tr + a.transData)
        )
        a.add_patch(
            Ellipse((3, -0.7), 3.3, 2.1, fc="#5F3158", transform=tr + a.transData)
        )
    return a


def render(width, j, d, ref):
    c, paired, refs = select(d)
    square = j.get("format", "square") == "square"
    height = width if square else width * 0.5
    scale = width / (139.7 if square else 178)
    fig = plt.figure(figsize=(width / 25.4, height / 25.4), dpi=144)
    page = panels.Box(fig, 0, 0, width, height)
    texts = []
    marks = []

    def box(x, y, w, h):
        return page.child(x * width, y * height, w * width, h * height)

    def txt(x, y, s, size=12, weight="normal", color="#111111", **kw):
        t = page.text(
            x * width,
            y * height,
            s,
            fontsize=size * scale,
            weight=weight,
            color=color,
            linespacing=1.2,
            **kw,
        )
        texts.append((t, s))
        return t

    def arrow(coords, tip="-|>", lw=1.35, color="#473E4D", dashed=False):
        verts = [(x, 1 - y) for x, y in coords]
        path = Curve(verts, [1, 4, 4, 4] if len(coords) == 4 else [1, 2])
        patch = FancyArrowPatch(
            path=path,
            transform=fig.transFigure,
            arrowstyle=tip,
            mutation_scale=13 * scale,
            color=color,
            lw=lw * scale,
            linestyle=(0, (3, 3)) if dashed else "-",
        )
        fig.add_artist(patch)
        marks.append((patch, path))

    def glyph(key, region, tag):
        if key == "smooth_muscle":
            return fibers(region, tag)
        if key in d.get("vectors", {}):
            a = symbols.custom(region, tag, d["vectors"][key])
        elif key in symbols.ICONS:
            a = symbols.ICONS[key](region)
        else:
            a = symbols.molecule(region, key, tag)
        a.set_gid(tag)
        return a

    def result(x, y, sz, tag):
        glyph(
            c["symbol"],
            box(x - sz / 2, y - sz * width / height / 2, sz, sz * width / height),
            tag,
        )

    def change(x, y):
        sign = {"higher": 1, "lower": -1, "unchanged": 0}[c["direction"]]
        if sign:
            dy = 0.031 * width / height * sign
            arrow(
                [(x, y + dy), (x, y - dy)],
                lw=2.6,
                color="#BE244C" if sign > 0 else "#1A6599",
            )
        else:
            txt(x, y, "=", 19, "bold")

    a, b = d["illustrations"]
    # Only an explicitly identified airway section carries a site callout.
    zoom = [a, b] == ["airway", "smooth_muscle"]
    if square:
        glyph(a, box(0.085, 0.018, 0.318, 0.318), "source")
        glyph(
            b,
            box(0.525, 0.039, 0.415, 0.242)
            if b == "smooth_muscle"
            else box(0.59, 0.015, 0.30, 0.30),
            "detail",
        )
        if zoom:
            for side in (-1, 1):
                arrow(
                    [(0.382, 0.177 + side * 0.018), (0.574, 0.16 + side * 0.087)],
                    "-",
                    0.82,
                    "#73434A",
                    True,
                )
        txt(0.50, 0.371, d["context"], 14.2, "bold")
    else:
        glyph(a, box(0.04, 0.015, 0.235, 0.47), "source")
        glyph(
            b,
            box(0.025, 0.54, 0.27, 0.31)
            if b == "smooth_muscle"
            else box(0.06, 0.51, 0.2, 0.4),
            "detail",
        )
        txt(0.161, 0.921, d["context"], 9.5, "bold")
    if paired:
        x0, x1 = (0.255, 0.745) if square else (0.492, 0.832)
        mid = (x0 + x1) / 2
        txt(mid, 0.467 if square else 0.106, c["shared"], 15.3, "bold", "#204C70")
        for k, x in enumerate([x0, x1]):
            sign = 1 if k else -1
            y = 0.467 if square else 0.106
            end = 0.563 if square else 0.251
            arrow(
                [
                    (mid + sign * 0.074, y),
                    (mid + sign * 0.158, y),
                    (x, end - 0.094),
                    (x, end),
                ],
                lw=1.45,
                color="#235F80",
            )
            txt(
                x,
                0.605 if square else 0.335,
                c["condition"] if k else c["comparator"],
                12 if square else 11.2,
                "bold" if k else "normal",
            )
            yy = 0.762 if square else 0.612
            if zoom and c["symbol"] == "rna" and "rna" not in d.get("vectors", {}):
                w = 0.438 if square else 0.304
                twin(
                    box(
                        x - w / 2,
                        yy - w * width / height * 0.196,
                        w,
                        w * width / height * 0.392,
                    ),
                    "target" if k else "reference",
                    c["direction"] if k else "reference",
                )
                if k:
                    change(x + w * 0.447, yy - 0.003)
            else:
                result(x, yy, 0.187 if square else 0.14, "target" if k else "reference")
                if k:
                    change(x + (0.137 if square else 0.105), yy)
        # Keep one common readout, the comparative mark belongs only to the test arm.
        out = txt(
            mid,
            0.923 if square else 0.901,
            c["outcome"],
            14.5 if square else 13,
            "bold",
            style="italic" if c["symbol"] == "rna" else "normal",
        )
        what = txt(
            mid, 0.923 if square else 0.901, c["readout"], 14.5 if square else 13
        )
        gap = 0.011
        span1, span2 = [
            u.get_window_extent().width / fig.bbox.width for u in (out, what)
        ]
        out.set_x(mid - (span2 + gap) / 2)
        what.set_x(mid + (span1 + gap) / 2)
    else:
        cx = 0.5 if square else 0.667
        txt(cx, 0.492 if square else 0.155, c["condition"], 15, "bold")
        y = 0.698 if square else 0.535
        result(cx, y, 0.228 if square else 0.21, "target")
        change(cx + 0.17, y)
        txt(
            cx,
            0.879 if square else 0.833,
            c["outcome"],
            16,
            "bold",
            style="italic" if c["symbol"] == "rna" else "normal",
        )
        txt(cx, 0.945 if square else 0.923, c["readout"], 12.3)
    fig.canvas.draw()
    # Glyph, arrow and text checks are in actual output coordinates.
    renderer = fig.canvas.get_renderer()
    for t, label in texts:
        need(t.get_text() == label, "Changed label")
        bb = t.get_window_extent(renderer)
        for peer, _ in texts:
            if peer is not t:
                need(
                    not bb.overlaps(peer.get_window_extent(renderer)),
                    "Labels overlap. Shorten or reflow before export",
                )
        for ax in fig.axes:
            for p in ax.patches:
                need(
                    not p.get_transform()
                    .transform_path(p.get_path())
                    .intersects_bbox(bb),
                    "Label intersects artwork. Rephrase or reflow",
                )
        for m, path in marks:
            need(
                not fig.transFigure.transform_path(path).intersects_bbox(
                    bb.padded(m.get_linewidth() * fig.dpi / 72), filled=False
                ),
                "Label intersects arrow",
            )
    for index, (patch, path) in enumerate(marks):
        patch.set_gid("relationship-" + str(index + 1))
    if c["direction"] != "unchanged":
        arrow_patch, track = marks[-1]
        delta = track.vertices[-1, 1] - track.vertices[0, 1]
        need(
            arrow_patch.get_visible()
            and arrow_patch in fig.artists
            and (delta > 0) == (c["direction"] == "higher")
            and delta != 0,
            "Response arrow contradicts evidence",
        )
    for k, obj in enumerate(texts):
        obj[0].set_gid("keyword-" + str(k + 1))
    words = sum(len(s.split()) for t, s in texts)
    ink = sum(np.prod(t.get_window_extent(renderer).size) for t, _ in texts) / np.prod(
        fig.bbox.size
    )
    preview = min(t.get_fontsize() for t, _ in texts) * 25.4 / 72 / width * 360
    need(preview >= 6, "Reflow at thumbnail size")
    need(ink < 0.3, "Excess label footprint. Move narrative text into caption")
    link = dict(
        id=c["id"],
        source=c["locator"],
        direction=c["direction"],
        comparator=c["comparator"],
        evidence=c["evidence"],
        symbol="target",
    )
    obs = dict(
        links=[link],
        structure="matched views" if paired else "single scene",
        editable_text=True,
        words=words,
        label_box_fraction=float(ink),
        preview_em_px=round(preview, 2),
        excluded_from_art=[item["id"] for item in d["claims"] if item["id"] != c["id"]],
    )
    candidates = overview_examples.find(
        obs["structure"], j.get("target_journal", ""), width / height
    )
    return (
        fig,
        height,
        [
            dict(
                study=d["study"],
                claims=d["claims"],
                takeaway=d["takeaway"],
                focus=c["id"],
            )
        ],
        [
            dict(
                goal="paper_overview",
                reference=dict(
                    ref, design_sources=refs, comparison_candidates=candidates
                ),
                engine="Matplotlib",
                box_mm=[0, 0, width, height],
                colors={},
                observed=obs,
            )
        ],
    )
