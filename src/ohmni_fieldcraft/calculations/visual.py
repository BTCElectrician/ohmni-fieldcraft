"""Pure geometric arithmetic for preliminary visual lessons; no code rules."""

from decimal import ROUND_HALF_EVEN, Decimal, localcontext

from ohmni_fieldcraft.contracts.visual import RollingVisualInput


def number(value: Decimal) -> str:
    with localcontext() as context:
        context.prec = 40
        context.rounding = ROUND_HALF_EVEN
        return format(value.quantize(Decimal("0.000001")), "f")


def conduit_values(inner_diameter: Decimal, groups: list[tuple[int, Decimal]],
                   allowed_percent: Decimal | None) -> dict[str, str | bool | None]:
    with localcontext() as context:
        # Preserve the exact products of bounded input decimals for the limit check.
        context.prec = 80
        context.rounding = ROUND_HALF_EVEN
        occupied_diameter_squared = sum(
            (Decimal(count) * diameter**2 for count, diameter in groups), Decimal(0)
        )
        raceway_diameter_squared = inner_diameter**2
        percent_numerator = 100 * occupied_diameter_squared
        within_limit = (
            percent_numerator <= allowed_percent * raceway_diameter_squared
            if allowed_percent is not None else None
        )
        context.prec = 40
        circle_factor = Decimal("3.141592653589793238462643383279502884") / 4
        return {
            "occupied_area_in2": number(occupied_diameter_squared * circle_factor),
            "raceway_area_in2": number(raceway_diameter_squared * circle_factor),
            "fill_percent": number(percent_numerator / raceway_diameter_squared),
            "individual_fits_inner_diameter": all(diameter <= inner_diameter for _, diameter in groups),
            "allowed_fill_percent": number(allowed_percent) if allowed_percent is not None else None,
            "within_supplied_limit": within_limit,
        }


def rolling_values(request: RollingVisualInput) -> dict[str, str | bool | None]:
    # Angles are limited to four known values. Constants are Decimal sin(angle).
    sine = {15: Decimal("0.258819045102520762348898837624048328"),
            22.5: Decimal("0.382683432365089771728459984030398867"),
            30: Decimal("0.5"),
            45: Decimal("0.707106781186547524400844362104849039")}[request.bend_angle_deg]
    with localcontext() as context:
        context.prec = 40
        context.rounding = ROUND_HALF_EVEN
        rise, lateral = Decimal(request.rise_in), Decimal(request.lateral_in)
        true_offset = (rise**2 + lateral**2).sqrt()
        travel = true_offset / sine
        return {"true_offset_in": number(true_offset), "centerline_travel_in": number(travel),
                "rise_in": number(rise), "lateral_in": number(lateral),
                "bend_angle_deg": str(request.bend_angle_deg)}
