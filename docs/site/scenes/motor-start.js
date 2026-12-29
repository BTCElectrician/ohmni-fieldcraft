// Card 05, motor start voltage dip. What to see: one shop room split down the middle, the left half as it is
// running and the right half while the big motor starts, its lights drawn dimmer by the tool's dip, and beside
// the transformer that feeds both, the tool's two figures against the job's own limit. The decision: whether
// the dip fits the limit the engineer set for this job. Both figures are high-side for the transformer alone:
// the maker's quick figure, and the most a motor whose current falls with the voltage can give. Every number
// here is an input or is read out of the motor-start tool's own result. The tool gives one dip while the motor
// starts and no time curve, so nothing here has a time axis.

import { svg, group, pick, label, setLabel, attr, num, wrapLines } from "../kit/stage.js";

// The tool's own figure, rounded to two places the way the answer list under the picture rounds it. Display only.
const shown = (text) => num(text, { digits: 2 });

// Combinations a job sees: motors from a few hundred amps locked-rotor up, dry-type and pad transformers from
// 125 A to 1,200 A on the secondary, impedances from 2.5% to 6.5%. The limit is the job's own number.
// Each is a range, so the card can hold any number read off a nameplate; a number past an end can be typed.
const LRC = { min: 50, max: 2400, step: 10 };
const RATED = { min: 18, max: 1202, step: 1 };
const Z = { min: 1, max: 8, step: 0.05 };
const LIMIT = { min: 2, max: 30, step: 0.5 };

const LIGHT = "#ffe7a8";
let uid = 0;

function read(frame) {
  const a = pick(frame.result, "answer");
  const i = frame.inputs;
  const quick = pick(a, "estimated_drop_percent");
  return {
    quick: quick == null ? null : String(quick),
    falling: String(pick(a, "motor_current_falling_drop_percent")),
    over: pick(a, "estimate_at_least_100_percent") === true,
    state: pick(a, "limit_state"),
    limit: i.limit_percent == null ? null : String(i.limit_percent),
    lrc: String(i.locked_rotor_current_a), rated: String(i.transformer_secondary_rated_current_a), z: String(i.transformer_impedance_percent),
    // The tool's own words: what it says about the limit, and, when the quick figure breaks down, what that means.
    limitWords: toolLine(frame, /^(No limit supplied|The quick figure is at or under|The quick figure is over|The quick figure has broken down|Both figures are over)/),
    broken: (toolLine(frame, /^Quick figure/).match(/so it has broken down: ([^.]+\.)/) || [])[1] || "",
  };
}

// One line of the tool's "## Calculation" list, found by how it starts.
function toolLine(frame, start) {
  const sheet = String(frame.result.worksheet || "");
  const calc = (sheet.split("## Calculation")[1] || "").split("##")[0];
  return calc.split("\n").map((t) => t.replace(/^- /, "").trim()).find((t) => start.test(t)) || "";
}

// The tool's own state against the job's limit; with none given it judges nothing, and nor does the picture.
function stateOf(r) {
  return r.state || "none";
}

// ---------- layout ----------
// Wide 1000 x 650: the room across the top, split at the middle, and under it the transformer, its bus, the
// starting motor and the tool's two figures against the limit. Tall 480 x 820: the same, stacked.

const WIDE = {
  w: 1000, h: 650,
  room: { x: 20, y: 18, w: 960, h: 430, n: 3, fw: 84 },
  xfmr: { x: 40, y: 478, w: 120, h: 132 }, busY: 500, busX2: 620, motor: { x: 470, y: 588, r: 34 },
  text: { x: 650, y: 470, w: 330, bar: 140, lead: 19, startRoom: 90, nameDy: 50, barDy: 62, bh: 20, gap: 30, limitDy: 24,
    title: "Dip at the transformer, transformer only" },
  font: { name: 17, val: 17, fine: 15, half: 19, head: 16, fig: 15, line: 22 },
};
const TALL = {
  w: 480, h: 840,
  room: { x: 10, y: 14, w: 460, h: 440, n: 2, fw: 64 },
  xfmr: { x: 22, y: 480, w: 132, h: 140 }, busY: 506, busX2: 460, motor: { x: 405, y: 588, r: 30 },
  text: { x: 22, y: 650, w: 440, bar: 120, lead: 23, startRoom: 125, nameDy: 60, barDy: 76, bh: 26, gap: 38, limitDy: 30,
    title: "Dip at the transformer only" },
  // On a 390 px phone the tall sheet is drawn at about 0.71 of its units (0.65 at 360 px): small print here is
  // 18 units, 11 px or more; the figures people came for are 21, 13 px or more.
  font: { name: 21, val: 21, fine: 18, half: 22, head: 20, fig: 21, line: 26 },
};

