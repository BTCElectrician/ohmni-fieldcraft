// The walk-through for card 05, motor start voltage dip. Words and pixels only: every figure named here is an
// input or is read from the motor-start tool's own result (tests/test_walks.py runs each step and choice).

import { svg, group, clear, label, gauge, num } from "../kit/stage.js";
import { motorBody, draw, ink } from "../kit/thumb.js";

// A transformer's rated secondary amps by its size, as they are printed on nameplates, rounded down: fewer rated
// amps makes the dip read a little high, the safe side. Written out, not worked out.
const RATED = {
  208: { 15: 41, 30: 83, 45: 124, 75: 208, 112.5: 312, 150: 416, 225: 624, 300: 832, 500: 1387, 750: 2081, 1000: 2775, 1500: 4163, 2000: 5551, 2500: 6939 },
  240: { 15: 36, 30: 72, 45: 108, 75: 180, 112.5: 270, 150: 360, 225: 541, 300: 721, 500: 1202, 750: 1804, 1000: 2405, 1500: 3608, 2000: 4811, 2500: 6014 },
  480: { 15: 18, 30: 36, 45: 54, 75: 90, 112.5: 135, 150: 180, 225: 270, 300: 360, 500: 601, 750: 902, 1000: 1202, 1500: 1804, 2000: 2405, 2500: 3007 },
};
const TYPE = "type";         // the size isn't listed: type the amps instead
const NONE = "none";         // nobody has set a limit

const dip = (text) => num(text, { digits: 2 });
const answer = (result) => result.answer || {};
const broke = (result) => answer(result).estimate_at_least_100_percent === true;
const most = (result) => dip(answer(result).motor_current_falling_drop_percent);
const quick = (result) => (broke(result) ? "goes past 100%" : `says ${dip(answer(result).estimated_drop_percent)}%`);
const limitOf = (inputs) => (inputs.limit_percent == null ? null : String(inputs.limit_percent));

const VIEW = [0, 0, 440, 300];
const LIGHT = "#ffe7a8";
function build(root) {
  const art = group(root, {}), words = group(root, {});
  return ({ inputs, result, reveal }) => {
    clear(art); clear(words);
    const d = draw(art);
    const say = (text, o) => label(words, text, { size: 21, cls: "t-val", ...o });
    // One room split down the middle: as it runs, and while the motor starts. Dimmer is a picture of the dip.
    const left = Math.max(0, 1 - Number(answer(result).motor_current_falling_drop_percent) / 100);
    d("rect", { x: 10, y: 8, width: 420, height: 122, rx: 4, style: { fill: "var(--night)" } });
    for (const side of [0, 1]) {
      const bright = side && reveal ? left * left : 1;
      for (const k of [0, 1, 2]) {
        const x = 10 + side * 210 + 40 + k * 65;
        d("path", { d: `M${x - 12} 50 L${x + 12} 50 L${x + 31} 130 L${x - 31} 130 Z`, style: { fill: LIGHT, opacity: 0.8 * bright } });
        d("rect", { x: x - 16, y: 42, width: 32, height: 8, style: { fill: `color-mix(in srgb, ${LIGHT} ${Math.round(100 * bright)}%, var(--night-ink-2))` } });
      }
    }
    d("line", { x1: 220, y1: 8, x2: 220, y2: 130, style: { stroke: "var(--sheet)", "stroke-width": 5 } });
    for (const [x, text] of [[115, "Running"], [325, "Motor starting"]]) {
      say(text, { x, y: 33, anchor: "middle", cls: "t-name" }).style.setProperty("fill", "var(--night-ink)");
    }
    // The rush: one band from the transformer to the motor, thicker for more amps against what the transformer is rated.
    const times = Number(inputs.locked_rotor_current_a) / Number(inputs.transformer_secondary_rated_current_a);
    const band = 5 + 15 * Math.min(1, times / 5);
    d("line", { x1: 136, y1: 190, x2: 290, y2: 190, style: { stroke: "var(--ink)", "stroke-width": band + 4 } });
    d("line", { x1: 136, y1: 190, x2: 290, y2: 190, style: { stroke: "var(--amber)", "stroke-width": band } });
    d("rect", { x: 12, y: 148, width: 126, height: 84, rx: 3, style: ink(3, "#c9d3df") });
    d("rect", { x: 21, y: 157, width: 108, height: 66, rx: 2, style: ink(1.6, "#fff") });
    motorBody(art, { x: 344, y: 196, s: 0.68 });
    say(`${num(inputs.transformer_secondary_rated_current_a, { digits: 1 })} A`, { x: 75, y: 184, anchor: "middle", max: 100 });
    say(`${num(inputs.transformer_impedance_percent, { digits: 2 })}% Z`, { x: 75, y: 212, anchor: "middle", max: 100 });
    say(`${num(inputs.locked_rotor_current_a, { digits: 1 })} A`, { x: 212, y: 170, anchor: "middle", max: 130 });
    say("to start", { x: 212, y: 224, anchor: "middle" });
    if (!reveal) return;
    const have = Number(answer(result).motor_current_falling_drop_percent), limit = limitOf(inputs);
    const top = Math.max(have, Number(limit || 0));
    gauge(art, { x: 12, y: 248, w: 416, h: 18 }).update({ value: have, limit: limit === null ? NaN : Number(limit), scale: top * 1.2, state: answer(result).limit_state || "none" });
    say(`Dip ${most(result)}%`, { x: 12, y: 293 });
    say(limit === null ? "No limit given" : `Limit ${limit}%`, { x: 428, y: 293, anchor: "end" });
  };
}

