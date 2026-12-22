# Baseline CLI and input format

The standard-library baseline compares two dated variant/condition tables. It is
separate from the model-driven investigation and requires no API key or Python
dependencies. Run the synthetic example from a project checkout:

```sh
python3 scripts/compare_snapshots.py fixtures/old.tsv fixtures/new.tsv \
  --old-date 2024-01-01 --new-date 2025-01-01 \
  --synthetic --output output/demo.json
```

These five fictional variants exercise changed, unchanged, conflicting,
condition-mismatch and review-status scenarios. They are software fixtures,
separate from the historical public cases.

## Input

Each UTF-8 TSV contains one row per variant and condition, with these columns:
`variation_id`, `condition_id`, `classification`, `review_status`,
`rcv_accession`, and `source_url`. See the [example input](../fixtures/old.tsv).
Use the same stable condition identifier across releases and an unversioned RCV
accession. Supply snapshot release dates through the CLI arguments; submission
evaluation dates are different fields.

Matching requires the same variant and condition. Added/removed conditions and
replaced RCV identities are separate from classification changes. Review-status
changes are also tracked. An unchanged label does not imply unchanged evidence.

Do not copy variant-level aggregate classifications into condition-specific rows.
ClinVar's `variant_summary.txt` can pool multiple conditions; it cannot establish
the condition-specific historical claim this baseline compares.

## Interpretation

The baseline keeps every recommendation at `insufficient evidence`. The separate
historical development reports use explicit reviewed notes and submission-level
differences. The CLI checks input structure, not scientific correctness or the
validity of supplied URLs and identifiers.

For the current saved demo, agent setup and evaluation results, return to the
[main README](../README.md).
