from pathlib import Path
import unittest

from variant_trace.reports.cases import load_records, pmids, submission_diff, verify_record


DIRECTORY = Path(__file__).resolve().parents[1] / "cases/public-five"


class PublicCaseTests(unittest.TestCase):
    def test_all_extractions_reparse_and_match_identity(self):
        old, new = (load_records(DIRECTORY / f"{y}.jsonl") for y in ("2016", "2017"))
        self.assertEqual(len(old), 5)
        self.assertEqual(set(old), set(new))
        for acc in old:
            for row in (old[acc], new[acc]):
                verify_record(DIRECTORY, row)
            self.assertEqual(old[acc]["condition_id"], new[acc]["condition_id"])
            self.assertEqual(old[acc]["variation_id"], new[acc]["variation_id"])

    def test_revised_interpretation_does_not_invent_new_papers(self):
        old, new = (load_records(DIRECTORY / f"{y}.jsonl")["RCV000035995"] for y in ("2016", "2017"))
        self.assertEqual(old["classification"], "Likely pathogenic")
        self.assertEqual(new["classification"], "Pathogenic")
        self.assertEqual(pmids(new) - pmids(old), set())
        changes = submission_diff(old, new)
        self.assertIn("comments", changes[0]["changed_fields"])

    def test_stable_label_can_have_new_submission(self):
        old, new = (load_records(DIRECTORY / f"{y}.jsonl")["RCV000007546"] for y in ("2016", "2017"))
        self.assertEqual(old["classification"], new["classification"])
        self.assertNotEqual(old["review_status"], new["review_status"])
        self.assertIn("added", {s["status"] for s in submission_diff(old, new)})


if __name__ == "__main__":
    unittest.main()
