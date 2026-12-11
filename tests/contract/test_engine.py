"""Fieldcraft runs the calc engine through its one tool registry and CLI."""

import json
from pathlib import Path

import pytest

import ohmni_calc
from ohmni_fieldcraft.services.engine import engine_skill
from ohmni_fieldcraft.services.tools import TOOLS, run

ENGINE = sorted(ohmni_calc.REGISTRY)
RETIRED = ["box-fill-count", "box-fill-mixed-2023", "equipment-grounding-2023"]


def test_every_engine_calculator_is_registered_once_under_its_own_name():
    for name in ENGINE:
        assert TOOLS[name].input_model.__name__ == "EngineRequest"
    for name in RETIRED:
        assert name not in TOOLS
    # The ten shared topics run the engine; kept Fieldcraft tools that take a supplied value were renamed.
    for name in ["voltage-drop", "box-fill", "conduit-fill", "fault-current", "transformer", "power",
                 "grounding", "pulling-tension", "wire-derating", "continuous-load", "load-study",
                 "commercial-service-study"]:
        assert name in ENGINE
    assert {"voltage-drop-given-impedance", "conduit-fill-picture"} <= set(TOOLS)


@pytest.mark.parametrize("name", ENGINE)
def test_engine_example_runs_and_keeps_the_unchecked_table_warning(name):
    tool = TOOLS[name]
    result = run(name, tool.example)
    assert result.status == "completed", result.explanation
    data = result.data
    assert data["calculator"] == name and data["answer"]
    assert data["record"]["input_snapshot"] == tool.example
    assert "c40c6b1" in data["record"]["engine_source"]
    if data["edition_basis"]["state"] == "edition_independent":
        assert data["code_basis"] == "Edition-independent calculation"
    else:
        edition = ohmni_calc.REGISTRY[name].get("method_edition") or 2023
        assert f"NEC {edition}" in data["code_basis"]
    assert set(data["unverified_tables"]).isdisjoint(data["machine_checked_tables"])
    if data["unverified_tables"]:
        assert "TABLE VALUES NOT YET CHECKED" in data["worksheet"]
    for words in data["machine_checked_tables"].values():
        assert "checked against the printed" in words.lower() or words.startswith("Compared with the published")
        assert "machine" not in words.lower() and "person" not in words.lower()
    if data["machine_checked_tables"]:
        assert "Checked against the printed" in data["worksheet"] or "checked against the printed" in data["worksheet"]
        assert "machine reader" not in data["worksheet"] and "by a person" not in data["worksheet"]
    assert data["worksheet"] in data["markdown"]
    described = tool.describe(name)
    assert Path(described["ask_from"]) == engine_skill(name) and engine_skill(name).is_file()


def test_engine_refusal_comes_back_as_a_fieldcraft_error_not_a_traceback():
    request = dict(TOOLS["conduit-fill"].example, tradesize="2")
    result = run("conduit-fill", request)
    assert result.status == "invalid_input"
    assert "tradesize" in result.explanation and "Nothing was calculated" in result.explanation


def test_prior_saved_engine_result_loads_without_rule_evidence():
    tool = TOOLS["commercial-service-study"]
    saved = run("commercial-service-study", tool.example).data
    del saved["edition_rule_evidence"]
    assert tool.output_model.model_validate(saved).edition_rule_evidence == {}


def test_box_fill_named_2017_jurisdiction_uses_the_single_2017_count():
    tool = TOOLS["box-fill"]
    data = run("box-fill", dict(tool.example, jurisdiction="2017")).data
    assert data["answer"]["code edition"].startswith("2017 ground count")


def test_chicago_run_names_the_code_it_used():
    result = run("voltage-drop", dict(TOOLS["voltage-drop"].example, jurisdiction="chicago"))
    assert result.status == "completed"
    assert "Chicago" in result.data["code_basis"]


def test_dupage_town_run_uses_2023_tables_for_a_dated_2023_job():
    request = dict(TOOLS["voltage-drop"].example, jurisdiction="naperville", permit_date="2026-04-01")
    result = run("voltage-drop", request)
    assert result.status == "completed"
    assert result.data["code_basis"].startswith("Naperville: the 2023 NEC")
    assert "local_naperville" in result.data["tables_used"]
    # Held only for the unreviewed local amendments: the NEC tables are the 2023 ones the town enforces.
    assert result.data["edition_basis"]["state"] == "hold"
    assert result.data["edition_basis"]["adopted_edition"] == 2023
    assert result.data["edition_basis"]["table_edition"] == 2023
    assert result.data["edition_table_evidence"]["ampacity_cu"]["status"] == "machine_checked"
    assert result.data["edition_table_evidence"]["ampacity_cu"]["edition"] == 2023
    assert "printed 2023 NEC" in result.data["machine_checked_tables"]["ampacity_cu"]
    assert result.data["edition_basis"]["reasons"] == ["Verified evidence is missing for local_naperville."]


def test_dupage_town_run_before_april_2026_uses_2017_tables():
    request = dict(TOOLS["voltage-drop"].example, jurisdiction="naperville", permit_date="2026-03-31")
    result = run("voltage-drop", request)
    assert result.status == "completed"
    assert result.data["edition_basis"]["adopted_edition"] == 2017
    assert result.data["edition_basis"]["table_edition"] == 2017
    assert result.data["edition_table_evidence"]["ampacity_cu"]["edition"] == 2017
    assert "printed 2017 NEC" in result.data["machine_checked_tables"]["ampacity_cu"]


def test_town_only_inputs_are_refused_without_a_town():
    result = run("voltage-drop", dict(TOOLS["voltage-drop"].example, permit_date="2027-02-01"))
    assert result.status == "invalid_input"
    assert "permit_date" in result.explanation


def test_cli_saves_engine_sheet_picture_input_and_result_together(tmp_path, capsys):
    from ohmni_fieldcraft.cli.main import dispatch, parser

    request = tmp_path / "input.json"
    request.write_text(json.dumps(TOOLS["voltage-drop"].example), encoding="utf-8")
    args = parser().parse_args(["calculate", "voltage-drop", "--input", str(request),
                                "--output-directory", str(tmp_path / "job")])
    assert dispatch(args) == 0
    output = json.loads(capsys.readouterr().out)
    paths = {Path(path).name: Path(path) for path in output["artifact_refs"]}
    assert set(paths) == {"input.json", "result.json", "sheet.md", "sheet.svg"}
    assert json.loads(paths["input.json"].read_text(encoding="utf-8")) == TOOLS["voltage-drop"].example
    assert paths["sheet.svg"].read_text(encoding="utf-8").lstrip().startswith("<svg")
