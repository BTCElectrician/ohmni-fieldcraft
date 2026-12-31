// Mounts a card's live picture: the question, the drawing, the knobs, the big answer and the sweep strip,
// kept in step with the full form below it. Pixels and words only: every number comes from the inputs or
// from the calculator's own result.
//
// Extension points, for kit/share.js, kit/sheet.js, kit/offline.js and anything later:
//   api.toolbar          an element beside the big answer (in the bar on a card with no scene); append
//                        44 px buttons. api.say(text | node) writes under it; api.notice(text) above it all.
//   api.apply(inputs)    put a whole set of inputs in the form (from a link), redraw, and resolve with the result.
//   api.inputs(), api.result(), api.on("frame", fn)   read the current job.
//   api.job()            { inputs, result } of the answer on screen: the picture and the answer match it.
//   api.picture()        a wide drawing of that job, off screen, for the printed sheet (or null).
//   api.touch()          the person has put their own job in (the walk-through does this), as a knob would say.
//   api.example, api.bundle, api.kind, api.alternatives, api.question, api.linked, api.ready, api.touched()
// The api is on window.Spellbook.instrument and comes with the document event "spellbook:instrument".
// An extension module listed in the page's import map (./kit/offline.js, ./kit/share.js, ./kit/sheet.js)
// is loaded after mounting and its mount(api) is called. A person changing the job (a knob, the strip,
// a box in the form, reset) fires the document event "spellbook:touched" once.

import { connect, bands } from "./live.js";
import { svg, attr, clear, label, defs, refit, num, worst, stateShape, overlaps, smallText, textFloorFor, PHONE_PICTURE, STATE_WORDS, headlineState, setInput, optionOf, sameValue } from "./stage.js";

const EXTENSIONS = ["offline", "share", "sheet"];
const TALL_BELOW = 600;      // picture width in CSS pixels under which a scene draws its tall layout
const TABLET_BELOW = 900;    // window width under which the scene draws tall, so its notes keep a readable size
const WIDE_FROM = 1180;      // window width from which the card is two columns (matches site.css). Narrower, the wide
                             // drawing in a column of its own would set its notes too small to read
const TABLET = "(min-width: 700px) and (max-width: 899px) and (min-height: 600px)";   // two columns with the tall drawing (site.css)
const MANY_KNOBS = 5;        // knobs the wide rail holds; the rest go under the strip
const STRIP_GROW = 200;      // most extra height the strip takes when the rail is taller than picture and strip
const PENDING_AFTER = 160;   // ms before a slow answer shows as working

// A figure and its unit: "40%" and "90°C" close up, everything else spaced ("208 A").
function withUnit(text, unit) {
  if (!unit) return String(text);
  return /^(%|°)/.test(unit) ? `${text}${unit}` : `${text} ${unit}`;
}

// An option knob's tick row shows every label when they all fit; else both ends, the one in force and any
// others that clear what is shown. Hidden labels keep their place (visibility), so the ends stay anchored. Does nothing while the row has no width (a hidden pane or the dock).
function fitTicks(row, now) {
  const spans = [...row.children];
  if (!row.offsetWidth || spans.length < 2) return;
  const GAP = 6;
  spans.forEach((sp) => { sp.style.visibility = ""; });
  const box = (sp) => sp.getBoundingClientRect();
  const clash = (a, b) => a.right + GAP > b.left && b.right + GAP > a.left;
  const all = spans.map(box);
  if (all.every((b, i) => i === 0 || !clash(all[i - 1], b))) return;
  // The first and the last always; then the current one, then those in between, each only where it touches
  // none already shown. Should the two ends meet, the last gives way to the first.
  const last = spans.length - 1;
  const shown = [0];
  const fits = (i) => shown.every((j) => !clash(all[i], all[j]));
  if (fits(last)) shown.push(last);
  const order = [now, ...spans.map((_, i) => i)].filter((i, k, a) => i > 0 && i < last && a.indexOf(i) === k);
  for (const i of order) if (fits(i)) shown.push(i);
  spans.forEach((sp, i) => { if (!shown.includes(i)) sp.style.visibility = "hidden"; });
}

// Shown tick and end labels under the knobs that print over each other or run outside their knob.
export function knobLabelClashes(root) {
  const found = [];
  const seen = (sp) => sp.offsetWidth > 0 && getComputedStyle(sp).visibility !== "hidden";
  for (const row of root.querySelectorAll(".knob-ticks, .knob-ends")) {
    const knob = row.closest(".knob");
    const name = knob ? (knob.querySelector("label, .knob-name") || {}).textContent || "" : "";
    const edge = (knob || row).getBoundingClientRect();
    const spans = [...row.children].filter(seen);
    const boxes = spans.map((sp) => sp.getBoundingClientRect());
    boxes.forEach((b, i) => {
      if (b.left < edge.left - 1 || b.right > edge.right + 1) found.push({ kind: "leaves", a: spans[i].textContent, b: name });
      for (let j = i + 1; j < boxes.length; j++) {
        const c = boxes[j];
        if (b.right > c.left + 0.5 && c.right > b.left + 0.5) found.push({ kind: "covers", a: spans[i].textContent, b: `${spans[j].textContent} (${name})` });
      }
    });
  }
  return found;
}

// ---------- the import map says which modules this deploy has ----------

function mapped() {
  const node = document.querySelector('script[type="importmap"]');
  try {
    return new Set(Object.keys(JSON.parse(node.textContent).imports || {}).map((k) => new URL(k, document.baseURI).href));
  } catch {
    return new Set();
  }
}

const listed = (relative) => mapped().has(new URL(relative, document.baseURI).href);

// ---------- small helpers ----------

function el(tag, attrs, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs || {})) {
    if (value === undefined || value === null || value === false) continue;
    if (key === "class") node.className = value;
    else if (key === "text") node.textContent = value;
    else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else node.setAttribute(key, value === true ? "" : value);
  }
  for (const child of children.flat()) {
    if (child === null || child === undefined || child === false) continue;
    node.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }
  return node;
}

const chip = (state) => el("i", { class: `st-chip st-${state || "none"}`, "aria-hidden": "true" });
const clone = (v) => JSON.parse(JSON.stringify(v));

function getPath(source, path) {
  return String(path).split(".").reduce((v, k) => (v === null || v === undefined ? undefined : v[k]), source);
}

// A knob reads and writes either one input path or, for one real change that touches two fields, a get/set pair.
const knobGet = (knob, inputs) => (typeof knob.path === "object" ? knob.path.get(inputs) : getPath(inputs, knob.path));
// A knob writes a value the way its field already holds it (text stays text), so a tool that takes numbers
// written as text is never sent a raw number. A get/set pair is the scene's own and gets the value as is.
const knobSet = (knob, inputs, value) => (typeof knob.path === "object" ? knob.path.set(inputs, value) : setInput(inputs, knob.path, value)) || inputs;
// What checkLabels and the tests try for a knob: both ends, or the first and last option.
const knobEnds = (knob) => (knob.options ? [knob.options[0], knob.options[knob.options.length - 1]].map((o) => optionOf(o).value) : [knob.min, knob.max]);
const knobKey = (knob) => (typeof knob.path === "object" ? knob.label : knob.path);

// The leaves that differ between two input objects, as [path, value], so a knob changes only its own boxes.
function changed(before, after, prefix = "", out = []) {
  if (after && typeof after === "object" && !Array.isArray(after)) {
    for (const key of Object.keys(after)) changed(before ? before[key] : undefined, after[key], prefix ? `${prefix}.${key}` : key, out);
  } else if (Array.isArray(after) && after.some((v) => v && typeof v === "object")) {
    after.forEach((v, i) => changed(before ? before[i] : undefined, v, `${prefix}.${i}`, out));
  } else if (JSON.stringify(before) !== JSON.stringify(after)) out.push([prefix, after]);
  return out;
}

const decimals = (step) => {
  const s = String(step);
  return s.includes(".") ? s.split(".")[1].length : 0;
};

// A knob's box made as wide as the widest thing it will show, measured in its own font (the character
// count in --chars is only the first guess). Measured again once the fonts load.
let measurer = null;
function sizeBox(box, texts) {
  const run = () => {
    if (!box.isConnected) return;
    const cs = getComputedStyle(box);
    if (!cs.fontSize) return;
    measurer = measurer || document.createElement("canvas").getContext("2d");
    if (!measurer) return;
    measurer.font = `${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;
    const widest = Math.max(0, ...texts.map((t) => measurer.measureText(String(t)).width));
    const sides = ["paddingLeft", "paddingRight", "borderLeftWidth", "borderRightWidth"].reduce((sum, k) => sum + (parseFloat(cs[k]) || 0), 0);
    box.style.width = `${Math.ceil(widest + sides + 4)}px`;
  };
  // Now if it is on the page, else as soon as it is; again once the fonts are in.
  setTimeout(run, 0);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(run);
}

function niceTicks(lo, hi, count = 4) {
  const span = hi - lo;
  if (!(span > 0)) return [lo];
  const raw = span / count;
  const mag = 10 ** Math.floor(Math.log10(raw));
  const unit = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((m) => span / m <= count + 0.5) || mag * 10;
  const out = [];
  for (let v = Math.ceil(lo / unit) * unit; v <= hi + 1e-9; v += unit) out.push(Number(v.toFixed(10)));
  return out;
}

// ---------- boot ----------

export async function boot(page) {
  const ctx = await window.Spellbook.card(page, { connect });
  if (!ctx) return null;
  // A card with a walk-through opens on it. The class goes on before anything is drawn, so the full card
  // never flashes first; it comes off again if the walk-through cannot load.
  const guided = listed(`./guides/${ctx.card.tool}.js`) && listed("./kit/guide.js");
  const walking = guided && opensOnWalk();
  document.body.classList.toggle("in-walk", walking);
  let scene = null;
  if (listed(`./scenes/${ctx.card.tool}.js`)) {
    try {
      scene = (await import(`../scenes/${ctx.card.tool}.js`)).default;
    } catch (error) {
      console.error(`The live picture for ${ctx.card.tool} did not load; the card's own drawing stands in.`, error);
    }
  }
  // A job link is read before anything draws, so the first picture is the linked job, never the example.
  let linked = null;
  if (listed("./kit/share.js")) {
    try {
      linked = (await import("./share.js")).decodeJob(location.hash, ctx.card.tool, ctx.start);
    } catch (error) {
      console.error("kit/share.js did not load; a job link cannot be opened.", error);
    }
  }
  let walk = null;
  if (guided && scene) {
    try {
      const [kit, steps] = await Promise.all([import("./guide.js"), import(`../guides/${ctx.card.tool}.js`)]);
      walk = (api) => kit.mount(ctx, api, scene, steps.default, { open: walking });
    } catch (error) {
      console.error(`The walk-through for ${ctx.card.tool} did not load; the full card stands in.`, error);
    }
  }
  if (!walk) document.body.classList.remove("in-walk");
  if (linked && linked.ok) ctx.form.load(linked.inputs);
  const api = mount(ctx, scene, { linked });
  if (walk) {
    try { walk(api); } catch (error) { console.error(error); document.body.classList.remove("in-walk"); }
  }
  window.Spellbook.instrument = api;
  document.dispatchEvent(new CustomEvent("spellbook:instrument", { detail: api }));
  // Loaded together, mounted in a fixed order so the buttons always read Send, Print, Offline.
  const loads = EXTENSIONS.filter((name) => listed(`./kit/${name}.js`)).map((name) =>
    import(`./${name}.js`).then((m) => [name, m]).catch((error) => { console.error(`kit/${name}.js did not load.`, error); return [name, null]; }));
  Promise.all(loads).then((mods) => {
    for (const name of ["share", "sheet", "offline"]) {
      const found = mods.find(([n]) => n === name);
      try { if (found && found[1] && found[1].mount) found[1].mount(api); } catch (error) { console.error(`kit/${name}.js did not mount.`, error); }
    }
  });
  return api;
}

