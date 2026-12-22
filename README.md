# VariantTrace

VariantTrace explains how the evidence behind a genetic variant interpretation
changes over time. It compares historical ClinVar records and creates reports
that connect their reasoning to the original sources.

The case explorer lets you review **50 saved cases**, compare old and new records,
and inspect citations, evidence gaps, and labeled report corrections.

## Try the demo

Requires Python 3.11 or newer. From the project folder:

```sh
python3 scripts/serve_demo.py
```

Open **http://127.0.0.1:8000**. No installation, API key, or model calls are needed.

## UI preview

![Case explorer comparing historical records and showing cited reasoning](docs/images/case-explorer.png)

<details>
<summary>See how a citation opens its source</summary>

Each citation opens the saved field behind a report statement.

![Source inspector showing a ClinVar submitter comment and its field pointer](docs/images/source-evidence.png)

</details>

## Results and limits

All **50 reports completed** without pipeline failures. All 46 scored review
decisions matched provisional references; four cases remained unscored.
The 23 minor citation or wording issues have labeled corrected copies, with
original reports and scores preserved.

Both historical classifications were visible to the agent, and the reference
judgments were prepared by the coding agent. **These results do not establish
clinical accuracy.** Independent clinical validation remains outstanding.

Read the [findings](evaluations/fifty-v1.1/FINDINGS.md) and
[report corrections](evaluations/fifty-v1.1/corrections/README.md).

## Development

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-agent.txt -e '.[agent]'
.venv/bin/python -m unittest discover -s tests -v
```

GitHub checks cover Python tests, UI interactions, preserved artifacts, and package
installation. See the [development guide](docs/DEVELOPMENT.md) for UI tests,
packaging, project structure, and live-agent prerequisites.

## More detail

- [Demo guide](web/README.md) — features, installation, and saved data.
- [Agent workflow](docs/AGENT_WORKFLOW.md) and [evaluation rubric](docs/EVALUATION_RUBRIC_V1_1.md).
- [Historical evaluations](docs/HISTORICAL_WORKFLOWS.md) and reproduction limits.
- [Baseline CLI](docs/BASELINE.md) — table comparison and input format.
