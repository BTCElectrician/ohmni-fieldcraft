// The walk-through for card 08, wire derating. Words and pixels only: every figure named here is an input or is
// read from the wire-derating tool's own result (tests/test_walks.py runs each step and choice).

import { svg, group, clear, label, num, step, stateShape, worst } from "../kit/stage.js";
import { draw, ink } from "../kit/thumb.js";

// The air choices, written as a thermometer reads them, with the Celsius figure the calculator is given.
const AIR = [[30, 86], [35, 95], [40, 104], [45, 113], [50, 122], [55, 131], [60, 140]];
const SMALL = ["14", "12", "10", "8", "6", "4", "3", "2", "1"];
const SIZES = [...SMALL, "1/0", "2/0", "3/0", "4/0", "250", "300", "350", "400", "500", "600", "700", "750", "800", "900", "1000"];
const LEAST = { cu: "14", al: "12" };   // the smallest of each metal in the code book's table
const NONE = "none", UNSURE = "unsure";

const sizeWords = (size) => (SMALL.includes(String(size)) ? `#${size}` : String(size).includes("/") ? String(size) : `${size} kcmil`);
const metalWords = (m) => (m === "al" ? "aluminum" : "copper");
const withA = (n) => `${/^8|^1[18]$/.test(n) ? "an" : "a"} ${n}`;
const airWords = (c) => { const at = AIR.find(([have]) => have === Number(c)); return at ? `${at[1]}°F` : `${c}°C`; };

// ---------- reading the tool's answer ----------

