// The walk-through for card EV 3, a fleet depot's feeder. Words and pixels only: every figure named here is an
// input or is read from the ev-fleet-demand tool's own result (tests/test_walks.py runs each step and choice).

import { group, clear, label, article, check, maybe, num, numberIn } from "../kit/stage.js";
import { draw, ink, night, bar } from "../kit/thumb.js";

const SYSTEMS = { "480": [3, 480], "208": [3, 208], "240": [1, 240] };
const NONE = "none", SKIP = "skip";
const FAST = "Fast chargers", SLOW = "Level 2 chargers";

const line = (result, key) => String(maybe(result, ["answer", key], ""));
const which = (inputs) => (inputs.management ? "managed" : "no management");
// "800 A device, 2 sets of 600 kcmil copper at 75C (787.5 A minimum)", as the calculator writes it.
function feeder(result, side) {
  const m = /^([\d,]+) A device, (.+?) at \d+C/.exec(line(result, `feeder, ${side}`));
  return m ? { amps: numberIn(m[1]), device: `${num(numberIn(m[1]))} A`, wire: m[2] } : { amps: 0, device: "", wire: "" };
}
const transformer = (result, side) => (/next standard size, ([\d,.]+ kVA)/.exec(line(result, `transformer, ${side}`)) || [])[1] || "";
const nightOf = (result) => check(result, "Energy for the night");
const xfOf = (result) => check(result, "Transformer ");
const shortBy = (c) => (/Short by ([\d,.]+ kW)/.exec(String(c && c.detail)) || [])[1] || "";
const isFast = (g) => /dc/i.test(String(g.kind));
const countOf = (inputs, fast) => inputs.charger_groups.filter((g) => isFast(g) === fast).reduce((s, g) => s + Number(g.count), 0);
const setting = (inputs) => Number(inputs.management.setpoint_amps);

const VIEW = [0, 0, 440, 300];
function build(root) {
  const art = group(root, {}), words = group(root, {});
  return ({ inputs, result, reveal }) => {
    clear(art); clear(words);
    const d = draw(art), white = "fill: var(--night-ink)";
    const say = (text, o, style) => { const t = label(words, text, { size: 21, cls: "t-val", ...o }); if (style) t.setAttribute("style", style); };
    night(art, { x: 0, y: 0, w: 440, h: 152 });
    d("rect", { x: 0, y: 128, width: 440, height: 24, style: { fill: "var(--night-2)" } });
    // How full the vehicles are by morning, once the guess is made: what the chargers can take against the need.
    const c = nightOf(result), took = /([\d,.]+) kVA against ([\d,.]+) kW/.exec(String(c && c.detail));
    const full = took ? Math.min(1, numberIn(took[1]) / (numberIn(took[2]) || 1)) : null;
    const fast = countOf(inputs, true), slow = countOf(inputs, false);
    const kinds = [...(fast ? [["fast", fast]] : []), ...(slow ? [["Level 2", slow]] : [])];
    kinds.forEach(([kind, count], k) => {
      const x = k * 220, bus = kind === "fast";
      say(`${num(count)} ${kind}`, { x: x + 14, y: 30, cls: "t-name" }, white);
      const w = bus ? 142 : 104, y = bus ? 56 : 70, h = 128 - y - 6;
      d("rect", { x: x + 16, y: 66, width: 20, height: 62, rx: 3, style: ink(2, "var(--amber)") });
      d("path", { d: `M36 84 c 16 26 18 8 26 ${bus ? 6 : 12}`.replace("M36", `M${x + 36}`), style: { fill: "none", stroke: "var(--amber)", "stroke-width": 4 } });
      d("path", { d: bus ? `M${x + 58} ${y + h} v-${h - 8} q0 -8 8 -8 h${w - 16} q8 0 8 8 v${h - 8} z` : `M${x + 58} ${y + h} v-${h - 8} q0 -8 8 -8 h${w - 40} l22 24 q10 2 10 10 v${h - 34} z`, style: { fill: "#c9d3df", stroke: "var(--night-ink)", "stroke-width": 2 } });
      if (bus) for (let n = 0; n < 4; n++) d("rect", { x: x + 68 + n * 32, y: y + 8, width: 24, height: 18, rx: 2, style: { fill: "#5f7fa8" } });
      else d("path", { d: `M${x + 128} ${y + 6} l16 18 l-16 0 z`, style: { fill: "#5f7fa8" } });
      for (const wx of [x + 82, x + 58 + w - 24]) d("circle", { cx: wx, cy: 124, r: 11, style: { fill: "var(--ink)", stroke: "var(--night-ink-2)", "stroke-width": 3 } });
      if (!reveal || full === null) return;
      const bx = x + 70, by = bus ? 88 : 84, bw = bus ? 116 : 50;
      d("rect", { x: bx, y: by, width: bw, height: 20, rx: 3, style: ink(2.2, "#fff") });
      d("rect", { x: bx + bw, y: by + 6, width: 5, height: 8, style: { fill: "var(--ink)" } });
      d("rect", { x: bx + 3, y: by + 3, width: (bw - 6) * full, height: 14, style: { fill: c.state === "pass" ? "var(--pass)" : c.state === "fail" ? "var(--fail)" : "var(--amber)" } });
    });
    say(inputs.management ? `Held to ${num(setting(inputs))} A` : "Nothing holds them back", { x: 8, y: 180, cls: "t-name" });
    if (inputs.charging_window_hours) say(`${num(inputs.charging_window_hours, { digits: 2 })} hours`, { x: 432, y: 180, anchor: "end", cls: "t-name" });
    if (!reveal) return;
    const all = feeder(result, "no management"), held = inputs.management ? feeder(result, "managed") : null;
    const scale = Math.max(all.amps, held ? held.amps : 0) * 1.03;
    say(`${held ? "Without the limit" : "Every charger in full"}: ${all.device}`, { x: 8, y: 212 });
    bar(art, { x: 8, y: 219, w: 424, h: 18, value: all.amps, scale });
    if (!held) return;
    say(`With it: ${held.device}`, { x: 8, y: 264 });
    bar(art, { x: 8, y: 271, w: 424, h: 18, value: held.amps, scale });
  };
}

