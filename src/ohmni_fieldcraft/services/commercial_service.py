"""Scoped ordinary commercial service load and supplied current-capacity comparisons."""
import hashlib
import json
from importlib.resources import files

from ohmni_fieldcraft.calculations.commercial_service import calculate
from ohmni_fieldcraft.contracts.commercial_service import (
    CommercialServiceInput,
    CommercialServiceOutput,
)
from ohmni_fieldcraft.contracts.electrical import CalculationRecord
from ohmni_fieldcraft.documents.electrical import CODE_VALUES_USE, literal, source_reference


def commercial_service(request: CommercialServiceInput) -> CommercialServiceOutput:
    values = calculate(request)
    raw = files("ohmni_fieldcraft.resources").joinpath("references/commercial-service-2023-v1.json").read_bytes()
    reference = json.loads(raw)
    snapshot = request.model_dump(mode="json")
    encoded = json.dumps(snapshot, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    sources = [request.whole_service_inventory_source_ref, request.service_minimum_source_ref, request.service_conductor_ampacity_source_ref,
               request.service_adjustment_source_ref, request.disconnect_rating_source_ref, request.bus_rating_source_ref,
               *[item.source_ref for item in request.whole_service_inventory]]
    load = request.established_office_loads
    sources += [source for source in (load.balanced_voltage_and_component_balance_source_ref,
                load.voltage_and_same_single_phase_ac_scope_source_ref) if source]
    sources += [load.actual_driver_luminaire_current_and_classification_source_ref, load.receptacle_maximum_load_and_classification_source_ref,
                *[item.source_ref for item in load.served_load_inventory],
                *[source for item in load.other_ordinary_loads for source in (item.current_and_classification_source_ref, item.demand_treatment_source_ref)],
                load.minimum_lighting.floor_area_source_ref, load.minimum_lighting.unit_load_source_ref, load.minimum_lighting.demand_source_ref,
                load.feeder.load_source_ref, load.feeder.article220_calculation_source_ref]
    receptacles = load.office_receptacles
    sources += [source for source in (receptacles.connected_load_source_ref, receptacles.breakpoint_source_ref,
                receptacles.first_factor_source_ref, receptacles.remainder_factor_source_ref, receptacles.noncontinuous_classification_source_ref,
                receptacles.per_yoke_value_source_ref, receptacles.office_floor_area_source_ref, receptacles.office_floor_unit_source_ref) if source]
    record = CalculationRecord(
        method_id="CS02.balanced-three-phase-service.nec-2023.v4" if request.established_office_loads.system == "balanced_three_phase" else "CS01.commercial-office-service-capacity.nec-2023.v4", reference_version=reference["version"],
        reference_sha256=hashlib.sha256(raw).hexdigest(), input_sha256=hashlib.sha256(encoded).hexdigest(),
        input_snapshot=snapshot, source_refs=sources, method_sources=["https://link.nfpa.org/free-access/publications/70/2023", "https://www.se.com/us/en/faqs/FA101694/"],
        assumptions=["The complete established single-phase or explicitly balanced line-to-line three-phase ordinary office load inventory is independently confirmed to cover the WHOLE service. A feeder's scope alone never establishes that.",
                     "Existing raw load/minimum/inventory/classification gates are reused. The separately retained feeder conductor's pass/fail is never evaluated or used as a service-capacity limit.",
                     "Selected non-dwelling all-others230.79(D) category has more than two circuits, one service/disconnect and a privately sourced confirmed minimum. Other categories are not inferred.",
                     "Shared ordinary current and adjustment kernels provide separate pre-correction and post-adjustment load requirements. The supplied service minimum is conservatively required at both service conductor bases.",
                     "The same continuous-load floor/minimum is applied conservatively to supplied disconnect and bus ampere ratings; this is a sufficient current-rating comparison, not protective-device sizing or a claim that230.79 alone prescribes that extra floor."],
        limitations=["Ordinary whole-service load/current-rating study only; not complete service design, utility deliverable capacity, code compliance or installation/protection/grounding approval. Qualified technical review and real-user/device acceptance pending.",
                     "Only the supported single-phase or independently confirmed balanced three-phase office inventory is covered. Missing/unknown/special served loads, partial service, multiple disconnects/services, busways, parallel conductors, grounded-conductor sizing, category uncertainty or exceptional reliance withhold ALL service arithmetic.",
                     "Service conductor, disconnect and bus ratings are independent supplied source assertions with their own voltage/application evidence. A feeder conductor can fail while the service candidate succeeds, or vice versa; no feeder bottleneck is imposed.",
                     "230.42(A)(1)/(2)/(B) and230.79 all-others minimum are studied; every other service/protection/grounding/listing/utility provision remains separate. No additive spare-load capacity is inferred from a rating-minus-load difference.",
                     "The inspected local copy has a source gap:PDF117 displays printed70-131/Article240 where the service sequence would continue;PDF118 resumes230.95. Full original230.90 protection text was not verified; no protection method or proposal-as-law is inferred from that gap.",
                     "Private source values, selected minimum and equipment/termination/adjustment applicability are not independently verified by this code. Governing adoption/amendments remain a separate assertion; unknown adoption permits only a2023 study.",
                     CODE_VALUES_USE],
        precision="80-digit Decimal with explicit HALF_EVEN intermediate rounding. Shared raw load gates/current, ordinary-load and ampacity-adjustment kernels are reused. Unrounded thresholds/capacities determine comparisons; reports round HALF_UP to12 places. Source accuracy is separate.",
    )
    rows = ["# 2023 commercial office service load and capacity study", "", f"Scenario: {literal(request.scenario_id)}.", "",
            "**Whole-service numerical study only. Utility deliverable capacity, protection, grounding and installation approval remain undetermined.**", "",
            "## Outcome", "", f"- Disposition: {literal(values.disposition)}.", f"- Whole-service load basis established: {values.load_basis_established}.",
            "- The separate feeder conductor does not have to pass and does not limit this service comparison."]
    if values.maximum_load_a is not None:
        rows += [f"- Maximum established load per studied ungrounded line: {values.maximum_load_a} A ({values.maximum_load_kva} whole-system kVA) at {request.established_office_loads.voltage_v} V, {values.system}/{request.established_office_loads.voltage_basis}.",
                 f"- Ordinary continuous-load floor: {values.ordinary_continuous_load_floor_a} A; privately supplied service minimum: {values.supplied_service_minimum_a} A.",
                 f"- Service conductor pre-correction threshold: {values.service_pre_correction_threshold_a} A; base below threshold: {values.service_base_below_threshold}.",
                 f"- Service conductor adjusted ampacity: {values.service_adjusted_ampacity_a} A; post-adjustment threshold: {values.service_post_adjustment_threshold_a} A; below threshold: {values.service_adjusted_below_threshold}.",
                 f"- Conservative equipment threshold: {values.conservative_equipment_threshold_a} A; disconnect below: {values.disconnect_below_threshold}; bus below: {values.bus_below_threshold}.",
                 f"- Limiting SUPPLIED disconnect/bus rating: {values.limiting_supplied_equipment_rating_a} A ({values.limiting_supplied_equipment_rating_kva} kVA); this is not verified utility capacity or an addable-load allowance.",
                 f"- All supplied rating comparisons numerically adequate under these gates: {values.supplied_ratings_numerically_adequate}."]
    if values.system == "balanced_three_phase" and values.load_basis_established:
        rows += [f"- Same RAW canonical load operands as feeder: C {values.raw_continuous_load_a} A; N {values.raw_noncontinuous_load_a} A. Upward12-place confirmation displays are not substituted into service thresholds."]
    if values.system == "balanced_three_phase" and values.maximum_load_a is not None:
        rows += [f"- Whole-system kVA uses existing canonical sqrt(3) × V_LL {request.established_office_loads.voltage_v} × I_line /1000; displayed line currents are not converted as single-phase or multiplied by3 again."]
    rows += [f"- {literal(reason)}" for reason in values.reasons]
    rows += ["", "## Complete supplied inputs", ""]
    rows += [f"- {literal(key)}: {literal(json.dumps(value, ensure_ascii=False, sort_keys=True))}" for key, value in snapshot.items()]
    continuous_operand = values.raw_continuous_load_a or values.continuous_load_a
    noncontinuous_operand = values.raw_noncontinuous_load_a or values.noncontinuous_load_a
    if values.maximum_load_a is not None:
        rows += ["", "## Evaluated canonical arithmetic", "",
                 f"- Shared maximum-load sum: C {continuous_operand} + N {noncontinuous_operand} = {values.maximum_load_a} A.",
                 f"- Shared ordinary continuous-load rule: N {noncontinuous_operand} +1.25×C {continuous_operand} = {values.ordinary_continuous_load_floor_a} A (when C is zero, the maximum-load requirement remains).",
                 f"- Service pre threshold: max(ordinary floor {values.ordinary_continuous_load_floor_a}, supplied minimum {values.supplied_service_minimum_a}) = {values.service_pre_correction_threshold_a} A.",
                 f"- Service post threshold: max(maximum load {values.maximum_load_a}, supplied minimum {values.supplied_service_minimum_a}) = {values.service_post_adjustment_threshold_a} A.",
                 f"- Shared service adjustment: {request.service_adjustment_base_ampacity_a} × {request.service_temperature_factor} × {request.service_conductor_count_factor} = {values.service_adjusted_ampacity_a} A.",
                 f"- Conservative equipment-rating comparison threshold: {values.conservative_equipment_threshold_a} A; supplied disconnect {request.supplied_disconnect_rating_a} A and bus {request.supplied_bus_rating_a} A.",
                 "- Canonical E01 system-specific current-to-kVA conversion uses the supplied voltage basis; no PF, balance, maximum spare-load or utility capacity is inferred."]
    rows += ["", "## Source identity, scope and precision", "", f"- {literal(record.method_id)}; {literal(record.reference_version)}.",
             "- Original2023 service sources:230.42(A)(1)/(2)/(B), printed70-110/PDF113;230.79(A)–(D)/230.80, printed70-113/PDF116. Source values are privately supplied, not bundled.",
             f"- Original source SHA-256: {reference['source_pdf_sha256']}.", f"- Input SHA-256: {record.input_sha256}.",
             f"- Reference SHA-256: {record.reference_sha256}.", f"- {literal(record.precision)}"]
    rows += [f"- {literal(item)}" for item in record.assumptions + record.limitations]
    rows += ["", "## Supplied source notes", ""] + [f"- {source_reference(source)}" for source in sources]
    return CommercialServiceOutput(values=values, record=record, markdown="\n".join(rows) + "\n")
