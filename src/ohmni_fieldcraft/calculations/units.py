"""Explicit unit conversions with finite Decimal inputs and isolated precision."""

from decimal import ROUND_HALF_EVEN, Decimal, InvalidOperation, localcontext

from ohmni_fieldcraft.contracts.electrical import calculation_context

FACTORS = {
    ("in", "ft"): None,
    ("ft", "m"): Decimal("0.3048"),
    ("ft3", "yd3"): None,
    ("W", "kW"): Decimal("0.001"),
    ("VA", "kVA"): Decimal("0.001"),
    ("A", "kA"): Decimal("0.001"),
    ("Wh", "kWh"): Decimal("0.001"),
}
UNITS = frozenset(unit for pair in FACTORS for unit in pair)


def decimal(value: str) -> Decimal:
    try:
        result = Decimal(value)
    except (InvalidOperation, ValueError) as exc:
        raise ValueError("value must be a finite decimal string") from exc
    if not result.is_finite():
        raise ValueError("value must be a finite decimal string")
    return result


def convert(value: str, source_unit: str, target_unit: str, *, precision: int = 28) -> Decimal:
    if source_unit not in UNITS or target_unit not in UNITS:
        raise ValueError("source_unit and target_unit must be supported U01 units")
    number = decimal(value)
    with localcontext(calculation_context()) as context:
        context.prec = precision
        context.rounding = ROUND_HALF_EVEN
        if source_unit == target_unit:
            return +number
        factor = FACTORS.get((source_unit, target_unit))
        if (source_unit, target_unit) == ("in", "ft"):
            return +(number / Decimal(12))
        if (source_unit, target_unit) == ("ft3", "yd3"):
            return +(number / Decimal(27))
        if factor is not None:
            return +(number * factor)
        reverse = FACTORS.get((target_unit, source_unit))
        if (target_unit, source_unit) == ("in", "ft"):
            return +(number * Decimal(12))
        if (target_unit, source_unit) == ("ft3", "yd3"):
            return +(number * Decimal(27))
        if reverse is not None:
            return +(number / reverse)
    raise ValueError(f"unsupported dimensional conversion: {source_unit} to {target_unit}")
