# Separate 20-case public cohort

Selected deterministically before inference under [the frozen protocol](../../evaluations/separate-test/PROTOCOL.md). This cohort is gene-disjoint from development, uses the same historical releases, and is not a clinically adjudicated benchmark.

| RCV | Gene | Stratum | Older → newer aggregate |
| --- | --- | --- | --- |
| RCV000058266 | KCNH2 | changed_nonconflict | Pathogenic → not provided |
| RCV000057688 | KCNQ1 | changed_nonconflict | Pathogenic → not provided |
| RCV000122796 | APC | changed_nonconflict | Uncertain significance → Likely benign |
| RCV000057626 | KCNQ1 | changed_nonconflict | Pathogenic → not provided |
| RCV000043270 | TSC2 | changed_nonconflict | not provided → Likely benign |
| RCV000058262 | KCNH2 | changed_nonconflict | Pathogenic → not provided |
| RCV000018632 | MLH1 | new_conflict | Pathogenic → Conflicting interpretations of pathogenicity |
| RCV000029365 | ATP7B | new_conflict | Benign → Conflicting interpretations of pathogenicity |
| RCV000030182 | MEFV | new_conflict | Benign → Conflicting interpretations of pathogenicity |
| RCV000029737 | FBN1 | new_conflict | Likely pathogenic → Conflicting interpretations of pathogenicity |
| RCV000193403 | ATP7B | stable_pathogenic | Likely pathogenic → Likely pathogenic |
| RCV000075467 | MLH1 | stable_pathogenic | Pathogenic → Pathogenic |
| RCV000000610 | PAH | stable_pathogenic | Pathogenic → Pathogenic |
| RCV000076216 | MSH2 | stable_pathogenic | Likely pathogenic → Likely pathogenic |
| RCV000029962 | HBB | stable_pathogenic | Pathogenic → Pathogenic |
| RCV000166670 | APC | stable_other | Likely benign → Likely benign |
| RCV000148488 | FBN1 | stable_other | Likely benign → Likely benign |
| RCV000200761 | RET | stable_other | Uncertain significance → Uncertain significance |
| RCV000076299 | MSH2 | stable_other | Uncertain significance → Uncertain significance |
| RCV000115382 | MSH6 | stable_other | Uncertain significance → Uncertain significance |

Historical conflict labels can join same-direction SCV classifications. Four selected changes remove an asserted classification, and one starts without a prior assertion. These cases were retained rather than reselected after inspection. Nine review-need references were marked unresolved before inference.

The parser retains structured PubMed IDs and narrative text, but its retrieval allowlist does not extract inline-only PMID mentions. This known limitation was frozen and is reported in the evaluation rather than changed after seeing test outcomes.
