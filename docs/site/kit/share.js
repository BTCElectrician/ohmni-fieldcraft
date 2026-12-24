// A link to this exact job. The job rides in the URL fragment (after #), which a browser never sends
// to a server, so the numbers go only to whoever is given the link. Only what differs from the card's
// own example is stored, which keeps a link short enough to text. The link carries a format version and
// a fingerprint of the exact example it was made against, so a link made before a card's example
// changed is refused in plain words instead of quietly rebuilding a different job.
//
// Everything decoded is treated as untrusted: plain JSON data only, no prototype keys, size and depth
// limits, and paths that must land inside the card's own inputs. No electrical math lives here.

export const FORMAT = 1;
const PARAM = "job";
const MAX_LINK = 16000;      // characters of the encoded job
const MAX_OPS = 2000;        // changed values in one link
const MAX_DEPTH = 16;        // nesting of any value
const MAX_NODES = 20000;     // values of any kind in one link
const MAX_TEXT = 4000;       // characters in one text value
const MAX_INDEX = 9999;
const FORBIDDEN = new Set(["__proto__", "prototype", "constructor"]);

// ---------- plain data helpers ----------

const isObject = (v) => v !== null && typeof v === "object" && !Array.isArray(v);

function canonical(value) {
  if (Array.isArray(value)) return `[${value.map(canonical).join(",")}]`;
  if (isObject(value)) {
    return `{${Object.keys(value).sort().map((k) => `${JSON.stringify(k)}:${canonical(value[k])}`).join(",")}}`;
  }
  return JSON.stringify(value === undefined ? null : value);
}

function same(a, b) {
  return canonical(a) === canonical(b);
}

function clone(value) {
  return value === undefined ? undefined : JSON.parse(JSON.stringify(value));
}

// A short, stable fingerprint of a value (cyrb53). It detects a changed example; it is not a secret.
export function fingerprint(value) {
  const text = canonical(value);
  let h1 = 0xdeadbeef, h2 = 0x41c6ce57;
  for (let i = 0; i < text.length; i++) {
    const ch = text.charCodeAt(i);
    h1 = Math.imul(h1 ^ ch, 2654435761);
    h2 = Math.imul(h2 ^ ch, 1597334677);
  }
  h1 = Math.imul(h1 ^ (h1 >>> 16), 2246822507) ^ Math.imul(h2 ^ (h2 >>> 13), 3266489909);
  h2 = Math.imul(h2 ^ (h2 >>> 16), 2246822507) ^ Math.imul(h1 ^ (h1 >>> 13), 3266489909);
  return (4294967296 * (2097151 & h2) + (h1 >>> 0)).toString(36);
}

// ---------- what changed: a list of [path, value] or [path] (removed) ----------

function changes(example, inputs, path, out) {
  if (same(example, inputs)) return out;
  if (isObject(example) && isObject(inputs)) {
    for (const key of Object.keys(inputs)) {
      if (!(key in example)) out.push([[...path, key], clone(inputs[key])]);
      else changes(example[key], inputs[key], [...path, key], out);
    }
    for (const key of Object.keys(example)) if (!(key in inputs)) out.push([[...path, key]]);
    return out;
  }
  // Rows changed in place are stored one value at a time; a row added or taken away stores the list.
  if (Array.isArray(example) && Array.isArray(inputs) && example.length === inputs.length) {
    inputs.forEach((item, i) => changes(example[i], item, [...path, i], out));
    return out;
  }
  out.push([path, clone(inputs)]);
  return out;
}

// ---------- text form: base64url of UTF-8 JSON ----------

