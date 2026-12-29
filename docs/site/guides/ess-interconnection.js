// The walk-through for card Battery 1, solar and battery on one bus. Words and pixels only: every figure named
// here is an input or is read from the ess-interconnection tool's own result (tests/test_walks.py runs each step
// and choice). The questions about the board and its picture come from Solar 3 (guides/pv-interconnection.js).

import { num, pick, check } from "../kit/stage.js";
import { A, mainsFor, boardTerms, boardView, boardPicture, describeBoard, placed, boardQuestions, spot, boardMore } from "./pv-interconnection.js";

const amps = (text) => Number(String(text).replace(/,/g, ""));

function read(inputs, result) {
  const bus = check(result, "Sources on the bus") || {}, main = check(result, "Bus protected at its rating") || {};
  const options = String(pick(result, ["answer", "options"]));
  const ways = String((result.answer || {})["ways out"] || "");
  const state = bus.state;
  const at120 = inputs.center_fed === "yes" ? inputs.dwelling_unit === "yes" : inputs.sources_at_opposite_end === "yes" || state === "marginal";
  const failed = /Does not fit\. ([\d,.]+) A against ([\d,.]+) A, over by ([\d,.]+) A/.exec(bus.detail || "") || [];
  const [, total] = /100 percent: ([\d,.]+) A/.exec(options) || [];
  const [, line120] = /120 percent.*?A against ([\d,.]+) A/.exec(options) || [];
  return {
    state, at120, mainTooBig: main.state === "fail", over: failed[3], total: failed[1] || total,
    limit: failed[2] || (at120 ? line120 : num(inputs.busbar_amps)),
    counted: (/^([\d,.]+) A/.exec(String(pick(result, ["answer", "counted against the bus"]))) || [])[1],
    fits100: /by the 100 percent/.test(bus.detail || ""),
    move: /^Move the solar and battery breakers/.test(ways),
    smaller: Number((/Lower the main to (\d+) A/.exec(ways) || [])[1]) || null,
    hold: (/holding the inverters to ([\d,.]+) A or less/.exec(ways) || [])[1],
  };
}

const jobOf = (i) => ({ bus: i.busbar_amps, main: i.main_amps, ...placed(i.center_fed, i.sources_at_opposite_end),
  sources: i.sources.map((s) => ({ battery: s.kind !== "solar", words: `${num(s.count)} × ${A(s.output_amps, 1)} ${s.kind === "solar" ? "solar" : "battery"}` })) });

/** A smaller main worth trying: one this board could take, and not a small fraction of the one that is there. */
function worthTrying(a, main) {
  const sizes = mainsFor(a.bus), from = sizes.indexOf(a.main), to = sizes.indexOf(main);
  return to >= 0 && from - to <= 5;
}

