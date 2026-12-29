// The pictures the beginner path draws for itself: the room with the fan in it, the fan's nameplate, three wires
// against the amps the fan needs, and the line the power takes through a finished job. Pixels only. Every figure
// written on them is handed in, read from a calculator's own result (ops/build_path.py).

import { svg, group, clear, label } from "../kit/stage.js";
import { motorBody, breakerFace, module, draw, ink } from "../kit/thumb.js";

const say = (parent, text, o) => label(parent, text, { size: 25, cls: "t-name", ...o });
const line = (d, style) => ["path", { d, style: { fill: "none", "stroke-linejoin": "round", ...style } }];
const HOTS = ["var(--p208-a)", "var(--p208-b)", "var(--p208-c)", "var(--egc)"];

// The two runs of pipe: panel to starter, starter to motor. shift moves a wire off the middle of the pipe.
const runs = (o = 0) => [
  `M${105 + o} 196 V${150 + o} Q${105 + o} ${132 + o} ${123 + o} ${132 + o} H${322 - o} Q${340 - o} ${132 + o} ${340 - o} ${150 + o} V208`,
  `M${340 - o} 284 V${330 - o} Q${340 - o} ${344 - o} ${354 - o} ${344 - o} H398`,
];

// The exhaust fan: duct up through the roof and its hood, housing, inlet and wheel, on a stand with its motor. top is
// where the duct stops under its hood, so a taller room can run it further.
export function exhaustFan(art, top = 44) {
  const d = draw(art);
  d("rect", { x: 540, y: top, width: 62, height: 244 - top, style: ink(2.6, "#dfe6ee") });
  d("path", { d: `M526 ${top + 2} L540 ${top - 22} H602 L616 ${top + 2} Z`, style: ink(2.6, "#cbd5e0") });
  d("path", { d: "M452 366 L476 322 H566 L590 366 Z", style: ink(2.4, "#cbd5e0") });
  d("path", { d: "M602 236 V252 A88 88 0 1 1 520 164 H540 V236 Z", style: ink(3, "#dfe6ee") });
  const air = group(art, { class: "p-air" });
  for (const x of [553, 571, 589]) air.append(svg("path", { d: `M${x} ${top - 28} V${top - 58} M${x - 6} ${top - 51} L${x} ${top - 59} L${x + 6} ${top - 51}`, style: { fill: "none", stroke: "var(--ink)", "stroke-width": 2.4 } }));
  d("circle", { cx: 514, cy: 252, r: 56, style: ink(2.6, "#24364f") });
  const wheel = group(art, { class: "p-wheel" });
  wheel.append(svg("circle", { cx: 514, cy: 252, r: 52, style: { fill: "none" } }));   // so its box turns on the hub
  for (let k = 0; k < 9; k++) {
    wheel.append(svg("path", { d: "M514 240 Q528 222 520 201 Q538 212 526 243 Z", transform: `rotate(${k * 40} 514 252)`, style: { fill: k ? "#c3d0de" : "var(--amber)", stroke: "var(--ink)", "stroke-width": 1.2 } }));
  }
  d("circle", { cx: 514, cy: 252, r: 13, style: ink(2.2, "#fff") });
  d("rect", { x: 384, y: 364, width: 214, height: 9, style: ink(2, "#8c99a8") });
  motorBody(art, { x: 420, y: 344, s: 0.42 });
  d(...line("M452 332 L509 240 M456 352 L524 262", { stroke: "var(--ink)", "stroke-width": 3 }));
  d("circle", { cx: 455, cy: 342, r: 9, style: ink(2.2, "#fff") });
}

