// The walk-through for card Battery 2, backup when the power goes out. Words and pixels only: every figure named
// here is an input or is read from the ess-backup tool's own result (tests/test_walks.py runs each step and choice).
// A person's own job is two rows: the biggest motor, and everything else added up, all of it on the whole time.

import { group, clear, label, check, maybe, step, num, numberIn } from "../kit/stage.js";
import { draw, ink, night } from "../kit/thumb.js";

const SYSTEMS = { "208": [3, 208], "480": [3, 480], "240d": [3, 240], "240": [1, 240] };
const NONE = "none", FULL = "full";
const MOTOR = "The biggest motor", REST = "Everything else";
const BIGGER = { 12: 200, 16: 250, 24: 250 };   // the battery that covers each stop that fails: tests run each one

const line = (result, key) => String(maybe(result, ["answer", key], ""));
const average = (result) => (/About ([\d,.]+) h at the hours/.exec(line(result, "runtime")) || [])[1] || "";
const worstCase = (result) => (/; ([\d,.]+) h if the outage starts/.exec(line(result, "runtime")) || [])[1] || average(result);
const targetOf = (result) => check(result, "Runtime meets the target");
const runningOf = (result) => check(result, "Inverter carries the running load");
const hours = (text) => `${text} hour${text === "1" ? "" : "s"}`;
// "Walk-in cooler: 46 kVA with the others running, against 50 kVA", and the check behind it.
function hardest(result) {
  const m = /^(.+): ([\d,.]+) kVA with the others running, against ([\d,.]+) kVA/.exec(line(result, "hardest start"));
  return m ? { name: m[1], kva: m[2], limit: m[3], check: check(result, `Start ${m[1]}`) } : null;
}

