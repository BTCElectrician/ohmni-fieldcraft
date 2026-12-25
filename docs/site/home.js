// The spell book home page: a riser diagram of a commercial building with each card tagged where its
// question comes up, and every card grouped by the job at hand. Presentation only. Every figure shown
// is copied from the card's own picture (cards.json "check" and "alt"); nothing here computes one.

export const GROUPS = [
  { id: "service", name: "Service and power", cards: ["03", "10", "01", "09"] },
  { id: "pipe", name: "Pipe and wire", cards: ["02", "06", "08"] },
  { id: "motors", name: "Motors", cards: ["04", "05", "07"] },
  { id: "ev", name: "EV charging", cards: ["EV 1", "EV 2", "EV 3"] },
  { id: "solar", name: "Solar", cards: ["Solar 1", "Solar 2", "Solar 3"] },
  { id: "battery", name: "Battery storage", cards: ["Battery 1", "Battery 2"] },
];

// The question in the electrician's words, one figure from the card's own practice job, and words a
// person might type to find it. Each figure's numbers appear in that card's check or alt text
// (tests/test_site.py holds this to it).
export const PLACES = {
  "01": { q: "What size transformer does this load need?", fig: "63.05 kVA",
    note: "For 175 A of load at 208Y/120 V fed from 480 V. The 75 kVA is next size up, 84% loaded.",
    words: "transformer xfmr kva size sizing step down dry type 480 208 nameplate" },
  "02": { q: "Will these wires fit in this pipe?", fig: "38.9 percent",
    note: "Four 1/0 THHN and a #6 ground in 1-1/2 inch EMT: 0.7927 sq in of wire in 2.036 of pipe, just under the 40 percent limit.",
    words: "conduit pipe fill raceway jam wires fit emt percent rack" },
  "03": { q: "Does the service still work after the change?", fig: "149.09 A",
    note: "Phase A after the addendum adds 30 kW of heat: 149.09 A with the phase angles, 165.19 A added straight. The 125 A main fails either way; the 150 A 1/0 copper is the engineer's call.",
    words: "service load calculation main breaker addendum heat change order ampacity size" },
  "04": { q: "Can this feeder take one more motor?", fig: "77.5 A",
    note: "The motor group once a new 25 hp fan (34 A) joins the 15 hp and 10 hp motors at 480 V, up from 40.25 A. Feeder demand goes to 151 kVA, over the 150 kVA allowed.",
    words: "motor feeder add adding largest 25 percent demand fan mcc" },
  "05": { q: "How far will the voltage dip when the big motor starts?", fig: "10.71 percent",
    note: "At most at the transformer, with the motor's current falling: 600 A starting on a 250 A transformer at 5 percent. The quick figure says 12 percent; both are over the job's 10 percent limit.",
    words: "motor start starting voltage dip sag flicker inrush locked rotor lights" },
  "06": { q: "How do I bend this pipe to match the one beside it?", fig: "11.495 in",
    note: "New radius for a 1-1/4 inch EMT inside a 3 inch EMT on a 15 inch radius, 1 inch apart: 10 shots of 9 degrees.",
    words: "bend bending conduit pipe 90 matching concentric radius shots segment emt rack offset" },
  "07": { q: "What wire and breaker does this motor get?", fig: "80 A",
    note: "Largest breaker for a 10 hp motor at 208 V on #8 copper, set by the 30.8 A table current. The 28 A nameplate sets only the overload.",
    words: "motor branch circuit breaker wire overload heater nameplate fla table hp exhaust fan" },
  "08": { q: "What will this wire carry in a hot room and a full pipe?", fig: "84.0 A",
    note: "#3 copper THHN in a 40°C room with six current-carrying wires. It still carries the 80 A load.",
    words: "wire derating ampacity ambient temperature heat hot full pipe bundle terminal lugs 75 90 thhn" },
  "09": { q: "Will the gear hold on a short circuit?", fig: "16,726 A",
    note: "At Panel LA, 167 percent of its 10,000 A rating, from a 300 kVA, 3.5 percent transformer and 40 feet of 3/0 copper.",
    words: "short circuit fault current available aic sccr interrupting rating kaic breaker panel label gear" },
  "10": { q: "Does a year of meter data leave room for the new load?", fig: "766.5 A",
    note: "Of an 800 A service: a 380 kW peak at 1.25 plus 125 A of new continuous load. It fits at 96 percent.",
    words: "load study meter data demand bills utility kw peak service room existing" },
  "EV 1": { q: "How many chargers will the service we have carry?", fig: "13 of 30",
    note: "Chargers that fit with no management against a 760 A limit. Managed at 16 A each, all 30 fit at 725.2 A.",
    words: "ev charger chargers service capacity load management energy management evse parking" },
  "EV 2": { q: "What breaker and wire does one charger get?", fig: "60 A",
    note: "Breaker for a 48 A Level 2 charger at 208 V: 48 A × 1.25, on #6 copper with a #10 copper ground.",
    words: "ev charger circuit breaker wire level 2 gfci disconnect evse branch" },
  "EV 3": { q: "How big a feeder does the fleet depot need?", fig: "787.5 A",
    note: "Feeder minimum with an energy management system at 600 A, against 1,330.0 A with no management.",
    words: "ev fleet depot truck bus feeder transformer dc fast charger management setpoint" },
  "Solar 1": { q: "How many modules can go in one string?", fig: "559.2 V",
    note: "Ten modules on the coldest morning, −23 °C, under the 600 V limit. 8 to 10 modules per string work.",
    words: "solar pv string voltage cold temperature modules panels inverter mppt" },
  "Solar 2": { q: "What wire and fuse does a PV string get?", fig: "20 A",
    note: "Fuse for one string with Isc 10.4 A: 16.25 A at the terminals, and #10 copper PV wire carries 19.38 A after heat and bundling.",
    words: "solar pv wire fuse string combiner 156 percent isc rooftop source circuit" },
  "Solar 3": { q: "Will the bus take this much solar?", fig: "1,147 A",
    note: "An 800 A main plus four 69.4 A inverters at 1.25, against 960 A for the bus. It does not fit; this bus takes 128 A.",
    words: "solar pv interconnection bus busbar 120 percent backfeed breaker inverter" },
  "Battery 1": { q: "Can solar and a battery share this bus?", fig: "995 A",
    note: "An 800 A main plus 1.25 × 156 A of solar and battery inverters, against 960 A: over by 35 A.",
    words: "battery storage ess bus inverter solar backfeed breaker 120 percent busbar" },
  "Battery 2": { q: "How long will the battery carry the critical loads?", fig: "11.9 hours",
    note: "A full 120 kWh battery gives 108 kWh of AC for 218 kWh a day of critical loads: 7.2 hours if the outage starts as they all come on.",
    words: "battery backup runtime hours critical loads outage inverter surge motor" },
};

const REPO = "https://github.com/BTCElectrician/ohmni-fieldcraft/blob/main/";
const IMAGES = "../assets/spellbook/";
const NS = "http://www.w3.org/2000/svg";
const cardUrl = (number) => `card.html?card=${encodeURIComponent(number)}`;

// ---------- small DOM helpers ----------

function h(tag, attrs, ...kids) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === undefined || v === null || v === false) continue;
    if (k === "class") node.className = v;
    else if (k === "text") node.textContent = v;
    else if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
    else node.setAttribute(k, v === true ? "" : v);
  }
  for (const kid of kids.flat()) if (kid !== null && kid !== undefined && kid !== false) node.append(kid);
  return node;
}

function sv(tag, attrs, parent) {
  const node = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs || {})) if (v !== undefined && v !== null) node.setAttribute(k, v);
  if (parent) parent.append(node);
  return node;
}

// ---------- drawing primitives ----------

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

