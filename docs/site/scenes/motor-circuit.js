// Card 07, motor branch circuit. What to see: the branch as the parts in a row (breaker, wire, starter with its
// overload, disconnect, motor) and two separate threads, the motor table's current and the nameplate's current,
// each running only to the parts it sizes. The decision: what wire to pull, the largest breaker, and where the
// overload has to trip, knowing that the nameplate sets the overload alone.
// Every number on this drawing is an input or is read out of the motor-circuit tool's own result.

import {
  article,
  svg, group, clear, pick, maybe, numberIn, label, setLabel, attr, num, tidyZeros, conductors, system,
  crossSection, raceway, pulse, animate,
} from "../kit/stage.js";

// ---------- reading the tool's answer ----------

const SOURCE = { table: "table", plate: "nameplate", both: "both" };

// Which current an answer line says it came from: "30.8 A, from the table", "34 A, from the nameplate",
// "28 A, from table and nameplate, the same", "28 A, the nameplate, because ...". "28 A, the smaller of table and
// nameplate, ..." names both, so its figure says which one it is.
function sourceOf(line, tableA, plateA) {
  const s = String(line);
  if (/the same/.test(s)) return "both";
  if (/the (?:smaller|larger) of/.test(s)) {
    const lead = amps(s);
    return lead === tableA && lead === plateA ? "both" : lead === plateA ? "plate" : "table";
  }
  const t = s.indexOf("table"), p = s.indexOf("nameplate");
  if (p >= 0 && (t < 0 || p < t)) return "plate";
  return "table";
}

const amps = (text) => (String(text).match(/[\d,]+(?:\.\d+)? A/) || [""])[0];
const stepOf = (result, name) => maybe(result, ["steps"], []).find((s) => String(s.label) === name) || null;
// "30.8 x 2.50 = 77 A" -> "30.8 A × 2.50 = 77 A"; "30.8 x 1.25" -> "30.8 A × 1.25"
const times = (sub) => String(sub || "").replace(/^([\d.,]+) x ([\d.]+)/, "$1 A × $2");

function read(result) {
  const a = pick(result, "answer");
  const flc = String(pick(a, ["full-load current"]));
  const wireLine = String(pick(a, ["branch wire"]));
  // "#8 Cu at 75C (50 A, needs 38.5 A)"; "2 sets of 500 kcmil Cu at 75C (760 A total, needs 737.5 A)".
  const w = wireLine.match(/^(?:(\d+) sets of )?(\S+(?: kcmil)?) (Cu|Al) at (\d+)C \(([\d.,]+ A(?: total)?), needs ([\d.,]+ A)\)/);
  const ol = String(pick(a, "overload"));
  const o = ol.match(/at or under ([\d.,]+ A) \((\d+)% of ([\d.,]+ A) nameplate\)/);
  const disc = String(pick(a, "disconnect"));
  const better = disc.match(/so ([\d.,]+ A) is the better job/);
  // "at least 32.2 A by the code (115% of the 28 A table current); ..." names where the code minimum comes from.
  const code = disc.match(/by the code \((\d+%) of the ([\d.,]+ A) (table|nameplate) current\)/);
  const wireStep = stepOf(result, "Branch wire must carry");
  const brkStep = stepOf(result, "Short-circuit device, inverse-time breaker");
  const discStep = stepOf(result, "Disconnect ampere rating, at least");
  const olStep = stepOf(result, "Overload");
  const tableA = amps(flc), plateA = (flc.match(/, ([\d.,]+ A) nameplate/) || [])[1] || "";
  return {
    tableA,
    column: (flc.match(/\((\d+V) column\)/) || [])[1] || "",
    plateA,
    wireFrom: sourceOf(pick(a, ["wire and disconnect from"]), tableA, plateA),
    breakerFrom: sourceOf(pick(a, ["breaker and fuses from"]), tableA, plateA),
    breaker: amps(pick(a, "breaker")),
    fuse: amps(pick(a, "fuse")),
    wire: w ? { sets: w[1] || "", size: w[2], metal: w[3], column: `${w[4]}C`, carries: w[5], needs: w[6] } : null,
    wireLine,
    overload: o ? { at: o[1], pct: `${o[2]}%`, plate: o[3] } : { at: amps(ol), pct: "", plate: "" },
    disconnect: amps(disc),
    disconnectBetter: better ? better[1] : "",
    discCode: code ? { pct: code[1], a: code[2], kind: code[3] === "table" ? "table" : "plate" } : null,
    wireHow: wireStep ? `${times(wireStep.substitution)} = ${wireStep.result}` : "",
    breakerHow: brkStep ? times(brkStep.substitution) : "",
    discHow: discStep ? times(discStep.substitution) : "",
    olHow: olStep ? times(olStep.substitution) : "",
  };
}

// Which current feeds the disconnect: its code minimum's source, and the other one too when it gives the better job.
const discSrc = (r) => (r.discCode ? (r.disconnectBetter ? "both" : r.discCode.kind) : r.wireFrom);

const wireName = (r) => (r.wire ? `${r.wire.sets ? `${r.wire.sets} × ` : ""}${r.wire.size} ${r.wire.metal}` : "");
// A plate figure the user may have left blank.
const given = (v) => (v === undefined || v === null || v === "" ? "not given" : tidyZeros(String(v)));
const fromWords = (src, r) => (src === "plate" ? `from the ${r.plateA} nameplate` : src === "both" ? `from ${r.tableA}, table and nameplate the same`
  : `from the ${r.tableA} table current`);

