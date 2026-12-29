// The building at dusk, cut open, with every piece named. Tap one to see what it is, what room it's in and what feeds it,
// or follow the power to it from the street, one stop at a time. cutaway.js draws it; this file says what's in it and
// runs the screen. Pictures and words only: nothing here works out a number, and nothing moves until someone taps.
//
// A piece's `k` is the run that feeds it, named from the utility down, so svc/t1/dp/ef is fed by svc/t1/dp. The path
// to a piece is every run its name starts with.

import { PLACES } from "../home.js";
import { el } from "./el.js";
import { SHEET, paint } from "./cutaway.js";
import { svg, reducedMotion } from "../kit/stage.js";

// ---------- what's in the building ----------

export const ROOMS = {
  yard: { name: "Outside", at: "Outside, by the building", box: [0, 440, 168, 310] },
  main: { name: "Main electrical room", at: "Main electrical room, ground floor", box: [170, 434, 260, 230] },
  mech: { name: "Mechanical room", at: "Mechanical room, ground floor", box: [430, 434, 232, 230] },
  lobby: { name: "Lobby", at: "Lobby, ground floor", box: [662, 434, 244, 230] },
  electric: { name: "Electrical room", at: "Electrical room, upstairs", box: [170, 230, 490, 204] },
  office: { name: "Offices", at: "Offices, upstairs", box: [660, 230, 246, 204] },
  roof: { name: "Roof", at: "On the roof", box: [130, 100, 776, 130] },
  parking: { name: "Parking lot", at: "Outside, in the parking lot", box: [880, 540, 212, 150] },
  depot: { name: "Fleet depot", at: "Fleet depot, next door", box: [880, 460, 480, 226] },
};

