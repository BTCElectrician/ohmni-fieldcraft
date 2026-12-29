// Solar 3, solar on the bus. SEE: the switchboard opened up, the utility feeding its copper from the main at
// one end and the solar breaker feeding it from the other, so moving that one breaker up beside the main
// visibly runs both down the same bars and takes the 120 percent allowance away.
// DECIDE: whether this board can take the solar on the load side as drawn, and if not which of the tool's
// ways out (a smaller main, a supply-side tap, a power control system, another tie-in) the job pursues.
// Every number on this drawing is an input or is read out of the pv-interconnection tool's own result.
// The tool does not work the current in each section of bus, so none is drawn: the two bands show where each
// source enters and which way it runs along the copper, and the column is the rule's own sum as the tool writes it.

import { article, svg, group, clear, pick, numberIn, step, check, worst, num, label, setLabel, attr, sym, wire, stateShape,
  STATE_WORDS, animate, tween, tweenValue } from "../kit/stage.js";

const INVERTERS = { min: 1, max: 8 };
const MAINS = [60, 70, 80, 90, 100, 110, 125, 150, 175, 200, 225, 250, 300, 350, 400, 450, 500, 600, 700, 800, 1000, 1200, 1600, 2000, 2500, 3000, 4000];
const BUSES = [100, 125, 200, 225, 400, 600, 800, 1000, 1200, 1600, 2000, 2500, 3000, 4000];

const STYLE = `
.pvi .pvi-bar { fill: var(--copper); stroke: color-mix(in srgb, var(--copper) 55%, var(--ink)); stroke-width: 1; }
.pvi .pvi-stub { fill: var(--copper); }
.pvi .pvi-tag { fill: #fff; stroke: var(--ink-2); stroke-width: 1; }
.pvi .pvi-stab { stroke: color-mix(in srgb, var(--copper) 70%, var(--ink)); stroke-width: 3; }
.pvi .pvi-solar { fill: color-mix(in srgb, var(--amber) 50%, #fff); stroke: var(--ink); stroke-width: 2.6; }
.pvi .pvi-main.st-fail { stroke: var(--fail); stroke-width: 3.6; fill: var(--fail-tint); }
.pvi .pvi-window { fill: var(--grid-2); stroke: var(--ink-2); stroke-width: 1; }
.pvi .pvi-band-u { fill: color-mix(in srgb, var(--ink) 58%, transparent); stroke: #fff; stroke-width: 1.6; stroke-linejoin: round; }
.pvi .pvi-band-s { fill: color-mix(in srgb, var(--amber) 80%, transparent); stroke: var(--ink); stroke-width: 1.6; stroke-linejoin: round; }
.pvi .pvi-meet { stroke: var(--ink); stroke-width: 1.4; stroke-dasharray: 4 3; }
.pvi .pvi-inv { fill: #fff; stroke: var(--ink); stroke-width: 1.8; }
.pvi .pvi-inv-ln { stroke: var(--ink); stroke-width: 1.1; fill: none; }
.pvi .pvi-seg-main { fill: var(--ink); }
.pvi .pvi-seg-sol { fill: var(--amber); stroke: var(--ink); stroke-width: 1.2; }
.pvi .pvi-seg-over { stroke: var(--fail); stroke-width: 1.6; }
.pvi .pvi-col-frame { fill: none; stroke: var(--ink); stroke-width: 2; }
.pvi .pvi-lim { stroke: var(--ink); stroke-width: 2.4; }
.pvi .pvi-lim-120 { stroke-dasharray: 8 5; }
.pvi .pvi-lim.is-off { stroke: var(--alum); stroke-width: 1.6; }
.pvi .pvi-room { stroke: var(--blue); stroke-width: 1.6; fill: none; }
.pvi .pvi-room-t { fill: var(--blue); font-weight: 600; }
.pvi .pvi-white { fill: #fff; font-weight: 600; }
.pvi .pvi-halo { paint-order: stroke; stroke: #fff; stroke-width: 4px; stroke-linejoin: round; }
.pvi .pvi-leader { stroke: var(--ink); stroke-width: 1.2; }
.pvi .pvi-off-t { fill: #66768a; }
.pvi .pvi-way-n { fill: var(--ink); font-weight: 700; }
.pvi .pvi-rule { stroke: var(--rule); stroke-width: 1; }
.pvi .pvi-fit-pass { fill: var(--pass); font-weight: 700; }
.pvi .pvi-fit-fail { fill: var(--fail); font-weight: 700; }
.pvi .pvi-fit-none { fill: #66768a; font-weight: 600; }
.stage-thumb .pvi .pvi-fine { display: none; }
`;

// ---------- reading the tool's answer ----------

const amps = (text) => numberIn(text);
// A single-phase board: the tool worked its power as plain amps x volts, its single-phase form. Unknown (no
// volts and phase given) is drawn as three bars, as before.
const singlePhase = (r) => ((r && r.steps) || []).some((s) => String(s.label) === "The same as power" && String(s.formula) === "amps x volts / 1000");

function read(frame) {
  const r = frame.result, i = frame.inputs;
  const a = pick(r, "answer");
  const line = String(pick(a, ["load side on this board"]));
  const verdictWord = line.split(":")[0];
  // The tool writes the sum it holds the board to: main plus 125 percent of the solar, or, by the sum of the
  // breakers, the load breakers plus the solar breaker; and the one line it holds that sum to.
  const sumM = line.match(/load breakers ([\d,.]+) A \+ solar breaker ([\d,.]+) A = ([\d,.]+) A against (?:the )?([\d,.]+) A/);
  const sumForm = !!sumM;
  const m = line.match(/: main ([\d,.]+) A \+ 125% of ([\d,.]+) A = ([\d,.]+) A against (?:the )?([\d,.]+) A/);
  const tm = line.match(/= ([\d,.]+) A against (?:the )?([\d,.]+) A/);
  const total = sumM ? sumM[3] : m ? m[3] : tm ? tm[1] : "";
  const lim = sumM ? numberIn(sumM[4]) : m ? numberIn(m[4]) : tm ? numberIn(tm[2]) : null;
  const solar = step(r, "Inverter continuous output current");
  const s125 = step(r, "125 percent of the solar current");
  const brk = step(r, "Smallest solar breaker");
  const r100 = step(r, "100 percent rule");
  const r120 = step(r, "120 percent rule");
  const room = String(pick(a, ["most solar current by the bus rule"]));
  const loadCheck = check(r, "Load-side connection");
  const mainCheck = check(r, "Main against the bus");
  const brkCheck = (r.checks || []).find((c) => /^Solar breaker/.test(c.name)) || null;
  // The breaker on the job when one is given; the smallest the tool allows otherwise.
  const given = i.solar_breaker_amps !== undefined && i.solar_breaker_amps !== null && i.solar_breaker_amps !== "";
  const brkNeed = brkCheck ? (brkCheck.name.match(/([\d,.]+ A)$/) || [])[1] || "" : "";
  // Every check that is not the board's own sum, failed or marginal: what else has to be fixed.
  const fixes = (r.checks || []).filter((c) => c !== loadCheck && (c.state === "fail" || c.state === "marginal"));
  const worstState = worst((r.checks || []).map((c) => c.state)) || "none";
  const lim120 = r120.result === "not available" ? null : numberIn(String(r120.substitution).split("x 1.2 = ").pop());
  // The 120 percent rule worked on the solar breaker at the far end where it is not there, or not said to be: the
  // tool's result names the far end ("fits only with the solar breaker at the far end", "does not fit even at ...").
  const farOnly = /far end/.test(String(r120.result));
  const farSaid = i.backfeed_at_opposite_end !== undefined && i.backfeed_at_opposite_end !== null && i.backfeed_at_opposite_end !== "";
  // The room as the tool gives it, and, where the far end is open but not settled, its room there too.
  const farRoomM = room.match(/; ([\d,.]+ A)(?:, about ([\d,.]+ kW))? with the solar breaker at the far end/);
  const roomHere = room.split("; ")[0];
  const ways = Object.keys(a).filter((k) => /^way out \d+$/.test(k)).sort((x, y) => numberIn(x) - numberIn(y)).map((k) => a[k]);
  return {
    verdictWord, sumForm, total, totalA: amps(total), lim, main: Number(i.main_ocpd_amps), bus: Number(i.busbar_amps),
    loadBrk: sumM ? numberIn(sumM[1]) : null, solBrk: sumM ? numberIn(sumM[2]) : null,
    brkCheck, brkGiven: given, brkNeed, fixes,
    solarText: String(solar.result), solarHow: String(solar.substitution), s125: String(s125.result), s125A: amps(s125.result),
    breaker: given ? `${num(Number(i.solar_breaker_amps))} A` : String(brk.result), r100, r120, lim120, room, roomA: amps(room),
    roomShort: roomHere.split(",")[0], roomKw: (roomHere.match(/about ([\d,.]+ kW)/) || [])[1] || "",
    farOnly, farSaid, farRoom: farRoomM ? farRoomM[1] : "", farRoomKw: farRoomM && farRoomM[2] ? farRoomM[2] : "",
    state: loadCheck ? loadCheck.state : "none", loadCheck, mainCheck, ways,
    far: String(i.backfeed_at_opposite_end).toLowerCase() === "yes",
    worstState,
  };
}

