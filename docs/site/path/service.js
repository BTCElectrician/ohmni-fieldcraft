// The third job: check the whole service. What the meter says plus a new heater, then the heater grows after the bid.
// Words only; job.js runs the screens and service.json holds every figure.

import { chain } from "./scene.js";
import { steps } from "./job.js";
import { step, num } from "../kit/stage.js";
import meterGuide from "../guides/load-study.js";
import heatGuide from "../guides/commercial-service-study.js";

const heavy = (job) => Math.max(...Object.values(job.result.answer.phase_pre_adjustment_with_angles_a).map(Number));
const total = (job) => step(job.result, "Total").result.replace(" A", "");
const whole = (v) => num(v, { digits: 0 });

function questions(data) {
  const f = data.facts, was = data.heat.inputs;
  return {
    meter: {
      card: "10", title: "Is there room for a heater?", guide: meterGuide, job: data.meter,
      say: [`A corner shop has a ${f.rating} amp service at 208 volts. The utility bills say its busiest month hit ${f.kw} kW. That's about ${whole(f.peak)} amps on the heaviest [hot].`,
        `The owner wants an electric heater that pulls ${f.add} amps and runs all day.`],
      ask: `How many of the ${f.rating} amps does all that use up, the way the code counts it?`,
      choices: [f.straight, f.other, f.total].map((v) => ({ label: `${v} amps` })), right: 2,
      answer: [`It counts as more than that. It's ${f.total}.`, `Close, but it's ${f.total}.`, `Right. It counts as ${f.total}.`],
      why: ["The code adds 25 percent to the most the building has pulled. It also adds 25 percent to any load that runs 3 hours or more, and the heater does.",
        `So it's 44 for the shop and 62.5 for the heater. It fits, with ${f.left} amps to spare.`],
      math: [...steps(data.meter, ["Peak on the average phase", "Highest phase"]), [...steps(data.meter, ["Existing load"])[0].slice(0, 3), "220.87"], ...steps(data.meter, ["New load counted", "Total"])],
      turn: {
        title: "Now change the heater", say: "Tap + for a bigger one, and watch the room run out.", values: Object.keys(data.meters).sort((a, b) => a - b), from: f.add,
        label: () => "amp heater", less: "Smaller heater", more: "Bigger heater", job: (v) => data.meters[v],
        head: (job, ok) => `It all counts as ${whole(total(job))} amps. ${ok ? "It fits." : "Too much."}`,
        text: (job, ok) => (ok ? `The service is ${f.rating}.` : "It might run for years and never trip. The code still says no, because there's no room left for the busiest day."),
      },
    },
    heat: {
      card: "03", next: "the change", title: "The heater grew after you bid it", guide: heatGuide, job: data.heat,
      say: [`You priced the job with that ${f.asbid} amp heater. The [service] has a ${f.main} amp main, ${was.service_equipment_limit_a} amp [gear] and ${was.phase_conductor_size} copper wire.`,
        `Then an [addendum] comes out. The heater goes from 18 kW to 30, and that's ${f.addendum} amps.`],
      ask: "Does the service you priced still work?",
      choices: heatGuide.guess.choices.map((c) => ({ label: c.label })), right: 2,
      answer: ["It doesn't work, and a new breaker alone won't fix it.", "The main is too small, but you can't just swap it.", "Right. The main is too small, and you can't just swap it."],
      why: [`The engineer's [load calculation] now puts at least ${f.needs} amps on the heaviest hot. The main is ${f.main}.`,
        `The main can't be bigger than the gear and the wire allow, and here that stops at ${was.service_equipment_limit_a}. So it takes new gear and new wire too. Price it as a change order.`],
      math: [["What the heater pulls now", "30 × 1,000 ÷ (1.732 × 208)", `${f.addendum} A`], ["The heaviest hot, every load added up", "from the engineer's load calculation", `${f.needs} A or more`],
        ["The main, and the most this gear allows", "", `${f.main} A`, "230.90(A)"]],
      fix: { label: `Try a ${f.newMain} A service`, job: data.bigger, title: `A ${f.newMain} amp service carries it.`, text: `That's a ${f.newMain} amp main, ${f.newMain} amp gear and ${f.newWire} copper wire.` },
      turn: {
        title: heatGuide.turn.title, say: `This is the ${f.main} amp service again. Tap − to go back toward the bid, and watch all three hots drop.`, values: Object.keys(data.heats).sort((a, b) => a - b), from: "10000",
        show: heatGuide.turn.show, label: heatGuide.turn.label, less: heatGuide.turn.less, more: heatGuide.turn.more, job: (v) => data.heats[v],
        head: (job, ok) => `${whole(heavy(job))} amps on the heaviest hot. ${ok ? "" : "Too much."}`.trim(),
        text: (job, ok) => (ok ? heatGuide.turn.under(job.result)[0] : `That's more than the ${f.main} amp main.`),
      },
    },
  };
}

