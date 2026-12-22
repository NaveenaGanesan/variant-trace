"""Retrieve and extract legacy ClinVar RCV XML (2016/2017 development cohort)."""

import argparse
from collections import Counter
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import re
import urllib.request
import xml.etree.ElementTree as ET

BASE = "https://ftp.ncbi.nlm.nih.gov/pub/clinvar/xml/RCV_xml_old_format/archive"


def digest(path, algorithm="sha256"):
    result = hashlib.new(algorithm)
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(chunk)
    return result.hexdigest()


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def fetch(release, directory):
    if not re.fullmatch(r"20\d{2}-(0[1-9]|1[0-2])", release):
        raise ValueError("release must be YYYY-MM")
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    filename = f"ClinVarFullRelease_{release}.xml.gz"
    url = f"{BASE}/{release[:4]}/{filename}"
    path = directory / filename
    with urllib.request.urlopen(url + ".md5", timeout=60) as response:
        checksum_text = response.read().decode()
    expected = checksum_text.split()[0].lower()
    if not re.fullmatch(r"[a-f0-9]{32}", expected):
        raise ValueError("invalid upstream MD5 response")
    downloaded = not path.exists()
    if downloaded:
        temporary = path.with_suffix(path.suffix + ".part")
        with urllib.request.urlopen(url, timeout=60) as response, temporary.open("wb") as stream:
            while chunk := response.read(1024 * 1024):
                stream.write(chunk)
        if digest(temporary, "md5") != expected:
            raise ValueError(f"checksum mismatch: {temporary}")
        temporary.replace(path)
    actual = digest(path, "md5")
    if actual != expected:
        raise ValueError(f"checksum mismatch: {path}; remove or replace the corrupt download")
    with gzip.open(path, "rb") as stream:
        _, root = next(ET.iterparse(stream, events=("start",)))
    # Preserve the first verified acquisition metadata on reruns.
    manifest_path = path.with_suffix(path.suffix + ".manifest.json")
    previous = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    now = datetime.now(timezone.utc).isoformat()
    sha256 = digest(path)
    manifest = {"release": release, "release_date": root.get("Dated"),
                "url": url, "checksum_url": url + ".md5", "bytes": path.stat().st_size,
                "sha256": sha256, "upstream_md5": expected, "verified_md5": actual,
                "verified_at": now,
                "retrieved_at": previous.get("retrieved_at", now),
                "retrieval_note": "Download time" if downloaded else
                previous.get("retrieval_note", "Existing download; timestamp is first verification time"),
                "schema": root.get("{http://www.w3.org/2001/XMLSchema-instance}noNamespaceSchemaLocation")}
    if previous and previous.get("sha256") != sha256:
        raise ValueError("archive bytes differ from existing provenance manifest")
    write_json(manifest_path, manifest)
    return manifest


def text(element, path):
    return (element.findtext(path) or "").strip()


def pubmed(element):
    if element is None:
        return []
    return sorted({node.text.strip() for node in element.findall(".//Citation/ID")
                   if node.get("Source") == "PubMed" and node.text
                   and node.text.strip().isdigit()}, key=int)


def clinical(element):
    node = element.find("ClinicalSignificance")
    if node is None:
        raise ValueError("unsupported XML: missing legacy ClinicalSignificance")
    return {"classification": text(node, "Description"),
            "review_status": text(node, "ReviewStatus"),
            "last_evaluated": node.get("DateLastEvaluated")}