// Bare stranded conductor diameters in inches (NEC Chapter 9, Table 8), so the wire cut across is drawn to
// scale against the next size, keyed by the size as the tool writes it. Pixels only. A size not here (a kcmil
// wire) is drawn at a fixed size that fits beside its figure, and the caption says it is not to scale.
const DIA = { "#14": 0.073, "#12": 0.092, "#10": 0.116, "#8": 0.146, "#6": 0.184, "#4": 0.232, "#3": 0.260, "#2": 0.292,
  "#1": 0.332, "1/0": 0.373, "2/0": 0.419, "3/0": 0.470, "4/0": 0.528 };
const scaled = (r) => !!(r.wire && DIA[r.wire.size]);

// ---------- colours: the two currents, by token, each with a line style as well as its colour ----------

const TABLE = { stroke: "var(--blue)" };
const PLATE = { stroke: "var(--copper)" };
const FILL = { table: { fill: "var(--blue)" }, plate: { fill: "var(--copper)" } };

// ---------- layout ----------
// Wide is 1000 x 650: the parts in a row across the middle, power left to right; the table thread across the top,
// the nameplate thread across the bottom, the readouts under them. Tall is 480 x 1010: the parts in a column,
// power top to bottom, the table thread down the left, the nameplate thread down the right, readouts beside.

const WIDE = {
  w: 1000, h: 650,
  chip: { x: 22, y: 16, w: 262, h: 96 },
  plate: { x: 676, y: 14, w: 290, h: 112 },
  rowY: 300, tableY: 160, plateY: 428, plateX: 984,
  breaker: { x: 70, y: 232, w: 76, h: 136 },
  starter: { x: 364, y: 214, w: 176, h: 172 },
  disc: { x: 612, y: 226, w: 80, h: 148 },
  motor: { x: 772, y: 246, w: 164, h: 116 },
  wireDropX: 258,
  read: { y: 452, cols: { breaker: [22, 160], wire: [200, 166], overload: [388, 170], disc: [578, 156], legend: [752, 238] } },
  font: { head: 16, big: 38, note: 14.5, fine: 14, chip: 32, plate: 15, key: 10.5, m: 13, ol: 11.5 },
  lead: [20, 39, 58], cell: { rows: [40, 72], key: 10, val: 24, h: 30 },
};
const TALL = {
  w: 480, h: 1010,
  chip: { x: 14, y: 14, w: 226, h: 96 },
  plate: { x: 252, y: 14, w: 214, h: 124 },
  colX: 132, tableX: 26, plateX: 236,
  breaker: { x: 98, y: 156, w: 68, h: 100 },
  starter: { x: 70, y: 330, w: 124, h: 166 },
  disc: { x: 96, y: 580, w: 72, h: 100 },
  motor: { x: 62, y: 746, w: 156, h: 104 },
  read: { x: 256, w: 212, at: { breaker: 150, wire: 278, overload: 420, disc: 566 } },
  // On a 390 px phone the tall sheet is drawn at about 0.71 of its units: small print is 16 units or more, 11 px;
  // the figures are 19 or more, 13 px. The legend runs full width under the motor so its lines need not shrink.
  font: { head: 17, big: 30, note: 16, fine: 16, chip: 30, plate: 19, key: 16, m: 16, ol: 16 },
  lead: [21, 42, 63], cell: { rows: [38, 78], key: 12, val: 31, h: 36 }, legend: { x: 14, y: 866, w: 452 },
};

// ---------- drawing pieces ----------

function arrowHead(g, [x, y], dir, style) {
  const s = 7;
  const d = { down: `M${x},${y} l${-s / 1.6},${-s} l${s * 1.25},0 Z`, up: `M${x},${y} l${-s / 1.6},${s} l${s * 1.25},0 Z`,
    right: `M${x},${y} l${-s},${-s / 1.6} l0,${s * 1.25} Z`, left: `M${x},${y} l${s},${-s / 1.6} l0,${s * 1.25} Z` }[dir];
  g.append(svg("path", { d, style: { fill: style.stroke, stroke: "none" } }));
}

// A thread: a run of one current along polyline points, cased in white so it reads over the drawing. Dashed for
// the nameplate, solid for the table: the line itself says which, not only its colour.
function threadLine(g, pts, style, { dashed = false, faint = false } = {}) {
  const p = pts.map((q) => q.join(",")).join(" ");
  g.append(svg("polyline", { points: p, fill: "none", style: { stroke: "var(--sheet)", "stroke-width": 8, "stroke-linejoin": "round" } }));
  g.append(svg("polyline", { points: p, fill: "none", style: { ...style, "stroke-width": faint ? 1.6 : 3.4,
    "stroke-dasharray": dashed ? "9 5" : faint ? "3 4" : "none", "stroke-linejoin": "round", opacity: faint ? 0.75 : 1 } }));
}

// A molded-case breaker seen from the front: body, line and load lugs, handle, a trip-unit face.
function breakerFace(g, { x, y, w, h }) {
  const n = group(g, { class: "mc-part", "data-keep-clear": "the breaker" });
  n.append(svg("rect", { x, y, width: w, height: h, rx: 3, class: "sym-body" }));
  for (const k of [0.25, 0.5, 0.75]) {
    n.append(svg("rect", { x: x + w * k - 5, y: y + 6, width: 10, height: 12, class: "eq-lugs" }));
    n.append(svg("rect", { x: x + w * k - 5, y: y + h - 18, width: 10, height: 12, class: "eq-lugs" }));
  }
  n.append(svg("rect", { x: x + 10, y: y + h * 0.3, width: w - 20, height: h * 0.4, class: "eq-device" }));
  n.append(svg("rect", { x: x + w / 2 - 7, y: y + h * 0.33, width: 14, height: h * 0.2, class: "eq-handle" }));
  return n;
}

