const $ = (selector) => document.querySelector(selector);
const escape = (value) =>
  String(value ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const labels = {
  review_warranted: "Review warranted",
  cannot_determine: "Cannot determine",
  no_clear_reason: "No clear reason",
};
const icons = {
  arrow: '<path d="M4 10h12m-5-5 5 5-5 5"/>',
  link: '<path d="m8 12 4-4m-6 6-1 1a3 3 0 0 1-4-4l4-4a3 3 0 0 1 4 0m2 0 1-1a3 3 0 0 1 4 4l-4 4a3 3 0 0 1-4 0" transform="translate(1 -1)"/>',
  close: '<path d="m5 5 10 10M15 5 5 15"/>',
  external: '<path d="M11 3h6v6m0-6-9 9M8 4H4v12h12v-4"/>',
  book: '<path d="M3 4h5a2 2 0 0 1 2 2v11a3 3 0 0 0-3-2H3V4Zm14 0h-5a2 2 0 0 0-2 2v11a3 3 0 0 1 3-2h4V4Z"/>',
  gap: '<circle cx="10" cy="10" r="7"/><path d="M10 6v5m0 3h.01"/>',
  check: '<path d="m4 10 4 4 8-8"/>',
};
const icon = (name, cls = "") =>
  `<svg class="icon ${cls}" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${icons[name] || icons.arrow}</svg>`;
const badge = (decision, small = false) =>
  `<span class="decision-badge ${escape(decision)} ${small ? "small" : ""}"><span class="status-dot"></span>${labels[decision] || escape(decision)}</span>`;
const date = (value) => {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value || "")) return "Not supplied";
  const parsed = new Date(`${value}T12:00:00Z`);
  if (
    Number.isNaN(parsed.getTime()) ||
    parsed.toISOString().slice(0, 10) !== value
  )
    return "Not supplied";
  return new Intl.DateTimeFormat("en", {
    month: "short",
    day: "numeric",
    year: "numeric",
    timeZone: "UTC",
  }).format(parsed);
};
const state = {
  data: null,
  selected: null,
  tab: "overview",
  version: "original",
  visible: [],
};
const selectedCase = () =>
  state.data.cases.find((c) => c.id === state.selected);
const selectedReport = () =>
  state.version === "edited"
    ? selectedCase().edited_report
    : selectedCase().original_report;

