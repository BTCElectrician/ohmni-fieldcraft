// The walk-through for card EV 2, one charger's own circuit. Words and pixels only: every breaker, wire and amp named
// here is an input or is read from the ev-branch-circuit tool's own result (tests/test_walks.py runs each step and choice).

import { svg, group, clear, label, article } from "../kit/stage.js";
import { ink } from "../kit/thumb.js";

const AMPS = [12, 16, 20, 24, 32, 40, 48, 50, 64, 72, 80];
const BREAKERS = [15, 20, 25, 30, 35, 40, 45, 50, 60, 70, 80, 90, 100, 110, 125];
const WIRES = ["14", "12", "10", "8", "6", "4", "3", "2", "1", "1/0", "2/0", "3/0", "4/0"];
const NONE = "none", UNKNOWN = "unknown";
const METAL = { cu: "copper", al: "aluminum" };

const gauge = (size) => (/^\d+$/.test(size) && Number(size) < 100 ? `#${size}` : size);
const answerOf = (result, key) => String((result.answer || {})[key] || "");
const breakerOf = (result) => Number((/^(\d+) A/.exec(answerOf(result, "breaker")) || [])[1]);
const wireOf = (result) => answerOf(result, "wire").replace(/ at \d+ ?C$/, "");
const sizeIn = (text) => (/^#?([\d/]+)/.exec(text) || [])[1] || "";
const counted = (result) => (/= ([\d.,]+) A$/.exec(answerOf(result, "load counted")) || [])[1] || "";
const whole = (text) => String(text).replace(/\.0$/, "");
const checkOf = (result, start) => (result.checks || []).find((c) => c.name.startsWith(start)) || {};
const isProtected = (result) => (result.checks || []).find((c) => / protected by the /.test(c.name)) || {};
const needsDisconnect = (result) => answerOf(result, "disconnect").startsWith("needed");
// The wire and ground that go with a breaker bigger than the charger needs, when that is what is there.
function withTheirs(result) {
  const s = (result.steps || []).find((x) => x.label.startsWith("With your ")), m = s && /^(.+), (.+) ground$/.exec(s.result);
  return m ? { wire: m[1], ground: m[2] } : { wire: wireOf(result), ground: answerOf(result, "equipment ground") };
}

// ---------- the picture: a breaker, a wire, a charger and a car ----------

const VIEW = [0, 0, 440, 300];
function build(root) {
  const art = group(root, {}), words = group(root, {});
  return ({ inputs, result, reveal }) => {
    clear(art); clear(words);
    const d = (tag, attrs) => art.appendChild(svg(tag, attrs));
    const amps = Number(inputs.charger.nameplate_input_amps), breaker = Number(inputs.breaker_amps) || breakerOf(result);
    const size = String(inputs.wire_size || sizeIn(withTheirs(result).wire));
    const thick = reveal ? 5 + 1.35 * Math.max(0, WIRES.indexOf(size)) : 8;
    const smallWire = checkOf(result, "Wire ").state === "fail" || isProtected(result).state === "fail";
    // The panel, with this charger's breaker lit.
    d("rect", { x: 12, y: 38, width: 96, height: 150, rx: 3, style: ink(3, "#e3eaf3") });
    for (let k = 0; k < 4; k++) for (const x of [20, 66]) d("rect", { x, y: 50 + k * 33, width: 34, height: 21, rx: 2, style: ink(2, k === 1 && x === 66 ? "var(--amber)" : "#fff") });
    d("path", { d: "M100 93 L262 93", style: { fill: "none", stroke: reveal && smallWire ? "var(--fail)" : "var(--ink)", "stroke-width": thick } });
    if (inputs.connection === "receptacle") {
      d("rect", { x: 226, y: 74, width: 32, height: 38, rx: 5, style: ink(2.5, "#fff") });
      for (const x of [236, 246]) d("line", { x1: x, y1: 84, x2: x, y2: 94, style: { stroke: "var(--ink)", "stroke-width": 3 } });
      d("circle", { cx: 241, cy: 103, r: 2.6, style: { fill: "var(--ink)" } });
    }
    // The charger, its cord and the car.
    d("rect", { x: 262, y: 48, width: 54, height: 92, rx: 6, style: ink(3, "#d5dee9") });
    d("rect", { x: 272, y: 60, width: 34, height: 20, rx: 2, style: ink(2, "#cfe3ff") });
    d("path", { d: "M316 116 C338 116 326 152 342 152", style: { fill: "none", stroke: "var(--ink)", "stroke-width": 5, "stroke-linecap": "round" } });
    d("path", { d: "M328 188 L328 156 Q332 140 350 136 L374 114 L416 114 L430 136 Q434 140 434 156 L434 188 Z", style: ink(3, "#c9d3df") });
    d("path", { d: "M364 134 L379 120 L412 120 L422 134 Z", style: ink(2, "#9fb4cc") });
    for (const x of [352, 412]) d("circle", { cx: x, cy: 187, r: 11, style: ink(3, "var(--ink-2)") });
    const say = (text, x, y, anchor = "start", cls = "t-val") => label(words, text, { x, y, size: 21, anchor, cls });
    say(`${amps} A, ${inputs.charger.volts} V`, 428, 28, "end", "t-name");
    say(reveal ? `${breaker} A breaker` : "Breaker: ?", 12, 28, "start", "t-name");
    if (reveal) {
      say(gauge(size), 180, 136, "middle");
      say(smallWire ? "too small" : METAL[inputs.material], 180, 161, "middle");
    } else say("Wire: ?", 180, 136, "middle");
    if (!reveal) return;
    // One amp scale: what the plate says, the quarter more that counts, and the breaker's line.
    const need = Number(counted(result).replace(/,/g, "")), top = Math.max(100, need, breaker) * 1.08, px = (v) => 12 + (416 * v) / top;
    const part = (from, to, fill) => { if (to > from) d("rect", { x: px(from), y: 218, width: px(to) - px(from), height: 26, style: { fill } }); };
    d("rect", { x: 12, y: 216, width: 416, height: 30, style: { fill: "var(--grid-2)", stroke: "var(--ink)", "stroke-width": 2 } });
    part(0, amps, "color-mix(in srgb, var(--ink) 62%, var(--sheet))");
    part(amps, need, "var(--amber)");
    part(breaker, need, "var(--fail)");
    d("line", { x1: px(breaker), y1: 206, x2: px(breaker), y2: 256, style: { stroke: "var(--ink)", "stroke-width": 5 } });
    say(`${amps} A all day counts as ${whole(counted(result))} A`, 12, 282);
  };
}

// ---------- the job ----------

function job(a) {
  return {
    charger: { kind: "level 2", phase: 1, volts: a.volts, nameplate_input_amps: a.amps },
    connection: a.hookup, material: a.metal, terminals_75c: a.marked === "yes" ? "yes" : "no", only_outlet_on_circuit: "yes",
    ...(a.breaker !== NONE ? { breaker_amps: a.breaker } : {}),
    ...(a.wire !== NONE ? { wire_size: a.wire } : {}),
  };
}

export default {
  steps: ["Guess", "Try it", "Your job"],
  terms: {
    hardwired: "wired straight into the charger's lugs, with no plug and no outlet.",
    GFCI: "protection that trips fast when current leaks to ground, before it can hurt somebody.",
    "75°C": "how hot the lugs are rated to run. It's printed on breakers and lugs, sometimes as 60/75°C.",
    "high leg": "on some 240 volt three-phase services, the one hot that reads about 208 volts to ground. It's usually marked orange.",
    input: "what the charger pulls from the building. The output is what it gives the car.",
  },
  picture: { view: VIEW, build, describe: (i) => `A panel feeding one ${i.charger.nameplate_input_amps} amp, ${i.charger.volts} volt car charger on its own circuit, ${i.connection === "hardwired" ? "hardwired" : "on a receptacle"}, with a car plugged in.` },
  against: (result) => `The load counts as ${whole(counted(result))} A, so the breaker has to be at least ${breakerOf(result)} A.`,

  guess: {
    title: "What breaker for this charger?",
    say: (i) => [`You're wiring one [hardwired] car charger at ${i.charger.volts} volts. The plate says it pulls ${i.charger.nameplate_input_amps} A.`,
      "Cars sit on it for hours at a time."],
    ask: "What's the smallest breaker you can use?",
    choices: [50, 60, 100].map((v) => ({ label: `${v} A`, right: (r) => breakerOf(r) === v })),
    right: (r) => `Right. It takes ${article(breakerOf(r))} A breaker.`,
    wrong: (r) => `It takes ${article(breakerOf(r))} A breaker.`,
    why: (r) => `A load that runs three hours or more is counted a quarter bigger. This one counts as ${whole(counted(r))} A. A breaker cut too close runs hot and trips.`,
    next: "Next: change the charger",
  },

  turn: {
    title: "Now change the charger",
    say: () => ["Tap + for a bigger charger. Watch the breaker and the wire step up with it."],
    unit: "step", less: "Smaller charger", more: "Bigger charger",
    values: [16, 24, 32, 40, 48, 64, 80],
    get: (i) => i.charger.nameplate_input_amps,
    set: (i, v) => { i.charger.nameplate_input_amps = v; return i; },
    label: () => "A charger",
    under: (r) => [`That takes ${article(breakerOf(r))} A breaker and ${wireOf(r)} wire.` + (needsDisconnect(r) ? " Over 60 A, it also needs a disconnect you can lock off." : "")],
    next: "Next: your job",
  },

  questions: [
    { id: "volts", short: "Voltage", title: "What voltage does the charger run on?", few: true,
      where: "Read the panel's label or measure hot to hot. This is for a single-phase charger on its own circuit. DC fast, three-phase, or two chargers sharing one circuit? Tap “Show everything”.",
      options: () => [{ value: 208, label: "208 V", note: "From a 208Y/120 panel. Most commercial jobs" }, { value: 240, label: "240 V", note: "From a 120/240 panel" }] },
    { id: "amps", short: "Charger", title: "How many amps does it pull?",
      where: "On the charger's plate, find the [input] amps at your voltage. Kilowatts and output amps are different numbers. If yours isn't here, tap “Show everything”.",
      show: { say: "On a plate it reads like this: ", parts: ["INPUT 208/240 V 1Ø ", "48 A", " · OUTPUT 48 A MAX"], mark: 1 },
      options: () => AMPS.map((v) => ({ value: v, label: `${v} A` })) },
    { id: "hookup", short: "Hookup", title: "Is it hardwired or plugged in?", few: true,
      where: "The print or the charger's instructions say. If you're not sure, ask before you rough it in.",
      options: () => [{ value: "hardwired", label: "Hardwired" }, { value: "receptacle", label: "Plugs into an outlet", told: "Outlet" }] },
    { id: "metal", short: "Metal", title: "Copper or aluminum wire?", few: true,
      where: "The jacket says CU or AL. If it isn't bought yet, check the spec. Some charger lugs take copper only.",
      options: () => [{ value: "cu", label: "Copper" }, { value: "al", label: "Aluminum" }] },
    { id: "marked", short: "Lugs", title: "Are both ends marked 75°C?", few: true,
      where: "Look for [75°C] on the breaker and on the charger's lugs or in its instructions. Both have to say it.",
      options: () => [{ value: "yes", label: "Yes, both" }, { value: UNKNOWN, label: "No, or I don't know", note: "The wire gets sized for cooler lugs. That's the safe side", told: "Not sure" }] },
    { id: "breaker", short: "Breaker", title: "Is the breaker already picked?",
      where: "The number is on the breaker's handle, or in the panel schedule.",
      options: () => [{ value: NONE, label: "No. Tell me what I need", told: "Not picked", wide: true }, ...BREAKERS.map((v) => ({ value: v, label: `${v} A` }))] },
    { id: "wire", short: "Wire", title: "Is the wire already picked?",
      where: "Read the size off the jacket, or the print. That's the hots, not the ground.",
      options: (a) => [{ value: NONE, label: "No. Tell me what I need", told: "Not picked", wide: true },
        ...WIRES.filter((v) => a.metal === "cu" || v !== "14").map((v) => ({ value: v, label: gauge(v) }))] },
  ],

  run: async (a) => job(a),

  outcome(result, a) {
    const min = breakerOf(result), minWire = wireOf(result), theirs = withTheirs(result);
    const breakerBad = checkOf(result, "Breaker ").state === "fail";
    const wireBad = checkOf(result, "Wire ").state === "fail" || isProtected(result).state === "fail";
    const states = (result.checks || []).map((c) => c.state);
    const mine = a.wire === NONE ? "" : `${gauge(a.wire)} ${METAL[a.metal]}`;
    const plug = a.hookup === "receptacle", gfci = plug ? ", with GFCI" : "";
    const extras = [
      ...(needsDisconnect(result) ? ["It also needs a disconnect that can be locked off, where you can get to it."] : []),
      ...(a.volts === 240 && !needsDisconnect(result) ? ["If this comes off a panel with a [high leg], it may need a disconnect too. Ask your foreman."] : []),
      ...(plug ? ["Every outlet for charging cars has to have [GFCI] protection. Look for a TEST button on the breaker. No GFCI means it isn't ready to use."] : []),
    ];
    if (states.includes("fail")) {
      const todo = [];
      if (breakerBad) todo.push(`It has to be at least ${min} A for this charger.`);
      if (wireBad) todo.push(`The wire has to be at least ${breakerBad ? minWire : theirs.wire}${!breakerBad && a.breaker !== NONE ? ` on ${article(a.breaker)} A breaker` : ""}.`);
      const wire = sizeIn(breakerBad ? minWire : theirs.wire);
      const lead = breakerBad && wireBad ? "That breaker and that wire are both too small." : breakerBad ? `Your ${a.breaker} A breaker is too small.`
        : a.breaker === NONE ? `Your ${mine} is too small.` : `Your ${mine} is too small for that breaker.`;
      const answers = { ...(breakerBad ? { breaker: min } : {}), ...(wireBad ? { wire } : {}) };
      const parts = [breakerBad ? `${min} A` : "", wireBad ? gauge(wire) : ""].filter(Boolean);
      return { good: false, lead, todo: [...todo, ...extras], next: { label: `Try ${parts.join(" and ")}`, answers } };
    }
    if (states.includes("marginal")) {
      return { good: false, lead: "Don't put this one on a plug yet.", next: { label: "Hardwire it instead", answers: { hookup: "hardwired" } }, todo: [
        "Outlets are for smaller chargers. One this size is normally hardwired. To plug it in, the charger's instructions and your inspector both have to allow it.",
        `Either way it takes at least ${article(min)} A breaker and ${minWire}.`, ...extras] };
    }
    const bigger = a.breaker !== NONE && a.breaker > min, upsized = mine && a.wire !== sizeIn(theirs.wire);
    const ground = `The ground is ${theirs.ground}.${upsized ? " Your hots are bigger than they have to be, so the ground may have to go up too (250.122(B)). Ask your foreman." : ""}`;
    const manual = bigger ? "Read the charger's instructions before you use that breaker. Many list a largest size." : "Read the charger's instructions too. If they call for a bigger breaker, they win.";
    if (a.breaker === NONE && a.wire === NONE) {
      return { good: false, lead: `You need at least ${article(min)} A breaker${gfci} and ${minWire}.`, todo: [ground, ...extras, manual] };
    }
    const lead = a.breaker === NONE ? `Your ${mine} works, on ${article(min)} A breaker${gfci}.` : mine ? `Your ${a.breaker} A breaker and ${mine} work${plug ? ", if the breaker is GFCI" : ""}.` : `Your ${a.breaker} A breaker works${plug ? " if it's GFCI" : ""}. Pull ${theirs.wire}.`;
    return { good: true, lead, todo: [ground, ...extras, manual] };
  },

  counted: (a) => [`Counted at the full amps on the plate, on a circuit with nothing else on it. A charger turned down and locked at a lower setting may count for less: tap “See all the work”.` +
    `${a.marked === "yes" ? "" : " The wire is sized for lugs that aren't marked 75°C."} Heat, long runs and other circuits in the pipe aren't counted. They can make the wire bigger.`],

  more: [
    { text: "Heat. A hot roof, or other circuits in the pipe, can mean bigger wire.", href: "card.html?card=08", link: "Wire derating, card 08" },
    { text: "Whether the service can carry the charger at all.", href: "card.html?card=EV%201", link: "Chargers on your service, card EV 1" },
    { text: "A long run. Voltage drop can mean bigger wire." },
    { text: "The charger's instructions and your inspector have the last word." },
  ],

  // A made-up job, for someone with none in front of them. tests/test_walks.py answers it from what is found.
  practice: {
    say: "Somebody already ran a circuit for a charger. You're checking it before it's turned on.",
    found: {
      volts: "Hot to hot, it reads 240.",
      amps: "The plate says INPUT 208/240 V 1Ø 32 A.",
      hookup: "The print says hardwired.",
      metal: "The jacket says CU.",
      marked: "The breaker says 75°C, and so do the charger's instructions.",
      breaker: "The handle says 40.",
      wire: "The jacket says 10 AWG.",
    },
    answers: { volts: 240, amps: 32, hookup: "hardwired", metal: "cu", marked: "yes", breaker: 40, wire: "10" },
  },
};
