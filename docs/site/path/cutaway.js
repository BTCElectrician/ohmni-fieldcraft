// The building drawing: a section through a two-story building at dusk, with its one-line diagram drawn where the gear
// sits. building.js says what each piece is and what feeds it; this file only draws. Everything on the one-line carries
// data-k, the run it belongs to, named from the utility down, so building.js can light a path and dim the rest.

import { svg, group } from "../kit/stage.js";

// Offset an orthogonal polyline sideways by d, keeping rounded corners concentric with the original.
// Points are [x, y] or [x, y, r] where r rounds that corner. Returns SVG path data.
function offsetPath(pts, d) {
  const dir = (a, b) => { const dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy) || 1; return [dx / l, dy / l]; };
  const nrm = (v) => [-v[1], v[0]];
  const segs = pts.slice(1).map((p, i) => dir(pts[i], p));
  const out = [];
  pts.forEach((p, i) => {
    const a = segs[i - 1], b = segs[i];
    if (!a || !b) { const v = nrm(a || b); out.push({ x: p[0] + v[0] * d, y: p[1] + v[1] * d }); return; }
    const na = nrm(a), nb = nrm(b);
    const dot = a[0] * b[0] + a[1] * b[1];
    if (Math.abs(dot) > 0.99) { out.push({ x: p[0] + na[0] * d, y: p[1] + na[1] * d }); return; }
    const x = p[0] + (na[0] + nb[0]) * d, y = p[1] + (na[1] + nb[1]) * d;
    const turn = b[0] * na[0] + b[1] * na[1]; // +1 when the path turns toward the offset side
    const r = (p[2] || 0) ? Math.max(0, p[2] - turn * d) : 0;
    out.push({ x, y, r, a, b, sweep: a[0] * b[1] - a[1] * b[0] > 0 ? 1 : 0 });
  });
  let data = `M${f(out[0].x)} ${f(out[0].y)}`;
  for (const q of out.slice(1)) {
    if (q.r) {
      data += ` L${f(q.x - q.a[0] * q.r)} ${f(q.y - q.a[1] * q.r)} A${f(q.r)} ${f(q.r)} 0 0 ${q.sweep} ${f(q.x + q.b[0] * q.r)} ${f(q.y + q.b[1] * q.r)}`;
    } else data += ` L${f(q.x)} ${f(q.y)}`;
  }
  return data;
}
const f = (n) => Math.round(n * 100) / 100;

// An open-web steel joist seen from the side: top and bottom chords and the zigzag web.
function joist(x1, x2, y, depth = 22) {
  const n = Math.max(2, Math.round((x2 - x1 - 16) / 24)), step = (x2 - x1 - 16) / n;
  let d = `M${x1} ${y} H${x2} M${x1 + 8} ${y + depth} H${x2 - 8} M${x1} ${y} L${x1 + 8} ${y + depth} M${x2} ${y} L${x2 - 8} ${y + depth}`;
  for (let i = 0; i < n; i += 1) {
    const xa = x1 + 8 + i * step;
    d += ` M${f(xa)} ${y + depth} L${f(xa + step / 2)} ${y} L${f(xa + step)} ${y + depth}`;
  }
  return d;
}

const STRANDS = {
  mv: [],
  480: ["var(--p480-a)", "var(--p480-b)", "var(--p480-c)"],
  208: ["var(--p208-a)", "var(--p208-b)", "var(--p208-c)"],
  dc: ["var(--dc-pos)", "var(--dc-neg)"],
};

class Sheet {
  constructor(node) {
    this.defs = svg("defs", {});
    node.append(this.defs);
    for (const name of ["bg", "life", "base", "live", "eq", "lbl", "top"]) this[name] = group(node, { class: `l-${name}`, "aria-hidden": name === "top" ? undefined : "true" });
    this.k = "";
  }
  add(to, tag, attrs) { const n = svg(tag, attrs); to.append(n); return n; }
  gradient(id, stops) {
    const g = this.add(this.defs, "linearGradient", { id, x1: 0, y1: 0, x2: 0, y2: 1 });
    for (const [at, color, opacity] of stops) this.add(g, "stop", { offset: at, "stop-color": color, "stop-opacity": opacity ?? 1 });
  }

