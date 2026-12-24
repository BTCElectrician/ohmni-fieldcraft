// The home page's small pictures. Every card's thumbnail is drawn on this one frame, so the eighteen read as
// a set: one bold subject in ART, and one figure, read from the card's own result, always in the same place
// and the same size, with the card's state shape beside it. Nothing else is written: at 250 px across, a
// word smaller than the figure cannot be read. Pixels only, like the rest of the kit.
//
// A scene opts in with `thumbView: THUMB.view` and, in build(), `if (stage.thumb) return myThumb(stage.root)`,
// where myThumb draws into frame(root).art and calls figure(text, state) on each update.

import { svg, group, label, setLabel, clear, stateShape } from "./stage.js";

// The whole drawing kit, so a scene's thumbnail needs one import: T.svg, T.sym, T.pick and the rest.
export * from "./stage.js";

export const THUMB = {
  view: [0, 0, 480, 270],
  // The subject: the whole sheet above the figure band.
  art: { x: 18, y: 16, w: 444, h: 180 },
  // The figure: the home page draws the same text at the same place while the picture loads
  // (home.js THUMB_FIGURE), so nothing moves when the drawing arrives.
  figure: { x: 22, y: 252, size: 46 },
  mark: { x: 440, y: 236, size: 36 },
};

const JUDGED = new Set(["pass", "marginal", "hold", "fail", "sized"]);

export function frame(root) {
  root.append(svg("rect", { x: 0, y: 0, width: 480, height: 270, class: "tb-sheet", style: { fill: "var(--sheet)" } }));
  const art = group(root, { class: "tb-art" });
  const mark = group(root, { class: "tb-mark" });
  const F = THUMB.figure;
  const fig = label(root, "", { x: F.x, y: F.y, size: F.size, cls: "t-big tb-fig" });
  return {
    art,
    figure(text, state = "none") {
      setLabel(fig, text);
      clear(mark);
      if (JUDGED.has(state)) stateShape(mark, state, THUMB.mark);
    },
  };
}

// ---------- pieces several thumbnails share ----------

// A night sky behind a subject.
export function night(parent, { x = 0, y = 0, w = 480, h = 200 } = {}) {
  return parent.appendChild(svg("rect", { x, y, width: w, height: h, rx: 4, style: { fill: "var(--night)" } }));
}

// A thick bar against a limit: solid to the limit, hatched past it, with the limit drawn across.
// `scale` is the value at the bar's full length; value and limit are numbers from the result or inputs.
export function bar(parent, { x, y, w, h, value, limit = null, scale, vertical = false, state = "none" }) {
  const g = group(parent, { class: `tb-bar st-${state}` });
  const len = (v) => Math.max(0, Math.min(1, v / scale)) * (vertical ? h : w);
  g.append(svg("rect", { x, y, width: w, height: h, style: { fill: "var(--grid-2)", stroke: "var(--ink)", "stroke-width": 2 } }));
  const solid = Number.isFinite(limit) ? Math.min(value, limit) : value;
  // Under the limit the bar is plain ink (green when it passes); only the part past the limit is marked, hatched.
  const fillColour = state === "pass" ? "var(--pass)" : "color-mix(in srgb, var(--ink) 80%, var(--blue))";
  const piece = (from, to, fill, extra = {}) => {
    const a = len(from), b = len(to);
    if (b <= a) return;
    g.append(svg("rect", vertical
      ? { x: x + 2, y: y + h - b, width: w - 4, height: b - a, style: { fill, ...extra } }
      : { x: x + a, y: y + 2, width: b - a, height: h - 4, style: { fill, ...extra } }));
  };
  piece(0, solid, `color-mix(in srgb, ${fillColour} 78%, var(--sheet))`);
  if (Number.isFinite(limit) && value > limit) piece(limit, value, "url(#hatch-fail)");
  if (Number.isFinite(limit)) {
    const at = len(limit);
    g.append(svg("line", vertical
      ? { x1: x - 10, y1: y + h - at, x2: x + w + 10, y2: y + h - at, style: { stroke: "var(--ink)", "stroke-width": 4 } }
      : { x1: x + at, y1: y - 10, x2: x + at, y2: y + h + 10, style: { stroke: "var(--ink)", "stroke-width": 4 } }));
  }
  return g;
}

