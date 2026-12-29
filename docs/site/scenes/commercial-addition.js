// Card 04, commercial addition. What to see: a feeder that already serves motors taking one more, the extra 25%
// that the group carries for its biggest motor jumping to the new motor when the new one is the biggest, and the
// group's current before and after drawn on one scale, so the new motor visibly adds more than its own amps.
// The decision: whether the feeder's demand after the addition stays under the ceiling the engineer set; over it,
// the tool fails the comparison, and the next step is to ask the engineer. Every number here is an input or is read out of the commercial-addition tool's result.

import { article, svg, group, clear, pick, label, setLabel, attr, num, tweenValue, animate } from "../kit/stage.js";

const PATH = "alternatives.0.boundaries.0";
// Motors by horsepower with their full-load current: Table 430.250's 460 V column, the one a 480 V feeder reads,
// as the calculator pack keys it (tables.TABLES["motor_flc_3ph"]; tests/test_site.py keeps the two the same).
const HP_460V = [["1", "2.1"], ["1.5", "3"], ["2", "3.4"], ["3", "4.8"], ["5", "7.6"], ["7.5", "11"], ["10", "14"], ["15", "21"], ["20", "27"],
  ["25", "34"], ["30", "40"], ["40", "52"], ["50", "65"], ["60", "77"], ["75", "96"], ["100", "124"]];
const byHp = (from, to) => HP_460V.filter(([hp]) => Number(hp) >= from && Number(hp) <= to)
  .map(([hp, a]) => ({ value: a, label: `${hp} hp, ${a} A` }));
const NEW_A = byHp(1, 100);
const OLD_A = byHp(1, 100);
// Display only: the figure the tool gave, with thousands marks and at most two decimals, as the answer list
// under the picture shows it.
const va = (text) => num(text, { digits: 2 });

function read(frame) {
  const box = frame.inputs.alternatives[0].boundaries[0];
  const res = pick(frame.result, "answer").alternatives[0].boundaries[0];
  const mg = res.motor_group || {};
  // Drawn smallest to largest, the new motor last, so the biggest existing motor stands next to the new one
  // and the 25% crosses no other motor's conductors when it moves.
  // A figure the tool or the form left out stays null, never the word "null" or "undefined".
  const text = (v) => (v == null ? null : String(v));
  const given = box.motor_group || {};
  const existing = (given.existing_rating_current_a || []).map(String).sort((x, y) => Number(x) - Number(y));
  const added = (given.added_rating_current_a || []).map(String);
  const all = [...existing.map((a) => ({ a, isNew: false })), ...added.map((a) => ({ a, isNew: true }))];
  // Which drawn motor carries the 25%: the one whose current is the largest the tool reports, an existing one on
  // a tie, so the allowance stays where it was unless a new motor is strictly bigger.
  const lastIs = (list, v) => list.map((m) => Number(m.a)).lastIndexOf(Number(v));
  const olds = all.filter((m) => !m.isNew);
  const beforeAt = lastIs(olds, mg.before_largest_motor_a);
  const oldAfter = lastIs(olds, mg.after_largest_motor_a);
  const afterAt = oldAfter >= 0 ? oldAfter : all.findIndex((m) => m.isNew && Number(m.a) === Number(mg.after_largest_motor_a));
  const exceeds = res.exceeds_established_demand_capacity;
  return {
    volts: String(box.voltage_ll_v), existing, added, all, beforeAt, afterAt,
    handover: beforeAt >= 0 && afterAt >= 0 && beforeAt !== afterAt,
    grouped: res.motor_group != null,
    before: text(mg.before_required_a), after: text(mg.after_required_a), delta: text(mg.delta_required_a),
    bigBefore: text(mg.before_largest_motor_a), bigAfter: text(mg.after_largest_motor_a),
    line: text(res.balanced_addition_equivalent_line_current_a),
    baseConnected: text(box.baseline_connected_va), addConnected: text(frame.inputs.alternatives[0].added_connected_va),
    baseDemand: text(box.baseline_demand_va), demandDelta: text(res.demand_delta_va),
    demandAfter: text(res.demand_after_or_sensitivity_va), ceiling: box.capacity_limit_va == null ? null : String(box.capacity_limit_va),
    margin: res.capacity_margin_va == null ? null : String(res.capacity_margin_va),
    exceeds, reasons: res.reasons || [],
  };
}

// The tool's own meaning: over the ceiling is a failed comparison (the print checks list it with the failed
// limits); a withheld verdict waits on the reasons it gives.
function stateOf(r) {
  if (r.reasons.length) return "hold";
  if (r.exceeds === true) return "fail";
  if (r.exceeds === false) return "pass";
  return "none";
}

