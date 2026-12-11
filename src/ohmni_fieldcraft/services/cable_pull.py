"""Validate required pull inputs, run shared mechanics, and retain a readable record."""

import hashlib
import json
from importlib.resources import files

from ohmni_fieldcraft.calculations.cable_pull import calculate
from ohmni_fieldcraft.contracts.cable_pull import CablePullInput, CablePullOutput
from ohmni_fieldcraft.contracts.electrical import CalculationRecord
from ohmni_fieldcraft.contracts.results import IncompleteInput
from ohmni_fieldcraft.documents.electrical import literal, source_reference


def cable_pull(request: CablePullInput) -> CablePullOutput:
    required = [("length_ft", "What is the horizontal straight section length?", "ft"),
                ("cable_weight_lbf_per_ft", "What is the supplied whole cable weight per foot?", "lbf/ft"),
                ("dynamic_friction_coefficient", "What dynamic friction coefficient applies to these conditions?", None),
                ("incoming_tension_lbf", "What tension enters this section, including reel/feed drag? Use 0 only if explicitly supported.", "lbf")]
    for field, prompt, unit in required:
        if getattr(request, field) is None:
            raise IncompleteInput(field, prompt, "decimal string", unit)
    values = calculate(request)
    raw = files("ohmni_fieldcraft.resources").joinpath("references/cable-pull-v1.json").read_bytes()
    reference = json.loads(raw)
    snapshot = request.model_dump(mode="json")
    encoded = json.dumps(snapshot, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    sources = [*request.source_refs, request.length_source_ref, request.cable_weight_source_ref,
               request.friction_source_ref, request.incoming_tension_source_ref]
    if request.tension_limit_source_ref:
        sources.append(request.tension_limit_source_ref)
    record = CalculationRecord(
        method_id="P01.cable-pull-horizontal-single.v1", reference_version=reference["version"],
        reference_sha256=hashlib.sha256(raw).hexdigest(), input_snapshot=snapshot,
        input_sha256=hashlib.sha256(encoded).hexdigest(), source_refs=sources,
        method_sources=[reference["url"]],
        assumptions=["One cable; Southwire E-16 weight correction factor is 1.",
                     "One horizontal straight conduit section; continuous motion with a supplied dynamic friction coefficient.",
                     "Supplied incoming tension accounts for upstream sections and reel/feed drag; no zero-tension default."],
        limitations=["Section arithmetic only. Qualified technical review is pending; engineering use and pulling are not approved.",
                     "Supplied weight, friction, length, incoming tension, and any limit/source remain unverified user assertions.",
                     "No bends, inclines, vertical sections, separate cable bundles, rollers/tray, or starting/restarting friction.",
                     "No sidewall pressure, bend-radius, jamming, clearance, fill, lubrication compatibility, or temperature check.",
                     "No cable, grip, eye, rope, swivel, puller or anchor rating is inferred. A supplied ceiling comparison does not establish the governing system limit.",
                     "No pull direction comparison, whole-route feasibility decision, monitoring or installation approval."],
        precision="100-digit Decimal arithmetic; exact decimal multiplication/addition for the allowed input grammar. Results are not rounded; comparisons use these values. Arithmetic digits are not measurement accuracy.",
    )
    rows = ["# Cable-pull section planning", "",
            "**Practice and review only. This is one straight section, not an approved pull plan.**", "",
            "## Calculated result", "",
            f"- Added friction tension: {values.friction_tension_lbf} lbf.",
            f"- Outgoing section tension: {values.outgoing_tension_lbf} lbf.",
            "- Disposition: section arithmetic only."]
    if values.exceeds_supplied_tension_limit is not None:
        rows.append(f'- Exceeds supplied tension ceiling: {"yes" if values.exceeds_supplied_tension_limit else "no"}.')
        rows.append("- This comparison does not approve the cable or pulling system.")
    rows += [f"- {literal(item)}" for item in values.missing_information]
    rows += ["", "## Supplied inputs", "", f"- Scenario: {literal(request.scenario_id)}.",
             f"- Cable: {literal(request.cable_description)}.",
             "- Geometry and motion: one cable, horizontal straight conduit, continuous dynamic pull."]
    for field, label, unit, source in [
        ("length_ft", "Section length", "ft", request.length_source_ref),
        ("cable_weight_lbf_per_ft", "Whole cable weight", "lbf/ft", request.cable_weight_source_ref),
        ("dynamic_friction_coefficient", "Dynamic friction coefficient", "dimensionless", request.friction_source_ref),
        ("incoming_tension_lbf", "Incoming tension", "lbf", request.incoming_tension_source_ref),
        ("tension_limit_lbf", "Supplied tension ceiling", "lbf", request.tension_limit_source_ref),
    ]:
        value = getattr(request, field)
        if value is not None:
            rows.append(f"- {label}: {value} {unit}; source: {source_reference(source)}")
    rows += ["", "## Calculation", "",
             "Southwire E-7 with E-16: outgoing tension = incoming tension + (single-cable weight factor × dynamic friction coefficient × whole cable weight per foot × section length).", "",
             f'- Added friction: 1 × {request.dynamic_friction_coefficient} × {request.cable_weight_lbf_per_ft} lbf/ft × {request.length_ft} ft = {values.friction_tension_lbf} lbf.',
             f'- Outgoing tension: {request.incoming_tension_lbf} lbf + {values.friction_tension_lbf} lbf = {values.outgoing_tension_lbf} lbf.']
    rows += ["", "## Method and precision", "", f"- Method: {literal(record.method_id)}.",
             f"- Reference: {literal(record.reference_version)}; Southwire E-7 and E-16, printed pages 13 and 15.",
             f"- {source_reference(reference['url'])}", f"- {literal(record.precision)}", "",
             "## Assumptions", ""]
    rows += [f"- {literal(item)}" for item in record.assumptions]
    rows += ["", "## Review state and limits", ""]
    rows += [f"- {literal(item)}" for item in record.limitations]
    rows += ["", "## Source notes to verify", ""]
    rows += [f"- {source_reference(item)}" for item in record.source_refs]
    return CablePullOutput(values=values, record=record, markdown="\n".join(rows) + "\n")
