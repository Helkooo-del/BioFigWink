"""Regression tests for role resolution, color provenance and field reflow."""

import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import adapt
import render
from visual_qc import inspect_figure, palette_check


class AdaptiveTests(unittest.TestCase):
    def test_roles(self):
        for kind, roles in adapt.ROLES.items():
            self.assertEqual(
                adapt.choose_kind(dict.fromkeys(roles, True) | {"kind": "auto"}), kind
            )
        for roles in (set(), adapt.ROLES["trace"] | adapt.ROLES["paired"]):
            with self.assertRaises(ValueError):
                adapt.choose_kind(dict.fromkeys(roles, True) | {"kind": "auto"})

    def test_keep_explicit_colors(self):
        job = dict(kind="paired", accent="#747474")
        chosen, record = adapt.adapt(job)
        self.assertEqual(chosen, job)
        self.assertFalse(record["automatic"])
        auto, record = adapt.adapt(dict(kind="trace"))
        self.assertIn("Hall", record["reference"]["panel"])
        self.assertEqual(auto["accent"], record["reference"]["colors"][0])

    def test_palette_order(self):
        groups = list("abcdefgh")
        a, record = adapt.adapt(dict(kind="embedding"), groups)
        b, _ = adapt.adapt(dict(kind="embedding"), groups[::-1])
        self.assertEqual(a, b)
        alerts = palette_check(a["palette"])
        base = dict(zip(groups, record["reference"]["colors"]))
        self.assertLess(len(alerts), len(palette_check(base)))
        with self.assertRaises(ValueError):
            adapt.adapt(dict(kind="embedding"), list("abcdefghijk"))
        with self.assertRaises(ValueError):
            adapt.adapt(dict(kind="embedding", palette={"A": "black", "B": "#000000"}))

    def test_group_key(self):
        self.addCleanup(plt.close, "all")
        fig, ax = plt.subplots()
        ax.scatter([1, 3], [2, 4])
        ax.scatter([5], [6])
        stats = {"groups": {"A": 2, "B": 1}, "cells": 3}
        key = render.draw_group_key(fig, stats, 85)
        self.assertEqual(len(key.axes), 2)
        for k, axis in enumerate(key.axes):
            self.assertEqual(sum(len(c.get_offsets()) for c in axis.collections), 3)
            np.testing.assert_array_equal(
                axis.collections[-1].get_offsets(), ax.collections[k].get_offsets()
            )
        with self.assertRaises(ValueError):
            render.draw_group_key(fig, dict(stats, groups={"C": 3}), 85)

    def test_no_channel_guess(self):
        with self.assertRaises(ValueError):
            adapt.adapt(dict(kind="field", channels=[{}, {}, {}]))
        with self.assertRaises(ValueError):
            adapt.adapt(dict(kind="field", channels=[{"color": "black"}, {}]))

    def test_dual_width_crops(self):
        self.addCleanup(plt.close, "all")
        with TemporaryDirectory() as root:
            paths = [Path(root) / f"{i}.png" for i in range(3)]
            px = np.arange(512 * 512, dtype=np.uint8).reshape(512, 512)
            for path in paths:
                Image.fromarray(px).save(path)
            job = dict(
                roi=[128, 128, 256, 256],
                channels=[
                    dict(range=[0, 255], label=c, color=c)
                    for c in ("red", "green", "blue")
                ],
            )
            for w, layout in [(85, "rows"), (174, "pairs")]:
                fig, stats = render.draw_field(paths, job, w)
                self.assertEqual(stats["layout"], layout)
                self.assertAlmostEqual(fig.get_figwidth() * 25.4, w)
                if layout == "pairs":
                    self.assertLess(stats["initial_dpi"], 300)
                check = inspect_figure(fig)
                self.assertEqual(len(check["raster_estimates"]), 8)
                self.assertGreaterEqual(
                    min(x["dpi"] for x in check["raster_estimates"]), 300
                )
                np.testing.assert_allclose(
                    fig.axes[1].images[0].get_array()[..., 0], px[128:384, 128:384] / 255
                )
                plt.close(fig)
            fig, stats = render.draw_field(paths, dict(job, roi=[0, 0, 16, 16]), 174)
            self.assertIn(
                "check_raster", [x["code"] for x in inspect_figure(fig)["flags"]]
            )
