// Offline use for the spell book. After one visit with a card run, the home page and every card open
// and calculate with no connection.
//
// What it keeps, and when:
// - The pages, scripts, data and fonts under site/ (a few hundred KB): saved when this worker installs,
//   because every card page needs them. Each file is checked against the hash the build wrote below,
//   so a half-finished deploy is never saved: the install fails and is tried again on a later visit.
// - The calculators (py/fieldcraft.zip) and Python itself (about 6.4 MB from cdn.jsdelivr.net): saved as
//   a card run uses them. After that run, the toolkit cards' input checker (about 1.8 MB) and the card
//   pictures are saved too, so every card calculates offline, unless the browser asks to save data.
// - Before any run, "Keep this for offline use" (kit/offline.js) saves it all at once and says the
//   size first.
//
// New deploys win: the build rewrites the BUILD block below on every change to the site, so the
// browser sees a new worker on the next visit, saves the new files, deletes the old ones and takes over.
// A page from the old version that is still open is told to reload; its old-stamped requests are
// refused rather than mixed with new files.
//
// It answers only for files under site/ that the build listed, the card pictures in
// ../assets/spellbook/, and the pinned Pyodide folder on jsDelivr. Everything else goes to the network
// untouched. It never touches the worker's own bytecode cache ("fieldcraft-bytecode").
//
// To retire it later: set RETIRED to true here and in kit/offline.js, rebuild and publish. A retired
// worker deletes its caches and unregisters itself, and pages stop registering it. Keep this file on the
// site for at least a few months after that: a browser that cannot fetch sw.js keeps the old worker.
"use strict";

