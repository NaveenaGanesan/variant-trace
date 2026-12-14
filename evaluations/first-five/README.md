# First five-case evaluation

The source review covers **67 claim blocks** from the original five reports. One
repeat per case produced the same recommendation in **four of five cases**, despite
identical retrieved evidence. This is a development review by the coding agent,
not independent clinical expert adjudication or a clinical accuracy estimate.

## Review artifacts

- [Claim-by-claim table](claims.md): every claim, judgment, reason, and action.
- [CSV export](claims.csv) and [machine-readable claims](claims.json).
- [Summary, consistency results, and input hashes](summary.json).
- [Explicit reviewer annotations](annotations.tsv), pinned to claim text and citations.
- [Full-text retrieval inventory](fulltext.json) and [publisher fallback and screening findings](fulltext-addendum.json).
- [Abstract preprocessing defect and fix](retrieval-issue.json).

The units are generated claim blocks, which often contain multiple statements.
Counts must not be interpreted as a percentage of true atomic propositions.

| Assessment | Blocks | Meaning |
| --- | ---: | --- |
| Supported | 45 | The cited supplied fields support the stated facts. |
| Supported as attributed | 4 | The source supports that a laboratory made the statement; the biological observation was not independently verified. |
| Supported with scope limit | 6 | Valid within the supplied representation or access level; a broader claim would not be justified. |
| Reasonable inference | 11 | A defensible interpretation or review judgment, not a clinical truth label. |
| Citation gap | 1 | The disease label is correct in the record but its name field was omitted from the citations. |

## Findings requiring action

1. **Input-integrity bug, fixed.** The HTML-stripping regex removed text beginning
   with a literal `<5%` from PMID 20031618, including subsequent results sentences.
   The MYH7 report's 79-child count survived, but the model-visible abstract was
   incomplete. `HTMLParser` now preserves comparison operators and following text,
   with synthetic and real cached-abstract checks. Original reports remain unchanged.
2. **Recommendation ambiguity, unresolved.** CFTR p.Phe508Cys changed from *no clear
   reason* to *insufficient evidence* on an identical retrieved payload. Both runs
   recognized the unchanged benign classification and agreeing new submission; the
   repeat treated missing new-submitter rationale as insufficient evidence for
   deciding whether to review. A future rubric should separate evidence sufficiency
   from the need to reopen the older interpretation. No prompt was tuned to force
   agreement during this comparison.
3. **Minor citation coverage gap.** RCV000007526-01 states the disease name but cites
   its condition identifier without `/condition_name`. Add that field citation;
   this was not an identity mismatch or a false disease name.
4. **Evidence gaps remain.** Missing submitter rationale, unpublished pedigrees, and
   inaccessible or unreviewed supplementary tables prevent independent biological
   adjudication. Absence from an abstract or normalized record is not absence from
   the full literature.

## Consistency check

| Variant | Original | Repeat | Same retrieved evidence? |
| --- | --- | --- | --- |
| CFTR p.Gln493Ter | no clear reason | no clear reason | Yes |
| CFTR p.Phe508Cys | no clear reason | insufficient evidence | Yes |
| BRCA2 p.Thr491Ser | insufficient evidence | insufficient evidence | Yes |
| BRCA2 p.Ile982Met | insufficient evidence | insufficient evidence | Yes |
| MYH7 p.Asp239Asn | review warranted | review warranted | Yes |

The same model was used. The original run did not record a prompt hash, so exact
prompt identity is not cryptographically established. Future runs now record
instruction, output-schema, and implementation hashes. A prior MYH7 pilot rejected
for citation formatting also produced *insufficient evidence*; it is retained as
an exploratory variability observation, not included in the two completed-batch
comparison. One repeat cannot estimate a reliable stability rate.

Both batches used the old abstract cleaner. The fix was applied only after the
repeat completed. Future corrected-input runs must be treated as a different
condition rather than pooled into this identical-input comparison.

## Full-text follow-up

Four main-article XML files were screened, using target aliases plus selected
methods/results/discussion review. Three came from Europe PMC; one required a
PLOS publisher fallback. No target-variant term match was found in their screened
paragraphs and inline tables. This is not a comprehensive full-text or supplement
appraisal and does not establish absence of variant-specific evidence.

| PMID | Scope and result |
| --- | --- |
| [18284688](https://pmc.ncbi.nlm.nih.gov/articles/PMC2374975/) | Main text supports a cohort/methods interpretation. The variant inventory is in an external Word supplement; the attempted download returned HTML, so it remains unreviewed. |
| [23974870](https://pmc.ncbi.nlm.nih.gov/articles/PMC3874936/) | Main text supports the clinical/functional/penetrance framework. External variant tables remain unreviewed; the screening does not independently verify Q493X results. |
| [26295337](https://doi.org/10.1371/journal.pone.0136419) | Publisher XML supports an analytical-assay interpretation. It supplies no target-specific result located in this screening. |
| [26467025](https://pmc.ncbi.nlm.nih.gov/articles/PMC4737317/) | Main text supports a general scoring-framework interpretation; no target-specific score was located in this screening. |

The other seven citation XML files were not retrieved through this pass: three had
no PMC ID in the bibliography, three XML requests returned HTTP 500, and one timed
out. These statuses do not mean no public full text exists elsewhere. The original
agent saw only abstracts/metadata; this post-run review does not change that fact.

## Reproduce the evaluation

```sh
.venv/bin/python evaluate_reports.py \
  --baseline output/agent/20261213T191032789236Z \
  --repeat output/consistency/20261213T214310322344Z
.venv/bin/python -m unittest discover -s tests -v
```

The command renders existing reviewer judgments and fails for missing, duplicate,
or changed claim annotations. It does not manufacture semantic judgments. All
five repeat sessions completed and session deletion was requested for each.

Next work: define separate review-need and evidence-sufficiency criteria, obtain
expert adjudication, pursue the remaining targeted supplements, and evaluate a
separate set of cases before making performance claims.
