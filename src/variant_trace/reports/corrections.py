"""Create explicitly edited report copies without changing generated artifacts or scores."""

import argparse
import json
import os
from pathlib import Path

from variant_trace.sources.clinvar import digest, write_json
from variant_trace.agent.investigation import Citation, DEFAULT_DATA, EvidenceStore, parse_report, render_report, resolve_pointer, validate_report


def correct(suite, review_file, output):
    suite, output = Path(suite), Path(output)
    output.mkdir(parents=True, exist_ok=True)
    notes = json.loads(Path(review_file).read_text())
    corrected = []
    for row in notes["reports"]:
        if not row["issues"]:
            continue
        source = suite / f"run-{row['run']}" / row["rcv_accession"]
        original_path = source / "report.json"
        original_hash = digest(original_path)
        if original_hash != row["report_sha256"]:
            raise ValueError("review does not match original report")
        report = parse_report(original_path.read_text()).model_copy(deep=True)
        store = EvidenceStore(DEFAULT_DATA, row["rcv_accession"])
        store.sources = json.loads((source / "evidence.json").read_text())
        changes = []
        for issue in row["issues"]:
            pointer = issue["report_pointer"]
            parts = pointer.strip("/").split("/")
            claim = getattr(report, parts[0])[int(parts[1])]
            if "condition_name" in issue["action"]:
                name = store.sources["new"]["condition_name"]
                if name.lower() not in claim.text.lower():
                    raise ValueError("condition name does not match the text being corrected")
                citation = Citation(source_id="new", pointer="/condition_name")
                if citation not in claim.citations:
                    claim.citations.append(citation)
                changes.append({"pointer": pointer, "edit": "Added verified condition-name citation",
                                "source_id": "new", "source_pointer": "/condition_name"})
            elif "full text" in issue["finding"]:
                before = claim.text
                expected = "No full text was available"
                if expected not in before:
                    raise ValueError("wording correction no longer matches the original")
                claim.text = before.replace(expected, "No full text was retrieved")
                changes.append({"pointer": pointer, "before": before, "after": claim.text,
                                "edit": "Scoped the access statement to what was retrieved"})
            else:
                raise ValueError("unrecognized correction; requires explicit source review")
        original = parse_report(original_path.read_text())
        for key in ("review_need", "evidence_coverage", "change_alert"):
            if getattr(original, key) != getattr(report, key):
                raise ValueError("minor edits must not change decisions")
        validate_report(report, store)
        name = f"run-{row['run']}-{row['rcv_accession']}"
        write_json(output / f"{name}.json", report.model_dump())
        rendered = output / f"{name}.md"
        render_report(report, store, rendered)
        link = os.path.relpath(source / "report.md", output)
        rendered.write_text(f"**Edited copy.** [Original generated report]({link}). Original evaluation scores are unchanged.\n\n" + rendered.read_text())
        if digest(original_path) != original_hash:
            raise ValueError("original report changed during correction")
        corrected.append({"run": row["run"], "rcv_accession": row["rcv_accession"],
                          "original_path": str(original_path), "original_sha256": original_hash,
                          "corrected_file": f"{name}.json", "corrected_sha256": digest(output / f"{name}.json"),
                          "changes": changes, "status": "edited_copy_not_model_output"})
    write_json(output / "manifest.json", {"reports": corrected, "original_scores_changed": False})
    lines = ["# Edited copies of six development reports", "", "These copies contain source-verified citation or wording corrections. Original model outputs and evaluation scores remain unchanged.", ""]
    lines += [f"- [Run {r['run']}: {r['rcv_accession']}]({Path(r['corrected_file']).with_suffix('.md')})" for r in corrected]
    (output / "README.md").write_text("\n".join(lines) + "\n")
    return corrected


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suite", type=Path)
    parser.add_argument("--reviews", type=Path, default=Path("evaluations/rubric-v1/review_notes.json"))
    parser.add_argument("--output", type=Path, default=Path("evaluations/rubric-v1/corrections"))
    args = parser.parse_args()
    print(f"Created {len(correct(args.suite, args.reviews, args.output))} edited copies")
