"""Service-specific thresholds and supplied ratings around the established ordinary load basis."""
from decimal import ROUND_HALF_EVEN, Decimal, localcontext

from ohmni_fieldcraft.calculations.ampacity_math import (
    adjusted_ampacity,
    ordinary_load_requirements,
)
from ohmni_fieldcraft.calculations.commercial_feeder import calculate as establish_load_basis
from ohmni_fieldcraft.calculations.commercial_feeder import unrounded_loads
from ohmni_fieldcraft.calculations.electrical_power import (
    PRECISION,
    apparent_power_from_current,
    display,
)
from ohmni_fieldcraft.contracts.commercial_service import (
    CommercialServiceInput,
    CommercialServiceValues,
)
from ohmni_fieldcraft.contracts.electrical import calculation_context

# NEC 2023 230.79(D), also referenced by 230.42(B). Only the all-others
# category with a single disconnect is supported in this study.
ALL_OTHERS_MINIMUM_A = Decimal(60)


def calculate(request: CommercialServiceInput) -> CommercialServiceValues:
    reasons = []
    for field in ("whole_service_inventory_and_classified_load_basis_confirmed",
                  "non_dwelling_more_than_two_circuits_category_confirmed", "selected_2023_service_minimum_confirmed",
                  "same_service_conductor_and_adjustment_scope_confirmed", "service_terminal_basis_11014c_confirmed",
                  "equipment_rating_voltage_and_ordinary_use_confirmed"):
        if getattr(request, field) is not True:
            reasons.append(f"{field}: not confirmed.")
    system = request.established_office_loads.system
    if system == "single_phase":
        if request.one_same_voltage_single_phase_ac_office_service_confirmed is not True:
            reasons.append("Same-voltage single-phase service scope not confirmed.")
        if request.balanced_three_phase_service_inventory_and_equipment_scope_confirmed is True:
            reasons.append("Balanced service scope conflicts with selected single-phase inventory.")
    elif request.balanced_three_phase_service_inventory_and_equipment_scope_confirmed is not True or request.one_same_voltage_single_phase_ac_office_service_confirmed is True:
        reasons.append("Balanced three-phase whole-service inventory/equipment scope is unconfirmed or conflicts with legacy single-phase scope.")
    for field in ("parallel_service_conductors_present", "grounded_conductor_sizing_requested",
                  "multiple_disconnects_or_special_service_systems_present", "busway_or_other_unmodeled_capacity_basis_present"):
        if getattr(request, field) is not False:
            reasons.append(f"{field}: present or unknown; unsupported.")
    if Decimal(request.supplied_23079d_minimum_a) < ALL_OTHERS_MINIMUM_A:
        reasons.append(
            f"The entered service minimum is below {ALL_OTHERS_MINIMUM_A} A for the selected "
            "2023 NEC 230.79(D) category. Verify the source and service category."
        )
    if request.branch_circuit_count <= 2:
        reasons.append("The selected all-others service path requires independently confirmed non-dwelling scope with more than two circuits; other category minima are not inferred.")
    for field in ("rely_on_grounded_conductor_exception", "rely_on_100_percent_assembly_exception"):
        if getattr(request, field) is True:
            reasons.append(f"{field}: reliance is not implemented.")
    load_inventory = {item.category: (item.status, tuple(sorted(item.other_load_ids))) for item in request.established_office_loads.served_load_inventory}
    service_inventory = {item.category: (item.status, tuple(sorted(item.other_load_ids))) for item in request.whole_service_inventory}
    if service_inventory != load_inventory:
        reasons.append("Independently sourced whole-service inventory does not match the complete established load inventory; feeder scope is never assumed to equal service scope.")
    # This calls ONLY the shared load/handoff gates. No feeder conductor comparison is invoked or required.
    basis = establish_load_basis(request.established_office_loads)
    if basis.reasons or basis.exact_confirmed_split_matches is not True:
        reasons += ["Load basis held: " + reason for reason in basis.reasons]
    result = CommercialServiceValues(disposition="withheld_scope_or_source", reasons=reasons, system=system)
    if reasons:
        return result
    with localcontext(calculation_context()) as context:
        context.prec = PRECISION
        context.rounding = ROUND_HALF_EVEN
        raw_loads = unrounded_loads(request.established_office_loads)
        continuous, noncontinuous = raw_loads.continuous, raw_loads.noncontinuous
        floor, maximum = ordinary_load_requirements(continuous, noncontinuous)
        ordinary = floor if floor is not None else maximum
        minimum = Decimal(request.supplied_23079d_minimum_a)
        pre_threshold, post_threshold = max(ordinary, minimum), max(maximum, minimum)
        adjusted = adjusted_ampacity(None, request.service_adjustment_base_ampacity_a, request.service_temperature_factor, request.service_conductor_count_factor)
        equipment_threshold = max(ordinary, minimum)  # Conservative sufficient rating comparison; not protective-device sizing.
        disconnect, bus = Decimal(request.supplied_disconnect_rating_a), Decimal(request.supplied_bus_rating_a)
        limiting = min(disconnect, bus)
        base_below = Decimal(request.supplied_service_conductor_base_ampacity_a) < pre_threshold
        adjusted_below = adjusted < post_threshold
        disconnect_below, bus_below = disconnect < equipment_threshold, bus < equipment_threshold
        voltage = Decimal(request.established_office_loads.voltage_v)
        return CommercialServiceValues(disposition="ordinary_service_capacity_study_only", reasons=[], load_basis_established=True, system=system,
                                       raw_continuous_load_a=format(continuous, "f") if system == "balanced_three_phase" else None,
                                       raw_noncontinuous_load_a=format(noncontinuous, "f") if system == "balanced_three_phase" else None,
                                       continuous_load_a=display(continuous), noncontinuous_load_a=display(noncontinuous),
                                       maximum_load_a=display(maximum), maximum_load_kva=display(apparent_power_from_current(maximum, voltage, system)),
                                       ordinary_continuous_load_floor_a=display(ordinary), service_pre_correction_threshold_a=display(pre_threshold),
                                       service_post_adjustment_threshold_a=display(post_threshold), supplied_service_minimum_a=request.supplied_23079d_minimum_a,
                                       service_base_below_threshold=base_below, service_adjusted_ampacity_a=display(adjusted), service_adjusted_below_threshold=adjusted_below,
                                       conservative_equipment_threshold_a=display(equipment_threshold), disconnect_below_threshold=disconnect_below,
                                       bus_below_threshold=bus_below, limiting_supplied_equipment_rating_a=display(limiting),
                                       limiting_supplied_equipment_rating_kva=display(apparent_power_from_current(limiting, voltage, system)),
                                       supplied_ratings_numerically_adequate=not any((base_below, adjusted_below, disconnect_below, bus_below)))
