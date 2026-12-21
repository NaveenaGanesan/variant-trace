# Separate test-set protocol — frozen before case selection

Task: explain known updates in the January 2016 and January 2017 ClinVar archives.
Both classifications are visible. This is not prospective classification or an
independent clinical-accuracy benchmark.

Select 20 cases without using any new model outputs:

- 6 changed classifications whose later label is not an aggregate conflict.
- 4 cases that newly acquire an aggregate conflict label.
- 5 unchanged pathogenic/likely-pathogenic classifications.
- 5 unchanged benign/likely-benign/uncertain classifications.

Use only matched single-nucleotide, single-condition records with the same RCV,
variation, allele and MedGen IDs and a shared genomic representation. Require
germline observations and exclude records containing somatic origins. Exclude all
six genes screened during development: BRCA1, BRCA2, CFTR, LDLR, MYH7, SCN5A.
Use at most two cases per gene and at most one case per variation ID.

Candidate gene pool, set before inspecting candidates: HBB, HBA1, HBA2, GJB2, PAH,
FBN1, KCNQ1, KCNH2, RYR2, RET, PTEN, TP53, MLH1, MSH2, MSH6, APC, MUTYH, TSC1,
TSC2, USH2A, ATP7B, MEFV, PKD1, PKD2.

Within each stratum rank by SHA-256 of `variant-trace-separate-v1:<RCV accession>`.
Select greedily in the stratum order above, respecting the per-gene and per-variant
caps. Fail visibly if the requested counts cannot be met; do not silently change
the protocol after seeing outcomes. Preserve counts and any rejected selections.

Review source records and write policy-reference judgments before inference.
References are coding-agent source judgments, not independent expert labels.
Mark unresolved reference decisions as unscored. Reference status and source
citations must not be exposed through agent tools or prompts.

Freeze rubric 1.0, the existing prompt, schema, requested model, reasoning settings,
code and corrected paper payloads. Run once per case, with the existing 200-cent
session limit. A failed run remains a failure; reconcile disconnected sessions
without silently resubmitting input. Do not tune after observing test outputs.

Report completion/failure counts, structural citation checks, source-support
review, decision agreement with provisional policy references, false review flags
on the reference no-clear-reason controls, abstentions, runtime, available token
usage and remaining evidence gaps. Do not infer API cost without a verified price
schedule and complete billable usage. No claim of clinical sensitivity/specificity
or reliable population accuracy is justified by this selected sample.

These cases are separate from development and gene-disjoint, but use the same
historical releases and may have appeared in model pretraining. Independence from
model prior knowledge and clinical truth are not established.
