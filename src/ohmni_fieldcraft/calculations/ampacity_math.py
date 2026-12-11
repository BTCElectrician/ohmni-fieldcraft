"""Shared arithmetic only; branch and feeder callers own their distinct applicability rules."""

from decimal import Decimal


def ordinary_load_requirements(continuous: Decimal, noncontinuous: Decimal) -> tuple[Decimal | None, Decimal]:
    """Ordinary continuous/noncontinuous floor and unfactored maximum-load threshold."""
    floor = noncontinuous + Decimal("1.25") * continuous if continuous > 0 else None
    return floor, continuous + noncontinuous


def adjusted_ampacity(supplied: str | None, base: str | None,
                      temperature_factor: str | None, count_factor: str | None) -> Decimal:
    """Use a supplied adjusted value or multiply explicitly supplied base/factors; no lookup."""
    if supplied is not None:
        return Decimal(supplied)
    if base is None or temperature_factor is None or count_factor is None:
        raise ValueError("adjusted ampacity or a complete sourced factor basis is required")
    return Decimal(base) * Decimal(temperature_factor) * Decimal(count_factor)
