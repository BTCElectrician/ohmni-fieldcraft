// The walk-through for card 06, matching bend. Words and pixels only: every radius, mark, spacing and limit named
// here is an input or is read from the matching-bend tool's own result (tests/test_walks.py runs each step and choice).

import { svg, group, clear, label, num, article } from "../kit/stage.js";
import { pipe } from "../kit/thumb.js";

const SIZES = ["1/2", "3/4", "1", "1-1/4", "1-1/2", "2", "2-1/2", "3", "3-1/2", "4"];
const GAPS = [[0.25, "1/4"], [0.5, "1/2"], [0.75, "3/4"], [1, "1"], [1.25, "1-1/4"], [1.5, "1-1/2"], [2, "2"], [3, "3"], [4, "4"], [6, "6"]];
const KINDS = { EMT: "EMT", RMC: "rigid", IMC: "IMC", "PVC 40": "PVC", "PVC 80": "PVC" };
const SMOOTH = "smooth", UNKNOWN = "unknown";

const inch = (v) => `${(GAPS.find(([n]) => n === v) || [])[1] || num(v, { digits: 3 })}"`;
const answerOf = (result, key) => String((result.answer || {})[key] || "");
const headOf = (result) => answerOf(result, "matching bend");
const first = (text) => (/^(\d[\d\-/.]*")/.exec(text) || [])[1] || "";
const stepOf = (result, start) => String(((result.steps || []).find((s) => s.label.startsWith(start)) || {}).result || "");
const inches = (text) => { const m = /^([\d.]+) in/.exec(text); return m ? Number(m[1]) : null; };   // a step's own decimal, for drawing
const checkOf = (result, start) => (result.checks || []).find((c) => c.name.startsWith(start)) || {};
const radiusCheck = (result) => checkOf(result, "New bend at least");
const newRadius = (result) => first(answerOf(result, "new radius"));
const wouldNeed = (result) => (/would (?:need an?|bend at) ([\d\-/.]+") radius/.exec(headOf(result)) || [])[1] || "";
const shotsOf = (result) => /(\d+) shots? of ([\d\-/.]+) degrees?, ([\d\-/.]+") apart/.exec(headOf(result));
const smooth = (inputs) => !(Number(inputs.existing_shots) > 1);
const oldRadius = (i) => (i.existing_centerline_radius_in !== undefined ? `${num(i.existing_centerline_radius_in, { digits: 3 })}" radius` : `${num(i.existing_outside_radius_in, { digits: 3 })}" to the back`);

// ---------- the picture: both pipes from above, on one centre ----------

const VIEW = [0, 0, 440, 306];
const CX = 232, CY = 28, REACH = 196, FLOOR = 158;
function build(root) {
  const art = group(root, {}), words = group(root, {});
  return ({ inputs, result, reveal }) => {
    clear(art); clear(words);
    const turn = (Number(inputs.angle) * Math.PI) / 180;
    const odOld = inches(stepOf(result, "Existing pipe outside")), odNew = inches(stepOf(result, "New pipe outside"));
    const rOld = inches(stepOf(result, "Existing bend, centerline")), rNew = inches(stepOf(result, "New pipe radius that keeps"));
    const per = REACH / Math.max(rOld + odOld / 2, (rNew || 0) + odNew / 2);
    const failed = !answerOf(result, "new radius");
    // The straight in, the bend round the shared centre, the straight out to the edge of the picture.
    const path = (r, bends = true) => {
      const R = r * per, y = CY + R;
      const from = y < FLOOR ? CX - 18 : 12;
      if (!bends) return `M${from} ${y} L${CX} ${y}`;
      const ex = CX + R * Math.sin(turn), ey = CY + R * Math.cos(turn);
      const out = Math.min((432 - ex) / Math.max(Math.cos(turn), 1e-6), (ey - 6) / Math.sin(turn));
      return `M${from} ${y} L${CX} ${y} A${R} ${R} 0 0 0 ${ex} ${ey} L${ex + Math.cos(turn) * out} ${ey - Math.sin(turn) * out}`;
    };
    const line = (x1, y1, x2, y2, style) => art.append(svg("line", { x1, y1, x2, y2, style }));
    const marks = (r, od, count, style) => {
      for (let k = 0; k < count; k++) {
        const a = (turn * (k + 0.5)) / count, in_ = (r - od * 0.62) * per, out = (r + od * 0.62) * per;
        line(CX + Math.sin(a) * in_, CY + Math.cos(a) * in_, CX + Math.sin(a) * out, CY + Math.cos(a) * out, style);
      }
    };
    const amber = "color-mix(in srgb, var(--amber) 55%, #fff)";
    pipe(art, path(rOld), Math.max(5, odOld * per));
    if (!smooth(inputs)) marks(rOld, odOld, Number(inputs.existing_shots), { stroke: "var(--ink-2)", "stroke-width": 1.6 });
    const drawable = rNew !== null && rNew > odNew / 2;
    if (reveal && drawable) {
      const shots = shotsOf(result);
      if (shots) {
        for (let k = 0; k < Number(shots[1]); k++) {
          const a = (turn * (k + 0.5)) / Number(shots[1]);
          line(CX, CY, CX + Math.sin(a) * rNew * per, CY + Math.cos(a) * rNew * per, { stroke: "var(--blue)", "stroke-width": 1, opacity: 0.45 });
        }
      }
      pipe(art, path(rNew), Math.max(4, odNew * per), { fill: failed ? "var(--fail-tint)" : amber });
      if (failed) art.append(svg("path", { d: path(rNew), style: { fill: "none", stroke: "var(--fail)", "stroke-width": 3, "stroke-dasharray": "8 7" } }));
      if (shots) marks(rNew, odNew, Number(shots[1]), { stroke: "var(--ink)", "stroke-width": 2.6 });
    } else if (drawable) pipe(art, path(rNew, false), Math.max(4, odNew * per), { fill: amber });
    if (reveal) art.append(svg("circle", { cx: CX, cy: CY, r: 5, style: { fill: "var(--blue)" } }));
    const say = (text, y, cls = "t-val", x = 12) => label(words, text, { x, y, size: 20, cls });
    say(`Old ${inputs.existing_trade_size}" ${KINDS[inputs.existing_conduit_type] || ""}`.trim(), 24, "t-name");
    say(oldRadius(inputs), 48);
    say(`New ${inputs.new_trade_size}" ${KINDS[inputs.new_conduit_type] || ""}`.trim(), 80, "t-name");
    say(`${inch(Number(inputs.gap_in))} gap, ${inputs.side}`, 104);
    if (!reveal) {
      if (drawable) label(words, "?", { x: CX + 12, y: CY + rNew * per + (inputs.side === "inside" ? 2 : 34), size: 40, cls: "t-big" });
      return;
    }
    const shots = shotsOf(result);
    say(failed ? (wouldNeed(result) ? `New curve: ${wouldNeed(result)} radius. Too tight` : "No curve keeps that gap")
      : `New curve: ${newRadius(result)} radius${shots ? "" : ", one bend"}`, 274, "t-name");
    if (shots) say(`${shots[1]} shot${shots[1] === "1" ? "" : "s"} of ${shots[2]}°, ${shots[3]} apart`, 298);
  };
}

// ---------- the job ----------

function job(a) {
  const r = a.radius, out = {
    existing_trade_size: a.old, existing_conduit_type: a.kind,
    ...(r.back !== undefined ? { existing_outside_radius_in: r.back } : { existing_centerline_radius_in: r.center }),
    angle: a.angle, new_trade_size: a.size, new_conduit_type: a.kind, gap_in: a.gap, side: a.side,
  };
  if (a.shots !== SMOOTH) out.existing_shots = a.shots.shots;
  if (a.leg && a.leg !== UNKNOWN) out.to_existing_leg_in = a.leg.leg;
  if (a.start && a.start !== UNKNOWN) out.to_existing_start_in = a.start.start;
  if (a.shoe && a.shoe !== UNKNOWN) out.new_bend_radius_in = a.shoe.shoe;
  return out;
}
const pvc = (a) => String(a.kind).startsWith("PVC");
const fromEnd = (inputs) => inputs.to_existing_leg_in !== undefined || inputs.to_existing_start_in !== undefined;

// Where every mark is measured from, and the marks themselves.
function layout(result, inputs) {
  const from = fromEnd(inputs) ? "from the end of your new pipe" : "from the start line";
  const said = [];
  if (!fromEnd(inputs)) {
    said.push("Square a line across from where the old bend starts onto your new pipe. That's your start line." + (smooth(inputs) ? ""
      : " On a bend made of [shots], the start is half a space before the middle of its first shot."));
  }
  const marks = answerOf(result, "shot marks").replace(/ (?:from the end|past the start).*$/, "").split(", ").filter(Boolean);
  const middle = first(answerOf(result, "middle of the bend"));
  if (marks.length > 12) said.push(`Put the first mark ${marks[0]} ${from}, and the last at ${marks[marks.length - 1]}. Tap “See all the work” for every mark.`);
  else if (marks.length) said.push(`Marks, ${from}: ${marks.join(", ")}.`);
  if (marks.length) said.push("Each mark is the middle of a shot. Put your bender's [center mark] on it, not the arrow. Measure them all from the same place, never mark to mark.");
  else if (middle && inputs.new_bend_radius_in !== undefined) said.push(`Put your bender's [center mark] ${middle} ${from}.`);
  return said;
}

export default {
  steps: ["Guess", "Try it", "Your job"],
  terms: {
    shots: "small bends, a few degrees each. Enough of them in a row make one big, smooth-looking curve.",
    "center radius": "the distance from the middle of the circle to the middle of the pipe. Bender charts call it centerline radius, or CLR.",
    "center mark": "the point on the bender that lands in the middle of the bend. Often a notch or a teardrop. Your bender's instructions show it.",
    shoe: "the curved part of the bender that the pipe wraps around.",
    offset: "two bends that move a pipe over and keep it going the same way.",
  },
  picture: { view: VIEW, build, describe: (i) => `An existing ${i.existing_trade_size} inch pipe making a ${num(i.angle, { digits: 1 })} degree bend, seen from above. A new ${i.new_trade_size} inch pipe comes in on the ${i.side} of it, ${inch(Number(i.gap_in))} away.` },
  against: (result) => {
    const said = String(radiusCheck(result).detail || "");
    const limit = (/(?:at least the|under the) ([\d\-/.]+")/.exec(said) || [])[1];
    if (!limit) return "";
    if (/heat/.test(said)) return `Heated PVC this size can't bend tighter than ${limit}.`;
    return /segment-bend/.test(said) ? `Pipe this size can't be bent in shots tighter than ${limit}.` : `Pipe this size can't bend tighter than ${limit}.`;
  },

  guess: {
    title: "Follow the big pipe around the corner",
    say: (i) => [`A ${i.existing_trade_size} inch ${i.existing_conduit_type} already turns a 90 with a ${i.existing_centerline_radius_in} inch [center radius].`,
      `You're running a new ${i.new_trade_size} inch ${i.new_conduit_type} on the ${i.side} of it. The foreman wants ${i.gap_in} inch between them, all the way around.`],
    ask: "How do you bend the new pipe?",
    choices: [
      { label: "The same curve as the big pipe", right: (r, i) => inches(stepOf(r, "New pipe radius that keeps")) === Number(i.existing_centerline_radius_in) },
      { label: "One 90 on your bender", right: (r) => !shotsOf(r) },
      { label: "A tighter curve, in a lot of small bends", right: (r, i) => Boolean(shotsOf(r)) && inches(stepOf(r, "New pipe radius that keeps")) < Number(i.existing_centerline_radius_in) },
    ],
    right: (r) => `Right. ${shotsOf(r)[1]} small bends, on a tighter curve.`,
    wrong: (r) => `It takes ${shotsOf(r)[1]} small bends, on a tighter curve.`,
    why: (r) => `Both bends share one center, so the inside pipe needs a smaller circle: ${article(newRadius(r))} radius. That's still bigger than your bender's curve. ` +
      `So you walk it around in [shots] of ${shotsOf(r)[2]} degrees.`,
    next: "Next: change the gap",
  },

  turn: {
    title: "Now spread the pipes apart",
    say: () => ["Somebody wants more room between them. Tap + and watch the new pipe's curve."],
    unit: "step", less: "Less gap", more: "More gap",
    values: [0.5, 1, 2, 4, 6],
    get: (i) => i.gap_in,
    set: (i, v) => { i.gap_in = v; return i; },
    show: (v) => (v === 0.5 ? "1/2" : String(v)),
    label: (v, i) => `inch gap, ${i.side}`,
    over: (r) => [`Too tight. That gap leaves the inside pipe ${wouldNeed(r) ? `${article(wouldNeed(r))} radius` : "no room to turn"}. Close the gap, or run it on the outside.`],
    under: (r, i) => {
      const shoe = /your shoe is ([\d\-/.]+") or less/.exec(checkOf(r, "Your bender").detail || "");
      if (i.side === "outside") return [`On the outside the curve gets wider, not tighter: ${article(newRadius(r))} radius. No trouble to bend.`];
      if (shoe) return [`The curve is tighter now, ${article(newRadius(r))} radius. It only works if your bender's [shoe] is ${shoe[1]} or less.`];
      return [`The new pipe needs ${article(newRadius(r))} radius. Any bender for this pipe can do that in [shots].`];
    },
    fix: (i) => (i.side === "inside" ? { label: "Run it on the outside", inputs: { ...i, side: "outside" }, after: "Same gap, outside the bend." } : null),
    next: "Next: your job",
  },

  questions: [
    { id: "kind", short: "Pipe", title: "What kind of pipe are they?", few: true,
      where: "The letters are on the pipe. This is for when the old and new pipe are the same kind. If they're different, or either one is coated, tap “Show everything”.",
      options: () => [
        { value: "EMT", label: "EMT", note: "Thin wall, set-screw or compression fittings" },
        { value: "RMC", label: "Rigid (RMC or GRC)", note: "Heavy wall, threaded" },
        { value: "IMC", label: "IMC", note: "Threaded, lighter than rigid" },
        { value: "PVC 40", label: "PVC schedule 40", note: "Gray plastic, bent with heat" },
        { value: "PVC 80", label: "PVC schedule 80", note: "Gray plastic, thicker wall" },
      ] },
    { id: "old", short: "Old pipe", title: "What size is the pipe already there?",
      where: "Use the trade size. It's on the pipe, its fittings or the print.",
      options: (a) => [...SIZES, ...(["EMT", "IMC"].includes(a.kind) ? [] : ["5", "6"])].map((v) => ({ value: v, label: `${v}"` })) },
    { id: "angle", short: "Bend", title: "How far does the old pipe turn?",
      where: "Lay a protractor or an angle finder on each straight side of the bend. If it bends twice to step over, that's an [offset]: tap “Show everything”.",
      options: () => [90, 60, 45, 30, 22.5].map((v) => ({ value: v, label: `${v}°` })) },
    { id: "shots", short: "Old bend", title: "Is the old bend one smooth curve?", few: true,
      where: "Look along the pipe. Flat spots and faint kinks mean it was bent in [shots]. If so, count them.",
      options: () => [{ value: SMOOTH, label: "One smooth curve", note: "One bend, or a factory elbow", told: "Smooth" }],
      fields: () => [{ id: "shots", label: "If not, how many shots", min: 2, max: 45, whole: true }],
      told: (a) => `${a.shots.shots} shots` },
    { id: "radius", short: "Old radius", title: "How big is the old bend's curve?",
      where: "Best: the [center radius] off the bender's chart or the elbow's cut sheet. A smooth 90 can be measured too. Hold a straightedge along the back of each " +
        "leg. Measure from where they cross to where the pipe curves away. Can't get either one? Stop here. Every mark depends on it.",
      fields: (a) => (a.angle === 90 && a.shots === SMOOTH
        ? [{ id: "center", label: "Center radius", unit: "in", min: 4, max: 120, optional: true, note: "Off the chart. Type a half as .5" },
          { id: "back", label: "Or, measured on the back", unit: "in", min: 4, max: 120, optional: true, note: "From where the straightedges cross" }]
        : [{ id: "center", label: "Center radius", unit: "in", min: 4, max: 120, note: "Type a half as .5" }]),
      check: (v) => (v.center === undefined && v.back === undefined ? "Fill in one of them." : v.center !== undefined && v.back !== undefined ? "Fill in only one of them." : ""),
      told: (a) => (a.radius.back !== undefined ? `${num(a.radius.back, { digits: 3 })} in, on the back` : `${num(a.radius.center, { digits: 3 })} in, center`) },
    { id: "size", short: "New pipe", title: "What size is the new pipe?",
      where: "The trade size of the pipe you're about to bend.",
      options: () => SIZES.map((v) => ({ value: v, label: `${v}"` })) },
    { id: "side", short: "Side", title: "Which side of the old bend is the new pipe on?", few: true,
      where: "Stand so you can see the bend as an L. If the two pipes sit side by side and turn the same way together, like a rack going up a wall, stop here. Those get the same bend.",
      options: () => [{ value: "inside", label: "Inside the turn", note: "The short way around" }, { value: "outside", label: "Outside the turn", note: "The long way around" }] },
    { id: "gap", short: "Gap", title: "How much space do you want between them?",
      where: "Pipe wall to pipe wall, not center to center. Check the print or ask your foreman. Couplings and straps are fatter than the pipe, so leave them room.",
      options: () => GAPS.map(([v, t]) => ({ value: v, label: `${t}"`, told: `${t} in` })) },
    { id: "leg", short: "Distance", title: "How far is it to the old pipe's turned leg?", when: (a) => a.angle === 90,
      where: "Lay your new pipe where it will run. Measure along it, from its end to the near face of the old pipe's other leg.",
      fields: () => [{ id: "leg", label: "End of new pipe to old leg", unit: "in", min: 1, max: 240, note: "Type 1/2 as .5, 1/4 as .25" }],
      options: () => [{ value: UNKNOWN, label: "I'll mark a start line instead", told: "Start line" }] },
    { id: "start", short: "Distance", title: "How far is it to where the old bend starts?", when: (a) => a.angle !== 90 && a.shots === SMOOTH,
      where: "Hold a straightedge on the old pipe's straight run. The bend starts where the pipe leaves it. Measure along your new pipe, from its end to there.",
      fields: () => [{ id: "start", label: "End of new pipe to the bend", unit: "in", min: 1, max: 240, note: "Type 1/2 as .5, 1/4 as .25" }],
      options: () => [{ value: UNKNOWN, label: "I'll mark a start line instead", told: "Start line" }] },
    { id: "shoe", short: "Your bender", title: "What is your bender's radius?", when: (a) => !pvc(a),
      where: "The [center radius] of the [shoe] for the new pipe. It's cast on the bender, or on its chart.",
      fields: () => [{ id: "shoe", label: "Center radius", unit: "in", min: 4, max: 60, note: "Type a half as .5" }],
      options: () => [{ value: UNKNOWN, label: "I don't know", told: "Not known" }] },
  ],

  run: async (a) => job(a),

  outcome(result, a, inputs) {
    const states = (result.checks || []).map((c) => c.state);
    const radius = radiusCheck(result), bender = checkOf(result, "Your bender"), clears = checkOf(result, "Pipes clear");
    const outside = a.side === "inside" ? { label: "Try the outside", answers: { side: "outside" } } : null;
    const other = a.side === "inside" ? " Or run it on the outside." : "";
    if (states.includes("fail")) {
      const text = String(radius.detail || "");
      const gap = (/to segment it, ((?:close|open) the gap to [\d\-/.]+" or (?:less|more))/.exec(text) || /((?:Close|Open) the gap to [\d\-/.]+" or (?:less|more))/.exec(text) || [])[1];
      if (!answerOf(result, "new radius")) {
        return { good: false, lead: "It can't follow this bend.", next: outside, todo: [
          wouldNeed(result) ? `It would have to curve on ${article(wouldNeed(result))} radius. That's too tight for ${a.size} inch pipe.` : `The gap you want leaves the ${a.size} inch pipe no room to turn.`,
          ...(gap ? [`${gap[0].toUpperCase()}${gap.slice(1)}.${other}`] : [`Moving it closer won't be enough. ${a.side === "inside" ? "Run it on the outside, or ask" : "Ask"} your foreman before you bend.`])] };
      }
      if (clears.state === "fail") return { good: false, lead: "The two pipes would hit in the bend.", next: outside, todo: ["Leave more gap, then check it again."] };
      return { good: false, lead: "Your bender can't make this curve.", next: outside, todo: [
        `The new pipe needs ${article(newRadius(result))} radius. ${bender.state === "fail" ? "Shots can't come out tighter than the [shoe]" : "That's too tight to make in [shots]"}, and yours is ${num(a.shoe.shoe, { digits: 3 })}".`,
        `Find a smaller shoe.${other}`] };
    }
    if (states.includes("marginal")) {
      const shoe = /your shoe is ([\d\-/.]+") or less/.exec(bender.detail || "");
      return { good: false, lead: "It depends on your bender.", next: outside, todo: [
        shoe ? `This works only if your [shoe] has a radius of ${shoe[1]} or less.` : `This takes a [shoe] with ${article(newRadius(result))} radius, in one bend. It's too tight to make in [shots].`,
        "Read it off the bender or its chart, then change that answer. Don't bend it until you know."] };
    }
    const shots = shotsOf(result), back = first(answerOf(result, "back of the 90 lands at")), tight = /yes, (.+?) at the tightest/.exec(answerOf(result, "pipes clear"));
    const lead = shots ? `Bend it in ${shots[1]} shot${shots[1] === "1" ? "" : "s"} of ${shots[2]}°, ${shots[3]} apart.`
      : pvc(a) ? `Heat it and bend it around a form with ${article(newRadius(result))} radius.` : "Your bender makes this in one bend.";
    const todo = layout(result, inputs);
    if (pvc(a)) {
      todo.push(`The form's radius is to the middle of the pipe. The bend starts ${first(answerOf(result, "start mark")) && fromEnd(inputs) ? `${first(answerOf(result, "start mark"))} from the end of your pipe` : "at the start line"} and ` +
        `ends at ${first(answerOf(result, "end of bend"))}.`);
    } else if (shots) todo.push("Check the angle every few shots. Pipe springs back a little.");
    if (back && fromEnd(inputs)) todo.push(`When it's done, the back of the 90 should be ${back} from the end of your pipe.`);
    if (tight) todo.push(`The gap closes to ${tight[1]} at its tightest.`);
    if ((result.warnings || []).some((w) => w.startsWith("Under 1/4 inch of air"))) todo.push("That's not much air in the bend. Keep couplings and straps out of it, or they'll hit.");
    return { good: true, lead, todo };
  },

  counted: (a, result) => [`This trusts the radius you gave for the old bend. If that's off, every mark is off.${a.shoe === UNKNOWN && (result.checks || []).every((c) => c.state === "pass") ? " You didn't give your bender's radius, so a yes here means any normal shoe for this size works." : ""}` +
    " It's figured for one bend, with both pipes in the same flat plane. Couplings, straps and springback aren't counted."],

  more: [
    { text: "Room for couplings and straps. They're fatter than the pipe." },
    { text: "Anything else near the bend: steel, duct, sprinkler pipe." },
    { text: "How many wires the new pipe can take.", href: "card.html?card=02", link: "Conduit fill, card 02" },
    { text: "Total bends between pull points. The code stops you at 360 degrees." },
  ],

  refused(needs) {
    const said = needs.join(" ");
    const old = /centerline radius at ([\d\-/.]+"), under the ([\d\-/.]+") .*? tightest for (\S+) inch/.exec(said);
    if (old) return `That old radius can't be right. It comes to ${old[1]}, and ${old[3]} inch pipe can't bend tighter than ${old[2]}. Measure it again.`;
    const shoe = /shoe radius of ([\d\-/.]+") is under the ([\d\-/.]+") .*? smallest for (\S+) inch/.exec(said);
    if (shoe) return `That bender radius can't be right. A shoe for ${shoe[3]} inch pipe is ${shoe[2]} or more, and you gave ${shoe[1]}. Read it again.`;
    const behind = /would start ([\d\-/.]+") behind the end/.exec(said);
    if (behind) return `The bend would have to start ${behind[1]} before the end of your new pipe. Move the pipe back, or measure from a coupling farther back.`;
    return "";
  },

  // A made-up job, for someone with none in front of them. tests/test_walks.py answers it from what is found.
  practice: {
    say: "A big rigid pipe is already up and turns a 45. Yours has to follow it on the inside.",
    found: {
      kind: "Both pipes are threaded, heavy wall, and stamped RMC.",
      old: "The coupling on it says 4\".",
      angle: "The angle finder reads 45° between the two straight sides.",
      shots: "No flat spots and no kinks.",
      radius: "The elbow's cut sheet says center radius 24 inches.",
      size: "The print says 1\" for the new one.",
      side: "Seen as an L, yours is on the inside of the turn.",
      gap: "The foreman wants 2 inches, wall to wall.",
      start: "Nothing to measure from yet. You'll mark a line.",
      shoe: "Cast on the shoe: 6 inch center radius.",
    },
    answers: { kind: "RMC", old: "4", angle: 45, shots: "smooth", radius: { center: 24 }, size: "1", side: "inside", gap: 2, start: "unknown", shoe: { shoe: 6 } },
  },
};
