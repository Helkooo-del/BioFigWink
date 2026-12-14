"""Condition metadata must stay available without cluttering the canvas."""

import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from conditions import condition_labels
from information import plan
from render import draw_pairs, plt


class ConditionTests(unittest.TestCase):
    groups = ({"name": "Control"}, {"name": "TNF-α", "dose": "100 ng/mL"})

    def test_treatment(self):
        got = condition_labels(self.groups)
        self.assertEqual(got["labels"], ["Control", "TNF-α"])
        self.assertEqual(got["caption_details"], [{}, {"dose": "100 ng/mL"}])

    def test_same_drug_time_course(self):
        groups = [{"name": "Vehicle"}] + [
            {"name": "A", "dose": "2 µM", "time": t} for t in ("1 h", "2 h")
        ]
        got = condition_labels(groups)
        self.assertEqual(got["labels"], ["Vehicle", "A 1 h", "A 2 h"])
        self.assertEqual(
            got["caption_details"], [{}, {"dose": "2 µM"}, {"dose": "2 µM"}]
        )

    def test_dose_is_the_comparison(self):
        groups = [{"name": "Sham", "dose": "0 µM"}, {"name": "A", "dose": "2 µM"}]
        self.assertEqual(
            condition_labels(groups, compare=["dose"])["labels"],
            ["Sham 0 µM", "A 2 µM"],
        )
        groups[0]["name"] = "A"
        self.assertEqual(condition_labels(groups)["labels"], ["A 0 µM", "A 2 µM"])

    def test_ambiguous(self):
        for groups in (
            [{"name": "A"}, {"name": "A"}],
            [{"name": "A"}, {"name": "A", "dose": "1 nM"}],
            [{"name": " "}],
        ):
            with self.assertRaises(ValueError):
                condition_labels(groups)
        with self.assertRaises(ValueError):
            condition_labels(self.groups, compare=["dose"])

    def test_missing_caption(self):
        for caption in ("Control versus TNF-α.", "TNF-α at 1100 ng/mL."):
            with self.assertRaisesRegex(ValueError, "deferred"):
                plan("paired", {"group_details": self.groups, "caption": caption})

    def test_legend(self):
        self.addCleanup(plt.close, "all")
        with TemporaryDirectory() as temp:
            p = Path(temp) / "data.csv"
            p.write_text("id,g,x\n1,a,1\n1,b,3\n", encoding="utf8")
            job = {
                "id": "id",
                "condition": "g",
                "value": "x",
                "conditions": ["a", "b"],
                "group_details": self.groups,
                "caption": "Control or TNF-α (100 ng/mL).",
                "ylabel": "Readout",
                "change_label": "Change",
                "accent": "black",
            }
            fig, stats = draw_pairs([p], job, 85)
            self.assertEqual(
                [t.get_text() for t in fig.axes[0].get_legend().get_texts()],
                ["Control", "TNF-α"],
            )
            self.assertEqual(stats["pairs"], 1)
            self.assertNotIn("ng/mL", fig.axes[1].get_title())
