"""Incline/vertical straight arithmetic with an explicit nonpositive-tension stop."""

import hashlib
import json
from importlib.resources import files

from ohmni_fieldcraft.calculations.cable_incline import calculate
from ohmni_fieldcraft.contracts.cable_incline import CableInclineInput, CableInclineOutput
from ohmni_fieldcraft.contracts.electrical import CalculationRecord
from ohmni_fieldcraft.contracts.results import IncompleteInput
from ohmni_fieldcraft.documents.electrical import literal, source_reference


def cable_incline(request: CableInclineInput) -> CableInclineOutput:
    for field, prompt, unit in [
        ("incoming_tension_lbf", "What sourced tension enters this straight section, including feed/reel effects?", "lbf"),
        ("cable_weight_lbf_per_ft", "What sourced whole-cable weight applies?", "lbf/ft"),
        ("dynamic_friction_coefficient", "What sourced dynamic friction coefficient applies?", None),
        ("section_length_ft", "What is the actual straight cable-path length, not horizontal projection?", "ft"),
    ]:
        if getattr(request, field) is None:
            raise IncompleteInput(field, prompt, "decimal string", unit)
    values = calculate(request)
    raw = files("ohmni_fieldcraft.resources").joinpath("references/cable-incline-v1.json").read_bytes()
    reference = json.loads(raw)
    snapshot = request.model_dump(mode="json")
    encoded = json.dumps(snapshot, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    sources = [*request.source_refs, request.tension_source_ref, request.cable_weight_source_ref,
               request.friction_source_ref, request.geometry_source_ref]
    if request.tension_limit_source_ref:
        sources.append(request.tension_limit_source_ref)
    record = CalculationRecord(
        method_id="P04.cable-incline-single.v1", reference_version=reference["version"],
        reference_sha256=hashlib.sha256(raw).hexdigest(), input_sha256=hashlib.sha256(encoded).hexdigest(),
        input_snapshot=snapshot, source_refs=sources, method_sources=[reference["url"]],
        assumptions=["One cable with weight factor 1, straight conduit and continuous dynamic motion.",
                     "Slope is measured from horizontal; length is along the actual cable path. Direction is explicit up-slope or down-slope.",
                     "Incoming tension includes feed/reel and upstream effects. No default friction, zero tension or product ceiling is assumed."],
        limitations=["Straight-section arithmetic only. Qualified technical review is pending; engineering use and pulling are not approved.",
                     "Only exact slopes 0, 30, 45, 60 and 90 degrees are supported; other angles are rejected, never rounded.",
                     "A nonpositive equation result is diagnostic only: no physical pulling tension, endpoint maximum or limit comparison is returned.",
                     "No slack, gravity-assisted motion, braking/control, bends, multiple separate cables, start/restart friction, rollers/tray or whole-route analysis.",
                     "All supplied geometry, weight, friction and any tension ceiling/source remain unverified user assertions.",
                     "Any supplied ceiling is compared with both section endpoint tensions. This is not cable/equipment suitability or a governing-system rating determination.",
                     "No sidewall pressure, minimum bend radius, grip/eye/rope/puller/anchor, fill/jamming/clearance, lubrication or temperature review."],
        precision="80-digit Decimal arithmetic, HALF_EVEN intermediate rounding. Exact elementary sine/cosine values and Decimal square roots for the supported slopes. Returned values round HALF_UP to 12 decimal places; stop conditions and ceiling comparisons use unrounded values. Arithmetic digits are not measurement accuracy.",
    )
    direction = "up slope" if request.pull_direction == "up_slope" else "down slope"
    rows = ["# Inclined or vertical cable section", "",
            "**Practice and review only. This does not approve a pull or its control equipment.**", "",
            "## Calculated result", ""]
    if values.outgoing_tension_lbf is not None:
        rows += [f"- Outgoing section tension: {values.outgoing_tension_lbf} lbf.",
                 f"- Maximum of supplied incoming and calculated outgoing endpoint tensions: {values.maximum_endpoint_tension_lbf} lbf.",
                 "- Disposition: straight section arithmetic only."]
    else:
        rows += ["- Physical outgoing tension withheld; the taut-cable calculation does not establish a supported pulling condition.",
                 f"- Diagnostic equation result only: {values.diagnostic_equation_outgoing_lbf} lbf; this is not physical pulling tension.",
                 "- Disposition: nonpositive tension withheld."]
    if values.exceeds_supplied_endpoint_tension_limit is not None:
        rows.append(f'- Either endpoint exceeds supplied tension ceiling: {"yes" if values.exceeds_supplied_endpoint_tension_limit else "no"}; not approval.')
    rows += [f"- {literal(item)}" for item in values.reasons + values.missing_information]
    rows += ["", "## Supplied inputs", "", f"- Scenario: {literal(request.scenario_id)}.",
             f"- Cable: {literal(request.cable_description)}.",
             f"- One cable, straight conduit, continuous motion; {direction}, slope {request.slope_angle_deg} degrees from horizontal."]
    for field, label, unit in [("incoming_tension_lbf", "Incoming tension", "lbf"),
                               ("cable_weight_lbf_per_ft", "Whole-cable weight", "lbf/ft"),
                               ("dynamic_friction_coefficient", "Dynamic friction", "dimensionless"),
                               ("section_length_ft", "Actual straight cable-path length", "ft"),
                               ("tension_limit_lbf", "Supplied endpoint tension ceiling", "lbf")]:
        value = getattr(request, field)
        if value is not None:
            rows.append(f"- {label}: {value} {unit}.")
    sign = "+" if request.pull_direction == "up_slope" else "−"
    rows += ["", "## Calculation", "",
             "Southwire E-8/E-9 with E-16: outgoing tension = incoming tension + weight × length × (dynamic friction × cos(slope) ± sin(slope)); plus for up, minus for down.", "",
             f"- {request.incoming_tension_lbf} + {request.cable_weight_lbf_per_ft} × {request.section_length_ft} × ({request.dynamic_friction_coefficient} × cos({request.slope_angle_deg}°) {sign} sin({request.slope_angle_deg}°)) ≈ {values.diagnostic_equation_outgoing_lbf} lbf.",
             f"- Friction contribution: {values.friction_tension_lbf} lbf; signed gravity contribution: {values.signed_gravity_tension_lbf} lbf.",
             "- The displayed equation is diagnostic only if its outgoing result is nonpositive.", "",
             "## Method and precision", "", f"- Method: {literal(record.method_id)}.",
             f"- Reference: {literal(record.reference_version)}; E-8/E-9/E-16, printed pages 13 and 15.",
             f"- {source_reference(reference['url'])}", f"- {literal(record.precision)}", "", "## Assumptions", ""]
    rows += [f"- {literal(item)}" for item in record.assumptions]
    rows += ["", "## Review state and limits", ""]
    rows += [f"- {literal(item)}" for item in record.limitations]
    rows += ["", "## Source notes to verify", ""]
    rows += [f"- {source_reference(item)}" for item in record.source_refs]
    return CableInclineOutput(values=values, record=record, markdown="\n".join(rows) + "\n")
