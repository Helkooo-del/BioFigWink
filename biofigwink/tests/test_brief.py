"""Brief design review. Prompts, identifiers and values here are test fixtures."""

import contextlib
import io
import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import brief


class BriefTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.plan = {
            "question": "Compare overall survival and uncertainty at a specified time.",
            "evidence": "Retain all observations, event times and censoring.",
            "delivery": "Editable SVG and a caption.",
            "checks": ["Compare all counts to audit-only.csv."],
            "ideas": ["Use a two-panel layout."],
            "watch": ["ng/mL", "61.2", "M07"],
        }

    def test_overprescribed(self):
        for text, name in [
            ("双面板组图", "layout"),
            ("Use a two-panel layout.", "layout"),
            ("曲线下方列出所有时点的在险人数。", "numeric_labels"),
            ("每组准确呈现三个百分数", "numeric_labels"),
            ("Print the exact values below each point.", "numeric_labels"),
            ("Label each donor ID.", "sample_labels"),
            ("图中标出样本号", "sample_labels"),
            ("行标必须写浓度", "treatment_labels"),
            ("Use a bar chart.", "plot_choice"),
        ]:
            with self.subTest(text=text):
                self.assertIn(name, [x["rule"] for x in brief.scan(text)])

    def test_data_description(self):
        self.assertFalse(brief.scan("浓度为 5 ng/mL。处理组和对照组各有三个样本。"))
        self.assertFalse(brief.scan("The data include 95% intervals and a risk table."))

    def test_no_private_text(self):
        self.plan["fixed"] = [
            {
                "source": "user",
                "basis": "private reference",
                "text": "Show the risk table.",
            }
        ]
        doc = brief.build(self.plan)
        self.assertIn("Show the risk table.", doc)
        for text in ("private reference", "audit-only", "two-panel", "M07"):
            self.assertNotIn(text, doc)

    def test_invalid_constraint(self):
        for source, basis in [("model", "style"), ("user", " "), ("journal", "")]:
            self.plan["fixed"] = [
                {"source": source, "basis": basis, "text": "Use a bar plot."}
            ]
            with self.assertRaises(ValueError):
                brief.build(self.plan)

    def test_no_output_on_review_or_overwrite(self):
        data = self.root / "plan.json"
        out = self.root / "brief.txt"

        def run():
            data.write_text(json.dumps(self.plan), encoding="utf8")
            with contextlib.redirect_stderr(io.StringIO()):
                return brief.main([str(data), "--build", str(out)])

        self.plan["question"] = "Make a two-panel plot."
        self.assertEqual(run(), 2)
        self.assertFalse(out.exists())
        self.plan["question"] = "Compare conditions."
        self.assertEqual(run(), 0)
        self.plan["question"] = "Another question."
        self.assertEqual(run(), 2)
        self.assertTrue(
            out.read_text(encoding="utf8").startswith("Compare conditions.")
        )

    def test_editable_text(self):
        p = self.root / "figure.svg"
        p.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg"><text>10 ng/<tspan>mL</tspan></text><text>61.2%</text><text>M07</text></svg>',
            encoding="utf8",
        )
        raw = p.read_bytes()
        self.assertEqual(
            [m["term"] for m in brief.review_svg(self.plan, p)], self.plan["watch"]
        )
        self.assertEqual(p.read_bytes(), raw)

    def test_no_substring_or_metadata_hits(self):
        p = self.root / "figure.svg"
        p.write_text(
            "<svg><metadata>M07</metadata><text>161.23%</text><text>5.2</text><text>0.5</text><text>15</text><text>control</text></svg>",
            encoding="utf8",
        )
        self.plan["watch"].append("5")
        self.assertEqual(brief.review_svg(self.plan, p), [])

    def test_unreadable_is_not_pass(self):
        p = self.root / "figure.svg"
        p.write_text("<svg><path/></svg>", encoding="utf8")
        with self.assertRaisesRegex(ValueError, "No editable text"):
            brief.review_svg(self.plan, p)
        with self.assertRaisesRegex(ValueError, "watch"):
            brief.review_svg({}, p)
