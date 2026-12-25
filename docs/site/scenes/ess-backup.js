// Battery 2, backup when the power goes out. SEE: the outage as one picture: the building at night across the
// hours after the power goes out, every room lit while the battery carries it and dark from the hour the
// calculator says it runs out, with the battery's energy drawn above it running down to empty at that hour.
// Each room is a load; its hours a day are a knob, so shedding one moves the dark to the right. Under it, what
// each motor asks of the inverter in the second it starts with the others on, against the surge rating.
// DECIDE: whether this battery and inverter carry the critical loads long enough and start every motor,
// and if not, which load to shed or soft-start, or how much more battery or inverter to buy.
// Every number on this drawing is an input or is read out of the ess-backup tool's own result. The tool
// works runtime from the day's average power and gives no discharge curve: the battery is drawn as a straight
// line from full to empty and labelled as that average, and nothing is read off it in between.

import { svg, group, clear, pick, maybe, numberIn, step, check, worst, num, label, setLabel, attr, wire,
  stateShape, STATE_WORDS, tween } from "../kit/stage.js";

const STYLE = `
.essb .essb-cab { fill: #fff; stroke: var(--ink); stroke-width: 2.4; }
.essb .essb-mod { fill: none; stroke: var(--ink-2); stroke-width: 1; }
.essb .essb-fill { fill: color-mix(in srgb, var(--blue) 40%, #fff); }
.essb .essb-energy { fill: color-mix(in srgb, var(--blue) 26%, #fff); stroke: var(--blue); stroke-width: 2.2; stroke-linejoin: round; }
.essb .essb-all-line { stroke: var(--ink); stroke-width: 1.6; stroke-dasharray: 6 4; fill: none; }
.essb .essb-wall { fill: none; stroke: var(--ink); stroke-width: 2.4; }
.essb .essb-floor { stroke: var(--ink); stroke-width: 1.4; }
.essb .essb-lit { fill: color-mix(in srgb, var(--amber) 22%, #fff); }
.essb .essb-dark { fill: var(--night); }
.essb .essb-shed { fill: url(#hatch-off); }
.essb .essb-win-on { fill: color-mix(in srgb, var(--amber) 80%, #fff); stroke: color-mix(in srgb, var(--amber) 60%, var(--ink)); stroke-width: 0.8; }
.essb .essb-win-off { fill: color-mix(in srgb, var(--night) 80%, #fff); }
.essb .essb-darkline { stroke: var(--ink); stroke-width: 2.4; }
.essb .essb-axis { stroke: var(--ink); stroke-width: 1.6; }
.essb .essb-tick { stroke: var(--ink-2); stroke-width: 1; }
.essb .essb-cell-on { fill: var(--amber); }
.essb .essb-cell-off { fill: none; stroke: var(--rule); stroke-width: 1; }
.essb .essb-icon { fill: none; stroke: var(--ink); stroke-width: 1.6; stroke-linecap: round; stroke-linejoin: round; }
.essb .essb-run { fill: color-mix(in srgb, var(--blue) 40%, #fff); stroke: var(--ink); stroke-width: 1.2; }
.essb .essb-others { fill: color-mix(in srgb, var(--alum) 60%, #fff); stroke: var(--ink); stroke-width: 1.2; }
.essb .essb-lr { fill: var(--amber); stroke: var(--ink); stroke-width: 1.2; }
.essb .essb-lr.st-fail { fill: url(#hatch-fail); stroke: var(--fail); stroke-width: 2; }
.essb .essb-light { stroke: var(--ink); stroke-width: 2; stroke-dasharray: 5 3; }
.essb .essb-lim { stroke: var(--ink); stroke-width: 2.2; }
.essb .essb-lim-surge { stroke-dasharray: 8 5; }
.essb .essb-m { fill: #fff; stroke: var(--ink); stroke-width: 1.4; }
.essb .essb-fail-t { fill: var(--fail); font-weight: 700; }
.essb .essb-white { fill: #fff; font-weight: 600; }
.essb .essb-back { fill: var(--sheet); opacity: 0.94; }
.essb .essb-sunband { fill: url(#essb-sun-hatch); }
.essb .essb-target-under { stroke: var(--ink); stroke-width: 4; fill: none; }
.essb .essb-target { stroke: #fff; stroke-width: 2; stroke-dasharray: 5 3; fill: none; }
.essb .essb-target-tip { fill: var(--ink); }
.essb .essb-sunline { stroke: color-mix(in srgb, var(--amber) 70%, var(--ink)); stroke-width: 2.4; stroke-dasharray: 4 3; fill: none; }
.essb .essb-darkline { fill: none; }
.essb .essb-inside, .essb .essb-inside text { paint-order: stroke; stroke: #fff; stroke-width: 3.5px; stroke-linejoin: round; }
.essb .essb-leader { stroke: var(--ink); stroke-width: 1.2; }
.essb .essb-halo { paint-order: stroke; stroke: #fff; stroke-width: 3.5px; stroke-linejoin: round; }
.stage-thumb .essb .essb-fine { display: none; }
`;

// ---------- reading the tool's answer ----------

function read(frame) {
  const r = frame.result, i = frame.inputs;
  const a = pick(r, "answer");
  const runtime = String(pick(a, "runtime"));
  const hoursText = (runtime.match(/About ([\d,.]+ h)/) || [])[1] || "";
  const allText = (runtime.match(/; ([\d,.]+ h) with every load/) || [])[1] || "";
  // The soonest it can run out at the hours given: every load's hours counted from the outage.
  const worstText = (runtime.match(/; ([\d,.]+ h) if the outage starts as the loads come on together/) || [])[1] || "";
  const note = runtime.split(". ").slice(1).join(". ");
  const energy = String(pick(a, "energy"));
  const running = String(pick(a, ["running load"]));
  const runCheck = check(r, "Inverter carries the running load");
  // The hours it has to last, when the job gives them, and the tool's check of the runtime against them.
  const tCheck = check(r, "Runtime meets the target");
  const target = tCheck && i.target_hours !== undefined && i.target_hours !== null && i.target_hours !== "" ? Number(i.target_hours) : null;
  const avgStep = maybe(r, ["steps"], []).find((x) => String(x.label) === "Runtime at the hours given");
  const allStep = maybe(r, ["steps"], []).find((x) => String(x.label) === "Every load running at once");
  // Each load's name as the tool wrote it (it names an unnamed row "load 3" and cuts a long name), from its
  // running step, one per row in row order.
  const runSteps = maybe(r, ["steps"], []).filter((x) => /: running$/.test(String(x.label)) && String(x.formula) === "kVA for the inverter, kW for the battery");
  const loads = (i.loads || []).map((row, k) => {
    const st = runSteps[k] || step(r, `${String(row.name || "").trim()}: running`);
    const name = String(st.label).replace(/: running$/, "");
    const bits = String(st.result).split(", ");
    const motor = String(row.motor).toLowerCase() === "yes";
    let start = null;
    if (motor) {
      const s = maybe(r, ["steps"], []).find((x) => String(x.label) === `${name} starting with the others running`);
      const c = check(r, `Start ${name} with the others running`);
      if (s) {
        const m = String(s.substitution).match(/^([\d,.]+) \+ ([\d,.]+)$/);
        // The step is the heavy end. The check names the light end too when it is close or fails.
        const detail = c ? String(c.detail) : "";
        const light = (detail.match(/([\d,.]+) kVA at the light end/) || detail.match(/([\d,.]+) kVA[^.]*? even at the light end/) || [])[1] || null;
        start = {
          total: String(s.result), totalA: numberIn(s.result),
          lr: m ? m[1] : null, lrA: m ? numberIn(m[1]) : null, others: m ? m[2] : null, othersA: m ? numberIn(m[2]) : null,
          light, lightA: light ? numberIn(light) : null,
          state: c ? c.state : "none",
        };
      }
    }
    return {
      name, kwText: bits[1] || "", kw: numberIn(bits[1] || "0"), hoursText: bits.slice(2).join(", "), hours: numberIn(bits[2] || "0"),
      hoursIn: Number(row.hours_per_day), motor, start,
    };
  });
  const day = maybe(r, ["steps"], []).find((x) => String(x.label) === "Energy in a day at the hours given");
  // Solar recharge, when it is given: the tool's own hours with it, or its word that it does not run down.
  const sunStep = maybe(r, ["steps"], []).find((x) => String(x.label) === "With solar recharge");
  const sunText = sunStep ? String(sunStep.result) : "";
  const sunH = (sunText.match(/about ([\d,.]+ h)$/) || [])[1] || "";
  const sun = sunStep ? {
    text: sunText, kwh: (sunText.match(/^with ([\d,.]+ kWh) of solar a day/) || [])[1] || "",
    hoursText: sunH, hours: sunH ? numberIn(sunH) : null, holds: /does not run down/.test(sunText),
    plan: maybe(r, ["warnings"], []).some((w) => /The runtime without solar is the one to plan on/.test(String(w))),
  } : null;
  const hard = String(maybe(a, ["hardest start"], ""));
  return {
    runtime, hoursText, hours: numberIn(hoursText || "0"), allText, all: numberIn(allText || "0"), worstText, note, sun,
    target, targetState: tCheck ? tCheck.state : "none", targetDetail: tCheck ? String(tCheck.detail) : "",
    avgKw: avgStep ? (String(avgStep.substitution).match(/([\d,.]+ kW) average/) || [])[1] || "" : "",
    allKw: allStep ? String(allStep.result) : "",
    energyAc: energy.split(" from ")[0], energyFrom: energy.split(" from ")[1] || "",
    running, runA: numberIn(running), runState: runCheck ? runCheck.state : "none",
    cont: Number(i.inverter_kva), surge: i.surge_kva === undefined ? null : Number(i.surge_kva), surgeS: i.surge_seconds,
    charge: Number(i.charge_at_outage_percent), battery: Number(i.battery_kwh), basis: String(i.kwh_basis || ""),
    volts: i.backup_volts, phase: i.backup_phase,
    loads, day: day ? String(day.result) : "", hard,
    worstState: worst((r.checks || []).map((c) => c.state)) || "none",
  };
}