// Everything on the one-line carries its feed, a path of names from the service down ("svc/t1/dp/la"),
// so selecting a tag can light the run from the utility to that place and dim the rest.
class Sheet {
  constructor(svg) {
    this.defs = sv("defs", {}, svg);
    for (const name of ["bg", "life", "base", "live", "lead", "eq", "lbl"]) this[name] = sv("g", { class: `l-${name}` }, svg);
    this.anchors = {};
    this.k = "svc";
  }
  gradient(id, stops, vertical = true) {
    const g = sv("linearGradient", { id, x1: 0, y1: 0, x2: vertical ? 0 : 1, y2: vertical ? 1 : 0 }, this.defs);
    for (const [at, color, opacity] of stops) sv("stop", { offset: at, "stop-color": color, "stop-opacity": opacity ?? 1 }, g);
  }
  soil() {
    const p = sv("pattern", { id: "hm-soil", width: 12, height: 12, patternUnits: "userSpaceOnUse", patternTransform: "rotate(45)" }, this.defs);
    sv("line", { x1: 0, y1: 0, x2: 0, y2: 12, stroke: "#0f2a52", "stroke-width": 1.2 }, p);
  }
  // One feeder or circuit: drawn thin first, then energized in its system's common colours.
  run(sys, pts, depth) {
    const d = offsetPath(pts, 0);
    sv("path", { d, class: "wire" }, this.base);
    const g = sv("g", { class: `run sys-${sys}`, style: `--d:${depth}`, "data-k": this.k }, this.live);
    const strands = STRANDS[sys];
    sv("path", { d, class: "case", pathLength: 1 }, g);
    const gap = sys === "dc" ? 1.9 : 2.8;
    strands.forEach((color, i) => {
      const off = (i - (strands.length - 1) / 2) * gap;
      sv("path", { d: offsetPath(pts, off), class: "strand", stroke: color, pathLength: 1 }, g);
    });
  }
  bus(x1, y1, x2, y2, depth) {
    const t = 6;
    const x = Math.min(x1, x2) - (x1 === x2 ? t / 2 : 0), y = Math.min(y1, y2) - (y1 === y2 ? t / 2 : 0);
    sv("rect", { x, y, width: Math.abs(x2 - x1) || t, height: Math.abs(y2 - y1) || t, class: "bus", style: `--d:${depth}`, "data-k": this.k }, this.eq);
  }
  g(x, y, depth, rot = 0) {
    return sv("g", { class: "eq", style: `--d:${depth}`, "data-k": this.k, transform: `translate(${x} ${y})${rot ? ` rotate(${rot})` : ""}` }, this.eq);
  }
  // A breaker: two terminals and the arc, on a line running through (x, y). o = "v" or "h".
  breaker(x, y, depth, o = "v") {
    const g = this.g(x, y, depth, o === "h" ? -90 : 0);
    sv("rect", { x: -6, y: -8, width: 12, height: 16, class: "cut" }, g);
    sv("path", { d: "M0 -7 A7.5 7.5 0 0 1 0 7", class: "sym" }, g);
    sv("circle", { cx: 0, cy: -7, r: 1.9, class: "dot" }, g);
    sv("circle", { cx: 0, cy: 7, r: 1.9, class: "dot" }, g);
  }
  fuse(x, y, depth, o = "v") {
    const g = this.g(x, y, depth, o === "h" ? -90 : 0);
    sv("rect", { x: -4, y: -9, width: 8, height: 18, class: "sym fill" }, g);
    sv("line", { x1: 0, y1: -9, x2: 0, y2: 9, class: "sym" }, g);
  }
  disconnect(x, y, depth, o = "v") {
    const g = this.g(x, y, depth, o === "h" ? -90 : 0);
    sv("rect", { x: -6, y: -8, width: 12, height: 16, class: "cut" }, g);
    sv("line", { x1: 0, y1: 7, x2: 7, y2: -6, class: "sym" }, g);
    sv("circle", { cx: 0, cy: -7, r: 1.9, class: "dot" }, g);
    sv("circle", { cx: 0, cy: 7, r: 1.9, class: "dot" }, g);
  }
  contactor(x, y, depth, o = "v") {
    const g = this.g(x, y, depth, o === "h" ? -90 : 0);
    sv("rect", { x: -7, y: -4, width: 14, height: 8, class: "cut" }, g);
    sv("line", { x1: -6, y1: -3, x2: 6, y2: -3, class: "sym" }, g);
    sv("line", { x1: -6, y1: 3, x2: 6, y2: 3, class: "sym" }, g);
  }
  overload(x, y, depth, o = "v") {
    const g = this.g(x, y, depth, o === "h" ? -90 : 0);
    sv("rect", { x: -3, y: -7, width: 12, height: 14, class: "cut" }, g);
    sv("path", { d: "M0 -7 V-4 A4 4 0 1 1 0 4 V7", class: "sym" }, g);
  }
  // A two-winding transformer. The primary is the circle the feed arrives at; side puts the winding
  // marks right (1) or left (-1): delta beside the primary, grounded wye beside the secondary.
  xfmr(x, y, depth, { primary = "top", side = 1 } = {}) {
    const g = this.g(x, y, depth);
    sv("circle", { cx: 0, cy: -10, r: 13, class: "sym fill" }, g);
    sv("circle", { cx: 0, cy: 10, r: 13, class: "sym" }, g);
    const py = primary === "top" ? -10 : 10;
    this.delta(g, side * 25, py);
    this.wye(g, side * 25, -py);
  }
  delta(g, x, y) { // an equilateral triangle, 10 on a side
    sv("path", { d: `M${x} ${y - 5.2} L${x + 5} ${y + 3.5} H${x - 5} Z`, class: "sym mark" }, g);
  }
  wye(g, x, y) { // three legs from a centre point, the neutral leg carried down to a ground
    sv("path", { d: `M${x} ${y} L${x - 4.6} ${y - 5} M${x} ${y} L${x + 4.6} ${y - 5} M${x} ${y} V${y + 5} M${x - 4.5} ${y + 5} H${x + 4.5} M${x - 3} ${y + 7.2} H${x + 3} M${x - 1.4} ${y + 9.4} H${x + 1.4}`, class: "sym mark" }, g);
  }
  motor(x, y, depth) {
    const g = this.g(x, y, depth);
    sv("circle", { r: 14, class: "sym fill" }, g);
    sv("text", { class: "in", y: 5 }, g).textContent = "M";
  }
  meter(x, y, depth) {
    const g = this.g(x, y, depth);
    sv("circle", { r: 12, class: "sym fill" }, g);
    sv("text", { class: "in small", y: 3.5 }, g).textContent = "kWh";
  }
  ct(x, y, depth) { sv("circle", { r: 6, class: "sym" }, this.g(x, y, depth)); }
  box(x, y, w, hgt, depth, text, tx = 0) {
    const g = this.g(x, y, depth);
    sv("rect", { x: -w / 2, y: -hgt / 2, width: w, height: hgt, class: "sym fill" }, g);
    if (text) sv("text", { class: "in", x: tx, y: 4.5 }, g).textContent = text;
    return g;
  }
  inverter(x, y, depth) {
    const g = this.g(x, y, depth);
    sv("rect", { x: -15, y: -15, width: 30, height: 30, class: "sym fill" }, g);
    sv("line", { x1: -15, y1: 15, x2: 15, y2: -15, class: "sym thin" }, g);
    sv("path", { d: "M-11 -8 H-3 M-11 -5 H-3", class: "sym thin" }, g);
    sv("path", { d: "M3 7 q2 -3 4 0 t4 0", class: "sym thin" }, g);
  }
  battery(x, y, depth) {
    const g = this.g(x, y, depth);
    sv("rect", { x: -20, y: -15, width: 40, height: 30, class: "sym fill" }, g);
    sv("path", { d: "M-9 -9 V9 M-4 -5 V5 M4 -9 V9 M9 -5 V5", class: "sym" }, g);
  }
  module(x, y, depth) { // a PV module seen edge-on on its rack
    const g = this.g(x, y, depth);
    sv("path", { d: "M-10 6 L10 -5 L12 -1.5 L-8 9.5 Z", class: "sym fill thin" }, g);
    sv("path", { d: "M-2 9 V16 M8 3.5 V16", class: "sym thin" }, g);
  }
  evse(x, y, depth) {
    const g = this.g(x, y, depth);
    sv("rect", { x: -10, y: -14, width: 20, height: 28, class: "sym fill" }, g);
    sv("text", { class: "in small", y: 3 }, g).textContent = "EV";
  }

