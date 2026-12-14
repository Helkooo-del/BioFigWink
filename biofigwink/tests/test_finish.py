import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import matplotlib.pyplot as plt
import matplotlib as mpl

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from finish import measure
from readout import check, result_text


class FinishTests(unittest.TestCase):
    def test_numeric_subtitles(self):
        for text in ("Mean gain 0.37 g/day", "平均日增重 0.37 g/day", "Median: −1", "Diet 2\nMean gain 1.03 g/day"):
            self.assertTrue(result_text(text), text)
        for text in ("Mean UMI", "CD79A", "Mean IL-2", "Diet 1", "140 mM", "CD8+ 23%", "0.5 h"):
            self.assertFalse(result_text(text), text)

    def test_export_gate(self):
        fig, ax = plt.subplots()
        self.addCleanup(plt.close, fig)
        ax.set_ylabel("Mean gain (g/day)")
        ax.text(.1, .1, "CD8+ 23%")
        for item in (ax.set_title("Mean gain 0.37"), fig.text(.2, .2, "Slope 2"), ax.text(.2, .4, "Median 6")):
            for t in [*fig.texts, ax.title, *ax.texts]:
                if result_text(t.get_text()):
                    t.set_visible(t is item)
            with self.assertRaisesRegex(ValueError, "numeric result"):
                check(fig, strict=False)
            check(fig, allow_table=True)
        item.set_visible(False)
        check(fig)

    def test_physical_size(self):
        with TemporaryDirectory() as tmp, mpl.rc_context({"svg.fonttype": "none"}):
            fig = plt.figure(figsize=(4, 2))
            self.addCleanup(plt.close, fig)
            fig.text(.5, .5, "Mean gain 0.37 g/day", size=8)
            file = Path(tmp) / "proof.svg"
            fig.savefig(file)
            self.assertEqual(measure(file, 50.8)["text_pt"], {4: 1})
            self.assertEqual(measure(file)["result_annotations"], ["Mean gain 0.37 g/day"])
