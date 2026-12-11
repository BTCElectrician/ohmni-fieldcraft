"""Independent comparisons of supplied constraints, not code-rule selection."""

from copy import deepcopy

from ohmni_fieldcraft.services.tools import TOOLS, run


def request():
    drop = {**TOOLS["voltage-drop-given-impedance"].example, "limit_percent": "5", "limit_source_ref": "fictional limit"}
    first = {"label": "option A", "allowable_ampacity_a": "200", "ampacity_source_ref": "supplied A", "voltage_drop": drop}
    second = {"label": "option B", "allowable_ampacity_a": "300", "ampacity_source_ref": "supplied B", "voltage_drop": deepcopy(drop)}
    second["voltage_drop"]["one_way_length_ft"] = "100"
    return {"scenario_id": "practice", "required_ampacity_a": "250", "required_ampacity_source_ref": "supplied demand", "confirmed_distinct_circuit_scenarios": True, "options": [first, second]}


def test_independent_constraints_are_not_conflated():
    result = run("conductor-options", request())
    assert result.status == "completed"
    first, second = result.data["values"]
    assert first["ampacity_below_supplied_requirement"] is True
    assert first["voltage_drop"]["exceeds_supplied_limit"] is True
    assert second["ampacity_below_supplied_requirement"] is False
    assert second["voltage_drop"]["exceeds_supplied_limit"] is False
    assert result.data["record"]["engineering_use_approved"] is False
    assert "no conductor is selected" in result.data["markdown"]


def test_missing_drop_limit_stays_unresolved_and_equal_ampacity_passes():
    req = request()
    req["options"][0]["allowable_ampacity_a"] = "250"
    req["options"][0]["voltage_drop"]["limit_percent"] = None
    req["options"][0]["voltage_drop"]["limit_source_ref"] = None
    first = run("conductor-options", req).data["values"][0]
    assert first["ampacity_below_supplied_requirement"] is False
    assert first["voltage_drop"]["exceeds_supplied_limit"] is None


def test_bad_ampacity_or_impedance_blocks_result():
    req = request()
    req["options"][0]["allowable_ampacity_a"] = "0"
    assert run("conductor-options", req).status != "completed"
    req = request()
    req["options"][0]["voltage_drop"]["power_factor_lagging"] = "1.1"
    assert run("conductor-options", req).status != "completed"


def test_changed_circuit_requires_confirmation_and_is_prominent():
    req = request()
    req["options"][1]["voltage_drop"]["one_way_length_ft"] = "750"
    req["options"][1]["voltage_drop"]["source_voltage_v"] = "480"
    req["confirmed_distinct_circuit_scenarios"] = False
    assert run("conductor-options", req).status != "completed"
    req["confirmed_distinct_circuit_scenarios"] = True
    result = run("conductor-options", req)
    assert result.status == "completed"
    assert "Confirmed comparison across distinct circuit scenarios" in result.data["markdown"]
    assert "source voltage v" in result.data["markdown"]


def test_same_circuit_allows_different_conductor_impedance_without_confirmation():
    req = request()
    req["confirmed_distinct_circuit_scenarios"] = False
    req["options"][1]["voltage_drop"]["one_way_length_ft"] = "750.0"
    req["options"][1]["voltage_drop"]["resistance_ohm_per_1000ft"] = "0.04"
    result = run("conductor-options", req)
    assert result.status == "completed"
    assert "Confirmed comparison across distinct circuit scenarios" not in result.data["markdown"]
