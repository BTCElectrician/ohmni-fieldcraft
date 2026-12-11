"""Source-bounded horizontal bend tension with an unrounded shared sidewall calculation."""

import hashlib
import json
from importlib.resources import files

from ohmni_fieldcraft.calculations.cable_bend import calculate
from ohmni_fieldcraft.contracts.cable_bend import CableBendInput, CableBendOutput
from ohmni_fieldcraft.contracts.electrical import CalculationRecord
from ohmni_fieldcraft.contracts.results import IncompleteInput
from ohmni_fieldcraft.documents.electrical import literal, source_reference


def cable_bend(request: CableBendInput) -> CableBendOutput:
    for field, prompt, unit in [
        ("incoming_tension_lbf", "What sourced tension enters this bend, including upstream/reel effects?", "lbf"),
        ("cable_weight_lbf_per_ft", "What is the sourced whole-cable weight per foot?", "lbf/ft"),
        ("dynamic_friction_coefficient", "What supplied dynamic coefficient applies to this cable/conduit/lubricant condition?", None),
        ("bend_angle_deg", "What is the sourced turn angle of this horizontal planar bend?", "degrees"),
        ("bend_radius_ft", "What sourced bend radius applies to the actual cable path?", "ft"),
    ]:
        if getattr(request, field) is None:
            raise IncompleteInput(field, prompt, "decimal string", unit)
    values = calculate(request)
    raw = files("ohmni_fieldcraft.resources").joinpath("references/cable-bend-v1.json").read_bytes()
    reference = json.loads(raw)
    snapshot = request.model_dump(mode="json")
    encoded = json.dumps(snapshot, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    sources = [*request.source_refs, request.tension_source_ref, request.cable_weight_source_ref,
               request.friction_source_ref, request.geometry_source_ref]
    sources += [source for source in [request.tension_limit_source_ref, request.pressure_limit_source_ref] if source]
    record = CalculationRecord(
        method_id="P03.cable-bend-horizontal-single.v1", reference_version=reference["version"],
        reference_sha256=hashlib.sha256(raw).hexdigest(), input_sha256=hashlib.sha256(encoded).hexdigest(),
        input_snapshot=snapshot, source_refs=sources, method_sources=[reference["url"]],
        assumptions=["One cable with weight factor 1; continuous dynamic motion in a horizontal planar conduit bend.",
                     "Incoming tension includes preceding sections/reel effects; weight, friction, turn angle and radius are explicitly supplied.",
                     "Full Southwire E-10 is used; its weight/radius term is retained. E-20 receives the unrounded outgoing bend tension through the shared sidewall kernel."],
        limitations=["Horizontal bend and sidewall arithmetic only. Qualified technical review is pending; engineering use and pulling are not approved.",
                     "No vertical/out-of-plane bends, multiple separate cables, rollers/sheaves, starting/restarting motion or whole-route planning.",
                     "All source notes, geometry, friction and any supplied tension/pressure ceilings remain unverified user assertions.",
                     "No minimum bend-radius, cable/grip/eye/rope/puller/anchor rating, jamming, clearance, fill, temperature or lubricant-compatibility approval.",
                     "Software scope is turns greater than 0 and at most 180 degrees and friction greater than 0 and at most 10; these are not manufacturer operating recommendations.",
                     "Sidewall pressure is in lbf/ft, not psi. Standalone sidewall calculations using a rounded exported tension may differ near a boundary."],
        precision="100-digit Decimal arithmetic with HALF_EVEN intermediate rounding; a 100-digit pi constant converts degrees to radians. Decimal exp and sqrt evaluate the full horizontal bend equation. Returned quantities round HALF_UP to 12 decimal places; pressure and ceiling comparisons use unrounded bend results. Arithmetic precision is not measurement accuracy.",
    )
    x = f"{request.dynamic_friction_coefficient} × ({request.bend_angle_deg} × π / 180)"
    rows = ["# Horizontal cable bend tension and pressure", "",
            "**Practice and review only. This is one horizontal planar bend, not an approved pull plan.**", "",
            "## Calculated result", "", f"- Outgoing bend tension: {values.outgoing_tension_lbf} lbf.",
            f"- Added tension across bend: {values.added_tension_lbf} lbf.",
            f"- Sidewall pressure from unrounded outgoing tension: {values.sidewall_pressure_lbf_per_ft} lbf/ft (not psi).",
            "- Disposition: horizontal bend arithmetic only."]
    for label, exceeded in [("tension", values.exceeds_supplied_tension_limit), ("pressure", values.exceeds_supplied_pressure_limit)]:
        if exceeded is not None:
            rows.append(f'- Exceeds supplied {label} ceiling: {"yes" if exceeded else "no"}; this is not approval.')
    rows += [f"- {literal(item)}" for item in values.missing_information]
    rows += ["", "## Supplied inputs", "", f"- Scenario: {literal(request.scenario_id)}.",
             f"- Cable: {literal(request.cable_description)}.",
             "- Configuration: one cable, continuous dynamic motion, horizontal planar conduit bend."]
    for field, label, unit in [("incoming_tension_lbf", "Incoming bend tension", "lbf"),
                               ("cable_weight_lbf_per_ft", "Whole-cable weight", "lbf/ft"),
                               ("dynamic_friction_coefficient", "Dynamic friction coefficient", "dimensionless"),
                               ("bend_angle_deg", "Bend turn angle", "degrees"),
                               ("bend_radius_ft", "Cable-path bend radius", "ft"),
                               ("tension_limit_lbf", "Supplied tension ceiling", "lbf"),
                               ("pressure_limit_lbf_per_ft", "Supplied pressure ceiling", "lbf/ft")]:
        value = getattr(request, field)
        if value is not None:
            rows.append(f"- {label}: {value} {unit}.")
    rows += ["", "## Calculation", "",
             "Southwire E-10 with E-16: outgoing tension = incoming tension × cosh(friction × turn radians) + sinh(friction × turn radians) × sqrt(incoming tension² + (whole-cable weight × radius)²).", "",
             f"- Outgoing tension: {request.incoming_tension_lbf} × cosh({x}) + sinh({x}) × sqrt({request.incoming_tension_lbf}² + ({request.cable_weight_lbf_per_ft} × {request.bend_radius_ft})²) ≈ {values.outgoing_tension_lbf} lbf.",
             f"- Shared Southwire E-20 sidewall method: unrounded outgoing tension / {request.bend_radius_ft} ft ≈ {values.sidewall_pressure_lbf_per_ft} lbf/ft.",
             "- cosh and sinh are hyperbolic cosine and sine; all tensions/weights/radii above use lbf and ft. Intermediate values are not replaced with their displayed rounded values.", "",
             "## Method and precision", "", f"- Method: {literal(record.method_id)}; sidewall: {literal(values.sidewall_method_id)}.",
             f"- Reference: {literal(record.reference_version)}; E-10/E-16/E-20, printed pages 13, 15, 16.",
             f"- {source_reference(reference['url'])}", f"- {literal(record.precision)}", "", "## Assumptions", ""]
    rows += [f"- {literal(item)}" for item in record.assumptions]
    rows += ["", "## Review state and limits", ""]
    rows += [f"- {literal(item)}" for item in record.limitations]
    rows += ["", "## Source notes to verify", ""]
    rows += [f"- {source_reference(item)}" for item in record.source_refs]
    return CableBendOutput(values=values, record=record, markdown="\n".join(rows) + "\n")
