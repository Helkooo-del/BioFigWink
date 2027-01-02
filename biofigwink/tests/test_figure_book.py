"""General checks on measurement identity, editorial choice, and final-page provenance."""

from pathlib import Path
import sys, tempfile, unittest
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import cns_atlas as atlas, figure_book as book, editorial_review as review


class VisualEvidence(unittest.TestCase):
    def test_independent_panel_records(self):
        cards = atlas.entries()
        self.assertEqual(len({r["doi"] for r in cards}), len(cards))
        self.assertEqual(len({r["id"] for r in cards}), len(cards))
        self.assertEqual({r["journal"] for r in cards}, {"Nature", "Science", "Cell"})
        for role in atlas.INTENTS:
            self.assertFalse(atlas.retrieve(role, limit=1)[0]["analogy"])
        for r in cards:
            self.assertTrue(
                all(
                    r[k]
                    for k in (
                        "file",
                        "url",
                        "panel",
                        "apply",
                        "avoid",
                        "observed",
                        "method",
                    )
                )
            )
            for k in ("sha256", "caption_sha256"):
                self.assertRegex(r[k], r"^[0-9a-f]{64}$")
            self.assertTrue(set(r.get("data_inks", ())) <= set(r["region"]["sample"]))

    def test_contrasting_readings(self):
        for intent in atlas.INTENTS:
            same = [r for r in atlas.entries() if r["intent"] == intent]
            choices = atlas.retrieve(intent, structure=same[0]["structure"], limit=2)
            self.assertEqual(choices[0]["structure"], same[0]["structure"])
            if len({r["structure"] for r in same}) > 1:
                self.assertNotEqual(choices[0]["structure"], choices[1]["structure"])
                self.assertFalse(choices[1]["analogy"])

    def test_grayscale_and_colour_locks(self):
        self.assertEqual(
            atlas.palette_report(["#aaaaaa", "#ababab"])["gray_pairs"], [[0, 1]]
        )
        card = next(r for r in atlas.entries() if len(atlas.inks(r, 2)) == 2)
        q = dict(
            intent=card["intent"],
            encoding="categorical",
            references=[card["id"]],
            palette_from=card["id"],
            transfer="Preserve categorical mapping only.",
        )
        for locked, mono in [(True, False), (False, True)]:
            with self.assertRaises(ValueError):
                atlas.bind({}, q, None, None, ["1", "2"], 80, locked, mono, "python")
        self.assertEqual(atlas.inks(dict(card, encoding="diverging"), 2), [])
        self.assertEqual(atlas.inks(dict(card, data_inks=[]), 2), [])
        other = next(i for i in atlas.INTENTS if i != card["intent"])
        self.assertTrue(atlas.plan(dict(q, intent=other))["missing_analogue"])
        with self.assertRaises(ValueError):
            atlas.plan(dict(q, transfer=""))
        with self.assertRaises(ValueError):
            atlas.plan(dict(q, intent="file.csv"))

    def test_hidden_misordered_truncated(self):
        fig, ax = plt.subplots()
        self.addCleanup(plt.close, fig)
        dots = ax.scatter([2, 4, 7], [4, 3, 1])
        fig.canvas.draw()
        evidence = {"set": (dots, "y")}
        ledger = book.Ledger({"set": [4, 3, 1]})
        self.assertIn("set", ledger.compare(fig, evidence))
        with self.assertRaises(ValueError):
            ledger.compare(fig, {})
        with self.assertRaisesRegex(ValueError, "order"):
            book.Ledger({"set": [3, 4, 1]}).compare(fig, evidence)
        ax.set_ylim(2, 6)
        with self.assertRaisesRegex(ValueError, "range"):
            ledger.compare(fig, evidence)
        dots.set_visible(False)
        with self.assertRaisesRegex(ValueError, "visible"):
            ledger.compare(fig, evidence)

    def test_more_than_one_artist_type(self):
        fig, ax = plt.subplots()
        self.addCleanup(plt.close, fig)
        bars = ax.barh([3, 2], [2, 4])
        mat = ax.imshow([[1, 2], [3, 4]])
        lines = ax.vlines([0, 1], 1, [2, 3])
        expected = {
            "width": [2, 4],
            "image": [[1, 2], [3, 4]],
            "segments": [[[0, 1], [0, 2]], [[1, 1], [1, 3]]],
        }
        self.assertEqual(
            len(
                book.Ledger(expected).compare(
                    fig,
                    {
                        "width": (bars, "values"),
                        "image": (mat, "values"),
                        "segments": (lines, "segments"),
                    },
                )
            ),
            3,
        )


