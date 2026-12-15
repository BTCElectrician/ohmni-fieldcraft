"""Signed differences for a single like-for-like pair of each counts."""

from decimal import Decimal, localcontext

from ohmni_fieldcraft.contracts.count_gap import CountGapInput, CountGapValues
from ohmni_fieldcraft.contracts.electrical import calculation_context


def calculate(request: CountGapInput) -> CountGapValues:
    takeoff, estimate = request.takeoff, request.estimate
    reasons = [
        f"Confirm the same {field} on both lines."
        for field in ("item", "area", "issue")
        if getattr(takeoff, field) != getattr(estimate, field)
    ]
    if takeoff.source.casefold() == estimate.source.casefold():
        reasons.append("Identify two distinct source lines.")
    if reasons:
        return CountGapValues(disposition="withheld", reasons=reasons, source_conflicts=[])

    difference = takeoff.count - estimate.count

    def extend(rate: str | None) -> str | None:
        if rate is None:
            return None
        with localcontext(calculation_context()):
            return format(Decimal(difference) * Decimal(rate), "f")

    return CountGapValues(
        disposition="different" if difference else "matches",
        difference_each=difference,
        material_difference_usd=extend(request.material_usd_per_each),
        labor_difference_hours=extend(request.hours_per_each),
        reasons=[],
        source_conflicts=[f"Takeoff minus estimate: {difference:+d} each. Check scope and other lines."]
        if difference else [],
    )
