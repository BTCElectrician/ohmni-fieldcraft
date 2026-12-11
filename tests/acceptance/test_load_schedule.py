"""Traceability and boundaries for supplied load-list arithmetic."""

from copy import deepcopy
from decimal import Inexact, Rounded, localcontext

from ohmni_fieldcraft.services.tools import TOOLS, run


def test_supplied_factors_and_totals_are_traceable():
    request = deepcopy(TOOLS["load-schedule"].example)
    result = run("load-schedule", request)
    assert result.status == "completed"
    assert result.data["values"]["sum_connected_va"] == "15000"
    assert result.data["values"]["sum_supplied_demand_va"] == "14000.0"
    assert result.data["record"]["input_snapshot"]["entries"][0]["continuous_treatment"] == "unknown"
    assert result.data["record"]["ready_as_unfactored_ampacity_input"] is False
    assert "not a service or feeder design" in result.data["markdown"]
    assert "fictional nameplate" in result.data["markdown"]


def test_changed_load_scales_without_rewriting_original():
    request = deepcopy(TOOLS["load-schedule"].example)
    original = run("load-schedule", request)
    request["entries"][0]["connected_va"] = "20000"
    changed = run("load-schedule", request)
    assert original.data["values"]["sum_supplied_demand_va"] == "14000.0"
    assert changed.data["values"]["sum_supplied_demand_va"] == "24000.0"
    assert original.data["record"]["input_sha256"] != changed.data["record"]["input_sha256"]


def test_schedule_does_not_inherit_host_exponent_limits():
    request = deepcopy(TOOLS['load-schedule'].example)
    request['entries'][0]['connected_va'] = '100000'
    expected = run('load-schedule', request)
    assert expected.status == 'completed'
    assert expected.data['values']['sum_connected_va'] == '105000'
    with localcontext() as context:
        context.prec = 4
        context.Emin, context.Emax = -4, 4
        context.traps[Inexact] = context.traps[Rounded] = True
        actual = run('load-schedule', request)
    assert actual.status == 'completed'
    assert actual.data == expected.data


def test_unprovided_or_invalid_factor_cannot_be_invented():
    request = deepcopy(TOOLS["load-schedule"].example)
    del request["entries"][0]["demand_factor"]
    assert run("load-schedule", request).status != "completed"
    request["entries"][0]["demand_factor"] = "1.1"
    assert run("load-schedule", request).status != "completed"


def test_already_factored_provenance_is_preserved_and_handoff_held():
    request = deepcopy(TOOLS["load-schedule"].example)
    request["entries"][0]["continuous_treatment"] = "already_included"
    result = run("load-schedule", request)
    assert result.data["record"]["input_snapshot"]["entries"][0]["continuous_treatment"] == "already_included"
    assert result.data["record"]["demand_factors_already_applied"] is True
    assert result.data["record"]["ready_as_unfactored_ampacity_input"] is False
    assert "avoid applying a continuous multiplier twice" in result.data["markdown"]


def test_factored_schedule_to_real_feeder_consumer_requires_independent_basis():
    request = deepcopy(TOOLS["load-schedule"].example)
    request["entries"][0]["continuous_treatment"] = "already_included"
    schedule = run("load-schedule", request)
    conversion = run("unit-convert", {"value": schedule.data["values"]["sum_supplied_demand_va"],
                                      "source_unit": "VA", "target_unit": "kVA"})
    power_request = {"system": "balanced_three_phase", "voltage_basis": "line_to_line", "voltage_v": "208",
                     "basis": "apparent_power_kva", "value": conversion.data["value"], "scenario_id": "fictional",
                     "source_refs": ["factored schedule"]}
    power = run("electrical-power", power_request)
    feeder = deepcopy(TOOLS["feeder-ampacity"].example)
    feeder.update(continuous_load_a=power.data["values"]["current_a"], noncontinuous_load_a="0",
                  loads_not_already_continuous_factored_confirmed=None)
    result = run("feeder-ampacity", feeder)
    assert result.status == "completed"
    assert result.data["values"]["disposition"] == "withheld_unsupported_or_unknown"
    assert result.data["values"]["adjusted_ampacity_below_requirement"] is None
