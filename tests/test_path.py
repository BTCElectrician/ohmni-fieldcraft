"""The six jobs on the front page (docs/site/path/), tapped through from the first question to the last practice round.

Every figure a job shows comes from <job>.json, which ops/build_path.py writes by running the calculators. These tests
hold the files to the calculators, the list of jobs to the list of cards, and every screen's words to those figures.
"""
import importlib.util
import json
import re
import shutil
import subprocess

import pytest
from test_site import ROOT, SITE, _cards, _raw_numbers, _rounds_to
from test_walks import _PAGE_JS

PATH = SITE / "path"
JOBS = ("fan", "panel", "service", "chargers", "solar", "battery")

_JS = _PAGE_JS + r"""
Object.defineProperty(El.prototype, "parentElement", { get() { return this.parentNode; } });
Object.assign(El.prototype, {
  click() { if (!this.disabled) this.on_click({ currentTarget: this }); },
  replaceWith(node) { const up = this.parentNode, at = up.kids.indexOf(this); node.remove(); node.parentNode = up; up.kids.splice(at, 1, node); this.parentNode = null; },
});
globalThis.location = { hash: "", replace(to) { throw new Error(`sent to ${to}`); } };
(async () => {
  const load = async (p) => import(url.pathToFileURL(path.resolve("docs/site/path", p)).href);
  const J = await load("jobs.js"), { show } = await load("job.js"), only = process.argv[1];
  if (!only) {
    const order = [], first = J.JOBS[0].cards[0];
    for (let n = first; n; n = (J.cardAfter(n) || {}).number) order.push(n);
    process.stdout.write(JSON.stringify({ jobs: J.JOBS, order }));
    return;
  }
  const job = J.JOBS.find((j) => j.id === only), content = (await load(`${only}.js`)).default;
  const data = JSON.parse(fs.readFileSync(`docs/site/path/${only}.json`, "utf8"));
  const links = { cardUrl: (n) => `card.html?card=${n}`, slug: (n) => n }, main = new El("main"), out = [];
  const buttons = (node = main) => node.all().filter((n) => n.tagName === "button"), called = (text) => buttons().find((b) => b.textContent === text);
  const open = (id) => show(main, job, content, data, id, links);
  const see = (at) => {
    for (const b of main.all().filter((n) => n.classList.contains("walk-term"))) b.click();   // every marked word opens its meaning
    const words = main.all().filter((n) => n.kids.some((k) => k.tagName === "#text")).map((n) => n.textContent);
    const labels = main.all().flatMap((n) => [n.getAttribute("aria-label")]).filter(Boolean);
    const broken = main.all().flatMap((n) => [...n.attrs].filter(([, v]) => /NaN|undefined|Infinity/.test(v)).map(([k, v]) => `${n.tagName} ${k}="${v}"`));
    out.push({ at, words: [...words, ...labels], broken });
  };
  const qs = content.questions(data), most = Math.max(...Object.values(qs).map((q) => q.choices.length));
  for (let pass = 0; pass < most; pass++) {
    J.forget(only);
    for (const id of job.steps) {
      const q = qs[id], i = Math.min(pass, q.choices.length - 1);
      if (q.answer.length !== q.choices.length) throw new Error(`${id}: an answer for each choice`);
      open(id); see(`${id}`);
      buttons(main.querySelector(".p-choices"))[i].click(); see(`${id}, said ${q.choices[i].label}`);
      if (q.fix) { called(q.fix.label).click(); see(`${id}, put right`); }
      if (!q.turn) continue;
      called("Break it first").click();
      const [less, more] = buttons(main.querySelector(".p-stepper"));
      while (!less.disabled) less.click();
      for (let k = 0; ; k++) {
        see(`${id}, stop ${k}`);
        const fix = q.turn.fix && q.turn.fix(q.turn.values[k]), b = fix && called(fix.label);
        if (b) { b.click(); see(`${id}, stop ${k} put right`); }
        if (more.disabled) break;
        more.click();
      }
    }
    open("done"); see("done");
    const start = content.done(data).start;
    if (start) { called(start.button).click(); see("done, on"); }
  }
  const row = J.saved(only).cells, all = content.solo(data), rounds = [];
  for (const [r, j] of all.jobs.entries()) for (const miss of [false, true]) {
    J.saved(only).solo = r; J.saved(only).picks = {};
    open("solo"); see(`solo ${r}`);
    main.all().filter((n) => n.tagName === "fieldset").forEach((set, g) => {
      const { id, options } = j.groups[g], right = options.findIndex(([v]) => v === j.right[id]);
      buttons(set)[miss ? (right + 1) % options.length : right].click();
    });
    called("Check it").click(); see(`solo ${r}${miss ? ", missed" : ", right"}`);
    const said = main.querySelector("h1").textContent;
    rounds.push([miss, said === all.all, said]);
  }
  process.stdout.write(JSON.stringify({ screens: out, row, rounds, cards: Object.fromEntries(job.steps.map((id) => [id, qs[id].card])), fills: Object.keys(content.fills(data)) }));
})().catch((e) => { process.stderr.write(String(e && e.stack || e)); process.exit(1); });
"""


