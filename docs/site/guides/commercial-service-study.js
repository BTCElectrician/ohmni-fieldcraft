// The walk-through for card 03, the load on a commercial service. Words and pixels only: every figure named here
// is an input or is read from the commercial-service-study tool's own result (tests/test_walks.py runs each step
// and choice).

import { svg, group, clear, label, equipment, gauge, num } from "../kit/stage.js";

const SIZES = ["8", "6", "4", "3", "2", "1", "1/0", "2/0", "3/0", "4/0"];
const MAINS = ["60", "70", "80", "90", "100", "110", "125", "150", "175", "200"];
const GEAR = ["60", "100", "125", "150", "200", "225", "400"];
const PHASES = ["A", "B", "C"], PAIRS = ["A-B", "B-C", "C-A"];
const YES = "yes", NONE = "none", UNSURE = "unsure";
const SYSTEMS = { 208: ["208", "120"], 480: ["480", "277"] };

const awg = (size) => (/^\d+$/.test(size) ? `#${size}` : size);
const checkOf = (result, start) => (result.checks || []).find((c) => c.name.startsWith(start)) || {};
const failed = (result, start) => checkOf(result, start).state === "fail";
const close = (result, start) => checkOf(result, start).state === "marginal";
const heater = (inputs) => (inputs.loads || []).filter((l) => /EH-1/.test(l.source));

// What the main has to carry, both ways the tool adds it up, and the most the wire and gear let a main be.
function mainOf(result) {
  const text = String(checkOf(result, "Direct service protection").detail || "");
  const ceiling = (/([\d.]+) A conductor\/equipment ceiling/.exec(text) || [])[1];
  const two = /([\d.]+) A with the phase angles (?:and|but not) ([\d.]+) A added straight/.exec(text);
  const one = /([\d.]+) A on phase [A-C], the same/.exec(text), least = /the ([\d.]+) A ordinary service minimum/.exec(text);
  const [lo, hi] = two ? [two[1], two[2]] : one ? [one[1], one[1]] : least ? [least[1], least[1]] : [];
  return { ceiling, lo, hi, least: Boolean(least) };
}
// Too small for the load; a main bigger than the wire and gear allow; and no main can be both.
function main(result, inputs) {
  const m = mainOf(result), size = Number(inputs.service_device_a);
  return { ...m, small: m.lo !== undefined && size < Number(m.lo), big: m.ceiling !== undefined && size > Number(m.ceiling), stuck: m.ceiling !== undefined && Number(m.ceiling) < Number(m.lo) };
}
const phaseAmps = (result) => (result.answer || {}).phase_pre_adjustment_with_angles_a || null;
const heavy = (amps) => PHASES.reduce((most, p) => (Number(amps[p]) > Number(amps[most]) ? p : most), "A");
const two = (v) => num(v, { digits: 2 });

const VIEW = [0, 0, 440, 306];
function build(root) {
  const art = group(root, {}), words = group(root, {});
  return ({ inputs, result, reveal }) => {
    clear(art); clear(words);
    const say = (text, o) => label(words, text, { size: 21, ...o });
    const size = inputs.service_device_a, wire = inputs.phase_conductor_size, gear = inputs.service_equipment_limit_a;
    equipment.panelboard(art, { x: 12, y: 42, w: 112, h: 170 });
    say(size ? `${size} A main` : "Main ?", { x: 12, y: 28, cls: "t-name" });
    say(wire ? `${awg(wire)} copper wire` : "Wire ?", { x: 428, y: 28, anchor: "end", cls: "t-name" });
    // One bar for each hot, all on one scale, with the main marked across. Empty until the guess is made.
    const amps = reveal ? phaseAmps(result) : null, limit = size ? Number(size) : null;
    const scale = Math.max(limit || 1, ...(amps ? PHASES.map((p) => Number(amps[p])) : [0])) * 1.12;
    PHASES.forEach((p, i) => {
      const y = 52 + i * 56;
      say(p, { x: 146, y: y + 25, cls: "t-name" });
      const track = { x: 172, y, w: 256, h: 34 };
      if (!amps) { art.append(svg("rect", { x: track.x, y, width: track.w, height: track.h, class: "gauge-track" })); return; }
      gauge(art, track).update({ value: Number(amps[p]), limit, scale, state: limit !== null && Number(amps[p]) > limit ? "fail" : "none" });
    });
    const heat = heater(inputs);
    say(heat.length ? `Heater: ${heat.length} banks, ${num(heat[0].apparent_va)} VA each` : `${inputs.line_to_line_voltage_v}Y/${inputs.line_to_neutral_voltage_v} V${gear ? `, gear rated ${gear} A` : ""}`, { x: 12, y: 248, cls: "t-val" });
    if (!reveal) return;
    say(amps ? `Phase ${heavy(amps)}: ${two(amps[heavy(amps)])} A` : "Load: not settled yet", { x: 12, y: 288, size: 23, cls: "t-name" });
  };
}

