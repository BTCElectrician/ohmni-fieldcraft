"""The spell book website runs the repository's own calculators; its built files must match them."""

import copy
import importlib.util
import io
import json
import re
import zipfile
from pathlib import Path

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
