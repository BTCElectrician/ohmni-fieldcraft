import copy
import json
from decimal import ROUND_DOWN, ROUND_UP, Decimal, Inexact, Rounded, localcontext
from pathlib import Path

import pytest

from ohmni_fieldcraft.calculations.commercial_unbalanced import calculate
from ohmni_fieldcraft.contracts.commercial_unbalanced import CommercialUnbalancedInput

EXAMPLE = json.loads(Path('examples/calculations/commercial-unbalanced.json').read_text(encoding="utf-8"))


def run(value):
    return calculate(CommercialUnbalancedInput.model_validate(value))


def item(phase, amps):
    load = copy.deepcopy(EXAMPLE['loads'][1])
    load.update(label=phase, connection=f'{phase}-N', apparent_va=str(120 * amps))
    return load


def close(actual, expected, tolerance='0.000000001'):
    assert abs(Decimal(actual) - Decimal(expected)) < Decimal(tolerance)


def test_three_equal_phase_currents_have_zero_fundamental_neutral_but_unreduced_load_bound():
    x = copy.deepcopy(EXAMPLE)
    x['loads'] = [item(p, 100) for p in 'ABC']
    y = run(x)
    assert y.line_current_a == {'A': '100', 'B': '100', 'C': '100'}
    assert y.neutral_fundamental_current_a == '0'
    assert y.neutral_unreduced_ln_load_bound_a == '100'
    assert y.neutral_comparison_required_a == '112.5'
    assert y.neutral_base_below_requirement is False


def test_two_unity_phase_currents_have_independently_known_neutral():
    x = copy.deepcopy(EXAMPLE)
    x['loads'] = [item('A', 100), item('B', 50)]
    y = run(x)
    close(y.neutral_fundamental_current_a, '86.602540378444')
    assert y.neutral_unreduced_ln_load_bound_a == '100'


def test_phase_permutation_preserves_neutral_and_rotates_lines():
    x = copy.deepcopy(EXAMPLE)
    x['loads'] = [item('A', 100), item('B', 50)]
    y = run(x)
    x['loads'] = [item('B', 100), item('C', 50)]
    z = run(x)
    assert y.neutral_fundamental_current_a == z.neutral_fundamental_current_a
    assert y.line_current_a['A'] == z.line_current_a['B']
    assert y.line_current_a['B'] == z.line_current_a['C']


def test_line_to_line_load_does_not_add_neutral_current():
    x = copy.deepcopy(EXAMPLE)
    x['loads'] = [copy.deepcopy(EXAMPLE['loads'][2])]
    y = run(x)
    assert y.line_current_a == {'A': '20', 'B': '0', 'C': '20'}
    assert y.neutral_fundamental_current_a == '0'
    assert y.neutral_unreduced_ln_load_bound_a == '0'


def test_mixed_line_to_neutral_and_line_to_line_loads():
    # A-N 10 A is at 0 degrees; A-B 10 A is at +30 degrees in ABC.
    # A sees the vector sum, B sees the opposite A-B current, and only the
    # A-N load contributes to the neutral. These are unfactored fundamentals.
    x = copy.deepcopy(EXAMPLE)
    line_to_line = copy.deepcopy(EXAMPLE['loads'][2])
    line_to_line.update(connection='A-B', apparent_va='2080', power_factor='1',
                        reactive_direction='unity', classification='noncontinuous')
    x['loads'] = [item('A', 10), line_to_line]
    y = run(x)
    close(y.line_current_a['A'], '19.318516525781')
    assert y.line_current_a['B'] == '10'
    assert y.line_current_a['C'] == '0'
    assert y.neutral_fundamental_current_a == '10'


def test_leading_and_lagging_loads_cancel_reactive_components():
    x = copy.deepcopy(EXAMPLE)
    a = item('A', 100)
    a.update(power_factor='0.8', reactive_direction='lagging')
    b = copy.deepcopy(a)
    b['reactive_direction'] = 'leading'
    x['loads'] = [a, b]
    close(run(x).line_current_a['A'], '160')


@pytest.mark.parametrize('field', ['all_served_loads_and_demands_accounted_for_confirmed', 'source_loads_are_simultaneous_design_basis_confirmed', 'topology_phase_sequence_and_voltages_confirmed'])
def test_unknown_scope_withholds_all(field):
    x = copy.deepcopy(EXAMPLE)
    x[field] = None
    assert run(x).disposition == 'withheld_scope_or_source'


