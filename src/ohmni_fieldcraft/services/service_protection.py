"""Traceable, bounded direct service protection worksheet."""
import hashlib
import json
from importlib.resources import files

from ohmni_fieldcraft.calculations.service_protection import calculate
from ohmni_fieldcraft.contracts.electrical import CalculationRecord
from ohmni_fieldcraft.contracts.service_protection import (
    ServiceProtectionInput,
    ServiceProtectionOutput,
)
from ohmni_fieldcraft.documents.electrical import CODE_VALUES_USE, literal, source_reference


def service_protection(request: ServiceProtectionInput) -> ServiceProtectionOutput:
    values = calculate(request)
    raw = files("ohmni_fieldcraft.resources").joinpath("references/service-protection-2023-v2.json").read_bytes()
    reference = json.loads(raw)
    snapshot = request.model_dump(mode="json")
    encoded = json.dumps(snapshot, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    sources = [v for k, v in snapshot.items() if k.endswith("source_ref") and v]
    for phase in request.phase_conductors:
        sources += [phase.service_requirement_source_ref, phase.actual_conductor_source_ref]
    record = CalculationRecord(
        method_id="SP01.direct-service-protection.nec-2023.v2", reference_version=reference["version"],
        reference_sha256=hashlib.sha256(raw).hexdigest(), input_sha256=hashlib.sha256(encoded).hexdigest(),
        input_snapshot=snapshot, source_refs=sources, method_sources=list(dict.fromkeys(s["url"] for s in reference["sources"])),
        assumptions=["Each independently confirmed service-specific phase device minimum includes applicable load and service requirements; a feeder floor alone is insufficient.",
                     "Candidate is an actual independently sourced fixed-trip breaker or fuse rating, not equipment bus capacity, disconnect rating or a selected adjustable setting.",
                     "Direct conductor upper uses the minimum actual applicable terminal/base and adjusted ampacity across all supplied ungrounded phases. Equipment protection maximum is separately established.",
                     "Fault comparisons use a separately sourced and confirmed complete applicable maximum fault study at the relevant line terminals, and fully rated device and equipment ratings at actual voltage/configuration. A transformer-only estimate does not establish that study."],
        limitations=["Only direct ordinary numerical comparisons; no automatic selection or complete protection/installation approval. Qualified technical and real-user acceptance remain pending.",
                     "Single-phase inputs require two ungrounded conductors L1/L2; a two-wire service with one ungrounded conductor is outside this method.",
                     "No load calculation, neutral protection, ampacity lookup, next-size/100%-assembly exception, adjustable-trip setting, multiple disconnect, parallel, motor/fire-pump/emergency/special load, series-rating or current-limiting credit is implemented.",
                     "Interrupting rating and equipment SCCR are separate. Missing/unconfirmed fault data withholds those comparisons; a thermal-envelope match does not establish fault performance. Scalar SCCR comparison does not prove coordination, clearing time, fault-path or complete110.10 performance.",
                     "Equipment ampere protective limit must come from actual applicable equipment rules/listing/instructions; bus/disconnect ampere rating alone does not establish the protective device.",
                     "GFPE/GFCI/AFCI, coordination, arc flash, utility capacity, grounding/bonding, conductor location, accessibility and manufacturer requirements require separate assessment; external confirmation is not verification by this calculator.",
                     reference["gap_and_resolution_limits"], CODE_VALUES_USE,
                     "Edition/adoption confirmation is recorded but never inferred; unknown adoption keeps a2023 study context only."],
        precision="Exact Decimal comparisons of supplied finite decimal strings; max/min only, with no intermediate arithmetic or display rounding.",
    )
    rows = ["# 2023 direct service protection study", "", "This compares a supplied device with independently established service conductor and equipment limits. It does not select or approve protection.", "", "## Outcome", ""]
    def shown(value):
        if value is None:
            return "not established"
        if isinstance(value, bool):
            return "yes" if value else "no"
        return value

    def amps(value):
        return "not established" if value is None else f"{value} A"

    rows += [f"- Supplied candidate: {request.candidate_rating_a} A {request.candidate_kind.replace('_', ' ')}.",
             f"- Independently established device minimum: {amps(values.required_device_minimum_a)}.",
             f"- Direct conductor protection upper bound: {amps(values.direct_conductor_upper_a)}.",
             f"- Supplied equipment maximum protective rating: {amps(values.equipment_maximum_ocpd_a)}.",
             f"- Candidate fits the direct current envelope: {shown(values.candidate_within_direct_current_envelope)}.",
             f"- Device interrupting rating meets available fault: {shown(values.interrupting_rating_not_below_available_fault)}.",
             f"- Equipment short-circuit rating meets available fault: {shown(values.equipment_sccr_not_below_available_fault)}.",
             "- This is a study of supplied values; no device or installation is approved."]
    if values.interrupting_rating_not_below_available_fault is not None:
        rows.append(f"- Device interrupting comparison uses {amps(request.interrupting_rating_a)} versus "
                    f"{amps(request.available_fault_current_a)} available.")
    if values.equipment_sccr_not_below_available_fault is not None:
        rows.append(f"- Equipment short-circuit comparison uses {amps(request.equipment_sccr_a)} versus "
                    f"{amps(request.available_fault_current_a)} available.")
    rows += [f"- {literal(r)}" for r in values.reasons + values.fault_comparison_reasons]
    rows += ["", "## Comparison method", "", "- Lower bound: maximum of independently established service-specific phase device minima.",
             "- Direct conductor upper: minimum of every actual phase's applicable base/terminal and adjusted ampacity.",
             "- Current envelope: lower <= supplied candidate <= min(direct conductor upper, independently established equipment protective limit).",
             "- Where independently confirmed: actual-voltage interrupting rating and equipment SCCR each >= available fault current at their confirmed line terminals.",
             "", "## Complete supplied inputs", ""]
    rows += [f"- {literal(k)}: {literal(json.dumps(v, ensure_ascii=False, sort_keys=True))}" for k, v in snapshot.items()]
    rows += ["", "## Source, method and review limits", "", f"- {literal(record.method_id)}; {literal(record.reference_version)}.",
             f"- Input SHA-256: {record.input_sha256}; reference SHA-256: {record.reference_sha256}.", f"- {literal(record.precision)}"]
    rows += [f"- {literal(v)}" for v in record.assumptions + record.limitations]
    rows += [f"- Method source: {source_reference(url)}" for url in record.method_sources]
    rows += ["", "## Supplied evidence", ""] + [f"- {source_reference(s)}" for s in sources]
    return ServiceProtectionOutput(values=values, record=record, markdown="\n".join(rows) + "\n")
