import json
from pathlib import Path

import pytest

from ohmni_calc import local_codes, run

NAME = "commercial-service-study"
REVIEW = "Naperville electrical amendments"
WIRING = "Naperville permanent service wiring restriction"
DISCONNECT = "Naperville utility main disconnect arrangement"
RATING = "Naperville utility main disconnect rating"
NEUTRAL = "Naperville utility grounded service conductor size"
METER = "Naperville utility commercial meter socket"
ROUTE = "Naperville utility supply route and disconnect detail"
HANDBOOK = "Naperville City utility commercial service"
STANDARD = "Naperville City utility service equipment"


def request():
    example = Path(__file__).parents[2] / "examples/calculations/naperville-commercial-service-study.json"
    return json.loads(example.read_text(encoding="utf-8"))


def check(result, name):
    return next(item for item in result.checks if item.name == name)


def test_documented_2023_scope_applies_without_changing_arithmetic():
    data = request()
    result = run(NAME, data)
    assert result.code_basis["state"] == "edition_matched"
    assert all(item.passed for item in result.checks)
    assert result.answer["phase_adjusted_ampacity_a"] == "208"
    assert result.answer["conservative_neutral_requirement_a"] == "50"
    assert result.answer["neutral_adjusted_ampacity_a"] == "208"
    assert "26-010" in result.edition_rule_evidence[REVIEW]["locator"]
    assert result.edition_rule_evidence[REVIEW]["authority"] == "Naperville Municipal Code"
    assert result.edition_table_evidence["local_naperville"]["verification"] == (
        "Compared with the published ordinance and utility standards on 2026-11-23")
    assert "Naperville, not checked" not in result.answer
    assert result.inputs["naperville_service"] == data["naperville_service"]
    assert run(NAME, result.inputs).to_dict() == result.to_dict()


@pytest.mark.parametrize(("field", "value", "name"), [
    ("service_wiring_method", "type-se", WIRING),
    ("disconnect_outside", False, DISCONNECT),
    ("disconnect_rating_a", 60, RATING),
    ("standard_meter_socket_confirmed", False, METER),
    ("meter_socket_rating_a", 175, METER),
])
def test_documented_local_conflict_survives_overall_hold(field, value, name):
    data = request()
    data["naperville_service"][field] = value
    result = run(NAME, data)
    assert result.code_basis["state"] == "hold"
    assert check(result, name).state == "fail"
    assert result.edition_table_evidence["local_naperville"]["status"] != "verified"


def test_missing_load_balance_and_disconnect_facts_stay_unknown():
    data = request()
    del data["naperville_service"]["load_balance_source"]
    del data["naperville_service"]["disconnect_on_meter_load_side"]
    result = run(NAME, data)
    assert result.code_basis["state"] == "hold"
    assert any("load-balance basis" in reason for reason in result.code_basis["reasons"])
    assert check(result, DISCONNECT).state == "hold"
    assert "load side" in check(result, DISCONNECT).detail


def test_citations_alone_do_not_establish_that_the_utility_reviewed_the_candidate():
    data = request()
    del data["naperville_service"]["utility_project_records_confirmed"]
    result = run(NAME, data)
    assert result.code_basis["state"] == "hold"
    assert any("Confirm that the DPU-E records" in reason for reason in result.code_basis["reasons"])


def test_utility_references_do_not_override_a_lower_equipment_rating():
    data = request()
    data["service_equipment_limit_a"] = "60"
    result = run(NAME, data)
    assert result.code_basis["state"] == "hold"
    assert check(result, "Naperville utility service equipment rating").state == "fail"
    assert check(result, "Direct service protection").state == "fail"


def test_missing_disconnect_rating_does_not_hide_a_known_equipment_rating_failure():
    data = request()
    data["service_equipment_limit_a"] = "60"
    del data["naperville_service"]["disconnect_rating_a"]
    result = run(NAME, data)
    assert check(result, RATING).state == "hold"
    assert check(result, "Naperville utility service equipment rating").state == "fail"


@pytest.mark.parametrize("field", ["permanent_service", "individual_metered", "handbook_applicability_confirmed"])
def test_unconfirmed_ordinary_service_withholds_meter_assessment(field):
    data = request()
    data["naperville_service"][field] = False
    data["naperville_service"]["standard_meter_socket_confirmed"] = False
    result = run(NAME, data)
    assert result.code_basis["state"] == "hold"
    assert not any(item.name == METER for item in result.checks)


def test_reported_trip_above_utility_service_rating_requires_confirmation():
    data = request()
    data["naperville_service"]["service_rating_a"] = 175
    result = run(NAME, data)
    assert result.code_basis["state"] == "hold"
    assert any("protection device exceeds" in reason for reason in result.code_basis["reasons"])


