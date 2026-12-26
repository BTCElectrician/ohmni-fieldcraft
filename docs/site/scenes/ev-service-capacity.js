// EV 1, chargers on the service you have.
// What to see: the building's own recorded month sitting under its service limit, the room the tool leaves
// between the load as counted and that limit, and the parking stalls that room buys, in full with no
// management or at the least amps each under an energy management system.
// The decision: how many chargers to promise the owner on this service, and whether an energy management
// system, or a bigger service, is what earns the count.
// Every number on this drawing is an input or is read out of the ev-service-capacity tool's own result.

import {
  svg, group, clear, pick, maybe, numberIn, check, worst, num, label, setLabel, attr, tween, dimension,
  stateShape, stateMark,
} from "../kit/stage.js";

const CHARGER_AMPS = [16, 24, 32, 40, 48, 64, 80];
const STALLS = 60;
// The same patterns as docs/site/choices.json "alternatives" for ev-service-capacity.
const OPTION_CHECKS = [/chargers, no management, against the limit$/, /chargers managed at .+ against the limit$/];
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

// ---------- reading the tool's answer ----------

const firstAmps = (text) => (String(text).match(/^[\d,]+(?:\.\d+)? A/) || [""])[0];

function read(frame) {
  const i = frame.inputs;
  const r = frame.result;
  const a = pick(r, "answer");
  const wanted = Number(i.chargers_wanted);
  const minAmps = Number(i.min_amps_per_charger);
  const out = { wanted, minAmps, chargerAmps: Number(maybe(i, ["charger", "nameplate_input_amps"], NaN)) };
  out.fitNo = numberIn(pick(a, ["fit with no management"]));
  const managed = maybe(a, ["fit with management"], null);
  // "not worked: give min_amps_per_charger, ..." when the least each keeps is not given.
  out.fitMgd = managed && /^\d/.test(managed) ? numberIn(managed) : null;
  out.managedWords = (managed || "").replace("give min_amps_per_charger, ", "it needs ");   // the tool's reason, without its input's name
  const sp = pick(a, ["energy management setpoint"]);
  out.setpoint = firstAmps(sp);
  out.share = (sp.match(/about ([\d,.]+ A) each/) || [])[1] || "";
  out.shareA = out.share ? numberIn(out.share) : null;
  const serviceKey = Object.keys(a).find((k) => /^service .* no management$/.test(k));
  out.service = serviceKey ? a[serviceKey] : "";
  out.counted = pick(a, ["each charger counted"]);
  out.existing = firstAmps(pick(a, ["existing load"]));
  out.existingA = numberIn(out.existing);
  const lim = pick(a, ["limit"]);
  out.limitA = numberIn(lim);
  out.limit = firstAmps(lim);
  out.limitWhy = lim.split(", ").slice(1).join(", ");
  out.ratingA = Number(maybe(i, ["existing", "rating_amps"], NaN));
  const peak = maybe(a, ["meter data: peak"], "");
  out.peak = firstAmps(peak);
  out.peakA = peak ? numberIn(peak) : null;
  out.peakWhen = (peak.match(/, at (\d{4}-\d\d-\d\d \d\d:\d\d)/) || [])[1] || "";
  out.highest = firstAmps(maybe(a, ["meter data: highest phase"], ""));
  const demand = maybe(r, ["steps"], []).find((s) => s.label === "Meter data: Highest 15 minute demand");
  out.demand = demand ? String(demand.result) : "";
  out.demandV = demand ? numberIn(demand.result) : null;
  const room = maybe(r, ["steps"], []).find((s) => s.label === "Room left for chargers");
  out.room = room ? String(room.result) : "";
  const covers = maybe(r, ["steps"], []).find((s) => s.label === "Meter data: Calendar time the data covers");
  out.covers = covers ? String(covers.result) : "";
  // The two counts the owner asked about, checked against the limit, each with its own total.
  const checks = (r.checks || []).filter((c) => !/^Meter data:/.test(c.name));
  const no = checks.find((c) => / no management, against the limit$/.test(c.name));
  const mg = checks.find((c) => / managed at .* against the limit$/.test(c.name));
  out.no = no ? { state: no.state, total: firstAmps(no.detail), totalA: numberIn(no.detail), detail: no.detail } : null;
  out.mg = mg ? { state: mg.state, total: firstAmps(mg.detail), totalA: numberIn(mg.detail), detail: mg.detail } : null;
  out.meterDoubts = (r.checks || []).filter((c) => /^Meter data:/.test(c.name) && c.state !== "pass");
  // The page's own rule (choices.json "alternatives" for this tool): the two counts are options for one
  // answer. When only an option failed, another passed and nothing else is open, the answer stands.
  const all = r.checks || [];
  const isOption = (c) => OPTION_CHECKS.some((re) => re.test(c.name));
  const failed = all.filter((c) => c.state === "fail");
  out.optionOnly = failed.length > 0 && !all.some((c) => c.state === "hold" || c.state === "marginal") &&
    failed.every(isOption) && all.some((c) => c.state === "pass" && isOption(c));
  out.state = out.optionOnly ? "hold" : worst(all.map((c) => c.state)) || "none";
  out.transformer = /through a transformer/.test(String((maybe(r, ["steps"], []).find((s) => s.label === "Where it sits") || {}).substitution || ""));
  out.chargerVolts = maybe(i, ["charger", "volts"], "");
  out.serviceVolts = maybe(i, ["existing", "volts"], "");
  return out;
}

// A text's width at a size, as an estimate for placing words in clear space (the label check measures the real one).
const textWidth = (text, size) => String(text).length * size * 0.56;

const plural = (n, one, many) => `${num(n)} ${n === 1 ? one : many}`;

// "2026-07-16 15:00" reads "Jul 16, 15:00": the recorder's own clock, as written.
function when(stamp) {
  const m = String(stamp).match(/^\d{4}-(\d\d)-(\d\d)(?: (\d\d:\d\d))?/);
  if (!m) return String(stamp);
  return `${MONTHS[Number(m[1]) - 1]} ${Number(m[2])}${m[3] ? `, ${m[3]}` : ""}`;
}

// ---------- layout ----------
// Wide: the recorded month at the top left on one amp scale with the two totals beside it; the garage
// under it, 60 stalls drawn to one scale (a 9 by 18 foot stall), two rows either side of the charger island.
// Tall: the same month and totals at the top, the garage turned on end below, its brackets beside it.

const WIDE = {
  w: 1000, h: 672,
  chart: { x0: 70, x1: 590, top: 66, base: 300 }, cols: { x: [646, 818], w: 108 },
  share: { top: 380, base: 432 },
  lot: { x: 70, y: 448, pitch: 30, depth: 60, island: 16, across: "x" },
  noteY: [], panel: { x: 22, w: 38 },
  font: { head: 18, val: 16, note: 15, fine: 14, big: 24 },
};
// On a 390 px phone the sheet draws at about 0.71: fine and note at 16 read as 11.3 px, values at 19 as 13.4 px.
const TALL = {
  w: 480, h: 1350,
  chart: { x0: 50, x1: 292, top: 70, base: 304 }, cols: { x: [306, 394], w: 74 },
  lot: { x: 72, y: 430, pitch: 30, depth: 60, island: 16, across: "y" },
  noteY: [],
  font: { head: 20, val: 19, note: 16, fine: 16, big: 22 },
};

