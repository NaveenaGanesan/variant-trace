"""Build auditable reports from checked historical records and explicit review notes."""

import argparse
import csv
import json
from pathlib import Path

from variant_trace.sources.clinvar import digest, normalize, write_json
from variant_trace.sources.citations import citation_inventory
from variant_trace.comparison import FIELDS, compare, provenance, read_snapshot
import xml.etree.ElementTree as ET


def load_records(path):
    records = {}
    for line in Path(path).read_text().splitlines():
        row = json.loads(line)
        if row["rcv_accession"] in records:
            raise ValueError("duplicate RCV")
        records[row["rcv_accession"]] = row
    return records


def submission_diff(old, new):
    before = {row["accession"]: row for row in old["submissions"]}
    after = {row["accession"]: row for row in new["submissions"]}
    changes = []
    for accession in sorted(before.keys() | after.keys()):
        a, b = before.get(accession), after.get(accession)
        changes.append({"accession": accession,
                        "status": "added" if a is None else "removed" if b is None else
                        "updated" if a != b else "unchanged",
                        "changed_fields": sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k))
                        if a and b else [], "old": a, "new": b})
    return changes


def verify_record(directory, row):
    path = directory / "source_records" / row["release_date"][:4] / row["extracted_xml"]
    if digest(path) != row["extracted_xml_sha256"]:
        raise ValueError(f"XML checksum mismatch: {path}")
    normalized, reason = normalize(ET.parse(path).getroot())
    if normalized is None:
        raise ValueError(f"record no longer normalizes: {reason}")
    for key, value in normalized.items():
        if row[key] != value:
            raise ValueError(f"normalized field mismatch: {path}: {key}")
    return path


def pmids(record):
    return {entry["pmid"] for entry in citation_inventory(record)}


