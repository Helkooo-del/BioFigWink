from pathlib import Path
import sys
import unittest
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
import xml.etree.ElementTree as ET
import io

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import bar_edges as be


class Contours(unittest.TestCase):
    def setUp(self):
        rc = matplotlib.rc_context(
            {"patch.force_edgecolor": False, "patch.linewidth": 1}
        )
        rc.__enter__()
        self.addCleanup(rc.__exit__, None, None, None)
        self.fig, self.ax = plt.subplots(figsize=(4, 3), dpi=100)
        self.addCleanup(plt.close, self.fig)

    def run_style(self, *args):
        self.fig.canvas.draw()
        return be.apply(self.fig, *args)

    def test_discrete(self):
        bars = self.ax.bar([0, 1], [2, 3], color=["#27475a", "#bf4740"])
        self.assertEqual(self.run_style()[0]["outlined"], 0)
        bars[0].set_facecolor("#f2f2f2")
        self.assertEqual(self.run_style()[0]["outlined"], 2)
        self.assertEqual(bars[0].get_linewidth(), bars[1].get_linewidth())

    def test_hollow_horizontal(self):
        bars = self.ax.barh([0, 1], [3, 4], color="white", label="Controls")
        leg = self.ax.legend()
        report = self.run_style()[0]
        self.assertEqual(report["orientation"], "horizontal")
        self.assertEqual(report["legend_keys"], 1)
        self.assertEqual(bars[0].get_edgecolor(), leg.get_patches()[0].get_edgecolor())

    def test_summary_data_and_legend(self):
        a = self.ax
        bars = a.bar([0, 1], [2, 4], yerr=[0.5, 1], color="#326981", label="x")
        dots = a.scatter([0, 1], [2, 4], edgecolors="none")
        a.legend()
        before = [b.get_bbox().bounds for b in bars]
        lines = bars.errorbar.lines[-1][0]
        err = lines.get_segments()
        r = self.run_style()[0]
        self.assertEqual(r["outlined"], 2)
        self.assertEqual(before, [b.get_bbox().bounds for b in bars])
        np.testing.assert_equal(err, lines.get_segments())
        self.assertEqual(len(dots.get_edgecolors()), 0)
        self.assertLessEqual(r["stroke_pt"], 0.55)

    def test_axis_lock(self):
        b = self.ax.bar([1], [10], color="white", edgecolor="red", linewidth=0.8)[0]
        other = self.ax.add_patch(Rectangle((0, 0), 1, 1, edgecolor="magenta"))
        original = [be._paint(z) for z in [b, other]]
        self.run_style()
        self.assertEqual(original, [be._paint(z) for z in [b, other]])
        self.run_style("off")
        self.assertEqual(b.get_linewidth(), 0)
        self.assertEqual(original[1], be._paint(other))

    def test_dense(self):
        self.ax.bar(range(200), np.ones(200), color="0.85")
        r = self.run_style()[0]
        self.assertEqual(r["outlined"], 0)
        self.assertTrue(r["review"])

    def test_hist(self):
        self.ax.hist([0.5, 1.5, 2.5], bins=[0, 1, 2, 3], color="0.89")
        self.assertEqual(self.run_style()[0]["outlined"], 0)
        self.assertEqual(self.run_style("on")[0]["outlined"], 3)
        self.assertEqual(self.run_style()[0]["outlined"], 0)

    def test_legend_figure(self):
        for shift, color, label in [(0, "navy", "One"), (0.4, "red", "Two")]:
            self.ax.bar(
                [0 + shift, 1 + shift], [2, 3], width=0.38, label=label, color=color
            )
        self.fig.legend()
        r = self.run_style()[0]
        self.assertEqual(r["outlined"], 4)
        self.assertEqual(r["legend_keys"], 2)

    def test_stacked(self):
        self.ax.bar([1], [0.5], color="navy")
        b = self.ax.bar([1], [0.5], bottom=0.5, color="#e47621")
        self.assertEqual(self.run_style()[0]["outlined"], 0)
        b[0].set_facecolor("#f0f0f0")
        self.assertEqual(self.run_style()[0]["outlined"], 2)

    def test_override(self):
        self.ax.bar([1], [0.5], color="black")
        with self.assertRaises(ValueError):
            self.run_style("sometimes")
        self.assertFalse(self.run_style("preserve"))
        self.assertEqual(self.run_style("on")[0]["outlined"], 1)
        self.assertEqual(self.run_style("off")[0]["outlined"], 0)

    def test_resize(self):
        self.ax.bar(range(12), [1] * 12, color="white")
        self.assertEqual(self.run_style()[0]["outlined"], 12)
        self.fig.set_figwidth(0.65)
        self.assertEqual(self.run_style()[0]["outlined"], 0)

    def test_svg(self):
        bars = self.ax.bar([0, 1], [0, 3], color="white")
        bars[1].set_gid("testbar")
        r = self.run_style()
        self.assertEqual(r[0]["outlined"], 1)
        svg = io.BytesIO()
        self.fig.savefig(svg, format="svg")
        tree = ET.fromstring(svg.getvalue())
        be.verify(tree, r)
        self.assertEqual(r[0]["svg_checked"], 1)
        tree.find(".//{*}g[@id='testbar']/{*}path").set("style", "fill: white")
        with self.assertRaisesRegex(ValueError, "outline"):
            be.verify(tree, r)
