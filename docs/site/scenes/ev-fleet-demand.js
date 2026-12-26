// EV 3, a fleet depot's feeder and transformer.
// What to see: the depot at night, every vehicle on its charger, and one bar across the hours parked that
// fills to the hours the night's energy needs, found from the tool's own runs, against the hour they leave; beside
// it, large, the feeder and transformer with and without an energy management setpoint, the copper to scale.
// The decision: which setpoint to put on the drawings, so the smaller feeder and transformer are bought
// and the trucks still roll out charged.
// Every number on this drawing is an input or is read out of the ev-fleet-demand tool's own result.

import {
  svg, group, clear, pick, maybe, numberIn, check, worst, num, label, setLabel, attr, tween, sym, gauge,
  stateShape, stateMark, conductors, STATE_WORDS,
} from "../kit/stage.js";

// Circular mils of the AWG sizes as Chapter 9, Table 8 prints them; kcmil sizes are their own name.
// Used only to draw the copper to scale, never to work anything out.
const CMIL = { "14": 4110, "12": 6530, "10": 10380, "8": 16510, "6": 26240, "4": 41740, "3": 52620, "2": 66360,
  "1": 83690, "1/0": 105600, "2/0": 133100, "3/0": 167800, "4/0": 211600 };

// ---------- reading the tool's answer ----------

