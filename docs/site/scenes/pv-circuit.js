// Solar 2, PV circuit: the 156 percent.
// What a person should see: the string's current growing twice on its way to the fuse, once at the module for
// sun brighter than the test and once at the lugs so the wire and fuse run cool, while the wire's own capacity
// is taken away on the roof by heat and by the wires sharing its pipe, until the two meet.
// The decision: which wire and which fuse this string gets, for this roof, this pipe height and this many wires.
// Every amp, degree and factor printed here is an input or is read out of the pv-circuit tool's own result, in
// the tool's order (the circled numbers). Bar heights are pixels on the amps scale; no amps are worked here.

import {
  article,
  svg, group, clear, pick, maybe, numberIn, step, check, worst, num, label, setLabel,
  dimension, conductors, raceway, stateShape, stateMark, sym, STATE_WORDS,
} from "../kit/stage.js";

// ---------- reading the tool's answer ----------

const SIZES = ["14", "12", "10", "8", "6", "4", "3", "2", "1", "1/0", "2/0", "3/0", "4/0", "250", "300", "350", "400", "500", "600", "700", "750", "800", "900", "1000"];
const findStep = (result, test) => (result.steps || []).find((s) => test(String(s.label))) || null;
const colOf = (text) => ((String(text).match(/(\d+C) column/) || [])[1] || "");