def build(directory):
    directory = Path(directory)
    old = load_records(directory / "2016.jsonl")
    new = load_records(directory / "2017.jsonl")
    notes = json.loads((directory / "review_notes.json").read_text())
    sources = json.loads((directory / "sources.json").read_text())
    for year, records in (("2016", old), ("2017", new)):
        manifest = json.loads((directory / f"{year}.manifest.json").read_text())
        source = next(s for s in sources["archives"] if s["release"] == f"{year}-01")
        if manifest["archive_sha256"] != source["sha256"]:
            raise ValueError("extraction does not match the recorded archive")
        if manifest["output_sha256"] != digest(directory / f"{year}.jsonl"):
            raise ValueError("normalized output checksum mismatch")
        if source["upstream_md5"] != source["verified_md5"]:
            raise ValueError("archive checksum verification failed")
        if any(r["release_date"] != source["release_date"] for r in records.values()):
            raise ValueError("record dates do not match source release")
    literature_path = directory / "literature.json"
    literature = {paper["pmid"]: paper for paper in
                  json.loads(literature_path.read_text())["papers"]} if literature_path.exists() else {}
    selected = {case["rcv_accession"] for case in notes["cases"]}
    if set(old) != selected or set(new) != selected:
        raise ValueError("selected cases must be present exactly once in each snapshot")
    for year, records in (("2016", old), ("2017", new)):
        with (directory / f"{year}.tsv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=sorted(FIELDS), delimiter="\t", extrasaction="ignore")
            writer.writeheader()
            for accession in sorted(records):
                verify_record(directory, records[accession])
                writer.writerow(records[accession])
    baseline = compare(read_snapshot(directory / "2016.tsv"), read_snapshot(directory / "2017.tsv"))
    write_json(directory / "comparison.json", {"synthetic": False,
               "task": "explanation_of_known_updates",
               "old_source": {**provenance(directory / "2016.tsv", "2016-01-04"), "path": "2016.tsv"},
               "new_source": {**provenance(directory / "2017.tsv", "2017-01-04"), "path": "2017.tsv"},
               "limitations": ["Deterministic baseline; recommendations remain insufficient evidence.",
                               "Separate report annotations are agent-reviewed development notes, not clinical ground truth."],
               "comparisons": baseline})
    reports = directory / "reports"
    reports.mkdir(exist_ok=True)
    index = ["# Five historical development cases", "",
             "Known-update explanation task; both classifications are visible. These selected cases are not an accuracy benchmark.", "",
             "| Case | 2016 → 2017 | Review outcome |", "| --- | --- | --- |"]
    for note in notes["cases"]:
        accession = note["rcv_accession"]
        a, b = old[accession], new[accession]
        if (a["variation_id"], a["condition_id"]) != (b["variation_id"], b["condition_id"]):
            raise ValueError("variant or condition changed")
        if a["allele_id"] != b["allele_id"]:
            raise ValueError("allele identity changed")
        # Ensure genomic identity, beyond relying on accession reuse.
        coordinates = lambda r: {(x.get("Assembly"), x.get("Accession"), x.get("start"),
                                  x.get("stop"), x.get("referenceAllele"), x.get("alternateAllele"))
                                 for x in r["locations"]}
        if not coordinates(a) & coordinates(b):
            raise ValueError("no shared genomic representation")
        changes = submission_diff(a, b)
        added = sorted(pmids(b) - pmids(a), key=int)
        evidence = {"rcv_accession": accession, "variation_id": b["variation_id"],
                    "condition_id": b["condition_id"], "submission_changes": changes,
                    "added_citation_ids": added, "removed_citation_ids": sorted(pmids(a) - pmids(b), key=int),
                    "recommendation": note["recommendation"], "review_notes": note}
        write_json(reports / f"{accession}.json", evidence)
        oldlink = f"../source_records/2016/{a['extracted_xml']}"
        newlink = f"../source_records/2017/{b['extracted_xml']}"
        lines = [f"# {b['variant_name']}", "", f"Condition: {b['condition_name']} ({b['condition_id']}).",
                 f"Variation ID: {b['variation_id']}; allele ID: {b['allele_id']}; RCV: {accession}.", "",
                 "## Previous and later assessments", "",
                 f"- **{a['release_date']}**: {a['classification']}; {a['review_status']}. "
                 f"[Archived RCV v{a['rcv_version']}]({oldlink}).",
                 f"- **{b['release_date']}**: {b['classification']}; {b['review_status']}. "
                 f"[Archived RCV v{b['rcv_version']}]({newlink}).", "",
                 "## Submission-level changes", ""]
        for change in changes:
            left, right = change["old"], change["new"]
            label = lambda s: (f"v{s['version']}, {s['classification']}, evaluated {s['last_evaluated'] or 'not supplied'}") if s else "absent"
            lines += [f"- **{change['accession']}** ({(right or left)['submitter']}): {label(left)} → {label(right)}. "
                      f"Status: {change['status']}. [Old record]({oldlink}); [later record]({newlink})."]
        lines += ["", "## Newly available evidence and its limits", "", note["evidence"], "",
                  f"Support: [old XML]({oldlink}), [later XML]({newlink}).", "",
                  "Newly listed citation IDs: " + (", ".join(f"[PMID {p}](https://pubmed.ncbi.nlm.nih.gov/{p}/)" for p in added) or "none") + ".",
                  "A newly listed citation is not necessarily a newly published study or variant-specific evidence.", ""]
        if literature:
            lines += ["Citation inventory (current bibliographic metadata; dates are publication dates, not database-update dates):", ""]
            for pmid in sorted(pmids(a) | pmids(b), key=int):
                paper = literature.get(pmid)
                if paper:
                    lines.append(f"- [PMID {pmid}](https://pubmed.ncbi.nlm.nih.gov/{pmid}/): "
                                 f"{paper['title']} First publication: {paper['first_publication_date']}.")
            lines += ["", "Metadata provenance: [literature.json](../literature.json). "
                      "The inventory does not establish variant-specific relevance; underlying papers need separate appraisal.", ""]
        lines += ["## Conflicting or weakening evidence", "", note["limitations"], "",
                  "## Recommendation", "", f"**{note['recommendation']}**. {note['rationale']}", "",
                  "## Source audit", "",
                  "Both extracted XML records were re-parsed and checked against every normalized field. "
                  "Variant ID, allele ID, MedGen condition, RCV identity, and a shared genomic representation match. "
                  "Extraction hashes and normalized submission data are in the adjacent JSONL files; "
                  "full-release URLs and checksums are in [sources.json](../sources.json).", "",
                  "This report explains historical database changes. It does not provide an independent clinical classification "
                  "or establish when the underlying evidence first became available.", ""]
        (reports / f"{accession}.md").write_text("\n".join(lines))
        index.append(f"| [{b['variant_name']}](reports/{accession}.md) | {a['classification']} → {b['classification']} | {note['recommendation']} |")
    (directory / "README.md").write_text("\n".join(index) + "\n")
    return len(selected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    print(f"Built {build(args.directory)} verified historical case reports")


if __name__ == "__main__":
    main()
