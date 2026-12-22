"""Run a frozen rubric-v1 development suite and compare its three independent decisions."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

from variant_trace.paths import AGENT_SOURCE, CITATION_SOURCE, ROOT
from variant_trace.reports.audit import audit
from variant_trace.sources.clinvar import digest, write_json
from variant_trace.sources.citations import POLICY_VERSION
from variant_trace.agent.investigation import (DEFAULT_DATA, RUBRIC_VERSION, INSTRUCTIONS, EvidenceStore,
                                 RubricInvestigation, parse_report, recover_case, run_case)

REFERENCE = ROOT / "evaluations/rubric-v1/reference.json"


def freeze_config(model, repeats, max_cents):
    return {"rubric_version": RUBRIC_VERSION, "model": model, "reasoning_effort": "low", "repeats": repeats,
            "max_cents_per_session": max_cents, "reference_sha256": digest(REFERENCE),
            "instructions_sha256": hashlib.sha256(INSTRUCTIONS.encode()).hexdigest(),
            "output_schema_sha256": hashlib.sha256(json.dumps(RubricInvestigation.model_json_schema(), sort_keys=True).encode()).hexdigest(),
            "implementation_sha256": digest(AGENT_SOURCE),
            "citation_policy": POLICY_VERSION,
            "citation_implementation_sha256": digest(CITATION_SOURCE),
            "rubric_sha256": digest(ROOT / "docs/EVALUATION_RUBRIC.md")}


def prepare(suite, config):
    suite = Path(suite)
    frozen = suite / "frozen.json"
    if frozen.exists():
        if json.loads(frozen.read_text())["config"] != config:
            raise ValueError("configuration changed; resume would mix experimental conditions")
        return
    suite.mkdir(parents=True, exist_ok=True)
    inputs = suite / "inputs"
    inputs.mkdir()
    for reference in json.loads(REFERENCE.read_text())["cases"]:
        accession = reference["rcv_accession"]
        store = EvidenceStore(DEFAULT_DATA, accession)
        store.get_record("old")
        store.get_record("new")
        for pmid in sorted(store.allowed_pmids, key=int):
            store.get_paper(pmid)
        write_json(inputs / f"{accession}.json", store.sources)
    write_json(frozen, {"frozen_at": datetime.now(timezone.utc).isoformat(), "config": config,
                       "input_files_sha256": {p.name: digest(p) for p in sorted(inputs.glob("*.json"))},
                       "notes_exposed_to_agent": False,
                       "condition": "corrected abstract inputs; rubric 1.0; no pooling with legacy batches"})


def summarize(suite):
    suite = Path(suite)
    frozen = json.loads((suite / "frozen.json").read_text())
    config = frozen["config"]
    if digest(REFERENCE) != config["reference_sha256"]:
        raise ValueError("reference judgments changed after freezing")
    references = json.loads(REFERENCE.read_text())["cases"]
    cases, completed = [], 0
    for reference in references:
        accession = reference["rcv_accession"]
        input_path = suite / "inputs" / f"{accession}.json"
        if digest(input_path) != frozen["input_files_sha256"][input_path.name]:
            raise ValueError("frozen evidence was modified")
        expected_sources = json.loads(input_path.read_text())
        trials = []
        for number in range(1, config["repeats"] + 1):
            folder = suite / f"run-{number}" / accession
            if not (folder / "report.json").exists():
                trials.append({"run": number, "status": "not_completed"})
                continue
            report = parse_report((folder / "report.json").read_text())
            if not isinstance(report, RubricInvestigation):
                raise ValueError("legacy output cannot enter a rubric-v1 suite")
            run = json.loads((folder / "run.json").read_text())
            if run["status"] != "completed":
                raise ValueError("report belongs to an incomplete run")
            for key in ("instructions_sha256", "output_schema_sha256", "implementation_sha256", "model",
                        *(k for k in ("citation_policy", "citation_implementation_sha256") if k in config)):
                if run[key] != config[key]:
                    raise ValueError("run settings differ from frozen configuration")
            if json.loads((folder / "evidence.json").read_text()) != expected_sources:
                raise ValueError("a trial received different source evidence")
            values = {key: getattr(report, key) for key in ("review_need", "evidence_coverage", "change_alert")}
            trials.append({"run": number, "status": "completed", **values,
                           "reference_agrees": all(value == reference[key] for key, value in values.items()),
                           "report_sha256": digest(folder / "report.json"),
                           "elapsed_seconds": run["elapsed_seconds"], "usage": run.get("usage"),
                           "cleanup": run.get("cleanup")})
            completed += 1
        full = all(t["status"] == "completed" for t in trials)
        stability = {key: len({t[key] for t in trials if t["status"] == "completed"}) == 1 if full else None
                     for key in ("review_need", "evidence_coverage", "change_alert")}
        cases.append({"rcv_accession": accession, "reference": reference, "trials": trials,
                      "stable_across_all_trials": stability})
    result = {"rubric_version": RUBRIC_VERSION, "completed_reports": completed,
              "planned_reports": len(references) * config["repeats"], "cases": cases,
              "frozen_manifest_sha256": digest(suite / "frozen.json"),
              "limitations": ["Same five selected development cases; known-update explanation with both labels visible.",
                              "Reference judgments implement approved product policy, not clinical truth.",
                              "Three repeats describe observed variability, not a reliable stability-rate estimate.",
                              "Structural checks and decision agreement do not grade semantic claim support."]}
    write_json(suite / "summary.json", result)
    lines = ["# Rubric 1.0 development runs", "", f"Completed reports: {completed}/{result['planned_reports']}.", "",
             "All completed reports were checked against the frozen model, instruction/schema/code hashes and corrected source payloads.", "",
             "| Case | Review need by run | Coverage by run | Alert by run |", "| --- | --- | --- | --- |"]
    for case in cases:
        render = lambda key: " / ".join(str(t.get(key, "pending")) for t in case["trials"])
        lines.append(f"| {case['rcv_accession']} | {render('review_need')} | {render('evidence_coverage')} | {render('change_alert')} |")
    lines += ["", "## Reports", ""]
    for number in range(1, config["repeats"] + 1):
        lines.append(f"- [Run {number}](run-{number}/README.md)")
    lines += ["", *result["limitations"], ""]
    (suite / "README.md").write_text("\n".join(lines))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="gpt-6-astra")
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--max-cents", type=int, default=200)
    parser.add_argument("--resume", type=Path)
    parser.add_argument("--summarize", type=Path)
    args = parser.parse_args()
    if args.summarize:
        result = summarize(args.summarize)
        print(f"Summarized {result['completed_reports']} reports")
        return
    if RUBRIC_VERSION != "1.0":
        parser.error("This is the historical 1.0 suite; use variant-trace-batch for policy 1.1 or restore the archived 1.0 implementation")
    if args.repeats < 1 or args.max_cents < 1:
        parser.error("repeats and spending limits must be positive")
    suite = args.resume or ROOT / "output/rubric-v1" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    prepare(suite, freeze_config(args.model, args.repeats, args.max_cents))
    from dotenv import load_dotenv
    from openai import OpenAI
    load_dotenv(ROOT / ".env.local")
    print(f"Suite: {suite}", flush=True)
    identifiers = [r["rcv_accession"] for r in json.loads(REFERENCE.read_text())["cases"]]
    identifiers = ["RCV000035995"] + sorted(set(identifiers) - {"RCV000035995"})
    try:
        with OpenAI(max_retries=0, timeout=180) as client:
            for number in range(1, args.repeats + 1):
                batch = suite / f"run-{number}"
                for accession in identifiers:
                    print(f"Run {number}/{args.repeats}: {accession}", flush=True)
                    folder = batch / accession
                    if (folder / "run.json").exists():
                        previous = json.loads((folder / "run.json").read_text())
                        if previous["status"] != "completed":
                            recover_case(client, DEFAULT_DATA, folder)
                    else:
                        run_case(client, DEFAULT_DATA, accession, batch, args.model, args.max_cents)
                audit(DEFAULT_DATA, batch)
                summarize(suite)
    except Exception as exc:
        print(f"Suite stopped: {type(exc).__name__}; code={getattr(exc, 'code', None)}; HTTP={getattr(exc, 'status_code', None)}", flush=True)
        summarize(suite)
        raise SystemExit(1) from None
    print("Completed suite and frozen-evidence checks", flush=True)


if __name__ == "__main__":
    main()
