// The walk-through for card Solar 1, PV string voltage. Words and pixels only: every figure named here is an
// input or is read from the pv-string-voltage tool's own result (tests/test_walks.py runs each step and choice).

import { group, clear, label, num, step, pick, check, numberIn } from "../kit/stage.js";
import { draw, module } from "../kit/thumb.js";

// Outdoor temperatures the way the trade says them, with the Celsius the job is worked at. Where the two don't
// land on a whole degree the cold ones are taken colder and the hot ones hotter, so the answer leans safe.
const COLD = [["40°F", 4], ["35°F", 1], ["30°F", -2], ["25°F", -4], ["20°F", -7], ["15°F", -10], ["10°F", -13], ["5°F", -15], ["0°F", -18], ["-5°F", -21],
  ["-10°F", -24], ["-15°F", -27], ["-20°F", -29], ["-25°F", -32], ["-30°F", -35], ["-35°F", -38], ["-40°F", -40], ["-45°F", -43], ["-50°F", -46]];
export const HOT = [["80°F", 27], ["85°F", 30], ["90°F", 33], ["95°F", 35], ["100°F", 38], ["105°F", 41], ["110°F", 44], ["115°F", 47], ["120°F", 49]];
const PRACTICE = [["-9°F", -23]];   // the practice job's own cold morning
export const inF = (c) => (([...COLD, ...HOT, ...PRACTICE].find(([, v]) => v === Number(c)) || [])[0] || `${c}°C`);

const V = (v) => `${typeof v === "string" ? v : num(v, { digits: 1 })}\u00a0V`;
const amount = (n) => `${num(n)} ${Number(n) === 1 ? "module" : "modules"}`;

function read(result) {
  const said = (k) => String(pick(result, ["answer", k]));
  const state = (name) => (check(result, name) || {}).state || "pass";
  const low = said("lowest working voltage").split(" on a ")[0], few = String(step(result, "Fewest modules per string").result);
  const colds = ["Highest string voltage", "Code voltage limit", "Module maximum system voltage"].map(state);
  const light = /\((\d+) at the light end\)/.exec(few);
  return {
    high: (/^([\d.]+) V/.exec(said("highest string voltage")) || [])[1], limit: numberIn(said("has to stay under")),
    whose: said("has to stay under").replace(/^[\d,.]+ V, /, ""), low: (/^([\d.]+)/.exec(low) || [])[1],
    most: Number(step(result, "Most modules per string").result), fewest: numberIn(few), fewestLight: light ? Number(light[1]) : numberIn(few),
    cold: colds.includes("fail") ? "fail" : colds.includes("marginal") ? "marginal" : "pass", hot: state("Lowest working voltage"), length: state("String length"),
  };
}
/** The nearest length that works for certain, or null when this inverter has none. */
const goodLength = (r, n) => (r.most < r.fewest ? null : n > r.most ? r.most : n < r.fewest ? r.fewest : null);