function feederOf(text) {
  const m = String(text || "").match(/^([\d,]+ A) device, (?:(\d+) sets of )?(.+?) (copper|aluminum) at (\d+C) \(([\d,.]+ A) minimum\)/);
  if (!m) return null;
  const size = m[3].trim();
  const bare = size.replace(/^#/, "").replace(/ AWG$/i, "");
  const kc = size.match(/^([\d.]+) kcmil$/);
  const cmil = kc ? Number(kc[1]) * 1000 : CMIL[bare] || null;
  return { device: m[1], sets: Number(m[2] || 1), size, metal: m[4], temp: m[5], minimum: m[6], cmil };
}

function transformerOf(text) {
  const m = String(text || "").match(/^([\d,.]+ kVA) of load, so the next standard size, ([\d,.]+ kVA) \((\d+)% loaded\)/);
  if (!m) {
    if (!text) return null;
    const load = (String(text).match(/^[\d,.]+ kVA/) || [""])[0];
    const largest = (String(text).match(/largest size in this pack's list \(([\d,.]+ kVA)\)/) || [])[1] || "";
    return { load, size: "", pct: "", loadV: numberIn(load), sizeV: null, over: Boolean(largest), largest };
  }
  return { load: m[1], size: m[2], pct: `${m[3]}%`, loadV: numberIn(m[1]), sizeV: numberIn(m[2]) };
}

// The energy check's state, and under a code hold the provisional comparison the hold sits on: the drawing
// shows what the arithmetic says, the words say it is held.
function nightOf(result) {
  const c = check(result, "Energy for the night");
  if (!c) return null;
  const detail = String(c.detail);
  let state = c.state;
  if (state === "hold") state = /Short by /.test(detail) ? "fail" : /MARGINAL\./.test(detail) ? "marginal" : /Covers it/.test(detail) ? "pass" : "hold";
  return { state, held: c.state === "hold" };
}

function read(frame) {
  const i = frame.inputs;
  const r = frame.result;
  const a = pick(r, "answer");
  const steps = maybe(r, ["steps"], []);
  const stepOf = (lbl) => steps.find((s) => s.label === lbl) || null;
  const out = {
    managed: Boolean(i.management),
    hours: i.charging_window_hours === undefined || i.charging_window_hours === null || i.charging_window_hours === "" ? null : Number(i.charging_window_hours),
    energy: Number(i.energy_needed_kwh),
    volts: i.volts,
  };
  out.no = { feeder: feederOf(pick(a, ["feeder, no management"])), xf: transformerOf(pick(a, ["transformer, no management"])) };
  out.mg = out.managed ? { feeder: feederOf(maybe(a, ["feeder, managed"], "")), xf: transformerOf(maybe(a, ["transformer, managed"], "")) } : null;
  const ev = pick(a, ["EV load"]);
  out.evFull = (ev.match(/^[\d,.]+ A/) || [""])[0];
  out.evManaged = (ev.match(/, ([\d,.]+ A) managed/) || [])[1] || "";
  const man = i.management || {};
  const given = man.setpoint_amps !== undefined ? "" : man.setpoint_kva !== undefined ? `${num(Number(man.setpoint_kva))} kVA` : man.setpoint_kw !== undefined ? `${num(Number(man.setpoint_kw))} kW` : "";
  out.setpoint = !out.managed ? "" : given ? `${given} (${out.evManaged})` :
    (stepOf("EV load, managed") ? String(stepOf("EV load, managed").substitution).replace(/ as given$/, "") : out.evManaged);
  const need = stepOf("Average power the fleet needs");
  out.need = need ? String(need.result) : "";
  out.needV = need ? numberIn(need.result) : null;
  const take = stepOf("What the chargers can take");
  out.take = take ? String(take.result) : "";
  out.takeV = take ? numberIn(take.result) : null;
  const energy = check(r, "Energy for the night");
  if (energy) {
    const night = nightOf(r);
    out.energy = { state: energy.state, held: night.held,
      detail: String(energy.detail).replace(/^Provisional comparison:\s*/, "").replace(/^MARGINAL\.\s*/, "") };
    // c. a group with no output given: the tool's own sentence, said where the losses are explained
    const unknown = String(energy.detail).match(/[^.]*? gives? no output: the charger maker's efficiency and power factor have to confirm it\./);
    out.unknown = unknown ? unknown[0].trim() : "";
    const settle = String(energy.detail).match(/The charger maker's efficiency and power factor settle it[^.]*\./);
    out.settle = settle ? settle[0] : "";
    out.decision = String(maybe(a, ["code decision"], ""));
    const losses = energy.detail.match(/(?:Covers it: |short of |at the heavy end \(|heavy end, )([\d,.]+ kVA)/);
    out.losses = losses ? losses[1] : "";
    out.lossesV = losses ? numberIn(losses[1]) : null;
  }
  out.xfChecks = (r.checks || []).filter((c) => /^Transformer /.test(c.name));
  out.state = worst((r.checks || []).map((c) => c.state)) || "none";
  const notChecked = String(maybe(a, ["not checked"], ""));
  // The feeder's system, for its conductors' count and colours: single-phase when the tool worked the
  // transformer load as V x I, as it does only for one phase.
  const load = stepOf("Transformer, no management: the load");
  const single = Boolean(load && String(load.formula) === "V x I / 1000");
  const v = Number(i.volts);
  out.wires = single ? ["a", "b"] : ["a", "b", "c"];
  out.sys = single ? (v === 240 || v === 208 ? "240" : "plain") : v === 480 ? "480" : v === 208 ? "208" : "plain";
  out.big = (which, short) => {
    const dev = ((which === "managed" ? out.mg : out.no) || {}).feeder;
    if (!dev) return [];
    const tag = `on the ${dev.device} feeder, ${which === "managed" ? "managed" : "no management"}`;
    const list = [];
    const gf = notChecked.match(new RegExp(`ground-fault protection of equipment ${tag} \\(([\\d.]+)\\)`));
    const ar = notChecked.match(new RegExp(`arc energy reduction ${tag} \\(([\\d.]+)\\)`));
    if (gf) list.push(`${short ? "GFPE" : "ground-fault protection"} (${gf[1]})`);
    if (ar) list.push(`arc energy reduction (${ar[1]})`);
    return list;
  };
  // Each group's kind as the tool read it ("level 1", "level 2" or "dc fast"), from its charger step, one per group in order.
  const kinds = steps.filter((s) => /: the charger$/.test(String(s.label)) && String(s.formula) === "as you gave it")
    .map((s) => (String(s.substitution).match(/^[\d,]+ x (level 1|level 2|dc fast),/) || [])[1] || "");
  out.groups = (i.charger_groups || []).map((g, k) => ({ name: String(g.name || ""), count: Number(g.count) || 0, dc: kinds[k] === "dc fast",
    kind: kinds[k] === "level 1" ? "Level 1" : "Level 2",
    kw: g.output_kw, kva: g.nameplate_input_kva, amps: g.nameplate_input_amps, volts: g.volts }));
  out.chargers = String(maybe(a, ["chargers"], ""));
  out.assumed = (r.warnings || []).some((w) => /A transformer is assumed/.test(w));
  out.limitsNothing = (r.warnings || []).some((w) => /limits nothing/.test(w));
  return out;
}

// The colour note for each system the drawing colours; any other voltage is drawn in plain ink.
const COLOURS = {
  "480": "Common 480Y/277 V colours (brown, orange, yellow): local practice, not an NEC rule.",
  "208": "Common 208Y/120 V colours (black, red, blue): local practice, not an NEC rule.",
  "240": "Common colours for the two ungrounded conductors (black, red): local practice, not an NEC rule.",
  plain: "Conductors in plain ink: no common colours are drawn for this voltage.",
};

// ---------- layout ----------
// Wide: the night owns the top, full width: the yard from above and the night's bar under it. The two
// decisions sit under it side by side: the feeder (wide) and the morning (narrow).
// Tall: the same, one under the other.

const WIDE = {
  w: 1000, h: 930,
  night: { x: 0, y: 0, w: 1000, h: 516 }, yard: { x: 24, y: 84, w: 952, h: 262 },
  time: { x0: 40, x1: 960, y: 410, h: 26 },
  feed: { x: 0, y: 530, w: 612, h: 400 }, morn: { x: 624, y: 530, w: 376, h: 400 },
  font: { head: 20, big: 30, val: 16, note: 15, fine: 14 },
};
// On a 390 px phone the sheet draws at about 0.71: fine and note at 16 read as 11.3 px, values at 19 as 13.4 px.
const TALL = {
  w: 480, h: 1720,
  night: { x: 0, y: 0, w: 480, h: 668 }, yard: { x: 12, y: 86, w: 456, h: 392 },
  time: { x0: 44, x1: 456, y: 540, h: 26 },
  feed: { x: 0, y: 684, w: 480, h: 544 }, morn: { x: 0, y: 1244, w: 480, h: 476 },
  font: { head: 20, big: 28, val: 19, note: 16, fine: 16 },
};
const HOURS = 14;   // the night's bar runs to the hours knob's top

const STYLE = `
.ev3 .panel-frame { fill: #fff; stroke: var(--rule); stroke-width: 1; }
.ev3 .night-sky { fill: var(--ink); }
.ev3 .t-night { fill: #fff; font-weight: 600; }
.ev3 .t-night-2 { fill: color-mix(in srgb, #fff 72%, var(--ink)); }
.ev3 .t-night-amber { fill: var(--amber); font-weight: 600; }
.ev3 .t-night-fail { fill: color-mix(in srgb, var(--fail) 55%, #fff); font-weight: 600; }
.ev3 .col-rule { stroke: var(--rule); stroke-width: 1.2; }
.ev3 .xs-ins { stroke: var(--ink); stroke-width: 0.8; }
.ev3 .sys-480 .xs-ins.w-a { fill: var(--p480-a); }
.ev3 .sys-480 .xs-ins.w-b { fill: var(--p480-b); }
.ev3 .sys-480 .xs-ins.w-c { fill: var(--p480-c); }
.ev3 .xs-core { fill: var(--copper); }
.ev3 .xs-core.al { fill: var(--alum); }
.ev3 .set-ring { fill: none; stroke: var(--ink-2); stroke-width: 1; stroke-dasharray: 3 3; }
.ev3 .stall-line { stroke: color-mix(in srgb, var(--alum) 40%, var(--ink)); stroke-width: 1.2; }
.ev3 .veh-body { fill: color-mix(in srgb, #fff 80%, var(--ink)); stroke: color-mix(in srgb, #fff 35%, var(--ink)); stroke-width: 1; }
.ev3 .veh-glass { fill: color-mix(in srgb, var(--ink) 85%, #000); }
.ev3 .veh-roof { fill: color-mix(in srgb, #fff 92%, var(--ink)); stroke: color-mix(in srgb, #fff 55%, var(--ink)); stroke-width: 0.8; }
.ev3 .veh-pod { fill: color-mix(in srgb, #fff 72%, var(--ink)); stroke: color-mix(in srgb, #fff 55%, var(--ink)); stroke-width: 0.6; }
.ev3 .veh-mirror { stroke: color-mix(in srgb, #fff 40%, var(--ink)); stroke-width: 1.4; stroke-linecap: round; }
.ev3 .port { fill: #fff; stroke: var(--amber); stroke-width: 1.4; }
.ev3 .port-glow { fill: var(--amber); opacity: 0.45; }
.ev3 .dispenser { fill: color-mix(in srgb, var(--alum) 60%, var(--ink)); stroke: #fff; stroke-width: 1.2; }
.ev3 .ped { fill: var(--amber); stroke: var(--ink); stroke-width: 1; }
.ev3 .cable { stroke: var(--amber); stroke-width: 2.2; fill: none; stroke-linecap: round; }
.ev3 .drop { stroke: color-mix(in srgb, var(--alum) 70%, var(--ink)); stroke-width: 1.4; }
.ev3 .island { fill: color-mix(in srgb, var(--alum) 25%, var(--ink)); stroke: color-mix(in srgb, var(--alum) 60%, var(--ink)); stroke-width: 1; }
.ev3 .ems { fill: var(--ink); stroke: #fff; stroke-width: 2; }
.ev3 .assumed { fill: none; stroke: color-mix(in srgb, #fff 70%, var(--ink)); stroke-width: 1.4; stroke-dasharray: 4 3; }
.ev3 .bar-night { fill: color-mix(in srgb, var(--alum) 22%, var(--ink)); }
.ev3 .bar-parked { fill: color-mix(in srgb, var(--alum) 42%, var(--ink)); }
.ev3 .bar-fill { fill: var(--amber); }
.ev3 .bar-short { fill: none; stroke: color-mix(in srgb, var(--fail) 60%, #fff); stroke-width: 2; stroke-dasharray: 5 3; }
.ev3 .bar-tick { stroke: color-mix(in srgb, #fff 60%, var(--ink)); stroke-width: 1.2; }
.ev3 .leave { stroke: #fff; stroke-width: 2; stroke-dasharray: 6 4; }
.ev3 .full-mark { fill: #fff; stroke: var(--ink); stroke-width: 1.5; }
.ev3 .take-bar { fill: var(--amber); stroke: #a86d00; stroke-width: 1.2; }
.ev3 .need-bar { fill: color-mix(in srgb, var(--ink-2) 55%, #fff); stroke: var(--ink-2); stroke-width: 1.2; }
.ev3 .loss-bar { stroke: var(--ink-2); stroke-width: 1.2; }
.ev3 .t-ev { fill: #7a4a00; font-weight: 600; }
.ev3 .t-flag { fill: var(--hold); font-weight: 600; }
.stage-thumb .ev3 .fine-only { display: none; }
`;

// ---------- drawing pieces ----------

let STAGES = 0;   // each built stage gets its own gradient ids

// The insulation drawn one thickness, in proportion to the drawing's copper scale.
const INS = 244;
const RING = 2.05;   // a set's ring, in conductor radii: the three conductors of one set sit inside it
const insOf = (scale) => Math.max(1.2, INS * scale);

// Words broken into lines of about `width` at `size`, for placing in clear space.
function wrap(text, width, size) {
  const most = Math.max(8, Math.floor(width / (size * 0.53)));
  const out = [];
  let line = "";
  for (const w of String(text).split(/\s+/)) {
    if (line && (line + " " + w).length > most) { out.push(line); line = w; } else line = line ? `${line} ${w}` : w;
  }
  if (line) out.push(line);
  return out;
}

// The first hour from which every one of the tool's runs is `ok`, or null: from the sweep's real points.
function fromHour(points, ok) {
  let at = null;
  for (let n = points.length - 1; n >= 0; n--) { if (ok(points[n].state)) at = points[n].x; else break; }
  return at;
}

// A generic vehicle seen from above, cab toward `nose` ("up" or "down"). A bus (`long`): flat front with the
// windscreen across it, mirrors forward, roof pods in a row and a rear window. A van: a short hood, the
// windscreen behind it, the roof panel and mirrors at the doors. No maker's shapes or badges.
function vehicle(parent, { x, y, w, h, nose = "up", long = false }) {
  const g = group(parent, { class: "veh" });
  const up = nose === "up";
  const at = (f) => (up ? y + h * f : y + h - h * f);          // a point f of the way back from the nose
  const band = (f0, f1) => ({ y: Math.min(at(f0), at(f1)), height: Math.abs(at(f1) - at(f0)) });
  if (long) {
    g.append(svg("rect", { x, y, width: w, height: h, rx: Math.min(w * 0.16, 3), class: "veh-body" }));
    g.append(svg("rect", { x: x + w * 0.08, ...band(0.012, 0.06), width: w * 0.84, rx: 1, class: "veh-glass" }));
    g.append(svg("rect", { x: x + w * 0.14, ...band(0.08, 0.95), width: w * 0.72, rx: 1.5, class: "veh-roof" }));
    for (const f of [0.18, 0.4, 0.62]) g.append(svg("rect", { x: x + w * 0.24, ...band(f, f + 0.13), width: w * 0.52, rx: 1, class: "veh-pod" }));
    g.append(svg("rect", { x: x + w * 0.2, ...band(0.965, 0.988), width: w * 0.6, class: "veh-glass" }));
    const my = at(0.03);
    g.append(svg("line", { x1: x - w * 0.14, y1: my, x2: x, y2: my, class: "veh-mirror" }));
    g.append(svg("line", { x1: x + w, y1: my, x2: x + w * 1.14, y2: my, class: "veh-mirror" }));
  } else {
    g.append(svg("rect", { x, y, width: w, height: h, rx: Math.min(w * 0.3, 4), class: "veh-body" }));
    const hood = band(0.03, 0.17);
    g.append(svg("line", { x1: x + w * 0.12, y1: up ? hood.y + hood.height : hood.y, x2: x + w * 0.88, y2: up ? hood.y + hood.height : hood.y, class: "veh-mirror" }));
    const g0 = at(0.19), g1 = at(0.3);
    g.append(svg("polygon", { points: `${x + w * 0.1},${g0} ${x + w * 0.9},${g0} ${x + w * 0.82},${g1} ${x + w * 0.18},${g1}`, class: "veh-glass" }));
    g.append(svg("rect", { x: x + w * 0.16, ...band(0.33, 0.95), width: w * 0.68, rx: 1.2, class: "veh-roof" }));
    const my = at(0.27);
    g.append(svg("line", { x1: x - w * 0.16, y1: my, x2: x, y2: my, class: "veh-mirror" }));
    g.append(svg("line", { x1: x + w, y1: my, x2: x + w * 1.16, y2: my, class: "veh-mirror" }));
  }
  return g;
}

// The lit charge port where the cable meets the vehicle.
function port(parent, cx, cy, s) {
  parent.append(svg("circle", { cx, cy, r: s * 2.6, class: "port-glow" }));
  parent.append(svg("circle", { cx, cy, r: s, class: "port" }));
}

// One set of ungrounded conductors touching, A, B and C (A and B on a single-phase feeder), copper drawn to
// scale by its circular mils, in the system's colours (kit's sys-* classes).
function triplex(parent, { cx, cy, core, ins, metal, sys = "480", wires = ["a", "b", "c"] }) {
  const g = group(parent, { class: `triplex sys-${sys}` });
  const r = core + ins;
  const pts = wires.length === 2 ? [[-r, 0], [r, 0]] : [[0, -r * 0.62], [-r * 0.98, r * 0.55], [r * 0.98, r * 0.55]];
  wires.forEach((w, n) => {
    const [dx, dy] = pts[n];
    g.append(svg("circle", { cx: cx + dx, cy: cy + dy, r, class: `xs-ins w-${w}` }));
    g.append(svg("circle", { cx: cx + dx, cy: cy + dy, r: core, class: `xs-core ${metal === "aluminum" ? "al" : ""}`.trim() }));
  });
  return { node: g, span: r * 3.96, height: r * 2.2 };
}

export default {
  tool: "ev-fleet-demand",
  question: "What feeder does the depot need, and is everyone charged by morning?",
  size: [WIDE.w, WIDE.h],
  tall: [TALL.w, TALL.h],
  thumbView: T.THUMB.view,
  knobs: [
    { path: "management.setpoint_amps", label: "Energy management setpoint", short: "Setpoint", unit: "A", min: 100, max: 1100, step: 10 },
    { path: "charging_window_hours", label: "Hours parked on the chargers", short: "Hours", unit: "h", min: 1, max: 24, step: 0.25 },
    { path: "energy_needed_kwh", label: "Energy the fleet needs each night", short: "Energy", unit: "kWh", min: 500, max: 8000, step: 50 },
    { path: "charger_groups.0.count", label: "DC fast chargers", short: "DC fast", unit: "", min: 1, max: 8, step: 1 },
  ],
  sweep: {
    path: "charging_window_hours", label: "Hours on the chargers", unit: "h", min: 2, max: 14, step: 0.25,
    y: (frame) => read(frame).needV,
    yLabel: "Average power the fleet needs", yUnit: "kW",
    state: (frame) => { const d = read(frame); return d.energy ? d.energy.state : "none"; },
  },

  headline(frame) {
    const d = read(frame);
    const side = d.managed && d.mg && d.mg.feeder ? d.mg : d.no;
    const f = side.feeder, x = side.xf;
    const parts = [];
    if (d.managed && d.mg && d.mg.feeder) {
      const big = (xf) => (xf && xf.size ? ` and ${xf.size}` : xf && xf.over ? `, and ${xf.load}, over the largest transformer listed` : "");
      parts.push(`feeder${x && x.size ? ` and a ${x.size} transformer` : x && x.over ? `, and ${x.load}, over the largest transformer listed,` : ""} at the ${d.setpoint} setpoint; with no management ${d.no.feeder ? d.no.feeder.device : "?"}${big(d.no.xf)}.`);
    } else parts.push(`feeder${x && x.size ? ` and a ${x.size} transformer` : x && x.over ? `, and ${x.load}, over the largest transformer listed,` : ""} every charger in full: no energy management system.`);
    if (d.energy) {
      const lead = d.energy.held ? "On hold, the code decision open; provisionally:" : d.energy.state === "pass" ? "Enough for the night:" : d.energy.state === "fail" ? "Not enough for the night:" : "The night is tight:";
      parts.push(`${lead} ${d.energy.detail.split(/(?<=\.)\s+/)[0]}`);
    }
    for (const c of d.xfChecks) if (c.state !== "pass") parts.push(`${c.name}: ${c.detail}`);
    return { value: f ? f.device.replace(/ A$/, "") : "", unit: "A", says: parts.join(" "), state: d.state };
  },

  caption(frame) {
    const d = read(frame);
    return "The night's bar fills to the hours the energy needs at the setpoint: the first hour from which every one of the tool's runs passes. " +
      "The tool works from average power, the kWh over the hours, as if every vehicle is plugged in the whole time and charges evenly with no taper near full. " +
      "Solid: the hours the energy needs with no losses. Light: the further hours the chargers' losses need at the tool's own figure. " +
      `Copper to scale by its circular mils, ${d.wires.length === 2 ? "ungrounded" : "phase"} conductors only, one insulation thickness. Vehicles are generic and to one scale. ` +
      `${COLOURS[d.sys]}${d.assumed ? " The Level 2 chargers sit behind a transformer the tool assumes and does not check (dashed)." : ""}` +
      (frame.layout === "tall" && (d.big("no management", true).length || d.big("managed", true).length) ? " GFPE: ground-fault protection of equipment. AER: arc energy reduction." : "");
  },

  describe(frame) {
    const d = read(frame);
    const side = (s, what) => (s && s.feeder ? `${what}: ${s.feeder.device} feeder, ${s.feeder.sets > 1 ? `${s.feeder.sets} sets of ` : ""}${s.feeder.size} ${s.feeder.metal} (${s.feeder.minimum} minimum)${!s.xf ? "" : s.xf.over ? `, ${s.xf.load} of load, over the list's largest transformer, ${s.xf.largest}`
      : `, ${s.xf.load} of load on a ${s.xf.size} transformer${s.xf.pct ? `, ${s.xf.pct} loaded` : ""}`}.` : "");
    const parts = [d.chargers ? `Chargers: ${d.chargers}.` : "", side(d.no, "No management"), d.mg ? side(d.mg, `Managed at ${d.setpoint}`) : ""];
    if (d.energy) parts.push(`Energy for the night, ${STATE_WORDS[d.energy.state] || d.energy.state}: ${d.energy.detail}`);
    return parts.filter(Boolean).join(" ");
  },

  textFloor: true,
  build(stage) {
    if (stage.thumb) return thumbPicture(stage.root, (f) => this.headline(f));
    const tall = stage.layout === "tall";
    const L = tall ? TALL : WIDE;
    const F = L.font;
    const thumb = stage.thumb;
    const root = stage.root;
    root.setAttribute("class", "stage-root ev3");
    root.append(svg("style", { text: STYLE }));
    const laneDown = `ev3-lane-down-${++STAGES}`, laneUp = `ev3-lane-up-${STAGES}`;
    const defs = svg("defs", {});
    for (const [id, y1, y2] of [[laneDown, 0, 1], [laneUp, 1, 0]]) {
      const grad = svg("linearGradient", { id, x1: 0, y1, x2: 0, y2 });
      grad.append(svg("stop", { offset: 0, style: "stop-color: var(--amber); stop-opacity: 0.34" }));
      grad.append(svg("stop", { offset: 0.55, style: "stop-color: var(--amber); stop-opacity: 0.12" }));
      grad.append(svg("stop", { offset: 1, style: "stop-color: var(--amber); stop-opacity: 0.03" }));
      defs.append(grad);
    }
    root.append(defs);
    const words = (parent, text, o) => (thumb && !o.keep ? null : label(parent, text, o));
    const put = (node, text, max) => { if (node) setLabel(node, text, max); };

    // ===== the night =====
    const N = L.night, Y = L.yard, T = L.time;
    const nightLayer = group(root, { class: "ev3-night" });
    nightLayer.append(svg("rect", { x: N.x, y: N.y, width: N.w, height: N.h, class: "night-sky" }));
    const nightHead = words(nightLayer, "", { x: N.x + (tall ? 16 : 24), y: N.y + 34, size: F.head, cls: "t-night", max: N.w - 40, keep: true });
    const nightSub = words(nightLayer, "", { x: N.x + (tall ? 16 : 24), y: N.y + 58, size: F.note, cls: "t-night-2", max: N.w - 40 });
    const yardBits = group(nightLayer, {});
    const yardWords = group(nightLayer, {});

    // The night's bar: the hours parked, filled to the hour the fleet is full.
    const timeLayer = group(nightLayer, {});
    const hx = (h) => T.x0 + (Math.max(0, Math.min(HOURS, h)) / HOURS) * (T.x1 - T.x0);
    timeLayer.append(svg("rect", { x: T.x0, y: T.y, width: T.x1 - T.x0, height: T.h, class: "bar-night" }));
    const parked = svg("rect", { y: T.y, height: T.h, x: T.x0, width: 0, class: "bar-parked" });
    const fill = svg("rect", { y: T.y, height: T.h, x: T.x0, width: 0, class: "bar-fill" });
    const fillLight = svg("rect", { y: T.y, height: T.h, width: 0, fill: "url(#hatch-hold)", class: "bar-fill-light" });
    const fillLight2 = svg("rect", { y: T.y, height: T.h, width: 0, class: "bar-fill", opacity: 0.45 });
    const short = svg("rect", { y: T.y + 1, height: T.h - 2, width: 0, class: "bar-short" });
    const leave = svg("line", { y1: T.y - 26, y2: T.y + T.h + 6, class: "leave" });
    const fullMark = svg("circle", { cy: T.y + T.h / 2, r: 5, class: "full-mark" });
    timeLayer.append(parked, fill, fillLight2, fillLight, short, leave, fullMark);
    if (!thumb) {
      for (let h = 0; h <= HOURS; h += 2) {
        timeLayer.append(svg("line", { x1: hx(h), y1: T.y + T.h, x2: hx(h), y2: T.y + T.h + 5, class: "bar-tick" }));
        label(timeLayer, h === 0 ? "0 h" : String(h), { x: hx(h), y: T.y + T.h + 22, size: F.fine, anchor: "middle", cls: "t-night-2" });
      }
    }
    const leaveWords = words(timeLayer, "", { y: T.y - 12, size: F.val, cls: "t-night" });
    const fullWords = words(timeLayer, "", { y: T.y - 12, size: F.val, cls: "t-night-amber" });
    const statusWords = words(timeLayer, "", { x: T.x0, y: T.y + T.h + 50, size: F.val, cls: "t-night", max: T.x1 - T.x0 });
    // The phone's status runs to a second line rather than shrinking.
    const statusWords2 = tall ? words(timeLayer, "", { x: T.x0, y: T.y + T.h + 50 + F.val + 5, size: F.val, cls: "t-night", max: T.x1 - T.x0 }) : null;

    // ===== does the feeder carry it =====
    const G = L.feed;
    const gearLayer = group(root, { class: "ev3-gear" });
    gearLayer.append(svg("rect", { x: G.x, y: G.y, width: G.w, height: G.h, class: "panel-frame" }));
    words(gearLayer, "Does the feeder carry it?", { x: G.x + 16, y: G.y + 30, size: F.head, cls: "t-name", max: G.w - 32, keep: true });
    const colW = (G.w - 24) / 2;
    gearLayer.append(svg("line", { x1: G.x + 12 + colW, y1: G.y + 46, x2: G.x + 12 + colW, y2: G.y + G.h - 12, class: "col-rule" }));
    const copperTop = G.y + 214, copperBottom = G.y + G.h - (tall ? 124 : 92);
    const sides = [0, 1].map((k) => {
      const x0 = G.x + 12 + k * colW, cx = x0 + colW / 2;
      const g = group(gearLayer, {});
      const o = { x0, cx, g };
      o.title = words(g, "", { x: x0 + 8, y: G.y + 62, size: F.val, cls: "t-val", max: colW - 16, keep: true });
      const xfY = G.y + 108;
      o.xf = sym.transformer(g, { x: x0 + 28, y: xfY, s: 0.8, primary: null, secondary: null });
      o.xfSize = words(g, "", { x: x0 + 58, y: xfY + 2, size: F.big, cls: "t-big", max: colW - 66, keep: true });
      o.xfLoad = words(g, "", { x: x0 + 58, y: xfY + 22, size: F.fine, cls: "t-note", max: colW - 66 });
      o.gauge = gauge(g, { x: x0 + 58, y: xfY + 30, w: colW - 72, h: 9 });
      const brY = G.y + 180;
      o.br = sym.breaker(g, { x: x0 + 28, y: brY, s: 0.85 });
      g.append(svg("line", { x1: x0 + 28, y1: xfY + 37, x2: x0 + 28, y2: brY - 22, class: "ol" }));
      o.dev = words(g, "", { x: x0 + 58, y: brY + 4, size: F.big, cls: "t-big", max: colW - 66, keep: true });
      o.devMin = words(g, "", { x: x0 + 58, y: brY + 24, size: F.fine, cls: "t-note", max: colW - 66 });
      o.wires = group(g, {});
      o.setNums = group(g, {});
      o.wireWords = words(g, "", { x: x0 + 8, y: copperBottom + 26, size: F.val, cls: "t-val", max: colW - 16 });
      // The phone gives the metal its own line, so the size and sets keep their full size.
      o.metal = tall ? words(g, "", { x: x0 + 8, y: copperBottom + 48, size: F.note, cls: "t-note", max: colW - 16 }) : null;
      const flagY = copperBottom + (tall ? 70 : 48);
      o.flags = [0, 1].map((n) => words(g, "", { x: x0 + 8, y: flagY + n * (F.fine + 5), size: F.fine, cls: "t-flag", max: colW - 16 }));
      return o;
    });

    // ===== is everyone charged by morning =====
    const M = L.morn;
    const mornLayer = group(root, { class: "ev3-morning" });
    mornLayer.append(svg("rect", { x: M.x, y: M.y, width: M.w, height: M.h, class: "panel-frame" }));
    words(mornLayer, "Is everyone charged by morning?", { x: M.x + 16, y: M.y + 30, size: F.head, cls: "t-name", max: M.w - 32, keep: true });
    const mornMark = group(mornLayer, {});
    const mornLine = words(mornLayer, "", { x: M.x + 16, y: M.y + 100, size: F.val, cls: "t-val", max: M.w - 32 });
    // The phone wraps the verdict to a second line, everything under it one line lower.
    const mo = tall ? F.val + 6 : 0;
    const mornLine2 = tall ? words(mornLayer, "", { x: M.x + 16, y: M.y + 100 + mo, size: F.val, cls: "t-val", max: M.w - 32 }) : null;
    const bx0 = M.x + 16, bx1 = M.x + M.w - 16;
    const takeBar = svg("rect", { x: bx0, y: M.y + 140 + mo, height: 24, width: 0, class: "take-bar" });
    const needBar = svg("rect", { x: bx0, y: M.y + 206 + mo, height: 24, width: 0, class: "need-bar" });
    const lossBar = svg("rect", { y: M.y + 206 + mo, height: 24, width: 0, fill: "url(#hatch-hold)", class: "loss-bar" });
    mornLayer.append(takeBar, needBar, lossBar);
    const takeWords = words(mornLayer, "", { x: bx0, y: M.y + 132 + mo, size: F.val, cls: "t-ev", max: bx1 - bx0 });
    const needWords = words(mornLayer, "", { x: bx0, y: M.y + 198 + mo, size: F.val, cls: "t-val", max: bx1 - bx0 });
    const why = Array.from({ length: tall ? 8 : 6 }, (_, n) => words(mornLayer, "", { x: bx0, y: M.y + 262 + mo + n * (F.note + 6), size: F.note, cls: "t-note", max: bx1 - bx0 }));

    function drawSide(o, s, frame, scale, which, d) {
      if (!s || !s.feeder) { o.g.setAttribute("visibility", "hidden"); return; }
      o.g.setAttribute("visibility", "visible");
      // The phone's title keeps the setpoint as given; its amps in brackets are on the night's line above.
      const sp = tall && `Managed at ${d.setpoint}`.length * F.val * 0.53 > colW - 16 ? d.setpoint.replace(/\s*\(.*\)$/, "") : d.setpoint;
      put(o.title, which === "managed" ? `Managed at ${sp}` : "No management");
      put(o.xfSize, s.xf && s.xf.size ? s.xf.size : s.xf && s.xf.over ? "No size listed" : s.xf ? s.xf.load : "");
      put(o.xfLoad, !s.xf ? "" : s.xf.over ? (tall ? `${s.xf.load} load` : `${s.xf.load} of load, over the list's largest, ${s.xf.largest}`)
        : tall ? `${s.xf.load} load` : `${s.xf.load} of load${s.xf.pct ? `, ${s.xf.pct} loaded` : ""}`);
      // The gauge only against a size the tool picked; with none in the list it is not drawn.
      o.gauge.node.setAttribute("visibility", s.xf && s.xf.sizeV ? "visible" : "hidden");
      if (s.xf && s.xf.sizeV) o.gauge.update({ value: s.xf.loadV, limit: s.xf.sizeV, scale: s.xf.sizeV, state: "none" }, frame);
      put(o.dev, `${s.feeder.device}`);
      put(o.devMin, tall ? `${s.feeder.minimum} minimum` : `feeder device, ${s.feeder.minimum} minimum`);
      const setsOf = `${s.feeder.sets > 1 ? `${s.feeder.sets} sets of ` : "One set of "}${s.feeder.size}`;
      put(o.wireWords, tall ? setsOf : `${setsOf} ${s.feeder.metal}`);
      put(o.metal, `${s.feeder.metal} at ${s.feeder.temp}`);
      const flags = d.big(which, true);
      if (tall) {
        // Tags on the phone, named in the caption.
        const tags = flags.map((t) => `Check ${t.replace(/^arc energy reduction/, "AER")}`);
        o.flags.forEach((n, k) => put(n, tags[k] || ""));
      } else o.flags.forEach((n, k) => put(n, k === 0 && flags.length ? `Not checked: ${flags[0]}` : k === 1 && flags.length > 1 ? `or ${flags.slice(1).join(", ")}` : ""));
      // The copper, every set numbered under it, at the one scale both sides share.
      clear(o.wires); clear(o.setNums);
      const lay = copperLayout(s.feeder);
      const r = (Math.sqrt(s.feeder.cmil || 26240) + INS) * scale;
      const core = Math.sqrt(s.feeder.cmil || 26240) * scale, ins = r - core;
      // Sets sit at least a label apart, so "set 10" never runs into "set 11" when the copper is drawn small.
      const R = r * RING, span = Math.max(2 * R + 14, thumb ? 0 : F.fine * 3.6 + 8), hgt = 2 * R + F.fine + 10;
      const top = copperTop + Math.max(0, (copperBottom - copperTop - lay.rows * hgt) / 2);
      for (let n = 0; n < s.feeder.sets; n++) {
        const row = Math.floor(n / lay.across), col = n % lay.across;
        const inRow = Math.min(lay.across, s.feeder.sets - row * lay.across);
        const cx = o.cx - ((inRow - 1) * span) / 2 + col * span;
        const cy = top + R + row * hgt;
        const one = group(o.wires, { "data-keep-clear": `copper set ${n + 1}` });
        one.append(svg("circle", { cx, cy, r: R, class: "set-ring" }));
        triplex(one, { cx, cy, core, ins, metal: s.feeder.metal, sys: d.sys, wires: d.wires });
        if (!thumb && s.feeder.sets > 1) label(o.setNums, `set ${n + 1}`, { x: cx, y: cy + R + F.fine + 3, size: F.fine, anchor: "middle", cls: "t-note" });
      }
    }

    // Sets per row and rows, for a side's copper.
    function copperLayout(f) {
      const across = Math.max(1, Math.min(f.sets, tall || f.sets === 4 ? 2 : 3));
      return { across, rows: Math.ceil(f.sets / across) };
    }

    function drawNight(frame, d) {
      const given = d.hours !== null && Number.isFinite(d.hours) && Boolean(d.energy);
      const h = given ? d.hours : 0;
      const many = num(d.groups.reduce((t, g) => t + g.count, 0));
      const lead = tall ? "At night" : "The depot at night";
      put(nightHead, given ? `${lead}: ${many} vehicles on chargers for ${num(h, { digits: 2 })} h` : `${lead}: ${many} vehicles on chargers`);
      timeLayer.setAttribute("visibility", given ? "visible" : "hidden");
      // A setpoint at or over every charger in full holds nothing back (the tool's warning): said so.
      put(nightSub, d.managed && d.limitsNothing ? (tall ? `Setpoint ${d.setpoint} limits nothing` : `The ${d.setpoint} setpoint limits nothing: every charger at its full input`)
        : d.managed ? (tall ? `Energy management holds the feeder to ${d.setpoint}` : `An energy management system holds the feeder to ${d.setpoint} and shares it out`)
        : (tall ? "No management: every charger in full" : "No energy management: every charger at its full input"));
      attr(parked, { width: Math.max(0, hx(h) - T.x0) });
      attr(leave, { x1: hx(h), x2: hx(h) });
      const sw = frame.sweep;
      const ready = given && Boolean(sw && sw.path === "charging_window_hours" && sw.done);
      const pts = ready ? sw.points.filter((q) => q.result && q.result.ok && Number.isFinite(q.x))
        .map((q) => ({ x: q.x, state: (nightOf(q.result) || { state: "none" }).state })).sort((a, b) => a.x - b.x) : [];
      const tFull = pts.length ? fromHour(pts, (st) => st === "pass") : null;
      const tIn = pts.length ? fromHour(pts, (st) => st !== "fail") : null;
      const end = (t) => (t === null ? HOURS : t);
      const solidTo = ready && tIn !== null ? Math.min(end(tIn), h) : 0;
      const lightTo = ready && tIn !== null ? Math.min(end(tFull), h) : 0;
      tween(fill, { width: Math.max(0, hx(solidTo) - T.x0) }, frame);
      attr(fillLight, { x: hx(solidTo), width: Math.max(0, hx(lightTo) - hx(solidTo)) });
      attr(fillLight2, { x: hx(solidTo), width: Math.max(0, hx(lightTo) - hx(solidTo)) });
      const needTo = end(tFull);
      const isShort = ready && needTo > h + 1e-9;
      attr(short, { x: hx(h), width: isShort ? Math.max(0, hx(needTo) - hx(h)) : 0, visibility: isShort ? "visible" : "hidden" });
      const showFull = ready && tFull !== null;
      attr(fullMark, { cx: hx(tFull || 0), visibility: showFull ? "visible" : "hidden" });

      // Words in clear space: the hour they leave over its line, the hour they are full over its mark.
      const wW = (t) => String(t).length * F.val * 0.56;
      const leaveText = `Leave at ${num(h, { digits: 2 })} h`;
      const fullText = showFull ? `Needs about ${num(tFull, { digits: 2 })} h` : "";
      const lx = hx(h), fx = hx(tFull || 0);
      if (leaveWords) {
        const right = lx + 8 + wW(leaveText) <= T.x1 && !(showFull && tFull > h);
        attr(leaveWords, { x: right ? lx + 8 : lx - 8, "text-anchor": right ? "start" : "end" });
        setLabel(leaveWords, leaveText);
        if (fullWords) {
          // The full words go on the side of their mark away from the leave words.
          const leaveL = right ? lx + 8 : lx - 8 - wW(leaveText), leaveR = right ? lx + 8 + wW(leaveText) : lx - 8;
          let fxAt = fx - 8, anchor = "end";
          if (fx - 8 - wW(fullText) < T.x0 - 60 || (fx - 8 > leaveL - 12 && fx - 8 - wW(fullText) < leaveR + 12)) { fxAt = fx + 8; anchor = "start"; }
          const l0 = anchor === "end" ? fxAt - wW(fullText) : fxAt, l1 = anchor === "end" ? fxAt : fxAt + wW(fullText);
          const clash = (l0 < leaveR + 12 && l1 > leaveL - 12) || l1 > T.x1;
          // On a clash, or past the scale's end, a row higher, clear of the leave line's top.
          attr(fullWords, { x: clash ? fx - 8 : fxAt, y: clash ? T.y - 36 : T.y - 12, "text-anchor": clash ? "end" : anchor });
          setLabel(fullWords, fullText);
        }
      }
      if (statusWords && !given) { setLabel(statusWords, ""); if (statusWords2) setLabel(statusWords2, ""); }
      else if (statusWords) {
        let st = "";
        if (!ready) st = tall ? "Working the night out" : "Working the night out from the tool's runs";
        else if (tIn === null) st = tall ? `Needs over ${HOURS} h: raise the setpoint or add capacity` : `Needs more than ${HOURS} h: raise the setpoint or add capacity`;
        else if (tFull !== null && tFull <= h) st = h - tFull < 0.125 ? "No time to spare" : `${num(h - tFull, { digits: 2 })} h to spare`;
        else if (tIn <= h) st = tall ? "Enough only if losses are under the tool's figure" : `Enough only if the chargers lose less than the tool allows for`;
        else st = tall ? `Too short: needs about ${num(tIn, { digits: 2 })} h even with no losses` : `The night is too short: even with no losses it needs about ${num(tIn, { digits: 2 })} h`;
        if (d.energy.held) st = tall ? `On hold: ${st.charAt(0).toLowerCase()}${st.slice(1)}` : `On hold, provisional: ${st.charAt(0).toLowerCase()}${st.slice(1)}`;
        const cls = ready && (tIn === null || tIn > h) ? "t-night-fail" : "t-night";
        attr(statusWords, { class: cls });
        if (statusWords2) {
          const lines = wrap(st, T.x1 - T.x0, F.val);
          attr(statusWords2, { class: cls });
          setLabel(statusWords, lines[0] || "");
          setLabel(statusWords2, lines.slice(1).join(" "));
        } else setLabel(statusWords, st);
      }
    }

    function drawMorning(frame, d) {
      clear(mornMark);
      if (!d.energy) {
        // No energy check asked for: nothing of an earlier night left standing.
        for (const bar of [takeBar, needBar, lossBar]) attr(bar, { width: 0 });
        for (const n of [mornLine, mornLine2, takeWords, needWords]) put(n, "");
        const lines = wrap("No energy check: give the kWh the fleet needs each night and the hours it sits on the chargers.", bx1 - bx0, F.note);
        why.forEach((n, k) => put(n, lines[k] || ""));
        return;
      }
      stateMark(mornMark, d.energy.state, { x: M.x + 30, y: M.y + 66, size: 26 });
      const verdict = d.energy.detail.split(/(?<=\.)\s+/)[0];
      if (mornLine2) {
        const vl = wrap(verdict, M.w - 32, F.val);
        put(mornLine, vl[0] || "");
        put(mornLine2, vl.slice(1).join(" "));
      } else put(mornLine, verdict);
      const heavyV = d.lossesV || null;
      const top = Math.max(d.takeV || 0, d.needV || 0, heavyV || 0, 1) * 1.08;
      const px = (v) => ((Math.max(0, v) / top) * (bx1 - bx0));
      tween(takeBar, { width: px(d.takeV || 0) }, frame);
      tween(needBar, { width: px(d.needV || 0) }, frame);
      attr(lossBar, { x: bx0 + px(d.needV || 0), width: heavyV ? Math.max(0, px(heavyV) - px(d.needV || 0)) : 0 });
      put(takeWords, `Chargers can take ${d.take}`);
      put(needWords, `Fleet needs ${d.need}${d.losses ? `, ${d.losses} with losses` : ""}`);
      const text = (d.energy.held ? `${d.decision || "On hold."} ` : "") + `Chargers draw kVA; the vehicles take kW.` +
        (d.losses ? ` The tool wants ${d.losses} for the ${d.need}, room for the chargers' losses.` : "") +
        (d.settle ? ` ${d.settle}` : "") + (d.unknown ? ` ${d.unknown}` : "");
      const lines = wrap(text, bx1 - bx0, F.note);
      if (lines.length > why.length) lines[why.length - 1] = lines.slice(why.length - 1).join(" ");
      why.forEach((n, k) => put(n, lines[k] || ""));
    }

    function drawYard(frame, d) {
      clear(yardBits); clear(yardWords);
      const dc = d.groups.filter((g) => g.dc);
      const l2 = d.groups.filter((g) => !g.dc);
      const nDc = dc.reduce((t, g) => t + g.count, 0);
      const nL2 = l2.reduce((t, g) => t + g.count, 0);
      const dcShown = Math.min(nDc, 12), l2Shown = Math.min(nL2, 60);
      const vanCols = Math.ceil(l2Shown / 2);
      // One scale for the whole yard, in feet: a bus lane 13 wide with a 40 foot vehicle, a van stall 10 by 19.
      let u;
      if (!tall) u = Math.min(4.6, (Y.w - 190) / Math.max(1, dcShown * 13 + vanCols * 10 + 16), (Y.h - 40) / 54);
      else u = Math.min(3.6, (Y.w - 70) / Math.max(1, Math.max(dcShown * 13, vanCols * 10 + 10)), (Y.h - 40) / 104);
      const lane = 13 * u, busL = 40 * u, busW = 8.5 * u, stall = 10 * u, vanL = 19 * u, vanW = 6.8 * u, island = 4 * u;
      const runY = Y.y + 8;
      const top = runY + 22;
      const runX0 = Y.x + (tall ? 64 : 150);
      const runX1 = Y.x + Y.w - 6;
      conductors(yardBits, [[runX0, runY], [runX1, runY]], { sys: d.sys, wires: d.wires, gap: 3, width: 2.4 });
      const emsW = tall ? 56 : 132, emsH = 36;
      const ems = { x: runX0 - emsW - 8, y: runY - emsH / 2 };
      yardWords.append(svg("rect", { x: ems.x, y: ems.y, width: emsW, height: emsH, rx: 3, class: d.managed ? "ems" : "assumed" }));
      yardBits.append(svg("line", { x1: ems.x + emsW, y1: runY, x2: runX0, y2: runY, class: "drop" }));
      if (!thumb) {
        label(yardWords, d.managed ? (tall ? "EMS" : "Energy mgmt") : (tall ? "none" : "No mgmt"), { x: ems.x + emsW / 2, y: runY + (d.managed && !tall ? -2 : 5), size: F.fine, anchor: "middle", cls: "t-night", max: emsW - 8 });
        if (d.managed && !tall) label(yardWords, d.setpoint, { x: ems.x + emsW / 2, y: runY + 14, size: F.fine, anchor: "middle", cls: "t-night-amber", max: emsW - 8 });
      }
      const dcG = group(yardBits, { "data-keep-clear": "the DC lanes" });
      const l2G = group(yardBits, { "data-keep-clear": "the Level 2 stalls" });
      // The lane lit amber from its charger, fading toward the far end.
      const lit = (g, b, fromTop) => g.append(svg("rect", { x: b.x, y: b.y, width: b.w, height: b.h, fill: `url(#${fromTop ? laneDown : laneUp})` }));
      let x = runX0 + 4;
      let rowY = top;
      for (let n = 0; n < dcShown; n++) {
        const lx = x + n * lane;
        dcG.append(svg("line", { x1: lx, y1: rowY, x2: lx, y2: rowY + busL + 10 * u, class: "stall-line" }));
        if (n === dcShown - 1) dcG.append(svg("line", { x1: lx + lane, y1: rowY, x2: lx + lane, y2: rowY + busL + 10 * u, class: "stall-line" }));
        const disp = { x: lx + lane / 2 - 3.2 * u / 2 - 1, y: rowY + 2, w: 3.2 * u + 2, h: 3.4 * u + 2 };
        yardBits.append(svg("line", { x1: disp.x + disp.w / 2, y1: runY, x2: disp.x + disp.w / 2, y2: disp.y, class: "drop" }));
        const vb = { x: lx + (lane - busW) / 2, y: disp.y + disp.h + 3 * u, w: busW, h: busL };
        lit(dcG, { x: lx + 1, y: rowY, w: lane - 2, h: busL + 10 * u }, true);
        dcG.append(svg("rect", { x: disp.x, y: disp.y, width: disp.w, height: disp.h, class: "dispenser" }));
        vehicle(dcG, { ...vb, nose: "up", long: true });
        const pX = vb.x + vb.w * 0.8, pY = vb.y + busL * 0.1;   // the port on the roof edge behind the windscreen
        dcG.append(svg("polyline", { points: `${disp.x + disp.w / 2},${disp.y + disp.h} ${disp.x + disp.w / 2},${(disp.y + disp.h + vb.y) / 2} ${pX},${(disp.y + disp.h + vb.y) / 2} ${pX},${pY}`, class: "cable" }));
        port(dcG, pX, pY, Math.max(1.6, busW * 0.07));
      }
      if (!tall) x += dcShown * lane + 16 * u;
      else { rowY = dcShown ? top + busL + 18 * u : top; x = Y.x + 40; }   // no DC lanes, no gap left for them
      const isl = { x, y: rowY + vanL + 2 * u, w: vanCols * stall, h: island };
      if (l2Shown) {
        l2G.append(svg("rect", { x: isl.x, y: isl.y, width: isl.w, height: isl.h, rx: 1.5, class: "island" }));
        const xfBox = tall ? { x: isl.x + isl.w + 8, y: isl.y + isl.h / 2 - 9, w: 22, h: 18 } : { x: isl.x - 30, y: isl.y + isl.h / 2 - 9, w: 22, h: 18 };
        const tap = xfBox.x + xfBox.w / 2;
        yardBits.append(svg("line", { x1: tap, y1: runY, x2: tap, y2: xfBox.y, class: "drop" }));
        l2G.append(svg("rect", { x: xfBox.x, y: xfBox.y, width: xfBox.w, height: xfBox.h, class: d.assumed ? "assumed" : "dispenser" }));
        l2G.append(svg("line", { x1: tall ? xfBox.x : xfBox.x + xfBox.w, y1: isl.y + isl.h / 2, x2: tall ? isl.x + isl.w : isl.x, y2: isl.y + isl.h / 2, class: "drop" }));
        for (let c = 0; c <= vanCols; c++) {
          const sx = isl.x + c * stall;
          l2G.append(svg("line", { x1: sx, y1: rowY, x2: sx, y2: isl.y, class: "stall-line" }));
          l2G.append(svg("line", { x1: sx, y1: isl.y + isl.h, x2: sx, y2: isl.y + isl.h + vanL + 2 * u, class: "stall-line" }));
        }
        for (let n = 0; n < l2Shown; n++) {
          const c = Math.floor(n / 2), upper = n % 2 === 0;
          const sx = isl.x + c * stall;
          const vb = { x: sx + (stall - vanW) / 2, y: upper ? isl.y - 1.5 * u - vanL : isl.y + isl.h + 1.5 * u, w: vanW, h: vanL };
          lit(l2G, upper ? { x: sx + 1, y: rowY, w: stall - 2, h: isl.y - rowY } : { x: sx + 1, y: isl.y + isl.h, w: stall - 2, h: vanL + 2 * u }, !upper);
          vehicle(l2G, { ...vb, nose: upper ? "down" : "up" });
          const px = sx + stall / 2;
          const py = upper ? isl.y + 0.6 : isl.y + isl.h - 2.6;
          const portY = upper ? vb.y + vb.h - Math.max(2, vanL * 0.06) : vb.y + Math.max(2, vanL * 0.06);
          l2G.append(svg("polyline", { points: `${px},${upper ? py : py + 2} ${px},${portY}`, class: "cable" }));
          l2G.append(svg("rect", { x: px - 1.6, y: py, width: 3.2, height: 2, class: "ped" }));
          port(l2G, px, portY, Math.max(1.3, vanW * 0.08));
        }
      }
      if (!thumb) {
        const rows = [];
        // Only the figures given: a group can be given by its kVA, its amps or its output.
        const row = (head, parts) => [head, ...parts.filter(Boolean)].join(", ");
        for (const g of dc) rows.push(row(`${num(g.count)} DC fast`, [g.kw ? `${num(g.kw)} kW out` : "", g.kva ? `${num(g.kva)} kVA in` : "", g.amps ? `${num(g.amps)} A at ${g.volts} V` : ""]));
        for (const g of l2) rows.push(row(`${num(g.count)} ${g.kind}`, [g.amps ? `${num(g.amps)} A at ${g.volts} V` : "", g.kva ? `${num(g.kva)} kVA in` : "", g.kw ? `${num(g.kw)} kW out` : ""]));
        if (nDc > dcShown || nL2 > l2Shown) rows.push("not every vehicle drawn");
        const yW = Y.y + Y.h - 2;
        if (tall) rows.forEach((row, k) => label(yardWords, row, { x: Y.x + 4, y: yW - (rows.length - 1 - k) * (F.fine + 5), size: F.fine, cls: "t-night-2", max: Y.w - 8 }));
        else label(yardWords, rows.join("   ·   "), { x: Y.x, y: yW, size: F.fine, cls: "t-night-2", max: Y.w - 4 });
      }
    }

    return (frame) => {
      const d = read(frame);
      // One copper scale both sides share: the bigger side's sets just fit their column and the copper's room.
      let scale = Infinity;
      for (const sd of [d.no, d.mg]) {
        if (!sd || !sd.feeder) continue;
        const lay = copperLayout(sd.feeder);
        const unit = Math.sqrt(sd.feeder.cmil || 26240) + INS;
        const byW = ((colW - 16) / lay.across - 14) / (2 * RING) / unit;
        const byH = ((copperBottom - copperTop) / lay.rows - (F.fine + 10)) / (2 * RING) / unit;
        scale = Math.min(scale, byW, byH);
      }
      if (!Number.isFinite(scale)) scale = 0.02;
      drawSide(sides[0], d.no, frame, scale, "no management", d);
      if (d.managed && d.mg && d.mg.feeder) drawSide(sides[1], d.mg, frame, scale, "managed", d);
      else {
        sides[1].g.setAttribute("visibility", "visible");
        clear(sides[1].wires); clear(sides[1].setNums);
        put(sides[1].title, "No energy management");
        for (const n of [sides[1].xfSize, sides[1].xfLoad, sides[1].dev, sides[1].devMin, sides[1].wireWords, sides[1].metal, ...sides[1].flags]) put(n, "");
      }
      drawNight(frame, d);
      drawMorning(frame, d);
      drawYard(frame, d);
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
    const d = T.draw(art);
    // The depot at night: the fast chargers with their trucks, and the overnight chargers in rows.
    T.night(art, { x: 18, y: 16, w: 444, h: 180 });
    const groups = f.inputs.charger_groups || [];
    const fast = groups.filter((g) => /dc/i.test(String(g.kind))).reduce((s, g) => s + T.n(g.count), 0);
    const slow = groups.filter((g) => !/dc/i.test(String(g.kind))).reduce((s, g) => s + T.n(g.count), 0);
    // Top: each fast charger lit beside its truck. Below: the overnight chargers in a row.
    const nf = Math.min(fast, 4), slot = 444 / Math.max(nf, 1);
    for (let k = 0; k < nf; k++) {
      const x = 18 + k * slot + 8, w = slot - 44;
      d("rect", { x: x + 22, y: 34, width: w, height: 56, rx: 6, style: { fill: "#c9d3df", stroke: "var(--night-ink)", "stroke-width": 2 } });
      d("rect", { x: x + 22 + w - 22, y: 42, width: 16, height: 22, rx: 2, style: { fill: "#5f7fa8" } });
      for (const wx of [x + 38, x + 22 + w - 18]) d("circle", { cx: wx, cy: 92, r: 9, style: { fill: "var(--ink)", stroke: "var(--night-ink-2)", "stroke-width": 2 } });
      d("rect", { x, y: 46, width: 16, height: 54, rx: 3, style: { fill: "var(--amber)" } });
    }
    const ns = Math.min(slow, 30), gap = 432 / Math.max(ns, 1);
    for (let k = 0; k < ns; k++) {
      d("rect", { x: 24 + k * gap, y: 126, width: Math.max(3, gap * 0.55), height: 40, rx: 2, style: { fill: "#ffe7a8" } });
    }
    d("rect", { x: 18, y: 172, width: 444, height: 24, style: { fill: "var(--night-2)" } });
    // In the trench: the feeder's copper, one ring of three per parallel set the tool gives. Left, every charger in
    // full; right, held to the setpoint.
    const feeders = [["feeder, no management", 18, 222], ["feeder, managed", 240, 222]];
    for (const [key, x0, w] of feeders) {
      const fd = feederOf(T.maybe(f.result, ["answer", key], ""));
      if (!fd) continue;
      const R = Math.min(10, (w - 12) / fd.sets / 2 - 1.5), step = 2 * R + 3;
      const cx0 = x0 + w / 2 - ((fd.sets - 1) * step) / 2;
      for (let k = 0; k < fd.sets; k++) {
        const cx = cx0 + k * step, cy = 184;
        d("circle", { cx, cy, r: R, style: { fill: "var(--night)", stroke: "var(--night-ink-2)", "stroke-width": 1 } });
        const c = R * 0.42;
        for (const [dx, dy] of [[0, -c], [-c * 0.95, c * 0.6], [c * 0.95, c * 0.6]]) {
          d("circle", { cx: cx + dx, cy: cy + dy, r: R * 0.36, style: { fill: fd.metal === "aluminum" ? "var(--alum)" : "var(--copper)" } });
        }
      }
    }
    const managed = String(T.maybe(f.result, ["answer", "feeder, managed"], "")).match(/\(([\d,.]+) A minimum\)/);
    t.figure(managed ? `${managed[1]} A` : "", headline(f).state);
  };
}
