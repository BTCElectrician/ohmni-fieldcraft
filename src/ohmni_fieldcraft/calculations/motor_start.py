"""Two high-side estimates of the transformer's voltage dip while a motor starts.

The quick figure is the maker's: locked-rotor current over the transformer's rated secondary current, times its
impedance, d. It treats the motor's starting current as fixed. If the motor instead behaves as a fixed impedance,
its current falls as the voltage falls, and the dip at the transformer is 1 - |Zm| / |Zt + Zm|. Because
|Zt + Zm| <= |Zt| + |Zm|, that is at most d / (1 + d), reached only when the motor and the transformer have the
same X/R; any other X/R gives less. Both figures are for the transformer alone, and d is always the larger.
"""

from decimal import ROUND_HALF_EVEN, Decimal, localcontext

from ohmni_fieldcraft.calculations.electrical_power import PRECISION, display
from ohmni_fieldcraft.contracts.electrical import calculation_context
from ohmni_fieldcraft.contracts.motor_start import MotorStartInput


def limit_state(quick: Decimal, falling: Decimal, limit: Decimal | None) -> str | None:
    """PASS when the quick figure is within the limit, FAIL when both are over (or the quick figure has broken
    down at 100% or more), MARGINAL between."""
    if limit is None:
        return None
    if quick >= 100 or falling > limit:
        return "fail"
    return "pass" if quick <= limit else "marginal"


def calculate(request: MotorStartInput) -> dict:
    with localcontext(calculation_context()) as context:
        context.prec = PRECISION
        context.rounding = ROUND_HALF_EVEN
        lra = Decimal(request.locked_rotor_current_a)
        rated = Decimal(request.transformer_secondary_rated_current_a)
        z = Decimal(request.transformer_impedance_percent)
        quick = lra / rated * z
        falling = lra * z / (rated * 100 + lra * z) * 100
        limit = Decimal(request.limit_percent) if request.limit_percent is not None else None
        state = limit_state(quick, falling, limit)
        broken = quick >= 100
        return {"estimated_drop_percent": None if broken else display(quick),
                "motor_current_falling_drop_percent": display(falling),
                "estimate_at_least_100_percent": broken,
                "limit_state": state,
                "exceeds_supplied_limit": {"fail": True, "pass": False}.get(state)}
