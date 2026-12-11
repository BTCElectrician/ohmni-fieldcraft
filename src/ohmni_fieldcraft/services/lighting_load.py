"""Minimum office-lighting component with factored-source provenance and a held ordinary-ampacity handoff."""

import hashlib
import json
from importlib.resources import files

from ohmni_fieldcraft.calculations.lighting_load import calculate
from ohmni_fieldcraft.contracts.electrical import CalculationRecord
from ohmni_fieldcraft.contracts.lighting_load import LightingLoadInput, LightingLoadOutput
from ohmni_fieldcraft.documents.electrical import CODE_VALUES_USE, literal, source_reference


def lighting_load(request: LightingLoadInput) -> LightingLoadOutput:
    values = calculate(request)
    raw = files("ohmni_fieldcraft.resources").joinpath("references/lighting-load-2023-v1.json").read_bytes()
    reference = json.loads(raw)
    snapshot = request.model_dump(mode="json")
    encoded = json.dumps(snapshot, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    sources = [request.floor_area_source_ref, request.unit_load_source_ref, request.demand_source_ref]
    record = CalculationRecord(
        method_id="L01.office-lighting-minimum.nec-2023.v1", reference_version=reference["version"],
        reference_sha256=hashlib.sha256(raw).hexdigest(), input_sha256=hashlib.sha256(encoded).hexdigest(),
        input_snapshot=snapshot, source_refs=sources,
        method_sources=["https://link.nfpa.org/free-access/publications/70/2023"],
        assumptions=["Ordinary 220.42(A) office-type minimum component and supplied 220.5(C) floor area, with privately confirmed unit value, whole-component demand category and notes.",
                     "The source unit value already includes continuous-load treatment. No further continuous multiplier is added, reversed, divided out or reclassified.",
                     "The office-type/all-other-occupancies lookup and values are supplied assertions; no table values or demand tiers are embedded."],
        limitations=["Minimum general-lighting component study only; not complete connected lighting, branch-circuit count, feeder/service load or installation approval. Qualified technical review and real-user/device acceptance are pending.",
                     "Source unit values already include the continuous multiplier. The output is NOT ready as an unfactored branch/feeder ampacity input. Obtain an independently established unfactored continuous/noncontinuous split before those methods; do not divide by 1.25 or relabel the result as noncontinuous automatically.",
                     "220.45 demand treatment here is for the minimum general-illumination component, not determining branch-circuit number. The specified single whole-load category is supplied, not inferred.",
                     "Mixed/other occupancies, tiered/hotel/warehouse demand exceptions, the 220.42(B) energy-code alternative, show-window/track/special loads and actual luminaire/ballast/LED-driver aggregation are unsupported.",
                     "Actual equipment/driver loads, other Article 220 components, occupancy/area/demand applicability, source authorization, corrections/amendments and adoption remain unverified. Source informational power-factor context is not a default PF or watts-to-VA conversion.",
                     CODE_VALUES_USE],
        precision="80-digit Decimal arithmetic with HALF_EVEN intermediate rounding; supplied rate and percentage are multiplied without intermediate display rounding. Returned values round HALF_UP to 12 decimal places. Arithmetic precision is not source or measurement accuracy.",
    )
    rows = ["# 2023 office minimum-lighting study", "",
            "**Minimum component study only. The source unit load already includes continuous-load treatment.**", "",
            "## Outcome", ""]
    if values.source_minimum_lighting_va is None:
        rows.append("- Minimum-component result withheld for unsupported or unknown scope.")
    else:
        rows += [f"- Source-based minimum before supplied demand percentage: {values.source_minimum_lighting_va} VA.",
                 f"- Minimum component after supplied demand percentage: {values.after_supplied_demand_va} VA ({values.after_supplied_demand_kva} kVA)."]
    rows += [f"- {literal(reason)}" for reason in values.reasons]
    rows += ["- Source continuous multiplier: already included; no additional multiplier applied.",
             "- Ordinary branch/feeder ampacity handoff: WITHHELD. An independent unfactored continuous/noncontinuous split is required; no automatic divide or reclassification is performed.",
             "- Complete lighting, branch-circuit count and feeder/service sizing are not determined.", "",
             "## Supplied inputs", "", f"- Scenario: {literal(request.scenario_id)}; occupancy: {literal(request.occupancy_description)}.",
             f"- Occupancy family: office type; floor area: {request.floor_area_ft2} ft².",
             f"- Supplied unit load: {request.supplied_unit_load_va_per_ft2} VA/ft².",
             f"- Supplied whole-component demand: {request.supplied_demand_percent}%; source category: all other occupancies."]
    rows += [f"- {source_reference(source)}" for source in record.source_refs]
    rows += ["", "## Applicability answers", ""]
    for field, value in snapshot.items():
        if isinstance(value, bool) or (value is None and field.endswith(("confirmed", "present", "requested", "included", "multiplier"))):
            rows.append(f'- {literal(field.replace("_", " "))}: {"unknown" if value is None else "yes" if value else "no"}.')
    if values.source_minimum_lighting_va is not None:
        rows += ["", "## Calculation", "",
                 f"- {request.floor_area_ft2} ft² × {request.supplied_unit_load_va_per_ft2} VA/ft² = {values.source_minimum_lighting_va} VA.",
                 f"- {values.source_minimum_lighting_va} VA × {request.supplied_demand_percent}% = {values.after_supplied_demand_va} VA.",
                 "- No extra continuous multiplier or default power factor is applied."]
    rows += ["", "## Method, source identity and precision", "", f"- Method: {literal(record.method_id)}; reference: {literal(record.reference_version)}.",
             "- Original 2023 source: 220.5(C), 220.42(A), Table 220.42(A) and its continuous-load note, 220.45/Table 220.45; printed 70-93–70-95 / PDF 96–98.",
             "- This is the inspected 2023 numbering; an older 220.12 reference is not substituted.",
             f"- Publisher access route: {source_reference(record.method_sources[0])}",
             f"- Input SHA-256: {record.input_sha256}.", f"- Reference SHA-256: {record.reference_sha256}.",
             f"- Inspected original source PDF SHA-256: {reference['source_pdf_sha256']}.", f"- {literal(record.precision)}", "", "## Assumptions", ""]
    rows += [f"- {literal(item)}" for item in record.assumptions]
    rows += ["", "## Review state and limits", ""] + [f"- {literal(item)}" for item in record.limitations]
    return LightingLoadOutput(values=values, record=record, markdown="\n".join(rows) + "\n")
