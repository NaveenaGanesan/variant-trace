"""Run a predeclared batch once, with frozen references, inputs and implementation."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

from variant_trace.paths import AGENT_SOURCE, CITATION_SOURCE, ROOT
from variant_trace.sources.citations import POLICY_VERSION
from variant_trace.sources.clinvar import digest, write_json
from variant_trace.agent.investigation import (RUBRIC_VERSION, INSTRUCTIONS, CurrentInvestigation,
                                 EvidenceStore, run_case, parse_report, canonicalize_report, validate_report)


def configuration(directory, references, cache, protocol):
    return {"rubric_version": RUBRIC_VERSION, "model": "gpt-6-astra", "reasoning_effort": "low", "max_cents": 200,
            "instructions_sha256": hashlib.sha256(INSTRUCTIONS.encode()).hexdigest(),
            "output_schema_sha256": hashlib.sha256(json.dumps(CurrentInvestigation.model_json_schema(), sort_keys=True).encode()).hexdigest(),
            "implementation_sha256": digest(AGENT_SOURCE),
            "citation_policy": POLICY_VERSION, "citation_implementation_sha256": digest(CITATION_SOURCE),
            "runner_sha256": digest(Path(__file__)), "reference_sha256": digest(references),
            "protocol_sha256": digest(protocol), "rubric_sha256": digest(ROOT / "docs/EVALUATION_RUBRIC_V1_1.md"),
            "dataset_sha256": {str(y): digest(directory / f"{y}.jsonl") for y in (2016, 2017)},
            "bibliography_sha256": digest(cache / "europe-pmc-response.json"), "metadata_sha256": digest(cache / "literature.json")}


def freeze(output, directory, references, cache, protocol):
    expected = configuration(directory, references, cache, protocol)
    if (output / "frozen.json").exists():
        if json.loads((output / "frozen.json").read_text())["config"] != expected:
            raise ValueError("frozen batch configuration changed")
        return
    cases = json.loads(references.read_text())["cases"]
    assert len({r['rcv_accession'] for r in cases}) == len(cases)
    (output / "inputs").mkdir(parents=True)
    for row in cases:
        store = EvidenceStore(directory, row["rcv_accession"], cache=cache)
        for snapshot in ["old", "new"]:
            store.get_record(snapshot)
        for pmid in sorted(store.allowed_pmids, key=int):
            store.get_paper(pmid)
        write_json(output / "inputs" / f"{row['rcv_accession']}.json", store.sources)
    write_json(output / "frozen.json", {"frozen_at": datetime.now(timezone.utc).isoformat(), "config": expected,
        "cases": [r["rcv_accession"] for r in cases], "references_exposed_to_model": False,
        "model_runs_per_case": 1, "inputs_sha256": {p.name: digest(p) for p in sorted((output / 'inputs').glob('*.json'))}})


def summarize(output, directory, references, cache, protocol):
    frozen = json.loads((output / "frozen.json").read_text())
    if frozen["config"] != configuration(directory, references, cache, protocol):
        raise ValueError("configuration differs from frozen batch")
    results = []
    for ref in json.loads(references.read_text())["cases"]:
        acc = ref["rcv_accession"]; folder = output / acc
        row = {"rcv_accession": acc, "reference": ref, "status": "not_attempted"}
        if (folder / "run.json").exists():
            state = json.loads((folder / "run.json").read_text())
            for key in ['instructions_sha256','output_schema_sha256','implementation_sha256','citation_implementation_sha256','model','rubric_version']:
                if state[key] != frozen['config'][key]: raise ValueError("case settings differ from frozen batch")
            row.update({k: state.get(k) for k in ["status","elapsed_seconds","usage","cleanup","error_type","validation_error"]})
            if row["status"] == "completed":
                source_path = output / 'inputs' / f'{acc}.json'
                if digest(source_path) != frozen['inputs_sha256'][source_path.name]: raise ValueError('frozen sources changed')
                store = EvidenceStore(directory, acc, cache=cache)
                store.sources = json.loads((folder/'evidence.json').read_text())
                if store.sources != json.loads(source_path.read_text()): raise ValueError('case received different sources')
                report = parse_report((folder/'report.json').read_text())
                if canonicalize_report(parse_report((folder/'sandbox-report.json').read_text()),store)[0] != report:
                    raise ValueError('report changed after generation')
                validate_report(report,store)
                row.update({k:getattr(report,k) for k in ['review_need','evidence_coverage','change_alert']})
                row['report_sha256']=digest(folder/'report.json')
                row['review_need_agrees']=None if ref.get('review_need') is None else report.review_need==ref['review_need']
                row['alert_agrees']=report.change_alert==ref['change_alert']
                row['coverage_agrees']=report.evidence_coverage==ref['evidence_coverage']
            calls=json.loads((folder/'tool_calls.json').read_text()) if (folder/'tool_calls.json').exists() else []
            row['failed_tool_calls']=[c for c in calls if not c.get('success',False)]
        results.append(row)
    complete=[r for r in results if r['status']=='completed'];scored=[r for r in complete if r['review_need_agrees'] is not None]
    controls=[r for r in scored if r['reference']['review_need']=='no_clear_reason']
    positives=[r for r in scored if r['reference']['review_need']=='review_warranted']
    result={'planned':len(results),'completed':len(complete),'failed':sum(r['status']=='failed' for r in results),
        'scored_review_decisions':len(scored),'review_agreement':sum(r['review_need_agrees'] for r in scored),
        'control_count':len(controls),'false_flags':sum(r['review_need']=='review_warranted' for r in controls),
        'control_abstentions':sum(r['review_need']=='cannot_determine' for r in controls),
        'positive_count':len(positives),'missed_review_flags':sum(r['review_need']!='review_warranted' for r in positives),
        'abstentions':sum(r['review_need']=='cannot_determine' for r in complete),
        'frozen_sha256':digest(output/'frozen.json'),'cases':results}
    write_json(output/'summary.json',result)
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ['directory','references','cache','protocol','output']:
        parser.add_argument('--'+key,type=Path,required=True)
    parser.add_argument('--workers',type=int,default=2,choices=[1,2])
    parser.add_argument('--summarize',action='store_true')
    args=parser.parse_args()
    if args.summarize:
        result=summarize(args.output,args.directory,args.references,args.cache,args.protocol)
        print(f"{result['completed']} completed; {result['failed']} failed");return
    freeze(args.output,args.directory,args.references,args.cache,args.protocol)
    from dotenv import load_dotenv
    from openai import OpenAI
    load_dotenv(ROOT/'.env.local')
    def run(acc):
        if configuration(args.directory,args.references,args.cache,args.protocol)!=json.loads((args.output/'frozen.json').read_text())['config']:
            raise ValueError('configuration changed before submission')
        folder=args.output/acc
        if (folder/'run.json').exists(): return acc
        with OpenAI(max_retries=0,timeout=180) as client:
            run_case(client,args.directory,acc,args.output,max_cents=200,cache=args.cache)
        return acc
    cases=json.loads((args.output/'frozen.json').read_text())['cases']
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        pending={pool.submit(run,acc):acc for acc in cases}
        for future in as_completed(pending):
            acc=pending[future]
            try: future.result()
            except Exception as exc:
                print(f"{acc}: failure {type(exc).__name__}",flush=True)
                if getattr(exc,'status_code',None) in [401,403]:
                    for queued in pending: queued.cancel()
                    raise
            result=summarize(args.output,args.directory,args.references,args.cache,args.protocol)
            print(f"Progress: {result['completed']} completed, {result['failed']} failed / {len(cases)}",flush=True)


if __name__=='__main__':main()
