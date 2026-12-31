"""The walk-throughs (docs/site/guides/<tool>.js) held to their calculators.

Every guide is run the way the page runs it (kit/questions.js, scene.headline and headlineState), against the real
Python: the practice job, every stop of the "try it" step, every choice and the ends of every field, and a seeded
spread of whole jobs. tests/walk_cases/<tool>.json holds that card's own jobs, worked by hand:
  [{ "why": "...", "answers": {...}, "state": "pass", "good": true, "says": ["..."], "never": ["..."] }, ...]
The first case is a complete ordinary job; the choices are tried around it.
"""
import itertools
import json
import math
import random
import re
import shutil
import subprocess

import pytest
import test_site
from test_site import (
    _SCENE_JS,
    ROOT,
    SITE,
    _cards,
    _manifest,
    _raw_numbers,
    _rounds_to,
    _run,
    _scene_js,
)

GUIDES = sorted(f.stem for f in (SITE / "guides").glob("*.js"))
CASES = ROOT / "tests" / "walk_cases"
OPEN = {"marginal", "hold", "fail", "refused"}

_JS = _SCENE_JS[: _SCENE_JS.index("const at =")] + r"""
(async () => {
  const { tool, jobs } = JSON.parse(fs.readFileSync(0, "utf8"));
  const load = async (p) => import(url.pathToFileURL(path.resolve("docs/site", p)).href);
  const guide = (await load(`guides/${tool}.js`)).default, scene = (await load(`scenes/${tool}.js`)).default;
  const Q = await load("kit/questions.js"), kit = await load("kit/stage.js");
  const clone = (v) => JSON.parse(JSON.stringify(v));
  const stateOf = (inputs, result) => { const head = scene.headline({ inputs, result }); return { ...kit.headlineState(head, result, scene), value: `${head.value} ${head.unit || ""}`.trim() }; };
  const text = (v, ...a) => (typeof v === "function" ? v(...a) : v);
  const key = (v) => JSON.stringify(v);
  let update = null;
  function draw(inputs, result, reveal) {
    if (!guide.picture) return null;
    const root = new El("g");
    const once = guide.picture.build(root);
    once({ inputs, result, reveal });
    if (!update) { update = { root: new El("g") }; update.run = guide.picture.build(update.root); }
    update.run({ inputs, result, reveal });   // and again over whatever was drawn before
    const read = (r) => r.all().filter((n) => n.tagName === "text").map((n) => n.textContent);
    const words = read(root);
    if (key(words) !== key(read(update.root))) throw new Error(`the picture keeps something from the job before: ${key(words)} is not ${key(read(update.root))}`);
    for (const n of root.all()) for (const [k, v] of n.attrs) if (/NaN|undefined/.test(v)) throw new Error(`picture: ${n.tagName} ${k}="${v}"`);
    const sizes = root.all().filter((n) => n.tagName === "text" && n.textContent.trim()).map((n) => Number(n.getAttribute("font-size") || n.style.fontSize || 0)).filter(Boolean);
    return { words, smallest: sizes.length ? Math.min(...sizes) : null };
  }
  const out = [];
  for (const { what, answers = {}, inputs, result, found = [], value } of jobs) {
    if (what === "shape") {
      out.push({ terms: guide.terms, steps: guide.steps, view: guide.picture ? guide.picture.view : scene.plainView, picture: Boolean(guide.picture),
        ids: guide.questions.map((q) => q.id), made: guide.practice, more: guide.more, turn: guide.turn.values || Array.from({ length: Math.round((guide.turn.max - guide.turn.min) / (guide.turn.by || 1)) + 1 }, (_, i) => guide.turn.min + i * (guide.turn.by || 1)),
        choices: (guide.guess.choices || [{ label: guide.guess.yes }, { label: guide.guess.no }]).map((c) => c.label),
        knobs: scene.knobs.filter((k) => k.options && typeof k.path === "string").map((k) => ({ path: k.path, label: k.label, options: k.options.map(kit.optionOf).map((o) => String(o.value)) })) });
    } else if (what === "practice") {
      const g = guide.guess, t = guide.turn;
      const passes = (r) => stateOf(inputs, r).state === "pass";
      const choices = g.choices || [{ label: g.yes, right: passes }, { label: g.no, right: (r) => !passes(r) }];
      out.push({ right: choices.map((c) => Boolean(c.right(result, inputs))), before: draw(inputs, result, false), after: draw(inputs, result, true), get: t.get(inputs),
        say: [g.title, ...g.say(inputs), g.ask, text(g.right, result, inputs), text(g.wrong, result, inputs), text(g.why, result, inputs), t.title, ...t.say(inputs)],
        blind: [g.title, ...g.say(inputs), g.ask, guide.picture ? guide.picture.describe(inputs) : ""] });
    } else if (what === "stop") out.push({ inputs: guide.turn.set(clone(inputs), value) });
    else if (what === "turned") {
      const t = guide.turn, st = stateOf(inputs, result), over = st.state === "fail";
      out.push({ ...st, picture: draw(inputs, result, true), fix: over && t.fix ? t.fix(inputs, result) : null, shows: `${t.show ? t.show(t.get(inputs), inputs) : t.get(inputs)} ${t.label(t.get(inputs), inputs)}`,
        says: [...((over ? t.over && t.over(result, inputs) : t.under && t.under(result, inputs)) || []), guide.against ? guide.against(result, inputs) : ""] });
    } else if (what === "asked") {
      const known = Q.given(guide, answers), open = Q.firstOpen(guide, answers);
      out.push({ open: open ? [open.id, Q.wrongWith(open, known[open.id], known)] : null, questions: Q.asked(guide, answers).map((q) => ({ id: q.id, title: q.title, short: q.short, where: q.where,
        told: q.id in known ? Q.told(guide, q, answers) : "", options: q.options ? q.options(known).map((o) => [o.value, o.label, o.note || ""]) : [], fields: q.fields ? q.fields(known) : [],
        show: q.show ? q.show.parts[q.show.mark] : q.tag === undefined ? "" : guide.tag[q.tag] })) });
    } else if (what === "run") {
      const have = new Map(found.map(([i, r]) => [key(i), r]));
      let pending = null, stopped = null;
      const got = await guide.run(Q.given(guide, answers), async (trial) => {
        const known = have.get(key(trial));
        if (!known) { pending = clone(trial); throw new Error("pending"); }
        if (!known.ok) throw new Error("refused");
        return known;
      }).catch((e) => { stopped = e.message; if (!pending && e.message !== "refused") throw e; return null; });
      out.push({ inputs: got, pending, stopped });
    } else if (what === "outcome") {
      const a = Q.given(guide, answers), said = guide.outcome(result, a, inputs);
      out.push({ ...stateOf(inputs, result), said, picture: draw(inputs, result, true), against: guide.against ? guide.against(result, inputs) : "", counted: guide.counted(a, result) });
    } else throw new Error(what);
  }
  process.stdout.write(JSON.stringify(out));
})().catch((e) => { process.stderr.write(String(e && e.stack || e)); process.exit(1); });
"""


