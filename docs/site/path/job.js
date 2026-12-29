// Runs one job on the beginner path: a guess at a time, each answered by a card's own calculator, then the finished
// job, then one to do alone. What a job asks and says is in its own file beside this one (fan.js, panel.js and so
// on); this file only runs the screens.
//
// Words and pixels only. Every figure is read from the job's JSON, which ops/build_path.py writes by running the
// calculators, so nothing here waits for Python and nothing here does arithmetic.
//
// A job gives:
//   terms      { word: what it means }; text marks one as [word]
//   fills      (data) -> { cell: [text, step, "seen" | "fixed"] }: what goes in the row, once that step is answered
//   questions  (data) -> { step: question }
//   done       (data) -> { title, lede, draw(node, on), from: [[what, value, why]], note, start: { title, text, button, off } }
//   solo       (data) -> { first, again, all, more, lead, cells, book(), jobs: [{ name, tell, remind, groups, right, given, show, why, before, after }] }
//
// A question gives card, title, say, ask, choices [{ label, sub, art }], right, answer (one line for each choice), why,
//   job and guide (a baked result and the card guide whose picture shows it) or its own before(node) and after(node),
//   math   [[what, how, answer, where in the code book]]
//   fix    { label, job, title, text }: the answer was no, and this puts it right
//   turn   { title, say, values, from, job(n), label(n), less, more, ok(job), head(job, ok, n), text(job, ok, n), fix(n) }

import { el } from "./el.js";
import { JOBS, saved, keep, screens, nextScreen } from "./jobs.js";
import { svg, clear, defs, step } from "../kit/stage.js";

const FIRST = { done: "See it finished", solo: "Do one on your own" };

// ---------- the row the person fills in ----------

function schedule(job, name, cells, current = "", lead = job.row.lead) {
  return el("dl", { class: `p-row n${cells.length}`, "aria-label": job.row.label },
    el("div", { class: "p-row-name" }, el("dt", { text: lead }), el("dd", { text: name })),
    cells.map(([id, title, value]) => el("div", { class: `${value ? "is-in" : ""}${id === current ? " is-now" : ""}`.trim() },
      el("dt", { text: title }), el("dd", {}, value || el("span", { class: "p-blank", role: "img", "aria-label": "not filled in yet" })))));
}
export function row(job, current = "") {
  const { cells } = saved(job.id);
  return schedule(job, job.row.name, job.row.cells.map(([id, title]) => [id, title, cells[id]]), current);
}

// ---------- pieces ----------

export const times = (text) => String(text).replace(/ x /g, " × ").replace(/ \/ /g, " ÷ ").replace(/ - /g, " − ").replace(/(\d\.\d)0\b/g, "$1");
/** The calculator's own steps, with where each rule sits in the code book when the calculator says. */
export const steps = (job, labels) => labels.map((name) => {
  const s = step(job.result, name), book = /match ((?:[^();]|\([^)]*\))+)/.exec(s.formula);
  return [s.label, s.substitution ? times(s.substitution) : "", times(s.result), book && !/^the /.test(book[1]) ? book[1] : ""];
});

