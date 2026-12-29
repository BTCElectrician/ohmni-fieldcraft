// The front page, the jobs and the lessons, and which screen the address asks for. Words and links only.
//   #start            the front page          #find          the same page, at the search box
//   #cards            the same page, at the list of every card
//   #<job>-<screen>   a job (job.js)          #lesson-<card> a card's lesson
// The jobs and lessons load when someone opens one. Their figures carry this page's own stamp, so a new deploy
// never mixes with an old one.

import { PLACES, findCards, buildRiser, warmCalculator } from "../home.js";
import { el } from "./el.js";
import { room } from "./scene.js";
import { JOBS, saved, forget, begun, nextScreen } from "./jobs.js";
import { row, show as showJob } from "./job.js";

const TITLE = document.title;
const main = document.getElementById("p-main");
const cardUrl = (number) => `card.html?card=${encodeURIComponent(number)}`;
const slug = (number) => number.toLowerCase().replace(/ /g, "-");
const { search } = new URL(import.meta.url);

// What the letters on the building drawing stand for.
const LETTERS = [["XU", "the utility's transformer"], ["MSB", "main switchboard, where the building's power comes in"],
  ["T1, T-EV", "transformers, 480 volts down to 208/120"], ["DP-1", "distribution panel, which feeds other panels and big loads"],
  ["LA", "a lighting panel"], ["CP", "the panel the battery keeps on"], ["DB-1, EVP", "the boards that feed the chargers"],
  ["MCC-1", "motor control center, starters in one lineup"], ["P-1", "a pump"], ["AHU-1", "air handler"], ["RTU-1", "rooftop unit"],
  ["EF-1", "exhaust fan"], ["INV-1, INV-2", "inverters, which turn DC into AC"]];

const got = {};
const load = (name) => (got[name] ??= fetch(new URL(name + search, import.meta.url)).then((r) => { if (!r.ok) throw new Error(`Could not load ${name} (${r.status}).`); return r.json(); }).catch((error) => { delete got[name]; throw error; }));
const index = Promise.all(["../cards.json", "../py/manifest.json"].map((name) => fetch(new URL(name, import.meta.url), { cache: "no-cache" }).then((r) => { if (!r.ok) throw new Error(`Could not load the card list (${r.status}).`); return r.json(); })));

const question = (number, tag = "li") => el(tag, { class: "p-q" },
  el("a", { href: cardUrl(number) }, PLACES[number].q),
  el("span", { class: "p-q-more" }, el("span", { text: `Card ${number}` }), el("a", { href: `#lesson-${slug(number)}`, "aria-label": `Lesson for card ${number}` }, "Lesson")));
const walkWords = (job) => (!begun(job) ? "Walk through it" : saved(job.id).finished ? "Do one on your own" : "Keep going");

function home(cards, where) {
  const [fan, ...rest] = JOBS, state = saved(fan.id), next = nextScreen(fan), after = rest.find((job) => !saved(job.id).finished);
  const picture = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  room(picture, { wire: Boolean(state.cells.wire), breaker: Boolean(state.cells.breaker), pipe: Boolean(state.cells.pipe), on: false });
  const found = el("ul", { class: "p-found", "aria-label": "Calculators found" });
  const count = el("p", { class: "p-count", role: "status" });
  const input = el("input", { id: "p-find", type: "search", autocomplete: "off", spellcheck: "false", placeholder: "breaker, charger or bend" });
  input.addEventListener("input", () => {
    const typed = input.value.trim(), hit = typed ? findCards(cards, typed) : [];
    found.replaceChildren(...hit.map((n) => question(n)));
    count.textContent = !typed ? "" : hit.length ? `${hit.length} of ${cards.length}` : "Nothing by that name. Try a plain word, such as wire, motor or solar.";
  });

  const drawing = el("details", { class: "p-building" }, el("summary", {}, "See all eighteen on one building"));
  drawing.addEventListener("toggle", () => {
    if (!drawing.open || drawing.children.length > 1) return;
    const figure = el("figure", { class: "hm-figure", id: "hm-riser" }, el("div", { class: "hm-stage" }), el("div", { class: "hm-readout", "aria-live": "polite", hidden: true }));
    drawing.append(figure, el("p", { id: "hm-practice", text: "Each tag opens a card. The figures belong to that card's own practice job, not to this building." }),
      el("dl", { class: "p-letters" }, LETTERS.map(([k, v]) => el("div", {}, el("dt", { text: k }), el("dd", { text: v })))));
    buildRiser(figure, cards);
  });

  const words = state.finished ? [el("h2", { id: "p-first-t", text: "Your fan runs." }),
    el("p", { text: after ? `Next, ${after.name[0].toLowerCase()}${after.name.slice(1)}.` : "You've been through all six jobs." }), row(fan),
    el("div", { class: "p-actions" }, after ? el("a", { class: "p-go", href: `#${after.id}-${nextScreen(after)}`, text: begun(after) ? "Keep going" : after.start }) : null,
      el("a", { class: "p-quiet", href: `#${fan.id}-solo`, text: "Size another fan" }))]
    : [el("h2", { id: "p-first-t", text: "New to this? Wire one fan." }),
      el("p", { text: "This exhaust fan has no power yet. You pick its wire, its breaker and its pipe, one question at a time. Guess. If you're wrong, you see why." }),
      el("p", { text: "As you go you fill in the fan's row on the motor schedule, the way it reads on a print." }), row(fan),
      el("div", { class: "p-actions" }, el("a", { class: "p-go", href: `#${fan.id}-${next}`, text: begun(fan) ? "Keep going" : fan.start }),
        begun(fan) ? el("button", { type: "button", class: "p-quiet", text: "Start over", onclick: () => { forget(fan.id); show(); } }) : null)];

  main.replaceChildren(
    el("div", { class: "p-head" },
      el("div", {}, el("h1", { text: "The Spell Book" }), el("p", { class: "p-lede", text: "Eighteen calculators for commercial electrical work. Every answer shows its steps." })),
      el("div", { class: "p-search" }, el("label", { for: "p-find", text: "Know what you need?" }), input, count)),
    found,
    el("section", { class: "p-first", "aria-labelledby": "p-first-t" }, el("figure", {}, picture), el("div", {}, words)),
    el("section", { class: "p-jobs", "aria-labelledby": "p-jobs-t" },
      el("h2", { id: "p-jobs-t", text: "The whole book, as six jobs" }),
      el("p", { text: "Start at the top if you're learning. Tap any question to open its calculator." }),
      el("ol", {}, JOBS.map((job) => el("li", {}, el("div", { class: "p-job" }, el("h3", { text: job.name }), el("a", { href: `#${job.id}-${nextScreen(job)}`, "aria-label": `${walkWords(job)}: ${job.name}`, text: walkWords(job) })),
        el("ul", {}, job.cards.map((n) => question(n))))))),
    drawing);
  document.title = TITLE;
  if (where === "find") { input.scrollIntoView({ block: "center" }); input.focus({ preventScroll: true }); }
  if (where === "cards") document.getElementById("p-jobs-t").scrollIntoView();
}

