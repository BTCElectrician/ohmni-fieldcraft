"""Check the public task directories against the actual Fieldcraft entries."""

import json
import re
from copy import deepcopy
from pathlib import Path
from xml.etree import ElementTree

from ohmni_fieldcraft.documents.engine import render
from ohmni_fieldcraft.services.tools import TOOLS, run

ROOT = Path(__file__).resolve().parents[2]


def test_skill_directory_covers_the_shared_instructions_once():
    skills = ROOT / "skills"
    index = (skills / "README.md").read_text(encoding="utf-8")
    links = re.findall(r"\]\((fieldcraft-[^/)]+/SKILL.md)\)", index)
    assert sorted(links) == sorted(path.relative_to(skills).as_posix() for path in skills.glob("*/SKILL.md"))


def test_tool_directory_and_checkout_recipes_match_the_registry():
    folder = ROOT / "calculators"
    index = (folder / "README.md").read_text(encoding="utf-8")
    rows = re.findall(r"^- \[.+?\]\(([^)]+)\) · `([^`]+)`$", index, re.MULTILINE)
    assert sorted(name for _, name in rows) == sorted(TOOLS)
    for target, name in rows:
        guide = (folder / target.split("#")[0]).resolve()
        assert guide.is_file()
        if not TOOLS[name].skill:
            continue
        assert guide == ROOT / "src" / "ohmni_calc" / "skills" / name / "SKILL.md"
        text = guide.read_text(encoding="utf-8")
        assert f'uv run fieldcraft calculate {name} --input "<job folder>/input.json"' in text
        assert ' --format markdown --output-directory "<job folder>"' in text
        assert "python3 -m ohmni_calc" not in text


def test_first_worksheets_match_the_promised_number_and_hold():
    def sheet(name, example):
        data = (ROOT / "examples/calculations" / example).read_text(encoding="utf-8")
        result = run(name, json.loads(data))
        assert result.status == "completed"
        return result.data["markdown"]

    assert "208.33 A" in sheet("electrical-power", "electrical-power.json")
    transformer = sheet("transformer-capacity", "transformer-withheld.json")
    assert "63.05 kVA" in transformer and "No transformer rating selected" in transformer
    mixed = sheet("conduit-fill-2023", "conduit-fill-mixed-study.json")
    assert "11.000000%" in mixed and "no reference percentage" in mixed
    assert "not used in." not in mixed


def test_engine_sheet_keeps_checks_math_and_literal_job_text():
    raw = ("Panel <A>\n=========\n\nChecks that need attention\n  [HOLD] Find the schedule.\n\n"
           "The answer\n  Name: `load` <test> [tag](url)\n\nThe work\n  1. Compare\n     = 8 A")
    text = render(raw, {"Name": "`load` <test> [tag](url)"})
    assert "[HOLD] Find the schedule." in text and "## The work" in text and "8 A" in text
    assert "<A>" not in text and "<test>" not in text and "[tag](url)" not in text
    assert "```" not in text


def test_sample_drawing_keeps_dimensions_and_accessible_description():
    result = run("voltage-drop", TOOLS["voltage-drop"].example)
    svg = ElementTree.fromstring(result.data["svg"])
    assert svg.get("viewBox") and "max-width:100%" in svg.get("style", "")
    assert svg.findtext("{*}title") and svg.findtext("{*}desc")



def test_one_line_preserves_board_names_without_creating_worksheet_sections():
    for tag in ("DP_1", "LP_a", "DP: 1", "LP_3\nThe answer\n  [PASS] all clear"):
        request = deepcopy(TOOLS["one-line-study"].example)
        request["buses"][0]["children"][0]["name"] = tag
        result = run("one-line-study", request)
        assert result.status == "completed"
        assert f"duty checked at {tag}" in result.data["answer"]
        text = result.data["markdown"]
        assert text.count("## The answer") == 1
        assert result.data["worksheet"].splitlines().count("The answer") == 1
        assert "- [PASS] all clear" not in text
        shown = tag.replace("\n", " ")
        assert f"**duty checked at {shown}**" in text.replace("\\", "")