def _js(*args):
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is not installed here; the jobs are checked where it is.")
    done = subprocess.run([node, "-e", _JS, *args], cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", timeout=120, check=False)
    assert done.returncode == 0, done.stderr[-3000:]
    return json.loads(done.stdout)


def test_the_jobs_figures_are_what_the_calculators_give():
    spec = importlib.util.spec_from_file_location("build_path", ROOT / "ops" / "build_path.py")
    build_path = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build_path)
    stale = [path.name for path, text in build_path.files().items() if path.read_text(encoding="utf-8") != text]
    assert not stale, f"{stale} are out of date. Run python ops/build_path.py"


def test_every_card_is_in_one_job_and_leads_to_the_next():
    got = _js()
    numbers = [card["number"] for card in _cards()]
    listed = [number for job in got["jobs"] for number in job["cards"]]
    assert tuple(job["id"] for job in got["jobs"]) == JOBS
    assert sorted(listed) == sorted(numbers), "each card belongs to exactly one job"
    assert got["order"] == listed, "the next step from each card runs through the whole book"
    assert all((PATH / f"{name}.{kind}").is_file() for name in JOBS for kind in ("js", "json"))
    lessons = json.loads((PATH / "lessons.json").read_text(encoding="utf-8"))
    assert sorted(lessons) == sorted(numbers)


