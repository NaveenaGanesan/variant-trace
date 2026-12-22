"""Regression checks for the package move and unchanged model contract."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib
import unittest

from variant_trace.agent.investigation import CurrentInvestigation, INSTRUCTIONS


ROOT = Path(__file__).resolve().parents[1]


class PackageTests(unittest.TestCase):
    def test_console_commands_work_outside_the_checkout(self):
        project = tomllib.loads((ROOT / "pyproject.toml").read_text())
        commands = project["project"]["scripts"]
        self.assertEqual(len(commands), 16)
        with tempfile.TemporaryDirectory() as directory:
            for command in commands:
                with self.subTest(command=command):
                    launcher = Path(sys.executable).parent / command
                    if sys.platform == "win32":
                        launcher = launcher.with_suffix(".exe")
                    result = subprocess.run(
                        [str(launcher), "--help"], cwd=directory,
                        text=True, capture_output=True, timeout=10,
                    )
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    self.assertIn("usage:", result.stdout.lower())

    def test_package_move_preserves_the_activated_prompt_and_schema(self):
        activation = json.loads((ROOT / "evaluations/policy-v1.1/activation.json").read_text())
        schema = json.dumps(CurrentInvestigation.model_json_schema(), sort_keys=True)
        self.assertEqual(hashlib.sha256(INSTRUCTIONS.encode()).hexdigest(), activation["prompt_sha256"])
        self.assertEqual(hashlib.sha256(schema.encode()).hexdigest(), activation["schema_sha256"])


if __name__ == "__main__":
    unittest.main()
