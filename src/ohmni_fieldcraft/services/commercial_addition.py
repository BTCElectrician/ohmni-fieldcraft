"""Traceable comparison sheet for explicit load-addition alternatives."""
import hashlib
import json
from importlib.resources import files

from ohmni_fieldcraft.calculations.commercial_addition import calculate
from ohmni_fieldcraft.contracts.commercial_addition import (
    CommercialAdditionInput,
    CommercialAdditionOutput,
)
from ohmni_fieldcraft.contracts.electrical import CalculationRecord
from ohmni_fieldcraft.documents.electrical import literal, source_reference


def commercial_addition(request: CommercialAdditionInput) -> CommercialAdditionOutput:
    values = calculate(request)
    snapshot = request.model_dump(mode='json')
    digest = hashlib.sha256(json.dumps(snapshot, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    limitations = [
        'Alternatives remain separate; no source conflict is resolved automatically. Any recorded unscoped conflict withholds demand and capacity verdicts, while arithmetic remains conditional. Separately sourced phase, branch, neutral and fault results depend on their own affirmative scope confirmations and are not overall approval.',
        'Connected VA, established demand VA, motor FLC, drive input current, MCA and MOCP are different quantities. No conversion between their application bases is inferred.',
        'Ordinary motor groups require complete independently established 430.6 motor currents or 430.122(D) rated drive INPUT currents at one balanced three-phase voltage, simultaneous ordinary-duty loads, no bypass, factory combination equipment or special duty. Existing baseline must already contain the old group treatment; only its change is added.',
        'For packaged equipment, bypass or unsupported duties use an independently established demand delta and source. Drive input conductor requirements, motor-output current and package MCA are not interchangeable demand inputs.',
        'Equivalent line current describes a confirmed balanced three-phase addition only, not an unbalanced baseline phase current or conductor sizing requirement. A supplied delta needs separate balance confirmation at each boundary. Transformer losses and different-voltage handoffs need independent establishment.',
        'Capacity limit is an independently established permissible demand ceiling, never a breaker/bus amperage relabeled as demand capacity. This tool does not derive baseline demand, conductor ampacity, protection settings or service capacity.',
        'MCA comparison uses supplied corrected and terminal-limited candidate ampacity; MOCP comparison checks an upper bound only. Neither selects a device or proves its minimum rating, type, starting behavior, listing or coordination.',
        'A three-wire addition adds no direct neutral-connected load. Existing neutral sizing, harmonic effects and phase mapping remain unverified.',
        'Fault comparisons require a separately sourced and independently confirmed complete applicable maximum fault study at relevant line terminals; an idealized transformer-only estimate is not sufficient. Device interrupting rating at actual voltage and equipment SCCR at actual configuration each require their own source and confirmation. They are independent of thermal/MOCP checks and of each other; an old general fault-ratings source alone is not enough. No fault contribution, series rating, grounding/bonding, installation or engineering-use approval. Qualified technical review and actual electrician acceptance pending.',
        'One supplied available-fault value and the shared location/voltage/applicability confirmation must be valid at every relevant terminal. If device and equipment fault values differ, use separate supported studies; no shared value is inferred.',
        'Source descriptions and confirmations are supplied assertions, not independently verified by the calculator. A complete-study confirmation must not be inferred from an idealized transformer-only estimate.',
    ]
    raw_reference = files('ohmni_fieldcraft.resources').joinpath('references/commercial-addition-v1.json').read_bytes()
    reference = json.loads(raw_reference)
    sources = []
    for alternative in request.alternatives:
        sources.append(alternative.source_ref)
        for boundary in alternative.boundaries:
            sources.append(boundary.source_ref)
            sources.extend(ref for ref in (boundary.demand_delta_source_ref, boundary.capacity_source_ref) if ref)
            if boundary.motor_group:
                sources.append(boundary.motor_group.source_ref)
            sources.extend(phase.source_ref for phase in boundary.phase_capacity)
    if request.connection_source_ref:
        sources.append(request.connection_source_ref)
    if request.branch:
        sources.append(request.branch.source_ref)
        sources.extend(ref for ref in (request.branch.available_fault_source_ref, request.branch.fault_ratings_source_ref,
                                       request.branch.candidate_interrupting_source_ref, request.branch.equipment_sccr_source_ref) if ref)
    sources = list(dict.fromkeys(sources))
    record = CalculationRecord(method_id='commercial-addition.incremental.v4',
        reference_version=reference['version'], reference_sha256=hashlib.sha256(raw_reference).hexdigest(),
        input_snapshot=snapshot, input_sha256=digest,
        source_refs=sources,
        method_sources=['https://link.nfpa.org/free-access/publications/70/2023'],
        assumptions=['Only independently confirmed applicable baseline and delta treatment supports revised demand.'],
        limitations=limitations,
        precision='80-digit Decimal HALF_EVEN; raw motor-group ampere delta is preserved directly; comparisons use unrounded values; display 12 places HALF_UP.')
    rows = ['# Commercial load-addition comparison', '',
            'Separate source alternatives show what changes and what still needs resolution. This is a review study, not approval.', '',
            f'Scenario: {literal(request.scenario_id)}.', '']
    if request.source_conflicts:
        rows += ['**Source conflicts remain open. Demand and capacity verdicts are withheld; any arithmetic is conditional. Separate phase, branch, neutral and fault checks rely on their own supplied source and scope confirmations, not overall approval.**', '']
    def shown(value, unit=''):
        return 'not established' if value is None else f'{value}{unit}'

    def outcome(value):
        return 'not established' if value is None else ('yes' if value else 'no')

    for source, alternative in zip(request.alternatives, values['alternatives'], strict=True):
        rows += [f"## {literal(alternative['label'])}", '',
                 f"Added connected load: {shown(source.added_connected_va, ' VA')}. Source: {literal(source.source_ref)}.", '']
        for original, boundary in zip(source.boundaries, alternative['boundaries'], strict=True):
            supported = boundary['demand_disposition'] == 'established_incremental_study'
            rows += [f"### {literal(boundary['label'])}", '',
                     'Demand change is supported by the supplied confirmations.' if supported else 'Demand remains unresolved; any number below is conditional sensitivity only.', '',
                     '| Quantity | Before | Change | After |', '| --- | ---: | ---: | ---: |',
                     f"| Connected load | {shown(original.baseline_connected_va, ' VA')} | {shown(source.added_connected_va, ' VA')} | {shown(boundary['connected_after_va'], ' VA')} |",
                     f"| Demand / sensitivity | {shown(original.baseline_demand_va, ' VA')} | {shown(boundary['demand_delta_va'], ' VA')} | {shown(boundary['demand_after_or_sensitivity_va'], ' VA')} |", '',
                     f"- Exceeds independently established demand capacity: {outcome(boundary['exceeds_established_demand_capacity'])}.",
                     f"- Balanced addition equivalent line current only: {shown(boundary['balanced_addition_equivalent_line_current_a'], ' A')}; this is not the existing service phase current."]
            if boundary['motor_group']:
                group = boundary['motor_group']
                rows += [f"- Complete motor/drive group requirement: {group['before_required_a']} A before → {group['after_required_a']} A after; increase {group['delta_required_a']} A. The largest current changes from {group['before_largest_motor_a']} A to {group['after_largest_motor_a']} A."]
            for phase in boundary['phase_capacity']:
                rows += [f"- Phase {phase['phase']}: revised required current {shown(phase['required_after_a'], ' A')}; candidate limited ampacity {phase['candidate_limited_ampacity_a']} A; meets required current: {outcome(phase['candidate_meets_required_current'])}."]
            rows += [f"- {literal(reason)}" for reason in boundary['reasons']]
    rows += ['', '## Branch, neutral and fault checks', '',
             f"- Candidate corrected/terminal-limited conductor ampacity meets supplied MCA: {outcome(values['branch_candidate_meets_supplied_mca'])}.",
             f"- Candidate protective device is at or below supplied MOCP upper bound: {outcome(values['branch_candidate_at_or_below_supplied_mocp'])}; device suitability is a separate question.",
             f"- Device interrupting rating meets supplied available fault: {outcome(values['interrupting_rating_meets_supplied_fault'])}.",
             f"- Equipment short-circuit rating meets supplied available fault: {outcome(values['sccr_meets_supplied_fault'])}.",
             f"- Direct neutral-connected load change: {shown(values['direct_neutral_connected_load_delta_va'], ' VA')}. Existing neutral adequacy remains unverified."]
    if (request.branch and request.branch.available_fault_a is not None
            and (not request.branch.available_fault_source_ref
                 or request.branch.available_fault_at_relevant_terminals_confirmed is not True
                 or request.branch.available_fault_complete_maximum_study_confirmed is not True)):
        rows.append('- Available fault source, relevant terminal or complete maximum-study confirmation is missing; fault comparisons are withheld.')
    if request.branch and request.branch.candidate_interrupting_a is not None and values['interrupting_rating_meets_supplied_fault'] is None:
        rows.append('- Device interrupting comparison is withheld: confirm the fault basis, actual-voltage rating and its source.')
    if request.branch and request.branch.equipment_sccr_a is not None and values['sccr_meets_supplied_fault'] is None:
        rows.append('- Equipment SCCR comparison is withheld: confirm the fault basis, actual configuration and its source.')
    if request.source_conflicts:
        rows += ['', '## Source conflicts remain open', ''] + [f'- {literal(conflict)}' for conflict in request.source_conflicts]
    rows += ['', '## Supplied source notes', ''] + [f'- {source_reference(source)}' for source in sources]
    rows += ['', '## Complete supplied inputs and sources', '', '```json', json.dumps(snapshot, indent=2, ensure_ascii=False), '```', '', '## Method and limits', '',
             '- Motor-group arithmetic: sum of all motor FLC plus one 25% allowance on the largest, recalculated before and after; delta is the difference. No blanket 125% addition factor.',
             '- Basis: Schneider Electric 0100DB2301, Load Planning, motor feeder discussion of 430.24; see knowledge/calculations/commercial-addition.md. Original 2023 provisions 220.50, 430.24–26 and 430.122 were visually inspected; no code text or tables are distributed.',
             f'- Method: {record.method_id}; input SHA-256: {digest}.', f'- {record.precision}']
    rows += [f'- {text}' for text in limitations]
    return CommercialAdditionOutput(values=values, record=record, markdown='\n'.join(rows) + '\n')
