import json
from copy import deepcopy
from decimal import ROUND_DOWN, FloatOperation, Inexact, localcontext
from pathlib import Path
from subprocess import run
from sys import executable

import pytest

from ohmni_calc import REGISTRY, commercial_edition_sources, local_codes, tables
from ohmni_calc import run as calculate

NAME = "commercial-service-study"


def call(tmp_path, name, data):
    request = tmp_path / f"{name}.json"
    request.write_text(json.dumps(data), encoding="utf-8")
    r = run([executable, "-m", "ohmni_fieldcraft.cli.main", "calculate", name, "--input", str(request),
             "--output-directory", str(tmp_path / "results")], check=True, capture_output=True, text=True)
    return json.loads(r.stdout)


def example(name=NAME):
    return deepcopy(REGISTRY[name]["example"])


def job(edition, **facts):
    request = example()
    del request["nec_edition"]
    return dict(request, load_basis_edition=edition,
                load_basis=f"Fictional complete NEC {edition} demand schedule L-01", **facts)


def test_verified_2023_service_study_saves_original_and_what_if(tmp_path):
    request = example()
    original = call(tmp_path, NAME, request)
    assert original["data"]["edition_basis"]["calculation_edition"] == 2023
    assert original["data"]["answer"]["method_id"] == "commercial-service-study-v7"
    assert original["data"]["answer"]["phase_pre_adjustment_floors_a"] == {"A": "47.5", "B": "20", "C": "10"}
    assert original["data"]["answer"]["conservative_neutral_requirement_a"] == "57.5"
    assert original["data"]["answer"]["phase_adjusted_ampacity_a"] == "76"
    assert original["data"]["answer"]["neutral_adjusted_ampacity_a"] == "60"
    assert all(c["state"] == "pass" for c in original["data"]["checks"])
    assert all(e["edition"] == 2023 and e["status"] == "verified"
               for e in original["data"]["edition_table_evidence"].values())
    assert "250.24(D)(1)" in original["data"]["edition_rule_evidence"]["Neutral sizing"]["sections"]
    assert "70-115" in original["data"]["edition_rule_evidence"]["Direct service protection"]["locator"]
    assert {Path(p).name for p in original["artifact_refs"]} == {"input.json", "result.json", "sheet.md"}
    request["loads"][1]["apparent_va"] = "4800"
    changed = call(tmp_path, NAME, request)
    assert changed["data"]["answer"]["conservative_neutral_requirement_a"] == "77.5"
    # 60 A carries the heaviest one phase but not all three added straight: the engineer's call, not a failure.
    assert any(c["name"].startswith("Neutral conductor") and c["state"] == "marginal"
               for c in changed["data"]["checks"])
    assert not set(original["artifact_refs"]) & set(changed["artifact_refs"])


def test_naperville_2023_holds_missing_local_review(tmp_path):
    data = call(tmp_path, NAME, job(2023, jurisdiction="naperville", permit_date="2026-04-01"))["data"]
    assert data["edition_basis"]["adopted_edition"] == data["edition_basis"]["calculation_edition"] == 2023
    assert data["edition_basis"]["requested_edition"] is None
    assert data["edition_basis"]["state"] == "hold"
    assert data["edition_table_evidence"]["ampacity_cu"]["status"] == "verified"
    assert any("local_naperville" in reason for reason in data["edition_basis"]["reasons"])
    assert all(c["state"] != "pass" and not c["passed"] for c in data["checks"])
    old = call(tmp_path, "wire-derating", dict(example("wire-derating"), jurisdiction="naperville",
                                               permit_date="2026-04-01"))["data"]
    # A plain calculator on the same job now runs the 2023 tables Naperville enforces; it still holds only for the
    # town's unreviewed local amendments.
    assert old["edition_basis"]["calculation_edition"] == 2023
    assert old["edition_basis"]["adopted_edition"] == 2023
    assert old["edition_basis"]["reasons"] == ["Verified evidence is missing for local_naperville."]
    assert not any(c["state"] == "pass" or c["passed"] for c in old["checks"])
    before = call(tmp_path, "wire-derating", dict(example("wire-derating"), jurisdiction="naperville",
                                                  permit_date="2026-03-31"))["data"]
    assert before["edition_basis"]["calculation_edition"] == before["edition_basis"]["adopted_edition"] == 2017


