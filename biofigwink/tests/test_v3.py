"""Regression cases for source-to-artist validation. No external downloads."""

import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import visual_plan as plan, atlas_views as views, encoding_audit as audit, project


class V3(unittest.TestCase):
    def setUp(self):
        d = TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.addCleanup(plt.close, "all")
        self.root = Path(d.name)
        self.file = self.root / "cells.csv"
        self.file.write_text(
            "id,kind,X,Y,M,N\na,A,0,0,1,0\nb,B,2,0,0,4\nc,B,2,1,3,0\nd,B,2,2,0,1\n"
        )
        self.j = dict(
            version=3,
            design="embedding",
            projection="UMAP",
            table="cells",
            source="Fixture",
            caption="Fixture",
            files={"cells": "cells.csv"},
            roles=dict(x="X", y="Y", id="id", group="kind"),
            question="atlas",
            order=["A", "B"],
            genes=["M", "N"],
            unit="UMI",
            markers=["N", "M"],
            detected_above=0,
        )

    def render(self, **kw):
        j = dict(self.j, **kw)
        w, it = plan.plan(j, self.root)
        return views.render(self.root, j, w, it, 0)

    def test_questions_route_to_views(self):
        for q, views_ in dict(
            populations=["identity"],
            rare=["identity", "focus"],
            support=["markers"],
            localization=["identity", "expression"],
        ).items():
            _, it = plan.plan(dict(self.j, question=q, rare_below=0.4), self.root)
            self.assertEqual([i[0]["goal"] for i in it], views_)

    def test_switch_does_not_require_irrelevant_features(self):
        _, _, m, d = self.render(
            question="rare", rare_below=0.4, genes=["absent"], markers=[]
        )
        self.assertEqual(m[1]["highlight"], ["A"])
        self.assertEqual(d[1]["observed"]["kind"], "foreground")

    def test_explicit_threshold(self):
        with self.assertRaisesRegex(ValueError, "threshold"):
            self.render(question="rare")
        with self.assertRaisesRegex(ValueError, "matching"):
            self.render(question="rare", rare_below=0.25)

    def test_identity_not_leaked_into_other_panels(self):
        _, _, m, d = self.render()
        self.assertEqual([len(v["colors"]) for v in d], [2, 0, 0])
        self.assertEqual(d[1]["observed"]["kind"], "continuous")
        self.assertEqual(d[2]["observed"]["area"]["combinations"], 4)
        np.testing.assert_allclose(m[2]["means"], [[0, 1], [5 / 3, 1]])
        np.testing.assert_allclose(m[2]["fraction"], [[0, 1], [2 / 3, 1 / 3]])

    def test_marker_source_is_subpanel(self):
        r = plan.role("markers", 10000, 14, 100)
        self.assertEqual(r["references"][0]["panel"], "b")
        self.assertEqual(r["references"][0]["figure"], 6)

    def test_density_changes_actual_ramp(self):
        self.assertNotEqual(
            plan.role("expression", 20000, 8, 30)["ramp"],
            plan.role("expression", 20000, 8, 90)["ramp"],
        )

    def test_swapped_class_colors(self):
        fn = audit.classes

        def wrong(artist, *args):
            artist.set_facecolors(artist.get_facecolors()[::-1].copy())
            # Rotate to make sure a singleton class actually moves.
            artist.set_facecolors(np.roll(artist.get_facecolors(), 2, axis=0))
            return fn(artist, *args)

        with (
            patch.object(audit, "classes", wrong),
            self.assertRaisesRegex(ValueError, "Identity colors"),
        ):
            self.render(question="populations")

    def test_wrong_colorbar(self):
        fn = audit.gradient

        def wrong(artists, bar, *args):
            bar.ax.set_xlabel("different layer")
            return fn(artists, bar, *args)

        with (
            patch.object(audit, "gradient", wrong),
            self.assertRaisesRegex(ValueError, "Colorbar linked"),
        ):
            self.render(question="localization")

    def test_reversed_scale(self):
        with self.assertRaisesRegex(ValueError, "darken"):
            self.render(scales={"markers": ["black", "white"]})

    def test_wrong_bubble_area(self):
        fn = audit.matrix

        def wrong(im, *args):
            im.set_sizes(im.get_sizes() ** 2)
            return fn(im, *args)

        with (
            patch.object(audit, "matrix", wrong),
            self.assertRaisesRegex(ValueError, "Bubble area"),
        ):
            self.render(question="support")

    def test_wrong_key(self):
        fn = audit.matrix

        def wrong(im, leg, *args):
            leg.axes.texts[1].set_text("60%")
            return fn(im, leg, *args)

        with (
            patch.object(audit, "matrix", wrong),
            self.assertRaisesRegex(ValueError, "Area key labels"),
        ):
            self.render(question="support")

    def test_wrong_legend_area(self):
        fn = audit.matrix

        def wrong(im, leg, *args):
            leg.set_sizes(leg.get_sizes()[::-1])
            return fn(im, leg, *args)

        with (
            patch.object(audit, "matrix", wrong),
            self.assertRaisesRegex(ValueError, "Area key drift"),
        ):
            self.render(question="support")

    def test_no_duplicate_ids(self):
        self.file.write_text(self.file.read_text().replace("b,B", "a,B"))
        with self.assertRaisesRegex(ValueError, "unique"):
            self.render()

    def test_signed_rejected(self):
        self.file.write_text(self.file.read_text().replace("3,0", "-3,0"))
        with self.assertRaisesRegex(ValueError, "Signed"):
            self.render()

    def test_freeze_analysis(self):
        old = dict(version=1, figures={"A": self.j})
        for k, v in [
            ("unit", "log"),
            ("labels", {"A": "B", "B": "A"}),
            ("question", "rare"),
            ("detected_above", 1),
        ]:
            with self.assertRaises(ValueError):
                project.revisions(
                    old,
                    dict(version=1, figures={"A": dict(self.j, **{k: v})}),
                    {("A", k)},
                )

    def test_palette_override_actual(self):
        pal = {"A": "#112233", "B": "#ba4321"}
        _, _, _, d = self.render(question="populations", palette=pal)
        self.assertEqual(d[0]["observed"]["colors"], list(pal.values()))

    def test_dense_class_palette(self):
        groups = [str(i) for i in range(16)]
        data = dict(x=np.arange(16), y=np.arange(16), group=np.array(groups))
        c = plan.categorical(data, groups)
        self.assertEqual(16, len(set(c.values())))
        warnings = plan.visual_qc.palette_check(c)
        self.assertLessEqual(len(warnings), 20)
        self.assertFalse(any(w["mode"] != "original" for w in warnings))

    def test_segments_avoid_label_boxes(self):
        fig, _, _, _ = self.render(question="populations")
        ax = fig.axes[0]
        self.assertTrue(ax.texts)
        for line in ax.patches:
            path = line.get_transform().transform_path(line.get_path())
            for txt in ax.texts:
                self.assertFalse(
                    path.intersects_bbox(txt.get_window_extent(), filled=False)
                )

    def test_projection_axes(self):
        for method in ["UMAP", "t-SNE", "PC"]:
            fig, _, _, design = self.render(
                question="populations", projection=method, width_mm=89
            )
            self.assertEqual(
                design[0]["observed"]["axes"], [method + " 1", method + " 2"]
            )
            key = next(ax for ax in fig.axes if ax.get_gid() == "projection-directions")
            self.assertEqual(key.texts[1].get_rotation(), 90)
            xy = fig.axes[0].transData.transform(
                fig.axes[0].collections[0].get_offsets()
            )
            self.assertFalse(any(key.bbox.contains(*pt) for pt in xy))

    def test_unknown_projection(self):
        with self.assertRaisesRegex(ValueError, "projection"):
            self.render(projection="unknown")