function sourceName(id) {
  return id === "old"
    ? "2016 record"
    : id === "new"
      ? "2017 record"
      : id.replace(":", " ");
}
function citationButtons(citations = []) {
  const grouped = new Map();
  for (const c of citations) {
    if (!grouped.has(c.source_id)) grouped.set(c.source_id, new Set());
    grouped.get(c.source_id).add(c.pointer);
  }
  return `<span class="citation-links">${[...grouped].map(([id, pointers]) => `<button type="button" class="citation-button" data-source="${escape(id)}" data-pointers="${escape(JSON.stringify([...pointers]))}" title="Inspect ${escape(sourceName(id))}">${icon(id.startsWith("PMID:") ? "book" : "link")}${escape(sourceName(id))}</button>`).join("")}</span>`;
}
function claimHtml(claim) {
  return `<p class="claim-text">${escape(claim.text)}</p>${citationButtons(claim.citations)}`;
}
function claimSection(title, claims, description = "") {
  return `<section class="report-section"><h3>${title}</h3>${description ? `<p class="section-description">${description}</p>` : ""}<div class="claim-list">${claims.map((c) => `<div class="claim-block">${claimHtml(c)}</div>`).join("")}</div></section>`;
}
function updateUrl() {
  const url = new URL(location.href);
  url.searchParams.set("case", state.selected);
  if (state.tab !== "overview") url.searchParams.set("view", state.tab);
  else url.searchParams.delete("view");
  history.replaceState(null, "", url);
}
function chooseCase(id, scroll = false) {
  state.selected = id;
  state.version = selectedCase().edited_report ? "edited" : "original";
  state.tab = "overview";
  updateUrl();
  renderList();
  renderDetail();
  $(`[data-case="${id}"]`)?.focus({ preventScroll: true });
  if (scroll && matchMedia("(max-width: 760px)").matches)
    $("#case-detail").scrollIntoView({
      block: "start",
      behavior: matchMedia("(prefers-reduced-motion: reduce)").matches
        ? "instant"
        : "smooth",
    });
}
function filterCases() {
  const query = $("#search").value.trim().toLowerCase();
  const decision = $("#decision-filter").value;
  state.visible = state.data.cases.filter((c) => {
    const text =
      `${c.id} ${c.gene} ${c.variant} ${c.condition} ${c.evidence.old.condition_name}`.toLowerCase();
    return (
      (!query || text.includes(query)) &&
      (decision === "all" || c.original_report.review_need === decision) &&
      (!$("#change-filter").checked ||
        c.original_report.previous_classification !==
          c.original_report.later_classification)
    );
  });
  if (
    state.visible.length &&
    !state.visible.some((c) => c.id === state.selected)
  ) {
    state.selected = state.visible[0].id;
    state.version = selectedCase().edited_report ? "edited" : "original";
    state.tab = "overview";
    updateUrl();
  }
  renderList();
  renderDetail();
}
function resetFilters() {
  $("#search").value = "";
  $("#decision-filter").value = "all";
  $("#change-filter").checked = false;
  filterCases();
  $("#search").focus();
}
function renderList() {
  $("#result-count").textContent =
    `${state.visible.length} ${state.visible.length === 1 ? "case" : "cases"}`;
  $("#case-list").innerHTML = state.visible.length
    ? state.visible
        .map(
          (c) =>
            `<li><button type="button" class="case-row ${c.id === state.selected ? "selected" : ""}" data-case="${escape(c.id)}" aria-pressed="${c.id === state.selected}" tabindex="${c.id === state.selected ? 0 : -1}"><span class="case-row-top"><span class="gene-name">${escape(c.gene)}</span><span class="variant-short">${escape(c.protein || c.dna)}</span>${c.original_report.previous_classification !== c.original_report.later_classification ? '<span class="changed-mark" title="Classification changed" aria-label="Classification changed">↗</span>' : ""}</span><span class="case-condition">${escape(c.condition)}</span><span class="case-row-bottom">${badge(c.original_report.review_need, true)}<span class="case-arrow" aria-hidden="true">›</span></span></button></li>`,
        )
        .join("")
    : `<li class="empty-list"><strong>No matching cases</strong><p>Try another gene, variant, or condition.</p><button type="button" class="text-button" data-action="reset">Clear filters</button></li>`;
}
function snapshotCard(record, title, classification) {
  return `<div class="snapshot-card"><div class="snapshot-top"><span>${title}</span><span class="mono">${date(record.release_date)}</span></div><strong>${escape(classification)}</strong><span class="snapshot-meta">${record.submissions.length} ${record.submissions.length === 1 ? "submission" : "submissions"} <span>·</span> ${escape(record.review_status)}</span></div>`;
}
function renderDetail(preserveScroll = false) {
  const previousScroll = preserveScroll
    ? $(".detail-scroll")?.scrollTop || 0
    : 0;
  if (!state.visible.length) {
    $("#case-detail").innerHTML =
      `<div class="empty-detail">${icon("book")}<h2>A clearer view starts with a case.</h2><p>Clear your filters to explore the saved evidence.</p><button type="button" class="secondary-button" data-action="reset">Show all cases</button></div>`;
    return;
  }
  const c = selectedCase(),
    report = selectedReport(),
    count = report.paper_assessments.length;
  $("#case-detail").innerHTML =
    `<div class="detail-scroll"><div class="detail-header"><div><div class="case-kicker"><span>${escape(c.gene)}</span><span class="kicker-divider">/</span><span class="mono">${escape(c.id)}</span></div><h2>${escape(c.protein || c.dna)}</h2><p class="detail-condition">${escape(c.condition)}</p></div><button type="button" class="icon-button" data-action="copy-link" aria-label="Copy link to this case" title="Copy case link">${icon("link")}</button></div><div class="detail-content"><div class="variant-line mono">${escape(c.variant)}</div><div class="snapshot-comparison">${snapshotCard(c.evidence.old, "Earlier assessment", report.previous_classification)}<span class="comparison-arrow">${icon("arrow")}</span>${snapshotCard(c.evidence.new, "Later assessment", report.later_classification)}</div><div class="assessment ${escape(report.review_need)}"><div class="assessment-heading">${badge(report.review_need)}<span class="coverage-hint">${icon("gap")}Evidence gaps remain</span></div>${claimHtml(report.review_need_rationale[0])}${report.review_need_rationale.length > 1 ? `<details class="more-reasoning"><summary>More reasoning</summary>${report.review_need_rationale.slice(1).map(claimHtml).join("")}</details>` : ""}</div><div class="report-toolbar"><div class="report-label"><span class="tiny-dot"></span>${state.version === "edited" ? "Edited copy" : "Original report"}${c.edited_report ? `<button type="button" class="text-button" data-action="edits">View correction</button>` : ""}</div>${c.edited_report ? `<div class="version-switch" role="group" aria-label="Report version"><button type="button" data-version="edited" aria-pressed="${state.version === "edited"}">Edited</button><button type="button" data-version="original" aria-pressed="${state.version === "original"}">Original</button></div>` : '<span class="saved-label">Saved analysis</span>'}</div><div class="tabs" role="tablist" aria-label="Case information">${[
      ["overview", "Overview", ""],
      ["sources", "Sources", count],
      ["gaps", "Evidence gaps", report.missing_evidence.length],
    ]
      .map(
        ([id, label, n]) =>
          `<button type="button" id="tab-${id}" role="tab" data-tab="${id}" aria-selected="${state.tab === id}" aria-controls="case-panel" tabindex="${state.tab === id ? 0 : -1}">${label}${n !== "" ? `<span>${n}</span>` : ""}</button>`,
      )
      .join(
        "",
      )}</div><div id="case-panel" class="case-panel" role="tabpanel" aria-labelledby="tab-${state.tab}" tabindex="0">${tabContent(c, report)}</div><div class="detail-footer"><span>Saved report · Policy ${escape(report.rubric_version)}</span>${c.reference_unresolved ? '<span class="reference-note">Evaluation reference unresolved</span>' : "<span>Historical evidence comparison</span>"}</div></div></div>`;
  $(".detail-scroll").scrollTop = previousScroll;
  $(".case-kicker").insertAdjacentHTML(
    "beforebegin",
    '<button type="button" class="mobile-back" data-action="browse">← Browse cases</button>',
  );
}
function tabContent(c, report) {
  if (state.tab === "gaps") {
    return `<section class="report-section"><h3>The evidence still needed</h3><p class="section-description">Missing evidence can limit appraisal even when a review decision is possible.</p>${report.coverage_rationale.map((claim) => `<div class="coverage-explanation">${claimHtml(claim)}</div>`).join("")}<div class="gap-list">${report.missing_evidence.map((g, i) => `<article class="gap-card"><div class="gap-number">${String(i + 1).padStart(2, "0")}</div><div><span class="gap-effect ${g.effect === "blocks_review_decision" ? "blocking" : ""}">${g.effect === "blocks_review_decision" ? "Blocks the review decision" : g.effect === "not_relevant_to_decision" ? "Does not affect this decision" : "Limits evidence appraisal"}</span><h4>${escape(g.item)}</h4><p><span class="next-label">Next step</span>${escape(g.next_action)}</p>${citationButtons(g.citations)}</div></article>`).join("")}</div></section>`;
  }
  if (state.tab === "sources") {
    return `<section class="report-section"><h3>Follow the evidence</h3><p class="section-description">Saved source records and cited literature, with access limits kept visible.</p><div class="record-links">${["old", "new"].map((id) => `<button type="button" class="record-link" data-source="${id}" data-pointers='["/classification","/condition_name","/submissions"]'>${icon("book")}<span><strong>${sourceName(id)}</strong><small>ClinVar · ${date(c.evidence[id].release_date)}</small></span>${icon("arrow")}</button>`).join("")}</div>${
      report.paper_assessments.length
        ? `<div class="paper-list">${report.paper_assessments
            .map((p) => {
              const source = c.evidence[`PMID:${p.pmid}`];
              return `<article class="paper-card"><div class="paper-meta"><span class="mono">PMID ${escape(p.pmid)}</span><span>${date(source.first_publication_date)}</span><span class="access-tag">${source.access_level === "abstract" ? "Abstract retrieved" : "Metadata only"}</span></div><h4><a href="https://pubmed.ncbi.nlm.nih.gov/${encodeURIComponent(p.pmid)}/" target="_blank" rel="noopener noreferrer">${escape(source.title || "Untitled paper")}${icon("external")}</a></h4><span class="relevance-label">${{ variant_specific: "Variant-specific relevance", gene_or_disease_context: "Gene or disease context", methodological: "Methodology", unclear: "Relevance unconfirmed" }[p.relevance]}</span>${claimHtml(p.assessment)}</article>`;
            })
            .join("")}</div>`
        : '<div class="no-papers">No PubMed IDs were cited in either snapshot. The report’s evidence is limited to the supplied records.</div>'
    }</section>`;
  }
  return `<section class="report-section"><div class="section-title-row"><h3>What changed</h3><span class="subtle-label">${report.change_alert ? "Record change flagged" : "No record-change alert"}</span></div><div class="timeline">${report.evidence_changes.map((claim, i) => `<article class="timeline-item"><span class="timeline-node">${i + 1}</span><div>${claimHtml(claim)}</div></article>`).join("")}</div></section><details class="report-disclosure"><summary>Earlier evidence basis <span>+</span></summary>${report.previous_assessment.map((claim) => `<div class="claim-block">${claimHtml(claim)}</div>`).join("")}</details><details class="report-disclosure"><summary>Conflicting or weakening evidence <span>+</span></summary>${report.conflicting_or_weakening_evidence.map((claim) => `<div class="claim-block">${claimHtml(claim)}</div>`).join("")}</details><details class="report-disclosure"><summary>Uncertainties & alert rationale <span>+</span></summary>${[...report.uncertainties, ...report.change_alert_reason].map((claim) => `<div class="claim-block">${claimHtml(claim)}</div>`).join("")}</details>`;
}

