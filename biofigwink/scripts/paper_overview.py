"""A paper-level visual synopsis from traceable, independently scoped claims."""

import json

import numpy as np
from matplotlib import pyplot as plt
from matplotlib.patches import Circle, Ellipse, FancyArrowPatch, Polygon

if __package__:
    from . import illustrations as art
    from . import panels
    from .intent import need
else:
    import illustrations as art
    import panels
    from intent import need


def cell(box):
    a = art.canvas(box, "cell")
    for r, fc in [(41, "#49929A"), (39, "#D1EFF0")]:
        a.add_patch(Ellipse((50, 50), r * 2, r * 1.7, fc=fc))
    a.add_patch(Ellipse((40, 48), 32, 29, fc="#A7AFE6", ec="#554E99", lw=1.2))
    a.add_patch(Circle((39, 45), 6, fc="#6662A1"))
    for x, y in ((62, 31), (67, 64), (32, 71)):
        a.add_patch(
            Ellipse((x, y), 17, 7, angle=-14, fc="#ED956D", ec="#B86344", lw=0.7)
        )
        art.curve(
            a,
            [(x - 6, y + 1), (x - 3, y - 3), (x + 1, y + 3), (x + 6, y - 2)],
            ec="#FFEFCA",
            lw=0.75,
        )
    return a


def transcript(a, y, col):
    x = np.linspace(10, 87, 100)
    wave = lambda x: y + 6 * np.sin((x - 10) * np.pi / 24)
    a.add_patch(
        Polygon(
            np.c_[x, wave(x)],
            closed=False,
            fill=False,
            ec=col,
            lw=1.8,
            capstyle="round",
        )
    )
    for k, v in enumerate(np.arange(15, 84, 4.2)):
        a.add_patch(
            Polygon(
                [(v, wave(v)), (v + 1.5, wave(v) - 5.5)],
                closed=False,
                ec=col if k % 4 else "#DC8C56",
                lw=0.9,
            )
        )
    a.add_patch(Circle((9, y), 3.9, fc=col))


def protein(a, y):
    pts = [
        (14, y + 8),
        (42, y - 21),
        (48, y + 27),
        (61, y + 4),
        (77, y - 27),
        (34, y - 15),
        (31, y + 1),
        (28, y + 21),
        (66, y + 14),
        (84, y - 6),
    ]
    for c, w in [("#59419C", 3.8), ("#A38FD9", 1.5)]:
        art.curve(a, pts, ec=c, lw=w)
    for x, v in [(14, 8), (84, -6)]:
        a.add_patch(Circle((x, y + v), 4, fc="#60469E"))


def molecule(box, what, key):
    a = art.canvas(box, key)
    if what == "rna_protein":
        transcript(a, 26, "#166C87")
        protein(a, 69)
    elif what == "rna":
        transcript(a, 38, "#166C87")
        transcript(a, 65, "#2D8A91")
    elif what == "protein":
        protein(a, 50)
    else:
        raise ValueError("Unsupported molecular symbol")
    return a


def custom(box, name, paths):
    """Declarative cubic paths only. No script, URL or external resource loading."""
    a = art.canvas(box, name)
    need(
        isinstance(paths, list) and 1 <= len(paths) <= 300,
        "Supply a bounded original vector drawing",
    )
    for record in paths:
        points = np.asarray(record["points"], float)
        need(
            points.ndim == 2
            and points.shape[1] == 2
            and 4 <= len(points) <= 301
            and len(points) % 3 == 1
            and np.all((points >= 0) & (points <= 100)),
            "Use cubic Beziers in a 100-unit local frame",
        )
        art.curve(
            a, points, record.get("fill", "none"), record.get("stroke", "none"), 0.8
        )
    return a


ICONS = {
    "airway": art.airway,
    "smooth_muscle": art.muscle,
    "kidney": art.kidney,
    "nuclei": art.nuclei,
    "cell": cell,
}


