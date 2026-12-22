"""Export a portable, read-only demo from verified records and saved reports."""

import argparse
import hashlib
import json
from pathlib import Path
import re

from variant_trace.paths import ROOT
from variant_trace.reports.cases import load_records, verify_record
from variant_trace.sources.clinvar import digest, write_json

SECTIONS = ("previous_assessment", "evidence_changes", "conflicting_or_weakening_evidence", "uncertainties",
            "review_need_rationale", "coverage_rationale", "change_alert_reason", "missing_evidence")


def citations(report):
    for section in SECTIONS:
        for item in report[section]:
            yield from item["citations"]
    for paper in report["paper_assessments"]:
        yield from paper["assessment"]["citations"]


def resolve(value, pointer):
    if not pointer.startswith("/"):
        raise ValueError("source pointer must identify a field")
    for token in pointer[1:].split("/"):
        if re.search(r"~(?![01])", token):
            raise ValueError("invalid source pointer")
        token = token.replace("~1", "/").replace("~0", "~")
        value = value[int(token)] if isinstance(value, list) else value[token]
    return value


def build(batch=ROOT / "output/fifty-v1.1/single-pass", output=ROOT / "web/data/cases.json"):
    batch, output = Path(batch), Path(output)
    directory = ROOT / "cases/fifty-v1.1"
    evaluation = ROOT / "evaluations/fifty-v1.1"
    results = json.loads((evaluation / "results.json").read_text())
    frozen = json.loads((evaluation / "frozen.json").read_text())
    reference = json.loads((evaluation / "reference.json").read_text())
    if digest(evaluation / "reference.json") != frozen["config"]["reference_sha256"]:
        raise ValueError("frozen references changed")
    records = {}
    for snapshot, year in (("old", "2016"), ("new", "2017")):
        path = directory / f"{year}.jsonl"
        if digest(path) != frozen["config"]["dataset_sha256"][year]:
            raise ValueError("frozen records changed")
        records[snapshot] = load_records(path)
    manifest = json.loads((evaluation / "corrections/manifest.json").read_text())
    corrections = {r["rcv_accession"]: r for r in manifest["reports"]}
    rows = []
    for result in results["cases"]:
        accession = result["rcv_accession"]
        if result["status"] != "completed":
            raise ValueError("demo export requires completed saved reports; do not fabricate missing reports")
        folder = batch / accession
        report_path = folder / "report.json"
        if not report_path.exists():
            raise ValueError("original local reports are required to rebuild; the checked-in demo bundle can be served directly")
        if digest(report_path) != result["report_sha256"]:
            raise ValueError("original report changed")
        original = json.loads(report_path.read_text())
        evidence = json.loads((folder / "evidence.json").read_text())
        old, new = (records[s][accession] for s in ("old", "new"))
        for snapshot, row in (("old", old), ("new", new)):
            verify_record(directory, row)
            if evidence[snapshot] != row:
                raise ValueError("saved report evidence differs from verified records")
        edited, correction = None, corrections.get(accession)
        if correction:
            path = evaluation / "corrections" / correction["corrected_file"]
            if digest(path) != correction["corrected_sha256"] or correction["original_sha256"] != digest(report_path):
                raise ValueError("edited-copy provenance mismatch")
            edited = json.loads(path.read_text())
            if any(edited[k] != original[k] for k in ("review_need", "evidence_coverage", "change_alert", "rubric_version")):
                raise ValueError("edited copy changed decisions")
        reports = [r for r in (original, edited) if r]
        used = list(c for r in reports for c in citations(r))
        for c in used:
            resolve(evidence[c["source_id"]], c["pointer"])
        exported = {"old": old, "new": new}
        for identifier, paper in evidence.items():
            if identifier in ("old", "new"):
                continue
            # Publish only a short abstract excerpt. Full saved source payloads
            # remain local; the demo links to the paper for the complete abstract.
            text = paper.get("abstract", "")
            words = text.split()
            kept = {k: v for k, v in paper.items() if k not in ("abstract", "retrieval_url")}
            if any(c["source_id"] == identifier and c["pointer"].startswith("/retrieval_url") for c in used):
                kept["retrieval_url"] = paper["retrieval_url"]
            kept.update(_abstract_excerpt=" ".join(words[:24]), _abstract_truncated=len(words) > 24,
                        _abstract_sha256=hashlib.sha256(text.encode()).hexdigest())
            exported[identifier] = kept
        variant = new["variant_name"]
        dna = variant.split(":", 1)[-1].split(" (")[0]
        protein = re.search(r"\((p\.[^)]+)\)", variant)
        rows.append({"id": accession, "gene": new["genes"][0], "variant": variant,
                     "dna": dna, "protein": protein.group(1) if protein else "",
                     "condition": new["condition_name"], "evidence": exported,
                     "original_report": original, "edited_report": edited,
                     "correction": {"changes": correction["changes"], "original_sha256": correction["original_sha256"],
                                    "corrected_sha256": correction["corrected_sha256"]} if correction else None,
                     "reference_unresolved": result["reference"]["review_need"] is None})
    paper_ids = {p["pmid"] for r in rows for p in r["original_report"]["paper_assessments"]}
    payload = {"schema_version": 1, "title": "VariantTrace", "rubric_version": "1.1",
               "snapshots": {"old": "2016-01-04", "new": "2017-01-04"},
               "summary": {"cases": len(rows), "papers": len(paper_ids), "edited_copies": len(corrections),
                           "classification_changes": sum(r["original_report"]["previous_classification"] != r["original_report"]["later_classification"] for r in rows),
                           "unresolved_references": reference["unresolved_references"],
                           "scored_agreement": results["review_agreement"], "scored_cases": results["scored_review_decisions"]},
               "provenance": {"results_sha256": digest(evaluation / "results.json"),
                              "correction_manifest_sha256": digest(evaluation / "corrections/manifest.json"),
                              "scope": "Saved explanations of known historical updates; both classifications were visible. Provisional references are coding-agent judgments, not independent clinical validation."},
               "cases": sorted(rows, key=lambda r: (r["gene"], r["dna"], r["id"]))}
    output.parent.mkdir(parents=True, exist_ok=True)
    write_json(output, payload)
    return payload


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch", type=Path, default=ROOT / "output/fifty-v1.1/single-pass")
    parser.add_argument("--output", type=Path, default=ROOT / "web/data/cases.json")
    args = parser.parse_args()
    result = build(args.batch, args.output)
    print(f"Exported {len(result['cases'])} saved cases; no model inference")


if __name__ == "__main__":
    main()