const VIEW = [0, 0, 440, 316];
function build(root) {
  const art = group(root, {}), words = group(root, {});
  return ({ inputs, result, reveal }) => {
    clear(art); clear(words);
    const d = draw(art), r = read(result), n = Number(inputs.modules_in_series), mppt = Number(inputs.mppt_min_volts);
    const say = (text, o) => label(words, text, { size: 21, cls: "t-name", ...o });
    const w = 416 / n, gap = Math.min(4, w * 0.12), base = 206, top = 42;
    for (let k = 0; k < n; k++) module(art, { x: 12 + k * w + gap / 2, y: 212, w: w - gap, h: 40, cols: n > 16 ? 1 : 2, rows: 3 });
    // The volts scale: the most the string may reach is a dashed line, and the string climbs to it a module at a time.
    const high = Number(r.high), low = Number(r.low), scale = Math.max(high, r.limit), y = (v) => base - (base - top) * (v / scale);
    d("line", { x1: 12, y1: base, x2: 428, y2: base, style: { stroke: "var(--ink-2)", "stroke-width": 2 } });
    d("line", { x1: 12, y1: y(r.limit), x2: 428, y2: y(r.limit), style: { stroke: "var(--ink)", "stroke-width": 4, "stroke-dasharray": "14 8" } });
    say(`Can't go over ${V(r.limit)}`, { x: 12, y: 24 });
    if (!reveal) {
      say("?", { x: 220, y: 146, size: 64, anchor: "middle", cls: "t-name" });
      say(`${amount(n)}, ${V(inputs.voc_volts)} each`, { x: 12, y: 282 });
      say(`From ${inF(inputs.coldest.ambient_c)} up to ${inF(inputs.hottest.ambient_c)}`, { x: 12, y: 308 });
      return;
    }
    const stairs = (total) => {
      let path = `M12 ${base}`;
      for (let k = 0; k < n; k++) path += ` V${y((total * (k + 1)) / n)} H${12 + (k + 1) * w}`;
      return path;
    };
    d("path", { d: `${stairs(high)} V${base} Z`, style: { fill: "color-mix(in srgb, var(--blue) 18%, transparent)", stroke: "none" } });
    d("path", { d: stairs(high), style: { fill: "none", stroke: r.cold === "fail" ? "var(--fail)" : "var(--blue)", "stroke-width": 5, "stroke-linejoin": "round" } });
    d("path", { d: stairs(low), style: { fill: "none", stroke: r.hot === "fail" ? "var(--fail)" : "var(--amber)", "stroke-width": 5, "stroke-linejoin": "round" } });
    if (r.hot !== "pass") d("line", { x1: 12, y1: y(mppt), x2: 428, y2: y(mppt), style: { stroke: "var(--ink)", "stroke-width": 3, "stroke-dasharray": "4 7" } });
    const row = (at, colour, name, value, end) => {
      d("rect", { x: 12, y: at - 15, width: 16, height: 16, style: { fill: colour, stroke: "var(--ink)", "stroke-width": 1.5 } });
      say(`${name} ${value}`, { x: 36, y: at, cls: "t-val" });
      if (end) say(end, { x: 428, y: at, anchor: "end" });
    };
    row(280, "var(--blue)", "Cold:", V(r.high));
    row(307, "var(--amber)", "Hot:", V(r.low), `Needs ${V(mppt)}`);
  };
}

const HOUSE = "one- or two-family dwelling";