def plan(j, root):
    need(
        j.get("question") == "paper_overview",
        "Use paper_overview for an opening graphical abstract",
    )
    need(
        j.get("source", "").strip() and j.get("caption", "").strip(),
        "Cite the paper and define the scene",
    )
    need(
        set(j["files"]) == {"evidence"} and j.get("context_confirmed") is True,
        "Check the manuscript and biological context",
    )
    data = json.loads((root / j["files"]["evidence"]).read_text("utf-8-sig"))
    claims = data["claims"]
    need(
        1 <= len(claims) <= 3 and len({c["id"] for c in claims}) == len(claims),
        "Use one to three distinct comparisons",
    )
    need(data["study"] in j["source"] and data["study"].strip(), "Study mismatch")
    need(
        data.get("takeaway")
        and data.get("context")
        and data.get("support") == [c["id"] for c in claims],
        "Map the paper message to its supporting observations",
    )
    need(len(data["illustrations"]) == 2, "Select the context and its detail")
    for key in data["illustrations"]:
        need(key in ICONS or key in data.get("vectors", {}), "Missing source drawing")
    for c in claims:
        need(
            all(
                c.get(k, "").strip()
                for k in (
                    "id",
                    "condition",
                    "comparator",
                    "outcome",
                    "readout",
                    "locator",
                    "observation",
                )
            ),
            "An observation requires a comparator, measurement and source locator",
        )
        need(
            c["evidence"] in ("measured", "proposed")
            and c["direction"] in ("higher", "lower", "unchanged"),
            "Unknown evidence type or direction",
        )
        need(
            c["symbol"] in ("rna", "protein", "rna_protein")
            or c["symbol"] in data.get("vectors", {}),
            "Need a confirmed visual symbol",
        )
        need(c["condition"] != c["comparator"], "Ambiguous contrast")
    need(any(c["evidence"] == "measured" for c in claims), "Supply measured evidence")
    need(j.get("format", "square") in ("square", "wide"), "Check journal shape")
    width = float(
        j.get("width_mm", 139.7 if j.get("format", "square") == "square" else 178)
    )
    need(130 <= width <= 202, "Reflow the artwork at the target width")
    ref = {
        "task": "paper_overview",
        "study": data["study"],
        "support": {c["id"]: c["locator"] for c in claims},
    }
    return width, [(dict(j, goal="paper_overview"), data, [], ref)]


def render(root, spec, width, items, space):
    if __package__:
        from . import overview_scene as scene
    else:
        import overview_scene as scene
    j, d, order, ref = items[0]
    if not j.get("legacy_parallel", False):
        return scene.render(width, j, d, ref)
    # Retain legacy manifests for reproducibility. New studies select one finding.
    return parallel(root, spec, width, items, space)


