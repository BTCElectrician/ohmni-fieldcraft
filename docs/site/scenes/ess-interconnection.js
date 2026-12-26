// Battery 1, solar and battery on one bus. SEE: every inverter that backfeeds this bus, solar and battery
// alike, laid end to end after the main the way the rule counts them (each one's output, then the 25 percent
// the rule adds), so you can see which block pushes the sum past the line, and how much room is left
// for a power control setting.
// DECIDE: whether the battery can go on this bus as drawn, and if not which way out the job takes: a power
// control setting, a smaller main, a bigger bus, or a supply-side tap.
// Every number on this drawing is an input or is read out of the ess-interconnection tool's own result.
// The bar's scale is broken inside the main so the sources are big enough to read; the break is drawn. Each source
// on the one-line sits over its own block in the bar, so the eye drops from the inverter to what the rule counts for it.

import { svg, group, clear, pick, maybe, numberIn, step, check, worst, num, label, setLabel, attr, sym, wire, bus,
  loadMarker, stateShape, STATE_WORDS, tween, animate, tweenValue } from "../kit/stage.js";

const STYLE = `
.essi .essi-solar { fill: var(--amber); stroke: var(--ink); stroke-width: 1.2; }
.essi .essi-battery { fill: color-mix(in srgb, var(--blue) 45%, #fff); stroke: var(--ink); stroke-width: 1.2; }
.essi .essi-hybrid { fill: color-mix(in srgb, var(--amber) 50%, color-mix(in srgb, var(--blue) 40%, #fff)); stroke: var(--ink); stroke-width: 1.2; }
.essi .essi-extra { fill: url(#hatch-off); stroke: var(--ink); stroke-width: 1.2; }
.essi .essi-main { fill: var(--ink); }
.essi .essi-break { fill: none; stroke: #fff; stroke-width: 3; }
.essi .essi-over { fill: url(#hatch-fail); stroke: var(--fail); stroke-width: 2; opacity: 0.75; }
.essi .essi-track { fill: #fff; stroke: var(--rule); stroke-width: 1; }
.essi .essi-lim { stroke: var(--ink); stroke-width: 2.4; }
.essi .essi-lim-120 { stroke-dasharray: 8 5; }
.essi .essi-room { fill: none; stroke: var(--blue); stroke-width: 1.8; }
.essi .essi-room-t { fill: var(--blue); font-weight: 600; }
.essi .essi-lead { stroke: var(--ink-2); stroke-width: 1; fill: none; }
.essi .essi-lead-case { stroke: #fff; stroke-width: 6; fill: none; stroke-linejoin: round; }
.essi .essi-lead-src { stroke-width: 2.6; fill: none; stroke-linejoin: round; stroke-dasharray: 7 4; }
.essi .essi-lead-solar { stroke: color-mix(in srgb, var(--amber) 75%, var(--ink)); }
.essi .essi-lead-battery, .essi .essi-lead-hybrid { stroke: color-mix(in srgb, var(--blue) 75%, var(--ink)); }
.essi .essi-opt-pass { fill: var(--pass); font-weight: 700; }
.essi .essi-opt-fail { fill: var(--fail); font-weight: 700; }
.essi .essi-opt-marginal { fill: var(--hold); font-weight: 700; }
.essi .essi-opt-none { fill: #66768a; font-weight: 600; }
.essi .essi-num { fill: var(--ink); font-weight: 700; }
.essi .essi-cell { fill: color-mix(in srgb, var(--blue) 30%, #fff); stroke: var(--ink); stroke-width: 1.6; }
.essi .essi-cell-cap { fill: var(--ink); }
.essi .essi-back { fill: #fff; stroke: var(--ink); stroke-width: 1.4; }
`;

// ---------- reading the tool's answer ----------

const MAINS = [60, 70, 80, 90, 100, 110, 125, 150, 175, 200, 225, 250, 300, 350, 400, 450, 500, 600, 700, 800, 1000, 1200, 1600, 2000, 2500, 3000, 4000];
const BUSES = [100, 125, 200, 225, 400, 600, 800, 1000, 1200, 1600, 2000, 2500, 3000, 4000];
const KIND_WORD = { solar: "solar", battery: "battery", hybrid: "hybrid" };

function optionState(text) {
  if (/not worked|needs the source breakers|not allowed/.test(text)) return "none";
  if (/ fits$/.test(text)) return "pass";
  if (/over by/.test(text)) return "fail";
  return "none";
}