// A PV module face on: a dark blue frame of cells.
export function module(parent, { x, y, w, h, cols = 3, rows = 4 }) {
  const g = group(parent, { class: "tb-module" });
  g.append(svg("rect", { x, y, width: w, height: h, rx: 2, style: { fill: "#163a73", stroke: "var(--ink)", "stroke-width": 2 } }));
  for (let c = 1; c < cols; c++) g.append(svg("line", { x1: x + (w * c) / cols, y1: y + 2, x2: x + (w * c) / cols, y2: y + h - 2, style: { stroke: "#5f86c4", "stroke-width": 1.2 } }));
  for (let r = 1; r < rows; r++) g.append(svg("line", { x1: x + 2, y1: y + (h * r) / rows, x2: x + w - 2, y2: y + (h * r) / rows, style: { stroke: "#5f86c4", "stroke-width": 1.2 } }));
  return g;
}

// A pipe along a path: a dark edge and a light body, `d` across.
export function pipe(parent, path, d, { fill = "color-mix(in srgb, var(--alum) 45%, #fff)" } = {}) {
  const g = group(parent, { class: "tb-pipe" });
  g.append(svg("path", { d: path, style: { fill: "none", stroke: "var(--ink)", "stroke-width": d + 4, "stroke-linecap": "butt", "stroke-linejoin": "round" } }));
  g.append(svg("path", { d: path, style: { fill: "none", stroke: fill, "stroke-width": d, "stroke-linecap": "butt", "stroke-linejoin": "round" } }));
  return g;
}

// A breaker handle in its case, seen face on, for a bold picture of gear.
export function breakerFace(parent, { x, y, w = 40, h = 70, on = true }) {
  const g = group(parent, { class: "tb-breaker" });
  g.append(svg("rect", { x, y, width: w, height: h, rx: 3, style: { fill: "#fff", stroke: "var(--ink)", "stroke-width": 2.5 } }));
  g.append(svg("rect", { x: x + w * 0.3, y: y + (on ? h * 0.18 : h * 0.5), width: w * 0.4, height: h * 0.32, rx: 2, style: { fill: "var(--ink)" } }));
  return g;
}

// draw(parent)("rect", { ... }) appends one element and returns it; ink(w) is the usual outline.
export const draw = (parent) => (tag, attrs) => parent.appendChild(svg(tag, attrs));
export const ink = (w = 2.5, fill = "none") => ({ fill, stroke: "var(--ink)", "stroke-width": w, "stroke-linejoin": "round" });

// A number for drawing only: NaN or a missing value draws as nothing.
export const n = (v) => { const x = Number(String(v).replace(/,/g, "")); return Number.isFinite(x) ? x : 0; };

// A motor seen from the side, its middle at x, y, `s` times 180 units across: finned frame on its feet, end
// bell, shaft and terminal box. Its lead comes in at the top of the terminal box: { x, y } returned.
export function motorBody(parent, { x, y, s = 1, fill = "#c9d3df" }) {
  const g = group(parent, { class: "tb-motor", transform: `translate(${x} ${y}) scale(${s})` });
  const d = draw(g);
  d("rect", { x: -40, y: -58, width: 46, height: 22, rx: 3, style: ink(3 / s, "#d5dee9") });
  d("rect", { x: -82, y: -40, width: 150, height: 80, rx: 16, style: ink(3.5 / s, fill) });
  for (let k = 0; k < 5; k++) d("line", { x1: -68, y1: -27 + k * 13, x2: 54, y2: -27 + k * 13, style: { stroke: "var(--ink-2)", "stroke-width": 2.2 / s } });
  d("rect", { x: 68, y: -24, width: 18, height: 48, rx: 4, style: ink(3 / s, "#b6c2d0") });
  d("rect", { x: 86, y: -7, width: 30, height: 14, style: ink(2.5 / s, "#e3eaf3") });
  for (const fx of [-74, 32]) d("path", { d: `M${fx} 40 L${fx + 10} 54 L${fx + 34} 54 L${fx + 44} 40`, style: ink(3 / s, "#b6c2d0") });
  return { node: g, lead: [x - 17 * s, y - 58 * s] };
}