def _js(tool, jobs):
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is not installed here; the walk-throughs are checked where it is.")
    if not jobs:
        return []
    done = subprocess.run([node, "-e", _JS], input=json.dumps({"tool": tool, "jobs": jobs}), cwd=str(ROOT),
                          capture_output=True, text=True, encoding="utf-8", timeout=180, check=False)
    assert done.returncode == 0, done.stderr[-3000:]
    return json.loads(done.stdout)


_seen = {}


# The same stand-in, given just enough of a page for the walk-through and the card's form to be tapped.
_PAGE_JS = _SCENE_JS[: _SCENE_JS.index("const at =")] + r"""
Object.defineProperties(El.prototype, {
  className: { get() { return this.getAttribute("class") || ""; }, set(v) { this.setAttribute("class", v); } },
  classList: { get() {
    const node = this, has = (c) => node.className.split(" ").includes(c);
    const toggle = (c, on = !has(c)) => { node.className = [...node.className.split(" ").filter((x) => x && x !== c), ...(on ? [c] : [])].join(" "); };
    return { contains: has, toggle, add: (c) => toggle(c, true), remove: (c) => toggle(c, false) };
  } },
});
Object.assign(El.prototype, {
  addEventListener(type, fn) { this[`on_${type}`] = fn; },
  click() { if (!this.disabled) this.on_click({}); },
  replaceChildren(...nodes) { this.kids = []; this.append(...nodes); },
  querySelector(sel) { return this.all().find((n) => (sel[0] === "." ? n.classList.contains(sel.slice(1)) : n.tagName === sel)) || null; },
  after() {}, focus() {}, scrollIntoView() {}, getBoundingClientRect: () => ({ top: 0 }),
});
doc.body = new El("body"); doc.documentElement = new El("html");
Object.assign(globalThis, { window: { addEventListener() {}, scrollBy() {}, scrollTo() {} }, requestAnimationFrame: (fn) => fn(), getComputedStyle: () => ({}),
  matchMedia: () => ({ matches: true, addEventListener() {} }), history: { pushState() {}, replaceState() {} }, localStorage: { setItem() {} } });
"""

# The walk-through itself (kit/guide.js). The calculator answers a moment later, as it does in the browser.
_TAP_JS = _PAGE_JS + r"""
(async () => {
  const { tool, runs, up } = JSON.parse(fs.readFileSync(0, "utf8"));
  const load = async (p) => import(url.pathToFileURL(path.resolve("docs/site", p)).href);
  const guide = (await load(`guides/${tool}.js`)).default, scene = (await load(`scenes/${tool}.js`)).default;
  const page = new El("main"), slot = { parentElement: page }, live = { state: "ready", error: "It could not load.", on() {} };
  const api = { example: runs[0].inputs, ready: Promise.resolve(), job: () => runs[0], inputs: () => runs[0].inputs, touched: () => false, touch() {}, on() {},
    apply: (inputs) => new Promise((done) => setTimeout(() => done(runs.find((r) => JSON.stringify(r.inputs) === JSON.stringify(inputs)).result), 5)) };
  (await load("kit/guide.js")).mount({ slot, live, card: { title: tool }, question: new El("p"), plain: (x) => x }, api, scene, guide).start(true);
  const settle = () => new Promise((done) => setTimeout(done, 60));
  const see = async () => { await settle(); return { count: page.querySelector(".walk-count").textContent, says: page.querySelector(".walk-after").textContent,
    picture: page.querySelector(".walk-stage").textContent }; };
  page.querySelector(".walk-choice").click();
  await settle();
  page.querySelector(".walk-after").querySelector(".primary").click();
  const out = { first: await see() };
  const steps = page.all().filter((n) => n.classList.contains("walk-step")), [back, away] = up ? steps : [...steps].reverse();
  away.click(); back.click();
  out.back = await see();
  away.click();
  out.away = await see();
  live.state = "failed";
  back.click();
  out.stuck = await see();
  process.stdout.write(JSON.stringify(out));
})().catch((e) => { console.error(e); process.exit(1); });
"""

