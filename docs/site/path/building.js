// One building, cut open, with every piece drawn the way it looks on the wall or on the floor. Tap a piece to see
// what it is, what room it's in and what feeds it, or follow the power to it from the street, one piece at a time.
// Pictures and words only: nothing here works out a number, and nothing moves until someone taps.
//
// A piece's `k` is the run that feeds it, named from the utility down, so svc/t1/dp/ef is fed by svc/t1/dp. The path
// to a piece is every run its name starts with.

import { PLACES } from "../home.js";
import { el } from "./el.js";
import { exhaustFan } from "./scene.js";
import { svg, group, reducedMotion } from "../kit/stage.js";
import { motorBody, breakerFace, module, draw, ink } from "../kit/thumb.js";

// ---------- what's in the building ----------

export const ROOMS = {
  yard: { name: "Outside", at: "Outside, on a pad", box: [0, 560, 206, 226] },
  main: { name: "Main electrical room", at: "Main electrical room, ground floor", sign: [354, 19], box: [212, 500, 294, 286] },
  pump: { name: "Pump room", at: "Pump room, ground floor", sign: [650, 20], box: [506, 500, 288, 286] },
  battery: { name: "Battery room", at: "Battery room, ground floor", sign: [956, 20], box: [796, 500, 322, 286] },
  office: { name: "Offices", at: "Offices, upstairs", sign: [359, 20], box: [212, 220, 294, 286] },
  electric: { name: "Electrical room", at: "Electrical room, upstairs", sign: [664, 20], box: [506, 220, 288, 286] },
  mech: { name: "Mechanical room", at: "Mechanical room, upstairs", sign: [956, 20], box: [796, 220, 322, 286] },
  roof: { name: "Roof", at: "On the roof", box: [212, 104, 770, 122] },
  depot: { name: "Fleet depot", at: "Fleet depot, next door", sign: [1400, 20], box: [1144, 500, 540, 286] },
};
const upstairs = new Set(["office", "electric", "mech"]);

export const PIECES = {
  utility: { k: "", room: "yard", name: "Utility transformer",
    say: "The power company's transformer. It brings their voltage down to 480 for this building." },
  board: { k: "svc", room: "main", name: "Main switchboard", print: "MSB", cards: ["10", "03"],
    say: "All the building's power comes in here. It goes through the meter, then the main breaker, then a breaker for each thing it feeds." },
  transformer: { k: "svc/t1", room: "electric", name: "Transformer", print: "T1", cards: ["01"],
    say: "It turns 480 volts into 208. The wires change color with the voltage: brown, orange and yellow for 480, then black, red and blue for 208. Those colors are common, but they aren't a code rule." },
  panel: { k: "svc/t1/dp", room: "electric", name: "Panel DP-1", print: "DP-1", cards: ["Solar 3", "Battery 1"],
    say: "It splits the power up. Each breaker feeds one run of wire: one goes to the fan, another to the lighting panel." },
  starter: { k: "svc/t1/dp/ef", room: "mech", name: "Starter", cards: ["08"],
    say: "It turns the fan on and off. The overload inside it trips if the motor pulls too much for too long. This room is hot, and the wire has to stand up to that." },
  fan: { k: "svc/t1/dp/ef/motor", room: "mech", name: "Exhaust fan", print: "EF-1", cards: ["07"],
    say: "The motor turns the wheel, and the hot air goes out through the roof." },
  lighting: { k: "svc/t1/dp/la", room: "office", name: "Lighting panel", print: "LA", cards: ["09"],
    say: "A smaller panel, just for the lights. Its breakers feed them." },
  lights: { k: "svc/t1/dp/la/lights", room: "office", name: "Lights",
    say: "This is the end of the run. The lights are on." },
  modules: { k: "svc/t1/dp/pv/dc", room: "roof", name: "Solar modules", cards: ["Solar 1", "Solar 2"], from: null, to: ["inverter"],
    say: "They make power from the sun, so this run goes the other way: down from the roof to Panel DP-1." },
  inverter: { k: "svc/t1/dp/pv", room: "roof", name: "Solar inverter", print: "INV-1", from: "modules", to: ["panel"],
    say: "It turns the modules' DC into AC and sends it down to Panel DP-1." },
  storage: { k: "svc/t1/dp/ess", room: "battery", name: "Battery inverter", short: "Inverter", print: "INV-2",
    say: "It charges the battery from Panel DP-1, and turns battery power back into AC." },
  battery: { k: "svc/t1/dp/ess/bat", room: "battery", name: "Battery",
    say: "It holds power for when the utility's goes out." },
  critical: { k: "svc/t1/dp/ess/cp", room: "battery", name: "Critical loads panel", print: "CP", cards: ["Battery 2"],
    say: "The panel with only the circuits the battery keeps on." },
  motors: { k: "svc/mcc", room: "pump", name: "Motor control center", print: "MCC-1", cards: ["04", "06"],
    say: "A tall steel cabinet full of motor starters. Prints call it an MCC. Its pipe turns the corner beside the transformer's, so the two bends have to match." },
  pump: { k: "svc/mcc/p1", room: "pump", name: "Pump", print: "P-1", cards: ["05"],
    say: "A motor turns it. Its starter is inside the motor control center." },
  depot: { k: "svc/db", room: "depot", name: "Depot switchboard", print: "DB-1", cards: ["02", "EV 3"],
    say: "The main board for the chargers. Its feeder comes underground from the main switchboard." },
  fast: { k: "svc/db/dc1", room: "depot", name: "Fast charger",
    say: "The big kind that feeds a vehicle DC." },
  stepdown: { k: "svc/db/tev", room: "depot", name: "Depot transformer", short: "Transformer", print: "T-EV",
    say: "It turns 480 volts into 208 for the smaller chargers." },
  chargers: { k: "svc/db/tev/evp", room: "depot", name: "Charger panel", print: "EVP", cards: ["EV 1"],
    say: "The panel for the smaller chargers. Each charger gets its own breaker." },
  charger: { k: "svc/db/tev/evp/ev1", room: "depot", name: "Level 2 charger", cards: ["EV 2"],
    say: "The slower kind of charger, common for cars and vans overnight." },
};
const ids = Object.keys(PIECES);

