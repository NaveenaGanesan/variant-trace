import tempfile
from pathlib import Path
import unittest

from variant_trace.comparison import compare, read_snapshot


def record(condition="MedGen:test", classification="Uncertain significance", **updates):
    return dict(variation_id="1", condition_id=condition,
                classification=classification, review_status="single submitter",
                rcv_accession="RCV-test", source_url="https://example.org", **updates)


class ComparisonTests(unittest.TestCase):
    def test_condition_change_is_not_a_reclassification(self):
        old = {("1", "A"): record(condition="A")}
        new = {("1", "B"): record(condition="B", classification="Pathogenic")}
        self.assertEqual([r["status"] for r in compare(old, new)], ["removed", "added"])

    def test_changed_and_unchanged_controls(self):
        old = {("1", "A"): record(condition="A")}
        new = {("1", "A"): record(condition="A", classification="Likely benign")}
        result = compare(old, new)[0]
        self.assertEqual(result["status"], "classification_changed")
        self.assertEqual(result["recommendation"], "insufficient evidence")
        self.assertEqual(compare(old, old)[0]["status"], "unchanged")

    def test_replaced_rcv_requires_identity_review(self):
        old_row = record()
        new_row = dict(old_row, rcv_accession="different", classification="Pathogenic")
        key = ("1", "MedGen:test")
        self.assertEqual(compare({key: old_row}, {key: new_row})[0]["status"],
                         "record_identity_changed")

    def test_duplicate_and_missing_values_rejected(self):
        header = "variation_id\tcondition_id\tclassification\treview_status\trcv_accession\tsource_url\n"
        row = "1\tA\tUncertain significance\tsingle submitter\tRCV-test\thttps://example.org\n"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input.tsv"
            for content in (header + row + row, header + row.replace("\tA\t", "\t\t"), "bad\n"):
                path.write_text(content)
                with self.assertRaises(ValueError):
                    read_snapshot(path)


if __name__ == "__main__":
    unittest.main()
