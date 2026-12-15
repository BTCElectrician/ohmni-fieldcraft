"""Direct service load evidence and fault evidence have independent consequences."""
from copy import deepcopy

import pytest

from ohmni_fieldcraft.services.print_checks import PrintReview, run_review
from ohmni_fieldcraft.services.tools import TOOLS, run

TOOL = "service-protection-2023"


def open_phase():
    facts = deepcopy(TOOLS[TOOL].example)
    facts["phase_conductors"][1]["service_specific_load_and_minimum_confirmed"] = None
    facts.update(available_fault_current_a="23000", edition_adoption_confirmed=True,
                 available_fault_source_ref="Synthetic complete same-terminal maximum study, 23 kA")
    return facts


def test_fault_failure_and_missing_phase_minimum_survive_both_paths():
    facts = open_phase()
    result = run(TOOL, facts)
    assert result.status == "completed"
    values = result.data["values"]
    assert values["disposition"] == "withheld_scope_or_source"
    assert values["candidate_within_direct_current_envelope"] is None
    assert values["required_device_minimum_a"] is None
    assert values["interrupting_rating_not_below_available_fault"] is False
    assert values["equipment_sccr_not_below_available_fault"] is True
    assert "22000 A versus 23000 A" in result.data["markdown"]
    assert "25000 A versus 23000 A" in result.data["markdown"]
    check = {"label": "Synthetic service", "calculator": TOOL, "basis": "confirmed", "inputs": facts,
             "sources": [{"kind": "record", "document": "Synthetic study", "locator": "Maximum fault row"}]}
    review = run_review(PrintReview.model_validate({"checks": [check]}))
    row = review["checks"][0]
    assert review["status"] == row["status"] == "failed"
    assert "22000 A versus 23000 A" in row["reason"]
    assert "L2" in row["reason"] and "minimum unconfirmed" in row["reason"]
    assert row["result"]["data"]["values"] == values
    assert review["release_authorized"] is False


@pytest.mark.parametrize("missing, interrupting, equipment", [
    ("available_fault_complete_maximum_study_confirmed", None, None),
    ("available_fault_at_device_and_equipment_line_terminals_confirmed", None, None),
    ("available_fault_source_ref", None, None),
    ("interrupting_rating_source_ref", None, True),
    ("interrupting_rating_at_actual_voltage_and_application_confirmed", None, True),
    ("equipment_sccr_source_ref", False, None),
    ("equipment_sccr_at_actual_voltage_and_configuration_confirmed", False, None),
])
def test_open_phase_still_requires_independent_fault_evidence(missing, interrupting, equipment):
    values = run(TOOL, {**open_phase(), missing: None}).data["values"]
    assert values["candidate_within_direct_current_envelope"] is None
    assert values["interrupting_rating_not_below_available_fault"] is interrupting
    assert values["equipment_sccr_not_below_available_fault"] is equipment
    assert values["fault_comparison_reasons"]


@pytest.mark.parametrize("missing", ["conductor", "equipment_limit"])
def test_current_upper_bound_evidence_does_not_hide_equipment_failure(missing):
    facts = open_phase()
    facts["phase_conductors"][1]["service_specific_load_and_minimum_confirmed"] = True
    if missing == "conductor":
        facts["phase_conductors"][0]["actual_conductor_terminal_and_adjustment_basis_confirmed"] = None
    else:
        facts["actual_equipment_protection_limit_confirmed"] = False
    facts.update(equipment_sccr_a="20000", equipment_sccr_source_ref="Synthetic 20 kA equipment rating")
    values = run(TOOL, facts).data["values"]
    assert values["candidate_within_direct_current_envelope"] is None
    assert values["equipment_sccr_not_below_available_fault"] is False


@pytest.mark.parametrize("shared", [
    "special_loads_multiple_disconnects_parallel_or_exception_reliance_present",
    "adjustable_setting_series_rating_or_current_limiting_credit_requested",
    "actual_device_standard_rating_voltage_poles_and_listing_confirmed",
    "original_23090a_direct_path_independently_confirmed",
    "single_service_ocpd_in_series_with_each_ungrounded_conductor_confirmed",
    "installation_constraints_independently_confirmed",
])
def test_unconfirmed_shared_scope_still_withholds_both_fault_comparisons(shared):
    values = run(TOOL, {**open_phase(), shared: None}).data["values"]
    assert values["interrupting_rating_not_below_available_fault"] is None
    assert values["equipment_sccr_not_below_available_fault"] is None
    assert any(shared in reason for reason in values["reasons"])
    assert any("L2" in reason for reason in values["reasons"])
