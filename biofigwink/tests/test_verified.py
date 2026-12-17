import sys
import tempfile
import unittest
from unittest.mock import patch
import matplotlib as mpl
from matplotlib import font_manager
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import studio
import submission
import revision
import prism_native
import question_contract
import printproof
import pandas as pd


class Verified(unittest.TestCase):
    def setUp(self):
        # Exercise geometry and data checks on runners without proprietary fonts.
        try:
            font_manager.findfont("Arial", fallback_to_default=False)
        except ValueError:
            self.enterContext(mpl.rc_context({
                "font.family": "DejaVu Sans", "font.size": 7,
                "xtick.labelsize": 6.5, "ytick.labelsize": 6.5,
            }))
            self.enterContext(patch("plates.publication.apply_style"))
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.p = Path(self.tmp.name)
        self.j = dict(
            files=dict(table="individual.csv"),
            prompt="独立组的数值怎样变化",
            comparison="组别均值和标准差",
            source="internal fixture",
            data=dict(group="group", y="value", ylabel="Weight (g)"),
        )
        (self.p / "individual.csv").write_text(
            "group,value\nA,1\nA,1\nA,2\nB,4\nB,6\nB,7\n"
        )

    def test_interpretation(self):
        r = studio.plan(self.j, self.p)
        self.assertEqual(r["prompt"], self.j["prompt"])
        self.assertEqual(r["evidence"]["measured"]["rows"], 6)
        for text in ["family: test", '{"view":"test"}', "mean_sd"]:
            with self.assertRaises(ValueError):
                question_contract.question(dict(self.j, comparison=text))

    def test_data_to_vector(self):
        p = self.p / "panel"
        result = studio.run_request(self.j, self.p, p)
        self.assertEqual(result["objects"]["numeric"]["coordinates"], 16)
        self.assertFalse(result["objects"]["crosscheck"]["unresolved_groups"])
        d = pd.read_csv(self.p / "individual.csv")
        d.loc[0, "value"] = 5
        with self.assertRaises(ValueError):
            printproof.numeric(
                p / "figure.svg",
                d,
                dict(self.j, family="column", view="mean_sd"),
                result["metrics"]["print"]["axis_y_pt"],
            )

    def test_packet(self):
        p = self.p / "panel"
        studio.run_request(self.j, self.p, p)
        out = self.p / "out"
        submission.packet(p, out, "cell", "production")
        self.assertTrue(submission.validate(out))
        self.assertFalse((out / "review/individual.csv").exists())
        (out / "review/alt.txt").write_text("changed")
        with self.assertRaises(ValueError):
            submission.validate(out)
        (p / "source/individual.csv").write_text("changed")
        with self.assertRaises(ValueError):
            submission.packet(p, self.p / "wrong", "nature", "production")

    def test_external(self):
        for elem in [
            "<script/>",
            '<image href="https://example.org/"/>',
            '<path id="a"/><text id="a"/>',
            '<g onclick="x"/>',
        ]:
            f = self.p / "a.svg"
            f.write_text("<svg>" + elem + "</svg>")
            with self.assertRaises(ValueError):
                revision.scene(f)

    def test_prism(self):
        p = self.p / "measurements.tsv"
        p.write_text("A\tB\n1\t3\n2\t4\n3\t\n")
        cols, _ = prism_native.prepare("columns", p, "Length (mm)")
        self.assertEqual(cols[-1][-1], "")
        for mode in ["pairs", "time"]:
            with self.assertRaises(ValueError):
                prism_native.prepare(mode, p, "Length (mm)")
        p.write_text("A\tB\n1\t3\n2\t4\n")
        data, _ = prism_native.prepare("pairs", p, "Length (mm)")
        self.assertEqual(data[1][9:], ["1", "2"])
        self.assertEqual(data[2][9:], ["3", "4"])
        with self.assertRaises(ValueError):
            prism_native.prepare("pairs", p, 'unsafe"\nClose')

    def test_plane(self):
        from bioformats_plane import check, digest
        import numpy as np
        from PIL import Image

        f = self.p / "raw.png"
        a = np.arange(12, dtype="uint8").reshape(3, 4)
        Image.fromarray(a).save(f)
        meta = dict(sha256=digest(f), height=3, width=4, z=1, c=1, t=1, series=1)
        self.assertTrue(check(f, meta, a))
        with self.assertRaises(ValueError):
            check(f, dict(meta, c=2), a)
        with self.assertRaises(ValueError):
            check(f, meta, a + 1)

    def test_offslide(self):
        from PIL import Image

        Image.new("L", (20, 10)).save(self.p / "tissue.png")
        (self.p / "cells.csv").write_text(
            "barcode,x,y,total,A,B\na,19,2,3,1,2\nb,20,5,3,1,2\n"
        )
        job = dict(
            prompt="实测坐标上基因表达",
            source="test",
            files=dict(image="tissue.png", table="cells.csv"),
            data=dict(x="x", y="y", total="total", features=["A", "B"], shape=[20, 10]),
        )
        with self.assertRaisesRegex(ValueError, "outside tissue"):
            studio.plan(job, self.p)