function read(result) {
  const a = pick(result, "answer");
  const max = step(result, "Maximum circuit current");
  const term = step(result, "Wire at the terminals");
  const dev = step(result, "Smallest overcurrent device");
  const roof = findStep(result, (l) => l.startsWith("Roof sun"));
  const temp = step(result, "Temperature the wire sees");
  const corr = step(result, "Correction for heat");
  const bund = step(result, "Adjustment for bundling");
  const fuseNeed = findStep(result, (l) => l.startsWith("Is a string fuse needed"));
  const atLugs = findStep(result, (l) => /^[#\d].* at the terminals$/.test(l));
  const after = findStep(result, (l) => /^[#\d].* after heat and bundling$/.test(l));
  const device = String(pick(a, ["overcurrent device"]));
  const wireText = String(pick(a, ["wire"]));
  const cLugs = check(result, "Wire at the terminals");
  const cRun = check(result, "Wire after heat and bundling");
  const cDev = check(result, "Device protects the wire");
  // Every other check the tool made (the device you have, the string fuse against the module's rating): the
  // verdict is the worst of all of them, and these are named where they are not drawn.
  const drawn = [cLugs, cRun, cDev].filter(Boolean);
  const all = maybe(result, "checks", []) || [];
  const extra = all.filter((k) => !drawn.includes(k));
  const fused = !/^not needed/.test(device);   // the tool may find no string fuse is needed
  const nth = (t, n) => { try { return numberIn(t, n); } catch { return null; } };
  const roofText = roof ? String(roof.formula) : "";
  // The inverter output circuit (AC): its current is the inverters' rated output, off the data sheet.
  const acStep = findStep(result, (l) => l.startsWith("Inverter continuous output current"));
  const thr = roofText.match(/([\d.]+) in/);
  return {
    imax: numberIn(max.result), imaxWords: String(max.result), maxSub: String(acStep ? acStep.substitution : max.substitution),
    ac: Boolean(acStep), deviceWord: acStep ? "overcurrent device" : "fuse",
    need: numberIn(term.result), needWords: String(term.result),
    devMin: fused ? nth(device, 0) : nth(dev.result, 0), devMax: fused ? nth(device, 1) : null, device, fused,
    devMinWords: String(dev.result),
    roofResult: roof ? String(roof.result) : "", roofRule: roofText.replace(/ \(believed to match .*\)$/, ""),
    roofAdds: Boolean(roof && /^\+/.test(String(roof.result))), threshold: thr ? Number(thr[1]) : null,
    tempWords: String(temp.result), tempSub: String(temp.substitution),
    corr: String(corr.result), bund: String(bund.result), bundSub: String(bund.substitution),
    fuseNeed: fuseNeed ? String(fuseNeed.result) : "",
    lugAmp: atLugs ? numberIn(atLugs.substitution) : null, lugCol: atLugs ? colOf(atLugs.formula) : "",
    base: after ? numberIn(after.substitution) : null, baseCol: after ? colOf(after.formula) : "",
    derated: cRun ? numberIn(cRun.name) : null,
    wireName: wireText.split(/ (?:works|does not work)/)[0], wireText,
    works: /works:/.test(wireText), smallest: maybe(a, ["smallest wire that works"], null),
    checks: { cLugs, cRun, cDev }, extra, all,
    state: worst(all.map((k) => k.state)) || "none",
  };
}
const sizeOf = (r) => (r.wireName.match(/^.*? (?:Cu|Al)\b/) || [r.wireName])[0];   // "#10 Cu", "250 kcmil Cu"

// ---------- layout ----------

const WIDE = {
  w: 1000, h: 680,
  a0: 290, a1: 84, axis: 50, title: 40,
  mod: [62, 250], run: [250, 722], box: [722, 976],
  roof: 636, px: 30, pipe: 26, wire: { gap: 6, width: 3.2 },
  font: { name: 17, val: 15, note: 13.5, key: 13, big: 30 },
};
// On a phone the sheet draws at about 0.7 (390 px wide): no word under 16 units (11 px), the figures 19
// (13 px). Fewer words, never smaller ones; the sheet runs longer for the list under the picture.
const TALL = {
  w: 480, h: 1050,
  a0: 452, a1: 86, axis: 38, title: 36,
  mod: [46, 140], run: [140, 330], box: [330, 472],
  roof: 742, px: 20, pipe: 20, legend: 806, row: 25, wire: { gap: 5, width: 2.8 },
  font: { name: 19, val: 19, note: 16, key: 16, big: 26 },
};

export default {
  tool: "pv-circuit",
  question: "What wire and what fuse does this string need, on this roof?",
  size: [WIDE.w, WIDE.h],
  tall: [TALL.w, TALL.h],
  thumbView: T.THUMB.view,
  knobs: [
    { path: "isc_amps", label: "Module short-circuit current (Isc)", short: "Isc", unit: "A", min: 4, max: 20, step: 0.1 },
    { path: "size", label: "Wire size", short: "Wire", unit: "AWG or kcmil", options: SIZES },
    { path: "ambient_c", label: "Hottest air at the site", short: "Air", unit: "°C", min: 10, max: 55, step: 1 },
    { path: "height_above_roof_in", label: "Pipe above the roof", short: "Height", unit: "in", min: 0, max: 6, step: 0.25 },
    { path: "ccc", label: "Current-carrying wires in the pipe", short: "Wires", unit: "", min: 2, max: 20, step: 1 },
  ],
  sweep: {
    path: "ambient_c", label: "Hottest air at the site", unit: "°C", min: 10, max: 55, step: 1,
    y: (frame) => read(frame.result).derated,
    yLabel: "Wire after heat and bundling", yUnit: "A",
    limit: (frame) => read(frame.result).imax,
    limitLabel: "Maximum circuit current",
  },

  headline(frame) {
    const r = read(frame.result);
    const state = r.state;
    const [size, metal] = sizeOf(r).split(" ");
    const devOk = !r.checks.cDev || r.checks.cDev.state !== "fail";
    const fuse = !r.fused ? ", no string fuse needed" : devOk ? ` on ${article(r.devMinWords)} ${r.deviceWord}` : `; ${r.deviceWord} ${r.device}`;
    const parts = [`${r.wireName.replace(sizeOf(r), "").trim()}${fuse}.`,
      `${r.lugAmp} A at the ${r.lugCol} lugs against ${r.needWords}; ${r.derated} A on the roof against ${r.imaxWords}.`];
    if (r.smallest) parts.push(`Smallest wire that works: ${r.smallest}.`);
    for (const k of r.extra) if (k.state !== "pass") parts.push(`${STATE_WORDS[k.state]}: ${k.name}.`);
    return { value: size, unit: metal, state, says: parts.join(" ") };
  },

  caption(frame) {
    const r = read(frame.result);
    if (r.ac) {
      return "Amps to scale up the left; heights above the roof to scale, run length not. The inverter's output current in " +
        "blue, the wire's capacity in copper. Circled numbers follow the calculator's own order. Conductors in plain ink.";
    }
    return "Amps to scale up the left; heights above the roof to scale, run length not. The string's current in " +
      "blue, the wire's capacity in copper. Circled numbers follow the calculator's own order. " +
      `String fuse: ${r.fuseNeed || "not worked"}${r.fuseNeed === "not needed" ? "" : ", so the wire is sized as if a fuse protects it"}. ` +
      "String leads in the common DC colours, + red and − black: local practice, not an NEC rule.";
  },

  describe(frame) {
    const i = frame.inputs;
    const r = read(frame.result);
    const c = r.checks;
    return [
      r.ac ? `Inverter output circuit: maximum circuit current ${r.imaxWords} (${r.maxSub}).`
        : `${i.strings} ${Number(i.strings) === 1 ? "string" : "strings"}, Isc ${i.isc_amps} A: maximum circuit current ${r.imaxWords} (${r.maxSub}).`,
      `At the lugs ${r.needWords}; ${r.wireName} carries ${r.lugAmp} A in the ${r.lugCol} column: ${c.cLugs ? STATE_WORDS[c.cLugs.state] : "not checked"}.`,
      `On the roof ${r.tempSub} is ${r.tempWords}; ${r.base} A in the ${r.baseCol} column × ${r.corr} for heat × ${r.bund} for ${r.bundSub} is ${r.derated} A against ${r.imaxWords}: ${c.cRun ? STATE_WORDS[c.cRun.state] : "not checked"}.`,
      `${r.ac ? "Overcurrent device" : "Fuse"} ${r.device}: ${c.cDev ? STATE_WORDS[c.cDev.state] : "not checked"}.`,
      ...r.extra.map((k) => `${k.name}: ${STATE_WORDS[k.state]}.`),
      r.smallest ? `Smallest wire that works: ${r.smallest}.` : "",
    ].filter(Boolean).join(" ");
  },

  build(stage) {
    if (stage.thumb) return thumbPicture(stage.root, (f) => this.headline(f));
    const tall = stage.layout === "tall";
    const L = tall ? TALL : WIDE;
    const F = L.font;
    const thumb = stage.thumb;
    const root = stage.root;
    const zw = (z) => z[1] - z[0];
    const HALO = "paint-order: stroke; stroke: var(--sheet); stroke-width: 4px; stroke-linejoin: round";
    const halo = (node, extra = "") => { if (node) node.setAttribute("style", `${HALO}${extra ? `; ${extra}` : ""}`); return node; };
    // Every word on this sheet is haloed: the dashed ties and grid run behind the figures, never through them.
    const say = (parent, text, o) => (thumb && !o.keep ? null : label(parent, text, { ...o, cls: `${o.cls || ""} dim-words`.trim() }));

    const fixed = group(root, { class: "pc-fixed" });
    const live = group(root, { class: "pc-live" });

    // The zone titles and the dashed lines that tie each part of the amps chart to the thing on the roof below.
    const zones = [[L.mod, tall ? "Module" : "At the module"], [L.run, tall ? "Pipe on the roof" : "In the pipe on the roof"],
      [L.box, tall ? "Combiner" : "At the combiner"]];
    // The inverter output circuit runs from the inverter to where it ties in; the names follow the circuit.
    const acZones = [tall ? "Inverter" : "At the inverter", null, tall ? "Tie-in" : "At the tie-in"];
    const zoneWords = zones.map(([z, name], k) => {
      // On a phone they start under the row that names the smallest wire, which runs across the zones.
      if (k) fixed.append(svg("line", { x1: z[0], y1: tall ? L.title + 30 : L.title - 18, x2: z[0], y2: L.roof - 4,
        style: { stroke: "var(--rule)", "stroke-width": 1.2, "stroke-dasharray": "5 5" } }));
      return say(fixed, name, { x: (z[0] + z[1]) / 2, y: L.title, size: F.name, anchor: "middle", cls: "t-name", max: zw(z) - 10 });
    });

    // The roof deck, the same in every frame.
    fixed.append(svg("rect", { x: 14, y: L.roof, width: L.w - 28, height: 12, "data-keep-clear": "the roof",
      style: { fill: "url(#hatch-off)", stroke: "var(--ink-2)", "stroke-width": 1.2 } }));
    say(fixed, "Roof", { x: tall ? L.w - 18 : 18, y: L.roof + 28, size: F.note, anchor: tall ? "end" : "start", cls: "t-note" });

    // How wide a label came out, measured when the page can, estimated when it cannot. Pixels only.
    const wide = (node, size) => {
      if (!node) return 0;
      if (typeof node.getComputedTextLength === "function" && node.isConnected) { const w = node.getComputedTextLength(); if (w > 0) return w; }
      return String(node.textContent || "").length * size * 0.56;
    };
    const KR = tall ? 11.5 : F.key * 0.82;   // a circled number's radius
    const KGAP = KR + 7;       // from its centre to the words it numbers
    // A circled number, the calculator's step order.
    const key = (parent, n, x, y) => {
      if (thumb) return;
      const g = group(parent, { class: "pc-key" });
      g.append(svg("circle", { cx: x, cy: y, r: KR, style: { fill: "var(--ink)", stroke: "none" } }));
      // The disc sits over any tie that runs under it; its number carries the disc's own colour as a halo.
      label(g, String(n), { x, y: y + F.key * 0.36, size: F.key, anchor: "middle", cls: "t-val" })
        .setAttribute("style", "fill: var(--sheet); paint-order: stroke; stroke: var(--ink); stroke-width: 3px; stroke-linejoin: round");
    };

    return (frame) => {
      const i = frame.inputs;
      const r = read(frame.result);
      const c = r.checks;
      zoneWords.forEach((node, k) => { if (node && (acZones[k] || !r.ac)) setLabel(node, r.ac ? acZones[k] : zones[k][1]); });
      clear(live);
      const g = {
        chart: group(live, {}), fills: group(live, {}), lines: group(live, {}),
        elev: group(live, {}), words: group(live, {}), keys: group(live, {}),
      };

      // ----- the amps scale -----
      const top = Math.max(r.base || 0, r.lugAmp || 0, r.devMax, r.devMin, r.need, r.imax) * 1.12;
      const A = (amps) => L.a0 - (Math.max(0, amps) / top) * (L.a0 - L.a1);
      const tick = top <= 45 ? 5 : [10, 20, 50, 100].find((t) => top <= 11 * t) || 200;   // no closer than their figures can be read
      const gridLines = [];
      g.chart.append(svg("line", { x1: L.axis, y1: L.a0, x2: L.w - 22, y2: L.a0, style: { stroke: "var(--ink)", "stroke-width": 1.6 } }));
      g.chart.append(svg("line", { x1: L.axis, y1: L.a0, x2: L.axis, y2: L.a1 - 6, style: { stroke: "var(--ink)", "stroke-width": 1.4 } }));
      // A baseline nudged so no grid line runs through its letters: to just above the line or just under it.
      // dir 1 moves it down, away from a line above it; -1 moves it up, away from a line below.
      const offGrid = (y, size, dir) => {
        for (let t = tick; t <= top; t += tick) {
          const gy = A(t);
          if (gy > y - size * 0.86 - 1 && gy < y + size * 0.3 + 1) return dir > 0 ? gy + size * 0.86 + 2 : gy - size * 0.3 - 2;
        }
        return y;
      };
      // A circled number's centre moved up off any grid line through its digits.
      const keyOffGrid = (cy) => {
        for (let t = tick; t <= top; t += tick) {
          const gy = A(t);
          if (Math.abs(gy - cy) < F.key * 0.5 + 2) return gy - F.key * 0.5 - 3;
        }
        return cy;
      };
      for (let t = 0; t <= top; t += tick) {
        g.chart.append(svg("line", { x1: L.axis - 5, y1: A(t), x2: L.axis, y2: A(t), style: { stroke: "var(--ink)", "stroke-width": 1.2 } }));
        if (t && !thumb) gridLines.push({ y: A(t), node: g.chart.appendChild(svg("line", { x1: L.axis, y1: A(t), x2: L.w - 22, y2: A(t), style: { stroke: "var(--grid)", "stroke-width": 1 } })) });
        say(g.chart, String(t), { x: L.axis - 8, y: A(t) + 4, size: F.key, anchor: "end", cls: "t-note" });
      }
      say(g.chart, "amps", { x: 6, y: L.a1 - 12, size: F.note, cls: "t-note" });

      // ----- the string's current: Isc on the label, then × 1.25 for the sun -----
      const bw = Math.min(34, zw(L.mod) * 0.22);
      const xIsc = L.mod[0] + zw(L.mod) * 0.16;
      const xMax = L.mod[0] + zw(L.mod) * 0.58;
      const strings = Math.max(1, Number(i.strings) || 1);
      const isc = Number(i.isc_amps);
      const BLUE = "color-mix(in srgb, var(--blue) 30%, var(--sheet))";
      const SUN = "color-mix(in srgb, var(--amber) 70%, var(--sheet))";
      // The inverter output circuit: one bar, the inverters' rated output, with no Isc and no sun.
      if (r.ac) g.fills.append(svg("rect", { x: xMax, y: A(r.imax), width: bw, height: L.a0 - A(r.imax), style: { fill: BLUE, stroke: "var(--ink)", "stroke-width": 1.2 } }));
      for (let s = 0; s < (r.ac ? 0 : strings); s++) {
        for (const x of [xIsc, xMax]) {
          g.fills.append(svg("rect", { x, y: A(isc * (s + 1)), width: bw, height: A(isc * s) - A(isc * (s + 1)),
            style: { fill: BLUE, stroke: "var(--ink)", "stroke-width": 1.2 } }));
        }
      }
      // The sun's share: from the top of the Isc stack to the maximum circuit current, in pixels.
      if (!r.ac) {
        g.fills.append(svg("rect", { x: xMax, y: A(r.imax), width: bw, height: Math.max(0, A(isc * strings) - A(r.imax)),
          style: { fill: SUN, stroke: "var(--ink)", "stroke-width": 1.2 } }));
        g.lines.append(svg("path", { d: `M${xIsc + bw},${A(isc * strings)} H${xMax}`, style: { stroke: "var(--ink-2)", "stroke-width": 1, "stroke-dasharray": "3 3", fill: "none" } }));
        const iscWords = strings > 1 ? r.maxSub.replace(/ x 1\.25$/, "") : `${num(isc, { digits: 2 })} A`;
        // On a phone the bars are too narrow for the Isc figure over them: it goes under its name below the axis.
        if (tall) say(g.words, iscWords, { x: xIsc + bw / 2, y: L.a0 + 39, size: F.note, anchor: "middle", cls: "t-val" });
        else say(g.words, iscWords, { x: xIsc + bw / 2, y: offGrid(A(isc * strings) - 8, F.val, -1), size: F.val, anchor: "middle", cls: "t-val" });
        say(g.words, "Isc", tall ? { x: xIsc + bw, y: L.a0 + 18, size: F.note, anchor: "end", cls: "t-note" }
          : { x: xIsc + bw / 2, y: L.a0 + 18, size: F.note, anchor: "middle", cls: "t-note" });
      }
      say(g.words, r.ac ? "output" : "× 1.25", { x: xMax + bw / 2, y: L.a0 + 18, size: F.note, anchor: "middle", cls: "t-note" });
      const imaxLY = offGrid(A(r.imax) - 8, F.name, -1);
      say(g.words, r.imaxWords, { x: tall ? xMax - 2 : xMax + bw / 2, y: imaxLY, size: F.name, anchor: tall ? "start" : "middle", cls: "t-name", keep: true });
      if (!thumb) {
        const imaxNode = g.words.lastChild;
        const half = wide(imaxNode, F.name) / 2;
        // On a phone it stays in the module's part: back to the left when a long figure would cross into the pipe's.
        if (tall && imaxNode && xMax - 2 + half * 2 > L.run[0] - 4) imaxNode.setAttribute("x", Math.max(4, L.run[0] - 4 - half * 2));
        if (tall) key(g.keys, 1, xMax + bw / 2, keyOffGrid(imaxLY - F.name * 0.74 - KR - 4));
        else key(g.keys, 1, xMax + bw / 2 + half + KGAP, imaxLY - 5);
      }

      // ----- the wire's capacity, in copper: the 90C column taken down on the roof, the lug column at the box -----
      const COPPER = "color-mix(in srgb, var(--copper) 20%, transparent)";
      const runA = L.run[0] + 14, runB = L.run[1];
      const f0 = L.run[0] + zw(L.run) * (tall ? 0.3 : 0.4), f1 = L.run[0] + zw(L.run) * (tall ? 0.62 : 0.66);
      const runBad = c.cRun && c.cRun.state === "fail";
      const lugBad = c.cLugs && c.cLugs.state === "fail";
      if (r.base !== null && r.derated !== null) {
        const ceil = `M${runA},${A(r.base)} H${f0} L${f1},${A(r.derated)} H${runB}`;
        g.fills.append(svg("path", { d: `${ceil} V${L.a0} H${runA} Z`, style: { fill: COPPER, stroke: "none" } }));
        g.lines.append(svg("path", { d: `M${runA},${A(r.base)} H${f0}`, style: { stroke: "var(--copper)", "stroke-width": 2, "stroke-dasharray": "6 4", fill: "none" } }));
        g.lines.append(svg("path", { d: `M${f0},${A(r.base)} L${f1},${A(r.derated)} H${runB}`,
          style: { stroke: runBad ? "var(--fail)" : "var(--copper)", "stroke-width": 3.4, fill: "none" } }));
      }
      if (r.lugAmp !== null) {
        g.fills.append(svg("rect", { x: L.box[0], y: A(r.lugAmp), width: zw(L.box) - 20, height: L.a0 - A(r.lugAmp), style: { fill: COPPER } }));
        g.lines.append(svg("path", { d: `M${L.box[0]},${A(r.lugAmp)} H${L.box[1] - 20}`,
          style: { stroke: lugBad ? "var(--fail)" : "var(--copper)", "stroke-width": 3.4, fill: "none" } }));
      }

      // ----- the string's current along the run, and × 1.25 more at the lugs -----
      const stepX = L.box[0] + 16;
      const runEnd = L.box[1] - 20;
      g.fills.append(svg("path", { d: `M${xMax + bw},${L.a0} V${A(r.imax)} H${stepX} V${L.a0} Z`,
        style: { fill: "color-mix(in srgb, var(--blue) 16%, transparent)" } }));
      g.fills.append(svg("path", { d: `M${stepX},${L.a0} V${A(r.need)} H${runEnd} V${L.a0} Z`,
        style: { fill: "color-mix(in srgb, var(--blue) 16%, transparent)" } }));
      g.fills.append(svg("rect", { x: stepX, y: A(r.need), width: runEnd - stepX, height: Math.max(0, A(r.imax) - A(r.need)),
        style: { fill: "color-mix(in srgb, var(--blue) 30%, transparent)" } }));
      g.lines.append(svg("path", { d: `M${xMax + bw},${A(r.imax)} H${stepX} V${A(r.need)} H${runEnd}`,
        style: { stroke: "var(--blue)", "stroke-width": 3.4, fill: "none", "stroke-linejoin": "round" } }));
      // Where the current is over what the wire carries, the overlap is hatched: the tool said so in its check.
      if (runBad) g.fills.append(svg("rect", { x: f1, y: A(r.imax), width: runB - f1, height: Math.max(0, A(r.derated) - A(r.imax)), style: { fill: "url(#hatch-fail)" } }));
      if (lugBad) g.fills.append(svg("rect", { x: stepX, y: A(r.need), width: runEnd - stepX, height: Math.max(0, A(r.lugAmp) - A(r.need)), style: { fill: "url(#hatch-fail)" } }));

      // ----- the fuse: at least the 125 percent, at most what the wire allows -----
      const fx = L.box[1] - 9;
      const devBad = c.cDev && c.cDev.state === "fail";
      const fLo = A(r.devMin), fHi = r.devMax !== null ? A(r.devMax) : fLo;
      g.lines.append(svg("rect", { x: fx - 8, y: fLo - 4, width: 16, height: 8, class: "sym-body", style: { "stroke-width": 1.6 } }));
      g.lines.append(svg("path", { d: `M${fx - 7},${fLo} H${fx + 7} M${fx},${fLo} V${fHi} M${fx - 7},${fHi} H${fx + 7}`,
        style: { stroke: devBad ? "var(--fail)" : "var(--ink)", "stroke-width": 2.6, fill: "none", ...(r.fused ? {} : { "stroke-dasharray": "3 2" }) } }));
      if (devBad) g.lines.append(svg("rect", { x: fx - 6, y: Math.min(fLo, fHi), width: 12, height: Math.abs(fLo - fHi), style: { fill: "url(#hatch-fail)", stroke: "var(--fail)", "stroke-width": 1 } }));

      // ----- words on the chart -----
      if (!thumb) {
        const lugsY = r.lugAmp !== null ? A(r.lugAmp) : L.a1;
        // Baselines in the combiner's part of the chart, each kept clear of the ones already placed.
        const taken = [];
        // The two lines that run across the combiner's part: the lugs' capacity and the current at the lugs.
        const hLines = [r.lugAmp !== null ? A(r.lugAmp) : null, A(r.need)].filter((v) => v !== null);
        const clearOf = (y, size) => hLines.every((ly) => ly < y - size * 0.86 - 2.5 || ly > y + size * 0.3 + 2.5);
        const fits = (v, size) => v > L.a1 + size * 0.86 && v < L.a0 - size * 0.3 - 3 && clearOf(v, size) && taken.every((t) => Math.abs(t - v) >= (tall ? 22 : 17));
        const place = (cands, size = F.val) => {
          // The preferred spots in order; failing those, the nearest clear row to the first, up or down.
          let y = cands.find((v) => fits(v, size));
          for (let d = 1; y === undefined && d < L.a0 - L.a1; d += 1) {
            y = [cands[0] + d, cands[0] - d].find((v) => fits(v, size));
          }
          y = y ?? cands[0];
          taken.push(y);
          return y;
        };
        const fy = Math.min(fLo, fHi), fb = Math.max(fLo, fHi);
        const og = (list) => list.map(([y, dir]) => offGrid(y, F.val, dir));
        const lugY = place(og([[lugsY - 9, -1], [lugsY + 19, 1], [lugsY - 26, -1], [lugsY + 36, 1]]));
        const needY = place(og([[A(r.need) + 19, 1], [A(r.need) - 9, -1], [A(r.need) + 36, 1], [A(r.need) - 26, -1]]));
        const fuseY = place(og([[fy - 8, -1], [fb + 18, 1], [fy - 26, -1], [fb + 36, 1], [fy - 44, -1]]), F.note);
        // On the roof: above the line while the wire carries the current, below it once it does not.
        let derY = offGrid(runBad ? A(r.derated) + 20 : A(r.derated) - 9, F.name, runBad ? 1 : -1);
        // Under its line in the blue while there is room above the axis, else above; clear of the factor rows.
        const factorYs = [];
        const imaxAt = () => [offGrid(A(r.imax) + 19, F.val, 1), offGrid(A(r.imax) - 8, F.val, -1),
          ...factorYs.map((fy2) => offGrid(fy2 + 19, F.val, 1))]
          .find((y) => y > L.a1 + 4 && y < L.a0 - 4 && factorYs.every((fy2) => Math.abs(fy2 - y) >= 17)) ?? A(r.imax) - 8;
        if (tall) {
          // On a phone only the figures sit on the chart; the circled list below says what each one is.
          if (r.base !== null) halo(say(g.words, `${r.base} A`, { x: runA + 2, y: offGrid(A(r.base) - 7, F.val, -1), size: F.val, cls: "t-val" }));
          if (r.derated !== null) {
            const dn = halo(say(g.words, `${r.derated} A`, { x: runB - 6, y: derY, size: F.name, anchor: "end", cls: "t-name" }));
            // Over the flat, risen clear of the slope where the figure reaches back over it.
            const left = runB - 6 - wide(dn, F.name);
            if (!runBad && r.base !== null && left < f1 + 3) {
              const t = Math.max(0, Math.min(1, (left - 3 - f0) / Math.max(1, f1 - f0)));
              const ys = A(r.base) + t * (A(r.derated) - A(r.base));
              const y = offGrid(Math.min(derY, ys - F.name * 0.3 - 4), F.name, -1);
              dn.setAttribute("y", y);
              derY = y;
            }
            const kx = runB - 6 - wide(dn, F.name) - KGAP;
            // Beside its figure, unless the slope down to it runs there; then over the figure's first digit.
            if (!runBad && kx - KR < f1 + 4) key(g.keys, 10, kx + KGAP + KR, keyOffGrid(derY - F.name * 0.86 - KR - 3));
            else key(g.keys, 10, kx, derY - 5);
          }
          if (r.lugAmp !== null) {
            halo(say(g.words, `${r.lugAmp} A`, { x: stepX + 8 + KGAP, y: lugY, size: F.val, cls: "t-val" }));
            key(g.keys, 9, stepX + 8, lugY - 5);
          }
          halo(say(g.words, r.needWords, { x: stepX + 8 + KGAP, y: needY, size: F.val, cls: "t-val" }), "fill: var(--blue)");
          key(g.keys, 2, stepX + 8, needY - 5);
          const fn = halo(say(g.words, r.fused ? `${r.devMin} A ${r.ac ? "device" : "fuse"}` : `${r.devMin} A if fused`, { x: fx - 12, y: fuseY, size: F.note, anchor: "end", cls: "t-val" }));
          // Before its words while that stays in the combiner's part; else over their first letters.
          const k3 = fx - 12 - wide(fn, F.note) - KGAP;
          if (k3 - KR >= L.box[0] + 4) key(g.keys, 3, k3, fuseY - 5);
          else key(g.keys, 3, k3 + KGAP + KR, keyOffGrid(fuseY - F.note * 0.86 - KR - 3));
        } else {
          if (r.base !== null) {
            halo(say(g.words, `${r.base} A: ${sizeOf(r)} in the ${r.baseCol} column`, { x: runA + 2, y: A(r.base) - 8, size: F.val, cls: "t-val" }));
            // The two factors that take it down the slope, under the column's line, in the tool's order.
            factorYs.push(A(r.base) - 8);
            let rowY = A(r.base) + 5;
            [[6, `× ${r.corr} for ${r.tempWords}`], [7, `× ${r.bund} for ${r.bundSub}`]].forEach(([nk, text]) => {
              let y = offGrid(rowY + 19, F.note, 1);
              // Never on the current's line: the row and its circled number go under it.
              const iy = A(r.imax);
              if (iy > y - 4.5 - KR - 2 && iy < y + F.note * 0.3 + 2.5) y = iy + KR + 7;
              rowY = y;
              factorYs.push(y);
              key(g.keys, nk, runA + 4 + KR, y - 4.5);
              // As wide as the room before the slope comes down through the row.
              const drop = A(r.derated) - A(r.base);
              const slopeX = drop > 1 ? f0 + Math.min(1, (y - 12 - A(r.base)) / drop) * (f1 - f0) : f1;
              halo(say(g.words, text, { x: runA + 4 + KR + KGAP, y, size: F.note, cls: "t-val", max: Math.max(f0 - runA - 30, slopeX - runA - 38) }));
            });
          }
          if (r.derated !== null) {
            // What is left on the roof, on the flat after the slope: the figure, then what it is.
            // Under the line when the wire falls short; over the current's line instead if that runs off the axis.
            let y1 = runBad ? A(r.derated) + 20 : A(r.derated) - 27;
            if (runBad && y1 + 17 + F.note * 0.3 > L.a0 - 4) y1 = A(r.imax) - 25;
            const y2 = y1 + 17;
            key(g.keys, 10, f1 + 10 + KR, y1 - 6);
            const dn = halo(say(g.words, `${r.derated} A`, { x: f1 + 10 + KR + KGAP, y: y1, size: F.name, cls: "t-name" }));
            if (c.cRun) stateShape(g.keys, c.cRun.state, { x: f1 + 10 + KR + KGAP + wide(dn, F.name) + 14, y: y1 - 6, size: 16 });
            halo(say(g.words, "after heat and bundling", { x: f1 + 10, y: y2, size: F.note, cls: "t-note", max: runB - f1 - 14 }));
          }
          // As wide as the room before the slope, where the slope comes down through its row.
          const iY = imaxAt();
          const iDrop = A(r.derated) - A(r.base);
          // The slope fills heights A(base) to A(derated); its leftmost point inside the row's band limits the row.
          const iTop = Math.max(iY - F.val * 0.86 - 3, r.base !== null ? A(r.base) : Infinity);
          const iSlope = r.base !== null && iDrop > 1 && iTop <= Math.min(iY + F.val * 0.3 + 3, A(r.derated))
            ? f0 + ((iTop - A(r.base)) / iDrop) * (f1 - f0) : f1;
          halo(say(g.words, `${r.imaxWords} maximum circuit current`, { x: runA + 4, y: iY, size: F.val, cls: "t-val",
            max: Math.min(f1 - runA - 14, iSlope - runA - 14) }), "fill: var(--blue)");
          if (r.lugAmp !== null) {
            const ln = halo(say(g.words, `${r.lugAmp} A: ${r.lugCol} lugs`, { x: stepX + 6 + KR + KGAP, y: lugY, size: F.val, cls: "t-val", max: zw(L.box) - 90 }));
            if (c.cLugs) stateShape(g.keys, c.cLugs.state, { x: stepX + 6 + KR + KGAP + wide(ln, F.val) + 13, y: lugY - 5, size: 15 });
            key(g.keys, 9, stepX + 6 + KR, lugY - 5);
          }
          // The 125 percent at the lugs, and the fuse at its mark, on baselines kept apart.
          key(g.keys, 2, stepX + 6 + KR, needY - 5);
          halo(say(g.words, `${r.needWords} at the lugs`, { x: stepX + 6 + KR + KGAP, y: needY, size: F.val, cls: "t-val", max: zw(L.box) - 60 }), "fill: var(--blue)");
          const fn = halo(say(g.words, r.fused ? `${r.devMin} A ${r.ac ? "device" : "fuse"}` : `${r.devMin} A if fused`, { x: fx - 14, y: fuseY, size: F.val, anchor: "end", cls: "t-val" }));
          key(g.keys, 3, fx - 14 - wide(fn, F.val) - KGAP, fuseY - 5);
        }
      }

      // ----- the roof, the pipe and the box, to the same x -----
      const E = g.elev;
      const h = Math.max(0, Number(i.height_above_roof_in) || 0);
      const bottom = L.roof - h * L.px;
      const cy = bottom - L.pipe / 2;
      const p0 = L.run[0] + 10, p1 = L.box[0] + 22;
      const inSun = String(i.rooftop_in_sun).toLowerCase() === "yes" && r.threshold !== null;
      // The roof-sun layer: under the threshold the air the pipe sits in is hotter. Heights to scale.
      if (inSun) {
        const lh = r.threshold * L.px;
        E.append(svg("rect", { x: p0, y: L.roof - lh, width: p1 - p0, height: lh, "data-keep-clear": "the roof-sun layer",
          style: r.roofAdds ? { fill: "color-mix(in srgb, var(--amber) 55%, transparent)", stroke: "var(--hold)", "stroke-width": 1 }
            : { fill: "none", stroke: "var(--hold)", "stroke-width": 1.2, "stroke-dasharray": "4 3" } }));
      }
      // Supports from the roof up to the pipe.
      for (let x = p0 + 40; x < p1 - 20; x += tall ? 70 : 110) {
        if (h > 0) E.append(svg("rect", { x: x - 5, y: bottom, width: 10, height: L.roof - bottom, style: { fill: "var(--alum)", stroke: "var(--ink-2)", "stroke-width": 1 } }));
      }
      // The module, edge-on on its rack, and the sun on it.
      const m0 = [L.mod[0] + 8, L.roof - (tall ? 38 : 48)], m1 = [L.mod[1] - (tall ? 14 : 30), L.roof - (tall ? 92 : 124)];
      const sun = tall ? [L.mod[0] + 4, L.roof - 196] : [L.mod[0] + 4, L.roof - 284];
      let jb;
      if (r.ac) {
        // The inverter output circuit starts at the inverter: its symbol, the AC leads off its foot.
        const inv = sym.inverter(E, { x: (L.mod[0] + L.mod[1]) / 2, y: L.roof - (tall ? 70 : 96), s: tall ? 1 : 1.3 });
        jb = [inv.b[0], inv.b[1] - 9];
      } else {
        E.append(svg("line", { x1: m0[0] + 14, y1: L.roof, x2: m0[0] + 14, y2: m0[1] - 3, style: { stroke: "var(--alum)", "stroke-width": 5 } }));
        E.append(svg("line", { x1: m1[0] - 14, y1: L.roof, x2: m1[0] - 14, y2: m1[1] + 9, style: { stroke: "var(--alum)", "stroke-width": 5 } }));
        E.append(svg("line", { x1: m0[0], y1: m0[1], x2: m1[0], y2: m1[1], "data-keep-clear": "the module",
          style: { stroke: "var(--night-2)", "stroke-width": 9, "stroke-linecap": "butt" } }));
        E.append(svg("line", { x1: m0[0], y1: m0[1] - 3.5, x2: m1[0], y2: m1[1] - 3.5, style: { stroke: "var(--blue)", "stroke-width": 2 } }));
        jb = [m0[0] + (m1[0] - m0[0]) * 0.62, m0[1] + (m1[1] - m0[1]) * 0.62 + 7];
        E.append(svg("rect", { x: jb[0] - 7, y: jb[1], width: 14, height: 9, style: { fill: "var(--ink-2)" } }));
        E.append(svg("circle", { cx: sun[0], cy: sun[1], r: tall ? 13 : 17, "data-keep-clear": "the sun", style: { fill: "var(--amber)", stroke: "var(--ink)", "stroke-width": 1.2 } }));
        for (let k = 0; k < 3; k++) {
          const t = 0.25 + k * 0.28;
          const to = [m0[0] + (m1[0] - m0[0]) * t, m0[1] + (m1[1] - m0[1]) * t - 8];
          E.append(svg("line", { x1: sun[0] + 12, y1: sun[1] + 12, x2: to[0], y2: to[1], style: { stroke: "var(--hold)", "stroke-width": 1.2, "stroke-dasharray": "5 4" } }));
        }
      }
      // The leads: off the junction box, down into the pipe, through it, into the combiner.
      const box = { x: L.box[0] + 22, w: zw(L.box) - (tall ? 26 : 34), h: tall ? 150 : 180 };
      box.y = L.roof - 8 - box.h;
      const leadY = Math.min(cy, box.y + box.h - 24);
      const run = [[jb[0], jb[1] + 9], [jb[0], cy], [box.x, cy]];
      // DC: + and − in their common colours. AC: plain ink, the tool names no system for the colours.
      const lead = r.ac ? { sys: "plain", wires: ["a", "b"], gap: L.wire.gap, width: L.wire.width } : { sys: "dc", wires: ["pos", "neg"], gap: L.wire.gap, width: L.wire.width };
      const leadColour = (w) => (r.ac ? "var(--ink)" : `var(--dc-${w})`);
      conductors(E, run, lead);
      raceway.elevation(E, { points: [[p0, cy], [box.x, cy]], d: L.pipe, every: tall ? 0 : 150 }).node.setAttribute("data-keep-clear", "the pipe");
      // The combiner on the roof: lugs where the string lands, the fuse on the + lead.
      E.append(svg("rect", { x: box.x, y: box.y, width: box.w, height: box.h, class: "eq-body" }));
      E.append(svg("rect", { x: box.x + 10, y: box.y + box.h, width: 10, height: L.roof - box.y - box.h, style: { fill: "var(--alum)" } }));
      E.append(svg("rect", { x: box.x + box.w - 20, y: box.y + box.h, width: 10, height: L.roof - box.y - box.h, style: { fill: "var(--alum)" } }));
      const lugX = box.x + 18;
      const inY = box.y + box.h - 20;
      if (cy !== inY) conductors(E, [[box.x, cy], [box.x + 6, cy], [box.x + 6, inY], [lugX, inY]], lead);
      else conductors(E, [[box.x, cy], [lugX, cy]], lead);
      const fuseX = box.x + box.w * (tall ? 0.6 : 0.56);
      const outX = box.x + box.w + 18;
      // The + lead through its fuse, or straight through when the tool finds none is needed.
      const posRuns = r.fused ? [[lugX + 10, fuseX - 14], [fuseX + 14, outX]] : [[lugX + 10, outX]];
      for (const [x1, x2] of posRuns) E.append(svg("polyline", { points: `${x1},${inY - L.wire.gap / 2} ${x2},${inY - L.wire.gap / 2}`, class: "wire w-pos", style: { stroke: leadColour("pos"), "stroke-width": L.wire.width, fill: "none" } }));
      E.append(svg("polyline", { points: `${lugX + 10},${inY + L.wire.gap / 2} ${outX},${inY + L.wire.gap / 2}`, class: "wire w-neg", style: { stroke: leadColour("neg"), "stroke-width": L.wire.width, fill: "none" } }));
      E.append(svg("rect", { x: lugX - 6, y: inY - 8, width: 16, height: 16, style: { fill: "var(--alum)", stroke: "var(--ink)", "stroke-width": 1.2 } }));
      if (r.fused) E.append(svg("rect", { x: fuseX - 14, y: inY - 8, width: 28, height: 12, class: "sym-body", style: devBad ? { stroke: "var(--fail)" } : {} }));
      E.append(svg("path", { d: `M${outX - 8},${inY - 7} l8,7 l-8,7`, style: { stroke: "var(--ink)", "stroke-width": 1.6, fill: "none" } }));

      if (!thumb) {
        const W = g.words;
        // At the module, the label figure (wide only; on a phone the list below says it).
        if (!tall && r.ac) {
          halo(say(W, `Inverter ${r.maxSub}`, { x: sun[0] + 26, y: sun[1] - 4, size: F.val, cls: "t-val", max: L.mod[1] - sun[0] - 40 }));
          halo(say(W, "rated output, data sheet", { x: sun[0] + 26, y: sun[1] + 12, size: F.note, cls: "t-note", max: L.mod[1] - sun[0] - 40 }));
        } else if (!tall) {
          halo(say(W, `Isc ${num(isc, { digits: 2 })} A`, { x: sun[0] + 26, y: sun[1] - 4, size: F.val, cls: "t-val" }));
          halo(say(W, "on the module label", { x: sun[0] + 26, y: sun[1] + 12, size: F.note, cls: "t-note", max: L.mod[1] - sun[0] - 40 }));
        }
        // On the roof: the height, the layer, the temperature, the factors.
        const dimX = p0 + 22;
        if (h > 0) dimension(E, { x1: dimX, y1: L.roof, x2: dimX, y2: bottom, text: "", size: F.note });
        // The height beside its dimension: under the pipe once there is room, above it until then.
        const hY = L.roof - bottom > 30 ? (L.roof + bottom) / 2 + 4 : bottom - L.pipe - 8;
        const hNode = halo(say(W, `${num(h, { digits: 2 })} in above ${tall ? "roof" : "the roof"}`, { x: dimX + 8, y: hY, size: F.note, cls: "t-val" }));
        const hSpan = [dimX + 4, dimX + 12 + wide(hNode, F.note)];
        const ruleY = tall ? L.roof - 6 * L.px - L.pipe - 88 : L.roof - 6 * L.px - L.pipe - 64;
        let tempRight = 0;
        if (tall) {
          // On a phone the rule and the sum are in the list below; here only their figures.
          if (r.roofRule) {
            halo(say(W, `Roof sun ${r.roofResult}`, { x: p0 + 4 + KR + KGAP, y: ruleY, size: F.note, cls: "t-val" }));
            key(g.keys, 4, p0 + 4 + KR, ruleY - 5);
          }
          halo(say(W, `${r.tempWords} at the wire`, { x: p0 + 4 + KR + KGAP, y: ruleY + 24, size: F.note, cls: "t-val" }));
          key(g.keys, 5, p0 + 4 + KR, ruleY + 19);
        } else {
          if (r.roofRule) {
            halo(say(W, r.roofRule, { x: p0 + 2, y: ruleY, size: F.note, cls: "t-note", max: zw(L.run) - 12 }));
            key(g.keys, 4, p0 - 5 - KR, ruleY - 4);
          }
          const tn = halo(say(W, `${r.tempSub} = ${r.tempWords} at the wire`, { x: p0 + 2, y: ruleY + 22, size: F.val, cls: "t-val", max: zw(L.run) - 12 }));
          tempRight = p0 + 2 + wide(tn, Number(tn.getAttribute("font-size")) || F.val);
          key(g.keys, 5, p0 - 5 - KR, ruleY + 17);
        }
        // The pipe cut across: every current-carrying wire in it, + and − pairs in their common colours.
        const n = Math.max(1, Number(i.ccc) || 1);
        const xs = tall ? [L.run[1] - 26, ruleY + 62] : [L.run[0] + zw(L.run) * 0.8, ruleY + 26];
        const R = tall ? 21 : 33;
        const sec = raceway.section(E, { x: xs[0], y: xs[1], r: R, wall: 3 });
        sec.node.setAttribute("data-keep-clear", "the pipe cut across");
        const rings = n <= 1 ? [1] : n <= 7 ? [n] : n <= 13 ? [n - 6, 6] : [n - 12, 8, 4].filter((q) => q > 0);
        const wr = (sec.inner) / (n <= 4 ? 2.6 : n <= 7 ? 3.4 : n <= 13 ? 4.6 : 6);
        let idx = 0;
        rings.forEach((count, ring) => {
          const rr = n <= 1 ? 0 : (sec.inner - wr - 1) * (1 - ring * 0.42);
          for (let k = 0; k < count; k++) {
            const ang = -Math.PI / 2 + (k * 2 * Math.PI) / count + ring * 0.3;
            E.append(svg("circle", { cx: xs[0] + rr * Math.cos(ang), cy: xs[1] + rr * Math.sin(ang), r: wr,
              style: { fill: r.ac ? "var(--ink-2)" : idx % 2 ? "var(--dc-neg)" : "var(--dc-pos)", stroke: "var(--ink)", "stroke-width": 0.6 } }));
            idx += 1;
          }
        });
        // The leader from the cut to the pipe; it stops short of the height's words when they sit in its way.
        const lx2 = xs[0] - (tall ? 10 : 26);
        let ly2 = cy - L.pipe / 2 - 1, lx2s = lx2;
        if (lx2 > hSpan[0] - 6 && lx2 < hSpan[1] + 6 && hY - F.note - 3 < ly2) {
          const stop = hY - F.note - 3, f = (stop - (xs[1] + R)) / (ly2 - (xs[1] + R));
          lx2s = xs[0] + (lx2 - xs[0]) * f; ly2 = stop;
        }
        E.append(svg("line", { x1: xs[0], y1: xs[1] + R, x2: lx2s, y2: ly2, style: { stroke: "var(--ink-2)", "stroke-width": 1, "stroke-dasharray": "3 3" } }));
        const bx = tall ? xs[0] - R - 8 : xs[0] + R + 10;
        const anchor = tall ? "end" : "start";
        const b1 = halo(say(W, r.bundSub, { x: bx, y: xs[1] - 2, size: F.val, anchor, cls: "t-val" }));
        const b2 = halo(say(W, "in this pipe", { x: bx, y: xs[1] + (tall ? 18 : 15), size: F.note, anchor, cls: "t-note" }));
        // Wide: to the right of the pipe, unless that runs into the combiner's line; then under it, right of
        // the leader, where the roof leaves room.
        const bw2 = Math.max(wide(b1, F.val), wide(b2, F.note));
        if (!tall && bx + bw2 > L.box[0] - 6) {
          const roomUnder = cy - L.pipe / 2 - 4 > xs[1] + R + 34 + F.note * 0.3;
          if (roomUnder) {
            b1.setAttribute("x", xs[0] + 8); b1.setAttribute("y", xs[1] + R + 18);
            b2.setAttribute("x", xs[0] + 8); b2.setAttribute("y", xs[1] + R + 34);
          } else {
            // Left of the cut; a row lower when the temperature's sum reaches across to it.
            const low = tempRight > xs[0] - R - 10 - bw2 - 8 ? 16 : 0;
            for (const n of [b1, b2]) { n.setAttribute("x", xs[0] - R - 10); n.setAttribute("text-anchor", "end"); }
            b1.setAttribute("y", xs[1] - 2 + low); b2.setAttribute("y", xs[1] + 15 + low - (low ? 2 : 0));
          }
        }
        // At the box: the lugs, the fuse.
        const lx = box.x + 18;   // clear of the leads that drop in at its left side
        say(W, r.ac ? "Tie-in" : "Combiner", { x: lx, y: box.y + 20, size: F.name, cls: "t-name", max: box.w - 24 });
        let rowY;
        if (tall) {
          say(W, `${r.lugCol} lugs`, { x: lx, y: box.y + 42, size: F.note, cls: "t-val" });
          if (r.fused) say(W, `${r.devMin} A ${r.ac ? "device" : "fuse"}`, { x: lx, y: box.y + 62, size: F.note, cls: "t-val", max: box.w - 24 });
          else say(W, "No fuse", { x: lx, y: box.y + 62, size: F.note, cls: "t-val", max: box.w - 24 });
          rowY = box.y + 84;
        } else {
          say(W, `${r.lugCol} lugs`, { x: lx, y: box.y + 42, size: F.val, cls: "t-val", max: box.w - 24 });
          const [d1, d2] = r.fused ? r.device.split(", ") : ["No string fuse needed", r.device.split("; ")[1] || ""];
          say(W, r.fused ? `${r.ac ? "Device" : "Fuse"} ${d1}${d2 ? "," : ""}` : d1, { x: lx, y: box.y + 64, size: F.note, cls: "t-val", max: box.w - 24 });
          if (d2) say(W, d2, { x: lx, y: box.y + 82, size: F.note, cls: "t-val", max: box.w - 24 });
          if (c.cDev) stateMark(W, c.cDev.state, { x: lx, y: box.y + (d2 ? 102 : 84), size: 14 });
          rowY = box.y + (d2 ? 124 : 106);
        }
        // The tool's other checks here, each with its state: the device you have, the string fuse.
        // Short names here; the answer and, on a phone, the list below give the tool's full ones.
        const short = (name) => {
          const n = String(name);
          let m = n.match(/^The ([\d.]+) A device you have/);
          if (m) return tall ? `${m[1]} A device` : `Your ${m[1]} A device`;
          m = n.match(/^The ([\d.]+) A fuse against the module/);
          if (m) return tall ? `${m[1]} A vs module` : `${m[1]} A fuse vs module`;
          return n.split(":")[0];
        };
        const sx = tall ? box.x + 11 : lx + 6, tx = tall ? box.x + 21 : lx + 18;
        // As many as fit above the lugs; the answer names every one.
        if (!tall) r.extra.filter((k, j) => rowY + j * 19 + 5 < inY - 10).forEach((k, j) => {
          const y = rowY + j * 19;
          stateShape(g.keys, k.state, { x: sx, y: y - 5, size: 13 });
          say(W, short(k.name), { x: tx, y, size: F.note, cls: "t-val", max: box.x + box.w - tx - 4 });
        });
        if (r.smallest) {
          halo(say(W, `Smallest wire that works: ${r.smallest}`, { x: tall ? L.axis : (L.mod[0] + L.box[1]) / 2, y: L.title + 20, size: F.val,
            anchor: tall ? "start" : "middle", cls: "t-val" }), "fill: var(--fail)");
        }
        if (tall) legend(g, r, c);
      } else {
        // The home page's still: the wire and the fuse, big.
        label(g.words, r.fused ? `${sizeOf(r)}, ${r.devMin} A fuse` : `${sizeOf(r)}, no fuse needed`, { x: L.run[0] + 20, y: L.a1 + 44, size: 64, cls: "t-big" });
      }

      function legend(parts, rr, cc) {
        // Phone only: what each circled number is, in the calculator's order, with its figures. The tool's
        // other checks ride on the row they belong to: the device you have on 3, the string fuse on 8.
        const worstOf = (list) => { const k = list.filter(Boolean); return k.length ? { state: worst(k.map((q) => q.state)) } : null; };
        const fuseChecks = rr.extra.filter((k) => /^The [\d.]+ A (device you have|fuse against)/.test(k.name));
        const yours = fuseChecks.length ? (String(fuseChecks[0].name).match(/^The ([\d.]+) A/) || [])[1] : null;
        const stringCheck = rr.extra.find((k) => /^String fuse/.test(k.name)) || null;
        const sm = stringCheck && String(stringCheck.name).match(/at least ([\d.]+) A and no more than the module's ([\d.]+) A/);
        const stringRow = sm ? `String fuse at least ${sm[1]} A, module ${sm[2]} A` : `String fuse: ${rr.fuseNeed || "not worked"}`;
        const shortDevice = String(rr.device).replace(/ minimum/g, " min").replace(/ largest on this wire/g, " max")
          .replace(/^not needed; if one is used, /, yours && !rr.fused ? "not needed; " : "not needed; if used, ");
        const rows = [
          [1, `Max circuit current ${rr.imaxWords}: ${rr.maxSub.replace(/ x /g, " × ")}`],
          [2, `At the lugs ${rr.needWords}: ${rr.imaxWords} × 1.25`],
          [3, yours && !rr.fused ? `Fuse ${shortDevice.replace(/^not needed; /, `not needed; yours ${yours} A, `)}`
            : `${rr.ac ? "Device" : "Fuse"} ${shortDevice}${yours ? `; yours ${yours} A` : ""}`, worstOf([cc.cDev, ...fuseChecks])],
          [4, rr.roofRule ? `Roof sun: ${rr.roofResult}` : "Roof sun: not worked"],
          [5, `${rr.tempSub} = ${rr.tempWords} at the wire`],
          [6, `× ${rr.corr} for ${rr.tempWords}`],
          [7, `× ${rr.bund} for ${rr.bundSub} in the pipe`],
          ...(rr.ac ? [] : [[8, stringRow, stringCheck]]),
          [9, `${sizeOf(rr)} at the ${rr.lugCol} lugs: ${rr.lugAmp} A for ${rr.needWords}`, cc.cLugs],
          [10, `${rr.base} A × ${rr.corr} × ${rr.bund} = ${rr.derated} A for ${rr.imaxWords}`, cc.cRun],
        ];
        rows.forEach(([nk, text, chk], k) => {
          const y = L.legend + k * L.row;
          key(parts.keys, nk, 6 + KR, y - 4);
          label(parts.words, text, { x: 6 + KR + KGAP, y, size: F.note, cls: chk ? "t-val" : "t-note", max: L.w - 60 });
          if (chk) stateShape(parts.keys, chk.state, { x: L.w - 16, y: y - 4, size: 13 });
        });

      }

      // The grid lines break behind the words and circled numbers on the chart, as a drafter leaves them.
      if (!thumb && gridLines.length) {
        const boxes = [];
        for (const t of live.querySelectorAll("text")) {
          const size = Number(t.getAttribute("font-size")) || F.val;
          const y = Number(t.getAttribute("y")), x = Number(t.getAttribute("x"));
          const w = wide(t, size), an = t.getAttribute("text-anchor") || "start";
          const l = an === "end" ? x - w : an === "middle" ? x - w / 2 : x;
          boxes.push([l - 3, l + w + 3, y - size * 0.9 - 1, y + size * 0.32 + 1]);
        }
        for (const k of live.querySelectorAll(".pc-key circle")) {
          const cx = Number(k.getAttribute("cx")), cy = Number(k.getAttribute("cy")), kr = Number(k.getAttribute("r"));
          boxes.push([cx - kr - 2, cx + kr + 2, cy - kr - 1, cy + kr + 1]);
        }
        for (const { y, node } of gridLines) {
          const cuts = boxes.filter((b) => b[2] < y && b[3] > y).map((b) => [b[0], b[1]]).sort((p, q) => p[0] - q[0]);
          if (!cuts.length) continue;
          let x = L.axis;
          const segs = [];
          for (const [a, b] of cuts) { if (a > x) segs.push([x, a]); x = Math.max(x, b); }
          if (x < L.w - 22) segs.push([x, L.w - 22]);
          for (const [a, b] of segs) node.before(svg("line", { x1: a, y1: y, x2: b, y2: y, style: { stroke: "var(--grid)", "stroke-width": 1 } }));
          node.remove();
        }
      }

      root.setAttribute("data-state", r.state);
    };
  },
};

// ---------- the home page's thumbnail ----------
// One bold subject and the card's figure, on the kit's shared frame (kit/thumb.js), with no other words.
import * as T from "../kit/thumb.js";

function thumbPicture(root, headline) {
  const t = T.frame(root), d = T.draw(t.art);
  // The string on its roof rack, its PV wire down to the fuse that protects it.
  d("path", { d: "M18 194 L200 120 L200 194 Z", style: { fill: "#d5dee9" } });
  for (let k = 0; k < 3; k++) {
    const x = 34 + k * 56;
    d("path", { d: `M${x} ${178 - k * 23} L${x + 50} ${158 - k * 23} L${x + 50} ${118 - k * 23} L${x} ${138 - k * 23} Z`, style: T.ink(2.5, "#163a73") });
  }
  d("path", { d: "M200 128 L250 128 L250 106 L300 106", style: { fill: "none", stroke: "var(--dc-pos)", "stroke-width": 7, "stroke-linejoin": "round" } });
  d("path", { d: "M200 144 L262 144 L262 150 L300 150", style: { fill: "none", stroke: "var(--dc-neg)", "stroke-width": 7, "stroke-linejoin": "round" } });
  // The fuse in its holder.
  d("rect", { x: 296, y: 60, width: 160, height: 120, rx: 6, style: T.ink(3, "#e3eaf3") });
  d("rect", { x: 312, y: 88, width: 128, height: 40, rx: 20, style: T.ink(3, "#f3ead8") });
  for (const x of [312, 412]) d("rect", { x, y: 84, width: 28, height: 48, rx: 4, style: T.ink(3, "#b6c2d0") });
  return (f) => t.figure(`${T.numberIn(T.pick(f.result, ["answer", "overcurrent device"]))} A`, headline(f).state);
}