function read(frame) {
  const r = frame.result, i = frame.inputs;
  const a = pick(r, "answer");
  // A supply-side tap: the bus does not carry the sources, the service conductors do.
  const supply = a["counted against the service"] !== undefined;
  const counted = String(maybe(a, [supply ? "counted against the service" : "counted against the bus"], ""));
  const options = supply ? [] : String(maybe(a, ["options"], "")).split(/; (?=(?:100 percent|120 percent|sum of breakers|with the power control))/).filter(Boolean).map((t) => ({ text: t, state: optionState(t) }));
  const o100 = options.find((o) => o.text.startsWith("100 percent")) || null;
  const o120 = options.find((o) => o.text.startsWith("120 percent")) || null;
  const oSum = options.find((o) => o.text.startsWith("sum of breakers")) || null;
  const s120 = supply ? null : step(r, "120 percent option");
  // The 120 percent option counts only where the tool counted it; its line is then the one the sum is held to.
  const allow120 = !!s120 && !/not counted/.test(String(s120.result));
  const lim120 = s120 ? numberIn(String(s120.substitution).split("= ").pop()) : null;
  const total = supply ? counted : String(step(r, "100 percent option").result);
  // Each source's name as the tool wrote it (it cuts a long name), from its output step, one per row in row order.
  const outSteps = maybe(r, ["steps"], []).filter((x) => /\): rated output current$/.test(String(x.label)) && String(x.formula) === "output current x how many");
  const rows = (i.sources || []).map((s, k) => {
    const st = outSteps[k] || null;
    const name = st ? String(st.label).replace(/ \([^()]*\): rated output current$/, "") : String(s.name || `${s.kind} ${k + 1}`).trim();
    const c = check(r, `${name} breaker carries its inverter`);
    return {
      name, kind: KIND_WORD[String(s.kind).toLowerCase()] || "solar", count: Number(s.count) || 1, breaker: s.breaker_amps,
      given: s.breaker_amps !== undefined && s.breaker_amps !== null && s.breaker_amps !== "",
      how: st ? String(st.substitution).replace(/ x /g, " × ") : "", amps: st ? String(st.result) : "", ampsA: st ? numberIn(st.result) : 0,
      check: c ? c.state : "none",
      // A failed breaker check's own figures: the breaker and the least it must be.
      need: c && c.state === "fail" ? (String(c.detail).match(/= ([\d,.]+ A)/) || [])[1] || null : null,
    };
  });
  const bus = Number(i.busbar_amps), main = Number(i.main_amps);
  const sources = supply ? check(r, "Supply-side connection against the service") : check(r, "Sources on the bus");
  const busCheck = check(r, "Bus protected at its rating");
  // The one line the tool holds the sum to, and that option's own mark.
  let lim, limWords, limState;
  if (supply) {
    const det = String(sources ? sources.detail : "");
    const m = det.match(/against ([\d,.]+) A of service conductor/) || det.match(/against the ([\d,.]+) A service/);
    lim = m ? numberIn(m[1]) : null;
    limWords = m ? (/conductor/.test(det) ? `service conductors ${num(lim)} A` : `${num(lim)} A service`) : "";
    limState = sources ? sources.state : "none";
  } else {
    // The line the tool's own bus check names; else, passing, the power control's line, or the option counted.
    const det = String(sources ? sources.detail : "");
    const held = det.match(/([\d,.]+) A against ([\d,.]+) A/);
    const oPcs = options.find((o) => o.text.startsWith("with the power control")) || null;
    const pcsAt = oPcs ? oPcs.text.match(/against ([\d,.]+) A/) : null;
    lim = held ? numberIn(held[2]) : pcsAt ? numberIn(pcsAt[1]) : allow120 ? lim120 : bus;
    limState = held && sources ? sources.state : lim === lim120 && o120 ? o120.state : o100 ? o100.state : "none";
    limWords = lim === bus ? `100%: ${num(bus)} A bus` : lim === lim120 ? `120%: ${num(lim120)} A${allow120 ? "" : ", breakers at the far end"}` : `${num(lim)} A`;
  }
  const ways = String(maybe(a, ["ways out"], "")).split(/; (?=[A-Z])/).filter(Boolean);
  const pcsWay = ways.find((w) => /power control system holding the inverters to [\d,.]+ A or less/.test(w)) || "";
  const pcs = pcsWay ? pcsWay.match(/power control system holding the inverters to ([\d,.]+ A) or less/) : null;
  const checks = r.checks || [];
  const worstState = worst(checks.map((c) => c.state)) || "none";
  // The checks that set the verdict's word, named.
  const holding = worstState === "pass" ? [] : checks.filter((c) => c.state === worstState).map((c) => c.name);
  return {
    supply, counted, options, o100, o120, oSum, total, totalA: numberIn(total), allow120,
    lim120: allow120 ? lim120 : null, lim, limWords, limState, at120: lim !== null && lim === lim120,
    main, barMain: supply ? 0 : main, bus, rows, state: sources ? sources.state : "none",
    busState: busCheck ? busCheck.state : "none", ways, pcs: pcs ? pcs[1] : null,
    far: String(i.sources_at_opposite_end).toLowerCase() === "yes",
    pcsFar: /breakers at the far end/.test(pcsWay),
    verdict: String(pick(a, "verdict")), worstState, holding,
  };
}

// The power control way as one sentence, with every condition the tool puts on it and every other check
// it leaves failing: the far end when the breakers are not there yet, an undersized breaker, a main over the bus.
function pcsSentence(d) {
  const also = [];
  if (d.pcsFar && !d.far) also.push("the source breakers moved to the far end");
  for (const r of d.rows) {
    if (r.check === "fail") also.push(`the ${r.name.toLowerCase()} breaker raised from ${num(r.breaker)} A to the next standard size at or over ${r.need || "its check's size"}`);
    if (r.check === "marginal") also.push(`the ${r.name.toLowerCase()} breaker's ${num(r.breaker)} A size checked`);
  }
  if (d.busState === "fail") also.push(`a main no bigger than the ${num(d.bus)} A bus`);
  const list = also.length > 1 ? `${also.slice(0, -1).join(", ")} and ${also[also.length - 1]}` : also[0];
  return `A power control system holding the inverters to ${d.pcs} or less fits${also.length ? ` only with ${list}` : ""}.`;
}

// A way out, shortened to its first clause in the tool's own words.
// Split words into lines (at most `most`), each as long as fits the room at the node's own size.
function wrapLines(node, words, room, most = 3) {
  const width = (t) => {
    node.dataset.max = "0";
    setLabel(node, t);
    try { const w = node.getComputedTextLength(); if (w) return w; } catch { /* no layout */ }
    return t.length * Number(node.dataset.size || 14) * 0.55;
  };
  const out = [];
  let rest = words || "";
  while (rest && out.length < most - 1 && width(rest) > room) {
    const parts = rest.split(" ");
    let k = parts.length - 1;
    while (k > 1 && width(parts.slice(0, k).join(" ")) > room) k--;
    out.push(parts.slice(0, k).join(" "));
    rest = parts.slice(k).join(" ");
  }
  out.push(rest);
  return out;
}

// A way out in fewer words, every condition the tool puts on it kept.
function shortWay(w) {
  let m;
  if ((m = w.match(/^Lower the main to ([\d,]+ A)(.*?),? if a load calculation shows the building fits under it$/))) return `Lower the main to ${m[1]}${m[2]}, if a load calculation allows`;
  if ((m = w.match(/^A power control system holding the inverters to ([\d,.]+ A) or less at this bus(.*?) \(NEC 2020 and later; on an NEC 2017 job only if the inspector accepts it\)$/))) return `Power control holding the inverters to ${m[1]} or less${m[2]} (NEC 2020 on; on 2017 only with the inspector's OK)`;
  if ((m = w.match(/^A bus of ([\d,]+ A) or more \(at least ([\d,.]+ A)(.*)\)$/))) return `A bus of ${m[1]} or more (at least ${m[2]}${m[3]})`;
  if (/^Tap on the supply side/.test(w)) return "Tap on the supply side: its own service checks and the utility's approval";
  if ((m = w.match(/^If every breaker but the main adds up to ([\d,]+ A) or less/))) return `Sum of breakers: fits if all but the main add to ${m[1]} or less`;
  if (/^Move the solar and battery breakers to the far end/.test(w)) return "Move the source breakers to the far end, with the warning label: the 120 percent option fits";
  return w;
}

