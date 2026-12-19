"""The spell book website runs the repository's own calculators; its built files must match them."""

import copy
import importlib.util
import io
import json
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
    card = next(card for card in _cards() if card["number"] == "02")
    inputs = copy.deepcopy(_manifest()["inputs"][card["number"]])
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
    tool = _manifest()["tools"][card["tool"]]
    groups.append(got["second"])
    outcome = _run(tool["kind"], card["tool"], inputs)
    assert outcome["ok"], outcome