// Is run k on the way to these feeds? Its own run, everything upstream of it, and with a trailing /* everything below.
export function onPath(k, feeds) {
  return feeds.some((feed) => {
    const all = feed.endsWith("/*"), base = all ? feed.slice(0, -2) : feed;
    return base === k || base.startsWith(`${k}/`) || (all && k.startsWith(`${base}/`));
  });
}
const up = (k) => (k.includes("/") ? k.slice(0, k.lastIndexOf("/")) : k ? "" : null);
/** The piece that feeds this one, or null for the two places power starts: the utility and the solar modules. */
export const feeder = (id) => (PIECES[id].from !== undefined ? PIECES[id].from : ids.find((other) => PIECES[other].k === up(PIECES[id].k)) || null);
/** What this piece feeds. Solar feeds the panel, so the panel doesn't list it. */
export const feedsTo = (id) => PIECES[id].to || ids.filter((other) => PIECES[other].from === undefined && up(PIECES[other].k) === PIECES[id].k);
/** Every piece the power goes through to get to this one, in order, starting where it's made. */
export const route = (id) => (feeder(id) ? [...route(feeder(id)), id] : [id]);
/** The runs that light for a piece. Solar lights its own way down to the panel, not a path from the utility. */
const SUN = ["svc/t1/dp/pv/dc", "svc/t1/dp/pv"];
const solar = (id) => SUN.includes(PIECES[id].k);
const lit = (id, k) => (solar(id) ? SUN.includes(k) : onPath(k, [PIECES[id].k]));
const onWay = (id) => (solar(id) ? ["modules", "inverter", "panel"] : route(id));

// ---------- drawing ----------

const WORLD = { x: 0, y: 104, w: 1684, h: 776 }, HOME = 1130;   // HOME: where the building ends and the depot's yard begins
const C = { sky: "#d5e7f7", earth: "#b9ab98", room: "#f3f6fa", hot: "#fdebd3", wall: "#bcc6d2", steel: "#d3dce6", box: "#eef3f9" };
const WIRES = { 480: ["var(--p480-a)", "var(--p480-b)", "var(--p480-c)", "var(--egc)"], 208: ["var(--p208-a)", "var(--p208-b)", "var(--p208-c)", "var(--egc)"] };

// A path through points, each corner a bend of radius r.
function bent(points) {
  return points.map(([x, y, r = 14], i) => {
    if (!i) return `M${x} ${y}`;
    const next = points[i + 1];
    if (!next) return `L${x} ${y}`;
    const [px, py] = points[i - 1], toward = ([a, b]) => { const n = Math.hypot(a - x, b - y); return `${x + ((a - x) / n) * r} ${y + ((b - y) / n) * r}`; };
    return `L${toward([px, py])} Q${x} ${y} ${toward(next)}`;
  }).join(" ");
}

