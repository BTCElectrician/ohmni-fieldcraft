// Card 03, commercial service load: the bid against the addendum.
// See: the service gear as it is wired, each load on its own breaker and phase, and the four service
// conductors leaving the main, each carrying its own study load against the wire, the main and the gear, so the
// heavy leg, the window the main has to fit in, and the neutral that the 208 V heat never touches all show at once.
// Decide: does the service as bid still carry the addendum, and if not, is it a breaker swap or a change order?
// Every number on this drawing is an input or is read out of the commercial-service-study tool's own result.

import {
  svg, group, clear, pick, maybe, check, worst, num, label, setLabel, attr, system, tween, stateShape, verdict,
  STATE_WORDS,
} from "../kit/stage.js";

const PHASES = ["A", "B", "C"];
const SIZES = ["8", "6", "4", "3", "2", "1", "1/0", "2/0", "3/0", "4/0"];
const NEUTRALS = SIZES;
const MAINS = ["60", "70", "80", "90", "100", "110", "125", "150", "175", "200"];
const GEAR = ["60", "100", "125", "150", "175", "200", "225", "400"];

// The electric heat: the three equal EH-1 banks, line to line, A-B, B-C and C-A. One knob moves all three
// together, the way a mechanical change moves them; the tool gets each bank's VA as the decimal string it wants.
const heatBanks = (i) => {
  const loads = i.loads || [];
  const eh = loads.map((ld, n) => (/EH-1/.test(String(ld.source || "")) ? n : -1)).filter((n) => n >= 0);
  return eh.length ? eh : loads.map((ld, n) => (String(ld.connection).endsWith("-N") ? -1 : n)).filter((n) => n >= 0);
};
const HEAT = {
  get: (i) => { const n = heatBanks(i)[0]; return n === undefined ? 0 : Number(i.loads[n].apparent_va); },
  set: (i, v) => { for (const n of heatBanks(i)) i.loads[n].apparent_va = String(v); return i; },
};

// ---------- reading the tool's answer ----------

// A figure the tool writes to twelve places, shortened to the hundredth for the drawing. Display only.
const two = (v) => {
  const x = Number(v);
  return Number.isFinite(x) ? x.toFixed(2).replace(/\.?0+$/, "") : String(v);
};
// "150 A compared with 165.19 A" -> ["150 A", "165.19 A"], as the tool wrote them.
const pair = (detail) => (String(detail || "").match(/[\d,]+(?:\.\d+)? A/g) || []);
const AMPS = "([\\d,]+(?:\\.\\d+)? A)";
// What a phase check compares with, in the tool's own printed figures: the need with the phase angles (lo) and
// added straight (hi), the same figure twice when they agree, or the ordinary service minimum.
function need(detail) {
  const t = String(detail || "");
  let m = t.match(new RegExp(`${AMPS} with the phase angles (?:and|but not) ${AMPS} added straight`));
  if (m) return { lo: m[1], hi: m[2], minimum: false };
  m = t.match(new RegExp(`${AMPS} on phase [A-C], the same with the phase angles or added straight`));
  if (m) return { lo: m[1], hi: m[1], minimum: false };
  // The neutral: the heaviest one phase (or the supplied minimum), and every line-to-neutral current added straight.
  m = t.match(new RegExp(`${AMPS} (?:on the heaviest phase|as the supplied minimum) (?:and|but not) ${AMPS} added straight`));
  if (m) return { lo: m[1], hi: m[2], minimum: false };
  m = t.match(new RegExp(`the ${AMPS} ordinary service minimum`));
  if (m) return { lo: m[1], hi: m[1], minimum: true };
  return null;
}
// An input left out of the form is said so, never drawn as "undefined".
const blank = (v) => v === undefined || v === null || String(v).trim() === "";
const amps = (v) => (blank(v) ? null : `${num(v)} A`);
const needWords = (n) => (!n ? "" : n.minimum ? `the ${n.lo} service minimum` : n.lo === n.hi ? n.lo : `${n.lo} to ${n.hi}`);

function read(frame) {
  const i = frame.inputs;
  const r = frame.result;
  const a = pick(r, "answer");
  const get = (k) => maybe(a, [k], null);
  const floors = get("phase_pre_adjustment_floors_a"), plain = get("phase_post_adjustment_loads_a");
  const angled = get("phase_pre_adjustment_with_angles_a"), angledPost = get("phase_post_adjustment_with_angles_a");
  const fund = get("phase_fundamental_a");
  const c = {
    terminals: check(r, "Phase conductor at terminals"),
    adjusted: check(r, "Phase conductor after adjustment"),
    neutral: check(r, "Neutral conductor"),
    grounded: check(r, "Grounded conductor minimum"),
    protection: check(r, "Direct service protection"),
    interrupting: check(r, "Device interrupting rating"),
    sccr: check(r, "Equipment SCCR"),
  };
  const holds = (r.checks || []).filter((k) => k.state === "hold" && !Object.values(c).includes(k));
  const at = (o, ph) => (o ? Number(o[ph]) : null);
  const phases = PHASES.map((ph) => ({
    ph, floor: at(floors, ph), plain: at(plain, ph), angled: at(angled, ph), angledPost: at(angledPost, ph), fund: at(fund, ph),
  }));
  const heavy = angled ? phases.reduce((m, q) => (q.angled > m.angled ? q : m), phases[0]) : null;
  // The heaviest phase as the tool printed it: with the angles and added straight, before and after adjustment.
  const twoWays = (r.steps || []).find((st) => st.label === "Phase currents, two ways");
  const tw = twoWays ? String(twoWays.substitution).match(
    /phase ([A-C]): ([\d.,]+ A) with the angles, ([\d.,]+ A) straight; after adjustment ([\d.,]+ A) and ([\d.,]+ A)/) : null;
  const printed = tw ? { ph: tw[1], lo: tw[2], hi: tw[3], postLo: tw[4], postHi: tw[5] } : null;
  const prot = c.protection ? String(c.protection.detail) : "";
  const ceiling = (prot.match(new RegExp(`${AMPS} (?:conductor|terminal)/equipment ceiling`)) || [])[1] || "";
  const mainNeed = need(prot);
  const neutralStep = (r.steps || []).find((st) => st.label === "Conservative neutral sizing bound");
  const factorStep = (r.steps || []).find((st) => st.label === "Apply conductor adjustment");
  const num0 = (t) => (t ? Number(String(t).replace(/[^\d.]/g, "")) : null);
  return {
    i, a, c, holds, phases, heavy, printed,
    sys: system(i.line_to_line_voltage_v, 3),
    terminalA: get("phase_terminal_ampacity_a"),
    adjustedA: get("phase_adjusted_ampacity_a"),
    neutralTerminalA: get("neutral_terminal_ampacity_a"),
    neutralAdjustedA: get("neutral_adjusted_ampacity_a"),
    neutralNeed: get("conservative_neutral_requirement_a"),
    neutralFund: get("neutral_fundamental_a"),
    neutralBound: neutralStep ? pair(neutralStep.substitution) : [],
    neutralLeast: c.neutral ? pair(c.neutral.detail)[0] || "" : "",
    factor: factorStep ? String(factorStep.substitution) : "",
    count: get("current_carrying_conductors"),
    mainNeed, ceiling,
    loA: mainNeed ? num0(mainNeed.lo) : null, hiA: mainNeed ? num0(mainNeed.hi) : null, ceilingA: num0(ceiling),
    state: worst((r.checks || []).map((k) => k.state)) || "none",
  };
}

