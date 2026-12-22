"""Verify citation plumbing on existing cases; no model inference or clinical scoring."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

from variant_trace.paths import AGENT_SOURCE, CITATION_SOURCE, ROOT
from variant_trace.sources.citations import POLICY_VERSION
from variant_trace.sources.clinvar import digest, write_json
from variant_trace.agent.investigation import (INSTRUCTIONS, EvidenceStore, Investigation,
                                 RubricInvestigation, resolve_pointer, validate_report)


def verify_baseline(path, *, include_local_outputs=True):
    """Check the original manifest; CI explicitly excludes ignored local outputs."""
    baseline = json.loads(Path(path).read_text())
    checked = 0
    for name, expected in baseline["protected_sha256"].items():
        if not include_local_outputs and Path(name).parts[0] == "output":
            continue
        if digest(ROOT / name) != expected:
            raise ValueError(f"original artifact changed: {name}")
        checked += 1
    for name, expected in baseline["code_sha256"].items():
        if digest(Path(path).parent / "frozen-code" / name) != expected:
            raise ValueError(f"archived original code changed: {name}")
    return checked


def verify(directory, cache, output, baseline):
    directory, cache, output = Path(directory), Path(cache), Path(output)
    protected = verify_baseline(baseline)
    old_lock = json.loads((ROOT / "evaluations/separate-test/prompt-lock.json").read_text())
    prompt_hash = hashlib.sha256(INSTRUCTIONS.encode()).hexdigest()
    schema_hash = hashlib.sha256(json.dumps(RubricInvestigation.model_json_schema(), sort_keys=True).encode()).hexdigest()
    if (prompt_hash, schema_hash) != (old_lock["instructions_sha256"], old_lock["output_schema_sha256"]):
        raise ValueError("this repair was specified to preserve prompt and schema wording")
    accessions = [json.loads(line)["rcv_accession"] for line in (directory / "2016.jsonl").read_text().splitlines()]
    observed, structured, rows = set(), set(), []
    local = ROOT / "output/citation-repair" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    local.mkdir(parents=True)
    for accession in accessions:
        store = EvidenceStore(directory, accession, cache=cache)
        discovered = set()
        for snapshot in ["old", "new"]:
            result = json.loads(store.get_record(snapshot))
            discovered.update(entry["pmid"] for entry in result["citation_inventory"])
        if discovered != store.allowed_pmids:
            raise ValueError("tool discovery and retrieval inventory differ")
        original_ids = {p for r in store.records.values() for p in r["variant_pmids"]}
        original_ids |= {p for r in store.records.values() for s in r["submissions"] for p in s["pmids"]}
        for pmid in sorted(discovered, key=int):
            paper = json.loads(store.get_paper(pmid))["data"]
            if paper["pmid"] != pmid or paper["full_text_read"] or not paper["cited_by"]:
                raise ValueError("paper identity/access/provenance mismatch")
            for mention in paper["cited_by"]:
                value = resolve_pointer(store.sources[mention["source_id"]], mention["pointer"])
                if mention["kind"] != "structured":
                    value = value[mention["start"]:mention["end"]]
                if value != pmid:
                    raise ValueError("citation provenance no longer identifies the paper")
        # Only a structural fixture: verifies that all discovered/retrieved IDs can
        # satisfy the existing report contract. It is never a generated case report.
        claim = {"text": "Structural fixture only; no scientific appraisal.",
                 "citations": [{"source_id": "old", "pointer": "/classification"}]}
        fixture = Investigation.model_validate({"rcv_accession": accession,
            "previous_classification": store.records["old"]["classification"],
            "later_classification": store.records["new"]["classification"],
            **{k: [claim] for k in ["previous_assessment", "evidence_changes", "conflicting_or_weakening_evidence", "uncertainties", "rationale"]},
            "recommendation": "insufficient evidence", "paper_assessments": [
                {"pmid": p, "relevance": "unclear", "assessment": {
                    "text": "Retrieval access metadata only; relevance ungraded.",
                    "citations": [{"source_id": f"PMID:{p}", "pointer": "/access_level"}]}}
                for p in sorted(discovered, key=int)]})
        validation = validate_report(fixture, store)
        folder = local / accession
        folder.mkdir()
        write_json(folder / "evidence.json", store.sources)
        write_json(folder / "citation-inventory.json", store.citation_inventories)
        write_json(folder / "tool_calls.json", store.calls)
        rows.append({"rcv_accession": accession, "cited_pmids": sorted(discovered, key=int),
                     "newly_retrievable_pmids": sorted(discovered - original_ids, key=int),
                     "structural_fixture_validation": validation["status"],
                     "evidence_sha256": digest(folder / "evidence.json"),
                     "inventory_sha256": digest(folder / "citation-inventory.json")})
        observed |= discovered
        structured |= original_ids
    verify_baseline(baseline)
    result = {"scope": "Existing-case retrieval/validation regression; not a new model evaluation",
              "model_inference_runs": 0, "clinical_grading_performed": False,
              "original_failures_rescored": False, "cases_checked": len(rows),
              "unique_papers_retrieved": len(observed), "newly_retrievable_pmids": sorted(observed - structured, key=int),
              "original_artifacts_unchanged": protected, "citation_policy": POLICY_VERSION,
              "instructions_sha256": prompt_hash, "output_schema_sha256": schema_hash,
              "implementation_sha256": digest(AGENT_SOURCE),
              "citation_implementation_sha256": digest(CITATION_SOURCE),
              "metadata_sha256": digest(cache / "literature.json"),
              "raw_bibliography_sha256": digest(cache / "europe-pmc-response.json"),
              "local_artifacts": str(local.relative_to(ROOT)), "cases": rows}
    write_json(output, result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=ROOT / "cases/separate-twenty")
    parser.add_argument("--cache", type=Path, default=ROOT / "data/literature/citation-repair")
    parser.add_argument("--output", type=Path, default=ROOT / "evaluations/citation-repair/regression.json")
    parser.add_argument("--baseline", type=Path, default=ROOT / "evaluations/citation-repair/baseline.json")
    args = parser.parse_args()
    result = verify(args.directory, args.cache, args.output, args.baseline)
    print(f"Verified {result['cases_checked']} cases, {result['unique_papers_retrieved']} papers; no model inference")


if __name__ == "__main__":
    main()
