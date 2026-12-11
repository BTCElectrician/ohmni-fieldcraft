"""Hand-derived group expectations and independent partial-answer boundaries."""
from copy import deepcopy
from decimal import Decimal, localcontext

import pytest

from ohmni_fieldcraft.services.tools import TOOLS, run


def example():
    return deepcopy(TOOLS['commercial-addition'].example)


def boundary(request):
    return request['alternatives'][0]['boundaries'][0]


def values(request):
    result = run('commercial-addition', request)
    assert result.status == 'completed'
    return result.data['values']


def test_new_largest_motor_and_capacity_fail_hand_derivation():
    # Before20+10+5=35; after20+10+30+7.5=67.5; delta32.5A.
    result = values(example())['alternatives'][0]['boundaries'][0]
    assert result['motor_group']['before_required_a'] == '35'
    assert result['motor_group']['after_required_a'] == '67.5'
    assert result['motor_group']['delta_required_a'] == '32.5'
    assert abs(Decimal(result['demand_delta_va']) - Decimal('22516.6604983954')) < Decimal('.000000001')
    assert result['exceeds_established_demand_capacity'] is True


def test_nonlargest_and_initial_group():
    request = example()
    group = boundary(request)['motor_group']
    group['added_rating_current_a'] = ['10']
    result = values(request)['alternatives'][0]['boundaries'][0]
    assert result['motor_group']['delta_required_a'] == '10'
    group['existing_rating_current_a'] = []
    assert values(request)['alternatives'][0]['boundaries'][0]['motor_group']['delta_required_a'] == '12.5'


def test_two_equal_new_largest_motors_only_one_extra_allowance():
    request = example()
    group = boundary(request)['motor_group']
    group['added_rating_current_a'] = ['30', '30']
    result = values(request)['alternatives'][0]['boundaries'][0]['motor_group']
    # Before 20+10+5=35; after 20+10+30+30+7.5=97.5.
    assert result['before_required_a'] == '35'
    assert result['after_required_a'] == '97.5'
    assert result['delta_required_a'] == '62.5'
    group['existing_rating_current_a'].reverse()
    group['added_rating_current_a'].reverse()
    assert values(request)['alternatives'][0]['boundaries'][0]['motor_group'] == result


@pytest.mark.parametrize('flag', ['ordinary_43024_same_voltage_balanced_group_confirmed', 'complete_group_currents_and_4306_or_430122d_basis_confirmed'])
@pytest.mark.parametrize('state', [False, None])
def test_unsupported_group_does_not_erase_connected_result(flag, state):
    request = example()
    boundary(request)['motor_group'][flag] = state
    result = values(request)['alternatives'][0]['boundaries'][0]
    assert result['connected_after_va'] == '62000'
    assert result['demand_delta_va'] is None


@pytest.mark.parametrize('state', [True, None])
def test_bypass_package_special_or_unknown_group_holds(state):
    request = example()
    boundary(request)['motor_group']['bypass_factory_combination_special_duty_or_demand_exception_present'] = state
    assert values(request)['alternatives'][0]['boundaries'][0]['demand_delta_va'] is None


def test_unconfirmed_baseline_has_sensitivity_but_no_capacity_verdict():
    request = example()
    boundary(request)['baseline_demand_includes_existing_group_and_other_loads_unchanged_confirmed'] = None
    result = values(request)['alternatives'][0]['boundaries'][0]
    assert result['demand_after_or_sensitivity_va'] is not None
    assert result['demand_disposition'] == 'unresolved_or_sensitivity_only'
    assert result['exceeds_established_demand_capacity'] is None


