// The walk-through for card EV 1, chargers on the service you have. Words and pixels only: every count, amp and limit
// named here is an input or is read from the ev-service-capacity tool's own result (tests/test_walks.py runs each step).
// The person's own job is worked from twelve power bills: a recorder's month of readings goes in on the full card.

import { svg, group, clear, label, num, article } from "../kit/stage.js";
import { ink } from "../kit/thumb.js";

const CHARGERS = [16, 24, 32, 40, 48, 64, 80];
const LEAST = [8, 12, 16, 24];
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const NONE = "none", UNKNOWN = "unknown";

const answerOf = (result, key) => String((result.answer || {})[key] || "");
const n = (text) => Number((/[\d,]+(?:\.\d+)?/.exec(String(text)) || ["0"])[0].replace(/,/g, ""));
const amps = (text) => (/^([\d,]+(?:\.\d+)?) A/.exec(text) || [])[1] || "";
const fitAsIs = (result) => n(answerOf(result, "fit with no management"));
const fitShared = (result) => (/^\d/.test(answerOf(result, "fit with management")) ? n(answerOf(result, "fit with management")) : null);
const asIs = (result) => (result.checks || []).find((c) => / no management, against the limit$/.test(c.name)) || {};
const shared = (result) => (result.checks || []).find((c) => / managed at .* against the limit$/.test(c.name)) || null;
const totalOf = (check) => amps(String(check.detail || "").replace(/^MARGINAL\. /, ""));
const limitOf = (result) => amps(answerOf(result, "limit"));
const full = (result) => answerOf(result, "answer").startsWith("No chargers fit");
const open = (result) => (result.checks || []).some((c) => c.state === "marginal" || c.state === "hold");
const share = (result) => (/about ([\d.,]+) A each/.exec(answerOf(result, "energy management setpoint")) || [])[1] || "";
const needs = (result) => (/standard service rating, (\d+) A/.exec(String(Object.entries(result.answer || {}).find(([k]) => /^service .* no management$/.test(k)))) || [])[1] || "";
const many = (count, one = "charger") => `${count} ${one}${count === 1 ? "" : "s"}`;

// ---------- the picture: the gear, the parking lot, and two totals against one limit ----------

