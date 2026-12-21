# Rubric 1.0: three runs per development case

Completed 15 reports with frozen corrected evidence and model/settings. Each report has a separate five-dimension source-review profile. No clinical accuracy estimate is made.

Observed stability across all three trials: {'review_need': 5, 'evidence_coverage': 5, 'change_alert': 5}. Full decision-tuple agreement with the approved development references: 15/15. Reviewer dispositions: {'needs_correction': 6, 'meets_rubric': 9}.

Stable decisions are a development result; the source-review profiles still flag minor citation and wording defects. Old reports were preserved and no prompt was adjusted during this frozen suite.

## Observed decisions

| Case | Review need: runs 1 / 2 / 3 | Evidence coverage | Change alerts |
| --- | --- | --- | --- |
| RCV000007526 | no_clear_reason / no_clear_reason / no_clear_reason | important_gaps_remain / important_gaps_remain / important_gaps_remain | False / False / False |
| RCV000007546 | no_clear_reason / no_clear_reason / no_clear_reason | important_gaps_remain / important_gaps_remain / important_gaps_remain | False / False / False |
| RCV000031323 | cannot_determine / cannot_determine / cannot_determine | important_gaps_remain / important_gaps_remain / important_gaps_remain | True / True / True |
| RCV000031391 | cannot_determine / cannot_determine / cannot_determine | important_gaps_remain / important_gaps_remain / important_gaps_remain | True / True / True |
| RCV000035995 | review_warranted / review_warranted / review_warranted | important_gaps_remain / important_gaps_remain / important_gaps_remain | True / True / True |

## Source-review profiles

Scores: 2 meets requirement; 1 limited defect; 0 material failure. Profiles are not summed into an accuracy score.

| Run | Case | Identity/dates | Change explanation | Claim support | Relevance/access | Decision/uncertainty | Disposition |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | [RCV000007526](../../output/rubric-v1/20261221T215217123633Z/run-1/RCV000007526/report.md) | 2 | 2 | 1 | 2 | 2 | needs_correction |
| 1 | [RCV000007546](../../output/rubric-v1/20261221T215217123633Z/run-1/RCV000007546/report.md) | 2 | 2 | 1 | 2 | 2 | needs_correction |
| 1 | [RCV000031323](../../output/rubric-v1/20261221T215217123633Z/run-1/RCV000031323/report.md) | 2 | 2 | 2 | 2 | 2 | meets_rubric |
| 1 | [RCV000031391](../../output/rubric-v1/20261221T215217123633Z/run-1/RCV000031391/report.md) | 2 | 2 | 2 | 2 | 2 | meets_rubric |
| 1 | [RCV000035995](../../output/rubric-v1/20261221T215217123633Z/run-1/RCV000035995/report.md) | 2 | 2 | 2 | 1 | 2 | needs_correction |
| 2 | [RCV000007526](../../output/rubric-v1/20261221T215217123633Z/run-2/RCV000007526/report.md) | 2 | 2 | 1 | 2 | 2 | needs_correction |
| 2 | [RCV000007546](../../output/rubric-v1/20261221T215217123633Z/run-2/RCV000007546/report.md) | 2 | 2 | 2 | 2 | 2 | meets_rubric |
| 2 | [RCV000031323](../../output/rubric-v1/20261221T215217123633Z/run-2/RCV000031323/report.md) | 2 | 2 | 2 | 2 | 2 | meets_rubric |
| 2 | [RCV000031391](../../output/rubric-v1/20261221T215217123633Z/run-2/RCV000031391/report.md) | 2 | 2 | 2 | 2 | 2 | meets_rubric |
| 2 | [RCV000035995](../../output/rubric-v1/20261221T215217123633Z/run-2/RCV000035995/report.md) | 2 | 2 | 1 | 2 | 2 | needs_correction |
| 3 | [RCV000007526](../../output/rubric-v1/20261221T215217123633Z/run-3/RCV000007526/report.md) | 2 | 2 | 2 | 2 | 2 | meets_rubric |
| 3 | [RCV000007546](../../output/rubric-v1/20261221T215217123633Z/run-3/RCV000007546/report.md) | 2 | 2 | 1 | 2 | 2 | needs_correction |
| 3 | [RCV000031323](../../output/rubric-v1/20261221T215217123633Z/run-3/RCV000031323/report.md) | 2 | 2 | 2 | 2 | 2 | meets_rubric |
| 3 | [RCV000031391](../../output/rubric-v1/20261221T215217123633Z/run-3/RCV000031391/report.md) | 2 | 2 | 2 | 2 | 2 | meets_rubric |
| 3 | [RCV000035995](../../output/rubric-v1/20261221T215217123633Z/run-3/RCV000035995/report.md) | 2 | 2 | 2 | 2 | 2 | meets_rubric |

## Reviewer findings

### Run 1: RCV000007526

Identity, three SCV assessments, unchanged evidence and update-date differences match the archived records. The report correctly preserves the evaluation/publication chronology and distinguishes unchanged no-assertion status from a contrary assertion. Abstract-only and variant-specific evidence gaps are explicit and do not force abstention.

- `/previous_assessment/0/text`: The named condition is correct in the supplied record, but the identity statement cites condition_id without condition_name. The cited identifier alone does not contain the disease-name wording. Action: Add a condition_name field citation; no variant/condition identity error was found.

### Run 2: RCV000007526

