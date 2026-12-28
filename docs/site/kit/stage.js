// Drawing helpers for a card's live picture. Pixels only: nothing here works out an electrical number.
// Every number a scene shows is an input or is read out of the calculator's own result with pick() or
// numberIn(). Colours come from the tokens in site.css through class names, never from a scene.

export const SVG_NS = "http://www.w3.org/2000/svg";

const doc = () => globalThis.document;

// ---------- elements ----------

// svg("line", { x1: 0, class: "ln" }, child, ...). `text` sets the words; `style` takes an object of custom
// properties or styles; null, undefined and false attributes are left off.
export function svg(tag, attrs, ...children) {
  const node = doc().createElementNS(SVG_NS, tag);
  for (const [key, value] of Object.entries(attrs || {})) {
    if (value === undefined || value === null || value === false) continue;
    if (key === "text") node.textContent = String(value);
    else if (key === "style" && typeof value === "object") {
      for (const [name, v] of Object.entries(value)) node.style.setProperty(name, String(v));
    } else node.setAttribute(key, value === true ? "" : String(value));
  }
  for (const child of children.flat()) {
    if (child === null || child === undefined || child === false) continue;
    node.append(typeof child === "object" ? child : doc().createTextNode(String(child)));
  }
  return node;
}

// Set attributes on an existing node (same rules as svg()).
export function attr(node, attrs) {
  for (const [key, value] of Object.entries(attrs)) {
    if (value === undefined || value === null || value === false) node.removeAttribute(key);
    else if (key === "text") node.textContent = String(value);
    else node.setAttribute(key, value === true ? "" : String(value));
  }
  return node;
}

export function group(parent, attrs) {
  const g = svg("g", attrs);
  if (parent) parent.append(g);
  return g;
}

export function clear(node) {
  while (node.firstChild) node.firstChild.remove();
  return node;
}

// ---------- reading the result ----------

// pick(result, "answer.duty checked at MSB") or pick(result, ["answer", "a key with. a dot"]).
// Throws when any step of the path is missing, so a renamed answer breaks loudly, never silently.
export function pick(source, path) {
  const parts = Array.isArray(path) ? path : String(path).split(".");
  let value = source;
  for (const part of parts) {
    if (value === null || value === undefined || !(part in Object(value))) {
      throw new Error(`The result has no ${parts.join(" › ")} (missing at “${part}”).`);
    }
    value = value[part];
  }
  return value;
}

// Like pick, but gives `fallback` when the path is missing. For optional lines such as a motor contribution.
export function maybe(source, path, fallback = undefined) {
  try { return pick(source, path); } catch { return fallback; }
}

// The nth number written in one of the engine's own lines: numberIn("16,726 A (line ...) against 10,000 A", 1)
// is 10000. Reading only: thousands commas are dropped, nothing is converted. Throws when there is none.
export function numberIn(textValue, n = 0) {
  const found = String(textValue).match(/-?\d[\d,]*(?:\.\d+)?/g) || [];
  if (n >= found.length) throw new Error(`No number ${n + 1} in “${textValue}”.`);
  return Number(found[n].replace(/,/g, ""));
}

// The first number after a phrase: numberAfter("... against 10,000 A, 167%", "against") is 10000.
export function numberAfter(textValue, phrase) {
  const s = String(textValue);
  const at = s.indexOf(phrase);
  if (at < 0) throw new Error(`No “${phrase}” in “${textValue}”.`);
  return numberIn(s.slice(at + phrase.length), 0);
}

// A step of the worksheet by the start of its label, for numbers the engine shows only in its work.
export function step(result, labelStart) {
  const found = (result.steps || []).find((s) => String(s.label).startsWith(labelStart));
  if (!found) throw new Error(`The work has no step starting “${labelStart}”.`);
  return found;
}

// The check whose name starts with `prefix` (compared without capitals), or null.
export function check(result, prefix) {
  const p = String(prefix).toLowerCase();
  return (result.checks || []).find((c) => String(c.name).toLowerCase().startsWith(p)) || null;
}

// The tool's own worst state across its checks: fail, hold, marginal, pass, or null with no checks.
const ORDER = ["fail", "hold", "marginal", "pass"];
export function worst(states) {
  const list = [...states].filter(Boolean);
  for (const s of ORDER) if (list.includes(s)) return s;
  return null;
}

// ---------- numbers and words ----------

// num(16726) "16,726"; num(3.5, { digits: 2 }) "3.5"; num(0.002649, { sig: 3 }) "0.00265". Display only.
export function num(value, { digits = 0, min = 0, sig } = {}) {
  const x = Number(value);
  if (!Number.isFinite(x)) return String(value);
  const options = sig ? { maximumSignificantDigits: sig } : { maximumFractionDigits: digits, minimumFractionDigits: min };
  return x.toLocaleString("en-US", options);
}

// The words with "a" or "an" in front, by how a figure is read aloud: an 80 A, an 18,000 A, a 110 A. The same
// rule as article() in src/ohmni_calc/core.py.
export function article(said, cap = false) {
  const words = String(said);
  const lead = /^\d[\d,]*/.exec(words);
  const digits = lead ? lead[0] : "";
  const first = digits.includes(",") ? digits.split(",")[0] : digits.slice(0, digits.length % 3 || 3);
  const an = first.startsWith("8") || first === "11" || first === "18";
  return `${cap ? "A" : "a"}${an ? "n" : ""} ${words}`;
}

// SIZED is for a tool that sizes something and has nothing to pass or fail. NOT CHECKED is for a check
// that could have been made and was not.
export const STATE_WORDS = { pass: "PASS", marginal: "MARGINAL", hold: "HOLD", fail: "FAIL", refused: "REFUSED", none: "NOT CHECKED", sized: "SIZED" };

const WARNINGS = ["fail", "hold", "marginal"];

/**
 * The state and word the big answer shows: the scene's own headline state, never softer than the tool's
 * worst check, whatever the scene says. A scene may call a job SIZED or NOT CHECKED only when the tool gave
 * no MARGINAL, HOLD or FAIL; a PASS from the tool does not lift them. The headline's own word goes with its
 * own state only, never with one put in its place.
 *
 * A scene may soften one named check, and only with a reason it writes down:
 *   softer: [{ check: /no management, against the limit$/, atLeast: "hold", reason: "..." }]
 * That check then counts as no worse than `atLeast` (still a warning, if it is one); every other check
 * counts as the tool gave it.
 */
export function headlineState(head, result, scene = null) {
  const floor = toolFloor(result, scene);
  let state = (head && head.state) || floor || "none";
  if (WARNINGS.includes(floor) && RANK[state] < RANK[floor]) state = floor;
  const word = head && head.word && state === head.state ? head.word : STATE_WORDS[state] || String(state).toUpperCase();
  return { state, word };
}

const RANK = { fail: 4, hold: 3, marginal: 2, pass: 1, sized: 0, none: 0 };

/** The worst check the big answer may not go below, with a scene's written-down softenings applied. */
export function toolFloor(result, scene = null) {
  const softer = (scene && Array.isArray(scene.softer) ? scene.softer : []).filter((s) => s && s.check && String(s.reason || "").trim());
  const named = (c) => softer.find((s) => (s.check instanceof RegExp ? s.check.test(String(c.name)) : String(c.name).startsWith(String(s.check))));
  return worst(((result && result.checks) || []).map((c) => {
    const s = named(c);
    return s && RANK[c.state] > RANK[s.atLeast] ? s.atLeast : c.state;
  }));
}

// ---------- inputs ----------

/** A value written the way the field already holds it: a number for a number, text for a field kept as text. */
export function keepType(before, value) {
  if (typeof before === "string" && typeof value === "number" && Number.isFinite(value)) return String(Number(value.toPrecision(12)));
  if (typeof before === "number" && typeof value === "string" && /^-?(\d+\.?\d*|\.\d+)$/.test(value.trim())) return Number(value);
  return value;
}

