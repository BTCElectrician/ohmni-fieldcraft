"""2023 ordinary branch-load arithmetic; no table, termination or protection selection."""

from decimal import ROUND_HALF_EVEN, Decimal, localcontext

from ohmni_fieldcraft.calculations.ampacity_math import (
    adjusted_ampacity,
    ordinary_load_requirements,
)
from ohmni_fieldcraft.calculations.electrical_power import PRECISION, display
from ohmni_fieldcraft.contracts.branch_ampacity import BranchAmpacityInput
from ohmni_fieldcraft.contracts.electrical import calculation_context


def calculate(request: BranchAmpacityInput) -> dict:
    with localcontext(calculation_context()) as context:
        context.prec = PRECISION
        context.rounding = ROUND_HALF_EVEN
        continuous = Decimal(request.continuous_load_a)
        noncontinuous = Decimal(request.noncontinuous_load_a)
        floor, adjusted_requirement = ordinary_load_requirements(continuous, noncontinuous)
        path_supported = (request.ordinary_path_selected is True
                          and request.load_basis_confirmed is True
                          and request.loads_not_already_continuous_factored_confirmed is True
                          and request.same_conductor_confirmed is True
                          and request.adjustment_scope_confirmed is True
                          and request.rely_on_100_percent_exception is not True
                          and request.rely_on_pressure_connector_exception is not True
                          and request.special_load_rule is False)
        applicable = path_supported and request.edition_adoption_confirmed is True
        adjusted = adjusted_ampacity(request.supplied_adjusted_ampacity_a, request.adjustment_base_ampacity_a,
                                    request.temperature_correction_factor, request.conductor_count_adjustment_factor)
        return {"ordinary_path_supported_by_inputs": path_supported,
                "edition_adoption_confirmed_by_input": request.edition_adoption_confirmed,
                "edition_and_ordinary_path_confirmed_by_inputs": applicable,
                "ordinary_31014_load_floor_a": display(floor) if floor is not None else None,
                "supplied_31014_ampacity_below_floor": (Decimal(request.supplied_31014_ampacity_a) < floor
                                                          if path_supported and floor is not None else None),
                "adjusted_maximum_load_requirement_a": display(adjusted_requirement),
                "adjusted_ampacity_used_a": display(adjusted),
                "adjusted_ampacity_below_requirement": (adjusted < adjusted_requirement
                                                                  if path_supported else None)}
