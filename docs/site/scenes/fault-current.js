// Card 09, available fault current: the one-line from the utility through the transformer to each board,
// with the fault current the calculator finds at every board set against that board's interrupting rating.
// Every number on this drawing is an input or is read out of the fault-current tool's own result.

import {
  article,
  STATE_WORDS, svg, group, clear, pick, maybe, numberIn, numberAfter, check, worst, num, label, setLabel, attr, tidyZeros,
  conductors, wire, sym, wrapLines, faultMarker, dimension, system, tweenValue, animate, equipment, gauge, verdict,
  raceway, crossSection, flowBand, pulse,
} from "../kit/stage.js";

const KVA = [10, 15, 25, 30, 37.5, 45, 50, 75, 100, 112.5, 150, 167, 225, 300, 500, 750, 1000, 1500, 2000, 2500];
const SIZES = ["12", "10", "8", "6", "4", "3", "2", "1", "1/0", "2/0", "3/0", "4/0", "250", "300", "350", "400", "500", "600", "750"];

// ---------- reading the tool's answer ----------

// A feeder's board by the name the tool gives it: its own name, or "Point 2" for the second feeder when none is given.
const segName = (seg, i) => String(seg.name ?? "").trim() || `Point ${i + 1}`;

// The boards in order from the transformer: its terminals (the main gear), then the end of each feeder.
function boardsOf(inputs) {
  const top = inputs.terminals_name ? String(inputs.terminals_name) : "";
  const list = [{ where: top || "terminals", name: top || "Terminals", rating: inputs.terminals_rating, device: inputs.terminals_device_type, top: true }];
  (inputs.segments || []).forEach((seg, i) => list.push({ where: segName(seg, i), name: segName(seg, i), rating: seg.interrupting_rating, device: seg.device_type, seg, i }));
  return list;
}

const KIND_LABEL = { "three-phase": "three-phase bolted", "line-to-line": "line-to-line bolted" };

// One board's figures, all as the tool wrote them. The amps are read from its own lines, never worked out.
function read(result, board) {
  const answer = pick(result, "answer");
  const kind = pick(answer, [`fault that governs at ${board.where}`]);
  const prefix = `fault current at ${board.where}, ${KIND_LABEL[kind] || kind}`;
  const duty = pick(answer, [`duty checked at ${board.where}`]);
  const rated = !/^not checked/.test(duty);
  const high = pick(answer, [`${prefix}, high figure${rated ? ", used for the check" : ""}`]);
  const lowKey = Object.keys(answer).find((k) => k.startsWith(`${prefix}, lower figure`));
  const threeKey = Object.keys(answer).find((k) => k.startsWith(`fault current at ${board.where}, three-phase bolted, high figure`));
  const out = { kind, high, highA: numberIn(high), low: lowKey ? answer[lowKey] : null, duty, rated, threeHigh: threeKey ? answer[threeKey] : "" };
  if (rated) {
    out.dutyText = duty.match(/^[\d,]+ A/)[0];
    out.dutyA = numberIn(duty);
    out.ratingA = numberAfter(duty, "against ");
    out.pct = (duty.match(/against [\d,.]+ A, ([\d.]+)%/) || [])[1] || "";
    const factor = duty.match(/ x ([\d.]+) for X\/R ([\d.]+)/);
    out.factor = factor ? { mf: factor[1], xr: factor[2] } : null;
    out.xr = factor ? factor[2] : (duty.match(/X\/R ([\d.]+)/) || [])[1] || "";
    const c = check(result, `${board.name}:`);
    out.state = c ? c.state : "none";
    out.detail = c ? c.detail : "";
    out.why = whyOf(out.detail, out.state);
  } else out.state = "none";
  if (board.seg) {
    const wireStep = maybe(result, ["steps"], []).find((s) => String(s.label).startsWith(`Feeder to ${board.name}:`));
    out.rx = wireStep ? wireStep.result : "";
    out.raceway = wireStep ? (String(wireStep.label).split(", ").pop() || "") : "";
  }
  return out;
}

// Why a check is not a clean pass, in the calculator's own words: the first sentence of its detail after the
// state word and the percent line. Reading, not working anything out.
function whyOf(detail, state) {
  if (state !== "marginal" && state !== "hold") return "";
  const sentences = String(detail || "").split(/(?<=\.)\s+/);
  const rest = sentences.filter((t, n) => !(n === 0 && /^[A-Z]+\.$/.test(t)) && !/^\d[\d.]* percent of the rating/.test(t));
  return rest[0] || "";
}

function readAll(frame) {
  const boards = boardsOf(frame.inputs);
  return boards.map((b) => ({ ...b, ...read(frame.result, b) }));
}

// The board the headline is about: the one most over its rating, else the one closest to it.
function worstBoard(points) {
  const rated = points.filter((p) => p.rated);
  if (!rated.length) return points[points.length - 1];
  const order = { fail: 0, hold: 1, marginal: 2, pass: 3, none: 4 };
  return [...rated].sort((a, b) => (order[a.state] - order[b.state]) || (Number(b.pct) - Number(a.pct)))[0];
}

function motorWords(inputs, result) {
  const contribution = maybe(result, ["steps"], []).find((s) => String(s.label).startsWith("Motor contribution"));
  const hp = Array.isArray(inputs.motors_hp) ? inputs.motors_hp : [];
  return { hp, contribution: contribution ? contribution.result : null, loadAmps: inputs.motor_load_amps };
}