def test_naperville_city_records_survive_the_saved_worksheet_and_what_if(tmp_path):
    request_path = Path(__file__).resolve().parents[2] / "examples/calculations/naperville-commercial-service-study.json"
    request = json.loads(request_path.read_text(encoding="utf-8"))
    original = call(tmp_path, NAME, request)
    data = original["data"]
    assert data["edition_basis"]["state"] == "edition_matched"
    assert data["record"]["input_snapshot"] == request
    assert data["edition_table_evidence"]["local_naperville"]["authority"] in data["worksheet"]
    assert "Selected NEC 2023 reference for local_naperville" not in data["worksheet"]
    assert "This calculation does not resolve local amendments for this job" not in data["worksheet"]
    assert all(check["passed"] for check in data["checks"])
    sheet = next(Path(ref) for ref in original["artifact_refs"] if Path(ref).name == "sheet.md")
    assert sheet.read_text(encoding="utf-8") == data["markdown"]
    del request["naperville_service"]["fault_supply_source"]
    changed = call(tmp_path, NAME, request)
    assert changed["data"]["edition_basis"]["state"] == "hold"
    assert not any(check["passed"] for check in changed["data"]["checks"])
    assert not set(original["artifact_refs"]) & set(changed["artifact_refs"])


@pytest.mark.parametrize("where", ["chicago", None])
def test_naperville_service_facts_cannot_apply_to_another_place(where):
    with pytest.raises(ValueError, match="naperville_service"):
        calculate(NAME, dict(example(), jurisdiction=where, naperville_service={"utility": "dpu-e"}))


@pytest.mark.parametrize(("jurisdiction", "permit_date", "local_key"), [
    ("naperville", "2019-03-01", "local_naperville"),
    ("naperville", "2026-03-31", "local_naperville"),
    ("chicago", "2018-03-01", "local_chicago"),
    ("chicago", None, "local_chicago"),
])
def test_local_2017_job_uses_2017_study_but_cannot_clear_local_hold(tmp_path, jurisdiction, permit_date, local_key):
    request = job(2017, jurisdiction=jurisdiction)
    if permit_date:
        request["permit_date"] = permit_date
    data = call(tmp_path, NAME, request)["data"]
    basis = data["edition_basis"]
    assert basis["permit_date"] == permit_date and basis["requested_edition"] is None
    assert basis["adopted_edition"] == basis["calculation_edition"] == 2017
    assert basis["state"] == "hold"
    assert "250.24(C)(1)" in data["edition_rule_evidence"]["Neutral sizing"]["sections"]
    assert data["edition_table_evidence"]["ampacity_cu"]["edition"] == 2017
    assert data["edition_table_evidence"][local_key]["status"] in ("unverified", "missing")
    assert data["answer"]["phase_adjusted_ampacity_a"] == "76"
    assert not any(c["passed"] for c in data["checks"])


def test_mismatched_schedule_edition_cannot_be_reinterpreted(tmp_path):
    data = call(tmp_path, NAME, dict(example(), jurisdiction="chicago"))["data"]
    assert data["edition_basis"]["adopted_edition"] == data["edition_basis"]["calculation_edition"] == 2017
    assert data["edition_basis"]["state"] == "hold"
    assert "phase_pre_adjustment_floors_a" not in data["answer"]
    assert any("load_basis_edition" in check["detail"] for check in data["checks"])


@pytest.mark.parametrize(("edition_field", "edition_citation", "expected_reason"), [
    ({}, "2017 Article 220", "Confirm the schedule's edition"),
    ({}, "2023 Article 220", "Confirm the schedule's edition"),
    ({"load_basis_edition": "2023"}, "2023 Article 220", "Confirm the schedule's edition"),
    ({"load_basis_edition": 2020}, "2020 Article 220", "Confirm the schedule's edition"),
    ({"load_basis_edition": 2017}, "2017 Article 220", "supplied load_basis_edition is NEC 2017"),
    ({"load_basis_edition": 2023}, "2017 Article 220", "load schedule source cites NEC 2017"),
    ({"load_basis_edition": 2023}, "NEC 2017 Article 220", "load schedule source cites NEC 2017"),
    ({"load_basis_edition": 2023}, "2017 NEC Article 220", "load schedule source cites NEC 2017"),
])
def test_unconfirmed_or_conflicting_demand_edition_saves_hold(tmp_path, edition_field, edition_citation, expected_reason):
    request = example()
    del request["load_basis_edition"]
    request.update(edition_field, load_basis=f"Fictional complete {edition_citation} service load schedule L-01, "
                                            "per-phase demand before continuous multiplier")

    packet = call(tmp_path, NAME, request)

    data = packet["data"]
    assert data["edition_basis"]["calculation_edition"] == 2023
    assert data["edition_basis"]["state"] == "hold"
    assert "phase_fundamental_a" not in data["answer"]
    # No load, conductor or protection claim. The fault record does not depend on the schedule and stands.
    assert [(check["name"], check["state"], check["passed"]) for check in data["checks"]] == [
        ("Commercial service demand basis", "hold", False),
        ("Device interrupting rating", "pass", True),
        ("Equipment SCCR threshold", "pass", True),
    ]
    assert data["edition_basis"]["open_checks"] == ["Commercial service demand basis"]
    assert expected_reason in data["checks"][0]["detail"]
    artifacts = {Path(path).name: Path(path) for path in packet["artifact_refs"]}
    assert json.loads(artifacts["input.json"].read_text(encoding="utf-8")) == request
    sheet = artifacts["sheet.md"].read_text(encoding="utf-8")
    assert sheet == data["markdown"]
    assert "[HOLD] Commercial service demand basis" in sheet
    assert "[PASS] Direct service protection" not in sheet


