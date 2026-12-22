# VariantTrace case explorer

A small, read-only demo of the saved 50-case evaluation. It uses native HTML,
CSS and JavaScript; there is no runtime framework, API key, build step, or model
call. The bundled data works without the ignored local model artifacts.

From the project root:

```sh
python3 scripts/serve_demo.py
```

Open **http://127.0.0.1:8000**. The server binds to localhost and serves only this
directory. Choose a different port with `--port 8001` if needed.

An installed wheel includes the same assets and saved bundle. Run
`variant-trace-demo` from any directory after installing it; a checkout, agent
dependencies and local model outputs are not required to view the packaged demo.

## Included

- Search genes, variants, conditions and RCV accessions.
- Filter by review decision and whether the classification changed.
- Compare the two dated ClinVar records.
- Read saved reasoning, inspect cited source fields and follow PubMed links.
- Inspect evidence gaps and the saved next actions.
- Switch between original and edited reports for the 23 corrected cases.
- Share a URL that preserves the selected case and tab.

The initial case illustrates an unchanged classification with added evidence
rationale. The four unresolved evaluation references are identified separately
from the agent's review decision. Agreement with provisional references is not
displayed as clinical accuracy. Original scores and source data are unchanged.

Paper source panels show a clearly labeled excerpt of up to 24 words from the
saved abstract, alongside metadata and an external PubMed link. Complete abstract
payloads remain in ignored local output. No full-text appraisal is implied.

## Rebuild the data bundle

Rebuilding requires a project checkout and the original local reports in
`output/fifty-v1.1/single-pass/`:

```sh
.venv/bin/variant-trace-build-demo
```

The exporter verifies record provenance, original/edited report hashes, unchanged
decision labels and citation pointers before writing `data/cases.json`. It copies
only selected public records, report content and paper metadata, never session
logs, credentials or arbitrary repository files.

## Verification

```sh
.venv/bin/python -m unittest discover -s tests -q

# Optional development-only DOM checks; not required to view the demo.
npm ci --prefix web --ignore-scripts
npm test --prefix web
```

See the [development guide](../docs/DEVELOPMENT.md#checks) for dependency setup and the isolated
wheel smoke test. GitHub Actions runs these checks on pushes and pull requests.

DOM checks exercise the real UI script in a simulated document, including search,
filters, source panels, report versions, deep links and untrusted source-string
escaping. They do not verify browser rendering or responsive layout visually.
The main README includes screenshots captured from the running demo in headless
Chromium at 1440 × 1100. The desktop overview and source panel were visually
checked; a detailed browser walkthrough and mobile review remain outstanding.