function sourceWords(inputs) {
  if (inputs.utility_fault_mva) return `Utility: ${num(inputs.utility_fault_mva, { digits: 2 })} MVA available at the primary`;
  if (inputs.utility_fault_kva) return `Utility: ${num(inputs.utility_fault_kva)} kVA available at the primary`;
  if (inputs.utility_fault_amps) return `Utility: ${num(inputs.utility_fault_amps)} A at the primary`;
  if (inputs.utility_secondary_fault_amps) return `Utility letter: ${num(inputs.utility_secondary_fault_amps)} A at the secondary`;
  return "No utility figure given: worked on an infinite bus, the highest it can be";
}

// The phone's two short lines under "Utility": the same facts, fewer words, so they read at 11 px or more.
function sourceTall(inputs) {
  if (inputs.utility_fault_mva) return [`${num(inputs.utility_fault_mva, { digits: 2 })} MVA`, "available at the primary"];
  if (inputs.utility_fault_kva) return [`${num(inputs.utility_fault_kva)} kVA`, "available at the primary"];
  if (inputs.utility_fault_amps) return [`${num(inputs.utility_fault_amps)} A`, "at the primary"];
  if (inputs.utility_secondary_fault_amps) return [`${num(inputs.utility_secondary_fault_amps)} A`, "at the secondary (letter)"];
  return ["No figure given:", "infinite bus, the highest"];
}

// The same words split for the drawing: two short lines on a phone, one line on a wide screen.
function sourceLines(inputs) {
  const words = sourceWords(inputs);
  const cut = words.indexOf(": ");
  return cut > 0 ? [words.slice(0, cut + 1), words.slice(cut + 2)] : [words, ""];
}

// A size as the tool says it: "3/0", "4", and 250 and up in kcmil ("500 kcmil").
const sizeWords = (size) => (Number(size) >= 250 ? `${size} kcmil` : String(size));
const feederWords = (seg) => {
  if (seg.run) return "busway, no cable";
  const sets = Number(seg.sets) > 1 ? `${seg.sets} sets of ` : "";
  const metal = /^al/i.test(String(seg.material)) ? "Al" : "Cu";
  return `${num(seg.length_ft, { digits: 1 })} ft · ${sets}${sizeWords(seg.size)} ${metal} · ${seg.conduit || ""}`.replace(/ · $/, "");
};
const feederRows = (seg) => (seg.run ? ["busway"] : [`${num(seg.length_ft, { digits: 1 })} ft`,
  `${Number(seg.sets) > 1 ? `${seg.sets} × ` : ""}${sizeWords(seg.size)} ${/^al/i.test(String(seg.material)) ? "Al" : "Cu"}`, String(seg.conduit || "")].filter(Boolean));
// On the phone the sets go on their own row, except with a kcmil size, whose unit and metal take the next one,
// so no row is wider than the room beside the run.
const feederRowsTall = (seg) => {
  if (seg.run) return ["busway"];
  const metal = /^al/i.test(String(seg.material)) ? "Al" : "Cu", conduit = String(seg.conduit || "");
  const size = sizeWords(seg.size), long = size.endsWith("kcmil");
  const sets = Number(seg.sets) > 1 ? seg.sets : 0, feet = `${num(seg.length_ft, { digits: 1 })} ft`;
  if (long) return [feet, `${sets ? `${sets} × ` : ""}${seg.size}`, `kcmil ${metal}`, conduit].filter(Boolean);
  return [feet, sets ? `${sets} sets` : "", `${size} ${metal}`, conduit].filter(Boolean);
};

// ---------- layout ----------
// Wide is drawn at 1000 x 650 units and shown about 0.75 to 1 to 1 on a tablet or laptop. Tall is 480 units
// across, shown 310 px wide on a phone 360 px wide: 17 units is 11 px, 20.5 is 13 px for the figures people
// came for. The phone says less to get there (see sourceTall, the readouts). Both put the source at the top left,
// the main switchboard under it, and each fed board downstream with its readout under or beside it.

const WIDE = {
  w: 1000, h: 650, srcX: 170, uY: 36, tY: 116, mY: 198, gearY: 236,
  msb: { x: 110, w: 250, h: 276 }, panel: { w: 140, h: 250 },
  hw: 62, readY: 528, readW: 240, motorX: 52, motorY: [330, 410],
  maxSegs: 2, spans: { 1: [[600, 836]], 2: [[520, 620], [770, 850]] },
  font: { name: 20, val: 15.5, note: 14, fine: 13.5, plate: 18, panelPlate: 15, verdict: 30, line: 15.5 },
};
const TALL = {
  w: 480, h: 1000, srcX: 137, uY: 36, tY: 116, mY: 198, gearY: 236,
  msb: { x: 90, w: 190, h: 250 }, panel: { w: 120, h: 220 }, runX: 330,
  hw: 50, readY: 500, readW: 190, motorX: 45, motorY: [330, 410],
  maxSegs: 1, spans: { 1: [[600, 720]] },
  font: { name: 21, val: 20.5, note: 18, fine: 17.5, plate: 19, panelPlate: 18, verdict: 32, line: 20.5 },
};

// Where each fed board sits: along its own span by its length, 0 to 400 ft, spread so that the short runs
// most jobs have still move the board visibly. Drawing only, not to scale; the length is written on it.
function positions(L, segs) {
  const spans = L.spans[segs.length] || L.spans[L.maxSegs];
  return segs.map((s, k) => {
    const [lo, hi] = spans[k];
    const f = Math.sqrt(Math.max(0, Math.min(1, (Number(s.length_ft) || 0) / 400)));
    return lo + f * (hi - lo);
  });
}

