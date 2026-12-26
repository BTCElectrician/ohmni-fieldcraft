// Card 02, conduit fill. What a person should SEE: the end of the pipe to scale with every wire in it, ground
// included, the wires settling in as they are added or upsized, and beside it the wires' total area poured
// into one disc against the disc the code allows. The decision: does this pipe take these wires, and if not,
// what size does (the calculator's own smallest pipe), or how many fewer wires would.
//
// Every diameter, area, percent and limit is read from the conduit-fill tool's result; where each wire sits
// in the bore is the tool's own packing picture, which it says is a picture and not a pulling test. Wire
// colours are only how a crew might tape a feeder; the calculator counts wires, it does not phase them.

import { article, svg, group, clear, pick, maybe, numberIn, label, dimension, stateShape, STATE_WORDS, reducedMotion } from "../kit/stage.js";

const SIZES = ["1/2", "3/4", "1", "1-1/4", "1-1/2", "2", "2-1/2", "3", "3-1/2", "4", "5", "6"];
const PIPES = ["EMT", "IMC", "RMC", "PVC 40", "PVC 80"];
const GROUND_WORDS = "The ground is the size you set; it is sized from the breaker, not here.";
const WIRES = ["14", "12", "10", "8", "6", "4", "3", "2", "1", "1/0", "2/0", "3/0", "4/0", "250", "300", "350", "400", "500", "600", "750"];

// ---------- reading the tool's answer ----------

// How many of the same feeder wire fit, from the sweep's real runs only: each point is a run of the tool at
// that count, read for its own "fits", fill and limit. Nothing between runs is guessed; until the sweep is in,
// there is no line.
const ORD = ["", "1st", "2nd", "3rd"];
const ordinal = (n) => ORD[n] || `${n}th`;
function roomFor(sweep, count) {
  if (!sweep || !sweep.done || !Number.isFinite(count)) return null;
  const runs = new Map();
  for (const p of sweep.points || []) {
    if (!p.result || !p.result.ok) continue;
    const a = p.result.answer || {};
    runs.set(Number(p.x), { fits: String(a.fits) === "yes", fill: String(a.fill), limit: String(a.limit), state: p.state });
  }
  const here = runs.get(count);
  if (!here) return null;
  const xs = [...runs.keys()].sort((a, b) => a - b);
  const top = xs[xs.length - 1];
  if (here.fits) {
    let k = count;
    while (runs.has(k + 1) && runs.get(k + 1).fits) k += 1;
    const next = runs.get(k + 1);
    return { more: k - count, most: k, at: runs.get(k), next: next ? { n: k + 1, ...next } : null, top };
  }
  const below = xs.filter((x) => x < count && runs.get(x).fits);
  const most = below.length ? below[below.length - 1] : null;
  return { more: null, most, at: most === null ? null : runs.get(most), next: null, top, from: xs[0] };
}

const stepOf = (result, start) => (maybe(result, ["steps"], []) || []).find((s) => String(s.label).startsWith(start)) || null;
const wiresWord = (n) => `${n} wire${Number(n) === 1 ? "" : "s"}`;
const firstWord = (text) => String(text).trim().split(/\s+/)[0];

