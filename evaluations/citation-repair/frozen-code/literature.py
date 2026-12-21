"""Retrieve a citation inventory; bibliography is not variant-level evidence."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import urllib.parse
import urllib.request

from clinvar_archive import digest, write_json
from case_reports import load_records, pmids


def retrieve(directory, cache):
    directory, cache = Path(directory), Path(cache)
    identifiers = sorted(set().union(*(pmids(r) for year in ("2016", "2017")
                         for r in load_records(directory / f"{year}.jsonl").values())), key=int)
    if not identifiers or len(identifiers) > 100:
        raise ValueError("retrieval supports 1–100 PMIDs per development dataset")
    query = "SRC:MED AND (" + " OR ".join(f"EXT_ID:{p}" for p in identifiers) + ")"
    url = "https://www.ebi.ac.uk/europepmc/webservices/rest/search?" + urllib.parse.urlencode(
        {"query": query, "format": "json", "resultType": "core", "pageSize": 100})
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
                "papers": [{"pmid": p, "title": returned[p].get("title"),
                            "doi": returned[p].get("doi"),
                            "first_publication_date": returned[p].get("firstPublicationDate"),
                            "abstract_available": bool(returned[p].get("abstractText")),
                            "source_url": f"https://pubmed.ncbi.nlm.nih.gov/{p}/"} for p in identifiers]}
    write_json(directory / "literature.json", metadata)
    return len(identifiers)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--cache", type=Path, default=Path("data/literature"))
    args = parser.parse_args()
    print(f"Retrieved metadata for {retrieve(args.directory, args.cache)} PubMed citations")


if __name__ == "__main__":
    main()
