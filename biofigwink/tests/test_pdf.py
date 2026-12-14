"""Exercise both rejected and accepted PDF font structures."""
import sys
import unittest
from pathlib import Path
from pypdf.generic import DictionaryObject, NameObject, DecodedStreamObject, ArrayObject

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from publication import pdf_fonts


def dictionary(**items):
    result = DictionaryObject()
    for key, val in items.items():
        result[NameObject("/" + key)] = NameObject(val) if isinstance(val, str) else val
    return result


class FontChecks(unittest.TestCase):
    def test_missing_stream(self):
        font = dictionary(Subtype="/Type1", BaseFont="/Helvetica")
        self.assertFalse(pdf_fonts(dictionary(Font=dictionary(F1=font)))[0]["embedded"])

    def test_nested_type3(self):
        child = dictionary(Font=dictionary(F2=dictionary(Subtype="/Type3")))
        form = dictionary(Subtype="/Form", Resources=child)
        result = pdf_fonts(dictionary(XObject=dictionary(chart=form)))
        self.assertEqual(result[0]["type"], "/Type3")
        self.assertFalse(result[0]["embedded"])

    def test_composite_font_stream(self):
        stream = DecodedStreamObject()
        stream.set_data(b"fixture")
        child = dictionary(Subtype="/CIDFontType2", FontDescriptor=dictionary(FontFile2=stream))
        parent = dictionary(Subtype="/Type0", DescendantFonts=ArrayObject([child]))
        self.assertTrue(pdf_fonts(dictionary(Font=dictionary(F1=parent)))[0]["embedded"])

    def test_empty_font_stream(self):
        stream = DecodedStreamObject()
        stream.set_data(b"")
        font = dictionary(Subtype="/TrueType", FontDescriptor=dictionary(FontFile2=stream))
        self.assertFalse(pdf_fonts(dictionary(Font=dictionary(F1=font)))[0]["embedded"])