def test_unknown_phase_sequence_is_recorded_without_assuming_abc():
    from ohmni_fieldcraft.services.tools import run as run_tool

    x = copy.deepcopy(EXAMPLE)
    x['phase_sequence'] = None
    result = run_tool('commercial-unbalanced-2023', x)
    assert result.status == 'completed'
    assert result.data['values']['disposition'] == 'withheld_scope_or_source'
    assert not result.data['values']['line_current_a']
    assert 'phase sequence: not established' in result.data['markdown']
    assert 'For a supported result only: confirmed ABC' in result.data['markdown']


def test_unknown_harmonics_holds_sizing_but_not_fundamental():
    x = copy.deepcopy(EXAMPLE)
    x['neutral_candidate']['harmonic_allowance_and_method_confirmed'] = None
    x['phase_harmonic_allowance_and_scope_confirmed'] = None
    y = run(x)
    assert y.neutral_fundamental_current_a is not None
    assert y.neutral_comparison_required_a is None
    assert not y.phase_conservative_feeder_floor_a


def test_no_silent_pf_or_demand_classification():
    x = copy.deepcopy(EXAMPLE)
    x['loads'][0]['power_factor_is_fundamental_displacement_confirmed'] = None
    assert run(x).disposition == 'withheld_scope_or_source'
    x = copy.deepcopy(EXAMPLE)
    x['loads'][0]['classification'] = 'unknown'
    assert run(x).disposition == 'withheld_scope_or_source'
    x = copy.deepcopy(EXAMPLE)
    x['loads'][0]['category'] = 'unknown'
    assert run(x).disposition == 'withheld_scope_or_source'


@pytest.mark.parametrize('field', ['connection', 'apparent_va', 'demand_basis_source_ref', 'power_factor', 'reactive_direction'])
@pytest.mark.parametrize('omitted', [False, True])
def test_unknown_load_characteristics_are_recorded_without_guessing(field, omitted):
    from ohmni_fieldcraft.services.tools import run as run_tool

    x = copy.deepcopy(EXAMPLE)
    if omitted:
        del x['loads'][0][field]
    else:
        x['loads'][0][field] = None
    # Even stale true confirmations cannot turn a missing numeric/source fact into a result.
    result = run(x)
    assert result.disposition == 'withheld_scope_or_source'
    assert result.line_current_a == {}
    assert result.neutral_fundamental_current_a is None
    assert result.neutral_comparison_required_a is None
    assert result.reasons
    envelope = run_tool('commercial-unbalanced-2023', x)
    assert envelope.status == 'completed'
    assert envelope.data['record']['method_id'] == 'UC01.unbalanced-wye-fundamental.v2'
    assert envelope.data['values']['disposition'] == 'withheld_scope_or_source'
    assert 'not established' in envelope.data['markdown']
    assert 'demanded fundamental apparent power' in envelope.data['markdown']


def test_candidate_comparison_uses_unrounded_boundary():
    x = copy.deepcopy(EXAMPLE)
    x['loads'] = [item('A', 100)]
    x['neutral_candidate'].update(harmonic_allowance_a='0', code_minimum_required_a='0', base_ampacity_a='100', adjustment_base_ampacity_a='100', temperature_factor='1', conductor_count_factor='1')
    assert run(x).neutral_adjusted_below_requirement is False
    x['neutral_candidate']['adjustment_base_ampacity_a'] = '99.999999999999'
    assert run(x).neutral_adjusted_below_requirement is True


def test_rejects_inconsistent_topology_voltages():
    x = copy.deepcopy(EXAMPLE)
    x['line_to_line_voltage_v'] = '480'
    with pytest.raises(ValueError):
        CommercialUnbalancedInput.model_validate(x)


@pytest.mark.parametrize('rounding', [ROUND_DOWN, ROUND_UP])
def test_validation_does_not_depend_on_host_decimal_precision(rounding):
    # At precision 4, 100 / 56.58 was incorrectly accepted as within 2%.
    voltage = copy.deepcopy(EXAMPLE)
    voltage.update(line_to_line_voltage_v='100', line_to_neutral_voltage_v='56.58')
    # The eligible excess is 100.06 A, but the amount above 200 A is 100.051 A.
    reduction = copy.deepcopy(EXAMPLE)
    reduction['neutral_candidate']['separately_confirmed_22061b2_reduction'] = {
        'article_22061a_established_load_a': '300.051',
        'eligible_portion_above_200_a': '100.06', 'source_ref': 'Authored contradiction',
        'established_neutral_load_and_eligible_portion_confirmed': True,
        'prohibited_portions_and_all_22061c_exclusions_verified': True,
    }
    with localcontext() as context:
        context.prec = 4
        context.rounding = rounding
        context.Emin, context.Emax = -10, 10
        context.traps[Inexact] = context.traps[Rounded] = True
        for invalid in (voltage, reduction):
            with pytest.raises(ValueError):
                CommercialUnbalancedInput.model_validate(invalid)
        # Nearby valid controls remain accepted, including the exact eligible boundary.
        voltage['line_to_neutral_voltage_v'] = '56.59'
        reduction['neutral_candidate']['separately_confirmed_22061b2_reduction']['eligible_portion_above_200_a'] = '100.051'
        CommercialUnbalancedInput.model_validate(voltage)
        CommercialUnbalancedInput.model_validate(reduction)


