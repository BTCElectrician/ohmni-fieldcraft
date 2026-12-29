// The walk-through for card 07, motor branch circuit. Words and pixels only: every figure named here is an input
// or is read from the motor-circuit tool's own result (tests/test_walks.py runs each step and choice).

import { svg, group, clear, label, num, stateShape } from "../kit/stage.js";
import { motorBody, breakerFace, draw, ink } from "../kit/thumb.js";

// Nameplate amps that make sense for each horsepower, at 200, 208, 230, 460 and 575 V: [least, most]. They only
// pick which horsepowers to offer for the amps somebody read, so a wrong line of the plate shows up early; they size
// nothing. The tool makes its own check of the same thing, and has the last word.
const COLUMNS = [200, 208, 230, 460, 575];
const AMPS = {
  0.5: [[1.3, 3.7], [1.2, 3.6], [1.1, 3.3], [0.6, 1.6], [0.5, 1.3]],
  0.75: [[1.9, 5.5], [1.8, 5.2], [1.6, 4.8], [0.8, 2.4], [0.7, 1.9]],
  1: [[2.4, 7.2], [2.3, 6.9], [2.1, 6.3], [1.1, 3.1], [0.9, 2.5]],
  1.5: [[3.5, 10.3], [3.3, 9.9], [3, 9], [1.5, 4.5], [1.2, 3.6]],
  2: [[4.4, 11.7], [4.2, 11.2], [3.8, 10.2], [1.9, 5.1], [1.5, 4]],
  3: [[6.5, 16.5], [6.3, 15.9], [5.7, 14.4], [2.9, 7.2], [2.3, 5.8]],
  5: [[10.8, 26.2], [10.4, 25], [9.4, 22.8], [4.7, 11.4], [3.8, 9.1]],
  7.5: [[16.2, 37.9], [15.6, 36.3], [14.1, 33], [7.1, 16.5], [5.7, 13.5]],
  10: [[21.6, 48.3], [20.8, 46.2], [18.8, 42], [9.4, 21], [7.5, 16.5]],
  15: [[32.4, 72.4], [31.1, 69.3], [28.1, 63], [14.1, 31.5], [11.3, 25.5]],
  20: [[43.1, 93.1], [41.5, 89.1], [37.5, 81], [18.8, 40.5], [15, 33]],
  25: [[53.9, 117.3], [51.8, 112.2], [46.9, 102], [23.5, 51], [18.8, 40.5]],
  30: [[64.7, 138], [62.2, 132], [56.2, 120], [28.1, 60], [22.5, 48]],
  40: [[86.2, 180], [82.9, 171], [75, 156], [37.5, 78], [30, 61.5]],
  50: [[107.7, 225], [103.6, 214.5], [93.7, 195], [46.9, 97.5], [37.5, 78]],
  60: [[129.3, 265.5], [124.3, 253.5], [112.4, 231], [56.2, 115.5], [45, 93]],
  75: [[161.6, 331.5], [155.4, 316.5], [140.5, 288], [70.3, 144], [56.2, 115.5]],
  100: [[215.4, 427.5], [207.1, 409.5], [187.3, 372], [93.7, 186], [75, 148.5]],
  125: [[269.2, 538.5], [258.9, 514.5], [234.1, 468], [117.1, 234], [93.7, 187.5]],
  150: [[323.1, 621], [310.7, 594], [281, 540], [140.5, 270], [112.4, 216]],
  200: [[430.8, 828], [414.2, 792], [374.6, 720], [187.3, 360], [149.9, 288]],
  250: [null, null, null, [234.1, 453], [187.3, 363]],
  300: [null, null, null, [281, 541.5], [224.8, 433.5]],
  350: [null, null, null, [327.8, 621], [262.2, 504]],
  400: [null, null, null, [374.6, 715.5], [299.7, 573]],
  450: [null, null, null, [421.4, 772.5], [337.1, 618]],
  500: [null, null, null, [468.2, 885], [374.6, 708]],
};
const HP = { 0.5: "1/2", 0.75: "3/4", 1.5: "1-1/2", 7.5: "7-1/2" };
const horse = (hp) => HP[hp] || String(hp);
const range = (hp, volts) => AMPS[hp][COLUMNS.indexOf(volts)] || null;
const ORDER = Object.keys(AMPS).map(Number).sort((a, b) => a - b);
const fitting = (a) => ORDER.filter((hp) => { const r = range(hp, a.volts); return r && a.amps && a.amps.fla >= r[0] && a.amps.fla <= r[1]; });
const ends = (volts) => { const all = ORDER.map((hp) => range(hp, volts)).filter(Boolean); return { min: Math.min(...all.map((r) => r[0])), max: Math.max(...all.map((r) => r[1])) }; };
const NONE = "none", UNSURE = "unsure";