// The largest new motor the feeder takes, from the sweep's real runs: the last passing run below the first that
// is not. Nothing between runs is estimated.
function largest(frame, r) {
  const sw = frame.sweep;
  if (!r.ceiling || r.added.length !== 1) return "";
  if (!sw || !sw.points || !sw.points.length) return "Working out the largest new motor it takes...";
  // Only runs the tool answered and judged; a refused run says nothing about what fits.
  const judged = new Set(["pass", "marginal", "hold", "fail"]);
  const pts = sw.points.filter((q) => q.result && q.result.ok && judged.has(q.state)).sort((a, b) => a.x - b.x);
  if (!pts.length) return sw.done ? "" : "Working out the largest new motor it takes...";
  const firstOut = pts.findIndex((q) => q.state !== "pass");
  if (firstOut === 0) return `No new motor from ${pts[0].x} A fits, everything else as set.`;
  const lastIn = firstOut < 0 ? pts[pts.length - 1] : pts[firstOut - 1];
  if (firstOut < 0) return sw.done ? `Every new motor up to ${lastIn.x} A fits, everything else as set.` : "Working out the largest new motor it takes...";
  // In horsepower, from the sweep's own runs at table currents only: the biggest table motor that ran and fit,
  // and the next one up that ran and did not.
  const ran = (a) => pts.find((q) => Number(q.x) === Number(a));
  const fit = HP_460V.filter(([, a]) => ran(a) && ran(a).state === "pass").pop();
  const next = fit && HP_460V.slice(HP_460V.indexOf(fit) + 1).find(([, a]) => ran(a));
  const hp = sw.done && fit && next && ran(next[1]).state !== "pass"
    ? `: ${article(fit[0])} hp (${fit[1]} A) fits, ${article(next[0])} hp (${next[1]} A) does not` : "";
  return `Largest new motor it takes, everything else as set: ${lastIn.x} A${sw.done ? hp : " so far"}.`;
}

// The motors as they are drawn, smallest first: one mark each while they fit side by side. Past that, motors of
// the same current share a mark with how many there are, and the smallest sizes left over share one more. The
// biggest always keeps its own mark, since that is where the 25% can sit. The bars below still show every motor.
export function marks(all, most) {
  const one = all.map((m, k) => ({ ...m, holds: [k], low: m.a }));
  if (one.length <= most) return one;
  const gather = (list, room) => {
    const sizes = [];
    for (const m of [...list].sort((x, y) => Number(x.a) - Number(y.a))) {
      const last = sizes[sizes.length - 1];
      if (last && Number(last.a) === Number(m.a)) last.holds.push(...m.holds);
      else sizes.push({ ...m });
    }
    const spare = sizes.length - room;
    if (spare <= 0) return sizes;
    const small = sizes.splice(0, spare + 1);
    return [{ ...small[small.length - 1], low: small[0].a, holds: small.flatMap((m) => m.holds) }, ...sizes];
  };
  const added = gather(one.filter((m) => m.isNew), 2);
  return [...gather(one.filter((m) => !m.isNew), Math.max(2, most - added.length)), ...added];
}

// ---------- layout ----------
// Wide 1000 x 650: the feeder and its motors across the top, the motor group's current before and after across
// the middle, the feeder's demand against its ceiling at the bottom. Tall 480 x 900: the same three, stacked.

const WIDE = {
  w: 1000, h: 650,
  busY: 50, busX: [40, 960], motorY: 186, motorX: [150, 860], marks: 8, rMax: 40, rMin: 22, lift: 14,
  bars: { y: 300, x: 150, w: 470, labelX: 40, rows: [334, 382, 430], h: 30, labelsAbove: false, side: 816 },
  gauge: { y: 478, x: 150, w: 700, labelX: 40, barY: 504, h: 28 },
  font: { name: 17, val: 16, note: 15, fine: 15, tag: 15 },
  ampDy: [26, 45], upX: 56, sumMax: null, line: 20, verdictDy: 68,
};
const TALL = {
  w: 480, h: 900,
  busY: 50, busX: [20, 460], motorY: 180, motorX: [80, 400], marks: 5, rMax: 34, rMin: 18, lift: 12, moveY: 294,
  bars: { y: 340, x: 22, w: 280, labelX: 22, rows: [378, 448, 518], h: 30, labelsAbove: true },
  gauge: { y: 612, x: 22, w: 400, labelX: 22, barY: 656, h: 30 },
  // On a 390 px phone the tall sheet is drawn at about 0.71 of its units (0.65 at 360 px): small print is 17
  // units or more, 11 px; the currents, totals and verdict are 21 or more, 13 px.
  font: { name: 19, val: 21, note: 17, fine: 17, tag: 18 },
  ampDy: [28, 50], upX: 72, sumMax: 170, line: 23, verdictDy: 80,
};

// The verdict and the sweep's line, broken into lines that fit the phone sheet: a rough text width, pixels only.
function lines(text, size, max) {
  const out = [];
  for (const w of String(text).split(" ")) {
    const last = out[out.length - 1];
    if (last !== undefined && (last + " " + w).length * size * 0.54 <= max) out[out.length - 1] = `${last} ${w}`;
    else out.push(w);
  }
  return out;
}