  // ----- the one-line -----
  // One feeder or circuit in its system's common colors, drawn from the end the power comes from.
  run(sys, pts) {
    const d = offsetPath(pts, 0), g = group(this.live, { class: `run sys-${sys}`, "data-k": this.k }), strands = STRANDS[sys], gap = sys === "dc" ? 1.9 : 2.8;
    this.add(this.base, "path", { d, class: "wire" });
    this.add(g, "path", { d, class: "flow", pathLength: 1 });
    this.add(g, "path", { d, class: "case" });
    strands.forEach((stroke, i) => this.add(g, "path", { d: offsetPath(pts, (i - (strands.length - 1) / 2) * gap), class: "strand", stroke }));
  }
  bus(x1, y1, x2, y2) {
    const t = 7, flat = y1 === y2;
    this.add(this.eq, "rect", { x: x1 - (flat ? 0 : t / 2), y: y1 - (flat ? t / 2 : 0), width: flat ? x2 - x1 : t, height: flat ? t : y2 - y1, class: "bus", "data-k": this.k });
  }
  g(x, y, rot = 0) { return group(this.eq, { class: "eq", "data-k": this.k, transform: `translate(${x} ${y})${rot ? ` rotate(${rot})` : ""}` }); }
  // A breaker: two terminals and the arc, on a line running through (x, y). o = "v" or "h".
  breaker(x, y, o = "v") {
    const g = this.g(x, y, o === "h" ? -90 : 0);
    this.add(g, "rect", { x: -6, y: -8, width: 12, height: 16, class: "cut" });
    this.add(g, "path", { d: "M0 -7 A7.5 7.5 0 0 1 0 7", class: "sym" });
    for (const cy of [-7, 7]) this.add(g, "circle", { cx: 0, cy, r: 1.9, class: "dot" });
  }
  fuse(x, y, o = "v") {
    const g = this.g(x, y, o === "h" ? -90 : 0);
    this.add(g, "rect", { x: -4, y: -9, width: 8, height: 18, class: "sym fill" });
    this.add(g, "line", { x1: 0, y1: -9, x2: 0, y2: 9, class: "sym" });
  }
  disconnect(x, y, o = "v") {
    const g = this.g(x, y, o === "h" ? -90 : 0);
    this.add(g, "rect", { x: -6, y: -8, width: 12, height: 16, class: "cut" });
    this.add(g, "line", { x1: 0, y1: 7, x2: 7, y2: -6, class: "sym" });
    for (const cy of [-7, 7]) this.add(g, "circle", { cx: 0, cy, r: 1.9, class: "dot" });
  }
  contactor(x, y, o = "v") {
    const g = this.g(x, y, o === "h" ? -90 : 0);
    this.add(g, "rect", { x: -7, y: -4, width: 14, height: 8, class: "cut" });
    for (const at of [-3, 3]) this.add(g, "line", { x1: -6, y1: at, x2: 6, y2: at, class: "sym" });
  }
  overload(x, y, o = "v") {
    const g = this.g(x, y, o === "h" ? -90 : 0);
    this.add(g, "rect", { x: -3, y: -7, width: 12, height: 14, class: "cut" });
    this.add(g, "path", { d: "M0 -7 V-4 A4 4 0 1 1 0 4 V7", class: "sym" });
  }
  // A two-winding transformer, the primary on top: delta beside the primary, grounded wye beside the secondary.
  xfmr(x, y, primary = "top") {
    const g = this.g(x, y), py = primary === "top" ? -10 : 10;
    this.add(g, "circle", { cx: 0, cy: -10, r: 13, class: "sym fill" });
    this.add(g, "circle", { cx: 0, cy: 10, r: 13, class: "sym" });
    this.add(g, "path", { d: `M25 ${py - 5.2} L30 ${py + 3.5} H20 Z`, class: "sym mark" });
    this.add(g, "path", { d: `M25 ${-py} l-4.6 -5 M25 ${-py} l4.6 -5 M25 ${-py} v5 M20.5 ${5 - py} h9 M22 ${7.2 - py} h6 M23.6 ${9.4 - py} h2.8`, class: "sym mark" });
  }
  motor(x, y) { const g = this.g(x, y); this.add(g, "circle", { r: 14, class: "sym fill" }); this.add(g, "text", { class: "in", y: 5, text: "M" }); }
  meter(x, y) { const g = this.g(x, y); this.add(g, "circle", { r: 13, class: "sym fill" }); this.add(g, "text", { class: "in small", y: 3.5, text: "kWh" }); }
  box(x, y, w, h, text) {
    const g = this.g(x, y);
    this.add(g, "rect", { x: -w / 2, y: -h / 2, width: w, height: h, class: "sym fill" });
    if (text) this.add(g, "text", { class: "in", y: 4.5, text });
    return g;
  }
  inverter(x, y) {
    const g = this.box(x, y, 30, 30);
    this.add(g, "path", { d: "M-15 15 L15 -15 M-11 -8 H-3 M-11 -5 H-3 M3 7 q2 -3 4 0 t4 0", class: "sym thin" });
  }
  battery(x, y) { this.add(this.box(x, y, 40, 30), "path", { d: "M-9 -9 V9 M-4 -5 V5 M4 -9 V9 M9 -5 V5", class: "sym" }); }
  module(x, y) { this.add(this.g(x, y), "path", { d: "M-10 6 L10 -5 L12 -1.5 L-8 9.5 Z M-2 9 V16 M8 3.5 V16", class: "sym fill thin" }); }
  charger(x, y, text, w = 20, h = 28) { this.add(this.box(x, y, w, h), "text", { class: w > 24 ? "in" : "in small", y: w > 24 ? 4.5 : 3, text }); }
  // The cabinet a symbol stands for, faint behind it.
  cabinet(x, y, w, h) { this.add(this.eq, "rect", { x, y, width: w, height: h, class: "gear", "data-k": this.k }); }

