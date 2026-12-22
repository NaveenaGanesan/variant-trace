# variant-trace
An evidence-tracing agent for genetic variant reanalysis

The implementation includes a dependency-free Python baseline, a streaming legacy
ClinVar XML extractor, and five real historical development cases with cited
reports. Requires Python 3.11 or newer. The baseline reports use explicit review
notes. A separate OpenAI agent investigates source records with those notes withheld.

## Open the case explorer

```sh
python3 demo_server.py
```

Open **http://127.0.0.1:8000** to explore the saved 50-case dataset. Search and
filter cases, compare dated records, inspect citations, read evidence gaps, and
switch between original and corrected reports. No API key or model inference is
required. The static server exposes only the demo directory on localhost.
See [demo setup and verification](web/README.md).

## UI preview

Browse the saved cases, compare historical assessments, and read what changed.
This example keeps the same classification while adding evidence that warrants review.

![Case explorer showing search and filters, the MYBPC3 historical comparison, and cited reasoning](docs/images/case-explorer.png)

Open a citation to inspect the exact saved source field behind a report statement.

![Source inspector showing a 2017 ClinVar submitter comment and its field pointer](docs/images/source-evidence.png)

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

The historical evaluation used [rubric 1.0](docs/EVALUATION_RUBRIC.md).
New runs use [rubric 1.1](docs/EVALUATION_RUBRIC_V1_1.md), which adds the approved
general reference-policy clarifications and preserves version-1.0 reports.
New reports separate review need, evidence coverage and change alerts, and explain
whether each missing item blocks triage or only limits evidence appraisal. Legacy
reports retain their original schema and labels.

```sh
# Three runs per development case, with frozen corrected evidence and settings.
.venv/bin/python rubric_suite.py

# Reconcile an interrupted suite without repeating completed sessions.
.venv/bin/python rubric_suite.py --resume output/rubric-v1/<suite>
```

The suite checks model/prompt/schema/code hashes and identical evidence across
trials. Structural validation and agreement with approved development decisions
remain separate from source-support review and clinical expert adjudication.
The [rubric 1.0 results](evaluations/rubric-v1/README.md) include all 15 report
profiles: the three decisions stayed unchanged across all trials for each case;
nine reports meet the rubric and six need minor citation or wording corrections.
Those six now have [explicitly edited copies](evaluations/rubric-v1/corrections/README.md);
the original model outputs and evaluation scores remain unchanged.

## Separate evaluation

The [separate 20-case evaluation](evaluations/separate-test/README.md) used
predefined deterministic selection rules across 13 genes excluded from development.
The approved prompt, schema, model settings and source payloads were frozen for
one pass: **18 reports completed and two failed validation**. The failures exposed
a mismatch between narrative-only PMID mentions, the structured citation retrieval
allowlist and report validation. They remain failures in the original results.

All 10 completed, scored review decisions agreed with provisional references;
nine of the 20 reference decisions were unresolved before inference and remain
unscored. Source review found six limited citation or access-wording defects.
References and source grades come from the coding agent; clinical expert review
is pending. See [findings and next steps](evaluations/separate-test/FINDINGS.md).

```sh
# Inspect the selection and references before starting any new evaluation.
cat evaluations/separate-test/PROTOCOL.md

# A new paid run of these already-inspected cases is regression/development work.
.venv/bin/python separate_test.py

# Audit only a run whose frozen implementation matches the current code.
.venv/bin/python evaluate_separate_test.py output/separate-test/<run>
```

Original hosted-run artifacts remain in ignored local `output/`; tracked summaries
retain hashes and the small archived source extracts. Evidence-removal experiments
remain paused.

The [citation repair](evaluations/citation-repair/README.md) now finds explicit
narrative PMIDs and PubMed links through the same inventory used by retrieval,
bibliography generation and validation. A retrieval/validation regression checked
all 20 existing cases and 30 papers, including five previously omitted IDs, without
model inference. Original evaluation failures and scores are unchanged. Old frozen
runs require their original implementation; the archived pre-repair code is
retained alongside the preservation manifest.

The [original reference-policy draft](docs/REFERENCE_POLICY_PROPOSAL.md) and
[nine source-pinned proposals](evaluations/reference-policy-v1.1/README.md) are
preserved as post-test development artifacts. The user subsequently approved
proceeding with those general product-policy rules; activation is recorded in
[policy 1.1](evaluations/policy-v1.1/activation.json). This does not change the
original test references or imply clinical adjudication. The version-1.1 prompt
adds the three general rules, and its report schema uses a distinct version tag.

The [two-case regression](evaluations/policy-v1.1/regression/README.md) completed
with repaired paper retrieval and both provisional review decisions matched.
The [50-case cohort](cases/fifty-v1.1/README.md) excludes all previously used genes
and variants. Its [completed evaluation](evaluations/fifty-v1.1/README.md) produced
50 reports with no pipeline failures: 46 scored decisions matched provisional
references and four remained unscored. Source review found 23 limited citation or
access-wording defects and one frozen reference-rationale defect; these results
are not independent clinical accuracy estimates. See [the findings](evaluations/fifty-v1.1/FINDINGS.md).
The 23 minor report defects now have [labeled corrected copies](evaluations/fifty-v1.1/corrections/README.md),
with verified source citations and an edit manifest. Original outputs, decision
labels and scores remain unchanged; the separate reference-explanation correction
is retained as a post-audit supplement.

```sh
# Offline, using the separate hash-verified bibliography cache from the repair.
.venv/bin/python verify_citation_repair.py

# Network: populate a separate cache without replacing the old test bibliography.
.venv/bin/python literature.py cases/separate-twenty \
  --cache data/literature/citation-repair \
  --metadata data/literature/citation-repair/literature.json
```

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
