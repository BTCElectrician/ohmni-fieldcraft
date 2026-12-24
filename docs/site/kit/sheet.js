// A printed calculation sheet for one answer: Letter portrait, clean in black and white, saved to PDF
// through the browser's own print window. It lays out what the calculator returned (the answer, each
// check with its own PASS, MARGINAL, HOLD or FAIL, every numbered step, the notes and the code basis)
// and the inputs that produced it. Nothing here computes an electrical result.
//
// The title block has blanks the person can type into before printing. Nothing typed there is kept,
// remembered or sent anywhere; closing the sheet throws it away.
//
// Display helpers (label, tidy, parseMarkdown, inlineMd) come from site.js on window.Spellbook, so the
// sheet reads numbers and markdown exactly as the card page does.

import { jobUrl } from "./share.js";
import { qrSvg } from "./qr.js";

// Where the spell book is published. A sheet printed from a copy on this computer links there instead,
// since an address on 127.0.0.1 or localhost opens nothing for anyone else.
const PUBLIC = "https://btcelectrician.github.io/ohmni-fieldcraft/site/";
const LOCAL = /^(localhost|127\.\d+\.\d+\.\d+|\[::1\])$/;

/** The address a printed link should use for this card page. */
export function linkBase(loc = globalThis.location) {
  if (!loc) return "";
  return LOCAL.test(loc.hostname) ? `${PUBLIC}card.html${loc.search}` : `${loc.origin}${loc.pathname}${loc.search}`;
}

const SHEET_CSS = new URL(`./sheet.css${new URL(import.meta.url).search}`, import.meta.url).href;
const LONG_LIST = 24; // a list of more plain values than this is summarized in the inputs table
// Answer entries that only repeat the whole input back; the inputs table already has it.
const ECHO_KEYS = new Set(["commercial_service_study_input"]);
const HEADINGS = new Set(["Checks that need attention", "The answer", "What to confirm on this job", "Checks",
  "Watch for", "What you gave me", "The work"]);
const STATES = {
  pass: { word: "PASS", shape: '<circle cx="6" cy="6" r="4.6"/><path d="M3.6 6.2l1.7 1.7 3.2-3.6"/>' },
  marginal: { word: "MARGINAL", shape: '<path d="M6 1.2l4.8 4.8L6 10.8 1.2 6z"/><path d="M3.8 6h4.4"/>' },
  hold: { word: "HOLD", shape: '<path d="M6 1.3l5 9.2H1z"/><path d="M6 4.6v3M6 8.8v.3"/>' },
  fail: { word: "FAIL", shape: '<rect x="1.4" y="1.4" width="9.2" height="9.2"/><path d="M3.8 3.8l4.4 4.4M8.2 3.8L3.8 8.2"/>' },
};
const STATE_ORDER = ["fail", "hold", "marginal", "pass"];

function helpers() {
  const S = globalThis.Spellbook;
  if (!S || !S.label || !S.tidy || !S.parseMarkdown || !S.inlineMd) {
    throw new Error("The calculation sheet needs site.js loaded on the page first.");
  }
  return S;
}

// The fonts have no square root sign; its fallback is set a little larger so its bar clears the figure.
function rootSign(markup) {
  return markup.replace(/√/g, '<span class="fc-root">√</span>');
}

