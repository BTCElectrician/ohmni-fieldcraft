"""2023 feeder scope, independent arithmetic, shared branch regression and CLI pairing."""

import json
import subprocess
import sys
from decimal import ROUND_DOWN, ROUND_UP, Decimal, localcontext
from pathlib import Path

import pytest

from ohmni_fieldcraft.calculations.branch_ampacity import calculate as branch_calculate
from ohmni_fieldcraft.contracts.branch_ampacity import BranchAmpacityInput
from ohmni_fieldcraft.contracts.feeder_ampacity import FeederAmpacityInput
from ohmni_fieldcraft.services.feeder_ampacity import feeder_ampacity
from ohmni_fieldcraft.services.tools import run

ROOT = Path(__file__).resolve().parents[2]


def example(**changes):
    request = json.loads((ROOT / "examples/calculations/feeder-ampacity.json").read_text(encoding="utf-8"))
    request.update(changes)
    return request


def factors(**changes):
    request = example(supplied_adjusted_ampacity_a=None, adjustment_base_ampacity_a="175",
                      temperature_correction_factor="0.95", conductor_count_adjustment_factor="0.8",
                      adjustment_factors_source_ref="Invented base/factors for arithmetic only, NOT table values")
    request.update(changes)
    return request


def test_independent_ordinary_example_and_separate_ampacity_bases():
    result = feeder_ampacity(FeederAmpacityInput(**example()))
    assert result.values.ordinary_load_floor_a == "140"  # 40 + 1.25 * 80.
    assert result.values.post_adjustment_load_requirement_a == "120"
    assert result.values.adjusted_ampacity_used_a == "130"
    assert result.values.supplied_base_ampacity_below_floor is False
    assert result.values.adjusted_ampacity_below_requirement is False
    assert result.values.disposition == "ordinary_feeder_study_only"
    assert result.values.complete_feeder_sizing is False
    assert result.values.adoption_confirmed_by_input is None
    assert result.record.engineering_use_approved is False
    assert "40 + 1.25 × 80 = 140 A" in result.markdown
    assert "80 + 40 = 120 A" in result.markdown
    assert result.record.input_sha256 in result.markdown and result.record.reference_sha256 in result.markdown
    assert "310.14" in result.markdown.replace("\\", "") and "fourth exception" in result.markdown


@pytest.mark.parametrize(("base", "adjusted", "below_first", "below_second"), [
    ("140", "120", False, False), ("139.999999999999", "120", True, False),
    ("140", "119.999999999999", False, True), ("145", "130", False, False),
])
def test_each_comparison_uses_its_own_unrounded_basis(base, adjusted, below_first, below_second):
    result = feeder_ampacity(FeederAmpacityInput(**example(supplied_31014_ampacity_a=base, supplied_adjusted_ampacity_a=adjusted)))
    assert result.values.supplied_base_ampacity_below_floor is below_first
    assert result.values.adjusted_ampacity_below_requirement is below_second


def test_zero_continuous_keeps_only_the_maximum_load_check():
    result = feeder_ampacity(FeederAmpacityInput(**example(continuous_load_a="0", noncontinuous_load_a="120")))
    assert result.values.ordinary_load_floor_a is None
    assert result.values.supplied_base_ampacity_below_floor is None
    assert result.values.post_adjustment_load_requirement_a == "120"
    assert result.values.adjusted_ampacity_below_requirement is False
    assert "explicitly 0 A" in result.markdown


def test_sourced_factor_mode_and_shared_branch_math_equivalence():
    request = factors()
    result = feeder_ampacity(FeederAmpacityInput(**request))
    assert result.values.adjusted_ampacity_used_a == "133"  # 175 * .95 * .8, authored inputs.
    branch = branch_calculate(BranchAmpacityInput(**{key: request[key] for key in BranchAmpacityInput.model_fields if key in request}))
    assert result.values.ordinary_load_floor_a == branch["ordinary_31014_load_floor_a"]
    assert result.values.post_adjustment_load_requirement_a == branch["adjusted_maximum_load_requirement_a"]
    assert result.values.adjusted_ampacity_used_a == branch["adjusted_ampacity_used_a"]
    assert result.values.supplied_base_ampacity_below_floor == branch["supplied_31014_ampacity_below_floor"]
    assert result.values.adjusted_ampacity_below_requirement == branch["adjusted_ampacity_below_requirement"]


@pytest.mark.parametrize("field", ["article220_calculated_loads_confirmed", "loads_not_already_continuous_factored_confirmed",
                                  "load_basis_confirmed", "same_conductor_confirmed", "adjustment_scope_confirmed"])
@pytest.mark.parametrize("state", [None, False])
def test_missing_mandatory_calculation_or_ampacity_basis_withholds_comparisons(field, state):
    result = feeder_ampacity(FeederAmpacityInput(**example(**{field: state})))
    assert result.values.disposition == "withheld_unsupported_or_unknown"
    assert result.values.supplied_base_ampacity_below_floor is None
    assert result.values.adjusted_ampacity_below_requirement is None
    assert result.values.reasons


@pytest.mark.parametrize("field", ["special_load_rule", "parallel_conductors_present", "service_conductor_minimum_2152C_applies"])
@pytest.mark.parametrize("state", [None, True])
def test_special_or_unknown_feeder_conditions_are_not_silently_ordinary(field, state):
    result = feeder_ampacity(FeederAmpacityInput(**example(**{field: state})))
    assert result.values.ordinary_path_supported_by_inputs is False
    assert result.values.adjusted_ampacity_below_requirement is None


