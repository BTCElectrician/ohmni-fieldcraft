"""P03: full Southwire horizontal bend E-10, not the E-15 exponential approximation."""

from decimal import ROUND_HALF_EVEN, Decimal, localcontext

from ohmni_fieldcraft.calculations.cable_sidewall import pressure_from_tension
from ohmni_fieldcraft.calculations.electrical_power import display
from ohmni_fieldcraft.contracts.cable_bend import CableBendInput, CableBendValues

PRECISION = 100
PI = Decimal("3.141592653589793238462643383279502884197169399375105820974944592307816406286208998628034825342117067982148")


def horizontal_bend_outgoing(incoming: Decimal, weight: Decimal, coefficient: Decimal,
                             angle_deg: Decimal, radius: Decimal) -> Decimal:
    """Shared full E-10 kernel; caller owns precision and retains the unrounded result."""
    angle = angle_deg * PI / 180
    x = coefficient * angle
    positive_exp, negative_exp = x.exp(), (-x).exp()
    cosh, sinh = (positive_exp + negative_exp) / 2, (positive_exp - negative_exp) / 2
    return incoming * cosh + sinh * (incoming * incoming + (weight * radius) ** 2).sqrt()


def calculate(request: CableBendInput) -> CableBendValues:
    if any(value is None for value in [request.incoming_tension_lbf, request.cable_weight_lbf_per_ft,
                                      request.dynamic_friction_coefficient, request.bend_angle_deg, request.bend_radius_ft]):
        raise ValueError("incoming tension, whole cable weight, dynamic friction, turn angle and radius are required")
    with localcontext() as context:
        context.prec = PRECISION
        context.rounding = ROUND_HALF_EVEN
        incoming = Decimal(request.incoming_tension_lbf)
        radius = Decimal(request.bend_radius_ft)
        weight = Decimal(request.cable_weight_lbf_per_ft)
        outgoing = horizontal_bend_outgoing(incoming, weight, Decimal(request.dynamic_friction_coefficient),
                                             Decimal(request.bend_angle_deg), radius)
        pressure = pressure_from_tension(outgoing, radius)
        missing = []
        if request.tension_limit_lbf is None:
            missing.append("No applicable tension ceiling supplied; no tension limit check was made.")
        if request.pressure_limit_lbf_per_ft is None:
            missing.append("No applicable sidewall-pressure ceiling supplied; no pressure limit check was made.")
        return CableBendValues(
            outgoing_tension_lbf=display(outgoing), added_tension_lbf=display(outgoing - incoming),
            sidewall_pressure_lbf_per_ft=display(pressure),
            exceeds_supplied_tension_limit=outgoing > Decimal(request.tension_limit_lbf) if request.tension_limit_lbf is not None else None,
            exceeds_supplied_pressure_limit=pressure > Decimal(request.pressure_limit_lbf_per_ft) if request.pressure_limit_lbf_per_ft is not None else None,
            missing_information=missing,
        )