function read(frame) {
  const { inputs, result } = frame;
  const answer = pick(result, "answer");
  const check = (result.checks || [])[0] || { state: "none", name: "", detail: "" };
  const bore = stepOf(result, "Inside area of");
  const m = {
    inputs, answer, check,
    state: check.state || "none",
    pipe: String(pick(answer, "pipe")),
    fill: String(pick(answer, "fill")),
    limit: String(pick(answer, "limit")),
    fits: String(maybe(answer, ["fits"], "")),
    smallest: maybe(answer, ["smallest pipe that works"], null),
    thin: maybe(answer, ["fill at the thin end"], null),
    count: maybe(answer, ["wire count"], null),
    did: bore ? numberIn(String(bore.substitution).split("inside")[1]) : null,
    pipeArea: bore ? firstWord(bore.result) : "",
    total: firstWord(pick(stepOf(result, "Total wire area") || {}, "result")),
    permitted: firstWord(pick(stepOf(result, "Permitted area at") || {}, "result")),
  };
  m.kind = m.pipe.replace(/^[\d\-/]+ inch /, "");
  // Note 7, when the tool used it: how many fit by area, and what it permits.
  const n7 = stepOf(result, "How many fit, every wire the same size");
  m.note7 = n7 && m.state === "pass" ? { cap: String(n7.substitution).split("=").pop().trim(), result: String(n7.result) } : null;
  // One row per line of wires the person gave, with the diameter and area the tool used for it.
  const used = new Set();
  m.rows = (inputs.conductors || []).map((row, i) => {
    const size = String(row.size);
    const steps = (result.steps || []).filter((s) => String(s.label).startsWith(`Diameter of one ${size} `) && !used.has(s.label));
    // A second line of the same wire (a ground the size of the feeder) has no step of its own: the first one's.
    const d = steps[0] || (result.steps || []).find((s) => String(s.label).startsWith(`Diameter of one ${size} `)) || null;
    if (d) used.add(d.label);
    const name = d ? String(d.label).replace("Diameter of one ", "") : `${size} ${row.insulation || ""}`.trim();
    const a = stepOf(result, `Area of one ${name}`);
    return { i, size, name, count: Number(row.count) || 0, od: d ? numberIn(d.result) : null, odText: d ? firstWord(d.result) : "", area: a ? firstWord(a.result) : "" };
  });
  // Where the tool's own picture put each wire: its centre and radius as fractions of the bore's radius.
  m.spots = [];
  for (const c of String(result.figure_svg || "").matchAll(/<circle cx="([\d.]+)" cy="([\d.]+)" r="([\d.]+)" fill="[^"]+" stroke="#16283c" stroke-width="1" opacity="0.9"\/>/g)) {
    m.spots.push({ u: (Number(c[1]) - 250) / 170, v: (Number(c[2]) - 300) / 170, rr: Number(c[3]) / 170 });
  }
  return m;
}

// The tool's picture lists wires biggest first; give each spot to the row whose diameter it is.
function placeWires(m) {
  const left = m.rows.map((r) => r.count);
  const out = [];
  const seen = m.rows.map(() => 0);
  for (const s of m.spots) {
    let best = -1, err = Infinity;
    m.rows.forEach((r, i) => {
      if (!left[i] || !r.od || !m.did) return;
      const e = Math.abs(s.rr * m.did - r.od);
      if (e < err - 1e-9) { err = e; best = i; }
    });
    if (best < 0) continue;
    left[best] -= 1;
    out.push({ key: `${best}:${seen[best]}`, row: best, n: seen[best]++, u: s.u, v: s.v, rr: s.rr, inside: true });
  }
  // Wires the picture could not place are counted, not drawn: there is no true-scale place for them.
  m.rows.forEach((r, i) => { if (left[i] > 0) out.push({ key: `${i}:left`, row: i, missing: left[i], inside: false }); });
  return out;
}

// Wire colours: the first line taped A, B, C, neutral as on a 208Y/120 V feeder, the second line (the ground
// knob's) a green ground, any further line plain grey: the calculator does not say what those wires are.
const PHASE = ["var(--p208-a)", "var(--p208-b)", "var(--p208-c)", "var(--p208-n)"];
const OTHER = "color-mix(in srgb, var(--ink-2) 35%, #fff)";
const rowColours = (row) => (row === 0 ? PHASE : row === 1 ? ["var(--egc)"] : [OTHER]);
const colourOf = (w) => { const c = rowColours(w.row); return c[w.n % c.length]; };
// Strands in the copper, as standard class B stranding is laid: 7 to 2 AWG, 19 to 4/0, 37 above. A picture.
const strandsOf = (size) => {
  const i = WIRES.indexOf(String(size));
  return i < 0 ? 7 : i <= WIRES.indexOf("2") ? 7 : i <= WIRES.indexOf("4/0") ? 19 : 37;
};

function wrapWords(text, per) {
  const lines = [];
  let line = "";
  for (const w of String(text).split(/\s+/)) {
    if ((line + " " + w).trim().length > per && line) { lines.push(line); line = w; } else line = `${line} ${w}`.trim();
  }
  if (line) lines.push(line);
  return lines;
}

