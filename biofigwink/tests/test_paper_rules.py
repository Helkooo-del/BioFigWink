"""Offline source integrity, admissibility and pre-render style checks."""

import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import library_views
import paper_rules


class PaperRules(unittest.TestCase):
    def test_entire_catalog_has_explicit_basis(self):
        seen = set()
        uses_panels = set()
        for family, task in library_views.catalog().items():
            for view in task["views"]:
                seen.add((family, view))
                for w, d in ((72, "high"), (178, "low")):
                    decision = paper_rules.select(
                        family, view, {"width_mm": w, "density": d, "groups": 4}
                    )
                    self.assertEqual(
                        decision, json.loads(json.dumps(decision, allow_nan=False))
                    )
                    self.assertTrue(decision["reasons"])
                    self.assertFalse(decision["conflicts"])
                    self.assertGreater(decision["style"]["aspect"], 0)
                    if decision["basis"] == "panel":
                        uses_panels.add((family, view))
                        self.assertTrue(decision["changes"])
                        self.assertTrue(decision["references"])
                        for key, delta in decision["changes"].items():
                            self.assertNotEqual(delta["default"], delta["selected"])
                            self.assertEqual(delta["selected"], decision["style"][key])
                    else:
                        self.assertEqual(decision["basis"], "engineering")
                        self.assertFalse(decision["references"])
        self.assertEqual(len(seen), 153)
        self.assertEqual(uses_panels, set(paper_rules._rules()))

    def test_panel_provenance(self):
        def read(name):
            return json.loads((ROOT / "references" / name).read_bytes())

        readings = {r["id"]: r for r in read("readings.json")}
        regions = {r["id"]: r for r in read("regions.json")["records"]}
        self.assertEqual(len(readings), 1100)
        self.assertEqual(len({r["doi"] for r in readings.values()}), 1000)
        for rule in read("paper-rules.json"):
            self.assertTrue(rule["avoid"])
            ids = set()
            for item in rule["sources"]:
                link = regions[item["id"]]
                source = readings[item["id"]]
                self.assertFalse(source["review_flags"])
                self.assertEqual(item["doi"], source["doi"])
                self.assertEqual(item["figure"], source["fig"])
                self.assertTrue(
                    item["url"].endswith(link["accession"] + "/#" + link["anchor"])
                )
                self.assertTrue(item["panel"])
                self.assertNotIn(item["doi"], ids)
                ids.add(item["doi"])

    def test_exclusion_precedes_text_similarity(self):
        cases = [
            ("column", "mean_sd", {"paired": True}),
            ("paired", "slope", {"matched": False}),
            ("survival", "km", {"competing_events": True}),
            ("parent", "fraction", {"pooled": True}),
            ("identity", "focus", {"shared_coordinates": False}),
            ("markers", "dots", {"measured_zeros": False}),
            ("cytometry", "contours", {"transformed": False}),
            ("cluster", "rows", {"standardized": False}),
            ("roc", "curve", {"held_out": False}),
            ("blot", "framed", {"contiguous": False}),
            ("similarity", "correlation", {"symmetric": False}),
        ]
        for family, view, facts in cases:
            facts.update(terms=["UMAP", "ROC", "expression", "Seurat"], groups=4)
            d = paper_rules.select(family, view, facts)
            self.assertEqual(d["basis"], "blocked")
            self.assertTrue(d["conflicts"])
            self.assertFalse(d["references"] or d["palette"])
        for family, view in (
            ("volcano", "density"),
            ("feature", "coincident"),
            ("cluster", "raw"),
        ):
            d = paper_rules.select(family, view, {"terms": ["UMAP", "expression"]})
            self.assertEqual(d["basis"], "engineering")
            self.assertFalse(d["references"])

        for family, view, facts in (
            ("cluster", "raw", {"standardized": False}),
            ("field", "full", {"roi": False}),
        ):
            self.assertEqual(
                paper_rules.select(family, view, facts)["basis"], "engineering"
            )

    def test_appearance_is_contextual(self):
        dense = paper_rules.select(
            "column", "mean_sd", {"groups": 5, "width_mm": 76, "density": "high"}
        )
        sparse = paper_rules.select(
            "column", "mean_sd", {"groups": 5, "width_mm": 178, "density": "low"}
        )
        for field in ("point_area_pt2", "line_width_pt", "legend_columns"):
            self.assertLess(dense["style"][field], sparse["style"][field])
        long = paper_rules.select(
            "grouped",
            "bars",
            {
                "groups": [
                    "A very long label",
                    "Untreated controls",
                    "Another long label",
                ]
            },
        )
        self.assertGreater(long["style"]["tick_angle"], 0)
        self.assertEqual(
            paper_rules.select("markers", "dots")["references"][0]["panel"], "b"
        )
        self.assertGreater(
            paper_rules.select("trajectory", "mean")["style"]["line_width_pt"],
            paper_rules.select("trajectory", "individual")["style"]["line_width_pt"],
        )
        self.assertNotEqual(
            paper_rules.select("similarity", "correlation")["style"]["cmap"],
            paper_rules.select("feature", "signal")["style"]["cmap"],
        )

    def test_identity_consistency_and_no_forced_palette(self):
        for n in (2, 5, 10, 16):
            p = paper_rules.select("identity", "classes", {"groups": n})["palette"]
            self.assertEqual(
                p, paper_rules.select("composition", "share", {"groups": n})["palette"]
            )
            self.assertEqual(len(set(p)), n)
            self.assertTrue(all(re.fullmatch("#[0-9A-F]{6}", c) for c in p))
        for family, view in (
            ("markers", "dots"),
            ("field", "context"),
            ("registration", "merge"),
            ("cluster", "rows"),
            ("feature", "paired_maps"),
            ("ma", "abundance"),
        ):
            self.assertFalse(paper_rules.select(family, view, {"groups": 4})["palette"])
        for options in (
            {"groups": 17},
            {"groups": 4, "palette_locked": True},
            {"groups": 3, "monochrome": True},
        ):
            self.assertFalse(paper_rules.select("grouped", "bars", options)["palette"])

    def test_validated_inputs_and_immutable_output(self):
        for options in (
            {"groups": 0},
            {"width_mm": -3},
            {"density": float("nan")},
            {"groups": True},
        ):
            with self.assertRaises(ValueError):
                paper_rules.select("column", "mean_sd", options)
        first = paper_rules.select("identity", "classes", {"terms": "UMAP"})
        first["references"][0]["panel"] = "changed"
        second = paper_rules.select("identity", "classes", {"terms": "UMAP"})
        self.assertNotEqual(second["references"][0]["panel"], "changed")


if __name__ == "__main__":
    unittest.main()
