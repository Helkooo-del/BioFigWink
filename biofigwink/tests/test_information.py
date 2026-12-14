"""Check that simplifying labels cannot silently merge different observations."""

import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import comparisons
import information
import render


class PlacementTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(render.plt.close, "all")
        self.base = Path(temp.name)

    def test_coverage(self):
        self.assertEqual(
            set(information.CHECKS), render.VIEWS.keys() | render.DRAW.keys()
        )
        for kind in information.CHECKS:
            review = information.plan(kind, {})
            for field in ("canvas", "caption", "methods", "records"):
                self.assertTrue(review[field].strip())

    def test_explicit_flags(self):
        for kind, job in [
            ("paired", {"show_ids": "false"}),
            ("blot", {"group_runs": 1}),
            ("field", {"group_runs": True}),
        ]:
            with self.assertRaises(ValueError):
                information.plan(kind, job)

    def test_pair_identity(self):
        f = self.base / "pairs.csv"
        f.write_text("id,g,v\nR2,B,7\nR1,A,1\nR2,A,9\nR1,B,3\n", encoding="utf8")
        job = {
            "id": "id",
            "condition": "g",
            "value": "v",
            "conditions": ["A", "B"],
            "labels": ["Before", "After"],
            "ylabel": "X",
            "change_label": "Change",
            "accent": "black",
        }
        for opt, labels in [({}, []), ({"show_ids": True}, ["R1", "R2"])]:
            fig, stats = render.draw_pairs([f], job | opt, 85)
            self.assertEqual(
                [t.get_text() for t in fig.axes[0].get_yticklabels()], labels
            )
            self.assertEqual([p.get_width() for p in fig.axes[1].patches], [2, -2])
            self.assertEqual(stats["pairs"], 2)

    def test_blot_geometry(self):
        f = self.base / "fixture.png"
        pixels = np.arange(400 * 1000, dtype=np.uint8).reshape(400, 1000)
        Image.fromarray(pixels).save(f)
        for sequence, combine, labels, centers in [
            ("AABB", False, "AABB", [200, 400, 600, 800]),
            ("AABB", True, "AB", [300, 700]),
            ("ABAB", True, "ABAB", [200, 400, 600, 800]),
            ("ABBA", True, "ABA", [200, 500, 800]),
        ]:
            lanes = [
                {"id": str(i), "x": 200 * (i + 1), "label": label}
                for i, label in enumerate(sequence)
            ]
            job = {
                "lanes": lanes,
                "orientation": "as supplied",
                "image_size": [1000, 400],
                "group_runs": combine,
            }
            fig, stats = comparisons.blot({"image": f}, job, 85)
            ax = fig.axes[0]
            self.assertEqual(ax.xaxis.get_ticks_position(), "bottom")
            np.testing.assert_allclose(ax.get_xticks(), centers)
            self.assertEqual([t.get_text() for t in ax.get_xticklabels()], list(labels))
            self.assertEqual(stats["lanes"], lanes)
            np.testing.assert_array_equal(ax.images[0].get_array()[:, :, 0], pixels)