/** Sets inputs at a dotted path ("segments.0.length_ft"), keeping the field's own type. Throws if the path is not there. */
export function setInput(inputs, path, value) {
  const parts = String(path).split(".");
  let node = inputs;
  for (const part of parts.slice(0, -1)) {
    if (node === null || typeof node[part] !== "object" || node[part] === null) throw new Error(`The inputs have no ${path}.`);
    node = node[part];
  }
  const key = parts[parts.length - 1];
  node[key] = keepType(node[key], value);
  return inputs;
}

/** A knob option as { value, label }: given as one, or a plain value; true and false read yes and no. */
export function optionOf(o) {
  if (o && typeof o === "object" && "value" in o) return { value: o.value, label: String(o.label ?? o.value) };
  return { value: o, label: o === true ? "yes" : o === false ? "no" : String(o) };
}

/** Two option or input values are the same choice: 0.25 and "0.25" are, false and "no" are not. */
export function sameValue(a, b) {
  if (a === b) return true;
  if (typeof a === "boolean" || typeof b === "boolean" || a === null || b === null) return false;
  return String(a) === String(b) || (a !== "" && b !== "" && Number.isFinite(Number(a)) && Number(a) === Number(b));
}

// ---------- motion ----------

export function reducedMotion() {
  return Boolean(globalThis.matchMedia && globalThis.matchMedia("(prefers-reduced-motion: reduce)").matches);
}

// Whether this frame may animate: never while a knob is dragged, in a thumbnail, on the first frame, or
// when the person has asked for less motion.
export function animate(frame) {
  return Boolean(frame && frame.previous && !frame.moving && !frame.thumb && !reducedMotion());
}

const tweens = new WeakMap();

// tween(node, { x: 10, width: 40 }, frame): moves numeric attributes from where they are to the new values
// in about 200 ms when the frame may animate, else sets them at once. A new call replaces a running one.
export function tween(node, target, frame, ms = 200) {
  const running = tweens.get(node);
  if (running) running.cancel();
  if (!animate(frame) || !globalThis.requestAnimationFrame) { attr(node, target); return; }
  const from = {};
  for (const key of Object.keys(target)) {
    const now = parseFloat(node.getAttribute(key));
    from[key] = Number.isFinite(now) ? now : Number(target[key]);
  }
  let stop = false;
  const start = globalThis.performance.now();
  const tick = (t) => {
    if (stop) return;
    const k = Math.max(0, Math.min(1, (t - start) / ms));  // a frame's time can fall just before start
    const e = 1 - (1 - k) ** 3;
    for (const key of Object.keys(target)) node.setAttribute(key, String(from[key] + (target[key] - from[key]) * e));
    if (k < 1) globalThis.requestAnimationFrame(tick); else tweens.delete(node);
  };
  tweens.set(node, { cancel: () => { stop = true; } });
  globalThis.requestAnimationFrame(tick);
}

// tweenValue(from, to, frame, onStep): for anything that is not an attribute, such as a path rebuilt from a number.
export function tweenValue(key, from, to, frame, onStep, ms = 200) {
  const running = tweens.get(key);
  if (running) running.cancel();
  if (!animate(frame) || !globalThis.requestAnimationFrame || from === to || !Number.isFinite(from)) { onStep(to); return; }
  let stop = false;
  const start = globalThis.performance.now();
  const tick = (t) => {
    if (stop) return;
    const k = Math.max(0, Math.min(1, (t - start) / ms));  // a frame's time can fall just before start
    onStep(from + (to - from) * (1 - (1 - k) ** 3));
    if (k < 1) globalThis.requestAnimationFrame(tick); else tweens.delete(key);
  };
  tweens.set(key, { cancel: () => { stop = true; } });
  globalThis.requestAnimationFrame(tick);
}

// ---------- text ----------

// label(parent, "Panel LA", { x, y, size: 20, max: 160, anchor: "middle", cls: "t-strong" }).
// Shrinks the words to fit `max` drawing units, down to 70 percent, then squeezes them; never lets them run
// over a neighbour. Call setLabel to change the words later; it fits again.
export function label(parent, words, { x = 0, y = 0, size = 18, max = 0, anchor = "start", cls = "", weight, baseline } = {}) {
  const node = svg("text", { x, y, class: `t ${cls}`.trim(), "text-anchor": anchor, "font-size": size,
    "font-weight": weight, "dominant-baseline": baseline });
  node.dataset.size = String(size);
  node.dataset.max = String(max || 0);
  if (parent) parent.append(node);
  setLabel(node, words);
  return node;
}

export function setLabel(node, words, max) {
  const s = String(words);
  if (max !== undefined) node.dataset.max = String(max);
  if (node.textContent !== s) {
    node.textContent = "";
    // Neither Inter nor Space Grotesk carries the square root sign, so it falls back to a system font whose
    // bar runs into the top of the figure after it. It is set a little larger, in its own piece, so
    // the bar clears the figure. See .root-sign in site.css.
    if (s.includes("√")) {
      for (const [n, part] of s.split("√").entries()) {
        if (n) node.append(svg("tspan", { class: "root-sign", text: "√" }));
        if (part) node.append(part);
      }
    } else node.textContent = s;
  }
  fit(node);
  return node;
}

// The least drawing units a word may be set at on this sheet, so it reads at 11 px or more on a phone 360 px
// wide. The page sets it on a tall sheet (`data-min-text`); labels keep to it only where the scene asks
// (`textFloor: true`, which sets `data-floor-all`), the kit's own symbol letters always. Wide sheets have
// none, so a wide drawing never changes.
export const PHONE_PICTURE = 310;   // CSS px: the tall picture's width on a phone 360 px wide
export function textFloorFor(width) { return (11 * width) / PHONE_PICTURE; }
function sheetOf(node) { return node && (node.ownerSVGElement || null); }
function floorOf(node, all = false) {
  const sheet = sheetOf(node);
  if (!sheet || !sheet.dataset || !sheet.dataset.minText) return 0;
  if (all && !sheet.dataset.floorAll) return 0;
  return Number(sheet.dataset.minText) || 0;
}

export function fit(node) {
  const floor = floorOf(node, true);
  const size = Math.max(Number(node.dataset.size || 18), floor);
  const max = Number(node.dataset.max || 0);
  node.setAttribute("font-size", String(size));
  node.removeAttribute("textLength");
  node.removeAttribute("lengthAdjust");
  if (!max || typeof node.getComputedTextLength !== "function" || !node.isConnected) return node;
  let width = 0;
  try { width = node.getComputedTextLength(); } catch { return node; }
  if (width <= max || width === 0) return node;
  const smaller = Math.max(size * 0.7, (size * max) / width, floor);
  node.setAttribute("font-size", String(smaller));
  const now = (width * smaller) / size;
  if (now > max) { node.setAttribute("textLength", String(max)); node.setAttribute("lengthAdjust", "spacingAndGlyphs"); }
  return node;
}

// Split words into lines (at most `most`), each as long as fits the room at the node's own size, so a long
// sentence reads at full size on two lines and is never squeezed onto one.
export function wrapLines(node, words, room, most = 3) {
  const width = (t) => {
    node.dataset.max = "0";
    setLabel(node, t);
    try { const w = node.getComputedTextLength(); if (w) return w; } catch { /* no layout */ }
    return t.length * Number(node.dataset.size || 14) * 0.55;
  };
  const out = [];
  let rest = words || "";
  while (rest && out.length < most - 1 && width(rest) > room) {
    const parts = rest.split(" ");
    let k = parts.length - 1;
    while (k > 1 && width(parts.slice(0, k).join(" ")) > room) k--;
    out.push(parts.slice(0, k).join(" "));
    rest = parts.slice(k).join(" ");
  }
  out.push(rest);
  return out;
}

// Fit every label in a drawing again, after the fonts arrive or the layout changes.
export function refit(root) {
  const all = floorOf(root.querySelector && root.querySelector("text"), true) > 0;
  root.querySelectorAll(all ? "text[data-size]" : "text[data-max]").forEach((n) => { if (all || Number(n.dataset.max)) fit(n); });
}

// Two or more lines of words, one under the other.
export function lines(parent, rows, { x = 0, y = 0, size = 16, gap = 1.3, anchor = "start", cls = "", max = 0 } = {}) {
  const g = group(parent, { class: "lines" });
  rows.forEach((row, i) => {
    const r = typeof row === "string" ? { text: row } : row;
    label(g, r.text, { x, y: y + i * size * gap, size: r.size || size, anchor, cls: `${cls} ${r.cls || ""}`, max });
  });
  return g;
}

