import unittest
from unittest.mock import patch
import matplotlib as mpl
from matplotlib import font_manager
import sys
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import studio, manuscript, source_bridge, matlab_bridge, figure_check


class Studio(unittest.TestCase):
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
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.p = Path(tmp.name)
        self.q = dict(
            prompt="Show the mean with the individual observations in two independent arms",
            data={"unit": "g"},
            source="Unit test",
            files={"table": "x.csv"},
            version=4,
        )
        (self.p / "x.csv").write_text("condition,value\nA,1\nA,3\nB,5\nB,8\n")

    def test_prompt(self):
        self.assertEqual(studio.plan(self.q, self.p)["view"], "mean_sd")
        self.q["prompt"] = "Compare population quartiles and outliers"
        self.assertEqual(studio.plan(self.q, self.p)["family"], "box")

    def test_pair(self):
        self.q.update(
            prompt="Matched pairs before and after",
            data={"x": "before", "y": "after", "unit": "g"},
        )
        (self.p / "x.csv").write_text("id,before,after\nA,1,3\nB,5,8\n")
        r = studio.run_request(self.q, self.p, self.p / "out")
        self.assertEqual(r["metrics"]["delta"], [2.0, 3.0])
        self.assertTrue((self.p / "out" / "proof.png").is_file())
        self.assertEqual(figure_check.audit(self.p / "out", "cell")["automated"], [])
        self.assertTrue(
            figure_check.audit(self.p / "out", "science", "initial")["automated"][0][
                "caption_present"
            ]
        )
        (self.p / "x.csv").write_text("id,before,after\nA,1,3\nA,5,8\n")
        with self.assertRaises(ValueError):
            studio.plan(self.q, self.p)

    def test_reject(self):
        for changes in [
            {"view": "mean_sd"},
            {"files": {"table": str((self.p / "x.csv").resolve())}},
            {"facts": {"independent": False}},
            {"colors": {"A": "#FF0000"}},
        ]:
            with self.assertRaises(ValueError):
                studio.plan({**self.q, **changes}, self.p)
        with self.assertRaises(ValueError):
            studio.run_request(
                {**self.q, "backend": "prism"}, self.p, self.p / "fallback"
            )
        self.assertFalse((self.p / "fallback").exists())

    def test_frozen(self):
        job = dict(study="one", panels={"Panel": self.q}, frozen=["Panel"])
        path = self.p / "v.json"
        studio.save(path, job)
        old = self.p / "v1"
        manuscript.build(path, old)
        self.assertEqual(manuscript.build(path, self.p / "v2", old), [])
        self.q["width_mm"] = 86
        studio.save(path, job)
        with self.assertRaisesRegex(ValueError, "Frozen"):
            manuscript.build(path, self.p / "v3", old)
        self.assertFalse((self.p / "v3").exists())
        (old / "Panel" / "caption.txt").write_text("changed")
        with self.assertRaisesRegex(ValueError, "modified"):
            manuscript.verify(old)

    def test_frequency(self):
        r = dict(
            files={"signal": "x.csv"},
            source="test",
            data=dict(
                names=["Oz"],
                unit="uV",
                time_unit="s",
                reference="Average reference",
                window=16,
                fs=20,
                gap=0.06,
                xlabel="Time (s)",
                ylabel="Oz (uV)",
            ),
            prompt="Power by frequency",
        )
        np.savetxt(
            self.p / "x.csv",
            np.column_stack([np.arange(40) / 20, np.arange(40)]),
            delimiter=",",
        )
        for n, (prompt, mode) in enumerate(
            [
                ("Power by frequency", "spectrum"),
                ("Change over time", "trace"),
                ("time-frequency response", "timefrequency"),
            ]
        ):
            r.update(prompt=prompt)
            dest = self.p / str(n)
            self.assertEqual(studio.plan(r, self.p)["mode"], mode)
            self.assertEqual(studio.run_request(r, self.p, dest)["state"], "prepared")
            self.assertEqual(json.loads((dest / "job.json").read_text())["mode"], mode)
        r["data"]["fs"] = 17
        with self.assertRaises(ValueError):
            studio.run_request(r, self.p, self.p / "fail")

    def test_electrodes(self):
        r = dict(
            prompt="scalp topography",
            files={"signal": "x.csv"},
            source="test",
            data=dict(
                names=["Cz", "Oz"], unit="uV", projection="sagittal", reference="FCz"
            ),
        )
        (self.p / "x.csv").write_text("channel,x,y,value\nCz,1,2,0\nOz,2,2,1\n")
        self.assertEqual(studio.run_request(r, self.p, self.p / "ok")["electrodes"], 2)
        r["data"]["names"].reverse()
        with self.assertRaises(ValueError):
            studio.run_request(r, self.p, self.p / "no")

    def test_gap(self):
        numbers = np.array([[0, 1], [1, 2], [3, 0]])
        for changes in [{"mode": "cycle"}, {"event_times": [4]}, {"gap": 0}]:
            with self.assertRaises(ValueError):
                matlab_bridge.prepare(
                    numbers,
                    {
                        **dict(
                            mode="trace",
                            names=["signal"],
                            gap=1,
                            xlabel="s",
                            ylabel="V",
                            source="test",
                            caption="test",
                        ),
                        **changes,
                    },
                    self.p / "no",
                )

    def test_pixels(self):
        a = np.arange(100, dtype="uint16").reshape(10, 10)
        path = self.p / "original.tif"
        Image.fromarray(a).save(path)
        spec = dict(data=dict(box=[1, 3, 7, 10], channel="DAPI"), source="test")
        out = self.p / "fiji"
        source_bridge.microscopy(path, spec, out)
        Image.fromarray(a[3:10, 1:7]).save(out / "crop.tif")
        self.assertEqual(source_bridge.check_crop(out)["shape"], (7, 6))
        Image.fromarray(a[3:10, 2:8]).save(out / "crop.tif")
        with self.assertRaises(ValueError):
            source_bridge.check_crop(out)

    def test_palette(self):
        self.assertTrue(figure_check.palette_audit(["#101010", "#111111"]))


if __name__ == "__main__":
    unittest.main()
