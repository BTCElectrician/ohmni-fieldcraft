from copy import deepcopy

import pytest

import ohmni_calc
from ohmni_calc.core import Result


@pytest.mark.parametrize("name", sorted(ohmni_calc.REGISTRY))
def test_answer_precedes_arithmetic_without_losing_steps(name):
    result = ohmni_calc.run(name, deepcopy(ohmni_calc.REGISTRY[name]["example"]))
    lines = result.worksheet().splitlines()
    assert lines.index("The answer") < lines.index("What you gave me") < lines.index("The work")
    for number, step in enumerate(result.steps, 1):
        assert f"  {number}. {step.label}" in lines
    for check in result.checks:
        assert f"  [{check.state.upper()}] {check.name}. {check.detail}".rstrip() in lines


def test_one_line_opens_with_the_failed_boards():
    name = "one-line-study"
    lines = ohmni_calc.run(name, deepcopy(ohmni_calc.REGISTRY[name]["example"])).worksheet().splitlines()
    problem_boards = next(i for i, line in enumerate(lines) if "boards with a problem" in line)
    assert problem_boards < 15
    assert "DP-2 (fault over rating)" in lines[problem_boards]
    assert "LP-3A (drop 5.27%" in lines[problem_boards]


def test_code_reference_and_pulling_assumptions_have_distinct_sources():
    name = "pulling-tension"
    inputs = deepcopy(ohmni_calc.REGISTRY[name]["example"])
    result = ohmni_calc.run(name, dict(inputs, nec_edition=2020))
    text = result.worksheet()
    verification = text.split("TABLE VALUES NOT YET CHECKED\n", 1)[1].split("\n\n", 1)[0]
    assert text.index("CODE CHECK ON HOLD.") < text.index("The answer")
    assert "lubricant maker. (pulling_friction)" in verification
    assert "feed setup. Confirm reel drag" in verification
    assert "NEC 2023 locator: Chapter 9, Table 4" in verification
    assert "Checked against the printed 2023 NEC only" in text
    assert "[PASS]" not in text


def test_supply_friction_has_no_implied_data_sheet():
    name = "pulling-tension"
    inputs = deepcopy(ohmni_calc.REGISTRY[name]["example"])
    result = ohmni_calc.run(name, dict(inputs, friction=0.50))
    assert result.answer["friction"] == "0.50 as supplied for a lubricated pull"
    assert "Friction 0.50 as supplied for a lubricated pull." in result.figure_svg
    assert "off the lube maker" not in result.worksheet() + result.figure_svg


def test_check_order_keeps_fail_and_hold_ahead_of_pass():
    result = Result("example", "Example", {}, {"sized load": "25 A"})
    result.check("Voltage drop", True, "Within the stated limit.")
    result.check("Equipment rating", False, "Rating evidence missing.", state="hold")
    result.check("Breaker", False, "Below the measured load.")
    lines = result.worksheet().splitlines()
    assert lines.index("  [FAIL] Breaker. Below the measured load.") < lines.index("The answer")
    assert lines.index("  [HOLD] Equipment rating. Rating evidence missing.") < lines.index("The answer")
    assert lines.index("The answer") < lines.index("  [PASS] Voltage drop. Within the stated limit.")


@pytest.mark.parametrize("name,reference", [
    ("arc-flash-prep", "arc_flash_model_range"),
    ("one-line-study", "motor_contribution_multiplier"),
    ("trapeze-weight", "pipe_ends_at_hanger_factor"),
])
def test_non_code_sources_are_not_named_as_code_tables_on_hold(name, reference):
    result = ohmni_calc.run(name, dict(ohmni_calc.REGISTRY[name]["example"], nec_edition=2020))
    assert result.code_basis["state"] == "hold"
    assert f"{reference} uses NEC" not in result.worksheet()
    assert f"{reference} was used in the 2023 study" in result.worksheet()


@pytest.mark.parametrize("name", ["panel-schedule-loads", "commercial-service-study"])
def test_no_dual_edition_claim_when_no_supported_calculation_method(name):
    result = ohmni_calc.run(name, dict(ohmni_calc.REGISTRY[name]["example"], nec_edition=2020))
    assert result.code_basis["state"] == "hold"
    assert result.code_basis["calculation_edition"] is None
    assert "No supported calculation edition" in result.worksheet()
    assert "Every item is also worked" not in result.worksheet()


def test_held_pull_keeps_direction_and_verdict_provisional():
    name = "pulling-tension"
    result = ohmni_calc.run(name, dict(ohmni_calc.REGISTRY[name]["example"], nec_edition=2020))
    assert result.answer["verdict"].startswith("On hold. Provisional comparison")
    assert result.answer["pull from"].startswith("On hold. Provisional comparison")
    assert not any(check.passed for check in result.checks)
