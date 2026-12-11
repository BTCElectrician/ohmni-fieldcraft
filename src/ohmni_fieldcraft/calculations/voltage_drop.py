"""Approximate AC voltage drop with supplied impedance, not conductor sizing."""

from decimal import ROUND_HALF_EVEN, Decimal, localcontext

from ohmni_fieldcraft.calculations.electrical_power import PRECISION, display
from ohmni_fieldcraft.contracts.voltage_drop import VoltageDropInput, VoltageDropValues


def calculate(request: VoltageDropInput) -> VoltageDropValues:
    with localcontext() as context:
        context.prec = PRECISION
        context.rounding = ROUND_HALF_EVEN
        pf = Decimal(request.power_factor_lagging)
        effective = (Decimal(request.resistance_ohm_per_1000ft) * pf
                     + Decimal(request.reactance_ohm_per_1000ft) * (1 - pf * pf).sqrt())
        factor = Decimal(2) if request.system == "single_phase_two_wire" else Decimal(3).sqrt()
        drop = factor * Decimal(request.current_a) * effective * Decimal(request.one_way_length_ft) / 1000
        source = Decimal(request.source_voltage_v)
        percent = 100 * drop / source
        return VoltageDropValues(
            effective_impedance_ohm_per_1000ft=display(effective), drop_v=display(drop),
            drop_percent_of_source=display(percent),
            estimated_load_voltage_v=display(source - drop) if drop < source else None,
            exceeds_supplied_limit=(percent > Decimal(request.limit_percent)
                                    if request.limit_percent is not None else None),
        )
