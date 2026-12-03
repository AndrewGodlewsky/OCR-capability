import json
import tempfile
import unittest
from pathlib import Path

from materialize_field_confidence import materialize


class FrozenCorpusTests(unittest.TestCase):
    def test_exact_frozen_bytes_are_materialized_without_regeneration(self):
        root = Path(__file__).resolve().parents[1] / "bench/field-confidence"
        with tempfile.TemporaryDirectory() as temporary:
            out = Path(temporary) / "corpus"
            materialize(root / "fictional-v1.json", root / "fictional-v1-pdfs.zip", out)
            self.assertEqual(
                (out / "manifest.json").read_bytes(),
                (root / "fictional-v1.json").read_bytes(),
            )
            self.assertEqual(len(list(out.glob("*/document.pdf"))), 48)
            with self.assertRaises(FileExistsError):
                materialize(root / "fictional-v1.json", root / "fictional-v1-pdfs.zip", out)

    def test_manifest_cannot_escape_output_directory(self):
        root = Path(__file__).resolve().parents[1] / "bench/field-confidence"
        with tempfile.TemporaryDirectory() as temporary:
            manifest = json.loads((root / "fictional-v1.json").read_text())
            manifest["cases"][0]["file"] = "../escape.pdf"
            path = Path(temporary) / "manifest.json"
            path.write_text(json.dumps(manifest))
            with self.assertRaises(ValueError):
                materialize(path, root / "fictional-v1-pdfs.zip", Path(temporary) / "out")


if __name__ == "__main__":
    unittest.main()