// ---------- the person's job, in the study's own terms ----------

const covered = (a) => ![UNSURE, "2020", "2026"].includes(a.year);
const going = (a) => covered(a) && [undefined, YES].includes(a.plain);   // undefined: the whole count shows from the first question
const stopped = (a) => !covered(a) || a.plain !== YES;
const row = (connection, va, long) => ({ connection, apparent_va: String(va), power_factor: "1", reactive_direction: "unity",
  classification: long ? "continuous" : "noncontinuous", source: `${long ? "3 hours or more" : "The rest"} ${connection.replace("-N", "")}` });

function job(a, extras = a.extras) {
  const [ll, ln] = SYSTEMS[a.volts], known = a.year !== UNSURE;
  const base = {
    ...(known ? { nec_edition: Number(a.year), load_basis_edition: Number(a.year) } : {}),
    line_to_line_voltage_v: ll, line_to_neutral_voltage_v: ln, system_basis: "ABC four-wire wye",
  };
  if (stopped(a)) return { ...base, load_basis_established: false, loads: [], ordinary_installation_confirmed: false };
  const rows = [];
  for (const p of PHASES) for (const long of [true, false]) { const va = a.ln[`${p}${long ? "l" : "s"}`]; if (va) rows.push(row(`${p}-N`, va, long)); }
  if (a.ll !== NONE) for (const p of PAIRS) for (const long of [true, false]) { const va = a.ll[`${p}${long ? "l" : "s"}`]; if (va) rows.push(row(p, va, long)); }
  return {
    ...base, load_basis: `The engineer's load calculation, NEC ${a.year}, as typed into the walk-through`, load_basis_established: true, loads: rows,
    ...(extras === NONE ? {} : {
      phase_harmonic_bound_a: Object.fromEntries(PHASES.map((p) => [p, String(extras.hot)])), neutral_harmonic_bound_a: String(extras.neutral),
      harmonic_basis: extras.basis || "The engineer's figures, as typed into the walk-through",
      neutral_minimum_a: String(extras.least), neutral_minimum_basis: extras.basis || "The engineer's figure, as typed into the walk-through",
    }),
    installation_basis: "Told to the walk-through: one ordinary service, one copper set in raceway, 90 C wire, 75 C lugs, 30 C or cooler. Local amendments not checked",
    ordinary_installation_confirmed: true, phase_conductor_size: a.wire, neutral_conductor_size: a.neutral, ambient_c: 30, current_carrying_conductors: 4,
    service_device_a: a.main, service_equipment_limit_a: a.gear, device_basis: "Fixed-trip main and gear ratings as read off their labels",
    ...(a.fault === NONE ? {} : { fault: { available_a: String(a.fault.have), interrupting_a: String(a.fault.main), equipment_sccr_a: String(a.fault.gear), complete_terminal_basis_confirmed: true,
      source: "The utility's or engineer's fault figure at the main, and the ratings on the labels, as typed into the walk-through" } }),
  };
}
const AT_BEST = { hot: 0, neutral: 0, least: 0, basis: "Not known. Counted as zero only to see whether the job fails even at its best" };
const loadFails = (result) => (result.checks || []).some((c) => c.state === "fail" && !/interrupting|SCCR/.test(c.name));
const atBest = (a, result) => a.extras === NONE && Boolean(phaseAmps(result));

