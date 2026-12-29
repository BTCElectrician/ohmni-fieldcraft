// The first job: wire one fan. Four guesses fill in the fan's row of the motor schedule, a fifth bends the pipe, and
// then the fan runs. Words only; job.js runs the screens and fan.json holds every figure.

import { room, nameplate, wireBars } from "./scene.js";
import { steps, table, times } from "./job.js";
import { svg, defs, step } from "../kit/stage.js";
import motorGuide from "../guides/motor-circuit.js";
import heatGuide from "../guides/wire-derating.js";
import pipeGuide from "../guides/conduit-fill.js";
import bendGuide from "../guides/matching-bend.js";
import pipeScene from "../scenes/conduit-fill.js";

const HP = { 7.5: "7-1/2" };
const hpText = (hp) => HP[hp] || String(hp);
const gauge = (size) => `#${size}`;
const nextSize = (math) => times(math).replace(" = ", " is ").replace(" A", "");
const inches = (text) => /\(([^)]+)"\)/.exec(text)[1];

// Card 02's picture stays up while wires are added, so each new one drops in.
function pipePicture(node) {
  defs(node, "walk");
  const root = svg("g", { class: "stage-root" });
  node.append(root);
  node.setAttribute("viewBox", pipeScene.plainView.join(" "));
  const update = pipeScene.build({ svg: node, root, layout: "tall", w: pipeScene.tall[0], h: pipeScene.tall[1], thumb: false, plain: true });
  let last = null;
  return (job) => {
    const frame = { ...job, previous: last, thumb: false, moving: false, layout: "tall", sweep: null, reveal: true };
    update(frame);
    last = frame;
    node.setAttribute("aria-label", `The end of a ${job.inputs.trade_size} inch pipe with ${job.result.answer["wire count"]} wires in it, drawn to scale.`);
  };
}
const wireEnd = (inch) => {   // a wire's end, drawn to one scale with the others beside it
  const r = Number(inch) * 110, node = svg("svg", { viewBox: "-30 -30 60 60", class: "p-wire-end", "aria-hidden": "true" });
  node.append(svg("circle", { r, style: { fill: "var(--ink)" } }), svg("circle", { r: r * 0.7, style: { fill: "var(--copper)" } }));
  return node;
};