function toBase64Url(text) {
  const bytes = new TextEncoder().encode(text);
  let binary = "";
  for (let i = 0; i < bytes.length; i += 0x8000) binary += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return btoa(binary).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

function fromBase64Url(text) {
  const binary = atob(text.replace(/-/g, "+").replace(/_/g, "/"));
  const bytes = Uint8Array.from(binary, (c) => c.charCodeAt(0));
  return new TextDecoder("utf-8", { fatal: true }).decode(bytes);
}

/**
 * The fragment for a job: "#job=…". `example` is the card's own starting inputs, exactly as the card
 * page starts its form. `options.bundle` names the calculators' version, so a receiver can be told when
 * the numbers come from a newer one.
 */
export function encodeJob(tool, inputs, example, options = {}) {
  const job = { v: FORMAT, t: String(tool), f: fingerprint(example), p: changes(example, inputs, [], []) };
  if (options.bundle) job.b = String(options.bundle);
  const text = toBase64Url(JSON.stringify(job));
  if (text.length > MAX_LINK) {
    throw new Error("This job holds too many values to send as a link. Send the printed sheet or the worksheet instead.");
  }
  return `#${PARAM}=${text}`;
}

/** The whole link: this page's address, without any old fragment, plus the job. */
export function jobUrl(tool, inputs, example, options = {}) {
  const base = String(options.base || (typeof location !== "undefined" ? location.href : "")).split("#")[0];
  return base + encodeJob(tool, inputs, example, options);
}

// ---------- reading a link: every part is checked ----------

class Refused extends Error {}

const DAMAGED = "This link is damaged: part of it is missing or was changed on the way. Ask for the link again.";

function checkValue(value, depth, budget) {
  if (--budget.nodes < 0) throw new Refused("This link holds more values than any card uses, so it was not opened.");
  if (depth > MAX_DEPTH) throw new Refused("This link nests its values deeper than any card does, so it was not opened.");
  if (value === null || typeof value === "boolean") return;
  if (typeof value === "number") {
    if (!Number.isFinite(value)) throw new Refused(DAMAGED);
    return;
  }
  if (typeof value === "string") {
    if (value.length > MAX_TEXT) throw new Refused("A value in this link is longer than any box on the card takes.");
    return;
  }
  if (Array.isArray(value)) {
    value.forEach((item) => checkValue(item, depth + 1, budget));
    return;
  }
  if (Object.getPrototypeOf(value) !== Object.prototype) throw new Refused(DAMAGED);
  for (const key of Object.keys(value)) {
    checkKey(key);
    checkValue(value[key], depth + 1, budget);
  }
}

function checkKey(key) {
  if (typeof key !== "string" || !key.length || key.length > 120 || FORBIDDEN.has(key)) {
    throw new Refused("This link names a box that no card has, so it was not opened.");
  }
}

function checkPath(path) {
  if (!Array.isArray(path) || path.length > MAX_DEPTH) throw new Refused(DAMAGED);
  for (const step of path) {
    if (typeof step === "number") {
      if (!Number.isInteger(step) || step < 0 || step > MAX_INDEX) throw new Refused(DAMAGED);
    } else checkKey(step);
  }
}

const NOT_ON_CARD = "This link names a box this card does not have. It may be for a newer or older version of the card. "
  + "The card's own example is shown instead.";

function apply(target, op) {
  const [path, value] = op;
  if (!path.length) {
    if (op.length !== 2) throw new Refused(DAMAGED);
    return clone(value);
  }
  let here = target;
  for (const step of path.slice(0, -1)) {
    if (typeof step === "number") {
      if (!Array.isArray(here) || step >= here.length) throw new Refused(NOT_ON_CARD);
    } else if (!isObject(here) || !Object.prototype.hasOwnProperty.call(here, step)) throw new Refused(NOT_ON_CARD);
    here = here[step];
  }
  const last = path[path.length - 1];
  if (typeof last === "number") {
    if (!Array.isArray(here) || last >= here.length || op.length !== 2) throw new Refused(NOT_ON_CARD);
    here[last] = clone(value);
  } else {
    if (!isObject(here)) throw new Refused(NOT_ON_CARD);
    if (op.length === 2) Object.defineProperty(here, last, { value: clone(value), enumerable: true, writable: true, configurable: true });
    else if (Object.prototype.hasOwnProperty.call(here, last)) delete here[last];
    else throw new Refused(NOT_ON_CARD);
  }
  return target;
}

function readFragment(hash) {
  const text = String(hash || "").replace(/^#/, "");
  if (!text) return null;
  for (const part of text.split("&")) {
    const at = part.indexOf("=");
    if (at > 0 && part.slice(0, at) === PARAM) return part.slice(at + 1);
  }
  return null;
}

function toolWords(name) {
  return typeof name === "string" && /^[a-z0-9][a-z0-9-]{0,60}$/.test(name) ? `the ${name} calculator` : "another calculator";
}

/**
 * Read a job from a fragment. Returns null when the fragment holds no job, else
 * { ok: true, inputs, changed, bundle } or { ok: false, message } with the reason in plain words.
 * `example` must be the same starting inputs the link was made against.
 */
export function decodeJob(hash, tool, example) {
  const raw = readFragment(hash);
  if (raw === null) return null;
  try {
    if (raw.length > MAX_LINK) throw new Refused("This link is longer than any job from this page, so it was not opened.");
    if (!/^[A-Za-z0-9_-]+$/.test(raw)) throw new Refused(DAMAGED);
    let text;
    try {
      text = fromBase64Url(raw);
    } catch {
      throw new Refused(DAMAGED);
    }
    let job;
    try {
      job = JSON.parse(text, (key, value) => {
        if (FORBIDDEN.has(key)) throw new Refused("This link names a box that no card has, so it was not opened.");
        return value;
      });
    } catch (error) {
      if (error instanceof Refused) throw error;
      throw new Refused(DAMAGED);
    }
    if (!isObject(job) || typeof job.v !== "number") throw new Refused(DAMAGED);
    if (job.v > FORMAT) {
      throw new Refused("This link was made by a newer version of the spell book. Reload the page; if it still says this, ask for a new link.");
    }
    if (job.v !== FORMAT) throw new Refused(DAMAGED);
    if (job.t !== tool) throw new Refused(`This link is a job for ${toolWords(job.t)}, not this card. Open it from that card.`);
    if (typeof job.f !== "string" || !Array.isArray(job.p) || job.p.length > MAX_OPS) throw new Refused(DAMAGED);
    if (job.b !== undefined && (typeof job.b !== "string" || !/^[0-9a-f]{1,64}$/.test(job.b))) throw new Refused(DAMAGED);
    if (job.f !== fingerprint(example)) {
      throw new Refused("This link was made when this card started from a different example, so it cannot rebuild the "
        + "same job. The card's own example is shown instead. Ask for a new link, or enter the numbers yourself.");
    }
    const budget = { nodes: MAX_NODES };
    for (const op of job.p) {
      if (!Array.isArray(op) || op.length < 1 || op.length > 2) throw new Refused(DAMAGED);
      checkPath(op[0]);
      if (op.length === 2) checkValue(op[1], op[0].length, budget);
    }
    let inputs = clone(example);
    for (const op of job.p) inputs = apply(inputs, op);
    return { ok: true, inputs, changed: job.p.length, bundle: job.b || null };
  } catch (error) {
    if (error instanceof Refused) return { ok: false, message: error.message };
    return { ok: false, message: DAMAGED };
  }
}

/** A sentence about a link that opened, for the top of the card: what it holds and what to check. */
export function jobNote(outcome, currentBundle) {
  if (!outcome) return "";
  if (!outcome.ok) return outcome.message;
  const what = outcome.changed === 0 ? "This link opened the card's own example."
    : `This link opened a job: ${outcome.changed === 1 ? "one value differs" : `${outcome.changed} values differ`} from the card's example.`;
  const newer = outcome.bundle && currentBundle && outcome.bundle !== currentBundle
    ? " It was made with an earlier version of the calculators; the answer below comes from the current one." : "";
  return `${what}${newer} Check the boxes against your job before you rely on it.`;
}

// ---------- the button ----------

function make(tag, attrs, text) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs || {})) node.setAttribute(key, value);
  if (text !== undefined) node.textContent = text;
  return node;
}