# The card's page (site.js) with its form: Run is pressed, a box is changed, and only then is the calculator done.
_RUN_JS = _PAGE_JS + r"""
Object.defineProperties(El.prototype, {
  parentElement: { get() { return this.parentNode; } },
  value: { set(v) { this.typed = String(v); }, get() {
    if (this.typed !== undefined || this.tagName !== "select") return this.typed ?? this.getAttribute("value") ?? "";
    const options = this.all().filter((n) => n.tagName === "option");
    return (options.find((n) => n.attrs.has("selected")) || options[0]).value;
  } },
});
El.prototype.before = () => {};
const { number, path: box, value, results } = JSON.parse(fs.readFileSync(0, "utf8"));
const file = async (u) => fs.readFileSync(path.resolve("docs/site", String(u).split("?")[0]), "utf8");
Object.assign(globalThis, { window: globalThis, Node: El, location: { search: `?card=${number}` }, addEventListener() {},
  fetch: async (u) => ({ ok: true, json: async () => JSON.parse(await file(u)) }) });
require("vm").runInThisContext(fs.readFileSync("docs/site/site.js", "utf8"));
(async () => {
  const asked = [], shown = [];
  const live = { state: "ready", on(type, fn) { if (type === "ready") fn({}); }, call: (inputs) => new Promise((done) => asked.push({ inputs: JSON.stringify(inputs), done })) };
  const card = await Spellbook.card(new El("main"), { connect: () => live });
  card.on("run", ({ inputs, result }) => shown.push({ inputs, answer: result.answer }));
  card.form.node.on_submit({ preventDefault() {} });
  card.form.set(box, value);
  for (let k = 0; k < asked.length; k++) { asked[k].done({ result: results[JSON.parse(asked[k].inputs)[box]] }); await new Promise((done) => setTimeout(done, 5)); }
  process.stdout.write(JSON.stringify({ first: JSON.parse(asked[0].inputs), shown, boxes: card.form.get() }));
})().catch((e) => { console.error(e); process.exit(1); });
"""


def _calc(tool, inputs):
    key = (tool, json.dumps(inputs, sort_keys=True))
    if key not in _seen:
        _seen[key] = _run(_manifest()["tools"][tool]["kind"], tool, inputs)
    return _seen[key]


def _start(tool):
    card = next(c for c in _cards() if c.get("tool") == tool)
    manifest = _manifest()
    return manifest["inputs"].get(card["number"], manifest["tools"][tool]["example"])


def _cases(tool):
    return json.loads((CASES / f"{tool}.json").read_text(encoding="utf-8"))


def _work(tool, all_answers):
    """Every job through the guide's run(), its own calculator runs included. [(answers, inputs, result)]"""
    found = [[] for _ in all_answers]
    inputs = [None] * len(all_answers)
    results = [None] * len(all_answers)
    todo = list(range(len(all_answers)))
    for _ in range(12):
        if not todo:
            break
        again = []
        for i, r in zip(todo, _js(tool, [{"what": "run", "answers": all_answers[i], "found": found[i]} for i in todo])):
            if r["pending"]:
                found[i].append([r["pending"], _calc(tool, r["pending"])])
                again.append(i)
            elif r["inputs"] is None:
                inputs[i], results[i] = found[i][-1]
            else:
                inputs[i], results[i] = r["inputs"], _calc(tool, r["inputs"])
        todo = again
    assert not todo, "run() keeps asking the calculator for more"
    return list(zip(all_answers, inputs, results))


def _plain(words, where):
    text = " ".join(str(w) for w in words if w != "")
    assert not re.search(r"undefined|NaN|\bnull\b|\[object|Infinity|\$\{", text), f"{where}: {text}"
    assert not re.search(r"  |\s[.,;:]", text.replace("...", "")), f"{where}: stray space in {text!r}"
    return text


def _figures_are_real(tool, words, data, where):
    """A figure in the words is an input, comes from the result, or is written in the guide itself (a code rule)."""
    source = _raw_numbers((SITE / "guides" / f"{tool}.js").read_text(encoding="utf-8"))
    raw = _raw_numbers(re.sub(r"(?<=\d),(?=\d{3})", "", json.dumps(data, ensure_ascii=False)))
    for figure in re.findall(r"\d[\d,]*(?:\.\d+)?", words):
        figure = figure.rstrip(",")
        plain = figure.replace(",", "")
        assert plain in source or plain in raw or _rounds_to(figure, raw), f"{where}: {figure} is not in the job or the result: {words}"


def _with(answers, key, value):
    changed = {k: v for k, v in answers.items() if k != "said"}
    changed[key] = value
    return changed


def _fill(field, rng):
    lo, hi = field["min"], field["max"]
    if lo > 0 and hi / lo > 50:
        v = math.exp(rng.uniform(math.log(lo), math.log(hi)))
    else:
        v = rng.uniform(lo, hi)
    return round(v) if field.get("whole") or hi > 300 else round(v, 1) if hi > 5 else round(v, 2)


def _in_range(field, v):
    return min(field["max"], max(field["min"], v))