// A figure inside a bar's block, only where the block is wide enough for it: the same current is written by its
// motor above, so a narrow block goes without rather than squeeze it.
function inBlock(parent, words, o) {
  const node = label(parent, words, { ...o, max: 0 });
  let width = 0;
  try { width = node.getComputedTextLength(); } catch { /* no layout here */ }
  if (width * 0.95 > o.max) node.remove();
  else setLabel(node, words, o.max);
}

const FILL = {
  old: { fill: "var(--sheet)", stroke: "var(--ink)", "stroke-width": 1.6 },
  new: { fill: "color-mix(in srgb, var(--blue) 22%, var(--sheet))", stroke: "var(--blue)", "stroke-width": 2 },
  cap: { fill: "color-mix(in srgb, var(--copper) 30%, var(--sheet))", stroke: "var(--copper)", "stroke-width": 2 },
};

// A three-phase motor from the side as the one-line shows it: the circle with M, its feet and shaft.
function motorMark(g, { x, y, r, isNew }) {
  const n = group(g, { "data-keep-clear": isNew ? "the new motor" : "a motor" });
  n.append(svg("line", { x1: x + r, y1: y, x2: x + r + 10, y2: y, class: "sym-line", style: { "stroke-width": 4 } }));
  n.append(svg("rect", { x: x - r * 0.7, y: y + r - 2, width: r * 1.4, height: 6, class: "eq-base" }));
  n.append(svg("circle", { cx: x, cy: y, r, class: "sym-body", style: isNew ? { stroke: "var(--blue)", "stroke-width": 3, fill: "color-mix(in srgb, var(--blue) 12%, var(--sheet))" } : {} }));
  n.append(svg("text", { x, y: y + r * 0.34, class: "t sym-letter", "text-anchor": "middle", "font-size": r * 0.95, text: "M" }));
  return n;
}

// The +25% tag: a copper flag, drawn at 0,0 and moved by a transform so it can slide from motor to motor.
function capTag(g, F, ghost, big = false) {
  const n = group(g, { "data-keep-clear": ghost ? "the old 25% tag" : "the 25% tag" });
  const w = big ? 116 : 62, h = big ? 48 : 26;
  n.append(svg("rect", { x: 0, y: 0, width: w, height: h, rx: 4,
    style: ghost ? { fill: "none", stroke: "var(--copper)", "stroke-width": 1.6, "stroke-dasharray": "5 4", opacity: 0.8 } : FILL.cap }));
  n.append(svg("text", { x: w / 2, y: h / 2 + F.tag * 0.36, class: "t t-val", "text-anchor": "middle", "font-size": F.tag, text: "+25%",
    style: ghost ? { fill: "var(--copper)", opacity: 0.8 } : {} }));
  return n;
}