const VIEW = [0, 0, 440, 312];
function build(root) {
  const art = group(root, {}), words = group(root, {});
  return ({ inputs, result, reveal }) => {
    clear(art); clear(words);
    const d = draw(art);
    const say = (text, o, white) => { const t = label(words, text, { size: 21, cls: "t-name", ...o }); if (white) t.setAttribute("style", "fill: var(--night-ink)"); };
    const lit = "#ffe7a8", dim = "color-mix(in srgb, var(--amber) 45%, #fff)";
    night(art, { x: 0, y: 0, w: 440, h: 186 });
    d("rect", { x: 0, y: 170, width: 440, height: 16, style: { fill: "var(--night-2)" } });
    d("path", { d: "M84 128 L200 128", style: { fill: "none", stroke: "var(--amber)", "stroke-width": 6 } });
    // The battery, filled to its charge.
    const full = Math.max(0, Math.min(100, Number(inputs.charge_at_outage_percent))) / 100;
    d("rect", { x: 34, y: 46, width: 26, height: 10, style: ink(2, "#b6c2d0") });
    d("rect", { x: 14, y: 54, width: 70, height: 118, rx: 5, style: { fill: "#d5dee9", stroke: "var(--night-ink)", "stroke-width": 2.5 } });
    d("rect", { x: 22, y: 62 + 102 * (1 - full), width: 54, height: 102 * full, style: { fill: "var(--blue)" } });
    for (let k = 1; k < 4; k++) d("line", { x1: 22, y1: 62 + k * 25.5, x2: 76, y2: 62 + k * 25.5, style: { stroke: "#d5dee9", "stroke-width": 3 } });
    // The inverter: DC in one side, AC out the other.
    d("rect", { x: 116, y: 102, width: 54, height: 54, rx: 4, style: { fill: "#fff", stroke: "var(--night-ink)", "stroke-width": 2.5 } });
    d("path", { d: "M116 156 L170 102 M123 111 h15 M123 118 h15", style: { fill: "none", stroke: "var(--ink)", "stroke-width": 2.5 } });
    d("path", { d: "M145 144 q5 -12 10 0 t10 0", style: { fill: "none", stroke: "var(--ink)", "stroke-width": 2.5 } });
    // The building, its backed-up rooms lit.
    d("rect", { x: 200, y: 50, width: 228, height: 122, style: { fill: "var(--night-2)", stroke: "var(--night-ink-2)", "stroke-width": 2.5 } });
    for (let r = 0; r < 3; r++) for (let c = 0; c < 6; c++) d("rect", { x: 212 + c * 36, y: 62 + r * 36, width: 25, height: 24, style: { fill: c < 4 ? lit : "#0a1d3a", stroke: c < 4 ? "none" : "var(--night-ink-2)", "stroke-width": 1.2 } });
    say(`${num(inputs.battery_kwh, { digits: 1 })} kWh`, { x: 12, y: 32 }, true);
    say(`${num(inputs.inverter_kva, { digits: 1 })} kVA`, { x: 143, y: 90, anchor: "middle" }, true);
    const need = inputs.target_hours ? Number(inputs.target_hours) : null;
    say(need === null ? "On battery" : `Needs ${num(need, { digits: 1 })} h`, { x: 428, y: 32, anchor: "end" }, true);
    if (!reveal) return;
    // How long it lasts: solid to the soonest it can run out, light to the average day, against the hours needed.
    const lo = numberIn(worstCase(result)), hi = numberIn(average(result)), X = 8, W = 424;
    const bar = (y, scale, parts, limit) => {
      const px = (v) => (W * Math.min(v, scale)) / scale;
      d("rect", { x: X, y, width: W, height: 18, style: ink(2, "var(--grid-2)") });
      for (const [from, to, fill] of parts) if (to > from) d("rect", { x: X + px(from), y, width: px(to) - px(from), height: 18, style: ink(1.4, fill) });
      if (limit !== null) d("line", { x1: X + px(limit), y1: y - 6, x2: X + px(limit), y2: y + 24, style: { stroke: "var(--ink)", "stroke-width": 5 } });
    };
    say(`Lasts ${worstCase(result)}${hi > lo ? ` to ${average(result)}` : ""} h`, { x: X, y: 212, cls: "t-val" });
    const t = targetOf(result);
    bar(222, Math.max(hi, need || 0, 0.1) * 1.08, [[0, lo, t && t.state === "fail" ? "var(--fail)" : "var(--amber)"], [lo, hi, dim]], need);
    const start = hardest(result), running = /^([\d,.]+) kVA of ([\d,.]+) kVA/.exec(line(result, "running load")) || [];
    const load = start ? start.kva : running[1], limit = start ? start.limit : running[2], bad = (start ? start.check : runningOf(result)) || {};
    say(start ? `Motor start: ${load} of ${limit} kVA` : `Running: ${load} of ${limit} kVA`, { x: X, y: 270, cls: "t-val" });
    bar(280, Math.max(numberIn(load), numberIn(limit)) * 1.08, [[0, numberIn(load), bad.state === "fail" ? "var(--fail)" : "color-mix(in srgb, var(--ink) 70%, var(--blue))"]], numberIn(limit));
  };
}

function job(a) {
  const [phase, volts] = SYSTEMS[a.system], total = a.battery.usable === undefined;
  const loads = [];
  if (a.rest.amps > 0 || a.motor === NONE) loads.push({ name: REST, amps: a.rest.amps, hours_per_day: 24 });
  if (a.motor === "line") loads.push({ name: MOTOR, amps: a.locked.amps, hours_per_day: 24, motor: "yes", starts: "across the line", lra: a.locked.lra });
  if (a.motor === "drive") loads.push({ name: MOTOR, amps: a.driven.amps, hours_per_day: 24, motor: "yes", starts: "drive" });
  return {
    battery_kwh: total ? a.battery.total : a.battery.usable, kwh_basis: total ? "total" : "usable",
    ...(total && a.kind !== "unsure" ? { chemistry: a.kind } : {}),
    charge_at_outage_percent: a.charge === FULL ? 100 : a.charge.percent,
    inverter_kva: a.inverter.kva,
    ...(a.inverter.surge !== undefined ? { surge_kva: a.inverter.surge, ...(a.inverter.seconds !== undefined ? { surge_seconds: a.inverter.seconds } : {}) } : {}),
    backup_volts: volts, backup_phase: phase, loads,
    ...(typeof a.target === "object" ? { target_hours: a.target.hours } : {}),
  };
}

