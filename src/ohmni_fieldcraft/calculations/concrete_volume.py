"""C10 rectangular concrete arithmetic; no electrical design inference."""

from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal, localcontext

from .units import convert, decimal

PRECISION = 100


def calculate(
    width_ft: str | None,
    height_ft: str | None,
    length_ft: str | None,
    displacement_ft3: str | None,
    extra_ft3: str | None,
    allowance_fraction: str | None,
) -> dict:
    values = [width_ft, height_ft, length_ft, displacement_ft3, extra_ft3, allowance_fraction]
    if any(value is None for value in values):
        raise ValueError("concrete quantity is incomplete; supply dimensions, displacement, extras, and allowance")
    with localcontext() as context:
        # Three 24-digit dimensions and a 13-digit allowance must fit before rounding.
        context.prec = PRECISION
        context.rounding = ROUND_HALF_EVEN
        width, height, length, displacement, extra, allowance = (decimal(value) for value in values)
        if min(width, height, length, displacement, extra, allowance) < 0:
            raise ValueError("concrete dimensions, displacement, extras, and allowance must be non-negative")
        gross = +(width * height * length)
        if displacement > gross:
            raise ValueError("displacement cannot exceed gross volume")
        net_ft3 = +(gross - displacement + extra)
        allowance_ft3 = +(net_ft3 * allowance)
        total_ft3 = +(net_ft3 + allowance_ft3)
        def yards(value: Decimal) -> str:
            return str(convert(str(value), "ft3", "yd3", precision=PRECISION).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            ))
        return {"gross_ft3": f"{gross:f}", "net_yd3": yards(net_ft3), "allowance_yd3": yards(allowance_ft3), "total_yd3": yards(total_ft3), "method_id": "C10.concrete-volume.v1", "limitations": ["No electrical spacing, thermal, or design selection is performed."], "tolerance": "display rounded to 0.01 yd3 using ROUND_HALF_UP"}
