"""Original vector context drawings in a 100 by 100 local coordinate system."""

import numpy as np
from matplotlib.patches import Circle, Ellipse, PathPatch, Polygon
from matplotlib.path import Path
from matplotlib.transforms import Affine2D


def curve(a, points, fc="none", ec="none", lw=0.6, tf=None):
    p = Path(points, [Path.MOVETO] + [Path.CURVE4] * (len(points) - 1))
    art = PathPatch(
        p, facecolor=fc, edgecolor=ec, lw=lw, capstyle="round", joinstyle="round"
    )
    if tf is not None:
        art.set_transform(tf + a.transData)
    a.add_patch(art)
    return art


def canvas(box, name):
    a = box.axis(off=True)
    a.set(xlim=(0, 100), ylim=(100, 0), aspect="equal")
    a.set_gid(name)
    return a


def spindle(a, x, y, angle, size):
    tf = Affine2D().scale(size).rotate_deg(angle).translate(x, y)
    pts = [
        (-44, 0),
        (-19, 1),
        (-15, -9),
        (3, -8),
        (19, -7),
        (21, -1),
        (44, 0),
        (17, 2),
        (13, 9),
        (-3, 8),
        (-22, 7),
        (-22, 1),
        (-44, 0),
    ]
    curve(a, pts, "#F49B86", "#9F3B49", 0.55, tf)
    for sign in (-1, 1):
        for j in (3.9, 5.8):
            curve(
                a,
                [(-29, 0), (-9, j * sign * 1.42), (10, j * sign * 1.42), (29, 0)],
                ec="#FFDFC3",
                lw=0.52,
                tf=tf,
            )
    a.add_patch(Ellipse((0, 0), 20, 6.7, fc="#763C73", transform=tf + a.transData))
    a.add_patch(Ellipse((-3, -0.5), 7, 2.6, fc="#B97D9F", transform=tf + a.transData))


def airway(box):
    a = canvas(box, "airway-section")
    for r, fc in [
        (47, "#F8DCCC"),
        (43, "#BD4357"),
        (41.9, "#E87572"),
        (34, "#FFE2CC"),
        (31, "#FEF2DD"),
    ]:
        a.add_patch(Circle((50, 50), r, fc=fc))
    for i in range(28):
        angle = 2 * np.pi * i / 28
        x, y = 50 + 38 * np.cos(angle), 50 + 38 * np.sin(angle)
        a.add_patch(
            Ellipse((x, y), 7.1, 1.6, angle=np.degrees(angle) + 90, fc="#A03553")
        )
        a.add_patch(
            Ellipse(
                (50 + 41 * np.cos(angle), 50 + 41 * np.sin(angle)),
                6.6,
                0.55,
                angle=np.degrees(angle) + 90,
                fc="#FFA990",
            )
        )

    def polar(t, r):
        r = r + 2.1 * np.cos(t * 7) + 0.65 * np.sin(t * 4)
        return np.stack([50 + r * np.cos(t), 50 + r * np.sin(t)], axis=-1)

    for i in range(58):
        t = i * 2 * np.pi / 58
        pts = [
            polar(t, 20),
            polar(t, 29),
            polar(t + 2 * np.pi / 58, 29),
            polar(t + 2 * np.pi / 58, 20),
        ]
        a.add_patch(
            Polygon(
                pts,
                closed=True,
                fc="#95CCD8" if i % 5 else "#BADFDF",
                ec="#4B89A4",
                lw=0.25,
            )
        )
        a.add_patch(
            Ellipse(polar(t + 0.054, 26), 3.1, 1.45, angle=np.degrees(t), fc="#3D678C")
        )
        for u in (0.02, 0.055, 0.09):
            a.add_patch(
                Polygon(
                    [polar(t + u, 20), polar(t + u, 18.5)],
                    closed=False,
                    ec="#417F9A",
                    lw=0.32,
                )
            )
    a.add_patch(Circle((88, 50), 6.1, fc="none", ec="#633248", lw=0.95))
    return a