// ---- BUILD: written by ops/build_site.py, do not edit by hand ----
const BUILD = {
 "version": "7dc317d9e4bc5ec8",
 "pyodide": "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/",
 "stamp": {"assets": "5fd7932aac6f6f95", "bundle": "87c8d75c4bda65d4", "first:commercial-addition": "77a022bb056d5c11", "first:commercial-service-study": "b7f9b0783d65da8c", "first:conduit-fill": "8f5e12d3c720e28c", "first:ess-backup": "16f89ab73f78b79c", "first:ess-interconnection": "f959ff03acf72ce2", "first:ev-branch-circuit": "f7962f4dae89cf89", "first:ev-fleet-demand": "20d9f3929a426550", "first:ev-service-capacity": "3474e0254d816866", "first:fault-current": "7650e64b53c1b96a", "first:load-study": "9eeb55e9bfd51968", "first:matching-bend": "2465bcceb6753450", "first:motor-circuit": "3e967636ccd2ea12", "first:motor-start": "659de438bdd3565a", "first:pv-circuit": "ebc684b96e0bc6da", "first:pv-interconnection": "6180eeeb511094ed", "first:pv-string-voltage": "c9d3e9cddb7651a3", "first:transformer-capacity": "68cdc2f29ad67f7a", "first:wire-derating": "e0260e9a3be1c4d4"},
 "stamped": {"site.css": "assets", "site.js": "assets", "worker.mjs": "assets", "home.css": "assets", "home.js": "assets", "py/fieldcraft.zip": "bundle", "py/bridge.py": "bundle", "kit/instrument.js": "assets", "kit/live.js": "assets", "kit/offline.js": "assets", "kit/qr.js": "assets", "kit/share.js": "assets", "kit/sheet.css": "assets", "kit/sheet.js": "assets", "kit/stage.js": "assets", "kit/thumb.js": "assets", "scenes/commercial-addition.js": "assets", "scenes/commercial-service-study.js": "assets", "scenes/conduit-fill.js": "assets", "scenes/ess-backup.js": "assets", "scenes/ess-interconnection.js": "assets", "scenes/ev-branch-circuit.js": "assets", "scenes/ev-fleet-demand.js": "assets", "scenes/ev-service-capacity.js": "assets", "scenes/fault-current.js": "assets", "scenes/load-study.js": "assets", "scenes/matching-bend.js": "assets", "scenes/motor-circuit.js": "assets", "scenes/motor-start.js": "assets", "scenes/pv-circuit.js": "assets", "scenes/pv-interconnection.js": "assets", "scenes/pv-string-voltage.js": "assets", "scenes/transformer-capacity.js": "assets", "scenes/wire-derating.js": "assets", "py/first/commercial-addition.json": "first:commercial-addition", "py/first/commercial-service-study.json": "first:commercial-service-study", "py/first/conduit-fill.json": "first:conduit-fill", "py/first/ess-backup.json": "first:ess-backup", "py/first/ess-interconnection.json": "first:ess-interconnection", "py/first/ev-branch-circuit.json": "first:ev-branch-circuit", "py/first/ev-fleet-demand.json": "first:ev-fleet-demand", "py/first/ev-service-capacity.json": "first:ev-service-capacity", "py/first/fault-current.json": "first:fault-current", "py/first/load-study.json": "first:load-study", "py/first/matching-bend.json": "first:matching-bend", "py/first/motor-circuit.json": "first:motor-circuit", "py/first/motor-start.json": "first:motor-start", "py/first/pv-circuit.json": "first:pv-circuit", "py/first/pv-interconnection.json": "first:pv-interconnection", "py/first/pv-string-voltage.json": "first:pv-string-voltage", "py/first/transformer-capacity.json": "first:transformer-capacity", "py/first/wire-derating.json": "first:wire-derating"},
 "files": {
  "../assets/spellbook/adding-a-motor.svg": ["1009de3088761ec7", 5875, "image"],
  "../assets/spellbook/conduit-fill.svg": ["5764b68a2cf36ee2", 4576, "image"],
  "../assets/spellbook/ess-backup.svg": ["849c942e909c60fb", 4747, "image"],
  "../assets/spellbook/ess-interconnection.svg": ["739825408bee4ffa", 5943, "image"],
  "../assets/spellbook/ev-branch-circuit.svg": ["a1a08b2c7a5e3f26", 4559, "image"],
  "../assets/spellbook/ev-fleet-demand.svg": ["d6e2ec7b86fb254e", 6018, "image"],
  "../assets/spellbook/ev-service-capacity.svg": ["25e8cc04a7db13b4", 6151, "image"],
  "../assets/spellbook/fault-current.svg": ["6dad7de6195072cb", 5829, "image"],
  "../assets/spellbook/load-study.svg": ["2a3a43b4015716de", 7775, "image"],
  "../assets/spellbook/matching-bends.svg": ["18a6598c97a3ed40", 13425, "image"],
  "../assets/spellbook/motor-circuit.svg": ["c2e99f3e087fb4f2", 6133, "image"],
  "../assets/spellbook/motor-start.svg": ["72360ac3389b412a", 4962, "image"],
  "../assets/spellbook/pv-circuit.svg": ["fff7cf05e43facfe", 5870, "image"],
  "../assets/spellbook/pv-interconnection.svg": ["d38292ae6766999a", 5292, "image"],
  "../assets/spellbook/pv-string-voltage.svg": ["1f79b04fb73b32ce", 7142, "image"],
  "../assets/spellbook/service-load.svg": ["58a3a95015100327", 6709, "image"],
  "../assets/spellbook/transformer-sizing.svg": ["74ad42445b2cc042", 5528, "image"],
  "../assets/spellbook/wire-derating.svg": ["901b8658e031cd76", 4940, "image"],
  "card.html": ["498577b8f288997d", 3634, "shell"],
  "cards.json": ["c3dd8b0109c12abf", 10789, "shell"],
  "choices.json": ["d63686d459c77c0e", 2606, "shell"],
  "fonts/inter-latin-wght.woff2": ["c940764593d0fe5d", 48432, "shell"],
  "fonts/space-grotesk-latin-wght.woff2": ["a0d054c4af557de2", 22320, "shell"],
  "home-check.js": ["a37f232db3739998", 9601, "shell"],
  "home.css": ["909f87c5b2bf32a4", 19757, "shell"],
  "home.js": ["239f5154cc5a84c6", 54592, "shell"],
  "index.html": ["a4822aff06895f86", 6808, "shell"],
  "kit/instrument.js": ["f07da263ae53a173", 73796, "shell"],
  "kit/live.js": ["dba9d95fc816c484", 9371, "shell"],
  "kit/offline.js": ["d53513af03c02c73", 10888, "shell"],
  "kit/qr.js": ["4bbb67e30e1c5416", 6485, "shell"],
  "kit/share.js": ["8fd7d90928f34e3a", 17127, "shell"],
  "kit/sheet.css": ["819be9acd59f4072", 9776, "shell"],
  "kit/sheet.js": ["adf5f8597ae6b51f", 34597, "shell"],
  "kit/stage.js": ["0403ee5cab4193dd", 56865, "shell"],
  "kit/thumb.js": ["9742206b63fd12ca", 7177, "shell"],
  "py/bridge.py": ["1d4a953fdb3969b2", 4035, "shell"],
  "py/fieldcraft.zip": ["70d2a0abbfd3bf25", 985666, "engine"],
  "py/first/commercial-addition.json": ["77a022bb056d5c11", 11797, "shell"],
  "py/first/commercial-service-study.json": ["b7f9b0783d65da8c", 18729, "shell"],
  "py/first/conduit-fill.json": ["8f5e12d3c720e28c", 13372, "shell"],
  "py/first/ess-backup.json": ["16f89ab73f78b79c", 18937, "shell"],
  "py/first/ess-interconnection.json": ["f959ff03acf72ce2", 18566, "shell"],
  "py/first/ev-branch-circuit.json": ["f7962f4dae89cf89", 14189, "shell"],
  "py/first/ev-fleet-demand.json": ["20d9f3929a426550", 29207, "shell"],
  "py/first/ev-service-capacity.json": ["3474e0254d816866", 211316, "shell"],
  "py/first/fault-current.json": ["7650e64b53c1b96a", 34546, "shell"],
  "py/first/load-study.json": ["9eeb55e9bfd51968", 23976, "shell"],
  "py/first/matching-bend.json": ["2465bcceb6753450", 45771, "shell"],
  "py/first/motor-circuit.json": ["3e967636ccd2ea12", 23344, "shell"],
  "py/first/motor-start.json": ["659de438bdd3565a", 3536, "shell"],
  "py/first/pv-circuit.json": ["ebc684b96e0bc6da", 16122, "shell"],
  "py/first/pv-interconnection.json": ["6180eeeb511094ed", 19929, "shell"],
  "py/first/pv-string-voltage.json": ["c9d3e9cddb7651a3", 22040, "shell"],
  "py/first/transformer-capacity.json": ["68cdc2f29ad67f7a", 6266, "shell"],
  "py/first/wire-derating.json": ["e0260e9a3be1c4d4", 15743, "shell"],
  "py/manifest.json": ["68ccbd71c614d752", 269209, "shell"],
  "scenes/commercial-addition.js": ["4923e59ccb7df06c", 30380, "shell"],
  "scenes/commercial-service-study.js": ["e551bc92da3147d4", 43409, "shell"],
  "scenes/conduit-fill.js": ["13829b6f68cec666", 27606, "shell"],
  "scenes/ess-backup.js": ["70d76286ac128ba3", 52245, "shell"],
  "scenes/ess-interconnection.js": ["5240103ac5e4720b", 43017, "shell"],
  "scenes/ev-branch-circuit.js": ["ea29eea520188218", 44281, "shell"],
  "scenes/ev-fleet-demand.js": ["06e46ca7dc17418d", 49362, "shell"],
  "scenes/ev-service-capacity.js": ["129e327c6c67565f", 43634, "shell"],
  "scenes/fault-current.js": ["0eb8b73844f02094", 37129, "shell"],
  "scenes/load-study.js": ["b435d8bed451a0d8", 32228, "shell"],
  "scenes/matching-bend.js": ["3b52aa493634a2c1", 76972, "shell"],
  "scenes/motor-circuit.js": ["c6e2dea7655d683c", 35504, "shell"],
  "scenes/motor-start.js": ["60463f0d7e73ef8c", 21919, "shell"],
  "scenes/pv-circuit.js": ["d9d6fd0d924af719", 47744, "shell"],
  "scenes/pv-interconnection.js": ["51719f0fbe48a0b0", 48772, "shell"],
  "scenes/pv-string-voltage.js": ["1bcb7b37f6a872de", 52410, "shell"],
  "scenes/transformer-capacity.js": ["e8c960ab35fc611d", 27972, "shell"],
  "scenes/wire-derating.js": ["eb13bb5e8b167a7d", 39331, "shell"],
  "site.css": ["d74a3f31d0bf9324", 48527, "shell"],
  "site.js": ["eb17070cd39f5efd", 53556, "shell"],
  "worker.mjs": ["5c5007752ba8d176", 4565, "shell"]
 }
};
// ---- END BUILD ----