const WIDE = {
  w: 1000, h: 640,
  pipe: { cx: 270, cy: 318, r: 206, wall: 16 },
  panel: { x: 560, y: 34, w: 424 },
  font: { name: 19, note: 14, val: 15.5, big: 64, mid: 22 },
};
const TALL = {
  // Sized for a 390 px phone, where the sheet is drawn at about 0.7: no word under 11 px, figures 13 px.
  w: 480, h: 1320,
  pipe: { cx: 240, cy: 262, r: 180, wall: 14 },
  panel: { x: 22, y: 540, w: 436 },
  font: { name: 19, note: 16.5, val: 18.5, big: 58, mid: 22 },
};

export default {
  tool: "conduit-fill",
  question: "Will these wires go in this pipe, and what size pipe if not?",
  size: [WIDE.w, WIDE.h],
  tall: [TALL.w, TALL.h],
  scale: "The end of the pipe is to scale: each wire's outside diameter against the bore.",
  thumbView: T.THUMB.view,
  // The walk-through's picture (kit/guide.js): the end of the pipe and its wires, none of the sheet's notes.
  plainView: [25, 40, 430, 440],
  knobs: [
    { path: "conductors.0.size", label: "Feeder wire size", short: "Wire", unit: "AWG or kcmil", options: WIRES },
    { path: "conductors.0.count", label: "Feeder wires", short: "Count", unit: "wires", min: 1, max: 12, step: 1 },
    { path: "conductors.0.insulation", label: "Feeder insulation", short: "Insulation", unit: "", options: ["THHN", "XHHW"] },
    { path: "conductors.1.size", label: "Ground size", short: "Ground", unit: "AWG or kcmil", options: WIRES },
    { path: "trade_size", label: "Pipe size", short: "Pipe", unit: "in", options: SIZES },
    { path: "conduit_type", label: "Pipe type", short: "Type", unit: "", options: PIPES },
  ],
  sweep: {
    path: "conductors.0.count", label: "Number of feeder wires", unit: "wires", unitOne: "wire", min: 1, max: 12, step: 1,
    y: (frame) => numberIn(pick(frame.result, "answer.fill")),
    yLabel: "Fill", yUnit: "%",
    limit: (frame) => numberIn(pick(frame.result, "answer.limit")),
    limitLabel: "Fill limit",
  },

  headline(frame) {
    const m = read(frame);
    const detail = String(m.check.detail || "").replace(/^MARGINAL:\s*/, "");
    return {
      value: m.fill, unit: "full",
      says: `${m.pipe} with ${wiresWord(m.count)}, grounds counted, against ${article(m.limit)} limit. ${detail}`.replace(/\s+/g, " ").trim(),
      state: m.state,
    };
  },

  caption(frame) {
    const m = read(frame);
    return `Looking into the end of the pipe. Wire outside diameters are to scale with the ${m.did}″ bore; the copper inside, ` +
      "the colours and where each wire lies are a picture. The disc on the right is all the wire area poured together, " +
      "against the area the code allows. Pulling and jamming are not checked here.";
  },

  describe(frame) {
    const m = read(frame);
    const rows = m.rows.map((r) => `${r.count} × ${r.name}, ${r.odText} in across, ${r.area} sq in each`).join("; ");
    const parts = [
      `${m.pipe}, ${m.did} in inside, ${m.pipeArea} sq in.`, `In it: ${rows}.`,
      `Total wire ${m.total} sq in; allowed ${m.permitted} sq in at ${m.limit} for ${wiresWord(m.count)}. Fill ${m.fill}.`,
      `${STATE_WORDS[m.state] || m.state}: ${m.check.detail}`,
    ];
    if (m.rows.length > 1) parts.push(GROUND_WORDS);
    if (m.smallest) parts.push(`Smallest pipe that works: ${m.smallest}.`);
    if (m.thin) parts.push(`At the thin end: ${m.thin}.`);
    return parts.join(" ");
  },

  build(stage) {
    if (stage.thumb) return thumbPicture(stage.root, (f) => this.headline(f));
    const tall = stage.layout === "tall";
    const L = tall ? TALL : WIDE;
    const F = L.font;
    // The wide sheet's small print is a little under the note size; on the phone nothing goes under it.
    const small = (d) => (tall ? F.note : F.note - d);
    // On the phone a long line wraps instead of shrinking.
    const wrapTall = (words, n) => (tall ? wrapWords(words, n) : [words]);
    const P = L.pipe;
    const thumb = stage.thumb;
    const plain = Boolean(stage.plain);
    const root = stage.root;
    const layer = {
      pipe: group(root, { class: "cf-pipe" }),
      wires: group(root, { class: "cf-wires" }),
      notes: group(root, { class: "cf-notes" }),
      panel: group(root, { class: "cf-panel" }),
      room: group(root, { class: "cf-room" }),
    };
    const live = new Map();     // key -> { g, u, v, look }
    let raf = 0;
    let drawn = false;      // the first picture of a drawing is placed; only later changes move

    const toXY = (u, v) => [P.cx + u * P.r, P.cy + v * P.r];

    // The pipe's end. The wall is a picture (the tool gives the bore, not the wall); PVC is drawn grey.
    function drawPipe(m) {
      clear(layer.pipe);
      const plastic = /PVC/.test(m.kind);
      const wallFill = plastic ? "color-mix(in srgb, var(--alum) 55%, #fff)" : "color-mix(in srgb, var(--alum) 80%, var(--ink))";
      const wall = P.wall * (/80|RMC/.test(m.kind) ? 1.35 : /IMC/.test(m.kind) ? 1.15 : 1);
      layer.pipe.append(svg("circle", { cx: P.cx, cy: P.cy, r: P.r + wall, style: { fill: wallFill, stroke: "var(--ink)", "stroke-width": 1.6 } }));
      if (!plastic) layer.pipe.append(svg("circle", { cx: P.cx, cy: P.cy, r: P.r + wall * 0.55, style: { fill: "none", stroke: "color-mix(in srgb, var(--alum) 40%, #fff)", "stroke-width": wall * 0.3, opacity: 0.7 } }));
      layer.pipe.append(svg("circle", { cx: P.cx, cy: P.cy, r: P.r, style: { fill: "color-mix(in srgb, var(--sheet) 55%, #fff)", stroke: "var(--ink)", "stroke-width": 1.6 } }));
      if (!thumb && !plain) label(layer.pipe, `Looking into ${m.pipe}`, { x: P.cx, y: tall ? 26 : 30, size: F.name, anchor: "middle", cls: "t-name", max: tall ? 440 : 500 });
      return wall;
    }

    function wireNode(w, m) {
      const r = w.rr * P.r;
      const g = group(layer.wires, { class: "cf-wire", transform: `translate(${toXY(w.u, w.v).map((n) => n.toFixed(2)).join(" ")})` });
      g.append(svg("circle", { cx: 0, cy: 0, r, style: { fill: colourOf(w), stroke: "var(--ink)", "stroke-width": 1.1 } }));
      // A light rim on the insulation, so black and white wires both read as round.
      g.append(svg("circle", { cx: -r * 0.12, cy: -r * 0.12, r: r * 0.86, style: { fill: "none", stroke: "#fff", "stroke-width": Math.max(0.6, r * 0.06), opacity: 0.22 } }));
      const core = r * 0.74;
      g.append(svg("circle", { cx: 0, cy: 0, r: core, style: { fill: "color-mix(in srgb, var(--copper) 82%, var(--ink))" } }));
      const n = strandsOf(m.rows[w.row].size);
      if (!thumb && core > 7) {
        const rings = n === 7 ? 1 : n === 19 ? 2 : 3;
        const s = core / (2 * rings + 1);
        const strand = (x, y) => g.append(svg("circle", { cx: x, cy: y, r: s * 0.94, style: { fill: "var(--copper)", stroke: "color-mix(in srgb, var(--copper) 55%, var(--ink))", "stroke-width": 0.5 } }));
        strand(0, 0);
        for (let k = 1; k <= rings; k++) {
          for (let j = 0; j < 6 * k; j++) {
            const a = (j / (6 * k)) * Math.PI * 2;
            strand(Math.cos(a) * 2 * k * s, Math.sin(a) * 2 * k * s);
          }
        }
      }
      // The size, printed on the copper of each wire big enough to carry it.
      if (!thumb && r >= (tall ? 20 : 13)) {
        const t = label(g, m.rows[w.row].size, { x: 0, y: r * 0.16, size: Math.max(plain ? 22 : tall ? 16 : 10, Math.min(plain ? 26 : 20, r * 0.42)), anchor: "middle", cls: "t-val" });
        if (t.style) {
          t.style.setProperty("fill", "#fff");
          t.style.setProperty("paint-order", "stroke");
          t.style.setProperty("stroke", "color-mix(in srgb, var(--copper) 45%, var(--ink))");
          t.style.setProperty("stroke-width", "3px");
        }
      }
      if (!w.inside) g.setAttribute("opacity", "0.6");
      return g;
    }

    // Wires move from where they were to where the tool's picture puts them now; new ones drop in from above.
    function drawWires(m, frame) {
      const want = placeWires(m).filter((w) => w.inside);
      const keep = new Set(want.map((w) => w.key));
      for (const [k, item] of live) if (!keep.has(k)) { item.g.remove(); live.delete(k); }
      const moves = [];
      for (const w of want) {
        const look = `${m.rows[w.row].size}|${m.rows[w.row].name}|${w.rr.toFixed(4)}|${w.inside}|${colourOf(w)}`;
        let item = live.get(w.key);
        const from = item ? { u: item.u, v: item.v } : { u: w.u, v: -1.45 - w.rr - (w.n % 3) * 0.12 };
        if (!item || item.look !== look) {
          if (item) item.g.remove();
          item = { g: wireNode(w, m), u: from.u, v: from.v, look };
          live.set(w.key, item);
        }
        moves.push({ item, from, to: { u: w.u, v: w.v } });
      }
      const set = (item, u, v) => { item.u = u; item.v = v; item.g.setAttribute("transform", `translate(${toXY(u, v).map((n) => n.toFixed(2)).join(" ")})`); };
      const still = !drawn || thumb || frame.moving || reducedMotion() || !globalThis.requestAnimationFrame;
      drawn = true;
      if (globalThis.cancelAnimationFrame && raf) cancelAnimationFrame(raf);
      raf = 0;
      if (still || moves.every((mv) => Math.hypot(mv.from.u - mv.to.u, mv.from.v - mv.to.v) < 1e-4)) {
        for (const mv of moves) set(mv.item, mv.to.u, mv.to.v);
        return;
      }
      const t0 = performance.now();
      const tick = (t) => {
        const k = Math.min(1, (t - t0) / 520);
        const e = 1 - (1 - k) ** 3;
        for (const mv of moves) set(mv.item, mv.from.u + (mv.to.u - mv.from.u) * e, mv.from.v + (mv.to.v - mv.from.v) * e);
        raf = k < 1 ? requestAnimationFrame(tick) : 0;
      };
      for (const mv of moves) set(mv.item, mv.from.u, mv.from.v);
      raf = requestAnimationFrame(tick);
      // A page in a hidden tab gets no animation frames: the wires still end where they belong.
      const mine = raf;
      setTimeout(() => { if (raf === mine) for (const mv of moves) set(mv.item, mv.to.u, mv.to.v); }, 900);
    }

    // Dimension across the bore and a one-inch scale bar under it.
    function drawNotes(m, wall) {
      clear(layer.notes);
      if (thumb) return;
      const y = P.cy + P.r + wall + (tall ? 24 : 28);
      if (!plain) dimension(layer.notes, { x1: P.cx - P.r, y1: y, x2: P.cx + P.r, y2: y, text: `${m.did}″ inside`, size: F.val, side: 1 });
      if (m.did && !plain) {
        const inch = (2 * P.r) / m.did;
        const by = y + (tall ? 36 : 38);
        const bx = P.cx - Math.min(inch, 2 * P.r) / 2 - 60;
        if (inch <= 2 * P.r) {
          layer.notes.append(svg("path", { d: `M${bx},${by - 5} l0,10 M${bx},${by} l${inch},0 M${bx + inch},${by - 5} l0,10`, style: { stroke: "var(--ink)", "stroke-width": 2, fill: "none" } }));
          label(layer.notes, "1 inch, same scale", { x: bx + inch + 10, y: by + 5, size: small(1), cls: "t-note" });
        }
      }
      const missing = placeWires(m).filter((w) => !w.inside);
      if (missing.length) {
        const words = missing.map((w) => `${w.missing} × ${m.rows[w.row].name}`).join(" and ");
        // The phone says it shorter, as one count, so it stays readable.
        const n = missing.reduce((t, w) => t + Number(w.missing || 0), 0);
        const said = tall ? `${n} not drawn: no room left in the picture` : `${words} more would not go in the drawing`;
        label(layer.notes, said, { x: P.cx, y: P.cy - P.r - P.wall - (tall ? 12 : 16), size: plain ? 22 : tall ? F.note : F.val, anchor: "middle", cls: tall ? "t-note" : "t-val", max: 2 * P.r + 40 });
      }
    }

    // The panel: how full, the limit as an area, what is in the pipe, what size works.
    function drawPanel(m) {
      clear(layer.panel);
      if (thumb || plain) return 0;
      const g = layer.panel;
      const Q = L.panel;
      let y = Q.y;
      const x = Q.x;
      label(g, "How full", { x, y: y + 4, size: F.name, cls: "t-name" });
      y += F.big + 4;
      label(g, m.fill, { x, y, size: F.big, cls: "t-big", max: Q.w * 0.56 });
      const sx = x + Q.w * 0.6;
      const sy = y - F.big * 0.42 - (tall ? 6 : 0);  // on the phone, clear of the words under it
      stateShape(g, m.state, { x: sx + 11, y: sy, size: 22 });
      label(g, STATE_WORDS[m.state] || m.state, { x: sx + 28, y: sy + 7, size: F.mid, cls: "t-name", max: Q.w * 0.4 - 28 });
      label(g, m.state === "pass" ? "it fits" : m.fits === "no" ? "too full" : m.fits, { x: sx, y: y - 2, size: F.note, cls: "t-note", max: Q.w * 0.4 });
      y += 26;
      label(g, `Limit ${m.limit} for ${wiresWord(m.count)}, grounds counted`, { x, y, size: F.val, cls: "t-val", max: Q.w });

      // The limit as an area: three discs drawn to one scale. The pipe, what the code allows, all the wire.
      const pipeA = Number(m.pipeArea), allowA = Number(m.permitted), wireA = Number(m.total);
      const gaugeR = tall ? 72 : 78;
      const gx = x + gaugeR + 2, gy = y + 24 + gaugeR;
      if (pipeA > 0) {
        const rOf = (a) => gaugeR * Math.min(1.22, Math.sqrt(Math.max(0, a) / pipeA));
        // Coloured by the tool's verdict, not by which disc is bigger: under Note 7 a pass can carry more wire
        // area than the ring.
        const over = m.state === "fail";
        const wireFill = over ? "color-mix(in srgb, var(--fail) 30%, #fff)" : "color-mix(in srgb, var(--copper) 45%, #fff)";
        const wireEdge = over ? "var(--fail)" : "color-mix(in srgb, var(--copper) 80%, var(--ink))";
        g.append(svg("circle", { cx: gx, cy: gy, r: gaugeR, style: { fill: "#fff", stroke: "var(--ink-2)", "stroke-width": 1.4 } }));
        g.append(svg("circle", { cx: gx, cy: gy, r: rOf(wireA), style: { fill: wireFill, stroke: wireEdge, "stroke-width": 1.6 } }));
        g.append(svg("circle", { cx: gx, cy: gy, r: rOf(allowA), style: { fill: "none", stroke: "var(--ink)", "stroke-width": 2, "stroke-dasharray": "6 4" } }));
        const lx = gx + gaugeR + 18;
        const room = Q.w - (lx - x) - 22;
        const row = (yy, swatch, a, b) => {
          swatch(lx, yy - 5);
          label(g, a, { x: lx + 22, y: yy, size: F.val, cls: "t-val", max: room });
          // The phone leaves out these repeats of the dimension, the limit line and the disc's own look.
          if (!tall) label(g, b, { x: lx + 22, y: yy + F.note + 2, size: F.note - 0.5, cls: "t-note", max: room });
        };
        const disc = (fill, stroke, dash) => (sx2, sy2) => g.append(svg("circle", { cx: sx2 + 8, cy: sy2, r: 8, style: { fill, stroke, "stroke-width": 1.6, "stroke-dasharray": dash || "none" } }));
        row(gy - gaugeR + 14, disc(wireFill, wireEdge), `${m.total} sq in of wire`, "all of it, poured into one disc");
        row(gy + 4, disc("none", "var(--ink)", "3 2"), `${m.permitted} sq in allowed`, `${m.limit} of the pipe`);
        row(gy + gaugeR - 6, disc("#fff", "var(--ink-2)"), `${m.pipeArea} sq in inside`, `${m.did}″ bore, the whole circle`);
        y = gy + gaugeR + 16;
        if (m.note7) {
          for (const t of wrapTall(`Fits by Note 7: ${m.note7.cap} fit, rounded up; ${m.note7.result}`, 40)) {
            y += F.note + 4;
            label(g, t, { x, y, size: F.note, cls: "t-val", max: Q.w });
          }
          y += tall ? 18 : 10;
        }
      }
      // What is in it, one line per kind of wire.
      y += 12;
      label(g, "In the pipe", { x, y, size: F.note, cls: "t-note" });
      for (const r of m.rows) {
        y += F.val + 9;
        const sw = rowColours(r.i);
        sw.slice(0, Math.min(sw.length, Math.max(1, r.count))).forEach((c, j) => g.append(svg("circle", { cx: x + 7 + j * 9, cy: y - 5, r: 6.5, style: { fill: c, stroke: "var(--ink)", "stroke-width": 1 } })));
        label(g, `${r.count} × ${r.name}${r.i === 1 ? ", ground" : ""}`, { x: x + 48, y, size: F.val, cls: "t-val", max: tall ? Q.w - 48 : Q.w * 0.5 });
        // On the phone each wire's own figures go on a line of their own under its name.
        if (tall) y += F.note + 6;
        label(g, `${r.odText}″ · ${r.area} sq in each`, tall ? { x: x + 48, y, size: F.note, cls: "t-note", max: Q.w - 48 } : { x: x + Q.w, y, size: F.note, anchor: "end", cls: "t-note", max: Q.w * 0.42 });
      }
      if (m.rows.length > 1) {
        wrapTall(GROUND_WORDS, 44).forEach((t, i) => { y += i ? F.note + 4 : F.note + 8; label(g, t, { x, y, size: small(0.5), cls: "t-note", max: Q.w }); });
      }
      y += F.val + 12;
      label(g, `${m.total} ÷ ${m.pipeArea} = ${m.fill}`, { x, y, size: F.val, cls: "t-val", max: Q.w });
      // The next size: the tool's own smallest pipe, and the thin end when it is a question.
      if (m.smallest) {
        y += F.val + 14;
        const same = m.smallest === m.pipe;
        label(g, same ? `Smallest ${m.kind} that works: this one` : `Smallest that works: ${m.smallest}`, { x, y, size: F.val, cls: same ? "t-note" : "t-name", max: Q.w });
      }
      if (m.thin) {
        y += F.note + 10;
        label(g, `At the thin end (compact wire): ${m.thin}`, { x, y, size: F.note, cls: "t-note", max: Q.w });
      }
      const extra = String(m.check.detail || "").replace(/^MARGINAL:\s*/, "").replace(/\s*The smallest .* works is [^.]+\./, "").replace(/^Too full\.\s*/, "");
      if (m.state !== "pass" && extra) {
        // As many whole sentences as the sheet has room for, never a sentence cut off part way.
        const per = tall ? 44 : 54, room = Math.max(0, Math.floor((L.h - 8 - y) / (F.note + 5)));
        const sentences = extra.split(/(?<=\.)\s+(?=[A-Z])/);
        let shown = [];
        for (let k = sentences.length; k > 0 && !shown.length; k--) {
          const lines = wrapWords(sentences.slice(0, k).join(" "), per);
          if (lines.length <= room) shown = lines;
        }
        for (const t of shown) { y += F.note + 5; label(g, t, { x, y, size: small(0.5), cls: "t-note", max: Q.w }); }
      }
      return y;
    }

    // The sweep's best line, in the panel's free space: how many more of the same wire go in.
    function drawRoom(m, frame, yEnd) {
      clear(layer.room);
      if (thumb || plain) return;
      const room = roomFor(frame.sweep, Number(m.rows[0] && m.rows[0].count));
      if (!room) return;
      const Q = L.panel;
      const wire = m.rows[0].name;
      const lines = [];
      if (room.more === null) {
        lines.push([room.most === null ? `None of ${room.from} to ${room.top} fit in this pipe` : `Too many: ${room.most} fit here, at ${room.at.fill}`, "t-name"]);
      } else if (room.more > 0) {
        lines.push([`Room for ${room.more} more ${wire}`, "t-name"]);
        lines.push([`${room.most} fit, at ${room.at.fill} against ${room.at.limit}`, "t-val"]);
      } else lines.push([`No room for another ${wire}`, "t-name"]);
      if (room.next) lines.push([`${article(ordinal(room.next.n), true)} makes it ${room.next.fill} against ${room.next.limit}: ${STATE_WORDS[room.next.state] || room.next.state}`, "t-val"]);
      else if (room.more !== null && room.most === room.top) lines.push([`All ${room.top} tried fit`, "t-val"]);
      for (const t of wrapTall(`From the strip's real runs, 1 to ${room.top} feeder wires, ground as set`, 44)) lines.push([t, "t-note"]);
      const lineH = F.val * 1.5;
      const first = F.mid * 0.9;
      const want = (lines.length - 1) * lineH + first * 1.5 + 18;
      // On the phone the box follows the panel, so no gap opens above it.
      let y = tall ? yEnd + 24 : Math.max(yEnd + 24, L.h - want - 22);
      if (y + want > L.h - 6) return;
      layer.room.append(svg("rect", { x: Q.x - 12, y: y - 4, width: Q.w + 24, height: want, rx: 4,
        style: { fill: "color-mix(in srgb, var(--sheet) 60%, #fff)", stroke: "var(--rule)" } }));
      y += first + 6;
      lines.forEach(([t, cls], i) => {
        label(layer.room, t, { x: Q.x, y, size: i === 0 ? first : cls === "t-note" ? F.note - 0.5 : F.val, cls, max: Q.w });
        y += i === 0 ? first * 0.5 + lineH : lineH;
      });
    }

    return (frame) => {
      const m = read(frame);
      const wall = drawPipe(m);
      drawWires(m, frame);
      drawNotes(m, wall);
      drawRoom(m, frame, drawPanel(m));
      root.setAttribute("data-state", m.state);
    };
  },
};