function esc(text) {
  return String(text).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

// ---------- reading values the way the card page shows them ----------

function show(S, value) {
  if (value === null || value === undefined) return "—";
  if (typeof value === "boolean") return value ? "Yes" : "No";
  if (typeof value === "string" && /^[a-z]+(_[a-z]+)+$/.test(value)) return value.replace(/_/g, " ");
  return S.tidy(value);
}

function pathText(S, parts) {
  // site.js names a path the way its form does ("Segment 1 › Length (ft)") when it shares pathLabel.
  if (S.pathLabel && parts.every((p) => typeof p === "number" || /^[a-z][a-z0-9_]*$/.test(p))) {
    return S.pathLabel(parts.map((p) => (typeof p === "number" ? `[${p}]` : `.${p}`)).join("").replace(/^\./, "").replace(/\.\[/g, "["));
  }
  const out = [];
  for (const part of parts) {
    if (typeof part === "number" && out.length) out[out.length - 1] = `${out[out.length - 1]} ${part + 1}`;
    else out.push(S.label(String(part)));
  }
  return out.join(" › ");
}

/** Rows of [label, value text] for every leaf of a value, nested rows named "Segment 1 › Length (ft)". */
function flatten(S, value, parts, rows, whereFull = "") {
  if (Array.isArray(value)) {
    if (value.every((v) => v === null || typeof v !== "object")) {
      const items = value.map((v) => show(S, v));
      const text = !items.length ? "none" : items.length > LONG_LIST
        ? `${items.length.toLocaleString("en-US")} values: ${items.slice(0, 3).join(", ")} … ${items[items.length - 1]}.${whereFull ? ` ${whereFull}` : ""}`
        : items.join(", ");
      rows.push([pathText(S, parts), text]);
    } else value.forEach((item, i) => flatten(S, item, [...parts, i], rows, whereFull));
    return rows;
  }
  if (value && typeof value === "object") {
    const keys = Object.keys(value);
    if (!keys.length) rows.push([pathText(S, parts), "none"]);
    for (const key of keys) flatten(S, value[key], [...parts, key], rows, whereFull);
    return rows;
  }
  rows.push([pathText(S, parts), show(S, value)]);
  return rows;
}

// ---------- the engine worksheet's own notes, edition and code basis ----------

/** What the engine's worksheet says besides the answer, checks and steps, split into parts. */
export function worksheetNotes(worksheet) {
  const notes = { lead: [], confirm: [], basis: [], edition: [], method: [] };
  const lines = String(worksheet || "").split("\n");
  let section = null;
  for (let i = 1; i < lines.length; i++) {
    const line = lines[i];
    if (!line.trim() || /^=+$/.test(line)) continue;
    if (HEADINGS.has(line)) { section = line; continue; }
    if (/^\s/.test(line)) {
      if (section !== "What to confirm on this job") continue;
      const item = line.trim();
      if (item.startsWith("- ")) notes.confirm.push(item.slice(2));
      else if (notes.confirm.length) notes.confirm[notes.confirm.length - 1] += ` ${item}`;
      continue;
    }
    if (section === "What you gave me" || section === "The work") break; // the closing lines follow the work
    if (/^Code edition:/.test(line)) notes.edition.push(line);
    else if (/^method_id:/.test(line)) notes.method.push(line.replace(/^method_id:\s*/, ""));
    else (/^(NEC |Checked against |Selected |Code |Reference)/.test(line) ? notes.basis : notes.lead).push(line);
    section = null;
  }
  return notes;
}

// ---------- markdown worksheet (toolkit tools) to print HTML ----------

function markdownHtml(S, text) {
  const out = [];
  const list = (block) => {
    const tag = block.ordered ? "ol" : "ul";
    const start = block.ordered && block.start !== 1 ? ` start="${Number(block.start)}"` : "";
    return `<${tag}${start}>${block.items.map((item) =>
      `<li>${S.inlineMd(item.text)}${item.children ? list(item.children) : ""}</li>`).join("")}</${tag}>`;
  };
  for (const block of S.parseMarkdown(text)) {
    if (block.type === "heading") out.push(`<h${Math.min(6, block.level + 2)} class="fc-md-h">${S.inlineMd(block.text)}</h${Math.min(6, block.level + 2)}>`);
    else if (block.type === "paragraph") out.push(`<p>${S.inlineMd(block.text)}</p>`);
    else if (block.type === "list") out.push(list(block));
    else if (block.type === "rule") out.push("<hr>");
    else if (block.type === "table") {
      const align = (i) => (block.align[i] ? ` style="text-align:${esc(block.align[i])}"` : "");
      out.push(`<table class="fc-grid"><thead><tr>${block.head.map((h, i) => `<th${align(i)}>${S.inlineMd(h)}</th>`).join("")}</tr></thead>`
        + `<tbody>${block.rows.map((row) => `<tr>${row.map((c, i) => `<td${align(i)}>${S.inlineMd(c)}</td>`).join("")}</tr>`).join("")}</tbody></table>`);
    } else if (block.type === "code") out.push(`<pre class="fc-code">${esc(block.text)}</pre>`);
  }
  return `<div class="fc-md">${out.join("\n")}</div>`;
}

// ---------- the sheet ----------

function stateMark(state) {
  const s = STATES[state] || { word: String(state).toUpperCase(), shape: "" };
  return `<span class="fc-state fc-${esc(state)}"><svg viewBox="0 0 12 12" aria-hidden="true">${s.shape}</svg>${esc(s.word)}</span>`;
}

function svgMarkup(svg) {
  if (!svg) return "";
  if (typeof svg === "string") return svg;
  if (typeof XMLSerializer !== "undefined" && svg.nodeType === 1) {
    const copy = svg.cloneNode(true);
    if (!copy.getAttribute("xmlns")) copy.setAttribute("xmlns", "http://www.w3.org/2000/svg");
    return new XMLSerializer().serializeToString(copy);
  }
  return "";
}

function blank(name, label, wide) {
  return `<label class="fc-blank${wide ? " fc-wide" : ""}"><span>${esc(label)}</span><input type="text" name="${esc(name)}" autocomplete="off" spellcheck="false"></label>`;
}

function isOption(check, alternatives) {
  return (alternatives || []).some((pattern) => new RegExp(pattern).test(check.name));
}

// ---------- inputs: grouped, named as a person reads them, unit beside the value ----------

const singular = (text) => text.replace(/ies$/, "y").replace(/([^s])s$/, "$1");

/** "Length (ft)" -> ["Length", "ft"]. */
function splitUnit(text) {
  const m = String(text).match(/^(.*\S)\s+\(([^()]+)\)$/);
  return m ? [m[1], m[2]] : [String(text), ""];
}

const isNumber = (v) => typeof v === "number" || (typeof v === "string" && /^-?\d+(\.\d+)?$/.test(v));

function withUnit(S, value, unit, whereFull) {
  const numeric = isNumber(value) || (Array.isArray(value) && value.length > 0 && value.every(isNumber));
  let text;
  if (Array.isArray(value)) {
    const items = value.map((v) => show(S, v));
    text = !items.length ? "none" : items.length > LONG_LIST
      ? `${items.length.toLocaleString("en-US")} values: ${items.slice(0, 3).join(", ")} … ${items[items.length - 1]}.${whereFull ? ` ${whereFull}` : ""}`
      : items.join(", ");
  } else text = show(S, value);
  if (!unit || !numeric || (Array.isArray(value) && value.length > LONG_LIST)) return unit && !numeric ? `${text} (${unit})` : text;
  return unit === "%" ? `${text}%` : `${text} ${unit}`;
}

const isRows = (v) => Array.isArray(v) && v.some((x) => x && typeof x === "object");

/**
 * The inputs as groups: the job's own values first, then one group per part and per row of a list,
 * each row titled by its own name or label ("Panel LA (segment 1)"), rows inside rows in groups of
 * their own ("Alternative 1 › Boundary 1 (Invented feeder)").
 */
export function inputGroups(S, inputs, whereFull = "") {
  const groups = [];
  const walk = (value, title, prefix) => {
    const group = { title, rows: [] };
    groups.push(group);
    const later = [];
    for (const [key, v] of Object.entries(value || {})) {
      const [name, unit] = splitUnit(S.label(key));
      if (isRows(v)) later.push([name, v]);
      else if (v && typeof v === "object" && !Array.isArray(v)) later.push([name, v]);
      else group.rows.push([name, withUnit(S, v, unit, whereFull)]);
    }
    for (const [name, v] of later) {
      const where = prefix ? `${prefix} › ` : "";
      if (!Array.isArray(v)) { walk(v, `${where}${name}`, `${where}${name}`); continue; }
      v.forEach((item, i) => {
        const what = `${singular(name)} ${i + 1}`;
        const own = item && (typeof item.name === "string" ? item.name : typeof item.label === "string" ? item.label : "");
        const { name: _n, label: _l, ...rest } = item || {};
        const rest2 = own ? rest : item || {};
        walk(rest2, `${where}${own ? `${own} (${what.toLowerCase()})` : what}`, `${where}${what}`);
      });
    }
  };
  walk(inputs, "", "");
  return groups.filter((g) => g.rows.length);
}

// ---------- reference table names: kept for tracing, out of the sentences ----------

const SNAKE = "[a-z][a-z0-9]*_[a-z0-9_]+";
const TABLE_GROUP = new RegExp(`\\s*\\((${SNAKE}(?:,\\s*${SNAKE})*)\\)`, "g");
const TABLE_TAIL = new RegExp(`:\\s*(${SNAKE}(?:,\\s*${SNAKE})*)\\s*$`);

function untable(text, found) {
  let out = String(text).replace(TABLE_GROUP, (all, names) => { names.split(/,\s*/).forEach((n) => found.add(n)); return ""; });
  const tail = out.match(TABLE_TAIL);
  if (tail) {
    tail[1].split(/,\s*/).forEach((n) => found.add(n));
    out = `${out.slice(0, tail.index)}: the reference tables listed at the end of this sheet`;
  }
  return out;
}

/**
 * The sheet as HTML. Options: card {number, title, blurb}, tool (its registered name), inputs (the
 * inputs that produced `result`), result (the bridge's ok result), svg (the picture as drawn: markup
 * or an SVG element; defaults to the result's own figure), question, summary, bundle (the calculators'
 * version), link (the job link; built from `example` when not given, on `base` when that is given),
 * qr (an SVG of the link), alternatives, printedAt, scale (what the picture draws to scale, from the
 * scene; without it the sheet says "Not to scale").
 *
 * Page 1 stands alone: title block, question, answer with every check, and the picture. The inputs
 * start page 2.
 */
export function sheetHtml(options) {
  const S = helpers();
  const { card = {}, tool, inputs, result, bundle, alternatives } = options;
  if (!result || !result.ok) throw new Error("There is no answer to print yet. Run the calculator first.");
  const title = card.title || result.title || tool;
  const question = options.question || card.question || card.blurb || "";
  const printedAt = options.printedAt || new Date();
  let link = options.link || "";
  if (!link && options.example !== undefined) {
    try { link = jobUrl(tool, inputs, options.example, { bundle, base: options.base }); } catch { link = ""; }
  }
  const checks = result.checks || [];
  const steps = result.steps || [];
  const warnings = result.warnings || [];
  const engine = result.kind !== "toolkit";
  const notes = engine ? worksheetNotes(result.worksheet) : { lead: [], confirm: [], basis: [], edition: [], method: [] };
  const answers = Object.entries(result.answer || {}).filter(([k]) => !ECHO_KEYS.has(k) && k !== "method_id");
  if (result.answer && result.answer.method_id) notes.method.push(String(result.answer.method_id));
  const tables = new Set();
  const page1 = [];
  const parts = [];

  // Title block: typed blanks only, no signature or seal line.
  page1.push(`<section class="fc-titleblock" aria-label="Title block">
  <div class="fc-tb-head"><div class="fc-tb-brand">Ohmni Fieldcraft<br><span>Calculation sheet</span></div>
    <div class="fc-tb-subject"><strong>${esc(card.number ? `Card ${card.number}: ` : "")}${esc(title)}</strong>
    <span class="fc-tb-tool">Calculator: ${esc(tool)}</span></div></div>
  <div class="fc-tb-row">${blank("project", "Project", true)}${blank("location", "Location", true)}${blank("job_no", "Job number")}</div>
  <div class="fc-tb-row">${blank("prepared", "Prepared by")}${blank("prepared_date", "Date")}${blank("checked", "Checked by")}${blank("checked_date", "Date")}${blank("sheet", "Sheet")}${blank("of", "Of")}${blank("revision", "Revision")}</div>
</section>`);

  page1.push(`<p class="fc-limits"><strong>Arithmetic, not an approval.</strong> What the calculator worked out from the
inputs on this sheet. It does not approve the work or show that it meets code; check every code value in your own code
book. The engineer of record and the inspector decide.</p>`);

  if (question) page1.push(`<p class="fc-question"><span class="fc-q">Question</span> ${esc(S.tidy(question))}</p>`);

  // The answer: the calculator's first answer line, then every check in its own words.
  const lead = answers[0];
  // Only a plain value makes a headline; a nested answer reads better in Results.
  // The card's own answer leads when the page gives one; the calculator's first plain value otherwise.
  const said = options.answer && options.answer.value ? options.answer : null;
  const plainLead = !said && lead && (lead[1] === null || typeof lead[1] !== "object") ? lead : null;
  const headline = plainLead ? show(S, plainLead[1]) : "";
  const counts = STATE_ORDER.map((st) => [st, checks.filter((c) => c.state === st).length]).filter(([, n]) => n);
  const ordered = [...checks].sort((a, b) => STATE_ORDER.indexOf(a.state) - STATE_ORDER.indexOf(b.state));
  page1.push(`<section class="fc-sec fc-keep fc-result"><h2>Answer</h2>
  ${said ? `<p class="fc-headline"><span class="fc-headline-v">${esc(S.tidy(said.value))}</span> <span class="fc-headline-k">${esc(said.word)}</span></p>${said.says ? `<p class="fc-says">${esc(S.tidy(said.says))}</p>` : ""}` : ""}
  ${plainLead ? `<p class="fc-headline">${/^(answer|result|verdict)$/i.test(plainLead[0]) ? "" : `<span class="fc-headline-k">${esc(S.label(plainLead[0]))}</span> `}<span class="fc-headline-v">${esc(headline)}</span></p>` : ""}
  ${counts.length ? `<p class="fc-counts">Checks: ${counts.map(([st, n]) => `${n} ${stateMark(st)}`).join(", ")}</p>`
    : said ? "" : `<p class="fc-counts">This calculator lists no pass or fail checks for this job; read the answer and the work.</p>`}
  ${ordered.length ? `<table class="fc-grid fc-checks"><tbody>${ordered.map((c) => `<tr><td>${stateMark(c.state)}</td><td><div class="fc-check-name">${esc(S.tidy(c.name))}${isOption(c, alternatives) ? " <span class=\"fc-note\">(one of the options)</span>" : ""}</div>${c.detail ? `<div class="fc-check-detail">${esc(S.tidy(c.detail))}</div>` : ""}</td></tr>`).join("")}</tbody></table>` : ""}
</section>`);

  // The live picture comes in as a self-contained SVG this page drew (standaloneSvg below) and is set in
  // the sheet as it is; a calculator's own figure is shown as an image.
  const drawn = svgMarkup(options.svg);
  if (drawn) {
    page1.push(`<section class="fc-sec fc-figure"><h2>Picture as drawn</h2>
<div class="fc-figure-art">${drawn}</div>
<p class="fc-note">Drawn by the card from the inputs and results on this sheet. ${options.scale ? esc(S.tidy(options.scale)) : "Not to scale."} States are shown by shape and word as well as colour.</p></section>`);
  } else if (result.figure_svg) {
    page1.push(`<section class="fc-sec fc-figure"><h2>Picture as drawn</h2>
<div class="fc-figure-art"><img src="data:image/svg+xml;charset=utf-8,${encodeURIComponent(result.figure_svg)}" alt="${esc(`Drawing for ${title}`)}"></div></section>`);
  }

  const groups = inputGroups(S, inputs || {}, link ? "Every value is in the job link." : "Keep the full list with this sheet.");
  parts.push(`<section class="fc-sec fc-inputs"><h2>Inputs</h2><div class="fc-in-cols">${groups.map((g) => `<div class="fc-in-group${g.rows.length > 14 ? " fc-in-long" : ""}">
${g.title ? `<h3>${esc(g.title)}</h3>` : ""}<dl>${g.rows.map(([k, v]) => `<div><dt>${esc(k)}</dt><dd>${esc(v)}</dd></div>`).join("")}</dl></div>`).join("")}</div>
<p class="fc-note">Values as entered on the card.</p></section>`);

  // Results: every figure the calculator returned, less what page 1 already says.
  if (answers.length) {
    const printed = new Set([headline, ...checks.map((c) => S.tidy(c.name)), ...checks.map((c) => S.tidy(c.detail || ""))].filter(Boolean));
    const rows = [];
    for (const [key, value] of answers.slice(plainLead ? 1 : 0)) flatten(S, value, [key], rows);
    const kept = rows.filter(([, v]) => !printed.has(v));
    if (kept.length) {
      parts.push(`<section class="fc-sec fc-results"><h2>Results</h2><dl class="fc-res-cols">${kept.map(([k, v]) =>
        `<div><dt>${esc(k)}</dt><dd>${esc(v)}</dd></div>`).join("")}</dl></section>`);
    }
  }

  if (steps.length) {
    parts.push(`<section class="fc-sec"><h2>Calculation</h2><ol class="fc-steps">${steps.map((st) => `<li>
  <div class="fc-step-label">${esc(S.tidy(st.label || ""))}</div>
  ${st.formula ? `<div class="fc-step-row"><span>Formula</span><span>${rootSign(esc(S.tidy(st.formula)))}</span></div>` : ""}
  ${st.substitution ? `<div class="fc-step-row"><span>With values</span><span>${rootSign(esc(S.tidy(st.substitution)))}</span></div>` : ""}
  ${st.result ? `<div class="fc-step-row fc-step-result"><span>Result</span><span>${esc(S.tidy(st.result))}</span></div>` : ""}
</li>`).join("")}</ol></section>`);
  }

  if (!engine && result.worksheet) {
    parts.push(`<section class="fc-sec"><h2>Calculation worksheet</h2>${markdownHtml(S, result.worksheet)}</section>`);
  }

  const lead2 = notes.lead.map((n) => untable(S.tidy(n), tables));
  const confirm = notes.confirm.map((n) => untable(S.tidy(n), tables));
  if (lead2.length || confirm.length || warnings.length) {
    parts.push(`<section class="fc-sec"><h2>Assumptions and warnings</h2>
${lead2.length ? `<ul class="fc-list">${lead2.map((n) => `<li>${esc(n)}</li>`).join("")}</ul>` : ""}
${confirm.length ? `<h3>To confirm on this job</h3><ul class="fc-list">${confirm.map((n) => `<li>${esc(n)}</li>`).join("")}</ul>` : ""}
${warnings.length ? `<h3>Watch for</h3><ul class="fc-list">${warnings.map((w) => `<li>${esc(S.tidy(w))}</li>`).join("")}</ul>` : ""}
</section>`);
  }

  const basis = [...notes.edition, ...notes.basis].map((n) => untable(S.tidy(n), tables));
  if (basis.length) {
    parts.push(`<section class="fc-sec"><h2>Code basis, as the calculator cites it</h2><ul class="fc-list">
${basis.map((n) => `<li>${esc(n)}</li>`).join("")}</ul>
<p class="fc-note">Section numbers are given as the calculator cites them. Read the sections in your own code book; this sheet does not quote code text.</p></section>`);
  }

  // The reader's own date, not London's: an evening job is not dated tomorrow.
  const two = (n) => String(n).padStart(2, "0");
  const date = `${printedAt.getFullYear()}-${two(printedAt.getMonth() + 1)}-${two(printedAt.getDate())}`;
  const edition = notes.edition.length ? notes.edition.map((e) => e.replace(/^Code edition:\s*/, "")).join("; ") : "as stated in the worksheet above";
  parts.push(`<section class="fc-sec fc-keep fc-repro"><h2>To reproduce this sheet</h2><div class="fc-repro-body"><dl class="fc-repro-kv">
<div><dt>Calculator</dt><dd>${esc(tool)}${notes.method.length ? ` (method ${esc(notes.method.join(", "))})` : ""}${bundle ? `, bundle ${esc(bundle)}` : ""}</dd></div>
<div><dt>Code edition</dt><dd>${esc(edition)}</dd></div>
<div><dt>Worked out</dt><dd>${esc(date)}, in the browser, by the Ohmni Fieldcraft calculators</dd></div>
<div><dt>Job link</dt><dd class="fc-link">${link ? esc(link) : "No link for this job: keep the inputs above with this sheet."}</dd></div>
</dl>${options.qr ? `<div class="fc-qr">${options.qr}</div>` : ""}</div>
${link ? `<p class="fc-note">Opening the link shows these inputs on the card${options.qr ? "; the square code holds the same link" : ""}. Anyone with the link sees the numbers in it.</p>` : ""}
${tables.size ? `<p class="fc-note fc-tables">Reference tables used: ${esc([...tables].join(", "))}.</p>` : ""}</section>`);

  const running = `${card.number ? `Card ${card.number} · ` : ""}${title}`;
  const foot = `Arithmetic, not an approval. Check values in your own code book.`;
  const stamp = `${tool}${bundle ? ` · ${bundle}` : ""} · ${date}`;
  return `<article class="fc-sheet" aria-label="Calculation sheet" data-foot="${esc(foot)}" data-stamp="${esc(stamp)}">
<table class="fc-frame">
<thead><tr><td><div class="fc-running"><span>Ohmni Fieldcraft calculation sheet · ${esc(running)}</span><span class="fc-running-project" data-mirror="project"></span></div></td></tr></thead>
<tfoot><tr><td><div class="fc-running fc-running-foot"><span>${esc(foot)}</span><span>${esc(stamp)}</span></div></td></tr></tfoot>
<tbody><tr><td>
<div class="fc-page1${drawn || result.figure_svg ? " fc-alone" : ""}">${page1.join("\n")}</div>
<div class="fc-rest">${parts.join("\n")}</div>
</td></tr></tbody>
</table>
</article>`;
}

// ---------- on the page ----------

let cssReady = null;

function loadCss() {
  cssReady ??= new Promise((resolve) => {
    const link = document.createElement("link");
    link.rel = "stylesheet";
    link.href = SHEET_CSS;
    link.onload = () => resolve();
    link.onerror = () => resolve(); // printing still works, only plainer
    document.head.append(link);
  });
  return cssReady;
}

let open = null;

/** Show the sheet over the page with a print button. Returns { close }. */
export async function openSheet(options) {
  const markup = sheetHtml(options);
  await loadCss();
  if (open) open.close();
  const opener = document.activeElement;
  const root = document.createElement("div");
  root.className = "fc-sheet-root";
  root.setAttribute("role", "dialog");
  root.setAttribute("aria-modal", "true");
  root.setAttribute("aria-label", "Calculation sheet");
  root.innerHTML = `<div class="fc-sheet-bar">
  <p><strong>Calculation sheet.</strong> Type into the title block if you like, then print or save it as a PDF from the print window. Nothing you type here is kept or sent.</p>
  <div class="fc-sheet-actions"><button type="button" class="primary" data-act="print">Print or save as PDF</button>
  <button type="button" class="quiet" data-act="close">Close</button></div></div>
<div class="fc-paper">${markup}</div>`;
  const mirror = root.querySelector('[data-mirror="project"]');
  const project = root.querySelector('input[name="project"]');
  project.addEventListener("input", () => { mirror.textContent = project.value; });
  const close = () => {
    root.remove();
    document.body.classList.remove("fc-sheet-open");
    document.removeEventListener("keydown", onKey, true);
    if (open && open.root === root) open = null;
    if (opener && opener.focus) opener.focus();
  };
  const onKey = (event) => { if (event.key === "Escape") close(); };
  root.querySelector('[data-act="close"]').addEventListener("click", close);
  root.querySelector('[data-act="print"]').addEventListener("click", () => window.print());
  document.addEventListener("keydown", onKey, true);
  document.body.append(root);
  document.body.classList.add("fc-sheet-open");
  pageFooter(root);
  fitFirstPage(root);
  root.querySelector('[data-act="print"]').focus();
  open = { root, close };
  return open;
}

// Letter, with the margins in sheet.css: the height a page's content has, in CSS pixels.
const PAGE_HEIGHT = (11 - 0.5 - 0.55) * 96;
const PRINT_WIDTH = "7.4in";

/**
 * Page 1 stands alone: the picture is given the height left on it after the title block, question
 * and answer, measured on a copy laid out at the printed width.
 */
function fitFirstPage(root) {
  const sheet = root.querySelector(".fc-sheet");
  const art = root.querySelector(".fc-page1 .fc-figure-art > *");
  if (!sheet || !art) return;
  const probe = document.createElement("div");
  probe.className = "fc-sheet-probe";
  probe.setAttribute("aria-hidden", "true");
  probe.style.cssText = `position:absolute;left:-20000px;top:0;width:${PRINT_WIDTH};visibility:hidden`;
  probe.append(sheet.cloneNode(true));
  root.append(probe);
  const head = probe.querySelector(".fc-frame > thead").getBoundingClientRect().height;
  const page1 = probe.querySelector(".fc-page1").getBoundingClientRect().height;
  const used = probe.querySelector(".fc-page1 .fc-figure-art").getBoundingClientRect().height;
  probe.remove();
  const room = PAGE_HEIGHT - head - (page1 - used) - 28;
  // Too little room left for a drawing anyone could read: it takes the next page at full width instead.
  art.style.maxHeight = `${room < 2.2 * 96 ? 6.6 * 96 : Math.min(7 * 96, room)}px`;
}

const cssString = (text) => `"${String(text).replace(/\\/g, "\\\\").replace(/"/g, '\\"')}"`;

/** The footer goes in the page's own bottom margin, so it sits at the foot of every page, the last too. */
function pageFooter(root) {
  const sheet = root.querySelector(".fc-sheet");
  const style = document.createElement("style");
  style.textContent = `@page fcsheet { @bottom-left { content: ${cssString(`${sheet.dataset.foot}  ·  ${sheet.dataset.stamp}`)};
    font: 7pt Inter, Arial, sans-serif; color: #333; white-space: nowrap; } }`;
  root.prepend(style);
}

/**
 * A "Print a calculation sheet" button. `getJob()` returns { inputs, result, svg } for the answer on
 * screen (the inputs that produced that result, never newer ones). The other options go to openSheet.
 */
export function sheetButton({ getJob, label = "Print a calculation sheet", ...rest }) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = "quiet";
  button.textContent = label;
  const said = document.createElement("span");
  said.className = "fc-sheet-said";
  said.setAttribute("role", "status");
  button.addEventListener("click", async () => {
    said.textContent = "";
    const job = getJob ? getJob() : {};
    if (!job || !job.result || !job.result.ok) {
      said.textContent = job && job.result && !job.result.ok
        ? " The last run was refused. Fix the inputs and run it again before printing."
        : " Run the calculator first; the sheet prints the answer on screen.";
      button.after(said);
      return;
    }
    try {
      await openSheet({ ...rest, ...job });
    } catch (error) {
      said.textContent = ` The sheet could not be made: ${error.message}`;
      button.after(said);
    }
  });
  return button;
}

// ---------- the live picture, made self-contained for the sheet ----------

// What the page's style sheet decides for a drawing; copied onto each element so the picture prints the
// same with no style sheet around it.
const PAINT = ["fill", "fill-opacity", "fill-rule", "stroke", "stroke-width", "stroke-opacity", "stroke-dasharray",
  "stroke-linecap", "stroke-linejoin", "opacity", "font-family", "font-size", "font-weight", "font-style",
  "letter-spacing", "font-variant-numeric", "paint-order", "visibility", "text-anchor", "dominant-baseline"];
const FONTS = [["Inter", "../fonts/inter-latin-wght.woff2", "100 900"],
  ["Space Grotesk", "../fonts/space-grotesk-latin-wght.woff2", "300 700"]];
let fontFaces = null;

function fontCss() {
  fontFaces ??= Promise.all(FONTS.map(async ([family, file, weight]) => {
    try {
      const blob = await (await fetch(new URL(file, import.meta.url))).blob();
      const data = await new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(reader.result);
        reader.onerror = () => reject(reader.error);
        reader.readAsDataURL(blob);
      });
      return `@font-face{font-family:"${family}";src:url(${data}) format("woff2");font-weight:${weight};font-style:normal}`;
    } catch {
      return ""; // the sheet's own fonts still apply on the page; only a copy saved elsewhere is plainer
    }
  })).then((faces) => faces.join(""));
  return fontFaces;
}

