// Solar 1, PV string voltage.
// What a person should see: the string's voltage climbing one module at a time toward the inverter's ceiling
// on the coldest morning, and the same string sagging toward the bottom of the inverter's tracking window on
// the hottest afternoon, with the string lengths that clear both drawn under the modules themselves.
// The decision: how many modules go in one string for this inverter at this site.
// Every number on this drawing is an input or is read out of the pv-string-voltage tool's own result. The
// steps past the end of the string are the sweep's real runs with that many modules, never worked out here.

import {
  svg, group, clear, pick, maybe, numberIn, numberAfter, step, check, worst, num, label, setLabel, attr,
  dimension, stateShape, stateMark, verdict, tweenValue, animate, STATE_WORDS,
} from "../kit/stage.js";

// ---------- reading the tool's answer ----------

const KNOB_MIN = 2, KNOB_MAX = 24;
const tidyV = (s) => String(s).trim();

function read(result) {
  const a = pick(result, "answer");
  const highText = String(pick(a, ["highest string voltage"]));
  const under = String(pick(a, ["has to stay under"]));
  const lowText = String(pick(a, ["lowest working voltage"]));
  const lowPart = lowText.split(" on a ")[0];
  const two = / to /.test(lowPart);
  const out = {
    high: numberIn(highText), highWords: highText.match(/^[\d,.]+ V/)[0],
    limit: numberIn(under), limitWords: under.match(/^[\d,.]+ V/)[0], limitName: under.replace(/^[\d,.]+ V, /, ""),
    lowHeavy: numberIn(lowPart), lowLight: two ? numberIn(lowPart, 1) : numberIn(lowPart),
    lowWords: lowPart, perString: String(pick(a, ["modules per string"])),
  };
  out.most = Number(step(result, "Most modules per string").result);
  const few = String(step(result, "Fewest modules per string").result);
  out.fewest = numberIn(few);   // the heavy-end count leads
  const fewLight = few.match(/\((\d+) at the light end\)/);
  out.fewestLight = fewLight ? Number(fewLight[1]) : null;
  out.vocCold = tidyV(step(result, "Voc per module on the coldest morning").result);
  out.vmpHot = tidyV(step(result, "Vmp per module on the hottest afternoon").result);
  // A cell heat under the pack's figure is the light end; the pack's figure stays the heavy end.
  const heat = step(result, "Cell heat over the air");
  const heavyHeat = String(heat.substitution || "").match(/the pack's ([\d.]+) C is kept as the heavy end/);
  out.riseHeavy = heavyHeat ? Number(heavyHeat[1]) : numberIn(heat.result);
  out.rise = heavyHeat ? `${tidyV(heat.result).replace(/ C$/, "")} to ${heavyHeat[1]}°C` : tidyV(heat.result).replace(/ C$/, "°C");
  // The lengths that work. "at the light end only" is the tool's MARGINAL, never a clean pass.
  const works = out.perString.split("; ")[0].match(/^(\d+) to (\d+) work( at the light end only)?$/);
  out.works = works ? [Number(works[1]), Number(works[2])] : null;
  out.worksLight = Boolean(works && works[3]);
  const lightOne = out.perString.match(/; (\d+) works at the light end only/);
  out.lightOne = lightOne ? Number(lightOne[1]) : null;
  out.worksWords = out.perString.split("; you have")[0];
  const cHigh = check(result, "Highest string voltage");
  const cCode = check(result, "Code voltage limit");
  const cMod = check(result, "Module maximum system voltage");
  const cLow = check(result, "Lowest working voltage");
  const cLen = check(result, "String length");
  out.checks = { cHigh, cCode, cMod, cLow, cLen };
  out.coldState = worst([cHigh, cCode, cMod].filter(Boolean).map((c) => c.state)) || "none";
  out.hotState = cLow ? cLow.state : "none";
  out.lenState = cLen ? cLen.state : "none";
  out.code = cCode ? { volts: numberAfter(cCode.name, " V of "), where: cCode.name.split(" V on ").slice(1).join(" V on ") } : null;
  out.module = cMod ? numberAfter(cMod.name, " V of ") : null;
  // The cold check the verdict shows: the worst, and among equals the limit the string has to stay under.
  const order = { fail: 0, hold: 1, marginal: 2, pass: 3, none: 4 };
  const colds = [cHigh, cCode, cMod].filter(Boolean);
  out.coldCheck = [...colds].sort((p, q) => (order[p.state] - order[q.state])
    || (Number(numberAfter(p.name, " V of ") !== out.limit) - Number(numberAfter(q.name, " V of ") !== out.limit)))[0] || null;
  return out;
}

// The sweep's runs, one per string length, read the same way. A refused run is left out.
function sweepRuns(frame) {
  const map = new Map();
  const sw = frame.sweep;
  if (!sw || sw.path !== "modules_in_series") return map;
  for (const p of sw.points) {
    if (!p.result || !p.result.ok) continue;
    try { map.set(Number(p.x), read(p.result)); } catch { /* left out */ }
  }
  return map;
}

const two = (r) => / to /.test(r.lowWords);
const CELL = { stroke: "color-mix(in srgb, var(--blue) 55%, var(--night-2))", "stroke-width": 0.9 };
const afterColon = (name) => String(name || "").split(": ").slice(1).join(": ");

// ---------- layout ----------
// Wide is 1000 x 650: the two design days across the top, the voltage climbing over the modules in the
// middle, the inverter at the right where the string lands, the lengths that work under the roof. Tall is
// 480 x 1000: the same drawing turned so the string runs down the page and volts run across.

// The printed sheet sets the wide drawing 7.4 in wide (710 px), so no wide word is under 15.5 units (11 px
// there). The modules end at 632 and the inverter starts at 810, so the string's figures (as long as
// "1023.4 to 1057.1 V") and the inverter's own limits ("550 V MPPT high end") fit at that size.
const WIDE = {
  w: 1000, h: 650, vign: [[18, 10, 470], [512, 10, 470]],
  s0: 96, s1: 632, v0: 440, v1: 168, inv: { x: 810, y: 168, w: 184, h: 362 },
  mod: { a: 452, b: 534 }, rail: 541, roof: 566, wires: [550, 557], dims: [602, 636], worksAt: [776, 640],
  buttons: [[700, 452], [700, 498]], btn: 42,
  font: { name: 19, val: 16, note: 15.5, fine: 15.5, big: 26, num: 15.5, dim: 15.5 },
};
// On a phone the sheet draws at 310 px wide (0.65), so no word is under 17.2 units (11 px) and the
// dimensions and figures are 19 (12 px). Fewer words, never smaller ones.
const TALL = {
  w: 480, h: 1000, vign: [[12, 8, 456], [12, 124, 456]],
  s0: 344, s1: 800, v0: 150, v1: 462, inv: { x: 150, y: 846, w: 318, h: 98 }, legend: [252, 276, 300],
  mod: { a: 74, b: 132 }, rail: 137, wires: [141, 145], dims: [28, 60], worksAt: [150, 970],
  buttons: [[6, 844], [66, 844]], btn: 54,
  font: { name: 19, val: 19, note: 17.2, fine: 17.2, big: 26, num: 17.2, dim: 19 },
};

function slotsFor(n, r) {
  const most = Number.isFinite(r.most) ? r.most + 2 : 0;
  const fewest = Number.isFinite(r.fewest) ? r.fewest + 1 : 0;
  // The string itself always fits, even typed in past the knob's top; the limits' marks only up to it.
  return Math.max(12, n + 2, Math.min(KNOB_MAX + 2, Math.max(most, fewest)));
}

export default {
  tool: "pv-string-voltage",
  question: "How many modules can one string have, from the coldest morning to the hottest afternoon?",
  size: [WIDE.w, WIDE.h],
  tall: [TALL.w, TALL.h],
  thumbView: T.THUMB.view,
  knobs: [
    { path: "modules_in_series", label: "Modules in series", short: "Modules", unit: "", min: KNOB_MIN, max: KNOB_MAX, step: 1 },
    { path: "coldest.ambient_c", label: "Coldest morning at the site", short: "Coldest", unit: "°C", min: -46, max: 20, step: 1 },
    { path: "hottest.ambient_c", label: "Hottest afternoon at the site", short: "Hottest", unit: "°C", min: 20, max: 50, step: 1 },
    { path: "mppt_min_volts", label: "Inverter's MPPT low end", short: "MPPT low", unit: "V", min: 100, max: 450, step: 5 },
  ],
  sweep: {
    path: "modules_in_series", label: "Modules in series", unit: "modules", unitOne: "module", min: KNOB_MIN, max: KNOB_MAX, step: 1,
    y: (frame) => read(frame.result).high,
    yLabel: "Highest string voltage", yUnit: "V",
    limit: (frame) => read(frame.result).limit,
    limitLabel: "Has to stay under",
  },

  headline(frame) {
    const r = read(frame.result);
    const n = frame.inputs.modules_in_series;
    // The worst of every check the tool made, not only the ones drawn.
    const state = worst((frame.result.checks || []).map((c) => c.state)) || "none";
    const length = r.works ? `${r.worksWords}; you have ${n}.` : `${r.perString.replace(/^no length works/, "No length works")}.`;
    if (r.hotState === "fail" && r.coldState !== "fail") {
      return { value: String(r.lowWords.split(" ")[0]), unit: "V", state,
        says: `${two(r) ? `to ${r.lowWords.split(" to ")[1]} ` : ""}on the hottest afternoon, under the inverter's ${num(frame.inputs.mppt_min_volts)} V MPPT low end. ${length}` };
    }
    const over = r.coldState === "fail" ? "over" : "under";
    return { value: r.highWords.replace(/ V$/, ""), unit: "V", state,
      says: `on the coldest morning, ${over} ${r.limitWords} (${r.limitName}). ${r.lowWords} on the hottest afternoon. ${length}` };
  },

  caption(frame) {
    return "Each step is one module in series. Solid steps are this string; dashed steps past its end are real " +
      "calculator runs with more modules, drawn once the strip below has them. Volts to scale up the left; modules " +
      "not to scale. String leads in the common DC colours, + red and − black: local practice, not an NEC rule.";
  },

  describe(frame) {
    const i = frame.inputs;
    const r = read(frame.result);
    return [
      `${i.modules_in_series} modules in series.`,
      `Coldest morning ${i.coldest.ambient_c}°C: ${r.vocCold} a module, open circuit, ${r.highWords} for the string, against ${r.limitWords}, ${r.limitName}: ${STATE_WORDS[r.coldState]}.`,
      `Hottest afternoon ${i.hottest.ambient_c}°C, cells ${r.rise} over the air: ${r.vmpHot} a module, ${r.lowWords} for the string, against the ${num(i.mppt_min_volts)} V MPPT low end: ${STATE_WORDS[r.hotState]}.`,
      `${r.perString.charAt(0).toUpperCase()}${r.perString.slice(1)}.`,
    ].join(" ");
  },

  build(stage) {
    if (stage.thumb) return thumbPicture(stage.root, (f) => this.headline(f));
    const tall = stage.layout === "tall";
    const L = tall ? TALL : WIDE;
    const F = L.font;
    const thumb = stage.thumb;
    const root = stage.root;
    const words = (parent, text, o) => (thumb ? null : label(parent, text, o));
    const put = (node, text, max) => { if (node) setLabel(node, text, max); };

    // (s, v): s along the string in drawing units, v the voltage in drawing units off the 0 V line.
    const P = (s, v) => (tall ? [L.v0 + v, s] : [s, L.v0 - v]);
    const pts = (list) => list.map((q) => P(q[0], q[1]).map((n) => n.toFixed(1)).join(",")).join(" ");

    const layer = {
      zones: group(root, { class: "sv-zones" }),
      grid: group(root, { class: "sv-grid" }),
      fills: group(root, { class: "sv-fills" }),
      lines: group(root, { class: "sv-lines" }),
      kit: group(root, { class: "sv-kit" }),
      words: group(root, { class: "sv-words" }),
      top: group(root, { class: "sv-top" }),
    };

    // ----- the two design days -----
    function vignette(parent, [x, y, w], kind) {
      const g = group(parent, { class: `sv-day sv-${kind}` });
      const box = { x, y: y + 4, w: 74, h: 74 };
      const sky = group(g, { "data-keep-clear": kind === "cold" ? "the cold morning's sky" : "the hot afternoon's sky" });
      const skyFill = svg("rect", { x: box.x, y: box.y, width: box.w, height: box.h, style: { stroke: "var(--ink-2)", "stroke-width": 1.2 } });
      sky.append(skyFill);
      const hz = box.y + box.h * 0.74;
      const frost = [];
      if (kind === "cold") {
        // First light: the sun just on the horizon, frost on the module.
        sky.append(svg("path", { d: `M${box.x + 14},${hz} a13,13 0 0 1 26,0 Z`, style: { fill: "var(--amber)", stroke: "var(--ink)", "stroke-width": 1.2 } }));
        for (const [fx, fy] of [[52, 18], [62, 30], [46, 34]]) {
          frost.push(svg("path", { d: `M${box.x + fx - 4},${box.y + fy} h8 M${box.x + fx},${box.y + fy - 4} v8 M${box.x + fx - 3},${box.y + fy - 3} l6,6 M${box.x + fx + 3},${box.y + fy - 3} l-6,6`,
            style: { stroke: "var(--blue)", "stroke-width": 1.1, fill: "none" } }));
        }
        sky.append(...frost);
      } else {
        const cx = box.x + 30, cy = box.y + 22;
        sky.append(svg("circle", { cx, cy, r: 10, style: { fill: "var(--amber)", stroke: "var(--ink)", "stroke-width": 1.2 } }));
        for (let k = 0; k < 8; k++) {
          const a = (k * Math.PI) / 4;
          sky.append(svg("line", { x1: cx + Math.cos(a) * 14, y1: cy + Math.sin(a) * 14, x2: cx + Math.cos(a) * 19, y2: cy + Math.sin(a) * 19,
            style: { stroke: "var(--ink)", "stroke-width": 1.4 } }));
        }
      }
      // A module on the horizon, the thing being heated or chilled.
      sky.append(svg("path", { d: `M${box.x + 8},${box.y + box.h - 4} L${box.x + 22},${hz - 2} L${box.x + 66},${hz - 2} L${box.x + 60},${box.y + box.h - 4} Z`,
        style: { fill: "var(--night-2)", stroke: "var(--ink)", "stroke-width": 1 } }));
      sky.append(svg("line", { x1: box.x, y1: hz, x2: box.x + box.w, y2: hz, style: { stroke: "var(--ink-2)", "stroke-width": 1 } }));
      // A thermometer beside the sky: the air temperature worked, on a -40 to 50 C tube. Pixels only.
      const th = { x: box.x + box.w + 12, top: box.y + 2, bottom: box.y + box.h - 12 };
      const tube = group(g, { "data-keep-clear": "a thermometer" });
      tube.append(svg("rect", { x: th.x - 4, y: th.top, width: 8, height: th.bottom - th.top, rx: 4, style: { fill: "var(--sheet)", stroke: "var(--ink)", "stroke-width": 1.2 } }));
      tube.append(svg("circle", { cx: th.x, cy: th.bottom + 5, r: 7, style: { fill: kind === "cold" ? "var(--blue)" : "var(--fail)", stroke: "var(--ink)", "stroke-width": 1.2 } }));
      const level = svg("rect", { x: th.x - 2, width: 4, style: { fill: kind === "cold" ? "var(--blue)" : "var(--fail)" } });
      const cell = svg("line", { x1: th.x - 8, x2: th.x + 8, style: { stroke: "var(--fail)", "stroke-width": 2 }, visibility: "hidden" });
      tube.append(level, cell);
      const tx = th.x + 18;
      const room = w - (tx - x) - 4;
      // A key to this day's steps, in front of its title.
      if (kind === "cold") g.append(svg("line", { x1: tx, y1: y + 14, x2: tx + 26, y2: y + 14, style: { stroke: "var(--blue)", "stroke-width": 3.4 } }));
      else {
        g.append(svg("rect", { x: tx, y: y + 10, width: 26, height: 9, style: { fill: "color-mix(in srgb, var(--amber) 45%, transparent)" } }));
        g.append(svg("line", { x1: tx, y1: y + 10, x2: tx + 26, y2: y + 10, style: { stroke: "var(--ink)", "stroke-width": 2.6 } }));
      }
      const title = words(g, "", { x: tx + 34, y: y + 20, size: F.name, cls: "t-name", max: room - 34 });
      const sub = words(g, "", { x: tx, y: y + 40, size: F.note, cls: "t-note", max: room });
      // The day's figures on two lines, wide and tall, so the longer hot one is never squeezed smaller.
      const sub2 = words(g, "", { x: tx, y: y + (tall ? 61 : 59), size: F.note, cls: "t-note", max: room });
      const v = thumb ? null : verdict(g, { x: tx, y: y + 88, size: F.big, lineSize: F.note, max: room });
      const setTemp = (c, riseC) => {
        // The sky follows the temperature worked: bluer the colder, more amber the hotter. Frost below 0 C.
        const pct = kind === "cold" ? 8 + Math.max(0, Math.min(1, (20 - c) / 60)) * 26 : 14 + Math.max(0, Math.min(1, (c - 20) / 30)) * 40;
        skyFill.setAttribute("style", `fill: color-mix(in srgb, var(${kind === "cold" ? "--blue" : "--amber"}) ${pct.toFixed(0)}%, var(--sheet)); stroke: var(--ink-2); stroke-width: 1.2`);
        frost.forEach((f2, k) => f2.setAttribute("visibility", c < 0 - k * 12 ? "visible" : "hidden"));
        const f = (t) => Math.max(0, Math.min(1, (t + 40) / 90));
        const top = th.bottom - f(c) * (th.bottom - th.top - 6);
        attr(level, { y: top, height: th.bottom + 2 - top });
        if (riseC !== null && Number.isFinite(riseC)) {
          const cy = th.bottom - f(c + 0) * (th.bottom - th.top - 6) - (riseC / 90) * (th.bottom - th.top - 6);
          attr(cell, { y1: Math.max(th.top + 2, cy), y2: Math.max(th.top + 2, cy), visibility: "visible" });
        }
      };
      return { g, title, sub, sub2, v, setTemp };
    }

    // ----- the inverter, where the string lands -----
    function inverter(parent) {
      const I = L.inv;
      const g = group(parent, { class: "sv-inverter", "data-keep-clear": "the inverter" });
      g.append(svg("rect", { x: I.x, y: I.y, width: I.w, height: I.h, class: "eq-body" }));
      // The inverter symbol (DC in, AC out) on its face.
      const sym = tall ? [I.x + I.w - 40, I.y + I.h / 2] : [I.x + I.w / 2, I.y + I.h - 34];
      g.append(svg("rect", { x: sym[0] - 22, y: sym[1] - 22, width: 44, height: 44, class: "sym-body" }));
      g.append(svg("line", { x1: sym[0] - 22, y1: sym[1] + 22, x2: sym[0] + 22, y2: sym[1] - 22, class: "sym-line sym-fine" }));
      g.append(svg("path", { d: `M${sym[0] - 17},${sym[1] - 12} h11 M${sym[0] - 17},${sym[1] - 8} h11`, class: "sym-line sym-fine" }));
      g.append(svg("path", { d: `M${sym[0] + 5},${sym[1] + 11} c2,-4 4,-4 6,0 s4,4 6,0`, class: "sym-line sym-fine" }));
      if (tall) {
        // On a phone the nameplate carries the input figures; the lines land on the inverter's top edge.
        const plate = { x: I.x + 10, y: I.y + 10, w: I.w - 100, h: I.h - 20 };
        g.append(svg("rect", { x: plate.x, y: plate.y, width: plate.w, height: plate.h, class: "eq-nameplate" }));
        const rows = [0, 1, 2].map((k) => label(g, "", { x: plate.x + 8, y: plate.y + 21 + k * 21, size: k ? F.fine : F.val, cls: k ? "t-val" : "t-name", max: plate.w - 14 }));
        return { g, rows, tags: null };
      }
      // Wide: the volts lines run into its face, and each of its own limits is written where its line lands,
      // like a scale printed on the inverter.
      const rows = [label(g, "", { x: I.x + 12, y: I.y + 24, size: F.name, cls: "t-name", max: I.w - 20 })];
      return { g, rows, tags: group(g, {}) };
    }

    // ----- a module in elevation: frame, glass, cells -----
    function moduleAt(parent, k, sw, ghost) {
      const a = L.s0 + (k - 1) * sw + Math.min(3, sw * 0.08);
      const len = sw - Math.min(6, sw * 0.16);
      const [x0, y0] = tall ? [L.mod.a, a] : [a, L.mod.a];
      const [w, h] = tall ? [L.mod.b - L.mod.a, len] : [len, L.mod.b - L.mod.a];
      const g = group(parent, { class: `sv-module ${ghost ? "sv-ghost" : ""}`.trim() });
      g.append(svg("rect", { x: x0, y: y0, width: w, height: h, style: ghost
        ? { fill: "none", stroke: "var(--ink-2)", "stroke-width": 1.2, "stroke-dasharray": "4 3" }
        : { fill: "var(--night-2)", stroke: "var(--alum)", "stroke-width": 2 } }));
      if (!ghost) {
        const cols = 2, rows = 6;
        const across = tall ? h : w, down = tall ? w : h;
        for (let c = 1; c < cols; c++) {
          const t = across * (c / cols);
          g.append(svg("line", { ...(tall ? { x1: x0, y1: y0 + t, x2: x0 + w, y2: y0 + t } : { x1: x0 + t, y1: y0, x2: x0 + t, y2: y0 + h }), style: CELL }));
        }
        for (let r = 1; r < rows; r++) {
          const t = down * (r / rows);
          g.append(svg("line", { ...(tall ? { x1: x0 + t, y1: y0, x2: x0 + t, y2: y0 + h } : { x1: x0, y1: y0 + t, x2: x0 + w, y2: y0 + t }), style: CELL }));
        }
      }
      return { g, box: { x: x0, y: y0, w, h } };
    }

    let p = null;
    let shape = null;
    let lastScale = null;

    function makeParts() {
      Object.values(layer).forEach(clear);
      const out = {};
      out.cold = vignette(layer.words, L.vign[0], "cold");
      out.hot = vignette(layer.words, L.vign[1], "hot");
      out.inv = inverter(layer.kit);
      out.zones = group(layer.zones, {});
      out.grid = group(layer.grid, {});
      out.fills = group(layer.fills, {});
      out.stairs = group(layer.lines, {});
      out.mods = group(layer.kit, { class: "sv-modules", "data-keep-clear": "the modules" });
      out.wires = group(layer.kit, { class: "wires sys-dc" });
      out.marks = group(layer.words, {});
      out.dims = group(layer.words, {});
      out.btns = group(layer.top, {});
      return out;
    }

    function setInputs(next) {
      const api = globalThis.Spellbook && globalThis.Spellbook.instrument;
      if (!api || typeof api.apply !== "function") return;
      const inputs = JSON.parse(JSON.stringify(api.inputs()));
      inputs.modules_in_series = Math.max(KNOB_MIN, Math.min(KNOB_MAX, next));
      if (inputs.modules_in_series !== Number(api.inputs().modules_in_series)) api.apply(inputs);
    }
    // Modules answer a click (the knob and the + and − buttons carry the keyboard); the buttons take focus.
    const clickable = (node, fn, name, tab = 0) => {
      if (thumb || typeof node.addEventListener !== "function") return;
      attr(node, { role: "button", tabindex: tab, "aria-label": name, style: "cursor:pointer" });
      node.addEventListener("click", fn);
      node.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); fn(); } });
    };

    function draw(frame, slots) {
      const i = frame.inputs;
      const r = read(frame.result);
      const n = Number(i.modules_in_series);
      const runs = sweepRuns(frame);
      const sw = (L.s1 - L.s0) / slots;
      const sAt = (k) => L.s0 + k * sw;
      const vLen = tall ? L.v1 - L.v0 : L.v0 - L.v1;
      // Volts scale: the limit and this string, with room above; past runs that leave the sheet are cut.
      const vTop = Math.max(r.limit, r.high, Number(i.mppt_max_volts) || 0) * 1.2;
      const V = (volts) => (Math.max(0, volts) / vTop) * vLen;
      const sEnd = tall ? L.inv.y : L.inv.x;
      [p.zones, p.grid, p.fills, p.stairs, p.mods, p.wires, p.marks, p.dims, p.btns].forEach(clear);

      // Zones: over the limit hatched; the MPPT window tinted; under its low end hatched lightly.
      const zone = (v1, v2, style, cls) => {
        const a = P(L.s0, V(v1)), b = P(sEnd, V(v2));
        const x = Math.min(a[0], b[0]), y = Math.min(a[1], b[1]);
        p.zones.append(svg("rect", { x, y, width: Math.abs(b[0] - a[0]), height: Math.abs(b[1] - a[1]), class: cls || null, style }));
      };
      zone(r.limit, vTop, { fill: "url(#hatch-fail)", opacity: 0.32 });
      const lo = Number(i.mppt_min_volts), hi = Number(i.mppt_max_volts) || r.limit;
      zone(lo, Math.min(hi, vTop), { fill: "color-mix(in srgb, var(--pass) 9%, transparent)" });
      zone(0, lo, { fill: "url(#hatch-off)", opacity: 0.9 });

      // Volts axis with plain ticks.
      // Tall, the tick figures run across: far enough apart that the widest ("1500") never meets the next.
      const tickGap = Math.max(42, String(Math.floor(vTop)).length * F.num * 0.62 + 8);
      const tickStep = tall ? [100, 200, 250, 500, 1000].find((q) => (q / vTop) * vLen >= tickGap) : vTop > 1200 ? 200 : 100;
      p.grid.append(svg("polyline", { points: pts([[L.s0, 0], [L.s0, vLen]]), class: "axis-line", style: { stroke: "var(--ink)", "stroke-width": 1.4, fill: "none" } }));
      for (let t = 0; t <= vTop; t += tickStep) {
        const [x, y] = P(L.s0, V(t));
        p.grid.append(svg("line", { ...(tall ? { x1: x, y1: L.s0 - 6, x2: x, y2: L.s0 } : { x1: L.s0 - 6, y1: y, x2: L.s0, y2: y }), style: { stroke: "var(--ink)", "stroke-width": 1.2 } }));
        if (t > 0) p.grid.append(svg("line", { ...(tall ? { x1: x, y1: L.s0, x2: x, y2: sEnd } : { x1: L.s0, y1: y, x2: sEnd, y2: y }), style: { stroke: "var(--grid)", "stroke-width": 1 } }));
        // Tall, a figure at the right end of the volts is held inside the sheet's edge.
        const edgeX = tall ? Math.min(x, L.w - 4 - String(t).length * F.num * 0.32) : x;
        if (!thumb) label(p.grid, String(t), tall ? { x: edgeX, y: L.s0 - 10, size: F.num, anchor: "middle", cls: "t-note" } : { x: L.s0 - 9, y: y + 4, size: F.num, anchor: "end", cls: "t-note" });
      }
      if (!thumb) label(p.grid, "volts", tall ? { x: L.v0 - 12, y: L.s0 - 10, size: F.num, anchor: "end", cls: "t-note" } : { x: L.s0 - 9, y: L.v1 - 12, size: F.num, anchor: "end", cls: "t-note" });

      // The limit lines: the one the string has to stay under is heavy; the others thin, when on the sheet.
      const limitLine = (volts, heavy) => {
        if (volts > vTop) return;
        p.grid.append(svg("polyline", { points: pts([[L.s0, V(volts)], [sEnd, V(volts)]]), style: { stroke: "var(--ink)", "stroke-width": heavy ? 2.6 : 1.3, "stroke-dasharray": heavy ? null : "7 4", fill: "none" } }));
      };
      limitLine(r.limit, true);
      if (r.code && r.code.volts !== r.limit) limitLine(r.code.volts, false);
      if (r.module && r.module !== r.limit) limitLine(r.module, false);
      if (Number(i.inverter_max_dc_volts) !== r.limit) limitLine(Number(i.inverter_max_dc_volts), false);
      limitLine(lo, false);
      if (i.mppt_max_volts) limitLine(Number(i.mppt_max_volts), false);

      // ----- the two staircases -----
      // This string's steps (k = 1..n) take this run's own figures, the same rise each module; steps past
      // the end come from the sweep's runs with that many modules, and only where the strip has them.
      const at = (k, key) => {
        const run = runs.get(k);
        if (run) return run[key];
        if (k <= n) return (r[key] * k) / n;   // pixels: this run's total shared equally over its own modules
        return null;
      };
      const stair = (key, from, to) => {
        const list = [[sAt(from - 1), V(from === 1 ? 0 : at(from - 1, key))]];
        for (let k = from; k <= to; k++) {
          const val = at(k, key);
          if (val === null) break;
          const v = Math.min(V(val), vLen + 6);
          list.push([sAt(k - 1), v], [sAt(k), v]);
          if (val > vTop) break;
        }
        return list;
      };
      const fillUnder = (list, style) => {
        if (list.length < 2) return;
        const poly = [[list[0][0], 0], ...list, [list[list.length - 1][0], 0]];
        p.fills.append(svg("polygon", { points: pts(poly), style }));
      };
      const coldMine = stair("high", 1, n);
      const hotMine = stair("lowHeavy", 1, n);
      const hotLight = stair("lowLight", 1, n);
      fillUnder(coldMine, { fill: "color-mix(in srgb, var(--blue) 9%, transparent)" });
      fillUnder(hotLight, { fill: "color-mix(in srgb, var(--amber) 34%, transparent)" });
      const line = (list, style) => { if (list.length > 1) p.stairs.append(svg("polyline", { points: pts(list), style: { fill: "none", "stroke-linejoin": "miter", ...style } })); };
      line(coldMine, { stroke: "var(--blue)", "stroke-width": 3 });
      line(hotLight, { stroke: "var(--ink-2)", "stroke-width": 1.2 });
      line(hotMine, { stroke: "var(--ink)", "stroke-width": 2.6 });
      // Past the end: dashed, from real runs.
      if (n < slots) {
        line(stair("high", n + 1, slots), { stroke: "var(--blue)", "stroke-width": 1.8, "stroke-dasharray": "5 4", opacity: 0.85 });
        line(stair("lowHeavy", n + 1, slots), { stroke: "var(--ink)", "stroke-width": 1.6, "stroke-dasharray": "5 4", opacity: 0.7 });
      }

      // Where the string ends: dashed leaders across to the inverter at the two voltages, with the figures.
      const endS = sAt(n);
      const leaderTo = (v, style) => p.stairs.append(svg("polyline", { points: pts([[endS, v], [tall ? sEnd - 4 : L.inv.x, v]]), style: { fill: "none", "stroke-width": 1.4, "stroke-dasharray": "2 3", ...style } }));
      leaderTo(Math.min(V(r.high), vLen), { stroke: "var(--blue)" });
      leaderTo(V(r.lowHeavy), { stroke: "var(--ink)" });

      // The string's two figures where it lands: on its leader at the inverter (wide), above it (tall), each
      // with its check's shape. Nudged apart so they never print over each other.
      const HALO = "paint-order: stroke; stroke: var(--sheet); stroke-width: 4px; stroke-linejoin: round";
      const halo = (node, extra = "") => { if (node) node.setAttribute("style", `${HALO}${extra ? `; ${extra}` : ""}`); return node; };
      const used = [];
      if (!thumb) {
        const tags = [
          { v: Math.min(V(r.high), vLen), text: `${r.highWords} cold`, figure: r.highWords, blue: true, state: r.coldState },
          { v: V(r.lowHeavy), text: `${r.lowWords} hot`, figure: r.lowWords, blue: false, state: r.hotState },
        ];
        // Wide: each figure sits just off its leader, on a row no limit line runs through.
        const lineYs = [r.limit, Number(i.mppt_max_volts) || null, lo, r.code && r.code.volts, r.module]
          .filter((q) => q && q <= vTop).map((q) => P(0, V(q))[1]);
        tags.forEach((t, k) => {
          if (!tall) {
            const ly = P(0, t.v)[1];
            const others = [...lineYs, ...tags.filter((o) => o !== t).map((o) => P(0, o.v)[1])];
            const clearOf = (b) => others.every((oy) => oy < b - 15 || oy > b + 5) && used.every((u) => Math.abs(u - b) >= 19)
              && b - 13 > L.v1 && b + 3 < L.v0;
            const b = [ly - 5, ly + 17, ly + 19, ly + 21, ly - 21, ly + 33, ly - 37].find(clearOf) ?? ly - 5;
            used.push(b);
            t.base = b;
          }
          if (tall) {
            const half = t.text.length * F.fine * 0.29 + 4;
            const x = Math.max(L.v0 + half, Math.min(L.w - half, L.v0 + t.v));
            const y = L.inv.y - 11 - (k === 0 ? 22 : 0);
            stateShape(p.marks, t.state, { x: L.v0 + t.v, y: L.inv.y - 4, size: 13 });
            halo(label(p.marks, t.text, { x, y, size: F.fine, anchor: "middle", cls: "t-val" }), t.blue ? "fill: var(--blue)" : "");
          } else {
            // In the clear gap between the last module drawn and the inverter, past every dashed step.
            const x = L.inv.x - 12;
            stateShape(p.marks, t.state, { x, y: t.base - 5, size: 14 });
            halo(label(p.marks, t.figure, { x: x - 12, y: t.base, size: F.fine, anchor: "end", cls: "t-val", max: Math.max(40, x - 12 - sAt(slots) - 4) }), t.blue ? "fill: var(--blue)" : "");
          }
        });
      }

      // On the home page the still carries the one figure, big, over the low end of the steps.
      if (thumb) {
        const [x, y] = P(L.s0 + 10, Math.min(V(r.high), vLen) * 0.98);
        label(p.marks, r.highWords, { x, y: Math.max(L.v1 + 70, y), size: 72, cls: "t-big" });
      }

      // The first length that goes over, from the sweep's run with that many modules: one more and it is over.
      const over = Number.isFinite(r.most) ? r.most + 1 : null;
      const overRun = !thumb && over && over > n && over <= slots ? runs.get(over) : null;
      if (overRun) {
        const v = Math.min(V(overRun.high), vLen);
        const [x, y] = P(sAt(over - 0.5), v);
        const text = `${over} modules: ${overRun.highWords}`;
        if (tall) {
          // On a phone: two short rows just past that step's riser, in the clear sheet over the limit.
          // Past the riser while there is room, else before it.
          const need = Math.max(overRun.highWords.length, `with ${over}`.length) * F.fine * 0.58;
          const right = L.w - (L.v0 + v + 6) - 4 >= need;
          const rx = right ? L.v0 + v + 6 : L.v0 + v - 6, ry = sAt(over - 1) + 17;
          const o = { x: rx, size: F.fine, cls: "t-val", anchor: right ? "start" : "end" };
          halo(label(p.marks, overRun.highWords, { ...o, y: ry }), "fill: var(--fail)");
          halo(label(p.marks, `with ${over}`, { ...o, y: ry + 21 }), "fill: var(--fail)");
        }
        else {
          // Left of that step's riser, on the clear sheet above the string's own last step.
          const [rx] = P(sAt(over - 1), 0);
          const ly = P(0, V(r.limit))[1];
          halo(label(p.marks, text, { x: rx - 8, y: Math.min(ly - 6, y + 4), size: F.fine, anchor: "end", cls: "t-val" }), "fill: var(--fail)");
        }
      }

      // Each limit's words at the start of its line, where the steps are still low.
      if (!thumb) {
        const lim = [];
        if (r.code && r.code.volts !== r.limit && r.code.volts <= vTop) lim.push({ v: r.code.volts, text: `Code limit ${num(r.code.volts)} V on ${r.code.where}` });
        if (r.module && r.module !== r.limit && r.module <= vTop) lim.push({ v: r.module, text: `Module rated ${num(r.module)} V` });
        if (Number(i.inverter_max_dc_volts) !== r.limit && Number(i.inverter_max_dc_volts) <= vTop) lim.push({ v: Number(i.inverter_max_dc_volts), text: `Inverter's maximum input ${num(i.inverter_max_dc_volts)} V` });
        if (i.mppt_max_volts && Number(i.mppt_max_volts) <= vTop) lim.push({ v: Number(i.mppt_max_volts), text: `MPPT high end ${num(i.mppt_max_volts)} V`, below: true });
        lim.push({ v: lo, text: `MPPT low end ${num(lo)} V` });
        const room = overRun ? sAt(over - 1) - L.s0 - 170 : (L.s1 - L.s0) * 0.8;
        if (tall) {
          // On a phone the lines get a key above the drawing, so no words run along them.
          const [y1, y2, y3] = L.legend;
          p.marks.append(svg("line", { x1: 14, y1: y1 - 6, x2: 40, y2: y1 - 6, style: { stroke: "var(--ink)", "stroke-width": 2.6 } }));
          label(p.marks, `Has to stay under ${r.limitWords}`, { x: 48, y: y1, size: F.fine, cls: "t-val", max: L.w - 60 });
          p.marks.append(svg("rect", { x: 14, y: y2 - 13, width: 26, height: 13, style: { fill: "color-mix(in srgb, var(--pass) 12%, transparent)", stroke: "var(--ink)", "stroke-width": 1.2, "stroke-dasharray": "5 3" } }));
          label(p.marks, `MPPT window ${num(lo)}${i.mppt_max_volts ? ` to ${num(i.mppt_max_volts)} V` : " V and up"}`, { x: 48, y: y2, size: F.fine, cls: "t-note", max: L.w - 60 });
          p.marks.append(svg("rect", { x: 14, y: y3 - 13, width: 26, height: 13, style: { fill: "url(#hatch-off)", stroke: "var(--ink-2)", "stroke-width": 1 } }));
          label(p.marks, "Under its low end: no tracking", { x: 48, y: y3, size: F.fine, cls: "t-note", max: L.w - 60 });
        } else {
          // The inverter's own limits, written on its face where their lines land, kept apart.
          clear(p.inv.tags);
          const own = [{ v: Number(i.inverter_max_dc_volts), text: `${num(i.inverter_max_dc_volts)} V max DC input` },
            ...(i.mppt_max_volts ? [{ v: Number(i.mppt_max_volts), text: `${num(i.mppt_max_volts)} V MPPT high end` }] : []),
            { v: lo, text: `${num(lo)} V MPPT low end` }].sort((a2, b2) => b2.v - a2.v);
          let lastTag = L.inv.y + 30;
          for (const t of own) {
            const ly = t.v > vTop ? L.inv.y + 44 : P(0, V(t.v))[1];
            let y = ly + 5;
            if (y < lastTag + 19) y = lastTag + 19;
            lastTag = y;
            p.inv.tags.append(svg("line", { x1: L.inv.x, y1: ly, x2: L.inv.x + 9, y2: ly, style: { stroke: "var(--ink)", "stroke-width": 2 } }));
            label(p.inv.tags, t.v > vTop ? `${t.text}, above` : t.text, { x: L.inv.x + 12, y, size: F.fine, cls: "t-val", max: L.inv.w - 16 });
          }
          lim.splice(0, lim.length, ...lim.filter((t) => !/^(MPPT|Inverter)/.test(t.text)));
          // The governing limit above its line; why it governs is in the answer panel.
          const [x0, y0] = P(L.s0 + 8, V(r.limit));
          halo(label(p.marks, `Has to stay under ${r.limitWords}`, { x: x0, y: y0 - 7, size: F.val, cls: "t-name", max: Math.max(room, 200) }));
          // Any other limit on the sheet (the code limit or the module's rating), at the right end of its line, or
          // at the left end when one of the string's own figures is written there.
          for (const t of lim) {
            const y = P(0, V(t.v))[1];
            if (Math.abs(y - y0) < 30) continue;   // too close to the governing words; the line still shows
            const taken = used.some((b) => Math.abs(b - (y - 5)) < 19);
            halo(label(p.marks, t.text, { x: taken ? L.s0 + 8 : sEnd - 10, y: y - 5, size: F.fine, anchor: taken ? "start" : "end", cls: "t-note" }));
          }
          // What the hatched band under the low end means: at the foot of the band, or under its line when
          // the string's own figure sits at the foot.
          const tagVs = [Math.min(V(r.high), vLen), V(r.lowHeavy)];
          const spot = [8, V(lo) - 16].find((v) => v > 4 && tagVs.every((tv) => Math.abs(tv - v - 4) > 20)
            && (V(lo) < v - 3 || V(lo) > v + F.fine + 2));
          if (spot !== undefined) halo(label(p.marks, "Under the MPPT low end the inverter stops tracking", { x: sEnd - 10, y: L.v0 - spot, size: F.fine, anchor: "end", cls: "t-note" }));
        }
        const offTop = [];
        if (r.module && r.module > vTop) offTop.push(`module rated ${num(r.module)} V`);
        if (r.code && r.code.volts > vTop) offTop.push(`code limit ${num(r.code.volts)} V`);
        if (offTop.length) {
          const text = `Above the sheet: ${offTop.join(", ")}`;
          if (tall) {
            const rows = [`Off the sheet: ${offTop[0].replace(/ rated/, "").replace(/ limit/, "")}`,
              ...offTop.slice(1).map((t) => `and ${t.replace(/ rated/, "").replace(/ limit/, "")}`)];
            rows.forEach((row, k) => halo(label(p.marks, row, { x: L.w - 8, y: L.s0 + 20 + k * 20, size: F.fine, anchor: "end", cls: "t-note" })));
          }
          else halo(label(p.marks, text, { x: L.inv.x + L.inv.w, y: L.v1 - 8, size: F.fine, anchor: "end", cls: "t-note" }));
        }
      }

      // ----- the modules, the series leads, the roof -----
      for (let k = 1; k <= slots; k++) {
        const ghost = k > n;
        const m = moduleAt(p.mods, k, sw, ghost);
        if (!ghost && Number.isFinite(r.most) && k > r.most) m.g.firstChild.setAttribute("style", "fill: var(--night-2); stroke: var(--fail); stroke-width: 3");
        if (!thumb && (sw >= 22 || k % 2 === 0 || k === n)) {
          // Its number on the glass, at the foot of the module.
          const c = tall ? [L.mod.a + 8, m.box.y + m.box.h / 2 + F.num * 0.35] : [m.box.x + m.box.w / 2, L.mod.b - 7];
          const t = label(p.mods, String(k), { x: c[0], y: c[1], size: F.num, anchor: tall ? "start" : "middle", cls: k === n ? "t-val" : "t-note" });
          // On a long string a two-figure number is a little wider than its module: an edge in the glass's
          // own colour keeps it reading where it runs over the gap.
          if (!ghost) t.setAttribute("style", "fill: var(--sheet); paint-order: stroke; stroke: var(--night-2); stroke-width: 3px; stroke-linejoin: round");
        }
        if (k >= KNOB_MIN && k <= KNOB_MAX && k !== n) clickable(m.g, () => setInputs(k), `Make the string ${k} modules`, -1);
        // Series jumper to the next module: + of this one to − of the next. Wide, it runs near the top of the
        // modules, clear of the numbers at their foot, which on a long string fill the module's width.
        if (k < n) {
          const jy = L.mod.a + 10;
          const a = tall ? [L.mod.b - 8, m.box.y + m.box.h] : [m.box.x + m.box.w, jy];
          const b = tall ? [L.mod.b - 8, m.box.y + m.box.h + (sw - m.box.h)] : [m.box.x + m.box.w + (sw - m.box.w), jy];
          p.wires.append(svg("polyline", { points: [a, b].map((q) => q.join(",")).join(" "), class: "wire w-pos", style: { "stroke-width": 2.4, fill: "none" } }));
          p.wires.append(svg("circle", { cx: (a[0] + b[0]) / 2, cy: (a[1] + b[1]) / 2, r: 2.6, style: { fill: "var(--ink)" } }));
        }
      }
      // The string's two leads: − off the first module, + off the last, along the rail to the inverter.
      const first = tall ? [L.mod.b, L.s0 + 6] : [L.s0 + 6, L.mod.b];
      const last = tall ? [L.mod.b, sAt(n) - 6] : [sAt(n) - 6, L.mod.b];
      const [w1, w2] = L.wires;
      if (tall) {
        const ix = L.inv.x, iy = L.inv.y + L.inv.h - 22;
        p.wires.append(svg("polyline", { points: `${first[0]},${first[1]} ${w1},${first[1]} ${w1},${iy} ${ix},${iy}`, class: "wire w-neg", style: { "stroke-width": 2.4, fill: "none" } }));
        p.wires.append(svg("polyline", { points: `${last[0]},${last[1]} ${w2},${last[1]} ${w2},${iy - 10} ${ix},${iy - 10}`, class: "wire w-pos", style: { "stroke-width": 2.4, fill: "none" } }));
      } else {
        const ix = L.inv.x + 20, iy = L.inv.y + L.inv.h;
        p.wires.append(svg("polyline", { points: `${first[0]},${first[1]} ${first[0]},${w2} ${ix + 12},${w2} ${ix + 12},${iy}`, class: "wire w-neg", style: { "stroke-width": 2.4, fill: "none" } }));
        p.wires.append(svg("polyline", { points: `${last[0]},${last[1]} ${last[0]},${w1} ${ix},${w1} ${ix},${iy}`, class: "wire w-pos", style: { "stroke-width": 2.4, fill: "none" } }));
        // Rail and roof under the modules.
        p.mods.append(svg("line", { x1: L.s0 - 10, y1: L.rail, x2: L.s1 + 4, y2: L.rail, style: { stroke: "var(--alum)", "stroke-width": 4 } }));
        p.mods.append(svg("rect", { x: L.s0 - 30, y: L.roof, width: L.inv.x + L.inv.w - L.s0 + 30, height: 10, style: { fill: "url(#hatch-off)", stroke: "var(--ink-2)", "stroke-width": 1.2 } }));
      }
      if (tall) p.mods.append(svg("line", { x1: L.rail, y1: L.s0, x2: L.rail, y2: L.s1 + 4, style: { stroke: "var(--alum)", "stroke-width": 4 } }));

      // The lengths that work, framed on the modules; the two limits as dimension lines under the roof.
      // Solid green where the tool says they work; dashed amber where they work at the light end only (MARGINAL).
      const frameOn = (a, b, light) => {
        if (b > slots) return;
        const s1 = sAt(a - 1) + 1, s2 = sAt(b) - 1;
        const box = tall ? { x: L.mod.a - 4, y: s1, w: L.mod.b - L.mod.a + 8, h: s2 - s1 } : { x: s1, y: L.mod.a - 5, w: s2 - s1, h: L.mod.b - L.mod.a + 10 };
        p.mods.append(svg("rect", { x: box.x, y: box.y, width: box.w, height: box.h, class: light ? "sv-works-light" : "sv-works",
          style: light ? { fill: "none", stroke: "var(--hold)", "stroke-width": 3, "stroke-dasharray": "7 4" }
            : { fill: "none", stroke: "var(--pass)", "stroke-width": 3 } }));
      };
      if (r.works) frameOn(r.works[0], r.works[1], r.worksLight);
      if (r.lightOne) frameOn(r.lightOne, r.lightOne, true);
      if (!thumb) {
        const dimAt = (k1, k2, row, text, open) => {
          const a = sAt(k1), b = open ? sAt(slots) : sAt(k2);
          if (b - a < 4) return;
          const d = tall ? dimension(p.dims, { x1: row, y1: a, x2: row, y2: b, text, size: F.dim, side: 1 })
            : dimension(p.dims, { x1: a, y1: row, x2: b, y2: row, text, size: F.dim, side: -1 });
          return d;
        };
        // The long words where they fit at full size, the short ones where the span is narrow.
        const fits = (span, words) => span >= words.length * F.dim * 0.5;
        if (Number.isFinite(r.most) && r.most >= 1) {
          const span = sAt(Math.min(r.most, slots)) - sAt(0) + 40;
          const choice = [`at most ${r.most} on the coldest morning`, `at most ${r.most} when cold`, ...(tall ? [`at most ${r.most}`, `max ${r.most}`] : [])];
          dimAt(0, Math.min(r.most, slots), L.dims[0], choice.find((w) => fits(span, w)) ?? choice[choice.length - 1]);
        }
        if (Number.isFinite(r.fewest) && r.fewest <= slots) {
          // The tool's light-end count rides along when it differs: "at least 11 (10 at the light end)".
          const lt = r.fewestLight !== null ? ` (${r.fewestLight} at the light end)` : "";
          const words = `at least ${r.fewest}${lt} on the hottest afternoon, and up`;
          const span = (tall ? sAt(slots) + 10 : L.inv.x - 70) - sAt(r.fewest - 1) - 8;
          const mid = `at least ${r.fewest}${lt} when hot, and up`;
          const short = `at least ${r.fewest}${lt} and up`;
          const tiny = tall ? [`at least ${r.fewest}`, `min ${r.fewest}`] : [];
          floorAt(r.fewest - 1, L.dims[1], [words, mid, short, ...(lt ? [`at least ${r.fewest}${lt}`] : []), ...tiny].find((w) => fits(span, w))
            ?? (tall ? `min ${r.fewest}` : `at least ${r.fewest} and up`));
        }
        // A floor, not a span: a stop where it starts and an open arrow running on past the last module drawn.
        function floorAt(k1, row, text) {
          const a = sAt(k1), b = tall ? sAt(slots) + 10 : L.inv.x - 70;
          const g = group(p.dims, { class: "dim" });
          const q = (s1, o) => (tall ? [row + o, s1] : [s1, row + o]);
          const [ax, ay] = q(a, 0), [bx, by] = q(b, 0);
          const [t1x, t1y] = q(a, -8), [t2x, t2y] = q(a, 8);
          g.append(svg("line", { x1: t1x, y1: t1y, x2: t2x, y2: t2y, class: "dim-line", style: { "stroke-width": 2.4 } }));
          g.append(svg("line", { x1: ax, y1: ay, x2: bx, y2: by, class: "dim-line" }));
          const head = tall ? `M${bx - 5},${by - 10} L${bx},${by} L${bx + 5},${by - 10}` : `M${bx - 10},${by - 5} L${bx},${by} L${bx - 10},${by + 5}`;
          g.append(svg("path", { d: head, class: "dim-line", style: { fill: "none", "stroke-width": 1.6 } }));
          if (tall) {
            // As the kit's own dimensions do on a phone: beside the line, toward the sheet's edge, reading down.
            const tx = row - F.dim * 0.8, ty = (a + b) / 2;
            const t = label(g, text, { x: tx, y: ty, size: F.dim, cls: "dim-text", anchor: "middle", baseline: "middle", max: Math.max(40, b - a - 8) });
            attr(t, { transform: `rotate(90 ${tx} ${ty})` });
          } else label(g, text, { x: (a + b) / 2, y: row - 5, size: F.dim, cls: "dim-text", anchor: "middle", max: Math.max(40, b - a - 8) });
        }
        const [wx, wy] = L.worksAt;
        const st = r.lenState;
        const mark = stateMark(p.dims, st, { x: wx, y: wy - 6, size: tall ? 19 : 17 });
        mark.text.setAttribute("font-size", String(tall ? 19 : 17));
        // Which lengths work is in the answer panel; here only when none does.
        const say = r.works ? [] : ["No length works"];
        say.forEach((row, k) => label(p.dims, row, tall ? { x: wx + 130, y: wy - 1 + k * 19, size: F.fine, cls: "t-val", max: L.w - wx - 106 }
          : { x: wx + 84, y: wy - 1 + k * 16, size: F.fine, cls: "t-val", max: L.w - wx - 94 }));
      }

      // + and − on the drawing, for a thumb: take a module off or add one. The knob does the same.
      if (!thumb) {
        const btn = ([x, y], text, name, fn, enabled) => {
          const g = group(p.btns, { class: "sv-btn" });
          g.append(svg("rect", { x, y, width: L.btn, height: L.btn, style: { fill: enabled ? "var(--sheet)" : "var(--grid-2)", stroke: enabled ? "var(--blue)" : "var(--alum)", "stroke-width": 2 } }));
          g.append(svg("path", { d: text === "+" ? `M${x + L.btn / 2 - 9},${y + L.btn / 2} h18 M${x + L.btn / 2},${y + L.btn / 2 - 9} v18` : `M${x + L.btn / 2 - 9},${y + L.btn / 2} h18`,
            style: { stroke: enabled ? "var(--blue)" : "var(--alum)", "stroke-width": 3, fill: "none" } }));
          if (enabled) clickable(g, fn, name);
        };
        btn(L.buttons[0], "+", "Add a module to the string", () => setInputs(n + 1), n < KNOB_MAX);
        btn(L.buttons[1], "−", "Take a module off the string", () => setInputs(n - 1), n > KNOB_MIN);
      }
      if (!thumb) breakBehindWords();
      return { r, n, vTop };
    }

    // The grid, the limit lines and the leaders break behind the words on the sheet, as a drafter leaves
    // them, so every figure reads clear of the lines that run across the volts. Pixels only.
    function breakBehindWords() {
      const boxes = [];
      for (const t of [...p.marks.querySelectorAll("text"), ...p.dims.querySelectorAll("text")]) {
        if (!t.textContent.trim()) continue;
        const size = Number(t.getAttribute("font-size")) || F.fine;
        const x = Number(t.getAttribute("x")), y = Number(t.getAttribute("y"));
        if (!Number.isFinite(x) || !Number.isFinite(y) || t.getAttribute("transform")) continue;
        let w = 0;
        try { w = t.isConnected ? t.getComputedTextLength() : 0; } catch { w = 0; }
        if (!w) w = t.textContent.length * size * 0.56;
        const an = t.getAttribute("text-anchor") || "start";
        const l = an === "end" ? x - w : an === "middle" ? x - w / 2 : x;
        boxes.push([l - 3, l + w + 3, y - size * 0.9 - 2, y + size * 0.32 + 2]);
      }
      if (!boxes.length) return;
      const straight = [];
      for (const q of [...p.grid.querySelectorAll("line, polyline"), ...p.stairs.querySelectorAll("polyline")]) {
        let a, b;
        if (q.tagName === "line") { a = [Number(q.getAttribute("x1")), Number(q.getAttribute("y1"))]; b = [Number(q.getAttribute("x2")), Number(q.getAttribute("y2"))]; }
        else {
          const ps = String(q.getAttribute("points") || "").trim().split(/\s+/).map((c) => c.split(",").map(Number));
          if (ps.length !== 2) continue;
          [a, b] = ps;
        }
        if (q.classList && q.classList.contains("axis-line")) continue;
        if (a[0] === b[0] || a[1] === b[1]) straight.push({ q, a, b, vert: a[0] === b[0] });
      }
      for (const { q, a, b, vert } of straight) {
        const c = vert ? a[0] : a[1];
        const lo = Math.min(vert ? a[1] : a[0], vert ? b[1] : b[0]), hi = Math.max(vert ? a[1] : a[0], vert ? b[1] : b[0]);
        const half = (Number(String(q.getAttribute("style") || "").match(/stroke-width:\s*([\d.]+)/)?.[1]) || 1) / 2;
        const cuts = boxes.filter((bx) => vert ? bx[0] - half < c && bx[1] + half > c : bx[2] - half < c && bx[3] + half > c)
          .map((bx) => (vert ? [bx[2], bx[3]] : [bx[0], bx[1]])).filter(([u, v]) => v > lo && u < hi).sort((m, k) => m[0] - k[0]);
        if (!cuts.length) continue;
        const segs = [];
        let at = lo;
        for (const [u, v] of cuts) { if (u > at + 1) segs.push([at, u]); at = Math.max(at, v); }
        if (at < hi - 1) segs.push([at, hi]);
        for (const [u, v] of segs) {
          const piece = q.cloneNode(false);
          if (q.tagName === "line") {
            if (vert) { piece.setAttribute("y1", u); piece.setAttribute("y2", v); } else { piece.setAttribute("x1", u); piece.setAttribute("x2", v); }
          } else piece.setAttribute("points", vert ? `${c},${u} ${c},${v}` : `${u},${c} ${v},${c}`);
          q.before(piece);
        }
        q.remove();
      }
    }

    return (frame) => {
      const i = frame.inputs;
      const key = JSON.stringify([tall, thumb]);
      if (key !== shape) { p = makeParts(); shape = key; }
      const r = read(frame.result);
      const n = Number(i.modules_in_series);

      // The design days: temperatures as given, the tool's own figures and verdicts.
      // Each day's title says the one limit its verdict is checked against: the cold figure against what the
      // string has to stay under, the hot figure against the MPPT low end only. The card's state is the worst.
      put(p.cold.title, `Coldest ${i.coldest.ambient_c}°C · ${r.limitWords} max`);
      put(p.cold.sub, `${r.vocCold} a module, open,`); put(p.cold.sub2, "cells at the air");
      p.cold.setTemp(Number(i.coldest.ambient_c), null);
      put(p.hot.title, `Hottest ${i.hottest.ambient_c}°C · ${num(i.mppt_min_volts)} V min`);
      put(p.hot.sub, `${r.vmpHot} a module, working,`); put(p.hot.sub2, `cells ${r.rise} over the air`);
      p.hot.setTemp(Number(i.hottest.ambient_c), r.riseHeavy);
      if (p.cold.v) {
        // The figure and its verdict only; the answer panel says what each is checked against.
        p.cold.v.update({ state: r.coldState, figure: r.highWords, line: "" });
        const lowCheck = afterColon(r.checks.cLow && r.checks.cLow.name);
        p.hot.v.update({ state: r.hotState, figure: lowCheck.split(", ")[0], line: "" });
      }
      // The inverter outlined in its own check's state: over its maximum input it can be damaged.
      const ci = r.checks.cHigh;
      p.inv.g.setAttribute("class", `sv-inverter eq st-${ci ? ci.state : "none"}`);
      const rows = p.inv.rows;
      setLabel(rows[0], "Inverter");
      if (rows[1]) {
        setLabel(rows[1], `Max DC input ${num(i.inverter_max_dc_volts)} V`);
        setLabel(rows[2], `MPPT ${num(i.mppt_min_volts)}${i.mppt_max_volts ? ` to ${num(i.mppt_max_volts)} V` : " V and up"}`);
      }

      const slots = slotsFor(n, r);
      const prev = lastScale;
      if (prev && prev !== slots && animate(frame)) {
        tweenValue(p, prev, slots, frame, (s) => draw(frame, s));
      } else draw(frame, slots);
      lastScale = slots;
      root.setAttribute("data-state", worst((frame.result.checks || []).map((c) => c.state)) || "none");
    };
  },
};

