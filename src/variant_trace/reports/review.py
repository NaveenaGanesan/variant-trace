"""Render reviewer-authored source-support judgments and compare two frozen agent batches."""

import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path

from variant_trace.sources.clinvar import digest, write_json
from variant_trace.agent.investigation import Investigation, resolve_pointer

SECTIONS = ("previous_assessment", "evidence_changes", "conflicting_or_weakening_evidence", "uncertainties", "rationale")
VERDICTS = {"supported", "supported_as_attributed", "supported_with_scope_limit", "reasonable_inference",
            "citation_gap", "partly_supported", "unsupported", "contradicted"}


def claim_blocks(report):
    for section in SECTIONS:
        for claim in getattr(report, section):
            yield section, claim
    for paper in report.paper_assessments:
        yield "paper_assessment", paper.assessment


def claim_hash(claim):
    return hashlib.sha256(json.dumps(claim.model_dump(), sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def read_annotations(path):
    with Path(path).open(newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    result = {}
    for row in rows:
        if row["claim_id"] in result:
            raise ValueError("duplicate claim annotation")
        if row["verdict"] not in VERDICTS or not row["reason"].strip():
            raise ValueError("invalid or unexplained source-support judgment")
        if not row.get("claim_sha256"):
            raise ValueError("annotations must be pinned to the reviewed claim text and citations")
        result[row["claim_id"]] = row
    return result


def evaluate(baseline, repeat, annotations, output):
    baseline, repeat, output = Path(baseline), Path(repeat), Path(output)
    output.mkdir(parents=True, exist_ok=True)
    judgments = read_annotations(annotations)
    claims, consistency, inputs = [], [], {}
    baseline_cases = sorted(path.parent.name for path in baseline.glob("*/report.json"))
    if len(baseline_cases) != 5 or set(baseline_cases) != {p.parent.name for p in repeat.glob("*/report.json")}:
        raise ValueError("both batches must contain the same five completed cases")
    for accession in baseline_cases:
        original = baseline / accession
        repeated = repeat / accession
        first = Investigation.model_validate_json((original / "report.json").read_text())
        second = Investigation.model_validate_json((repeated / "report.json").read_text())
        evidence = json.loads((original / "evidence.json").read_text())
        same_evidence = evidence == json.loads((repeated / "evidence.json").read_text())
        runs = [json.loads((p / "run.json").read_text()) for p in (original, repeated)]
        if any(run["status"] != "completed" for run in runs):
            raise ValueError("incomplete generation cannot be counted as a consistency run")
        if first.rcv_accession != accession or second.rcv_accession != accession:
            raise ValueError("case mismatch")
        consistency.append({"rcv_accession": accession, "same_retrieved_evidence": same_evidence,
                            "same_model": runs[0]["model"] == runs[1]["model"],
                            "baseline_recommendation": first.recommendation, "repeat_recommendation": second.recommendation,
                            "recommendation_unchanged": first.recommendation == second.recommendation,
                            "baseline_rationale": [c.text for c in first.rationale],
                            "repeat_rationale": [c.text for c in second.rationale]})
        for index, (section, claim) in enumerate(claim_blocks(first), 1):
            identifier = f"{accession}-{index:02d}"
            annotation = judgments.get(identifier)
            if annotation is None or annotation["claim_sha256"] != claim_hash(claim):
                raise ValueError(f"missing or stale review: {identifier}")
            citations = []
            for citation in claim.citations:
                value = resolve_pointer(evidence[citation.source_id], citation.pointer)
                citations.append({**citation.model_dump(), "value_sha256": hashlib.sha256(
                    json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()})
            claims.append({"claim_id": identifier, "rcv_accession": accession, "section": section,
                           "claim": claim.text, "citations": citations, **annotation})
        for folder in (original, repeated):
            for filename in ("report.json", "evidence.json", "run.json"):
                inputs[str(folder / filename)] = digest(folder / filename)
    if set(judgments) != {claim["claim_id"] for claim in claims}:
        raise ValueError("annotations contain claims outside the reviewed baseline")
    summary = {"reviewed_at": datetime.now(timezone.utc).isoformat(),
               "reviewer": "coding agent performing source review; no independent clinical expert adjudication",
               "review_unit": "Generated claim blocks, often containing multiple statements; not atomic propositions",
               "claim_blocks_reviewed": len(claims), "verdict_counts": dict(Counter(c["verdict"] for c in claims)),
               "consistency": consistency, "recommendations_unchanged": sum(r["recommendation_unchanged"] for r in consistency),
               "inputs_sha256": inputs, "annotations_sha256": digest(annotations),
               "limitations": ["Source-support judgments are explicit reviewer annotations, not automated entailment scores.",
                               "Reasonable inference labels do not establish clinical correctness.",
                               "One repeat per case cannot estimate a reliable recommendation stability rate.",
                               "Both snapshots and classifications were visible; the same five selected development cases were reused.",
                               "Baseline prompt hash was not recorded; model and retrieved payload equality are checked, not byte-for-byte prompt identity.",
                               "Full-text follow-up is post-generation evidence and does not retroactively become agent-visible evidence."]}
    write_json(output / "claims.json", claims)
    write_json(output / "summary.json", summary)
    with (output / "claims.csv").open("w", newline="") as stream:
        fields = ["claim_id", "rcv_accession", "section", "claim", "verdict", "reason", "action"]
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(claims)
    lines = ["# Claim-by-claim source review", "",
             "Review of the frozen baseline reports. Judgments were authored by the coding agent, not a clinical expert. "
             "The unit is a claim block, which may contain multiple statements.", ""]
    for accession in baseline_cases:
        link = os.path.relpath(baseline / accession / "report.md", output)
        lines += [f"## {accession}", "", f"[Original report]({link})", "",
                  "| ID | Claim | Assessment | Reason and action |", "| --- | --- | --- | --- |"]
        for row in claims:
            if row["rcv_accession"] == accession:
                values = [row["claim_id"], row["claim"], row["verdict"], f"{row['reason']} {row['action']}"]
                lines.append("| " + " | ".join(str(v).replace("|", "\\|").replace("\n", " ") for v in values) + " |")
        lines.append("")
    (output / "claims.md").write_text("\n".join(lines))
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--repeat", type=Path, required=True)
    parser.add_argument("--annotations", type=Path, default=Path("evaluations/first-five/annotations.tsv"))
    parser.add_argument("--output", type=Path, default=Path("evaluations/first-five"))
    args = parser.parse_args()
    summary = evaluate(args.baseline, args.repeat, args.annotations, args.output)
    print(f"Reviewed {summary['claim_blocks_reviewed']} claim blocks; "
          f"{summary['recommendations_unchanged']}/5 recommendations unchanged")


if __name__ == "__main__":
    main()
