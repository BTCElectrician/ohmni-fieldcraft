"""Shared direct-service current comparison for independently established ratings."""

from decimal import Decimal


def direct_service_current_comparison(
    candidate: Decimal, required_minimum: Decimal, conductor_ampacity: Decimal, equipment_limit: Decimal,
) -> tuple[bool, Decimal]:
    """Return the numerical candidate result and effective upper bound."""
    upper = min(conductor_ampacity, equipment_limit)
    return required_minimum <= candidate <= upper, upper
