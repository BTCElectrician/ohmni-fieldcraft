// The walk-through for card 09, available fault current. Words and pixels only: every figure named here is an
// input or is read from the fault-current tool's own result (tests/test_walks.py runs each step and choice).

import { svg, group, clear, label, equipment, conductors, system, faultMarker, gauge, num } from "../kit/stage.js";

const KVA = [15, 30, 45, 75, 112.5, 150, 225, 300, 500, 750, 1000, 1500, 2000, 2500];
const WIRES = ["12", "10", "8", "6", "4", "3", "2", "1", "1/0", "2/0", "3/0", "4/0", "250", "300", "350", "400", "500", "600", "750"];
const RATINGS = [10000, 14000, 18000, 22000, 25000, 30000, 35000, 42000, 50000, 65000, 100000, 200000];
const GEAR = "The main gear", PANEL = "Your panel";
const gauge2 = (size) => (/^\d+$/.test(size) && Number(size) < 100 ? `#${size}` : size);

const last = (inputs) => inputs.segments[inputs.segments.length - 1];
const nameOf = (inputs) => last(inputs).name;
const duty = (result, name) => String((result.answer || {})[`duty checked at ${name}`] || "");
const amps = (text) => (/^([\d,]+) A/.exec(text) || [])[1];
const checkOf = (result, name) => (result.checks || []).find((c) => c.name.startsWith(`${name}:`)) || {};
const n = (text) => Number(String(text || "0").replace(/,/g, ""));

const VIEW = [0, 0, 440, 316];
function build(root) {
  const art = group(root, {}), words = group(root, {});
  return ({ inputs, result, reveal }) => {
    clear(art); clear(words);
    const seg = last(inputs), name = nameOf(inputs), state = checkOf(result, name).state || "none";
    const feet = Number(seg.length_ft) || 0;
    // The panel slides away as the run gets longer. A picture, not to scale; the length is written on it.
    const x = 215 + 105 * Math.sqrt(Math.min(1, feet / 400));
    const main = equipment.switchboard(art, { x: 12, y: 40, w: 116, h: 170, sections: 1, feeder: [0, 1] });
    const y = main.outlet()[1];
    conductors(art, [[128, y], [x, y]], { sys: system(inputs.secondary_volts, Number(inputs.phase)), gap: 4, width: 2.6 });
    const panel = equipment.panelboard(art, { x, y: 40, w: 104, h: 170 });
    if (reveal) panel.set({ state, struck: state === "fail" });
    faultMarker(art, { x: x + 52, y: 226, s: 1.25 });
    const say = (text, o) => label(words, text, { size: 21, ...o });
    say(`${num(inputs.transformer_kva, { digits: 1 })} kVA`, { x: 12, y: 26, cls: "t-name" });
    say(`${num(seg.length_ft)} ft`, { x: (128 + x) / 2, y: y - 18, anchor: "middle", cls: "t-val" });
    say(`${gauge2(seg.size)}`, { x: (128 + x) / 2, y: y + 32, anchor: "middle", cls: "t-val" });
    say(`Rated ${num(seg.interrupting_rating)} A`, { x: x + 104, y: 26, anchor: "end", cls: "t-name" });
    if (!reveal) return;
    const have = n(amps(duty(result, name))), rated = Number(seg.interrupting_rating);
    gauge(art, { x: 12, y: 254, w: 416, h: 22 }).update({ value: have, limit: rated, scale: Math.max(have, rated) * 1.12, state });
    say(`Fault here: ${amps(duty(result, name))} A`, { x: 12, y: 304, cls: "t-val" });
  };
}

function job(a) {
  const single = a.phase === 1;
  return {
    phase: a.phase,
    ...(single ? {} : a.source === "one" ? { three_phase_source: "single_grounded_wye" } : {}),
    transformer_kva: a.kva, secondary_volts: a.volts, percent_impedance: a.z.z, main_amps: a.main.main,
    terminals_name: GEAR,
    segments: [{ name: PANEL, length_ft: a.feet.feet, material: a.metal, size: a.wire, conduit: a.pipe, sets: a.sets, interrupting_rating: a.rating }],
  };
}