export default {
  steps: ["Guess", "Try it", "Your job"],
  terms: {
    string: "modules wired one after the other, plus to minus, so their volts add up.",
    module: "one solar panel.",
    inverter: "the box that turns the solar's DC into the AC the building uses.",
    Voc: "open-circuit voltage: what one module makes with nothing connected to it. It's the highest number.",
    Vmp: "maximum-power voltage: what one module makes while it's working.",
    MPPT: "the range of volts where the inverter can run the string. Below it, the inverter drops off.",
    "temperature coefficient": "how much the module changes for each degree Celsius. It's a small percent with a minus sign.",
  },
  picture: { view: VIEW, build, describe: (i) => `${amount(i.modules_in_series)} in one string, ${num(i.voc_volts, { digits: 1 })} volts each, where it gets from ${inF(i.coldest.ambient_c)} to ${inF(i.hottest.ambient_c)}. A dashed line marks the most volts allowed.` },
  against(result, inputs) {
    const r = read(result);
    return r.hot === "fail" && r.cold !== "fail" ? `On a hot day the inverter needs at least ${V(inputs.mppt_min_volts)}.` : `The most allowed is ${V(r.limit)}, ${r.whose}.`;
  },

  guess: {
    title: "When does this string hit its peak?",
    say: (i) => [`There are ${num(i.modules_in_series)} [module]s in this [string] on a house roof. Together they can't go over ${V(i.inverter_max_dc_volts)}, or they can wreck the [inverter]. ` +
      `It gets down to ${inF(i.coldest.ambient_c)} there in winter and up to ${inF(i.hottest.ambient_c)} in summer.`],
    ask: "When is the voltage highest?",
    choices: [
      { label: "A hot summer afternoon", right: (result) => Number(read(result).low) > Number(read(result).high) },
      { label: "The coldest morning", right: (result) => Number(read(result).high) > Number(read(result).low) },
      { label: "The same all year", right: (result) => Number(read(result).high) === Number(read(result).low) },
    ],
    right: (result) => `Right. It hits ${V(read(result).high)} on the coldest morning.`,
    wrong: (result) => `It's the coldest morning. It hits ${V(read(result).high)}.`,
    why: (result) => `Cold modules make more volts. Hot ones make less. On a hot afternoon this same string sags to about ${V(read(result).low)}. So you check the coldest morning first.`,
    next: "Next: make it longer",
  },

  turn: {
    title: "How many modules can it take?",
    say: () => ["Every module adds its volts to the string. Tap + to add one, and − to take one off."],
    unit: "module", min: 6, max: 13,
    get: (i) => i.modules_in_series, set: (i, v) => { i.modules_in_series = v; return i; },
    label: () => "modules",
    over(result, i) {
      const r = read(result);
      return [r.cold === "fail" ? `Too many. On the coldest morning they add up to ${V(r.high)}, and that can kill the inverter.`
        : `Too few. On a hot afternoon they sag to ${V(r.low)}. The inverter needs ${V(i.mppt_min_volts)} to keep running.`];
    },
    under: (result) => [`This works, hot and cold. With these modules and this inverter, ${read(result).fewest} to ${read(result).most} in a string are good.`],
    fix(i, result) {
      const n = goodLength(read(result), i.modules_in_series);
      return n ? { label: `Try ${n} modules`, inputs: { ...i, modules_in_series: n }, after: `${n} modules in the string.` } : null;
    },
    next: "Next: your job",
  },

  questions: [
    { id: "on", short: "Array is on", title: "What is the solar on?", few: true,
      where: "The code allows less voltage on a house than on other buildings. A carport or canopy that touches a building counts as a building.",
      options: () => [{ value: "house", label: "A house or a duplex" }, { value: "building", label: "Any other building", note: "Stores, offices, schools, apartments" },
        { value: "ground", label: "The ground", note: "On its own posts, not touching a building" }] },
    { id: "count", short: "In series", title: "How many modules in one string?",
      where: "On the string plan or the one-line, as modules per string. Use the longest [string]. This is for plain strings. If there are optimizers or microinverters under the " +
        "modules, stop here. The maker has its own rules for those.",
      show: { say: "On a one-line it reads like this: ", parts: ["INV-1 · 4 STRINGS OF ", "10"], mark: 1 },
      fields: () => [{ id: "n", label: "Modules in series", min: 1, max: 40, whole: true }] },
    { id: "volts", short: "Module", title: "What are one module's volts?",
      where: "On the label on the back of the [module], or its data sheet. [Voc] is always bigger than [Vmp]. On a data sheet, use the STC numbers.",
      show: { say: "On the label it reads like this: ", parts: ["Pmax 400 W · ", "Voc 49.5 V · Vmp 41.6 V", " · Isc 10.4 A"], mark: 1 },
      fields: () => [{ id: "voc", label: "Voc", unit: "V", min: 20, max: 150 }, { id: "vmp", label: "Vmp", unit: "V", min: 15, max: 140 }],
      check: (v) => (v.vmp >= v.voc ? "Vmp has to be lower than Voc. They may be swapped." : v.vmp < 0.6 * v.voc ? "Those two are too far apart. Read them again." : ""),
      told: (a) => `Voc ${num(a.volts.voc, { digits: 2 })}, Vmp ${num(a.volts.vmp, { digits: 2 })}` },
    { id: "coeff", short: "Per degree", title: "How much do they change with heat?",
      where: "The [temperature coefficient] for each one is on the module's data sheet, not the label. Look the sheet up by model number. If yours are in mV or V instead of %, tap Show everything and put them in there.",
      show: { say: "On the data sheet it reads like this: ", parts: ["Pmax -0.34 %/°C · ", "Voc -0.27 %/°C"], mark: 1 },
      fields: () => [{ id: "voc", label: "Voc", unit: "%", min: 0.1, max: 0.6, note: "Leave off the minus sign" }, { id: "pmax", label: "Pmax", unit: "%", min: 0.1, max: 0.7, note: "The power one" },
        { id: "vmp", label: "Vmp", unit: "%", min: 0.1, max: 0.7, optional: true, note: "Skip it if it isn't listed" }],
      told: (a) => `Voc ${a.coeff.voc}, Pmax ${a.coeff.pmax}${a.coeff.vmp === undefined ? "" : `, Vmp ${a.coeff.vmp}`}` },
    { id: "sysmax", short: "Module limit", title: "What voltage is the module built for?",
      where: "On the module's label, as maximum system voltage. The whole string has to stay under it.",
      show: { say: "On the label it reads like this: ", parts: ["Fuse 20 A · ", "Max system voltage 1000 V"], mark: 1 },
      options: () => [600, 1000, 1500].map((v) => ({ value: v, label: V(v) })) },
    { id: "cold", short: "Coldest", title: "How cold does it get there?",
      where: "Ask the engineer for the site's coldest design temperature. It's the ASHRAE extreme annual mean minimum for the nearest weather station. Don't guess, and don't use an average. " +
        "If yours is between two, pick the colder one.",
      options: () => COLD.map(([f, c]) => ({ value: c, label: f, note: `${c}°C` })) },
    { id: "hot", short: "Hottest", title: "How hot does it get there?",
      where: "Same place: the site's hot design temperature, the ASHRAE 2% number. If yours is between two, pick the hotter one.",
      options: () => HOT.map(([f, c]) => ({ value: c, label: f, note: `${c}°C` })) },
    { id: "inv", short: "Inverter", title: "What volts can the inverter take?",
      where: "On the [inverter]'s nameplate or data sheet, on the DC input side. You need the maximum DC input voltage, and the low end of the [MPPT] range.",
      show: { say: "On the nameplate it reads like this: ", parts: ["MAX DC INPUT 600 V · MPPT 250", " to 550 V"], mark: 0 },
      fields: () => [{ id: "max", label: "Max DC input", unit: "V", min: 100, max: 1500 }, { id: "low", label: "MPPT low end", unit: "V", min: 40, max: 1000 }],
      check: (v) => (v.low >= v.max ? "The MPPT low end has to be under the max DC input. Read them again." : ""),
      told: (a) => `${V(a.inv.max)} max, ${V(a.inv.low)} low end` },
  ],

  run: async (a) => ({
    voc_volts: a.volts.voc, vmp_volts: a.volts.vmp, voc_coeff_pct_per_c: a.coeff.voc, pmax_coeff_pct_per_c: a.coeff.pmax,
    ...(a.coeff.vmp === undefined ? {} : { vmp_coeff_pct_per_c: a.coeff.vmp }), modules_in_series: a.count.n,
    coldest: { ambient_c: a.cold }, hottest: { ambient_c: a.hot }, inverter_max_dc_volts: a.inv.max, mppt_min_volts: a.inv.low,
    mounted_on: a.on === "house" ? HOUSE : a.on === "building" ? "other building" : "ground", module_max_system_volts: a.sysmax,
  }),

  outcome(result, a) {
    const r = read(result), n = a.count.n, better = goodLength(r, n);
    const next = better ? { label: `Try ${amount(better)}`, answers: { count: { n: better } } } : null;
    const range = r.fewest === r.most ? `Only ${num(r.most)} works` : `${num(r.fewest)} to ${num(r.most)} work`;
    if (r.cold === "fail") {
      return { good: false, lead: "Too many modules. Don't plug that in.", next,
        todo: [`On the coldest morning the string hits ${V(r.high)}. ${/inverter/.test(r.whose) ? "That can wreck the inverter." : `It can't go over ${V(r.limit)}, ${r.whose}.`}`,
          better ? `${range} with this module and inverter. Tell your foreman before anyone builds it.`
            : "No length works with this module and inverter. The hot days need more modules than the cold days allow. The engineer has to pick different gear."] };
    }
    if (r.hot === "fail") {
      return { good: false, lead: "Too few modules for hot days.", next,
        todo: [`On a hot afternoon the string sags to ${V(r.low)}. The inverter needs ${V(a.inv.low)}, so it can drop off right when the sun is best. It isn't dangerous. It just won't make the power.`,
          better ? `${range} with this module and inverter.` : "No length works for certain with this module and inverter. The engineer has to pick different gear."] };
    }
    if (r.cold === "marginal") {
      return { good: false, lead: "This one needs the engineer.", next: null, todo: ["It's over 1,000 V, and the code on this job has extra rules for that. The engineer has to sign off on the design."] };
    }
    if (r.hot === "marginal" || r.length === "marginal") {
      return { good: false, lead: "It's too close to call on hot days.", next,
        todo: ["The cold morning is fine. On a hot afternoon it might drop under what the inverter needs. The Vmp [temperature coefficient] settles it. Ask the module maker for it, then change that answer."] };
    }
    return { good: true, lead: `${amount(n)[0].toUpperCase()}${amount(n).slice(1)} in a string works, hot and cold.`,
      todo: [`${range} with this module and inverter. Count again after they're wired. One extra module can put it over.`,
        ...(Number(r.high) > 1000 ? ["It's over 1,000 V. If your job is still on the 2017 code, that takes extra rules, so ask the engineer."] : [])] };
  },

  counted: (a) => [
    `It counts the modules as 35°C hotter than the air on a hot day, which is right for modules close to a roof. Up on an open rack they run cooler.${a.coeff.vmp === undefined ? " You had no Vmp number, so it leaned to the safe side." : ""}`,
    "It counts plain strings, with every module the same. It didn't look at the top of the inverter's MPPT range. Going over that wastes some power on cold days, but it isn't a danger.",
  ],

  more: [
    { text: "Every other string, if it's a different length or a different module." },
    { text: "The wire and the fuse for this string.", href: "card.html?card=Solar%202", link: "PV circuit, card Solar 2" },
    { text: "Where the solar ties in to the building.", href: "card.html?card=Solar%203", link: "Solar on the bus, card Solar 3" },
    { text: "The rapid shutdown gear. It has a voltage limit of its own." },
  ],

  // A made-up job, for someone with none in front of them. tests/test_walks.py answers it from what is found.
  practice: {
    say: "A store roof with longer strings than the last one.",
    found: {
      on: "A grocery store.",
      count: "The one-line says INV-1, 4 STRINGS OF 16.",
      volts: "The label says Voc 49.5 V, Vmp 41.6 V.",
      coeff: "The data sheet says Pmax -0.34 %/°C and Voc -0.27 %/°C.",
      sysmax: "The label says max system voltage 1000 V.",
      cold: "The engineer's coldest design temperature is -11°F.",
      hot: "The engineer's hot design temperature is 95°F.",
      inv: "The nameplate says MAX DC INPUT 1000 V, MPPT 500 to 800 V.",
    },
    answers: { on: "building", count: { n: 16 }, volts: { voc: 49.5, vmp: 41.6 }, coeff: { voc: 0.27, pmax: 0.34 }, sysmax: 1000, cold: -24, hot: 35, inv: { max: 1000, low: 500 } },
  },
};