def test_sub_200_a_service_still_requires_200_a_meter_socket_class():
    data = request()
    data["service_device_a"] = "175"
    for load in data["loads"]:
        load["apparent_va"] = "18000"
    data["naperville_service"].update(service_rating_a=175, meter_socket_rating_a=175)
    result = run(NAME, data)
    assert check(result, METER).state == "fail"
    assert "E50-0020 note 11" in check(result, METER).detail
    data["naperville_service"]["meter_socket_rating_a"] = 200
    assert run(NAME, data).code_basis["state"] == "edition_matched"


@pytest.mark.parametrize(("when", "has_standard"), [("2026-01-31", False), ("2026-02-01", True)])
def test_historical_article_and_utility_standards_have_independent_dates(when, has_standard):
    data = request()
    data.update(permit_date=when, nec_edition=2017, load_basis_edition=2017,
                load_basis="Fictional complete 2017 NEC demand schedule L-01")
    result = run(NAME, data)
    assert result.code_basis["state"] == "hold"
    assert "18-141" in result.edition_rule_evidence[REVIEW]["locator"]
    assert any("Historical NEC 2017" in reason for reason in result.code_basis["reasons"])
    assert (STANDARD in result.edition_rule_evidence) is has_standard
    assert any(item.name == RATING for item in result.checks) is has_standard


def test_earlier_job_does_not_receive_the_published_2021_handbook_findings():
    data = request()
    data.update(permit_date="2019-03-01", nec_edition=2017, load_basis_edition=2017,
                load_basis="Fictional complete 2017 NEC demand schedule L-01")
    data["naperville_service"]["disconnect_outside"] = False
    result = run(NAME, data)
    assert "18-141" in result.edition_rule_evidence[REVIEW]["locator"]
    assert HANDBOOK not in result.edition_rule_evidence
    assert all(item.name != DISCONNECT for item in result.checks)
    assert any("contemporaneous DPU-E handbook" in reason for reason in result.code_basis["reasons"])


@pytest.mark.parametrize(("supply", "state"), [("underground", "fail"), ("overhead", "hold"), (None, "hold")])
def test_naperville_reduced_neutral_uses_the_sourced_utility_detail(supply, state):
    data = request()
    data["neutral_conductor_size"] = "2"
    if supply is None:
        del data["naperville_service"]["service_supply_method"]
    else:
        data["naperville_service"]["service_supply_method"] = supply
    result = run(NAME, data)
    assert result.code_basis["state"] == "hold"
    assert check(result, NEUTRAL).state == state
    assert result.edition_table_evidence["local_naperville"]["status"] != "verified"


@pytest.mark.parametrize(("field", "name"), [
    ("meter_socket_rating_a", METER),
    ("standard_meter_socket_confirmed", METER),
    ("underground_disconnect_approval_source", ROUTE),
    ("service_supply_method", ROUTE),
])
def test_missing_critical_utility_facts_hold(field, name):
    data = request()
    del data["naperville_service"][field]
    result = run(NAME, data)
    assert result.code_basis["state"] == "hold"
    assert check(result, name).state == "hold"


def test_utility_demand_must_fit_the_studied_protection_rating():
    data = request()
    data["service_device_a"] = "150"
    for load in data["loads"]:
        load["apparent_va"] = "15000"
    result = run(NAME, data)
    assert result.code_basis["state"] == "hold"
    assert check(result, "Direct service protection").state == "hold"
    assert any("nominal capacity at the studied 150 A protection" in reason for reason in result.code_basis["reasons"])


@pytest.mark.parametrize(("when", "state"), [("2026-11-23", "edition_matched"), ("2026-11-24", "hold")])
def test_later_adoption_end_preserves_reviewed_jobs_only(monkeypatch, when, state):
    town = local_codes.TOWNS["naperville"]
    prior, current = town["codes"]
    monkeypatch.setitem(town, "codes", [prior, dict(current, until="2027-01-01")])
    result = run(NAME, dict(request(), permit_date=when))
    assert result.code_basis["state"] == state


@pytest.mark.parametrize(("demand", "reason"), [
    ("59.999999999999", "ordinary three-phase"),
    ("72.053314", "exceeds the nominal capacity"),
    ("700", "exceeds the nominal capacity"),
])
def test_utility_demand_must_fit_service_class_and_capacity(demand, reason):
    data = request()
    data["naperville_service"]["utility_demand_kw"] = demand
    result = run(NAME, data)
    assert result.code_basis["state"] == "hold"
    assert any(reason in message for message in result.code_basis["reasons"])


def test_demand_just_below_exact_nominal_ceiling_is_supported():
    data = request()
    data["naperville_service"]["utility_demand_kw"] = "72.053313"
    assert run(NAME, data).code_basis["state"] == "edition_matched"


def test_480v_utility_metering_arrangement_is_held():
    data = request()
    data.update(line_to_line_voltage_v=480, line_to_neutral_voltage_v=277)
    result = run(NAME, data)
    assert result.code_basis["state"] == "hold"
    assert any("208Y/120 V" in reason for reason in result.code_basis["reasons"])


def test_misspelled_utility_fact_is_rejected():
    data = request()
    data["naperville_service"]["disconect_outside"] = True
    with pytest.raises(ValueError, match="disconect_outside"):
        run(NAME, data)
