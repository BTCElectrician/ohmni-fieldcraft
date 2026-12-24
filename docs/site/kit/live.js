// The page's one link to the calculator worker (worker.mjs). One job is in the worker at a time, so the
// page decides what runs next:
//   1. call()   a run someone asked for (the form's Run button). Never dropped.
//   2. run()    the picture's run for the newest knob position. A newer run() replaces one still waiting;
//               the replaced promise settles with { stale: true } and never reaches the worker.
//   3. sweep()  background runs across one input. Lowest priority, paused by hold(true) while a knob is
//               dragged, cancellable, and it closes in on each change of state by running the tool again
//               (bisection), never by guessing between points.
// Nothing here reads or computes an electrical number; it only moves inputs in and results out.

const SWEEP_BUDGET_MS = 1600;   // the coarse pass aims to finish in about this long
const MIN_POINTS = 5;
const MAX_POINTS = 41;

export function connect({ bundle, assets, kind, name, workerUrl = "worker.mjs", worker: early = null }) {
  const listeners = { progress: [], ready: [], failed: [] };
  const emit = (type, detail) => listeners[type].forEach((fn) => { try { fn(detail); } catch (e) { console.error(e); } });
  const queue = { call: [], run: null, sweep: [] };
  let busy = null;       // the job in the worker
  let nextId = 0;
  let held = false;
  let state = "loading";
  let failure = "";
  let average = null;    // ms per run, measured in this page
  let resolveReady, rejectReady;
  const ready = new Promise((resolve, reject) => { resolveReady = resolve; rejectReady = reject; });
  ready.catch(() => {});

  // `worker`: one the page already started for this same deploy (site.js starts it before its data has
  // loaded, so Python downloads meanwhile); else one is started here.
  let worker = early;
  try {
    worker ??= new Worker(`${workerUrl}?v=${assets || bundle}`, { type: "module" });
  } catch (error) {
    setTimeout(() => fail(`This browser could not start the calculator (${error.message}).`), 0);
  }

  function fail(message) {
    if (state === "failed") return;
    state = "failed";
    failure = message;
    rejectReady(new Error(message));
    const jobs = [...queue.call, ...(queue.run ? [queue.run] : []), ...queue.sweep, ...(busy ? [busy] : [])];
    queue.call = []; queue.run = null; queue.sweep = []; busy = null;
    for (const job of jobs) job.settle({ failed: true, error: message });
    emit("failed", { error: message });
  }

  if (worker) {
    worker.onmessage = (event) => {
      const msg = event.data;
      if (msg.type === "progress") emit("progress", { stage: msg.stage, ms: msg.ms });
      else if (msg.type === "ready") {
        state = "ready";
        resolveReady();
        emit("ready", { ms: msg.ms });
        pump();
      } else if (msg.type === "failed") {
        const why = String(msg.error).trim().replace(/[^.!?]$/, "$&.");
        fail(`The calculator could not load: ${why} Check your connection and reload the page.`);
      } else if (msg.type === "result" && busy && busy.id === msg.id) {
        const job = busy;
        busy = null;
        const ms = performance.now() - job.sent;
        average = average === null ? ms : average * 0.7 + ms * 0.3;
        if (msg.error) job.settle({ error: msg.error, inputs: job.inputs, ms });
        else job.settle({ result: msg.result, inputs: job.inputs, ms });
        pump();
      }
    };
    // The worker script itself did not load: most often Python's download (jsDelivr) was blocked.
    worker.onerror = (event) => {
      event.preventDefault?.();
      fail("The calculator could not load. Python comes from cdn.jsdelivr.net: check your connection, or that this " +
        `network allows that site, and reload the page.${event.message ? ` (${event.message})` : ""}`);
    };
    worker.postMessage({ type: "init", bundle, kind });
  }

  function job(inputs, lane, extra = {}) {
    let settle;
    const promise = new Promise((resolve) => { settle = resolve; });
    return { id: ++nextId, inputs: clone(inputs), lane, settle, promise, ...extra };
  }

  function pump() {
    if (busy || state !== "ready") return;
    let next = queue.call.shift() || null;
    if (!next && queue.run) { next = queue.run; queue.run = null; }
    if (!next && !held) next = queue.sweep.shift() || null;
    if (!next) return;
    busy = next;
    next.sent = performance.now();
    worker.postMessage({ type: "run", id: next.id, bundle, kind, name, inputs: next.inputs });
  }

  function enqueue(j) {
    if (state === "failed") { j.settle({ failed: true, error: failure }); return j.promise; }
    if (j.lane === "call") queue.call.push(j);
    else if (j.lane === "run") {
      if (queue.run) queue.run.settle({ stale: true, inputs: queue.run.inputs });
      queue.run = j;
    } else queue.sweep.push(j);
    pump();
    return j.promise;
  }

  // Take a cancelled sweep's waiting runs out of the queue, so they never reach the worker.
  function drop(tag) {
    queue.sweep = queue.sweep.filter((j) => {
      if (j.tag !== tag) return true;
      j.settle({ stale: true, inputs: j.inputs });
      return false;
    });
  }

  return {
    ready,
    get state() { return state; },
    get error() { return failure; },
    get msPerRun() { return average; },
    on(type, fn) { listeners[type].push(fn); if (type === "ready" && state === "ready") fn({}); if (type === "failed" && state === "failed") fn({ error: failure }); },
    call: (inputs) => enqueue(job(inputs, "call")),
    run: (inputs) => enqueue(job(inputs, "run")),
    // Pause background sweeps while a knob is dragged; runs for the knob go first either way.
    hold(on) { held = Boolean(on); if (!held) pump(); },
    sweep: (spec) => sweep(spec, enqueue, job, () => average, drop),
  };
}