def _random_jobs(tool, count, seed=20261225):
    """Whole jobs answered at random, question by question, the way the page asks them."""
    rng = random.Random(f"{seed}{tool}")
    jobs, done = [{} for _ in range(count)], []
    for _ in range(40):
        if not jobs:
            break
        left = []
        for a, r in zip(jobs, _js(tool, [{"what": "asked", "answers": a} for a in jobs])):
            if r["open"] is None:
                done.append(a)
                continue
            q = next(q for q in r["questions"] if q["id"] == r["open"][0])
            if q["options"] and (not q["fields"] or rng.random() < 0.4):
                a[q["id"]] = rng.choice(q["options"])[0]
            else:
                tries = a.pop("_tries", 0) + 1
                assert tries < 60, f"{q['id']}: no answer in its own ranges gets past its check: {r['open'][1]}"
                a[q["id"]] = {f["id"]: _in_range(f, _fill(f, rng)) for f in q["fields"] if not (f.get("optional") and rng.random() < 0.4)}
                if r["open"][1] and q["id"] in a:
                    a["_tries"] = tries
            left.append(a)
        jobs = left
    for a in done:
        a.pop("_tries", None)
    assert len(done) > count * 0.6, f"only {len(done)} of {count} random jobs could be answered"
    return done


def _judge(tool, worked, lose=0.25):
    """The words of every answered job against the calculator's verdict. Returns the outcomes, None where refused."""
    ok = [(a, i, r) for a, i, r in worked if r["ok"]]
    said = _js(tool, [{"what": "outcome", "answers": a, "inputs": i, "result": r} for a, i, r in ok])
    shape = _js(tool, [{"what": "shape"}])[0]
    for (a, i, r), o in zip(ok, said):
        where = f"{tool} {json.dumps(a)}"
        s = o["said"]
        assert isinstance(s.get("good"), bool) and s["lead"].strip() and isinstance(s["todo"], list), where
        assert not (s["good"] and o["state"] in OPEN), f"{where}: told {s['lead']!r} but the calculator says {o['state'].upper()}"
        assert s["good"] or o["state"] != "pass", f"{where}: the calculator passes it and the lead is {s['lead']!r}"
        ask = s.get("ask")
        words = _plain([s["lead"], *s["todo"], o["against"], *o["counted"], *((ask or {}).get("say", ""),), (s.get("next") or {}).get("label", "")], where)
        _figures_are_real(tool, words, [i, r, a], where)
        for word in re.findall(r"\[([^\]]+)\]", words):
            assert word in shape["terms"], f"{where}: [{word}] has no meaning"
        if s.get("next"):
            assert set(s["next"]["answers"]) <= {*shape["ids"], "said"}, where
        if o["picture"]:
            _plain(o["picture"]["words"], where)
        for knob in shape["knobs"]:
            at = i
            for part in knob["path"].split("."):
                at = at[int(part)] if isinstance(at, list) and int(part) < len(at) else at.get(part) if isinstance(at, dict) else None
            if at is not None:
                assert _same(at, knob["options"]), f"{where}: the full card's {knob['label']!r} cannot hold {at!r}"
    if lose is not None:
        lost = len(worked) - len(ok)
        assert lost <= len(worked) * lose, f"{lost} of {len(worked)} jobs were refused: " + json.dumps([r["needs"] for _, _, r in worked if not r["ok"]][:6])
    outcomes = iter(said)
    return [next(outcomes) if r["ok"] else None for _, _, r in worked]


def _same(value, options):
    text = "true" if value is True else "false" if value is False else str(value)
    if text in options:
        return True
    try:
        return any(float(o) == float(text) for o in options if re.fullmatch(r"-?[\d.]+", o))
    except ValueError:
        return False


def test_every_card_with_a_calculator_has_a_walk_through():
    assert set(GUIDES) == {c["tool"] for c in _cards() if c.get("tool")}


@pytest.mark.parametrize("tool", GUIDES)
def test_the_practice_job_and_the_try_it_step(tool):
    start = _start(tool)
    result = _calc(tool, start)
    shape, p = _js(tool, [{"what": "shape"}, {"what": "practice", "inputs": start, "result": result}])
    assert len(shape["steps"]) == 3 and len(shape["view"]) == 4
    assert sum(p["right"]) == 1, f"exactly one guess is right: {list(zip(shape['choices'], p['right']))}"
    _figures_are_real(tool, _plain(p["say"], tool), [start, result], tool)
    # Nothing on the guess screen may give the answer away.
    if p["before"]:
        shown = " ".join([*p["before"]["words"], *p["blind"]])
        assert not re.search(r"\b(PASS|FAIL|MARGINAL|HOLD)\b", shown), shown
        # Text no smaller than 11 px where the picture is narrowest: a phone 320 px wide.
        wide = min(286, shape["view"][2] / shape["view"][3] * 192)
        for part in ("before", "after"):
            if p[part]["smallest"]:
                assert p[part]["smallest"] * wide / shape["view"][2] >= 10.99, f"{p[part]['smallest']} units is under 11 px on a small phone"
    values = shape["turn"]
    assert str(p["get"]) in {str(v) for v in values}, f"the practice job starts at {p['get']}, which is not a stop: {values}"
    stops = [s["inputs"] for s in _js(tool, [{"what": "stop", "inputs": start, "value": v} for v in values])]
    results = [_calc(tool, s) for s in stops]
    assert all(r["ok"] for r in results), [r.get("needs") for r in results if not r["ok"]][:3]
    turned = _js(tool, [{"what": "turned", "inputs": i, "result": r} for i, r in zip(stops, results)])
    for i, r, t in zip(stops, results, turned):
        _figures_are_real(tool, _plain([*t["says"], t["shows"]], tool), [i, r], tool)
        assert t["says"][:-1], f"at {t['shows']} the step says nothing"
        if t["fix"]:
            fixed = _calc(tool, t["fix"]["inputs"])
            assert fixed["ok"], fixed
            after = _js(tool, [{"what": "turned", "inputs": t["fix"]["inputs"], "result": fixed}])[0]
            assert after["state"] not in OPEN, f"{tool}: {t['fix']['label']!r} does not fix it: {after['state']}"
    figures = {(t["state"], t["value"]) for t in turned}
    assert len(figures) > 1, "nothing changes however far it is turned"