def parallel(root, spec, width, items, space):
    j, d, _, ref = items[0]
    square = j.get("format", "square") == "square"
    height = width if square else width * 0.50
    fig = plt.figure(figsize=(width / 25.4, height / 25.4), dpi=144)
    p = panels.Box(fig, 0, 0, width, height)
    scale = width / (139.7 if square else 178)
    texts = []

    def box(x, y, w, h):
        return p.child(x * width, y * height, w * width, h * height)

    def text(x, y, t, bold=False, pt=12, **kw):
        label = p.text(
            x * width,
            y * height,
            t,
            fontsize=pt * scale,
            weight="bold" if bold else "normal",
            linespacing=1.18,
            **kw,
        )
        texts.append((label, t))
        return label

    def arrow(x, y, r, b, style="-|>", color="#354356", lw=1.28, dash=False):
        mark = FancyArrowPatch(
            (x, 1 - y),
            (r, 1 - b),
            transform=fig.transFigure,
            arrowstyle=style,
            mutation_scale=12 * scale,
            color=color,
            lw=lw * scale,
            linestyle=(0, (3, 3)) if dash else "-",
            shrinkA=0,
            shrinkB=0,
        )
        fig.add_artist(mark)
        return mark

    if square:
        source, detail = box(0.115, 0.013, 0.31, 0.31), box(0.56, 0.022, 0.30, 0.30)
        text(0.50, 0.359, d["context"], True, 13.4)
    else:
        source, detail = box(0.050, 0.014, 0.227, 0.454), box(0.059, 0.508, 0.215, 0.43)
        text(0.165, 0.469, d["context"], True, 10.5)
    for i, (key, target) in enumerate(zip(d["illustrations"], (source, detail))):
        a = (
            ICONS[key](target)
            if key in ICONS
            else custom(target, key, d["vectors"][key])
        )
        a.set_gid("context-" + str(i + 1) + "-" + key)
    if square and d["illustrations"] == ["airway", "smooth_muscle"]:
        for side in (-1, 1):
            arrow(
                0.395,
                0.168 + side * 0.016,
                0.597,
                0.172 + side * 0.094,
                "-",
                lw=0.85,
                dash=True,
            )
    elif square:
        arrow(0.444, 0.168, 0.544, 0.168)
    n = len(d["claims"])
    linked = []
    for i, c in enumerate(d["claims"]):
        prop = c["evidence"] == "proposed"
        y = (0.422 + 0.43 * (i + 0.5) / n) if square else (0.015 + 0.82 * (i + 0.5) / n)
        trigger, left, right, symbol, dest, mark = (
            (0.225, 0.426, 0.512, 0.61, 0.814, 0.955)
            if square
            else (0.435, 0.55, 0.605, 0.677, 0.849, 0.963)
        )
        font = 12 if square else 10.7
        text(trigger, y, c["condition"], True, font)
        arrow(left, y, right, y, dash=prop)
        if prop:
            text((left + right) / 2, y - 0.038, "Model", pt=9)
        size = min(0.142, 0.415 / n) if square else 0.113
        target = box(
            symbol - size / 2,
            y - size * width / height / 2,
            size,
            size * width / height,
        )
        key = c["symbol"]
        art_id = f"observation-{i + 1}"
        icon = (
            custom(target, art_id, d["vectors"][key])
            if key in d.get("vectors", {})
            else molecule(target, key, art_id)
        )
        text(
            dest,
            y - (0.027 if square else 0.044),
            c["outcome"],
            True,
            font,
            style="italic" if c["symbol"] == "rna" else "normal",
        )
        text(dest, y + (0.026 if square else 0.040), c["readout"], pt=font * 0.94)
        sign = {"higher": 1, "lower": -1, "unchanged": 0}[c["direction"]]
        if sign:
            delta = sign * (0.027 if square else 0.045)
            arrow(
                mark,
                y + delta,
                mark,
                y - delta,
                "-|>",
                "#BC3653" if sign > 0 else "#276BA3",
                2.1,
            )
        else:
            text(mark, y, "=", True, 15)
        linked.append(
            {
                "id": c["id"],
                "evidence": c["evidence"],
                "symbol": icon.get_gid(),
                "direction": c["direction"],
                "source": c["locator"],
                "comparator": c["comparator"],
            }
        )
    text(0.50, 0.921 if square else 0.925, d["takeaway"], True, 13 if square else 12.5)
    fig.canvas.draw()
    for label, t in texts:
        need(label.get_text() == t, "Abstract text drift")
        for a in fig.axes:
            if a.get_gid().startswith("observation"):
                need(
                    not a.bbox.overlaps(label.get_window_extent()),
                    "Shorten readout to clear illustration",
                )
    return (
        fig,
        height,
        [{"study": d["study"], "claims": d["claims"], "takeaway": d["takeaway"]}],
        [
            {
                "goal": "paper_overview",
                "reference": ref,
                "engine": "Matplotlib",
                "box_mm": [0, 0, width, height],
                "colors": {},
                "observed": {
                    "links": linked,
                    "structure": "parallel comparisons",
                    "editable_text": True,
                },
            }
        ],
    )
