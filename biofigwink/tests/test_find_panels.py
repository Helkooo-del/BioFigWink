import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import find_panels as fp

XML = b"""<article xmlns="urn:test"><front><article-meta>
<article-id pub-id-type="pmc">32</article-id></article-meta></front>
<fig id="f-one"><label>Fig 1</label><caption>Single-cell <i>UMAP</i> here</caption></fig>
<fig id="f-two"><label>Fig 2</label><caption>UMAP for T cells</caption></fig>
<fig id="missing"><label>Fig 3</label></fig></article>"""


class LiteratureTests(unittest.TestCase):
    def test_rank_and_scope(self):
        first = {"pmcid": "PMC32", "doi": "10.test/x"}
        results = [first, first, {"pmcid": "../untrusted"}]
        meta = json.dumps({"resultList": {"result": results}}).encode()
        with patch.object(fp, "request", side_effect=[meta, XML]) as request:
            report = fp.search(
                "public example", ["T cells", "UMAP", "umap"], 3, Path("."), True
            )
            self.assertNotIn("UMAP", request.call_args_list[0].args[0])
            self.assertEqual(request.call_count, 2)
        self.assertEqual(len(report["errors"]), 1)
        self.assertEqual([h["label"] for h in report["candidates"]], ["Fig 2", "Fig 1"])
        self.assertTrue(
            all(h["visual_review"] == "pending" for h in report["candidates"])
        )

    def test_identity(self):
        with self.assertRaises(ValueError):
            list(fp.figures(XML, {"pmcid": "PMC33"}, ["umap"]))

    def test_no_fetch_offline(self):
        with TemporaryDirectory() as tmp, patch.object(fp, "urlopen") as net:
            with self.assertRaises(FileNotFoundError):
                fp.search("test", ["one"], 1, Path(tmp), True)
            net.assert_not_called()
