"""Retrieve available Europe PMC full-text XML for a separate post-run review."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

from variant_trace.sources.clinvar import digest, write_json

TERMS = {
    "RCV000007526": ["Q493X", "Q493*", "Gln493Ter", "1477C"],
    "RCV000007546": ["F508C", "Phe508Cys", "1523T"],
    "RCV000031391": ["I982M", "Ile982Met", "2946A", "Ile982"],
    "RCV000035995": ["D239N", "Asp239Asn", "715G", "Asp239"],
}


def retrieve(bibliography, cache, output):
    bibliography, cache = Path(bibliography), Path(cache)
    cache.mkdir(parents=True, exist_ok=True)
    rows = json.loads(bibliography.read_text())["resultList"]["result"]
    results = []
    for row in sorted(rows, key=lambda r: int(r["id"])):
        pmcid = row.get("pmcid")
        entry = {"pmid": row["id"], "pmcid": pmcid, "open_access_flag": row.get("isOpenAccess"),
                 "retrieved_at": datetime.now(timezone.utc).isoformat()}
        if not pmcid:
            entry["status"] = "no_pmc_identifier_in_bibliography"
            results.append(entry)
            continue
        url = f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML"
        entry["url"] = url
        path = cache / f"{pmcid}.xml"
        try:
            if not path.exists():
                with urllib.request.urlopen(url, timeout=30) as response:
                    raw = response.read()
                root = ET.fromstring(raw)
                if root.tag != "article":
                    raise ValueError("response is not a JATS article")
                path.write_bytes(raw)
            else:
                root = ET.parse(path).getroot()
            entry.update(status="retrieved", sha256=digest(path), local_path=str(path))
            blocks = []
            for index, node in enumerate(root.iter()):
                if node.tag not in {"p", "table-wrap", "supplementary-material"}:
                    continue
                text = " ".join(" ".join(node.itertext()).split())
                hits = {case: [term for term in terms if term.lower() in text.lower()]
                        for case, terms in TERMS.items()}
                hits = {case: terms for case, terms in hits.items() if terms}
                if hits:
                    blocks.append({"element_index": index, "tag": node.tag, "id": node.get("id"),
                                   "terms": hits, "text": text})
            entry["term_matches"] = blocks
            entry["supplements"] = [{"attributes": dict(node.attrib),
                                     "description": " ".join(" ".join(node.itertext()).split()),
                                     "files": [dict(media.attrib) for media in node.findall("media")]}
                                    for node in root.findall(".//supplementary-material")]
            entry["scope"] = "Article XML including inline tables; external supplements and scanned page images not searched. A missing term is not proof of absent evidence."
        except urllib.error.HTTPError as exc:
            entry.update(status="xml_endpoint_unavailable", http_status=exc.code)
        except (urllib.error.URLError, TimeoutError, ValueError, ET.ParseError) as exc:
            entry.update(status="retrieval_error", error_type=type(exc).__name__)
        results.append(entry)
    manifest = {"bibliography_sha256": digest(bibliography), "papers": results,
                "limitations": "Post-run full-text review, not evidence originally exposed to the agent. XML availability is not universal full-text availability."}
    Path(output).parent.mkdir(parents=True, exist_ok=True)
    write_json(output, manifest)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bibliography", type=Path, default=Path("data/literature/europe-pmc-response.json"))
    parser.add_argument("--cache", type=Path, default=Path("data/fulltext"))
    parser.add_argument("--output", type=Path, default=Path("evaluations/first-five/fulltext.json"))
    args = parser.parse_args()
    result = retrieve(args.bibliography, args.cache, args.output)
    print(f"Retrieved {sum(p['status'] == 'retrieved' for p in result['papers'])}/{len(result['papers'])} article XML files")


if __name__ == "__main__":
    main()