const loadFields = (who, most) => who.flatMap((p) => [{ id: `${p}l`, label: `${p}, 3+ hours`, unit: "VA", min: 0, max: most, whole: true },
  { id: `${p}s`, label: `${p}, the rest`, unit: "VA", min: 0, max: most, whole: true }]);
const most = (a) => (a.volts === 208 ? 30000 : 70000);
const looksLikeKva = (v) => (Object.values(v).some((x) => x > 0 && x < 100) ? "That's a very small load. Type VA, not kVA: 5 kVA is 5,000." : "");
const loadTold = (v, who) => who.map((p) => `${p} ${num(v[`${p}l`])} + ${num(v[`${p}s`])}`).join(", ") + " VA";

export default {
  steps: ["Guess", "Try it", "Your job"],
  terms: {
    service: "where the utility's power comes into the building: the main breaker, its gear, and the wires feeding it.",
    addendum: "a change to the drawings sent out after bidding started.",
    gear: "the steel box the main breaker sits in, with its bus bars.",
    "load calculation": "the engineer's table of what the whole building pulls, on each phase.",
    VA: "volts times amps, the size of a load. 1,000 VA is 1 kVA.",
    harmonics: "extra current that electronics push back onto the wires. LED lights, drives and computers make it.",
    "fault current": "the amps that rush in when a hot shorts out. Thousands of amps, for an instant.",
    "interrupting rating": "the most fault current a breaker can safely stop. It's on the label as AIC, AIR or kA.",
    SCCR: "short-circuit current rating: the most fault current the gear itself can take. It's on the gear's label.",
  },
  picture: { view: VIEW, build, describe: (i) => {
    const heat = heater(i);
    return `A ${i.line_to_line_voltage_v}Y/${i.line_to_neutral_voltage_v} volt service${i.service_device_a ? ` with a ${i.service_device_a} amp main and ${awg(i.phase_conductor_size)} copper wire` : ""}` +
      `${heat.length ? `, feeding a heater with ${heat.length} banks of ${num(heat[0].apparent_va)} VA` : ""}. One bar for each of the three phases.`;
  } },
  against: (result, inputs) => {
    const m = mainOf(result), size = inputs.service_device_a;
    if (m.lo === undefined) return "";
    if (m.least) return `The main is ${size} A. A service like this can't be under ${m.lo} A, so it's held to that.`;
    return `The main is ${size} A.${m.hi === m.lo ? "" : ` The load added up the safest way is ${m.hi} A.`}`;
  },

  guess: {
    title: "The heat changed after you bid it",
    say: (i) => [`You priced a [service] with a ${i.service_device_a} A main, ${i.service_equipment_limit_a} A [gear] and ${awg(i.phase_conductor_size)} copper wire. The electric heater had three banks, 6,000 [VA] each.`,
      `Then an [addendum] made each bank ${num(heater(i)[0].apparent_va)} VA.`],
    ask: "Does the service you priced still work?",
    choices: [
      { label: "Yes, it still carries it", right: (result, i) => !main(result, i).small && !loadFails(result) },
      { label: "No, but a bigger main breaker fixes it", right: (result, i) => main(result, i).small && !main(result, i).stuck },
      { label: "No, and a bigger breaker won't fix it", right: (result, i) => main(result, i).small && main(result, i).stuck },
    ],
    right: "Right. The main is too small, and it can't just be swapped.",
    wrong: "It doesn't work, and a new breaker alone won't fix it.",
    why: (result) => `The load outgrew the main. But the main can't be bigger than the gear and the wire allow, and here that stops at ${mainOf(result).ceiling} A. ` +
      "So it's new gear and new wire too. That's a change order, not a breaker.",
    next: "Next: change the heat",
  },

  turn: {
    title: "Now change the heat",
    say: () => ["Tap − to go back toward the bid. Watch all three phases drop."],
    unit: "step", less: "Less heat", more: "More heat",
    values: ["4000", "6000", "7000", "8000", "10000", "12000"],
    get: (i) => heater(i)[0].apparent_va,
    set: (i, v) => { for (const bank of heater(i)) bank.apparent_va = v; return i; },
    show: (v) => num(v),
    label: (v) => (v === "6000" ? "VA, as bid" : v === "10000" ? "VA, addendum" : "VA a bank"),
    over: (result, inputs) => {
      const amps = phaseAmps(result), p = heavy(amps);
      return [`Phase ${p} needs ${two(amps[p])} A. That's more than the main.`];
    },
    under: (result) => [close(result, "Direct service protection") ? "Too close to call. It fits the way a panel schedule adds it up, but not the safest way. The engineer has to settle it."
      : "It fits. This is why the heater's size matters so much on a small service."],
    fix: (i) => ({ label: "Try a 200 A service", inputs: { ...i, service_device_a: "200", service_equipment_limit_a: "200", phase_conductor_size: "4/0" }, after: "200 A main, 200 A gear and 4/0 hots." }),
    next: "Next: your job",
  },

  questions: [
    { id: "volts", short: "Voltage", title: "What voltage is the service?", few: true,
      where: "It's on the one-line and on the gear's label. If yours isn't one of these, stop here. This card doesn't cover it.",
      options: () => [{ value: 208, label: "208Y/120 V", note: "Three hots and a neutral" }, { value: 480, label: "480Y/277 V", note: "Three hots and a neutral" }] },
    { id: "year", short: "Code year", title: "What code year is the load calculation?", few: true,
      where: "You need the engineer's [load calculation], with the load on each phase. The code year is on it, or on the drawings' cover sheet, by NEC.",
      options: () => [{ value: "2023", label: "2023" }, { value: "2017", label: "2017" }, { value: "2020", label: "2020" }, { value: "2026", label: "2026" },
        { value: UNSURE, label: "I don't know, or there isn't one", told: "Don't know" }] },
    { id: "plain", short: "Ordinary", title: "Is all of this true?", few: true, when: covered,
      where: "One [service] with one main breaker, not a house, with more than two circuits. One set of copper wire in pipe, marked 90°C (THHN/THWN-2, XHHW-2), on lugs marked 75°C. " +
        "The wire never sits anywhere hotter than 86°F, a hot roof included.",
      options: () => [{ value: YES, label: "Yes, every bit of it", told: "Yes" }, { value: UNSURE, label: "No, or I'm not sure", told: "No, or not sure" }] },
    { id: "ln", short: "One-pole", title: "What are the one-pole loads on each phase?", when: going, many: true,
      where: "In the [load calculation], in [VA]: lights, receptacles, anything between one hot and the neutral. Keep loads that run 3 hours or more apart from the rest. " +
        "Use the numbers from before any 25% is added. Type 0 where there's none.",
      fields: (a) => loadFields(PHASES, most(a)), told: (a) => loadTold(a.ln, PHASES),
      check: (v) => (Object.values(v).every((x) => x === 0) ? "Type the load on at least one phase. If you don't have it, stop here and get it." : looksLikeKva(v)) },
    { id: "ll", short: "Two-pole", title: "What are the two-pole and three-pole loads?", when: going, many: true,
      where: "Anything hooked hot to hot, with no neutral. A-B means it lands on A and B. Put a two-pole load's full [VA] in one box. Put a third of a three-pole load in each. Type 0 where there's none.",
      fields: (a) => loadFields(PAIRS, most(a)), told: (a) => loadTold(a.ll, PAIRS), check: looksLikeKva,
      options: () => [{ value: NONE, label: "There aren't any", told: "None" }] },
    { id: "wire", short: "Hots", title: "What size are the service hots?", when: going,
      where: "On the one-line, or printed on the jacket. Copper only. Bigger than 4/0, or more than one set? Stop here.",
      options: () => SIZES.map((v) => ({ value: v, label: awg(v) })) },
    { id: "neutral", short: "Neutral", title: "What size is the neutral?", when: going,
      where: "It's the white or gray one. On the one-line it's often listed after the hots, with an N.",
      options: () => SIZES.map((v) => ({ value: v, label: awg(v) })) },
    { id: "main", short: "Main", title: "What size is the main breaker?", when: going,
      where: "On the handle, or by MCB on the one-line. This card stops at 200 A. If the main has a dial to set its amps, stop here.",
      options: () => MAINS.map((v) => ({ value: v, label: `${v} A` })) },
    { id: "gear", short: "Gear", title: "What is the gear rated?", when: going,
      where: "On the [gear]'s own label, by MAIN BUS or MAX AMPS. It can be different from the main breaker. If yours isn't listed, pick the next one down.",
      options: () => GEAR.map((v) => ({ value: v, label: `${v} A` })) },
    { id: "extras", short: "Extra amps", title: "What does the engineer add for electronics?", when: going,
      where: "LED lights, drives and computers add amps to the hots and the neutral, called [harmonics]. The [load calculation] gives them, along with the least the neutral has to carry. Type 0 only where the engineer says none.",
      fields: () => [{ id: "hot", label: "Added to each hot", unit: "A", min: 0, max: 200, note: "Different on each phase? Use the biggest." },
        { id: "neutral", label: "Added to the neutral", unit: "A", min: 0, max: 200 }, { id: "least", label: "Least the neutral must carry", unit: "A", min: 1, max: 400 }],
      options: () => [{ value: NONE, label: "I don't have these", note: "It can still catch a service that's too small" , told: "Don't have them" }] },
    { id: "fault", short: "Fault", title: "Can the gear take a short?", when: going,
      where: "The [fault current] at the main comes from the utility or the engineer's study. The main's [interrupting rating] and the gear's [SCCR] are on their labels, for your voltage. 22 kA is 22,000.",
      fields: () => [{ id: "have", label: "Fault current at the main", unit: "A", min: 1000, max: 200000 }, { id: "main", label: "Main's interrupting rating", unit: "A", min: 5000, max: 200000 },
        { id: "gear", label: "Gear's SCCR", unit: "A", min: 5000, max: 200000 }],
      options: () => [{ value: NONE, label: "I don't have all three", told: "Don't have them" }] },
  ],

  // Without the engineer's extra amps a yes can't be given, but a no still can: extra amps only make it worse.
  async run(a, ask) {
    if (stopped(a) || a.extras !== NONE) return job(a);
    const best = job(a, AT_BEST);
    return loadFails(await ask(best)) ? best : job(a);
  },

  outcome(result, a, inputs) {
    if (stopped(a)) {
      const year = a.year === UNSURE, other = !year && a.plain === undefined;
      return { good: false, lead: year ? "Stop here and get the load calculation." : other ? `This card can't check a ${a.year} job.` : "This service needs the engineer.", todo: [
        year ? "Without the engineer's load on each phase, any answer would be a guess. Ask your foreman or the engineer for it, and for the code year."
          : other ? "It only covers the 2017 and 2023 code. Send this one to the engineer."
            : "This card only covers a plain service. Find out which part isn't true, and take it to the engineer."] };
    }
    const m = main(result, inputs), wire = failed(result, "Phase conductor"), wireAll = wire || failed(result, "Phase conductor after");
    const neutral = failed(result, "Neutral conductor") || failed(result, "Grounded conductor");
    const stops = failed(result, "Device interrupting"), takes = failed(result, "Equipment SCCR");
    const stop = "Don't build it this way. Show your foreman, and get the engineer to look at it.";
    const noFault = a.fault === NONE, noExtras = a.extras === NONE;
    if ((result.checks || []).some((c) => c.state === "fail")) {
      const found = [
        [m.small, "The main is too small for this load."],
        [wireAll, "The hots are too small for this load."],
        [m.big, "The main is bigger than the wire and gear allow."],
        [neutral, "The neutral is too small."],
        [stops, "The main can't stop that much fault current."],
        [takes, "The gear can't take that much fault current."],
      ].filter(([yes]) => yes).map(([, text]) => text);
      const fits = m.small && !m.stuck ? MAINS.find((s) => Number(s) >= Number(m.hi) && Number(s) <= Number(m.ceiling)) : undefined;
      return { good: false, lead: found[0], next: fits ? { label: `Try a ${fits} A main`, answers: { main: fits } } : null, todo: [
        ...found.slice(1),
        ...(m.small && m.stuck ? [`A bigger main won't fix it. The wire and the gear only allow ${m.ceiling} A.`] : []),
        ...(fits ? [`The wire and the gear allow up to ${m.ceiling} A, so there may be room for a bigger main.`] : []),
        ...(m.lo !== undefined && Number(m.hi) > 200 ? ["It needs more than 200 A, and that's bigger than this card covers."] : []),
        stop] };
    }
    const tight = ["Direct service protection", "Phase conductor at", "Phase conductor after"].some((c) => close(result, c)), loose = close(result, "Neutral conductor");
    const settle = [
      ...(tight ? ["The hots or the main fit the way a panel schedule adds it up, but not the safest way. Ask the engineer for the load on the heaviest phase."] : []),
      ...(loose ? ["The neutral is fine for one phase, but not if all three added up on it. Ask the engineer for the most the neutral will carry."] : []),
    ];
    if (noExtras) {
      return { good: false, lead: "This can't be settled yet.", todo: ["Nothing came up too small so far, but that isn't a yes. Get the extra amps for electronics and the neutral's number from the engineer.",
        ...(noFault ? ["You also need the [fault current] at the main and the ratings on the labels."] : [])] };
    }
    if (noFault) {
      return { good: false, lead: tight || loose ? "It's too close to call, and one part is missing." : "The load fits. The fault part isn't settled.", todo: [...settle,
        "Get the [fault current] at the main from the utility or the engineer, and read the ratings off the main and the gear."] };
    }
    if (tight || loose) return { good: false, lead: "It's too close to call.", todo: settle };
    return { good: true, lead: "This service carries the load.", todo: ["That's by the numbers you typed. It's a study, not an approval: the engineer signs off on the service."] };
  },

  counted: (a, result) => (stopped(a) ? ["Nothing was figured for this job. The load, the wire and the main weren't looked at."] : [
    ...(atBest(a, result) ? ["You didn't have the engineer's extra amps, so they were counted as zero. That's the best it could be, and it still doesn't work."] : []),
    "Loads that run 3 hours or more are counted at 125%. The neutral is counted as a wire that makes heat. No credit is taken for loads that don't run together. " +
    "Your city may have stricter rules, and those aren't checked here. If any load is missing from what you typed, this answer is wrong."]),

  more: [
    { text: "What the utility can give you. Call them before the service goes in." },
    { text: "The fault current, if you only have the transformer's nameplate.", href: "card.html?card=09", link: "Available fault current, card 09" },
    { text: "Adding to a building that's already running? Use its real meter data.", href: "card.html?card=10", link: "Load study, card 10" },
    { text: "Grounding, bonding and working space aren't part of this." },
  ],

  // A made-up job, for someone with none in front of them. tests/test_walks.py answers it from what is found.
  practice: {
    say: "A small office building has a new service on the print, and you're checking it.",
    found: {
      volts: "The gear's label says 480Y/277 V.",
      year: "The drawings' cover sheet says NEC 2023.",
      plain: "One main breaker, a dozen circuits, and one set of copper THHN/THWN-2 in pipe. The lugs say 75°C, and it's all in a cool electrical room.",
      ln: "Each phase has 5,000 VA of lights that stay on all day, and 2,000 VA of outlets.",
      ll: "One three-pole heater, 27,000 VA, and it runs all day. A third of that is 9,000. Nothing else is hooked hot to hot.",
      wire: "The one-line says 3 #1 CU and 1 #1 CU N.",
      neutral: "The one-line says 3 #1 CU and 1 #1 CU N.",
      main: "The one-line says MCB 100 A.",
      gear: "The label says MAIN BUS 225 A.",
      extras: "The load calculation adds 5 amps to each hot and 5 to the neutral. It says the neutral has to carry at least 40.",
      fault: "The utility's letter says 14 kA at the main. The labels say 25 kA on the main and 25 kA on the gear.",
    },
    answers: { volts: 480, year: "2023", plain: "yes", ln: { Al: 5000, As: 2000, Bl: 5000, Bs: 2000, Cl: 5000, Cs: 2000 }, ll: { "A-Bl": 9000, "A-Bs": 0, "B-Cl": 9000, "B-Cs": 0, "C-Al": 9000, "C-As": 0 },
      wire: "1", neutral: "1", main: "100", gear: "225", extras: { hot: 5, neutral: 5, least: 40 }, fault: { have: 14000, main: 25000, gear: 25000 } },
  },
};