// ---------- drawing conventions ----------

const arrowHead = (x, y, angle, size) => {
  const a = Math.PI / 7;
  const p1 = [x - size * Math.cos(angle - a), y - size * Math.sin(angle - a)];
  const p2 = [x - size * Math.cos(angle + a), y - size * Math.sin(angle + a)];
  return `M${x},${y} L${p1[0]},${p1[1]} L${p2[0]},${p2[1]} Z`;
};

// A dimension line between two points with extension lines, arrowheads at both ends and the value written
// along it, the way a drawing shows a length. `offset` moves it off the part, perpendicular to it.
// `side` puts the words on one side of the line (1 or -1, in the line's own normal); by default they go
// away from the part. The words never sit on the line itself.
export function dimension(parent, { x1, y1, x2, y2, text = "", offset = 0, size = 16, ext = 8, cls = "", side: textSide = 0 }) {
  const g = group(parent, { class: `dim ${cls}`.trim() });
  const update = (o) => {
    clear(g);
    const ang = Math.atan2(o.y2 - o.y1, o.x2 - o.x1);
    const nx = -Math.sin(ang), ny = Math.cos(ang);
    const off = o.offset ?? offset;
    const a = [o.x1 + nx * off, o.y1 + ny * off], b = [o.x2 + nx * off, o.y2 + ny * off];
    if (off) {
      g.append(svg("line", { x1: o.x1 + nx * 3 * Math.sign(off), y1: o.y1 + ny * 3 * Math.sign(off), x2: a[0] + nx * ext * Math.sign(off), y2: a[1] + ny * ext * Math.sign(off), class: "dim-ext" }));
      g.append(svg("line", { x1: o.x2 + nx * 3 * Math.sign(off), y1: o.y2 + ny * 3 * Math.sign(off), x2: b[0] + nx * ext * Math.sign(off), y2: b[1] + ny * ext * Math.sign(off), class: "dim-ext" }));
    }
    const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
    const head = Math.min(10, length / 3);
    g.append(svg("line", { x1: a[0], y1: a[1], x2: b[0], y2: b[1], class: "dim-line" }));
    if (length > 6) {
      g.append(svg("path", { d: arrowHead(b[0], b[1], ang, head), class: "dim-head" }));
      g.append(svg("path", { d: arrowHead(a[0], a[1], ang + Math.PI, head), class: "dim-head" }));
    }
    if (o.text ?? text) {
      const mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2;
      let deg = (ang * 180) / Math.PI;
      if (deg > 90 || deg < -90) deg += 180;
      const side = o.side || textSide || Math.sign(off) || -1;
      const tx = mx + nx * side * (size * 0.8), ty = my + ny * side * (size * 0.8);
      const t = label(g, o.text ?? text, { x: tx, y: ty, size, anchor: "middle", cls: "dim-text", baseline: "middle" });
      t.setAttribute("transform", `rotate(${deg} ${tx} ${ty})`);
      t.dataset.max = String(Math.max(0, length + 40));
      fit(t);
    }
  };
  update({ x1, y1, x2, y2, text, offset });
  return { node: g, update: (o) => update({ x1, y1, x2, y2, text, offset, ...o }) };
}

// A leader from a part to its note: a dot on the part, a bent line, the words at the end.
export function leader(parent, { from, to, text = "", size = 15, anchor, cls = "", max = 0 }) {
  const g = group(parent, { class: `leader ${cls}`.trim() });
  const shelf = to[0] >= from[0] ? 14 : -14;
  g.append(svg("circle", { cx: from[0], cy: from[1], r: 2.6, class: "leader-dot" }));
  g.append(svg("polyline", { points: `${from[0]},${from[1]} ${to[0]},${to[1]} ${to[0] + shelf},${to[1]}`, class: "leader-line" }));
  const rows = Array.isArray(text) ? text : [text];
  const a = anchor || (shelf > 0 ? "start" : "end");
  rows.forEach((row, i) => label(g, row, { x: to[0] + shelf + (shelf > 0 ? 5 : -5), y: to[1] + size * 0.35 + i * size * 1.25, size, anchor: a, cls: "leader-text", max }));
  return g;
}

// ---------- conductors in their common colours ----------

// Which colour set an AC system takes, from its voltage: "480" (brown, orange, yellow, gray), "208" (black,
// red, blue, white), "240" single-phase (black, red, white), "dc" (red, black), or "plain" ink.
export function system(volts, phase = 3) {
  const v = Number(volts);
  if (phase === 1 || phase === "1") return v >= 200 && v <= 250 ? "240" : "plain";
  if (v >= 440 && v <= 500) return "480";
  if (v >= 200 && v <= 220) return "208";
  return "plain";
}

const WIRES = { "480": ["a", "b", "c", "n", "egc"], "208": ["a", "b", "c", "n", "egc"], "240": ["a", "b", "n", "egc"],
  dc: ["pos", "neg", "egc"], plain: ["a", "b", "c", "n", "egc"] };

// Parallel offset copies of a polyline, one per wire, each in its phase colour. Returns { node, update(points) }.
// `wires` defaults to the system's own set; pass ["a","b","c"] for phase wires only.
export function conductors(parent, points, { sys = "plain", wires, gap = 4.5, width = 2.6, cls = "" } = {}) {
  const set = wires || WIRES[sys] || WIRES.plain;
  const g = group(parent, { class: `wires sys-${sys} ${cls}`.trim() });
  const paths = set.map((w) => {
    const p = svg("polyline", { class: `wire w-${w}`, "stroke-width": width, fill: "none" });
    g.append(p);
    return p;
  });
  const update = (pts) => {
    const half = (set.length - 1) / 2;
    set.forEach((w, i) => paths[i].setAttribute("points", offsetLine(pts, (i - half) * gap).map((p) => p.join(",")).join(" ")));
  };
  update(points);
  return { node: g, update };
}

// A polyline moved sideways by `d`, keeping its corners square.
export function offsetLine(pts, d) {
  if (!d) return pts.map((p) => [p[0], p[1]]);
  const out = [];
  for (let i = 0; i < pts.length; i++) {
    const prev = pts[Math.max(0, i - 1)], next = pts[Math.min(pts.length - 1, i + 1)];
    const a0 = i > 0 ? Math.atan2(pts[i][1] - prev[1], pts[i][0] - prev[0]) : Math.atan2(next[1] - pts[i][1], next[0] - pts[i][0]);
    const a1 = i < pts.length - 1 ? Math.atan2(next[1] - pts[i][1], next[0] - pts[i][0]) : a0;
    const n0 = [-Math.sin(a0), Math.cos(a0)], n1 = [-Math.sin(a1), Math.cos(a1)];
    const nx = n0[0] + n1[0], ny = n0[1] + n1[1];
    const len = Math.hypot(nx, ny) || 1;
    const cos = (n0[0] * nx + n0[1] * ny) / len || 1;
    out.push([pts[i][0] + (nx / len) * (d / cos), pts[i][1] + (ny / len) * (d / cos)]);
  }
  return out;
}

// One line in the one-line convention: a single stroke, energized or not.
export function wire(parent, points, { cls = "", hot = false } = {}) {
  const p = svg("polyline", { points: points.map((q) => q.join(",")).join(" "), class: `ol ${hot ? "hot" : ""} ${cls}`.trim(), fill: "none" });
  parent.append(p);
  return p;
}

// ---------- one-line symbols ----------
// Each symbol is drawn about its own centre, vertical (power enters at the top, leaves at the bottom), at
// scale `s` (1 is about 64 drawing units tall). `rot: 90` turns it so power runs left to right. Each returns
// { node, a, b } where a and b are the two terminal points in the parent's units.

function place(parent, { x = 0, y = 0, s = 1, rot = 0, cls = "" }, h, draw) {
  const g = group(parent, { class: `sym ${cls}`.trim(), transform: `translate(${x} ${y}) rotate(${rot}) scale(${s})` });
  draw(g);
  const r = (rot * Math.PI) / 180;
  const end = (dy) => [x - Math.sin(r) * dy * s, y + Math.cos(r) * dy * s];
  return { node: g, a: end(-h), b: end(h) };
}