// ---------- drawing pieces ----------

function gradients(root) {
  const id = `ms${uid++}`;
  const d = svg("defs");
  const cone = svg("linearGradient", { id: `${id}-cone`, x1: 0, y1: 0, x2: 0, y2: 1 });
  cone.append(svg("stop", { offset: "0", "stop-color": LIGHT, "stop-opacity": 0.85 }),
    svg("stop", { offset: "0.55", "stop-color": LIGHT, "stop-opacity": 0.32 }),
    svg("stop", { offset: "1", "stop-color": LIGHT, "stop-opacity": 0 }));
  const pool = svg("radialGradient", { id: `${id}-pool`, cx: 0.5, cy: 0.5, r: 0.5 });
  pool.append(svg("stop", { offset: "0", "stop-color": LIGHT, "stop-opacity": 0.75 }),
    svg("stop", { offset: "1", "stop-color": LIGHT, "stop-opacity": 0 }));
  d.append(cone, pool);
  root.prepend(d);
  // Each half of the room keeps its own light: a clip for each, made when the room's size is known.
  const clip = (name, x, y, w, h) => {
    const c = svg("clipPath", { id: `${id}-${name}` });
    c.append(svg("rect", { x, y, width: w, height: h }));
    d.append(c);
    return `url(#${id}-${name})`;
  };
  return { cone: `url(#${id}-cone)`, pool: `url(#${id}-pool)`, clip };
}

// A recessed troffer at the ceiling, the soft cone it throws and the pool it leaves on the floor.
function fixture(g, { x, y, w }, floorY, grad) {
  const glow = group(g, {});
  const spread = w * 0.9;
  glow.append(svg("path", { d: `M${x + 4},${y + 12} L${x + w - 4},${y + 12} L${x + w + spread},${floorY} L${x - spread},${floorY} Z`, fill: grad.cone }));
  glow.append(svg("ellipse", { cx: x + w / 2, cy: floorY - 4, rx: w + spread * 0.9, ry: 20, fill: grad.pool }));
  const body = group(g, { "data-keep-clear": "a light" });
  body.append(svg("rect", { x, y, width: w, height: 12, class: "sym-body" }));
  const lens = svg("rect", { x: x + 5, y: y + 8, width: w - 10, height: 5, style: { fill: LIGHT, stroke: "var(--ink)", "stroke-width": 1 } });
  body.append(lens);
  return { glow, lens };
}

// A workbench with a vise and a toolbox on it, lit from above: its top takes the light's colour.
function bench(g, x, floorY, w) {
  const n = group(g, { "data-keep-clear": "a workbench" });
  const top = floorY - 70;
  const lit = [];
  const face = svg("rect", { x, y: top, width: w, height: 10, style: { stroke: "var(--night)", "stroke-width": 1.2 } });
  lit.push(face);
  n.append(svg("rect", { x: x + 8, y: top + 10, width: 8, height: 60, style: { fill: "var(--night)" } }),
    svg("rect", { x: x + w - 16, y: top + 10, width: 8, height: 60, style: { fill: "var(--night)" } }),
    svg("rect", { x: x + 8, y: top + 44, width: w - 16, height: 5, style: { fill: "var(--night)" } }), face);
  const box = svg("rect", { x: x + w - 64, y: top - 26, width: 44, height: 26, rx: 2, style: { stroke: "var(--night)", "stroke-width": 1.2 } });
  const vise = svg("path", { d: `M${x + 18},${top} v-18 h26 v-8 h8 v26 Z`, style: { stroke: "var(--night)", "stroke-width": 1.2 } });
  lit.push(box, vise);
  n.append(box, vise);
  return lit;
}