// Which way a card with a walk-through opens. A job link opens the full card on that job, and answers in the
// address (questions.js fromLink) open the walk-through; else ?walk=1 or
// ?walk=0 says so outright; a page reloaded, or come back to, opens as it was (history.state); after that, whichever way this browser was last left (kept on this device only).
export const WALK_KEY = "fieldcraft-walk";
function opensOnWalk() {
  if (/[#&]job=/.test(location.hash)) return false;
  if (/^#[a-z.]+=/i.test(location.hash)) return true;
  const asked = new URLSearchParams(location.search).get("walk");
  if (asked !== null) return asked !== "0";
  if (history.state && "walk" in history.state) return Boolean(history.state.walk);
  try { return localStorage.getItem(WALK_KEY) !== "off"; } catch { return true; }
}

async function firstResult(ctx) {
  const stamp = ctx.manifest.first && ctx.manifest.first[ctx.card.tool];
  if (!stamp) return null;
  try {
    const response = await fetch(`py/first/${ctx.card.tool}.json?v=${stamp}`);
    // The file holds { inputs, result }: the card's starting job and the calculator's own answer to it.
    return response.ok ? (await response.json()).result : null;
  } catch {
    return null;
  }
}

// ---------- the instrument ----------

export function mount(ctx, scene, { linked = null } = {}) {
  const listeners = { frame: [] };
  const toolbar = el("div", { class: "inst-toolbar", "data-slot": "toolbar", role: "group", "aria-label": "This job" });
  const said = el("div", { class: "inst-said", role: "status", "aria-live": "polite", hidden: true });
  const notice = el("p", { class: "inst-notice", role: "status", hidden: true });
  const begin = linked && linked.ok ? clone(linked.inputs) : clone(ctx.start);
  const warm = el("p", { class: "inst-warm", role: "status" },
    el("span", { class: "dot", "aria-hidden": "true" }), el("span", { class: "msg", text: "Warming up the calculator." }));
  const bar = el("div", { class: "inst-bar" }, warm, toolbar);
  const root = el("section", { class: `inst ${scene ? "has-scene" : "no-scene"}`, "aria-label": `${ctx.card.title}, live` }, notice, bar);
  let state = { inputs: clone(begin), result: null, first: null };
  // The job on screen: what the answer and the picture show, or the refusal the calculator gave.
  let onScreen = null;
  let touchedYet = false;
  const touch = () => {
    if (touchedYet) return;
    touchedYet = true;
    document.dispatchEvent(new CustomEvent("spellbook:touched"));
  };
  const ready = new Promise((resolve) => ctx.live.on("ready", () => resolve(true)));
  ctx.live.on("failed", () => {});

  const api = {
    card: ctx.card, tool: ctx.card.tool, toolbar, node: root,
    example: clone(ctx.start), bundle: ctx.manifest.bundle, kind: ctx.tool.kind, alternatives: ctx.tool.alternatives,
    question: (scene && scene.question) || ctx.card.question || "", linked, ready,
    inputs: () => ctx.form.get(),
    result: () => state.result,
    job: () => (onScreen ? clone(onScreen) : null),
    picture: async () => null,
    touched: () => touchedYet, touch,
    on: (type, fn) => listeners[type].push(fn),
    apply: async (inputs) => { ctx.form.load(inputs); return api.refresh(); },
    refresh: async () => null,
    say(what) {
      said.replaceChildren(...(what === null || what === undefined || what === "" ? [] : [typeof what === "string" ? el("p", { text: what }) : what]));
      said.hidden = !said.childNodes.length;
    },
    notice(text, kind = "info") {
      notice.textContent = text || "";
      notice.className = `inst-notice is-${kind}`;
      notice.hidden = !text;
    },
  };

  if (!scene) {
    // No live picture yet: the card's own drawing stays, and the first result fills the answer at once.
    ctx.slot.prepend(root);
    bar.after(said);
    warm.hidden = true;
    const linkedJob = linked && linked.ok;
    firstResult(ctx).then((first) => {
      if (first && first.ok && !state.result && !linkedJob) {
        state.result = first;
        onScreen = { inputs: clone(ctx.start), result: first };
        ctx.show(first);
      }
    });
    ctx.on("run", ({ inputs, result }) => { state.result = result; onScreen = { inputs: clone(inputs), result }; });
    ctx.form.node.addEventListener("click", (event) => { if (event.target.closest("button")) touch(); });
    ctx.form.node.addEventListener("input", touch);
    ctx.form.node.addEventListener("change", touch);
    api.refresh = async () => {
      const inputs = ctx.form.get();
      const out = await ctx.live.call(inputs);
      const result = out.error ? { ok: false, needs: [out.error] } : out.result;
      if (result) {
        state.result = result;
        onScreen = { inputs: clone(inputs), result };
        ctx.show(result);
      }
      return result || null;
    };
    if (linkedJob) api.refresh();
    return api;
  }

  if (scene.question) { ctx.question.textContent = scene.question; ctx.question.hidden = false; }

  // ----- the parts -----
  const answer = el("div", { class: "inst-answer", "aria-live": "off" });
  const ansState = el("div", { class: "ans-state" });
  const ansValue = el("div", { class: "ans-value" });
  const ansSays = el("p", { class: "ans-says" });
  // On a phone the checks and the work are many screens down: a tap goes there. Shown by site.css, and only for what is there.
  const goTo = (id) => {
    const there = document.getElementById(id);
    if (!there) return;
    there.setAttribute("tabindex", "-1");
    there.scrollIntoView({ block: "start" });
    there.focus({ preventScroll: true });
  };
  const jump = el("nav", { class: "ans-jump", "aria-label": "Further down this card" }, el("span", { text: "Go to" }),
    [["Inputs", "calc-title"], ["Checks", "at-checks"], ["The work", "at-work"]].map(([text, id]) =>
      el("button", { type: "button", class: `to-${id}`, text, onclick: () => goTo(id) })));
  answer.append(el("div", { class: "ans-top" }, el("p", { class: "ans-kicker", text: "The answer" }), toolbar), said,
    ansValue, ansState, ansSays, jump);

  const picture = el("figure", { class: "inst-picture" });
  const drawing = svg("svg", { class: "stage", role: "img", "aria-label": `Live drawing for ${ctx.card.title}. The words below say what it shows.` });
  const refusal = el("div", { class: "inst-refusal", role: "alert", hidden: true });
  const sceneNote = el("p", { class: "inst-scene-note", hidden: true });
  const caption = el("figcaption", { class: "inst-caption", hidden: true });
  const desc = el("p", { class: "sr-only", "aria-live": "polite" });
  drawing.setAttribute("aria-describedby", "inst-desc");
  desc.id = "inst-desc";
  picture.append(drawing, refusal, sceneNote, caption, desc);

  const knobBox = el("div", { class: "inst-knobs" });
  const knobNote = el("p", { class: "knob-note", hidden: true, text: "The grey controls are for a row that was taken out of the form. Use the boxes under All the inputs, or reset." });
  const resetButton = el("button", { type: "button", class: "quiet inst-reset", text: "Reset to the card's job" });
  const controls = el("div", { class: "inst-controls" }, el("h2", { class: "inst-h", text: "Turn it" }), knobBox, knobNote, resetButton);

  const sweepBox = scene.sweep ? el("div", { class: "inst-sweep" }) : null;
  // Wide (WIDE_FROM px and up): two columns that stack on their own, the picture with the strip straight
  // under it and the answer with the knobs beside them. Past MANY_KNOBS knobs, the rest go under the strip in
  // two columns rather than making the rail longer than the picture. Narrower, both columns dissolve into
  // the one-column order: answer, picture, knobs, strip. A tablet held upright (TABLET) has the two columns with
  // the tall drawing, which is as long as every knob in the rail.
  const more = el("div", { class: "inst-more", hidden: true }, el("h2", { class: "inst-h", text: "More to turn" }));
  const moreBox = el("div", { class: "inst-knobs" });
  more.append(moreBox);
  const mainCol = el("div", { class: "inst-main" }, picture, sweepBox, more);
  const sideCol = el("div", { class: "inst-side" }, answer, controls);
  root.append(el("div", { class: "inst-body" }, mainCol, sideCol));
  ctx.slot.replaceChildren(root);

  // ---------- the sweep strip ----------
  const sweep = scene.sweep || null;
  const strip = sweep ? {
    title: el("h3", { class: "sweep-h" }),
    chart: svg("svg", { class: "strip", role: "img" }),
    say: el("p", { class: "sweep-say", "aria-live": "polite" }),
    how: el("p", { class: "sweep-how" }),
  } : null;
  let run = { key: null, handle: null, points: [], done: false, stale: false };
  let sweepTimer = 0;
  let stripExtra = 0;  // px added to the strip's height to take the rail's spare height (fitSpare)
  const sweepStep = sweep ? (sweep.step || ((scene.knobs || []).find((k) => k.path === sweep.path) || {}).step || (sweep.max - sweep.min) / 400) : 1;
  // The swept value's noun: the sweep's `unit`, else the unit of the knob that moves the same input.
  const sweepUnit = sweep ? sweep.unit || ((scene.knobs || []).find((k) => typeof k.path === "string" && k.path === sweep.path) || {}).unit || "" : "";
  // `unitOne` is the unit for exactly 1 ("1 wire"); a sweep may also give its own `title`.
  const fmtX = (x) => {
    const unit = sweep && sweep.unitOne && Number(x) === 1 ? sweep.unitOne : sweepUnit;
    return withUnit(num(x, { digits: decimals(sweepStep) }), unit);
  };
  const limitUnit = sweep ? sweep.limitUnit ?? sweep.yUnit ?? "" : "";

  // ----- drawing: build once per layout -----
  // A tall sheet carries the least size its words may take (see textFloorFor in stage.js); a wide one none.
  function floorText(sheet, lay, w) {
    if (lay === "tall") sheet.dataset.minText = String(textFloorFor(w));
    else delete sheet.dataset.minText;
    if (lay === "tall" && scene.textFloor) sheet.dataset.floorAll = "1";
    else delete sheet.dataset.floorAll;
  }
  let layout = null;
  let update = null;
  let last = null;      // the last frame drawn
  const tabletDown = globalThis.matchMedia ? globalThis.matchMedia(`(max-width: ${TABLET_BELOW - 1}px)`) : null;
  function build(width) {
    const tall = Boolean(scene.tall) && (width < TALL_BELOW || Boolean(tabletDown && tabletDown.matches));
    const next = tall ? "tall" : "wide";
    if (next === layout && update) return;
    layout = next;
    const [w, h] = tall ? scene.tall : scene.size;
    clear(drawing);
    drawing.setAttribute("viewBox", `0 0 ${w} ${h}`);
    drawing.setAttribute("class", `stage stage-${layout}`);
    floorText(drawing, layout, w);
    defs(drawing);
    const stageRoot = svg("g", { class: "stage-root" });
    drawing.append(stageRoot);
    try {
      update = scene.build({ svg: drawing, root: stageRoot, layout, w, h, thumb: false });
    } catch (error) {
      update = null;
      sceneFailed(error);
    }
    if (last) draw(last.inputs, last.result, { moving: false, fresh: true });
  }

  // A scene that throws leaves no earlier job's drawing or answer beside this job's state: the picture dims
  // under a note, and a headline that could not be read shows no figure or sentence, only the tool's state.
  function sceneFailed(error) {
    if (error) console.error(error);
    sceneNote.hidden = false;
    sceneNote.textContent = "The picture cannot show this job. The answer, checks and work below are still the calculator's own.";
    drawing.classList.add("stage-failed");
  }

  // ----- one frame -----
  function frameFor(inputs, result, moving, previous) {
    return { inputs, result, previous, thumb: false, moving, layout, sweep: sweepFor(inputs) };
  }

  function draw(inputs, result, { moving = false, fresh = false } = {}) {
    // The frame before this one, without its own past: a long drag must not keep every frame ever drawn.
    const frame = frameFor(inputs, result, moving, fresh || !last ? null : { ...last, previous: null });
    last = frame;
    state.result = result;
    state.inputs = inputs;
    sceneNote.hidden = true;
    drawing.classList.remove("stage-failed");
    if (update) {
      try { update(frame); } catch (error) { sceneFailed(error); }
    } else sceneFailed(null);  // the scene could not even be built for this layout
    showHeadline(frame);
    let words = "";
    try { words = scene.caption ? scene.caption(frame) : ""; } catch (error) { console.error(error); }
    caption.hidden = !words;
    if (caption.textContent !== words) caption.textContent = words;
    if (!moving) desc.textContent = describe(frame);
    listeners.frame.forEach((fn) => fn(frame));
  }

  function showHeadline(frame) {
    let head = null;
    try { head = scene.headline ? scene.headline(frame) : null; } catch (error) { sceneFailed(error); }
    const { state: st, word } = headlineState(head, frame.result, scene);
    answer.className = `inst-answer st-${st}`;
    ansState.replaceChildren(chip(st), el("span", { text: word }));
    if (dock) dock.update(head, st, word);
    if (head) {
      const value = el("span", { class: "v", text: head.value });
      if (!frame.moving && last && last.previous && ansValue.textContent !== `${head.value}${head.unit || ""}`) value.classList.add("changed");
      ansValue.replaceChildren(...[value, head.unit ? el("span", { class: "u", text: head.unit }) : null].filter(Boolean));
      ansSays.textContent = head.says || "";
    } else {
      ansValue.replaceChildren();
      ansSays.textContent = "";
    }
  }

  function describe(frame) {
    try { if (scene.describe) return scene.describe(frame); } catch (error) { console.error(error); }
    const checks = (frame.result.checks || []).map((c) => `${c.state.toUpperCase()}: ${c.name}.`).join(" ");
    return `${ansValue.textContent} ${ansSays.textContent}. ${checks}`;
  }

  // ----- knobs -----
  let dragging = false;
  let dock = null;
  const tickFitters = [];  // each option knob's fitTicks, run again when the width or the fonts change
  const knobs = (scene.knobs || []).map((knob, i) => makeKnob(knob, i));
  // Knobs past MANY_KNOBS move under the strip while the card is two columns, and back into the rail when not.
  const wideCard = globalThis.matchMedia ? globalThis.matchMedia(`(min-width: ${WIDE_FROM}px)`) : null;
  function placeKnobs() {
    const many = Boolean(wideCard && wideCard.matches) && knobs.length > MANY_KNOBS;
    knobs.forEach((k, i) => (many && i >= MANY_KNOBS ? moreBox : knobBox).append(k.node));
    more.hidden = !many;
  }
  placeKnobs();
  if (wideCard) wideCard.addEventListener("change", () => { placeKnobs(); fitSpare(); });
  function makeKnob(knob, i) {
    // Options show their own labels and send their own values: { value: "0.25", label: "25%" }; true and
    // false read yes and no. Two options are a two-button switch. A slider may name stops to jump to.
    const options = knob.options ? knob.options.map(optionOf) : null;
    const two = Boolean(options && options.length === 2);
    const stops = !options && Array.isArray(knob.stops) ? knob.stops.map(optionOf) : [];
    const unitText = knob.unit ? ` ${knob.unit}` : "";
    const at = (value) => (options ? options.findIndex((o) => sameValue(o.value, value)) : -1);
    const labelFor = (value) => {
      const n = at(value);
      if (n >= 0) return options[n].label;
      return value === true ? "yes" : value === false ? "no" : value === undefined || value === null ? "" : String(value);
    };
    // The box is as wide as the longest thing it shows: a menu's longest label, or the knob's widest value.
    const digits = (v) => String(Math.trunc(Math.abs(Number(v)) || 0)).length + (Number(v) < 0 ? 1 : 0);
    const places = decimals(knob.step || 1);
    const chars = options ? Math.max(...options.map((o) => o.label.length))
      : Math.max(digits(knob.min), digits(knob.max), ...stops.map((st) => digits(st.value))) + (places ? places + 1 : 0);
    const views = [];
    let current;

    function view(id, { compact = false } = {}) {
      if (two) {
        // A two-way choice: two buttons, the one in force pressed.
        const name = el("span", { class: "knob-name", id: `${id}-name`, text: knob.label });
        const sides = options.map((o) => el("button", { type: "button", class: "knob-side", "aria-pressed": "false", text: o.label }));
        sides.forEach((b, n) => b.addEventListener("click", () => push(options[n].value, false)));
        const node = el("div", { class: `knob knob-two ${compact ? "knob-compact" : ""}`.trim() },
          el("div", { class: "knob-top" }, name, el("div", { class: "knob-switch", role: "group", id, "aria-labelledby": `${id}-name` }, sides)));
        const v = { node, paint: (value) => sides.forEach((b, n) => b.setAttribute("aria-pressed", String(n === at(value)))),
          able: (on) => sides.forEach((b) => { b.disabled = !on; }) };
        views.push(v);
        if (current !== undefined) v.paint(current);
        return v;
      }
      const range = el("input", { type: "range", id, class: "knob-range",
        min: options ? 0 : knob.min, max: options ? options.length - 1 : knob.max, step: options ? 1 : knob.step || "any" });
      let box;
      if (options) {
        box = el("select", { class: "knob-box", style: `--chars:${chars}`, "aria-label": `${knob.label}, pick` });
        options.forEach((o, n) => box.append(el("option", { value: String(n), text: o.label })));
      } else {
        box = el("input", { type: "text", class: "knob-box", style: `--chars:${chars}`, inputmode: knob.min < 0 ? "text" : "decimal", autocomplete: "off",
          "aria-label": `${knob.label}, typed${knob.unit ? `, in ${knob.unit}` : ""}` });
      }
      const ends = compact ? null : options && options.length <= 9
        ? el("div", { class: "knob-ticks", "aria-hidden": "true" }, options.map((o, n) =>
          el("span", { text: o.label, style: `--at:${n / Math.max(1, options.length - 1)}` })))
        : el("div", { class: "knob-ends", "aria-hidden": "true" },
          el("span", { text: options ? options[0].label : `${num(knob.min, { digits: 3 })}` }),
          el("span", { text: options ? options[options.length - 1].label : `${num(knob.max, { digits: 3 })}${unitText}` }));
      if (ends && ends.classList.contains("knob-ticks")) {
        const fit = () => fitTicks(ends, at(current));
        tickFitters.push(fit);
        ends.fit = fit;
      }
      // The widest it shows: every label, or the ends and stops written with the step's decimals.
      const wide = (v) => (places ? Number(v).toFixed(places) : String(v));
      sizeBox(box, options ? options.map((o) => o.label) : [knob.min, knob.max, ...stops.map((st) => st.value)].map(wide));
      const stopButtons = stops.map((st) => {
        const b = el("button", { type: "button", class: "knob-stop", "aria-pressed": "false",
          "aria-label": `${knob.label}: ${st.label}, ${num(st.value, { digits: 3 })}${unitText}` },
        el("span", { class: "knob-stop-k", text: st.label }), el("span", { class: "knob-stop-v", text: `${num(st.value, { digits: 3 })}${unitText}` }));
        b.addEventListener("click", () => push(st.value, false));
        return b;
      });
      const stopRow = stopButtons.length ? el("div", { class: "knob-stops", role: "group", "aria-label": `${knob.label}, jump to` }, stopButtons) : null;
      const node = el("div", { class: `knob ${compact ? "knob-compact" : ""}`.trim() },
        el("div", { class: "knob-top" }, el("label", { for: id, text: knob.label }),
          el("span", { class: "knob-read" }, box, knob.unit ? el("span", { class: "knob-unit", text: knob.unit }) : null)),
        range, ends, stopRow);
      const valueOf = () => (options ? options[Number(range.value)].value : Number(range.value));
      range.addEventListener("pointerdown", () => { dragging = true; ctx.live.hold(true); });
      range.addEventListener("input", () => push(valueOf(), dragging));
      const release = () => {
        if (!dragging) return;
        dragging = false;
        ctx.live.hold(false);
        request(false);
      };
      range.addEventListener("change", () => { if (dragging) release(); else push(valueOf(), false); });
      range.addEventListener("pointerup", release);
      range.addEventListener("pointercancel", release);
      range.addEventListener("blur", release);
      // Page Up and Page Down jump to the next named stop, one key press each.
      if (stops.length) {
        range.addEventListener("keydown", (event) => {
          if (event.key !== "PageUp" && event.key !== "PageDown") return;
          const now = Number(current);
          const sorted = [...stops].sort((p, q) => Number(p.value) - Number(q.value));
          const next = event.key === "PageUp" ? sorted.find((st) => Number(st.value) > now + 1e-9)
            : [...sorted].reverse().find((st) => Number(st.value) < now - 1e-9);
          if (!next) return;
          event.preventDefault();
          push(next.value, false);
        });
      }
      box.addEventListener("change", () => {
        if (options) {
          const n = Number(box.value);
          if (Number.isInteger(n) && options[n]) push(options[n].value, false);
          return;
        }
        const text = box.value.trim();
        if (!/^-?(\d+\.?\d*|\.\d+)$/.test(text)) { show(knobGet(knob, ctx.form.get())); return; }
        push(Number(text), false);
      });
      box.addEventListener("keydown", (event) => { if (event.key === "Enter") { event.preventDefault(); box.blur(); } });
      const paint = (value) => {
        if (options) {
          const n = at(value);
          if (n < 0) {
            let extra = box.querySelector("option[data-extra]");
            if (!extra) { extra = el("option", { value: "extra", "data-extra": "" }); box.append(extra); }
            extra.textContent = labelFor(value);
            box.value = "extra";
          } else box.value = String(n);
          range.value = String(Math.max(0, n));
          range.classList.toggle("off-scale", n < 0);
          if (ends && ends.fit) fitTicks(ends, n);
        } else {
          if (document.activeElement !== box) box.value = value === undefined || value === null ? "" : String(value);
          range.value = String(value);
          range.classList.toggle("off-scale", Number(value) < knob.min || Number(value) > knob.max);
          stopButtons.forEach((b, n) => b.setAttribute("aria-pressed", String(sameValue(stops[n].value, value))));
        }
        range.setAttribute("aria-valuetext", `${labelFor(value)}${unitText}`);
      };
      const v = { node, range, box, paint, able: (on) => { range.disabled = !on; box.disabled = !on; stopButtons.forEach((b) => { b.disabled = !on; }); } };
      views.push(v);
      if (current !== undefined) paint(current);
      return v;
    }

    function show(value) { current = value; views.forEach((v) => v.paint(value)); }
    const push = (value, moving) => {
      touch();
      const before = ctx.form.get();
      const after = knobSet(knob, clone(before), value);
      for (const [path, v] of changed(before, after)) {
        try { ctx.form.set(path, v); } catch (error) { console.error(error); }
      }
      show(typeof knob.path === "object" ? value : knobGet(knob, after));
      request(moving);
    };
    const main = view(`knob-${i}`);
    knobBox.append(main.node);
    return { knob, node: main.node, show, view, views, set: (v) => push(v, false) };
  }

  // ----- the phone dock: the knobs at the thumb while the picture is on screen -----
  // While the card is one column, and at least a fifth of the picture shows and the full form has not been
  // reached, a bar fixed to the bottom carries the big answer, one knob at a time and chips to switch knob.
  // It steps aside for a focused box outside it, rides above the on-screen keyboard and keeps the safe area.
  function makeDock() {
    if (!knobs.length || !globalThis.IntersectionObserver || !globalThis.matchMedia) return null;
    const value = el("span", { class: "dock-v" });
    const unit = el("span", { class: "dock-u" });
    const stateBox = el("span", { class: "dock-state" });
    const answerBox = el("div", { class: "dock-answer", "aria-hidden": "true" }, el("span", { class: "dock-num" }, value, unit), stateBox);
    const chips = el("div", { class: "dock-chips", role: "group", "aria-label": "Which knob" });
    const slot = el("div", { class: "dock-knob" });
    const node = el("div", { class: "inst-dock", role: "region", "aria-label": `${ctx.card.title}: knobs at hand`, hidden: true },
      answerBox, slot, chips);
    document.body.append(node);
    let active = 0;
    const views = knobs.map((k, i) => {
      const v = k.view(`dock-knob-${i}`, { compact: true });
      v.node.hidden = i !== active;
      slot.append(v.node);
      return v;
    });
    const buttons = knobs.map((k, i) => {
      const b = el("button", { type: "button", class: "dock-chip", "aria-pressed": String(i === active), text: k.knob.short || k.knob.label });
      b.addEventListener("click", () => pick(i));
      chips.append(b);
      return b;
    });
    function pick(i) {
      active = i;
      views.forEach((v, n) => { v.node.hidden = n !== i; });
      buttons.forEach((b, n) => b.setAttribute("aria-pressed", String(n === i)));
    }
    // A big phone held sideways is as wide as a tablet and far too short for the bar.
    const narrow = matchMedia(`(max-width: ${TABLET_BELOW - 1}px), (max-width: ${WIDE_FROM - 1}px) and (min-height: 500px)`), upright = matchMedia(TABLET);
    let pictureOn = false, formOn = false, away = false;
    const vv = globalThis.visualViewport;
    function placeDock() {
      // Sit on the on-screen keyboard: the visual viewport is shorter than the window while it is up.
      const lift = vv ? Math.max(0, window.innerHeight - vv.height - vv.offsetTop) : 0;
      node.style.bottom = `${Math.round(lift)}px`;
      document.documentElement.style.setProperty("--dock-h", node.hidden ? "0px" : `${node.offsetHeight}px`);
    }
    function decide() {
      const on = narrow.matches && !upright.matches && pictureOn && !formOn && !away && ctx.live.state !== "failed";
      if (on === !node.hidden) return;
      if (!on && dragging) return;     // never pull it from under a finger
      node.hidden = !on;
      document.documentElement.classList.toggle("has-dock", on);
      placeDock();
    }
    new IntersectionObserver((e) => { pictureOn = e[e.length - 1].isIntersecting; decide(); }, { threshold: 0.2 }).observe(picture);
    new IntersectionObserver((e) => { formOn = e[e.length - 1].isIntersecting; decide(); }, { rootMargin: "0px 0px -30% 0px" }).observe(ctx.form.node);
    for (const m of [narrow, upright]) m.addEventListener("change", decide);
    const typing = (t) => t && t.matches && t.matches("input:not([type=range]), select, textarea, [contenteditable]");
    document.addEventListener("focusin", (e) => { away = !node.contains(e.target) && typing(e.target); decide(); });
    document.addEventListener("focusout", () => setTimeout(() => {
      const t = document.activeElement;
      away = Boolean(t && !node.contains(t) && typing(t));
      decide();
    }, 0));
    if (vv) { vv.addEventListener("resize", placeDock); vv.addEventListener("scroll", placeDock); }
    return {
      node,
      pick,
      update(head, st, word) {
        value.textContent = head ? head.value : "";
        unit.textContent = head && head.unit ? withUnit("", head.unit) : "";
        stateBox.replaceChildren(chip(st), el("span", { text: word || STATE_WORDS[st] || st.toUpperCase() }));
        node.classList.remove("st-pass", "st-marginal", "st-hold", "st-fail", "st-none", "st-sized");
        node.classList.add(`st-${st}`);
      },
    };
  }
  dock = makeDock();
  api.dock = dock;

  // ----- a drawing of one job, off screen, at a real size: for the label check and the printed sheet -----
  // Drawn with no previous frame, so there is no motion: the end state at once.
  function offscreen(lay, width, inputs, result, sweepNow, suffix, view = undefined) {
    const [w, h] = lay === "tall" ? scene.tall : scene.size;
    const host = el("div", { class: "inst-check", "aria-hidden": "true", style: `position:fixed;left:-20000px;top:0;width:${width}px` });
    const sheet = svg("svg", { class: `stage stage-${lay}`, viewBox: `0 0 ${w} ${h}` });
    floorText(sheet, lay, w);
    host.append(sheet);
    document.body.append(host);
    defs(sheet, suffix);
    const g = svg("g", { class: "stage-root" });
    sheet.append(g);
    try {
      const upd = scene.build({ svg: sheet, root: g, layout: lay, w, h, thumb: false });
      upd({ inputs, result, previous: null, thumb: false, moving: false, layout: lay, sweep: sweepNow, ...(view === undefined ? {} : { view }) });
      refit(sheet);
    } catch (error) {
      host.remove();
      throw error;
    }
    return { host, sheet };
  }

  // The job on screen, drawn wide for the printed sheet whatever the screen's size. The caller copies the
  // drawing and then calls done(). Null when the answer on screen is a refusal.
  api.picture = async () => {
    const job = onScreen;
    if (!job || !job.result || !job.result.ok) return null;
    // A job the scene cannot draw still prints: its answer, checks and work do not depend on the picture.
    let off = null;
    try { off = offscreen("wide", 820, clone(job.inputs), job.result, sweepFor(job.inputs), "-print"); } catch (error) { console.error(error); }
    if (off) off.sheet.setAttribute("aria-label", `Drawing for ${ctx.card.title}`);
    // A scene drawn to scale says what is to scale (`scale: "..."`); the sheet says "Not to scale" otherwise.
    const scale = typeof scene.scale === "string" && scene.scale.trim() ? scene.scale.trim() : "";
    // The answer in the card's own words, so the sheet leads with what the screen says.
    let head = null;
    try { head = scene.headline ? scene.headline({ inputs: job.inputs, result: job.result, previous: null, moving: false, thumb: false, layout: "wide", sweep: sweepFor(job.inputs) }) : null; } catch (error) { console.error(error); }
    const said = head ? { value: withUnit(head.value, head.unit), says: head.says || "", ...headlineState(head, job.result, scene) } : null;
    return { svg: off && off.sheet, inputs: clone(job.inputs), result: job.result, scale, answer: said, done: () => { if (off) off.host.remove(); } };
  };

  // ----- the label check: words against each other and the sheet's edges -----
  // Every knob at both ends, and the card's own job, wide and tall, drawn off screen at real sizes and
  // measured. Run in the page: await Spellbook.instrument.checkLabels(). It resolves with what it found.
  api.checkLabels = async ({ layouts = ["wide", "tall"], widths = { wide: 783, tall: PHONE_PICTURE } } = {}) => {
    // Wide is drawn at its narrowest on the page (783 px, two columns at 1180), tall on a phone 360 px wide.
    const found0 = [];
    const base = ctx.form.get();
    const cases = [{ what: "the card's job", inputs: clone(base) }];
    // A scene may add views of its own, for a drawing the reader can turn: `views: [{ what, inputs }]`, or a
    // function given the inputs on the page that returns them (inputs may also be a function of a copy).
    let extra = [];
    try { extra = typeof scene.views === "function" ? scene.views(clone(base)) || [] : scene.views || []; } catch (error) {
      found0.push({ case: "the scene's views", layout: "", kind: "error", a: String(error.message || error), b: "" });
    }
    extra.forEach((v, n) => {
      const inputs = typeof v.inputs === "function" ? v.inputs(clone(base)) : v.inputs ? clone(v.inputs) : clone(base);
      cases.push({ what: v.what || `the scene's view ${n + 1}`, inputs, view: v.view });
    });
    for (const k of knobs) {
      for (const v of knobEnds(k.knob)) {
        cases.push({ what: `${k.knob.label} at ${v}`, inputs: knobSet(k.knob, clone(base), v) });
      }
    }
    const found = found0;
    // Words under 11 px where they are read: each word once, with the smallest size it was drawn at.
    const smallest = new Map();
    const small = (what, lay, f) => {
      const key = `${lay}|${f.a}`;
      const had = smallest.get(key);
      if (!had || f.px < had.px) smallest.set(key, { case: what, layout: lay, kind: f.kind, a: f.a, b: f.b, px: f.px });
    };
    for (const c of cases) {
      const out = await ctx.live.call(c.inputs);
      if (!out.result || !out.result.ok) { found.push({ case: c.what, layout: "", kind: "refused", a: "the tool refused this", b: "" }); continue; }
      for (const lay of layouts) {
        if (lay === "tall" && !scene.tall) continue;
        let off = null;
        try {
          off = offscreen(lay, widths[lay], c.inputs, out.result, null, "-check", c.view);
          for (const f of overlaps(off.sheet)) found.push({ case: c.what, layout: lay, ...f });
          for (const f of smallText(off.sheet)) small(c.what, lay, f);
        } catch (error) {
          found.push({ case: c.what, layout: lay, kind: "error", a: String(error.message || error), b: "" });
        }
        if (off) off.host.remove();
      }
    }
    // The sweep strip as drawn on the page, once its runs are in.
    if (strip) {
      for (let waited = 0; !(run.done && !run.stale) && waited < 20000; waited += 250) await new Promise((r) => setTimeout(r, 250));
      drawStrip();
      for (const f of overlaps(strip.chart)) found.push({ case: "the sweep strip, as on the page", layout: "strip", ...f });
      for (const f of smallText(strip.chart)) small("the sweep strip, as on the page", "strip", f);
    }
    // The picture as it is on this screen, and as the printed sheet sets it: the width of a Letter page
    // inside its margins (7.4 in), no taller than 6.6 in, at 96 px an inch.
    for (const f of smallText(drawing)) small("the picture, as on the page", layout, f);
    try {
      const pic = await api.picture();
      if (pic && !pic.svg) found.push({ case: "the printed sheet's picture", layout: "sheet", kind: "error", a: "the scene could not draw it", b: "" });
      if (pic && pic.svg) {
        const [w, h] = scene.size;
        const printed = Math.min(7.4 * 96, (6.6 * 96 * w) / h);
        const onScreen = pic.svg.getBoundingClientRect().width || 820;
        for (const f of smallText(pic.svg, { rescale: printed / onScreen })) small("the printed sheet's picture", "sheet", f);
        pic.done();
      }
    } catch (error) {
      found.push({ case: "the printed sheet's picture", layout: "sheet", kind: "error", a: String(error.message || error), b: "" });
    }
    for (const f of smallest.values()) { delete f.px; found.push(f); }
    // The knobs' tick and end labels as on the page: none over another or outside its knob.
    tickFitters.forEach((f) => f());
    for (const f of knobLabelClashes(root)) found.push({ case: "the knobs, as on the page", layout: "knobs", ...f });
    if (found.length) console.table(found);
    else console.info(`Label check: no words collide or leave the sheet in ${cases.length} jobs, ${layouts.join(" and ")}, nor on the sweep strip or the knobs, and none is under 11 px.`);
    return found;
  };

  // A knob for one row of a list ("loads.1.lra") is for that row and no other. Once a row has been taken
  // out, the rows below it move up: the knob goes grey and the strip stops, never moving some other load.
  function adrift(path, inputs) {
    if (typeof path !== "string" || !/\.\d+\./.test(path)) return false;
    const list = path.split(".")[0];
    return !ctx.form.kept(path) || (inputs[list] || []).length < (ctx.start[list] || []).length;
  }
  let sweepAdrift = false;
  function syncKnobs(inputs) {
    sweepAdrift = Boolean(sweep) && adrift(sweep.path, inputs);
    if (ctx.live.state !== "failed") {
      const off = knobs.filter((k) => adrift(k.knob.path, inputs));
      knobs.forEach((k) => k.views.forEach((v) => v.able(!off.includes(k))));
      knobNote.hidden = !off.length;
    }
    for (const k of knobs) {
      let value;
      try { value = knobGet(k.knob, inputs); } catch { value = undefined; }
      if (value !== undefined) k.show(value);
    }
  }

  // ----- runs: the newest knob position wins -----
  let asked = 0;
  let shown = 0;
  let pendingTimer = 0;
  let settleTimer = 0;
  // `done(result)` hears how this run ended: the result, the refusal ({ ok: false }), or null when a newer
  // run replaced it or the calculator is not there.
  // Nothing under way speaks for the job now on screen: a run still out is older than what is shown, the
  // answer list waits for no one, and the picture is not dimmed.
  function overtake() {
    asked++; shown = asked;
    clearTimeout(pendingTimer);
    clearTimeout(settleTimer);
    root.classList.remove("is-pending");
  }
  function request(moving, done = null) {
    const seq = ++asked;
    const inputs = ctx.form.get();
    clearTimeout(pendingTimer);
    pendingTimer = setTimeout(() => root.classList.add("is-pending"), PENDING_AFTER);
    ctx.live.run(inputs).then((out) => {
      if (out.stale || out.failed || seq < shown) { if (done) done(null); return; }
      shown = seq;
      if (seq === asked) { clearTimeout(pendingTimer); root.classList.remove("is-pending"); }
      const result = out.error ? { ok: false, needs: [out.error] } : out.result;
      onScreen = { inputs: clone(out.inputs), result };
      if (result.ok) {
        refused(null);
        draw(out.inputs, result, { moving: moving && dragging });
      } else refused(result);
      if (seq === asked && !dragging) settle(out.inputs, result);
      if (done) done(result);
    });
  }

  function refused(result) {
    root.classList.toggle("is-refused", Boolean(result));
    if (dock) dock.node.classList.toggle("is-refused", Boolean(result));
    refusal.hidden = !result;
    if (!result) return;
    refusal.replaceChildren(el("p", { class: "ref-h", text: "The calculator will not run this. The picture shows the last job it did run." }),
      el("ul", {}, result.needs.map((n) => el("li", { text: ctx.plain(n) }))));
  }

  // When the knobs come to rest, the answer list, checks and work below catch up, and the sweep runs.
  function settle(inputs, result) {
    clearTimeout(settleTimer);
    settleTimer = setTimeout(() => {
      ctx.show(result);
      if (result.ok) scheduleSweep(inputs);
      else markSweep();
    }, 180);
  }

  // Resolves with the result once it is drawn, or with the refusal once it is shown: never left waiting.
  api.refresh = () => new Promise((resolve) => {
    syncKnobs(ctx.form.get());
    request(false, resolve);
  });

  resetButton.addEventListener("click", () => {
    touch();
    ctx.form.load(ctx.start);
    showStart();
  });
  ctx.on("reset", () => { touch(); showStart(); });
  ctx.on("run", ({ inputs, result }) => {
    touch();
    overtake();
    syncKnobs(inputs);
    onScreen = { inputs: clone(inputs), result };
    if (!result.ok) { refused(result); markSweep(); return; }  // Run on a job the calculator refuses
    refused(null);
    draw(inputs, result);
    scheduleSweep(inputs);
  });
  // A box changed in the full form: the knobs follow it and the picture runs it.
  ctx.form.node.addEventListener("input", (event) => { if (!event.target.closest(".inst")) touch(); });
  ctx.form.node.addEventListener("change", (event) => {
    if (event.target.closest(".inst")) return;
    touch();
    syncKnobs(ctx.form.get());
    request(false);
  });

  function showStart() {
    syncKnobs(ctx.start);
    if (state.first) {
      overtake();
      refused(null);
      onScreen = { inputs: clone(ctx.start), result: state.first };
      draw(clone(ctx.start), state.first);
      ctx.show(state.first);
      scheduleSweep(ctx.start);
    } else request(false);
  }

  // ----- warming up -----
  const say = (text, cls) => { warm.className = `inst-warm ${cls || ""}`.trim(); warm.querySelector(".msg").textContent = text; };
  say("Warming up the calculator. Until it is ready the picture shows the card's own job; the knobs work as soon as it is.");
  ctx.live.on("ready", () => {
    warm.hidden = true;
    if (new URLSearchParams(location.search).get("check") === "labels") {
      api.checkLabels().then((found) => {
        warm.hidden = false;
        say(found.length ? `Label check: ${found.length} problems; the console lists them.` : "Label check: no words collide, leave the sheet or read under 11 px.", found.length ? "error" : "");
      });
    }
    if (asked > shown) request(false);   // a knob moved while Python loaded
    else if (last) scheduleSweep(last.inputs);
    else request(false);
  });
  ctx.live.on("failed", () => {
    clearTimeout(pendingTimer);
    root.classList.remove("is-pending");
    warm.hidden = false;
    say(last ? "The calculator could not load, so the picture stays on the card's own job. The note in the form says what to try."
      : "The calculator could not load, so this job cannot be drawn. The note in the form says what to try.", "error");
    knobs.forEach((k) => k.views.forEach((v) => v.able(false)));
  });

  // ----- the strip takes the rail's spare height -----
  // Two columns: when the answer and knobs run longer than the picture and strip, the strip grows by the
  // difference (up to STRIP_GROW), so no blank band opens under the picture. It settles in one step: the
  // spare height is measured against the strip at its own size.
  function fitSpare() {
    if (!strip) return;
    const two = getComputedStyle(sideCol).display !== "contents";
    // The picture's column is stretched to the row, so its own length is where its last part ends.
    const parts = [...mainCol.children].filter((n) => n.offsetHeight);
    const long = two && parts.length ? parts[parts.length - 1].getBoundingClientRect().bottom - mainCol.getBoundingClientRect().top : 0;
    const spare = two ? sideCol.offsetHeight - (long - stripExtra) : 0;
    const next = Math.max(0, Math.min(STRIP_GROW, Math.floor(spare / 4) * 4));
    if (Math.abs(next - stripExtra) < 4) return;
    stripExtra = next;
    drawStrip();
  }

  // ----- size: tall picture on a phone, wide elsewhere -----
  const fitLayout = () => build(picture.clientWidth || drawing.clientWidth || 1000);
  // A card behind its walk-through has no width, so its words could not be measured: they are, once it shows.
  let unseen = !root.clientWidth;
  if (globalThis.ResizeObserver) new ResizeObserver(() => {
    fitLayout();
    if (unseen && root.clientWidth && last) { refit(drawing); draw(last.inputs, last.result, { fresh: true }); }
    unseen = !root.clientWidth;
    drawStrip(); fitSpare(); tickFitters.forEach((f) => f());
  }).observe(root);
  // The rail's own height, for where it stops as the page scrolls (site.css): it changes with every answer.
  if (globalThis.ResizeObserver) new ResizeObserver(() => root.style.setProperty("--rail", `${sideCol.offsetHeight}px`)).observe(sideCol);
  fitLayout();
  syncKnobs(begin);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => { tickFitters.forEach((f) => f()); refit(drawing); if (last) draw(last.inputs, last.result, { fresh: true }); drawStrip(); });

  firstResult(ctx).then((first) => {
    state.first = first && first.ok ? first : null;
    // A linked job is drawn once the calculator runs it; the example's picture never stands in for it.
    if (state.first && !last && !(linked && linked.ok)) {
      onScreen = { inputs: clone(ctx.start), result: state.first };
      draw(clone(ctx.start), state.first);
      ctx.show(state.first);
    }
  });
  if (linked && linked.ok) {
    say("Opening the linked job. The picture draws it as soon as the calculator is ready.");
    request(false);
  }

  if (strip) {
    strip.title.textContent = sweep.title || `${sweep.label} across ${fmtX(sweep.min)} to ${fmtX(sweep.max)}, everything else as set`;
    strip.how.textContent = `Each point on this strip is a real run of the calculator. Where the result changes, it is run again ` +
      `until the change is pinned to the nearest ${fmtX(sweepStep)}. Nothing between points is estimated.`;
    sweepBox.append(strip.title, strip.chart, strip.say, strip.how);
    strip.chart.addEventListener("pointerdown", stripPointer);
  }

  const sweepKey = (inputs) => {
    if (!sweep || sweepAdrift) return null;
    const copy = clone(inputs);
    // A job with no such row (a drive in place of the card's motor, say) has nothing for the strip to follow.
    try { knobSet(sweep, copy, sweep.min); } catch { return null; }
    return JSON.stringify(copy);
  };

  function sweepFor(inputs) {
    if (!sweep || run.key === null || run.key !== sweepKey(inputs)) return null;
    return { path: sweep.path, points: run.points.filter((p) => !p.pending), done: run.done };
  }

  // The strip is behind the job on screen, and any sweep about to start was for a job no longer there.
  function markSweep() {
    clearTimeout(sweepTimer);
    run.stale = true;
    drawStrip();
  }

  function scheduleSweep(inputs) {
    if (!sweep || ctx.live.state !== "ready") return;
    if (sweepAdrift) { markSweep(); return; }
    const key = sweepKey(inputs);
    if (key === null) { markSweep(); return; }
    if (key === run.key) { clearTimeout(sweepTimer); run.stale = false; drawStrip(); return; }
    markSweep();
    sweepTimer = setTimeout(() => startSweep(clone(inputs), key), 220);
  }

  // A point's state: the scene's band word for a tool with nothing to pass or fail (`band`), unless the
  // tool gave a MARGINAL, HOLD or FAIL there; else the scene's `state`, else the tool's worst check.
  function sweepState(result, trial) {
    const tool = worst((result.checks || []).map((c) => c.state));
    if (sweep.band) {
      if (tool === "fail" || tool === "hold" || tool === "marginal") return tool;
      const word = String(sweep.band({ inputs: trial, result }) ?? "").trim();
      return word ? `word:${word}` : "none";
    }
    return sweep.state ? sweep.state({ inputs: trial, result }) : tool;
  }

  function startSweep(inputs, key) {
    if (run.handle) run.handle.cancel();
    const mine = { key, points: [], done: false, stale: false, inputs };
    run = mine;
    mine.handle = ctx.live.sweep({
      inputs, min: sweep.min, max: sweep.max, step: sweepStep,
      set: (trial, value) => knobSet(sweep, trial, value),
      state: (result, trial) => sweepState(result, trial),
      onPoint: (point, all) => {
        if (run !== mine) return;
        mine.points = all;
        queueStrip(true);
      },
      onDone: (all) => {
        if (run !== mine) return;
        mine.points = all;
        mine.done = true;
        queueStrip(true);
      },
    });
  }

  let stripQueued = false;
  function queueStrip(redrawScene) {
    if (stripQueued) return;
    stripQueued = true;
    // On the next frame, or after 120 ms where frames do not come (a tab in the background), so the
    // strip never sits on an old picture of the sweep.
    let done = false;
    const go = () => {
      if (done) return;
      done = true;
      stripQueued = false;
      drawStrip();
      if (redrawScene && last && !dragging) draw(last.inputs, last.result, { moving: true });
    };
    requestAnimationFrame(go);
    setTimeout(go, 120);
  }

  function stripValue(point) {
    if (!point.result || !point.result.ok) return null;
    try {
      const y = sweep.y({ inputs: point.inputs, result: point.result });
      return Number.isFinite(y) ? y : null;
    } catch { return null; }
  }

  let geometry = null;
  // The sweep's named stops: its own `stops`, else those of the knob that moves the same input.
  function sweepStops() {
    if (!sweep) return [];
    const own = sweep.stops || ((scene.knobs || []).find((k) => k.stops && (k.path === sweep.path || (typeof k.path === "string" && k.path === sweep.path))) || {}).stops || [];
    return own.map(optionOf).filter((st) => Number.isFinite(Number(st.value)));
  }

  function drawStrip() {
    if (!strip) return;
    const W = Math.max(280, Math.round(strip.chart.clientWidth || sweepBox.clientWidth || 800));
    const narrow = W < 560;
    // Rows from the top: the flip values, then each band's state word and shape, then the plot. Nothing
    // drawn in the plot (the curve, the limit, the knob's line) can run through a state word.
    const ROW_FLIP = 14, ROW_WORD = 33;
    // Named stops ("as bid", "addendum") get a row of their own under the axis values.
    const stopsHere = sweepStops().filter((st) => Number(st.value) >= sweep.min && Number(st.value) <= sweep.max);
    const STOP_ROW = stopsHere.length ? 22 : 0;
    const H = (narrow ? 202 : 212) + stripExtra + STOP_ROW;
    const m = { l: narrow ? 52 : 64, r: 14, t: 42, b: 40 + STOP_ROW };
    let pw = W - m.l - m.r;
    const ph = H - m.t - m.b;
    const xpx = (x) => m.l + ((x - sweep.min) / (sweep.max - sweep.min)) * pw;
    geometry = { m, pw, xpx };
    clear(strip.chart);
    strip.chart.setAttribute("viewBox", `0 0 ${W} ${H}`);
    strip.chart.setAttribute("width", W);
    strip.chart.setAttribute("height", H);
    defs(strip.chart, "-strip");
    strip.chart.classList.toggle("stale", run.stale || (last && sweepKey(last.inputs) !== run.key));
    const points = run.points.filter((p) => !p.pending);
    const values = points.map((p) => ({ p, y: stripValue(p) }));
    const current = last && !sweepAdrift ? (() => { try { return { x: knobGet(sweep, last.inputs), y: sweep.y(last) }; } catch { return null; } })() : null;
    let limit = null;
    try { limit = sweep.limit && last ? sweep.limit(last) : null; } catch { limit = null; }
    // The limit can change along the range (a fill limit set by the wire count, a rating set by the load):
    // it is read from each run, and drawn as steps when it is not one figure.
    const limits = sweep.limit ? points.map((p) => {
      try { const v = p.result && p.result.ok ? sweep.limit({ inputs: p.inputs, result: p.result }) : null; return Number.isFinite(v) ? { x: p.x, v } : null; } catch { return null; }
    }).filter(Boolean).sort((a, b) => a.x - b.x) : [];
    const stepped = Number.isFinite(limit) && limits.some((q) => Math.abs(q.v - limits[0].v) > 1e-9 * Math.max(1, Math.abs(q.v)));
    const ys = values.map((v) => v.y).filter((y) => y !== null);
    if (current && Number.isFinite(current.y)) ys.push(current.y);
    if (Number.isFinite(limit)) ys.push(limit);
    if (stepped) ys.push(...limits.map((q) => q.v));
    const yMax = (ys.length ? Math.max(...ys) * 1.12 : 0) || 1;  // every run at zero still needs a scale
    const ypx = (y) => m.t + ph - (y / yMax) * ph;
    // The left margin holds the widest value on the side (100,000 needs more than 52 px on a phone).
    const sideWidth = Math.max(...niceTicks(0, yMax / 1.12, 2).map((t) => num(t).length), String(sweep.yUnit || "").length) * 7.4 + 10;
    if (sideWidth > m.l) { m.l = Math.ceil(sideWidth); pw = W - m.l - m.r; geometry = { m, pw, xpx }; }
    const g = svg("g");
    strip.chart.append(g);

    // Bands by the tool's own state, split where the state changes.
    const list = bands(points);
    const edges = [];
    let wordBand = 0;
    list.forEach((band, i) => {
      const next = list[i + 1];
      const left = i === 0 ? m.l : edges[edges.length - 1].px;
      let right = m.l + pw;
      if (next) {
        const resolved = next.from - band.to <= sweepStep * 1.0001;
        const px = (xpx(band.to) + xpx(next.from)) / 2;
        right = resolved ? px : xpx(band.to);
        edges.push({ px: resolved ? px : xpx(next.from), at: next.from, resolved, gapFrom: xpx(band.to), state: next.state, before: band.to });
      }
      const isWord = band.state.startsWith("word:");
      g.append(svg("rect", { x: left, y: m.t, width: Math.max(0, right - left), height: ph,
        class: isWord ? `band band-sized band-n${wordBand++ % 2}` : `band band-${band.state}` }));
      if (band.state === "fail" || band.state === "hold" || band.state === "refused") {
        g.append(svg("rect", { x: left, y: m.t, width: Math.max(0, right - left), height: ph, class: "band-hatch",
          fill: `url(#hatch-${band.state === "refused" ? "off" : band.state}-strip)` }));
      }
      // Each band carries the state's shape, and its word when there is room: never colour alone.
      const word = bandWord(band.state);
      const shape = isWord ? "sized" : band.state;
      if (right - left > 18) stateShape(g, shape, { x: left + 11, y: ROW_WORD - 4.5, size: 13 });
      if (right - left > word.length * 8.6 + 32) {
        g.append(svg("text", { x: left + 22, y: ROW_WORD, class: `t band-word band-word-${shape}`, "font-size": 13, text: word }));
      }
    });
    // Flip labels sit over their lines in one row: centred, else just left of the line, else just right of
    // it, whichever first clears the labels already placed and the strip's edges. A label that fits nowhere
    // is left out (its line stays); the sentence under the strip names every change.
    const placed = [];
    const FLIP_CHAR = 7.4, FLIP_GAP = 8;
    for (const edge of edges) {
      if (!edge.resolved) {
        // Not pinned yet: the stretch between the last runs either side is hatched lightly and says so,
        // so it never reads as missing data.
        const gw = Math.max(0, edge.px - edge.gapFrom);
        g.append(svg("rect", { x: edge.gapFrom, y: m.t, width: gw, height: ph, class: "band band-checking" }));
        g.append(svg("rect", { x: edge.gapFrom, y: m.t, width: gw, height: ph, class: "band-hatch band-checking-hatch", fill: "url(#hatch-off-strip)" }));
        if (gw > 62) g.append(svg("text", { x: edge.gapFrom + gw / 2, y: ROW_WORD, class: "t band-word band-word-checking", "text-anchor": "middle", "font-size": 12.5, text: "checking" }));
        continue;
      }
      const words = fmtX(edge.at);
      g.append(svg("line", { x1: edge.px, y1: ROW_FLIP + 4, x2: edge.px, y2: m.t + ph, class: "flip" }));
      const width = words.length * FLIP_CHAR;
      const tries = [
        { x: edge.px, anchor: "middle", l: edge.px - width / 2 },
        { x: edge.px - 3, anchor: "end", l: edge.px - 3 - width },
        { x: edge.px + 3, anchor: "start", l: edge.px + 3 },
      ];
      const spot = tries.find((t) => t.l >= 2 && t.l + width <= W - 2 &&
        placed.every((p) => t.l + width + FLIP_GAP <= p.l || t.l >= p.r + FLIP_GAP));
      if (!spot) continue;
      placed.push({ l: spot.l, r: spot.l + width });
      g.append(svg("text", { x: spot.x, y: ROW_FLIP, class: "t flip-label", "text-anchor": spot.anchor, "font-size": 12.5, text: words }));
    }
    // Axes.
    g.append(svg("line", { x1: m.l, y1: m.t + ph, x2: m.l + pw, y2: m.t + ph, class: "axis" }));
    for (const { t, text, anchor } of axisTicks(xpx, m, pw, narrow)) {
      const tx = xpx(t);
      g.append(svg("line", { x1: tx, y1: m.t + ph, x2: tx, y2: m.t + ph + 5, class: "axis" }));
      g.append(svg("text", { x: tx, y: m.t + ph + 20, class: "t tick", "text-anchor": anchor, "font-size": 12.5, text }));
    }
    for (const t of niceTicks(0, yMax / 1.12, 2)) {
      g.append(svg("line", { x1: m.l, y1: ypx(t), x2: m.l + pw, y2: ypx(t), class: "grid-line" }));
      g.append(svg("text", { x: m.l - 6, y: ypx(t) + 4, class: "t tick", "text-anchor": "end", "font-size": 12, text: num(t) }));
    }
    g.append(svg("text", { x: m.l - 6, y: m.t - 4, class: "t tick", "text-anchor": "end", "font-size": 12, text: sweep.yUnit || "" }));
    // The named stops: a dotted line through the plot and the stop's name under the axis values, placed
    // like the flip labels (centred, else beside its line; left out only if it fits nowhere).
    const stopPlaced = [];
    for (const st of stopsHere) {
      const sx = xpx(Number(st.value));
      // Through the plot, then a short mark under the axis values, so it never runs through them.
      g.append(svg("line", { x1: sx, y1: m.t, x2: sx, y2: m.t + ph, class: "stop-line" }));
      g.append(svg("line", { x1: sx, y1: m.t + ph + 25, x2: sx, y2: m.t + ph + 29, class: "stop-line stop-mark" }));
      const width = st.label.length * 7.4;
      const spot = [{ x: sx, anchor: "middle", l: sx - width / 2 }, { x: sx - 4, anchor: "end", l: sx - 4 - width },
        { x: sx + 4, anchor: "start", l: sx + 4 }].find((t) => t.l >= 2 && t.l + width <= W - 2 &&
        stopPlaced.every((p) => t.l + width + 8 <= p.l || t.l >= p.r + 8));
      if (!spot) continue;
      stopPlaced.push({ l: spot.l, r: spot.l + width });
      g.append(svg("text", { x: spot.x, y: m.t + ph + 40, class: "t stop-label", "text-anchor": spot.anchor, "font-size": 12.5, text: st.label }));
    }
    // The limit, when the scene gives one: one line, or steps that change halfway between two runs.
    if (stepped) {
      const pts = [];
      limits.forEach((q, i) => {
        const from = i === 0 ? m.l : (xpx(limits[i - 1].x) + xpx(q.x)) / 2;
        const to = i === limits.length - 1 ? m.l + pw : (xpx(q.x) + xpx(limits[i + 1].x)) / 2;
        pts.push([from, ypx(q.v)], [to, ypx(q.v)]);
      });
      g.append(svg("polyline", { points: pts.map(([x, y]) => `${x},${y}`).join(" "), class: "limit limit-stepped" }));
    } else if (Number.isFinite(limit)) {
      g.append(svg("line", { x1: m.l, y1: ypx(limit), x2: m.l + pw, y2: ypx(limit), class: "limit" }));
    }
    // The curve through the real runs, with a dot at each.
    const curve = values.filter((v) => v.y !== null).sort((a, b) => a.p.x - b.p.x);
    if (curve.length > 1) g.append(svg("polyline", { points: curve.map((v) => `${xpx(v.p.x)},${ypx(v.y)}`).join(" "), class: "curve" }));
    for (const v of curve) g.append(svg("circle", { cx: xpx(v.p.x), cy: ypx(v.y), r: 2.3, class: "run-dot" }));
    // Where the knob is now.
    if (current && Number.isFinite(Number(current.x))) {
      const cx = Math.min(m.l + pw, Math.max(m.l, xpx(Number(current.x))));
      g.append(svg("line", { x1: cx, y1: m.t, x2: cx, y2: m.t + ph, class: "now" }));
      if (Number.isFinite(current.y)) g.append(svg("circle", { cx, cy: ypx(current.y), r: 5.5, class: "now-dot" }));
    }
    // The limit's label, at the first corner of its line that the curve, a grid line, the knob's line and
    // the flip lines all leave clear: right above, right below, left above, left below.
    if (stepped) {
      // A stepped limit's words go on the key line: the figure where the knob is, and the range it steps over.
      const lo = Math.min(...limits.map((q) => q.v)), hi = Math.max(...limits.map((q) => q.v));
      const u = (v) => withUnit(num(v), limitUnit);
      const text = narrow ? `${sweep.limitLabel || "Limit"} ${u(limit)} here (steps ${u(lo)} to ${u(hi)})`
        : `${sweep.limitLabel || "Limit"} ${u(limit)} here; it steps from ${u(lo)} to ${u(hi)} along the range`;
      const ky = H + 8;
      g.append(svg("polyline", { points: `${m.l},${ky - 1} ${m.l + 10},${ky - 1} ${m.l + 10},${ky - 7} ${m.l + 22},${ky - 7}`, class: "limit limit-stepped" }));
      // Measured, not guessed: browsers set the same words a few pixels apart, and this line ends at the edge.
      label(g, text, { x: m.l + 28, y: ky, cls: "limit-label", size: 12.5, max: W - m.l - 32 });
      strip.chart.setAttribute("viewBox", `0 0 ${W} ${H + 16}`);
      strip.chart.setAttribute("height", H + 16);
    } else if (Number.isFinite(limit)) {
      const text = `${sweep.limitLabel || "Limit"} ${withUnit(num(limit), limitUnit)}`;
      const w = text.length * 7.4, ly = ypx(limit);
      const segs = [];
      for (let i = 1; i < curve.length; i++) segs.push([xpx(curve[i - 1].p.x), ypx(curve[i - 1].y), xpx(curve[i].p.x), ypx(curve[i].y)]);
      for (const t of niceTicks(0, yMax / 1.12, 2)) segs.push([m.l, ypx(t), m.l + pw, ypx(t)]);
      for (const e of edges) segs.push([e.px, m.t, e.px, m.t + ph]);
      if (current && Number.isFinite(Number(current.x))) { const cx = Math.min(m.l + pw, Math.max(m.l, xpx(Number(current.x)))); segs.push([cx, m.t, cx, m.t + ph]); }
      const clear = (l, top, r, bottom) => segs.every(([x1, y1, x2, y2]) => {
        for (let k = 0; k <= 24; k++) {
          const x = x1 + ((x2 - x1) * k) / 24, y = y1 + ((y2 - y1) * k) / 24;
          if (x > l - 2 && x < r + 2 && y > top - 2 && y < bottom + 2) return false;
        }
        return true;
      });
      const spots = [
        { x: m.l + pw - 4, y: ly - 6, anchor: "end" }, { x: m.l + pw - 4, y: ly + 15, anchor: "end" },
        { x: m.l + 4, y: ly - 6, anchor: "start" }, { x: m.l + 4, y: ly + 15, anchor: "start" },
      ].filter((p) => p.y - 11 > m.t && p.y + 2 < m.t + ph);
      const spot = spots.find((p) => {
        const l = p.anchor === "end" ? p.x - w : p.x;
        return clear(l, p.y - 11, l + w, p.y + 2);
      });
      if (spot) g.append(svg("text", { x: spot.x, y: spot.y, class: "t limit-label", "text-anchor": spot.anchor, "font-size": 12.5, text }));
      else {
        // No corner is clear (a narrow strip, a long label): a key line under the axis, a dash of the
        // limit's own line and its words, where nothing in the plot can reach.
        const ky = H + 8;
        g.append(svg("line", { x1: m.l, y1: ky - 4, x2: m.l + 22, y2: ky - 4, class: "limit" }));
        label(g, text, { x: m.l + 28, y: ky, cls: "limit-label", size: 12.5, max: W - m.l - 32 });
        strip.chart.setAttribute("viewBox", `0 0 ${W} ${H + 16}`);
        strip.chart.setAttribute("height", H + 16);
      }
    }
    // Words.
    const resolvedAll = run.done && !run.stale;
    strip.say.textContent = summary(list, edges, resolvedAll, points.length, curve);
    strip.chart.setAttribute("aria-label", `${strip.title.textContent}. ${strip.say.textContent}`);
  }

  // Axis labels that never print over each other: as many ticks as fit, the unit on the last one only
  // when the full labels do not fit, and fewer ticks after that.
  function axisTicks(xpx, m, pw, narrow) {
    const CHAR = 7.1, GAP = 10;
    const place = (t, text) => {
      const x = xpx(t), w = text.length * CHAR;
      const anchor = x > m.l + pw - 30 ? "end" : x < m.l + w / 2 ? "start" : "middle";
      const l = anchor === "end" ? x - w : anchor === "start" ? x : x - w / 2;
      return { t, text, anchor, l, r: l + w };
    };
    const fits = (row) => row.every((p, i) => i === 0 || p.l >= row[i - 1].r + GAP);
    for (let count = narrow ? 3 : 6; count >= 1; count--) {
      const ts = niceTicks(sweep.min, sweep.max, count);
      const full = ts.map((t) => place(t, fmtX(t)));
      if (fits(full)) return full;
      const bare = ts.map((t, i) => place(t, i === ts.length - 1 ? fmtX(t) : num(t, { digits: decimals(sweepStep) })));
      if (fits(bare)) return bare;
    }
    return [place(sweep.min, fmtX(sweep.min)), place(sweep.max, fmtX(sweep.max))].filter((p, i, row) => fits(row.slice(0, i + 1)));
  }

  // A band's word: the state's word, or the tool's own word for a sweep that gives one (`band`).
  function bandWord(state) {
    return state.startsWith("word:") ? state.slice(5) : STATE_WORDS[state] || state;
  }

  function summary(list, edges, complete, count, curve = []) {
    if (ctx.live.state === "failed") return "The sweep needs the calculator, which did not load.";
    if (ctx.live.state !== "ready") return "The strip fills in once the calculator is ready.";
    if (sweepAdrift) return "The strip follows a row that was taken out of the form. Reset to the card's job brings it back.";
    if (onScreen && onScreen.result && !onScreen.result.ok) return "The strip waits until the calculator can run this job.";
    if (run.stale || !list.length) return "Running the calculator across the range…";
    const word = bandWord;
    let text;
    if (list.length === 1 && list[0].state === "none") {
      // Nothing to pass or fail: say so plainly, and give the figure at both ends.
      text = `No limit was given for this, so nothing passes or fails from ${fmtX(sweep.min)} to ${fmtX(sweep.max)}`;
      const ends = curve.length > 1 ? [curve[0], curve[curve.length - 1]] : [];
      if (ends.length && sweep.yLabel) {
        const y = (v) => withUnit(num(v.y), sweep.yUnit || "");
        text += `. ${sweep.yLabel}: ${y(ends[0])} at ${fmtX(ends[0].p.x)}, ${y(ends[1])} at ${fmtX(ends[1].p.x)}`;
      }
    } else if (list.length === 1) text = `${word(list[0].state)} across the whole range, ${fmtX(sweep.min)} to ${fmtX(sweep.max)}`;
    else if (sweep.band) {
      // "75 kVA up to 208 A, then 112.5 kVA up to 312 A, then 150 kVA up to 400 A"
      text = list.map((band, i) => `${i ? "then " : ""}${word(band.state)} up to ${fmtX(band.to)}`).join(", ");
    } else {
      text = list.map((band, i) => {
        if (i === 0) return `${word(band.state)} up to ${fmtX(band.to)}`;
        if (i === list.length - 1) return `${word(band.state)} from ${fmtX(band.from)}`;
        return band.from === band.to ? `${word(band.state)} at ${fmtX(band.from)}` : `${word(band.state)} from ${fmtX(band.from)} to ${fmtX(band.to)}`;
      }).join(", ");
    }
    text += ", with everything else as set.";
    if (!complete) text += ` Still closing in (${count} runs so far).`;
    else if (edges.some((e) => !e.resolved)) text += " Some changes are not pinned yet.";
    return text;
  }

  // Tap or drag on the strip to set the swept input there.
  function stripPointer(event) {
    if (!geometry || dragging || sweepAdrift || ctx.live.state === "failed") return;
    const knob = knobs.find((k) => k.knob.path === sweep.path);
    const rect = strip.chart.getBoundingClientRect();
    const toValue = (e) => {
      const x = ((e.clientX - rect.left) / rect.width) * strip.chart.viewBox.baseVal.width;
      const raw = sweep.min + ((x - geometry.m.l) / geometry.pw) * (sweep.max - sweep.min);
      const snapped = Math.round((raw - sweep.min) / sweepStep) * sweepStep + sweep.min;
      return Number(Math.min(sweep.max, Math.max(sweep.min, snapped)).toFixed(decimals(sweepStep)));
    };
    dragging = true;
    ctx.live.hold(true);
    // A thumb that lands here to scroll the page must not change the job: the browser takes that swipe over
    // and sends pointercancel. So a finger counts once it moves sideways, or when it lifts as a tap.
    const finger = event.pointerType === "touch";
    let moved = false;
    const move = (e) => {
      if (e.pointerId !== event.pointerId) return;
      const dx = Math.abs(e.clientX - event.clientX), dy = Math.abs(e.clientY - event.clientY);
      if (finger && !moved && e.type === "pointermove" && (dx < 6 || dx <= dy)) return;
      if (!moved) { moved = true; touch(); }
      const v = toValue(e);
      if (knob) knob.show(v);
      const before = ctx.form.get();
      for (const [path, value] of changed(before, knobSet(sweep, clone(before), v))) ctx.form.set(path, value);
      request(true);
    };
    const end = (e) => {
      if (e.pointerId !== event.pointerId) return;
      if (!moved && e.type === "pointerup") move(e);
      dragging = false;
      ctx.live.hold(false);
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", end);
      window.removeEventListener("pointercancel", end);
      if (moved) request(false);
    };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", end);
    window.addEventListener("pointercancel", end);
    if (!finger) move(event);
  }

  return api;
}

// ---------- a thumbnail, for the home page ----------

// thumbnail(scene, first) gives an <svg> Element of the card's own job, drawn by the scene as a thumb (no
// fine words, no motion), for about 250 px wide; it scales to its container's width. `first` is
// py/first/<tool>.json as fetched: { inputs, result }.
export function thumbnail(scene, first) {
  const { inputs, result } = first || {};
  if (!inputs || !result) throw new Error("thumbnail() needs the card's py/first/<tool>.json: { inputs, result }.");
  const [w, h] = scene.size;
  // A scene may name the part of its wide sheet a thumbnail shows (thumbView); else the whole sheet.
  const view = scene.thumbView || [0, 0, w, h];
  const drawing = svg("svg", { class: "stage stage-wide stage-thumb", viewBox: view.join(" "), role: "img",
    "aria-label": scene.question || "Live drawing" });
  defs(drawing);
  const root = svg("g", { class: "stage-root" });
  drawing.append(root);
  const update = scene.build({ svg: drawing, root, layout: "wide", w, h, thumb: true });
  update({ inputs, result, previous: null, thumb: true, moving: false, layout: "wide", sweep: null });
  return drawing;
}

// still(container, scene, first): the same thumbnail, put in a container.
export function still(container, scene, first) {
  const drawing = thumbnail(scene, first);
  container.replaceChildren(drawing);
  return drawing;
}