const ln = (g, x1, y1, x2, y2, cls = "sym-line") => g.append(svg("line", { x1, y1, x2, y2, class: cls }));
// A symbol's letter (M, G, kWh, EV, +), kept to the sheet's floor on a tall sheet, scale and all.
function letter(g, size, attrs) {
  const m = /scale\(([\d.]+)\)/.exec(g.getAttribute ? g.getAttribute("transform") || "" : "");
  const floor = floorOf(g) / (m ? Number(m[1]) || 1 : 1);
  g.append(svg("text", { class: "t sym-letter", "text-anchor": "middle", ...attrs, "font-size": Math.max(size, floor) }));
}

export const sym = {
  // Utility source: an AC source circle with a sine wave, the way a one-line shows the serving utility.
  utility(parent, o = {}) {
    return place(parent, o, 32, (g) => {
      g.append(svg("circle", { cx: 0, cy: 0, r: 22, class: "sym-body" }));
      g.append(svg("path", { d: "M-13,0 C-9,-12 -4,-12 0,0 S9,12 13,0", class: "sym-line" }));
      ln(g, 0, 22, 0, 32);
      ln(g, 0, -22, 0, -32);
    });
  },

  // Two-winding transformer as two circles. `primary` and `secondary` are "delta", "wye", "wye-grounded" or
  // null (not drawn: the inputs did not say).
  transformer(parent, o = {}) {
    const { primary = null, secondary = "wye-grounded" } = o;
    return place(parent, o, 46, (g) => {
      g.append(svg("circle", { cx: 0, cy: -12, r: 20, class: "sym-body" }));
      g.append(svg("circle", { cx: 0, cy: 12, r: 20, class: "sym-body sym-body-2" }));
      ln(g, 0, -46, 0, -32);
      ln(g, 0, 32, 0, 46);
      const winding = (kind, cy) => {
        if (kind === "delta") g.append(svg("path", { d: `M-7,${cy + 5} L7,${cy + 5} L0,${cy - 7} Z`, class: "sym-line sym-glyph" }));
        else if (kind) {
          g.append(svg("path", { d: `M0,${cy} L0,${cy + 8} M0,${cy} L-6.5,${cy - 5} M0,${cy} L6.5,${cy - 5}`, class: "sym-line sym-glyph" }));
          if (kind === "wye-grounded") {
            g.append(svg("path", { d: `M0,${cy + 8} L0,${cy + 11} M-5,${cy + 11} L5,${cy + 11} M-3,${cy + 13.5} L3,${cy + 13.5}`, class: "sym-line sym-glyph" }));
          }
        }
      };
      winding(primary, -14);
      winding(secondary, 12);
    });
  },

  // Low-voltage circuit breaker as the arc across a gap, the usual US one-line mark. `open` swings it open.
  breaker(parent, o = {}) {
    const { open = false } = o;
    return place(parent, o, 26, (g) => {
      ln(g, 0, -26, 0, -12);
      ln(g, 0, 12, 0, 26);
      g.append(svg("circle", { cx: 0, cy: -12, r: 2.4, class: "sym-dot" }));
      g.append(svg("circle", { cx: 0, cy: 12, r: 2.4, class: "sym-dot" }));
      const arc = svg("path", { d: "M0,-12 A12,12 0 0 1 0,12", class: "sym-line sym-arc" });
      if (open) arc.setAttribute("transform", "rotate(-38 0 -12)");
      g.append(arc);
    });
  },

  // Fused switch: a blade switch with a fuse below it.
  fusedSwitch(parent, o = {}) {
    return place(parent, o, 34, (g) => {
      ln(g, 0, -34, 0, -20);
      g.append(svg("circle", { cx: 0, cy: -20, r: 2.4, class: "sym-dot" }));
      ln(g, 0, -20, 9, -4);
      g.append(svg("circle", { cx: 0, cy: -2, r: 2.4, class: "sym-dot" }));
      g.append(svg("rect", { x: -5, y: 4, width: 10, height: 20, class: "sym-body" }));
      ln(g, 0, -2, 0, 34);
    });
  },

  // Non-fused disconnect: a hinged blade.
  disconnect(parent, o = {}) {
    return place(parent, o, 26, (g) => {
      ln(g, 0, -26, 0, -10);
      g.append(svg("circle", { cx: 0, cy: -10, r: 2.4, class: "sym-dot" }));
      ln(g, 0, 10, 0, 26);
      g.append(svg("circle", { cx: 0, cy: 10, r: 2.4, class: "sym-dot" }));
      ln(g, 0, 10, 11, -8);
    });
  },

  // A fuse on its own.
  fuse(parent, o = {}) {
    return place(parent, o, 22, (g) => {
      ln(g, 0, -22, 0, 22);
      g.append(svg("rect", { x: -5, y: -11, width: 10, height: 22, class: "sym-body" }));
    });
  },

  // Motor: a circle with M, its lead up (or `lead: "right"` / "left", keeping the M upright); a is the lead's end.
  motor(parent, o = {}) {
    const { lead = "top" } = o;
    if (lead !== "top") {
      const { x = 0, y = 0, s = 1, cls = "" } = o;
      const dir = lead === "right" ? 1 : -1;
      const g = group(parent, { class: `sym ${cls}`.trim(), transform: `translate(${x} ${y}) scale(${s})` });
      ln(g, dir * 17, 0, dir * 30, 0);
      g.append(svg("circle", { cx: 0, cy: 0, r: 17, class: "sym-body" }));
      letter(g, 17, { x: 0, y: 6, text: "M" });
      return { node: g, a: [x + dir * 30 * s, y], b: [x, y] };
    }
    return place(parent, o, 30, (g) => {
      ln(g, 0, -30, 0, -17);
      g.append(svg("circle", { cx: 0, cy: 0, r: 17, class: "sym-body" }));
      letter(g, 17, { x: 0, y: 6, text: "M" });
    });
  },

  // Generator: a circle with G and a sine wave under it.
  generator(parent, o = {}) {
    return place(parent, o, 30, (g) => {
      g.append(svg("circle", { cx: 0, cy: 0, r: 19, class: "sym-body" }));
      letter(g, 15, { x: 0, y: 3, text: "G" });
      g.append(svg("path", { d: "M-7,9 C-5,5 -2,5 0,9 S5,13 7,9", class: "sym-line" }));
      ln(g, 0, 19, 0, 30);
      ln(g, 0, -19, 0, -30);
    });
  },

  // Meter: a circle with kWh.
  meter(parent, o = {}) {
    return place(parent, o, 26, (g) => {
      ln(g, 0, -26, 0, -16);
      g.append(svg("circle", { cx: 0, cy: 0, r: 16, class: "sym-body" }));
      letter(g, 10.5, { x: 0, y: 4.5, text: "kWh" });
      ln(g, 0, 16, 0, 26);
    });
  },

  // Ground: three bars getting shorter.
  ground(parent, o = {}) {
    return place(parent, o, 10, (g) => {
      ln(g, 0, -10, 0, 0, "sym-line egc");
      ln(g, -11, 0, 11, 0, "sym-line egc");
      ln(g, -7, 4.5, 7, 4.5, "sym-line egc");
      ln(g, -3, 9, 3, 9, "sym-line egc");
    });
  },

  // Panelboard: a box with its bus and branch breakers.
  panel(parent, o = {}) {
    const { w = 64, h = 80 } = o;
    return place(parent, o, h / 2, (g) => {
      g.append(svg("rect", { x: -w / 2, y: -h / 2, width: w, height: h, class: "sym-body sym-gear" }));
      ln(g, 0, -h / 2 + 8, 0, h / 2 - 8, "sym-line sym-bus-thin");
      for (let i = 0; i < 4; i++) {
        const yy = -h / 2 + 18 + i * ((h - 30) / 3);
        ln(g, -w / 2 + 10, yy, -4, yy, "sym-line sym-fine");
        ln(g, 4, yy, w / 2 - 10, yy, "sym-line sym-fine");
      }
    });
  },

  // PV array: modules with the light arrows.
  pv(parent, o = {}) {
    return place(parent, o, 30, (g) => {
      g.append(svg("rect", { x: -26, y: -18, width: 52, height: 36, class: "sym-body" }));
      ln(g, -26, 0, 26, 0, "sym-line sym-fine");
      ln(g, -9, -18, -9, 18, "sym-line sym-fine");
      ln(g, 9, -18, 9, 18, "sym-line sym-fine");
      g.append(svg("path", { d: "M-34,-30 L-24,-20 M-24,-20 L-29,-21 M-24,-20 L-25,-25", class: "sym-line" }));
      ln(g, 0, 18, 0, 30);
    });
  },

  // Battery: long and short plates, + at the long one.
  battery(parent, o = {}) {
    return place(parent, o, 26, (g) => {
      ln(g, 0, -26, 0, -9);
      ln(g, -16, -9, 16, -9);
      ln(g, -9, -3, 9, -3, "sym-line sym-heavy");
      ln(g, -16, 3, 16, 3);
      ln(g, -9, 9, 9, 9, "sym-line sym-heavy");
      ln(g, 0, 9, 0, 26);
      letter(g, 11, { x: 20, y: -6, "text-anchor": null, text: "+" });
    });
  },

  // Inverter: a box split corner to corner, DC above, AC below.
  inverter(parent, o = {}) {
    return place(parent, o, 32, (g) => {
      ln(g, 0, -32, 0, -20);
      g.append(svg("rect", { x: -20, y: -20, width: 40, height: 40, class: "sym-body" }));
      ln(g, -20, 20, 20, -20, "sym-line sym-fine");
      g.append(svg("path", { d: "M-15,-12 L-5,-12 M-15,-8 L-5,-8", class: "sym-line sym-fine" }));
      g.append(svg("path", { d: "M5,10 C7,6 9,6 11,10 S15,14 17,10", class: "sym-line sym-fine" }));
      ln(g, 0, 20, 0, 32);
    });
  },

  // EV charger: a post with its cable and connector.
  evCharger(parent, o = {}) {
    return place(parent, o, 34, (g) => {
      ln(g, 0, -34, 0, -22);
      g.append(svg("rect", { x: -14, y: -22, width: 28, height: 44, class: "sym-body" }));
      g.append(svg("rect", { x: -8, y: -15, width: 16, height: 10, class: "sym-body sym-screen" }));
      g.append(svg("path", { d: "M14,0 C26,0 26,22 16,26 L12,26", class: "sym-line sym-fine" }));
      letter(g, 10, { x: 0, y: 14, text: "EV" });
    });
  },
};

