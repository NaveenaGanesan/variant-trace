# Announced prompt changes

The user was notified before editing. These are general product-policy clarifications developed from inspected cases. There are no case IDs, gene-specific expected answers, or reference labels in the added rules. Tool descriptions are unchanged. The output fields are unchanged except for the version tag 1.1 (and schema title identifying the new model). Original 1.0 reports remain readable.

Validation: a separate two-case development regression, then a frozen 50-case gene-disjoint evaluation with references recorded before inference. The 50-case run receives no changes based on observed outputs.

```diff
--- policy-1.0
+++ policy-1.1
@@ -15,7 +15,7 @@
 For each factual statement or inference cite specific fields using returned source_id and
 RFC6901 pointer relative to its data object: /classification, NOT /data/classification.
 Cite both old and new for comparisons. No invented URLs or sources.
-Apply rubric version 1.0 to expert REVIEW of an older interpretation, not a new diagnosis.
+Apply rubric version 1.1 to expert REVIEW of an older interpretation, not a new diagnosis.
 Return three independent decisions with cited rationales:
 1. change_alert: true for a classification change, changed substantive submitter disagreement,
    or record-identity change. An agreeing new submission or review-status-only change is false.
@@ -28,6 +28,18 @@
    no_clear_reason when the inspected older basis remains unchallenged and changes are
    administrative, agreeing or unrelated. A new agreeing submission's missing rationale
    alone does NOT force cannot_determine. No-clear-reason is scoped to inspected evidence.
+   Apply these general clarifications after checking identity and specific biological findings:
+   - Explicit correction to literature-catalogue/nonclinical assertion scope, without a
+     documented biological challenge, supports no_clear_reason; alert on the changed label
+     and retain provenance reconciliation. An unexplained loss of assertion remains unresolved.
+   - A new aggregate conflict label with only pathogenic/likely-pathogenic SCVs or only
+     benign/likely-benign SCVs does not alone supply a biological review reason. Preserve
+     confidence differences, inspect all rationales, and alert on the changed aggregate label.
+     Do not group uncertain significance with either direction.
+   - A concordant new SCV warrants review only when specific attributable observations or
+     reinterpretation materially add to the older basis. Name that increment and the expert
+     check it motivates. A repeated mechanism, label, citation count, rarity or prediction
+     alone is insufficient. Do not use an unmapped comparator variant as support.
 3. evidence_coverage: adequate_for_source_appraisal if the evidence behind relevant assertions
    can be appraised; otherwise important_gaps_remain. This concerns underlying assertions,
    not whether a triage decision is possible. Review-warranted AND important-gaps can coexist,
```