def muscle(box):
    a = canvas(box, "smooth-muscle")
    for args in [
        (50, 22, -16, 0.82),
        (51, 42, -18, 1.01),
        (47, 62, -15, 0.94),
        (55, 79, -13, 0.75),
    ]:
        spindle(a, *args)
    return a


def kidney(box):
    a = canvas(box, "renal-section")
    shell = [
        (62, 7),
        (40, -3),
        (13, 12),
        (10, 42),
        (7, 73),
        (24, 96),
        (47, 96),
        (66, 96),
        (80, 79),
        (66, 65),
        (59, 57),
        (57, 47),
        (66, 41),
        (82, 31),
        (82, 14),
        (62, 7),
    ]
    curve(a, shell, "#B44855", "#923145", 0.8)
    tf = Affine2D().translate(-44, -50).scale(0.9, 0.92).translate(44, 50)
    curve(a, shell, "#F19680", "#F8BC93", 0.75, tf)
    for x, y, theta, size in [
        (54, 21, 21, 0.77),
        (38, 22, -21, 0.78),
        (28, 35, -58, 0.78),
        (24, 51, -94, 0.75),
        (30, 66, -127, 0.79),
        (41, 78, -154, 0.77),
        (57, 78, -195, 0.66),
    ]:
        tf = Affine2D().scale(size).rotate_deg(theta).translate(x, y)
        curve(
            a,
            [
                (-9, 0),
                (-9, -6),
                (8, -6),
                (9, 0),
                (9, 5),
                (2, 15),
                (0, 17),
                (-1, 17),
                (-9, 6),
                (-9, 0),
            ],
            "#BF5357",
            "#DB615D",
            0.45,
            tf,
        )
        for i in range(-2, 3):
            curve(
                a,
                [(i * 3, 0), (i * 2, 5), (i * 1.6, 10), (i * 0.45, 16)],
                ec="#F99073",
                lw=0.38,
                tf=tf,
            )
    for x, y in [(49, 34), (41, 36), (39, 44), (36, 50), (40, 58), (47, 66), (59, 67)]:
        curve(
            a,
            [(58, 52), (53, 52), (x + (50 - x) * 0.2, y + (50 - y) * 0.2), (x, y)],
            ec="#FFE7B8",
            lw=3.5,
        )
    curve(
        a,
        [
            (44, 47),
            (55, 41),
            (61, 51),
            (69, 52),
            (82, 53),
            (82, 70),
            (85, 95),
            (78, 95),
            (81, 66),
            (69, 61),
            (55, 56),
            (47, 61),
            (44, 47),
        ],
        "#FFE5B3",
    )
    for delta, col, light in [(0, "#2869A0", "#76B8D8"), (-7, "#BD3643", "#FD7774")]:
        for y in (33, 55):
            curve(
                a,
                [(94, 42 + delta), (68, 46 + delta), (58, 41 + delta), (50, y + delta)],
                ec=col,
                lw=3.3,
            )
        curve(
            a,
            [(94, 42 + delta), (68, 46 + delta), (58, 41 + delta), (50, 48 + delta)],
            ec=light,
            lw=0.9,
        )
    return a


def nuclei(box):
    a = canvas(box, "isolated-nuclei")
    for x, y, r in [
        (27, 32, 12),
        (68, 21, 9),
        (52, 53, 15),
        (23, 71, 10),
        (77, 78, 10),
    ]:
        a.add_patch(Circle((x, y), r, fc="#C6DAFA", ec="#47579E", lw=0.7))
        for k in range(7):
            a.add_patch(
                Circle(
                    (x + np.cos(k * 2.4) * r * 0.6, y + np.sin(k * 2.4) * r * 0.6),
                    r * 0.1,
                    fc="#838ACA",
                )
            )
        a.add_patch(Circle((x + 0.1 * r, y - 0.15 * r), r * 0.27, fc="#435595"))
    return a