def test_invalid_source_values_return_errors_under_host_traps():
    from ohmni_fieldcraft.services.tools import run as run_tool

    x = copy.deepcopy(EXAMPLE)
    x.update(line_to_line_voltage_v='100', line_to_neutral_voltage_v='56.58')
    with localcontext() as context:
        context.prec = 4
        context.traps[Inexact] = context.traps[Rounded] = True
        envelope = run_tool('commercial-unbalanced-2023', x)
    assert envelope.status == 'invalid_input'
    assert not envelope.data
    assert envelope.errors


def test_neutral_reduction_result_is_invariant_to_host_precision():
    data = copy.deepcopy(EXAMPLE)
    data['neutral_candidate']['separately_confirmed_22061b2_reduction'] = {
        'article_22061a_established_load_a': '300.051',
        'eligible_portion_above_200_a': '100.051', 'source_ref': 'Authored exact-boundary control',
        'established_neutral_load_and_eligible_portion_confirmed': True,
        'prohibited_portions_and_all_22061c_exclusions_verified': True,
    }
    expected = run(data)
    assert expected.neutral_reduction_22061b2_a == '30.0153'
    for rounding in (ROUND_DOWN, ROUND_UP):
        with localcontext() as context:
            context.prec = 4
            context.rounding = rounding
            assert run(data) == expected


def test_nonoffice_load_to_service_protection_consumer():
    from ohmni_fieldcraft.services.tools import run as run_tool

    source = copy.deepcopy(EXAMPLE)
    service = json.loads(Path('examples/calculations/service-protection.json').read_text(encoding="utf-8"))
    service['candidate_rating_a'] = '90'
    service['equipment_maximum_ocpd_a'] = '125'
    for phase in service['phase_conductors']:
        phase['conductor_base_ampacity_a'] = '100'
        phase['conductor_adjusted_ampacity_a'] = '100'

    def handoff(load):
        output = run_tool('commercial-unbalanced-2023', load)
        assert output.status == 'completed'
        values = output.data['values']
        assert values['disposition'] == 'fundamental_study_only'
        candidate = copy.deepcopy(service)
        for phase, label in zip(candidate['phase_conductors'], 'ABC', strict=True):
            floor = Decimal(values['phase_conservative_feeder_floor_a'][label])
            phase['required_device_minimum_a'] = str(max(floor, Decimal(60)))
            phase['service_requirement_source_ref'] = f'Invented independent service minimum plus load result {output.data["record"]["input_sha256"]}'
        return run_tool('service-protection-2023', candidate)

    initial = handoff(source)
    assert initial.status == 'completed'
    assert initial.data['values']['candidate_within_direct_current_envelope'] is True
    assert initial.data['values']['interrupting_rating_not_below_available_fault'] is True
    source['loads'][0]['apparent_va'] = '9600'
    changed = handoff(source)
    assert changed.data['values']['candidate_within_direct_current_envelope'] is False


def test_neutral_continuous_vectors_keep_multiplier_when_angles_differ():
    x = copy.deepcopy(EXAMPLE)
    a, b = item('A', 100), item('B', 100)
    a['classification'] = b['classification'] = 'continuous'
    b['power_factor'], b['reactive_direction'] = '0.5', 'leading'
    x['loads'] = [a, b]
    x['neutral_candidate'].update(harmonic_allowance_a='0', code_minimum_required_a='0', base_ampacity_a='180', adjustment_base_ampacity_a='180', temperature_factor='1', conductor_count_factor='1')
    result = run(x)
    close(result.neutral_fundamental_current_a, '173.205080756888')
    close(result.neutral_comparison_required_a, '216.50635094611')
    assert result.neutral_adjusted_below_requirement is True