def test_confirmed_schedule_edition_allows_unrelated_dates(tmp_path):
    request = dict(example(), load_basis="Fictional schedule L-01 dated 2017-08-01, confirmed under NEC 2023 Article 220")
    data = call(tmp_path, NAME, request)["data"]
    assert data["edition_basis"]["state"] == "study"
    assert any(check["name"] == "Direct service protection" and check["state"] == "pass" for check in data["checks"])


def test_user_edition_does_not_override_chicago_adoption(tmp_path):
    data = call(tmp_path, NAME, job(2017, jurisdiction="chicago", nec_edition=2023))["data"]
    basis = data["edition_basis"]
    assert basis["requested_edition"] == 2023
    assert basis["adopted_edition"] == basis["calculation_edition"] == 2017
    assert basis["state"] == "hold" and not any(check["passed"] for check in data["checks"])
    assert any("was requested" in reason for reason in basis["reasons"])
    assert data["edition_table_evidence"]["ampacity_cu"]["edition"] == 2017


def test_new_chicago_adoption_selects_reviewed_method_without_changing_earlier_jobs(monkeypatch):
    record = local_codes.CHICAGO_ADOPTION
    successor = {"edition": 2023, "starts": "2028-01-01", "adopted": "Fictional adoption for routing test"}
    monkeypatch.setitem(record, "codes", [*record["codes"], successor])
    for date, edition in (("2027-12-31", 2017), ("2028-01-01", 2023)):
        result = calculate(NAME, job(edition, jurisdiction="chicago", permit_date=date))
        assert result.code_basis["adopted_edition"] == result.code_basis["calculation_edition"] == edition
        assert result.edition_table_evidence["ampacity_cu"]["edition"] == edition
        assert result.code_basis["state"] == "hold"
        assert "local_chicago" in result.edition_table_evidence
        assert not any(check.passed for check in result.checks)


@pytest.mark.parametrize("facts", [
    {"jurisdiction": "naperville"},
    {"jurisdiction": "chicago", "permit_date": "2018-02-28"},
    {"jurisdiction": "unincorporated dupage", "permit_date": "2026-12-31"},
    {"nec_edition": 2026},
])
def test_unknown_or_unsupported_edition_holds_without_substituting_another(tmp_path, facts):
    data = call(tmp_path, NAME, job(2023, **facts))["data"]
    assert data["edition_basis"]["calculation_edition"] is None
    assert data["edition_basis"]["state"] == "hold"
    assert "phase_fundamental_a" not in data["answer"]
    assert not data["edition_rule_evidence"]
    assert not any(check["passed"] for check in data["checks"])


@pytest.mark.parametrize("local", [
    {"jurisdiction": "Naperville"},
    {"jurisdiction": "Chicago", "permit_date": "2018-02-28"},
])
def test_requested_edition_does_not_stand_in_for_unknown_local_adoption(tmp_path, local):
    data = call(tmp_path, NAME, job(2023, nec_edition=2023, **local))["data"]
    basis = data["edition_basis"]
    assert basis["requested_edition"] == 2023
    assert basis["adopted_edition"] is basis["calculation_edition"] is None
    assert basis["state"] == "hold" and not data["edition_rule_evidence"]
    assert "phase_fundamental_a" not in data["answer"]
    assert not any(check["passed"] for check in data["checks"])


def test_engine_result_preserves_named_national_edition_on_replay(tmp_path):
    data = call(tmp_path, NAME, job(2017, jurisdiction="NEC 2017"))["data"]
    replay_dir = tmp_path / "replay"
    replay_dir.mkdir()
    replay = call(replay_dir, NAME, data["result"]["inputs"])["data"]
    assert replay["edition_basis"]["calculation_edition"] == 2017
    assert replay["result"] == data["result"]


