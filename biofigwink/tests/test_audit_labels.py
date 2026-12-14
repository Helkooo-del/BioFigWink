"""Source-aware review must preserve the figure and never disclose labels."""

import contextlib
import io
import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import audit_labels as review

GROUPED = "sample_id,treatment\nP01,A\nP02,A\nP03,B\n"
INTERVALS = "estimate,lower,upper\n0.412,0.322,0.532\n0.61,0.511,0.837\n"


class AuditTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.svg = Path(temp.name) / "plot.svg"
        self.csv = self.svg.with_suffix(".csv")

    def run_audit(self, data, *labels, extra=""):
        svg = "<svg>" + "".join(f"<text>{s}</text>" for s in labels) + extra + "</svg>"
        self.svg.write_text(svg, encoding="utf8")
        self.csv.write_text(data, encoding="utf8")
        result = review.audit(self.svg, [self.csv])
        self.assertEqual(self.svg.read_text(encoding="utf8"), svg)
        self.assertEqual(self.csv.read_text(encoding="utf8"), data)
        return result

    def test_review_grouped_ids_privately(self):
        result = self.run_audit(GROUPED, "P01", "P02", "P03")
        self.assertEqual(
            result["findings"],
            [{"rule": "source_ids", "table": 1, "column": 1, "distinct": 3}],
        )
        self.assertNotIn("p01", json.dumps(result).lower())
        self.assertNotIn(self.csv.name, json.dumps(result))

    def test_protect_unique_or_repeated_subjects(self):
        for data in (
            GROUPED.replace("P02,A", "P02,C"),
            GROUPED + "P02,B\n",
            "sample_id\nP01\nP02\nP03\n",
            GROUPED.replace("P01,A", "P01,"),
        ):
            with self.subTest(data=data):
                result = self.run_audit(data, "P01", "P02", "P03")
                self.assertEqual(result["state"], "check_identity")
                self.assertFalse(result["findings"])
                self.assertEqual(result["identity_links"][0]["distinct"], 3)

    def test_numeric_ids_require_context(self):
        data = "mouse,group\n1,A\n2,B\n3,B\n"
        self.assertEqual(self.run_audit(data, "1", "2", "3")["state"], "no_matches")
        self.assertEqual(
            self.run_audit(data, "Mouse ID", "1", "2", "3")["state"], "review"
        )

    def test_concentration(self):
        data = "dose_ug_mL\n0\n6\n".replace("ug", "µg")
        for labels in (["Drug <tspan>6 μg/mL</tspan>"], ["Dose (µg/mL)", "6.0"]):
            result = self.run_audit(data, *labels)
            self.assertEqual(result["findings"][0]["rule"], "single_dose")
        self.assertEqual(self.run_audit(data, "Drug", "Control")["state"], "no_matches")
        self.assertEqual(self.run_audit("dose_nM\n0\n42\n", "42 nM")["state"], "review")

    def test_gradients_and_unrelated_values(self):
        for data, label in (
            ("A_ng_mL\n0\n3\n6\n", "6 ng/mL"),
            ("length_nm\n6\n", "6 nm"),
            ("dose_ng_mL\n6\n", "−6 ng/mL"),
            ("dose_ng_mL\n6\n", "16 ng/mL"),
            ("dose_ng_mL\n6\nNA\n", "6 ng/mL"),
        ):
            with self.subTest(data=data):
                self.assertEqual(self.run_audit(data, label)["state"], "no_matches")

    def test_estimates_with_intervals(self):
        first = "41.2% (32.2–53.2)"
        other = "61.0% (51.1–83.7)"
        result = self.run_audit(INTERVALS, first, other)
        self.assertEqual(
            result["findings"],
            [{"table": 1, "rule": "printed_intervals", "distinct": 2}],
        )
        for label in [
            first,
            other.replace("51.1", "51.0"),
            other.replace("61.0", "−61.0"),
        ]:
            self.assertEqual(
                self.run_audit(INTERVALS, first, label)["state"], "no_matches"
            )

    def test_signed_differences_preserve_pairing(self):
        data = "pair_id,before,after\nX1,1,1.25\nX2,1,0.7\nX3,1.2,2\n"
        for numbers in (["+0.25", "−0.30", "+0.8"], ["+25", "-30", "+80"]):
            result = self.run_audit(data, "X1", "X2", "X3", *numbers)
            self.assertEqual(result["findings"][0]["rule"], "printed_changes")
            self.assertEqual(result["identity_links"][0]["distinct"], 3)
        for labels in (["+25", "-30", "+0.8"], ["+25", "-30", "-80"]):
            self.assertEqual(self.run_audit(data, *labels)["state"], "no_matches")

    def test_ambiguous_followup_is_not_selected(self):
        data = "subject,pre,post,follow_up\nu,1,3,5\nv,1,4,6\nw,1,2,7\n"
        result = self.run_audit(data, "+1", "+2", "+3")
        self.assertEqual(result["state"], "no_matches")

    def test_axes_and_hidden_text(self):
        for wrap in [
            '<g id="xtick_4">{}</g>',
            "<defs>{}</defs>",
            '<g style="display: none">{}</g>',
            '<g id="matplotlib.axis_2">{}</g>',
            '<g visibility="hidden">{}</g>',
        ]:
            result = self.run_audit(
                GROUPED, "P01", "P02", extra=wrap.format("<text>P03</text>")
            )
            self.assertEqual(result["state"], "no_matches")

    def test_failures_and_status_codes(self):
        with (
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            args = [str(self.svg), str(self.csv)]
            self.assertEqual(review.main(args), 2)
            for table, labels, state, status in [
                (GROUPED, [], "no_labels", 2),
                ("x,y\n1,2", ["X"], "no_supported_columns", 2),
                ("id,id\n1,2", ["X"], "incomplete", 2),
                ("id\n1,2", ["X"], "incomplete", 2),
                (GROUPED, ["A", "B"], "no_matches", 0),
                (GROUPED, ["P01", "P02", "P03"], "review", 1),
            ]:
                self.assertEqual(self.run_audit(table, *labels)["state"], state)
                self.assertEqual(review.main(args), status)
            partial = review.audit(
                self.svg, [self.csv.with_suffix(".missing"), self.csv]
            )
            self.assertEqual(partial["unreadable"], [1])
            self.assertEqual(partial["findings"][0]["table"], 2)
            self.assertEqual(partial["state"], "incomplete")


if __name__ == "__main__":
    unittest.main()
