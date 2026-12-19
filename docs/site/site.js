// The spell book pages. Presentation only: every number comes from the repository's own
// calculators running in worker.mjs. Nothing here computes an electrical result.
(function () {
  "use strict";

  const REPO = "https://github.com/BTCElectrician/ohmni-fieldcraft/blob/main/";
  const IMAGES = "../assets/spellbook/";
  const HIDDEN_ANSWER_KEYS = ["method_id", "commercial_service_study_input"];
  const UNITS = { v: "V", a: "A", kva: "kVA", kw: "kW", kwh: "kWh", va: "VA", percent: "%", pct: "%", ft: "ft", in: "in",
    c: "°C", f: "°F", lbf: "lbf", lb: "lb", deg: "degrees", hp: "hp", amps: "A", volts: "V", fc: "fc", kvah: "kVAh", in2: "in²" };
  // How unit words and trade abbreviations are written, wherever they fall in a label.
  const WORDS = { kw: "kW", kwh: "kWh", kva: "kVA", kvah: "kVAh", kvar: "kVAR", va: "VA", kv: "kV", lra: "LRA",
    fla: "FLA", ocpd: "OCPD", mppt: "MPPT", pcs: "PCS", evse: "EVSE", ev: "EV", pv: "PV", ess: "ESS", isc: "Isc",
    voc: "Voc", vmp: "Vmp", imp: "Imp", awg: "AWG", kcmil: "kcmil", ac: "AC", dc: "DC", nec: "NEC", gfci: "GFCI",
    gfpe: "GFPE", sccr: "SCCR", aic: "AIC", ccc: "current-carrying conductors", pf: "PF", id: "ID", od: "OD",
    emt: "EMT", hp: "HP", imc: "IMC", pvc: "PVC", thhn: "THHN", thwn: "THWN", xhhw: "XHHW", ups: "UPS", hvac: "HVAC",
    mdp: "MDP", msb: "MSB", xr: "X/R", coeff: "coefficient", ll: "line-to-line", ln: "line-to-neutral", mca: "MCA", mocp: "MOCP",
    "60c": "60°C", "75c": "75°C", "90c": "90°C" };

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
    // A plain word the engine writes in capitals for emphasis, such as FAILED, reads as a label.
    if (/^[A-Z]{4,}$/.test(String(key)) && !WORDS[String(key).toLowerCase()]) return key.charAt(0) + key.slice(1).toLowerCase();
    let raw = String(key).replace(/(^|_)x_r(?=_|$)/, "$1xr");
    let unit = "";
    const per = raw.match(/^(.+)_pct_per_c$/); // a temperature coefficient
    if (per) { raw = per[1]; unit = "% per °C"; }
    const parts = raw.split("_");
    if (!unit && parts.length === 1 && ["kva", "kw", "va", "kwh"].includes(parts[0])) return UNITS[parts[0]];
    const last = parts[parts.length - 1];
    const letterName = last.length === 1 && ["phase", "end", "start", "side", "point", "leg"].includes(parts[parts.length - 2]);
    if (!unit && parts.length > 1 && UNITS[last] && !letterName) unit = UNITS[parts.pop()];
    const words = parts.map((w) => WORDS[w] || w);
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
      return { node: select, get: () => (select.value === "" ? (value === null ? null : undefined) : JSON.parse(select.value)) };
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
      return { node: el("fieldset", {}, el("legend", { text: label(key) }), group.node), get: group.get, wide: true };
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
    return { node, get: made.get, wide: made.node.tagName === "TEXTAREA" && !made.node.classList.contains("prose") };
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
    function addRow(item) {
      const group = objectControl(item, {}, ctx);
      const entry = { get: group.get };
      const row = el("div", { class: "row", role: "group" },
        el("div", { class: "row-head" }, el("span"),
          el("button", { type: "button", class: "quiet small", onclick: () => {
            getters.splice(getters.indexOf(entry), 1); row.remove(); renumber();
            add.focus(); // the Remove button that had the keyboard is gone
          } }, "Remove")),
        group.node);
      getters.push(entry);
      holder.append(row);
      renumber();
    }
    rows.forEach(addRow);
    const current = () => getters.map((g) => { try { return g.get(); } catch (_) { return null; } });
    const add = el("button", { type: "button", class: "quiet small",
      onclick: () => addRow(freshIds(template, current())) }, "Add another");
    return {
      node: el("fieldset", {}, el("legend", { text: label(key) }), holder, el("div", { class: "actions" }, add),
        el("div", { style: "height:12px" })),
      get: () => getters.map((g) => g.get()),
      wide: true,
    };
  }

  function objectControl(example, fields, ctx) {
    const grid = el("div", { class: "grid" });
    const wide = el("div");
    const getters = {};
    const keys = Object.keys(example);
    for (const [key, hint] of Object.entries(fields)) if (hint.extra && !keys.includes(key)) keys.push(key);
    for (const key of keys) {
      const value = key in example ? example[key] : undefined;
      const made = control(key, value, fields[key], ctx);
      getters[key] = made.get;
      (made.wide ? wide : grid).append(made.node);
    }
    return {
      node: el("div", {}, grid, wide),
      has: (key) => key in getters,
      // A box the calculator's message asked for that its example does not show.
      add: (key) => {
        const made = control(key, undefined, { optional: true, number: true }, ctx);
        getters[key] = made.get;
        grid.append(made.node);
        return made.node;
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
      .replace(STASHED, (_, kind, n) => back[kind](stash[kind][Number(n)]));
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
    return el("div", { class: `verdict ${kind}`, role: "status" }, `${lead} `,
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
      out.push(el("h3", { class: "section", text: "Checks" }));
      out.push(el("ul", { class: "checks" }, result.checks.map((c) => el("li", {},
        el("span", { class: `badge ${c.state}`, text: c.state.toUpperCase() }),
        el("div", {}, el("div", { class: "name", text: tidy(c.name) }), c.detail ? el("div", { class: "detail", text: tidy(c.detail) }) : null)))));
    }
    if (result.warnings.length) {
      out.push(el("h3", { class: "section", text: "Watch for" }));
      out.push(el("ul", { class: "warnings" }, result.warnings.map((w) => el("li", { text: tidy(w) }))));
    }
    if (result.steps.length) {
      out.push(el("h3", { class: "section", text: "The work" }));
      out.push(el("ol", { class: "steps" }, result.steps.map((s) => el("li", {},
        el("div", { text: tidy(s.label) }),
        s.formula ? el("span", { class: "formula", text: tidy(s.formula) }) : null,
        s.substitution ? el("span", { class: "subst", text: tidy(s.substitution) }) : null,
        s.result ? el("span", { class: "res", text: `= ${tidy(s.result)}` }) : null))));
    }
    if (result.kind === "toolkit" && result.worksheet) {
      out.push(el("h3", { class: "section", text: "The work" }));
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
    toolkit: "Loading this calculator's input checker…",
    import: "Loading the calculators…",
    toolkit_import: "Loading this calculator's input checker…",
  };

  async function card(page) {
    const params = new URLSearchParams(location.search);
    let cards, manifest;
    try {
      [cards, manifest] = await loadData();
    } catch (error) {
      page.append(el("p", { class: "needs" }, `This card could not load. ${error.message}`));
      return;
    }
    const found = cards.find((c) => c.number === params.get("card") || c.tool === params.get("tool"));
    const tool = found && manifest.tools[found.tool];
    if (!found || !tool) {
      page.append(el("h1", { text: "This card isn't ready yet" }),
        el("p", {}, "Go back to ", el("a", { href: "./", text: "the spell book" }), " and pick another card."));
      return;
    }
    document.title = `${found.number} · ${found.title} · Ohmni Fieldcraft Free`;

    const status = el("div", { class: "status", role: "status", "aria-live": "polite" },
      el("span", { class: "dot" }), el("span", { class: "msg", text: STAGES.python }));
    const form = el("form", { id: "calc-form", novalidate: true });
    const results = el("div", { id: "results", "aria-live": "polite" });
    const run = el("button", { type: "submit", class: "primary", disabled: true }, "Loading the calculator…");
    // The boxes start on the card's own lesson job when the card names one, so the form matches the picture.
    const start = (manifest.inputs && manifest.inputs[found.number]) || tool.example;
    const fresh = () => {
      const made = objectControl(start, tool.fields || {}, { editions: tool.editions, menus: tool.menus });
      made.alternatives = tool.alternatives;
      made.known = inputNames(start, new Set(Object.keys(tool.fields || {})));
      return made;
    };
    let built = fresh();
    let resets = 0; // a run that was under way when the form was reset is not shown over the fresh form
    const formBody = el("div", {}, built.node);
    const reset = el("button", { type: "button", class: "quiet", onclick: () => {
      resets++;
      built = fresh();
      formBody.replaceChildren(built.node);
      results.replaceChildren();
      results.parentElement.hidden = true;
    } }, "Reset to the card's example");
    form.append(formBody, el("div", { class: "actions" }, run, reset));

    page.append(
      el("header", { class: "card-head" }, el("span", { class: "num", text: `Card ${found.number}` }),
        el("h1", { text: found.title })),
      el("a", { class: "figure-card", href: IMAGES + found.image, target: "_blank", rel: "noopener",
        title: "Open the full-size picture" },
        el("img", { src: IMAGES + found.image, alt: found.alt, width: 960, height: 540 }),
        el("span", { class: "zoom", text: "Open the picture full size" })),
      el("div", { class: "links" },
        el("a", { href: REPO + found.lesson, text: "Learn it yourself: the lesson" }),
        el("a", { href: REPO + found.lesson + "#worked-example", text: "Worked example" }),
        el("span", { class: "tool-name", text: found.tool })),
      el("section", { class: "panel", "aria-labelledby": "calc-title" },
        el("h2", { id: "calc-title", text: "Run it" }),
        el("p", { class: "sub", text: `${tool.summary} The boxes start with ${manifest.inputs && manifest.inputs[found.number] ? "the job on this card" : "the calculator's own practice example, the job on this card"}. Change them to your job.` }),
        status,
        tool.talk && tool.talk.length ? el("details", { class: "ask" },
          el("summary", { text: "What the calculator asks you" }),
          el("ol", {}, tool.talk.map((q) => el("li", { text: q })))) : null,
        form),
      el("section", { class: "panel", "aria-label": "Result" }, results));
    results.parentElement.hidden = true;

    const worker = new Worker(`worker.mjs?v=${manifest.assets || manifest.bundle}`, { type: "module" });
    const waiting = new Map();
    let nextId = 0;
    const started = performance.now();
    worker.onmessage = (event) => {
      const msg = event.data;
      if (msg.type === "progress") {
        status.querySelector(".msg").textContent = STAGES[msg.stage] || "Loading…";
        page.dataset[`stage_${msg.stage}`] = msg.ms; // worker clock, for timing checks
      }
      else if (msg.type === "ready") {
        const seconds = ((performance.now() - started) / 1000).toFixed(1);
        status.hidden = true;
        run.disabled = false;
        run.textContent = "Run the calculator";
        page.dataset.readySeconds = seconds;
      } else if (msg.type === "failed") {
        status.classList.add("error");
        status.querySelector(".msg").textContent = `The calculator could not load: ${msg.error} Check your connection and reload the page.`;
        run.textContent = "Calculator unavailable";
      } else if (msg.type === "result" && waiting.has(msg.id)) {
        waiting.get(msg.id)(msg);
        waiting.delete(msg.id);
      }
    };
    // The worker itself did not load: most often Python's download (from jsDelivr) was blocked or the
    // connection dropped, so say what to try rather than blame the browser.
    worker.onerror = (event) => {
      status.hidden = false;
      status.classList.add("error");
      status.querySelector(".msg").textContent = "The calculator could not load. Python comes from cdn.jsdelivr.net: " +
        `check your connection, or that this network allows that site, and reload the page.${event.message ? ` (${event.message})` : ""}`;
      run.disabled = true;
      run.textContent = "Calculator unavailable";
    };
    worker.postMessage({ type: "init", bundle: manifest.bundle, kind: tool.kind });

    form.addEventListener("submit", (event) => {
      event.preventDefault();
      if (run.disabled) return;
      run.disabled = true;
      run.textContent = "Working…";
      const id = ++nextId;
      const asOf = resets;
      waiting.set(id, (msg) => {
        run.disabled = false;
        run.textContent = "Run the calculator";
        if (asOf !== resets) return;
        results.parentElement.hidden = false;
        if (msg.error) {
          results.replaceChildren(el("div", { class: "needs", role: "alert" },
            el("h3", { text: "The calculator stopped before it finished" }), el("p", { text: msg.error })));
        } else showResult(results, msg.result, built);
        results.parentElement.scrollIntoView({ behavior: "smooth", block: "start" });
      });
      worker.postMessage({ type: "run", id, bundle: manifest.bundle, kind: tool.kind, name: found.tool, inputs: built.get() });
    });
  }

  window.Spellbook = { index, card, plain, label, namedInputs, inputNames, tidy, parseMarkdown, inlineMd, listValues,
    freshIds };
})();
