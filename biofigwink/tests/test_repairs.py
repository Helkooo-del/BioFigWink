import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import render
from visual_qc import inspect_figure


class RepairTests(unittest.TestCase):
    def test_edge_of_marker(self):
        fig, ax = plt.subplots()
        self.addCleanup(plt.close, fig)
        ax.scatter([0, 1], [1, 2], s=28)
        ax.set_xlim(0, 2)
        self.assertIn(
            "clipped_marker", [f["code"] for f in inspect_figure(fig)["flags"]]
        )
        ax.set_xlim(-0.1, 2)
        self.assertFalse(inspect_figure(fig)["flags"])

    def test_color_collapse(self):
        for b in ["#000000", "lime"]:
            with self.assertRaisesRegex(ValueError, "Channel colors"):
                render.draw_field(
                    [],
                    dict(
                        roi=[0, 0, 1, 1],
                        channels=[
                            dict(label="a", color="lime"),
                            dict(label="b", color=b),
                        ],
                    ),
                    85,
                )

    def test_repair_on_real_export(self):
        with (
            TemporaryDirectory() as tmp,
            patch.object(render, "apply_style"),
            matplotlib.rc_context(
                {
                    "font.family": "DejaVu Sans",
                    "font.size": 7,
                    "axes.titlesize": 7,
                    "legend.fontsize": 6.5,
                    "xtick.labelsize": 6.5,
                    "ytick.labelsize": 6.5,
                }
            ),
        ):
            root = Path(tmp)
            (root / "input.csv").write_text(
                "id,g,value\nP1,a,3\nP2,a,1\nP2,b,1\nP1,b,5\n"
            )
            job = dict(
                version=1,
                kind="paired",
                id="id",
                condition="g",
                conditions=["a", "b"],
                value="value",
                width_mm=85,
                source="fixture",
                file="input.csv",
                caption="After minus before",
                labels=["Untreated control", "Dexamethasone treatment"],
                ylabel="Response (units)",
                change_label="Difference (units)",
            )
            p = root / "job.json"
            p.write_text(json.dumps(job))
            report = render.run(p, root / "result")
            self.assertEqual(len(report["attempts"]), 2)
            self.assertTrue(report["attempts"][0]["issues"])
            self.assertFalse(report["flags"])
            self.assertEqual(report["size_mm"][0], 85)
            self.assertEqual(
                report["metrics"], dict(pairs=2, positive=1, equal=1, negative=0)
            )
