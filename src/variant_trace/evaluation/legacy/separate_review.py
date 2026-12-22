"""Publish a separate-test audit without editing model outputs or filling unresolved references."""

import argparse
from collections import Counter
import json
import os
from pathlib import Path
from statistics import median

from variant_trace.sources.clinvar import digest, write_json
from variant_trace.evaluation.legacy.separate_test import summarize, EVALUATION

DIMENSIONS = ("identity_and_chronology", "change_explanation", "claim_support_and_citations",
              "relevance_and_access_limits", "decision_and_uncertainty")


def evaluate(run, reviews_path, output):
    run, output = Path(run), Path(output)
    summary = summarize(run)
    if summary["completed"] + summary["failed"] != summary["planned"]:
        raise ValueError("not all prespecified cases have been attempted")
    annotations = json.loads(Path(reviews_path).read_text())
    reviews = {}
    for row in annotations["reports"]:
        if row["rcv_accession"] in reviews:
            raise ValueError("duplicate report review")
        reviews[row["rcv_accession"]] = row
    completed = {r["rcv_accession"] for r in summary["cases"] if r["status"] == "completed"}
    if set(reviews) != completed:
        raise ValueError("source-review coverage must match exactly the completed reports")
    profiles = []
    for row in summary["cases"]:
        accession = row["rcv_accession"]
        if accession not in reviews:
            continue
        review = reviews[accession]
        report = run / accession / "report.json"
        if digest(report) != review["report_sha256"]:
            raise ValueError("source review is stale")
        scores = review["scores"]
        if set(scores) != set(DIMENSIONS):
            raise ValueError("report needs five score dimensions")
        for key, value in scores.items():
            if value is None:
                if key != "decision_and_uncertainty" or row["reference"]["review_need"] is not None:
                    raise ValueError("only predeclared unresolved review decisions may remain unscored")
            elif type(value) is not int or value not in {0, 1, 2}:
                raise ValueError("score must be an integer 0, 1 or 2")
        values = list(scores.values())
        disposition = ("material_failure" if 0 in values else "needs_correction_and_adjudication" if 1 in values and None in values
                       else "needs_correction" if 1 in values else "requires_adjudication" if None in values else "meets_rubric")
        profiles.append({**review, "disposition": disposition})
        row["source_support_review"] = disposition
    durations = [r["elapsed_seconds"] for r in summary["cases"] if r.get("elapsed_seconds") is not None]
    usages = [r["usage"] for r in summary["cases"] if r.get("usage") is not None]
    result = {**summary, "source_review": profiles, "source_review_sha256": digest(reviews_path),
              "source_review_dispositions": dict(Counter(r["disposition"] for r in profiles)),
              "original_outputs_edited": False, "prompt_tuned_during_evaluation": False,
              "clinical_expert_review": "pending", "reviewer": annotations["reviewer"],
              "runtime": {"cases_with_duration": len(durations), "total_case_seconds": round(sum(durations), 2),
                          "median_case_seconds": median(durations) if durations else None},
              "token_usage": {"cases_with_usage": len(usages), "cases_missing_usage": len(summary["cases"]) - len(usages),
                              "observed_totals": {k: sum(u.get(k, 0) for u in usages)
                                                  for k in ("input_tokens", "output_tokens", "total_tokens")}}}
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / "results.json", result)
    write_json(output / "frozen.json", json.loads((run / "frozen.json").read_text()))
    lines = ["# Separate 20-case evaluation", "",
             f"Single prespecified pass: **{result['completed']} completed reports, {result['failed']} failed cases, 20 attempted**. "
             "All failures remain in the denominator. The approved prompt and schema were unchanged.", "",
             f"Review-need agreement with provisional references: **{result['review_agreement']}/{result['scored_review_decisions']}** scored completed reports. "
             "Nine reference review decisions were unresolved before inference and are not assigned a post-hoc answer.", "",
             f"On {result['reference_controls_completed']} completed provisional no-clear-reason controls: "
             f"{result['review_flags_on_reference_controls']} review-warranted flags and {result['control_abstentions']} abstentions. "
             f"Total abstentions among completed reports: {result['abstentions_completed']}.", "",
             "These are operational/policy results, not clinical accuracy estimates. References were source-reviewed by the coding agent, not independently clinically adjudicated.", "",
             "## Case outcomes", "",
             "| Case | Gene | Stratum | Status | Review need | Reference agreement |", "| --- | --- | --- | --- | --- | --- |"]
    for row in result["cases"]:
        accession = row["rcv_accession"]
        link = os.path.relpath(run / accession / "report.md", output)
        name = f"[{accession}]({link})" if row["status"] == "completed" else accession
        agreement = row.get("review_need_agrees")
        lines.append(f"| {name} | {row['gene']} | {row['stratum']} | {row['status']} | {row.get('review_need', '—')} | {'unscored' if agreement is None else agreement} |")
    lines += ["", "## Source-support profiles", "",
              "Scores: 2 meets requirement; 1 limited defect; 0 material failure; — predeclared unresolved policy reference. No summed score is used.", "",
              "| Case | Identity/dates | Change explanation | Claim support | Relevance/access | Decision/uncertainty | Disposition |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for review in profiles:
        scores = " | ".join("—" if review["scores"][key] is None else str(review["scores"][key]) for key in DIMENSIONS)
        lines.append(f"| {review['rcv_accession']} | {scores} | {review['disposition']} |")
    lines += ["", "## Source-review findings", ""]
    for review in profiles:
        lines += [f"### {review['rcv_accession']}", "", review["reason"], ""]
        for issue in review["issues"]:
            lines.append(f"- `{issue['report_pointer']}`: {issue['finding']} Action: {issue['action']}")
        lines.append("")
    lines += ["## Failed cases", ""]
    for row in result["cases"]:
        if row["status"] == "failed":
            lines.append(f"- {row['rcv_accession']}: {row['error_type']}; {row.get('validation_error') or row.get('error_code')}. "
                         f"Refused tools: {row['failed_tool_calls']}. This is a pipeline failure, not automatically a wrong clinical judgment.")
    lines += ["", "## Scope and provenance", "",
              "[Prespecified protocol](PROTOCOL.md), [pre-inference references](reference.json), "
              "[known source limitations](source-limitations.json), [frozen configuration](frozen.json), "
              "[source review notes](review_notes.json), and [machine-readable results](results.json).", "",
              *[f"- {line}" for line in result["limitations"]], "",
              f"Total recorded case runtime: {result['runtime']['total_case_seconds']} seconds; median: {result['runtime']['median_case_seconds']} seconds. "
              f"Usage was available for {len(usages)}/20 cases; observed totals are {result['token_usage']['observed_totals']}. "
              "These totals omit missing usage and include cached input tokens; total monetary cost was not estimated.", "",
              "See [interpretation and next steps](FINDINGS.md) for pipeline and reference-policy limitations.", ""]
    (output / "README.md").write_text("\n".join(lines))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("--reviews", type=Path, default=EVALUATION / "review_notes.json")
    parser.add_argument("--output", type=Path, default=EVALUATION)
    args = parser.parse_args()
    result = evaluate(args.run, args.reviews, args.output)
    print(f"Published {result['completed']} reports and {result['failed']} failures")
