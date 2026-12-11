"""P05: compose supported pure section kernels, retain unrounded state, and halt explicitly."""

from decimal import ROUND_HALF_EVEN, Decimal, localcontext

from ohmni_fieldcraft.calculations.cable_bend import horizontal_bend_outgoing
from ohmni_fieldcraft.calculations.cable_incline import incline_tensions
from ohmni_fieldcraft.calculations.cable_sidewall import pressure_from_tension
from ohmni_fieldcraft.calculations.electrical_power import display
from ohmni_fieldcraft.contracts.cable_route import (
    CableRouteInput,
    CableRouteStep,
    CableRouteValues,
    RouteBend,
)

PRECISION = 100
NUMERIC_CEILING = Decimal("1e60")


def calculate(request: CableRouteInput) -> CableRouteValues:
    result = CableRouteValues(steps=[], final_tension_lbf=None, sections_evaluated=0,
                              sections_total=len(request.sections), disposition="route_arithmetic_only",
                              reasons=[], missing_information=[])
    if request.tension_limit_lbf is None:
        result.missing_information.append("No applicable tension ceiling supplied; no tension limit check was made.")
    if any(isinstance(section, RouteBend) for section in request.sections) and request.pressure_limit_lbf_per_ft is None:
        result.missing_information.append("No applicable bend sidewall-pressure ceiling supplied; no pressure limit check was made.")
    if request.direction == "reverse" and request.reverse_geometry_confirmed is not True:
        result.disposition = "withheld_reverse_geometry"
        result.reasons.append("Reverse path/condition applicability is not explicitly confirmed; no reverse route was propagated.")
        return result
    start = request.forward_starting_tension_lbf if request.direction == "forward" else request.reverse_starting_tension_lbf
    if start is None or request.cable_weight_lbf_per_ft is None or request.dynamic_friction_coefficient is None:
        raise ValueError("the chosen direction needs separately sourced starting tension, cable weight and dynamic friction")
    with localcontext() as context:
        context.prec = PRECISION
        context.rounding = ROUND_HALF_EVEN
        incoming = Decimal(start)
        weight = Decimal(request.cable_weight_lbf_per_ft)
        coefficient = Decimal(request.dynamic_friction_coefficient)
        tension_limit = Decimal(request.tension_limit_lbf) if request.tension_limit_lbf is not None else None
        pressure_limit = Decimal(request.pressure_limit_lbf_per_ft) if request.pressure_limit_lbf_per_ft is not None else None
        if tension_limit is not None and incoming > tension_limit:
            result.disposition = "halted_supplied_limit_exceeded"
            result.reasons.append("The chosen direction's starting tension exceeds the supplied tension ceiling; no section was propagated.")
            return result
        indexed = list(enumerate(request.sections, start=1))
        if request.direction == "reverse":
            indexed.reverse()
        slope_direction = request.forward_slope_direction or "up_slope"
        if request.direction == "reverse":
            slope_direction = "down_slope" if slope_direction == "up_slope" else "up_slope"
        for index, section in indexed:
            pressure = None
            if isinstance(section, RouteBend):
                outgoing = horizontal_bend_outgoing(incoming, weight, coefficient,
                                                    Decimal(section.bend_angle_deg), Decimal(section.bend_radius_ft))
                pressure = pressure_from_tension(outgoing, Decimal(section.bend_radius_ft))
            else:
                angle = request.slope_angle_deg if request.geometry == "collinear_straight_slope" else "0"
                _, _, outgoing = incline_tensions(incoming, weight, coefficient, Decimal(section.length_ft),
                                                  angle, slope_direction)
            maximum = max(incoming, outgoing)
            positive = outgoing > 0
            in_domain = maximum <= NUMERIC_CEILING and (pressure is None or pressure <= NUMERIC_CEILING)
            tension_exceeded = maximum > tension_limit if positive and in_domain and tension_limit is not None else None
            pressure_exceeded = pressure > pressure_limit if positive and in_domain and pressure is not None and pressure_limit is not None else None
            result.steps.append(CableRouteStep(
                original_section_index=index, label=section.label, kind=section.kind,
                incoming_tension_lbf=display(incoming), outgoing_tension_lbf=display(outgoing) if positive and in_domain else None,
                diagnostic_equation_outgoing_lbf=display(outgoing), maximum_endpoint_tension_lbf=display(maximum) if positive and in_domain else None,
                sidewall_pressure_lbf_per_ft=display(pressure) if pressure is not None and positive and in_domain else None,
                exceeds_supplied_tension_limit=tension_exceeded, exceeds_supplied_pressure_limit=pressure_exceeded,
            ))
            result.sections_evaluated += 1
            if not positive:
                result.disposition = "halted_nonpositive_tension"
                result.reasons.append(f"Section {index}: nonpositive equation result is diagnostic only; physical tension, limit checks and further propagation are withheld. Slack/control analysis is unsupported.")
                return result
            if not in_domain:
                result.disposition = "halted_numeric_domain"
                result.reasons.append(f"Section {index}: tension or pressure exceeds this route's software numerical ceiling of 10^60 in lbf or lbf/ft. Further propagation is withheld; this is not a product limit.")
                return result
            if tension_exceeded or pressure_exceeded:
                result.disposition = "halted_supplied_limit_exceeded"
                result.reasons.append(f"Section {index}: a supplied endpoint-tension or bend-pressure ceiling is exceeded; later sections were not evaluated.")
                return result
            incoming = outgoing
        result.final_tension_lbf = display(incoming)
        return result
