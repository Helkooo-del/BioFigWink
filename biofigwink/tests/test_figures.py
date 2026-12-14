import sys
from pathlib import Path
import unittest
from tempfile import TemporaryDirectory
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from figure_data import profile, verify_points
from visual_qc import inspect_figure, proofs, palette_check
from layout import panel_grid, place_labels
from selection import choose, WEIGHTS, GATES
from publication import new_figure, export_figure


class Cases(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.folder = Path(self.tmp.name)
        self.fig = new_figure(92,68,constrained_layout=False)
        self.ax = self.fig.add_axes([.2,.2,.72,.71])
        self.ax.set(xlim=(0,1),ylim=(0,1))

    def tearDown(self):
        plt.close(self.fig)
        self.tmp.cleanup()

    def data(self,body,design="paired",x=None,unit="id"):
        p=self.folder/"table.csv"
        p.write_text("id,g,y,t\n"+body,encoding="utf-8")
        return profile(p,"y","g",unit,x,design)

    def flags(self, **kw):
        return {v["code"] for v in inspect_figure(self.fig,**kw)["flags"]}

    def test_replicates_not_independent(self):
        r=self.data("a,A,0,1\na,A,2,1\na,B,3,1\nb,A,4,1")
        self.assertEqual((r["ids_in_all_conditions"],r["repeated_keys"]),(1,1))
        self.assertEqual(r["groups"]["A"]["unique_ids"],2)
        self.assertEqual(len(r["warnings"]),2)

    def test_nan_invalid_and_zero(self):
        r=self.data("a,A,0,1\nb,A,NA,1\nc,A,inf,1\nd,A,xx,1","unknown",unit=None)
        g=r["groups"]["A"]
        self.assertEqual([g[k] for k in ["zeros","y_missing","y_nonfinite","y_invalid"]],[1]*4)
        self.assertIsNone(g["unique_ids"])

    def test_invalid_pair_metadata(self):
        with self.assertRaises(ValueError):
            self.data("a,A,2,1",unit=None)

    def test_longitudinal(self):
        r=self.data("a,A,0,1\na,A,1,2\nb,A,1,2","longitudinal","t")
        self.assertEqual(r["repeated_keys"],0)
        self.assertEqual(r["coincident_coordinates"],1)
        self.assertEqual(r["groups"]["A"]["distinct_x"],2)

    def test_large_dynamic_range(self):
        r=self.data("a,A,2,1\nb,A,20000,2","calibration","t")
        self.assertAlmostEqual(r["groups"]["A"]["positive_decades"],4)

    def test_dense(self):
        r=self.data("".join(f"{i},A,{i%3},1\n" for i in range(3000)),"independent")
        self.assertEqual(r["coincident_coordinates"],2997)

    def test_swapped_data(self):
        pts=self.ax.scatter([0,1],[2,3])
        self.assertEqual(verify_points(pts,[[0,2],[1,3]]),2)
        with self.assertRaises(ValueError):
            verify_points(pts,[[0,3],[1,2]])

    def test_missing_point(self):
        line,=self.ax.plot([0,1],[.1,np.nan])
        with self.assertRaises(ValueError):
            verify_points(line,[[0,.1],[1,.3]])

    def test_panel_widths(self):
        self.fig.clear()
        grid=panel_grid(self.fig,[1],[2,1],gap=(5,5))
        a,b=[self.fig.add_subplot(grid[0,i]) for i in range(2)]
        self.assertAlmostEqual(a.get_position().width/b.get_position().width,2)
        self.assertAlmostEqual((b.get_position().x0-a.get_position().x1)*92,5)
        with self.assertRaises(ValueError):
            panel_grid(self.fig,[1],[1,1],gap=(90,1))

    def test_position_labels(self):
        pts=self.ax.scatter([.9,.5],[.9,.5])
        placed,retry=place_labels(self.ax,[(.9,.9,"test"),(.5,.5,"B")])
        self.assertEqual(len(placed),2)
        self.assertFalse(retry)
        self.assertEqual(self.flags(),set())
        verify_points(pts,[[.9,.9],[.5,.5]])
        self.assertTrue(place_labels(self.ax,[(.2,.2,"Large"*60)])[1])

    def test_dynamic_candidates(self):
        r=self.data("a,A,1,1\nb,A,0,1\nc,A,20000,2","independent")
        self.assertIn("nonpositive",r["candidates"][1])
        self.assertIn("Sparse",r["candidates"][2])

    def test_no_duplicate_columns(self):
        p=self.folder/"invalid.csv"
        p.write_text("g,g,y\na,a,1")
        with self.assertRaises(ValueError):
            profile(p,"y","g")

    def test_all_missing_condition(self):
        report=self.data("a,A,,1\na,B,1,1")
        self.assertEqual(report["ids_in_all_conditions"],0)
        self.assertEqual(report["groups"]["A"]["valid"],0)
        self.assertIn("no valid",report["warnings"][1])

    def test_uneven_visits(self):
        report=self.data("a,A,1,1\na,A,2,2\nb,A,3,2","longitudinal","t")
        self.assertTrue(any("Unequal" in msg for msg in report["warnings"]))

    def test_real_repair(self):
        a=self.ax.text(.55,.5,"A")
        b=self.ax.text(.55,.5,"B")
        self.assertIn("text_collision",self.flags())
        a.remove()
        b.remove()
        placed,retry=place_labels(self.ax,[(.55,.5,"A"),(.56,.5,"B")])
        self.assertFalse(retry)
        self.assertNotIn("text_collision",self.flags())

    def test_canvas_fail_and_report(self):
        self.fig.text(1.1,.5,"outside")
        with self.assertRaises(RuntimeError):
            export_figure(self.fig,self.folder/"bad",(92,68),dpi=100)
        self.assertIn("outside",(self.folder/"bad.qc.json").read_text(encoding="utf-8"))

    def test_hidden_axes(self):
        self.ax.text(3,3,"hidden")
        self.ax.set_visible(False)
        self.fig.text(.2,.5,"visible")
        self.assertEqual(self.flags(),set())
        export_figure(self.fig,self.folder/"visible",(92,68),dpi=100)

    def test_clean(self):
        self.ax.scatter([.2,.8],[.4,.7])
        self.assertEqual(self.flags(),set())

    def test_bad_text(self):
        self.ax.text(.5,.5,"alpha",fontsize=3,color="#eeeeee")
        self.ax.text(.5,.5,"beta")
        self.fig.text(1.1,.4,"outside")
        self.assertTrue({"small_text","text_collision","outside","check_background"} <= self.flags())

    def test_legend_overlap(self):
        self.ax.scatter([.5],[.5],label="point")
        self.ax.legend(loc="center")
        self.assertIn("data_overlap",self.flags())

    def test_line_overlap(self):
        self.ax.plot([0,1],[.5,.5])
        self.ax.text(.3,.5,"signal",va="center")
        self.assertIn("data_overlap",self.flags())

    def test_raster(self):
        self.ax.imshow(np.ones((10,10)),extent=(0,1,0,1))
        self.assertIn("check_raster",self.flags())

    def test_alignment(self):
        self.fig.add_axes([.1,.1,.2,.2])
        self.assertIn("alignment",self.flags(aligned=[("x0",[0,1])]))

    def test_color(self):
        self.assertTrue(palette_check({"a":"#889988","b":"#889989"}))

    def test_gate(self):
        bad=dict(name="misleading", scores=dict.fromkeys(WEIGHTS,5))
        good=dict(name="clear",scores=dict.fromkeys(WEIGHTS,4),reason="paired",**dict.fromkeys(GATES,True))
        self.assertEqual(choose([bad])["action"],"redesign")
        self.assertEqual(choose([bad,good])["ranked"][0]["total"],80)
        good["scores"]["layout"]=6
        with self.assertRaises(ValueError):
            choose([good])

    def test_wrong_canvas(self):
        with self.assertRaises(ValueError):
            export_figure(self.fig,self.folder/"bad",(92,99))

    def test_export_and_proofs(self):
        self.ax.plot([.1,.9],[.2,.7])
        r=export_figure(self.fig,self.folder/"trial",(92,68),review={})
        self.assertEqual(r["structural_status"],"pass")
        self.assertEqual(r["screening"]["flags"],[])
        paths=proofs(self.folder/"trial.png",self.folder/"proof",240)
        self.assertEqual(len(paths),3)
        self.assertTrue(all(Path(p).is_file() for p in paths.values()))


if __name__=="__main__":
    unittest.main()
