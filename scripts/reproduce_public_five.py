"""Rebuild the historical five-case cohort from checksum-verified NCBI archives."""

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from variant_trace.sources.clinvar import extract, fetch, write_json
from variant_trace.reports.cases import build
from variant_trace.sources.literature import retrieve


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--literature", action="store_true", help="Refresh current bibliographic metadata")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    directory = root / "cases/public-five"
    raw = root / "data/raw"
    notes = json.loads((directory / "review_notes.json").read_text())
    accessions = {case["rcv_accession"] for case in notes["cases"]}
    manifests = []
    for year in ("2016", "2017"):
        manifest = fetch(f"{year}-01", raw)
        manifests.append(manifest)
        result = extract(raw / f"ClinVarFullRelease_{year}-01.xml.gz", directory / f"{year}.jsonl",
                         accessions=accessions, xml_directory=directory / "source_records" / year)
        write_json(directory / f"{year}.manifest.json", result)
        print(f"Verified and extracted {year}: {result['counts']['accepted']} cases", flush=True)
    write_json(directory / "sources.json", {"archives": manifests,
               "note": "Release dates are embedded ReleaseSet/Dated values, not FTP modification times. "
               "Full downloads remain in ignored data/raw. Extracted XML is reserialized, with its own hash; "
               "it is not a byte slice of the compressed archive."})
    if args.literature:
        print(f"Retrieved {retrieve(directory, root / 'data/literature')} citations")
    print(f"Built {build(directory)} reports", flush=True)


if __name__ == "__main__":
    main()