export default {
  steps: ["Guess", "Try it", "Your job"],
  terms: {
    kWh: "how much energy the battery holds, like gallons in a tank.",
    kVA: "how much the inverter can push out at once, like the size of the pipe out of the tank. Close to the same thing as kW.",
    inverter: "the box that turns the battery's DC into the AC the building uses.",
    "usable kWh": "what you can really take out. A battery never lets you drain all of its total.",
    "locked rotor": "the amps a motor grabs for the second or two it takes to start. Often six times what it runs at.",
    drive: "a VFD. It ramps the motor up slowly, so there's no big grab at the start.",
    "backup panel": "the panel with only the circuits the battery keeps on. Often called the critical loads panel.",
  },
  picture: { view: VIEW, build, describe: (i) => `A building at night running on a ${num(i.battery_kwh, { digits: 1 })} kilowatt-hour battery through a ${num(i.inverter_kva, { digits: 1 })} kVA inverter${i.target_hours ? `, needing ${num(i.target_hours, { digits: 1 })} hours` : ""}.` },
  against: (result, inputs) => (inputs.target_hours ? `It has to last ${hours(num(inputs.target_hours, { digits: 1 }))}.` : "No set time to last."),

  guess: {
    title: "Will the lights stay on?",
    say: (i) => [`The power goes out. This store has a ${num(i.battery_kwh)} [kWh] battery and a ${num(i.inverter_kva)} [kVA] [inverter]. It runs the lights, a walk-in cooler, a computer rack and a sump pump.`],
    ask: "The owner needs 6 hours. Will it make it?",
    yes: "Yes, it will", no: "No, it won't",
    right: "Right. It makes it, with some to spare.",
    wrong: "It makes it, with some to spare.",
    why: (r) => `Did you divide 120 by 30 and get 4 hours? That's the inverter running flat out. These loads only pull ${step(r, "Every load running at once").result} with everything on, and most of them aren't on all day.`,
    next: "Next: make it last longer",
  },

  turn: {
    title: "Now the owner wants more hours",
    say: () => ["Same battery, same loads. Tap + to ask it to last longer."],
    unit: "step", less: "Fewer hours", more: "More hours",
    values: [4, 6, 7, 8, 10, 12, 16, 24],
    get: (i) => i.target_hours,
    set: (i, v) => { i.target_hours = v; return i; },
    label: () => "hours",
    over: (r) => [`Too long. It lasts ${average(r)} hours on an average day, and less if everything comes on at once. Turn some loads off, or get a bigger battery.`],
    under: (r) => [targetOf(r).state === "pass" ? `It makes it. Even if everything comes on right when the power quits, it lasts ${worstCase(r)} hours.`
      : `Maybe. It lasts ${average(r)} hours on an average day, but only ${worstCase(r)} if everything comes on right when the power quits. You can't pick when that happens.`],
    fix: (i) => (BIGGER[i.target_hours] ? { label: `Try a ${BIGGER[i.target_hours]} kWh battery`, inputs: { ...i, battery_kwh: BIGGER[i.target_hours] }, after: `Same loads, ${BIGGER[i.target_hours]} kWh battery.` } : null),
    next: "Next: your job",
  },

  questions: [
    { id: "battery", short: "Battery", title: "How big is the battery?",
      where: "Find the [usable kWh] on the data sheet and fill in that box. If you can only find one number on the label, that's the total. If it says kW, that's not it. Keep looking for kWh.",
      show: { say: "On a data sheet it reads like this: ", parts: ["Total energy 15 kWh · ", "Usable energy 13.5 kWh", " · Power 5 kW"], mark: 1 },
      fields: () => [{ id: "usable", label: "Usable", unit: "kWh", min: 1, max: 5000, optional: true }, { id: "total", label: "Total, only if you can't find usable", unit: "kWh", min: 1, max: 5000, optional: true }],
      check: (v) => (v.usable === undefined && v.total === undefined ? "Fill in one of them." : v.usable > v.total ? "Usable can't be more than the total. Check them again." : ""),
      told: (a) => (a.battery.usable !== undefined ? `${num(a.battery.usable, { digits: 1 })} kWh usable` : `${num(a.battery.total, { digits: 1 })} kWh total`) },
    { id: "kind", short: "Kind", title: "What kind of battery is it?", few: true, when: (a) => a.battery && a.battery.usable === undefined,
      where: "It's on the label. Most new ones are lithium, often marked LFP. It decides how much of the total you can use.",
      options: () => [{ value: "lithium", label: "Lithium", note: "LFP, Li-ion" }, { value: "lead acid", label: "Lead acid", note: "AGM, gel, flooded" }, { value: "unsure", label: "I'm not sure", note: "Counted as half usable, the safe side", told: "Not sure" }] },
    { id: "charge", short: "Charge", title: "How full is it when the power goes out?",
      where: "Ask who set it up. If it only does backup, it sits full. If it also shaves the electric bill or stores solar, it can be down at its reserve setting. Type that, as a percent of the usable energy.",
      fields: () => [{ id: "percent", label: "It can be as low as", unit: "%", min: 5, max: 100 }],
      options: () => [{ value: FULL, label: "Full. It's only for backup", told: "Full" }],
      told: (a) => `${num(a.charge.percent, { digits: 1 })}% full` },
    { id: "inverter", short: "Inverter", title: "What can the inverter put out?",
      where: "The [inverter]'s data sheet or nameplate, in kVA or kW. Surge is the most it can push for a few seconds, also called peak. More than one inverter? Add them up.",
      show: { say: "On a data sheet it reads like this: ", parts: ["Continuous 30 kVA", " · Peak 50 kVA, 10 s"], mark: 0 },
      fields: () => [{ id: "kva", label: "Continuous", unit: "kVA", min: 1, max: 5000 }, { id: "surge", label: "Surge", unit: "kVA", min: 1, max: 20000, optional: true, note: "Leave it blank if the sheet doesn't say" },
        { id: "seconds", label: "Surge lasts", unit: "seconds", min: 0.1, max: 3600, optional: true, note: "Leave it blank if the sheet doesn't say" }],
      check: (v) => (v.surge < v.kva ? "Surge can't be less than continuous. Check them again." : v.seconds !== undefined && v.surge === undefined ? "Fill in the surge too, or clear the seconds." : ""),
      told: (a) => `${num(a.inverter.kva, { digits: 1 })} kVA, ${a.inverter.surge === undefined ? "surge not known" : `surge ${num(a.inverter.surge, { digits: 1 })} kVA${a.inverter.seconds === undefined ? "" : ` for ${num(a.inverter.seconds, { digits: 1 })} s`}`}` },
    { id: "system", short: "Voltage", title: "What voltage is the backup panel?", few: true,
      where: "It's on the [backup panel]'s label, or on the one-line. Not one of these? Tap “Show everything”.",
      options: () => [{ value: "240", label: "120/240", note: "Single-phase" }, { value: "208", label: "208Y/120", note: "Three-phase" }, { value: "480", label: "480Y/277", note: "Three-phase" }, { value: "240d", label: "240 delta", note: "Three-phase", told: "240 delta, three-phase" }] },
    { id: "motor", short: "Motor", title: "What's the biggest motor on it?", few: true,
      where: "Look for a cooler, a freezer, an air conditioner or a pump. The one with the biggest amps is the hardest to start.",
      options: () => [{ value: "line", label: "A motor or compressor", note: "Soft starter, or not sure? Pick this" }, { value: "drive", label: "A motor on a drive", note: "VFD" }, { value: NONE, label: "No motors at all", told: "None" }] },
    { id: "locked", short: "Its amps", title: "What does that motor pull?", when: (a) => a.motor === "line",
      where: "Read its nameplate. RLA or FLA is what it runs at. LRA is [locked rotor]. If there's no LRA, get it from the maker. Or tap “Show everything” and use its horsepower and code letter.",
      show: { say: "On a compressor it reads like this: ", parts: ["RLA 14 · ", "LRA 91"], mark: 1 },
      fields: () => [{ id: "amps", label: "Running (RLA or FLA)", unit: "A", min: 1, max: 600 }, { id: "lra", label: "Starting (LRA)", unit: "A", min: 5, max: 5000 }],
      check: (v) => (v.lra <= v.amps ? "Starting amps are a lot more than running amps. Check that you didn't swap them." : ""),
      told: (a) => `${num(a.locked.amps, { digits: 1 })} A running, ${num(a.locked.lra, { digits: 1 })} A starting` },
    { id: "driven", short: "Its amps", title: "What does that motor pull?", when: (a) => a.motor === "drive",
      where: "Read the [drive]'s nameplate and use its input amps. If it only gives output amps, use those.",
      fields: () => [{ id: "amps", label: "Running", unit: "A", min: 1, max: 600 }] },
    { id: "rest", short: "The rest", title: "What does everything else on that panel pull?",
      where: "Add up the amps on the panel schedule for its heaviest hot, without the big motor. If it's running now, a qualified person can clamp it with that motor off. Nothing else? Type 0.",
      fields: (a) => [{ id: "amps", label: "Everything else", unit: "A", min: a.motor === NONE ? 0.5 : 0, max: 1200 }] },
    { id: "target", short: "Has to last", title: "How long does it have to last?",
      where: "Ask the owner, or read the spec. If this battery is for exit lights, a fire alarm, a fire pump or anything the code requires, stop here. That has its own rules.",
      fields: () => [{ id: "hours", label: "At least", unit: "hours", min: 0.5, max: 72 }],
      options: () => [{ value: NONE, label: "No set time. Just tell me", told: "No set time" }],
      told: (a) => hours(num(a.target.hours, { digits: 1 })) },
  ],

  run: async (a) => job(a),

  outcome(result, a) {
    const t = targetOf(result), run = runningOf(result), start = hardest(result), began = start && start.check, charge = check(result, "Charge at the outage");
    const lasts = `It lasts about ${hours(worstCase(result))} with everything on.`;
    const starts = start ? `Starting the motor takes ${start.kva} kVA, and the inverter has ${start.limit} kVA for it.` : "";
    const bad = (c, state) => Boolean(c && c.state === state);
    if (!(result.checks || []).some((c) => c.state !== "pass")) {
      return { good: true, lead: t ? "This battery does the job." : `It lasts about ${hours(worstCase(result))}.`, todo: [t ? lasts : "That's with everything on the whole time. It'll go longer if some of it shuts off.", ...(starts ? [starts] : [])] };
    }
    if (bad(run, "fail") || bad(began, "fail") || bad(t, "fail")) {
      const lead = bad(run, "fail") ? "The inverter is too small for what's on it." : bad(began, "fail") ? "The inverter can't start that motor." : "The battery runs out too soon.";
      return { good: false, lead, todo: [
        ...(bad(run, "fail") ? [`Everything together pulls ${line(result, "running load").replace(/^([\d,.]+ kVA) of ([\d,.]+ kVA).*$/, "$1, and the inverter is good for $2")}. Take some loads off the panel, or get a bigger inverter.`] : []),
        ...(bad(began, "fail") ? [`${starts} ${a.motor === "drive" ? "It needs a bigger inverter, or fewer other loads on." : "A soft starter or a drive can fix that. So can a bigger inverter."}`] : []),
        ...(bad(t, "fail") ? [`${lasts} Take loads off the panel, or get a bigger battery. If loads shut off part of the day, tap “See all the work” and give each one its hours.`] : [])] };
    }
    const todo = [];
    if (bad(run, "marginal")) todo.push("The running load is close to what the inverter can carry. List each load by itself to settle it.");
    if (bad(began, "marginal")) {
      todo.push(a.inverter.surge === undefined ? `Starting the motor takes ${start.kva} kVA, more than the inverter gives steady. Get its surge rating and seconds from the maker.`
        : a.inverter.seconds === undefined ? "Find out how many seconds the surge lasts. A motor can take 2 seconds or more to start."
        : a.motor === "drive" ? "That motor needs the inverter's surge to ramp up, and a ramp can outlast it. Ask the inverter maker."
        : "The surge is over too fast. A motor can take 2 seconds or more to start. Ask the inverter maker if it can start this one.");
    }
    if (bad(charge, "marginal")) todo.push("Find out if that charge percent is of the usable energy or of the total. It changes how much is in there. Or get the [usable kWh] off the data sheet.");
    if (bad(t, "marginal")) {
      const range = /([\d,.]+) h at the heavy end, ([\d,.]+) h at the light end/.exec(t.detail);
      todo.push(`${range ? `It lasts somewhere from ${range[1]} to ${range[2]} hours. Amps alone can't say closer than that.` : lasts} To settle it, tap “See all the work” and list each load in kW with its hours. Or take something off the panel.`);
    }
    if (!todo.length) todo.push("Take these numbers to the engineer.");
    return { good: false, lead: "Too close to call.", todo };
  },

  counted(a) {
    const out = ["Everything is counted as on the whole time, pulling as much power as those amps could be. Both make the battery look like it runs out sooner."];
    out.push("The battery is counted as losing 10 percent on the way out.");
    if (a.battery.usable === undefined) out.push(`${a.kind === "lithium" ? "80" : "50"} percent of the total is counted as usable.`);
    if (typeof a.charge === "object" && a.battery.usable !== undefined) out.push("Your charge percent is taken as a percent of the usable energy.");
    if (a.motor !== NONE) out.push("Only the biggest motor is checked for starting, and only by itself. Two starting at once would take more.");
    out.push("No solar is counted. Cold weather and an old battery both shorten the time, and that isn't counted.");
    return [out.join(" ")];
  },

  refused: (needs) => (needs.some((x) => /power figure/.test(x)) ? "That battery is too small for that inverter. Check that you typed kWh and not kW, and check the inverter size."
    : needs.some((x) => /LRA/.test(x)) ? "Those starting amps are too close to the running amps. Read LRA on the nameplate again. It's usually 4 to 8 times what it runs at." : ""),

  more: [
    { text: "Other motors on the panel, if there are any. Make sure they don't all start together." },
    { text: "The battery and any solar on the building's panel.", href: "card.html?card=Battery%201", link: "Solar and battery on one bus, card Battery 1" },
    { text: "Where the battery can go. The fire code and the fire marshal have rules for that." },
    { text: "The engineer and the inspector have the last word." },
  ],

  // A made-up job, for someone with none in front of them. tests/test_walks.py answers it from what is found.
  practice: {
    say: "A clinic wants its vaccine cooler and some lights to stay on when the power goes out.",
    found: {
      battery: "The data sheet says total energy 68 kWh, usable energy 60 kWh.",
      charge: "It only does backup, so it sits full.",
      inverter: "The data sheet says continuous 25 kVA, peak 40 kVA for 10 s.",
      system: "The backup panel's label says 208Y/120 V.",
      motor: "The cooler's compressor. It's straight on a contactor, no drive.",
      locked: "The nameplate says RLA 10, LRA 60.",
      rest: "The panel schedule adds up to 20 amps on its heaviest hot, without the cooler.",
      target: "The owner wants 8 hours.",
    },
    answers: { battery: { usable: 60 }, charge: "full", inverter: { kva: 25, surge: 40, seconds: 10 }, system: "208", motor: "line", locked: { amps: 10, lra: 60 }, rest: { amps: 20 }, target: { hours: 8 } },
  },
};
