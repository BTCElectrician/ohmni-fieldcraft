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
    assert result.data["values"] == {"estimated_drop_percent": "12", "motor_current_falling_drop_percent": "10.714285714286",
                                     "estimate_at_least_100_percent": False, "limit_state": None,
                                     "exceeds_supplied_limit": None}
    assert result.data["record"]["method_id"] == "motor-start.transformer-dip.v2"
    assert result.data["record"]["input_snapshot"] == {
        **request, "limit_percent": None, "limit_source_ref": None}
    markdown = result.data["markdown"]
    assert "does not approve" in markdown
    assert "600 ÷ 250 × 5% = 12%" in markdown
    # The second figure is the most a fixed-impedance motor gives, never called a low end.
    assert "600 × 5% ÷ (250 + 600 × 5%) = 10.714285714286%" in markdown
    assert "different X/R" in markdown and "low end" not in markdown
    assert "Not in either figure: the utility, the wire to the motor and other motors running." in markdown


def limited(limit, **changes):
    request = example()
    request.update(limit_percent=limit, limit_source_ref="practice job's own limit", **changes)
    return run("motor-start", request)


def test_a_supplied_limit_passes_on_the_quick_figure_and_fails_only_on_both():
    passed = limited("12").data
    assert passed["values"]["limit_state"] == "pass" and passed["values"]["exceeds_supplied_limit"] is False
    assert "the transformer's share only" in passed["markdown"]
    marginal = limited("11").data
    assert marginal["values"]["limit_state"] == "marginal" and marginal["values"]["exceeds_supplied_limit"] is None
    failed = limited("10").data
    assert failed["values"]["limit_state"] == "fail" and failed["values"]["exceeds_supplied_limit"] is True
    assert "does not pass this estimate; a study with the real X/R can come out lower" in failed["markdown"]


def test_limit_and_missing_or_invalid_inputs():
    request = example()
    request["transformer_secondary_rated_current_a"] = "0"
    assert run("motor-start", request).status != "completed"
    request = example()
    request["limit_percent"] = "10"
    assert run("motor-start", request).status != "completed"
    request = example()
    del request["locked_rotor_current_a"]
    assert run("motor-start", request).status != "completed"


def test_the_two_figure_check_is_never_harsher_than_the_quick_figure_alone():
    """Over a sweep of real combinations, PASS is where the quick figure alone passed, and FAIL only where it
    failed; the one exception is a quick figure of exactly 100% against a 100% limit, which has broken down."""
    import itertools
    from decimal import Decimal
    for lra, rated, z, limit in itertools.product(("150", "400", "600", "1200", "2400", "4800"), ("125", "250", "625", "1388"),
                                                  ("2.5", "4", "5.75", "7"), ("3", "6", "10", "15", "25", "50", "100")):
        values = limited(limit, locked_rotor_current_a=lra, transformer_secondary_rated_current_a=rated,
                         transformer_impedance_percent=z).data["values"]
        quick = Decimal(lra) / Decimal(rated) * Decimal(z)
        old_failed = quick > Decimal(limit)
        assert (values["limit_state"] == "pass") == (not old_failed), (lra, rated, z, limit)
        if values["limit_state"] == "fail":
            assert old_failed


def test_extreme_approximation_withholds_the_quick_percentage():
    request = example()
    request["locked_rotor_current_a"] = "10000"
    result = run("motor-start", request)
    values = result.data["values"]
    assert values["estimate_at_least_100_percent"] is True and values["estimated_drop_percent"] is None
    assert values["motor_current_falling_drop_percent"] == "66.666666666667"
    assert "200%" not in result.data["markdown"]
    assert "far too big for this transformer" in result.data["markdown"]
    # With a limit it stays a fail, whatever the second figure says.
    assert limited("90", locked_rotor_current_a="10000").data["values"]["limit_state"] == "fail"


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


def test_print_checks_read_the_three_states_as_the_tool_gives_them():
    from ohmni_fieldcraft.services.print_checks import _assessment
    assert _assessment(limited("10"))[0] == "failed"
    status, notes = _assessment(limited("11"))
    assert status == "incomplete" and "marginal" in notes.lower()
    assert _assessment(limited("12"))[0] == "completed"
