// The walk-through for card Solar 3, solar on the bus. Words and pixels only: every figure named here is an
// input or is read from the pv-interconnection tool's own result (tests/test_walks.py runs each step and choice).
// The questions about the board and its picture are shared with Battery 1 (guides/ess-interconnection.js).

import { group, clear, label, num, step, pick, numberIn, check } from "../kit/stage.js";
import { draw, ink, module, breakerFace } from "../kit/thumb.js";

// ---------- the board, shared with Battery 1 ----------

const BUSES = [100, 125, 200, 225, 400, 600, 800, 1000, 1200, 1600, 2000, 2500, 3000, 4000];
const MAINS = [60, 70, 80, 90, 100, 110, 125, 150, 175, 200, 225, 250, 300, 350, 400, 450, 500, 600, 700, 800, 1000, 1200, 1600, 2000, 2500, 3000, 4000];
/** Amps that never break across two lines: "1,000 A", not "1,000" and then "A". */
export const A = (v, digits = 0) => `${typeof v === "string" ? v.replace(/ A$/, "") : num(v, { digits })}\u00a0A`;
/** The mains worth offering on this bus: every size up to it, and one size over, which is a problem of its own. */
export const mainsFor = (bus) => {
  const over = MAINS.findIndex((v) => v > bus);
  return (over < 0 ? MAINS : MAINS.slice(0, over + 1)).slice(-14);
};

export const boardTerms = {
  bus: "the metal bars inside the board that every breaker snaps or bolts onto. They can only carry so many amps.",
  "far end": "the end of the bus farthest from the main. Power comes in from both ends and meets in the middle, so no one spot carries all of it.",
  continuous: "running three hours or more at a time. Solar and batteries do, so the code counts them at 125% of their amps.",
  "load calculation": "the engineer's or electrician's total of what the building really needs, in amps.",
};

const VIEW = [0, 0, 440, 316];
/**
 * job: { bus, main, middle, far, sources: [{ battery, words }] }, far being "far", "near" or "unsure".
 * sum: { total, limit, main, state, words } read from the result, drawn once the guess is made.
 */
export function boardPicture(root, read) {
  const art = group(root, {}), words = group(root, {});
  return ({ inputs, result, reveal }) => {
    clear(art); clear(words);
    const { job, sum } = read(inputs, result);
    const say = (text, o) => label(words, text, { size: 21, cls: "t-name", ...o });
    const d = draw(art), n = job.sources.length;
    d("rect", { x: 12, y: 36, width: 138, height: 178, rx: 4, style: ink(3, "#e3eaf3") });
    d("line", { x1: 81, y1: 46, x2: 81, y2: 204, style: { stroke: "var(--copper, #b87333)", "stroke-width": 14 } });
    for (let y = 98; y < 200; y += 17) for (const x of [21, 113]) d("rect", { x, y, width: 29, height: 11, rx: 1.5, style: { fill: "#fff", stroke: "var(--ink-2)", "stroke-width": 1.2 } });
    say(`${num(job.bus)} A bus`, { x: 12, y: 24 });
    const mainY = job.middle ? (n > 1 ? 66 : 96) : 46;
    breakerFace(art, { x: 56, y: mainY, w: 50, h: 40 });
    d("line", { x1: 106, y1: mainY + 20, x2: 168, y2: mainY + 20, style: { stroke: "var(--ink)", "stroke-width": 5 } });
    say(`${num(job.main)} A main`, { x: 176, y: mainY + 27 });
    job.sources.forEach((s, k) => {
      const near = !job.middle && job.far === "near";
      const y = near ? mainY + 46 + k * 38 : 170 - (n - 1 - k) * 38, mid = y + 17;
      const unsure = !job.middle && job.far === "unsure";
      d("rect", { x: 56, y, width: 50, height: 34, rx: 3, style: { ...ink(2.5, "#fff"), ...(unsure ? { "stroke-dasharray": "6 5" } : {}) } });
      if (unsure) say("?", { x: 81, y: mid + 8, anchor: "middle" });
      else d("rect", { x: 71, y: y + 8, width: 20, height: 18, rx: 2, style: { fill: s.battery ? "var(--blue)" : "var(--amber)" } });
      d("line", { x1: 106, y1: mid, x2: 168, y2: mid, style: { stroke: "var(--ink)", "stroke-width": 4 } });
      if (s.battery) {
        d("rect", { x: 168, y: mid - 13, width: 40, height: 26, rx: 3, style: ink(2.5, "#d5dee9") });
        d("rect", { x: 208, y: mid - 5, width: 5, height: 10, style: { fill: "var(--ink)" } });
        d("path", { d: `M178 ${mid} h10 M183 ${mid - 5} v10 M193 ${mid} h9`, style: ink(2.5) });
      } else module(art, { x: 168, y: mid - 14, w: 44, h: 28, cols: 3, rows: 2 });
      say(s.words, { x: 222, y: mid + 7 });
    });
    if (!reveal) return;
    // The rule's own sum: the main, then the inverters at 125 percent on top of it, against the line it is held to.
    const scale = Math.max(sum.total, sum.limit) * 1.06, px = (v) => 416 * Math.max(0, Math.min(1, v / scale));
    const y = 238, h = 30, from = px(sum.main), to = px(sum.total), line = px(sum.limit), over = sum.state === "fail";
    d("rect", { x: 12, y, width: 416, height: h, style: ink(2, "var(--grid-2)") });
    d("rect", { x: 12, y, width: from, height: h, style: { fill: "color-mix(in srgb, var(--ink) 78%, var(--blue))" } });
    d("rect", { x: 12 + from, y, width: Math.max(0, to - from), height: h, style: { fill: "var(--amber)" } });
    if (over && to > line) d("rect", { x: 12 + line, y, width: to - line, height: h, style: { fill: "url(#hatch-failwalk) var(--fail)" } });
    d("line", { x1: 12 + line, y1: y - 9, x2: 12 + line, y2: y + h + 9, style: { stroke: "var(--ink)", "stroke-width": 4 } });
    say(`Adds up to ${sum.totalWords} A`, { x: 12, y: 304, cls: "t-val" });
    say(`Limit ${sum.limitWords} A`, { x: 428, y: 304, anchor: "end", cls: "t-val" });
  };
}
export const boardView = VIEW;

