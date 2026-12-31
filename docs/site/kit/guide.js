// The walk-through: training wheels for a card. Someone new gets one thing on the screen at a time: a guess
// on the practice job, a wire added until it fails, then their own job as a few short questions. The full card
// is the same page underneath, one tap away, and always holds the same job.
//
// Words and pixels only. Every figure and every verdict comes from the calculator's own result, read the way
// the card's scene reads it (scene.headline and headlineState), so a walk-through can never look better than
// the card. What a card says at each step is in guides/<tool>.js; this file only runs the steps.
//
// A guide gives:
//   picture    { view: [x, y, w, h], build(root) -> update(frame), describe(inputs) -> text }: one bold subject with
//              what was given written on it. frame is { inputs, result, reveal }: until reveal is true (the guess
//              is not made yet) nothing drawn may give the answer away. Left out: the scene's own tall picture
//              with stage.plain set, cropped to scene.plainView.
//   steps      the three names on the progress line
//   terms      { word: what it means }, shown when someone taps the word; text marks one as [word]
//   guess      { title, say(inputs) -> [text], ask, choices: [{ label, right(result, inputs) }], right, wrong, why, next }
//              yes and no in place of choices: yes is right when the job passes
//   turn       { title, say(inputs) -> [text], unit, label(n, inputs), get(inputs), set(inputs, n), next,
//                min, max, by  or  values: [...]     what - and + step through
//                show(n) -> text                     the value as it reads on the counter; else the number
//                less, more                          what - and + do, for a screen reader
//                over(result, inputs) -> [text]      said when it fails
//                under(result, inputs) -> [text]     said when it does not
//                fix(inputs, result) -> { label, inputs, after } | null }   offered when it fails
//   questions  [{ id, short, title, where, tag | show, when(answers), few, told(answers),
//                 options(answers) -> [{ value, label, note, told, wide }]
//                 fields(answers) -> [{ id, label, unit, min, max, whole, optional, note }], many
//                 check(values, answers) -> what is wrong, in words, or "" }]
//              A question has options, fields, or both. An option's answer is its value; the fields' answer is
//              { field id: number }, a blank optional one left out. A question whose when() is false is not asked.
//   tag        a piece of the print, in parts, so each question can point at its own part (question.tag)
//              question.show = { say, parts, mark } is one question's own: a nameplate, a label, a bill
//   run(answers, ask) -> inputs        ask(inputs) runs the calculator without showing it
//   against(result, inputs) -> text    the limit the answer was held to, in words
//   outcome(result, answers, inputs) -> { good, lead, todo: [text], next: { label, answers } | null, ask: { say, options } | null }
//              good is true only when the lead tells the person it works; tests hold that to the calculator's verdict
//   counted(answers, result) -> [text] what the answer took for granted
//   more       [{ text, href, link }]  what this card does not check
//   refused(needs, inputs) -> text     optional: the calculator's reasons for not running, in plainer words
//   practice   { say, found: { question id: what you find }, answers }   a made-up job for someone with none of their
//              own: each question shows what is there to be read, and only the answer it gives is taken.
//              filled: [question ids] whose boxes are typed in already, for a long list
// answers holds only the questions this job is asked, plus said, the reply to an outcome's ask.
// tests/test_walks.py runs every guide: each choice, the ends of each field, and a spread of whole jobs.

