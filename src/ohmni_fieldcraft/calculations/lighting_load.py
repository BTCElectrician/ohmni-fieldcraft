"""L01: ordinary office minimum component only; the source unit load already includes continuous treatment."""

from decimal import ROUND_HALF_EVEN, Decimal, localcontext

from ohmni_fieldcraft.calculations.electrical_power import PRECISION, display
from ohmni_fieldcraft.contracts.electrical import calculation_context
from ohmni_fieldcraft.contracts.lighting_load import LightingLoadInput, LightingLoadValues


def calculate(request: LightingLoadInput) -> LightingLoadValues:
    reasons = []
    for value, label in [(request.ordinary_table_path_selected, "Ordinary 220.42(A) table path"),
                         (request.office_classification_confirmed, "Office-type source occupancy classification"),
                         (request.floor_area_2205C_basis_confirmed, "220.5(C) floor-area basis"),
                         (request.source_values_and_footnotes_confirmed, "Selected private unit/demand values and applicable footnotes"),
                         (request.whole_component_all_other_demand_category_confirmed, "Whole-component all-other-occupancies demand category for the source-confirmed office type"),
                         (request.general_lighting_minimum_component_only_confirmed, "Minimum general-lighting component only")]:
        if value is not True:
            reasons.append(f"{label} is not confirmed.")
    for value, label in [(request.mixed_or_other_occupancy_present, "Mixed or other occupancy"),
                         (request.energy_code_alternative_requested, "220.42(B) energy-code alternative"),
                         (request.tiered_or_exceptional_demand_requested, "Tiered or exceptional demand method"),
                         (request.show_window_track_or_special_load_included, "Show-window, track or other special load component"),
                         (request.actual_connected_load_aggregation_requested, "Actual luminaire/driver or complete connected-load aggregation"),
                         (request.apply_additional_continuous_multiplier, "Additional continuous-load multiplier")]:
        if value is not False:
            reasons.append(f"{label}: {'unknown' if value is None else 'unsupported in this slice'}.")
    if reasons:
        return LightingLoadValues(disposition="withheld_unsupported_or_unknown", reasons=reasons)
    with localcontext(calculation_context()) as context:
        context.prec = PRECISION
        context.rounding = ROUND_HALF_EVEN
        minimum, demanded = unrounded_values(request)
        return LightingLoadValues(source_minimum_lighting_va=display(minimum),
                                  after_supplied_demand_va=display(demanded),
                                  after_supplied_demand_kva=display(demanded / 1000),
                                  disposition="ordinary_office_minimum_study_only", reasons=[])


def unrounded_values(request: LightingLoadInput) -> tuple[Decimal, Decimal]:
    """Canonical values for supported callers; callers must first check applicability."""
    with localcontext(calculation_context()) as context:
        context.prec = PRECISION
        context.rounding = ROUND_HALF_EVEN
        minimum = Decimal(request.floor_area_ft2) * Decimal(request.supplied_unit_load_va_per_ft2)
        demanded = minimum * Decimal(request.supplied_demand_percent) / 100
        return minimum, demanded