export default {
  tool: "fault-current",
  question: "Will the gear hold on a short circuit?",
  size: [WIDE.w, WIDE.h],
  // The home page's thumbnail shows the gear, the feeder and the verdicts: the part of the wide sheet a
  // reader recognises at 250 px. [x, y, width, height] in the wide sheet's units.
  thumbView: T.THUMB.view,
  tall: [TALL.w, TALL.h],
  // On the phone no word is set under the sheet's floor (11 px on a phone 360 px wide); wide is unchanged.
  textFloor: true,
  // The label check also draws boards past the ones shown (their note names any that fail) and a feeder in
  // parallel sets of aluminium, the longest feeder words.
  views: (inputs) => {
    const first = (inputs.segments || [])[0] || {};
    const more = (name, ft) => ({ ...first, name, length_ft: ft, size: "1/0", sets: 1, interrupting_rating: 10000 });
    return [
      { what: "three boards down the run", inputs: { ...inputs, segments: [first, more("Panel LB", 30), more("Panel LC", 20)] } },
      { what: "two sets of 500 aluminium", inputs: { ...inputs, segments: [{ ...first, sets: 2, size: "500", material: "aluminum" }] } },
    ];
  },
  knobs: [
    { path: "transformer_kva", label: "Transformer size", short: "Size", unit: "kVA", options: KVA },
    { path: "percent_impedance", label: "Transformer impedance", short: "Impedance", unit: "%Z", min: 1.5, max: 6.5, step: 0.05 },
    { path: "segments.0.length_ft", label: "Feeder length", short: "Length", unit: "ft", min: 5, max: 400, step: 1 },
    { path: "segments.0.size", label: "Feeder wire size", short: "Wire", unit: "", options: SIZES },
  ],
  sweep: {
    path: "segments.0.length_ft", label: "Feeder length", unit: "ft", min: 5, max: 400, step: 1,
    y: (frame) => read(frame.result, boardsOf(frame.inputs)[1]).dutyA,
    yLabel: "Duty at the first board", yUnit: "A",
    limit: (frame) => Number(boardsOf(frame.inputs)[1].rating),
    limitLabel: "Its rating",
    state: (frame) => read(frame.result, boardsOf(frame.inputs)[1]).state,
  },

  headline(frame) {
    const points = readAll(frame);
    const b = worstBoard(points);
    if (!b.rated) return { value: b.high.replace(/ A$/, ""), unit: "A", says: `available at ${b.name}; no rating given, so nothing was checked`, state: "none" };
    const failed = b.state === "fail" ? " That gear cannot be counted on to clear this fault." : "";
    const why = b.why ? ` ${b.why}` : "";
    return {
      value: b.dutyText.replace(/ A$/, ""), unit: "A",
      says: `at ${b.name}: ${b.pct}% of its ${num(b.ratingA)} A interrupting rating.${failed}${why}`,
      state: worst(points.map((p) => p.state)) || b.state,
    };
  },

  caption(frame) {
    const sys = system(frame.inputs.secondary_volts, Number(frame.inputs.phase));
    const colours = sys === "208" ? "Wires in the common 208Y/120 V colours (black, red, blue, white neutral, green ground)"
      : sys === "480" ? "Wires in the common 480Y/277 V colours (brown, orange, yellow, gray neutral, green ground)"
        : sys === "240" ? "Wires in the common 120/240 V colours (black, red, white neutral, green ground)"
          : "Wires drawn as phases, neutral and ground";
    // An engineer expects three-phase to govern. When line to ground does at the board the answer is about,
    // say it is the high figure and how the feeder's ground path was taken, with three-phase beside it, all
    // in the tool's own words.
    const b = worstBoard(readAll(frame));
    const groundPath = (frame.result.warnings || []).some((w) => /the feeder's equal to its positive-sequence/.test(w));
    const lg = b && b.rated && b.kind === "line-to-ground"
      ? ` At ${b.name} line to ground governs: ${b.high} is the high figure${groundPath ? ", with the feeder's ground path taken at its best (its zero-sequence equal to its positive-sequence)" : ""}. Three-phase there is ${b.threeHigh || "not given"}.`
      : "";
    // The phone's drawing leaves out the transformer's primary note; it is said here instead.
    const primary = frame.layout === "tall" ? " The transformer's primary connection was not given to the calculator." : "";
    return "The band's width is the fault current along the feeder, from real calculator runs (the dots). " +
      `${colours}: local practice, not an NEC rule. Not to scale. Each gauge is the duty the calculator checked against that gear's interrupting rating, all on one scale.${lg}${primary}`;
  },

  describe(frame) {
    const i = frame.inputs;
    const points = readAll(frame);
    const parts = [`One-line: ${sourceWords(i)}. Transformer ${i.transformer_kva} kVA, ${i.percent_impedance} percent impedance, ${i.secondary_volts} V secondary.`];
    for (const p of points) {
      const where = p.seg ? `${p.name}, at the end of ${feederWords(p.seg)} from the board above` : p.name;
      parts.push(p.rated ? `${where}: ${p.dutyText} against ${article(num(p.ratingA))} A rating, ${p.pct} percent, ${p.state.toUpperCase()}.`
        : `${where}: ${p.high} available, no rating given.`);
    }
    const m = motorWords(i, frame.result);
    if (m.contribution) parts.push(`Motors add ${m.contribution} at every point.`);
    return parts.join(" ");
  },

  build(stage) {
    if (stage.thumb) return thumbPicture(stage.root, (f) => this.headline(f));
    const tall = stage.layout === "tall";
    const L = tall ? TALL : WIDE;
    const F = L.font;
    const thumb = stage.thumb;
    const root = stage.root;
    const layer = {
      band: group(root, { class: "fc-band" }),
      lines: group(root, { class: "fc-lines" }),
      gear: group(root, { class: "fc-gear" }),
      words: group(root, { class: "fc-words" }),
      read: group(root, { class: "fc-read" }),
      top: group(root, { class: "fc-top" }),
    };
    let shape = null;
    let p = null;
    let placed = null;
    const words = (parent, text, o) => (thumb ? null : label(parent, text, o));
    const put = (node, text, max) => { if (node) setLabel(node, text, max); };

    // ----- what stays put while the knobs turn -----
    function makeParts(frame) {
      Object.values(layer).forEach(clear);
      const i = frame.inputs;
      const sys = system(i.secondary_volts, Number(i.phase));
      const out = { sys };
      const sx = L.srcX;
      const util = sym.utility(layer.lines, { x: sx, y: L.uY, cls: "hot-src" });
      const xf = sym.transformer(layer.lines, { x: sx, y: L.tY, primary: null,
        secondary: i.three_phase_source === "single_grounded_wye" ? "wye-grounded" : null });
      const main = sym.breaker(layer.lines, { x: sx, y: L.mY, s: 1.1 });
      wire(layer.lines, [util.b, xf.a], { hot: true });
      wire(layer.lines, [xf.b, main.a], { hot: true });
      wire(layer.lines, [main.b, [sx, L.gearY]], { hot: true });

      const tx = sx + 40;
      const room = L.w - tx - 14;
      // On the phone each fact gets its own short row (the rows are 20 to 23 units apart), and the primary
      // note goes to the caption.
      const row = tall ? [8, 29, -20, 2, 24, 46] : [15, 32, -16, 4, 23, 41];
      words(layer.words, "Utility", { x: tx, y: L.uY - (tall ? 14 : 6), size: F.name, cls: "t-name" });
      out.util = words(layer.words, "", { x: tx, y: L.uY + row[0], size: F.note, cls: "t-note", max: room });
      out.util2 = tall ? words(layer.words, "", { x: tx, y: L.uY + row[1], size: F.note, cls: "t-note", max: room }) : null;
      out.xfName = words(layer.words, "", { x: tx, y: L.tY + row[2], size: F.name, cls: "t-name", max: room });
      out.xfZ = words(layer.words, "", { x: tx, y: L.tY + row[3], size: tall ? F.note : F.val, cls: "t-val", max: room });
      out.xfSec = words(layer.words, "", { x: tx, y: L.tY + row[4], size: F.note, cls: "t-note", max: room });
      out.xfSec2 = tall ? words(layer.words, "", { x: tx, y: L.tY + row[5], size: F.note, cls: "t-note", max: room }) : null;
      out.xfPri = tall ? null : words(layer.words, "Primary connection: not given to the calculator", { x: tx, y: L.tY + row[5], size: F.fine, cls: "t-note t-quiet", max: room });
      out.main = words(layer.words, "", { x: tx, y: L.mY + (tall ? 12 : 6), size: F.val, cls: "t-val" });

      // The main switchboard, fed from the top by the main.
      const segs = (i.segments || []).slice(0, L.maxSegs);
      out.more = (i.segments || []).length - segs.length;
      out.msb = equipment.switchboard(layer.gear, { x: L.msb.x, y: L.gearY, w: L.msb.w, h: L.msb.h, sections: 2,
        name: thumb ? "" : (i.terminals_name || "Terminals"), nameSize: F.plate });

      // Motors on the switchboard's left side; the tool counts what they feed back into a fault.
      const m = motorWords(i, frame.result);
      out.motorNote = [];
      const shown = m.hp.slice(0, 2);
      if (shown.length || m.loadAmps) {
        const count = shown.length || 1;
        for (let k = 0; k < count; k++) {
          const my = L.motorY[k];
          const mo = sym.motor(layer.lines, { x: L.motorX, y: my, lead: "right" });
          wire(layer.lines, [mo.a, [L.msb.x, my]]);
          layer.lines.append(svg("path", { d: `M${L.msb.x - 22},${my - 9} l12,0 m-5,-4.5 l5,4.5 l-5,4.5`, class: "feedback-arrow" }));
          words(layer.words, shown.length ? `${num(shown[k], { digits: 1 })} hp` : `${num(m.loadAmps)} A`,
            { x: L.motorX, y: my + 36, size: F.note, anchor: "middle", cls: "t-val" });
        }
        const more = m.hp.length > shown.length ? `${m.hp.length - shown.length} more not drawn` : "";
        // The phone has 80 units left of the switchboard: short rows, the figure on its own.
        const rows = tall ? (m.contribution ? ["Motors", "add", m.contribution] : ["Motors"])
          : (m.contribution ? ["Motors feed", `${m.contribution} into`, "the fault"] : ["Motors"]);
        if (more) rows.push(tall ? `+${m.hp.length - shown.length} more` : more);
        const gap = tall ? 21 : 17;
        out.motorRow = tall && m.contribution ? 2 : 1;
        rows.forEach((r, n) => out.motorNote.push(words(layer.words, r, { x: tall ? 6 : 12, y: L.motorY[1] + (tall ? 62 : 66) + n * gap, size: F.note, cls: tall && n === 2 && m.contribution ? "t-val feed-note" : "t-note feed-note", max: L.msb.x - (tall ? 8 : 18) })));
      }

      // Fed boards, the band and the feeder to each.
      // One band per feeder, so none runs on behind a board to the next feeder.
      out.bands = (segs.length ? segs : [null]).map(() => flowBand(layer.band));
      out.dots = group(layer.band, { class: "band-dots" });
      out.cables = segs.map(() => conductors(layer.lines, [[0, 0], [1, 0]], { sys, gap: 3.6, width: 2.4 }));
      out.pipes = segs.map((seg) => (seg.run ? null : raceway.elevation(layer.lines, { d: 22, every: tall ? 46 : 60 })));
      out.boards = segs.map((seg, n) => equipment.panelboard(layer.gear, { x: 0, y: 0, w: L.panel.w, h: L.panel.h,
        name: thumb ? "" : segName(seg, n), nameSize: F.panelPlate }));
      out.dims = thumb ? [] : segs.map(() => (tall ? null : dimension(layer.words, { x1: 0, y1: 0, x2: 1, y2: 0, text: "", size: F.val, side: 1 })));
      out.dimTall = thumb || !tall ? null : {
        line: dimension(layer.words, { x1: 0, y1: 0, x2: 0, y2: 1, text: "", size: F.val }),
        rows: [0, 1, 2, 3].map(() => label(layer.words, "", { size: F.val, cls: "t-val dim-words" })),
      };
      out.xsec = thumb ? null : group(layer.words, { class: "fc-xsec", "data-keep-clear": "the feeder's cross-section" });
      out.fault = thumb ? null : faultMarker(layer.top, { s: tall ? 1.1 : 1.2 });
      out.pulse = pulse(layer.top);
      out.bandTitle = words(layer.words, "", { size: F.fine, cls: "t-note band-title", max: 240 });
      out.bandEnds = thumb ? [] : [0, 1].map(() => label(layer.words, "", { size: F.fine, cls: "t-val band-end" }));
      out.moreNote = out.more > 0 ? words(layer.words, `${out.more} more board${out.more > 1 ? "s" : ""} in the answer list`, { size: F.note, cls: "t-note", max: tall ? L.w - 40 : 0 }) : null;
      out.moreNote2 = out.moreNote && tall ? words(layer.words, "", { size: F.note, cls: "t-val", max: L.w - 40 }) : null;

      // A readout under each gear: gauge against its rating, the verdict, the figures as the tool wrote them.
      out.reads = [{ board: "msb" }, ...segs.map(() => ({}))].map(() => makeReadout());
      return out;
    }

    function makeReadout() {
      const g = group(layer.read, { class: "fc-readout" });
      const w = L.readW;
      const r = { g, w };
      r.gauge = gauge(g, { x: 0, y: 0, w, h: thumb ? 26 : 14 });
      r.verdict = verdict(g, { x: 0, y: thumb ? 82 : 40, size: thumb ? 66 : F.verdict, lineSize: F.line, max: thumb ? 300 : w });
      // Tall keeps one fine row, the rating; wide two, how the high figure was found and the lower figure.
      r.fine = thumb ? [] : (tall ? [0] : [0, 1]).map((n) => label(g, "", { x: 0, y: 40 + F.verdict * 0.36 + F.line * 1.5 + (tall ? 22 : 19) + n * 17, size: F.fine, cls: "t-note fine", max: w }));
      return r;
    }

    function fillReadout(r, b, scale, frame) {
      const shown = b.rated ? b.dutyA : b.highA;
      r.gauge.update({ value: shown, limit: b.rated ? b.ratingA : null, scale, state: b.state }, frame);
      r.verdict.update({
        state: b.state,
        figure: b.rated ? `${b.pct}%` : "",
        line: thumb ? "" : tall ? (b.rated ? b.dutyText : `${b.high} available`)
          : b.rated ? `${b.dutyText} against ${num(b.ratingA)} A` : `${b.high} available, no rating given`,
      });
      // The phone: the rating on the row under the duty; how it was found is in the answer list and caption.
      if (tall && r.fine.length) setLabel(r.fine[0], b.rated ? `against ${num(b.ratingA)} A rating` : "no rating given");
      else if (r.fine.length) {
        const how = b.rated ? (b.factor ? `${b.kind} ${b.high} × ${b.factor.mf} for X/R ${tidyZeros(b.factor.xr)}` : `${b.kind}, X/R ${tidyZeros(b.xr)}, no factor`) : `${b.kind}, high figure`;
        setLabel(r.fine[0], how);
        setLabel(r.fine[1], b.low ? `lower figure ${b.low}` : "");
      }
    }

    // ----- what moves with the knobs -----
    function place(at, frame, points) {
      const segs = (frame.inputs.segments || []).slice(0, L.maxSegs);
      const out = p.msb.outlet();
      const routes = [];
      let from = out;
      p.boards.forEach((bd, k) => {
        const w = L.panel.w, h = L.panel.h;
        let x, y;
        if (tall) { x = L.runX - w / 2; y = at[k]; } else { x = at[k]; y = from[1] - (bd.entry[1] - bd.box.y); }
        bd.node.setAttribute("transform", `translate(${x - bd.box.x} ${y - bd.box.y})`);
        const entry = tall ? [x + w / 2, y] : [x, y + (bd.entry[1] - bd.box.y)];
        const lugs = [x + w / 2, y + (bd.lugs[1] - bd.box.y)];
        const path = tall ? [from, [L.runX, from[1]], entry] : [from, entry];
        routes.push({ path, entry, lugs, box: { x, y, w, h } });
        p.cables[k].update(path);
        if (p.pipes[k]) {
          const a = tall ? [[L.runX, from[1] + 24], [L.runX, entry[1] - 8]] : [[from[0] + 22, from[1]], [entry[0] - 10, entry[1]]];
          p.pipes[k].update(a);
        }
        if (p.dims[k]) {
          const dy = from[1] + L.hw + 22;
          // A short run between two boards takes its length only; the rest is in the answer list.
          const full = feederWords(segs[k]);
          const fits = full.length * F.val * 0.55 <= Math.abs(entry[0] - from[0]) + 20;
          p.dims[k].update({ x1: from[0], y1: dy, x2: entry[0], y2: dy, text: fits ? full : `${num(segs[k].length_ft, { digits: 1 })} ft` });
        }
        from = [x + w, entry[1]];
      });
      // Tall: the run is one vertical line, its words beside it, one per row so they stay level.
      if (p.dimTall && routes[0]) {
        const top = routes[0].path[1][1] + L.hw + 6, bottom = routes[0].entry[1] - 6;
        const dx = L.runX + L.hw + 14;
        p.dimTall.line.update({ x1: dx, y1: top, x2: dx, y2: bottom, text: "" });
        const rows = feederRowsTall(segs[0]);
        p.rowsTop = Math.max(top + 18, (top + bottom) / 2 - 70);
        p.rowCount = rows.length;
        p.dimTall.rows.forEach((n, r) => { attr(n, { x: dx + 8, y: p.rowsTop + r * 23 }); setLabel(n, rows[r] || "", L.w - dx - 14); });
      }
      if (p.fault && routes.length) {
        const last = routes[routes.length - 1];
        // The board's name plate runs to its corner, so the mark stands off it: beside it, over the figure, when tall.
        const at = tall ? [last.box.x + last.box.w + 21, last.box.y + 11] : [Math.min(last.box.x + last.box.w + 12, L.w - 24), last.box.y];
        p.fault.setAttribute("transform", `translate(${at[0]} ${at[1]}) scale(${tall ? 1.1 : 1.2})`);
      }
      // Readouts: under the switchboard; under each fed board (wide) or beside it (tall).
      const placeRead = (r, x, y) => r.g.setAttribute("transform", `translate(${x} ${y})`);
      // Wide: each under its own board, moved left where the next one's would run into it.
      const readX = routes.map((rt) => Math.max(L.msb.x + L.readW + 24, Math.min(L.w - L.readW - 12, rt.box.x + rt.box.w / 2 - L.readW / 2)));
      for (let k = readX.length - 2; k >= 0; k--) readX[k] = Math.max(L.msb.x + L.readW + 24, Math.min(readX[k], readX[k + 1] - L.readW - 12));
      placeRead(p.reads[0], L.msb.x, L.readY);
      routes.forEach((rt, k) => {
        if (tall) placeRead(p.reads[k + 1], 20, rt.box.y + 34);
        else placeRead(p.reads[k + 1], readX[k], L.readY);
      });
      if (p.moreNote) {
        // Boards past the drawn ones are only in the answer list; one that fails or is open is named here.
        const hidden = readAll(frame).slice(points.length);
        const bad = hidden.filter((h) => ["fail", "hold", "marginal"].includes(h.state));
        const n = hidden.length;
        const more = `${n} more board${n > 1 ? "s" : ""} in the ${tall ? "" : "answer "}list` +
          (bad.length ? `: ${bad.map((h) => `${h.name} ${STATE_WORDS[h.state]}`.replace(/ /g, tall ? "\u00a0" : " ")).join(", ")}` : "");
        // On the phone the boards it names may take a second line.
        const said = tall ? wrapLines(p.moreNote, more, L.w - 40, 2) : [more];
        setLabel(p.moreNote, said[0], tall ? L.w - 40 : undefined);
        if (p.moreNote2) setLabel(p.moreNote2, said[1] || "");
        p.moreNote.setAttribute("class", bad.length ? "t t-val" : "t t-note");
      }
      if (p.moreNote && routes.length) {
        const last = routes[routes.length - 1].box;
        // Wide: over the last board, its end at the sheet's right edge, clear of the fault mark.
        attr(p.moreNote, tall ? { x: 20, y: last.y + last.h + 30, "text-anchor": "start" } : { x: L.w - 12, y: last.y - 34, "text-anchor": "end" });
        if (p.moreNote2) attr(p.moreNote2, { x: 20, y: last.y + last.h + 51 });
      }
      p.routes = routes;
      placeSection();
      drawBand(frame, points);
    }

    function placeSection() {
      if (!p.xsec) return;
      const at = tall ? [L.w - 22 - 12, (p.rowsTop || 0) + ((p.rowCount || 3) - 1) * 23 + 22 + 18] : [L.w - 70, 104];
      p.xsec.setAttribute("transform", `translate(${at[0]} ${at[1]})`);
    }

    // The band: the fault current along the run, as wide as the tool's figures, from real runs only (this
    // run's boards, and the sweep's runs along the first feeder). A dot marks each run.
    function drawBand(frame, points) {
      clear(p.dots);
      const rt = p.routes;
      if (!rt.length) { p.bands.forEach((b) => b.update([], [])); return; }
      const scale = Math.max(...points.map((b) => b.highA), ...points.map((b) => (b.rated ? b.ratingA : 0)), 1);
      const hw = (a) => Math.max(3, (a / scale) * L.hw);
      const runs = [];
      let pts = [], widths = [];
      const along = (path, f) => {
        // A point a fraction f along a path of straight pieces.
        const lens = path.slice(1).map((q, n) => Math.hypot(q[0] - path[n][0], q[1] - path[n][1]));
        let left = f * lens.reduce((a, b) => a + b, 0);
        for (let n = 0; n < lens.length; n++) {
          if (left <= lens[n] || n === lens.length - 1) { const t = lens[n] ? left / lens[n] : 0; return [path[n][0] + (path[n + 1][0] - path[n][0]) * t, path[n][1] + (path[n + 1][1] - path[n][1]) * t]; }
          left -= lens[n];
        }
        return path[path.length - 1];
      };
      rt.forEach((r, k) => {
        // Tall: the band runs down the vertical run only; the short jog out of the switchboard carries none.
        // Wide: a feeder out of a fed board starts its band clear of that board's name plate.
        const path = tall && r.path.length === 3 ? [r.path[1], r.entry] : k > 0 ? [[r.path[0][0] + 10, r.path[0][1]], ...r.path.slice(1)] : r.path;
        const seg = points[k + 1].seg;
        const length = Number(seg.length_ft) || 0;
        const samples = [{ d: 0, a: points[k].highA }];
        const sw = frame.sweep;
        if (k === 0 && sw && sw.path === "segments.0.length_ft") {
          for (const q of sw.points) {
            if (!(q.x > 0 && q.x < length) || !q.result || !q.result.ok) continue;
            try { samples.push({ d: q.x, a: read(q.result, boardsOf(q.inputs)[1]).highA }); } catch { /* a refused run is left out */ }
          }
        }
        samples.push({ d: length, a: points[k + 1].highA });
        samples.sort((a, b) => a.d - b.d);
        // Corners of the route carry the width the samples give there; no new figures are made.
        for (const s of samples) {
          const q = along(path, length ? s.d / length : 0);
          pts.push(q); widths.push(hw(s.a)); runs.push(q);
        }
        if (p.bands[k]) p.bands[k].update(pts, widths);
        pts = []; widths = [];
      });
      if (!thumb) for (const q of runs) p.dots.append(svg("circle", { cx: q[0], cy: q[1], r: 2.6, class: "run-dot" }));
      // Words: what the band is, and its two end figures.
      const first = rt[0];
      if (p.bandTitle) {
        if (tall) setLabel(p.bandTitle, "");
        else {
          attr(p.bandTitle, { x: first.path[0][0] + 12, y: first.path[0][1] - hw(points[0].highA) - 12 });
          setLabel(p.bandTitle, "Band width = fault current", Math.max(120, first.entry[0] - first.path[0][0] - 100));
        }
      }
      if (p.bandEnds.length) {
        const a = first.path[0], last = rt[rt.length - 1];
        const endPt = last.entry;
        if (tall) {
          attr(p.bandEnds[0], { x: L.runX + L.hw + 12, y: a[1] - 18, "text-anchor": "start" });
          attr(p.bandEnds[1], { x: last.box.x + last.box.w + 6, y: last.box.y + 50, "text-anchor": "start" });
        } else {
          attr(p.bandEnds[0], { x: a[0] + 10, y: a[1] + hw(points[0].highA) + 18, "text-anchor": "start" });
          // The figure runs left from the end, where the band is wider: clear the edge at the figure's left end.
          // The band narrows along the run at a falling rate, so a straight line from start to end sits on or
          // above its edge there.
          const words = String(points[points.length - 1].high || "");
          const reach = Math.min(1, (words.length * F.fine * 0.62 + 8) / Math.max(1, endPt[0] - a[0]));
          const wEnd = hw(points[points.length - 1].highA), wStart = hw(points[0].highA);
          const clearOf = Math.max(wEnd, wEnd + (wStart - wEnd) * reach);
          // Between two boards too close for it, the figure goes over them.
          const from = last.path[0][0], fits = endPt[0] - from >= words.length * F.fine * 0.62 + 16;
          attr(p.bandEnds[1], fits ? { x: endPt[0] - 8, y: endPt[1] - clearOf - 8, "text-anchor": "end" }
            : { x: (from + endPt[0]) / 2, y: last.box.y - 9, "text-anchor": "middle" });
        }
        // On a phone a six-figure current is wider than the room beside the run, so it begins a little farther
        // left: the one at the start sits over the band, the other beside its board.
        if (tall) {
          const nudge = (n, words, least, edge) => {
            setLabel(n, words, 0);
            let wide = String(words).length * F.fine * 0.56;
            try { wide = n.getComputedTextLength() || wide; } catch { /* no layout here */ }
            attr(n, { x: Math.max(least, Math.min(Number(n.getAttribute("x")), L.w - edge - wide)) });
          };
          nudge(p.bandEnds[0], points[0].high, L.runX, 6);
          nudge(p.bandEnds[1], points[points.length - 1].high, last.box.x + last.box.w + 3, 2);
        }
        const roomFor = (n) => (tall ? L.w - Number(n.getAttribute("x")) - 2 : undefined);
        setLabel(p.bandEnds[0], points[0].high, roomFor(p.bandEnds[0]));
        setLabel(p.bandEnds[1], points[points.length - 1].high, roomFor(p.bandEnds[1]));
      }
    }

    return (frame) => {
      const i = frame.inputs;
      const segs = (i.segments || []).slice(0, L.maxSegs);
      const key = JSON.stringify([segs.map((s) => [s.name, Boolean(s.run)]), i.terminals_name, i.motors_hp, i.motor_load_amps,
        i.secondary_volts, i.phase, i.three_phase_source, (i.segments || []).length]);
      if (key !== shape) { p = makeParts(frame); shape = key; placed = null; }
      const points = readAll(frame).slice(0, segs.length + 1);

      // Words that follow the inputs and the result.
      const src = tall ? sourceTall(i) : sourceLines(i);
      if (p.util2) { put(p.util, src[0]); put(p.util2, src[1]); } else put(p.util, src.join(" "));
      put(p.xfName, `${num(i.transformer_kva, { digits: 1 })} kVA transformer`);
      const steps = maybe(frame.result, ["steps"], []);
      const zHigh = steps.find((s) => String(s.label).startsWith("Impedance for the high figure"));
      const xr = steps.find((s) => s.label === "Transformer X/R");
      const fla = String(maybe(frame.result, ["answer", "transformer full-load amps"], "")).split(", ")[0];
      if (tall) {
        put(p.xfZ, `${i.percent_impedance}% Z${zHigh ? `, high figure ${tidyZeros(zHigh.result)}` : ""}`);
        put(p.xfSec, `${i.secondary_volts} V secondary${xr ? `, X/R ${tidyZeros(xr.result)}` : ""}`);
        put(p.xfSec2, fla ? `${fla} full load` : "");
      } else {
        put(p.xfZ, `${i.percent_impedance}% Z${zHigh ? `, taken as ${tidyZeros(zHigh.result)} for the high figure` : ""}`);
        put(p.xfSec, `${i.secondary_volts} V secondary${xr ? ` · X/R ${tidyZeros(xr.result)}` : ""}${fla ? ` · ${fla} full load` : ""}`);
      }
      put(p.main, i.main_amps ? `${num(i.main_amps)} A main` : "Main");
      if (p.motorNote.length > 1) {
        const m = motorWords(i, frame.result);
        if (m.contribution) put(p.motorNote[p.motorRow], tall ? m.contribution : `${m.contribution} into`);
      }

      // The equipment shows its own check: struck through when the tool says it fails.
      p.msb.set({ state: points[0].state, struck: points[0].state === "fail" });
      p.boards.forEach((bd, k) => bd.set({ state: points[k + 1].state, struck: points[k + 1].state === "fail" }));

      // Positions, eased from the last ones when the frame may move.
      const next = positions(L, segs);
      const prev = placed;
      if (prev && prev.length === next.length && animate(frame)) {
        tweenValue(p, 0, 1, frame, (k) => place(next.map((v, n) => prev[n] + (v - prev[n]) * k), frame, points));
      } else place(next, frame, points);
      placed = next;

      // The first feeder cut across, as a drawing's section detail: top right (wide) or beside the run (tall).
      if (p.xsec && p.routes[0] && segs[0] && !segs[0].run) {
        clear(p.xsec);
        const r = tall ? 22 : 40;
        // Drawn about its own centre; place() moves it with the run (tall) or leaves it top right (wide).
        crossSection(p.xsec, { x: 0, y: 0, r, sys: p.sys, metal: segs[0].material });
        if (!tall) {
          const rows = feederRows(segs[0]);
          label(p.xsec, "Feeder in section", { x: -r - 16, y: -10, size: F.val, anchor: "end", cls: "t-name" });
          label(p.xsec, rows.slice(1).join(" in "), { x: -r - 16, y: 10, size: F.note, anchor: "end", cls: "t-val" });
          label(p.xsec, "phases, neutral and ground as drawn", { x: -r - 16, y: 28, size: F.fine, anchor: "end", cls: "t-note" });
        }
        placeSection();
      }

      // One gauge scale for every board, so the drop down the run reads at a glance.
      const scale = Math.max(...points.map((b) => Math.max(b.rated ? b.dutyA : b.highA, b.rated ? b.ratingA : 0)), 1) * 1.04;
      points.forEach((b, k) => fillReadout(p.reads[k], b, scale, frame));
      if (p.fault) p.fault.setAttribute("class", `fault-mark st-${points[points.length - 1].state}`);

      // A run of current to the fault when a value changes.
      const changedResult = frame.previous && JSON.stringify(frame.previous.result && frame.previous.result.answer) !== JSON.stringify(frame.result.answer);
      if (changedResult && p.routes.length) {
        const path = p.routes.flatMap((r) => r.path).concat([p.routes[p.routes.length - 1].lugs]);
        p.pulse.run(path, frame);
      }
      root.setAttribute("data-state", worst(points.map((b) => b.state)) || "none");
    };
  },
};

// ---------- the home page's thumbnail ----------
// One bold subject and the card's figure, on the kit's shared frame (kit/thumb.js), with no other words.
import * as T from "../kit/thumb.js";

function thumbPicture(root, headline) {
  const t = T.frame(root), d = T.draw(t.art);
  // The panel the fault reaches, struck, and the fault current there against what the gear can interrupt.
  d("rect", { x: 26, y: 18, width: 124, height: 176, rx: 3, style: T.ink(3, "#e3eaf3") });
  d("line", { x1: 88, y1: 34, x2: 88, y2: 178, style: { stroke: "var(--ink)", "stroke-width": 7 } });
  for (let k = 0; k < 5; k++) for (const x of [40, 98]) d("rect", { x, y: 36 + k * 28, width: 38, height: 18, rx: 2, style: T.ink(2, "#fff") });
  T.faultMarker(t.art, { x: 150, y: 62, s: 2.1 });
  const bars = T.group(t.art, {});
  return (f) => {
    T.clear(bars);
    const segs = f.inputs.segments || [];
    const name = segs.length ? segName(segs[segs.length - 1], segs.length - 1) : String(f.inputs.terminals_name || "");
    const duty = String(T.maybe(f.result, ["answer", `duty checked at ${name}`], ""));
    const value = duty ? T.numberIn(duty) : 0, rating = duty.includes("against") ? T.numberAfter(duty, "against") : null;
    const h = headline(f);
    T.bar(bars, { x: 196, y: 100, w: 260, h: 44, value, limit: rating, scale: Math.max(value, rating || 0) * 1.08 || 1, state: h.state === "fail" ? "fail" : "pass" });
    t.figure(`${h.value} ${h.unit}`.trim(), h.state);
  };
}