function resolveField(value, pointer) {
  if (!pointer.startsWith("/")) throw new Error("Invalid source field");
  for (const part of pointer.slice(1).split("/")) {
    const key = part.replace(/~1/g, "/").replace(/~0/g, "~");
    if (!value || !Object.hasOwn(value, key))
      throw new Error("Source field is not in this export");
    value = value[key];
  }
  return value;
}
function fieldName(pointer) {
  const names = {
    condition_name: "Condition",
    condition_id: "Condition identifier",
    variant_name: "Variant",
    classification: "Classification",
    submissions: "Submissions",
    comments: "Submitter comment",
    descriptions: "Description",
    last_evaluated: "Evaluation date",
    rcv_updated: "Record update",
    review_status: "Review status",
    variant_pmids: "Cited papers",
    pmids: "Cited papers",
    abstract: "Abstract excerpt",
    title: "Paper title",
    first_publication_date: "First publication",
    access_level: "Retrieved material",
    limitation: "Access limitation",
    full_text_read: "Full text read",
    locations: "Genomic locations",
    condition_xrefs: "Condition cross-references",
    variation_id: "Variation identifier",
    allele_id: "Allele identifier",
    updated: "Submission update",
    source_url: "Source link",
  };
  const words = pointer
    .split("/")
    .filter(Boolean)
    .filter((s) => !/^\d+$/.test(s));
  return (
    names[words.at(-1)] || words.at(-1)?.replaceAll("_", " ") || "Source field"
  );
}
function fieldHtml(value) {
  if (Array.isArray(value) && value.every((v) => typeof v === "string"))
    return value.length
      ? value.map((s) => `<p>${escape(s)}</p>`).join("")
      : '<p class="empty-field">No values supplied.</p>';
  if (value && typeof value === "object")
    return `<pre class="source-json">${escape(JSON.stringify(value, null, 2))}</pre>`;
  if (value === null || value === "")
    return '<p class="empty-field">Not supplied in this source.</p>';
  const text = String(value);
  return text.length > 1500
    ? `<p>${escape(text.slice(0, 1500))}…</p><details><summary>Show complete field</summary><p>${escape(text)}</p></details>`
    : `<p>${escape(text)}</p>`;
}
function openDialog(title, kicker, body) {
  $("#dialog-content").innerHTML =
    `<div class="dialog-heading"><div><div class="eyebrow">${escape(kicker)}</div><h2 id="dialog-title">${escape(title)}</h2></div><button type="button" class="icon-button" data-action="close-dialog" aria-label="Close source panel">${icon("close")}</button></div><div class="dialog-body">${body}</div>`;
  if (!$("#source-dialog").open) $("#source-dialog").showModal();
}
function showSource(id, pointers) {
  const c = selectedCase(),
    source = c.evidence[id];
  if (!source) return toast("This source is not included in the saved case.");
  const paper = id.startsWith("PMID:");
  let body = `<div class="source-intro"><span class="source-type">${paper ? (source.access_level === "abstract" ? "Abstract & metadata retrieved" : "Metadata only") : `Verified ClinVar snapshot · ${date(source.release_date)}`}</span><p>${escape(paper ? source.title : source.variant_name)}</p>${paper ? `<a class="external-link" href="https://pubmed.ncbi.nlm.nih.gov/${encodeURIComponent(source.pmid)}/" target="_blank" rel="noopener noreferrer">Open full source on PubMed ${icon("external")}</a>` : `<p class="source-record-meta">${escape(source.rcv_accession)}.${escape(source.rcv_version)} · ${escape(source.condition_name)}</p>`}</div>`;
  for (const pointer of pointers) {
    const excerpt = paper && pointer === "/abstract";
    let value;
    try {
      value = excerpt
        ? source._abstract_excerpt
        : resolveField(source, pointer);
    } catch {
      value = "This field is not included in the portable export.";
    }
    body += `<section class="source-field"><div class="source-field-heading"><h3>${escape(fieldName(pointer))}</h3><code>${escape(pointer)}</code></div>${fieldHtml(value)}${excerpt ? `<p class="excerpt-note">${source.access_level === "metadata_only" ? "No abstract was returned with this record." : "A short excerpt from the saved abstract is shown here. Use PubMed for the complete abstract; the report’s assessment is based on its saved source."}</p>` : ""}</section>`;
  }
  body +=
    '<div class="source-footnote">A source citation shows traceability. It does not independently establish clinical correctness.</div>';
  openDialog(sourceName(id), "SOURCE INSPECTOR", body);
}
function showEdits() {
  const c = selectedCase();
  if (!c.correction) return;
  const body = `<p class="dialog-lead">A labeled edited copy fixes a limited citation or wording issue. The original report, decision labels and evaluation scores remain unchanged.</p>${c.correction.changes.map((edit) => `<section class="source-field"><h3>${edit.operation === "scope_access_wording" ? "Access wording clarified" : "Condition citations added"}</h3>${edit.added ? edit.added.map((a) => `<p><strong>${sourceName(a.source_id)}</strong> · ${escape(a.verified_value)}</p><code>${escape(a.pointer)}</code>`).join("") : `<div class="edit-before"><span>Original</span><p>${escape(edit.before)}</p></div><div class="edit-after"><span>Edited</span><p>${escape(edit.after)}</p></div>`}</section>`).join("")}<details class="provenance-details"><summary>Report provenance</summary><p>Original SHA-256</p><code>${escape(c.correction.original_sha256)}</code><p>Edited copy SHA-256</p><code>${escape(c.correction.corrected_sha256)}</code></details>`;
  openDialog("A transparent correction", "REPORT VERSIONS", body);
}
function showAbout() {
  const s = state.data.summary;
  openDialog(
    "A clearer view of the evidence.",
    "ABOUT VARIANTTRACE",
    `<p class="dialog-lead">VariantTrace explains how the evidence behind a genetic variant interpretation changed between two historical ClinVar snapshots.</p><ol class="about-steps"><li><span>01</span><div><h3>Compare the records</h3><p>See the earlier and later classifications, submissions and documented rationale.</p></div></li><li><span>02</span><div><h3>Follow the reasoning</h3><p>Inspect the saved report and open its citations to see the source fields.</p></div></li><li><span>03</span><div><h3>Keep the gaps visible</h3><p>Separate a reason for review from whether the underlying evidence can be fully appraised.</p></div></li></ol><div class="about-facts"><div><strong>${s.cases}</strong><span>saved cases</span></div><div><strong>${s.papers}</strong><span>cited papers</span></div><div><strong>${s.edited_copies}</strong><span>edited copies</span></div></div><h3>What the decisions mean</h3><dl class="decision-definitions"><dt>Review warranted</dt><dd>A specific documented finding or rationale merits inspection.</dd><dt>No clear reason</dt><dd>No review reason was identified in the inspected evidence. This does not mean benign.</dd><dt>Cannot determine</dt><dd>An identified evidence gap blocks the review decision.</dd></dl><div class="about-limit"><h3>A research demonstration</h3><p>Both historical classifications were visible. ${s.scored_agreement} of ${s.scored_cases} scored decisions agreed with provisional coding-agent references; ${s.unresolved_references} were left unscored. This is not independent clinical accuracy.</p><p>The demo reads saved data. It does not run an analysis or make a new diagnosis. Original evaluation scores refer to original outputs, including the defects corrected in labeled copies.</p></div>`,
  );
}
let toastTimer;
function toast(message) {
  $("#toast").textContent = message;
  $("#toast").classList.add("visible");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => $("#toast").classList.remove("visible"), 3000);
}