def test_supplied_vfd_delta_and_source_conflicts_preserved():
    request = example()
    item = boundary(request)
    item.pop('motor_group')
    item.update(delta_method='supplied', supplied_demand_delta_va='4000', demand_delta_source_ref='Authored selected package demand requirement', demand_delta_applicability_confirmed=True)
    request['source_conflicts'] = ['Schedule and manufacturer values disagree; resolution pending']
    request['alternatives'].append(deepcopy(request['alternatives'][0]))
    request['alternatives'][1]['label'] = 'Alternative baseline'
    request['alternatives'][1]['boundaries'][0]['baseline_demand_va'] = '61000'
    result = values(request)
    assert result['source_conflicts'] == request['source_conflicts']
    assert [a['boundaries'][0]['demand_after_or_sensitivity_va'] for a in result['alternatives']] == ['64000', '65000']
    assert all(a['boundaries'][0]['demand_disposition'] == 'unresolved_or_sensitivity_only' for a in result['alternatives'])
    assert all(a['boundaries'][0]['exceeds_established_demand_capacity'] is None for a in result['alternatives'])
    assert result['automatic_source_resolution'] is False
    item['demand_delta_applicability_confirmed'] = None
    assert values(request)['alternatives'][0]['boundaries'][0]['demand_disposition'] == 'unresolved_or_sensitivity_only'


def test_unscoped_baseline_conflict_holds_capacity_but_keeps_independent_checks():
    request = example()
    item = boundary(request)
    item['capacity_limit_va'] = '85000'
    request['source_conflicts'] = ['Authored baseline conflict: 60000 versus 90000 VA, neither selected']
    request['branch'] = {'source_ref': 'Authored independent equipment and candidate',
                         'maximum_overcurrent_protection_a': '15', 'candidate_ocpd_a': '15',
                         'equipment_requirements_and_candidate_basis_confirmed': True}
    result = values(request)
    b = result['alternatives'][0]['boundaries'][0]
    assert b['demand_after_or_sensitivity_va'] == '82516.660498395405'
    assert b['demand_disposition'] == 'unresolved_or_sensitivity_only'
    assert b['exceeds_established_demand_capacity'] is None
    assert b['capacity_margin_va'] is None
    assert b['connected_after_va'] == '62000'
    assert result['branch_candidate_at_or_below_supplied_mocp'] is True
    assert result['direct_neutral_connected_load_delta_va'] == '0'
    assert result['separate_comparisons_conditional_on_recorded_conflicts'] is True
    output = run('commercial-addition', request)
    assert output.data['markdown'].index('Source conflicts remain open.') < output.data['markdown'].index('| Quantity |')
    assert 'Demand remains unresolved' in output.data['markdown']
    request['source_conflicts'] = []
    clear = values(request)
    assert clear['alternatives'][0]['boundaries'][0]['exceeds_established_demand_capacity'] is False
    assert clear['separate_comparisons_conditional_on_recorded_conflicts'] is False


def test_even_unrelated_unscoped_conflict_conservatively_holds_demand():
    request = example()
    request['source_conflicts'] = ['Authored fault-rating dispute, not a selected demand basis']
    result = values(request)['alternatives'][0]['boundaries'][0]
    assert result['demand_after_or_sensitivity_va'] is not None
    assert result['demand_disposition'] == 'unresolved_or_sensitivity_only'
    assert result['exceeds_established_demand_capacity'] is None


def test_supplied_delta_does_not_imply_balanced_current():
    request = example()
    item = boundary(request)
    item.pop('motor_group')
    item.update(delta_method='supplied', supplied_demand_delta_va='4000',
                demand_delta_source_ref='Authored single-phase equipment',
                demand_delta_applicability_confirmed=True)
    result = values(request)['alternatives'][0]['boundaries'][0]
    assert result['demand_after_or_sensitivity_va'] == '64000'
    assert result['demand_disposition'] == 'established_incremental_study'
    assert result['balanced_addition_equivalent_line_current_a'] is None
    item['supplied_delta_balanced_three_phase_at_boundary_confirmed'] = False
    assert values(request)['alternatives'][0]['boundaries'][0]['balanced_addition_equivalent_line_current_a'] is None
    item['supplied_delta_balanced_three_phase_at_boundary_confirmed'] = True
    current = values(request)['alternatives'][0]['boundaries'][0]['balanced_addition_equivalent_line_current_a']
    # 4000 VA / (sqrt(3) * 400 V), independently calculated.
    assert abs(Decimal(current) - Decimal('5.773502691896')) < Decimal('.000000000001')


