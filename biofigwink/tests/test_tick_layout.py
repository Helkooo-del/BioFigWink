import io
from pathlib import Path
import sys
import unittest
from xml.etree import ElementTree as ET

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import tick_layout
import paper_rules
import printproof
import visual_qc


class CategoryTicks(unittest.TestCase):
    def setUp(self):
        ctx = matplotlib.rc_context(
            {"font.family": "DejaVu Sans", "xtick.labelsize": 10}
        )
        ctx.__enter__()
        self.addCleanup(ctx.__exit__, None, None, None)
        self.fig, self.ax = plt.subplots(figsize=(6, 4), dpi=100)
        self.addCleanup(plt.close, self.fig)
        self.fig.subplots_adjust(bottom=0.40, top=0.96)
        self.names = ["CD4 T cells", "CD14+ Monocytes", "FCGR3A+ Monocytes"]
        self.ax.set_yticks([])
        tick_layout.categories(self.ax, self.names)
        self.metrics = dict(
            family="composition", view="counts", counts=dict.fromkeys(self.names, 1)
        )

    def pitch(self, pixels):
        span = self.ax.bbox.width / pixels
        self.ax.set_xlim(1 - span / 2, 1 + span / 2)

    def fit(self):
        records = tick_layout.fit(self.fig)
        self.metrics["print"] = {"category_ticks": records}
        return records[0]["angle"]

    def svg(self):
        f = io.BytesIO()
        with matplotlib.rc_context({"svg.fonttype": "none"}):
            self.fig.savefig(f, format="svg")
        return ET.fromstring(f.getvalue())

    def test_orientation_deferred_until_print_size(self):
        self.assertIsNone(
            paper_rules.select("composition", "counts")["style"]["tick_angle"]
        )
        self.pitch(50)
        self.assertEqual(self.fit(), 30)
        for t in self.ax.get_xticklabels():
            self.assertEqual(
                (t.get_rotation(), t.get_ha(), t.get_fontstyle()),
                (30, "right", "normal"),
            )

    def test_identical_labels_different_pitch(self):
        for pitch, expected in [(50, 30), (31, 45), (24, 60)]:
            with self.subTest(pitch=pitch):
                self.pitch(pitch)
                self.assertEqual(self.fit(), expected)
                tick_layout.check_category_ticks(self.svg(), self.metrics)

    def test_short_labels_fit_horizontally(self):
        self.pitch(50)
        tick_layout.categories(self.ax, ["PT", "TAL", "FIB"])
        self.assertEqual(self.fit(), 0)
        self.assertTrue(all(t.get_ha() == "center" for t in self.ax.get_xticklabels()))
        self.metrics["counts"] = dict.fromkeys(["PT", "TAL", "FIB"], 1)
        tick_layout.check_category_ticks(self.svg(), self.metrics)

    def test_glyph_width_matters_for_equal_character_counts(self):
        self.pitch(54)
        tick_layout.categories(self.ax, ["iiiiii"] * 3)
        self.assertEqual(self.fit(), 0)
        tick_layout.categories(self.ax, ["WWWWWW"] * 3)
        self.assertEqual(self.fit(), 30)

    def test_parallel_clearance(self):
        self.pitch(50)
        self.fit()
        a, b = self.ax.get_xticklabels()[1:]
        self.assertTrue(a.get_window_extent().overlaps(b.get_window_extent()))
        self.assertFalse(printproof.measure(self.fig)["collision_candidates"])
        self.assertFalse(visual_qc.inspect_figure(self.fig)["flags"])

    def test_real_overlap_still_detected(self):
        self.pitch(8)
        with self.assertRaisesRegex(ValueError, "Crowded"):
            self.fit()
        self.assertTrue(printproof.measure(self.fig)["collision_candidates"])
        self.assertIn(
            "text_collision",
            [f["code"] for f in visual_qc.inspect_figure(self.fig)["flags"]],
        )

    def test_cropped_labels_block_output(self):
        self.pitch(50)
        self.fig.subplots_adjust(bottom=0.01)
        with self.assertRaisesRegex(ValueError, "Crowded"):
            self.fit()

    def test_reject_angle_change_even_if_valid_elsewhere(self):
        self.pitch(50)
        self.fit()
        for angle in (45, 90):
            svg = self.svg()
            svg.find(".//*[@id='bfw-category-0-2']/{*}text").set(
                "transform", f"rotate(-{angle})"
            )
            with self.assertRaisesRegex(ValueError, "30 degree"):
                printproof.crosscheck(svg, None, self.metrics)

    def test_reject_wrong_label(self):
        self.pitch(50)
        self.fit()
        svg = self.svg()
        svg.find(".//*[@id='bfw-category-0-0']/{*}text").text = "other"
        with self.assertRaisesRegex(ValueError, "tick mismatch"):
            tick_layout.check_category_ticks(svg, self.metrics)

    def test_no_effect_on_continuous_axis(self):
        fig, ax = plt.subplots()
        self.addCleanup(plt.close, fig)
        ax.plot([1, 2], [3, 4])
        self.assertEqual(tick_layout.fit(fig), [])
        self.assertTrue(all(t.get_rotation() == 0 for t in ax.get_xticklabels()))
