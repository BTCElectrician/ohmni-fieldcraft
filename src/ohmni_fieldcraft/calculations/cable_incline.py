"""P04: Southwire E-8/E-9 for one cable at a bounded set of exact slopes."""

from decimal import ROUND_HALF_EVEN, Decimal, localcontext

from ohmni_fieldcraft.calculations.cable_pull import horizontal_friction
from ohmni_fieldcraft.calculations.electrical_power import PRECISION, display
from ohmni_fieldcraft.contracts.cable_incline import CableInclineInput, CableInclineValues


def slope_components(angle: str) -> tuple[Decimal, Decimal]:
    """Sine and cosine for supported exact angles; caller supplies the Decimal context."""
    zero, one, half = Decimal(0), Decimal(1), Decimal("0.5")
    if angle == "0":
        return zero, one
    if angle == "90":
        return one, zero
    if angle == "30":
        return half, Decimal(3).sqrt() / 2
    if angle == "60":
        return Decimal(3).sqrt() / 2, half
    if angle == "45":
        value = Decimal(2).sqrt() / 2
        return value, value
    raise ValueError("unsupported slope; do not round it to a supported angle")


def incline_tensions(incoming: Decimal, weight: Decimal, coefficient: Decimal, length: Decimal,
                     angle: str, direction: str) -> tuple[Decimal, Decimal, Decimal]:
    """Shared E-8/E-9 kernel; returns friction, signed gravity, and unrounded outgoing tension."""
    sine, cosine = slope_components(angle)
    friction = horizontal_friction(coefficient, weight, length) * cosine
    gravity = weight * length * sine
    if direction == "down_slope":
        gravity = -gravity
    return friction, gravity, incoming + friction + gravity


def calculate(request: CableInclineInput) -> CableInclineValues:
    if any(value is None for value in [request.incoming_tension_lbf, request.cable_weight_lbf_per_ft,
                                      request.dynamic_friction_coefficient, request.section_length_ft]):
        raise ValueError("incoming tension, whole-cable weight, dynamic friction and section length are required")
    with localcontext() as context:
        context.prec = PRECISION
        context.rounding = ROUND_HALF_EVEN
        incoming = Decimal(request.incoming_tension_lbf)
        weight, length = Decimal(request.cable_weight_lbf_per_ft), Decimal(request.section_length_ft)
        friction, gravity, outgoing = incline_tensions(incoming, weight, Decimal(request.dynamic_friction_coefficient),
                                                      length, request.slope_angle_deg, request.pull_direction)
        valid = outgoing > 0
        maximum = max(incoming, outgoing)
        return CableInclineValues(
            friction_tension_lbf=display(friction), signed_gravity_tension_lbf=display(gravity),
            diagnostic_equation_outgoing_lbf=display(outgoing),
            outgoing_tension_lbf=display(outgoing) if valid else None,
            maximum_endpoint_tension_lbf=display(maximum) if valid else None,
            exceeds_supplied_endpoint_tension_limit=(maximum > Decimal(request.tension_limit_lbf)
                                                    if valid and request.tension_limit_lbf is not None else None),
            disposition="straight_section_arithmetic_only" if valid else "withheld_nonpositive_tension",
            reasons=[] if valid else ["The equation gives nonpositive outgoing tension. A taut continuously pulled cable is not established; slack, gravity-assisted motion and braking/control require a different analysis. Physical outgoing tension and limit comparisons are withheld."],
            missing_information=[] if request.tension_limit_lbf is not None else ["No applicable tension ceiling supplied; no endpoint limit check was made."],
        )
