"""Independent direct-service envelope answers and source/unsupported holds."""
import copy
import json
from decimal import Decimal
from pathlib import Path

import pytest
from pydantic import ValidationError

from ohmni_fieldcraft.contracts.service_protection import ServiceProtectionInput
from ohmni_fieldcraft.services.service_protection import service_protection

ROOT = Path(__file__).resolve().parents[2]


def example():
    return json.loads((ROOT / "examples/calculations/service-protection.json").read_text(encoding="utf-8"))


def run(data):
    return service_protection(ServiceProtectionInput.model_validate(data))


def test_independent_known_envelope_and_fault_checks():
    result = run(example())
    # Independently max(70,55,60)=70; min(100,80,100,90,100,85)=80.
    assert result.values.required_device_minimum_a == "70"
    assert result.values.direct_conductor_upper_a == "80"
    assert result.values.candidate_within_direct_current_envelope is True
    assert result.values.interrupting_rating_not_below_available_fault is True
    assert result.values.equipment_sccr_not_below_available_fault is True
    assert result.record.input_snapshot["phase_conductors"][1]["required_device_minimum_a"] == "55"
    assert result.record.method_id == "SP01.direct-service-protection.nec-2023.v2"
    assert result.record.reference_sha256
    assert "complete protection" in " ".join(result.record.limitations)
    assert result.values.installation_approved is False
    assert 'Candidate fits the direct current envelope: yes.' in result.markdown
    assert 'Device interrupting rating meets available fault: yes.' in result.markdown


def test_kiloampere_source_to_ampere_fault_consumer():
    from ohmni_fieldcraft.services.tools import TOOLS
    from ohmni_fieldcraft.services.tools import run as run_tool

    description = TOOLS['unit-convert'].input_model.model_json_schema()['properties']
    assert 'kA' in description['source_unit']['description']
    assert 'kA' in description['target_unit']['description']
    rating = run_tool('unit-convert', {'value': '65', 'source_unit': 'kA', 'target_unit': 'A'})
    assert rating.status == 'completed' and Decimal(rating.data['value']) == Decimal(65000)
    fault = run_tool('unit-convert', {'value': '100', 'source_unit': 'kA', 'target_unit': 'A'})
    assert fault.status == 'completed' and Decimal(fault.data['value']) == Decimal(100000)
    data = example()
    data.update(available_fault_current_a=fault.data['value'],
                interrupting_rating_a=rating.data['value'], equipment_sccr_a=rating.data['value'])
    outcome = run(data)
    assert outcome.values.interrupting_rating_not_below_available_fault is False
    assert outcome.values.equipment_sccr_not_below_available_fault is False
    assert outcome.values.candidate_within_direct_current_envelope is True
    data['available_fault_current_a'] = rating.data['value']
    assert run(data).values.interrupting_rating_not_below_available_fault is True


@pytest.mark.parametrize('state', [None, False])
def test_transformer_only_estimate_cannot_become_complete_fault_study(state):
    data = example()
    data['available_fault_source_ref'] = 'Authored ideal transformer-only estimate; other contributions unknown'
    data['available_fault_complete_maximum_study_confirmed'] = state
    result = run(data)
    assert result.values.candidate_within_direct_current_envelope is True
    assert result.values.interrupting_rating_not_below_available_fault is None
    assert result.values.equipment_sccr_not_below_available_fault is None
    assert 'complete applicable maximum fault study' in ' '.join(result.values.fault_comparison_reasons)


@pytest.mark.parametrize(("rating", "expected"), [("69.999999999999", False), ("70", True), ("80", True), ("80.000000000001", False)])
def test_unrounded_rating_boundaries(rating, expected):
    data = example()
    data["candidate_rating_a"] = rating
    assert run(data).values.candidate_within_direct_current_envelope is expected


def test_each_actual_phase_and_equipment_limit_is_independent():
    data = example()
    data["phase_conductors"][2]["conductor_adjusted_ampacity_a"] = "69"
    assert run(data).values.candidate_within_direct_current_envelope is False
    data = example()
    data["equipment_maximum_ocpd_a"] = "69"
    assert run(data).values.candidate_within_direct_current_envelope is False


