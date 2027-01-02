"""Language belongs to the assistant. The engine checks tables, layers and bounds."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import studio
import study_contract
import question_contract
from prerequisites import Clarify


class Operation(TestCase):
    def setUp(self):
        box = TemporaryDirectory()
        self.addCleanup(box.cleanup)
        self.base = Path(box.name)
        (self.base / "measurements.csv").write_text(
            "key,cond,z\n01,a,3\n02,b,2\n03,a,4\n04,b,7\n05,a,6\n06,b,9\n",
            encoding="utf8",
        )
        self.job = dict(
            version=5,
            source="validation fixture",
            files={"table": "measurements.csv"},
            prompt="请分别比较各类别的均值和标准差，保留组别。",
            data=dict(group="cond", y="z", id="key", ylabel="Signal (a.u.)"),
            analysis=dict(
                operation="column.mean_sd",
                purpose="Compare independent groups by mean and sample SD.",
            ),
        )

    def plan(self, **changes):
        return studio.plan({**self.job, **changes}, self.base)

    def test_no_language_code(self):
        with patch.object(studio, "intent", side_effect=AssertionError), patch.object(
            studio, "choose", side_effect=AssertionError
        ), patch.object(
            study_contract, "split", side_effect=AssertionError
        ), patch.object(
            question_contract, "question", side_effect=AssertionError
        ):
            for text in (
                self.job["prompt"],
                "按处理标签给出平均值与样本标准差。",
                "Compare means with sample standard deviations.",
                "Comparer les moyennes et les écarts-types.",
            ):
                res = self.plan(prompt=text)
                self.assertEqual(res["prompt"], text)
                self.assertEqual(res["constraints"]["verbatim"], text)
                self.assertEqual(res["view"], "mean_sd")
                self.assertEqual(len(res["groups"]), 2)
                self.assertEqual(res["evidence"]["interpretation"], "assistant")

    def test_changed_estimand(self):
        self.assertEqual(
            self.plan(
                prompt="按组给出中位数和极差",
                analysis=dict(
                    operation="column.median_range", purpose="Median, min and max."
                ),
            )["view"],
            "median_range",
        )
        with self.assertRaisesRegex(ValueError, "exclusion"):
            self.plan(analysis=dict(self.job["analysis"], exclude=["mean"]))
        with self.assertRaisesRegex(ValueError, "uncertainty"):
            self.plan(analysis=dict(self.job["analysis"], constraints=["sem"]))

    def test_no_fallback(self):
        for analysis in (
            None,
            {},
            dict(operation="column.invalid", purpose="X"),
            dict(clarify="Provide the original match key."),
        ):
            with self.assertRaises(Clarify):
                self.plan(analysis=analysis)

    def test_wrong_evidence(self):
        for operation in (
            "registration.merge",
            "paired.slope",
            "parent.fraction",
            "survival.km",
            "spatial.registered",
            "markers.dots",
            "association.scatter",
        ):
            with self.subTest(operation=operation), self.assertRaises(Clarify):
                self.plan(
                    analysis=dict(
                        operation=operation, purpose="Check evidence availability."
                    )
                )

    def test_role_check(self):
        for data in (dict(group="cond", y="absent"), dict(group="cond"), dict(y="z")):
            with self.assertRaises(Clarify):
                self.plan(data=data)
        with self.assertRaises(Clarify):
            self.plan(analysis=dict(self.job["analysis"], requires=["donor"]))
        with self.assertRaises(Clarify):
            self.plan(
                analysis=dict(self.job["analysis"], bounds={"alpha": ["<", 0.01]})
            )

    def test_legacy_negation_does_not_erase_nouns(self):
        text = "分别列出类别、性别与组别，别画中位数"
        pos, neg = study_contract.split(text)
        self.assertTrue(all(w in pos for w in ("分别", "类别", "性别", "组别")))
        self.assertEqual(neg, ["别画中位数"])