const RETIRED = false;

// What Pyodide downloads from jsDelivr, with the bytes each one takes on the network (compressed as
// jsDelivr sends it), measured on 2026-12-23. Re-measure when the Pyodide version in worker.mjs changes:
// tests/test_site.py fails until this list names the same version.
const PYODIDE = {
  version: "v314.0.8",
  core: [["pyodide.mjs", 7119], ["pyodide.asm.mjs", 261261], ["pyodide.asm.wasm", 3583716],
    ["python_stdlib.zip", 2506314], ["pyodide-lock.json", 25563]],
  toolkit: [["pydantic-2.12.5-py3-none-any.whl", 455876],
    ["pydantic_core-2.41.5-cp314-cp314-pyemscripten_2026_0_wasm32.whl", 1301566],
    ["typing_extensions-4.15.0-py3-none-any.whl", 44219], ["typing_inspection-0.4.2-py3-none-any.whl", 13748],
    ["annotated_types-0.7.0-py3-none-any.whl", 11444]],
};

const SITE_PREFIX = "fieldcraft-site-";
const CDN_PREFIX = "fieldcraft-pyodide-";
const SITE_CACHE = SITE_PREFIX + (BUILD.version || "none");
const CDN_CACHE = CDN_PREFIX + PYODIDE.version;
const HASH_HEADER = "X-Fieldcraft-Sha";