// A way out in a few words, from the tool's own line. Nothing is added; long clauses are cut.
// A way out in fewer words, every condition the tool puts on it kept.
function shortWay(text) {
  const t = String(text);
  const title = t.split(": ")[0];
  const rest = t.slice(title.length + 2);
  let m;
  if (/^Smaller main/.test(title)) {
    m = rest.match(/^a ([\d,]+) A main or smaller on this bus fits( with the solar at (?:the far|one) end)?\./);
    if (!m) return `Smaller main: ${rest.replace(/\.$/, "")}`;
    const half = /under half the present ([\d,]+ A) main/.exec(rest);
    return `Smaller main: ${m[1]} A or smaller${m[2] ? `, solar at ${m[2].includes("far") ? "the far" : "one"} end` : ""}; ` +
      `needs a load calculation (or a year of demand data) for ${m[1]} A and a main that fits the board` +
      (half ? `; under half the ${half[1]} main, rarely practical` : "");
  }
  if ((m = title.match(/^Supply-side connection at (.*)$/))) {
    const where = m[1] === "this board" ? "" : ` at ${m[1]}`;
    if (/^this board is not the service/.test(rest)) return "Supply-side tap: this board is not the service; work the service itself, with its conductor rating";
    const state = rest.split(" (the worksheet")[0];
    return `Supply-side tap${where}: ${state}; needs every source counted, the utility's approval and tap rules, listed gear, a fused disconnect, tap sizing and bonding`;
  }
  if (/^Power control/.test(title)) {
    m = rest.match(/holding the solar to ([\d,.]+ A) or less at this board(?:, (about [\d,.]+ kW at [\d,.]+ V))?/);
    if (!m) return `Power control: ${rest.replace(/\.$/, "")}`;
    return `Power control: hold the solar to ${m[1]} or less${m[2] ? ` (${m[2]})` : ""}; a listed system (UL 1741, believed), locked and labeled, the inspector's OK; NEC 2020 on (2017: ask first); the solar breaker stays`;
  }
  if (/^Another tie-in/.test(title)) {
    m = rest.match(/^this board takes ([\d,.]+ A)(?:, (about [\d,.]+ kW at [\d,.]+ V))?/);
    return `Another tie-in point: this board takes ${m ? m[1] : "?"}${m && m[2] ? ` (${m[2]})` : ""}; the rest where a feeder or board has room (sized for it, or a breaker at the far end; a tap sized on its own), or split the inverters`;
  }
  if (/^Solar breaker at the far end/.test(title)) {
    m = rest.match(/^at (.*?), with the label not to move it, the 120 percent rule fits: ([\d,.]+ A) against ([\d,.]+ A)\./);
    if (!m) return `${title}: ${rest.replace(/\.$/, "")}`;
    return `Solar breaker at ${m[1]}, labeled not to move: the 120 percent rule fits, ${m[2]} against ${m[3]}`;
  }
  if (/^Sum of the breakers/.test(title)) return "Sum of the breakers: give their total to try it; it works on a lightly loaded board";
  return `${title}: ${rest.replace(/\.$/, "")}`;
}

// A vertical band from y `from` to y `to` between x a and b, its far end an arrow `head` long.
// The first of `choices` that fits `room` at the node's own size, or none: words are never squeezed.
function fitWords(node, choices, room) {
  node.dataset.max = "0";
  for (const c of choices) {
    setLabel(node, c);
    let w = String(c).length * (Number(node.getAttribute("font-size")) || 14) * 0.56;
    try { if (node.isConnected && node.getComputedTextLength) w = node.getComputedTextLength() || w; } catch { /* no layout */ }
    if (!c || w <= room) return c;
  }
  setLabel(node, "");
  return "";
}

function bandPath(a, b, from, to, dir, head) {
  const t = to - dir * head, m = (a + b) / 2, out = 3;
  return `M${a},${from} L${b},${from} L${b},${t} L${b + out},${t} L${m},${to} L${a - out},${t} L${a},${t} Z`;
}

const ruleWord = (res) => (res === "fits" ? "fits" : res === "does not fit" ? "does not fit" : /far end/.test(String(res)) ? String(res) : "not available");
// The room at the far end, where the tool gave one: "; 32 A, about 7.68 kW with the solar breaker at the far end".
const farRoomWords = (d) => (d.farRoom ? `; ${d.farRoom}${d.farRoomKw ? `, about ${d.farRoomKw}` : ""} with the solar breaker at the far end` : "");
// The 120 percent line's words. Where the breaker is not at the far end, or not said to be, the result under it says so.
const label120 = (d, lim) => (lim === null ? "120 percent: not available" : `120 percent: ${num(lim)} A${d.farOnly ? "" : ", solar at the far end"}`);
const ruleState = (res) => (res === "fits" ? "pass" : res === "does not fit" ? "fail" : "none");

// ---------- layout ----------
// Wide: the board on the left (front, dead front off), the inverters beside it, the rule's sum as a column,
// its two limits drawn across, the words to the right. Tall: the board on top, the sum as a bar under it.

// The ways' type size, and their lines' spacing.
const WAY_SIZE = 13.5, WAY_LEAD = 15.5;
// On the phone the list is set at the sheet's small size, which reads outdoors, with its own line spacing.
const WAY_TALL = { size: 17, lead: 21 };

const WIDE = {
  w: 1000, h: 650,
  board: { x: 30, y: 104, w: 290, h: 470 },
  util: { x: 175, y: 40 },
  inv: { x: 362, w: 50, h: 40, gap: 8, cols: 2, colGap: 10 },
  col: { x: 600, w: 100, base: 596, top: 222 },
  ways: { x: 345 },
  words: { x: 718, w: 272 },
  font: { name: 19, val: 15.5, note: 14.5, small: 14, big: 24 },
  rows: 8, bh: 28, cover: 46,
};
const TALL = {
  w: 480, h: 1340,
  board: { x: 22, y: 150, w: 250, h: 400 },
  util: { x: 147, y: 112 },
  inv: { x: 300, w: 58, h: 42, gap: 8, cols: 2, colGap: 10 },
  bar: { x: 22, w: 436, y: 664, h: 40 },
  // On a phone 390 px wide this sheet prints at 0.71: 17 here is 12 px, 19 is 13.5 px.
  font: { name: 18, val: 19, note: 17, small: 17, big: 28 },
  rows: 7, bh: 24, cover: 44,
};