// A bus: a heavy bar between two points, with its name.
export function bus(parent, { x1, y1, x2, y2, cls = "" }) {
  const line = svg("line", { x1, y1, x2, y2, class: `bus ${cls}`.trim() });
  parent.append(line);
  return line;
}

// The mark for a fault: a bolt in a circle, where the short circuit is taken.
export function faultMarker(parent, { x = 0, y = 0, s = 1, cls = "" } = {}) {
  const g = group(parent, { class: `fault-mark ${cls}`.trim(), transform: `translate(${x} ${y}) scale(${s})`, "data-keep-clear": "the fault mark" });
  g.append(svg("circle", { cx: 0, cy: 0, r: 15, class: "fault-ring" }));
  g.append(svg("path", { d: "M3,-11 L-6,1 L0,1 L-3,11 L7,-2 L1,-2 Z", class: "fault-bolt" }));
  return g;
}

// A load: an arrow head pointing away from the bus.
export function loadMarker(parent, { x = 0, y = 0, rot = 0, s = 1, cls = "" } = {}) {
  const g = group(parent, { class: `load-mark ${cls}`.trim(), transform: `translate(${x} ${y}) rotate(${rot}) scale(${s})` });
  g.append(svg("path", { d: "M-9,-6 L0,8 L9,-6 Z", class: "sym-body" }));
  return g;
}

// ---------- states: a word and a shape, never colour alone ----------

const SHAPES = {
  pass: (g) => { g.append(svg("circle", { cx: 0, cy: 0, r: 9, class: "st-shape" })); g.append(svg("path", { d: "M-4.5,0.5 L-1.2,3.8 L4.8,-3.6", class: "st-glyph" })); },
  marginal: (g) => { g.append(svg("path", { d: "M0,-10 L10,0 L0,10 L-10,0 Z", class: "st-shape" })); g.append(svg("path", { d: "M0,-4.5 L0,1.5 M0,4 L0,4.6", class: "st-glyph" })); },
  hold: (g) => { g.append(svg("rect", { x: -8.5, y: -8.5, width: 17, height: 17, class: "st-shape" })); g.append(svg("path", { d: "M-2.6,-4 L-2.6,4 M2.6,-4 L2.6,4", class: "st-glyph" })); },
  fail: (g) => { g.append(svg("path", { d: "M-4,-9.7 L4,-9.7 L9.7,-4 L9.7,4 L4,9.7 L-4,9.7 L-9.7,4 L-9.7,-4 Z", class: "st-shape" })); g.append(svg("path", { d: "M-3.6,-3.6 L3.6,3.6 M3.6,-3.6 L-3.6,3.6", class: "st-glyph" })); },
  refused: (g) => { g.append(svg("circle", { cx: 0, cy: 0, r: 9, class: "st-shape st-dashed" })); g.append(svg("path", { d: "M-4,0 L4,0", class: "st-glyph" })); },
  none: (g) => { g.append(svg("circle", { cx: 0, cy: 0, r: 9, class: "st-shape st-dashed" })); },
  // A rule with tick marks: a size was worked out, nothing was passed or failed.
  sized: (g) => { g.append(svg("rect", { x: -10, y: -5.5, width: 20, height: 11, rx: 1, class: "st-shape" })); g.append(svg("path", { d: "M-6,5.5 L-6,1 M-2,5.5 L-2,2.5 M2,5.5 L2,1 M6,5.5 L6,2.5", class: "st-glyph" })); },
};

// The state's shape alone, centred at x, y, `size` across. For a label next to it use stateMark.
export function stateShape(parent, state, { x = 0, y = 0, size = 20 } = {}) {
  const s = SHAPES[state] ? state : "none";
  const g = group(parent, { class: `st st-${s}`, transform: `translate(${x} ${y}) scale(${size / 20})` });
  SHAPES[s](g);
  return g;
}

// Shape and word: stateMark(parent, "fail", { x, y, size: 18 }) draws the octagon and FAIL beside it.
export function stateMark(parent, state, { x = 0, y = 0, size = 18, anchor = "start", word } = {}) {
  const s = SHAPES[state] ? state : "none";
  const g = group(parent, { class: `st-mark st-${s}` });
  const text = word || STATE_WORDS[s];
  if (anchor === "end") {
    const t = label(g, text, { x: x - size * 1.3, y: y + size * 0.36, size, anchor: "end", cls: "st-word" });
    stateShape(g, s, { x: x - size * 0.5, y, size });
    return { node: g, text: t };
  }
  stateShape(g, s, { x: x + size * 0.5, y, size });
  const t = label(g, text, { x: x + size * 1.3, y: y + size * 0.36, size, cls: "st-word" });
  return { node: g, text: t };
}

// The same shape as a small HTML icon, for a badge or a headline beside words.
export function stateIcon(state, size = 18) {
  const s = SHAPES[state] ? state : "none";
  const root = svg("svg", { viewBox: "-11 -11 22 22", width: size, height: size, class: `st-icon st st-${s}`, "aria-hidden": "true", focusable: "false" });
  SHAPES[s](root);
  return root;
}

// ---------- a hatch for over-limit areas ----------

// Pattern definitions the drawing can use as fill="url(#hatch-fail)". Call once per drawing.
export function defs(root, id = "") {
  const d = svg("defs");
  const hatch = (name, cls, gap = 7) => {
    const p = svg("pattern", { id: `${name}${id}`, patternUnits: "userSpaceOnUse", width: gap, height: gap, patternTransform: "rotate(45)" });
    p.append(svg("rect", { x: 0, y: 0, width: gap, height: gap, class: `${cls}-bg` }));
    p.append(svg("line", { x1: 0, y1: 0, x2: 0, y2: gap, class: `${cls}-ln` }));
    d.append(p);
  };
  hatch("hatch-fail", "hatch-fail");
  hatch("hatch-hold", "hatch-hold", 9);
  hatch("hatch-off", "hatch-off", 8);
  root.prepend(d);
  return d;
}

