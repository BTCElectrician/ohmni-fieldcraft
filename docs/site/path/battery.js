// The sixth job: add a battery to a store that already has solar. The board first, then a night with no power. Words
// only; job.js runs the screens and battery.json holds every figure.

import { chain } from "./scene.js";
import { steps } from "./job.js";
import { step } from "../kit/stage.js";
import boardGuide from "../guides/ess-interconnection.js";
import nightGuide from "../guides/ess-backup.js";

const whole = (text) => Math.round(Number(String(text).replace(/,/g, ""))).toLocaleString("en-US");
const total = (job) => whole(step(job.result, "120 percent option").result.split(" A")[0]);
const target = (job) => job.result.checks.find((c) => c.name.startsWith("Runtime meets")).state;

function questions(data) {
  const f = data.facts, [solar] = data.board.inputs.sources;
  return {
    board: {
      card: "Battery 1", title: "Does the battery count too?", guide: boardGuide, job: data.board,
      say: [`Another store already has solar, ${solar.count} inverters at ${solar.output_amps} amps each. Its board has an 800 amp [bus] and an 800 amp main. Now the owner wants a battery, with an [inverter] that puts out ${f.amps} amps.`,
        "Your buddy says to skip the battery. It runs at night, when the solar is off."],
      ask: "Count it all. Does it fit on this board?",
      choices: [{ label: "Yes, it fits" }, { label: "No, it doesn't" }], right: 1,
      answer: [`It doesn't. It's over by ${f.over} amps.`, `Right. It's over by ${f.over} amps.`],
      why: ["The battery can push at noon too, right along with the solar and the utility. So every inverter on the bus counts, 25 percent bigger because it's [continuous].", `They count as ${f.counted}. With the 800 main that's ${f.total}, and this bus takes ${f.line}.`],
      math: [["What the inverters count as", `(${solar.count} × ${solar.output_amps} + ${f.amps}) × 1.25`, `${f.counted} A`, "705.28"], ["Main plus inverters", `800 + ${f.counted}`, `${f.total} A`], ["The most this bus takes", "800 × 1.2", `${f.line} A`, "705.12(B)(2)"]],
      fix: { label: `Try a ${f.smaller} A main`, job: data.boardFits, title: `It fits with a ${f.smaller} amp main.`, text: `${f.smaller} + ${f.counted} is ${f.fitsAt}, under ${f.line}. It only works with those breakers at the [far end] from the main, and if the store can live on ${f.smaller}.` },
      turn: {
        title: boardGuide.turn.title, say: "Put the 800 amp main back in. Tap − for a smaller battery inverter.", values: Object.keys(data.boards).sort((x, y) => x - y), from: f.amps, label: () => "amp battery inverter", less: boardGuide.turn.less, more: boardGuide.turn.more,
        job: (v) => data.boards[v], head: (job, ok) => `${total(job)} amps of ${f.line}.${ok ? "" : " Too much."}`,
        text: (job, ok) => (ok ? "It fits, with the breakers at the [far end] from the main. But a smaller inverter runs less when the power is out." : "Still over. Go smaller, or go back to the smaller main."),
      },
    },
    night: {
      card: "Battery 2", next: "the power goes out", title: "Will the lights stay on?", guide: nightGuide, job: data.night,
      say: [`The power goes out. The battery holds ${f.kwh} [kWh], and its inverter is ${f.kva} [kVA]. It runs the lights, a walk-in cooler, a computer rack and a sump pump.`],
      ask: `The owner needs ${f.wants} hours. Will it make it?`,
      choices: [{ label: "Yes, it will" }, { label: "No, it won't" }], right: 0,
      answer: ["Right. It makes it, with some to spare.", "It makes it, with some to spare."],
      why: [`${f.kwh} divided by ${f.kva} is ${f.flat} hours, but that's the inverter running flat out. These loads pull ${Math.round(f.kw)} kW with everything on, and most of them aren't on all day.`,
        `On an average day it lasts ${f.hours} hours. If everything comes on right when the power quits, it lasts ${f.worst}.`],
      math: steps(data.night, ["Energy delivered as AC", "Every load running at once", "Energy in a day", "Runtime at the hours given", "Runtime if the outage starts"]),
      turn: {
        title: nightGuide.turn.title, say: nightGuide.turn.say()[0], values: Object.keys(data.nights).sort((x, y) => x - y), from: f.wants, label: () => "hours", less: nightGuide.turn.less, more: nightGuide.turn.more,
        job: (v) => data.nights[v], head: (job, ok) => (target(job) === "pass" ? "It makes it." : ok ? "Maybe." : "It runs out."),
        text: (job, ok) => (target(job) === "pass" ? `Even if everything comes on right when the power quits, it lasts ${f.worst} hours.` : ok ? `It lasts ${f.hours} hours on an average day, but only ${f.worst} if everything comes on right when the power quits. You can't pick when that happens.`
          : `It lasts ${f.hours} hours on an average day. Turn some loads off, or get a bigger battery.`),
      },
    },
  };
}