export default {
  tool: "pv-interconnection",
  question: "Can this board take the solar on the load side?",
  size: [WIDE.w, WIDE.h],
  tall: [TALL.w, TALL.h],
  // On the phone no word is set under the sheet's floor (11 px on a phone 360 px wide); wide is unchanged.
  textFloor: true,
  thumbView: T.THUMB.view,
  knobs: [
    { path: "inverters", label: "Number of inverters", short: "Inverters", unit: "", min: INVERTERS.min, max: INVERTERS.max, step: 1 },
    { path: "backfeed_at_opposite_end", label: "Solar breaker at the far end from the main", short: "Far end", unit: "", options: ["yes", "no"] },
    { path: "main_ocpd_amps", label: "Main breaker", short: "Main", unit: "A", options: MAINS },
    { path: "busbar_amps", label: "Bus rating", short: "Bus", unit: "A", options: BUSES },
  ],
  sweep: {
    path: "inverters", label: "Inverters on the board", unit: "inverters", unitOne: "inverter", min: 1, max: 8, step: 1,
    y: (frame) => read(frame).totalA,
    yLabel: "Main + 125% of solar", yUnit: "A",
    limit: (frame) => read(frame).lim,
    limitLabel: "The line it is held to",
    state: (frame) => read(frame).worstState,
  },

  headline(frame) {
    const d = read(frame);
    const against = d.sumForm ? `the ${num(d.lim)} A bus (the sum of the breakers)` : d.lim120 !== null && d.lim === d.lim120 ? `${num(d.lim120)} A, 120 percent of the ${num(d.bus)} A bus` : `the ${num(d.lim)} A bus`;
    const fits = d.state === "pass";
    const main = d.mainCheck && d.mainCheck.state === "fail" ? ` The ${num(d.main)} A main is bigger than the bus, a problem before any solar.` : "";
    const brk = d.brkCheck && d.brkCheck.state === "fail" ? ` The ${d.breaker} solar breaker is too small: it needs ${d.brkNeed}.` : "";
    return {
      value: d.total, unit: "A",
      says: `${d.sumForm ? "load breakers plus the solar breaker" : "main plus 125 percent of the solar"}, against ${against}: ${fits ? "it fits" : d.state === "marginal" ? (d.farOnly && !d.farSaid ? "marginal, it fits only with the solar breaker at the far end" : "marginal") : "it does not fit"}.${brk} ` +
        `This bus takes ${d.roomShort} of solar${d.roomKw ? `, about ${d.roomKw}` : ""}${farRoomWords(d)}.${main}`,
      state: d.worstState,
    };
  },

  caption(frame) {
    const d = read(frame);
    return "Switchboard front with the dead front off: service lugs and the main at the top, three bus bars, feeder breakers either side, the solar breaker shaded. " +
      "The dark band is the utility coming in through the main, the amber band the solar coming in through its breaker, each drawn from where it enters along the bars; they meet when the solar is at the far end and stack when it sits beside the main. They show where each enters, not a current the calculator worked; no per-section current is worked. " +
      (d.sumForm
        ? "The column is the sum of the breakers the calculator was given: the load breakers plus the solar breaker, against the bus. Not to scale."
        : `The column is the rule's sum: main plus 125 percent of the inverters' continuous current, against the bus${d.far ? " and 120 percent of it" : d.farOnly && d.lim120 !== null ? " and 120 percent of it, which needs the solar breaker at the far end" : ""}. Not to scale.`);
  },

  describe(frame) {
    const d = read(frame);
    const parts = [
      `${num(d.bus)} A bus with ${article(num(d.main))} A main at the top. Solar: ${d.solarHow} = ${d.solarText}, on ${article(d.breaker)} breaker ${d.far ? "at the far end of the bus" : d.farSaid ? "beside the main" : "drawn beside the main; where it sits was not said"}.`,
      `Main plus 125 percent of the solar is ${d.total} A.`,
      `100 percent rule: ${ruleWord(d.r100.result)}. 120 percent rule: ${ruleWord(d.r120.result)}${d.r120.result === "not available" ? `, ${d.r120.substitution}` : ""}.`,
      // The whole job's state, as the headline gives it, and every other check that failed or is marginal.
      `${STATE_WORDS[d.worstState] || d.worstState}.${d.loadCheck && d.loadCheck.state === "marginal" ? ` ${d.loadCheck.detail.replace(/^MARGINAL\. /, "")}` : ""}${d.fixes.map((c) => ` ${c.name}: ${STATE_WORDS[c.state] || c.state}.`).join("")} This bus takes ${d.room}.`,
    ];
    if (d.ways.length) parts.push(`Ways out: ${d.ways.map(shortWay).join("; ")}.`);
    return parts.join(" ");
  },

  build(stage) {
    if (stage.thumb) return thumbPicture(stage.root, (f) => this.headline(f));
    const tall = stage.layout === "tall";
    const L = tall ? TALL : WIDE;
    const F = L.font;
    const thumb = stage.thumb;
    const root = stage.root;
    root.append(svg("style", { text: STYLE }));
    const top = group(root, { class: "pvi" });
    const layer = { board: group(top, {}), flow: group(top, {}), inv: group(top, {}), meter: group(top, {}), words: group(top, {}) };
    const words = (parent, text, o) => (thumb ? null : label(parent, text, o));
    const put = (node, text, max) => { if (node) setLabel(node, text, max); };
    let p = null;
    let shape = null;
    let placedY = null;

    // ----- the board, drawn once per shape -----
    function makeParts(frame) {
      Object.values(layer).forEach(clear);
      const B = L.board;
      const out = {};
      const cx = B.x + B.w / 2;
      const service = String(frame.inputs.is_service_equipment).toLowerCase() === "yes";
      // Utility, down to the service lugs on top of the board.
      const lugY = B.y + 10;
      const util = sym.utility(layer.board, { x: L.util.x, y: L.util.y, s: 0.85, cls: "hot-src" });
      wire(layer.board, [util.b, [cx, lugY]], { hot: true });
      words(layer.words, "Utility", { x: L.util.x + 30, y: L.util.y - 4, size: F.name, cls: "t-name" });
      out.utilNote = words(layer.words, "", { x: L.util.x + 30, y: L.util.y + 17, size: F.note, cls: "t-note pvi-fine", max: tall ? 280 : 330 });

      // Enclosure and base channel, the interior pan, the bottom gutter cover with its screws and nameplate,
      // the latch: the same gear finish as the kit's switchboard.
      const g = group(layer.board, { class: "eq eq-swbd", "data-keep-clear": "the switchboard" });
      out.box = g;
      g.append(svg("rect", { x: B.x, y: B.y, width: B.w, height: B.h, class: "eq-body" }));
      g.append(svg("rect", { x: B.x - 3, y: B.y + B.h, width: B.w + 6, height: 12, class: "eq-base" }));
      const coverTop = B.y + B.h - L.cover;
      g.append(svg("rect", { x: B.x + 7, y: B.y + 6, width: B.w - 14, height: coverTop - B.y - 10, class: "eq-deadfront" }));
      g.append(svg("rect", { x: B.x + 6, y: coverTop, width: B.w - 12, height: L.cover - 6, class: "eq-cover" }));
      for (const [dx, dy] of [[12, 7], [B.w - 12, 7], [12, L.cover - 13], [B.w - 12, L.cover - 13]]) {
        g.append(svg("circle", { cx: B.x + dx, cy: coverTop + dy, r: 1.8, class: "eq-screw" }));
      }
      const plate = { x: B.x + 30, y: coverTop + 6, w: B.w - 60, h: L.cover - 18 };
      g.append(svg("rect", { x: plate.x, y: plate.y, width: plate.w, height: plate.h, class: "eq-nameplate" }));
      out.plate = label(g, "", { x: cx, y: plate.y + plate.h / 2 + 5.5, size: tall ? F.small : 16, anchor: "middle", cls: "t-name eq-name", max: plate.w - 12 });
      out.plateW = plate.w - 12;
      g.append(svg("rect", { x: B.x + B.w - 6, y: B.y + B.h / 2 - 14, width: 4, height: 28, class: "eq-latch" }));
      out.service = service;

      // Service lugs, then the main: a power breaker face across the top.
      g.append(svg("rect", { x: cx - 34, y: lugY, width: 68, height: 14, class: "eq-lugs" }));
      const mb = { x: B.x + 40, y: B.y + 34, w: B.w - 80, h: tall ? 52 : 58 };
      out.mainFace = svg("rect", { x: mb.x, y: mb.y, width: mb.w, height: mb.h, class: "eq-device eq-device-on" });
      g.append(out.mainFace);
      g.append(svg("rect", { x: mb.x + 10, y: mb.y + 10, width: 16, height: mb.h - 20, class: "eq-handle" }));
      if (!tall) g.append(svg("rect", { x: mb.x + mb.w - 44, y: mb.y + 12, width: 32, height: 14, class: "pvi-window" }));
      out.mainText = label(g, "", { x: mb.x + mb.w / 2 + (tall ? 12 : 2), y: mb.y + mb.h / 2 + 6, size: thumb ? 22 : F.val + 2, anchor: "middle", cls: "t-val", max: mb.w - (tall ? 60 : 100) });
      out.mainTextW = mb.w - (tall ? 60 : 100);

      // Three bars under it, with stubs up through the main to the lugs and phase letters at the foot; on a
      // single-phase board (the tool worked its power as plain amps x volts) the outer two, A and B.
      const single = singlePhase(frame.result);
      const barW = tall ? 10 : 12, pitch = tall ? 26 : 30;
      const busTop = mb.y + mb.h + 22, busBottom = coverTop - 26;
      out.bars = [-1, 0, 1].map((k) => cx + k * pitch);
      out.busTop = busTop; out.busBottom = busBottom; out.barW = barW;
      out.bars.forEach((bx, k) => {
        if (single && k === 1) return;
        g.append(svg("rect", { x: bx - 3, y: lugY + 14, width: 6, height: mb.y - lugY - 14, class: "pvi-stub" }));
        g.append(svg("rect", { x: bx - 3, y: mb.y + mb.h, width: 6, height: busTop - mb.y - mb.h, class: "pvi-stub" }));
        g.append(svg("rect", { x: bx - barW / 2, y: busTop, width: barW, height: busBottom - busTop, class: "pvi-bar" }));
        if (!thumb) label(g, (single ? "A B" : "ABC")[k], { x: bx, y: busBottom + 18, size: tall ? F.small : 14, anchor: "middle", cls: "t-note" });
      });

      // Feeder breakers either side, one row per position. The solar one is placed in place().
      const left = cx - pitch - barW / 2 - 10, right = cx + pitch + barW / 2 + 10;
      const bw = Math.min(88, left - B.x - 14), bh = L.bh;
      const rows = L.rows;
      const rowGap = (busBottom - busTop - 12 - bh) / (rows - 1);
      out.rows = [];
      for (let n = 0; n < rows; n++) {
        const y = busTop + 6 + n * rowGap;
        out.rows.push(y);
        for (const side of [-1, 1]) {
          const x = side < 0 ? left - bw : right;
          const stabFrom = side < 0 ? left : right, stabTo = side < 0 ? out.bars[0] : out.bars[2];
          g.append(svg("line", { x1: stabFrom, y1: y + bh / 2, x2: stabTo, y2: y + bh / 2, class: "pvi-stab" }));
          const dev = svg("rect", { x, y, width: bw, height: bh, class: "eq-device" });
          g.append(dev);
          g.append(svg("rect", { x: x + bw / 2 - 5, y: y + bh * 0.22, width: 10, height: bh * 0.56, class: "eq-handle" }));
        }
      }
      out.solarBox = { w: bw + 6, h: bh + 6, x: right - 3 };
      out.bh = bh;
      out.strike = group(g, { class: "eq-strike" });

      // The solar breaker and its cable, moved by place().
      out.bands = group(layer.flow, {});
      out.solar = group(layer.flow, { class: "pvi-solar-brk", "data-keep-clear": "the solar breaker" });
      out.solarRect = svg("rect", { x: 0, y: 0, width: out.solarBox.w, height: out.solarBox.h, class: "pvi-solar" });
      out.solar.append(out.solarRect, svg("rect", { x: out.solarBox.w / 2 - 5, y: out.solarBox.h * 0.22, width: 10, height: out.solarBox.h * 0.56, class: "eq-handle" }));
      out.cable = wire(layer.flow, [[0, 0], [1, 0]], { hot: true });


      // Inverters: one box each, up to the knob's 8.
      out.invGroup = group(layer.inv, { "data-keep-clear": "the inverters" });
      out.invBus = wire(layer.inv, [[0, 0], [1, 0]], { hot: true });
      out.solarName = words(layer.words, "Solar", { size: F.name, cls: "t-name" });
      out.solarNote = words(layer.words, "", { size: F.val, cls: "t-val", max: tall ? 170 : 200 });
      out.brkNote = words(layer.words, "", { size: F.note, cls: "t-note", max: tall ? 170 : 200 });
      out.brkNote2 = tall ? words(layer.words, "", { size: F.note, cls: "t pvi-fit-fail" }) : null;

      // A key to the two bands under the board, and in one line how the two are fed.
      out.flowWords = null;
      if (!thumb) {
        const ky = B.y + B.h + (tall ? 34 : 36);
        const key = (x, solar, text) => {
          layer.words.append(svg("path", { d: bandPath(x, x + 14, ky - 13, ky + 1, 1, 6), class: solar ? "pvi-band-s" : "pvi-band-u" }));
          label(layer.words, text, { x: x + 22, y: ky - 1, size: F.note, cls: "t-note" });
        };
        key(B.x, false, "utility, from the main");
        key(B.x + (tall ? 200 : 214), true, "solar, from its breaker");
        out.flowWords = label(layer.words, "", { x: B.x, y: ky + 22, size: F.note, cls: "t-val", max: tall ? 436 : L.col.x - 30 - B.x });
      }

      makeMeter(out);
      return out;
    }

    // ----- the rule's sum and its limits -----
    function makeMeter(out) {
      const g = layer.meter;
      out.m = {};
      const M = out.m;
      M.frame = svg("line", { class: "pvi-col-frame" });
      M.segMain = svg("rect", { class: "pvi-seg-main" });
      M.segSol = svg("rect", { class: "pvi-seg-sol" });
      M.segOver = svg("rect", { class: "pvi-seg-over", fill: "url(#hatch-fail)" });
      g.append(M.frame, M.segMain, M.segSol, M.segOver);
      M.lim100 = svg("line", { class: "pvi-lim" });
      M.lim120 = svg("line", { class: "pvi-lim pvi-lim-120" });
      g.append(M.lim100, M.lim120);
      M.holder = group(g, { "data-keep-clear": "the sum" });
      M.mainIn = label(M.holder, "", { size: tall ? F.small : 15, anchor: "middle", cls: "t pvi-white" });
      M.mainIn2 = thumb ? null : label(M.holder, "", { size: tall ? F.small : 14.5, anchor: "middle", cls: tall ? "t t-val" : "t pvi-white" });
      M.solIn = thumb ? null : label(g, "", { size: tall ? F.small : 14.5, anchor: "middle", cls: "t-val", max: tall ? 240 : 124 });
      M.solIn2 = thumb ? null : label(g, "", { size: tall ? F.small : 14.5, anchor: "middle", cls: "t-val", max: tall ? 240 : 124 });
      M.total = label(g, "", { size: thumb ? 46 : F.big, anchor: "middle", cls: "t-big" });
      M.leader = tall || thumb ? null : svg("line", { class: "pvi-leader", visibility: "hidden" });
      if (M.leader) g.append(M.leader);
      M.l100 = words(g, "", { size: F.val, cls: "t-val", max: tall ? 410 : L.words.w - 26 });
      M.l100b = words(g, "", { size: F.note, cls: "t-note", max: tall ? 410 : L.words.w - 26 });
      M.l120 = words(g, "", { size: F.val, cls: "t-val", max: tall ? 410 : L.words.w - 26 });
      M.l120b = words(g, "", { size: F.note, cls: "t-note", max: tall ? 410 : L.words.w - 26 });
      M.tick100 = tall ? words(g, "", { size: F.small, anchor: "middle", cls: "t-note" }) : null;
      M.tick120 = tall ? words(g, "", { size: F.small, anchor: "middle", cls: "t-note" }) : null;
      M.s100 = group(g, {});
      M.s120 = group(g, {});
      // Verdict and the ways out.
      M.vShape = group(g, {});
      M.vWord = label(g, "", { size: thumb ? 44 : tall ? 26 : 28, cls: "t-big verdict-word" });
      M.vLine = words(g, "", { size: F.val, cls: "t-val", max: tall ? 436 : 400 });
      M.vPhrase = words(g, "", { size: F.name, cls: "t-name", max: tall ? 260 : 250 });
      M.waysHead = words(g, "", { size: F.val, cls: "t-name", max: tall ? 436 : L.w - 10 - L.ways.x });
      // Up to eight items: what fails, then the ways out.
      M.ways = thumb ? [] : Array.from({ length: tall ? 40 : 30 }, () => label(g, "", { size: tall ? WAY_TALL.size : WAY_SIZE, cls: "t-note", max: tall ? 416 : L.w - 30 - L.ways.x }));
      M.wayN = thumb ? [] : [0, 1, 2, 3, 4, 5, 6, 7].map(() => label(g, "", { size: tall ? WAY_TALL.size : WAY_SIZE, cls: "t pvi-way-n" }));
    }

    // ----- what moves -----
    function placeSolar(at, d) {
      // at: the row's top y for the solar breaker.
      const B = L.board;
      const sx = p.solarBox.x, sy = at - 3;
      p.solar.setAttribute("transform", `translate(${sx} ${sy})`);
      const cy = sy + p.solarBox.h / 2;
      // Cable out of the side of the board to the inverters' collector.
      const invTop = clampInv(cy);
      const n = Math.min(INVERTERS.max, Math.max(1, Number(frame0.inputs.inverters) || 1));
      const I = L.inv;
      const rows = Math.ceil(n / I.cols);
      const blockH = rows * I.h + (rows - 1) * I.gap;
      const colX = (c) => I.x + c * (I.w + I.colGap);
      const busX = I.x - 18;
      p.cable.setAttribute("points", `${sx + p.solarBox.w},${cy} ${busX},${cy}`);
      clear(p.invGroup);
      for (let k = 0; k < n; k++) {
        const r = Math.floor(k / I.cols), c = k % I.cols;
        const x = colX(c), y = invTop + r * (I.h + I.gap);
        drawInverter(p.invGroup, x, y, I.w, I.h);
        p.invGroup.append(svg("polyline", { points: `${x},${y + I.h / 2} ${busX},${y + I.h / 2}`, class: "ol hot", fill: "none" }));
      }
      const y0 = invTop + I.h / 2, y1 = invTop + (rows - 1) * (I.h + I.gap) + I.h / 2;
      p.invBus.setAttribute("points", `${busX},${Math.min(y0, cy)} ${busX},${Math.max(y1, cy)}`);
      // Words under the inverters (or above them when they sit low).
      const below = invTop + blockH + 26;
      const room = (tall ? L.w - 6 : L.col.x - 10) - (I.x - 18);
      // On the phone a failed breaker's words take a fourth line, so the block above the inverters starts higher.
      const wordsY = below + (tall ? 64 : 44) < L.board.y + L.board.h + 6 ? below : invTop - (tall ? 80 : 58);
      const wx = tall ? I.x - 18 : L.board.x + L.board.w + 16;
      const wmax = tall ? room : L.col.x - 130 - wx;
      if (p.solarName) attr(p.solarName, { x: wx, y: wordsY });
      if (p.solarNote) { attr(p.solarNote, { x: wx, y: wordsY + 20 }); if (tall) fitWords(p.solarNote, [`${d.solarHow} = ${d.solarText}`, d.solarText], wmax); else setLabel(p.solarNote, `${d.solarHow} = ${d.solarText}`, wmax); }
      if (p.brkNote) {
        const bad = d.brkCheck && d.brkCheck.state === "fail";
        attr(p.brkNote, { x: wx, y: wordsY + (tall ? 40 : 38), class: `t ${bad ? "pvi-fit-fail" : "t-note"}` });
        if (tall) {
          fitWords(p.brkNote, [bad ? `on ${article(d.breaker)} breaker:` : `on ${article(d.breaker)} breaker`], wmax);
          attr(p.brkNote2, { x: wx, y: wordsY + 60, class: "t pvi-fit-fail" });
          fitWords(p.brkNote2, [bad ? `needs ${d.brkNeed}` : ""], wmax);
        } else setLabel(p.brkNote, bad ? `on ${article(d.breaker)} breaker: needs ${d.brkNeed}` : `on ${article(d.breaker)} breaker`, wmax);
      }
      p.solarCy = cy;
      drawBands(cy);
    }

    let frame0 = null;
    let lastD = null;
    // What the inverters and their words take, beside the board, for the solar breaker's row at `at`.
    function sideBlock(at) {
      const cy = at - 3 + p.solarBox.h / 2;
      const invTop = clampInv(cy);
      const n = Math.min(INVERTERS.max, Math.max(1, Number(frame0.inputs.inverters) || 1));
      const I = L.inv;
      const rows = Math.ceil(n / I.cols);
      const blockH = rows * I.h + (rows - 1) * I.gap;
      const below = invTop + blockH + 26;
      // On the phone a failed breaker's words take a fourth line, so the block above the inverters starts higher.
      const wordsY = below + (tall ? 64 : 44) < L.board.y + L.board.h + 6 ? below : invTop - (tall ? 80 : 58);
      const right = Math.max(I.x + Math.min(n, I.cols) * (I.w + I.colGap), L.col.x - 130);
      return { top: Math.min(invTop, wordsY - 20), bottom: Math.max(invTop + blockH, wordsY + 44), right };
    }

    function clampInv(cy) {
      const n = Math.min(INVERTERS.max, Math.max(1, Number(frame0.inputs.inverters) || 1));
      const I = L.inv;
      const rows = Math.ceil(n / I.cols);
      const blockH = rows * I.h + (rows - 1) * I.gap;
      const lo = L.board.y + 4, hi = L.board.y + L.board.h - blockH;
      return Math.max(lo, Math.min(hi, cy - blockH / 2));
    }

    function drawInverter(g, x, y, w, h) {
      g.append(svg("rect", { x, y, width: w, height: h, class: "pvi-inv" }));
      g.append(svg("line", { x1: x + 4, y1: y + h - 4, x2: x + w - 4, y2: y + 4, class: "pvi-inv-ln" }));
      g.append(svg("path", { d: `M${x + 7},${y + 10} l12,0 M${x + 7},${y + 14} l12,0`, class: "pvi-inv-ln" }));
      g.append(svg("path", { d: `M${x + w - 22},${y + h - 11} c2,-5 4,-5 6,0 s4,5 6,0`, class: "pvi-inv-ln" }));
    }

    // Bands along the copper: the utility runs down from the main; the solar runs from its breaker. At the far end
    // the two run toward each other and meet in the middle; beside the main they run down the same bars side
    // by side, stacked. Where they enter and which way they run only: no section current is drawn.
    function drawBands(cy) {
      clear(p.bands);
      const x0 = p.bars[0] - p.barW / 2 - 4, x1 = p.bars[2] + p.barW / 2 + 4, xm = (x0 + x1) / 2;
      const top = p.busTop + 2, bottom = p.busBottom - 2;
      const mid = (top + bottom) / 2;
      const head = tall ? 14 : 18;
      const band = (a, b, from, to, solar) => p.bands.append(svg("path", { d: bandPath(a, b, from, to, Math.sign(to - from), head), class: solar ? "pvi-band-s" : "pvi-band-u" }));
      if (cy > mid + head) {
        band(x0, x1, top, mid - 3, false);
        band(x0, x1, cy, mid + 3, true);
        p.bands.append(svg("line", { x1: x0 - 8, x2: x1 + 8, y1: mid, y2: mid, class: "pvi-meet" }));
      } else {
        band(x0, xm - 1, top, bottom, false);
        band(xm + 1, x1, Math.max(top, cy - 4), bottom, true);
      }
    }

    function meter(frame, d) {
      const M = p.m;
      const limit = d.lim !== null ? d.lim : d.bus;
      // By the sum of the breakers the column is the load breakers plus the solar breaker, against the bus alone.
      const lim120Shown = d.sumForm ? null : d.lim120;
      const base = d.sumForm ? d.loadBrk : d.main;
      // Pixels only: the column runs a little past the largest figure the tool gave.
      const scaleTop = Math.max(d.totalA, d.bus, lim120Shown || 0, base) * 1.08;
      const over = d.state === "fail" && d.totalA > limit;
      const solTop = d.totalA;
      // The verdict and the ways out first: on a wide sheet their list sets how high the column may reach.
      const listEnd = tall ? 0 : verdictAndWays(d);
      if (!tall) {
        const C = { ...L.col, top: Math.max(L.col.top, listEnd + 52) };
        const H = C.base - C.top;
        const y = (a) => C.base - (Math.max(0, a) / scaleTop) * H;
        attr(M.frame, { x1: C.x - 14, x2: C.x + C.w + 14, y1: C.base, y2: C.base });
        tween(M.segMain, { x: C.x, y: y(base), width: C.w, height: C.base - y(base) }, frame);
        const sTop = y(solTop);
        tween(M.segSol, { x: C.x, y: sTop, width: C.w, height: Math.max(0, y(base) - sTop) }, frame);
        const oTop = over ? y(solTop) : y(limit);
        attr(M.segOver, { x: C.x, visibility: over ? "visible" : "hidden" });
        tween(M.segOver, { y: oTop, height: over ? Math.max(0, y(limit) - oTop) : 0, width: C.w }, frame);
        const wx = L.words.x;
        attr(M.lim100, { x1: C.x, x2: wx - 8, y1: y(d.bus), y2: y(d.bus) });
        if (lim120Shown !== null) attr(M.lim120, { x1: C.x, x2: wx - 8, y1: y(lim120Shown), y2: y(lim120Shown), visibility: "visible" });
        else attr(M.lim120, { visibility: "hidden" });
        // Words on the main block, the solar block and the total.
        // The main's words in the stretch of its block that no limit line crosses, the tallest one.
        const cutsY = [y(d.bus)].concat(lim120Shown !== null ? [y(lim120Shown)] : []).filter((cy) => cy > y(base) + 4 && cy < C.base - 4).sort((a, b) => a - b);
        const runsY = [];
        let fromY = y(base);
        for (const cy of cutsY) { runsY.push([fromY, cy - 3]); fromY = cy + 3; }
        runsY.push([fromY, C.base]);
        const runY = runsY.reduce((m, r) => (r[1] - r[0] > m[1] - m[0] ? r : m), runsY[0]);
        const mainMid = (runY[0] + runY[1]) / 2;
        attr(M.mainIn, { x: C.x + C.w / 2, y: mainMid - 2 });
        setLabel(M.mainIn, thumb ? "" : d.sumForm ? "load breakers" : "main", C.w - 6);
        if (M.mainIn2) {
          // A small main's block is too short for its two lines: one line then, or, shorter still, under the column.
          const tallRun = runY[1] - runY[0], amps = `${num(base)} A`;
          const one = [`${d.sumForm ? "load breakers" : "main"} ${amps}`, amps];
          const inside = tallRun >= 38, under = tallRun < 22;
          attr(M.mainIn2, { x: C.x + C.w / 2, y: inside ? mainMid + 16 : under ? C.base + 20 : mainMid + 5, class: `t ${under ? "t-val" : "pvi-white"}` });
          if (inside) setLabel(M.mainIn2, amps);
          else { setLabel(M.mainIn, ""); if (under) setLabel(M.mainIn2, one[0]); else fitWords(M.mainIn2, one, C.w - 8); }
        }
        // The total on the column's own side of every limit line: over the column when no line runs between,
        // else inside its top, else beside it with a short leader.
        const lineYs = [y(d.bus)].concat(lim120Shown !== null ? [y(lim120Shown)] : []);
        const clearOf = (a, b) => !lineYs.some((ly) => ly > a && ly < b);
        const mainTop = mainMid - 20;
        let spot = "beside";
        if (clearOf(sTop - 36, sTop - 1)) spot = "above";
        else if (clearOf(sTop + 1, sTop + 32) && sTop + 32 < mainTop) spot = "inside";
        if (M.solIn) {
          const sy = Math.max(spot === "beside" ? sTop + 36 : sTop + 4, (sTop + y(base)) / 2 - 6);
          attr(M.solIn, { x: C.x - 10, y: sy, "text-anchor": "end" });
          attr(M.solIn2, { x: C.x - 10, y: sy + 17, "text-anchor": "end" });
          setLabel(M.solIn, d.sumForm ? "+ solar breaker" : "+ 125% of solar");
          setLabel(M.solIn2, d.sumForm ? `${num(d.solBrk)} A` : d.s125);
        }
        if (spot === "above") attr(M.total, { x: C.x + C.w / 2, y: sTop - 12, "text-anchor": "middle", class: "t t-big" });
        else if (spot === "inside") attr(M.total, { x: C.x + C.w / 2, y: sTop + 25, "text-anchor": "middle", class: "t t-big pvi-halo" });
        else attr(M.total, { x: C.x - 16, y: sTop + 9, "text-anchor": "end", class: "t t-big" });
        setLabel(M.total, `${d.total} A`);
        if (M.leader) attr(M.leader, spot === "beside" ? { x1: C.x - 12, x2: C.x, y1: sTop + 1, y2: sTop, visibility: "visible" } : { visibility: "hidden" });
        // The two limits, written at their lines, with the tool's word for each rule.
        const ly100 = y(d.bus), ly120 = lim120Shown !== null ? y(lim120Shown) : ly100 - 6;
        if (d.sumForm) rulesForSum(d, wx, ly100 + 18, ly100 - 24);
        else {
          placeRule(M.l100, M.l100b, M.s100, wx, ly100 + 18, `100 percent: the ${num(d.bus)} A bus`, d.r100.result);
          placeRule(M.l120, M.l120b, M.s120, wx, ly120 - 24,
            label120(d, lim120Shown), d.r120.result, lim120Shown === null ? String(d.r120.substitution) : "");
        }
        p.lowest = ly100 + 40;
      } else {
        const Bm = L.bar;
        const W = Bm.w;
        const x = (a) => Bm.x + (Math.max(0, a) / scaleTop) * W;
        attr(M.frame, { x1: Bm.x, x2: Bm.x, y1: Bm.y - 6, y2: Bm.y + Bm.h + 6 });
        tween(M.segMain, { x: Bm.x, y: Bm.y, width: x(base) - Bm.x, height: Bm.h }, frame);
        tween(M.segSol, { x: x(base), y: Bm.y, width: Math.max(0, x(solTop) - x(base)), height: Bm.h }, frame);
        attr(M.segOver, { y: Bm.y, height: Bm.h, visibility: over ? "visible" : "hidden" });
        tween(M.segOver, { x: x(limit), width: over ? Math.max(0, x(solTop) - x(limit)) : 0 }, frame);
        attr(M.lim100, { x1: x(d.bus), x2: x(d.bus), y1: Bm.y - 10, y2: Bm.y + Bm.h + 10 });
        if (lim120Shown !== null) attr(M.lim120, { x1: x(lim120Shown), x2: x(lim120Shown), y1: Bm.y - 10, y2: Bm.y + Bm.h + 10, visibility: "visible" });
        else attr(M.lim120, { visibility: "hidden" });
        if (M.tick100) { attr(M.tick100, { x: x(d.bus), y: Bm.y + Bm.h + 30, "text-anchor": "middle" }); setLabel(M.tick100, "100%"); }
        if (M.tick120) { attr(M.tick120, { x: lim120Shown !== null ? x(lim120Shown) : 0, y: Bm.y + Bm.h + 30, "text-anchor": "middle" }); setLabel(M.tick120, lim120Shown !== null ? "120%" : ""); }
        if (M.tick100 && lim120Shown !== null && x(lim120Shown) - x(d.bus) < (tall ? 64 : 44)) {
          // A small bus's lines stand near the sheet's left edge: the pair moves right enough to stay on it.
          const end = Math.max(x(d.bus) - 3, 50);
          attr(M.tick100, { "text-anchor": "end", x: end });
          attr(M.tick120, { "text-anchor": "start", x: Math.max(x(lim120Shown) + 3, end + 7) });
        }
        // The main's words in the stretch of its block that no limit line crosses.
        const mainWords = d.sumForm ? `load breakers ${num(base)} A` : `main ${num(d.main)} A`;
        const cuts = [x(d.bus)].concat(lim120Shown !== null ? [x(lim120Shown)] : []).filter((cx) => cx > Bm.x + 4 && cx < x(base) - 4).sort((a, b) => a - b);
        const runs = [];
        let from = Bm.x;
        for (const cx of cuts) { runs.push([from, cx - 4]); from = cx + 4; }
        runs.push([from, x(base)]);
        const need = mainWords.length * 15 * 0.56 + 10;
        const run = runs.find(([a, b]) => b - a >= need) || runs.reduce((m, r) => (r[1] - r[0] > m[1] - m[0] ? r : m), runs[0]);
        attr(M.mainIn, { x: (run[0] + run[1]) / 2, y: Bm.y + Bm.h / 2 + 5 });
        const inside = fitWords(M.mainIn, [mainWords, `${num(base)} A`], run[1] - run[0] - 8);
        // A small main's block is narrower than its own figure: the words go under it, left of the first limit's.
        if (M.mainIn2) {
          attr(M.mainIn2, { x: Bm.x, y: Bm.y + Bm.h + 30, "text-anchor": "start" });
          const tick = M.tick100 ? Number(M.tick100.getAttribute("x")) - (M.tick100.getAttribute("text-anchor") === "end" ? 46 : 26) : Bm.x + W;
          if (inside) setLabel(M.mainIn2, "");
          else fitWords(M.mainIn2, [mainWords, `${num(base)} A`], tick - 8 - Bm.x);
        }
        if (M.solIn) {
          attr(M.solIn, { x: Bm.x + W, y: Bm.y - 16, "text-anchor": "end" });
          setLabel(M.solIn, d.sumForm ? `+ solar breaker ${num(d.solBrk)} A` : `+ 125% of solar ${d.s125}`);
          setLabel(M.solIn2, "");
        }
        attr(M.total, { x: Bm.x, y: Bm.y - 16, "text-anchor": "start" });
        setLabel(M.total, `${d.total} A`);
        if (d.sumForm) rulesForSum(d, Bm.x, Bm.y + Bm.h + 54, Bm.y + Bm.h + 96);
        else {
          placeRule(M.l100, M.l100b, M.s100, Bm.x, Bm.y + Bm.h + 54, `100 percent: the ${num(d.bus)} A bus`, d.r100.result);
          placeRule(M.l120, M.l120b, M.s120, Bm.x, Bm.y + Bm.h + 96,
            label120(d, lim120Shown), d.r120.result, lim120Shown === null ? String(d.r120.substitution) : "");
        }
        p.lowest = Bm.y + Bm.h + 118;
        verdictAndWays(d);
      }
    }

    function placeRule(t, t2, mark, x, y, text, res, why = "") {
      clear(mark);
      if (!t) return;
      const st = ruleState(res);
      stateShape(mark, st, { x: x + 9, y: y - 5, size: 16 });
      attr(t, { x: x + 24, y });
      setLabel(t, text);
      attr(t2, { x: x + 24, y: y + 18, class: `t ${st === "pass" ? "pvi-fit-pass" : st === "fail" ? "pvi-fit-fail" : "pvi-fit-none"}` });
      setLabel(t2, why ? why[0].toUpperCase() + why.slice(1) : ruleWord(res));
    }

    // By the sum of the breakers: that rule's row with the board's own mark, then the two bus rules the tool
    // also worked, in one row with their results.
    function rulesForSum(d, x, ySum, yRules) {
      const M = p.m;
      clear(M.s100); clear(M.s120);
      if (!M.l100) return;
      stateShape(M.s100, d.state, { x: x + 9, y: ySum - 5, size: 16 });
      attr(M.l100, { x: x + 24, y: ySum }); setLabel(M.l100, `sum of the breakers: the ${num(d.lim)} A bus`);
      attr(M.l100b, { x: x + 24, y: ySum + 18, class: `t ${d.state === "pass" ? "pvi-fit-pass" : d.state === "fail" ? "pvi-fit-fail" : "pvi-fit-none"}` });
      setLabel(M.l100b, d.verdictWord);
      const both = ruleState(d.r100.result) === ruleState(d.r120.result);
      const st = ruleState(d.r100.result) === "pass" || ruleState(d.r120.result) === "pass" ? "pass" : "fail";
      stateShape(M.s120, st, { x: x + 9, y: yRules - 5, size: 16 });
      attr(M.l120, { x: x + 24, y: yRules });
      if (tall) fitWords(M.l120, ["100 and 120 percent rules: main + 125% of solar", "100 and 120 percent rules: main + 125%", "100 and 120 percent rules"], L.w - 6 - (x + 24));
      else setLabel(M.l120, `100 and 120 percent rules: main + 125% of solar`);
      attr(M.l120b, { x: x + 24, y: yRules + 18, class: `t ${st === "pass" ? "pvi-fit-pass" : "pvi-fit-fail"}` });
      setLabel(M.l120b, both ? `${ruleWord(d.r100.result)}, both` : `100 percent ${ruleWord(d.r100.result)}; 120 percent ${ruleWord(d.r120.result)}`);
    }

    function verdictAndWays(d) {
      const M = p.m;
      const st = d.worstState;
      clear(M.vShape);
      const vx = tall ? 22 : L.col.x - 20, vy = tall ? 36 : 40;
      const size = thumb ? 44 : tall ? 26 : 28;
      stateShape(M.vShape, st, { x: vx + size * 0.48, y: vy, size: size * 0.96 });
      attr(M.vWord, { x: vx + size * 1.15, y: vy + size * 0.36, class: `t-big verdict-word` });
      M.vShape.setAttribute("class", `st-mark st-${st}`);
      setLabel(M.vWord, `${STATE_WORDS[st] || st.toUpperCase()}`);
      if (M.vPhrase) {
        let w = (STATE_WORDS[st] || "").length * size * 0.72;
        try { if (M.vWord.isConnected && M.vWord.getComputedTextLength) w = M.vWord.getComputedTextLength() || w; } catch { /* no layout */ }
        attr(M.vPhrase, { x: vx + size * 1.15 + w + 12, y: vy + size * 0.36 });
        setLabel(M.vPhrase, `${d.verdictWord === "marginal" ? "" : `${d.verdictWord} `}on the load side`, L.w - 8 - (vx + size * 1.15 + w + 12));
      }
      M.vWord.parentNode && M.vWord.setAttribute("style", `fill: var(--${st === "pass" ? "pass" : st === "fail" ? "fail" : st === "none" ? "ink-2" : "hold"})`);
      if (M.vLine) { attr(M.vLine, { x: vx, y: vy + 34 }); setLabel(M.vLine, d.farRoom ? `This bus takes ${d.roomShort} of solar; ${d.farRoom} at the far end` : `This bus takes ${d.roomShort} of solar${d.roomKw ? `, about ${d.roomKw}` : ""}`); }
      if (!M.ways.length) return 0;
      // What else the tool failed or marked, first, in its own words; then its ways out.
      const fixes = d.fixes.map((c) => c.name);
      const items = fixes.concat(d.ways.map(shortWay)).slice(0, M.wayN.length);
      // On a wide sheet the list runs from beside the board to the right edge, over the inverters.
      const x0 = tall ? 22 : L.ways.x;
      const y0 = tall ? p.lowest + 34 : 104;
      attr(M.waysHead, { x: x0, y: y0 });
      setLabel(M.waysHead, d.ways.length ? (fixes.length ? "To fix, and the ways out the calculator gives" : "Ways out the calculator gives") : fixes.length ? "To fix" : (st === "pass" ? "No way out needed" : ""));
      // Each line as long as its room; on a wide sheet a line level with the inverters starts past them.
      const full = (tall ? 416 : L.w - 10 - L.ways.x - 20) - 6;
      const side = p.side;
      const lineAt = (yy) => (side && yy + 5 > side.top - 4 && yy - 13 < side.bottom + 4 ? Math.max(x0 + 20, side.right + 34) : x0 + 20);
      const width = (node, t) => {
        setLabel(node, t);
        try { if (node.isConnected) { const w = node.getComputedTextLength(); if (w) return w; } } catch { /* no layout */ }
        return t.length * (tall ? WAY_TALL.size : WAY_SIZE) * 0.53;
      };
      let y = y0 + (tall ? 24 : 21), used = 0;
      M.wayN.forEach((nn, k) => {
        setLabel(nn, "");
        if (!items[k]) return;
        let rest = items[k], first = true, x1 = 0;   // an item keeps the indent it started with, or a deeper one
        while (rest && used < M.ways.length) {
          const lx = x1 = Math.max(x1, lineAt(y)), room = full - (lx - (x0 + 20));
          const t = M.ways[used++];
          let line = rest;
          if (width(t, rest) > room) {
            const parts = rest.split(" ");
            let j = parts.length - 1;
            while (j > 1 && width(t, parts.slice(0, j).join(" ")) > room) j--;
            line = parts.slice(0, j).join(" ");
          }
          rest = rest.slice(line.length).trim();
          attr(t, { x: lx, y });
          setLabel(t, line, room + 6);
          if (first) { attr(nn, { x: lx - 20, y }); setLabel(nn, `${k + 1}`); first = false; }
          y += tall ? WAY_TALL.lead : WAY_LEAD;
        }
        y += tall ? 6 : 4;
      });
      for (let k = used; k < M.ways.length; k++) setLabel(M.ways[k], "");
      return items.length ? y - (tall ? WAY_TALL.lead : WAY_LEAD) : y0;
    }

    return (frame) => {
      frame0 = frame;
      const i = frame.inputs;
      const key = JSON.stringify([i.is_service_equipment, tall, thumb, singlePhase(frame.result)]);
      if (key !== shape) { p = makeParts(frame); shape = key; placedY = null; }
      const d = read(frame);
      lastD = d;
      // Words that follow the job.
      if (tall && !thumb) fitWords(p.plate, [`${p.service ? "Service switchboard" : "Switchboard"}, ${num(d.bus)} A bus`, `${p.service ? "Service board" : "Board"}, ${num(d.bus)} A bus`, `${num(d.bus)} A bus`], p.plateW);
      else setLabel(p.plate, thumb ? "" : `${p.service ? "Service switchboard" : "Switchboard"}, ${num(d.bus)} A bus`);
      if (tall && !thumb) fitWords(p.mainText, [`${num(d.main)} A main`, `${num(d.main)} A`], p.mainTextW);
      else setLabel(p.mainText, `${num(d.main)} A main`);
      put(p.utilNote, `in through the ${num(d.main)} A main`);
      const mainBad = d.mainCheck && d.mainCheck.state === "fail";
      attr(p.mainFace, { class: `eq-device eq-device-on pvi-main ${mainBad ? "st-fail" : ""}` });
      put(p.flowWords, d.far ? "Fed from opposite ends: the two meet on the bars" : d.farSaid ? "Both fed from the top: they stack on the same bars" : "Where the solar breaker sits was not said: drawn beside the main");
      // The solar breaker slides between the far end and the spot beside the main.
      const target = d.far ? p.rows[p.rows.length - 1] : p.rows[0];
      const from = placedY;
      if (from !== null && from !== target && animate(frame)) {
        // A slide still running when the next answer lands draws that answer's words, never the older ones.
        tweenValue(p, from, target, frame, (v) => placeSolar(v, lastD), 260);
      } else tweenValue(p, target, target, frame, (v) => placeSolar(v, lastD), 260); // stops any slide still running
      placedY = target;
      p.side = tall ? null : sideBlock(target);
      meter(frame, d);
      root.setAttribute("data-state", d.worstState);
    };
  },
};

