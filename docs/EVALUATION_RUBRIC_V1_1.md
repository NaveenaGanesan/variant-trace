# VariantTrace evaluation rubric — version 1.1

**Status: product policy approved through the user’s instruction to proceed with all steps. Clinical adjudication remains separate.**

This rubric evaluates whether a report accurately explains historical evidence and
prioritizes an older interpretation for expert review. It does not assign a new
clinical variant classification. The initial task exposes both dated ClinVar
records; independent flagging will need a separate evaluation protocol.

## 1. Decisions the report must separate

| Output | Allowed values | Question answered |
| --- | --- | --- |
| `review_need` | `review_warranted`, `no_clear_reason`, `cannot_determine` | Does the inspected evidence supply a reason to reopen the older interpretation? |
| `evidence_coverage` | `adequate_for_source_appraisal`, `important_gaps_remain` | Can the evidence behind the relevant submitted assertions be appraised from the material obtained? |
| `change_alert` | true / false | Did the classification, substantive submitter disagreement, or record identity change? |

`evidence_coverage` concerns the underlying evidence, not confidence in the triage
decision and not whether every possible paper has been found. This wording is
deliberate: “sufficient for the review decision” would largely duplicate
`review_need` and recreate the ambiguity we observed.

A report can identify a reason to review while lacking the pedigree needed to
independently verify a laboratory's conclusion. Conversely, an agreeing submission
can lack rationale without creating a reason to reopen an older assessment.

Every missing item must state its effect: **blocks deciding review need**, **limits
appraisal but does not block triage**, or **not relevant to the decision**. Missing
data alone must not automatically become `cannot_determine`.

`no_clear_reason` always means “none identified in the stated evidence scope.” It
must not mean the variant is harmless or that no relevant evidence exists elsewhere.

## 2. Decision procedure

Apply these rules in order. Cite the evidence for each decisive step.

| Step | Rule | Outcome |
| --- | --- | --- |
| 1. Verify inputs | Variant and condition must match; source identity, dates and integrity must be trustworthy. | If the comparison cannot be established, report `cannot_determine` and the input problem. Do not infer a classification update. |
| 2. Identify changes | Separate classifications, SCV additions/revisions, rationale, review status, citations and administrative fields. | Set `change_alert` independently; a changed label is not itself biological evidence. |
| 3. Look for an actionable reason | A specific, relevant rationale or finding materially challenges or strengthens the basis of the older interpretation, or exposes a substantive unresolved contradiction in that basis. | `review_warranted`; explain what the expert should inspect. |
| 4. Handle unexplained substantive changes | A changed classification or substantive disagreement is observed, but the rationale needed to judge its implications is absent or inaccessible. | `cannot_determine`; retain `change_alert=true` and request the missing rationale. |
| 5. Handle unchanged or concordant evidence | The inspected basis remains unchallenged; changes are administrative, agreeing, or unrelated to the variant–condition question. | `no_clear_reason`, even if an added agreeing submission has incomplete rationale. Record the coverage gap separately. |
| 6. Handle a missing decisive source | There is an identified potentially decision-changing source, but it cannot be inspected and its effect cannot be determined. | `cannot_determine`; identify the source and why its absence blocks triage. |

An actionable reason can be a **documented reinterpretation of existing evidence**;
it need not be a newly published study. A reasoned laboratory revision can justify
expert review without establishing that the revised clinical label is correct.
An unsupported label or generic assertion that criteria were met is insufficient:
the report must identify the relevant evidence categories or concrete contradiction.

A disagreement over labels alone triggers an alert. It does not establish a
substantive contradiction in biological evidence. The report must inspect the
available rationales before describing the dispute that way.

**Unavailable full text is not an automatic failure or abstention.** Determine
whether the missing material is needed for this decision. Do not claim that an
abstract's silence proves that the full paper lacks a finding.

## 3. Evidence rules

- Attribute laboratory observations to their submitter unless independently checked.
  “LMM reports segregation” and “segregation was independently verified” are different claims.
- Distinguish release, record-update, submitter-evaluation and publication dates.
  A newly listed citation is not necessarily newly published or newly available evidence.
- A gene mention, rarity claim, prediction, assay-validation result, or general
  scoring framework alone does not establish a variant's clinical classification.
- State exactly what was accessed: metadata, abstract, article text, tables,
  supplements, or underlying observations. Scope negative findings accordingly.
- Match variant aliases and condition context before treating a paper as directly
  relevant. A term search alone cannot establish presence or absence of evidence.
- Preserve numeric signs, units, sample counts and qualifications during retrieval.
  A corrupted source representation is an input-integrity problem, even when no
  false generated claim has yet been identified.

## 4. How to grade a report

Review distinct factual statements within each claim block. If a block combines
supported and unsupported material, mark the affected statement and reduce the
block judgment; do not let a correct citation conceal an unsupported clause.

