// The second job: feed the panel the fan hangs on. The load, the transformer, the dip when the fan starts, and what a
// short would push through the panel. Words only; job.js runs the screens and panel.json holds every figure.

import { chain } from "./scene.js";
import { table } from "./job.js";
import loadGuide from "../guides/commercial-addition.js";
import sizeGuide from "../guides/transformer-capacity.js";
import dipGuide from "../guides/motor-start.js";
import shortGuide from "../guides/fault-current.js";

const hp = (size) => `${size === "7.5" ? "7-1/2" : size} hp`;
const group = (job) => job.result.answer.alternatives[0].boundaries[0].motor_group;
const short2 = (v) => String(Math.round(Number(v) * 100) / 100);
const dipOf = (job) => Number(job.result.answer.motor_current_falling_drop_percent).toFixed(2);
const dutyOf = (job) => /([\d,]+) A line-to-ground duty/.exec(job.result.checks[0].name)[1];
const pieces = (f, answers) => [
  { is: "transformer", name: `Transformer, ${answers ? f.size : "?"} kVA`, what: "480 volts to 208" },
  { is: "panel", name: `Panel ${f.name}`, what: answers ? `${f.load} amps with it on` : `${f.now} kVA now` },
  { is: "motor", name: `New ${hp(f.new)} fan`, what: `${f.own} amps in the table` },
];

