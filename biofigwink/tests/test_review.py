import sys
from pathlib import Path
import unittest
from tempfile import TemporaryDirectory
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from design_review import sizes, dimensions, paired_collisions, artwork_checks
from prism import table, scheme_command


class ReviewTests(unittest.TestCase):
    def test_aspect(self):
        self.assertEqual(sizes(85,[1.25],[15,5,5,8])[0]["height_mm"],65)
        with self.assertRaises(ValueError):
            sizes(20,[1],[12,9,0,1])

    def test_final_size(self):
        fig = plt.figure(figsize=(4,3))
        fig.add_axes([.2,.2,.5,.5])
        self.assertEqual(dimensions(fig)[0]["width_mm"],50.8)
        plt.close(fig)

    def test_artwork(self):
        fig=plt.figure()
        items=[fig.text(.5,.7,"ABC",color="#233446"),
               fig.text(.5,.8,"Simulated data",color="black")]
        self.assertEqual(artwork_checks(items),
                         {"nonblack_labels":["ABC"],"move_to_caption":["Simulated data"]})
        plt.close(fig)

    def test_pairs(self):
        self.assertEqual(len(paired_collisions([[1,10],[1,20]],(0,30),50,4)),1)

    def test_tsv(self):
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/"pairs.tsv"
            p.write_text("A\tB\n1\t2\n")
            self.assertEqual(table(p)[1],[[1,2]])
            p.write_text("A\tB\n1\tNaN\n")
            with self.assertRaises(ValueError):
                table(p)

    def test_scheme(self):
        self.assertEqual(scheme_command("Pearl"),'ApplyColorScheme "Pearl"')
        with self.assertRaises(ValueError):
            scheme_command('Pearl"\nClose')