function paint(node) {
  const back = group(node, { "aria-hidden": "true" }), pipes = group(node, { "aria-hidden": "true" }), front = group(node, {});
  const b = draw(back), nodes = { rooms: {}, pieces: {}, runs: [] };
  const box = (x, y, w, h, fill, d = b, width = 2) => d("rect", { x, y, width: w, height: h, style: fill === null ? ink(width) : ink(width, fill) });
  const flat = (x, y, w, h, fill) => b("rect", { x, y, width: w, height: h, style: { fill } });

  // Sky and earth, wider than the sheet so a close-up never runs out of either.
  flat(-600, -300, 2900, 1070, C.sky);
  flat(-600, 770, 2900, 500, C.earth);
  b("line", { x1: -600, y1: 770, x2: 2300, y2: 770, style: { stroke: "var(--ink)", "stroke-width": 2 } });

  // The building: rooms, then the walls, floors and roof cut through.
  for (const [id, x, y, w, h] of [["office", 218, 238, 282, 240], ["electric", 510, 238, 280, 240], ["mech", 800, 238, 312, 240], ["main", 218, 506, 282, 252], ["pump", 510, 506, 280, 252], ["battery", 800, 506, 312, 252], ["depot", 1160, 520, 512, 238]]) {
    nodes.rooms[id] = group(back, { class: "b-room", "data-room": id });
    nodes.rooms[id].append(svg("rect", { x, y, width: w, height: h, style: { fill: id === "mech" ? C.hot : C.room } }));
  }
  for (const [x, y, w, h] of [[206, 200, 12, 570], [1112, 200, 12, 570], [500, 238, 10, 520], [790, 238, 10, 520], [206, 214, 918, 24], [206, 478, 918, 28], [206, 758, 918, 28], [1150, 520, 10, 250], [1144, 506, 540, 14], [1150, 758, 534, 28]]) box(x, y, w, h, C.wall);
  for (const [x, y] of [[207, 215], [207, 479], [207, 759], [1113, 215], [1113, 479], [1113, 759]]) flat(x, y, 10, 22, C.wall);

  // Pipe. Each run is drawn from the end the power comes from, so its arrows and its light go that way too.
  const run = (k, points, { size = 13, cut } = {}) => {
    const g = group(pipes, { class: "b-run", "data-k": k }), d = bent(points);
    const p = (cls, width) => { const path = svg("path", { d, class: cls, "stroke-width": width, pathLength: cls === "lit" ? 1 : undefined }); g.append(path); return path; };
    p("edge", size + 4); const line = p("body", size); p("shine", size / 4); p("lit", size);
    const arrows = group(g, { class: "b-arrows" }), total = line.getTotalLength();
    for (let at = 30; at < total - 14; at += 62) {
      const a = line.getPointAtLength(at - 3), z = line.getPointAtLength(at + 3), dx = z.x - a.x, dy = z.y - a.y;
      if (Math.min(Math.abs(dx), Math.abs(dy)) > 0.05) continue;   // not in a bend
      if (cut && Math.abs((a.x + z.x) / 2 - cut.x) < 40 && Math.abs((a.y + z.y) / 2 - cut.y) < 14) continue;
      arrows.append(svg("path", { d: "M-3.5 -5 L3 0 L-3.5 5", transform: `translate(${(a.x + z.x) / 2} ${(a.y + z.y) / 2}) rotate(${(Math.atan2(dy, dx) * 180) / Math.PI})` }));
    }
    if (cut) {   // a window cut in the pipe, to see the wires, with their voltage beside it
      const w = cut.w || 54, h = size + 5;
      g.append(svg("rect", { x: cut.x - w / 2, y: cut.y - h / 2, width: w, height: h, style: ink(1.6, "#fff") }));
      WIRES[cut.volts].forEach((color, i) => g.append(svg("line", { x1: cut.x - w / 2 + 1, x2: cut.x + w / 2 - 1, y1: cut.y - 5.7 + i * 3.8, y2: cut.y - 5.7 + i * 3.8, style: { stroke: color, "stroke-width": 2.8 } })));
      g.append(svg("text", { x: cut.x, y: cut.y + (cut.below ? 32 : -15), class: "b-volts", "text-anchor": "middle", text: `${cut.volts} V` }));
    }
    nodes.runs.push(g);
  };
  run("", [[-600, 828], [66, 828], [66, 756]]);
  run("svc", [[126, 756], [126, 828], [246, 828], [246, 754]], { cut: { x: 182, y: 828, volts: 480 } });
  run("svc/t1", [[394, 606], [394, 548, 42], [560, 548, 20], [560, 476]], { cut: { x: 466, y: 548, volts: 480 } });
  run("svc/mcc", [[422, 606], [422, 576, 14], [556, 576, 14], [556, 628]]);
  run("svc/db", [[440, 732], [471, 732, 12], [471, 828], [1192, 828], [1192, 754]], { cut: { x: 700, y: 828, volts: 480 } });
  run("svc/t1/dp", [[614, 418], [698, 418]]);
  run("svc/t1/dp/la", [[712, 320], [712, 268], [474, 268], [474, 332]], { cut: { x: 596, y: 268, volts: 208, below: true } });
  run("svc/t1/dp/la/lights", [[450, 332], [450, 262, 10], [270, 262]], { size: 8 });
  run("svc/t1/dp/ef", [[754, 320], [754, 268], [925, 268], [925, 332]], { cut: { x: 852, y: 268, volts: 208, below: true } });
  run("svc/t1/dp/ef/motor", [[925, 398], [925, 424, 10], [975, 424, 10], [975, 446]], { size: 9 });
  run("svc/t1/dp/pv/dc", [[636, 192], [702, 192]], { size: 9 });
  run("svc/t1/dp/pv", [[733, 202], [733, 320]]);
  run("svc/t1/dp/ess", [[760, 436], [760, 548], [960, 548], [960, 630]], { cut: { x: 866, y: 548, volts: 208 } });
  run("svc/t1/dp/ess/bat", [[944, 694], [944, 728, 10], [904, 728]], { size: 9 });
  run("svc/t1/dp/ess/cp", [[990, 662], [1048, 662]], { size: 9 });
  run("svc/mcc/p1", [[614, 668], [670, 668, 10], [670, 698]], { size: 9 });
  run("svc/db/dc1", [[1238, 706], [1274, 706]], { size: 9 });
  run("svc/db/tev", [[1222, 628], [1222, 604, 10], [1458, 604], [1458, 682]]);
  run("svc/db/tev/evp", [[1492, 724], [1533, 724, 10], [1533, 684]], { size: 9 });
  run("svc/db/tev/evp/ev1", [[1549, 684], [1549, 744, 10], [1580, 744]], { size: 9 });

  // The signs: each room's name on the floor under it, over any pipe that comes through.
  for (const [id, r] of Object.entries(ROOMS)) {
    if (!r.sign) continue;
    const [x, size] = r.sign, y = upstairs.has(id) ? 492 : 772;
    const g = group(nodes.rooms[id].parentNode === back ? front : back, { class: "b-sign", "data-room": id });
    g.append(svg("rect", { class: "b-tag", rx: 4 }), svg("text", { x, y: y + 7, "text-anchor": "middle", "font-size": size, text: r.name }));
  }

  // On a phone the whole building is a map of its rooms, so their names go over them, big enough to read.
  const far = [["yard", 100, 580, "Outside"], ["roof", 890, 176, "Roof"], ["office", 356, 372, "Offices"], ["electric", 648, 350, "Electrical", "room"], ["mech", 950, 350, "Mechanical", "room"],
    ["main", 356, 624, "Main", "electrical"], ["pump", 648, 624, "Pump", "room"], ["battery", 956, 624, "Battery", "room"]];
  const plates = far.map(([id, x, y, ...lines]) => {
    const g = svg("g", { class: "b-far", "aria-hidden": "true", "data-room": id }, svg("rect", { class: "b-tag", rx: 8 }));
    lines.forEach((line, i) => g.append(svg("text", { x, y: y + i * 42, "text-anchor": "middle", text: line })));
    return g;
  });

  // A piece: its own group, its name on the picture, and room around it for a finger.
  const piece = (id, hit, name, art) => {
    const p = PIECES[id], room = ROOMS[p.room];
    const g = group(front, { class: "b-piece", "data-id": id, tabindex: "0", role: "button", "aria-label": `${p.name}. ${room.at}` });
    const [x, y, w, h] = hit;
    g.append(svg("rect", { x, y, width: w, height: h, rx: 6, class: "b-hit" }));
    const inside = group(g, { class: "b-art" });
    art(draw(inside), inside);
    const { at, lines = [p.short || p.name], anchor = "start" } = name, words = group(g, { class: "b-name" });
    words.append(svg("rect", { class: "b-tag", rx: 6 }));
    lines.forEach((line, i) => words.append(svg("text", { x: at[0], y: at[1] + i * 26, "text-anchor": anchor, text: line })));
    nodes.pieces[id] = g;
  };
  const rows = (d, x, y, w, h, n) => { for (let r = 0; r < n; r++) for (const c of [0, 1]) d("rect", { x: x + c * (w / 2 + 2), y: y + r * (h / n), width: w / 2 - 2, height: h / n - 3, rx: 1.5, style: ink(1.3, "#fff") }); };
  const cabinet = (d, x, y, w, h, n) => { box(x, y, w, h, C.steel, d, 2.6); d("rect", { x: x + 7, y: y + 8, width: w - 14, height: h - 16, style: ink(1.4, "#fff") }); rows(d, x + 11, y + 13, w - 22, h - 24, n); };
  const vents = (d, x, y, w, n) => { for (let i = 0; i < n; i++) d("line", { x1: x, x2: x + w, y1: y + i * 6, y2: y + i * 6, style: { stroke: "var(--ink)", "stroke-width": 2 } }); };
  const dry = (d, x, y, w, h) => { box(x, y, w, h, "#c9d3df", d, 2.8); vents(d, x + 12, y + 12, w - 24, 3); vents(d, x + 12, y + h - 24, w - 24, 3); d("rect", { x: x + 5, y: y + h / 2 - 11, width: w - 10, height: 20, style: ink(1.4, "#fff") }); d("text", { x: x + w / 2, y: y + h / 2 + 4.5, "text-anchor": "middle", class: "b-plate", "font-size": w > 80 ? 14 : 12 }).textContent = "480 → 208"; };

  piece("lights", [232, 254, 190, 78], { at: [327, 322], anchor: "middle" }, (d) => {
    for (const x of [270, 384]) {
      d("path", { d: `M${x - 30} 284 L${x - 54} 478 H${x + 54} L${x + 30} 284 Z`, class: "b-glow" });
      d("rect", { x: x - 32, y: 268, width: 64, height: 16, rx: 2, style: ink(2.2, "#fff") });
      d("rect", { x: x - 27, y: 278, width: 54, height: 5, class: "b-lens" });
    }
  });
  piece("utility", [20, 596, 170, 180], { at: [96, 620], lines: ["Utility", "transformer"], anchor: "middle" }, (d) => {
    box(26, 756, 140, 16, "#d9d5cc", d);
    box(38, 664, 116, 92, "#7fa188", d, 2.8);
    d("path", { d: "M32 664 L44 652 H148 L160 664 Z", style: ink(2.6, "#9bb8a2") });
    d("line", { x1: 96, x2: 96, y1: 668, y2: 754, style: { stroke: "var(--ink)", "stroke-width": 2 } });
    d("rect", { x: 100, y: 704, width: 6, height: 16, style: { fill: "var(--ink)" } });
  });
  piece("board", [226, 546, 220, 214], { at: [230, 560], lines: ["Main", "switchboard"] }, (d, g) => {
    box(228, 604, 214, 154, C.steel, d, 3);
    for (const x of [299, 370]) d("line", { x1: x, x2: x, y1: 604, y2: 758, style: { stroke: "var(--ink)", "stroke-width": 2 } });
    d("circle", { cx: 263, cy: 648, r: 23, style: ink(2.4, "#fff") });
    d("path", { d: "M249 647 A14 14 0 0 1 277 647 M263 652 L272 641", style: ink(2.2) });
    breakerFace(g, { x: 316, y: 624, w: 37, h: 58 });
    for (const [x, words] of [[263, "Meter"], [334.5, "Main"]]) d("text", { x, y: 710, "text-anchor": "middle", class: "b-part" }).textContent = words;
    rows(d, 378, 622, 58, 118, 5);
  });
  piece("transformer", [518, 352, 100, 126], { at: [520, 378] }, (d) => dry(d, 524, 390, 92, 88));
  piece("panel", [626, 314, 146, 160], { at: [748, 466], anchor: "end" }, (d) => cabinet(d, 696, 318, 74, 122, 5));
  piece("starter", [806, 326, 148, 78], { at: [892, 374], anchor: "end" }, (d) => {
    box(900, 330, 50, 70, C.steel, d, 2.8);
    d("circle", { cx: 925, cy: 350, r: 7, class: "b-lamp" });
    d("rect", { x: 911, y: 372, width: 28, height: 14, rx: 2, style: ink(1.6, "#fff") });
  });
  piece("fan", [936, 282, 172, 196], { at: [1040, 306], lines: ["Exhaust", "fan"], anchor: "end" }, (d, g) => exhaustFan(group(g, { transform: "translate(722 247) scale(0.62)" }), -118));
  piece("lighting", [300, 326, 196, 130], { at: [492, 452], anchor: "end" }, (d) => cabinet(d, 436, 330, 54, 96, 4));
  piece("modules", [230, 118, 420, 96], { at: [238, 142] }, (d, g) => {
    for (let i = 0; i < 6; i++) {
      const x = 240 + i * 66;
      d("path", { d: `M${x + 8} 202 V213 M${x + 48} 202 V213`, style: { stroke: "var(--ink)", "stroke-width": 2.6 } });
      module(g, { x, y: 154, w: 58, h: 48, cols: 3, rows: 3 });
    }
  });
  piece("inverter", [694, 134, 268, 80], { at: [776, 182] }, (d) => {
    for (const x of [710, 756]) d("line", { x1: x, x2: x, y1: 202, y2: 214, style: { stroke: "var(--ink)", "stroke-width": 3 } });
    box(700, 142, 66, 60, "#dfe6ee", d, 2.8);
    d("rect", { x: 711, y: 151, width: 30, height: 14, rx: 2, style: ink(1.6, "#fff") });
    vents(d, 711, 178, 44, 3);
  });
  piece("storage", [838, 584, 158, 112], { at: [946, 606], anchor: "end" }, (d) => {
    box(926, 628, 66, 66, "#dfe6ee", d, 2.8);
    d("rect", { x: 937, y: 638, width: 30, height: 14, rx: 2, style: ink(1.6, "#fff") });
    vents(d, 937, 668, 44, 3);
  });
  piece("battery", [806, 654, 102, 104], { at: [810, 676] }, (d) => {
    box(812, 688, 94, 70, C.steel, d, 2.8);
    for (let i = 0; i < 4; i++) {
      d("rect", { x: 819 + i * 21, y: 702, width: 17, height: 48, rx: 2, style: ink(1.5, "#fff") });
      d("rect", { x: 824 + i * 21, y: 698, width: 7, height: 4, style: { fill: "var(--ink)" } });
      d("path", { d: `M${823.5 + i * 21} 713 h8 M${827.5 + i * 21} 709 v8`, style: { stroke: "var(--ink)", "stroke-width": 1.8 } });
    }
  });
  piece("critical", [962, 618, 148, 138], { at: [1106, 724], lines: ["Critical", "loads panel"], anchor: "end" }, (d) => cabinet(d, 1046, 620, 54, 82, 4));
  piece("motors", [530, 584, 216, 174], { at: [574, 594], lines: ["Motor control", "center"] }, (d) => {
    box(534, 626, 82, 132, C.steel, d, 2.8);
    for (let r = 0; r < 4; r++) for (const c of [0, 1]) {
      const x = 539 + c * 37, y = 632 + r * 31;
      d("rect", { x, y, width: 35, height: 28, rx: 1.5, style: ink(1.4, "#fff") });
      d("rect", { x: x + 5, y: y + 8, width: 5, height: 12, style: { fill: "var(--ink)" } });
      d("circle", { cx: x + 23, cy: y + 14, r: 4, style: ink(1.4, "#fff") });
    }
  });
  piece("pump", [640, 636, 148, 122], { at: [743, 670], anchor: "end" }, (d, g) => {
    const water = "#b8dfe6";
    d("path", { d: "M748 690 V640 H790 V656 H764 V690 Z", style: ink(2.2, water) });
    d("path", { d: "M762 704 H790 V722 H762 Z", style: ink(2.2, water) });
    box(642, 737, 136, 8, "#8c99a8", d); for (const x of [650, 762]) box(x, 745, 8, 13, "#8c99a8", d);
    motorBody(g, { x: 676, y: 717, s: 0.36 });
    d("circle", { cx: 750, cy: 712, r: 25, style: ink(2.8, "#dfe6ee") });
    d("circle", { cx: 750, cy: 712, r: 7, style: ink(2, "#fff") });
  });
  piece("depot", [1164, 534, 156, 224], { at: [1172, 560], lines: ["Depot", "switchboard"] }, (d, g) => {
    box(1170, 626, 70, 132, C.steel, d, 2.8);
    breakerFace(g, { x: 1192, y: 638, w: 26, h: 40 });
    rows(d, 1178, 690, 54, 60, 3);
  });
  piece("fast", [1268, 646, 150, 112], { at: [1324, 690], lines: ["Fast", "charger"] }, (d) => {
    box(1272, 652, 44, 106, "#fff", d, 2.8);
    d("rect", { x: 1280, y: 661, width: 28, height: 20, rx: 2, style: ink(1.6, "#24364f") });
    d("path", { d: "M1297 688 L1287 706 H1295 L1291 722 L1303 702 H1295 Z", style: { fill: "var(--ink)" } });
    d("path", { d: "M1316 724 q9 22 -2 26", style: ink(3.4) });
  });
  piece("stepdown", [1296, 618, 200, 140], { at: [1446, 646], anchor: "end" }, (d) => dry(d, 1420, 680, 76, 78));
  piece("chargers", [1488, 556, 182, 130], { at: [1666, 580], anchor: "end" }, (d) => cabinet(d, 1516, 604, 50, 82, 4));
  piece("charger", [1572, 612, 112, 146], { at: [1578, 632], lines: ["Level 2", "charger"] }, (d) => {
    box(1580, 676, 24, 82, "#fff", d, 2.6);
    d("rect", { x: 1585, y: 683, width: 14, height: 12, rx: 1.5, style: ink(1.4, "#24364f") });
    d("path", { d: "M1604 706 q12 26 24 14", style: ink(3) });
    d("path", { d: "M1616 746 V722 L1630 718 L1646 694 H1700 V746 Z", style: ink(2.6, "#8fb3d9") });
    d("path", { d: "M1640 718 L1652 700 H1676 V718 Z", style: ink(1.8, "#e9f3fb") });
    d("circle", { cx: 1642, cy: 746, r: 12, style: ink(2.6, "#46566b") }); d("circle", { cx: 1642, cy: 746, r: 4.5, style: ink(1.4, "#fff") });
  });

  front.append(...plates);

  // The room is hot, and a desk says office.
  const f = draw(back);
  f("path", { d: "M818 440 V412 a5 5 0 0 1 10 0 V440 a9 9 0 1 1 -10 0 Z", style: ink(1.8, "#fff") });
  f("line", { x1: 823, x2: 823, y1: 446, y2: 420, style: { stroke: "var(--fail)", "stroke-width": 4, "stroke-linecap": "round" } });
  f("circle", { cx: 823, cy: 447, r: 6, style: { fill: "var(--fail)" } });
  f("text", { x: 838, y: 444, class: "b-volts" }).textContent = "104°F";
  f("path", { d: "M226 440 H298 M233 440 V478 M291 440 V478", style: ink(4) });
  f("rect", { x: 241, y: 407, width: 40, height: 25, rx: 2, style: ink(2.2, "#dfe6ee") });
  f("path", { d: "M261 432 V440", style: ink(4) });

  return nodes;
}

