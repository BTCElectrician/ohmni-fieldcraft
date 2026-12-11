"""Retain inputs, provenance and limits for a bounded bend sidewall-pressure calculation."""

import hashlib
import json
from importlib.resources import files

from ohmni_fieldcraft.calculations.cable_sidewall import calculate
from ohmni_fieldcraft.contracts.cable_sidewall import CableSidewallInput, CableSidewallOutput
from ohmni_fieldcraft.contracts.electrical import CalculationRecord
from ohmni_fieldcraft.contracts.results import IncompleteInput
from ohmni_fieldcraft.documents.electrical import literal, source_reference


def cable_sidewall(request: CableSidewallInput) -> CableSidewallOutput:
    for field, prompt, unit in [
        ("outgoing_tension_lbf", "What sourced tension comes out of this bend? Incoming or straight-section tension is not a substitute.", "lbf"),
        ("bend_radius_ft", "What sourced bend radius applies to the cable path, in feet? Do not supply bend diameter or infer radius from trade size.", "ft"),
    ]:
        if getattr(request, field) is None:
            raise IncompleteInput(field, prompt, "decimal string", unit)
    values = calculate(request)
    raw = files("ohmni_fieldcraft.resources").joinpath("references/cable-sidewall-v1.json").read_bytes()
    reference = json.loads(raw)
    snapshot = request.model_dump(mode="json")
    encoded = json.dumps(snapshot, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    sources = [*request.source_refs, request.tension_source_ref, request.radius_source_ref]
    if request.pressure_limit_source_ref:
        sources.append(request.pressure_limit_source_ref)
    record = CalculationRecord(
        method_id="P02.cable-sidewall-single.v1", reference_version=reference["version"],
        reference_sha256=hashlib.sha256(raw).hexdigest(), input_sha256=hashlib.sha256(encoded).hexdigest(),
        input_snapshot=snapshot, source_refs=sources, method_sources=[reference["url"]],
        assumptions=["One single-conductor cable or one multiple-conductor cable under a common jacket.",
                     "Tension is supplied at the bend exit, not entering the bend or leaving the preceding straight section.",
                     "The supplied radius applies to the cable bend path; its source/applicability has not been verified by this tool."],
        limitations=["Bend sidewall-pressure arithmetic only. Qualified technical review is pending; engineering use and pulling are not approved.",
                     "Outgoing bend tension is not predicted or propagated; a straight-section result cannot stand in for it.",
                     "No multiple separate cables, cradled/triangular bundle factors, contact-stress analysis, or bend-radius compliance check.",
                     "Supplied tension, radius and any pressure ceiling/source are unverified user assertions. No pressure limit or product suitability is inferred.",
                     "No cable/grip/rope/puller/anchor tension ratings, jamming, clearance, fill, temperature, lubrication compatibility or whole-route approval.",
                     "Pressure here is force per bend length in lbf/ft, not area pressure in psi."],
        precision="80-digit Decimal division with HALF_EVEN intermediate rounding. Returned pressure rounds HALF_UP to 12 decimal places; supplied-ceiling comparisons use the unrounded quotient. Arithmetic digits are not measurement accuracy.",
    )
    rows = ["# Cable bend sidewall pressure", "",
            "**Practice and review only. This calculation does not approve the bend or pull.**", "",
            "## Calculated result", "",
            f"- Sidewall bearing pressure: {values.sidewall_pressure_lbf_per_ft} lbf/ft (force per bend length, not psi).",
            "- Disposition: bend sidewall arithmetic only."]
    if values.exceeds_supplied_pressure_limit is not None:
        rows.append(f'- Exceeds supplied pressure ceiling: {"yes" if values.exceeds_supplied_pressure_limit else "no"}.')
        rows.append("- This comparison does not establish cable suitability or permission to pull.")
    rows += [f"- {literal(item)}" for item in values.missing_information]
    rows += ["", "## Supplied inputs", "", f"- Scenario: {literal(request.scenario_id)}.",
             f"- Cable: {literal(request.cable_description)}.",
             "- Configuration: one cable or multiple conductors under one common jacket.",
             f"- Outgoing bend tension: {request.outgoing_tension_lbf} lbf; source: {source_reference(request.tension_source_ref)}",
             f"- Bend radius: {request.bend_radius_ft} ft; source: {source_reference(request.radius_source_ref)}"]
    if request.pressure_limit_lbf_per_ft is not None:
        rows.append(f"- Supplied pressure ceiling: {request.pressure_limit_lbf_per_ft} lbf/ft; source: {source_reference(request.pressure_limit_source_ref)}")
    rows += ["", "## Calculation", "",
             "Southwire E-20: sidewall pressure = outgoing bend tension / bend radius.", "",
             f"- {request.outgoing_tension_lbf} lbf / {request.bend_radius_ft} ft ≈ {values.sidewall_pressure_lbf_per_ft} lbf/ft (returned precision).", "",
             "## Method and precision", "", f"- Method: {literal(record.method_id)}.",
             f"- Reference: {literal(record.reference_version)}; Southwire E-20, printed page 16 / PDF page 19.",
             f"- {source_reference(reference['url'])}", f"- {literal(record.precision)}", "",
             "## Assumptions", ""]
    rows += [f"- {literal(item)}" for item in record.assumptions]
    rows += ["", "## Review state and limits", ""]
    rows += [f"- {literal(item)}" for item in record.limitations]
    rows += ["", "## Source notes to verify", ""]
    rows += [f"- {source_reference(item)}" for item in record.source_refs]
    return CableSidewallOutput(values=values, record=record, markdown="\n".join(rows) + "\n")