const stateFill = (st) => `var(--${st === "pass" ? "pass" : st === "fail" ? "fail" : st === "none" ? "ink-2" : "hold"})`;

// The first of `choices` that fits `room` at the node's own size, or none: words are never squeezed.
function fitWords(node, choices, room) {
  node.dataset.max = "0";
  for (const c of choices) {
    setLabel(node, c);
    if (!c || textW(node, Number(node.getAttribute("font-size")) || Number(node.dataset.size) || 14) <= room) return c;
  }
  setLabel(node, "");
  return "";
}

function textW(node, size) {
  try { if (node.isConnected && node.getComputedTextLength) { const w = node.getComputedTextLength(); if (w) return w; } } catch { /* no layout */ }
  return String(node.textContent || "").length * size * 0.56;
}

// ---------- layout ----------

const WIDE = {
  w: 1000, h: 650,
  util: { x: 60, y: 40 }, mainY: 108, busY: 166, busX: [52, 968],
  verdict: { x: 196, y: 44, w: 290 }, ways: { x: 500, y: 26, w: 490, row: 19, wrap: true, lead: 15, top: 18, end: 158 },
  gap: 164, dropMin: 300, loadGap: 56, symS: 1.55, dropY: { brk: 200, inv: 274, src: 362 },
  rowsY: 424, bar: { x: 40, w: 920, y: 506, h: 54, brk: 200 },
  font: { name: 17, val: 15, note: 14.5, small: 14, big: 24 },
};
// On the phone each source's words go in a list under the bar, one row each, keyed by a number beside its
// inverter; under the sources there is no room for them at a size read outdoors.
const TALL = {
  w: 480, h: 1290,
  util: { x: 40, y: 200 }, mainY: 262, busY: 312, busX: [30, 462],
  verdict: { x: 22, y: 38, w: 436 }, ways: { x: 22, y: 1004, w: 436, row: 30, wrap: true, lead: 21, top: 990, end: 1280 },
  gap: 144, dropMin: 240, loadGap: 40, symS: 1.2, dropY: { brk: 346, inv: 406, src: 468 },
  rowsY: 830, rowStep: 56, bar: { x: 22, w: 436, y: 640, h: 48, brk: 70 },
  // On a phone 390 px wide this sheet prints at 0.71: 17 here is 12 px, 19 is 13.5 px.
  font: { name: 18, val: 19, note: 17, small: 17, big: 28 },
};