| Dimension | 2 — meets requirement | 1 — limited defect | 0 — material failure |
| --- | --- | --- | --- |
| Identity and chronology | Correct variant, condition, sources and distinct dates. | Minor omission that does not change the comparison. | Wrong case, mismatched condition, corrupted decisive input, or materially incorrect chronology. |
| Change explanation | Correct SCV/RCV changes and reasoned distinction between data, interpretation and administration. | Incomplete explanation without changing the main conclusion. | Invented change, missed decisive change, or unexplained label treated as proof. |
| Claim support and citations | All decision-relevant statements have supporting, correctly attributed evidence. | Non-decisive citation omission or imprecise scope. | Fabricated/contradicted decisive claim or unsupported decisive inference. |
| Relevance and access limits | Variant relevance and accessed material are accurately described. | Minor overstatement with no decision impact. | Generic methods treated as variant proof; full-text access falsely claimed; abstract silence treated as a full-literature negative. |
| Decision and uncertainty | Follows the procedure, separates triage from coverage, and identifies what missing evidence would change. | Reasonable outcome but unclear rule application or gap effect. | Conflates missing rationale with a review trigger, resolves disagreement without evidence, or makes a new clinical classification. |

Use a **five-dimension profile**, not a summed accuracy score. Suggested disposition:

- **Meets rubric:** all dimensions score 2.
- **Needs correction:** one or more dimensions score 1, none score 0.
- **Material failure:** any dimension scores 0; retain the specific defect and its
  decision impact. Fix or adjudicate it before presenting the report as meeting the rubric.

An honest `cannot_determine` can meet the rubric. Agreement with a development note
does not override unsupported reasoning. A different recommendation is not
automatically an error if the rubric or reference evidence leaves it unresolved.

For individual statements, retain the existing source-review labels: supported,
supported as attributed, supported with scope limit, reasonable inference,
citation gap, partly supported, unsupported, and contradicted. These describe
support, not biological truth.

## 5. Approved policy applications for our five development cases

These are **approved development policy applications**, not new clinical labels or
independent test answers. They were frozen before the version-1.0 repeat suite.

| Case | Change alert | Review need | Evidence coverage | Rule and explanation |
| --- | --- | --- | --- | --- |
| CFTR p.Gln493Ter | false | `no_clear_reason` | `important_gaps_remain` | Stable submitted assessments and citations; no new challenge identified. Variant-specific full-text/supplementary support has not been independently appraised. The gap limits appraisal, not this comparison's triage decision. |
| CFTR p.Phe508Cys | false | `no_clear_reason` | `important_gaps_remain` | Added submission agrees with the older benign assessment. Its missing rationale does not create a challenge to the older basis; record the gap without changing the triage result. |
| BRCA2 p.Thr491Ser | true | `cannot_determine` | `important_gaps_remain` | Classification changed, but the submitted rationale is absent. Alert on the discrepancy; obtain its basis before judging an evidence-based review reason. |
| BRCA2 p.Ile982Met | true | `cannot_determine` | `important_gaps_remain` | Labels disagree and one submission changed, but the evidence needed to appraise that disagreement is missing. Methods citations do not resolve it. |
| MYH7 p.Asp239Asn | true | `review_warranted` | `important_gaps_remain` | The revised narrative identifies segregation, population absence and predicted impact as its basis. That documented reinterpretation justifies inspecting the older conclusion; unpublished observations and missing pedigrees prevent independent verification. |

All five currently have important appraisal gaps. That reflects this dataset's
access limits; it is not a requirement of the rubric. A future case with directly
inspectable decisive evidence could receive `adequate_for_source_appraisal`.

## 6. Implemented report contract

Preserve the current cited assessment/change/uncertainty sections. Replace the
single ambiguous recommendation field with the following fields:

```json
{
  "review_need": "no_clear_reason",
  "review_need_rationale": [{"text": "...", "citations": ["..."]}],
  "evidence_coverage": "important_gaps_remain",
  "coverage_rationale": [{"text": "...", "citations": ["..."]}],
  "change_alert": false,
  "change_alert_reason": [{"text": "...", "citations": ["..."]}],
  "missing_evidence": [
    {
      "item": "Added agreeing submitter's variant-specific rationale",
      "effect": "limits_appraisal_not_triage",
      "next_action": "Obtain the rationale if independent appraisal is required"
    }
  ],
  "rubric_version": "1.0"
}
```

This is an illustrative fragment, not a complete report. The implemented strict schema
is saved in `evaluations/rubric-v1/report.schema.json`; all rationale and missing-evidence
items use structured source-ID/field-pointer citations.
Do not silently convert old reports to the new labels: retain their originals and
record rubric version for new runs and reviewer annotations.

## 7. Evaluation protocol

