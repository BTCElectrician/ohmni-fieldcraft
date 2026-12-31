// Card 01, transformer sizing: from the load in amps to the next size on the list.
// See: the dry-type unit the tool lands on, cut away to its core, three coils (one coil pair on a single-phase job)
// and the wiring space under them.
// Both sets of conductors come in low through the sides, below the coils and out of the rising warm air: the
// primary in the left side and up onto H1 H2 H3, the secondary down from X1 X2 X3 and out the right side to the load,
// its nameplate gauge filled to the load; beside it every size on the list standing on the floor, the smaller ones
// overflowing, each with the most load current it carries, read off the sweep's own runs.
// Decide: which size goes on the order (a candidate to confirm), and how much room it leaves over the load.
// Every number on this drawing is an input or is read out of the transformer-capacity tool's own result.

import { svg, group, clear, pick, maybe, label, setLabel, attr, tween, stateShape, system } from "../kit/stage.js";

const FLAGS = {
  unbalanced_load: "unbalanced load", motor_starting: "motor starting current",
  nonlinear_load: "nonlinear load", special_requirements: "special job requirements",
};

// ---------- knobs: the tool wants numbers as decimal strings and true/false; people want amps, percent, yes/no ----------

// The load knob is in amps. A load given in kVA leaves it blank, and turning it gives the load in amps instead.
const LOAD = {
  get: (i) => (maybe(i, ["load", "basis"], "current_a") === "current_a" ? Number(maybe(i, ["load", "value"], 0)) : null),
  set: (i, v) => { i.load.basis = "current_a"; i.load.value = String(v); return i; },
};
const SPARE = {
  get: (i) => Math.round(Number(i.reserve_fraction || 0) * 1000) / 10,
  set: (i, v) => { i.reserve_fraction = String(Number((Number(v) / 100).toFixed(4))); return i; },
};
const yesNo = (key) => ({
  get: (i) => (maybe(i, ["application", key], false) === true ? "yes" : "no"),
  set: (i, v) => { i.application[key] = v === "yes" || v === true; return i; },
});

// ---------- reading the tool's answer ----------

// The worksheet's headline figures, already shortened by the tool to two places.
const sheet = (r, re) => ((String(r.worksheet || "").match(re) || [])[1] || "");

function read(frame) {
  const i = frame.inputs;
  const r = frame.result;
  const a = pick(r, "answer");
  const ratings = (maybe(i, ["candidates", "ratings_kva"], []) || []).map(String);
  const candidate = maybe(a, ["candidate_kva"], null);
  // The worksheet is Markdown: a typed 175.5 comes back as 175\.5, so its escapes are taken off for the drawing.
  const pathLine = ((String(r.worksheet || "").match(/- Apparent power = ([^\n]+?) = [\d.]+ kVA\./) || [])[1] || "").replace(/\\(.)/g, "$1");
  return {
    i, a, ratings, candidate: candidate === null ? null : String(candidate),
    reasons: maybe(a, ["reasons"], []) || [],
    loadText: sheet(r, /- Load: \*\*([\d.,]+ kVA)\*\*/),
    needText: sheet(r, /spare capacity: \*\*([\d.,]+ kVA)\*\*/),
    pathLine,
    loadKva: Number(maybe(a, ["load", "apparent_power_kva"], NaN)),
    needKva: Number(maybe(a, ["required_capacity_kva"], NaN)),
    sparePct: SPARE.get(i),
    spared: Number(i.reserve_fraction || 0) > 0,
    amps: maybe(i, ["load", "value"], ""),
    basis: maybe(i, ["load", "basis"], ""),
    volts: maybe(i, ["load", "voltage_v"], i.secondary_voltage_v),
    three: i.system === "balanced_three_phase",
    held: maybe(a, ["disposition"], "") === "withheld" || candidate === null,
  };
}

const UNIT = { current_a: "A", apparent_power_kva: "kVA", real_power_kw: "kW" };
const loadWords = (d) => `${d.amps} ${UNIT[d.basis] || ""} at ${d.volts} V${d.three ? ", three-phase" : ", single-phase"}`;
const reasonWords = (d) => d.reasons.map((s) => {
  const m = String(s).match(/^(\w+): unsupported condition (present|unknown)/);
  if (m && FLAGS[m[1]]) return `${FLAGS[m[1]]} ${m[2] === "present" ? "present" : "not answered"}`;
  // The sentence's own full stop goes: the caller closes the line.
  return String(s).replace(/\.\s*$/, "");
}).join("; ");