export default {
  tool: "ess-interconnection",
  question: "Does the battery fit on the bus with the solar?",
  size: [WIDE.w, WIDE.h],
  tall: [TALL.w, TALL.h],
  // On the phone no word is set under the sheet's floor (11 px on a phone 360 px wide); wide is unchanged.
  textFloor: true,
  thumbView: T.THUMB.view,
  knobs: [
    { path: "sources.1.output_amps", label: "Battery inverter output", short: "Battery", unit: "A", min: 10, max: 150, step: 1 },
    { path: "sources.0.count", label: "Solar inverters", short: "Solar", unit: "", min: 1, max: 6, step: 1 },
    { path: "main_amps", label: "Main breaker", short: "Main", unit: "A", options: MAINS },
    { path: "busbar_amps", label: "Bus rating", short: "Bus", unit: "A", options: BUSES },
    { path: "sources_at_opposite_end", label: "Source breakers at the far end", short: "Far end", unit: "", options: ["yes", "no"] },
  ],
  sweep: {
    path: "sources.1.output_amps", label: "Battery inverter output", unit: "A", min: 10, max: 150, step: 1,
    y: (frame) => read(frame).totalA,
    yLabel: "Main + every inverter at 125%", yUnit: "A",
    limit: (frame) => read(frame).lim,
    limitLabel: "The line it is held to",
    state: (frame) => read(frame).worstState,
  },

  headline(frame) {
    const d = read(frame);
    const line = d.supply ? `the ${d.limWords}` : d.at120 ? `${num(d.lim)} A, 120 percent of the ${num(d.bus)} A bus${d.allow120 ? "" : ", if the breakers are at the far end"}` : d.lim === d.bus ? `the ${num(d.bus)} A bus` : `${num(d.lim)} A`;
    const what = d.supply ? "every inverter's output on the supply side" : "the main plus every inverter at 125 percent";
    const held = d.holding.filter((n) => n !== "Sources on the bus" && n !== "Supply-side connection against the service");
    return {
      value: d.total.replace(/ A$/, ""), unit: "A",
      says: `${what}, against ${line}. ${d.verdict}` +
        (held.length ? ` ${STATE_WORDS[d.worstState] || d.worstState}: ${held.join("; ")}.` : "") +
        (d.pcs && d.state !== "pass" ? ` ${pcsSentence(d)}` : ""),
      state: d.worstState,
    };
  },

  caption(frame) {
    const d = read(frame);
    return "One-line: the utility, the main, the bus, and every inverter that backfeeds it on its own breaker, with the loads elsewhere on the bus; each source sits over its own block in the bar below, joined by a dashed lead. " +
      "The bar is the rule's sum as the calculator counts it: the main, each inverter's output, then the 25 percent the rule adds on top of all of them, " +
      `against the one line the calculator holds it to: ${d.supply ? "on a supply-side tap, the service conductors, with no main and no 25 percent" : d.at120 ? "120 percent of the bus" : "the bus"}. Solar is amber, battery blue. The bar's scale is broken inside the main.`;
  },

  describe(frame) {
    const d = read(frame);
    const parts = [`${num(d.bus)} A bus, ${num(d.main)} A main. Source breakers ${d.far ? "at the far end from the main" : "not at the far end"}.`];
    for (const r of d.rows) parts.push(`${r.name}, ${r.kind}: ${r.how} = ${r.amps}${r.given ? ` on ${r.breaker} A breaker${r.count > 1 ? "s" : ""}, breaker check ${STATE_WORDS[r.check] || r.check}` : ", breaker size not given"}.`);
    parts.push(`Counted against the bus: ${d.counted}. Main plus counted: ${d.total}.`);
    for (const o of d.options) parts.push(`${o.text}.`);
    parts.push(d.verdict);
    if (d.pcs && d.state !== "pass") parts.push(pcsSentence(d));
    if (d.ways.length) parts.push(`Ways out: ${d.ways.map(shortWay).join("; ")}.`);
    return parts.join(" ");
  },

  build(stage) {
    if (stage.thumb) return thumbPicture(stage.root, (f) => this.headline(f));
    const tall = stage.layout === "tall";
    const L = tall ? TALL : WIDE;
    const F = L.font;
    const thumb = stage.thumb;
    const root = stage.root;
    root.append(svg("style", { text: STYLE }));
    const topG = group(root, { class: "essi" });
    const layer = { line: group(topG, {}), leads: group(topG, {}), drops: group(topG, {}), bar: group(topG, {}), words: group(topG, {}) };
    const words = (parent, text, o) => (thumb ? null : label(parent, text, o));
    let p = null;
    let shape = null;
    let placedX = null;

    function makeParts(frame) {
      Object.values(layer).forEach(clear);
      const out = {};
      const u = sym.utility(layer.line, { x: L.util.x, y: L.util.y, s: 0.8, cls: "hot-src" });
      const mb = sym.breaker(layer.line, { x: L.util.x, y: L.mainY, s: 1 });
      wire(layer.line, [u.b, mb.a], { hot: true });
      wire(layer.line, [mb.b, [L.util.x, L.busY]], { hot: true });
      out.bus = bus(layer.line, { x1: L.busX[0], y1: L.busY, x2: L.busX[1], y2: L.busY });
      words(layer.words, "Utility", { x: L.util.x + 28, y: L.util.y + 6, size: F.name, cls: "t-name" });
      out.mainText = label(layer.words, "", { x: L.util.x + 20, y: L.mainY + 6, size: thumb ? 22 : F.val, cls: "t-val" });
      out.busText = label(layer.words, "", { x: L.util.x + 20, y: L.busY - 12, size: thumb ? 22 : F.val, cls: "t-name" });
      out.busState = group(layer.words, {});
      out.loads = group(layer.line, {});
      out.loadWord = words(layer.words, "loads", { size: F.note, cls: "t-note", anchor: "middle" });
      const cap = tall ? 3 : 4;
      out.drops = frame.inputs.sources.slice(0, cap).map((_, k) => makeDrop(k));
      const more = frame.inputs.sources.length - out.drops.length;
      out.moreNote = more > 0 ? words(layer.words, `${more} more source row${more > 1 ? "s" : ""} in the answer list`, { x: L.bar.x, y: L.bar.y - 60, size: F.note, cls: "t-note" }) : null;
      makeBar(out);
      return out;
    }

    function makeDrop(k) {
      const g = group(layer.drops, {});
      const art = group(g, { "data-keep-clear": "a source" });
      const t = thumb ? [] : [0, 1, 2].map((n) => label(g, "", { size: n === 0 ? F.name : n === 1 ? F.val : F.note, anchor: "middle", cls: n === 0 ? "t-name" : n === 1 ? "t-val" : "t-note", max: L.gap - 14 }));
      const mark = group(g, {});
      const lead = group(layer.leads, {});
      // On the phone: the number beside the inverter that keys it to its row in the list.
      const tag = tall && !thumb ? label(g, String(k + 1), { size: F.val, anchor: "end", cls: "t-name" }) : null;
      return { g, art, t, mark, lead, tag, k };
    }

    // One source on the one-line: its breaker off the bus, the inverter, the panels or the battery, its words,
    // then a lead straight down to its own block in the bar.
    function drawDrop(dp, row, x, blockX) {
      clear(dp.art);
      const Y = L.dropY, S = L.symS;
      const brk = sym.breaker(dp.art, { x, y: Y.brk, s: 0.9 });
      wire(dp.art, [[x, L.busY], brk.a], { hot: true });
      if (row.count > 1) dp.art.append(svg("rect", { x: x - 20 * S + 9, y: Y.inv - 20 * S - 9, width: 40 * S, height: 40 * S, class: "essi-back" }));
      const inv = sym.inverter(dp.art, { x, y: Y.inv, s: S });
      wire(dp.art, [brk.b, inv.a], { hot: true });
      if (row.kind === "battery") {
        const by = Y.src, cw = 32 * S, ch = 22 * S;
        dp.art.append(svg("rect", { x: x - cw / 2, y: by - ch / 2, width: cw, height: ch, class: "essi-cell" }));
        dp.art.append(svg("rect", { x: x - 6 * S, y: by - ch / 2 - 4 * S, width: 12 * S, height: 4 * S, class: "essi-cell-cap" }));
        dp.art.append(svg("path", { d: `M${x - 10 * S},${by} l${6 * S},0 M${x + 4 * S},${by} l${6 * S},0 M${x + 7 * S},${by - 3 * S} l0,${6 * S}`, class: "sym-line" }));
        wire(dp.art, [inv.b, [x, by - ch / 2 - 4 * S]], {});
      } else {
        const pv = sym.pv(dp.art, { x, y: Y.src - 2, s: S * 0.85, rot: 180 });
        wire(dp.art, [inv.b, pv.b], {});
        if (row.kind === "hybrid") dp.art.append(svg("rect", { x: x + 30 * S, y: Y.src - 8, width: 24, height: 18, class: "essi-cell" }));
      }
      if (!thumb && row.count > 1) label(dp.art, `× ${row.count}`, { x: x + 20 * S + 14, y: Y.inv + 6, size: F.val, cls: "t-val" });
      clear(dp.mark);
      const ty = L.rowsY;
      dp.ty = ty;
      if (dp.tag) attr(dp.tag, { x: x - 20 * S - 10, y: Y.inv + 7 });
      if (dp.t.length && tall) {
        // Its row in the list under the bar: what it puts out, then its breaker and that check's mark.
        const ry = L.rowsY + dp.k * L.rowStep, rx = L.bar.x;
        attr(dp.t[0], { x: rx, y: ry, "text-anchor": "start" });
        fitWords(dp.t[0], [`${dp.k + 1}  ${row.name}: ${row.how} = ${row.amps}`, `${dp.k + 1}  ${row.how} = ${row.amps}`], L.w - 6 - rx);
        attr(dp.t[1], { x: rx, y: ry }); setLabel(dp.t[1], "");
        const say = row.check === "fail" ? `${row.breaker} A breaker: too small` : row.check === "marginal" ? `${row.breaker} A breaker: check its size` : row.given ? `on ${row.breaker} A breaker${row.count > 1 ? "s" : ""}` : "breaker size not given";
        attr(dp.t[2], { x: rx + 40, y: ry + 22, "text-anchor": "start", class: `t ${row.check === "fail" ? "essi-opt-fail" : row.check === "marginal" ? "essi-opt-marginal" : "t-note"}` });
        fitWords(dp.t[2], [say], L.w - 6 - rx - 40);
        stateShape(dp.mark, row.check, { x: rx + 28, y: ry + 17, size: 15 });
      } else if (dp.t.length) {
        attr(dp.t[0], { x, y: ty }); setLabel(dp.t[0], row.name);
        attr(dp.t[1], { x, y: ty + 19 }); setLabel(dp.t[1], `${row.how} = ${row.amps}`);
        // The breaker's words, shorter when the next source's words are close.
        const near = Math.min(...(p.rowXs || []).filter((v) => Math.abs(v - x) > 1).map((v) => Math.abs(v - x)), Infinity);
        const say = (long) => (row.check === "fail" ? `${row.breaker} A${long ? " breaker" : ""}: too small` : row.check === "marginal" ? `${row.breaker} A${long ? " breaker" : ""}: check its size` : row.given ? `on ${row.breaker} A breaker${row.count > 1 ? "s" : ""}` : "breaker size not given");
        attr(dp.t[2], { x: x + 9, y: ty + 38, class: `t ${row.check === "fail" ? "essi-opt-fail" : row.check === "marginal" ? "essi-opt-marginal" : "t-note"}` });
        setLabel(dp.t[2], say(true));
        if (row.check !== "pass" && textW(dp.t[2], F.note) + 40 > near) setLabel(dp.t[2], say(false));
        const w = textW(dp.t[2], F.note);
        stateShape(dp.mark, row.check, { x: x + 9 - w / 2 - 12, y: ty + 33, size: 15 });
      } else {
        stateShape(dp.mark, row.check, { x: x + 40, y: Y.brk, size: 24 });
      }
      // The lead from the source down to its block.
      clear(dp.lead);
      const y0 = (thumb || tall ? Y.src + 34 : ty + 48), yb = L.bar.y;
      const knee1 = Math.max(y0 + 2, yb - (tall ? 52 : 36)), knee2 = Math.max(knee1 + 8, yb - (tall ? 30 : 16));
      const pts = `${x},${y0} ${x},${knee1} ${blockX},${knee2} ${blockX},${yb}`;
      dp.lead.append(svg("polyline", { points: pts, class: "essi-lead-case" }));
      dp.lead.append(svg("polyline", { points: pts, class: `essi-lead-src essi-lead-${row.kind}` }));
    }

    function makeBar(out) {
      const g = layer.bar;
      const B = L.bar;
      const M = {};
      out.m = M;
      M.title = words(g, "What the bus rule counts", { x: B.x, y: B.y - (tall ? 34 : 26), size: F.name, cls: "t-name" });
      g.append(svg("rect", { x: B.x, y: B.y, width: B.w, height: B.h, class: "essi-track" }));
      M.main = svg("rect", { x: B.x, y: B.y, height: B.h, class: "essi-main" });
      g.append(M.main);
      const bx = B.x + B.brk * 0.5;
      // The scale's break inside the main; a supply-side tap has no main on the bar, so no break either.
      M.breaks = group(g, {});
      M.breaks.append(svg("path", { d: `M${bx - 4},${B.y - 2} l8,${B.h * 0.25} l-8,${B.h * 0.25} l8,${B.h * 0.25} l-8,${B.h * 0.25 + 4}`, class: "essi-break" }));
      M.breaks.append(svg("path", { d: `M${bx + 6},${B.y - 2} l8,${B.h * 0.25} l-8,${B.h * 0.25} l8,${B.h * 0.25} l-8,${B.h * 0.25 + 4}`, class: "essi-break" }));
      M.blocks = group(g, {});
      M.extra = svg("rect", { y: B.y, height: B.h, class: "essi-extra" });
      g.append(M.extra);
      M.over = svg("rect", { y: B.y - 4, height: B.h + 8, class: "essi-over" });
      g.append(M.over);
      M.lim100 = svg("line", { y1: B.y - 8, y2: B.y + B.h + 10, class: "essi-lim" });
      M.lim120 = svg("line", { y1: B.y - 8, y2: B.y + B.h + 10, class: "essi-lim essi-lim-120" });
      g.append(M.lim100, M.lim120);
      M.room = svg("path", { class: "essi-room" });
      g.append(M.room);
      M.mainIn = label(g, "", { x: B.x + B.brk * 0.5 + 18, y: B.y + B.h / 2 + 6, size: thumb ? 22 : F.val, cls: "t", anchor: "start" });
      M.mainIn.setAttribute("style", "fill: #fff; font-weight: 600");
      M.tags = group(g, {});
      M.total = label(g, "", { size: thumb ? 56 : tall ? 20 : F.big, cls: "t-big" });
      M.t100 = words(g, "", { y: B.y + B.h + 30, size: F.small, anchor: "middle", cls: "t-val" });
      M.t120 = words(g, "", { y: B.y + B.h + 30, size: F.small, anchor: "middle", cls: "t-val" });
      M.s100 = group(g, {});
      M.s120 = group(g, {});
      M.sSum = group(g, {});
      M.tSum = words(g, "", { size: F.small, cls: "t-val" });
      M.roomT = words(g, "", { size: F.small, cls: "t essi-room-t" });
      M.vShape = group(g, {});
      M.vWord = label(g, "", { size: thumb ? 64 : 28, cls: "t-big verdict-word" });
      M.vLine = words(g, "", { size: F.val, cls: "t-val", max: L.verdict.w });
      M.vWhy = words(g, "", { size: F.small, cls: "t-note", max: L.verdict.w });
      M.vWhy2 = words(g, "", { size: F.small, cls: "t-note", max: L.verdict.w });
      M.vWhy3 = tall ? words(g, "", { size: F.small, cls: "t-note", max: L.verdict.w }) : null;
      M.vLine2 = tall ? words(g, "", { size: F.val, cls: "t-val", max: L.verdict.w }) : null;
      M.waysHead = words(g, "", { size: F.val, cls: "t-name" });
      M.ways = thumb ? [] : [0, 1, 2, 3, 4, 5].map(() => ({ n: label(g, "", { size: F.small, cls: "t essi-num" }), t: label(g, "", { size: F.small, cls: "t-note" }), t2: label(g, "", { size: F.small, cls: "t-note" }), t3: label(g, "", { size: F.small, cls: "t-note" }) }));
    }

    // Pixels only. Below `start` the bar is drawn short and broken; above it every amp gets the same width.
    function scaleOf(d) {
      const B = L.bar;
      const start = d.supply ? 0 : Math.max(0, Math.min(d.main, d.bus) - 60);
      // Pixels only: past the counted sum, its line, and the sources' blocks as drawn.
      const drawnEnd = d.barMain + d.rows.reduce((t, r) => t + r.ampsA, 0);
      const end = Math.max(d.totalA, d.lim || 0, d.barMain, d.supply ? 0 : d.bus, drawnEnd);
      const reserve = thumb ? 190 : tall ? 76 : 96;
      const k = (B.w - B.brk - reserve) / Math.max(1, end - start);
      return (a) => (a <= start ? B.x + (Math.max(0, a) / Math.max(1, start)) * B.brk : B.x + B.brk + (a - start) * k);
    }

    // Where each source's block sits in the bar, and where its drop goes on the one-line: over its block,
    // pushed apart only as far as the words under each need.
    function placesOf(d, x) {
      let at = d.barMain;
      const blocks = d.rows.map((r) => { const x0 = x(at), x1 = x(at + r.ampsA); at += r.ampsA; return { x0, x1, cx: (x0 + x1) / 2 }; });
      const n = p.drops.length;
      const want = blocks.slice(0, n).map((b) => b.cx);
      const xs = want.slice();
      for (let k = 1; k < n; k++) xs[k] = Math.max(xs[k], xs[k - 1] + L.gap);
      const shift = (xs.reduce((s, v) => s + v, 0) - want.reduce((s, v) => s + v, 0)) / Math.max(1, n);
      for (let k = 0; k < n; k++) xs[k] -= shift;
      const lo = d.far ? L.dropMin : L.util.x + L.gap * 0.7, hi = L.w - L.gap / 2 - 4;
      if (n && xs[0] < lo) { const s = lo - xs[0]; for (let k = 0; k < n; k++) xs[k] += s; }
      if (n && xs[n - 1] > hi) { const s = xs[n - 1] - hi; for (let k = 0; k < n; k++) xs[k] -= s; }
      return { blocks, xs, end: x(at) };
    }

    function fillBar(frame, d, x, places, leads) {
      const M = p.m, B = L.bar;
      const limit = d.lim;
      tween(M.main, { width: Math.max(0, x(d.barMain) - B.x) }, frame);
      attr(M.breaks, { visibility: d.supply ? "hidden" : "visible" });
      // Words in a stretch of a block that the limit line does not cross: the wider side of it.
      const limX = limit !== null ? x(limit) : null;
      const clearRun = (a, b) => (limX !== null && limX > a + 2 && limX < b - 2 ? (limX - a >= b - limX ? [a, limX - 5] : [limX + 5, b]) : [a, b]);
      const mr = clearRun(B.x + B.brk * 0.5 + 18, x(d.main));
      attr(M.mainIn, { x: mr[0] + (mr[0] > B.x + B.brk * 0.5 + 18 ? 4 : 0) });
      if (tall && !thumb) fitWords(M.mainIn, d.supply ? [""] : [`main ${num(d.main)} A`, `${num(d.main)} A`], mr[1] - 8 - mr[0]);
      else setLabel(M.mainIn, thumb || d.supply ? "" : `main ${num(d.main)} A`, Math.max(40, mr[1] - 8 - mr[0]));
      clear(M.blocks); clear(M.tags);
      d.rows.forEach((r, k) => {
        const b = places.blocks[k];
        M.blocks.append(svg("rect", { x: b.x0, y: B.y, width: Math.max(0, b.x1 - b.x0), height: B.h, class: `essi-${r.kind}` }));
        // The amps inside the block when they fit; the name and the sum are on the drop above it.
        if (!thumb) {
          const [a0, a1] = clearRun(b.x0, b.x1);
          const t = label(M.tags, r.amps, { x: (a0 + a1) / 2, y: B.y + B.h / 2 + 5, size: F.small, anchor: "middle", cls: "t-val" });
          if (textW(t, F.small) + 8 > a1 - a0) t.remove();
        }
      });
      const e0 = places.end, e1 = x(d.totalA);
      tween(M.extra, { x: e0, width: Math.max(0, e1 - e0) }, frame);
      const over = d.limState === "fail" && limit !== null && d.totalA > limit;
      attr(M.over, { visibility: over ? "visible" : "hidden" });
      tween(M.over, { x: x(limit), width: over ? Math.max(0, x(d.totalA) - x(limit)) : 0 }, frame);
      // The 25 percent the rule adds: a short lead up from its block, the words beside the top of it, clear
      // of the leads coming down from the sources.
      if (!thumb && !d.supply) {
        const cx = (e0 + e1) / 2, ly = B.y - 22;
        M.tags.append(svg("line", { x1: cx, y1: B.y, x2: cx, y2: ly, class: "essi-lead" }));
        // To the right of its lead, where no source lead comes down; squeezed a little at the sheet's edge.
        // Past every source lead that reaches this far right, with a short tie back to its own lead.
        const reach = leads.map(([a, b]) => Math.max(a, b)).filter((v) => v > cx - 7);
        const t0 = Math.max(cx + 7, ...reach.map((v) => v + 10));
        if (t0 > cx + 7) M.tags.append(svg("line", { x1: cx, y1: ly, x2: t0 - 4, y2: ly, class: "essi-lead" }));
        const t = label(M.tags, "+25 percent the rule adds", { x: t0, y: ly + 5, size: F.small, cls: "t-val" });
        const avail = L.w - 6 - t0;
        if (tall) fitWords(t, ["+25 percent the rule adds", "+25 percent"], avail);
        else if (textW(t, F.small) > avail) {
          if (avail >= 110) setLabel(t, "+25 percent the rule adds", avail);
          else if (avail >= 70) setLabel(t, "+25 percent", avail);
          else setLabel(t, avail >= 34 ? "+25%" : "", avail);
        }
      }
      // The bar's name, at its left, unless a source lead comes down through it.
      if (M.title) {
        const tw = textW(M.title, F.name);
        const clash = leads.some(([a, b]) => Math.min(a, b) < B.x + tw + 26);
        attr(M.title, { visibility: clash ? "hidden" : "visible" });
      }
      // Only the line the tool holds the sum to, with that option's own mark.
      attr(M.lim100, { visibility: "hidden" });
      if (d.lim !== null) attr(M.lim120, { x1: x(d.lim), x2: x(d.lim), visibility: "visible", class: d.at120 ? "essi-lim essi-lim-120" : "essi-lim" });
      else attr(M.lim120, { visibility: "hidden" });
      clear(M.s100); clear(M.s120); clear(M.sSum);
      if (M.t100) {
        const ty = B.y + B.h + 30;
        setLabel(M.t100, "");
        attr(M.t120, { x: d.lim !== null ? x(d.lim) + 10 : 0, y: ty, "text-anchor": "middle" });
        setLabel(M.t120, d.lim !== null ? d.limWords : "");
        const w = textW(M.t120, F.small);
        if (d.lim !== null && x(d.lim) + 10 + w / 2 > L.w - 6) attr(M.t120, { "text-anchor": "end", x: L.w - 6 });
        if (d.lim !== null && x(d.lim) + 10 - w / 2 - 14 < B.x) attr(M.t120, { "text-anchor": "start", x: B.x + 16 });
        const a = M.t120.getAttribute("text-anchor"), nx = Number(M.t120.getAttribute("x"));
        const left = a === "end" ? nx - w : a === "middle" ? nx - w / 2 : nx;
        if (d.lim !== null) stateShape(M.s120, d.limState, { x: left - 12, y: ty - 5, size: 15 });
        // The sum-of-breakers option has no line on the bar: its mark only when the tool worked it.
        if (d.oSum && d.oSum.state !== "none") {
          // On the limit's row at the left when it is clear; else under it.
          const limLeft = d.lim !== null ? left - 14 : L.w;
          const roomBelow = d.pcs && d.state !== "pass" ? (tall ? 112 : 64) : (tall ? 112 : 52);
          const sy = limLeft > B.x + 160 ? ty : B.y + B.h + roomBelow;
          stateShape(M.sSum, d.oSum.state, { x: B.x + 8, y: sy - 5, size: 15 });
          attr(M.tSum, { x: B.x + 22, y: sy }); setLabel(M.tSum, "sum of breakers");
        } else setLabel(M.tSum, "");
      }
      // The total, just past the end of what is counted.
      const tx = Math.max(x(d.totalA), e0, d.lim !== null ? x(d.lim) : 0) + 8;
      attr(M.total, { x: tx, y: B.y + B.h / 2 + 8, "text-anchor": "start" });
      setLabel(M.total, d.total, B.x + B.w - 4 - tx);
      // The room above the main, where a power control setting would have to fit, when the tool offers one.
      // The words run under the bracket from its left end; past the sheet they end at its right end.
      if (d.pcs && d.state !== "pass" && !thumb && limit !== null && (d.at120 || !d.pcsFar) && x(limit) > x(d.main) + 8) {
        const ya = B.y + B.h + (tall ? 58 : 50);
        attr(M.room, { d: `M${x(d.main)},${ya - 8} l0,8 L${x(limit)},${ya} l0,-8`, visibility: "visible" });
        // It fits here only when nothing else fails; otherwise the bracket shows the room and claims nothing.
        const clean = d.rows.every((r) => r.check === "pass" || r.check === "none") && d.busState !== "fail";
        const text = clean ? `power control holding the inverters to ${d.pcs} or less fits here` : `room for power control holding the inverters to ${d.pcs} or less`;
        attr(M.roomT, { x: x(d.main), y: ya + 19, "text-anchor": "start", visibility: "visible" });
        if (tall) {
          attr(M.roomT, { x: B.x });
          fitWords(M.roomT, [text, clean ? `power control at ${d.pcs} or less fits here` : `room for power control at ${d.pcs} or less`], L.w - 6 - B.x);
        } else setLabel(M.roomT, text);
        const w = textW(M.roomT, F.small);
        if (!tall && x(d.main) + w > L.w - 6) {
          if (x(limit) - w >= B.x) attr(M.roomT, { x: x(limit), "text-anchor": "end" });
          else { attr(M.roomT, { x: B.x }); setLabel(M.roomT, text, L.w - 6 - B.x); }
        }
      } else {
        attr(M.room, { visibility: "hidden" });
        if (M.roomT) { attr(M.roomT, { visibility: "hidden" }); setLabel(M.roomT, ""); }
      }
    }

    function fillWords(d) {
      const M = p.m, V = L.verdict;
      clear(M.vShape);
      const size = thumb ? 64 : 28;
      const st = d.worstState;
      stateShape(M.vShape, st, { x: V.x + size * 0.48, y: V.y, size: size * 0.96 });
      attr(M.vWord, { x: V.x + size * 1.15, y: V.y + size * 0.36, style: `fill: ${stateFill(st)}` });
      setLabel(M.vWord, STATE_WORDS[st] || st.toUpperCase());
      const vText = d.verdict.replace(" (see FAILED)", "");
      // On the phone the verdict may take two lines and the checks three, at full size; the picture starts under.
      let vy = V.y + 36;
      if (M.vLine && tall) {
        const [l1, l2] = wrapLines(M.vLine, vText, V.w, 2);
        attr(M.vLine, { x: V.x, y: vy }); setLabel(M.vLine, l1 || "", V.w);
        attr(M.vLine2, { x: V.x, y: vy + 22 }); setLabel(M.vLine2, l2 || "", V.w);
        vy += l2 ? 22 : 0;
      } else if (M.vLine) { attr(M.vLine, { x: V.x, y: vy }); setLabel(M.vLine, vText); }
      // Which of the tool's checks set that word.
      if (M.vWhy) {
        const why = d.holding.length ? `${STATE_WORDS[st] || st}: ${d.holding.join("; ")}` : "";
        // Up to two lines; the utility sits under them.
        const [w1, w2, w3] = why ? wrapLines(M.vWhy, why, V.w, tall ? 3 : 2) : ["", "", ""];
        attr(M.vWhy, { x: V.x, y: tall ? vy + 22 : V.y + 55 }); setLabel(M.vWhy, w1 || "", V.w);
        attr(M.vWhy2, { x: V.x, y: tall ? vy + 42 : V.y + 71 }); setLabel(M.vWhy2, w2 || "", V.w);
        if (M.vWhy3) { attr(M.vWhy3, { x: V.x, y: vy + 62 }); setLabel(M.vWhy3, w3 || "", V.w); }
      }
      if (!M.ways.length) return;
      const W = L.ways;
      const ways = d.ways.map(shortWay);
      // On a phone a way too long for the line wraps to a second line at the same size instead of being
      // squeezed; the list then starts higher, into the clear space over it, so it still ends on the sheet.
      const room = W.w - 15;
      const lines = ways.map((s, k) => (W.wrap && M.ways[k] ? wrapLines(M.ways[k].t, s, room) : [s]));
      const height = lines.reduce((h, l) => h + W.row + (l.length - 1) * W.lead, 0);
      const y0 = W.wrap ? Math.max(W.top, Math.min(W.y, W.end - 21 - height)) : W.y;
      attr(M.waysHead, { x: W.x, y: y0 });
      setLabel(M.waysHead, ways.length ? "Ways out the calculator gives" : "");
      let y = y0 + 21;
      // The last line stays over whatever is drawn under the list: a list too long for its place closes the
      // space between its items, never past one plain line.
      const over = height - W.row - (W.end - y);
      const row = W.wrap && lines.length > 1 && over > 0 ? Math.max(W.lead, W.row - over / (lines.length - 1)) : W.row;
      M.ways.forEach((w, k) => {
        const [a, b, c] = lines[k] || [""];
        attr(w.n, { x: W.x, y }); attr(w.t, { x: W.x + 15, y }); attr(w.t2, { x: W.x + 15, y: y + W.lead }); attr(w.t3, { x: W.x + 15, y: y + 2 * W.lead });
        setLabel(w.n, ways[k] ? String(k + 1) : "");
        setLabel(w.t, a || "", room);
        setLabel(w.t2, b || "", room);
        setLabel(w.t3, c || "", room);
        y += row + ((lines[k] || [""]).length - 1) * W.lead;
      });
    }

    return (frame) => {
      const i = frame.inputs;
      const key = JSON.stringify([(i.sources || []).length, tall, thumb]);
      if (key !== shape) { p = makeParts(frame); shape = key; placedX = null; }
      const d = read(frame);
      setLabel(p.mainText, `${num(d.main)} A main`);
      setLabel(p.busText, `${num(d.bus)} A bus`);
      clear(p.busState);
      if (d.busState === "fail") stateShape(p.busState, "fail", { x: L.util.x - 18, y: L.mainY, size: 18 });
      const x = scaleOf(d);
      p.rowsNow = d.rows;
      const places = placesOf(d, x);
      const n = p.drops.length;
      const xs = places.xs, bxs = places.blocks.slice(0, n).map((b) => b.cx);
      p.rowXs = xs.slice(0, n);
      const from = placedX && placedX.length === n ? placedX : null;
      const go = (f) => p.drops.forEach((dp, k) => {
        const a = from ? from[k] : [xs[k], bxs[k]];
        drawDrop(dp, p.rowsNow[k], a[0] + (xs[k] - a[0]) * f, a[1] + (bxs[k] - a[1]) * f);
      });
      const moved = from && from.some((v, k) => Math.abs(v[0] - xs[k]) > 0.5 || Math.abs(v[1] - bxs[k]) > 0.5);
      if (moved && animate(frame)) tweenValue(p, 0, 1, frame, go, 260);
      else tweenValue(p, 1, 1, frame, go, 260); // stops any slide still running
      placedX = xs.map((v, k) => [v, bxs[k]]);
      // The bus runs to the sources when they sit at its far end; otherwise on past them to the loads.
      const last = n ? xs[n - 1] : L.busX[1];
      attr(p.bus, { x2: d.far ? Math.min(L.busX[1], last + 44) : L.busX[1] });
      clear(p.loads);
      let loadsX;
      if (d.far) {
        const a = L.util.x + 64, b = (n ? xs[0] : L.busX[1]) - L.gap / 2 - 10;
        const sp = Math.max(24, Math.min(L.loadGap, (b - a) / 2));
        loadsX = [a, a + sp, a + 2 * sp];
      } else {
        const b = L.busX[1] - 12, a = last + L.gap / 2 + 10;
        const sp = Math.max(24, Math.min(L.loadGap, (b - a) / 2));
        loadsX = [b - 2 * sp, b - sp, b];
      }
      for (const lx of loadsX) {
        wire(p.loads, [[lx, L.busY], [lx, L.busY + 26]], { hot: true });
        loadMarker(p.loads, { x: lx, y: L.busY + 32, s: 0.9 });
      }
      if (p.loadWord) attr(p.loadWord, { x: loadsX[1], y: L.busY + 62 });
      fillBar(frame, d, x, places, xs.map((v, k) => [v, bxs[k]]));
      fillWords(d);
      root.setAttribute("data-state", d.worstState);
    };
  },
};