// ---------- the home page's thumbnail ----------
// One bold subject and the card's figure, on the kit's shared frame (kit/thumb.js), with no other words.
import * as T from "../kit/thumb.js";

function thumbPicture(root, headline) {
  const t = T.frame(root), d = T.draw(t.art);
  // The board: its bus with the main at the top and the solar breaker at the far end, and the main plus the
  // solar at 125 percent against what the bus is allowed.
  d("rect", { x: 26, y: 18, width: 120, height: 176, rx: 3, style: T.ink(3, "#e3eaf3") });
  d("line", { x1: 86, y1: 40, x2: 86, y2: 172, style: { stroke: "var(--amber)", "stroke-width": 12 } });
  T.breakerFace(t.art, { x: 64, y: 24, w: 44, h: 40 });
  T.breakerFace(t.art, { x: 64, y: 148, w: 44, h: 40 });
  T.module(t.art, { x: 160, y: 26, w: 34, h: 50, cols: 2, rows: 3 });
  T.module(t.art, { x: 160, y: 84, w: 34, h: 50, cols: 2, rows: 3 });
  d("path", { d: "M177 134 L177 168 L108 168", style: { fill: "none", stroke: "var(--ink)", "stroke-width": 5 } });
  const bars = T.group(t.art, {});
  return (f) => {
    T.clear(bars);
    const h = headline(f), said = String(T.maybe(f.result, ["answer", "load side on this board"], ""));
    const value = T.n(h.value), limit = said.includes("against") ? T.numberAfter(said, "against") : null;
    T.bar(bars, { x: 226, y: 90, w: 230, h: 48, value, limit, scale: Math.max(value, limit || 0) * 1.08 || 1, state: h.state === "fail" ? "fail" : "pass" });
    t.figure(`${h.value} ${h.unit}`.trim(), h.state);
  };
}