def test_independent_phase_candidates_not_average_of_unbalanced_total():
    request = example()
    item = boundary(request)
    item['phase_capacity'] = [{'phase': phase, 'baseline_required_a': base,
                              'delta_basis': 'motor_group_delta', 'candidate_base_ampacity_a': '100',
                              'candidate_adjusted_ampacity_a': '90', 'source_ref': 'Authored independent phase requirement and candidate',
                              'same_conductor_voltage_and_all_required_treatment_confirmed': True}
                             for phase, base in [('A', '50'), ('B', '60'), ('C', '40')]]
    phases = values(request)['alternatives'][0]['boundaries'][0]['phase_capacity']
    assert [p['required_after_a'] for p in phases] == ['82.5', '92.5', '72.5']
    assert [p['candidate_meets_required_current'] for p in phases] == [True, False, True]
    item['phase_capacity'][0]['same_conductor_voltage_and_all_required_treatment_confirmed'] = None
    assert values(request)['alternatives'][0]['boundaries'][0]['phase_capacity'][0]['required_after_a'] is None


def test_thermal_protection_and_fault_are_independent():
    request = example()
    request['branch'] = {'source_ref': 'Authored package and candidate requirements', 'minimum_circuit_ampacity_a': '11',
                         'maximum_overcurrent_protection_a': '15', 'candidate_adjusted_and_terminal_limited_ampacity_a': '11',
                         'candidate_ocpd_a': '15', 'equipment_requirements_and_candidate_basis_confirmed': True}
    result = values(request)
    assert result['branch_candidate_meets_supplied_mca'] is True
    assert result['branch_candidate_at_or_below_supplied_mocp'] is True
    assert result['interrupting_rating_meets_supplied_fault'] is None
    request['branch'].update(available_fault_a='20000', candidate_interrupting_a='18000', equipment_sccr_a='22000',
                             fault_ratings_source_ref='Authored independently established same-terminal ratings',
                             candidate_interrupting_source_ref='Authored actual device rating',
                             candidate_interrupting_at_actual_voltage_confirmed=True,
                             equipment_sccr_source_ref='Authored actual equipment SCCR',
                             equipment_sccr_at_actual_configuration_confirmed=True,
                             available_fault_source_ref='Authored independent available fault study',
                             available_fault_at_relevant_terminals_confirmed=True,
                             available_fault_complete_maximum_study_confirmed=True,
                             same_location_voltage_and_rating_applicability_confirmed=True)
    result = values(request)
    assert result['interrupting_rating_meets_supplied_fault'] is False
    assert result['sccr_meets_supplied_fault'] is True
    assert result['direct_neutral_connected_load_delta_va'] == '0'
    assert result['existing_neutral_adequacy_verified'] is False


@pytest.mark.parametrize('missing', ['available_fault_source_ref', 'available_fault_at_relevant_terminals_confirmed', 'available_fault_complete_maximum_study_confirmed'])
def test_rating_source_alone_cannot_establish_available_fault(missing):
    request = example()
    request['branch'] = {
        'source_ref': 'Authored equipment and conductor rating',
        'minimum_circuit_ampacity_a': '11', 'candidate_adjusted_and_terminal_limited_ampacity_a': '12',
        'equipment_requirements_and_candidate_basis_confirmed': True,
        'available_fault_a': '5000', 'candidate_interrupting_a': '10000', 'equipment_sccr_a': '10000',
        'fault_ratings_source_ref': 'Authored device and equipment ratings only',
        'candidate_interrupting_source_ref': 'Authored device rating',
        'candidate_interrupting_at_actual_voltage_confirmed': True,
        'equipment_sccr_source_ref': 'Authored equipment SCCR',
        'equipment_sccr_at_actual_configuration_confirmed': True,
        'same_location_voltage_and_rating_applicability_confirmed': True,
        'available_fault_source_ref': 'Authored independent available fault study',
        'available_fault_at_relevant_terminals_confirmed': True,
                         'available_fault_complete_maximum_study_confirmed': True,
    }
    assert values(request)['interrupting_rating_meets_supplied_fault'] is True
    request['branch'][missing] = None
    result = values(request)
    assert result['interrupting_rating_meets_supplied_fault'] is None
    assert result['sccr_meets_supplied_fault'] is None
    assert result['branch_candidate_meets_supplied_mca'] is True


