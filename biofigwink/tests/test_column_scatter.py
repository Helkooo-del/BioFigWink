import sys
import unittest
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from column_scatter import column_scatter


class ColumnTests(unittest.TestCase):
    def test_center(self):
        fig, ax = plt.subplots()
        self.addCleanup(plt.close, fig)
        ax.set(xlim=(0, 4), ylim=(0, 5))
        vals = [1, 3, 2, 2]
        stats = column_scatter(ax, 2, vals, "black")
        self.assertAlmostEqual(stats["sd"], np.sqrt(2/3))
        x, y = ax.collections[-1].get_offsets().T
        np.testing.assert_array_equal(y, vals)
        self.assertEqual(sum(x < 2), 2)
        self.assertEqual(sum(x > 2), 2)
        np.testing.assert_allclose(ax.collections[0].get_segments()[0][:, 0], 2)
        self.assertFalse(len(ax.collections[-1].get_edgecolors()))
        for invalid in ([1], [1, np.nan], [0, 5]):
            with self.assertRaises(ValueError):
                column_scatter(ax, 1, invalid, "black")
