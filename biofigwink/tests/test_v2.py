"""Regression coverage for the v2 assistant path. No model or instrument."""

import json, sys, unittest
from tempfile import TemporaryDirectory
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import intent, assembly, prism, project, adapt, panels


class V2(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(plt.close, "all")
        self.dir = Path(tmp.name)
        self.f = self.dir / "a.csv"
        self.f.write_text(
            "id,arm,day,value\na,C,0,10\na,C,3,12\nb,C,0,11\nb,C,3,17\nc,T,0,13\nc,T,3,16\nd,T,0,13\nd,T,3,15\n",
            encoding="utf8",
        )
        self.j = dict(
            version=2,
            table="data",
            files=dict(data="a.csv"),
            design="longitudinal",
            roles=dict(id="id", group="arm", time="day", value="value"),
            max_gap=1,
            at=3,
            endpoint_label="Day 3",
            source="fixture",
            caption="Day 3 mean and SD",
            ylabel="Mass (g)",
            unit="g",
            xlabel="Time (days)",
        )

    def plan(self, **kw):
        return intent.plan(dict(self.j, **kw), self.dir)

    def test_locator_export(self):
        design = [{"color_advisories": ["similar"]}]
        data = dict(group=np.array(["A", "B"]), x=np.array([1, 2]), y=np.array([3, 4]))
        assembly.proof_key(self.dir, [({"goal": "identity"}, data, ["A", "B"], None)], design)
        key = design[0]["locator"]
        self.assertEqual(key["sha256"], assembly.digest(self.dir / key["file"]))

    def test_chooser(self):
        w, p = self.plan()
        self.assertEqual([q[0]["goal"] for q in p], ["course", "endpoint"])
        self.assertEqual(len(p[1][1]["id"]), 4)
        self.assertLess(assembly.layout(w, p)[0], assembly.layout(89, p)[0])

    def test_header_hints(self):
        h = intent.inspect_csv(self.f)
        self.assertEqual(h["candidates"]["group"], ["arm"])
        self.assertNotIn("design", h)

    def test_detect_boundary(self):
        with self.assertRaises(ValueError):
            self.plan(at=2)
        with self.assertRaises(ValueError):
            self.plan(design="independent")
        with self.assertRaises(ValueError):
            self.plan(max_gap=0)

    def test_duplicate(self):
        with self.f.open("a") as f:
            f.write("a,C,3,12\n")
        with self.assertRaises(ValueError):
            self.plan()

    def test_no_crossing(self):
        self.f.write_text(self.f.read_text().replace("a,C,3", "a,T,3"))
        with self.assertRaises(ValueError):
            self.plan()

    def test_conflicting_reference(self):
        for key in set(v[0] for v in intent.ROUTES.values()):
            plan = intent.reference(key, 2)
            self.assertTrue(plan["references"])
            for r in plan["references"]:
                self.assertFalse(
                    intent.evidence.read("readings")[r["id"]]["review_flags"]
                )

    def test_order_and_gap(self):
        w, p = self.plan()
        f, h, m, s = assembly.render_once(self.dir, self.j, w, p, 0)
        self.assertEqual(m[1]["C"]["mean"], 14.5)
        self.assertTrue(all(len(line.get_xdata()) == 1 for line in f.axes[0].lines))
        lines = self.f.read_text().splitlines()
        self.f.write_text("\n".join([lines[0]] + lines[:0:-1]))
        self.assertEqual(m, assembly.render_once(self.dir, self.j, *self.plan(), 0)[2])

    def test_pairs(self):
        with self.assertRaises(ValueError):
            intent.check_units(
                dict(id=np.array(["a", "b"]), condition=np.array(["pre", "post"])),
                "paired",
                dict(order=["pre", "post"]),
            )

    def test_locked(self):
        for arg in ["/absent", "../file"]:
            with self.assertRaises((OSError, ValueError)):
                assembly.local(self.dir, arg)
        old = dict(version=1, figures=dict(A=self.j))
        new = dict(version=1, figures=dict(A=dict(self.j, at=1)))
        with self.assertRaises(ValueError):
            project.revisions(old, new, {("A", "at")})

    def test_prism(self):
        self.f.write_text("A\tB\tC\t\n1\t2\t3\t\n4\t5\t6\t\n")
        self.assertEqual(prism.table(self.f, True)[0], ["A", "B", "C"])
        with self.assertRaises(ValueError):
            prism.table(self.f)
        self.f.write_text("A\tB\n1\t2\n4\t\n")
        with self.assertRaises(ValueError):
            prism.table(self.f, True)

    def test_condition(self):
        details = dict(C=dict(name="Control"), T=dict(name="TNF-α", dose="100 ng/mL"))
        with self.assertRaises(ValueError):
            panels.names(dict(group_details=details, caption=""), ["C", "T"])
        self.assertEqual(
            panels.names(
                dict(group_details=details, caption="TNF-α 100 ng/mL"), ["C", "T"]
            ),
            ["Control", "TNF-α"],
        )

    def test_summary_no_scatter(self):
        self.f.write_text("arm,v,lo,hi\nA,3,2,4\nB,4,3,5\n")
        j = dict(
            self.j,
            design="summary",
            statistic="mean",
            interval="SD",
            roles=dict(group="arm", value="v", low="lo", high="hi"),
        )
        w, p = intent.plan(j, self.dir)
        f, _, m, _ = assembly.render_once(self.dir, j, w, p, 0)
        self.assertEqual(m[0]["supplied"], [3, 4])
        self.assertEqual(len(f.axes[0].patches), 2)
        self.assertFalse(
            any(
                isinstance(k, matplotlib.collections.PathCollection)
                for k in f.axes[0].collections
            )
        )

    def test_auto_views(self):
        self.assertEqual(
            adapt.choose_kind(
                dict(
                    kind="auto", files={"data": "x"}, arms=[], time_origin=0, palette={}
                )
            ),
            "survival",
        )
        with self.assertRaises(ValueError):
            adapt.choose_kind(
                dict(
                    kind="auto",
                    files={"image": "x"},
                    roi=[],
                    lanes=[],
                    orientation="",
                    image_size=[],
                )
            )

    def test_invalid_image(self):
        with self.assertRaises(ValueError):
            intent.route(
                dict(design="microscopy", channels=[1, 2], fields=[1], roi=[0, 0, 5, 5])
            )

    def test_scale(self):
        with self.assertRaises(ValueError):
            intent.route(
                dict(
                    design="embedding",
                    goal="expression",
                    roles=dict(group="arm", id="id", x="a", y="b"),
                    features=["G"],
                    unit="count",
                    limits=[3, 0],
                )
            )

    def test_bad_parent(self):
        with self.assertRaises(ValueError):
            panels.frequency(
                None,
                None,
                dict(parent=np.array([3]), count=np.array([4]), sample=["a"]),
                [],
                [],
                self.dir,
            )

    def test_project_conflict(self):
        j = dict(version=2, design="paired", caption="Pair", source="CSV")
        with self.assertRaisesRegex(ValueError, "Conflicting group color"):
            project.validate(dict(version=1, figures={
                "A": dict(j, palette={"a": "red"}), "B": dict(j, palette={"a": "blue"})}))

    def test_authorize_panel(self):
        def spec(**panel):
            return dict(version=1, figures={"A": dict(version=2, panels=[panel])})
        allowed = {("A", "panels.0.ylabel")}
        self.assertEqual(project.revisions(spec(), spec(ylabel="Time"), allowed),
                         {"A": ["panels.0.ylabel"]})
        with self.assertRaises(ValueError):
            project.revisions(spec(), spec(ylabel="Time"), set())
        with self.assertRaises(ValueError):
            project.revisions(spec(), spec(at=5), {("A", "panels.0.at")})

    def test_conflicting_keys(self):
        with self.assertRaises(ValueError):
            assembly.palette(
                dict(
                    roles={},
                    design="independent",
                    goal="spread",
                    palette={"a": "red", "b": "red"},
                ),
                ["a", "b"],
                dict(palette=[]),
                {},
            )
