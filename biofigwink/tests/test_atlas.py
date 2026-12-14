"""Contract for the paper index and density-dependent routes."""

import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import atlas
import decide
import drafts
import render


class AtlasTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(render.plt.close, "all")

    def test_corpus(self):
        rows = json.loads(atlas.ATLAS.read_bytes())
        self.assertEqual(len(rows), 1000)
        for key in ("pmc", "pmid", "doi"):
            self.assertEqual(len({r[key].lower() for r in rows}), len(rows))
        records = {(p["pmc"][3:], f["number"]): f for p in rows for f in p["figures"]}
        self.assertEqual(len(records), 1100)
        self.assertTrue(
            set.union(*atlas.DETAILS.values())
            <= {k for k, r in records.items() if "detail" in r}
        )
        for i in range(0, 180, 20):
            self.assertGreaterEqual(
                sum(any("detail" in f for f in p["figures"]) for p in rows[i : i + 20]),
                4,
            )
        self.assertEqual(len({f["sha256"] for f in records.values()}), 1100)
        self.assertEqual(sum("detail" in f for f in records.values()), 93)
        for item in records.values():
            self.assertLessEqual(len(item["ink"]), 4)
            for color in item["ink"]:
                self.assertRegex(color, r"^#[A-F0-9]{6}$")
            self.assertTrue(
                item["anchor"] and item["overview"] and min(item["pixels"]) > 0
            )
            self.assertTrue(set(item["crosscheck"]) <= set(item["caption"]))

    def test_distinct_references(self):
        for k in atlas.DETAILS:
            out = atlas.lookup(k)
            self.assertIn(len(out), [1, 2, 3])
            self.assertEqual(out[0]["evidence"], "panel_observation")
            self.assertEqual(len(out), len({r["doi"] for r in out}))
            self.assertIn("/#", out[0]["url"])
        self.assertEqual(atlas.lookup("nothing"), [])
        self.assertEqual(len(atlas.lookup("blot", 1)), 1)
        self.assertFalse(atlas.lookup("blot", year=1300))
        self.assertFalse(atlas.lookup("flow", journal="missing"))
        self.assertNotIn(
            "12092251", " ".join(r["url"] for r in atlas.lookup("dose", 200))
        )
        with self.assertRaises(ValueError):
            atlas.lookup("field", 0)

    def test_routes(self):
        for kind in set(render.VIEWS) | set(render.DRAW):
            self.assertTrue(decide.decide(kind)["candidates"], kind)
        self.assertEqual(decide.decide("paired", "bad")["related_figures"], [])
        self.assertEqual(decide.decide("distribution"), decide.decide("independent"))

    def test_dense(self):
        self.assertEqual(decide.change_view(150, 89), "ecdf")
        self.assertEqual(decide.change_view(150, 180), "ranked")
        self.assertEqual(decide.change_view(150, 89, "ranked"), "ranked")
        with self.assertRaises(ValueError):
            decide.change_view(10, 89, "made_up")
        with self.assertRaises(ValueError):
            render.plan("paired", {"change_view": "ecdf", "reader_goal": "levels"})
        fig, stats = render.draw_change_distribution(
            [(str(i), 0, v) for i, v in enumerate([-1, 0, 0, 3])],
            {"accent": "black", "change_label": "After minus before"},
            89,
        )
        self.assertEqual(stats["equal"], 2)
        np.testing.assert_allclose(
            fig.axes[0].lines[-1].get_ydata(), [0, 0.25, 0.75, 1, 1]
        )

    def test_overview(self):
        with TemporaryDirectory() as d:
            paths = [Path(d) / name for name in ["a.png", "b.png"]]
            pixels = np.arange(600 * 600, dtype=np.uint8).reshape(600, 600)
            for p in paths:
                Image.fromarray(pixels).save(p)
            job = {
                "reader_goal": "localization",
                "roi": [20, 40, 320, 320],
                "channels": [
                    {"label": "a", "range": [0, 255], "color": "#FF0000"},
                    {"label": "b", "range": [0, 255], "color": "#00FF00"},
                ],
            }
            fig, m = render.draw_field(paths, job, 89)
            self.assertEqual(m["layout"], "overview")
            self.assertEqual(len(fig.axes), 4)
            np.testing.assert_allclose(
                fig.axes[-1].images[0].get_array()[:, :, 0],
                pixels[40:360, 20:340] / 255,
            )
            _, m = render.draw_field(paths, dict(job, detail_channels=True), 89)
            self.assertNotEqual(m["layout"], "overview")

    def test_show_counts(self):
        for kind in ("blot", "field", "paired"):
            with self.assertRaises(ValueError):
                render.plan(kind, {"show_counts": True})
        with self.assertRaises(ValueError):
            render.plan("embedding", {"show_counts": "true"})

    def portable_export_style(self):
        # Exercise the file checks even on runners without proprietary fonts.
        # Production still resolves the requested publication font strictly.
        self.enterContext(patch.object(render, "apply_style"))
        self.enterContext(
            render.mpl.rc_context(
                {
                    "font.family": "DejaVu Sans",
                    "font.size": 7,
                    "pdf.fonttype": 42,
                    "svg.fonttype": "none",
                }
            )
        )

    def test_caption_follows_export(self):
        self.portable_export_style()
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("a.png", "b.png"):
                Image.fromarray(
                    np.arange(600 * 600, dtype=np.uint8).reshape(600, 600)
                ).save(root / name)
            field = {
                "kind": "field",
                "reader_goal": "localization",
                "roi": [20, 40, 320, 320],
                "channels": [
                    {"file": k + ".png", "label": k, "range": [0, 255], "color": c}
                    for k, c in zip("ab", ["#FF0000", "#00FF00"])
                ],
            }
            (root / "x.csv").write_text("id,g,v\n1,A,2\n1,B,2\n2,A,5\n2,B,1\n")
            paired = {
                "kind": "paired",
                "reader_goal": "change",
                "change_view": "ecdf",
                "conditions": ["A", "B"],
                "labels": ["A", "B"],
                "file": "x.csv",
                "id": "id",
                "condition": "g",
                "value": "v",
                "change_label": "Change (mg)",
            }
            for job, key, forbidden in [
                (paired, "dashed line", "Each bar"),
                (field, "boxed region", "Each pair"),
            ]:
                config = root / "job.json"
                dest = root / job["kind"]
                config.write_text(
                    json.dumps(
                        dict(
                            job, source="test", caption="Test.", version=1, width_mm=89
                        )
                    )
                )
                render.run(config, dest)
                caption = (dest / "caption.txt").read_text(encoding="utf8")
                self.assertIn(key, caption)
                self.assertNotIn(forbidden, caption)

    def test_draft_comparison(self):
        self.portable_export_style()
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaises(ValueError):
                drafts.variants({"kind": "paired", "reader_goal": "levels"})
            job = {
                "version": 1,
                "source": "test",
                "width_mm": 89,
                "caption": "Test.",
                "kind": "paired",
                "reader_goal": "change",
                "conditions": ["A", "B"],
                "labels": ["A", "B"],
                "file": "x.csv",
                "id": "id",
                "condition": "g",
                "value": "v",
                "change_label": "Change (mg)",
                "unit_label": "Plants",
            }
            (root / "x.csv").write_text("id,g,v\n1,A,2\n1,B,2\n2,A,5\n2,B,1\n")
            config = root / "job.json"
            config.write_text(json.dumps(job))
            result = drafts.compare(config, root / "drafts")
            self.assertEqual(json.loads(config.read_bytes()), job)
            self.assertEqual(list(root.glob("*.json")), [config])
            self.assertFalse(result["identical_png"])
            self.assertEqual(len(result["drafts"]), 2)
            self.assertEqual(result["status"], "inspect_at_final_size")
