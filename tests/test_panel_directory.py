"""Synthetic panel transcriptions, including one last-board omission control."""

import json
import subprocess
import sys
from copy import deepcopy
from pathlib import Path

import pytest

from ohmni_fieldcraft.services.print_checks import PrintReview, run_review
from ohmni_fieldcraft.services.tools import TOOLS, run

TOOL = "panel-directory"


@pytest.fixture
def study():
    return deepcopy(TOOLS[TOOL].example)


def _values(study):
    result = run(TOOL, study)
    assert result.status == "completed", result
    return result.data["values"]


def _cli(*args, code=0):
    process = subprocess.run(
        [sys.executable, "-m", "ohmni_fieldcraft.cli.main", *args],
        check=False,
        capture_output=True,
        encoding="utf-8",
        timeout=15,
    )
    assert process.returncode == code, process.stdout + process.stderr
    return json.loads(process.stdout)


def test_cli_saves_recheck_and_every_source(tmp_path, study):
    assert _cli("tools", TOOL)["example"] == study
    path = tmp_path / "panels.json"
    path.write_text(json.dumps(study), encoding="utf-8")
    result = _cli("calculate", TOOL, "--input", str(path), "--output-directory", str(tmp_path))
    files = {Path(name).name: Path(name) for name in result["artifact_refs"]}
    data = json.loads(files["result.json"].read_text(encoding="utf-8"))
    assert data["record"]["input_snapshot"] == study
    assert not data["record"]["engineering_use_approved"]
    assert data["values"]["repeated_descriptions"] == [
        {"panel_id": "A1", "description": "Bedroom", "positions": [13, 15]}
    ]
    sheet = files["sheet.md"].read_text(encoding="utf-8")
    assert sheet == data["markdown"]
    assert "Type A headers" in sheet and "A1 schedule" in sheet and "A2 schedule" in sheet
    assert (
        "Position 15 loaded with no destination" in sheet and "Repeats can be legitimate" in sheet
    )
    assert "| 15 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |" in sheet


def test_five_blanks_and_then_a_missing_final_cell_and_panel(study):
    ids = [f"B{i}" for i in range(1, 35)]
    blanks = ["B2", "B8", "B17", "B25", "B34"]
    study["roster"]["panel_ids"] = ids
    panels = study["readings"]["panels"] = []
    for name in ids:
        panels.append(
            {
                "panel_id": name,
                "source": {**study["roster"]["source"], "locator": name},
                "cells": [[15, "loaded", "" if name in blanks else "East"], [13, "loaded", "West"]],
            }
        )
    values = _values(study)
    row = values["by_position"][1]
    assert row["loaded_blank"] == blanks and len(row["named"]) == 29 and not row["omitted"]
    assert not values["repeated_descriptions"]
    assert "(5)" in values["reasons"][0] and "B34" in values["reasons"][0]
    panels[-1]["cells"].pop(0)
    values = _values(study)
    row = values["by_position"][1]
    assert row["loaded_blank"] == blanks[:-1] and row["omitted"] == ["B34"]
    assert not values["missing_panels"]
    panels.pop()
    values = _values(study)
    assert values["missing_panels"] == ["B34"]
    assert all(row["omitted"] == ["B34"] for row in values["by_position"])


def _clear(study):
    for panel in study["readings"]["panels"]:
        panel["cells"][1] = [15, "loaded", "Office"]


@pytest.mark.parametrize("state", ["spare", "unused", "continuation", "unknown", "unreadable"])
def test_excluded_and_ambiguous_rows_are_not_loaded_blanks(study, state):
    _clear(study)
    study["readings"]["panels"][1]["cells"][1] = [15, state, ""]
    values = _values(study)
    row = values["by_position"][1]
    assert row[state] == ["A2"] and not row["loaded_blank"]
    assert (values["disposition"] == "withheld") == (state in {"unknown", "unreadable"})


@pytest.mark.parametrize("text", ["TBD", "?", "SPARE", "UNREADABLE"])
def test_placeholders_do_not_count_as_a_known_destination(study, text):
    _clear(study)
    study["readings"]["panels"][1]["cells"][1][2] = text
    values = _values(study)
    assert values["by_position"][1]["unknown"] == ["A2"]
    assert values["disposition"] == "withheld"


def test_repeats_only_within_one_panel_preserve_labels(study):
    _clear(study)
    assert _values(study)["disposition"] == "checked"
    study["readings"]["panels"][0]["cells"][1][2] = "  BEDRoom "
    values = _values(study)
    assert values["disposition"] == "withheld"
    assert len(values["repeated_descriptions"]) == 1
    assert not values["by_position"][1]["loaded_blank"]


def test_coverage_needs_exact_panel_and_position_ids(study):
    _clear(study)
    first, last = study["readings"]["panels"]
    first["cells"][1][0] = 17
    last["panel_id"] = "A02"
    values = _values(study)
    assert values["missing_panels"] == ["A2"] and values["unexpected_panels"] == ["A02"]
    assert values["by_position"][1]["omitted"] == ["A1", "A2"]
    assert any("17" in reason for reason in values["reasons"])


