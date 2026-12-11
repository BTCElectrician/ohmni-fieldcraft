"""Retain an explicit route, source assumptions, bounded traversal and stopped-section evidence."""

import hashlib
import json
from importlib.resources import files

from ohmni_fieldcraft.calculations.cable_route import calculate
from ohmni_fieldcraft.contracts.cable_route import CableRouteInput, CableRouteOutput, RouteBend
from ohmni_fieldcraft.contracts.electrical import CalculationRecord
from ohmni_fieldcraft.contracts.results import IncompleteInput
from ohmni_fieldcraft.documents.electrical import literal, source_reference


def cable_route(request: CableRouteInput) -> CableRouteOutput:
    field = "forward_starting_tension_lbf" if request.direction == "forward" else "reverse_starting_tension_lbf"
    if getattr(request, field) is None:
        raise IncompleteInput(field, "What separately sourced starting tension applies at this direction's entry, including reel/feed assumptions? Never reuse the other direction's value by default.", "decimal string", "lbf")
    for field, prompt, unit in [
        ("cable_weight_lbf_per_ft", "What sourced whole-cable weight applies throughout this route?", "lbf/ft"),
        ("dynamic_friction_coefficient", "What sourced dynamic coefficient applies to all supplied sections in this chosen direction?", None),
    ]:
        if getattr(request, field) is None:
            raise IncompleteInput(field, prompt, "decimal string", unit)
    values = calculate(request)
    raw = files("ohmni_fieldcraft.resources").joinpath("references/cable-route-v1.json").read_bytes()
    reference = json.loads(raw)
    snapshot = request.model_dump(mode="json")
    encoded = json.dumps(snapshot, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    sources = [*request.source_refs, request.cable_weight_source_ref, request.friction_source_ref, request.geometry_source_ref]
    sources += [source for source in [request.forward_starting_tension_source_ref, request.reverse_starting_tension_source_ref,
                request.tension_limit_source_ref, request.pressure_limit_source_ref] if source]
    sources += [section.geometry_source_ref for section in request.sections]
    record = CalculationRecord(
        method_id="P05.cable-route-single.v1", reference_version=reference["version"],
        reference_sha256=hashlib.sha256(raw).hexdigest(), input_sha256=hashlib.sha256(encoded).hexdigest(),
        input_snapshot=snapshot, source_refs=sources, method_sources=[reference["url"]],
        assumptions=["One cable and continuous dynamic motion. Supplied whole-cable weight and friction apply throughout this route in the chosen direction.",
                     "Geometry is entirely horizontal planar straight/bend sections, or collinear straight sections at one explicit supported slope. No transition is inferred.",
                     "The selected direction has its own supplied starting tension and source, including reel/feed effects; reverse is withheld unless path/conditions are explicitly confirmed.",
                     "Existing E-7/E-8/E-9/E-10/E-16/E-20 kernels are composed with unrounded Decimal intermediate tensions. Source section order is retained in the record."],
        limitations=["Route arithmetic only. Qualified technical review is pending; engineering use and pulling are not approved.",
                     "At most 20 sections. Friction is greater than 0 and at most 10. Horizontal bend turns are greater than 0 and at most 180 degrees; constant slopes are 0/30/45/60/90 degrees. These are software scope bounds, not product recommendations.",
                     "No mixed-slope transitions, vertical/out-of-plane bends, multiple separate cables, variable friction by section, rollers/tray, static/start/restart, slack or braking/control analysis.",
                     "Vertical-bend E-11 through E-14 direction/concavity/notation interpretation is not sufficiently verified for implementation. A horizontal bend is never substituted.",
                     "Nonpositive equation tension, a supplied ceiling exceedance, or the route numerical ceiling halts propagation; final route tension remains withheld. Later sections are not evaluated.",
                     "Starting tension is checked against the supplied ceiling before propagation; section tension comparisons cover both endpoints, and pressure is checked only at bends. No supplied ceiling means no such limit check.",
                     "The numerical ceiling 10^60 lbf or lbf/ft is a software calculation bound, not an equipment rating. Diagnostic equation results are not physical pulling tensions when withheld.",
                     "Sources, route continuity/reversal applicability and all inputs/limits are unverified user assertions. No cable/grip/eye/rope/puller/anchor rating, bend-radius suitability, fill/jamming/clearance, lubrication, temperature or installation acceptance is established."],
        precision="100-digit Decimal arithmetic with HALF_EVEN intermediate rounding. Existing exact-angle/square-root and full horizontal-bend exponential kernels are reused; pressure receives the unrounded bend tension. Displayed quantities round HALF_UP to 12 decimal places; stops and ceiling comparisons use unrounded results. Reproducible inputs and section order are retained. Arithmetic precision is not input accuracy.",
    )
    rows = ["# Sequenced cable-route arithmetic", "",
            "**Practice and review only. A completed arithmetic route is not an approved pull plan.**", "",
            "## Outcome", "", f"- Disposition: {literal(values.disposition)}.",
            f"- Sections evaluated: {values.sections_evaluated} of {values.sections_total}."]
    if values.final_tension_lbf is not None:
        rows.append(f"- Final route tension: {values.final_tension_lbf} lbf.")
    else:
        rows.append("- Final route tension withheld; propagation did not complete.")
    rows += [f"- {literal(item)}" for item in values.reasons + values.missing_information]
    rows += ["", "## Supplied route inputs", "", f"- Scenario: {literal(request.scenario_id)}.",
             f"- Cable: {literal(request.cable_description)}; one cable, continuous dynamic motion.",
             f"- Geometry: {literal(request.geometry)}; chosen direction: {request.direction}.",
             f'- Reverse path/conditions confirmed: {"unknown" if request.reverse_geometry_confirmed is None else "yes" if request.reverse_geometry_confirmed else "no"}.',
             f"- Whole-cable weight: {request.cable_weight_lbf_per_ft} lbf/ft; dynamic friction: {request.dynamic_friction_coefficient}."]
    for direction in ["forward", "reverse"]:
        value = getattr(request, f"{direction}_starting_tension_lbf")
        source = getattr(request, f"{direction}_starting_tension_source_ref")
        rows.append(f'- {direction.capitalize()} starting tension: {value + " lbf" if value is not None else "not supplied"}'
                    + (f"; source: {source_reference(source)}" if source else "."))
    if request.slope_angle_deg is not None:
        rows.append(f"- Constant slope: {request.slope_angle_deg} degrees; forward direction: {literal(request.forward_slope_direction)}. Reverse flips up/down.")
    for field, label, unit in [("tension_limit_lbf", "Supplied endpoint tension ceiling", "lbf"),
                               ("pressure_limit_lbf_per_ft", "Supplied bend pressure ceiling", "lbf/ft")]:
        value = getattr(request, field)
        rows.append(f'- {label}: {value + " " + unit if value is not None else "not supplied"}.')
    rows += ["", "### Sections in supplied forward order", ""]
    for index, section in enumerate(request.sections, start=1):
        geometry = (f"horizontal bend, turn {section.bend_angle_deg} degrees, cable-path radius {section.bend_radius_ft} ft"
                    if isinstance(section, RouteBend) else f"straight cable-path length {section.length_ft} ft")
        rows.append(f"- {index}. {literal(section.label)}: {geometry}; source: {source_reference(section.geometry_source_ref)}")
    rows += ["", "## Evaluated sequence", "",
             "Reported tensions below are rounded for display. The next section receives the unrounded result, not this displayed value.", ""]
    for step in values.steps:
        rows.append(f"### Section {step.original_section_index}: {literal(step.label)}")
        rows += ["", f"- Incoming tension: {step.incoming_tension_lbf} lbf."]
        section = request.sections[step.original_section_index - 1]
        if isinstance(section, RouteBend):
            x = f"{request.dynamic_friction_coefficient} × ({section.bend_angle_deg} × π / 180)"
            rows += [f"- Shared E-10: outgoing = {step.incoming_tension_lbf} × cosh({x}) + sinh({x}) × sqrt({step.incoming_tension_lbf}² + ({request.cable_weight_lbf_per_ft} × {section.bend_radius_ft})²), using lbf and ft.",
                     f"- Shared E-20: pressure = unrounded outgoing tension / {section.bend_radius_ft} ft."]
        else:
            angle = request.slope_angle_deg if request.geometry == "collinear_straight_slope" else "0"
            direction = request.forward_slope_direction or "up_slope"
            if request.direction == "reverse":
                direction = "down_slope" if direction == "up_slope" else "up_slope"
            sign = "+" if direction == "up_slope" else "−"
            rows.append(f"- Shared E-8/E-9 (E-7 at 0°): outgoing = {step.incoming_tension_lbf} + {request.cable_weight_lbf_per_ft} × {section.length_ft} × ({request.dynamic_friction_coefficient} × cos({angle}°) {sign} sin({angle}°)), using lbf and ft.")
        if step.outgoing_tension_lbf is not None:
            rows.append(f"- Outgoing tension: {step.outgoing_tension_lbf} lbf; maximum endpoint tension: {step.maximum_endpoint_tension_lbf} lbf.")
        else:
            rows.append(f"- Diagnostic equation result only: {step.diagnostic_equation_outgoing_lbf} lbf. Physical outgoing tension withheld.")
        if step.sidewall_pressure_lbf_per_ft is not None:
            rows.append(f"- Bend sidewall pressure: {step.sidewall_pressure_lbf_per_ft} lbf/ft, not psi.")
        for name, exceeded in [("endpoint tension", step.exceeds_supplied_tension_limit), ("bend pressure", step.exceeds_supplied_pressure_limit)]:
            if exceeded is not None:
                rows.append(f'- Exceeds supplied {name} ceiling: {"yes" if exceeded else "no"}.')
        rows.append("")
    rows += ["## Method and precision", "", f"- Method: {literal(record.method_id)}; shared section methods P01/P03/P04 and sidewall P02.",
             f"- Reference: {literal(record.reference_version)}; printed pages 13, 15, 16 and 19.",
             f"- {source_reference(reference['url'])}", f"- {literal(record.precision)}", "", "## Assumptions", ""]
    rows += [f"- {literal(item)}" for item in record.assumptions]
    rows += ["", "## Review state and limits", ""]
    rows += [f"- {literal(item)}" for item in record.limitations]
    rows += ["", "## Source notes to verify", ""]
    rows += [f"- {source_reference(item)}" for item in record.source_refs]
    return CableRouteOutput(values=values, record=record, markdown="\n".join(rows) + "\n")
