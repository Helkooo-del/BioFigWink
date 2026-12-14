import sys
import unittest
from pathlib import Path
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from readout import check
from decide import decide


class Readout(unittest.TestCase):
    def setUp(self):
        self.fig, self.ax = plt.subplots()
        self.addCleanup(plt.close, self.fig)

    def test_white(self):
        a = self.ax.scatter([1],[1],edgecolors="white")
        with self.assertRaisesRegex(ValueError, "white scatter"):
            check(self.fig, strict=False)
        a.set_linewidth(0)
        self.assertTrue(check(self.fig))
        self.ax.plot([2],[3],"o",mec="#ffffff")
        with self.assertRaisesRegex(ValueError, "white marker"):
            check(self.fig, strict=False)

    def test_key(self):
        self.ax.plot([1,2],label="A")
        with self.assertRaisesRegex(ValueError, "legend"):
            check(self.fig, groups=["A"])
        self.ax.legend()
        with self.assertRaisesRegex(ValueError, "reading key"):
            check(self.fig, required=["Time (h)"])
        self.ax.set_xlabel("Time (h)")
        self.assertTrue(check(self.fig, groups=["A"],required=["Time (h)"]))

    def test_block(self):
        for i in range(6):
            self.ax.text(i,1,str(i))
        with self.assertRaisesRegex(ValueError, "numeric"):
            check(self.fig)
        self.assertTrue(check(self.fig,allow_table=True))

    def test_lines(self):
        self.ax.plot([1,2],"o-")
        self.assertTrue(check(self.fig))
        with self.assertRaisesRegex(ValueError,"connected"):
            check(self.fig, independent_axes=[self.ax])
        self.ax.clear()
        self.ax.stem([1,2])
        with self.assertRaisesRegex(ValueError,"stem"):
            check(self.fig)

    def test_rules(self):
        self.assertIn("零线",decide("paired","change")["readout"][0]["visible"])
        self.assertIn("10774144",decide("markers")["readout"][0]["example"]["url"])