const line = (result, key) => String((result.answer || {})[key] ?? "");
const amps = (text) => (/([\d.,]+) A\b/.exec(String(text)) || [])[1] || "";
const plain = (text) => Number(String(text).replace(/,/g, ""));
const tidy = (text) => String(text).replace(/\.0$/, "");
const good = (result) => tidy(amps(line(result, "usable ampacity")));
const book = (result) => tidy(amps(step(result, "Start from the insulation column").result));
const after = (result) => tidy(amps(step(result, "Derated ampacity").result));
const lug = (result) => tidy(amps(line(result, "terminal limit")));
const device = (result) => (/ (?:on|the) (?:an? )?([\d.,]+) A device/.exec(line(result, "the load")) || [])[1] || "";
const most = (result) => (/^([\d.,]+) A/.exec(line(result, "largest device")) || [])[1] || "";
const smallest = (result) => (/^#?(\S+)/.exec(line(result, "smallest wire for the load")) || [])[1] || "";
const failed = (result, name) => (result.checks || []).some((c) => c.state === "fail" && c.name.includes(name));
const stateOf = (result) => worst((result.checks || []).map((c) => c.state)) || "none";
const load = (i) => Number(i.continuous_amps) + Number(i.noncontinuous_amps);

// ---------- the picture: the wires in the pipe, the hot air, the load, and what is left of the wire's rating ----------

// Where to put n round wires in a round pipe: the n nearest spots of a honeycomb, moved to the middle.
function packed(n) {
  const spots = [];
  for (let row = -5; row <= 5; row++) for (let col = -5; col <= 5; col++) spots.push([col + (row % 2 ? 0.5 : 0), row * 0.866]);
  const cx = n % 3 === 0 && n < 7 ? 0.5 : 0.001, cy = n % 3 === 0 && n < 7 ? 0.289 : 0.002;
  const near = spots.sort((a, b) => Math.hypot(a[0] - cx, a[1] - cy) - Math.hypot(b[0] - cx, b[1] - cy)).slice(0, n);
  const mid = [0, 1].map((k) => near.reduce((sum, p) => sum + p[k], 0) / n);
  const out = near.map((p) => [p[0] - mid[0], p[1] - mid[1]]);
  return { spots: out, reach: Math.max(...out.map((p) => Math.hypot(...p))) + 0.5 };
}

const VIEW = [0, 0, 440, 290];
function build(root) {
  const art = group(root, {}), words = group(root, {});
  return ({ inputs, result, reveal }) => {
    clear(art); clear(words);
    const d = draw(art);
    const say = (text, o) => label(words, text, { size: 21, cls: "t-val", ...o });
    const core = inputs.material === "al" ? "var(--alum)" : "var(--copper)";
    // The pipe on its way to the load, with its end turned to you.
    d("rect", { x: 90, y: 74, width: 250, height: 24, style: ink(2.4, "#c9d3df") });
    d("rect", { x: 332, y: 44, width: 98, height: 84, rx: 4, style: ink(3, "#e3eaf3") });
    d("circle", { cx: 86, cy: 84, r: 76, style: ink(3, "#c9d3df") });
    d("circle", { cx: 86, cy: 84, r: 67, style: ink(2, "#fff") });
    const n = Math.max(1, Number(inputs.ccc)), { spots, reach } = packed(n);
    const pitch = Math.min(48, 63 / reach);
    for (const [x, y] of spots) {
      d("circle", { cx: 86 + x * pitch, cy: 84 + y * pitch, r: pitch * 0.46, style: ink(1.4, "var(--ink)") });
      d("circle", { cx: 86 + x * pitch, cy: 84 + y * pitch, r: pitch * 0.27, style: { fill: core } });
    }
    say(n === 1 ? "1 wire" : `${n} wires`, { x: 86, y: 184, anchor: "middle", cls: "t-name" });
    // The thermometer in that air. The sun is there when the run is on a roof.
    const heat = Math.min(1, Math.max(0.15, (Number(inputs.ambient_c) - 10) / 55));
    d("path", { d: "M196 52 V18 a8 8 0 0 1 16 0 V52 a14 14 0 1 1 -16 0 Z", style: ink(2.4, "#fff") });
    d("line", { x1: 204, y1: 62, x2: 204, y2: 56 - 38 * heat, style: { stroke: "var(--amber)", "stroke-width": 8, "stroke-linecap": "round" } });
    d("circle", { cx: 204, cy: 63, r: 9, style: { fill: "var(--amber)" } });
    say(airWords(inputs.ambient_c), { x: 228, y: 48, max: 96 });
    if (inputs.rooftop_in_sun === "yes") {
      for (let k = 0; k < 8; k++) d("line", { x1: 308, y1: 6, x2: 308, y2: 38, transform: `rotate(${k * 22.5} 308 22)`, style: { stroke: "var(--amber)", "stroke-width": 3 } });
      d("circle", { cx: 308, cy: 22, r: 10, style: ink(1.6, "var(--amber)") });
    }
    say("Load", { x: 381, y: 80, anchor: "middle", cls: "t-name" });
    say(`${num(load(inputs), { digits: 1 })} A`, { x: 381, y: 108, anchor: "middle", max: 88 });
    say(`${sizeWords(inputs.size)} ${inputs.material === "al" ? "Al" : "Cu"}`, { x: 176, y: 124, max: 150 });
    say(inputs.insulation, { x: 176, y: 149, max: 150 });
    if (!reveal) return;
    // The whole bar is where the wire starts; the solid part is what the heat, the other wires and the lugs leave it.
    const state = stateOf(result), start = plain(book(result)), left = plain(good(result)), need = load(inputs);
    const scale = 410 / (Math.max(start, need) * 1.04), at = 14 + need * scale;
    const fill = { pass: "var(--pass)", fail: "var(--fail)", marginal: "var(--hold)" }[state] || "var(--blue)";
    d("rect", { x: 14, y: 216, width: start * scale, height: 26, style: { fill: "#fff", stroke: "var(--ink)", "stroke-width": 2, "stroke-dasharray": "5 4" } });
    d("rect", { x: 14, y: 216, width: left * scale, height: 26, style: { fill, stroke: "var(--ink)", "stroke-width": 2 } });
    d("line", { x1: at, y1: 208, x2: at, y2: 250, style: { stroke: "var(--ink)", "stroke-width": 5 } });
    stateShape(art, state, { x: 416, y: 178, size: 28 });
    say(`Starts at ${book(result)} A`, { x: 394, y: 186, anchor: "end" });
    say(`${good(result)} A left`, { x: 14, y: 274 });
    say(`Load ${num(need, { digits: 1 })} A`, { x: 428, y: 274, anchor: "end" });
  };
}

const PLACES = {
  dry: { rooftop_in_sun: "no", wet_location: "no" },
  wet: { rooftop_in_sun: "no", wet_location: "yes" },
  roof: { rooftop_in_sun: "yes", height_above_roof_in: 0, wet_location: "yes" },
  raised: { rooftop_in_sun: "yes", height_above_roof_in: 1, wet_location: "yes" },
};

export default {
  steps: ["Guess", "Try it", "Your job"],
  terms: {
    hots: "the wires that carry the power. A ground doesn't count here, and a neutral sometimes does.",
    lugs: "the screws or clamps the wire lands in. Each one has a temperature it can take.",
    jacket: "the plastic around the wire. The letters printed on it say how hot it can get.",
    nipple: "a piece of pipe 24 inches or shorter between two boxes.",
    neutral: "the white or gray wire that carries current back.",
    parallel: "two or more wires sharing one hot's load. The engineer lays those out.",
  },
  picture: { view: VIEW, build, describe: (i) => `The end of a pipe with ${i.ccc} current-carrying wires in it, ${sizeWords(i.size)} ${metalWords(i.material)} ${i.insulation}. The air is ${airWords(i.ambient_c)} and the load is ${num(load(i), { digits: 1 })} amps.` },
  against: (result, inputs) => `That's what each wire can carry here. The load is ${num(load(inputs), { digits: 1 })} A.`,

  guess: {
    title: "Can this wire take it here?",
    say: (i) => [`You have ${i.ccc} [hots] in one pipe, all ${sizeWords(i.size)} ${metalWords(i.material)} ${i.insulation}. Each one carries ${load(i)} A.`,
      `The pipe runs through a ${airWords(i.ambient_c)} mechanical room. Heat and a crowded pipe both cut what a wire can carry.`],
    ask: `Can each wire carry its load here?`,
    yes: "Yes, it can", no: "No, too hot and crowded",
    right: (result) => `Right. It can still carry ${good(result)} A.`,
    wrong: (result) => `It can. It still has ${good(result)} A left.`,
    why: (result, i) => `The ${i.insulation} [jacket] can take a lot of heat, so this wire starts at ${book(result)} A. The hot room and the crowded pipe take it down to ${after(result)} A. ` +
      `That's still more than ${load(i)} A, but not by much.`,
    next: "Next: add wires",
  },

  turn: {
    title: "Now add wires to the pipe",
    say: () => ["Same room, same load. Each wire makes heat, and in a full pipe it can't get away. Tap + and watch what's left."],
    unit: "wire", less: "One wire fewer", more: "One wire more",
    values: [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12],
    get: (i) => i.ccc,
    set: (i, v) => { i.ccc = v; return i; },
    label: () => "wires in the pipe",
    over: () => ["Too many in one pipe. Split them into two pipes, or pull a bigger wire."],
    under: (result, i) => [i.ccc > 3 ? "It works, but it's close. Past three wires, the code takes some off, and it takes more as you add."
      : `Three or fewer, and nothing comes off for crowding. Now the [lugs] are the limit. They stop at ${lug(result)} A, however good the wire is.`],
    fix: (i) => ({ label: "Leave 6 in this pipe", inputs: { ...i, ccc: 6 }, after: "The rest go in a second pipe. This one works again." }),
    next: "Next: your job",
  },

  questions: [
    { id: "jacket", short: "Jacket", title: "What is printed on the wire?", few: true,
      where: "Read the letters along the [jacket], or on the reel tag. Read all of them. Stop here for a cable like Romex or MC. This walk-through is for wire in a pipe. Show everything can do Romex.",
      show: { say: "On the wire it reads like this: ", parts: ["3 AWG CU ", "THHN/THWN-2", " 600V"], mark: 1 },
      options: () => [{ value: "THHN/THWN-2", label: "THHN and THWN-2", note: "The most common" }, { value: "THHN/THWN", label: "THHN and THWN", note: "No -2 on the end" },
        { value: "THHN", label: "THHN only" }, { value: "THWN-2", label: "THWN-2 only" }, { value: "THWN", label: "THWN only", note: "No -2 on the end" }, { value: "XHHW-2", label: "XHHW-2" }, { value: "XHHW", label: "XHHW", note: "No -2 on the end" }] },
    { id: "place", short: "Where", title: "Where does the pipe run?", few: true,
      where: "Think of the worst spot on the whole run. If any foot of it is outside or underground, don't pick indoors.",
      options: () => [{ value: "dry", label: "All indoors, dry" }, { value: "wet", label: "Wet", note: "Outside, underground, or in a slab on the ground. No roof in the sun" },
        { value: "roof", label: "On a roof in the sun, low", note: "Less than 1 inch up, or you're not sure", told: "Roof in the sun, low" }, { value: "raised", label: "On a roof in the sun, raised", note: "All of it 1 inch or more up", told: "Roof, 1 inch or more up" }] },
    { id: "air", short: "Hottest air", title: "How hot does the air get?",
      where: "The hottest spot on the run, on the hottest day of the year. Attics and boiler rooms get far hotter than the weather. For a roof, use the hottest day outside. Between two? Pick the hotter one. Past 140°F? Use Show everything.",
      options: () => AIR.map(([c, f]) => ({ value: c, label: `${f}°F`, note: c === 30 ? "or cooler" : `${c}°C`, told: c === 30 ? `${f}°F or cooler` : `${f}°F` })) },
    { id: "metal", short: "Metal", title: "Copper or aluminum?", few: true,
      where: "It's printed on the [jacket] as CU or AL. The reel tag says it too.",
      options: () => [{ value: "cu", label: "Copper" }, { value: "al", label: "Aluminum" }] },
    { id: "size", short: "Wire size", title: "What size is the wire?",
      where: "It's printed on the [jacket], right before AWG or kcmil. The number 1 and the size 1/0 are not the same.",
      options: (a) => SIZES.slice(SIZES.indexOf(LEAST[a.metal] || "14")).map((s) => ({ value: s, label: SIZES.indexOf(s) < SIZES.indexOf("250") ? sizeWords(s) : s, ...(SIZES.indexOf(s) < SIZES.indexOf("250") ? {} : { note: "kcmil" }), told: sizeWords(s) })) },
    { id: "count", short: "Wires", title: "How many wires share the pipe?",
      where: "Count every hot in the pipe, from every circuit, and any spares. Don't count grounds. Count each [neutral] too, unless your foreman or the engineer says it doesn't count.",
      fields: () => [{ id: "n", label: "Wires that count", unit: "", min: 1, max: 40, whole: true }] },
    { id: "nipple", short: "How far", title: "How far do they run together?", few: true, when: (a) => a.count && a.count.n > 3,
      where: "Measure the pipe they share. A [nipple] is too short to trap much heat, so the code doesn't take anything off for the crowd.",
      options: () => [{ value: "no", label: "More than 24 inches" }, { value: "yes", label: "24 inches or less", note: "Just a nipple between two boxes" }] },
    { id: "lugs", short: "Lugs", title: "What are the lugs rated for?", few: true,
      where: "Look at both ends: the breaker, and the gear the wire lands on. The label by the [lugs] gives a wire temperature.",
      options: () => [{ value: "75", label: "Both ends say 75°C", note: "60/75 counts too" }, { value: "60", label: "One end says 60°C only" }, { value: UNSURE, label: "I can't tell", note: "You'll be told if it matters", told: "Not sure" }] },
    { id: "load", short: "Load", title: "How many amps on each hot?",
      where: "It's on the equipment's nameplate, the panel schedule or the print. Split it in two. Lights, heat and machines often run 3 hours or more. Type 0 for a part you don't have. Not sure how long it runs? Put it in the first box. For a motor, stop here and use card 07.",
      fields: () => [{ id: "long", label: "Runs 3 hours or more", unit: "A", min: 0, max: 800 }, { id: "rest", label: "Everything else", unit: "A", min: 0, max: 800 }],
      check: (v) => (v.long + v.rest > 0 ? "" : "Give the load in at least one box.") },
    { id: "breaker", short: "Breaker", title: "What breaker is it on?",
      where: "The number on the handle, or in the panel schedule.",
      fields: () => [{ id: "size", label: "Your breaker", unit: "A", min: 15, max: 1200, whole: true }],
      options: () => [{ value: NONE, label: "Not picked yet", told: "Not picked yet" }] },
  ],

  async run(a) {
    return {
      material: a.metal, size: a.size, insulation: a.jacket, ambient_c: a.air, ccc: a.count.n,
      ...(a.count.n > 3 ? { nipple: a.nipple } : {}), ...PLACES[a.place],
      ...(a.lugs === "75" ? { terminals_marked_75c: "yes" } : a.lugs === "60" ? { terminals_marked_60c_only: "yes" } : {}),
      continuous_amps: a.load.long, noncontinuous_amps: a.load.rest,
      ...(a.breaker === NONE ? {} : { device_amps: a.breaker.size }),
      ...(a.said ? { multi_outlet_receptacle_circuit: a.said } : {}),
    };
  },

  refused: (needs, inputs) => (/wet_location is yes/.test(needs.join(" "))
    ? `Wire marked only ${inputs.insulation} can't go in a wet place. Read the whole jacket again. Most of it also says THWN or THWN-2.`
    : /at or above the/.test(needs.join(" ")) ? "It gets too hot there for this wire at any load. Move the pipe out of the heat, or ask for wire rated for more. Then change that answer." : ""),

  outcome(result, a, inputs) {
    const state = stateOf(result), wire = `${sizeWords(a.size)} ${metalWords(a.metal)}`, text = line(result, "the load");
    const mine = a.breaker !== NONE, brk = mine ? num(a.breaker.size) : device(result);
    const up = smallest(result), bigger = up ? { label: `Try ${sizeWords(up)}`, answers: { size: up } } : null;
    const crowd = a.count.n > 3 && a.nipple === "no";
    if (state === "pass") {
      const room = line(result, "largest device");
      return { good: true, lead: `${wire} works, on ${withA(brk)} A breaker.`,
        todo: [plain(most(result)) === plain(brk) ? "That's the biggest breaker this wire can go on here." : `The biggest breaker this wire can go on here is ${most(result)} A.`,
          ...(/multi-outlet/.test(room) && !a.said && !mine && plain(most(result)) !== plain(brk) ? ["If it feeds receptacles, don't go up to that without asking."] : [])] };
    }
    if (state === "marginal") {
      if (/temperature marked/.test(text)) {
        return { good: false, lead: "It depends on the lugs.", ...(bigger ? { next: bigger } : {}),
          todo: ["Read the temperature on the [lugs] at both ends, then change that answer. If both say 75°C it could work. If not, it doesn't.",
            ...(up ? [`${sizeWords(up)} works either way.`] : [])] };
      }
      return { good: false, lead: "It depends on what it feeds.", todo: [/is not a rating/.test(text) ? `This load could go on ${withA(brk)} A breaker, but a circuit with several receptacles needs a bigger one.`
        : `The ${brk} A breaker is a step up from what this wire carries. The code doesn't allow that step on a circuit with several receptacles.`],
        ask: { say: "Does it feed more than one outlet that things plug into?", options: [{ value: "no", label: "No" }, { value: "yes", label: "Yes" }] } };
    }
    const heat = failed(result, "Condition 2"), ends = failed(result, "Condition 1");
    if (!heat && !ends && failed(result, "The load fits")) {
      return { good: false, lead: "The breaker is too small for the load.", next: { label: "Size the breaker for me", answers: { breaker: NONE } },
        todo: [`It has to be at least ${tidy(amps(line(result, "sized load")))} A. What runs 3 hours or more counts extra.`] };
    }
    if (!heat && !ends && mine) {
      return { good: false, lead: "The breaker is too big for this wire.", ...(bigger ? { next: bigger } : {}),
        todo: [`${most(result) ? `The most this wire can go on is ${most(result)} A.` : "No breaker is small enough for this wire here."} On a bigger one, the wire can cook before the breaker trips.`,
          ...(up ? [`To keep the ${brk} A breaker, pull ${sizeWords(up)} or bigger.`] : [])] };
    }
    const why = heat ? `Each wire is only good for ${good(result)} A here.`
      : ends ? `The ends of this wire stop at ${lug(result)} A. What runs 3 hours or more counts extra there, so your load comes to ${tidy(amps(line(result, "sized load")))} A.`
      : `The load needs ${withA(brk)} A breaker. This wire can only go on ${most(result) ? `${most(result)} A` : "something smaller"}.`;
    return { good: false, lead: `${wire} is too small here.`, ...(bigger ? { next: bigger } : {}),
      todo: [why, up ? `Pull ${sizeWords(up)} or bigger.${crowd ? " Splitting the wires into two pipes can help too." : ""}`
        : `No single wire in the book does it.${crowd ? " Split the wires into more pipes, or ask" : " Ask"} the engineer about [parallel] wires.`] };
  },

  counted: (a, result) => [
    [a.air === 30 ? "The air is counted as 86°F, even if it's cooler." : "", a.place === "roof" ? "Sun on a low pipe is counted as extra heat, where the code calls for it." : "",
      a.place !== "dry" ? "The inside of the pipe is counted as wet." : "", a.lugs === UNSURE ? `The ends are held to ${lug(result)} A, because you couldn't tell what they're rated for.` : "",
      a.said === "yes" ? "You said it feeds more than one receptacle." : a.said === "no" ? "You said it doesn't feed several receptacles." : ""].filter(Boolean).join(" "),
    "This is the national code. Some cities are stricter about how many wires go in a pipe. How far the run goes isn't counted.",
  ].filter(Boolean),

  more: [
    { text: "The pipe itself. The wires still have to fit in it.", href: "card.html?card=02", link: "Conduit fill, card 02" },
    { text: "A long run. The voltage can sag even when the wire is big enough." },
    { text: "A motor. Its breaker and wire follow their own rules.", href: "card.html?card=07", link: "Motor branch circuit, card 07" },
    { text: "Your code book and your inspector have the last word." },
  ],

  // A made-up job, for someone with none in front of them. tests/test_walks.py answers it from what is found.
  practice: {
    say: "Parking lot lights, and all their wires go through one hot room.",
    found: {
      jacket: "Every letter on it: 12 AWG CU THHN/THWN-2 600V.",
      place: "All of this pipe is indoors, and dry.",
      air: "The room gets to 104°F in August.",
      metal: "12 AWG CU THHN/THWN-2 600V.",
      size: "12 AWG CU THHN/THWN-2 600V.",
      count: "6 hots from the lighting circuits, and a ground. No neutral.",
      nipple: "The pipe is 40 feet long.",
      lugs: "The breaker says 75°C, and so does the contactor.",
      load: "The lights pull 16 amps on each hot. They burn all night, and there's nothing else on it.",
      breaker: "The number on the handle is 20.",
    },
    answers: { jacket: "THHN/THWN-2", place: "dry", air: 40, metal: "cu", size: "12", count: { n: 6 }, nipple: "no", lugs: "75", load: { long: 16, rest: 0 }, breaker: { size: 20 } },
  },
};
