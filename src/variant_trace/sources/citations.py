"""Find explicitly cited PubMed IDs without inferring papers from names or years."""

import re

POLICY_VERSION = "structured-and-explicit-narrative-v1"
_ID = r"[1-9][0-9]{0,8}"
_TOKEN_END = r"(?![\w]|[./-][0-9])"
_SEPARATOR = r"(?:\s*[,;]\s*(?:and\s+)?|\s+and\s+)"
_MARKER = re.compile(
    rf"\bPMIDs?(?:\s*:\s*|\s+)(?P<ids>{_ID}(?:{_SEPARATOR}{_ID})*){_TOKEN_END}",
    re.IGNORECASE,
)
_URL = re.compile(
    rf"https?://(?:www\.)?(?:pubmed\.ncbi\.nlm\.nih\.gov/|ncbi\.nlm\.nih\.gov/pubmed/)"
    rf"(?P<pmid>{_ID}){_TOKEN_END}(?=/|[?#\s).,;]|$)", re.IGNORECASE,
)


def citation_inventory(record):
    """Return deduplicated IDs and every source-field mention; input is not mutated.

    Narrative numbers require a PMID label or a PubMed URL. An author/year string,
    a variant coordinate, or an arbitrary URL does not authorize retrieval. Finding
    an ID establishes citation linkage only, never biological relevance.
    """
    mentions = {}

    def add(pmid, pointer, kind, **details):
        if not isinstance(pmid, str) or not re.fullmatch(_ID, pmid):
            raise ValueError("invalid structured PubMed ID")
        mentions.setdefault(pmid, []).append({"pointer": pointer, "kind": kind, **details})

    def scan_fields(value, prefix):
        for field in ("comments", "descriptions"):
            for index, text in enumerate(value.get(field, [])):
                pointer = f"{prefix}/{field}/{index}"
                found = []
                for match in _MARKER.finditer(text):
                    for token in re.finditer(_ID, match.group("ids")):
                        start = match.start("ids") + token.start()
                        found.append((start, token.group(), "narrative_pmid", start + len(token.group())))
                for match in _URL.finditer(text):
                    found.append((match.start("pmid"), match.group("pmid"), "pubmed_url", match.end("pmid")))
                for start, pmid, kind, end in sorted(found):
                    add(pmid, pointer, kind, start=start, end=end)

    for index, pmid in enumerate(record.get("variant_pmids", [])):
        add(pmid, f"/variant_pmids/{index}", "structured")
    scan_fields(record, "")
    for index, submission in enumerate(record.get("submissions", [])):
        prefix = f"/submissions/{index}"
        for position, pmid in enumerate(submission.get("pmids", [])):
            add(pmid, f"{prefix}/pmids/{position}", "structured")
        scan_fields(submission, prefix)
    return [{"pmid": pmid, "mentions": mentions[pmid]} for pmid in sorted(mentions, key=int)]
