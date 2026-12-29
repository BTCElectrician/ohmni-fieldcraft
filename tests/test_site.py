"""The spell book website runs the repository's own calculators; its built files must match them."""

import copy
import decimal
import importlib.util
import io
import json
import random
import re
import shutil
import subprocess
import zipfile
from pathlib import Path

import pytest

from ops import build_site

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "docs" / "site"


def _bridge():
    spec = importlib.util.spec_from_file_location("spellbook_bridge", SITE / "py" / "bridge.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _run(kind, name, inputs):
    return json.loads(_bridge().run_tool(kind, name, json.dumps(inputs)))


def _manifest():
    return json.loads((SITE / "py" / "manifest.json").read_text(encoding="utf-8"))


def _cards():
    return json.loads((SITE / "cards.json").read_text(encoding="utf-8"))


def _card_run(card):
    """Run the card's form exactly as the page starts it: the lesson input if named, else the tool's example."""
    manifest = _manifest()
    tool = manifest["tools"][card["tool"]]
    return _run(tool["kind"], card["tool"], manifest["inputs"].get(card["number"], tool["example"]))


def test_built_site_matches_the_code():
    problems = build_site.stale()
    assert not problems, f"{problems}. Rebuild with: {build_site.REBUILD}"


def test_every_card_lists_what_the_page_needs():
    cards = _cards()
    numbers = [card["number"] for card in cards]
    assert len(numbers) == len(set(numbers))
    required = {"number", "title", "tool", "image", "lesson", "blurb", "alt", "check"}
    for card in cards:
        assert required <= set(card) <= required | {"input"}, card
        assert card["check"] and all(isinstance(text, str) and text for text in card["check"]), card
        if "input" in card:
            assert card["input"].startswith("examples/calculations/") and (ROOT / card["input"]).is_file(), card


def test_every_card_form_reproduces_the_numbers_on_its_picture():
    for card in _cards():
        outcome = _card_run(card)
        assert outcome["ok"], (card["number"], outcome)
        shown = json.dumps(outcome["answer"], ensure_ascii=False) + outcome["worksheet"]
        missing = [text for text in card["check"] if text not in shown]
        assert not missing, f"card {card['number']}: the form's result does not show {missing}"


def _set_everywhere(data, key, value):
    found = 0
    if isinstance(data, dict):
        for name in data:
            if name == key:
                data[name] = value
                found += 1
            else:
                found += _set_everywhere(data[name], key, value)
    elif isinstance(data, list):
        for item in data:
            found += _set_everywhere(item, key, value)
    return found


def test_every_menu_word_is_one_its_tool_reads():
    from ohmni_calc import REGISTRY

    choices = json.loads((SITE / "choices.json").read_text(encoding="utf-8"))
    for name, fields in choices["menus"].items():
        assert name in REGISTRY, name
        for key, words in fields.items():
            assert words and len(words) == len(set(words)), (name, key)
            for word in words:
                inputs = copy.deepcopy(REGISTRY[name]["example"])
                if not _set_everywhere(inputs, key, word):
                    inputs[key] = word
                outcome = _run("engine", name, inputs)
                # Another input may need to change with the word; the word itself must never be the refusal.
                refused = [need for need in outcome.get("needs", [])
                           if f"'{key}'" in need or f"Unsupported {key}" in need or f"{word!r} is not one" in need]
                assert not refused, (name, key, word, refused)


def test_option_patterns_match_real_checks():
    choices = json.loads((SITE / "choices.json").read_text(encoding="utf-8"))
    for card in _cards():
        patterns = choices["alternatives"].get(card["tool"])
        if not patterns:
            continue
        names = [check["name"] for check in _card_run(card)["checks"]]
        for pattern in patterns:
            assert any(re.search(pattern, check) for check in names), (card["number"], pattern, names)


def test_pages_link_the_current_script_and_style():
    stamp = _manifest()["assets"]
    for page in build_site.PAGES:
        html = (SITE / page).read_text(encoding="utf-8")
        assert f"site.css?v={stamp}" in html and f"site.js?v={stamp}" in html, page


def test_every_live_card_runs_its_own_example_in_the_page_bridge():
    manifest = _manifest()
    assert manifest["tools"], "no live cards"
    for name, tool in manifest["tools"].items():
        outcome = _run(tool["kind"], name, tool["example"])
        assert outcome["ok"], (name, outcome)
        assert outcome["answer"], name
        assert outcome["worksheet"], name


def test_engine_result_carries_picture_checks_and_steps():
    from ohmni_calc import REGISTRY

    outcome = _run("engine", "conduit-fill", REGISTRY["conduit-fill"]["example"])
    assert outcome["figure_svg"].lstrip().startswith("<svg")
    assert outcome["checks"] and {check["state"] for check in outcome["checks"]} <= {"pass", "fail", "marginal", "hold"}
    assert outcome["steps"]


def test_motor_start_matches_the_card():
    outcome = _run("toolkit", "motor-start", {
        "scenario_id": "card 05", "locked_rotor_current_a": "600", "transformer_secondary_rated_current_a": "250",
        "transformer_impedance_percent": "5", "locked_rotor_source_ref": "practice", "transformer_source_ref": "practice"})
    assert outcome["ok"] and outcome["answer"]["estimated_drop_percent"] == "12"


def test_refusals_come_back_as_what_the_calculator_needs():
    misspelled = _run("engine", "conduit-fill", {"conduit_type": "EMT", "trade_sise": "2",
                                                 "conductors": [{"size": "12", "count": 3, "insulation": "THHN"}]})
    assert not misspelled["ok"] and misspelled["needs"]
    missing = _run("toolkit", "motor-start", {"scenario_id": "x"})
    assert not missing["ok"] and any("locked_rotor_current_a" in need for need in missing["needs"])
    unknown = _run("engine", "no-such-tool", {})
    assert not unknown["ok"]


def test_compiled_code_cache_helpers(tmp_path):
    bridge = _bridge()
    package = tmp_path / "demo"
    (package / "__pycache__").mkdir(parents=True)
    (package / "mod.py").write_text("x = 1\n", encoding="utf-8")
    (package / "__pycache__" / "mod.cpython-314.pyc").write_bytes(b"compiled")
    bridge.settle_sources(str(tmp_path))
    assert int((package / "mod.py").stat().st_mtime) == bridge.SOURCE_TIME
    assert bridge.bytecode_count(str(tmp_path)) == 1
    with zipfile.ZipFile(io.BytesIO(bridge.bytecode_zip(str(tmp_path)))) as archive:
        assert archive.namelist() == ["demo/__pycache__/mod.cpython-314.pyc"]


# The page's own display helpers in site.js, run under Node so the test reads exactly what the page shows.
_SITE_JS = """
const fs = require("fs"), vm = require("vm");
globalThis.window = globalThis;
vm.runInThisContext(fs.readFileSync(process.argv[1], "utf8"));
const S = window.Spellbook;
const text = (html) => html.replace(/<[^>]+>/g, "").replace(/&lt;/g, "<").replace(/&gt;/g, ">")
  .replace(/&quot;/g, '"').replace(/&amp;/g, "&");
function shown(block) {
  if (block.type === "list") return block.items.map((i) => text(S.inlineMd(i.text)) + "\\n" + (i.children ? shown(i.children) : "")).join("\\n");
  if (block.type === "table") return [block.head, ...block.rows].map((r) => r.map((c) => text(S.inlineMd(c))).join(" | ")).join("\\n");
  if (block.type === "code") return block.text;
  return block.text === undefined ? "" : text(S.inlineMd(block.text));
}
const input = JSON.parse(fs.readFileSync(0, "utf8"));
const out = {};
for (const [key, job] of Object.entries(input)) {
  if (job.op === "tidy") out[key] = S.tidy(job.text);
  else if (job.op === "parse") out[key] = S.parseMarkdown(job.text);
  else if (job.op === "inline") out[key] = S.inlineMd(job.text);
  else if (job.op === "page") out[key] = S.parseMarkdown(job.text).map(shown).join("\\n");
  else if (job.op === "list") out[key] = S.listValues(job.text, job.numbers);
  else if (job.op === "plain") out[key] = S.plain(job.text, job.known ? new Set(job.known) : undefined);
  else if (job.op === "named") out[key] = S.namedInputs(job.text);
  else if (job.op === "names") out[key] = [...S.inputNames(job.value, new Set())];
  else if (job.op === "fresh") out[key] = S.freshIds(job.item, job.rows);
  else if (job.op === "label") out[key] = S.label(job.text);
}
process.stdout.write(JSON.stringify(out));
"""


def _site_js(jobs):
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is not installed here; the page's display helpers are checked where it is.")
    done = subprocess.run([node, "-e", _SITE_JS, str(SITE / "site.js")], input=json.dumps(jobs),
                          capture_output=True, text=True, encoding="utf-8", check=True, timeout=120)
    return json.loads(done.stdout)


def test_input_names_write_code_sections_the_way_the_code_book_does():
    expected = {
        "ordinary_43024_same_voltage_balanced_group_confirmed": "Ordinary 430.24 same voltage balanced group confirmed",
        "complete_group_currents_and_4306_or_430122d_basis_confirmed":
            "Complete group currents and 430.6 or 430.122(D) basis confirmed",
        "neutral_reduction_22061b2_a": "Neutral reduction 220.61(B)(2) (A)",
        "service_terminal_basis_11014c_confirmed": "Service terminal basis 110.14(C) confirmed",
        "ordinary_table_220_47_path_selected": "Ordinary table 220.47 path selected",
        "selected_2023_service_minimum_confirmed": "Selected 2023 service minimum confirmed",
    }
    got = _site_js({key: {"op": "label", "text": key} for key in expected})
    assert got == expected
    # No input any card's form shows reads as a run of section digits, such as 43024 for 430.24.
    keys = set()

    def walk(value):
        if isinstance(value, dict):
            keys.update(value)
            for item in value.values():
                walk(item)
        elif isinstance(value, list):
            for item in value:
                walk(item)

    manifest = _manifest()
    for card in _cards():
        walk(manifest["inputs"].get(card["number"], manifest["tools"][card["tool"]]["example"]))
    labels = _site_js({key: {"op": "label", "text": key} for key in keys})
    glued = {key: text for key, text in labels.items() if re.search(r"\b(?!20\d\d\b)\d{4,}[a-z]?\d?\b", text)}
    assert not glued, glued


def test_page_rounds_long_decimals_for_display_only():
    cases = {
        "22516.660498395405": "22516.66",
        "Demand: 82516.660498395405 VA.": "Demand: 82516.66 VA.",
        "63.046649395507 kVA": "63.0466 kVA",
        "165.192307692308 A": "165.192 A",
        "-2.123456789": "-2.12346",
        "0.000123456789": "0.000123457",
        "175.00000000001 A": "175 A",
        "0.0000000000000000000001234567": "0.000000000000000000000123457",
        # Left as written: short decimals, whole numbers, sizes, hashes, versions, codes.
        "11.000000%": "11.000000%",
        "0.000937 ohm": "0.000937 ohm",
        "175 A, 1-13/16 in, 3/0 copper": "175 A, 1-13/16 in, 3/0 copper",
        "SHA-256: 03e31a58187c89b3cb5b6c74c8f15970b569dff9": "SHA-256: 03e31a58187c89b3cb5b6c74c8f15970b569dff9",
        "v1.12345678 and 1.2.34567890": "v1.12345678 and 1.2.34567890",
        "430.122(D)": "430.122(D)",
        "1.23456789e-5 and 1.2345678E+10": "1.23456789e-5 and 1.2345678E+10",
    }
    got = _site_js({raw: {"op": "tidy", "text": raw} for raw in cases})
    assert got == cases


def test_page_reads_markdown_tables_lists_and_code():
    lines = [
        "## Heading", "", "First line", "joins the second.", "",
        "| Quantity | Before | After |", "| --- | ---: | :---: |", "| Load | 50000 VA | 62000 VA |", "| Short |", "",
        "- One", "  - One a", "    - One a i", "- Two", "1. First", "",
        "```json", "{\"a\": 1}", "```",
    ]
    sample = "\n".join(lines)
    blocks = _site_js({"md": {"op": "parse", "text": sample}})["md"]
    assert [b["type"] for b in blocks] == ["heading", "paragraph", "table", "list", "list", "code"]
    assert blocks[0] == {"type": "heading", "level": 2, "text": "Heading"}
    assert blocks[1]["text"] == "First line joins the second."
    assert blocks[2]["head"] == ["Quantity", "Before", "After"] and blocks[2]["align"] == ["", "right", "center"]
    assert blocks[2]["rows"] == [["Load", "50000 VA", "62000 VA"], ["Short", "", ""]]
    one = blocks[3]["items"][0]
    assert one["text"] == "One" and one["children"]["items"][0]["text"] == "One a"
    assert one["children"]["items"][0]["children"]["items"][0]["text"] == "One a i"
    assert blocks[3]["items"][1]["text"] == "Two" and blocks[4]["ordered"]
    assert blocks[5] == {"type": "code", "lang": "json", "text": '{"a": 1}'}


def test_page_inline_markdown_is_escaped():
    got = _site_js({
        "unsafe": {"op": "inline", "text": "<script>x</script> **bold** `a **b**` \\-x [doc](https://e.com/a?b=1&c=2) [no](javascript:x)"},
        "number": {"op": "inline", "text": "**63.046649395507 kVA**"},
    })
    assert got["unsafe"] == ('&lt;script&gt;x&lt;/script&gt; <strong>bold</strong> <code>a **b**</code> -x '
                             '<a href="https://e.com/a?b=1&amp;c=2" rel="noopener">doc</a> [no](javascript:x)')
    assert got["number"] == '<strong><span class="rounded" title="Full value: 63.046649395507">63.0466</span> kVA</strong>'


def test_every_card_page_still_shows_the_numbers_on_its_picture():
    """What the page displays, after shortening long decimals, still carries every number on the card."""
    jobs, results = {}, {}
    for card in _cards():
        outcome = _card_run(card)
        results[card["number"]] = outcome
        number = card["number"]
        jobs[f"{number}|answer"] = {"op": "tidy", "text": json.dumps(outcome["answer"], ensure_ascii=False)}
        jobs[f"{number}|rest"] = {"op": "tidy", "text": json.dumps(
            [outcome["checks"], outcome["steps"], outcome["warnings"]], ensure_ascii=False)}
        markdown_page = outcome["kind"] == "toolkit"
        jobs[f"{number}|work"] = {"op": "page" if markdown_page else "tidy", "text": outcome["worksheet"]}
    got = _site_js(jobs)
    for card in _cards():
        number = card["number"]
        page = got[f"{number}|answer"] + got[f"{number}|rest"] + got[f"{number}|work"]
        missing = [text for text in card["check"] if text not in page]
        assert not missing, f"card {number}: the page does not show {missing}"
        if results[number]["kind"] == "toolkit":
            work = got[f"{number}|work"]
            assert "| ---" not in work and "```" not in work.replace(results[number]["worksheet"], ""), number
            assert not re.search(r"\d+\.\d{7,}", work.split("{")[0]), f"card {number}: an unrounded decimal shows"


def test_page_markdown_edge_cases():
    got = _site_js({
        "start": {"op": "parse", "text": "3. Third\n4. Fourth"},
        "loose": {"op": "parse", "text": "1. a\n\n2. b\n\n- c"},
        "split": {"op": "parse", "text": "1. step\n```\ncode\n```\n2. step"},
        "fence": {"op": "parse", "text": "```json title\n{\"a\": 1}\n```\nafter"},
        "setext": {"op": "parse", "text": "Title\n---\nText\n***"},
        "link_number": {"op": "inline", "text": "[doc](https://e.com/1.123456789/`x`) 1.123456789"},
        "marker": {"op": "inline", "text": "a \u0000c0\u0000 b"},
    })
    start = got["start"][0]
    assert start["ordered"] and start["start"] == 3 and [i["text"] for i in start["items"]] == ["Third", "Fourth"]
    loose = got["loose"]
    assert [b["type"] for b in loose] == ["list", "list"] and [i["text"] for i in loose[0]["items"]] == ["a", "b"]
    assert got["split"][2]["start"] == 2
    assert got["fence"] == [{"type": "code", "lang": "json", "text": '{"a": 1}'}, {"type": "paragraph", "text": "after"}]
    assert got["setext"] == [{"type": "heading", "level": 2, "text": "Title"}, {"type": "paragraph", "text": "Text"},
                             {"type": "rule"}]
    assert got["link_number"] == ('<a href="https://e.com/1.123456789/x" rel="noopener">doc</a> '
                                  '<span class="rounded" title="Full value: 1.123456789">1.12346</span>')
    assert got["marker"] == "a c0 b"


def test_page_list_boxes_keep_each_entry_whole():
    got = _site_js({
        "words": {"op": "list", "text": "Fictional geometry only; no table value, asserted\n  second note \n\n", "numbers": False},
        "numbers": {"op": "list", "text": "430, 445;460  0 -1.5 x", "numbers": True},
        "empty": {"op": "list", "text": "  ", "numbers": True},
    })
    assert got["words"] == ["Fictional geometry only; no table value, asserted", "second note"]
    assert got["numbers"] == [430, 445, 460, 0, -1.5, "x"]
    assert got["empty"] == []


def test_page_says_refusals_in_plain_words():
    """Messages written for an agent or by the toolkit's input checker read plainly on the page."""
    known = ["hp", "motor_type", "power_factor", "phase_harmonic_bound_a", "ambient_c", "loads", "apparent_va"]
    cases = {
        "Input 'hp' is negative (-5). Read it back and ask for the real value.":
            "“HP” is negative (-5). Check it and give the real value.",
        "1,000,000 hp is not a row of the motor table at 208 V. Ask the user to read the horsepower off the nameplate.":
            "1,000,000 hp is not a row of the motor table at 208 V. Read the horsepower off the nameplate.",
        "Input 'motor_type' is 'abc'. Give squirrel cage or wound rotor. Ask the user; it is on the nameplate.":
            "“Motor type” is 'abc'. Give squirrel cage or wound rotor. It is on the nameplate.",
        "Input 'phase_harmonic_bound_a.A' is negative (-5). Read it back and ask for the real value.":
            "“Phase harmonic bound (A) › A” is negative (-5). Check it and give the real value.",
        "Supply power_factor as a nonnegative number.": "Supply “Power factor” as a nonnegative number.",
        "Missing input: ambient_c or ambient_f. Ask the user how hot it gets.":
            "Missing input: “Ambient (°C)” or “Ambient (°F)”. Check how hot it gets.",
        "Read it back: is it in VA or W? Ask.": "Check it: is it in VA or W?",
        "Read it back off the maker's sheet.": "Read it off the maker's sheet.",
        "Read it back and check the trade size.": "Check it and check the trade size.",
        "Ask the user, and give it as raceways.": "Give it as raceways.",
        "Ask the user, or leave it off.": "Check it, or leave it off.",
        "If none, ask the user for that bend's angle.": "If none, give that bend's angle.",
        "Missing input: new_trade_size. Ask the new pipe's trade size. Do not guess: the spacing goes with it.":
            "Missing input: “New trade size”. Give the new pipe's trade size. The spacing goes with it.",
        "Input 'loads[1].apparent_va' is negative (-5). Read it back and ask for the real value.":
            "“Load 2 › Apparent (VA)” is negative (-5). Check it and give the real value.",
        "Input 'output_kw' is not a number I can read: 'abc'. This input is in kw. Give the number in that unit.":
            "“Output (kW)” is not a number I can read: 'abc'. This input is in kW. Give the number in that unit.",
        "Power factor is a decimal, like 0.85. If the user said 85, ask whether they meant 0.85.":
            "Power factor is a decimal, like 0.85. If you said 85, check whether you meant 0.85.",
        "They have to be two lists the same length.": "They have to be two lists the same length.",
        # The toolkit's input checker (pydantic) words.
        "load.voltage_v: Field required": "Missing input: “Load › Voltage (V)”.",
        "candidates.0.ratings_kva.0: String should match pattern '^(?:0|[1-9][0-9]{0,11})(?:\\.[0-9]{1,12})?$'":
            "Candidate 1 › Ratings (kVA) 1: Write a plain number, such as 175 or 0.25, with no units, commas, minus sign "
            "or exponent.",
        "conductor_groups.0.ordinary_insulated_count: Input should be a valid integer, unable to parse string as an integer":
            "Conductor group 1 › Ordinary insulated count: Write a whole number.",
        "source_refs: List should have at least 1 item after validation, not 0": "Source refs: Give at least one.",
        "Value error, reserve and candidates belong to size_from_load mode":
            "Reserve and candidates belong to size from load mode.",
    }
    got = _site_js({raw: {"op": "plain", "text": raw, "known": known} for raw in cases})
    assert got == cases


def test_page_adds_a_box_only_for_a_top_level_input():
    got = _site_js({
        # Inside a row (load.voltage_v, candidates.0.ratings_kva): not a box to add at the top of the form.
        "row": {"op": "named", "text": "load.voltage_v: Field required"},
        "list": {"op": "named", "text": "candidates.0.ratings_kva: List should have at least 1 item"},
        "top": {"op": "named", "text": "Missing input: height_above_roof_in. The run is on a roof."},
        "names": {"op": "names", "value": {"hp": 10, "loads": [{"apparent_va": 1, "fault": {"sccr_a": 2}}]}},
    })
    assert got["row"] == [] and got["list"] == []
    assert got["top"] == ["height_above_roof_in"]
    assert sorted(got["names"]) == ["apparent_va", "fault", "hp", "loads", "sccr_a"]


def test_a_field_with_one_fixed_word_is_a_menu():
    # conduit-fill-2023 takes reference_edition "2023" only (a one-value Literal, "const" in its schema).
    assert build_site.tool_entry("conduit-fill-2023")["fields"]["reference_edition"]["choices"] == ["2023"]


def test_an_added_row_gets_its_own_id():
    # Card 02's "Add another" copied row 1 with its group ID, and the run was refused "Group IDs must be unique".
    # Card 02 now runs conduit-fill; the study tool with group IDs keeps the check, on its own example file.
    inputs = json.loads((ROOT / "examples/calculations/conduit-fill-mixed-study.json").read_text(encoding="utf-8"))
    groups = inputs["conductor_groups"]
    first = groups[0]
    got = _site_js({
        "second": {"op": "fresh", "item": first, "rows": groups},
        "third": {"op": "fresh", "item": first, "rows": [*groups, dict(first, group_id=f"{first['group_id']}-2")]},
        "kept": {"op": "fresh", "item": {"id": "A", "tag_id": "", "name": "x"}, "rows": [{"id": "B"}]},
        "plain": {"op": "fresh", "item": {"id": "A", "loads_id": "L", "count": 2}, "rows": [{"id": "A", "loads_id": "L"}]},
    })
    assert got["second"] == dict(first, group_id=f"{first['group_id']}-2")
    assert got["third"]["group_id"] == f"{first['group_id']}-3"
    assert got["kept"] == {"id": "A", "tag_id": "", "name": "x"}
    assert got["plain"] == {"id": "A-2", "loads_id": "L-2", "count": 2}
    # The form with the added row runs instead of being refused for a repeated ID.
    groups.append(got["second"])
    outcome = _run(build_site.tool_entry("conduit-fill-2023")["kind"], "conduit-fill-2023", inputs)
    assert outcome["ok"], outcome


# ---------- live pictures (scenes) ----------
# Each scene in docs/site/scenes/ runs under Node against a tiny stand-in for the browser's SVG elements,
# fed real calculator results: the card's first result and runs with each knob at both ends and the middle.
# The check is that it draws without error in both layouts, that every knob and the sweep point at real
# inputs, and that every number with a unit on the picture is one the calculator or the inputs gave.

_SCENE_JS = r"""
const fs = require("fs"), path = require("path"), url = require("url");
class El {
  constructor(tag) { this.tagName = tag; this.attrs = new Map(); this.kids = []; this.parentNode = null;
    this.dataset = {}; this.style = { setProperty() {} }; this.text = ""; }
  setAttribute(k, v) { this.attrs.set(k, String(v)); }
  getAttribute(k) { return this.attrs.has(k) ? this.attrs.get(k) : null; }
  removeAttribute(k) { this.attrs.delete(k); }
  append(...nodes) { for (const n of nodes) { const c = typeof n === "string" ? doc.createTextNode(n) : n;
    c.remove(); c.parentNode = this; this.kids.push(c); } }
  prepend(...nodes) { [...nodes].reverse().forEach((n) => { n.remove(); n.parentNode = this; this.kids.unshift(n); }); }
  appendChild(n) { this.append(n); return n; }
  remove() { if (this.parentNode) { const a = this.parentNode.kids; a.splice(a.indexOf(this), 1); this.parentNode = null; } }
  get firstChild() { return this.kids[0] || null; }
  get children() { return this.kids.filter((k) => k.tagName !== "#text"); }
  get isConnected() { return false; }
  get textContent() { return this.tagName === "#text" ? this.text : this.kids.map((k) => k.textContent).join(""); }
  set textContent(v) { this.kids = []; if (this.tagName === "#text") this.text = String(v);
    else if (String(v) !== "") this.append(doc.createTextNode(String(v))); }
  all() { return [this, ...this.children.flatMap((k) => k.all())]; }
  querySelectorAll(sel) { return sel === "text[data-max]" ? this.all().filter((n) => n.tagName === "text" && "max" in n.dataset) : []; }
}
const doc = { createElementNS: (ns, tag) => new El(tag), createElement: (tag) => new El(tag),
  createTextNode: (t) => { const n = new El("#text"); n.text = String(t); return n; } };
globalThis.document = doc;
const at = (obj, p) => p.split(".").reduce((o, k) => (o == null ? undefined : o[/^\d+$/.test(k) ? Number(k) : k]), obj);
// Hidden words (visibility, display, opacity or the hidden attribute, on the word or a group it is in) are
// not on the picture, so they are not read for numbers.
const shown = (n) => { for (let e = n; e; e = e.parentNode) {
  const a = (k) => e.getAttribute(k);
  if (a("hidden") !== null || a("visibility") === "hidden" || a("display") === "none" || a("opacity") === "0") return false; }
  return true; };
(async () => {
  const job = JSON.parse(fs.readFileSync(0, "utf8"));
  const kit = await import(url.pathToFileURL(path.resolve("docs/site/kit/stage.js")).href);
  const out = {};
  // A knob at both ends and the middle, set the way the page sets it: the kit's own setter keeps a field's
  // type (text stays text), and a get/set pair is the scene's own.
  const knobValues = (k) => {
    if (k.options) { const o = k.options.map(kit.optionOf).map((x) => x.value); return [o[0], o[Math.floor(o.length / 2)], o[o.length - 1]]; }
    return [k.min, Math.round(((k.min + k.max) / 2) * 1e6) / 1e6, k.max];
  };
  for (const [file, start] of Object.entries(job.prepare || {})) {
    const scene = (await import(url.pathToFileURL(path.resolve(file)).href)).default;
    out[file] = { prepared: scene.knobs.flatMap((k) => knobValues(k).map((v) => {
      const inputs = JSON.parse(JSON.stringify(start));
      return (typeof k.path === "object" ? k.path.set(inputs, v) : kit.setInput(inputs, k.path, v)) || inputs;
    })) };
  }
  for (const [file, cases] of Object.entries(job.scenes || {})) {
    const scene = (await import(url.pathToFileURL(path.resolve(file)).href)).default;
    const spec = { tool: scene.tool, knobs: scene.knobs.map((k) => ({ path: typeof k.path === "object" ? null : k.path, label: k.label })),
      sweep: scene.sweep ? { path: typeof scene.sweep.path === "object" ? null : scene.sweep.path, min: scene.sweep.min, max: scene.sweep.max } : null };
    if (!cases) { out[file] = { spec }; continue; }
    const missing = [];
    for (const k of [...scene.knobs, ...(scene.sweep ? [scene.sweep] : [])]) {
      if (typeof k.path !== "object") { if (at(cases[0].inputs, k.path) === undefined) missing.push(k.path); continue; }
      try { if (k.path.get(cases[0].inputs) === undefined) missing.push(k.label); } catch { missing.push(k.label); }
    }
    const pictures = [];
    // Wide, tall, and the home page's thumbnail (wide, drawn with thumb: true).
    for (const [layout, thumb] of [["wide", false], ["tall", false], ["wide", true]]) {
      const [w, h] = layout === "tall" && scene.tall ? scene.tall : scene.size;
      const root = new El("g");
      const update = scene.build({ svg: new El("svg"), root, layout, w, h, thumb });
      let previous = null;
      for (const c of cases) {
        const frame = { inputs: c.inputs, result: c.result, previous, thumb, moving: false, layout, sweep: null };
        update(frame);
        const head = scene.headline(frame);
        const words = [root.all().filter((n) => n.tagName === "text" && shown(n)).map((n) => n.textContent).join("\n"),
          scene.caption ? scene.caption(frame) : "", head.value + " " + (head.unit || ""), head.says, scene.describe(frame)].join("\n");
        if (scene.sweep) {
          for (const f of ["y", "limit", "state", "band"]) if (scene.sweep[f]) {
            const v = scene.sweep[f](frame);
            if ((f === "y" || f === "limit") && !Number.isFinite(v)) throw new Error(`sweep.${f} gave ${v}`);
            if (f === "band" && !(typeof v === "string" && v.trim())) throw new Error(`sweep.band gave ${v}`);
          }
        }
        const figure = root.all().find((n) => n.tagName === "text" && /\btb-fig\b/.test(n.getAttribute("class") || ""));
        pictures.push({ layout: thumb ? "thumbnail" : layout, words, state: head.state, shown: kit.headlineState(head, c.result).state,
          figure: figure ? figure.textContent : null });
        previous = frame;
      }
    }
    out[file] = { spec, missing, pictures };
  }
  process.stdout.write(JSON.stringify(out));
})().catch((e) => { process.stderr.write(String(e && e.stack || e)); process.exit(1); });
"""

_SCENES = sorted((SITE / "scenes").glob("*.js"))


def _scene_js(scenes, top=False):
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is not installed here; the live pictures are checked where it is.")
    done = subprocess.run([node, "-e", _SCENE_JS], input=json.dumps(scenes if top else {"scenes": scenes}), cwd=str(ROOT),
                          capture_output=True, text=True, encoding="utf-8", timeout=120, check=False)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def _norm(number):
    """16,726 is 16726 and 3.1500 is 3.15: the same figure however it is written."""
    plain = number.replace(",", "")
    return plain.rstrip("0").rstrip(".") if "." in plain else plain


def _numbers(text):
    return {_norm(n) for n in re.findall(r"\d[\d,]*(?:\.\d+)?", text)}


def _raw_numbers(text):
    """Every figure in the text. A checksum is not a figure: 46e171752 inside one would read as a huge number."""
    text = re.sub(r"\b[0-9a-f]{32,}\b", " ", text)
    return {n for n in re.findall(r"\d+(?:\.\d+)?(?:[eE][-+]?\d+)?", text)}


def _rounds_to(shown, raw):
    """True when `shown` is one of the `raw` figures rounded to the places shown (160.192307692308 as
    160.19 or 160), half up or half to even. Nothing looser: 160.2 is not 160.19 shown at one place."""
    plain = shown.replace(",", "")
    places = len(plain.split(".")[1]) if "." in plain else 0
    target, quantum = decimal.Decimal(plain), decimal.Decimal(1).scaleb(-places)
    for figure in raw:
        value = decimal.Decimal(figure)
        if abs(value - target) > quantum:
            continue
        if any(value.quantize(quantum, rounding=mode) == target for mode in (decimal.ROUND_HALF_UP, decimal.ROUND_HALF_EVEN)):
            return True
    return False


def test_first_results_are_what_the_calculator_gives():
    manifest = _manifest()
    for card in _cards():
        if not card.get("tool") or card["tool"] not in manifest.get("first", {}):
            continue
        saved = json.loads((SITE / "py" / "first" / f"{card['tool']}.json").read_text(encoding="utf-8"))
        tool = manifest["tools"][card["tool"]]
        assert saved["inputs"] == manifest["inputs"].get(card["number"], tool["example"])
        assert saved["result"] == _card_run(card), f"py/first/{card['tool']}.json is stale; rebuild with: {build_site.REBUILD}"


def test_motor_currents_in_scenes_are_the_packs_table_values():
    """A knob that offers motors by horsepower uses Table 430.250 as the calculator pack keys it."""
    from ohmni_calc import tables

    table = tables.TABLES["motor_flc_3ph"]
    column = table["columns"].index("460V")
    source = (SITE / "scenes" / "commercial-addition.js").read_text(encoding="utf-8")
    pairs = re.findall(r'\["([\d.]+)", "([\d.]+)"\]', source[source.index("const HP_460V"):source.index("const byHp")])
    assert len(pairs) >= 5
    for hp, amps in pairs:
        assert float(amps) == table["values"][hp][column], f"{hp} hp at 460 V is {table['values'][hp][column]} A, not {amps} A"


def test_scenes_do_no_electrical_math():
    for file in [*_SCENES, *sorted((SITE / "kit").glob("*.js")), *sorted((SITE / "guides").glob("*.js"))]:
        source = file.read_text(encoding="utf-8")
        for pattern in (r"1\.73\d*", r"Math\.sqrt\(\s*3\s*\)", r"\*\*\s*0?\.5", r"√3", r"Math\.SQRT"):
            assert not re.search(pattern, source), f"{file.name} works out a number ({pattern}); read it from the result"


def test_every_scene_draws_real_results_in_both_layouts():
    if not _SCENES:
        pytest.skip("No live pictures yet.")
    files = [str(f.relative_to(ROOT)) for f in _SCENES]
    specs = _scene_js({f: None for f in files})
    manifest = _manifest()
    by_tool = {c["tool"]: c for c in _cards() if c.get("tool")}
    jobs, seen = {}, {}
    for file in files:
        spec = specs[file]["spec"]
        card = by_tool[spec["tool"]]
        tool = manifest["tools"][spec["tool"]]
        start = copy.deepcopy(manifest["inputs"].get(card["number"], tool["example"]))
        first = json.loads((SITE / "py" / "first" / f"{spec['tool']}.json").read_text(encoding="utf-8"))
        assert first["inputs"] == start
        cases = [{"inputs": start, "result": first["result"]}]
        for inputs in _scene_js({"prepare": {file: start}}, top=True)[file]["prepared"]:
            result = _run(tool["kind"], spec["tool"], inputs)
            if result.get("ok"):
                cases.append({"inputs": inputs, "result": result})
        jobs[file] = cases
        seen[file] = len(cases)
    drawn = _scene_js(jobs)
    for file in files:
        report = drawn[file]
        assert not report["missing"], f"{file}: knobs or sweep point at inputs the card does not have: {report['missing']}"
        assert len(report["pictures"]) == 3 * seen[file]  # wide, tall and the thumbnail
        for n, picture in enumerate(report["pictures"]):
            case = jobs[file][n % seen[file]]
            given = json.dumps(case["result"], ensure_ascii=False) + json.dumps(case["inputs"])
            known, raw = _numbers(given), _raw_numbers(given)
            words = re.sub(r"\d+Y/\d+ V", "", picture["words"])  # system names such as 208Y/120 V are fixed words
            shown = re.findall(r"\d[\d,]*(?:\.\d+)?(?= ?(?:A|kVA|V|ft|hp|%))", words)
            invented = sorted({s for s in shown if _norm(s) not in known and not _rounds_to(s, raw)})
            assert not invented, f"{file} ({picture['layout']}) shows numbers the calculator did not give: {invented}"
            assert picture["state"] in {"pass", "marginal", "hold", "fail", "none", "sized"}


def test_solar_string_days_say_which_limit_each_verdict_is_against():
    """Solar 1 at 30 modules fails cold and passes hot: each day's title names its own limit, and the card still fails."""
    file = "docs/site/scenes/pv-string-voltage.js"
    manifest = _manifest()
    tool = manifest["tools"]["pv-string-voltage"]
    inputs = copy.deepcopy(manifest["inputs"].get("Solar 1", tool["example"]))
    inputs["modules_in_series"] = 30
    result = _run(tool["kind"], "pv-string-voltage", inputs)
    assert result["ok"]
    assert "fail" in {c["state"] for c in result["checks"]}
    under = _numbers(re.match(r"\s*[\d,.]+", str(result["answer"]["has to stay under"])).group(0))
    cold, hot, low = (_norm(str(abs(v))) for v in (inputs["coldest"]["ambient_c"], inputs["hottest"]["ambient_c"], inputs["mppt_min_volts"]))
    drawn = _scene_js({file: [{"inputs": inputs, "result": result}]})[file]["pictures"]
    for picture in [p for p in drawn if p["layout"] in ("wide", "tall")]:
        assert picture["state"] == "fail", picture["layout"]
        lines = picture["words"].splitlines()
        cold_line = next((line for line in lines if line.startswith("Coldest")), "")
        hot_line = next((line for line in lines if line.startswith("Hottest")), "")
        assert cold in _numbers(cold_line) and under <= _numbers(cold_line) and "max" in cold_line, (picture["layout"], cold_line)
        assert hot in _numbers(hot_line) and low in _numbers(hot_line) and "min" in hot_line, (picture["layout"], hot_line)
        assert not under & _numbers(hot_line) - {hot, low}, (picture["layout"], hot_line)


def test_wire_derating_asks_its_open_question_in_plain_words_on_lines_that_fit():
    """Card 08 with a question still open: the note under the verdict asks it, without the tool's code sections or
    input names, on lines short enough to read at full size. It was one line squeezed to under half its width."""
    file = "docs/site/scenes/wire-derating.js"
    manifest = _manifest()
    tool = manifest["tools"]["wire-derating"]
    start = manifest["inputs"].get("08", tool["example"])
    asked = {
        "Is this a multi-outlet receptacle circuit for cord-and-plug loads?": {"ambient_c": 50},
        "Is any foot of the run in a damp location": {"ambient_c": 50, "insulation": "THHW"},
        "Read the temperature marked on the lugs at both ends": {
            "terminals_marked_75c": "", "ambient_c": 10, "ccc": 1, "device_amps": 90, "noncontinuous_amps": 250},
    }
    cases = []
    for change in asked.values():
        inputs = {**copy.deepcopy(start), **change}
        result = _run(tool["kind"], "wire-derating", inputs)
        assert result["ok"] and "marginal" in {c["state"] for c in result["checks"]}, change
        cases.append({"inputs": inputs, "result": result})
    pictures = _scene_js({file: cases})[file]["pictures"]
    for n, picture in enumerate(pictures):
        if picture["layout"] == "thumbnail":
            continue
        question = list(asked)[n % len(cases)]
        lines = picture["words"].splitlines()
        drawn = lines[:next(k for k, line in enumerate(lines) if "wires are drawn in ink" in line)]  # the caption starts here
        assert question in " ".join(line.strip() for line in drawn), (picture["layout"], question)
        assert not re.search(r"believed to match|\b[a-z]+_[a-z_]+", picture["words"]), picture["layout"]
        most = 115 if picture["layout"] == "wide" else 55
        note = [line for line in drawn[drawn.index("FAIL") + 1:] if line]
        assert max(map(len, note)) <= most, (picture["layout"], note)


def test_words_that_had_no_room_are_moved_or_wrapped_not_squeezed():
    """Far ends of the knobs where a label used to be squashed to fit, some to a smear: each now has words that
    fit its place, or a second line. The page's own label check measures them; this holds the words."""
    manifest = _manifest()
    cases = [
        ("Solar 3", {"main_ocpd_amps": 60}, "tall", ["main 60 A"], []),
        ("Solar 3", {"main_ocpd_amps": 60}, "wide", ["main 60 A"], []),
        ("05", {"transformer_secondary_rated_current_a": "18"}, "tall", ["has broken down:"], ["The quick figure has broken down:"]),
        ("08", {"terminals_marked_75c": "no"}, "tall", ["not marked"], ["not marked 75 C"]),
        ("10", {"power_factor": 0.5}, "wide", ["1,267.7 A, no allowance", "nobody measured it, dashed"],
         ["1,267.7 A without the allowance nobody measured"]),
    ]
    tools = {card["number"]: card["tool"] for card in _cards()}
    scenes = {}
    for number, change, *_ in cases:
        tool = manifest["tools"][tools[number]]
        inputs = {**copy.deepcopy(manifest["inputs"].get(number, tool["example"])), **change}
        assert set(change) <= set(tool["example"]) | set(inputs), number
        result = _run(tool["kind"], tools[number], inputs)
        assert result["ok"], (number, result)
        scenes[f"docs/site/scenes/{tools[number]}.js"] = [{"inputs": inputs, "result": result}]
    drawn = _scene_js(scenes)
    for number, change, layout, says, never in cases:
        lines = {line.strip() for picture in drawn[f"docs/site/scenes/{tools[number]}.js"]["pictures"]
                 if picture["layout"] == layout for line in picture["words"].splitlines()}
        assert set(says) <= lines, (number, layout, sorted(lines))
        assert not set(never) & lines, (number, layout)


_GUIDE_JS = """
import { pathToFileURL } from "node:url";
const guide = (await import(pathToFileURL(process.argv[1]).href)).default;
let text = "";
for await (const chunk of process.stdin) text += chunk;
const out = [];
for (const { what, inputs, result, answers, found } of JSON.parse(text)) {
  if (what === "turn") out.push(guide.turn.set(inputs, guide.turn.get(inputs) + 1));
  else if (what === "fix") out.push(guide.turn.fix(inputs, result));
  else if (what === "words") out.push([guide.guess.say(inputs), guide.turn.say(inputs), guide.turn.over(result), guide.against(result, inputs)].flat());
  else if (what === "questions") out.push(guide.questions.map((q) => [q.id, q.options(answers).map((o) => o.value)]));
  else if (what === "run") { const asked = []; out.push({ inputs: await guide.run(answers, async (x) => { asked.push(x); return found; }), asked }); }
  else if (what === "outcome") out.push(guide.outcome(result, answers, inputs));
  else if (what === "marked") out.push([guide.terms, JSON.stringify([guide.questions.map((q) => q.where), guide.turn, guide.guess])]);
}
process.stdout.write(JSON.stringify(out));
"""


def _guide_js(jobs):
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is not installed here; the walk-through is checked where it is.")
    done = subprocess.run([node, "--input-type=module", "-e", _GUIDE_JS, str(SITE / "guides" / "conduit-fill.js")],
                          input=json.dumps(jobs), capture_output=True, text=True, encoding="utf-8", timeout=60, check=False)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def _fill(inputs):
    result = _run("engine", "conduit-fill", inputs)
    assert result["ok"], result
    return result


def test_the_walk_throughs_practice_job_passes_breaks_and_is_fixed():
    """The guess ("it fits, but only just"), one more wire over the limit, and the bigger pipe that takes it."""
    start = _start(next(c for c in _cards() if c["tool"] == "conduit-fill"))
    result = _fill(start)
    assert result["checks"][0]["state"] == "pass"
    fill, limit = (float(result["answer"][k].rstrip("%")) for k in ("fill", "limit"))
    assert 0 < limit - fill < 2, "the walk-through says the practice job only just fits"
    over = _guide_js([{"what": "turn", "inputs": start}])[0]
    broken = _fill(over)
    assert broken["checks"][0]["state"] == "fail"
    fix, words = _guide_js([{"what": "fix", "inputs": over, "result": broken},
                            {"what": "words", "inputs": over, "result": broken}])
    assert fix["inputs"]["trade_size"] == "2" and fix["inputs"]["conductors"] == over["conductors"]
    assert _fill(fix["inputs"])["checks"][0]["state"] == "pass"
    assert "The limit is 40% for 6 wires, counting the ground." in words


def test_every_choice_in_the_walk_through_is_one_the_calculator_takes():
    base = {"pipe": "EMT", "size": "2", "wire": "3/0", "jacket": "THHN", "count": 4, "ground": "6"}
    pipes = dict(_guide_js([{"what": "questions", "answers": base}])[0])["pipe"]
    sizes = dict(_guide_js([{"what": "questions", "answers": base}])[0])["size"]
    jobs = []
    for pipe in pipes:
        here = {**base, "pipe": pipe}
        for question, options in _guide_js([{"what": "questions", "answers": here}])[0]:
            jobs += [{**here, question: value} for value in options if question != "pipe"]
    assert len(jobs) > 200
    top = [_fill(j["asked"][0]) if j["asked"] else None for j in
           _guide_js([{"what": "run", "answers": a, "found": {"answer": {}}} for a in jobs])]
    runs = _guide_js([{"what": "run", "answers": a, "found": t} for a, t in zip(jobs, top)])
    results = [_fill(r["inputs"]) for r in runs]
    said = _guide_js([{"what": "outcome", "answers": a, "inputs": r["inputs"], "result": x}
                      for a, r, x in zip(jobs, runs, results)])
    for answers, run, result, words in zip(jobs, runs, results, said):
        state, best = result["checks"][0]["state"], result["answer"]["smallest pipe that works"]
        assert "compact" not in run["inputs"]["conductors"][0], "nobody said whether the wire is compact"
        assert len(run["inputs"]["conductors"]) == (1 if answers["ground"] == "none" else 2)
        if answers["size"] == "find":
            assert state == "pass" and best == result["answer"]["pipe"] and words["lead"] == f"Use {best}."
        # Only a job the calculator passes is told it fits; a smaller pipe is named only when the tool names it.
        fits = words["lead"].startswith("Use ") or words["lead"].endswith("takes these wires.")
        assert fits == (state == "pass"), (answers, state, words)
        assert bool(words.get("ask")) == (state == "marginal")
        if words.get("next"):
            assert best.startswith(f"{words['next']['answers']['size']} inch ")
            assert words["next"]["answers"]["size"] in sizes, "the size it offers is one the question lists"


def test_the_walk_through_asks_about_compact_wire_and_never_guesses():
    answers = {"pipe": "EMT", "size": "1-1/2", "wire": "1/0", "jacket": "THHN", "count": 5, "ground": "6"}
    for said, state in ((None, "marginal"), ("no", "fail"), ("yes", "marginal")):
        a = {**answers, **({"said": said} if said else {})}
        inputs = _guide_js([{"what": "run", "answers": a}])[0]["inputs"]
        result = _fill(inputs)
        assert result["checks"][0]["state"] == state
        words = _guide_js([{"what": "outcome", "answers": a, "inputs": inputs, "result": result}])[0]
        assert words["next"]["answers"] == {"size": "2"}
        assert bool(words.get("ask")) == (said is None)
    # Too many wires for any pipe of the kind: no size is offered.
    a = {**answers, "wire": "500", "count": 12, "size": "4", "ground": "500"}
    inputs = _guide_js([{"what": "run", "answers": a}])[0]["inputs"]
    result = _fill(inputs)
    words = _guide_js([{"what": "outcome", "answers": a, "inputs": inputs, "result": result}])[0]
    assert (words["next"] is None) == (result["answer"]["smallest pipe that works"] == "none")


def test_a_walk_through_answer_that_passes_still_says_the_wires_can_jam():
    answers = {"pipe": "EMT", "wire": "8", "jacket": "THHN", "count": 2, "ground": "8"}
    for size, jams in (("1/2", True), ("1", False)):
        a = {**answers, "size": size}
        inputs = _guide_js([{"what": "run", "answers": a}])[0]["inputs"]
        result = _fill(inputs)
        assert result["checks"][0]["state"] == "pass"
        assert any(w.startswith("Jam ratio") for w in result["warnings"]) == jams
        words = _guide_js([{"what": "outcome", "answers": a, "inputs": inputs, "result": result}])[0]
        assert any("wedge" in line for line in words["todo"]) == jams


def test_a_pass_that_reads_over_the_limit_says_why_and_the_compact_question_agrees():
    """Every wire the same size: Chapter 9 Note 7 rounds the count up, so 41.8% passes against 40%. The walk-through
    says so, and never says regular wire is too full when answering "not compact" then passes."""
    same = {"pipe": "EMT", "size": "1-1/4", "wire": "1", "jacket": "THHN", "count": 4, "ground": "none"}
    cases = [(same, "marginal", "it fits"), ({**same, "said": "no"}, "pass", "3.83 fit, so 4 are allowed"),
             ({**same, "size": "1/2", "wire": "1/0", "count": 1, "said": "no"}, "pass", "0.87 fit, so 1 is allowed"),
             ({**same, "pipe": "RMC", "size": "1", "wire": "6", "count": 7}, "pass", "a hair over 40%"),
             ({**same, "size": "1-1/2", "wire": "1/0", "count": 5, "ground": "6"}, "marginal", "it's too full"),
             ({**same, "size": "2"}, "pass", None)]
    for answers, state, says in cases:
        inputs = _guide_js([{"what": "run", "answers": answers}])[0]["inputs"]
        result = _fill(inputs)
        assert result["checks"][0]["state"] == state, answers
        todo = " ".join(_guide_js([{"what": "outcome", "answers": answers, "inputs": inputs, "result": result}])[0]["todo"])
        assert says in todo if says else "over" not in todo, todo


def test_the_full_card_can_hold_every_pipe_and_wire_the_walk_through_offers():
    base = {"pipe": "EMT", "size": "2", "wire": "3/0", "jacket": "THHN", "count": 4, "ground": "6"}
    asked = dict(_guide_js([{"what": "questions", "answers": base}])[0])
    scene = (SITE / "scenes" / "conduit-fill.js").read_text(encoding="utf-8")
    knob = {name: json.loads(re.search(rf"const {name} = (\[[^\]]+\]);", scene)[1]) for name in ("SIZES", "PIPES", "WIRES")}
    assert knob["SIZES"] == asked["size"][1:] and knob["WIRES"] == asked["wire"] and set(knob["PIPES"]) == set(asked["pipe"])


def test_the_walk_throughs_marked_words_all_have_a_meaning():
    start = _start(next(c for c in _cards() if c["tool"] == "conduit-fill"))
    unsure = {"pipe": "EMT", "size": "1-1/2", "wire": "1/0", "jacket": "THHN", "count": 5, "ground": "6"}
    inputs = _guide_js([{"what": "run", "answers": unsure}])[0]["inputs"]
    (terms, text), words, outcome = _guide_js([
        {"what": "marked"}, {"what": "words", "inputs": start, "result": _fill(start)},
        {"what": "outcome", "answers": unsure, "inputs": inputs, "result": _fill(inputs)}])
    marked = set(re.findall(r"\[([A-Za-z]+)\]", text + json.dumps([words, outcome])))
    assert marked == set(terms), "a word with no meaning, or a meaning no one can tap"
    home = (SITE / "index.html").read_text(encoding="utf-8")
    assert "card.html?card=02&amp;walk=1" in home and '"./guides/conduit-fill.js"' in (SITE / "card.html").read_text(encoding="utf-8")


def test_each_thumbnail_shows_the_figure_its_waiting_frame_shows():
    """The home page holds each card's place with its figure (home.js PLACES) until the picture draws; the picture's
    own figure is the same text in the same spot, so the swap only adds the drawing."""
    if not _SCENES:
        pytest.skip("No live pictures yet.")
    files = [str(f.relative_to(ROOT)) for f in _SCENES]
    by_tool = {c["tool"]: c for c in _cards() if c.get("tool")}
    specs = _scene_js({f: None for f in files})
    jobs = {}
    for file in files:
        tool = specs[file]["spec"]["tool"]
        first = json.loads((SITE / "py" / "first" / f"{tool}.json").read_text(encoding="utf-8"))
        jobs[file] = [{"inputs": first["inputs"], "result": first["result"]}]
    drawn = _scene_js(jobs)
    places = _home_js()["places"]
    home = (SITE / "home.js").read_text(encoding="utf-8")
    assert "export const thumbFigure = (fig) => String(fig).replace(/ percent$/, \"%\").replace(/ hours$/, \" h\");" in home
    for file in files:
        number = by_tool[specs[file]["spec"]["tool"]]["number"]
        waiting = re.sub(r" hours$", " h", re.sub(r" percent$", "%", places[number]["fig"]))
        thumb = [p for p in drawn[file]["pictures"] if p["layout"] == "thumbnail"]
        assert thumb and thumb[0]["figure"] == waiting, f"{file}: thumbnail shows {thumb[0]['figure']!r}, its waiting frame {waiting!r}"


def test_the_kit_gives_scene_authors_their_tools():
    """The home page's thumbnail and the in-page label check are part of the kit's contract."""
    instrument = (SITE / "kit" / "instrument.js").read_text(encoding="utf-8")
    stage = (SITE / "kit" / "stage.js").read_text(encoding="utf-8")
    assert "export function thumbnail(scene, first)" in instrument
    assert "api.checkLabels = async" in instrument
    assert "export function overlaps(drawing" in stage
    for helper in ("equipment", "raceway"):
        assert f"export const {helper} = {{" in stage
    for helper in ("gauge", "verdict", "crossSection", "flowBand", "pulse", "tidyZeros"):
        assert f"export function {helper}(" in stage


# ---------- the big answer is never softer than the tool's own checks ----------
# Every scene runs over a seeded spread of settings: each knob across its range, the sweep, pairs of knob
# ends, random mixes and a few numbers only the form changes. The scene's own headline state may not be
# softer than the tool's worst check, and the scene may not throw while it draws, heads or describes. A
# scene softens one named check only by writing it down with a reason (scene.softer; see stage.js).

_SPREAD_JS = _SCENE_JS[: _SCENE_JS.index("const at =")] + r"""
const RANK = { fail: 4, hold: 3, marginal: 2, pass: 1, sized: 0, none: 0 };
let seed = 20261223;
const rnd = () => { seed = (seed * 1103515245 + 12345) % 2147483648; return seed / 2147483648; };
const pickSome = (list, n) => { const a = [...list]; const out = []; while (a.length && out.length < n) out.push(a.splice(Math.floor(rnd() * a.length), 1)[0]); return out; };
(async () => {
  const job = JSON.parse(fs.readFileSync(0, "utf8"));
  const kit = await import(url.pathToFileURL(path.resolve("docs/site/kit/stage.js")).href);
  const clone = (x) => JSON.parse(JSON.stringify(x));
  const lab = (k) => k.short || k.label || String(k.path);
  const put = (inputs, k, v) => (typeof k.path === "object" ? k.path.set(inputs, v) : kit.setInput(inputs, k.path, v)) || inputs;
  const spread = (k, n) => {
    if (k.options) { const o = k.options.map(kit.optionOf).map((x) => x.value); return o.length <= n ? o : Array.from({ length: n }, (_, i) => o[Math.round((i * (o.length - 1)) / (n - 1))]); }
    const st = k.step || (k.max - k.min) / 100;
    return [...new Set(Array.from({ length: n }, (_, i) => Math.round((Math.round(((k.max - k.min) * i) / (n - 1) / st) * st + k.min) * 1e6) / 1e6))];
  };
  const out = {};
  for (const [file, spec] of Object.entries(job.prepare || {})) {
    const scene = (await import(url.pathToFileURL(path.resolve(file)).href)).default;
    const knobs = scene.knobs || [];
    const cases = [];
    const add = (label, f) => { try { cases.push({ label, inputs: f(clone(spec.start)) }); } catch (e) { /* a value the inputs cannot take */ } };
    for (const k of knobs) for (const v of spread(k, 5)) add(`${lab(k)} at ${JSON.stringify(v)}`, (x) => put(x, k, v));
    if (scene.sweep) for (const v of spread(scene.sweep, 5)) add(`sweep ${lab(scene.sweep)} at ${JSON.stringify(v)}`, (x) => put(x, scene.sweep, v));
    const ends = (k) => { const v = spread(k, 5); return [v[0], v[v.length - 1]]; };
    const pairs = [];
    for (let i = 0; i < knobs.length; i++) for (let j = i + 1; j < knobs.length; j++) for (const a of ends(knobs[i])) for (const b of ends(knobs[j])) pairs.push([i, a, j, b]);
    for (const [i, a, j, b] of pickSome(pairs, spec.pairs)) add(`${lab(knobs[i])} at ${JSON.stringify(a)} with ${lab(knobs[j])} at ${JSON.stringify(b)}`, (x) => put(put(x, knobs[i], a), knobs[j], b));
    for (let r = 0; r < spec.random; r++) {
      const picks = knobs.map((k) => { const v = spread(k, 21); return v[Math.floor(rnd() * v.length)]; });
      add("mix " + knobs.map((k, n) => `${lab(k)} ${JSON.stringify(picks[n])}`).join(", "), (x) => knobs.reduce((acc, k, n) => put(acc, k, picks[n]), x));
    }
    out[file] = cases.slice(0, spec.cap);
  }
  for (const [file, cases] of Object.entries(job.judge || {})) {
    const scene = (await import(url.pathToFileURL(path.resolve(file)).href)).default;
    const found = [];
    for (const s of scene.softer || []) {
      if (!s || !s.check || !String(s.reason || "").trim() || !(s.atLeast in RANK)) found.push(`softer entry ${String(s && s.check)} needs a check, an atLeast state and a written reason`);
    }
    for (const layout of ["wide", "tall"]) {
      const [w, h] = layout === "tall" && scene.tall ? scene.tall : scene.size;
      const root = new El("g");
      let update;
      try { update = scene.build({ svg: new El("svg"), root, layout, w, h, thumb: false }); } catch (e) { found.push(`${layout}: build threw ${e.message}`); continue; }
      let previous = null;
      for (const c of cases) {
        const frame = { inputs: c.inputs, result: c.result, previous, thumb: false, moving: false, layout, sweep: null };
        try {
          update(frame);
          const head = scene.headline(frame);
          if (scene.caption) scene.caption(frame);
          scene.describe(frame);
          if (layout === "wide") {
            const floor = kit.toolFloor(c.result, scene);
            const mine = head && head.state;
            if (mine && ["fail", "hold", "marginal"].includes(floor) && RANK[mine] < RANK[floor]) {
              const worstCheck = (c.result.checks || []).find((q) => q.state === floor);
              found.push(`${c.label}: the scene says ${String(mine).toUpperCase()}, the tool's worst check is ${floor.toUpperCase()} (${worstCheck ? worstCheck.name : "?"})`);
            }
          }
        } catch (e) { found.push(`${layout}, ${c.label}: threw ${e.message}`); }
        previous = frame;
      }
    }
    out[file] = found;
  }
  process.stdout.write(JSON.stringify(out));
})().catch((e) => { process.stderr.write(String(e && e.stack || e)); process.exit(1); });
"""

_SPREAD_CAP = 60  # settings per scene drawn and judged, besides the card's own job and the form-only numbers


def _spread_js(job):
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is not installed here; the live pictures are checked where it is.")
    done = subprocess.run([node, "-e", _SPREAD_JS], input=json.dumps(job), cwd=str(ROOT),
                          capture_output=True, text=True, encoding="utf-8", timeout=240, check=False)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def _form_only(start, knob_paths, count=16):
    """Fields no knob moves, changed as a person would type them into the form: numbers halved and raised by
    half, yes and no turned over. A seeded sample, so a failure names the same setting every run."""
    numbers, flips = [], []

    def walk(node, here):
        if isinstance(node, dict):
            for key, value in node.items():
                walk(value, (*here, key))
        elif isinstance(node, list):
            for i, value in enumerate(node):
                walk(value, (*here, i))
        elif ".".join(map(str, here)) in knob_paths:
            return
        elif isinstance(node, bool) or node in ("yes", "no"):
            flips.append(here)
        elif isinstance(node, (int, float)) and node:
            numbers.append(here)

    walk(start, ())
    pick = random.Random(20261223)
    changes = [(leaf, factor) for leaf in pick.sample(numbers, min(len(numbers), count // 2)) for factor in (0.5, 1.5)]
    changes += [(leaf, None) for leaf in flips[:8]]  # yes and no are few and change the most: all of them
    out = []
    for leaf, factor in changes:
        inputs = copy.deepcopy(start)
        here = inputs
        for step in leaf[:-1]:
            here = here[step]
        was = here[leaf[-1]]
        if factor is None:
            here[leaf[-1]] = (not was) if isinstance(was, bool) else {"yes": "no", "no": "yes"}[was]
        else:
            here[leaf[-1]] = round(was * factor) if isinstance(was, int) else was * factor
        out.append({"label": f"form {'.'.join(map(str, leaf))} {'turned over' if factor is None else f'x{factor}'}", "inputs": inputs})
    return out


# Fields only the form changes, set the way a fresh reviewer found the big answer read softer than the
# tool's checks (2026-12-23). "__DEL__" takes the field away, as clearing the box does.
_FORM_SETTINGS = {
    "ess-interconnection": [
        ('not far end', {"sources_at_opposite_end": "no"}),
        ('far end unset (would fit? no)', {"sources_at_opposite_end": "__DEL__"}),
        ('far unset, battery 20A fits 120', {"sources_at_opposite_end": "__DEL__", "sources.1.output_amps": 20, "sources.1.breaker_amps": 25}),
        ('sum of breakers 700 fits', {"sum_of_breakers_amps": 700}),
        ('main over bus 1000/800, sum 700', {"main_amps": 1000, "sum_of_breakers_amps": 700}),
        ('battery breaker too small 70 on 60A', {"sources.1.breaker_amps": 70, "sources.1.output_amps": 60, "sources.0.output_amps": 10}),
        ('pcs 100 on battery', {"pcs_amps": 40, "sources.1.pcs_controlled": "yes", "sources.0.pcs_controlled": "no"}),
        ('supply side', {"connection": "supply side", "service_amps": 800, "service_conductor_ampacity_amps": 900, "supply_side_ocpd_amps": 200, "sources_at_opposite_end": "__DEL__", "center_fed": "__DEL__"}),
        ('exactly at 960: main 800, sources 128 A', {"sources.0.output_amps": 34, "sources.1.output_amps": 60}),
        ('huge breaker marginal', {"sources.0.breaker_amps": 400}),
        ('far no, battery 20', {"sources_at_opposite_end": "no", "sources.1.output_amps": 20, "sources.1.breaker_amps": 25}),
    ],
    "pv-circuit": [
        ('fuse not needed: 2 strings on combiner, max fuse 20', {"strings_on_combiner": 2, "module_max_fuse_amps": 20}),
        ('fuse needed but module max 15', {"strings_on_combiner": 3, "module_max_fuse_amps": 15}),
        ('ocpd 30 on #10', {"ocpd_amps": 30}),
        ('ocpd 15 on #10 (under 125%)', {"ocpd_amps": 15}),
        ('output circuit 3 strings #8', {"circuit": "output", "strings": 3, "size": "8"}),
        ('not on roof', {"rooftop_in_sun": "no"}),
        ('XHHW-2 on roof', {"insulation": "XHHW-2"}),
        ('no size given', {"size": "__DEL__"}),
        ('75C terminals marked, #10', {"terminals_75c": "yes"}),
        ('aluminum #8', {"material": "al", "size": "8", "insulation": "XHHW-2"}),
    ],
}


def _set_fields(start, fields):
    inputs = copy.deepcopy(start)
    for dotted, value in fields.items():
        *parents, last = [int(p) if p.isdigit() else p for p in dotted.split(".")]
        here = inputs
        for step in parents:
            here = here[step]
        if value == "__DEL__":
            here.pop(last, None)
        else:
            here[last] = value
    return inputs


def test_no_scene_shows_an_answer_softer_than_the_tools_own_checks():
    if not _SCENES:
        pytest.skip("No live pictures yet.")
    files = [str(f.relative_to(ROOT)) for f in _SCENES]
    specs = _scene_js({f: None for f in files})
    manifest = _manifest()
    bridge = _bridge()
    by_tool = {c["tool"]: c for c in _cards() if c.get("tool")}
    starts = {}
    for file in files:
        card = by_tool[specs[file]["spec"]["tool"]]
        starts[file] = copy.deepcopy(_start(card))
    prepared = _spread_js({"prepare": {f: {"start": starts[f], "pairs": 24, "random": 8, "cap": _SPREAD_CAP} for f in files}})
    judge, counted = {}, 0
    for file in files:
        spec = specs[file]["spec"]
        tool = manifest["tools"][spec["tool"]]
        knob_paths = {k["path"] for k in spec["knobs"] if k["path"]}
        cases = []
        named = [{"label": label, "inputs": _set_fields(starts[file], fields)} for label, fields in _FORM_SETTINGS.get(spec["tool"], [])]
        for case in [{"label": "the card's job", "inputs": starts[file]}, *prepared[file], *_form_only(starts[file], knob_paths), *named]:
            result = json.loads(bridge.run_tool(tool["kind"], spec["tool"], json.dumps(case["inputs"])))
            if result.get("ok"):
                cases.append({**case, "result": result})
        judge[file] = cases
        counted += len(cases)
    found = _spread_js({"judge": judge})
    problems = [f"{file}: {p}" for file in files for p in found[file]]
    assert counted > 10 * len(files), f"only {counted} settings ran; the spread is too thin to mean anything"
    assert not problems, f"{len(problems)} settings out of {counted}:\n  " + "\n  ".join(problems[:20])


# ---------- every choice the form offers is drawn in whole words ----------
# The knobs reach only part of a job. The form reaches the rest: every menu word, every yes or no, a box left
# blank, a long name, a row added or taken away. Whatever the calculator accepts, the picture has to draw, and
# no word on it may be a gap in the code ("undefined", "NaN", "null").

_WORDS_JS = _SCENE_JS[: _SCENE_JS.index("(async () =>")] + r"""
(async () => {
  const job = JSON.parse(fs.readFileSync(0, "utf8"));
  const out = [];
  const BROKEN = /\b(?:undefined|NaN|null|Infinity)\b|\[object|(?<!\.)\.\.(?!\.)/;
  for (const [file, cases] of Object.entries(job)) {
    const scene = (await import(url.pathToFileURL(path.resolve(file)).href)).default;
    for (const layout of ["wide", "tall"]) {
      const [w, h] = layout === "tall" && scene.tall ? scene.tall : scene.size;
      const root = new El("g");
      const update = scene.build({ svg: new El("svg"), root, layout, w, h, thumb: false });
      for (const c of cases) {
        const frame = { inputs: c.inputs, result: c.result, previous: null, thumb: false, moving: false, layout, sweep: null };
        try {
          update(frame);
          const head = scene.headline(frame);
          const words = [...root.all().filter((n) => n.tagName === "text" && shown(n)).map((n) => n.textContent),
            scene.caption ? scene.caption(frame) : "", `${head.value} ${head.unit || ""}`, head.says || "", scene.describe(frame)];
          const bad = words.find((t) => BROKEN.test(t));
          if (bad !== undefined) out.push(`${file} ${layout}, ${c.label}: ${JSON.stringify(bad.slice(Math.max(0, bad.search(BROKEN) - 60), bad.search(BROKEN) + 60))}`);
          const marks = root.all().flatMap((n) => [...n.attrs].filter(([k, v]) => /undefined|NaN|Infinity/.test(v)).map(([k]) => `${n.tagName} ${k}`));
          if (marks.length) out.push(`${file} ${layout}, ${c.label}: drawn at no place (${marks[0]})`);
        } catch (e) { out.push(`${file} ${layout}, ${c.label}: threw ${e.message}`); }
      }
    }
  }
  process.stdout.write(JSON.stringify(out));
})().catch((e) => { process.stderr.write(String(e && e.stack || e)); process.exit(1); });
"""


def _form_choices(start, menus):
    """The card's job with one box of the form changed at a time, as (what changed, inputs)."""
    out = []

    def add(label, path, value):
        inputs = copy.deepcopy(start)
        here = inputs
        for step in path[:-1]:
            here = here[step]
        if value is _GONE:
            del here[path[-1]]
        else:
            here[path[-1]] = value
        out.append((label, inputs))

    def walk(node, path):
        if isinstance(node, dict):
            for key, value in node.items():
                here = (*path, key)
                name = ".".join(str(p) for p in here)
                add(f"{name} blank", here, _GONE)
                for word in menus.get(key, []):
                    if word != value:
                        add(f"{name} {word}", here, word)
                if isinstance(value, bool):
                    add(f"{name} {not value}", here, not value)
                elif value in ("yes", "no") and key not in menus:
                    add(f"{name} {'no' if value == 'yes' else 'yes'}", here, "no" if value == "yes" else "yes")
                elif key == "name":
                    add(f"{name} long", here, "Lights, receptacles and the whole front of house, east wing and dock")
                walk(value, here)
        elif isinstance(node, list) and node and isinstance(node[0], dict):
            name = ".".join(str(p) for p in path)
            for i in range(len(node)):
                walk(node[i], (*path, i))
                if len(node) > 1:
                    add(f"{name} without row {i + 1}", path, node[:i] + node[i + 1:])
            add(f"{name} with a row added", path, [*node, copy.deepcopy(node[-1])])

    walk(start, ())
    for key, words in menus.items():
        if key not in start:
            for word in words:
                out.append((f"{key} {word}", {**copy.deepcopy(start), key: word}))
    return out


_GONE = object()

_ADDED = "alternatives.0.boundaries.0."
# Jobs that once broke a picture and take more than one box to reach: the boxes that differ from the card's job.
_WHOLE_JOBS = {
    "commercial-addition": {
        "over the ceiling with the verdict withheld":
            {_ADDED + "baseline_demand_includes_existing_group_and_other_loads_unchanged_confirmed": False},
    },
    "transformer-capacity": {
        "a single-phase unit": {"system": "single_phase", "voltage_basis": "across_single_phase_load",
                                "secondary_voltage_v": "240", "load.system": "single_phase",
                                "load.voltage_basis": "across_single_phase_load", "load.voltage_v": "240",
                                "load.value": "100"},
        "a load typed with a decimal": {"load.value": "175.5"},
    },
    "conduit-fill": {
        "a third kind of wire": {"conductors.2": {"size": "12", "count": 3, "insulation": "THHN", "compact": False}},
    },
    "pv-circuit": {
        "an inverter output circuit": {"circuit": "inverter output", "inverter_output_amps": 32, "inverters": 1,
                                       "isc_amps": _GONE, "strings": _GONE},
    },
    "ess-interconnection": {
        "no breaker sizes given": {"sources.0.breaker_amps": _GONE, "sources.1.breaker_amps": _GONE},
    },
    "ev-fleet-demand": {
        "a single-phase yard": {
            "phase": 1, "volts": 240, "other_load_amps": 0, "management": {"setpoint_amps": 300},
            "charger_groups": [{"name": "L2", "count": 10, "kind": "level 2", "phase": 1, "volts": 240,
                                "nameplate_input_amps": 40}]},
    },
    "motor-circuit": {
        "wire in kcmil": {"hp": 100, "nameplate_fla": 270},
        "wire in parallel sets": {"hp": 500, "volts": 460, "nameplate_fla": 580},
    },
    "wire-derating": {
        "no load given": {"continuous_amps": _GONE, "noncontinuous_amps": _GONE},
        "a pipe just off a sunny roof": {"rooftop_in_sun": "yes", "height_above_roof_in": 0.5},
    },
}


def _changed(start, boxes):
    """The card's job with these boxes set, each named by its path; one past the end of a list adds a row."""
    inputs = copy.deepcopy(start)
    for name, value in boxes.items():
        *path, last = [int(p) if p.isdigit() else p for p in name.split(".")]
        here = inputs
        for step in path:
            here = here[step]
        if value is _GONE:
            here.pop(last, None)
        elif isinstance(here, list) and last == len(here):
            here.append(value)
        else:
            here[last] = value
    return inputs


def test_every_choice_in_the_form_is_drawn_without_gaps():
    manifest, bridge = _manifest(), _bridge()
    by_tool = {c["tool"]: c for c in _cards() if c.get("tool")}
    jobs, counted = {}, 0
    for path in _SCENES:
        name = path.stem
        tool = manifest["tools"][name]
        cases = []
        start = _start(by_tool[name])
        whole = [(label, _changed(start, boxes)) for label, boxes in _WHOLE_JOBS.get(name, {}).items()]
        for label, inputs in [*_form_choices(start, tool.get("menus") or {}), *whole]:
            result = json.loads(bridge.run_tool(tool["kind"], name, json.dumps(inputs)))
            assert result.get("ok") or label not in _WHOLE_JOBS.get(name, {}), f"{name}, {label}: the calculator refused it"
            if result.get("ok"):
                cases.append({"label": label, "inputs": inputs, "result": result})
        jobs[str(path.relative_to(ROOT))] = cases
        counted += len(cases)
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is not installed here; the live pictures are checked where it is.")
    done = subprocess.run([node, "-e", _WORDS_JS], input=json.dumps(jobs), cwd=str(ROOT), capture_output=True, text=True,
                          encoding="utf-8", timeout=300, check=False)
    assert done.returncode == 0, done.stderr
    found = json.loads(done.stdout)
    assert counted > 10 * len(_SCENES), f"only {counted} settings ran"
    assert not found, f"{len(found)} broken of {counted}:\n  " + "\n  ".join(found[:40])


def test_a_feeder_of_a_dozen_motors_is_drawn_apart_with_every_motor_counted():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is not installed here")
    script = """
      const { marks } = await import("./docs/site/scenes/commercial-addition.js");
      const all = ["124", "2.1", "14", "2.1", "14", "7.6", "27", "7.6", "14", "21", "27", "7.6"].map((a) => ({ a, isNew: false }));
      all.push({ a: "34", isNew: true });
      const out = [5, 8, 20].map((most) => marks(all, most).map((m) => [m.isNew, Number(m.a), m.holds.map((k) => Number(all[k].a)), m.holds.map((k) => all[k].isNew)]));
      process.stdout.write(JSON.stringify(out));
    """
    done = subprocess.run([node, "--input-type=module", "-e", script], cwd=str(ROOT), capture_output=True, text=True,
                          encoding="utf-8", timeout=60, check=False)
    assert done.returncode == 0, done.stderr
    for most, drawn in zip((5, 8, 20), json.loads(done.stdout), strict=True):
        assert len(drawn) <= most
        held = [a for _, _, amps, _ in drawn for a in amps]
        assert sorted(held) == sorted([124, 2.1, 14, 2.1, 14, 7.6, 27, 7.6, 14, 21, 27, 7.6, 34]), "a motor is missing or drawn twice"
        assert all(top == max(amps) and set(new) == {is_new} for is_new, top, amps, new in drawn)
        assert [amps for _, top, amps, _ in drawn if top == 124] == [[124]], "the biggest motor keeps its own mark"


def test_the_walk_through_and_its_styles_agree_on_when_the_picture_sits_beside_the_words():
    asked = re.search(r'const beside = matchMedia\("([^"]+)"\)', (SITE / "kit" / "guide.js").read_text(encoding="utf-8"))
    css = (SITE / "site.css").read_text(encoding="utf-8")
    assert asked and re.search(rf"@media {re.escape(asked[1])} \{{\s*\.walk-body \{{ display: grid;", css)


def test_every_part_of_a_full_card_has_a_place_on_paper():
    # A part with no named place of its own opens a second column and squeezes the rest to a word a line.
    css = (SITE / "site.css").read_text(encoding="utf-8")
    paper = css.split("/* ---------- print ---------- */")[1].split("\n}\n")[0]
    placed = set(re.findall(r'"(\w+)"', re.search(r"\.inst-body \{[^}]*grid-template-areas: ([^;]+);", paper)[1]))
    hidden = {name for rule in re.findall(r"([^{}]+)\{ display: none; \}", paper) for name in re.findall(r"\.(inst-\w+)", rule)}
    parts = dict(re.findall(r"^\.(inst-\w+) \{\s*grid-area: (\w+);", css, re.MULTILINE))
    assert len(parts) >= 4
    assert not {name for name, area in parts.items() if name not in hidden and area not in placed}


# ---------- a job link, a printed calculation sheet and offline use (docs/site/kit, docs/site/sw.js) ----------

# Loads site.js the way the page does, then the kit's ES modules, and runs the jobs it is given.
_KIT_JS = """
import fs from "node:fs";
import vm from "node:vm";
import { pathToFileURL } from "node:url";
const [siteJs, kit] = process.argv.slice(1);
globalThis.window = globalThis;
vm.runInThisContext(fs.readFileSync(siteJs, "utf8"));
const share = await import(pathToFileURL(kit + "/share.js").href);
const sheet = await import(pathToFileURL(kit + "/sheet.js").href);
const S = window.Spellbook;
const text = (html) => html.replace(/<[^>]+>/g, "").replace(/&lt;/g, "<").replace(/&gt;/g, ">")
  .replace(/&quot;/g, '"').replace(/&amp;/g, "&");
const esc = (t) => String(t).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
function pieces(block, out) {
  if (block.type === "list") block.items.forEach((i) => { out.push(text(S.inlineMd(i.text))); if (i.children) pieces(i.children, out); });
  else if (block.type === "table") [block.head, ...block.rows].forEach((r) => r.forEach((c) => out.push(text(S.inlineMd(c)))));
  else if (block.type === "code") out.push(block.text);
  else if (block.text !== undefined) out.push(text(S.inlineMd(block.text)));
  return out;
}
const input = JSON.parse(fs.readFileSync(0, "utf8"));
const out = {};
for (const [key, job] of Object.entries(input)) {
  if (job.op === "encode") {
    try { out[key] = share.encodeJob(job.tool, job.inputs, job.example, { bundle: job.bundle }); }
    catch (error) { out[key] = { error: error.message }; }
  }
  else if (job.op === "decode") out[key] = share.decodeJob(job.hash, job.tool, job.example);
  else if (job.op === "roundtrip") {
    const hash = share.encodeJob(job.tool, job.inputs, job.example, { bundle: job.bundle });
    out[key] = { hash, back: share.decodeJob(hash, job.tool, job.example) };
  } else if (job.op === "hostile") {
    const b64 = (t) => Buffer.from(t, "utf8").toString("base64url");
    const fp = share.fingerprint(job.example);
    const made = (o) => "#job=" + b64(JSON.stringify(o));
    const good = { v: 1, t: job.tool, f: fp, p: [] };
    const cases = {
      wrong_tool: made({ ...good, t: "fault-current-x" }),
      odd_tool_name: made({ ...good, t: "<img src=x onerror=alert(1)>" }),
      not_base64: "#job=%%%%",
      bad_utf8: "#job=" + Buffer.from([0xff, 0xfe, 0xfd]).toString("base64url"),
      not_json: "#job=" + b64("{v:1"),
      not_object: made([1, 2]),
      newer: made({ ...good, v: 2 }),
      older: made({ ...good, v: 0 }),
      no_fingerprint: made({ v: 1, t: job.tool, p: [] }),
      other_example: made({ ...good, f: "abc" }),
      proto_path: made({ ...good, p: [[["__proto__", "polluted"], 1]] }),
      proto_value: '#job=' + b64(`{"v":1,"t":${JSON.stringify(job.tool)},"f":"${fp}","p":[[["x"],{"__proto__":{"polluted":1}}]]}`),
      constructor_path: made({ ...good, p: [[["constructor", "prototype", "polluted"], 1]] }),
      missing_box: made({ ...good, p: [[["no_such", "deeper"], 1]] }),
      past_the_rows: made({ ...good, p: [[["rows", 99999], 1]] }),
      negative_index: made({ ...good, p: [[[job.firstKey, -1], 1]] }),
      remove_missing: made({ ...good, p: [[["no_such_box"]]] }),
      infinite: '#job=' + b64(`{"v":1,"t":${JSON.stringify(job.tool)},"f":"${fp}","p":[[["x"],1e999]]}`),
      too_deep: made({ ...good, p: [[["x"], JSON.parse("[".repeat(40) + "]".repeat(40))]] }),
      too_long: "#job=" + "A".repeat(20000),
      op_not_list: made({ ...good, p: ["x"] }),
      bad_bundle: made({ ...good, b: "../../x" }),
    };
    out[key] = Object.fromEntries(Object.entries(cases).map(([k, h]) => [k, share.decodeJob(h, job.tool, job.example)]));
    out[key].__polluted = ({}).polluted !== undefined || Object.prototype.polluted !== undefined;
    out[key].__none = share.decodeJob("#card=03", job.tool, job.example);
  } else if (job.op === "base") {
    out[key] = sheet.linkBase(job.loc);
  } else if (job.op === "groups") {
    out[key] = sheet.inputGroups(S, job.inputs);
  } else if (job.op === "qr") {
    const qr = await import(pathToFileURL(kit + "/qr.js").href);
    out[key] = job.texts.map((t) => { try { return qr.qrSvg(t).match(/viewBox="0 0 (\\d+)/)[1]; } catch (e) { return String(e.message); } });
  } else if (job.op === "sheet") {
    const html = sheet.sheetHtml({ card: job.card, tool: job.tool, inputs: job.inputs, result: job.result,
      bundle: job.bundle, example: job.example, alternatives: job.alternatives, printedAt: new Date("2026-12-23T12:00:00Z") });
    const r = job.result;
    const want = [];
    for (const c of r.checks) { want.push(esc(S.tidy(c.name))); if (c.detail) want.push(esc(S.tidy(c.detail))); }
    for (const s of r.steps) for (const f of ["label", "formula", "substitution", "result"]) if (s[f]) want.push(esc(S.tidy(s[f])));
    for (const w of r.warnings) want.push(esc(S.tidy(w)));
    const shownText = text(html);
    const missing = want.filter((w) => !html.includes(w));
    if (r.kind === "toolkit") {
      for (const p of S.parseMarkdown(r.worksheet).flatMap((b) => pieces(b, []))) if (p && !shownText.includes(p)) missing.push(p);
    }
    const notes = sheet.worksheetNotes(r.worksheet);
    out[key] = { missing, html, notes, text: shownText };
  }
}
process.stdout.write(JSON.stringify(out));
"""


def _kit_js(jobs):
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is not installed here; the kit's link and sheet code are checked where it is.")
    done = subprocess.run([node, "--input-type=module", "-e", _KIT_JS, str(SITE / "site.js"), str(SITE / "kit")],
                          input=json.dumps(jobs), capture_output=True, text=True, encoding="utf-8", check=True, timeout=120)
    return json.loads(done.stdout)


def _start(card):
    manifest = _manifest()
    return manifest["inputs"].get(card["number"], manifest["tools"][card["tool"]]["example"])


def _first_number(data, path=()):
    """The path of the first number in the inputs, to change it as a person would."""
    if isinstance(data, dict):
        for key, value in data.items():
            found = _first_number(value, (*path, key))
            if found is not None:
                return found
    elif isinstance(data, list):
        for i, value in enumerate(data):
            found = _first_number(value, (*path, i))
            if found is not None:
                return found
    elif isinstance(data, (int, float)) and not isinstance(data, bool):
        return path
    return None


def _variants(example):
    """Changed inputs a person makes on a card: a number changed, a box added and taken away, a row added."""
    out = {"same": copy.deepcopy(example)}
    path = _first_number(example)
    if path is not None:
        changed = copy.deepcopy(example)
        here = changed
        for step in path[:-1]:
            here = here[step]
        here[path[-1]] = here[path[-1]] * 2 + 1
        out["number"] = changed
    added = copy.deepcopy(example)
    added["extra_box_from_a_refusal"] = 12.5
    out["added"] = added
    removed = copy.deepcopy(example)
    removed.pop(next(iter(removed)))
    out["removed"] = removed
    rows = copy.deepcopy(example)
    for value in rows.values():
        if isinstance(value, list) and value and isinstance(value[0], dict):
            value.append(copy.deepcopy(value[0]))
            out["row"] = rows
            break
    whole = copy.deepcopy(example)
    whole["nested"] = {"a": [1, {"b": "two"}], "c": None, "d": True}
    out["nested"] = whole
    return out


def test_a_job_link_rebuilds_every_cards_inputs():
    bundle = _manifest()["bundle"]
    jobs, expected = {}, {}
    for card in _cards():
        example = _start(card)
        for name, inputs in _variants(example).items():
            key = f"{card['number']}|{name}"
            jobs[key] = {"op": "roundtrip", "tool": card["tool"], "inputs": inputs, "example": example, "bundle": bundle}
            expected[key] = inputs
    got = _kit_js(jobs)
    for key, inputs in expected.items():
        back = got[key]["back"]
        assert back["ok"], (key, back)
        assert back["inputs"] == inputs, key
        assert back["bundle"] == bundle
        if key.endswith("|same"):
            assert back["changed"] == 0
        if key.endswith("|number"):
            # Only the change rides in the link, so even card EV 1 (a month of meter readings) texts short.
            assert len(got[key]["hash"]) < 200, (key, len(got[key]["hash"]))


def test_a_job_link_for_another_card_or_an_old_example_is_refused():
    cards = _cards()
    card = next(c for c in cards if c["tool"] == "fault-current")
    other = next(c for c in cards if c["tool"] == "wire-derating")
    example = _start(card)
    changed = copy.deepcopy(example)
    changed["transformer_kva"] = 500
    huge = copy.deepcopy(example)
    huge["readings"] = [round(i * 1.37, 2) for i in range(5000)]
    got = _kit_js({
        "link": {"op": "encode", "tool": card["tool"], "inputs": changed, "example": example},
        "huge": {"op": "encode", "tool": card["tool"], "inputs": huge, "example": example},
    })
    assert "too many values to send as a link" in got["huge"]["error"]
    old_example = copy.deepcopy(example)
    old_example["transformer_kva"] = 225
    back = _kit_js({
        "other_card": {"op": "decode", "hash": got["link"], "tool": other["tool"], "example": _start(other)},
        "example_changed": {"op": "decode", "hash": got["link"], "tool": card["tool"], "example": old_example},
        "right": {"op": "decode", "hash": got["link"], "tool": card["tool"], "example": example},
    })
    assert back["right"]["ok"] and back["right"]["inputs"]["transformer_kva"] == 500
    assert not back["other_card"]["ok"] and "fault-current calculator" in back["other_card"]["message"]
    assert not back["example_changed"]["ok"] and "different example" in back["example_changed"]["message"]


def test_hostile_job_links_are_refused_in_plain_words():
    card = next(c for c in _cards() if c["tool"] == "fault-current")
    example = _start(card)
    got = _kit_js({"h": {"op": "hostile", "tool": card["tool"], "example": example, "firstKey": "segments"}})["h"]
    assert got.pop("__polluted") is False
    assert got.pop("__none") is None
    for name, outcome in got.items():
        assert outcome["ok"] is False, (name, outcome)
        message = outcome["message"]
        assert message and message.endswith(".") and "<" not in message and "Error" not in message, (name, message)
    assert "another calculator" in got["odd_tool_name"]["message"]
    assert "newer version" in got["newer"]["message"]


def _alternatives():
    return json.loads((SITE / "choices.json").read_text(encoding="utf-8"))["alternatives"]


def test_the_calculation_sheet_prints_every_check_step_and_warning_for_every_card():
    manifest = _manifest()
    jobs = {}
    for card in _cards():
        jobs[card["number"]] = {"op": "sheet", "card": card, "tool": card["tool"], "inputs": _start(card),
                                "result": _card_run(card), "bundle": manifest["bundle"], "example": _start(card),
                                "alternatives": _alternatives().get(card["tool"])}
    got = _kit_js(jobs)
    for card in _cards():
        sheet = got[card["number"]]
        assert not sheet["missing"], (card["number"], sheet["missing"][:5])
        html, text = sheet["html"], sheet["text"]
        for blank in ("Project", "Location", "Prepared by", "Checked by", "Date", "Revision", "Sheet"):
            assert f"<span>{blank}</span>" in html, (card["number"], blank)
        assert "Arithmetic, not an approval." in text
        assert card["tool"] in text and manifest["bundle"] in text and "#job=" in text
        result = jobs[card["number"]]["result"]
        for state in {check["state"] for check in result["checks"]}:
            assert state.upper() in text
        if result["kind"] == "engine":
            assert any(line.startswith("Code edition:") for line in sheet["notes"]["edition"]), card["number"]
            assert "Code edition" in text
            if result["figure_svg"]:
                assert "Picture as drawn" in text and "data:image/svg+xml" in html
    # The longest worksheet (EV 1: a month of meter data) summarizes the long lists instead of printing them.
    ev1 = got["EV 1"]["text"]
    assert "2,880 values" in ev1 and "FAIL" in ev1


def test_the_sheet_never_claims_an_approval_or_a_seal():
    # The sheet's own words, with a result that adds none of the calculator's.
    bare = {"ok": True, "kind": "engine", "title": "", "answer": {"x": 1}, "checks": [{"name": "c", "state": "fail"}],
            "steps": [], "warnings": [], "worksheet": "", "figure_svg": ""}
    text = _kit_js({"s": {"op": "sheet", "card": {"number": "00", "title": "T"}, "tool": "t", "inputs": {"a": 1},
                          "result": bare, "bundle": "ab", "example": {"a": 1}}})["s"]["text"].lower()
    for word in ("certif", "stamp", "seal", "signature", "sign here", "approved", "complies", "compliant", "p.e."):
        assert word not in text, word
    assert "not an approval" in text and "checked by" in text


_SW_JS = """
const fs = require("fs"), vm = require("vm");
const [file, base] = process.argv.slice(1);
const context = { URL, Headers, Response: class {}, console,
  self: { addEventListener() {}, location: { href: base + "sw.js" }, registration: { scope: base } } };
vm.createContext(context);
vm.runInContext(fs.readFileSync(file, "utf8"), context);
const jobs = JSON.parse(fs.readFileSync(0, "utf8"));
const out = {};
for (const [key, job] of Object.entries(jobs)) {
  if (job.op === "classify") out[key] = context.classify(new URL(job.url, base).href, base);
  else if (job.op === "old") out[key] = vm.runInContext(`oldCaches(${JSON.stringify(job.names)})`, context);
  else if (job.op === "eval") out[key] = vm.runInContext(job.code, context);
}
process.stdout.write(JSON.stringify(out));
"""


def _sw_js(base, jobs):
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is not installed here; the offline worker's rules are checked where it is.")
    done = subprocess.run([node, "-e", _SW_JS, str(SITE / "sw.js"), base], input=json.dumps(jobs),
                          capture_output=True, text=True, encoding="utf-8", check=True, timeout=60)
    return json.loads(done.stdout)


def _sw_build():
    text = (SITE / "sw.js").read_text(encoding="utf-8")
    block = build_site.SW_BLOCK.search(text).group(2)
    return json.loads(block.removeprefix("const BUILD = ").removesuffix(";"))


@pytest.mark.parametrize("base", ["https://btcelectrician.github.io/ohmni-fieldcraft/site/", "http://127.0.0.1:8473/site/"])
def test_the_offline_worker_answers_only_for_the_site_its_pictures_and_pinned_python(base):
    stamp = _manifest()
    build = _sw_build()
    pyodide = build["pyodide"]
    got = _sw_js(base, {
        "home": {"op": "classify", "url": ""},
        "index": {"op": "classify", "url": "index.html"},
        "card": {"op": "classify", "url": "card.html?card=09#job=abc"},
        "style": {"op": "classify", "url": f"site.css?v={stamp['assets']}"},
        "style_plain": {"op": "classify", "url": "site.css"},
        "style_old": {"op": "classify", "url": "site.css?v=0123456789abcdef"},
        "zip": {"op": "classify", "url": f"py/fieldcraft.zip?v={stamp['bundle']}"},
        "zip_old": {"op": "classify", "url": "py/fieldcraft.zip?v=0123456789abcdef"},
        "worker_by_bundle": {"op": "classify", "url": f"worker.mjs?v={stamp['bundle']}"},
        "data": {"op": "classify", "url": "py/manifest.json?v=anything"},
        "picture": {"op": "classify", "url": "../assets/spellbook/fault-current.svg"},
        "other_asset": {"op": "classify", "url": "../assets/blue-hour-guide.jpg"},
        "repo_home": {"op": "classify", "url": "../index.html"},
        "itself": {"op": "classify", "url": "sw.js"},
        "unlisted": {"op": "classify", "url": "no-such-file.js"},
        "other_site": {"op": "classify", "url": "https://example.com/ohmni-fieldcraft/site/index.html"},
        "python": {"op": "classify", "url": pyodide + "pyodide.asm.wasm"},
        "python_other_version": {"op": "classify", "url": pyodide.replace("/v", "/v0") + "pyodide.asm.wasm"},
        "cdn_other": {"op": "classify", "url": "https://cdn.jsdelivr.net/npm/left-pad"},
        "old_caches": {"op": "old", "names": ["fieldcraft-site-0000", f"fieldcraft-site-{build['version']}",
                                               "fieldcraft-pyodide-v0.1.0", "fieldcraft-pyodide-v314.0.8",
                                               "fieldcraft-bytecode", "someone-else"]},
        "site_cache": {"op": "eval", "code": "SITE_CACHE"},
        "pyodide_version": {"op": "eval", "code": "PYODIDE.version"},
    })
    assert got["home"] == got["index"] == {"kind": "site", "path": "index.html"}
    assert got["card"] == {"kind": "site", "path": "card.html"}
    assert got["style"] == got["style_plain"] == {"kind": "site", "path": "site.css"}
    assert got["zip"] == {"kind": "site", "path": "py/fieldcraft.zip"} and got["worker_by_bundle"]["kind"] == "site"
    assert got["style_old"] == got["zip_old"] == {"kind": "old"}
    assert got["data"] == {"kind": "site", "path": "py/manifest.json"}
    assert got["picture"] == {"kind": "site", "path": "../assets/spellbook/fault-current.svg"}
    for name in ("other_asset", "repo_home", "itself", "unlisted", "other_site", "python_other_version", "cdn_other"):
        assert got[name] is None, name
    assert got["python"] == {"kind": "cdn", "key": pyodide + "pyodide.asm.wasm"}
    assert got["old_caches"] == ["fieldcraft-site-0000", "fieldcraft-pyodide-v0.1.0"]
    assert got["site_cache"] == f"fieldcraft-site-{build['version']}"
    assert f"/{got['pyodide_version']}/" in pyodide, "re-measure the Pyodide list in sw.js for the version in worker.mjs"


def test_the_offline_worker_lists_this_deploy():
    build = _sw_build()
    worker = (SITE / "worker.mjs").read_text(encoding="utf-8")
    assert build["pyodide"] and build["pyodide"] in worker
    manifest = _manifest()
    first = {f"first:{tool}": stamp for tool, stamp in manifest["first"].items()}
    assert build["stamp"] == {"assets": manifest["assets"], "bundle": manifest["bundle"], **first}
    # Every module the import map stamps, the sheet's style sheet and each first result are checked by stamp,
    # so an old page is never handed a newer module or result.
    modules = sorted(p.relative_to(SITE).as_posix() for g in ("kit/*.js", "kit/*.css", "scenes/*.js") for p in SITE.glob(g))
    assert all(build["stamped"].get(name) == "assets" for name in modules), modules
    assert all(build["stamped"].get(f"py/first/{tool}.json") == f"first:{tool}" for tool in manifest["first"])
    for page in build_site.PAGES:
        assert build["files"][page][2] == "shell"
    assert build["files"]["py/fieldcraft.zip"][2] == "engine"
    paths = [(SITE / name).resolve() for name in build["files"]]
    assert all(path.is_file() for path in paths)
    git = shutil.which("git")
    if git and (ROOT / ".git").exists():
        ignored = subprocess.run([git, "check-ignore", *map(str, paths)], cwd=ROOT, capture_output=True, text=True,
                                 check=False)
        assert not ignored.stdout.strip(), f"the offline worker lists files that are never published: {ignored.stdout}"
    retired = {name: re.search(r"RETIRED = (true|false);", (SITE / name).read_text(encoding="utf-8")).group(1)
               for name in ("sw.js", "kit/offline.js")}
    assert len(set(retired.values())) == 1, f"retire both or neither: {retired}"


def test_the_instrument_wires_link_sheet_and_offline_through_its_api():
    kit = SITE / "kit"
    instrument = (kit / "instrument.js").read_text(encoding="utf-8")
    assert re.search(r'EXTENSIONS = \["offline", "share", "sheet"\]', instrument)
    for name in ("share", "sheet", "offline"):
        assert re.search(r"^export function mount\(api\)", (kit / f"{name}.js").read_text(encoding="utf-8"), re.MULTILINE), name
    # A link is decoded against the card's own starting job, and the api hands out that same example.
    assert "decodeJob(location.hash, ctx.card.tool, ctx.start)" in instrument
    assert "example: clone(ctx.start)" in instrument
    # Turning a knob counts as touching, and a touched page is never reloaded under the person.
    assert 'new CustomEvent("spellbook:touched")' in instrument
    offline = (kit / "offline.js").read_text(encoding="utf-8")
    assert 'addEventListener("spellbook:touched"' in offline
    # The sheet sets the live drawing inline, with the fonts inside it, never a page-relative file.
    sheet = (kit / "sheet.js").read_text(encoding="utf-8")
    assert "export async function standaloneSvg" in sheet and "@font-face" in sheet
    # It leads with the answer on screen, and is dated by the reader's own clock.
    assert "answer: picture ? picture.answer : null" in sheet and "answer: said" in instrument
    assert "toISOString" not in sheet


def test_the_page_never_leaves_an_older_job_on_screen():
    """Each of these once left the picture, the strip or a slider speaking for a job that was no longer there."""
    kit = SITE / "kit"
    instrument = (kit / "instrument.js").read_text(encoding="utf-8")
    site = (SITE / "site.js").read_text(encoding="utf-8")

    def body(start, end="\n  }\n", text=instrument):
        assert text.count(start) == 1, start
        return text.split(start)[1].split(end)[0]

    # Run on a job the calculator refuses shows the refusal, not a picture of nothing.
    run = body('ctx.on("run", ({ inputs, result }) => {\n    touch();', "\n  });")
    assert run.index("overtake()") < run.index("if (!result.ok) { refused(result); markSweep(); return; }") < run.index("draw(")
    # Reset drops every answer still on its way, and a sweep that was about to start for the job before.
    assert "overtake()" in body("function showStart() {")
    assert all(f"clearTimeout({timer})" in body("function overtake() {") for timer in ("pendingTimer", "settleTimer"))
    assert "clearTimeout(sweepTimer)" in body("function markSweep() {")
    assert "if (key === run.key) { clearTimeout(sweepTimer);" in body("function scheduleSweep(inputs) {")
    # One frame back is all a scene needs; a chain of them would hold every job ever drawn.
    assert "{ ...last, previous: null }" in instrument
    # A slider made for one row goes grey once that row is gone, and never moves the row that took its place.
    assert "ctx.form.kept(path)" in body("function adrift(path, inputs) {")
    assert "born === Number(i)" in site and site.count("told();") == 2
    # A thumb scrolling past the strip changes nothing; the browser takes the swipe and cancels the touch.
    assert "pointercancel" in body("function stripPointer(event) {")
    assert re.search(r"\.strip \{[^}]*touch-action: pan-y", (SITE / "site.css").read_text(encoding="utf-8"))
    # A job link pasted over the open card is opened.
    assert re.search(r'"hashchange", \(\) => \{ if \(readsAJob\(location\.hash\)\) location\.reload\(\)',
                     (kit / "share.js").read_text(encoding="utf-8"))


def test_the_sheet_names_inputs_with_units_and_links_to_the_public_site():
    got = _kit_js({
        "local": {"op": "base", "loc": {"hostname": "127.0.0.1", "origin": "http://127.0.0.1:8475",
                                       "pathname": "/site/card.html", "search": "?card=09"}},
        "public": {"op": "base", "loc": {"hostname": "btcelectrician.github.io", "origin": "https://btcelectrician.github.io",
                                        "pathname": "/ohmni-fieldcraft/site/card.html", "search": "?card=09"}},
        "groups": {"op": "groups", "inputs": {"terminals_rating": 42000, "percent_impedance": 3.5,
                                              "segments": [{"name": "Panel LA", "length_ft": 40, "interrupting_rating": 10000}]}},
        "qr": {"op": "qr", "texts": ["HELLO", "x" * 220, "x" * 5000]},
    })
    assert got["local"] == "https://btcelectrician.github.io/ohmni-fieldcraft/site/card.html?card=09"
    assert got["public"] == "https://btcelectrician.github.io/ohmni-fieldcraft/site/card.html?card=09"
    main, panel = got["groups"]
    assert main["rows"] == [["Interrupting rating at the terminals", "42000 A"], ["Impedance", "3.5%"]]
    assert panel == {"title": "Panel LA (segment 1)", "rows": [["Length", "40 ft"], ["Interrupting rating", "10000 A"]]}
    # Version 1 is 21 modules plus a 4-module margin each side; a long link takes a bigger code; too long is refused.
    assert got["qr"][0] == "29" and int(got["qr"][1]) > 29 and "Too long" in got["qr"][2]


# ---------- the home page ----------

_HOME_JS = r"""
const home = await import(require("node:url").pathToFileURL(process.argv[1]).href);
const cards = JSON.parse(require("node:fs").readFileSync(process.argv[2], "utf8"));
const queries = JSON.parse(process.argv[3]);
const found = Object.fromEntries(queries.map((q) => [q, home.findCards(cards, q)]));
const traced = JSON.parse(process.argv[4] || "[]").map(([k, feeds]) => home.onPath(k, feeds));
// warmCalculator against a stub document, for each connection given: what it fetches, and that it does so once.
const manifest = JSON.parse(process.argv[5] || "null");
const warmed = JSON.parse(process.argv[6] || "[]").map((net) => {
  const links = [];
  const doc = { head: { append: (l) => links.push(l) }, createElement: () => ({ dataset: {} }),
    querySelector: (q) => (q === "link[data-warm]" && links.length ? links[0] : null) };
  const urls = home.warmCalculator(manifest, doc, net);
  const again = home.warmCalculator(manifest, doc, net);
  return { urls, again: again.length, rel: links.map((l) => l.rel), cors: links.map((l) => l.crossOrigin || "") };
});
process.stdout.write(JSON.stringify({ groups: home.GROUPS, places: home.PLACES, found, traced, warmed }));
""".replace('require("node:url")', '(await import("node:url"))').replace('require("node:fs")', '(await import("node:fs"))')


def _home_js(queries=(), traces=(), manifest=None, nets=()):
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is not installed here; the home page's card data is checked where it is.")
    done = subprocess.run([node, "--input-type=module", "-e", _HOME_JS, str(SITE / "home.js"), str(SITE / "cards.json"),
                           json.dumps(list(queries)), json.dumps(list(traces)), json.dumps(manifest), json.dumps(list(nets))],
                          capture_output=True, text=True, encoding="utf-8", check=True, timeout=120)
    return json.loads(done.stdout)


def test_home_page_links_the_current_script_and_style():
    stamp = _manifest()["assets"]
    html = (SITE / "index.html").read_text(encoding="utf-8")
    assert f"home.css?v={stamp}" in html and f"home.js?v={stamp}" in html


def test_home_page_places_every_card_once_with_figures_from_its_own_picture():
    data = _home_js()
    numbers = [card["number"] for card in _cards()]
    grouped = [number for group in data["groups"] for number in group["cards"]]
    assert sorted(grouped) == sorted(numbers), "each card belongs to exactly one group on the home page"
    assert sorted(data["places"]) == sorted(numbers), "each card has its place on the home drawing"
    for card in _cards():
        place = data["places"][card["number"]]
        source = " ".join([*card["check"], card["alt"], card["blurb"]])
        # Every number the home page shows for a card is printed on that card's own picture.
        for text in (place["fig"], place["note"]):
            for figure in re.findall(r"\d+(?:[.,/-]\d+)*", text):
                assert figure in source, f"card {card['number']}: {figure!r} in {text!r} is not on the card"


def test_home_page_filter_finds_cards_by_plain_words():
    found = _home_js(["short circuit", "breaker", "charger", "bend", "battery", "", "zzz"])["found"]
    assert found["short circuit"] == ["09"]
    assert {"03", "07", "EV 2", "Solar 3"} <= set(found["breaker"])
    assert {"EV 1", "EV 2", "EV 3"} <= set(found["charger"])
    assert found["bend"] == ["06"]
    assert set(found["battery"]) == {"Battery 1", "Battery 2"}
    assert len(found[""]) == len(_cards()) and found["zzz"] == []


def test_home_page_lights_the_feed_from_the_utility_to_the_selected_place():
    la = ["svc/t1/dp/la"]
    cases = [
        ("svc", la, True), ("svc/t1", la, True), ("svc/t1/dp", la, True), ("svc/t1/dp/la", la, True),  # upstream
        ("svc/mcc", la, False), ("svc/t1/dp/rtu", la, False), ("svc/t1/dp/la2", la, False),  # elsewhere
        ("svc/db/tev/ev1", ["svc/db/*"], True), ("svc/db/tev/ev1", ["svc/db"], False),  # /* lights what it serves
        ("svc/t1/dp/ess", ["svc/t1/dp/pv", "svc/t1/dp/ess"], True),
    ]
    assert _home_js(traces=[(k, feeds) for k, feeds, _ in cases])["traced"] == [want for _, _, want in cases]


_STAGE_JS = r"""
const url = await import("node:url");
const kit = await import(url.pathToFileURL(process.argv[1]).href);
const job = JSON.parse(process.argv[2]);
const out = {};
out.set = job.set.map(([before, value]) => kit.setInput({ a: { b: before } }, "a.b", value).a.b);
out.options = job.options.map(kit.optionOf);
out.same = job.same.map(([a, b]) => kit.sameValue(a, b));
out.head = job.head.map(([head, checks]) => kit.headlineState(head, { checks: checks.map((s) => ({ state: s })) }));
const softer = { softer: [{ check: /^option/, atLeast: "hold", reason: "one of two options" }] };
const unexplained = { softer: [{ check: /^option/, atLeast: "pass" }] };
const named = { checks: [{ name: "option A", state: "fail" }, { name: "other", state: "pass" }] };
out.floor = [kit.headlineState({ state: "hold", word: "MANAGED ONLY" }, named, softer), kit.headlineState({ state: "pass" }, named, unexplained)];
try { kit.setInput({ a: 1 }, "a.b.c", 2); out.missing = "set"; } catch (e) { out.missing = e.message; }
process.stdout.write(JSON.stringify(out));
"""


def _stage_js(job):
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is not installed here.")
    done = subprocess.run([node, "--input-type=module", "-e", _STAGE_JS, str(SITE / "kit" / "stage.js"), json.dumps(job)],
                          capture_output=True, text=True, encoding="utf-8", check=True, timeout=60)
    return json.loads(done.stdout)


def test_knobs_keep_a_fields_type_and_options_carry_their_own_labels():
    got = _stage_js({
        "set": [["12000", 15000], ["0.25", 0.30000000000000004], [12000, "15000"], [12000, 15000], ["3/0", "4/0"], [False, True]],
        "options": [False, True, "1/0", {"value": "0.25", "label": "25%"}],
        "same": [[0.25, "0.25"], [False, "no"], ["1/0", "1/0"], [6000, 6000.0], [None, "null"]],
        "head": [[{"state": "sized"}, []], [{"state": "sized", "word": "SIZED"}, ["pass", "fail"]],
                 [{"state": "sized"}, ["marginal"]], [{"state": "pass", "word": "CANDIDATE"}, []],
                 [None, []], [None, ["pass", "hold"]], [{"state": "pass", "word": "FITS"}, ["pass", "fail"]],
                 [{"state": "none"}, ["pass"]], [{"state": "marginal"}, ["hold"]]],
    })
    # Numbers written as text stay text (toolkit tools take them so), and float noise is cleaned.
    assert got["set"] == ["15000", "0.3", 15000, 15000, "4/0", True]
    assert got["options"] == [{"value": False, "label": "no"}, {"value": True, "label": "yes"},
                              {"value": "1/0", "label": "1/0"}, {"value": "0.25", "label": "25%"}]
    assert got["same"] == [True, False, True, True, False]
    assert "a.b.c" in got["missing"]
    # SIZED never hides a warning the tool gave; a headline's own word goes with its own state only.
    assert got["head"] == [{"state": "sized", "word": "SIZED"}, {"state": "fail", "word": "FAIL"},
                           {"state": "marginal", "word": "MARGINAL"}, {"state": "pass", "word": "CANDIDATE"},
                           {"state": "none", "word": "NOT CHECKED"}, {"state": "hold", "word": "HOLD"},
                           {"state": "fail", "word": "FAIL"}, {"state": "none", "word": "NOT CHECKED"}, {"state": "hold", "word": "HOLD"}]
    # The big answer is never softer than the tool's worst check; a scene softens one named check only with a reason.
    assert got["floor"] == [{"state": "hold", "word": "MANAGED ONLY"}, {"state": "fail", "word": "FAIL"}]


def test_a_display_rounding_of_a_tool_figure_is_not_an_invented_number():
    raw = {"160.192307692308", "42000", "2.5"}
    assert _rounds_to("160.19", raw) and _rounds_to("160.2", raw) and _rounds_to("160", raw)
    assert _rounds_to("42,000", raw) and _rounds_to("2", raw)  # 2.5 to even
    assert not _rounds_to("160.18", raw) and not _rounds_to("160.3", raw) and not _rounds_to("161", raw)


def test_the_kit_carries_the_knob_and_sweep_extras_scenes_ask_for():
    instrument = (SITE / "kit" / "instrument.js").read_text(encoding="utf-8")
    css = (SITE / "site.css").read_text(encoding="utf-8")
    for piece in ("knob-switch", "knob-stops", "PageUp", "sweep.band", "sweep.limitUnit", "function axisTicks",
                  "headlineState(head, frame.result, scene)", "dock.update(head, st, word)", "--chars:", "tabletDown",
                  "function sizeBox", "ROW_WORD", "band-word-checking", "sweep.title", "sweep.unitOne",
                  "scene.views", "overlaps(strip.chart)", "No corner is clear", "limit-stepped", "stage-failed",
                  "sceneFailed(null)", "scene.scale", "knobLabelClashes", "function fitTicks", "function fitSpare",
                  "smallText(off.sheet)", "smallText(strip.chart)", "the printed sheet's picture", "scene.textFloor",
                  "dataset.minText", "const sideWidth"):
        assert piece in instrument, piece
    assert 'kind: "squeezed"' in (SITE / "kit" / "stage.js").read_text(encoding="utf-8")
    for piece in (".st-chip.st-sized", ".inst-answer.st-sized", ".inst-dock.st-sized", ".band-word-sized",
                  ".sys-dc .xs-ins.w-pos", ".sys-dc .xs-ins.w-neg", "var(--chars", ".band-checking-hatch"):
        assert piece in css, piece


def test_python_starts_before_the_page_knows_its_card_and_the_home_page_warms_it_once():
    worker = (SITE / "worker.mjs").read_text(encoding="utf-8")
    site = (SITE / "site.js").read_text(encoding="utf-8")
    live = (SITE / "kit" / "live.js").read_text(encoding="utf-8")
    # The worker starts Python as its script loads; the page starts the worker before its data arrives and
    # hands it on only for the same deploy.
    assert "let python = loadPyodide();" in worker and "await (python ??= loadPyodide())" in worker
    assert "takeEarly(manifest.assets)" in site and "worker.terminate()" in site
    # One that failed before the page was listening is replaced, so the page can say why it has no calculator.
    assert "earlyFailed = true" in site and "assets === ownStamp && !earlyFailed" in site
    assert "worker: early = null" in live and "worker ??= new Worker(" in live
    # The home page knows the one pinned Pyodide folder from the build, and fetches the same core files
    # sw.js keeps, plus this deploy's calculators.
    manifest = json.loads((SITE / "py" / "manifest.json").read_text(encoding="utf-8"))
    base = re.search(r"https://cdn\.jsdelivr\.net/pyodide/v[^/]+/full/", worker).group(0)
    assert manifest["pyodide"] == base
    sw = (SITE / "sw.js").read_text(encoding="utf-8")
    core = re.findall(r'\["([^"]+)", \d+\]', re.search(r"core: \[(.*?)\]\]", sw, re.DOTALL).group(0))
    got = _home_js(manifest={k: manifest[k] for k in ("pyodide", "bundle", "assets")},
                   nets=[None, {"saveData": True}, {"effectiveType": "2g"}, {"effectiveType": "slow-2g"},
                         {"effectiveType": "4g", "saveData": False}])["warmed"]
    plain, save, two, slow, four = got
    assert save["urls"] == two["urls"] == slow["urls"] == []
    assert plain["urls"] == four["urls"]
    assert [u[len(base):] for u in plain["urls"] if u.startswith(base)] == core
    assert plain["urls"][len(core):] == [f"py/fieldcraft.zip?v={manifest['bundle']}", f"py/bridge.py?v={manifest['bundle']}",
                                         f"worker.mjs?v={manifest['assets']}"]
    assert set(plain["rel"]) == {"prefetch"} and plain["cors"][:len(core)] == ["anonymous"] * len(core)
    assert plain["again"] == 0
    home = (SITE / "home.js").read_text(encoding="utf-8")
    assert "riser.settled.then(" in home and "onSettled()" in home


def test_ev_scene_wire_diameters_match_the_pack_tables():
    """The EV circuit scene copies THHN and bare diameters to draw its section at true relative size. The
    copy must stay the pack's own figures: any drift between them and tables.TABLES fails here."""
    from ohmni_calc import tables

    scene = (SITE / "scenes" / "ev-branch-circuit.js").read_text(encoding="utf-8")
    for name, table in (("THHN_IN", "thhn_diameter_in"), ("BARE_IN", "bare_diameter_in")):
        found = re.search(rf"const {name} = \{{(.*?)\}};", scene, re.DOTALL)
        assert found, f"{name} is no longer in the EV scene"
        copy = {size: float(value) for size, value in re.findall(r'"([^"]+)":\s*([\d.]+)', found.group(1))}
        assert copy, f"{name} has no sizes"
        # Every size the pack has a diameter for, so any size the tool returns is drawn true to size.
        assert set(copy) == set(tables.TABLES[table]["values"]), (name, sorted(set(tables.TABLES[table]["values"]) ^ set(copy)))
        for size, value in copy.items():
            assert value == float(tables.lookup(table, tables.norm_wire_size(size))), (name, size, value)


def test_the_strip_and_the_ways_out_fit_whatever_browser_sets_the_words():
    """Safari sets the same words a few pixels wider than Chrome (2026-12-25): the strip's key line ran to the
    edge and the bus card's last way out crossed the bus. Both are measured and fitted, never assumed."""
    instrument = (SITE / "kit" / "instrument.js").read_text(encoding="utf-8")
    assert instrument.count('cls: "limit-label", size: 12.5, max: W - m.l - 32') == 2
    assert "Math.max(...ys) * 1.12 : 0) || 1" in instrument  # every run at zero must not divide by zero
    scene = (SITE / "scenes" / "ess-interconnection.js").read_text(encoding="utf-8")
    assert "y += row + ((lines[k]" in scene and "W.row - over / (lines.length - 1)" in scene


def test_the_pages_have_an_icon_and_words_for_a_shared_link():
    assert (SITE / "icon.svg").is_file()
    for page in ("index.html", "card.html"):
        html = (SITE / page).read_text(encoding="utf-8")
        for piece in ('rel="icon" href="icon.svg"', 'property="og:title"', 'property="og:description"', 'name="description"'):
            assert piece in html, (page, piece)


def test_the_page_and_its_styles_turn_to_two_columns_at_the_same_widths():
    """The knobs, the drawing and the dock are placed by instrument.js; the columns by site.css."""
    js = (SITE / "kit" / "instrument.js").read_text(encoding="utf-8")
    css = (SITE / "site.css").read_text(encoding="utf-8")
    wide = int(re.search(r"const WIDE_FROM = (\d+);", js).group(1))
    tablet = re.search(r'const TABLET = "([^"]+)";', js).group(1)
    both = f"@media screen and (min-width: {wide}px), screen and {tablet} {{"
    assert f"{both}\n  .inst-body {{ grid-template-columns" in css
    assert f"{both} .inst-dock {{ display: none; }} }}" in css
