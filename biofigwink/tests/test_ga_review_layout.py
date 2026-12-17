"""Regressions for reflowed studies, visual safety and source boundaries."""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import ga_review as ga


def record(name):
    return ga.read(ga.ROOT / (name + ".json"))


class Layout(unittest.TestCase):
    def test_all_trace_rows_have_verification_prompts(self):
        hits = ga.discover("", limit=1000)
        self.assertEqual(269, len({h["pmc"] for h in hits}))
        self.assertEqual(263, sum(h["review"] == "screen" for h in hits))
        self.assertEqual(1160, sum(len(h["checks"]) for h in hits))
        for h in hits:
            self.assertTrue(h["checks"])
            self.assertTrue(all(c["verify"] and c["caption"] for c in h["checks"]))
        for name in ga.REFLOW:
            story = record(name)
            source = next(h for h in hits if h["pmc"] == story["pmc"])
            self.assertEqual(source["xml_sha256"], story["source_sha256"])
            self.assertEqual("scene", source["review"])

    def test_reflowed_svg_layouts(self):
        with (
            tempfile.TemporaryDirectory() as d,
            patch.dict(sys.modules, {"resvg_py": None}),
        ):
            for name in ga.REFLOW:
                report = ga.render(record(name), d)
                self.assertEqual(
                    "branches" if name == "sucrose" else "detail", report["layout"]
                )
                self.assertGreater(report["geometry"]["min_type_pt"], 5)
                svg = ET.parse(Path(d) / (name + ".svg"))
                self.assertIn("record", svg.find(".//*[@id='evidence']").text)
                if name == "capillary":
                    self.assertEqual(len(svg.find(".//*[@id='edge-0']")), 2)
                    self.assertEqual(len(svg.find(".//*[@id='edge-1']")), 0)
                else:
                    obj = svg.find(".//*[@id='node-survival']")
                    self.assertTrue(obj.find(ga.NS + "g").get("stroke"))

    def test_composition_routes(self):
        story = record("capillary")
        story["nodes"] = story["nodes"][:2]
        story["links"] = story["links"][:1]
        for kind, layout in (
            ("comparison", "comparison"),
            ("association", "scene"),
            ("sequence", "sequence"),
        ):
            story["links"][0].update(kind=kind, label="Test")
            report = ga.validate(story)
            ga._draft(story, report, 178)
            self.assertEqual(report["layout"], layout)

    def test_render_refuses_unreadable_or_overlapping_labels(self):
        with self.assertRaisesRegex(ValueError, "Overlap"):
            ga._reserve(
                {"arrow": (20, 10, 30, 40)}, "caption", (5, 5, 21, 12), (50, 50)
            )
        with tempfile.TemporaryDirectory() as d:
            story = record("capillary")
            with self.assertRaisesRegex(ValueError, "5 pt"):
                ga.render(story, d, width_mm=50)
            story["links"][0]["label"] = "W" * 30
            with self.assertRaisesRegex(ValueError, "Shorten"):
                ga.render(story, d)
            self.assertFalse(list(Path(d).iterdir()))

    def test_standard_library_only(self):
        with (
            tempfile.TemporaryDirectory() as d,
            patch.dict(sys.modules, {"PIL": None, "resvg_py": None}),
        ):
            for name in ga.REFLOW:
                self.assertEqual(["svg"], ga.render(record(name), d)["exports"])
