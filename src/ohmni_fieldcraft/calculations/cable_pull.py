"""P01: Southwire E-7 with E-16 for one cable, no product ratings or pull approval."""

from decimal import Decimal, localcontext

from ohmni_fieldcraft.contracts.cable_pull import CablePullInput, CablePullValues

PRECISION = 100


def horizontal_friction(coefficient: Decimal, weight_lbf_per_ft: Decimal, length_ft: Decimal) -> Decimal:
    """Shared one-cable horizontal friction term; callers own the Decimal context."""
    return coefficient * weight_lbf_per_ft * length_ft


def calculate(request: CablePullInput) -> CablePullValues:
    """Keep all allowed input digits; compare before formatting, with no intermediate rounding."""
    required = (request.length_ft, request.cable_weight_lbf_per_ft,
                request.dynamic_friction_coefficient, request.incoming_tension_lbf)
    if any(value is None for value in required):
        raise ValueError("length, cable weight, dynamic friction and incoming tension are required")
    with localcontext() as context:
        context.prec = PRECISION
        friction = horizontal_friction(Decimal(request.dynamic_friction_coefficient),
                                       Decimal(request.cable_weight_lbf_per_ft), Decimal(request.length_ft))
        outgoing = Decimal(request.incoming_tension_lbf) + friction
        exceeds = outgoing > Decimal(request.tension_limit_lbf) if request.tension_limit_lbf else None
        return CablePullValues(
            friction_tension_lbf=format(friction, "f"),
            outgoing_tension_lbf=format(outgoing, "f"),
            exceeds_supplied_tension_limit=exceeds,
            missing_information=[] if request.tension_limit_lbf else [
                "Applicable cable and pulling-system tension limits have not been supplied; no limit check was made."],
        )
