"""Counterexamples to fixed templates, word filters, and unverified page approvals."""

import unittest, tempfile, sys, json
from pathlib import Path
from copy import deepcopy
import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import measurement_profile as mp, proof_review, domain_views, story, studio


class TestAdaptation(unittest.TestCase):
    def setUp(self):
        # Test the same numeric and export contracts without a proprietary CI font.
        import matplotlib as mpl
        from matplotlib import font_manager
        from unittest.mock import patch

        try:
            font_manager.findfont("Arial", fallback_to_default=False)
        except ValueError:
            self.enterContext(mpl.rc_context({
                "font.family": "DejaVu Sans", "font.size": 7,
                "xtick.labelsize": 6.5, "ytick.labelsize": 6.5,
                "svg.fonttype": "none", "pdf.fonttype": 42,
            }))
            self.enterContext(patch("publication.apply_style"))
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.addCleanup(plt.close, "all")
        self.d = pd.DataFrame(
            dict(
                treatment=["A"] * 6 + ["B"] * 6,
                reading=[2, 3, 6, 9, 8, 11, 9, 10, 12, 16, 17, 18],
            )
        )
        self.d.to_csv(self.base / "input.csv", index=False)
        self.req = dict(
            prompt="分别比较类别和组别，保留均值与标准差。",
            version=5,
            source="Unit test",
            files=dict(table="input.csv"),
            data=dict(y="reading", ylabel="Length (mm)", group="treatment"),
            width_mm=85,
            analysis=dict(
                operation="column.mean_sd", purpose="Compare groups using means and SD"
            ),
        )

    def test_variants(self):
        a = studio.plan(self.req, self.base)
        self.d.sample(frac=1, random_state=2).rename(
            columns={"reading": "measure"}
        ).to_csv(self.base / "input.csv", index=False)
        self.req["prompt"] = "Compare the means separately with SD."
        self.req["data"]["y"] = "measure"
        b = studio.plan(self.req, self.base)
        self.assertEqual(a["_v4"]["visual"], b["_v4"]["visual"])
        self.assertGreater(len(a["_v4"]["visual"]["references"]), 0)
        self.assertEqual(a["view"], b["view"])

    def test_density(self):
        def style(rows, w):
            j = {"style": dict(aspect=0.8, point_area_pt2=12)}
            mp.style(j, dict(rows=rows, operations=[]), "association", "scatter", [], w)
            return j["style"]["point_area_pt2"]

        self.assertLess(style(8000, 85), style(60, 85))
        self.assertGreater(style(8000, 160), style(8000, 85))
        self.assertLess(mp.extent([1] * 80 + [1e8])["central_fraction"], 0.001)

    def test_two_domains(self):
        self.assertEqual(mp.probability_window([0], [1]), (0, 1))
        self.assertEqual(mp.probability_window([0.08], [0.12], True), (0, 1))
        a, b = mp.probability_window([0.08], [0.12])
        self.assertTrue(0 <= a < 0.08 < 0.12 < b < 1)
        with self.assertRaises(ValueError):
            mp.probability_window([0], [1.001])

    def test_gap(self):
        fig, ax = plt.subplots()
        domain_views.ordered_trace(ax, [1, 2, 5, 6], [4, 2, 1, 0], "black")
        self.assertEqual(len(ax.collections[0].get_segments()), 2)
        with self.assertRaisesRegex(ValueError, "Unordered"):
            domain_views.ordered_trace(ax, [1, 1], [0, 1], "black")

    def test_pair(self):
        self.req["analysis"]["companion"] = dict(
            operation="ecdf.below", purpose="Compare full distributions"
        )
        self.assertEqual(story.plan_pair(self.req, self.base)["layout"], "stack")
        self.req["width_mm"] = 175
        p = story.plan_pair(self.req, self.base)
        self.assertEqual(p["layout"], "row")
        self.assertEqual(p["requests"][0]["colors"], p["requests"][1]["colors"])
        self.assertAlmostEqual(sum(p["widths_mm"]) + 5, 175)
        self.req["analysis"]["companion"]["operation"] = "column.mean_sd"
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            story.split(self.req)
        self.req["analysis"]["companion"].update(
            operation="feature.signal", features=["fabricated"]
        )
        with self.assertRaisesRegex(ValueError, "Unmapped"):
            story.split(self.req)

    def test_calibration(self):
        src = pd.DataFrame(
            dict(y=[0, 0, 1, 1] * 10, score=[0.2] * 13 + [0.3] * 14 + [0.6] * 13)
        )
        for i, data in enumerate((src, src.sample(frac=1, random_state=0))):
            data.to_csv(self.base / "input.csv", index=False)
            self.req.update(
                prompt="Compare observed frequencies and predictions.",
                data=dict(cutoff=0.5),
                analysis=dict(
                    operation="calibration.reliability",
                    purpose="Identify departures from identity",
                ),
            )
            result = studio.run_request(self.req, self.base, self.base / f"run{i}")
            self.assertEqual(
                [q["n"] for q in result["metrics"]["risk_bins"]], [13, 14, 13]
            )

    def test_review_is_bound_to_files(self):
        p = self.base / "output"
        self.req["analysis"]["companion"] = dict(
            operation="ecdf.below", purpose="Compare distributions"
        )
        studio.run_request(self.req, self.base, p)
        log = json.loads((p / "visual_review.json").read_bytes())
        self.assertFalse((p / "reading.json").exists())
        self.assertEqual(log["review_state"], "pending")
        review = dict(
            role="assistant",
            reviewer="test fixture",
            png_sha256=log["sha256"]["figure.png"],
            comparison="test",
            decision="reflow",
            evidence="test",
            layout="test",
            color="test",
        )
        proof_review.record(p, review)
        with self.assertRaises(FileExistsError):
            proof_review.record(p, review)
        (p / "caption.txt").write_text("changed")
        with self.assertRaisesRegex(ValueError, "Files changed"):
            proof_review.record(p, review)


if __name__ == "__main__":
    unittest.main()
