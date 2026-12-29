// Card EV 2, one charger's branch circuit. What a person should SEE: one garage wall with the panel, the run,
// the charger and the front of the car, the charger's breaker lit in the panel, the wires cut across at true
// relative size, and the two answers a reader acts on (GFCI, disconnect) as plain yes or no with their sections;
// under it, one amp scale from the number on the charger's plate, up by the 1.25 for continuous load, to the
// breaker and the wire, so a bigger charger visibly steps all three. The decision: what breaker, wire and ground
// do I pull for this charger, and does it need a disconnect or GFCI? Every figure is an input or is read from the
// ev-branch-circuit tool's own answer and steps.

import {
  svg, group, clear, pick, maybe, numberIn, step, check, worst, num, label, setLabel, attr, tween, system, conductors,
  raceway, dimension, stateShape, equipment, STATE_WORDS,
} from "../kit/stage.js";

// ---------- reading the tool's answer ----------

// The last bracketed citation the tool wrote in a line: "... (210.20(A), 240.6(A))" gives "210.20(A), 240.6(A)".
function citeIn(textValue) {
  const s = String(textValue || "").trim();
  if (!s.endsWith(")")) return "";
  let depth = 0;
  for (let i = s.length - 1; i >= 0; i--) {
    if (s[i] === ")") depth++;
    else if (s[i] === "(" && --depth === 0) return s.slice(i + 1, -1);
  }
  return "";
}

