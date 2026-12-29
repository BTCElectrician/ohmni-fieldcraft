// The fifth job: put solar on a store's roof. The string, its fuse and wire, and the board it lands on. Words only;
// job.js runs the screens and solar.json holds every figure.

import { chain } from "./scene.js";
import { steps } from "./job.js";
import stringGuide, { inF } from "../guides/pv-string-voltage.js";
import wireGuide from "../guides/pv-circuit.js";
import boardGuide from "../guides/pv-interconnection.js";

const volts = (job) => parseFloat(job.result.answer["highest string voltage"]).toLocaleString("en-US");
const sags = (job) => job.result.checks.some((c) => c.name.startsWith("Lowest working") && c.state === "fail");
const good = (job) => /: ([\d.]+) A of/.exec(job.result.checks.find((c) => c.name.startsWith("Wire after heat")).name)[1];
const total = (job) => Math.round(Number(/= ([\d,.]+) A against/.exec(job.result.checks[0].detail)[1].replace(/,/g, ""))).toLocaleString("en-US");

function questions(data) {
  const f = data.facts, pipe = data.wire;
  return {
    string: {
      card: "Solar 1", title: `Can you put ${f.wants} in a string?`, guide: stringGuide, job: data.string,
      say: [`A store wants solar on its roof. Each [module] is rated ${f.voc} volts, and you wire them one after the other in a [string]. ${f.wants} of them come to ${f.mild} volts.`,
        `The [inverter] can take ${f.limit}. It gets down to ${inF(data.string.inputs.coldest.ambient_c)} here in winter.`],
      ask: `Will ${f.wants} in a string stay under ${f.limit} volts?`,
      choices: [{ label: "Yes, it will" }, { label: "No, it goes over" }], right: 1,
      answer: [`It looks like it, but it goes over. It hits ${f.tooMany}.`, `Right. It hits ${f.tooMany}.`],
      why: [`Cold modules make more volts. The ${f.voc} on the label is at 77°F. On the coldest morning each one makes ${f.cold}, and ${f.wants} of them add up to ${f.tooMany}.`, "That can wreck the inverter. So you size a string for the coldest morning."],
      math: [["One module on the coldest morning", "from the maker's own temperature figure", `${f.cold} V`, "690.7"], ...steps(data.string, ["Highest string voltage", "Most modules per string"])],
      fix: { label: "Take one off", job: data.stringFits, title: `${f.most} works.`, text: `On the coldest morning ${f.most} of them make ${f.peak} volts. That's under ${f.limit}.` },
      turn: {
        title: stringGuide.turn.title, say: stringGuide.turn.say()[0], values: Object.keys(data.strings), from: f.most, label: () => "modules", less: "One less module", more: "One more module",
        job: (v) => data.strings[v],
        head: (job) => (sags(job) ? "It drops out on a hot day." : `${volts(job)} volts on the coldest morning.`),
        text: (job, ok) => (job.result.checks.some((c) => c.state === "marginal") ? "Too close to call. On the hottest afternoon it may sag below what the inverter needs to run." : (ok ? stringGuide.turn.under : stringGuide.turn.over)(job.result, job.inputs)[0]),
      },
    },
    fuse: {
      card: "Solar 2", next: "the fuse", title: "What fuse goes on each string?", guide: wireGuide, job: pipe,
      say: [`Each string runs across the hot roof in #${pipe.inputs.size} wire to a [combiner], where it gets its own fuse. The module's label says [Isc] is ${f.isc} amps.`, "Wired in a string, the volts add up. The amps don't."],
      ask: "What's the smallest fuse the code allows?",
      choices: ["15", f.fuse, "30"].map((v) => ({ label: `${v} amps` })), right: 1,
      answer: [`Too small. The smallest is ${f.fuse}.`, `Right. The smallest is ${f.fuse}.`, `You can go smaller. The smallest is ${f.fuse}.`],
      why: [`Real sun can beat the test lab, so you add 25 percent. It runs for hours, so you add 25 percent again. That's ${f.fuseMath} amps, and the next fuse size up is ${f.fuse}.`],
      math: steps(pipe, ["Maximum circuit current", "Smallest overcurrent device", "#10 Cu after heat"]),
      turn: {
        title: wireGuide.turn.title, say: wireGuide.turn.say()[0], values: Object.keys(data.wires).sort((x, y) => x - y), from: "4", label: () => "wires in the pipe", less: wireGuide.turn.less, more: wireGuide.turn.more,
        job: (v) => data.wires[v], head: (job, ok) => `The wire is good for ${good(job)} amps. ${ok ? "It works." : "Not enough."}`,
        text: (job, ok) => (ok ? wireGuide.turn.under : wireGuide.turn.over)(job.result, job.inputs)[0],
        fix: (n) => (data.lifted[n] ? { label: "Lift the pipe 1 inch", job: data.lifted[n], text: wireGuide.turn.under(data.lifted[n].result, data.lifted[n].inputs)[0] } : null),
      },
    },
    board: {
      card: "Solar 3", next: "the board", title: "Will the store's board take it?", guide: boardGuide, job: data.board,
      say: [`The strings feed ${f.inverters} inverters, ${f.each} amps each. They land at the bottom of the store's ${f.bus} amp board. Its [bus] is rated ${f.bus}, and so is the main at the top.`],
      ask: "Can this board take that much solar?",
      choices: [{ label: "Yes, it can" }, { label: "No, it can't" }], right: 1,
      answer: ["It can't. That's too much for this board.", "Right. That's too much for this board."],
      why: [`The bus gets fed from both ends now, so you add them up. The main can feed ${f.main}. The solar is [continuous], so it counts 25 percent bigger, ${f.counted}. That's ${f.total}.`, `With the solar at the far end from the main, the code allows 120 percent of the bus. Here that's ${f.line}.`],
      math: [["What the solar counts as", `${f.inverters} × ${f.each} × 1.25`, `${f.counted} A`, "705.28"], ["Main plus solar", `${f.main} + ${f.counted}`, `${f.total} A`], ["The most this bus takes", `${f.bus} × 1.2`, `${f.line} A`, "705.12(B)"]],
      fix: { label: `Try a ${f.smaller} A main`, job: data.boardFits, title: `It fits with a ${f.smaller} amp main.`, text: `A smaller main lets less in from the utility, so ${f.smaller} + ${f.counted} is ${f.fitsAt}. First make sure the store can live on ${f.smaller}. That's a [load calculation], or a year of meter data.` },
      turn: {
        title: boardGuide.turn.title, say: `Put the ${f.main} amp main back in, and take inverters off until it fits.`, values: Object.keys(data.boards).sort((x, y) => x - y), from: String(f.inverters), label: boardLabel, less: boardGuide.turn.less, more: boardGuide.turn.more,
        job: (v) => data.boards[v], head: (job, ok) => `${total(job)} amps of ${f.line}.${ok ? "" : " Too much."}`, text: (job, ok) => (ok ? boardGuide.turn.under : boardGuide.turn.over)(job.result, job.inputs)[0],
      },
    },
  };
}
const boardLabel = (n) => (String(n) === "1" ? "inverter" : "inverters");