/**
 * A copy of a drawn <svg> that needs nothing from the page: each element carries its computed paint and
 * type, hidden parts are left out, its patterns get their own names, and the two fonts ride inside it.
 * Returns the SVG markup.
 */
export async function standaloneSvg(source) {
  const copy = source.cloneNode(true);
  const from = [source, ...source.querySelectorAll("*")];
  const to = [copy, ...copy.querySelectorAll("*")];
  const drop = [];
  from.forEach((node, i) => {
    const style = getComputedStyle(node);
    if (style.display === "none") { drop.push(to[i]); return; }
    to[i].setAttribute("style", PAINT.map((name) => `${name}:${style.getPropertyValue(name)}`).join(";"));
    to[i].removeAttribute("class");
  });
  drop.forEach((node) => node.remove());
  const names = new Map();
  for (const node of copy.querySelectorAll("[id]")) {
    const name = `fcsheet-${node.id}`;
    names.set(node.id, name);
    node.id = name;
  }
  const reference = /url\(\s*(["']?)[^)"']*#([^)"'\s]+)\1\s*\)/g;
  for (const node of [copy, ...copy.querySelectorAll("*")]) {
    for (const at of [...node.attributes]) {
      if (!at.value.includes("url(")) continue;
      node.setAttribute(at.name, at.value.replace(reference, (all, q, id) => (names.has(id) ? `url(#${names.get(id)})` : all)));
    }
    node.removeAttribute("aria-describedby");
  }
  const view = (copy.getAttribute("viewBox") || "").split(/\s+/).map(Number);
  copy.setAttribute("xmlns", "http://www.w3.org/2000/svg");
  copy.setAttribute("role", "img");
  if (view.length === 4) { copy.setAttribute("width", String(view[2])); copy.setAttribute("height", String(view[3])); }
  copy.style.removeProperty("width");
  const css = await fontCss();
  if (css) {
    const style = document.createElementNS("http://www.w3.org/2000/svg", "style");
    style.textContent = css;
    copy.prepend(style);
  }
  return new XMLSerializer().serializeToString(copy);
}