def test_revised_adoption_evidence_saves_beside_the_original_job(tmp_path, capsys, monkeypatch):
    from ohmni_fieldcraft.cli.main import dispatch, parser

    path = tmp_path / "job.json"
    path.write_text(json.dumps(job(2023, jurisdiction="Naperville", permit_date="2026-04-01")), encoding="utf-8")
    args = parser().parse_args(["calculate", NAME, "--input", str(path), "--output-directory", str(tmp_path)])
    assert dispatch(args) == 0
    first = json.loads(capsys.readouterr().out)
    record = next(record for record in local_codes.TOWNS["naperville"]["codes"] if record["edition"] == 2023)
    monkeypatch.setitem(record, "timing_url", "https://example.com/revised-permit-guidance")
    assert dispatch(args) == 0
    revised = json.loads(capsys.readouterr().out)
    assert set(first["artifact_refs"]).isdisjoint(revised["artifact_refs"])
    for packet in (first, revised):
        data = packet["data"]
        timing = data["edition_basis"]["adoption_source"][0]["timing_url"]
        sheet = next(Path(p) for p in packet["artifact_refs"] if p.endswith("sheet.md"))
        assert timing in sheet.read_text(encoding="utf-8") == data["markdown"]
        assert data["edition_basis"]["state"] == "hold"
    assert dispatch(args) == 4
    assert json.loads(capsys.readouterr().out)["status"] == "conflict"


def test_grounded_conductor_can_fail_size_while_its_ampacity_passes(tmp_path):
    request = dict(example(), phase_conductor_size="4/0", neutral_conductor_size="4")
    data = call(tmp_path, NAME, request)["data"]
    checks = {c["name"]: c["state"] for c in data["checks"]}
    assert data["answer"]["grounded_conductor_minimum_size"] == "2"
    assert checks["Neutral conductor at terminals and after adjustment"] == "pass"
    assert checks["Grounded conductor minimum size"] == "fail"
    assert data["edition_table_evidence"]["supply_side_bonding_jumper"]["status"] == "verified"


def test_grounded_conductor_row_boundary_uses_canonical_awg_size(monkeypatch):
    def unavailable(_size):
        raise AssertionError("Grounded conductor sizing should use the reviewed AWG order.")

    monkeypatch.setattr(tables, "cmil", unavailable)
    request = dict(example(), phase_conductor_size="3/0", neutral_conductor_size="4")
    result = calculate(NAME, request)
    assert result.answer["grounded_conductor_minimum_size"] == "4"
    assert next(check.passed for check in result.checks if check.name == "Grounded conductor minimum size")


def test_three_count_records_source_confirmed_neutral_exclusion():
    request = example()
    request["current_carrying_conductors"] = 3
    request["neutral_exclusion_basis"] = "Fictional schedule confirms imbalance only and no predominant nonlinear load."
    result = calculate(NAME, request)
    assert result.answer["current_carrying_conductors"] == 3
    assert result.answer["phase_adjusted_ampacity_a"] == "95"
    assert any("source-confirmed eligibility" in step.formula for step in result.steps)


FAULT_CHECKS = {"Device interrupting rating", "Equipment SCCR threshold"}


def test_unreviewed_conductors_in_one_set_hold(tmp_path):
    data = call(tmp_path, NAME, dict(example(), current_carrying_conductors=5))["data"]
    assert data["edition_basis"]["state"] == "hold"
    assert "phase_adjusted_ampacity_a" not in data["answer"]
    states = {check["name"]: check["state"] for check in data["checks"]}
    assert states["Conductor adjustment"] == states["Direct service protection"] == "hold"
    assert states["Phase conductor after adjustment"] == states["Neutral conductor after adjustment"] == "hold"
    # The count changes only the adjustment: the terminal comparisons and the fault comparisons stand.
    assert {name for name, state in states.items() if state == "pass"} == FAULT_CHECKS | {
        "Phase conductor at terminals", "Neutral conductor at terminals", "Grounded conductor minimum size"}


@pytest.mark.parametrize("size", ["250", ["4"]])
def test_unsupported_2023_size_does_not_look_it_up(tmp_path, size):
    data = call(tmp_path, NAME, dict(example(), phase_conductor_size=size))["data"]
    assert data["edition_basis"]["state"] == "hold"
    assert "phase_adjusted_ampacity_a" not in data["answer"]
    assert {c["name"] for c in data["checks"] if c["passed"]} == FAULT_CHECKS


@pytest.mark.parametrize("missing", [False, True])
def test_changed_or_missing_catalog_invalidates_review(monkeypatch, missing):
    if missing:
        monkeypatch.delitem(tables.TABLES, "ampacity_cu")
    else:
        row = tables.TABLES["ampacity_cu"]["values"]["4"]
        monkeypatch.setitem(tables.TABLES["ampacity_cu"]["values"], "4", [row[0], row[1] + 1, row[2]])
    result = calculate(NAME, example())
    assert result.code_basis["state"] == "hold"
    assert "phase_terminal_ampacity_a" not in result.answer
    assert all(not c.passed for c in result.checks)