@pytest.mark.parametrize("field", ["rely_on_100_percent_exception", "rely_on_pressure_connector_exception", "rely_on_grounded_conductor_exception"])
def test_requested_exception_withheld_but_unknown_unused_eligibility_does_not_block(field):
    blocked = feeder_ampacity(FeederAmpacityInput(**example(**{field: True})))
    assert blocked.values.adjusted_ampacity_below_requirement is None
    assert blocked.values.disposition == "withheld_unsupported_or_unknown"
    ordinary = feeder_ampacity(FeederAmpacityInput(**example(**{field: None})))
    assert ordinary.values.ordinary_path_supported_by_inputs is True


@pytest.mark.parametrize("role", [None, "grounded", "equipment_ground"])
def test_neutral_and_grounded_conductor_requirements_are_not_reused_for_phase_comparison(role):
    result = feeder_ampacity(FeederAmpacityInput(**example(feeder_conductor_role=role)))
    assert result.values.adjusted_ampacity_below_requirement is None and result.values.reasons


@pytest.mark.parametrize("adoption", [None, False, True])
def test_adoption_is_a_separate_assertion_not_a_study_arithmetic_gate(adoption):
    result = feeder_ampacity(FeederAmpacityInput(**example(edition_adoption_confirmed=adoption)))
    assert result.values.ordinary_load_floor_a == "140"
    assert result.values.disposition == "ordinary_feeder_study_only"
    assert result.values.adoption_confirmed_by_input is adoption


def test_caller_context_isolation_and_unrounded_comparison():
    baseline = feeder_ampacity(FeederAmpacityInput(**factors()))
    for rounding in [ROUND_DOWN, ROUND_UP]:
        with localcontext() as context:
            context.prec = 4
            context.rounding = rounding
            assert feeder_ampacity(FeederAmpacityInput(**factors())) == baseline
            assert context.prec == 4 and context.rounding == rounding
    small = feeder_ampacity(FeederAmpacityInput(**example(continuous_load_a="0.000000000001", noncontinuous_load_a="0",
                          supplied_31014_ampacity_a="0.000000000001", supplied_adjusted_ampacity_a="0.000000000001")))
    assert small.values.ordinary_load_floor_a == "0.000000000001"
    assert small.values.supplied_base_ampacity_below_floor is True


@pytest.mark.parametrize(("field", "value"), [
    ("nominal_voltage_v", "0"), ("nominal_voltage_v", "1000.000000000001"),
    ("continuous_load_a", 80), ("noncontinuous_load_a", "-1"),
    ("article220_calculation_source_ref", " "), ("ordinary_path_selected", "true"),
    ("feeder_conductor_role", "service_conductor"), ("supplied_31014_ampacity_a", "0"),
])
def test_invalid_inputs_return_no_result(field, value):
    result = run("feeder-ampacity", example(**{field: value}))
    assert result.status == "invalid_input" and not result.data


def test_dc_voltage_scope_and_inert_source_labels():
    request = example(system="dc", nominal_voltage_v="1500")
    assert run("feeder-ampacity", request).status == "completed"
    request["nominal_voltage_v"] = "1500.000000000001"
    assert run("feeder-ampacity", request).status == "invalid_input"
    hostile = '<script>bad</script>\n[choose](javascript:bad)'
    result = feeder_ampacity(FeederAmpacityInput(**example(conductor_description=hostile,
                             article220_calculation_source_ref="https://[malformed")))
    assert "<script>" not in result.markdown and "[choose](javascript:" not in result.markdown
    assert result.record.input_snapshot["conductor_description"] == hostile


def test_missing_load_is_not_inferred_and_factor_modes_remain_exclusive():
    request = example(); del request["continuous_load_a"]
    assert run("feeder-ampacity", request).status == "invalid_input"
    request = factors(supplied_adjusted_ampacity_a="130")
    assert run("feeder-ampacity", request).status == "invalid_input"


def test_cli_paired_feeder_receipt_keeps_confirmed_input(tmp_path):
    path = tmp_path / "fictional feeder.json"
    path.write_text(json.dumps(example()), encoding="utf-8")
    before = path.read_bytes()
    command = [sys.executable, "-m", "ohmni_fieldcraft.cli.main", "calculate", "feeder-ampacity", "--input", str(path)]
    result = subprocess.run(command + ["--output-directory", str(tmp_path / "saved")], capture_output=True, text=True, timeout=15, check=True, encoding="utf-8")
    envelope = json.loads(result.stdout)
    paths = {Path(value).name: Path(value) for value in envelope["artifact_refs"]}
    assert paths["sheet.md"].read_text(encoding="utf-8") == envelope["data"]["markdown"]
    assert json.loads(paths["result.json"].read_text(encoding="utf-8")) == envelope["data"]
    assert run("feeder-ampacity", json.loads(paths["input.json"].read_text(encoding="utf-8"))).data == envelope["data"]
    sheet = subprocess.run(command + ["--format", "markdown"], capture_output=True, text=True, timeout=15, check=True, encoding="utf-8")
    assert sheet.stdout.rstrip() == envelope["data"]["markdown"].rstrip()
    assert path.read_bytes() == before
    assert Decimal(envelope["data"]["values"]["ordinary_load_floor_a"]) == 140
