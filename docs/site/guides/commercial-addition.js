// The walk-through for card 04, adding a motor to a feeder. Words and pixels only: every figure named here is an
// input or is read from the commercial-addition tool's own result (tests/test_walks.py runs each step and choice).

import { svg, group, clear, label, gauge, num } from "../kit/stage.js";
import { motorBody } from "../kit/thumb.js";

// Horsepower with its full-load current: Table 430.250's 460 V column, the one a 480 V motor uses.
const MOTORS = [["1", "2.1"], ["1.5", "3"], ["2", "3.4"], ["3", "4.8"], ["5", "7.6"], ["7.5", "11"], ["10", "14"], ["15", "21"], ["20", "27"],
  ["25", "34"], ["30", "40"], ["40", "52"], ["50", "65"], ["60", "77"], ["75", "96"], ["100", "124"]];
// The same table's 208 V column, for the panel job on the front page (path/panel.js). No figure is in both columns.
const AT_208 = [["3", "10.6"], ["5", "16.7"], ["7.5", "24.2"], ["10", "30.8"], ["15", "46.2"], ["20", "59.4"]];
const HP = Object.fromEntries([...MOTORS, ...AT_208].map(([hp, amps]) => [amps, hp]));
const AMPS = Object.fromEntries(MOTORS);
const NONE = "none", UNSURE = "unsure";
const MOST = 12;

const box = (inputs) => inputs.alternatives[0].boundaries[0];
const found = (result) => result.answer.alternatives[0].boundaries[0];
const olds = (inputs) => [...((box(inputs).motor_group || {}).existing_rating_current_a || [])].sort((a, b) => Number(b) - Number(a));
const news = (inputs) => ((box(inputs).motor_group || {}).added_rating_current_a || [])[0];
const hp = (amps) => `${HP[amps]} hp`;
const over = (result) => found(result).exceeds_established_demand_capacity;
// Whole VA, unless that would print the same number for the load and a limit it does not equal.
const va = (text, beside = null) => (beside !== null && num(text) === num(beside) && Number(text) !== Number(beside) ? num(text, { digits: 2 }) : num(text));
const after = (result, inputs) => (found(result).demand_after_or_sensitivity_va == null ? null : va(found(result).demand_after_or_sensitivity_va, box(inputs).capacity_limit_va ?? null));
// Whose 25% it is once the new one is on: the old biggest keeps it on a tie.
const moved = (result) => {
  const g = found(result).motor_group;
  return Boolean(g) && Number(g.after_largest_motor_a) > Number(g.before_largest_motor_a);
};

const VIEW = [0, 0, 440, 300];
function build(root) {
  const art = group(root, {}), words = group(root, {});
  return ({ inputs, result, reveal }) => {
    clear(art); clear(words);
    const b = box(inputs), r = found(result), was = olds(inputs), added = news(inputs);
    const say = (text, o) => label(words, text, { size: 21, ...o });
    const line = (x1, y1, x2, y2, w) => art.append(svg("line", { x1, y1, x2, y2, style: { stroke: "var(--ink)", "stroke-width": w } }));
    say(`${b.voltage_ll_v} V feeder`, { x: 12, y: 24, cls: "t-name" });
    line(12, 42, 428, 42, 8);
    // The biggest two that are there now, and the new one in amber. Bigger motor, bigger drawing; not to scale.
    const row = [...was.slice(0, 2).map((amps) => ({ amps })), { amps: added, fresh: true }];
    const top = Math.max(...row.map((m) => Number(m.amps) || 1));
    const biggest = reveal && r.motor_group ? (moved(result) ? row.length - 1 : 0) : -1;
    row.forEach((m, i) => {
      const x = row.length === 1 ? 220 : row.length === 2 ? 110 + i * 200 : 74 + i * 134;
      const s = 0.4 + 0.24 * Math.sqrt((Number(m.amps) || top) / top);
      const motor = motorBody(art, { x, y: 166 - 54 * s, s, fill: m.fresh ? "var(--amber)" : "#c9d3df" });
      line(motor.lead[0], 42, motor.lead[0], motor.lead[1], 4);
      say(`${m.amps ? hp(m.amps) : "?"}${m.fresh ? ", new" : ""}`, { x, y: 192, anchor: "middle", cls: "t-val" });
      if (i !== biggest) return;
      art.append(svg("rect", { x: x + 2, y: 54, width: 72, height: 28, rx: 4, style: { fill: "color-mix(in srgb, var(--copper) 30%, var(--sheet))", stroke: "var(--copper)", "stroke-width": 2 } }));
      say("+25%", { x: x + 38, y: 75, anchor: "middle", cls: "t-val" });
    });
    if (was.length > 2) say(`and ${was.length - 2} more`, { x: 428, y: 24, anchor: "end", cls: "t-val" });
    const now = b.baseline_demand_va, limit = b.capacity_limit_va;
    const then = reveal ? r.demand_after_or_sensitivity_va : null, shown = then ?? now;
    if (shown == null) return;
    const state = then == null ? "none" : r.reasons.length ? "hold" : r.exceeds_established_demand_capacity === true ? "fail" : r.exceeds_established_demand_capacity === false ? "pass" : "none";
    gauge(art, { x: 12, y: 220, w: 416, h: 22 }).update({ value: Number(shown), limit: limit == null ? null : Number(limit), scale: Math.max(Number(shown), Number(limit) || 0) * 1.12, state });
    say(then == null ? `Now: ${va(now)} VA` : `After: ${after(result, inputs)} VA`, { x: 12, y: 280, cls: "t-val" });
    if (limit != null) say(`Limit ${va(limit)}`, { x: 428, y: 280, anchor: "end", cls: "t-val" });
  };
}

