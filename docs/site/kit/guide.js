// The walk-through: training wheels for a card. Someone new gets one thing on the screen at a time: a guess
// on the practice job, a wire added until it fails, then their own job as a few short questions. The full card
// is the same page underneath, one tap away, and always holds the same job.
//
// Words and pixels only. Every figure and every verdict comes from the calculator's own result, read the way
// the card's scene reads it (scene.headline and headlineState), so a walk-through can never look better than
// the card. What a card says at each step is in guides/<tool>.js; this file only runs the steps.
//
// A guide gives:
//   steps      the three names on the progress line
//   terms      { word: what it means }, shown when someone taps the word; text marks one as [word]
//   guess      { title, say(inputs) -> [text], ask, yes, no, right, wrong, why }; yes is right when the job passes
//   turn       { title, say(inputs) -> [text], label, unit, min, max, get(inputs), set(inputs, n),
//                over(result) -> [text], fix(inputs, result) -> { label, inputs, after } | null }
//   questions  [{ id, title, where, tag, options(answers) -> [{ value, label, note, told, wide }], few }]
//   tag        a piece of the print, in parts, so each question can point at its own part
//   run(answers, ask) -> inputs        ask(inputs) runs the calculator without showing it
//   against(result, inputs) -> text   the limit the answer was held to, in words
//   outcome(result, answers, inputs) -> { lead, todo: [text], next: { label, answers } | null, ask: { say, options } | null }
//   counted(answers) -> [text]         what the answer took for granted
//   more       [{ text, href, link }]  what this card does not check

import { svg, clear, defs, headlineState, STATE_WORDS } from "./stage.js";
import { WALK_KEY } from "./instrument.js";

function el(tag, attrs, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs || {})) {
    if (value === undefined || value === null || value === false) continue;
    if (key === "class") node.className = value;
    else if (key === "text") node.textContent = value;
    else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else node.setAttribute(key, value === true ? "" : value);
  }
  for (const child of children.flat()) if (child !== null && child !== undefined && child !== false) node.append(child);
  return node;
}