function questions(data) {
  const f = data.fans[0], amps = data.carries, heat = data.heat["1"].result, small = data.pipe["1/2"], fits = data.pipe["3/4"], bend = data.bend;
  const inside = (job) => job.result.answer.fill;
  const starts = step(heat, "Start from the insulation column").result.replace(" A", ""), after = step(heat, "Derated ampacity").result.replace(" A", "");
  const fill = (job) => steps(job, ["Area of one", "Total wire area", "Inside area of", job.result.steps.filter((s) => s.label.startsWith("Fill")).pop().label]);
  const radius = (job) => inches(step(job.result, "New pipe radius that keeps").result), shots = step(bend.result, "Shots").result, degrees = step(bend.result, "Degrees a shot").result;
  return {
    wire: {
      card: "07", title: "Which wire would you pull?",
      say: [`This is the metal tag on the fan's motor, its [nameplate]. The motor pulls ${f.plate} amps at full load.`],
      ask: "Each copper wire below shows the amps it can carry. Pick the smallest that's enough.",
      choices: ["10", "8", "6"].map((s) => ({ label: gauge(s), sub: `${amps[s]} amps`, art: () => wireEnd(data.across[s]) })), right: 1,
      answer: ["#10 looks like enough. It takes #8.", "Right. It takes #8.", "#6 would work, but #8 is enough."],
      why: [`You don't size the wire from the tag. This motor will get swapped one day, and the next one can read higher. So the code book has its own [motor table]. For ${f.hp} hp at ${f.volts} volts it says ${f.table} amps.`,
        `Then you add 25 percent, because the wire has to carry the motor all day. That's ${f.need} amps. #10 stops at ${amps["10"]}. #8 goes to ${amps["8"]}.`],
      before: (node) => nameplate(node, { ...f, hpText: hpText(f.hp) }),
      after: (node) => wireBars(node, ["10", "8", "6"].map((size) => ({ size, amps: amps[size] })), f.need, f.wire),
      math: steps(data.motor, ["Full-load current from the motor table", "Branch wire must carry", "Smallest wire that does it"]),
    },
    breaker: {
      card: "07", next: "the breaker", title: "How big can the breaker be?", guide: motorGuide, job: data.motor,
      say: [`The #8 is good for ${amps["8"]} amps. But for a second when it starts, a motor pulls six or eight times its running amps, and a small breaker can trip on that.`],
      ask: "What's the biggest breaker the code allows here?",
      choices: ["40", "50", f.breaker].map((a) => ({ label: `${a} amps` })), right: 2,
      answer: [`40 may trip when the fan starts. You can go to ${f.breaker}.`, `50 matches the wire, but you can go to ${f.breaker}.`, `Right. You can go to ${f.breaker}.`],
      why: ["On a motor, the breaker is there for a [short]. It isn't what keeps the wire from overheating. The [overload] in the starter does that, for the wire and the motor both.",
        `The rule is 2.5 times the table's amps, then up to the next standard size. ${nextSize(f.breakerMath)}, so ${f.breaker}. That's the most you can use. The print may call for less.`],
      math: steps(data.motor, ["Full-load current from the motor table", "Motor type for the short-circuit device", "Short-circuit device, inverse-time breaker"]),
    },
    heat: {
      card: "08", next: "the heat", title: "Will the wire hold up in the heat?", guide: heatGuide, job: data.heat["1"],
      say: [`The pipe runs through a mechanical room that hits 104°F. Heat cuts what a wire can carry, and this fan needs ${f.need} amps.`],
      ask: "Can the #8 still carry it?",
      choices: [{ label: "Yes, it can" }, { label: "No, it's too hot" }], right: 0,
      answer: [`Right. It still has ${f.left} amps.`, `It can. It still has ${f.left} amps.`],
      why: [`The [jacket] on this wire, THHN, can take a lot of heat. So in the book it starts at ${starts} amps, not ${amps["8"]}. The hot room takes it down to ${after}.`,
        `Then the [lugs] stop it at ${amps["8"]}, however good the wire is. You always use the smaller number.`],
      math: steps(data.heat["1"], ["Start from the insulation column", "Ambient correction", "Derated ampacity", "Terminal limit", "Usable ampacity"]),
      turn: {
        title: "Now crowd the pipe", say: "Somebody wants to run more fans in your pipe, three hots each. Tap + and watch what's left for each wire.",
        values: [1, 2, 3, 4], label: (n) => (n === 1 ? "fan in this pipe" : "fans in this pipe"), less: "One fan fewer", more: "One fan more",
        job: (n) => data.heat[n],
        head: (job, ok) => `${job.result.answer["usable ampacity"].replace(/\.0 A/, " A").replace(" A", " amps")} left. ${ok ? "It works." : "Not enough."}`,
        text: (job, ok, n) => (n === 1 ? "Just your fan. With three wires or fewer, nothing comes off for crowding."
          : ok ? "It works, but it's close. Wires packed together heat each other, so past three the code takes some off."
          : `Each wire still has to carry ${f.need}. Split them into two pipes, or pull a bigger wire.`),
      },
    },
    pipe: {
      card: "02", next: "the pipe", title: "Will it all go in 1/2 inch pipe?", job: small,
      say: [`You have three #8 [hots] and a [ground]. The breaker sets the size of the ground, and for ${f.breaker} amps the book's table says #${f.ground}. So that's four wires.`,
        "This is the end of a 1/2 inch [EMT], drawn to scale."],
      ask: "Does the code allow it?",
      choices: [{ label: "Yes, it fits" }, { label: "No, too full" }], right: 1,
      answer: ["It looks like it fits, but it's too full.", "Right. It's too full."],
      why: [`The wires take up ${inside(small)} of the pipe, and the limit is ${small.result.answer.limit}. They need the rest to pull without tearing the jacket, and to let heat out.`],
      live: pipePicture, math: fill(small),
      fix: { label: "Try 3/4 inch", job: fits, title: "3/4 inch takes them.", text: `Now they take up ${inside(fits)}. That fills the last box on the row.`, math: fill(fits) },
      turn: {
        title: "Now add wires", say: "Tap + to pull more #8 into the 3/4 inch, and see where it stops.",
        values: [3, 4, 5, 6, 7], label: () => "wires + the ground", less: "One wire fewer", more: "One wire more",
        job: (n) => data.more[n],
        head: (job, ok) => `${inside(job)} full. ${ok ? "It fits." : "Too full."}`,
        text: (job, ok) => {
          const note = /Note 7: ([\d.]+) fit, (\d+) permitted/.exec(job.result.checks[0].detail);
          return note ? `That reads over ${job.result.answer.limit}, and the code still allows it. When every wire is the same size, a count of .8 or more rounds up: ${note[1]} fit, so ${note[2]} are allowed (Chapter 9, Table 1, Note 7).`
            : ok ? "It fits. Keep adding." : "It still looks like there's room. Go up a pipe size, or take one out.";
        },
      },
    },
    bend: {
      card: "06", next: "the bend", title: "Now follow the big pipe around the corner", guide: bendGuide, job: bend,
      say: ["On the way to the fan, a 2 inch pipe already turns a 90. Your 3/4 inch runs right beside it, on the inside. The foreman wants 1 inch between them all the way around."],
      ask: "How do you bend yours?",
      choices: [{ label: "The same curve as the big pipe" }, { label: "One 90 on your bender" }, { label: "A tighter curve, in a lot of small bends" }], right: 2,
      answer: [`It takes a tighter curve, in ${shots} small bends.`, `It takes ${shots} small bends, on a tighter curve.`, `Right. ${shots} small bends, on a tighter curve.`],
      why: [`Both bends share one center, so the inside pipe turns a smaller circle. The big pipe's [center radius] is ${inches(step(bend.result, "Existing bend, centerline radius").result)} inches. Yours is ${radius(bend)}.`,
        `That's still a bigger circle than your bender makes. So you walk it around in [shots]: ${shots} of them, ${degrees} each, ${inches(step(bend.result, "Shot spacing").result)} inches apart.`],
      math: steps(bend, ["Centerline spacing", "New pipe radius that keeps", "Shots", "Degrees a shot", "Shot spacing"]),
      turn: {
        title: bendGuide.turn.title, say: bendGuide.turn.say()[0], values: ["0.5", "1", "2", "4"], from: "1",
        label: () => "inch between them", show: (n) => (n === "0.5" ? "1/2" : n), less: "Less room between them", more: "More room between them",
        job: (n) => data.bends[n],
        head: (job, ok) => `${radius(job)} inch radius. ${ok ? "You can bend it." : "Too tight."}`,
        text: (job, ok) => (ok ? bendGuide.turn.under : bendGuide.turn.over)(job.result, job.inputs)[0],
      },
    },
  };
}

