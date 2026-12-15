"""Direct service conductor/equipment envelope; no inferred device or exceptions."""
from decimal import Decimal

from ohmni_calc.service_rating_math import direct_service_current_comparison
from ohmni_fieldcraft.contracts.service_protection import (
    ServiceProtectionInput,
    ServiceProtectionValues,
)


def calculate(request: ServiceProtectionInput) -> ServiceProtectionValues:
    scope_reasons = []
    for name in ("actual_device_standard_rating_voltage_poles_and_listing_confirmed",
                 "original_23090a_direct_path_independently_confirmed",
                 "single_service_ocpd_in_series_with_each_ungrounded_conductor_confirmed",
                 "installation_constraints_independently_confirmed"):
        if getattr(request, name) is not True:
            scope_reasons.append(f"{name}: not independently confirmed.")
    for name in ("special_loads_multiple_disconnects_parallel_or_exception_reliance_present",
                 "adjustable_setting_series_rating_or_current_limiting_credit_requested"):
        if getattr(request, name) is not False:
            scope_reasons.append(f"{name}: present or unknown; unsupported.")
    # These prerequisites establish the ampere envelope only. Fault ratings have their own evidence.
    reasons = list(scope_reasons)
    if request.actual_equipment_protection_limit_confirmed is not True:
        reasons.append("actual_equipment_protection_limit_confirmed: not independently confirmed.")
    for phase in request.phase_conductors:
        if phase.service_specific_load_and_minimum_confirmed is not True:
            reasons.append(f"{phase.phase_id}: independent service-specific device minimum unconfirmed; feeder floor alone is insufficient.")
        if phase.actual_conductor_terminal_and_adjustment_basis_confirmed is not True:
            reasons.append(f"{phase.phase_id}: actual service conductor/termination/adjustment basis unconfirmed.")
    if scope_reasons:
        return ServiceProtectionValues(disposition="withheld_scope_or_source", reasons=reasons)
    lower = upper = fits = None
    if not reasons:
        lower = max(Decimal(p.required_device_minimum_a) for p in request.phase_conductors)
        upper = min(min(Decimal(p.conductor_base_ampacity_a), Decimal(p.conductor_adjusted_ampacity_a))
                    for p in request.phase_conductors)
        rating, equipment = Decimal(request.candidate_rating_a), Decimal(request.equipment_maximum_ocpd_a)
        fits, _ = direct_service_current_comparison(rating, lower, upper, equipment)
    fault_reasons = []
    interrupting = sccr = None
    if (request.available_fault_current_a is None or request.available_fault_at_device_and_equipment_line_terminals_confirmed is not True
            or request.available_fault_complete_maximum_study_confirmed is not True or not request.available_fault_source_ref):
        fault_reasons.append("A separately sourced complete applicable maximum fault study at the actual device and equipment line terminals is missing or unconfirmed; both fault comparisons withheld.")
    else:
        fault = Decimal(request.available_fault_current_a)
        if request.interrupting_rating_a is not None and request.interrupting_rating_source_ref and request.interrupting_rating_at_actual_voltage_and_application_confirmed is True:
            interrupting = Decimal(request.interrupting_rating_a) >= fault
        else:
            fault_reasons.append("Actual-voltage device interrupting rating/source unconfirmed; interrupting comparison withheld.")
        if request.equipment_sccr_a is not None and request.equipment_sccr_source_ref and request.equipment_sccr_at_actual_voltage_and_configuration_confirmed is True:
            sccr = Decimal(request.equipment_sccr_a) >= fault
        else:
            fault_reasons.append("Actual-configuration equipment SCCR/source unconfirmed; equipment fault comparison withheld.")
    return ServiceProtectionValues(disposition="withheld_scope_or_source" if reasons else "direct_service_envelope_study_only",
                                   reasons=reasons,
                                   required_device_minimum_a=format(lower, "f") if lower is not None else None,
                                   direct_conductor_upper_a=format(upper, "f") if upper is not None else None,
                                   equipment_maximum_ocpd_a=None if reasons else request.equipment_maximum_ocpd_a,
                                   candidate_within_direct_current_envelope=fits,
                                   interrupting_rating_not_below_available_fault=interrupting,
                                   equipment_sccr_not_below_available_fault=sccr, fault_comparison_reasons=fault_reasons)