// A magnetic starter: one enclosure, the contactor (three poles, coil M) above or beside the overload relay
// (three heater windows and its dial). `vertical` stacks them for the tall layout.
function starterBox(g, { x, y, w, h }, vertical, letters = { m: 13, ol: 11.5 }) {
  const n = group(g, { class: "mc-part", "data-keep-clear": "the starter" });
  n.append(svg("rect", { x, y, width: w, height: h, rx: 3, class: "eq-body" }));
  n.append(svg("rect", { x: x + 6, y: y + 6, width: w - 12, height: h - 12, class: "eq-deadfront" }));
  const c = vertical ? { x: x + 14, y: y + 14, w: w - 28, h: h * 0.42 } : { x: x + 12, y: y + 16, w: w * 0.4, h: h - 32 };
  const o = vertical ? { x: x + 14, y: y + h * 0.42 + 26, w: w - 28, h: h * 0.58 - 40 } : { x: x + w * 0.5 + 4, y: y + 16, w: w * 0.5 - 16, h: h - 32 };
  n.append(svg("rect", { x: c.x, y: c.y, width: c.w, height: c.h, rx: 2, class: "sym-body" }));
  for (const k of [0.25, 0.5, 0.75]) {
    const px = c.x + c.w * k;
    n.append(svg("line", { x1: px, y1: c.y + 8, x2: px, y2: c.y + c.h * 0.34, class: "sym-line sym-fine" }));
    n.append(svg("line", { x1: px - 6, y1: c.y + c.h * 0.42, x2: px + 6, y2: c.y + c.h * 0.42, class: "sym-line" }));
  }
  n.append(svg("circle", { cx: c.x + c.w / 2, cy: c.y + c.h * 0.72, r: Math.min(13, c.w * 0.2), class: "sym-body" }));
  n.append(svg("text", { x: c.x + c.w / 2, y: c.y + c.h * 0.72 + 5, class: "t sym-letter", "text-anchor": "middle", "font-size": letters.m, text: "M" }));
  n.append(svg("rect", { x: o.x, y: o.y, width: o.w, height: o.h, rx: 2, class: "sym-body", style: { stroke: "var(--copper)", "stroke-width": 2.6 } }));
  for (const k of [0.25, 0.5, 0.75]) {
    const px = o.x + o.w * k;
    n.append(svg("rect", { x: px - 5, y: o.y + 8, width: 10, height: Math.min(22, o.h * 0.32), class: "eq-device" }));
  }
  n.append(svg("circle", { cx: o.x + o.w / 2, cy: o.y + o.h * 0.7, r: Math.min(12, o.w * 0.18), class: "eq-device" }));
  n.append(svg("line", { x1: o.x + o.w / 2, y1: o.y + o.h * 0.7, x2: o.x + o.w / 2 + 7, y2: o.y + o.h * 0.7 - 7, class: "sym-line sym-fine" }));
  n.append(svg("text", { x: o.x + o.w / 2, y: o.y + o.h - 7, class: "t sym-letter", "text-anchor": "middle", "font-size": letters.ol, text: "OL" }));
  return { node: n, contactor: c, overload: o };
}

// A safety switch: enclosure, the handle on its side, a window.
function disconnectBox(g, { x, y, w, h }, side = "right") {
  const n = group(g, { class: "mc-part", "data-keep-clear": "the disconnect" });
  n.append(svg("rect", { x, y, width: w, height: h, rx: 3, class: "eq-body" }));
  n.append(svg("rect", { x: x + 8, y: y + 10, width: w - 16, height: h * 0.34, class: "eq-deadfront" }));
  for (const k of [0.3, 0.5, 0.7]) n.append(svg("line", { x1: x + w * k, y1: y + 16, x2: x + w * k + 7, y2: y + 10 + h * 0.3, class: "sym-line sym-fine" }));
  const hx = side === "right" ? x + w : x - 10;
  n.append(svg("rect", { x: hx, y: y + h * 0.28, width: 10, height: 18, class: "eq-handle" }));
  n.append(svg("rect", { x: side === "right" ? hx + 2 : hx - 18, y: y + h * 0.28 + 4, width: 16, height: 9, rx: 2, class: "eq-handle" }));
  return n;
}

