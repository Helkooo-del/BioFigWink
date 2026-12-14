"""Offline consistency and adversarial tests for the reading and design layers."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import evidence as e
import decide


class ArtDirectionTests(unittest.TestCase):
    def test_coverage(self):
        panels = e.read("readings")
        self.assertEqual(len({p["doi"] for p in panels}),1000)
        self.assertEqual(len({p["doi"] for p in panels if p.get("second_read")}),100)
        self.assertEqual(len({(p["doi"],p["fig"]) for p in panels}),1100)
        for key in ("style", "transfer", "avoid"):
            self.assertEqual(len({p[key] for p in panels}),1100)
        for i,p in enumerate(panels):
            r = e.read("regions")["records"][i]
            self.assertEqual((i,r["doi"],r["fig"]),(p["id"],p["doi"],p["fig"]))
            self.assertTrue(all(p[k] for k in ("panel","unit","question","report","style","transfer","avoid")))
            self.assertIn(p["form_code"], e.read("regions")["forms"])
            x,y,right,bottom = p["window"]["box"]
            self.assertTrue(0 <= x < right <= r["figure_size_px"][0])
            self.assertTrue(0 <= y < bottom <= r["figure_size_px"][1])
            for colour in p["window"]["rgb"]:
                self.assertRegex(colour, r"^#[A-F0-9]{6}$")

    def test_every_route(self):
        self.assertEqual(set(e.read("styles")),set(e.read("contracts")))
        for key in e.read("styles"):
            with self.subTest(task=key):
                d,g = key.split(".")
                a = e.art_direction(d,g)
                self.assertEqual(len(set(x["doi"] for x in a["evidence"])),2)
                for src in a["evidence"]:
                    p = e.read("readings")[src["id"]]
                    self.assertFalse(p["review_flags"])
                    self.assertEqual(src["doi"],p["doi"])
                    self.assertIn(src["observation"], [p["style"],p.get("other_panel",{}).get("style")])
                obs = dict(mode=a["mode"],final_size=True,readable_key=True,no_white_edges=True,contrast=True)
                obs.update(dict.fromkeys(a["checks"],True))
                self.assertTrue(e.audit_art(d,g,{},obs))
                for k in list(obs):
                    with self.assertRaises(ValueError):
                        e.audit_art(d,g,{},dict(obs, **{k:False}))

    def test_retrieval(self):
        self.assertTrue(e.match_panels(task="spatial.location",terms="Visium"))
        self.assertFalse(e.match_panels(task="spatial.location",terms="NoSuchExample78190"))
        r=e.retrieve(doi=e.read("readings")[257]["doi"])
        self.assertTrue(any(x["review_flags"] for x in r if x["id"]==257))
        self.assertTrue(e.retrieve(terms="竖柱",shape="b"))
        hit=decide.decide("embedding","identity",terms=["UMAP"],width_mm=89,groups=3)
        a=hit["candidates"][0]["art"]
        self.assertTrue(a["comparisons"])
        self.assertEqual(len(a["adapted_colours"]),3)
        self.assertEqual(a["layout_trial"],"stack_aligned")

    def test_branching(self):
        for route,k,v,mode in [
            ("differential.contrast","time_course",True,"diverging"),
            ("field.localization","project_key",True,"retain_verified_key"),
            ("flow.frequency","parent_counts",True,"mono"),
            ("spatial.location","joint_enrichment",True,"overlap"),
            ("spatial.location","classes",True,"categorical"),
            ("spatial.location","abundance",True,"sequential"),
            ("markers.expression","signed_center",True,"diverging"),
            ("correlation.association","saturated",True,"sequential"),
            ("trace.course","groups",1,"mono"),
            ("dose.response","fixed_treatment",True,"accent"),
            ("embedding.identity","groups",10,"facet_or_review_key")]:
            a=e.art_direction(*route.split("."),{k:v})
            self.assertEqual(a["mode"],mode)
        self.assertEqual(e.art_direction("paired","change",{"pitch_mm":.4})["layout_trial"],"split_or_summarize")
        for k in ("key_overflow","text_overflow"):
            self.assertEqual(e.art_direction("trace","course",{k:True})["layout_trial"],"reflow_before_scaling")
        for k in ("groups","width_mm"):
            with self.assertRaises(ValueError):
                e.art_direction("dose","response",{k:0})

    def test_palette_roles(self):
        from visual_qc import palette_check, luminance
        from matplotlib.colors import to_rgb
        for route, a in e.read("styles").items():
            cols = a["adapted"]
            if a["mode"] == "native":
                self.assertFalse(cols)
            elif a["mode"] == "sequential":
                levels = [luminance(to_rgb(c)) for c in cols]
                self.assertTrue(all(x > y for x,y in zip(levels, levels[1:])))
            elif len(cols) > 1:
                self.assertFalse(palette_check(dict(enumerate(cols))),route)
        a=e.art_direction("spatial","location",{"joint_enrichment":True})
        self.assertFalse(palette_check(dict(enumerate(a["adapted_colours"]))))