  // ----- the building and what comes alive in it -----
  line(d, cls) { return this.add(this.bg, "path", { d, class: cls }); }
  rect(x, y, w, h, cls) { return this.add(this.bg, "rect", { x, y, width: w, height: h, class: cls }); }
  alive(cls) { return group(this.life, { class: `life ${cls}`, "data-k": this.k }); }
  glow(x, y, w, h) { this.add(this.alive("glow"), "rect", { x, y, width: w, height: h, class: "room-glow" }); }
  // A ceiling fixture: its housing in linework, its lens and light only once power arrives.
  fixture(x, y, floor, w = 20) {
    this.rect(x - w / 2, y, w, 4, "fixture");
    const g = this.alive("light");
    this.add(g, "path", { d: `M${x - w / 2 + 2} ${y + 4} L${x + w / 2 - 2} ${y + 4} L${x + w * 1.6} ${floor} L${x - w * 1.6} ${floor} Z`, class: "cone" });
    this.add(g, "rect", { x: x - w / 2 + 1, y: y + 2.5, width: w - 2, height: 2, class: "lens" });
  }
  window(x, y, w, h) {
    this.rect(x, y, w, h, "frame");
    this.add(this.alive("light"), "rect", { x: x + 1.5, y: y + 1.5, width: w - 3, height: h - 3, class: "pane" });
    this.add(this.life, "path", { d: `M${x + w / 2} ${y} V${y + h} M${x} ${y + h * 0.62} H${x + w}`, class: "mullion" });
  }
  // A fan wheel, turning only once someone has followed the power to it.
  wheel(x, y, r) {
    const g = this.g(x, y), spin = group(g, { class: "wheel" }), q = r * 0.82;
    this.add(spin, "circle", { r, class: "fan-ring" });
    const blades = [0, 1, 2, 3].map((i) => { const c = Math.cos((i * Math.PI) / 2), s = Math.sin((i * Math.PI) / 2); return `M0 0 Q${f(q * 0.55 * c - q * 0.45 * s)} ${f(q * 0.55 * s + q * 0.45 * c)} ${f(q * c)} ${f(q * s)}`; });
    this.add(spin, "path", { d: blades.join(" "), class: "blade" });
  }
  // A car seen from the side, its wheels on grade gy, with its battery filled once the charger is live.
  car(x, gy) {
    this.line(`M${x} ${gy - 7} V${gy - 14} Q${x + 2} ${gy - 18} ${x + 10} ${gy - 18} L${x + 18} ${gy - 26} H${x + 40} L${x + 49} ${gy - 18} Q${x + 58} ${gy - 17} ${x + 58} ${gy - 11} V${gy - 7} Z`, "veh");
    this.line(`M${x + 20} ${gy - 24} L${x + 15} ${gy - 18} H${x + 47} L${x + 40} ${gy - 24} Z M${x + 31} ${gy - 24} V${gy - 18}`, "veh-glass");
    for (const cx of [x + 13, x + 46]) this.add(this.bg, "circle", { cx, cy: gy - 5, r: 5, class: "veh" });
    this.rect(x + 22, gy - 15, 16, 6, "veh-bat");
    this.add(this.alive("charge"), "rect", { x: x + 23.2, y: gy - 13.8, width: 13.6, height: 3.6, class: "lens" });
  }
  room(id, x, y, lines, anchor = "start") {
    const t = this.add(this.lbl, "text", { x, y, class: "room", "text-anchor": anchor, "data-room": id });
    [].concat(lines).forEach((line, i) => this.add(t, "tspan", { x, dy: i ? 16 : 0, text: line }));
  }
}