// The tag behind a name, cut to the words on it. Done when it's shown, once the font is in.
function fitTag(g, pad) {
  const boxes = [...g.querySelectorAll("text")].map((t) => t.getBBox()), tag = g.querySelector(".b-tag");
  const x = Math.min(...boxes.map((b) => b.x)), y = Math.min(...boxes.map((b) => b.y));
  const right = Math.max(...boxes.map((b) => b.x + b.width)), bottom = Math.max(...boxes.map((b) => b.y + b.height));
  for (const [name, value] of Object.entries({ x: x - pad, y: y - pad / 4, width: right - x + 2 * pad, height: bottom - y + pad / 2 })) tag.setAttribute(name, value);
}

// ---------- the page ----------

const TOURS = [["fan", "Follow the power to the fan"], ["lights", "Follow it to the lights"]];
const PATHS = { fan: "two transformers, the main switchboard, a panel and a starter", lights: "two transformers, the main switchboard and two panels" };
const whole = (text) => text.replace(/([A-Z])-(?=\d)/g, "$1\u2060-\u2060");   // a tag like DP-1 stays on one line
const inWords = (id) => (PIECES[id].name.startsWith("Panel") ? PIECES[id].name : `the ${PIECES[id].name[0].toLowerCase()}${PIECES[id].name.slice(1)}`);
const where = (id) => ROOMS[PIECES[id].room].at;