@pytest.mark.parametrize("tool", GUIDES)
def test_a_quick_tap_there_and_back_never_leaves_the_other_settings_answer(tool):
    if not shutil.which("node"):
        pytest.skip("Node.js is not installed here; the walk-throughs are checked where it is.")
    # + then - before the first answer was in used to leave the answer for + under the count for -: a PASS where
    # this setting fails.
    start = _start(tool)
    values = _js(tool, [{"what": "shape"}])[0]["turn"]
    now = [str(v) for v in values].index(str(_js(tool, [{"what": "practice", "inputs": start, "result": _calc(tool, start)}])[0]["get"]))
    away = now + 1 if now + 1 < len(values) else now - 1
    there = _js(tool, [{"what": "stop", "inputs": start, "value": values[away]}])[0]["inputs"]
    jobs = [start, there, _js(tool, [{"what": "stop", "inputs": there, "value": values[now]}])[0]["inputs"]]
    runs = [{"inputs": job, "result": _calc(tool, job)} for job in jobs]
    ran = subprocess.run([shutil.which("node"), "-e", _TAP_JS], input=json.dumps({"tool": tool, "runs": runs, "up": away > now}), cwd=str(ROOT),
                         capture_output=True, text=True, encoding="utf-8", timeout=60, check=False)
    assert ran.returncode == 0, ran.stderr[-3000:]
    seen = json.loads(ran.stdout)
    assert seen["back"]["count"] == seen["first"]["count"] != seen["away"]["count"]
    if jobs[2] == jobs[0]:
        assert seen["back"] == seen["first"]
    # And with no calculator the count stays with the answer on screen.
    assert seen["stuck"]["count"] == seen["away"]["count"]


_ROWS_JS = _PAGE_JS + r"""
(async () => {
  const { runs } = JSON.parse(fs.readFileSync(0, "utf8"));
  const scene = (await import(url.pathToFileURL(path.resolve("docs/site/scenes/ev-service-capacity.js")).href)).default;
  const out = [];
  for (const layout of ["wide", "tall"]) for (const { what, inputs, result } of runs) {
    const root = new El("g"), [w, h] = layout === "tall" ? scene.tall : scene.size;
    scene.build({ svg: new El("svg"), root, layout, w, h, thumb: false })({ inputs, result, previous: null, moving: false, layout, thumb: false, sweep: null });
    const words = root.all().filter((n) => n.tagName === "text" && n.textContent.trim()).map((n) => [n.textContent, Number(n.getAttribute("y")), parseFloat(n.getAttribute("font-size") || n.style.fontSize)]);
    const dates = words.filter(([t]) => /^Jul \d+$/.test(t)).map(([, y]) => y);
    out.push({ what: `${what}, ${layout}`, rows: words.filter(([t]) => /^(Limit|Room|No room|Setpoint|Existing)\b/.test(t)), dates: Math.min(...dates) });
  }
  process.stdout.write(JSON.stringify(out));
})().catch((e) => { console.error(e); process.exit(1); });
"""


def test_the_words_on_the_charger_cards_chart_keep_a_row_each():
    # A light load on a small wire printed the room's words over the existing load's, and a limit far under the load
    # printed over the dates.
    if not shutil.which("node"):
        pytest.skip("Node.js is not installed here; the drawings are checked where it is.")
    start, runs = _start("ev-service-capacity"), []
    for load, rating, wire in [(1, 800, 760), (0.9, 800, 760), (0.3, 1200, 400), (0.15, 800, 310), (0.06, 400, 150), (0.03, 200, 60), (1, 100, 100),
                               (1, 400, 120), (0.2, 1200, 120), (0.6, 2000, 230), (0.45, 3000, 335), (1.6, 800, 760)]:
        job = json.loads(json.dumps(start))
        job["existing"].update(rating_amps=rating, conductor_ampacity_amps=wire, phase_amps=[round(a * load) for a in job["existing"]["phase_amps"]],
                               readings=[round(r * load, 1) for r in job["existing"]["readings"]])
        result = _run("engine", "ev-service-capacity", job)
        assert result["ok"], result
        runs.append({"what": f"load x{load}, {rating} A service, {wire} A wire", "inputs": job, "result": result})
    ran = subprocess.run([shutil.which("node"), "-e", _ROWS_JS], input=json.dumps({"runs": runs}), cwd=str(ROOT),
                         capture_output=True, text=True, encoding="utf-8", timeout=120, check=False)
    assert ran.returncode == 0, ran.stderr[-3000:]
    for seen in json.loads(ran.stdout):
        rows = sorted(seen["rows"], key=lambda row: row[1])
        assert len(rows) >= 3, seen
        for (_, above, _), (_, below, size) in itertools.pairwise(rows):
            assert below - above >= size * 0.9, seen
        assert rows[-1][1] <= seen["dates"] - 14, seen


