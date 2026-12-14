"""Exercise evidence boundaries and revisions with artificial fault cases."""

import csv
import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import comparisons
import project
import render
import studies


class RealViewTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(plt.close, "all")
        self.root = Path(tmp.name)
        self.data = self.root / "input.csv"

    def write(self, s):
        self.data.write_text(s, encoding="utf8")
        return {"data": self.data}

    def test_ties_at_risk(self):
        x, n, d, c, s = studies.curve([2, 1, 3, 1, 2], [1, 0, 0, 1, 1])
        np.testing.assert_array_equal(n, [5, 3, 1])
        np.testing.assert_array_equal(d, [1, 2, 0])
        np.testing.assert_array_equal(c, [1, 0, 1])
        np.testing.assert_allclose(s, [0.8, 0.8 / 3, 0.8 / 3])
        for t, e in [([1], [2]), ([-1], [0]), ([1, 3], [1])]:
            with self.assertRaises(ValueError):
                studies.curve(t, e)

    def test_risk_table_does_not_change_curves(self):
        files = self.write("id,arm,days,event\n1,A,1,1\n2,A,2,0\n3,A,2,1\n")
        job = {"arms": ["A"], "palette": {"A": "black"}, "time_origin": "entry"}
        plain, counts = studies.survival(files, job, 95)
        full, other = studies.survival(files, dict(job, risk_table="inline"), 95)
        self.assertEqual(counts, other)
        self.assertEqual(len(plain.axes), 1)
        self.assertEqual(len(full.axes), 2)
        self.assertEqual(full.axes[1].get_title(loc="left"), "Number at risk")
        for i in (0, 1):
            np.testing.assert_array_equal(
                plain.axes[0].lines[i].get_xydata(), full.axes[0].lines[i].get_xydata()
            )
        with self.assertRaisesRegex(ValueError, "risk_table"):
            studies.survival(files, dict(job, risk_table="hide"), 95)

    def test_export_risk_counts_outside_canvas(self):
        self.write("id,arm,days,event\n1,A,1,1\n2,A,2,0\n3,A,2,1\n")
        path = self.root / "job.json"
        job = {
            "version": 1,
            "kind": "survival",
            "files": {"data": "input.csv"},
            "arms": ["A"],
            "palette": {"A": "black"},
            "time_origin": "entry",
            "width_mm": 95,
            "source": "Fixture",
            "caption": "Survival since entry.",
        }
        path.write_text(json.dumps(job), encoding="utf8")
        out = self.root / "result"
        with (
            patch.object(render, "apply_style"),
            matplotlib.rc_context({"font.family": "DejaVu Sans", "font.size": 7}),
        ):
            report = render.run(path, out)
        self.assertIn("risk.csv", (out / "caption.txt").read_text(encoding="utf8"))
        review = report["information_review"]["source_label_review"]
        self.assertEqual(review["tables_checked"], 1)
        self.assertFalse(review["findings"])
        self.assertEqual(report["outputs"]["risk_csv"], project.sha(out / "risk.csv"))
        with (out / "risk.csv").open(encoding="utf8") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual([int(r["at_risk"]) for r in rows], [3, 3, 2])
        self.assertEqual([float(r["days"]) for r in rows], [0, 1, 2])

    def test_marker_identity_and_zeros(self):
        job = dict(groups=["B", "A"], genes=["X"], units="Counts")
        files = self.write("barcode,group,X\nb,B,0\nc,B,2\na,A,4\n")
        fig, m = studies.markers(files, job, 95)
        self.assertEqual(m["fraction"], [[0.5], [1]])
        self.assertEqual(m["means"], [[1], [4]])
        for s in ["b,B,1\nb,A,3", "a,A,-2\nb,B,0", "a,B,NaN\nb,A,1"]:
            with self.assertRaises(ValueError):
                studies.markers(self.write("barcode,group,X\n" + s), job, 95)

    def test_coordinate_frame(self):
        im = self.root / "im.png"
        Image.fromarray(np.arange(120, dtype=np.uint8).reshape(10, 12)).save(im)
        files = dict(
            self.write("barcode,x,y,total,A,B\na,10,1,4,1,2\nb,3,7,2,1,0"), image=im
        )
        job = dict(genes=["A", "B"], image_size=[12, 10], stain="Tissue", diameter_px=1)
        fig, m = studies.spatial(files, job, 125)
        self.assertEqual(m["spots"], 2)
        for ax in fig.axes[:3]:
            self.assertTrue(ax.yaxis_inverted())
        np.testing.assert_array_equal(
            fig.axes[1].collections[0].get_offsets(), [[10, 1], [3, 7]]
        )
        for bad in [dict(image_size=[10, 12]), dict(maximum=1)]:
            with self.assertRaises(ValueError):
                studies.spatial(files, dict(job, **bad), 125)
        with self.assertRaises(ValueError):
            studies.spatial(
                dict(files, **self.write("barcode,x,y,total,A,B\na,10,12,4,1,2")),
                job,
                90,
            )

    def test_gate_denominator(self):
        f = self.write("sample,parent,count\nA,4,5")
        path = self.root / "x.npz"
        np.savez(path, xy=np.ones((4, 2)), vertices=np.empty((0, 2)))
        with self.assertRaisesRegex(ValueError, "denominator"):
            studies.flow({"counts": f["data"], "events": path}, {}, 90)

    def test_lanes_and_scale(self):
        im = self.root / "blot.png"
        Image.new("L", (700, 600)).save(im)
        j = dict(
            lanes=[dict(id="B", x=120, label="B"), dict(id="A", x=30, label="A")],
            orientation="as supplied",
            image_size=[700, 600],
        )
        with self.assertRaisesRegex(ValueError, "lane order"):
            comparisons.blot({"image": im}, j, 85)
        with self.assertRaisesRegex(ValueError, "Ladder order"):
            comparisons.blot(
                {"image": im},
                dict(j, lanes=j["lanes"][::-1], kda=[[10, 5], [45, 11]]),
                85,
            )
        roi = [100, 100, 360, 300]
        with self.assertRaisesRegex(ValueError, "calibration"):
            studies.histology(
                {"image": im}, dict(roi=roi, bar_um=20, um_per_pixel=0.25), 85
            )
        fig, m = studies.histology(
            {"image": im},
            dict(roi=roi, bar_um=20, um_per_pixel=0.25, calibration_source="fixture"),
            85,
        )
        self.assertEqual(m["scale_px"], 80)
        np.testing.assert_allclose(np.diff(fig.axes[1].lines[0].get_xdata()), [80])

    def test_sensor_sequence(self):
        f = self.write("x,y\n0,1\n1,3\n9,2")
        cfg = dict(
            readouts=dict(
                data=dict(
                    mode="trace", max_gap=1, color="black", xlabel="x", ylabel="y"
                )
            )
        )
        fig, stats = comparisons.sensor(f, cfg, 90)
        self.assertEqual(stats["readouts"]["data"]["breaks"], 1)
        with self.assertRaisesRegex(ValueError, "time order"):
            comparisons.sensor(self.write("x,y\n1,0\n0,2"), cfg, 90)

    def test_immutable_evidence_and_portable_revisions(self):
        self.write("id,g,v\n2,A,2\n2,B,5\n1,A,3\n1,B,6")
        j = dict(
            version=1,
            kind="paired",
            conditions=["A", "B"],
            labels=["A", "B"],
            change_label="Delta",
            ylabel="V",
            id="id",
            condition="g",
            value="v",
            source="Test",
            caption="Fixture",
            file="input.csv",
            width_mm=91,
        )
        p = self.root / "project.json"
        old = self.root / "old"
        new = self.root / "new"
        spec = dict(
            version=1,
            figures={"F1": j, "F2": dict(j)},
            shared=[dict(figures=["F1", "F2"], attribute="conditions")],
        )

        def save():
            p.write_text(json.dumps(spec), encoding="utf8")

        with (
            patch.object(render, "apply_style"),
            matplotlib.rc_context({"font.family": "DejaVu Sans", "font.size": 7}),
        ):
            save()
            initial = project.build(p, old)
            self.assertNotIn(
                str(self.root), (old / "lock.json").read_text(encoding="utf8")
            )
            j["width_mm"] = 120
            save()
            with self.assertRaisesRegex(ValueError, "Unapproved"):
                project.build(p, new, old)
            second = project.build(p, new, old, ["F1.width_mm"])
            self.assertEqual(initial["figures"]["F2"], second["figures"]["F2"])
            self.assertEqual(second["changes"], {"F1": ["width_mm"]})
            relative = new / "F1" / ".."
            self.assertEqual(project.validate_bundle(relative), second)
            lockfile = new / "lock.json"
            original = lockfile.read_bytes()
            incomplete = json.loads(original)
            del incomplete["figures"]["F2"]["exports"]["figure.png"]
            lockfile.write_text(json.dumps(incomplete), encoding="utf8")
            with self.assertRaisesRegex(ValueError, "Incomplete exports"):
                project.validate_bundle(new)
            lockfile.write_bytes(original)
            self.write("id,g,v\n2,A,2\n2,B,6\n1,A,3\n1,B,6")
            with self.assertRaisesRegex(ValueError, "Input bytes"):
                project.build(p, self.root / "third", new)
            (new / "F2/figure.png").write_bytes(b"broken")
            with self.assertRaisesRegex(ValueError, "Changed output"):
                project.validate_bundle(new)

    def test_shared_rules(self):
        job = dict(
            source="fixture",
            caption="test",
            palette={"A": "red"},
            conditions=["A", "B"],
        )
        for change in (dict(conditions=["B", "A"]), dict(palette={"A": "blue"})):
            with self.assertRaises(ValueError):
                project.validate(
                    dict(
                        version=1,
                        figures={"a": job, "b": dict(job, **change)},
                        shared=[dict(figures=["a", "b"], attribute="conditions")],
                    )
                )