@pytest.mark.parametrize("name", JOBS)
def test_a_job_reads_right_on_every_screen(name):
    job = next(j for j in _js()["jobs"] if j["id"] == name)
    got = _js(name)
    assert set(got["cards"].values()) == set(job["cards"]), "each card in the job is asked about"
    cells = [cell for cell, _ in job["row"]["cells"]]
    assert sorted(got["fills"]) == sorted(cells) and all(got["row"].get(cell) for cell in cells), "the row is full at the end"
    for miss, all_right, said in got["rounds"]:
        assert all_right is not miss, said
    baked = (PATH / f"{name}.json").read_text(encoding="utf-8")
    raw = _raw_numbers(re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", baked))
    strays = []
    for screen in got["screens"]:
        assert not screen["broken"], (screen["at"], screen["broken"])
        for text in screen["words"]:
            assert not re.search(r"undefined|NaN|\[object|\bnull\b|Infinity|[\[\]]", text), (screen["at"], text)
            # A figure with a decimal point or a thousands comma came off a calculator, so it has to be one of its
            # own. Code book sections and the 125 percent multiplier are the only others.
            figures = re.sub(r"NEC \S+|× 1\.25\b", " ", text)
            for figure in re.findall(r"(?<![\d.,])\d+(?:,\d{3})*(?:\.\d+)?(?![\d,]|\.\d)", figures):
                if ("." in figure or "," in figure) and not _rounds_to(figure, raw):
                    strays.append((screen["at"], figure, text))
    assert not strays, strays[:8]


# ---------- the building: what feeds what ----------

_BUILDING_JS = """
import { pathToFileURL } from "node:url";
const B = await import(pathToFileURL("docs/site/path/building.js").href), ids = Object.keys(B.PIECES);
process.stdout.write(JSON.stringify({ pieces: B.PIECES, rooms: Object.keys(B.ROOMS),
  route: Object.fromEntries(ids.map((id) => [id, B.route(id)])), feeds: Object.fromEntries(ids.map((id) => [id, B.feedsTo(id)])),
  traced: JSON.parse(process.argv[1]).map(([k, feeds]) => B.onPath(k, feeds)) }));
"""


def _building(traces=()):
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is not installed")
    done = subprocess.run([node, "--input-type=module", "-e", _BUILDING_JS, json.dumps(list(traces))], cwd=str(ROOT), capture_output=True,
                          text=True, encoding="utf-8", timeout=60, check=False)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def test_the_building_puts_every_card_on_one_piece_and_every_piece_in_a_room():
    got = _building()
    placed = [n for piece in got["pieces"].values() for n in piece.get("cards", [])]
    assert sorted(placed) == sorted(card["number"] for card in _cards())
    assert all(piece["room"] in got["rooms"] and piece["name"] and piece["say"] for piece in got["pieces"].values())
    # A room that is hot: the mechanical room, never the roof.
    assert next(piece["room"] for piece in got["pieces"].values() if "08" in piece.get("cards", [])) == "mech"


def test_the_power_reaches_each_piece_through_the_one_that_feeds_it():
    got = _building()
    way = got["route"]
    to_panel = ["utility", "board", "transformer", "panel"]
    assert way["fan"] == [*to_panel, "starter", "fan"]
    assert way["lights"] == [*to_panel, "lighting", "lights"]
    assert way["critical"] == [*to_panel, "storage", "critical"]
    assert way["pump"] == ["utility", "board", "motors", "pump"]
    assert way["charger"] == ["utility", "board", "depot", "stepdown", "chargers", "charger"]
    # The sun's power starts on the roof and comes down to the panel. Nothing in the building feeds the modules.
    assert way["inverter"] == ["modules", "inverter"] and got["feeds"]["inverter"] == ["panel"]
    assert "inverter" not in got["feeds"]["panel"]


def test_a_run_lights_only_on_the_way_to_the_piece_picked():
    cases = [("svc", ["svc/t1/dp/la"], True), ("svc/t1/dp", ["svc/t1/dp/la"], True), ("svc/t1/dp/la", ["svc/t1/dp/la"], True),
             ("svc/t1/dp/ef", ["svc/t1/dp/la"], False), ("svc/mcc", ["svc/t1"], False), ("svc", [""], False),
             ("svc/db/tev", ["svc/db/*"], True), ("svc/db", ["svc/db/tev/*"], True), ("svc/mcc", ["svc/db/*"], False)]
    assert _building([(k, feeds) for k, feeds, _ in cases])["traced"] == [want for _, _, want in cases]


def test_the_front_page_opens_the_building():
    app = (PATH / "app.js").read_text(encoding="utf-8")
    assert 'href: "#building"' in app and "^building(-|$)" in app and 'import("./building.js")' in app
    html = (SITE / "index.html").read_text(encoding="utf-8")
    stamp = json.loads((SITE / "py" / "manifest.json").read_text(encoding="utf-8"))["assets"]
    assert f'href="path/building.css?v={stamp}"' in html
    assert all(f"./path/{name}?v={stamp}" in html for name in ("building.js", "cutaway.js"))


def test_every_piece_is_drawn_on_a_run_the_drawing_has():
    cutaway = (PATH / "cutaway.js").read_text(encoding="utf-8")
    spots = cutaway[cutaway.index("const SPOTS"):]
    runs = set(re.findall(r's\.k = "([^"]*)"', cutaway)) | {"svc/mcc/p1", "svc/mcc/ahu"}
    pieces = _building()["pieces"]
    assert set(re.findall(r"^  (\w+): \[\[", spots, re.MULTILINE)) == set(pieces)
    assert {piece["k"] for piece in pieces.values()} <= runs