export const describeBoard = (job) => `A board with ${num(job.bus)} amp bus bars and a main breaker of ${num(job.main)} amps ${job.middle ? "in the middle of the bus" : "at the top"}. ` +
  `${job.sources.map((s) => s.words).join(" and ")} ${job.middle ? "at one end of the bus" : job.far === "far" ? "at the other end from the main" : job.far === "near" ? "next to the main" : "with their place on the bus not known"}.`;

/** Where the main and the new breakers sit, from inputs that spell it the same way in both tools. */
export const placed = (centerFed, opposite) => ({ middle: centerFed === "yes", far: opposite === "yes" ? "far" : opposite === "no" ? "near" : "unsure" });

export const boardQuestions = (what) => [
  { id: "bus", short: "Bus", title: "What is the board's bus rated for?",
    where: "On the board's own label, inside the door or on the front. It says BUS, MAINS or MAX AMPS. Don't use the main breaker's number: the [bus] can be bigger.",
    show: { say: "On the label it reads like this: ", parts: ["208Y/120 V · 3 PH · ", "800 A MAX"], mark: 1 },
    options: () => BUSES.map((v) => ({ value: v, label: A(v) })) },
  { id: "main", short: "Main", title: "What size is the main breaker?",
    where: "The number on its handle or its trip unit. If the board has no main breaker, use the breaker upstream that feeds it.",
    options: (a) => mainsFor(a.bus).map((v) => ({ value: v, label: A(v) })) },
  { id: "place", short: "Main sits", title: "Where does the main sit?", few: true,
    where: "Take a look at the front of the board. With no main breaker, look for where the feeder lands.",
    options: () => [{ value: "end", label: "At one end", note: "Top or bottom. Most boards" }, { value: "middle", label: "In the middle", note: "Breakers above it and below it" }] },
  { id: "house", short: "Building", title: "Is this in a house or an apartment?", few: true, when: (a) => a.place === "middle",
    where: "A board with its main in the middle gets one rule in a home and a stricter one everywhere else.",
    options: () => [{ value: "no", label: "No", note: "Stores, offices, shops, schools", told: "Not a home" }, { value: "yes", label: "Yes", note: "The board serves one home", told: "A home" }] },
  { id: "far", short: "Lands", title: `Where ${what.does} land?`, few: true, when: (a) => a.place === "end",
    where: `Look at the board, or ask who laid it out. You want to know if ${what.it} at the [far end] of the bus.`,
    options: () => [{ value: "far", label: "At the far end", note: "The last spaces away from the main" },
      { value: "near", label: "Somewhere else", note: what.other, told: "Not the far end" },
      { value: "unsure", label: "I don't know yet" }] },
];

/** The board's part of the job, in the words both tools share. Where a breaker's place is not known it is left out, so the tool holds the job. */
export const spot = (a) => (a.place === "middle" ? null : a.far === "far" ? "yes" : a.far === "near" ? "no" : null);

export const boardMore = [
  { text: "Every board between this one and the utility. The solar runs back through each one, so each gets this same check." },
  { text: "The main, if you changed it to make this fit. A smaller main has to carry the building.", href: "card.html?card=10", link: "Load study from meter data, card 10" },
  { text: "The other way to pass: add up every breaker in the board except the main, with the new ones in. If that's no more than the bus, it can fit. Tap See all the work to try it." },
];

