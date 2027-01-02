"""Cross-study invariants. No acquisition names, style filenames or held-out questions."""

import os, sys, unittest, tempfile
from pathlib import Path
from unittest.mock import patch
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import studio, study_contract, source_check, native_bridge, library_views, printproof, panel_evidence


class Intent(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(plt.close, "all")
        self.path = Path(tmp.name)
        self.file = self.path / "unnamed.csv"
        self.data = pd.DataFrame(
            {
                "unit": ["001", "002", "003", "004", "005", "006"],
                "arm": ["z", "a"] * 3,
                "readout": [2, 4, 9, 2, 8, 5],
            }
        )
        self.data.to_csv(self.file, index=False)
        self.map = {"group": "arm", "y": "readout", "id": "unit", "unit": "µm"}

    def spec(self, prompt, roles=None, **changes):
        return studio.plan(
            dict(
                files={"table": self.file.name},
                source="Local instrument",
                prompt=prompt,
                data=roles or self.map,
                **changes,
            ),
            self.path,
        )

    def test_scope(self):
        for msg in [
            "要均值和标准差，别画中位数",
            "只看平均值和标准差，不需要中位数",
            "不要中位数，展示均值及SD",
            "Mean ± SD without median",
            "Show mean and sample SD, not the median",
        ]:
            a = self.spec(msg, comparison="中位数和四分位距")
            self.assertEqual((a["family"], a["view"]), ("column", "mean_sd"))
            self.assertIn("median", a["constraints"]["conflicts"])
        self.assertEqual(
            self.spec("只需要中位数和全距，不用箱线图。")["view"], "median_range"
        )
        self.assertEqual(
            self.spec("Range and median without mean")["view"], "median_range"
        )
        self.assertEqual(
            self.spec("Please draw quartiles and outliers")["view"], "quartiles"
        )

    def test_uncertainty(self):
        for q in [
            "Mean and standard error",
            "均值和标准误",
            "均值，不用标准差",
            "Mean with 95% confidence interval",
        ]:
            with self.assertRaises(ValueError):
                self.spec(q)

    def test_no_guess(self):
        for facts in [{"technical_replicates": True}, {"independent": False}]:
            with self.assertRaises(ValueError):
                self.spec("group means and SD", facts=facts)
        with self.assertRaises(ValueError):
            self.spec("Median and range", colors={"z": "#001122"})

    def test_names_order_and_format(self):
        a = self.spec("Mean and SD")
        labels = {"arm": "exposure", "readout": "v", "unit": "u"}
        self.file = self.path / "other.tsv"
        self.data.sample(frac=1, random_state=91).rename(columns=labels).to_csv(
            self.file, index=False, sep="\t"
        )
        b = self.spec("各组均值 ± 标准差", dict(self.map, fields=labels))
        self.assertEqual(a["groups"], b["groups"])
        self.assertEqual(a["_v4"]["palette"], b["_v4"]["palette"])
        self.assertEqual(b["view"], a["view"])
        self.assertTrue(
            all(len(k) == 3 for k in study_contract.read(self.file, b["data"]).unit)
        )

    def test_long_pair(self):
        z = pd.DataFrame(
            {
                "key": ["01", "02", "03"] * 2,
                "t": ["init"] * 3 + ["end"] * 3,
                "y": [5, 9, 4, 2, 8, 7],
            }
        )
        z.iloc[::-1].to_csv(self.file, index=False)
        roles = dict(
            id="key", group="t", y="y", unit="mg", paired_levels=["init", "end"]
        )
        a = self.spec("Matched before and after", roles)
        self.assertEqual(a["view"], "slope")
        d = study_contract.read(self.file, a["data"])
        self.assertEqual((d.end - d.init).tolist(), [-3, -1, 3])
        z.iloc[1:].to_csv(self.file, index=False)
        with self.assertRaises(ValueError):
            self.spec("配对改变", roles)

    def test_new_source_series(self):
        t = self.data
        z = pd.concat(
            [t.assign(hours=h, readout=t.readout * (1 + h)) for h in (0, 4, 12)],
            ignore_index=True,
        )
        z.to_csv(self.file, index=False)
        o = dict(self.map, x="hours", visits=[0, 4, 9, 12])
        a = self.spec("By group, mean and SD over time.", o)
        self.assertEqual(a["view"], "mean")
        self.assertEqual(a["groups"], ["a", "z"])
        pooled = self.spec("Pooled mean and SD over time.", o)
        self.assertEqual(pooled["groups"], [])
        self.assertEqual(
            self.spec("Individual trajectories over time", o)["view"], "individual"
        )
        paths = {"table": self.file}
        fig, m = library_views.draw(paths, a, 112)
        m["print"] = printproof.proof(fig, a)
        source_check.artists(fig, a, m, paths)
        self.assertEqual(m["series"][0]["observed"], [3, 3, 0, 3])
        vals = fig.axes[0].containers[0].lines[0]
        self.assertTrue(np.isnan(vals.get_ydata()[2]))
        vals.set_ydata([1, 2, 3, 4])
        with self.assertRaises(ValueError):
            source_check.artists(fig, a, m, paths)
        z.loc[0, "arm"] = "unplanned"
        z.to_csv(self.file, index=False)
        with self.assertRaises(ValueError):
            self.spec("Group mean trajectories over time", o)

    def test_native_selection(self):
        self.assertEqual(len(native_bridge.VIEWS), 24)
        self.assertEqual(self.spec("每组均值和标准差", backend="R")["backend"], "r")
        with self.assertRaises(ValueError):
            self.spec("Show quartiles and outliers", backend="R")
        with patch.dict(os.environ, {"BFW_RSCRIPT": str(self.path / "absent")}):
            with self.assertRaises(ValueError):
                native_bridge.invoke(None, None, None)

    def test_palette_respects_author(self):
        spec = self.spec("Mean and SD", colors={"a": "#631234", "z": "#56787A"})
        self.assertEqual(spec["_v4"]["palette"], ["#631234", "#56787A"])
        self.assertNotIn("palette", spec["_v4"]["transferred"])
        for key in sorted(native_bridge.VIEWS):
            self.assertTrue(
                panel_evidence.recommend(key, width_mm=85, groups=3, n=5).get(
                    "sources"
                ),
                key,
            )

    def test_direction_and_unknown_subject(self):
        r = pd.DataFrame(
            dict(
                id=["a", "b", "c"],
                score=[0.1, 0.65, 0.62],
                y=[0, 0, 1],
                group=["L", "R", "R"],
            )
        )
        r.to_csv(self.file, index=False)
        with self.assertRaises(ValueError):
            self.spec("ROC curve", dict(positive=3))
        with self.assertRaises(ValueError):
            self.spec("ROC curve", dict(direction="unknown"))
        self.assertEqual(
            self.spec("ROC curve", dict(direction="lower"))["family"], "roc"
        )

    def test_marker_units(self):
        self.data.assign(zero=[0, 0, 0, 1.5, 3, 1], a=range(6), b=range(6)).to_csv(
            self.file, index=False
        )
        o = dict(
            id="unit",
            x="a",
            y="b",
            group="arm",
            features=["zero"],
            layer="umi",
            ylabel="UMI count",
        )
        with self.assertRaises(ValueError):
            self.spec("marker mean and detection fraction", o)
        o.update(layer="ln1p_cp10k", ylabel="ln(1 + CP10k)")
        self.assertEqual(
            self.spec("marker mean and detection fraction", o)["view"], "dots"
        )

    def test_wrong_direction_and_denominator(self):
        job = dict(family="paired", view="slope", data=dict(x="x", y="y", id="sample"))
        data = pd.DataFrame(dict(sample=["a"], x=[2], y=[8]))
        with self.assertRaises(ValueError):
            source_check.native(
                job, data, dict(records=[dict(id="a", x=2, y=8, delta=-6)])
            )
        job = dict(family="composition", view="share", data=dict(group="arm"))
        with self.assertRaises(ValueError):
            source_check.native(
                job,
                self.data,
                dict(
                    records=[
                        dict(group=x, n=3, donor="All", total=3, y=100)
                        for x in ("a", "z")
                    ]
                ),
            )


if __name__ == "__main__":
    unittest.main()