class Decisions(unittest.TestCase):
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
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.p = Path(tmp.name)
        (self.p / "raw.csv").write_text("left,right\n2,1\n4,2\n5,7\n", encoding="utf8")
        self.q = dict(
            source="Test fixture",
            prompt="Show the paired coordinates",
            files={"table": "raw.csv"},
            width_mm=89,
            art_direction=dict(
                intent="association",
                unit="item",
                comparison="Coordinates of each item",
                reader="Check the range",
            ),
        )

    def make(self, reverse=False):
        def measure(files):
            return {"items": np.loadtxt(files["table"], delimiter=",", skiprows=1)}

        def draw(fig, files, design):
            ax = fig.subplots()
            data = pd.read_csv(files["table"])
            ax.set(xlabel="Length (mm)", ylabel="Mass (g)")
            return {
                "items": (
                    ax.scatter(
                        data.left, data.right[::-1] if reverse else data.right, s=7
                    ),
                    "xy",
                )
            }

        options = [
            book.Option(k, "Measure the usable space", h, draw)
            for k, h in [("low", 52), ("tall", 80), ("same", 52)]
        ]
        return book.compose(
            self.q,
            self.p,
            self.p / "out",
            measure=measure,
            options=options,
            recipe=__file__,
            legend="Three items.",
            alt="Two increasing measures.",
            validate=lambda f, files: ["one panel"] if len(f.axes) == 1 else None,
        )

    def test_data_cannot_change(self):
        with self.assertRaisesRegex(ValueError, "row order"):
            self.make(True)
        self.assertFalse((self.p / "out").exists())

    def test_locked_plan(self):
        q = dict(
            self.q,
            analysis={"operation": "association.scatter"},
            alternatives=[
                dict(name=k, rationale="Test", layout={field: 1})
                for k, field in [("one", "files"), ("two", "data")]
            ],
        )
        with self.assertRaisesRegex(ValueError, "placement"):
            book.explore(q, self.p, self.p / "out")

    def test_review_selection_and_mutation(self):
        index = self.make()
        self.assertEqual(index["distinct_proofs"], 2)
        self.assertEqual(index["options"]["same"]["state"], "identical")
        root = self.p / "out"
        with self.assertRaises(ValueError):
            review.choose(root, "low", "Not read")
        for name in ("low", "tall"):
            f = root / name
            self.assertFalse(review.status(f)["ready"])
            response = dict(
                reader="test fixture",
                role="assistant",
                readback="three pairs",
                evidence="coordinates",
                ambiguity="units",
                layout="axes",
                colour="single series",
                physical="test",
                tradeoff="height",
                science="accept",
                design="accept" if name == "low" else "revise",
                production="accept",
                png_sha256=review.digest(f / "figure.png"),
                resolution="fixture",
            )
            with self.assertRaises(ValueError):
                review.review(f, dict(response, png_sha256="invalid"))
            review.review(f, response)
        with self.assertRaises(ValueError):
            review.choose(root, "tall", "Unresolved")
        review.choose(root, "low", "Readable with less height")
        self.assertTrue(review.status(root)["ready"])
        (root / "low/source/raw.csv").write_text("changed")
        self.assertEqual(review.status(root)["state"], "changed")
        with self.assertRaises(ValueError):
            review.verify(root / "low")


if __name__ == "__main__":
    unittest.main()