function done(data) {
  const f = data.facts, [solar] = data.board.inputs.sources;
  return {
    title: "The store rides out the night.", lede: "The battery fits on the board, and it lasts. Here's where each number came from.",
    draw: (node) => chain(node, [{ is: "panel", name: "The 800 amp board", what: `with a ${f.smaller} amp main` }, { is: "modules", name: "The solar", what: `${solar.count} inverters, ${solar.output_amps} amps each` },
      { is: "battery", name: `The battery, ${f.kwh} kWh`, what: `a ${f.kva} kVA inverter` }, { is: "lights", name: "Lights, cooler and pump", what: `on for ${f.worst} hours or more` }]),
    from: [["Counts as", `${f.counted} A`, "The solar and the battery together, with 25 percent added."], ["Board's main", `${f.smaller} A`, `${f.smaller} + ${f.counted} is ${f.fitsAt}. The board takes ${f.line}.`],
      ["Lasts", `${f.hours} hours`, `On an average day. ${f.worst} if everything comes on at once.`]],
    note: "Not covered here: where a battery is allowed to sit, the fire code, and emergency lighting. Card Battery 2 also checks that the motors can start.",
  };
}

function solo(data) {
  return {
    first: "Now do one on your own", again: "Here's another building", all: "You got the whole job.", more: "Try another building", lead: "Site",
    cells: [["counted", "Counts as"], ["fits", "Board"], ["hours", "Lasts"]],
    jobs: data.solo.map((f) => {
      const draw = (yes) => (node) => chain(node, [{ is: "panel", name: `Board, ${f.bus} amp bus`, what: `${f.main} amp main` }, { is: "modules", name: "Solar", what: `${f.solar} amps` },
        { is: "battery", name: `Battery, ${f.kwh} kWh`, what: `${f.battery} amps` }, { is: "lights", name: `Backup panel, ${f.kw} kW`, what: yes ? `on for ${f.hours} hours` : "How long?" }]);
      return {
        name: `${f.name}, ${f.bus} A bus`, show: (id, v) => ({ counted: `${v} A`, fits: v === "yes" ? "It fits" : "Doesn't fit", hours: `${v} hours` })[id],
        tell: [`The board has a ${f.bus} amp [bus] and a ${f.main} amp main. The solar puts out ${f.solar} amps and the battery ${f.battery}, both at the [far end] from the main.`,
          `The battery holds ${f.kwh} [kWh]. The [backup panel] pulls a steady ${f.kw} kW all night.`],
        remind: ["Counts as: the solar and the battery together, plus 25 percent.", "Board: add the main. The limit is 1.2 × the bus.", "Lasts: you lose about 10 percent turning battery power into AC. Take 90 percent of the kWh, then divide by the kW."],
        groups: [{ id: "counted", title: "The inverters count as", options: f.counts.map((v) => [v, `${v} A`]) }, { id: "fits", title: "Does it fit on the board?", options: [["yes", "Yes"], ["no", "No"]] },
          { id: "hours", title: "The battery lasts", options: [f.flat, f.hours, f.noLoss].map((v) => [v, `${v} hours`]) }],
        right: { counted: f.counted, fits: f.fits ? "yes" : "no", hours: f.hours }, before: draw(false), after: draw(true),
        why: (id) => ({ counted: `${f.solar} + ${f.battery} is ${f.sum}, and 25 percent more is ${f.counted}.`, fits: `${f.main} + ${f.counted} is ${f.total}. The limit is ${f.line}.`,
          hours: `90 percent of ${f.kwh} is ${f.ac} kWh, and ${f.ac} ÷ ${f.kw} is ${f.hours}.` })[id],
      };
    }),
  };
}

export default {
  terms: { ...boardGuide.terms, ...nightGuide.terms }, questions, done, solo,
  fills: ({ facts: f }) => ({ counts: [`${f.counted} A`, "board"], board: [`${f.smaller} A`, "board", "fixed"], night: [`${f.hours} hours`, "night"] }),
};