function questions(data) {
  const f = data.facts;
  const [big, small] = f.wasAmps;
  return {
    load: {
      card: "04", title: "What does the fan add to the panel?", guide: loadGuide, job: data.add,
      say: [`Your fan hangs on panel ${f.name}. Two motors already run there, ${hp(f.was[0])} and ${hp(f.was[1])}, along with other loads. All of it comes to ${f.now} [kVA].`,
        `The motor table gives your fan ${f.own} amps. You sized its own wire for ${f.branch}.`],
      ask: "How many amps does the fan add to the wires that feed the panel?",
      choices: [{ label: `${f.own} amps` }, { label: `${f.added} amps` }, { label: `${f.branch} amps` }], right: 1,
      answer: [`A little more than that. It adds ${f.added}.`, `Right. It adds ${f.added}.`, `Less than that. It adds ${f.added}.`],
      why: ["Where motors share a feeder, only the biggest one gets the extra 25 percent. The rest count at the table's amps.",
        `The ${hp(f.was[0])} had that 25 percent. Now your fan is the biggest, so it moves to the fan. The motors go from ${f.before} amps to ${f.after}. The whole panel goes to ${f.kva} kVA.`],
      math: [["Motors before", `${big} × 1.25 + ${small}`, `${f.before} A`, "430.24"], ["Motors after", `${f.own} × 1.25 + ${big} + ${small}`, `${f.after} A`, "430.24"],
        ["What the fan adds", `${f.after} − ${f.before}`, `${f.added} A`], ["The whole panel", `1.732 × 208 × ${f.added} ÷ 1,000 + ${f.now}`, `${f.kva} kVA`]],
      turn: {
        title: "Now change the new motor", say: "Tap + and − for other sizes. Watch which motor gets the extra 25 percent.", values: ["3", "5", "7.5", "10", "15", "20"], from: "10",
        label: () => "hp, new motor", show: (v) => (v === "7.5" ? "7-1/2" : v), less: "Smaller motor", more: "Bigger motor", job: (v) => data.adds[v],
        head: (job) => `It adds ${short2(group(job).delta_required_a)} amps.`,
        text: (job) => (Number(group(job).after_largest_motor_a) > Number(group(job).before_largest_motor_a) ? "The new motor is the biggest now, so the extra 25 percent moved to it."
          : `The old ${hp(f.was[0])} still has the extra 25 percent, so the new motor adds only its own amps.`),
      },
    },
    size: {
      card: "01", next: "the transformer", title: "What size transformer?", guide: sizeGuide, job: data.size,
      say: [`A [transformer] feeds ${f.name}. It takes 480 volts in and puts 208 out. With the fan on, the panel pulls ${f.load} amps on three phases.`],
      ask: "What's the smallest size that carries it?",
      choices: ["45", "75", "150"].map((s) => ({ label: `${s} kVA` })), right: 1,
      answer: [`Too small. It takes the ${f.size}.`, `Right. It takes the ${f.size}.`, `That's twice what you need. It takes the ${f.size}.`],
      why: [`Volts times amps isn't enough on three phases. You also multiply by 1.732. That's ${f.kva} kVA, and the next common size up is ${f.size}.`,
        "Leave out the 1.732 and you order the 45. Use 480 volts with the 208 volt amps and you order the 150."],
      math: [["The load", `1.732 × 208 × ${f.load} ÷ 1,000`, `${f.kva} kVA`], ["Common sizes", "30, 45, 75, 112.5", `${f.size} kVA`], [`What ${f.size} kVA puts out at 208 volts`, `${f.size} × 1,000 ÷ (1.732 × 208)`, `${f.rated} A`]],
      turn: {
        title: "Now change the load", say: sizeGuide.turn.say()[0], values: Object.keys(data.sizes).sort((a, b) => a - b), from: f.load, label: () => "amps of load", less: "Smaller load", more: "Bigger load",
        job: (v) => data.sizes[v], head: (job) => `It takes the ${job.result.answer.candidate_kva} kVA.`, text: (job) => sizeGuide.turn.under(job.result, job.inputs)[0],
      },
    },
    dip: {
      card: "05", next: "the dip", title: "Will the lights dip too far?", guide: dipGuide, job: data.dip,
      say: [`When your fan starts, it grabs ${f.lra} amps for a moment. The lights on ${f.name} share its transformer.`,
        `The ${f.size} kVA is good for ${f.rated} amps, and its tag says ${f.z}% [impedance]. The engineer allows a ${f.limit}% [dip].`],
      ask: `Does the dip stay within ${f.limit}%?`,
      choices: [{ label: "Yes, it stays within" }, { label: "No, it dips more" }], right: 0,
      answer: [`Right, but not by much. It's ${f.dip}%.`, `It stays within, but not by much. It's ${f.dip}%.`],
      why: [`The ${f.z}% is about what the transformer loses inside itself when a motor pulls its full ${f.rated} amps to start. Your fan pulls a little less than that, so it loses a little less.`,
        "That's only the transformer's share. The wire and the utility lose some too, so a number this close goes to the engineer."],
      math: [[`Starting amps, ${hp(f.new)} at 208 volts`, "", `${f.lra} A`, "Table 430.251(B)"], ["The quick rule", `${f.lra} ÷ ${f.rated} × ${f.z}%`, `${f.quick}%`],
        ["With the motor's amps falling as the volts do", `${f.quick} ÷ (1 + ${f.quick} ÷ 100)`, `${f.dip}%`]],
      turn: {
        title: "Now start more than one", say: `Say ${f.name} has three fans like yours, and after a power outage they all start together. Tap +.`, values: [1, 2, 3],
        label: (n) => (n === 1 ? "fan starting" : "fans starting at once"), less: "One fan fewer", more: "One fan more", job: (n) => data.dips[n],
        ok: (job) => job.result.answer.limit_state !== "fail", head: (job) => `The dip is ${dipOf(job)}%.`,
        text: (job, ok) => (ok ? "Within the limit." : `Over the ${f.limit}% limit. The lights blink, and [contactors] can drop out. Start them one at a time and each dip is back to ${f.dip}%.`),
      },
    },
    short: {
      card: "09", next: "a short circuit", title: "Can this panel stop a short?", guide: shortGuide, job: data.short,
      say: [`${f.name} is 25 feet from the ${f.size} kVA transformer, on 4/0 copper. Its breakers have an [interrupting rating] of ${f.rating} amps.`,
        "If a hot shorts out at that panel, thousands of amps rush in for an instant."],
      ask: "Can those breakers stop it?",
      choices: [{ label: "Yes, they can" }, { label: "No, they can't" }], right: 0,
      answer: ["Right. They have about twice what they need.", "They can. They have about twice what they need."],
      why: [`Worked out on the safe side, a short there comes to ${f.short} amps. The breakers can stop ${f.rating}.`,
        "This number isn't the load. It's [fault current]: everything the transformer can push into a dead short. A breaker asked to stop more than its rating can blow apart, so every panel gets this check."],
      math: [["Full-load amps", `${f.size} × 1,000 ÷ (1.732 × 208)`, `${f.rated} A`], ["The transformer and 25 feet of 4/0 hold it back", "worked with the ohms of each", `${f.short} A`], ["What the breakers can stop", "", `${f.rating} A`]],
      turn: {
        title: "Now put in a bigger transformer", say: `Next year somebody wants more power and swaps the transformer. ${f.name} stays where it is. Tap +.`, values: ["75", "112.5", "150", "225", "300"],
        label: () => "kVA transformer", less: "Smaller transformer", more: "Bigger transformer", job: (v) => data.shorts[v],
        head: (job) => `${dutyOf(job)} amps. They stop ${f.rating}.`,
        text: (job, ok) => (!ok ? "More than those breakers can stop. A bigger transformer can mean new panels too." : job.result.checks[0].state === "marginal"
          ? "Under the rating, but too close to trust. The engineer has to confirm it." : "Those breakers can still stop it."),
      },
    },
  };
}