function lesson(cards, lessons, name) {
  const card = cards.find((c) => slug(c.number) === name);
  if (!card) { location.replace("#start"); return; }
  const body = el("div", { class: "p-lesson-body" });
  body.innerHTML = lessons[card.number].html;   // built from this repository's own lessons by ops/build_path.py
  const picture = el("img", { src: new URL(`../../assets/spellbook/${card.image}`, import.meta.url).href, alt: card.alt, width: 960, height: 540 });
  main.replaceChildren(el("article", { class: "p-lesson" },
    el("button", { type: "button", class: "p-back", text: "Back", onclick: () => { back = left.y; location.hash = left.name; } }),
    el("h1", { text: lessons[card.number].title }), picture, body,
    el("div", { class: "p-actions" }, el("a", { class: "p-go", href: cardUrl(card.number), text: `Open card ${card.number}` }))));
  document.title = `${lessons[card.number].title}, lesson`;
}

// Where a lesson was opened from, and how far down that screen was, for its Back button. The page keeps this
// itself: inside a frame the browser's own history may not answer.
let left = { name: "start", y: 0 }, at = "", back = null;
async function show(event) {
  const y = window.scrollY, name = location.hash.slice(1) || "start";
  const job = JOBS.find((j) => name.startsWith(`${j.id}-`)), isLesson = name.startsWith("lesson-");
  const [cards] = await index;
  const [data, content] = await Promise.all([job ? load(`${job.id}.json`) : isLesson ? load("lessons.json") : null, job ? import(`./${job.id}.js`) : null]);
  if ((location.hash.slice(1) || "start") !== name) return;   // they went somewhere else while it loaded
  if (at && !at.startsWith("lesson-")) left = { name: at, y };
  at = name;
  document.body.dataset.view = job ? "job" : isLesson ? "lesson" : "start";
  if (job) showJob(main, job, content.default, data, name.slice(job.id.length + 1), { cardUrl, slug });
  else if (isLesson) lesson(cards, data, name.slice(7));
  else home(cards, name);
  if (name === "find" || name === "cards") return;
  window.scrollTo(0, back || 0);
  back = null;
  if (event) (main.querySelector("h1") || main).focus({ preventScroll: true });
}

const fail = (error) => { main.replaceChildren(el("p", { text: `This page could not load. ${error.message}` }), el("p", {}, el("a", { href: "#start", text: "The Spell Book" }))); console.error(error); };
window.addEventListener("hashchange", (event) => show(event).catch(fail));
document.getElementById("p-skip").addEventListener("click", (event) => { if (location.hash === "#find") { event.preventDefault(); show().catch(fail); } });
document.documentElement.dataset.home = "on";
show().then(() => index).then(([, manifest]) => (globalThis.requestIdleCallback || ((fn) => setTimeout(fn, 200)))(() => warmCalculator(manifest), { timeout: 3000 })).catch(fail);
