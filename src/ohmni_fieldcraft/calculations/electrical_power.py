"""E01: pure RMS single-phase/balanced-three-phase arithmetic, no code factors."""

from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal, localcontext

from ohmni_fieldcraft.contracts.electrical import (
    CALCULATION_PRECISION,
    PowerInput,
    PowerValues,
    System,
    calculation_context,
)

PRECISION = CALCULATION_PRECISION


def phase_factor(system: System) -> Decimal:
    return Decimal(3).sqrt() if system == "balanced_three_phase" else Decimal(1)


def display(value: Decimal) -> str:
    """Reporting only; decisions must use the unrounded value."""
    return format(value.quantize(Decimal("0.000000000001"), rounding=ROUND_HALF_UP), "f").rstrip("0").rstrip(".") or "0"


def apparent_power(request: PowerInput) -> Decimal:
    if request.value is None:
        raise ValueError("load value is required")
    value = Decimal(request.value)
    if request.basis == "current_a":
        return apparent_power_from_current(value, Decimal(request.voltage_v), request.system)
    if request.basis == "real_power_kw":
        if request.power_factor is None:
            raise ValueError("real power requires a supplied power factor")
        return value / Decimal(request.power_factor)
    return value


def power_values(request: PowerInput) -> PowerValues:
    with localcontext(calculation_context()) as context:
        context.prec = PRECISION
        kva = apparent_power(request)
        current = current_from_apparent_power(kva, Decimal(request.voltage_v), request.system)
        kw = kva * Decimal(request.power_factor) if request.power_factor is not None else None
        return PowerValues(apparent_power_kva=display(kva), current_a=display(current),
                           real_power_kw=display(kw) if kw is not None else None)


def current_from_apparent_power(kva: Decimal, voltage: Decimal, system: System) -> Decimal:
    """Canonical inverse conversion; callers own the same high-precision context as power_values."""
    return kva * 1000 / (phase_factor(system) * voltage)


def apparent_power_from_current(current: Decimal, voltage: Decimal, system: System) -> Decimal:
    """Canonical raw current conversion; caller owns the high-precision arithmetic context."""
    return phase_factor(system) * voltage * current / 1000


def upward_current_display(value: Decimal) -> str:
    """Conservative12-place confirmation display; never use this in place of raw decision operands."""
    return format(value.quantize(Decimal("0.000000000001"), rounding=ROUND_CEILING), "f").rstrip("0").rstrip(".") or "0"