import { svg, clear, defs, headlineState, STATE_WORDS } from "./stage.js";
import { WALK_KEY } from "./instrument.js";
import { asked, firstOpen, fromLink, given, isFields, sameAnswer, told, wrongField, wrongWith } from "./questions.js";
import { cardAfter, jobOf } from "../path/jobs.js";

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
    el("li", {}, el("b", { text: String(i + 1) }), el("span", { class: "walk-step-name", text: ` ${name}` }))));
  const words = el("div", { class: "walk-words" });
  const view = guide.picture ? guide.picture.view : scene.plainView;
  const drawing = svg("svg", { class: "stage stage-tall walk-stage", viewBox: view.join(" "), role: "img" });
  drawing.style.setProperty("--ratio", view[2] / view[3]);
  const beside = matchMedia("(min-width: 800px), (min-width: 560px) and (max-height: 500px)");   // site.css sets the picture beside the words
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
  let made = false;         // the answers are for the guide's made-up job, not the person's own
  let checking = null;      // { unread } while answers that came in a link wait for the person to say they are right
  let kept = null;          // the person's own job, given back to the full card when the walk-through closes
  let last = null;          // the last frame drawn, for the picture's own motion
  let token = 0;            // the newest thing asked for; an older answer is dropped
  let update = null;
  let guessed = false;      // the practice guess is made: the picture may show how it came out

  // ---------- the picture and the calculator ----------

  function draw(inputs, result) {
    if (!update) {
      clear(drawing);
      defs(drawing, "walk");
      const group = svg("g", { class: "stage-root" });
      drawing.append(group);
      const [w, h] = scene.tall;
      update = guide.picture ? guide.picture.build(group) : scene.build({ svg: drawing, root: group, layout: "tall", w, h, thumb: false, plain: true });
    }
    const frame = { inputs, result, previous: last, thumb: false, moving: false, layout: "tall", sweep: null, reveal: screen !== "guess" || guessed };
    try {
      update(frame);
      // The kit's bars name the full card's hatching, and a browser won't paint from a drawing that is hidden.
      for (const n of drawing.querySelectorAll('[fill*="#hatch-"], [style*="#hatch-"]')) for (const key of ["fill", "style"]) {
        const was = n.getAttribute(key);
        if (was) n.setAttribute(key, was.replace(/#(hatch-(?:fail|hold|off))(?=["')])/g, "#$1walk"));
      }
      frameUp(frame.reveal);
      drawing.setAttribute("aria-label", guide.picture ? guide.picture.describe(inputs) : scene.describe ? scene.describe(frame) : ctx.card.title);
    } catch (error) { console.error(error); }
    last = { ...frame, previous: null };
  }

  // Until the guess is made, the answer's part of the picture is blank. Where the picture sits over the words that
  // room goes to them, so the buttons come up with the question; the picture keeps its scale.
  function frameUp(reveal) {
    const [x, y, w, h] = view;
    let tall = h;
    if (!reveal && !beside.matches && !root.hidden) {
      const box = drawing.lastElementChild.getBBox();
      if (box.height) tall = Math.min(h, Math.max(h / 2, Math.ceil(box.y + box.height - y + 12)));
    }
    drawing.setAttribute("viewBox", [x, y, w, tall].join(" "));
    drawing.style.setProperty("--shape", w / tall);
  }
  beside.addEventListener("change", () => frameUp(!last || last.reveal));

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
      reveal(busy);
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
    if (!result.ok) { trouble(refusal(result, inputs)); return null; }
    draw(inputs, result);
    return result;
  }
  // The calculator would not run this job: its reason, in the guide's words where the guide has them.
  const refusal = (result, inputs) => (guide.refused && guide.refused(result.needs, inputs)) || result.needs.map((n) => ctx.plain(n)).join(" ");
  function trouble(text) {
    root.classList.remove("is-busy");
    busy.textContent = text;
    busy.hidden = false;
    busy.classList.add("is-trouble");
    // The question is too tall now to wait at the screen's foot: it goes back under the story, and the page moves
    // down to it, so the reason and the buttons are both on screen.
    if (words.querySelector(".walk-asking")) { letGo(); reveal(busy); }
  }
  // The practice guess and its answer came with the page and need no calculator: the next step says so instead.
  const needed = () => screen !== "guess" || !(last && same(last.inputs, api.example));
  ctx.live.on("failed", (msg) => { if (screen && needed()) trouble(msg.error); });

  // On a phone the guess and its buttons wait at the screen's foot (site.css), but only where the title shows over
  // them: on a short or zoomed screen they stay under the story. --asking is the height they take, for what scrolls.
  let waits = false;
  function pin() {
    const asking = waits && words.querySelector(".walk-asking");
    if (!asking) return;
    asking.classList.add("is-open");
    const sticky = getComputedStyle(asking).position === "sticky";
    const over = document.documentElement.clientHeight - asking.offsetHeight;
    const open = !sticky || words.querySelector("h2").getBoundingClientRect().bottom + window.scrollY + 8 <= over;
    asking.classList.toggle("is-open", open);
    root.style.setProperty("--asking", `${sticky && open ? asking.offsetHeight : 0}px`);
  }
  function letGo() {
    waits = false;
    words.querySelector(".walk-asking").classList.remove("is-open");
    root.style.setProperty("--asking", "0px");
  }
  window.addEventListener("resize", pin);
  if (globalThis.ResizeObserver) new ResizeObserver(() => requestAnimationFrame(pin)).observe(root);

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
        if (on) reveal(meaning);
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
    const passes = (result) => read(start, result).state === "pass";
    const choices = g.choices || [{ label: g.yes, right: passes }, { label: g.no, right: (result) => !passes(result) }];
    const text = (v, result) => (typeof v === "function" ? v(result, start) : v);
    const pickOne = async (choice, tapped) => {
      const result = last && same(last.inputs, start) ? last.result : await work(start);
      if (!result || screen !== "guess") return;
      const right = choice.right(result, start);
      guessed = true;
      const was = choose.getBoundingClientRect().top;
      draw(start, result);
      letGo();
      for (const b of choose.children) { b.disabled = true; b.classList.toggle("is-picked", b === tapped); }
      after.replaceChildren(verdict(start, result, text(right ? g.right : g.wrong, result)), say(text(g.why, result)),
        el("div", { class: "walk-actions" }, button(g.next, () => go("turn"))));
      // The picture grew and the question let go of the screen's foot: the buttons stay under the thumb.
      window.scrollBy(0, choose.getBoundingClientRect().top - was);
      reveal(after);
    };
    for (const choice of choices) {
      const b = button(choice.label, () => pickOne(choice, b), "walk-choice");
      choose.append(b);
    }
    if (choices.length > 2) choose.classList.add(choices.every((c) => c.label.length < 9) ? "is-short" : "is-many");
    // What the calculator is doing, or why it can't start, is said with the buttons, where it can be seen.
    const asking = el("div", { class: "walk-asking" }, el("p", { class: "walk-ask", text: g.ask }), choose, busy);
    words.append(el("p", { class: "walk-kicker", text: "A practice job" }), heading(g.title),
      ...g.say(start).map((t) => say(t)), asking, after);
    waits = !choose.classList.contains("is-many");
    // The card's own job comes with the page, so the picture and the guess work before Python has loaded.
    guessed = false;
    if (last && same(last.inputs, start)) draw(start, last.result);
    else {
      const job = api.job();
      if (job && same(job.inputs, start) && job.result.ok) draw(start, job.result);
      else if (touchedForm()) work(start);
    }
  }

  function showTurn() {
    const t = guide.turn;
    let inputs = clone(api.example);
    let answered = null;   // the setting the answer on this screen is for
    const count = el("output", { class: "walk-count" });
    const less = el("button", { type: "button", class: "walk-step", "aria-label": t.less || `One less ${t.unit}`, text: "−", onclick: () => move(-1) });
    const more = el("button", { type: "button", class: "walk-step", "aria-label": t.more || `One more ${t.unit}`, text: "+", onclick: () => move(1) });
    const after = el("div", { class: "walk-after", "aria-live": "polite" });
    const onward = button(t.next, () => go(guide.questions[0].id), "quiet");
    const values = t.values || Array.from({ length: Math.round((t.max - t.min) / (t.by || 1)) + 1 }, (_, i) => t.min + i * (t.by || 1));
    const at = () => values.findIndex((v) => String(v) === String(t.get(inputs)));
    const move = (by) => set(t.set(clone(inputs), values[Math.min(values.length - 1, Math.max(0, at() + by))])).then((shown) => shown && reveal(after));
    const showCount = () => {
      const n = t.get(inputs);
      count.replaceChildren(el("b", { text: t.show ? t.show(n, inputs) : n.toLocaleString("en-US") }), ` ${t.label(n, inputs)}`);
      less.disabled = at() <= 0;
      more.disabled = at() >= values.length - 1;
    };
    async function set(next, note = "", opening = false) {
      if (!same(next, inputs)) api.touch();
      inputs = next;
      showCount();
      // The answer drawn last will do only as the screen opens. After a tap, the answer for the setting just left may
      // still be on its way: each tap asks for its own, and only the newest is shown.
      const had = opening && last && same(last.inputs, inputs) ? last : null;
      if (had && !had.reveal) draw(inputs, had.result);   // Back to the guess, then Forward: the picture was hiding its answer
      const result = had ? had.result : await work(inputs);
      if (screen !== "turn" || inputs !== next) return;
      if (!result) {
        // No answer for this setting: the counter goes back to the one the picture and the answer are for.
        if (answered && busy.classList.contains("is-trouble")) { inputs = answered; showCount(); reveal(busy); }
        return;
      }
      answered = inputs;
      const { state } = read(inputs, result);
      const over = state === "fail";
      const fix = over && t.fix ? t.fix(inputs, result) : null;
      after.replaceChildren(verdict(inputs, result, note),
        ...((over ? t.over && t.over(result, inputs) : t.under && t.under(result, inputs)) || []).map((x) => say(x)),
        fix ? el("div", { class: "walk-actions" }, button(fix.label, () => { onward.className = "primary walk-btn"; set(fix.inputs, fix.after).then((shown) => shown && reveal(after)); })) : "");
      return true;
    }
    words.append(el("p", { class: "walk-kicker", text: "Same practice job" }), heading(t.title), ...t.say(inputs).map((x) => say(x)),
      el("div", { class: "walk-stepper", role: "group", "aria-label": t.title }, less, count, more), busy, after,
      el("div", { class: "walk-actions walk-foot" }, onward, backButton()));
    set(inputs, "", true);
  }

  // An answer given: on to the next question still open, or to the answer.
  function answer(q, value) {
    if (made && !sameAnswer(value, guide.practice.answers[q.id])) { missed(q); return; }
    api.touch();   // from here on a new version of the page asks before it reloads
    answers[q.id] = value;
    delete answers.said;
    history.replaceState(entry(q.id), "");   // so Back shows this question with its answer
    const open = firstOpen(guide, answers);
    go(checking ? "given" : open ? open.id : "result");
  }

  // Answers that came in the card's address (questions.js fromLink). Somebody else typed them, an agent most
  // likely, so they are read back before anything is figured, and whatever is missing shows as not given.
  function showGiven() {
    const open = firstOpen(guide, answers), known = given(guide, answers);
    const rows = asked(guide, answers).map((q) => {
      const have = q.id in known, odd = !have && checking.unread.find((u) => u.id === q.id);
      return el("li", {}, el("span", { text: q.short }),
        have ? el("b", {}, unbroken(told(guide, q, answers))) : el("span", { class: "walk-missing", text: odd ? `“${odd.said}” isn't a choice here. You'll pick it next.` : "Not given. You'll be asked next." }),
        have ? el("button", { type: "button", class: "quiet walk-change", "aria-label": `Change ${q.short}`, text: "Change", onclick: () => go(q.id) }) : null);
    });
    words.append(el("p", { class: "walk-kicker", text: "Filled in from your link" }), heading("Is this your job?"),
      say("Check every line against the job. One wrong number makes a wrong answer."), el("ul", { class: "walk-told" }, rows),
      el("div", { class: "walk-actions walk-foot" }, button(open ? "Yes, keep going" : "Yes, work it out", () => { checking = null; api.touch(); go(open ? open.id : "result"); }),
        button("No, start over", () => { begin(false); go(guide.questions[0].id); }, "quiet")));
  }

  // On the made-up job the answer is there to be read: a wrong one is sent back to it.
  function missed(q) {
    const box = words.querySelector(".walk-found");
    box.querySelector(".walk-wrong").textContent = q.options && !q.fields ? "Not that one. Read it again." : "That isn't what it says. Read it again.";
    box.querySelector(".walk-wrong").hidden = false;
    reveal(box);
  }
  function begin(practice) {
    answers = {};
    job = Date.now();
    made = practice;
    checking = null;
  }

  function numbers(q) {
    const typed = made && !(q.id in answers) && (guide.practice.filled || []).includes(q.id) ? guide.practice.answers[q.id] : answers[q.id];
    const was = isFields(typed) ? typed : {};
    const fields = q.fields(given(guide, answers));
    const wrong = el("p", { class: "walk-wrong", role: "alert", hidden: true, id: "walk-wrong" });
    const boxes = fields.map((f) => el("input", { type: "text", inputmode: f.whole ? "numeric" : "decimal", autocomplete: "off", enterkeyhint: "next", maxlength: "12",
      id: `walk-${f.id}`, value: was[f.id] === undefined ? "" : String(was[f.id]), "aria-describedby": "walk-wrong" }));
    const form = el("form", { class: `walk-fields${q.many ? " is-many" : ""}`, novalidate: true, onsubmit: (event) => {
      event.preventDefault();
      const value = {};
      fields.forEach((f, k) => {
        const typed = boxes[k].value.trim().replace(/,/g, "");
        if (typed !== "") value[f.id] = /^-?(\d+\.?\d*|\.\d+)$/.test(typed) ? Number(typed) : NaN;
      });
      const problem = wrongWith(q, value, given(guide, answers));
      if (!problem) { answer(q, value); return; }
      const bad = Math.max(0, fields.findIndex((f) => wrongField(f, value[f.id])));
      boxes.forEach((b, k) => b.setAttribute("aria-invalid", String(k === bad)));
      // The reason goes right under the box it is about, and both come on screen.
      const field = form.querySelectorAll(".walk-field")[bad];
      field.append(wrong);
      wrong.textContent = problem;
      wrong.hidden = false;
      boxes[bad].focus({ preventScroll: true });
      reveal(field);
    } }, el("div", { class: "walk-boxes" }, fields.map((f, k) => el("div", { class: "walk-field" }, el("label", { for: `walk-${f.id}` },
      el("b", { text: f.label }), el("span", { class: "walk-box" }, boxes[k], f.unit ? el("span", { text: f.unit }) : null),
      f.note ? el("span", { class: "walk-field-note", text: f.note }) : null)))),
    wrong, el("div", { class: "walk-actions" }, el("button", { type: "submit", class: "primary walk-btn", text: "Next" }), q.options ? null : backButton()));
    return form;
  }

  function showQuestion(q) {
    const list = asked(guide, answers);
    const options = q.options ? q.options(given(guide, answers)) : [];
    const show = q.show || (q.tag === undefined ? null : { say: "On a print it reads like this: ", parts: guide.tag, mark: q.tag });
    const first = list[0] === q, swap = (practice) => { begin(practice); history.replaceState(entry(q.id), ""); render(q.id); };
    words.append(el("div", { class: "walk-read" }, el("p", { class: "walk-kicker", text: `${made ? "Made-up job" : "Your job"}: question ${list.indexOf(q) + 1} of ${list.length}` }), heading(q.title),
      first && made ? say(guide.practice.say) : null,
      first ? el("p", {}, made ? "Got a real one? " : "No job in front of you? ", el("button", { type: "button", class: "walk-swap", text: made ? "Use your own job" : "Use a made-up one", onclick: () => swap(!made) })) : null,
      el("div", { class: "walk-where" }, el("b", { text: "Where to look" }), say(q.where),
        show ? el("p", { class: "walk-tag" }, el("span", { class: "walk-tag-say", text: show.say }),
          el("span", { class: "walk-tag-line" }, show.parts.map((part, k) => el(k === show.mark ? "mark" : "span", { text: part })))) : null),
      made ? el("div", { class: "walk-found" }, el("b", { text: "What you find" }), say(guide.practice.found[q.id]), el("p", { class: "walk-wrong", role: "alert", hidden: true })) : null),
    el("div", { class: "walk-reply" }, q.fields ? numbers(q) : null,
      options.length ? el("div", { class: `walk-options${q.few || q.fields ? " is-few" : ""}` }, options.map((o) =>
        el("button", { type: "button", class: `walk-option${o.wide ? " is-wide" : ""}`, "aria-pressed": String(answers[q.id] === o.value), onclick: () => answer(q, o.value) },
          el("b", { text: o.label }), o.note ? el("span", { text: o.note }) : null))) : null,
      q.fields && !q.options ? null : el("div", { class: "walk-actions walk-foot" }, backButton())));
  }

  // Where this card leads: the one after it in its job, and the whole job as one walk.
  function nextStep() {
    const at = jobOf(ctx.card.number), after = cardAfter(ctx.card.number);
    if (!at || !ctx.cards) return [];
    const link = (href, text) => el("a", { href, text });
    const next = after && ctx.cards.find((c) => c.number === after.number);
    return [el("h3", { text: "Where to next" }), el("ul", { class: "walk-more" },
      next ? el("li", {}, "The next card: ", link(`card.html?card=${encodeURIComponent(next.number)}&walk=1`, `${next.number}, ${next.title}`)) : null,
      el("li", {}, "See how it fits the rest: ", link(`./#${at.id}-${at.steps[at.cards.indexOf(ctx.card.number)]}`, at.name)))];
  }

  async function showResult() {
    const body = el("div", { class: "walk-after", "aria-live": "polite" });
    words.append(el("p", { class: "walk-kicker", text: made ? "Made-up job" : "Your job" }), heading(made ? "Here is the answer" : "Here is your answer"), busy, body);
    const rows = asked(guide, answers).map((q) => el("li", {}, el("span", { text: q.short }), el("b", {}, unbroken(told(guide, q, answers))),
      made ? null : el("button", { type: "button", class: "quiet walk-change", "aria-label": `Change ${q.short}`, text: "Change", onclick: () => go(q.id) })));
    const youTold = () => [el("h3", { text: "What you told me" }), el("ul", { class: "walk-told" }, rows)];
    // No answer to show: the reason is up, and every answer that led there can be changed.
    // The picture still shows an earlier job, so it goes.
    const stuck = () => { root.classList.add("no-pic"); body.replaceChildren(...youTold(), el("div", { class: "walk-actions walk-foot" }, backButton())); };
    const mine = ++token;
    let inputs;
    try {
      inputs = await guide.run(given(guide, answers), async (trial) => {
        if (ctx.live.state !== "ready") { busy.textContent = "Starting the calculator. The first time takes a few seconds."; busy.hidden = false; }
        const out = await ctx.live.call(trial);
        if (out.failed || out.error || !out.result || !out.result.ok) throw new Error(out.error || (out.result && refusal(out.result, trial)) || "The calculator stopped.");
        return out.result;
      });
    } catch (error) {
      if (mine === token && screen === "result") { trouble(error.message); stuck(); }
      return;
    }
    if (mine !== token || screen !== "result") return;
    if (!made) kept = clone(inputs);
    const result = await work(inputs);
    if (screen !== "result") return;
    if (!result) { if (!busy.hidden && busy.classList.contains("is-trouble")) stuck(); return; }
    const said = guide.outcome(result, given(guide, answers), inputs);
    body.replaceChildren(verdict(inputs, result, said.lead), ...said.todo.map((x) => say(x)),
      ...(said.ask ? [el("p", { class: "walk-ask", text: said.ask.say }), el("div", { class: "walk-pair" }, said.ask.options.map((o) =>
        button(o.label, () => { answers.said = o.value; redo(); }, "walk-choice")))] : []),
      ...(said.next ? [el("div", { class: "walk-actions" }, button(said.next.label, () => { Object.assign(answers, said.next.answers); redo(); }))] : []),
      el("h3", { text: "Still to check" }), el("ul", { class: "walk-more" }, guide.more.map((m) =>
        el("li", {}, `${m.text} `, m.href ? el("a", { href: m.href, text: m.link }) : null))),
      ...youTold(),
      ...guide.counted(given(guide, answers), result).map((x) => el("p", { class: "walk-note", text: x })),
      ...nextStep(),
      el("div", { class: "walk-actions walk-foot" }, button("See all the work", () => { kept = null; leave(false); }),
        button(made ? "Now do your own" : "Do another job", () => { begin(false); go(guide.questions[0].id); }, "quiet")));
  }

  // ---------- moving between them ----------

  const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
  const touchedForm = () => api.touched() || Boolean(api.job());

  function render(id, focus = true) {
    screen = id;
    token++;
    waits = false;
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
    root.classList.toggle("no-pic", q >= 0 || id === "given");
    words.classList.toggle("is-question", q >= 0);
    root.hidden = false;
    document.body.classList.add("in-walk");
    if (id === "guess") showGuess();
    else if (id === "turn") showTurn();
    else if (id === "result") showResult();
    else if (id === "given") showGiven();
    else showQuestion(guide.questions[q]);
    if (ctx.live.state === "failed" && needed()) trouble(ctx.live.error);
    pin();
    if (!focus) return;
    window.scrollTo(0, 0);
    words.querySelector("h2").focus({ preventScroll: true });
  }

  // Each screen is a step in the browser's own history, so the phone's Back button goes back one screen. The
  // answers ride along, so a reload, or Back from another card, lands on the same screen with nothing lost.
  const entry = (id) => ({ walk: id, job, made, checking, answers: { ...answers } });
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
    if (was.job !== job || was.walk === "result") { answers = { ...was.answers }; job = was.job; made = Boolean(was.made && guide.practice); }
    const id = was.walk;
    checking = was.checking || (id === "given" ? { unread: [] } : null);
    const first = firstOpen(guide, answers);
    const known = id === "guess" || id === "turn" || id === "given" || asked(guide, answers).some((q) => q.id === id) || (id === "result" && !first);
    render(known ? id : first ? first.id : "guess", focus);
  }
  function keep() {
    kept = api.touched() || (api.linked && api.linked.ok) ? api.inputs() : null;
  }

  function start(push) {
    keep();
    begin(false);
    const linked = push ? null : fromLink(guide, location.hash);
    if (!linked) remember("on");   // a link opens the walk-through once; it doesn't change how this browser likes the card
    if (push) go("guess");
    else {
      // The full card gives the first answer as soon as the page has it, before Python.
      api.on("frame", (frame) => { if ((screen === "guess" || screen === "turn") && !last && same(frame.inputs, api.example)) draw(clone(frame.inputs), frame.result); });
      // The address keeps the card and drops ?walk, so a reload or a sent link opens the way it was last left.
      const url = new URL(location.href);
      const was = url.searchParams.has("walk") ? null : history.state;
      url.searchParams.delete("walk");
      if (linked) {
        // The answers move from the address into this page's history, so a reload never puts the link's back over theirs.
        url.hash = "";
        answers = linked.answers;
        checking = { unread: linked.unread };
        history.replaceState(entry("given"), "", url);
        render("given", false);
        return;
      }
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

  // A second link for this card, opened over the first: the browser only changes the part after the #.
  window.addEventListener("hashchange", () => { if (fromLink(guide, location.hash)) location.reload(); });

  page.append(el("section", { class: "card-next" }, nextStep()));   // and under the full card
  if (open) start(false);
  return { start, get screen() { return screen; } };
}
