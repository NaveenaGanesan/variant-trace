import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from variant_trace.sources.citations import citation_inventory
from variant_trace.reports.cases import pmids
from variant_trace.sources.literature import retrieve
from variant_trace.sources.clinvar import digest

try:
    from variant_trace.agent.investigation import EvidenceStore, Investigation, resolve_pointer, validate_report
except ImportError:
    EvidenceStore = None

ROOT = Path(__file__).resolve().parents[1]


class InventoryTests(unittest.TestCase):
    def test_lists_links_and_duplicates_preserve_exact_locations(self):
        record = {"variant_pmids": ["123"], "submissions": [{"pmids": ["123"],
                  "comments": ["PMIDs: 123, 456; 789. PMID: 123."],
                  "descriptions": ["See https://pubmed.ncbi.nlm.nih.gov/456/ and "
                                   "http://www.ncbi.nlm.nih.gov/pubmed/999."]}]}
        original = copy.deepcopy(record)
        inventory = citation_inventory(record)
        self.assertEqual(pmids(record), {"123", "456", "789", "999"})
        first = inventory[0]
        self.assertEqual(len(first["mentions"]), 4)
        if EvidenceStore is not None:
            for row in inventory:
                for mention in row["mentions"]:
                    value = resolve_pointer(record, mention["pointer"])
                    if mention["kind"] != "structured":
                        value = value[mention["start"]:mention["end"]]
                    self.assertEqual(value, row["pmid"])
        self.assertEqual(record, original)

    def test_explicit_lists_accept_conjunctions_and_sentence_punctuation(self):
        record = {"comments": ["PMIDs: 123, 456, and 789. PMID 999 and 1001."]}
        self.assertEqual(pmids(record), {"123", "456", "789", "999", "1001"})

    def test_unmarked_numbers_and_malformed_identifiers_do_not_authorize_retrieval(self):
        texts = ["Terui 2013; c.1667+1G>T; 0.13%; n=12345678; SCV000012345",
                 "https://example.org/12345; https://pubmed.ncbi.nlm.nih.gov.evil/12345/",
                 "PMID: 0; PMID: 00123; PMID: 1234567890; PMID: 123abc; PMID: 123.4; PMID: 123-456"]
        self.assertEqual(citation_inventory({"submissions": [{"comments": texts}]}), [])
        with self.assertRaisesRegex(ValueError, "invalid structured"):
            citation_inventory({"variant_pmids": ["12345."]})

    def test_bibliography_and_inventory_use_the_same_union(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            record = {"rcv_accession": "SYNTHETIC", "variant_pmids": ["123"],
                      "submissions": [{"pmids": [], "comments": ["PMID: 456"]}]}
            for year in [2016, 2017]:
                (root / f"{year}.jsonl").write_text(json.dumps(record) + "\n")
            old_metadata = root / "literature.json"
            old_metadata.write_text("historical metadata retained")
            response = {"resultList": {"result": [{"id": p, "source": "MED"} for p in ["123", "456"]]}}
            with patch("variant_trace.sources.literature.urllib.request.urlopen", return_value=io.BytesIO(json.dumps(response).encode())) as api:
                count = retrieve(root, root / "cache", root / "cache/literature.json")
            self.assertEqual(count, 2)
            self.assertIn("EXT_ID%3A456", api.call_args.args[0])
            self.assertEqual(old_metadata.read_text(), "historical metadata retained")
            result = json.loads((root / "cache/literature.json").read_text())
            self.assertEqual({p["pmid"] for p in result["papers"]}, {"123", "456"})


@unittest.skipIf(EvidenceStore is None, "Install .[agent] for integration checks")
class RetrievalContractTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = EvidenceStore(ROOT / "cases/separate-twenty", "RCV000122796", cache=Path(self.temp.name))
        self.store.get_record("old")
        self.store.get_record("new")

    def paper_response(self, pmid="24728327"):
        return io.BytesIO(json.dumps({"resultList": {"result": [{"id": pmid, "source": "MED",
                            "title": "Synthetic retrieval response; no scientific claims", "abstractText": ""}]}}).encode())

    def report(self):
        claim = {"text": "Structural fixture only.", "citations": [{"source_id": "old", "pointer": "/classification"}]}
        return Investigation.model_validate({"rcv_accession": self.store.accession,
            "previous_classification": self.store.records["old"]["classification"],
            "later_classification": self.store.records["new"]["classification"],
            **{key: [claim] for key in ["previous_assessment", "evidence_changes", "conflicting_or_weakening_evidence", "uncertainties", "rationale"]},
            "recommendation": "insufficient evidence", "paper_assessments": [{"pmid": "24728327", "relevance": "unclear",
                "assessment": {"text": "Metadata-only plumbing fixture.", "citations": [{"source_id": "PMID:24728327", "pointer": "/access_level"}]}}]})

    def test_narrative_id_can_be_discovered_retrieved_and_validated(self):
        envelope = json.loads(self.store.get_record("old"))
        self.assertEqual({r["pmid"] for r in envelope["citation_inventory"]}, {"24728327"})
        with patch("variant_trace.agent.investigation.urllib.request.urlopen", return_value=self.paper_response()) as api:
            result = json.loads(self.store.get_paper("24728327"))["data"]
            self.store.get_paper("24728327")
        self.assertEqual(api.call_count, 1)
        self.assertEqual(result["access_level"], "metadata_only")
        self.assertFalse(result["full_text_read"])
        self.assertEqual(result["cited_by"][0]["source_id"], "old")
        self.assertEqual(validate_report(self.report(), self.store)["status"], "passed")

    def test_missing_retrieval_and_record_only_paper_appraisal_remain_invalid(self):
        with self.assertRaisesRegex(ValueError, "without retrieval"):
            validate_report(self.report(), self.store)
        with patch("variant_trace.agent.investigation.urllib.request.urlopen", return_value=self.paper_response()):
            self.store.get_paper("24728327")
        report = self.report()
        report.paper_assessments[0].assessment.citations[0].source_id = "old"
        report.paper_assessments[0].assessment.citations[0].pointer = "/submissions/0/comments/0"
        with self.assertRaisesRegex(ValueError, "cite the paper"):
            validate_report(report, self.store)
        report = self.report()
        report.paper_assessments += report.paper_assessments
        with self.assertRaisesRegex(ValueError, "exactly once"):
            validate_report(report, self.store)

    def test_unlisted_id_is_rejected_before_network_and_failures_are_logged(self):
        with patch("variant_trace.agent.investigation.urllib.request.urlopen") as api:
            with self.assertRaisesRegex(ValueError, "not cited"):
                self.store.get_paper("12345678")
            api.assert_not_called()
        with patch("variant_trace.agent.investigation.urllib.request.urlopen", return_value=self.paper_response("999")):
            with self.assertRaisesRegex(ValueError, "not returned"):
                self.store.get_paper("24728327")
        self.assertNotIn("PMID:24728327", self.store.sources)
        self.assertEqual([c["success"] for c in self.store.calls if c["tool"] == "get_paper"], [False, False])

    def test_separate_cache_has_hash_verified_metadata_without_overwriting_dataset(self):
        cache = Path(self.temp.name)
        raw = cache / "europe-pmc-response.json"
        raw.write_bytes(self.paper_response().read())
        (cache / "literature.json").write_text(json.dumps({"response_sha256": digest(raw),
            "retrieved_at": "synthetic-test", "query_url": "synthetic-cache-query"}))
        with patch("variant_trace.agent.investigation.urllib.request.urlopen") as api:
            result = json.loads(self.store.get_paper("24728327"))["data"]
            api.assert_not_called()
        self.assertEqual(result["retrieved_at"], "synthetic-test")
        self.assertEqual(result["response_sha256"], digest(raw))

    def test_both_original_failure_cases_have_complete_inventory(self):
        expectations = {"RCV000122796": {"24728327"},
                        "RCV000076216": {"12624141", "16034045", "17569143", "21642682"}}
        for accession, expected in expectations.items():
            store = EvidenceStore(ROOT / "cases/separate-twenty", accession, cache=Path(self.temp.name))
            self.assertEqual(store.allowed_pmids, expected)
            for snapshot in ["old", "new"]:
                inventory = json.loads(store.get_record(snapshot))["citation_inventory"]
                self.assertEqual({e["pmid"] for e in inventory}, pmids(store.records[snapshot]))


if __name__ == "__main__":
    unittest.main()