// ---------- reading the tool's answer ----------

const line = (result, key) => String((result.answer || {})[key] ?? "");
const lead = (text) => (/^([\d.,]+) A/.exec(text) || [])[1] || "";
const plain = (text) => Number(String(text).replace(/,/g, ""));
const breakerMax = (result) => num(plain(lead(line(result, "breaker"))));
const fuseMax = (result) => num(plain(lead(line(result, "fuse"))));
const tableAmps = (result) => lead(line(result, "full-load current"));
// "#8 Cu at 75C (...)" or "2 sets of 500 kcmil Cu at 75C (...)".
const wireParts = (result) => /^(?:(\d+) sets of )?(\S+(?: kcmil)?) (Cu|Al) at/.exec(line(result, "branch wire")) || [];
function wire(result) {
  const [, sets, size, metal] = wireParts(result);
  return `${sets ? `${sets} sets of ` : ""}${size} ${metal === "Al" ? "aluminum" : "copper"}`;
}
// Which current an answer came from: the code book's table, the nameplate, or the two being the same.
function source(result, key, plate) {
  const text = line(result, key);
  if (/the same/.test(text)) return "both";
  if (/the smaller of/.test(text)) return plain(tableAmps(result)) === Number(plate) ? "both" : plain(lead(text)) === Number(plate) ? "plate" : "table";
  return /nameplate/.test(text) ? "plate" : "table";
}
const breakerCheck = (result) => (result.checks || []).find((c) => /breaker/.test(c.name)) || null;
const disconnect = (result) => (/so ([\d.,]+) A is the better job/.exec(line(result, "disconnect")) || /at least ([\d.,]+) A/.exec(line(result, "disconnect")) || [])[1];
const trip = (result) => (/at or under ([\d.,]+) A/.exec(line(result, "overload")) || [])[1];

// ---------- the picture: the breaker, the wire and the motor, and which amps sized which part ----------