// ---------- numbers as the engine writes them, tidied for a drawing ----------

// "3.1500%" reads "3.15%", "2.0" reads "2": drops trailing zeros from every decimal in a line. Words only.
export function tidyZeros(textValue) {
  return String(textValue).replace(/(\d)\.(\d*?)0+(?!\d)/g, (m, a, b) => (b ? `${a}.${b}` : a));
}

// ---------- equipment fronts ----------
// Front elevations drawn at absolute drawing units: x, y is the top left, w, h the size. Each returns
// { node, box, set({ state, struck }), ... } so a scene can show a check on the gear itself. Struck means
// drawn through with one sober line, as a drawing marks equipment that will not do its job.

// The strike starts under the nameplate (`from`), so the gear's name stays readable.
function strikeThrough(g, { x, y, w, h }, from = y) {
  const s = group(g, { class: "eq-strike" });
  const at = { x1: x + 6, y1: from + 6, x2: x + w - 6, y2: y + h - 6 };
  s.append(svg("line", { ...at, class: "eq-strike-case" }));
  s.append(svg("line", { ...at, class: "eq-strike-line" }));
  return s;
}

function eqSet(g, strike, base) {
  return ({ state = "none", struck = false } = {}) => {
    g.setAttribute("class", `${base} st-${state}`);
    strike.setAttribute("visibility", struck ? "visible" : "hidden");
  };
}

// Breaker in a gear front: the device face and its handle. `on` marks the one that feeds the drawn feeder.
function frontBreaker(g, x, y, w, h, on = false) {
  g.append(svg("rect", { x, y, width: w, height: h, class: `eq-device ${on ? "eq-device-on" : ""}`.trim() }));
  g.append(svg("rect", { x: x + w / 2 - Math.min(5, w / 6), y: y + h * 0.22, width: Math.min(10, w / 3), height: h * 0.56, class: "eq-handle" }));
}

export const equipment = {
  // A switchboard: base channel, nameplate, vertical sections, a main breaker in the first section and
  // feeder breakers in the rest, dead-front covers at the bottom. `feeder` is [section, row] of the breaker
  // that feeds the drawn feeder; outlet() is where its cable leaves the right side.
  switchboard(parent, { x, y, w, h, sections = 2, name = "", nameSize = 18, feeder = [1, 0], cls = "" }) {
    const base = `eq eq-swbd ${cls}`.trim();
    const g = group(parent, { class: base, "data-keep-clear": name || "a switchboard" });
    const bodyH = h - 12;
    g.append(svg("rect", { x, y, width: w, height: bodyH, class: "eq-body" }));
    g.append(svg("rect", { x: x - 3, y: y + bodyH, width: w + 6, height: 12, class: "eq-base" }));
    const plate = { x: x + 10, y: y + 8, w: w - 20, h: nameSize + 14 };
    g.append(svg("rect", { x: plate.x, y: plate.y, width: plate.w, height: plate.h, class: "eq-nameplate" }));
    const nameNode = label(g, name, { x: x + w / 2, y: plate.y + plate.h / 2 + nameSize * 0.36, size: nameSize, anchor: "middle", cls: "t-name eq-name", max: plate.w - 12 });
    const top = plate.y + plate.h + 8;
    const cover = 46;
    const sw = w / sections;
    let outlet = [x + w, y + bodyH / 2];
    for (let k = 0; k < sections; k++) {
      const sx = x + k * sw;
      if (k > 0) g.append(svg("line", { x1: sx, y1: top - 4, x2: sx, y2: y + bodyH, class: "eq-seam" }));
      let yy = top;
      if (k === 0) {
        const mh = Math.min(70, (bodyH - cover - (top - y)) * 0.38);
        frontBreaker(g, sx + 12, yy, sw - 24, mh);
        yy += mh + 10;
      }
      const rowH = 20, gap = 7;
      const cols = sw > 90 ? 2 : 1;
      const cw = (sw - 16 - (cols - 1) * 6) / cols;
      for (let row = 0; yy + rowH <= y + bodyH - cover - 6; row++, yy += rowH + gap) {
        for (let c = 0; c < cols; c++) {
          const on = k === feeder[0] && row === feeder[1] && c === cols - 1;
          const bx = sx + 8 + c * (cw + 6);
          frontBreaker(g, bx, yy, cw, rowH, on);
          if (on) outlet = [x + w, yy + rowH / 2];
        }
      }
      // Dead-front cover with its four screws.
      const cy = y + bodyH - cover;
      g.append(svg("rect", { x: sx + 6, y: cy, width: sw - 12, height: cover - 6, class: "eq-cover" }));
      for (const [dx, dy] of [[12, 7], [sw - 12, 7], [12, cover - 13], [sw - 12, cover - 13]]) {
        g.append(svg("circle", { cx: sx + dx, cy: cy + dy, r: 1.8, class: "eq-screw" }));
      }
    }
    const box = { x, y, w, h };
    const strike = strikeThrough(g, { x, y, w, h: bodyH }, plate.y + plate.h);
    const set = eqSet(g, strike, base);
    set();
    return { node: g, box, nameNode, set, outlet: () => outlet, top: [x + sw / 2, y] };
  },

  // A panelboard: trim and door, nameplate, main lugs at the top, two columns of branch breakers either
  // side of the bus. lugs is where the feeder lands; entry is where it comes through the side.
  panelboard(parent, { x, y, w, h, name = "", nameSize = 16, cls = "" }) {
    const base = `eq eq-panel ${cls}`.trim();
    const g = group(parent, { class: base, "data-keep-clear": name || "a panelboard" });
    g.append(svg("rect", { x, y, width: w, height: h, class: "eq-body" }));
    g.append(svg("rect", { x: x + 7, y: y + 7, width: w - 14, height: h - 14, class: "eq-deadfront" }));
    const plate = { x: x + 12, y: y + 12, w: w - 24, h: nameSize + 12 };
    g.append(svg("rect", { x: plate.x, y: plate.y, width: plate.w, height: plate.h, class: "eq-nameplate" }));
    const nameNode = label(g, name, { x: x + w / 2, y: plate.y + plate.h / 2 + nameSize * 0.36, size: nameSize, anchor: "middle", cls: "t-name eq-name", max: plate.w - 8 });
    const lugY = plate.y + plate.h + 8;
    g.append(svg("rect", { x: x + w / 2 - 16, y: lugY, width: 32, height: 14, class: "eq-lugs" }));
    const busTop = lugY + 14, busBottom = y + h - 18;
    g.append(svg("line", { x1: x + w / 2, y1: busTop, x2: x + w / 2, y2: busBottom, class: "eq-bus" }));
    const bw = (w - 14 - 28) / 2;
    for (let yy = busTop + 6; yy + 9 <= busBottom; yy += 13) {
      g.append(svg("rect", { x: x + 14, y: yy, width: bw, height: 9, class: "eq-device eq-branch" }));
      g.append(svg("rect", { x: x + w - 14 - bw, y: yy, width: bw, height: 9, class: "eq-device eq-branch" }));
    }
    g.append(svg("rect", { x: x + w - 6, y: y + h / 2 - 12, width: 4, height: 24, class: "eq-latch" }));
    const box = { x, y, w, h };
    const strike = strikeThrough(g, box, plate.y + plate.h);
    const set = eqSet(g, strike, base);
    set();
    return { node: g, box, nameNode, set, lugs: [x + w / 2, lugY + 7], entry: [x, lugY + 7] };
  },
};

// ---------- a gauge against a limit ----------

