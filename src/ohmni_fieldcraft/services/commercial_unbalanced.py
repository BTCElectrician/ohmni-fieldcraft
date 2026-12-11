"""Readable source-traceable unbalanced and neutral study."""
import hashlib
import json
from importlib.resources import files

from ohmni_fieldcraft.calculations.commercial_unbalanced import calculate
from ohmni_fieldcraft.contracts.commercial_unbalanced import (
    CommercialUnbalancedInput,
    CommercialUnbalancedOutput,
)
from ohmni_fieldcraft.contracts.electrical import CalculationRecord
from ohmni_fieldcraft.documents.electrical import literal, source_reference


def commercial_unbalanced(request: CommercialUnbalancedInput) -> CommercialUnbalancedOutput:
    values = calculate(request)
    raw = files('ohmni_fieldcraft.resources').joinpath('references/commercial-unbalanced-2023-v1.json').read_bytes()
    ref = json.loads(raw)
    snapshot = request.model_dump(mode='json')
    digest = hashlib.sha256(json.dumps(snapshot, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    sources = [request.voltage_source_ref, *request.source_refs]
    for load in request.loads:
        sources.append(load.source_ref)
        if load.demand_basis_source_ref:
            sources.append(load.demand_basis_source_ref)
    if request.phase_harmonic_allowance_source_ref:
        sources.append(request.phase_harmonic_allowance_source_ref)
    if request.neutral_candidate:
        n = request.neutral_candidate
        sources.extend((n.source_ref, n.code_minimum_source_ref, n.harmonic_source_ref, n.ampacity_and_factors_source_ref))
        if n.separately_confirmed_22061b2_reduction:
            sources.append(n.separately_confirmed_22061b2_reduction.source_ref)
    record = CalculationRecord(method_id='UC01.unbalanced-wye-fundamental.v2', reference_version=ref['version'],
        reference_sha256=hashlib.sha256(raw).hexdigest(), input_sha256=digest, input_snapshot=snapshot,
        source_refs=sources, method_sources=ref['sources'],
        assumptions=['For a supported result only: confirmed ABC three-phase four-wire wye, with supplied LL and LN voltages and ideal 120-degree fundamental phase displacement.',
                     'Each supplied VA is the fundamental apparent power after independently established demand treatment; PF is fundamental displacement PF and its leading/lagging direction is explicit.',
                     'Phase-to-phase load currents flow equal and opposite in their two lines; only line-to-neutral fundamental currents flow in the neutral.',
                     'Conservative phase floor uses the sum of noncontinuous vector magnitude plus 125% of continuous vector magnitude and the source-confirmed phase harmonic allowance.'],
        limitations=['Study of simultaneous fundamental RMS inputs, not measured peak demand, approved code load calculation, protection or complete service/feeder design.',
                     'No diversity, demand factor, neutral reduction eligibility, harmonic spectrum, neutral shared-circuit effects, or adopted code minimum is inferred. The neutral minimum, eligible portion and harmonic bounds are separately sourced assertions.',
                     'Neutral comparison also bounds continuous and noncontinuous neutral fundamental vectors separately before adding the conservative harmonic allowance; this does not discard continuous-load treatment when phasors differ.',
                     'The 2023 NEC 220.61(A) source baseline, conservative unreduced phase/harmonic bound and physical neutral vector are separate. If the supplied baseline is below the conservative bound, their relationship is unresolved and the neutral comparison is withheld; valid differently based inputs may also be held. The bound is not substituted into the source calculation. Optional 220.61(B)(2) reduces only the independently confirmed eligible portion above 200 A by 30%. The specified three-wire circuit and nonlinear portions prohibited under 220.61(C), the source baseline and all other minima require separate confirmation; a harmonic allowance is not proof of exclusion. No reduction is inferred.',
                     'Harmonic allowances are conservative absolute RMS bounds supplied by the user, not calculated from fundamental power factor. If unknown, sizing comparisons are withheld.',
                     'Only ABC wye, supplied LL/LN values consistent within 2%, and explicitly modeled line-neutral and line-line single-phase load groups are supported. Unmodeled three-phase, nonlinear and special equipment requires independently established inputs or another method.',
                     'The selected 2023 code applicability, qualified technical review and real-user/device acceptance remain unverified; no source tables are shipped.'],
        precision='80-digit Decimal fundamental phasors; reporting to 12 decimal places. Phase floor and neutral required-current displays round upward; all comparisons use unrounded values. Source accuracy is separate.')
    def shown(value):
        if value is None:
            return 'not established'
        if isinstance(value, bool):
            return 'yes' if value else 'no'
        return value

    lines = ['# Commercial unbalanced wye and neutral study', '', '**Study only. Confirm source facts and review all unresolved installation requirements.**', '',
             f'- Scenario: {literal(request.scenario_id)}', f'- Outcome: {values.disposition}',
             f'- Supplied voltage: {request.line_to_line_voltage_v} V line-to-line, {request.line_to_neutral_voltage_v} V line-to-neutral; phase sequence: {request.phase_sequence or "not established"}.',
             '', '## Results', '']
    lines.extend(f'- Phase {p}: fundamental line current {i} A; conservative source-bounded feeder floor {values.phase_conservative_feeder_floor_a.get(p, "withheld")} A.' for p, i in values.line_current_a.items())
    lines += [f'- Fundamental neutral current: {values.neutral_fundamental_current_a or "withheld"} A.',
              f'- Unreduced largest line-to-neutral phase load bound (including conservative continuous-load treatment): {values.neutral_unreduced_ln_load_bound_a or "withheld"} A.',
              f'- Explicit source-confirmed 220.61(B)(2) reduction: {values.neutral_reduction_22061b2_a if values.neutral_reduction_22061b2_a is not None else "not applied"} A.',
              f'- Neutral candidate required ampacity: {shown(values.neutral_comparison_required_a)} A; supplied base below requirement: {shown(values.neutral_base_below_requirement)}; adjusted ampacity: {shown(values.neutral_adjusted_ampacity_a)} A; adjusted below: {shown(values.neutral_adjusted_below_requirement)}.']
    if request.neutral_candidate:
        candidate = request.neutral_candidate
        lines.append(f'- Supplied neutral harmonic allowance: {candidate.harmonic_allowance_a} A; the conservative screen applies continuous treatment to it.')
        if candidate.separately_confirmed_22061b2_reduction:
            reduction = candidate.separately_confirmed_22061b2_reduction
            lines.append(f'- Supplied unreduced neutral baseline: {reduction.article_22061a_established_load_a} A; proposed eligible portion above 200 A: {reduction.eligible_portion_above_200_a} A. These are supplied values, not established by this tool.')
    lines.extend(f'- {literal(x)}' for x in values.reasons + values.phase_floor_reasons + values.neutral_sizing_reasons)
    lines += ['', '## Supplied load inventory', '']
    for load in request.loads:
        demand_source = source_reference(load.demand_basis_source_ref) if load.demand_basis_source_ref else 'not established'
        lines.append(f'- {literal(load.label)} ({load.category}, {load.connection or "connection not established"}): demanded fundamental apparent power {shown(load.apparent_va)} VA, displacement PF {load.power_factor or "not established"}, direction {load.reactive_direction or "not established"}, {load.classification}; load source {source_reference(load.source_ref)}; demand basis {demand_source}.')
    lines += ['', '## Source and method', '', f'- Method {record.method_id}; input SHA-256 {digest}; reference SHA-256 {record.reference_sha256}.']
    lines.extend(f'- {literal(x)}' for x in record.assumptions + record.limitations)
    lines += ['', '## Supplied source notes', ''] + [f'- {source_reference(s)}' for s in sources]
    return CommercialUnbalancedOutput(values=values, record=record, markdown='\n'.join(lines) + '\n')