const W = 1360, T = 70, B = 750, G = 650, L2 = 430, RF = 230, X0 = 170, X1 = 900, XB = 660, C0 = 1092, C1 = 1352;
/** The sheet, and how much of it is the main building without the depot beside it. */
export const SHEET = { x: 0, y: T, w: W, h: B - T, home: 914, tight: [118, 606] };

// Sky, ground and structure. Sky and ground run on past the sheet, for a window of another shape.
function structure(s) {
  s.gradient("b-sky", [[0, "#05132b"], [0.55, "#0b2550"], [0.86, "#1d3466"], [1, "#33406f"]]);
  s.gradient("b-cone", [[0, "#ffd27a", 0.42], [1, "#ffc24d", 0]]);
  const soil = s.add(s.defs, "pattern", { id: "b-soil", width: 12, height: 12, patternUnits: "userSpaceOnUse", patternTransform: "rotate(45)" });
  s.add(soil, "line", { x1: 0, y1: 0, x2: 0, y2: 12, stroke: "#0f2a52", "stroke-width": 1.2 });
  s.rect(-900, -900, W + 1800, 971, "night");
  s.rect(-900, T, W + 1800, G - T, "sky");
  let city = `M906 ${G}`;   // a distant skyline at dusk, a soft fill behind everything, never a line
  for (const [x, top] of [[906, 560], [944, 500], [990, 540], [1012, 420], [1050, 470], [1084, 380], [1120, 300], [1150, 250], [1172, 300], [1198, 440], [1236, 360], [1268, 410], [1306, 330], [1330, 460], [1360, 460]]) city += ` V${top} H${x + 28}`;
  s.line(`${city} V${G} Z M-120 ${G} V590 H-60 V548 H0 V560 H40 V520 H76 V575 H112 V540 H150 V${G} Z`, "skyline");
  s.rect(-900, G, W + 1800, 900, "earth");
  s.rect(-900, G, W + 1800, 900, "soil");
  s.rect(X0, RF, X1 - X0, G - RF, "inside");
  s.rect(433, 462, 223, 180, "hot");

  for (const [x, t] of [[X0, "A"], [XB, "B"], [X1, "C"]]) {   // column lines, with their bubbles at the top of the sheet
    s.line(`M${x} ${RF + 8} V${G}`, "gridline");
    s.add(s.bg, "circle", { cx: x, cy: 92, r: 13, class: "bubble" });
    s.add(s.bg, "text", { x, y: 97, class: "bubble-t", "text-anchor": "middle", text: t });
  }
  // Walls cut at A and C with their parapets, roof and floor on open-web joists, the column at B, slab on grade and footings.
  for (const x of [X0, X1]) {
    s.rect(x - 6, RF - 20, 12, G - RF + 20, "wall");
    s.rect(x - 10, RF - 24, 20, 4, "slab");
    s.rect(x - 22, G, 44, 16, "footing");
  }
  s.rect(XB - 18, G, 36, 14, "footing");
  for (const y of [RF, L2, G - 8]) s.rect(X0 + 6, y, X1 - X0 - 12, 8, "slab");
  s.line(`M${X0 + 6} ${RF - 3} H${X1 - 6}`, "thin");
  for (const y of [RF + 8, L2 + 8]) { s.line(joist(X0 + 6, XB - 4, y), "joist"); s.line(joist(XB + 4, X1 - 6, y), "joist"); }
  s.rect(XB - 4, RF + 8, 8, L2 - RF - 8, "column");
  s.rect(XB - 4, L2 + 8, 8, G - L2 - 16, "column");
  s.line(`M427 ${L2 + 32} V${G - 8} M433 ${L2 + 32} V${G - 8}`, "thin");
  s.line(`M${XB + 4} 300 H${X1 - 6} M${XB + 4} 520 H${X1 - 6}`, "ceiling");
  s.rect(C0 - 8, 466, C1 - C0 + 8, 8, "slab");   // the depot's canopy
  for (const x of [C0 - 4, C1 - 8]) s.rect(x, 474, 8, G - 474, "column");
  for (const [y, t] of [[RF, "Roof"], [L2, "Level 2"], [G, "Level 1"]]) {
    s.line(`M4 ${y} H58 M52 ${y - 6} L58 ${y} L52 ${y + 6}`, "datum");
    s.add(s.lbl, "text", { x: 6, y: y - 8, class: "level", text: t });
  }
  s.room("electric", 184, 284, "Electrical room"); s.room("office", 672, 284, "Offices");
  s.room("main", 184, 482, ["Main", "electrical", "room"]); s.room("mech", 440, 639, "Mechanical room, 104°F"); s.room("lobby", 672, 508, "Lobby");
  s.room("depot", 1104, 637, "Fleet depot");
}

