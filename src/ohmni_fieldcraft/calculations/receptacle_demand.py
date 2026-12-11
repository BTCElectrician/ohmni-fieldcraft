"""Ordinary two-band component arithmetic using supplied, unrounded source data."""
from dataclasses import dataclass
from decimal import ROUND_HALF_EVEN, Decimal, localcontext

from ohmni_fieldcraft.calculations.electrical_power import PRECISION, display
from ohmni_fieldcraft.contracts.electrical import calculation_context
from ohmni_fieldcraft.contracts.receptacle_demand import (
    ReceptacleDemandInput,
    ReceptacleDemandValues,
)

REQUIRED = ("feeder_service_component_only_confirmed", "connected_basis_independently_established_confirmed",
            "supplied_2023_values_and_applicability_confirmed", "noncontinuous_load_independently_confirmed",
            "loads_not_previously_demand_factored_confirmed", "loads_not_already_continuous_factored_confirmed")
EXCLUDED = ("dwelling_or_hotel_guest_scope_present", "office_building_scope_present", "continuous_or_mixed_classification_present",
            "specific_equipment_or_other_special_loads_present", "alternative_table_or_other_demand_treatment_requested", "other_unmodeled_requirements_present")


def calculate(request: ReceptacleDemandInput) -> ReceptacleDemandValues:
    reasons = []
    if not request.ordinary_table_220_47_path_selected:
        reasons.append("Ordinary Table220.47 path not selected.")
    for field in REQUIRED:
        if getattr(request, field) is not True:
            reasons.append(f"{field}: not confirmed.")
    for field in EXCLUDED:
        if field == "office_building_scope_present" and request.occupancy_path == "office_22043":
            if request.office_building_scope_present is not True:
                reasons.append("office_building_scope_present: office building scope not positively confirmed.")
            continue
        if getattr(request, field) is not False:
            reasons.append(f"{field}: present or unknown; outside supported domain.")
    if request.occupancy_path == "office_22043":
        for field in ("whole_office_building_inventory_and_area_confirmed", "office_gross_floor_area_2205c_basis_confirmed",
                      "supplied_office_2023_floor_rate_applicability_confirmed", "office_floor_not_previously_factored_confirmed"):
            if getattr(request, field) is not True:
                reasons.append(f"{field}: not confirmed.")
        if request.mixed_occupancy_or_partial_office_scope_present is not False:
            reasons.append("Mixed occupancy or partial office scope present/unknown; unsupported.")
    if request.connected_load_mode == "ordinary_yoke_count":
        for field in ("ordinary_single_duplex_inventory_confirmed", "supplied_per_yoke_2023_value_and_applicability_confirmed"):
            if getattr(request, field) is not True:
                reasons.append(f"{field}: not confirmed.")
        for field in ("special_or_multi_receptacle_equipment_present", "fixed_multioutlet_assemblies_present"):
            if getattr(request, field) is not False:
                reasons.append(f"{field}: present or unknown; unsupported yoke inventory.")
    if reasons:
        return ReceptacleDemandValues(disposition="withheld_unsupported_or_unknown", reasons=reasons, demand_applied_here=False)
    with localcontext(calculation_context()) as context:
        context.prec = PRECISION
        context.rounding = ROUND_HALF_EVEN
        raw = unrounded_values(request)
        return ReceptacleDemandValues(connected_load_va_used=display(raw.connected), connected_load_calculated_from_yokes=raw.from_yokes,
                                      first_band_connected_va=display(raw.first), remainder_connected_va=display(raw.remainder),
                                      first_band_demand_va=display(raw.first_demand), remainder_demand_va=display(raw.remainder_demand),
                                      band_demand_before_office_floor_va=display(raw.band_demand),
                                      office_area_floor_va=display(raw.office_floor) if raw.office_floor is not None else None,
                                      office_controlling_basis=raw.controlling, demand_component_va=display(raw.demand),
                                      demand_component_kva=display(raw.demand / 1000), demand_applied_here=True,
                                      disposition="component_study_only", reasons=[])


@dataclass(frozen=True)
class RawReceptacleValues:
    connected: Decimal
    first: Decimal
    remainder: Decimal
    first_demand: Decimal
    remainder_demand: Decimal
    band_demand: Decimal
    office_floor: Decimal | None
    controlling: str | None
    demand: Decimal
    from_yokes: bool


def unrounded_values(request: ReceptacleDemandInput) -> RawReceptacleValues:
    """Canonical values for supported callers; callers must first check applicability."""
    with localcontext(calculation_context()) as context:
        context.prec = PRECISION
        context.rounding = ROUND_HALF_EVEN
        from_yokes = request.connected_load_mode == "ordinary_yoke_count"
        connected = (Decimal(request.ordinary_single_duplex_yoke_count) * Decimal(request.supplied_va_per_yoke)
                     if from_yokes else Decimal(request.connected_load_va))
        breakpoint = Decimal(request.supplied_breakpoint_va)
        first = min(connected, breakpoint)
        remainder = max(connected - breakpoint, Decimal(0))
        first_demand = first * Decimal(request.supplied_first_band_percent) / 100
        remainder_demand = remainder * Decimal(request.supplied_remainder_percent) / 100
        band_demand = first_demand + remainder_demand
        office_floor, controlling = None, None
        demand = band_demand
        if request.occupancy_path == "office_22043":
            office_floor = Decimal(request.office_floor_area_ft2) * Decimal(request.supplied_office_floor_va_per_ft2)
            controlling = "equal" if office_floor == band_demand else "area_floor" if office_floor > band_demand else "band_demand"
            demand = max(band_demand, office_floor)
        return RawReceptacleValues(connected, first, remainder, first_demand, remainder_demand, band_demand,
                                   office_floor, controlling, demand, from_yokes)