@pytest.mark.parametrize(('missing', 'held', 'still_known'), [
    ('candidate_interrupting_source_ref', 'interrupting_rating_meets_supplied_fault', 'sccr_meets_supplied_fault'),
    ('candidate_interrupting_at_actual_voltage_confirmed', 'interrupting_rating_meets_supplied_fault', 'sccr_meets_supplied_fault'),
    ('equipment_sccr_source_ref', 'sccr_meets_supplied_fault', 'interrupting_rating_meets_supplied_fault'),
    ('equipment_sccr_at_actual_configuration_confirmed', 'sccr_meets_supplied_fault', 'interrupting_rating_meets_supplied_fault'),
])
def test_each_fault_rating_needs_its_own_evidence(missing, held, still_known):
    request = example()
    request['branch'] = {'source_ref': 'Authored branch', 'available_fault_a': '5000',
                         'available_fault_source_ref': 'Authored fault study',
                         'available_fault_at_relevant_terminals_confirmed': True,
                         'available_fault_complete_maximum_study_confirmed': True,
                         'same_location_voltage_and_rating_applicability_confirmed': True,
                         'candidate_interrupting_a': '10000', 'candidate_interrupting_source_ref': 'Authored device',
                         'candidate_interrupting_at_actual_voltage_confirmed': True,
                         'equipment_sccr_a': '10000', 'equipment_sccr_source_ref': 'Authored equipment',
                         'equipment_sccr_at_actual_configuration_confirmed': True}
    assert values(request)[held] is True
    request['branch'][missing] = None
    result = values(request)
    assert result[held] is None
    assert result[still_known] is True


@pytest.mark.parametrize('state', [None, False])
def test_transformer_only_fault_estimate_cannot_create_addition_fault_pass(state):
    request = example()
    request['branch'] = {'source_ref': 'Authored branch', 'minimum_circuit_ampacity_a': '10',
                         'candidate_adjusted_and_terminal_limited_ampacity_a': '10',
                         'maximum_overcurrent_protection_a': '15', 'candidate_ocpd_a': '15',
                         'equipment_requirements_and_candidate_basis_confirmed': True,
                         'available_fault_a': '5000',
                         'available_fault_source_ref': 'Authored ideal transformer-only estimate',
                         'available_fault_at_relevant_terminals_confirmed': True,
                         'available_fault_complete_maximum_study_confirmed': state,
                         'same_location_voltage_and_rating_applicability_confirmed': True,
                         'candidate_interrupting_a': '10000', 'candidate_interrupting_source_ref': 'Authored device',
                         'candidate_interrupting_at_actual_voltage_confirmed': True}
    result = values(request)
    assert result['branch_candidate_meets_supplied_mca'] is True
    assert result['branch_candidate_at_or_below_supplied_mocp'] is True
    assert result['interrupting_rating_meets_supplied_fault'] is None


def test_capacity_verdict_uses_unrounded_demand_even_when_displays_match():
    request = example()
    item = boundary(request)
    item['motor_group']['added_rating_current_a'] = ['0.1']
    item['capacity_limit_va'] = '60069.282032302755'
    result = values(request)['alternatives'][0]['boundaries'][0]
    # 60000 + 0.1 * 400 * sqrt(3) is slightly above the supplied limit,
    # even though the two values display identically to twelve places.
    assert result['demand_after_or_sensitivity_va'] == item['capacity_limit_va']
    assert result['exceeds_established_demand_capacity'] is True
    item['capacity_limit_va'] = '60069.282032302756'
    assert values(request)['alternatives'][0]['boundaries'][0]['exceeds_established_demand_capacity'] is False


def test_fault_comparisons_use_unrounded_available_value():
    request = example()
    request['branch'] = {'source_ref': 'Authored branch', 'available_fault_a': '10000',
                         'available_fault_source_ref': 'Authored complete fault study',
                         'available_fault_at_relevant_terminals_confirmed': True,
                         'available_fault_complete_maximum_study_confirmed': True,
                         'same_location_voltage_and_rating_applicability_confirmed': True,
                         'candidate_interrupting_a': '10000', 'candidate_interrupting_source_ref': 'Authored device',
                         'candidate_interrupting_at_actual_voltage_confirmed': True,
                         'equipment_sccr_a': '10000', 'equipment_sccr_source_ref': 'Authored equipment',
                         'equipment_sccr_at_actual_configuration_confirmed': True}
    result = values(request)
    assert result['interrupting_rating_meets_supplied_fault'] is True
    assert result['sccr_meets_supplied_fault'] is True
    request['branch']['available_fault_a'] = '10000.000000000001'
    result = values(request)
    assert result['interrupting_rating_meets_supplied_fault'] is False
    assert result['sccr_meets_supplied_fault'] is False