const VIEW = [0, 0, 440, 300];
function build(root) {
  const art = group(root, {}), words = group(root, {});
  return ({ inputs, result, reveal }) => {
    clear(art); clear(words);
    const d = (tag, attrs) => art.appendChild(svg(tag, attrs));
    const say = (text, x, y, anchor = "start", cls = "t-val") => label(words, text, { x, y, size: 21, anchor, cls });
    const wanted = Number(inputs.chargers_wanted), alone = fitAsIs(result), together = fitShared(result) ?? alone;
    // The service gear.
    d("rect", { x: 12, y: 38, width: 74, height: 96, rx: 3, style: ink(3, "#e3eaf3") });
    d("rect", { x: 30, y: 48, width: 38, height: 26, rx: 2, style: ink(2, "#fff") });
    for (let k = 0; k < 4; k++) d("rect", { x: k % 2 ? 52 : 20, y: k < 2 ? 84 : 106, width: 26, height: 14, rx: 2, style: ink(1.8, "#fff") });
    d("path", { d: "M86 86 L104 86", style: { fill: "none", stroke: "var(--ink)", "stroke-width": 6 } });
    // One parked car for every charger. Dark amber: runs flat out. Pale: only when they share. Empty: no room.
    const rows = wanted > 24 ? 3 : wanted > 8 ? 2 : 1, per = Math.ceil(wanted / rows), w = Math.min(38, 320 / per), h = Math.min(92 / rows - 5, w * 1.9);
    for (let k = 0; k < wanted; k++) {
      const x = 108 + (k % per) * w, y = 40 + Math.floor(k / per) * (h + 6);
      const fill = !reveal ? "#e3eaf3" : k < alone ? "var(--amber)" : k < together ? "color-mix(in srgb, var(--amber) 28%, #fff)" : "#fff";
      const out = reveal && k >= together;
      d("rect", { x: x + w * 0.12, y, width: w * 0.76, height: h, rx: Math.min(5, w * 0.2), style: { ...ink(2, fill), ...(out ? { stroke: "var(--fail)", "stroke-dasharray": "4 3" } : {}) } });
      if (!out) d("rect", { x: x + w * 0.24, y: y + h * 0.2, width: w * 0.52, height: h * 0.2, rx: 1, style: ink(1.2, "#fff") });
    }
    say(`${num(inputs.existing.rating_amps)} A service`, 12, 26, "start", "t-name");
    say(`${many(wanted)}, ${inputs.charger.nameplate_input_amps} A`, 428, 26, "end", "t-name");
    if (!reveal) {
      const legs = (inputs.existing.phase_amps || []).map(Number);
      if (legs.length) say(`Building now: ${num(Math.max(...legs))} A on the worst leg`, 12, 178);
      return;
    }
    // Two totals on one amp scale: the building, the chargers on top of it, and the limit across both.
    const have = n(answerOf(result, "existing load")), limit = n(limitOf(result)), managed = shared(result);
    const bars = [["As is", totalOf(asIs(result))], ...(managed ? [["Shared", totalOf(managed)]] : [])];
    const top = Math.max(limit, have, ...bars.map(([, t]) => n(t))) * 1.04, X = 90, W = 214, px = (v) => X + (W * v) / top;
    bars.forEach(([name, total], k) => {
      const y = 152 + k * 40, part = (from, to, fill) => { if (to > from) d("rect", { x: px(from), y: y + 2, width: px(to) - px(from), height: 22, style: { fill } }); };
      d("rect", { x: X, y, width: W, height: 26, style: { fill: "var(--grid-2)", stroke: "var(--ink)", "stroke-width": 2 } });
      part(0, have, "color-mix(in srgb, var(--ink) 62%, var(--sheet))");
      part(have, n(total), k ? "color-mix(in srgb, var(--amber) 45%, #fff)" : "var(--amber)");
      part(limit, n(total), "var(--fail)");
      say(name, 12, y + 20);
      say(`${total} A`, 428, y + 20, "end");
    });
    const bottom = 152 + bars.length * 40;
    d("line", { x1: px(limit), y1: 144, x2: px(limit), y2: bottom - 4, style: { stroke: "var(--ink)", "stroke-width": 5 } });
    say(`Limit, black line: ${limitOf(result)} A`, 12, bottom + 22);
    say(`Building alone, gray: ${amps(answerOf(result, "existing load"))} A`, 12, bottom + 47);
  };
}

// ---------- the job, from twelve power bills ----------

function job(a) {
  const kva = a.pf === "kva", three = a.system !== "240", hidden = typeof a.hidden === "object" ? a.hidden : {}, solar = hidden.solar !== undefined || a.hidden === UNKNOWN;
  return {
    existing: {
      data_source: "utility", monthly_demands: MONTHS.map((m) => a.bills[m]), demand_interval_minutes: a.interval, units: kva ? "kVA" : "kW",
      phase: three ? 3 : 1, volts: Number(a.system), service_or_feeder: "service", rating_amps: a.rating.rating,
      ...(a.rating.wire !== undefined ? { conductor_ampacity_amps: a.rating.wire } : {}),
      ...(!kva && a.pf !== UNKNOWN ? { power_factor: a.pf.pf } : {}),
      ...(a.clamps !== UNKNOWN ? { phase_amps: ["a", "b", "c"].slice(0, three ? 3 : 2).map((k) => a.clamps[k]) } : {}),
      ...(hidden.idle !== undefined ? { load_not_running_amps: hidden.idle } : {}),
      onsite_generation_or_peak_shaving: solar ? "yes" : "no",
      ...(hidden.solar !== undefined ? { onsite_generation_kw: hidden.solar } : {}),
    },
    charger: { kind: "level 2", phase: 1, volts: a.volts || Number(a.system), nameplate_input_amps: a.amps, ...(a.volts === 240 || a.volts === 208 ? { behind_transformer: "yes" } : {}) },
    chargers_wanted: a.count.count,
    ...(a.share !== NONE ? { min_amps_per_charger: a.share } : {}),
  };
}
const worst = (clamps) => Math.max(...Object.values(clamps));

