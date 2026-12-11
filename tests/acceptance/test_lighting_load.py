"""Independent office minimum-component math and the already-factored ampacity handoff."""

import json
import subprocess
import sys
from copy import deepcopy
from decimal import ROUND_DOWN, ROUND_UP, localcontext
from fractions import Fraction
from pathlib import Path

import pytest

from ohmni_fieldcraft.contracts.lighting_load import LightingLoadInput
from ohmni_fieldcraft.services.lighting_load import lighting_load
from ohmni_fieldcraft.services.tools import TOOLS, run

ROOT = Path(__file__).resolve().parents[2]


def example(**changes):
    request = json.loads((ROOT / "examples/calculations/lighting-load.json").read_text(encoding="utf-8"))
    request.update(changes)
    return request


def test_independent_invented_values_no_table_and_no_second_continuous_factor():
    result = lighting_load(LightingLoadInput(**example()))
    assert result.values.source_minimum_lighting_va == "2700"
    assert result.values.after_supplied_demand_va == "2349"
    assert result.values.after_supplied_demand_kva == "2.349"
    assert result.values.source_continuous_multiplier_already_included is True
    assert result.values.additional_continuous_multiplier_applied is False
    assert result.values.ready_as_unfactored_ampacity_input is False
    assert result.values.unfactored_continuous_split_established_here is False
    assert result.values.complete_lighting_or_service_sizing is False
    assert result.values.disposition == "ordinary_office_minimum_study_only"
    assert "NOT an actual" in result.record.input_snapshot["unit_load_source_ref"]
    assert result.record.engineering_use_approved is False
    assert "1000 ft² × 2.7 VA/ft² = 2700 VA" in result.markdown
    assert "2700 VA × 87% = 2349 VA" in result.markdown
    assert result.record.input_sha256 in result.markdown and result.record.reference_sha256 in result.markdown
    assert "handoff: WITHHELD" in result.markdown


def test_decimal_calculation_independently_with_rational_numbers():
    request = example(floor_area_ft2="123.456", supplied_unit_load_va_per_ft2="2.3456", supplied_demand_percent="87.6543")
    result = lighting_load(LightingLoadInput(**request))
    minimum = Fraction("123.456") * Fraction("2.3456")
    demand = minimum * Fraction("87.6543") / 100
    assert abs(Fraction(result.values.source_minimum_lighting_va) - minimum) < Fraction(1, 2_000_000_000_000)
    assert abs(Fraction(result.values.after_supplied_demand_va) - demand) < Fraction(1, 2_000_000_000_000)


@pytest.mark.parametrize("field", ["office_classification_confirmed", "floor_area_2205C_basis_confirmed",
                                  "source_values_and_footnotes_confirmed", "whole_component_all_other_demand_category_confirmed",
                                  "general_lighting_minimum_component_only_confirmed"])
@pytest.mark.parametrize("state", [None, False])
def test_exact_occupancy_demand_and_area_sources_must_be_confirmed(field, state):
    result = lighting_load(LightingLoadInput(**example(**{field: state})))
    assert result.values.source_minimum_lighting_va is None and result.values.after_supplied_demand_va is None
    assert result.values.disposition == "withheld_unsupported_or_unknown" and result.values.reasons


@pytest.mark.parametrize("field", ["mixed_or_other_occupancy_present", "energy_code_alternative_requested",
                                  "tiered_or_exceptional_demand_requested", "show_window_track_or_special_load_included",
                                  "actual_connected_load_aggregation_requested", "apply_additional_continuous_multiplier"])
@pytest.mark.parametrize("state", [None, True])
def test_no_unsupported_scope_or_double_factoring_produces_a_component_result(field, state):
    result = lighting_load(LightingLoadInput(**example(**{field: state})))
    assert result.values.source_minimum_lighting_va is None and result.values.after_supplied_demand_va is None
    assert result.values.ready_as_unfactored_ampacity_input is False
    assert result.values.disposition == "withheld_unsupported_or_unknown"


@pytest.mark.parametrize("adoption", [None, False, True])
def test_adoption_does_not_change_minimum_component_study(adoption):
    result = lighting_load(LightingLoadInput(**example(edition_adoption_confirmed=adoption)))
    assert result.values.after_supplied_demand_va == "2349"
    assert result.values.disposition == "ordinary_office_minimum_study_only"
    assert not result.record.engineering_use_approved


