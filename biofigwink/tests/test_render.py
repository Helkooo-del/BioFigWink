"""Regression cases use tiny, deliberately artificial inputs."""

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
import render


class PortableTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(plt.close, "all")
        self.path = Path(tmp.name) / "input.csv"
        self.spec = dict(
            version=1,
            kind="paired",
            id="id",
            condition="g",
            value="v",
            conditions=["A", "B"],
            labels=["Before", "After"],
            width_mm=85,
            source="Test",
            caption="Fixture",
            file="input.csv",
            change_label="Change",
            ylabel="Response",
            accent="#555555",
        )
        self.write("2,B,7\n1,B,0\n1,A,0\n2,A,9\n")

    def write(self, rows, head="id,g,v"):
        self.path.write_text(head + "\n" + rows, encoding="utf8")
        return self.path

    def test_match_keys(self):
        self.assertEqual(
            render.paired(self.path, self.spec), [("1", 0, 0), ("2", 9, 7)]
        )

    def test_same_value_not_clipped(self):
        fig, stats = render.draw_pairs([self.path], self.spec, 85)
        fig.canvas.draw()
        ax = fig.axes[1]
        x0 = ax.transData.transform((0, 0))[0]
        self.assertGreater(min(x0 - ax.bbox.x0, ax.bbox.x1 - x0), 2 * fig.dpi / 72)
        self.assertEqual(stats["equal"], 1)
        self.assertEqual([p.get_width() for p in ax.patches], [0, -2])

    def test_detect_swapped_connectors_with_unchanged_marginals(self):
        original = plt.Axes.hlines

        def swapped(ax, y, start, end, **kwargs):
            return original(ax, y, start, end[::-1], **kwargs)

        with patch.object(plt.Axes, "hlines", swapped):
            with self.assertRaisesRegex(ValueError, "Connector endpoints"):
                render.draw_pairs([self.path], self.spec, 89)

    def test_detect_shifted_difference_bars(self):
        original = plt.Axes.barh

        def shifted(ax, y, width, **kwargs):
            return original(ax, y[::-1], width, **kwargs)

        with patch.object(plt.Axes, "barh", shifted):
            with self.assertRaisesRegex(ValueError, "Delta disagrees"):
                render.draw_pairs([self.path], self.spec, 89)

    def test_refuse_silent_data_loss(self):
        for bad in [
            "1,A,1\n1,A,2\n1,B,3",
            "1,B,3",
            "1,A,inf\n1,B,0",
            "1,A,1\n1,B,",
            "1,A,1\n1,B,nan",
            "1,A,1\n1,C,3",
            "1,B,2,3",
            "",
        ]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                render.paired(self.write(bad), self.spec)

    def test_real_time_gaps(self):
        p = self.write("s,6,8\ns,1,3\ns,0,1")
        parts = list(render.segments(p, dict(id="id", time="g", value="v", max_gap=1)))
        self.assertEqual(
            [a.tolist() for a in parts[0][1]], [[[0, 1], [1, 3]], [[6, 8]]]
        )

    def test_duplicate_time(self):
        with self.assertRaises(ValueError):
            list(
                render.segments(
                    self.write("s,1,2\ns,1,3"),
                    dict(id="id", time="g", value="v", max_gap=1),
                )
            )

    def test_embedding_alignment(self):
        p = self.write("a,0,3,T\nb,4,5,B", "id,x,y,g")
        job = dict(
            id="id",
            x="x",
            y="y",
            group="g",
            palette={"T": "red", "B": "blue"},
            xlabel="U1",
            ylabel="U2",
        )
        fig, stats = render.draw_embedding([p], job, 125)
        self.assertEqual(stats["groups"], {"T": 1, "B": 1})
        self.assertEqual(fig.axes[0].get_aspect(), 1)
        self.assertEqual(len(fig.axes), 1)
        self.assertEqual({s.get_text() for s in fig.axes[0].get_legend().get_texts()}, {"T","B"})
        counted, _ = render.draw_embedding([p], dict(job, show_counts=True), 125)
        self.assertEqual(counted.axes[1].get_xlabel(), "Cells")
        with self.assertRaises(ValueError):
            render.draw_embedding([p], dict(job, palette={"B": "green"}), 125)
        self.write("a,0,3,T\na,1,2,T", "id,x,y,g")
        with self.assertRaises(ValueError):
            render.draw_embedding([p], job, 125)

    def test_roi_and_channels(self):
        p = [self.path.with_name(str(i) + ".png") for i in range(2)]
        a = np.arange(48, dtype=np.uint8).reshape(6, 8)
        for path, arr in zip(p, [a, a[::-1]]):
            Image.fromarray(arr).save(path)
        job = dict(
            roi=[2, 1, 4, 3],
            channels=[dict(color=c, range=[0, 47], label=c) for c in ["red", "blue"]],
        )
        fig, _ = render.draw_field(p, job, 114)
        rgb = np.asarray(fig.axes[-1].images[0].get_array())
        np.testing.assert_allclose(rgb[:, :, 0], a[1:4, 2:6] / 47)
        np.testing.assert_allclose(rgb[:, :, 2], a[::-1][1:4, 2:6] / 47)
        with self.assertRaises(ValueError):
            render.draw_field(p, dict(job, roi=[6, 3, 4, 4]), 114)
        with self.assertRaises(ValueError):
            render.draw_field(p[:1] * 2, job, 114)
        Image.fromarray(a[:-1]).save(p[1])
        with self.assertRaises(ValueError):
            render.draw_field(p, job, 114)

    def test_real_files_and_portable_summary(self):
        cfg = self.path.with_suffix(".json")
        cfg.write_text(json.dumps(self.spec), encoding="utf8")
        d = self.path.parent / "run"
        with (
            patch.object(render, "apply_style", return_value=None),
            matplotlib.rc_context({"font.family": "DejaVu Sans", "font.size": 7}),
        ):
            result = render.run(cfg, d)
        self.assertEqual(result["structure"], "pass")
        self.assertEqual(result["visual_review"], "pending")
        self.assertTrue(
            all((d / ("figure." + e)).is_file() for e in ["png", "svg", "pdf"])
        )
        self.assertNotIn(
            self.path.parent.name, (d / "result.json").read_text(encoding="utf8")
        )
        with self.assertRaises(FileExistsError):
            render.run(cfg, d)
        cfg.write_text(
            json.dumps(dict(self.spec, file=str(self.path))), encoding="utf8"
        )
        with self.assertRaises(ValueError):
            render.run(cfg, self.path.parent / "other")
