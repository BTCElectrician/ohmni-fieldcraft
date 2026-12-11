"""Executable conservative office handoff; existing kernels own electrical arithmetic."""
from dataclasses import dataclass
from decimal import ROUND_HALF_EVEN, Decimal, localcontext

from ohmni_fieldcraft.calculations.electrical_power import (
    PRECISION,
    apparent_power_from_current,
    current_from_apparent_power,
    display,
    upward_current_display,
)
from ohmni_fieldcraft.calculations.lighting_load import calculate as lighting_values
from ohmni_fieldcraft.calculations.lighting_load import unrounded_values as raw_lighting
from ohmni_fieldcraft.calculations.receptacle_demand import calculate as receptacle_values
from ohmni_fieldcraft.calculations.receptacle_demand import unrounded_values as raw_receptacles
from ohmni_fieldcraft.contracts.commercial_feeder import (
    INVENTORY_CATEGORIES,
    CommercialFeederInput,
    CommercialFeederValues,
)
from ohmni_fieldcraft.contracts.electrical import calculation_context


def calculate(request: CommercialFeederInput) -> CommercialFeederValues:
    reasons = []
    required = ("all_served_lighting_receptacles_and_other_loads_accounted_for_confirmed",
                "lighting_and_receptacles_same_whole_office_scope_confirmed", "actual_driver_ratings_and_classification_confirmed", "all_actual_luminaires_and_drivers_accounted_for_confirmed",
                "actual_lighting_current_not_continuous_factored_confirmed", "receptacle_component_as_noncontinuous_maximum_load_confirmed")
    for field in required:
        if getattr(request, field) is not True:
            reasons.append(f"{field}: not confirmed.")
    if request.system == "single_phase":
        if request.same_single_phase_ac_voltage_scope_confirmed is not True or request.voltage_basis != "across_single_phase_load":
            reasons.append("Single-phase voltage scope/basis is not confirmed.")
        if request.balanced_three_phase_scope_confirmed is True or request.balanced_voltage_and_component_balance_source_ref is not None:
            reasons.append("Balanced source/scope supplied without selecting balanced_three_phase.")
    else:
        if request.voltage_basis != "line_to_line":
            reasons.append("Balanced three-phase requires explicit LINE-TO-LINE voltage; line-to-neutral is never substituted or inferred.")
        if request.same_single_phase_ac_voltage_scope_confirmed is True or request.voltage_and_same_single_phase_ac_scope_source_ref is not None:
            reasons.append("Conflicting legacy single-phase scope/source must be cleared for the explicit balanced path.")
        for field in ("balanced_three_phase_scope_confirmed", "actual_lighting_component_balance_and_whole_system_basis_confirmed",
                      "office_receptacle_whole_system_va_and_balance_confirmed"):
            if getattr(request, field) is not True:
                reasons.append(f"{field}: not confirmed.")
        if request.unbalanced_neutral_or_special_analysis_required is not False:
            reasons.append("Unbalanced/neutral/special analysis required or unknown; unsupported balanced-current path.")
        for load in request.other_ordinary_loads:
            if load.balanced_line_current_scope_confirmed is not True:
                reasons.append(f"Other load {load.load_id}: balanced LINE-current scope not confirmed.")
    if request.feeder.canonical_unrounded_load_handoff is not None:
        reasons.append("The composite generates its own canonical child handoff; a supplied leaf raw override is not accepted here.")
    categories = {item.category for item in request.served_load_inventory}
    for missing in sorted(set(INVENTORY_CATEGORIES) - categories):
        reasons.append(f"Missing served-load inventory category: {missing}.")
    linked = []
    for item in request.served_load_inventory:
        if item.status == "not_served":
            if item.other_load_ids:
                reasons.append(f"Not-served category {item.category} cannot also reference load rows.")
        elif item.category != "other_ordinary_equipment" or item.status != "ordinary_sourced_load":
            reasons.append(f"Served or unknown special category {item.category}: outside this ordinary feeder path.")
        else:
            if not item.other_load_ids:
                reasons.append("Served ordinary equipment needs separately sourced/classified load rows.")
            linked.extend(item.other_load_ids)
    if sorted(linked) != sorted(item.load_id for item in request.other_ordinary_loads):
        reasons.append("Other ordinary load rows must each be represented exactly once by the served inventory; no missing/extra/duplicated links.")
    for load in request.other_ordinary_loads:
        if load.classification == "unknown" or load.ordinary_article220_current_basis_confirmed is not True or load.demand_treatment_established_confirmed is not True or load.already_continuous_factored is not False or load.special_load_rule_applies is not False:
            reasons.append(f"Other load {load.load_id}: unknown classification, prior continuous factor or unsupported/unestablished Article220 basis.")
    # These are LOAD-basis assertions, not feeder conductor adequacy. Service callers reuse them too.
    for field in ("load_basis_confirmed", "article220_calculated_loads_confirmed"):
        if getattr(request.feeder, field) is not True:
            reasons.append(f"Established load input {field}: not confirmed.")
    if request.feeder.special_load_rule is not False:
        reasons.append("Established load input special_load_rule: present or unknown; no ordinary load handoff.")
    for field in ("rely_on_100_percent_exception", "rely_on_pressure_connector_exception", "rely_on_grounded_conductor_exception"):
        if getattr(request.feeder, field) is True:
            reasons.append(f"Established load input {field}: exceptional reliance is outside this ordinary load handoff.")
    if request.feeder.loads_not_already_continuous_factored_confirmed is not True:
        reasons.append("The independent feeder split is not confirmed free of prior continuous factoring.")
    if request.actual_lighting_classification == "unknown":
        reasons.append("Actual lighting classification is unknown; no silent continuous/noncontinuous assignment.")
    if request.feeder.system != "ac" or Decimal(request.feeder.nominal_voltage_v) != Decimal(request.voltage_v):
        reasons.append("The supplied feeder voltage/system differs from this same-voltage selected AC study.")
    if request.office_receptacles.occupancy_path != "office_22043" or Decimal(request.minimum_lighting.floor_area_ft2) != Decimal(request.office_receptacles.office_floor_area_ft2 or "0"):
        reasons.append("Office lighting and explicit220.43 receptacle component must represent the same complete office area/scope.")
    minimum = lighting_values(request.minimum_lighting)
    receptacles = receptacle_values(request.office_receptacles)
    if minimum.after_supplied_demand_va is None:
        reasons.append("Minimum-lighting component is held: " + "; ".join(minimum.reasons))
    if receptacles.demand_component_va is None:
        reasons.append("Office-receptacle component is held: " + "; ".join(receptacles.reasons))
    result = CommercialFeederValues(disposition="withheld_handoff", reasons=reasons, handoff_system=request.system,
                                    current_confirmation_policy="upward_display_raw_three_phase" if request.system == "balanced_three_phase" else "exact_single_phase")
    if reasons:
        return result
    with localcontext(calculation_context()) as context:
        context.prec = PRECISION
        context.rounding = ROUND_HALF_EVEN
        raw = unrounded_loads(request)
        result.minimum_lighting_gate_va = display(raw.minimum_va)
        result.actual_unfactored_lighting_va = display(raw.actual_va)
        result.actual_lighting_meets_strict_minimum_gate = raw.actual_va >= raw.minimum_va
        if raw.actual_va < raw.minimum_va:
            result.reasons.append("Actual unfactored luminaire/driver VA is below the already-factored minimum-lighting gate. No reverse factor, relabeling or feeder handoff is allowed; obtain independently established requirements.")
            return result
        result.handoff_system = request.system
        if request.system == "balanced_three_phase":
            result.current_confirmation_policy = "upward_display_raw_three_phase"
            result.raw_continuous_a, result.raw_noncontinuous_a = format(raw.continuous, "f"), format(raw.noncontinuous, "f")
            result.calculated_continuous_a, result.calculated_noncontinuous_a = upward_current_display(raw.continuous), upward_current_display(raw.noncontinuous)
            result.exact_confirmed_split_matches = (Decimal(result.calculated_continuous_a) == Decimal(request.feeder.continuous_load_a) and Decimal(result.calculated_noncontinuous_a) == Decimal(request.feeder.noncontinuous_load_a))
            if request.calculated_balanced_split_display_and_parent_basis_confirmed is not True:
                result.reasons.append("calculated_balanced_split_display_and_parent_basis_confirmed: not confirmed. Proposed upward displays are shown for review only; consumer not called.")
            if not result.exact_confirmed_split_matches:
                result.reasons.append("BOTH separately confirmed feeder fields must match the calculated UPWARD12-place displays. Raw currents, not these displays, will enter the canonical consumer; confirm the displayed candidate/source before rerunning.")
        else:
            result.calculated_continuous_a, result.calculated_noncontinuous_a = display(raw.continuous), display(raw.noncontinuous)
            result.exact_confirmed_split_matches = (raw.continuous == Decimal(request.feeder.continuous_load_a) and raw.noncontinuous == Decimal(request.feeder.noncontinuous_load_a))
            if not result.exact_confirmed_split_matches:
                result.reasons.append("Calculated raw currents do not exactly match the separately confirmed feeder continuous/noncontinuous split. Consumer not called. No rounded intermediate is passed; repeating currents beyond the existing input grammar require independently established usable inputs or a different method.")
        return result