def normalize(element):
    """Conservatively accept only single-allele, single-MedGen-condition SNVs."""
    ref = element.find("ReferenceClinVarAssertion")
    if ref is None or text(element, "RecordStatus") != "current":
        return None, "not_current_or_missing_reference"
    measureset = ref.find("MeasureSet")
    if measureset is None or measureset.get("Type") != "Variant":
        return None, "not_single_variant"
    measures = measureset.findall("Measure")
    if len(measures) != 1 or measures[0].get("Type") != "single nucleotide variant":
        return None, "not_snv"
    traits = ref.findall("TraitSet/Trait")
    if len(traits) != 1:
        return None, "not_single_condition"
    medgen = {node.get("ID") for node in traits[0].findall("XRef") if node.get("DB") == "MedGen"}
    if len(medgen) != 1 or not next(iter(medgen)):
        return None, "missing_or_ambiguous_medgen"
    condition_name = text(traits[0], "Name/ElementValue[@Type='Preferred']")
    if condition_name.lower() in {"not provided", "not specified"}:
        return None, "unspecified_condition"
    accession = ref.find("ClinVarAccession")
    if accession is None or not accession.get("Acc", "").startswith("RCV"):
        raise ValueError("missing RCV accession")
    measure = measures[0]
    row = {"variation_id": measureset.get("ID"),
           "allele_id": measure.get("ID"),
           "condition_id": "MedGen:" + next(iter(medgen)),
           "condition_name": condition_name,
           "condition_xrefs": [dict(node.attrib) for node in traits[0].findall("XRef")],
           "rcv_accession": accession.get("Acc"), "rcv_version": accession.get("Version"),
           "rcv_updated": accession.get("DateUpdated"),
           "variant_name": text(measure, "Name/ElementValue[@Type='Preferred']"),
           "genes": sorted({node.text for node in measure.findall(
               "MeasureRelationship/Symbol/ElementValue[@Type='Preferred']") if node.text}),
           "locations": [dict(node.attrib) for node in measure.findall("SequenceLocation")],
           **clinical(ref),
           "source_url": f"https://www.ncbi.nlm.nih.gov/clinvar/{accession.get('Acc')}.{accession.get('Version')}/",
           # Exclude citations attached only to condition definitions or generic gene annotations.
           "variant_pmids": sorted(set(pubmed(measure)) | {
               pmid for observed in ref.findall("ObservedIn") for pmid in pubmed(observed)}, key=int),
           "submissions": []}
    row["invalid_pubmed_ids"] = sorted({node.text.strip() for node in element.findall(".//Citation/ID")
                                        if node.get("Source") == "PubMed" and node.text
                                        and not node.text.strip().isdigit()})
    for scv in element.findall("ClinVarAssertion"):
        acc = scv.find("ClinVarAccession")
        submission = scv.find("ClinVarSubmissionID")
        if acc is None:
            raise ValueError("submission without accession")
        if text(scv, "RecordStatus") != "current":
            continue
        row["submissions"].append({"accession": acc.get("Acc"), "version": acc.get("Version"),
                                   "updated": acc.get("DateUpdated"),
                                   "submitter": submission.get("submitter") if submission is not None else None,
                                   **clinical(scv), "pmids": pubmed(scv),
                                   "origins": sorted({node.text for node in scv.findall("ObservedIn/Sample/Origin") if node.text}),
                                   "comments": [node.text.strip() for node in scv.findall(
                                       "ClinicalSignificance/Comment") if node.text],
                                   "descriptions": [node.text.strip() for node in scv.findall(
                                       "ObservedIn/ObservedData/Attribute[@Type='Description']") if node.text]})
    if not all(row.get(field) for field in ("variation_id", "condition_id", "classification", "review_status")):
        return None, "missing_required_value"
    return row, "accepted"


def extract(path, output, genes=None, accessions=None, xml_directory=None):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    if xml_directory:
        Path(xml_directory).mkdir(parents=True, exist_ok=True)
    counts = Counter()
    seen = set()
    temporary_output = output.with_suffix(output.suffix + ".part")
    with gzip.open(path, "rb") as stream, temporary_output.open("w") as target:
        context = ET.iterparse(stream, events=("start", "end"))
        _, root = next(context)
        if root.tag != "ReleaseSet" or not root.get("Dated"):
            raise ValueError("unsupported release format")
        release_date = root.get("Dated")
        for event, element in context:
            if event != "end" or element.tag != "ClinVarSet":
                continue
            counts["total_records"] += 1
            # Filter before normalization so an unsupported unrelated record cannot derail a subset.
            acc = element.find("ReferenceClinVarAssertion/ClinVarAccession")
            if accessions and (acc is None or acc.get("Acc") not in accessions):
                counts["outside_accessions"] += 1
            else:
                row, reason = normalize(element)
                if row and genes and not set(row["genes"]) & genes:
                    counts["outside_genes"] += 1
                elif row:
                    key = (row["variation_id"], row["condition_id"])
                    if key in seen:
                        raise ValueError(f"duplicate variant/condition in extraction: {key}")
                    seen.add(key)
                    row["release_date"] = release_date
                    if xml_directory:
                        filename = f"{row['rcv_accession']}.{row['rcv_version']}.xml"
                        destination = Path(xml_directory) / filename
                        ET.ElementTree(element).write(destination, encoding="utf-8", xml_declaration=True)
                        row["extracted_xml"] = filename
                        row["extracted_xml_sha256"] = digest(destination)
                    target.write(json.dumps(row, ensure_ascii=False) + "\n")
                    counts["accepted"] += 1
                else:
                    counts[reason] += 1
            # Drop completed records to bound memory to one ClinVarSet.
            root.clear()
    if accessions and {key for key in accessions} != {
            json.loads(line)["rcv_accession"] for line in temporary_output.read_text().splitlines()}:
        raise ValueError("not all requested RCVs could be extracted")
    temporary_output.replace(output)
    return {"release_date": release_date, "archive_sha256": digest(path),
            "output_sha256": digest(output), "counts": dict(counts),
            "filters": {"genes": sorted(genes or []), "rcv_accessions": sorted(accessions or [])}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    fetch_parser = commands.add_parser("fetch")
    fetch_parser.add_argument("release")
    fetch_parser.add_argument("--directory", type=Path, default=Path("data/raw"))
    extract_parser = commands.add_parser("extract")
    extract_parser.add_argument("archive", type=Path)
    extract_parser.add_argument("--output", type=Path, required=True)
    extract_parser.add_argument("--genes", nargs="+")
    extract_parser.add_argument("--rcv", nargs="+")
    extract_parser.add_argument("--xml-directory", type=Path)
    args = parser.parse_args()
    if args.command == "fetch":
        print(json.dumps(fetch(args.release, args.directory), indent=2))
    else:
        result = extract(args.archive, args.output, set(args.genes or []),
                         set(args.rcv or []), args.xml_directory)
        write_json(args.output.with_suffix(".manifest.json"), result)
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