/**
 * A "Send this job" control: the phone's share sheet when there is one, else copy to the clipboard,
 * else the link shown to copy by hand. Returns an element holding the button, a one-line note that
 * anyone with the link sees the numbers in it, and a place for the link. `getInputs` returns the
 * inputs to send (the ones that produced the answer on screen). `element.button` is the button.
 */
export function shareButton({ tool, getInputs, example, bundle, title, label = "Send this job" }) {
  const box = make("div", { class: "fc-share" });
  const button = make("button", { type: "button", class: "quiet" }, label);
  const note = make("p", { class: "fc-share-note" }, "Anyone with the link sees the numbers in it.");
  const said = make("p", { class: "fc-share-said", role: "status", "aria-live": "polite" });
  const shown = make("input", { type: "text", class: "fc-share-link", readonly: "", "aria-label": "Link to this job", hidden: "" });
  box.append(button, note, said, shown);
  box.button = button;

  button.addEventListener("click", async () => {
    let url;
    try {
      url = jobUrl(tool, getInputs(), example, { bundle });
    } catch (error) {
      said.textContent = `The link could not be made: ${error.message}`;
      return;
    }
    said.textContent = "";
    shown.hidden = true;
    const data = { title: title || document.title, url };
    if (navigator.share && (!navigator.canShare || navigator.canShare(data))) {
      try {
        await navigator.share(data);
        said.textContent = "Sent.";
        return;
      } catch (error) {
        if (error && error.name === "AbortError") return; // closed the share sheet: nothing to say
      }
    }
    try {
      await navigator.clipboard.writeText(url);
      said.textContent = "Link copied. Paste it into a text or an email.";
      return;
    } catch {
      // No clipboard here (an older browser or a page without permission): show the link instead.
    }
    shown.value = url;
    shown.hidden = false;
    shown.focus();
    shown.select();
    said.textContent = "Copy this link and paste it into a text or an email.";
  });
  return box;
}

