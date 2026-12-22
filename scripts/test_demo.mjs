// DOM interaction checks, not a browser rendering or visual-fidelity test.
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { createRequire } from "node:module";
import vm from "node:vm";

const require = createRequire(new URL("../web/package.json", import.meta.url));
const { parseHTML } = require("linkedom");
const html = await readFile(
  new URL("../web/index.html", import.meta.url),
  "utf8",
);
const app = await readFile(new URL("../web/app.js", import.meta.url), "utf8");
const data = JSON.parse(
  await readFile(new URL("../web/data/cases.json", import.meta.url), "utf8"),
);
let checks = 0;
const check = (name, fn) => {
  fn();
  checks++;
  process.stdout.write(`✓ ${name}\n`);
};

async function boot(url = "http://127.0.0.1:8000/", payload = data) {
  const { window, document } = parseHTML(html);
  const location = new URL(url);
  const dialog = document.querySelector("dialog");
  Object.defineProperty(dialog, "open", {
    get: () => dialog.hasAttribute("open"),
  });
  dialog.showModal = () => dialog.setAttribute("open", "");
  dialog.close = () => dialog.removeAttribute("open");
  window.HTMLElement.prototype.scrollIntoView = () => {};
  const select = document.querySelector("select");
  Object.defineProperty(select, "value", { value: "all", writable: true });
  let copied = "";
  const context = vm.createContext({
    document,
    location,
    URL,
    console,
    history: {
      replaceState: (_state, _unused, url) => {
        location.href = url.href;
      },
    },
    navigator: {
      clipboard: {
        writeText: async (text) => {
          copied = text;
        },
      },
    },
    matchMedia: () => ({ matches: false }),
    fetch: async () => ({
      ok: true,
      json: async () => structuredClone(payload),
    }),
    setTimeout: () => 0,
    clearTimeout: () => {},
  });
  const transformed = app.replaceAll(
    "import.meta.url",
    JSON.stringify("http://127.0.0.1:8000/app.js"),
  );
  await vm.runInContext(`(async () => { ${transformed}\n })()`, context);
  const $ = (s) => document.querySelector(s);
  const all = (s) => [...document.querySelectorAll(s)];
  async function click(selector) {
    const target = typeof selector === "string" ? $(selector) : selector;
    assert.ok(target, `missing click target ${selector}`);
    target.dispatchEvent(
      new window.Event("click", { bubbles: true, cancelable: true }),
    );
    await new Promise(setImmediate);
  }
  function change(selector, value, event = "change") {
    const target = $(selector);
    target.value = value;
    target.dispatchEvent(new window.Event(event, { bubbles: true }));
  }
  function key(selector, value) {
    const event = new window.Event("keydown", {
      bubbles: true,
      cancelable: true,
    });
    Object.defineProperty(event, "key", { value });
    $(selector).dispatchEvent(event);
  }
  return { $, all, click, change, key, location, copied: () => copied };
}

const ui = await boot();
check("50 actual cases load with the featured case selected", () => {
  assert.equal(ui.all("[data-case]").length, 50);
  assert.equal(
    ui.$("[data-case][aria-pressed=true]").dataset.case,
    "RCV000035563",
  );
  assert.match(ui.$("#case-detail").textContent, /Edited copy/);
});
ui.change("#search", "SCN1A", "input");
check("search selects the matching gene", () => {
  assert.equal(ui.all("[data-case]").length, 1);
  assert.match(ui.$("#case-detail").textContent, /SCN1A/);
});
ui.change("#search", "", "input");
ui.change("#decision-filter", "cannot_determine");
check("decision filter shows the 12 saved abstentions", () =>
  assert.equal(ui.all("[data-case]").length, 12),
);
ui.$("#change-filter").checked = true;
ui.change("#change-filter", "on");
check("combined classification-change filter is consistent", () =>
  assert.equal(ui.all("[data-case]").length, 12),
);
ui.change("#search", "no-such-variant-0000", "input");
check("empty results explain recovery", () => {
  assert.equal(ui.all("[data-case]").length, 0);
  assert.match(ui.$("#case-detail").textContent, /Clear your filters/);
});
await ui.click("[data-action=reset]");
await ui.click('[data-case="RCV000035563"]');
await ui.click('[data-version="original"]');
check("original report is explicitly selectable", () =>
  assert.equal(
    ui.$('[data-version="original"]').getAttribute("aria-pressed"),
    "true",
  ),
);
await ui.click('[data-version="edited"]');
await ui.click('[data-action="edits"]');
check("correction panel shows source changes and preserved decisions", () => {
  assert.ok(ui.$("dialog").open);
  assert.match(
    ui.$("#dialog-content").textContent,
    /Condition citations added/,
  );
  assert.match(ui.$("#dialog-content").textContent, /decision labels/);
});
await ui.click('[data-action="close-dialog"]');
await ui.click('[data-source="old"]');
check("record citations open saved source fields", () => {
  assert.ok(ui.$("dialog").open);
  assert.equal(ui.$("#dialog-title").textContent, "2016 record");
  assert.ok(ui.all(".source-field").length > 0);
});
await ui.click('[data-action="close-dialog"]');
await ui.click('[data-tab="sources"]');
check("sources tab displays the real cited papers", () =>
  assert.equal(ui.all(".paper-card").length, 3),
);
const abstract = ui
  .all("[data-source]")
  .find(
    (b) =>
      b.dataset.source.startsWith("PMID:") &&
      JSON.parse(b.dataset.pointers).includes("/abstract"),
  );
await ui.click(abstract);
check("abstract citations are labeled excerpts", () =>
  assert.match(
    ui.$("#dialog-content").textContent,
    /short excerpt from the saved abstract/,
  ),
);
await ui.click('[data-action="close-dialog"]');
await ui.click('[data-tab="gaps"]');
check("evidence gaps show the saved next actions", () => {
  assert.equal(ui.all(".gap-card").length, 2);
  assert.match(ui.$("#case-panel").textContent, /Next step/);
});
await ui.click('[data-action="copy-link"]');
check("case links retain the selected case and tab", () => {
  assert.match(ui.copied(), /case=RCV000035563/);
  assert.match(ui.copied(), /view=gaps/);
});
await ui.click("#about-button");
check("demo context states provisional evaluation scope", () =>
  assert.match(
    ui.$("#dialog-content").textContent,
    /not independent clinical accuracy/,
  ),
);
const linked = await boot("http://127.0.0.1:8000/?case=RCV000163302&view=gaps");
check("deep links restore another case and tab", () => {
  assert.match(linked.$("#case-detail").textContent, /FLCN/);
  assert.equal(
    linked.$('[data-tab="gaps"]').getAttribute("aria-selected"),
    "true",
  );
});
linked.key('[role="tab"][aria-selected="true"]', "ArrowLeft");
check("tabs support arrow-key navigation", () =>
  assert.equal(
    linked.$('[data-tab="sources"]').getAttribute("aria-selected"),
    "true",
  ),
);
const unsafe = structuredClone(data);
unsafe.cases.find((c) => c.id === "RCV000035563").condition =
  '<img id="source-injection" src="x" onerror="alert(1)">';
const escaped = await boot(undefined, unsafe);
check("source strings render as text, not executable HTML", () => {
  assert.equal(escaped.$("#source-injection"), null);
  assert.match(escaped.$(".detail-condition").textContent, /<img/);
});
process.stdout.write(
  `\n${checks} DOM checks passed. Browser rendering was not exercised.\n`,
);
