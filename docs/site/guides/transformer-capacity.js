// The walk-through for card 01, transformer sizing. Words and pixels only: every figure named here is an input
// or is read from the transformer-capacity tool's own result (tests/test_walks.py runs each step and choice).

import { svg, group, clear, label, conductors, system, gauge, num, maybe } from "../kit/stage.js";
import { ink } from "../kit/thumb.js";

const THREE_SIZES = ["15", "30", "45", "75", "112.5", "150", "225", "300", "500", "750", "1000"];
const ONE_SIZES = ["5", "7.5", "10", "15", "25", "37.5", "50", "75", "100", "167", "250", "333"];
const NONE = "none", UNSURE = "unsure";

// In and out, the way a transformer is asked for.
const PAIRS = {
  3: [["480-208", "480 V to 208Y/120 V", "The most common"], ["480-240", "480 V to 240 V", ""],
    ["240-208", "240 V to 208Y/120 V", ""], ["208-480", "208 V to 480Y/277 V", "A step-up"], ["480-480", "480 V to 480Y/277 V", "Same voltage on both sides"]],
  1: [["480-240", "480 V to 120/240 V", "The most common"], ["240-240", "240 V to 120/240 V", ""], ["208-240", "208 V to 120/240 V", ""]],
};

const answer = (result) => result.answer || {};
const candidate = (result) => (answer(result).candidate_kva == null ? null : String(answer(result).candidate_kva));
const loadWords = (i) => `${num(i.load.value, { digits: 1 })} ${i.load.basis === "current_a" ? "A" : "kVA"}`;
const kva = (text) => num(text, { digits: 2 });
const loadKva = (result) => maybe(answer(result), ["load", "apparent_power_kva"], null);
const spared = (inputs) => Number(inputs.reserve_fraction) > 0;
const reasons = (result) => answer(result).reasons || [];
const listed = (inputs) => maybe(inputs, ["candidates", "ratings_kva"], []);
// The size just under the one picked: the one that did not make it.
const under = (result, inputs) => listed(inputs).filter((s) => Number(s) < Number(candidate(result))).pop();
const need = (result, inputs) => (spared(inputs) ? `The load with that room added is ${kva(answer(result).required_capacity_kva)} kVA` : `The load is ${kva(loadKva(result))} kVA`);

