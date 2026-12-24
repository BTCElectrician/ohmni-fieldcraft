// Runs Python off the page's main thread, so the page stays smooth while it loads.
// Pyodide (Python compiled for the browser) comes from the jsDelivr CDN. The calculators come
// from this site's own py/fieldcraft.zip, built from the repository by ops/build_site.py.
import { loadPyodide } from "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs";

const HOME = "/home/pyodide/fieldcraft";
let ready = null;
// Python starts loading the moment this script runs, before the page has said which card it is: the page
// creates this worker early (site.js) while it is still fetching its own data.
let python = loadPyodide();
python.catch(() => {});
let toolkit = null;

function say(stage) {
  self.postMessage({ type: "progress", stage, ms: Math.round(performance.now()) });
}

async function fetchOk(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`Could not download ${url} (${response.status}).`);
  return response;
}

// Python compiles the calculators on first use. Keeping its compiled files in the browser's cache
// storage, keyed to this exact bundle and Python build, lets a return visit skip that work.
let cacheKey = null;
let cachedCount = 0;

async function restoreBytecode(py, ns, bundle) {
  try {
    cacheKey = new Request(`bytecode/${bundle}/${py.version}.zip`, { method: "GET" });
    const hit = await (await caches.open("fieldcraft-bytecode")).match(cacheKey);
    if (!hit) return;
    py.unpackArchive(await hit.arrayBuffer(), "zip", { extractDir: HOME });
    cachedCount = ns.get("bytecode_count")(HOME);
  } catch {
    // No cache storage in this browser: Python compiles as usual.
  }
}

async function saveBytecode(py, ns) {
  try {
    if (!cacheKey || ns.get("bytecode_count")(HOME) <= cachedCount) return;
    const data = ns.get("bytecode_zip")(HOME);
    const bytes = data.toJs();
    data.destroy();
    const cache = await caches.open("fieldcraft-bytecode");
    for (const old of await cache.keys()) if (old.url !== cacheKey.url) await cache.delete(old);
    await cache.put(cacheKey, new Response(bytes, { headers: { "Content-Type": "application/zip" } }));
    cachedCount = ns.get("bytecode_count")(HOME);
  } catch {
    // Saving is only a speed-up; the page works without it.
  }
}

function start(bundle) {
  ready ??= (async () => {
    // Each stage is posted with the worker's clock, so the page can show (and a maintainer can time)
    // where the start-up goes: python, engine (downloaded), unpacked, bytecode, import, imported.
    say("python");
    const zipping = Promise.all([
      fetchOk(`py/fieldcraft.zip?v=${bundle}`).then((r) => r.arrayBuffer()),
      fetchOk(`py/bridge.py?v=${bundle}`).then((r) => r.text()),
    ]);
    zipping.catch(() => {});
    const py = await (python ??= loadPyodide());
    say("engine");
    const [zip, bridge] = await zipping;
    py.unpackArchive(zip, "zip", { extractDir: HOME });
    say("unpacked");
    const ns = py.globals.get("dict")();
    py.runPython(`import sys\nsys.dont_write_bytecode = False\nsys.path.insert(0, "${HOME}")\n${bridge}`, { globals: ns });
    ns.get("settle_sources")(HOME);
    await restoreBytecode(py, ns, bundle);
    say("bytecode");
    say("import");
    py.runPython("import ohmni_calc", { globals: ns });
    say("imported");
    return { py, ns };
  })();
  return ready;
}

function loadToolkit(py, ns) {
  // The older toolkit tools validate input with pydantic, a separate download only they need.
  toolkit ??= (async () => {
    say("toolkit");
    await py.loadPackage("pydantic");
    say("toolkit_import");
    py.runPython("import ohmni_fieldcraft.services.tools", { globals: ns });
  })();
  return toolkit;
}

self.onmessage = async (event) => {
  const msg = event.data;
  try {
    const { py, ns } = await start(msg.bundle);
    if (msg.kind === "toolkit") await loadToolkit(py, ns);
    if (msg.type === "init") {
      self.postMessage({ type: "ready", ms: Math.round(performance.now()) });
      await saveBytecode(py, ns);
      return;
    }
    const runTool = ns.get("run_tool");
    const text = runTool(msg.kind, msg.name, JSON.stringify(msg.inputs));
    runTool.destroy();
    self.postMessage({ type: "result", id: msg.id, result: JSON.parse(text) });
  } catch (error) {
    if (msg.type === "init") {
      ready = null; // let the page try again
      toolkit = null;
      python = null;
    }
    self.postMessage({ type: msg.type === "init" ? "failed" : "result", id: msg.id,
      error: String(error && error.message ? error.message : error) });
  }
};
