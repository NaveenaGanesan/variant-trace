"""Publish a versioned repeat-suite summary with explicit reviewer score profiles."""

import argparse
from collections import Counter
import json
import os
from pathlib import Path

from variant_trace.sources.clinvar import digest, write_json
from variant_trace.evaluation.legacy.rubric_suite import summarize

DIMENSIONS = ("identity_and_chronology", "change_explanation", "claim_support_and_citations",
              "relevance_and_access_limits", "decision_and_uncertainty")


def disposition(scores):
    if set(scores) != set(DIMENSIONS) or any(type(v) is not int or v not in {0, 1, 2} for v in scores.values()):
        raise ValueError("review requires exactly five integer scores from 0 to 2")
    return "material_failure" if 0 in scores.values() else "needs_correction" if 1 in scores.values() else "meets_rubric"


def evaluate(suite, review_path, output):
    suite, review_path, output = Path(suite), Path(review_path), Path(output)
    summary = summarize(suite)
    if summary["completed_reports"] != summary["planned_reports"]:
        raise ValueError("evaluation cannot claim completion while trials are missing")
    notes = json.loads(review_path.read_text())
    reviews = {}
    for row in notes["reports"]:
        key = (row["run"], row["rcv_accession"])
        if key in reviews:
            raise ValueError("duplicate report review")
        reviews[key] = row
    judged = []
    for case in summary["cases"]:
        accession = case["rcv_accession"]
        for trial in case["trials"]:
            key = (trial["run"], accession)
            if key not in reviews:
                raise ValueError(f"missing source-support profile: {key}")
            review = reviews[key]
            report_path = suite / f"run-{trial['run']}" / accession / "report.json"
            if digest(report_path) != review["report_sha256"]:
                raise ValueError("review does not match the generated report")
            if not review.get("reason", "").strip():
                raise ValueError("a score profile requires an explanatory source-review note")
            judged.append({**trial, "rcv_accession": accession, "scores": review["scores"],
                           "disposition": disposition(review["scores"]), "reason": review["reason"],
                           "issues": review["issues"], "clinical_expert_review": review["clinical_expert_review"]})
    if set(reviews) != {(r["run"], r["rcv_accession"]) for r in judged}:
        raise ValueError("review notes contain trials outside the frozen suite")
    result = {"rubric_version": "1.0", "suite": str(suite),
              "frozen_manifest_sha256": digest(suite / "frozen.json"),
              "review_annotations_sha256": digest(review_path), "reviewer": notes["reviewer"],
              "completed_reports": summary["completed_reports"], "cases": summary["cases"],
              "reports": judged, "disposition_counts": dict(Counter(r["disposition"] for r in judged)),
              "reference_agreement_count": sum(r["reference_agrees"] for r in judged),
              "stable_cases_by_field": {field: sum(c["stable_across_all_trials"][field] for c in summary["cases"])
                                        for field in ("review_need", "evidence_coverage", "change_alert")},
              "limitations": summary["limitations"] + [
                  "Score profiles are coding-agent source review, not independent clinical adjudication.",
                  "Case-specific development examples informed the approved rubric; this is not held-out evaluation.",
                  "The corrected abstract cleaner makes this a new input condition; legacy variability is not pooled."]}
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / "results.json", result)
    frozen = json.loads((suite / "frozen.json").read_text())
    write_json(output / "frozen.json", frozen)
    lines = ["# Rubric 1.0: three runs per development case", "",
             f"Completed {result['completed_reports']} reports with frozen corrected evidence and model/settings. "
             "Each report has a separate five-dimension source-review profile. No clinical accuracy estimate is made.", "",
             f"Observed stability across all three trials: {result['stable_cases_by_field']}. "
             f"Full decision-tuple agreement with the approved development references: {result['reference_agreement_count']}/{result['completed_reports']}. "
             f"Reviewer dispositions: {result['disposition_counts']}.", "",
             "Stable decisions are a development result; the source-review profiles still flag minor citation and wording defects. "
             "Old reports were preserved and no prompt was adjusted during this frozen suite.", "",
             "## Observed decisions", "",
             "| Case | Review need: runs 1 / 2 / 3 | Evidence coverage | Change alerts |", "| --- | --- | --- | --- |"]
    for case in result["cases"]:
        seq = lambda field: " / ".join(str(t[field]) for t in case["trials"])
        lines.append(f"| {case['rcv_accession']} | {seq('review_need')} | {seq('evidence_coverage')} | {seq('change_alert')} |")
    lines += ["", "## Source-review profiles", "",
              "Scores: 2 meets requirement; 1 limited defect; 0 material failure. Profiles are not summed into an accuracy score.", "",
              "| Run | Case | Identity/dates | Change explanation | Claim support | Relevance/access | Decision/uncertainty | Disposition |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for row in sorted(judged, key=lambda r: (r["run"], r["rcv_accession"])):
        link = os.path.relpath(suite / f"run-{row['run']}" / row["rcv_accession"] / "report.md", output)
        scores = " | ".join(str(row["scores"][field]) for field in DIMENSIONS)
        lines.append(f"| {row['run']} | [{row['rcv_accession']}]({link}) | {scores} | {row['disposition']} |")
    lines += ["", "## Reviewer findings", ""]
    for row in judged:
        lines += [f"### Run {row['run']}: {row['rcv_accession']}", "", row["reason"], ""]
        for issue in row["issues"]:
            lines.append(f"- `{issue['report_pointer']}`: {issue['finding']} Action: {issue['action']}")
        lines.append("")
    lines += ["## Limits", "", *[f"- {line}" for line in result["limitations"]], ""]
    (output / "README.md").write_text("\n".join(lines))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suite", type=Path)
    parser.add_argument("--reviews", type=Path, default=Path("evaluations/rubric-v1/review_notes.json"))
    parser.add_argument("--output", type=Path, default=Path("evaluations/rubric-v1"))
    args = parser.parse_args()
    result = evaluate(args.suite, args.reviews, args.output)
    print(f"Evaluated {result['completed_reports']} reports: {result['disposition_counts']}")


if __name__ == "__main__":
    main()
