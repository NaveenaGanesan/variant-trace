# Development guide

For a quick introduction and the saved demo, start with the [main README](../README.md).
The demo needs only Python 3.11 or newer. The setup below is for working on the
agent, tests and packaging.

## Setup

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
.venv/bin/variant-trace-investigate --help
.venv/bin/variant-trace-batch --help
```

`variant-trace-investigate` supports individual development-case investigations.
`variant-trace-batch` is the current policy-1.1 batch runner, with explicit dataset,
reference, cache, protocol and output paths. Use a fresh output directory for a new
experiment. Existing cases are development/regression material after inspection.
Only resume a run with its exact original inputs, implementation and settings.
See the [agent workflow](AGENT_WORKFLOW.md).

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

[GitHub checks](../.github/workflows/checks.yml) run on pushes and pull requests:
Python tests and preserved-artifact hashes, UI interaction checks, and source/wheel
builds with the isolated package smoke test. These checks require no API key or
paid inference, and use only committed inputs after dependency installation.

The preservation step checks all 109 baseline repository artifacts and eight
archived source files. Its manifest also pins 381 ignored local `output/` files,
which are explicitly excluded in CI. The default local `verify_baseline` call
still requires all 490 original artifacts; missing or changed repository files
and archived code always fail verification. The manifest is never rewritten.

## Project map

| Location | Purpose |
| --- | --- |
| `src/variant_trace/` | Application code, grouped by responsibility (below) |
| `web/` | Static case explorer, packaged assets and saved demo bundle |
| `cases/` | Selected historical source extracts, normalized records and provenance |
| `evaluations/` | Protocols, frozen configurations, references, results and labeled corrections |
| `tests/`, `scripts/` | Software checks, package smoke test and reproduction helpers |
| `docs/` | Rubrics, workflow documentation, historical context and screenshots |
| Local `data/`, `output/` | Ignored downloads, caches, original model outputs and session traces |

```text
src/variant_trace/
├── comparison.py     # Dependency-free snapshot comparison
├── sources/          # ClinVar XML, citations and bibliography retrieval
├── agent/            # Investigation tools, schemas and validation
├── reports/          # Report generation, review and labeled corrections
├── datasets/         # Deterministic cohort selection and preparation
├── evaluation/       # Current batch runner
│   └── legacy/       # Earlier runners with their frozen-run guards
├── demo/             # Saved-data export and local server
└── paths.py          # Shared checkout and source-code locations
```

Installed command names remain unchanged. From a checkout, `scripts/serve_demo.py`
and `scripts/compare_snapshots.py` also run without installation. After changing
the package layout, reinstall the editable package using the setup command above.

Moving modules changes implementation hashes. Historical runs keep their original
manifests and require the matching historical checkout for resume/audit; the new
layout does not bypass those checks. Prompts, report schemas, sources and saved
evaluation results are unchanged by the reorganization.

The small public case sources compare ClinVar releases dated January 4, 2016 and
January 4, 2017. Use condition-specific RCV identities across releases; added/removed
conditions and replaced identities are distinct from classification changes.
An unchanged classification does not imply unchanged evidence. Citation pointers
establish traceability, not scientific support or clinical correctness.

## Install a built demo

The wheel includes the UI and saved 50-case bundle, with no Python runtime
dependencies. After building it, install it and launch the demo from any directory:

```sh
python3 -m pip install /path/to/variant_trace-0.1.0-py3-none-any.whl
variant-trace-demo
```

Rebuilding the saved data bundle requires the matching original local reports;
see the [demo guide](../web/README.md#rebuild-the-data-bundle).
