from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch

from variant_trace.sources.clinvar import digest
from variant_trace.evaluation.legacy.separate_review import evaluate
from variant_trace.datasets.separate import select, STRATA


class SelectionTests(unittest.TestCase):
    def data(self):
        old, new = {}, {}
        index = 0
        labels = {"changed_nonconflict": ("Uncertain significance", "Likely benign"),
                  "new_conflict": ("Uncertain significance", "Conflicting interpretations of pathogenicity"),
                  "stable_pathogenic": ("Pathogenic", "Pathogenic"), "stable_other": ("Likely benign", "Likely benign")}
        for group, count in STRATA:
            for _ in range(count):
                index += 1
                accession = f"TEST-{index}"
                base = {"variation_id": str(index), "allele_id": str(index), "condition_id": "condition",
                        "genes": [f"GENE_{index}"], "locations": [{"Assembly": "test", "start": str(index)}],
                        "submissions": [{"origins": ["germline"]}]}
                a, b = labels[group]
                old[accession] = dict(base, classification=a)
                new[accession] = dict(base, classification=b)
        return old, new

    def test_selection_is_order_independent_and_quotas_are_exact(self):
        old, new = self.data()
        first, audit = select(old, new)
        second, _ = select(dict(reversed(list(old.items()))), dict(reversed(list(new.items()))))
        self.assertEqual(first, second)
        self.assertEqual(len(first), 20)
        self.assertEqual(len({r["variation_id"] for r in first}), 20)
        self.assertTrue(all(count <= 2 for count in audit["selected_genes"].values()))

    def test_failure_does_not_silently_relax_the_protocol(self):
        old, new = self.data()
        old.pop("TEST-1")
        with self.assertRaisesRegex(ValueError, "cannot meet frozen stratum"):
            select(old, new)


class ReviewIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        folder = self.root / "CASE"
        folder.mkdir()
        report = folder / "report.json"
        report.write_text('{"original": true}')
        self.review = {"rcv_accession": "CASE", "report_sha256": digest(report),
                       "scores": {key: 2 for key in ("identity_and_chronology", "change_explanation",
                                  "claim_support_and_citations", "relevance_and_access_limits", "decision_and_uncertainty")}}
        self.summary = {"planned": 20, "completed": 1, "failed": 19,
                        "cases": [{"rcv_accession": "CASE", "status": "completed",
                                   "reference": {"review_need": "no_clear_reason"}}]}

    def audit(self, reports):
        notes = self.root / "reviews.json"
        notes.write_text(json.dumps({"reports": reports}))
        with patch("variant_trace.evaluation.legacy.separate_review.summarize", return_value=self.summary):
            evaluate(self.root, notes, self.root / "published")

    def test_review_must_cover_every_completed_report(self):
        with self.assertRaisesRegex(ValueError, "coverage must match"):
            self.audit([])

    def test_edited_output_invalidates_source_review(self):
        (self.root / "CASE/report.json").write_text('{"edited": true}')
        with self.assertRaisesRegex(ValueError, "review is stale"):
            self.audit([self.review])

    def test_scored_reference_cannot_become_unscored_after_inference(self):
        self.review["scores"]["decision_and_uncertainty"] = None
        with self.assertRaisesRegex(ValueError, "predeclared unresolved"):
            self.audit([self.review])


if __name__ == "__main__":
    unittest.main()
