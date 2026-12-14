# Investigation agent workflow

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

## Execution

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

`audit_investigations.py` is a separate post-generation step. It rechecks saved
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
