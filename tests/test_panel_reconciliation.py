"""Fictional panel summaries with deliberately inconsistent printed totals."""

import json
import subprocess
import sys
from copy import deepcopy
from decimal import Inexact, Rounded, localcontext
from pathlib import Path

import pytest

from ohmni_fieldcraft.services.tools import TOOLS, run

TOOL = "panel-reconciliation"


@pytest.fixture
def study():
    return deepcopy(TOOLS[TOOL].example)


def cli(*args, code=0):
    result = subprocess.run(
        [sys.executable, "-m", "ohmni_fieldcraft.cli.main", *args],
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True, encoding="utf-8", timeout=15, check=False,
    )
    assert result.returncode == code, (result.stderr, result.stdout)
    return json.loads(result.stdout)


def test_cli_example_to_paired_worksheet(tmp_path):
    study = cli("tools", TOOL)["example"]
    path = tmp_path / "study.json"
    path.write_text(json.dumps(study), encoding="utf-8")
    output = cli("calculate", TOOL, "--input", str(path), "--output-directory", str(tmp_path))
    assert output["status"] == "completed"
    files = {Path(p).name: Path(p) for p in output["artifact_refs"]}
    assert json.loads(files["input.json"].read_text(encoding="utf-8")) == study
    data = json.loads(files["result.json"].read_text(encoding="utf-8"))
    assert data == output["data"]
    assert data["record"]["input_snapshot"] == study
    assert data["record"]["engineering_use_approved"] is False
    values = data["values"]
    first, second = values["panels"]
    assert first["connected"] == {
        "category_sum_va": "14400", "printed_total_va": "14760", "gap_va": "360", "matches": False,
    }
    assert first["demand"] == {
        "category_sum_va": "14000", "printed_total_va": "14360", "gap_va": "360", "matches": False,
    }
    assert second["demand"]["matches"] and second["connected"]["gap_va"] == "360"
    assert values["repeated_gaps"] == [
        {"column": "connected", "gap_va": "360", "panel_ids": ["LP-1", "LP-2"]},
    ]
    assert len(values["source_conflicts"]) == 3
    sheet = files["sheet.md"].read_text(encoding="utf-8")
    assert sheet == data["markdown"]
    assert "Connected **+360 VA**" in sheet and "720 VA" not in sheet
    assert "Do not add them" in sheet and "cannot verify the drawing" in sheet
    for panel in study["panels"]:
        for row in [*panel["categories"], panel["printed_total"]]:
            assert row["source_ref"] in sheet.replace("\\", "")


@pytest.fixture
def review(study):
    issue = {"document": "Practice.pdf", "sheet": "E-601", "revision": "2"}
    sources = [
        {**issue, "locator": f"{panel} {row}"}
        for panel in ("LP-1", "LP-2") for row in ("Lighting", "Receptacles", "Total")
    ]
    return {
        "sheets": [{**issue, "state": "current"}],
        "checks": [{
            "label": "Lighting panels", "calculator": TOOL, "basis": "printed",
            "sources": sources, "inputs": study, "recheck": "Reread both VA columns and totals.",
        }],
    }


def test_print_review_keeps_mismatches_visible_and_retains_the_arithmetic(tmp_path, study, review):
    path = tmp_path / "review.json"
    path.write_text(json.dumps(review), encoding="utf-8")
    result = cli("review", "--input", str(path), code=4)
    check = result["checks"][0]
    assert result["status"] == check["status"] == "conflict"
    assert not result["release_authorized"]
    assert "LP-1 demand" in check["reason"] and "LP-2 connected" in check["reason"]
    assert check["result"]["data"]["values"]["panels"][0]["demand"]["gap_va"] == "360"

    # Control: exact agreement is still only an arithmetic comparison.
    study["panels"][0]["printed_total"].update(connected_va="14400", demand_va="14000")
    study["panels"][1]["printed_total"]["connected_va"] = "4800"
    path.write_text(json.dumps(review), encoding="utf-8")
    result = cli("review", "--input", str(path))
    assert result["status"] == "completed" and not result["release_authorized"]
    data = result["checks"][0]["result"]["data"]
    assert not data["values"]["source_conflicts"] and not data["values"]["repeated_gaps"]
    assert "Both columns agree" in data["markdown"] and "no approval" in data["markdown"]