  // ----- the building and what comes alive in it -----
  line(d, cls) { return sv("path", { d, class: cls }, this.bg); }
  rect(x, y, w, hgt, cls) { return sv("rect", { x, y, width: w, height: hgt, class: cls }, this.bg); }
  alive(depth, cls = "") { return sv("g", { class: `life ${cls}`, style: `--d:${depth}`, "data-k": this.k }, this.life); }
  glow(x, y, w, hgt, depth) { sv("rect", { x, y, width: w, height: hgt, class: "area room-glow" }, this.alive(depth, "glow")); }
  // A ceiling fixture: its housing in linework, its lens and light only once power arrives.
  fixture(x, y, floor, depth, w = 20) {
    this.rect(x - w / 2, y, w, 4, "fixture");
    const g = this.alive(depth, "light");
    sv("path", { d: `M${x - w / 2 + 2} ${y + 4} L${x + w / 2 - 2} ${y + 4} L${x + w * 1.6} ${floor} L${x - w * 1.6} ${floor} Z`, class: "area cone" }, g);
    sv("rect", { x: x - w / 2 + 1, y: y + 2.5, width: w - 2, height: 2, class: "lens" }, g);
  }
  window(x, y, w, hgt, depth) {
    const g = this.alive(depth, "light");
    sv("rect", { x: x + 1.5, y: y + 1.5, width: w - 3, height: hgt - 3, class: "area pane" }, g);
    this.rect(x, y, w, hgt, "frame");
    this.line(`M${x + w / 2} ${y} V${y + hgt} M${x} ${y + hgt * 0.62} H${x + w}`, "mullion");
  }
  // A fan wheel that turns once its circuit is live (and stops off screen or under reduced motion).
  fan(x, y, r, depth, over = false) { // over: drawn on top of the unit it belongs to
    if (over) sv("circle", { r, class: "fan-ring" }, this.g(x, y, depth));
    else sv("circle", { cx: x, cy: y, r, class: "fan-ring" }, this.bg);
    const g = this.alive(depth, "fan");
    if (over) this.eq.append(g);
    const rotor = sv("g", { class: "rotor", transform: `translate(${x} ${y})` }, g);
    const spin = sv("g", { class: "spin" }, rotor);
    let d = "";
    for (let i = 0; i < 4; i += 1) {
      const a = (i * Math.PI) / 2, c = Math.cos(a), s = Math.sin(a), q = r * 0.82;
      d += `M0 0 Q${f(q * 0.55 * c - q * 0.45 * s)} ${f(q * 0.55 * s + q * 0.45 * c)} ${f(q * c)} ${f(q * s)} `;
    }
    sv("path", { d, class: "blade" }, spin);
    sv("circle", { r: 1.8, class: "hub" }, spin);
  }
  // A car seen from the side, nose to the right, its wheels on grade gy; a charge bar fills once live.
  car(x, gy, depth) {
    this.line(`M${x} ${gy - 7} V${gy - 14} Q${x + 2} ${gy - 18} ${x + 10} ${gy - 18} L${x + 18} ${gy - 26} H${x + 40} L${x + 49} ${gy - 18} Q${x + 58} ${gy - 17} ${x + 58} ${gy - 11} V${gy - 7} Z`, "veh");
    this.line(`M${x + 20} ${gy - 24} L${x + 15} ${gy - 18} H${x + 47} L${x + 40} ${gy - 24} Z M${x + 31} ${gy - 24} V${gy - 18}`, "veh-glass");
    for (const wx of [x + 13, x + 46]) sv("circle", { cx: wx, cy: gy - 5, r: 5, class: "veh wheel" }, this.bg);
    this.rect(x + 22, gy - 15, 16, 6, "veh-bat");
    const g = this.alive(depth, "charge");
    sv("rect", { x: x + 23.2, y: gy - 13.8, width: 13.6, height: 3.6, class: "charge-bar" }, g);
  }

  label(x, y, lines, anchor = "start", cls = "") {
    const t = sv("text", { x, y, class: `lbl ${cls}`, "text-anchor": anchor }, this.lbl);
    lines.forEach((line, i) => {
      const span = sv("tspan", { x, dy: i ? "1.25em" : 0, class: i ? "sub" : "name" }, t);
      span.textContent = line;
    });
  }
  room(x, y, text, anchor = "start") {
    sv("text", { x, y, class: "room", "text-anchor": anchor }, this.lbl).textContent = text;
  }
  // Where a card's question comes up: the point on the drawing, where its tag sits, and the feeds that
  // light when it is selected (a trailing /* also lights everything that feed serves).
  place(card, ax, ay, tx, ty, feeds = this.k) {
    this.anchors[card] = { ax, ay, tx, ty, feeds: [].concat(feeds) };
    sv("line", { x1: ax, y1: ay, x2: tx, y2: ty, class: "leader", "data-card": card }, this.lead);
    sv("circle", { cx: ax, cy: ay, r: 3, class: "leader-dot", "data-card": card }, this.lead);
  }
}

// Does selecting feeds light this element? Its own feed, everything upstream of it, and with /* below.
export function onPath(k, feeds) {
  return feeds.some((feed) => {
    const all = feed.endsWith("/*"), base = all ? feed.slice(0, -2) : feed;
    return base === k || base.startsWith(`${k}/`) || (all && k.startsWith(`${base}/`));
  });
}

// ---------- the building, wide: a section with its riser diagram ----------

