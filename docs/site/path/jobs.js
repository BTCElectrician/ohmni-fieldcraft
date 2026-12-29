// The whole book as six jobs. Inside a job, each card comes after the ones it leans on.
//
// The front page, the walks and the cards all read this list. A job's own questions are in <id>.js beside this file,
// loaded only when someone opens that job. row is the line the person fills in as they go.

export const JOBS = [
  { id: "fan", name: "Wire one fan", cards: ["07", "08", "02", "06"], steps: ["wire", "breaker", "heat", "pipe", "bend"], start: "Start with the wire",
    row: { lead: "Fan", name: "EF-1, 10 hp, 208 V", label: "The fan's row on the motor schedule",
      cells: [["wire", "Wire"], ["ground", "Ground"], ["pipe", "Pipe"], ["breaker", "Breaker"]] } },
  { id: "panel", name: "Feed the panel it hangs on", cards: ["04", "01", "05", "09"], steps: ["load", "size", "dip", "short"], start: "Start with the load",
    row: { lead: "Panel", name: "DP-1, 208 V", label: "What feeds the panel",
      cells: [["load", "Load"], ["size", "Transformer"], ["dip", "Start dip"], ["short", "Short circuit"]] } },
  { id: "service", name: "Check the whole service", cards: ["10", "03"], steps: ["meter", "heat"], start: "Start with the meter",
    row: { lead: "Service", name: "Corner shop, 208 V", label: "The shop's service",
      cells: [["bid", "Heater as bid"], ["changed", "After the change"], ["fix", "New service"]] } },
  { id: "chargers", name: "Put in car chargers", cards: ["EV 2", "EV 1", "EV 3"], steps: ["one", "lot", "feeder"], start: "Start with one charger",
    row: { lead: "Garage", name: "800 A service, 480 V", label: "The garage's chargers",
      cells: [["one", "Each charger"], ["lot", "How many"], ["feeder", "Shared feeder"]] } },
  { id: "solar", name: "Put solar on the roof", cards: ["Solar 1", "Solar 2", "Solar 3"], steps: ["string", "fuse", "board"], start: "Start with one string",
    row: { lead: "Roof", name: "800 A board, 208 V", label: "The roof's solar",
      cells: [["string", "Each string"], ["fuse", "String fuse"], ["board", "Board's main"]] } },
  { id: "battery", name: "Add a battery", cards: ["Battery 1", "Battery 2"], steps: ["board", "night"], start: "Start at the board",
    row: { lead: "Store", name: "30 kVA battery, 208 V", label: "The store's battery",
      cells: [["counts", "Counts as"], ["board", "Board's main"], ["night", "Lasts"]] } },
];
export const jobOf = (number) => JOBS.find((job) => job.cards.includes(number));

/** The card after this one: the next in its job, or the first card of the job after that. Null after the last. */
export function cardAfter(number) {
  const k = JOBS.findIndex((job) => job.cards.includes(number)), job = JOBS[k];
  if (!job) return null;
  const next = job.cards[job.cards.indexOf(number) + 1];
  return next ? { number: next, job } : JOBS[k + 1] ? { number: JOBS[k + 1].cards[0], job: JOBS[k + 1] } : null;
}

// ---------- what the person has done, kept on this device only ----------

const key = (id) => `fieldcraft-path-${id}`;
const fresh = () => ({ guess: {}, fixed: {}, seen: {}, cells: {} });
const held = {};
export function saved(id) {
  if (!held[id]) {
    let kept = null;
    try { kept = JSON.parse(localStorage.getItem(key(id))); } catch { /* private window, or not ours: starts fresh */ }
    held[id] = { ...fresh(), ...(kept && typeof kept === "object" && kept.guess ? kept : {}) };
  }
  return held[id];
}
export function keep(id) { try { localStorage.setItem(key(id), JSON.stringify(held[id])); } catch { /* it still works, it just won't be remembered */ } }
export function forget(id) { held[id] = fresh(); keep(id); }

export const screens = (job) => [...job.steps, "done", "solo"];
/** Where the job was left: the first question with no answer yet, then the finish, then one on your own. */
export function nextScreen(job) {
  const state = saved(job.id);
  return job.steps.find((id) => state.guess[id] === undefined || (state.open || {})[id]) || (state.finished ? "solo" : "done");
}
export const begun = (job) => Object.keys(saved(job.id).guess).length > 0;