export default {
  tool: "commercial-addition",
  question: "Does the feeder still fit once the new motor lands, with the 25% on the right motor?",
  size: [WIDE.w, WIDE.h],
  tall: [TALL.w, TALL.h],
  thumbView: T.THUMB.view,
  knobs: [
    { path: `${PATH}.motor_group.added_rating_current_a.0`, label: "New motor, horsepower and table current", short: "New motor", options: NEW_A },
    { path: `${PATH}.motor_group.existing_rating_current_a.0`, label: "Larger existing motor", short: "Old motor", options: OLD_A },
    { path: `${PATH}.baseline_demand_va`, label: "Feeder demand today", short: "Demand", unit: "VA", min: 10000, max: 300000, step: 1000 },
    { path: `${PATH}.capacity_limit_va`, label: "Demand ceiling, from the engineer", short: "Ceiling", unit: "VA", min: 10000, max: 300000, step: 1000 },
  ],

  // The foreman's real question: the largest new motor this feeder takes, everything else as set.
  sweep: {
    path: `${PATH}.motor_group.added_rating_current_a.0`, label: "New motor full-load current", unit: "A", min: 5, max: 100, step: 1,
    y: (frame) => { const v = read(frame).demandAfter; return v === null ? NaN : Number(v); },
    yLabel: "Feeder demand after", yUnit: "VA",
    limit: (frame) => { const c = read(frame).ceiling; return c === null ? null : Number(c); },
    limitLabel: "Ceiling", limitUnit: "VA",
    state: (frame) => stateOf(read(frame)),
  },

  headline(frame) {
    const r = read(frame);
    const st = stateOf(r);
    // No motor group from the tool: nothing to show but its reasons.
    if (!r.grouped) {
      return { value: "Held", unit: "", says: `the tool did not work out the motor group, so there is no demand verdict: ${r.reasons.join(" ")}`, state: st };
    }
    const moved = r.handover ? `the new ${r.bigAfter} A motor took the 25% from the ${r.bigBefore} A one` : `the 25% stays on the ${r.bigBefore} A motor`;
    const verdict = r.reasons.length ? "The tool withheld the demand verdict; see its reasons."
      : r.exceeds === true ? `Feeder demand goes over the ${va(r.ceiling)} VA ceiling, so it fails: ask the engineer.`
        : r.exceeds === false ? `Feeder demand stays under the ${va(r.ceiling)} VA ceiling.` : "No ceiling to compare against.";
    return {
      value: r.after, unit: "A",
      says: `motor group after the addition, up ${r.delta} A from ${r.before} A: ${moved}. ${verdict}`,
      state: st,
    };
  },

  caption(frame) {
    const r = read(frame);
    return "Motor group: every motor's full-load current (Table 430.250) plus one 25% on the biggest, worked before and after; the change is the difference. " +
      (r.addConnected === null ? "The demand change is worked from the group's current. "
        : `The connected load typed for the new motor is ${va(r.addConnected)} VA; the demand change is worked from the group's current. `) +
      "The bars share one amp scale and the demand bar one VA scale; the motor drawings are not to scale. " +
      "The ceiling is the permissible demand the engineer established, not the breaker or bus rating. A study, not an approval.";
  },

  describe(frame) {
    const r = read(frame);
    const olds = r.existing.map((a) => `${a} A`).join(" and ");
    const start = `${article(r.volts, true)} V feeder serves existing motors of ${olds}; a new ${r.added.map((a) => `${a} A`).join(" and ")} motor is added. `;
    const withheld = r.reasons.length ? ` The tool withheld the demand verdict: ${r.reasons.join(" ")}` : "";
    if (!r.grouped) return `${start}The tool did not work out the motor group.${withheld}`;
    const today = r.baseDemand === null ? "not given" : `${va(r.baseDemand)} VA`;
    const judged = r.reasons.length ? "." : r.exceeds === true ? ": over, so it fails; ask the engineer."
      : r.exceeds === false ? ": under it." : ".";
    return start +
      `The motor group goes from ${r.before} A to ${r.after} A, up ${r.delta} A. ` +
      (r.handover ? `The new motor is now the biggest, so the extra 25% moves onto it. ` : `The biggest motor is still the ${r.bigBefore} A one, so the 25% stays there. `) +
      (r.demandAfter === null ? `Feeder demand today ${today}; the demand after is withheld.`
        : `Feeder demand goes from ${today} to ${va(r.demandAfter)}` + (r.ceiling ? ` against a ceiling of ${va(r.ceiling)} VA${judged}` : ".")) +
      withheld;
  },

  textFloor: true,
  build(stage) {
    if (stage.thumb) return thumbPicture(stage.root, (f) => this.headline(f));
    const tall = stage.layout === "tall";
    const L = tall ? TALL : WIDE;
    const thumb = stage.thumb;
    // A thumbnail is read at 250 px wide: the figures that tell the story are drawn much larger there.
    const F = thumb ? { ...L.font, name: 40, val: 44, tag: 34 } : L.font;
    const root = stage.root;
    const words = (parent, text, o) => (thumb ? null : label(parent, text, o));
    const put = (node, text, max) => { if (node) setLabel(node, text, max); };
    const layer = { lines: group(root, {}), parts: group(root, {}), words: group(root, {}) };
    const dyn = { lines: group(layer.lines, {}), parts: group(layer.parts, {}), words: group(layer.words, {}) };

    // ----- what stays put: the feeder bus and the section headings -----
    layer.lines.append(svg("line", { x1: L.busX[0], y1: L.busY, x2: L.busX[1], y2: L.busY, class: "bus", style: { "stroke-width": 6 } }));
    layer.lines.append(svg("rect", { x: L.busX[0] - 6, y: L.busY - 20, width: 12, height: 40, class: "eq-body" }));
    const busName = label(layer.words, "", { x: L.busX[0] + 16, y: L.busY - 14, size: F.name, cls: "t-name", max: tall ? 300 : 420 });
    const B = L.bars;
    words(layer.words, tall ? "Motor group current, one scale" : "Motor group current, before and after, on one scale",
      { x: B.labelX, y: B.y, size: F.name, cls: "t-name", max: tall ? 440 : 620 });
    const G = L.gauge;
    words(layer.words, tall ? "Feeder demand, VA" : "Feeder demand, VA, on one scale", { x: G.labelX, y: G.y, size: F.name, cls: "t-name", max: 440 });

    // The tag that slides, and the ghost left where the 25% was.
    const ghost = capTag(layer.parts, F, true, thumb);
    const tag = capTag(layer.parts, F, false, thumb);
    const arrow = svg("path", { class: "feedback-arrow", fill: "none", style: { stroke: "var(--copper)", "stroke-width": 2.2 } });
    const head = svg("path", { fill: "none", style: { stroke: "var(--copper)", "stroke-width": 2.2 } });
    layer.lines.append(arrow, head);
    const moveWords = thumb ? null : [0, 1].map(() => label(layer.words, "", { x: 0, y: 0, size: F.fine, cls: "t-val", anchor: "middle", max: 260 }));
    let tagAt = null;

    return (frame) => {
      const r = read(frame);
      for (const g of Object.values(dyn)) clear(g);
      put(busName, `Feeder, ${r.volts} V, three-wire`);

      // ----- the motors on the feeder -----
      const drawn = marks(r.all, L.marks);
      const n = drawn.length;
      const step = n > 1 ? (L.motorX[1] - L.motorX[0]) / (n - 1) : 0;
      const big = Math.max(...r.all.map((m) => Number(m.a)));
      const spots = drawn.map((m, k) => {
        const x = n > 1 ? L.motorX[0] + k * step : (L.motorX[0] + L.motorX[1]) / 2;
        const rad = L.rMin + (L.rMax - L.rMin) * (Number(m.a) / big);
        return { ...m, x, r: rad, y: L.motorY };
      });
      for (const s of spots) {
        dyn.lines.append(svg("polyline", { points: `${s.x},${L.busY} ${s.x},${s.y - s.r}`, class: "ol",
          style: s.isNew ? { stroke: "var(--blue)", "stroke-width": 3, "stroke-dasharray": "8 5" } : {} }));
        dyn.lines.append(svg("circle", { cx: s.x, cy: L.busY, r: 4, style: { fill: s.isNew ? "var(--blue)" : "var(--ink)" } }));
        const many = s.holds.length, mixed = s.low !== s.a;
        if (many > 1) dyn.parts.append(svg("circle", { cx: s.x - 6, cy: s.y - 6, r: s.r, class: "sym-body", style: s.isNew ? { stroke: "var(--blue)" } : {} }));
        motorMark(dyn.parts, s);
        label(dyn.words, mixed ? `${many} more` : `${s.a} A`, { x: s.x, y: s.y + s.r + L.ampDy[0], size: F.val, cls: "t-val", anchor: "middle", max: 110 });
        const kind = !s.isNew ? "existing" : step && step < 90 ? "new" : "new motor";   // two "new motor"s run together that close
        if (!thumb) label(dyn.words, mixed ? `up to ${s.a} A` : many > 1 ? `qty ${many}` : kind, { x: s.x, y: s.y + s.r + L.ampDy[1], size: F.fine, cls: "t-note", anchor: "middle", max: 110 });
      }

      // ----- the 25% tag on the biggest motor, sliding over from where it was -----
      const TW = thumb ? 116 : 62, TH = thumb ? 48 : 26;
      // Each flag hangs beside its motor's drop, never across it: the old one to the right of its drop, the new one,
      // when the 25% moves onto it, to the left of its own, so the arrow between them crosses no conductor.
      const spotTag = (s, leftSide) => ({ x: leftSide ? s.x - 8 - TW : s.x + 8, y: s.y - s.r - TH - 6 });
      const markOf = (k) => spots.find((s) => s.holds.includes(k));
      // Drops too close for two flags and an arrow between them, or another motor's drop in the way: the new flag
      // hangs to the right of its drop, the old one stays dashed where it was, and the words say which way it went.
      const apart = r.handover ? markOf(r.afterAt).x - markOf(r.beforeAt).x : 0;
      const snug = r.handover && (apart < 2 * TW + 30 || apart > step + 1);
      const to = r.afterAt >= 0 ? spotTag(markOf(r.afterAt), r.handover && !snug) : null;
      const from = r.beforeAt >= 0 ? spotTag(markOf(r.beforeAt), false) : null;
      if (snug) from.y = Math.min(from.y, to.y);   // level with the new one, clear of a bigger motor beside it
      tag.style.display = to ? "" : "none";
      if (to) {
        const start = tagAt && animate(frame) ? tagAt : to;
        tweenValue(tag, 0, 1, animate(frame) && tagAt ? frame : null, (k) => {
          attr(tag, { transform: `translate(${start.x + (to.x - start.x) * k} ${start.y + (to.y - start.y) * k})` });
        }, 320);
        tagAt = to;
      }
      const showMove = r.handover && from && to;
      ghost.style.display = showMove ? "" : "none";
      arrow.style.display = showMove && !snug ? "" : "none";
      head.style.display = showMove && !snug ? "" : "none";
      if (showMove) {
        attr(ghost, { transform: `translate(${from.x} ${from.y})` });
        // From the old flag's right end to the new flag's left end, a shallow arc between the two drops.
        const ax = from.x + TW, ay = from.y + TH / 2, bx = to.x - 2, by = to.y + TH / 2;
        const mx = (ax + bx) / 2, my = Math.min(ay, by) - L.lift - TH / 2;
        attr(arrow, { d: `M${ax + 2},${ay} Q${mx},${my} ${bx},${by}` });
        attr(head, { d: `M${bx - 10},${by - 7} L${bx},${by} L${bx - 10},${by + 6}` });
        if (moveWords) {
          // Wide: under the arc, in the clear space between the two drops, or over the feeder's right end where
          // there is no such space. Tall: in the clear row under the motors.
          const between = !tall && !snug && bx - ax >= 170;
          const moveLines = between ? ["the 25% moves", "to the biggest motor"] : ["the 25% moves to the biggest motor", ""];
          attr(moveWords[0], tall ? { x: L.w / 2, y: L.moveY } : between ? { x: mx, y: ay + 22 } : { x: L.busX[1] - 140, y: L.busY - 14 });
          attr(moveWords[1], { x: mx, y: ay + 40 });
          put(moveWords[0], moveLines[0], tall ? 440 : between ? bx - ax - 16 : 280);
          put(moveWords[1], moveLines[1], bx - ax - 16);
        }
      } else if (moveWords) {
        moveWords.forEach((w) => put(w, ""));
      }

      // ----- the motor group, before and after, on one amp scale -----
      // Only when the tool worked it out; withheld, the rows say so and draw nothing.
      if (!r.grouped) {
        const max = L.w - B.labelX - 20;
        lines("The tool did not work out the motor group: see its reasons in the worksheet.", F.val, max)
          .forEach((t, k) => label(dyn.words, t, { x: B.labelX, y: B.rows[0] + k * (F.val + 7), size: F.val, cls: "t-name", max }));
      } else {
        const total = Math.max(Number(r.after), Number(r.before));
        const scale = B.w / total;
        const sumOf = (list) => list.reduce((t, m) => t + Number(m.a), 0);
        // The 25% block's width is what the tool's group current has left over after the motors' own currents:
        // drawing geometry only, never written as a figure.
        const capBefore = Math.max(0, Number(r.before) - sumOf(r.all.filter((m) => !m.isNew))) * scale;
        const capAfter = Math.max(0, Number(r.after) - sumOf(r.all)) * scale;
        const row = (y, motors, capAt, capW, { mistake = false } = {}) => {
          let x = B.x;
          const top = B.labelsAbove ? y + 8 : y - B.h + 8;
          motors.forEach((m, k) => {
            const w = Number(m.a) * scale;
            dyn.parts.append(svg("rect", { x, y: top, width: Math.max(1, w), height: B.h,
              style: { ...(m.isNew ? FILL.new : FILL.old), ...(mistake ? { "stroke-dasharray": "5 4", opacity: 0.75 } : {}) } }));
            if (w > 44 && !thumb) inBlock(dyn.parts, `${m.a} A`, { x: x + w / 2, y: top + B.h / 2 + 5, size: F.fine, cls: "t-val", anchor: "middle", max: w - 6 });
            x += w;
            if (k === capAt && capW > 0) {
              dyn.parts.append(svg("rect", { x, y: top, width: capW, height: B.h, style: { ...FILL.cap, ...(mistake ? { "stroke-dasharray": "5 4", opacity: 0.75 } : {}) } }));
              if (capW > 46 && !thumb) inBlock(dyn.parts, "+25%", { x: x + capW / 2, y: top + B.h / 2 + 5, size: F.fine, cls: "t-val", anchor: "middle", max: capW - 4 });
              x += capW;
            }
          });
          return { end: x, top };
        };
        // Each row puts the biggest motor first with its 25% right after it, so the eye sees where the 25% sits.
        const order = (list, at) => (at >= 0 ? [list[at], ...list.filter((_, k) => k !== at)] : list);
        const olds = r.all.filter((m) => !m.isNew);
        const rowWords = tall ? ["Before", "After", "The common mistake"] : ["Before", "After", "Mistake"];
        const before = row(B.rows[0], order(olds, r.beforeAt), 0, capBefore);
        const after = row(B.rows[1], order(r.all, r.afterAt), 0, capAfter);
        const rowLabel = (k, text) => {
          if (thumb) return;
          if (B.labelsAbove) label(dyn.words, text, { x: B.labelX, y: B.rows[k], size: F.val, cls: "t-name", max: 240 });
          else label(dyn.words, text, { x: B.labelX, y: B.rows[k] - 2, size: F.val, cls: "t-name", max: B.x - B.labelX - 10 });
        };
        rowLabel(0, rowWords[0]);
        rowLabel(1, rowWords[1]);
        const endY = (o) => o.top + B.h / 2 + 6;
        label(dyn.words, `${r.before} A`, { x: before.end + 8, y: endY(before) + (thumb ? 6 : 0), size: F.val, cls: "t-val", max: thumb ? 240 : 90 });
        label(dyn.words, `${r.after} A`, { x: after.end + 8, y: endY(after) + (thumb ? 6 : 0), size: F.val + 2, cls: "t-big", max: thumb ? 260 : 100 });
        // The rise, as a bracket from the before total to the after total.
        // A short dashed drop from the before total to the top of the after bar, in the gap between the rows only,
        // so it crosses no word (wide; on the phone the row's words sit in that gap).
        if (!B.labelsAbove) dyn.lines.append(svg("line", { x1: before.end, y1: before.top + B.h, x2: before.end, y2: after.top, class: "sym-line sym-fine", style: { "stroke-dasharray": "3 3" } }));
        dyn.lines.append(svg("line", { x1: after.end, y1: after.top - 4, x2: after.end, y2: after.top + B.h + 4, class: "sym-line" }));
        if (!thumb) {
          const own = r.added.length === 1 ? r.added[0] : null;
          const exact = own !== null && Number(r.delta) === Number(own);
          const why = own === null ? "" : exact ? "just its own amps"
            : Number(r.delta) > Number(own) ? `more than its own ${own} A` : "";
          if (B.labelsAbove) {
            label(dyn.words, why ? `up ${r.delta} A: ${why}` : `up ${r.delta} A`, { x: B.labelX + L.upX, y: B.rows[1], size: F.fine, cls: "t-note dim-words", max: L.w - B.labelX - L.upX - 10 });
          } else {
            label(dyn.words, `up ${r.delta} A`, { x: B.side, y: endY(after) - 8, size: F.val, cls: "t-val", max: WIDE.w - B.side - 10 });
            if (why) label(dyn.words, why, { x: B.side, y: endY(after) + 10, size: F.fine, cls: "t-note", max: WIDE.w - B.side - 10 });
          }
        }
        // The common mistake, only when the 25% should have moved: left on the old motor, the group comes up short.
        if (r.handover && !thumb) {
          rowLabel(2, rowWords[2]);
          const wrong = row(B.rows[2], [...order(olds, r.beforeAt), ...r.all.filter((m) => m.isNew)], 0, capBefore, { mistake: true });
          const short = svg("rect", { x: wrong.end, y: wrong.top, width: Math.max(0, after.end - wrong.end), height: B.h, fill: "url(#hatch-hold)",
            style: { stroke: "var(--hold)", "stroke-width": 1.4 } });
          dyn.parts.append(short);
          dyn.lines.append(svg("line", { x1: after.end, y1: after.top + B.h, x2: after.end, y2: wrong.top, class: "sym-line sym-fine", style: { "stroke-dasharray": "3 3" } }));
          // What the mistake costs: it counts only the new motor's own amps as the rise. Both figures are the
          // tool's or the inputs'; no total is worked out here.
          const own = r.added.length === 1 ? r.added[0] : null;
          if (own !== null) {
            label(dyn.words, `${r.before} A + ${own} A`, { x: after.end + 8, y: endY(wrong), size: F.val, cls: "t-val", max: B.labelsAbove ? L.sumMax || 120 : B.side - after.end - 12 });
            if (B.labelsAbove) {
              label(dyn.words, `counts ${article(own)} A rise; the group rises ${r.delta} A`, { x: B.labelX, y: wrong.top + B.h + 22, size: F.fine, cls: "t-note", max: 440 });
            } else {
              label(dyn.words, `counts ${article(own)} A rise;`, { x: B.side, y: endY(wrong) - 8, size: F.val, cls: "t-val", max: WIDE.w - B.side - 10 });
              label(dyn.words, `the group rises ${r.delta} A`, { x: B.side, y: endY(wrong) + 11, size: F.fine, cls: "t-note", max: WIDE.w - B.side - 10 });
            }
          }
        }
      }

      // ----- the feeder demand against the ceiling, on one VA scale -----
      const vals = [Number(r.baseDemand), Number(r.demandAfter), r.ceiling ? Number(r.ceiling) : 0];
      const top = Math.max(...vals) * 1.06 || 1;
      const gs = G.w / top;
      const gx = (v) => G.x + Number(v) * gs;
      const y0 = G.barY;
      dyn.parts.append(svg("rect", { x: G.x, y: y0, width: G.w, height: G.h, class: "gauge-track" }));
      const baseEnd = gx(r.baseDemand), afterEnd = gx(r.demandAfter);
      const cap = r.ceiling ? gx(r.ceiling) : null;
      dyn.parts.append(svg("rect", { x: G.x, y: y0, width: baseEnd - G.x, height: G.h, "data-keep-clear": "the demand bar", style: { fill: "var(--ink-2)" } }));
      dyn.parts.append(svg("rect", { x: baseEnd, y: y0, width: Math.max(0, afterEnd - baseEnd), height: G.h, style: FILL.new }));
      if (cap !== null && afterEnd > cap) {
        // Over the ceiling is a failure only when the tool judged it; a withheld verdict is hatched as a hold.
        const held = r.reasons.length > 0;
        dyn.parts.append(svg("rect", { x: cap, y: y0, width: afterEnd - cap, height: G.h, fill: held ? "url(#hatch-hold)" : "url(#hatch-fail)",
          style: { stroke: held ? "var(--hold)" : "var(--fail)", "stroke-width": 1.6 } }));
      }
      if (cap !== null) {
        dyn.lines.append(svg("line", { x1: cap, y1: y0 - 14, x2: cap, y2: y0 + G.h + 8, style: { stroke: "var(--fail)", "stroke-width": 3 } }));
        // Over its line, on the sheet: a low ceiling's words start there, and on the wide sheet clear of the heading.
        const says = `ceiling ${va(r.ceiling)} VA`, left = tall || thumb ? G.x : G.labelX + 31 * F.name * 0.56;
        const start = cap - says.length * F.fine * 0.28 < left;
        label(dyn.words, says, { x: start ? Math.max(cap, left) : cap, y: y0 - 20, size: F.fine, cls: "t-val", anchor: start ? "start" : cap > G.x + G.w - 90 ? "end" : "middle", max: 200 });
      }
      if (!thumb) {
        const under = y0 + G.h + 22;
        const today = r.baseDemand === null ? "today: not given" : `today ${va(r.baseDemand)} VA`, afterText = `after: ${r.demandAfter === null ? "withheld" : va(r.demandAfter)}`;
        label(dyn.words, today, { x: G.x, y: under, size: F.fine, cls: "t-note" });
        // Keep the after figure clear of today's when either is small: a rough text width, pixels only.
        const wide = (t) => t.length * F.fine * 0.56;
        const afterX = Math.max(afterEnd, G.x + wide(today) + 14 + wide(afterText));
        const change = r.demandDelta === null ? "Demand change withheld"
          : `+${va(r.demandDelta)}${r.line === null ? "" : ` from the group's ${r.line} A at ${r.volts} V`}`;
        label(dyn.words, change, { x: G.x, y: under + L.line, size: F.fine, cls: "t-note", max: tall ? 440 : G.w });
        label(dyn.words, afterText, { x: afterX, y: under, size: F.fine, cls: "t-val", anchor: "end", max: 200 });
      }
      // The verdict, in the words of the lesson.
      const vy = y0 + G.h + L.verdictDy;
      const verdict = r.reasons.length ? "The tool withheld the demand verdict: see its reasons in the worksheet."
        : r.exceeds === true ? `Over the ceiling, so it fails. Ask the engineer.`
          : r.exceeds === false ? `Under the ceiling, with ${va(r.margin)} to spare. A study, not an approval.` : "No ceiling given, so nothing is judged.";
      if (!tall) {
        label(dyn.words, verdict, { x: G.labelX, y: vy, size: F.val + 1, cls: "t-name", max: 920 });
        if (!thumb) label(dyn.words, largest(frame, r), { x: G.labelX, y: vy + 24, size: F.val, cls: "t-val", max: 920 });
      } else {
        // On the phone the verdict and the sweep's line wrap rather than shrink.
        let y = vy;
        for (const t of lines(verdict, F.val + 1, 440)) { label(dyn.words, t, { x: G.labelX, y, size: F.val + 1, cls: "t-name", max: 440 }); y += F.val + 7; }
        y += 4;
        if (!thumb) for (const t of lines(largest(frame, r), F.fine, 440)) { label(dyn.words, t, { x: G.labelX, y, size: F.fine, cls: "t-val", max: 440 }); y += F.fine + 6; }
      }
      root.setAttribute("data-state", stateOf(r));
    };
  },
};

