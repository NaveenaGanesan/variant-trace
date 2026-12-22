import json
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock

try:
    import pydantic
    if not hasattr(pydantic.BaseModel, "model_validate"):
        raise ImportError("Pydantic 2 required")
    from variant_trace.agent.investigation import EvidenceStore, Investigation, canonicalize_report, clean_abstract, recover_case, resolve_pointer, validate_report
except ImportError:
    EvidenceStore = None


DIRECTORY = Path(__file__).resolve().parents[1] / "cases/public-five"


@unittest.skipIf(EvidenceStore is None, "Install .[agent] to run investigation checks")
class InvestigationTests(unittest.TestCase):
    def setUp(self):
        # Citation-free case allows offline tests without depending on the literature cache.
        self.store = EvidenceStore(DIRECTORY, "RCV000031323")
        self.store.get_record("old")
        self.store.get_record("new")

    def report(self):
        claim = {"text": "Example claim for structural validation only.",
                 "citations": [{"source_id": "old", "pointer": "/classification"}]}
        return Investigation.model_validate({"rcv_accession": "RCV000031323",
            "previous_classification": "Uncertain significance", "later_classification": "Likely benign",
            "previous_assessment": [claim], "evidence_changes": [claim],
            "conflicting_or_weakening_evidence": [claim], "uncertainties": [claim],
            "recommendation": "insufficient evidence", "rationale": [claim], "paper_assessments": []})

    def test_sources_exclude_written_review_notes(self):
        encoded = json.dumps(self.store.sources)
        self.assertNotIn("review_notes", encoded)
        self.assertNotIn('"recommendation"', encoded)
        self.assertNotIn('"rationale"', encoded)

    def test_arbitrary_sources_and_snapshot_paths_rejected(self):
        with self.assertRaises(ValueError):
            self.store.get_paper("999999")
        with self.assertRaises(ValueError):
            self.store.get_record("../../.env.local")

    def test_valid_citations_and_wrong_label_rejection(self):
        report = self.report()
        self.assertEqual(validate_report(report, self.store)["status"], "passed")
        report.later_classification = "Pathogenic"
        with self.assertRaisesRegex(ValueError, "labels disagree"):
            validate_report(report, self.store)

    def test_fabricated_and_unretrieved_citations_rejected(self):
        report = self.report()
        report.previous_assessment[0].citations[0].pointer = "/imaginary_finding"
        with self.assertRaisesRegex(ValueError, "invalid citation"):
            validate_report(report, self.store)
        report = self.report()
        report.previous_assessment[0].citations[0].source_id = "PMID:123"
        with self.assertRaisesRegex(ValueError, "not retrieved"):
            validate_report(report, self.store)

    def test_papers_cannot_be_assessed_without_retrieval(self):
        self.store.allowed_pmids = {"123"}
        report = self.report()
        report.paper_assessments = []
        with self.assertRaisesRegex(ValueError, "every listed citation"):
            validate_report(report, self.store)

    def test_json_pointer_escaping_and_invalid_indices(self):
        self.assertEqual(resolve_pointer({"a/b": {"~": [3]}}, "/a~1b/~0/0"), 3)
        for pointer in ("/items/-1", "/items/01", "/bad~2key"):
            with self.assertRaises((ValueError, KeyError)):
                resolve_pointer({"items": [1, 2]}, pointer)

    def test_tool_envelope_prefix_normalization_preserves_claims(self):
        original = self.report()
        original.previous_assessment[0].citations[0].pointer = "/data/classification"
        normalized, changes = canonicalize_report(original, self.store)
        self.assertEqual(original.previous_assessment[0].citations[0].pointer, "/data/classification")
        self.assertEqual(normalized.previous_assessment[0].text, original.previous_assessment[0].text)
        self.assertEqual(normalized.previous_assessment[0].citations[0].pointer, "/classification")
        self.assertTrue(changes)
        self.assertEqual(validate_report(normalized, self.store)["status"], "passed")

    def test_unresolved_turn_is_not_resubmitted(self):
        client = MagicMock()
        client.beta.agents.sessions.turns.retrieve.return_value = SimpleNamespace(status="in_progress")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "run.json").write_text(json.dumps({"session_id": "session-test", "turn_id": "turn-test"}))
            with self.assertRaisesRegex(ValueError, "no task was resubmitted"):
                recover_case(client, DIRECTORY, root)
        client.beta.agents.sessions.create.assert_not_called()

    def test_repair_cannot_silently_promote_a_frozen_old_failure(self):
        client = MagicMock()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "run.json").write_text(json.dumps({"session_id": "session-test", "turn_id": "turn-test",
                                                       "implementation_sha256": "old-code-hash"}))
            with self.assertRaisesRegex(ValueError, "implementation changed"):
                recover_case(client, DIRECTORY, root)
        client.beta.agents.sessions.turns.retrieve.assert_not_called()

    def test_abstract_cleaning_preserves_literal_less_than_and_following_text(self):
        markup = '<h4>Results</h4>Genes accounted for <5% of cases. Another finding.<h4>Conclusion</h4>Preserved.'
        self.assertEqual(clean_abstract(markup), 'Results Genes accounted for <5% of cases. Another finding. Conclusion Preserved.')
        self.assertEqual(clean_abstract('A &lt; 5% &amp; B &gt; 1%'), 'A < 5% & B > 1%')


if __name__ == "__main__":
    unittest.main()