// A room's mark, from the words in its name: a lamp, a snowflake, a rack, a pump, else a plain box.
function roomIcon(g, name, x, y) {
  const n = String(name).toLowerCase();
  const path = (d) => g.append(svg("path", { d, class: "essb-icon" }));
  if (/light|lamp|recept/.test(n)) {
    g.append(svg("circle", { cx: x, cy: y - 2, r: 5.5, class: "essb-icon" }));
    path(`M${x - 3},${y + 5} l6,0 M${x - 2},${y + 8} l4,0`);
  } else if (/cool|freez|refrig/.test(n)) {
    path(`M${x},${y - 8} l0,16 M${x - 7},${y - 4} l14,8 M${x - 7},${y + 4} l14,-8`);
  } else if (/\bit\b|rack|server|security|network/.test(n)) {
    g.append(svg("rect", { x: x - 6, y: y - 8, width: 12, height: 16, class: "essb-icon" }));
    path(`M${x - 3},${y - 3} l6,0 M${x - 3},${y + 1} l6,0 M${x - 3},${y + 5} l6,0`);
  } else if (/pump|sump|well/.test(n)) {
    g.append(svg("circle", { cx: x, cy: y, r: 7, class: "essb-icon" }));
    path(`M${x - 3},${y + 3} L${x + 4},${y - 4} M${x + 4},${y - 4} l-4,0 M${x + 4},${y - 4} l0,4`);
  } else {
    g.append(svg("rect", { x: x - 6, y: y - 6, width: 12, height: 12, class: "essb-icon" }));
  }
}

// The phone's band over each room, for its name row.
const NAME_HEAD = 27;

// ---------- layout ----------

const WIDE = {
  w: 1000, h: 650,
  big: { y: 46 },
  cab: { x: 40, y: 70, w: 60, h: 84 },
  time: { x: 236, w: 724, top: 94, bottom: 158, rooms: 164, roomsEnd: 336, axis: 340, words: [66, 84] },
  names: { x: 30, w: 198, inside: false },
  equip: { x: 30, y: 452, inv: [62, 500] },
  starts: { x: 250, w: 710, top: 410, base: 600, colW: 150, title: 402 },
  font: { name: 17, val: 15, note: 14.5, small: 14, big: 30 },
};
const TALL = {
  w: 480, h: 1090,
  big: { y: 40 },
  cab: { x: 404, y: 62, w: 54, h: 76 },
  time: { x: 22, w: 436, top: 162, bottom: 216, rooms: 228, roomsEnd: 492, axis: 496, words: [78, 141] },
  names: { x: 22, w: 436, inside: true },
  equip: { x: 22, y: 640, inv: [52, 660] },
  starts: { x: 22, w: 436, top: 760, base: 984, colW: 124, title: 608 },
  // On a phone 390 px wide this sheet prints at 0.71: 17 here is 12 px, 19 is 13.5 px.
  font: { name: 18, val: 19, note: 17, small: 17, big: 30 },
};