@pytest.mark.parametrize("field", ["actual_device_standard_rating_voltage_poles_and_listing_confirmed", "actual_equipment_protection_limit_confirmed", "original_23090a_direct_path_independently_confirmed", "single_service_ocpd_in_series_with_each_ungrounded_conductor_confirmed", "installation_constraints_independently_confirmed"])
@pytest.mark.parametrize("state", [None, False])
def test_missing_or_false_source_confirmation_holds(field, state):
    data = example()
    data[field] = state
    assert run(data).values.disposition == "withheld_scope_or_source"
    assert run(data).values.candidate_within_direct_current_envelope is None


@pytest.mark.parametrize("field", ["special_loads_multiple_disconnects_parallel_or_exception_reliance_present", "adjustable_setting_series_rating_or_current_limiting_credit_requested"])
@pytest.mark.parametrize("state", [None, True])
def test_unsupported_and_unknown_scope_holds(field, state):
    data = example()
    data[field] = state
    assert run(data).values.disposition == "withheld_scope_or_source"


@pytest.mark.parametrize("field", ["service_specific_load_and_minimum_confirmed", "actual_conductor_terminal_and_adjustment_basis_confirmed"])
def test_feeder_floor_or_conductor_assertion_without_service_confirmation_holds(field):
    data = example()
    data["phase_conductors"][1][field] = None
    assert run(data).values.disposition == "withheld_scope_or_source"


@pytest.mark.parametrize("field", ["available_fault_current_a", "available_fault_source_ref", "available_fault_at_device_and_equipment_line_terminals_confirmed", "available_fault_complete_maximum_study_confirmed"])
def test_unknown_fault_never_becomes_fault_pass(field):
    data = example()
    data[field] = None
    values = run(data).values
    assert values.candidate_within_direct_current_envelope is True
    assert values.interrupting_rating_not_below_available_fault is None
    assert values.equipment_sccr_not_below_available_fault is None
    assert values.fault_comparison_reasons
    assert 'Device interrupting rating meets available fault: not established.' in run(data).markdown


def test_fault_comparisons_are_distinct_from_each_other_and_thermal():
    data = example()
    data["available_fault_current_a"] = "23000"
    values = run(data).values
    assert values.candidate_within_direct_current_envelope is True
    assert values.interrupting_rating_not_below_available_fault is False
    assert values.equipment_sccr_not_below_available_fault is True
    data["equipment_sccr_at_actual_voltage_and_configuration_confirmed"] = None
    assert run(data).values.equipment_sccr_not_below_available_fault is None
    data["available_fault_current_a"] = "25000"
    assert run(data).values.equipment_sccr_not_below_available_fault is None
    data["equipment_sccr_at_actual_voltage_and_configuration_confirmed"] = True
    assert run(data).values.equipment_sccr_not_below_available_fault is True


def test_fault_comparison_keeps_exact_equality_boundary():
    data = example()
    data.update(available_fault_current_a='10000', interrupting_rating_a='10000', equipment_sccr_a='10000')
    equal = run(data).values
    assert equal.interrupting_rating_not_below_available_fault is True
    assert equal.equipment_sccr_not_below_available_fault is True
    data['available_fault_current_a'] = '10000.000000000001'
    above = run(data).values
    assert above.interrupting_rating_not_below_available_fault is False
    assert above.equipment_sccr_not_below_available_fault is False


@pytest.mark.parametrize("bad", ["0", "-1", "NaN", "Infinity", "1e5", 100])
def test_invalid_supplied_ratings_rejected(bad):
    data = example()
    data["candidate_rating_a"] = bad
    with pytest.raises(ValidationError):
        run(data)


def test_phase_inventory_is_complete_and_unique():
    original = example()
    for phases in [original["phase_conductors"][:2], [original["phase_conductors"][0]] * 3]:
        data = copy.deepcopy(original)
        data["phase_conductors"] = phases
        with pytest.raises(ValidationError):
            run(data)
    original["system"] = "single_phase"
    original["phase_conductors"] = original["phase_conductors"][:2]
    assert run(original).values.candidate_within_direct_current_envelope is True
    original["phase_conductors"] = original["phase_conductors"][:1]
    with pytest.raises(ValidationError):
        run(original)


def test_source_notes_and_device_scope_not_inferred():
    for field, value in [("candidate_rating_source_ref", " "), ("candidate_kind", "adjustable_trip_breaker")]:
        data = example()
        data[field] = value
        with pytest.raises(ValidationError):
            run(data)
