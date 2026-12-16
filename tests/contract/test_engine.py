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
    from ohmni_fieldcraft.documents.engine import render

    assert data["markdown"] == render(data["worksheet"], data["answer"])
    assert data["markdown"].index("## The answer") < data["markdown"].index("## The work")
    assert "```text" not in data["markdown"]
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


@pytest.fixture
def commerce_city_request():
    example = Path(__file__).resolve().parents[2] / "examples/calculations/commerce-city-underground-fill.json"
    return json.loads(example.read_text(encoding="utf-8"))


def test_cli_saves_and_replays_local_basis_and_findings(tmp_path, capsys, commerce_city_request):
    from ohmni_fieldcraft.cli.main import dispatch, parser

    def calculate(source, directory):
        args = parser().parse_args(["calculate", "conduit-fill", "--input", str(source),
                                    "--format", "markdown", "--output-directory", str(directory)])
        assert dispatch(args) == 0
        packet = next(directory.iterdir())
        sheet = (packet / "sheet.md").read_text(encoding="utf-8")
        assert capsys.readouterr().out.strip() == sheet.strip()
        return packet, json.loads((packet / "result.json").read_text(encoding="utf-8")), sheet

    request = tmp_path / "conduit-fill.json"
    request.write_text(json.dumps(commerce_city_request), encoding="utf-8")
    packet, data, sheet = calculate(request, tmp_path / "first")
    saved_input = packet / "input.json"
    assert json.loads(saved_input.read_text(encoding="utf-8")) == commerce_city_request
    assert data["result"]["inputs"]["job_code"] == commerce_city_request["job_code"]
    assert data["edition_basis"]["state"] == "hold"
    assert data["edition_basis"]["adopted_edition"] == data["edition_basis"]["table_edition"] == 2023
    assert data["answer"]["fits"] is None and data["answer"]["fill"] == "21.8%"
    assert "CODE CHECK ON HOLD" in sheet and "K106.2" in sheet
    assert "[MET] Inspection stage" in sheet and "[MET] Protection from debris or corrosion" in sheet
    assert "Fictional permit application receipt EX-01" in sheet
    _, replay, replay_sheet = calculate(saved_input, tmp_path / "replay")
    assert replay == data and replay_sheet == sheet


@pytest.mark.parametrize(("field", "value", "reason"), [
    ("authority", "Adams County, Colorado", "differs from the profile authority"),
    ("date_event", "permit_issued", "Confirm the date the adoption rule uses"),
    ("date", "2023-08-01", "outside the profile's reviewed dates"),
    ("date", "2026-01-01", "outside the profile's reviewed dates"),
    ("date", None, "Confirm the date the adoption rule uses"),
    ("source_ref", "", "Confirm the issuing authority and date from this job"),
])
def test_job_code_permit_change_blocks_adoption_and_observation(commerce_city_request, field, value, reason):
    request = commerce_city_request
    clean = run("conduit-fill", request).data
    assert clean["edition_basis"]["adopted_edition"] == 2023
    request["job_code"]["permit"][field] = value
    revised = run("conduit-fill", request)
    assert revised.status == "completed"
    basis = revised.data["edition_basis"]
    assert basis["state"] == "hold" and basis["adopted_edition"] is None
    assert basis["job_code"]["postal_city"] == "Commerce City"
    assert reason in revised.data["worksheet"]
    assert "NEC 2023 tables are shown for provisional comparison" in revised.data["worksheet"]
    assert basis["job_code"]["observation"]["checks"][0]["state"] == "hold"
    assert "[MET]" not in revised.data["worksheet"]
    assert run("conduit-fill", TOOLS["conduit-fill"].example).data["edition_basis"].get("job_code") is None


@pytest.mark.parametrize(("updates", "states"), [
    ({"source_ref": ""}, ["hold"]),
    ({"same_underground_installation_confirmed": False}, ["hold"]),
    ({"backfill_in_place": True, "protection_provided": False}, ["fail", "fail"]),
    ({"conductors_installed": None, "damaging_debris_or_corrosion": None}, ["hold", "hold"]),
    ({"damaging_debris_or_corrosion": False}, ["met", "not_triggered"]),
    ({"protection_ref": ""}, ["met", "hold"]),
    ({"bedding_complete": False}, ["fail", "met"]),
    ({"raceway_installed": False}, ["fail", "met"]),
    ({"conductors_installed": False}, ["fail", "met"]),
])
def test_underground_observation_depends_on_job_evidence(commerce_city_request, updates, states):
    commerce_city_request["job_code"]["underground_inspection"].update(updates)
    data = run("conduit-fill", commerce_city_request).data
    basis = data["edition_basis"]
    assert basis["state"] == "hold" and basis["adopted_edition"] == 2023
    assert [check["state"] for check in basis["job_code"]["observation"]["checks"]] == states


def test_conductor_list_does_not_establish_installation(commerce_city_request):
    observed = commerce_city_request["job_code"]["underground_inspection"]
    del observed["conductors_installed"]
    assert commerce_city_request["conductors"]
    data = run("conduit-fill", commerce_city_request).data
    assert "[HOLD] Inspection stage. Confirm whether the conductors are installed for this segment." in data["worksheet"]
    assert "[MET] Protection from debris or corrosion" in data["worksheet"]
    assert "[MET] Inspection stage" not in data["worksheet"]


def test_local_profile_selects_only_sourced_edition_and_preserves_provisional_study():
    # Synthetic source fixture exercises the record shape without asserting actual local law.
    permit = {"authority": "Fictional permit office", "date_event": "plans_submitted",
              "date": "2025-03-12", "source_ref": "Fictional dated application"}
    profile = {"authority": permit["authority"], "date_event": permit["date_event"],
               "first_date": "2023-08-02", "reviewed_through": "2025-12-31",
               "official_source": "https://example.org/ordinances", "source_locator": "Fictional adoption provision",
               "edition": 2017}
    facts = dict(TOOLS["conduit-fill"].example, job_code={"permit": permit, "profile": profile})
    for edition, official_source, adopted, chosen in [(2017, profile["official_source"], 2017, 2017),
                                                      (2020, profile["official_source"], 2020, 2023),
                                                      (2014, profile["official_source"], 2014, 2023),
                                                      (2017, None, None, 2023)]:
        profile.update(edition=edition, official_source=official_source)
        data = run("conduit-fill", facts).data
        basis = data["edition_basis"]
        assert basis["state"] == "hold"
        assert basis["adopted_edition"] == adopted and basis["table_edition"] == chosen
        assert "observation" not in basis["job_code"]
        if edition != adopted or adopted != chosen:
            assert "provisional comparison" in data["worksheet"]
        if adopted is not None and adopted != chosen:
            assert f"no bundled NEC {adopted} tables" in data["worksheet"]


def test_explicit_edition_does_not_override_matching_job_adoption(commerce_city_request):
    commerce_city_request["nec_edition"] = 2017
    data = run("conduit-fill", commerce_city_request).data
    basis = data["edition_basis"]
    assert basis["state"] == "hold"
    assert basis["adopted_edition"] == basis["table_edition"] == 2023
    assert "NEC 2017 was requested, but the supplied job adoption record lists NEC 2023" in data["worksheet"]


def test_empty_job_code_never_yields_a_national_study_result():
    data = run("conduit-fill", dict(TOOLS["conduit-fill"].example, job_code={})).data
    assert data["edition_basis"]["state"] == "hold"
    assert data["edition_basis"]["adopted_edition"] is None
    assert "Confirm the issuing authority" in data["worksheet"]