def test_a_box_changed_while_run_works_gets_its_own_answer():
    # The answer for the job Run was pressed on used to stay up over the changed boxes: a PASS for 6 wires over a
    # form that says 9.
    if not shutil.which("node"):
        pytest.skip("Node.js is not installed here; the card's page is checked where it is.")
    start = _start("wire-derating")
    results = {ccc: _calc("wire-derating", dict(start, ccc=ccc)) for ccc in (6, 9)}
    ran = subprocess.run([shutil.which("node"), "-e", _RUN_JS], input=json.dumps({"number": "08", "path": "ccc", "value": 9, "results": results}), cwd=str(ROOT),
                         capture_output=True, text=True, encoding="utf-8", timeout=60, check=False)
    assert ran.returncode == 0, ran.stderr[-3000:]
    seen = json.loads(ran.stdout)
    assert seen["first"] == start
    assert seen["boxes"] == dict(start, ccc=9)
    assert results[9]["answer"] != results[6]["answer"]
    assert seen["shown"] == [{"inputs": seen["boxes"], "answer": results[9]["answer"]}]


@pytest.mark.parametrize("tool", GUIDES)
def test_this_cards_own_jobs_worked_by_hand(tool):
    cases = _cases(tool)
    assert len(cases) >= (1 if tool == "conduit-fill" else 5)
    for case, asked in zip(cases, _js(tool, [{"what": "asked", "answers": c["answers"]} for c in cases])):
        assert asked["open"] is None, f"{case['why']}: {asked['open']}"
        assert set(case["answers"]) <= {*(q["id"] for q in asked["questions"]), "said"}, f"{case['why']}: an answer nobody asked for"
    worked = _work(tool, [c["answers"] for c in cases])
    for case, o, (_, inputs, result) in zip(cases, _judge(tool, worked, lose=None), worked):
        if case["state"] == "refused":
            assert o is None, case["why"]
            continue
        assert o is not None, f"{case['why']}: {result.get('needs')}"
        words = " ".join([o["said"]["lead"], *o["said"]["todo"], o["against"], o["value"], *o["counted"]])
        assert (o["state"], o["said"]["good"]) == (case["state"], case["good"]), f"{case['why']}: {o['state']} {words} {inputs}"
        for part in case.get("says", []):
            assert part in words, f"{case['why']}: no {part!r} in {words}"
        for part in case.get("never", []):
            assert part not in words, f"{case['why']}: {part!r} is in {words}"


@pytest.mark.parametrize("tool", GUIDES)
def test_the_made_up_job_can_be_answered_from_what_is_found(tool):
    shape = _js(tool, [{"what": "shape"}])[0]
    made = shape["made"]
    asked = _js(tool, [{"what": "asked", "answers": made["answers"]}])[0]
    ids = [q["id"] for q in asked["questions"]]
    assert asked["open"] is None and set(made["answers"]) == set(made["found"]) == set(ids), f"{asked['open']}: {ids}"
    assert set(made.get("filled", [])) <= set(ids)
    words = _plain([made["say"], *made["found"].values()], tool)
    assert all(word in shape["terms"] for word in re.findall(r"\[([^\]]+)\]", words))
    for q in ids:
        given = made["answers"][q]
        if isinstance(given, dict) and q not in made.get("filled", []):
            read = _raw_numbers(re.sub(r"(?<=\d),(?=\d{3})", "", made["found"][q]))
            for name, v in given.items():   # 14 kA is typed as 14,000; one of something, or none, is said in words
                assert v in (0, 1) or {f"{v:g}", f"{v / 1000:g}"} & {f"{float(n):g}" for n in read}, f"{tool} {q}: {name} {v} is not in {made['found'][q]!r}"
    _judge(tool, _work(tool, [made["answers"]]), lose=0)


@pytest.mark.parametrize("tool", GUIDES)
def test_every_choice_and_the_ends_of_every_field_run(tool):
    jobs = []
    for case in _cases(tool)[: 3 if tool != "conduit-fill" else 1]:
        base = {k: v for k, v in case["answers"].items() if k != "said"}
        for q in _js(tool, [{"what": "asked", "answers": base}])[0]["questions"]:
            _plain([q["title"], q["short"], q["where"], q["told"], q["show"]], tool)
            assert q["options"] or q["fields"], q["id"]
            assert len(q["short"]) <= 13, f"{q['short']!r} is too long for the list of answers"
            jobs += [_with(base, q["id"], o[0]) for o in q["options"]]
            was = base[q["id"]] if isinstance(base.get(q["id"]), dict) else None
            for f in q["fields"]:
                assert f["min"] < f["max"], f
                if was is not None:
                    jobs += [_with(base, q["id"], {**was, f["id"]: f[end]}) for end in ("min", "max")]
    # A change can open a question the case never answered, or put a number out of its new range: those stop there.
    ready = [a for a, r in zip(jobs, _js(tool, [{"what": "asked", "answers": a} for a in jobs])) if r["open"] is None]
    assert len(ready) >= len(jobs) * 0.6
    limit = 90 if tool == "ev-service-capacity" else 400
    _judge(tool, _work(tool, random.Random(tool).sample(ready, limit) if len(ready) > limit else ready))


