# Investigation agent workflow

Current investigations use policy 1.1 and `CurrentInvestigation`; the current batch
command is `variant-trace-batch`. See the [development guide](DEVELOPMENT.md) for setup and
[historical workflows](HISTORICAL_WORKFLOWS.md) before using older frozen runners.
The five-case and rubric-1.0 sections below describe earlier implementation stages.

## Implementation brief

Confirmed inputs: five condition-specific historical record pairs, archived XML
extracts, upstream hashes, and a citation inventory. Written development notes
exist but are excluded from model inputs and retrieval tools.

The application uses the OpenAI Agents API with an isolated hosted workspace.
Only a short mission file is uploaded. Two application tools provide verified
records (`get_record`) and allowlisted paper abstracts or metadata (`get_paper`).
The model chooses tool calls and writes its own structured explanation; the
application does not insert expected recommendations into its prompt.

Live execution has verified API/model access, tool use, sandbox file operations,
report artifact creation, and the five-case structural audit. Clinical correctness,
expert adjudication, broader performance, and full-text appraisal remain open.
An expired-key authentication response was encountered during initial setup;
the replacement key subsequently started a real hosted session. The first pilot
generated a report but used envelope-relative citation pointers. The application
now canonicalizes that prefix with an audit trail; claim text and source targets
are preserved. Live reports and checks are recorded in timestamped output batches.
The replacement key has now completed real source-retrieval and artifact-generation
runs. A later stream timeout was reconciled against the completed server-side turn,
saved final message, and report artifact without resubmitting the task.

The completed five-case batch is `output/agent/20261213T191032789236Z/`.
All five recommendations agree with the development notes; this is descriptive
agreement on a selected development set, not a clinical accuracy estimate. A
prior MYH7 pilot rejected for pointer formatting used a more conservative
recommendation, showing that review-flag interpretation can vary between runs.
Token usage is recorded when available and otherwise remains null; no precise
total API cost was calculated.

A separate repeat batch and claim-level source review are described in
[the first evaluation](../evaluations/first-five/README.md). The repeat exposed a
review-recommendation ambiguity, and source inspection found an abstract-cleaning
bug. Future runs use an HTML parser and record instruction/schema/implementation
hashes; frozen original and repeat artifacts were preserved.

## Rubric version 1.0 (historical)

The user approved the rubric on December 21, 2026. Generation at that stage used
the strict `RubricInvestigation` schema: `review_need`, `evidence_coverage`, `change_alert`,
separate cited rationales, and missing items with their effects and next actions.
`Investigation` remains the legacy artifact model; `parse_report` dispatches by
version rather than rewriting old reports.

Structural validation rejects an unexplained blocking-gap/decision contradiction,
coverage inconsistent with reported missing items, a missed classification-change
alert, and unsupported source references. These checks cannot prove that a
described gap is genuinely decisive or that a rationale is scientifically sound.

`rubric_suite.py` freezes corrected source payloads, approved development references,
rubric/instruction/schema/implementation hashes, model and reasoning settings
before generation. It executes three trials for each of the five cases, with
each trial in a separate hosted session. Case-specific expected decisions are
used only in the subsequent audit and never exposed through the retrieval tools.
Resuming preserves successful cases and reads persisted server state for an
interrupted turn; it does not silently submit that task again.

## Citation repair after the separate test

`variant_trace.sources.citations` is the shared identifier inventory used by deterministic
reports, bibliography retrieval, the agent allowlist and report validation. It
retains structured IDs and extracts explicit PMID lists and PubMed links from
comments/descriptions. It preserves record-relative JSON pointers and character
offsets; author/year strings, gene coordinates and unmarked numbers do not become
retrieval permissions. IDs are deduplicated while individual mentions are retained.

The `get_record` envelope includes the inventory next to its unchanged `data`
record. Inventory pointers refer to fields inside that record, not to the envelope.
`get_paper` returns `cited_by` provenance alongside access metadata. Citation linkage
does not establish that a paper supports the variant-specific assertion. A paper
assessment still requires retrieval and a citation to that paper; citing only the
submitter's comment cannot masquerade as a paper appraisal. Retrieval failures
and repeat cache calls are logged.

