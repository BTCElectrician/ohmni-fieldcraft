// The fourth job: put car chargers in a garage. One charger's circuit, how many the service takes, and the feeder
// they share. Words only; job.js runs the screens and chargers.json holds every figure.

import { chain } from "./scene.js";
import { table, steps } from "./job.js";
import oneGuide from "../guides/ev-branch-circuit.js";
import lotGuide from "../guides/ev-service-capacity.js";
import feedGuide from "../guides/ev-fleet-demand.js";

const WIDE = ["40", "50", "60", "100"];
const a = (n) => (/^(8|11|18)(\D|$)/.test(String(n)) ? "an" : "a");
const breaker = (job) => /([\d,]+) A/.exec(job.result.answer.breaker)[1];
const wire = (job) => /^#?\S+/.exec(job.result.answer.wire)[0];
const alone = (job) => Number(/^\d+/.exec(job.result.answer["fit with no management"])[0]);
const shared = (job) => job.result.checks.find((c) => / managed at /.test(c.name));
const device = (job) => /^([\d,]+) A/.exec(job.result.answer["feeder, managed"])[1];
const night = (job) => job.result.checks.find((c) => c.name.startsWith("Energy for the night")).state;

function questions(data) {
  const f = data.facts;
  return {
    one: {
      card: "EV 2", title: "What breaker for one charger?", guide: oneGuide, job: data.one,
      say: [`A parking garage wants car chargers. Each one is [hardwired] at 208 volts, and its plate says ${f.plate} amps. Cars sit on them for hours at a time.`],
      ask: "What's the smallest breaker you can use?",
      choices: ["50", f.breaker, "100"].map((v) => ({ label: `${v} amps` })), right: 1,
      answer: [`50 is too close. It takes ${f.breaker}.`, `Right. It takes ${f.breaker}.`, `You don't need that much. It takes ${f.breaker}.`],
      why: [`A load that runs 3 hours or more counts 25 percent bigger. So ${f.plate} amps counts as ${f.counted}.`, `The wire has to carry ${f.counted} too, and #${f.wire} copper is good for ${data.carries[f.wire]}.`],
      math: [["What it counts as", `${f.plate} × 1.25`, `${f.counted} A`, "625.41"], ["Smallest breaker", `next standard size from ${f.counted}`, `${f.breaker} A`, "240.6(A)"], ["Smallest wire, 75°C lugs", `needs ${f.counted}`, `#${f.wire} carries ${data.carries[f.wire]} A`]],
      turn: {
        title: oneGuide.turn.title, say: oneGuide.turn.say()[0], values: Object.keys(data.ones).sort((x, y) => x - y), from: f.plate, label: () => "amp charger", less: oneGuide.turn.less, more: oneGuide.turn.more,
        job: (v) => data.ones[v], head: (job) => `${breaker(job)} amp breaker, ${wire(job)} wire.`,
        text: (job) => (Number(breaker(job)) > 60 ? "Over 60 amps, it also needs a disconnect you can lock off." : "The breaker and the wire step up together."),
      },
    },
    lot: {
      card: "EV 1", next: "how many", title: `Can the garage take ${f.count} of them?`, guide: lotGuide, job: data.lot,
      say: [`The garage has an 800 amp service, and its wires are good for 760. At the busiest hour in a month it pulled ${f.clamp} amps on the worst [leg].`,
        `The owner wants ${f.count} chargers. “They'll never all run at once.”`],
      ask: "Can they all go on that service?",
      choices: lotGuide.guess.choices.map((c) => ({ label: c.label })), right: 1,
      answer: [`Only if they share. Without that, ${f.alone} fit.`, `Right. Without that, only ${f.alone} fit.`, `It doesn't need one. All ${f.count} fit if they share.`],
      why: [`With the code's 25 percent, the ${f.clamp} counts as ${f.counts}. That leaves ${f.room} amps. “Never all at once” doesn't count, so you figure every charger running flat out.`,
        `A [load management] system changes that. It turns them down before they pass the limit. Each car still gets at least 16 amps, and all ${f.count} fit.`],
      math: [["The building now", `${f.clamp} × 1.25`, `${f.counts} A`, "220.87"], ["Room left", `760 − ${f.counts}`, `${f.room} A`], [`${f.count} chargers flat out, with the building`, "", `${f.straight} A, over 760`], [`${f.count} chargers sharing, 16 A each, with the building`, "", `${f.least16} A`, "625.42"]],
      turn: {
        title: lotGuide.turn.title, say: lotGuide.turn.say(data.lot.inputs)[0], values: Object.keys(data.lots).sort((x, y) => x - y), from: String(f.count), label: () => "chargers", less: lotGuide.turn.less, more: lotGuide.turn.more,
        job: (v) => data.lots[v], ok: (job) => alone(job) >= job.inputs.chargers_wanted || shared(job).state === "pass",
        head: (job, ok) => (!ok ? "They don't all fit." : alone(job) >= job.inputs.chargers_wanted ? "They all fit, with nothing shared." : "They fit, if they share."),
        text: (job, ok) => (ok ? lotGuide.turn.under : lotGuide.turn.over)(job.result, job.inputs)[0],
      },
    },
    feeder: {
      card: "EV 3", next: "the feeder", title: `One feeder for all ${f.count}`, guide: feedGuide, job: data.feed,
      say: [`All ${f.count} chargers hang on one 480 volt [feeder]. An [energy management system] holds them to ${f.limit} amps together.`],
      ask: "What size breaker does that feeder need?",
      choices: ["150", f.feeder, f.unshared].map((v) => ({ label: `${v} amps` })), right: 1,
      answer: [`Not quite enough. It takes ${f.feeder}.`, `Right. It takes ${f.feeder}.`, `That's with nothing shared. It takes ${f.feeder}.`],
      why: [`The chargers can sit at that limit for hours, so it gets the 25 percent too. ${f.limit} counts as ${f.least}.`, `Without the system every charger counts in full, and you'd be pulling ${a(f.unshared)} ${f.unshared} amp feeder.`],
      math: [["What the limit counts as", `${f.limit} × 1.25`, `${f.least} A`, "215.3"], ["The feeder breaker", "next standard size", `${f.feeder} A`, "240.6(A)"], ...steps(data.feed, ["Feeder, no management: least"]).map(([, how, answer]) => ["With nothing shared", how.replace(" + 0.0", ""), `${answer}, so ${f.unshared} A`])],
      turn: {
        title: feedGuide.turn.title, say: "The cars need 600 [kWh] by morning, and they have 8 hours. A lower limit buys a smaller feeder. Tap − and see how low you can go.",
        values: Object.keys(data.feeds).sort((x, y) => x - y), from: f.limit, label: () => "amp limit", less: feedGuide.turn.less, more: feedGuide.turn.more,
        job: (v) => data.feeds[v], ok: (job) => night(job) !== "fail",
        head: (job, ok) => `${device(job)} amp feeder. ${!ok ? "The cars leave short." : night(job) === "pass" ? "Every car gets charged." : "Maybe."}`,
        text: (job, ok) => (ok ? feedGuide.turn.under : feedGuide.turn.over)(job.result, job.inputs)[0].replace(/vehicles/g, "cars").replace(/vehicle/g, "car"),
      },
    },
  };
}