const list = (was) => (was === NONE ? [] : MOTORS.filter(([size]) => was[`m${size}`]).reverse().flatMap(([size, amps]) => Array(was[`m${size}`]).fill(amps)));
const plenty = (was) => Object.values(was).reduce((a, b) => a + b, 0);

function job(a) {
  const plain = a.kind === "motor";
  const demand = plain && a.demand !== NONE ? a.demand.va : null, limit = plain && a.limit !== NONE ? a.limit.va : null;
  return {
    scenario_id: "walk-through-job",
    ...(plain ? { addition_is_three_wire_no_neutral_confirmed: true, connection_source_ref: "Told to the walk-through: a three-phase motor with no neutral" } : {}),
    alternatives: [{
      label: plain ? "Motor group from Table 430.250, 460 V column" : "Not an ordinary motor, so not worked from horsepower",
      source_ref: "Motor sizes as picked in the walk-through",
      boundaries: [{
        label: "Your feeder, 480 V", voltage_ll_v: "480", source_ref: "Feeder facts as typed into the walk-through",
        ...(demand === null ? {} : { baseline_demand_va: String(demand) }),
        ...(demand !== null && a.current === "yes" ? { baseline_demand_includes_existing_group_and_other_loads_unchanged_confirmed: true } : {}),
        delta_method: "ordinary_motor_group",
        ...(plain ? { motor_group: {
          existing_rating_current_a: list(a.was), added_rating_current_a: [AMPS[a.hp]],
          source_ref: "Table 430.250, 460 V column, for the horsepower picked in the walk-through",
          ordinary_43024_same_voltage_balanced_group_confirmed: true,
          complete_group_currents_and_4306_or_430122d_basis_confirmed: true,
          bypass_factory_combination_special_duty_or_demand_exception_present: false,
        } } : {}),
        ...(limit === null ? {} : {
          capacity_limit_va: String(limit), capacity_source_ref: "The most load the engineer allows on this feeder, as typed into the walk-through",
          capacity_is_independently_established_permissible_demand_confirmed: true,
        }),
      }],
    }],
  };
}

const plain = (a) => a.kind === "motor";
const asks = (a) => a.kind === undefined || plain(a);   // the whole count shows from the first question