@pytest.mark.parametrize("total", [True, False])
def test_wrong_issue_stops_review_before_arithmetic(tmp_path, study, review, total):
    panel = study["panels"][0]
    row = panel["printed_total"] if total else panel["categories"][0]
    row["source_ref"] = row["source_ref"].replace("Rev 2", "Rev 1")
    path = tmp_path / "review.json"
    path.write_text(json.dumps(review), encoding="utf-8")
    result = cli("review", "--input", str(path), code=4)
    check = result["checks"][0]
    assert check["status"] == "conflict" and check["result"] is None
    assert "LP-1" in check["reason"] and "source" in check["reason"]


def test_same_absolute_difference_is_not_a_repeat_across_signs_or_columns(study):
    first, second = study["panels"]
    first["printed_total"]["demand_va"] = "13640.00"
    second["printed_total"].update(connected_va="4440", demand_va="4840.0")
    data = run(TOOL, study).data
    assert data["values"]["repeated_gaps"] == [
        {"column": "demand", "gap_va": "-360", "panel_ids": ["LP-1", "LP-2"]},
    ]
    assert data["values"]["panels"][1]["connected"]["gap_va"] == "-360"
    assert "Demand **-360 VA**" in data["markdown"]


def test_last_digit_and_zero_demand_survive_host_decimal_settings(study):
    panel = study["panels"][0]
    study["panels"] = [panel]
    largest = "999999999999.999999999999"
    step = "0.000000000001"
    panel["categories"][0].update(connected_va=largest, demand_va="0")
    panel["categories"][1].update(connected_va=step, demand_va="0")
    panel["printed_total"].update(connected_va=largest, demand_va=step)
    with localcontext() as context:
        context.prec, context.Emin, context.Emax = 3, -4, 4
        context.traps[Inexact] = context.traps[Rounded] = True
        data = run(TOOL, study).data
    result = data["values"]["panels"][0]
    assert result["connected"]["category_sum_va"] == "1000000000000.000000000000"
    assert result["connected"]["gap_va"] == "-" + step
    assert result["demand"]["gap_va"] == step
    assert data["values"]["repeated_gaps"] == []
    assert "**-0.000000000001**" in data["markdown"]


@pytest.mark.parametrize("bad", ["", "NaN", "Infinity", "0.0000000000001", "2e2", "-1", "2 kVA",
                                 None, True, 1, 0.2, float("nan")])
def test_reject_unknown_or_ambiguous_quantities(study, bad):
    study["panels"][0]["categories"][0]["connected_va"] = bad
    result = run(TOOL, study)
    assert result.status == "invalid_input" and not result.data


@pytest.mark.parametrize(("item", "change"), [
    ("study", {"scenario_id": "   "}),
    ("panel", {"panel_id": " lp-2 "}),
    ("panel", {"categories": []}),
    ("category", {"category_id": " RECEPTACLES "}),
    ("category", {"source_ref": "   "}),
    ("category", {"demand_factor": "0.8"}),
    ("total", {"source_ref": "TBD"}),
    ("total", {"demand_va": "NaN"}),
])
def test_bad_transcription_stops_before_a_cli_worksheet(tmp_path, study, item, change):
    panel = study["panels"][0]
    records = {"study": study, "panel": panel, "category": panel["categories"][0],
               "total": panel["printed_total"]}
    records[item].update(change)
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(study), encoding="utf-8")
    result = cli("calculate", TOOL, "--input", str(path), "--output-directory", str(tmp_path), code=2)
    assert result["status"] == "invalid_input" and not result["artifact_refs"]
    assert result["questions"] and not result["data"]


@pytest.mark.parametrize("field", ["source_ref", "connected_va", "demand_va"])
@pytest.mark.parametrize("total", [True, False])
def test_neither_column_nor_source_can_be_filled_in(study, field, total):
    panel = study["panels"][0]
    row = panel["printed_total"] if total else panel["categories"][0]
    del row[field]
    assert run(TOOL, study).status == "invalid_input"