export const PIECES = {
  utility: { k: "", room: "yard", name: "Utility transformer",
    say: "The power company's transformer. The two circles are its two windings. It brings their voltage down to 480 for this building." },
  board: { k: "svc", room: "main", name: "Main switchboard", print: "MSB", cards: ["10", "03"],
    say: "All the building's power comes in here, through the meter and the main breaker, to the gold bar. Each small arc on the bar is a breaker, and each breaker feeds one run." },
  transformer: { k: "svc/t1", room: "electric", name: "Transformer", print: "T1", cards: ["01"],
    say: "It turns 480 volts into 208. The wires change color with the voltage: brown, orange and yellow for 480, then black, red and blue for 208. Those colors are common, but they aren't a code rule." },
  panel: { k: "svc/t1/dp", room: "electric", name: "Panel DP-1", print: "DP-1", cards: ["Solar 3", "Battery 1"],
    say: "It splits the power up. The gold bar is live end to end, and each breaker on it feeds one run: one goes to the fan, another to the lighting panel." },
  starter: { k: "svc/t1/dp/ef", room: "electric", name: "Starter",
    say: "It turns the fan on and off. The overload inside it trips if the motor pulls too much for too long." },
  fan: { k: "svc/t1/dp/ef/motor", room: "roof", name: "Exhaust fan", print: "EF-1", cards: ["07"],
    say: "The circle with an M is its motor. It turns the wheel that pulls hot air out through the roof." },
  rooftop: { k: "svc/t1/dp/rtu", room: "roof", name: "Rooftop unit", print: "RTU-1",
    say: "It heats and cools the building. Its power comes up through the roof under it." },
  lighting: { k: "svc/t1/dp/la", room: "office", name: "Lighting panel", print: "LA", cards: ["09"],
    say: "A smaller panel, just for the lights. Its breakers feed them." },
  lights: { k: "svc/t1/dp/la/lights", room: "office", name: "Lights",
    say: "This is the end of the run. The lights are on, up here and down in the lobby." },
  modules: { k: "svc/t1/dp/pv/dc", room: "roof", name: "Solar modules", cards: ["Solar 1", "Solar 2"], from: null, to: ["inverter"],
    say: "They make power from the sun, so this run goes the other way: down from the roof to Panel DP-1." },
  inverter: { k: "svc/t1/dp/pv", room: "roof", name: "Solar inverter", print: "INV-1", from: "modules", to: ["panel"],
    say: "It turns the modules' DC into AC and sends it down to Panel DP-1." },
  storage: { k: "svc/t1/dp/ess", room: "electric", name: "Battery inverter", print: "INV-2",
    say: "It charges the battery from Panel DP-1, and turns battery power back into AC." },
  battery: { k: "svc/t1/dp/ess/bat", room: "electric", name: "Battery",
    say: "It holds power for when the utility's goes out." },
  critical: { k: "svc/t1/dp/ess/cp", room: "electric", name: "Critical loads panel", print: "CP", cards: ["Battery 2"],
    say: "The panel with only the circuits the battery keeps on." },
  motors: { k: "svc/mcc", room: "mech", name: "Motor control center", print: "MCC-1", cards: ["04", "06"],
    say: "A tall steel cabinet full of motor starters. Prints call it an MCC. Its pipe turns the corner beside the depot's, so the two bends have to match." },
  pump: { k: "svc/mcc/p1", room: "mech", name: "Pump", print: "P-1", cards: ["05"],
    say: "The circle with an M is its motor. Its starter is inside the motor control center." },
  air: { k: "svc/mcc/ahu", room: "mech", name: "Air handler", print: "AHU-1", cards: ["08"],
    say: "It blows air through the ducts. This room is hot, and the wire that feeds it has to stand up to that." },
  depot: { k: "svc/db", room: "depot", name: "Depot switchboard", print: "DB-1", cards: ["02", "EV 3"],
    say: "The main board for the chargers. Its feeder crosses the main building, then goes underground." },
  fast: { k: "svc/db/dc", room: "depot", name: "Fast chargers",
    say: "The big kind that feeds a vehicle DC." },
  stepdown: { k: "svc/db/tev", room: "depot", name: "Depot transformer", print: "T-EV",
    say: "It turns 480 volts into 208 for the smaller chargers." },
  chargers: { k: "svc/db/tev/evp", room: "parking", name: "Charger panel", print: "EVP", cards: ["EV 1"],
    say: "The panel for the smaller chargers. Each charger gets its own breaker." },
  charger: { k: "svc/db/tev/evp/ev", room: "parking", name: "Level 2 chargers", cards: ["EV 2"],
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
const lit = (id, part) => { const { k } = part.dataset; return solar(id) ? SUN.includes(k) || (k === "svc/t1/dp" && part.matches(".bus")) : !k || onPath(k, [PIECES[id].k]); };
const onWay = (id) => (solar(id) ? ["modules", "inverter", "panel"] : route(id));

// ---------- the screen ----------

// The box around two boxes, each [x, y, width, height].
function around(a, b) {
  const x = Math.min(a[0], b[0]), y = Math.min(a[1], b[1]);
  return [x, y, Math.max(a[0] + a[2], b[0] + b[2]) - x, Math.max(a[1] + a[3], b[1] + b[3]) - y];
}

const TOURS = [["fan", "Follow the power to the fan"], ["lights", "Follow it to the lights"]];
const PATHS = { fan: "two transformers, the main switchboard, a panel and a starter", lights: "two transformers, the main switchboard and two panels" };
const whole = (text) => text.replace(/([A-Z])-(?=\d)/g, "$1\u2060-\u2060");   // a tag like DP-1 stays on one line
const inWords = (id) => (PIECES[id].name.startsWith("Panel") ? PIECES[id].name : `the ${PIECES[id].name[0].toLowerCase()}${PIECES[id].name.slice(1)}`);
const where = (id) => ROOMS[PIECES[id].room].at;

/** Puts the building in `main`. site is where the cards and jobs live, when this page isn't beside them.
 *  first is a piece to open on, from an address such as #building-fan. */
export function building(main, { site = "", first = "" } = {}) {
  const picture = svg("svg", { class: "b-pic", role: "group", "aria-label": "A two-story building at dusk, cut open, with its electrical pieces named where they sit" });
  const hint = el("p"), words = el("div", { class: "b-words", "aria-live": "polite" }), actions = el("div", { class: "p-actions b-go" });
  main.replaceChildren(el("div", { class: "b" },
    el("div", { class: "p-bar" }, el("a", { href: `${site}#start`, text: "The Spell Book" })),
    el("div", { class: "b-head" }, el("h1", { tabindex: "-1", text: "Where the power goes" }), hint),
    el("figure", {}, picture), el("div", { class: "b-panel" }, words, actions)));
  const nodes = paint(picture, PIECES, where);

  // at: the piece being looked at. trip: the pieces of the walk, when there is one. look: a room or yard being looked over.
  // kept: the piece they followed the power to, whose path stays lit when they step back to the whole building.
  let at = Object.hasOwn(PIECES, first) ? first : null, trip = null, look = null, kept = null, view = null, moving = 0;

  const size = () => ({ w: picture.clientWidth || 1100, h: picture.clientHeight || 520 });
  const small = () => size().w < 560;
  const wide = () => size().w >= 960;
  const nextDoor = (id) => ["depot", "parking"].includes(PIECES[id].room);
  // The last stop steps back to show the whole way there, where the screen is big enough to read it.
  const steppedBack = () => Boolean(at && trip && at === trip[trip.length - 1] && !small() && (wide() || !nextDoor(at)));
  function frame() {
    const { w, h } = size(), home = wide() ? SHEET.w : SHEET.home;
    let box = [SHEET.x, SHEET.tight[0], home, SHEET.tight[1]], least = 0, pad = 0;
    if (at && !steppedBack()) {
      const from = solar(at) ? (at === "modules" ? "inverter" : "panel") : feeder(at);
      box = nodes.boxes[at];
      if (from) {
        const both = around(box, nodes.boxes[from]);
        if (small() ? both[2] < 420 && both[3] < 330 : wide() || both[2] < 800) box = both;
      }
      least = small() ? 380 : wide() ? 860 : 600; pad = small() ? 14 : 50;
    } else if (look) { box = ROOMS[look].box; least = small() ? 380 : 480; pad = 10; }
    const vw = Math.max(least, box[2] + pad * 2, ((box[3] + pad * 2) * w) / h), vh = (vw * h) / w;
    // Slide over to keep the stops before it whole, as far back as they fit at this size.
    if (at && !steppedBack()) for (const id of solar(at) ? [] : route(at).reverse().slice(1)) {
      const more = around(box, nodes.boxes[id]);
      if (more[2] + 16 > vw || more[3] + 16 > vh) break;
      box = more;
    }
    const keep = (middle, span, low, high) => (span >= high - low ? (low + high - span) / 2 : Math.max(low, Math.min(high - span, middle - span / 2)));
    const right = !at && !look ? home : SHEET.w;
    return [keep(box[0] + box[2] / 2, vw, SHEET.x, right), keep(box[1] + box[3] / 2, vh, SHEET.y, SHEET.y + SHEET.h), vw, vh];
  }
  function aim(glide) {
    const to = frame(), from = view;
    cancelAnimationFrame(moving);
    const set = (v) => { view = v; picture.setAttribute("viewBox", v.map((n) => n.toFixed(1)).join(" ")); };
    if (!glide || !from || reducedMotion()) { set(to); return; }
    const began = performance.now(), last = 700;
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
      words.replaceChildren(...(look ? [el("h2", { text: ROOMS[look].name }), el("p", { text: "Tap a piece to see what feeds it." })]
        : [el("p", { text: !kept || kept === "utility" ? "The power comes in from the street on the left. Follow it one stop at a time, all the way to the fan."
          : solar(kept) ? "The lit path is the way the sun's power comes down to the panel." : `The lit path is the whole way from the street to ${inWords(kept)}.` })]));
      actions.replaceChildren(...(look ? [out] : [...TOURS.map(([id, text], i) => button(text, () => { trip = route(id); at = trip[0]; show(true); }, i > 0)),
        wide() ? null : button("See the fleet depot", () => { look = "depot"; show(true); }, true)].filter(Boolean)));
      return;
    }
    const p = PIECES[at], step = trip ? trip.indexOf(at) : -1, source = feeder(at), feeds = feedsTo(at);
    const next = trip && trip[step + 1], end = trip && !next;
    words.replaceChildren(...[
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
      end && at === "fan" ? el("a", { class: "p-quiet", href: `${site}#fan-wire`, text: "Wire a fan like this" }) : null,
      trip && step > 0 && !(end && at === "fan") ? button("Back", () => { at = trip[step - 1]; show(true); }, true) : null,
      !trip && route(at).length > 1 ? button(solar(at) ? "Follow it from the roof" : "Follow the power to it", () => { trip = route(at); at = trip[0]; show(true); }, true) : null,
      out].filter(Boolean));
  }

  function show(glide) {
    const end = at || (look ? null : kept), way = end ? onWay(end) : [], far = !at && !look && small();
    picture.classList.toggle("is-traced", Boolean(end));
    picture.classList.toggle("is-far", far);
    picture.classList.toggle("is-on", ["fan", "lights", "rooftop"].includes(end));
    for (const part of nodes.parts) part.classList.toggle("on", Boolean(end) && lit(end, part));
    for (const [id, g] of Object.entries(nodes.pieces)) {
      const stop = way.indexOf(id);
      g.classList.toggle("on", stop >= 0); g.classList.toggle("at", id === at);
      g.querySelector(".b-stop text").textContent = stop < 0 ? "" : stop + 1;
      if (id === at) g.setAttribute("aria-current", "true"); else g.removeAttribute("aria-current");
    }
    for (const sign of nodes.signs) sign.classList.toggle("at", Boolean(at) && sign.dataset.room === PIECES[at].room);
    hint.textContent = far ? "Tap a room to look inside." : "Tap anything to see what feeds it.";
    const held = main.contains(document.activeElement) && document.activeElement.closest(".b-panel");
    words.parentNode.classList.toggle("is-trip", Boolean(trip));
    talk();
    if (glide && !site) history.replaceState(null, "", `#building${at ? `-${at}` : ""}`);   // so Back from a card returns to this piece
    if (held) actions.querySelector("button")?.focus({ preventScroll: true });
    aim(glide);
  }
  function pick(id) { trip = null; at = id; look = null; show(true); }

  picture.addEventListener("click", (event) => {
    const g = event.target.closest(".b-piece");
    if (picture.classList.contains("is-far")) {   // too small to hit one piece: go to its room first
      const spot = new DOMPoint(event.clientX, event.clientY).matrixTransform(picture.getScreenCTM().inverse());
      const hit = Object.entries(ROOMS).find(([, { box: [x, y, w, h] }]) => spot.x >= x && spot.x <= x + w && spot.y >= y && spot.y <= y + h);
      if (hit) { look = hit[0]; show(true); }
    } else if (g) pick(g.dataset.id);
  });
  picture.addEventListener("keydown", (event) => { const g = event.target.closest(".b-piece"); if (g && (event.key === "Enter" || event.key === " ")) { event.preventDefault(); pick(g.dataset.id); } });
  let was = 0;
  new ResizeObserver((_, watch) => { if (!picture.isConnected) { watch.disconnect(); return; } const { w } = size(); if (w !== was) { was = w; show(false); } }).observe(picture);
  show(false);
  return { pick, go: (id) => { trip = route(id); at = trip[0]; show(true); } };
}
