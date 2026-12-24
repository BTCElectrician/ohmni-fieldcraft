// The page side of offline use (the worker is ../sw.js). Nothing large is downloaded before the
// person opens a card, except that the home page fetches Python and the calculators ahead once its
// drawing is done (never under Save-Data or on 2G; see warmCalculator in ../home.js): a run keeps what it used plus the other cards' small extras (unless the browser
// asks to save data), and "Keep this for offline use" saves everything at once, after saying the size. Where a browser has no service workers (or the page is not
// served over https or from this computer) everything here does nothing and the pages work as usual.
//
// To retire offline use: set RETIRED to true here and in ../sw.js (see the note at the top of sw.js).

export const RETIRED = false;

const SCOPE = new URL("../", import.meta.url).href;
const WORKER = new URL("../sw.js", import.meta.url).href;
const supported = typeof navigator !== "undefined" && "serviceWorker" in navigator && globalThis.isSecureContext;

let registered = null;
let hadController = false;
let busy = false;

function mb(bytes) {
  return `${(bytes / 1e6).toFixed(bytes < 1e7 ? 1 : 0)} MB`;
}

function el(tag, attrs, text) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs || {})) {
    if (value === true) node.setAttribute(key, "");
    else if (value !== false && value !== null && value !== undefined) node.setAttribute(key, value);
  }
  if (text !== undefined) node.textContent = text;
  return node;
}

function showUpdateBar() {
  if (document.querySelector(".fc-update")) return;
  const bar = el("div", { class: "fc-update", role: "status" });
  bar.append(el("span", {}, "A newer version of the spell book is ready. "),
    el("button", { type: "button", class: "quiet" }, "Reload to use it"));
  // Before the reload, anything that holds the person's work may put it in the address (kit/share.js puts
  // the job there), so the new version opens on their numbers rather than the card's example.
  bar.querySelector("button").addEventListener("click", () => {
    document.dispatchEvent(new CustomEvent("spellbook:before-reload"));
    location.reload();
  });
  document.body.prepend(bar);
}

async function retire() {
  if (!supported) return;
  for (const registration of await navigator.serviceWorker.getRegistrations()) {
    if (registration.scope === SCOPE) await registration.unregister();
  }
  for (const name of await caches.keys()) {
    if (name.startsWith("fieldcraft-site-") || name.startsWith("fieldcraft-pyodide-")) await caches.delete(name);
  }
}

/**
 * Start offline use on this page: registers the worker and handles a new version arriving. A page the
 * person has not typed into reloads itself into the new version; otherwise a bar offers the reload, so
 * nothing they typed is lost. Returns the registration, or null where offline use is not available.
 */
export function startOffline() {
  if (registered) return registered;
  if (!supported) return (registered = Promise.resolve(null));
  if (RETIRED) return (registered = retire().then(() => null, () => null));
  hadController = Boolean(navigator.serviceWorker.controller);
  // Anything the person changed counts: typing, a knob, the strip, a menu, reset. Such a page is never
  // reloaded under them; it gets the "Reload to use it" bar instead.
  const touched = () => { busy = true; };
  document.addEventListener("input", touched, true);
  document.addEventListener("change", touched, true);
  document.addEventListener("spellbook:touched", touched);
  navigator.serviceWorker.addEventListener("controllerchange", () => {
    if (!hadController) { hadController = true; return; } // the first visit: this page is now kept
    if (!busy && !document.body.classList.contains("fc-sheet-open")) location.reload();
    else showUpdateBar();
  });
  navigator.serviceWorker.addEventListener("message", (event) => {
    if (event.data && event.data.type === "fieldcraft-update") showUpdateBar();
  });
  registered = navigator.serviceWorker.register(WORKER, { scope: SCOPE, updateViaCache: "none" })
    .catch(() => null); // private windows and some browsers refuse: the page works as usual
  return registered;
}

async function active() {
  const registration = await startOffline();
  if (!registration) return null;
  const ready = await Promise.race([navigator.serviceWorker.ready, new Promise((r) => setTimeout(() => r(null), 8000))]);
  return ready && ready.active;
}

async function ask(message) {
  const worker = await active();
  if (!worker) return null;
  return new Promise((resolve) => {
    const channel = new MessageChannel();
    const timer = setTimeout(() => resolve(null), 8000);
    channel.port1.onmessage = (event) => { clearTimeout(timer); resolve(event.data); };
    worker.postMessage(message, [channel.port2]);
  });
}

/**
 * Tell the worker a card's calculator started on this page (`kind` is "engine" or "toolkit"), so what
 * it used is kept. On a first visit the calculator starts before the worker takes over; this fills in.
 * The other cards' extra pieces (about 2 MB) are kept too, unless the browser asks to save data.
 */
export async function markUsed(kind) {
  const worker = await active();
  const saveData = Boolean(navigator.connection && navigator.connection.saveData);
  if (worker) worker.postMessage({ type: "used", kind: kind === "toolkit" ? "toolkit" : "engine", everything: !saveData });
}

