import sys
import unittest
from pathlib import Path

from matplotlib.figure import Figure

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from feature_check import audit_features


class TestFeatureCheck(unittest.TestCase):
    def setUp(self):
        a, b, c = Figure().subplots(1, 3)
        self.main = a.scatter([0, 1], [1, 0])
        self.f = b.scatter([1, 0], [0, 1], c=[7, 0], vmin=0, vmax=5)
        self.g = c.scatter([0, 1], [1, 0], c=[1, 2], vmin=0, vmax=5)
        for ax in (a, b, c):
            ax.set_aspect("equal")

    def check(self, order="ba"):
        return audit_features(
            "ab",
            [[0, 1], [1, 0]],
            (self.main, "ab"),
            {"X": (self.f, order, [0, 7]), "Y": (self.g, "ab", [1, 2])},
            unit="log1p",
            limits=(0, 5),
        )

    def test_reordered(self):
        self.assertEqual(self.check()["outside_scale"], {"X": 1, "Y": 0})

    def test_id_drift(self):
        for ids in ("aa", "ab", "b"):
            with self.assertRaises(ValueError):
                self.check(ids)

    def test_scale(self):
        self.f.set_clim(0, 8)
        with self.assertRaises(ValueError):
            self.check()

    def test_palette(self):
        self.g.set_cmap("Reds")
        with self.assertRaises(ValueError):
            self.check()

    def test_crop(self):
        self.g.axes.set_xlim(-2, 2)
        with self.assertRaises(ValueError):
            self.check()

    def test_shift(self):
        self.f.set_array([0, 7])
        with self.assertRaises(ValueError):
            self.check()
