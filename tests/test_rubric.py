import json
from pathlib import Path
import unittest
import tempfile

try:
    import pydantic
    if not hasattr(pydantic.BaseModel, "model_validate"):
        raise ImportError("Pydantic 2 required")
    from variant_trace.agent.investigation import EvidenceStore, RubricInvestigation, CurrentInvestigation, parse_report, validate_report
    from variant_trace.evaluation.legacy.rubric_suite import prepare
    from variant_trace.evaluation.legacy.rubric_review import disposition
except ImportError:
    EvidenceStore = None

DIRECTORY = Path(__file__).resolve().parents[1] / "cases/public-five"


@unittest.skipIf(EvidenceStore is None, "Install .[agent] for rubric checks")
class RubricTests(unittest.TestCase):
    def setUp(self):
        self.store = EvidenceStore(DIRECTORY, "RCV000031323")
        self.store.get_record("old")
        self.store.get_record("new")

    def report(self):
        claim = {"text": "Structural test claim, not clinical appraisal.",
                 "citations": [{"source_id": "new", "pointer": "/submissions/0/comments"}]}
        return RubricInvestigation.model_validate({
            "rubric_version": "1.0", "rcv_accession": self.store.accession,
            "previous_classification": self.store.records["old"]["classification"],
            "later_classification": self.store.records["new"]["classification"],
            "previous_assessment": [claim], "evidence_changes": [claim],
            "conflicting_or_weakening_evidence": [claim], "uncertainties": [claim],
            "review_need": "cannot_determine", "review_need_rationale": [claim],
            "evidence_coverage": "important_gaps_remain", "coverage_rationale": [claim],
            "change_alert": True, "change_alert_reason": [claim],
            "missing_evidence": [{"item": "Submitter rationale", "effect": "blocks_review_decision",
                                  "next_action": "Request source rationale", "citations": claim["citations"]}],
            "paper_assessments": []})

    def test_cannot_determine_requires_an_identified_blocking_gap(self):
        report = self.report()
        self.assertEqual(validate_report(report, self.store)["status"], "passed")
        report.missing_evidence[0].effect = "limits_appraisal_not_triage"
        with self.assertRaisesRegex(ValueError, "blocking-gap"):
            validate_report(report, self.store)

    def test_gap_does_not_automatically_prevent_a_review_decision(self):
        report = self.report()
        report.review_need = "review_warranted"
        report.missing_evidence[0].effect = "limits_appraisal_not_triage"
        self.assertEqual(validate_report(report, self.store)["status"], "passed")
        report.review_need = "no_clear_reason"
        self.assertEqual(validate_report(report, self.store)["status"], "passed")

    def test_coverage_and_change_alert_contradictions_rejected(self):
        report = self.report()
        report.change_alert = False
        with self.assertRaisesRegex(ValueError, "change alert"):
            validate_report(report, self.store)
        report = self.report()
        report.evidence_coverage = "adequate_for_source_appraisal"
        with self.assertRaisesRegex(ValueError, "coverage"):
            validate_report(report, self.store)

    def test_missing_evidence_citations_are_validated(self):
        report = self.report()
        report.missing_evidence[0].citations[0].pointer = "/invented_rationale"
        with self.assertRaisesRegex(ValueError, "invalid citation"):
            validate_report(report, self.store)

    def test_schema_dispatch_and_unknown_versions(self):
        report = self.report()
        self.assertEqual(parse_report(report.model_dump_json()), report)
        raw = report.model_dump()
        raw["rubric_version"] = "unsupported"
        with self.assertRaises(ValueError):
            parse_report(json.dumps(raw))

    def test_policy_1_1_preserves_older_reports_and_uses_a_distinct_version(self):
        old = self.report()
        current = old.model_dump()
        current['rubric_version'] = '1.1'
        parsed = parse_report(json.dumps(current))
        self.assertIsInstance(parsed, CurrentInvestigation)
        self.assertEqual(parsed.review_need, old.review_need)
        self.assertEqual(parse_report(old.model_dump_json()).rubric_version, '1.0')

    def test_resume_cannot_mix_experimental_settings(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "frozen.json").write_text(json.dumps({"config": {"model": "original"}}))
            with self.assertRaisesRegex(ValueError, "configuration changed"):
                prepare(root, {"model": "different"})

    def test_score_profile_is_not_averaged_past_a_material_failure(self):
        fields = ("identity_and_chronology", "change_explanation", "claim_support_and_citations",
                  "relevance_and_access_limits", "decision_and_uncertainty")
        scores = {field: 2 for field in fields}
        self.assertEqual(disposition(scores), "meets_rubric")
        scores["claim_support_and_citations"] = 0
        self.assertEqual(disposition(scores), "material_failure")
        scores["claim_support_and_citations"] = 1
        self.assertEqual(disposition(scores), "needs_correction")
        scores["claim_support_and_citations"] = True
        with self.assertRaises(ValueError):
            disposition(scores)


if __name__ == "__main__":
    unittest.main()
