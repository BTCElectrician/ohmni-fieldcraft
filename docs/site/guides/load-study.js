// The walk-through for card 10, load study from the utility's bills. Words and pixels only: every figure named
// here is an input or is read from the load-study tool's own result (tests/test_walks.py runs each step and choice).
// It asks for the highest demand in 12 months instead of twelve numbers: the tool works from the highest month
// alone, so that figure is put in for every month, and counted() says so.

import { svg, group, clear, label, equipment, check, maybe, num, numberIn } from "../kit/stage.js";
import { draw, ink } from "../kit/thumb.js";

const RATINGS = [100, 125, 150, 200, 225, 400, 600, 800, 1000, 1200, 1600, 2000, 2500, 3000, 4000];
const SYSTEMS = { "208": [3, 208], "480": [3, 480], "240d": [3, 240], "240": [1, 240] };
const NONE = "none", UNSURE = "unsure";

const line = (result, key) => String(maybe(result, ["answer", key], ""));
const total = (result) => check(result, "Total against the limit") || {};
const totalText = (result) => (/^([\d,.]+) A/.exec(line(result, "total against the limit")) || [])[1] || "";
const limitText = (result) => (/against the (.+?)(?: \(|$)/.exec(line(result, "total against the limit")) || [])[1] || "";
const percent = (result) => Number((/\((\d+)%\)/.exec(line(result, "total against the limit")) || [])[1] || 0);
const heaviest = (result) => (/^([\d,.]+) A/.exec(line(result, "highest phase")) || [])[1] || "";
const under = (result) => (/([\d,.]+ A) under/.exec(String(total(result).detail)) || [])[1] || "";
const over = (result) => (/[Oo]ver by ([\d,.]+ A)/.exec(String(total(result).detail)) || [])[1] || "";
// The clamps read more than the bills ever showed: the tool leaves the answer open and says so.
const overBills = (result) => /clamps read more than the year|clamps read [\d,.]+ A(?: and|, over) the highest month|fits only on the bills/i.test((result.checks || []).map((c) => `${c.name} ${c.detail}`).join(" "));
const atClamps = (result) => (/At the clamps the total is ([\d,.]+ A), over/.exec((result.checks || []).map((c) => c.detail).join(" ")) || [])[1] || "";
const unit = (u) => ({ amps: "A" }[u] || u);

const VIEW = [0, 0, 440, 296];
function build(root) {
  const art = group(root, {}), words = group(root, {});
  return ({ inputs, result, reveal }) => {
    clear(art); clear(words);
    const d = draw(art), say = (text, o) => label(words, text, { size: 21, cls: "t-val", ...o });
    // The utility meter, the service it feeds and the new load waiting to be tied in.
    d("path", { d: "M130 104 L168 104 M268 104 L312 104", style: { ...ink(5), fill: "none" } });
    d("rect", { x: 44, y: 142, width: 60, height: 18, style: ink(2.5, "#b6c2d0") });
    d("circle", { cx: 74, cy: 98, r: 56, style: ink(3, "#d5dee9") });
    d("circle", { cx: 74, cy: 98, r: 45, style: ink(2, "#fff") });
    d("rect", { x: 44, y: 76, width: 60, height: 24, rx: 3, style: ink(2, "#cfe0cf") });
    for (let k = 0; k < 4; k++) d("path", { d: `M${52 + k * 12} 82 l5 0 l0 12 l-5 0 z`, style: ink(1.6) });
    d("rect", { x: 40, y: 110, width: 68, height: 7, style: ink(1.6, "#c9d3df") });
    d("rect", { x: 66, y: 109, width: 10, height: 9, style: { fill: "var(--ink)" } });
    equipment.switchboard(art, { x: 168, y: 38, w: 100, h: 122, sections: 1, feeder: [0, 0] });
    d("rect", { x: 312, y: 58, width: 116, height: 90, rx: 4, style: ink(3, "#c9d3df") });
    d("circle", { cx: 350, cy: 103, r: 28, style: ink(2.5, "#eef3f8") });
    for (const [a, b] of [[0, -24], [21, 12], [-21, 12]]) d("line", { x1: 350, y1: 103, x2: 350 + a, y2: 103 + b, style: { stroke: "var(--ink)", "stroke-width": 7, "stroke-linecap": "round" } });
    for (let k = 0; k < 5; k++) d("line", { x1: 390, y1: 76 + k * 13, x2: 420, y2: 76 + k * 13, style: { stroke: "var(--ink-2)", "stroke-width": 2.5 } });
    d("path", { d: "M322 148 l0 12 M418 148 l0 12", style: ink(6) });
    say("Busiest month", { x: 8, y: 24, cls: "t-name" });
    say("Service", { x: 218, y: 24, anchor: "middle", cls: "t-name" });
    say("New load", { x: 370, y: 24, anchor: "middle", cls: "t-name" });
    const top = Math.max(...(inputs.monthly_demands || [0]).map(Number));
    say(`${num(top, { digits: 1 })} ${unit(inputs.units)}`, { x: 74, y: 186, anchor: "middle" });
    say(`${num(inputs.rating_amps)} A`, { x: 218, y: 186, anchor: "middle" });
    say(`${num(inputs.new_load_amps, { digits: 1 })} A`, { x: 370, y: 186, anchor: "middle" });
    if (!reveal) return;
    // What the calculator counted, laid end to end against the limit.
    const now = numberIn(line(result, "with what the meter did not see") || line(result, "highest phase"));
    const more = numberIn(line(result, "existing x 1.25")), all = numberIn(line(result, "total against the limit"));
    const limit = numberIn(limitText(result)), scale = Math.max(limit, all) * 1.06, X = 12, W = 416, Y = 208, H = 32;
    const at = (v) => X + (W * v) / scale;
    d("rect", { x: X, y: Y, width: W, height: H, style: ink(2, "var(--grid-2)") });
    const part = (from, to, fill, text, dark) => {
      const w = Math.max(0, at(to) - at(from));
      d("rect", { x: at(from), y: Y, width: w, height: H, style: ink(1.5, fill) });
      const mid = at(from) + w / 2, half = text.length * 6 + 6;
      if (w > half * 2 && Math.abs(at(limit) - mid) > half) say(text, { x: mid, y: Y + 23, anchor: "middle", size: 20 }).setAttribute("style", `fill: ${dark ? "#fff" : "var(--ink)"}`);
    };
    part(0, now, "color-mix(in srgb, var(--ink) 78%, var(--blue))", "today", true);
    part(now, more, "color-mix(in srgb, var(--ink) 22%, #fff)", "+25%");
    part(more, all, "var(--amber)", "new");
    if (all > limit) d("rect", { x: at(limit), y: Y + H, width: at(all) - at(limit), height: 7, style: { fill: "var(--fail)" } });
    d("line", { x1: at(limit), y1: Y - 7, x2: at(limit), y2: Y + H + 7, style: { stroke: "var(--sheet)", "stroke-width": 11 } });
    d("line", { x1: at(limit), y1: Y - 7, x2: at(limit), y2: Y + H + 7, style: { stroke: "var(--ink)", "stroke-width": 5 } });
    say(`Counts as ${totalText(result)} A of ${num(limit)} A`, { x: X, y: 274 });
  };
}

function job(a) {
  const [phase, volts] = SYSTEMS[a.system];
  const legs = typeof a.clamps === "object" ? [a.clamps.a, a.clamps.b, ...(phase === 3 ? [a.clamps.c] : [])] : null;
  return {
    data_source: "utility",
    monthly_demands: Array(a.bill.months).fill(a.bill.demand),
    demand_interval_minutes: a.interval === UNSURE ? 60 : a.interval,
    units: a.units,
    ...(a.units === "kW" && a.bill.pf !== undefined ? { power_factor: a.bill.pf } : {}),
    phase, volts, service_or_feeder: "service", rating_amps: a.rating,
    ...(typeof a.wire === "object" ? { conductor_ampacity_amps: a.wire.amps } : {}),
    ...(legs ? { phase_amps: legs } : {}),
    onsite_generation_or_peak_shaving: a.solar,
    ...(typeof a.off === "object" ? { load_not_running_amps: a.off.amps } : {}),
    new_load_amps: a.load.amps, new_load_continuous: a.long,
  };
}

export default {
  steps: ["Guess", "Try it", "Your job"],
  terms: {
    demand: "the most power the building pulled at one time that month, averaged over a few minutes. The utility bills for it.",
    "power factor": "how much of the current does real work. A lower number means more amps for the same kW.",
    hot: "a wire that isn't the neutral or the ground. Three-phase has three.",
    "peak shaving": "a battery or a generator that kicks in to keep the utility bill down.",
    MCA: "minimum circuit ampacity, the amps the maker says to size the wire for.",
  },
  picture: { view: VIEW, build, describe: (i) => `A utility meter with a busiest month of ${num(Math.max(...i.monthly_demands), { digits: 1 })} ${unit(i.units)}, the ${num(i.rating_amps)} amp service it feeds, and a new load of ${num(i.new_load_amps, { digits: 1 })} amps.` },
  against: (result) => (/ampacity/.test(limitText(result)) ? `The limit is ${limitText(result).split(" conductor")[0]}, what the service wires are good for.` : `The limit is the ${limitText(result)}.`),

  guess: {
    title: "Is there room for one more?",
    say: (i) => [`This building has an ${num(i.rating_amps)} A service. On a busy day the heaviest [hot] clamps at ${num(i.phase_amps[0])} A.`,
      `The owner wants to add a machine that pulls ${num(i.new_load_amps)} A and runs all day.`],
    ask: "Will the machine fit on this service?",
    choices: [
      { label: "Yes, with plenty of room", right: (r) => total(r).state === "pass" && percent(r) < 90 },
      { label: "Yes, but only just", right: (r) => total(r).state === "pass" && percent(r) >= 90 },
      { label: "No, it's full", right: (r) => total(r).state !== "pass" },
    ],
    right: "Right. It fits, but only just.",
    wrong: "It fits, but only just.",
    why: (r) => `That was one day. The utility bills show the busiest day of the whole year: ${heaviest(r)} A on that same hot. Then the code adds 25 percent to that, ` +
      "and to any load that runs 3 hours or more.",
    next: "Next: change the machine",
  },

  turn: {
    title: "Now make the machine bigger",
    say: () => ["Tap + for a bigger machine, and watch the room run out."],
    unit: "step", less: "Smaller machine", more: "Bigger machine",
    values: [25, 50, 75, 100, 125, 150, 200],
    get: (i) => i.new_load_amps,
    set: (i, v) => { i.new_load_amps = v; return i; },
    label: () => "A machine",
    over: (r) => [`Over by ${over(r)}. It might run for years and never trip. The code still says no, because there's no room left for the busiest day.`],
    under: (r) => [`It fits. That leaves ${under(r)}, with the 25 percent already added.`],
    fix: (i) => ({ label: "Go back to 125 A", inputs: { ...i, new_load_amps: 125 }, after: "Same building, 125 A machine." }),
    next: "Next: your job",
  },

  questions: [
    { id: "units", short: "Bill is in", title: "What does the bill count demand in?", few: true,
      where: "Find the [demand] line on the electric bill. Don't use the kWh line. That's energy, and it's a much bigger number.",
      show: { say: "On a bill it reads like this: ", parts: ["Energy 148,200 kWh · ", "Demand 380 kW", " · PF 0.92"], mark: 1 },
      options: () => [{ value: "kW", label: "kW", note: "Most bills" }, { value: "kVA", label: "kVA" }] },
    { id: "bill", short: "The bills", title: "What's the highest demand in the last 12 months?",
      where: "Go through all 12 bills and take the highest [demand], on-peak or off-peak. If this service has more than one meter, stop here. They all have to be added up.",
      fields: (a) => [
        { id: "demand", label: "Highest demand", unit: a.units, min: 1, max: 5000 },
        { id: "months", label: "Bills you looked at", unit: "months", min: 1, max: 12, whole: true },
        ...(a.units === "kW" ? [{ id: "pf", label: "Power factor", unit: "", min: 0.5, max: 1, optional: true, note: "On the same bill, like 0.92. Leave it blank if it isn't there." }] : []),
      ],
      told: (a) => `${num(a.bill.demand, { digits: 1 })} ${a.units}, from ${a.bill.months} ${a.bill.months === 1 ? "bill" : "bills"}${a.bill.pf !== undefined ? `, power factor ${a.bill.pf}` : ""}` },
    { id: "interval", short: "Averaged over", title: "How many minutes is that demand averaged over?", few: true,
      where: "It's on the bill or the utility's rate sheet, as “15 minute demand” or “demand interval”. The utility will tell you if you call.",
      options: () => [{ value: 15, label: "15 minutes", note: "The most common" }, { value: 30, label: "30 minutes" }, { value: 60, label: "60 minutes" },
        { value: UNSURE, label: "I don't know", note: "Counted as 60, the safe side", told: "Not known, counted as 60 minutes" }] },
    { id: "system", short: "Voltage", title: "What voltage is the service?", few: true,
      where: "It's on the main gear's label, or on the one-line. Not one of these? Tap “Show everything”.",
      options: () => [{ value: "208", label: "208Y/120", note: "Three-phase" }, { value: "480", label: "480Y/277", note: "Three-phase" },
        { value: "240", label: "120/240", note: "Single-phase" }, { value: "240d", label: "240 delta", note: "Three-phase", told: "240 delta, three-phase" }] },
    { id: "rating", short: "Service size", title: "How many amps is the service?",
      where: "Read the main breaker or fuse, and the gear's label. If they don't match, use the smaller one.",
      options: () => RATINGS.map((v) => ({ value: v, label: num(v), told: `${num(v)} A` })) },
    { id: "wire", short: "Service wires", title: "Are the service wires good for all of that?",
      where: "The one-line gives their size and how many sets. Your foreman can look up what they carry. Some services have wires good for a little less than the main.",
      fields: () => [{ id: "amps", label: "No, they're good for", unit: "A", min: 15, max: 6000 }],
      options: (a) => [{ value: "full", label: `Yes, ${num(a.rating)} A or more`, told: "Good for the full size" }, { value: "utility", label: "They're the utility's wires", note: "The utility checks its own" }],
      told: (a) => `Good for ${num(a.wire.amps, { digits: 1 })} A` },
    { id: "clamps", short: "Clamp reads", title: "What do the hots clamp at on a busy day?",
      where: "A qualified person clamps each [hot] at the main, one right after the other, at the building's busiest hour. That shows which one carries the most.",
      fields: (a) => ["a", "b", "c"].slice(0, (SYSTEMS[a.system] || [3])[0] === 3 ? 3 : 2).map((id, k) => ({ id, label: `Hot ${k + 1}`, unit: "A", min: 0, max: 6000 })),
      check: (v) => (Object.values(v).some((x) => x > 0) ? "" : "All zeros isn't a reading. Clamp them again."),
      options: () => [{ value: NONE, label: "No readings yet", note: "You may get a “can't say yet”" }],
      told: (a) => `${Object.values(a.clamps).map((v) => num(v, { digits: 1 })).join(", ")} A` },
    { id: "solar", short: "Solar etc.", title: "Is there solar, a battery or a generator that runs with the utility?", few: true,
      where: "Look on the roof and by the main gear, or ask the building manager. Count [peak shaving] too. A standby generator that only runs in an outage doesn't count.",
      options: () => [{ value: "no", label: "No, none" }, { value: "yes", label: "Yes, or I'm not sure", told: "Yes, or not sure" }] },
    { id: "off", short: "Shut off", title: "Was anything big shut off that whole year?",
      where: "Ask the building manager about an empty floor, a chiller down for repair or a line not running. Get its amps off the nameplate, at this voltage. No amps? Stop here and get them.",
      fields: () => [{ id: "amps", label: "Yes, it pulls", unit: "A", min: 1, max: 6000 }],
      options: () => [{ value: "no", label: "No, it was all in use", told: "Nothing" }],
      told: (a) => `${num(a.off.amps, { digits: 1 })} A was off` },
    { id: "load", short: "New load", title: "How many amps does the new load pull?",
      where: "Use the full-load amps on its nameplate, or the [MCA] if that's all it gives. If it sits behind its own transformer, use the amps on the side this service feeds.",
      fields: () => [{ id: "amps", label: "New load", unit: "A", min: 1, max: 3000 }] },
    { id: "long", short: "Runs 3 hours", title: "Will it ever run 3 hours or more at a stretch?", few: true,
      where: "Ask whoever will use it. Lights, heating, cooling and car chargers usually do.",
      options: () => [{ value: "yes", label: "Yes, or I'm not sure", told: "Yes, or not sure" }, { value: "no", label: "No, never" }] },
  ],

  run: async (a) => job(a),

  outcome(result, a) {
    const c = total(result), said = line(result, "answer");
    const clamps = overBills(result) ? ["Your clamps read more than the busiest month on the bills. Check the bills for a meter multiplier, ask what was added since, and clamp it again.",
      ...(atClamps(result) ? [`If the clamps are right, this counts as ${atClamps(result)}, and that's too much for this service.`] : [])] : [];
    if (c.state === "pass" && !(result.checks || []).some((x) => x.state !== "pass")) {
      const tight = percent(result) >= 90;
      return { good: true, lead: tight ? "It fits, but only just." : "It fits.", todo: [`That leaves ${under(result)} after this load, with the 25 percent already added.`, ...clamps,
        ...(a.wire === "utility" ? ["Tell the utility about the new load before you tie it in. Their wires and transformer have to carry it too."] : [])] };
    }
    if (c.state === "fail") {
      return { good: false, lead: "It doesn't fit.", todo: [`It's over by ${over(result)}. Don't tie it in. Tell your foreman.`, ...clamps,
        ...(/ampacity/.test(limitText(result)) ? ["It's the service wires that run out first, not the main."] : []),
        "The ways out are a smaller load or a bigger service. The engineer decides."] };
    }
    if (a.solar === "yes") {
      return { good: false, lead: "The bills can't answer this one.", todo: ["Solar, a battery or a generator hides part of the load from the meter. The building could be pulling more than the bill shows.",
        "Ask the engineer for a full load calculation of the building. If you weren't sure, find out and change that answer."] };
    }
    const todo = [];
    if (/not enough recording/.test(said)) todo.push("You need all 12 months. A missing month could be the busiest one. The owner or the utility can get the rest.");
    if (!clamps.length && /clamp/i.test(said)) todo.push(a.clamps === NONE ? "Get each hot clamped at a busy hour. One could be carrying a lot more than the others." : "Clamp the hots again at the busiest hour. The readings you gave don't settle it.");
    if (/15 minute/.test(said)) todo.push("Ask the utility for the 15 minute demand. A longer average can hide a short peak.");
    if (/power factor/i.test(said) && a.units === "kW" && a.bill.pf === undefined) todo.push("Get the [power factor] from the utility. Without it nobody knows how many amps that kW is.");
    if (!todo.length && !clamps.length) todo.push("Take these numbers to the engineer.");
    return { good: false, lead: "Can't say yet.", todo: ["Don't tie it in on this.", ...todo, ...clamps] };
  },

  counted(a, result) {
    const out = [`Your highest bill is put in for every month. Only the highest one decides this.`];
    if (a.interval === UNSURE) out.push("The demand is taken as a 60 minute average, which adds to it.");
    if (a.units === "kW" && a.bill.pf === undefined) out.push("With no power factor, 0.80 is used. The real one could be lower.");
    if (!/clamps/.test(line(result, "highest phase"))) out.push(`${a.clamps === NONE ? "With no clamp readings" : "Those clamp readings are too low to use, so"}${a.clamps === NONE ? "," : ""} ${(/, ([\d.]+) percent/.exec(line(result, "highest phase")) || [])[1]} percent is added for the heaviest hot.`);
    out.push("This counts everything on the one meter. If the new load takes an old one's place, the old one is still counted.");
    return [out.join(" ")];
  },

  refused: (needs) => (needs.some((x) => /times the|watts|20 times/i.test(x)) ? "That demand is far too big for this service. Check that you typed kW and not kWh or watts, and check the service size." : ""),

  more: [
    { text: "The breaker and wire for the new load itself." },
    { text: "The panel it ties into. It has its own limit." },
    { text: "Car chargers going on this service.", href: "card.html?card=EV%201", link: "Chargers on the service you have, card EV 1" },
    { text: "The engineer and the inspector have the last word." },
  ],

  // A made-up job, for someone with none in front of them. tests/test_walks.py answers it from what is found.
  practice: {
    say: "A small shop wants a 40 amp air compressor on the service it already has.",
    found: {
      units: "The bill says Demand 20 kVA.",
      bill: "You went through all 12 bills. The highest demand is 20 kVA.",
      interval: "The bill says 15 minute demand.",
      system: "The gear's label says 208Y/120 V.",
      rating: "The main is 225 amps, and so is the gear.",
      wire: "Your foreman looked them up. They're good for 225.",
      clamps: "On a busy Friday: 50, 48 and 48.",
      solar: "Nothing on the roof, and nothing by the gear.",
      off: "Nothing has been down all year.",
      load: "The compressor's nameplate says 40 amps.",
      long: "It runs for a few minutes, then shuts off.",
    },
    answers: { units: "kVA", bill: { demand: 20, months: 12 }, interval: 15, system: "208", rating: 225, wire: "full", clamps: { a: 50, b: 48, c: 48 }, solar: "no", off: "no", load: { amps: 40 }, long: "no" },
  },
};