// The room. have = { wire, breaker, pipe }: what has been worked out so far is drawn solid, the rest is dashed.
export function room(node, have = {}) {
  clear(node);
  node.setAttribute("viewBox", "0 -28 640 448");
  node.setAttribute("class", "stage p-room");
  node.setAttribute("role", "img");
  const missing = [!have.breaker && "a breaker", !have.wire && "wire", !have.pipe && "pipe"].filter(Boolean);
  node.setAttribute("aria-label", `A cut through a building. A panel on the left wall, a starter and an exhaust fan in the hot mechanical room on the right, with its duct going up through the roof. ${missing.length ? `Still missing: ${missing.join(", ")}.` : "The fan is wired."}`);
  const art = group(node, {}), d = draw(art);
  const dash = { stroke: "var(--ink-2)", "stroke-width": 2.6, "stroke-dasharray": "7 6" };

  // Sky, roof, rooms and floor, with the wall between the rooms cut through.
  d("rect", { x: 0, y: -28, width: 640, height: 128, style: { fill: "#d5e7f7" } });
  d("rect", { x: 0, y: 388, width: 640, height: 32, style: { fill: "#a89a86" } });
  d("rect", { x: 14, y: 96, width: 182, height: 282, style: { fill: "#f3f6fa" } });
  d("rect", { x: 194, y: 96, width: 432, height: 282, style: { fill: "#fdebd3" } });
  for (const [x, y, w, h] of [[2, 66, 14, 324], [624, 66, 14, 324], [2, 84, 636, 14], [2, 376, 636, 14], [186, 98, 12, 278]]) {
    d("rect", { x, y, width: w, height: h, style: { fill: "#bcc6d2", stroke: "var(--ink)", "stroke-width": 2 } });
  }
  d("rect", { x: 3, y: 85, width: 12, height: 12, style: { fill: "#bcc6d2" } });
  d("rect", { x: 625, y: 85, width: 12, height: 12, style: { fill: "#bcc6d2" } });

  // The thermometer: the room is hot, which matters at the third question.
  d("path", { d: "M236 214 V168 a7 7 0 0 1 14 0 V214 a12 12 0 1 1 -14 0 Z", style: ink(2.2, "#fff") });
  d("line", { x1: 243, y1: 222, x2: 243, y2: 182, style: { stroke: "var(--fail)", "stroke-width": 6, "stroke-linecap": "round" } });
  d("circle", { cx: 243, cy: 223, r: 8, style: { fill: "var(--fail)" } });
  say(art, "104°F", { x: 260, y: 192, size: 23 });

  exhaustFan(art);

  // The panel, with a space for one three-pole breaker, and the starter.
  d("rect", { x: 56, y: 196, width: 98, height: 150, rx: 3, style: ink(3, "#d3dce6") });
  d("rect", { x: 66, y: 206, width: 78, height: 130, style: ink(1.6, "#fff") });
  for (let r = 0; r < 6; r++) for (const x of [71, 108]) {
    if (x === 71 && r > 0 && r < 4) continue;
    d("rect", { x, y: 212 + r * 20, width: 31, height: 16, rx: 1.5, style: ink(1.2, "#eef3f9") });
    d("rect", { x: x + 11, y: 216 + r * 20, width: 9, height: 8, style: { fill: "var(--ink-2)" } });
  }
  if (have.breaker) breakerFace(art, { x: 71, y: 232, w: 31, h: 56, on: Boolean(have.on) });
  else d("rect", { x: 71, y: 232, width: 31, height: 56, rx: 2, style: { fill: "#fff", ...dash, "stroke-width": 2.2, "stroke-dasharray": "5 4" } });
  d("rect", { x: 312, y: 208, width: 56, height: 76, rx: 3, style: ink(3, "#d3dce6") });
  d("circle", { cx: 340, cy: 232, r: 8, style: ink(2, have.on ? "var(--fail)" : "#fff") });
  d("rect", { x: 326, y: 254, width: 28, height: 14, rx: 2, style: ink(1.8, "#fff") });

  // The run: a dashed line until there is wire, wire until there is pipe, then pipe with a window cut in it.
  for (const path of runs()) {
    if (have.pipe) {
      d(...line(path, { stroke: "var(--ink)", "stroke-width": 25 }));
      d(...line(path, { stroke: "#b4bfcc", "stroke-width": 20 }));
      d(...line(path, { stroke: "#e4eaf1", "stroke-width": 5 }));
    } else if (have.wire) d(...line(path, { ...dash, stroke: "var(--ink-2)", "stroke-width": 26, opacity: 0.16, "stroke-dasharray": "none" }));
    else d(...line(path, { ...dash, "stroke-width": 4, "stroke-dasharray": "10 8" }));
  }
  const strands = (parent) => [-6, -2, 2, 6].forEach((o, i) => runs(o).forEach((path) => parent.append(svg("path", { d: path, style: { fill: "none", stroke: HOTS[i], "stroke-width": 3.2 } }))));
  if (have.wire && !have.pipe) strands(art);
  if (have.pipe) {
    const clip = `p-cut-${Math.random().toString(36).slice(2, 8)}`;   // two of these pictures can be on one page
    node.prepend(svg("clipPath", { id: clip }, svg("rect", { x: 228, y: 120, width: 80, height: 24 })));
    d("rect", { x: 228, y: 121, width: 80, height: 22, style: ink(1.8, "#fff") });
    strands(group(art, { "clip-path": `url(#${clip})` }));
  }

  say(art, "Panel", { x: 105, y: 369, anchor: "middle" });
  say(art, "Starter", { x: 303, y: 270, anchor: "end" });
  say(art, "Exhaust fan", { x: 527, y: 146, anchor: "end" });
}

