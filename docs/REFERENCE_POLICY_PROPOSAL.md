# Reference-policy clarification — draft 1.1

**Status: proposed for user/domain review; not active.** This is a post-test
clarification of three ambiguities in rubric 1.0. It has not changed the agent's
instructions, report schema, approved rubric, or the original 20-case references
and scores. The examples are now development material, not untouched test cases.

The task remains evidence-based triage of an older interpretation. None of the
following rules determines whether a variant is pathogenic or benign. Every
decision must be scoped to the retrieved sources, attributed where necessary,
and accompanied by a separate evidence-coverage decision.

## Proposed general rules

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

## Application to the nine unresolved cases

The [proposed reference supplement](../evaluations/reference-policy-v1.1/proposed-reference.json)
pins each source record and decisive field value. It proposes:

| Group | Cases | Proposed review need | Why |
| --- | --- | --- | --- |
| P1 | KCNH2 RCV000058266 and RCV000058262; KCNQ1 RCV000057688 and RCV000057626 | `no_clear_reason` | The same submitter explicitly adds the literature-catalogue disclaimer. No new biological challenge is documented; the changed label still raises an alert. |
| P2 | MLH1 RCV000018632; ATP7B RCV000029365; MEFV RCV000030182; FBN1 RCV000029737 | `no_clear_reason` | The added SCVs are same-direction, without a new specific biological rationale. Newly listed citations require relevance review; their addition alone does not establish new research or a material finding. |
| P3 | MSH2 RCV000076216 | `review_warranted` | The older narrative states canonical donor-site disruption. The added SCV also attributes the indexed variant to affected individuals and supplies paper IDs/alias information. This is a concrete proposed increment to inspect, not independent confirmation. The inconsistent comparator coordinate is excluded from the supporting basis until mapped. |

All nine proposals retain `important_gaps_remain`. The eight changed aggregate
labels retain `change_alert=true`; the MSH2 same-direction addition retains
`change_alert=false`. These are proposed triage policies, not new classifications.

For MSH2, an expert should verify that the clinical observations refer to the
indexed allele, assess their independence and relevance, and resolve the comparator
mapping. A variant-specific biological inference must not be imported from a
different nucleotide. If the indexed observations cannot be established and their
identity blocks triage, the exception above changes the proposed decision to
`cannot_determine`. The current recommendation is to inspect the specifically
attributed evidence, not to adopt the submitter's clinical conclusion.

## Review and activation

Review P1's separation of provenance reconciliation from biological re-review,
P2's treatment of same-direction confidence differences, and P3's threshold for
material incremental evidence. User approval can settle product policy; source
and clinical expert adjudication remain distinct and must not be implied.

This draft was written after the model's test outputs had been seen. It is not
an independent reference and must not be used to improve the original test score.
Preserve original unresolved references and failures. Any future approved policy,
prompt adaptation and regression evaluation must get a separate version and new
artifacts. Prompt/tool-description changes must be announced before editing;
none are included in this proposal.
