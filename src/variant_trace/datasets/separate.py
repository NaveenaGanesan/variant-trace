"""Deterministically select a gene-disjoint test cohort before agent inference."""

from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

from variant_trace.paths import ROOT
from variant_trace.reports.cases import load_records, pmids
from variant_trace.sources.clinvar import extract, digest, write_json

DIRECTORY = ROOT / "cases/separate-twenty"
STRATA = (("changed_nonconflict", 6), ("new_conflict", 4), ("stable_pathogenic", 5), ("stable_other", 5))
EXCLUDED_GENES = {"BRCA1", "BRCA2", "CFTR", "LDLR", "MYH7", "SCN5A"}


def category(old, new):
    a, b = old["classification"].lower(), new["classification"].lower()
    if "conflict" in b and "conflict" not in a:
        return "new_conflict"
    if a != b and "conflict" not in b:
        return "changed_nonconflict"
    if a == b and a in {"pathogenic", "likely pathogenic", "pathogenic/likely pathogenic"}:
        return "stable_pathogenic"
    if a == b and a in {"benign", "likely benign", "benign/likely benign", "uncertain significance"}:
        return "stable_other"


def coordinates(row):
    return {(r.get("Assembly"), r.get("Accession"), r.get("start"), r.get("stop"), r.get("referenceAllele"), r.get("alternateAllele")) for r in row["locations"]}


def select(old, new):
    pool, rejected = [], Counter()
    for accession in sorted(old.keys() & new.keys()):
        a, b = old[accession], new[accession]
        if any(a[k] != b[k] for k in ("variation_id", "allele_id", "condition_id")) or not coordinates(a) & coordinates(b):
            rejected["identity_mismatch"] += 1
            continue
        if len(b["genes"]) != 1 or set(a["genes"] + b["genes"]) & EXCLUDED_GENES:
            rejected["gene_exclusion"] += 1
            continue
        origins = {o for r in (a, b) for s in r["submissions"] for o in s["origins"]}
        if "germline" not in origins or any("somatic" in o.lower() for o in origins):
            rejected["not_germline_or_somatic_present"] += 1
            continue
        group = category(a, b)
        if group:
            pool.append({"rcv_accession": accession, "variation_id": b["variation_id"], "gene": b["genes"][0],
                         "stratum": group, "rank": hashlib.sha256(f"variant-trace-separate-v1:{accession}".encode()).hexdigest()})
    picked, genes, variants = [], Counter(), set()
    for group, count in STRATA:
        selected = []
        for row in sorted((r for r in pool if r["stratum"] == group), key=lambda r: r["rank"]):
            if genes[row["gene"]] >= 2 or row["variation_id"] in variants:
                continue
            selected.append(row)
            genes[row["gene"]] += 1
            variants.add(row["variation_id"])
            if len(selected) == count:
                break
        if len(selected) != count:
            raise ValueError(f"cannot meet frozen stratum count for {group}: {len(selected)}/{count}")
        picked.extend(selected)
    return picked, {"pool_counts": dict(Counter(r["stratum"] for r in pool)), "rejected": dict(rejected), "selected_genes": dict(genes)}


def main():
    if (DIRECTORY / "selection.json").exists():
        raise ValueError("selection already frozen; refusing to overwrite")
    old = load_records(ROOT / "data/separate-test/2016-candidates.jsonl")
    new = load_records(ROOT / "data/separate-test/2017-candidates.jsonl")
    selected, audit = select(old, new)
    development = load_records(ROOT / "cases/public-five/2016.jsonl")
    assert not {r["variation_id"] for r in selected} & {r["variation_id"] for r in development.values()}
    DIRECTORY.mkdir(parents=True, exist_ok=True)
    write_json(DIRECTORY / "selection.json", {"selected_at": datetime.now(timezone.utc).isoformat(),
               "protocol_sha256": digest(ROOT / "evaluations/separate-test/PROTOCOL.md"),
               "candidate_files_sha256": {y: digest(ROOT / f"data/separate-test/{y}-candidates.jsonl") for y in ("2016", "2017")},
               "cases": selected, **audit, "inference_used_for_selection": False})
    wanted = {r["rcv_accession"] for r in selected}
    for year in ("2016", "2017"):
        result = extract(ROOT / f"data/raw/ClinVarFullRelease_{year}-01.xml.gz", DIRECTORY / f"{year}.jsonl",
                         accessions=wanted, xml_directory=DIRECTORY / "source_records" / year)
        write_json(DIRECTORY / f"{year}.manifest.json", result)
        print(f"Extracted {year}: {result['counts']['accepted']} cases", flush=True)
    write_json(DIRECTORY / "sources.json", json.loads((ROOT / "cases/public-five/sources.json").read_text()))
    for row in selected:
        a, b = old[row["rcv_accession"]], new[row["rcv_accession"]]
        print(row["stratum"], row["rcv_accession"], b["variant_name"], a["classification"], "->", b["classification"], flush=True)


if __name__ == "__main__":
    main()