export default {
  steps: ["Guess", "Try it", "Your job"],
  terms: {
    impedance: "how much voltage the transformer loses inside itself at its full rated amps. It is on the nameplate as %Z or IMP.",
    "locked-rotor amps": "what the motor pulls at the first instant, before the shaft turns. Also written LRA. It is several times the running amps.",
    dip: "the voltage drops for a moment, then comes back when the motor is up to speed.",
    contactors: "the big relays that turn motors and lights on. They can let go when the voltage dips too far.",
    "soft starter": "a box that brings a motor up gently, so it pulls fewer amps as it starts.",
    kVA: "the transformer's size. It is the biggest number on its nameplate.",
    secondary: "the side the power comes out of, marked SEC or LV.",
  },
  picture: { view: VIEW, build, describe: (i) => `A transformer rated ${num(i.transformer_secondary_rated_current_a, { digits: 1 })} amps at ${num(i.transformer_impedance_percent, { digits: 2 })} percent impedance feeds a room's lights and a motor that pulls ${num(i.locked_rotor_current_a, { digits: 1 })} amps to start.` },
  against: (result, inputs) => `${limitOf(inputs) === null ? "Nobody has set a limit." : `The limit is ${limitOf(inputs)}%.`} The quick rule, which reads higher, ${quick(result)}.`,

  guess: {
    title: "Will the lights dip too far?",
    say: (i) => [`A chiller and the lights share one transformer. It's rated ${i.transformer_secondary_rated_current_a} A, with ${i.transformer_impedance_percent}% [impedance].`,
      `The chiller pulls ${i.locked_rotor_current_a} A for a moment when it starts. The engineer allows a ${i.limit_percent}% [dip].`],
    ask: "Does the dip stay within the limit?",
    yes: "Yes, it stays within", no: "No, it dips more",
    right: "Right. It dips more than the engineer allows.",
    wrong: "It dips more than the engineer allows.",
    why: (result, i) => `The ${i.transformer_impedance_percent}% is what the transformer loses at its full ${i.transformer_secondary_rated_current_a} A. This motor starts on more than twice ` +
      "that, so it loses about twice as much. The lights blink, and [contactors] can drop out.",
    next: "Next: calm the start",
  },

  turn: {
    title: "Now hold the start down",
    say: () => ["A [soft starter] lets the motor pull fewer amps as it starts. Tap − and watch the dip shrink."],
    unit: "step", less: "Fewer starting amps", more: "More starting amps",
    values: [300, 350, 400, 450, 500, 550, 600, 650, 700, 800],
    get: (i) => i.locked_rotor_current_a,
    set: (i, v) => { i.locked_rotor_current_a = String(v); return i; },
    show: (v) => num(v),
    label: () => "A to start",
    over: () => ["Over the limit. Fewer starting amps would help. So would a bigger transformer."],
    under: (result) => [answer(result).limit_state === "marginal"
      ? "Close. This figure is under the limit, but the quick rule is over it. The engineer has to settle that one."
      : "Within the limit both ways. The motor still has to be able to start its load on that many amps, so ask the maker."],
    fix: (i) => ({ label: "Hold it to 500 A", inputs: { ...i, locked_rotor_current_a: "500" }, after: "Same motor, held to 500 A at the start." }),
    next: "Next: your job",
  },

  questions: [
    { id: "how", short: "Starting", title: "How does your motor start?", few: true,
      where: "Look at what feeds it, or the motor schedule. On a drive (VFD)? Stop here. A drive ramps up without this rush, so this card doesn't fit.",
      options: () => [{ value: "across", label: "Straight on", note: "A plain starter or contactor. Also written across the line", told: "Straight on" },
        { value: "soft", label: "A soft starter", note: "Or wye-delta, or another reduced-voltage starter", told: "Reduced voltage" },
        { value: "unsure", label: "I'm not sure", note: "Counted as straight on, the safe side", told: "Not sure" }] },
    { id: "lra", short: "Starting amps", title: "How many amps does it pull to start?", when: (a) => a.how !== "soft",
      where: "You want the [locked-rotor amps], at the voltage it runs on. Read LRA off the nameplate or the maker's data. Never use the running amps (FLA or RLA). " +
        "No LRA? Ask the maker. For a design B, C or D motor, NEC Table 430.251(B) lists the most it should pull.",
      show: { say: "On a nameplate it reads like this: ", parts: ["460 V · RLA 85 · ", "LRA 510"], mark: 1 },
      fields: () => [{ id: "amps", label: "Locked-rotor amps", unit: "A", min: 5, max: 10000 }] },
    { id: "held", short: "Starting amps", title: "How many amps does the starter let through?", when: (a) => a.how === "soft",
      where: "The most amps on the line side while it starts. It's on the start-up sheet or in the starter maker's data. If it's set as a percent, ask whoever set it for the amps.",
      fields: () => [{ id: "amps", label: "Most amps at the start", unit: "A", min: 5, max: 10000 }] },
    { id: "volts", short: "Transformer", title: "What comes out of the transformer?", few: true,
      where: "The [secondary] side of the transformer that feeds this motor. It's on the nameplate and the one-line.",
      options: () => [{ value: 208, label: "208 V three-phase", note: "Also written 208Y/120" }, { value: 480, label: "480 V three-phase", note: "Also written 480Y/277" },
        { value: 240, label: "240 V three-phase" }, { value: TYPE, label: "Something else", note: "Single-phase, 600 V, or not sure" }] },
    { id: "kva", short: "Size", title: "How big is the transformer?", when: (a) => a.volts in RATED,
      where: "Read the [kVA] off the nameplate or the one-line. Read it twice: 150 and 1500 look alike.",
      options: (a) => [...Object.entries(RATED[a.volts]).map(([kva, amps]) => ({ value: Number(kva), label: num(kva, { digits: 1 }), note: `${num(amps)}\u00a0A`, told: `${num(kva, { digits: 1 })} kVA, ${num(amps)} A` }))
        .sort((x, y) => x.value - y.value), { value: TYPE, label: "Not listed", told: "Not listed" }] },
    { id: "rated", short: "Rated amps", title: "What is the transformer rated for?", when: (a) => a.volts === TYPE || a.kva === TYPE,
      where: "The full-load amps on the [secondary] side. Look for SEC AMPS or LV AMPS on the nameplate. If it isn't there, ask your foreman to work it out from the [kVA].",
      fields: () => [{ id: "amps", label: "Rated amps, secondary", unit: "A", min: 10, max: 8000 }] },
    { id: "z", short: "Impedance", title: "What is its impedance?",
      where: "The [impedance] is on the nameplate as %Z or IMP, usually between 1 and 6. If you can't read it, stop and get it.",
      show: { say: "On a nameplate it reads like this: ", parts: ["KVA 300 · 3 PH · SEC 208Y/120 · ", "%Z 5.0"], mark: 1 },
      fields: () => [{ id: "z", label: "Impedance", unit: "%", min: 0.8, max: 15 }] },
    { id: "limit", short: "Limit", title: "How much dip does the job allow?",
      where: "The engineer sets this. Look in the motor or electrical spec for voltage dip or voltage drop on motor starting. There's no one code number for it.",
      fields: () => [{ id: "percent", label: "Most dip allowed", unit: "%", min: 1, max: 50 }],
      options: () => [{ value: NONE, label: "Nobody has told me", told: "Not given" }] },
  ],

  async run(a) {
    const listed = a.volts !== TYPE && a.kva !== TYPE;
    return {
      scenario_id: "my-motor-start",
      locked_rotor_current_a: String((a.how === "soft" ? a.held : a.lra).amps),
      transformer_secondary_rated_current_a: String(listed ? RATED[a.volts][a.kva] : a.rated.amps),
      transformer_impedance_percent: String(a.z.z),
      locked_rotor_source_ref: a.how === "soft" ? "Most amps the starter lets through, as given in the walk-through" : "Locked-rotor amps, as given in the walk-through",
      transformer_source_ref: listed ? `Nameplate ${a.kva} kVA at ${a.volts} V three-phase and its impedance, as given in the walk-through` : "Rated secondary amps and impedance, as given in the walk-through",
      ...(a.limit === NONE ? {} : { limit_percent: String(a.limit.percent), limit_source_ref: "The job's limit, as given in the walk-through" }),
    };
  },

  outcome(result, a) {
    const state = answer(result).limit_state;
    if (state === "pass") {
      return { good: true, lead: "The transformer holds the dip within your limit.",
        todo: ["That's the transformer's share. The wire to the motor and the utility add to it, so tell the engineer if it's close."] };
    }
    if (broke(result)) {
      return { good: false, lead: state === "fail" ? "This motor is far too big for this transformer." : "This motor looks far too big for this transformer.",
        todo: ["Read the starting amps and the transformer's size again. If they're right, stop and take it to the engineer."] };
    }
    if (state === "fail") {
      return { good: false, lead: "The voltage dips more than your job allows.",
        todo: [`Take this to the engineer before anybody starts it. A full study can come out lower.`,
          a.how === "soft" ? "If it holds, the fix is usually a bigger transformer, or its own." : "If it holds, the usual fix is a [soft starter], a bigger transformer, or its own transformer."] };
    }
    if (state === "marginal") {
      return { good: false, lead: "It's too close to call.",
        todo: ["This figure is within your limit, but the quick rule is over it. The engineer can settle it with the motor's and the transformer's full data."] };
    }
    return { good: false, lead: "There's no limit to hold it to yet.",
      todo: ["Ask the engineer how much [dip] the job allows while this motor starts. Then come back and change that answer."] };
  },

  counted: (a) => ["Two figures are used. The quick rule keeps the starting amps the same all the way down, so it reads higher. The big number lets them fall as the voltage falls. A pass needs both.",
    `Only the transformer is counted. The utility, the wire to the motor and other motors running would all add to the dip.${a.how === "unsure" ? " The motor is counted as started straight on." : ""}` +
    (a.volts !== TYPE && a.kva !== TYPE ? " The transformer's amps come from its kVA, rounded down." : "")],

  more: [
    { text: "The wire to the motor. A long run drops more voltage while it starts." },
    { text: "What else is on this transformer. Drives, controls and contactors can drop out before the lights bother anyone." },
    { text: "The motor's own breaker, wire and overload.", href: "card.html?card=07", link: "Motor branch circuit, card 07" },
    { text: "The engineer's motor-starting study has the last word." },
  ],

  // A made-up job, for someone with none in front of them. tests/test_walks.py answers it from what is found.
  practice: {
    say: "A new 25 hp pump shares a transformer with the lights, and the owner doesn't want them to blink.",
    found: {
      how: "A plain starter. It throws the motor straight on the line.",
      lra: "The nameplate says RLA 34, LRA 183.",
      volts: "The nameplate says SEC 480Y/277, 3 PH.",
      kva: "The nameplate says KVA 150.",
      z: "The nameplate says %Z 4.5.",
      limit: "The motor spec says voltage dip on starting, 10% max.",
    },
    answers: { how: "across", lra: { amps: 183 }, volts: 480, kva: 150, z: { z: 4.5 }, limit: { percent: 10 } },
  },
};
