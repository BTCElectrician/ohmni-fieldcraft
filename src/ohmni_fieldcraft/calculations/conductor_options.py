"""Compare supplied ampacity requirements and shared voltage-drop results."""

from decimal import Decimal

from ohmni_fieldcraft.calculations.voltage_drop import calculate as calculate_voltage_drop
from ohmni_fieldcraft.contracts.conductor_options import ConductorOptionsInput


def calculate(request: ConductorOptionsInput) -> list[dict]:
    results = []
    for option in request.options:
        drop = calculate_voltage_drop(option.voltage_drop)
        results.append({"label": option.label,
                        "ampacity_below_supplied_requirement": Decimal(option.allowable_ampacity_a) < Decimal(request.required_ampacity_a),
                        "voltage_drop": drop.model_dump(mode="json")})
    return results
