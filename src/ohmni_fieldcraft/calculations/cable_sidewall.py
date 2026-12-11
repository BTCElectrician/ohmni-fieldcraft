"""P02: Southwire E-20 for one cable/common jacket; no bend-tension prediction."""

from decimal import ROUND_HALF_EVEN, Decimal, localcontext

from ohmni_fieldcraft.calculations.electrical_power import PRECISION, display
from ohmni_fieldcraft.contracts.cable_sidewall import CableSidewallInput, CableSidewallValues


def pressure_from_tension(tension_lbf: Decimal, radius_ft: Decimal) -> Decimal:
    """Shared E-20 kernel; callers own precision and must supply the unrounded bend exit tension."""
    return tension_lbf / radius_ft


def calculate(request: CableSidewallInput) -> CableSidewallValues:
    if request.outgoing_tension_lbf is None or request.bend_radius_ft is None:
        raise ValueError("outgoing bend tension and bend radius are required")
    with localcontext() as context:
        context.prec = PRECISION
        context.rounding = ROUND_HALF_EVEN
        pressure = pressure_from_tension(Decimal(request.outgoing_tension_lbf), Decimal(request.bend_radius_ft))
        exceeds = (pressure > Decimal(request.pressure_limit_lbf_per_ft)
                   if request.pressure_limit_lbf_per_ft is not None else None)
        return CableSidewallValues(
            sidewall_pressure_lbf_per_ft=display(pressure),
            exceeds_supplied_pressure_limit=exceeds,
            missing_information=[] if request.pressure_limit_lbf_per_ft else [
                "Applicable cable sidewall-pressure limit has not been supplied; no limit check was made."],
        )
