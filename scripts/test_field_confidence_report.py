import unittest

from field_confidence_report import require_complete, row


class ReportTests(unittest.TestCase):
    def test_missing_results_cannot_be_presented_as_complete(self):
        with self.assertRaises(ValueError):
            require_complete({"complete": False, "cases": []}, 34)

    def test_no_predictions_have_undefined_precision(self):
        output = row(
            "none",
            {
                "correct_fields": 0,
                "expected_fields": 5,
                "returned_fields": 0,
                "correct_ordered_rows": 0,
                "expected_rows": 2,
                "exact_tables": 0,
                "tables": 1,
                "exact_documents": 0,
                "documents": 1,
            },
        )
        self.assertIn("undefined", output)


if __name__ == "__main__":
    unittest.main()
