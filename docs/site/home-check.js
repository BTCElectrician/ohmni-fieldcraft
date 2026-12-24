// A drafting check for the home page drawing, run in the browser on a drawn page:
//   const { checkDrawing } = await import("./home-check.js"); checkDrawing();
// No word may touch a line, a bus, a symbol, a leader, a tag or another word. Words are SVG text boxes
// (the full em box, so ascenders and descenders count) and the visible part of each tag. Lines are
// every drawn shape, sampled along its outline with its stroke width, and filled shapes are tested
// inside. Soft fills marked .area (sky, earth, room light) are not lines and are left out.
// Leaders are drafted too: one may not cross a symbol, a bus, a conductor run or another leader, except
// the one thing it points at (what its anchor dot sits on) and what its own tag covers.
// Returns a list of collisions in screen pixels; an empty list passes.

const STEP = 1.5; // user units between outline samples

function screenBox(el) {
  const b = el.getBBox(), m = el.getScreenCTM();
  const pts = [[b.x, b.y], [b.x + b.width, b.y], [b.x, b.y + b.height], [b.x + b.width, b.y + b.height]]
    .map(([x, y]) => new DOMPoint(x, y).matrixTransform(m));
  const xs = pts.map((p) => p.x), ys = pts.map((p) => p.y);
  return { l: Math.min(...xs), t: Math.min(...ys), r: Math.max(...xs), b: Math.max(...ys) };
}

const hit = (a, b, pad = 0) => a.l < b.r + pad && b.l < a.r + pad && a.t < b.b + pad && b.t < a.b + pad;
const name = (el) => (el.textContent || "").trim().replace(/\s+/g, " ").slice(0, 40) || el.tagName;

export function checkDrawing(root = document.getElementById("hm-riser")) {
  const svg = root.querySelector(".hm-svg");
  const scale = svg.getScreenCTM().a;
  const words = [];
  for (const t of svg.querySelectorAll("text")) {
    if (!t.getComputedTextLength()) continue;
    words.push({ kind: "word", name: name(t), box: screenBox(t), own: t.closest(".eq, .life, .own") });
  }
  for (const tag of root.querySelectorAll(".hm-tag")) {
    if (tag.offsetParent === null) continue;
    const r = tag.querySelector("span").getBoundingClientRect();
    words.push({ kind: "tag", name: `tag ${tag.dataset.card}`, card: tag.dataset.card, box: { l: r.left, t: r.top, r: r.right, b: r.bottom } });
  }
  const frame = svg.getBoundingClientRect();
  const problems = [];
  for (const w of words) {
    if (w.box.l < frame.left || w.box.r > frame.right || w.box.t < frame.top || w.box.b > frame.bottom) problems.push(`${w.name} runs off the drawing`);
  }
  for (let i = 0; i < words.length; i += 1) {
    for (let j = i + 1; j < words.length; j += 1) {
      if (hit(words[i].box, words[j].box)) problems.push(`${words[i].name} touches ${words[j].name}`);
    }
  }
  // Shapes: outline samples with half the stroke width, and fills tested inside each word box.
  const shapes = [...svg.querySelectorAll("path, line, rect, circle, ellipse, polygon, polyline")]
    .filter((el) => !el.closest(".area, defs, clipPath, pattern, mask") && !el.classList.contains("area"));
  const seen = new Set();
  for (const el of shapes) {
    const style = getComputedStyle(el);
    if (style.visibility === "hidden" || style.display === "none") continue;
    const m = el.getScreenCTM();
    const stroked = style.stroke !== "none" && parseFloat(style.strokeWidth) > 0;
    const filled = style.fill !== "none" && !/rgba\(.*,\s*0\)$/.test(style.fill);
    const half = stroked ? (parseFloat(style.strokeWidth) / 2) * scale : 0.5;
    const len = el.getTotalLength();
    const pts = [];
    for (let s = 0; s <= len; s += STEP) pts.push(el.getPointAtLength(s).matrixTransform(m));
    const lead = el.classList.contains("leader") || el.classList.contains("leader-dot") ? el.dataset.card : null;
    const inv = filled ? m.inverse() : null;
    for (const w of words) {
      if (w.own && w.own.contains(el)) continue; // a word inside its own symbol
      if (w.card && lead === w.card) continue; // a tag and its own leader
      const key = `${w.name}|${el.getAttribute("class") || el.tagName}|${el.dataset.card || ""}`;
      if (seen.has(key)) continue;
      const b = w.box;
      let touched = pts.some((p) => p.x > b.l - half && p.x < b.r + half && p.y > b.t - half && p.y < b.b + half);
      if (!touched && filled && el.isPointInFill) {
        for (let gx = 0; gx <= 4 && !touched; gx += 1) {
          for (let gy = 0; gy <= 2 && !touched; gy += 1) {
            const p = new DOMPoint(b.l + ((b.r - b.l) * gx) / 4, b.t + ((b.b - b.t) * gy) / 2).matrixTransform(inv);
            touched = el.isPointInFill(p);
          }
        }
      }
      if (touched) {
        seen.add(key);
        const what = lead ? `leader ${lead}` : `${el.tagName}.${(el.getAttribute("class") || "").split(" ")[0] || "shape"}`;
        problems.push(`${w.name} touches ${what}${el.closest("[data-k]") ? ` (${el.closest("[data-k]").dataset.k})` : ""}`);
      }
    }
  }
  problems.push(...checkLeaders(root, svg, scale));
  // Tag hit areas must not overlap each other, so a tap is never ambiguous.
  const hits = [...root.querySelectorAll(".hm-tag")].filter((t) => t.offsetParent !== null).map((t) => ({ card: t.dataset.card, r: t.getBoundingClientRect() }));
  for (let i = 0; i < hits.length; i += 1) {
    if (hits[i].r.width < 44 || hits[i].r.height < 44) problems.push(`tag ${hits[i].card} is smaller than 44 px`);
    for (let j = i + 1; j < hits.length; j += 1) {
      const a = hits[i].r, b = hits[j].r;
      if (a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom) problems.push(`tag ${hits[i].card} target overlaps tag ${hits[j].card}`);
    }
  }
  return { width: innerWidth, layout: root.dataset.layout, words: words.length, shapes: shapes.length, problems };
}

