"""Compare completed reports with development notes AFTER agent generation."""

import argparse
import json
from pathlib import Path

from clinvar_archive import write_json
from investigation_agent import EvidenceStore, Investigation, canonicalize_report, validate_report


def audit(directory, batch):
    directory, batch = Path(directory), Path(batch)
    notes = {r["rcv_accession"]: r for r in json.loads((directory / "review_notes.json").read_text())["cases"]}
    results = []
    for accession in sorted(notes):
        output = batch / accession
        if not (output / "report.json").exists():
            results.append({"rcv_accession": accession, "status": "missing_report"})
            continue
        report = Investigation.model_validate_json((output / "report.json").read_text())
        store = EvidenceStore(directory, accession)
        store.sources = json.loads((output / "evidence.json").read_text())
        # Validate stored record sources against the verified input dataset as well.
        if any(store.sources.get(snapshot) != store.records[snapshot] for snapshot in ("old", "new")):
            raise ValueError("saved evidence differs from verified record inputs")
        original = Investigation.model_validate_json((output / "sandbox-report.json").read_text())
        canonical, _ = canonicalize_report(original, store)
        if canonical != report:
            raise ValueError("saved report differs from the original beyond permitted pointer normalization")
        checks = validate_report(report, store)
        run = json.loads((output / "run.json").read_text())
        if run["status"] != "completed":
            raise ValueError("report exists for an incomplete run")
        results.append({"rcv_accession": accession, "status": checks["status"],
                        "recommendation": report.recommendation,
                        "development_note_recommendation": notes[accession]["recommendation"],
                        "recommendation_agrees": report.recommendation == notes[accession]["recommendation"],
                        "citations_resolved": checks["citations_resolved"],
                        "elapsed_seconds": run["elapsed_seconds"], "usage": run.get("usage"),
                        "claim_support_review": "pending manual assessment"})
    result = {"task": "explanation_of_known_updates", "cases": results,
              "limitations": ["Recommendation agreement is descriptive, not clinical accuracy.",
                              "Development notes are agent-reviewed, not expert-adjudicated.",
                              "Citation pointers were checked; semantic support requires manual review.",
                              "Both historical labels were visible and cases were purposively selected."]}
    write_json(batch / "audit.json", result)
    lines = ["# Investigation audit", "", "| RCV | Structural checks | Agent recommendation | Development note |", "| --- | --- | --- | --- |"]
    for row in results:
        accession = row["rcv_accession"]
        label = f"[{accession}]({accession}/report.md)" if row["status"] != "missing_report" else accession
        lines.append(f"| {label} | {row['status']} | {row.get('recommendation', '—')} | {row.get('development_note_recommendation', '—')} |")
    lines += ["", *result["limitations"], ""]
    (batch / "README.md").write_text("\n".join(lines))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("batch", type=Path)
    parser.add_argument("--directory", type=Path, default=Path(__file__).resolve().parent / "cases/public-five")
    args = parser.parse_args()
    result = audit(args.directory, args.batch)
    print(f"Audited {sum(r['status'] == 'passed' for r in result['cases'])} completed reports")
    if any(r["status"] != "passed" for r in result["cases"]):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