// Words wrapped to a width in drawing units, at a size, by a generous guess at bold type, in as few lines as
// fit, a section number kept with its "by" or bracket, else as even as they go: "Not called for" over "by 625.54".
function wrapPx(words, px, size) {
  const list = String(words).split(/\s+/).filter(Boolean);
  const fits = (line) => line.length * size * 0.6 <= px;
  const greedy = [];
  for (const w of list) {
    const line = greedy.length ? `${greedy[greedy.length - 1]} ${w}` : w;
    if (greedy.length && fits(line)) greedy[greedy.length - 1] = line;
    else greedy.push(w);
  }
  if (greedy.length !== 2) return greedy;
  // A section number stays with the word that brings it in: break before "by ..." or "(...)" when that fits.
  for (let i = list.length - 1; i > 0; i--) {
    const two = [list.slice(0, i).join(" "), list.slice(i).join(" ")];
    if (/^(by|\()/.test(list[i]) && two.every(fits)) return two;
  }
  let best = greedy;
  for (let i = 1; i < list.length; i++) {
    const two = [list.slice(0, i).join(" "), list.slice(i).join(" ")];
    if (two.every(fits) && Math.max(...two.map((t) => t.length)) < Math.max(...best.map((t) => t.length))) best = two;
  }
  return best;
}

// "a: b" as two lines, cut at the first colon the tool wrote.
function twoLines(textValue) {
  const s = String(textValue || "");
  const at = s.indexOf(": ");
  return at > 0 ? [s.slice(0, at), s.slice(at + 2)] : [s, ""];
}

function read(result) {
  const ans = pick(result, ["answer"]);
  const charger = step(result, "The charger");
  const load = step(result, "The charger's load");
  const cont = step(result, "Continuous load");
  const brk = step(result, "Smallest breaker");
  const wire = step(result, "Smallest wire");
  const gnd = step(result, "Equipment ground");
  // With gfci_provided given, a receptacle's GFCI is a check with the user's own answer in it, not a step.
  const said = check(result, "GFCI for personnel");
  const gfci = said ? { result: `required: ${String(said.detail).replace(/\. .*$|\.$/, "")}`, substitution: "receptacle" } : step(result, "GFCI");
  const disc = step(result, "Disconnect");
  // "#6 copper carries 65 A at 75C", "2 sets of 400 kcmil copper carries 670 A at 75C" in the tool's own working.
  const carries = String(wire.substitution).match(/((?:\d+ sets of )?#?[\w/]+(?: kcmil)? \w+) carries (\d[\d,]*(?:\.\d+)?) A at (\d+ ?C)/);
  const checks = result.checks || [];
  return {
    ans,
    kind: charger.substitution,
    plateText: load.result, plate: numberIn(load.result),
    contText: cont.result, cont: numberIn(cont.result), contWork: cont.substitution, contCite: citeIn(cont.formula),
    brkText: brk.result, brk: numberIn(brk.result), brkWork: brk.substitution, brkCite: citeIn(brk.formula),
    wireText: pick(ans, ["wire"]), wireSize: wire.result.replace(/\s*\(.*\)$/, ""), wireWhy: (wire.result.match(/\((.*)\)$/) || [])[1] || "",
    carries: carries ? { what: carries[1], text: `${carries[2]} A`, amps: numberIn(carries[2]), col: carries[3] } : null,
    gnd: gnd.result, gndCite: citeIn(gnd.formula),
    gfci: pick(ans, ["GFCI"]), gfciWork: gfci.result, receptacle: gfci.substitution === "receptacle",
    disc: pick(ans, ["disconnect"]), discNeeded: /^needed/.test(String(pick(ans, ["disconnect"]))), discWork: disc.substitution,
    notChecked: maybe(ans, ["not checked"], ""),
    check: checks[0] || null,
    state: worst(checks.map((c) => c.state)) || "none",
  };
}

// The wires the drawing shows, in their common colours: the hots and the ground the tool sizes, and the
// neutral only where it is one of the two circuit wires (a 120 V charger, or a 277 V one off a 480Y/277 panel).
function wiresFor(inputs) {
  const c = inputs.charger || {};
  const phase = Number(c.phase);
  const volts = Number(c.volts);
  if (phase === 3) return { sys: system(volts, 3), wires: ["a", "b", "c", "egc"], neutral: false };
  if (volts === 277) return { sys: "480", wires: ["a", "n", "egc"], neutral: true };
  if (volts >= 200) return { sys: volts === 480 ? "480" : "240", wires: ["a", "b", "egc"], neutral: false };
  return { sys: "240", wires: ["a", "n", "egc"], neutral: true };
}

// How wide a label is drawn, or a fair guess while the sheet is not laid out yet.
function textWidth(node, words, size) {
  const measured = node && node.getComputedTextLength ? node.getComputedTextLength() : 0;
  return measured || String(words).length * size * 0.56;
}

// The tool's sentence cut into lines of about `chars` characters, at spaces.
function wrap(textValue, chars) {
  const out = [];
  let line = "";
  for (const word of String(textValue).split(/\s+/)) {
    if (line && (line + " " + word).length > chars) { out.push(line); line = word; } else line = line ? `${line} ${word}` : word;
  }
  if (line) out.push(line);
  return out;
}

// Push labels along one line apart so none overlaps the next; each item is { at, size }.
function spread(items, gap, lo, hi) {
  const list = items.filter(Boolean).sort((a, b) => a.at - b.at);
  for (let i = 1; i < list.length; i++) {
    const need = (list[i - 1].size + list[i].size) / 2 + gap;
    if (list[i].at - list[i - 1].at < need) list[i].at = list[i - 1].at + need;
  }
  const over = list.length ? list[list.length - 1].at + list[list.length - 1].size / 2 - hi : 0;
  if (over > 0) for (const it of list) it.at -= over;
  for (let i = list.length - 2; i >= 0; i--) {
    const need = (list[i].size + list[i + 1].size) / 2 + gap;
    if (list[i + 1].at - list[i].at < need) list[i].at = list[i + 1].at - need;
  }
  const under = list.length ? lo - (list[0].at - list[0].size / 2) : 0;
  if (under > 0) for (const it of list) it.at += under;
  return list;
}

// The tool's wire words on two lines under the wires they name: "#3 copper at 75C" is "#3 copper" over "at 75C".
const twoWords = (words) => {
  const m = String(words).match(/^(.*?)\s+(at\s+\S+)$/);
  return m ? [m[1], m[2]] : [String(words)];
};

// Wire sizes as the drawing shows them, from the tool's own words: "#6 copper" is 6, "1/0 aluminum" is 1/0,
// "2 sets of 400 kcmil copper" is 400. Anything else is "", and is not drawn.
const sizeOf = (words) => {
  const said = String(words);
  const kcmil = said.match(/(\d+) kcmil/);
  if (kcmil) return kcmil[1];
  const awg = said.match(/#(\d+)\b|\b(\d\/0)\b/);
  return awg ? awg[1] || awg[2] : "";
};
// How many parallel sets the tool's words give: "3 sets of 600 kcmil copper" is 3; one when it names none.
const setsOf = (words) => Number((String(words).match(/^(\d+) sets of /) || [])[1]) || 1;
const isAl = (words) => /alumin/i.test(String(words));

// Pixels only, for the section at true relative size: outside diameter (inches) of THHN/THWN-2 building wire
// and of the bare stranded core, copied from the pack's own tables.thhn_diameter_in and bare_diameter_in.
// No figure from these is written on the sheet; the sizes named are the tool's.
const THHN_IN = { "14": 0.111, "12": 0.130, "10": 0.164, "8": 0.216, "6": 0.254, "4": 0.324, "3": 0.352, "2": 0.384,
  "1": 0.446, "1/0": 0.486, "2/0": 0.532, "3/0": 0.584, "4/0": 0.642, "250": 0.711, "300": 0.766, "350": 0.817,
  "400": 0.864, "500": 0.949, "600": 1.051, "700": 1.122, "750": 1.156, "800": 1.188, "900": 1.252, "1000": 1.31 };
const BARE_IN = { "14": 0.073, "12": 0.092, "10": 0.116, "8": 0.146, "6": 0.184, "4": 0.232, "3": 0.260, "2": 0.292,
  "1": 0.332, "1/0": 0.372, "2/0": 0.418, "3/0": 0.470, "4/0": 0.528, "250": 0.575, "300": 0.630, "350": 0.681,
  "400": 0.728, "500": 0.813, "600": 0.893, "700": 0.964, "750": 0.998, "800": 1.030, "900": 1.094, "1000": 1.152 };

// Insulation colours of the wires drawn, the same common colours the run uses, and their names for the caption.
const INSULATION = {
  "480": { a: "var(--p480-a)", b: "var(--p480-b)", c: "var(--p480-c)", n: "var(--p480-n)", egc: "var(--egc)" },
  // A system with no common colours here (three-phase 240 V) is drawn in plain ink, as the run is.
  plain: { a: "var(--ink)", b: "var(--ink)", c: "var(--ink)", n: "var(--ink)", egc: "var(--egc)" },
  other: { a: "var(--p208-a)", b: "var(--p208-b)", c: "var(--p208-c)", n: "var(--p208-n)", egc: "var(--egc)" },
};
const COLOUR_WORDS = {
  "480": { a: "brown", b: "orange", c: "yellow", n: "gray", egc: "green" },
  other: { a: "black", b: "red", c: "blue", n: "white", egc: "green" },
};
const coloursOf = (sys) => (sys === "480" || sys === "plain" ? sys : "other");

// ---------- layout ----------
// Wide is 1000 x 650: the garage wall across the top (floor at y 420) with the two yes-or-no answers and the
// circuit's answer above it, and the amp scale under it. Tall is 480 x 1015: answer, the yes-or-no items, the
// wall, the wires' section, the amp scale. Not to scale: the panel, wire and charger are drawn large.
const WIDE = {
  w: 1000, h: 650, floor: 420, runY: 212, pipeD: 22,
  panel: { x: 28, y: 56, w: 140, h: 300 }, evRow: 6, breakAt: 300, cutX: 356,
  disc: { x: 420, y: 174, w: 64, h: 76 }, recep: { x: 520, s: 30 }, charger: { x: 580, y: 168, w: 110, h: 150 },
  car: { nose: 770, k: 1.05, crop: 1000 },
  answer: { x: 990, y: 36, anchor: "end", max: 400, flagMax: 290, wrap: 36, lines: 3 },
  items: { x: 184, rows: [26, 104], box: 176, max: 196, wrap: 28, leaders: true },
  brkTag: { x: 184, y: 186 },
  section: { x: 190, y: 252, w: 330, h: 194, perIn: 210 },
  scale: { x0: 60, x1: 940, title: 476, up: 512, dim: 550, bar: 562, barH: 16, down: 604 },
  font: { name: 17, val: 16, note: 14, big: 32, word: 20, box: 14, sec: 14, dim: 14, eq: 15, flag: 18, noteGap: 17 },
  scaleTitle: "From the plate to the breaker, on one amp scale", wallTop: 0,
};
// On a phone the tall sheet is drawn at about 0.7, so no word is under 16 units (11 px) and the figures, the
// yes-or-no words and the dimension are 19 (13 px); the breaker's tag and the answer's title, which repeat the
// answer, are left off.
const TALL = {
  w: 480, h: 1110, floor: 680, runY: 520, pipeD: 18, wallTop: 370,
  panel: { x: 12, y: 390, w: 110, h: 230 }, evRow: 4, breakAt: 196, cutX: 162,
  disc: { x: 218, y: 492, w: 44, h: 56 }, recep: { x: 278, s: 22 }, charger: { x: 318, y: 476, w: 74, h: 104 },
  car: { nose: 404, k: 0.72, crop: 480 },
  answer: { x: 16, y: 6, anchor: "start", max: 448, flagMax: 448, wrap: 42, lines: 3 },
  items: { x: 16, rows: [192, 282], box: 176, max: 256, wrap: 28, leaders: false },
  brkTag: null,
  section: { x: 16, y: 692, w: 448, h: 200, perIn: 180 },
  scale: { x0: 24, x1: 456, title: 916, up: 956, dim: 994, bar: 1006, barH: 16, down: 1052 },
  font: { name: 17, val: 19, note: 16, big: 30, word: 22, box: 19, sec: 19, dim: 19, eq: 17, flag: 22, noteGap: 19 },
  scaleTitle: "Plate to breaker, on one amp scale",
};

// The car's side, nose to the left, in units from the nose (x 0) and the floor (y 0).
const CAR = {
  body: "M420,-35 L162,-35 A56,56 0 0 0 48,-35 L8,-35 Q0,-36 0,-50 L2,-80 Q4,-98 24,-104 L114,-122 Q154,-158 204,-204 Q214,-212 244,-214 L420,-216",
  glass: "M126,-124 L206,-196 Q214,-202 236,-203 L330,-204 L330,-124 Z",
  wheel: { x: 105, y: -50, r: 46 },
  port: { x: 22, y: -96 },
};

export default {
  tool: "ev-branch-circuit",
  question: "What breaker, wire and ground does this charger need?",
  size: [WIDE.w, WIDE.h],
  thumbView: T.THUMB.view,
  tall: [TALL.w, TALL.h],
  knobs: [
    { path: "charger.nameplate_input_amps", label: "Charger input (off the plate)", short: "Charger", unit: "A", min: 12, max: 80, step: 1 },
    { path: "connection", label: "Hardwired or on a receptacle", short: "Hookup", unit: "", options: ["hardwired", "receptacle"] },
    { path: "material", label: "Wire metal", short: "Metal", unit: "", options: [{ value: "cu", label: "copper" }, { value: "al", label: "aluminum" }] },
    { path: "terminals_75c", label: "Breaker and charger marked 75 °C", short: "Lugs", unit: "", options: ["yes", "no"] },
  ],
  // Big DC fast chargers, beyond the knob's range, where the tool gives parallel sets: checkLabels draws these too.
  views: (base) => [
    { what: "a 500 A DC fast charger at 480 V, copper", inputs: { ...base, connection: "hardwired", material: "cu",
      charger: { kind: "dc fast", phase: 3, volts: 480, nameplate_input_amps: 500, output_kw: 380 } } },
    { what: "a 1000 A DC fast charger at 208 V, aluminum", inputs: { ...base, connection: "hardwired", material: "al",
      charger: { kind: "dc fast", phase: 3, volts: 208, nameplate_input_amps: 1000, output_kw: 330 } } },
  ],
  sweep: {
    path: "charger.nameplate_input_amps", label: "Charger input", unit: "A", min: 12, max: 80, step: 1,
    y: (frame) => numberIn(pick(frame.result, ["answer", "breaker"])),
    yLabel: "Smallest breaker", yUnit: "A",
  },

  headline(frame) {
    const r = read(frame.result);
    const disc = r.discNeeded ? ` Disconnect ${r.disc}.` : "";
    const gfci = r.receptacle ? ` GFCI ${r.gfci}.` : "";
    const flag = r.check ? ` ${STATE_WORDS[r.check.state]}: ${r.check.name}.` : "";
    return {
      value: num(r.brk), unit: "A",
      says: `breaker, ${r.wireText}, ground ${r.gnd}. Load counted: ${r.ans["load counted"]}.${disc}${gfci}${flag}`,
      state: r.state,
      word: r.state === "none" ? "SIZED" : undefined,
    };
  },

  caption(frame) {
    const r = read(frame.result);
    const w = wiresFor(frame.inputs);
    const named = COLOUR_WORDS[coloursOf(w.sys)];
    const names = named ? w.wires.map((x) => named[x]) : [];
    const colours = named ? `Wires in common colours (${names.slice(0, -1).join(", ")} and ${names[names.length - 1]}; local practice varies)`
      : "Wires in plain ink with a green ground, as no common colours are drawn for this voltage";
    const neutral = w.neutral ? `The ${named.n} is the circuit's other wire.` : "No neutral is drawn: the tool sizes none.";
    const nc = String(r.notChecked).split(/(?<=\.)\s+/)[0];
    return `A garage wall from the front, not to scale: the panel, wire and charger are drawn large, the car small. The run is ` +
      `broken because its length is not given. ${colours}; section A draws them ` +
      `at true relative size as THHN. ${neutral} The scale below runs from the charger's plate to the breaker; the hatched part is ` +
      `the 1.25 for continuous load.${nc ? ` Not checked by the tool: ${nc}` : ""}`;
  },

  describe(frame) {
    const r = read(frame.result);
    const parts = [`Charger: ${r.kind}, ${r.plateText} input off the plate, ${frame.inputs.connection}.`,
      `Counted as continuous: ${r.contWork} = ${r.contText}.`,
      `Breaker: ${r.brkText}, ${r.brkWork}.`,
      `Wire: ${r.wireText}${r.carries ? `; ${r.carries.what} carries ${r.carries.text} at ${r.carries.col}` : ""}${r.wireWhy ? ` (${r.wireWhy})` : ""}.`,
      `Ground: ${r.gnd}.`, `GFCI: ${r.gfci}.`, `Disconnect: ${r.disc}.`];
    if (r.check) parts.push(`${STATE_WORDS[r.check.state]}: ${r.check.name}. ${r.check.detail}`);
    if (r.notChecked) parts.push(`Not checked: ${r.notChecked}`);
    return parts.join(" ");
  },

  textFloor: true,
  build(stage) {
    if (stage.thumb) return thumbPicture(stage.root, (f) => this.headline(f));
    const tall = stage.layout === "tall";
    const L = tall ? TALL : WIDE;
    const F = L.font;
    const root = stage.root;
    const layer = {
      wall: group(root, { class: "ev-wall" }),
      run: group(root, { class: "ev-run" }),
      parts: group(root, { class: "ev-parts" }),
      scale: group(root, { class: "ev-scale" }),
      words: group(root, { class: "ev-words" }),
    };
    const T = (parent, text, o) => label(parent, text, o);
    const put = (node, text, max) => { if (node) setLabel(node, text, max); };
    const st = (o) => ({ style: o });
    const p = {};
    const { panel, charger, disc } = L;
    const y = L.runY;
    const uid = Math.random().toString(36).slice(2, 8);

    // ----- the wall and floor -----
    layer.wall.append(svg("rect", { x: 0, y: L.wallTop, width: L.w, height: L.floor - L.wallTop, ...st({ fill: "var(--paper)" }) }));
    layer.wall.append(svg("rect", { x: 0, y: L.floor - 10, width: L.w, height: 10, ...st({ fill: "#dfe6ee", stroke: "#b8c5d4", "stroke-width": 1 }) }));
    layer.wall.append(svg("rect", { x: 0, y: L.floor, width: L.w, height: 16, ...st({ fill: "#d3dbe5" }) }));
    layer.wall.append(svg("rect", { x: 0, y: L.floor, width: L.w, height: 16, fill: "url(#hatch-off)" }));
    layer.wall.append(svg("line", { x1: 0, y1: L.floor, x2: L.w, y2: L.floor, ...st({ stroke: "var(--ink-2)", "stroke-width": 2 }) }));

    // ----- the panel, its breakers, and the charger's breaker lit with its lug -----
    equipment.panelboard(layer.parts, { x: panel.x, y: panel.y, w: panel.w, h: panel.h, name: "Panel", nameSize: F.eq });
    const bw = (panel.w - 14 - 28) / 2;
    const busTop = panel.y + 12 + 27 + 8 + 14;
    const ev = { x: panel.x + panel.w - 14 - bw, y: busTop + 6 + L.evRow * 13, w: bw, h: 22 };
    let evRun = ev.y + ev.h / 2;
    const busBottom = panel.y + panel.h - 18;
    p.buses = group(layer.parts);
    p.brk = group(layer.parts, { "data-keep-clear": "the charger's breaker" });
    // The panel's buses as the volts input says: a 208 V (or 277 or 480 V) charger comes off a three-phase
    // wye panel, three buses A, B and C; a 240 or 120 V charger off a single-phase panel, two buses A and B.
    // The charger's breaker takes one space per hot, each pole on its own bus with its own stab, and a
    // multi-pole breaker's handles are tied across its spaces.
    let poleKey = "";
    function drawBreaker(hots, inputs) {
      const c = inputs.charger || {};
      const volts = Number(c.volts), three = Number(c.phase) === 3 || [208, 277, 480].includes(volts);
      const buses = three ? ["a", "b", "c"] : ["a", "b"];
      const sys = three ? (volts >= 277 ? "480" : "208") : "240";
      const key = `${sys}|${buses.join()}|${hots.join()}`;
      if (key === poleKey) return;
      poleKey = key;
      clear(p.buses); clear(p.brk);
      p.buses.setAttribute("class", `sys-${sys}`);
      const cx = panel.x + panel.w / 2, n = buses.length, step = n > 2 ? 4 : 6;
      p.buses.append(svg("rect", { x: cx - 6, y: busTop - 1, width: 12, height: busBottom - busTop + 2, class: "eq-deadfront", ...st({ stroke: "none" }) }));
      const bx = Object.fromEntries(buses.map((b, i) => [b, cx + (i - (n - 1) / 2) * step]));
      for (const b of buses) p.buses.append(svg("line", { x1: bx[b], y1: busTop, x2: bx[b], y2: busBottom, class: `wire w-${b}`, ...st({ "stroke-width": 3.2 }) }));
      ev.h = hots.length * 13 - 4;
      evRun = ev.y + ev.h / 2;
      const poleY = (i) => ev.y + 4.5 + i * 13;
      hots.forEach((h, i) => {
        const sy = poleY(i);
        p.buses.append(svg("line", { x1: bx[h], y1: sy, x2: ev.x, y2: sy, ...st({ stroke: "var(--sheet)", "stroke-width": 5.5 }) }));
        p.buses.append(svg("line", { x1: bx[h], y1: sy, x2: ev.x, y2: sy, class: `wire w-${h}`, ...st({ "stroke-width": 2.6 }) }));
        p.buses.append(svg("circle", { cx: bx[h], cy: sy, r: 2.6, ...st({ fill: "var(--ink)" }) }));
      });
      // One body across its spaces, a handle and a lug in each space, the handles tied together.
      p.brk.append(svg("rect", { x: ev.x, y: ev.y, width: ev.w, height: ev.h, class: "eq-device eq-device-on" }));
      const hx = ev.x + ev.w * 0.3, hw = ev.w * 0.3;
      hots.forEach((_, i) => {
        if (i) p.brk.append(svg("line", { x1: ev.x, y1: poleY(i) - 6.5, x2: ev.x + ev.w, y2: poleY(i) - 6.5, ...st({ stroke: "var(--ink)", "stroke-width": 1 }) }));
        p.brk.append(svg("rect", { x: hx, y: poleY(i) - 3, width: hw, height: 6, class: "eq-handle" }));
        p.brk.append(svg("rect", { x: ev.x + ev.w - 7, y: poleY(i) - 3, width: 9, height: 6, class: "eq-lugs" }));
      });
      if (hots.length > 1) {
        p.brk.append(svg("rect", { x: hx + hw / 2 - 2.5, y: poleY(0) - 1, width: 5, height: poleY(hots.length - 1) - poleY(0) + 2, rx: 1.5, ...st({ fill: "var(--ink)" }) }));
      }
    }

    // ----- the charger: a wall unit with its face, status light, holster and cable -----
    p.charger = group(layer.parts, { "data-keep-clear": "the charger" });
    const C = charger;
    p.charger.append(svg("rect", { x: C.x, y: C.y, width: C.w, height: C.h, rx: C.w * 0.14, ...st({ fill: "var(--ink)" }) }));
    p.charger.append(svg("rect", { x: C.x + C.w * 0.1, y: C.y + C.h * 0.08, width: C.w * 0.8, height: C.h * 0.84, rx: C.w * 0.1, ...st({ fill: "var(--night-2)" }) }));
    p.charger.append(svg("rect", { x: C.x + C.w * 0.3, y: C.y + C.h * 0.18, width: C.w * 0.4, height: C.h * 0.05, rx: 3, ...st({ fill: "var(--amber)" }) }));
    p.charger.append(svg("circle", { cx: C.x + C.w / 2, cy: C.y + C.h * 0.55, r: C.w * 0.2, ...st({ fill: "none", stroke: "var(--night-ink-2)", "stroke-width": 2 }) }));
    p.charger.append(svg("text", { x: C.x + C.w / 2, y: C.y + C.h * 0.55 + 6, class: "t", "text-anchor": "middle", "font-size": Math.max(F.eq - 1, C.w * 0.16), "font-weight": 700, ...st({ fill: "var(--night-ink)" }), text: "EV" }));
    const hol = { x: C.x + C.w - 2, y: C.y + C.h * 0.5, w: C.w * 0.16, h: C.h * 0.34 };
    p.charger.append(svg("rect", { x: hol.x, y: hol.y, width: hol.w, height: hol.h, rx: 4, ...st({ fill: "var(--ink-2)", stroke: "var(--ink)", "stroke-width": 1.2 }) }));

    // ----- the receptacle and its plug cord, when the charger plugs in -----
    const rc = L.recep;
    p.recep = group(layer.parts, { "data-keep-clear": "the receptacle" });
    p.recep.append(svg("rect", { x: rc.x, y: y - rc.s / 2, width: rc.s, height: rc.s, rx: 3, class: "eq-body" }));
    p.recep.append(svg("circle", { cx: rc.x + rc.s / 2, cy: y, r: rc.s * 0.3, ...st({ fill: "var(--ink)" }) }));
    p.plugCord = svg("path", { d: `M${rc.x + rc.s / 2},${y + rc.s * 0.25} C${rc.x + rc.s / 2},${C.y + C.h + 30} ${C.x + C.w * 0.3},${C.y + C.h + 30} ${C.x + C.w * 0.3},${C.y + C.h}`,
      ...st({ stroke: "var(--ink)", "stroke-width": 4, fill: "none", "stroke-linecap": "round" }) });
    layer.parts.append(p.plugCord);

    // ----- the car: body tone, glass, wheel, and the charge port lit -----
    const car = L.car;
    const carG = group(layer.wall, { transform: `translate(${car.nose} ${L.floor}) scale(${car.k})` });
    const crop = (car.crop - car.nose) / car.k;
    const cp = svg("clipPath", { id: `ev-car-${uid}` });
    cp.append(svg("rect", { x: -20, y: -260, width: crop + 20, height: 280 }));
    carG.append(cp);
    const body = group(carG, { "clip-path": `url(#ev-car-${uid})` });
    body.append(svg("path", { d: `${CAR.body} Z`, ...st({ fill: "color-mix(in srgb, var(--alum) 55%, var(--sheet))", stroke: "var(--ink-2)", "stroke-width": 1.8 }) }));
    body.append(svg("path", { d: CAR.glass, ...st({ fill: "color-mix(in srgb, var(--ink-2) 55%, var(--sheet))", stroke: "var(--ink-2)", "stroke-width": 1.2 }) }));
    body.append(svg("path", { d: "M6,-62 L40,-66", ...st({ stroke: "var(--ink-2)", "stroke-width": 1.4 }) }));
    body.append(svg("circle", { cx: CAR.wheel.x, cy: CAR.wheel.y, r: CAR.wheel.r, ...st({ fill: "var(--ink)" }), "data-keep-clear": "the car's wheel" }));
    body.append(svg("circle", { cx: CAR.wheel.x, cy: CAR.wheel.y, r: CAR.wheel.r * 0.55, ...st({ fill: "var(--alum)", stroke: "var(--ink-2)" }) }));
    body.append(svg("circle", { cx: CAR.wheel.x, cy: CAR.wheel.y, r: CAR.wheel.r * 0.14, ...st({ fill: "var(--ink-2)" }) }));
    body.append(svg("circle", { cx: CAR.port.x, cy: CAR.port.y, r: 15, ...st({ fill: "var(--amber)" }), opacity: 0.35 }));
    body.append(svg("circle", { cx: CAR.port.x, cy: CAR.port.y, r: 7.5, ...st({ fill: "var(--amber)", stroke: "var(--ink)", "stroke-width": 1.2 }) }));
    const bodyClip = svg("clipPath", { id: `ev-car-body-${uid}` });
    bodyClip.append(svg("path", { d: `${CAR.body} Z` }));
    carG.append(bodyClip);
    const zig = [];
    for (let i = 0; i <= 13; i++) zig.push(`${crop - 8 + (i % 2 ? 6 : -6)},${-218 + i * 18}`);
    carG.append(svg("polyline", { points: zig.join(" "), "clip-path": `url(#ev-car-body-${uid})`, ...st({ fill: "none", stroke: "var(--ink-2)", "stroke-width": 1.6 }) }));
    const port = [car.nose + CAR.port.x * car.k, L.floor + CAR.port.y * car.k];
    const hx = hol.x + hol.w / 2, hy = hol.y + hol.h;
    layer.parts.append(svg("path", { d: `M${hx},${hy} C${hx + 4},${L.floor + 2} ${port[0] - 40},${L.floor - 4} ${port[0] - 3},${port[1] + 6}`,
      ...st({ stroke: "var(--ink)", "stroke-width": 5, fill: "none", "stroke-linecap": "round" }) }));

    // ----- the run: wires from the lug through the panel's side, in conduit, broken where its length would be -----
    p.wiresG = group(layer.run);
    p.conduitG = group(layer.run);
    p.discG = group(layer.parts, { "data-keep-clear": "the disconnect" });
    p.breakG = group(layer.run);

    // ----- the breaker's tag, clear of the panel's other breakers -----
    p.brkTag = L.brkTag ? T(layer.words, "", { x: L.brkTag.x, y: L.brkTag.y, size: F.name, cls: "t-name", max: 110 }) : null;
    if (L.brkTag) {
      layer.words.prepend(svg("polyline", { points: `${ev.x + ev.w},${ev.y + 2} ${L.brkTag.x - 4},${L.brkTag.y - 5}`, class: "leader-line", fill: "none" }));
    }

    // ----- section A: the wires cut across at true relative size -----
    const SE = L.section;
    p.cut = group(layer.run);
    p.secG = group(layer.parts, { "data-keep-clear": "the wires cut across" });
    p.secLabels = group(layer.words);
    {
      p.secBox = svg("rect", { x: SE.x, y: SE.y, width: SE.w, height: SE.h, rx: 4, ...st({ fill: "var(--sheet)", stroke: "var(--ink-2)", "stroke-width": 1.2, "stroke-dasharray": "6 4" }) });
      layer.parts.prepend(p.secBox);
      T(layer.words, "Section A, true relative size", { x: SE.x + 12, y: SE.y + 24, size: F.note, cls: "t-name", max: SE.w - 24 });
      const cx = L.cutX, h = L.pipeD / 2 + 12;
      p.cut.append(svg("line", { x1: cx, y1: y - h, x2: cx, y2: y + h, ...st({ stroke: "var(--ink)", "stroke-width": 2 }) }));
      for (const [yy, dir] of [[y - h, 1], [y + h, 1]]) {
        p.cut.append(svg("path", { d: `M${cx},${yy} l${10 * dir},0 l-4,-4 m4,4 l-4,4`, ...st({ stroke: "var(--ink)", "stroke-width": 2, fill: "none" }) }));
      }
      T(layer.words, "A", { x: cx + 14, y: y - h + 5, size: F.note, cls: "t-name" });
      T(layer.words, "A", { x: cx + 14, y: y + h + 5, size: F.note, cls: "t-name" });
    }

    // ----- the two answers a reader acts on: GFCI and disconnect, yes or no -----
    const IT = L.items;
    const item = (row) => {
      const g = group(layer.words);
      const y0 = IT.rows[row];
      const box = svg("rect", { x: IT.x, y: y0, width: IT.box, height: 42, rx: 3, ...st({ "stroke-width": 1.6 }) });
      g.append(box);
      const word = [0, 1, 2].map(() => T(g, "", { x: IT.x + IT.box / 2, y: y0, size: F.box, anchor: "middle", cls: "t-name", max: IT.box - 10 }));
      const tx = IT.x + IT.box + 12;
      const title = T(g, "", { x: tx, y: y0 + 14, size: F.name, cls: "t-name", max: IT.max });
      // Haloed: the leader from the receptacle runs behind these notes on its way to the first item.
      const notes = [0, 1, 2].map((i) => T(g, "", { x: tx, y: y0 + 33 + i * F.noteGap, size: F.note, cls: "t-note dim-words", max: IT.max }));
      const lead = svg("polyline", { class: "leader-line", fill: "none" });
      if (IT.leaders && row === 0) layer.words.prepend(lead);
      return { g, box, word, title, notes, lead, y0, tx };
    };
    p.iGfci = item(0);
    p.iDisc = item(1);

    // ----- the circuit's answer, and the tool's flag when it raises one -----
    const A = L.answer;
    p.ansTitle = tall ? null : T(layer.words, "The circuit", { x: A.x, y: A.y, size: F.note, anchor: A.anchor, cls: "t-note" });
    p.ansBig = T(layer.words, "", { x: A.x, y: A.y + F.big + 4, size: F.big, anchor: A.anchor, cls: "t-big", max: A.max });
    p.ansBig2 = T(layer.words, "", { x: A.x, y: A.y + F.big + 16, size: F.big * 0.7, anchor: A.anchor, cls: "t-big", max: A.max });
    p.ansGnd = T(layer.words, "", { x: A.x, y: A.y + F.big + 10 + F.val, size: F.val, anchor: A.anchor, cls: "t-val", max: A.max });
    p.flag = group(layer.words);
    p.flagWord = T(p.flag, "", { x: 0, y: 0, size: F.flag, cls: "verdict-word", max: A.flagMax });
    // Haloed: the coil of the receptacle drawing can sit behind the flag's lines.
    p.flagLines = Array.from({ length: A.lines }, () => 0).map(() => label(p.flag, "", { x: 0, y: 0, size: F.note, cls: "t-note dim-words", max: A.flagMax }));
    p.flagShape = group(p.flag);

    // ----- the amp scale -----
    const S = L.scale;
    T(layer.scale, L.scaleTitle, { x: S.x0, y: S.title, size: F.name, cls: "t-name", max: S.x1 - S.x0 });
    p.axis = svg("line", { x1: S.x0, y1: S.bar + S.barH, x2: S.x1, y2: S.bar + S.barH, ...st({ stroke: "var(--ink-2)", "stroke-width": 1.2 }) });
    p.barPlate = svg("rect", { x: S.x0, y: S.bar, height: S.barH, width: 0, ...st({ fill: "var(--ink-2)" }) });
    p.barCont = svg("rect", { x: S.x0, y: S.bar, height: S.barH, width: 0, fill: "url(#hatch-hold)", ...st({ stroke: "var(--ink)", "stroke-width": 1 }) });
    p.barBrk = svg("rect", { x: S.x0, y: S.bar - 4, height: S.barH + 8, width: 0, ...st({ fill: "none", stroke: "var(--ink)", "stroke-width": 1.6, "stroke-dasharray": "5 3" }) });
    p.wireTick = svg("rect", { y: S.bar - 8, height: S.barH + 16, width: 6, x: S.x0, class: "eq-lugs" });
    const scaleG = group(layer.scale, { "data-keep-clear": "the amp scale" });
    scaleG.append(p.axis, p.barPlate, p.barCont, p.barBrk, p.wireTick);
    p.dim = dimension(layer.scale, { x1: S.x0, y1: S.dim, x2: S.x0 + 1, y2: S.dim, text: "", size: F.dim, cls: "dim-words" });
    p.k125 = T(layer.scale, "", { x: S.x0, y: S.dim - 7, size: F.dim, anchor: "end", cls: "dim-text dim-words" });
    p.upWire = T(layer.scale, "", { x: S.x0, y: S.up, size: F.val, anchor: "middle", cls: "t-val" });
    p.dnPlate = T(layer.scale, "", { x: S.x0, y: S.down, size: F.val, anchor: "middle", cls: "t-val" });
    p.dnBrk = T(layer.scale, "", { x: S.x0, y: S.down, size: F.val, anchor: "middle", cls: "t-name" });
    p.dnBrkWhy = T(layer.scale, "", { x: S.x0, y: S.down + F.note + 5, size: F.note, anchor: "middle", cls: "t-note" });
    p.dnBrkWhy2 = T(layer.scale, "", { x: S.x0, y: S.down + 2 * (F.note + 5), size: F.note, anchor: "middle", cls: "t-note" });
    p.upLead = svg("line", { class: "leader-line" });
    p.dnLeads = [svg("line", { class: "leader-line" }), svg("line", { class: "leader-line" })];
    layer.scale.prepend(p.upLead, ...p.dnLeads);

    let runKey = "";
    function drawRun(r, w, inputs) {
      const recep = r.receptacle;
      const end = recep ? rc.x : C.x;
      const x0 = panel.x + panel.w;
      const key = `${w.sys}|${w.wires.join()}|${end}|${r.discNeeded}`;
      drawBreaker(w.wires.filter((x) => x === "a" || x === "b" || x === "c"), inputs);
      if (key !== runKey) {
        runKey = key;
        clear(p.wiresG); clear(p.conduitG); clear(p.breakG); clear(p.discG);
        const pts = [[ev.x + ev.w, evRun], [x0 + 4, evRun], [x0 + 4, y], [end, y]].filter((q, i, a) => i === 0 || q[0] !== a[i - 1][0] || q[1] !== a[i - 1][1]);
        conductors(p.wiresG, pts, { sys: w.sys, wires: w.wires, gap: L.pipeD / (w.wires.length + 1), width: 2.6 });
        const segs = r.discNeeded ? [[[x0, y], [disc.x, y]], [[disc.x + disc.w, y], [end, y]]] : [[[x0, y], [end, y]]];
        for (const seg of segs) raceway.elevation(p.conduitG, { points: seg, d: L.pipeD, every: tall ? 60 : 80 });
        const bx = L.breakAt, hh = L.pipeD / 2 + 8;
        p.breakG.append(svg("rect", { x: bx - 6, y: y - hh, width: 12, height: 2 * hh, ...st({ fill: "var(--paper)" }) }));
        for (const dx of [-6, 6]) {
          p.breakG.append(svg("polyline", { points: `${bx + dx},${y - hh} ${bx + dx + 4},${y - 4} ${bx + dx - 4},${y + 4} ${bx + dx},${y + hh}`,
            ...st({ fill: "none", stroke: "var(--ink-2)", "stroke-width": 1.4 }) }));
        }
        // The disconnect: a lockable switch on the run when the tool says one is needed, a dashed place for it when not.
        const D = disc;
        if (r.discNeeded) {
          p.discG.append(svg("rect", { x: D.x, y: D.y, width: D.w, height: D.h, rx: 3, class: "eq-body" }));
          p.discG.append(svg("rect", { x: D.x + 6, y: D.y + 6, width: D.w - 12, height: D.h - 12, rx: 2, class: "eq-deadfront" }));
          p.discG.append(svg("rect", { x: D.x + D.w - 3, y: D.y + D.h * 0.3, width: 8, height: D.h * 0.42, rx: 2, class: "eq-handle" }));
          p.discG.append(svg("circle", { cx: D.x + D.w + 1, cy: D.y + D.h * 0.8, r: 4, ...st({ fill: "none", stroke: "var(--ink)", "stroke-width": 2 }) }));
          T(p.discG, "disconnect", { x: D.x + D.w / 2, y: D.y - 8, size: F.note, anchor: "middle", cls: "t-note" });
        }
      }
      p.recep.style.display = recep ? "" : "none";
      p.plugCord.style.display = recep ? "" : "none";
    }

    function drawSection(r, w) {
      clear(p.secG); clear(p.secLabels);
      const hot = sizeOf(r.wireSize), gnd = sizeOf(r.gnd), sets = setsOf(r.wireSize);
      // A size this sheet has no diameter for is named, not drawn at a guessed size.
      if (!THHN_IN[hot] || !THHN_IN[gnd]) {
        attr(p.secBox, { height: 76 });
        T(p.secLabels, `Not drawn: no diameter here for ${THHN_IN[hot] ? r.gnd : r.wireSize}`, { x: SE.x + 12, y: SE.y + 54, size: F.note, cls: "t-note", max: SE.w - 24 });
        return;
      }
      // One fixed scale per layout, so the wires grow and shrink with the knob, brought down only when the
      // biggest sizes would not fit the box; the hots side by side, the ground beside them, each with its own
      // label under it. Parallel sets: one set is drawn, and the label says so.
      const hots = w.wires.filter((name) => name !== "egc");
      const hotWords = [...twoWords(String(r.wireText).replace(/^\d+ sets of /, "")), ...(sets > 1 ? [`one of ${sets} sets shown`] : [])];
      const gndWords = ["ground", r.gnd];
      const lines = Math.max(hotWords.length, gndWords.length, 2);
      const half = (list) => Math.max(0, ...list.map((t) => textWidth(null, t, F.sec))) / 2;
      const dh = THHN_IN[hot], dg = THHN_IN[gnd];
      // The box stops short of the floor line, and each group's label stays inside the box.
      const H = SE.y < L.floor ? Math.min(SE.h, L.floor - 4 - SE.y) : SE.h;
      let k = Math.min(L.section.perIn, (H - 76 - (lines - 1) * (F.sec + 4)) / Math.max(dh, dg));
      const lay = (kk) => {
        const Rh = (dh * kk) / 2, Rg = (dg * kk) / 2;
        const span = hots.length * 2 * Rh + (hots.length - 1) * 6;
        const gap = Math.max(14, half(hotWords) - span / 2 + half(gndWords) - Rg + 18);
        const left = Math.max(0, half(hotWords) - span / 2), right = Math.max(0, half(gndWords) - Rg);
        return { Rh, Rg, span, gap, total: span + gap + 2 * Rg, left, right };
      };
      const room = SE.w - 16, need = (o) => o.left + o.total + o.right;
      for (let i = 0; i < 6 && need(lay(k)) > room; i++) k *= room / need(lay(k));
      const { Rh, Rg, span, gap, total, left, right } = lay(k);
      let x0 = SE.x + SE.w / 2 - total / 2;
      x0 = Math.max(x0, SE.x + 8 + left);
      x0 = Math.min(x0, SE.x + SE.w - 8 - right - total);
      const cy = SE.y + 34 + Math.max(Rh, Rg) + 6;
      const disc = (name, x, R, size, al) => {
        p.secG.append(svg("circle", { cx: x, cy, r: R, ...st({ fill: INSULATION[coloursOf(w.sys)][name], stroke: "var(--ink)", "stroke-width": 1.2 }) }));
        p.secG.append(svg("circle", { cx: x, cy, r: (BARE_IN[size] * k) / 2, ...st({ fill: al ? "var(--alum)" : "var(--copper)", stroke: "var(--ink)", "stroke-width": 0.8 }) }));
      };
      hots.forEach((name, i) => disc(name, x0 + Rh + i * (2 * Rh + 6), Rh, hot, isAl(r.wireSize)));
      const gx = x0 + span + gap + Rg;
      disc("egc", gx, Rg, gnd, isAl(r.gnd));
      const ly = cy + Math.max(Rh, Rg) + 22;
      // The box ends under its labels, so it is no taller than the wires it shows.
      attr(p.secBox, { height: Math.min(H, ly + (lines - 1) * (F.sec + 4) + 14 - SE.y) });
      for (const [list, at] of [[hotWords, x0 + span / 2], [gndWords, gx]]) {
        list.forEach((t, i) => T(p.secLabels, t, { x: at, y: ly + i * (F.sec + 4), size: F.sec, anchor: "middle", cls: i ? "t-note" : "t-val" }));
      }
    }

    function drawItems(r) {
      const gYes = /^required/i.test(r.gfci);
      const [g1, g2] = twoLines(r.gfci);
      const gMore = r.receptacle ? twoLines(r.gfciWork)[1] || g2 : g2;
      // Each box says what the tool said, no more: "not called for by 625.54", "needed, lockable open (625.43)".
      setItem(p.iGfci, gYes, "GFCI", g1, wrap(gMore, IT.wrap));
      const [d1, d2] = twoLines(r.disc);
      setItem(p.iDisc, r.discNeeded, "Disconnect", d1, wrap(d2, IT.wrap));
      if (!IT.leaders) return;
      // The GFCI's leader starts at its own title and runs right, clear of its notes, then down to where it applies.
      const gx = IT.x + IT.box + 12 + IT.max + 10;
      const gTarget = r.receptacle ? [rc.x + rc.s / 2, y - rc.s / 2] : [C.x + C.w * 0.3, C.y];
      const gy = p.iGfci.y0 + 9;
      const tEnd = p.iGfci.tx + textWidth(p.iGfci.title, "GFCI", F.name) + 6;
      attr(p.iGfci.lead, { points: [[tEnd, gy], [gx - 4, gy], [gx - 4, gTarget[1] - 16], gTarget].map((q) => q.join(",")).join(" ") });
    }
    function setItem(it, yes, title, boxWords, lines) {
      const words = String(boxWords || "");
      const said = wrapPx(words.charAt(0).toUpperCase() + words.slice(1), IT.box - 14, F.box).slice(0, it.word.length);
      const lh = F.box + 3, bh = Math.max(42, said.length * lh + 12);
      attr(it.box, { height: bh });
      it.word.forEach((node, i) => {
        attr(node, { y: it.y0 + bh / 2 + F.box * 0.36 + (i - (said.length - 1) / 2) * lh });
        setLabel(node, said[i] || "");
      });
      it.box.style.setProperty("fill", yes ? "var(--amber)" : "var(--sheet)");
      it.box.style.setProperty("stroke", yes ? "var(--ink)" : "var(--ink-2)");
      setLabel(it.title, title);
      it.notes.forEach((n, i) => setLabel(n, lines[i] || ""));
    }

    function drawAnswer(r) {
      // A big circuit's answer is too long for one line: the breaker, then the wire under it, a size smaller.
      const answer = String(r.ans.answer), cut = answer.indexOf(", ");
      p.ansBig.dataset.size = String(F.big);
      setLabel(p.ansBig, answer);
      const two = cut > 0 && p.ansBig.getAttribute("textLength") !== null, down = two ? 10 : 0;
      if (two) { p.ansBig.dataset.size = String(F.big * 0.7); setLabel(p.ansBig, answer.slice(0, cut + 1)); }
      attr(p.ansBig, { y: A.y + F.big + 4 - (two ? 12 : 0) });
      setLabel(p.ansBig2, two ? answer.slice(cut + 2) : "");
      attr(p.ansGnd, { y: A.y + F.big + 10 + F.val + down });
      setLabel(p.ansGnd, `ground ${r.gnd}`);
      put(p.brkTag, `${r.brkText} breaker`);
      const s = r.check ? r.check.state : "none";
      p.flag.style.display = r.check ? "" : "none";
      p.flag.setAttribute("class", `verdict st-${s}`);
      clear(p.flagShape);
      if (!r.check) {
        // Hidden words still count as words on the sheet: empty them, so no old case's figures linger.
        setLabel(p.flagWord, "");
        p.flagLines.forEach((node) => setLabel(node, ""));
        return;
      }
      const fy = A.y + F.big + 10 + F.val + 30 + down;
      const words = STATE_WORDS[s];
      if (A.anchor === "end") {
        attr(p.flagWord, { x: A.x, y: fy, "text-anchor": "end" });
        setLabel(p.flagWord, words, A.flagMax - 30);
        stateShape(p.flagShape, s, { x: A.x - textWidth(p.flagWord, words, F.flag) - 16, y: fy - 6, size: 20 });
      } else {
        stateShape(p.flagShape, s, { x: A.x + 10, y: fy - 6, size: 20 });
        attr(p.flagWord, { x: A.x + 28, y: fy, "text-anchor": "start" });
        setLabel(p.flagWord, words, A.flagMax - 30);
      }
      const said = [r.check.name, ...wrap(String(r.check.detail).replace(/^(MARGINAL|HOLD|FAIL|PASS)\.\s*/, ""), A.wrap)];
      p.flagLines.forEach((node, i) => {
        attr(node, { x: A.x, y: fy + (i + 1) * (F.note + 6), "text-anchor": A.anchor });
        setLabel(node, i < p.flagLines.length - 1 || said.length <= p.flagLines.length ? said[i] || "" : `${said[i]} …`);
      });
    }

    function drawScale(r, frame) {
      const top = Math.max(r.brk, r.cont, r.carries ? r.carries.amps : 0) * 1.08;
      const px = (a) => S.x0 + (a / top) * (S.x1 - S.x0);
      const xp = px(r.plate), xc = px(r.cont), xb = px(r.brk), xw = r.carries ? px(r.carries.amps) : xb;
      tween(p.barPlate, { width: Math.max(0, xp - S.x0) }, frame);
      tween(p.barCont, { x: xp, width: Math.max(0, xc - xp) }, frame);
      tween(p.barBrk, { width: Math.max(0, xb - S.x0) }, frame);
      tween(p.wireTick, { x: xw - 3 }, frame);
      // The 1.25 as a dimension from the plate's figure to the counted one; its words sit left of the counted
      // mark, over the plate's own bar, clear of the wire's mark.
      if (p.dim) {
        p.dim.update({ x1: xp, y1: S.dim, x2: xc, y2: S.dim, text: "" });
        attr(p.k125, { x: xc - 4 });
        setLabel(p.k125, `× 1.25 = ${r.contText} counted`);
      }
      if (p.upWire) {
        const text = r.carries ? `${r.carries.what} carries ${r.carries.text} at ${r.carries.col}` : r.wireText;
        // Parallel sets make this the longest line on the sheet: kept inside it.
        setLabel(p.upWire, text, L.w - 12);
        const wSize = Math.min(textWidth(p.upWire, text, F.val), L.w - 12) + 4;
        attr(p.upWire, { x: Math.min(L.w - 6 - wSize / 2, Math.max(S.x0 + wSize / 2, xw)), y: S.up });
        attr(p.upLead, { x1: xw, y1: S.bar - 8, x2: xw, y2: S.up + 5 });
      }
      const dn = [
        p.dnPlate ? { node: p.dnPlate, at: xp, text: `${r.plateText} on the plate`, lead: p.dnLeads[0] } : null,
        { node: p.dnBrk, at: xb, text: `${r.brkText} breaker`, lead: p.dnLeads[1] },
      ].filter(Boolean);
      for (const it of dn) { setLabel(it.node, it.text); it.size = textWidth(it.node, it.text, F.val) + 4; it.mark = it.at; }
      spread(dn, 14, S.x0, S.x1);
      for (const it of dn) {
        attr(it.node, { x: it.at, y: S.down });
        attr(it.lead, { x1: it.mark, y1: S.bar + S.barH + 4, x2: it.at, y2: S.down - F.val - 2 });
      }
      const at = dn[dn.length - 1].at;
      for (const [node, why] of [[p.dnBrkWhy, r.brkWork], [p.dnBrkWhy2, r.wireWhy]]) {
        if (!node) continue;
        setLabel(node, why, L.w - 12);
        const wpx = textWidth(node, why, F.note);
        attr(node, { x: Math.min(L.w - 6 - wpx / 2, Math.max(6 + wpx / 2, at)) });
      }
    }

    return function update(frame) {
      const r = read(frame.result);
      const w = wiresFor(frame.inputs);
      drawRun(r, w, frame.inputs);
      drawSection(r, w);
      drawItems(r);
      drawAnswer(r);
      drawScale(r, frame);
      root.dataset.state = r.state;
    };
  },
};

// ---------- the home page's thumbnail ----------
// One bold subject and the card's figure, on the kit's shared frame (kit/thumb.js), with no other words.
import * as T from "../kit/thumb.js";

function thumbPicture(root, headline) {
  const t = T.frame(root), d = T.draw(t.art);
  // One charger's circuit: its breaker in the panel, the wire to the charger on the wall, the car plugged in.
  d("rect", { x: 26, y: 18, width: 96, height: 174, rx: 3, style: T.ink(3, "#e3eaf3") });
  for (let k = 0; k < 5; k++) for (const x of [36, 80]) d("rect", { x, y: 30 + k * 30, width: 32, height: 18, rx: 2, style: T.ink(2, k === 1 && x === 80 ? "var(--amber)" : "#fff") });
  d("path", { d: "M112 69 L176 69 L176 40 L246 40", style: { fill: "none", stroke: "var(--ink)", "stroke-width": 8, "stroke-linejoin": "round" } });
  d("rect", { x: 230, y: 30, width: 56, height: 86, rx: 6, style: T.ink(3, "#d5dee9") });
  d("rect", { x: 242, y: 44, width: 32, height: 20, rx: 2, style: T.ink(2, "#cfe3ff") });
  d("path", { d: "M286 96 C320 96 330 150 356 150", style: { fill: "none", stroke: "var(--ink)", "stroke-width": 6, "stroke-linecap": "round" } });
  d("path", { d: "M340 190 L340 150 Q344 132 364 128 L390 106 L438 106 L456 128 Q462 132 462 150 L462 190 Z", style: T.ink(3, "#c9d3df") });
  d("path", { d: "M380 126 L396 112 L434 112 L448 126 Z", style: T.ink(2, "#9fb4cc") });
  for (const x of [366, 438]) d("circle", { cx: x, cy: 186, r: 12, style: T.ink(3, "var(--ink-2)") });
  return (f) => t.figure(`${T.numberIn(T.pick(f.result, "answer.breaker"))} A`, headline(f).state);
}