function drawWide(s) {
  const W = 1360, T = 70, B = 750, G = 650, L2 = 430, RF = 230, X0 = 170, X1 = 900, XB = 660, C0 = 1092, C1 = 1352;
  s.gradient("hm-sky", [[0, "#05132b"], [0.55, "#0b2550"], [0.86, "#1d3466"], [1, "#33406f"]]);
  s.gradient("hm-cone", [[0, "#ffd27a", 0.42], [1, "#ffc24d", 0]]);
  s.soil();
  s.rect(0, T, W, G - T, "area sky").setAttribute("fill", "url(#hm-sky)");
  // A distant skyline at dusk, a soft fill behind everything, never a line.
  let city = `M906 ${G}`;
  for (const [x, top] of [[906, 560], [944, 500], [990, 540], [1012, 420], [1050, 470], [1084, 380], [1120, 300], [1150, 250], [1172, 300], [1198, 440], [1236, 360], [1268, 410], [1306, 330], [1330, 460], [1360, 460]]) city += ` V${top} H${x + 28}`;
  city += ` V${G} Z M0 ${G} V560 H40 V520 H76 V575 H112 V540 H150 V${G} Z`;
  sv("path", { d: city, class: "area skyline" }, s.bg);
  s.rect(0, G, W, B - G, "area earth");
  s.rect(0, G, W, B - G, "area").setAttribute("fill", "url(#hm-soil)");
  s.rect(X0, RF, X1 - X0, G - RF, "area inside");

  // Light comes up in the rooms Panel LA serves, and under the depot canopy once DB-1 is live.
  s.k = "svc/t1/dp/la";
  for (const [x1, y1, x2, y2] of [[176, 262, 656, 430], [664, 262, 894, 430], [176, 462, 427, 642], [433, 462, 656, 642], [664, 462, 894, 642]]) s.glow(x1, y1, x2 - x1, y2 - y1, 7);
  for (const x of [700, 770, 840]) { s.fixture(x, 300, L2, 7); s.fixture(x, 520, 642, 7); }
  for (const x of [676, 724]) s.window(x, 330, 40, 50, 7);
  for (const x of [680, 744, 808]) s.window(x, 566, 44, 52, 7);
  s.k = "svc/db";
  s.glow(C0 + 4, 474, C1 - C0 - 12, G - 474, 5);
  for (const x of [1190, 1300]) s.fixture(x, 474, G, 5, 24);
  s.k = "svc";

  // Grid lines through the building, with their bubbles at the top of the sheet.
  for (const [x, t] of [[X0, "A"], [XB, "B"], [X1, "C"]]) {
    s.line(`M${x} ${RF + 8} V${G}`, "gridline");
    const bubble = sv("g", { class: "own" }, s.bg);
    sv("circle", { cx: x, cy: 86, r: 12, class: "bubble" }, bubble);
    sv("text", { x, y: 90.5, class: "bubble-t", "text-anchor": "middle" }, bubble).textContent = t;
  }
  // Structure: walls cut at A and C with their parapets, roof and floor on open-web joists, the column
  // at B, slab on grade, footings, ceilings and partitions.
  for (const x of [X0, X1]) {
    s.rect(x - 6, RF - 20, 12, G - RF + 20, "wall");
    s.rect(x - 10, RF - 24, 20, 4, "coping");
    s.rect(x - 22, G, 44, 16, "footing");
  }
  s.rect(XB - 18, G, 36, 14, "footing");
  s.rect(X0 + 6, RF, X1 - X0 - 12, 8, "slab");
  s.rect(X0 + 6, L2, X1 - X0 - 12, 8, "slab");
  s.rect(X0 + 6, G - 8, X1 - X0 - 12, 8, "slab");
  s.line(`M${X0 + 6} ${RF - 3} H${X1 - 6}`, "membrane");
  for (const y of [RF + 8, L2 + 8]) { s.line(joist(X0 + 6, XB - 4, y), "joist"); s.line(joist(XB + 4, X1 - 6, y), "joist"); }
  s.rect(XB - 4, RF + 8, 8, L2 - RF - 8, "column");
  s.rect(XB - 4, L2 + 8, 8, G - L2 - 16, "column");
  s.line(`M427 ${L2 + 32} V${G - 8} M433 ${L2 + 32} V${G - 8}`, "partition");
  s.line(`M${XB + 4} 300 H${X1 - 6} M${XB + 4} 520 H${X1 - 6}`, "ceiling");
  // The depot canopy and the utility transformer's pad.
  s.rect(C0 - 8, 466, C1 - C0 + 8, 8, "slab");
  s.rect(C0 - 4, 474, 8, G - 474, "column");
  s.rect(C1 - 8, 474, 8, G - 474, "column");
  // Levels, at the left edge.
  for (const [y, t] of [[RF, "Roof"], [L2, "Level 2"], [G, "Level 1"]]) {
    s.line(`M4 ${y} H58 M52 ${y - 6} L58 ${y} L52 ${y + 6}`, "datum");
    s.room(6, y - 8, t);
  }
  s.room(182, 282, "Electrical"); s.room(716, 320, "Offices");
  s.room(182, 482, "Electrical"); s.room(440, 636, "Mechanical room"); s.room(672, 636, "Lobby");
  s.room(1100, 490, "Fleet depot");

  // Utility and service.
  s.box(70, 300, 64, 24, 0, "Utility");
  s.run("mv", [[70, 312], [70, 337]], 0);
  s.xfmr(70, 350, 1, { primary: "top", side: -1 });
  s.label(90, 344, ["XU", "MV to", "480Y/277 V"]);
  s.run("480", [[70, 373], [70, 700, 10], [220, 700, 10], [220, 548]], 1);
  s.ct(220, 620, 1); s.meter(194, 596, 1);
  sv("path", { d: "M214 620 H194 V608", class: "lead-dash" }, s.base);
  s.breaker(220, 588, 2);
  // MSB, a lineup with depth behind its bus.
  s.line("M416 530 l6 -6 v112 l-6 6", "gear");
  s.rect(204, 530, 212, 112, "gear");
  s.bus(206, 566, 410, 566, 2);
  s.label(290, 597, ["MSB", "480Y/277 V, 3φ, 4W"]);

  // MSB feeders: T1 straight up; the depot and MCC runs bend together onto the rack.
  s.k = "svc/t1"; s.breaker(262, 544, 3);
  s.run("480", [[262, 566], [262, 414]], 3);
  s.xfmr(262, 391, 3, { primary: "bottom", side: 1 });
  s.label(244, 386, ["T1", "480 V to", "208Y/120 V"], "end");
  s.k = "svc/db"; s.breaker(300, 544, 3);
  s.run("480", [[300, 566], [300, 476, 44], [874, 476, 10], [874, 712, 10], [1330, 712, 10], [1330, 520]], 3);
  s.k = "svc/mcc"; s.breaker(322, 544, 3);
  s.run("480", [[322, 566], [322, 498, 22], [452, 498, 8], [452, 548]], 3);
  for (const [x, two] of [[392, true], [560, false], [780, false]]) { // trapeze hangers: threaded rod and strut
    const low = two ? 504 : 482;
    s.line(`M${x - 24} ${L2 + 30} V${low + 4} M${x + 24} ${L2 + 30} V${low + 4}`, "rod");
    if (two) s.rect(x - 30, 482, 60, 4, "strut");
    s.rect(x - 30, low, 60, 4, "strut");
  }

  // DP-1, 208Y/120 V, on Level 2.
  s.k = "svc/t1/dp";
  s.run("208", [[262, 368], [262, 330]], 4);
  s.breaker(262, 350, 4);
  s.bus(248, 330, 480, 330, 5);
  s.label(276, 302, ["DP-1", "208Y/120 V"], "end");

  // DP-1 feeders up: RTU-1, EF-1 and the solar inverter on the roof.
  s.k = "svc/t1/dp/rtu";
  s.breaker(300, 308, 5); s.run("208", [[300, 330], [300, 224]], 6);
  s.rect(266, 224, 68, 6, "curb");
  s.box(300, 196, 72, 56, 7, "RTU-1", -14);
  s.fan(322, 196, 11, 7.5, true);
  s.disconnect(300, 214, 7.5); // unit-mounted, where the feed comes in through the curb
  s.k = "svc/t1/dp/ef";
  s.breaker(362, 308, 5); s.run("208", [[362, 330], [362, 200]], 6);
  s.line("M340 230 V212 Q362 197 384 212 V230", "housing");
  s.overload(362, 268, 6); s.disconnect(362, 216, 7); s.motor(362, 186, 7);
  s.label(362, 160, ["EF-1"], "middle");
  s.k = "svc/t1/dp/pv";
  s.breaker(470, 308, 5); s.run("208", [[470, 330], [470, 191]], 6);
  s.disconnect(470, 214, 7); s.inverter(470, 176, 7);
  s.label(448, 180, ["INV-1"], "end");
  s.k = "svc/t1/dp/pv/dc";
  s.run("dc", [[485, 176], [552, 176], [552, 200], [800, 200]], 8);
  s.disconnect(506, 176, 8, "h"); s.fuse(530, 176, 8, "h");
  for (let i = 0; i < 10; i += 1) s.module(572 + i * 24, 200, 8);
  s.label(810, 204, ["PV string"]);

  // DP-1 feeders down: Panel LA, and the battery inverter with its battery and critical loads panel.
  s.k = "svc/t1/dp/la";
  s.breaker(400, 352, 5); s.run("208", [[400, 330], [400, 413, 8], [800, 413]], 6);
  s.box(820, 412, 40, 34, 7, "LA");
  s.label(820, 372, ["Panel LA", "208Y/120 V"], "middle");
  s.k = "svc/t1/dp/ess";
  s.breaker(430, 352, 5); s.run("208", [[430, 330], [430, 380, 8], [560, 380]], 6);
  s.inverter(575, 380, 7);
  s.label(533, 400, ["INV-2"], "end");
  s.k = "svc/t1/dp/ess/bat";
  s.run("dc", [[590, 380], [610, 380]], 8); s.disconnect(600, 380, 8, "h"); s.battery(630, 380, 8);
  s.label(630, 360, ["Battery"], "middle");
  s.k = "svc/t1/dp/ess/cp";
  s.run("208", [[567, 365], [567, 308]], 8); s.breaker(567, 340, 8);
  s.box(567, 292, 40, 32, 8, "CP");
  s.label(575, 326, ["Critical", "loads panel"]);

  // MCC-1 and its motors.
  s.k = "svc/mcc";
  s.bus(452, 548, 452, 618, 4);
  s.label(460, 540, ["MCC-1"]);
  for (const [y, name, k] of [[566, "P-1", "p1"], [604, "AHU-1", "ahu"]]) {
    s.k = `svc/mcc/${k}`;
    s.run("480", [[452, y], [542, y]], 5);
    s.breaker(470, y, 5, "h"); s.contactor(492, y, 5, "h"); s.overload(514, y, 5, "h");
    s.motor(556, y, 6);
  }
  s.label(576, 570, ["P-1"]);
  s.k = "svc/mcc/ahu";
  s.line("M570 604 H578", "housing");
  s.rect(578, 584, 72, 44, "gear");
  s.label(584, 600, ["AHU-1"]);
  s.fan(638, 616, 9, 6.5);

  // Fleet depot board, the EV transformer, the parking panel and chargers.
  s.k = "svc/db";
  s.bus(1100, 520, 1338, 520, 4);
  s.breaker(1330, 542, 4);
  s.label(1338, 500, ["DB-1  480Y/277 V"], "end");
  [1236, 1290].forEach((x, i) => {
    s.k = `svc/db/dc${i + 1}`;
    s.breaker(x, 542, 5); s.run("480", [[x, 520], [x, 598]], 5);
    s.box(x, 620, 30, 44, 6, "DC");
  });
  s.label(1263, 668, ["DC fast chargers"], "middle", "tiny");
  s.k = "svc/db/tev";
  s.breaker(1110, 542, 5); s.run("480", [[1110, 520], [1110, 545]], 5);
  s.xfmr(1110, 568, 5, { primary: "top", side: 1 });
  s.label(1146, 556, ["T-EV", "480 V to", "208Y/120 V"]);
  s.run("208", [[1110, 591], [1110, 598, 6], [1060, 598]], 6);
  s.breaker(1084, 598, 6, "h"); // EVP's main, on T-EV's secondary
  s.bus(920, 598, 1060, 598, 6);
  s.label(920, 586, ["EVP  208Y/120 V"]);
  [935, 975, 1015].forEach((x, i) => {
    s.k = `svc/db/tev/ev${i + 1}`;
    s.breaker(x, 614, 7); s.run("208", [[x, 598], [x, 620]], 7);
    s.evse(x, 634, 7);
  });
  s.k = "svc/db/tev/ev3";
  s.line("M1025 640 q4 0 5 -6", "cord");
  s.car(1028, G, 8);

  s.k = "svc";
  s.place("10", 180, 600, 128, 616);
  s.place("03", 220, 588, 128, 548);
  s.place("01", 253, 372, 212, 345, "svc/t1");
  s.place("08", 290, 184, 250, 122, "svc/t1/dp/rtu");
  s.place("07", 376, 186, 382, 122, "svc/t1/dp/ef");
  s.place("Solar 3", 470, 308, 417, 280, "svc/t1/dp/pv");
  s.place("Solar 2", 530, 176, 620, 122, "svc/t1/dp/pv/dc");
  s.place("Battery 1", 430, 352, 497, 354, ["svc/t1/dp/pv", "svc/t1/dp/ess"]);
  s.place("Solar 1", 740, 196, 860, 122, "svc/t1/dp/pv/dc");
  s.place("Battery 2", 584, 290, 730, 281, "svc/t1/dp/ess/*");
  s.place("09", 840, 412, 950, 400, "svc/t1/dp/la");
  s.place("06", 313, 489, 330, 398, ["svc/mcc", "svc/db"]);
  s.place("04", 440, 498, 540, 522, "svc/mcc/*");
  s.place("05", 566, 556, 620, 522, "svc/mcc/p1");
  s.place("02", 780, 476, 780, 545, "svc/db");
  s.place("EV 3", 1206, 520, 1240, 440, "svc/db/*");
  s.place("EV 1", 1050, 598, 1040, 540, "svc/db/tev/*");
  s.place("EV 2", 975, 648, 975, 684, "svc/db/tev/ev2");
}

