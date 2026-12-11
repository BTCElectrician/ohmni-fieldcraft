"""Ordinary 2023 feeder study, with external calculated-load and source limits kept explicit."""

import hashlib
import json
from importlib.resources import files

from ohmni_fieldcraft.calculations.feeder_ampacity import calculate
from ohmni_fieldcraft.contracts.electrical import CalculationRecord
from ohmni_fieldcraft.contracts.feeder_ampacity import FeederAmpacityInput, FeederAmpacityOutput
from ohmni_fieldcraft.documents.electrical import CODE_VALUES_USE, literal, source_reference


def feeder_ampacity(request: FeederAmpacityInput) -> FeederAmpacityOutput:
    values = calculate(request)
    raw = files("ohmni_fieldcraft.resources").joinpath("references/feeder-ampacity-2023-v1.json").read_bytes()
    reference = json.loads(raw)
    continuous_operand = values.raw_continuous_load_a if values.raw_load_handoff_used else request.continuous_load_a
    noncontinuous_operand = values.raw_noncontinuous_load_a if values.raw_load_handoff_used else request.noncontinuous_load_a
    snapshot = request.model_dump(mode="json")
    encoded = json.dumps(snapshot, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    sources = [request.load_source_ref, request.article220_calculation_source_ref, request.ampacity_source_ref]
    if request.adjustment_factors_source_ref:
        sources.append(request.adjustment_factors_source_ref)
    if request.canonical_unrounded_load_handoff:
        sources.append(request.canonical_unrounded_load_handoff.source_ref)
    record = CalculationRecord(
        method_id="F01.feeder-ampacity.canonical-raw.nec-2023.v1" if request.canonical_unrounded_load_handoff else "F01.feeder-ampacity.nec-2023.v1", reference_version=reference["version"],
        reference_sha256=hashlib.sha256(raw).hexdigest(), input_sha256=hashlib.sha256(encoded).hexdigest(),
        input_snapshot=snapshot, source_refs=sources, method_sources=[reference["public_corroboration"]["url"]],
        assumptions=["Explicitly selected ordinary 2023 study for an ungrounded feeder conductor within Article 215 voltage scope, without invoking any of the three original exceptions.",
                     "Continuous and noncontinuous currents are an externally calculated, source-backed Article 220 load split applicable to the studied conductor; they are not already multiplied for continuous duty.",
                     "Pre-adjustment ampacity and post-adjustment ampacity or its complete factor basis refer to the same conductor. Identical arithmetic is shared with branch studies; feeder applicability is evaluated separately."],
        limitations=["Necessary ordinary feeder comparisons only; not complete feeder/service sizing, wire selection, overcurrent protection or installation approval. Qualified technical review and real-user/device acceptance are pending.",
                     "No Article 220 demand table, demand-factor selection, load aggregation, phase allocation, continuous classification, neutral reduction, service sizing or actual calculation-source validation is implemented.",
                     "Grounded/neutral and equipment-ground conductors, parallel conductors, requested 100%-assembly/pressure-connector/grounded exceptions, special-load rules and additional 215.2(C) service-conductor-minimum cases are unsupported or withheld when unknown.",
                     "215.2(A)(2) uses its stated 310.14 ampacity basis after applicable adjustments/corrections; no ampacity table row, temperature column or correction factor is inferred. Supplied factors are not validated for applicability by this tool.",
                     "110.14(C) terminations,215.2(B)/(C) other minima,215.3 protection, equipment instructions, local amendments, adoption and final selection remain separate checks.",
                     "Unknown eligibility for an unused optional exception does not block an explicitly selected ordinary path. Requested reliance on one is never silently applied. No proposed fourth exception from Public Input 495 is used.",
                     "Public development records corroborate existing text/history, not adopted proposals.", CODE_VALUES_USE],
        precision="80-digit Decimal arithmetic with HALF_EVEN intermediate rounding; shared ordinary-load and supplied-factor kernels. Optional canonical raw handoff requires source/parent confirmation and exact upward12-place reconciliation to both legacy current fields; raw operands alone determine comparisons. Returned quantities round HALF_UP to 12 decimal places; comparisons use unrounded values. Arithmetic precision is not source or measurement accuracy.",
    )
    rows = ["# 2023 ordinary feeder ampacity study", "",
            "**Study only. This is not complete feeder/service sizing, conductor selection or approval.**", "",
            f"- Scenario: {literal(request.scenario_id)}; candidate: {literal(request.conductor_description)}.",
            f"- System: {request.system}; nominal voltage: {request.nominal_voltage_v} V.",
            f'- Conductor role: {literal(request.feeder_conductor_role) if request.feeder_conductor_role else "unknown"}.',
            f"- Externally calculated continuous load: {request.continuous_load_a} A; noncontinuous: {request.noncontinuous_load_a} A.",
            f"- Article 220 calculation source: {source_reference(request.article220_calculation_source_ref)}", "",
            "## Conditional ordinary comparisons", ""]
    if request.canonical_unrounded_load_handoff:
        handoff = request.canonical_unrounded_load_handoff
        rows += [f"- Canonical raw-current handoff used: {values.raw_load_handoff_used}; original user-confirmed C/N fields above are UPWARD12-place displays, not comparison operands.",
                 f"- Raw continuous operand: {literal(continuous_operand)} A; raw noncontinuous operand: {literal(noncontinuous_operand)} A.",
                 f"- Raw handoff basis: {handoff.system}/{handoff.voltage_basis}, {handoff.line_to_line_voltage_v} V. Parent method: {literal(handoff.source_method_id)}; parent input SHA-256: {handoff.parent_input_sha256}; parent source/balanced basis confirmed: {handoff.parent_source_and_balanced_load_basis_confirmed}.",
                 "- Replay this full leaf input, including its canonical handoff, to reproduce raw comparisons; do not drop it and reuse rounded displays."]
    if values.ordinary_load_floor_a is not None:
        rows.append(f"- 215.2(A)(1) floor: {noncontinuous_operand} + 1.25 × {continuous_operand} = {values.ordinary_load_floor_a} A.")
        check = values.supplied_base_ampacity_below_floor
        rows.append(f'- Supplied base ampacity {request.supplied_31014_ampacity_a} A below that floor: {"withheld" if check is None else "yes" if check else "no"}.')
    else:
        rows.append("- Continuous load is explicitly 0 A; the continuous-load-specific comparison is not applied. The maximum-load comparison remains separate.")
    rows.append(f"- 215.2(A)(2) load threshold: {continuous_operand} + {noncontinuous_operand} = {values.post_adjustment_load_requirement_a} A.")
    if request.supplied_adjusted_ampacity_a is None:
        rows.append(f"- Supplied adjustment arithmetic: {request.adjustment_base_ampacity_a} × {request.temperature_correction_factor} × {request.conductor_count_adjustment_factor} = {values.adjusted_ampacity_used_a} A.")
    else:
        rows.append(f"- Supplied adjusted ampacity: {request.supplied_adjusted_ampacity_a} A.")
    check = values.adjusted_ampacity_below_requirement
    rows.append(f'- Adjusted ampacity below maximum-load threshold: {"withheld" if check is None else "yes" if check else "no"}.')
    rows += ["- The two comparisons use different ampacity bases; they are not collapsed into one maximum threshold.",
             f'- Disposition: {"ordinary feeder study only" if values.ordinary_path_supported_by_inputs else "comparisons withheld for unsupported or unknown scope"}.']
    rows += [f"- {literal(reason)}" for reason in values.reasons]
    rows += ["", "## Supplied applicability answers", ""]
    for field, value in snapshot.items():
        if isinstance(value, bool) or (value is None and field.endswith(("confirmed", "exception", "rule", "present", "applies"))):
            rows.append(f'- {literal(field.replace("_", " "))}: {"unknown" if value is None else "yes" if value else "no"}.')
    rows.append("- Adoption is an unverified supplied assertion; unknown adoption retains a 2023 study, not governing-law status.")
    rows += ["", "## Method, source and precision", "", f"- Method: {literal(record.method_id)}; reference: {literal(record.reference_version)}.",
             "- Original source: 2023 NEC 215.1/215.2, printed 70-90 / PDF 93; related 220.1/.3 at 70-92 / PDF 95 and 220.40 at 70-94 / PDF 97. Source text/tables are not reproduced.",
             f"- {source_reference(record.method_sources[0])}",
             "- Public Input 495, PDF 51 / footer 46 of 533, reproduces existing 215.2(A)(1) while proposing a fourth exception. That proposal is not adopted here.",
             f"- Input SHA-256: {record.input_sha256}.", f"- Reference SHA-256: {record.reference_sha256}.",
             f"- Original source PDF SHA-256: {reference['original_source']['source_pdf_sha256']}.",
             f"- {literal(record.precision)}", "", "## Assumptions", ""]
    rows += [f"- {literal(item)}" for item in record.assumptions]
    rows += ["", "## Review state and limits", ""] + [f"- {literal(item)}" for item in record.limitations]
    rows += ["", "## Source values to verify", ""] + [f"- {source_reference(source)}" for source in record.source_refs]
    return FeederAmpacityOutput(values=values, record=record, markdown="\n".join(rows) + "\n")