// The metal tag on the motor, with the amps ringed.
export function nameplate(node, fan) {
  clear(node);
  node.setAttribute("viewBox", "0 0 440 290");
  node.setAttribute("class", "stage");
  node.setAttribute("role", "img");
  node.setAttribute("aria-label", `The fan motor's nameplate: ${fan.hpText} horsepower, ${fan.volts} volts, three phase, ${fan.plate} amps at full load, service factor 1.15.`);
  const art = group(node, {}), d = draw(art);
  d("rect", { x: 10, y: 10, width: 420, height: 270, rx: 14, style: ink(3, "#dbe2ea") });
  d("rect", { x: 20, y: 20, width: 400, height: 250, rx: 8, style: ink(1.4, "#eef2f7") });
  for (const [x, y] of [[36, 36], [404, 36]]) d("circle", { cx: x, cy: y, r: 6, style: ink(1.6, "#aab5c2") });
  say(art, "Fan motor", { x: 220, y: 50, anchor: "middle", size: 26 });
  const cells = [["HP", fan.hpText, 40, 72], ["VOLTS", String(fan.volts), 230, 72], ["PHASE", "3", 40, 138], ["SF", "1.15", 230, 138]];
  for (const [name, value, x, y] of cells) {
    d("line", { x1: x, y1: y + 56, x2: x + 170, y2: y + 56, style: { stroke: "var(--ink)", "stroke-width": 1.4 } });
    label(art, name, { x: x + 4, y: y + 46, size: 20, cls: "t-note" });
    label(art, value, { x: x + 164, y: y + 48, size: 32, anchor: "end", cls: "t-big" });
  }
  d("rect", { x: 40, y: 204, width: 360, height: 54, rx: 6, style: { fill: "var(--amber)", stroke: "var(--ink)", "stroke-width": 2.4 } });
  label(art, "FULL LOAD AMPS", { x: 54, y: 239, size: 21, cls: "t-name" });
  label(art, String(fan.plate), { x: 386, y: 244, size: 38, anchor: "end", cls: "t-big" });
}

