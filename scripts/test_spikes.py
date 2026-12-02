"""Repository orchestration checks; no application dependencies or model downloads."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import spikes


class SpikeCommandsTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def register(self, name="baseline", status="implemented"):
        folder = self.root / "spikes" / name
        folder.mkdir(parents=True)
        for filename in ("README.md", "pyproject.toml", "uv.lock", "Dockerfile"):
            (folder / filename).touch()
        manifest = {
            "id": name,
            "status": status,
            "description": "Fictional test project",
            "commands": {key: [sys.executable, "-V"] for key in spikes.REQUIRED_COMMANDS}
            if status == "implemented"
            else {},
        }
        (folder / "spike.json").write_text(json.dumps(manifest))
        return folder, manifest

    def test_matrix_contains_only_implemented_spikes(self):
        self.register()
        self.register("alternative")
        self.register("future", "planned")
        records = spikes.load_spikes(self.root)
        self.assertEqual(
            spikes.matrix(records), {"include": [{"id": "alternative"}, {"id": "baseline"}]}
        )
        self.assertEqual(set(records), {"baseline", "alternative", "future"})

    def test_planned_and_unknown_actions_do_not_run(self):
        _, future = self.register("future", "planned")
        _, baseline = self.register()
        with patch("scripts.spikes.subprocess.run") as child:
            for record, action in ((future, "test"), (baseline, "missing")):
                with self.assertRaises(ValueError):
                    spikes.run(record, action, self.root)
            child.assert_not_called()

    def test_child_uses_repository_cwd_literal_arguments_and_exit_code(self):
        _, record = self.register()
        literal = "$(not-a-command); spaces & characters"
        record["commands"]["test"] = [
            sys.executable,
            "-c",
            "import pathlib,sys;pathlib.Path('result.txt').write_text(sys.argv[1]);sys.exit(7)",
            literal,
        ]
        self.assertEqual(spikes.run(record, "test", self.root), 7)
        self.assertEqual((self.root / "result.txt").read_text(), literal)

    def test_malformed_manifest_and_missing_project_fail_closed(self):
        folder, record = self.register()
        for value in ("shell command", [], ["python", 1]):
            record["commands"]["test"] = value
            (folder / "spike.json").write_text(json.dumps(record))
            with self.assertRaises(ValueError):
                spikes.load_spikes(self.root)
        record["commands"]["test"] = ["python", "-V"]
        (folder / "spike.json").write_text(json.dumps(record))
        (folder / "uv.lock").unlink()
        with self.assertRaises(ValueError):
            spikes.load_spikes(self.root)

    def test_cli_unknown_spike_is_failure(self):
        result = subprocess.run(
            [sys.executable, str(Path(spikes.__file__)), "run", "unknown-spike", "test"],
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
