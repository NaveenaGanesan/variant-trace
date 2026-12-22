"""Run a single frozen pass over the separate 20-case cohort, retaining failed cases."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

from variant_trace.paths import AGENT_SOURCE, CITATION_SOURCE, ROOT
from variant_trace.sources.clinvar import digest, write_json
from variant_trace.sources.citations import POLICY_VERSION
from variant_trace.agent.investigation import (INSTRUCTIONS, EvidenceStore, RubricInvestigation,
                                 parse_report, canonicalize_report, validate_report, run_case, recover_case)

DATA = ROOT / "cases/separate-twenty"
EVALUATION = ROOT / "evaluations/separate-test"


def config():
    lock = json.loads((EVALUATION / "prompt-lock.json").read_text())
    instruction_hash = hashlib.sha256(INSTRUCTIONS.encode()).hexdigest()
    schema_hash = hashlib.sha256(json.dumps(RubricInvestigation.model_json_schema(), sort_keys=True).encode()).hexdigest()
    if (instruction_hash, schema_hash) != (lock["instructions_sha256"], lock["output_schema_sha256"]):
        raise ValueError("prompt or schema changed after test protocol lock")
    return {**lock, "implementation_sha256": digest(AGENT_SOURCE),
            "citation_policy": POLICY_VERSION, "citation_implementation_sha256": digest(CITATION_SOURCE),
            "reference_sha256": digest(EVALUATION / "reference.json"),
            "selection_sha256": digest(DATA / "selection.json"), "max_cents_per_session": 200}


def freeze(output):
    output = Path(output)
    current = config()
    if (output / "frozen.json").exists():
        if json.loads((output / "frozen.json").read_text())["config"] != current:
            raise ValueError("resume would mix frozen configurations")
        return
    output.mkdir(parents=True, exist_ok=True)
    (output / "inputs").mkdir()
    for row in json.loads((DATA / "selection.json").read_text())["cases"]:
        store = EvidenceStore(DATA, row["rcv_accession"])
        store.get_record("old")
        store.get_record("new")
        for pmid in sorted(store.allowed_pmids, key=int):
            store.get_paper(pmid)
        write_json(output / "inputs" / f"{row['rcv_accession']}.json", store.sources)
    write_json(output / "frozen.json", {"frozen_at": datetime.now(timezone.utc).isoformat(), "config": current,
               "inputs_sha256": {p.name: digest(p) for p in sorted((output / "inputs").glob("*.json"))},
               "case_expectations_exposed": False, "model_runs_per_case": 1})


def summarize(output):
    output = Path(output)
    frozen = json.loads((output / "frozen.json").read_text())
    if config() != frozen["config"]:
        raise ValueError("current implementation or reference differs from frozen test")
    refs = {r["rcv_accession"]: r for r in json.loads((EVALUATION / "reference.json").read_text())["cases"]}
    results = []
    for entry in json.loads((DATA / "selection.json").read_text())["cases"]:
        accession = entry["rcv_accession"]
        folder = output / accession
        row = {"rcv_accession": accession, "gene": entry["gene"], "stratum": entry["stratum"], "status": "not_attempted"}
        if (folder / "run.json").exists():
            state = json.loads((folder / "run.json").read_text())
            row.update(status=state["status"], elapsed_seconds=state.get("elapsed_seconds"), usage=state.get("usage"),
                       cleanup=state.get("cleanup"), error_type=state.get("error_type"),
                       error_code=state.get("error_code"), validation_error=state.get("validation_error"))
            for key in ("instructions_sha256", "output_schema_sha256", "implementation_sha256", "model",
                        "citation_policy", "citation_implementation_sha256"):
                if state[key] != frozen["config"][key]:
                    raise ValueError("run differs from frozen settings")
            if row["status"] == "completed":
                report = parse_report((folder / "report.json").read_text())
                store = EvidenceStore(DATA, accession)
                store.sources = json.loads((folder / "evidence.json").read_text())
                source_path = output / "inputs" / f"{accession}.json"
                if digest(source_path) != frozen["inputs_sha256"][source_path.name]:
                    raise ValueError("frozen source evidence changed")
                if store.sources != json.loads(source_path.read_text()):
                    raise ValueError("agent received different source payloads")
                raw = parse_report((folder / "sandbox-report.json").read_text())
                if canonicalize_report(raw, store)[0] != report:
                    raise ValueError("saved report was edited after generation")
                checks = validate_report(report, store)
                row.update({k: getattr(report, k) for k in ("review_need", "evidence_coverage", "change_alert")})
                reference = refs[accession]
                row.update(citations_resolved=checks["citations_resolved"], reference=reference,
                           review_need_agrees=None if reference["review_need"] is None else report.review_need == reference["review_need"],
                           change_alert_agrees=report.change_alert == reference["change_alert"],
                           coverage_agrees=report.evidence_coverage == reference["evidence_coverage"],
                           source_support_review="pending coding-agent review", report_sha256=digest(folder / "report.json"))
            calls = json.loads((folder / "tool_calls.json").read_text()) if (folder / "tool_calls.json").exists() else []
            row["failed_tool_calls"] = [c for c in calls if not c.get("success", False)]
        results.append(row)
    completed = [r for r in results if r["status"] == "completed"]
    scored = [r for r in completed if r["review_need_agrees"] is not None]
    controls = [r for r in scored if r["reference"]["review_need"] == "no_clear_reason"]
    summary = {"cases": results, "planned": len(results), "completed": len(completed),
               "failed": sum(r["status"] == "failed" for r in results),
               "scored_review_decisions": len(scored), "review_agreement": sum(r["review_need_agrees"] for r in scored),
               "reference_controls_completed": len(controls),
               "review_flags_on_reference_controls": sum(r["review_need"] == "review_warranted" for r in controls),
               "control_abstentions": sum(r["review_need"] == "cannot_determine" for r in controls),
               "abstentions_completed": sum(r["review_need"] == "cannot_determine" for r in completed),
               "frozen_manifest_sha256": digest(output / "frozen.json"),
               "limitations": ["Coding-agent provisional policy references, not independent clinical gold labels.",
                               "Nine review-need references were unresolved before inference and remain unscored.",
                               "No clinical sensitivity/specificity or independent discovery claim.",
                               "Structured-only citation retrieval omits some narrative-only PMIDs; tracked as a known pipeline limit.",
                               "Same historical releases as development; gene-disjoint cases do not establish absence of model pretraining knowledge."]}
    write_json(output / "summary.json", summary)
    lines = ["# Separate 20-case evaluation", "", f"Completed: {summary['completed']}/20. Failed: {summary['failed']}.", "",
             "| Case | Gene | Status | Review need | Evidence coverage | Alert | Reference agreement |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for row in results:
        acc = row["rcv_accession"]
        link = f"[{acc}]({acc}/report.md)" if row["status"] == "completed" else acc
        agree = row.get("review_need_agrees")
        lines.append(f"| {link} | {row['gene']} | {row['status']} | {row.get('review_need', '—')} | {row.get('evidence_coverage', '—')} | {row.get('change_alert', '—')} | {'unscored' if agree is None else agree} |")
    lines += ["", *[f"- {line}" for line in summary["limitations"]], ""]
    (output / "README.md").write_text("\n".join(lines))
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--resume", type=Path)
    parser.add_argument("--summarize", type=Path)
    args = parser.parse_args()
    if args.summarize:
        print(summarize(args.summarize)["completed"])
        return
    output = args.resume or ROOT / "output/separate-test" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    freeze(output)
    from dotenv import load_dotenv
    from openai import OpenAI
    load_dotenv(ROOT / ".env.local")
    print(f"Evaluation: {output}", flush=True)
    with OpenAI(max_retries=0, timeout=180) as client:
        cases = json.loads((DATA / "selection.json").read_text())["cases"]
        for index, row in enumerate(cases, 1):
            acc = row["rcv_accession"]
            print(f"Case {index}/20: {acc}", flush=True)
            try:
                folder = output / acc
                if (folder / "run.json").exists():
                    state = json.loads((folder / "run.json").read_text())
                    if state["status"] != "completed":
                        recover_case(client, DATA, folder)
                else:
                    run_case(client, DATA, acc, output, model="gpt-6-astra", max_cents=200)
            except Exception as exc:
                print(f"Recorded failure: {type(exc).__name__}; code={getattr(exc, 'code', None)}", flush=True)
                if getattr(exc, "status_code", None) in {401, 403}:
                    summarize(output)
                    raise SystemExit(1) from None
            summarize(output)
    print("Finished single-pass evaluation; failed cases were retained", flush=True)


if __name__ == "__main__":
    main()
