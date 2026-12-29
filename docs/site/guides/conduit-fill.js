// The walk-through for card 02, conduit fill. Words only: every figure, limit and pipe size named here is
// read from the conduit-fill tool's own result, and tests/test_site.py runs each step and every choice.

const EACH = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve"];
const SIZES = ["1/2", "3/4", "1", "1-1/4", "1-1/2", "2", "2-1/2", "3", "3-1/2", "4", "5", "6"];
const WIRES = ["14", "12", "10", "8", "6", "4", "3", "2", "1", "1/0", "2/0", "3/0", "4/0", "250", "300", "350", "400", "500", "600", "750"];
const FIND = "find";         // "I need the size"
const NONE = "none";

const gauge = (size) => (/^\d+$/.test(size) && Number(size) < 100 ? `#${size}` : size);
const answerOf = (result, key) => String((result.answer || {})[key] ?? "");
const smallest = (result) => {
  const found = /^([\d\-/]+) inch /.exec(answerOf(result, "smallest pipe that works"));
  return found ? found[1] : null;
};
// The calculator's own warning, when three wires can wedge in a bend: a pass must not hide it.
const jams = (result) => (result.warnings || []).some((w) => w.startsWith("Jam ratio"));
const detailOf = (result) => String(((result.checks || [])[0] || {}).detail || "");
// Chapter 9 Note 7, when the calculator used it: how many fit by area, and how many that permits.
const roundsUp = (result) => /Note 7: ([\d.]+) fit, (\d+) permitted/.exec(detailOf(result));
// A pass whose percent reads over the limit has to say why, or it looks like a mistake.
function overButAllowed(result) {
  const note = roundsUp(result);
  const limit = answerOf(result, "limit");
  if (note) {
    return [`That reads over ${limit}, and the code still allows it. When every wire is the same size, a count of .8 or more ` +
      `rounds up: ${note[1]} fit, so ${note[2]} ${note[2] === "1" ? "is" : "are"} allowed (Chapter 9, Table 1, Note 7).`];
  }
  return parseFloat(answerOf(result, "fill")) > parseFloat(limit)
    ? [`That reads a hair over ${limit}, and it still passes. These wires are inside the area the code book prints for this pipe.`] : [];
}
const row = (size, count, insulation, said) => ({ size, count, insulation, ...(said === "no" ? { compact: false } : {}) });

function job(a, size) {
  const conductors = [row(a.wire, a.count, a.jacket, a.said)];
  if (a.ground !== NONE) conductors.push(row(a.ground, 1, a.jacket, a.said));
  return { conduit_type: a.pipe, trade_size: size, conductors, nipple: false };
}