function done(data) {
  const f = data.fans[0], bent = data.bend.result;
  return {
    title: "The fan runs.", lede: "You sized a motor circuit and ran the pipe for it. Here's where each part came from.",
    draw(node, on) {
      room(node, { wire: true, breaker: true, pipe: true, on });
      node.classList.toggle("is-on", on);
    },
    start: { title: "It's wired. Turn it on.", text: "The breaker, the wire, the ground and the pipe are all in, and the row is full.", button: "Turn on the breaker", off: "Turn it off" },
    from: [["Wire", `#${f.wire}`, `${times(f.needMath)} is ${f.need} amps, and #${f.wire} carries ${data.carries[f.wire]}.`],
      ["Breaker", `${f.breaker} A`, `${nextSize(f.breakerMath)}, then up to the next standard size.`],
      ["Ground", `#${f.ground}`, `The table goes by the breaker, ${f.breaker} amps.`],
      ["Pipe", `${f.pipe}"`, `Four wires fill it ${f.fill[f.pipe]}. The limit is ${f.limit}.`],
      ["Bend", `${step(bent, "Shots").result} shots`, `${step(bent, "Degrees a shot").result} each, on a ${inches(step(bent, "New pipe radius that keeps").result)} inch radius, to match the pipe beside it.`]],
    note: "Not covered here: setting the overload, the disconnect, and voltage drop on a long run. Card 07 does the first two.",
  };
}