// A load row's own words, short enough for a breaker face: the sheet tag and trailing detail dropped.
const shortSource = (s) => String(s || "").replace(/^[A-Z]{1,2}-\d+\s+/, "").replace(/\s+element group \d+$/i, "").replace(/\s+allocation(\s+[A-C])$/i, "$1");
const loadName = (ld) => {
  const name = shortSource(ld.source) || "";
  const two = !String(ld.connection).endsWith("-N");
  return two ? `${name} ${ld.connection}`.trim() : name || String(ld.connection);
};

// Where each load sits in the gear: line-to-neutral loads on single-pole breakers down the left, line-to-line
// loads on two-pole breakers down the right, each on spaces whose bus phase matches, A, B, C from the top.
function slots(loads) {
  // Enough spaces for the busiest phase's single-pole loads down one side and the two-pole loads down the other.
  const per = PHASES.map((ph) => loads.filter((l) => String(l.connection) === `${ph}-N`).length);
  const doubles = loads.filter((l) => !String(l.connection).endsWith("-N")).length;
  const rows = Math.min(18, Math.max(6, 3 * Math.max(...per), 3 * Math.ceil((2 * doubles) / 3)));
  const used = { left: new Set(), right: new Set() };
  const out = [];
  const phaseOf = (row) => PHASES[row % 3];
  const free = (side, row) => row < rows && !used[side].has(row);
  loads.forEach((ld, n) => {
    const [x, y] = String(ld.connection).split("-");
    if (y === "N") {
      for (const side of ["left", "right"]) {
        const row = [...Array(rows).keys()].find((k) => free(side, k) && phaseOf(k) === x);
        if (row !== undefined) { used[side].add(row); out.push({ n, side, row, poles: 1 }); return; }
      }
      out.push({ n, side: null });
      return;
    }
    for (const side of ["right", "left"]) {
      const row = [...Array(rows - 1).keys()].find((k) => free(side, k) && free(side, k + 1)
        && new Set([phaseOf(k), phaseOf(k + 1)]).has(x) && new Set([phaseOf(k), phaseOf(k + 1)]).has(y));
      if (row !== undefined) { used[side].add(row); used[side].add(row + 1); out.push({ n, side, row, poles: 2 }); return; }
    }
    out.push({ n, side: null });
  });
  return { rows, list: out };
}

// Every order of a short list (the limits are at most four).
function permutations(list) {
  if (list.length < 2) return [list];
  return list.flatMap((v, i) => permutations([...list.slice(0, i), ...list.slice(i + 1)]).map((rest) => [v, ...rest]));
}

// ---------- layout ----------
// Wide is 1000 x 650: the gear on the left, its four conductors running right, each conductor's study load
// against its limits, and the tool's checks under them. Tall is 480 across, for a phone: the conductors, the
// gear, then the checks, top to bottom.

const WIDE = {
  w: 1000, h: 650,
  gear: { x: 24, y: 86, w: 326, h: 544, mainY: 104, plateY: 168, rowsY: 224, rowsBottom: 612, colW: 118, twoW: 96, neutralX: 324, mainX: 92 },
  tubes: { x0: 438, x1: 872, valX: 990, head: 30, legend: 54, window: 98, rows: [150, 200, 250], n: 360, th: 24, axis: 424 },
  route: { turn: 40, turnStep: 7, drop: 404, dropStep: -8, up: true },
  checks: { x: 380, y: 466, w: 600, gap: 36 },
  font: { title: 20, note: 15, val: 16, fine: 14, tag: 18, plate: 15, brk: 14, big: 19, check: 16 },
};
// On a 390 px phone the tall sheet is drawn at about 0.71: no word under 16 units (11 px), and the check rows
// and figures at 18.5 or more (13 px). The breakers get two lines each, so the gear runs taller.
const TALL = {
  w: 480, h: 1164,
  gear: { x: 20, y: 484, w: 440, h: 440, mainY: 498, plateY: 498, rowsY: 560, rowsBottom: 910, colW: 158, twoW: 150, neutralX: 438, mainX: 24 },
  tubes: { x0: 74, x1: 398, valX: 472, head: 26, legend: 47, window: 92, rows: [146, 196, 246], n: 364, th: 22, axis: 450 },
  route: { turn: 476, turnStep: -7, rail: 8, railStep: 7, up: false },
  checks: { x: 20, y: 960, w: 440, gap: 40, short: true },
  font: { title: 19, note: 16, val: 16.5, fine: 16, tag: 18.5, plate: 16, brk: 16, brkNote: 16, big: 19, check: 18.5 },
};