// gauge(parent, { x, y, w, h }) draws a track; update({ value, limit, scale, state }, frame) fills it solid up
// to the limit, hatched past it, with a mark at the limit. One `scale` for several gauges lets them compare.
export function gauge(parent, { x, y, w, h = 14, cls = "" }) {
  const g = group(parent, { class: `gauge ${cls}`.trim(), "data-keep-clear": "a gauge" });
  g.append(svg("rect", { x, y, width: w, height: h, class: "gauge-track" }));
  const fill = svg("rect", { x, y, width: 0, height: h, class: "gauge-fill" });
  const over = svg("rect", { x, y, width: 0, height: h, class: "gauge-over", fill: "url(#hatch-fail)" });
  const tick = svg("line", { x1: x, y1: y - 6, x2: x, y2: y + h + 6, class: "gauge-tick" });
  g.append(fill, over, tick);
  const update = ({ value, limit = null, scale, state = "none" }, frame) => {
    g.setAttribute("class", `gauge st-${state} ${cls}`.trim());
    const px = (a) => Math.max(0, Math.min(w, (a / scale) * w));
    const solid = Number.isFinite(limit) ? Math.min(value, limit) : value;
    tween(fill, { width: Math.max(2, px(solid)) }, frame);
    if (Number.isFinite(limit)) {
      const lx = x + px(limit);
      attr(tick, { x1: lx, x2: lx, visibility: "visible" });
      const ow = Math.max(0, px(value) - px(limit));
      attr(over, { x: lx, visibility: ow > 0 ? "visible" : "hidden" });
      tween(over, { width: ow }, frame);
    } else {
      attr(tick, { visibility: "hidden" });
      attr(over, { visibility: "hidden" });
    }
  };
  return { node: g, update };
}

// ---------- a verdict you can read across a room ----------

// verdict(parent, { x, y, size }) writes the state's shape and word large, a figure beside it (such as
// "167%") and a line under it. update({ state, figure, line }).
export function verdict(parent, { x, y, size = 30, max = 0, lineSize = 16, cls = "" }) {
  const g = group(parent, { class: `verdict ${cls}`.trim() });
  const shape = group(g, {});
  const word = label(g, "", { x: x + size * 1.15, y: y + size * 0.36, size, cls: "t-big verdict-word" });
  const figure = label(g, "", { x: x + size * 1.15, y: y + size * 0.36, size: size * 1.1, cls: "t-big verdict-figure" });
  const line = label(g, "", { x, y: y + size * 0.36 + lineSize * 1.5, size: lineSize, cls: "t-val verdict-line", max });
  const update = ({ state = "none", figure: fig = "", line: words = "" }) => {
    g.setAttribute("class", `verdict st-${state} ${cls}`.trim());
    const w = STATE_WORDS[state] || "";
    // The figure sits after the word: measured when the browser can, else estimated from its letters.
    // When the pair is wider than `max` both shrink together, so MARGINAL fits where PASS did.
    const widthOf = (node, text, k) => {
      try { const b = node.getBBox(); if (b && b.width) return b.width; } catch { /* no layout here */ }
      return text.length * k;
    };
    const lay = (s) => {
      word.dataset.size = String(s);
      attr(word, { x: x + s * 1.15 });
      setLabel(word, w);
      const ww = widthOf(word, w, s * 0.66);
      figure.dataset.size = String(s * 1.1);
      attr(figure, { x: x + s * 1.15 + ww + s * 0.4 });
      setLabel(figure, fig);
      return s * 1.15 + ww + s * 0.4 + (fig ? widthOf(figure, fig, s * 0.62) : 0);
    };
    clear(shape);
    let s = size;
    const total = lay(s);
    if (max && total > max) { s = Math.max(size * 0.6, size * (max / total)); lay(s); }
    stateShape(shape, state, { x: x + s * 0.48, y, size: s * 0.96 });
    setLabel(line, words);
  };
  return { node: g, update };
}

// ---------- raceway and conductors in section and elevation ----------

export const raceway = {
  // A raceway cut across: wall ring at radius r. Returns { node, inner } with the inner radius.
  section(parent, { x, y, r, wall = 3, cls = "" }) {
    const g = group(parent, { class: `raceway-section ${cls}`.trim() });
    g.append(svg("circle", { cx: x, cy: y, r, class: "rw-wall" }));
    g.append(svg("circle", { cx: x, cy: y, r: r - wall, class: "rw-bore" }));
    return { node: g, inner: r - wall };
  },
  // A raceway seen from the side along a polyline: two walls `d` apart with a coupling every `every` units.
  // Draw conductors first, then this over them: the bore is left open so the wires show through.
  elevation(parent, { points = [[0, 0], [1, 0]], d = 18, every = 0, cls = "" } = {}) {
    const g = group(parent, { class: `raceway-elev ${cls}`.trim() });
    const walls = [svg("polyline", { class: "rw-edge", fill: "none" }), svg("polyline", { class: "rw-edge", fill: "none" })];
    const couplings = group(g, { class: "rw-couplings" });
    g.prepend(...walls);
    const update = (pts) => {
      walls[0].setAttribute("points", offsetLine(pts, -d / 2).map((p) => p.join(",")).join(" "));
      walls[1].setAttribute("points", offsetLine(pts, d / 2).map((p) => p.join(",")).join(" "));
      clear(couplings);
      if (!every) return;
      for (let i = 0; i < pts.length - 1; i++) {
        const [a, b] = [pts[i], pts[i + 1]];
        const len = Math.hypot(b[0] - a[0], b[1] - a[1]);
        const ux = (b[0] - a[0]) / (len || 1), uy = (b[1] - a[1]) / (len || 1);
        for (let s = every; s < len - every / 3; s += every) {
          const cx = a[0] + ux * s, cy = a[1] + uy * s;
          couplings.append(svg("rect", { x: -3, y: -d / 2 - 2, width: 6, height: d + 4, class: "rw-coupling",
            transform: `translate(${cx} ${cy}) rotate(${(Math.atan2(uy, ux) * 180) / Math.PI})` }));
        }
      }
    };
    update(points);
    return { node: g, update };
  },
};

// Conductors cut across inside a raceway, each in its insulation colour with a bare copper or aluminum
// core: crossSection(parent, { x, y, r, sys: "208", metal: "Cu" }). Positions only; it does not decide fill.
export function crossSection(parent, { x, y, r = 30, sys = "plain", wires, metal = "Cu", wall = 3, cls = "" }) {
  const set = wires || WIRES[sys] || WIRES.plain;
  const g = group(parent, { class: `xsec sys-${sys} ${cls}`.trim() });
  const pipe = raceway.section(g, { x, y, r, wall });
  const n = set.length;
  const ring = n <= 1 ? 0 : (pipe.inner * 0.55);
  const wr = n <= 1 ? pipe.inner * 0.6 : Math.min(pipe.inner * 0.42, ring * Math.sin(Math.PI / n) * 0.95);
  set.forEach((w, i) => {
    const a = -Math.PI / 2 + (i * 2 * Math.PI) / n;
    const cx = x + ring * Math.cos(a), cy = y + ring * Math.sin(a);
    g.append(svg("circle", { cx, cy, r: wr, class: `xs-ins w-${w}` }));
    g.append(svg("circle", { cx, cy, r: wr * 0.55, class: `xs-core ${/^al/i.test(metal) ? "xs-al" : "xs-cu"}` }));
  });
  return { node: g, r };
}

// ---------- energy along a path ----------

// A band along a polyline whose half-width at each point is given: flowBand(parent).update(points, halfWidths).
// Use it for a quantity the tool gives at points along a run, such as fault current along a feeder.
export function flowBand(parent, { cls = "" } = {}) {
  const shape = svg("path", { class: `flow-band ${cls}`.trim() });
  const edge = svg("path", { class: `flow-edge ${cls}`.trim(), fill: "none" });
  parent.append(shape, edge);
  const update = (pts, widths) => {
    if (pts.length < 2) { shape.removeAttribute("d"); edge.removeAttribute("d"); return; }
    const side = (sign) => pts.map((p, i) => {
      const a = pts[Math.max(0, i - 1)], b = pts[Math.min(pts.length - 1, i + 1)];
      const ang = Math.atan2(b[1] - a[1], b[0] - a[0]);
      return [p[0] - Math.sin(ang) * widths[i] * sign, p[1] + Math.cos(ang) * widths[i] * sign];
    });
    const up = side(-1), down = side(1).reverse();
    const d = (list) => list.map((q, i) => `${i ? "L" : "M"}${q[0].toFixed(1)},${q[1].toFixed(1)}`).join(" ");
    shape.setAttribute("d", `${d([...up, ...down])} Z`);
    edge.setAttribute("d", `${d(up)} ${d(side(1))}`);
  };
  return { node: shape, edge, update };
}