def test_missing_rule_evidence_holds_study(monkeypatch):
    _, refs = commercial_edition_sources.RULES["Direct service protection"]
    monkeypatch.delitem(refs, 2023)
    result = calculate(NAME, example())
    assert result.code_basis["state"] == "hold"
    assert "phase_fundamental_a" not in result.answer
    assert not any(c.passed for c in result.checks)


def test_missing_rule_topic_holds_study(monkeypatch):
    monkeypatch.delitem(commercial_edition_sources.RULES, "Neutral sizing")
    result = calculate(NAME, example())
    assert result.code_basis["state"] == "hold"
    assert "Neutral sizing" not in result.edition_rule_evidence
    assert not any(c.passed for c in result.checks)


def test_blank_rule_evidence_holds_study(monkeypatch):
    _, refs = commercial_edition_sources.RULES["Neutral sizing"]
    monkeypatch.setitem(refs, 2023, (" ", " "))
    result = calculate(NAME, example())
    assert result.code_basis["state"] == "hold"
    assert "Neutral sizing" not in result.edition_rule_evidence
    assert not any(c.passed for c in result.checks)


def test_missing_table_scope_cannot_use_bundled_verification(monkeypatch):
    monkeypatch.setitem(commercial_edition_sources.TABLE_SCOPE[2017], "supply_side_bonding_jumper", "")
    request = dict(example(), nec_edition=2017, load_basis_edition=2017, load_basis="Fictional NEC 2017 demand schedule")
    result = calculate(NAME, request)
    assert result.code_basis["state"] == "hold"
    assert result.edition_table_evidence["supply_side_bonding_jumper"]["status"] == "unverified"
    assert not any(c.passed for c in result.checks)


def test_study_is_independent_of_caller_decimal_context():
    request = example()
    ordinary = calculate(NAME, request).to_dict()
    with localcontext() as context:
        context.rounding = ROUND_DOWN
        context.Emax = 2
        context.traps[Inexact] = True
        context.traps[FloatOperation] = True
        assert calculate(NAME, request).to_dict() == ordinary


@pytest.mark.parametrize(("last_va", "expected_floor", "device_passes"), [
    ("755", "70", True),
    ("755.000000000001", "70.000000000001", False),
])
def test_exact_service_device_boundary_with_nonterminating_branch_currents(last_va, expected_floor, device_passes):
    request = example()
    # Three individual quotients repeat, but 14,560 VA / 208 V = 70 A exactly.
    request["loads"] = [
        {"connection": "A-B", "apparent_va": va, "power_factor": "1", "reactive_direction": "unity",
         "classification": "noncontinuous", "source": f"Fictional load schedule row {index}"}
        for index, va in enumerate(("12842", "963", last_va), 1)
    ]
    result = calculate(NAME, request)
    assert result.answer["phase_pre_adjustment_floors_a"] == {"A": expected_floor, "B": expected_floor, "C": "0"}
    assert next(c.passed for c in result.checks if c.name == "Direct service protection") is device_passes


def saved(packet, name):
    return next(Path(ref) for ref in packet["artifact_refs"] if Path(ref).name == name)


def test_missing_fault_source_keeps_established_checks_and_overall_open(tmp_path):
    request = example()
    del request["fault"]["source"]
    packet = call(tmp_path, NAME, request)
    data = packet["data"]
    # The overall service conclusion stays open and the fault comparison makes no claim.
    assert data["edition_basis"]["state"] == "hold"
    assert data["edition_basis"]["open_checks"] == ["Available fault current and equipment ratings"]
    assert data["answer"]["code decision"].startswith("Open. This is not an overall approval.")
    states = {c["name"]: c["state"] for c in data["checks"]}
    assert states.pop("Available fault current and equipment ratings") == "hold"
    assert not {"Device interrupting rating", "Equipment SCCR threshold"} & set(states)
    # The load and ampacity work stands on its own evidence.
    assert states == dict.fromkeys((
        "Phase conductor at terminals", "Phase conductor after adjustment",
        "Neutral conductor at terminals and after adjustment", "Grounded conductor minimum size",
        "Direct service protection"), "pass")
    assert data["answer"]["phase_adjusted_ampacity_a"] == "76"
    fault = next(c for c in data["checks"] if c["name"] == "Available fault current and equipment ratings")
    assert "fault.source" in fault["detail"] and "10000 A available" in fault["detail"]
    sheet = saved(packet, "sheet.md").read_text(encoding="utf-8")
    assert sheet == data["markdown"]
    assert "OVERALL CONCLUSION OPEN" in sheet and "CODE CHECK ON HOLD" not in sheet
    assert "[PASS] Phase conductor after adjustment. 76 A compared with the 60 A ordinary service minimum" in sheet
    assert "Provisional comparison" not in sheet
    assert json.loads(saved(packet, "result.json").read_text(encoding="utf-8"))["checks"] == data["checks"]


