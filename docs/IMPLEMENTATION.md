# First milestone implementation

This document records the original five-case milestone. For current policy-1.1
setup, the 50-case demo and software checks, use the [main README](../README.md).
See [historical workflows](HISTORICAL_WORKFLOWS.md) for later evaluations and
reproduction constraints. The follow-up steps below are historical planning notes.

## Implemented

- Standard-library CLI with explicit snapshot dates and SHA-256 provenance.
- Strict variant/condition matching and duplicate rejection.
- Classification, review-status, record identity, and added/removed comparisons.
- Five synthetic scenarios and tests for false matches and malformed inputs.
- Checksum-verified January 2016 and January 2017 legacy RCV archives.
- Streaming single-variant/single-condition SNV extraction, with submission
  versions, evaluation dates, narratives, citations, and genomic identity.
- Five public cases with source XML, normalized records, submission diffs, and
  cited Markdown reports in `cases/public-five/`.
- Citation metadata retrieval with locally cached abstracts; this is a bibliography,
  not an automated assessment of variant-specific paper relevance.

The historical records and review notes were inspected by the coding agent;
independent clinical expert adjudication is still outstanding. Recommendations
are explicit annotations, not autonomous model outputs. A separate hosted agent
workflow is implemented and has completed live five-case runs. Rubric version 1.0
now separates review need, evidence coverage and change alerts. See
[agent workflow](AGENT_WORKFLOW.md).

## Historical cohort workflow

The steps below are now implemented for the five-case cohort. Full-text evidence
appraisal and independent expert review remain follow-up work.

1. Select two immutable dated ClinVar releases. Record original archive URLs,
   release dates, downloaded-file hashes, and retrieval timestamps in a manifest.
2. Extract condition-specific RCV records from both releases. Preserve the
   variant ID, condition identifiers, RCV version, classification, review status,
   SCV submissions and versions, evaluation dates, and cited PubMed IDs.
   The TSV remains the baseline intermediate format. `clinvar_archive.py` parses
   the legacy `ReleaseSet/ClinVarSet` format; newer RCV schemas are unsupported.
3. Pick five small-variant cases: at least one changed classification, one
   unchanged control, and one disagreement. Verify each against the dated source
   records. Do not select cases solely because the current label looks useful.
4. Populate the TSVs with verified condition-specific values. Keep original
   versions and detailed provenance in the case manifest; use unversioned RCV
   IDs in the comparison key to permit comparing revisions of the same record.
5. Create one evidence report per case, linking claims to dated records or papers.
   Include previous assessment, new evidence, weakening/conflicting evidence,
   recommendation, and uncertainty. A database label change alone is not an
   explanation for why a variant deserves review.

## Agent and evaluation follow-up

Add record and paper retrieval only after verifying the source pipeline. Begin
with explanation of known updates, explicitly exposing both classifications.
Independent flagging needs a separate evidence cutoff and hidden newer labels.
Track citation support, false flags on controls, uncertainty, cost, and runtime.
Five development cases cannot support a broad accuracy claim.

## Sources checked during implementation

- [NCBI ClinVar file guide](https://www.ncbi.nlm.nih.gov/clinvar/docs/ftp_primer/)
- [ClinVar identifiers](https://www.ncbi.nlm.nih.gov/clinvar/docs/identifiers/)
- [Dated tab-delimited archive](https://ftp.ncbi.nlm.nih.gov/pub/clinvar/tab_delimited/archive/)

## Next implementation work

Run the tool-driven investigation agent and evaluate its outputs against these
checked records and explicit notes. Retrieve full-text evidence where available,
assess variant-level relevance, and distinguish database-update dates from actual
evidence availability. Add independent expert review before treating the notes
as reference labels. Then expand beyond this selected five-case development set.

Historical archives were chosen to make the first pipeline practical. They are
not assertions about present-day classifications. No current patient inference,
model training, independent flagging evaluation, or performance claim is made.