@dataclass(frozen=True)
class RawCommercialLoads:
    minimum_va: Decimal
    actual_va: Decimal
    continuous: Decimal
    noncontinuous: Decimal


def unrounded_loads(request: CommercialFeederInput) -> RawCommercialLoads:
    """Canonical raw currents; invoke only after the caller has established all scope/source gates."""
    with localcontext(calculation_context()) as context:
        context.prec = PRECISION
        context.rounding = ROUND_HALF_EVEN
        raw_minimum, raw_demanded = raw_lighting(request.minimum_lighting)
        target = max(raw_minimum, raw_demanded)
        voltage = Decimal(request.voltage_v)
        if request.actual_lighting_basis == "whole_system_va":
            actual = Decimal(request.actual_lighting_total_va)
            lighting_current = current_from_apparent_power(actual / 1000, voltage, request.system)
        else:
            lighting_current = Decimal(request.actual_lighting_current_a)
            actual = apparent_power_from_current(lighting_current, voltage, request.system) * 1000
        receptacle_current = current_from_apparent_power(raw_receptacles(request.office_receptacles).demand / 1000, voltage, request.system)
        continuous = lighting_current if request.actual_lighting_classification == "continuous" else Decimal(0)
        noncontinuous = receptacle_current + (lighting_current if request.actual_lighting_classification == "noncontinuous" else Decimal(0))
        for load in request.other_ordinary_loads:
            if load.classification == "continuous":
                continuous += Decimal(load.current_a)
            else:
                noncontinuous += Decimal(load.current_a)
        return RawCommercialLoads(target, actual, continuous, noncontinuous)