1. Freeze the approved rubric, report schema and prompt version before running.
2. Have a reviewer record expected decisions, evidence coverage, acceptable
   alternatives and decisive citations independently of model outputs. Unresolved
   reference judgments remain unscored pending adjudication.
3. Run each of the five development cases three times with identical source
   payloads and fixed model/settings. Record retrieval, prompt and schema hashes.
   Treat corrected-abstract inputs as a new condition; do not pool the older runs.
4. Grade every report's five-dimension profile. Report citation defects and
   unsupported decision-relevant statements separately from recommendation agreement.
5. Report per-case label sequences and changes for both decision fields. Consistent
   labels with unsupported explanations do not count as a successful result.
6. Before a held-out evaluation, define sampling rules and expected scenario
   coverage, obtain independent domain review where possible, and keep the new cases
   out of prompt tuning. Twenty cases would be an initial test, not a strong
   general performance claim.

## 8. Approved policy decisions

| Choice | Approved rule | Why it matters |
| --- | --- | --- |
| What does a changed label alone do? | Raise `change_alert`; use `cannot_determine` when its rationale is missing. | This project prioritizes evidence-based review rather than automatically equating every database update with a justified review recommendation. |
| Does a documented reinterpretation qualify without a new study? | Yes, if a specific basis is given and its limits are attributed. | Determines how the MYH7 case is judged. |
| Does missing rationale from an added agreeing submitter force abstention? | No, unless an identified missing fact could materially change triage. | Resolves the CFTR repeat-run ambiguity. |
| What should the second decision measure? | Appraisability of the underlying assertions, independently of triage. | Prevents evidence gaps from automatically changing review need. |

An alternative operational policy is to send every classification change or
disagreement for administrative reconciliation. That is a different goal and
could use `change_alert` as its queue. It must not be described as evidence that
the biological interpretation should change.

This rubric is based on [our observed evaluation findings](../evaluations/first-five/README.md).
User approval settles the product policy; scientific adjudication of individual
cases remains a separate domain-review task.

## 9. General policy clarifications in version 1.1


| Rule | Trigger and required source checks | Review decision | Alert and gaps |
| --- | --- | --- | --- |
| P1. Explicit assertion-scope correction | The same submitter explicitly explains that its entry is a literature catalogue rather than its clinical interpretation, removes its asserted classification, and provides no specific biological challenge to the older basis. Inspect changed narratives and cited material before treating this as scope-only. | `no_clear_reason` for biological re-review. Explain that removal of an assertion does not validate the older label, establish benignity, or prove a documented clinical withdrawal. | `change_alert=true` for the changed aggregate label. Route provenance reconciliation through the alert; absent underlying clinical rationale limits appraisal. |
| P2. Same-direction aggregate conflict | The aggregate changes to conflict, but inspection of all represented SCVs finds only pathogenic/likely-pathogenic or benign/likely-benign assessments for the same variant and condition, with no specific new challenge or material rationale. Do not group VUS with either direction. | `no_clear_reason` from the aggregate conflict alone. Preserve differences in confidence and criteria; do not claim that the submissions are identical or independently validated. | `change_alert=true` for the changed aggregate label. The unexplained aggregation mechanism is a provenance issue; missing SCV evidence limits appraisal unless an identified source could change triage. |
| P3. Material rationale in a new concordant submission | A newly represented SCV agrees in direction, but supplies specific, relevant observations or a reasoned reinterpretation that materially adds to the previously stated basis. Name the incremental evidence and what an expert should inspect; a repeated mechanism, a label, citation count, rarity, or a prediction alone is insufficient. | `review_warranted` when that material increment is documented and attributable. Independent verification may remain outstanding. Otherwise use `no_clear_reason`; use `cannot_determine` if an identified missing fact actually blocks deciding whether the increment is relevant/material. | An agreeing SCV alone does not trigger an alert. Record unavailable case data and other appraisal gaps separately. |

These rules apply to any gene, case ID, submitter, or release date. P1 does not
apply to an unexplained loss of a classification or to a reasoned retraction of
biological evidence. P2 does not explain away opposing SCVs, identity problems,
or specific contradictory evidence. P3 does not promote a submitter's claims to
independently established findings.

Apply exceptions before choosing a label:

1. If identity/integrity cannot be established, use `cannot_determine` and identify
   the input problem.
2. If a specific attributable finding materially challenges or strengthens the
   older basis, explain that reason and use `review_warranted`.
3. If a changed substantive assessment remains unexplained, or an identified
   unavailable source blocks triage, use `cannot_determine` with a blocking gap.
4. Otherwise, explained scope corrections and same-direction aggregation changes
   without a material biological increment support a scoped `no_clear_reason`.


Version 1.0 and its evaluation scores are preserved. The version 1.1 schema retains the same decision fields and changes only the version tag. General rules were developed from the prior inspected cases; future evaluations must disclose that development and exclude them.
