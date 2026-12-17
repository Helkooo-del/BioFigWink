"""Graphical-abstract evidence, offline fallback and non-causal rendering."""
import csv
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import ga_review as ga


def case(name):
    return ga.read(ga.ROOT / (name + ".json"))


def independent():
    story = case("exercise")
    story.update(id="exercise_transfer", claim="Runner plasma and memory in aged mice")
    story["nodes"] = story["nodes"][:2]
    story["links"] = story["links"][:1]
    story.pop("source_sha256")
    return story


class GraphicalAbstracts(unittest.TestCase):
    def test_index_one_to_one(self):
        with (ga.ROOT / "index.csv").open(encoding="utf8") as f:
            new = list(csv.DictReader(f))
        with (ga.ROOT.parent / "overview-index.csv").open(encoding="utf-8-sig") as f:
            old = list(csv.DictReader(f))
        self.assertEqual(len(new), 269)
        self.assertEqual({(r["doi"],r["pmc"]) for r in old},
                         {(r["doi"],r["pmc"]) for r in new})
        self.assertEqual(set(ga.PATTERNS), {r["pattern"] for r in new})
        self.assertEqual(4, sum(r["review"] == "case" for r in new))
        for r in new:
            self.assertTrue(all(r.values()))
            self.assertRegex(r["xml_sha256"], "^[a-f0-9]{64}$")

    def test_discover_visual_and_textual(self):
        self.assertTrue(ga.discover("synapse", "comparison"))
        self.assertFalse(ga.discover("no-such-visual-analogue"))
        self.assertIn("Unresolved", ga.discover("", "comparison", 269)[-1]["arrows"])

    def test_offline_and_layers(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(sys.modules, {"resvg_py": None, "pymupdf":None}):
            for name in ga.CASES:
                s = case(name)
                report = ga.render(s, tmp)
                self.assertFalse(report["article_checked"])
                self.assertEqual(["svg"], report["exports"])
                svg = ET.parse(Path(tmp)/(name+".svg")).getroot()
                self.assertEqual(svg.get("data-story"), report["story_sha256"])
                self.assertTrue({"evidence", "objects", "connections", "labels"} <= {e.get("id") for e in svg})
                self.assertGreater(len(list(svg.iter(ga.NS+"text"))), 6)

    def test_article_control_and_anchor(self):
        doc = b"""<article><front><article-meta><article-id pub-id-type="pmcid">PMC7879650</article-id>
        <article-id pub-id-type="doi">10.1126/science.aaw2622</article-id></article-meta></front>
        <body><fig id="F1"><caption>Plasma from sedentary mice</caption></fig></body></article>"""
        s = independent()
        with tempfile.TemporaryDirectory() as tmp:
            xml = Path(tmp)/"fixture.xml"
            xml.write_bytes(doc)
            self.assertEqual(["donors","recipients"],ga.validate(s, xml)["caption_matches"])
            s["source_sha256"] = hashlib.sha256(doc).hexdigest()
            xml.write_bytes(doc+b" ")
            with self.assertRaisesRegex(ValueError,"changed"):
                ga.validate(s, xml)
            xml.write_bytes(doc)
            s["nodes"][1]["figure"] = "F2"
            with self.assertRaisesRegex(ValueError,"anchor"):
                ga.validate(s, xml)
            s["pmc"] = "999"
            with self.assertRaisesRegex(ValueError,"identity"):
                ga.validate(s, xml)

    def test_rescue_guards(self):
        s = case("retina")
        s["nodes"][3]["system"] = "in vivo mouse"
        with self.assertRaisesRegex(ValueError, "prior disruption"):
            ga.validate(s)
        s = case("auxin")
        s["links"][2]["kind"] = "association"
        with self.assertRaisesRegex(ValueError, "prior disruption"):
            ga.validate(s)
        s = case("auxin")
        s["nodes"][4]["control"] = "unknown"
        with self.assertRaisesRegex(ValueError, "controlled"):
            ga.validate(s)

    def test_no_cross_species_or_reverse(self):
        s = independent()
        s["claim"] = "Improved memory in patients"
        with self.assertRaisesRegex(ValueError,"Human"):
            ga.validate(s)
        s = independent()
        s["nodes"].reverse()
        with self.assertRaisesRegex(ValueError,"order"):
            ga.validate(s)
        s = case("sleep")
        s["links"][-1]["kind"] = "causal"
        with self.assertRaisesRegex(ValueError,"mechanism"):
            ga.validate(s)

    def test_artwork_is_bound(self):
        s = case("p62")
        s["nodes"][0]["finding"] = "Altered by the caller"
        with self.assertRaisesRegex(ValueError, "new artwork"):
            with tempfile.TemporaryDirectory() as tmp:
                ga.render(s,tmp)

    def test_scene_association_is_unheaded(self):
        s = independent()
        s["links"][0].update(kind="association", label="Matched")
        s["nodes"][0]["label"] = "A & B"
        with tempfile.TemporaryDirectory() as tmp, patch.dict(sys.modules, {"resvg_py":None}):
            report = ga.render(s,tmp)
            self.assertEqual(report["composition"],"draft")
            svg = ET.parse(Path(tmp)/"exercise_transfer.svg").getroot()
            edge = svg.find(".//*[@id='edge-0']")
            self.assertEqual(len(edge),1)
            self.assertTrue(edge[0].get("stroke-dasharray"))
            self.assertIn("A & B", list(svg.itertext()))

    def test_unknowns_rejected(self):
        for field, value in (("id","../../etc"),("pmc",""),("scope"," ")):
            s = independent()
            s[field] = value
            with self.assertRaises(ValueError):
                ga.validate(s)
        s = independent()
        s["nodes"][1]["mark"] = "invented-molecule"
        with self.assertRaisesRegex(ValueError, "Unknown mark"):
            ga.validate(s)