function done(data) {
  const f = data.facts;
  return {
    title: "The shop has a service that works.", lede: "You found out what the building pulls, and caught a change before it cost you. Here's where each number came from.",
    draw: (node) => chain(node, [{ is: "meter", name: "The utility's meter", what: `${f.kw} kW, the busiest month` }, { is: "breaker", name: `New main, ${f.newMain} amps`, what: `${f.newWire} copper wire` },
      { is: "panel", name: "The shop", what: `about ${whole(f.peak)} amps at its busiest` }, { is: "heater", name: "Heater, 30 kW", what: `${f.addendum} amps` }]),
    from: [["Heater as bid", `${f.total} A`, `The shop and the heater, each with 25 percent added. It fit on the ${f.main}.`], ["After the change", `${f.needs} A or more`, `The heater went from ${f.asbid} amps to ${f.addendum}.`],
      ["New service", `${f.newMain} A`, `New main, new gear and ${f.newWire} wire.`]],
    note: "Not covered here: the neutral, the grounding, and what a short would push through the new gear. Card 03 checks the neutral, and card 09 the short.",
  };
}

function solo(data) {
  const picture = ["heater", "motor", "motor"];
  return {
    first: "Now do one on your own", again: "Here's another building", all: "You got it.", more: "Try another building",
    cells: [["peak", "It pulls now"], ["total", "Counts as"], ["fits", "Room?"]],
    jobs: data.solo.map((f, k) => {
      const draw = (answers) => (node) => chain(node, [{ is: "meter", name: "The utility's meter", what: `${f.peak} amps at its busiest` }, { is: "breaker", name: `Main, ${f.rating} amps`, what: answers ? `${f.total} used up` : "How much is used up?" },
        { is: picture[k], name: f.say.replace(/^a (new )?(\w+).*/, (m, n, w) => `New ${w}`), what: `${f.add} amps` }]);
      return {
        name: `${f.name}, ${f.rating} A`, given: { peak: `${f.peak} A` }, show: (id, v) => ({ total: `${v} A`, fits: v === "yes" ? "Yes" : "No" })[id],
        tell: [`This one has a ${f.rating} amp service. The bills put its busiest month at ${f.peak} amps on the heaviest [hot]. The owner wants ${f.say}. It pulls ${f.add} amps.`],
        remind: ["Add 25 percent to what the building pulls now.", "Add 25 percent to the new load too, if it runs 3 hours or more. If it doesn't, count it as it is.", "Add them up. If that's no more than the service, it fits."],
        groups: [{ id: "total", title: "It all counts as", options: [...new Set([f.straight, f.other, f.total])].sort((a, b) => a - b).map((v) => [v, `${v} A`]) },
          { id: "fits", title: `Does it fit on ${f.rating} amps?`, options: [["yes", "Yes"], ["no", "No"]] }],
        right: { total: f.total, fits: f.fits ? "yes" : "no" }, before: draw(false), after: draw(true),
        why: (id) => ({ total: `${f.math.replace(/\.0\b/g, "")} is ${f.total}. ${f.continuous ? "It runs 3 hours or more, so it gets the extra 25 percent too." : "It doesn't run 3 hours at a time, so only the building gets the extra 25 percent."}`,
          fits: f.fits ? `${f.total} is under ${f.rating}.` : `${f.total} is over ${f.rating}. Without the extra 25 percent it's ${f.straight}, and that would have fooled you.` })[id],
      };
    }),
  };
}

export default {
  terms: { ...meterGuide.terms, ...heatGuide.terms }, questions, done, solo,
  fills: ({ facts: f }) => ({ bid: [`${f.total} A`, "meter"], changed: [`${f.needs} A`, "heat"], fix: [`${f.newMain} A`, "heat", "fixed"] }),
};