@pytest.mark.parametrize('state', [False, None])
def test_shared_fault_scope_is_required_without_erasing_thermal(state):
    request = example()
    request['branch'] = {'source_ref': 'Authored branch', 'minimum_circuit_ampacity_a': '10',
                         'candidate_adjusted_and_terminal_limited_ampacity_a': '10',
                         'equipment_requirements_and_candidate_basis_confirmed': True,
                         'available_fault_a': '5000', 'available_fault_source_ref': 'Authored fault study',
                         'available_fault_at_relevant_terminals_confirmed': True,
                         'available_fault_complete_maximum_study_confirmed': True,
                         'same_location_voltage_and_rating_applicability_confirmed': state,
                         'candidate_interrupting_a': '10000', 'candidate_interrupting_source_ref': 'Authored device',
                         'candidate_interrupting_at_actual_voltage_confirmed': True,
                         'equipment_sccr_a': '10000', 'equipment_sccr_source_ref': 'Authored equipment',
                         'equipment_sccr_at_actual_configuration_confirmed': True}
    result = values(request)
    assert result['interrupting_rating_meets_supplied_fault'] is None
    assert result['sccr_meets_supplied_fault'] is None
    assert result['branch_candidate_meets_supplied_mca'] is True


@pytest.mark.parametrize(('field', 'held', 'still_known'), [
    ('candidate_interrupting_at_actual_voltage_confirmed', 'interrupting_rating_meets_supplied_fault', 'sccr_meets_supplied_fault'),
    ('equipment_sccr_at_actual_configuration_confirmed', 'sccr_meets_supplied_fault', 'interrupting_rating_meets_supplied_fault'),
])
def test_false_fault_rating_applicability_holds_only_that_rating(field, held, still_known):
    request = example()
    request['branch'] = {'source_ref': 'Authored branch', 'available_fault_a': '5000',
                         'available_fault_source_ref': 'Authored fault study',
                         'available_fault_at_relevant_terminals_confirmed': True,
                         'available_fault_complete_maximum_study_confirmed': True,
                         'same_location_voltage_and_rating_applicability_confirmed': True,
                         'candidate_interrupting_a': '10000', 'candidate_interrupting_source_ref': 'Authored device',
                         'candidate_interrupting_at_actual_voltage_confirmed': True,
                         'equipment_sccr_a': '10000', 'equipment_sccr_source_ref': 'Authored equipment',
                         'equipment_sccr_at_actual_configuration_confirmed': True}
    request['branch'][field] = False
    result = values(request)
    assert result[held] is None
    assert result[still_known] is True


def test_structured_source_index_contains_all_distinct_evidence():
    request = example()
    item = boundary(request)
    item.update(source_ref='Authored boundary', capacity_source_ref='Authored demand ceiling')
    item['motor_group']['source_ref'] = 'Authored complete motor currents'
    item['phase_capacity'] = [{'phase': 'A', 'baseline_required_a': '50', 'added_required_a': '10',
                               'candidate_base_ampacity_a': '100', 'candidate_adjusted_ampacity_a': '90',
                               'source_ref': 'Authored phase requirement'}]
    request['connection_source_ref'] = 'Authored connection'
    request['branch'] = {'source_ref': 'Authored branch equipment',
                         'available_fault_source_ref': 'Authored available fault',
                         'fault_ratings_source_ref': 'Authored general fault ratings',
                         'candidate_interrupting_source_ref': 'Authored interrupting rating',
                         'equipment_sccr_source_ref': 'Authored equipment SCCR'}
    alternate = deepcopy(request['alternatives'][0])
    alternate['label'] = 'Authored supplied-delta alternative'
    other = alternate['boundaries'][0]
    other.pop('motor_group')
    other.update(delta_method='supplied', supplied_demand_delta_va='100',
                 demand_delta_source_ref='Authored independent demand delta')
    request['alternatives'].append(alternate)
    output = run('commercial-addition', request)
    assert output.status == 'completed'
    assert output.data['record']['method_id'] == 'commercial-addition.incremental.v4'
    indexed = output.data['record']['source_refs']
    assert {'Authored boundary', 'Authored demand ceiling', 'Authored complete motor currents',
            'Authored phase requirement', 'Authored connection', 'Authored branch equipment',
            'Authored available fault', 'Authored general fault ratings',
            'Authored interrupting rating', 'Authored equipment SCCR',
            'Authored independent demand delta'} <= set(indexed)
    assert len(indexed) == len(set(indexed))
    assert '## Supplied source notes' in output.data['markdown']
    assert 'Authored complete motor currents' in output.data['markdown']


