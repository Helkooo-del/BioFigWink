import sys
import unittest
from unittest.mock import patch
from pathlib import Path
from xml.etree import ElementTree as ET
from tempfile import TemporaryDirectory
import json
import copy

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import project, prism, render, library_policy as policy, library_views as views


class Release(unittest.TestCase):
    def test_real_decisions(self):
        cat = views.catalog()
        self.assertEqual(len(cat), 50)
        self.assertGreaterEqual(sum(len(r["views"]) for r in cat.values()), 150)
        for k, row in cat.items():
            for v, goal in row["views"].items():
                self.assertEqual(policy.choose(k, goal, {}), v)
                basis = policy.trace(k, v)
                if basis.get("record") is not None:
                    self.assertTrue(basis["panel"] and basis["boundary"])
        self.assertEqual(
            policy.choose("paired", "change", dict(matched=True, units=5)), "slope"
        )
        self.assertEqual(
            policy.choose("paired", "change", dict(matched=True, units=120)),
            "change_cdf",
        )
        with self.assertRaises(ValueError):
            policy.choose("paired", "change", dict(matched=False, units=8))

    def test_prism_silent_template(self):
        g = ET.fromstring(
            "<svg><text>Ctrl</text><text>DEX</text><text>CPM</text><text>0</text><text>400</text></svg>"
        )

        def audit():
            return prism.verify_page(
                g,
                ["Ctrl", "DEX"],
                [[3, 300]],
                dict(value_axis="CPM", ticks=["0", "400"]),
            )

        self.assertEqual(audit(), [])
        g[2].text = "Temperature (F)"
        self.assertTrue(audit())
        g[2].text = "CPM"
        ET.SubElement(g, "text").text = "P=0.003"
        self.assertTrue(audit())

    def test_held_graph(self):
        with self.assertRaises(ValueError):
            project.revisions(
                dict(figures={"S": dict(version=3, width_mm=150)}, frozen=["S"]),
                dict(figures={"S": dict(version=3, width_mm=140)}, frozen=["S"]),
                {("S", "width_mm")},
            )

    def test_contract(self):
        s = dict(
            entities=[
                dict(
                    study="A",
                    role="outcome",
                    id="readout",
                    display="Mean",
                    unit="mm",
                    normalization="raw",
                    denominator="animal",
                    uses=[dict(figure="M", panel="P")],
                )
            ],
            figures=dict(
                M=dict(
                    panels=dict(P=dict(check=["Mean"])),
                    measures=dict(
                        readout=dict(
                            unit="mm", normalization="raw", denominator="animal"
                        )
                    ),
                )
            ),
        )
        project.check_entities(s)
        t = copy.deepcopy(s)
        t["figures"]["M"]["measures"]["readout"]["denominator"] = "cell"
        with self.assertRaises(ValueError):
            project.check_entities(t)
        s["figures"]["M"]["panels"]["P"]["check"] = ["Unknown"]
        with self.assertRaises(ValueError):
            project.check_entities(s)

    def test_pair_conflict(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path / "d.csv").write_text("uid,x,y\n1,1,2\n1,3,4\n")
            job = dict(
                version=3,
                design="library",
                family="paired",
                question="change",
                files={"table": "d.csv"},
                data=dict(id="uid", x="x", y="y"),
                caption="Test",
                source="Test",
                width_mm=85,
            )
            (path / "j.json").write_text(json.dumps(job))
            with (
                patch("plates.publication.apply_style"),
                self.assertRaisesRegex(ValueError, "Pair identity"),
            ):
                render.run(path / "j.json", path / "out")
            self.assertFalse((path / "out").exists())

    def test_local_source_only(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path / "j.json").write_text(
                json.dumps(
                    dict(
                        version=3,
                        design="composite",
                        files=dict(a="../missing.pdf"),
                        caption="x",
                        source="test",
                        width_mm=85,
                    )
                )
            )
            with self.assertRaises((ValueError, OSError)):
                render.run(path / "j.json", path / "out")
