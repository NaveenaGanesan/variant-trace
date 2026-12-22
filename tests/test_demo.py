import hashlib
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from threading import Thread
import unittest
from urllib.error import HTTPError
from urllib.request import urlopen

from variant_trace.demo.export import citations, resolve
from variant_trace.reports.cases import load_records

ROOT = Path(__file__).resolve().parents[1]


class DemoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = json.loads((ROOT / "web/data/cases.json").read_text())

    def test_demo_preserves_original_reports_and_labeled_edits(self):
        results = json.loads((ROOT / "evaluations/fifty-v1.1/results.json").read_text())
        original_hashes = {r["rcv_accession"]: r["report_sha256"] for r in results["cases"]}
        corrections = json.loads((ROOT / "evaluations/fifty-v1.1/corrections/manifest.json").read_text())["reports"]
        edited_hashes = {r["rcv_accession"]: r["corrected_sha256"] for r in corrections}
        self.assertEqual(len(self.bundle["cases"]), 50)
        self.assertEqual(sum(c["edited_report"] is not None for c in self.bundle["cases"]), 23)
        self.assertEqual(sum(c["reference_unresolved"] for c in self.bundle["cases"]), 4)
        def report_hash(report):
            return hashlib.sha256((json.dumps(report, indent=2, ensure_ascii=False) + "\n").encode()).hexdigest()
        for row in self.bundle["cases"]:
            self.assertEqual(report_hash(row["original_report"]), original_hashes[row["id"]])
            if row["edited_report"]:
                self.assertEqual(report_hash(row["edited_report"]), edited_hashes[row["id"]])
                for field in ("review_need", "evidence_coverage", "change_alert"):
                    self.assertEqual(row["original_report"][field], row["edited_report"][field])

    def test_source_records_and_all_report_citations_survive_export(self):
        records = {s: load_records(ROOT / f"cases/fifty-v1.1/{y}.jsonl") for s, y in (("old", 2016), ("new", 2017))}
        for row in self.bundle["cases"]:
            for snapshot in ("old", "new"):
                self.assertEqual(row["evidence"][snapshot], records[snapshot][row["id"]])
            for report in filter(None, (row["original_report"], row["edited_report"])):
                for cite in citations(report):
                    source = row["evidence"][cite["source_id"]]
                    if cite["source_id"].startswith("PMID:") and cite["pointer"] == "/abstract":
                        self.assertNotIn("abstract", source)
                        self.assertLessEqual(len(source["_abstract_excerpt"].split()), 24)
                        self.assertEqual(len(source["_abstract_sha256"]), 64)
                    else:
                        resolve(source, cite["pointer"])

    def test_http_root_does_not_expose_the_project_or_credentials(self):
        class QuietHandler(SimpleHTTPRequestHandler):
            def log_message(self, *_args):
                pass
        handler = partial(QuietHandler, directory=str(ROOT / "web"))
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            base = f"http://127.0.0.1:{server.server_port}"
            with urlopen(base + "/data/cases.json") as response:
                self.assertEqual(len(json.load(response)["cases"]), 50)
            for path in ("/.env.local", "/AGENTS.md", "/../.env.local", "/%2e%2e/.env.local"):
                with self.assertRaises(HTTPError) as error:
                    urlopen(base + path)
                self.assertEqual(error.exception.code, 404)
                error.exception.close()
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)


if __name__ == "__main__":
    unittest.main()
