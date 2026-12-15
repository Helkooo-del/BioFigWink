"""Reproduce the focused paper overview and reject ambiguous evidence mappings."""

import sys
import unittest
from unittest.mock import patch
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
import assembly
import overview_examples
import paper_overview
import publication


class TestOverview(unittest.TestCase):
    def setUp(self):
        # CI images without Arial still exercise every rendering and geometry check.
        # Keep the production font requirement and use real Arial when available.
        if "Arial" not in matplotlib.font_manager.get_font_names():
            self.enterContext(
                matplotlib.rc_context(
                    {
                        "font.family": "DejaVu Sans",
                        "font.size": 7,
                        "pdf.fonttype": 42,
                        "svg.fonttype": "none",
                    }
                )
            )
            self.enterContext(patch.object(publication, "apply_style"))
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.addCleanup(plt.close, "all")
        self.root = Path(directory.name)
        example = SKILL / "references" / "overview-example"
        self.job = json.loads((example / "job.json").read_bytes())
        self.data = json.loads((example / "evidence.json").read_bytes())
        self.file = self.root / "job.json"
        self.evidence = self.root / "evidence.json"

    def run_job(self, **change):
        self.evidence.write_text(json.dumps(self.data), encoding="utf8")
        j = dict(self.job, **change)
        self.file.write_text(json.dumps(j), encoding="utf8")
        w, it = paper_overview.plan(j, self.root)
        with matplotlib.rc_context():
            publication.apply_style()
            return paper_overview.render(self.root, j, w, it, 0)

    def test_focus_on_one_finding(self):
        for fmt in ["square", "wide"]:
            fig, _, m, r = self.run_job(format=fmt)
            self.assertEqual(m[0]["focus"], "response")
            self.assertEqual(r[0]["observed"]["excluded_from_art"], ["induction"])
            self.assertEqual(r[0]["observed"]["structure"], "matched views")
            self.assertEqual(len(r[0]["reference"]["design_sources"]), 4)
            text = [t.get_text() for t in fig.texts]
            self.assertNotIn("Dexamethasone", text)
            self.assertNotIn(self.data["takeaway"], text)
            self.assertEqual(text.count("IL-1β"), 1)
            self.assertEqual(text.count("IL6 and IL8"), 1)
            self.assertIn("Non-targeting control", text)
            self.assertIn("CRISPLD2 knockdown", text)

    def test_single_response(self):
        self.data["focus"] = "induction"
        f, _, m, r = self.run_job()
        self.assertEqual(r[0]["observed"]["structure"], "single scene")
        self.assertIn("Dexamethasone", [t.get_text() for t in f.texts])
        self.assertNotIn("IL-1β", [t.get_text() for t in f.texts])

    def test_missing_or_invalid_focus(self):
        for val in ["absent", None]:
            self.data["focus"] = val
            with self.assertRaisesRegex(ValueError, "central finding"):
                self.run_job()
        self.data.pop("focus")
        with self.assertRaisesRegex(ValueError, "central finding"):
            self.run_job()

    def test_unverified_and_missing_shared_condition(self):
        c = self.data["claims"][1]
        c["shared"] = ""
        with self.assertRaisesRegex(ValueError, "shared"):
            self.run_job()
        c["evidence"] = "proposed"
        with self.assertRaisesRegex(ValueError, "observed"):
            self.run_job()

    def test_no_overlapping_labels(self):
        self.data["claims"][1]["condition"] = "long " * 14
        with self.assertRaisesRegex(ValueError, "overlap|intersects"):
            self.run_job()

    def test_thumbnail_and_export(self):
        self.run_job()
        report = assembly.build(self.file, self.root / "exports")
        with Image.open(self.root / "exports" / report["thumbnail"]["file"]) as im:
            self.assertAlmostEqual(im.width, 360, delta=1)
        svg = (self.root / "exports" / "figure.svg").read_text(encoding="utf8")
        self.assertIn("IL6 and IL8", svg)
        self.assertNotIn("Dexamethasone", svg)
        self.assertIn('id="target"', svg)
        self.assertNotIn("<image ", svg)

    def test_reference_cards(self):
        for fam in overview_examples.FAMILIES:
            refs = overview_examples.find(fam)
            self.assertTrue(all(row["layout"] == fam for row in refs))
        self.assertEqual(
            overview_examples.find("matched views", "Immunity")[0]["journal"],
            "Immunity",
        )

    def test_parallel_replay(self):
        _, _, _, r = self.run_job(legacy_parallel=True)
        self.assertEqual(len(r[0]["observed"]["links"]), 2)
