"""Pure incremental studies. Demand, connected load, conductor and fault checks stay distinct."""
from decimal import ROUND_HALF_EVEN, Decimal, localcontext

from ohmni_fieldcraft.calculations.electrical_power import PRECISION, display
from ohmni_fieldcraft.contracts.commercial_addition import CommercialAdditionInput
from ohmni_fieldcraft.contracts.electrical import calculation_context

D = Decimal


def calculate(request: CommercialAdditionInput) -> dict:
    with localcontext(calculation_context()) as ctx:
        ctx.prec = PRECISION
        ctx.rounding = ROUND_HALF_EVEN
        alternatives = []
        for alternative in request.alternatives:
            boundaries = []
            for boundary in alternative.boundaries:
                reasons = []
                factor = D(3).sqrt() * D(boundary.voltage_ll_v)
                delta = None
                group_delta_a = None
                group_before_a = None
                motor_values = None
                if boundary.delta_method == 'ordinary_motor_group':
                    group = boundary.motor_group
                    if (group is not None and group.ordinary_43024_same_voltage_balanced_group_confirmed is True
                            and group.complete_group_currents_and_4306_or_430122d_basis_confirmed is True
                            and group.bypass_factory_combination_special_duty_or_demand_exception_present is False):
                        before = [D(value) for value in group.existing_rating_current_a]
                        after = before + [D(value) for value in group.added_rating_current_a]
                        old = sum(before, D(0)) + D('.25') * max(before, default=D(0))
                        new = sum(after, D(0)) + D('.25') * max(after)
                        group_before_a = old
                        group_delta_a = new - old
                        delta = group_delta_a * factor
                        motor_values = {'before_required_a': display(old), 'after_required_a': display(new),
                                        'delta_required_a': display(new - old),
                                        'before_largest_motor_a': display(max(before, default=D(0))),
                                        'after_largest_motor_a': display(max(after))}
                    else:
                        reasons.append('Complete ordinary motor group, same-voltage balance, 430.6 motor or 430.122(D) drive-input current basis and exclusion of bypass, factory combination equipment, special duty or demand exceptions are not confirmed.')
                elif boundary.supplied_demand_delta_va is not None:
                    delta = D(boundary.supplied_demand_delta_va)
                    if boundary.demand_delta_applicability_confirmed is not True or not boundary.demand_delta_source_ref:
                        reasons.append('Supplied demand delta applicability/source is unconfirmed; arithmetic is sensitivity only.')
                else:
                    reasons.append('Demand delta is unknown; connected VA, motor output current and MCA are not substituted.')
                if group_before_a is not None and boundary.baseline_demand_va is not None and D(boundary.baseline_demand_va) < group_before_a * factor:
                    reasons.append('Baseline demand is below the included existing motor-group requirement; supplied confirmations contradict the numbers.')
                if request.source_conflicts:
                    reasons.append('Recorded source conflicts are unscoped; demand and capacity verdicts are withheld. Arithmetic remains conditional until the conflicts are resolved.')
                demand_supported = (delta is not None and not reasons
                                    and boundary.baseline_demand_includes_existing_group_and_other_loads_unchanged_confirmed is True
                                    and boundary.baseline_demand_va is not None)
                if (boundary.delta_method == 'supplied' and delta is not None
                        and boundary.supplied_delta_balanced_three_phase_at_boundary_confirmed is not True):
                    reasons.append('Balanced equivalent current withheld: the supplied addition is not confirmed balanced three-phase at this boundary.')
                if boundary.baseline_demand_includes_existing_group_and_other_loads_unchanged_confirmed is not True:
                    reasons.append('Baseline demand accounting and unchanged other-load treatment are unconfirmed.')
                revised = D(boundary.baseline_demand_va) + delta if boundary.baseline_demand_va is not None and delta is not None else None
                connected = None
                if (alternative.added_connected_va is not None and boundary.baseline_connected_va is not None
                        and alternative.connected_basis_applicable_at_all_boundaries_confirmed is True):
                    connected = D(boundary.baseline_connected_va) + D(alternative.added_connected_va)
                capacity_known = (demand_supported and boundary.capacity_limit_va is not None
                                  and boundary.capacity_source_ref is not None
                                  and boundary.capacity_is_independently_established_permissible_demand_confirmed is True)
                phase_results = []
                for phase in boundary.phase_capacity:
                    addition = group_delta_a if phase.delta_basis == 'motor_group_delta' else (D(phase.added_required_a) if phase.added_required_a is not None else None)
                    consistent = not (phase.delta_basis == 'motor_group_delta' and group_before_a is not None and D(phase.baseline_required_a) < group_before_a)
                    known = phase.same_conductor_voltage_and_all_required_treatment_confirmed is True and addition is not None and consistent
                    if not consistent:
                        reasons.append(f'Phase {phase.phase} baseline requirement is below its included existing motor group; phase comparison withheld.')
                    required = D(phase.baseline_required_a) + addition if known else None
                    upper = min(D(phase.candidate_base_ampacity_a), D(phase.candidate_adjusted_ampacity_a))
                    phase_results.append({'phase': phase.phase, 'required_after_a': display(required) if known else None,
                                          'candidate_limited_ampacity_a': display(upper),
                                          'candidate_meets_required_current': upper >= required if known else None})
                boundaries.append({'label': boundary.label, 'connected_after_va': display(connected) if connected is not None else None,
                                   'demand_delta_va': display(delta) if delta is not None else None,
                                   'demand_after_or_sensitivity_va': display(revised) if revised is not None else None,
                                   'demand_disposition': 'established_incremental_study' if demand_supported else 'unresolved_or_sensitivity_only',
                                   'balanced_addition_equivalent_line_current_a': (
                                       display(group_delta_a) if group_delta_a is not None else
                                       display(delta / factor) if delta is not None and boundary.supplied_delta_balanced_three_phase_at_boundary_confirmed is True else None),
                                   'motor_group': motor_values, 'phase_capacity': phase_results,
                                   'exceeds_established_demand_capacity': revised > D(boundary.capacity_limit_va) if capacity_known else None,
                                   'capacity_margin_va': display(D(boundary.capacity_limit_va) - revised) if capacity_known and revised <= D(boundary.capacity_limit_va) else None,
                                   'reasons': reasons})
            alternatives.append({'label': alternative.label, 'boundaries': boundaries})
        branch = request.branch
        thermal = protection = fault_interrupting = fault_sccr = None
        if branch:
            if branch.equipment_requirements_and_candidate_basis_confirmed is True:
                if branch.minimum_circuit_ampacity_a is not None and branch.candidate_adjusted_and_terminal_limited_ampacity_a is not None:
                    thermal = D(branch.candidate_adjusted_and_terminal_limited_ampacity_a) >= D(branch.minimum_circuit_ampacity_a)
                if branch.maximum_overcurrent_protection_a is not None and branch.candidate_ocpd_a is not None:
                    protection = D(branch.candidate_ocpd_a) <= D(branch.maximum_overcurrent_protection_a)
            if (branch.same_location_voltage_and_rating_applicability_confirmed is True
                    and branch.available_fault_a is not None
                    and branch.available_fault_source_ref
                    and branch.available_fault_at_relevant_terminals_confirmed is True
                    and branch.available_fault_complete_maximum_study_confirmed is True):
                if (branch.candidate_interrupting_a is not None and branch.candidate_interrupting_source_ref
                        and branch.candidate_interrupting_at_actual_voltage_confirmed is True):
                    fault_interrupting = D(branch.candidate_interrupting_a) >= D(branch.available_fault_a)
                if (branch.equipment_sccr_a is not None and branch.equipment_sccr_source_ref
                        and branch.equipment_sccr_at_actual_configuration_confirmed is True):
                    fault_sccr = D(branch.equipment_sccr_a) >= D(branch.available_fault_a)
        return {'alternatives': alternatives, 'source_conflicts': request.source_conflicts,
                'separate_comparisons_conditional_on_recorded_conflicts': bool(request.source_conflicts),
                'direct_neutral_connected_load_delta_va': '0' if request.addition_is_three_wire_no_neutral_confirmed is True and request.connection_source_ref else None,
                'existing_neutral_adequacy_verified': False,
                'branch_candidate_meets_supplied_mca': thermal,
                'branch_candidate_at_or_below_supplied_mocp': protection,
                'interrupting_rating_meets_supplied_fault': fault_interrupting,
                'sccr_meets_supplied_fault': fault_sccr,
                'automatic_source_resolution': False, 'installation_approved': False}
