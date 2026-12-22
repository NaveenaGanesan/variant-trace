import csv
from pathlib import Path
import tempfile
import unittest

try:
    import pydantic
    if not hasattr(pydantic.BaseModel, "model_validate"):
        raise ImportError("Pydantic 2 required")
    from variant_trace.reports.review import claim_hash, read_annotations
    from variant_trace.agent.investigation import Claim
except ImportError:
    Claim = None


@unittest.skipIf(Claim is None, "Install .[agent] to run evaluation checks")
class EvaluationTests(unittest.TestCase):
    def test_review_binding_changes_when_claim_or_citation_changes(self):
        claim = Claim(text="A source claim.", citations=[{"source_id": "old", "pointer": "/classification"}])
        original = claim_hash(claim)
        claim.text = "A different claim."
        self.assertNotEqual(original, claim_hash(claim))
        claim.text = "A source claim."
        claim.citations[0].source_id = "new"
        self.assertNotEqual(original, claim_hash(claim))

    def test_duplicate_and_unbound_reviews_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "reviews.tsv"
            header = "claim_id\tverdict\treason\taction\tclaim_sha256\n"
            row = "example\tsupported\tChecked source.\tNone.\tabc\n"
            path.write_text(header + row * 2)
            with self.assertRaisesRegex(ValueError, "duplicate"):
                read_annotations(path)
            path.write_text(header + "example\tsupported\tChecked.\tNone.\t\n")
            with self.assertRaisesRegex(ValueError, "pinned"):
                read_annotations(path)


if __name__ == "__main__":
    unittest.main()