function scopeUrl() {
  return (self.registration && self.registration.scope) || new URL("./", self.location.href).href;
}

// ---------- which requests are ours ----------

/**
 * What a request is: { kind: "site", path } for a listed file, { kind: "old" } for a file stamped by
 * another version of the site, { kind: "cdn", key } for the pinned Pyodide folder, or null (not ours).
 */
function classify(href, scope = scopeUrl()) {
  let url;
  try { url = new URL(href); } catch { return null; }
  if (BUILD.pyodide && url.href.startsWith(BUILD.pyodide) && !url.search) return { kind: "cdn", key: url.href };
  const base = new URL(scope);
  if (url.origin !== base.origin) return null;
  let path;
  const images = new URL("../assets/spellbook/", base).pathname;
  if (url.pathname.startsWith(base.pathname)) path = url.pathname.slice(base.pathname.length) || "index.html";
  else if (url.pathname.startsWith(images)) path = "../assets/spellbook/" + url.pathname.slice(images.length);
  else return null;
  try { path = decodeURIComponent(path); } catch { return null; }
  if (!BUILD.files || !Object.prototype.hasOwnProperty.call(BUILD.files, path)) return null;
  // A file the pages ask for with ?v=<stamp> and a stamp from another version: an old page, or a new
  // one this worker has not caught up with. Either way its answer would mix two versions.
  const asked = url.searchParams.get("v");
  if (BUILD.stamped[path] && asked !== null && !Object.values(BUILD.stamp).includes(asked)) return { kind: "old" };
  return { kind: "site", path };
}

/** Cache names that belong to an older version and are to be deleted. The bytecode cache is never one. */
function oldCaches(names, siteCache = SITE_CACHE, cdnCache = CDN_CACHE) {
  return names.filter((name) => (name.startsWith(SITE_PREFIX) && name !== siteCache)
    || (name.startsWith(CDN_PREFIX) && name !== cdnCache));
}

function keyFor(path, scope = scopeUrl()) {
  return new URL(path, scope).href;
}

function networkUrl(path, scope = scopeUrl()) {
  const stamp = BUILD.stamped[path] && BUILD.stamp[BUILD.stamped[path]];
  return keyFor(path, scope) + (stamp ? `?v=${stamp}` : "");
}

function cdnEntries(groups) {
  return groups.flatMap((group) => PYODIDE[group].map(([name, bytes]) => ({ url: BUILD.pyodide + name, bytes, group })));
}

// ---------- fetching and checking ----------

class Mismatch extends Error {}

async function sha16(buffer) {
  const digest = new Uint8Array(await crypto.subtle.digest("SHA-256", buffer));
  return Array.from(digest.slice(0, 8), (b) => b.toString(16).padStart(2, "0")).join("");
}

// A site file from the network, kept only if it is byte for byte the file this version lists.
async function fetchVerified(path, mode = "no-cache") {
  const response = await fetch(networkUrl(path), { cache: mode, credentials: "same-origin" });
  if (!response.ok) throw new Error(`${path} answered ${response.status}`);
  const buffer = await response.arrayBuffer();
  const hash = await sha16(buffer);
  if (hash !== BUILD.files[path][0]) {
    if (mode !== "reload") return fetchVerified(path, "reload"); // an old copy in the HTTP cache
    throw new Mismatch(`${path} on the server is not the version this page expects`);
  }
  const headers = new Headers();
  headers.set("Content-Type", response.headers.get("Content-Type") || "application/octet-stream");
  headers.set(HASH_HEADER, hash);
  return new Response(buffer, { status: 200, headers });
}