def test_known_failure_stays_visible_while_the_fault_record_is_open(tmp_path):
    request = example()
    del request["fault"]["source"]
    request["loads"][1]["apparent_va"] = "4800"
    request["neutral_minimum_a"] = "70"  # over the 60 A neutral: a failure whatever the loads do
    packet = call(tmp_path, NAME, request)
    data = packet["data"]
    states = {c["name"]: c["state"] for c in data["checks"]}
    assert data["edition_basis"]["state"] == "hold"
    assert states["Neutral conductor at terminals and after adjustment"] == "fail"
    assert states["Available fault current and equipment ratings"] == "hold"
    assert states["Phase conductor after adjustment"] == "pass"
    sheet = saved(packet, "sheet.md").read_text(encoding="utf-8")
    assert "FAILED COMPARISONS: Neutral conductor at terminals and after adjustment" in sheet
    failed = sheet.split("Failed (stands even while other checks are open):")[1]
    assert failed.lstrip().startswith("- [FAIL] Neutral conductor at terminals and after adjustment. 60 A compared with 70 A as the "
                                        "supplied minimum and 77.5 A added straight")


def test_completed_what_if_saves_beside_the_open_study_and_replays(tmp_path):
    request = example()
    del request["fault"]["source"]
    open_packet = call(tmp_path, NAME, request)
    request["fault"]["source"] = "Fictional utility maximum fault letter for these terminals"
    complete = call(tmp_path, NAME, request)
    assert "open_checks" not in complete["data"]["edition_basis"]
    assert all(c["state"] == "pass" for c in complete["data"]["checks"])
    assert "OVERALL CONCLUSION OPEN" not in complete["data"]["worksheet"]
    assert set(open_packet["artifact_refs"]).isdisjoint(complete["artifact_refs"])
    # The saved open study replays from its input.json to the same result.
    replay_dir = tmp_path / "replay"
    replay_dir.mkdir()
    original_input = json.loads(saved(open_packet, "input.json").read_text(encoding="utf-8"))
    assert call(replay_dir, NAME, original_input)["data"]["result"] == open_packet["data"]["result"]


def test_drawing_without_an_established_schedule_saves_its_open_items(tmp_path):
    # Fictional drawing-only practice record: a stated service, a stated fault and no engineer's phase schedule.
    request = {
        "nec_edition": 2017, "line_to_line_voltage_v": "208", "line_to_neutral_voltage_v": "120",
        "load_basis": "Fictional sheet E-1 prints an aggregate balanced demand only", "load_basis_edition": 2017,
        "load_basis_established": False, "loads": [],
        "phase_conductor_size": "3/0", "neutral_conductor_size": "3/0", "ordinary_installation_confirmed": False,
        "service_device_a": "200", "device_basis": "Fictional sheet E-1 fuse callout, no approved submittal",
        "fault": {"available_a": "13900", "equipment_sccr_a": "42000", "complete_terminal_basis_confirmed": False,
                  "source": "Fictional sheet E-1 states the utility fault and the gear bracing"},
    }
    packet = call(tmp_path, NAME, request)
    data = packet["data"]
    assert data["edition_basis"]["state"] == "hold"
    assert data["edition_basis"]["open_checks"] == [
        "Commercial service demand basis", "Ampacity and protection applicability",
        "Available fault current and equipment ratings",
    ]
    assert not any(c["passed"] for c in data["checks"])
    assert "phase_fundamental_a" not in data["answer"]
    details = {c["name"]: c["detail"] for c in data["checks"]}
    assert "engineer's phase-assigned demand schedule" in details["Commercial service demand basis"]
    assert "engineer's neutral calculation" in details["Ampacity and protection applicability"]
    fault = details["Available fault current and equipment ratings"]
    assert "fault.interrupting_a" in fault and "approved equipment" in fault
    assert "Stated so far, not compared: 13900 A available, 42000 A equipment SCCR." in fault
    assert json.loads(saved(packet, "input.json").read_text(encoding="utf-8")) == request
    # An established schedule still needs its rows.
    established = tmp_path / "established-without-rows.json"
    established.write_text(json.dumps(dict(example(), loads=[])), encoding="utf-8")
    refused = run([executable, "-m", "ohmni_fieldcraft.cli.main", "calculate", NAME, "--input", str(established)],
                  check=False, capture_output=True, text=True)
    assert refused.returncode == 2 and "phase-assigned commercial loads" in refused.stdout


def test_code_basis_hold_still_withdraws_every_check(tmp_path):
    request = example()
    del request["fault"]["source"]
    data = call(tmp_path, NAME, dict(request, jurisdiction="naperville", permit_date="2026-04-01"))["data"]
    assert data["edition_basis"]["state"] == "hold" and "open_checks" not in data["edition_basis"]
    assert not any(c["passed"] for c in data["checks"])
    assert "CODE CHECK ON HOLD" in data["worksheet"]