// Each leader, sampled from its anchor dot to its tag, against every symbol group, bus and run casing.
function checkLeaders(root, svg, scale) {
  const problems = [];
  const targets = [];
  const sample = (el) => {
    const style = getComputedStyle(el), m = el.getScreenCTM();
    const half = style.stroke !== "none" ? (parseFloat(style.strokeWidth) / 2) * scale : 0;
    const filled = style.fill !== "none" && !/rgba\(.*,\s*0\)$/.test(style.fill);
    const len = el.getTotalLength(), pts = [];
    for (let s = 0; s <= len; s += STEP) pts.push(el.getPointAtLength(s).matrixTransform(m));
    return { el, half, filled, inv: filled ? m.inverse() : null, pts };
  };
  const add = (what, els) => {
    const shapes = els.map(sample).filter((s) => s.pts.length);
    if (!shapes.length) return;
    const all = shapes.flatMap((s) => s.pts.map((p) => ({ p, half: s.half })));
    const box = { l: Math.min(...all.map((a) => a.p.x - a.half)), r: Math.max(...all.map((a) => a.p.x + a.half)),
      t: Math.min(...all.map((a) => a.p.y - a.half)), b: Math.max(...all.map((a) => a.p.y + a.half)) };
    targets.push({ what, shapes, box });
  };
  const shapeSel = "path, line, rect, circle, ellipse, polygon, polyline";
  for (const g of svg.querySelectorAll(".l-eq > .eq")) add(`symbol (${g.dataset.k})`, [...g.querySelectorAll(shapeSel)].filter((el) => !el.closest(".area")));
  for (const b of svg.querySelectorAll(".bus")) add(`bus (${b.dataset.k})`, [b]);
  for (const c of svg.querySelectorAll(".run > .case")) add(`run (${c.parentNode.dataset.k})`, [c]);
  const near = (t, q, pad) => {
    if (q.x < t.box.l - pad || q.x > t.box.r + pad || q.y < t.box.t - pad || q.y > t.box.b + pad) return false;
    for (const s of t.shapes) {
      const reach = s.half + pad;
      if (s.pts.some((p) => Math.hypot(p.x - q.x, p.y - q.y) < reach)) return true;
      if (s.filled && s.el.isPointInFill && s.el.isPointInFill(new DOMPoint(q.x, q.y).matrixTransform(s.inv))) return true;
    }
    return false;
  };
  const leaders = [...svg.querySelectorAll("line.leader")];
  const tagBox = (card) => {
    const tag = root.querySelector(`.hm-tag[data-card="${CSS.escape(card)}"] span`);
    return tag && tag.offsetParent !== null ? tag.getBoundingClientRect() : null;
  };
  for (const ld of leaders) {
    const card = ld.dataset.card, m = ld.getScreenCTM();
    const [x1, y1, x2, y2] = ["x1", "y1", "x2", "y2"].map((a) => parseFloat(ld.getAttribute(a)));
    const a = new DOMPoint(x1, y1).matrixTransform(m);
    const lh = (parseFloat(getComputedStyle(ld).strokeWidth) / 2) * scale;
    const tb = tagBox(card);
    const len = Math.hypot(x2 - x1, y2 - y1), pts = [];
    for (let s = 0; s <= len; s += STEP / 2) {
      const q = new DOMPoint(x1 + ((x2 - x1) * s) / len, y1 + ((y2 - y1) * s) / len).matrixTransform(m);
      if (tb && q.x >= tb.left && q.x <= tb.right && q.y >= tb.top && q.y <= tb.bottom) continue; // under its own tag
      pts.push(q);
    }
    for (const t of targets) {
      if (near(t, a, 3 * scale + lh)) continue; // what the leader points at
      if (pts.some((q) => near(t, q, lh + (STEP * scale) / 2))) problems.push(`leader ${card} crosses ${t.what}`);
    }
  }
  // Leaders do not cross one another.
  const seg = (ld) => ["x1", "y1", "x2", "y2"].map((k) => parseFloat(ld.getAttribute(k)));
  const cross = ([ax, ay, bx, by], [cx, cy, dx, dy]) => {
    const d = (bx - ax) * (dy - cy) - (by - ay) * (dx - cx);
    if (!d) return false;
    const u = ((cx - ax) * (dy - cy) - (cy - ay) * (dx - cx)) / d, v = ((cx - ax) * (by - ay) - (cy - ay) * (bx - ax)) / d;
    return u > 0.01 && u < 0.99 && v > 0.01 && v < 0.99;
  };
  for (let i = 0; i < leaders.length; i += 1) {
    for (let j = i + 1; j < leaders.length; j += 1) {
      if (cross(seg(leaders[i]), seg(leaders[j]))) problems.push(`leader ${leaders[i].dataset.card} crosses leader ${leaders[j].dataset.card}`);
    }
  }
  return problems;
}