// ---------- the building, tall: a riser made for a phone ----------

function drawTall(s) {
  s.gradient("hm-cone", [[0, "#ffd27a", 0.42], [1, "#ffc24d", 0]]);
  // Utility and service down the left.
  s.box(44, 26, 64, 24, 0, "Utility");
  s.run("mv", [[44, 38], [44, 64]], 0);
  s.xfmr(44, 77, 1, { primary: "top", side: 1 });
  s.label(88, 72, ["XU  utility transformer", "MV to 480Y/277 V"]);
  s.run("480", [[44, 100], [44, 210]], 1);
  s.ct(44, 124, 1); s.meter(80, 124, 1);
  sv("path", { d: "M50 124 H68", class: "lead-dash" }, s.base);
  s.breaker(44, 182, 2);
  s.label(34, 187, ["Main"], "end");
  s.bus(30, 210, 392, 210, 2);
  s.label(100, 200, ["MSB  480Y/277 V"]);

  // T1 down the left. The MCC and depot runs bend together onto a rack, then drop down the right edge.
  s.k = "svc/t1"; s.breaker(64, 232, 3);
  s.run("480", [[64, 210], [64, 327]], 3);
  s.k = "svc/mcc"; s.breaker(176, 232, 3);
  s.run("480", [[176, 210], [176, 284, 44], [362, 284, 10], [362, 980, 10], [330, 980]], 3);
  s.k = "svc/db"; s.breaker(198, 232, 3);
  s.run("480", [[198, 210], [198, 262, 22], [384, 262, 10], [384, 1160, 10], [330, 1160]], 3);
  s.line("M268 240 V300 M304 240 V300", "rod");
  s.rect(260, 296, 52, 4, "strut");

  // T1 and DP-1, 208Y/120 V. The main is at the top of the bus; solar and battery sit at the far end.
  s.k = "svc/t1";
  s.xfmr(64, 340, 3, { primary: "top", side: 1 });
  s.label(108, 344, ["T1", "480 V to 208Y/120 V"]);
  s.k = "svc/t1/dp";
  s.run("208", [[64, 363], [64, 404]], 4);
  s.breaker(64, 384, 4);
  s.bus(64, 404, 64, 790, 5);
  s.label(56, 422, ["DP-1"], "end");
  const branch = (k, y, to) => { s.k = `svc/t1/dp/${k}`; s.run("208", [[64, y], [to, y]], 6); s.breaker(86, y, 5, "h"); };
  branch("rtu", 440, 162); s.disconnect(138, 440, 7, "h"); s.box(196, 440, 68, 32, 7, "RTU-1", -12); s.fan(216, 440, 10, 7.5, true);
  branch("ef", 504, 186); s.overload(124, 504, 7, "h"); s.disconnect(160, 504, 7, "h"); s.motor(200, 504, 7); s.label(200, 534, ["EF-1"], "middle");
  branch("la", 568, 160); s.box(196, 568, 72, 32, 7, "Panel LA");
  s.k = "svc/t1/dp/la";
  for (const x of [176, 206]) s.fixture(x, 596, 618, 7, 16);
  branch("ess", 690, 135); s.inverter(150, 690, 7);
  s.k = "svc/t1/dp/ess/bat"; s.run("dc", [[165, 690], [196, 690]], 8); s.disconnect(180, 690, 8, "h"); s.battery(216, 690, 8);
  s.label(150, 722, ["INV-2"], "middle"); s.label(216, 722, ["Battery"], "middle");
  s.k = "svc/t1/dp/ess/cp";
  s.run("208", [[150, 675], [150, 630], [194, 630]], 8); s.breaker(174, 630, 8, "h");
  s.box(214, 630, 40, 24, 8, "CP"); s.label(204, 661, ["critical loads"], "middle", "tiny");
  branch("pv", 780, 133); s.disconnect(116, 780, 7, "h"); s.inverter(148, 780, 7);
  s.label(148, 812, ["INV-1"], "middle");
  s.k = "svc/t1/dp/pv/dc";
  s.run("dc", [[163, 780], [244, 780], [244, 890, 6], [104, 890]], 8);
  s.disconnect(190, 780, 8, "h"); s.fuse(222, 780, 8, "h");
  for (let i = 0; i < 6; i += 1) s.module(118 + i * 22, 888, 8);
  s.label(104, 930, ["PV string, modules in series"], "start", "tiny");

  // MCC-1 and its motors.
  s.k = "svc/mcc";
  s.bus(60, 980, 330, 980, 4);
  s.label(60, 970, ["MCC-1  480Y/277 V"]);
  for (const [x, name, k] of [[110, "P-1", "p1"], [250, "AHU-1", "ahu"]]) {
    s.k = `svc/mcc/${k}`;
    s.run("480", [[x, 980], [x, 1064]], 5);
    s.breaker(x, 1000, 5); s.contactor(x, 1022, 5); s.overload(x, 1042, 5);
    s.motor(x, 1078, 6); s.label(x + 22, 1082, [name]);
  }
  s.k = "svc/mcc/ahu"; s.fan(212, 1078, 10, 6.5);

  // Fleet depot, the EV transformer, the parking panel and chargers.
  s.k = "svc/db";
  s.bus(60, 1160, 330, 1160, 4);
  s.breaker(352, 1160, 4, "h"); // DB-1's main, as in the wide drawing
  s.label(60, 1150, ["DB-1  fleet depot, 480Y/277 V"]);
  [110, 170].forEach((x, i) => {
    s.k = `svc/db/dc${i + 1}`;
    s.breaker(x, 1182, 5); s.run("480", [[x, 1160], [x, 1210]], 5);
    s.box(x, 1230, 30, 40, 6, "DC");
  });
  s.label(140, 1270, ["DC fast chargers"], "middle", "tiny");
  s.k = "svc/db/tev";
  s.breaker(280, 1182, 5); s.run("480", [[280, 1160], [280, 1200]], 5);
  s.xfmr(280, 1213, 5, { primary: "top", side: 1 }); s.label(318, 1208, ["T-EV"]);
  s.run("208", [[280, 1236], [280, 1300]], 6);
  s.breaker(280, 1270, 6); // EVP's main, on T-EV's secondary
  s.bus(110, 1300, 300, 1300, 6);
  s.label(110, 1290, ["EVP  208Y/120 V"]);
  [150, 210, 270].forEach((x, i) => {
    s.k = `svc/db/tev/ev${i + 1}`;
    s.breaker(x, 1320, 7); s.run("208", [[x, 1300], [x, 1336]], 7);
    s.evse(x, 1350, 7);
  });
  s.k = "svc/db/tev/ev3";
  s.line("M280 1356 q5 0 6 8", "cord");
  s.car(284, 1384, 8);

  s.k = "svc";
  s.place("10", 93, 124, 292, 124);
  s.place("03", 44, 182, 292, 182);
  s.place("01", 51, 334, 28, 298, "svc/t1");
  s.place("08", 230, 440, 292, 440, "svc/t1/dp/rtu");
  s.place("07", 214, 504, 292, 504, "svc/t1/dp/ef");
  s.place("09", 232, 568, 292, 568, "svc/t1/dp/la");
  s.place("Battery 2", 234, 630, 292, 630, "svc/t1/dp/ess/*");
  s.place("Battery 1", 236, 690, 292, 690, ["svc/t1/dp/pv", "svc/t1/dp/ess"]);
  s.place("Solar 3", 86, 780, 96, 836, "svc/t1/dp/pv");
  s.place("Solar 2", 222, 780, 292, 780, "svc/t1/dp/pv/dc");
  s.place("Solar 1", 230, 888, 300, 888, "svc/t1/dp/pv/dc");
  s.place("06", 186, 262, 116, 268, ["svc/mcc", "svc/db"]);
  s.place("02", 286, 298, 286, 336, ["svc/mcc", "svc/db"]);
  s.place("04", 170, 980, 180, 1030, "svc/mcc/*");
  s.place("05", 96, 1078, 58, 1110, "svc/mcc/p1");
  s.place("EV 3", 320, 1160, 330, 1122, "svc/db/*");
  s.place("EV 1", 120, 1300, 62, 1336, "svc/db/tev/*");
  s.place("EV 2", 210, 1364, 210, 1400, "svc/db/tev/ev2");
}

