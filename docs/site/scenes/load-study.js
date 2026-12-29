// Card 10, load study from meter data.
// See: the year of bills with the one month that decides it, how that month becomes amps on the heaviest leg
// (the clamps), and the 1.25 and the new load stacked under the service's rating, so the room left is a height.
// Decide: does the new load go on this service as it stands, or does the data or the service need more first?
// Every number on this drawing is an input or is read out of the load-study tool's own result.

import {
  svg, group, clear, pick, maybe, step, check, numberIn, num, label, setLabel, attr, system, tween,
  verdict, dimension, STATE_WORDS,
} from "../kit/stage.js";

const RATINGS = [100, 125, 150, 200, 225, 400, 600, 800, 1000, 1200, 1600, 2000, 2500, 3000, 4000];

// ---------- reading the tool's answer ----------

// The first "123.4 A" in one of the tool's lines, as it wrote it.
const ampsText = (line) => (String(line).match(/[\d,]+(?:\.\d+)? A\b/) || [""])[0];

function read(frame) {
  const i = frame.inputs;
  const r = frame.result;
  const a = pick(r, "answer");
  const totalLine = pick(a, ["total against the limit"]);
  const c = check(r, "Total against the limit");
  const highest = pick(a, ["highest phase"]);
  const steps = r.steps || [];
  const find = (start) => steps.find((s) => String(s.label).startsWith(start)) || null;
  const peak = step(r, "Highest monthly demand");
  const raise = find("Raised for coarse data");
  const allowance = find("Phase allowance");
  const notRunning = find("Load not running");
  const withoutRaise = find("Total without");
  const average = find("Peak on the average phase");
  const heavy = find("Total at the heavy end");
  const room = String(maybe(a, ["largest new load that fits"], ""));
  // The power factor the tool used: only kW bills need one ("not used" for kVA, no step for amps).
  const pfStep = find("Power factor");
  const months = (i.monthly_demands || []).map(Number);
  const at = Number((String(peak.substitution).match(/month (\d+)/) || [])[1]) - 1;
  return {
    i, a, c,
    state: c ? c.state : "none",
    months,
    peakAt: Number.isFinite(at) ? at : months.indexOf(Math.max(...months)),
    peakText: String(peak.result),
    pf: pfStep && !/not used/.test(String(pfStep.result))
      ? `${pfStep.result}${/^not given/.test(String(pfStep.formula)) ? " estimated" : ""} power factor` : "",
    raise: raise ? {
      text: String(raise.result), how: String(raise.substitution),
      pct: (String(raise.formula).match(/raised ([\d.]+) percent/) || [])[1] || "",
      own: /this pack's own figure/.test(String(raise.formula)),
    } : null,
    // The tool's own step: on the raised peak when the data is coarse.
    average: average ? ampsText(average.result) : ampsText(pick(a, ["peak"])),
    heavy: heavy ? { text: String(heavy.result), how: String(heavy.formula).replace(/^[^:]*:\s*/, "") } : null,
    under: c ? (String(c.detail).match(/([\d,]+(?:\.\d+)? A) under/) || [])[1] || "" : "",
    highestText: ampsText(highest),
    highestA: numberIn(highest),
    highestWhy: String(highest).replace(/^[\d,.]+ A, /, ""),
    allowance: allowance ? { label: String(allowance.label), result: String(allowance.result) } : null,
    notRunningA: notRunning ? numberIn(notRunning.result) : 0,
    notRunningText: notRunning ? String(notRunning.result) : "",
    existingText: ampsText(pick(a, ["existing x 1.25"])),
    existingA: numberIn(pick(a, ["existing x 1.25"])),
    newText: String(pick(a, ["new load counted"])),
    newA: numberIn(pick(a, ["new load counted"])),
    totalText: ampsText(totalLine),
    totalA: numberIn(totalLine),
    limitA: numberIn(String(totalLine).split(" against ")[1]),
    limitWords: (String(totalLine).match(/A (?:against )?the [\d,.]+ A (.+?)(?: \(|$)/) || [])[1] || "limit",
    pct: (String(totalLine).match(/\((\d+%)\)/) || [])[1] || "",
    roomText: ampsText(room),
    roomA: /^[\d,.]+ A/.test(room) ? numberIn(room) : null,
    roomWords: room,
    withoutRaise: withoutRaise ? { label: String(withoutRaise.label).replace(/^Total /, ""), text: String(withoutRaise.result) } : null,
    answer: String(pick(a, ["answer"])),
    ends: ends(String(pick(a, ["answer"]))),
  };
}

// The two ends the tool names when it is MARGINAL, as it wrote them: worked one way and the other.
function ends(answer) {
  let m = answer.match(/It is ([\d,]+(?:\.\d+)? A) as worked, and ([\d,]+(?:\.\d+)? A) (.+?)(?:, [\d,]+(?:\.\d+)? A |$)/);
  if (m) return { kind: "one way", lo: { text: m[2], words: m[3] }, hi: { text: m[1], words: "as worked" } };
  m = answer.match(/It fits at ([\d,]+(?:\.\d+)? A) on this pack's figures, and under the higher-demand assumptions for (.+?) it is ([\d,]+(?:\.\d+)? A)/);
  if (m) return { kind: "heavy", lo: { text: m[1], words: "on this pack's figures" }, hi: { text: m[3], words: `at the heavy end for ${m[2]}` } };
  return null;
}

const unitWord = (u) => ({ kw: "kW", kva: "kVA", a: "A", amps: "A" }[String(u || "").toLowerCase()] || String(u || ""));
const phaseWords = (i) => (Number(i.phase) === 3 ? "three-phase" : Number(i.phase) === 1 ? "single-phase" : `${i.phase}-phase`);

// The tool's MARGINAL line, from "MARGINAL: fits only one way. Get ... It is ..." to its advice.
function marginalAdvice(answer) {
  const s = String(answer).replace(/^MARGINAL:\s*/, "");
  const parts = s.split(/(?<=\.)\s+/);
  const said = parts.find((t) => /^(Get|Clamp|Give|Check)\b/.test(t));
  return said ? said.replace(/\.$/, "") : "";
}

// Short names for the two ends on the drawing.
function endWords(d) {
  if (!d.ends) return null;
  const raised = d.raise && /raise/.test(d.ends.lo.words);
  return d.ends.kind === "one way"
    ? { lo: raised ? "as recorded" : d.ends.lo.words, hi: raised ? "raised" : "as worked" }
    : { lo: "as worked", hi: "at the heavy end" };
}

// ---------- layout ----------
// Wide is 1000 x 650: the bills at the top left, the clamps under them, the column on the right. Tall is 480
// across: the bills, then the clamps, then the column, top to bottom, so on a 390 px phone a 15-unit word is
// still about 12 px.

const WIDE = {
  w: 1000, h: 650,
  bills: { x: 72, y: 96, w: 470, h: 250, titleY: 34 },
  clamps: { x: 40, y: 432, w: 520 },
  col: { x: 660, w: 112, top: 70, base: 560, labelX: 790, labelW: 200 },
  verdictY: 604,
  font: { title: 20, note: 14, val: 15.5, fine: 13.5, bar: 13, verdict: 28, line: 15 },
};
// On a 390 px phone the tall sheet is drawn at about 0.71, so no word is under 16 units (11 px) and the
// figures people came for are 18.5 (13 px). The working reads under the clamps, across the whole sheet.
const TALL = {
  w: 480, h: 1110,
  bills: { x: 58, y: 92, w: 404, h: 210, titleY: 30 },
  clamps: { x: 18, y: 378, w: 444, legH: 124, meter: 56, readSize: 16, below: true, workY: 538 },
  col: { x: 34, w: 112, top: 726, base: 1028, labelX: 162, labelW: 306 },
  verdictY: 1072,
  font: { title: 19, note: 16, val: 18.5, fine: 16, bar: 16, verdict: 26, line: 18.5 },
};

// Spread labels down a column so none prints over the next: each wants its own y, keeps `gap` from the one
// above, and the set stays between top and bottom. Pixels only.
function spread(items, gap, top, bottom) {
  const list = [...items].sort((p, q) => p.want - q.want);
  let y = top;
  for (const it of list) { it.y = Math.max(it.want, y); y = it.y + it.h + gap; }
  const over = y - gap - bottom;
  if (over > 0) {
    for (let k = list.length - 1; k >= 0; k--) {
      const limit = k === list.length - 1 ? bottom - list[k].h : list[k + 1].y - gap - list[k].h;
      list[k].y = Math.min(list[k].y, limit);
    }
  }
  return list;
}

function niceStep(max, count) {
  const raw = max / count;
  const mag = 10 ** Math.floor(Math.log10(raw || 1));
  return [1, 2, 2.5, 5, 10].map((m) => m * mag).find((m) => max / m <= count + 0.5) || mag * 10;
}

export default {
  tool: "load-study",
  question: "Does the new load fit on this service?",
  size: [WIDE.w, WIDE.h],
  thumbView: T.THUMB.view,
  tall: [TALL.w, TALL.h],
  knobs: [
    { path: "new_load_amps", label: "New load", short: "New load", unit: "A", min: 1, max: 400, step: 1 },
    { path: "new_load_continuous", label: "New load runs 3 hours or more", short: "Continuous", options: ["yes", "no"] },
    { path: "rating_amps", label: "Service rating", short: "Rating", unit: "A", options: RATINGS },
    { path: "demand_interval_minutes", label: "Demand interval on the bills", short: "Interval", unit: "min", options: [15, 30, 60] },
    { path: "power_factor", label: "Power factor on the bills", short: "PF", unit: "", min: 0.5, max: 1, step: 0.01 },
  ],
  sweep: {
    path: "new_load_amps", label: "New load", unit: "A", min: 1, max: 400, step: 1,
    y: (frame) => read(frame).totalA,
    yLabel: "Total as counted", yUnit: "A",
    limit: (frame) => read(frame).limitA,
    limitLabel: "The limit",
    state: (frame) => read(frame).state,
  },

  headline(frame) {
    const d = read(frame);
    const left = d.under && d.state === "pass" ? ` ${d.under} left after this load.` : "";
    const room = d.roomA !== null ? ` The largest new load that fits in place of this one: ${d.roomWords}.` : "";
    const raised = d.raise ? ` with this pack's ${d.raise.pct} percent raise for coarse data (its own figure, not a code value)` : "";
    const advice = marginalAdvice(d.answer);
    let ends = "";
    if (d.state === "marginal" && d.ends) {
      ends = d.ends.kind === "one way"
        ? ` It is ${d.ends.lo.text} ${d.ends.lo.words}, so it fits one way and not the other.`
        : ` At the heavy end for the coarse data it is ${d.ends.hi.text}, over the limit.`;
    }
    const settles = d.state === "marginal" && advice ? ` ${advice}: that settles it.` : "";
    return {
      value: d.totalText.replace(/ A$/, ""), unit: "A",
      says: `as worked${raised}, against the ${num(d.limitA)} A ${d.limitWords}${d.pct ? `: ${d.pct}` : ""}.${ends}${settles}${d.state === "marginal" ? "" : left + room}`,
      state: d.state,
    };
  },

  caption(frame) {
    const d = read(frame);
    const sys = system(d.i.volts, Number(d.i.phase));
    const colours = sys === "480" ? " The clamped legs are in the common 480Y/277 V colours (brown, orange, yellow): local practice, not an NEC rule."
      : sys === "208" ? " The clamped legs are in the common 208Y/120 V colours (black, red, blue): local practice, not an NEC rule." : "";
    return `Each bar is one bill's highest demand at any hour, as given. The column is the tool's own figures, stacked to scale under the ${d.limitWords}.${colours}`;
  },

  describe(frame) {
    const d = read(frame);
    const parts = [`${d.months.length} monthly bills, highest ${d.peakText} in month ${d.peakAt + 1}.`];
    if (d.raise) parts.push(`Raised for coarse demand data to ${d.raise.text} (${d.raise.how}), this pack's own ${d.raise.pct} percent, not a code value.`);
    parts.push(`That is ${d.average} on the average phase${d.pf ? ` at ${d.pf}` : ""}, ${d.i.volts} V ${phaseWords(d.i)}.`);
    if (Array.isArray(d.i.phase_amps)) parts.push(`Clamps read ${d.i.phase_amps.map((v) => `${num(v, { digits: 1 })} A`).join(", ")}.`);
    parts.push(`Highest phase ${d.highestText}, ${d.highestWhy}. Times 1.25 is ${d.existingText}. New load counted ${d.newText}. Total ${d.totalText} against the ${num(d.limitA)} A ${d.limitWords}, ${STATE_WORDS[d.state] || d.state}.`);
    if (d.state === "marginal" && d.ends) parts.push(`The two ends: ${d.ends.lo.text} ${d.ends.lo.words}, ${d.ends.hi.text} ${d.ends.hi.words}. ${marginalAdvice(d.answer)}: that settles it.`);
    if (d.under && d.state === "pass") parts.push(`${d.under} left after this load.`);
    if (d.roomA !== null) parts.push(`The largest new load that fits in place of this one: ${d.roomWords}.`);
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
      bills: group(root, { class: "ls-bills" }),
      clamps: group(root, { class: "ls-clamps" }),
      col: group(root, { class: "ls-col" }),
      words: group(root, { class: "ls-words" }),
    };
    let p = null;
    let shape = null;

    function makeParts(frame) {
      Object.values(layer).forEach(clear);
      const i = frame.inputs;
      const out = {};
      const B = L.bills;
      // ----- the bills -----
      out.billTitle = words(layer.words, "", { x: B.x - 40, y: B.titleY, size: F.title, cls: "t-name", max: tall ? L.w - 30 : 560 });
      out.billNote = words(layer.words, "", { x: B.x - 40, y: B.titleY + 21, size: F.note, cls: "t-note", max: tall ? L.w - 30 : 560 });
      out.axis = group(layer.bills, { class: "ls-axis" });
      const billBox = group(layer.bills, { class: "ls-bill-box", "data-keep-clear": "the bills" });
      out.bars = group(billBox, { class: "ls-bars" });
      out.barWords = group(out.bars, { class: "ls-bar-words" });
      out.peakWords = words(billBox, "", { size: F.val, cls: "t-val dim-words", anchor: "middle" });  // haloed over the scale lines
      out.raiseWords = words(billBox, "", { size: F.fine, cls: "t-note", anchor: "middle" });

      // ----- the clamps: one leg per phase, a clamp meter on each -----
      const C = L.clamps;
      const legs = Array.isArray(i.phase_amps) ? i.phase_amps.length : 0;
      out.legs = legs;
      const sys = system(i.volts, Number(i.phase));
      const clampBox = group(layer.clamps, { class: "ls-clamp-box", "data-keep-clear": "the clamped legs" });
      out.clampGroup = group(clampBox, { class: `wires sys-${sys}` });
      out.clampReads = [];
      const legW = tall ? 62 : 66;
      const names = ["a", "b", "c"];
      for (let k = 0; k < Math.min(legs, 3); k++) {
        const x = C.x + 30 + k * legW;
        const y0 = C.y, y1 = C.y + (C.legH || 150);
        out.clampGroup.append(svg("line", { x1: x, y1: y0, x2: x, y2: y1, class: `wire w-${names[k]}`, "stroke-width": 7 }));
        // The meter: jaws round the leg, the body hanging under it, the reading on its display.
        const jy = C.y + 52;
        out.clampGroup.append(svg("path", { d: `M${x - 15},${jy} a15,15 0 1 1 30,0 a15,15 0 1 1 -30,0`, class: "sym-line sym-heavy", fill: "none" }));
        const mw = C.meter || 44;
        out.clampGroup.append(svg("rect", { x: x - mw / 2, y: jy + 16, width: mw, height: 62, class: "sym-body" }));
        out.clampGroup.append(svg("rect", { x: x - mw / 2 + 2, y: jy + 22, width: mw - 4, height: 22, class: "eq-nameplate" }));
        out.clampGroup.append(svg("circle", { cx: x, cy: jy + 60, r: 7, class: "sym-body" }));
        const rs = C.readSize || 12;
        out.clampReads.push(thumb ? null : label(clampBox, "", { x, y: C.readSize ? jy + 33 + rs * 0.38 : jy + 37.5, size: rs, anchor: "middle", cls: "t-val", max: mw - 8 }));
      }
      // Beside the clamps on a wide sheet; under them, across the whole sheet, on a phone.
      const tx = C.below ? C.x : C.x + 30 + Math.max(1, Math.min(legs, 3)) * legW + (legs ? -8 : 0);
      const ty = C.below ? C.workY : C.y + 8;
      const rowGap = C.below ? F.note + 8 : 21;
      const room = C.x + C.w - tx;
      out.convTitle = words(layer.words, "", { x: tx, y: ty, size: F.val, cls: "t-name", max: room });
      out.conv = [0, 1, 2, 3, 4].map((n) => words(layer.words, "", { x: tx, y: ty + (C.below ? F.val + 8 : 24) + n * rowGap, size: n === 4 ? F.val : F.note, cls: n === 4 ? "t-val" : "t-note", max: room }));
      out.noClamps = legs ? null : words(layer.words, "No clamp readings given", { x: C.x, y: C.y + 60, size: F.note, cls: "t-note" });

      // ----- the column: the tool's figures stacked under the limit -----
      const K = L.col;
      out.colFrame = group(layer.col, { class: "ls-column", "data-keep-clear": "the column" });
      out.blocks = {
        highest: svg("rect", { x: K.x, width: K.w, class: "eq-device" }),
        notRunning: svg("rect", { x: K.x, width: K.w, class: "eq-cover" }),
        margin: svg("rect", { x: K.x, width: K.w, class: "eq-deadfront" }),
        fresh: svg("rect", { x: K.x, width: K.w, class: "flow-band" }),
        over: svg("rect", { x: K.x, width: K.w, fill: "url(#hatch-fail)", class: "gauge-over" }),
      };
      out.colFrame.append(svg("rect", { x: K.x - 1, y: K.top, width: K.w + 2, height: K.base - K.top, class: "gauge-track" }));
      Object.values(out.blocks).forEach((b) => out.colFrame.append(b));
      out.edge = svg("polyline", { class: "flow-edge", fill: "none" });
      out.colFrame.append(out.edge);
      out.ceiling = svg("line", { x1: K.x - 16, x2: K.x + K.w + 16, y1: K.top, y2: K.top, class: "gauge-tick" });
      out.colFrame.append(out.ceiling);
      out.without = svg("line", { x1: K.x - 6, x2: K.x + K.w + 6, y1: K.base, y2: K.base, class: "dim-line", "stroke-dasharray": "5 4" });
      out.colFrame.append(out.without);
      out.heavyLine = svg("line", { x1: K.x - 6, x2: K.x + K.w + 6, y1: K.base, y2: K.base, class: "dim-line", "stroke-dasharray": "2 4" });
      out.colFrame.append(out.heavyLine);
      out.base = svg("line", { x1: K.x - 16, y1: K.base, x2: K.x + K.w + 16, y2: K.base, class: "ol" });
      out.colFrame.append(out.base);
      out.leaders = group(layer.col, { class: "ls-leaders" });
      out.colLabels = thumb ? [] : [0, 1, 2, 3, 4, 5, 6, 7].map(() => ({
        a: label(layer.words, "", { size: F.val, cls: "t-val", max: K.labelW }),
        b: label(layer.words, "", { size: F.fine, cls: "t-note", max: K.labelW }),
      }));
      out.roomDim = thumb ? null : dimension(tall ? out.colFrame : layer.words, { x1: K.x + K.w / 2, y1: K.base - 1, x2: K.x + K.w / 2, y2: K.base, text: "", size: F.fine });
      // The room's words read across, beside the arrow on a wide sheet and inside the column on a phone.
      out.roomWords = thumb ? null : [0, 1].map((n) => label(tall ? out.colFrame : layer.words, "", {
        x: tall ? K.x + K.w / 2 : K.x - 30, y: K.base - 1, size: n ? F.note : F.val, anchor: tall ? "middle" : "end",
        cls: n ? "dim-words" : "dim-text", max: tall ? K.w - 8 : 76 }));
      out.verdict = verdict(layer.words, { x: tall ? 20 : K.x - 12, y: L.verdictY, size: thumb ? 60 : F.verdict, lineSize: F.line, max: thumb ? 330 : tall ? L.w - 40 : L.w - K.x - 4 });
      return out;
    }

    function drawBills(d, frame) {
      const B = L.bills;
      const u = unitWord(d.i.units);
      clear(p.axis); clear(p.bars);
      p.barWords = group(p.bars, { class: "ls-bar-words" });
      const n = d.months.length || 1;
      const raised = d.raise ? numberIn(d.raise.text) : 0;
      const top = Math.max(...d.months, raised, 1);
      const stepV = niceStep(top, tall ? 3 : 4);
      const max = Math.ceil((top * 1.08) / stepV) * stepV;
      const y = (v) => B.y + B.h - (v / max) * B.h;
      // A figure whose letters a gridline would run through sits just above that line instead. Pixels only.
      const grid = [];
      for (let v = 0; v <= max + 1e-9; v += stepV) grid.push(y(v));
      const clearOfGrid = (base, size) => {
        for (let k = 0; k < 4; k++) {
          const g = grid.find((gy) => gy > base - size * 0.85 - 2 && gy < base + size * 0.25 + 2);
          if (g === undefined) break;
          base = g - size * 0.25 - 3;
        }
        return base;
      };
      for (let v = 0; v <= max + 1e-9; v += stepV) {
        p.axis.append(svg("line", { x1: B.x, y1: y(v), x2: B.x + B.w, y2: y(v), class: "dim-ext", opacity: v ? 0.35 : 1 }));
        if (!thumb) label(p.barWords, num(v), { x: B.x - 8, y: y(v) + 4.5, size: F.bar, anchor: "end", cls: "t-note" });
      }
      if (!thumb) label(p.barWords, u, { x: B.x - 8, y: B.y - 12, size: F.bar, anchor: "end", cls: "t-note" });
      const slot = B.w / n;
      const figSize = tall ? F.bar : F.bar - 1;
      // On a phone the bars stand close: every other month's figure sits a row higher, so no two run together.
      // The peak's own neighbours stay down: the peak's bar, labelled above, already parts them.
      const figAt = (v, k) => clearOfGrid(y(v) - 6 - (tall && k % 2 && Math.abs(k - d.peakAt) !== 1 ? F.bar + 2 : 0), figSize);
      const bw = Math.max(6, slot * 0.64);
      d.months.forEach((v, k) => {
        const x = B.x + slot * k + (slot - bw) / 2;
        const peak = k === d.peakAt;
        const bar = svg("rect", { x, y: y(v), width: bw, height: Math.max(0, y(0) - y(v)), class: peak ? "flow-band" : "eq-device" });
        p.bars.append(bar);
        if (peak) p.bars.append(svg("rect", { x, y: y(v), width: bw, height: Math.max(0, y(0) - y(v)), class: "flow-edge", fill: "none" }));
        if (!thumb) {
          if (!peak && (n <= 14 || k % 2 === 0)) {
            // A sheet-coloured edge round each figure, so a gridline never runs through it.
            const t = label(p.barWords, num(v, { digits: 1 }), { x: x + bw / 2, y: figAt(v, k), size: figSize, anchor: "middle", cls: "t-note", max: slot });
            t.setAttribute("style", "paint-order: stroke; stroke: var(--sheet); stroke-width: 4px; stroke-linejoin: round");
          }
          if (n <= 14 || k % 2 === 0) label(p.barWords, String(k + 1), { x: x + bw / 2, y: y(0) + 17, size: F.bar, anchor: "middle", cls: "t-note" });
        }
      });
      if (!thumb) label(p.barWords, "month", { x: B.x + B.w, y: y(0) + 34, size: F.bar, anchor: "end", cls: "t-note" });
      // The peak, marked, and the raise for coarse data drawn honestly above it, dashed.
      const px = B.x + slot * d.peakAt + slot / 2;
      const pv = d.months[d.peakAt] || 0;
      if (d.raise) {
        p.bars.append(svg("rect", { x: px - bw / 2, y: y(raised), width: bw, height: Math.max(0, y(pv) - y(raised)), class: "flow-edge", fill: "none", "stroke-dasharray": "4 3" }));
      }
      // Lift the peak's words clear of the neighbouring bars' own figures.
      let clearTop = y(d.raise ? raised : pv) - 8;
      const at = Math.max(B.x + 40, Math.min(B.x + B.w - 40, px));
      for (let k = 0; k < n; k++) if (k !== d.peakAt && Math.abs(B.x + slot * k + slot / 2 - at) < 110 + slot / 2) clearTop = Math.min(clearTop, figAt(d.months[k], k) - F.bar - 4);
      const labelTop = clearOfGrid(clearTop, F.fine);
      if (p.peakWords) {
        attr(p.peakWords, { x: at, y: d.raise ? clearOfGrid(labelTop - 18, F.val) : clearOfGrid(labelTop, F.val) });
        setLabel(p.peakWords, `${d.peakText}, month ${d.peakAt + 1}`, 220);
      }
      if (p.raiseWords) {
        attr(p.raiseWords, { x: at, y: labelTop });
        setLabel(p.raiseWords, d.raise ? (tall ? `taken as ${d.raise.text}: this pack's raise` : `taken as ${d.raise.text} (${d.raise.how}): this pack's raise, not code`) : "", tall ? 400 : 330);
      }
      void frame;
    }

    function fillWords(d) {
      const i = d.i;
      const u = unitWord(i.units);
      put(p.billTitle, `The bills: ${d.months.length} months, highest demand each month`);
      const settles = d.state === "marginal" && /15 minute/.test(marginalAdvice(d.answer)) ? ". 15 minute data settles it" : "";
      put(p.billNote, tall ? `${num(i.demand_interval_minutes)} minute demand${settles}` : `${u} from the utility's bills, ${num(i.demand_interval_minutes)} minute demand${settles}`);
      if (p.clampReads) p.clampReads.forEach((n, k) => put(n, `${num(i.phase_amps[k], { digits: 1 })} A`));
      put(p.convTitle, "From the peak month to the highest leg");
      put(p.conv[0], `Peak ${d.raise ? d.raise.text : d.peakText}${d.pf ? ` at ${d.pf}` : ""},`);
      put(p.conv[1], `${num(i.volts)} V ${phaseWords(i)}: ${d.average} on the average phase`);
      put(p.conv[2], d.legs ? "The clamps, read at a busy hour, give the split:" : "No clamps, so the tool adds its own allowance:");
      put(p.conv[3], d.allowance ? `${d.allowance.label.replace(/^Phase allowance, /, "")}, the heaviest leg ${d.allowance.result} over` : d.highestWhy);
      put(p.conv[4], `Highest phase ${d.highestText}`);
    }

    function drawColumn(d, frame) {
      const K = L.col;
      const heavyShown = d.state === "marginal" && d.ends && d.ends.kind === "heavy" && d.heavy;
      const heavyA = heavyShown ? numberIn(d.heavy.text) : 0;
      const max = Math.max(d.limitA, d.totalA, heavyA, 1) * 1.1;
      const y = (a) => K.base - (Math.max(0, a) / max) * (K.base - K.top);
      const blk = p.blocks;
      const set = (node, from, to) => {
        const y1 = y(Math.max(from, to)), y0 = y(Math.min(from, to));
        tween(node, { y: y1, height: Math.max(0, y0 - y1) }, frame);
      };
      const highTop = d.highestA;
      const runTop = highTop + d.notRunningA;
      set(blk.highest, 0, highTop);
      set(blk.notRunning, highTop, runTop);
      set(blk.margin, runTop, d.existingA);
      set(blk.fresh, d.existingA, d.totalA);
      set(blk.over, Math.min(d.totalA, d.limitA), d.totalA > d.limitA ? d.totalA : d.limitA);
      attr(blk.over, { visibility: d.totalA > d.limitA ? "visible" : "hidden" });
      attr(p.edge, { points: `${K.x},${y(d.existingA)} ${K.x},${y(d.totalA)} ${K.x + K.w},${y(d.totalA)} ${K.x + K.w},${y(d.existingA)}` });
      tween(p.ceiling, { y1: y(d.limitA), y2: y(d.limitA) }, frame);
      if (d.withoutRaise) {
        const wa = numberIn(d.withoutRaise.text);
        attr(p.without, { y1: y(wa), y2: y(wa), visibility: "visible" });
      } else attr(p.without, { y1: L.col.base, y2: L.col.base, visibility: "hidden" });
      if (heavyShown) attr(p.heavyLine, { y1: y(heavyA), y2: y(heavyA), visibility: "visible" });
      else attr(p.heavyLine, { y1: L.col.base, y2: L.col.base, visibility: "hidden" });
      p.colFrame.setAttribute("class", `ls-column st-${d.state}`);

      // Words beside the column, each at the top of its own part, spread so none prints over another.
      clear(p.leaders);
      if (!p.colLabels.length) return;
      const items = [
        { want: y(d.limitA), a: `${num(d.limitA)} A ${d.limitWords}`, b: "the limit", at: d.limitA },
        { want: y(d.totalA), a: `${d.totalText} total as worked`, b: `${d.pct ? `${d.pct} of the limit` : ""}${d.raise ? `${d.pct ? ", " : ""}raised` : ""}`, at: d.totalA },
        { want: y((d.existingA + d.totalA) / 2), a: `+ ${d.newText.replace(/ \(.*$/, "")} new load`, b: (d.newText.match(/\((.*)\)/) || [])[1] || "as given, not continuous", at: (d.existingA + d.totalA) / 2 },
        { want: y((runTop + d.existingA) / 2), a: `× 1.25 = ${d.existingText} existing`, b: "the code's margin on a measured peak", at: (runTop + d.existingA) / 2 },
        { want: y(highTop / 2), a: `${d.highestText} highest phase`, b: "the peak month, on its heaviest leg", at: highTop / 2 },
      ];
      if (d.notRunningA > 0) items.push({ want: y((highTop + runTop) / 2), a: `+ ${d.notRunningText} not running`, b: "what the meter did not see", at: (highTop + runTop) / 2 });
      if (d.withoutRaise) items.push({ want: y(numberIn(d.withoutRaise.text)), a: /raise/.test(d.withoutRaise.label) ? `${d.withoutRaise.text} as recorded` : /allowance/.test(d.withoutRaise.label) ? `${d.withoutRaise.text}, no allowance` : `${d.withoutRaise.text} ${d.withoutRaise.label}`,
        b: /raise/.test(d.withoutRaise.label) ? "without this pack's raise, dashed" : /allowance/.test(d.withoutRaise.label) ? "nobody measured it, dashed" : "dashed", at: numberIn(d.withoutRaise.text) });
      if (heavyShown) items.push({ want: y(heavyA), a: `${d.heavy.text} at the heavy end`, b: d.heavy.how, at: heavyA });
      const rowH = F.val + F.fine + 6;
      const placed = spread(items.map((it) => ({ ...it, want: it.want - F.val * 0.4, h: rowH })), 6, K.top - 18, K.base + 6);
      p.colLabels.forEach((n, k) => {
        const it = placed[k];
        if (!it) { setLabel(n.a, ""); setLabel(n.b, ""); return; }
        attr(n.a, { x: K.labelX + 10, y: it.y + F.val * 0.8 });
        attr(n.b, { x: K.labelX + 10, y: it.y + F.val * 0.8 + F.fine + 4 });
        setLabel(n.a, it.a); setLabel(n.b, it.b);
        const ly = it.y + F.val * 0.5;
        p.leaders.append(svg("polyline", { points: `${K.x + K.w},${y(it.at)} ${K.x + K.w + 8},${y(it.at)} ${K.labelX},${ly} ${K.labelX + 6},${ly}`, class: "leader-line" }));
      });
      // Beside the column: what is left after this load, from its total up to the limit, as the tool says it;
      // or, when the tool is MARGINAL, the span between the two ends it names.
      if (p.roomDim) {
        const marg = d.state === "marginal" && d.ends;
        const span = marg ? [numberIn(d.ends.lo.text), numberIn(d.ends.hi.text)]
          : d.state === "pass" && d.under ? [d.totalA, d.limitA] : null;
        if (span && span[1] > span[0]) {
          const x = K.x - 22;
          p.roomDim.update({ x1: x, y1: y(span[1]), x2: x, y2: y(span[0]), text: "" });
          attr(p.roomDim.node, { visibility: "visible" });
          const my = (y(span[1]) + y(span[0])) / 2;
          const fits = y(span[0]) - y(span[1]) > F.val + F.note + 8;
          const said = marg ? [d.ends.lo.text, `to ${d.ends.hi.text}`] : [d.under, "left"];
          p.roomWords.forEach((w, n) => {
            attr(w, { y: fits ? my - 2 + n * (F.note + 3) : y(span[1]) - 6 - (1 - n) * (F.note + 3), visibility: "visible" });
            setLabel(w, said[n]);
          });
        } else {
          const mid = L.col.x + L.col.w / 2;
          p.roomDim.update({ x1: mid, y1: L.col.base - 1, x2: mid, y2: L.col.base, text: "" });
          attr(p.roomDim.node, { visibility: "hidden" });
          p.roomWords.forEach((w) => { attr(w, { y: L.col.base - 1, visibility: "hidden" }); setLabel(w, ""); });
        }
      }
    }

    return (frame) => {
      const i = frame.inputs;
      const key = JSON.stringify([Array.isArray(i.phase_amps) ? i.phase_amps.length : 0, i.volts, i.phase]);
      if (key !== shape) { p = makeParts(frame); shape = key; }
      const d = read(frame);
      d.legs = p.legs;
      drawBills(d, frame);
      fillWords(d);
      drawColumn(d, frame);
      const ew = endWords(d);
      let line = d.roomWords;
      if (d.state === "marginal") line = ew ? `${d.ends.lo.text} ${ew.lo}, ${d.ends.hi.text} ${ew.hi}` : marginalAdvice(d.answer);
      else if (d.roomA !== null) line = d.state === "pass" && d.under ? `${d.under} left; ${d.roomText} fits in its place` : `In its place, up to ${d.roomText} fits`;
      p.verdict.update({ state: d.state, figure: d.state === "marginal" && ew ? "" : d.pct, line: thumb ? "" : line });
      root.setAttribute("data-state", d.state);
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
    const d = T.draw(art), a = f.result.answer || {};
    // A year of demand, month by month, the peak month in amber; at the right, the service's total as
    // counted (the existing load at 1.25 plus the new load) against its rating.
    const months = (f.inputs.monthly_demands || []).map(T.n);
    const top = Math.max(...months, 1), peak = months.indexOf(top);
    months.forEach((v, k) => {
      const hgt = 150 * (v / top);
      d("rect", { x: 24 + k * 25, y: 192 - hgt, width: 18, height: hgt, style: T.ink(2, k === peak ? "var(--amber)" : "color-mix(in srgb, var(--ink) 70%, var(--sheet))") });
    });
    const rating = T.n(f.inputs.rating_amps);
    const existing = T.n(T.numberIn(T.maybe(a, ["existing x 1.25"], "0")));
    const added = T.n(T.numberIn(T.maybe(a, ["new load counted"], "0")));
    const scale = Math.max(rating, existing + added) * 1.08 || 1, H = 172, base = 194, x = 356, w = 74;
    const px = (v) => H * Math.min(1, v / scale);
    d("rect", { x, y: base - H, width: w, height: H, style: T.ink(2, "var(--grid-2)") });
    d("rect", { x: x + 2, y: base - px(existing), width: w - 4, height: px(existing), style: { fill: "color-mix(in srgb, var(--ink) 70%, var(--sheet))" } });
    d("rect", { x: x + 2, y: base - px(existing + added), width: w - 4, height: px(existing + added) - px(existing), style: { fill: "var(--amber)" } });
    d("line", { x1: x - 12, y1: base - px(rating), x2: x + w + 12, y2: base - px(rating), style: { stroke: "var(--ink)", "stroke-width": 4 } });
    const h = headline(f);
    t.figure(`${h.value} ${h.unit}`.trim(), h.state);
  };
}