const SIZES = ["14", "12", "10", "8", "6", "4", "3", "2", "1", "1/0", "2/0", "3/0", "4/0", "250", "300", "350", "400", "500", "600"];
const VIEW = [0, 0, 440, 300];
function build(root) {
  const art = group(root, {}), words = group(root, {});
  return ({ inputs, result, reveal }) => {
    clear(art); clear(words);
    const d = draw(art);
    const say = (text, o) => label(words, text, { size: 21, cls: "t-val", ...o });
    const [, sets, size, metal] = wireParts(result);
    const at = SIZES.indexOf(String(size || "").replace(/^#| kcmil$/g, ""));
    const thick = reveal && at >= 0 ? 4 + at * 0.8 : 6;
    const path = "M92 104 L252 104 L252 66 L312 66 L312 82";
    art.append(svg("path", { d: path, style: { fill: "none", stroke: "var(--ink)", "stroke-width": thick + 5, "stroke-linejoin": "round" } }),
      svg("path", { d: path, style: { fill: "none", stroke: reveal ? (metal === "Al" ? "var(--alum)" : "var(--copper)") : "var(--grid-2)", "stroke-width": thick, "stroke-linejoin": "round" } }));
    breakerFace(art, { x: 26, y: 50, w: 68, h: 104 });
    d("rect", { x: 142, y: 62, width: 58, height: 84, rx: 3, style: ink(3, "#e3eaf3") });
    d("circle", { cx: 171, cy: 104, r: 16, style: ink(3, "#fff") });
    d("line", { x1: 171, y1: 104, x2: 171, y2: 91, style: { stroke: "var(--ink)", "stroke-width": 4, "stroke-linecap": "round" } });
    motorBody(art, { x: 326, y: 128, s: 0.8 });
    const given = inputs.breaker_amps;
    say(given ? `${num(given)} A` : "Breaker", { x: 24, y: 30, cls: "t-name" });
    say(`${horse(inputs.hp)} hp, ${inputs.volts} V, ${num(inputs.nameplate_fla, { digits: 1 })} A`, { x: 428, y: 30, anchor: "end", cls: "t-name" });
    if (!reveal) return;
    const check = breakerCheck(result);
    if (check && check.state !== "pass") stateShape(art, check.state, { x: 96, y: 150, size: 32 });
    say(`${breakerMax(result)} A max`, { x: 24, y: 212 });
    say(`${sets ? `${sets} × ` : ""}${size} ${metal}`, { x: 428, y: 212, anchor: "end" });
    // The two currents on one scale, and what each one sized.
    const table = plain(tableAmps(result)), plate = Number(inputs.nameplate_fla), top = Math.max(table, plate);
    const from = { wire: source(result, "wire and disconnect from", plate), breaker: source(result, "breaker and fuses from", plate) };
    const uses = (who) => ["wire", "breaker"].filter((k) => from[k] === who || (from[k] === "both" && who === "table"));
    const tableSizes = uses("table"), plateSizes = [...uses("plate"), "overload"];
    const rows = [[226, table, "var(--blue)", `Table ${tableAmps(result)} A: ${tableSizes.join(", ") || "not used"}`],
      [262, plate, "var(--copper)", `Plate ${num(plate, { digits: 1 })} A: ${plateSizes.length > 2 ? "all of it" : plateSizes.join(", ")}`]];
    for (const [y, value, colour, text] of rows) {
      d("rect", { x: 14, y, width: Math.max(4, 104 * (value / top)), height: 22, style: { fill: colour, stroke: "var(--ink)", "stroke-width": 1.6 } });
      say(text, { x: 128, y: y + 18, max: 306 });
    }
  };
}

const kind = (a) => (a.slow === UNSURE ? {} : { low_speed_or_high_torque: a.slow });
const sized = (result, inputs) => {
  const plate = num(inputs.nameplate_fla, { digits: 1 });
  const from = source(result, "wire and disconnect from", inputs.nameplate_fla);
  return from === "plate" ? `The wire is sized from the [nameplate], ${plate} A. That's more than the code book's [motor table], ${tableAmps(result)} A.`
    : from === "both" ? `The [nameplate] and the code book's [motor table] both say ${plate} A.`
    : `The wire is sized from the code book's [motor table], ${tableAmps(result)} A. The [nameplate] says ${plate} A.`;
};
const rest = (result, inputs) => [
  `Set the [overload] by the [nameplate], ${num(inputs.nameplate_fla, { digits: 1 })} A, and the starter maker's chart. It must trip at or under ${trip(result)} A. That's a ceiling, not the number to dial in.`,
  `The [disconnect] has to be rated for ${horse(inputs.hp)} hp or more, and at least ${disconnect(result)} A.`];

export default {
  steps: ["Guess", "Try it", "Your job"],
  terms: {
    nameplate: "the metal tag on the motor. It lists what this one motor pulls at full load, as FLA or AMPS.",
    "motor table": "the code book's list of amps for every motor size, NEC Table 430.250. It covers any brand you might swap in.",
    overload: "the part in the starter that trips when the motor pulls too much for too long. It keeps the motor and the wire from cooking.",
    disconnect: "the switch by the motor that kills it so you can work on it.",
    short: "a hot touching another hot or metal. Thousands of amps, all at once.",
    "service factor": "how far past its horsepower the motor can be pushed. It's on the nameplate as SF.",
    lugs: "the screws or clamps the wire lands in.",
  },
  picture: { view: VIEW, build, describe: (i) => `A breaker${i.breaker_amps ? ` rated ${num(i.breaker_amps)} amps` : ""}, a starter and the wire to a ${horse(i.hp)} horsepower motor. Its nameplate says ${i.volts} volts and ${num(i.nameplate_fla, { digits: 1 })} amps.` },
  against: (result, inputs) => `${inputs.breaker_amps ? `Breaker: yours is ${num(inputs.breaker_amps)} A. The most is ${breakerMax(result)} A.` : `The most breaker is ${breakerMax(result)} A.`}`,

  guess: {
    title: "Which amps size the wire?",
    say: (i) => [`You're wiring a ${horse(i.hp)} hp motor at ${i.volts} V. Its [nameplate] says ${i.nameplate_fla} A.`,
      `The code book has its own [motor table], with amps for every ${horse(i.hp)} hp motor.`],
    ask: "Which one do you size the wire from?",
    choices: [
      { label: "The nameplate on the motor", right: (result, i) => source(result, "wire and disconnect from", i.nameplate_fla) === "plate" },
      { label: "The code book's table", right: (result, i) => source(result, "wire and disconnect from", i.nameplate_fla) === "table" },
    ],
    right: (result) => `Right. The table says ${tableAmps(result)} A, and that sizes the wire.`,
    wrong: (result) => `It's the table. It says ${tableAmps(result)} A, and that sizes the wire.`,
    why: (result) => `This motor will get swapped one day, and the table covers the next one. The nameplate sets the [overload], which guards this one motor. And the breaker can go up to ${breakerMax(result)} A.`,
    next: "Next: try a breaker",
  },

  turn: {
    title: "Now change the breaker",
    say: () => ["The breaker looks huge for that wire. Tap − and + to try other sizes. The wire stays the same."],
    unit: "step", less: "Smaller breaker", more: "Bigger breaker",
    values: [25, 30, 40, 50, 60, 70, 80, 90, 100, 110, 125],
    get: (i) => i.breaker_amps ?? 80,   // the practice job names no breaker: it starts at the most the answer allows
    set: (i, v) => { i.breaker_amps = v; return i; },
    label: () => "A breaker",
    over: (result, i) => [i.breaker_amps < i.nameplate_fla ? "Too small. The motor pulls more than that just running, so it trips."
      : "Too big, even if the motor is hard to start. It might not clear a [short] fast enough."],
    under: (result, i) => {
      const most = plain(breakerMax(result)), now = i.breaker_amps ?? most;
      if (now > most) return [`Only allowed when the motor won't start on ${breakerMax(result)} A. You have to try that first.`];
      if (now === most) return ["This is the most to start with. The breaker is only there for a [short]. The [overload] in the starter protects the motor and the wire, so the breaker can be this big."];
      return [`Allowed. But a motor pulls several times its running amps as it starts, so a small breaker can trip. You can go up to ${breakerMax(result)} A.`];
    },
    fix: (i, result) => ({ label: `Go to ${breakerMax(result)} A`, inputs: { ...i, breaker_amps: plain(breakerMax(result)) }, after: `Same motor, same wire, ${breakerMax(result)} A breaker.` }),
    next: "Next: your job",
  },

  questions: [
    { id: "kind", short: "Motor", title: "What kind of motor is it?", few: true,
      where: "Read the [nameplate] and look at what starts it. Stop here if it's single-phase or two-speed, on a drive (VFD), on a hoist or crane, on a wye-delta starter, or inside an air conditioner or chiller. This card can't size those.",
      options: () => [{ value: "squirrel cage", label: "Ordinary three-phase", note: "One speed, on a starter. Standard or premium efficiency", told: "Three-phase" },
        { value: "wound rotor", label: "Wound rotor", note: "Has slip rings and brushes. Rare", told: "Wound rotor" }] },
    { id: "volts", short: "Voltage", title: "What voltage does it run on?", few: true,
      where: "Go by the panel that feeds it. The [nameplate] often lists two or three voltages. Pick the one you're using.",
      options: () => [{ value: 208, label: "208 V", note: "Plate says 208, or 208-230" }, { value: 460, label: "480 V", note: "Plate says 460" },
        { value: 230, label: "240 V", note: "Plate says 230" }, { value: 200, label: "208 V, 200 V motor", note: "Plate says 200" }, { value: 575, label: "600 V", note: "Plate says 575" }] },
    { id: "amps", short: "Amps", title: "What amps are on the nameplate?",
      where: "Look for FLA, AMPS or A on the [nameplate]. They're listed in the same order as the volts, so take the one for your voltage.",
      show: { say: "At 208 V you'd read this one: ", parts: ["V 208-230/460 · A ", "28", "-26/13"], mark: 1 },
      fields: (a) => [{ id: "fla", label: "Full-load amps", unit: "A", ...ends(a.volts) }] },
    { id: "hp", short: "Horsepower", title: "How many horsepower?",
      where: "It's on the [nameplate] as HP. Only the sizes that fit your amps are here. If yours isn't one, the amps or the voltage is off, so go back and read them again. " +
        "If the plate shows two, like 10/5, stop here. That's a two-speed motor.",
      show: { say: "On a nameplate it reads like this: ", parts: ["HP 10", " · RPM 1750 · V 208-230/460"], mark: 0 },
      options: (a) => fitting(a).map((hp) => ({ value: hp, label: horse(hp), told: `${horse(hp)} hp` })) },
    { id: "slow", short: "Slow motor", title: "Is it slow, or high torque?", few: true,
      where: "Read RPM on the [nameplate]. Most say about 1750 or 3500. High torque would be on the plate or in the motor schedule.",
      options: () => [{ value: "no", label: "No", note: "1,200 rpm or faster, and nothing says high torque" },
        { value: "yes", label: "Yes", note: "Under 1,200 rpm, like 1175 or 875, or built for high torque" }, { value: UNSURE, label: "I'm not sure", note: "Counted on the safe side", told: "Not sure" }] },
    { id: "sf", short: "SF on plate", title: "What is the service factor?",
      where: "The [service factor] is on the [nameplate] as SF. It only changes where the [overload] trips.",
      show: { say: "On a nameplate it reads like this: ", parts: ["HP 10 · RPM 1750 · ", "SF 1.15"], mark: 1 }, few: true,
      options: () => [{ value: 1.15, label: "1.15" }, { value: 1.25, label: "1.25" }, { value: 1, label: "1.0" }, { value: NONE, label: "It doesn't say", note: "Counted as 1.0, the safe side", told: "Not shown" }] },
    { id: "metal", short: "Metal", title: "Copper or aluminum wire?", few: true,
      where: "The spec or the print says which one the job uses. Most motor circuits are copper.",
      options: () => [{ value: "cu", label: "Copper" }, { value: "al", label: "Aluminum" }] },
    { id: "lugs", short: "Lugs", title: "What are the lugs rated for?", few: true,
      where: "Check every place this wire lands: the breaker, the starter and the [disconnect]. The label by the [lugs] gives a wire temperature.",
      options: () => [{ value: "75", label: "All say 75°C", note: "60/75 counts too" }, { value: "60", label: "One says 60°C only" }, { value: UNSURE, label: "I can't tell", note: "Counted as 60°C, the safe side", told: "Not sure" }] },
    { id: "breaker", short: "Breaker", title: "Do you have a breaker already?",
      where: "The number on the handle, or in the panel schedule. This is for a regular breaker. Fuses have their own limit, and you'll get that with the answer.",
      fields: () => [{ id: "size", label: "Your breaker", unit: "A", min: 15, max: 2000, whole: true }],
      options: () => [{ value: NONE, label: "No. Size it for me", told: "Size it for me" }] },
  ],

  async run(a) {
    return {
      hp: a.hp, volts: a.volts, phase: 3, motor_type: a.kind, nameplate_fla: a.amps.fla,
      ...(a.sf === NONE ? {} : { service_factor: a.sf }), ...kind(a),
      ...(a.lugs === "75" ? { terminals_marked_75c: "yes" } : a.lugs === "60" ? { terminals_marked_60c_only: "yes" } : {}),
      material: a.metal, ...(a.breaker === NONE ? {} : { breaker_amps: a.breaker.size }),
    };
  },

  refused: (needs) => (/times the table current|more than it takes in/.test(needs.join(" "))
    ? "Those amps don't fit that horsepower and voltage. Read the nameplate again, for the voltage you're using. If it's a slow motor, change that answer." : ""),

  outcome(result, a, inputs) {
    const max = breakerMax(result), size = wire(result), check = breakerCheck(result);
    const fuses = `Using fuses? Dual-element (time-delay) ones go up to ${fuseMax(result)} A.`;
    const go = { label: `Use ${max} A`, answers: { breaker: { size: plain(max) } } };
    if (!check) return { good: true, lead: `Pull ${size}, on a breaker of ${max} A or less.`, todo: [sized(result, inputs), ...rest(result, inputs), fuses] };
    const yours = `Your ${num(a.breaker.size)} A breaker`;
    if (check.state === "pass") {
      return { good: true, lead: `${yours} works. Pull ${size}.`,
        todo: [...(a.breaker.size < plain(max) ? [`If it trips when the motor starts, you can go up to ${max} A.`] : []), sized(result, inputs), ...rest(result, inputs)] };
    }
    const pull = `The wire is ${size} either way.${plain(max) < 15 ? ` If you can't get a breaker that small, use fuses. Dual-element (time-delay) ones go up to ${fuseMax(result)} A.` : ""}`;
    if (/Say whether/.test(check.detail)) {
      return { good: false, lead: "It depends on the motor's speed.", next: go,
        todo: [`Read the RPM on the [nameplate], and ask if it's built for high torque. Then change that answer. ${/^8/.test(max) ? "An" : "A"} ${max} A breaker works either way.`, pull] };
    }
    if (check.state === "marginal") {
      return { good: false, lead: `${yours} is bigger than you can start with.`, next: go,
        todo: [`Start with ${max} A or less. The code only lets you go bigger if the motor won't start on that. Ask your foreman before you do.`, pull] };
    }
    return /will not carry/.test(check.detail)
      ? { good: false, lead: `${yours} is too small.`, next: go, todo: [`The motor pulls more than that just running. You can go up to ${max} A.`, pull] }
      : { good: false, lead: `${yours} is too big.`, next: go, todo: [`It might not clear a [short] fast enough. The most to start with is ${max} A.`, pull] };
  },

  counted: (a, result) => [
    `Figured for one motor on its own circuit, running steady. The wire is good for air up to 86°F and no more than three hots in the pipe. Hotter or fuller, and it may have to be bigger.`,
    [a.lugs === UNSURE ? "Not sure about the lugs, so the wire is sized for 60°C. If they all say 75°C, it might be smaller." : "",
      a.slow === UNSURE ? `Not sure about the speed, so the breaker comes from the smaller of the table and the nameplate, ${lead(line(result, "breaker and fuses from"))} A.` : "",
      a.sf === NONE || a.sf === 1 ? "If the plate shows a RISE of 40°C or less, the overload may trip a little higher. AMB 40°C is something else." : ""].filter(Boolean).join(" ")].filter(Boolean),

  more: [
    { text: "The starter's own label. If it calls for a smaller breaker or fuse, the label wins." },
    { text: "Heat, or other wires in the same pipe.", href: "card.html?card=08", link: "Wire derating, card 08" },
    { text: "How far the voltage dips when it starts.", href: "card.html?card=05", link: "Motor start voltage dip, card 05" },
    { text: "Your code book and your inspector have the last word." },
  ],

  // A made-up job, for someone with none in front of them. tests/test_walks.py answers it from what is found.
  practice: {
    say: "A new 25 hp pump needs its own circuit.",
    found: {
      kind: "An ordinary three-phase motor, one speed, on a plain starter.",
      volts: "The panel that feeds it is 480Y/277.",
      amps: "The nameplate says V 230/460, A 64/32.",
      hp: "The nameplate says HP 25.",
      slow: "The nameplate says RPM 1765. Nothing about high torque.",
      sf: "The nameplate says SF 1.15.",
      metal: "The spec says copper.",
      lugs: "The breaker, the starter and the disconnect all say 75°C.",
      breaker: "The space in the panel is empty.",
    },
    answers: { kind: "squirrel cage", volts: 460, amps: { fla: 32 }, hp: 25, slow: "no", sf: 1.15, metal: "cu", lugs: "75", breaker: "none" },
  },
};
