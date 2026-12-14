"""Exercise rendered panels, not just text instructions."""
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import render
from adapt import adapt
from conditions import condition_labels
from fluorescence import channel_views


class FluorescenceTests(unittest.TestCase):
    def test_label_not_position_selects_dapi(self):
        for names in (["FITC", "DAPI"], ["DAPI", "NF-κB"]):
            job, _ = adapt(dict(kind="field", channels=[dict(label=n) for n in names]))
            mapping = {c["label"]: c["color"] for c in job["channels"]}
            self.assertEqual(mapping["DAPI"], "#285aff")
            self.assertEqual(mapping[next(n for n in names if n != "DAPI")], "#00ff00")

    def test_matched_colors_and_raw_profiles(self):
        self.addCleanup(render.plt.close, "all")
        with TemporaryDirectory() as folder:
            paths = [Path(folder) / f"{n}.png" for n in range(2)]
            raw = np.arange(80 * 80, dtype=np.uint8).reshape(80, 80)
            for path, a in zip(paths, [raw, raw[::-1]]):
                Image.fromarray(a).save(path)
            channels = [dict(label=n, color=c, range=[0, 255])
                        for n, c in zip(["DAPI", "FITC"], ["cyan", "magenta"])]
            job, _ = adapt(dict(kind="field", channels=channels, roi=[7, 11, 40, 40],
                                roi_profile=True))
            fig, stats = render.draw_field(paths, job, 89)
            planes = [np.asarray(ax.images[0].get_array()) for ax in fig.axes if ax.images]
            self.assertEqual(len(planes), 6)
            np.testing.assert_allclose(planes[0], raw[..., None] / 255 * [0, 1, 1])
            np.testing.assert_allclose(planes[2], raw[::-1, :, None] / 255 * [1, 0, 1])
            np.testing.assert_allclose(planes[4], np.clip(planes[0] + planes[2], 0, 1))
            for i in (0, 2, 4):
                np.testing.assert_array_equal(planes[i+1], planes[i][11:51, 7:47])
            np.testing.assert_allclose(stats["raw_profiles"][0], raw[11:51, 7:47].mean(axis=0))
            self.assertEqual([t.get_text() for t in fig.texts], ["DAPI", "FITC", "Merge"])

    def test_gray_override_keeps_merge(self):
        a = np.eye(4)
        args = ([a, 1-a], ["blue", "lime"])
        color, merged = channel_views(*args)
        gray, other = channel_views(*args, mode="grayscale")
        self.assertEqual(color[0].ndim, 3)
        np.testing.assert_array_equal(gray[0], a)
        np.testing.assert_array_equal(merged, other)
        with self.assertRaises(ValueError):
            channel_views(*args, mode="unknown")

    def test_control_label_and_dose_series(self):
        groups = [{"name":"Control","dose":"0 ng/mL"}, {"name":"TNF-α","dose":"100 ng/mL"}]
        plan = condition_labels(groups)
        self.assertEqual(plan["labels"], ["Control","TNF-α"])
        self.assertEqual(plan["caption_details"][1]["dose"], "100 ng/mL")
        self.assertEqual(condition_labels(groups, compare=["dose"])["labels"],
                         ["Control 0 ng/mL","TNF-α 100 ng/mL"])