// ---------- the home page's thumbnail ----------
// One bold subject and the card's figure, on the kit's shared frame (kit/thumb.js), with no other words.
import * as T from "../kit/thumb.js";

function thumbPicture(root, headline) {
  const t = T.frame(root), d = T.draw(t.art);
  const P = { cx: 240, cy: 106, r: 82, wall: 10 };
  return (f) => {
    T.clear(t.art);
    const m = read(f);
    // Looking into the pipe: the wires where the tool's own picture puts them, to scale with the bore.
    d("circle", { cx: P.cx, cy: P.cy, r: P.r + P.wall, style: T.ink(3, "color-mix(in srgb, var(--alum) 80%, var(--ink))") });
    d("circle", { cx: P.cx, cy: P.cy, r: P.r, style: T.ink(2.5, "color-mix(in srgb, var(--sheet) 55%, #fff)") });
    for (const w of placeWires(m)) {
      if (!w.inside) continue;
      const r = w.rr * P.r, x = P.cx + w.u * P.r, y = P.cy + w.v * P.r;
      d("circle", { cx: x, cy: y, r, style: T.ink(2, colourOf(w)) });
      d("circle", { cx: x, cy: y, r: r * 0.72, style: { fill: "color-mix(in srgb, var(--copper) 82%, var(--ink))" } });
    }
    t.figure(m.fill, headline(f).state);
  };
}
