import sys
import unittest
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import evidence as e
import decide
import readout


class EvidenceTests(unittest.TestCase):
    def test_sources(self):
        db = e.read("regions")
        rows = db["records"]
        self.assertEqual(len({r["doi"] for r in rows}), 1000)
        self.assertEqual(len({r["figure_sha256"] for r in rows}), 1100)
        self.assertEqual(len({r["doi"] for r in rows if r["recheck"]}), 100)
        for r in rows:
            self.assertTrue(db["forms"][r["form"]]["avoid"])
            self.assertIn(r["id"], [v["id"] for v in e.retrieve(doi=r["doi"],limit=100)])
        self.assertFalse(e.retrieve(terms="XNoSuchWord"))
        self.assertTrue(e.retrieve(design="spatial",terms="Visium"))

    def test_routes(self):
        routes=e.read("contracts")
        self.assertEqual(len(routes),23)
        self.assertEqual(len({s.split(".")[0] for s in routes}),20)
        for key,item in routes.items():
            with self.subTest(route=key):
                design,goal=key.split(".")
                task=decide.decide(design,goal)["candidates"][0]
                self.assertTrue(task["alternative"])
                self.assertEqual(task["decision_rule"],item)
                self.assertGreaterEqual(len({a["doi"] for a in item["examples"]}),2)
                for a in item["examples"]:
                    self.assertTrue(any(r["url"]==a["url"] for r in e.retrieve(doi=a["doi"])))
                facts={item["requires"]:True,"membership_verified":True}
                obs={"view":item["view"],item["check"]:True}
                self.assertTrue(e.audit(design,goal,facts,obs))
                with self.assertRaises(ValueError):
                    e.audit(design,goal,{},obs)
                with self.assertRaises(ValueError):
                    e.audit(design,goal,facts,dict(obs,view="columns"))
                with self.assertRaises(ValueError):
                    e.audit(design,goal,facts,{"view":item["view"]})

    def test_history(self):
        x,y,n=e.ordered_summary([2,0,1,0],[10,4,np.nan,2])
        np.testing.assert_equal(x,[0,1,2])
        np.testing.assert_allclose(y,[3,np.nan,10])
        self.assertEqual(n,[2,0,1])
        with self.assertRaises(ValueError):
            e.ordered_summary([0],[3],log=True)
        for d,g,f,v in [
            ("dose","response",dict(numeric_dose=True,model_validated=True),"fit_with_observations"),
            ("dose","response",dict(numeric_dose=True,fixed_treatment=True),"columns"),
            ("flow","frequency",dict(parent_counts=True),"frequency_only"),
            ("paired","change",dict(matched_ids=True,pitch_mm=.4),"change_ecdf"),
            ("differential","contrast",dict(contrast_order=True,time_course=True),"replicate_time_matrix"),
            ("spatial","location",dict(registration=True,joint_enrichment=True),"registered_joint_masks")]:
            self.assertEqual(e.recommend(d,g,f)["view"],v)
        with self.assertRaises(ValueError):
            e.recommend("trace","course",dict(ordered_time=True,trend=True,line=False))

    def test_arrow_crossing(self):
        fig,ax=plt.subplots()
        self.addCleanup(plt.close,fig)
        ax.annotate("",(.5,.2),(.5,.8),arrowprops=dict(arrowstyle="->"))
        ax.text(.5,.5,"RNA",ha="center")
        with self.assertRaisesRegex(ValueError,"arrow"):
            readout.check(fig)
