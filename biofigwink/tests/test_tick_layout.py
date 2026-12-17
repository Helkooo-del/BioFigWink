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
        self.fig, self.ax = plt.subplots(figsize=(5, 4), dpi=100)
        self.addCleanup(plt.close, self.fig)
        self.fig.subplots_adjust(bottom=0.42)
        self.names = ["CD4 T cells", "CD14+ Monocytes", "FCGR3A+ Monocytes"]
        self.ax.set_xticks(range(3), self.names)
        self.ax.set_xlim(-1, 3)
        self.ax.set_yticks([])
        tick_layout.set_count_ticks(self.ax)
        self.metrics = dict(
            family="composition", view="counts", counts=dict.fromkeys(self.names, 1)
        )

    def test_plan_and_anchor(self):
        self.assertEqual(
            paper_rules.select("composition", "counts")["style"]["tick_angle"], 45
        )
        for t in self.ax.get_xticklabels():
            self.assertEqual(
                (
                    t.get_rotation(),
                    t.get_rotation_mode(),
                    t.get_ha(),
                    t.get_fontstyle(),
                ),
                (45, "anchor", "right", "normal"),
            )

    def test_parallel_clearance(self):
        self.ax.set_xlim(-3, 5)
        self.fig.canvas.draw()
        a, b = self.ax.get_xticklabels()[1:]
        self.assertTrue(a.get_window_extent().overlaps(b.get_window_extent()))
        self.assertFalse(printproof.measure(self.fig)["collision_candidates"])
        self.assertFalse(visual_qc.inspect_figure(self.fig)["flags"])

    def test_real_overlap_still_detected(self):
        self.ax.set_xlim(-30, 30)
        self.assertTrue(printproof.measure(self.fig)["collision_candidates"])
        self.assertIn(
            "text_collision",
            [f["code"] for f in visual_qc.inspect_figure(self.fig)["flags"]],
        )

    def svg(self):
        f = io.BytesIO()
        with matplotlib.rc_context({"svg.fonttype": "none"}):
            self.fig.savefig(f, format="svg")
        return ET.fromstring(f.getvalue())

    def test_reject_vertical_export(self):
        svg = self.svg()
        tick_layout.check_count_ticks(svg, self.metrics)
        t = svg.find(".//*[@id='bfw-count-tick-2']/{*}text")
        t.set("transform", "rotate(-90)")
        with self.assertRaisesRegex(ValueError, "45 degree"):
            printproof.crosscheck(svg, None, self.metrics)

    def test_reject_wrong_label(self):
        svg = self.svg()
        svg.find(".//*[@id='bfw-count-tick-0']/{*}text").text = "other"
        with self.assertRaisesRegex(ValueError, "tick mismatch"):
            tick_layout.check_count_ticks(svg, self.metrics)