// ---------- Solar 3 ----------

const BOARD = "load side on this board";
function read(result) {
  const said = String(pick(result, ["answer", BOARD]));
  const load = check(result, "Load-side connection") || {}, main = check(result, "Main against the bus");
  const room = String(pick(result, ["answer", "most solar current by the bus rule"]));
  const ways = Object.entries(result.answer).filter(([k]) => k.startsWith("way out")).map(([, v]) => String(v));
  const smaller = ways.find((w) => w.startsWith("Smaller main")) || "";
  return {
    said, state: load.state, mainTooBig: Boolean(main && main.state === "fail"),
    total: (/= ([\d,.]+) A against/.exec(said) || [])[1], limit: (/against (?:the )?([\d,.]+) A/.exec(said) || [])[1],
    at120: /120% of the/.test(said), room: numberIn(room),
    counted: String(step(result, "125 percent of the solar current").result), puts: String(step(result, "Inverter continuous output current").result),
    breaker: String(step(result, "Smallest solar breaker").result), only120: step(result, "100 percent rule").result !== "fits",
    move: ways.some((w) => w.startsWith("Solar breaker at the far end")),
    smaller: /rarely practical/.test(smaller) ? null : Number((/an? ([\d,]+) A main or smaller/.exec(smaller) || [])[1]?.replace(/,/g, "")) || null,
  };
}

const jobOf = (i) => ({ bus: i.busbar_amps, main: i.main_ocpd_amps, ...placed(i.center_fed, i.backfeed_at_opposite_end),
  sources: [{ words: `${num(i.inverters)} × ${num(i.inverter_output_amps, { digits: 1 })} A solar` }] });

const amps = (text) => Number(String(text).replace(/,/g, ""));

