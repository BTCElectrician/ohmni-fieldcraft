// The walk-through for card Solar 2, PV circuit: the wire and the fuse. Words and pixels only: every figure named
// here is an input or is read from the pv-circuit tool's own result (tests/test_walks.py runs each step and choice).

import { group, clear, label, num, step, pick, maybe, check, numberIn } from "../kit/stage.js";
import { draw, ink, module } from "../kit/thumb.js";
import { HOT, inF } from "./pv-string-voltage.js";

const WIRES = ["14", "12", "10", "8", "6", "4", "3", "2", "1", "1/0", "2/0", "3/0", "4/0", "250", "300", "350", "400", "500", "600", "750"];
const gauge = (size) => (/^\d+$/.test(size) && Number(size) < 100 ? `#${size}` : size);
const A = (v) => `${typeof v === "string" ? v.replace(/ A$/, "") : num(v, { digits: 2 })}\u00a0A`;
const metal = (i) => (/^al/i.test(i.material) ? "aluminum" : "copper");

function read(result) {
  const lugs = check(result, "Wire at the terminals") || {}, run = check(result, "Wire after heat and bundling") || {};
  const device = check(result, "Device protects the wire"), string = check(result, "String fuse");
  const said = (c, re) => (re.exec(String((c || {}).name || "")) || [])[1];
  const need = said(run, /A of ([\d,.]+) A needed/), good = said(run, /: ([\d,.]+) A of/), small = maybe(result, ["answer", "smallest wire that works"], "");
  const smallest = (/^#?(\S+)/.exec(String(small)) || [])[1] || null;
  return {
    need, good, atLugs: said(lugs, /, ([\d,.]+) A of/), lugsNeed: said(lugs, /A of ([\d,.]+) A needed/),
    fuse: A(num(numberIn(step(result, "Smallest overcurrent device").result))), allows: said(device, /allows up to ([\d,.]+) A/),
    largest: (/, ([\d,.]+) A largest/.exec(String(pick(result, ["answer", "overcurrent device"]))) || [])[1],
    fused: !/^not needed/.test(String(pick(result, ["answer", "overcurrent device"]))),
    smallest, wire: (/^#?(\S+)/.exec(String(pick(result, ["answer", "wire"]))) || [])[1],
    // What stops the wire, in the order a person meets it: the lugs, the heat, then the fuse it has to have.
    stop: lugs.state === "fail" ? "lugs" : run.state === "fail" ? "heat" : device && device.state === "fail" ? "fuse" : "",
    noFuseFits: Boolean(string && string.state === "fail"),
  };
}
const n = (text) => Number(String(text || "0").replace(/[^\d.]/g, ""));

/** The one comparison that decides the wire: what it's good for against what it has to do. */
function versus(r) {
  if (r.stop === "lugs") return { has: r.atLugs, needs: r.lugsNeed, hasWords: "Good for", needsWords: "Lugs need" };
  if (r.stop === "fuse") return { has: r.allows, needs: r.fuse, hasWords: "Wire allows", needsWords: "Fuse" };
  return { has: r.good, needs: r.need, hasWords: "Wire is good for", needsWords: "Has to carry" };
}

const VIEW = [0, 0, 440, 316];
function build(root) {
  const art = group(root, {}), words = group(root, {});
  return ({ inputs, result, reveal }) => {
    clear(art); clear(words);
    const d = draw(art), r = read(result), ac = inputs.circuit === "inverter output", roof = inputs.rooftop_in_sun === "yes";
    const say = (text, o) => label(words, text, { size: 21, cls: "t-name", ...o });
    const low = roof && Number(inputs.height_above_roof_in) < 1, deck = 208, R = 56, cx = 212, cy = deck - R - (low ? 3 : 24);
    // The roof or the wall it runs on, the sun over it, and the heat that comes back up off the roof.
    d("rect", { x: 0, y: deck, width: 440, height: 14, style: { fill: roof ? "var(--ink-2)" : "#d5dee9", stroke: "var(--ink)", "stroke-width": 2 } });
    if (roof) {
      d("circle", { cx: 32, cy: 62, r: 14, style: { fill: "var(--amber)", stroke: "var(--ink)", "stroke-width": 2 } });
      for (let k = 0; k < 8; k++) {
        const a = (k * Math.PI) / 4, [c, s] = [Math.cos(a), Math.sin(a)];
        d("line", { x1: 32 + 18 * c, y1: 62 + 18 * s, x2: 32 + 25 * c, y2: 62 + 25 * s, style: { stroke: "var(--amber)", "stroke-width": 4 } });
      }
      for (const x of low ? [132, 146, 278, 292] : [132, 292]) d("path", { d: `M${x} 202 q-7 -9 0 -18 q7 -9 0 -18`, style: { fill: "none", stroke: "var(--amber)", "stroke-width": 4 } });
    }
    say(inF(inputs.ambient_c), { x: roof ? 64 : 12, y: 69 });
    if (!low) for (const x of [180, 232]) d("rect", { x, y: cy + R - 6, width: 12, height: deck - cy - R + 6, style: ink(2, "#b6c2d0") });
    // The pipe, cut across, with every wire that carries current in it. Not to scale.
    const count = Number(inputs.ccc), wr = Math.min(15, (R - 6) * 0.78 / Math.sqrt(count));
    d("circle", { cx, cy, r: R, style: { fill: "#fff", stroke: "var(--ink)", "stroke-width": 7 } });
    for (let k = 0; k < count; k++) {
      const at = count === 1 ? 0 : (R - 8 - wr) * Math.sqrt((k + 0.5) / count), turn = k * 2.39996;
      d("circle", { cx: cx + at * Math.cos(turn), cy: cy + at * Math.sin(turn), r: wr, style: { fill: ac ? "var(--ink-2)" : k % 2 ? "var(--dc-neg)" : "var(--dc-pos)", stroke: "#fff", "stroke-width": 1.5 } });
      d("circle", { cx: cx + at * Math.cos(turn), cy: cy + at * Math.sin(turn), r: wr * 0.42, style: { fill: metal(inputs) === "copper" ? "var(--copper)" : "#dfe5ec" } });
    }
    const many = ac ? Number(inputs.inverters) : Number(inputs.strings), each = A(ac ? inputs.inverter_output_amps : inputs.isc_amps);
    if (ac) {
      d("rect", { x: 14, y: 116, width: 84, height: 82, rx: 5, style: ink(3, "#d5dee9") });
      d("path", { d: "M30 158 q13 -26 26 0 q13 26 26 0", style: ink(4) });
    } else module(art, { x: 18, y: 104, w: 72, h: 98, cols: 3, rows: 5 });
    say(`${many > 1 ? `${many} × ` : ""}${ac ? "" : "Isc "}${each}`, { x: 12, y: 26 });
    say(`${gauge(inputs.size)} ${metal(inputs)}`, { x: 428, y: 26, anchor: "end" });
    // The fuse, its size not written until the guess is in.
    d("rect", { x: 312, y: 112, width: 116, height: 84, rx: 5, style: ink(3, "#e3eaf3") });
    d("rect", { x: 320, y: 132, width: 100, height: 44, rx: ac ? 4 : 20, style: ink(2.5, "#fff") });
    say(reveal ? (r.fused ? r.fuse : "No fuse") : "?", { x: 370, y: 161, anchor: "middle", cls: "t-val" });
    say(ac ? "Breaker" : "Fuse", { x: 370, y: 102, anchor: "middle" });
    if (!reveal) {
      say(`${num(count)} wires in the pipe${low ? ", down on the roof" : ""}`, { x: 12, y: 262 });
      return;
    }
    // What the wire is good for in there, with a mark at what it has to do.
    const v = versus(r), scale = Math.max(n(v.has), n(v.needs)) * 1.08, x = (a) => 416 * Math.min(1, a / scale), short = n(v.has) < n(v.needs);
    d("rect", { x: 12, y: 238, width: 416, height: 20, style: ink(2, "var(--grid-2)") });
    d("rect", { x: 12, y: 238, width: x(n(v.has)), height: 20, style: { fill: short ? "color-mix(in srgb, var(--ink) 78%, var(--blue))" : "color-mix(in srgb, var(--pass) 78%, var(--sheet))" } });
    if (short) d("rect", { x: 12 + x(n(v.has)), y: 238, width: x(n(v.needs)) - x(n(v.has)), height: 20, style: { fill: "url(#hatch-failwalk) var(--fail)" } });
    d("line", { x1: 12 + x(n(v.needs)), y1: 230, x2: 12 + x(n(v.needs)), y2: 266, style: { stroke: "var(--ink)", "stroke-width": 4 } });
    say(`${v.hasWords} ${A(v.has)}`, { x: 12, y: 286, cls: "t-val" });
    say(`${v.needsWords} ${A(v.needs)}`, { x: 12, y: 310, cls: "t-val" });
  };
}

const KIND = { string: "source", combined: "output", ac: "inverter output" };
const deviceWord = (circuit) => (circuit === "source" ? "fuse" : circuit === "output" ? "fuse or breaker" : "breaker");
const dc = (a) => a.kind !== "ac";

export default {
  steps: ["Guess", "Try it", "Your job"],
  terms: {
    string: "modules wired one after the other. The whole string only makes the amps of one module.",
    Isc: "short-circuit current: the most amps one module makes in the test lab, printed on its label.",
    combiner: "the box where strings come together, usually with a fuse for each one.",
    inverter: "the box that turns the solar's DC into the AC the building uses.",
    lugs: "the screws or clamps where the wire lands.",
  },
  picture: { view: VIEW, build, describe: (i) => `${gauge(i.size)} ${metal(i)} wire in a pipe with ${num(i.ccc)} wires that carry current${i.rooftop_in_sun === "yes" ? `, ${Number(i.height_above_roof_in) < 1 ? "down on" : "held up off"} a sunny roof` : ""}, where it gets to ${inF(i.ambient_c)}. ` +
    `${i.circuit === "inverter output" ? `${num(i.inverters)} at ${num(i.inverter_output_amps, { digits: 2 })} amps` : `Each string's Isc is ${num(i.isc_amps, { digits: 2 })} amps`}.` },
  against(result, inputs) {
    const r = read(result);
    if (r.stop === "lugs") return `At the lugs this wire is good for ${A(r.atLugs)}. It needs ${A(r.lugsNeed)}.`;
    if (r.stop === "heat") return n(r.good) ? `In that heat the wire is only good for ${A(r.good)}. It has to carry ${A(r.need)}.` : "It gets too hot in there for this wire to carry anything.";
    if (r.stop === "fuse") return `The smallest ${deviceWord(inputs.circuit)} allowed is ${r.fuse}. This wire only allows ${A(r.allows)}.`;
    return `In that heat the wire is good for ${A(r.good)}. It has to carry ${A(r.need)}.`;
  },

  guess: {
    title: "How big a fuse does it need?",
    say: (i) => [`One [string] of solar runs across a hot roof in ${gauge(i.size)} wire. The label on its modules says [Isc] is ${A(i.isc_amps)}. That's the most amps the string made in the test lab.`],
    ask: "What's the smallest fuse the code allows on it?",
    choices: [15, 20, 30].map((v) => ({ label: A(v), right: (result) => n(read(result).fuse) === v })),
    right: (result) => `Right. The smallest one is ${read(result).fuse}.`,
    wrong: (result) => `The smallest one is ${read(result).fuse}.`,
    why: (result) => { const r = read(result); return `Real sun can beat the test lab, so you add 25%. That's ${A(r.need)}. It runs for hours, so you add 25% again. That's ${A(r.lugsNeed)}, and the next fuse size up is ${r.fuse}.`; },
    next: "Next: fill up the pipe",
  },

  turn: {
    title: "Now add strings to the same pipe",
    say: () => ["Each string is two more wires. Packed together on a hot roof, they can't cool off. Tap + and watch what the wire is good for."],
    unit: "string", less: "One less string in the pipe", more: "One more string in the pipe", values: [2, 4, 6, 8, 10, 12],
    get: (i) => i.ccc, set: (i, v) => { i.ccc = v; return i; },
    label: () => "wires",
    over: () => ["The wire didn't change. The heat did. Go to a bigger wire, use another pipe, or get this one up off the roof."],
    under: (result, i) => [Number(i.height_above_roof_in) < 1 ? "It still works. But this pipe is sitting right on the roof, and that makes the wire a lot hotter than the air."
      : "Air can get under the pipe now, so it runs cooler. That little gap gives the wire back a lot."],
    fix: (i) => (Number(i.height_above_roof_in) < 1 ? { label: "Lift the pipe 1 inch", inputs: { ...i, height_above_roof_in: 1 }, after: "Same wires, pipe up 1 inch." } : null),
    next: "Next: your job",
  },

  questions: [
    { id: "kind", short: "Wire", title: "Which wire are you sizing?", few: true,
      where: "Find it on the one-line. If two strings are joined right at the modules with Y connectors, stop here and tap Show everything.",
      options: () => [{ value: "string", label: "One string", note: "Modules to the combiner or the inverter" }, { value: "combined", label: "Strings already combined", note: "Combiner to the inverter", told: "Joined strings" },
        { value: "ac", label: "The AC side", note: "Inverter to the panel" }] },
    { id: "label", short: "Module", title: "What does the module's label say?", when: dc,
      where: "On the back of the module, or its data sheet. If the module makes power on both sides, use the higher [Isc] the maker lists for that.",
      show: { say: "On the label it reads like this: ", parts: ["Voc 49.5 V · ", "Isc 10.4 A", " · Max series fuse 20 A"], mark: 1 },
      fields: (a) => [{ id: "isc", label: "Isc", unit: "A", min: 1, max: 30 }, ...(a.kind === "string" ? [{ id: "fuse", label: "Max series fuse", unit: "A", min: 5, max: 60 }] : [])],
      told: (a) => `Isc ${A(a.label.isc)}${a.label.fuse === undefined ? "" : `, fuse ${A(a.label.fuse)}`}` },
    { id: "share", short: "Together", title: "How many strings come together?", when: (a) => a.kind === "string",
      where: "Count every string that lands in the same [combiner], or on the same input of the [inverter], with yours. The one-line shows it. They can all feed back into a bad string.",
      fields: () => [{ id: "n", label: "Strings, yours too", min: 1, max: 40, whole: true }] },
    { id: "strings", short: "Strings", title: "How many strings feed this wire?", when: (a) => a.kind === "combined",
      where: "Count the strings that land in the [combiner], or read it off the one-line.",
      fields: () => [{ id: "n", label: "Strings", min: 2, max: 40, whole: true }] },
    { id: "inv", short: "Inverter", title: "What does the inverter put out?", when: (a) => a.kind === "ac",
      where: "On the [inverter]'s nameplate or data sheet, as maximum continuous output current, in amps. Don't use kW. Count every inverter that shares this wire.",
      show: { say: "On the nameplate it reads like this: ", parts: ["25 kW · 208 V 3 PH · ", "MAX OUTPUT 69.4 A"], mark: 1 },
      fields: () => [{ id: "amps", label: "Each one", unit: "A", min: 1, max: 400 }, { id: "count", label: "How many on this wire", min: 1, max: 12, whole: true }],
      told: (a) => `${num(a.inv.count)} at ${A(a.inv.amps)}` },
    { id: "jacket", short: "Jacket", title: "What's printed on the wire?", few: true,
      where: "Read the jacket. If it says THHN and THWN-2, it counts as THWN-2. If it only says THHN, or yours isn't here, stop. It can't go in a wet place, and a roof counts as wet.",
      options: () => [{ value: "PV wire", label: "PV wire" }, { value: "USE-2", label: "USE-2" }, { value: "THWN-2", label: "THWN-2" }, { value: "XHHW-2", label: "XHHW-2" },
        { value: "THWN", label: "THWN or XHHW", note: "With no -2 after it", told: "THWN, no -2" }] },
    { id: "metal", short: "Metal", title: "Copper or aluminum?", few: true,
      where: "The jacket says CU or AL. Bare ends tell you too: copper is orange, aluminum is silver.",
      options: () => [{ value: "cu", label: "Copper" }, { value: "al", label: "Aluminum" }] },
    { id: "roof", short: "Roof", title: "Does the pipe cross a sunny roof?", few: true,
      where: "Answer for the worst spot on the whole run. Measure from the roof to the bottom of the pipe.",
      options: () => [{ value: "low", label: "Yes, less than 1 inch up", note: "Or lying right on the roof", told: "Under 1 inch up" }, { value: "up", label: "Yes, 1 inch up or more", note: "On blocks or strut the whole way", told: "1 inch up or more" },
        { value: "no", label: "No sunny roof", told: "Not on one" }] },
    { id: "hot", short: "Hottest", title: "How hot does the air get there?",
      where: "Ask the engineer for the site's hot design temperature, the ASHRAE 2% number. If yours is between two, pick the hotter one. The roof's own heat gets added for you. " +
        "If part of the run is in an attic or by something hot, use that spot. Over 120°F, tap Show everything.",
      options: () => HOT.map(([f, c]) => ({ value: c, label: f, note: `${c}°C` })) },
    { id: "ccc", short: "In the pipe", title: "How many wires in the pipe?",
      where: "Count the ones that carry current. Every string is two. A three-phase inverter is three, and count its neutral too. Don't count the ground. Plan for every string that will share the pipe.",
      fields: () => [{ id: "n", label: "Wires that carry current", min: 2, max: 40, whole: true }] },
    { id: "lugs", short: "Lugs", title: "Do the lugs say 75°C?", few: true,
      where: "Check the [lugs] at both ends: the fuse holder, the combiner, the inverter, the breaker. It's stamped on the gear or on its label. Both ends have to say 75°C.",
      options: () => [{ value: "yes", label: "Yes, both ends", note: "75°C or 60/75°C" }, { value: "no", label: "No, or I can't tell" }] },
    { id: "size", short: "Size", title: "What size is the wire?",
      where: "Read it off the jacket or the one-line. If nobody has picked it yet, let the card find the smallest one that works.",
      options: (a) => [{ value: "find", label: "Find it for me", wide: true }, ...WIRES.filter((v) => a.metal === "cu" || v !== "14").map((v) => ({ value: v, label: gauge(v) }))] },
  ],

  async run(a, ask) {
    const job = {
      circuit: KIND[a.kind],
      ...(a.kind === "ac" ? { inverter_output_amps: a.inv.amps, inverters: a.inv.count } : { isc_amps: a.label.isc, strings: a.kind === "string" ? 1 : a.strings.n }),
      material: a.metal, insulation: a.jacket, wet_location: "yes", ambient_c: a.hot,
      rooftop_in_sun: a.roof === "no" ? "no" : "yes", ...(a.roof === "no" ? {} : { height_above_roof_in: a.roof === "low" ? 0 : 1 }),
      ccc: a.ccc.n, terminals_marked_75c: a.lugs,
      ...(a.kind === "string" ? { strings_on_combiner: a.share.n, module_max_fuse_amps: a.label.fuse } : {}),
    };
    return { ...job, size: a.size === "find" ? read(await ask(job)).wire : a.size };
  },
  refused: (needs) => (needs.some((x) => /No single|largest standard/.test(x)) ? "No single wire can carry that here. It takes more than one set of wires, or a cooler place to run them. Ask the engineer." : ""),

  outcome(result, a, inputs) {
    const r = read(result), wire = `${gauge(inputs.size)} ${metal(inputs)}`, word = deviceWord(inputs.circuit);
    const fuseTrouble = r.noFuseFits ? `The fuse is a problem too. It has to be at least ${r.fuse}, and the module says no more than ${A(a.label.fuse)}.` : "";
    if (r.stop) {
      const up = r.smallest && WIRES.includes(r.smallest) ? r.smallest : null;
      return { good: false, lead: `${wire} is too small.`, next: up ? { label: `Try ${gauge(up)}`, answers: { size: up } } : null,
        todo: [r.smallest ? `The smallest ${metal(inputs)} that works here is ${gauge(r.smallest)}. Fewer wires in the pipe${a.roof === "low" && a.jacket !== "XHHW-2" ? ", or getting it an inch off the roof," : ""} can help too.`
          : "No single wire works here. It takes more than one set of wires, or a cooler place to run them. Ask the engineer.",
        ...(fuseTrouble ? [fuseTrouble] : [])] };
    }
    if (r.noFuseFits) {
      return { good: false, lead: "The wire works, but no fuse fits.",
        todo: [`This string needs a fuse of at least ${r.fuse}. The module says no more than ${A(a.label.fuse)}. You can't do both.`,
          "Ask the engineer. Often the fix is fewer strings on that input, so no fuse is needed."] };
    }
    const outside = a.kind === "string" && !["PV wire", "USE-2"].includes(a.jacket) ? ["This wire has to be in pipe the whole way. Loose under the modules, it has to be PV wire or USE-2."] : [];
    if (!r.fused) {
      return { good: true, lead: `${wire} works, with no string fuse.`,
        todo: [`With only that many strings together, they can't push enough back to hurt this one. If someone puts a fuse in anyway, have the engineer pick it.`, ...outside] };
    }
    return { good: true, lead: a.kind === "string" ? `${wire} works, on a ${r.fuse} fuse.` : `${wire} works.`,
      todo: [a.kind === "string" ? `This string needs a fuse. The smallest allowed is ${r.fuse}. Don't go over ${A(r.largest)} for the wire, or ${A(a.label.fuse)} for the module.`
        : `The ${word} has to be at least ${r.fuse}. On this wire it can't be bigger than ${A(r.largest)}.`,
        ...(a.kind === "combined" ? ["Each string has its own wire to check, and maybe its own fuse. Come back and pick One string for that."] : []), ...outside] };
  },

  counted: (a) => [
    `It counts the run as wet, since it's outdoors.${a.roof !== "low" ? "" : a.jacket === "XHHW-2" ? " The code lets XHHW-2 skip the extra heat off the roof." : " It adds the full roof heat for anything under 1 inch, because the exact height depends on which code your town uses."}`,
    `It works the wire as if it's in pipe the whole way, one set of wires.${a.lugs === "no" ? " Small lugs are taken as 60°C, the safe side." : ""}`,
  ],

  more: [
    { text: "Voltage drop, if it's a long run. This doesn't check it." },
    { text: "The ground wire. Its size comes from the fuse or breaker." },
    { text: "Whether they fit in the pipe.", href: "card.html?card=02", link: "Conduit fill, card 02" },
    { text: "The string's voltage on a cold morning.", href: "card.html?card=Solar%201", link: "PV string voltage, card Solar 1" },
    { text: "Where the solar ties in to the building.", href: "card.html?card=Solar%203", link: "Solar on the bus, card Solar 3" },
  ],

  // A made-up job, for someone with none in front of them. tests/test_walks.py answers it from what is found.
  practice: {
    say: "One string on a warehouse roof. The pipe is up on blocks, and other strings share it.",
    found: {
      kind: "The one-line shows this wire going from one string to the combiner.",
      label: "The label says Isc 13.9 A, max series fuse 25 A.",
      share: "4 strings land in that combiner, yours too.",
      jacket: "The jacket says PV WIRE.",
      metal: "The jacket says CU.",
      roof: "It crosses the roof in full sun, up on 3 inch blocks.",
      hot: "The engineer's hot design temperature is 105°F.",
      ccc: "3 strings share the pipe, two wires each. That's 6.",
      lugs: "The fuse holder says 75°C, and so does the combiner.",
      size: "The jacket says 10 AWG.",
    },
    answers: { kind: "string", label: { isc: 13.9, fuse: 25 }, share: { n: 4 }, jacket: "PV wire", metal: "cu", roof: "up", hot: 41, ccc: { n: 6 }, lugs: "yes", size: "10" },
  },
};