/** Puts the building in `main`. site is where the cards and jobs live, when this page isn't beside them.
 *  first is a piece to open on, from an address such as #building-fan. */
export function building(main, { site = "", first = "" } = {}) {
  const picture = svg("svg", { class: "b-pic", role: "group", "aria-label": "A building cut open, with its electrical pieces in their rooms" });
  const hint = el("p"), words = el("div", { class: "b-words", "aria-live": "polite" }), actions = el("div", { class: "p-actions b-go" });
  const map = svg("svg", { class: "b-map", viewBox: "0 110 1684 690", "aria-hidden": "true" });
  main.replaceChildren(el("div", { class: "b" },
    el("div", { class: "p-bar" }, el("a", { href: `${site}#start`, text: "The Spell Book" })),
    el("div", { class: "b-head" }, el("h1", { tabindex: "-1", text: "Where the power goes" }), hint),
    el("figure", {}, picture), el("div", { class: "b-panel" }, words, actions)));
  const nodes = paint(picture);
  for (const [id, r] of Object.entries(ROOMS)) if (id !== "yard" && id !== "roof") map.append(svg("rect", { x: r.box[0], y: r.box[1], width: r.box[2], height: r.box[3], "data-room": id }));
  map.append(svg("rect", { x: 60, y: 660, width: 110, height: 126, "data-room": "yard" }), svg("rect", { x: 240, y: 140, width: 520, height: 80, "data-room": "roof" }));

  // at: the piece being looked at. trip: the pieces of the walk, when there is one. look: a room or yard being looked over.
  // kept: the piece they followed the power to, whose path stays lit when they step back to the whole building.
  let at = Object.hasOwn(PIECES, first) ? first : null, trip = null, look = null, kept = null, view = null, moving = 0;

  const size = () => ({ w: picture.clientWidth || 1100, h: picture.clientHeight || 520 });
  const small = () => size().w < 560;
  function frame() {
    const { w, h } = size(), wide = w >= 1000;
    const room = at ? PIECES[at].room : look;
    let [x, y, bw, bh] = room ? ROOMS[room].box : [WORLD.x, WORLD.y, wide ? WORLD.w : HOME, WORLD.h];
    const join = (other) => { const [a, c, aw, ch] = ROOMS[other].box, right = Math.max(x + bw, a + aw), low = Math.max(y + bh, c + ch); x = Math.min(x, a); y = Math.min(y, c); bw = right - x; bh = low - y; };
    if (at && w >= 700) {   // room enough to see the piece it comes from too
      const source = solar(at) ? "panel" : feeder(at);
      const alone = [x, y, bw, bh];
      if (source) join(PIECES[source].room);
      if (w / bw < 0.62) [x, y, bw, bh] = alone;
    } else if (at === "inverter") [x, y, bw, bh] = [530, 104, 440, 402];
    else if (at === "modules") bw = 440;
    else if (at === "transformer") bh += 60;
    else if (at && room === "depot") { x += at === "depot" || at === "fast" ? 0 : at === "stepdown" ? 130 : 246; bw = 294; }
    if (at === "fan") { y -= 110; bh += 110; }
    if (at === "utility" || at === "board" || at === "depot") bh += 70;   // the wire comes in underground
    const scale = Math.min(w / bw, h / bh, room ? 1.25 : 9), vw = w / scale, vh = h / scale;
    const keep = (from, size0, low, high) => (size0 >= high - low ? (low + high - size0) / 2 : Math.max(low, Math.min(high - size0, from)));
    return [keep(x + bw / 2 - vw / 2, vw, WORLD.x, WORLD.x + WORLD.w), keep(y + bh / 2 - vh / 2, vh, WORLD.y, WORLD.y + WORLD.h), vw, vh];
  }
  function aim(glide) {
    const to = frame(), from = view;
    cancelAnimationFrame(moving);
    const set = (v) => { view = v; picture.setAttribute("viewBox", v.map((n) => n.toFixed(1)).join(" ")); };
    if (!glide || !from || reducedMotion()) { set(to); return; }
    const began = performance.now(), last = 650;
    const tick = (now) => {
      const t = Math.min(1, Math.max(0, (now - began) / last)), e = t < 0.5 ? 2 * t * t : 1 - ((2 - 2 * t) ** 2) / 2;
      set(from.map((n, i) => n + (to[i] - n) * e));
      if (t < 1) moving = requestAnimationFrame(tick);
    };
    moving = requestAnimationFrame(tick);
  }

  const link = (id) => el("button", { type: "button", class: "b-link", onclick: () => pick(id), text: whole(PIECES[id].name) });
  const listed = (list) => list.flatMap((id, i) => [i ? (i === list.length - 1 ? " and " : ", ") : null, link(id)]);
  const question = (n) => el("p", { class: "b-card" }, el("a", { href: `${site}card.html?card=${encodeURIComponent(n)}` }, PLACES[n].q), ` Card ${n}`);
  const button = (text, onclick, quiet) => el("button", { type: "button", class: quiet ? "p-quiet" : "p-go", text, onclick });

  function talk() {
    const out = button("Whole building", () => { kept = at; at = trip = look = null; show(true); }, true);
    if (!at) {
      const wide = size().w >= 1000;
      words.replaceChildren(...(look ? [map, el("h2", { text: ROOMS[look].name }), el("p", { text: "Tap a piece to see what feeds it." })]
        : [el("p", { text: kept === "utility" || !kept ? "The power comes in from the street on the left. Follow it one piece at a time, all the way to the fan."
          : solar(kept) ? "The blue pipe is the way the sun's power comes down to the panel." : `The blue pipe is the whole way from the street to ${inWords(kept)}.` })]));
      actions.replaceChildren(...(look ? [out] : [...TOURS.map(([id, text], i) => button(text, () => { trip = route(id); at = trip[0]; show(true); }, i > 0)),
        wide ? null : button("See the fleet depot", () => { look = "depot"; show(true); }, true)].filter(Boolean)));
      return;
    }
    const p = PIECES[at], step = trip ? trip.indexOf(at) : -1, source = feeder(at), feeds = feedsTo(at);
    const next = trip && trip[step + 1], end = trip && !next;
    words.replaceChildren(...[map,
      el("p", { class: "b-where" }, trip ? `${step + 1} of ${trip.length}. ` : null, el("b", { text: where(at) }), p.print && p.print !== p.name.slice(6) ? whole(`. On a print it's ${p.print}.`) : "."),
      el("h2", { text: p.name }), el("p", { text: whole(p.say) }),
      end && PATHS[at] ? el("p", { text: `From the street to here: ${PATHS[at]}.` }) : null,
      trip ? null : el("p", { class: "b-feeds" }, el("b", { text: "Fed by " }), source ? link(source) : at === "utility" ? "the power company's line" : "the sun"),
      trip || !feeds.length ? null : el("p", { class: "b-feeds" }, el("b", { text: solar(at) ? "Sends power to " : "Feeds " }), ...listed(feeds)),
      ...(trip ? [] : (p.cards || []).map(question)),
    ].filter(Boolean));
    actions.replaceChildren(...[
      next ? button(`Next: ${inWords(next)}`, () => { at = next; show(true); }) : null,
      end && at === "fan" ? button("Now follow it to the lights", () => { trip = route("lights"); at = "panel"; show(true); }) : null,
      end && at === "fan" ? el("a", { class: "p-quiet", href: `${site}#fan-wire`, text: "Wire this fan" }) : null,
      trip && step > 0 && !(end && at === "fan") ? button("Back", () => { at = trip[step - 1]; show(true); }, true) : null,
      !trip && route(at).length > 1 ? button(solar(at) ? "Follow it from the roof" : "Follow the power to it", () => { trip = route(at); at = trip[0]; show(true); }, true) : null,
      out].filter(Boolean));
  }

  function show(glide) {
    const room = at ? PIECES[at].room : look, end = at || (look ? null : kept), way = end ? onWay(end) : [];
    picture.classList.toggle("is-traced", Boolean(end));
    picture.classList.toggle("is-far", !at && !look && small());
    picture.classList.toggle("is-on", end === "fan" || end === "lights");
    for (const g of nodes.runs) g.classList.toggle("on", Boolean(end) && (g.dataset.k ? lit(end, g.dataset.k) : !solar(end)));
    for (const [id, g] of Object.entries(nodes.pieces)) { g.classList.toggle("on", way.includes(id)); g.classList.toggle("at", id === at); if (id === at) { g.setAttribute("aria-current", "true"); fitTag(g.querySelector(".b-name"), 8); } else g.removeAttribute("aria-current"); }
    for (const g of [...picture.querySelectorAll(".b-sign"), ...map.children]) { const here = g.dataset.room === room; g.classList.toggle("at", here); if (here && g.matches(".b-sign")) fitTag(g, 6); }
    hint.textContent = picture.classList.contains("is-far") ? "Tap a room to look inside." : "Tap anything to see what feeds it.";
    if (picture.classList.contains("is-far")) for (const g of picture.querySelectorAll(".b-far")) fitTag(g, 12);
    const sign = nodes.pieces.depot.ownerSVGElement.querySelector('.b-sign[data-room="depot"]');   // a long room: its name stays in the part you can see
    const [left, , wide] = frame(), middle = room === "depot" ? Math.max(1240, Math.min(1590, Math.max(left, 1160) + (Math.min(left + wide, 1684) - Math.max(left, 1160)) / 2)) : 1400;
    sign.querySelector("text").setAttribute("x", middle);
    if (room === "depot") fitTag(sign, 6);
    const held = main.contains(document.activeElement) && document.activeElement.closest(".b-panel");
    words.parentNode.classList.toggle("is-trip", Boolean(trip));
    talk();
    if (glide && !site) history.replaceState(null, "", `#building${at ? `-${at}` : ""}`);   // so Back from a card returns to this piece
    if (held) actions.querySelector("button")?.focus({ preventScroll: true });
    aim(glide);
  }
  function pick(id) { trip = null; at = id; look = null; show(true); }

  picture.addEventListener("click", (event) => {
    const g = event.target.closest(".b-piece"), far = picture.classList.contains("is-far");
    if (far) {   // too small to hit one piece: go to its room first
      const spot = new DOMPoint(event.clientX, event.clientY).matrixTransform(picture.getScreenCTM().inverse());
      const hit = Object.entries(ROOMS).find(([, r]) => spot.x >= r.box[0] && spot.x <= r.box[0] + r.box[2] && spot.y >= r.box[1] && spot.y <= r.box[1] + r.box[3]);
      if (hit) { look = hit[0]; show(true); }
    } else if (g) pick(g.dataset.id);
  });
  picture.addEventListener("keydown", (event) => { const g = event.target.closest(".b-piece"); if (g && (event.key === "Enter" || event.key === " ")) { event.preventDefault(); pick(g.dataset.id); } });
  let was = 0;
  new ResizeObserver((_, watch) => { if (!picture.isConnected) { watch.disconnect(); return; } const { w } = size(); if (w !== was) { was = w; show(false); } }).observe(picture);
  show(false);
  document.fonts?.ready.then(() => { if (picture.isConnected) show(false); });
  return { pick, go: (id) => { trip = route(id); at = trip[0]; show(true); } };
}