const LAYOUTS = {
  wide: { vb: [0, 70, 1360, 680], draw: drawWide,
    desc: "Riser diagram drawn over a section of a two-storey commercial building at dusk. The utility transformer feeds the 480Y/277 V main switchboard MSB through a meter and main breaker. MSB feeds transformer T1, motor control center MCC-1 with pump P-1 and air handler AHU-1, and the fleet depot board DB-1 by way of a conduit rack. T1 feeds distribution panel DP-1 at 208Y/120 V, which serves rooftop unit RTU-1, exhaust fan EF-1, Panel LA for the lights, a battery inverter with its battery and critical loads panel, and a solar inverter with its rooftop string. DB-1 serves DC fast chargers and, through transformer T-EV, the parking charger panel EVP, where a car is charging." },
  tall: { vb: [0, 0, 400, 1420], draw: drawTall },
};
LAYOUTS.tall.desc = LAYOUTS.wide.desc.replace("drawn over a section of a two-storey commercial building at dusk", "of a commercial building, drawn top to bottom");

// ---------- the drawing on the page ----------

const touchFirst = () => matchMedia("(hover: none)").matches;

function buildRiser(figure, cards) {
  // Resolves once the drawing has been drawn and its energize motion is over (at once under reduced motion).
  let onSettled;
  const settled = new Promise((resolve) => { onSettled = resolve; });
  const stage = figure.querySelector(".hm-stage");
  const readout = figure.querySelector(".hm-readout");
  const byNumber = new Map(cards.map((c) => [c.number, c]));
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  let mode = null, tags = new Map(), anchors = {}, shown = null, touchTap = false, energized = false, hideTimer = 0;

  // Tags the typed words do not find are dimmed, and stay so when a turned phone redraws the sheet.
  let found = null;
  const dim = () => tags.forEach((tag, number) => tag.classList.toggle("is-dim", found !== null && !found.has(number)));

  function readoutMode() {
    if (mode === "wide") return "float";
    return figure.clientWidth >= 680 ? "side" : "sheet";
  }

  function fill(number) {
    const card = byNumber.get(number), place = PLACES[number];
    readout.replaceChildren(
      h("p", { class: "hm-r-head" }, h("span", { class: "hm-num", text: number }), " ", card.title),
      h("p", { class: "hm-r-q", text: place.q }),
      h("p", { class: "hm-r-fig" }, h("span", { text: place.fig })),
      h("p", { class: "hm-r-note", text: place.note }),
      h("p", { class: "hm-r-job", text: "A practice job from the card, not a figure for this building." }),
      h("a", { class: "hm-r-open", href: cardUrl(number) }, `Open card ${number}`, h("span", { "aria-hidden": "true", class: "hm-arrow", text: "→" })),
      ...(readoutMode() === "sheet" ? [h("button", { type: "button", class: "hm-r-close", text: "Close", onclick: () => hide(true) })] : []),
    );
  }

  function position(tag) {
    const m = readoutMode();
    readout.dataset.mode = m;
    if (m !== "float") { readout.style.left = readout.style.top = ""; return; }
    const box = stage.getBoundingClientRect(), t = tag.getBoundingClientRect();
    const rw = readout.offsetWidth, rh = readout.offsetHeight, pad = 10;
    let left = t.right - box.left + 12;
    if (left + rw > box.width - pad) left = t.left - box.left - rw - 12;
    left = Math.max(pad, Math.min(left, box.width - rw - pad));
    let top = t.top - box.top + t.height / 2 - rh / 2;
    top = Math.max(pad, Math.min(top, box.height - rh - pad));
    readout.style.left = `${left}px`; readout.style.top = `${top}px`;
  }

  // Light the run from the utility to the selected place, and dim the rest, so the drawing teaches how
  // the building is fed. No selection lights everything.
  function trace(number) {
    const feeds = number ? anchors[number].feeds : null;
    figure.classList.toggle("is-trace", Boolean(feeds));
    stage.querySelectorAll("[data-k]").forEach((el) => el.classList.toggle("is-path", Boolean(feeds) && onPath(el.dataset.k, feeds)));
  }

  function select(number) {
    tags.forEach((t, n) => t.classList.toggle("is-on", n === number));
    stage.querySelectorAll(".leader, .leader-dot").forEach((l) => l.classList.toggle("is-on", l.dataset.card === number));
    trace(number);
  }

  function show(number) {
    clearTimeout(hideTimer);
    const tag = tags.get(number);
    if (!tag) return;
    if (shown !== number) { fill(number); shown = number; }
    select(number);
    readout.hidden = false;
    figure.classList.add("has-readout");
    position(tag);
  }

  function hide(now) {
    clearTimeout(hideTimer);
    const go = () => {
      if (readoutMode() === "side") { idle(); return; }
      readout.hidden = true; shown = null;
      figure.classList.remove("has-readout");
      select(null);
    };
    if (now) go(); else hideTimer = setTimeout(go, 160);
  }

  function idle() { // the side panel's resting words
    shown = null;
    select(null);
    readout.dataset.mode = "side";
    readout.hidden = false;
    readout.replaceChildren(
      h("p", { class: "hm-r-q", text: touchFirst() ? "Tap a numbered tag." : "Point at a numbered tag, or tab to one." }),
      h("p", { class: "hm-r-note", text: "Each tag is a card, placed where its question comes up. You will see the question, one figure from the card's practice job, and the run that feeds that place." }));
  }

  function draw() {
    const next = figure.clientWidth >= 960 ? "wide" : "tall";
    if (next === mode) { if (shown) position(tags.get(shown)); return; }
    mode = next;
    const L = LAYOUTS[mode];
    figure.dataset.layout = mode;
    const svg = sv("svg", { viewBox: L.vb.join(" "), class: "hm-svg", role: "img", "aria-labelledby": "hm-riser-title hm-riser-desc" });
    sv("title", { id: "hm-riser-title" }, svg).textContent = "Riser diagram of a commercial building, with a tag for each card";
    sv("desc", { id: "hm-riser-desc" }, svg).textContent = L.desc;
    const sheet = new Sheet(svg);
    L.draw(sheet);
    anchors = sheet.anchors;
    const [vx, vy, vw, vh] = L.vb;
    const layer = h("div", { class: "hm-tags" });
    tags = new Map();
    // Tags go in the order the system energizes, utility first, so Tab walks the riser downward.
    for (const [number, at] of Object.entries(anchors)) {
      const card = byNumber.get(number), place = PLACES[number];
      if (!card) continue;
      const tag = h("a", { class: "hm-tag", href: cardUrl(number), "data-card": number,
        style: `left:${((at.tx - vx) / vw) * 100}%;top:${((at.ty - vy) / vh) * 100}%`,
        "aria-label": `Card ${number}, ${card.title}. ${place.q} Practice figure: ${place.fig}.`,
        "aria-describedby": "hm-practice" }, h("span", { text: number }));
      tag.addEventListener("pointerenter", (e) => { if (e.pointerType === "mouse") show(number); });
      tag.addEventListener("pointerleave", (e) => { if (e.pointerType === "mouse") hide(); });
      // Noted before the tap gives the tag focus, which shows its question too.
      tag.addEventListener("pointerdown", (e) => { touchTap = e.pointerType !== "mouse" && shown !== number; });
      tag.addEventListener("focus", () => show(number));
      tag.addEventListener("blur", () => { if (!figure.contains(document.activeElement) || !readout.contains(document.activeElement)) hide(); });
      tag.addEventListener("click", (e) => {
        // A tap first shows the question; a second tap on the same tag, or the button, opens the card.
        if (touchTap) { e.preventDefault(); show(number); }
        touchTap = false;
      });
      tags.set(number, tag);
      layer.append(tag);
    }
    stage.replaceChildren(svg, layer);
    dim();
    if (!energized && !reduced.matches) {
      figure.classList.add("is-energizing");
      const last = Math.max(...[...svg.querySelectorAll("[style*='--d']")].map((n) => parseFloat(n.style.getPropertyValue("--d")) || 0));
      setTimeout(() => { figure.classList.remove("is-energizing"); onSettled(); }, 300 + (last + 1) * 190 + 700);
    } else if (!energized) setTimeout(onSettled, 0);
    energized = true;
    figure.classList.add("is-live");
    shown = null;
    if (readoutMode() === "side") idle(); else { readout.hidden = true; figure.classList.remove("has-readout"); }
  }

  readout.addEventListener("pointerenter", () => clearTimeout(hideTimer));
  readout.addEventListener("pointerleave", (e) => { if (e.pointerType === "mouse") hide(); });
  readout.addEventListener("focusout", (e) => { if (!readout.contains(e.relatedTarget) && !(e.relatedTarget && e.relatedTarget.classList.contains("hm-tag"))) hide(); });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && shown) { const tag = tags.get(shown); hide(true); if (tag && readout.contains(document.activeElement)) tag.focus(); }
  });
  document.addEventListener("pointerdown", (e) => {
    if (shown && !readout.contains(e.target) && !(e.target.closest && e.target.closest(".hm-tag"))) hide(true);
  });
  new ResizeObserver(() => draw()).observe(figure);
  // Fans turn and the car's charge bar moves only while the drawing is on screen.
  if ("IntersectionObserver" in window) {
    new IntersectionObserver((entries) => figure.classList.toggle("is-awake", entries[0].isIntersecting)).observe(figure);
  }
  draw();
  return {
    settled,
    filter(match) { found = match; dim(); },
  };
}