def test_damaged_table_still_returns_a_readable_hold(monkeypatch):
    from ohmni_fieldcraft.services.tools import run as fieldcraft

    monkeypatch.delitem(tables.TABLES["ampacity_cu"], "values")
    response = fieldcraft(NAME, example())
    assert response.status == "completed" and response.data["edition_basis"]["state"] == "hold"
    assert "ampacity_cu" in response.data["unverified_tables"]
    assert "CODE CHECK ON HOLD" in response.data["worksheet"]


@pytest.mark.parametrize("rating", ["available_a", "interrupting_a", "equipment_sccr_a", "service_equipment_limit_a"])
@pytest.mark.parametrize("zero", ["0", 0, "0.0"])
def test_zero_rating_is_refused_as_a_typo_or_unknown(rating, zero):
    # A zero rating used to hold as missing while 0.05 failed; zero is a typo or a stand-in for unknown.
    request = example()
    record = request if rating == "service_equipment_limit_a" else request["fault"]
    record[rating] = zero
    with pytest.raises(ValueError) as refused:
        calculate(NAME, request)
    shown = rating if rating == "service_equipment_limit_a" else f"fault.{rating}"
    assert f"leave {shown} out if it is not known yet" in str(refused.value)


@pytest.mark.parametrize("rating", ["available_a", "interrupting_a", "equipment_sccr_a", "service_equipment_limit_a"])
def test_left_out_rating_holds_as_missing_equipment_evidence(rating):
    request = example()
    record = request if rating == "service_equipment_limit_a" else request["fault"]
    del record[rating]
    result = calculate(NAME, request)
    assert result.code_basis["state"] == "hold"
    states = {c.name: c.state for c in result.checks}
    if rating == "service_equipment_limit_a":
        assert states["Direct service protection"] == "hold"
        assert result.code_basis["open_checks"] == ["Direct service protection"]
    else:
        held = next(c for c in result.checks if c.name == "Available fault current and equipment ratings")
        assert held.state == "hold" and f"fault.{rating}" in held.detail
        assert not FAULT_CHECKS & set(states)
        assert result.code_basis["open_checks"] == ["Available fault current and equipment ratings"]


@pytest.mark.parametrize("ambient", [45, "31", None])
def test_an_open_ambient_holds_only_what_depends_on_it(ambient):
    # Fuzzer case: the neutral fails at its 75 C terminal rating whatever the ambient, so it must not vanish
    # behind the ambient hold. Only the after-adjustment comparisons wait.
    request = example()
    request["loads"][0]["apparent_va"] = "7200"
    request["neutral_minimum_a"] = "90"
    request["ambient_c"] = ambient
    if ambient is None:
        del request["ambient_c"]
    at_30 = {c.name: (c.state, c.detail) for c in calculate(NAME, dict(request, ambient_c=30)).checks}
    assert at_30["Neutral conductor at terminals and after adjustment"] == (
        "fail", "60 A compared with 90 A as the supplied minimum and 95 A added straight")
    result = calculate(NAME, request)
    checks = {c.name: (c.state, c.detail) for c in result.checks}
    assert checks["Conductor adjustment"][0] == "hold"
    assert checks["Neutral conductor at terminals"] == (
        "fail", "65 A compared with 90 A as the supplied minimum and 95 A added straight")
    assert checks["Phase conductor at terminals"] == at_30["Phase conductor at terminals"]
    assert checks["Grounded conductor minimum size"] == at_30["Grounded conductor minimum size"]
    assert checks["Phase conductor after adjustment"][0] == checks["Neutral conductor after adjustment"][0] == "hold"
    # The 70 A device is under the 85 A it needs: that failure does not depend on the ambient either.
    assert checks["Direct service protection"] == ("fail", (
        "70 A candidate; needs 85 A on phase A, the same with the phase angles or added straight; "
        "85 A terminal/equipment ceiling before any conductor adjustment"))
    assert "phase_adjusted_ampacity_a" not in result.answer
    assert result.answer["neutral_terminal_ampacity_a"] == "65"


def test_an_open_ambient_holds_a_protection_check_that_fits_at_the_terminals():
    result = calculate(NAME, dict(example(), ambient_c=45))
    protection = next(c for c in result.checks if c.name == "Direct service protection")
    assert protection.state == "hold"
    assert protection.detail.startswith(
        "70 A candidate; needs the 60 A ordinary service minimum; 85 A terminal/equipment")
    assert "waits on the conductor adjustment" in protection.detail
    assert not [c.name for c in result.checks if c.state == "fail"]