function done(data) {
  const f = data.facts;
  return {
    title: "The store has solar.", lede: "You worked from one module down to the main. Here's where each number came from.",
    draw: (node) => chain(node, [{ is: "modules", name: `Strings of ${f.most}`, what: `${f.peak} volts at the coldest` }, { is: "breaker", name: `A ${f.fuse} amp fuse on each`, what: `the label says ${f.isc}` },
      { is: "inverter", name: `${f.inverters} inverters`, what: `${f.each} amps each` }, { is: "panel", name: `The ${f.bus} amp board`, what: `with a ${f.smaller} amp main` }]),
    from: [["Each string", `${f.most} modules`, `${f.wants} would hit ${f.tooMany} volts on the coldest morning.`], ["String fuse", `${f.fuse} A`, `${f.isc} with 25 percent added twice is ${f.fuseMath}.`],
      ["Board's main", `${f.smaller} A`, `${f.smaller} + ${f.counted} is ${f.fitsAt}. The board takes ${f.line}.`]],
    note: "Not covered here: rapid shutdown, grounding, and the wire from the inverters to the board. The utility has to say yes too.",
  };
}

function solo(data) {
  return {
    first: "Now do one on your own", again: "Here's another roof", all: "You got the whole roof.", more: "Try another roof",
    cells: [["string", "Each string"], ["fuse", "String fuse"], ["fits", "Board"]],
    jobs: data.solo.map((f) => {
      const draw = (yes) => (node) => chain(node, [{ is: "modules", name: yes ? `Strings of ${f.most}` : "How many in a string?", what: `${f.cold} volts each when cold` }, { is: "breaker", name: `Fuses, ${yes ? f.fuse : "?"} amps`, what: `Isc is ${f.isc} amps` },
        { is: "inverter", name: `${f.inverters} ${boardLabel(f.inverters)}`, what: `${f.each} amps${f.inverters > 1 ? " each" : ""}` }, { is: "panel", name: `Board, ${f.bus} amp bus`, what: `${f.main} amp main` }]);
      return {
        name: `${f.name}, ${f.bus} A bus`, show: (id, v) => ({ string: `${v} modules`, fuse: `${v} A`, fits: v === "yes" ? "It fits" : "Doesn't fit" })[id],
        tell: [`Each [module] is rated ${f.voc} volts, and it makes ${f.cold} on the coldest morning here. Its [Isc] is ${f.isc} amps. The [inverter] can take ${f.limit} volts.`,
          `The ${f.inverters === 1 ? `inverter puts out ${f.each} amps` : `${f.inverters} inverters put out ${f.each} amps each`}. The board has a ${f.bus} amp [bus] and a ${f.main} amp main, and the solar lands at the far end.`],
        remind: ["String: the inverter's volts ÷ one module on the coldest morning. Round down.", "Fuse: Isc × 1.25 × 1.25, then up to the next size.", "Board: the main plus 1.25 × the inverters' amps. The limit is 1.2 × the bus."],
        groups: [{ id: "string", title: "Most modules in a string", options: f.counts.map((v) => [v, v]) }, { id: "fuse", title: "Smallest fuse", options: ["15", "20", "25", "30"].map((v) => [v, `${v} A`]) },
          { id: "fits", title: "Does the board take it?", options: [["yes", "Yes"], ["no", "No"]] }],
        right: { string: f.most, fuse: f.fuse, fits: f.fits ? "yes" : "no" }, before: draw(false), after: draw(true),
        why: (id, got) => ({ string: `${f.limit} ÷ ${f.cold} lets you have ${f.most}.${got === f.mildMost ? ` ${got} is only good at 77°F.` : ""}`, fuse: `${f.isc} × 1.25 × 1.25 is ${f.fuseMath}, so it takes ${f.fuse}.`,
          fits: `${f.main} + ${f.counted} is ${f.total}. The limit is ${f.line}.` })[id],
      };
    }),
  };
}

export default {
  terms: { "load calculation": "the engineer's table of what the whole building pulls.", ...boardGuide.terms, ...wireGuide.terms, ...stringGuide.terms }, questions, done, solo,
  fills: ({ facts: f }) => ({ string: [`${f.most} modules`, "string", "fixed"], fuse: [`${f.fuse} A`, "fuse"], board: [`${f.smaller} A`, "board", "fixed"] }),
};
