# VariantTrace

An evidence-tracing agent for genetic variant reanalysis, with a case explorer
for 50 saved historical ClinVar comparisons. Requires Python 3.11 or newer.

The current workflow uses [rubric 1.1](docs/EVALUATION_RUBRIC_V1_1.md) to explain
known updates, trace claims to source fields, and keep evidence gaps visible.
Both historical classifications are visible to the agent. This is a research
demonstration; independent clinical validation remains outstanding.

## Open the case explorer

From a project checkout, no installation or API key is needed:

```sh
python3 demo_server.py
```

Open **http://127.0.0.1:8000**. Search and filter cases, compare dated records,
inspect citations, read evidence gaps, and switch between original and corrected
reports. The localhost server serves only the demo assets and makes no model calls.
See [demo setup and verification](web/README.md).

The installable package also includes the UI and saved demo data. After installing
an existing wheel, run `variant-trace-demo` from any directory:

```sh
python3 -m pip install /path/to/variant_trace-0.1.0-py3-none-any.whl
variant-trace-demo
```

Building a wheel locally is covered under [Checks](#checks). The demo has no Python
runtime dependencies. Investigation, dataset preparation, evaluation and bundle
rebuilding require a project checkout with an editable installation and their
matching local source/cache artifacts.

## UI preview

Browse saved cases, compare historical assessments, and read what changed. This
example keeps the same classification while adding evidence that warrants review.

![Case explorer showing search and filters, the MYBPC3 historical comparison, and cited reasoning](docs/images/case-explorer.png)

Open a citation to inspect the exact saved source field behind a report statement.

![Source inspector showing a 2017 ClinVar submitter comment and its field pointer](docs/images/source-evidence.png)

## Current results

The [50-case evaluation](evaluations/fifty-v1.1/README.md) completed all 50 reports
with no pipeline failures. Of those reports, 46 scored review decisions agreed
with provisional coding-agent references and four remained unscored. This is not
independent clinical accuracy. See the [findings](evaluations/fifty-v1.1/FINDINGS.md).

The 23 limited citation or access-wording defects have
[labeled corrected copies](evaluations/fifty-v1.1/corrections/README.md).
Original reports, decision labels, frozen references and scores remain unchanged.
A separate reference-explanation correction is retained as a post-audit supplement.
Full-text appraisal and independent clinical expert review remain outstanding.
Evidence-removal experiments remain paused.

Earlier five-case, rubric-1.0 and separate 20-case results are indexed in
[historical workflows and reproduction](docs/HISTORICAL_WORKFLOWS.md). Older runners
are tied to their original frozen implementations and are not current quickstarts.

## Development setup

From the checkout:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-agent.txt -e '.[agent]'
```

The requirements file pins the agent dependencies used for development and CI.
The package keeps those dependencies optional so the saved demo remains lightweight.

For a live investigation, matching local bibliography caches are required; complete
`data/` and hosted-run `output/` artifacts are intentionally absent from Git.
The agent reads `OPENAI_API_KEY` from the environment or ignored `.env.local`.
Live model execution requires API access and incurs usage charges; it is separate
from viewing the demo and running software checks.

```sh
# Inspect current CLI options without making API calls.
.venv/bin/python investigation_agent.py --help
.venv/bin/python evaluation_batch.py --help
```

`investigation_agent.py` supports individual development-case investigations.
`evaluation_batch.py` is the current policy-1.1 batch runner, with explicit dataset,
reference, cache, protocol and output paths. Use a fresh output directory for a new
experiment. Existing cases are development/regression material after inspection.
Only resume a run with its exact original inputs, implementation and settings.
See the [agent workflow](docs/AGENT_WORKFLOW.md).

## Checks

```sh
.venv/bin/python -m unittest discover -s tests -v
npm ci --prefix web --ignore-scripts --no-audit --no-fund
npm test --prefix web

# Build the source distribution, then its wheel, and test an isolated install.
.venv/bin/python -m pip install build
.venv/bin/python -m build
.venv/bin/python scripts/smoke_package.py dist/*.whl
```

The package smoke test creates a temporary environment without agent dependencies,
installs the wheel, starts `variant-trace-demo` outside the checkout, and verifies
that its assets and 50-case bundle match the source files. It also checks that
project paths are not served. The UI checks exercise the real script in a simulated
document; they do not replace a visual desktop/mobile review.

[GitHub checks](.github/workflows/checks.yml) run on pushes and pull requests:
Python tests and preserved-artifact hashes, UI interaction checks, and source/wheel
builds with the isolated package smoke test. These checks require no API key or
paid inference, and use only committed inputs after dependency installation.

## Project map

| Location | Purpose |
| --- | --- |
| Root Python modules | Record extraction, comparison, retrieval, investigation and evaluation tools |
| `web/` | Static case explorer, packaged assets and saved demo bundle |
| `cases/` | Selected historical source extracts, normalized records and provenance |
| `evaluations/` | Protocols, frozen configurations, references, results and labeled corrections |
| `tests/`, `scripts/` | Software checks, package smoke test and reproduction helpers |
| `docs/` | Rubrics, workflow documentation, historical context and screenshots |
| Local `data/`, `output/` | Ignored downloads, caches, original model outputs and session traces |

The small public case sources compare ClinVar releases dated January 4, 2016 and
January 4, 2017. Use condition-specific RCV identities across releases; added/removed
conditions and replaced identities are distinct from classification changes.
An unchanged classification does not imply unchanged evidence. Citation pointers
establish traceability, not scientific support or clinical correctness.

See the [case index](cases/public-five/README.md),
[baseline CLI and input format](docs/BASELINE.md),
[historical reproduction notes](docs/HISTORICAL_WORKFLOWS.md), and
[original first-milestone plan](docs/IMPLEMENTATION.md).