// ---------- the card list ----------

function haystack(card, group) {
  const place = PLACES[card.number] || {};
  return [card.number, card.title, card.blurb, place.q, place.words, group.name].join(" ").toLowerCase();
}

export function matches(text, query) {
  const words = query.toLowerCase().replace(/[^a-z0-9.%/ -]+/g, " ").split(/\s+/).filter(Boolean);
  if (!words.length) return true;
  const tokens = text.split(/[^a-z0-9.%/-]+/).filter(Boolean);
  return words.every((w) => tokens.some((t) => t.startsWith(w)) || text.includes(w));
}

// The cards a typed query finds, by number, in the order given.
export function findCards(cards, query) {
  return cards.filter((card) => {
    const group = GROUPS.find((g) => g.cards.includes(card.number));
    return group && matches(haystack(card, group), query);
  }).map((card) => card.number);
}

// While a card's picture loads, its slot already shows the picture's own frame with the card's figure, drawn
// where and as large as the finished picture draws it (kit/thumb.js THUMB.figure), so nothing jumps when the
// drawing arrives and no slot sits blank. Only the figure's spelling is shortened, the way the pictures write it.
export const THUMB_FIGURE = { x: 22, y: 252, size: 46 };
export const thumbFigure = (fig) => String(fig).replace(/ percent$/, "%").replace(/ hours$/, " h");

