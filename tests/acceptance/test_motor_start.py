"""Bounded motor-start estimate, with no inferred input or limit."""

from copy import deepcopy
from decimal import Inexact, Rounded, localcontext

from ohmni_fieldcraft.services.tools import TOOLS, run


def example():
    return deepcopy(TOOLS["motor-start"].example)


def test_simple_derived_example_and_no_limit():
    request = example()
    result = run("motor-start", request)
    assert result.status == "completed"
    assert result.data["values"] == {"estimated_drop_percent": "12", "exceeds_supplied_limit": None,
                                     "estimate_at_least_100_percent": False}
    assert result.data["record"]["input_snapshot"] == {
        **request, "limit_percent": None, "limit_source_ref": None}
    assert "does not approve" in result.data["markdown"]


def test_limit_and_missing_or_invalid_inputs():
    request = example()
    request.update(limit_percent="12", limit_source_ref="fictional limit")
    assert run("motor-start", request).data["values"]["exceeds_supplied_limit"] is False
    request["limit_percent"] = "11"
    assert run("motor-start", request).data["values"]["exceeds_supplied_limit"] is True
    request["transformer_secondary_rated_current_a"] = "0"
    assert run("motor-start", request).status != "completed"
    request = example()
    request["limit_percent"] = "10"
    assert run("motor-start", request).status != "completed"
    request = example()
    del request["locked_rotor_current_a"]
    assert run("motor-start", request).status != "completed"


def test_extreme_approximation_is_flagged():
    request = example()
    request["locked_rotor_current_a"] = "10000"
    result = run("motor-start", request)
    assert result.data["values"]["estimate_at_least_100_percent"] is True
    assert "at least 100%" in result.data["markdown"]


def test_repeating_motor_start_estimate_ignores_host_decimal_traps():
    request = example()
    request.update(locked_rotor_current_a='100', transformer_secondary_rated_current_a='3')
    expected = run('motor-start', request)
    assert expected.status == 'completed'
    with localcontext() as context:
        context.prec = 4
        context.traps[Inexact] = context.traps[Rounded] = True
        actual = run('motor-start', request)
    assert actual.status == 'completed'
    assert actual.data == expected.data
