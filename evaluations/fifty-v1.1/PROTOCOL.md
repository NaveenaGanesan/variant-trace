# Prespecified 50-case evaluation — policy 1.1

Write this protocol before inspecting the new candidate corpus or model outputs. Use the same archived ClinVar releases (2016-01-04 and 2017-01-04); this is a known-update explanation task with both classifications visible.

Exclude all six initially screened genes and every gene, variation ID, and RCV from the five- and 20-case cohorts. Select matching single-SNV, single-MedGen-condition, germline record pairs; exclude somatic origins, identity mismatches, and records without shared genomic representation.

Candidate gene pool set prospectively: ACADM ACADVL ACTC1 ALDH7A1 ALPL AR ARSA BCKDHA BCKDHB BTD CACNA1A CACNA1C CALM1 CDH1 CDKL5 COL1A1 COL1A2 COL3A1 CRYAB CYP21A2 DMD DSC2 DSG2 DSP ENG F8 F9 FAH FGFR2 FGFR3 FLCN GAA GALT GBA GLA GLDC HBA1 HBA2 HCN4 HEXA HFE HNF1A IDS IDUA JUP KCNJ2 LAMP2 LMNA MEN1 MTM1 MUTYH MYBPC3 NEXN NF1 NF2 OTC PHEX PKD1 PKD2 PKP2 PLN PLOD1 PTCH1 RB1 RYR2 SCN1A SCN2A SCN1B SCN4B SMN1 SOD1 STK11 TNNC1 TNNI3 TNNT2 TSC1 USH2A VHL WFS1 WT1.

Strata, in fixed greedy selection order:

- 10 changed substantive classifications with a newly added/changed explanatory narrative of at least 120 characters containing a family, affected/patient/case, functional, segregation, RNA or splicing term. Exclude aggregate conflict/not-provided labels.
- 10 stable aggregate classifications with a new concordant SCV carrying such a narrative. Concordance requires a shared pathogenic/likely-pathogenic or benign/likely-benign direction, or identical VUS labels. These are source-feature sampling proxies, not predefined positive answers.
- 10 changed substantive classifications with no such new explanatory narrative, excluding conflict/not-provided labels.
- 5 stable pathogenic/likely-pathogenic controls with identical SCV accession, label, rationale and citation sets, ignoring administrative versions/dates.
- 5 stable benign/likely-benign/VUS controls under the same invariance rule.
- 5 newly conflicting aggregate labels whose complete SCVs are same-direction pathogenic/likely-pathogenic or benign/likely-benign, without new qualifying narrative.
- 5 explicitly explained literature-catalogue scope corrections to not-provided.

Rank within each stratum by SHA256 of `variant-trace-fifty-v1.1:<RCV>`. Take at most three cases per gene and one per variation ID. Fail rather than silently relax quotas; document any amendment before inference. Do not replace cases after reference review or model outputs.

Before inference, a coding agent source-reviews every selected pair and retrieved cited material, records provisional policy references, decisive citations and acceptable alternatives, and leaves unresolved decisions explicitly unscored. This is not independent clinical adjudication. Do not expose references or notes to model tools. Sampling features do not replace source review or determine clinical truth.

Freeze policy 1.1, schema, prompt, code, model gpt-6-astra, low reasoning, source payloads and references. One session per case, 200-cent cap, at most two concurrent sessions. No test-driven tuning or blind resubmissions. All failures remain in the 50-case denominator. Report source-support profiles, decision agreement with provisional references, missed review flags, unnecessary flags on controls, abstentions, retrieval/validation failures, observed token usage, runtime and limitations. Do not report clinical sensitivity/specificity or general population accuracy. Cases are separate from development and gene-disjoint, but historical release and model-pretraining independence are not established. Evidence-removal experiments remain paused.

## Source-availability amendment before inference

The initial selection failed because only seven source-eligible reasoned-change pairs exist in the fixed candidate pool. The effective quotas are seven reasoned changes and thirteen unexplained changes; all other quotas, the ranking seed, exclusions and cap remain unchanged. Total remains 50. This amendment was made before final case selection, reference decisions or any new-case inference. See sampling-amendment.json for the original protocol hash and observed pool counts. No replacement or outcome-based selection is permitted.
