// Card 06, matching bend. What a person should SEE: the new pipe coming round on the existing pipe's own
// centre, shot by shot on the marks the calculator gives, with the gap held all the way and the fan of lines
// from the shared centre that each shot sits on. The decision: where the marks go on the new pipe, how far
// apart, how many degrees a shot, and whether it still clears (or cannot follow at all) for this gap and side.
//
// Every mark, radius, spacing, angle and diameter here is read out of the matching-bend tool's own result or
// is an input. JavaScript only works out where those land on the screen: a plan of the bend to scale, turned
// in an orthographic 3D view (a pipe's outline is the same width from every side, so it is drawn true).

import { article, svg, group, clear, pick, maybe, numberIn, worst, num, label, setLabel, stateShape, STATE_WORDS, reducedMotion } from "../kit/stage.js";

const SIZES = ["1/2", "3/4", "1", "1-1/4", "1-1/2", "2", "2-1/2", "3", "3-1/2", "4"];
const DEG = Math.PI / 180;

// ---------- reading the tool's answer ----------

// A tape reading as the tool writes it, "36-7/8", "7/8", "36" or "36.905", as inches. Reading, not rounding.
function inches(text) {
  const s = String(text).trim().replace(/["″]/g, "");
  let m = s.match(/^(\d+)-(\d+)\/(\d+)/);
  if (m) return Number(m[1]) + Number(m[2]) / Number(m[3]);
  m = s.match(/^(\d+)\/(\d+)/);
  if (m) return Number(m[1]) / Number(m[2]);
  m = s.match(/^\d+(?:\.\d+)?/);
  if (m) return Number(m[0]);
  throw new Error(`No tape reading in “${text}”.`);
}
const shown = (text) => String(text).replace(/"/g, "″");
const firstReading = (text) => (String(text).match(/^(\d+-\d+\/\d+|\d+\/\d+|\d+(?:\.\d+)?)"/) || [])[1] || null;
const stepOf = (result, start) => (maybe(result, ["steps"], []) || []).find((s) => String(s.label).startsWith(start)) || null;
const stepNumber = (result, start) => { const s = stepOf(result, start); return s ? numberIn(s.result) : null; };
const sideOf = (v) => (/^out/i.test(String(v)) ? "outside" : "inside");

// Sentences of a check's detail that an electrician reads: the state word and any sentence that names an
// input key (it_has_underscores) are left out. The tool's own words otherwise.
function plainDetail(detail) {
  return String(detail || "").split(/(?<=\.)\s+/).filter((t) => t && !/^[A-Z]+:?\.?$/.test(t) && !/\b[a-z]+_[a-z_]+\b/.test(t))
    .map((t) => t.replace(/^(MARGINAL|FAIL|HOLD|PASS):\s*/, "")).join(" ");
}

function read(frame) {
  const { inputs, result } = frame;
  const answer = pick(result, "answer");
  const m = { inputs, answer, checks: result.checks || [] };
  m.state = worst(m.checks.map((c) => c.state)) || "none";
  m.side = sideOf(inputs.side);
  m.angle = Number(inputs.angle);
  m.odE = stepNumber(result, "Existing pipe outside diameter");
  m.odN = stepNumber(result, "New pipe outside diameter");
  m.Re = stepNumber(result, "Existing bend, centerline radius");
  const reStep = stepOf(result, "Existing bend, centerline radius");
  m.ReText = reStep ? shown((String(reStep.result).match(/\(([^)]+)\)/) || [])[1] || `${m.Re}"`) : "";
  m.cc = stepNumber(result, "Centerline spacing");
  m.ccText = answer["centerline spacing"] ? shown(answer["centerline spacing"]) : "";
  m.rConc = stepNumber(result, "New pipe radius that keeps the gap");
  m.eSizes = [inputs.existing_trade_size, inputs.existing_conduit_type].join(" inch ");
  m.nSizes = [inputs.new_trade_size, inputs.new_conduit_type].join(" inch ");
  if (answer["matching offset"]) { m.mode = "offset"; m.head = answer["matching offset"]; return m; }
  m.head = String(pick(answer, "matching bend"));
  m.headPlain = m.head.replace(/^(MARGINAL|NO), see the checks\.\s*/, "");
  // Where the bend starts on the new pipe, and where the existing one starts, both from the new pipe's end.
  m.startText = answer["start mark"] || "";
  m.refLine = /past the start line/.test(`${answer["shot marks"] || ""} ${answer["end of bend"] || ""}`) || !firstReading(m.startText);
  const sNew = stepNumber(result, "New start of bend");
  m.sNew = sNew !== null ? sNew : (firstReading(m.startText) ? inches(firstReading(m.startText)) : 0);
  const eStep = stepOf(result, "Existing bend's start of bend");
  m.E = eStep && !/ to /.test(eStep.result) ? numberIn(eStep.result) : m.sNew;
  if (m.refLine) m.E = 0;
  m.clear = answer["pipes clear"] ? String(answer["pipes clear"]) : "";
  m.startShown = firstReading(m.startText) ? shown(firstReading(m.startText) + '"') : "the start line";
  m.startWords = firstReading(m.startText) ? `Start ${m.startShown}` : "Start at the start line";
  if (!answer["new radius"]) {
    m.mode = "cannot";
    m.rNew = m.rConc;
    m.needText = (m.head.match(/would need an? ([\d\-/]+)" radius/) || [])[1] || "";
    return m;
  }
  m.rNew = numberIn(String(answer["new radius"]).match(/\(([\d.]+) in\)/)[1]);
  m.rNewText = shown(String(answer["new radius"]).split(" centerline")[0]);
  m.endText = answer["end of bend"] ? shown(firstReading(answer["end of bend"]) + '"') : "";
  m.end = answer["end of bend"] ? inches(firstReading(answer["end of bend"])) : null;
  m.back = answer["back of the 90 lands at"] ? shown(firstReading(answer["back of the 90 lands at"]) + '"') : "";
  m.gain = answer.gain ? shown(answer.gain) : "";
  const marks = answer["shot marks"];
  if (marks) {
    m.mode = "segment";
    m.marks = String(marks).split(/,\s*/).map((t) => firstReading(t.trim())).filter(Boolean).map((t) => ({ text: shown(`${t}"`), at: inches(t) }));
    const parts = m.headPlain.match(/(\d+) shots? of ([\d\-/.]+) degrees?, ([\d\-/]+)" apart/);
    m.shots = m.marks.length;
    m.degText = parts ? parts[2] : "";
    m.apart = parts ? shown(`${parts[3]}"`) : "";
    m.theta = inches(String(pick(stepOf(result, "Degrees a shot") || {}, "result")).split(" ")[0]);
  } else if (answer["middle of the bend"]) {
    m.mode = "smooth";
    m.middle = shown(firstReading(answer["middle of the bend"]) + '"');
    m.middleAt = inches(firstReading(answer["middle of the bend"]));
  } else m.mode = "form";
  const shoe = m.head.match(/shoe of ([\d\-/]+)"/) || m.head.match(/your ([\d\-/]+)" shoe/);
  m.shoeText = shoe ? shown(`${shoe[1]}"`) : "";
  return m;
}

// ---------- the bend as a plan, in inches ----------
// The shared centre is the origin and the bend turns from +x toward +y. The leading straights run along
// y = -radius; the line squared across from the existing start is x = 0. Each pipe is a list of points
// [x, y, d] with d the distance along that pipe.

function legLength(m) { return Math.max(9, Math.min(30, 0.7 * m.Re)); }
// How much of the leading straight the view shows; a longer run is broken, the way a drawing breaks a pipe.
function leadLength(m) { return Math.max(12, 0.62 * m.Re + 6); }

function existingPath(m) {
  const A = m.angle * DEG;
  const lead = m.E <= leadLength(m) && !m.refLine ? m.E + 5 : leadLength(m);
  const pts = [[-lead, -m.Re]];
  const shots = Number(m.inputs.existing_shots) || 0;
  if (shots > 1) {
    const th = A / shots;
    const k = m.Re / Math.cos(th / 2);
    pts.push([0, -m.Re]);
    for (let j = 1; j <= shots; j++) { const a = (j - 0.5) * th; pts.push([k * Math.sin(a), -k * Math.cos(a)]); }
    pts.push([m.Re * Math.sin(A), -m.Re * Math.cos(A)]);
  } else {
    for (let a = 0; a <= A + 1e-9; a += Math.min(A, 1.5 * DEG)) pts.push([m.Re * Math.sin(a), -m.Re * Math.cos(a)]);
  }
  const L = legLength(m);
  const end = pts[pts.length - 1];
  pts.push([end[0] + L * Math.cos(A), end[1] + L * Math.sin(A)]);
  return { pts: along(pts) };
}

const along = (pts) => { let d = 0; return pts.map((p, i) => { if (i) d += Math.hypot(p[0] - pts[i - 1][0], p[1] - pts[i - 1][1]); return [p[0], p[1], d]; }); };

// The new pipe after k shots (k may be fractional: a shot part made). The end of the new pipe stays where
// it is; what is past the shot swings round. The pipe's whole length is the same at every k.
function newPath(m, k) {
  const A = m.angle * DEG;
  const lead = leadLength(m);
  const cut = m.refLine ? lead : Math.min(lead, m.E);   // drawn from here; the pipe's end may be further back
  const y0 = -m.rConc;
  const x0 = -cut;
  const d0 = m.refLine ? -cut : m.E - cut;               // tape reading at the drawn start
  const tEnd = legLength(m);
  const bends = [];                                       // { at: tape reading, turn: radians, radius }
  if (m.mode === "segment") m.marks.forEach((mk, i) => bends.push({ at: mk.at, full: m.theta * DEG, i }));
  else if (m.mode === "smooth" || m.mode === "form") bends.push({ at: m.sNew, full: A, arc: m.rNew });
  const turnAt = (i, total) => {
    if (i < Math.floor(k)) return total;
    if (i === Math.floor(k)) return total * (k - Math.floor(k));
    return 0;
  };
  // Walk: straight pieces between bends; a segment bend is a corner, a one-shot bend an arc on its radius.
  const pts = [[x0, y0]];
  const marks = [];
  let p = [x0, y0], dir = 0, d = d0;
  const go = (len) => { p = [p[0] + Math.cos(dir) * len, p[1] + Math.sin(dir) * len]; d += len; pts.push(p); };
  for (const b of bends) {
    if (b.at > d) go(b.at - d);
    if (b.arc) {
      const turn = turnAt(0, b.full);
      const steps = Math.max(2, Math.ceil(turn / (1.5 * DEG)));
      const c = [p[0] - Math.sin(dir) * b.arc, p[1] + Math.cos(dir) * b.arc];
      const a0 = dir - Math.PI / 2;
      for (let s = 1; s <= steps && turn > 0; s++) {
        const a = a0 + (turn * s) / steps;
        pts.push([c[0] + b.arc * Math.cos(a), c[1] + b.arc * Math.sin(a)]);
      }
      p = pts[pts.length - 1];
      d += b.arc * turn;
      dir += turn;
    } else {
      const turn = turnAt(b.i, b.full);
      marks.push({ i: b.i, at: b.at, p: [...p], dirIn: dir, dirOut: dir + turn });
      dir += turn;
    }
  }
  // The rest of the pipe: as far as the finished pipe's leg runs, so its length never changes.
  const finishedLength = m._length || 0;
  if (m.mode === "cannot") go(Math.max(2, 2 - p[0]));
  else if (finishedLength) go(Math.max(0, finishedLength - d));
  else {
    // First call (k = all shots): run the leg out to the same cut line as the existing pipe's leg.
    const u = [Math.cos(A), Math.sin(A)];
    const t = p[0] * u[0] + p[1] * u[1];
    go(Math.max(4, tEnd - t));
  }
  return { pts: along(pts).map((q) => [q[0], q[1], q[2] + d0]), marks, start: [x0, y0], broken: !m.refLine && m.E > lead, endD: d };
}

// ---------- the view: an orthographic camera turned about the bend ----------

let clips = 0;

function camera(yaw, pitch) {
  const cy = Math.cos(yaw), sy = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch);
  return (x, y, z = 0) => {
    const x1 = x * cy - y * sy, y1 = x * sy + y * cy;
    return [x1, -(y1 * sp + z * cp), -y1 * cp + z * sp];
  };
}

// ---------- the scene ----------

const WIDE = {
  w: 1000, h: 650,
  view: { x: 8, y: 8, w: 612, h: 530 },
  panel: { x: 646, y: 18, w: 340 },
  tape: { x: 24, y: 560, w: 952, h: 82, dir: "row" },
  font: { name: 19, note: 13.5, val: 15, big: 40, mid: 26, tape: 14 },
};
// Sized for a 390 px phone, where the sheet is drawn at about 0.7: no word under 11 px, figures 13 px.
const TALL = {
  w: 480, h: 1132,
  view: { x: 6, y: 220, w: 468, h: 546 },
  panel: { x: 18, y: 14, w: 444 },
  tape: { x: 18, y: 792, w: 444, h: 322, dir: "column" },
  font: { name: 19, note: 16, val: 18.5, big: 36, mid: 23, tape: 17.5 },
};

export default {
  tool: "matching-bend",
  question: "Where do the shots go so the new pipe keeps its gap through the bend?",
  size: [WIDE.w, WIDE.h],
  tall: [TALL.w, TALL.h],
  scale: "The plan of the bend is to scale; the marks are the calculator's.",
  thumbView: T.THUMB.view,
  knobs: [
    { path: "existing_centerline_radius_in", label: "Existing bend radius", short: "Radius", unit: "in", min: 13, max: 48, step: 0.5 },
    { path: "new_trade_size", label: "New pipe size", short: "New pipe", unit: "in", options: SIZES },
    { path: "gap_in", label: "Gap between the pipes", short: "Gap", unit: "in", min: 0, max: 6, step: 0.125 },
    { path: "side", label: "Side of the existing bend", short: "Side", unit: "", options: ["inside", "outside"] },
  ],
  sweep: {
    path: "gap_in", label: "Gap between the pipes", unit: "in", min: 0, max: 6, step: 0.125,
    y: (frame) => stepNumber(frame.result, "New pipe radius that keeps the gap"),
    yLabel: "New pipe's radius", yUnit: "in",
    limit: (frame) => numberIn(String(pick(stepOf(frame.result, "Minimum bend radius") || {}, "substitution")).split("new ")[1].split(": ")[1], 1),
    limitLabel: "Segment-bend minimum",
  },

  headline(frame) {
    const m = read(frame);
    const st = m.state;
    if (m.mode === "offset") return { value: "Offset", unit: "", says: shown(m.head), state: st };
    if (m.mode === "cannot") return { value: m.needText ? shown(`${m.needText}"`) : "No", unit: m.needText ? "needed" : "", says: shown(m.headPlain.replace(/^NO, /, "It cannot follow: ")), state: st };
    const rank = { fail: 0, hold: 1, marginal: 2 };
    const why = m.checks.filter((c) => c.state !== "pass").sort((a, b) => (rank[a.state] ?? 3) - (rank[b.state] ?? 3)).map((c) => shown(plainDetail(c.detail))).filter(Boolean)[0] || "";
    if (m.mode === "segment") {
      return {
        value: m.apart, unit: "apart",
        says: `${m.shots} shots of ${m.degText}°, first mark ${m.marks[0].text} ${m.refLine ? "past the start line" : "from the end of the new pipe"}, centerline radius ${m.rNewText}.${why ? ` ${why}` : ""}`,
        state: st,
      };
    }
    if (m.mode === "smooth") {
      return { value: m.middle, unit: "middle", says: `${shown(m.headPlain)}. One shot with the bender's centre-of-bend mark on ${m.middle}.`, state: st };
    }
    return { value: m.rNewText, unit: "form", says: `${shown(m.headPlain)}, from ${m.startShown}.${why ? ` ${why}` : ""}`, state: st };
  },

  caption(frame) {
    const m = read(frame);
    if (m.mode === "offset") return "This picture draws one bend. The offset's marks are in the answer list below.";
    return "Plan of the bend to scale, turned in 3D: drag it, or use the arrow keys. Marks are the calculator's, to the sixteenth, " +
      `measured along the new pipe ${m.refLine ? "past the start line" : "from its end"}. ` +
      "Thin blue lines run from the shared centre through each shot. Pipe colours are not data.";
  },

  describe(frame) {
    const m = read(frame);
    const parts = [`Existing ${m.eSizes}, ${article(m.angle)} degree bend on ${article(m.ReText)} centerline radius. New ${m.nSizes} on the ${m.side}, centerline spacing ${m.ccText}.`];
    if (m.mode === "offset") parts.push(shown(m.head));
    else if (m.mode === "cannot") parts.push(shown(m.head));
    else {
      parts.push(`${shown(m.headPlain)}. ${m.startWords}.`);
      if (m.mode === "segment") parts.push(`Shot marks: ${m.marks.map((x) => x.text).join(", ")}. End of bend ${m.endText}.`);
      if (m.mode === "smooth") parts.push(`Middle of the bend ${m.middle}. End of bend ${m.endText}.`);
      if (m.clear) parts.push(`Pipes clear: ${shown(m.clear)}.`);
    }
    for (const c of m.checks) parts.push(`${STATE_WORDS[c.state] || c.state}: ${c.name}.`);
    return parts.join(" ");
  },

  build(stage) {
    if (stage.thumb) return thumbPicture(stage.root, (f) => this.headline(f));
    const tall = stage.layout === "tall";
    const L = tall ? TALL : WIDE;
    const F = L.font;
    // The wide sheet's small print is a little under the note size; on the phone nothing goes under it.
    const small = (d) => (tall ? F.note : F.note - d);
    const thumb = stage.thumb;
    const root = stage.root;
    const V = L.view;
    const HOME = tall ? { yaw: -16 * DEG, pitch: 60 * DEG } : { yaw: -18 * DEG, pitch: 61 * DEG };
    const view = { ...HOME };
    const play = { k: null, n: 0, timer: 0, playing: false };
    let model = null;     // the last frame's reading
    const memory = new Map();   // each word's spot on the last picture, so it holds still while the view turns
    let paths = null;

    const layer = {
      frameBox: group(root, { class: "mb-viewbox" }),
      floor: group(root, { class: "mb-floor" }),
      pipes: group(root, { class: "mb-pipes" }),
      words: group(root, { class: "mb-words" }),
      panel: group(root, { class: "mb-panel" }),
      tape: group(root, { class: "mb-tape" }),
      catcher: group(root, { class: "mb-catch" }),
      controls: group(root, { class: "mb-controls" }),
    };
    // The view's frame: a drawing sheet's border around the 3D part.
    layer.frameBox.append(svg("rect", { x: V.x, y: V.y, width: V.w, height: V.h, rx: 3, style: { fill: "color-mix(in srgb, var(--sheet) 70%, #fff)", stroke: "var(--rule)" } }));
    // The last guard: nothing of the 3D view is drawn outside its frame.
    const clipId = `mb-clip-${++clips}`;
    const clip = svg("clipPath", { id: clipId });
    clip.append(svg("rect", { x: V.x, y: V.y, width: V.w, height: V.h }));
    layer.frameBox.append(clip);
    for (const g of [layer.floor, layer.pipes, layer.words]) g.setAttribute("clip-path", `url(#${clipId})`);

    // ---------- drawing helpers ----------
    const st = (o) => ({ style: o });
    const poly = (parent, pts, style, extra = {}) => parent.append(svg("polyline", { points: pts.map((q) => `${q[0].toFixed(2)},${q[1].toFixed(2)}`).join(" "), fill: "none", ...extra, style }));
    const words = (parent, text, o) => (thumb ? null : label(parent, text, o));

    // Big tape figures: "36-7/8″" set as 36 with a small 7⁄8, the way the tape and a marker write it.
    function bigFraction(parent, text, { x, y, size, anchor = "start", cls = "t-big" }) {
      const t = svg("text", { x, y, class: `t ${cls}`, "font-size": size, "text-anchor": anchor });
      const s = String(text).replace(/″$/, "");
      const mm = s.match(/^(\d+)?-?(\d+)\/(\d+)$/);
      if (mm) {
        if (mm[1]) t.append(svg("tspan", { text: mm[1] }));
        t.append(svg("tspan", { "font-size": size * 0.6, dy: -size * 0.32, dx: mm[1] ? size * 0.06 : 0, text: mm[2] }));
        t.append(svg("tspan", { "font-size": size * 0.6, dy: size * 0.32, text: `⁄${mm[3]}` }));
      } else t.append(svg("tspan", { text: s }));
      t.append(svg("tspan", { text: "″", "font-size": size * 0.8 }));
      parent.append(t);
      return t;
    }

    function wrap(text, chars) {
      const out = [];
      let line = "";
      for (const w of String(text).split(/\s+/)) {
        if ((line + " " + w).trim().length > chars && line) { out.push(line); line = w; } else line = (line + " " + w).trim();
      }
      if (line) out.push(line);
      return out;
    }

    // ---------- pipes in the view ----------
    // Galvanized EMT: a cylinder shaded in bands from its edge to a highlight along its top. The existing
    // pipe is drawn older and darker, the new pipe bright. Colours only tell them apart; they are not data.
    const mix = (a, pct, b) => `color-mix(in srgb, ${a} ${pct}%, ${b})`;
    const PIPE = {
      existing: { edge: "var(--ink-2)", bands: [mix("var(--alum)", 62, "var(--ink)"), mix("var(--alum)", 76, "var(--ink)"), mix("var(--alum)", 90, "var(--ink)"), "var(--alum)", mix("var(--alum)", 62, "#fff"), mix("var(--alum)", 28, "#fff")] },
      fresh: { edge: "var(--ink)", bands: [mix("var(--alum)", 92, "var(--ink)"), "var(--alum)", mix("var(--alum)", 72, "#fff"), mix("var(--alum)", 50, "#fff"), mix("var(--alum)", 28, "#fff"), "#fff"] },
    };
    const BANDS = [[0.93, 0.0], [0.8, 0.1], [0.64, 0.18], [0.47, 0.26], [0.3, 0.34], [0.13, 0.42]];

    // A tube along world points, cut in short pieces so the nearer piece is drawn over the farther one.
    function tubePieces(path, r, look, project, scale, tag) {
      const out = [];
      const pts = path;
      let i = 0;
      while (i < pts.length - 1) {
        let j = i + 1;
        let len = 0;
        while (j < pts.length - 1 && len < 3.2) { len += Math.hypot(pts[j + 1][0] - pts[j][0], pts[j + 1][1] - pts[j][1]); j++; }
        const piece = pts.slice(i, j + 1);
        const depth = piece.reduce((a, q) => a + project(q[0], q[1], 0)[2], 0) / piece.length;
        out.push({ depth, draw: (g) => drawTube(g, piece, r, look, project, scale), tag });
        i = j;
      }
      return out;
    }

    function drawTube(g, pts, r, look, project, scale) {
      const at = (z) => pts.map((q) => { const s = project(q[0], q[1], z); return [s[0], s[1]]; });
      const w = 2 * r * scale;
      const base = { "stroke-linecap": "butt", "stroke-linejoin": "round" };
      poly(g, at(0), { stroke: look.edge, "stroke-width": w }, base);
      BANDS.forEach(([wk, zk], i) => poly(g, at(zk * r), { stroke: look.bands[i], "stroke-width": Math.max(0.8, w * wk - (i ? 0 : 2)) }, base));
    }

    // The ring a marker leaves around the pipe: the near half of the circle at that point, square to the pipe.
    function ring(g, p, dir, r, project, { cls = "", hot = false, wide = 2.2 } = {}) {
      const t = [Math.cos(dir), Math.sin(dir)];
      const n1 = [-t[1], t[0]];
      const c = project(p[0], p[1], 0);
      const pts = [];
      for (let a = 0; a <= 360; a += 12) {
        const ca = Math.cos(a * DEG), sa = Math.sin(a * DEG);
        const q = project(p[0] + n1[0] * r * ca, p[1] + n1[1] * r * ca, r * sa);
        if (q[2] >= c[2] - 1e-6) pts.push([q[0], q[1]]);
        else if (pts.length) { pts.push(null); }
      }
      // Join the visible run (it may wrap past 360).
      const runs = [];
      let run = [];
      for (const q of pts) { if (q) run.push(q); else if (run.length) { runs.push(run); run = []; } }
      if (run.length) runs.push(run);
      if (runs.length > 1 && runs[runs.length - 1].length) { runs[0] = [...runs.pop(), ...runs[0]]; }
      for (const rr of runs) {
        if (rr.length < 2) continue;
        poly(g, rr, { stroke: "#fff", "stroke-width": wide + 2.4, opacity: 0.9, "stroke-linecap": "round" });
        poly(g, rr, { stroke: hot ? "var(--amber)" : "var(--ink)", "stroke-width": hot ? wide + 1.6 : wide, "stroke-linecap": "round" }, { class: cls });
      }
    }

    // The cut end of the new pipe: its face if it looks toward us, with the bore.
    function endFace(g, p, dir, r, look, project, scale) {
      const t = [Math.cos(dir), Math.sin(dir)];
      const n1 = [-t[1], t[0]];
      const ring2 = (k) => { const o = []; for (let a = 0; a < 360; a += 10) { const ca = Math.cos(a * DEG), sa = Math.sin(a * DEG); const q = project(p[0] + n1[0] * r * k * ca, p[1] + n1[1] * r * k * ca, r * k * sa); o.push([q[0], q[1]]); } return o; };
      const facing = project(p[0] - t[0], p[1] - t[1], 0)[2] - project(p[0], p[1], 0)[2] > 0;
      const d = (o) => `M${o.map((q) => `${q[0].toFixed(2)},${q[1].toFixed(2)}`).join(" L")} Z`;
      g.append(svg("path", { d: d(ring2(1)), style: { fill: look.body, stroke: look.edge, "stroke-width": 1.4 } }));
      if (facing) g.append(svg("path", { d: d(ring2(0.88)), style: { fill: "var(--ink)", opacity: 0.78 } }));
      void scale;
    }

    // A break where the drawing stops but the pipe goes on: the drafting S across the pipe.
    function breakMark(g, p, dir, r, project) {
      const t = [Math.cos(dir), Math.sin(dir)];
      const n1 = [-t[1], t[0]];
      const pts = [];
      for (let s = -1; s <= 1.0001; s += 0.1) {
        const wob = Math.sin(s * Math.PI) * 0.55 * r;
        const q = project(p[0] + n1[0] * r * s + t[0] * wob, p[1] + n1[1] * r * s + t[1] * wob, r * Math.sqrt(Math.max(0, 1 - s * s)));
        pts.push([q[0], q[1]]);
      }
      poly(g, pts, { stroke: "var(--sheet)", "stroke-width": 5 });
      poly(g, pts, { stroke: "var(--ink)", "stroke-width": 1.6 });
    }

    // ---------- the controls in the view: step the shots, play, plan or 3D ----------
    const press = (node, fn) => {
      if (!node.addEventListener) return;
      node.addEventListener("click", (e) => { e.stopPropagation(); fn(); });
      node.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); fn(); } });
      node.addEventListener("pointerdown", (e) => e.stopPropagation());
    };
    function button(parent, { x, y, w, h, text, aria, fn }) {
      const g = group(parent, { class: "mb-btn", role: "button", tabindex: thumb ? null : "0", "aria-label": aria, transform: `translate(${x} ${y})`, style: { cursor: "pointer" } });
      g.append(svg("rect", { x: 0, y: 0, width: w, height: h, rx: 3, style: { fill: "#fff", stroke: "var(--ink-2)", "stroke-width": 1.2 } }));
      const ringNode = svg("rect", { x: -3, y: -3, width: w + 6, height: h + 6, rx: 4, visibility: "hidden", style: { fill: "none", stroke: "var(--amber)", "stroke-width": 3 } });
      g.append(ringNode);
      const t = label(g, text, { x: w / 2, y: h / 2 + F.val * 0.36, size: F.val, anchor: "middle", cls: "t-val", max: w - 8 });
      if (g.addEventListener) {
        g.addEventListener("focus", () => ringNode.setAttribute("visibility", "visible"));
        g.addEventListener("blur", () => ringNode.setAttribute("visibility", "hidden"));
      }
      press(g, fn);
      return { g, t, set: (words2, aria2) => { setLabel(t, words2); if (aria2) g.setAttribute("aria-label", aria2); } };
    }

    let ctl = null;
    function makeControls() {
      clear(layer.controls);
      ctl = null;
      if (thumb) return;
      const bh = tall ? 50 : 40, gap = 8;
      const y = V.y + V.h - bh - 10;
      const x0 = V.x + 10;
      const bw = tall ? 54 : 46;
      const c = {};
      c.back = button(layer.controls, { x: x0, y, w: bw, h: bh, text: "◀", aria: "One shot back", fn: () => stepTo((play.k ?? play.n) - 1) });
      c.fwd = button(layer.controls, { x: x0 + bw + gap, y, w: bw, h: bh, text: "▶", aria: "One shot on", fn: () => stepTo((play.k ?? play.n) + 1) });
      c.play = button(layer.controls, { x: x0 + 2 * (bw + gap), y, w: tall ? 92 : 104, h: bh, text: "Bend it", aria: "Bend it shot by shot from a straight pipe", fn: startPlay });
      const pw = tall ? 112 : 112;
      c.plan = button(layer.controls, { x: V.x + V.w - pw - 10, y, w: pw, h: bh, text: "Plan view", aria: "Show the plan, looking straight down", fn: togglePlan });
      c.count = label(layer.controls, "", { x: x0 + 2 * (bw + gap) + (tall ? 92 : 104) + 12, y: y + bh / 2 + F.note * 0.36, size: F.note, cls: "t-val", max: V.w - (2 * (bw + gap) + (tall ? 92 : 104) + 12) - pw - 30 });
      ctl = c;
    }

    function togglePlan() {
      const toPlan = view.pitch < 89 * DEG;
      const from = { yaw: view.yaw, pitch: view.pitch };
      const to = toPlan ? { yaw: 0, pitch: 90 * DEG } : { ...HOME };
      ease(from, to);
    }
    let easing = 0;
    function ease(from, to) {
      globalThis.cancelAnimationFrame?.(easing);
      if (reducedMotion() || !globalThis.requestAnimationFrame) { Object.assign(view, to); drawView(); return; }
      const t0 = performance.now();
      const tick = (t) => {
        const k = Math.min(1, (t - t0) / 320), e = 1 - (1 - k) ** 3;
        view.yaw = from.yaw + (to.yaw - from.yaw) * e;
        view.pitch = from.pitch + (to.pitch - from.pitch) * e;
        drawView();
        if (k < 1) easing = requestAnimationFrame(tick);
      };
      easing = requestAnimationFrame(tick);
    }

    function stepTo(k) {
      stopPlay();
      play.k = Math.max(0, Math.min(play.n, Math.round(k)));
      if (play.k === play.n) play.k = null;
      drawView();
      drawTape();
    }
    function stopPlay() { play.playing = false; if (globalThis.cancelAnimationFrame) cancelAnimationFrame(play.timer); }
    function startPlay() {
      if (!model || play.n === 0) return;
      stopPlay();
      if (reducedMotion() || !globalThis.requestAnimationFrame) { stepTo(play.k === null ? 0 : play.k + 1); return; }
      play.playing = true;
      let k = play.k === null || play.k >= play.n ? 0 : play.k;
      play.k = k;
      drawView(); drawTape();
      const per = model.mode === "segment" ? 520 : 1400;
      let t0 = performance.now() + 350;
      const tick = (t) => {
        if (!play.playing) return;
        if (t < t0) { play.timer = requestAnimationFrame(tick); return; }
        const shot = Math.floor(k);
        const f = Math.min(1, (t - t0) / per);
        play.k = shot + (1 - (1 - f) ** 2);
        if (f >= 1) { k = shot + 1; play.k = k; t0 = t + 160; }
        drawView(); drawTape();
        if (k >= play.n) { play.playing = false; play.k = null; drawView(); drawTape(); return; }
        play.timer = requestAnimationFrame(tick);
      };
      play.timer = requestAnimationFrame(tick);
    }

    // Dragging turns the view. A thumb's up-and-down still scrolls the page (touch-action: pan-y).
    function makeCatcher() {
      clear(layer.catcher);
      if (thumb) return;
      const r = svg("rect", { x: V.x, y: V.y, width: V.w, height: V.h - (tall ? 70 : 60), fill: "transparent", tabindex: "0", role: "img",
        "aria-label": "The bend in 3D. Drag to turn it; on a keyboard, arrow keys turn and tilt it and P shows the plan.",
        style: { "touch-action": "pan-y", cursor: "grab", outline: "none" } });
      layer.catcher.append(r);
      if (!r.addEventListener) return;
      let drag = null;
      r.addEventListener("pointerdown", (e) => {
        drag = { x: e.clientX, y: e.clientY, yaw: view.yaw, pitch: view.pitch, id: e.pointerId, touch: e.pointerType === "touch" };
        try { r.setPointerCapture(e.pointerId); } catch { /* old browsers */ }
        r.style.cursor = "grabbing";
      });
      const move = (e) => {
        if (!drag || e.pointerId !== drag.id) return;
        const box = stage.svg.getBoundingClientRect ? stage.svg.getBoundingClientRect() : { width: L.w };
        const k = L.w / (box.width || L.w);
        view.yaw = drag.yaw + (e.clientX - drag.x) * k * 0.45 * DEG;
        if (!drag.touch) view.pitch = Math.max(20 * DEG, Math.min(90 * DEG, drag.pitch + (e.clientY - drag.y) * k * 0.35 * DEG));
        queueView();
      };
      const up = (e) => { if (drag && e.pointerId === drag.id) { drag = null; r.style.cursor = "grab"; } };
      r.addEventListener("pointermove", move);
      r.addEventListener("pointerup", up);
      r.addEventListener("pointercancel", up);
      r.addEventListener("keydown", (e) => {
        const turn = { ArrowLeft: [-8, 0], ArrowRight: [8, 0], ArrowUp: [0, 6], ArrowDown: [0, -6] }[e.key];
        if (turn) {
          e.preventDefault();
          view.yaw += turn[0] * DEG;
          view.pitch = Math.max(20 * DEG, Math.min(90 * DEG, view.pitch + turn[1] * DEG));
          drawView();
        } else if (e.key === "p" || e.key === "P") { e.preventDefault(); togglePlan(); }
      });
    }
    let viewQueued = false;
    function queueView() {
      if (viewQueued) return;
      viewQueued = true;
      (globalThis.requestAnimationFrame || ((f) => f()))(() => { viewQueued = false; drawView(); });
    }

    // ---------- the 3D view ----------
    function drawView() {
      clear(layer.floor); clear(layer.pipes); clear(layer.words);
      if (!model) return;
      const m = model;
      if (m.mode === "offset") {
        words(layer.words, "This picture draws one bend.", { x: V.x + V.w / 2, y: V.y + V.h / 2 - 12, size: F.name, anchor: "middle", cls: "t-name" });
        words(layer.words, "The offset's marks are in the answer list below.", { x: V.x + V.w / 2, y: V.y + V.h / 2 + 14, size: F.note, anchor: "middle", cls: "t-note" });
        return;
      }
      const k = play.k === null ? play.n : play.k;
      const ex = paths.existing;
      const nw = k === play.n ? paths.finished : newPath(m, k);
      const ghost = k !== play.n ? paths.finished : null;
      // Fit: the plan's box, turned, into the view, leaving room for the words.
      const proj0 = camera(view.yaw, view.pitch);
      const all = [...ex.pts, ...paths.finished.pts, ...nw.pts, [0, 0]];
      // The fan's far ends too, so its lines stay below the two lines of words along the top.
      const fanR = Math.max(m.Re, m.rConc) + Math.max(m.odE, m.odN) * 0.5 + 2.5;
      const fanA = [0, m.angle * DEG];
      if (m.mode === "segment") for (const mk of paths.finished.marks) fanA.push(Math.atan2(mk.p[0], -mk.p[1]));
      for (const a of fanA) all.push([fanR * Math.sin(a), -fanR * Math.cos(a)]);
      const rMax = Math.max(m.odE, m.odN) / 2;
      const floorZ = -rMax - 0.7;
      let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
      for (const q of all) for (const z of [floorZ, rMax]) {
        const s = proj0(q[0], q[1], z);
        x0 = Math.min(x0, s[0]); x1 = Math.max(x1, s[0]); y0 = Math.min(y0, s[1]); y1 = Math.max(y1, s[1]);
      }
      // The pipes' own width across the plan, which the centerlines leave out when looking straight down.
      x0 -= rMax; x1 += rMax; y0 -= rMax; y1 += rMax;
      const pad = thumb ? { l: 14, r: 14, t: 14, b: 14 } : { l: tall ? 14 : 22, r: tall ? 14 : 22, t: tall ? 108 : 58, b: tall ? 100 : 84 };
      const scale = Math.min((V.w - pad.l - pad.r) / Math.max(1, x1 - x0), (V.h - pad.t - pad.b) / Math.max(1, y1 - y0));
      const ox = V.x + pad.l + ((V.w - pad.l - pad.r) - (x1 - x0) * scale) / 2 - x0 * scale;
      const oy = V.y + pad.t + ((V.h - pad.t - pad.b) - (y1 - y0) * scale) / 2 - y0 * scale;
      const project = (x, y, z = 0) => { const s = proj0(x, y, z); return [ox + s[0] * scale, oy + s[1] * scale, s[2]]; };
      const flat = (x, y, z = 0) => { const s = project(x, y, z); return [s[0], s[1]]; };
      const planNow = view.pitch > 88 * DEG;
      const inner = m.side === "inside";

      // Shadows on the floor under the pipes, so the 3D reads; none in the plan.
      if (!planNow) {
        for (const [pts, r] of [[ex.pts, m.odE / 2], [nw.pts, m.odN / 2]]) {
          poly(layer.floor, pts.map((q) => flat(q[0], q[1], floorZ)), { stroke: "var(--ink)", "stroke-width": 2 * r * scale * 1.1, opacity: 0.09, "stroke-linejoin": "round" }, { class: "area" });
        }
      }
      // Construction in the pipes' plane: the shared centre, the fan from it through every shot, the radii,
      // the start line.
      const C = flat(0, 0);
      const A = m.angle * DEG;
      const reach = Math.max(m.Re, m.rConc) + Math.max(m.odE, m.odN) * 0.5 + 2.5;
      const fan = { stroke: "var(--blue)", "stroke-width": 0.9, "stroke-dasharray": "9 3 2 3", opacity: 0.75 };
      if (m.mode === "segment") {
        for (const mk of paths.finished.marks) {
          const a = Math.atan2(mk.p[1], mk.p[0]);
          poly(layer.floor, [C, flat(Math.cos(a) * reach, Math.sin(a) * reach)], fan);
        }
      }
      poly(layer.floor, [C, flat(0, -reach)], fan);
      poly(layer.floor, [C, flat(Math.sin(A) * reach, -Math.cos(A) * reach)], fan);
      const cs = 9;
      const [cx, cy] = C;
      layer.floor.append(svg("path", { d: `M${cx - cs},${cy} L${cx + cs},${cy} M${cx},${cy - cs} L${cx},${cy + cs}`, style: { stroke: "var(--ink)", "stroke-width": 1.6 } }));
      layer.floor.append(svg("circle", { cx, cy, r: 3.2, style: { fill: "var(--ink)" } }));
      const head9 = (end, from, h = 9) => {
        const ang = Math.atan2(end[1] - from[1], end[0] - from[0]);
        return svg("path", { d: `M${end[0]},${end[1]} L${end[0] - h * Math.cos(ang - 0.38)},${end[1] - h * Math.sin(ang - 0.38)} L${end[0] - h * Math.cos(ang + 0.38)},${end[1] - h * Math.sin(ang + 0.38)} Z`, style: { fill: "var(--blue)" } });
      };
      const radius = (r, a) => {
        const end = flat(r * Math.sin(a), -r * Math.cos(a));
        poly(layer.floor, [C, end], { stroke: "var(--blue)", "stroke-width": 1.3 });
        layer.floor.append(head9(end, C));
        return end;
      };
      const aE = A * 0.8, aN = A * 0.2;
      const endE = radius(m.Re, aE);
      const endN = m.mode === "cannot" ? null : radius(m.rConc, aN);
      const outerR = Math.max(m.Re + m.odE / 2, m.rConc + m.odN / 2) + 2.2;
      const innerR = Math.min(m.Re - m.odE / 2, m.rConc - m.odN / 2) - 1.2;
      const sq = [flat(0, -outerR), flat(0, -innerR)];
      poly(layer.floor, sq, { stroke: "var(--ink)", "stroke-width": 1.4, "stroke-dasharray": "6 4" });
      if (planNow) {
        poly(layer.floor, ex.pts.map((q) => flat(q[0], q[1])), { stroke: "var(--blue)", "stroke-width": 0.8, "stroke-dasharray": "10 3 2 3" });
      }

      // Pipes, nearer pieces over farther ones. The ghost is where the new pipe ends up.
      const pieces = [
        ...tubePieces(ex.pts, m.odE / 2, PIPE.existing, project, scale, "existing"),
        ...tubePieces(nw.pts, m.odN / 2, PIPE.fresh, project, scale, "new"),
      ];
      pieces.sort((a, b) => a.depth - b.depth);
      const pipeG = group(layer.pipes, {});
      if (ghost) {
        const gpts = ghost.pts.map((q) => flat(q[0], q[1]));
        poly(pipeG, gpts, { stroke: "var(--blue)", "stroke-width": m.odN * scale, opacity: 0.1, "stroke-linejoin": "round" });
        poly(pipeG, gpts, { stroke: "var(--blue)", "stroke-width": 1.1, "stroke-dasharray": "5 4", opacity: 0.85 });
      }
      for (const pc of pieces) pc.draw(pipeG);
      if (m.mode === "cannot") {
        const arc = [];
        for (let a = 0; a <= A + 1e-9; a += 2 * DEG) arc.push(flat(m.rConc * Math.sin(a), -m.rConc * Math.cos(a)));
        poly(pipeG, arc, { stroke: "var(--fail)", "stroke-width": m.odN * scale, opacity: 0.14, "stroke-linejoin": "round" });
        poly(pipeG, arc, { stroke: "var(--fail)", "stroke-width": 1.6, "stroke-dasharray": "6 4" });
      }
      // Marks on the new pipe: rings where the marker goes, the shot being made in amber.
      const hotShot = play.k === null ? -1 : Math.floor(play.k + 1e-9);
      if (m.mode === "segment") {
        for (const mk of nw.marks) ring(pipeG, mk.p, (mk.dirIn + mk.dirOut) / 2, m.odN / 2, project, { hot: mk.i === hotShot, wide: 3 });
      } else if (m.mode === "smooth") {
        const q = pointAt(nw.pts, m.middleAt);
        if (q) ring(pipeG, q.p, q.dir, m.odN / 2, project, { hot: play.k === 0, wide: 3 });
      }
      const sAt = pointAt(nw.pts, m.sNew);
      if (sAt && m.mode !== "cannot") ring(pipeG, sAt.p, sAt.dir, m.odN / 2, project, { wide: 1.4 });
      const head = nw.pts[0], next = nw.pts[1];
      const d0 = Math.atan2(next[1] - head[1], next[0] - head[0]);
      if (nw.broken || m.refLine) breakMark(pipeG, head, d0, m.odN / 2, project);
      else endFace(pipeG, head, d0 + Math.PI, m.odN / 2, PIPE.fresh, project, scale);
      const eh = ex.pts[0], en = ex.pts[1];
      breakMark(pipeG, eh, Math.atan2(en[1] - eh[1], en[0] - eh[0]), m.odE / 2, project);
      const legE = ex.pts[ex.pts.length - 1], legE0 = ex.pts[ex.pts.length - 2];
      breakMark(pipeG, legE, Math.atan2(legE[1] - legE0[1], legE[0] - legE0[0]), m.odE / 2, project);
      const tail = nw.pts[nw.pts.length - 1], tail0 = nw.pts[nw.pts.length - 2];
      endFace(pipeG, tail, Math.atan2(tail[1] - tail0[1], tail[0] - tail0[0]), m.odN / 2, PIPE.fresh, project, scale);

      if (thumb) return;
      // ---------- words in the view ----------
      // Each word has a list of spots around what it names. A spot must sit inside the view's box and clear of the
      // pipes and their rings, the drawn lines and the words already down; the construction fan is only avoided
      // when it can be. The spot a word had on the last picture is tried first and kept while it stays clear, so
      // words hold still as the view turns. With no clear spot a word is shortened, then left off, least needed
      // first; the shot numbers, the pipe names and the gap always go in, at the least crowded spot.
      const W = layer.words;
      const at = (p) => flat(p[0], p[1]);
      const box = { l: V.x + 6, r: V.x + V.w - 6, t: V.y + 4, b: V.y + V.h - (ctl ? (tall ? 74 : 64) : 4) };
      const solid = [], hard = [], soft = [];   // pipes; drawn lines; the construction fan
      const seg = (list, a, b, half) => list.push([a[0], a[1], b[0], b[1], half]);
      const line = (list, pts, half) => { for (let i = 1; i < pts.length; i++) seg(list, pts[i - 1], pts[i], half); };
      const dot = (list, p, half) => seg(list, p, p, half);
      // A pipe is everything within its radius of its centerline on screen, whichever way it is turned; its ends
      // carry an end face or a break, so they reach a radius further.
      const tube = (pts, r) => {
        const s = pts.map((q) => flat(q[0], q[1]));
        const half = r * scale + 3.5;
        if (s.length < 2) return;
        const ext = (a, b) => { const d = Math.hypot(a[0] - b[0], a[1] - b[1]) || 1; return [a[0] + ((a[0] - b[0]) / d) * r * scale, a[1] + ((a[1] - b[1]) / d) * r * scale]; };
        const own = [];
        line(own, [ext(s[0], s[1]), ...s, ext(s[s.length - 1], s[s.length - 2])], half);
        solid.push(...own);
        return own;
      };
      const tubeE = tube(ex.pts, m.odE / 2) || [];
      const tubeN = tube(nw.pts, m.odN / 2) || [];
      if (ghost) tube(ghost.pts, m.odN / 2);
      if (m.mode === "cannot") {
        const arc = [];
        for (let a = 0; a <= A + 1e-9; a += 3 * DEG) arc.push([m.rConc * Math.sin(a), -m.rConc * Math.cos(a)]);
        tube(arc, m.odN / 2);
      }
      seg(hard, C, endE, 3); dot(hard, endE, 7);
      if (endN) { seg(hard, C, endN, 3); dot(hard, endN, 7); }
      seg(hard, sq[0], sq[1], 2.5);
      dot(hard, C, 10);
      if (m.mode === "segment") {
        for (const mk of paths.finished.marks) {
          const a = Math.atan2(mk.p[1], mk.p[0]);
          seg(hard, C, flat(Math.cos(a) * reach, Math.sin(a) * reach), 2);
        }
      }
      seg(hard, C, flat(0, -reach), 2);
      seg(hard, C, flat(Math.sin(A) * reach, -Math.cos(A) * reach), 2);

      // The gap on the leading straight, held all the way: an arrow on each wall, from outside. Drawn before the
      // words so they keep off it.
      const lead = Math.min(ex.pts[0][0], nw.pts[0][0]);
      const gx = lead * 0.32;
      const wallE = -m.Re + (inner ? 1 : -1) * m.odE / 2;
      const wallN = -m.rConc + (inner ? -1 : 1) * m.odN / 2;
      const gap = Number(m.inputs.gap_in);
      const gA = flat(gx, wallE), gB = flat(gx, wallN);
      const gDir = Math.atan2(gB[1] - gA[1], gB[0] - gA[0]);
      if (gap > 0) {
        const outA = [gA[0] - Math.cos(gDir) * 18, gA[1] - Math.sin(gDir) * 18];
        const outB = [gB[0] + Math.cos(gDir) * 18, gB[1] + Math.sin(gDir) * 18];
        poly(W, [outA, gA], { stroke: "var(--blue)", "stroke-width": 1.3 });
        poly(W, [outB, gB], { stroke: "var(--blue)", "stroke-width": 1.3 });
        W.append(head9(gA, outA, 8), head9(gB, outB, 8));
        seg(hard, outA, gA, 3); seg(hard, outB, gB, 3); dot(hard, gA, 5); dot(hard, gB, 5);
      }

      // Distance from a segment (or a point) to a box; 0 when they cross.
      const inBox = (x, y, q) => x >= q.l && x <= q.r && y >= q.t && y <= q.b;
      const ptSeg = (px, py, ax, ay, bx, by) => {
        const dx = bx - ax, dy = by - ay, L2 = dx * dx + dy * dy;
        const t = L2 ? Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / L2)) : 0;
        return Math.hypot(px - (ax + t * dx), py - (ay + t * dy));
      };
      const cross = (a, b, c, d) => {
        const o = (p, q, r) => Math.sign((q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]));
        return o(a, b, c) !== o(a, b, d) && o(c, d, a) !== o(c, d, b);
      };
      const segDist = (s, q) => {
        const [ax, ay, bx, by] = s;
        if (Math.max(ax, bx) + s[4] < q.l || Math.min(ax, bx) - s[4] > q.r || Math.max(ay, by) + s[4] < q.t || Math.min(ay, by) - s[4] > q.b) return Infinity;
        if (inBox(ax, ay, q) || inBox(bx, by, q)) return 0;
        const cs = [[q.l, q.t], [q.r, q.t], [q.r, q.b], [q.l, q.b]];
        for (let i = 0; i < 4; i++) if (cross([ax, ay], [bx, by], cs[i], cs[(i + 1) % 4])) return 0;
        let d = Infinity;
        for (const c of cs) d = Math.min(d, ptSeg(c[0], c[1], ax, ay, bx, by));
        for (const [px, py] of [[ax, ay], [bx, by]]) d = Math.min(d, Math.hypot(Math.max(q.l - px, 0, px - q.r), Math.max(q.t - py, 0, py - q.b)));
        return d;
      };
      const hits = (list, q) => list.reduce((n, s) => n + (segDist(s, q) < s[4] ? 1 : 0), 0);
      // The leader from a name's box to the nearest point on its own pipe's centreline.
      const pointer = (list, q) => {
        let hit = null, far = Infinity;
        for (const sg of list) {
          const [ax, ay, bx, by] = sg, dx = bx - ax, dy = by - ay, L2 = dx * dx + dy * dy || 1;
          const t = Math.max(0, Math.min(1, ((q.cx - ax) * dx + (q.cy - ay) * dy) / L2));
          const x = ax + t * dx, y = ay + t * dy, d = Math.hypot(x - q.cx, y - q.cy);
          if (d < far) { far = d; hit = [x, y]; }
        }
        if (!hit) return null;
        const from = [Math.max(q.l, Math.min(q.r, hit[0])), Math.max(q.t, Math.min(q.b, hit[1]))];
        return [from[0], from[1], hit[0], hit[1], 1];
      };
      // How far a word's box sits from the outside of a pipe.
      const offPipe = (list, q) => {
        const pts = [[q.cx, q.cy], [q.l, q.t], [q.r, q.t], [q.r, q.b], [q.l, q.b], [q.cx, q.t], [q.cx, q.b], [q.l, q.cy], [q.r, q.cy]];
        let d = Infinity;
        for (const sg of list) for (const [x, y] of pts) d = Math.min(d, ptSeg(x, y, sg[0], sg[1], sg[2], sg[3]) - sg[4]);
        return d;
      };
      const over = (a, b) => a.l < b.r && b.l < a.r && a.t < b.b && b.t < a.b;
      const words = [];       // boxes of the words down so far
      const crowded = [];     // words that had no clear spot and went in at the least crowded one
      const width = (text, size, cls) => {
        let w = 0;
        const n = label(W, text, { x: 0, y: 0, size, cls });
        try { w = n.getComputedTextLength && n.isConnected ? n.getComputedTextLength() : 0; } catch { w = 0; }
        n.remove();
        return w || String(text).length * size * 0.56;
      };
      // A box of w x h whose nearest edge is d from p along the unit direction u, kept inside the view's box.
      const boxAt = (p, u, d, w, h) => {
        const reach2 = Math.abs(u[0]) * w / 2 + Math.abs(u[1]) * h / 2;
        let cx = p[0] + u[0] * (d + reach2), cy = p[1] + u[1] * (d + reach2);
        cx = Math.max(box.l + w / 2, Math.min(box.r - w / 2, cx));
        cy = Math.max(box.t + h / 2, Math.min(box.b - h / 2, cy));
        return { l: cx - w / 2, r: cx + w / 2, t: cy - h / 2, b: cy + h / 2, cx, cy };
      };
      const ring8 = (start, n = 12) => Array.from({ length: n }, (_, i) => {
        const k = i === 0 ? 0 : (i % 2 ? 1 : -1) * Math.ceil(i / 2);
        const a = start + (k * 2 * Math.PI) / n;
        return [Math.cos(a), Math.sin(a)];
      });
      // spots: [{ id, p, u, d }]. texts: the words, then shorter forms. Returns the placed node or null.
      // A word's forms: the words, then shorter ones; a form may carry its own size. A spot far from what it names
      // gets a thin leader back to it (leader: the distance past which one is drawn, and where it starts).
      const put = (key, texts, spots, { size = F.note, cls = "t-note", must = false, halo = 4, leader = null, linesSoft = false, names = null } = {}) => {
        const forms = texts.map((t) => (typeof t === "string" ? { t, size } : { size, ...t }));
        const kept = memory.get(key);
        let best = null;
        for (let vi = 0; vi < forms.length; vi++) {
          const fs = forms[vi].size, h = fs * 1.05;
          const w = width(forms[vi].t, fs, cls) + 4;
          const order = kept && kept.v === vi ? [...spots.filter((s) => s.id === kept.id), ...spots] : spots;
          let firm = null;
          let rank = 0;
          for (const s of order) {
            rank += 1;
            const q = boxAt(s.p, s.u, s.d, w, h);
            let lead = null;
            if (leader && (s.lead ?? s.d > leader.from)) {
              const st = s.leadStart ?? leader.start;
              const a0 = [s.p[0] + s.u[0] * st, s.p[1] + s.u[1] * st];
              const a1 = [Math.max(q.l, Math.min(q.r, a0[0])), Math.max(q.t, Math.min(q.b, a0[1]))];
              lead = [a0[0], a0[1], a1[0], a1[1], 1];
            }
            // Lines are tested against the box grown a little, as the glyphs reach past the measured box.
            const qq = { l: q.l - 1.5, r: q.r + 1.5, t: q.t - 1.5, b: q.b + 1.5, cx: q.cx, cy: q.cy };
            const worst = hits(solid, qq) + words.filter((b) => over(b, q)).length + (lead ? words.filter((b) => segDist(lead, b) < 2).length : 0);
            const lined = hits(hard, qq);
            // A pipe's name sits nearer that pipe than the other one, so it cannot be read as naming the other.
            const misread = names && offPipe(names.other, q) + 2 < offPipe(names.own, q) ? 1 : 0;
            const point = misread ? pointer(names.own, q) : null;
            const pointCross = point ? words.filter((b) => segDist(point, b) < 2).length : 0;
            const bad = worst + pointCross + (linesSoft ? 0 : lined);
            let leadCross = 0;
            if (lead) for (let i = 1; i < 6; i++) {
              const x = lead[0] + ((lead[2] - lead[0]) * i) / 6, y = lead[1] + ((lead[3] - lead[1]) * i) / 6;
              leadCross += hits(solid, { l: x, r: x, t: y, b: y }) ? 1 : 0;
            }
            // When its last spot is no longer clear, a word moves to the nearest clear one rather than across the drawing.
            const drift = kept ? Math.hypot(q.cx - kept.at[0], q.cy - kept.at[1]) * 0.12 : rank * 0.05;
            const fuzz = hits(soft, q) + (linesSoft ? lined * 3 : 0) + (lead ? 4 + leadCross * 6 : 0) + misread * 12 + drift;
            const here = { q, s, vi, lead, fuzz, misread, point };
            if (!bad && !misread && kept && kept.v === vi && s.id === kept.id) { firm = here; break; }
            if (!bad && (!firm || fuzz < firm.fuzz)) firm = here;
            if (firm && !kept && firm.fuzz < 0.06) break;
            const cost = worst * 1000 + bad * 100 + fuzz;
            if (must && (!best || cost < best.cost)) best = { ...here, cost };
          }
          if (firm) { best = firm; break; }
        }
        if (!best) { memory.delete(key); return null; }
        if (best.cost !== undefined || best.misread) crowded.push(best.misread ? `${key}:misread` : key);
        memory.set(key, { v: best.vi, id: best.s.id, at: [best.q.cx, best.q.cy] });
        words.push(best.q);
        // A word and the leader that points from it are one part, so neither counts as crossing the other.
        const G = best.lead || best.point ? group(W, { class: "own" }) : W;
        if (best.lead) {
          const [x1, y1, x2, y2] = best.lead;
          poly(G, [[x1, y1], [x2, y2]], { stroke: "var(--ink-2)", "stroke-width": 0.9 });
          seg(hard, [x1, y1], [x2, y2], 1.5);
        }
        // A name that had to sit nearer the other pipe points at its own with a leader ending in a dot on it.
        if (best.point) {
          const [x1, y1, x2, y2] = best.point;
          poly(G, [[x1, y1], [x2, y2]], { stroke: "var(--ink-2)", "stroke-width": 0.9 });
          G.append(svg("circle", { cx: x2, cy: y2, r: 2.2, style: { fill: "var(--ink)", stroke: "var(--sheet)", "stroke-width": "1px" } }));
          seg(hard, [x1, y1], [x2, y2], 1.5);
        }
        const fs = forms[best.vi].size;
        const n = label(G, forms[best.vi].t, { x: best.q.cx, y: best.q.cy + fs * 0.36, size: fs, anchor: "middle", cls });
        if (n.style) { n.style.setProperty("paint-order", "stroke"); n.style.setProperty("stroke", "var(--sheet)"); n.style.setProperty("stroke-width", `${halo}px`); n.style.setProperty("stroke-linejoin", "round"); }
        return n;
      };
      // The two lines along the top of the view are fixed.
      const top = V.y + 24;
      let status = "";
      const clearWords = shown(m.clear).replace(/^yes, touching: /, "touching, ").replace(/^yes, /, "");
      if (m.mode === "cannot") status = `It cannot follow: it would need ${m.needText ? `R ${shown(m.needText + '"')}` : "a radius under the minimum"}.`;
      else if (m.mode === "segment") {
        if (play.k === null) status = `Bent: ${m.shots} shots of ${m.degText}°.${m.clear ? ` Pipes clear: ${clearWords}.` : ""}`;
        else {
          const nxt = m.marks[Math.min(m.marks.length - 1, Math.floor(play.k + 1e-9))];
          status = `Shot ${Math.floor(play.k + 1e-9) + 1} of ${m.shots}: centre-of-bend mark on ${nxt.text}, bend ${m.degText}°.`;
        }
      } else if (m.mode === "smooth") status = play.k === 0 ? `One shot: centre-of-bend mark on ${m.middle}.` : `One shot on the shoe, middle of the bend at ${m.middle}.`;
      else status = play.k === 0 ? `Heat it and lay it on a form cut to ${m.rNewText}.` : `Heat-bent on ${article(m.rNewText)} form.`;
      const fixed = (text, y, size, cls) => {
        const n = label(W, text, { x: V.x + 14, y, size, cls, max: V.w - 28 });
        if (n.style) { n.style.setProperty("paint-order", "stroke"); n.style.setProperty("stroke", "var(--sheet)"); n.style.setProperty("stroke-width", "4px"); n.style.setProperty("stroke-linejoin", "round"); }
        words.push({ l: V.x + 10, r: V.x + 14 + Math.min(V.w - 28, width(text, size, cls)) + 4, t: y - size, b: y + size * 0.3 });
        return n;
      };
      // On the phone the status wraps to two lines rather than shrinking.
      const said = tall ? wrap(status, 41).slice(0, 3) : [status];
      said.forEach((t, i) => fixed(t, top + i * (F.val + 4), F.val, "t-val"));
      fixed(planNow ? "Plan, looking straight down, to scale" : "Drag to turn it · plan to scale, shown in 3D", top + (said.length - 1) * (F.val + 4) + 20, small(0.5), "t-note");

      // Spots beside a pipe's lead straight: along it, off either side of its drawn edge, then up and down.
      const along = (py, r, other, xs, prefer) => {
        const out = [];
        for (const f of xs) {
          const x = lead * f;
          const p = flat(x, py), p2 = flat(x + 1, py);
          const len = Math.hypot(p2[0] - p[0], p2[1] - p[1]) || 1;
          const t = [(p2[0] - p[0]) / len, (p2[1] - p[1]) / len];
          let n = [-t[1], t[0]];
          const po = flat(x, other.py);
          // The free side is the one away from the other pipe.
          if ((po[0] - p[0]) * n[0] + (po[1] - p[1]) * n[1] > 0) n = [-n[0], -n[1]];
          const dirs = prefer === "far" ? [[n, p, r], [[-n[0], -n[1]], po, other.r]] : [[n, p, r]];
          dirs.forEach(([u, q, rr], j) => out.push({ id: `${f}:${j}`, p: q, u, d: rr * scale + 7 }));
          out.push({ id: `${f}:up`, p, u: [0, -1], d: r * scale + 7 }, { id: `${f}:dn`, p, u: [0, 1], d: r * scale + 7 });
        }
        return out;
      };
      // Then anywhere along the pipe, for a view that turns the lead straight end on.
      const anywhere = (pts, r, tag) => {
        const out = [];
        const total = pts[pts.length - 1][2] - pts[0][2];
        for (let i = 0; i <= 10; i++) {
          const q = pointAt(pts, pts[0][2] + (total * i) / 10);
          if (!q) continue;
          const p = flat(q.p[0], q.p[1]);
          ring8(0, 8).forEach((u, j) => out.push({ id: `${tag}${i}:${j}`, p, u, d: r * scale + 7 }));
        }
        return out;
      };
      const xs = [0.72, 0.6, 0.84, 0.48, 0.94, 0.36];
      const pE = { py: -m.Re, r: m.odE / 2 }, pN = { py: -m.rConc, r: m.odN / 2 };
      const nameSize = F.note + 0.5;
      const nameNew = put("name-new", [`New ${m.nSizes}`, `New ${m.inputs.new_trade_size}″`],
        [...along(pN.py, pN.r, pE, xs, "far"), ...anywhere(nw.pts, pN.r, "n")], { size: nameSize, cls: "t-name", must: true, names: { own: tubeN, other: tubeE } });
      put("name-old", [`Existing ${m.eSizes}`, `Existing ${m.inputs.existing_trade_size}″`],
        [...along(pE.py, pE.r, pN, xs, "far"), ...anywhere(ex.pts, pE.r, "e")], { size: nameSize, cls: "t-name", must: true, names: { own: tubeE, other: tubeN } });

      // The gap: between the arrows when it is wide enough, else by an arrow, outside either pipe.
      const gapWords = (m.clear.match(/((?:under )?[\d\-/]+)" (?:gap )?(?:on the straights|all the way around|all the way through)/) || [])[1];
      const gText = `${gapWords ? shown(gapWords + '"') : `${num(gap, { digits: 3 })}″`} gap`;
      const gMid = [(gA[0] + gB[0]) / 2, (gA[1] + gB[1]) / 2];
      const gSpots = [{ id: "mid", p: gMid, u: [0, 0], d: 0 }];
      [0, 0.12, -0.12, 0.25, -0.25].forEach((df) => {
        const f = 0.32 + df;
        for (const [pp, oo] of [[pE, pN], [pN, pE]]) along(pp.py, pp.r, oo, [f], "near").forEach((s) => gSpots.push({ ...s, id: `${pp === pE ? "e" : "n"}${s.id}` }));
      });
      // Failing those, further out on a thin leader back to the middle of the gap.
      [22, 36, 52, 70, 90, 115].forEach((d, k) => ring8(0, 16).forEach((u, j) => gSpots.push({ id: `far${k}:${j}`, p: gMid, u, d, lead: true })));
      put("gap", [gText], gSpots, { size: F.val, cls: "dim-text", must: true, leader: { from: Infinity, start: 2 } });

      // Shot numbers beside their rings, on the free side of the new pipe first.
      const hotShot2 = play.k === null ? -1 : Math.floor(play.k + 1e-9);
      if (m.mode === "segment") {
        for (const mk of nw.marks) {
          const dirm = (mk.dirIn + mk.dirOut) / 2;
          const nn = [-Math.sin(dirm), Math.cos(dirm)];
          const sgn = inner ? 1 : -1;
          const pq = at(mk.p);
          const qq = flat(mk.p[0] + nn[0] * sgn, mk.p[1] + nn[1] * sgn);
          const a = Math.atan2(qq[1] - pq[1], qq[0] - pq[0]);
          const rr = (m.odN / 2) * scale;
          const spots = [];
          // At the far end of its own line in the fan first: the line from the centre leads to the number.
          const fm = paths.finished.marks[mk.i];
          if (fm) {
            const af = Math.atan2(fm.p[1], fm.p[0]);
            const end = flat(Math.cos(af) * reach, Math.sin(af) * reach);
            const len = Math.hypot(end[0] - C[0], end[1] - C[1]);
            if (len > 1) {
              const u0 = Math.atan2(end[1] - C[1], end[0] - C[0]);
              [0, 0.35, -0.35, 0.7, -0.7].forEach((t, j) => [3, 10].forEach((d, k) => spots.push({ id: `fan${k}:${j}`, p: end, u: [Math.cos(u0 + t), Math.sin(u0 + t)], d, lead: false })));
              // Further out on the same line, where the fan has spread: a thin leader carries the line on.
              [16, 28, 42, 58].forEach((d, k) => [0, 0.2, -0.2].forEach((t, j) => spots.push({ id: `fanl${k}:${j}`, p: end, u: [Math.cos(u0 + t), Math.sin(u0 + t)], d, lead: true, leadStart: 1 })));
            }
          }
          // Then out from the ring, near then far on a leader, then turning away from straight out.
          ring8(a, 16).forEach((u, j) => [6, 16, 28, 42, 58, 76, 96].forEach((d, k) => spots.push({ id: `${k}:${j}`, p: pq, u, d: rr + d })));
          const big = tall ? 17 : 16;
          put(`shot${mk.i}`, [String(mk.i + 1), { t: String(mk.i + 1), size: tall ? 16 : big - 3 }], spots,
            { size: big, cls: mk.i === hotShot2 ? "t-val" : "t-note", must: true, halo: 3, leader: { from: rr + 17, start: rr + 2 } });
        }
      }
      // What it would need, when it cannot follow.
      if (m.mode === "cannot" && m.needText) {
        const am = flat(Math.sin(A / 2) * m.rConc * 0.55, -Math.cos(A / 2) * m.rConc * 0.55);
        put("need", [`would need R ${shown(m.needText + '"')}`, `needs R ${shown(m.needText + '"')}`], [{ id: "c", p: am, u: [0, 0], d: 0 }, ...[4, 16, 30, 46].flatMap((d, k) => ring8(-Math.PI / 2, 12).map((u, j) => ({ id: `r${k}:${j}`, p: am, u, d })))],
          { cls: "t-val", must: true });
      }
      // Tightest point, or where they hit: beyond the outer pipe at the middle of the bend.
      const midAt = (paths.finished.marks.length ? paths.finished.marks[Math.floor((paths.finished.marks.length - 1) / 2)].p : null);
      const outerMid = flat(Math.sin(A / 2) * (outerR + 0.6), -Math.cos(A / 2) * (outerR + 0.6));
      const radial = Math.atan2(outerMid[1] - C[1], outerMid[0] - C[0]);
      const callSpots = [];
      ring8(radial, 12).forEach((u, j) => [6, 18, 32, 48, 66, 86].forEach((d, k) => callSpots.push({ id: `c${k}:${j}`, p: outerMid, u, d })));
      if (m.clear && /at the tightest/.test(m.clear) && play.k === null && midAt) {
        const tight = (m.clear.match(/((?:under )?[\d\-/]+)" at the tightest/) || [])[1];
        put("call", [`${shown(tight + '"')} at the shot corners`, `${shown(tight + '"')} at corners`], callSpots, { cls: "dim-text", leader: { from: 12, start: 0 } });
      } else if (/hit/.test(m.clear) && play.k === null) {
        const hit = (m.checks.find((c) => /clear/i.test(c.name) && c.state === "fail") || {}).detail || "";
        const into = (hit.match(/([\d\-/]+)" into each other/) || [])[1];
        put("call", [`They hit${into ? `, ${shown(into + '"')} into each other` : ""}`, "They hit"], callSpots, { cls: "t-val", leader: { from: 12, start: 0 } });
      }
      // Radii, beside their lines.
      const rSpots = (end, side) => {
        const out = [];
        const a = Math.atan2(end[1] - C[1], end[0] - C[0]);
        const n = [Math.cos(a + Math.PI / 2) * side, Math.sin(a + Math.PI / 2) * side];
        for (const f of [0.5, 0.38, 0.62, 0.26, 0.74]) {
          const p = [C[0] + (end[0] - C[0]) * f, C[1] + (end[1] - C[1]) * f];
          out.push({ id: `${f}+`, p, u: n, d: 4 }, { id: `${f}-`, p, u: [-n[0], -n[1]], d: 4 });
        }
        return out;
      };
      put("rE", [`R ${m.ReText}`], rSpots(endE, -1), { size: F.val, cls: "t-val" });
      if (endN) put("rN", [`R ${m.rNewText}`], rSpots(endN, 1), { size: F.val, cls: "dim-text" });
      // The start, squared across: beyond the outer pipe, then either end of its line.
      const sqU = (() => { const d = Math.hypot(sq[0][0] - sq[1][0], sq[0][1] - sq[1][1]) || 1; return [(sq[0][0] - sq[1][0]) / d, (sq[0][1] - sq[1][1]) / d]; })();
      const sqA = Math.atan2(sqU[1], sqU[0]);
      put("start", [m.refLine ? "Start line, square across" : `Start ${m.startShown}, square across`, m.refLine ? "Start line" : `Start ${m.startShown}`],
        [...ring8(sqA, 12).map((u, j) => ({ id: `o${j}`, p: sq[0], u, d: 4 })), ...ring8(sqA + Math.PI, 12).map((u, j) => ({ id: `i${j}`, p: sq[1], u, d: 4 }))]);
      // The shared centre, on the side away from the pipes.
      const midDir = flat(Math.sin(A / 2), -Math.cos(A / 2));
      const away = Math.atan2(C[1] - midDir[1], C[0] - midDir[0]);
      put("centre", ["Same centre"], ring8(away, 12).map((u, j) => ({ id: `c${j}`, p: C, u, d: 11 })), { cls: "t-val" });
      // Last, the note on the new pipe's end, close by its name.
      if (!m.refLine && nameNew) {
        const q = { x: Number(nameNew.getAttribute("x")), y: Number(nameNew.getAttribute("y")) };
        const nt = nw.broken ? ["its end, tape 0, is past the break", "tape 0 is past the break"] : ["its end is tape 0"];
        put("note", nt, [{ id: "dn", p: [q.x, q.y + 2], u: [0, 1], d: 2 }, { id: "up", p: [q.x, q.y - nameSize], u: [0, -1], d: 2 }]);
      }
      W.setAttribute("data-crowded", crowded.join(" "));
      // Controls: the count and the plan button's words follow the view.
      if (ctl) {
        const stepping = m.mode === "segment" || m.mode === "smooth" || m.mode === "form";
        for (const b of [ctl.back, ctl.fwd, ctl.play]) b.g.setAttribute("visibility", stepping ? "visible" : "hidden");
        const kk = play.k === null ? play.n : Math.floor(play.k + 1e-9);
        // The phone has room for the count only; the status line along the top says the rest.
        setLabel(ctl.count, !stepping ? "" : m.mode === "segment" ? (tall ? `${kk} of ${play.n}` : `${kk} of ${play.n} shots made`) : kk ? "Bent" : tall ? "Straight" : "Straight, marked");
        ctl.plan.set(planNow ? "3D view" : "Plan view", planNow ? "Turn the view back to 3D" : "Show the plan, looking straight down");
        ctl.play.set(play.playing ? "Bending…" : "Bend it");
      }
    }

    function pointAt(pts, d) {
      for (let i = 1; i < pts.length; i++) {
        if (d <= pts[i][2] + 1e-9) {
          const a = pts[i - 1], b = pts[i];
          const t = b[2] - a[2] ? (d - a[2]) / (b[2] - a[2]) : 0;
          return { p: [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t], dir: Math.atan2(b[1] - a[1], b[0] - a[0]) };
        }
      }
      return null;
    }

    // ---------- the panel: what goes on the pipe, big enough to read at arm's length ----------
    function drawPanel() {
      clear(layer.panel);
      if (thumb || !model) return;
      const m = model;
      const P = L.panel;
      const g = layer.panel;
      let y = P.y + (tall ? 14 : 18);
      const x = P.x;
      label(g, m.mode === "cannot" ? "It cannot follow this bend" : "Mark the new pipe", { x, y, size: F.name, cls: "t-name", max: P.w });
      y += tall ? 12 : 16;
      const big = (text, size, unit) => {
        y += size * 0.95;
        const t = bigFraction(g, text, { x, y, size });
        let w = 0;
        try { w = t.getComputedTextLength ? t.getComputedTextLength() : 0; } catch { w = 0; }
        if (!w) w = String(text).length * size * 0.5;
        if (unit) label(g, unit, { x: x + w + 10, y, size: F.mid * 0.72, cls: "t-val", max: Math.max(40, P.w - w - 10) });
        y += size * 0.22;
      };
      const one = (text, o = {}) => { y += (o.size || F.val) * 1.45; return label(g, text, { x, y, size: o.size || F.val, cls: o.cls || "t-val", max: P.w }); };
      // On the phone a line of readings breaks at its dots instead of shrinking.
      const line = (text, o = {}) => {
        if (!tall) return one(text, o);
        const per = Math.floor(P.w / ((o.size || F.val) * 0.56));
        const parts = String(text).split(" · ");
        const rows = [];
        for (const t of parts) if (rows.length && (rows[rows.length - 1] + " · " + t).length <= per) rows[rows.length - 1] += " · " + t; else rows.push(t);
        let n = null;
        rows.forEach((t, i) => { n = one(i ? t.charAt(0).toUpperCase() + t.slice(1) : t, o); });
        return n;
      };
      if (m.mode === "offset") {
        wrap(shown(m.head), tall ? 40 : 36).forEach((t) => line(t));
        return;
      }
      if (m.mode === "cannot") {
        const plain = shown(m.headPlain.replace(/^NO, /, ""));
        const said = plain.charAt(0).toUpperCase() + plain.slice(1);
        if (tall) {
          // The phone gives the verdict sentence in figures' size and the way out in note size.
          const k = said.indexOf(". ");
          const head = k < 0 ? said : said.slice(0, k + 1), rest = k < 0 ? "" : said.slice(k + 2);
          wrap(head, 40).forEach((t) => one(t));
          wrap(rest, 48).forEach((t) => one(t, { cls: "t-note", size: F.note }));
        } else {
          const lines = wrap(said, 38);
          lines.forEach((t, i) => line(t, { cls: i ? "t-note" : "t-val" }));
        }
      } else if (m.mode === "segment") {
        if (tall) {
          y += F.big * 0.9;
          label(g, `${m.shots} shots of ${m.degText}°`, { x, y, size: F.big * 0.86, cls: "t-big", max: P.w });
          y += 8;
          const half = x + P.w * 0.5;
          label(g, "apart", { x, y: y + 14, size: F.note, cls: "t-note" });
          label(g, m.refLine ? "first, past the start line" : "first mark, from the end", { x: half, y: y + 14, size: F.note, cls: "t-note", max: P.w / 2 });
          y += 14 + F.big * 0.9;
          bigFraction(g, m.apart, { x, y, size: F.big * 0.86 });
          bigFraction(g, m.marks[0].text, { x: half, y, size: F.big * 0.86 });
          y += 4;
          line(`${m.startWords} · last ${m.marks[m.marks.length - 1].text} · end ${m.endText} · radius ${m.rNewText}`, { cls: "t-note", size: F.note });
        } else {
          y += F.big * 0.95;
          label(g, `${m.shots} shots of ${m.degText}°`, { x, y, size: F.big, cls: "t-big", max: P.w });
          y += F.big * 0.25;
          big(m.apart, F.big, "apart");
          y += 10;
          label(g, "First mark", { x, y: y + 14, size: F.note, cls: "t-note" });
          y += 14;
          big(m.marks[0].text, F.mid * 1.25, m.refLine ? "past the start line" : "from the end");
          line(`${m.startWords} · last ${m.marks[m.marks.length - 1].text} · end ${m.endText}`, { size: F.note + 0.5 });
          line(`Centerline radius ${m.rNewText}, on the same centre as the existing ${m.ReText}`, { cls: "t-note", size: F.note });
        }
      } else if (m.mode === "smooth") {
        y += F.mid * 1.1;
        label(g, m.shoeText ? `One shot on ${article(m.shoeText)} shoe` : "One shot", { x, y, size: F.mid, cls: "t-big", max: P.w });
        label(g, "Centre-of-bend mark at", { x, y: y + 22, size: F.note, cls: "t-note" });
        y += 22;
        big(m.middle, F.big, m.refLine ? "past the start line" : "from the end");
        line(`${m.startWords} · end of bend ${m.endText} · radius ${m.rNewText}`, { size: F.note + 0.5 });
      } else {
        y += F.mid * 1.1;
        label(g, "Heat-bend on a form", { x, y, size: F.mid, cls: "t-big", max: P.w });
        big(m.rNewText, F.big, "centerline radius");
        line(`${m.startWords} · end of bend ${m.endText}`, { size: F.note + 0.5 });
      }
      if (tall) return;
      // The tool's checks, each with its shape and word.
      y += 18;
      for (const c of m.checks) {
        y += 24;
        stateShape(g, c.state, { x: x + 9, y: y - 5, size: 17 });
        label(g, c.name, { x: x + 26, y, size: F.note, cls: "t-val", max: P.w - 26 });
      }
      const extra = [m.back ? `Back of the 90 lands at ${m.back}` : "", m.gain ? `gain ${m.gain}` : ""].filter(Boolean).join(" · ");
      if (extra && m.mode !== "cannot") line(extra, { cls: "t-note", size: F.note });
    }

    // ---------- the tape: the marks laid out on the straight pipe before it is bent ----------
    function drawTape() {
      clear(layer.tape);
      if (thumb || !model || model.mode === "offset") return;
      if (model.mode === "cannot") {
        const T = L.tape;
        const none = "No marks to lay out: at this gap the new pipe cannot follow the bend.";
        if (T.dir === "row") label(layer.tape, none, { x: T.x + T.w / 2, y: T.y + 30, size: F.val, anchor: "middle", cls: "t-val", max: T.w });
        else wrap(none, 40).forEach((t, i) => label(layer.tape, t, { x: T.x, y: T.y + 30 + i * (F.val + 6), size: F.val, cls: "t-val", max: T.w }));
        return;
      }
      const m = model;
      const T = L.tape;
      const g = layer.tape;
      const row = T.dir === "row";
      const stops = [{ text: m.startShown, at: m.refLine ? 0 : m.sNew, kind: "start" }];
      if (m.mode === "segment") m.marks.forEach((mk, i) => stops.push({ text: mk.text, at: mk.at, kind: "shot", i }));
      if (m.mode === "smooth") stops.push({ text: m.middle, at: m.middleAt, kind: "middle" });
      if (m.end !== null) stops.push({ text: m.endText, at: m.end, kind: "end" });
      const lo = Math.floor(stops[0].at - 1), hi = Math.ceil(stops[stops.length - 1].at + 1);
      // The blade: along the bottom (wide) or down the left (tall), reading to the sixteenth.
      const len = row ? T.w : T.h;
      const blade = row ? { x: T.x, y: T.y + T.h - 30, w: T.w, h: 30 } : { x: T.x, y: T.y, w: 40, h: T.h };
      // The inch numbers: small on the wide tape, phone-sized down the tall one.
      const inchSize = row ? 11 : 16;
      if (!row) blade.w = 44;
      const ppi = len / (hi - lo);
      const at = (v) => (row ? blade.x : blade.y) + (v - lo) * ppi;
      g.append(svg("rect", { x: blade.x, y: blade.y, width: blade.w, height: blade.h, rx: 2, style: { fill: "color-mix(in srgb, var(--amber) 34%, #fff)", stroke: "color-mix(in srgb, var(--amber) 60%, var(--ink))", "stroke-width": 1 } }));
      const ticks = [];
      const every = [1, 2, 5, 10, 20].find((e) => ppi * e >= (row ? 24 : 22)) || 50;
      const step16 = ppi / 16 >= 2.2 ? 16 : ppi / 8 >= 2.2 ? 8 : ppi / 4 >= 2.2 ? 4 : 1;
      for (let i = lo * step16; i <= hi * step16; i++) {
        const v = i / step16;
        const p = at(v);
        const whole = i % step16 === 0, half = (i * 2) % step16 === 0, quarter = (i * 4) % step16 === 0;
        const tl = whole ? 14 : half ? 10 : quarter ? 7.5 : (i * 8) % step16 === 0 ? 5.5 : 3.8;
        ticks.push(row ? `M${p.toFixed(2)},${blade.y} l0,${tl}` : `M${blade.x + blade.w},${p.toFixed(2)} l${-tl},0`);
        if (whole && v % every === 0 && (row || p + inchSize <= blade.y + blade.h)) {
          g.append(svg("text", { x: row ? p + 2 : blade.x + 3, y: row ? blade.y + blade.h - 4 : p + inchSize, class: "t t-val", "font-size": inchSize, text: String(v), style: { fill: "var(--ink)" } }));
        }
      }
      g.append(svg("path", { d: ticks.join(" "), style: { stroke: "var(--ink)", "stroke-width": 0.9 } }));
      // The marks, with their readings in evenly spaced slots and a leader to where each one is.
      const hot = play.k === null ? -1 : Math.floor(play.k + 1e-9);
      const n = stops.length;
      const slotW = (len - 10) / n;
      stops.forEach((s, i) => {
        const p = at(s.at);
        const slot = (row ? T.x : T.y) + 5 + slotW * (i + 0.5);
        const isHot = s.kind === "shot" && s.i === hot;
        const ink = isHot ? "var(--amber)" : s.kind === "shot" || s.kind === "middle" ? "var(--ink)" : "var(--blue)";
        if (row) {
          const ty = T.y + 14, ly = T.y + 34;
          g.append(svg("path", { d: `M${p},${blade.y + 15} L${p},${blade.y - 2} L${slot},${ly} L${slot},${ly - 4}`, fill: "none", style: { stroke: ink, "stroke-width": isHot ? 3 : 1.4 } }));
          const name = s.kind === "start" ? "start" : s.kind === "end" ? "end" : s.kind === "middle" ? "middle" : String(s.i + 1);
          label(g, name, { x: slot, y: ty - 1, size: 11.5, anchor: "middle", cls: "t-note", max: slotW - 4 });
          label(g, s.text, { x: slot, y: ty + 14, size: F.tape, anchor: "middle", cls: isHot ? "t-big" : "t-val", max: slotW - 3 });
        } else {
          const lx = blade.x + blade.w + 34;
          g.append(svg("path", { d: `M${blade.x + blade.w - 6},${p} L${blade.x + blade.w + 4},${p} L${lx - 8},${slot} L${lx - 4},${slot}`, fill: "none", style: { stroke: ink, "stroke-width": isHot ? 3 : 1.4 } }));
          const name = s.kind === "start" ? "Start" : s.kind === "end" ? "End of bend" : s.kind === "middle" ? "Middle of the bend" : `Shot ${s.i + 1}`;
          label(g, name, { x: lx, y: slot + 5, size: F.tape - 1, cls: "t-note", max: 168 });
          label(g, s.text, { x: lx + 176, y: slot + 5, size: F.tape + 1, cls: isHot ? "t-big" : "t-val", max: T.x + T.w - lx - 176 });
        }
      });
      if (row) label(g, m.refLine ? "On the straight pipe, before bending: readings past the start line" : "On the straight pipe, before bending: tape hooked on the end of the new pipe",
        { x: T.x + T.w, y: T.y - 4, size: 12, anchor: "end", cls: "t-note", max: T.w });
      else label(g, m.refLine ? "Readings past the start line" : "Tape hooked on the end of the new pipe", { x: T.x, y: T.y - 8, size: F.note, cls: "t-note", max: T.w });
    }

    makeControls();
    makeCatcher();

    return (frame) => {
      const next = read(frame);
      const changed = !model || JSON.stringify(frame.inputs) !== JSON.stringify(model.inputs);
      model = next;
      if (changed) { stopPlay(); play.k = null; }
      if (next.mode !== "offset") {
        const finished = newPath(next, next.mode === "segment" ? next.marks.length : 1);
        next._length = finished.endD;
        paths = { existing: existingPath(next), finished: newPath(next, next.mode === "segment" ? next.marks.length : 1) };
        play.n = next.mode === "segment" ? next.marks.length : next.mode === "cannot" ? 0 : 1;
      } else { paths = null; play.n = 0; }
      drawView();
      drawPanel();
      drawTape();
      root.setAttribute("data-state", next.state);
    };
  },
};

// ---------- the home page's thumbnail ----------
// One bold subject and the card's figure, on the kit's shared frame (kit/thumb.js), with no other words.
import * as T from "../kit/thumb.js";

function thumbPicture(root, headline) {
  const t = T.frame(root), d = T.draw(t.art);
  // The existing bend and the new one inside it, both 90s around one centre, the new pipe marked for its shots.
  const cx = 270, cy = 18, R1 = 158, R2 = 112;
  const path = (R) => `M24 ${cy + R} L${cx} ${cy + R} A${R} ${R} 0 0 0 ${cx + R} ${cy}`;
  T.pipe(t.art, path(R1), 30);
  T.pipe(t.art, path(R2), 16, { fill: "color-mix(in srgb, var(--amber) 55%, #fff)" });
  const marks = T.group(t.art, {});
  return (f) => {
    T.clear(marks);
    const shots = T.n((String(T.maybe(f.result, ["answer", "matching bend"], "")).match(/(\d+) shots/) || [])[1]);
    for (let k = 0; k < shots; k++) {
      const a = (Math.PI / 2) * ((k + 0.5) / shots);
      const x = cx + Math.sin(a) * R2, y = cy + Math.cos(a) * R2;
      const ux = Math.sin(a), uy = Math.cos(a);
      T.draw(marks)("line", { x1: x - ux * 14, y1: y - uy * 14, x2: x + ux * 14, y2: y + uy * 14, style: { stroke: "var(--ink)", "stroke-width": 3 } });
    }
    const radius = String(T.maybe(f.result, ["answer", "new radius"], "")).match(/\(([\d.]+) in\)/);
    t.figure(radius ? `${radius[1]} in` : "", headline(f).state);
  };
}
