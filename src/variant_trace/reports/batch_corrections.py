"""Create audited edited copies while preserving model outputs and evaluation scores."""

import argparse
import json
import os
from pathlib import Path

from variant_trace.sources.clinvar import digest, write_json
from variant_trace.agent.investigation import Citation, EvidenceStore, parse_report, render_report, resolve_pointer, validate_report


def changed_paths(before, after, prefix=""):
    if type(before) is not type(after):
        return {prefix}
    if isinstance(before, dict):
        if before.keys() != after.keys():
            return {prefix}
        return set().union(*(changed_paths(before[k], after[k], f"{prefix}/{k}") for k in before))
    if isinstance(before, list):
        if len(before) != len(after):
            return {prefix}
        return set().union(*(changed_paths(a, b, f"{prefix}/{i}") for i, (a, b) in enumerate(zip(before, after))))
    return set() if before == after else {prefix}


def correct(batch, directory, reviews, output):
    batch, directory, reviews, output = map(Path, (batch, directory, reviews, output))
    if output.resolve().is_relative_to(batch.resolve()):
        raise ValueError("edited copies must be outside the original batch")
    protected = {p: digest(p) for p in batch.rglob("*") if p.is_file()}
    for name in ("review_notes.json", "results.json", "reference.json", "frozen.json"):
        path = reviews.parent / name
        if path.exists():
            protected[path] = digest(path)
    annotations = json.loads(reviews.read_text())
    pending = []
    accessions = set()
    for row in annotations["reports"]:
        if row["rcv_accession"] in accessions:
            raise ValueError("duplicate report annotation")
        accessions.add(row["rcv_accession"])
        if not row["issues"]:
            continue
        folder = batch / row["rcv_accession"]
        original_path = folder / "report.json"
        if digest(original_path) != row["report_sha256"]:
            raise ValueError("source review is stale")
        original = parse_report(original_path.read_text())
        report = original.model_copy(deep=True)
        store = EvidenceStore(directory, row["rcv_accession"])
        store.sources = json.loads((folder / "evidence.json").read_text())
        if any(store.sources.get(s) != store.records[s] for s in ("old", "new")):
            raise ValueError("record evidence differs from verified inputs")
        validate_report(original, store)
        edits, permitted = [], set()
        for issue in row["issues"]:
            if issue["severity"] != "limited_defect":
                raise ValueError("material defects require a separate correction plan")
            parts = issue["report_pointer"].strip("/").split("/")
            if len(parts) != 3:
                raise ValueError("unsupported correction target")
            section, index, field = parts
            item = getattr(report, section)[int(index)]
            if "condition" in issue["finding"].lower() and field == "text":
                if section not in {"previous_assessment", "evidence_changes"}:
                    raise ValueError("condition-citation correction needs an audited identity claim")
                if store.sources["old"]["condition_id"] != store.sources["new"]["condition_id"]:
                    raise ValueError("condition identities disagree")
                added = []
                for snapshot in ("old", "new"):
                    value = resolve_pointer(store.sources[snapshot], "/condition_name")
                    if not isinstance(value, str) or not value.strip():
                        raise ValueError("condition name is missing")
                    citation = Citation(source_id=snapshot, pointer="/condition_name")
                    if citation not in item.citations:
                        item.citations.append(citation)
                        added.append({**citation.model_dump(), "verified_value": value})
                if not added:
                    raise ValueError("annotated citation omission is already resolved")
                permitted.add(f"/{section}/{index}/citations")
                edits.append({"operation": "add_verified_condition_name_citations",
                              "audited_claim_pointer": issue["report_pointer"], "added": added})
            elif "full text" in issue["finding"].lower() and section == "missing_evidence" and field == "item":
                before = item.item
                phrase = "no abstract or full text was available"
                if before.count(phrase) != 1:
                    raise ValueError("access wording no longer matches the audited text")
                papers = [store.sources[c.source_id] for c in item.citations if c.source_id.startswith("PMID:")]
                if not papers or any(p.get("abstract") or p.get("full_text_read") is not False for p in papers):
                    raise ValueError("saved sources do not establish the proposed access correction")
                item.item = before.replace(phrase, "no abstract was supplied and no full text was retrieved")
                permitted.add(issue["report_pointer"])
                edits.append({"operation": "scope_access_wording", "pointer": issue["report_pointer"],
                              "before": before, "after": item.item})
            else:
                raise ValueError("unsupported correction; requires an explicit audited plan")
        actual = changed_paths(original.model_dump(), report.model_dump())
        if actual != permitted:
            raise ValueError("correction changed fields outside the audited plan")
        validate_report(report, store)
        pending.append((row, folder, report, store, edits, actual))

    output.mkdir(parents=True, exist_ok=True)
    manifest = []
    for row, folder, report, store, edits, actual in pending:
        accession = row["rcv_accession"]
        path = output / f"{accession}.json"
        write_json(path, report.model_dump())
        markdown = path.with_suffix(".md")
        render_report(report, store, markdown)
        original_link = os.path.relpath(folder / "report.md", output)
        markdown.write_text(f"**Edited copy.** [Original generated report]({original_link}). "
                            "Original evaluation scores and decision labels are unchanged.\n\n" + markdown.read_text())
        manifest.append({"rcv_accession": accession, "status": "edited_copy_not_model_output",
                         "original_sha256": row["report_sha256"], "original_path": str(folder / "report.json"),
                         "corrected_file": path.name, "corrected_sha256": digest(path), "markdown_sha256": digest(markdown),
                         "changes": edits, "changed_paths": sorted(actual), "decisions_changed": False})
    for path, expected in protected.items():
        if digest(path) != expected:
            raise ValueError(f"original artifact changed: {path}")
    write_json(output / "manifest.json", {"reports": manifest, "model_inference_runs": 0,
               "original_scores_changed": False, "original_outputs_changed": False,
               "source_review_sha256": digest(reviews), "original_artifacts_verified": len(protected),
               "audit_files_sha256": {str(p): expected for p, expected in protected.items() if p.parent == reviews.parent}})
    citation_edits = sum(edit["operation"] == "add_verified_condition_name_citations" for r in manifest for edit in r["changes"])
    wording_edits = sum(edit["operation"] == "scope_access_wording" for r in manifest for edit in r["changes"])
    lines = [f"# Edited copies of {len(manifest)} evaluation reports", "",
             f"These are explicitly edited copies: {citation_edits} claims receive verified old/new condition-name field citations; "
             f"{wording_edits} access statement(s) are narrowed to the material supplied/retrieved. "
             "Original model outputs, decision labels, references and evaluation scores are unchanged.", "",
             "The edits use saved, verified evidence. No prompt changes or model inference were used. "
             "Original outputs remain in local ignored output/; the manifest retains their hashes.", "",
             "[Correction manifest](manifest.json) · [Original evaluation](../README.md)", ""]
    lines.extend(f"- [{r['rcv_accession']}]({Path(r['corrected_file']).with_suffix('.md')})" for r in manifest)
    (output / "README.md").write_text("\n".join(lines) + "\n")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("batch", "directory", "reviews", "output"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    result = correct(args.batch, args.directory, args.reviews, args.output)
    print(f"Created {len(result)} edited copies; originals and scores preserved")


if __name__ == "__main__":
    main()