export default {
  tool: "commercial-service-study",
  question: "Does the service you priced still carry the addendum?",
  size: [WIDE.w, WIDE.h],
  thumbView: T.THUMB.view,
  tall: [TALL.w, TALL.h],
  knobs: [
    { path: HEAT, label: "Electric heat, each of the three EH-1 banks", short: "Heat, each bank", unit: "VA", min: 0, max: 15000, step: 250,
      stops: [{ value: 6000, label: "as bid" }, { value: 10000, label: "addendum" }] },
    { path: "service_device_a", label: "Main breaker", short: "Main", unit: "A", options: MAINS },
    { path: "service_equipment_limit_a", label: "Service gear rating", short: "Gear", unit: "A", options: GEAR },
    { path: "phase_conductor_size", label: "Phase conductors, copper", short: "Phases", unit: "AWG", options: SIZES },
    { path: "neutral_conductor_size", label: "Neutral conductor, copper", short: "Neutral", unit: "AWG", options: NEUTRALS },
  ],
  sweep: {
    path: HEAT, label: "Electric heat, each of the three EH-1 banks", unit: "VA", min: 0, max: 15000, step: 50,
    stops: [{ value: 6000, label: "as bid" }, { value: 10000, label: "addendum" }],
    y: (frame) => { const d = read(frame); return d.heavy ? d.heavy.angled : NaN; },
    yLabel: "Heaviest phase with the phase angles, continuous at 125%", yUnit: "A",
    limit: (frame) => Number(frame.inputs.service_device_a),
    limitLabel: "Main breaker", limitUnit: "A",
    state: (frame) => read(frame).state,
  },

  headline(frame) {
    const d = read(frame);
    if (!d.heavy || !d.c.terminals || !d.printed) {
      const hold = d.holds[0] || (frame.result.checks || []).find((k) => k.state === "hold");
      return { value: "Held", unit: "\u00a0", says: hold ? hold.detail : "The study needs more before it compares.", state: d.state };
    }
    const i = d.i, P = d.printed;
    // Three lines at most: the phase and how it is counted, the safe figure, then the main's and the wire's
    // verdicts. Everything else is on the drawing, and the description keeps the full wording.
    const overCeiling = d.ceilingA !== null && Number(i.service_device_a) > d.ceilingA;
    const rank = { fail: 3, hold: 2, marginal: 1, pass: 0 };
    const wireK = [d.c.terminals, d.c.adjusted].filter(Boolean).sort((a, b) => (rank[b.state] ?? 0) - (rank[a.state] ?? 0))[0];
    const verdictOf = (who, k) => !k ? "" : k.state === "fail" ? `${who} fails either way` : k.state === "marginal" ? `${who} is MARGINAL`
      : k.state === "pass" ? `${who} passes either way` : "";
    const lines = [];
    if (d.mainNeed && d.mainNeed.minimum) lines.push(`on phase ${P.ph} with the phase angles, ${P.hi} added straight: both under the ${d.mainNeed.lo} ordinary service minimum, so the service is checked against ${d.mainNeed.lo}.`);
    else lines.push(`on phase ${P.ph} with the phase angles, ${P.hi} added straight.`);
    const mainWords = overCeiling && d.c.protection && d.c.protection.state === "fail"
      ? `The ${num(i.service_device_a)} A main is over the ${d.ceiling} the wire and gear allow`
      : verdictOf(`The ${num(i.service_device_a)} A main`, d.c.protection);
    const wireWords = verdictOf(`The ${i.phase_conductor_size} wire`, wireK);
    const said = [mainWords, wireWords].filter(Boolean);
    const lastMarginal = said.map((w) => /MARGINAL$/.test(w)).lastIndexOf(true);
    said.forEach((w, k) => lines.push(`${w}${k === lastMarginal ? ": the engineer's demand settles it" : ""}.`));
    const neutral = d.c.neutral && d.c.neutral.state === "fail" ? " The neutral fails."
      : d.c.neutral && d.c.neutral.state === "marginal" ? " The neutral is MARGINAL." : "";
    return { value: P.lo.replace(/ A$/, ""), unit: "A", says: `${lines.join(" ")}${neutral}`, state: d.state };
  },

  caption(frame) {
    const d = read(frame);
    const colours = d.sys === "208" ? "Conductors in the common 208Y/120 V colours (black, red, blue, white neutral)"
      : d.sys === "480" ? "Conductors in the common 480Y/277 V colours (brown, orange, yellow, gray neutral)" : "Conductors drawn as phases and neutral";
    return `${colours}: local practice, not an NEC rule. Each phase bar runs to its current with the phase angles, the way a panel schedule adds it, then hatched to the safe bound with every current added straight; the tool passes a check only on the straight sum and fails it only on the angles. Per-phase figures are the tool's, shortened to the hundredth of an amp. The gear front is schematic, not a breaker layout.`;
  },

  describe(frame) {
    const d = read(frame);
    const i = d.i;
    const size = (v, what) => (blank(v) ? `${what} size not given` : `${v} copper ${what}`);
    const parts = [`${i.line_to_line_voltage_v}Y/${i.line_to_neutral_voltage_v} V service, ${blank(i.service_device_a) ? "main breaker not given" : `${i.service_device_a} A main`} in ${blank(i.service_equipment_limit_a) ? "gear of a rating not given" : `${i.service_equipment_limit_a} A gear`}, ${size(i.phase_conductor_size, "phases")}, ${size(i.neutral_conductor_size, "neutral")}, ${(i.loads || []).length} loads, among them ${heatBanks(i).length} electric heat banks of ${HEAT.get(i)} VA each.`];
    if (d.heavy) {
      for (const q of d.phases) parts.push(`Phase ${q.ph}, continuous load at 125 percent: ${two(q.angled)} amps with the phase angles, ${two(q.floor)} added straight. Without the 125 percent: ${two(q.angledPost)} and ${two(q.plain)}.`);
      parts.push(`Neutral, every line-to-neutral current added straight: ${two(d.neutralNeed)} amps.`);
    }
    // The tool's detail without its own leading state word or closing full stop: the line adds both.
    const detail = (k) => String(k.detail || "").replace(/^(MARGINAL|FAIL|HOLD|PASS):\s*/, "").replace(/\.\s*$/, "");
    for (const k of Object.values(d.c)) if (k) parts.push(`${k.name}: ${STATE_WORDS[k.state] || k.state}, ${detail(k)}.`);
    return parts.join(" ");
  },

  build(stage) {
    if (stage.thumb) return thumbPicture(stage.root, (f) => this.headline(f));
    const tall = stage.layout === "tall";
    const L = tall ? TALL : WIDE;
    const F = L.font;
    const T = L.tubes;
    const G = L.gear;
    const thumb = stage.thumb;
    const root = stage.root;
    const words = (parent, text, o) => (thumb ? null : label(parent, text, o));
    const put = (node, text, max) => { if (node) setLabel(node, text, max); };
    const layer = {
      route: group(root, { class: "cs-route" }),
      gear: group(root, { class: "cs-gear" }),
      tubes: group(root, { class: "cs-tubes" }),
      words: group(root, { class: "cs-words" }),
    };
    let p = null;
    let shape = null;

    // ----- the gear front: main, nameplate, bus, a breaker per load -----
    function makeGear(frame, out) {
      const i = frame.inputs;
      const g = group(layer.gear, { class: "eq eq-panel", "data-keep-clear": "the service gear" });
      out.gear = g;
      g.append(svg("rect", { x: G.x, y: G.y, width: G.w, height: G.h, class: "eq-body" }));
      g.append(svg("rect", { x: G.x + 7, y: G.y + 7, width: G.w - 14, height: G.h - 14, class: "eq-deadfront" }));
      const sysG = group(g, { class: `wires sys-${out.sys}` });
      // The main: three poles with one handle tie, its line side at the top where the service lands.
      const poleW = tall ? 24 : 26, poleH = tall ? 44 : 50;
      const mx = G.x + G.mainX;
      out.poles = PHASES.map((ph, k) => {
        const x = mx + k * (poleW + 6);
        g.append(svg("rect", { x, y: G.mainY, width: poleW, height: poleH, class: "eq-device eq-device-on" }));
        g.append(svg("rect", { x: x + poleW / 2 - 4, y: G.mainY + 12, width: 8, height: poleH - 24, class: "eq-handle" }));
        return [x + poleW / 2, G.mainY];
      });
      g.append(svg("line", { x1: mx + poleW / 2, y1: G.mainY + poleH / 2, x2: mx + 2 * (poleW + 6) + poleW / 2, y2: G.mainY + poleH / 2, class: "sym-line" }));
      out.mainBox = { x: mx, y: G.mainY, w: 3 * poleW + 12, h: poleH };
      out.mainWords = words(g, "", { x: mx + 3 * poleW + 22, y: G.mainY + poleH / 2 - 3, size: F.val, cls: "t-val", max: tall ? 120 : 96 });
      out.mainNote = words(g, "main", { x: mx + 3 * poleW + 22, y: G.mainY + poleH / 2 + 14, size: F.note, cls: "t-note" });
      // Neutral bar down the right side, the neutral leaving from its top.
      const nTop = G.mainY + 4;
      g.append(svg("rect", { x: G.neutralX - 5, y: nTop, width: 10, height: G.rowsBottom - nTop, class: "eq-lugs" }));
      for (let y = nTop + 14; y < G.rowsBottom - 6; y += 22) g.append(svg("circle", { cx: G.neutralX, cy: y, r: 2, class: "eq-screw" }));
      out.neutralStart = [G.neutralX, nTop];
      words(g, "N", { x: G.neutralX - 13, y: nTop + 16, size: F.note, cls: "t-name", anchor: "end" });
      // Nameplate.
      const plate = tall ? { x: G.x + 230, y: G.plateY, w: 176, h: 44 } : { x: G.x + 18, y: G.plateY, w: G.w - 56, h: 44 };
      g.append(svg("rect", { x: plate.x, y: plate.y, width: plate.w, height: plate.h, class: "eq-nameplate" }));
      out.plate = [
        thumb ? null : label(g, "", { x: plate.x + plate.w / 2, y: plate.y + 18, size: F.plate, anchor: "middle", cls: "t-name eq-name", max: plate.w - 10 }),
        thumb ? null : label(g, "", { x: plate.x + plate.w / 2, y: plate.y + 36, size: F.note, anchor: "middle", cls: "t-note", max: plate.w - 10 }),
      ];
      // Bus: three bars down the middle; each space is stabbed to the bar of its phase.
      const loads = i.loads || [];
      const place = slots(loads);
      out.place = place;
      const rows = place.rows;
      const rowH = (G.rowsBottom - G.rowsY) / rows;
      const busX = tall ? G.x + 206 : G.x + 150;
      const bars = PHASES.map((ph, k) => busX + k * 10);
      bars.forEach((x) => g.append(svg("line", { x1: x, y1: G.rowsY - 6, x2: x, y2: G.rowsBottom, class: "eq-bus" })));
      const leftX = G.x + 16, rightX = bars[2] + 14;
      const colors = ["a", "b", "c"];
      out.breakers = [];
      for (let row = 0; row < rows; row++) {
        const y = G.rowsY + row * rowH + rowH / 2;
        const k = row % 3;
        sysG.append(svg("line", { x1: leftX + G.colW, y1: y, x2: bars[k], y2: y, class: `wire w-${colors[k]}`, "stroke-width": 3 }));
        sysG.append(svg("line", { x1: bars[k], y1: y, x2: rightX, y2: y, class: `wire w-${colors[k]}`, "stroke-width": 3 }));
        if (!thumb) label(g, PHASES[k], { x: bars[0] - 4, y: y - 4, size: tall ? 16 : 12.5, cls: "t-note", anchor: "end" });
      }
      // Empty spaces first, then the breakers over them.
      for (let row = 0; row < rows; row++) {
        for (const [side, x, w] of [["left", leftX, G.colW], ["right", rightX, G.twoW]]) {
          if (place.list.some((s) => s.side === side && (s.row === row || (s.poles === 2 && s.row + 1 === row)))) continue;
          g.append(svg("rect", { x, y: G.rowsY + row * rowH + 3, width: w, height: rowH - 6, class: "eq-cover" }));
        }
      }
      for (const s of place.list) {
        if (!s.side) continue;
        const x = s.side === "left" ? leftX : rightX;
        const w = s.side === "left" ? G.colW : G.twoW;
        const y = G.rowsY + s.row * rowH + 3;
        const h = s.poles * rowH - 6;
        out.heatBox = out.heatBox || [];
        const box = svg("rect", { x, y, width: w, height: h, class: "eq-device" });
        g.append(box);
        out.heatBox.push({ n: s.n, box });
        g.append(svg("rect", { x: s.side === "left" ? x + w - 12 : x + 4, y: y + h / 2 - (s.poles === 2 ? 14 : 5), width: 8, height: s.poles === 2 ? 28 : 10, class: "eq-handle" }));
        // A continuous load's breaker carries the same hatch as the continuous part of the bars.
        if (String(loads[s.n].classification) === "continuous") {
          g.append(svg("rect", { x: s.side === "left" ? x + 2 : x + w - 8, y: y + 2, width: 6, height: h - 4, fill: "url(#hatch-hold)", class: "flow-edge", "stroke-width": 0.8 }));
        }
        const tx = s.side === "left" ? x + 11 : x + 16;
        const room = w - 26;
        const one = tall && rowH < 36;
        const three = s.poles === 2 && h >= 56;
        const top = three ? y + h / 2 - 12 : y + h / 2 - 2;
        const a = thumb ? null : label(g, "", { x: tx, y: one ? y + h / 2 + 4 : top, size: F.brk, cls: "t-val", max: room });
        const small = F.brkNote || F.brk - 1;
        const b = thumb ? null : label(g, "", { x: tx, y: one ? y + h / 2 + 4 : top + F.brk + 1, size: small, cls: "t-note", max: room });
        const c = thumb || !three ? null : label(g, "", { x: tx, y: top + 2 * F.brk + 1, size: small, cls: "t-note", max: room });
        out.breakers.push({ n: s.n, a, b, c, one, tx, room });
      }
      const missing = place.list.filter((s) => !s.side).length;
      out.more = missing ? words(layer.words, `${missing} more loads in the form below`, { x: G.x + 10, y: G.y + G.h + 16, size: F.note, cls: "t-note" }) : null;
    }

    // ----- the four service conductors, from the main's line side out to their own rows -----
    function makeRoute(out) {
      const R = L.route;
      const sysR = group(layer.route, { class: `wires sys-${out.sys} wires-white-core` });
      const starts = [...out.poles, out.neutralStart];
      const rows = [...T.rows, T.n];
      const names = ["a", "b", "c", "n"];
      out.routes = starts.map((s, k) => {
        let pts;
        if (R.up) {
          const ty = R.turn + k * R.turnStep;
          const dx = R.drop + k * R.dropStep;
          pts = [s, [s[0], ty], [dx, ty], [dx, rows[k]], [T.x0, rows[k]]];
        } else {
          const ty = R.turn + k * R.turnStep;
          const rx = R.rail + k * R.railStep;
          pts = [s, [s[0], ty], [rx, ty], [rx, rows[k]], [T.x0, rows[k]]];
        }
        const line = svg("polyline", { points: pts.map((q) => q.join(",")).join(" "), class: `wire w-${names[k]}`, "stroke-width": k === 3 ? 4.5 : 5, fill: "none" });
        // A white neutral on the white sheet: a dark edge under its white core, the whole way from the bar.
        if (k === 3) sysR.append(svg("polyline", { points: line.getAttribute("points"), class: "ol", style: "stroke-width:7.5", fill: "none" }));
        sysR.append(line);
        return pts;
      });
    }

    // ----- each conductor's row: the load in it, against its limits -----
    function makeTubes(out) {
      const sysT = group(layer.tubes, { class: `wires sys-${out.sys}` });
      out.headWords = words(layer.words, "", { x: tall ? 14 : T.x0 - 18, y: T.head, size: F.title, cls: "t-name", max: tall ? L.w - 28 : L.w - T.x0 + 6 });
      out.legend = words(layer.words, "", { x: tall ? 14 : T.x0 - 18, y: T.legend, size: F.note, cls: "t-note", max: tall ? L.w - 28 : L.w - T.x0 + 6 });
      // The window the main has to sit in, above the phases.
      out.window = {
        band: svg("rect", { y: T.window, height: 20, class: "flow-band" }),
        over: svg("rect", { y: T.window, height: 20, fill: "url(#hatch-fail)", class: "gauge-over" }),
        edge: svg("rect", { y: T.window, height: 20, fill: "none", class: "gauge-tick", "stroke-width": 1.4 }),
        main: group(layer.tubes, { class: "cs-main-mark", "data-keep-clear": "the main on its window" }),
        words: words(layer.words, "", { x: T.x0, y: T.window - 8, size: F.note, cls: "t-val", max: T.x1 - T.x0 + 40 }),
      };
      const wg = group(layer.tubes, { class: "cs-window", "data-keep-clear": "the main's window" });
      wg.append(out.window.band, out.window.over, out.window.edge);
      out.rows = [...T.rows, T.n].map((y, k) => {
        const g = group(layer.tubes, { class: "cs-row", "data-keep-clear": k < 3 ? `phase ${PHASES[k]}` : "the neutral" });
        const track = svg("rect", { x: T.x0, y: y - T.th / 2, width: T.x1 - T.x0, height: T.th, class: "gauge-track" });
        const solid = svg("rect", { x: T.x0, y: y - T.th / 2 + 3, height: T.th - 6, class: "flow-band" });
        const extra = svg("rect", { y: y - T.th / 2 + 3, height: T.th - 6, fill: "url(#hatch-hold)", class: "flow-edge", "stroke-width": 1 });
        const sheath = svg("rect", { x: T.x0, y: y - T.th / 2, width: T.x1 - T.x0, height: T.th, class: `wire w-${["a", "b", "c", "n"][k]}`, fill: "none", "stroke-width": 3 });
        if (k === 3 && out.sys === "208") sheath.setAttribute("class", "ol");
        g.append(track, solid, extra);
        sysT.append(sheath);
        const tag = thumb ? null : label(layer.words, k < 3 ? PHASES[k] : "N", { x: T.x0 - 10, y: y - T.th / 2 - 5, size: F.tag, cls: "t-name", anchor: "end" });
        const v1 = words(layer.words, "", { x: T.valX, y: y + 6, size: F.big, cls: "t-val", anchor: "end", max: L.w - T.x1 - 8 });
        return { y, g, solid, extra, tag, v1 };
      });
      // The phase limits cross all three phases; each has its words on its own row under phase C.
      out.limits = [0, 1, 2, 3].map(() => ({
        line: svg("line", { class: "gauge-tick", "stroke-width": 2 }),
        words: words(layer.words, "", { size: F.val, cls: "t-val dim-words" }),  // haloed over the gauge's ticks
      }));
      const lg = group(layer.tubes, { class: "cs-limits" });
      out.limits.forEach((l) => lg.append(l.line));
      out.neutralLimit = svg("line", { class: "gauge-tick", "stroke-width": 2 });
      lg.append(out.neutralLimit);
      out.neutralWords = [words(layer.words, "", { size: F.val, cls: "t-val" }), words(layer.words, "", { size: F.note, cls: "t-note" })];
      out.axis = group(layer.tubes, { class: "cs-axis" });
      out.axisWords = group(layer.words, { class: "cs-axis-words" });
    }

    function makeChecks(out) {
      const C = L.checks;
      // On the home page's thumbnail the checks give way to the one verdict, big.
      out.thumbVerdict = thumb ? verdict(layer.words, { x: C.x + 20, y: C.y + 70, size: 64, max: C.w - 40 }) : null;
      out.checks = thumb ? [] : [0, 1, 2, 3, 4].map((n) => {
        const y = C.y + n * C.gap;
        const mark = group(layer.words, { class: "cs-check" });
        const a = label(layer.words, "", { x: C.x + 26, y: y + 6, size: F.check, cls: "t-val", max: C.w - 26 });
        return { y, mark, a };
      });
    }

    function makeParts(frame) {
      Object.values(layer).forEach(clear);
      const out = { sys: system(frame.inputs.line_to_line_voltage_v, 3) };
      makeGear(frame, out);
      makeRoute(out);
      makeTubes(out);
      makeChecks(out);
      return out;
    }

    // ----- what moves with the knobs -----
    function fillGear(d) {
      const i = d.i;
      put(p.mainWords, amps(i.service_device_a) || "not given");
      put(p.plate[0], `${i.line_to_line_voltage_v}Y/${i.line_to_neutral_voltage_v} V service`);
      const gear = amps(i.service_equipment_limit_a) ? `${amps(i.service_equipment_limit_a)} gear` : "gear rating not given";
      const phases = blank(i.phase_conductor_size) ? "phase size not given" : `${i.phase_conductor_size} Cu${tall ? "" : " phases"}`;
      const neutral = blank(i.neutral_conductor_size) ? "neutral size not given" : `${i.neutral_conductor_size} Cu neutral`;
      // The phone's plate is narrow: a box left blank is said on its own, short, so it keeps its size.
      const tallPlate = blank(i.service_equipment_limit_a) ? "gear not given" : blank(i.phase_conductor_size) ? "phases not given" : `${gear} · ${phases}`;
      put(p.plate[1], tall ? tallPlate : `${gear} · ${phases} · ${neutral}`);
      const loads = i.loads || [];
      for (const b of p.breakers) {
        const ld = loads[b.n];
        if (!ld) continue;
        const va = `${num(ld.apparent_va)} VA`;
        // The bus letter beside each space already names a single-pole load's phase; the hatch says continuous.
        const what = String(ld.connection).endsWith("-N") ? loadName(ld).replace(/\s+[A-C]$/, "") : loadName(ld);
        const tag = /EH-1/.test(String(ld.source || "")) ? "EH-1 heat" : shortSource(ld.source) || ld.connection;
        if (b.one) { put(b.a, String(ld.connection).endsWith("-N") ? `${va}  ${what}` : `${va}  ${/EH-1/.test(String(ld.source || "")) ? "heat" : what} ${ld.connection}`); put(b.b, ""); }
        else if (b.c) { put(b.a, va); put(b.b, tag); put(b.c, String(ld.connection)); }
        else { put(b.a, va); put(b.b, what); }
      }
      // The three heat breakers stand out: they are what the knob moves.
      const heat = new Set(heatBanks(i));
      for (const h of p.heatBox || []) h.box.setAttribute("class", heat.has(h.n) ? "eq-device eq-device-on" : "eq-device");
      p.gear.setAttribute("class", `eq eq-panel st-${d.c.protection ? d.c.protection.state : "none"}`);
    }

    function fillTubes(d, frame) {
      const i = d.i;
      const vals = [
        ...d.phases.flatMap((q) => [q.floor, q.angled]),
        Number(d.terminalA), Number(d.adjustedA), Number(i.service_device_a), Number(i.service_equipment_limit_a),
        Number(d.neutralNeed), Number(d.neutralTerminalA), Number(d.hiA), Number(d.ceilingA),
      ].filter(Number.isFinite);
      const top = Math.max(...vals, 1);
      const max = Math.ceil((top * 1.06) / 50) * 50;
      const x = (a) => T.x0 + (Math.max(0, a) / max) * (T.x1 - T.x0);
      put(p.headWords, "The service conductors, each with its study load");
      put(p.legend, tall ? "Solid: with the phase angles. Hatched: added straight."
        : "Continuous at 125%. Solid: with the phase angles. Hatched: every current added straight.");
      // Rows.
      d.phases.forEach((q, k) => {
        const row = p.rows[k];
        if (q.angled === null) { attr(row.solid, { width: 0 }); attr(row.extra, { width: 0 }); put(row.v1, ""); return; }
        tween(row.solid, { width: Math.max(0, x(q.angled) - T.x0) }, frame);
        tween(row.extra, { x: x(q.angled), width: Math.max(0, x(q.floor) - x(q.angled)) }, frame);
        put(row.v1, two(q.angled));
        if (row.tag) row.tag.setAttribute("font-weight", d.heavy && d.heavy.ph === q.ph ? "700" : "600");
      });
      const nrow = p.rows[3];
      tween(nrow.solid, { width: Math.max(0, x(Number(d.neutralNeed)) - T.x0) }, frame);
      attr(nrow.extra, { width: 0 });
      put(nrow.v1, d.neutralNeed !== null ? two(d.neutralNeed) : "");

      // Phase limits: the wire at its terminals, the wire after adjustment, the main, and the gear when it differs.
      const top3 = T.rows[0] - T.th / 2 - 4, bottom3 = T.rows[2] + T.th / 2 + 4;
      const lims = [];
      if (d.terminalA !== null) lims.push({ a: Number(d.terminalA), short: `${d.terminalA} A wire at terminals`, text: tall ? `${d.terminalA} A wire at terminals` : `${d.terminalA} A ${i.phase_conductor_size} wire at its terminals` });
      if (d.adjustedA !== null) lims.push({ a: Number(d.adjustedA), short: `${d.adjustedA} A wire adjusted`, text: tall ? `${d.adjustedA} A wire adjusted` : `${d.adjustedA} A ${i.phase_conductor_size} wire after adjustment`, dashed: true });
      // A main or gear left out of the form has no line: nothing is guessed for it.
      if (!blank(i.service_device_a)) lims.push({ a: Number(i.service_device_a), text: `${num(i.service_device_a)} A main breaker`, main: true });
      if (!blank(i.service_equipment_limit_a) && Number(i.service_equipment_limit_a) !== Number(i.service_device_a)) lims.push({ a: Number(i.service_equipment_limit_a), text: `${num(i.service_equipment_limit_a)} A gear rating` });
      lims.sort((m, n) => m.a - n.a);
      const rowY = (n) => bottom3 + F.val + 2 + n * (F.val + 2);
      // Each limit's line runs from the phases down to its own words' row, so it passes every row above that.
      // Pick the row order and each label's side (right of its line or left) so no line runs through the
      // words of a row above its own and every label stays on the sheet; prefer the plain order (lowest
      // amps first) and the side away from the nearer edge. Widths are measured, as fitted.
      const lo = tall ? 12 : T.x0 - 30, hi = L.w - 10;
      const room = (lx, right) => (right ? lx - 4 - lo : hi - lx - 4);
      // Tried with each limit's full words, then its short words; failing both, the plan with fewest crossings.
      const plans = (key) => {
        const sized = lims.map((it, n) => {
          const lx = x(it.a), node = p.limits[n].words, text = it[key] || it.text;
          // The thumbnail draws no words: its widths are estimated.
          // Words squeezed past reading do not count as fitting: that side is taken at its full width, so it is refused.
          const measured = () => (node.getComputedTextLength ? node.getComputedTextLength() : text.length * F.val * 0.55);
          const w = (right) => { if (!node) return text.length * F.val * 0.55; setLabel(node, text, 0); const whole = measured(); setLabel(node, text, room(lx, right)); const fitted = measured(); return fitted < whole * 0.7 ? whole : fitted; };
          return { it, text, lx, wl: w(true), wr: w(false), natural: lx > T.x0 + (T.x1 - T.x0) * 0.55 };
        });
        let fewest = null;
        for (const order of permutations(sized.map((_, n) => n))) {
          for (let mask = 0; mask < 1 << sized.length; mask++) {
            const plan = order.map((n, r) => { const z = sized[n]; const right = (mask >> r) & 1 ? !z.natural : z.natural;
              const w = right ? z.wl : z.wr; const l = right ? z.lx - 4 - w : z.lx + 4; return { z, right, l, r: l + w }; });
            if (!plan.every((a) => a.l >= lo - 0.5 && a.r <= hi + 0.5)) continue;
            const crossings = plan.reduce((sum, a, r) => sum + plan.slice(r + 1).filter((b) => b.z.lx >= a.l - 3 && b.z.lx <= a.r + 3).length, 0);
            if (crossings === 0) return { plan, crossings };
            if (!fewest || crossings < fewest.crossings) fewest = { plan, crossings };
          }
        }
        return fewest;
      };
      const full = plans("text");
      const shortened = full && full.crossings === 0 ? full : plans("short");
      const chosen = [full, shortened].filter(Boolean).sort((m, n) => m.crossings - n.crossings)[0];
      const plan = chosen ? chosen.plan : lims.map((it) => ({ z: { it, text: it.text, lx: x(it.a) }, right: x(it.a) > T.x0 + (T.x1 - T.x0) * 0.55 }));
      p.limits.forEach((l, slot) => {
        const a = plan[slot];
        if (!a) { attr(l.line, { visibility: "hidden" }); put(l.words, ""); return; }
        const { it, lx } = a.z;
        const ly = rowY(slot);
        attr(l.line, { x1: lx, x2: lx, y1: top3, y2: ly - F.val + 4, visibility: "visible", "stroke-dasharray": it.dashed ? "5 3" : null, "stroke-width": it.main ? 2.6 : 1.8 });
        // Every label reads to the left of its own line, one row lower for each line further right: a line
        // further left stops on a row above, and one further right passes to the right of the words.
        if (l.words) {
          attr(l.words, { x: a.right ? lx - 4 : lx + 4, y: ly, "text-anchor": a.right ? "end" : "start" });
          setLabel(l.words, a.z.text, room(lx, a.right));
        }
      });
      // The neutral's own limit, and how its requirement was set.
      const nl = d.neutralLeast ? Number(String(d.neutralLeast).replace(/[^\d.]/g, "")) : null;
      if (nl !== null) attr(p.neutralLimit, { x1: x(nl), x2: x(nl), y1: T.n - T.th / 2 - 3, y2: T.n + T.th / 2 + 3, visibility: "visible" });
      else attr(p.neutralLimit, { visibility: "hidden" });
      if (p.neutralWords[0]) {
        const ny = T.n + T.th / 2 + F.val + 5;
        attr(p.neutralWords[0], { x: T.x0, y: ny });
        attr(p.neutralWords[1], { x: T.x0, y: ny + F.note + 4 });
        setLabel(p.neutralWords[0], nl !== null ? `${d.neutralLeast} ${i.neutral_conductor_size} neutral against ${num(d.neutralNeed)} A added straight` : "", T.x1 - T.x0 + (tall ? 70 : 90));
        setLabel(p.neutralWords[1], "The heat is line to line: it puts nothing on the neutral.", T.x1 - T.x0 + (tall ? 70 : 90));
      }
      // Ruler under the neutral.
      clear(p.axis); clear(p.axisWords);
      p.axis.append(svg("line", { x1: T.x0, y1: T.axis, x2: T.x1, y2: T.axis, class: "dim-line" }));
      // On a phone the conductors turn up just under the ruler, so its figures sit above it and its ticks hang below.
      const below = !tall;
      // Every 50 A while the figures have room beside each other, then every 100, 200 and so on.
      const least = num(max).length * F.note * 0.56 + 10;
      const every = [50, 100, 200, 500, 1000, 2000, 5000].find((s) => (s / max) * (T.x1 - T.x0) >= least) || max;
      for (let v = 0; v <= max; v += every) {
        p.axis.append(svg("line", { x1: x(v), y1: below ? T.axis - 4 : T.axis, x2: x(v), y2: T.axis + 4, class: "dim-line" }));
        if (!thumb) label(p.axisWords, num(v), { x: x(v), y: below ? T.axis + 18 : T.axis - 5, size: F.note, anchor: "middle", cls: "t-note" });
      }
      if (!thumb) label(p.axisWords, "A", { x: T.x1 + 18, y: below ? T.axis + 5 : T.axis - 5, size: F.note, cls: "t-note" });

      // The main's window: at least what the heaviest phase needs, at most what the wire and gear allow. Between
      // the need with the angles and the straight sum it is hatched: a main there reads MARGINAL.
      const W = p.window;
      clear(W.main);
      if (d.loA !== null && d.hiA !== null && d.ceilingA !== null) {
        const closed = d.loA > d.ceilingA;
        const lo = Math.min(d.loA, d.ceilingA), hi = Math.max(d.loA, d.ceilingA);
        const sure = Math.min(d.hiA, d.ceilingA);
        attr(W.band, { x: x(d.hiA), width: Math.max(0, x(d.ceilingA) - x(d.hiA)), visibility: !closed && d.hiA < d.ceilingA ? "visible" : "hidden" });
        attr(W.over, closed ? { x: x(lo), width: Math.max(0, x(hi) - x(lo)), fill: "url(#hatch-fail)", visibility: "visible" }
          : { x: x(d.loA), width: Math.max(0, x(sure) - x(d.loA)), fill: "url(#hatch-hold)", visibility: d.loA < sure ? "visible" : "hidden" });
        attr(W.edge, { x: x(lo), width: Math.max(0, x(hi) - x(lo)), visibility: "visible" });
        const n = d.mainNeed;
        const least = n.minimum ? `${n.lo} or more (the service minimum)` : n.lo === n.hi ? `${n.lo} or more` : `${n.lo} or more (${n.hi} added straight)`;
        if (tall) put(W.words, closed ? `No main fits: needs ${n.lo}, allowed ${d.ceiling}` : `Main: ${n.lo} to ${d.ceiling}${n.lo !== n.hi && !n.minimum ? `, ${n.hi} straight` : ""}`);
        else put(W.words, closed ? `No main fits: needs ${n.lo} even with the angles, wire and gear allow ${d.ceiling}`
          : `The main has to be ${least} and ${d.ceiling} or less`);
        // The main itself, a breaker on the window at its rating, in its check's state.
        const mx = x(Number(i.service_device_a));
        W.main.append(svg("line", { x1: mx, y1: T.window - 4, x2: mx, y2: T.window + 24, class: "gauge-tick", "stroke-width": 3 }));
        stateShape(W.main, d.c.protection ? d.c.protection.state : "none", { x: mx + 13, y: T.window + 10, size: 14 });
      } else {
        [W.band, W.over, W.edge].forEach((n) => attr(n, { visibility: "hidden" }));
        put(W.words, d.c.protection ? d.c.protection.detail : "");
      }
    }

    function fillChecks(d) {
      if (p.thumbVerdict) p.thumbVerdict.update({ state: d.state, figure: d.printed ? d.printed.lo : "" });
      if (!p.checks.length) return;
      const k = d.c;
      // "150 A against 149.09 A to 165.19 A": what the wire has, against the need with the angles to added straight.
      const vs = (c) => { const n = need(c.detail); return n ? `${pair(c.detail)[0]} against ${needWords(n)}` : pair(c.detail).join(" against ") || c.detail; };
      const main = d.mainNeed && d.ceiling ? `${num(d.i.service_device_a)} A main: needs ${needWords(d.mainNeed)}, wire and gear allow ${d.ceiling}`
        : `Main breaker: ${k.protection ? k.protection.detail : ""}`;
      // On a phone each row is a tag, what it has and what it needs; the window above says what is allowed.
      const short = L.checks.short;
      const needs = (c) => { const n = need(c.detail); const have = pair(c.detail); return `${have[0] || ""}: needs ${n ? needWords(n) : have[1] || ""}`; };
      const rows = [
        k.terminals && { s: k.terminals.state, a: short ? `Terminals ${needs(k.terminals)}` : `Wire at its terminals: ${vs(k.terminals)}` },
        k.adjusted && { s: k.adjusted.state, a: short ? `Adjusted ${needs(k.adjusted)}` : `Wire after adjustment: ${vs(k.adjusted)}` },
        k.protection && { s: k.protection.state, a: short && d.mainNeed ? `Main ${num(d.i.service_device_a)} A: needs ${needWords(d.mainNeed)}` : main },
        k.neutral && { s: k.neutral.state, a: short ? `Neutral ${needs(k.neutral)}` : `Neutral: ${vs(k.neutral)}` },
      ].filter(Boolean);
      const rest = [k.grounded, k.interrupting, k.sccr].filter(Boolean);
      const restState = worst(rest.map((c) => c.state)) || "none";
      if (rest.length) rows.push({ s: restState, a: short ? `Grounded, interrupting, SCCR: ${STATE_WORDS[restState]}` : `Grounded conductor, interrupting rating, SCCR: ${STATE_WORDS[restState]}` });
      for (const h of d.holds) rows.push({ s: "hold", a: h.name });
      p.checks.forEach((c, n) => {
        clear(c.mark);
        const r = rows[n];
        if (!r) { setLabel(c.a, ""); return; }
        stateShape(c.mark, r.s, { x: L.checks.x + 9, y: c.y, size: 18 });
        setLabel(c.a, r.a);
      });
    }

    return (frame) => {
      const i = frame.inputs;
      const key = JSON.stringify([(i.loads || []).map((l) => [l.connection, l.classification, l.source]), i.line_to_line_voltage_v]);
      if (key !== shape) { p = makeParts(frame); shape = key; }
      const d = read(frame);
      fillGear(d);
      fillTubes(d, frame);
      fillChecks(d);
      root.setAttribute("data-state", d.state);
    };
  },
};