New runs save `citation-inventory.json` and record the citation-policy version and
implementation hash. Suite freezes include that hash. Recovery refuses to apply
a different implementation to an old run. Independent cache metadata can live in
the cache directory, allowing regression retrieval without replacing a frozen
dataset's bibliography.

The [repair regression](../evaluations/citation-repair/README.md) made no new model
runs and preserved original failures. The [policy clarification draft](REFERENCE_POLICY_PROPOSAL.md)
is for review only and is not supplied to the agent. The approved rubric and
prompt/schema/tool-description wording have not changed for this repair.

## Execution

New runs use policy 1.1 and `CurrentInvestigation`, with the same decision fields
and a version-1.1 tag. `RubricInvestigation` remains the version-1.0 reader; both
are handled by `parse_report`. The [announced prompt diff](../evaluations/policy-v1.1/PROMPT_CHANGES.md)
contains only the three general policy clarifications and version update.
`variant-trace-batch` freezes references, corrected inputs, code, model and schema
before submitting cases, retains all failures, and never resubmits an already
recorded case to improve its outcome. The two-case regression and 50-case test
remain separate from the earlier version-1.0 experiments. Historical wrappers
require the matching archived implementation for new version-1.0 inference.

1. Validate the input extraction hash against the archive manifest. Re-parse saved
   XML to confirm normalized fields and match variant, allele, condition, and RCV.
2. Create a hosted session with only `mission.json`, no repository checkout or key.
   Sandbox outbound network is disabled. Application paper retrieval uses a
   hash-verified local bibliography cache or the Europe PMC API.
3. Retrieve both records and every listed citation through typed application tools.
   Save the source payloads and tool calls locally for audit.
4. Produce a structured report with claim-level JSON pointers to retrieved fields.
   Include previous assessment, changes, weakening evidence, uncertainty, paper
   relevance, and recommendation. Both labels are visible; this is not independent
   discovery or prospective review flagging.
5. Write the report inside the sandbox, download the artifact from the completed
   turn, and confirm it matches the structured final response.
6. Normalize an optional tool-envelope `/data/` prefix to data-relative pointers,
   retaining the original artifact and a correction log. Reject wrong classifications, unknown sources, unresolved citation pointers,
   missing record retrieval, and unassessed/unretrieved citations. These checks
   verify structure and traceability, not whether each claim follows from its source.
7. Save the Markdown report and metadata, then request session deletion. Cancel
   unfinished work before deletion; failed cleanup retains the session ID locally.

Every CLI invocation gets a new batch directory, preserving prior successes and
failures. Runs stop at the first failed case, return a nonzero exit code, and save
safe error metadata without printing credentials. SDK transport retries are
disabled to avoid silently submitting duplicate work.
`--resume <batch>` preserves completed cases, reconciles an interrupted case using
persisted turn status/messages/artifacts, and starts only cases never submitted.
It refuses to resubmit a turn whose outcome is unresolved or unsuccessful.

## Compare with development notes

`variant-trace-audit` is a separate post-generation step. It rechecks saved
record evidence, resolves report citations, and compares recommendations with the
written notes. Missing cases fail the audit. Recommendation agreement is reported
descriptively; the notes are not expert-adjudicated reference labels.

Review the actual text for unsupported causal claims, missing distinctions between
update and publication dates, overinterpretation of methodological papers, and
failure to acknowledge missing rationale. An automated pointer check cannot do
this work. Do not tune repeatedly on these five cases and then report their
agreement as independent accuracy.

## Source contracts

- [Agents API quickstart](https://developers.openai.com/api/docs/guides/agents-api/quickstart)
- [Hosted sandbox configuration](https://developers.openai.com/api/docs/guides/agents-api/environments/openai-hosted)
- [Input files and output artifacts](https://developers.openai.com/api/docs/guides/agents-api/environments/files)

The installed SDK was checked for typed function handlers, structured outputs,
session events, result collection, artifacts, spending limits, and cancellation.
`requirements-agent.txt` records the environment used for local validation.