function job(a) {
  const [phase, volts] = SYSTEMS[a.system];
  const groups = [];
  if (a.fast) groups.push({ name: FAST, count: a.fast.count, kind: "dc fast", phase: 3, volts, nameplate_input_amps: a.fast.amps, output_kw: a.fast.kw });
  if (a.slow) {
    const at = a.system === "480" ? a.slowvolts : volts;
    groups.push({ name: SLOW, count: a.slow.count, kind: "level 2", phase: 1, volts: at, nameplate_input_amps: a.slow.amps, ...(a.system === "480" && at !== 277 ? { behind_transformer: "yes" } : {}) });
  }
  return {
    phase, volts, charger_groups: groups,
    other_load_amps: a.other.amps, other_load_continuous: "yes",
    ...(typeof a.limit === "object" ? { management: { setpoint_amps: a.limit.amps } } : {}),
    material: a.metal,
    ...(typeof a.xfmr === "object" ? { transformer_kva: a.xfmr.kva } : {}),
    ...(typeof a.night === "object" ? { energy_needed_kwh: a.night.kwh, charging_window_hours: a.night.hours } : {}),
  };
}

const single = (a) => a.system === "240";

export default {
  steps: ["Guess", "Try it", "Your job"],
  terms: {
    "energy management system": "a listed controller that watches all the chargers and turns them down so they never pull more than its limit together.",
    "Level 2": "the slower kind of charger, 208 to 277 volts, up to 80 amps. Common for cars and vans overnight.",
    "fast charger": "the big kind that feeds a vehicle DC. Sizes run from about 25 to 400 kW.",
    kWh: "how much energy goes into the vehicles, like gallons in a tank. kW is how fast it goes in.",
    kVA: "the transformer's size. It is the biggest number on its nameplate.",
    feeder: "the breaker and wires that carry all the chargers together, before they split off to each one.",
  },
  picture: { view: VIEW, build, describe: (i) => `A yard at night with ${countOf(i, true) ? `${countOf(i, true)} fast chargers and ` : ""}${countOf(i, false)} Level 2 chargers on one feeder${i.management ? `, held to ${num(setting(i))} amps together` : ""}.` },
  against: (result, inputs) => (inputs.management ? `Without the limit it would be ${article(feeder(result, "no management").device)} feeder.` : "Every charger is counted in full."),

  guess: {
    title: "What size breaker feeds the yard?",
    say: (i) => [`A depot has ${countOf(i, true)} [fast charger]s for buses and ${countOf(i, false)} [Level 2] chargers for vans. They all run at night, on one ${i.volts} volt [feeder] with ${i.other_load_amps} A of yard lights.`,
      `An [energy management system] holds all the chargers to ${num(setting(i))} A together.`],
    ask: "What size breaker does that feeder need?",
    choices: [
      { label: "600 A, same as the limit", right: (r) => feeder(r, "managed").amps === 600 },
      { label: "800 A", right: (r) => feeder(r, "managed").amps === 800 },
      { label: "1,600 A, enough for every charger", right: (r) => feeder(r, "managed").amps === 1600 },
    ],
    right: (r) => `Right. It takes ${article(feeder(r, "managed").device)} feeder.`,
    wrong: (r) => `It takes ${article(feeder(r, "managed").device)} feeder.`,
    why: (r) => `The chargers can sit at that limit for hours, so the code adds 25 percent. The yard lights go on top. Without the system, every charger counts in full and it takes ${article(feeder(r, "no management").device)} feeder.`,
    next: "Next: change the limit",
  },

  turn: {
    title: "Now turn the limit down",
    say: () => ["A lower limit buys a smaller feeder. Tap − and watch the batteries on the vehicles."],
    unit: "step", less: "Lower limit", more: "Higher limit",
    values: [300, 400, 500, 600, 700, 800, 1000],
    get: (i) => i.management.setpoint_amps,
    set: (i, v) => { i.management.setpoint_amps = v; return i; },
    label: () => "A limit",
    over: (r) => [`The feeder gets smaller, but the night isn't long enough. It comes up ${shortBy(nightOf(r))} short, and vehicles leave without a full charge.`],
    under: (r) => [nightOf(r).state === "pass" ? "Every vehicle is charged by morning. A higher limit only buys a bigger feeder."
      : "Too close to call. It covers what the batteries need, but maybe not the heat the chargers lose doing it."],
    fix: (i) => ({ label: "Set it to 600 A", inputs: { ...i, management: { setpoint_amps: 600 } }, after: "Same yard, 600 A limit." }),
    next: "Next: your job",
  },

  questions: [
    { id: "system", short: "Voltage", title: "What voltage is the feeder?", few: true,
      where: "It's on the one-line, the gear's label or the transformer nameplate. Not one of these? Tap “Show everything”.",
      options: () => [{ value: "480", label: "480Y/277", note: "Three-phase" }, { value: "208", label: "208Y/120", note: "Three-phase" }, { value: "240", label: "120/240", note: "Single-phase" }] },
    { id: "kinds", short: "Chargers", title: "What kind of chargers are on it?", few: true, when: (a) => !single(a),
      where: "Look at the charger schedule. A [fast charger] has its size in big kW, like 150 kW. A [Level 2] is listed in amps, like 40 A.",
      options: () => [{ value: "both", label: "Both kinds" }, { value: "slow", label: "Level 2 only" }, { value: "fast", label: "Fast chargers only" }] },
    { id: "fast", short: "Fast", title: "Tell me about the fast chargers", when: (a) => !single(a) && a.kinds !== "slow",
      where: "Read one charger's nameplate or cut sheet. The input and the output are different lines. More than one size? Tap “Show everything” and list each.",
      show: { say: "On a nameplate it reads like this: ", parts: ["INPUT 480 V 3Ø 200 A", " · OUTPUT 150 kW DC"], mark: 0 },
      fields: () => [{ id: "count", label: "How many", unit: "", min: 1, max: 40, whole: true }, { id: "amps", label: "Input, each", unit: "A", min: 25, max: 800 }, { id: "kw", label: "Output, each", unit: "kW", min: 15, max: 500 }],
      check: (v) => (v.kw > v.amps ? "A charger can't put out more kW than the amps it takes in at this voltage. Read the INPUT line again." : ""),
      told: (a) => `${num(a.fast.count)}, ${num(a.fast.amps, { digits: 1 })} A, ${num(a.fast.kw, { digits: 1 })} kW` },
    { id: "slow", short: "Level 2", title: "Tell me about the Level 2 chargers", when: (a) => single(a) || a.kinds !== "fast",
      where: "Read one charger's nameplate. Use the input amps, not the breaker size. More than one size? Tap “Show everything” and list each.",
      fields: () => [{ id: "count", label: "How many", unit: "", min: 1, max: 100, whole: true }, { id: "amps", label: "Input, each", unit: "A", min: 12, max: 80 }],
      told: (a) => `${num(a.slow.count)}, ${num(a.slow.amps, { digits: 1 })} A each` },
    { id: "slowvolts", short: "Their volts", title: "What voltage do the Level 2 chargers run at?", few: true, when: (a) => a.system === "480" && a.kinds !== "fast",
      where: "Look at the panel that feeds them. On a 480 volt job it's usually 208, from a smaller transformer.",
      options: () => [{ value: 208, label: "208 V", note: "Through a transformer" }, { value: 240, label: "240 V", note: "Through a transformer" }, { value: 277, label: "277 V", note: "Straight off the 480Y/277" }] },
    { id: "other", short: "Other load", title: "What else is on this feeder?",
      where: "Yard lights, a gate, a small panel. Take the amps on its heaviest hot, at this feeder's voltage, off the panel schedule. Nothing else? Type 0.",
      fields: () => [{ id: "amps", label: "Everything else", unit: "A", min: 0, max: 2000 }] },
    { id: "limit", short: "Limit", title: "Does a system hold all the chargers to a limit?",
      where: "Look for an [energy management system] in the charger submittal or on the drawings. It lists the limit in amps. People taking turns plugging in doesn't count.",
      fields: () => [{ id: "amps", label: "Yes, it holds them to", unit: "A", min: 20, max: 4000 }],
      options: () => [{ value: NONE, label: "No, or I'm not sure", told: "None" }],
      told: (a) => `${num(a.limit.amps, { digits: 1 })} A together` },
    { id: "night", short: "The night", title: "Does it have to charge them all by morning?",
      where: "Ask the fleet manager how many [kWh] all the vehicles need in one night, added up. Then ask how many hours they're all plugged in.",
      fields: () => [{ id: "kwh", label: "Energy, all together", unit: "kWh", min: 10, max: 50000 }, { id: "hours", label: "Plugged in", unit: "hours", min: 1, max: 24 }],
      options: () => [{ value: SKIP, label: "Skip it. Just size the feeder", told: "Not checked" }],
      told: (a) => `${num(a.night.kwh, { digits: 1 })} kWh in ${num(a.night.hours, { digits: 2 })} hours` },
    { id: "xfmr", short: "Transformer", title: "Is the transformer already there?",
      where: "Read the [kVA] on its nameplate. If it feeds anything besides this feeder, go back and count that in the other load.",
      fields: () => [{ id: "kva", label: "Yes, it's", unit: "kVA", min: 10, max: 5000 }],
      options: () => [{ value: NONE, label: "No, it's new", told: "A new one" }],
      told: (a) => `${num(a.xfmr.kva, { digits: 1 })} kVA, already there` },
    { id: "metal", short: "Metal", title: "Copper or aluminum for the feeder?", few: true,
      where: "The spec or the feeder schedule says. If nobody has decided, pick one now and change it after to compare.",
      options: () => [{ value: "cu", label: "Copper" }, { value: "al", label: "Aluminum" }] },
  ],

  run: async (a) => job(a),

  outcome(result, a, inputs) {
    const side = which(inputs), f = feeder(result, side), t = transformer(result, side);
    const evening = nightOf(result), old = xfOf(result);
    const a800 = article(f.device), A800 = article(f.device, true);
    const size = [`The feeder is ${a800} breaker with ${f.wire}.${old ? "" : t ? ` A transformer for it is ${t}.` : " It takes a transformer bigger than the largest standard size here. Ask the engineer."}`];
    const notes = [
      ...((result.warnings || []).some((w) => /limits nothing/.test(w)) ? ["That limit is higher than all the chargers put together, so it saves nothing."] : []),
      ...((result.warnings || []).some((w) => w.includes(`feeder, ${side}:`) && /ground-fault protection of equipment/.test(w)) ? ["At this size on 480 volts, the breaker needs ground-fault protection. Ask the engineer."] : []),
      ...(inputs.management ? ["The smaller feeder is only good with the system in and set. It has to be listed for this, and the inspector will ask."] : []),
    ];
    const states = (result.checks || []).map((c) => c.state);
    if (states.includes("fail")) {
      const small = old && old.state === "fail", late = evening && evening.state === "fail";
      const todo = [
        ...(small ? [`Your transformer is over by ${(/over by ([\d,.]+ kVA)/.exec(old.detail) || [])[1]}. It needs a bigger one${late ? "" : inputs.management ? ", or a lower limit" : ", or a system that holds the chargers back"}.`] : []),
        ...(late ? [`The chargers come up ${shortBy(evening)} short all night. ${inputs.management ? "Raise the limit, or give them more hours." : "They're already running flat out, so it takes more hours or more chargers."}`] : []),
        ...size, ...notes];
      return { good: false, lead: small && late ? "The transformer is too small, and they won't all be charged by morning." : small ? "The transformer you have is too small." : "They won't all be charged by morning.", todo };
    }
    if (states.includes("marginal") || states.includes("hold")) {
      return { good: false, lead: "The night is too close to call.", todo: ["It covers what the batteries need, but maybe not the heat the chargers lose doing it.",
        `Ask the charger maker for the efficiency and power factor, or ${inputs.management ? "raise the limit" : "plan more hours"}.`, ...size, ...notes] };
    }
    if (!states.length) return { good: false, lead: `Plan on ${a800} feeder.`, todo: ["That's a size to plan with, not an approval.", ...size, ...notes] };
    const does = [...(evening ? ["they'll all be charged by morning"] : []), ...(old ? ["your transformer can carry it"] : [])];
    return { good: true, lead: `${A800} feeder does it, and ${does.join(", and ")}.`, todo: [...size, ...notes] };
  },

  counted(a, result) {
    const out = [`${typeof a.limit === "object" ? "The chargers are counted at their limit" : "Every charger is counted in full"}, plus 25 percent, because they run for hours.`];
    if (a.other.amps > 0) out.push("The other load is counted as running for hours too.");
    if (a.slow) out.push("Small chargers are counted at no less than 7,200 VA each, the 2023 code's rule.");
    if (typeof a.night === "object") out.push("The night counts every vehicle plugged in the whole time, with no slowing down near full.");
    out.push("Wire is picked at 600 kcmil or smaller, in more than one set if it takes that. It isn't adjusted for heat, a full pipe or a long run.");
    return [out.join(" ")];
  },

  refused: (needs) => (needs.some((x) => /more than the input/.test(x)) ? "The charger's output is more than its input. Read the INPUT line on the nameplate again."
    : needs.some((x) => /largest standard|12 sets/.test(x)) ? "That's too much for one feeder. Split the chargers onto two or more, or ask the engineer." : ""),

  more: [
    { text: "Each charger's own breaker and wire.", href: "card.html?card=EV%202", link: "One charger's circuit, card EV 2" },
    { text: "Whether the building's service can take this feeder.", href: "card.html?card=EV%201", link: "Chargers on the service you have, card EV 1" },
    { text: "How hot the transformer runs. Hours at full power are hard on it. Ask the engineer and the utility." },
    { text: "Any smaller transformer that feeds the Level 2 chargers.", href: "card.html?card=01", link: "Transformer sizing, card 01" },
  ],

  // A made-up job, for someone with none in front of them. tests/test_walks.py answers it from what is found.
  practice: {
    say: "A delivery company wants six chargers on a feeder of their own.",
    found: {
      system: "The gear's label says 208Y/120 V.",
      kinds: "The schedule lists six Level 2 chargers, and no fast ones.",
      slow: "All 6 plates say INPUT 40 A.",
      other: "Nothing else is on it.",
      limit: "Nothing in the submittal or on the drawings.",
      night: "The fleet manager says 200 kWh for all of them together, and they're plugged in for 10 hours.",
      xfmr: "It's new. Nobody has bought it yet.",
      metal: "The feeder schedule says CU.",
    },
    answers: { system: "208", kinds: "slow", slow: { count: 6, amps: 40 }, other: { amps: 0 }, limit: "none", night: { kwh: 200, hours: 10 }, xfmr: "none", metal: "cu" },
  },
};