// A card's own walk-through picture, drawn from that card's own result.
export function cardPicture(node, guide, job, reveal) {
  clear(node);
  defs(node, "walk");
  node.setAttribute("viewBox", guide.picture.view.join(" "));
  node.setAttribute("aria-label", guide.picture.describe(job.inputs));
  const root = svg("g", { class: "stage-root" });
  node.append(root);
  guide.picture.build(root)({ ...job, previous: null, thumb: false, moving: false, layout: "tall", sweep: null, reveal });
  for (const n of node.querySelectorAll('[style*="#hatch-"]')) n.setAttribute("style", n.getAttribute("style").replace(/#(hatch-(?:fail|hold|off))(?=["')])/g, "#$1walk"));
}
export const table = (head, rows) => el("table", {}, el("thead", {}, el("tr", {}, head.map((t) => el("th", { text: t })))), el("tbody", {}, rows.map((r) => el("tr", {}, r.map((t) => el("td", { text: t }))))));
const picture = () => svg("svg", { class: "stage", role: "img" });
const button = (text, onclick, cls = "p-go") => el("button", { type: "button", class: cls, text, onclick });
const isOk = (job) => !job.result.checks.some((c) => c.state === "fail");
const heading = (text) => el("h1", { tabindex: "-1", text });

export function show(main, job, content, data, id, links) {
  const state = saved(job.id), order = screens(job), qs = content.questions(data), fills = content.fills(data);
  const now = nextScreen(job);
  // A link into the middle opens the first question still unanswered.
  if (!order.includes(id) || order.indexOf(id) > order.indexOf(now)) { location.replace(`#${job.id}-${now}`); return; }
  const stay = () => keep(job.id);
  const cellOf = (stepId) => (Object.entries(fills).find(([, [, at]]) => at === stepId) || [""])[0];
  const refill = (current) => main.querySelector(".p-row").replaceWith(row(job, current));
  // What the row holds is what has been answered: seen when the question comes up, or once a no has been put right.
  function fill(stepId, when = "") {
    for (const [cell, [text, at, how = ""]] of Object.entries(fills)) if (at === stepId && how === when) state.cells[cell] = text;
    stay();
  }

  // Text with [word] in it: tap the word and its meaning opens under the paragraph.
  function say(text) {
    const meaning = el("span", { class: "walk-meaning", role: "status", hidden: true });
    const p = el("p", {});
    for (const part of String(text).split(/(\[[^\]]+\][.,]?)/)) {
      const word = /^\[(.+)\]([.,]?)$/.exec(part);
      if (!word) { p.append(part); continue; }
      const term = el("button", { type: "button", class: "walk-term", "aria-expanded": "false", text: word[1] });
      term.addEventListener("click", () => {
        const open = term.getAttribute("aria-expanded") !== "true";
        p.querySelectorAll(".walk-term").forEach((b) => b.setAttribute("aria-expanded", String(open && b === term)));
        meaning.hidden = !open;
        meaning.replaceChildren(el("b", { text: `${word[1]}: ` }), content.terms[word[1]]);
      });
      p.append(el("span", { class: "p-keep" }, term, word[2]));   // the full stop stays with its word
    }
    p.append(meaning);
    return p;
  }
  const math = (rows, card) => el("details", { class: "p-math" }, el("summary", { text: "Show the math" }),
    el("ol", {}, rows.map(([what, how, answer, book]) => el("li", {}, el("span", { text: what }), el("b", { text: [how, answer].filter(Boolean).join(": ") }),
      book ? el("span", { class: "p-small", text: `NEC ${book}` }) : null))),
    rows.some((r) => r[3]) ? el("p", { class: "p-small", text: "The section numbers are where we believe each rule sits. Look them up in your own book." }) : null,
    el("a", { href: `#lesson-${links.slug(card)}`, text: "Read the whole lesson" }));
  const onward = (from) => {
    const next = order[order.indexOf(from) + 1];
    return el("a", { class: "p-go", href: `#${job.id}-${next}`, text: qs[next] ? `Next: ${qs[next].next}` : from === "done" ? FIRST.solo : (content.last || FIRST.done) });
  };
  const nextJob = (cls) => {
    const next = JOBS[JOBS.indexOf(job) + 1];
    return next ? el("a", { class: cls, href: `#${next.id}-${nextScreen(next)}`, text: `Next job: ${next.name[0].toLowerCase()}${next.name.slice(1)}` })
      : el("a", { class: cls, href: "#start", text: "Back to the book" });
  };
  const frame = (kicker, card, line, ...rest) => main.replaceChildren(el("div", { class: "p-bar" }, el("a", { href: "#start", text: "The Spell Book" }), el("span", { text: kicker }),
    card ? el("a", { href: links.cardUrl(card), "aria-label": `Just the calculator, card ${card}`, text: "Just the calculator" }) : null), line, ...rest);
  // The words change in place, so the picture and the answer are on one screen.
  function change(words, focus, ...parts) {
    words.replaceChildren(...parts.flat(2).filter(Boolean));
    if (!focus) return;
    const top = main.querySelector(".p-stage").getBoundingClientRect().top;
    if (top < 0) window.scrollBy(0, top - 8);
    words.querySelector("h1").focus({ preventScroll: true });
  }

  // ---------- one question ----------

  function ask() {
    const q = qs[id], node = picture(), words = el("div", { class: "p-words" }), at = cellOf(id);
    const live = q.live ? q.live(node) : null;
    const draw = (j, reveal) => (live ? live(j) : cardPicture(node, q.guide, j, reveal));
    fill(id, "seen");

    function question() {
      if (q.before) q.before(node); else draw(q.job, false);
      change(words, false, heading(q.title), q.say.map(say), el("p", { class: "p-ask", text: q.ask }),
        el("div", { class: `p-choices n${q.choices.length}${q.choices.some((c) => c.label.length > 22) ? " is-long" : ""}` }, q.choices.map((c, i) => el("button", { type: "button", onclick: () => pick(i) },
          c.art ? c.art() : null, el("b", { text: c.label }), c.sub ? el("span", { text: c.sub }) : null))));
    }
    function pick(i) {
      state.guess[id] = i;
      if (q.fix) (state.open = state.open || {})[id] = true;
      fill(id);
      refill(at);
      answered(true);
    }
    const broken = () => (q.turn ? button("Break it first", () => turn(), "p-quiet") : null);
    function answered(focus) {
      if (q.fix && state.fixed[id]) { fixed(focus); return; }
      if (q.after) q.after(node); else draw(q.job, true);
      const picked = state.guess[id];
      change(words, focus, el("p", { class: "p-picked", text: `You said: ${q.choices[picked].label}` }), heading(q.answer[picked]), q.why.map(say), math(q.math, q.card),
        el("div", { class: "p-actions" }, q.fix ? button(q.fix.label, () => {
          state.fixed[id] = true;
          delete state.open[id];
          fill(id, "fixed");
          refill(at);
          fixed(true);
        }) : [onward(id), broken()]));
    }
    function fixed(focus) {
      draw(q.fix.job, true);
      change(words, focus, heading(q.fix.title), say(q.fix.text), math(q.fix.math || q.math, q.card), el("div", { class: "p-actions" }, onward(id), broken()));
    }
    function turn() {
      const t = q.turn, head = el("p", { class: "p-turned" }), text = el("div", {}), count = el("output", {});
      let k = t.from === undefined ? 0 : t.values.findIndex((v) => String(v) === String(t.from));
      const less = el("button", { type: "button", "aria-label": t.less, text: "−", onclick: () => set(k - 1) });
      const more = el("button", { type: "button", "aria-label": t.more, text: "+", onclick: () => set(k + 1) });
      function put(j, n) {
        const ok = (t.ok || isOk)(j);
        draw(j, true);
        head.className = `p-turned ${ok ? "is-ok" : "is-over"}`;
        head.textContent = t.head(j, ok, n);
        return ok;
      }
      function set(to) {
        k = to;
        const n = t.values[k], j = t.job(n), ok = put(j, n), fix = !ok && t.fix ? t.fix(n) : null;
        count.replaceChildren(el("b", { text: t.show ? t.show(n) : String(n) }), ` ${t.label(n)}`);
        less.disabled = k === 0;
        more.disabled = k === t.values.length - 1;
        text.replaceChildren(say(t.text(j, ok, n)), ...(fix ? [el("div", { class: "p-actions" }, button(fix.label, () => { put(fix.job, n); text.replaceChildren(say(fix.text)); }, "p-quiet"))] : []));
      }
      set(k);
      change(words, true, heading(t.title), say(t.say), el("div", { class: "p-stepper", role: "group", "aria-label": t.title }, less, count, more),
        el("div", { "aria-live": "polite" }, head, text), el("div", { class: "p-actions" }, onward(id)));
    }

    frame(`${job.steps.indexOf(id) + 1} of ${job.steps.length}`, q.card, row(job, at), el("section", { class: "p-stage" }, el("figure", {}, node), words));
    if (state.guess[id] === undefined) question(); else answered(false);
    document.title = q.title;
  }

  // ---------- the finished job ----------

  function finish() {
    const d = content.done(data), node = picture(), words = el("div", { class: "p-words" });
    function draw(focus) {
      const on = !d.start || Boolean(state.finished);
      if (on && !state.finished) { state.finished = true; stay(); }
      d.draw(node, on);
      change(words, focus, on ? [heading(d.title), el("p", { text: d.lede }),
        el("dl", { class: "p-from" }, d.from.map(([k, v, why]) => el("div", {}, el("dt", {}, `${k} `, el("b", { text: v })), el("dd", { text: why })))),
        el("p", { class: "p-small", text: d.note }),
        el("div", { class: "p-actions" }, onward("done"), d.start ? button(d.start.off, () => { state.finished = false; stay(); draw(true); }, "p-quiet") : nextJob("p-quiet"))]
        : [heading(d.start.title), el("p", { text: d.start.text }), el("div", { class: "p-actions" }, button(d.start.button, () => { state.finished = true; stay(); draw(true); }))]);
    }
    frame("All done", "", row(job), el("section", { class: `p-stage${d.start ? " is-wide" : ""}` }, el("figure", {}, node), words));
    draw(false);
    document.title = d.title;
  }

  // ---------- one on your own ----------

  function solo() {
    const all = content.solo(data), at = (state.solo || 0) % all.jobs.length, j = all.jobs[at];
    const picks = state.picks || (state.picks = {}), node = picture(), words = el("div", { class: "p-words" });
    const line = (from) => schedule(job, j.name, all.cells.map(([cell, title]) => [cell, title, (j.given && j.given[cell]) || (from[cell] !== undefined && j.show(cell, from[cell]))]), "", all.lead);
    const refillSolo = (from) => main.querySelector(".p-row").replaceWith(line(from));
    const book = el("div", { class: "p-book" }, all.book ? [el("h2", { text: "From the code book" }), el("div", {}, all.book())] : null);

    function pick() {
      j.before(node);
      refillSolo(picks);
      const ready = () => j.groups.every((g) => picks[g.id] !== undefined);
      const check = button("Check it", () => { if (ready()) result(); });
      change(words, false, heading(at ? all.again : all.first), j.tell.map(say),
        el("details", { class: "p-math" }, el("summary", { text: "Remind me how" }), el("ul", {}, j.remind.map((t) => el("li", { text: t })))),
        j.groups.map((g) => el("fieldset", { class: "p-pick" }, el("legend", { text: g.title }), el("div", {}, g.options.map(([value, text]) =>
          el("button", { type: "button", "aria-pressed": String(picks[g.id] === value), text, onclick: (event) => {
            picks[g.id] = value;
            stay();
            refillSolo(picks);
            check.disabled = !ready();
            for (const b of event.currentTarget.parentElement.children) b.setAttribute("aria-pressed", String(b === event.currentTarget));
          } }))))),
        el("div", { class: "p-actions" }, check));
      check.disabled = !ready();
      book.hidden = !all.book;
      // Beside the choices where there's room, and just above them on a phone.
      if (matchMedia("(min-width: 760px)").matches) main.querySelector(".p-side").append(book);
      else words.querySelector(".p-math").after(book);
    }

    function result() {
      refillSolo(j.right);   // the row ends up right, the same as it does in the first one
      j.after(node);
      const ok = (g) => picks[g.id] === j.right[g.id], right = j.groups.filter(ok).length;
      const again = () => { state.solo = at + 1; state.picks = {}; stay(); solo(); window.scrollTo(0, 0); main.querySelector("h1").focus({ preventScroll: true }); };
      change(words, true, heading(right === j.groups.length ? all.all : `You got ${right} of ${j.groups.length}.`),
        el("dl", { class: "p-from" }, j.groups.map((g) => el("div", { class: ok(g) ? "is-ok" : "is-over" },
          el("dt", {}, `${g.title} `, el("b", { text: g.options.find(([v]) => v === j.right[g.id])[1] }), el("span", { class: "p-mark", text: ok(g) ? "Right" : "Not this time" })),
          el("dd", { text: j.why(g.id, picks[g.id]) })))),
        el("div", { class: "p-actions" }, button(all.more, again), right < j.groups.length ? button("Fix this one", () => { pick(); words.querySelector("h1").focus({ preventScroll: true }); }, "p-quiet") : null, nextJob("p-quiet")));
      book.hidden = true;
    }

    frame("Your turn", job.cards[0], line(picks), el("section", { class: "p-stage is-solo" }, el("div", { class: "p-side" }, el("figure", {}, node)), words));
    pick();
    document.title = all.first;
  }

  if (id === "solo") solo(); else if (id === "done") finish(); else ask();
}
