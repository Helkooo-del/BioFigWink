"""Check the same evidence against different reader goals."""

import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import matplotlib

matplotlib.use("Agg")
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import brief
import decide
import render


class DecisionTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(render.plt.close, "all")
        self.csv = Path(temp.name) / "input.csv"
        self.csv.write_text(
            "id,c,v\nX,L,2\nZ,R,1\nY,R,8\nZ,L,3\nX,R,2\nY,L,2\n", encoding="utf8"
        )
        self.base = {
            "kind": "auto",
            "id": "id",
            "condition": "c",
            "value": "v",
            "conditions": ["L", "R"],
            "labels": ["Before", "After"],
            "ylabel": "Weight (g)",
            "change_label": "Change (g)",
            "unit_label": "Plants",
        }

    def draw(self, goal):
        job, info = render.adapt(self.base | {"reader_goal": goal})
        self.assertIn("reference", info)
        return render.draw_pairs([self.csv], job, 89)

    def test_public_question_excludes_private_decisions(self):
        fields = {
            "structure": "Two observations per sample.",
            "meaning": "Mass in grams.",
            "question": "How variable was the change?",
        }
        out = brief.build(
            fields | {"checks": ["Audit IDs."], "ideas": ["Use a waterfall."]}
        )
        self.assertEqual(out, "\n\n".join(fields.values()) + "\n")
        for bad in (fields | {"delivery": "Extra"}, {"meaning": "time"}):
            with self.assertRaises(ValueError):
                brief.build(bad)

    def test_same_data_different_questions(self):
        change, stats = self.draw("change")
        levels, second = self.draw("levels")
        linked, third = self.draw("levels_and_change")
        self.assertEqual(stats, second)
        self.assertEqual(stats, third)
        self.assertEqual(stats, {"pairs": 3, "positive": 1, "equal": 1, "negative": 1})
        self.assertEqual([b.get_height() for b in change.axes[0].patches], [6, 0, -2])
        self.assertFalse(change.axes[0].get_xticklabels())
        self.assertEqual(len(levels.axes[0].lines), 2)
        np.testing.assert_allclose(
            levels.axes[0].lines[0].get_ydata(), [0, 2 / 3, 1, 1]
        )
        self.assertEqual(len(linked.axes), 2)
        self.assertEqual([b.get_width() for b in linked.axes[1].patches], [0, 6, -2])

    def test_invalid_or_incompatible_goal(self):
        for goal in ("levels", "change"):
            with self.assertRaises(ValueError):
                render.plan("paired", {"reader_goal": goal, "show_ids": True})
        with self.assertRaises(ValueError):
            self.draw("unknown")
        self.assertEqual(
            decide.decide("unknown", "change")["status"], "search_required"
        )

    def test_incomplete_pairs_and_nonfinite_rejected(self):
        for t in ("X,L,2\n", "X,L,2\nX,R,nan\n"):
            self.csv.write_text("id,c,v\n" + t, encoding="utf8")
            with self.assertRaises(ValueError):
                self.draw("change")

    def test_corrupt_ranked_bar(self):
        original = render.plt.Axes.bar

        def swapped(ax, x, height, **kwargs):
            return original(ax, x, height[::-1], **kwargs)

        with (
            patch.object(render.plt.Axes, "bar", swapped),
            self.assertRaisesRegex(ValueError, "Ranked change"),
        ):
            self.draw("change")

    def test_density_and_ties(self):
        review = decide.paired_review(
            [(str(i), 1, 1) for i in range(200)], 89, "change"
        )
        self.assertEqual(len(review["review"]), 3)
        self.assertEqual(review["visual_review"], "pending")
        self.assertTrue(
            all(
                p["url"].startswith("https://")
                for p in review["candidates"][0]["references"]
            )
        )
        self.csv.write_text("id,c,v\nA,L,1\nA,R,1\n", encoding="utf8")
        fig, stats = self.draw("change")
        self.assertEqual(stats["equal"], 1)
        self.assertLess(fig.axes[0].get_ylim()[0], 0)
        self.assertGreater(fig.axes[0].get_ylim()[1], 0)

    def test_catalog(self):
        import json

        index = json.loads(decide.LIBRARY.read_bytes())
        for item in index["routes"]:
            result = decide.decide(item["design"], item["goal"])["candidates"]
            self.assertEqual(len(result), 1)
            self.assertTrue(result[0]["references"])
            self.assertNotEqual(result[0]["first"], result[0]["alternative"])