const STYLE = `
.ev1 .chart-frame { fill: #fff; stroke: var(--rule); stroke-width: 1; }
.ev1 .chart-grid { stroke: var(--grid); stroke-width: 1; }
.ev1 .trace { fill: color-mix(in srgb, var(--ink-2) 30%, #fff); stroke: var(--ink-2); stroke-width: 0.8; stroke-linejoin: round; }
.ev1 .room { fill: color-mix(in srgb, var(--amber) 22%, #fff); }
.ev1 .ln-limit { stroke: var(--ink); stroke-width: 3; }
.ev1 .ln-rating { stroke: var(--ink-2); stroke-width: 1.4; stroke-dasharray: 7 4; }
.ev1 .ln-existing { stroke: var(--ink-2); stroke-width: 1.6; stroke-dasharray: 3 3; }
.ev1 .peak-dot { fill: var(--ink); stroke: #fff; stroke-width: 1.5; }
.ev1 .col-existing { fill: color-mix(in srgb, var(--ink-2) 30%, #fff); stroke: var(--ink-2); stroke-width: 1.2; }
.ev1 .col-ev { fill: var(--amber); stroke: #a86d00; stroke-width: 1.4; }
.ev1 .col-ev.managed { fill: color-mix(in srgb, var(--amber) 55%, #fff); stroke-dasharray: 4 2.5; }
.ev1 .col-over { stroke: var(--fail); stroke-width: 1.4; }
.ev1 .col-break { fill: var(--sheet); stroke: var(--ink-2); stroke-width: 1.2; }
.ev1 .lot-paving { fill: color-mix(in srgb, var(--alum) 16%, #fff); }
.ev1 .stall-line { stroke: var(--ink-2); stroke-width: 1.2; }
.ev1 .island { fill: #e9eef4; stroke: var(--ink-2); stroke-width: 1.2; }
.ev1 .island-run { stroke: var(--ink-2); stroke-width: 2; }
.ev1 .car-body { fill: #fff; stroke: var(--ink-2); stroke-width: 1.3; }
.ev1 .car-glass { fill: color-mix(in srgb, var(--ink-2) 45%, #fff); }
.ev1 .car.full .car-body { fill: color-mix(in srgb, var(--amber) 62%, #fff); stroke: #8a5a00; }
.ev1 .car.managed .car-body { fill: color-mix(in srgb, var(--amber) 16%, #fff); stroke: #a86d00; stroke-dasharray: 3 1.6; }
.ev1 .car.idle .car-body { stroke-dasharray: 3 2; fill: var(--sheet); }
.ev1 .car.idle .car-glass { fill: color-mix(in srgb, var(--ink-2) 18%, #fff); }
.ev1 .ped { fill: #fff; stroke: var(--ink); stroke-width: 1.3; }
.ev1 .ped.on { fill: var(--amber); }
.ev1 .ped.spare { fill: none; stroke: var(--ink-2); stroke-dasharray: 2 2; }
.ev1 .cable { stroke: #c98400; stroke-width: 2.2; fill: none; stroke-linecap: round; }
.ev1 .cable.managed { stroke-dasharray: 3 2.4; }
.ev1 .x-mark { stroke: var(--fail); stroke-width: 2; stroke-linecap: round; }
.ev1 .bracket { stroke: var(--ink); stroke-width: 1.6; fill: none; }
.ev1 .bracket.managed { stroke-dasharray: 5 3; }
.ev1 .bracket.over { stroke: var(--fail); }
.ev1 .wanted-line { stroke: var(--blue); stroke-width: 1.6; stroke-dasharray: 6 4; }
.ev1 .wanted-words { fill: var(--blue); font-weight: 600; }
.ev1 .ln-floor { stroke: var(--blue); stroke-width: 1.4; stroke-dasharray: 5 3; }
.ev1 .share-curve { stroke: #a86d00; stroke-width: 2; fill: none; stroke-linejoin: round; }
.ev1 .share-now { fill: var(--amber); stroke: var(--ink); stroke-width: 1.6; }
.ev1 .t-floor { fill: var(--blue); font-weight: 600; }
.ev1 .t-over { fill: var(--fail); font-weight: 600; }
.ev1 .t-ev { fill: #7a4a00; font-weight: 600; }
.ev1 .t-halo { paint-order: stroke; stroke: #fff; stroke-width: 4px; stroke-linejoin: round; }
.ev1 .word-plate { fill: #fff; }
.stage-thumb .ev1 .fine-only { display: none; }
`;

// ---------- drawing pieces ----------

// A generic car seen from above, nose toward the island: body, windscreen, rear glass. No maker's shape.
function car(parent, { x, y, w, h, nose }) {
  const g = group(parent, { class: "car" });
  g.append(svg("rect", { x, y, width: w, height: h, rx: Math.min(w, h) * 0.22, class: "car-body" }));
  const long = h > w;   // the car's length runs along y
  const L = long ? h : w, W = long ? w : h;
  const at = (along, across, len, wid) => (long
    ? { x: x + across, y: nose < 0 ? y + along : y + h - along - len, width: wid, height: len }
    : { x: nose < 0 ? x + along : x + w - along - len, y: y + across, width: len, height: wid });
  g.append(svg("rect", { ...at(L * 0.2, W * 0.14, L * 0.14, W * 0.72), rx: 1.5, class: "car-glass" }));
  g.append(svg("rect", { ...at(L * 0.74, W * 0.18, L * 0.1, W * 0.64), rx: 1.5, class: "car-glass" }));
  return g;
}