document.addEventListener("click", async (event) => {
  const button = event.target.closest("button");
  if (!button) return;
  if (button.dataset.case) chooseCase(button.dataset.case, true);
  if (button.dataset.tab) {
    state.tab = button.dataset.tab;
    updateUrl();
    renderDetail(true);
    $(`#tab-${state.tab}`).focus({ preventScroll: true });
  }
  if (button.dataset.version) {
    state.version = button.dataset.version;
    renderDetail(true);
    $(`[data-version="${state.version}"]`).focus({ preventScroll: true });
  }
  if (button.dataset.source)
    showSource(button.dataset.source, JSON.parse(button.dataset.pointers));
  if (button.dataset.action === "reset") resetFilters();
  if (button.dataset.action === "browse") {
    $(".browser").scrollIntoView({ block: "start" });
    $("#search").focus({ preventScroll: true });
  }
  if (button.dataset.action === "close-dialog") $("#source-dialog").close();
  if (button.dataset.action === "edits") showEdits();
  if (button.dataset.action === "copy-link") {
    try {
      await navigator.clipboard.writeText(location.href);
      toast("Case link copied");
    } catch {
      openDialog(
        "Share this case",
        "CASE LINK",
        `<p>Copy this link to reopen the selected case.</p><input class="share-link" readonly aria-label="Case link" value="${escape(location.href)}">`,
      );
      $(".share-link").select();
    }
  }
});
$("#source-dialog").addEventListener("click", (event) => {
  if (event.target === $("#source-dialog")) $("#source-dialog").close();
});
$("#about-button").addEventListener("click", () => {
  if (state.data) showAbout();
});
$("#search").addEventListener("input", filterCases);
$("#decision-filter").addEventListener("change", filterCases);
$("#change-filter").addEventListener("change", filterCases);
document.addEventListener("keydown", (event) => {
  if (
    event.key === "/" &&
    !$("#source-dialog").open &&
    !event.target.closest("input,textarea,select,[contenteditable]")
  ) {
    event.preventDefault();
    $("#search").focus();
  }
  const row = event.target.closest("[data-case]");
  if (row && ["ArrowDown", "ArrowUp"].includes(event.key)) {
    event.preventDefault();
    const index = state.visible.findIndex((c) => c.id === row.dataset.case);
    const next =
      state.visible[
        Math.max(
          0,
          Math.min(
            state.visible.length - 1,
            index + (event.key === "ArrowDown" ? 1 : -1),
          ),
        )
      ];
    chooseCase(next.id);
    $(`[data-case="${next.id}"]`).focus();
  }
  if (
    event.target.matches('[role="tab"]') &&
    ["ArrowLeft", "ArrowRight"].includes(event.key)
  ) {
    event.preventDefault();
    const tabs = ["overview", "sources", "gaps"];
    state.tab =
      tabs[
        (tabs.indexOf(state.tab) + (event.key === "ArrowRight" ? 1 : 2)) % 3
      ];
    updateUrl();
    renderDetail(true);
    $(`#tab-${state.tab}`).focus({ preventScroll: true });
  }
});
try {
  const response = await fetch(new URL("./data/cases.json", import.meta.url));
  if (!response.ok) throw new Error("Saved dataset could not be loaded");
  state.data = await response.json();
  const params = new URL(location.href).searchParams;
  const initial = params.get("case");
  state.selected = state.data.cases.some((c) => c.id === initial)
    ? initial
    : "RCV000035563";
  if (!selectedCase()) state.selected = state.data.cases[0].id;
  state.version = selectedCase().edited_report ? "edited" : "original";
  state.tab = ["overview", "sources", "gaps"].includes(params.get("view"))
    ? params.get("view")
    : "overview";
  $("#total-count").textContent = state.data.summary.cases;
  $("#dataset-stats").innerHTML =
    `<div><strong>${state.data.summary.cases}</strong><span>public cases</span></div><div><strong>${state.data.summary.classification_changes}</strong><span>label changes</span></div><div><strong>${state.data.summary.papers}</strong><span>cited papers</span></div>`;
  state.visible = state.data.cases;
  updateUrl();
  renderList();
  renderDetail();
  $(`[data-case="${state.selected}"]`)?.scrollIntoView({ block: "nearest" });
} catch (error) {
  $("#result-count").textContent = "Dataset unavailable";
  $("#case-detail").innerHTML =
    `<div class="empty-detail"><h2>The saved cases could not be loaded.</h2><p>Serve this demo with <code>python3 demo_server.py</code> and reload the page.</p></div>`;
  console.error(error);
}