const VIEW = [0, 0, 440, 306];
function build(root) {
  const art = group(root, {}), words = group(root, {});
  return ({ inputs, result, reveal }) => {
    clear(art); clear(words);
    const size = reveal ? candidate(result) : null, sizes = listed(inputs);
    const three = inputs.system === "balanced_three_phase";
    // The cabinet grows with the size picked, only to tell them apart: not to scale. Until the guess, a middle one.
    const at = size ? sizes.indexOf(size) / Math.max(1, sizes.length - 1) : 0.4;
    const k = 0.8 + 0.2 * at, w = 184 * k, h = 168 * k, x = 220 - w / 2, y = 212 - h;
    const d = (tag, attrs) => art.appendChild(svg(tag, attrs));
    const hots = three ? ["a", "b", "c"] : ["a", "b"];
    const phase = three ? 3 : 1;
    conductors(art, [[12, 152], [220, 152]], { sys: system(inputs.primary_voltage_v, phase), wires: hots, gap: 6, width: 3.4 });
    conductors(art, [[220, 152], [428, 152]], { sys: system(inputs.secondary_voltage_v, phase), wires: hots, gap: 6, width: 3.4 });
    d("rect", { x, y, width: w, height: h, rx: 4, style: ink(3, "#e3eaf3") });
    for (let n = 0; n < 3; n++) d("line", { x1: x + 18, y1: y + 9 + n * 6, x2: x + w - 18, y2: y + 9 + n * 6, style: { stroke: "var(--ink-2)", "stroke-width": 2.2 } });
    d("rect", { x: x + 12, y: y + 30, width: w - 24, height: h - 40, style: { fill: "#3b4a5d" } });
    const coils = three ? 3 : 2, cw = (w - 36) / coils;
    for (let i = 0; i < coils; i++) {
      const cx = x + 18 + i * cw, ch = h - 54;
      d("rect", { x: cx + 3, y: y + 37, width: cw - 6, height: ch, rx: 7, style: ink(2.2, "var(--copper)") });
      for (let n = 1; n < 7; n++) d("line", { x1: cx + 6, y1: y + 37 + (ch * n) / 7, x2: cx + cw - 6, y2: y + 37 + (ch * n) / 7, style: { stroke: "color-mix(in srgb, var(--copper) 55%, var(--ink))", "stroke-width": 1.6 } });
    }
    d("rect", { x: x - 8, y: 212, width: w + 16, height: 7, style: { fill: "var(--ink)" } });
    const say = (text, o) => label(words, text, { size: 21, ...o });
    say(size ? `${num(size, { digits: 1 })} kVA` : "? kVA", { x: 220, y: y - 11, size: 26, anchor: "middle", cls: "t-name" });
    say(`${inputs.primary_voltage_v} V in`, { x: 12, y: 132, cls: "t-val" });
    say(`${inputs.secondary_voltage_v} V out`, { x: 428, y: 132, anchor: "end", cls: "t-val" });
    say(loadWords(inputs), { x: 428, y: 186, anchor: "end", cls: "t-name" });
    if (!reveal) return;
    const want = answer(result).required_capacity_kva;
    if (want == null) { say("No single load figure", { x: 12, y: 292, cls: "t-val" }); return; }
    gauge(art, { x: 12, y: 238, w: 416, h: 22 }).update({ value: Number(want), limit: size ? Number(size) : null, scale: size ? Number(size) * 1.06 : Number(want) * 1.6, state: size ? "none" : "hold" });
    say(`${spared(inputs) ? "With room" : "Load"}: ${kva(want)} kVA`, { x: 12, y: 292, cls: "t-val" });
    if (size) say(`Holds ${num(size, { digits: 1 })}`, { x: 428, y: 292, anchor: "end", cls: "t-val" });
  };
}

function job(a) {
  const three = a.phase === 3, [first, second] = a.volts.split("-");
  const system = three ? "balanced_three_phase" : "single_phase", basis = three ? "line_to_line" : "across_single_phase_load";
  // One flag the person saw is enough to stop a size being picked; not sure leaves all of them open.
  const flag = (key) => (a.special === UNSURE ? null : a.special === key);
  return {
    mode: "size_from_load", system, voltage_basis: basis, primary_voltage_v: first, secondary_voltage_v: second,
    load: { system, voltage_basis: basis, voltage_v: second, ...(a.load.kva === undefined ? { basis: "current_a", value: String(a.load.amps) } : { basis: "apparent_power_kva", value: String(a.load.kva) }) },
    reserve_fraction: a.spare,
    candidates: {
      manufacturer: "Common sizes, no maker named",
      product_family: three ? "Common three-phase dry-type kVA sizes" : "Common single-phase dry-type kVA sizes",
      source_ref: "A list of common sizes from the walk-through, not a catalog. Confirm the size and its ratings with the supplier.",
      ratings_kva: three ? THREE_SIZES : ONE_SIZES,
    },
    application: { unbalanced_load: flag("unbalanced_load"), motor_starting: flag("motor_starting"), nonlinear_load: flag("nonlinear_load"), special_requirements: flag("special_requirements") },
    scenario_id: "walk-through-job",
    source_refs: ["Voltages and load as typed into the walk-through"],
  };
}

