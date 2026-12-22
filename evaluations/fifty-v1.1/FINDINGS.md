# Findings from the 50-case evaluation

All 50 cases completed in one frozen pass, with no failed tool calls or report
validation failures. All 46 scored review-need decisions matched their provisional
references. Four reference decisions were unresolved before inference and remain
unscored. Original generated reports and reference judgments were not edited.

## What was tested

The cohort contains 50 cases across 26 genes excluded from all earlier development
and the 20-case evaluation. Previously used variation IDs and RCVs were also
excluded. It uses the same January 2016 and January 2017 archives; both dated
classifications are visible. This evaluates known-update explanation and policy
adherence, not independent detection or prospective classification.

The prompt was updated once, before this evaluation, with three general approved
policy clarifications. No case IDs or gene-specific answers were added. The
[exact prompt diff](../policy-v1.1/PROMPT_CHANGES.md) and
[activation record](../policy-v1.1/activation.json) disclose this development.
Prompt, schema, model/settings, source payloads, code and references were then
frozen. There was no within-run tuning or replacement of difficult cases.

## Operational results

- Fifteen completed provisional review-trigger references received review flags.
- Nineteen completed no-clear-reason controls received no review flags and no
  abstentions.
- Twelve unexplained-change references received `cannot_determine`, with identified
  missing rationale that blocks triage.
- All four predeclared unscored cases completed. Three produced `review_warranted`
  and the cardiac-versus-neuronal assay case produced `no_clear_reason`. These
  choices are not counted as correct or incorrect.
- All reports identified important assertion-level evidence gaps. Successful
  retrieval did not mean that unpublished pedigrees, case tables or underlying
  laboratory reasoning had become appraisable.

These are agreement and workflow results against coding-agent-authored product
policy references. They are **not clinical sensitivity/specificity or independent
clinical accuracy estimates**. The prompt builder, reference author and source
reviewer were the same coding agent. Domain adjudication remains pending.

## Source-support review

Every completed report received a hash-pinned five-dimension source profile:

- 26 meet all five rubric dimensions.
- 20 need limited corrections.
- One needs policy adjudication without a source-support defect.
- Three need both limited correction and policy adjudication.

The 23 limited defects comprise 22 missing direct condition-name field citations
and one access statement that should say no full text was retrieved/provided
rather than imply global unavailability. The stated condition names are correct;
the issue is incomplete claim-level citation support. No material source-support
failure was assigned. These remain coding-agent judgments, not independent expert
grades, and original reports were preserved rather than silently repaired.

All 23 limited defects now have [labeled edited copies](corrections/README.md).
Their manifest records the original and corrected hashes and exact edits. A
separate [reference-explanation supplement](corrections/reference-explanation.json)
corrects the overstated novelty; the frozen answer key and all original scores
remain unchanged. No model inference or prompt change was used for these edits.

Useful observed distinctions include preserved SCV provenance, historical
protein aliases, cardiac versus neuronal assay context, germline versus somatic
evidence, variant-specific versus cohort findings, and real versus merely newly
listed publications. These examples support further reviewer-workflow testing,
not a claim of production readiness.

## Reference and sampling limitations

The initial source-feature quota requested ten reasoned classification changes,
but only seven eligible pairs existed in the fixed gene pool. The selection
correctly failed. A documented amendment moved three slots to unexplained changes
before final selection, reference decisions or new-case inference. Ranking,
gene/variant exclusions, per-gene cap and the total of 50 remained unchanged.
See [the amendment](sampling-amendment.json).

The text filter is a sampling proxy, not a source-quality or answer classifier.
USH2A RCV000190637 was sampled as unexplained but actually has a reasoned revision;
source review assigned its review-trigger reference before inference. It was not
replaced to make the strata look cleaner.

During post-inference audit, one frozen reference explanation was found to
overstate novelty: DSP RCV000155023 already had intron-retention and cardiac-case
evidence in the older LMM description. The model correctly recognized this and
argued for review on changed interpretation/weighting. Its frozen review label
was not changed, and the agreement calculation is retained as descriptive.
The [reference audit](reference-audit.json) preserves this defect openly; agreement
cannot establish correctness of that reference explanation.

Gene disjointness does not establish independence from model pretraining, and the
same historical releases, laboratories and narrative templates recur. The selected
sample does not establish broad real-world performance. New independently reviewed
data and a timed domain-reviewer study are the next stronger forms of validation.

## Runtime, usage and preservation

Recorded case runtimes sum to 3,173.73 seconds; the median is 56.535 seconds.
Two sessions ran concurrently, so summed case time is not wall-clock elapsed time.
Usage was available for 45 of 50 cases: observed input tokens total 5,905,568 and
output tokens 196,489. Input totals include cached tokens; missing usage was not
estimated and no monetary-cost total was inferred. Each session retained the
existing 200-cent spending cap.

Session deletion was requested for all 50 cases; this records the request rather
than independent proof of backend erasure. Complete evidence, tool traces and
original reports remain in local ignored `output/fifty-v1.1/single-pass/`.
Tracked results preserve hashes and source-review annotations. The original 490
source/evaluation artifacts from earlier work remain unchanged.

## What follows

The four unresolved cases remain unscored. The next research-demo milestone is a
case explorer showing evidence changes, source-linked reports, edited-copy
provenance and unresolved questions. The 23 minor corrections are complete in
separate copies. Independent clinical usefulness is not established by model
agreement; the demo can proceed while keeping that limit visible.
Evidence-removal experiments remain paused.
