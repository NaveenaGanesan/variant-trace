"""Compare curated, condition-specific ClinVar snapshots without model inference."""

import argparse
import csv
from datetime import date
import hashlib
import json
from pathlib import Path

FIELDS = {"variation_id", "condition_id", "classification", "review_status",
          "rcv_accession", "source_url"}


def read_snapshot(path):
    records = {}
    with Path(path).open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        missing = FIELDS - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{path}: missing columns: {', '.join(sorted(missing))}")
        for line, row in enumerate(reader, 2):
            if any(not (row.get(field) or "").strip() for field in FIELDS):
                raise ValueError(f"{path}:{line}: required values cannot be blank")
            row = {field: row[field].strip() for field in FIELDS}
            key = (row["variation_id"], row["condition_id"])
            if key in records:
                raise ValueError(f"{path}:{line}: duplicate variant/condition: {key}")
            records[key] = row
    return records


def compare(old, new):
    results = []
    for key in sorted(old.keys() | new.keys()):
        before, after = old.get(key), new.get(key)
        if before is None:
            status = "added"
        elif after is None:
            status = "removed"
        elif before["rcv_accession"] != after["rcv_accession"]:
            status = "record_identity_changed"
        elif before["classification"] != after["classification"]:
            status = "classification_changed"
        elif before["review_status"] != after["review_status"]:
            status = "review_status_changed"
        else:
            status = "unchanged"
        results.append({"variation_id": key[0], "condition_id": key[1],
                        "status": status, "old": before, "new": after,
                        "recommendation": "insufficient evidence"})
    return results


def provenance(path, release_date):
    return {"path": str(path), "release_date": release_date,
            "sha256": hashlib.sha256(Path(path).read_bytes()).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("old", type=Path)
    parser.add_argument("new", type=Path)
    parser.add_argument("--old-date", required=True, type=date.fromisoformat)
    parser.add_argument("--new-date", required=True, type=date.fromisoformat)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--synthetic", action="store_true",
                        help="Label fixture comparisons as synthetic")
    args = parser.parse_args()
    if args.old_date >= args.new_date:
        parser.error("old date must precede new date")
    try:
        results = compare(read_snapshot(args.old), read_snapshot(args.new))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    payload = {"schema_version": 1, "synthetic": args.synthetic,
               "task": "explanation_of_known_updates",
               "old_source": provenance(args.old, args.old_date.isoformat()),
               "new_source": provenance(args.new, args.new_date.isoformat()),
               "limitations": ["Input records require manual source verification.",
                               "Label changes do not establish biological truth.",
                               "No submission-level or literature evidence retrieved yet."],
               "comparisons": results}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(results)} comparisons to {args.output}")


if __name__ == "__main__":
    main()
