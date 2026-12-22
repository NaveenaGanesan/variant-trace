# Historical evaluations and reproduction

For current setup and commands, start with the [main README](../README.md).
New investigations use policy 1.1. Historical results retain the prompts, schemas,
inputs, references and implementation hashes used for their original runs.

## Saved evaluations

| Evaluation | Saved result | Where to read it |
| --- | --- | --- |
| First five development cases | Source-support review of 67 claim blocks, full-text follow-up and an identical-evidence repeat | [First evaluation](../evaluations/first-five/README.md) |
| Rubric 1.0 development suite | Three trials per case; 15 reports, with six labeled corrected copies | [Suite results](../evaluations/rubric-v1/README.md) |
| Separate 20-case evaluation | 18 completed, two retained failures; 10 scored review decisions agreed with provisional references | [Results](../evaluations/separate-test/README.md) and [findings](../evaluations/separate-test/FINDINGS.md) |
| Citation repair | Retrieval/validation checks on 20 cases and 30 papers, without model inference | [Repair regression](../evaluations/citation-repair/README.md) |
| Policy 1.1 regression | Two cases checked after general reference-policy clarifications | [Regression](../evaluations/policy-v1.1/regression/README.md) |
| Policy 1.1 50-case evaluation | 50 completed, no pipeline failures; 46 scored review decisions agreed, four remained unscored; 23 labeled report corrections | [Results](../evaluations/fifty-v1.1/README.md), [findings](../evaluations/fifty-v1.1/FINDINGS.md) and [corrections](../evaluations/fifty-v1.1/corrections/README.md) |

These are historical known-update explanations with both classifications visible.
References and source reviews were prepared by the coding agent. Agreement is not
independent clinical accuracy. Full-text appraisal and independent clinical review
remain outstanding. The earlier source collections are development material for
any future reruns; they cannot become an untouched test set again.

## Commands tied to older implementations

The names below refer to the original root-level scripts. Their active counterparts
now live under `src/variant_trace/evaluation/legacy/`; the archived code and frozen
manifests retain the historical names. See the [package layout](DEVELOPMENT.md#project-map).

`rubric_suite.py` and `evaluate_rubric_suite.py` describe the rubric-1.0 suite.
`separate_test.py` and `evaluate_separate_test.py` describe the original 20-case
test. `verify_citation_repair.py` describes the repair-time regression. They are
retained for provenance, rather than offered as current evaluation quickstarts.
The repair regression's full `verify` command also expects its original prompt
and schema; its standalone `verify_baseline` helper still checks preserved files
without inference under the current implementation.

For example, `separate_test.py` checks its original prompt/schema lock before
running and rejects the active policy-1.1 instructions. This is an intentional
protection. An earlier run also cannot be resumed or audited with changed code.

To reproduce a historical audit:

1. Read that evaluation's protocol, frozen manifest and original findings.
2. Use a separate checkout with the exact matching implementation and environment
   from Git history. The [archived pre-repair code](../evaluations/citation-repair/frozen-code/)
   additionally preserves the original separate-test implementation; it does not
   cover every later experiment.
3. Supply the matching original bibliography cache, source inputs and hosted-run
   artifacts. Complete local `data/` and `output/` directories are intentionally
   absent from Git; a fresh clone can inspect results and run software tests but
   cannot reproduce all historical audits from summaries alone.
4. Preserve original hashes, failures, reports and scores. Keep any new outputs
   separate; do not change a lock or manifest to make newer code pass an old audit.

The demo's portable bundle contains the original 50 report explanations and
labeled corrected copies, but not complete abstract payloads or hosted-session
traces. Rebuilding the bundle requires the matching local original reports.

## Reference-policy history

The [original proposal](REFERENCE_POLICY_PROPOSAL.md) and
[source-pinned reference proposals](../evaluations/reference-policy-v1.1/README.md)
are retained as development artifacts. Subsequent policy approval and activation
are recorded in [policy 1.1](../evaluations/policy-v1.1/README.md), including the
[announced prompt changes](../evaluations/policy-v1.1/PROMPT_CHANGES.md).
This did not revise the original test references or scores.

Evidence-removal experiments remain paused.