// What keeps the bills from being solid, and what settles each one.
function unsettled(result, a, inputs) {
  const said = [], over = (result.checks || []).some((c) => /clamps read more than the year's bills|fits only on the bills/i.test(`${c.name} ${c.detail}`));
  if (over) said.push(`Your clamp read ${num(worst(a.clamps), { digits: 1 })} A. That's more than a whole year of bills ever showed. Check the bills for a meter multiplier, ask what was added since, and clamp again.`);
  else if (a.clamps === UNKNOWN) said.push("Clamp every [leg] at the building's busiest hour, then put those numbers in. One leg often carries more than the others.");
  else if (/not measured/.test(answerOf(result, "meter data: highest phase"))) said.push("Those clamp readings were taken at a quiet time. Clamp every [leg] again at the building's busiest hour.");
  if (a.pf === UNKNOWN) said.push("Get the [power factor] from the power company. Without it, nobody knows how many amps those kilowatts are.");
  if (a.interval !== 15) said.push("Ask the power company for 15 minute demand. A longer average can hide the real peak.");
  if (inputs.existing.onsite_generation_or_peak_shaving === "yes") said.push("Solar or a battery makes the meter read low. This building needs a full load calculation from the engineer.");
  return said.length ? said : ["The meter numbers leave a question open. Tap “See all the work” and show it to the engineer."];
}

export default {
  steps: ["Guess", "Try it", "Your job"],
  terms: {
    "load management": "a system that watches the chargers and turns them down when too many cars plug in. Also called power sharing or an energy management system.",
    demand: "the most power the building pulled over any short stretch that month. It's in kW or kVA, not kWh.",
    "power factor": "how much of the current does real work. On the bill as PF or power factor, like 0.90 or 90%.",
    leg: "one hot of the service. A three-phase service has three.",
    ampacity: "the most current the wires are allowed to carry.",
  },
  picture: { view: VIEW, build, describe: (i) => `A ${num(i.existing.rating_amps)} amp service and a parking lot where the owner wants ${many(Number(i.chargers_wanted))} at ${i.charger.nameplate_input_amps} amps each.` },
  against: (result) => `The limit is ${limitOf(result)} A. With nothing shared, the total comes to ${totalOf(asIs(result))} A${shared(result) ? `. Sharing power, ${totalOf(shared(result))} A` : ""}.`,

  guess: {
    title: "Can the garage take 30 chargers?",
    say: (i) => [`A garage has ${article(num(i.existing.rating_amps))} A service. At the busiest hour your clamp reads ${num(Math.max(...i.existing.phase_amps))} A on the worst [leg].`,
      `The owner wants ${i.chargers_wanted} chargers at ${i.charger.nameplate_input_amps} A each. "They'll never all run at once," he says.`],
    ask: "Can you put them all on that service?",
    choices: [
      { label: "Yes. They never all run at once", right: (r, i) => fitAsIs(r) >= i.chargers_wanted },
      { label: "Only if something makes them share", right: (r, i) => fitAsIs(r) < i.chargers_wanted && fitShared(r) >= i.chargers_wanted },
      { label: "No. It needs a bigger service", right: (r, i) => Math.max(fitAsIs(r), fitShared(r) || 0) < i.chargers_wanted },
    ],
    right: (r, i) => `Right. All ${i.chargers_wanted} fit, but only if they share.`,
    wrong: (r, i) => `All ${i.chargers_wanted} fit, but only if they share.`,
    why: (r) => `"Never all at once" doesn't count. Every charger is figured running flat out, so only ${fitAsIs(r)} fit. A [load management] system changes that. It turns them down before they pass the limit.`,
    next: "Next: change the count",
  },

  turn: {
    title: "Now change how many",
    say: (i) => [`Tap − and + to change the number of chargers. Sharing means each car still gets at least ${i.min_amps_per_charger} A.`],
    unit: "step", less: "Fewer chargers", more: "More chargers",
    values: [10, 13, 20, 30, 36, 40],
    get: (i) => i.chargers_wanted,
    set: (i, v) => { i.chargers_wanted = v; return i; },
    label: () => "chargers",
    over: (r, i) => [`Too many, even sharing. ${fitShared(r)} is the most. Past that you need a bigger service, or less for each car.`],
    under: (r, i) => (fitAsIs(r) >= i.chargers_wanted ? ["These can all run flat out at once. Nothing has to share."]
      : [`Fine only with [load management]. Without it, ${fitAsIs(r)} is the most.`]),
    fix: (i, r) => (fitAsIs(r) > 0 ? { label: `Go down to ${fitAsIs(r)}`, inputs: { ...i, chargers_wanted: fitAsIs(r) }, after: `${fitAsIs(r)} chargers, nothing shared.` } : null),
    next: "Next: your job",
  },

  questions: [
    { id: "bills", short: "Bills", title: "What was the peak demand each month?", many: true,
      where: "You need a full year of power bills. Find the highest [demand] on each one, in kW or kVA. No bills? Stop here and ask the power company for them. Have a recorder's file instead? Tap “Show everything”.",
      show: { say: "On a bill it reads like this: ", parts: ["Usage 61,400 kWh · ", "Max demand 182 kW", " · PF 0.91"], mark: 1 },
      fields: () => MONTHS.map((m) => ({ id: m, label: m, unit: "kW", min: 1, max: 3000 })),
      told: (a) => `12 months, highest ${num(Math.max(...Object.values(a.bills)), { digits: 2 })}` },
    { id: "interval", short: "Interval", title: "How long is the demand averaged over?",
      where: "By the demand on the bill, or in the rate sheet. It says 15, 30 or 60 minute. If you can't find it, call the power company.",
      options: () => [15, 30, 60].map((v) => ({ value: v, label: `${v} min`, note: v === 60 ? "Or it doesn't say" : v === 15 ? "Most common" : "" })) },
    { id: "pf", short: "Power factor", title: "What is the power factor?",
      where: "Look for [power factor] or PF on the same bills. Use the lowest one. If it's a percent, type 90% as 0.90.",
      fields: () => [{ id: "pf", label: "Power factor", min: 0.5, max: 1, note: "Like 0.90" }],
      options: () => [{ value: UNKNOWN, label: "It's not on the bill", told: "Not known" }, { value: "kva", label: "My demand is in kVA, not kW", told: "Bills in kVA" }] },
    { id: "system", short: "Service", title: "What kind of service is it?", few: true,
      where: "The label on the main gear, or the one-line. Anything else, like 240 volt three-phase? Tap “Show everything”.",
      options: () => [{ value: "480", label: "480Y/277", note: "Three-phase" }, { value: "208", label: "208Y/120", note: "Three-phase" }, { value: "240", label: "120/240", note: "Single-phase" }] },
    { id: "rating", short: "Main size", title: "How big is the service?",
      where: "The main breaker or fuse, and the rating on the gear's label. Use the smaller one. The service wires can be good for less than that. Put in their [ampacity] if the print or the engineer gives it.",
      fields: () => [{ id: "rating", label: "Service rating", unit: "A", min: 60, max: 5000 }, { id: "wire", label: "Wires good for, if you know", unit: "A", min: 50, max: 6000, optional: true }],
      told: (a) => `${num(a.rating.rating)} A${a.rating.wire !== undefined ? `, wires ${num(a.rating.wire)} A` : ""}` },
    { id: "clamps", short: "Clamp", title: "What does your clamp read on each leg?",
      where: "Clamp every [leg] at the main, at the building's busiest hour. Have a qualified person take it. That gear is live.",
      fields: (a) => (a.system === "240" ? ["a", "b"] : ["a", "b", "c"]).map((k) => ({ id: k, label: `Leg ${k.toUpperCase()}`, unit: "A", min: 1, max: 5000 })), many: true,
      options: () => [{ value: UNKNOWN, label: "Nobody has clamped it yet", told: "Not yet" }] },
    { id: "hidden", short: "Not on bills", title: "Is anything missing from those bills?",
      where: "Solar, a battery or a generator makes the meter read low. Its kW is on the inverter or its label. An empty space, or a unit that was down, never showed up at all. Ask the building engineer.",
      fields: () => [{ id: "solar", label: "Solar, battery or generator", unit: "kW", min: 1, max: 2000, optional: true }, { id: "idle", label: "Loads that weren't running", unit: "A", min: 1, max: 3000, optional: true, note: "Amps at the service's voltage" }],
      check: (v) => (v.solar === undefined && v.idle === undefined ? "Fill in one, or tap “No, nothing like that”." : ""),
      options: () => [{ value: NONE, label: "No, nothing like that", told: "Nothing" }, { value: UNKNOWN, label: "There's solar or a battery, size unknown", told: "Solar, size unknown" }] },
    { id: "amps", short: "Charger", title: "How many amps is each charger?",
      where: "The input amps on the charger's plate or cut sheet. This is for single-phase Level 2 chargers, all the same. For DC fast chargers, tap “Show everything”.",
      options: () => CHARGERS.map((v) => ({ value: v, label: `${v} A` })) },
    { id: "volts", short: "Charger volts", title: "What voltage do the chargers run on?", few: true, when: (a) => a.system === "480",
      where: "The one-line shows it. Most run at 208 volts, off a transformer that steps the 480 down.",
      options: () => [{ value: 208, label: "208 V", note: "Through a transformer" }, { value: 240, label: "240 V", note: "Through a transformer" }, { value: 277, label: "277 V", note: "Straight off the 480Y/277" }] },
    { id: "count", short: "How many", title: "How many chargers does the owner want?",
      where: "The parking plan, or ask. Count the ones coming later if this service has to carry them too.",
      fields: () => [{ id: "count", label: "Chargers", min: 1, max: 60, whole: true, note: "Up to 60 here" }] },
    { id: "share", short: "Sharing", title: "Will something make them share power?", few: true,
      where: "The charger spec says if there's [load management], or ask the vendor. If you have it, pick the least each car should get when every spot is full. 16 A is common.",
      options: (a) => [{ value: NONE, label: "No, or I don't know", told: "No" }, ...LEAST.filter((v) => v <= a.amps).map((v) => ({ value: v, label: `Yes, at least ${v} A each`, told: `Yes, ${v} A each` }))] },
  ],

  run: async (a) => job(a),

  outcome(result, a, inputs) {
    const wanted = a.count.count, alone = fitAsIs(result), together = fitShared(result), one = wanted === 1;
    const doubt = open(result), fits = asIs(result).state !== "fail", managed = shared(result);
    const all = one ? "The charger fits" : `All ${wanted} fit`;
    if (fits && !doubt) {
      return { good: true, lead: `${all} as ${one ? "it is" : "they are"}.`, todo: [
        `${one ? "It" : "They"} can run flat out${one ? "" : ", all at once"}. The most that fits like that is ${alone}.`,
        "Call the power company before you promise it. Their transformer has a limit too."] };
    }
    if (fits) return { good: false, lead: "It looks like it fits, but the numbers aren't solid yet.", todo: [...unsettled(result, a, inputs), "Don't promise the owner a count until that's settled."] };
    const fewer = alone > 0 ? { label: `Try ${alone} with no sharing`, answers: { count: { count: alone }, share: NONE } } : null;
    if (managed && managed.state === "pass" && !doubt) {
      return { good: false, lead: `${all}, but only with load management.`, next: fewer, todo: [
        `Without it, ${alone ? `${alone} is the most` : "not even one fits"}. This is not a yes for ${one ? "a plain charger" : "plain chargers"}.`,
        `The system can let through ${amps(answerOf(result, "energy management setpoint"))} A at most. With every spot full, each car gets about ${share(result)} A.`,
        "It has to be a system the code accepts, set by a qualified person and locked so nobody can turn it up. Get the setting on the drawings (625.42, 750.30)."] };
    }
    const bigger = needs(result) ? `All ${wanted} running flat out would need ${article(num(needs(result)))} A service.` : "That many running flat out needs a much bigger service.";
    if (full(result)) {
      return { good: false, lead: "This service is already full.", next: null, todo: [
        `The building alone counts as ${amps(answerOf(result, "existing load"))} A, and the limit is ${limitOf(result)} A. Not even one charger fits, sharing or not.`, "Tell your foreman. This needs the engineer and a bigger service.", ...(doubt ? unsettled(result, a, inputs) : [])] };
    }
    if (managed && managed.state !== "fail") {
      return { good: false, lead: `Not as ${one ? "it is" : "they are"}. Sharing might do it.`, next: null, todo: [
        `Without load management, ${alone ? `${alone} is the most` : "not even one fits"}. With it, ${one ? "it looks like it fits" : `it looks like all ${wanted} fit`}, but the numbers aren't solid yet.`, ...unsettled(result, a, inputs)] };
    }
    if (managed) {
      return { good: false, lead: together ? `Even sharing, only ${together} of the ${wanted} fit.` : "Even sharing, there's no room.",
        next: together ? { label: `Try ${together}, sharing`, answers: { count: { count: together } } } : null,
        todo: [`That's with every car keeping at least ${a.share} A. Put in fewer, or let each car drop lower.`, ...(one ? [] : [bigger]), ...(doubt ? unsettled(result, a, inputs) : [])] };
    }
    return { good: false, lead: alone ? `Only ${alone} of the ${wanted} fit.` : "There's no room for one as it is.", next: { label: "Try it with sharing", answers: { share: LEAST[0] } }, todo: [
      "\"They'll never all run at once\" doesn't count. Every charger is figured flat out unless a [load management] system holds them down.", ...(one ? [] : [bigger]), ...(doubt ? unsettled(result, a, inputs) : [])] };
  },

  counted: (a) => [`Every charger counts at its full plate amps, plus a quarter more because cars charge for hours. A small one counts as 7,200 VA. They're figured spread evenly over the legs, so lay out the panel that way.` +
    `${a.rating.wire === undefined ? " You didn't give the service wires' ampacity. If it's under the main's rating, less fits than this says." : ""}` +
    `${a.volts === 208 || a.volts === 240 ? " The transformer that feeds the chargers isn't checked." : ""} Anything added since those bills isn't counted.`],

  more: [
    { text: "The power company's transformer, and their rules for new load. Call them first." },
    { text: "Each charger's own breaker and wire.", href: "card.html?card=EV%202", link: "One charger's circuit, card EV 2" },
    { text: "The building's load in more detail, or a recorder's file.", href: "card.html?card=10", link: "Load study, card 10" },
    { text: "The transformer and panel feeding the chargers." },
    { text: "The engineer and your inspector have the last word." },
  ],

  // A made-up job, for someone with none in front of them. tests/test_walks.py answers it from what is found.
  practice: {
    say: "An office building wants ten chargers on the service it has now.",
    found: {
      bills: "Twelve bills. The highest demand is 236 kW, in August. They're filled in for you.",
      interval: "The rate sheet says 15 minute demand.",
      pf: "The lowest one on the bills is PF 0.90.",
      system: "The gear's label says 480Y/277 V.",
      rating: "The main breaker and the gear both say 800 A. The print doesn't give the wires.",
      clamps: "At the busiest hour: A 300, B 310, C 320.",
      hidden: "No solar, no battery, no generator. Every floor was full all year.",
      amps: "The cut sheet says INPUT 208 V 40 A.",
      volts: "The one-line shows them on a 208 volt panel.",
      count: "The parking plan shows 10.",
      share: "The spec doesn't say a word about load management.",
    },
    filled: ["bills"],
    answers: { bills: { Jan: 180, Feb: 175, Mar: 170, Apr: 172, May: 190, Jun: 210, Jul: 230, Aug: 236, Sep: 220, Oct: 195, Nov: 180, Dec: 178 }, interval: 15, pf: { pf: 0.9 }, system: "480", rating: { rating: 800 },
      clamps: { a: 300, b: 310, c: 320 }, hidden: "none", amps: 40, volts: 208, count: { count: 10 }, share: "none" },
  },
};