@pytest.mark.parametrize("tool", GUIDES)
def test_a_spread_of_whole_jobs_never_reads_better_than_the_calculator(tool):
    jobs = _random_jobs(tool, 40 if tool == "ev-service-capacity" else 150)
    said = [o for o in _judge(tool, _work(tool, jobs), lose=0.5) if o]
    assert len({o["said"]["lead"] for o in said}) > 1 or len({o["value"] for o in said}) > 1


@pytest.mark.parametrize("tool", GUIDES)
def test_marked_words_have_meanings_and_links_go_somewhere(tool):
    source = (SITE / "guides" / f"{tool}.js").read_text(encoding="utf-8")
    shape = _js(tool, [{"what": "shape"}])[0]
    for term, meaning in shape["terms"].items():
        assert f"[{term}]" in source or "${feeder.insulation}" in source or "[${" in source, f"no one can tap {term!r}"
        assert meaning[0].islower() or meaning[0].isupper() and meaning.split()[0].isupper() or meaning[0].isdigit(), f"{term}: the meaning follows a colon"
    cards = {c["number"] for c in _cards()}
    for m in shape["more"]:
        assert m["text"].endswith("."), m
        if m.get("href"):
            number = re.fullmatch(r"card\.html\?card=([\w%]+)", m["href"])
            assert number and number[1].replace("%20", " ") in cards and m["link"], m


def _typed(tool, name):
    """A table typed into a guide, as Python: {'208': {'15': '41', ...}} or the rows of a list."""
    text = (SITE / "guides" / f"{tool}.js").read_text(encoding="utf-8")
    return re.search(rf"const {name} = ([\[{{].*?[\]}}]);", text, re.DOTALL).group(1)


def test_amps_typed_into_a_walk_through_are_the_calculators_own():
    from ohmni_calc import tables
    flc = tables.TABLES["motor_flc_3ph"]
    # Card 05: a transformer's rated amps, kVA x 1000 / (1.732 x V), never rounded up.
    rows = re.findall(r"(\d+): \{([^}]*)\}", _typed("motor-start", "RATED"))
    assert [v for v, _ in rows] == ["208", "240", "480"]
    for volts, row in rows:
        for kva, amps in re.findall(r"([\d.]+): (\d+)", row):
            real = float(kva) * 1000 / (3 ** 0.5 * float(volts))
            assert real - 1.01 < int(amps) <= real + 0.51, f"{kva} kVA at {volts} V: {amps} A, worked {real:.1f}"
    # Card 04: the motor table's 460 V column.
    for hp, amps in re.findall(r'\["([\d.]+)", "([\d.]+)"\]', _typed("commercial-addition", "MOTORS")):
        assert float(amps) == flc["values"][hp][flc["columns"].index("460V")], f"{hp} hp"
    # Card 07: the most nameplate amps a horsepower is offered for is 1.5 x the table, the tool's own line.
    for hp, row in re.findall(r"([\d.]+): (\[(?:\[.*?\]|null)(?:, (?:\[.*?\]|null))*\])", _typed("motor-circuit", "AMPS")):
        for volts, pair in zip(("200V", "208V", "230V", "460V", "575V"), json.loads(row), strict=True):
            if pair:
                table = flc["values"][hp][flc["columns"].index(volts)]
                assert abs(pair[1] - 1.5 * table) < 0.06 and pair[0] >= 0.5 * table, f"{hp} hp at {volts}: {pair}, table {table}"


def test_the_charger_card_draws_with_the_ground_fault_question_answered():
    for given in ("yes", "no"):
        inputs = dict(_start("ev-branch-circuit"), connection="receptacle", gfci_provided=given)
        result = _calc("ev-branch-circuit", inputs)
        got = _js("ev-branch-circuit", [{"what": "turned", "inputs": inputs, "result": result}])[0]
        assert (got["state"] == "fail") is (given == "no"), got


@pytest.mark.parametrize("tool", GUIDES)
def test_the_full_card_draws_every_job_a_walk_through_hands_it(tool, monkeypatch):
    # "See all the work" puts the person's own job in the full drawing, one after another. The home page's
    # thumbnail only ever draws the card's own job, and a job may have no limit for the chart to mark.
    js = test_site._SCENE_JS
    for old, new in ((', ["wide", true]]', "]"), ("&& !Number.isFinite(v)", "&& v === undefined")):
        assert js.count(old) == 1
        js = js.replace(old, new)
    monkeypatch.setattr(test_site, "_SCENE_JS", js)
    file = f"docs/site/scenes/{tool}.js"
    done = [(i, r) for _, i, r in _work(tool, [c["answers"] for c in _cases(tool)]) if i and r and r.get("ok")]
    assert done
    drawn = _scene_js({file: [{"inputs": i, "result": r} for i, r in done]})[file]["pictures"]
    assert len(drawn) == 2 * len(done)
    for picture in drawn:
        assert not re.search(r"\b(NaN|undefined|null)\b", picture["words"]), picture["words"]


# ---------- answers that come in the card's address (kit/questions.js fromLink) ----------