export default {
  tool: "motor-start",
  question: "How far do the lights dip when the big motor starts?",
  size: [WIDE.w, WIDE.h],
  tall: [TALL.w, TALL.h],
  thumbView: T.THUMB.view,
  knobs: [
    { path: "locked_rotor_current_a", label: "Motor locked-rotor current", short: "Locked rotor", unit: "A", ...LRC },
    { path: "transformer_secondary_rated_current_a", label: "Transformer rated secondary current", short: "Rated", unit: "A", ...RATED },
    { path: "transformer_impedance_percent", label: "Transformer impedance", short: "Impedance", unit: "%Z", ...Z },
    { path: "limit_percent", label: "The job's own dip limit (not a code number)", short: "Limit", unit: "%", ...LIMIT },
  ],
  // The dip across every locked-rotor current, everything else as set, banded by the tool's own state against the
  // job's limit. The line is the figure with the motor's current falling: it never reaches 100%.
  sweep: {
    path: "locked_rotor_current_a", label: "Locked-rotor current", unit: "A", min: 100, max: 2400, step: 25,
    y: (frame) => Number(read(frame).falling),
    yLabel: "Dip with the motor's current falling", yUnit: "%",
    limit: (frame) => (frame.inputs.limit_percent == null ? null : Number(frame.inputs.limit_percent)),
    limitLabel: "The job's limit", limitUnit: "%",
    state: (frame) => stateOf(read(frame)),
  },

  headline(frame) {
    const r = read(frame);
    // Short: the bars and the caption say the rest, and describe() keeps the tool's full words for screen readers.
    const quick = r.over ? "the maker's quick figure has broken down: this motor is far too big for this transformer."
      : `the maker's quick figure says ${shown(r.quick)}%.`;
    const limit = r.limit ? `the job's ${r.limit}% limit` : "";
    const verdict = {
      fail: r.over ? "It does not pass this estimate." : `Both are over ${limit}.`,
      marginal: `The quick figure is over ${limit}; this one is within it.`,
      pass: `Both are within ${limit}: the transformer's share only.`,
      none: "No limit given, so nothing is judged.",
    }[stateOf(r)];
    const tail = stateOf(r) === "fail" || stateOf(r) === "marginal" ? "Transformer only: a study with the real X/R can come out lower."
      : "Transformer only: not the utility, the wire or other motors running.";
    return {
      value: shown(r.falling), unit: "%",
      says: `dip at the transformer at most; ${quick} ${verdict} ${tail}`,
      state: stateOf(r),
    };
  },

  caption() {
    return "Transformer only. The quick figure is the maker's: locked-rotor current over the transformer's rated secondary current, times its impedance. " +
      "The other lets the motor's current fall as the voltage falls: the most a fixed-impedance motor gives, whatever the X/R; a different X/R gives less. " +
      "Not in either: the utility, the wire to the motor, other motors running. One figure while it starts, no time curve, so none is drawn.";
  },

  describe(frame) {
    const r = read(frame);
    return `A motor with ${r.lrc} A locked-rotor current starts on a transformer rated ${r.rated} A at ${r.z} percent impedance. ` +
      `With its current falling as the voltage falls, the dip at the transformer is at most ${shown(r.falling)} percent. ` +
      (r.over ? `The quick figure has broken down: ${r.broken} ` : `The maker's quick figure says ${shown(r.quick)} percent. `) +
      (r.limit ? `The job's limit is ${r.limit} percent. ` : "") + `${r.limitWords} ` +
      "Transformer only: not the utility, the wire to the motor or other motors running. " +
      "The picture shows the same room running and while the motor starts, the starting half drawn dimmer by the dip.";
  },

  build(stage) {
    if (stage.thumb) return thumbPicture(stage.root, (f) => this.headline(f));
    const tall = stage.layout === "tall";
    const L = tall ? TALL : WIDE;
    const F = L.font;
    const thumb = stage.thumb;
    const root = stage.root;
    const grad = gradients(root);
    const words = (parent, text, o) => (thumb ? null : label(parent, text, o));
    const put = (node, text, max) => { if (node) setLabel(node, text, max); };
    const layer = { back: group(root, {}), lines: group(root, {}), parts: group(root, {}), words: group(root, {}) };
    const p = {};

    // ----- the room, split down the middle -----
    const R = L.room;
    const mid = R.x + R.w / 2;
    const ceil = R.y + 34, floor = R.y + R.h - 12;
    layer.back.append(svg("rect", { x: R.x, y: R.y, width: R.w, height: R.h, rx: 4, style: { fill: "var(--night)" } }));
    layer.back.append(svg("rect", { x: R.x, y: floor, width: R.w, height: R.y + R.h - floor, style: { fill: "var(--night-2)" } }));
    const halves = [0, 1].map((side) => {
      const x0 = side ? mid : R.x, w = R.w / 2;
      const g = group(layer.parts, { "clip-path": grad.clip(`half${side}`, x0, R.y, w, R.h) });
      const lights = group(g, {});
      const inset = (w - R.n * R.fw) / (R.n * 2);
      const fx = [];
      for (let k = 0; k < R.n; k++) fx.push(fixture(lights, { x: x0 + inset + k * (R.fw + 2 * inset), y: ceil, w: R.fw }, floor, grad));
      const lit = bench(g, x0 + w * (tall ? 0.1 : 0.22), floor, w * (tall ? 0.8 : 0.56));
      return { g, fx, lit };
    });
    layer.lines.append(svg("line", { x1: R.x + 6, y1: ceil, x2: R.x + R.w - 6, y2: ceil, style: { stroke: "var(--night-ink-2)", "stroke-width": 2 } }));
    layer.lines.append(svg("line", { x1: mid, y1: R.y, x2: mid, y2: R.y + R.h, style: { stroke: "var(--sheet)", "stroke-width": 4 } }));
    const halfWord = (x, text) => label(layer.words, text, { x, y: R.y + 24, size: thumb ? 40 : F.half, cls: "t-name", anchor: "middle", max: R.w / 2 - 20 });
    const left = halfWord(R.x + R.w / 4, "Running");
    const right = halfWord(mid + R.w / 4, "Motor starting");
    [left, right].forEach((n) => n && n.style.setProperty("fill", "var(--night-ink)"));
    p.warn = [0, 1, 2, 3, 4, 5].map((k) => label(layer.words, "", { x: mid + R.w / 4, y: R.y + R.h * 0.36 + k * (F.val + 8), size: F.val + 1, cls: "t-name", anchor: "middle", max: R.w / 2 - 30 }));
    p.warn.forEach((n) => n.style.setProperty("fill", "var(--night-ink)"));
    p.thumbDip = thumb ? label(layer.words, "", { x: mid + R.w / 4, y: R.y + R.h * 0.52, size: 96, cls: "t-big", anchor: "middle", max: R.w / 2 - 30 }) : null;
    if (p.thumbDip) p.thumbDip.style.setProperty("fill", "var(--night-ink)");

    // ----- under the room: the transformer, its bus, the motor starting on it, and the lights' riser -----
    const X = L.xfmr, M = L.motor;
    const xf = group(layer.parts, { "data-keep-clear": "the transformer" });
    xf.append(svg("rect", { x: X.x, y: X.y, width: X.w, height: X.h, rx: 3, class: "eq-body" }));
    for (const band of [X.y + 12, X.y + X.h - 30]) for (let k = 0; k < 3; k++) xf.append(svg("line", { x1: X.x + 14, y1: band + k * 7, x2: X.x + X.w - 14, y2: band + k * 7, class: "eq-seam" }));
    xf.append(svg("rect", { x: X.x + 10, y: X.y + 38, width: X.w - 20, height: X.h - 80, class: "eq-nameplate" }));
    p.xRated = label(xf, "", { x: X.x + 18, y: X.y + 60, size: F.val, cls: "t-val", max: X.w - 34 });
    p.xZ = label(xf, "", { x: X.x + 18, y: X.y + 60 + F.line, size: F.val, cls: "t-val", max: X.w - 34 });
    const riserX = L.busX2;
    layer.lines.append(svg("line", { x1: X.x + X.w, y1: L.busY, x2: L.busX2, y2: L.busY, class: "bus", style: { "stroke-width": 6 } }));
    layer.lines.append(svg("polyline", { points: `${riserX},${L.busY} ${riserX},${R.y + R.h}`, class: "ol", style: { "stroke-dasharray": "7 5" } }));
    words(layer.words, "to the lights", { x: riserX - 8, y: R.y + R.h + 20, size: F.fine, cls: "t-note", anchor: "end" });
    layer.lines.append(svg("polyline", { points: `${M.x},${L.busY} ${M.x},${M.y - M.r}`, class: "ol" }));
    const mg = group(layer.parts, { "data-keep-clear": "the motor" });
    mg.append(svg("circle", { cx: M.x, cy: M.y, r: M.r, class: "sym-body" }));
    mg.append(svg("text", { x: M.x, y: M.y + M.r * 0.34, class: "t sym-letter", "text-anchor": "middle", "font-size": M.r * 0.95, text: "M" }));
    p.mLrc = label(layer.words, "", { x: M.x - M.r - 12, y: M.y + 6, size: F.val, cls: "t-val", anchor: "end", max: M.x - M.r - X.x - X.w - 24 });
    // The rush: a band from the transformer along the bus and down to the motor, as wide as the starting current
    // on one scale across the knob's range.
    p.band = svg("path", { class: "flow-band" });
    layer.back.append(p.band);

    // ----- the tool's two figures against the job's limit, on one percent scale -----
    const T = L.text;
    // The one honest line about what the dimming is.
    p.note = [0, 1].map((k) => words(layer.words, "", { x: T.x, y: T.y + k * T.lead, size: F.fine, cls: "t-note", max: T.w }));
    words(layer.words, T.title, { x: T.x, y: T.y + T.nameDy, size: F.head, cls: "t-name", max: T.w });
    const gy = T.y + T.barDy, bh = T.bh, gap = T.gap;
    p.bars = group(layer.parts, {});
    p.barWords = [0, 1].map((k) => words(layer.words, "", { x: T.x, y: gy + k * gap + bh - 5, size: F.fig, cls: "t-val", max: T.w }));
    p.limitLine = svg("line", { style: { stroke: "var(--fail)", "stroke-width": 3 } });
    layer.lines.append(p.limitLine);
    p.limitWord = words(layer.words, "", { x: T.x, y: gy + gap + bh + T.limitDy, size: F.fig, cls: "t-val", anchor: "middle", max: T.w });

    return (frame) => {
      const r = read(frame);
      put(p.xRated, `${r.rated} A`);
      put(p.xZ, `${r.z}% Z`);
      put(p.mLrc, `${r.lrc} A starting`);

      // The two bars share one scale, set by the largest of the figures and the limit; a quick figure that has
      // broken down runs to the end, hatched, with no percentage on it. Pixels only.
      const vals = [r.over ? 0 : Number(r.quick), Number(r.falling), r.limit ? Number(r.limit) : 0];
      const most = Math.max(...vals) * 1.08 || 1;
      const len = (v) => (T.bar * v) / most;
      while (p.bars.firstChild) p.bars.firstChild.remove();
      const bar = (k, w, style) => p.bars.append(svg("rect", { x: T.x, y: gy + k * gap, width: Math.max(1, w), height: bh, style }));
      const qLen = r.over ? T.bar : len(Number(r.quick));
      bar(0, qLen, r.over ? { fill: "url(#hatch-fail)", stroke: "var(--fail)", "stroke-width": 1.4 }
        : { fill: "color-mix(in srgb, var(--amber) 35%, var(--sheet))", stroke: "var(--amber)", "stroke-width": 1.6, "stroke-dasharray": "5 3" });
      bar(1, len(Number(r.falling)), { fill: "color-mix(in srgb, var(--blue) 30%, var(--sheet))", stroke: "var(--blue)", "stroke-width": 1.8 });
      const fLen = len(Number(r.falling));
      const lx = r.limit ? T.x + len(Number(r.limit)) : null;
      // Each bar's words sit past its end and past the limit line, so the line crosses no word.
      [qLen, fLen].forEach((w, k) => { if (p.barWords[k]) attr(p.barWords[k], { x: Math.max(T.x + w, lx === null ? 0 : lx) + 8 }); });
      put(p.barWords[0], r.over ? "quick figure: broken down" : `${shown(r.quick)}% quick figure`);
      put(p.barWords[1], `${shown(r.falling)}% current falling`);
      p.limitLine.style.display = r.limit ? "" : "none";
      if (r.limit) {
        attr(p.limitLine, { x1: lx, y1: gy - 6, x2: lx, y2: gy + gap + bh + 6 });
        // Near the left end the words start at the line instead of centring on it, so they stay on the sheet.
        const nearStart = lx - T.x < T.startRoom;
        if (p.limitWord) attr(p.limitWord, { x: nearStart ? lx - 4 : lx, "text-anchor": nearStart ? "start" : "middle" });
      }
      put(p.limitWord, r.limit ? `the job's limit, ${r.limit}%` : "");

      // Brightness in proportion to the voltage left: full at no dip, dark at 100%. Pixels only.
      const bright = Math.max(0, Math.min(1, 1 - Number(r.falling) / 100));
      const dimmed = halves[1];
      dimmed.fx.forEach((f) => {
        f.glow.style.setProperty("opacity", String(bright));
        f.lens.style.setProperty("fill", `color-mix(in srgb, ${LIGHT} ${Math.round(100 * bright)}%, var(--ink-2))`);
      });
      halves.forEach((h, side) => {
        const b = side ? bright : 1;
        h.lit.forEach((n) => n.style.setProperty("fill", `color-mix(in srgb, ${LIGHT} ${Math.round(62 * b)}%, var(--night-2))`));
      });
      put(p.note[0], `The starting half is drawn ${shown(r.falling)}% dimmer:`);
      put(p.note[1], "a picture of the dip, not a lamp result.");
      // When the quick figure breaks down, the tool's own words, large, where the light was.
      const warn = r.over ? ["The quick figure has broken down:", ...(tall ? [r.broken] : r.broken.replace(/ far too big /, " far too big\n").split("\n").map((t) => t.trim()))] : [];
      // Each part wraps to the half room's width on a phone, where one line of it would be squeezed.
      const warned = thumb ? [] : warn.flatMap((t) => wrapLines(p.warn[0], t, R.w / 2 - 30, 4)).slice(0, p.warn.length);
      p.warn.forEach((n, k) => put(n, warned[k] || "", R.w / 2 - 30));
      put(p.thumbDip, `${shown(r.falling)}%`);

      const top = LRC.max;
      const half = 3 + (tall ? 20 : 26) * Math.min(1, Number(r.lrc) / top);
      const x0 = X.x + X.w, yb = L.busY, y2 = M.y - M.r;
      attr(p.band, { d: `M${x0},${yb - half} L${M.x + half},${yb - half} L${M.x + half},${y2} L${M.x - half},${y2} L${M.x - half},${yb + half} L${x0},${yb + half} Z` });
      root.setAttribute("data-state", stateOf(r));
    };
  },
};

