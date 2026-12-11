"""Canonical office components and an executable, source-preserving feeder consumer boundary."""
import hashlib
import json
from importlib.resources import files

from ohmni_fieldcraft.calculations.commercial_feeder import calculate
from ohmni_fieldcraft.contracts.commercial_feeder import (
    CommercialFeederInput,
    CommercialFeederOutput,
)
from ohmni_fieldcraft.contracts.electrical import CalculationRecord
from ohmni_fieldcraft.contracts.feeder_ampacity import CanonicalRawLoadHandoff
from ohmni_fieldcraft.documents.electrical import CODE_VALUES_USE, literal, source_reference
from ohmni_fieldcraft.services.feeder_ampacity import feeder_ampacity
from ohmni_fieldcraft.services.lighting_load import lighting_load
from ohmni_fieldcraft.services.receptacle_demand import receptacle_demand


def commercial_feeder(request: CommercialFeederInput) -> CommercialFeederOutput:
    parent_snapshot = request.model_dump(mode="json")
    parent_encoded = json.dumps(parent_snapshot, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    parent_sha = hashlib.sha256(parent_encoded).hexdigest()
    minimum = lighting_load(request.minimum_lighting)
    receptacles = receptacle_demand(request.office_receptacles)
    values = calculate(request)
    feeder = None
    if not values.reasons and values.exact_confirmed_split_matches is True:
        leaf = request.feeder
        if request.system == "balanced_three_phase":
            handoff = CanonicalRawLoadHandoff(line_to_line_voltage_v=request.voltage_v, raw_continuous_a=values.raw_continuous_a, raw_noncontinuous_a=values.raw_noncontinuous_a,
                        source_method_id="CF02.balanced-three-phase-current.v1", parent_input_sha256=parent_sha,
                        source_ref=request.balanced_voltage_and_component_balance_source_ref,
                        parent_source_and_balanced_load_basis_confirmed=request.calculated_balanced_split_display_and_parent_basis_confirmed)
            leaf = request.feeder.model_copy(update={"canonical_unrounded_load_handoff": handoff})
        feeder = feeder_ampacity(leaf)
        values.feeder_called = True
        if feeder.values.ordinary_path_supported_by_inputs:
            values.disposition = "ordinary_feeder_consumer_exercised"
        else:
            values.reasons += ["Feeder consumer held: " + item for item in feeder.values.reasons]
    raw = files("ohmni_fieldcraft.resources").joinpath("references/commercial-feeder-2023-v1.json").read_bytes()
    reference = json.loads(raw)
    snapshot = request.model_dump(mode="json")
    encoded = json.dumps(snapshot, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    sources = [request.balanced_voltage_and_component_balance_source_ref or request.voltage_and_same_single_phase_ac_scope_source_ref, request.actual_driver_luminaire_current_and_classification_source_ref,
               request.receptacle_maximum_load_and_classification_source_ref, *[item.source_ref for item in request.served_load_inventory]]
    for load in request.other_ordinary_loads:
        sources += [load.current_and_classification_source_ref, load.demand_treatment_source_ref]
    if request.system == "balanced_three_phase":
        sources.append("Schneider FA101694: balanced whole-system S=sqrt(3)*V_LL*I_line; inverse at same source; no branch/neutral inference")
    record = CalculationRecord(
        method_id="CF02.balanced-three-phase-current.v1" if request.system == "balanced_three_phase" else "CF01.commercial-office-feeder-handoff.nec-2023.v1", reference_version=reference["version"],
        reference_sha256=hashlib.sha256(raw).hexdigest(), input_sha256=hashlib.sha256(encoded).hexdigest(),
        input_snapshot=snapshot, source_refs=sources,
        method_sources=["https://link.nfpa.org/free-access/publications/70/2023", "https://www.se.com/us/en/faqs/FA101694/"],
        assumptions=["One source-confirmed single-phase or explicitly balanced three-phase AC ordinary ungrounded feeder; actual complete luminaire/driver current is separately sourced and independently classified.",
                     "Strict sufficient-load gate: actual unfactored lighting VA must cover the already-continuous-factored source minimum before and after supplied demand. No division, reversal or relabeling of that minimum occurs.",
                     "The office receptacle component has its own independently confirmed noncontinuous maximum-load applicability. Its canonical demand and office floor occur once.",
                     "Every served-load category is accounted for; source-special equipment is not served by this studied feeder. Other ordinary equipment requires separately sourced, classified Article220 current and demand history.",
                     "Existing raw canonical component/current kernels calculate totals; single-phase requires exact match; balanced mode requires explicit parent/balance confirmation and both upward12-place display matches before the consumer uses RAW C/N from a replayable canonical handoff. Only this established match permits the existing feeder consumer to run."],
        limitations=["Ordinary feeder component-to-consumer study only, not a commercial service calculation, complete conductor selection, code compliance or installation approval. Qualified technical review and real-user/device acceptance remain pending.",
                     "Below-minimum actual lighting, missing/unknown inventory, inconsistent area/voltage/scope, unknown or already-factored treatment and special served loads withhold the feeder handoff. Minimum-governing lighting requires independently established requirements; no automatic reconstruction of post-adjustment load is performed.",
                     "HVAC, motors, space/water heating, commercial kitchen, EV and sign/show-window/track categories must be explicitly confirmed not served by this narrow feeder. Their presence in the building is not treated as absence; a different feeder scope/method is required when served.",
                     "Other ordinary currents are supplied Article220 assertions, not nameplate/code derivation by this tool. No demand factor is applied to them here and no prior continuous factor may be present.",
                     "Legacy single-phase uses exact12-place confirmation. Explicit balanced mode preserves80-digit raw currents in a source/parent-confirmed replayable child handoff; user-confirmed C/N displays round UP to12 places and are not decision operands. A stale display or unknown parent/balance confirmation holds the consumer.",
                     "Single-phase retains its original same-voltage scope. Balanced three-phase requires independently confirmed whole-system VA or line-current basis, explicit line-to-line voltage and separate balance of every classification component. Unconfirmed phase allocation, L-N substitution, unbalanced/neutral/special analysis is held; no balance is inferred from totals or socket counts.",
                     "Neutral/grounding, protection, terminals, listing, service-specific minima/capacity, source authorization, governing adoption and final equipment choices remain separate. Scalar sums are not exact mixed-power-factor phasor aggregation.",
                     CODE_VALUES_USE],
        precision="80-digit Decimal with HALF_EVEN intermediate rounding. Existing canonical raw lighting/receptacle and electrical-power kernels are reused; decisions compare unrounded values and exact supplied currents. Ordinary quantities display HALF_UP to12 places; balanced C/N confirmation displays round UP to12 places and full raw strings remain80-digit canonical operands. Precision is not source/measurement accuracy.",
    )
    rows = ["# 2023 commercial office feeder handoff", "", "**Feeder study only. Service sizing, installation and engineering approval remain undetermined.**", "", "## Outcome", "",
            f"- Existing feeder consumer called: {values.feeder_called}.", f"- Disposition: {literal(values.disposition)}.",
            f"- Actual unfactored lighting: {values.actual_unfactored_lighting_va or 'withheld'} VA; strict already-factored minimum gate: {values.minimum_lighting_gate_va or 'withheld'} VA; meets gate: {values.actual_lighting_meets_strict_minimum_gate}.",
            f"- Calculated continuous current for confirmation: {values.calculated_continuous_a or 'withheld'} A; noncontinuous: {values.calculated_noncontinuous_a or 'withheld'} A.",
            f"- Exact separately confirmed feeder split matches: {values.exact_confirmed_split_matches}.",
            f"- Actual lighting source basis: {request.actual_lighting_basis}; current {request.actual_lighting_current_a or 'not supplied'} A; whole-system VA {request.actual_lighting_total_va or 'not supplied'}; system {request.system}; voltage {request.voltage_v} V ({request.voltage_basis}).",
            f"- Canonical raw conversion gives actual whole-component {values.actual_unfactored_lighting_va or 'withheld'} VA; no PF assumption.",
            f"- Current confirmation policy: {values.current_confirmation_policy}; raw C {values.raw_continuous_a or 'legacy exact input'}, raw N {values.raw_noncontinuous_a or 'legacy exact input'} A."]
    if request.system == "balanced_three_phase":
        rows += ["- All lighting/receptacle VA inputs/results represent WHOLE-SYSTEM office totals; each classified component is independently confirmed balanced.",
                 f"- Canonical balanced conversion: I_line = whole-system VA / (sqrt(3) × V_LL {request.voltage_v}); no extra factor of3 or L-N substitution.",
                 "- Upward12-place C/N displays are confirmation candidates only. The full raw child handoff/source/parent SHA is required for exact replay; matching displays alone does not establish confirmation."]
    rows += [f"- {literal(reason)}" for reason in values.reasons]
    rows += ["", "## Handoff inputs and inventory", ""]
    for key, value in snapshot.items():
        if key not in {"minimum_lighting", "office_receptacles", "feeder"}:
            rows.append(f"- {literal(key)}: {literal(json.dumps(value, ensure_ascii=False, sort_keys=True))}")
    rows += [f"- Confirmed feeder request (not overwritten): {literal(json.dumps(snapshot['feeder'], ensure_ascii=False, sort_keys=True))}",
             "- Actual ratings and classifications, not the minimum-lighting output, supply the continuous/noncontinuous split. No minimum divide or repeat demand/continuous multiplier occurs.",
             "", "## Method, source identity and limits", "", f"- {literal(record.method_id)}; {literal(record.reference_version)}.",
             "- Original2023 locators:220.11(B),220.14(D),220.42(A),220.43,220.47/Table220.47 at70-93–95/PDF96–98;215.1/215.2 at70-90/PDF93.",
             f"- Input SHA-256: {record.input_sha256}.", f"- Reference SHA-256: {record.reference_sha256}.",
             f"- Original source SHA-256: {reference['source_pdf_sha256']}.", f"- {literal(record.precision)}"]
    rows += [f"- {literal(item)}" for item in record.assumptions + record.limitations]
    rows += ["", "## Supplied source notes", ""] + [f"- {source_reference(source)}" for source in sources]
    rows += ["", "## Canonical minimum-lighting component", "", minimum.markdown,
             "", "## Canonical office-receptacle component", "", receptacles.markdown]
    if feeder:
        rows += ["", "## Actual canonical feeder consumer result", "", feeder.markdown]
    return CommercialFeederOutput(values=values, minimum_lighting_output=minimum, office_receptacles_output=receptacles,
                                  feeder_output=feeder, record=record, markdown="\n".join(rows) + "\n")