_LINK_JS = r"""
(async () => {
  const fs = require("fs"), path = require("path"), url = require("url");
  const { tool, hashes } = JSON.parse(fs.readFileSync(0, "utf8"));
  const load = async (p) => import(url.pathToFileURL(path.resolve("docs/site", p)).href);
  const guide = (await load(`guides/${tool}.js`)).default, Q = await load("kit/questions.js");
  const first = guide.questions[0], starts = [{}, ...(first.options ? first.options({}) : []).map((o) => ({ [first.id]: o.value }))];
  const every = guide.questions.flatMap((q) => {
    const boxes = q.fields ? q.fields({}) : [], values = [...new Set(starts.flatMap((a) => (q.options ? q.options(a) : [])).map((o) => String(o.value)))];
    return [...(values.length || boxes.length < 2 ? [[q.id, values]] : []), ...(boxes.length > 1 ? boxes.map((f) => [`${q.id}.${f.id}`, []]) : [])];
  });
  const read = hashes.map((h) => { const got = Q.fromLink(guide, h); return got && { ...got, open: (Q.firstOpen(guide, got.answers) || {}).id || null }; });
  console.log(JSON.stringify({ every, read }));
})();
"""


def _links(tool, hashes):
    ran = subprocess.run([shutil.which("node"), "-e", _LINK_JS], input=json.dumps({"tool": tool, "hashes": hashes}),
                         capture_output=True, text=True, encoding="utf-8", cwd=ROOT, timeout=60, check=False)
    assert ran.returncode == 0, ran.stderr
    out = json.loads(ran.stdout)
    return dict(out["every"]), out["read"]


@pytest.mark.skipif(not shutil.which("node"), reason="needs node")
def test_a_filled_in_link_holds_only_what_it_says():
    whole, some, odd, twice, job, none, low = _links("conduit-fill", [
        "#pipe=PVC%2040&size=1-1/2&wire=1/0&jacket=THHN&count=4&ground=6", "#wire=10&count=12",
        "#pipe=EMT&size=7/8&count=13&colour=red", "#pipe=EMT&pipe=IMC&size=2", "#job=abc&pipe=EMT", "#find",
        "#pipe=emt&ground=None"])[1]
    assert whole == {"answers": {"pipe": "PVC 40", "size": "1-1/2", "wire": "1/0", "jacket": "THHN", "count": 4, "ground": "6"},
                     "unread": [], "open": None}
    assert some == {"answers": {"wire": "10", "count": 12}, "unread": [], "open": "pipe"}   # nothing filled in for them
    assert odd == {"answers": {"pipe": "EMT"}, "unread": [{"id": "size", "said": "7/8"}, {"id": "count", "said": "13"}], "open": "size"}
    assert twice["answers"] == {"size": "2"} and twice["unread"] == [{"id": "pipe", "said": "EMT, IMC"}]
    assert job is None and none is None
    assert low["answers"] == {"pipe": "EMT", "ground": "none"}


@pytest.mark.skipif(not shutil.which("node"), reason="needs node")
def test_a_filled_in_link_fills_typed_boxes():
    whole, kva, comma, wild, unit, both, bare, twice, early = _links("transformer-capacity", [
        "#phase=3&volts=480-208&load.amps=212.5&spare=0.25&special=none", "#phase=1&load.kva=62&special=Motor_Starting",
        "#load.amps=1,200", "#phase=3&load.amps=5000", "#load.amps=260A", "#load.amps=260&load.kva=62", "#load=62",
        "#load.kva=62&load.kva=75", "#volts=480-208"])[1]
    assert whole == {"answers": {"phase": 3, "volts": "480-208", "load": {"amps": 212.5}, "spare": "0.25", "special": "none"},
                     "unread": [], "open": None}
    assert kva["answers"] == {"phase": 1, "load": {"kva": 62}, "special": "motor_starting"} and kva["open"] == "volts"
    assert comma["answers"] == {"load": {"amps": 1200}} and comma["open"] == "phase"
    assert wild["answers"] == {"phase": 3} and wild["unread"] == [{"id": "load", "said": "5000"}]   # past what the box takes
    for read, said in ((unit, "260A"), (both, "260, 62"), (bare, "62"), (twice, "62, 75")):         # never guessed at
        assert not read["answers"] and read["unread"] == [{"id": "load", "said": said}]
    assert not early["answers"] and early["unread"] == [{"id": "volts", "said": "480-208"}]          # the choices hang on the phase
    one, two = _links("wire-derating", ["#lugs=75&load.long=40&load.rest=0", "#load.long=40"])[1]
    assert one["answers"] == {"lugs": "75", "load": {"long": 40, "rest": 0}} and not one["unread"]
    assert not two["answers"] and two["unread"] == [{"id": "load", "said": "40"}]                    # half an answer is asked whole


@pytest.mark.skipif(not shutil.which("node"), reason="needs node")
@pytest.mark.parametrize(("tool", "whole_lists"), [("conduit-fill", ("pipe", "jacket")), ("transformer-capacity", ("phase", "volts", "spare", "special"))])
def test_the_agent_guide_names_the_cards_own_answers(tool, whole_lists):
    """The guide's example link opens whole, and every name and value in the table under it is one the card takes."""
    guide = (ROOT / "AGENT_GUIDE.md").read_text(encoding="utf-8")
    example = re.search(rf"`https://\S+card\.html\?tool={tool}(#[^`]+)`\n\n((?:\|.*\n)+)", guide)
    every, [read] = _links(tool, [example[1]])
    assert read["open"] is None and not read["unread"]
    rows = dict(re.findall(r"^\| `([\w.]+)` \| [^|]+ \| ([^|]+) \|$", example[2], re.MULTILINE))
    assert list(rows) == list(every)
    named = {name: set(re.findall(r"`([^`]+)`", text)) for name, text in rows.items()}
    for name, values in named.items():
        assert values <= set(every[name]), name
    for name in whole_lists:
        assert named[name] == set(every[name]), name