// From the sweep's own runs: how far each size on the list carries the load. A size "carries" the largest swept
// current that came back with it; "up to" only where the next run, one step on, came back with another answer.
function reach(frame, ratings) {
  const sw = frame.sweep;
  if (!sw || !sw.points || !sw.points.length) return null;
  const pts = sw.points.filter((p) => p.result && p.result.ok).map((p) => ({ x: p.x, c: maybe(p.result, ["answer", "candidate_kva"], null) }))
    .sort((m, n) => m.x - n.x);
  const out = {};
  for (const kva of ratings) {
    let last = -1;
    pts.forEach((p, k) => { if (p.c !== null && String(p.c) === kva) last = k; });
    if (last < 0) continue;
    const next = pts[last + 1];
    const step = next ? next.x - pts[last].x : Infinity;
    out[kva] = { x: pts[last].x, pinned: next && step <= 1.0001 };
  }
  return out;
}

// ---------- layout ----------
// Wide is 1000 x 650: the unit on the left, drawn in local units (front face 360 x 480) and scaled; on the right
// the load it feeds, one line of the tool's working, and the floor of sizes filling the rest. Tall is 480 x 920
// for a phone: the working, the unit, the floor, top to bottom.

const WIDE = {
  w: 1000, h: 650, unit: { x: 46, y: 172, s: 0.86 },
  work: { x: 476, y: 160, w: 510 },
  row: { x0: 470, x1: 990, floor: 566, hMin: 84, hMax: 296, note: 208 },
  font: { val: 20, note: 16, fine: 15, work: 18, rowNum: 17, reach: 19, mark: 17 },
};
const TALL = {
  w: 480, h: 920, unit: { x: 34, y: 172, s: 0.7 },
  work: { x: 14, y: 34, w: 452 },
  row: { x0: 10, x1: 470, floor: 852, hMin: 70, hMax: 220, note: 588 },
  // A 390 px phone draws this sheet at about 0.71 and the unit at 0.7 of that: words on the sheet are 16 units
  // or more (11 px), and inside the unit the tags are 23 and the gauge's figures 26.5 (13 px).
  font: { val: 19, note: 16, fine: 16, work: 16.5, rowNum: 16, reach: 16, mark: 26.5 },
  inUnit: { tagW: 40, tagH: 28, tag: 23, tagBase: 21.5, plateH: 44, gaugeY: 356, plateSmall: false, louvresLow: false },
};

// The unit, in its own units: front face 360 wide, 480 tall, the side and top going back 70 right and 45 up.
// The window shows the core and coils and, under them, the wiring space the conductors come into.
const U = { w: 360, h: 480, dx: 70, dy: -45, cut: { x: 22, y: 32, w: 316, h: 266 }, legs: [80, 180, 280] };