@pytest.mark.parametrize("case", ["scope_id", "issue_id", "independence", "locator", "revision"])
def test_basis_mismatch_withholds_even_an_obvious_blank(study, case):
    if case == "independence":
        study["roster"]["independent_confirmed"] = False
    elif case in {"locator", "revision"}:
        first, last = study["readings"]["panels"]
        first["source"][case] = "1" if case == "revision" else last["source"][case]
    else:
        study["readings"][case] = "Other"
    values = _values(study)
    assert values["disposition"] == "withheld" and values["reasons"]
    assert not values["by_position"] and not values["repeated_descriptions"]


@pytest.mark.parametrize(
    "cell",
    [
        [13, "loaded", ""],
        [True, "loaded", ""],
        [0, "loaded", ""],
        ["15", "spare", ""],
        [15, "loaded"],
        [15, "loaded", None],
        [15, "maybe", ""],
        [15, "loaded", "A\n# X"],
    ],
)
def test_invalid_or_duplicate_cell_never_replaces_an_address(study, cell):
    study["readings"]["panels"][0]["cells"][1] = cell
    assert run(TOOL, study).status == "invalid_input"


@pytest.mark.parametrize("case", ["roster", "panels", "positions", "revision", "independence"])
def test_bad_roster_or_ambiguous_readings_rejected(study, case):
    if case == "roster":
        study["roster"]["panel_ids"].append(" a2 ")
    if case == "panels":
        study["readings"]["panels"][1]["panel_id"] = "a1"
    if case == "positions":
        study["roster"]["positions"].append(15)
    if case == "revision":
        study["roster"]["source"]["revision"] = "?"
    if case == "independence":
        study["roster"]["independent_confirmed"] = "true"
    assert run(TOOL, study).status == "invalid_input"


@pytest.fixture
def review(study):
    sources = [study["roster"]["source"], *(p["source"] for p in study["readings"]["panels"])]
    check = {
        "label": "Rooms",
        "calculator": TOOL,
        "basis": "printed",
        "inputs": study,
        "recheck": "Checked position columns and ties.",
        "sources": deepcopy(sources),
    }
    return {
        "sheets": [
            {"document": "Practice.pdf", "sheet": "E6", "revision": "2", "state": "current"}
        ],
        "checks": [check, {**check, "label": "Follow-up", "depends_on": ["Rooms"]}],
    }


def test_grouped_cli_keeps_both_questions_and_blocks_dependent_check(tmp_path, review):
    path = tmp_path / "checks.json"
    path.write_text(json.dumps(review), encoding="utf-8")
    result = _cli("review", "--input", str(path), code=3)
    first, second = result["checks"]
    assert first["status"] == second["status"] == "incomplete"
    assert "Bedroom" in first["reason"] and "Position 15" in first["reason"]
    assert second["result"] is None and not result["release_authorized"]


@pytest.mark.parametrize("case", ["roster", "panel", "superseded", "missing", "repeat", "clean"])
def test_citations_and_coverage_hold_in_grouped_review(study, review, case):
    _clear(study)
    check = review["checks"][0]
    if case in {"roster", "panel"}:
        check["sources"].pop(0 if case == "roster" else -1)
    if case == "superseded":
        review["sheets"][0]["revision"] = "3"
    if case == "missing":
        study["readings"]["panels"].pop()
    if case == "repeat":
        study["readings"]["panels"][1]["cells"][1][2] = "Bedroom"
    result = run_review(PrintReview.model_validate(review))
    first, second = result["checks"]
    assert not result["release_authorized"]
    if case == "clean":
        assert first["status"] == second["status"] == "completed"
    else:
        if case in {"missing", "repeat"}:
            assert first["status"] == "incomplete" and first["result"]
        else:
            assert first["status"] == "conflict" and first["result"] is None
        assert second["status"] == "incomplete" and second["result"] is None


def test_grouped_review_requires_every_roster_sheet_and_exact_locator(study, review):
    _clear(study)
    extra = {**study["roster"]["source"], "sheet": "E7", "locator": "Type A continuation"}
    study["roster"]["source"] = [study["roster"]["source"], extra]
    check = review["checks"][0]
    assert run_review(PrintReview.model_validate(review))["status"] == "conflict"
    check["sources"].append(extra)
    assert run_review(PrintReview.model_validate(review))["status"] == "incomplete"
    review["sheets"].append({**review["sheets"][0], "sheet": "E7"})
    assert run_review(PrintReview.model_validate(review))["status"] == "completed"


@pytest.mark.parametrize("gap", ["sheets", "recheck"])
def test_caller_confirmation_cannot_replace_review_of_printed_rows(study, review, gap):
    _clear(study)
    check = review["checks"][0]
    check["basis"] = "confirmed"
    if gap == "sheets":
        review["sheets"] = []
    else:
        del check["recheck"]
    result = run_review(PrintReview.model_validate(review))
    assert result["status"] == "incomplete" and result["checks"][0]["result"] is None