function done(data) {
  const f = data.facts;
  return {
    title: "The garage has chargers.", lede: `All ${f.count} of them, on the service it already had. Here's where each number came from.`,
    draw: (node) => chain(node, [{ is: "breaker", name: "Garage service, 800 amps", what: "its wires are good for 760" }, { is: "breaker", name: `Feeder, ${f.feeder} amps`, what: `held to ${f.limit} together` },
      { is: "transformer", name: `Transformer, ${f.kva} kVA`, what: "480 volts to 208" }, { is: "charger", name: `${f.count} chargers`, what: `${f.breaker} A and #${f.wire} for each` }]),
    from: [["Each charger", `${f.breaker} A, #${f.wire}`, `${f.plate} amps for hours at a time counts as ${f.counted}.`], ["How many", `${f.count}, sharing`, `Only ${f.alone} fit with nothing shared.`],
      ["Shared feeder", `${f.feeder} A`, `The system holds them to ${f.limit}, and that counts as ${f.least}.`]],
    note: "Not covered here: the disconnects, and proving the system really holds that limit. The lessons for EV 2 and EV 3 do both.",
  };
}

function solo(data) {
  const wires = ["10", "8", "6", "4", "3"], feeders = ["80", "100", "125", "150", "175"];
  return {
    first: "Now do one on your own", again: "Here's another one", all: "You got the whole row.", more: "Try another one", lead: "Site",
    cells: [["breaker", "Breaker"], ["wire", "Wire"], ["feeder", "Shared feeder"]],
    book: () => [table(["Copper wire", "Carries"], wires.map((s) => [`#${s}`, `${data.carries[s]} A`]))],
    jobs: data.solo.map((f) => {
      const draw = (yes) => (node) => chain(node, [{ is: "breaker", name: `Feeder, ${yes ? f.feeder : "?"} amps`, what: `held to ${f.limit} together` }, { is: "breaker", name: `Breakers, ${yes ? f.breaker : "?"} amps`, what: yes ? `#${f.wire} copper for each` : "one for each charger" },
        { is: "charger", name: `${f.count} chargers`, what: `${f.plate} amps each` }]);
      return {
        name: `${f.name}, ${f.count} chargers`, show: (id, v) => (id === "wire" ? `#${v}` : `${v} A`),
        tell: [`${f.count} chargers, ${f.plate} amps each, at 208 volts. They share one 480 volt [feeder], and an [energy management system] holds them to ${f.limit} amps together.`],
        remind: ["Breaker: the plate plus 25 percent, then up to the next standard size.", "Wire: the smallest that carries the plate plus 25 percent.", "Shared feeder: the limit plus 25 percent, then up to the next standard size."],
        groups: [{ id: "breaker", title: "Breaker for each", options: WIDE.map((v) => [v, `${v} A`]) }, { id: "wire", title: "Wire for each", options: wires.map((v) => [v, `#${v}`]) }, { id: "feeder", title: "Shared feeder", options: feeders.map((v) => [v, `${v} A`]) }],
        right: { breaker: f.breaker, wire: f.wire, feeder: f.feeder }, before: draw(false), after: draw(true),
        why: (id) => ({ breaker: `${f.plate} counts as ${f.counted}, so it takes ${f.breaker}.`, wire: `It has to carry ${f.counted}. #${f.wire} carries ${data.carries[f.wire]}.`,
          feeder: `${f.limit} counts as ${f.least}, ${f.least === f.feeder ? "and that's a standard size" : `and the next standard size is ${f.feeder}`}.` })[id],
      };
    }),
  };
}

export default {
  terms: { ...feedGuide.terms, ...lotGuide.terms, ...oneGuide.terms }, questions, done, solo,
  fills: ({ facts: f }) => ({ one: [`${f.breaker} A, #${f.wire}`, "one"], lot: [`${f.count}, sharing`, "lot"], feeder: [`${f.feeder} A`, "feeder"] }),
};