def test_decimal_context_does_not_change_result():
    expected = lighting_load(LightingLoadInput(**example()))
    for rounding in [ROUND_DOWN, ROUND_UP]:
        with localcontext() as context:
            context.prec = 4
            context.rounding = rounding
            assert lighting_load(LightingLoadInput(**example())) == expected
            assert context.prec == 4 and context.rounding == rounding


def test_produced_already_factored_value_is_held_by_actual_ampacity_consumers():
    lighting = lighting_load(LightingLoadInput(**example()))
    power = run("electrical-power", {"system": "single_phase", "voltage_basis": "across_single_phase_load",
                "voltage_v": "240", "basis": "apparent_power_kva", "value": lighting.values.after_supplied_demand_kva,
                "scenario_id": "authored handoff control", "source_refs": ["already continuous-factored lighting output; not an unfactored current basis"]})
    assert power.status == "completed"
    current = power.data["values"]["current_a"]
    for tool in ["branch-ampacity-2023", "feeder-ampacity"]:
        for confirmation in [False, None]:
            request = deepcopy(TOOLS[tool].example)
            request.update(continuous_load_a=current, noncontinuous_load_a="0",
                           loads_not_already_continuous_factored_confirmed=confirmation,
                           load_source_ref="Negative handoff control: current from already-factored lighting output; no independent unfactored split")
            result = run(tool, request)
            assert result.status == "completed"
            assert result.data["values"]["adjusted_ampacity_below_requirement"] is None
            if tool == "branch-ampacity-2023":
                assert result.data["values"]["supplied_31014_ampacity_below_floor"] is None
            else:
                assert result.data["values"]["supplied_base_ampacity_below_floor"] is None
                assert result.data["values"]["ordinary_path_supported_by_inputs"] is False
    legacy = deepcopy(TOOLS["branch-ampacity-2023"].example)
    legacy.pop("loads_not_already_continuous_factored_confirmed", None)
    assert run("branch-ampacity-2023", legacy).data["values"]["adjusted_ampacity_below_requirement"] is None


@pytest.mark.parametrize(("field", "value"), [
    ("reference_edition", "2020"), ("occupancy_family", "warehouse"), ("demand_basis", "tiered"),
    ("supplied_demand_category", "hotels"), ("floor_area_ft2", "0"), ("floor_area_ft2", 1000),
    ("supplied_unit_load_va_per_ft2", "-1"), ("supplied_demand_percent", "0"),
    ("supplied_demand_percent", "100.000000000001"), ("unit_load_source_ref", " "),
    ("ordinary_table_path_selected", "true"),
])
def test_invalid_or_outside_method_inputs_return_no_result(field, value):
    result = run("lighting-load-2023", example(**{field: value}))
    assert result.status == "invalid_input" and not result.data


def test_missing_selected_values_are_not_inferred_and_labels_are_inert():
    request = example(); del request["supplied_unit_load_va_per_ft2"]
    assert run("lighting-load-2023", request).status == "invalid_input"
    hostile = '<script>bad</script>\n[approve](javascript:bad)'
    result = lighting_load(LightingLoadInput(**example(occupancy_description=hostile,
                           unit_load_source_ref="https://[malformed")))
    assert "<script>" not in result.markdown and "[approve](javascript:" not in result.markdown
    assert result.record.input_snapshot["occupancy_description"] == hostile


def test_cli_paired_component_preserves_factored_provenance(tmp_path):
    path = tmp_path / "invented office component.json"
    path.write_text(json.dumps(example()), encoding="utf-8")
    before = path.read_bytes()
    command = [sys.executable, "-m", "ohmni_fieldcraft.cli.main", "calculate", "lighting-load-2023", "--input", str(path)]
    result = subprocess.run(command + ["--output-directory", str(tmp_path / "saved")], capture_output=True, text=True, timeout=15, check=True, encoding="utf-8")
    envelope = json.loads(result.stdout)
    refs = {Path(value).name: Path(value) for value in envelope["artifact_refs"]}
    assert json.loads(refs["result.json"].read_text(encoding="utf-8")) == envelope["data"]
    assert refs["sheet.md"].read_text(encoding="utf-8") == envelope["data"]["markdown"]
    assert run("lighting-load-2023", json.loads(refs["input.json"].read_text(encoding="utf-8"))).data == envelope["data"]
    assert envelope["data"]["values"]["ready_as_unfactored_ampacity_input"] is False
    assert envelope["data"]["values"]["source_continuous_multiplier_already_included"] is True
    assert path.read_bytes() == before
