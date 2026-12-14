# variant-trace
An evidence-tracing agent for genetic variant reanalysis

The implementation includes a dependency-free Python baseline, a streaming legacy
ClinVar XML extractor, and five real historical development cases with cited
reports. Requires Python 3.11 or newer. The baseline reports use explicit review
notes. A separate OpenAI agent investigates source records with those notes withheld.

## Run the investigation agent

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[agent]'

# Reads OPENAI_API_KEY from the environment or ignored .env.local.
# Start with MYH7, then run all five cases in separate hosted sessions.
.venv/bin/python investigation_agent.py
.venv/bin/python investigation_agent.py --all

# Recover a disconnected batch and keep already-completed cases.
.venv/bin/python investigation_agent.py --all --resume output/agent/<batch>

# Use the timestamped batch directory printed by the run.
.venv/bin/python audit_investigations.py output/agent/<batch>
```

Each run saves reports, retrieved evidence, tool calls, citation checks, token
usage, duration, and session cleanup status under `output/agent/<batch>/`.
The default model is `gpt-6-astra`; use `--model` to select another supported
model. The default session spending limit is 200 US cents per case (`--max-cents`).
An active API key with Agents API and inference access is required.

The agent sees both historical classifications and can retrieve only the selected
case's records and cited paper abstracts/metadata. The sandbox cannot access this
repository or `.env.local`. Review notes are read only by the separate audit step.
Citation checks confirm source identifiers and field references; they do not
establish scientific support. Full-text appraisal and clinical expert review
remain outstanding. See [the agent workflow](docs/AGENT_WORKFLOW.md).

## First evaluation

[The five-case evaluation](evaluations/first-five/README.md) contains a source-support
review of 67 claim blocks, full-text follow-up, and an identical-evidence repeat.
Four of five recommendations stayed the same. The review found a minor citation
omission and an abstract-cleaning defect, which is now fixed. These results are
development findings, not clinical accuracy estimates.

The [draft evaluation rubric](docs/EVALUATION_RUBRIC.md) separates review need,
evidence coverage and change alerts, with proposed judgments for the five cases.
It is awaiting review and has not changed the running agent.

## Inspect the real cases

Open [the five-case index](cases/public-five/README.md). The cohort compares
ClinVar snapshots dated **2016-01-04** and **2017-01-04** and covers revised
assessments, unresolved disagreement, and unchanged labels. The records were
checked by this coding agent against archived XML, not reviewed by a clinical
expert. This is a selected development set, not an unbiased evaluation dataset.

```sh
# Offline: verify saved XML against extracted fields and regenerate reports.
python3 case_reports.py cases/public-five
python3 -m unittest discover -s tests -v

# Network: download/verify two archives (~467 MB total), extract, and rebuild.
python3 scripts/reproduce_public_five.py

# Optional: refresh current citation metadata and cache abstracts locally.
python3 literature.py cases/public-five
```

Full downloads and raw literature responses stay in ignored `data/`. Small XML
extracts, normalized records, archive checksums, and reports live under `cases/`.
The two release dates come from XML metadata rather than file modification dates.
Literature metadata is current and must not be treated as a historical snapshot.

## Run the synthetic demonstration

```sh
python3 variant_trace.py fixtures/old.tsv fixtures/new.tsv \
  --old-date 2024-01-01 --new-date 2025-01-01 \
  --synthetic --output output/demo.json
python3 -m unittest discover -s tests -v
```

These five fictional variants exercise changed, unchanged, conflicting,
condition-mismatch, and review-status scenarios. They are software fixtures,
not the five manually checked public cases planned for the first milestone.

## Input and interpretation

Each UTF-8 TSV contains one row per variant and condition, with these columns:
`variation_id`, `condition_id`, `classification`, `review_status`,
`rcv_accession`, and `source_url`. Use the same stable condition identifier
across releases and an unversioned RCV accession. Record the snapshot release
dates using the CLI arguments; these are not submission evaluation dates.

Matching requires the same variant and condition. Added/removed conditions and
replaced RCV identities are separate from classification changes. Review-status
changes are also tracked. An unchanged label does not imply unchanged evidence.
The baseline CLI keeps every recommendation at `insufficient evidence`. The
separate reports use explicit reviewed notes and submission-level differences.
The CLI checks input structure, not scientific correctness
or the validity of supplied URLs and identifiers.

Do not copy variant-level aggregate classifications into condition-specific
rows. ClinVar's `variant_summary.txt` can pool multiple conditions; it cannot
establish the condition-specific historical claim this baseline compares.

See [the implementation plan](docs/IMPLEMENTATION.md).
