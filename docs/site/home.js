// What the front page (path/app.js) knows about the cards: each one's question, its figure and the words that
// find it. Every figure is copied from the card's own picture (cards.json "check" and "alt"); nothing here computes one.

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

// ---------- finding a card ----------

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

// ---------- warming the calculator ----------

// Python's own files in the pinned folder (the same five sw.js keeps as "core"), then this site's
// calculators. Fetched at low priority into the browser's cache once the page is up, so the first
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