export default {
  tool: "ev-service-capacity",
  question: "How many chargers fit on the service that is already there?",
  size: [WIDE.w, WIDE.h],
  tall: [TALL.w, TALL.h],
  thumbView: T.THUMB.view,
  // The count with no management is one of two options for the answer (choices.json "alternatives"): when
  // it fails and the managed count passes with nothing else open, the answer is MANAGED ONLY, a HOLD.
  softer: [{ check: / no management, against the limit$/, atLeast: "hold",
    reason: "An option for the answer, not the answer: when the managed count passes, the chargers fit with energy management, so the page holds rather than fails." }],
  knobs: [
    { path: "chargers_wanted", label: "Chargers the owner wants", short: "Chargers", unit: "", min: 1, max: 60, step: 1 },
    { path: "charger.nameplate_input_amps", label: "Each charger's input", short: "Charger", unit: "A", options: CHARGER_AMPS },
    { path: "min_amps_per_charger", label: "Least each car keeps when managed", short: "Least each", unit: "A", min: 6, max: 40, step: 1 },
  ],
  sweep: {
    path: "chargers_wanted", label: "Chargers wanted", unit: "chargers", unitOne: "charger", min: 1, max: 60, step: 1,
    y: (frame) => read(frame).shareA,
    yLabel: "Each car's share under the setpoint", yUnit: "A",
    limit: (frame) => Number(frame.inputs.min_amps_per_charger),
    limitLabel: "Least each keeps",
    state: (frame) => { const d = read(frame); return d.mg ? d.mg.state : "none"; },
  },

  headline(frame) {
    const d = read(frame);
    // Both counts first, as they are and managed, then what they mean for the number wanted.
    const mgd = d.fitMgd === null ? d.fitNo : d.fitMgd;
    // Managed not worked (no least amps each given): only the count as they are, and the tool's reason.
    const value = d.fitMgd === null ? num(d.fitNo) : `${num(d.fitNo)} / ${num(mgd)}`;
    const w = num(d.wanted);
    let says;
    const all = d.wanted === 1 ? "The one wanted fits" : `All ${w} wanted fit`;
    if (d.fitNo >= d.wanted) says = `${all} as ${d.wanted === 1 ? "it is" : "they are"}${d.no ? `: ${d.no.total} on the ${d.limit} limit` : ""}.`;
    else if (mgd >= d.wanted) says = `${all}, but only with energy management: ${d.mg ? d.mg.total : ""} on the ${d.limit} limit, ` +
      `set to ${d.setpoint} at most. As ${d.wanted === 1 ? "it is, it" : `they are, ${w}`} would put ${d.no ? d.no.total : "more"} on it.`;
    else if (d.fitMgd === null) says = `Not all ${w} as they are: ${num(d.wanted - d.fitNo)} have no room.`;
    else says = `Not all ${w}: even managed at ${num(d.minAmps)} A each, ${num(d.wanted - mgd)} have no room. As they are, ${num(d.fitNo)} fit.`;
    const counts = d.fitMgd === null ? `${num(d.fitNo)} as they are; managed ${d.managedWords}.` : `${num(d.fitNo)} as they are, ${num(mgd)} managed.`;
    return { value, unit: "fit", says: `${counts} ${says}`, state: d.state, word: d.optionOnly ? "MANAGED ONLY" : undefined };
  },

  caption(frame) {
    const d = read(frame);
    const trace = d.demand && d.peak ? ` The grey trace is the recorder's readings, scaled so its highest window, ${d.demand}, sits at the tool's ${d.peak}.` : "";
    const xf = d.transformer ? ` The ${d.chargerVolts} V chargers sit behind a transformer the tool assumes and does not check.` : "";
    return `Stalls to one scale (9 by 18 foot); cars are generic. Solid cars charge in full, dashed only under management, struck have no room. ` +
      `The share strip's dots are the tool's own runs.${trace} Every other line and figure is the tool's.${xf}`;
  },

  describe(frame) {
    const d = read(frame);
    const parts = [`The building's recorded month peaks at ${d.peak || "a figure the tool did not give"} on the average phase${d.peakWhen ? ` on ${when(d.peakWhen)}` : ""}.`,
      `Existing load as counted ${d.existing}, against a limit of ${d.limit}${d.limitWhy ? `, ${d.limitWhy}` : ""}. Room left ${d.room || "none"}.`];
    if (d.no) parts.push(`With no management ${d.fitNo} chargers fit; all ${d.wanted} would total ${d.no.total}, ${d.no.state.toUpperCase()}.`);
    if (d.mg) parts.push(`Managed at ${d.minAmps} A each, ${d.fitMgd} fit; ${d.wanted} total ${d.mg.total}, ${d.mg.state.toUpperCase()}.`);
    else if (d.fitMgd === null && d.managedWords) parts.push(`Managed count ${d.managedWords}.`);
    if (d.share) parts.push(`Energy management setpoint ${d.setpoint} at most, about ${d.share} each with all ${d.wanted} charging.`);
    if (d.service) parts.push(`With no management the full count needs ${d.service}.`);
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
    root.setAttribute("class", "stage-root ev1");
    root.append(svg("style", { text: STYLE }));
    const layer = {
      chart: group(root, { class: "ev1-chart" }),
      cols: group(root, { class: "ev1-cols" }),
      lot: group(root, { class: "ev1-lot" }),
      words: group(root, { class: "ev1-words" }),
    };
    const words = (parent, text, o) => (thumb && !o.keep ? null : label(parent, text, o));
    const put = (node, text, max) => { if (node) setLabel(node, text, max); };
    const C = L.chart;
    let scaleTop = 1;
    const y = (amps) => C.base - (Math.max(0, amps) / scaleTop) * (C.base - C.top);

    // ----- the month on the recorder -----
    layer.chart.append(svg("rect", { x: C.x0, y: C.top, width: C.x1 - C.x0, height: C.base - C.top, class: "chart-frame" }));
    const grid = group(layer.chart, { class: "chart-grid-g" });
    const room = svg("rect", { x: C.x0, y: 0, width: L.cols.x[1] + L.cols.w - C.x0, height: 0, class: "room" });
    layer.chart.append(room);
    const trace = svg("path", { class: "trace" });
    layer.chart.append(trace);
    const ticks = group(layer.words, { class: "fine-only" });
    const lines = {
      rating: svg("line", { class: "ln-rating" }),
      existing: svg("line", { class: "ln-existing" }),
      limit: svg("line", { class: "ln-limit" }),
    };
    layer.chart.append(lines.rating, lines.existing, lines.limit);
    const peakDot = svg("circle", { r: 3.6, class: "peak-dot" });
    layer.chart.append(peakDot);

    const head = words(layer.words, "", { x: tall ? 16 : C.x0, y: 24, size: F.head, cls: "t-name", max: tall ? L.w - 32 : C.x1 - C.x0 + 330, keep: true });
    const sub = words(layer.words, "", { x: tall ? 16 : C.x0, y: 46, size: F.note, cls: "t-note", max: tall ? L.w - 32 : C.x1 - C.x0 });
    // Behind the words that can stand over the recording, so its spikes don't run through the figures.
    const plates = [0, 1, 2].map(() => { const n = svg("rect", { class: "word-plate", visibility: "hidden" }); layer.words.append(n); return n; });
    const limitWords = words(layer.words, "", { x: C.x0 + 8, size: F.val, cls: "t-val dim-words", max: C.x1 - C.x0 - 16 });  // haloed over the grid
    const ratingWords = words(layer.words, "", { x: C.x1 - 8, size: F.fine, anchor: "end", cls: "t-note t-halo", max: 200 });
    const roomWords = words(layer.words, "", { x: C.x0 + 8, size: F.val, cls: "t-ev", max: C.x1 - C.x0 - 16, keep: true });
    const setWords = words(layer.words, "", { x: C.x0 + 8, size: F.note, cls: "t-note", max: C.x1 - C.x0 - 16 });
    const existWords = words(layer.words, "", { x: C.x0 + 8, size: F.note, cls: "t-note", max: C.x1 - C.x0 - 16 });
    const unitWords = words(layer.words, "amps", { x: C.x0 - 6, y: C.top - 3, size: F.fine, anchor: "end", cls: "t-note" });

    // ----- the two totals on the same amp scale -----
    const cols = [0, 1].map((k) => {
      const x = L.cols.x[k], w = L.cols.w;
      const g = group(layer.cols, { "data-keep-clear": k ? "the managed column" : "the no-management column" });
      const base = svg("rect", { x, width: w, class: "col-existing" });
      const ev = svg("rect", { x, width: w, class: `col-ev ${k ? "managed" : ""}`.trim() });
      const over = svg("rect", { x, width: w, class: "col-over", fill: "url(#hatch-fail)" });
      const brk = svg("path", { class: "col-break" });
      g.append(base, ev, over, brk);
      const total = words(layer.words, "", { x: x + w / 2, size: tall ? F.val : F.big * 0.82, anchor: "middle", cls: "t-big t-halo", max: w + (tall ? 14 : 50), keep: true });
      const mark = group(layer.words, {});
      const name = tall
        ? [words(layer.words, k ? "Managed" : "As is", { x: x + w / 2, y: C.base + 18, size: F.note, anchor: "middle", cls: "t-val", max: w + 12 }),
          words(layer.words, "", { x: x + w / 2, y: C.base + 36, size: F.fine, anchor: "middle", cls: "t-note", max: w + 12 })]
        : [words(layer.words, k ? "Managed" : "No management", { x: x + w / 2, y: C.base + 18, size: F.val, anchor: "middle", cls: "t-val", max: w + 50 }),
          words(layer.words, "", { x: x + w / 2, y: C.base + 35, size: F.note, anchor: "middle", cls: "t-note", max: w + 50 })];
      return { x, w, base, ev, over, brk, total, mark, name };
    });

    // ----- the garage from above -----
    const P = L.lot;
    const cols30 = STALLS / 2;
    const lotLen = cols30 * P.pitch;
    const across = P.depth * 2 + P.island;
    const lotBox = P.across === "x" ? { x: P.x, y: P.y, w: lotLen, h: across } : { x: P.x, y: P.y, w: across, h: lotLen };
    const lotArea = group(layer.lot, { "data-keep-clear": "the garage" });
    lotArea.append(svg("rect", { x: lotBox.x - 4, y: lotBox.y - 4, width: lotBox.w + 8, height: lotBox.h + 8, class: "lot-paving" }));
    // Island along the middle, the charger run inside it.
    const isl = P.across === "x" ? { x: P.x, y: P.y + P.depth, w: lotLen, h: P.island } : { x: P.x + P.depth, y: P.y, w: P.island, h: lotLen };
    lotArea.append(svg("rect", { x: isl.x, y: isl.y, width: isl.w, height: isl.h, rx: 2, class: "island" }));
    const run = svg("line", { class: "island-run" });
    lotArea.append(run);
    // Stall lines.
    for (let c = 0; c <= cols30; c++) {
      const s = c * P.pitch;
      if (P.across === "x") {
        lotArea.append(svg("line", { x1: P.x + s, y1: P.y, x2: P.x + s, y2: P.y + P.depth, class: "stall-line" }));
        lotArea.append(svg("line", { x1: P.x + s, y1: P.y + P.depth + P.island, x2: P.x + s, y2: P.y + across, class: "stall-line" }));
      } else {
        lotArea.append(svg("line", { x1: P.x, y1: P.y + s, x2: P.x + P.depth, y2: P.y + s, class: "stall-line" }));
        lotArea.append(svg("line", { x1: P.x + P.depth + P.island, y1: P.y + s, x2: P.x + across, y2: P.y + s, class: "stall-line" }));
      }
    }
    // Each stall: its place, the car's box, its pedestal at the island and the cable to the car's nose.
    // Stalls fill left to right (top to bottom on a phone), alternating sides, so a count reads as a length.
    const stalls = [];
    for (let k = 0; k < STALLS; k++) {
      const c = Math.floor(k / 2), side = k % 2;
      const s = c * P.pitch;
      const cw = P.pitch * 0.64, cl = P.depth * 0.8;
      let box, ped, nose, plug;
      if (P.across === "x") {
        const x = P.x + s + (P.pitch - cw) / 2;
        const top = side === 0;
        box = { x, y: top ? P.y + P.depth - cl - 3 : P.y + P.depth + P.island + 3, w: cw, h: cl };
        nose = top ? 1 : -1;
        const py = top ? isl.y + 2 : isl.y + isl.h - 7;
        ped = { x: P.x + s + P.pitch / 2 - 3, y: py, w: 6, h: 5 };
        plug = [[ped.x + 3, top ? py : py + 5], [ped.x + 3, top ? box.y + box.h - 2 : box.y + 2]];
      } else {
        const yy = P.y + s + (P.pitch - cw) / 2;
        const left = side === 0;
        box = { x: left ? P.x + P.depth - cl - 2 : P.x + P.depth + P.island + 2, y: yy, w: cl, h: cw };
        nose = left ? 1 : -1;
        const px = left ? isl.x + 1.5 : isl.x + isl.w - 6.5;
        ped = { x: px, y: P.y + s + P.pitch / 2 - 2.5, w: 5, h: 5 };
        plug = [[left ? px : px + 5, ped.y + 2.5], [left ? box.x + box.w - 2 : box.x + 2, ped.y + 2.5]];
      }
      const g = group(lotArea, { class: "stall" });
      stalls.push({ g, box, ped, nose, plug, c, side });
    }

    // Feed into the island: from the panel at its head.
    const panel = P.across === "x"
      ? { x: L.panel.x, y: isl.y + isl.h / 2 - 16, w: L.panel.w, h: 32 }
      : { x: isl.x + isl.w / 2 - 15, y: P.y - 34, w: 30, h: 26 };
    const pg = group(layer.lot, {});
    if (P.across === "x" && !thumb) {
      label(layer.words, "EV", { x: panel.x + panel.w / 2, y: panel.y - 22, size: F.fine, anchor: "middle", cls: "t-note" });
      label(layer.words, "panel", { x: panel.x + panel.w / 2, y: panel.y - 8, size: F.fine, anchor: "middle", cls: "t-note" });
    }
    pg.append(svg("rect", { x: panel.x, y: panel.y, width: panel.w, height: panel.h, class: "sym-body sym-gear" }));
    pg.append(svg("line", { x1: panel.x + panel.w / 2, y1: panel.y + 5, x2: panel.x + panel.w / 2, y2: panel.y + panel.h - 5, class: "sym-line sym-bus-thin" }));
    if (P.across === "x") attr(run, { x1: panel.x + panel.w, y1: isl.y + isl.h / 2, x2: P.x + lotLen - 4, y2: isl.y + isl.h / 2 });
    else attr(run, { x1: isl.x + isl.w / 2, y1: panel.y + panel.h, x2: isl.x + isl.w / 2, y2: P.y + lotLen - 4 });

    const marks = group(layer.words, {});
    // Wide: the share strip's title shares a row with the count wanted, each kept in its own clear space.
    // Tall: the garage's title over it.
    const lotHead = words(layer.words, "", P.across === "x"
      ? { x: P.x, y: L.share.top - 12, size: F.val, cls: "t-name", max: 880, keep: true }
      : { x: 16, y: P.y - 50, size: F.head, cls: "t-name", max: L.w - 32, keep: true });

    let shape = null;

    // ----- wide only: each car's share with that many charging, over the stalls it would fill -----
    const shareStrip = !tall ? (() => {
      const S = L.share;
      const g = group(layer.lot, {});
      g.append(svg("rect", { x: P.x, y: S.top, width: lotLen, height: S.base - S.top, class: "chart-frame" }));
      const full = svg("line", { class: "ln-rating" });
      const floor = svg("line", { class: "ln-floor" });
      const curve = svg("polyline", { class: "share-curve" });
      const dots = group(g, { class: "fine-only" });
      const now = svg("circle", { r: 4.2, class: "share-now" });
      g.append(full, floor, curve, now);
      g.append(dots);
      return { g, full, floor, curve, dots, now, S,
        fullWords: words(layer.words, "", { x: P.x - 6, size: F.fine, anchor: "end", cls: "t-note" }),
        floorWords: words(layer.words, "", { x: P.x - 6, size: F.fine, anchor: "end", cls: "t-floor" }) };
    })() : null;

    function drawShare(frame, d) {
      const st = shareStrip, S = st.S;
      const top = d.chargerAmps || 1;
      const sy = (amps) => S.base - (Math.max(0, Math.min(top, amps)) / top) * (S.base - S.top - 4);
      const sx = (n) => P.x + (n / 2) * P.pitch;
      attr(st.full, { x1: P.x, y1: sy(top), x2: P.x + lotLen, y2: sy(top) });
      // No least amps each given: no floor line.
      const hasFloor = Number.isFinite(d.minAmps);
      const fy = sy(hasFloor ? d.minAmps : 0);
      attr(st.floor, { x1: P.x, y1: fy, x2: P.x + lotLen, y2: fy });
      if (hasFloor) st.floor.removeAttribute("visibility"); else st.floor.setAttribute("visibility", "hidden");
      if (st.fullWords) { attr(st.fullWords, { y: sy(top) + 5 }); setLabel(st.fullWords, `${num(top)} A`); }
      if (st.floorWords) { attr(st.floorWords, { y: fy + 5 }); setLabel(st.floorWords, hasFloor && fy - sy(top) > 15 ? `${num(d.minAmps)} A` : ""); }
      clear(st.dots);
      const sw = frame.sweep;
      const pts = [];
      if (sw && sw.path === "chargers_wanted") {
        for (const q of sw.points) {
          if (!q.result || !q.result.ok || !(q.x >= 1 && q.x <= STALLS)) continue;
          let v = null;
          try { v = read({ inputs: q.inputs, result: q.result }).shareA; } catch { v = null; }
          if (Number.isFinite(v)) pts.push([sx(q.x), sy(v), q.state]);
        }
      }
      pts.sort((a, b) => a[0] - b[0]);
      attr(st.curve, { points: pts.map((q) => `${q[0]},${q[1]}`).join(" "), visibility: pts.length > 1 ? "visible" : "hidden" });
      for (const q of pts) st.dots.append(svg("circle", { cx: q[0], cy: q[1], r: 2.3, class: "run-dot" }));
      if (d.shareA !== null && d.wanted <= STALLS) attr(st.now, { cx: sx(d.wanted), cy: sy(d.shareA), visibility: "visible" });
      else attr(st.now, { visibility: "hidden" });
    }

    let dot = null;   // where the recording's peak is drawn, if it is

    function drawTrace(i, d) {
      dot = null;
      const readings = Array.isArray(i.existing && i.existing.readings) ? i.existing.readings.map(Number) : [];
      const n = readings.length;
      if (!n || !d.peakA || !d.demandV) {
        // No recording to draw: nor the last one's dates and dot.
        trace.removeAttribute("d");
        clear(ticks);
        attr(peakDot, { visibility: "hidden" });
        return;
      }
      // Pixels only: the recorder's units drawn so the tool's highest window sits at the tool's peak amps.
      const k = d.peakA / d.demandV;
      const cols = Math.max(1, Math.round(C.x1 - C.x0));
      const top = [], low = [];
      for (let c = 0; c < cols; c++) {
        const a = Math.floor((c * n) / cols), b = Math.max(a + 1, Math.floor(((c + 1) * n) / cols));
        let hi = -Infinity, lo = Infinity;
        for (let j = a; j < b && j < n; j++) { const v = readings[j]; if (Number.isFinite(v)) { if (v > hi) hi = v; if (v < lo) lo = v; } }
        if (!Number.isFinite(hi)) continue;
        const x = C.x0 + c + 0.5;
        top.push([x, y(hi * k)]); low.push([x, y(lo * k)]);
      }
      const pts = [...top, ...low.reverse()];
      trace.setAttribute("d", `${pts.map((p, j) => `${j ? "L" : "M"}${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(" ")} Z`);
      // Day ticks from the recorder's own times.
      clear(ticks);
      const stamps = Array.isArray(i.existing.timestamps) ? i.existing.timestamps : [];
      if (!thumb && stamps.length === n) {
        let lastDay = "", shown = 0;
        const every = n > 1500 ? 7 : 1;
        stamps.forEach((t, j) => {
          const day = String(t).slice(0, 10);
          if (day === lastDay) return;
          lastDay = day;
          const x = C.x0 + (j / n) * (C.x1 - C.x0);
          ticks.append(svg("line", { x1: x, y1: C.base, x2: x, y2: C.base + 4, class: "chart-grid" }));
          if (shown++ % every === 0 && x < C.x1 - 30) label(ticks, when(day), { x, y: C.base + 17, size: F.fine, anchor: "middle", cls: "t-note" });
        });
      }
      // The peak, at the tool's own time.
      const at = d.peakWhen ? stamps.findIndex((t) => String(t).startsWith(d.peakWhen)) : -1;
      if (at >= 0) {
        dot = { x: C.x0 + (at / n) * (C.x1 - C.x0), y: y(d.peakA) };
        attr(peakDot, { cx: dot.x, cy: dot.y, visibility: "visible" });
      } else attr(peakDot, { visibility: "hidden" });
    }

    // Where the limit's, the room's, the setpoint's and the existing load's words go: each by its own line. With
    // next to no room the room's words go under both lines; over the limit the existing load's line is the upper
    // one and the words turn round with it. Words that would run into the dates under the chart go up instead.
    const low = () => C.base - 3;
    function wordRows(d) {
      const yL = y(d.limitA), yE = y(d.existingA), roomH = yE - yL, fs = F.val;
      if (d.existingA >= d.limitA) {
        const at = { over: true, limit: yL + fs + 4, room: yL + fs * 2 + 9, set: null, exist: yE - 6 };
        if (at.room > low()) raise(at, yL - yE > fs * 2 + 14 ? yL - 7 : at.exist - F.note - 5);
        return at;
      }
      const at = { over: false, limit: yL - 7, room: yL + fs + 4, set: null, exist: yE + F.note + 5 };
      if (roomH > fs * 3.4) at.set = yL + fs * 2 + 9;
      else if (roomH > fs + 2) at.room = yL + roomH / 2 + fs * 0.36;
      else {
        at.tight = true; at.room = yE + fs + 4; at.exist = at.room + F.note + 5;
        if (at.exist > low()) allUp(at);
        return at;
      }
      if (at.exist > low()) overLine(at, d);
      return at;
    }
    // The limit's words from here up, and the room's over them.
    function raise(at, from) { at.raised = true; at.limit = from; at.room = from - F.val - 5; }
    function allUp(at) { raise(at, at.limit); at.exist = at.room - F.val - 5; }
    // The existing load's words over their line. What is in the way goes: the setpoint's, then the room's, over the limit's.
    function overLine(at, d) {
      at.light = true;
      at.exist = y(d.existingA) - 6;
      const under = (row) => row + 4 <= at.exist - F.note * 0.73;
      if (at.set !== null && under(at.set)) return;
      at.set = null;
      at.room = y(d.limitA) + F.val + 4;
      if (!under(at.room)) raise(at, at.limit);
    }

    const long = (node) => { try { const w = node.getComputedTextLength(); if (w) return w; } catch { /* no layout here */ } return node.textContent.length * F.val * 0.56; };

    // The heading points at the peak's dot, so no words cover it. The existing load's move up to their line if that
    // clears it; otherwise words that would land on it go just under it, and the words after them follow. Called
    // with the words already set, so they can be measured.
    function clearOfDot(d) {
      if (!dot || rows.light) return;
      const hits = (node, at, size) => node && dot.x < C.x0 + 15 + long(node) && dot.y > at - size * 0.73 - 6.5 && dot.y < at + 6.5;
      const under = (node, at, size) => (hits(node, at, size) ? dot.y + size * 0.73 + 7 : at);
      // Over the dot, or over the existing load's words when those are too close above it.
      const over = () => raise(rows, dot.y - 10 - F.val - 5 - F.val * 0.73 > y(d.existingA) + 4 ? dot.y - 10 : rows.exist - F.note - 5);
      if (rows.raised) {
        if (rows.over && (hits(limitWords, rows.limit, F.val) || hits(roomWords, rows.room, F.val))) over();
      } else if (rows.over) {
        rows.limit = under(limitWords, rows.limit, F.val);
        rows.room = under(roomWords, Math.max(rows.room, rows.limit + F.val + 5), F.val);
        if (rows.room > low()) over();
      } else if (rows.tight) {
        rows.room = under(roomWords, rows.room, F.val);
        rows.exist = under(existWords, Math.max(rows.exist, rows.room + F.note + 5), F.note);
        if (rows.exist > low()) allUp(rows);
      } else if (hits(existWords, rows.exist, F.note)) {
        rows.exist = under(existWords, rows.exist - 4, F.note);
        if (rows.exist > low()) overLine(rows, d);
      }
    }

    function drawScale() {
      clear(grid);
      const step = scaleTop > 1600 ? 400 : 200;
      for (let a = step; a < scaleTop; a += step) {
        const yy = y(a);
        // No grid line through the limit's or the setpoint's words, nor on a phone through the room's and the
        // existing load's, which fill the narrow chart from side to side. On the wide sheet it starts after those.
        const by = (at, size) => at !== null && yy > at - size - 3 && yy < at + 10;
        const beside = by(rows.room, F.val) ? roomWords : by(rows.exist, F.note) ? existWords : null;
        const covered = by(rows.limit, F.val) || by(rows.set, F.note) || (tall && beside);
        if (!covered) grid.append(svg("line", { x1: beside ? C.x0 + 16 + long(beside) : C.x0, y1: yy, x2: C.x1, y2: yy, class: "chart-grid" }));
        // The top figure gives way to the unit's own word over the scale.
        if (!thumb && yy > C.top + 12) label(grid, num(a), { x: C.x0 - 6, y: yy + 4, size: F.fine, anchor: "end", cls: "t-note", max: C.x0 - 8 });
      }
    }

    function drawColumn(col, existingA, totalA, state, frame, labelText, sub2) {
      const yBase = C.base, yEx = y(existingA);
      const capped = Math.min(totalA, scaleTop);
      const yTot = y(capped);
      tween(col.base, { y: yEx, height: Math.max(0, yBase - yEx) }, frame);
      tween(col.ev, { y: yTot, height: Math.max(0, yEx - yTot) }, frame);
      const yLim = y(dataLimit);
      const overH = totalA > dataLimit ? Math.max(0, yLim - yTot) : 0;
      attr(col.over, { visibility: overH > 0 ? "visible" : "hidden" });
      tween(col.over, { y: yTot, height: overH }, frame);
      if (totalA > scaleTop) {
        const t = C.top + 10, x = col.x, w = col.w;
        attr(col.brk, { d: `M${x - 3},${t} L${x + w * 0.3},${t - 6} L${x + w * 0.7},${t + 4} L${x + w + 3},${t - 2} L${x + w + 3},${t + 6} L${x + w * 0.7},${t + 12} L${x + w * 0.3},${t + 2} L${x - 3},${t + 8} Z`, visibility: "visible" });
      } else attr(col.brk, { visibility: "hidden" });
      if (col.total) {
        let ty = Math.max(C.top - (tall ? 6 : 10), yTot - (tall ? 8 : 12));
        // Words never on the limit line: a total just under it goes over the line instead.
        const fsz = F.val;
        if (yLim > ty - fsz * 0.8 && yLim < ty + 4) ty = yLim - 5;
        attr(col.total, { y: ty });
        // On the phone the number keeps its size; its unit goes if both would not fit (the scale says amps).
        setLabel(col.total, tall && textWidth(labelText, fsz) > col.w + 14 ? labelText.replace(/ A$/, "") : labelText);
      }
      clear(col.mark);
      {
        const ms = tall ? 13 : 16;
        const my = Math.max(C.top + 2, yTot) + (tall ? 14 : 18);
        if (yEx - yTot > ms + 8) stateShape(col.mark, state, { x: col.x + col.w / 2, y: my, size: ms });
        else stateShape(col.mark, state, { x: col.x + col.w / 2, y: Math.min(yEx + (tall ? 14 : 18), C.base - ms / 2 - 3), size: ms });
      }
      if (col.name[1]) setLabel(col.name[1], sub2);
    }

    let dataLimit = 0, rows = null;

    return (frame) => {
      const i = frame.inputs;
      const d = read(frame);
      dataLimit = d.limitA;
      // A fixed scale for the job: the service rating, the limit or a load already over them, with room above for the chargers.
      scaleTop = Math.max(d.ratingA || 0, d.limitA, d.existingA || 0, 1) * 1.22;
      rows = wordRows(d);
      drawTrace(i, d);

      // Words over the chart.
      const covered = d.covers ? d.covers.split(",")[0] : "";   // bills typed in cover no recording
      // Under or over: the tool's existing load as counted against its limit, both as the tool gives them.
      const side = Number.isFinite(d.existingA) && Number.isFinite(d.limitA) && d.existingA >= d.limitA ? (d.existingA > d.limitA ? "over" : "at") : "under";
      put(head, thumb ? `The building's month ${side} its limit` : !covered ? `The building's meter data, ${side} ${tall ? "the" : "its"} limit` : tall ? `${covered} on the recorder, ${side} the limit` : `The building's ${covered} on the recorder, ${side} its limit`);
      put(sub, d.peak ? `Its peak${dot ? ", the dot" : ""}: ${d.peak}${d.peakWhen ? `, ${when(d.peakWhen)}` : ""}` : "");

      const yLim = y(d.limitA), yEx = y(d.existingA);
      const xr = L.cols.x[1] + L.cols.w + 6;
      attr(lines.limit, { x1: C.x0, y1: yLim, x2: xr, y2: yLim });
      attr(lines.existing, { x1: C.x0, y1: yEx, x2: xr, y2: yEx });
      const showRating = Number.isFinite(d.ratingA) && d.ratingA > d.limitA + 0.5;
      // The rating, where it is above the limit: a short dashed line at the right, under its own words.
      attr(lines.rating, { x1: C.x1 - 170, y1: y(d.ratingA), x2: C.x1, y2: y(d.ratingA), visibility: showRating && !tall ? "visible" : "hidden" });
      const roomH = Math.max(0, yEx - yLim);
      attr(room, { y: Math.min(yLim, yEx), height: roomH });

      if (limitWords) setLabel(limitWords, `Limit ${d.limit}${d.limitWhy && !tall ? `, ${d.limitWhy}` : ""}`);
      if (ratingWords) {
        setLabel(ratingWords, showRating && !tall ? `${num(d.ratingA)} A service rating` : "");
      }
      const sayRoom = () => {
        if (roomWords) setLabel(roomWords, rows.over ? (tall ? "No room" : `No room: the load as counted is already ${d.existing}`)
          : tall || rows.tight ? `Room ${d.room}` : rows.set !== null ? `Room left for chargers ${d.room}` : `Room ${d.room}: setpoint ${d.setpoint} at most`);
        if (setWords) setLabel(setWords, rows.set === null ? "" : tall ? `Setpoint ${d.setpoint} at most` : `Setpoint ${d.setpoint} at most: room ÷ 1.25`);
      };
      sayRoom();
      if (existWords) setLabel(existWords, tall ? `Existing ${d.existing}` : `Existing load as counted ${d.existing}`);
      clearOfDot(d);
      sayRoom();   // again: with less space the setpoint has no row of its own
      if (setWords && rows.set !== null) attr(setWords, { y: rows.set });
      if (limitWords) attr(limitWords, { y: rows.limit });
      if (ratingWords) {   // over its line, or under it where the longest words come up beside it
        const yR = y(d.ratingA), beside = (at) => rows.over && Math.abs(at - rows.room) < F.val + 2;
        const at = [yR - 6, yR + F.fine + 3, yR - F.val - 8].find((row) => !beside(row));
        attr(ratingWords, { y: at });
      }
      if (roomWords) attr(roomWords, { y: rows.room, class: `t t-ev${rows.over || rows.tight ? " t-halo" : ""}` });
      if (existWords) attr(existWords, { y: rows.exist, class: `t t-note${rows.light ? "" : " t-halo"}` });
      [[limitWords, rows.over, rows.limit, F.val], [roomWords, rows.over || rows.tight, rows.room, F.val],
        [existWords, !rows.over && !rows.light, rows.exist, F.note]].forEach(([node, over, at, size], k) => attr(plates[k], node && over
        ? { x: C.x0 + 5, y: at - size * 0.73 - 2.5, width: long(node) + 6, height: size * 0.73 + 5.3, visibility: "visible" } : { visibility: "hidden" }));
      // The scale again only when it or the words' places have changed: no grid line goes through them.
      const key = JSON.stringify([scaleTop, rows]);
      if (key !== shape) { shape = key; drawScale(); }

      // The two totals.
      if (d.no) {
        drawColumn(cols[0], d.existingA, d.no.totalA, d.no.state, frame, d.no.total, tall ? "" : `${num(d.wanted)} in full`);
        if (tall) setLabel(cols[0].name[1], `${num(d.chargerAmps)} A each`);
      }
      if (d.mg) {
        drawColumn(cols[1], d.existingA, d.mg.totalA, d.mg.state, frame, d.mg.total, tall ? `at ${num(d.minAmps)} A` : `${num(d.wanted)} at ${num(d.minAmps)} A each`);
      } else {
        // Not worked: an empty column, so no earlier case's total stays drawn.
        const col = cols[1];
        for (const n of [col.base, col.ev, col.over]) attr(n, { y: C.base, height: 0 });
        attr(col.brk, { visibility: "hidden" });
        if (col.total) setLabel(col.total, "");
        clear(col.mark);
        if (col.name[1]) setLabel(col.name[1], "not worked");
      }

      // The garage.
      const wanted = Math.max(0, Math.round(d.wanted));
      const fitNo = Math.max(0, d.fitNo);
      const fitMgd = d.fitMgd === null ? fitNo : Math.max(0, d.fitMgd);
      stalls.forEach((s, k) => {
        clear(s.g);
        const has = k < wanted;
        const kind = !has ? (k < fitMgd ? "spare" : "empty") : k < fitNo ? "full" : k < fitMgd ? "managed" : "over";
        if (has) {
          const c = car(s.g, { ...s.box, nose: s.nose });
          c.setAttribute("class", `car ${kind === "over" ? "idle" : kind}`);
        }
        if (kind === "empty") return;
        if (kind === "full" || kind === "managed") {
          s.g.append(svg("polyline", { points: s.plug.map((p) => p.join(",")).join(" "), class: `cable ${kind === "managed" ? "managed" : ""}`.trim() }));
        }
        s.g.append(svg("rect", { x: s.ped.x, y: s.ped.y, width: s.ped.w, height: s.ped.h, class: `ped ${kind === "spare" ? "spare" : kind === "over" ? "" : "on"}`.trim() }));
        if (kind === "over") {
          const cx = s.ped.x + s.ped.w / 2, cy = s.ped.y + s.ped.h / 2, r = 5;
          s.g.append(svg("path", { d: `M${cx - r},${cy - r} L${cx + r},${cy + r} M${cx + r},${cy - r} L${cx - r},${cy + r}`, class: "x-mark" }));
        }
      });

      // Brackets: what fits in full, what fits managed, and what has no room; the count wanted.
      clear(marks);
      const span = (from, to) => [Math.floor(from / 2), Math.ceil(Math.min(to, STALLS) / 2)];
      const along = (c) => (P.across === "x" ? P.x : P.y) + c * P.pitch;
      const groups = [];
      if (fitNo > 0) groups.push({ cls: "", from: 0, to: Math.min(fitNo, STALLS), state: null,
        text: `${plural(fitNo, "fits", "fit")} with no management, ${num(d.chargerAmps)} A each in full`,
        rows: [`${plural(fitNo, "fits", "fit")} as they are`, `${num(d.chargerAmps)} A each in full`] });
      if (d.mg && fitMgd > fitNo) groups.push({ cls: "managed", from: 0, to: Math.min(fitMgd, STALLS), state: null,
        text: `${plural(fitMgd, "fits", "fit")} managed at ${num(d.minAmps)} A each${fitMgd > STALLS ? `, ${STALLS} drawn` : ""}`,
        rows: [`${plural(fitMgd, "fits", "fit")} managed`, `at ${num(d.minAmps)} A each${fitMgd > STALLS ? `, ${STALLS} drawn` : ""}`] });
      const how = d.fitMgd === null ? "as they are" : "even managed";
      if (wanted > fitMgd) groups.push({ cls: "over", from: fitMgd, to: wanted, state: "fail",
        text: `${num(wanted - fitMgd)} with no room, ${how}`, rows: [`${num(wanted - fitMgd)} with no room`, how] });
      if (!fitNo && !(d.mg && fitMgd)) groups.push({ cls: "over", from: 0, to: wanted, state: "fail", text: "None fit, with or without management", rows: ["None fit, with or", "without management"] });
      if (P.across === "x") {
        const yb = P.y + across + 10;
        groups.forEach((gp, n) => {
          const [a, b] = span(gp.from, gp.to);
          const x1 = along(a) + 2, x2 = along(b) - 2;
          const by = yb + n * 26;
          marks.append(svg("path", { d: `M${x1},${by} L${x1},${by + 7} L${x2},${by + 7} L${x2},${by}`, class: `bracket ${gp.cls}`.trim() }));
          if (!thumb) {
            const tx = gp.cls === "over" && x2 - x1 < 220 ? x2 : x1;
            const anchor = gp.cls === "over" && x2 - x1 < 220 ? "end" : "start";
            let ox = 0;
            if (gp.state) { stateShape(marks, gp.state, { x: anchor === "start" ? tx + 7 : tx - 7, y: by + 20, size: 13 }); ox = 17; }
            label(marks, gp.text, { x: anchor === "start" ? tx + ox : tx - ox, y: by + 24, size: F.val, anchor, cls: gp.cls === "over" ? "t-over" : "t-val", max: anchor === "start" ? L.w - tx - ox - 12 : tx - ox - 12 });
          }
        });
        // The count wanted: a line across the lot at its end, its words above.
        if (wanted > 0 && wanted <= STALLS) {
          const c = Math.ceil(wanted / 2);
          const x = along(c);
          marks.append(svg("line", { x1: x, y1: L.share.top - 26, x2: x, y2: P.y + across + 4, class: "wanted-line" }));
          if (!thumb) {
            const text = `${num(wanted)} wanted${d.share ? `: ${d.share} each` : ""}`;
            const wW = textWidth(text, F.val), end = P.x + lotLen;
            const startSide = x + 6 + wW <= end;
            const l0 = startSide ? x + 6 : x - 6 - wW, l1 = startSide ? x + 6 + wW : x - 6;
            label(marks, text, { x: startSide ? x + 6 : x - 6, y: L.share.top - 12, size: F.val, anchor: startSide ? "start" : "end", cls: "wanted-words" });
            const long = "Each car's share with that many charging", short = "Each car's share";
            const left = l0 - P.x - 16, right = end - l1 - 16;
            const title = [long, short].find((t) => textWidth(t, F.val) <= Math.max(left, right)) || "";
            const onLeft = textWidth(title, F.val) <= left;
            if (lotHead) { attr(lotHead, { x: onLeft ? P.x : end, "text-anchor": onLeft ? "start" : "end" }); setLabel(lotHead, title, onLeft ? left : right); }
          }
        }
      } else {
        const xb = P.x + across + 10;
        // Words beside each bracket's end, kept apart and on the sheet.
        const bottomLimit = P.y + lotLen - 4;
        const wanted_ = groups.map((gp) => { const [a, b] = span(gp.from, gp.to); return { a, b, rows: gp.rows.length }; });
        const tys = [];
        const LH = F.val + 5;
        wanted_.forEach((q, n) => { tys[n] = Math.max(along(q.b) - 8, n ? tys[n - 1] + LH * wanted_[n - 1].rows + 20 : -Infinity); });
        const last = wanted_.length - 1;
        if (last >= 0) {
          const overflow = tys[last] + LH * (wanted_[last].rows - 1) - bottomLimit;
          if (overflow > 0) for (let n = last; n >= 0; n--) tys[n] = Math.min(tys[n], n === last ? tys[n] - overflow : tys[n + 1] - LH * wanted_[n].rows - 20);
        }
        groups.forEach((gp, n) => {
          const [a, b] = span(gp.from, gp.to);
          const y1 = along(a) + 2, y2 = along(b) - 2;
          const bx = xb + n * 12;
          marks.append(svg("path", { d: `M${bx},${y1} L${bx + 6},${y1} L${bx + 6},${y2} L${bx},${y2}`, class: `bracket ${gp.cls}`.trim() }));
          if (!thumb) {
            const ty = tys[n];
            const tx = xb + 44;
            marks.append(svg("line", { x1: bx + 6, y1: Math.min(y2, ty), x2: tx - 4, y2: ty - 4, class: "leader-line" }));
            let ox = 0;
            if (gp.state) { stateShape(marks, gp.state, { x: tx + 6, y: ty - 4, size: 12 }); ox = 16; }
            gp.rows.forEach((row, r) => label(marks, row, { x: tx + ox, y: ty + r * LH, size: F.val, cls: gp.cls === "over" ? "t-over" : "t-val", max: L.w - tx - ox - 8 }));
          }
        });
        if (wanted > 0 && wanted <= STALLS) {
          const yy = along(Math.ceil(wanted / 2));
          marks.append(svg("line", { x1: P.x - 6, y1: yy, x2: P.x + across + 4, y2: yy, class: "wanted-line" }));
          if (!thumb) {
            const wy = Math.min(yy, P.y + lotLen - 16);
            label(marks, num(wanted), { x: P.x - 8, y: wy - 3, size: F.val, anchor: "end", cls: "wanted-words" });
            label(marks, "wanted", { x: P.x - 8, y: wy + 15, size: F.fine, anchor: "end", cls: "wanted-words" });
          }
        }
      }

      if (tall) put(lotHead, thumb ? "" : `The garage from above: ${STALLS} stalls`);
      else if (!(wanted > 0 && wanted <= STALLS) && lotHead) { attr(lotHead, { x: P.x, "text-anchor": "start" }); setLabel(lotHead, "Each car's share with that many charging"); }
      if (shareStrip) drawShare(frame, d);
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
    const said = String(T.maybe(f.result, ["answer", "answer"], ""));
    const m = said.match(/(\d+) of the (\d+) chargers/);
    const fit = m ? T.n(m[1]) : 0, wanted = m ? T.n(m[2]) : T.n((said.match(/(\d+)/) || [])[1]);
    // The lot: every charger wanted, the ones the service carries with no management lit.
    const shown = Math.min(wanted, 40), perRow = Math.ceil(shown / 2), gap = 424 / perRow;
    for (let k = 0; k < shown; k++) {
      const row = k < perRow ? 0 : 1, col = row ? k - perRow : k;
      const x = 28 + col * gap + gap / 2, y = row ? 118 : 26;
      const lit = k < fit;
      d("rect", { x: x - gap * 0.32, y, width: gap * 0.64, height: 62, rx: 3, style: T.ink(2.5, lit ? "var(--amber)" : "#e3eaf3") });
      d("rect", { x: x - gap * 0.2, y: y + 9, width: gap * 0.4, height: 14, rx: 1.5, style: T.ink(1.6, lit ? "#fff7dc" : "#fff") });
    }
    d("line", { x1: 20, y1: 100, x2: 460, y2: 100, style: { stroke: "var(--ink-2)", "stroke-width": 3, "stroke-dasharray": "14 9" } });
    t.figure(m ? `${fit} of ${wanted}` : "", headline(f).state);
  };
}