function waitingThumb(card) {
  const place = PLACES[card.number];
  const drawing = sv("svg", { class: "stage stage-thumb hm-thumb-scene hm-thumb-wait", viewBox: "0 0 480 270", "aria-hidden": "true", focusable: "false" });
  sv("rect", { x: 0, y: 0, width: 480, height: 270, class: "hm-wait-sheet" }, drawing);
  if (place) {
    const t = sv("text", { x: THUMB_FIGURE.x, y: THUMB_FIGURE.y, "font-size": THUMB_FIGURE.size, class: "t t-big tb-fig" }, drawing);
    t.textContent = thumbFigure(place.fig);
  }
  return drawing;
}

function buildList(root, cards, onFilter, scenes = []) {
  const byNumber = new Map(cards.map((c) => [c.number, c]));
  const groups = h("div", { class: "hm-groups" });
  const rows = [];
  for (const group of GROUPS) {
    const live = group.cards.map((n) => byNumber.get(n)).filter(Boolean);
    if (!live.length) continue;
    const list = h("ul", { class: "hm-group-cards" });
    const section = h("section", { class: "hm-group", "aria-labelledby": `hm-g-${group.id}` },
      h("h3", { id: `hm-g-${group.id}`, text: group.name }), list);
    for (const card of live) {
      const place = PLACES[card.number];
      // A card with a live scene never shows its old picture here; one without keeps it.
      const slot = h("div", { class: "hm-thumb", "aria-hidden": "true" }, scenes.includes(card.tool) ? waitingThumb(card)
        : h("img", { src: IMAGES + card.image, alt: "", width: 960, height: 540, loading: "lazy", decoding: "async" }));
      const item = h("li", { class: "hm-item", "data-card": card.number },
        h("a", { class: "hm-item-link", href: cardUrl(card.number) },
          slot,
          h("span", { class: "hm-item-text" },
            h("span", { class: "hm-num", text: card.number }),
            h("span", { class: "hm-item-q", text: place ? place.q : card.title }),
            h("span", { class: "hm-item-title", text: card.title }))),
        h("a", { class: "hm-item-lesson", href: REPO + card.lesson }, "Lesson", h("span", { class: "hm-sr", text: `: ${card.title}` })));
      rows.push({ card, item, section, text: haystack(card, group), slot });
      list.append(item);
    }
    groups.append(section);
  }
  const input = root.querySelector("#hm-find");
  const count = root.querySelector("#hm-count");
  const empty = h("p", { class: "hm-empty", hidden: true });
  function apply() {
    const q = input.value.trim();
    const hit = new Set();
    for (const row of rows) {
      const ok = matches(row.text, q);
      row.item.hidden = !ok;
      if (ok) hit.add(row.card.number);
    }
    groups.querySelectorAll(".hm-group").forEach((sec) => { sec.hidden = !sec.querySelector(".hm-item:not([hidden])"); });
    count.textContent = q ? `${hit.size} of ${rows.length} cards match` : `${rows.length} cards`;
    empty.hidden = hit.size > 0;
    empty.textContent = hit.size ? "" : `No card matches "${q}". Try a plain word such as breaker, wire, charger or bend.`;
    onFilter(q ? hit : null);
  }
  input.addEventListener("input", apply);
  root.querySelector(".hm-list").replaceChildren(groups, empty);
  apply();
  return rows;
}

// A card's own live scene draws its picture: docs/site/scenes/<tool>.js with py/first/<tool>.json, as a
// still thumbnail. Cards within a few screens of the view load first; the rest follow one at a time while
// the page is idle, so on a normal connection each picture is drawn before it is scrolled to.
function watchThumbs(rows, scenes, firsts = {}) {
  const pending = new Set(rows.filter((r) => scenes.includes(r.card.tool)));
  if (!pending.size) return;
  const load = (row) => (pending.delete(row) ? sceneThumb(row, firsts[row.card.tool]).catch(() => {}) : Promise.resolve());
  if ("IntersectionObserver" in window) {
    const io = new IntersectionObserver((entries) => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue;
        io.unobserve(entry.target);
        const row = rows.find((r) => r.slot === entry.target);
        if (row) load(row);
      }
    }, { rootMargin: "1600px 0px" });
    pending.forEach((r) => io.observe(r.slot));
  }
  const idle = window.requestIdleCallback ? (f) => window.requestIdleCallback(f, { timeout: 1500 }) : (f) => setTimeout(f, 120);
  const next = () => {
    const row = pending.values().next().value;
    if (row) load(row).then(() => idle(next));
  };
  idle(next);
}

async function sceneThumb(row, stamp) {
  const tool = row.card.tool;
  // The first result carries its own id, so a new deploy never pairs a scene with an older result.
  const [kit, scene, first] = await Promise.all([
    import("./kit/instrument.js"), import(`./scenes/${tool}.js`),
    fetch(`py/first/${tool}.json${stamp ? `?v=${stamp}` : ""}`).then((r) => { if (!r.ok) throw new Error(String(r.status)); return r.json(); })]);
  if (typeof kit.thumbnail !== "function") return;
  const node = await kit.thumbnail(scene.default, first);
  if (node instanceof Element) { node.classList.add("hm-thumb-scene"); row.slot.replaceChildren(node); }
}

// ---------- warming the calculator ----------

// Python's own files in the pinned folder (the same five sw.js keeps as "core"), then this site's
// calculators. Fetched at low priority into the browser's cache once the drawing is done, so the first
// card opened starts without the download. Never when the browser asks to save data or the connection
// is 2G, and never twice.
const PYTHON_FILES = ["pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"];

export function warmCalculator(manifest, doc = document, net = globalThis.navigator && navigator.connection) {
  if (!manifest || !manifest.pyodide || doc.querySelector("link[data-warm]")) return [];
  if (net && (net.saveData || /(^|-)2g$/.test(net.effectiveType || ""))) return [];
  const urls = [...PYTHON_FILES.map((name) => manifest.pyodide + name),
    `py/fieldcraft.zip?v=${manifest.bundle}`, `py/bridge.py?v=${manifest.bundle}`, `worker.mjs?v=${manifest.assets}`];
  for (const href of urls) {
    const link = doc.createElement("link");
    link.rel = "prefetch";
    link.href = href;
    if (href.startsWith("https://")) link.crossOrigin = "anonymous";
    link.dataset.warm = "";
    doc.head.append(link);
  }
  return urls;
}

async function start() {
  document.documentElement.dataset.home = "on";
  if (touchFirst()) {
    const hint = document.querySelector(".hm-hint");
    if (hint) hint.textContent = "Or tap a numbered tag on the drawing.";
  }
  const listRoot = document.getElementById("cards");
  const figure = document.getElementById("hm-riser");
  let cards, manifest;
  try {
    [cards, manifest] = await Promise.all(["cards.json", "py/manifest.json"].map((u) =>
      fetch(u, { cache: "no-cache" }).then((r) => { if (!r.ok) throw new Error(`Could not load ${u} (${r.status}).`); return r.json(); })));
  } catch (error) {
    listRoot.querySelector(".hm-list").replaceChildren(h("p", { class: "hm-empty", text: `The card list could not load. ${error.message}` }));
    return;
  }
  const live = cards.filter((c) => manifest.tools[c.tool]);
  let riser = { filter() {} };
  const rows = buildList(listRoot, live, (hit) => riser.filter(hit), manifest.scenes || []);
  try {
    figure.hidden = false; // shown first, so the drawing measures its real width
    riser = buildRiser(figure, live.filter((c) => PLACES[c.number]));
    riser.settled.then(() => {
      const later = globalThis.requestIdleCallback || ((fn) => setTimeout(fn, 200));
      later(() => warmCalculator(manifest), { timeout: 3000 });
    });
  } catch (error) {
    figure.hidden = true; // the cards below still work
    console.warn("The drawing could not be drawn:", error);
  }
  watchThumbs(rows, manifest.scenes || [], manifest.first || {});
  if (figure.hidden) warmCalculator(manifest); // no drawing to wait for
}

if (typeof document !== "undefined") start();