// ---------- the home page's thumbnail ----------
// One bold subject and the card's figure, on the kit's shared frame (kit/thumb.js), with no other words.
import * as T from "../kit/thumb.js";

function thumbPicture(root, headline) {
  const t = T.frame(root), d = T.draw(t.art);
  // One shop room at night split down the middle: running on the left, the right while the big motor
  // starts, its lights dimmer by the tool's dip. Brightness is a picture of the dip, not a lamp result.
  T.night(t.art, { x: 18, y: 16, w: 444, h: 180 });
  const cones = [];
  for (let side = 0; side < 2; side++) {
    for (let k = 0; k < 3; k++) {
      const x = 18 + side * 222 + 37 + k * 74;
      cones.push({ side, node: d("path", { d: `M${x - 9} 40 L${x + 9} 40 L${x + 34} 190 L${x - 34} 190 Z`, style: { fill: "#ffe7a8" } }) });
      d("rect", { x: x - 13, y: 34, width: 26, height: 7, style: { fill: "#ffe7a8" } });
    }
  }
  d("line", { x1: 18, y1: 32, x2: 462, y2: 32, style: { stroke: "var(--night-ink-2)", "stroke-width": 3 } });
  d("line", { x1: 240, y1: 16, x2: 240, y2: 196, style: { stroke: "var(--sheet)", "stroke-width": 5 } });
  d("rect", { x: 18, y: 188, width: 444, height: 8, style: { fill: "var(--night-ink-2)" } });
  return (f) => {
    const r = read(f);
    const bright = Math.max(0, Math.min(1, 1 - Number(r.falling) / 100));
    cones.forEach((c) => c.node.style.setProperty("opacity", String(0.55 * (c.side ? bright * bright : 1))));
    t.figure(`${shown(r.falling)}%`, headline(f).state);
  };
}