async function ensureSite(cache, path) {
  const key = keyFor(path);
  if (await cache.match(key)) return false;
  await cache.put(key, await fetchVerified(path));
  return true;
}

async function ensureCdn(cache, url) {
  if (await cache.match(url)) return false;
  const response = await fetch(url, { mode: "cors", credentials: "omit" });
  if (!response.ok || (response.type !== "cors" && response.type !== "basic")) {
    throw new Error(`${url.split("/").pop()} answered ${response.status}`);
  }
  await cache.put(url, response);
  return true;
}

// Files that did not change since an older version are copied over instead of downloaded again.
async function carryOver(cache) {
  for (const name of await caches.keys()) {
    if (!name.startsWith(SITE_PREFIX) || name === SITE_CACHE) continue;
    const old = await caches.open(name);
    for (const [path, [hash]] of Object.entries(BUILD.files)) {
      const key = keyFor(path);
      const hit = await old.match(key);
      if (hit && hit.headers.get(HASH_HEADER) === hash && !(await cache.match(key))) await cache.put(key, hit);
    }
  }
}

function paths(group) {
  return Object.entries(BUILD.files || {}).filter(([, entry]) => !group || entry[2] === group).map(([path]) => path);
}

// ---------- answers ----------

function plainResponse(status, text, type = "text/plain") {
  return new Response(text, { status, headers: { "Content-Type": `${type}; charset=utf-8`, "Cache-Control": "no-store" } });
}

const OFFLINE_PAGE = `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Not saved for offline use · Ohmni Fieldcraft</title><body style="font:17px/1.5 system-ui,sans-serif;max-width:36em;margin:2em auto;padding:0 1em">
<h1 style="font-size:1.4em">This page is not saved on this device yet</h1>
<p>There is no connection, and this page was not saved for offline use. Connect once and open it again, or go back to
<a href="./">the spell book</a>.</p></body></html>`;

const UPDATING_PAGE = `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Updating · Ohmni Fieldcraft</title><body style="font:17px/1.5 system-ui,sans-serif;max-width:36em;margin:2em auto;padding:0 1em">
<h1 style="font-size:1.4em">The spell book is being updated</h1><p>A newer version is on its way to this device. Reload the page in a moment.</p></body></html>`;

async function tellPages(message) {
  for (const client of await self.clients.matchAll({ type: "window" })) client.postMessage(message);
}

async function fromSite(path, navigate) {
  const cache = await caches.open(SITE_CACHE);
  const hit = await cache.match(keyFor(path));
  if (hit) return hit;
  try {
    const fresh = await fetchVerified(path);
    await cache.put(keyFor(path), fresh.clone());
    return fresh;
  } catch (error) {
    if (error instanceof Mismatch) {
      // The server already has a newer site than this worker. Look for the new worker and say so.
      self.registration.update().catch(() => {});
      tellPages({ type: "fieldcraft-update" });
      return plainResponse(503, navigate ? UPDATING_PAGE : "The spell book is being updated. Reload the page in a moment.",
        navigate ? "text/html" : "text/plain");
    }
    return navigate ? plainResponse(503, OFFLINE_PAGE, "text/html") : Response.error();
  }
}

async function fromCdn(request, key, event) {
  const cache = await caches.open(CDN_CACHE);
  const hit = await cache.match(key);
  if (hit) return hit;
  const response = await fetch(request);
  // Only a readable (CORS) answer is kept; an opaque one could hide an error and fill the quota.
  if (response.ok && (response.type === "cors" || response.type === "basic")) {
    event.waitUntil(cache.put(key, response.clone()).catch(() => {}));
  }
  return response;
}

// ---------- what is kept, for the "Keep this for offline use" control ----------