export default {
  steps: ["Guess", "Try it", "Your job"],
  terms: {
    "fault current": "the amps that rush in when a hot shorts straight to another hot, the neutral or the pipe. Thousands of amps, for an instant.",
    "interrupting rating": "the most fault current a breaker can safely stop. It is on the label as AIC, AIR or kA. 10 kA means 10,000 A.",
    impedance: "how much the transformer holds back a short. It is on the nameplate as %Z or IMP. Lower means more fault current.",
    kVA: "the transformer's size. It is the biggest number on its nameplate.",
    parallel: "two or more sets of the same feeder run side by side to the same panel.",
  },
  picture: { view: VIEW, build, describe: (i) => `A ${num(i.transformer_kva, { digits: 1 })} kVA transformer's main gear feeding a panel ${num(last(i).length_ft)} feet away on ${gauge2(last(i).size)} wire. The panel's breakers are rated ${num(last(i).interrupting_rating)} amps.` },
  against: (result, inputs) => `The panel is rated to stop ${num(last(inputs).interrupting_rating)} A.`,

  guess: {
    title: "Can this panel stop a short?",
    say: (i) => [`A ${num(i.transformer_kva)} [kVA] transformer feeds the main gear. ${nameOf(i)} is ${last(i).length_ft} feet away, and its breakers have ` +
      `an [interrupting rating] of ${num(last(i).interrupting_rating)} A.`],
    ask: "If something shorts at that panel, can those breakers stop it?",
    yes: "Yes, it can", no: "No, it can't",
    right: "Right. The short is bigger than the breakers can stop.",
    wrong: "It can't. The short is bigger than the breakers can stop.",
    why: "The big number isn't the load. It's [fault current]: everything the transformer can push into a dead short. A breaker asked to stop " +
      "more than its rating can blow apart.",
    next: "Next: move the panel",
  },

  turn: {
    title: "Now move the panel farther away",
    say: () => ["Wire holds back a short. Tap + to make the feeder longer and watch the fault current drop."],
    unit: "step", less: "Shorter feeder", more: "Longer feeder",
    values: [10, 20, 40, 60, 80, 100, 125, 150, 200],
    get: (i) => i.segments[0].length_ft,
    set: (i, v) => { i.segments[0].length_ft = v; return i; },
    label: () => "ft of feeder",
    over: () => ["Still more than the breakers can stop. Go farther, or put in a panel with a higher rating."],
    under: (result, i) => [checkOf(result, nameOf(i)).state === "marginal" ? "Under the rating, but too close to trust. Go a little farther."
      : "Under the rating now. Nobody moves a panel to fix this, though. You order the right rating before it ships."],
    fix: (i, result) => {
      const up = RATINGS.find((r) => r > 22000 && r > n(amps(duty(result, nameOf(i)))));
      return up ? { label: `Try a ${num(up)} A panel`, inputs: { ...i, segments: [{ ...i.segments[0], interrupting_rating: up }] }, after: `Same feeder, ${num(up)} A panel.` } : null;
    },
    next: "Next: your job",
  },

  questions: [
    { id: "phase", short: "Phase", title: "Single-phase or three-phase?", few: true,
      where: "It's on the transformer nameplate, by PH or PHASE. The print shows it too, as 1Ø or 3Ø.",
      options: () => [{ value: 3, label: "Three-phase", note: "Most commercial jobs" }, { value: 1, label: "Single-phase", note: "120/240 volt" }] },
    { id: "source", short: "Transformer", title: "What feeds the main gear?", few: true, when: (a) => a.phase === 3,
      where: "Look at the one-line. You want one transformer with a grounded wye secondary, drawn as a Y with a ground on it.",
      options: () => [{ value: "one", label: "One transformer, grounded wye", note: "208Y/120 or 480Y/277", told: "One, grounded wye" },
        { value: "unsure", label: "I'm not sure", note: "Or it's a delta, or two or three transformers together" }] },
    { id: "kva", short: "Size", title: "How big is the transformer?",
      where: "Read the [kVA] off the nameplate or the one-line. Read it twice: 150 and 1500 look alike.",
      show: { say: "On a nameplate it reads like this: ", parts: ["KVA 300", " · 3 PH · SEC 208Y/120 · %Z\u00a03.5"], mark: 0 },
      options: (a) => (a.phase === 1 ? [10, 15, 25, 37.5, 50, 75, 100, 167] : KVA).map((v) => ({ value: v, label: num(v, { digits: 1 }), told: `${num(v, { digits: 1 })} kVA` })) },
    { id: "volts", short: "Voltage", title: "What voltage comes out of it?",
      where: "The secondary side, on the nameplate as SEC or LV. If it shows two, like 480Y/277, use the bigger one.",
      options: (a) => (a.phase === 1 ? [240] : [208, 240, 480, 600]).map((v) => ({ value: v, label: `${v} V` })) },
    { id: "z", short: "Impedance", title: "What is its impedance?",
      where: "[impedance] is on the nameplate as %Z or IMP, usually between 1 and 6. If you can't read it, stop and get it. Everything depends on it.",
      show: { say: "On a nameplate it reads like this: ", parts: ["KVA 300 · 3 PH · SEC 208Y/120 · ", "%Z 3.5"], mark: 1 },
      fields: () => [{ id: "z", label: "Impedance", unit: "%", min: 0.8, max: 15 }] },
    { id: "main", short: "Main", title: "What size is the main?",
      where: "The main breaker or fuse in the main gear. If there's no single main, use the bus rating on the gear's label.",
      fields: () => [{ id: "main", label: "Main", unit: "A", min: 15, max: 10000 }] },
    { id: "feet", short: "Feeder", title: "How long is the feeder to your panel?",
      where: "Measure one way, from the main gear to your panel, the way the pipe runs. If you have to guess, guess short. Short is the safe side.",
      fields: () => [{ id: "feet", label: "One way", unit: "ft", min: 1, max: 2000 }] },
    { id: "wire", short: "Wire size", title: "What size are the feeder's hots?",
      where: "Read it off the jacket, or off the feeder schedule. If yours isn't listed, pick the next bigger one. That's the safe side.",
      options: () => WIRES.map((v) => ({ value: v, label: gauge2(v) })) },
    { id: "metal", short: "Metal", title: "Copper or aluminum?", few: true,
      where: "The jacket says CU or AL. Bare ends tell you too: copper is orange, aluminum is silver.",
      options: () => [{ value: "copper", label: "Copper" }, { value: "aluminum", label: "Aluminum" }] },
    { id: "sets", short: "Sets", title: "How many sets of wire?",
      where: "One pipe with one set is 1. If the feeder is [parallel], count the sets.",
      options: (a) => (["12", "10", "8", "6", "4", "3", "2", "1"].includes(a.wire) ? [1] : [1, 2, 3, 4, 5, 6, 7, 8]).map((v) => ({ value: v, label: String(v), told: v === 1 ? "1 set" : `${v} sets` })) },
    { id: "pipe", short: "Pipe", title: "What is the feeder run in?", few: true,
      where: "Look at the pipe. Steel holds back a short more than plastic does.",
      options: () => [{ value: "EMT", label: "Steel pipe", note: "EMT, IMC or rigid" }, { value: "PVC", label: "Anything else", note: "PVC, aluminum pipe, MC cable or tray" }] },
    { id: "rating", short: "Rating", title: "What can your panel's breakers stop?",
      where: "The [interrupting rating] is on the breaker's label and in the panel schedule, as AIC, AIR or kA. A breaker can have a different one at each " +
        "voltage. Use the one for your voltage, and the lowest one in the panel. If yours isn't listed, pick the next lower one.",
      show: { say: "On a breaker it reads like this: ", parts: ["240 V 22 kA · ", "480Y/277 V 14 kA"], mark: 1 },
      options: () => RATINGS.map((v) => ({ value: v, label: `${v / 1000}\u00a0kA`, told: `${num(v)} A` })) },
  ],

  run: async (a) => job(a),

  outcome(result, a) {
    const c = checkOf(result, PANEL);
    const next = RATINGS.find((r) => r > a.rating && r >= n(amps(duty(result, PANEL))));
    const up = next ? { label: `Try ${num(next)} A`, answers: { rating: next } } : null;
    if (c.state === "pass") {
      return { good: true, lead: "Your panel's breakers can stop it.", todo: ["Check the main gear too. The fault current there is higher than at your panel."] };
    }
    if (c.state === "fail") {
      return { good: false, lead: "Your panel's breakers can't stop it.", next: up,
        todo: ["Don't energize it like this. Tell your foreman. The panel needs breakers with a higher rating, or the engineer needs to look at it."] };
    }
    if (c.state === "hold" || a.source === "unsure") {
      return { good: false, lead: "This can't be settled yet.", todo: [a.volts === 240 && a.source === "one"
        ? "A 240 volt three-phase transformer often has lighting taps, and a short there can be worse than this card can work out. Ask the engineer."
        : "The card has to know it's one transformer with a grounded wye secondary. Ask your foreman or the engineer, then come back and change that answer."] };
    }
    return { good: false, lead: "It's too close to call.", next: up,
      todo: [/impedance doubt/.test(c.detail) ? "That impedance is higher than most. Read the %Z on the nameplate again. If it's right, have the engineer confirm this."
        : /kVA in doubt/.test(c.detail) ? "The main or the feeder looks too big for a transformer that size. Read the [kVA] again. If it's right, have the engineer confirm this."
        : "It's under the rating, but over 85% of it. That's too close for a figure like this one. The engineer has to confirm it."] };
  },

  counted: () => [`Figured with no letter from the utility, so it counts the most the utility could ever feed. It also counts motors equal to the ` +
    `whole transformer. Both make the number run high, which is the safe side. It counts one source: a generator or a second transformer tied in would raise it.`],

  more: [
    { text: "The main gear and every other panel on the way. Each one has its own number." },
    { text: "The transformer itself, if you're still picking it.", href: "card.html?card=01", link: "Transformer sizing, card 01" },
    { text: "Arc flash. This number goes into that study, but this isn't one." },
    { text: "The engineer's fault study has the last word." },
  ],

  // A made-up job, for someone with none in front of them. tests/test_walks.py answers it from what is found.
  practice: {
    say: "A small 480 volt panel sits way out at the end of a long feeder.",
    found: {
      phase: "The nameplate says 3 PH.",
      source: "The one-line shows one transformer, with a Y and a ground on its secondary.",
      kva: "The nameplate says KVA 75.",
      volts: "The nameplate says SEC 480Y/277.",
      z: "The nameplate says %Z 4.0.",
      main: "The main breaker is 100 amps.",
      feet: "Along the pipe it's 200 feet, one way.",
      wire: "The jacket says 3 AWG.",
      metal: "The jacket says CU, and the bare end is orange.",
      sets: "One pipe, one set.",
      pipe: "Gray plastic.",
      rating: "The breakers in the panel say 480Y/277 V, 14 kA.",
    },
    answers: { phase: 3, source: "one", kva: 75, volts: 480, z: { z: 4 }, main: { main: 100 }, feet: { feet: 200 }, wire: "3", metal: "copper", sets: 1, pipe: "PVC", rating: 14000 },
  },
};