// A totally enclosed fan-cooled motor from the side: frame with fins, end bell, shaft, feet, conduit box on top
// and a small plate on the frame (its words are blown up in the nameplate callout).
function motorSide(g, { x, y, w, h }) {
  const n = group(g, { class: "mc-part", "data-keep-clear": "the motor" });
  n.append(svg("rect", { x: x + 8, y: y + h, width: 26, height: 10, class: "eq-base" }));
  n.append(svg("rect", { x: x + w - 46, y: y + h, width: 26, height: 10, class: "eq-base" }));
  n.append(svg("path", { d: `M${x},${y + 14} q-14,${h / 2 - 14} 0,${h - 28} Z`, class: "sym-body" }));
  n.append(svg("rect", { x, y, width: w, height: h, rx: 10, class: "sym-body" }));
  for (let fx = x + 12; fx < x + w * 0.42; fx += 9) n.append(svg("line", { x1: fx, y1: y + 8, x2: fx, y2: y + h - 8, class: "sym-line sym-fine" }));
  n.append(svg("rect", { x: x + w, y: y + h / 2 - 8, width: 24, height: 16, class: "sym-body" }));
  n.append(svg("rect", { x: x + 12, y: y - 26, width: 40, height: 28, rx: 2, class: "sym-body" }));
  const plate = { x: x + w * 0.5, y: y + 22, w: w * 0.42, h: h - 44 };
  n.append(svg("rect", { x: plate.x, y: plate.y, width: plate.w, height: plate.h, rx: 2, class: "eq-nameplate", style: { stroke: "var(--copper)", "stroke-width": 2.2 } }));
  for (let k = 1; k < 5; k++) n.append(svg("line", { x1: plate.x + 6, y1: plate.y + (k * plate.h) / 5, x2: plate.x + plate.w - 6, y2: plate.y + (k * plate.h) / 5, class: "sym-line sym-fine" }));
  return { node: n, plate, box: { x: x + 12, y: y - 26, w: 40, h: 28 } };
}

// ---------- the scene ----------

