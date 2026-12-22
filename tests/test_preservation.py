import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from variant_trace.evaluation.legacy.citation_repair import verify_baseline


class PreservationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.public = self.root / "cases/record.json"
        self.local = self.root / "output/run/report.json"
        self.archived = self.root / "evaluations/frozen-code/original.py"
        for path in (self.public, self.local, self.archived):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("original bytes\n")
        digest = hashlib.sha256(self.public.read_bytes()).hexdigest()
        self.manifest = self.root / "evaluations/baseline.json"
        self.manifest.write_text(json.dumps({
            "protected_sha256": {"cases/record.json": digest, "output/run/report.json": digest},
            "code_sha256": {"original.py": digest},
        }))
        self.original_manifest = self.manifest.read_bytes()
        root_patch = patch("variant_trace.evaluation.legacy.citation_repair.ROOT", self.root)
        root_patch.start()
        self.addCleanup(root_patch.stop)

    def test_ci_mode_works_without_ignored_outputs_and_preserves_the_manifest(self):
        self.local.unlink()
        self.assertEqual(verify_baseline(self.manifest, include_local_outputs=False), 1)
        self.assertEqual(self.manifest.read_bytes(), self.original_manifest)

    def test_ci_mode_rejects_changed_or_missing_repository_artifacts(self):
        self.public.write_text("changed bytes\n")
        with self.assertRaisesRegex(ValueError, "original artifact changed"):
            verify_baseline(self.manifest, include_local_outputs=False)
        self.public.unlink()
        with self.assertRaises(FileNotFoundError):
            verify_baseline(self.manifest, include_local_outputs=False)

    def test_ci_mode_still_checks_archived_source_code(self):
        self.archived.write_text("changed source\n")
        with self.assertRaisesRegex(ValueError, "archived original code changed"):
            verify_baseline(self.manifest, include_local_outputs=False)

    def test_default_mode_still_requires_unchanged_local_outputs(self):
        self.assertEqual(verify_baseline(self.manifest), 2)
        self.local.write_text("changed local report\n")
        with self.assertRaisesRegex(ValueError, "original artifact changed"):
            verify_baseline(self.manifest)
        self.local.unlink()
        with self.assertRaises(FileNotFoundError):
            verify_baseline(self.manifest)


if __name__ == "__main__":
    unittest.main()