function solo(data) {
  const sizes = Object.keys(data.carries).filter((s) => s !== "14").sort((a, b) => b - a);
  const breakers = [...new Set(data.fans.map((f) => f.breaker))].sort((a, b) => a - b);
  const show = (id, v) => ({ wire: `3 ${gauge(v)}`, breaker: `${v} A`, pipe: `${v}" EMT` })[id];
  return {
    first: "Now size one on your own", again: "Here's another fan", all: "You got the whole row.", more: "Try another fan",
    cells: [["wire", "Wire"], ["ground", "Ground"], ["pipe", "Pipe"], ["breaker", "Breaker"]],
    book: () => [table(["Wire", "Carries", "Area, in²"], sizes.map((s) => [gauge(s), `${data.carries[s]} A`, data.area[s]])),
      table(["Pipe", "Room, in²"], data.pipes.map((p) => [`${p}"`, data.room[p]]))],
    jobs: data.fans.slice(1).map((f, k) => ({
      name: `EF-${k + 2}, ${hpText(f.hp)} hp, ${f.volts} V`, given: { ground: `1 ${gauge(f.ground)}` }, show,
      tell: [`This fan is ${hpText(f.hp)} hp at ${f.volts} volts. The motor table says ${f.table} amps. Same hot room, three hots, and the ground is #${f.ground}.`],
      remind: ["Wire: the table's amps plus 25 percent. Pick the smallest wire that carries it.", "Breaker: 2.5 times the table's amps, then up to the next standard size.",
        "Pipe: add up what the four wires take. Pick the smallest pipe with that much room."],
      groups: [{ id: "wire", title: "Wire", options: sizes.map((s) => [s, gauge(s)]) }, { id: "breaker", title: "Biggest breaker", options: breakers.map((b) => [b, `${b} A`]) },
        { id: "pipe", title: "Smallest pipe", options: data.pipes.map((p) => [p, `${p}"`]) }],
      right: { wire: f.wire, breaker: f.breaker, pipe: f.pipe },
      before: (node) => nameplate(node, { ...f, hpText: hpText(f.hp) }),
      after(node) {
        const at = Math.max(1, Math.min(sizes.length - 2, sizes.indexOf(f.wire)));
        wireBars(node, sizes.slice(at - 1, at + 2).map((size) => ({ size, amps: data.carries[size] })), f.need, f.wire);
      },
      why(id, got) {
        const carries = data.carries;
        if (id === "wire") return `${times(f.needMath)} is ${f.need} amps. ${got === f.wire ? `#${f.wire} carries ${carries[f.wire]}.`
          : Number(carries[got]) > Number(carries[f.wire]) ? `#${got} is enough, but #${f.wire} carries ${carries[f.wire]} and it's smaller.` : `#${got} stops at ${carries[got]}. #${f.wire} carries ${carries[f.wire]}.`}`;
        if (id === "breaker") return `${nextSize(f.breakerMath)}, so the most is ${f.breaker}.${got === f.breaker ? "" : Number(got) > Number(f.breaker) ? ` ${got} is over that.` : ` ${got} is under that.`}`;
        return `Three #${f.wire} and a #${f.ground} ground fill ${f.pipe} inch to ${f.fill[f.pipe]}.${got === f.pipe ? ` The limit is ${f.limit}.`
          : data.pipes.indexOf(got) < data.pipes.indexOf(f.pipe) ? ` In ${got} inch it's ${f.fill[got]}, over the ${f.limit} limit.` : ` It's under the ${f.limit} limit, so you don't need ${got} inch.`}`;
      },
    })),
  };
}

export default {
  terms: { ...pipeGuide.terms, ...heatGuide.terms, ...bendGuide.terms, ...motorGuide.terms }, last: "Next: turn it on", questions, done, solo,
  fills(data) {
    const f = data.fans[0];
    return { wire: [`3 ${gauge(f.wire)}`, "wire"], ground: [`1 ${gauge(f.ground)}`, "pipe", "seen"], pipe: [`${f.pipe}" EMT`, "pipe", "fixed"], breaker: [`${f.breaker} A`, "breaker"] };
  },
};