// The one-line, each piece where it sits.
function oneLine(s) {
  // Light in the rooms the lighting panel serves, and under the depot canopy.
  s.k = "svc/t1/dp/la/lights";
  for (const [x1, y1, x2, y2] of [[176, 262, 656, 430], [664, 262, 894, 430], [176, 462, 427, 642], [664, 462, 894, 642]]) s.glow(x1, y1, x2 - x1, y2 - y1);
  for (const x of [700, 770, 840]) { s.fixture(x, 300, L2); s.fixture(x, 520, 642); }
  for (const x of [672, 720]) s.window(x, 334, 38, 48);
  for (const x of [680, 744, 808]) s.window(x, 566, 44, 52);
  s.k = "svc/db";
  s.glow(C0 + 4, 474, C1 - C0 - 12, G - 474);
  for (const x of [1190, 1320]) s.fixture(x, 474, G, 24);

  // The utility's transformer on its pad, and the service into the main switchboard.
  s.k = "";
  s.cabinet(66, 536, 72, 106); s.rect(58, 642, 88, 8, "slab");
  s.run("mv", [[-900, 526], [96, 526, 8], [96, 557]]);
  s.xfmr(96, 570);
  s.k = "svc";
  s.run("480", [[96, 593], [96, 704, 10], [220, 704, 10], [220, 566]]);
  s.add(s.base, "path", { d: "M214 624 H194 V608", class: "lead-dash" });
  s.add(s.g(220, 624), "circle", { r: 6, class: "sym" }); s.meter(194, 598);
  s.breaker(220, 588);
  s.cabinet(204, 530, 212, 112);
  s.line("M416 530 l6 -6 v112 l-6 6", "gear");
  s.bus(206, 566, 410, 566);

  // Up to the transformer; and the depot's and the motors' feeders, bending together onto the rack.
  s.k = "svc/t1"; s.run("480", [[262, 566], [262, 414]]); s.breaker(262, 544); s.xfmr(262, 391, "bottom");
  s.k = "svc/db"; s.run("480", [[300, 566], [300, 476, 44], [874, 476, 10], [874, 712, 10], [1334, 712, 10], [1334, 520]]); s.breaker(300, 544);
  s.k = "svc/mcc"; s.run("480", [[322, 566], [322, 498, 22], [452, 498, 8], [452, 548]]); s.breaker(322, 544);
  for (const [x, two] of [[392, true], [560, false], [780, false]]) {   // the rack: threaded rod and strut
    const low = two ? 504 : 482;
    s.line(`M${x - 24} ${L2 + 30} V${low + 4} M${x + 24} ${L2 + 30} V${low + 4}`, "rod");
    if (two) s.rect(x - 30, 482, 60, 4, "strut");
    s.rect(x - 30, low, 60, 4, "strut");
  }

  // Panel DP-1 and what it feeds on the roof.
  s.k = "svc/t1/dp"; s.run("208", [[262, 368], [262, 330]]); s.breaker(262, 350); s.bus(248, 330, 486, 330);
  s.k = "svc/t1/dp/rtu"; s.run("208", [[300, 330], [300, 224]]); s.breaker(300, 308);
  s.rect(266, 224, 68, 6, "curb"); s.box(300, 196, 72, 56); s.wheel(318, 190, 13); s.disconnect(300, 214);
  s.k = "svc/t1/dp/ef"; s.run("208", [[362, 330], [362, 292]]); s.breaker(362, 310);
  s.k = "svc/t1/dp/ef/motor"; s.run("208", [[362, 262], [362, 200]]); s.line("M340 230 V212 Q362 197 384 212 V230", "curb"); s.disconnect(362, 220); s.motor(362, 186);
  s.add(s.alive("air"), "path", { d: "M344 166 v-12 m-4 4 l4 -5 4 5 M362 163 v-12 m-4 4 l4 -5 4 5 M380 166 v-12 m-4 4 l4 -5 4 5", class: "blade" });
  s.k = "svc/t1/dp/ef"; s.box(362, 277, 34, 32); s.contactor(362, 269); s.overload(362, 283);
  s.k = "svc/t1/dp/pv/dc"; s.run("dc", [[800, 200], [552, 200], [552, 176], [485, 176]]); s.disconnect(506, 176, "h"); s.fuse(530, 176, "h");
  for (let i = 0; i < 10; i += 1) s.module(572 + i * 24, 200);
  s.k = "svc/t1/dp/pv"; s.run("208", [[470, 191], [470, 330]]); s.breaker(470, 308); s.disconnect(470, 214); s.inverter(470, 176);

  // What it feeds below: the lighting panel, and the battery with the panel it keeps on.
  s.k = "svc/t1/dp/la"; s.run("208", [[422, 330], [422, 413, 8], [800, 413]]); s.breaker(422, 352); s.box(820, 412, 40, 34, "LA");
  s.k = "svc/t1/dp/ess"; s.run("208", [[456, 330], [456, 380, 8], [550, 380]]); s.breaker(456, 352); s.inverter(565, 380);
  s.k = "svc/t1/dp/ess/bat"; s.run("dc", [[580, 380], [600, 380]]); s.disconnect(590, 380, "h"); s.battery(620, 380);
  s.k = "svc/t1/dp/ess/cp"; s.run("208", [[557, 365], [557, 308]]); s.breaker(557, 338); s.box(557, 292, 40, 32, "CP");

  // The motor control center: a breaker, contactor and overload in line for each motor.
  s.k = "svc/mcc"; s.cabinet(442, 544, 88, 80); s.bus(452, 548, 452, 620);
  for (const [y, k] of [[566, "p1"], [604, "ahu"]]) {
    s.k = `svc/mcc/${k}`; s.run("480", [[452, y], [542, y]]);
    s.breaker(470, y, "h"); s.contactor(492, y, "h"); s.overload(514, y, "h"); s.motor(556, y);
  }
  s.line("M570 604 H576", "curb"); s.cabinet(576, 583, 78, 43);

  // The fleet depot, its transformer, and the chargers out in the lot.
  s.k = "svc/db"; s.bus(1100, 520, 1340, 520); s.breaker(1334, 542);
  s.k = "svc/db/dc"; for (const x of [1268, 1306]) { s.run("480", [[x, 520], [x, 598]]); s.breaker(x, 542); s.charger(x, 620, "DC", 30, 44); }
  s.k = "svc/db/tev"; s.run("480", [[1110, 520], [1110, 545]]); s.breaker(1110, 538); s.xfmr(1110, 568);
  s.k = "svc/db/tev/evp"; s.run("208", [[1110, 591], [1110, 598, 6], [1060, 598]]); s.breaker(1080, 598, "h"); s.bus(920, 598, 1060, 598);
  s.k = "svc/db/tev/evp/ev"; for (const x of [935, 975, 1015]) { s.run("208", [[x, 598], [x, 620]]); s.breaker(x, 612); s.charger(x, 634, "EV"); }
  s.line("M1025 640 q4 0 5 -6", "cord"); s.car(1028, G);
}

