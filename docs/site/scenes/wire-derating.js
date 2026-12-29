// Card 08, wire derating. What a person should SEE: a 90 °C wire's rating is a heat budget, the hot air and
// the full pipe each spend part of it before any current arrives, and the lug at the end holds the same wire
// to its own cooler column however much budget is left, so the smaller of the two is all the wire is good for.
// The decision: does this size carry this load in this air and this pipe, or do I go up a size or split the
// pipe? Every figure on the drawing is an input or is read from the wire-derating tool's own steps and checks.

import {
  svg, group, clear, pick, maybe, numberIn, step, check, worst, num, label, setLabel, attr, tween,
  dimension, stateShape, STATE_WORDS, wrapLines,
} from "../kit/stage.js";

const SIZES = ["14", "12", "10", "8", "6", "4", "3", "2", "1", "1/0", "2/0", "3/0", "4/0",
  "250", "300", "350", "400", "500", "600", "700", "750", "800", "900", "1000"];

// ---------- reading the tool's answer ----------

const degrees = (col) => String(col || "").replace(/^(\d+)\s*C\b.*$/, "$1 °C");
const sizeWords = (size) => (Number(size) >= 250 ? `${size} kcmil` : String(size).includes("/") ? String(size) : `#${size}`);
const metalWords = (m) => (/^al/i.test(String(m)) ? "Al" : "Cu");

// "80 A against 84.0 A" as the check wrote it; the last such pair, after any MARGINAL question.
function pairIn(detail) {
  const all = [...String(detail || "").matchAll(/(\d[\d,]*(?:\.\d+)?) A against (\d[\d,]*(?:\.\d+)?) A/g)];
  const m = all[all.length - 1];
  return m ? { a: m[1], b: m[2], aA: numberIn(m[1]), bA: numberIn(m[2]) } : null;
}

function read(result) {
  const start = step(result, "Start from the insulation column");
  const amb = step(result, "Ambient correction");
  const bund = step(result, "Bundling adjustment");
  const der = step(result, "Derated ampacity");
  const term = step(result, "Terminal column");
  const held = step(result, "Column the wire is held to");
  const limit = step(result, "Terminal limit");
  const answer = pick(result, "answer");
  // The square-root line as the tool wrote it: sqrt((90 - 40.0) / (90 - 30)).
  const sub = String(amb.substitution).match(/\(\((\d+) - ([\d.]+)\) \/ \((\d+) - (\d+)\)\)/);
  const c1 = check(result, "Condition 1");
  const c2 = check(result, "Condition 2");
  const c3 = check(result, "The wire is protected");
  const out = {
    ins: (String(start.formula).match(/(\d+)C column/) || [])[1] || "",
    basis: (String(start.formula).match(/, (\d+) C,/) || [])[1] || "",
    base: numberIn(start.result), baseText: start.result,
    fa: Number(amb.result), faText: amb.result,
    worked: sub ? sub[2] : "",
    fb: Number(bund.result), fbText: bund.result, count: String(bund.substitution),
    derated: numberIn(der.result), deratedText: der.result,
    term: term.result, termWhy: String(term.substitution),
    held: held.result,
    cap: numberIn(limit.result), capText: limit.result,
    usable: numberIn(pick(answer, ["usable ampacity"])), usableText: pick(answer, ["usable ampacity"]),
    // No load given: the tool checks nothing and says nothing about a load.
    load: String(maybe(answer, ["the load"], "") || ""),
    smallest: maybe(answer, ["smallest wire for the load"], null),
    c1: c1 && { state: c1.state, pair: pairIn(c1.detail) },
    c2: c2 && { state: c2.state, pair: pairIn(c2.detail) },
    c3: c3 && { state: c3.state, device: (String(c3.name).match(/([\d.]+) A device/) || [])[1] || "", detail: String(c3.detail) },
    state: worst((result.checks || []).map((c) => c.state)) || "none",
  };
  out.formula = sub ? `√((${sub[1]} − ${tidy(sub[2])}) ÷ (${sub[3]} − ${sub[4]}))` : "";
  return out;
}

// "40.0" reads "40". Words only.
const tidy = (t) => String(t).replace(/\.0+$/, "");
// The lug's own column, and what the limit is held to: the cooler of the lug and the insulation.
const lugOf = (r) => degrees(r.term);
const heldOf = (r) => degrees(r.held);
const capBy = (r) => (r.held === r.term ? `the ${lugOf(r)} lug` : `its ${heldOf(r)} insulation`);
// The air the tool worked the heat factor at (a rooftop in the sun adds to the air given), else the air given.
const airOf = (r, i) => (r.worked !== "" ? r.worked : i.ambient_c);

// The tool's own sentence about the load, cut at the first colon; the rest goes on the next line. A MARGINAL
// answer is its question first, then what the tool says the good answer would give.
const loadLines = (r) => {
  const s = r.load;
  if (/^MARGINAL\./.test(s)) {
    const said = s.replace(/^MARGINAL\.\s*/, "").split(/(?<=[.?])\s+/);
    const good = said.find((t) => /^If /.test(t)) || said[said.length - 1];
    return { marginal: true, first: said[0], rest: good };
  }
  const at = s.indexOf(": ");
  return at > 0 ? { first: s.slice(0, at), rest: s.slice(at + 2) } : { first: s, rest: "" };
};