// ---------- the home page's thumbnail ----------
// One bold subject and the card's figure, on the kit's shared frame (kit/thumb.js), with no other words.
import * as T from "../kit/thumb.js";

function thumbPicture(root, headline) {
  const t = T.frame(root), d = T.draw(t.art);
  const art = T.group(t.art, {});
  return (f) => {
    T.clear(art);
    const r = read(f), a = T.draw(art);
    // The feeder and its motors, each drawn by its current; the new one in amber. Under it, the demand
    // after the addition against the engineer's ceiling.
    a("line", { x1: 30, y1: 30, x2: 450, y2: 30, style: { stroke: "var(--ink)", "stroke-width": 8 } });
    const top = Math.max(...r.all.map((m) => T.n(m.a)), 1);
    const step = 420 / (r.all.length + 1);
    r.all.forEach((m, i) => {
      const x = 30 + step * (i + 1), s = 0.3 + 0.2 * Math.sqrt(T.n(m.a) / top);
      const motor = T.motorBody(art, { x: x + 17 * s, y: 150 - 54 * s, s, fill: m.isNew ? "var(--amber)" : "#c9d3df" });
      a("line", { x1: x, y1: 30, x2: x, y2: motor.lead[1], style: { stroke: "var(--ink)", "stroke-width": 4 } });
    });
    const after = T.n(r.demandAfter), ceiling = r.ceiling == null ? null : T.n(r.ceiling);
    T.bar(art, { x: 30, y: 166, w: 420, h: 26, value: after, limit: ceiling, scale: Math.max(after, ceiling || 0) * 1.1 || 1, state: stateOf(r) });
    const h = headline(f);
    t.figure(`${h.value} ${h.unit}`.trim(), h.state);
  };
}