export default {
  steps: ["Guess", "Break it", "Your job"],
  against: (result, inputs) => {
    const n = answerOf(result, "wire count");
    return `The limit is ${answerOf(result, "limit")} for ${n} wire${n === "1" ? "" : "s"}${inputs.conductors.length > 1 ? ", counting the ground" : ""}.`;
  },
  terms: {
    EMT: "thin-wall steel or aluminum pipe, the kind joined with set-screw or compression fittings.",
    THHN: "the most common building wire. The letters are printed on the jacket, often as THHN/THWN-2.",
    ground: "the equipment ground, usually the green or bare wire. It takes up room like any other wire.",
    neutral: "the grounded wire, usually white or gray. It counts too.",
    COMPACT: "strands squeezed together to make the wire skinnier. It is common on aluminum.",
  },

  guess: {
    title: "Will they all go in?",
    say: (inputs) => {
      const [feeder, ground] = inputs.conductors;
      return [`You are pulling ${EACH[feeder.count]} ${gauge(feeder.size)} [${feeder.insulation}] wires, three hots and a [neutral], ` +
        `plus a ${gauge(ground.size)} [ground], in ${inputs.trade_size} inch [${inputs.conduit_type}].`];
    },
    ask: "Drawn to scale. Does the code allow it?",
    yes: "Yes, it fits",
    no: "No, too full",
    right: "Right. It fits, but only just.",
    wrong: "It does fit, but only just.",
    why: "It looks like there is plenty of room left. That room is on purpose. The wires need it to pull without " +
      "tearing the jacket, and to let heat out.",
    next: "Next: break it",
  },

  turn: {
    title: "Now add a wire",
    say: (inputs) => [`Somebody wants a spare in there. Tap + to add another ${gauge(inputs.conductors[0].size)}.`],
    unit: "wire",
    label: (n) => `wire${n === 1 ? "" : "s"}, plus the ground`,
    min: 1, max: 8,
    get: (inputs) => inputs.conductors[0].count,
    set: (inputs, n) => { inputs.conductors[0].count = n; return inputs; },
    over: (result) => ["Too full, even though it looks like it has room. Every wire counts: hots, neutrals, spares and the ground." +
      (smallest(result) ? " You can take one out, or go up a pipe size." : "")],
    under: () => ["It fits. Keep adding and see where it stops."],
    fix: (inputs, result) => {
      const size = smallest(result);
      return size ? { label: `Try ${size} inch ${inputs.conduit_type}`, inputs: { ...inputs, trade_size: size }, after: `Same wires, ${size} inch pipe.` } : null;
    },
    next: "Next: your job",
  },

  // How a feeder is written on a one-line or a feeder schedule. Each question marks its own part.
  tag: ["(4)", " ", "1/0", " ", "THHN", " + ", "(1) #6 G", " in ", "1-1/2\"", " ", "EMT"],

  questions: [
    { id: "pipe", short: "Pipe", title: "What kind of pipe?", tag: 10, few: true,
      where: "Look for the letters printed or stamped on the pipe. If it isn't up yet, look at the print or the spec. " +
        "Flex, or anything else not listed? Stop here: this card doesn't have its size.",
      options: () => [
        { value: "EMT", label: "EMT", note: "Thin wall, set-screw or compression fittings" },
        { value: "RMC", label: "Rigid (RMC or GRC)", note: "Heavy wall, threaded" },
        { value: "IMC", label: "IMC", note: "Threaded, lighter than rigid" },
        { value: "PVC 40", label: "PVC schedule 40", note: "Gray plastic" },
        { value: "PVC 80", label: "PVC schedule 80", note: "Gray plastic, thicker wall" },
      ] },
    { id: "size", short: "Pipe size", title: "What size pipe?", tag: 8,
      where: "Use the trade size, the one you would order it by. It is on the pipe or on the print.",
      options: () => [{ value: FIND, label: "I don't know. Find it for me", told: "Find it for me", wide: true },
        ...SIZES.map((s) => ({ value: s, label: `${s}"` }))] },
    { id: "wire", short: "Wire size", title: "What size wire?", tag: 2,
      where: "Read it off the jacket or the reel. Leave the [ground] for later. Copper or aluminum doesn't matter for this one. " +
        "Not listed? Tap “Show everything” and type it in.",
      options: () => WIRES.map((s) => ({ value: s, label: gauge(s) })) },
    { id: "jacket", short: "Wire type", title: "What does the jacket say?", tag: 4, few: true,
      where: "The letters are printed along the wire, right after the size. If it says anything else, stop here: its size " +
        "isn't one this walk-through knows.",
      options: () => [
        { value: "THHN", label: "THHN or THWN-2", note: "The most common. Often both are printed" },
        { value: "XHHW", label: "XHHW or XHHW-2", note: "Common on bigger feeders and aluminum" },
      ] },
    { id: "count", short: "How many", title: "How many of that wire in this pipe?", tag: 0,
      where: "Count the hots, the neutrals and any spares. Leave out the [ground]. That's the next question. If the pipe " +
        "also holds another size of wire, or more than 12, tap “Show everything” and list every wire there.",
      options: () => EACH.slice(1).map((_, i) => ({ value: i + 1, label: String(i + 1) })) },
    { id: "ground", short: "Ground", title: "What size is the ground?", tag: 6,
      where: "It's the G on the print, and usually the green wire. If yours is bare, pick its size anyway: bare is a little " +
        "skinnier, so the answer stays on the safe side.",
      options: () => [{ value: NONE, label: "No ground wire in this pipe", told: "None", wide: true }, ...WIRES.map((s) => ({ value: s, label: gauge(s) }))] },
  ],

  // "Find it for me" takes two runs: one to ask the tool for its smallest pipe, one to check that pipe.
  async run(a, ask) {
    if (a.size !== FIND) return job(a, a.size);
    const top = SIZES[SIZES.length - 1];
    return job(a, smallest(await ask(job(a, top))) || top);
  },

  outcome(result, a, inputs) {
    const state = ((result.checks || [])[0] || {}).state;
    const size = smallest(result);
    const pipe = answerOf(result, "pipe");
    if (state === "pass") {
      return { good: true, lead: a.size === FIND ? `Use ${pipe}.` : `${pipe} takes these wires.`, todo:
        [...overButAllowed(result),
        a.size === FIND ? "That is the smallest size sure to work." : size && size !== inputs.trade_size ? `${size} inch would take them too.` : "It is also the smallest size sure to work.",
        ...(jams(result) ? ["Watch the bends. Three wires this size can wedge side by side in this pipe. Go up a size, or expect a hard pull."] : [])] };
    }
    const up = size ? { label: `Try ${size} inch`, answers: { size } } : null;
    const split = "No single pipe of this kind takes them all. Split the wires into two pipes, or ask your foreman.";
    if (state === "fail") {
      return { good: false, lead: `${pipe} is too full.`, next: up, todo: [size ? `Go to ${size} inch, or take wires out.` : split,
        "If this pipe is 24 inches or shorter, the code allows more. Tap “See all the work” and set it as a nipple."] };
    }
    // Not sure: the tool asks whether the wire is compact stranded, which is skinnier than the table's.
    const about = roundsUp(result) ? "If the wire is regular stranded, it fits. If it's [COMPACT], its real size has to be checked."
      : "If the wire is regular stranded, it's too full. If it's [COMPACT], it may fit.";
    if (a.said === "yes") {
      return { good: false, lead: "It depends on that wire's real size.", next: up, todo:
        [`Get the diameter off the cable sheet and have the fill checked with it.${size ? ` Or go to ${size} inch and be done.` : ""}`] };
    }
    return { good: false, lead: "One more thing to check.", todo: [about], next: up,
      ask: { say: "Does the jacket or the reel tag say COMPACT?", options: [{ value: "no", label: "No" }, { value: "yes", label: "Yes" }] } };
  },

  counted: (a) => [`Only the wires above are counted. If anything else is in the pipe, this answer is wrong. Figured as a run longer ` +
    `than 24 inches.${a.ground === NONE ? "" : ` The ground is counted as insulated, ${a.jacket} like the rest.`}`],

  more: [
    { text: "The pull. Long runs and a lot of bends can hang up even when the fill passes." },
    { text: "The heat. More than three wires carrying current means each one is allowed less.", href: "card.html?card=08", link: "Wire derating, card 08" },
    { text: "Your code book and your inspector have the last word." },
  ],

  // A made-up job, for someone with none in front of them. tests/test_walks.py answers it from what is found.
  practice: {
    say: "A feeder goes in a pipe that's already up.",
    found: {
      pipe: "It's thin wall with set-screw fittings, and it's stamped EMT.",
      size: "The fittings are 2\", and so is the pipe on the print.",
      wire: "The jacket says 3/0 AWG CU.",
      jacket: "Right after the size it says THHN/THWN-2.",
      count: "Three hots and a neutral, all the same size.",
      ground: "One green wire, marked 6 AWG.",
    },
    answers: { pipe: "EMT", size: "2", wire: "3/0", jacket: "THHN", count: 4, ground: "6" },
  },
};
