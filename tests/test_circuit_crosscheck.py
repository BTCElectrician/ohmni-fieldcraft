"""Fictional equipment callouts. Neither transcription establishes what should be built."""

import json
import subprocess
import sys
from copy import deepcopy
from pathlib import Path

import pytest

from ohmni_fieldcraft.services.print_checks import PrintReview, run_review
from ohmni_fieldcraft.services.tools import TOOLS, run

TOOL = "circuit-crosscheck"


@pytest.fixture
def study():
    return deepcopy(TOOLS[TOOL].example)


def _cli(*args):
    process = subprocess.run(
        [sys.executable, "-m", "ohmni_fieldcraft.cli.main", *args],
        capture_output=True,
        encoding="utf-8",
        timeout=15,
        check=True,
    )
    return json.loads(process.stdout)


def _agree(study):
    first, second = study["schedule"]["entries"]
    first["tag"], second["tag"] = second["tag"], first["tag"]
    first["positions"].reverse()


def _values(study):
    return run(TOOL, study).data["values"]


def test_cli_swapped_pairs_preserve_all_four_citations(tmp_path):
    study = _cli("tools", TOOL)["example"]
    path = tmp_path / "input.json"
    path.write_text(json.dumps(study), encoding="utf-8")
    result = _cli("calculate", TOOL, "--input", str(path), "--output-directory", str(tmp_path))
    files = {Path(name).name: Path(name) for name in result["artifact_refs"]}
    data = json.loads(files["result.json"].read_text(encoding="utf-8"))
    assert result["status"] == "completed" and data == result["data"]
    assert data["record"]["input_snapshot"] == study
    assert not data["record"]["engineering_use_approved"]
    assert data["values"]["pairs"] == [
        {"tag": "UH-1", "status": "swapped", "swapped_with": "UH-2"},
        {"tag": "UH-2", "status": "swapped", "swapped_with": "UH-1"},
    ]
    sheet = files["sheet.md"].read_text(encoding="utf-8")
    assert sheet == data["markdown"]
    assert "plan HP positions 1, 3, schedule HP positions 5, 7" in sheet
    for row in study["plan"]["entries"] + study["schedule"]["entries"]:
        assert row["source"]["locator"] in sheet.replace("\\", "")


def test_tag_order_and_position_order_do_not_matter(study):
    _agree(study)
    values = _values(study)
    assert values["disposition"] == "matches" and not values["source_conflicts"]


@pytest.mark.parametrize(
    "change", [{"panel_id": "HP-2"}, {"positions": [1, 9]}, {"positions": [1]}]
)
def test_panel_or_any_position_changes_break_the_match(study, change):
    _agree(study)
    study["plan"]["entries"][0].update(change)
    values = _values(study)
    assert [item["status"] for item in values["pairs"]] == ["different", "matches"]
    assert "UH-1" in values["source_conflicts"][0]


def test_unpaired_in_both_directions_even_if_addresses_agree(study):
    _agree(study)
    study["plan"]["entries"][0]["tag"] = "UH-01"
    values = _values(study)
    assert {item["tag"]: item["status"] for item in values["pairs"]} == {
        "UH-01": "plan_only",
        "UH-1": "schedule_only",
        "UH-2": "matches",
    }
    assert len(values["source_conflicts"]) == 2
    assert all("supplied" in reason for reason in values["source_conflicts"])


@pytest.mark.parametrize("side", ["plan", "schedule"])
def test_partial_overlap_is_a_collision_only_on_the_same_panel(study, side):
    _agree(study)
    row = study[side]["entries"][1]
    row["positions"] = [3, 5]
    values = _values(study)
    assert all(item["status"] == "collision" for item in values["pairs"])
    assert side.capitalize() in values["source_conflicts"][0]
    assert "plan HP positions" in values["source_conflicts"][1]
    row["panel_id"] = "HP-2"
    assert all(item["status"] != "collision" for item in _values(study)["pairs"])


@pytest.mark.parametrize(
    "change",
    [
        {"tag": " uh-2 "},
        {"tag": " SPARE 3"},
        {"tag": "space"},
        {"tag": "blank"},
        {"positions": []},
        {"positions": [1, 1]},
        {"positions": [1, False]},
        {"positions": [0]},
        {"positions": ["1-3"]},
        {"positions": [1.5]},
        {"source": {}},
        {"panel_id": "TBD"},
        {"tag": "?"},
        {"scope": "existing"},
    ],
)
def test_reject_ambiguous_or_unsupported_rows(study, change):
    study["plan"]["entries"][0].update(change)
    assert run(TOOL, study).status == "invalid_input"


@pytest.mark.parametrize("field", ["document", "sheet", "revision", "locator"])
def test_no_missing_evidence(study, field):
    study["schedule"]["entries"][1]["source"][field] = " unknown "
    assert run(TOOL, study).status == "invalid_input"


@pytest.mark.parametrize(
    "change", [{"scope": "existing"}, {"area_id": "Office"}, {"issue_id": "Bid 1"}]
)
def test_cross_scope_withholds_even_obvious_swap(study, change):
    study["schedule"].update(change)
    values = _values(study)
    assert values["disposition"] == "withheld" and values["reasons"]
    assert not values["pairs"] and not values["source_conflicts"]


def test_duplicate_locator_or_contradictory_sheet_revision_withholds(study):
    first, second = study["plan"]["entries"]
    first["source"]["revision"] = "1"
    assert _values(study)["disposition"] == "withheld"
    first["source"] = second["source"]
    assert _values(study)["disposition"] == "withheld"


@pytest.fixture
def review(study):
    sources = [
        row["source"].copy() for row in study["plan"]["entries"] + study["schedule"]["entries"]
    ]
    return {
        "sheets": [
            {
                "document": src["document"],
                "sheet": src["sheet"],
                "revision": src["revision"],
                "state": "current",
            }
            for src in sources[::2]
        ],
        "checks": [
            {
                "label": "Heaters",
                "calculator": TOOL,
                "basis": "printed",
                "sources": sources,
                "inputs": study,
                "recheck": "Reread callouts and schedule rows.",
            }
        ],
    }


@pytest.mark.parametrize("case", ["swapped", "existing", "wrong locator", "superseded", "matches"])
def test_grouped_holds_and_dependencies(review, study, case):
    check = review["checks"][0]
    if case == "existing":
        study["plan"]["scope"] = "existing"
    if case == "wrong locator":
        check["sources"][-1]["locator"] = "different row"
    if case == "superseded":
        review["sheets"][0]["revision"] = "3"
    if case == "matches":
        _agree(study)
    review["checks"].append({**check, "label": "Follow-up", "depends_on": ["Heaters"]})
    result = run_review(PrintReview.model_validate(review))
    first, second = result["checks"]
    assert not result["release_authorized"]
    if case == "matches":
        assert first["status"] == second["status"] == "completed"
    else:
        assert first["status"] == ("incomplete" if case == "existing" else "conflict")
        assert second["status"] == "incomplete" and second["result"] is None
        if case in ("wrong locator", "superseded"):
            assert first["result"] is None
        if case == "swapped":
            assert "swapped with UH-2" in first["reason"]