// The tool's words for the picture, sentence by sentence. Its reasons, code sections and the inputs to send
// are in the checks under the picture, so they are left out here.
const sentences = (t) => String(t).replace(/^MARGINAL\.\s*/, "").split(/(?<=[.?])\s+/)
  .filter((x) => x && !/\(believed to match|[a-z]_[a-z]|^Give /.test(x));

// The device check: what this wire allows, then each question the tool still has.
const deviceSays = (c3) => {
  const said = sentences(c3.detail);
  const allows = `The ${c3.device} A device: ${said.pop()}`;
  return { all: [allows, ...said].join(" "), first: [allows, ...said.slice(0, 1)].join(" ") };
};

// Push labels along one axis so none overlaps the next; keeps them between lo and hi.
function spread(items, gap, lo, hi) {
  const list = items.filter(Boolean).sort((a, b) => a.at - b.at);
  for (let i = 1; i < list.length; i++) {
    const need = (list[i - 1].size + list[i].size) / 2 + gap;
    if (list[i].at - list[i - 1].at < need) list[i].at = list[i - 1].at + need;
  }
  const over = list.length ? list[list.length - 1].at + list[list.length - 1].size / 2 - hi : 0;
  if (over > 0) for (const it of list) it.at -= over;
  for (let i = list.length - 2; i >= 0; i--) {
    const need = (list[i].size + list[i + 1].size) / 2 + gap;
    if (list[i + 1].at - list[i].at < need) list[i].at = list[i + 1].at - need;
  }
  const under = list.length ? lo - (list[0].at - list[0].size / 2) : 0;
  if (under > 0) for (const it of list) it.at += under;
  return list;
}

// ---------- layout ----------
// Wide is 1000 x 650: the run in elevation across the top (lug, pipe, the hot room with its thermometer, the
// load) and the two limits under it on one amp scale. Tall is 480 x 1000: the same, stacked, with the pipe's
// section as its own detail. The printed sheet sets the wide drawing 7.4 in wide (710 px), so no wide word is
// under 15.5 units (11 px there).
const WIDE = {
  w: 1000, h: 650,
  box: { x: 16, y: 34, w: 156, h: 286 }, brk: { x: 58, y: 116, w: 62, h: 92 }, pipeY: 246, pipeD: 30,
  pipeEnd: 866, room: { x1: 292, x2: 722, y1: 22, y2: 326, wall: 16 },
  therm: { x: 586, top: 44, bottom: 190, labelEnd: 562 },
  bubble: { x: 232, y: 128, r: 50 }, countAt: { x: 232, y: 290, anchor: "middle" },
  roomWords: { x: 312, y: 280 }, formula: { x: 690, y: 280 },
  // Wide enough that "non-continuous" reads at full size inside it.
  load: { x: 864, y: 204, w: 130, h: 84 },
  rows: { x0: 312, x1: 968, labelX: 20, a: 404, b: 514, h: 26, labelW: 284 },
  verdictY: 582, said: { lines: 3, step: 20 }, font: { name: 17, val: 16, note: 15.5, big: 30, tag: 16, check: 15.5, usable: 17, dimw: 15.5 },
};
// On a phone the tall sheet is drawn at about 0.7, so no word is under 16 units (11 px) and the figures and
// the verdict are 19 or more (13 px); the heat factor's working goes to the caption and the load's amps, which
// the first bar's check repeats, are left off.
const TALL = {
  w: 480, h: 1030,
  box: { x: 10, y: 34, w: 126, h: 250 }, brk: { x: 46, y: 122, w: 54, h: 70 }, pipeY: 232, pipeD: 28,
  pipeEnd: 418, room: { x1: 146, x2: 410, y1: 22, y2: 344, wall: 12 },
  therm: { x: 376, top: 44, bottom: 176, labelEnd: 354 },
  bubble: { x: 92, y: 420, r: 46 }, countAt: { x: 156, y: 404, anchor: "start" },
  roomWords: { x: 162, y: 276 }, formula: null,
  load: { x: 418, y: 200, w: 56, h: 64 },
  rows: { x0: 20, x1: 460, labelX: 20, a: 600, b: 782, h: 26, labelW: 440, stacked: true },
  verdictY: 878, said: { lines: 6, step: 21 }, font: { name: 17, val: 19, note: 16, big: 28, tag: 16, check: 19, usable: 19, dimw: 19 },
};

export default {
  tool: "wire-derating",
  question: "What will this wire really carry here?",
  size: [WIDE.w, WIDE.h],
  thumbView: T.THUMB.view,
  tall: [TALL.w, TALL.h],
  knobs: [
    { path: "size", label: "Wire size", short: "Size", unit: "AWG or kcmil", options: SIZES },
    { path: "ambient_c", label: "Hottest air on the run", short: "Heat", unit: "°C", min: 10, max: 80, step: 1 },
    { path: "ccc", label: "Current-carrying wires in the pipe", short: "Wires", unit: "", min: 1, max: 30, step: 1 },
    { path: "terminals_marked_75c", label: "Breaker and gear marked 75 °C", short: "Lugs", unit: "", options: ["yes", "no"] },
    { path: "noncontinuous_amps", label: "Load (non-continuous)", short: "Load", unit: "A", min: 5, max: 250, step: 1 },
  ],
  sweep: {
    path: "ambient_c", label: "Hottest air on the run", unit: "°C", min: 10, max: 80, step: 1,
    y: (frame) => numberIn(pick(frame.result, ["answer", "usable ampacity"])),
    yLabel: "Usable ampacity", yUnit: "A",
    // The line is the load the tool compared with this curve (Condition 2), drawn only while that comparison
    // decides the state. When the device check or the lug check is worse, the tool compared something else
    // (the device against what the wire allows, or the sized load against the lug), so no line is drawn.
    limit: (frame) => {
      const r = read(frame.result);
      if (!r.c2 || !r.c2.pair) return NaN;
      const rank = (c) => (c ? ({ fail: 4, hold: 3, marginal: 2, pass: 1 }[c.state] || 0) : 0);
      return rank(r.c2) >= Math.max(rank(r.c1), rank(r.c3)) ? r.c2.pair.aA : NaN;
    },
    limitLabel: "The load",
  },

  // For the label check: the longest notes under the verdict, which no knob's end reaches.
  views: (inputs) => [
    { what: "50 °C, with the receptacle question open", inputs: { ...inputs, ambient_c: 50 } },
    { what: "THHW that may be damp, too small", inputs: { ...inputs, insulation: "THHW", ambient_c: 50 } },
    { what: "THHW that may be damp, close", inputs: { ...inputs, insulation: "THHW", ambient_c: 10, noncontinuous_amps: 100 } },
    { what: "lugs not read and the receptacle question open", inputs: { ...inputs, terminals_marked_75c: "", ambient_c: 10, ccc: 1, device_amps: 90, noncontinuous_amps: 250 } },
  ],

  headline(frame) {
    const r = read(frame.result);
    const said = loadLines(r);
    const smallest = r.smallest ? ` Smallest wire that passes${said.marginal ? " every way" : ""}: ${r.smallest}.` : "";
    const why = r.usable < r.cap ? `${r.deratedText} after the heat and the pipe, under the ${r.capText} ${capBy(r)} allows`
      : `held to the ${r.capText} ${capBy(r)} allows; derated it would be ${r.deratedText}`;
    return {
      value: tidyA(r.usableText), unit: "A",
      says: said.marginal ? `usable: ${why}. ${said.first} ${said.rest}${smallest}` : r.load ? `usable: ${why}. It ${said.first}.${smallest}`
        : `usable: ${why}. No load given, so none was checked.`,
      state: r.state,
    };
  },

  caption(frame) {
    const i = frame.inputs;
    const r = read(frame.result);
    const working = frame.layout === "tall" && r.formula ? `The heat factor: ${r.formula} = ${r.faText}. ` : "";
    return `${working}The ${num(i.ccc)} current-carrying wires are drawn in ink: the tool is not told the voltage, so no phase colours. ` +
      "Both bars are on one amp scale; the hatched part is what heat and the full pipe take, by the tool's own factors, and the " +
      "amber marks are the load it checks against each. The load knob is the non-continuous amps; continuous load is in the form. Not to scale.";
  },

  describe(frame) {
    const r = read(frame.result);
    const i = frame.inputs;
    const parts = [`${sizeWords(i.size)} ${metalWords(i.material)} ${i.insulation}, ${r.ins} °C column: ${r.baseText} in the table.`,
      `Hottest air ${tidy(airOf(r, i))} °C, factor ${r.faText}. ${r.count}, factor ${r.fbText}. Derated: ${r.deratedText}.`,
      `The lug: ${r.termWhy}, so the ${lugOf(r)} column${r.held === r.term ? "" : `, but the wire is held to its ${heldOf(r)} column`}, ${r.capText}. Usable: ${r.usableText}.`];
    if (r.c2 && r.c2.pair) parts.push(`Load ${r.c2.pair.a} A against ${r.c2.pair.b} A derated: ${STATE_WORDS[r.c2.state]}.`);
    if (r.c1 && r.c1.pair) parts.push(`Sized load ${r.c1.pair.a} A against ${r.c1.pair.b} A ${r.held === r.term ? "at the lug" : `at its ${heldOf(r)} column`}: ${STATE_WORDS[r.c1.state]}.`);
    if (r.c3) parts.push(`${deviceSays(r.c3).all} ${STATE_WORDS[r.c3.state]}.`);
    const said = loadLines(r);
    parts.push(said.marginal ? `The tool asks: ${said.first} ${said.rest}` : r.load ? `The tool says the wire ${sentences(r.load).join(" ").replace(/\.?$/, ".")}`
      : "No load given, so none was checked.");
    return parts.join(" ");
  },

  textFloor: true,
  build(stage) {
    if (stage.thumb) return thumbPicture(stage.root, (f) => this.headline(f));
    const tall = stage.layout === "tall";
    const L = tall ? TALL : WIDE;
    const F = L.font;
    const thumb = stage.thumb;
    const root = stage.root;
    const layer = {
      room: group(root, { class: "wd-room" }),
      run: group(root, { class: "wd-run" }),
      parts: group(root, { class: "wd-parts" }),
      bars: group(root, { class: "wd-bars" }),
      words: group(root, { class: "wd-words" }),
    };
    const T = (parent, text, o) => label(parent, text, o);
    const fine = (parent, text, o) => (thumb ? null : label(parent, text, o));
    const put = (node, text, max) => { if (node) setLabel(node, text, max); };
    let p = null;
    let shape = null;

    // ----- the run: lug, pipe, hot room, load -----
    function makeRun() {
      const { box, brk, room } = L;
      const y = L.pipeY;
      // The room the run crosses: walls cut where the pipe goes through, its air tinted by how hot it is.
      // The room's air as a wash that deepens from pale amber to red as it gets hotter, hottest at the ceiling.
      const gid = `wd-air-${Math.random().toString(36).slice(2, 8)}`;
      const grad = svg("linearGradient", { id: gid, x1: 0, y1: 0, x2: 0, y2: 1 });
      p.airTop = svg("stop", { offset: "0" });
      p.airLow = svg("stop", { offset: "1" });
      grad.append(p.airTop, p.airLow);
      const defsNode = svg("defs", {});
      defsNode.append(grad);
      layer.room.append(defsNode);
      p.air = svg("rect", { x: room.x1 + room.wall, y: room.y1, width: room.x2 - room.x1 - 2 * room.wall, height: room.y2 - room.y1,
        fill: `url(#${gid})` });
      layer.room.append(p.air);
      // A red glow round the pipe where it crosses the hot air.
      p.glow = svg("rect", { x: room.x1 + room.wall, y: L.pipeY - L.pipeD / 2 - 9, width: room.x2 - room.x1 - 2 * room.wall, height: L.pipeD + 18,
        rx: 9, style: { fill: "var(--fail)" }, opacity: 0 });
      layer.room.append(p.glow);
      for (const wx of [room.x1, room.x2 - room.wall]) {
        layer.room.append(svg("rect", { x: wx, y: room.y1, width: room.wall, height: room.y2 - room.y1, fill: "url(#hatch-off)",
          style: { stroke: "var(--ink-2)", "stroke-width": 1.2 } }));
        layer.room.append(svg("rect", { x: wx - 3, y: y - L.pipeD / 2 - 5, width: room.wall + 6, height: L.pipeD + 10,
          style: { fill: "var(--sheet)", stroke: "var(--ink-2)", "stroke-width": 1 } }));
      }
      layer.room.append(svg("line", { x1: room.x1, y1: room.y2, x2: room.x2, y2: room.y2, style: { stroke: "var(--ink-2)", "stroke-width": 2 } }));

      // The enclosure and the breaker the run lands on, its lug where the wire is held.
      p.box = svg("rect", { x: box.x, y: box.y, width: box.w, height: box.h, class: "eq-body" });
      layer.parts.append(p.box);
      layer.parts.append(svg("rect", { x: box.x + 7, y: box.y + 7, width: box.w - 14, height: box.h - 14, class: "eq-deadfront" }));
      p.brk = group(layer.parts, { "data-keep-clear": "the breaker and its lug" });
      p.brk.append(svg("rect", { x: brk.x, y: brk.y, width: brk.w, height: brk.h, class: "eq-device eq-device-on" }));
      p.brk.append(svg("rect", { x: brk.x + brk.w / 2 - 7, y: brk.y + brk.h * 0.28, width: 14, height: brk.h * 0.36, class: "eq-handle" }));
      const lug = { x: brk.x + brk.w / 2 - 15, y: brk.y + brk.h, w: 30, h: 20 };
      p.lug = svg("rect", { x: lug.x, y: lug.y, width: lug.w, height: lug.h, class: "eq-lugs" });
      p.brk.append(p.lug, svg("circle", { cx: lug.x + lug.w / 2, cy: lug.y + 8, r: 4.2, class: "eq-screw" }));
      p.lugAt = [lug.x + lug.w / 2, lug.y + lug.h];
      p.devWords = fine(layer.words, "", { x: box.x + box.w / 2, y: box.y + 30, size: tall ? F.val + 3 : F.name, anchor: "middle", cls: "t-name", max: box.w - 18 });
      p.lugWords = fine(layer.words, "", { x: box.x + box.w / 2, y: box.y + 52, size: F.tag, anchor: "middle", cls: "t-val", max: box.w - 18 });
      p.lugWhy = [0, 1].map(() => fine(layer.words, "", { x: box.x + box.w / 2, y: box.y + 72, size: F.note, anchor: "middle", cls: "t-note", max: box.w - 18 }));

      // The pipe and the wires in it.
      p.wires = group(layer.run, { class: "wires sys-plain" });
      p.landing = svg("polyline", { class: "wire", "stroke-width": 2.4, fill: "none",
        points: `${p.lugAt[0]},${p.lugAt[1]} ${p.lugAt[0]},${y} ${box.x + box.w + 4},${y}` });
      layer.run.append(p.landing);
      const pipe = [box.x + box.w, L.pipeEnd];
      const walls = [y - L.pipeD / 2, y + L.pipeD / 2];
      for (const wy of walls) layer.run.append(svg("line", { x1: pipe[0], y1: wy, x2: pipe[1], y2: wy, class: "rw-edge" }));
      for (let cx = pipe[0] + 60; cx < pipe[1] - 20; cx += tall ? 50 : 72) {
        if (cx > room.x1 - 14 && cx < room.x1 + room.wall + 14) continue;
        if (cx > room.x2 - room.wall - 14 && cx < room.x2 + 14) continue;
        layer.run.append(svg("rect", { x: cx - 3, y: walls[0] - 2, width: 6, height: L.pipeD + 4, class: "rw-coupling" }));
      }
      p.pipe = pipe;
      // Where the load check fails, the stretch of pipe in the hot air is hatched: that is where it overheats.
      p.hotPipe = svg("rect", { x: room.x1 + room.wall, y: walls[0], width: room.x2 - room.x1 - 2 * room.wall, height: L.pipeD,
        fill: "url(#hatch-fail)", opacity: 0.55, visibility: "hidden" });
      layer.run.append(p.hotPipe);
      // The same wires, drawn again inside the hot room in red, as strong as the room is hot.
      p.hotWires = group(layer.run, { opacity: 0 });

      // The air: its temperature in words and on a thermometer hung in the room.
      const rw = L.roomWords;
      p.airTitle = fine(layer.words, "Hottest air on the run", { x: rw.x, y: rw.y, size: F.note, cls: "t-note" });
      p.airBig = T(layer.words, "", { x: rw.x, y: rw.y + 34, size: F.big, cls: "t-big" });
      p.airFactor = tall ? fine(layer.words, "", { x: rw.x + 92, y: rw.y + 34, size: F.val, cls: "t-val" }) : null;
      p.formula = tall ? null
        : (thumb ? null : [
          T(layer.words, "", { x: L.formula.x, y: L.formula.y + 34, size: F.big * 0.8, anchor: "end", cls: "t-big" }),
          T(layer.words, "", { x: L.formula.x, y: L.formula.y, size: F.note, anchor: "end", cls: "t-note" }),
        ]);
      for (const n of [].concat(p.formula || [], p.airTitle || [], p.airBig || [])) halo(n);
      const th = L.therm;
      p.therm = group(layer.parts, { "data-keep-clear": "the thermometer" });
      p.therm.append(svg("rect", { x: th.x - 7, y: th.top - 6, width: 14, height: th.bottom - th.top + 6, rx: 7, class: "eq-deadfront",
        style: { stroke: "var(--ink)", "stroke-width": 1.6 } }));
      p.fluid = svg("rect", { x: th.x - 3.5, y: th.bottom, width: 7, height: 0, style: { fill: "var(--amber)", stroke: "var(--ink)", "stroke-width": 0.8 } });
      p.therm.append(p.fluid, svg("circle", { cx: th.x, cy: th.bottom + 10, r: 10, style: { fill: "var(--amber)", stroke: "var(--ink)", "stroke-width": 1.6 } }));
      p.thermMarks = group(layer.words, {});
      p.bracket = group(layer.words, {});

      // The pipe cut across: every current-carrying wire, and the ground that does not count.
      const b = L.bubble;
      p.bubble = group(layer.parts, { "data-keep-clear": "the pipe's cross-section" });
      if (!tall) {
        layer.parts.append(svg("polyline", { points: `${b.x},${b.y + b.r} ${b.x},${y - L.pipeD / 2 - 2}`, class: "leader-line" }));
        layer.parts.append(svg("circle", { cx: b.x, cy: y - L.pipeD / 2 - 2, r: 2.6, class: "leader-dot" }));
      } else {
        p.secTitle = fine(layer.words, "The pipe cut across", { x: L.countAt.x, y: L.countAt.y - 22, size: F.name, cls: "t-name" });
      }
      const cw = tall ? L.w - L.countAt.x - 12 : L.room.x1 - L.box.x - L.box.w - 10;
      // Wide, the gap between the box and the room is narrow: "6 carry", "current", "not the ground" on
      // three lines at full size, never one line squeezed smaller.
      const cy = tall ? L.countAt.y : L.countAt.y - 4;
      p.count = fine(layer.words, "", { x: L.countAt.x, y: cy, size: F.val, anchor: L.countAt.anchor, cls: "t-val", max: cw });
      p.count2 = tall ? null : fine(layer.words, "", { x: L.countAt.x, y: cy + 18, size: F.val, anchor: L.countAt.anchor, cls: "t-val", max: cw });
      p.countNote = fine(layer.words, "", { x: L.countAt.x, y: cy + (tall ? 18 : 36), size: F.note, anchor: L.countAt.anchor, cls: "t-note", max: cw });

      // The load at the far end.
      const ld = L.load;
      const loadG = group(layer.parts, { "data-keep-clear": "the load" });
      loadG.append(svg("rect", { x: ld.x, y: ld.y, width: ld.w, height: ld.h, class: "sym-body" }));
      p.loadName = fine(loadG, "Load", { x: ld.x + ld.w / 2, y: ld.y + 24, size: F.note + 1, anchor: "middle", cls: "t-name" });
      p.loadAmps = tall ? null : fine(loadG, "", { x: ld.x + ld.w / 2, y: ld.y + 46, size: F.val, anchor: "middle", cls: "t-val", max: ld.w - 10 });
      p.loadKind = tall ? null : fine(loadG, "", { x: ld.x + ld.w / 2, y: ld.y + 66, size: F.note, anchor: "middle", cls: "t-note", max: ld.w - 6 });
    }

    // ----- the two limits on one amp scale -----
    // Where a row's words start: beside the bar (wide) or above it (tall).
    const rowTop = (y) => (!L.rows.stacked ? y - 6 : y === L.rows.a ? y - 110 : y - 72);

    function makeRows() {
      const R = L.rows;
      const row = (y, title) => {
        const o = { y };
        const ly = rowTop(y);
        o.title = T(layer.words, title, { x: R.labelX, y: ly, size: F.name, cls: "t-name", max: R.labelW });
        o.sub = fine(layer.words, "", { x: R.labelX, y: ly + 20, size: F.note, cls: "t-note", max: R.labelW });
        o.mark = group(layer.words, {});
        o.check = fine(layer.words, "", { x: R.labelX + 24, y: ly + 44, size: F.check, cls: "t-val", max: R.labelW - 24 });
        o.g = group(layer.bars, { "data-keep-clear": `the bar for ${title.toLowerCase()}` });
        o.track = svg("rect", { x: R.x0, y, width: 0, height: R.h, class: "gauge-track" });
        o.solid = svg("rect", { x: R.x0, y, width: 0, height: R.h });
        o.bite = svg("rect", { x: R.x0, y, width: 0, height: R.h, fill: "url(#hatch-hold)", style: { stroke: "var(--hold)", "stroke-width": 1.2 } });
        o.loadLine = svg("line", { x1: R.x0, y1: y - 9, x2: R.x0, y2: y + R.h + 9, style: { stroke: "var(--ink)", "stroke-width": 3 } });
        o.loadTip = svg("path", { d: "", style: { fill: "var(--amber)", stroke: "var(--ink)", "stroke-width": 1.2 } });
        o.g.append(o.track, o.solid, o.bite, o.loadLine, o.loadTip);
        o.end = T(layer.words, "", { x: R.x0, y: y + R.h + 25, size: F.val, cls: "t-val" });
        halo(o.end);
        return o;
      };
      p.a = row(R.a, thumb ? "The wire" : "What the wire carries here");
      p.b = row(R.b, thumb ? "The lug" : "What the lug allows");
      p.a.baseTick = svg("line", { style: { stroke: "var(--ink)", "stroke-width": 2 } });
      p.a.g.append(p.a.baseTick);
      p.a.baseWords = fine(layer.words, "", { x: R.x0, y: R.a + R.h + 25, size: F.note, cls: "t-note" });
      p.b.g.append(p.b.end);
      p.a.dims = thumb ? [] : [0, 1].map(() => dimension(layer.words, { x1: 0, y1: 0, x2: 1, y2: 0, text: "" }));
      p.a.dimWords = thumb ? [] : [0, 1].map(() => T(layer.words, "", { size: F.dimw, anchor: "middle", cls: "t-val dim-words dim-blue" }));
      p.usable = svg("path", { fill: "none", style: { stroke: "var(--ink)", "stroke-width": 1.6, "stroke-dasharray": "6 4" } });
      layer.bars.append(p.usable);
      p.usableWords = fine(layer.words, "", { size: F.usable, anchor: "middle", cls: "t-name" });
      // The verdict on the load, and the device check under it.
      const vx = R.labelX;
      p.verdict = group(layer.words, { class: "verdict" });
      p.vMark = group(p.verdict, {});
      p.vWord = T(p.verdict, "", { x: vx + 40, y: L.verdictY + F.big * 0.36, size: F.big, cls: "verdict-word" });
      // What the tool says of the load, then the device or the way out: each on as many lines as it needs.
      const lines = (o) => Array.from({ length: L.said.lines }, () => fine(layer.words, "", o));
      p.vLine = lines({ size: F.val, cls: "t-val" });
      p.vMore = lines({ x: vx + 22, size: F.note, cls: "t-note" });
      p.vMoreMark = group(layer.words, {});
    }

    function makeParts(frame) {
      Object.values(layer).forEach(clear);
      p = {};
      makeRun();
      makeRows();
      return p;
    }

    // ----- what moves with the knobs -----
    function drawBubble(i) {
      clear(p.bubble);
      const b = L.bubble;
      const n = Math.max(1, Math.round(Number(i.ccc) || 1));
      p.bubble.append(svg("circle", { cx: b.x, cy: b.y, r: b.r, class: "rw-wall" }));
      p.bubble.append(svg("circle", { cx: b.x, cy: b.y, r: b.r - 4, class: "rw-bore" }));
      // Rings of six, twelve, eighteen: the fewest rings that hold the wires and the ground.
      const total = n + 1;
      let rings = 0, room = 1;
      while (room < total) { rings++; room += 6 * rings; }
      const inner = b.r - 6;
      const wr = Math.min(inner * 0.5, (inner / (2 * rings + 1)) * 0.98);
      const spots = [[0, 0]];
      for (let k = 1; k <= rings; k++) for (let s = 0; s < 6 * k; s++) {
        const a = -Math.PI / 2 + (s * 2 * Math.PI) / (6 * k);
        spots.push([Math.cos(a) * k * 2 * wr, Math.sin(a) * k * 2 * wr]);
      }
      const metal = /^al/i.test(String(i.material)) ? "xs-al" : "xs-cu";
      for (let k = 0; k < total; k++) {
        const [dx, dy] = spots[k];
        const ground = k === total - 1;
        p.bubble.append(svg("circle", { cx: b.x + dx, cy: b.y + dy, r: wr * (ground ? 0.8 : 1), class: `xs-ins ${ground ? "w-egc" : ""}`.trim() }));
        p.bubble.append(svg("circle", { cx: b.x + dx, cy: b.y + dy, r: wr * (ground ? 0.8 : 1) * 0.58, class: `xs-core ${metal}` }));
      }
    }

    function drawPipeWires(i) {
      clear(p.wires);
      const n = Math.max(1, Math.round(Number(i.ccc) || 1));
      const d = L.pipeD - 8;
      const shown = Math.min(n, 12);
      const gap = d / (shown + 1);
      const top = L.pipeY - d / 2;
      for (let k = 0; k < shown; k++) {
        const wy = top + gap * (k + 0.5);
        p.wires.append(svg("line", { x1: p.pipe[0], y1: wy, x2: p.pipe[1], y2: wy, class: "wire", "stroke-width": Math.max(0.9, Math.min(2.2, gap * 0.55)) }));
      }
      p.wires.append(svg("line", { x1: p.pipe[0], y1: top + d - gap * 0.3, x2: p.pipe[1], y2: top + d - gap * 0.3, class: "wire w-egc", "stroke-width": 1.4 }));
      clear(p.hotWires);
      const hx1 = L.room.x1 + L.room.wall, hx2 = L.room.x2 - L.room.wall;
      for (let k = 0; k < shown; k++) {
        const wy = top + gap * (k + 0.5);
        p.hotWires.append(svg("line", { x1: hx1, y1: wy, x2: hx2, y2: wy, style: { stroke: "var(--fail)" }, "stroke-width": Math.max(1.2, Math.min(3, gap * 0.7)) }));
      }
    }

    function drawTherm(r, i) {
      const th = L.therm;
      const yOf = (c) => th.bottom - (Math.max(0, Math.min(100, Number(c))) / 100) * (th.bottom - th.top);
      const amb = Number(airOf(r, i));
      attr(p.fluid, { y: yOf(amb), height: th.bottom - yOf(amb) + 4 });
      clear(p.thermMarks);
      clear(p.bracket);
      const lugC = numberIn(r.term);
      const marks = [
        { c: Number(r.ins), text: `${r.ins} °C  ${i.insulation}` },
        { c: lugC, text: `${lugC} °C  the lug` },
        { c: amb, text: `${tidy(airOf(r, i))} °C  this air` },
        ...(r.basis ? [{ c: Number(r.basis), text: `${r.basis} °C  the table's air` }] : []),
      ];
      const size = F.note;
      const placed = spread(marks.map((m) => ({ ...m, at: yOf(m.c), size: size * 1.15 })), 3, th.top - 10, th.bottom + 22);
      for (const m of placed) {
        const ty = yOf(m.c);
        p.thermMarks.append(svg("line", { x1: th.x - 11, y1: ty, x2: th.x - 4, y2: ty, style: { stroke: "var(--ink)", "stroke-width": 1.6 } }));
        if (thumb) continue;
        if (Math.abs(m.at - ty) > 1) p.thermMarks.append(svg("polyline", { points: `${th.x - 12},${ty} ${th.x - 17},${m.at} ${th.labelEnd + 4},${m.at}`, class: "leader-line" }));
        halo(label(p.thermMarks, m.text, { x: th.labelEnd, y: m.at + size * 0.36, size, anchor: "end", cls: m.c === amb ? "t-val" : "t-note" }));
      }
      // The room the wire has left to heat up: from this air to its insulation's limit.
      if (!thumb && Number(r.ins) > amb) {
        const bx = th.x + 16;
        const y1 = yOf(Number(r.ins)), y2 = yOf(amb);
        p.bracket.append(svg("path", { d: `M${bx - 4},${y1} L${bx},${y1} L${bx},${y2} L${bx - 4},${y2}`, class: "dim-line", fill: "none" }));
        if (!tall) {
          const mid = (y1 + y2) / 2;
          label(p.bracket, "room left", { x: bx + 6, y: mid - 5, size: F.note, cls: "t-note dim-words" });
          label(p.bracket, "to heat up", { x: bx + 6, y: mid + 14, size: F.note, cls: "t-note dim-words" });
        }
      }
    }

    function px(a) {
      const R = L.rows;
      return R.x0 + (Math.max(0, a) / p.scale) * (R.x1 - R.x0);
    }

    function drawRows(r, i, frame) {
      const R = L.rows;
      // One amp scale for both bars and the load. When the air is under 30 °C the heat factor is over 1 and
      // the bar grows past the table figure, so the scale leaves room for that (pixels only).
      const loads = [r.c2 && r.c2.pair ? r.c2.pair.aA : 0, r.c1 && r.c1.pair ? r.c1.pair.aA : 0];
      p.scale = Math.max(r.base * Math.max(1, r.fa), r.cap, r.derated, ...loads, 1) * 1.04;
      const baseX = px(r.base);
      const heatX = R.x0 + (baseX - R.x0) * r.fa;      // the table bar shortened by the tool's own heat factor
      const outerX = Math.max(baseX, heatX);
      const dX = px(r.derated);

      // Row A: the wire, from its own column, bitten by heat and then by the pipe.
      const A = p.a;
      tween(A.track, { width: outerX - R.x0 }, frame);
      A.solid.setAttribute("class", "xs-core xs-cu");
      tween(A.solid, { width: Math.max(2, dX - R.x0) }, frame);
      attr(A.bite, { x: Math.min(dX, outerX) });
      tween(A.bite, { width: Math.max(0, outerX - dX) }, frame);
      attr(A.baseTick, { x1: baseX, y1: R.a - 7, x2: baseX, y2: R.a + R.h + 7 });
      // Worded like the lug's row ("same wire, 60 °C column"), so "1000 kcmil Cu TW, 60 °C column" fits beside the bar at full size.
      put(A.sub, `${sizeWords(i.size)} ${metalWords(i.material)} ${i.insulation}, ${r.ins} °C column`);
      if (A.dims.length) {
        const dy = R.a - 30;
        const bites = [
          { from: baseX, to: heatX, text: `× ${r.faText} for ${tidy(r.worked)} °C air` },
          { from: heatX, to: dX, text: `× ${r.fbText} for ${r.count}` },
        ];
        const items = bites.map((bt, k) => ({ k, at: (bt.from + bt.to) / 2, size: bt.text.length * F.dimw * 0.55, text: bt.text, bt }));
        for (const it of spread(items, 12, R.x0 + 4, L.w - 8)) {
          const len = Math.abs(it.bt.to - it.bt.from);
          A.dims[it.k].update({ x1: Math.min(it.bt.from, it.bt.to), y1: dy, x2: Math.max(it.bt.from, it.bt.to), y2: dy, text: "" });
          A.dims[it.k].node.setAttribute("visibility", len > 3 ? "visible" : "hidden");
          attr(A.dimWords[it.k], { x: it.at, y: dy - 9 });
          setLabel(A.dimWords[it.k], it.text);
        }
      }
      // Under the bar: the table's figure at its tick, the derated figure at the end of the copper.
      const dw = thumb ? r.deratedText : `${r.deratedText} derated`;
      const dWidth = dw.length * F.val * 0.58;
      const dRight = Math.max(R.x0 + dWidth, dX - 8);
      attr(A.end, { x: dRight, "text-anchor": "end" });
      setLabel(A.end, dw);
      // How far under the first bar its figures reach; the usable line stays broken down to there.
      let wordsFoot = R.a + R.h + 34;
      if (A.baseWords) {
        const bw = `${r.baseText} in the table`;
        const half = (bw.length * F.note * 0.54) / 2;
        // Beside the derated figure when there is room, else on a line of its own under it.
        const bx = Math.min(L.w - 6 - half, Math.max(R.x0 + half, baseX));
        const clash = bx - half < dRight + 12 && bx + half > dRight - dWidth - 12;
        if (clash) wordsFoot = R.a + R.h + 52;
        attr(A.baseWords, { x: bx, y: R.a + R.h + (clash ? 44 : 25), "text-anchor": "middle" });
        setLabel(A.baseWords, bw);
      }

      // Row B: the same wire in the lug's column, before any derating. Its figure sits inside the bar.
      const B = p.b;
      B.solid.setAttribute("class", "eq-body");
      tween(B.solid, { width: Math.max(2, px(r.cap) - R.x0) }, frame);
      const capWords = `${r.capText} at ${heldOf(r)}`;
      const capW = capWords.length * F.val * 0.6;
      const outside = px(r.cap) + 12 + capW < L.w - 6;
      let capX = outside ? px(r.cap) + 12 : R.x0 + 10;
      // On the tall sheet the usable line runs straight through this bar: keep the figure off it.
      const uxB = px(r.usable);
      if (R.stacked && uxB > capX - 6 && uxB < capX + capW + 6) capX = uxB + 8 + capW < L.w - 6 ? uxB + 8 : Math.max(R.x0 + 2, uxB - 8 - capW);
      attr(B.end, { x: capX, y: R.b + R.h / 2 + F.val * 0.36, "text-anchor": "start" });
      setLabel(B.end, capWords);
      put(B.title, r.held === r.term ? "What the lug allows" : "What lug and insulation allow");
      put(B.sub, `same wire, ${heldOf(r)} column, not derated`);

      // Each bar's own check: the tool's load figure against it, with its state.
      const loadOn = (o, c, what) => {
        clear(o.mark);
        if (!c || !c.pair) {
          attr(o.loadLine, { visibility: "hidden" }); attr(o.loadTip, { visibility: "hidden" });
          put(o.check, "");
          return;
        }
        const x = px(c.pair.aA);
        attr(o.loadLine, { x1: x, x2: x, visibility: "visible" });
        attr(o.loadTip, { d: `M${x - 7},${o.y - 19} L${x + 7},${o.y - 19} L${x},${o.y - 9} Z`, visibility: "visible" });
        if (o.check) stateShape(o.mark, c.state, { x: R.labelX + 9, y: rowTop(o.y) + 44 - F.note * 0.36, size: 17 });
        put(o.check, `${c.pair.a} A ${what} against ${c.pair.b} A`);
      };
      loadOn(A, r.c2, "load");
      loadOn(B, r.c1, "sized");

      // The smaller one is all the wire is good for.
      const ux = px(r.usable);
      // One piece through each bar, broken under the first bar where its figures sit, so the line never runs
      // through a bar's words.
      attr(p.usable, { d: R.stacked ? `M${ux},${R.a - 4} V${R.a + R.h + 8} M${ux},${R.b - 22} V${R.b + R.h + 6}` : `M${ux},${R.a - 4} V${R.a + R.h + 8} M${ux},${wordsFoot} V${R.b + R.h + 6}` });
      const uw = `Usable ${r.usableText}, the smaller`;
      const half = uw.length * F.usable * 0.29;
      if (p.usableWords) {
        attr(p.usableWords, { x: Math.max(R.x0 + half, Math.min(L.w - half - 6, ux)), y: R.b + R.h + 30 });
        halo(p.usableWords);
        setLabel(p.usableWords, uw);
      }
    }

    function drawVerdict(r) {
      clear(p.vMark);
      clear(p.vMoreMark);
      const st = r.state;
      p.verdict.setAttribute("class", `verdict st-${st}`);
      const vx = L.rows.labelX;
      const vs = 28;
      stateShape(p.vMark, st, { x: vx + vs / 2, y: L.verdictY, size: vs });
      attr(p.vWord, { x: vx + vs * 1.35 });
      setLabel(p.vWord, STATE_WORDS[st]);
      const said = loadLines(r);
      const device = !said.marginal && r.load && r.c3;
      const first = said.marginal ? said.first : r.load ? `The wire ${said.first}${r.smallest ? `. Smallest that passes: ${r.smallest}` : ""}.`
        : "No load given, so the tool checked none.";
      const room = L.w - 2 * vx;
      const top = wrapLines(p.vLine[0], first, room, L.said.lines - 1);
      const left = L.said.lines - top.length;
      const under = (words) => wrapLines(p.vMore[0], words, room - 22, left);
      let more = [];
      if (device) {
        const says = deviceSays(r.c3);
        // More than one open question: all of them when they fit, else the first; the checks below list them all.
        const whole = wrapLines(p.vMore[0], says.all, room - 22, 9);
        more = whole.length <= left ? whole : under(says.first);
      } else if (r.load && said.rest) more = under(said.rest);
      // The wide sheet has room for two lines under the verdict. A third moves the first up beside the word.
      const beside = !tall && top.length + more.length > 2;
      let wide = 0;
      if (beside) { try { wide = p.vWord.getComputedTextLength(); } catch { wide = STATE_WORDS[st].length * F.big * 0.66; } }
      let y = L.verdictY + 38;
      p.vLine.forEach((node, k) => {
        attr(node, beside ? { x: vx + vs * 1.35 + wide + 16, y: L.verdictY + F.big * 0.3 } : { x: vx, y: y + k * L.said.step });
        setLabel(node, top[k] || "", beside ? room - vs * 1.35 - wide - 16 : room);
      });
      if (!beside) y += top.length * L.said.step;
      p.vMore.forEach((node, k) => {
        attr(node, { y: y + k * L.said.step });
        setLabel(node, more[k] || "", room - 22);
      });
      if (device) stateShape(p.vMoreMark, r.c3.state, { x: vx + 8, y: y - F.note * 0.36, size: 15 });
    }

    return (frame) => {
      const i = frame.inputs;
      const key = JSON.stringify([i.insulation]);
      if (key !== shape || !p) { makeParts(frame); shape = key; }
      const r = read(frame.result);

      // The run.
      const heat = Math.max(0, Math.min(1, (Number(airOf(r, i)) - 10) / 70));
      const mix = (pct, a, b) => `color-mix(in srgb, ${a} ${Math.round(pct)}%, ${b})`;
      p.airTop.style.setProperty("stop-color", mix(85 * heat, "var(--fail)", "var(--amber)"));
      p.airTop.style.setProperty("stop-opacity", (0.1 + 0.55 * heat).toFixed(3));
      p.airLow.style.setProperty("stop-color", mix(45 * heat, "var(--fail)", "var(--amber)"));
      p.airLow.style.setProperty("stop-opacity", (0.06 + 0.3 * heat).toFixed(3));
      attr(p.glow, { opacity: (0.42 * heat * heat).toFixed(3) });
      attr(p.hotWires, { opacity: (0.95 * heat * heat).toFixed(3) });
      p.fluid.style.setProperty("fill", mix(80 * heat, "var(--fail)", "var(--amber)"));
      put(p.airBig, `${tidy(airOf(r, i))} °C`);
      if (p.airFactor) put(p.airFactor, `× ${r.faText}`);
      if (Array.isArray(p.formula)) { put(p.formula[0], `× ${r.faText}`); put(p.formula[1], r.formula); }
      else put(p.formula, r.formula ? `${r.formula} = ${r.faText}` : "");
      put(p.devWords, r.c3 && r.c3.device ? `${r.c3.device} A${tall ? "" : " breaker"}` : "Breaker");
      put(p.lugWords, `lug${tall ? "" : " at"} ${lugOf(r)}`);
      if (!thumb) {
        // How the lug's temperature is known. On the phone it may take two lines, the ones over it moved up for it.
        const { box } = L;
        const why = wrapLines(p.lugWhy[0], r.termWhy.split(", ").slice(1).join(", "), box.w - 18, 2), up = why.length > 1 ? 1 : 0;
        attr(p.devWords, { y: box.y + 30 - 4 * up });
        attr(p.lugWords, { y: box.y + 52 - 6 * up });
        p.lugWhy.forEach((node, k) => { attr(node, { y: box.y + 72 - 8 * up + k * 17 }); setLabel(node, why[k] || "", box.w - 18); });
      }
      const stateStroke = (st) => (st === "fail" ? "var(--fail)" : st === "marginal" || st === "hold" ? "var(--hold)" : "var(--ink)");
      attr(p.hotPipe, { visibility: r.c2 && r.c2.state !== "pass" ? "visible" : "hidden", fill: r.c2 && r.c2.state === "fail" ? "url(#hatch-fail)" : "url(#hatch-hold)" });
      p.lug.style.setProperty("stroke", stateStroke(r.c1 ? r.c1.state : "none"));
      p.lug.style.setProperty("stroke-width", r.c1 && r.c1.state !== "pass" ? "3" : "1.2");
      p.box.setAttribute("class", `eq-body`);
      drawPipeWires(i);
      drawBubble(i);
      drawTherm(r, i);
      put(p.count, tall ? `${num(i.ccc)} carry current` : `${num(i.ccc)} carry`);
      put(p.count2, "current");
      put(p.countNote, tall ? "the green ground does not count" : "not the ground");
      const cont = Number(i.continuous_amps) || 0, non = Number(i.noncontinuous_amps) || 0;
      put(p.loadAmps, cont && non ? `${num(cont, { digits: 1 })} + ${num(non, { digits: 1 })} A` : `${num(cont || non, { digits: 1 })} A`);
      put(p.loadKind, cont && non ? "continuous + other" : cont ? "continuous" : "non-continuous");

      drawRows(r, i, frame);
      drawVerdict(r);
      root.setAttribute("data-state", r.state);
    };
  },
};

// A sheet-coloured edge behind words that may sit over a line or a bar, the way dimension words do.
function halo(node) {
  if (!node) return;
  for (const [k, v] of [["paint-order", "stroke"], ["stroke", "var(--sheet)"], ["stroke-width", "4px"], ["stroke-linejoin", "round"]]) node.style.setProperty(k, v);
}

// "84.0 A" reads "84.0" for the big answer: the tool's figure, without its unit.
function tidyA(t) { return String(t).replace(/\s*A$/, ""); }

// ---------- the home page's thumbnail ----------
// One bold subject and the card's figure, on the kit's shared frame (kit/thumb.js), with no other words.
import * as T from "../kit/thumb.js";

function thumbPicture(root, headline) {
  const t = T.frame(root), d = T.draw(t.art);
  // A full pipe in a hot room: the room's heat behind it, the wires in the pipe, a thermometer running high.
  d("rect", { x: 18, y: 16, width: 444, height: 180, rx: 4, style: { fill: "color-mix(in srgb, var(--amber) 34%, var(--sheet))" } });
  for (let k = 0; k < 5; k++) {
    const x = 50 + k * 34;
    d("path", { d: `M${x} 186 q10 -16 0 -32 t0 -32 t0 -32 t0 -32`, style: { fill: "none", stroke: "color-mix(in srgb, var(--amber) 70%, var(--fail))", "stroke-width": 4, "stroke-linecap": "round", opacity: 0.55 } });
  }
  const pipeG = T.group(t.art, {});
  d("rect", { x: 404, y: 30, width: 26, height: 132, rx: 13, style: T.ink(3, "#fff") });
  d("circle", { cx: 417, cy: 172, r: 20, style: T.ink(3, "var(--fail)") });
  d("rect", { x: 410, y: 58, width: 14, height: 112, style: { fill: "var(--fail)" } });
  return (f) => {
    T.clear(pipeG);
    const p = T.draw(pipeG), wires = Math.max(1, Math.min(12, T.n(f.inputs.ccc) || 3));
    const cx = 290, cy = 106, R = 78;
    p("circle", { cx, cy, r: R + 9, style: T.ink(3, "color-mix(in srgb, var(--alum) 80%, var(--ink))") });
    p("circle", { cx, cy, r: R, style: T.ink(2.5, "color-mix(in srgb, var(--sheet) 55%, #fff)") });
    const colours = ["var(--p208-a)", "var(--p208-b)", "var(--p208-c)"];
    const ring = wires === 1 ? 0 : R * 0.55, wr = wires === 1 ? R * 0.5 : Math.min(R * 0.4, ring * Math.sin(Math.PI / wires) * 0.95);
    for (let k = 0; k < wires; k++) {
      const a = -Math.PI / 2 + (k * 2 * Math.PI) / wires, x = cx + ring * Math.cos(a), y = cy + ring * Math.sin(a);
      p("circle", { cx: x, cy: y, r: wr, style: T.ink(2, colours[k % 3]) });
      p("circle", { cx: x, cy: y, r: wr * 0.7, style: { fill: "color-mix(in srgb, var(--copper) 82%, var(--ink))" } });
    }
    t.figure(String(T.pick(f.result, ["answer", "usable ampacity"])), headline(f).state);
  };
}
