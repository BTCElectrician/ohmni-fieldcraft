"""Source-preserving thermal-current envelope; not a breaker selector or complete protection design."""
import hashlib
import json
from importlib.resources import files

from ohmni_fieldcraft.calculations.feeder_ampacity import load_currents
from ohmni_fieldcraft.calculations.feeder_protection import calculate
from ohmni_fieldcraft.contracts.electrical import CalculationRecord
from ohmni_fieldcraft.contracts.feeder_protection import (
    FeederProtectionInput,
    FeederProtectionOutput,
)
from ohmni_fieldcraft.documents.electrical import CODE_VALUES_USE, literal, source_reference


def feeder_protection(request: FeederProtectionInput) -> FeederProtectionOutput:
    values = calculate(request)
    raw_c, raw_n, _, raw_used = load_currents(request.feeder_basis)
    raw = files("ohmni_fieldcraft.resources").joinpath("references/feeder-protection-2023-v1.json").read_bytes()
    reference = json.loads(raw)
    snapshot = request.model_dump(mode="json")
    encoded = json.dumps(snapshot, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    sources = [value for key, value in snapshot.items() if key.endswith("source_ref")]
    sources += [request.feeder_basis.load_source_ref, request.feeder_basis.article220_calculation_source_ref, request.feeder_basis.ampacity_source_ref]
    if request.feeder_basis.adjustment_factors_source_ref:
        sources.append(request.feeder_basis.adjustment_factors_source_ref)
    if request.feeder_basis.canonical_unrounded_load_handoff:
        sources.append(request.feeder_basis.canonical_unrounded_load_handoff.source_ref)
    record = CalculationRecord(
        method_id="P01.ordinary-feeder-direct-protection.nec-2023.v1", reference_version=reference["version"],
        reference_sha256=hashlib.sha256(raw).hexdigest(), input_sha256=hashlib.sha256(encoded).hexdigest(), input_snapshot=snapshot,
        source_refs=sources, method_sources=["https://link.nfpa.org/free-access/publications/70/2023"],
        assumptions=["Ordinary source-confirmed ungrounded AC feeder with copper8AWG-or-larger conductors; established Article220 C/N loads are not already continuous-factored.",
                     "Selected fixed-trip inverse-time breaker rating and its240.6(A) standard-rating applicability are privately supplied and independently confirmed, not looked up or selected by this tool.",
                     "Shared215.3 ordinary load minimum and direct240.4 conductor upper are compared without intermediate display rounding. No100%-assembly or next-standard-size exception is used.",
                     "Direct conductor upper is the lower of supplied applicable base/terminal ampacity and corrected/adjusted ampacity. Actual device voltage/poles/listing and fault/interrupting applicability are external confirmations."],
        limitations=["Thermal-current rating envelope study only, not complete overcurrent/shortcircuit/interrupting design, automatic device selection, code-compliance verdict or installation approval. Qualified review and actual field/device acceptance pending.",
                     "240.4(B) next-size treatment is excluded, including its conditions/adjustable-trip interaction. A failed strict comparison does not prove no compliant exceptional method exists or establish a general code violation.",
                     "Small/non-copper conductors, service/grounded protection, taps/transformer-secondary/cord/fixture cases, parallel or special feeder loads, power-loss hazards, emergency/specific applications and adjustable/nonstandard devices are unsupported or held when unknown.",
                     "Original service230.90 is not implemented: local source sequence has a gap. Publisher PI4200 in the2025-cycle meeting agenda is development corroboration, not proof proposed exception/labeling changes were adopted or a complete replacement source.",
                     "No standard-rating table/list is embedded. Source rating, applicable conductor ampacity, terminal/thermal/load scope and independent fault/listing/voltage assessment remain supplied assertions; this code does not verify them.",
                     "Grounding/bonding, neutral conductors, coordination, faults, GFCI/GFPE/AFCI, protective-device poles/location, manufacturer instructions and governing adoption remain separate. Unknown adoption preserves2023 study context only.",
                     CODE_VALUES_USE],
        precision="80-digit Decimal with explicit HALF_EVEN intermediate rounding. Shared ordinary-load and adjusted-ampacity kernels are reused; unrounded thresholds decide comparisons. Reports round HALF_UP to12 places; source accuracy and complete protection performance are separate.",
    )
    rows = ["# 2023 ordinary feeder direct-protection study", "", "**Thermal-current envelope only; no breaker selection, next-size rule or complete protection/installation approval.**", "", "## Outcome", ""]
    if values.ordinary_load_minimum_device_rating_a is None:
        rows.append("- All rating-envelope comparisons withheld for unsupported/unknown scope or source.")
    else:
        rows += [f"- Ordinary minimum device rating from established load: {values.ordinary_load_minimum_device_rating_a} A.",
                 f"- Direct conductor-protection upper: {values.direct_conductor_protection_upper_a} A; supplied base {values.conductor_base_ampacity_a} A and adjusted {values.conductor_adjusted_ampacity_a} A.",
                 f"- Selected supplied candidate: {request.candidate_rating_a} A; below load minimum: {values.candidate_below_load_minimum}; above direct upper: {values.candidate_above_direct_conductor_upper}.",
                 f"- Candidate within this strict no-next-size thermal envelope: {values.candidate_within_strict_envelope}."]
    rows += [f"- {literal(reason)}" for reason in values.reasons]
    rows += ["", "## Complete supplied inputs", ""] + [f"- {literal(key)}: {literal(json.dumps(value, ensure_ascii=False, sort_keys=True))}" for key, value in snapshot.items()]
    if raw_used:
        rows.append(f"- Canonical raw parent handoff preserved: C {raw_c} A; N {raw_n} A. Upward12-place supplied confirmation fields are not comparison operands.")
    if values.ordinary_load_minimum_device_rating_a is not None:
        rows += ["", "## Evaluated arithmetic", "",
                 f"- Shared ordinary load rule: N {raw_n} +1.25×C {raw_c} → {values.ordinary_load_minimum_device_rating_a} A (C=0 retains the noncontinuous maximum).",
                 f"- Direct upper: min({values.conductor_base_ampacity_a}, {values.conductor_adjusted_ampacity_a}) = {values.direct_conductor_protection_upper_a} A.",
                 f"- Unrounded comparison: {values.ordinary_load_minimum_device_rating_a} <= supplied {request.candidate_rating_a} <= {values.direct_conductor_protection_upper_a} → {values.candidate_within_strict_envelope}.",
                 "- No next-standard-size, setting adjustment, rating search or protection exception was applied."]
    rows += ["", "## Method, source identity and precision", "", f"- {literal(record.method_id)}; {literal(record.reference_version)}.",
             "- Original2023:215.3 at70-90/PDF93;240.4(A)–(H)/240.6(A)–(D) at70-122–124/PDF125–127. Source tables/text are not reproduced.",
             f"- Original source SHA-256: {reference['source_pdf_sha256']}.", f"- Input SHA-256: {record.input_sha256}.",
             f"- Reference SHA-256: {record.reference_sha256}.", f"- {literal(record.precision)}"]
    rows += [f"- {literal(item)}" for item in record.assumptions + record.limitations]
    rows += ["", "## Supplied source notes", ""] + [f"- {source_reference(source)}" for source in sources]
    return FeederProtectionOutput(values=values, record=record, markdown="\n".join(rows) + "\n")
