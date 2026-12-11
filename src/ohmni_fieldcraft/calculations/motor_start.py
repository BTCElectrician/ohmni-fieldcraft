"""Manufacturer's preliminary transformer voltage-dip estimate for motor start."""

from decimal import ROUND_HALF_EVEN, Decimal, localcontext

from ohmni_fieldcraft.calculations.electrical_power import PRECISION, display
from ohmni_fieldcraft.contracts.electrical import calculation_context
from ohmni_fieldcraft.contracts.motor_start import MotorStartInput


def calculate(request: MotorStartInput) -> dict:
    with localcontext(calculation_context()) as context:
        context.prec = PRECISION
        context.rounding = ROUND_HALF_EVEN
        drop = (Decimal(request.locked_rotor_current_a)
                / Decimal(request.transformer_secondary_rated_current_a)
                * Decimal(request.transformer_impedance_percent))
        return {"estimated_drop_percent": display(drop),
                "estimate_at_least_100_percent": drop >= 100,
                "exceeds_supplied_limit": (drop > Decimal(request.limit_percent)
                                           if request.limit_percent is not None else None)}