export default {
  tool: "ess-backup",
  question: "How long does the battery carry the loads, and will it start the motors?",
  size: [WIDE.w, WIDE.h],
  tall: [TALL.w, TALL.h],
  // On the phone no word is set under the sheet's floor (11 px on a phone 360 px wide); wide is unchanged.
  textFloor: true,
  thumbView: T.THUMB.view,
  knobs: [
    { path: "loads.0.hours_per_day", label: "Lights and receptacles, hours a day", short: "Lights", unit: "h", min: 0, max: 24, step: 1 },
    { path: "loads.1.hours_per_day", label: "Walk-in cooler, hours a day", short: "Cooler", unit: "h", min: 0, max: 24, step: 1 },
    { path: "loads.2.hours_per_day", label: "IT rack and security, hours a day", short: "IT rack", unit: "h", min: 0, max: 24, step: 1 },
    { path: "loads.3.hours_per_day", label: "Sump pump, hours a day", short: "Sump", unit: "h", min: 0, max: 24, step: 1 },
    { path: "target_hours", label: "Hours it has to last", short: "Has to last", unit: "h", min: 1, max: 48, step: 1 },
    { path: "battery_kwh", label: "Battery size", short: "Battery", unit: "kWh", min: 20, max: 300, step: 10 },
    { path: "charge_at_outage_percent", label: "Charge when the power goes out", short: "Charge", unit: "%", min: 10, max: 100, step: 5 },
    { path: "loads.1.lra", label: "Walk-in cooler locked-rotor amps", short: "Cooler LRA", unit: "A", min: 40, max: 200, step: 1 },
    { path: "surge_kva", label: "Inverter surge rating", short: "Surge", unit: "kVA", min: 30, max: 90, step: 5 },
  ],
  sweep: {
    path: "loads.1.lra", label: "Walk-in cooler locked-rotor amps", unit: "A", min: 40, max: 200, step: 2,
    // The second row, by its place: a renamed cooler is still the cooler.
    y: (frame) => { const c = read(frame).loads[1]; return c && c.start ? c.start.totalA : NaN; },
    yLabel: "Starting the cooler with the others running", yUnit: "kVA",
    limit: (frame) => { const d = read(frame); return d.surge !== null ? d.surge : d.cont; },
    limitLabel: "The inverter's surge rating",
    state: (frame) => { const c = read(frame).loads[1]; return c && c.start ? c.start.state : "none"; },
  },

  headline(frame) {
    const d = read(frame);
    const fails = d.loads.filter((l) => l.start && l.start.state === "fail").map((l) => l.name);
    return {
      value: d.hoursText.replace(/ h$/, ""), unit: "h",
      says: `on battery at the hours you gave, ${d.allText} with every load running at once${d.worstText ? `, ${d.worstText} if the outage starts as the loads come on together` : ""}. ${d.note}` +
        (d.target !== null ? ` Has to last ${num(d.target)} h: ${STATE_WORDS[d.targetState] || d.targetState}. ${d.targetDetail.replace(/^MARGINAL\. /, "").replace(/ No solar counted\.$/, "")}` : "") +
        (d.sun ? `${d.sun.text[0].toUpperCase()}${d.sun.text.slice(1)}.${d.sun.plan ? " The runtime without solar is the one to plan on." : ""}` : "") +
        (fails.length ? ` The inverter cannot start: ${fails.join(", ")}.` : d.hard ? ` Hardest start: ${d.hard}.` : ""),
      state: d.worstState,
    };
  },

  caption() {
    return "Each room is a load, lit while the battery carries it and dark from the hour the calculator says it is empty, striped on to its hour with solar when solar is given; a dotted line, white on dark, marks the hours it has to last when the job gives them; set a room to zero hours a day to shed it. " +
      "The energy is drawn as a straight line because the calculator works runtime from the day's average power, so nothing is read off it in between. " +
      "Below, each motor start with the others on, drawn at the calculator's heavy end, against the inverter's continuous and surge ratings.";
  },

  describe(frame) {
    const d = read(frame);
    const parts = [
      `${d.energyAc} from ${d.energyFrom}.`,
      `${d.runtime}${d.avgKw ? ` That is from the ${d.avgKw} average.` : ""}${d.sun && d.sun.plan ? " The runtime without solar is the one to plan on." : ""}`,
      `Inverter ${num(d.cont)} kVA continuous${d.surge !== null ? `, ${num(d.surge)} kVA surge${d.surgeS ? ` for ${d.surgeS} s` : ""}` : ""}. Running load ${d.running}, ${STATE_WORDS[d.runState] || d.runState}.`,
    ];
    for (const l of d.loads) {
      parts.push(`${l.name}: ${l.kwText}, ${l.hoursText}${l.start ? `; starting with the others running ${l.start.total} at the heavy end${l.start.light ? `, ${l.start.light} kVA at the light end` : ""}, ${STATE_WORDS[l.start.state] || l.start.state}` : ""}.`);
    }
    if (d.target !== null) parts.push(`It has to last ${num(d.target)} h: ${STATE_WORDS[d.targetState] || d.targetState}. ${d.targetDetail.replace(/^MARGINAL\. /, "")}`);
    if (d.day) parts.push(`Energy in a day at the hours given: ${d.day}.`);
    return parts.join(" ");
  },

  build(stage) {
    if (stage.thumb) return thumbPicture(stage.root, (f) => this.headline(f));
    const tall = stage.layout === "tall";
    const L = tall ? TALL : WIDE;
    const F = L.font;
    const thumb = stage.thumb;
    const root = stage.root;
    root.append(svg("style", { text: STYLE }));
    const topG = group(root, { class: "essb" });
    const layer = { eq: group(topG, {}), time: group(topG, {}), starts: group(topG, {}), words: group(topG, {}) };
    const words = (parent, text, o) => (thumb ? null : label(parent, text, o));
    let p = null;
    let shape = null;

    function makeParts(frame) {
      Object.values(layer).forEach(clear);
      const out = {};
      const T = L.time;
      // The battery cabinet beside its energy: modules in rows, the charge as a fill from the bottom.
      const C = L.cab;
      const cab = group(layer.eq, { "data-keep-clear": "the battery" });
      cab.append(svg("rect", { x: C.x, y: C.y, width: C.w, height: C.h, class: "essb-cab" }));
      out.fill = svg("rect", { x: C.x + 6, width: C.w - 12, class: "essb-fill" });
      cab.append(out.fill);
      for (let k = 0; k < 5; k++) {
        const y = C.y + 8 + k * ((C.h - 16) / 5);
        cab.append(svg("rect", { x: C.x + 8, y: y + 2, width: C.w - 16, height: (C.h - 16) / 5 - 4, class: "essb-mod" }));
      }
      out.cabName = words(layer.words, "Battery", { x: C.x + C.w / 2, y: C.y - 9, size: F.note, cls: "t-name", anchor: "middle" });
      out.cabPct = words(layer.words, "", tall ? { x: C.x + C.w / 2, y: C.y + C.h + 18, size: F.small, cls: "t-val", anchor: "middle" } : { x: C.x + C.w + 8, y: C.y + C.h - 2, size: F.small, cls: "t-val" });

      // The battery's energy over the hours: full at the outage, empty when the building goes dark.
      out.energy = svg("path", { class: "essb-energy" });
      out.allLine = svg("polyline", { class: "essb-all-line" });
      layer.time.append(out.energy, out.allLine);
      // Its words above it: what it holds, then what the two lines are.
      const [w1, w2] = T.words;
      out.eA = words(layer.words, "", { x: T.x, y: w1, size: F.val, cls: "t-name", max: tall ? 370 : T.w });
      out.eA2 = tall ? words(layer.words, "", { x: T.x, y: w1 + 21, size: F.small, cls: "t-note", max: 370 }) : null;
      // On the phone these end before the battery, which stands beside them.
      out.avgT = words(layer.words, "", { x: T.x, y: tall ? w2 - 21 : w2, size: F.small, cls: "t-val", max: tall ? 370 : T.w });
      out.allT = tall ? words(layer.words, "", { x: T.x, y: w2, size: F.small, cls: "t-note", max: 370 }) : null;

      // The building: one room per load, the hours across.
      out.rooms = group(layer.time, {});
      out.walls = group(layer.time, {});
      out.roomWords = group(layer.words, {});
      // Hours lit only if the sun comes: amber stripes over the night.
      const defs = svg("defs", {});
      const hatch = svg("pattern", { id: "essb-sun-hatch", width: 9, height: 9, patternUnits: "userSpaceOnUse", patternTransform: "rotate(45)" });
      hatch.append(svg("rect", { width: 9, height: 9, style: "fill: var(--night)" }), svg("rect", { width: 3.5, height: 9, style: "fill: color-mix(in srgb, var(--amber) 75%, #fff)" }));
      defs.append(hatch);
      layer.time.append(defs);
      out.sunBand = group(layer.time, {});
      out.darkLine = svg("path", { class: "essb-darkline" });
      out.sunLine = svg("path", { class: "essb-sunline", visibility: "hidden" });
      layer.time.append(out.darkLine, out.sunLine);
      out.sunT = thumb ? null : words(layer.words, "", { size: F.small, cls: "t-val essb-halo" });
      // The hour it has to last to: a dotted line through the rooms, its words on the hours line.
      // White dashes on a dark core: it reads over the lit rooms and the dark ones alike.
      out.tUnder = svg("path", { class: "essb-target-under", visibility: "hidden" });
      out.tLine = svg("path", { class: "essb-target", visibility: "hidden" });
      out.tTip = svg("path", { class: "essb-target-tip", visibility: "hidden" });
      layer.words.append(out.tUnder, out.tLine, out.tTip);
      out.tMark = group(layer.words, {});
      out.tWords = thumb ? null : words(layer.words, "", { size: F.small, cls: "t-name essb-halo", anchor: "middle" });
      out.sunT2 = thumb ? null : words(layer.words, "", { size: F.small, cls: "t-note essb-halo" });
      out.big = label(layer.words, "", { y: L.big.y + (thumb ? 34 : 0), size: thumb ? 64 : F.big, cls: "t-big" });
      out.darkWord = words(layer.words, "", { size: F.val, cls: "t essb-white" });
      out.axis = svg("line", { x1: T.x, x2: T.x + T.w, y1: T.axis, y2: T.axis, class: "essb-axis" });
      layer.time.append(out.axis);
      out.ticks = group(layer.time, {});
      out.axisName = words(layer.words, "hours after the power goes out", { x: T.x + T.w, y: T.axis + (tall ? 46 : 38), size: F.small, cls: "t-note", anchor: "end" });
      out.note = words(layer.words, "", { x: tall ? T.x : L.names.x, y: T.axis + (tall ? 68 : 38), size: F.small, cls: "t-note", max: tall ? T.w : T.x + T.w - 250 - L.names.x });

      // The inverter, and what it has to start.
      const E = L.equip;
      out.eqTitle = words(layer.words, "Starting each motor with the others on", { x: E.x, y: L.starts.title, size: F.name, cls: "t-name", max: tall ? 436 : 600 });
      const [ix, iy] = E.inv, s = tall ? 1.05 : 1.2;
      const inv = group(layer.eq, { transform: `translate(${ix} ${iy}) scale(${s})`, class: "sym", "data-keep-clear": "the inverter" });
      inv.append(svg("rect", { x: -20, y: -20, width: 40, height: 40, class: "sym-body" }));
      inv.append(svg("line", { x1: -20, y1: 20, x2: 20, y2: -20, class: "sym-line sym-fine" }));
      inv.append(svg("path", { d: "M-15,-12 L-5,-12 M-15,-8 L-5,-8", class: "sym-line sym-fine" }));
      inv.append(svg("path", { d: "M5,10 C7,6 9,6 11,10 S15,14 17,10", class: "sym-line sym-fine" }));
      const tx = ix + 20 * s + 12;
      out.invName = words(layer.words, "Inverter", { x: tx, y: iy - 14, size: F.val, cls: "t-name" });
      out.invA = words(layer.words, "", { x: tx, y: iy + (tall ? 8 : 4), size: F.small, cls: tall ? "t-note" : "t-val", max: tall ? 340 : 140 });
      out.invB = words(layer.words, "", { x: tx, y: iy + (tall ? 28 : 21), size: F.small, cls: "t-val", max: tall ? 340 : 140 });
      out.panelV = words(layer.words, "", tall ? { x: tx + 160, y: iy + 4, size: F.small, cls: "t-note", max: 200 } : { x: tx, y: iy + 38, size: F.small, cls: "t-note", max: 140 });
      const S = L.starts;
      out.sCols = group(layer.starts, {});
      out.sLim = svg("path", { class: "essb-lim" });
      out.sSurge = svg("path", { class: "essb-lim essb-lim-surge" });
      layer.starts.append(out.sLim, out.sSurge);
      // The columns' words sit over the two lines, haloed, so a line never runs through a figure.
      out.sColWords = group(layer.starts, {});
      out.kLim = svg("line", { class: "essb-lim" });
      out.kSurge = svg("line", { class: "essb-lim essb-lim-surge" });
      if (tall) layer.starts.append(out.kLim, out.kSurge);
      out.sLimT = words(layer.starts, "", { size: F.small, cls: "t-val", anchor: "end" });
      out.sSurgeT = words(layer.starts, "", { size: F.small, cls: "t-val", anchor: "end" });
      layer.starts.append(svg("line", { x1: S.x, x2: S.x + S.w, y1: S.base, y2: S.base, class: "essb-axis" }));
      return out;
    }

    function fillBattery(frame, d) {
      const C = L.cab;
      const inner = C.h - 12;
      const h = inner * Math.max(0, Math.min(100, d.charge)) / 100;
      tween(p.fill, { y: C.y + 6 + inner - h, height: h }, frame);
      if (p.cabPct) setLabel(p.cabPct, `${num(d.charge)}%`);
      // On the phone the key over the plot already gives both ratings; the inverter keeps its voltage.
      const volts = d.volts ? `${d.volts} V ${Number(d.phase) === 3 ? "3-phase" : "1-phase"}` : "";
      if (p.invA) setLabel(p.invA, tall ? volts : `${num(d.cont)} kVA continuous`);
      if (p.invB) setLabel(p.invB, tall ? (d.surge !== null ? "" : "no surge rating given") : d.surge !== null ? `${num(d.surge)} kVA surge${d.surgeS ? `, ${d.surgeS} s` : ""}` : "no surge rating given");
      if (p.panelV) setLabel(p.panelV, tall ? "" : volts);
    }

    function fillOutage(frame, d) {
      const T = L.time;
      // Pixels only: the hours run to a whole number of 6-hour steps past the longer of the two times.
      // With solar, its hours too, up to three days; past that, or when it does not run down, the sun's line sits
      // at the right end.
      const sunAt = d.sun ? (d.sun.hours !== null ? d.sun.hours : Infinity) : null;
      const reach = Math.max(d.hours, d.all, sunAt !== null && sunAt <= 72 ? sunAt : 0, d.target || 0);
      const span = Math.max(24, Math.ceil((reach * 1.08) / 6) * 6);
      const x = (hr) => T.x + (Math.min(span, Math.max(0, hr)) / span) * T.w;
      const xd = x(d.hours);
      // The battery, straight from full to empty: the calculator's average, not a curve it worked.
      attr(p.energy, { d: `M${T.x},${T.bottom} L${T.x},${T.top} L${xd},${T.bottom} Z` });
      attr(p.allLine, { points: `${T.x},${T.top} ${x(d.all)},${T.bottom}` });
      if (p.eA) {
        if (p.eA2) { setLabel(p.eA, d.energyAc); setLabel(p.eA2, `from ${d.energyFrom.replace(/ percent\b/, "%")}`); }
        else setLabel(p.eA, `${d.energyAc}, from ${d.energyFrom}`);
        // The phone says the same in fewer words, at a size read outdoors.
        const avg = tall ? `Solid: ${d.avgKw} average, empty at ${d.hoursText}` : `Solid: straight at the ${d.avgKw} average, empty at ${d.hoursText}`;
        const all = tall ? `dashed: all loads at once, ${d.allKw}, ${d.allText}` : `dashed: every load at once, ${d.allKw}, ${d.allText}`;
        if (p.allT) { setLabel(p.avgT, avg); setLabel(p.allT, all[0].toUpperCase() + all.slice(1)); }
        else setLabel(p.avgT, `${avg}. ${all[0].toUpperCase() + all.slice(1)}`);
      }

      // Rooms: lit to the hour the battery is empty, night after it. A room set to 0 hours a day is shed.
      clear(p.rooms); clear(p.walls); clear(p.roomWords);
      const n = Math.max(1, d.loads.length);
      const pitch = (T.roomsEnd - T.rooms) / n;
      const ws = Math.max(1, Math.ceil(span / 48));
      const hourW = x(ws) - x(0);
      d.loads.forEach((l, k) => {
        const head = L.names.inside && !thumb ? NAME_HEAD : 0;
        const y0 = T.rooms + k * pitch + head, h = pitch - head;
        const shed = l.hoursIn === 0;
        if (shed) p.rooms.append(svg("rect", { x: T.x, y: y0, width: T.w, height: h, class: "essb-shed" }));
        else {
          p.rooms.append(svg("rect", { x: T.x, y: y0, width: Math.max(0, xd - T.x), height: h, class: "essb-lit" }));
          p.rooms.append(svg("rect", { x: xd, y: y0, width: Math.max(0, T.x + T.w - xd), height: h, class: "essb-dark" }));
        }
        for (let hr = 0; hr + ws <= span + 1e-9; hr += ws) {
          const on = !shed && hr + ws * 0.8 <= d.hours + 1e-9;
          const wx = x(hr) + hourW * 0.2;
          p.rooms.append(svg("rect", { x: wx, y: y0 + h * 0.24, width: hourW * 0.6, height: h * 0.5, class: on ? "essb-win-on" : "essb-win-off" }));
        }
        p.walls.append(svg("line", { x1: T.x, x2: T.x + T.w, y1: T.rooms + k * pitch + (k ? 0 : head), y2: T.rooms + k * pitch + (k ? 0 : head), class: "essb-floor" }));
        if (thumb) return;
        // The room's words: beside it on a wide sheet, over it on a phone.
        const g = group(p.roomWords, {});
        const N = L.names;
        if (!N.inside) {
          const ty = T.rooms + k * pitch + pitch / 2;
          roomIcon(g, l.name, N.x + 9, ty - 9);
          let nx = N.x + 24;
          label(g, l.name, { x: nx, y: ty - 4, size: F.note, cls: "t-name essb-halo", max: N.w - 24 });
          label(g, shed ? "shed: 0 h a day" : `${l.kwText}, ${l.hoursText}`, { x: nx, y: ty + 13, size: F.small, cls: shed ? "t-val essb-halo" : "t-note essb-halo", max: N.w - 24 });
          if (l.motor) { g.append(svg("circle", { cx: N.x + 9, cy: ty + 10, r: 8.5, class: "essb-m" })); label(g, "M", { x: N.x + 9, y: ty + 14.5, size: 13, anchor: "middle", cls: "t-name" }); }
          // Its hours a day, one cell an hour.
          const cw = Math.min(7, (N.w - 24) / 24);
          for (let c = 0; c < 24; c++) g.append(svg("rect", { x: nx + c * cw, y: ty + 18, width: cw - 1.2, height: 5, class: c < l.hoursIn ? "essb-cell-on" : "essb-cell-off" }));
        } else {
          // Each name row sits in its own band over the room, set in from the walls.
          const ty = T.rooms + k * pitch + 19;
          roomIcon(g, l.name, N.x + 15, ty - 5);
          label(g, l.name + (l.motor ? " (motor)" : ""), { x: N.x + 29, y: ty, size: F.note, cls: "t-name", max: 220 });
          label(g, shed ? "shed: 0 h a day" : `${l.kwText}, ${l.hoursText}`, { x: N.x + N.w - 9, y: ty, size: F.small, cls: shed ? "t-val" : "t-note", anchor: "end", max: 180 });
        }
      });
      p.walls.append(svg("rect", { x: T.x, y: T.rooms + (L.names.inside && !thumb ? NAME_HEAD : 0), width: T.w, height: T.roomsEnd - T.rooms - (L.names.inside && !thumb ? NAME_HEAD : 0), class: "essb-wall" }));
      p.nRooms = d.loads.length;
      fillSun(d, x, xd, span);
      attr(p.darkLine, { d: upright(xd) });
      // The hour it goes dark, at its line.
      const big = thumb ? d.hoursText : `Dark at about ${d.hoursText}`;
      setLabel(p.big, big);
      const bw = big.length * (thumb ? 64 : F.big) * 0.55;
      // Clear of the battery on a phone, where it stands beside these words.
      const bigEnd = tall && !thumb ? L.cab.x - 10 : L.w - 6;
      if (xd + 10 + bw < bigEnd) attr(p.big, { x: xd + 10, "text-anchor": "start" });
      else attr(p.big, { x: Math.min(bigEnd, Math.max(xd - 10, 6 + bw)), "text-anchor": "end" });
      if (p.darkWord) {
        const darkW = T.x + T.w - xd;
        // With solar, the word sits past the sun's line, where it is dark either way.
        const after = d.sun ? (p.sunAt !== null ? p.sunAt : Infinity) : xd;
        attr(p.darkWord, { x: after + 10, y: T.roomsEnd - 8 });
        setLabel(p.darkWord, T.x + T.w - after > 70 && darkW > 70 ? "dark" : "");
      }
      clear(p.ticks);
      const every = span > 36 ? 12 : 6;
      for (let hr = 0; hr <= span; hr += every) {
        const tx = x(hr);
        p.ticks.append(svg("line", { x1: tx, x2: tx, y1: T.axis, y2: T.axis + 6, class: "essb-tick" }));
        if (!thumb) label(p.ticks, hr === span ? `${hr} h` : String(hr), { x: tx, y: T.axis + 21, size: F.small, anchor: hr === span ? "end" : "middle", cls: "t-note" });
      }
      fillTarget(d, x, every, span);
      // On the phone the answer beside it already says whether solar was counted.
      if (p.note) setLabel(p.note, [tall ? "" : d.note, d.day ? `${d.day} at the hours given.` : ""].filter(Boolean).join(" "));

    }

    // The hours it has to last: a dotted line at that hour through the rooms, a tip on the hours line and,
    // under it, the words with the tool's mark; the hour numbers it would sit on step aside.
    function fillTarget(d, x, every, span) {
      const T = L.time;
      clear(p.tMark);
      if (d.target === null) {
        attr(p.tLine, { visibility: "hidden" }); attr(p.tUnder, { visibility: "hidden" }); attr(p.tTip, { visibility: "hidden" });
        if (p.tWords) setLabel(p.tWords, "");
        return;
      }
      const xt = x(d.target);
      const td = gapAround(upright(xt), xt);
      attr(p.tUnder, { d: td, visibility: "visible" });
      attr(p.tLine, { d: td, visibility: "visible" });
      attr(p.tTip, { d: `M${xt - 6},${T.axis + 9} L${xt + 6},${T.axis + 9} L${xt},${T.axis + 1} Z`, visibility: "visible" });
      if (!p.tWords) return;
      const text = `has to last ${num(d.target)} h`;
      setLabel(p.tWords, text);
      let w = text.length * F.small * 0.56;
      try { if (p.tWords.isConnected) w = p.tWords.getComputedTextLength() || w; } catch { /* no layout */ }
      const full = w + 20;
      const cx = Math.max(T.x + full / 2, Math.min(T.x + T.w - full / 2, xt + 10));
      attr(p.tWords, { x: cx + 10, y: T.axis + 24 });
      stateShape(p.tMark, d.targetState, { x: cx + 10 - w / 2 - 11, y: T.axis + 19, size: 14 });
      // Hour numbers under the words give way.
      for (const n of p.ticks.querySelectorAll ? p.ticks.querySelectorAll("text") : []) {
        const nx = Number(n.getAttribute("x"));
        const nw = String(n.textContent).length * F.small * 0.6;
        const a = n.getAttribute("text-anchor");
        const l = a === "end" ? nx - nw : nx - nw / 2, rr = a === "end" ? nx : nx + nw / 2;
        if (rr > cx - full / 2 - 4 && l < cx + full / 2 + 4) n.setAttribute("visibility", "hidden");
      }
    }

    // Breaks an upright path at x wherever words stand on it, so the dotted line never runs through them.
    function gapAround(path, xAt) {
      const boxes = [];
      for (const n of layer.words.querySelectorAll ? layer.words.querySelectorAll("text") : []) {
        const t = String(n.textContent || "");
        if (!t || n.getAttribute("visibility") === "hidden") continue;
        let b = null;
        try { if (n.isConnected && n.getBBox) { const r = n.getBBox(); if (r.width) b = { x0: r.x, x1: r.x + r.width, y0: r.y, y1: r.y + r.height }; } } catch { /* no layout */ }
        if (!b) {
          const size = Number(n.dataset?.size || n.getAttribute("font-size") || F.small);
          const w = t.length * size * 0.56, nx = Number(n.getAttribute("x")), ny = Number(n.getAttribute("y"));
          const an = n.getAttribute("text-anchor");
          const x0 = an === "end" ? nx - w : an === "middle" ? nx - w / 2 : nx;
          b = { x0, x1: x0 + w, y0: ny - size, y1: ny + size * 0.3 };
        }
        if (xAt > b.x0 - 4 && xAt < b.x1 + 4) boxes.push([b.y0 - 3, b.y1 + 3]);
      }
      if (!boxes.length) return path;
      let out = "";
      for (const m of path.matchAll(/M([\d.-]+),([\d.-]+)((?: V[\d.-]+)+)/g)) {
        const ys = [Number(m[2]), ...m[3].trim().split(/\s+/).map((v) => Number(v.slice(1)))];
        let a0 = ys[0];
        const a1 = ys[ys.length - 1];
        let runs = [[a0, a1]];
        for (const [g0, g1] of boxes) runs = runs.flatMap(([r0, r1]) => (g1 <= r0 || g0 >= r1 ? [[r0, r1]] : [[r0, g0], [g1, r1]].filter(([u, v]) => v - u > 2)));
        for (const [r0, r1] of runs) out += `M${m[1]},${r0} V${r1} `;
      }
      return out || "M0,0";
    }

    // An upright line at x from over the energy to the axis, with gaps over the phone's name bands.
    function upright(x) {
      const T = L.time;
      const head = L.names.inside && !thumb ? NAME_HEAD : 0;
      if (!head) return `M${x},${T.top - 6} V${T.axis}`;
      // On a phone the battery's percent sits just over the energy's top right, so the lines start under it.
      const n = Math.max(1, p.nRooms || 1), pitch = (T.roomsEnd - T.rooms) / n;
      let dd = `M${x},${T.top + 12} V${T.rooms}`;
      for (let k = 0; k < n; k++) dd += ` M${x},${T.rooms + k * pitch + head} V${T.rooms + (k + 1) * pitch}`;
      return dd + ` V${T.axis}`;
    }

    // Solar recharge: from the dark hour to the tool's hours with the sun, the rooms are lit only if it comes.
    function fillSun(d, x, xd, span) {
      const T = L.time;
      clear(p.sunBand);
      if (p.sunT) { setLabel(p.sunT, ""); setLabel(p.sunT2, ""); }
      if (!d.sun) { attr(p.sunLine, { visibility: "hidden" }); return; }
      const past = d.sun.hours === null || d.sun.hours > span;
      const xs = past ? T.x + T.w : x(d.sun.hours);
      const head = L.names.inside && !thumb ? NAME_HEAD : 0;
      // Room by room, under each name band, and not on a shed room.
      const n = Math.max(1, d.loads.length), pitch = (T.roomsEnd - T.rooms) / n;
      if (xs > xd) d.loads.forEach((l, k) => {
        if (l.hoursIn === 0) return;
        p.sunBand.append(svg("rect", { x: xd, y: T.rooms + k * pitch + head, width: xs - xd, height: pitch - head, class: "essb-sunband" }));
      });
      const hide = past && d.sun.holds;
      attr(p.sunLine, { d: upright(xs), visibility: hide ? "hidden" : "visible" });
      p.sunAt = hide ? null : xs;
      if (!p.sunT) return;
      // Its words beside its line, clear of the dark hour's line and the sheet's edge; shorter if they must be.
      const tail = d.sun.holds ? "does not run down over a full day" : `about ${d.sun.hoursText}${past ? ", past the end" : ""}`;
      const tries = [[`with ${d.sun.kwh} of solar a day`, tail], [`with solar: ${d.sun.holds ? "does not run down" : `about ${d.sun.hoursText}`}`, ""],
        [d.sun.holds ? "solar: holds" : `solar: ${d.sun.hoursText}`, ""]];
      const y1 = T.top + (tall ? 26 : 14);
      const wOf = (node, t) => { setLabel(node, t); try { const w = node.getComputedTextLength(); if (w) return w; } catch { /* no layout */ } return t.length * F.small * 0.56; };
      const right = T.x + T.w - (tall ? 62 : 2);
      let done = false;
      for (const [a1, a2] of tries) {
        const w = Math.max(wOf(p.sunT, a1), a2 ? wOf(p.sunT2, a2) : 0);
        const spots = [];
        if (!hide && xs + 8 + w <= right) spots.push([xs + 8, "start"]);
        if (xs - 8 - w >= xd + 8) spots.push([xs - 8, "end"]);
        // Else to the left of the dark hour, over the energy, clear of the dashed every-load line.
        const allX = T.x + (x(d.all) - T.x) * ((y1 + 17 - T.top) / (T.bottom - T.top));
        if (xd - 8 - w >= Math.max(T.x + 4, allX + 8)) spots.push([xd - 8, "end"]);
        if (!spots.length) continue;
        const [tx, anchor] = spots[0];
        attr(p.sunT, { x: tx, y: y1, "text-anchor": anchor });
        attr(p.sunT2, { x: tx, y: y1 + 17, "text-anchor": anchor });
        setLabel(p.sunT, a1); setLabel(p.sunT2, a2);
        done = true;
        break;
      }
      if (!done) { setLabel(p.sunT, ""); setLabel(p.sunT2, ""); }
    }

    function fillStarts(frame, d) {
      const S = L.starts;
      clear(p.sCols); clear(p.sColWords);
      const motors = d.loads.filter((l) => l.start);
      const cols = [{ kind: "run", name: "Running", total: d.running.split(" of ")[0], totalA: d.runA, state: d.runState }]
        .concat(motors.slice(0, tall ? 3 : 4).map((l) => ({ kind: "start", name: l.name, ...l.start })));
      // Pixels only. The tallest thing on the plot reaches nearly to its top.
      const R = thumb ? 24 : 26;
      const max = Math.max(d.cont, d.surge || 0, ...cols.map((c) => c.totalA));
      const y = (kva) => S.base - (Math.max(0, kva) / max) * (S.base - S.top - R);
      const lines = [y(d.cont)].concat(d.surge !== null ? [y(d.surge)] : []);
      const plotX = S.x + 4, plotW = S.w - (tall ? 8 : 140);
      const gap = plotW / cols.length;
      const colW = Math.min(S.colW, gap - (tall ? 14 : 18));
      const sheetW = tall ? 480 : 1000;
      const xr = S.x + S.w;

      // Everything drawn so far, so each set of words can find a clear place.
      const taken = [];
      const clash = (b, own) => taken.some((o) => o.own !== own && b.x0 < o.x1 && o.x0 < b.x1 && b.y0 < o.y1 && o.y0 < b.y1);
      const lineIn = (y0, y1) => lines.some((ly) => ly > y0 - 1.5 && ly < y1 + 1.5);
      const box = (node) => {
        try { const b = node.getBBox(); if (b.width) return { x0: b.x, y0: b.y, x1: b.x + b.width, y1: b.y + b.height }; } catch { /* no layout */ }
        const s = Number(node.dataset?.size || 14), n = String(node.textContent || "").length;
        return { x0: 0, y0: -s * 0.8, x1: n * s * 0.56, y1: s * 0.25 };
      };
      const shift = (b, dx, dy) => ({ x0: b.x0 + dx, y0: b.y0 + dy, x1: b.x1 + dx, y1: b.y1 + dy });
      const knock = [];   // stretches of a limit line hidden behind words set beside a column
      // The longest run between a and b that nothing in `blocked` ([top, bottom] pairs) or a line crosses.
      const freeRun = (a, b, blocked) => {
        const cutsAt = lines.map((v) => [v - 1, v + 1]).concat(blocked).filter(([u, v]) => v > a && u < b).sort((m, n) => m[0] - n[0]);
        let at = a, best = null;
        for (const [u, v] of cutsAt.concat([[b, b]])) { if (u - at > (best ? best[1] - best[0] : 0)) best = [at, u]; at = Math.max(at, v); }
        return best;
      };

      // The key: what the two colours of a start column are. Fixed, whatever the job.
      if (!thumb) {
        const kx = tall ? S.x : 660, ky = tall ? S.base + 74 : S.title;
        const kx2 = kx + (tall ? 176 : 140);
        p.sCols.append(svg("rect", { x: kx, y: ky - 11, width: 15, height: 11, class: "essb-others" }));
        const k1 = label(p.sCols, "others running", { x: kx + 21, y: ky, size: F.small, cls: "t-note" });
        p.sCols.append(svg("rect", { x: kx2, y: ky - 11, width: 15, height: 11, class: "essb-lr" }));
        const k2 = label(p.sCols, "this motor starting", { x: kx2 + 21, y: ky, size: F.small, cls: "t-note" });
        taken.push({ ...box(k1), own: "key" }, { ...box(k2), own: "key" }, { x0: kx, y0: ky - 12, x1: kx2 + 16, y1: ky, own: "key" });
        if (p.eqTitle) taken.push({ ...box(p.eqTitle), own: "key" });
        if (tall) taken.push({ x0: S.x, y0: S.top - 40, x1: xr, y1: S.top - 14, own: "key" });
      }

      // The columns.
      const geo = cols.map((c, k) => {
        const cx = plotX + gap * (k + 0.5), x0 = cx - colW / 2, yt = y(c.totalA);
        const g = group(p.sCols, {});
        const gw = group(p.sColWords, {});
        const lrCls = `essb-lr ${c.state === "fail" ? "st-fail" : ""}`;
        const yo = c.kind === "start" && c.othersA !== null ? y(c.othersA) : null;
        if (c.kind === "run") g.append(svg("rect", { x: x0, y: yt, width: colW, height: S.base - yt, class: "essb-run" }));
        else if (yo !== null) {
          g.append(svg("rect", { x: x0, y: yo, width: colW, height: S.base - yo, class: "essb-others" }));
          g.append(svg("rect", { x: x0, y: yt, width: colW, height: yo - yt, class: lrCls }));
        } else g.append(svg("rect", { x: x0, y: yt, width: colW, height: S.base - yt, class: lrCls }));
        // The light end the check gives, when it differs from the heavy end the column is drawn to.
        const heavy = c.kind === "start" && c.lightA !== null && c.lightA < c.totalA - 0.05;
        const yl = heavy ? y(c.lightA) : null;
        if (heavy) g.append(svg("line", { x1: x0 - 6, x2: x0 + colW + 6, y1: yl, y2: yl, class: "essb-light" }));
        taken.push({ x0, y0: yt, x1: x0 + colW, y1: S.base, own: k });
        return { c, k, cx, x0, yt, yo, yl, g, inside: [] };
      });

      if (thumb) {
        geo.forEach(({ c, cx, yt, g }) => stateShape(group(g, {}), c.state, { x: cx, y: S.base - yt > 40 ? yt + 18 : yt - 18, size: 24 }));
        drawLines();
        return;
      }

      // Place a set of words (a group drawn at 0,0) for column `G` at the height `at`: inside the column under
      // `at`, above it, or beside it with a leader, in that order, never across a limit line except beside,
      // where the line stops behind the words.
      const place = (G, node, at, opts) => {
        // The words' box with their backing, 3 all round.
        const raw = box(node), lb = { x0: raw.x0 - 3, y0: raw.y0 - 3, x1: raw.x1 + 3, y1: raw.y1 + 3 };
        const w = lb.x1 - lb.x0, h = lb.y1 - lb.y0;
        const { x0, cx, k } = G;
        const tries = [];
        if (opts.inside) {
          const bottom = opts.insideTo;
          const y0 = at + 2;
          tries.push({ how: "inside", b: { x0: cx - w / 2, y0, x1: cx + w / 2, y1: y0 + h }, ok: (b) => w <= colW - 2 && b.y1 <= bottom && !lineIn(at, b.y1) && !clash(b, k) });
        }
        if (opts.above) {
          const y1 = at - 3;
          tries.push({ how: "above", b: { x0: cx - w / 2, y0: y1 - h, x1: cx + w / 2, y1 }, ok: (b) => b.y0 >= S.top - 6 && !lineIn(b.y0, at) && !clash(b, k) });
        }
        // Beside: level with the height it names, or a step down or up from it with the leader slanting,
        // but never across a line from that height.
        for (const dy of [0, h + 1, -(h + 1), 2 * (h + 1)]) for (const side of ["right", "left"]) {
          const bx0 = side === "right" ? x0 + colW + 8 : x0 - 8 - w;
          tries.push({ how: side, b: { x0: bx0, y0: at + dy - h / 2, x1: bx0 + w, y1: at + dy + h / 2 }, ok: (b) => b.x0 >= S.x - 4 && b.x1 <= sheetW - 4 && b.y0 >= S.top - 6 && b.y1 <= S.base && !clash(b, k) && !lineIn(Math.min(at, at + dy), Math.max(at, at + dy)) });
        }
        // Failing every place, beside on whichever side stays on the sheet.
        const onSheet = (t) => t.b.x0 >= S.x - 4 && t.b.x1 <= sheetW - 4;
        // A second figure with nowhere clear on the phone is left to the answer beside the picture.
        if (opts.optional && tall && !tries.some((t) => t.ok(t.b))) { node.setAttribute("visibility", "hidden"); return "hidden"; }
        const pick = tries.find((t) => t.ok(t.b)) || (tall ? tries.find((t) => (t.how === "right" || t.how === "left") && onSheet(t) && !clash(t.b, k)) : null) || tries.find((t) => t.how === "right");
        const b = pick.b;
        node.setAttribute("transform", `translate(${b.x0 - lb.x0} ${b.y0 - lb.y0})`);
        if (pick.how !== "inside") attr(opts.back, { x: lb.x0, y: lb.y0, width: w, height: h });
        else node.setAttribute("class", "essb-inside");
        if (pick.how === "right" || pick.how === "left") {
          const lx = pick.how === "right" ? x0 + colW : x0, ex = pick.how === "right" ? b.x0 : b.x1;
          G.g.append(svg("line", { x1: lx, x2: ex, y1: at, y2: (b.y0 + b.y1) / 2, class: "essb-leader" }));
          lines.forEach((ly, n) => { if (ly > b.y0 - 1 && ly < b.y1 + 1) knock.push({ n, x0: b.x0 - 1, x1: b.x1 + 1 }); });
        }
        taken.push({ ...b, own: pick.how === "inside" ? `in${k}` : "words" });
        if (pick.how === "inside") G.inside.push([b.y0 - 2, b.y1 + 2]);
        node.dataset.placed = pick.how; node.dataset.at = String(at);
        return pick.how;
      };

      geo.forEach((G) => {
        const { c, yt, yo, yl } = G;
        // The column's total and its mark.
        const head = group(G.g, { "data-keep-clear": "a column's total" });
        const back = svg("rect", { width: 0, height: 0, class: "essb-back" });
        head.append(back);
        const t = label(head, c.total, { x: 19, y: 0, size: F.val + 1, cls: c.state === "fail" ? "t essb-fail-t" : "t-name" });
        stateShape(head, c.state, { x: 8, y: -6, size: 16 });
        void t;
        const below = [yl, yo, S.base].filter((v) => v !== null && v > yt + 0.5);
        place(G, head, yt, { inside: true, insideTo: Math.min(...below), above: true, back });
        // The light end, at its dashed mark.
        if (yl !== null) {
          const lg = group(G.g, { "data-keep-clear": "a start's light end" });
          const lback = svg("rect", { width: 0, height: 0, class: "essb-back" });
          lg.append(lback);
          // On a phone, in two short lines, so it fits beside a column.
          if (tall) { label(lg, "light end", { x: 0, y: 0, size: F.small, cls: "t-note" }); label(lg, `${c.light} kVA`, { x: 0, y: 19, size: F.small, cls: "t-val" }); }
          else label(lg, `light end ${c.light} kVA`, { x: 0, y: 0, size: F.small, cls: "t-val" });
          const next = [yo, S.base].filter((v) => v !== null && v > yl + 0.5);
          place(G, lg, yl, { inside: true, insideTo: Math.min(...next), above: false, back: lback, optional: true });
        }
      });
      // Inside each start column, its two parts' figures, where a clear stretch is tall enough.
      const pair = (g, cx, run, top, bottom) => {
        const step = tall ? 19 : 17;
        if (!run || run[1] - run[0] < (tall ? 46 : 42)) return;
        const c0 = (run[0] + run[1]) / 2 - 0.5;
        label(g, top, { x: cx, y: c0 - 3, size: F.small, anchor: "middle", cls: "t-note essb-inside", max: colW - 6 });
        label(g, bottom, { x: cx, y: c0 - 3 + step, size: F.small, anchor: "middle", cls: "t-val essb-inside", max: colW - 6 });
      };
      geo.forEach(({ c, cx, yt, yo, yl, g, inside }) => {
        if (c.kind !== "start" || yo === null) return;
        const blocked = inside.concat(yl !== null ? [[yl - 1, yl + 1]] : []);
        pair(g, cx, freeRun(yt, yo, blocked), "starting", `${c.lr} kVA`);
        pair(g, cx, freeRun(yo, S.base, blocked), "others on", `${c.others} kVA`);
      });
      geo.forEach(({ c, cx, g }) => {
        label(g, c.kind === "run" ? "Running" : c.name, { x: cx, y: S.base + (tall ? 22 : 19), size: F.small, anchor: "middle", cls: "t-name", max: gap - 4 });
        label(g, c.kind === "run" ? "everything on" : "starting", { x: cx, y: S.base + (tall ? 43 : 36), size: F.small, anchor: "middle", cls: "t-note", max: gap - 4 });
      });
      drawLines();

      // The two limit lines, stopped behind any words set beside a column; their words at the right end on
      // a wide sheet, on whichever side of the line is clear, and in a key over the plot on a phone.
      function drawLines() {
        const seg = (n, ly) => {
          const gaps = knock.filter((g) => g.n === n).sort((a, b) => a.x0 - b.x0);
          let at = S.x, dd = "";
          for (const g of gaps) { if (g.x0 > at) dd += `M${at},${ly} H${g.x0} `; at = Math.max(at, g.x1); }
          if (at < xr) dd += `M${at},${ly} H${xr}`;
          return dd.trim() || `M${S.x},${ly} H${S.x}`;
        };
        attr(p.sLim, { d: seg(0, lines[0]) });
        if (d.surge !== null) attr(p.sSurge, { d: seg(1, lines[1]), visibility: "visible" });
        else attr(p.sSurge, { visibility: "hidden" });
        if (thumb) return;
        const surgeWords = d.surge !== null ? `${num(d.surge)} kVA surge${d.surgeS ? `, ${d.surgeS} s` : ""}` : "";
        if (tall) {
          const ky = S.top - 22;
          attr(p.kLim, { x1: S.x, x2: S.x + 26, y1: ky - 5, y2: ky - 5 });
          if (p.sLimT) { attr(p.sLimT, { x: S.x + 32, y: ky, "text-anchor": "start" }); setLabel(p.sLimT, `${num(d.cont)} kVA continuous`); }
          const kx = S.x + 226;
          attr(p.kSurge, { x1: kx, x2: kx + 26, y1: ky - 5, y2: ky - 5, visibility: d.surge !== null ? "visible" : "hidden" });
          if (p.sSurgeT) { attr(p.sSurgeT, { x: kx + 32, y: ky, "text-anchor": "start" }); setLabel(p.sSurgeT, surgeWords); }
          return;
        }
        const put = (node, ly, words) => {
          if (!node) return;
          setLabel(node, words);
          if (!words) return;
          // At the right end of the line, over it or under it; failing that, at its left end.
          for (const [x, anchor] of [[xr, "end"], [S.x, "start"]]) for (const dy of [-6, 17]) {
            attr(node, { x, y: ly + dy, "text-anchor": anchor });
            const b = box(node);
            if (!clash(b, "line") && !lineIn(b.y0, b.y1)) { taken.push({ ...b, own: "lineword" }); return; }
          }
          attr(node, { x: xr, y: ly - 6, "text-anchor": "end" });
        };
        if (d.surge !== null) put(p.sSurgeT, lines[1], surgeWords); else if (p.sSurgeT) setLabel(p.sSurgeT, "");
        put(p.sLimT, lines[0], `${num(d.cont)} kVA continuous`);
      }
    }

    return (frame) => {
      const i = frame.inputs;
      const key = JSON.stringify([(i.loads || []).length, tall, thumb]);
      if (key !== shape) { p = makeParts(frame); shape = key; }
      const d = read(frame);
      fillBattery(frame, d);
      fillOutage(frame, d);
      fillStarts(frame, d);
      root.setAttribute("data-state", d.worstState);
    };
  },
};