// ---------- on a card page: the instrument's "Send" button and the note about an opened link ----------

function readsAJob(hash) {
  return readFragment(hash) !== null;
}

/**
 * Called by kit/instrument.js with its api once the card is mounted. The instrument has already read the
 * link (api.linked) and put a good one in the form; this says what the link held or why it was refused,
 * adds the "Send" button beside the answer, and takes the job out of the address once the person changes
 * anything, so a reload never quietly puts the linked numbers back over theirs.
 */
export function mount(api) {
  if (api.linked) api.notice(jobNote(api.linked, api.bundle), api.linked.ok ? "info" : "warn");
  document.addEventListener("spellbook:touched", () => {
    if (readsAJob(location.hash) && globalThis.history && history.replaceState) {
      history.replaceState(history.state, "", location.pathname + location.search);
    }
  }, { once: true });

  // "Reload to use it" (kit/offline.js): the person's job goes in the address so the new version opens on it.
  document.addEventListener("spellbook:before-reload", () => {
    const job = api.job();
    if (!api.touched() || !job || !globalThis.history || !history.replaceState) return;
    try {
      const url = new URL(jobUrl(api.tool, job.inputs, api.example, { bundle: api.bundle }));
      history.replaceState(history.state, "", url.pathname + url.search + url.hash);
    } catch {
      // A job the link cannot carry: the reload opens the card's example, as before.
    }
  });

  const button = make("button", { type: "button", class: "quiet tool-btn", "aria-label": "Send this job",
    title: "Send this job: a link that opens these exact numbers" });
  button.append(make("span", { class: "tool-short", "aria-hidden": "true" }, "Send"),
    make("span", { class: "tool-long", "aria-hidden": "true" }, "Send this job"));
  button.addEventListener("click", async () => {
    const job = api.job();
    let url;
    try {
      url = jobUrl(api.tool, job ? job.inputs : api.inputs(), api.example, { bundle: api.bundle });
    } catch (error) {
      api.say(`The link could not be made: ${error.message}`);
      return;
    }
    const careful = "Anyone with the link sees the numbers in it.";
    const data = { title: document.title, url };
    if (navigator.share && (!navigator.canShare || navigator.canShare(data))) {
      try {
        await navigator.share(data);
        api.say(`Sent. ${careful}`);
        return;
      } catch (error) {
        if (error && error.name === "AbortError") return;
      }
    }
    try {
      await navigator.clipboard.writeText(url);
      api.say(`Link copied: paste it into a text or an email. ${careful}`);
      return;
    } catch {
      // No clipboard here: show the link to copy by hand.
    }
    const box = make("div", { class: "fc-share" });
    const shown = make("input", { type: "text", class: "fc-share-link", readonly: "", "aria-label": "Link to this job" });
    shown.value = url;
    box.append(make("p", {}, `Copy this link and paste it into a text or an email. ${careful}`), shown);
    api.say(box);
    shown.focus();
    shown.select();
  });
  api.toolbar.append(button);
}