export default {
  tool: "motor-circuit",
  question: "Which current sizes which part of a motor branch?",
  size: [WIDE.w, WIDE.h],
  tall: [TALL.w, TALL.h],
  thumbView: T.THUMB.view,
  knobs: [
    { path: "nameplate_fla", label: "Nameplate amps", short: "Nameplate", unit: "A", min: 21, max: 40, step: 0.1 },
    { path: "volts", label: "Voltage, line to line", short: "Volts", unit: "V", options: [200, 208, 230, 460, 575] },
    { path: "service_factor", label: "Service factor on the plate", short: "SF", unit: "", options: [1, 1.15, 1.25] },
    { path: "low_speed_or_high_torque", label: "Slow (under 1,200 rpm) or high torque", short: "Slow", unit: "", options: ["no", "yes"] },
  ],

  headline(frame) {
    const r = read(frame.result);
    return {
      value: r.wire ? `${r.wire.sets ? `${r.wire.sets} × ` : ""}${r.wire.size}` : "", unit: r.wire ? r.wire.metal : "A",
      says: `at ${r.wire ? r.wire.column : ""}, on a breaker of ${r.breaker} at most. The overload trips at or under ${r.overload.at}, from the ${r.plateA} nameplate alone.`,
      // A sizing answer with nothing to pass or fail: it is sized, not unchecked. The kit shows any MARGINAL,
      // HOLD or FAIL the tool gives in its place.
      state: "sized",
    };
  },

  caption(frame) {
    const sys = system(frame.inputs.volts, 3);
    const r = read(frame.result);
    const cut = scaled(r) ? "Not to scale, except the wire cut across, which is drawn to scale against the other sizes."
      : `Not to scale, the wire cut across included: no diameter here for ${r.wire ? r.wire.size : "this wire"}.`;
    const colours = sys === "208" ? "Branch wires in the common 208Y/120 V colours (black, red, blue) with the green ground; no neutral to a three-phase motor"
      : "Branch wires drawn as three phases and the green ground; no neutral to a three-phase motor";
    return "Solid blue: the motor table's current. Dashed copper: the nameplate's current. Each runs only to the parts the calculator sizes from it. " +
      `${colours}: local practice, not an NEC rule. ${cut} Nothing you already have was checked.`;
  },

  describe(frame) {
    const i = frame.inputs;
    const r = read(frame.result);
    return [`Motor branch for ${article(i.hp)} hp, ${i.volts} V three-phase motor, nameplate ${i.nameplate_fla} A, service factor ${given(i.service_factor)}.`,
      `The motor table gives ${r.tableA} (${r.column} column).`,
      `Breaker at most ${r.breaker} inverse-time, or ${article(r.fuse)} dual-element fuse, ${fromWords(r.breakerFrom, r)}.`,
      `Branch wire ${wireName(r)} at ${r.wire ? r.wire.column : ""}, carrying ${r.wire ? r.wire.carries : ""} against ${r.wire ? r.wire.needs : ""} needed, ${fromWords(r.wireFrom, r)}.`,
      `Overload trips at or under ${r.overload.at}, ${r.overload.pct} of the ${r.overload.plate} nameplate, from the nameplate alone.`,
      (r.discCode ? `Disconnect at least ${r.disconnect} by the code, ${r.discCode.pct} of the ${r.discCode.a} ${r.discCode.kind === "table" ? "table" : "nameplate"} current${r.disconnectBetter ? `; ${r.disconnectBetter} is the better job` : ""}, horsepower rated.`
        : `Disconnect at least ${r.disconnect}${r.disconnectBetter ? `, ${r.disconnectBetter} the better job` : ""}, horsepower rated, ${fromWords(r.wireFrom, r)}.`)].join(" ");
  },

  build(stage) {
    if (stage.thumb) return thumbPicture(stage.root, (f) => this.headline(f));
    const tall = stage.layout === "tall";
    const L = tall ? TALL : WIDE;
    const F = L.font;
    const thumb = stage.thumb;
    const root = stage.root;
    const layer = {
      wires: group(root, { class: "mc-wires" }),
      parts: group(root, { class: "mc-parts" }),
      threads: group(root, { class: "mc-threads" }),
      words: group(root, { class: "mc-words" }),
      top: group(root, { class: "mc-top" }),
    };
    const words = (parent, text, o) => (thumb && !o.keep ? null : label(parent, text, o));
    const put = (node, text, max) => { if (node) setLabel(node, text, max); };
    let shape = null;
    let p = null;
    let lastRead = null;

    function makeParts(frame) {
      Object.values(layer).forEach(clear);
      const sys = system(frame.inputs.volts, 3);
      const out = { sys };
      // The motor table: where the table thread starts.
      const c = L.chip;
      const chip = group(layer.parts, { "data-keep-clear": "the motor table" });
      chip.append(svg("rect", { x: c.x, y: c.y, width: c.w, height: c.h, rx: 2, class: "sym-body", style: { stroke: "var(--blue)", "stroke-width": 2 } }));
      chip.append(svg("rect", { x: c.x, y: c.y, width: 6, height: c.h, style: { fill: "var(--blue)" } }));
      out.chipHead = label(chip, "Motor table current", { x: c.x + 16, y: c.y + 24, size: F.head, cls: "t-name", max: c.w - 26 });
      out.chipSub = words(chip, "", { x: c.x + 16, y: c.y + 44, size: F.fine, cls: "t-note", max: c.w - 26 });
      out.chipBig = label(chip, "", { x: c.x + 16, y: c.y + c.h - 14, size: thumb ? F.chip * 1.25 : F.chip, cls: "t-big", max: c.w - 26 });
      out.chipBig.style.setProperty("fill", "var(--blue)");

      // The nameplate, blown up and readable.
      const pl = L.plate;
      const plate = group(layer.parts, { "data-keep-clear": "the nameplate" });
      plate.append(svg("rect", { x: pl.x, y: pl.y, width: pl.w, height: pl.h, rx: 4, class: "eq-nameplate", style: { stroke: "var(--copper)", "stroke-width": 2.4 } }));
      for (const [dx, dy] of [[7, 7], [pl.w - 7, 7], [7, pl.h - 7], [pl.w - 7, pl.h - 7]]) plate.append(svg("circle", { cx: pl.x + dx, cy: pl.y + dy, r: 2.2, class: "eq-screw" }));
      out.plateHead = label(plate, "Motor nameplate", { x: pl.x + 16, y: pl.y + 24, size: F.head, cls: "t-name", max: pl.w - 30 });
      const cw = (pl.w - 24) / 3;
      const C = L.cell;
      const rowY = [pl.y + C.rows[0], pl.y + C.rows[1]];
      out.cells = [];
      for (let r = 0; r < 2; r++) for (let k = 0; k < 3; k++) {
        const cx = pl.x + 12 + k * cw;
        const fla = r === 0 && k === (tall ? 0 : 2);
        if (fla) plate.append(svg("rect", { x: cx - 2, y: rowY[r] - 2, width: cw, height: C.h, rx: 2, style: { fill: "color-mix(in srgb, var(--copper) 16%, #fff)", stroke: "var(--copper)", "stroke-width": 1.6 } }));
        out.cells.push({
          key: words(plate, "", { x: cx + 4, y: rowY[r] + C.key, size: F.key, cls: "t-note", max: cw - 8 }),
          val: label(plate, "", { x: cx + 4, y: rowY[r] + C.val, size: F.plate, cls: "t-val", max: cw - 8 }),
        });
      }
      out.flaCell = { x: pl.x + 12 + (tall ? 0 : 2) * cw - 2, y: rowY[0] - 2, w: cw, h: C.h };

      // The parts.
      out.breaker = breakerFace(layer.parts, L.breaker);
      out.starter = starterBox(layer.parts, L.starter, tall, { m: F.m, ol: F.ol });
      out.disc = disconnectBox(layer.parts, L.disc, tall ? "left" : "right");
      out.motor = motorSide(layer.parts, L.motor);
      out.plateLeader = svg("polyline", { fill: "none", class: "leader-line", style: { "stroke-dasharray": "2 3" } });
      layer.parts.append(out.plateLeader);

      // The branch wires, three phases and the ground, through every part.
      const wires = ["a", "b", "c", "egc"];
      out.runs = [0, 1, 2].map(() => conductors(layer.wires, [[0, 0], [1, 0]], { sys, wires, gap: 4.6, width: 2.4 }));
      out.pipes = [0, 1].map(() => raceway.elevation(layer.wires, { d: 26, every: tall ? 0 : 52 }));
      out.threads = group(layer.threads, {});
      out.pulse = pulse(layer.top);
      out.xsec = thumb ? null : group(layer.words, { "data-keep-clear": "the wire cut across" });

      // Readouts: a heading, the figure, where it came from, and the tool's own arithmetic.
      out.reads = {};
      for (const key of ["breaker", "wire", "overload", "disc"]) out.reads[key] = makeRead(key);
      out.legend = thumb ? null : makeLegend();
      return out;
    }

    function readBox(key) {
      if (!tall) {
        const [x, w] = L.read.cols[key];
        return { x, y: L.read.y, w };
      }
      return { x: L.read.x, y: L.read.at[key], w: L.read.w };
    }

    function makeRead(key) {
      const b = readBox(key);
      const g = group(layer.words, { class: "mc-read" });
      const big = thumb ? F.big * 1.5 : F.big;
      const r = { g, b };
      r.bar = svg("rect", { x: b.x, y: b.y, width: Math.min(46, b.w), height: 4 });
      g.append(r.bar);
      r.head = words(g, "", { x: b.x, y: b.y + 22, size: F.head, cls: "t-name", max: b.w });
      r.big = label(g, "", { x: b.x, y: b.y + (thumb ? 20 : 24) + big * 0.96, size: big, cls: "t-big", max: key === "wire" && !thumb ? b.w - 64 : b.w });
      const y0 = b.y + 24 + big + 20;
      r.from = words(g, "", { x: b.x, y: y0, size: F.note, cls: "t-val", max: b.w });
      r.how = words(g, "", { x: b.x, y: y0 + L.lead[0], size: F.fine, cls: "t-note", max: b.w });
      r.more = words(g, "", { x: b.x, y: y0 + L.lead[1], size: F.fine, cls: "t-note", max: b.w });
      r.more2 = words(g, "", { x: b.x, y: y0 + L.lead[2], size: F.fine, cls: "t-note", max: b.w });
      return r;
    }

    function makeLegend() {
      const g = group(layer.words, { class: "mc-legend" });
      const at = tall ? L.legend : { x: L.read.cols.legend[0], y: L.read.y, w: L.read.cols.legend[1] };
      const out = { g, rows: [] };
      out.head = label(g, "Two currents, two jobs", { x: at.x, y: at.y + 22, size: F.head, cls: "t-name", max: at.w });
      [["table", TABLE, false], ["plate", PLATE, true]].forEach(([k, style, dashed], n) => {
        // Tall: each row is two lines, what sizes and the parts it sizes, on the full width.
        const y = at.y + 48 + n * (tall ? 50 : 62);
        threadLine(g, [[at.x, y - 5], [at.x + 34, y - 5]], style, { dashed });
        out.rows.push({
          a: label(g, "", { x: at.x + 44, y, size: F.note, cls: "t-val", max: at.w - 44 }),
          b: label(g, "", { x: at.x + 44, y: y + (tall ? 21 : 18), size: F.fine, cls: "t-note", max: at.w - 44 }),
          c: label(g, "", { x: at.x + 44, y: y + 35, size: F.fine, cls: "t-note", max: at.w - 44 }),
        });
      });
      return out;
    }

    // ----- the wires and the threads, placed for this result -----
    function placeWires() {
      const B = L.breaker, S = L.starter, D = L.disc, M = L.motor;
      const box = p.motor.box;
      if (!tall) {
        const y = L.rowY;
        p.runs[0].update([[B.x + B.w, y], [S.x, y]]);
        p.runs[1].update([[S.x + S.w, y], [D.x, y]]);
        p.runs[2].update([[D.x + D.w + 10, y], [box.x - 22, y], [box.x - 22, box.y + 14], [box.x, box.y + 14]]);
        p.pipes[0].update([[B.x + B.w + 30, y], [S.x - 18, y]]);
        p.pipes[1].update([[S.x + S.w + 14, y], [D.x - 12, y]]);
      } else {
        const x = L.colX;
        p.runs[0].update([[x, B.y + B.h], [x, S.y]]);
        p.runs[1].update([[x, S.y + S.h], [x, D.y]]);
        p.runs[2].update([[x, D.y + D.h], [x, box.y - 18], [box.x + box.w / 2, box.y - 18], [box.x + box.w / 2, box.y]]);
        p.pipes[0].update([[x, B.y + B.h + 14], [x, S.y - 12]]);
        p.pipes[1].update([[x, S.y + S.h + 12], [x, D.y - 10]]);
      }
      // A dotted leader from the plate on the motor to the blown-up nameplate.
      const mp = p.motor.plate, pl = L.plate;
      if (tall) attr(p.plateLeader, { visibility: "hidden" });
      else attr(p.plateLeader, { points: `${mp.x + mp.w / 2},${mp.y} ${mp.x + mp.w / 2},${pl.y + pl.h + 26} ${pl.x + 40},${pl.y + pl.h + 26} ${pl.x + 40},${pl.y + pl.h}` });
    }

    // Where each part takes its current: a point on the table side and one on the nameplate side.
    function ports() {
      const B = L.breaker, S = L.starter, D = L.disc;
      const o = p.starter.overload;
      if (!tall) {
        return {
          breaker: { table: [B.x + B.w / 2, B.y], plate: [B.x + B.w / 2, B.y + B.h] },
          wire: { table: [L.wireDropX, L.rowY - 16], plate: [L.wireDropX, L.rowY + 16] },
          overload: { plate: [o.x + o.w / 2, S.y + S.h] },
          disc: { table: [D.x + D.w / 2, D.y], plate: [D.x + D.w / 2, D.y + D.h] },
        };
      }
      return {
        breaker: { table: [B.x, B.y + B.h / 2], plate: [B.x + B.w, B.y + B.h / 2] },
        wire: { table: [L.colX - 16, (B.y + B.h + S.y) / 2], plate: [L.colX + 16, (B.y + B.h + S.y) / 2] },
        overload: { plate: [S.x + S.w, o.y + o.h / 2] },
        disc: { table: [D.x, D.y + D.h * 0.72], plate: [D.x + D.w, D.y + D.h * 0.72] },
      };
    }

    function drawThreads(r) {
      const g = p.threads;
      clear(g);
      const at = ports();
      const src = { breaker: r.breakerFrom, wire: r.wireFrom, disc: discSrc(r) };
      const fromTable = (k) => src[k] === "table" || src[k] === "both";
      const fromPlate = (k) => src[k] === "plate" || src[k] === "both";
      const tablePorts = ["breaker", "wire", "disc"];
      const platePorts = ["overload", ...["disc", "wire", "breaker"].filter(fromPlate)];
      const c = L.chip, pl = L.plate, fla = p.flaCell;
      const lines = { table: [], plate: [] };
      if (!tall) {
        // Table: down out of the chip, across the top, a drop to each part.
        const ty = L.tableY;
        const far = Math.max(...tablePorts.map((k) => at[k].table[0]));
        const trunk = [[c.x + 40, c.y + c.h], [c.x + 40, ty], [far, ty]];
        threadLine(g, trunk, TABLE, { faint: !tablePorts.some(fromTable) });
        lines.table = trunk;
        for (const k of tablePorts) {
          const used = fromTable(k);
          const end = at[k].table;
          threadLine(g, [[end[0], ty], [end[0], end[1] - 2]], TABLE, { faint: !used });
          if (used) arrowHead(g, end, "down", TABLE);
        }
        // Nameplate: out of the FLA cell, down the right edge, back along the bottom, up into each part it sets.
        const py = L.plateY;
        const near = Math.min(...platePorts.map((k) => at[k].plate[0]));
        const trunk2 = [[fla.x + fla.w, fla.y + fla.h / 2], [L.plateX, fla.y + fla.h / 2], [L.plateX, py], [near, py]];
        threadLine(g, trunk2, PLATE, { dashed: true });
        lines.plate = trunk2;
        for (const k of platePorts) {
          const end = at[k].plate;
          threadLine(g, [[end[0], py], [end[0], end[1] + 2]], PLATE, { dashed: true });
          arrowHead(g, end, "up", PLATE);
        }
      } else {
        const tx = L.tableX;
        const low = Math.max(...tablePorts.map((k) => at[k].table[1]));
        const trunk = [[tx, c.y + c.h], [tx, low]];
        threadLine(g, trunk, TABLE, { faint: !tablePorts.some(fromTable) });
        lines.table = trunk;
        for (const k of tablePorts) {
          const used = fromTable(k);
          const end = at[k].table;
          threadLine(g, [[tx, end[1]], [end[0] - 2, end[1]]], TABLE, { faint: !used });
          if (used) arrowHead(g, end, "right", TABLE);
        }
        const px = L.plateX;
        const high = Math.max(...platePorts.map((k) => at[k].plate[1]));
        const top = Math.min(...platePorts.map((k) => at[k].plate[1]));
        const trunk2 = [[fla.x, fla.y + fla.h / 2], [px, fla.y + fla.h / 2], [px, Math.max(high, top)]];
        threadLine(g, trunk2, PLATE, { dashed: true });
        lines.plate = trunk2;
        for (const k of platePorts) {
          const end = at[k].plate;
          threadLine(g, [[px, end[1]], [end[0] + 2, end[1]]], PLATE, { dashed: true });
          arrowHead(g, end, "left", PLATE);
        }
      }
      p.lines = lines;
    }

    function fillRead(key, { head, big, src, from, how, more, more2 }) {
      const r = p.reads[key];
      const style = src === "plate" ? PLATE : TABLE;
      r.bar.style.setProperty("fill", style.stroke);
      put(r.head, head);
      put(r.big, big);
      put(r.from, from);
      if (r.from) r.from.style.setProperty("fill", src === "plate" ? "var(--copper)" : "var(--blue)");
      put(r.how, how || "");
      put(r.more, more || "");
      put(r.more2, tall ? "" : more2 || "");
    }

    function fill(frame, r) {
      const i = frame.inputs;
      put(p.chipSub, `${num(i.hp, { digits: 2 })} hp, ${r.column} column`);
      put(p.chipBig, r.tableA);
      const hp = ["HP", num(i.hp, { digits: 2 })], volts = ["Volts", String(i.volts)], fla = ["FLA", num(i.nameplate_fla, { digits: 2 })];
      const ph = ["Phase", String(i.phase)], sf = ["SF", given(i.service_factor)], des = ["Design", i.design_letter || "not given"];
      // The FLA cell sits where its thread leaves the plate: top right (wide), top left (tall).
      const cells = tall ? [fla, hp, volts, sf, ph, des] : [hp, volts, fla, ph, sf, des];
      cells.forEach((c, n) => { put(p.cells[n].key, c[0]); put(p.cells[n].val, thumb && c !== fla ? "" : c[1]); });

      const fromLine = (s) => (s === "plate" ? `from the ${r.plateA} nameplate` : s === "both" ? "table = nameplate" : `from the ${r.tableA} table`);
      fillRead("breaker", { head: "Breaker, at most", big: r.breaker, src: r.breakerFrom === "plate" ? "plate" : "table",
        from: fromLine(r.breakerFrom), how: r.breakerHow, more: "next size up allowed", more2: `fuse: ${r.fuse} dual-element` });
      fillRead("wire", { head: "Branch wire", big: wireName(r), src: r.wireFrom === "plate" ? "plate" : "table",
        from: fromLine(r.wireFrom), how: r.wireHow, more: r.wire ? `${r.wire.column} column: ${r.wire.carries}` : "", more2: "before heat or bundling" });
      fillRead("overload", { head: "Overload, at or under", big: r.overload.at, src: "plate",
        from: `from the ${r.overload.plate} nameplate`, how: r.olHow, more: tall ? "set it by the plate amps" : "a ceiling, not a dial setting:",
        more2: "set it by the plate amps" });
      if (r.discCode) {
        // The code minimum and the better job come from different currents: say each one's source.
        const whose = r.discCode.kind === "table" ? "table" : "nameplate";
        // Tall: the same words on three short lines, so none shrinks; screen readers get the whole sentence.
        fillRead("disc", tall ? { head: "Disconnect, at least", big: r.disconnect, src: r.discCode.kind,
          from: `code: ${r.discCode.pct} of ${r.discCode.a}`, how: `the ${whose} current`,
          more: r.disconnectBetter ? `better: ${r.disconnectBetter}` : "horsepower rated" }
          : { head: "Disconnect, at least", big: r.disconnect, src: r.discCode.kind,
            from: `code: ${r.discCode.pct} of the ${r.discCode.a} ${whose}`,
            how: r.disconnectBetter ? `better: ${r.disconnectBetter} (${r.discHow})` : r.discHow, more: "horsepower rated", more2: "" });
      } else {
        fillRead("disc", { head: "Disconnect, at least", big: r.disconnect, src: r.wireFrom === "plate" ? "plate" : "table",
          from: fromLine(r.wireFrom), how: r.discHow, more: r.disconnectBetter ? `${r.disconnectBetter} the better job` : "horsepower rated",
          more2: r.disconnectBetter ? "horsepower rated" : "" });
      }

      if (p.legend) {
        const ds = discSrc(r);
        const tableParts = [r.breakerFrom !== "plate" ? "breaker" : "", r.wireFrom !== "plate" ? "wire" : "", ds !== "plate" ? "disconnect" : ""].filter(Boolean);
        const plateParts = ["overload", r.wireFrom !== "table" ? "wire" : "", ds !== "table" ? "disconnect" : "", r.breakerFrom === "plate" ? "breaker" : ""].filter(Boolean);
        const rows = (xs) => (xs.length ? [`${xs.slice(0, 2).join(", ")}${xs.length > 2 ? "," : ""}`, xs.slice(2).join(", ")] : ["nothing here", ""]);
        const t = rows(tableParts), q = rows(plateParts);
        const join = (xs) => (tall ? [[xs[0], xs[1]].filter(Boolean).join(" "), ""] : xs);
        const tj = join(t), qj = join(q);
        put(p.legend.rows[0].a, `Table ${r.tableA} sizes the`);
        put(p.legend.rows[0].b, tj[0]);
        put(p.legend.rows[0].c, tj[1]);
        put(p.legend.rows[1].a, `Nameplate ${r.plateA} sets the`);
        put(p.legend.rows[1].b, qj[0]);
        put(p.legend.rows[1].c, qj[1]);
      }

      // The wire cut across, to scale against the other sizes when the sheet has its diameter, next to its readout.
      if (p.xsec && r.wire) {
        clear(p.xsec);
        const d = DIA[r.wire.size] || 0.15;
        const rr = 13 + d * 60;
        const b = readBox("wire");
        // Tall: hung from the top of its readout, so a big wire stays clear of the lines under the figure.
        const cx = b.x + b.w - rr - 2, cy = tall ? b.y + rr - 4 : b.y + 22 + F.big * 0.6;
        crossSection(p.xsec, { x: cx, y: cy, r: rr, sys: p.sys, wires: ["a", "b", "c", "egc"], metal: r.wire.metal });
      }
    }

    return (frame) => {
      const i = frame.inputs;
      const key = JSON.stringify([system(i.volts, 3)]);
      if (key !== shape) { p = makeParts(frame); shape = key; placeWires(); }
      const r = read(frame.result);
      drawThreads(r);
      fill(frame, r);
      // A run along the thread whose current changed, to the parts it reaches.
      if (lastRead && animate(frame)) {
        if (lastRead.plateA !== r.plateA || lastRead.overload.at !== r.overload.at) p.pulse.run(p.lines.plate, frame);
        else if (lastRead.tableA !== r.tableA || lastRead.breaker !== r.breaker) p.pulse.run(p.lines.table, frame);
      }
      lastRead = r;
      root.setAttribute("data-state", "sized");
    };
  },
};

// ---------- the home page's thumbnail ----------
// One bold subject and the card's figure, on the kit's shared frame (kit/thumb.js), with no other words.
import * as T from "../kit/thumb.js";

function thumbPicture(root, headline) {
  const t = T.frame(root), d = T.draw(t.art);
  // The motor and the starter that feeds it: a finned frame on its feet, its terminal box and shaft, and the
  // conduit from the starter on the wall.
  d("rect", { x: 26, y: 24, width: 96, height: 128, rx: 3, style: T.ink(3, "#e3eaf3") });
  d("rect", { x: 48, y: 44, width: 52, height: 22, rx: 2, style: T.ink(2.5, "#fff") });
  d("circle", { cx: 74, cy: 104, r: 18, style: T.ink(3, "#fff") });
  d("line", { x1: 74, y1: 104, x2: 74, y2: 88, style: { stroke: "var(--ink)", "stroke-width": 5, "stroke-linecap": "round" } });
  T.pipe(t.art, "M122 120 L180 120 L210 50 L297 50 L297 68", 12);
  T.motorBody(t.art, { x: 316, y: 132, s: 1.12 });
  return (f) => t.figure(`${T.numberIn(T.pick(f.result, "answer.breaker"))} A`, headline(f).state);
}