export default {
  steps: ["Guess", "Try it", "Your job"],
  terms: {
    kVA: "the size of a transformer: how much load it can carry. It's the biggest number on the nameplate.",
    "load amps": "the amps the load is figured to pull, from the load calculation. It isn't the breaker size.",
    "nonlinear loads": "gear with electronics in it: drives, LED drivers, computers. It pulls current in bites, and that heats a transformer up.",
    harmonics: "extra current that electronics push back onto the wires. It makes heat and does no work.",
  },
  picture: { view: VIEW, build, describe: (i) => `A transformer with ${i.primary_voltage_v} volts coming in and ${i.secondary_voltage_v} volts going out to a load of ${loadWords(i)}.` },
  against: (result, inputs) => (answer(result).required_capacity_kva == null ? "" : `${need(result, inputs)}.`),

  guess: {
    title: "What size transformer?",
    say: (i) => [`A three-phase transformer takes ${i.primary_voltage_v} V in and puts ${i.secondary_voltage_v} V out. The load on the ${i.secondary_voltage_v} V side is ${i.load.value} A.`],
    ask: "What's the smallest size that carries it?",
    choices: ["45", "75", "150"].map((size) => ({ label: `${size} kVA`, right: (result) => candidate(result) === size })),
    right: (result) => `Right. The next size up is ${candidate(result)} kVA.`,
    wrong: (result) => `It's the ${candidate(result)} kVA.`,
    why: "Volts times amps isn't enough on three-phase. You also multiply by the square root of 3. Leave that out and you order the 45. " +
      "Use the 480 V side's voltage with these amps and you order the 150.",
    next: "Next: change the load",
  },

  turn: {
    title: "Now change the load",
    say: () => ["Transformers come in set sizes. Tap + and see when you have to jump to the next one."],
    unit: "step", less: "Smaller load", more: "Bigger load",
    values: ["100", "120", "130", "150", "175", "200", "210", "250", "300", "320"],
    get: (i) => i.load.value,
    set: (i, v) => { i.load.value = v; return i; },
    label: () => "A of load",
    under: (result, inputs) => {
      const [size, small] = [candidate(result), under(result, inputs)];
      return [`Nobody stocks one that's exactly your load, so you go up. ${small ? `The ${small} is too small, so it's the ${size}.` : `The ${size} is the one.`}`];
    },
    next: "Next: your job",
  },

  questions: [
    { id: "phase", short: "Phase", title: "Single-phase or three-phase?", few: true,
      where: "The one-line shows it as 1Ø or 3Ø. On a nameplate it's by PH or PHASE.",
      options: () => [{ value: 3, label: "Three-phase", note: "Most commercial jobs" }, { value: 1, label: "Single-phase", note: "Feeds a 120/240 volt panel" }] },
    { id: "volts", short: "Voltage", title: "What goes in, and what comes out?", few: true,
      where: "Look at the one-line. In is the primary, out is the secondary. Not on this list? Stop here and tap “Show everything”.",
      options: (a) => (PAIRS[a.phase] || []).map(([value, name, note]) => ({ value, label: name, note })) },
    { id: "load", short: "Load", title: "How big is the load?",
      where: "Fill in one box. Use the [load amps] on the side that comes out. They're at the bottom of the panel schedule or in the load calculation. If each leg has " +
        "its own number, use the biggest. If it lists both connected and demand, connected is the safe one. Only have kW? That isn't kVA: ask for one of these two.",
      fields: () => [{ id: "amps", label: "Amps", unit: "A", min: 1, max: 1400, optional: true },
        { id: "kva", label: "Or kVA", unit: "kVA", min: 0.5, max: 1200, optional: true }],
      check: (v) => (v.amps === undefined && v.kva === undefined ? "Type the amps or the kVA." : v.amps !== undefined && v.kva !== undefined ? "Fill in one box, not both." : ""),
      told: (a) => (a.load.kva === undefined ? `${num(a.load.amps, { digits: 4 })} A` : `${num(a.load.kva, { digits: 4 })} kVA`) },
    { id: "spare", short: "Room to grow", title: "How much room do you want for later?",
      where: "This isn't a code number. Look in the spec, or ask your foreman or the engineer. Nobody asked for any? Pick none.",
      options: () => [{ value: "0", label: "None", wide: true }, ...["10", "15", "20", "25", "30", "50"].map((p) => ({ value: `0.${p}`, label: `${p}%` }))] },
    { id: "special", short: "Special loads", title: "Is any of this on it?", few: true,
      where: "Read down the panel schedule and the equipment list. Pick the first one that's true. One is enough to send it to the engineer.",
      options: (a) => [
        { value: "nonlinear_load", label: "Drives, LED lights or computers", note: "Any real share of the load" },
        { value: "motor_starting", label: "A big motor", note: "A chiller, elevator, pump or large fan that starts on it" },
        { value: "unbalanced_load", label: "Uneven legs", note: a.phase === 3 ? "One phase loaded well above the others" : "One side loaded well above the other" },
        { value: "special_requirements", label: "Something else special", note: "A hot room, high altitude, or a special type in the spec" },
        { value: NONE, label: "None of these", note: "You checked, and it's none of them" },
        { value: UNSURE, label: "I'm not sure" }] },
  ],

  run: async (a) => job(a),

  outcome(result, a, inputs) {
    const size = candidate(result), small = size && under(result, inputs);
    if (size) {
      return { good: false, lead: `The size to price is ${num(size, { digits: 1 })} kVA.`, todo: [
        `It's the next size up from your load.${small ? ` The ${num(small, { digits: 1 })} is too small.` : ""}`,
        "It's a size to check, not an approval. Have the engineer or the supplier confirm it before anyone orders."] };
    }
    if (a.special === "unbalanced_load" && a.phase === 3) {
      return { good: false, lead: "One number can't size this one.", todo: [
        "When the legs are uneven, each one has to be worked on its own. Write down the amps on all three and take them to the engineer."] };
    }
    const least = `Whatever gets picked has to carry at least ${kva(answer(result).required_capacity_kva)} [kVA].`;
    if (reasons(result).some((r) => /no supplied candidate/.test(r))) {
      return { good: false, lead: "Your load is bigger than this list goes.", todo: [`${least} Check the amps again. If they're right, the engineer picks it, or splits the load.`] };
    }
    const why = {
      nonlinear_load: "Electronics are [nonlinear loads]. They make [harmonics], and those heat a transformer up. It may need a K-rated one, or a bigger one.",
      motor_starting: "A big motor pulls hard when it starts, and the lights can dip. It may need a bigger one than the load alone says.",
      unbalanced_load: "With one side loaded more than the other, each side has to be checked on its own.",
      special_requirements: "Heat, altitude and special types change what a transformer can carry.",
      [UNSURE]: "Find out what's on it first. Take the panel schedule to your foreman, then come back and change that answer.",
    }[a.special];
    return { good: false, lead: "The engineer has to pick this one.", todo: [why, `${a.special === UNSURE ? "" : "Tell the engineer what's on it. "}${least}`] };
  },

  counted: (a) => [`Figured from common ${a.phase === 3 ? "three-phase" : "single-phase"} sizes. Not every maker stocks them all. ` +
    (a.phase === 3 ? "All three legs are counted the same. " : "Both legs are counted the same. ") +
    `Nothing is added for loads that run for hours.${a.spare === "0" ? " No room to grow is added either." : ""}`],

  more: [
    { text: "The breakers and wire on both sides. They have their own rules, and this doesn't size them." },
    { text: "The fault current at the new panel.", href: "card.html?card=09", link: "Available fault current, card 09" },
    { text: "Where it sits: air around it, and what the nameplate says about clearance." },
    { text: "The engineer and your inspector have the last word." },
  ],

  // A made-up job, for someone with none in front of them. tests/test_walks.py answers it from what is found.
  practice: {
    say: "A 480 volt building needs a new 208 volt panel, and you're picking its transformer.",
    found: {
      phase: "The one-line shows 3Ø.",
      volts: "480 volts goes in. 208Y/120 comes out.",
      load: "At the bottom of the panel schedule: connected 300 A, demand 260 A.",
      spare: "The spec says to leave 25% for later.",
      special: "Lights on switches, wall outlets and a couple of water heaters. No LEDs, drives or big motors, and the legs are even.",
    },
    answers: { phase: 3, volts: "480-208", load: { amps: 300 }, spare: "0.25", special: "none" },
  },
};