// ---------- the home page's thumbnail ----------
// One bold subject and the card's figure, on the kit's shared frame (kit/thumb.js), with no other words.
import * as T from "../kit/thumb.js";

function thumbPicture(root, headline) {
  const t = T.frame(root), d = T.draw(t.art);
  // The service: its gear with the main at the top, and each phase's load against the main.
  d("rect", { x: 26, y: 18, width: 120, height: 176, rx: 3, style: T.ink(3, "#e3eaf3") });
  T.breakerFace(t.art, { x: 62, y: 28, w: 48, h: 50 });
  for (let k = 0; k < 4; k++) for (const x of [40, 98]) d("rect", { x, y: 92 + k * 24, width: 34, height: 16, rx: 2, style: T.ink(2, "#fff") });
  const bars = T.group(t.art, {});
  return (f) => {
    T.clear(bars);
    // The phase loads with their phase angles, as a panel schedule shows them (the tool also gives the
    // straight sum as the safe bound; the full-size picture shows both).
    const loads = T.maybe(f.result, ["answer", "phase_pre_adjustment_with_angles_a"], null) || T.pick(f.result, "answer.phase_pre_adjustment_floors_a");
    const main = T.n(f.inputs.service_device_a);
    const values = ["A", "B", "C"].map((p) => T.n(loads[p]));
    const scale = Math.max(main, ...values) * 1.12 || 1;
    values.forEach((v, k) => T.bar(bars, { x: 176, y: 34 + k * 54, w: 280, h: 36, value: v, limit: main, scale, state: v > main ? "fail" : "pass" }));
    t.figure(`${T.num(values[0], { digits: 2 })} A`, headline(f).state);
  };
}