// ---------- the home page's thumbnail ----------
// One bold subject and the card's figure, on the kit's shared frame (kit/thumb.js), with no other words.
import * as T from "../kit/thumb.js";

function thumbPicture(root, headline) {
  const t = T.frame(root);
  const art = T.group(t.art, {});
  return (f) => {
    T.clear(art);
    const d = T.draw(art);
    // The string: its modules in a row, and the voltage climbing module by module on the coldest morning to
    // just under the inverter's limit, drawn across the top.
    const count = Math.max(1, Math.min(24, T.n(f.inputs.modules_in_series)));
    const h = headline(f);
    const total = T.n(h.value), limit = T.n(f.inputs.inverter_max_dc_volts);
    const w = 436 / count;
    for (let k = 0; k < count; k++) T.module(art, { x: 22 + k * w + 2, y: 150, w: w - 4, h: 44, cols: 2, rows: 3 });
    const base = 140, top = 26, scale = Math.max(total, limit) || 1, y = (v) => base - (base - top) * (v / scale);
    let path = `M22 ${base}`;
    for (let k = 0; k < count; k++) path += ` L${22 + k * w} ${y((total * k) / count)} L${22 + (k + 1) * w} ${y((total * k) / count)} L${22 + (k + 1) * w} ${y((total * (k + 1)) / count)}`;
    d("path", { d: path, style: { fill: "none", stroke: "var(--amber)", "stroke-width": 6, "stroke-linejoin": "round" } });
    d("line", { x1: 18, y1: y(limit), x2: 462, y2: y(limit), style: { stroke: "var(--ink)", "stroke-width": 4, "stroke-dasharray": "16 8" } });
    t.figure(`${h.value} ${h.unit}`.trim(), h.state);
  };
}