async function status() {
  const site = await caches.open(SITE_CACHE);
  const cdn = await caches.open(CDN_CACHE);
  const groups = { shell: [0, 0], engine: [0, 0], image: [0, 0], core: [0, 0], toolkit: [0, 0] };
  for (const [path, [, bytes, group]] of Object.entries(BUILD.files || {})) {
    const have = Boolean(await site.match(keyFor(path)));
    groups[group][have ? 0 : 1] += bytes;
  }
  for (const item of cdnEntries(["core", "toolkit"])) {
    const have = Boolean(await cdn.match(item.url));
    groups[item.group][have ? 0 : 1] += item.bytes;
  }
  const missing = (...names) => names.reduce((sum, name) => sum + groups[name][1], 0);
  return {
    version: BUILD.version,
    engineCards: missing("shell", "engine", "core") === 0,
    toolkitCards: missing("shell", "engine", "core", "toolkit") === 0,
    pictures: missing("image") === 0,
    missingBytes: missing("shell", "engine", "image", "core", "toolkit"),
    keptBytes: Object.values(groups).reduce((sum, [kept]) => sum + kept, 0),
  };
}

// After a card run: save what it used (on a first visit the card's Python started before this worker
// took over, so its downloads were not seen here) and, unless the browser asks to save data, the little
// that the other cards need on top: the toolkit cards' input checker (about 1.8 MB) and the card
// pictures. That is what makes every card open and calculate offline after one run.
async function keepUsed(kind, everything) {
  const site = await caches.open(SITE_CACHE);
  const cdn = await caches.open(CDN_CACHE);
  const sitePaths = everything ? paths() : [...paths("shell"), ...paths("engine")];
  for (const path of sitePaths) await ensureSite(site, path).catch(() => {});
  for (const item of cdnEntries(everything || kind === "toolkit" ? ["core", "toolkit"] : ["core"])) {
    await ensureCdn(cdn, item.url).catch(() => {});
  }
}

async function keepAll(client) {
  const site = await caches.open(SITE_CACHE);
  const cdn = await caches.open(CDN_CACHE);
  const jobs = [];
  for (const path of paths()) if (!(await site.match(keyFor(path)))) jobs.push({ bytes: BUILD.files[path][1], run: () => ensureSite(site, path) });
  for (const item of cdnEntries(["core", "toolkit"])) if (!(await cdn.match(item.url))) jobs.push({ bytes: item.bytes, run: () => ensureCdn(cdn, item.url) });
  const total = jobs.reduce((sum, job) => sum + job.bytes, 0);
  let done = 0;
  const say = (message) => client && client.postMessage(message);
  try {
    for (const job of jobs) {
      await job.run();
      done += job.bytes;
      say({ type: "fieldcraft-keep", done, total });
    }
    say({ type: "fieldcraft-kept", ok: true, status: await status() });
  } catch (error) {
    say({ type: "fieldcraft-kept", ok: false, message: String(error.message || error), status: await status() });
  }
}

// ---------- the worker's life ----------

self.addEventListener("install", (event) => {
  event.waitUntil((async () => {
    if (!RETIRED) {
      const cache = await caches.open(SITE_CACHE);
      await carryOver(cache);
      await Promise.all(paths("shell").map((path) => ensureSite(cache, path)));
    }
    await self.skipWaiting();
  })());
});

self.addEventListener("activate", (event) => {
  event.waitUntil((async () => {
    const names = await caches.keys();
    const doomed = RETIRED ? names.filter((n) => n.startsWith(SITE_PREFIX) || n.startsWith(CDN_PREFIX)) : oldCaches(names);
    await Promise.all(doomed.map((name) => caches.delete(name)));
    if (RETIRED) {
      await self.registration.unregister();
      return;
    }
    await self.clients.claim();
  })());
});

self.addEventListener("fetch", (event) => {
  const request = event.request;
  if (RETIRED || request.method !== "GET") return;
  const where = classify(request.url);
  if (!where) return;
  if (where.kind === "old") {
    tellPages({ type: "fieldcraft-update" });
    event.respondWith(plainResponse(409, "This page and the saved spell book are from different versions. Reload the page."));
  } else if (where.kind === "cdn") event.respondWith(fromCdn(request, where.key, event));
  else event.respondWith(fromSite(where.path, request.mode === "navigate"));
});

self.addEventListener("message", (event) => {
  const message = event.data || {};
  const reply = event.ports && event.ports[0];
  if (message.type === "status" && reply) event.waitUntil(status().then((s) => reply.postMessage(s)));
  else if (message.type === "keep") event.waitUntil(keepAll(event.source));
  else if (message.type === "used") event.waitUntil(keepUsed(message.kind, message.everything !== false));
  else if (message.type === "forget") {
    event.waitUntil(Promise.all([caches.delete(SITE_CACHE), caches.delete(CDN_CACHE)])
      .then(() => status()).then((s) => reply && reply.postMessage(s)));
  }
});