export default {
  tool: "transformer-capacity",
  question: "Which transformer size carries this load?",
  size: [WIDE.w, WIDE.h],
  thumbView: T.THUMB.view,
  tall: [TALL.w, TALL.h],
  knobs: [
    { path: LOAD, label: "Load, line current", short: "Load", unit: "A", min: 10, max: 1400, step: 1 },
    { path: SPARE, label: "Spare capacity you want over the load", short: "Spare", unit: "%", min: 0, max: 50, step: 5 },
    { path: yesNo("nonlinear_load"), label: "Nonlinear load (drives, LED drivers, IT gear)?", short: "Nonlinear", options: ["no", "yes"] },
    { path: yesNo("motor_starting"), label: "Large motor starting on it?", short: "Motor", options: ["no", "yes"] },
  ],
  sweep: {
    path: LOAD, label: "Load current", unit: "A", min: 10, max: 1400, step: 1,
    // Withheld runs have no size; they sit at zero inside their HOLD band.
    y: (frame) => { const c = maybe(frame.result, ["answer", "candidate_kva"], null); return c === null ? 0 : Number(c); },
    yLabel: "Next size on the list (none while held)", yUnit: "kVA",
    // The tool has no checks here: a size is a candidate (not checked), a withheld size is a hold.
    state: (frame) => (maybe(frame.result, ["answer", "disposition"], "") === "withheld" ? "hold" : "none"),
    // Each size is its own band, so the kit pins every change of size, not only the change to HOLD.
    band: (frame) => {
      const c = maybe(frame.result, ["answer", "candidate_kva"], null);
      return c === null ? "no size" : `${c} kVA`;
    },
  },

  headline(frame) {
    const d = read(frame);
    if (d.held) {
      return { value: "Held", unit: "", word: "WITHHELD", state: "hold",
        says: `${d.loadText || "the load"} from ${loadWords(d)}: no size picked, because ${reasonWords(d) || "the tool held it"}.` };
    }
    const spare = d.spared ? `, ${d.needText} with ${d.sparePct} percent spare,` : "";
    return {
      value: d.candidate, unit: "kVA", word: "CANDIDATE", state: "none",
      says: `next size on the supplied list for ${d.loadText} of load${spare} from ${loadWords(d)}. A capacity candidate, not an approved selection.`,
    };
  },

  caption(frame) {
    const maker = maybe(frame.inputs, ["candidates", "manufacturer"], "");
    return `Not to scale: the cabinets grow with the rating only to tell them apart. Sizes from: ${maker || "the supplied list"}. The winding connection and impedance are not inputs, so no X0 or neutral is drawn. Conductor colours are common practice for the voltage, not an NEC rule.`;
  },

  describe(frame) {
    const d = read(frame);
    const parts = [`Load ${loadWords(d)}, primary ${d.i.primary_voltage_v} V. Supplied sizes: ${d.ratings.join(", ")} kVA.`];
    if (d.loadText) parts.push(`The tool turns it into ${d.loadText}${d.spared ? `, and ${d.needText} with ${d.sparePct} percent spare` : ""}.`);
    if (!d.held) parts.push(`Next size up on the list: ${d.candidate} kVA, a capacity candidate only.`);
    else parts.push(`No size picked: ${reasonWords(d)}.`);
    return parts.join(" ");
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
    const layer = {
      unit: group(root, { class: "tx-unit", transform: `translate(${L.unit.x} ${L.unit.y}) scale(${L.unit.s})` }),
      row: group(root, { class: "tx-row" }),
      words: group(root, { class: "tx-words" }),
    };
    const at = (x, y) => [L.unit.x + x * L.unit.s, L.unit.y + y * L.unit.s];
    let parts = null;
    let key = "";

    // ----- the unit: core, coils, terminals and leads behind a cut-away enclosure -----
    function makeUnit(frame) {
      clear(layer.unit);
      const i = frame.inputs;
      const g = layer.unit;
      const out = {};
      const C = U.cut;
      const pri = system(i.primary_voltage_v, i.system === "balanced_three_phase" ? 3 : 1);
      const sec = system(i.secondary_voltage_v, i.system === "balanced_three_phase" ? 3 : 1);
      const box = group(g, { class: "eq", "data-keep-clear": "the transformer" });
      out.box = box;
      // Core: top and bottom yokes, three legs.
      box.append(svg("rect", { x: 40, y: 42, width: 280, height: 14, class: "eq-base" }));
      box.append(svg("rect", { x: 40, y: 196, width: 280, height: 14, class: "eq-base" }));
      for (const cx of U.legs) box.append(svg("rect", { x: cx - 12, y: 56, width: 24, height: 140, class: "eq-base" }));
      for (let y = 45; y < 56; y += 4) box.append(svg("line", { x1: 42, y1: y, x2: 318, y2: y, class: "eq-seam", opacity: 0.5 }));
      for (let y = 199; y < 210; y += 4) box.append(svg("line", { x1: 42, y1: y, x2: 318, y2: y, class: "eq-seam", opacity: 0.5 }));
      // Coils: copper, wound. Three-phase has a coil on each leg; single-phase one coil pair on the centre leg,
      // with H1 H2 above and X1 X2 below.
      const three = i.system === "balanced_three_phase";
      const mid = U.legs[1];
      const hx = three ? U.legs.map((cx) => cx - 20) : [mid - 24, mid + 24];
      const xx = three ? U.legs.map((cx) => cx + 20) : [mid - 24, mid + 24];
      out.hNames = hx.map((_, k) => `H${k + 1}`).join(" ");
      out.xNames = xx.map((_, k) => `X${k + 1}`).join(" ");
      (three ? U.legs : [mid]).forEach((cx) => {
        box.append(svg("rect", { x: cx - 36, y: 62, width: 72, height: 128, rx: 12, class: "eq-lugs" }));
        for (let y = 71; y < 184; y += 7) box.append(svg("line", { x1: cx - 34, y1: y, x2: cx + 34, y2: y, class: "sym-line", opacity: 0.22 }));
      });
      const ph = ["a", "b", "c"];
      const H = { y: 76 }, X = { y: 178 };
      const IU = L.inUnit || { tagW: 32, tagH: 21, tag: 15, tagBase: 16, plateH: 56, gaugeY: 372, plateSmall: true, louvresLow: true };
      // Primary: in low through the left side into the wiring space, up inside the left wall clear of the core,
      // across above the top yoke and down onto H1 H2 H3. H3 runs outermost and highest, so no lead crosses another.
      const priG = group(box, { class: `wires sys-${pri}` });
      const inside = [36, 31, 26], across = [40, 37, 34], enter = [282, 276, 270];
      hx.forEach((tx, k) => {
        priG.append(svg("polyline", { points: `0,${enter[k]} ${inside[k]},${enter[k]} ${inside[k]},${across[k]} ${tx},${across[k]} ${tx},${H.y}`, class: `wire w-${ph[k]}`, "stroke-width": 4, fill: "none" }));
      });
      // Secondary: down from X1 X2 X3 into the wiring space, across under the bottom yoke, X3 turning highest,
      // then behind the face (dashed, hidden) to a knockout low in the right side.
      const secG = group(box, { class: `wires sys-${sec}` });
      const turn = [244, 236, 228];
      const KO = { x: 395, y: 262 };
      xx.forEach((tx, k) => {
        secG.append(svg("polyline", { points: `${tx},${X.y} ${tx},${turn[k]} ${C.x + C.w},${turn[k]}`, class: `wire w-${ph[k]}`, "stroke-width": 5, fill: "none" }));
      });
      // Terminal tags on the coils.
      hx.forEach((h, k) => {
        const x = xx[k];
        box.append(svg("circle", { cx: h, cy: H.y, r: 5, class: "sym-body" }));
        box.append(svg("circle", { cx: x, cy: X.y, r: 5, class: "sym-body" }));
        box.append(svg("rect", { x: h - 14, y: H.y + 8, width: IU.tagW, height: IU.tagH, rx: 2, class: "eq-nameplate" }));
        box.append(svg("rect", { x: x - 16, y: X.y - 7 - IU.tagH, width: IU.tagW, height: IU.tagH, rx: 2, class: "eq-nameplate" }));
        if (!thumb) {
          label(box, `H${k + 1}`, { x: h - 14 + IU.tagW / 2, y: H.y + 8 + IU.tagBase, size: IU.tag, anchor: "middle", cls: "t-val" });
          label(box, `X${k + 1}`, { x: x - 16 + IU.tagW / 2, y: X.y - 7 - IU.tagH + IU.tagBase, size: IU.tag, anchor: "middle", cls: "t-val" });
        }
      });
      // The enclosure: a front face with the cut-away window, the top and the louvred side.
      const face = `M0,0 H${U.w} V${U.h} H0 Z M${C.x},${C.y} V${C.y + C.h} H${C.x + C.w} V${C.y} Z`;
      box.append(svg("path", { d: face, class: "eq-body", "fill-rule": "evenodd" }));
      box.append(svg("path", { d: `M0,0 L${U.dx},${U.dy} L${U.w + U.dx},${U.dy} L${U.w},0 Z`, class: "eq-cover" }));
      box.append(svg("path", { d: `M${U.w},0 L${U.dx + U.w},${U.dy} L${U.w + U.dx},${U.h + U.dy} L${U.w},${U.h} Z`, class: "eq-cover" }));
      for (let k = 0; k < 7; k++) {
        const y = 40 + k * 14;
        box.append(svg("line", { x1: U.w + 12, y1: y - 4, x2: U.w + U.dx - 12, y2: y - 4 - 0.64 * (U.dx - 24), class: "eq-seam" }));
        const y2 = 336 + k * 14;
        box.append(svg("line", { x1: U.w + 12, y1: y2, x2: U.w + U.dx - 12, y2: y2 - 0.64 * (U.dx - 24), class: "eq-seam" }));
      }
      for (let k = 0; k < 4; k++) {
        box.append(svg("rect", { x: 30, y: 6 + k * 6, width: U.w - 60, height: 3, rx: 1.5, class: "eq-seam" }));
        if (k < 3 && IU.louvresLow) box.append(svg("rect", { x: 30, y: 460 + k * 6, width: U.w - 60, height: 3, rx: 1.5, class: "eq-seam" }));
      }
      box.append(svg("rect", { x: C.x, y: C.y, width: C.w, height: C.h, fill: "none", class: "sym-line", "stroke-dasharray": "7 4" }));
      box.append(svg("rect", { x: -6, y: U.h, width: U.w + 12, height: 14, class: "eq-base" }));
      // The knockouts: the secondary's low in the right side, the primary's low in the left, seen edge on.
      box.append(svg("ellipse", { cx: KO.x, cy: KO.y, rx: 9, ry: 15, class: "eq-device" }));
      box.append(svg("rect", { x: -8, y: enter[2] - 7, width: 8, height: enter[0] - enter[2] + 14, rx: 1, class: "eq-device" }));
      const hid = group(box, { class: `wires sys-${sec}` });
      turn.slice(0, xx.length).forEach((ty, k) => {
        hid.append(svg("polyline", { points: `${C.x + C.w},${ty} ${KO.x - 4},${KO.y - 6 + 6 * k}`, class: `wire w-${ph[k]}`, "stroke-width": 2, "stroke-dasharray": "4 3", fill: "none" }));
      });
      // The runs outside sit apart from the unit's own outline, so words can sit beside the unit: the primary
      // dropping down the left to its knockout, the secondary rising up the right from its knockout to the load.
      const outP = group(g, { class: `wires sys-${pri}` });
      out.priTop = -112;
      const drop = [-36, -28, -20];
      enter.slice(0, hx.length).forEach((ey, k) => {
        outP.append(svg("polyline", { points: `${drop[k]},${out.priTop} ${drop[k]},${ey} -8,${ey}`, class: `wire w-${ph[k]}`, "stroke-width": 6, fill: "none" }));
      });
      const out2 = group(g, { class: `wires sys-${sec}` });
      const rise = [446, 452, 458];
      out.secOut = xx.map((_, k) => {
        const ky = KO.y - 6 + 6 * k, y = -80 + 6 * k;
        out2.append(svg("polyline", { points: `${KO.x + 4},${ky} ${rise[k]},${ky} ${rise[k]},${y} ${U.w + U.dx + 50},${y}`, class: `wire w-${ph[k]}`, "stroke-width": 7, fill: "none" }));
        return y;
      });
      // Nameplate.
      const P = { x: 54, y: 304, w: 252, h: IU.plateH };
      box.append(svg("rect", { x: P.x, y: P.y, width: P.w, height: P.h, rx: 2, class: "eq-nameplate" }));
      out.plateBig = label(box, "", { x: P.x + P.w / 2, y: thumb ? P.y + 46 : P.y + 32, size: thumb ? 44 : 30, anchor: "middle", cls: "t-big eq-name", max: P.w - 12 });
      out.plateSmall = !IU.plateSmall ? null : words(box, "", { x: P.x + P.w / 2, y: P.y + 49, size: 16, anchor: "middle", cls: "t-note", max: P.w - 12 });
      out.held = group(box, {});
      // Gauge: the nameplate's whole width is its rating; the fill is the load, the hatch the spare.
      const G = { x: C.x, y: IU.gaugeY, w: C.w, h: 18 };
      out.gauge = G;
      box.append(svg("rect", { x: G.x, y: G.y, width: G.w, height: G.h, class: "gauge-track" }));
      out.fill = svg("rect", { x: G.x, y: G.y, width: 0, height: G.h, class: "flow-band" });
      out.spare = svg("rect", { x: G.x, y: G.y, width: 0, height: G.h, fill: "url(#hatch-hold)", class: "flow-edge", "stroke-width": 1 });
      out.end = svg("line", { x1: G.x + G.w, y1: G.y - 6, x2: G.x + G.w, y2: G.y + G.h + 6, class: "gauge-tick" });
      box.append(out.fill, out.spare, out.end);
      out.gaugeWords = [0, 1, 2].map(() => ({
        tick: svg("line", { class: "leader-line", x1: G.x, x2: G.x, y1: G.y + G.h, y2: G.y + G.h }),
        a: words(box, "", { size: F.mark, cls: "t-val", max: 220 }),
      }));
      out.gaugeWords.forEach((w) => box.append(w.tick));
      // Words outside the unit, in sheet units.
      const [px, py] = at(-36, out.priTop - 8);
      out.priWords = words(layer.words, "", { x: px, y: py, size: F.note, cls: "t-val", max: 320 });
      const [lx, ly] = at(U.w + U.dx + 56, out.secOut[1]);
      out.loadMark = svg("path", { d: "M0,-12 L14,0 L0,12 Z", class: "sym-body", transform: `translate(${lx} ${ly})` });
      layer.words.append(out.loadMark);
      // On a phone the load's words stack in the narrow strip right of the unit.
      const room = tall ? L.w - lx - 24 : L.w - lx - 30;
      out.loadWords = words(layer.words, "", { x: lx + 20, y: ly + 5, size: F.val, cls: "t-val", max: room });
      out.loadNote = words(layer.words, "", { x: lx + 20, y: ly + F.fine + 9, size: F.fine, cls: "t-note", max: room });
      out.loadNote2 = tall ? words(layer.words, "", { x: lx + 20, y: ly + 2 * F.fine + 12, size: F.fine, cls: "t-note", max: room }) : null;
      return out;
    }

    // ----- one line of the tool's working: the rest is in the answer -----
    function makeWork() {
      return words(layer.words, "", { x: L.work.x, y: L.work.y, size: F.work, cls: "t-val", max: L.work.w });
    }

    // ----- every size on the list on the floor -----
    function makeRow(ratings) {
      clear(layer.row);
      const R = L.row;
      const vals = ratings.map(Number);
      const lo = Math.cbrt(Math.min(...vals)), hi = Math.cbrt(Math.max(...vals));
      const hOf = (v) => R.hMin + (hi > lo ? (Math.cbrt(v) - lo) / (hi - lo) : 1) * (R.hMax - R.hMin);
      const slot = (R.x1 - R.x0) / Math.max(1, ratings.length);
      layer.row.append(svg("line", { x1: R.x0, y1: R.floor, x2: R.x1, y2: R.floor, class: "dim-line" }));
      const note = words(layer.words, "", { x: R.x0, y: R.note, size: F.note, cls: "t-note", max: R.x1 - R.x0 });
      const units = ratings.map((kva, n) => {
        const h = hOf(vals[n]);
        const w = Math.min(slot - 16, h * 0.55);
        const d = w * 0.24;
        const x = R.x0 + slot * n + (slot - w - d) / 2;
        const g = group(layer.row, { class: "eq tx-size", "data-keep-clear": `${kva} kVA` });
        const inner = group(g, {});
        inner.append(svg("path", { d: `M${x + w},${R.floor - h} l${d},${-d * 0.64} v${h} l${-d},${d * 0.64} Z`, class: "eq-cover" }));
        inner.append(svg("path", { d: `M${x},${R.floor - h} l${d},${-d * 0.64} h${w} l${-d},${d * 0.64} Z`, class: "eq-cover" }));
        inner.append(svg("rect", { x, y: R.floor - h, width: w, height: h, class: "eq-body" }));
        const track = { x: x + 4, y: R.floor - h + 8, w: w - 8, h: h - 14 };
        inner.append(svg("rect", { x: track.x, y: track.y, width: track.w, height: track.h, class: "gauge-track" }));
        const f = svg("rect", { x: track.x, width: track.w, y: track.y + track.h, height: 0, class: "flow-band" });
        const over = svg("rect", { x: track.x, width: track.w, y: track.y, height: 0, fill: "url(#hatch-fail)", class: "gauge-over" });
        const ring = svg("rect", { x: x - 5, y: R.floor - h - d * 0.64 - 5, width: w + d + 10, height: h + d * 0.64 + 10, rx: 4, fill: "none", class: "gauge-tick", "stroke-width": 2.6, visibility: "hidden" });
        inner.append(f, over, ring);
        const cx = x + (w + d) / 2;
        const tag = thumb ? null : label(g, kva, { x: cx, y: R.floor + F.rowNum + 5, size: F.rowNum, anchor: "middle", cls: "t-note" });
        const far = thumb ? null : label(g, "", { x: cx, y: R.floor + F.rowNum + F.reach + 11, size: F.reach, anchor: "middle", cls: "t-val", max: slot - 2 });
        return { kva, g, inner, f, over, ring, track, tag, far };
      });
      const unitWord = thumb || tall ? null : label(layer.row, "kVA", { x: R.x0 - 4, y: R.floor + F.rowNum + 5, size: F.fine, anchor: "end", cls: "t-note" });
      if (!thumb && !tall) label(layer.row, "A", { x: R.x0 - 4, y: R.floor + F.rowNum + F.reach + 11, size: F.fine, anchor: "end", cls: "t-note" });
      return { units, note, unitWord };
    }

    return (frame) => {
      const d = read(frame);
      const i = d.i;
      const k = JSON.stringify([d.ratings, i.primary_voltage_v, i.secondary_voltage_v, i.system]);
      if (k !== key) {
        clear(layer.words);
        parts = { unit: makeUnit(frame), work: makeWork(), row: makeRow(d.ratings) };
        key = k;
      }
      const P = parts.unit;

      // The unit.
      put(P.plateBig, d.held ? "— kVA" : `${d.candidate} kVA`);
      put(P.plateSmall, `${i.primary_voltage_v} V to ${i.secondary_voltage_v} V · ${d.three ? "3-phase" : "1-phase"}`);
      clear(P.held);
      if (d.held) stateShape(P.held, "hold", { x: U.w - 24, y: 58, size: 26 });
      put(P.priWords, tall ? `${i.primary_voltage_v} V primary, in low on the left` : `${i.primary_voltage_v} V primary, in low on the left, onto ${P.hNames}`);
      put(P.loadWords, tall ? `${d.amps} ${UNIT[d.basis] || ""}` : `${d.amps} ${UNIT[d.basis] || ""} load at ${d.volts} V`);
      put(P.loadNote, tall ? "load" : `${P.xNames}, out low through the side`);
      put(P.loadNote2, `${d.volts} V`);

      const G = P.gauge;
      const rating = d.held ? NaN : Number(d.candidate);
      const xOf = (kva) => G.x + Math.max(0, Math.min(1, kva / rating)) * G.w;
      const marks = [];
      if (Number.isFinite(rating)) {
        tween(P.fill, { width: xOf(d.loadKva) - G.x }, frame);
        tween(P.spare, { x: xOf(d.loadKva), width: Math.max(0, xOf(d.needKva) - xOf(d.loadKva)) }, frame);
        attr(P.end, { visibility: "visible" });
        marks.push({ x: G.x + G.w, text: `${d.candidate} kVA nameplate`, anchor: "end" });
        marks.push({ x: xOf(d.loadKva), text: `${d.loadText} load`, anchor: "auto" });
        if (d.spared) marks.push({ x: xOf(d.needKva), text: `${d.needText} with spare`, anchor: "auto" });
      } else {
        attr(P.fill, { width: 0 });
        attr(P.spare, { width: 0 });
        attr(P.end, { visibility: "hidden" });
        marks.push({ x: G.x, text: d.loadText ? `${d.loadText} load: no size picked` : "No load figure: no size picked", anchor: "start" });
      }
      P.gaugeWords.forEach((w, n) => {
        const m = marks[n];
        if (!m) { attr(w.tick, { x1: G.x, x2: G.x, y1: G.y + G.h, y2: G.y + G.h }); put(w.a, ""); return; }
        const y = G.y + G.h + F.mark + 3 + n * (F.mark + 3);
        const anchor = m.anchor === "auto" ? (m.x > G.x + G.w * 0.6 ? "end" : "start") : m.anchor;
        attr(w.tick, { x1: m.x, x2: m.x, y1: G.y + G.h, y2: y - 12 });
        if (w.a) { attr(w.a, { x: anchor === "end" ? m.x - 3 : m.x + 3, y, "text-anchor": anchor }); setLabel(w.a, m.text, anchor === "end" ? m.x - G.x : G.x + G.w + 60 - m.x); }
      });

      // The working, as the tool wrote it.
      put(parts.work, d.pathLine ? `${d.pathLine} = ${d.loadText}` : d.loadText ? `Load: ${d.loadText}` : "");

      // The floor: every size filled to the load with spare; those under the candidate overflow.
      const R = parts.row;
      const chosenAt = d.held ? -1 : d.ratings.indexOf(d.candidate);
      const noneCovers = d.held && d.reasons.some((s) => /no supplied candidate covers/.test(s));
      const known = !d.held || noneCovers;
      const far = reach(frame, d.ratings);
      R.units.forEach((u, n) => {
        const r = Number(u.kva);
        const ratio = Number.isFinite(d.needKva) && r > 0 ? d.needKva / r : 0;
        const shown = known ? Math.min(1, ratio) : 0;
        attr(u.f, { y: u.track.y + u.track.h * (1 - shown), height: u.track.h * shown });
        const under = (chosenAt >= 0 && n < chosenAt) || noneCovers;
        const spill = under ? Math.min(24, 6 + Math.max(0, ratio - 1) * 12) : 0;
        attr(u.over, { y: u.track.y - spill, height: spill, visibility: under ? "visible" : "hidden" });
        const chosen = n === chosenAt;
        u.inner.setAttribute("transform", chosen ? "translate(0 -10)" : "");
        attr(u.ring, { visibility: chosen ? "visible" : "hidden" });
        u.g.setAttribute("opacity", under ? "0.7" : "1");
        if (u.tag) u.tag.setAttribute("font-weight", chosen ? "700" : "500");
        if (u.far) {
          const f = far && far[u.kva];
          // A plain figure where the next run, one step on, picked another size; "≥" where the runs have not pinned it.
          setLabel(u.far, f ? `${f.pinned ? "" : "≥"}${f.x}` : "");
        }
      });
      put(R.note, d.held && !noneCovers ? `The sizes on the list${tall ? " in kVA" : ""}: none picked while held`
        : tall ? `Sizes in kVA, filled to ${d.needText}${far ? "; amps each carries" : ""}`
          : `Every size on the list, filled to ${d.needText}${far ? ", and the most load current each carries" : ""}`);

      root.setAttribute("data-state", d.held ? "hold" : "none");
    };
  },
};

