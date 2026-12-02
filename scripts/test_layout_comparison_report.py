import os
import subprocess
import sys
import unittest
from pathlib import Path

from layout_comparison_report import percent

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "docs/presentation"))
from build_comparison import architecture, make_slides


class NoAnswersReportingTests(unittest.TestCase):
    def test_report_is_reproducible_across_python_hash_seeds(self):
        root = Path(__file__).resolve().parents[1]
        code = (
            "import hashlib,json,sys;sys.path.insert(0,'scripts');"
            "from layout_comparison_report import render;"
            "from pathlib import Path;"
            "report=json.loads(Path('docs/benchmarks/layout-semantic-v2.json').read_text());"
            "print(hashlib.sha256(render(report).encode()).hexdigest())"
        )
        outputs = [
            subprocess.check_output(
                [sys.executable, "-c", code],
                cwd=root,
                env={**os.environ, "PYTHONHASHSEED": seed, "PYTHONUTF8": "1"},
            )
            for seed in ("1", "2", "3")
        ]
        self.assertEqual(len(set(outputs)), 1)

    def test_precision_is_undefined_without_predictions(self):
        self.assertEqual(percent(None), "not defined")
        self.assertEqual(percent(0), "0.0%")

    def test_deck_does_not_call_abstention_zero_percent_accuracy(self):
        values = {
            "correct_fields": 0,
            "expected_fields": 486,
            "scalar_correct": 0,
            "scalar_expected": 156,
            "correct_ordered_rows": 0,
            "expected_rows": 58,
            "exact_tables": 0,
            "table_count": 14,
            "exact_candidates": 0,
            "statuses": {"timeout": 24},
            "field_precision": None,
            "wrong_fields": 0,
            "extra_fields": 0,
            "wall_seconds_median": 600,
        }
        group = {"baseline": values, "grounded": values}
        slides = make_slides(
            {"summary": {key: group for key in ("originals", "variants", "all")}},
            architecture(),
        )
        art = slides[3][1]
        self.assertIn("No answers", art)
        self.assertIn("precision is undefined", art)
        self.assertNotIn("0.0%", art)


if __name__ == "__main__":
    unittest.main()