/** What is kept now: { engineCards, toolkitCards, pictures, missingBytes, keptBytes } or null. */
export function offlineStatus() {
  return ask({ type: "status" });
}

async function toolkitCount() {
  try {
    const manifest = await (await fetch(new URL("py/manifest.json", SCOPE))).json();
    return Object.values(manifest.tools).filter((tool) => tool.kind === "toolkit").length;
  } catch {
    return 0;
  }
}

/**
 * The "Keep this for offline use" control for the home page (or any page): says what is kept, the
 * download size of the rest, shows progress, and says when it is ready. Returns the element.
 */
export function offlineControl() {
  const box = el("section", { class: "fc-offline", "aria-label": "Use with no signal" });
  const state = el("p", { class: "fc-offline-state", role: "status", "aria-live": "polite" });
  const signal = el("p", { class: "fc-offline-signal", hidden: true }, "No connection right now: the pages are coming from the copy kept on this device.");
  const keep = el("button", { type: "button", class: "quiet", hidden: true }, "Keep this for offline use");
  const forget = el("button", { type: "button", class: "quiet small", hidden: true }, "Remove the offline copy");
  box.append(state, signal, keep, forget);
  box.button = keep;

  const onLine = () => { signal.hidden = navigator.onLine !== false; };
  window.addEventListener("online", onLine);
  window.addEventListener("offline", onLine);
  onLine();

  // When offline use cannot work here, the control shows nothing: the page works as usual with a connection.
  if (!supported || RETIRED) {
    box.hidden = true;
    return box;
  }

  let saving = false;
  async function render(status) {
    if (saving) return;
    status = status || (await offlineStatus());
    box.hidden = !status;
    if (!status) return;
    const everything = status.engineCards && status.toolkitCards && status.pictures;
    if (everything) {
      state.textContent = `Kept on this device: every card opens and calculates with no signal (about ${mb(status.keptBytes)}).`;
    } else if (status.engineCards) {
      const others = await toolkitCount();
      state.textContent = `The cards that draw a picture already work with no signal.${status.toolkitCards ? ""
        : ` ${others === 1 ? "One card needs" : `${others || "Some"} cards need`} a download first.`}`;
    } else {
      state.textContent = "Not kept for use with no signal yet. A card you run is kept as you use it.";
    }
    keep.hidden = everything;
    keep.disabled = false;
    keep.textContent = `Keep this for offline use (about ${mb(status.missingBytes)} to download)`;
    forget.hidden = status.keptBytes === 0;
  }

  navigator.serviceWorker.addEventListener("message", (event) => {
    const msg = event.data || {};
    if (msg.type === "fieldcraft-keep") {
      state.textContent = `Saving for offline use: ${mb(msg.done)} of ${mb(msg.total)}.`;
    } else if (msg.type === "fieldcraft-kept") {
      saving = false;
      if (msg.ok) {
        render(msg.status);
        state.textContent = `Ready for use with no signal: every card opens and calculates (about ${mb(msg.status.keptBytes)} on this device).`;
      } else {
        render(msg.status).then(() => {
          state.textContent = `Saving stopped before it finished (${msg.message}). Check the connection and try again; what was saved is kept.`;
        });
      }
    }
  });

  keep.addEventListener("click", async () => {
    const worker = await active();
    if (!worker) return render();
    saving = true;
    keep.disabled = true;
    state.textContent = "Saving for offline use…";
    // Ask the browser to keep this copy instead of clearing it when space runs low. It may say no.
    if (navigator.storage && navigator.storage.persist) navigator.storage.persist().catch(() => {});
    worker.postMessage({ type: "keep" });
  });
  forget.addEventListener("click", async () => {
    forget.disabled = true;
    const status = await ask({ type: "forget" });
    forget.disabled = false;
    await render(status);
    state.textContent = "Removed from this device. The pages work as usual with a connection.";
  });

  render();
  return box;
}

// ---------- on a card page: the instrument's "Offline" button ----------

/**
 * Called by kit/instrument.js with its api. Starts offline use, keeps what this card's run used once the
 * calculator is ready, and, where the browser can keep the spell book, adds an "Offline" button beside
 * the answer that opens the same control as the home page: what is kept, the size of the rest, and the
 * button that saves it.
 */
export function mount(api) {
  startOffline();
  api.ready.then(() => markUsed(api.kind)).catch(() => {});
  if (!supported || RETIRED) return;
  const button = el("button", { type: "button", class: "quiet tool-btn", "aria-label": "Keep for offline use",
    "aria-expanded": "false", title: "Keep the spell book on this device for use with no signal" });
  button.append(el("span", { class: "tool-short", "aria-hidden": "true" }, "Offline"),
    el("span", { class: "tool-long", "aria-hidden": "true" }, "Keep for offline use"));
  let control = null;
  button.addEventListener("click", () => {
    const open = Boolean(control && control.isConnected);
    if (open) api.say("");
    else { control ??= offlineControl(); api.say(control); }
    button.setAttribute("aria-expanded", String(!open));
  });
  api.toolbar.append(button);
}