// A size or a wire type stays on one line: never "1-" at the end of one and "1/2" on the next.
const unbroken = (text) => String(text).split(/(\d+-\d+\/\d+"?|[A-Z]+-\d)/).map((part, i) => (i % 2 ? el("span", { class: "walk-size", text: part }) : part));

const clone = (v) => JSON.parse(JSON.stringify(v));

export function mount(ctx, api, scene, guide, { open = false } = {}) {
  const page = ctx.slot.parentElement;
  const progress = el("ol", { class: "walk-steps" }, guide.steps.map((name, i) =>
    el("li", {}, el("b", { text: String(i + 1) }), ` ${name}`)));
  const words = el("div", { class: "walk-words" });
  const drawing = svg("svg", { class: "stage stage-tall walk-stage", viewBox: scene.plainView.join(" "), role: "img" });
  const picture = el("figure", { class: "walk-pic" }, drawing);
  const everything = el("button", { type: "button", class: "quiet walk-all", text: "Show everything", onclick: () => leave(true) });
  const root = el("section", { class: "walk", "aria-label": `${ctx.card.title}, step by step`, hidden: true },
    el("div", { class: "walk-top" }, progress, everything),
    el("div", { class: "walk-body" }, picture, words));
  page.prepend(root);
  const enter = el("button", { type: "button", class: "card-walk", text: "New to this? Walk me through it", onclick: () => start(true) });
  ctx.question.after(enter);

  let screen = null;        // "guess", "turn", a question's id, or "result"; null while the full card shows
  let answers = {};
  let job = Date.now();     // which set of answers: "Do another job" starts a new one
  let kept = null;          // the person's own job, given back to the full card when the walk-through closes
  let last = null;          // the last frame drawn, for the picture's own motion
  let token = 0;            // the newest thing asked for; an older answer is dropped
  let update = null;

  // ---------- the picture and the calculator ----------

  function draw(inputs, result) {
    if (!update) {
      clear(drawing);
      defs(drawing, "walk");
      const group = svg("g", { class: "stage-root" });
      drawing.append(group);
      const [w, h] = scene.tall;
      update = scene.build({ svg: drawing, root: group, layout: "tall", w, h, thumb: false, plain: true });
    }
    const frame = { inputs, result, previous: last, thumb: false, moving: false, layout: "tall", sweep: null };
    try {
      update(frame);
      drawing.setAttribute("aria-label", scene.describe ? scene.describe(frame) : ctx.card.title);
    } catch (error) { console.error(error); }
    last = { ...frame, previous: null };
  }

  function read(inputs, result) {
    let head = null;
    try { head = scene.headline({ inputs, result }); } catch (error) { console.error(error); }
    return { head, ...headlineState(head, result, scene) };
  }

  const busy = el("p", { class: "walk-busy", role: "status", hidden: true });
  // Puts a job in the form, so the full card holds it too, and waits for its answer. Null when a newer one took over.
  async function work(inputs) {
    const mine = ++token;
    if (ctx.live.state === "failed") { trouble(ctx.live.error); return null; }
    const slow = setTimeout(() => {
      if (mine !== token || ctx.live.state === "failed") return;
      busy.textContent = ctx.live.state === "ready" ? "Working…" : "Starting the calculator. The first time takes a few seconds.";
      busy.classList.remove("is-trouble");
      busy.hidden = false;
      root.classList.add("is-busy");   // the answer on screen is the last job's until this one is in
    }, 200);
    // The card runs its own job the moment Python is up, which would overtake one asked for earlier: wait for
    // that, and ask again if something else on the page still got in first.
    await api.ready;
    let result = null;
    for (let tries = 0; tries < 3 && !result && mine === token; tries++) result = await api.apply(clone(inputs));
    clearTimeout(slow);
    if (mine !== token) return null;
    busy.hidden = true;
    root.classList.remove("is-busy");
    if (ctx.live.state === "failed") { trouble(ctx.live.error); return null; }
    if (!result) { trouble("The calculator did not answer. Reload the page and try again."); return null; }
    if (!result.ok) { trouble(result.needs.map((n) => ctx.plain(n)).join(" ")); return null; }
    draw(inputs, result);
    return result;
  }
  function trouble(text) {
    busy.textContent = text;
    busy.hidden = false;
    busy.classList.add("is-trouble");
  }
  ctx.live.on("failed", (msg) => { if (screen) trouble(msg.error); });

  // ---------- pieces ----------

  // Text with [word] in it: the word becomes a button that opens its meaning under the paragraph.
  function say(text, cls = "") {
    const meaning = el("span", { class: "walk-meaning", role: "status", hidden: true });
    const p = el("p", { class: cls });
    let shown = null;
    for (const part of String(text).split(/(\[[^\]]+\])/)) {
      const word = /^\[(.+)\]$/.exec(part);
      if (!word || !guide.terms[word[1]]) { p.append(...unbroken(word ? word[1] : part)); continue; }
      const button = el("button", { type: "button", class: "walk-term", "aria-expanded": "false", text: word[1] });
      button.addEventListener("click", () => {
        const on = shown !== button;
        p.querySelectorAll(".walk-term").forEach((b) => b.setAttribute("aria-expanded", String(on && b === button)));
        shown = on ? button : null;
        meaning.hidden = !on;
        meaning.replaceChildren(...(on ? [el("b", { text: `${word[1]}: ` }), guide.terms[word[1]]] : []));
      });
      p.append(button);
    }
    p.append(meaning);
    return p;
  }

  function verdict(inputs, result, lead) {
    const { head, state, word } = read(inputs, result);
    const limit = guide.against ? guide.against(result, inputs) : "";
    return el("div", { class: `walk-verdict st-${state}` },
      lead ? el("p", { class: "walk-lead" }, unbroken(lead)) : null,
      el("p", { class: "walk-figure" },
        el("span", { class: "walk-word" }, el("i", { class: `st-chip st-${state}`, "aria-hidden": "true" }), word || STATE_WORDS[state]),
        head ? el("span", { class: "walk-num", text: `${head.value} ${head.unit || ""}`.trim() }) : null),
      limit ? el("p", { class: "walk-limit", text: limit }) : null);
  }

  const button = (text, onclick, cls = "primary") => el("button", { type: "button", class: `${cls} walk-btn`, text, onclick });
  const heading = (text) => el("h2", { tabindex: "-1", text });
  const backButton = () => button("Back", () => history.back(), "quiet");

  // ---------- the screens ----------

  function showGuess() {
    const after = el("div", { class: "walk-after", "aria-live": "polite" });
    const choose = el("div", { class: "walk-pair" });
    const start = clone(api.example);
    const g = guide.guess;
    const pickOne = async (yes, tapped) => {
      const result = last && same(last.inputs, start) ? last.result : await work(start);
      if (!result || screen !== "guess") return;
      const right = (read(start, result).state === "pass") === yes;
      for (const b of choose.children) { b.disabled = true; b.classList.toggle("is-picked", b === tapped); }
      after.replaceChildren(verdict(start, result, right ? g.right : g.wrong), say(g.why),
        el("div", { class: "walk-actions" }, button(g.next, () => go("turn"))));
      reveal(after);
    };
    for (const [text, yes] of [[g.yes, true], [g.no, false]]) {
      const b = button(text, () => pickOne(yes, b), "walk-choice");
      choose.append(b);
    }
    words.append(el("p", { class: "walk-kicker", text: "A practice job" }), heading(g.title),
      ...g.say(start).map((t) => say(t)), el("p", { class: "walk-ask", text: g.ask }), choose, busy, after);
    // The card's own job comes with the page, so the picture and the guess work before Python has loaded.
    if (!last || !same(last.inputs, start)) {
      const job = api.job();
      if (job && same(job.inputs, start) && job.result.ok) draw(start, job.result);
      else if (touchedForm()) work(start);
    }
  }

  function showTurn() {
    const t = guide.turn;
    let inputs = clone(api.example);
    const count = el("output", { class: "walk-count" });
    const less = el("button", { type: "button", class: "walk-step", "aria-label": `One less ${t.unit}`, text: "−", onclick: () => move(-1) });
    const more = el("button", { type: "button", class: "walk-step", "aria-label": `One more ${t.unit}`, text: "+", onclick: () => move(1) });
    const after = el("div", { class: "walk-after", "aria-live": "polite" });
    const onward = button(guide.turn.next, () => go(guide.questions[0].id), "quiet");
    const move = (by) => set(t.set(clone(inputs), Math.min(t.max, Math.max(t.min, t.get(inputs) + by)))).then(() => reveal(after));
    async function set(next, note = "") {
      if (!same(next, inputs)) api.touch();
      inputs = next;
      const n = t.get(inputs);
      count.replaceChildren(el("b", { text: String(n) }), ` ${t.label(n)}`);
      less.disabled = n <= t.min;
      more.disabled = n >= t.max;
      const result = last && same(last.inputs, inputs) ? last.result : await work(inputs);
      if (!result || screen !== "turn") return;
      const { state } = read(inputs, result);
      const over = state === "fail";
      const fix = over ? t.fix(inputs, result) : null;
      after.replaceChildren(verdict(inputs, result, note),
        ...(over ? t.over(result).map((x) => say(x)) : []),
        fix ? el("div", { class: "walk-actions" }, button(fix.label, () => { onward.className = "primary walk-btn"; set(fix.inputs, fix.after).then(() => reveal(after)); })) : "");
    }
    words.append(el("p", { class: "walk-kicker", text: "Same practice job" }), heading(t.title), ...t.say(inputs).map((x) => say(x)),
      el("div", { class: "walk-stepper", role: "group", "aria-label": t.title }, less, count, more), busy, after,
      el("div", { class: "walk-actions walk-foot" }, onward, backButton()));
    set(inputs);
  }

  function showQuestion(q, i) {
    const options = q.options(answers);
    const list = el("div", { class: `walk-options${q.few ? " is-few" : ""}` }, options.map((o) =>
      el("button", { type: "button", class: `walk-option${o.wide ? " is-wide" : ""}`, "aria-pressed": String(answers[q.id] === o.value), onclick: () => {
        api.touch();   // from here on a new version of the page asks before it reloads
        answers[q.id] = o.value;
        delete answers.said;
        history.replaceState(entry(q.id), "");   // so Back shows this question with its answer
        const open = guide.questions.find((x) => !(x.id in answers) || !x.options(answers).some((y) => y.value === answers[x.id]));
        go(open ? open.id : "result");
      } }, el("b", { text: o.label }), o.note ? el("span", { text: o.note }) : null)));
    words.append(el("p", { class: "walk-kicker", text: `Your job: question ${i + 1} of ${guide.questions.length}` }), heading(q.title),
      el("div", { class: "walk-where" }, el("b", { text: "Where to look" }), say(q.where),
        q.tag === undefined ? null : el("p", { class: "walk-tag" }, el("span", { class: "walk-tag-say", text: "On a print it reads like this: " }),
          el("span", { class: "walk-tag-line" }, guide.tag.map((part, k) => el(k === q.tag ? "mark" : "span", { text: part }))))),
      list, el("div", { class: "walk-actions walk-foot" }, backButton()));
  }

  async function showResult() {
    const body = el("div", { class: "walk-after", "aria-live": "polite" });
    words.append(el("p", { class: "walk-kicker", text: "Your job" }), heading("Here is your answer"), busy, body);
    const mine = ++token;
    let inputs;
    try {
      inputs = await guide.run(answers, async (trial) => {
        if (ctx.live.state !== "ready") { busy.textContent = "Starting the calculator. The first time takes a few seconds."; busy.hidden = false; }
        const out = await ctx.live.call(trial);
        if (out.failed || out.error || !out.result || !out.result.ok) throw new Error(out.error || (out.result && out.result.needs.map((n) => ctx.plain(n)).join(" ")) || "The calculator stopped.");
        return out.result;
      });
    } catch (error) {
      if (mine === token && screen === "result") trouble(error.message);
      return;
    }
    if (mine !== token || screen !== "result") return;
    kept = clone(inputs);
    const result = await work(inputs);
    if (!result || screen !== "result") return;
    const said = guide.outcome(result, answers, inputs);
    const rows = guide.questions.map((q) => {
      const o = q.options(answers).find((x) => x.value === answers[q.id]);
      return el("li", {}, el("span", { text: q.short }), el("b", {}, unbroken(o ? o.told || o.label : "")),
        el("button", { type: "button", class: "quiet walk-change", "aria-label": `Change ${q.short}`, text: "Change", onclick: () => go(q.id) }));
    });
    body.replaceChildren(verdict(inputs, result, said.lead), ...said.todo.map((x) => say(x)),
      ...(said.ask ? [el("p", { class: "walk-ask", text: said.ask.say }), el("div", { class: "walk-pair" }, said.ask.options.map((o) =>
        button(o.label, () => { answers.said = o.value; redo(); }, "walk-choice")))] : []),
      ...(said.next ? [el("div", { class: "walk-actions" }, button(said.next.label, () => { Object.assign(answers, said.next.answers); redo(); }))] : []),
      el("h3", { text: "Still to check" }), el("ul", { class: "walk-more" }, guide.more.map((m) =>
        el("li", {}, `${m.text} `, m.href ? el("a", { href: m.href, text: m.link }) : null))),
      el("h3", { text: "What you told me" }), el("ul", { class: "walk-told" }, rows),
      ...guide.counted(answers).map((x) => el("p", { class: "walk-note", text: x })),
      el("div", { class: "walk-actions walk-foot" }, button("See all the work", () => leave(false)),
        button("Do another job", () => { answers = {}; job = Date.now(); go(guide.questions[0].id); }, "quiet")));
  }

  // ---------- moving between them ----------

  const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
  const touchedForm = () => api.touched() || Boolean(api.job());

  function render(id, focus = true) {
    screen = id;
    token++;
    busy.hidden = true;
    busy.classList.remove("is-trouble");
    root.classList.remove("is-busy");
    words.replaceChildren();
    const q = guide.questions.findIndex((x) => x.id === id);
    const at = id === "guess" ? 0 : id === "turn" ? 1 : 2;
    [...progress.children].forEach((li, i) => {
      li.className = i < at ? "is-done" : "";
      if (i === at) li.setAttribute("aria-current", "step"); else li.removeAttribute("aria-current");
    });
    root.classList.toggle("no-pic", q >= 0);
    root.hidden = false;
    document.body.classList.add("in-walk");
    if (id === "guess") showGuess();
    else if (id === "turn") showTurn();
    else if (id === "result") showResult();
    else showQuestion(guide.questions[q], q);
    if (ctx.live.state === "failed") trouble(ctx.live.error);
    if (!focus) return;
    window.scrollTo(0, 0);
    words.querySelector("h2").focus({ preventScroll: true });
  }

  // Each screen is a step in the browser's own history, so the phone's Back button goes back one screen. The
  // answers ride along, so a reload, or Back from another card, lands on the same screen with nothing lost.
  const entry = (id) => ({ walk: id, job, answers: { ...answers } });
  function go(id) {
    history.pushState(entry(id), "");
    render(id);
  }
  function redo() {
    history.replaceState(entry("result"), "");
    render("result");
  }
  function reopen(was, focus) {
    // Back to a question of the same job keeps every answer given since; an answer shows the job it was for.
    if (was.job !== job || was.walk === "result") { answers = { ...was.answers }; job = was.job; }
    const id = was.walk;
    const first = guide.questions.find((q) => !(q.id in answers));
    const known = id === "guess" || id === "turn" || guide.questions.some((q) => q.id === id) || (id === "result" && !first);
    render(known ? id : first ? first.id : "guess", focus);
  }
  function keep() {
    kept = api.touched() || (api.linked && api.linked.ok) ? api.inputs() : null;
  }

  function start(push) {
    keep();
    answers = {};
    job = Date.now();
    remember("on");
    if (push) go("guess");
    else {
      // The full card gives the first answer as soon as the page has it, before Python.
      api.on("frame", (frame) => { if ((screen === "guess" || screen === "turn") && !last && same(frame.inputs, api.example)) draw(clone(frame.inputs), frame.result); });
      // The address keeps the card and drops ?walk, so a reload or a sent link opens the way it was last left.
      const url = new URL(location.href);
      const was = url.searchParams.has("walk") ? null : history.state;
      url.searchParams.delete("walk");
      if (was && was.walk) { reopen(was, false); return; }
      history.replaceState(entry("guess"), "", url);
      render("guess", false);
    }
  }

  function showCard() {
    screen = null;
    token++;
    root.hidden = true;
    document.body.classList.remove("in-walk");
    // The practice job was on loan: the person's own numbers go back.
    if (kept && !same(kept, api.inputs())) api.apply(kept);
    kept = null;
    window.scrollTo(0, 0);
  }

  function leave(always) {
    if (always) remember("off");
    history.pushState({ walk: null }, "");
    showCard();
    page.querySelector(".inst")?.setAttribute("tabindex", "-1");
    page.querySelector(".inst")?.focus({ preventScroll: true });
  }

  function remember(how) {
    try { localStorage.setItem(WALK_KEY, how); } catch { /* private window: the card opens on the walk-through again */ }
  }

  window.addEventListener("popstate", (event) => {
    const id = event.state && event.state.walk;
    if (!id) { if (screen) showCard(); return; }
    if (!screen) keep();
    reopen(event.state);
  });

  // On a phone the answer can land under the fold: bring it up, only as far as it takes.
  function reveal(node) {
    const smooth = !matchMedia("(prefers-reduced-motion: reduce)").matches;
    requestAnimationFrame(() => node.scrollIntoView({ block: "nearest", behavior: smooth ? "smooth" : "auto" }));
  }

  if (open) start(false);
  return { start, get screen() { return screen; } };
}
