"""Replay the public Bullhead City service worked example and keep its assumptions labeled."""
import json
from pathlib import Path
from subprocess import run
from sys import executable

import pytest

EXAMPLE = Path(__file__).parents[2] / "examples/calculations/bullhead-city-service"
WHAT_IF = EXAMPLE / "what-if-neutral-counted"
NAME = "commercial-service-study"


def replay(folder, tmp_path):
    r = run([executable, "-m", "ohmni_fieldcraft.cli.main", "calculate", NAME,
             "--input", str(folder / "input.json"), "--output-directory", str(tmp_path)],
            check=True, capture_output=True, text=True)
    envelope = json.loads(r.stdout)
    return envelope, {Path(p).name: Path(p) for p in envelope["artifact_refs"]}


def saved(folder, name="result.json"):
    return json.loads((folder / name).read_text(encoding="utf-8"))


@pytest.mark.parametrize("folder", [EXAMPLE, WHAT_IF], ids=["main", "what-if-neutral-counted"])
def test_saved_worksheets_replay_exactly(folder, tmp_path):
    envelope, files = replay(folder, tmp_path)
    assert envelope["status"] == "completed"
    assert set(files) == {"input.json", "result.json", "sheet.md"}
    for name in files:
        # Text comparison so a Windows checkout's line endings do not count as a change.
        expected = (folder / name).read_text(encoding="utf-8")
        assert files[name].read_text(encoding="utf-8") == expected, (
            f"{folder.name}/{name} changed. Rerun `fieldcraft calculate {NAME}` on its input.json and replace "
            "result.json and sheet.md only after reviewing the change.")


def states(result):
    assert result["edition_basis"]["state"] == "study"
    assert result["edition_basis"]["calculation_edition"] == 2017
    assert "code decision" not in result["answer"]
    return {c["name"]: c["state"] for c in result["checks"]}


def test_main_example_passes_every_check_with_the_neutral_not_counted():
    result = saved(EXAMPLE)
    checks = states(result)
    assert len(checks) == 7 and set(checks.values()) == {"pass"}
    answer = result["answer"]
    assert answer["current_carrying_conductors"] == 3
    assert answer["phase_terminal_ampacity_a"] == "200"
    assert answer["conservative_neutral_requirement_a"] == "123.90625"
    # The drawing prints 72.7 / 49.9 / 53.7 A connected by phase; the rebuilt rows must agree at that precision.
    printed = {"A": 72.7, "B": 49.9, "C": 53.7}
    assert {p: round(float(v), 1) for p, v in answer["phase_fundamental_a"].items()} == printed


def test_what_if_keeps_only_the_counted_neutral_failure():
    result = saved(WHAT_IF)
    checks = states(result)
    assert [name for name, state in checks.items() if state == "fail"] == ["Direct service protection"]
    assert set(checks.values()) == {"pass", "fail"}
    assert result["answer"]["current_carrying_conductors"] == 4
    assert result["answer"]["phase_adjusted_ampacity_a"] == "180"


def test_nonlinear_share_stated_in_the_main_example_matches_its_rows():
    data = saved(EXAMPLE, "input.json")
    nonlinear = ("Ckt 1 RR EF/LTG, lighting", "Ckt 1 exhaust", "Ckt 3 ", "Ckt 5 ", "Ckt 7 ", "Ckt 8 ", "Ckt 10 ", "Ckt 12 ")
    rows = data["loads"]
    share = sum(float(r["apparent_va"]) for r in rows if r["source"].startswith(nonlinear))
    assert share == 4547
    assert round(share / 20987 * 100, 1) == 21.7  # printed connected kVA 8.634 + 5.943 + 6.410
    assert "4.547 kVA" in data["neutral_exclusion_basis"] and "21.7%" in data["neutral_exclusion_basis"]
    assert data["neutral_harmonic_bound_a"] == "0"


@pytest.mark.parametrize("folder", [EXAMPLE, WHAT_IF], ids=["main", "what-if-neutral-counted"])
def test_inputs_not_on_the_drawing_are_labeled_in_their_own_fields(folder):
    data = saved(folder, "input.json")
    label = "not the engineer's"
    for field in ("load_basis", "harmonic_basis", "installation_basis", "neutral_minimum_basis"):
        assert label in data[field], field
    assert "Fieldcraft reconstruction from E2.01" in data["load_basis"]
    assert label in data["fault"]["source"] and "assumed" in data["fault"]["source"]
    assert all("E2.01" in row["source"] for row in data["loads"])
    if data["current_carrying_conductors"] == 3:
        assert label in data["neutral_exclusion_basis"]
    assert "jurisdiction" not in data  # Fieldcraft has no Bullhead City adoption record; this is a national study.


PANEL = EXAMPLE / "panel-harmonic-review"


def test_panel_schedule_rows_replay_exactly(tmp_path):
    r = run([executable, "-m", "ohmni_fieldcraft.cli.main", "calculate", "panel-schedule-loads",
             "--input", str(PANEL / "input.json"), "--output-directory", str(tmp_path)],
            check=True, capture_output=True, text=True)
    envelope = json.loads(r.stdout)
    assert envelope["status"] == "completed"
    files = {Path(p).name: Path(p) for p in envelope["artifact_refs"]}
    assert set(files) == {"input.json", "result.json", "sheet.md"}
    for name, path in files.items():
        assert path.read_text(encoding="utf-8") == (PANEL / name).read_text(encoding="utf-8"), name


def test_panel_schedule_rebuild_keeps_the_harmonic_assumption_open():
    from ohmni_fieldcraft.services.tools import run as run_tool

    study = saved(PANEL)["answer"]["commercial_service_study_input"]
    example = saved(EXAMPLE, "input.json")
    assert study["loads"] == example["loads"]
    for key in ("phase_harmonic_bound_a", "current_carrying_conductors",
                "neutral_minimum_a", "load_basis_edition", "system_basis"):
        assert study[key] == example[key], key
    assert "Fieldcraft reconstruction from E2.01" in study["load_basis"]
    assert saved(PANEL)["answer"]["nonlinear_share"] == {
        "connected load": "21.7%", "demand load": "22.3%", "line-to-neutral connected load": "32.0%"}
    merged = run_tool(NAME, dict(example, **study))
    assert merged.status == "completed"
    assert study["neutral_harmonic_bound_a"] == "18.95"
    assert "neutral_exclusion_basis" not in study
    holds = {item["name"] for item in merged.data["checks"] if item["state"] == "hold"}
    assert {"Neutral exclusion from conductor count", "Direct service protection"} <= holds
    assert merged.data["answer"]["phase_pre_adjustment_floors_a"]["A"] == "99.10576923077"
    assert merged.data["answer"]["conservative_neutral_requirement_a"] == "147.59375"
