# Citation repair and regression checks

The shared inventory now includes structured PubMed IDs, explicitly labeled
narrative PMID lists and PubMed links in comments/descriptions. Before this change,
five IDs in the separate cohort were visible to the model but excluded from both
retrieval and the validator's expected paper set. They are now discoverable,
retrievable and assessed against the same inventory.

The repair is general: no case IDs, genes, expected review decisions or test answers
were added to the extractor, tools or prompt. The original normalized XML records
were not edited. Each ID retains its source field and, for narrative mentions,
character offsets. Duplicate mentions remain auditable while retrieval IDs are
deduplicated. Author/year references remain unidentified unless they contain an
explicit identifier or supported link.

## Verification

- The [regression summary](regression.json) covers all 20 existing cases and
  30 unique cited papers, including the five previously omitted IDs.
- APC RCV000122796 now permits PMID 24728327. MSH2 RCV000076216 now permits PMIDs
  12624141, 16034045, 17569143 and 21642682. All five were actually retrieved from
  the public bibliography service; four have abstracts and one has metadata only.
- The regression checks tool discovery, retrieval identity/access limits, exact
  citation provenance and structural validation using explicitly synthetic
  plumbing fixtures. **No model inference or clinical grading was performed.**
- Forty-five software tests pass, including malformed/unmarked identifier
  rejection, list/link parsing, duplicate provenance, cache verification, arbitrary
  ID rejection, missing retrieval, paper-specific citation requirements, duplicate
  assessment rejection and protection against recovering old runs with changed code.
- Prompt, report-schema and tool-description wording are unchanged. The record
  tool response adds a citation inventory, and retrieved paper data adds citation
  provenance. This is a changed input condition for future model runs.

The original 18-completed/two-failed evaluation was not rescored or repaired in
place. Those two failed model artifacts did not retrieve or cite the paper sources;
enabling retrieval now does not retrospectively make them valid reports. A future
model rerun would be a separate regression/development experiment.

## Preservation and reproduction

[baseline.json](baseline.json) pins 490 original source/evaluation artifacts and the
approved rubric before repair. All still match. The [frozen-code directory](frozen-code/)
retains the original implementation files for the completed test, whose code and
source hashes differ from the repaired pipeline. Original failures, references,
source-review notes and scores remain unchanged.

Current CLI audit/recovery guards intentionally reject mixing a repaired
implementation with an older frozen run. To reproduce that old audit, restore the
archived implementation files in a separate project copy with the matching original
data, references and local run artifacts. Do not replace the active working files or
rewrite the old manifest to make the hashes match.

The separate repair bibliography is in ignored `data/literature/citation-repair/`;
full retrieved payloads and tool traces are in the ignored local directory recorded
by regression.json. They contain no reference decisions. Existing bibliography
metadata and old model inputs were retained.

```sh
.venv/bin/python literature.py cases/separate-twenty \
  --cache data/literature/citation-repair \
  --metadata data/literature/citation-repair/literature.json
.venv/bin/python verify_citation_repair.py
.venv/bin/python -m unittest discover -s tests -q
```

## Reference clarification

The [draft general rules](../../docs/REFERENCE_POLICY_PROPOSAL.md) and
[nine proposed references](../reference-policy-v1.1/README.md) were prepared
separately. They have not changed active instructions or the original unscored
references. User policy review and independent clinical expert adjudication remain
pending. This cohort is now development material; a new untouched evaluation has
not been started. Evidence-removal experiments remain paused.
