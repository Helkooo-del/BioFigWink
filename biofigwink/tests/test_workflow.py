import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from decide import decide, LIBRARY
from brief import build


class MethodTests(unittest.TestCase):
    def test_science_only(self):
        info = dict(structure="每行是一名患者。", experiment="同一人治疗前后两次测量。",
                    question="体重如何变化？", significance="了解变化是否集中在少数患者。")
        self.assertEqual(build(info), "\n\n".join(info.values()) + "\n")

    def test_all_routes(self):
        for d in json.loads(LIBRARY.read_bytes())["routes"]:
            w = decide(d["design"],d["goal"])["workflow"]
            self.assertTrue(w["check"])
            self.assertFalse(w["executed"])
        self.assertEqual(decide("unknown")["workflow"]["mode"],"inspect_literature")

    def test_evidence(self):
        self.assertEqual(decide("flow",files=["run.WSP"])["workflow"]["mode"],"inspect_native")
        self.assertEqual(decide("flow",files=["run.fcs"])["workflow"]["mode"],"need_gate_definition")
        self.assertEqual(decide("markers",files=["counts.csv"],verified=True)["workflow"]["mode"],"matched_render")
        self.assertEqual(decide("blot",export_only=True)["workflow"]["mode"],"layout_only")