// One run of light along a path, the current arriving at the fault when a value changes. Shown only when
// the frame may animate; with reduced motion nothing runs and nothing is lost.
export function pulse(parent, { cls = "" } = {}) {
  const line = svg("polyline", { class: `pulse ${cls}`.trim(), fill: "none", visibility: "hidden" });
  parent.append(line);
  const run = (pts, frame, ms = 420) => {
    if (!animate(frame) || pts.length < 2) { line.setAttribute("visibility", "hidden"); return; }
    let total = 0;
    for (let i = 1; i < pts.length; i++) total += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
    const dash = Math.min(90, total / 3);
    attr(line, { points: pts.map((p) => p.join(",")).join(" "), "stroke-dasharray": `${dash} ${total + dash}`, visibility: "visible" });
    tweenValue(line, dash, -total, frame, (v) => {
      line.setAttribute("stroke-dashoffset", String(v));
      if (v <= -total + 0.5) line.setAttribute("visibility", "hidden");
    }, ms);
  };
  return { node: line, run };
}

// ---------- checking that no words collide ----------

/**
 * Words drawn smaller than `floor` px where they are read: on screen, or, with `rescale`, at another width
 * of the same drawing (the printed sheet). A foreman reads a phone outdoors; 11 px is the least. Returns
 * [{ kind: "small", a: words, b: "8.6 px" }], one per text that is shown. Words `fit` squeezed sideways to
 * under nine tenths of their own width read as small ones too: { kind: "squeezed", b: "46% of its width" }.
 */
export function smallText(drawing, { floor = 11, rescale = 1 } = {}) {
  const found = [];
  for (const t of drawing.querySelectorAll("text")) {
    if (!t.getClientRects().length) continue;
    const cs = getComputedStyle(t);
    if (cs.visibility === "hidden" || cs.display === "none" || Number(cs.opacity) === 0) continue;
    const words = t.textContent.replace(/\s+/g, " ").trim();
    if (!words) continue;
    const m = t.getScreenCTM();
    if (!m) continue;
    const px = parseFloat(cs.fontSize) * Math.hypot(m.a, m.b) * rescale;
    const a = words.length > 60 ? `${words.slice(0, 57)}…` : words;
    if (px > 0 && px < floor - 0.05) found.push({ kind: "small", a, b: `${px.toFixed(1)} px`, px });
    const set = Number(t.getAttribute("textLength"));
    if (!set) continue;
    t.removeAttribute("textLength");
    const share = set / t.getComputedTextLength();
    t.setAttribute("textLength", String(set));
    if (share < 0.9) found.push({ kind: "squeezed", a, b: `${Math.round(share * 100)}% of its width`, px: px * share });
  }
  return found;
}

function haloed(text) {
  const cs = getComputedStyle(text);
  return /^stroke/.test(cs.paintOrder || "") && cs.stroke !== "none" && parseFloat(cs.strokeWidth) >= 2.5;
}

// overlaps(svgElement) lists words that print over each other or run past the sheet's edges, measured on
// screen. Run it in the page on a drawn picture: Spellbook.instrument.checkLabels() does it for every knob
// at both ends, wide and tall. Each finding is { kind: "overlap" | "edge", a, b }.
export function overlaps(drawing, { pad = 0.5, step = 1.5 } = {}) {
  const sheet = drawing.getBoundingClientRect();
  // Shown: not hidden by itself or by any group it sits in, and with a size on screen.
  const shown = (n) => {
    for (let e = n; e && e !== drawing; e = e.parentNode) {
      if (e.hasAttribute && e.hasAttribute("hidden")) return false;
      const style = globalThis.getComputedStyle(e);
      if (style.visibility === "hidden" || style.display === "none" || Number(style.opacity) === 0) return false;
    }
    const r = n.getBoundingClientRect();
    return r.width > 0 || r.height > 0;
  };
  const texts = [...drawing.querySelectorAll("text")].filter((t) => t.textContent.trim() && shown(t)).map((t) => {
    const r = t.getBoundingClientRect();
    // Glyph boxes run a little above the cap height and below the baseline: trim a sixth of the height.
    const trim = r.height / 6;
    return { t, words: t.textContent.trim(), l: r.left + pad, r: r.right - pad, top: r.top + trim, bottom: r.bottom - trim };
  });
  // Drawn parts that words must stay off: the shapes inside anything a scene marks data-keep-clear="what
  // it is", each by its own box, so a word may sit in the gap between them.
  const SHAPE = "path, line, rect, circle, ellipse, polygon, polyline";
  const parts = [];
  for (const n of drawing.querySelectorAll("[data-keep-clear]")) {
    if (!shown(n)) continue;
    const shapes = n.matches(SHAPE) ? [n] : [...n.querySelectorAll(SHAPE)];
    for (const q of shapes) {
      if (!shown(q)) continue;
      const r = q.getBoundingClientRect();
      parts.push({ n, words: n.getAttribute("data-keep-clear"), l: r.left, r: r.right, top: r.top, bottom: r.bottom });
    }
  }
  const hit = (a, b) => a.l < b.r && b.l < a.r && a.top < b.bottom && b.top < a.bottom;
  const found = [];
  for (const a of texts) {
    if (a.l < sheet.left - 0.5 || a.r > sheet.right + 0.5 || a.top < sheet.top - 0.5 || a.bottom > sheet.bottom + 0.5) {
      found.push({ kind: "edge", a: a.words, b: "the sheet's edge" });
    }
  }
  const covers = new Set();
  for (let i = 0; i < texts.length; i++) {
    for (let j = i + 1; j < texts.length; j++) {
      if (hit(texts[i], texts[j])) found.push({ kind: "overlap", a: texts[i].words, b: texts[j].words });
    }
    for (const q of parts) {
      const key = `${i}|${q.words}`;
      if (!covers.has(key) && !q.n.contains(texts[i].t) && hit(texts[i], q)) { covers.add(key); found.push({ kind: "covers", a: texts[i].words, b: q.words }); }
    }
  }
  // Lines, dashed ones too: a word may not be crossed by one, except the lines of its own dimension,
  // leader or part (a group marked .own, or the data-keep-clear part it sits in).
  const lines = [...drawing.querySelectorAll("line, polyline, path")].filter((q) => {
    if (q.closest("defs, pattern, clipPath, mask, .area") || !shown(q) || typeof q.getTotalLength !== "function") return false;
    const style = globalThis.getComputedStyle(q);
    return style.stroke !== "none" && parseFloat(style.strokeWidth) > 0 && (q.tagName === "line" || style.fill === "none");
  });
  for (const q of lines) {
    const style = globalThis.getComputedStyle(q);
    const m = q.getScreenCTM();
    if (!m) continue;
    const half = (parseFloat(style.strokeWidth) / 2) * Math.hypot(m.a, m.b);
    const len = q.getTotalLength();
    const pts = [];
    for (let d = 0; d <= len; d += step) pts.push(q.getPointAtLength(d).matrixTransform(m));
    const what = q.closest("[data-keep-clear]") ? q.closest("[data-keep-clear]").getAttribute("data-keep-clear") : `a line (${(q.getAttribute("class") || q.tagName).split(" ")[0]})`;
    for (const a of texts) {
      const own = a.t.closest(".dim, .leader, .own, [data-keep-clear]");
      if (own && own.contains(q)) continue;
      // A word with a halo (a wide stroke in the sheet's colour, painted under its letters) masks a line
      // painted before it, as map labels do; a line painted after it still counts.
      if (haloed(a.t) && (q.compareDocumentPosition(a.t) & Node.DOCUMENT_POSITION_FOLLOWING)) continue;
      if (pts.some((p) => p.x > a.l - half && p.x < a.r + half && p.y > a.top - half && p.y < a.bottom + half)) {
        found.push({ kind: "crossed", a: a.words, b: what });
      }
    }
  }
  return found;
}
