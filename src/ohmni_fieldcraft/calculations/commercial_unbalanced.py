"""Fundamental RMS phasors; sourced code requirements remain separately supplied."""
from decimal import ROUND_HALF_EVEN, Decimal, localcontext

from ohmni_calc.commercial_phasors import (
    CONTINUOUS_FACTOR,
    add,
    magnitude,
    weighted_class_current,
    wye_currents,
)
from ohmni_fieldcraft.calculations.ampacity_math import adjusted_ampacity
from ohmni_fieldcraft.calculations.electrical_power import (
    PRECISION,
    display,
    upward_current_display,
)
from ohmni_fieldcraft.contracts.commercial_unbalanced import (
    CommercialUnbalancedInput,
    CommercialUnbalancedValues,
)
from ohmni_fieldcraft.contracts.electrical import calculation_context

D = Decimal


def calculate(request: CommercialUnbalancedInput) -> CommercialUnbalancedValues:
    reasons = []
    if request.phase_sequence is None:
        reasons.append('Phase sequence is not established; only ABC is supported')
    for name in ('topology_phase_sequence_and_voltages_confirmed', 'all_served_loads_and_demands_accounted_for_confirmed', 'source_loads_are_simultaneous_design_basis_confirmed'):
        if getattr(request, name) is not True:
            reasons.append(f'{name}: not confirmed')
    if request.other_unmodeled_or_special_loads_present is not False:
        reasons.append('Other special or unmodeled loads present or unknown')
    for load in request.loads:
        missing = [label for label, value in (('phase connection', load.connection),
                                               ('fundamental apparent VA', load.apparent_va),
                                               ('fundamental power factor', load.power_factor),
                                               ('reactive direction', load.reactive_direction),
                                               ('established demand source', load.demand_basis_source_ref)) if value is None]
        if missing:
            reasons.append(f'{load.label}: unknown ' + ', '.join(missing))
        if (load.connection is None or load.apparent_va is None or load.demand_basis_source_ref is None
                or load.power_factor is None or load.reactive_direction is None
                or load.category == 'unknown' or load.classification == 'unknown' or load.demand_already_established_confirmed is not True
                or load.not_continuous_factored_confirmed is not True
                or load.connection_and_power_factor_confirmed is not True
                or load.power_factor_is_fundamental_displacement_confirmed is not True):
            reasons.append(f'{load.label}: load, demand, classification, connection or fundamental PF is unconfirmed')
    result = CommercialUnbalancedValues(disposition='withheld_scope_or_source', reasons=reasons)
    if reasons:
        return result
    with localcontext(calculation_context()) as ctx:
        ctx.prec = PRECISION
        ctx.rounding = ROUND_HALF_EVEN
        raw = wye_currents(request.loads, request.line_to_line_voltage_v, request.line_to_neutral_voltage_v)
        currents = raw.phase
        neutral = raw.neutral
        neutral_by_class = raw.neutral_by_class
        neutral_ln_bound = raw.neutral_phase_bound
        phases = currents.keys()
        result.disposition = 'fundamental_study_only'
        result.line_current_a = {p: display(magnitude(add(currents[p]['continuous'], currents[p]['noncontinuous']))) for p in phases}
        neutral_fundamental = magnitude(neutral)
        result.neutral_fundamental_current_a = display(neutral_fundamental)
        result.neutral_unreduced_ln_load_bound_a = upward_current_display(max(neutral_ln_bound.values()))
        harmonics = request.phase_harmonic_allowance_a
        if (harmonics is None or set(harmonics) != set(phases) or request.phase_harmonic_allowance_and_scope_confirmed is not True
                or not request.phase_harmonic_allowance_source_ref or not request.phase_harmonic_allowance_source_ref.strip()):
            result.phase_floor_reasons.append('All phase harmonic allowances and their source must be independently confirmed before presenting conductor load floors.')
        else:
            result.phase_conservative_feeder_floor_a = {
                p: upward_current_display(weighted_class_current(
                    currents[p], raw.phase_magnitude_sums[p], D(harmonics[p])
                )) for p in phases
            }
        candidate = request.neutral_candidate
        if candidate is None:
            result.neutral_sizing_reasons.append('Neutral candidate and independent code minimum were not supplied.')
            return result
        for name in ('code_minimum_including_all_applicable_requirements_confirmed', 'harmonic_allowance_and_method_confirmed', 'neutral_count_and_corrections_confirmed', 'terminal_rating_and_other_minimums_confirmed'):
            if getattr(candidate, name) is not True:
                result.neutral_sizing_reasons.append(f'{name}: not confirmed')
        for name in ('source_ref', 'code_minimum_source_ref', 'harmonic_source_ref', 'ampacity_and_factors_source_ref'):
            if not getattr(candidate, name).strip():
                result.neutral_sizing_reasons.append(f'{name}: missing source')
        reduction = candidate.separately_confirmed_22061b2_reduction
        if reduction is not None and (reduction.established_neutral_load_and_eligible_portion_confirmed is not True
                                      or reduction.prohibited_portions_and_all_22061c_exclusions_verified is not True):
            result.neutral_sizing_reasons.append('Requested 220.61(B)(2) reduction has unconfirmed base, eligible portion or prohibited-load exclusions.')
        if result.neutral_sizing_reasons:
            return result
        # Conservative sufficient comparison: no reductions, no claim that phasor current alone is an NEC load.
        weighted_neutral_bound = weighted_class_current(
            neutral_by_class, raw.neutral_magnitude_sums, D(candidate.harmonic_allowance_a)
        )
        harmonic = CONTINUOUS_FACTOR * D(candidate.harmonic_allowance_a)
        if reduction is None:
            code_load = max(neutral_ln_bound.values()) + harmonic
        else:
            discount = D('0.30') * D(reduction.eligible_portion_above_200_a)
            baseline = D(reduction.article_22061a_established_load_a)
            if baseline < max(neutral_ln_bound.values()) + harmonic:
                result.neutral_sizing_reasons.append(
                    'The supplied unreduced neutral baseline is below the independently calculated conservative phase and harmonic bound. Their relationship is unresolved; neutral comparison withheld, not silently reconciled.')
                return result
            result.neutral_reduction_22061b2_a = display(discount)
            code_load = baseline - discount
        required = max(D(candidate.code_minimum_required_a), code_load, weighted_neutral_bound)
        adjusted = adjusted_ampacity(None, candidate.adjustment_base_ampacity_a, candidate.temperature_factor, candidate.conductor_count_factor)
        result.neutral_comparison_required_a = upward_current_display(required)
        result.neutral_base_below_requirement = D(candidate.base_ampacity_a) < required
        result.neutral_adjusted_ampacity_a = display(adjusted)
        result.neutral_adjusted_below_requirement = adjusted < required
        return result
