"""Offline checks. Origin API doubles never establish native acceptance."""

import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from tempfile import TemporaryDirectory
from unittest.mock import patch
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import experiments
import origin_bridge as origin
import paper_overview as overview
import panels
import assembly


class AlphaTwo(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(plt.close, "all")
        self.root = Path(tmp.name)
        self.csv = self.root / "input.csv"
        self.csv.write_text("t,m\n0,2\n1,4\n2,8\n")
        self.file = self.root / "spec.json"
        self.job = dict(
            kind="line",
            columns=["t", "m"],
            colors=["#102030"],
            file="input.csv",
            xlabel="Time (h)",
            ylabel="Mass (g)",
            max_gap=1,
            caption="Individual mass",
            source="Fixture",
        )
        self.out = self.root / "out"

    def save(self, j):
        self.file.write_text(json.dumps(j))

    def test_prepare_and_tamper(self):
        self.save(self.job)
        self.assertFalse(origin.prepare(self.file, self.out)["native_tested"])
        job, m = origin.load_job(self.out)
        self.assertEqual(job["rows"], 3)
        np.testing.assert_equal(m[:, 1], [2, 4, 8])
        (self.out / "worksheet.csv").write_text("t,m\n0,9\n")
        with self.assertRaisesRegex(ValueError, "changed"):
            origin.load_job(self.out)

    def test_no_fake_origin(self):
        self.save(self.job)
        origin.prepare(self.file, self.out)
        dest = self.root / "native"
        with (
            patch.object(origin, "probe", return_value={"state": "unavailable"}),
            self.assertRaisesRegex(ValueError, "unavailable"),
        ):
            origin.run(self.out, dest)
        self.assertFalse(dest.exists())

    def test_no_implicit_connections(self):
        for col in ([0, 0, 1], [0, 1, 5], [2, 1, 0], [1, 2, np.nan]):
            with self.assertRaises(ValueError):
                origin.validate(self.job, np.c_[col, [1, 2, 3]])
        origin.validate(dict(self.job, kind="scatter"), np.array([[1, 1], [1, 2]]))

    def test_origin_readback(self):
        w = SimpleNamespace(to_list=lambda i: [[0, 1, 2], [2, 4, 8]][i])
        layer = SimpleNamespace(
            plot_list=lambda: [SimpleNamespace(color=(16, 32, 48))],
            axis=lambda k: SimpleNamespace(title=self.job[k + "label"]),
            xlim=(0, 2),
            ylim=(0, 9),
        )
        m = np.array([[0, 2], [1, 4], [2, 8]])
        origin.check_native(w, layer, self.job, m)
        with self.assertRaisesRegex(ValueError, "axis title"):
            origin.check_native(w, layer, dict(self.job, xlabel="Hours"), m)
        with self.assertRaisesRegex(ValueError, "color"):
            origin.check_native(w, layer, dict(self.job, colors=["#112233"]), m)
        with self.assertRaisesRegex(ValueError, "worksheet"):
            origin.check_native(w, layer, self.job, m + 1)
        layer.ylim = (0, 7)
        with self.assertRaisesRegex(ValueError, "clips"):
            origin.check_native(w, layer, self.job, m)

    def study(self):
        self.csv.write_text(
            "id,time,arm,y\na,0,A,1\na,1,A,2\nb,0,A,2\nb,1,A,3\nc,0,A,5\n"
        )
        return dict(
            version=3,
            design="longitudinal",
            question="trajectory_and_coverage",
            roles=dict(id="id", time="time", group="arm", value="y"),
            table="data",
            files={"data": "input.csv"},
            caption="Available means and day 1 sample SD. Grey for missing.",
            source="Fixture",
            unit="g",
            xlabel="Day",
            ylabel="Mass (g)",
            at=1,
            endpoint_label="Day 1 mass (g)",
            max_gap=1,
        )

    def test_longitudinal_design(self):
        j = self.study()
        w, items = experiments.plan(j, self.root)
        self.assertEqual([a[0]["goal"] for a in items], ["course", "endpoint", "grid"])
        _, _, m, r = assembly.render_once(self.root, j, w, items, 0)
        self.assertEqual(m[1]["A"]["n"], 2)
        self.assertEqual(m[2]["unobserved"], 1)
        self.assertEqual(r[2]["observed"]["missing"], 1)
        self.assertEqual(
            len(experiments.plan(dict(j, question="trend"), self.root)[1]), 1
        )
        with self.assertRaisesRegex(ValueError, "manual layout"):
            experiments.plan(dict(j, panels=[]), self.root)
        with self.assertRaisesRegex(ValueError, "preserve titles"):
            origin.from_series(
                self.root,
                items,
                m,
                r,
                {"ylabel": "Mass (kg)"},
                {"input.csv": "fixture"},
            )

    def test_no_unverified_data(self):
        with self.assertRaises(ValueError):
            experiments.plan(
                dict(self.study(), design="cytometry", question="gate"), self.root
            )
        with self.assertRaises(ValueError):
            experiments.plan(
                dict(self.study(), design="immunoblot", question="densitometry"),
                self.root,
            )
        j = self.study()
        self.csv.write_text(self.csv.read_text() + "a,0,A,3\n")
        with self.assertRaisesRegex(ValueError, "Repeated unit"):
            experiments.plan(j, self.root)

    def test_pair_tie_does_not_move_values(self):
        f, ax = plt.subplots()
        v = np.array([[2.0, 2.0, 2.0], [1.0, 4.0, 6.0]])
        x = panels.paired_positions(ax, v, 4)
        self.assertEqual(len(set(x[0])), 3)
        np.testing.assert_equal(v[0], [2.0, 2.0, 2.0])

    def test_overview_traceability(self):
        c = dict(
            id="C1",
            condition="Stimulus",
            comparator="Control",
            outcome="Gene",
            readout="mRNA",
            locator="Fig 1a",
            observation="Higher with stimulus",
            symbol="rna",
            direction="higher",
            evidence="measured",
        )
        j = dict(
            version=3,
            design="graphical_abstract",
            question="paper_overview",
            context_confirmed=True,
            files=dict(evidence="spec.json"),
            source="Fixture",
            caption="Readout",
        )
        data = dict(
            study="Fixture",
            context="Tissue",
            illustrations=["cell", "nuclei"],
            takeaway="RNA response",
            support=["C1"],
            claims=[c],
        )
        self.save(data)
        w, items = overview.plan(j, self.root)
        f, h, m, report = overview.render(self.root, j, w, items, 0)
        self.assertEqual(w, h)
        self.assertEqual(report[0]["observed"]["links"][0]["source"], "Fig 1a")
        for change in [
            dict(locator=""),
            dict(comparator=""),
            dict(evidence="proposed"),
            dict(direction="ambiguous"),
        ]:
            self.save(dict(data, claims=[dict(c, **change)]))
            with self.assertRaises(ValueError):
                overview.plan(j, self.root)
        self.save(dict(data, study="Different paper"))
        with self.assertRaisesRegex(ValueError, "mismatch"):
            overview.plan(j, self.root)