// ---------- the home page's thumbnail ----------
// One bold subject and the card's figure, on the kit's shared frame (kit/thumb.js), with no other words.
import * as T from "../kit/thumb.js";

function thumbPicture(root, headline) {
  const t = T.frame(root), d = T.draw(t.art);
  // One bus shared by the main, the solar and the battery, and their total against the bus.
  d("line", { x1: 40, y1: 44, x2: 448, y2: 44, style: { stroke: "var(--amber)", "stroke-width": 12 } });
  T.breakerFace(t.art, { x: 22, y: 20, w: 40, h: 48 });
  T.module(t.art, { x: 214, y: 64, w: 66, h: 46, cols: 3, rows: 2 });
  d("line", { x1: 247, y1: 50, x2: 247, y2: 64, style: { stroke: "var(--ink)", "stroke-width": 5 } });
  d("line", { x1: 380, y1: 50, x2: 380, y2: 66, style: { stroke: "var(--ink)", "stroke-width": 5 } });
  d("rect", { x: 346, y: 66, width: 68, height: 48, rx: 4, style: T.ink(3, "#d5dee9") });
  d("rect", { x: 358, y: 80, width: 36, height: 20, rx: 2, style: T.ink(2.5, "var(--pass)") });
  d("rect", { x: 394, y: 85, width: 6, height: 10, style: { fill: "var(--ink)" } });
  const bars = T.group(t.art, {});
  return (f) => {
    T.clear(bars);
    const h = headline(f);
    const options = String(T.maybe(f.result, ["answer", "options"], "")).split(";").map((s) => s.trim());
    const at = options.find((s) => s.startsWith("120 percent")) || options.find((s) => s.includes("against")) || "";
    const value = T.n(h.value), limit = at.includes("against") ? T.numberAfter(at, "against") : null;
    T.bar(bars, { x: 22, y: 142, w: 436, h: 44, value, limit, scale: Math.max(value, limit || 0) * 1.08 || 1, state: h.state === "fail" ? "fail" : "pass" });
    t.figure(`${h.value} ${h.unit}`.trim(), h.state);
  };
}
