"""Publish source-reviewed batch results without modifying generated reports."""

import argparse
from collections import Counter
import json
import os
from pathlib import Path
from statistics import median

from variant_trace.sources.clinvar import write_json, digest
from variant_trace.evaluation.batch import summarize

DIMENSIONS = ("identity_and_chronology", "change_explanation", "claim_support_and_citations",
              "relevance_and_access_limits", "decision_and_uncertainty")


def publish(run, directory, references, cache, protocol, reviews, output):
    result = summarize(run, directory, references, cache, protocol)
    if result['completed'] + result['failed'] != result['planned']:
        raise ValueError('batch still has unattempted/incomplete cases')
    annotations = json.loads(reviews.read_text())
    profiles = {r['rcv_accession']: r for r in annotations['reports']}
    if len(profiles) != len(annotations['reports']): raise ValueError('duplicate source review')
    if set(profiles) != {r['rcv_accession'] for r in result['cases'] if r['status']=='completed'}:
        raise ValueError('source review must cover exactly completed reports')
    for row in result['cases']:
        acc=row['rcv_accession']
        if acc not in profiles: continue
        p=profiles[acc]
        if digest(run/acc/'report.json') != p['report_sha256']: raise ValueError('stale source review')
        if set(p['scores'])!=set(DIMENSIONS): raise ValueError('five source dimensions required')
        for key,value in p['scores'].items():
            if value is None:
                if key!='decision_and_uncertainty' or row['reference']['review_need'] is not None:
                    raise ValueError('only predeclared unresolved decisions may be unscored')
            elif type(value) is not int or value not in [0,1,2]:raise ValueError('invalid source score')
        values=list(p['scores'].values())
        p['disposition']=('material_failure' if 0 in values else 'needs_correction_and_adjudication' if 1 in values and None in values
                          else 'needs_correction' if 1 in values else 'requires_adjudication' if None in values else 'meets_rubric')
    durations=[r['elapsed_seconds'] for r in result['cases'] if r.get('elapsed_seconds') is not None]
    usages=[r['usage'] for r in result['cases'] if r.get('usage')]
    result.update(source_review=list(profiles.values()),source_review_dispositions=dict(Counter(p['disposition'] for p in profiles.values())),
                  reviewer=annotations['reviewer'],clinical_expert_review='pending',original_outputs_edited=False,prompt_tuned_during_run=False,
                  runtime={'cases_with_duration':len(durations),'total_case_seconds':round(sum(durations),2),'median_case_seconds':median(durations) if durations else None},
                  usage={'cases_with_usage':len(usages),'missing_usage_cases':result['planned']-len(usages),
                         'observed_totals':{k:sum(u.get(k,0) for u in usages) for k in ['input_tokens','output_tokens','total_tokens']}},
                  source_review_sha256=digest(reviews))
    reference_audit = output / 'reference-audit.json'
    if reference_audit.exists():
        result['reference_audit'] = json.loads(reference_audit.read_text())
        result['reference_audit_sha256'] = digest(reference_audit)
    result['failed_tool_call_count'] = sum(len(r.get('failed_tool_calls', [])) for r in result['cases'])
    output.mkdir(parents=True,exist_ok=True)
    write_json(output/'results.json',result)
    write_json(output/'frozen.json',json.loads((run/'frozen.json').read_text()))
    lines=[f"# Policy 1.1: {result['planned']}-case evaluation",'',
        f"**{result['completed']} completed, {result['failed']} failed, {result['planned']} planned.** Failures remain in the denominator.",'',
        f"Review-need agreement: {result['review_agreement']}/{result['scored_review_decisions']} scored completed reports against provisional references.",
        f"On {result['control_count']} completed no-clear-reason controls: {result['false_flags']} review flags and {result['control_abstentions']} abstentions.",
        f"On {result['positive_count']} completed review-trigger references: {result['missed_review_flags']} did not produce a review flag.",
        f"Total completed-report abstentions: {result['abstentions']}.",'',
        'These are coding-agent source/policy judgments. Independent clinical adjudication is pending; this is not clinical sensitivity/specificity or prospective prediction.','',
        '| Case | Gene | Stratum | Status | Review need | Reference | Agreement |','| --- | --- | --- | --- | --- | --- | --- |']
    for row in result['cases']:
        ref=row['reference'];acc=row['rcv_accession'];name=f"[{acc}]({os.path.relpath(run/acc/'report.md',output)})" if row['status']=='completed' else acc
        lines.append(f"| {name} | {ref.get('gene','—')} | {ref.get('stratum','—')} | {row['status']} | {row.get('review_need','—')} | {ref['review_need'] or 'unscored'} | {row.get('review_need_agrees','—')} |")
    lines+=['','## Source-support profiles','','Scores: 2 meets requirement, 1 limited defect, 0 material failure, — predeclared unresolved decision.','',
        '| Case | Identity/dates | Changes | Claims/citations | Relevance/access | Decision | Disposition |','| --- | --- | --- | --- | --- | --- | --- |']
    for p in profiles.values():
        scores=' | '.join('—' if p['scores'][k] is None else str(p['scores'][k]) for k in DIMENSIONS)
        lines.append(f"| {p['rcv_accession']} | {scores} | {p['disposition']} |")
    lines+=['','## Findings by report','']
    for p in profiles.values():
        lines += [f"### {p['rcv_accession']}",'',p['reason'],'']
        for issue in p['issues']:lines.append(f"- `{issue['report_pointer']}`: {issue['finding']}")
        lines.append('')
    lines+=['## Runtime and provenance','',f"Recorded runtime: {result['runtime']}. Observed usage: {result['usage']}. Missing usage is not estimated; input totals include cached tokens. No total monetary cost was inferred.",'',
        '[Protocol](PROTOCOL.md) · [Pre-inference references](reference.json) · [Source-review notes](review_notes.json) · [Frozen configuration](frozen.json) · [Interpretation](FINDINGS.md)','',
        'Original reports and decisions were not edited. Prompt, source payloads, implementation and references remained frozen during inference. Same historical releases and possible model pretraining exposure limit generalization claims.','']
    (output/'README.md').write_text('\n'.join(lines))
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ['run','directory','references','cache','protocol','reviews','output']:p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args();r=publish(a.run,a.directory,a.references,a.cache,a.protocol,a.reviews,a.output)
    print(f"Published {r['completed']} completed reports and {r['failed']} failures")