// Three wires, each as long as the amps it can carry, against what the fan needs.
export function wireBars(node, rows, need, right) {
  clear(node);
  node.setAttribute("viewBox", "0 0 440 290");
  node.setAttribute("class", "stage");
  node.setAttribute("role", "img");
  node.setAttribute("aria-label", `The fan needs ${need} amps. ${rows.map((r) => `#${r.size} carries ${r.amps}`).join(", ")}. #${right} is the smallest that is enough.`);
  const art = group(node, {}), d = draw(art), scale = 400 / Math.max(...rows.map((r) => Number(r.amps)));
  const at = 20 + Number(need) * scale;
  rows.forEach((r, i) => {
    const y = 66 + i * 74, len = Number(r.amps) * scale, thick = 26 + i * 6, enough = Number(r.amps) >= Number(need);
    d("rect", { x: 20, y, width: len, height: thick, rx: 4, style: ink(2.4, r.size === right ? "var(--copper)" : enough ? "#dcbfa6" : "#e6e9ee") });
    say(art, `#${r.size} carries ${r.amps} A`, { x: at < 230 ? at + 12 : 20, y: y + thick + 25, size: 23, cls: r.size === right ? "t-name" : "t-val" });   // clear of the line
  });
  d("line", { x1: at, y1: 40, x2: at, y2: 252, style: { stroke: "var(--ink)", "stroke-width": 5 } });
  say(art, `Fan needs ${need} A`, { x: at, y: 28, anchor: "middle" });
}

// ---------- a finished job, drawn as the line the power takes ----------

// One picture for each piece, in a box 92 wide and 68 tall with its middle at 0, 0.
const PIECES = {
  transformer(d) {
    d("rect", { x: -40, y: -31, width: 80, height: 62, rx: 4, style: ink(3, "#c9d3df") });
    for (const y of [-12, 12]) d("path", { d: `M-26 ${y}${` q6.5 ${y > 0 ? 15 : -15} 13 0`.repeat(4)}`, style: { fill: "none", stroke: "var(--ink)", "stroke-width": 3 } });
  },
  panel(d) {
    d("rect", { x: -25, y: -33, width: 50, height: 66, rx: 3, style: ink(3, "#d3dce6") });
    for (let r = 0; r < 4; r++) for (const x of [-18, 2]) d("rect", { x, y: -25 + r * 13, width: 16, height: 9, rx: 1.5, style: ink(1.4, "#fff") });
  },
  breaker(d, g) { breakerFace(g, { x: -20, y: -33, w: 40, h: 66 }); },
  motor(d, g) { motorBody(g, { x: -5, y: 4, s: 0.4 }); },
  meter(d) {
    d("circle", { cx: 0, cy: 0, r: 31, style: ink(3, "#fff") });
    d("path", { d: "M-19 -2 A19 19 0 0 1 19 -2 M0 4 L12 -11", style: { fill: "none", stroke: "var(--ink)", "stroke-width": 3 } });
    d("rect", { x: -13, y: 10, width: 26, height: 9, style: ink(1.6, "var(--amber)") });
  },
  heater(d) {
    d("rect", { x: -42, y: -28, width: 84, height: 56, rx: 4, style: ink(3, "#e3eaf3") });
    for (const y of [-14, 0, 14]) d("path", { d: `M-31 ${y} h8 l6 -6 l9 12 l9 -12 l9 12 l9 -12 l6 6 h6`, style: { fill: "none", stroke: "var(--fail)", "stroke-width": 2.6, "stroke-linejoin": "round" } });
  },
  charger(d) {
    d("rect", { x: -34, y: -32, width: 32, height: 64, rx: 5, style: ink(3, "var(--amber)") });
    d("rect", { x: -28, y: -25, width: 20, height: 15, rx: 2, style: ink(1.6, "#fff") });
    d("path", { d: "M-2 12 q18 22 24 0 V-6", style: { fill: "none", stroke: "var(--ink)", "stroke-width": 4 } });
    d("path", { d: "M14 -6 h16 v-12 h-3 v-8 M17 -18 v-8 M14 -18 h16", style: { fill: "none", stroke: "var(--ink)", "stroke-width": 3 } });
  },
  modules(d, g) { for (const x of [-44, -13, 18]) module(g, { x, y: -27, w: 27, h: 54, cols: 2, rows: 4 }); },
  battery(d) {
    d("rect", { x: -40, y: -23, width: 74, height: 46, rx: 4, style: ink(3, "#d5dee9") });
    d("rect", { x: 34, y: -9, width: 8, height: 18, style: { fill: "var(--ink)" } });
    d("path", { d: "M-29 0 h15 M-21.5 -7.5 v15 M9 0 h15", style: { fill: "none", stroke: "var(--ink)", "stroke-width": 4 } });
  },
  inverter(d) {
    d("rect", { x: -34, y: -30, width: 68, height: 60, rx: 5, style: ink(3, "#d5dee9") });
    d("path", { d: "M-24 -11 h20 M-24 -18 h20", style: { fill: "none", stroke: "var(--ink)", "stroke-width": 3 } });
    d("path", { d: "M-4 13 q7 -16 14 0 q7 16 14 0", style: { fill: "none", stroke: "var(--ink)", "stroke-width": 3 } });
  },
  lights(d) {
    d("path", { d: "M-20 -28 h40 l16 44 h-72 z", style: { fill: "#ffe7a8", stroke: "var(--ink)", "stroke-width": 2.6 } });
    d("rect", { x: -24, y: -33, width: 48, height: 9, rx: 2, style: ink(2.4, "#fff") });
  },
};

// items: [{ is: a piece's name, name, what }], in the order the power goes, top to bottom.
export function chain(node, items) {
  clear(node);
  const gap = 104, tall = items.length * gap + 8;
  node.setAttribute("viewBox", `0 0 440 ${tall}`);
  node.setAttribute("class", "stage");
  node.setAttribute("role", "img");
  node.setAttribute("aria-label", items.map((i) => `${i.name}: ${i.what}`).join(". "));
  const art = group(node, {}), d = draw(art);
  d("line", { x1: 60, y1: 52, x2: 60, y2: tall - 60, style: { stroke: "var(--ink)", "stroke-width": 6 } });
  items.forEach((item, k) => {
    const g = group(art, { transform: `translate(60 ${56 + k * gap})` });
    PIECES[item.is](draw(g), g);
    say(art, item.name, { x: 126, y: 50 + k * gap, size: 25 });
    say(art, item.what, { x: 126, y: 79 + k * gap, size: 23, cls: "t-val" });
  });
}