export default {
  steps: ["Guess", "Try it", "Your job"],
  terms: { ...boardTerms, inverter: "the box that turns DC from the solar or the battery into the AC the building uses.",
    hybrid: "one inverter that runs the solar and the battery together." },
  picture: { view: boardView, describe: (i) => describeBoard(jobOf(i)),
    build: (root) => boardPicture(root, (i, result) => {
      const r = read(i, result);
      return { job: jobOf(i), sum: { total: amps(r.total), totalWords: r.total, limit: amps(r.limit), limitWords: r.limit, main: Number(i.main_amps), state: r.state } };
    }) },
  against(result, inputs) {
    const r = read(inputs, result), bus = A(inputs.busbar_amps);
    return !r.at120 ? `The limit is ${A(r.limit)}, what the bus is rated for.`
      : r.state === "marginal" ? `The limit is ${A(r.limit)}, 120% of the ${bus} bus, and only with the breakers at the far end.`
        : `The limit is ${A(r.limit)}, 120% of the ${bus} bus.`;
  },

  guess: {
    title: "Does the battery count too?",
    say: (i) => [`This board has an ${A(i.busbar_amps)} [bus] and an ${A(i.main_amps)} main. At the bottom go ${num(i.sources[0].count)} solar inverters, ` +
      `${A(i.sources[0].output_amps)} each, and a battery [inverter], ${A(i.sources[1].output_amps)}.`,
    "Your buddy says to skip the battery. It runs at night, when the solar is off."],
    ask: "Count it all. Does it fit on this board?",
    yes: "Yes, it fits", no: "No, it doesn't",
    right: "Right. It's over the limit.",
    wrong: "It doesn't. It's over the limit.",
    why: "Your buddy is wrong. A battery can push at noon too, right along with the solar and the utility. So every inverter on the [bus] counts, at 125% because it's [continuous].",
    next: "Next: shrink the battery",
  },

  turn: {
    title: "Now try a smaller battery inverter",
    say: () => ["Tap − for a smaller one. The solar and the main stay the same."],
    unit: "size", less: "Smaller battery inverter", more: "Bigger battery inverter", values: [24, 32, 40, 48, 60, 64],
    get: (i) => i.sources[1].output_amps, set: (i, v) => { i.sources[1].output_amps = v; return i; },
    label: () => "A battery inverter",
    over(result, i) {
      const r = read(i, result);
      return [`All the inverters together count as ${A(r.counted)}, on top of the ${A(i.main_amps)} main. That's ${A(r.over)} too much.`];
    },
    under: (result, i) => [Number(i.main_amps) < Number(i.busbar_amps)
      ? "A smaller main lets less in from the utility, so there's room for the inverters. The building has to be able to live on that main."
      : `It fits now. The inverters count as ${A(read(i, result).counted)}. It only works with those breakers at the [far end] from the main.`],
    fix(i, result) {
      const main = read(i, result).smaller;
      return main ? { label: `Try a ${A(main)} main`, inputs: { ...i, main_amps: main }, after: `Same inverters, ${A(main)} main.` } : null;
    },
    next: "Next: your job",
  },

  questions: [
    ...boardQuestions({ does: "do the solar and battery breakers", it: "they're all", other: "Even if it's only one of them" }),
    { id: "solar", short: "Solar", title: "What solar lands on this board?",
      where: "Each solar [inverter]'s nameplate or data sheet, as maximum continuous output current, in amps. Don't use kW. Count the old ones and the new ones. " +
        "If they aren't all the same, use the biggest one's amps.",
      show: { say: "On the nameplate it reads like this: ", parts: ["40 kW · 480 V 3 PH · ", "MAX OUTPUT 48 A"], mark: 1 },
      fields: () => [{ id: "amps", label: "Each one", unit: "A", min: 1, max: 1000 }, { id: "count", label: "How many", min: 1, max: 40, whole: true }],
      options: () => [{ value: "none", label: "No solar on this board", told: "None" }],
      told: (a) => `${num(a.solar.count)} at ${A(a.solar.amps, 2)}` },
    { id: "battery", short: "Battery", title: "What does the battery put out?",
      where: "The battery [inverter]'s nameplate or data sheet, as maximum continuous output current, in amps. Not the battery's kWh. If it's a [hybrid], count it once, here. " +
        "If they aren't all the same, use the biggest one's amps.",
      show: { say: "On the nameplate it reads like this: ", parts: ["50 kW / 100 kWh · 480 V 3 PH · ", "MAX OUTPUT 60 A"], mark: 1 },
      fields: () => [{ id: "amps", label: "Each one", unit: "A", min: 1, max: 1000 }, { id: "count", label: "How many", min: 1, max: 40, whole: true }],
      told: (a) => `${num(a.battery.count)} at ${A(a.battery.amps, 2)}` },
  ],

  async run(a) {
    const at = spot(a);
    return {
      busbar_amps: a.bus, main_amps: a.main, ...(at ? { sources_at_opposite_end: at } : {}),
      center_fed: a.place === "middle" ? "yes" : "no", ...(a.place === "middle" ? { dwelling_unit: a.house } : {}),
      sources: [
        ...(a.solar === "none" ? [] : [{ kind: "solar", name: "Solar inverters", output_amps: a.solar.amps, count: a.solar.count }]),
        { kind: "battery", name: "Battery inverters", output_amps: a.battery.amps, count: a.battery.count },
      ],
    };
  },

  outcome(result, a, inputs) {
    const r = read(inputs, result);
    const all = a.solar === "none" ? "The battery" : "The solar and the battery";
    if (r.mainTooBig) {
      return { good: false, lead: "Stop. The main is too big for the bus.",
        todo: ["That's a problem before anything new goes in. Read both labels again. If they're right, tell your foreman now."] };
    }
    if (r.state === "pass") {
      return { good: true, lead: a.solar === "none" ? "The battery fits on this board." : "The solar and the battery fit on this board.", todo: [
        ...(r.fits100 ? [] : [a.place === "middle" ? "Put them all at one end of the bus, top or bottom. Don't split them between both ends."
          : "It only fits because those breakers are at the [far end]. Put a label on them that says not to move them."]),
        "The utility has to approve the job before you turn it on."] };
    }
    if (r.state === "marginal") {
      return { good: false, lead: "It fits only if those breakers are at the far end.",
        todo: ["Go look, or ask who laid out the board. Anywhere else on the bus, it doesn't fit."],
        next: { label: "They're at the far end", answers: { far: "far" } } };
    }
    if (r.move && a.far === "near") {
      return { good: false, lead: "It doesn't fit where those breakers are.",
        todo: ["Move the solar and battery breakers to the [far end] from the main and it fits. They need a label there that says not to move them."],
        next: { label: "Try the far end", answers: { far: "far" } } };
    }
    const end = a.place === "end" && a.far !== "far";
    return { good: false, lead: `${all} ${a.solar === "none" ? "doesn't" : "don't"} fit on this board.`,
      todo: [`The inverters count as ${A(r.counted)} on top of your ${A(a.main)} main. That's ${A(r.over)} over the limit.`,
        "Don't land it. Take it to your foreman and the engineer. The usual ways out are a smaller main if a [load calculation] allows it, a bigger board, or a tap ahead of the main." +
        (r.hold ? ` A listed control system that holds the inverters to ${A(r.hold)} can work too${end ? ", with the breakers at the far end" : ""}.` : "")],
      next: r.smaller && worthTrying(a, r.smaller) ? { label: `Try a ${A(r.smaller)} main${end ? " and the far end" : ""}`, answers: { main: r.smaller, ...(end ? { far: "far" } : {}) } } : null };
  },

  counted: (a) => [
    "Every inverter is counted at full output, all at once. Nothing is taken off for a control system that holds them back.",
    `It counts the utility, ${a.solar === "none" ? "" : "the solar "}${a.solar === "none" ? "" : "and "}the battery. Anything else that feeds this board would add to the total. Charging the battery from the utility is a load, and isn't counted here.`,
  ],

  more: [
    { text: "Each inverter's own breaker. It has to be at least 125% of what that inverter puts out." },
    ...boardMore,
    { text: "The battery's own disconnect, where it can sit, and what the fire marshal wants." },
    { text: "The utility's own rules. They can say no to a job the code allows." },
    { text: "How long the battery runs the building.", href: "card.html?card=Battery%202", link: "Backup runtime, card Battery 2" }],

  // A made-up job, for someone with none in front of them. tests/test_walks.py answers it from what is found.
  practice: {
    say: "A pharmacy has solar already, and now it wants a battery.",
    found: {
      bus: "The label says 208Y/120 V, 3 PH, 400 A MAX.",
      main: "The trip unit says 350.",
      place: "The main is at the top.",
      far: "The solar and the battery both land at the very bottom.",
      solar: "2 inverters on the roof. Each nameplate says MAX OUTPUT 24 A.",
      battery: "One inverter. The nameplate says MAX OUTPUT 27.8 A.",
    },
    answers: { bus: 400, main: 350, place: "end", far: "far", solar: { amps: 24, count: 2 }, battery: { amps: 27.8, count: 1 } },
  },
};