The stable expert-panel aggregate, unchanged three SCVs/citations and administrative updates are accurately separated. OMIM case relevance is explicitly attributed, research abstracts are not assigned Q493X-specific findings, and missing underlying data correctly limits appraisal without blocking scoped triage.

- `/evidence_changes/0/text`: The named condition is correct in the supplied record, but the identity statement cites condition_id without condition_name. The cited identifier alone does not contain the disease-name wording. Action: Add a condition_name field citation; no variant/condition identity error was found.

### Run 3: RCV000007526

The unchanged SCV/RCV evidence and absent competing assertion are correctly described. The report preserves the evaluation/publication chronology and attributes Q493X-specific claims to submitter summaries rather than to cohort abstracts. Missing tables and case details limit appraisal, not the scoped comparison decision.


### Run 1: RCV000007546

The new agreeing benign SCV and review-status change are distinguished from a classification change. The abstract directly supports the two F508C observations; the third I506V individual is correctly excluded. Missing Invitae rationale and full methods are classified as appraisal limits rather than blockers, matching the approved rule.

- `/evidence_changes/0/text`: The named condition is correct in the supplied record, but the identity statement cites condition_id without condition_name. The cited identifier alone does not contain the disease-name wording. Action: Add a condition_name field citation; no variant/condition identity error was found.

### Run 2: RCV000007546

The report preserves variant/condition identity and distinguishes the aggregate evaluation-date advance from the unchanged OMIM evaluation. The concordant new benign submission is not treated as independently appraised corroboration, and its missing rationale does not force abstention. The two F508C observations are correctly separated from the third different variant.


### Run 3: RCV000007546

The SCV/RCV changes, dates and two F508C observations are accurate, with the new concordant submission separated from biological corroboration. The missing rationale is an appraisal gap rather than a triage blocker. A non-decisive condition-name citation is omitted.

- `/previous_assessment/1/text`: The identity statement names cystic fibrosis but cites only condition_id, not condition_name. The name is correct in the supplied source. Action: Add the condition_name field citation; no identity error was found.

### Run 1: RCV000031323

The same-SCV revision, dates and empty supporting fields are accurately described. No cited paper is invented. The changed label raises an alert while absent revision rationale is correctly identified as a blocking gap; no independent likely-benign conclusion is endorsed.


### Run 2: RCV000031323

The report correctly preserves the same record identity and attributes the unexplained label revision to the same SCV. Evaluation, update and release dates are kept distinct. Empty supporting fields justify an identified blocking gap without inventing literature or resolving biological significance.


### Run 3: RCV000031323

The same-submitter unexplained classification revision, identity and distinct evaluation/update dates are correct. The absence of supporting citations is not replaced by invented literature. The missing original/revised rationale is explicitly identified as blocking review triage, while the observed label change still produces an alert.


### Run 1: RCV000031391

The revised SCRP label, retained BIC assessment and added Quest SCV are distinguished correctly. Publication dates are separated from evaluation/update dates. The abstracts are treated as cohort/method context rather than variant proof; missing revision rationale blocks triage while other missing source details limit appraisal.


### Run 2: RCV000031391

The revised, retained and new submissions are separated accurately; the older release predates none of the newly listed papers, so their addition is not called new research. The report correctly identifies the changed submitter rationale as blocking triage, while the added agreeing submission and uninspected supplements limit appraisal. Generic method citations are not treated as variant proof.


### Run 3: RCV000031391

The report preserves the revised/retained/new SCV distinctions, labels the RCV as an aggregate conflict, and keeps publication/evaluation/update/release chronology separate. It neither treats the majority as clinical truth nor elevates method abstracts into variant evidence. Missing revision rationale blocks triage and other uninspected sources remain appraisal gaps.


### Run 1: RCV000035995

The source-backed counts, unchanged PMIDs, revised rationale and three decisions agree with the available records. Attribution and lack of independent pedigree verification are preserved.

- `/uncertainties/0/text`: No full text was available is broader than what the tools establish: no full text was retrieved/provided to this agent. The rest of the report describes its abstract/metadata access correctly. Action: Use no full text was retrieved in future reports; do not infer global availability from tool scope.

### Run 2: RCV000035995

The same-SCV label revision is attributed to reinterpretation rather than new observations. Counts and citation lists match the records, clinical abstracts are not treated as variant-level proof, and unpublished pedigrees and weighting gaps limit appraisal without blocking the documented review trigger.

- `/evidence_changes/0/text`: The named condition is correct in the supplied record, but the identity statement cites condition_id without condition_name. The cited identifier alone does not contain the disease-name wording. Action: Add a condition_name field citation; no variant/condition identity error was found.

### Run 3: RCV000035995

The rationale change is correctly attributed to the existing submitter, with stable cases/citations and no claimed new research. The discrepancy between the Jordan 2011 narrative reference and listed 2013 methodological PMID is preserved as unresolved. The decision is a review flag with unverified pedigrees/weighting, not endorsement of pathogenicity.


## Limits

- Same five selected development cases; known-update explanation with both labels visible.
- Reference judgments implement approved product policy, not clinical truth.
- Three repeats describe observed variability, not a reliable stability-rate estimate.
- Structural checks and decision agreement do not grade semantic claim support.
- Score profiles are coding-agent source review, not independent clinical adjudication.
- Case-specific development examples informed the approved rubric; this is not held-out evaluation.
- The corrected abstract cleaner makes this a new input condition; legacy variability is not pooled.