// ---------- the home page's thumbnail ----------
// One bold subject and the card's figure, on the kit's shared frame (kit/thumb.js), with no other words.
import * as T from "../kit/thumb.js";

function thumbPicture(root, headline) {
  const t = T.frame(root), d = T.draw(t.art);
  // A dry-type transformer with its front off: three copper coils on the core, in a louvred cabinet.
  d("rect", { x: 136, y: 18, width: 208, height: 172, rx: 4, style: T.ink(3, "#e3eaf3") });
  for (let k = 0; k < 4; k++) d("line", { x1: 158, y1: 30 + k * 7, x2: 322, y2: 30 + k * 7, style: { stroke: "var(--ink-2)", "stroke-width": 2.5 } });
  d("rect", { x: 152, y: 64, width: 176, height: 116, style: { fill: "#3b4a5d" } });
  for (let i = 0; i < 3; i++) {
    const x = 160 + i * 56;
    d("rect", { x, y: 72, width: 48, height: 100, rx: 9, style: T.ink(2.5, "var(--copper)") });
    for (let k = 1; k < 8; k++) d("line", { x1: x + 5, y1: 72 + k * 12.5, x2: x + 43, y2: 72 + k * 12.5, style: { stroke: "color-mix(in srgb, var(--copper) 55%, var(--ink))", "stroke-width": 1.8 } });
  }
  d("rect", { x: 124, y: 188, width: 232, height: 8, style: { fill: "var(--ink)" } });
  return (f) => t.figure(`${T.num(T.pick(f.result, "answer.load.apparent_power_kva"), { digits: 2 })} kVA`, headline(f).state);
}
