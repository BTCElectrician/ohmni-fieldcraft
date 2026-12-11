"""Complete supplied-data sheet retaining demand history and a held ampacity handoff."""
import hashlib
import json
from importlib.resources import files

from ohmni_fieldcraft.calculations.receptacle_demand import calculate
from ohmni_fieldcraft.contracts.electrical import CalculationRecord
from ohmni_fieldcraft.contracts.receptacle_demand import (
    ReceptacleDemandInput,
    ReceptacleDemandOutput,
)
from ohmni_fieldcraft.documents.electrical import CODE_VALUES_USE, literal, source_reference


def receptacle_demand(request: ReceptacleDemandInput) -> ReceptacleDemandOutput:
    values = calculate(request)
    raw = files("ohmni_fieldcraft.resources").joinpath("references/receptacle-demand-2023-v1.json").read_bytes()
    reference = json.loads(raw)
    snapshot = request.model_dump(mode="json")
    encoded = json.dumps(snapshot, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    office_sources = [request.office_floor_area_source_ref, request.office_floor_unit_source_ref]
    record = CalculationRecord(
        method_id="R01.receptacle-demand.nec-2023.v3", reference_version=reference["version"],
        reference_sha256=hashlib.sha256(raw).hexdigest(), input_sha256=hashlib.sha256(encoded).hexdigest(),
        input_snapshot=snapshot, source_refs=[request.connected_load_source_ref, request.breakpoint_source_ref,
                                            request.first_factor_source_ref, request.remainder_factor_source_ref,
                                            request.noncontinuous_classification_source_ref] + ([request.per_yoke_value_source_ref] if request.per_yoke_value_source_ref else []) + [source for source in office_sources if source],
        method_sources=[reference["public_corroboration"]["url"]],
        assumptions=["Ordinary selected Table220.47 component; externally established H/I connected VA, or canonical ordinary single/duplex I-yoke count multiplied by privately sourced per-yoke VA; private band data.",
                     "Confirmed noncontinuous scope is a conservative supported-domain boundary, not a claim that PI1946's proposed exclusion was adopted in2023.",
                     "Explicit office220.43 path uses I-connected load after the same demand bands, then takes the greater of that result and separately supplied office area floor. The area floor is never demand-factored. The branch220.14(J) sequence is not substituted.",
                     "Each demand band is applied once; no additional continuous multiplier, factor reversal, PF or current assumption is used."],
        limitations=["Component study only, not complete feeder/service or branch sizing, code compliance or installation approval. Qualified review and real-user/device acceptance pending.",
                     "Supplied-connected mode preserves externally established H/I VA. Count mode covers only confirmed ordinary single/duplex yokes under220.14(I), with privately confirmed per-yoke VA and physical inventory. Fixed multioutlet assemblies, special/multiple-receptacle equipment and unknown cases are unsupported. No H run-length/usage or other equipment rating calculation is performed.",
                     "Nonoffice mode withholds office scope. Explicit office mode supports only a confirmed whole office building I-receptacle component and its matching gross floor area; mixed occupancies, partial/tenant scope and unknown area/inventory are excluded. Branch220.14(J) calculation is not implemented. Dwelling/hotel, continuous/mixed classification, special loads, alternative demand and other unknowns withhold ALL arithmetic.",
                     "Demand is already applied to this component. Do not demand-factor it again, silently label it noncontinuous or insert it automatically into branch/feeder ampacity inputs. Downstream use requires independent confirmation of applicable load classification, no prior continuous multiplier, complete other loads and the selected consumer's requirements. This tool does not establish that handoff.",
                     "Governing adoption/amendments, source values/applicability, actual inventory, thermal corrections, terminals, protection and final selection remain external. Unknown adoption preserves2023 study context, not approval.",
                     CODE_VALUES_USE, "Development proposals are not adopted law."],
        precision="80-digit Decimal arithmetic with explicit HALF_EVEN intermediate rounding; both bands are calculated from unrounded inputs, then summed without display rounding. Returned quantities round HALF_UP to12 decimal places; arithmetic precision is not source accuracy.",
    )
    rows = ["# 2023 ordinary receptacle-demand component study", "", "**Component study only; no code compliance or installation approval.**", "", "## Outcome", ""]
    if values.demand_component_va is None:
        rows.append("- All demand arithmetic withheld for unsupported or unknown scope.")
    else:
        rows += [f"- Demand component: {values.demand_component_va} VA ({values.demand_component_kva} kVA).",
                 "- Demand was applied here once. No continuous multiplier was applied here."]
    rows += [f"- {literal(reason)}" for reason in values.reasons]
    rows += ["- Automatic branch/feeder ampacity handoff: WITHHELD. Independently establish classification and complete consumer applicability; preserve prior-demand history.",
             "- Noncontinuous eligibility is a conservative study-domain restriction; PI1946's added exclusion is a proposal, not treated as2023 law.", "", "## Complete supplied inputs", ""]
    rows += [f"- {literal(key)}: {literal(json.dumps(value, ensure_ascii=False))}" for key, value in snapshot.items()]
    if values.demand_component_va is not None:
        if values.connected_load_calculated_from_yokes:
            rows += ["", "## Connected-load calculation", "",
                     f"- {request.ordinary_single_duplex_yoke_count} ordinary single/duplex yokes × {request.supplied_va_per_yoke} VA/yoke = {values.connected_load_va_used} VA. Unrounded product feeds the demand bands."]
        rows += ["", "## Evaluated arithmetic", "",
                 f"- First band: min({values.connected_load_va_used}, {request.supplied_breakpoint_va}) = {values.first_band_connected_va} VA; × {request.supplied_first_band_percent}% = {values.first_band_demand_va} VA.",
                 f"- Remainder: max({values.connected_load_va_used} − {request.supplied_breakpoint_va}, 0) = {values.remainder_connected_va} VA; × {request.supplied_remainder_percent}% = {values.remainder_demand_va} VA.",
                 f"- Band sum: {values.first_band_demand_va} + {values.remainder_demand_va} = {values.band_demand_before_office_floor_va} VA. Bands are summed before display rounding."]
        if values.office_area_floor_va is not None:
            rows += [f"- Office floor: {request.office_floor_area_ft2} ft² × {request.supplied_office_floor_va_per_ft2} VA/ft² = {values.office_area_floor_va} VA.",
                     f"- Office220.43 component: max({values.band_demand_before_office_floor_va}, {values.office_area_floor_va}) = {values.demand_component_va} VA; controlling basis: {values.office_controlling_basis}. Comparison uses unrounded operands.",
                     "- Demand is applied to the I-connected load before this greater-of comparison. The area floor receives no demand or continuous multiplier; the lighting-table continuous note is not imported."]
    rows += ["", "## Source identity and precision", "", f"- {literal(record.method_id)}; {literal(record.reference_version)}.",
             "- Original2023 source:220.14(H)/(I)/(J),220.40,220.43,220.47/Table220.47; printed70-93–95/PDF96–98.",
             f"- Original source SHA-256: {reference['original_source']['source_pdf_sha256']}.",
             f"- Input SHA-256: {record.input_sha256}.", f"- Reference SHA-256: {record.reference_sha256}.", f"- {literal(record.precision)}",
             f"- Official development record: {source_reference(record.method_sources[0])} (PI1946, PDF579/footer462of690; proposed addition not adopted here).", "", "## Assumptions and limits", ""]
    rows += [f"- {literal(item)}" for item in record.assumptions + record.limitations]
    rows += ["", "## Supplied source notes", ""] + [f"- {source_reference(source)}" for source in record.source_refs]
    return ReceptacleDemandOutput(values=values, record=record, markdown="\n".join(rows) + "\n")