// Where each piece's name goes, what you can tap, and where its number sits when it's a stop on the way:
// [x, y, lines, anchor, what's under the name], [x, y, w, h], [x, y].
const SPOTS = {
  utility: [[98, 496, ["Utility", "transformer"], "middle"], [40, 478, 116, 172], [28, 499]],
  board: [[256, 602, ["Main switchboard"], "start", "480 V"], [180, 530, 240, 112], [238, 596]],
  transformer: [[303, 386, ["Transformer"], "start", "480 to 208 V"], [232, 362, 180, 60], [226, 391]],
  panel: [[292, 319, ["Panel DP-1"], "end"], [176, 298, 312, 38], [184, 313]],
  starter: [[388, 283, ["Starter"]], [340, 256, 120, 42], [328, 277]],
  fan: [[340, 146, ["Exhaust fan"]], [332, 128, 122, 102], [323, 140]],
  rooftop: [[258, 190, ["Rooftop unit"], "end"], [136, 166, 202, 64], [131, 184]],
  lighting: [[820, 385, ["Lighting panel"], "middle"], [764, 366, 134, 66], [770, 412]],
  lights: [[805, 330, ["Lights"], "middle"], [664, 296, 230, 66], [765, 324], [664, 514, 230, 122]],
  modules: [[690, 180, ["Solar modules"], "middle"], [556, 162, 250, 64], [610, 174]],
  inverter: [[466, 146, ["Solar inverter"]], [448, 154, 100, 54], [606, 140], [456, 126, 148, 28]],
  storage: [[546, 369, ["Inverter"], "end"], [466, 352, 116, 46], [482, 398]],
  battery: [[646, 358, ["Battery"], "end"], [584, 342, 72, 56], [650, 382]],
  critical: [[582, 283, ["Critical", "loads", "panel"]], [534, 268, 122, 58], [524, 292]],
  motors: [[462, 535, ["Motor control center"]], [440, 518, 212, 24], [440, 529], [440, 542, 94, 86]],
  pump: [[576, 572, ["Pump"]], [540, 548, 90, 34], [643, 566]],
  air: [[581, 602, ["Air", "handler"]], [540, 585, 114, 42], [662, 606]],
  depot: [[1338, 502, ["Depot switchboard"], "end"], [1098, 484, 246, 42], [1150, 496]],
  fast: [[1260, 671, ["Fast chargers"], "middle"], [1196, 556, 130, 122], [1184, 665]],
  stepdown: [[1146, 562, ["Transformer"], "start", "480 to 208 V"], [1092, 544, 160, 48], [1085, 566]],
  chargers: [[920, 583, ["Charger panel"]], [914, 565, 152, 40], [1057, 577]],
  charger: [[990, 676, ["Level 2 chargers"], "middle"], [914, 606, 176, 78], [901, 670]],
};
// The rooms as labels to tap, for when the whole building is on a phone: [middle, top, width, lines].
const FAR = { yard: [84, 440, 160, ["Outside"]], roof: [680, 106, 116, ["Roof"]], electric: [366, 330, 208, ["Electrical", "room"]], office: [780, 330, 164, ["Offices"]],
  main: [300, 578, 208, ["Main", "electrical"]], mech: [545, 556, 222, ["Mechanical", "room"]], lobby: [780, 566, 142, ["Lobby"]] };