// ---------- on a card page: the instrument's "Print" button ----------

/**
 * Called by kit/instrument.js with its api. The sheet prints the answer on screen: its inputs, its
 * result and the picture drawn wide for that same job, so the three always agree.
 */
export function mount(api) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = "quiet tool-btn";
  button.setAttribute("aria-label", "Print calculation sheet");
  button.title = "Print calculation sheet, or save it as a PDF";
  for (const [cls, text] of [["tool-short", "Print"], ["tool-long", "Print calculation sheet"]]) {
    const span = document.createElement("span");
    span.className = cls;
    span.setAttribute("aria-hidden", "true");
    span.textContent = text;
    button.append(span);
  }
  button.addEventListener("click", async () => {
    const job = api.job();
    if (!job || !job.result || !job.result.ok) {
      api.say(job && job.result && !job.result.ok
        ? "The calculator refused this job, so there is no answer to print. Fix the inputs it names first."
        : "The sheet prints the answer on screen; it is not ready yet.");
      return;
    }
    button.disabled = true;
    let picture = null;
    try {
      picture = await api.picture();
      const svg = picture ? await standaloneSvg(picture.svg) : "";
      const inputs = picture ? picture.inputs : job.inputs;
      let link = "", qr = "";
      try {
        link = jobUrl(api.tool, inputs, api.example, { bundle: api.bundle, base: linkBase() });
        qr = qrSvg(link, { label: "QR code of the job link" });
      } catch {
        // A job the link cannot carry, or one too long for a code: the sheet says to keep the inputs.
      }
      await openSheet({ card: api.card, tool: api.tool, example: api.example, bundle: api.bundle,
        alternatives: api.alternatives, question: api.question, link, qr, base: linkBase(),
        inputs, result: picture ? picture.result : job.result, svg, scale: picture ? picture.scale : "",
        answer: picture ? picture.answer : null });
      api.say("");
    } catch (error) {
      api.say(`The sheet could not be made: ${error.message}`);
    } finally {
      if (picture) picture.done();
      button.disabled = false;
    }
  });
  api.toolbar.append(button);
}
