# Findings and next steps

The single frozen pass attempted all 20 prespecified cases: 18 produced validated
reports and two failed. No case was replaced or resubmitted to improve the result.
The approved prompt, tool descriptions and report schema were unchanged.
Original model outputs and reference decisions were preserved.

## What the results establish

- All 10 completed reports with scored provisional review-need references agreed
  with those references. Nine were no-clear-reason controls: none received a
  review-warranted flag or an abstention. The tenth was a cannot-determine case.
- Nine reference decisions were unresolved before inference; eight produced
  reports and one failed. Those eight decisions remain unscored. There is no
  independently adjudicated review-warranted positive reference, so sensitivity
  cannot be estimated.
- All 18 completed reports passed structural citation resolution. Source review
  still found five omitted condition-name field citations and one access statement
  requiring narrower wording. This demonstrates why resolving a pointer does not
  establish that every part of a sentence is supported.
- Twelve reports met all four source-support dimensions; six had limited defects.
  Eight reports met all five rubric dimensions, two need correction, four require
  policy adjudication, and four need both. No material source-support failure was
  assigned among the completed reports. Two failed cases remain outside these
  completed-report grades and inside the 20-case denominator.
- Five completed reports abstained. Every completed report identified important
  evidence gaps. Missing underlying evidence did not automatically become an
  abstention on stable controls.

These are coding-agent source and policy judgments, not independent clinical
accuracy measurements. All clinical expert reviews remain pending. Cases are
gene-disjoint from development but use the same historical releases; model prior
knowledge and generalization beyond this selected sample are not established.

## Pipeline failure exposed by the test

APC RCV000122796 and MSH2 RCV000076216 contain PMID mentions inside narrative
comments but no structured citation IDs for those papers. The model requested
those papers, and the existing tool rejected the requests because its allowlist
uses only structured IDs. The model then included honest, unverified paper
assessments; validation rejected them because the assessed IDs did not match the
structured citation union. There were 11 refused tool calls across the two cases.

This is a retrieval/validation contract defect. It is not evidence that a paper
does not exist or that a clinical conclusion was wrong. Both generated artifacts,
tool failures and validation errors remain in the local run. No parser, allowlist,
validator or prompt repair was applied during evaluation.

MSH6 RCV000115382 illustrates a related limitation: an author/year reference
without a PMID cannot be retrieved through the current tools. The report correctly
left that paper unidentified instead of inventing its content.

## Reference-policy questions exposed before inference

Four selected changes replace Pathogenic with not provided when the same
submitter clarifies that its record is a literature catalogue. That is removal of
an assertion, not a benign classification. The four model decisions span all three
review-need labels. These are different natural cases, not identical-input repeat
tests or evidence-removal experiments. The rubric needs expert policy clarification
before these decisions can be scored fairly.

Four other cases acquire historical aggregate conflict labels even though the
displayed SCVs are same-direction pathogenic/likely-pathogenic or benign/likely-benign
assertions. The remaining unresolved case adds a reasoned, same-direction SCV.
These nine ambiguities were recorded before inference and were not relabeled
after seeing the model's decisions.

## Runtime and usage

Recorded case runtimes total 1,135.25 seconds, with a median of 58.08 seconds.
Usage was available for 16 of 20 cases: observed totals were 1,367,701 input tokens
and 67,005 output tokens, including cached input tokens. These are incomplete
usage totals; no monetary-cost estimate was made. Session deletion was requested
for all 20 hosted sessions; this records the request, not independent proof of
backend erasure.

## Next work to review

1. Review the six corrected development copies and the separate-test findings.
2. Obtain domain review of the nine unresolved reference policies, preserving
   this evaluation's original references and scores. Any adjudicated references
   should be versioned separately.
3. In a separate change, align narrative citation extraction, retrieval eligibility
   and validation; preserve citation provenance and distinguish source attribution
   from retrieved paper content. Test this generally rather than hard-coding case
   IDs or genes. No such change has been made here.
4. Evaluate any repaired pipeline on additional untouched cases. Rerunning these
   20 after a repair would be regression/development testing, not another untouched
   test set.

The requested milestone reminder is now due: reconsider evidence-removal
experiments after reviewing these results. They remain paused until explicitly
resumed. No prompt change is needed to inspect or adjudicate the current findings;
any future prompt or tool-description change must be announced before editing.