// ---------- the sweep ----------

// sweep({ inputs, set(inputs, value), min, max, step, state(result, inputs) -> word, onPoint(point, all), onDone(all) })
// runs the tool at a coarse set of values, then splits every pair of neighbours whose state differs until
// they are one `step` apart. A point is { x, inputs, state, result, error }. Returns { cancel(), done, points() }.
let sweeps = 0;

function sweep(spec, enqueue, job, msPerRun, drop) {
  const tag = ++sweeps;
  const { inputs, set, min, max, state, onPoint = () => {}, onDone = () => {} } = spec;
  const step = spec.step > 0 ? spec.step : (max - min) / 400;
  const snap = (x) => Math.min(max, Math.max(min, Math.round((x - min) / step) * step + min));
  const points = new Map();   // x -> point
  let cancelled = false;
  let waiting = 0;
  let finish;
  const done = new Promise((resolve) => { finish = resolve; });

  // Fewer points when the tool is slow (EV 1 takes about 0.3 s a run), so the strip fills in about the same time.
  const ms = msPerRun() || 20;
  const count = Math.max(MIN_POINTS, Math.min(MAX_POINTS, Math.round(SWEEP_BUDGET_MS / ms) | 1));
  // Ends first, then halves, quarters, eighths: the strip is useful after the first few runs.
  const order = [];
  const seen = new Set();
  const add = (i) => { if (!seen.has(i)) { seen.add(i); order.push(i); } };
  add(0); add(count - 1);
  for (let div = 2; div < count * 2; div *= 2) for (let k = 1; k < div; k += 2) add(Math.round((k * (count - 1)) / div));
  for (let i = 0; i < count; i++) add(i);
  const coarse = [...new Set(order.map((i) => snap(min + ((max - min) * i) / (count - 1))))];

  const sorted = () => [...points.values()].sort((a, b) => a.x - b.x);

  function ask(x) {
    if (cancelled || points.has(x)) return;
    points.set(x, { x, pending: true });
    const trial = clone(inputs);
    set(trial, x);
    waiting++;
    enqueue(job(trial, "sweep", { tag })).then((out) => {
      waiting--;
      if (cancelled || out.stale) return;
      if (out.failed) { cancelled = true; finish(sorted()); return; }
      const point = { x, inputs: trial, result: out.result || null, error: out.error || null };
      point.state = out.error || !out.result ? "refused" : !out.result.ok ? "refused" : safeState(state, out.result, trial);
      points.set(x, point);
      onPoint(point, sorted());
      refine();
    });
  }

  // Once the coarse pass is in, split each change of state.
  function refine() {
    if (cancelled) return;
    const coarseDone = coarse.every((x) => points.has(x) && !points.get(x).pending);
    if (!coarseDone) return;
    const list = sorted();
    for (let i = 0; i + 1 < list.length; i++) {
      const a = list[i], b = list[i + 1];
      if (a.pending || b.pending || a.state === b.state) continue;
      const mid = snap((a.x + b.x) / 2);
      if (mid !== a.x && mid !== b.x) ask(mid);
    }
    if (!waiting) { const all = sorted(); onDone(all); finish(all); }
  }

  coarse.forEach(ask);
  return { cancel() { cancelled = true; drop(tag); finish(sorted()); }, done, points: sorted };
}

function safeState(fn, result, inputs) {
  try { return fn(result, inputs) || "none"; } catch { return "none"; }
}

function clone(value) {
  return value === undefined ? undefined : JSON.parse(JSON.stringify(value));
}

// The steps of a sweep as bands: [{ state, from, to }] with from/to the first and last value run in that state.
export function bands(points) {
  const list = points.filter((p) => !p.pending).sort((a, b) => a.x - b.x);
  const out = [];
  for (const p of list) {
    const last = out[out.length - 1];
    if (last && last.state === p.state) last.to = p.x;
    else out.push({ state: p.state, from: p.x, to: p.x });
  }
  return out;
}
