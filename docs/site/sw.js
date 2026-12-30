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
 "version": "835d2b7e44b157a7",
 "pyodide": "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/",
 "stamp": {"assets": "959b639890ed106a", "bundle": "8a5406fe2c159585", "first:commercial-addition": "4a369ae698612a48", "first:commercial-service-study": "e264b54f8b40629e", "first:conduit-fill": "8f5e12d3c720e28c", "first:ess-backup": "4913dbcc09d86b22", "first:ess-interconnection": "583e9813c7dae230", "first:ev-branch-circuit": "f7962f4dae89cf89", "first:ev-fleet-demand": "20d9f3929a426550", "first:ev-service-capacity": "3474e0254d816866", "first:fault-current": "7650e64b53c1b96a", "first:load-study": "9eeb55e9bfd51968", "first:matching-bend": "2465bcceb6753450", "first:motor-circuit": "3e967636ccd2ea12", "first:motor-start": "5f9cb29edc186a28", "first:pv-circuit": "ebc684b96e0bc6da", "first:pv-interconnection": "6180eeeb511094ed", "first:pv-string-voltage": "c9d3e9cddb7651a3", "first:transformer-capacity": "ab3d9a286112a78f", "first:wire-derating": "e0260e9a3be1c4d4"},
 "stamped": {"site.css": "assets", "site.js": "assets", "worker.mjs": "assets", "home.js": "assets", "py/fieldcraft.zip": "bundle", "py/bridge.py": "bundle", "guides/commercial-addition.js": "assets", "guides/commercial-service-study.js": "assets", "guides/conduit-fill.js": "assets", "guides/ess-backup.js": "assets", "guides/ess-interconnection.js": "assets", "guides/ev-branch-circuit.js": "assets", "guides/ev-fleet-demand.js": "assets", "guides/ev-service-capacity.js": "assets", "guides/fault-current.js": "assets", "guides/load-study.js": "assets", "guides/matching-bend.js": "assets", "guides/motor-circuit.js": "assets", "guides/motor-start.js": "assets", "guides/pv-circuit.js": "assets", "guides/pv-interconnection.js": "assets", "guides/pv-string-voltage.js": "assets", "guides/transformer-capacity.js": "assets", "guides/wire-derating.js": "assets", "kit/guide.js": "assets", "kit/instrument.js": "assets", "kit/live.js": "assets", "kit/offline.js": "assets", "kit/qr.js": "assets", "kit/questions.js": "assets", "kit/share.js": "assets", "kit/sheet.css": "assets", "kit/sheet.js": "assets", "kit/stage.js": "assets", "kit/thumb.js": "assets", "path/app.js": "assets", "path/battery.js": "assets", "path/battery.json": "assets", "path/building.css": "assets", "path/building.js": "assets", "path/chargers.js": "assets", "path/chargers.json": "assets", "path/cutaway.js": "assets", "path/el.js": "assets", "path/fan.js": "assets", "path/fan.json": "assets", "path/job.js": "assets", "path/jobs.js": "assets", "path/lessons.json": "assets", "path/panel.js": "assets", "path/panel.json": "assets", "path/path.css": "assets", "path/scene.js": "assets", "path/service.js": "assets", "path/service.json": "assets", "path/solar.js": "assets", "path/solar.json": "assets", "scenes/commercial-addition.js": "assets", "scenes/commercial-service-study.js": "assets", "scenes/conduit-fill.js": "assets", "scenes/ess-backup.js": "assets", "scenes/ess-interconnection.js": "assets", "scenes/ev-branch-circuit.js": "assets", "scenes/ev-fleet-demand.js": "assets", "scenes/ev-service-capacity.js": "assets", "scenes/fault-current.js": "assets", "scenes/load-study.js": "assets", "scenes/matching-bend.js": "assets", "scenes/motor-circuit.js": "assets", "scenes/motor-start.js": "assets", "scenes/pv-circuit.js": "assets", "scenes/pv-interconnection.js": "assets", "scenes/pv-string-voltage.js": "assets", "scenes/transformer-capacity.js": "assets", "scenes/wire-derating.js": "assets", "py/first/commercial-addition.json": "first:commercial-addition", "py/first/commercial-service-study.json": "first:commercial-service-study", "py/first/conduit-fill.json": "first:conduit-fill", "py/first/ess-backup.json": "first:ess-backup", "py/first/ess-interconnection.json": "first:ess-interconnection", "py/first/ev-branch-circuit.json": "first:ev-branch-circuit", "py/first/ev-fleet-demand.json": "first:ev-fleet-demand", "py/first/ev-service-capacity.json": "first:ev-service-capacity", "py/first/fault-current.json": "first:fault-current", "py/first/load-study.json": "first:load-study", "py/first/matching-bend.json": "first:matching-bend", "py/first/motor-circuit.json": "first:motor-circuit", "py/first/motor-start.json": "first:motor-start", "py/first/pv-circuit.json": "first:pv-circuit", "py/first/pv-interconnection.json": "first:pv-interconnection", "py/first/pv-string-voltage.json": "first:pv-string-voltage", "py/first/transformer-capacity.json": "first:transformer-capacity", "py/first/wire-derating.json": "first:wire-derating"},
 "files": {
  "../assets/spellbook/adding-a-motor.svg": ["1009de3088761ec7", 5875, "image"],
  "../assets/spellbook/conduit-fill.svg": ["5764b68a2cf36ee2", 4576, "image"],
  "../assets/spellbook/ess-backup.svg": ["c11d4f2c06fc816d", 4936, "image"],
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
  "card.html": ["326f1aca126fee61", 6543, "shell"],
  "cards.json": ["f21fce08ea8fb142", 10818, "shell"],
  "choices.json": ["d63686d459c77c0e", 2606, "shell"],
  "fonts/inter-latin-wght.woff2": ["c940764593d0fe5d", 48432, "shell"],
  "fonts/space-grotesk-latin-wght.woff2": ["a0d054c4af557de2", 22320, "shell"],
  "guides/commercial-addition.js": ["08a099165f78c7d9", 18187, "shell"],
  "guides/commercial-service-study.js": ["b4a174ca2e56cd9e", 24056, "shell"],
  "guides/conduit-fill.js": ["f3b062cdc39ce8d1", 11512, "shell"],
  "guides/ess-backup.js": ["cbf99628be91eaa8", 22272, "shell"],
  "guides/ess-interconnection.js": ["21b35147950be95d", 11527, "shell"],
  "guides/ev-branch-circuit.js": ["51e2be4651ac26a2", 16012, "shell"],
  "guides/ev-fleet-demand.js": ["0b0eddb9da59424c", 19805, "shell"],
  "guides/ev-service-capacity.js": ["9f1e8edffaa0b872", 23299, "shell"],
  "guides/fault-current.js": ["48b28d69a6ad21f0", 14520, "shell"],
  "guides/load-study.js": ["0202904eeceaf8a7", 20607, "shell"],
  "guides/matching-bend.js": ["8988ebe713a94683", 23842, "shell"],
  "guides/motor-circuit.js": ["cb982728a94845b4", 21951, "shell"],
  "guides/motor-start.js": ["838f96858a233ac0", 16107, "shell"],
  "guides/pv-circuit.js": ["b8461def7f6bb671", 21695, "shell"],
  "guides/pv-interconnection.js": ["24bf4e901e9bd604", 18393, "shell"],
  "guides/pv-string-voltage.js": ["b5f69b5b0d551e31", 17987, "shell"],
  "guides/transformer-capacity.js": ["d06f3e3e00ac56d0", 14714, "shell"],
  "guides/wire-derating.js": ["fd766c3b35e6cff7", 21497, "shell"],
  "home.js": ["9ccaab993bde800e", 8547, "shell"],
  "icon.svg": ["f9e6f41f7e050fce", 372, "shell"],
  "index.html": ["f1c5bb2a2e6c734d", 7183, "shell"],
  "kit/guide.js": ["2fea5580c9f64c27", 34249, "shell"],
  "kit/instrument.js": ["dc397d517117b6a9", 81174, "shell"],
  "kit/live.js": ["527817110d00e51f", 9528, "shell"],
  "kit/offline.js": ["9ab11ef2aa42abe0", 10878, "shell"],
  "kit/qr.js": ["4bbb67e30e1c5416", 6485, "shell"],
  "kit/questions.js": ["0309f92e4ff73690", 3153, "shell"],
  "kit/share.js": ["413834c94d6856a8", 15287, "shell"],
  "kit/sheet.css": ["15b5fd9202e38aad", 9783, "shell"],
  "kit/sheet.js": ["36cf12f855dbf6c5", 33543, "shell"],
  "kit/stage.js": ["0e880a82fe76eede", 58216, "shell"],
  "kit/thumb.js": ["6f834598be9f330a", 7047, "shell"],
  "path/app.js": ["6122ca9dff432de6", 8954, "shell"],
  "path/battery.js": ["e7fe46adb5a0e25d", 8334, "shell"],
  "path/battery.json": ["35ca6e8fcb1894ef", 54868, "shell"],
  "path/building.css": ["d08da96d6a4cb0b0", 7221, "shell"],
  "path/building.js": ["c313a9ecbed959cb", 17897, "shell"],
  "path/chargers.js": ["5d4483118596445f", 10050, "shell"],
  "path/chargers.json": ["92862b3585c1f6ea", 112233, "shell"],
  "path/cutaway.js": ["73837b8ed028fd44", 23256, "shell"],
  "path/el.js": ["10420a17e0924521", 677, "shell"],
  "path/fan.js": ["1200cdc9faec26f5", 15227, "shell"],
  "path/fan.json": ["2fb113927ceedd94", 115142, "shell"],
  "path/job.js": ["706af367ed90edd1", 16413, "shell"],
  "path/jobs.js": ["631e57558b050c1d", 4008, "shell"],
  "path/lessons.json": ["4911aa1617dffa27", 113234, "shell"],
  "path/panel.js": ["4b934fbcc71fe215", 12478, "shell"],
  "path/panel.json": ["6f1806782b5fc937", 74179, "shell"],
  "path/path.css": ["3983b082c092d2bf", 12106, "shell"],
  "path/scene.js": ["e949c15bdd5dee40", 14094, "shell"],
  "path/service.js": ["b600b48a69824659", 8165, "shell"],
  "path/service.json": ["2305183093b8b0a7", 74018, "shell"],
  "path/solar.js": ["bf9396f307908400", 10361, "shell"],
  "path/solar.json": ["0d0642e8b6bdf6bb", 90511, "shell"],
  "py/bridge.py": ["1d4a953fdb3969b2", 4035, "shell"],
  "py/fieldcraft.zip": ["a12e7a8af7ba0106", 988717, "engine"],
  "py/first/commercial-addition.json": ["4a369ae698612a48", 11722, "shell"],
  "py/first/commercial-service-study.json": ["e264b54f8b40629e", 18955, "shell"],
  "py/first/conduit-fill.json": ["8f5e12d3c720e28c", 13372, "shell"],
  "py/first/ess-backup.json": ["4913dbcc09d86b22", 21243, "shell"],
  "py/first/ess-interconnection.json": ["583e9813c7dae230", 18566, "shell"],
  "py/first/ev-branch-circuit.json": ["f7962f4dae89cf89", 14189, "shell"],
  "py/first/ev-fleet-demand.json": ["20d9f3929a426550", 29207, "shell"],
  "py/first/ev-service-capacity.json": ["3474e0254d816866", 211316, "shell"],
  "py/first/fault-current.json": ["7650e64b53c1b96a", 34546, "shell"],
  "py/first/load-study.json": ["9eeb55e9bfd51968", 23976, "shell"],
  "py/first/matching-bend.json": ["2465bcceb6753450", 45771, "shell"],
  "py/first/motor-circuit.json": ["3e967636ccd2ea12", 23344, "shell"],
  "py/first/motor-start.json": ["5f9cb29edc186a28", 3476, "shell"],
  "py/first/pv-circuit.json": ["ebc684b96e0bc6da", 16122, "shell"],
  "py/first/pv-interconnection.json": ["6180eeeb511094ed", 19929, "shell"],
  "py/first/pv-string-voltage.json": ["c9d3e9cddb7651a3", 22040, "shell"],
  "py/first/transformer-capacity.json": ["ab3d9a286112a78f", 6191, "shell"],
  "py/first/wire-derating.json": ["e0260e9a3be1c4d4", 15743, "shell"],
  "py/manifest.json": ["b6aa26ed7fbb4181", 269209, "shell"],
  "scenes/commercial-addition.js": ["fe4ccfc6153bea48", 35214, "shell"],
  "scenes/commercial-service-study.js": ["f332ddd09f8f85b7", 45734, "shell"],
  "scenes/conduit-fill.js": ["611d738b2141f089", 28642, "shell"],
  "scenes/ess-backup.js": ["340f3a538336d200", 52944, "shell"],
  "scenes/ess-interconnection.js": ["b7ffcf69a9db293d", 43114, "shell"],
  "scenes/ev-branch-circuit.js": ["e3eb7e7518847219", 45810, "shell"],
  "scenes/ev-fleet-demand.js": ["80d54dd6fa3976e3", 51275, "shell"],
  "scenes/ev-service-capacity.js": ["3e592ca7f65b5bb1", 50449, "shell"],
  "scenes/fault-current.js": ["d53e28e9f0273ee3", 40254, "shell"],
  "scenes/load-study.js": ["fa86f1d3bddad6f0", 32610, "shell"],
  "scenes/matching-bend.js": ["2b0c7184b8ef1015", 77120, "shell"],
  "scenes/motor-circuit.js": ["872d8facf8e7a7f3", 36431, "shell"],
  "scenes/motor-start.js": ["576bd5575c231037", 22197, "shell"],
  "scenes/pv-circuit.js": ["73f3b5a6fea01b78", 50480, "shell"],
  "scenes/pv-interconnection.js": ["f718f217e50d1c9a", 53205, "shell"],
  "scenes/pv-string-voltage.js": ["e8a8335298101f3d", 54089, "shell"],
  "scenes/transformer-capacity.js": ["0f3eeef326920346", 28814, "shell"],
  "scenes/wire-derating.js": ["19a2046f69259d47", 44235, "shell"],
  "site.css": ["ecaa86e1890b596c", 69088, "shell"],
  "site.js": ["38034ab8e8251f42", 54999, "shell"],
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
