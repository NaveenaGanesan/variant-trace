"""Retrieve a citation inventory; bibliography is not variant-level evidence."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import urllib.parse
import urllib.request

from variant_trace.sources.clinvar import digest, write_json
from variant_trace.reports.cases import load_records, pmids
from variant_trace.sources.citations import POLICY_VERSION, citation_inventory


def retrieve(directory, cache, metadata_path=None):
    directory, cache = Path(directory), Path(cache)
    records = [(str(year), r) for year in (2016, 2017)
               for r in load_records(directory / f"{year}.jsonl").values()]
    identifiers = sorted(set().union(*(pmids(r) for _, r in records)), key=int)
    if not identifiers or len(identifiers) > 1000:
        raise ValueError("retrieval supports 1–1000 PMIDs per dataset")
    query = "SRC:MED AND (" + " OR ".join(f"EXT_ID:{p}" for p in identifiers) + ")"
    url = "https://www.ebi.ac.uk/europepmc/webservices/rest/search?" + urllib.parse.urlencode(
        {"query": query, "format": "json", "resultType": "core", "pageSize": 1000})
    with urllib.request.urlopen(url, timeout=60) as response:
        raw = response.read()
    payload = json.loads(raw)
    returned = {r["id"]: r for r in payload["resultList"]["result"] if r.get("source") == "MED"}
    if set(returned) != set(identifiers):
        raise ValueError(f"citation retrieval mismatch; missing: {set(identifiers) - set(returned)}")
    cache.mkdir(parents=True, exist_ok=True)
    response_path = cache / "europe-pmc-response.json"
    response_path.write_bytes(raw)
    metadata = {"retrieved_at": datetime.now(timezone.utc).isoformat(), "query_url": url,
                "response_sha256": digest(response_path),
                "limitations": "Current bibliographic metadata, not a historical evidence snapshot. "
                "Abstract retrieval does not establish variant-specific relevance or permit independent classification.",
                "citation_policy": POLICY_VERSION,
                "citation_inventory": [{"year": year, "rcv_accession": r["rcv_accession"],
                                        "citations": citation_inventory(r)} for year, r in records],
                "papers": [{"pmid": p, "title": returned[p].get("title"),
                            "doi": returned[p].get("doi"),
                            "first_publication_date": returned[p].get("firstPublicationDate"),
                            "abstract_available": bool(returned[p].get("abstractText")),
                            "source_url": f"https://pubmed.ncbi.nlm.nih.gov/{p}/"} for p in identifiers]}
    write_json(Path(metadata_path) if metadata_path else directory / "literature.json", metadata)
    return len(identifiers)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--cache", type=Path, default=Path("data/literature"))
    parser.add_argument("--metadata", type=Path, help="Write a separate bibliography without replacing the dataset metadata")
    args = parser.parse_args()
    print(f"Retrieved metadata for {retrieve(args.directory, args.cache, args.metadata)} PubMed citations")


if __name__ == "__main__":
    main()
