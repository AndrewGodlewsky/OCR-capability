import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import local_eval
from local_eval import grade, verify_fixture


class LocalEvaluationTests(unittest.TestCase):
    def test_null_missing_boolean_and_numeric_semantics(self):
        result = grade({"a": 1.0, "b": None, "c": True}, {"a": 1, "b": "N/A", "c": 1})
        self.assertEqual(result["correct_nonnull"], 1)
        self.assertEqual(result["wrong_or_extra_nonnull"], 2)
        self.assertEqual(result["exact_fields_including_null"], 1)
        self.assertEqual(grade({"a": None}, {})["correct_null"], 0)
        self.assertIsNone(grade({"a": 1}, {})["precision"])

    def test_missing_documents_and_extra_values_stay_in_denominators(self):
        result = grade({"first": {"a": 1}, "second": {"a": 2}}, {"first": {"a": 1}, "extra": 3})
        self.assertEqual(result["expected_nonnull"], 2)
        self.assertEqual(result["missing_nonnull"], 1)
        self.assertEqual(result["precision"], 0.5)
        self.assertEqual(result["nonnull_recovery"], 0.5)

    def test_strings_and_repeated_ordered_rows_are_strict(self):
        truth = {"rows": [{"v": "A"}, {"v": "A"}, {"v": "B"}]}
        result = grade(truth, {"rows": [{"v": "A"}, {"v": "B"}]})
        self.assertEqual(result["tables"]["/rows"]["correct_ordered_rows"], 1)
        self.assertEqual(result["tables"]["/rows"]["expected_rows"], 3)
        self.assertFalse(result["tables"]["/rows"]["exact"])
        self.assertEqual(grade({"a": "A\nB"}, {"a": "A B"})["correct_nonnull"], 0)

    def make_fixture(self, root):
        files = {
            "reference.json": b'{"first":{"a":1}}',
            "schema.json": b"{}",
            "input.pdf": b"%PDF-fixture",
        }
        for name, data in files.items():
            (root / name).write_bytes(data)
        manifest = {
            "id": "shipment-v1",
            "truth": "reference.json",
            "schema": "schema.json",
            "documents": [{"id": "first", "pdf": "input.pdf"}],
            "files": {k: hashlib.sha256(v).hexdigest() for k, v in files.items()},
        }
        data = json.dumps(manifest).encode()
        (root / "manifest.json").write_bytes(data)
        return manifest, hashlib.sha256(data).hexdigest()

    def test_frozen_bytes_and_manifest_are_verified(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _, digest = self.make_fixture(root)
            self.assertEqual(verify_fixture(root, digest)["id"], "shipment-v1")
            (root / "input.pdf").write_bytes(b"changed")
            with self.assertRaises(ValueError):
                verify_fixture(root, digest)
            with self.assertRaises(ValueError):
                verify_fixture(root, "0" * 64)

    def test_manifest_cannot_escape_or_omit_truth_hash(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            manifest, _ = self.make_fixture(root)
            for change in ("escape", "omit"):
                altered = json.loads(json.dumps(manifest))
                if change == "escape":
                    altered["files"]["../outside"] = "0" * 64
                else:
                    del altered["files"]["reference.json"]
                data = json.dumps(altered).encode()
                (root / "manifest.json").write_bytes(data)
                with self.assertRaises(ValueError):
                    verify_fixture(root, hashlib.sha256(data).hexdigest())

    def test_partition_schemas_must_have_frozen_hashes(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            manifest, _ = self.make_fixture(root)
            manifest["documents"][0]["adapted_schemas"] = ["unhashed-part.json"]
            data = json.dumps(manifest).encode()
            (root / "manifest.json").write_bytes(data)
            with self.assertRaises(ValueError):
                verify_fixture(root, hashlib.sha256(data).hexdigest())

    def test_selected_case_uses_its_reference_and_rejects_other_fixture(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            catalog = root / "bench/local"
            catalog.mkdir(parents=True)
            for name, answer in (("shipment-v1", 1), ("shipment-02-v1", 7)):
                fixture = root / name
                fixture.mkdir()
                manifest, _ = self.make_fixture(fixture)
                reference = json.dumps({"first": {"a": answer}}).encode()
                (fixture / "reference.json").write_bytes(reference)
                manifest["id"] = name
                manifest["files"]["reference.json"] = hashlib.sha256(reference).hexdigest()
                data = json.dumps(manifest).encode()
                (fixture / "manifest.json").write_bytes(data)
                (catalog / (name + ".json")).write_text(
                    json.dumps(
                        {
                            "id": name,
                            "fixture_path": name,
                            "manifest_sha256": hashlib.sha256(data).hexdigest(),
                        }
                    )
                )
            predictions = root / "predictions.json"
            predictions.write_text('{"first":{"a":7}}')
            provenance = root / "provenance.json"
            provenance.write_text('{"test":"invented"}')
            argv = [
                "local_eval",
                "score",
                "--case",
                "shipment-02-v1",
                "--predictions",
                str(predictions),
                "--provenance",
                str(provenance),
                "--experiment",
                "test",
                "--schema-profile",
                "field-confidence-partitioned",
                "--out",
                str(root / "result"),
            ]
            with (
                patch.object(local_eval, "ROOT", root),
                patch("sys.argv", argv),
                patch("sys.stdout", io.StringIO()),
            ):
                local_eval.main()
            report = json.loads((root / "result/report.json").read_text())
            self.assertEqual(report["fixture"], "shipment-02-v1")
            self.assertEqual(report["grades"]["proposals"]["overall"]["correct_nonnull"], 1)
            with (
                patch.object(local_eval, "ROOT", root),
                patch(
                    "sys.argv",
                    [
                        "local_eval",
                        "verify",
                        "--case",
                        "shipment-02-v1",
                        "--fixture",
                        str(root / "shipment-v1"),
                    ],
                ),
                self.assertRaises(ValueError),
            ):
                local_eval.main()


if __name__ == "__main__":
    unittest.main()