def test_22061_reduction_is_explicit_scoped_and_keeps_physical_bound():
    x = copy.deepcopy(EXAMPLE)
    x['loads'] = [item(p, 100) for p in 'ABC']
    x['neutral_candidate']['code_minimum_required_a'] = '0'
    x['neutral_candidate']['harmonic_allowance_a'] = '0'
    x['neutral_candidate']['separately_confirmed_22061b2_reduction'] = {
        'article_22061a_established_load_a': '300', 'eligible_portion_above_200_a': '100',
        'source_ref': 'Invented independently established 2023 neutral calculation',
        'established_neutral_load_and_eligible_portion_confirmed': True,
        'prohibited_portions_and_all_22061c_exclusions_verified': True,
    }
    y = run(x)
    assert y.neutral_reduction_22061b2_a == '30'
    assert y.neutral_comparison_required_a == '270'
    x['neutral_candidate']['separately_confirmed_22061b2_reduction']['prohibited_portions_and_all_22061c_exclusions_verified'] = None
    assert run(x).neutral_comparison_required_a is None
    x['neutral_candidate']['separately_confirmed_22061b2_reduction']['eligible_portion_above_200_a'] = '101'
    with pytest.raises(ValueError):
        CommercialUnbalancedInput.model_validate(x)


def test_reduction_baseline_cannot_erase_known_phase_load_bound():
    from ohmni_fieldcraft.services.tools import run as run_tool

    x = copy.deepcopy(EXAMPLE)
    x['loads'] = [item(p, 100) for p in 'ABC']
    candidate = x['neutral_candidate']
    candidate.update(code_minimum_required_a='0', harmonic_allowance_a='0', base_ampacity_a='1',
                     adjustment_base_ampacity_a='1', temperature_factor='1', conductor_count_factor='1')
    candidate['separately_confirmed_22061b2_reduction'] = {
        'article_22061a_established_load_a': '0', 'eligible_portion_above_200_a': '0',
        'source_ref': 'Authored conflicting zero baseline',
        'established_neutral_load_and_eligible_portion_confirmed': True,
        'prohibited_portions_and_all_22061c_exclusions_verified': True,
    }
    result = run(x)
    assert result.neutral_fundamental_current_a == '0'
    assert result.neutral_unreduced_ln_load_bound_a == '100'
    assert result.neutral_comparison_required_a is None
    assert result.neutral_adjusted_below_requirement is None
    assert any('relationship is unresolved' in reason for reason in result.neutral_sizing_reasons)
    sheet = run_tool('commercial-unbalanced-2023', x).data['markdown']
    assert 'Supplied unreduced neutral baseline: 0 A' in sheet
    assert 'Explicit source-confirmed 220.61(B)(2) reduction: not applied' in sheet
    candidate['adjustment_base_ampacity_a'] = '100'
    assert run(x).neutral_adjusted_below_requirement is None

    # Equal 400 A phase loads physically cancel. A sourced 300 A baseline with
    # 100 A eligible gives a 30 A discount; preserve the 400 A conservative
    # phase bound must not be silently replaced by a 270 A calculation.
    x['loads'] = [item(p, 400) for p in 'ABC']
    candidate['separately_confirmed_22061b2_reduction'].update(
        article_22061a_established_load_a='300', eligible_portion_above_200_a='100')
    result = run(x)
    assert result.neutral_fundamental_current_a == '0'
    assert result.neutral_reduction_22061b2_a is None
    assert result.neutral_comparison_required_a is None
    assert any('relationship is unresolved' in reason for reason in result.neutral_sizing_reasons)


def test_reduction_keeps_reinforcing_continuous_vectors_and_harmonic_bound():
    x = copy.deepcopy(EXAMPLE)
    a, b = item('A', 150), item('B', 150)
    a['classification'] = b['classification'] = 'continuous'
    b.update(power_factor='0.5', reactive_direction='leading')
    x['loads'] = [a, b]
    candidate = x['neutral_candidate']
    candidate.update(code_minimum_required_a='0', harmonic_allowance_a='10',
                     base_ampacity_a='330', adjustment_base_ampacity_a='330',
                     temperature_factor='1', conductor_count_factor='1')
    candidate['separately_confirmed_22061b2_reduction'] = {
        'article_22061a_established_load_a': '300', 'eligible_portion_above_200_a': '100',
        'source_ref': 'Authored independently sourced load and eligible excess',
        'established_neutral_load_and_eligible_portion_confirmed': True,
        'prohibited_portions_and_all_22061c_exclusions_verified': True,
    }
    result = run(x)
    assert result.neutral_reduction_22061b2_a == '30'
    # 150 A vectors 60 degrees apart: sqrt(3)*150*1.25 + 1.25*10.
    close(result.neutral_comparison_required_a, '337.259526419165')
    assert result.neutral_adjusted_below_requirement is True
    candidate['separately_confirmed_22061b2_reduction']['prohibited_portions_and_all_22061c_exclusions_verified'] = False
    blocked = run(x)
    assert blocked.neutral_reduction_22061b2_a is None
    assert blocked.neutral_comparison_required_a is None