export default {
  steps: ["Guess", "Try it", "Your job"],
  terms: {
    feeder: "the wires from the main gear out to a panel or a motor control center.",
    VA: "volts times amps, the size of a load. 1,000 VA is 1 kVA.",
    demand: "the load the engineer figures the feeder really carries at once. It isn't every nameplate added up.",
    "motor control center": "a tall steel cabinet full of motor starters. Prints call it an MCC.",
    drive: "a box that changes a motor's speed. Prints call it a VFD.",
  },
  picture: { view: VIEW, build, describe: (i) => {
    const was = olds(i), added = news(i), b = box(i);
    return `A ${b.voltage_ll_v} volt feeder${was.length ? ` with motors of ${was.map(hp).join(", ")}` : ""}${added ? `, and a new ${hp(added)} motor going on it` : ", and something new going on it"}.` +
      `${b.baseline_demand_va ? ` It carries ${va(b.baseline_demand_va)} VA now.` : ""}${b.capacity_limit_va ? ` The limit is ${va(b.capacity_limit_va)} VA.` : ""}`;
  } },
  against: (result, inputs) => {
    const then = after(result, inputs), limit = box(inputs).capacity_limit_va;
    if (!found(result).motor_group) return "";
    return `That's all the motors together.${then === null ? "" : ` The whole feeder ${found(result).reasons.length ? "would be" : "goes to"} ${then} VA.`}${limit == null ? "" : ` The limit is ${va(limit)} VA.`}`;
  },

  guess: {
    title: "Can this feeder take one more motor?",
    say: (i) => [`A 480 V [feeder] runs a ${olds(i).map(hp).join(" motor and a ")} motor, plus other loads. It carries ${va(box(i).baseline_demand_va)} [VA] now. The engineer allows ${va(box(i).capacity_limit_va)}.`,
      `Somebody adds a ${hp(news(i))} fan. By itself the fan is about ${va(i.alternatives[0].added_connected_va)} VA.`],
    ask: "Does it still fit?",
    yes: "Yes, it fits", no: "No, it goes over",
    right: "Right. It goes just over.",
    wrong: "It looks like it fits. It goes just over.",
    why: "The biggest motor on a feeder counts at 125%. The new fan is now the biggest, so the extra 25% moves to it. It adds more than its own amps, and that's what puts it over.",
    next: "Next: change the motor",
  },

  turn: {
    title: "Now change the new motor",
    say: () => ["Tap − for a smaller one. Watch which motor gets the extra 25%."],
    unit: "size", less: "Smaller motor", more: "Bigger motor",
    values: ["7.6", "11", "14", "21", "27", "34", "40", "52"],
    get: (i) => news(i),
    set: (i, v) => {
      // The practice job's nameplate load belongs to its own fan. It is left out for any other size.
      if (v !== news(i)) delete i.alternatives[0].added_connected_va;
      box(i).motor_group.added_rating_current_a = [v];
      return i;
    },
    show: (v) => HP[v],
    label: () => "hp, new motor",
    over: () => ["Over the limit. The new motor is the biggest, so the extra 25% is on it."],
    under: (result, inputs) => [moved(result) ? "It fits. The new motor is the biggest now, so the extra 25% moved to it."
      : `It fits. The old ${hp(olds(inputs)[0])} is still the biggest, so the extra 25% stays there. The new one adds only its own amps.`],
    fix: (i) => {
      const next = clone(i);
      delete next.alternatives[0].added_connected_va;
      box(next).motor_group.added_rating_current_a = ["27"];
      return { label: "Try a 20 hp motor", inputs: next, after: "Same feeder, 20 hp motor." };
    },
    next: "Next: your job",
  },

  questions: [
    { id: "kind", short: "Adding", title: "What are you adding?", few: true,
      where: "Look at the equipment schedule and the nameplate. This walk-through is for 480 V three-phase feeders. If yours is 208 or 240 V, stop here: the amps are different.",
      options: () => [
        { value: "motor", label: "One plain motor on a starter", note: "480 V, three-phase, no neutral: a fan, a pump" , told: "One plain motor" },
        { value: "drive", label: "A motor on a drive", note: "A VFD, on the wall or in the unit" },
        { value: "unit", label: "A packaged unit", note: "A rooftop unit, chiller or anything with a compressor" },
        { value: UNSURE, label: "Something else, or I'm not sure" }] },
    { id: "hp", short: "New motor", title: "How many horsepower is the new motor?", when: asks,
      where: "It's on the motor's nameplate, by HP, and on the equipment schedule. Not on this list? Tap “Show everything”.",
      options: () => MOTORS.map(([size]) => ({ value: size, label: size, told: `${size} hp` })) },
    { id: "was", short: "Motors now", title: "What motors are on the feeder now?", when: asks, many: true,
      where: `Look at the [motor control center] or panel schedule. Type how many of each size, and leave the rest blank. List every motor. ` +
        `If one is on a [drive], isn't on this list, or there are more than ${MOST}, stop here and ask the engineer.`,
      fields: () => MOTORS.map(([size]) => ({ id: `m${size}`, label: `${size} hp`, unit: "", min: 0, max: 6, whole: true, optional: true })),
      check: (v) => (!plenty(v) ? "Type how many of at least one size, or tap “No motors on it now”." : plenty(v) > MOST ? `This takes up to ${MOST} motors.` : ""),
      told: (a) => MOTORS.filter(([size]) => a.was[`m${size}`]).reverse().map(([size]) => (a.was[`m${size}`] > 1 ? `${a.was[`m${size}`]} of ${size} hp` : `${size} hp`)).join(", "),
      options: () => [{ value: NONE, label: "No motors on it now", told: "None" }] },
    { id: "demand", short: "Load now", title: "How much load is on the feeder now?", when: asks,
      where: "Use the [demand] from the engineer's load calculation, in [VA]. If it's in kVA, add three zeros: 120 kVA is 120,000. Don't use the breaker size, and don't add up nameplates.",
      fields: () => [{ id: "va", label: "Demand now", unit: "VA", min: 1000, max: 3000000 }],
      options: () => [{ value: NONE, label: "I don't have it" }] },
    { id: "current", short: "Up to date", title: "Is that number still good?", few: true, when: (a) => asks(a) && a.demand !== NONE,
      where: "It has to count every motor you just listed, and nothing can have been added since. Look at the date on it, then ask your foreman.",
      options: () => [{ value: "yes", label: "Yes", note: "It's the engineer's, it counts those motors, and nothing has changed", told: "Yes" },
        { value: UNSURE, label: "No, or I'm not sure", told: "Not sure" }] },
    { id: "limit", short: "Limit", title: "What's the most the engineer allows?", when: asks,
      where: "It's in the load calculation too, as the most load this feeder may carry, in [VA]. It isn't the breaker size or the panel's bus rating. Ask the engineer if you can't find it.",
      fields: () => [{ id: "va", label: "Limit", unit: "VA", min: 1000, max: 3000000 }],
      options: () => [{ value: NONE, label: "I don't have it" }] },
  ],

  run: async (a) => job(a),

  outcome(result, a, inputs) {
    if (!plain(a)) {
      const how = {
        drive: "For a [drive], use the input amps on the drive's own nameplate, not the motor's horsepower. Take that number to the engineer.",
        unit: "A packaged unit has its own two numbers on the nameplate: MCA and MOCP. Ask the engineer how much it adds to the feeder.",
        [UNSURE]: "Find the nameplate or the equipment schedule first. If it's anything but one plain 480 V motor, take it to the engineer.",
      }[a.kind];
      return { good: false, lead: "Horsepower can't answer this one.", todo: [how] };
    }
    const r = found(result), then = after(result, inputs);
    const moves = `The motors go from ${num(r.motor_group.before_required_a, { digits: 2 })} A to ${num(r.motor_group.after_required_a, { digits: 2 })} A together.`;
    if (r.reasons.some((x) => /below the included existing motor-group/.test(x))) {
      return { good: false, lead: "Those numbers don't agree.", todo: ["The motors you listed already add up to more than the load you typed. Check the motor list and the load. One of them is wrong."] };
    }
    if (a.demand === NONE) {
      return { good: false, lead: "You can't tell yet if it fits.", todo: [moves, "The next thing to get is the feeder's load now. It's in the engineer's load calculation."] };
    }
    if (r.reasons.length) {
      return { good: false, lead: "Don't count on this number yet.", todo: [`If that load is right, the feeder would go to ${then} VA. Have the engineer confirm the load it carries now, then come back and change that answer.`] };
    }
    if (over(result) === true) {
      return { good: false, lead: "It doesn't fit. The feeder goes over its limit.", todo: ["Don't hook it up. Tell your foreman and ask the engineer. It may need another feeder, or a bigger one.",
        ...(moved(result) ? ["The new motor is the biggest on the feeder, so it carries the extra 25%."] : [])] };
    }
    if (over(result) === false) {
      return { good: true, lead: "It fits under the engineer's limit.", todo: [Number(r.capacity_margin_va) === 0 ? "It lands right on the limit, with nothing left over." : `That leaves ${num(r.capacity_margin_va, { digits: Number(r.capacity_margin_va) < 1 ? 2 : 0 })} VA.`,
        "This is only the feeder's total. Send it to the engineer before you hook it up, so the load calculation gets updated."] };
    }
    return { good: false, lead: "You can't tell yet if it fits.", todo: [`The feeder goes to ${then} VA. Now you need the most the engineer allows. Don't use the breaker size for that.`] };
  },

  counted: (a) => (plain(a) ? [`Motor amps come from the code's table for that horsepower at 480 V, not from the nameplate. Every motor is counted as running at once.` +
    `${a.demand === NONE ? "" : " Your load number is used exactly as you typed it."}`]
    : ["Nothing was figured. The feeder is counted as 480 V, because that's all this walk-through covers."]),

  more: [
    { text: "The new motor's own wire, breaker and overloads.", href: "card.html?card=07", link: "Motor branch circuit, card 07" },
    { text: "The feeder's breaker and wire, and everything upstream of it." },
    { text: "The lights when it starts. A big motor can make them dip.", href: "card.html?card=05", link: "Motor start voltage dip, card 05" },
    { text: "The engineer has the last word on the feeder." },
  ],

  // A made-up job, for someone with none in front of them. tests/test_walks.py answers it from what is found.
  practice: {
    say: "A wood shop wants a dust collector on a feeder that already runs two motors.",
    found: {
      kind: "One motor on a starter, 480 volts, three-phase.",
      hp: "The nameplate says HP 20.",
      was: "The motor control center feeds one 15 hp motor and one 10 hp.",
      demand: "The engineer's load calculation says demand 120 kVA.",
      current: "It's dated last month. Both motors are in it, and nothing has been added since.",
      limit: "The same page says this feeder may carry 150 kVA.",
    },
    answers: { kind: "motor", hp: "20", was: { m15: 1, m10: 1 }, demand: { va: 120000 }, current: "yes", limit: { va: 150000 } },
  },
};

function clone(v) { return JSON.parse(JSON.stringify(v)); }
