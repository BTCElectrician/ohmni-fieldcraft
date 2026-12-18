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
    const text = words.join(" ");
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

  // An input path such as sources[0].kind, written the way the form shows it.
  function pathLabel(path) {
    const out = [];
    for (const part of path.split(".")) {
      const m = part.match(/^([a-z][a-z0-9_]*)\[(\d+)\]$/);
      if (m) out.push(`${label(m[1])} ${Number(m[2]) + 1}`);
      else if (/^\d+$/.test(part) && out.length) out[out.length - 1] += ` ${Number(part) + 1}`;
      else out.push(label(part));
    }
    return out.join(" › ");
  }

  const PATH = "[a-z][a-z0-9_]*(?:\\[\\d+\\])?(?:\\.[a-z][a-z0-9_]*(?:\\[\\d+\\])?)*";
  const SNAKE = "[a-z][a-z0-9]*(?:_[a-z0-9]+)+(?:\\[\\d+\\])?(?:\\.[a-z][a-z0-9_]*(?:\\[\\d+\\])?)*";

  // The engine's messages are written for an agent at a command line. On the web, name the boxes as the
  // form shows them and drop the lines meant only for the agent (ask the user, read it back).
  function plain(message, known) {
    const isKnown = (key) => !known || /[.[]/.test(key) || known.has(key) || /_(in|ft|a|amps|v|volts|kw|kva|kwh|va|pct|percent|c|hp)$/.test(key);
    let text = String(message)
      .replace(/\s*(See|Compare it to|Check the names against|compare the names and shapes to|Run):?\s*python3? -m ohmni_calc[^.]*\.?/gi, "")
      .replace(/\s*Run `fieldcraft tools`[^.]*\.?/g, "")
      .replace(/\s*Ask the user for (it|them)\.?/gi, "")
      .replace(/\s*Do not guess\.?/gi, "")
      .replace(/\bRead (?:it|them|that|this|the [a-z ]+?) back(?: to (?:them|the user))?,? and ask (how|which|whether|if|what|whose|when|where|who)\b/gi, "Check $1")
      .replace(/\bRead (it|them|that|this|the [a-z ]+?) back(?: to (?:them|the user))?(?:,? and ask)?\b\.?/gi, "Check $1.")
      .replace(/\bAsk the user:\s*(\w)/gi, (_, c) => c.toUpperCase())
      .replace(/\bAsk (?:the user |them )?(whether|which|if|what|whose|when|where|who|how|for|about)\b/gi,
        (_, w) => (w.toLowerCase() === "for" ? "Give" : `Check ${w.toLowerCase()}`))
      .replace(/\b(confirm|check) (?:it |that |this )?with (?:them|the user)\b/gi, "$1 it")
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
      .replace(new RegExp(`(?<![“\\w])(${SNAKE})(?![\\w”])`, "g"), (key) => (isKnown(key) ? `“${pathLabel(key)}”` : key));
    return text.replace(/\s{2,}/g, " ").replace(/\s+([.,;:])/g, "$1").trim().replace(/^\w/, (c) => c.toUpperCase());
  }

  // Top-level inputs a message names, so the page can offer a box for one the form does not show.
  function namedInputs(message) {
    const found = new Set();
    const pattern = new RegExp(`(?:Input '|Missing input: )(${PATH})|(?<![\\w'=])(${SNAKE})(?![\\w'=])`, "g");
    for (const m of String(message).matchAll(pattern)) {
      const key = m[1] || m[2];
      const quoted = Boolean(m[1]);
      const measured = /_(in|ft|a|amps|v|volts|kw|kva|kwh|va|pct|percent|c|hp)$/.test(key);
      if (!/[.[]/.test(key) && !key.endsWith("_path") && (quoted || measured)) found.add(key);
    }
    return [...found];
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

  function scalarControl(key, value, hint, id) {
    const choices = hint && hint.choices;
    const yesNo = typeof value === "string" && /^(yes|no)$/i.test(value);
    if (typeof value === "boolean" || choices || yesNo) {
      let options;
      if (typeof value === "boolean") options = [["true", "Yes"], ["false", "No"]];
      else if (choices) {
        const list = choices.slice();
        if (value !== undefined && value !== null && !list.includes(value)) list.unshift(value);
        options = list.map((c) => [JSON.stringify(c), SHOWN[c] || String(c).replace(/_/g, " ")]);
      }
      else options = [["\"yes\"", "Yes"], ["\"no\"", "No"]];
      const select = el("select", { id });
      if (hint && (hint.optional || hint.blank || value === undefined)) select.append(el("option", { value: "", text: "(not given)" }));
      for (const [v, text] of options) select.append(el("option", { value: v, text }));
      const start = value === undefined || value === null ? "" : JSON.stringify(typeof value === "string" && yesNo ? value.toLowerCase() : value);
      select.value = start;
      if (select.value !== start && select.options.length) select.selectedIndex = 0;
      return { node: select, get: () => (select.value === "" ? undefined : JSON.parse(select.value)) };
    }
    const input = el("input", { type: "text", id, autocomplete: "off", autocapitalize: "off", spellcheck: "false",
      inputmode: typeof value === "number" ? "decimal" : undefined,
      value: value === null || value === undefined ? "" : String(value) });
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

  function listControl(key, value, id) {
    const numbers = value.every((v) => typeof v === "number");
    const text = value.join(", ");
    const control = value.length > 12 || text.length > 60
      ? el("textarea", { id, rows: Math.min(10, Math.ceil(text.length / 60) + 1), spellcheck: "false" })
      : el("input", { type: "text", id, autocomplete: "off", spellcheck: "false" });
    control.value = text;
    return {
      node: control,
      get: () => {
        const raw = control.value.trim();
        if (raw === "") return [];
        const parts = raw.split(numbers ? /[\s,;]+/ : /\s*[,;\n]\s*/).filter((p) => p !== "");
        return parts.map((p) => (numbers && NUMBER.test(p) ? Number(p) : p));
      },
      hint: numbers ? "Numbers separated by commas or spaces." : "Separate entries with commas.",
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
    return { node, get: made.get, wide: made.node.tagName === "TEXTAREA" };
  }

  function rowsControl(key, rows, ctx) {
    const holder = el("div");
    const getters = [];
    const template = JSON.parse(JSON.stringify(rows[0]));
    const one = label(key).replace(/([^s])s$/, "$1"); // "Conductors" -> "Conductor 1"
    function renumber() {
      holder.querySelectorAll(".row-head span").forEach((s, i) => { s.textContent = `${one} ${i + 1}`; });
      holder.querySelectorAll(".row-head button").forEach((b) => { b.disabled = getters.length < 2; });
    }
    function addRow(item) {
      const group = objectControl(item, {}, ctx);
      const entry = { get: group.get };
      const row = el("div", { class: "row" },
        el("div", { class: "row-head" }, el("span"),
          el("button", { type: "button", class: "quiet small", onclick: () => {
            getters.splice(getters.indexOf(entry), 1); row.remove(); renumber();
          } }, "Remove")),
        group.node);
      getters.push(entry);
      holder.append(row);
      renumber();
    }
    rows.forEach(addRow);
    const add = el("button", { type: "button", class: "quiet small", onclick: () => addRow(template) }, "Add another");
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

  function valueNode(value) {
    if (value === null || value === undefined) return "—";
    if (typeof value === "boolean") return value ? "Yes" : "No";
    if (Array.isArray(value)) {
      if (value.every((v) => v === null || typeof v !== "object")) return value.join(", ");
      return el("ul", { class: "nested" }, value.map((v) => el("li", {}, valueNode(v))));
    }
    if (typeof value === "object") {
      return el("ul", { class: "nested" }, Object.entries(value).map(([k, v]) => el("li", {}, `${label(k)}: `, valueNode(v))));
    }
    // A coded word such as over_two reads as words; numbers and sizes stay as the calculator wrote them.
    return typeof value === "string" && /^[a-z]+(_[a-z]+)+$/.test(value) ? value.replace(/_/g, " ") : String(value);
  }

  function inlineMd(text) {
    // Escape first, then allow bold and https links only.
    const safe = text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
    return safe
      .replace(/\\([\\`*_{}[\]()#+\-.!|])/g, "$1")
      .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
      .replace(/\[([^\]]+)\]\((https:\/\/[^)\s"]+)\)/g, '<a href="$2" rel="noopener">$1</a>');
  }

  function markdown(text) {
    const box = el("div", { class: "md" });
    let list = null;
    for (const line of text.split("\n")) {
      if (/^\s*-\s+/.test(line)) {
        if (!list) { list = el("ul"); box.append(list); }
        const li = el("li"); li.innerHTML = inlineMd(line.replace(/^\s*-\s+/, "")); list.append(li);
        continue;
      }
      list = null;
      if (!line.trim()) continue;
      const heading = line.match(/^#{1,6}\s+(.*)$/);
      const node = el(heading ? "h4" : "p");
      node.innerHTML = inlineMd(heading ? heading[1] : line);
      box.append(node);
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

  function showResult(box, result, form) {
    const out = [];
    if (!result.ok) {
      const added = [];
      for (const need of result.needs) {
        for (const key of namedInputs(need)) {
          if (form && !form.has(key)) { form.add(key); added.push(key); }
        }
      }
      out.push(el("div", { class: "needs", role: "alert" },
        el("h3", { text: "The calculator needs a change before it can run" }),
        el("ul", {}, result.needs.map((n) => el("li", { text: plain(n, form) }))),
        added.length ? el("p", { text: `Added ${added.length === 1 ? "a box" : "boxes"} to the form for ${added.map((k) => `“${label(k)}”`).join(", ")}. Fill in the one you measured and run it again.` }) : null));
      box.replaceChildren(...out);
      return;
    }
    out.push(verdict(result.checks, form && form.alternatives));
    out.push(el("h3", { class: "section", text: "The answer" }));
    out.push(el("dl", { class: "answer" }, Object.entries(result.answer)
      .filter(([k]) => !HIDDEN_ANSWER_KEYS.includes(k))
      .map(([k, v]) => el("div", {}, el("dt", { text: label(k) }), el("dd", {}, valueNode(v))))));
    if (result.figure_svg) {
      out.push(el("h3", { class: "section", text: "The picture" }));
      out.push(el("div", { class: "picture" }, el("img", {
        src: "data:image/svg+xml;charset=utf-8," + encodeURIComponent(result.figure_svg),
        alt: `Drawing produced by the calculator for ${result.title || "this job"}` })));
    }
    if (result.checks.length) {
      out.push(el("h3", { class: "section", text: "Checks" }));
      out.push(el("ul", { class: "checks" }, result.checks.map((c) => el("li", {},
        el("span", { class: `badge ${c.state}`, text: c.state.toUpperCase() }),
        el("div", {}, el("div", { class: "name", text: c.name }), c.detail ? el("div", { class: "detail", text: c.detail }) : null)))));
    }
    if (result.warnings.length) {
      out.push(el("h3", { class: "section", text: "Watch for" }));
      out.push(el("ul", { class: "warnings" }, result.warnings.map((w) => el("li", { text: w }))));
    }
    if (result.steps.length) {
      out.push(el("h3", { class: "section", text: "The work" }));
      out.push(el("ol", { class: "steps" }, result.steps.map((s) => el("li", {},
        el("div", { text: s.label }),
        s.formula ? el("span", { class: "formula", text: s.formula }) : null,
        s.substitution ? el("span", { class: "subst", text: s.substitution }) : null,
        s.result ? el("span", { class: "res", text: `= ${s.result}` }) : null))));
    }
    if (result.kind === "toolkit" && result.worksheet) {
      out.push(el("h3", { class: "section", text: "The work" }));
      out.push(markdown(result.worksheet));
    } else if (result.worksheet) {
      const pre = el("pre", { text: result.worksheet });
      const copy = el("button", { type: "button", class: "quiet small", onclick: async () => {
        try { await navigator.clipboard.writeText(result.worksheet); copy.textContent = "Copied"; }
        catch { copy.textContent = "Select the text to copy"; }
      } }, "Copy worksheet");
      out.push(el("details", { class: "sheet" }, el("summary", { text: "Full worksheet, as the agent prints it" }),
        el("div", { class: "actions" }, copy), pre));
    }
    box.replaceChildren(...out.filter(Boolean));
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
      return made;
    };
    let built = fresh();
    const formBody = el("div", {}, built.node);
    const reset = el("button", { type: "button", class: "quiet", onclick: () => {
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
    worker.onerror = (event) => {
      status.hidden = false;
      status.classList.add("error");
      status.querySelector(".msg").textContent = `The calculator could not start in this browser (${event.message || "worker error"}).`;
    };
    worker.postMessage({ type: "init", bundle: manifest.bundle, kind: tool.kind });

    form.addEventListener("submit", (event) => {
      event.preventDefault();
      if (run.disabled) return;
      run.disabled = true;
      run.textContent = "Working…";
      const id = ++nextId;
      waiting.set(id, (msg) => {
        run.disabled = false;
        run.textContent = "Run the calculator";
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

  window.Spellbook = { index, card, plain, label, namedInputs };
})();