@pytest.mark.parametrize('value', ['-1', 'NaN', '1e3', 20, '0'])
def test_invalid_currents_rejected(value):
    request = example()
    boundary(request)['motor_group']['added_rating_current_a'] = [value]
    assert run('commercial-addition', request).status != 'completed'


def test_ambient_precision_and_rounding_do_not_change_results():
    expected = values(example())
    with localcontext() as context:
        context.prec = 4
        assert values(example()) == expected


@pytest.mark.parametrize('field', ['minimum_circuit_ampacity_a', 'maximum_overcurrent_protection_a', 'candidate_adjusted_and_terminal_limited_ampacity_a', 'candidate_ocpd_a', 'available_fault_a', 'candidate_interrupting_a', 'equipment_sccr_a'])
def test_zero_physical_ratings_rejected(field):
    request = example()
    request['branch'] = {'source_ref': 'Authored zero regression', field: '0'}
    assert run('commercial-addition', request).status != 'completed'


def test_motor_phase_equality_preserves_raw_ampere_delta():
    request = example()
    item = boundary(request)
    item['voltage_ll_v'] = '477.123456789123'
    item['motor_group']['added_rating_current_a'] = ['30.123456789123']
    # Hand-derived new-largest delta:1.25*30.123456789123 - .25*20.
    item['phase_capacity'] = [{'phase': 'A', 'baseline_required_a': '50',
                              'delta_basis': 'motor_group_delta', 'candidate_base_ampacity_a': '82.654320986404',
                              'candidate_adjusted_ampacity_a': '82.654320986404', 'source_ref': 'Authored threshold',
                              'same_conductor_voltage_and_all_required_treatment_confirmed': True}]
    result = values(request)['alternatives'][0]['boundaries'][0]['phase_capacity'][0]
    # Exact threshold82.65432098640375; ceiling exceeds it by.00000000000025A.
    assert result['candidate_meets_required_current'] is True
    item['phase_capacity'][0]['candidate_adjusted_ampacity_a'] = '82.654320986403'
    assert values(request)['alternatives'][0]['boundaries'][0]['phase_capacity'][0]['candidate_meets_required_current'] is False


@pytest.mark.parametrize('field', ['candidate_base_ampacity_a', 'candidate_adjusted_ampacity_a'])
def test_phase_zero_physical_ampacity_rejected(field):
    request = example()
    phase = {'phase': 'A', 'baseline_required_a': '0', 'added_required_a': '0',
             'candidate_base_ampacity_a': '1', 'candidate_adjusted_ampacity_a': '1',
             'source_ref': 'Authored physical rating regression'}
    phase[field] = '0'
    boundary(request)['phase_capacity'] = [phase]
    assert run('commercial-addition', request).status != 'completed'


def test_contradictory_baselines_cannot_be_confirmed_into_validity():
    request = example()
    item = boundary(request)
    item['baseline_demand_va'] = '0'
    item['phase_capacity'] = [{'phase': 'A', 'baseline_required_a': '0',
                              'delta_basis': 'motor_group_delta', 'candidate_base_ampacity_a': '100',
                              'candidate_adjusted_ampacity_a': '100', 'source_ref': 'Authored contradictory baseline',
                              'same_conductor_voltage_and_all_required_treatment_confirmed': True}]
    result = values(request)['alternatives'][0]['boundaries'][0]
    assert result['demand_disposition'] == 'unresolved_or_sensitivity_only'
    assert result['demand_after_or_sensitivity_va'] is not None
    assert result['phase_capacity'][0]['candidate_meets_required_current'] is None
    assert any('contradict' in text for text in result['reasons'])