/** Draws the building in `node`. pieces is building.js's list. Gives back each piece's group, its box and everything that dims. */
export function paint(node, pieces, where) {
  const s = new Sheet(node), nodes = { pieces: {}, boxes: {} };
  structure(s); oneLine(s);
  for (const [id, p] of Object.entries(pieces)) {
    const [[x, y, lines, anchor = "start", sub], hit, badge, more] = SPOTS[id];
    const g = group(s.top, { class: "b-piece", "data-id": id, "data-k": p.k, tabindex: 0, role: "button", "aria-label": `${p.name}. ${where(id)}` });
    for (const [hx, hy, hw, hh] of [hit, more].filter(Boolean)) g.append(svg("rect", { x: hx, y: hy, width: hw, height: hh, class: "b-hit" }));
    const name = svg("text", { x, y, class: "b-name", "text-anchor": anchor });
    lines.forEach((line, i) => name.append(svg("tspan", { x, dy: i ? 18 : 0, text: line })));
    if (sub) name.append(svg("tspan", { x, dy: 17, class: "sub", text: sub }));
    const mark = group(g, { class: "b-stop", transform: `translate(${badge[0]} ${badge[1]})` });
    mark.append(svg("circle", { r: 12 }), svg("text", { y: 5.2, "text-anchor": "middle" }));
    g.append(name);
    nodes.pieces[id] = g;
    const all = [hit, more].filter(Boolean), left = Math.min(...all.map((h) => h[0]), badge[0] - 13), top = Math.min(...all.map((h) => h[1]));
    nodes.boxes[id] = [left, top, Math.max(...all.map((h) => h[0] + h[2]), badge[0] + 13) - left, Math.max(...all.map((h) => h[1] + h[3])) - top];
  }
  for (const [id, [x, y, w, lines]] of Object.entries(FAR)) {
    const g = group(s.top, { class: "b-far", "data-room": id }), t = svg("text", { x, y: y + 40, "text-anchor": "middle" });
    lines.forEach((line, i) => t.append(svg("tspan", { x, dy: i ? 40 : 0, text: line })));
    g.append(svg("rect", { x: x - w / 2, y, width: w, height: 16 + lines.length * 40, rx: 10 }), t);
  }
  nodes.parts = [...node.querySelectorAll("[data-k]:not(.b-piece)")];
  nodes.signs = [...node.querySelectorAll(".room")];
  return nodes;
}