export default {
  steps: ["Guess", "Try it", "Your job"],
  terms: { ...boardTerms, inverter: "the box that turns the solar's DC into the AC the building uses." },
  picture: { view: VIEW, describe: (i) => describeBoard(jobOf(i)),
    build: (root) => boardPicture(root, (i, result) => {
      const r = read(result);
      return { job: jobOf(i), sum: { total: amps(r.total), totalWords: r.total, limit: amps(r.limit), limitWords: r.limit, main: Number(i.main_ocpd_amps), state: r.state } };
    }) },
  against(result, inputs) {
    const r = read(result), bus = A(inputs.busbar_amps);
    return !r.at120 ? `The limit is ${A(r.limit)}, what the bus is rated for.`
      : r.state === "marginal" ? `The limit is ${A(r.limit)}, 120% of the ${bus} bus, and only with the breaker at the far end.`
        : `The limit is ${A(r.limit)}, 120% of the ${bus} bus.`;
  },

  guess: {
    title: "Is there room for this solar?",
    say: (i) => [`The [bus] in this board is rated ${A(i.busbar_amps)}. The main at the top is ${A(i.main_ocpd_amps)} too. ` +
      `The solar crew wants to land ${num(i.inverters)} [inverter]s on it, ${A(i.inverter_output_amps, 1)} each, on a breaker at the bottom.`],
    ask: "Can this board take that much solar?",
    yes: "Yes, it can", no: "No, it can't",
    right: "Right. It's too much for this board.",
    wrong: "It can't. It's too much for this board.",
    why: "The bus gets fed from both ends now: the utility through the main, and the solar through its own breaker. So you add them up. " +
      "The solar counts at 125% because it's [continuous].",
    next: "Next: take some off",
  },

  turn: {
    title: "Now take inverters off",
    say: () => ["Tap − to take one off. Watch the total come down to the limit."],
    unit: "inverter", less: "One less inverter", more: "One more inverter", min: 1, max: 6,
    get: (i) => i.inverters, set: (i, v) => { i.inverters = v; return i; },
    label: (n) => (n === 1 ? "inverter" : "inverters"),
    over: (result, i) => [`The main can feed ${A(i.main_ocpd_amps)} and the solar counts as ${A(read(result).counted)}. Together that's over the limit.`],
    under: (result, i) => [Number(i.main_ocpd_amps) < Number(i.busbar_amps)
      ? "A smaller main lets less in from the utility, so there's room for the solar. The building has to be able to live on that main."
      : `It fits. With that main, this board only has room for ${A(read(result).room, 1)} of solar.`],
    fix(i, result) {
      const main = read(result).smaller;
      return main ? { label: `Try a ${A(main)} main`, inputs: { ...i, main_ocpd_amps: main }, after: `Same solar, ${A(main)} main.` } : null;
    },
    next: "Next: your job",
  },

  questions: [
    ...boardQuestions({ does: "does the solar breaker", it: "it's", other: "Next to the main, or partway down" }),
    { id: "other", short: "Other solar", title: "Is solar already on this board?", few: true,
      where: "Look for breakers marked solar or PV, and at the one-line. If a battery feeds this board too, stop here and use the Battery 1 card. It counts both.",
      options: () => [{ value: "no", label: "No, just the new solar", told: "None" }, { value: "yes", label: "Yes, there's some already", told: "Some, counted in" }] },
    { id: "solar", short: "Inverters", title: "What do the inverters put out?",
      where: "On each [inverter]'s nameplate or data sheet, as maximum continuous output current, in amps. Don't use kW. If the inverters aren't all the same, use the " +
        "biggest one's amps for all of them.",
      show: { say: "On the nameplate it reads like this: ", parts: ["25 kW · 208 V 3 PH · ", "MAX OUTPUT 69.4 A"], mark: 1 },
      fields: (a) => [{ id: "amps", label: "Each one", unit: "A", min: 1, max: 1000 },
        { id: "count", label: a.other === "yes" ? "How many, old and new" : "How many", min: 1, max: 40, whole: true }],
      told: (a) => `${num(a.solar.count)} at ${A(a.solar.amps, 2)}` },
  ],

  async run(a) {
    const at = spot(a);
    return {
      busbar_amps: a.bus, main_ocpd_amps: a.main, inverter_output_amps: a.solar.amps, inverters: a.solar.count,
      center_fed: a.place === "middle" ? "yes" : "no",
      ...(at ? { backfeed_at_opposite_end: at } : {}), ...(a.place === "middle" ? { dwelling: a.house } : {}),
    };
  },
  refused: (needs) => (needs.some((n) => /largest standard rating/.test(n)) ? "That's more solar than any one board can take. Check the amps and how many." : ""),

  outcome(result, a) {
    const r = read(result);
    if (r.mainTooBig) {
      return { good: false, lead: "Stop. The main is too big for the bus.",
        todo: ["That's a problem before any solar goes in. Read both labels again. If they're right, tell your foreman now."] };
    }
    if (r.state === "pass") {
      return { good: true, lead: "The solar fits on this board.", todo: [
        ...(r.only120 ? [a.place === "middle" ? "Put the solar at one end of the bus, top or bottom. Don't split it between both ends."
          : "It only fits because the solar breaker is at the [far end]. Put a label on it that says not to move it."] : []),
        `If all the inverters share one breaker here, that breaker has to be ${A(r.breaker)} or bigger. The utility has to approve the job before you turn it on.`] };
    }
    if (r.state === "marginal") {
      return { good: false, lead: "It fits only if the breaker is at the far end.",
        todo: ["Go look, or ask who laid out the board. Anywhere else on the bus, it doesn't fit."],
        next: { label: "It's at the far end", answers: { far: "far" } } };
    }
    if (r.move && a.far === "near") {
      return { good: false, lead: "It doesn't fit where that breaker is.",
        todo: ["Move the solar breaker to the [far end] from the main and it fits. It needs a label there that says not to move it."],
        next: { label: "Try the far end", answers: { far: "far" } } };
    }
    return { good: false, lead: "The solar doesn't fit on this board.",
      todo: [r.room >= 1 ? `The inverters put out ${A(r.puts)}. With that main, this board has room for ${A(r.room, 1)}.` : "With that main, this board has no room for solar at all.",
        "Don't land it. Take it to your foreman and the engineer. The usual ways out are a smaller main if a [load calculation] allows it, fewer inverters here, or a tap ahead of the main."],
      next: r.smaller && mainsFor(a.bus).includes(r.smaller) ? { label: `Try a ${A(r.smaller)} main`, answers: { main: r.smaller } } : null };
  },

  counted: (a) => [
    `Counted at full output, all at once. Nothing is taken off for a control system that holds the solar back.${a.other === "yes" ? " The solar already there is counted at the size of the biggest inverter." : ""}`,
    "It counts the utility and solar only. A battery or anything else that feeds this board would add to the total.",
  ],

  more: [...boardMore,
    { text: "The utility's own rules. They can say no to a job the code allows." },
    { text: "Fault current. The solar breaker has to be rated for it, like every breaker in the board.", href: "card.html?card=09", link: "Available fault current, card 09" }],

  // A made-up job, for someone with none in front of them. tests/test_walks.py answers it from what is found.
  practice: {
    say: "A small shop wants solar on the 200 amp panel it already has.",
    found: {
      bus: "The label says 120/240 V, 200 A MAX.",
      main: "The handle says 200.",
      place: "The main is at the top, by itself.",
      far: "The solar breaker goes in the very last space, at the bottom.",
      other: "No solar breakers, and none on the one-line.",
      solar: "One inverter. The nameplate says MAX OUTPUT 32 A.",
    },
    answers: { bus: 200, main: 200, place: "end", far: "far", other: "no", solar: { amps: 32, count: 1 } },
  },
};