def test_conflicting_json_fields_are_refused_by_both_entry_points(tmp_path):
    request = tmp_path / "conflict.json"
    raw = json.dumps(example())
    assert raw.count('"available_a":') == 1
    request.write_text(raw.replace('"available_a":', '"available_a": 90000, "available_a":'), encoding="utf-8")
    for module, args in (("ohmni_fieldcraft.cli.main", ["calculate", NAME, "--input", str(request),
                                                        "--output-directory", str(tmp_path / "results")]),
                         ("ohmni_calc", ["run", NAME, str(request)])):
        response = run([executable, "-m", module, *args], check=False, capture_output=True, text=True)
        assert response.returncode == 2 and "Duplicate JSON field" in response.stdout
    assert not (tmp_path / "results").exists()


def test_unquoted_fault_current_one_trillionth_above_rating_fails_and_replays(tmp_path):
    data = example()
    data["fault"]["available_a"] = "replace_with_json_number"
    filename = tmp_path / "fault.json"
    filename.write_text(json.dumps(data).replace('"replace_with_json_number"', '22000.000000000001'), encoding="utf-8")
    response = run([executable, "-m", "ohmni_fieldcraft.cli.main", "calculate", NAME, "--input", str(filename),
                    "--output-directory", str(tmp_path / "exact")], check=True, capture_output=True, text=True)
    packet = json.loads(response.stdout)
    data = packet["data"]
    check = next(c for c in data["checks"] if c["name"] == "Device interrupting rating")
    assert check["state"] == "fail"
    assert "FAILED COMPARISONS: Device interrupting rating" in data["worksheet"].splitlines()[:5]
    saved = next(Path(ref) for ref in packet["artifact_refs"] if Path(ref).name == "input.json")
    assert json.loads(saved.read_text(encoding="utf-8"))["fault"]["available_a"] == "22000.000000000001"
    replay = run([executable, "-m", "ohmni_calc", "run", NAME, str(saved)], check=True, capture_output=True, text=True)
    assert "[FAIL] Device interrupting rating" in replay.stdout


def test_high_precision_number_cannot_become_a_source_citation(tmp_path):
    data = example()
    data["loads"][0]["source"] = "replace_with_json_number"
    filename = tmp_path / "numeric-source.json"
    filename.write_text(json.dumps(data).replace('"replace_with_json_number"', '22000.000000000001'), encoding="utf-8")
    response = run([executable, "-m", "ohmni_fieldcraft.cli.main", "calculate", NAME, "--input", str(filename)],
                   check=False, capture_output=True, text=True)
    assert response.returncode == 2 and "source" in response.stdout


@pytest.mark.parametrize("occupancy", ["dwelling", "multifamily", "apartment"])
def test_explicit_residential_occupancy_cannot_approve_a_commercial_service(occupancy):
    request = json.loads((Path(__file__).parents[2] / "examples/calculations/naperville-commercial-service-study.json")
                         .read_text(encoding="utf-8"))
    with pytest.raises(ValueError, match="residential"):
        calculate(NAME, dict(request, occupancy=occupancy))


def test_unresolved_dates_preserve_supplied_local_occupancy_on_replay():
    result = calculate(NAME, dict(example(), jurisdiction="Naperville", occupancy="office"))
    assert result.code_basis["state"] == "hold"
    assert result.inputs["occupancy"] == "nonresidential"
    assert calculate(NAME, result.inputs).to_dict() == result.to_dict()


def test_unavailable_service_drawing_cannot_save_a_packet_and_print_empty_success(tmp_path):
    path = tmp_path / "request.json"
    path.write_text(json.dumps(example()), encoding="utf-8")
    out = tmp_path / "results"
    response = run([executable, "-m", "ohmni_fieldcraft.cli.main", "calculate", NAME, "--input", str(path),
                    "--format", "svg", "--output-directory", str(out)], check=False, capture_output=True, text=True)
    assert response.returncode == 2 and json.loads(response.stdout)["status"] == "invalid_input"
    assert not out.exists()


@pytest.mark.parametrize("literal", ["0.000000000001", "1e-12"])
def test_tiny_json_quantity_keeps_its_value_when_python_prints_scientific_notation(tmp_path, literal):
    from ohmni_calc.json_input import load_json

    request = example()
    request["phase_harmonic_bound_a"]["A"] = "tiny"
    path = tmp_path / "request.json"
    path.write_text(json.dumps(request).replace('"tiny"', literal), encoding="utf-8")
    data = load_json(path, NAME)
    assert data["phase_harmonic_bound_a"]["A"] == "0.000000000001"
    # The study weights the harmonic allowance by 1.25 and rounds the displayed floor upward.
    assert calculate(NAME, data).answer["phase_pre_adjustment_floors_a"]["A"] == "47.500000000002"
