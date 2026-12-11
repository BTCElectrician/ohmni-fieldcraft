"""Benchmarks and guardrails for the public voltage-drop tool."""

from decimal import Decimal

from ohmni_fieldcraft.services.tools import TOOLS, run


def example(**changes):
    request = {**TOOLS["voltage-drop-given-impedance"].example, **changes}
    return run("voltage-drop-given-impedance", request)


def test_southwire_example_and_source_denominator():
    result = example()
    assert result.status == "completed"
    values = result.data["values"]
    assert abs(Decimal(values["drop_v"]) - Decimal("23.5")) < Decimal("0.1")
    assert Decimal(values["drop_percent_of_source"]) < Decimal("5.64")
    assert "engineering use is not approved" in result.data["markdown"]
    assert result.data["record"]["input_snapshot"]["power_factor_lagging"] == "0.8"


def test_single_phase_exact_and_length_scaling():
    request = {"system": "single_phase_two_wire", "source_voltage_v": "240", "current_a": "100",
                   "one_way_length_ft": "100", "resistance_ohm_per_1000ft": "0.1",
                   "reactance_ohm_per_1000ft": "0", "power_factor_lagging": "1"}
    first = example(**request).data["values"]
    second = example(**{**request, "one_way_length_ft": "240"}).data["values"]
    assert first["drop_v"] == "2"
    assert second["drop_v"] == "4.8"
    assert second["estimated_load_voltage_v"] == "235.2"


def test_limit_is_optional_and_strictly_exceeded_before_rounding():
    request = {"system": "single_phase_two_wire", "source_voltage_v": "200", "current_a": "100",
                   "one_way_length_ft": "100", "resistance_ohm_per_1000ft": "0.1",
                   "reactance_ohm_per_1000ft": "0", "power_factor_lagging": "1"}
    assert example(**request).data["values"]["exceeds_supplied_limit"] is None
    assert example(**request, limit_percent="1", limit_source_ref="fictional").data["values"]["exceeds_supplied_limit"] is False
    assert example(**request, limit_percent="0.999999999999", limit_source_ref="fictional").data["values"]["exceeds_supplied_limit"] is True
    assert example(**request, limit_percent="1").status != "completed"


def test_unsupported_and_invalid_inputs_do_not_calculate():
    for change in ({"system": "split_phase"}, {"power_factor_lagging": "0"},
                   {"source_voltage_v": "0"}, {"one_way_length_ft": "-1"},
                   {"power_factor_lagging": "1.1"}, {"reactance_ohm_per_1000ft": None},
                   {"source_voltage_v": "NaN"}, {"impedance_source_ref": "   "}):
        assert example(**change).status != "completed"


def test_impossible_estimate_withheld():
    result = example(current_a="999999", source_voltage_v="1")
    assert result.data["values"]["estimated_load_voltage_v"] is None
    assert "withheld" in result.data["markdown"]
