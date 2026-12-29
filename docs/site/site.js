// The spell book pages. Presentation only: every number comes from the repository's own
// calculators running in worker.mjs. Nothing here computes an electrical result.
(function () {
  "use strict";

  const REPO = "https://github.com/BTCElectrician/ohmni-fieldcraft/blob/main/";
  const IMAGES = "../assets/spellbook/";
  const HIDDEN_ANSWER_KEYS = ["method_id", "commercial_service_study_input"];
  const UNITS = { v: "V", a: "A", kva: "kVA", kw: "kW", kwh: "kWh", va: "VA", percent: "%", pct: "%", ft: "ft", in: "in",
    c: "°C", f: "°F", lbf: "lbf", lb: "lb", deg: "degrees", hp: "hp", amps: "A", volts: "V", fc: "fc", kvah: "kVAh", in2: "in²",
    minutes: "min", hours: "h", seconds: "s" };
  // Input names whose plain reading leaves out what they are or their unit, in the form and on the sheet.
  const NAMES = { terminals_name: "Gear at the transformer terminals", terminals_rating: "Interrupting rating at the terminals (A)",
    terminals_device_type: "Device type at the terminals", interrupting_rating: "Interrupting rating (A)",
    percent_impedance: "Impedance (%)", nameplate_fla: "Nameplate FLA (A)", volts: "Voltage (V)", amps: "Current (A)",
    lra: "Locked-rotor current (A)", min_amps_per_charger: "Least current per charger (A)", angle: "Angle (degrees)",
    sets: "Parallel sets", phase_amps: "Phase currents (A)" };
  // How unit words and trade abbreviations are written, wherever they fall in a label.
  const WORDS = { kw: "kW", kwh: "kWh", kva: "kVA", kvah: "kVAh", kvar: "kVAR", va: "VA", kv: "kV", lra: "LRA",
    fla: "FLA", ocpd: "OCPD", mppt: "MPPT", pcs: "PCS", evse: "EVSE", ev: "EV", pv: "PV", ess: "ESS", isc: "Isc",
    voc: "Voc", vmp: "Vmp", imp: "Imp", awg: "AWG", kcmil: "kcmil", ac: "AC", dc: "DC", nec: "NEC", gfci: "GFCI",
    gfpe: "GFPE", sccr: "SCCR", aic: "AIC", ccc: "current-carrying conductors", pf: "PF", id: "ID", od: "OD",
    emt: "EMT", hp: "HP", imc: "IMC", pvc: "PVC", thhn: "THHN", thwn: "THWN", xhhw: "XHHW", ups: "UPS", hvac: "HVAC",
    mdp: "MDP", msb: "MSB", xr: "X/R", coeff: "coefficient", ll: "line-to-line", ln: "line-to-neutral", mca: "MCA", mocp: "MOCP",
    "60c": "60°C", "75c": "75°C", "90c": "90°C" };
  // Code sections an input name runs together (ordinary_43024_... is 430.24), written as the code book does.
  const SECTIONS = { "11014c": "110.14(C)", "2205c": "220.5(C)", "22043": "220.43", "22061a": "220.61(A)",
    "22061b2": "220.61(B)(2)", "22061c": "220.61(C)", "23079d": "230.79(D)", "23090a": "230.90(A)", "2403": "240.3",
    "2404": "240.4", "2404b": "240.4(B)", "2406a": "240.6(A)", "31014": "310.14", "4306": "430.6", "43024": "430.24",
    "430122d": "430.122(D)" };

  // On a card page the calculator's worker starts now, while the page still fetches its card list and
  // manifest, so Python downloads and starts meanwhile. It carries this script's own deploy stamp; the
  // page hands it to connect() only when the manifest names the same deploy, and ends it otherwise.
  const script = typeof document !== "undefined" ? document.currentScript : null;
  const ownStamp = script ? new URL(script.src, location.href).searchParams.get("v") : null;
  let early = null;
  let earlyFailed = false;   // it can fail (Python's site blocked) before connect() is listening
  if (ownStamp && /\/card\.html$/.test(location.pathname) && typeof Worker === "function" && "noModule" in HTMLScriptElement.prototype) {
    try { early = new Worker(new URL(`worker.mjs?v=${ownStamp}`, script.src), { type: "module" }); early.onerror = () => { earlyFailed = true; }; } catch { early = null; }
  }
  function takeEarly(assets) {
    const worker = early;
    early = null;
    // One that already failed is not handed over: connect() starts another, and says why if that fails too.
    if (worker && assets === ownStamp && !earlyFailed) return worker;
    if (worker) worker.terminate();
    return null;
  }

  // ---------- small helpers ----------

  function el(tag, attrs, ...children) {
    const node = document.createElement(tag);
    for (const [key, value] of Object.entries(attrs || {})) {
      if (value === undefined || value === null || value === false) continue;
      if (key === "class") node.className = value;
      else if (key === "text") node.textContent = value;
      else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
      else node.setAttribute(key, value === true ? "" : value);
    }
    for (const child of children.flat()) {
      if (child === null || child === undefined || child === false) continue;
      node.append(child instanceof Node ? child : document.createTextNode(String(child)));
    }
    return node;
  }

  async function getJson(url) {
    const response = await fetch(url, { cache: "no-cache" });
    if (!response.ok) throw new Error(`Could not load ${url} (${response.status}).`);
    return response.json();
  }

  function label(key) {
    if (Object.hasOwn(NAMES, key)) return NAMES[key];
    // A plain word the engine writes in capitals for emphasis, such as FAILED, reads as a label.
    if (/^[A-Z]{4,}$/.test(String(key)) && !WORDS[String(key).toLowerCase()]) return key.charAt(0) + key.slice(1).toLowerCase();
    let raw = String(key).replace(/(^|_)x_r(?=_|$)/, "$1xr").replace(/(^|_)220_47(?=_|$)/, "$1220.47");
    let unit = "";
    const per = raw.match(/^(.+)_pct_per_c$/); // a temperature coefficient
    if (per) { raw = per[1]; unit = "% per °C"; }
    const parts = raw.split("_");
    if (!unit && parts.length === 1 && ["kva", "kw", "va", "kwh"].includes(parts[0])) return UNITS[parts[0]];
    const last = parts[parts.length - 1];
    const letterName = last.length === 1 && ["phase", "end", "start", "side", "point", "leg"].includes(parts[parts.length - 2]);
    if (!unit && parts.length > 1 && UNITS[last] && !letterName) unit = UNITS[parts.pop()];
    const words = parts.map((w) => WORDS[w] || SECTIONS[w] || w);
    if (letterName) words[words.length - 1] = last.toUpperCase(); // phase_a -> Phase A
    // A plain word or phrase starts with a capital; a unit such as kWh keeps its own case.
    if (words[0] === words[0].toLowerCase()) words[0] = words[0].charAt(0).toUpperCase() + words[0].slice(1);
    const text = words.join(" ").replace(/\b(line|phase) to (line|neutral|ground)\b/gi, "$1-to-$2");
    return unit ? `${text} (${unit})` : text;
  }

  // How a menu word reads when the engine's own word is a short code.
  const SHOWN = { cu: "copper", al: "aluminum" };

  function cardUrl(card) {
    return `card.html?card=${encodeURIComponent(card.number)}`;
  }

  function loadData() {
    return Promise.all([getJson("cards.json"), getJson("py/manifest.json")]);
  }

  // One row of a list, named as the form names it: "Loads" -> "Load 1", "Boundaries" -> "Boundary 1".
  function singular(text) {
    return text.replace(/ies$/, "y").replace(/([^s])s$/, "$1");
  }

  // An input path such as sources[0].kind, written the way the form shows it.
  function pathLabel(path) {
    const out = [];
    for (const part of path.split(".")) {
      const m = part.match(/^([a-z][a-z0-9_]*)\[(\d+)\]$/);
      if (m) out.push(`${singular(label(m[1]))} ${Number(m[2]) + 1}`);
      else if (/^\d+$/.test(part) && out.length) out[out.length - 1] = `${singular(out[out.length - 1])} ${Number(part) + 1}`;
      else out.push(label(part));
    }
    return out.join(" › ");
  }

  const PATH = "[a-z][a-z0-9_]*(?:\\[\\d+\\])?(?:\\.[a-zA-Z][a-z0-9_]*(?:\\[\\d+\\])?)*";
  const SNAKE = "[a-z][a-z0-9]*(?:_[a-z0-9]+)+(?:\\[\\d+\\])?(?:\\.[a-zA-Z][a-z0-9_]*(?:\\[\\d+\\])?)*";
  const MEASURED = /_(in|ft|a|amps|v|volts|kw|kva|kwh|va|pct|percent|c|f|hp)$/;

  // A replacement word keeps the case of the word it replaces, so "..., and ask for" stays lower case.
  const sameCase = (original, word) => (/^[a-z]/.test(original) ? word.charAt(0).toLowerCase() : word.charAt(0).toUpperCase()) + word.slice(1);
  const BACK = "(it|them|that|this|the [a-z ]+?) back(?: to (?:them|the user))?";

  // The calculators' messages are written for an agent at a command line, and the older toolkit tools
  // report in their input checker's own words. On the web, name the boxes as the form shows them, drop the
  // lines meant only for the agent (ask the user, read it back) and say the checker's words plainly.
  // `known` holds the input names anywhere in the form.
  function plain(message, known) {
    const isKnown = (key) => !known || /[.[]/.test(key) || known.has(key) || MEASURED.test(key);
    let text = String(message)
      .replace(/^([a-z][a-z0-9_]*(?:\.[a-zA-Z0-9_]+)*): Field required\.?$/, (_, path) => `Missing input: “${pathLabel(path)}”.`)
      .replace(/\bString should match pattern '\^\(\?:0\|\[1-9\][^']*'/g,
        "Write a plain number, such as 175 or 0.25, with no units, commas, minus sign or exponent")
      .replace(/\bInput should be a valid integer(?:, unable to parse [^.]*)?/g, "Write a whole number")
      .replace(/\bList should have at least 1 item after validation, not 0\b/g, "Give at least one")
      .replace(/\b(?:Value error|Assertion failed), /g, "")
      .replace(/\s*(See|Compare it to|Check the names against|compare the names and shapes to|Run):?\s*python3? -m ohmni_calc[^.]*\.?/gi, "")
      .replace(/\s*Run `fieldcraft tools`[^.]*\.?/g, "")
      .replace(/\s*Ask the user for (it|them)\.?/gi, "")
      .replace(/\s*Do not guess:\s*(\w)/gi, (_, c) => ` ${c.toUpperCase()}`)
      .replace(/\s*Do not guess\.?/gi, "")
      .replace(/\bThis input is in ([a-z]+)\./g, (_, unit) => `This input is in ${WORDS[unit] || unit}.`)
      .replace(/\b(Read) (it|them|that|this) back (off|from)\b/gi, "$1 $2 $3")
      .replace(new RegExp(`\\b(Read) ${BACK},? and ask for\\b`, "gi"), (_, r, what) => `${sameCase(r, "Check")} ${what} and give`)
      .replace(new RegExp(`\\b(Read) (?:it|them|that|this|the [a-z ]+?) back(?: to (?:them|the user))?,? and ask (how|which|whether|if|what|whose|when|where|who)\\b`, "gi"),
        (_, r, w) => `${sameCase(r, "Check")} ${w}`)
      .replace(new RegExp(`\\b(Read) ${BACK}(?:,? and ask)?\\b(\\.?)`, "gi"), (_, r, what, stop) => `${sameCase(r, "Check")} ${what}${stop}`)
      .replace(/\bAsk the user:\s*(\w)/gi, (_, c) => c.toUpperCase())
      // "Ask the user to read the plate" is just "Read the plate"; "Ask the user; it is on the plate" drops the ask.
      .replace(/\b(Ask) (?:the user|them)(?: to|[;,]? and|;)\s+(\w)/gi, (_, a, c) => sameCase(a, c))
      .replace(/\b(Ask) (?:the user|them), or\b/gi, (_, a) => `${sameCase(a, "Check")} it, or`)
      .replace(/\b(Ask) (?:the user |them )?first\b/gi, (_, a) => `${sameCase(a, "Check")} first`)
      .replace(/\b(Ask) (?:the user |them )?(whether|which|if|what|whose|when|where|who|how|for|about)\b/gi,
        (_, a, w) => (w.toLowerCase() === "for" ? sameCase(a, "Give") : `${sameCase(a, "Check")} ${w.toLowerCase()}`))
      // "Ask the existing pipe's trade size" asks for a value: on the page, give it.
      .replace(/\b(Ask) (?!the user\b)(the|that|this|each|a|an) /g, (_, a, w) => `${sameCase(a, "Give")} ${w} `)
      .replace(/\b(confirm|check) (?:it |that |this )?with (?:them|the user)\b/gi, "$1 it")
      // "they" here is the person at the keyboard: "the voltage they are running", "whether they meant 0.85".
      .replace(/\bthey (meant|mean|probably means?|want|bend|are running|said|only have|have(?= the\b|[.,;:?!]|$))/g,
        (_, verb) => `you ${verb.replace(/^probably means$/, "probably mean")}`)
      .replace(/(^|\s)Ask(?: the user| them)?\.(?=\s|$)/g, "$1")
      .replace(/\b[Tt]ell the user\b/g, "Note")
      .replace(/\bthe user's\b/gi, "your")
      .replace(/\bthe user\b/gi, "you")
      .replace(/\.\./g, ".")
      .replace(/^([a-z][a-z0-9_]*(?:\.[a-z0-9_]+)*): /, (_, path) => `${pathLabel(path)}: `);
    text = text
      .replace(new RegExp(`\\b(${SNAKE})=([\\w-]+)`, "g"), (_, key, value) => `“${pathLabel(key)}” set to ${value.replace(/_/g, " ")}`)
      .replace(new RegExp(`Input '(${PATH})'`, "g"), (_, key) => `“${pathLabel(key)}”`)
      .replace(new RegExp(`Missing input: (${PATH})`, "g"), (_, key) => `Missing input: “${pathLabel(key)}”`)
      .replace(new RegExp(`'(${SNAKE})'`, "g"), (_, key) => `“${pathLabel(key)}”`)
      // A coded word that is not a box, such as size_from_load, reads as words.
      .replace(new RegExp(`(?<![“\\w])(${SNAKE})(?![\\w”])`, "g"), (key) => (isKnown(key) ? `“${pathLabel(key)}”` : key.replace(/_/g, " ")));
    text = text.replace(/\s{2,}/g, " ").replace(/\s+([.,;:])/g, "$1").trim().replace(/^\w/, (c) => c.toUpperCase());
    return /[\w)]$/.test(text) ? `${text}.` : text;
  }

  // Top-level inputs a message names, so the page can offer a box for one the form does not show.
  function namedInputs(message) {
    const found = new Set();
    // A name right after a dot is part of a longer path (load.voltage_v), an input inside a row, not a top one.
    const pattern = new RegExp(`(?:Input '|Missing input: )(${PATH})|(?<![\\w'=.])(${SNAKE})(?![\\w'=])`, "g");
    for (const m of String(message).matchAll(pattern)) {
      const key = m[1] || m[2];
      const quoted = Boolean(m[1]);
      const measured = MEASURED.test(key);
      if (!/[.[]/.test(key) && !key.endsWith("_path") && (quoted || measured)) found.add(key);
    }
    return [...found];
  }

  // Every input name in an example, at any depth: the names a message may use for a box on the form.
  function inputNames(value, out) {
    if (Array.isArray(value)) value.forEach((v) => inputNames(v, out));
    else if (value && typeof value === "object") {
      for (const [key, v] of Object.entries(value)) { out.add(key); inputNames(v, out); }
    }
    return out;
  }

  // ---------- index page ----------

  async function index(list) {
    try {
      const [cards, manifest] = await loadData();
      list.replaceChildren(...cards.filter((c) => manifest.tools[c.tool]).map((card) =>
        el("li", {},
          el("a", { class: "card", href: cardUrl(card) },
            el("img", { src: IMAGES + card.image, alt: card.alt, width: 960, height: 540, loading: "lazy" }),
            el("div", { class: "body" },
              el("span", { class: "num", text: card.number }),
              el("h2", { text: card.title }),
              el("p", { text: card.blurb }),
              el("span", { class: "go", text: "Open the calculator →" }))))));
    } catch (error) {
      list.replaceChildren(el("li", { class: "needs" }, `The card list could not load. ${error.message}`));
    }
  }

  // ---------- form built from the tool's own registered example ----------

  const NUMBER = /^-?(\d+\.?\d*|\.\d+)([eE][-+]?\d+)?$/;

  const MAY_BE_NEGATIVE = /temp|coef|ambient|cold|low|deg|offset|_c$|_f$/i;
  function scalarControl(key, value, hint, id) {
    const choices = hint && hint.choices;
    const yesNo = typeof value === "string" && /^(yes|no)$/i.test(value);
    // A yes-or-no input left unanswered in the example (null) is still a Yes / No menu, not a text box.
    if (typeof value === "boolean" || (hint && hint.yes_no) || choices || yesNo) {
      let options;
      if (typeof value === "boolean" || (hint && hint.yes_no)) options = [["true", "Yes"], ["false", "No"]];
      else if (choices) {
        const list = choices.slice();
        if (value !== undefined && value !== null && !list.includes(value)) list.unshift(value);
        options = list.map((c) => [JSON.stringify(c), SHOWN[c] || String(c).replace(/_/g, " ")]);
      }
      else options = [["\"yes\"", "Yes"], ["\"no\"", "No"]];
      const select = el("select", { id });
      if (hint && (hint.optional || hint.blank) || value === undefined || value === null) select.append(el("option", { value: "", text: "(not given)" }));
      for (const [v, text] of options) select.append(el("option", { value: v, text }));
      const start = value === undefined || value === null ? "" : JSON.stringify(typeof value === "string" && yesNo ? value.toLowerCase() : value);
      select.value = start;
      if (select.value !== start && select.options.length) select.selectedIndex = 0;
      return { node: select, get: () => (select.value === "" ? (value === null ? null : undefined) : JSON.parse(select.value)),
        // A value from a knob or a link that the menu does not list yet gets its own entry, never a wrong pick.
        set: (v) => {
          const want = v === undefined || v === null ? "" : JSON.stringify(v);
          if (![...select.options].some((o) => o.value === want)) select.append(el("option", { value: want, text: SHOWN[v] || String(v).replace(/_/g, " ") }));
          select.value = want;
        } };
    }
    // A long note, such as where a value came from, wraps in a box so all of it can be read.
    const long = typeof value === "string" && value.length > 40;
    const input = long
      ? el("textarea", { id, class: "prose", rows: Math.min(5, Math.ceil(value.length / 44) + 1), spellcheck: "false" })
      : el("input", { type: "text", id, autocomplete: "off", autocapitalize: "off", spellcheck: "false",
        // The iPhone decimal keypad has no minus key, so a box that may hold a negative number
        // (a temperature, a temperature coefficient) keeps the full keyboard.
        inputmode: typeof value === "number" && value >= 0 && !MAY_BE_NEGATIVE.test(key) ? "decimal" : undefined,
        value: value === null || value === undefined ? "" : String(value) });
    if (long) input.value = value;
    return {
      node: input,
      set: (v) => { input.value = v === null || v === undefined ? "" : String(v); },
      get: () => {
        const text = input.value.trim();
        if (text === "") return value === null ? null : undefined;
        if (typeof value === "number" && NUMBER.test(text)) return Number(text);
        if ((value === null || (hint && hint.number)) && NUMBER.test(text)) return Number(text);
        return text;
      },
    };
  }

  // A list box's text back to the list. Numbers split on commas, semicolons or spaces; words split only on
  // new lines, because a note such as a source often holds a comma or a semicolon of its own.
  function listValues(raw, numbers) {
    const text = String(raw).trim();
    if (text === "") return [];
    const parts = text.split(numbers ? /[\s,;]+/ : /\s*\n\s*/).filter((p) => p !== "");
    return parts.map((p) => (numbers && NUMBER.test(p) ? Number(p) : p));
  }

  function listControl(key, value, id) {
    const numbers = value.every((v) => typeof v === "number");
    const text = value.join(numbers ? ", " : "\n");
    const control = !numbers || value.length > 12 || text.length > 60
      ? el("textarea", { id, rows: Math.min(10, numbers ? Math.ceil(text.length / 60) + 1 : value.length + 1), spellcheck: "false" })
      : el("input", { type: "text", id, autocomplete: "off", spellcheck: "false" });
    control.value = text;
    return {
      node: control,
      get: () => listValues(control.value, numbers),
      set: (v) => { control.value = (Array.isArray(v) ? v : [v]).join(numbers ? ", " : "\n"); },
      hint: numbers ? "Numbers separated by commas or spaces. No thousands commas: 1200, not 1,200." : "One entry per line.",
    };
  }

  let fieldCount = 0;

  function control(key, value, hint, ctx) {
    const id = `f${++fieldCount}`;
    if (Array.isArray(value) && value.length && value.every((v) => v && typeof v === "object" && !Array.isArray(v))) {
      return rowsControl(key, value, ctx);
    }
    if (value && typeof value === "object" && !Array.isArray(value)) {
      const group = objectControl(value, {}, ctx);
      return { node: el("fieldset", {}, el("legend", { text: label(key) }), group.node), get: group.get, set: group.set,
        at: group.at, wide: true };
    }
    let made;
    if (Array.isArray(value)) made = listControl(key, value, id);
    else if (key === "nec_edition" && ctx.editions && ctx.editions.length) {
      made = scalarControl(key, value, { choices: ctx.editions }, id);
    } else if (!hint && ctx.menus && ctx.menus[key]) {
      made = scalarControl(key, value, { choices: ctx.menus[key], blank: true }, id);
    } else made = scalarControl(key, value, hint, id);
    const note = made.hint || (hint && hint.optional ? "Optional." : "");
    const node = el("div", { class: "field" },
      el("label", { for: id }, label(key), note ? el("span", { class: "hint", text: note }) : null),
      made.node);
    return { node, get: made.get, set: made.set, field: made.node,
      wide: made.node.tagName === "TEXTAREA" && !made.node.classList.contains("prose") };
  }

  // A copied row's own names (a key named id or ending in _id) get the next free -2, -3, so an added row never
  // repeats row 1's ID and the run is not refused for two rows with one ID.
  function freshIds(item, rows) {
    const copy = JSON.parse(JSON.stringify(item));
    for (const key of Object.keys(copy)) {
      const value = copy[key];
      if (!(key === "id" || key.endsWith("_id")) || typeof value !== "string" || value.trim() === "") continue;
      const taken = new Set(rows.map((row) => (row && typeof row === "object" ? String(row[key]) : "")));
      let n = 2;
      while (taken.has(`${value}-${n}`)) n += 1;
      copy[key] = taken.has(value) ? `${value}-${n}` : value;
    }
    return copy;
  }

  function rowsControl(key, rows, ctx) {
    const holder = el("div");
    const getters = [];
    const template = JSON.parse(JSON.stringify(rows[0]));
    const one = singular(label(key));
    function renumber() {
      // Only this list's own rows: a row can hold a list of rows of its own (an alternative's boundaries).
      holder.querySelectorAll(":scope > .row > .row-head > span").forEach((s, i) => { s.textContent = `${one} ${i + 1}`; });
      // A screen reader names the row it enters, so the same box label in two rows can be told apart.
      holder.querySelectorAll(":scope > .row").forEach((r, i) => r.setAttribute("aria-label", `${one} ${i + 1}`));
      holder.querySelectorAll(":scope > .row > .row-head > button").forEach((b, i) => {
        b.disabled = getters.length < 2;
        b.setAttribute("aria-label", `Remove ${one} ${i + 1}`); // each Remove names its own row
      });
    }
    function addRow(item, born = -1) { // born: its place when the form was made, or -1 for a row added since
      const group = objectControl(item, {}, ctx);
      const entry = { get: group.get, set: group.set, at: group.at, born };
      const row = el("div", { class: "row", role: "group" },
        el("div", { class: "row-head" }, el("span"),
          el("button", { type: "button", class: "quiet small", onclick: () => {
            getters.splice(getters.indexOf(entry), 1); row.remove(); renumber(); told();
            add.focus(); // the Remove button that had the keyboard is gone
          } }, "Remove")),
        group.node);
      getters.push(entry);
      holder.append(row);
      renumber();
    }
    rows.forEach((item, i) => addRow(item, i));
    const current = () => getters.map((g) => { try { return g.get(); } catch (_) { return null; } });
    // A row added or taken away changes the job the same as a typed box, so the picture follows it.
    const told = () => holder.dispatchEvent(new Event("change", { bubbles: true }));
    const add = el("button", { type: "button", class: "quiet small",
      onclick: () => { addRow(freshIds(template, current())); told(); } }, "Add another");
    return {
      node: el("fieldset", {}, el("legend", { text: label(key) }), holder, el("div", { class: "actions" }, add),
        el("div", { style: "height:12px" })),
      get: () => getters.map((g) => g.get()),
      // Row i, so a knob or a link can reach "segments.0.length_ft". Rows are not added or removed here.
      at: (i) => getters[Number(i)],
      // Row i is still the one the form was made with: taking a row out moves the rows below it up.
      kept: (i) => Boolean(getters[Number(i)]) && getters[Number(i)].born === Number(i),
      set: (list) => (Array.isArray(list) ? list : []).forEach((item, i) => { if (getters[i]) getters[i].set(item); }),
      wide: true,
    };
  }

  function objectControl(example, fields, ctx) {
    const grid = el("div", { class: "grid" });
    const wide = el("div");
    const getters = {};
    const made = {};
    const keys = Object.keys(example);
    for (const [key, hint] of Object.entries(fields)) if (hint.extra && !keys.includes(key)) keys.push(key);
    for (const key of keys) {
      const value = key in example ? example[key] : undefined;
      const one = control(key, value, fields[key], ctx);
      getters[key] = one.get;
      made[key] = one;
      (one.wide ? wide : grid).append(one.node);
    }
    const at = (key) => made[key];
    return {
      node: el("div", {}, grid, wide),
      has: (key) => key in getters,
      at,
      // Every box this object has, from an object of values; keys it has no box for are left alone.
      set: (values) => { for (const [key, v] of Object.entries(values || {})) if (made[key] && made[key].set) made[key].set(v); },
      // One box by its path, "segments.0.size". Throws when the form has no such box.
      setPath: (path, value) => {
        const parts = String(path).split(".");
        let node = { at };
        for (const part of parts.slice(0, -1)) {
          node = node.at && node.at(part);
          if (!node) throw new Error(`The form has no box for ${path}.`);
        }
        const box = node.at && node.at(parts[parts.length - 1]);
        if (!box || !box.set) throw new Error(`The form has no box for ${path}.`);
        box.set(value);
        return box.field || null;
      },
      // A box the calculator's message asked for that its example does not show.
      add: (key) => {
        const one = control(key, undefined, { optional: true, number: true }, ctx);
        getters[key] = one.get;
        made[key] = one;
        grid.append(one.node);
        return one.node;
      },
      get: () => {
        const out = {};
        for (const [key, get] of Object.entries(getters)) {
          const v = get();
          if (v !== undefined) out[key] = v;
        }
        return out;
      },
    };
  }

  // ---------- results ----------

  // Long decimals, such as 22516.660498395405, shortened for reading. Display only: the calculator's own
  // numbers are untouched and the full worksheet keeps every digit. Only a number with seven or more
  // places after the point is touched; it keeps six significant figures and at least two places, then
  // drops trailing zeros. Whole numbers, short decimals, sizes and codes are left as written.
  const LONG_DECIMAL = /(?<![\w.])(-?\d+\.\d{7,})(?![\w]|\.\d)/g;

  function roundNumber(raw) {
    const x = Number(raw);
    if (!Number.isFinite(x)) return raw;
    if (x === 0) return "0";
    const magnitude = Math.floor(Math.log10(Math.abs(x)));
    const places = Math.min(100, Math.max(2, 5 - magnitude));
    const fixed = x.toFixed(places).replace(/(\.\d*?)0+$/, "$1").replace(/\.$/, "");
    return fixed === "-0" ? "0" : fixed;
  }

  function tidy(text) {
    return String(text).replace(LONG_DECIMAL, (m) => roundNumber(m));
  }

  function scalarText(value) {
    if (typeof value === "boolean") return value ? "Yes" : "No";
    if (value === null || value === undefined) return "—";
    // A coded word such as over_two reads as words; numbers and sizes stay as the calculator wrote them.
    if (typeof value === "string" && /^[a-z]+(_[a-z]+)+$/.test(value)) return value.replace(/_/g, " ");
    const shown = tidy(value);
    // A shortened number keeps its full value on hover (and in the full worksheet, on a touch screen).
    return shown === String(value) ? shown : el("span", { class: "rounded", title: `Full value: ${value}` }, shown);
  }

  // A value with rows of its own takes the full width under its label. A short set of plain values, such as
  // one per phase, stays beside its label.
  function structured(value) {
    if (!value || typeof value !== "object") return false;
    const items = Array.isArray(value) ? value : Object.values(value);
    return items.some((v) => v && typeof v === "object") || (!Array.isArray(value) && items.length > 6);
  }

  function rowClass(value) {
    return structured(value) ? "stack" : value && typeof value === "object" && !Array.isArray(value) ? "group" : null;
  }

  // A conductor size the engine reports as a bare AWG number reads with its unit.
  function withUnit(key, value) {
    return /conductor.*_size$/.test(key) && typeof value === "string" && /^(\d{1,2}|[1-4]\/0)$/.test(value) ? `${value} AWG` : value;
  }

  // A nested answer is laid out as labelled rows, never as lists inside lists. An item that carries its
  // own "label" shows it as the item's title.
  function valueNode(value) {
    if (Array.isArray(value)) {
      if (!value.length) return "none";
      if (value.every((v) => v === null || typeof v !== "object")) return value.map((v) => (v === null ? "—" : typeof v === "boolean" ? (v ? "Yes" : "No") : tidy(v))).join(", ");
      return el("div", { class: "nested" }, value.map((v) => el("div", { class: "item" }, valueNode(v))));
    }
    if (value && typeof value === "object") {
      const title = typeof value.label === "string" ? value.label : null;
      const rows = Object.entries(value).filter(([k]) => !(title !== null && k === "label"));
      return el("div", { class: "nested" },
        title !== null ? el("div", { class: "item-title", text: tidy(title) }) : null,
        rows.length ? el("dl", { class: "kv" }, rows.map(([k, v]) =>
          el("div", { class: rowClass(v) }, el("dt", { text: label(k) }), el("dd", {}, valueNode(withUnit(k, v)))))) : null);
    }
    return scalarText(value);
  }

  // ---------- markdown worksheets ----------

  // The toolkit calculators write their worksheet in GitHub-style markdown. This reads the parts they use:
  // headings, paragraphs, bullet and numbered lists (nested by indent), tables, fenced code, rules, and
  // inline bold, code and https links. It returns plain blocks so the reading can be tested without a page.
  const LIST_ITEM = /^(\s*)([-*+]|\d{1,9}[.)])\s+(.*)$/;
  const TABLE_RULE = /^\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$/;

  function tableCells(line) {
    let text = line.trim();
    if (text.startsWith("|")) text = text.slice(1);
    if (text.endsWith("|") && !text.endsWith("\\|")) text = text.slice(0, -1);
    return text.split(/(?<!\\)\|/).map((c) => c.trim());
  }

  function nestList(items) {
    // A numbered list keeps the number it starts on, so "3." is never shown as "1.".
    const root = { type: "list", ordered: items[0].ordered, start: items[0].start, items: [] };
    const stack = [{ indent: items[0].indent, list: root }];
    for (const item of items) {
      while (stack.length > 1 && item.indent < stack[stack.length - 1].indent) stack.pop();
      let top = stack[stack.length - 1];
      if (item.indent > top.indent && top.list.items.length) {
        const owner = top.list.items[top.list.items.length - 1];
        owner.children = owner.children || { type: "list", ordered: item.ordered, start: item.start, items: [] };
        top = { indent: item.indent, list: owner.children };
        stack.push(top);
      }
      top.list.items.push({ text: item.text, children: null });
    }
    return root;
  }

  function parseMarkdown(source) {
    const lines = String(source).replace(/\r\n?/g, "\n").split("\n");
    const blocks = [];
    const isTable = (i) => lines[i].includes("|") && i + 1 < lines.length && lines[i + 1].includes("-") &&
      TABLE_RULE.test(lines[i + 1]) && tableCells(lines[i]).length === tableCells(lines[i + 1]).length;
    const startsBlock = (i) => /^\s*(```|~~~|#{1,6}\s)/.test(lines[i]) || /^\s*([*_])(\s*\1){2,}\s*$/.test(lines[i]) ||
      LIST_ITEM.test(lines[i]) || isTable(i);
    let i = 0;
    while (i < lines.length) {
      const line = lines[i];
      if (!line.trim()) { i++; continue; }
      // A fence may carry words after its language ("```json title"); a backtick fence's words hold no backtick.
      const fence = line.match(/^\s*(`{3,}|~{3,})\s*([\w+-]*)(.*)$/);
      if (fence && !(fence[1][0] === "`" && fence[3].includes("`"))) {
        const body = [];
        const closes = (text) => text.trim().startsWith(fence[1]) && /^(`+|~+)$/.test(text.trim());
        i++;
        while (i < lines.length && !closes(lines[i])) body.push(lines[i++]);
        i++;
        blocks.push({ type: "code", lang: fence[2], text: body.join("\n") });
        continue;
      }
      const heading = line.match(/^(#{1,6})\s+(.*?)\s*#*\s*$/);
      if (heading) { blocks.push({ type: "heading", level: heading[1].length, text: heading[2] }); i++; continue; }
      if (isTable(i)) {
        const head = tableCells(line);
        const align = tableCells(lines[i + 1]).map((c) =>
          (c.startsWith(":") && c.endsWith(":") ? "center" : c.endsWith(":") ? "right" : c.startsWith(":") ? "left" : ""));
        i += 2;
        const rows = [];
        while (i < lines.length && lines[i].trim() && lines[i].includes("|")) {
          const row = tableCells(lines[i++]);
          while (row.length < head.length) row.push("");
          rows.push(row.slice(0, head.length));
        }
        blocks.push({ type: "table", head, align, rows });
        continue;
      }
      if (/^\s*([-*_])(\s*\1){2,}\s*$/.test(line)) { blocks.push({ type: "rule" }); i++; continue; }
      if (LIST_ITEM.test(line)) {
        const items = [];
        while (i < lines.length) {
          const m = lines[i].match(LIST_ITEM);
          if (m) {
            const indent = m[1].replace(/\t/g, "    ").length, ordered = /\d/.test(m[2]);
            // A bullet list followed by a numbered one at the same depth is a new list.
            if (items.length && indent <= items[0].indent && ordered !== items[0].ordered) break;
            items.push({ indent, ordered, start: ordered ? parseInt(m[2], 10) : null, text: m[3] });
            i++;
          } else if (lines[i].trim() && /^\s/.test(lines[i]) && !startsBlock(i)) {
            items[items.length - 1].text += ` ${lines[i].trim()}`; // a wrapped item continues
            i++;
          } else if (!lines[i].trim()) {
            // Blank lines between items keep one list ("1. a", blank, "2. b" is not two lists both numbered 1).
            let next = i;
            while (next < lines.length && !lines[next].trim()) next++;
            if (next < lines.length && LIST_ITEM.test(lines[next])) i = next;
            else break;
          } else break;
        }
        blocks.push(nestList(items));
        continue;
      }
      const para = [line.trim()];
      i++;
      let underline = null; // "Title" over a line of = or - is a heading, as GitHub shows it, not the text "---"
      while (i < lines.length && lines[i].trim() && !startsBlock(i)) {
        underline = lines[i].match(/^ {0,3}(=+|-+)\s*$/);
        if (underline) { i++; break; }
        para.push(lines[i++].trim());
      }
      if (underline) blocks.push({ type: "heading", level: underline[1][0] === "=" ? 1 : 2, text: para.join(" ") });
      else blocks.push({ type: "paragraph", text: para.join(" ") });
    }
    return blocks;
  }

  function escapeHtml(text) {
    return String(text).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }

  // Inline markdown to safe HTML: everything is escaped, then only bold, code spans and https links come back.
  function inlineMd(text) {
    const codes = [];
    const escaped = [];
    const numbers = [];
    const s = String(text).replace(/\u0000/g, "") // the stash marker below never comes from the text
      .replace(/`([^`]+)`/g, (_, code) => `\u0000c${codes.push(code) - 1}\u0000`)
      .replace(/\\([\\`*_{}[\]()#+\-.!|<>])/g, (_, ch) => `\u0000e${escaped.push(ch) - 1}\u0000`)
      .replace(LONG_DECIMAL, (m) => `\u0000n${numbers.push(m) - 1}\u0000`);
    const back = { c: (v) => `<code>${escapeHtml(v)}</code>`, e: escapeHtml,
      n: (v) => `<span class="rounded" title="Full value: ${v}">${roundNumber(v)}</span>` };
    const stash = { c: codes, e: escaped, n: numbers };
    const STASHED = /\u0000([cen])(\d+)\u0000/g;
    return escapeHtml(s)
      .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
      // Inside a link address a stashed piece goes back as its plain text, never as markup.
      .replace(/\[([^\]]+)\]\((https:\/\/[^)\s"]+)\)/g, (_, words, url) =>
        `<a href="${url.replace(STASHED, (__, kind, n) => escapeHtml(stash[kind][Number(n)]))}" rel="noopener">${words}</a>`)
      .replace(STASHED, (_, kind, n) => back[kind](stash[kind][Number(n)]))
      // The fonts have no square root sign; its fallback is set a little larger so its bar clears the figure.
      .replace(/√(?![^<]*>)/g, '<span class="root-sign">√</span>');
  }

  function html(tag, attrs, markup) {
    const node = el(tag, attrs);
    node.innerHTML = markup;
    return node;
  }

  function listNode(list) {
    return el(list.ordered ? "ol" : "ul", { start: list.ordered && list.start !== 1 ? list.start : null }, list.items.map((item) =>
      el("li", {}, html("span", {}, inlineMd(item.text)), item.children ? listNode(item.children) : null)));
  }

  function markdown(text) {
    const box = el("div", { class: "md" });
    for (const block of parseMarkdown(text)) {
      if (block.type === "heading") box.append(html("h" + Math.min(6, block.level + 3), {}, inlineMd(block.text)));
      else if (block.type === "paragraph") box.append(html("p", {}, inlineMd(block.text)));
      else if (block.type === "list") box.append(listNode(block));
      else if (block.type === "rule") box.append(el("hr"));
      else if (block.type === "table") {
        const cell = (tag, markup, i) => html(tag, block.align[i] ? { style: "text-align:" + block.align[i] } : {}, inlineMd(markup));
        box.append(el("div", { class: "table-wrap", role: "region", tabindex: "0", "aria-label": "Table" },
          el("table", {},
            el("thead", {}, el("tr", {}, block.head.map((h, i) => cell("th", h, i)))),
            el("tbody", {}, block.rows.map((row) => el("tr", {}, row.map((c, i) => cell("td", c, i))))))),
        el("p", { class: "table-hint", hidden: true, text: "Slide the table sideways to see every column." }));
      } else if (block.type === "code") {
        // Code blocks are the calculator's record of its inputs: shown exactly, long ones folded away.
        const pre = el("pre", { class: "code" }, el("code", { text: block.text }));
        const count = block.text.split("\n").length;
        box.append(count > 12 ? el("details", { class: "code-fold" }, el("summary", { text: "Show the " + count + " lines" }), pre) : pre);
      }
    }
    return box;
  }

  // Checks the tool lists as options for one answer (choices.json "alternatives").
  function isOption(check, alternatives) {
    return (alternatives || []).some((pattern) => new RegExp(pattern).test(check.name));
  }

  function verdict(checks, alternatives) {
    if (!checks.length) return null;
    const count = (s) => checks.filter((c) => c.state === s).length;
    const fail = count("fail"), hold = count("hold"), marginal = count("marginal"), pass = count("pass");
    const parts = [];
    if (fail) parts.push(`${fail} failed`);
    if (hold) parts.push(`${hold} on hold`);
    if (marginal) parts.push(`${marginal} marginal`);
    if (pass) parts.push(`${pass} passed`);
    const failed = checks.filter((c) => c.state === "fail");
    // Only an option failed, another option passed and nothing else is open: the answer stands.
    const optionOnly = fail && !hold && !marginal && failed.every((c) => isOption(c, alternatives)) &&
      checks.some((c) => c.state === "pass" && isOption(c, alternatives));
    const kind = optionOnly ? "option" : fail ? "fail" : hold || marginal ? "hold" : "pass";
    const lead = optionOnly ? `The answer stands, but ${fail === 1 ? "one option" : `${fail} options`} failed.` :
      fail ? `Hold the work: ${fail === 1 ? "a check" : `${fail} checks`} failed.` : hold ? "Open: a check is on hold." :
        marginal ? "Close to the line." : "Every check passed.";
    return el("div", { class: `verdict ${kind}`, role: "status" },
      el("i", { class: `st-chip st-${kind === "option" ? "hold" : kind}`, "aria-hidden": "true" }), `${lead} `,
      el("span", { style: "font-weight:normal" }, `Checks: ${parts.join(", ")}.`),
      failed.length ? el("ul", { class: "failed" }, failed.map((c) => el("li", { text: `Failed: ${c.name}` }))) : null);
  }

  let pictureUrl = null;

  function showResult(box, result, form) {
    const out = [];
    if (!result.ok) {
      const added = [];
      for (const need of result.needs) {
        for (const key of namedInputs(need)) {
          // Only a name the form shows nowhere: a box inside a row (a load's power factor) is already there.
          if (form && !form.has(key) && !form.known.has(key)) { form.add(key); form.known.add(key); added.push(key); }
        }
      }
      out.push(el("div", { class: "needs", role: "alert" },
        el("h3", { text: "The calculator needs a change before it can run" }),
        el("ul", {}, result.needs.map((n) => el("li", { text: plain(n, form && form.known) }))),
        added.length ? el("p", { text: `Added ${added.length === 1 ? "a box" : "boxes"} to the form for ${added.map((k) => `“${label(k)}”`).join(", ")}. Fill in the one you measured and run it again.` }) : null));
      box.replaceChildren(...out);
      return;
    }
    out.push(verdict(result.checks, form && form.alternatives));
    out.push(el("h3", { class: "section", text: "The answer" }));
    // Only what this page shortens counts: an engine worksheet is shown only in full, below.
    const shown = JSON.stringify([result.answer, result.checks, result.warnings, result.steps,
      result.kind === "toolkit" ? result.worksheet : ""]);
    const shortened = tidy(shown) !== shown;
    if (shortened) out.push(el("p", { class: "note", text: "Long decimals are shortened on this page for reading. A shortened number is underlined with dots. On a computer, point at it to see every digit; on any screen, the full worksheet at the bottom has them all." }));
    out.push(el("dl", { class: "answer" }, Object.entries(result.answer)
      .filter(([k]) => !HIDDEN_ANSWER_KEYS.includes(k))
      .map(([k, v]) => el("div", { class: rowClass(v) }, el("dt", { text: label(k) }), el("dd", {}, valueNode(withUnit(k, v)))))));
    if (result.figure_svg) {
      out.push(el("h3", { class: "section", text: "The picture" }));
      // On a phone the drawing keeps a readable size and scrolls sideways in its box; the link opens it whole.
      if (pictureUrl) URL.revokeObjectURL(pictureUrl);
      pictureUrl = URL.createObjectURL(new Blob([result.figure_svg], { type: "image/svg+xml" }));
      out.push(el("div", { class: "picture" },
        el("div", { class: "picture-scroll", role: "region", tabindex: "0", "aria-label": "Drawing, scrolls sideways on a small screen" },
          el("img", { src: "data:image/svg+xml;charset=utf-8," + encodeURIComponent(result.figure_svg),
            alt: `Drawing produced by the calculator for ${result.title || "this job"}` })),
        el("a", { class: "zoom", href: pictureUrl, target: "_blank", rel: "noopener", text: "Open the drawing full size" })));
    }
    if (result.checks.length) {
      out.push(el("h3", { class: "section", id: "at-checks", text: "Checks" }));
      out.push(el("ul", { class: "checks" }, result.checks.map((c) => el("li", {},
        el("span", { class: `badge ${c.state}` }, el("i", { class: `st-chip st-${c.state}`, "aria-hidden": "true" }), c.state.toUpperCase()),
        el("div", {}, el("div", { class: "name", text: tidy(c.name) }), c.detail ? el("div", { class: "detail", text: tidy(c.detail) }) : null)))));
    }
    if (result.warnings.length) {
      out.push(el("h3", { class: "section", text: "Watch for" }));
      out.push(el("ul", { class: "warnings" }, result.warnings.map((w) => el("li", { text: tidy(w) }))));
    }
    if (result.steps.length) {
      out.push(el("h3", { class: "section", id: "at-work", text: "The work" }));
      out.push(el("ol", { class: "steps" }, result.steps.map((s) => el("li", {},
        el("div", { text: tidy(s.label) }),
        s.formula ? el("span", { class: "formula", text: tidy(s.formula) }) : null,
        s.substitution ? el("span", { class: "subst", text: tidy(s.substitution) }) : null,
        s.result ? el("span", { class: "res", text: `= ${tidy(s.result)}` }) : null))));
    }
    if (result.kind === "toolkit" && result.worksheet) {
      out.push(el("h3", { class: "section", id: "at-work", text: "The work" }));
      out.push(markdown(result.worksheet));
    }
    if (result.worksheet) {
      const pre = el("pre", { text: result.worksheet });
      const copy = el("button", { type: "button", class: "quiet small", onclick: async () => {
        try { await navigator.clipboard.writeText(result.worksheet); copy.textContent = "Copied"; }
        catch { copy.textContent = "Select the text to copy"; }
      } }, "Copy worksheet");
      out.push(el("details", { class: "sheet" }, el("summary", { text: shortened ? "Full worksheet with every digit, as the agent prints it" : "Full worksheet, as the agent prints it" }),
        el("div", { class: "actions" }, copy), pre));
    }
    box.replaceChildren(...out.filter(Boolean));
    showTableHints(box);
  }

  // Name the sideways scroll only for a table that is wider than its box at this screen width.
  function showTableHints(box) {
    const update = () => box.querySelectorAll(".table-wrap").forEach((wrap) => {
      const hint = wrap.nextElementSibling;
      if (hint && hint.classList.contains("table-hint")) hint.hidden = wrap.scrollWidth <= wrap.clientWidth + 1;
    });
    requestAnimationFrame(update);
    if (!box.dataset.hints) { box.dataset.hints = "1"; window.addEventListener("resize", update); }
  }

  // ---------- card page ----------

  const STAGES = {
    python: "Starting Python in your browser. The first visit takes a few seconds; after that it is quicker.",
    engine: "Loading the calculators…",
    unpacked: "Loading the calculators…",
    bytecode: "Loading the calculators…",
    imported: "Loading the calculators…",
    toolkit: "Loading this calculator's input checker…",
    import: "Loading the calculators…",
    toolkit_import: "Loading this calculator's input checker…",
  };

  // The card's own drawing, shown until a live picture mounts and kept for a card that has none yet.
  function staticPicture(found) {
    return el("a", { class: "figure-card", href: IMAGES + found.image, target: "_blank", rel: "noopener",
      title: "Open the full-size picture" },
      el("img", { src: IMAGES + found.image, alt: found.alt, width: 960, height: 540 }),
      el("span", { class: "zoom", text: "Open the picture full size" }));
  }

  // Builds the card page and returns what the live picture (kit/instrument.js) needs to work with it:
  // the form's boxes by path, the result panel, and the one worker client. `opts.connect` is live.js's
  // connect(); the page cannot run the calculator without it (every browser that can run worker.mjs can
  // load it).
  async function card(page, opts = {}) {
    const params = new URLSearchParams(location.search);
    let cards, manifest;
    try {
      [cards, manifest] = await loadData();
    } catch (error) {
      page.append(el("p", { class: "needs" }, `This card could not load. ${error.message}`));
      takeEarly(null);
      return null;
    }
    const found = cards.find((c) => c.number === params.get("card") || c.tool === params.get("tool"));
    const tool = found && manifest.tools[found.tool];
    if (!found || !tool) {
      page.append(el("h1", { text: "This card isn't ready yet" }),
        el("p", {}, "Go back to ", el("a", { href: "./", text: "the spell book" }), " and pick another card."));
      takeEarly(null);
      return null;
    }
    document.title = `${found.number} · ${found.title} · Ohmni Fieldcraft Free`;

    const question = el("p", { class: "card-q", hidden: true });
    const band = el("header", { class: "card-band" },
      el("div", { class: "wrap" },
        el("a", { class: "back", href: "./#cards", text: "← All cards" }),
        el("p", { class: "card-num", text: `Card ${found.number}` }),
        el("h1", { text: found.title }),
        question));
    page.before(band);

    const status = el("div", { class: "status", role: "status", "aria-live": "polite" },
      el("span", { class: "dot" }), el("span", { class: "msg", text: STAGES.python }));
    const form = el("form", { id: "calc-form", novalidate: true });
    const results = el("div", { id: "results", "aria-live": "polite" });
    const run = el("button", { type: "submit", class: "primary", disabled: true }, "Loading the calculator…");
    // The boxes start on the card's own lesson job when the card names one, so the form matches the picture.
    const start = (manifest.inputs && manifest.inputs[found.number]) || tool.example;
    const fresh = (source) => {
      const made = objectControl(source, tool.fields || {}, { editions: tool.editions, menus: tool.menus });
      made.alternatives = tool.alternatives;
      made.known = inputNames(source, new Set(Object.keys(tool.fields || {})));
      return made;
    };
    let built = fresh(start);
    let resets = 0; // a run that was under way when the form was reset is not shown over the fresh form
    const formBody = el("div", {}, built.node);
    const listeners = { run: [], reset: [], load: [] };
    const tell = (type, detail) => listeners[type].forEach((fn) => fn(detail));
    const load = (inputs) => {
      resets++;
      built = fresh(inputs);
      formBody.replaceChildren(built.node);
    };
    const reset = el("button", { type: "button", class: "quiet", onclick: () => {
      load(start);
      if (listeners.reset.length) tell("reset", { inputs: start });
      else { results.replaceChildren(); results.parentElement.hidden = true; }
    } }, "Reset to the card's job");
    form.append(formBody, el("div", { class: "actions" }, run, reset));

    // The live picture mounts in this slot; until it does, the card's own drawing stands in.
    const slot = el("div", { class: "instrument-slot" }, staticPicture(found));
    page.append(
      slot,
      el("div", { class: "links" },
        el("a", { href: REPO + found.lesson, text: "Learn it yourself: the lesson" }),
        el("a", { href: REPO + found.lesson + "#worked-example", text: "Worked example" }),
        el("span", { class: "tool-name", text: found.tool })),
      el("section", { class: "panel inputs", "aria-labelledby": "calc-title" },
        el("h2", { id: "calc-title", text: "All the inputs" }),
        el("p", { class: "sub", text: `${tool.summary} The boxes start with ${manifest.inputs && manifest.inputs[found.number] ? "the job on this card" : "the calculator's own practice example, the job on this card"}. Change them to your job.` }),
        status,
        tool.talk && tool.talk.length ? el("details", { class: "ask" },
          el("summary", { text: "What the calculator asks you" }),
          el("ol", {}, tool.talk.map((q) => el("li", { text: q })))) : null,
        form),
      el("section", { class: "panel result", "aria-label": "Result" }, results));
    results.parentElement.hidden = true;

    const fault = (message) => {
      status.hidden = false;
      status.classList.add("error");
      status.querySelector(".msg").textContent = message;
      run.disabled = true;
      run.textContent = "Calculator unavailable";
    };
    if (!opts.connect) {
      takeEarly(null);
      fault("This browser cannot run the calculator here. A current Safari, Chrome, Edge or Firefox can.");
      return null;
    }
    const live = opts.connect({ bundle: manifest.bundle, assets: manifest.assets, kind: tool.kind, name: found.tool,
      worker: takeEarly(manifest.assets) });
    const started = performance.now();
    live.on("progress", (msg) => {
      status.querySelector(".msg").textContent = STAGES[msg.stage] || "Loading…";
      page.dataset[`stage_${msg.stage}`] = msg.ms; // worker clock, for timing checks
    });
    live.on("ready", () => {
      status.hidden = true;
      run.disabled = false;
      run.textContent = "Run the calculator";
      page.dataset.readySeconds = ((performance.now() - started) / 1000).toFixed(1);
    });
    live.on("failed", (msg) => fault(msg.error));  // a whole sentence, and what to try (kit/live.js)

    const show = (result) => {
      results.parentElement.hidden = false;
      showResult(results, result, built);
    };
    form.addEventListener("submit", (event) => {
      event.preventDefault();
      if (run.disabled) return;
      run.disabled = true;
      run.textContent = "Working…";
      const asOf = resets;
      const ask = () => {
        const inputs = built.get();
        live.call(inputs).then((out) => {
          // A box changed while this ran: this answer is for a job no longer in the boxes, so the new one is asked for.
          if (asOf === resets && !out.failed && JSON.stringify(built.get()) !== JSON.stringify(inputs)) { ask(); return; }
          if (live.state === "ready") { run.disabled = false; run.textContent = "Run the calculator"; }
          if (asOf !== resets || out.failed) return;
          results.parentElement.hidden = false;
          if (out.error) {
            results.replaceChildren(el("div", { class: "needs", role: "alert" },
              el("h3", { text: "The calculator stopped before it finished" }), el("p", { text: out.error })));
          } else {
            showResult(results, out.result, built);
            tell("run", { inputs, result: out.result });
          }
          results.parentElement.scrollIntoView({ behavior: "smooth", block: "start" });
        });
      };
      ask();
    });

    return {
      card: found, cards, tool, manifest, start, slot, band, question, live,
      form: {
        node: form,
        get: () => built.get(),
        set: (path, value) => built.setPath(path, value),
        load: (inputs) => { load(inputs); tell("load", { inputs }); },
        known: () => built.known,
        // False once the row a path names ("loads.1.lra") has been taken out of the form, or has moved.
        kept: (path) => {
          const [list, i] = String(path).split(".");
          const rows = /^\d+$/.test(i || "") && built.at(list);
          return !rows || !rows.kept || rows.kept(i);
        },
      },
      show,
      plain: (message) => plain(message, built.known),
      on: (type, fn) => listeners[type].push(fn),
    };
  }

  window.Spellbook = { index, card, plain, label, pathLabel, namedInputs, inputNames, tidy, parseMarkdown, inlineMd, listValues,
    freshIds };
})();