// ---------- the home page's thumbnail ----------
// One bold subject and the card's figure, on the kit's shared frame (kit/thumb.js), with no other words.
import * as T from "../kit/thumb.js";

function thumbPicture(root, headline) {
  const t = T.frame(root), d = T.draw(t.art);
  // An outage at night: the building half dark, its critical loads still lit from the battery beside it.
  T.night(t.art, { x: 18, y: 16, w: 444, h: 180 });
  d("rect", { x: 56, y: 34, width: 268, height: 162, style: { fill: "var(--night-2)", stroke: "var(--night-ink-2)", "stroke-width": 2.5 } });
  for (let r = 0; r < 4; r++) for (let c = 0; c < 6; c++) {
    d("rect", { x: 72 + c * 41, y: 48 + r * 36, width: 28, height: 22, style: { fill: c < 3 ? "#ffe7a8" : "#0a1d3a", stroke: c < 3 ? "none" : "var(--night-ink-2)", "stroke-width": 1.2 } });
  }
  d("path", { d: "M324 170 L360 170", style: { stroke: "var(--amber)", "stroke-width": 6 } });
  d("rect", { x: 360, y: 92, width: 78, height: 104, rx: 5, style: { fill: "#d5dee9", stroke: "var(--night-ink)", "stroke-width": 3 } });
  const charge = T.group(t.art, {});
  return (f) => {
    T.clear(charge);
    const full = Math.max(0, Math.min(100, T.n(f.inputs.charge_at_outage_percent))) / 100;
    T.draw(charge)("rect", { x: 372, y: 104 + 80 * (1 - full), width: 54, height: 80 * full, style: { fill: "var(--pass)" } });
    const h = headline(f);
    t.figure(`${h.value} ${h.unit}`.trim(), h.state);
  };
}