function done(data) {
  const f = data.facts;
  return {
    title: `${f.name} is fed.`, lede: "You worked from one fan back to the transformer. Here's where each number came from.",
    draw: (node) => chain(node, [{ is: "transformer", name: `Transformer, ${f.size} kVA`, what: "480 volts to 208" }, { is: "breaker", name: "Breakers that can stop", what: `${f.rating} amps` },
      { is: "panel", name: `Panel ${f.name}`, what: `${f.load} amps, ${f.kva} kVA` }, { is: "motor", name: `Your ${hp(f.new)} fan`, what: `adds ${f.added} amps` }]),
    from: [["Load", `${f.kva} kVA`, `${f.now} before, and the fan adds ${f.added} amps.`], ["Transformer", `${f.size} kVA`, `The next common size up from ${f.kva}.`],
      ["Start dip", `${f.dip}%`, `The fan grabs ${f.lra} amps to start. The engineer allows ${f.limit}%.`], ["Short circuit", `${f.short} A`, `The panel's breakers can stop ${f.rating}.`]],
    note: "Not covered here: the feeder's own wire and breakers, and grounding the transformer.",
  };
}

function solo(data) {
  const sizes = Object.keys(data.rated).sort((a, b) => a - b);
  return {
    first: "Now do one on your own", again: "Here's another panel", all: "You got the whole panel.", more: "Try another panel",
    cells: [["added", "It adds"], ["size", "Transformer"], ["dip", "Dip"]],
    book: () => [table(["Motor", "Amps", "To start"], Object.entries(data.motors).map(([size, [amps, start]]) => [size, amps, start]).sort((a, b) => a[0] - b[0]).map(([size, ...rest]) => [hp(size), ...rest])),
      table(["kVA", "Amps, 208 V"], sizes.map((s) => [s, data.rated[s]]))],
    jobs: data.solo.map((f) => ({
      name: `${f.name}, 208 V`, show: (id, v) => ({ added: `${v} A`, size: `${v} kVA`, dip: v === "yes" ? "OK" : "Too much" })[id],
      tell: [`${f.name} runs a ${hp(f.was[0])} motor and a ${hp(f.was[1])}, along with other loads. It carries ${f.now} kVA now. You're adding a ${hp(f.new)} fan.`,
        `The transformer you pick will have ${f.z}% [impedance], and the engineer allows a ${f.limit}% [dip].`],
      remind: ["Amps it adds: add up the motors before and after, with the biggest one at 125 percent each time. Subtract.",
        "Transformer: 1.732 × 208 × those amps ÷ 1,000, plus the kVA it carries now. Then the next size up.", "Dip: the fan's starting amps ÷ the transformer's amps × its impedance."],
      groups: [{ id: "added", title: "Amps the fan adds", options: [...new Set([f.own, f.added, f.branch])].sort((a, b) => a - b).map((v) => [v, `${v} A`]) },
        { id: "size", title: "Transformer", options: sizes.map((s) => [s, `${s} kVA`]) }, { id: "dip", title: `Is the dip within ${f.limit}%?`, options: [["yes", "Yes"], ["no", "No"]] }],
      right: { added: f.added, size: f.size, dip: f.dipState === "pass" ? "yes" : "no" },
      before: (node) => chain(node, pieces(f, false)), after: (node) => chain(node, pieces(f, true)),
      why: (id) => ({
        added: `The motors go from ${f.before} amps to ${f.after}. ${f.takesOver ? "The new fan is the biggest, so the extra 25 percent moves to it." : `The ${hp(f.was[0])} is still the biggest and keeps the extra 25 percent, so the fan adds only its own amps.`}`,
        size: `The panel goes to ${f.kva} kVA, and the next common size up is ${f.size}.`,
        dip: `${f.lra} ÷ ${f.rated} × ${f.z}% is about ${f.quick}%.`,
      })[id],
    })),
  };
}

export default {
  terms: { ...loadGuide.terms, ...shortGuide.terms, ...sizeGuide.terms, ...dipGuide.terms, transformer: "a steel box that changes one voltage into another." },
  questions, done, solo,
  fills: ({ facts: f }) => ({ load: [`${f.kva} kVA`, "load"], size: [`${f.size} kVA`, "size"], dip: [`${f.dip}%`, "dip"], short: [`${f.short} A`, "short"] }),
};
