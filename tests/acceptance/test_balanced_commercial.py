"""Balanced whole-system/line-current math, explicit parent handoff and real consumer replay."""
import copy
import json
import math
import subprocess
import sys
from decimal import (
    ROUND_DOWN,
    ROUND_UP,
    Clamped,
    Decimal,
    DivisionByZero,
    Inexact,
    InvalidOperation,
    Overflow,
    Rounded,
    Subnormal,
    Underflow,
    localcontext,
)
from pathlib import Path

import pytest

from ohmni_fieldcraft.calculations.electrical_power import (
    apparent_power_from_current,
    current_from_apparent_power,
)
from ohmni_fieldcraft.contracts.commercial_feeder import CommercialFeederInput
from ohmni_fieldcraft.contracts.commercial_service import CommercialServiceInput
from ohmni_fieldcraft.contracts.electrical import calculation_context
from ohmni_fieldcraft.documents.electrical import source_reference
from ohmni_fieldcraft.services.commercial_feeder import commercial_feeder
from ohmni_fieldcraft.services.commercial_service import commercial_service
from ohmni_fieldcraft.services.tools import TOOLS, run

ROOT=Path(__file__).resolve().parents[2]


def fixture(name):
    return json.loads((ROOT/'examples/calculations'/name).read_text(encoding="utf-8"))


@pytest.mark.parametrize('name', ['commercial-unbalanced-2023', 'commercial-addition',
                                  'commercial-feeder-2023', 'commercial-service-2023',
                                  'feeder-ampacity', 'branch-ampacity-2023',
                                  'feeder-protection-2023', 'lighting-load-2023',
                                  'receptacle-demand-2023', 'electrical-power', 'unit-convert',
                                  'fault-current', 'transformer-capacity'])
@pytest.mark.parametrize('rounding', [ROUND_DOWN, ROUND_UP])
def test_commercial_consumers_ignore_host_decimal_traps_and_exponent_limits(name, rounding):
    request = copy.deepcopy(TOOLS[name].example)
    expected = run(name, request)
    assert expected.status == 'completed'
    with localcontext() as context:
        context.prec = 4
        context.rounding = rounding
        context.Emin, context.Emax = -10, 10
        for signal in (Inexact, Rounded, Clamped, Subnormal, Underflow):
            context.traps[signal] = True
        actual = run(name, request)
    assert actual.status == 'completed'
    if name == 'unit-convert':
        # Unit conversion receipts intentionally carry a fresh calculation ID.
        for key in ('value', 'source_unit', 'target_unit', 'markdown'):
            assert actual.data[key] == expected.data[key]
    else:
        assert actual.data == expected.data


def test_owned_context_keeps_real_arithmetic_error_traps():
    with localcontext(calculation_context()):
        with pytest.raises(InvalidOperation):
            Decimal(0) / Decimal(0)
        with pytest.raises(DivisionByZero):
            Decimal(1) / Decimal(0)
        with pytest.raises(Overflow):
            Decimal('1e999999') * Decimal(10)


@pytest.mark.parametrize('count_factor', ['80', '1.000000000001'])
def test_count_factor_rejects_percentage_or_increase_across_consumers(count_factor):
    # Confusing 80% with the multiplier 80 previously inflated ampacity by 100x.
    branch = copy.deepcopy(TOOLS['branch-ampacity-2023'].example)
    branch.update(supplied_adjusted_ampacity_a=None, adjustment_base_ampacity_a='175',
                  temperature_correction_factor='1.2', conductor_count_adjustment_factor=count_factor,
                  adjustment_factors_source_ref='Authored factor entry')
    feeder_input = fixture('feeder-ampacity.json')
    feeder_input.update(supplied_adjusted_ampacity_a=None, adjustment_base_ampacity_a='175',
                        temperature_correction_factor='1.2', conductor_count_adjustment_factor=count_factor,
                        adjustment_factors_source_ref='Authored factor entry')
    service_input = fixture('commercial-service-three-phase.json')
    service_input.update(service_temperature_factor='1.2', service_conductor_count_factor=count_factor)
    neutral = fixture('commercial-unbalanced.json')
    neutral['neutral_candidate'].update(temperature_factor='1.2', conductor_count_factor=count_factor)
    for tool, request in [('branch-ampacity-2023', branch), ('feeder-ampacity', feeder_input),
                          ('commercial-service-2023', service_input), ('commercial-unbalanced-2023', neutral)]:
        assert run(tool, request).status == 'invalid_input'
    # 1 and 0.8 are plausible count multipliers; a temperature factor over 1 is separately allowed.
    for valid in ('1', '0.8'):
        branch['conductor_count_adjustment_factor'] = valid
        feeder_input['conductor_count_adjustment_factor'] = valid
        service_input['service_conductor_count_factor'] = valid
        neutral['neutral_candidate']['conductor_count_factor'] = valid
        for tool, request in [('branch-ampacity-2023', branch), ('feeder-ampacity', feeder_input),
                              ('commercial-service-2023', service_input), ('commercial-unbalanced-2023', neutral)]:
            assert run(tool, request).status == 'completed'


def feeder(data):
    return commercial_feeder(CommercialFeederInput.model_validate(data))


def service(data):
    return commercial_service(CommercialServiceInput.model_validate(data))


def balanced():
    return fixture('commercial-feeder-three-phase.json')


def balanced_service():
    return fixture('commercial-service-three-phase.json')


def test_balanced_service_indexes_its_independent_load_sources():
    data=balanced_service();load=data['established_office_loads'];out=service(data)
    assert out.record.method_id=='CS02.balanced-three-phase-service.nec-2023.v4'
    assert load['balanced_voltage_and_component_balance_source_ref'] in out.record.source_refs
    assert source_reference(load['balanced_voltage_and_component_balance_source_ref']) in out.markdown
    assert load['actual_driver_luminaire_current_and_classification_source_ref'] in out.record.source_refs
    assert load['feeder']['ampacity_source_ref'] not in out.record.source_refs


def confirm_displays(data):
    # Authored test source confirmation of canonical proposals; not model-invented arithmetic.
    preview=feeder(data)
    data['feeder'].update(continuous_load_a=preview.values.calculated_continuous_a,noncontinuous_load_a=preview.values.calculated_noncontinuous_a)
    return data


def test_balanced_whole_va_line_current_raw_feeder_and_service_are_identical():
    data=balanced();out=feeder(data)
    assert out.values.feeder_called is True and out.feeder_output.values.raw_load_handoff_used is True
    assert out.values.actual_unfactored_lighting_va=='9000'  # Whole-system, never multiplied by3.
    c,n=Decimal(out.values.raw_continuous_a),Decimal(out.values.raw_noncontinuous_a)
    assert float(c)==pytest.approx(9000/(math.sqrt(3)*480),abs=1e-13)
    assert float(n)==pytest.approx(5984.16/(math.sqrt(3)*480),abs=1e-13)
    with localcontext() as ctx:
        ctx.prec=160
        # Independent squared invariant avoids another implementation's sqrt approximation.
        assert abs(c*c*3*480*480-Decimal(9000)**2)<Decimal('1e-68')
        assert abs(n*n*3*480*480-Decimal('5984.16')**2)<Decimal('1e-68')
    assert out.values.raw_continuous_a==out.feeder_output.values.raw_continuous_load_a
    assert out.values.raw_noncontinuous_a==out.feeder_output.values.raw_noncontinuous_load_a
    s=service(balanced_service())
    assert s.values.raw_continuous_load_a==out.values.raw_continuous_a
    assert s.values.raw_noncontinuous_load_a==out.values.raw_noncontinuous_a
    assert s.values.maximum_load_kva=='14.98416'
    assert float(s.values.limiting_supplied_equipment_rating_kva)==pytest.approx(math.sqrt(3)*480*80/1000,abs=1e-12)
    child=out.feeder_output.record.input_snapshot
    h=child['canonical_unrounded_load_handoff']
    assert h['parent_input_sha256']==out.record.input_sha256
    assert h['system']=='balanced_three_phase' and h['voltage_basis']=='line_to_line'
    assert h['line_to_line_voltage_v']=='480'
    assert h['parent_source_and_balanced_load_basis_confirmed'] is True
    assert run('feeder-ampacity',child).data==out.feeder_output.model_dump(mode='json')


def test_primary_known_current_and_inverse_use_existing_untruncated_conversion():
    with localcontext() as ctx:
        ctx.prec=80
        current=current_from_apparent_power(Decimal(100),Decimal(480),'balanced_three_phase')
        assert float(current)==pytest.approx(120.281306081172,abs=1e-12)
        back=apparent_power_from_current(current,Decimal(480),'balanced_three_phase')
        assert abs(back-100)<Decimal('1e-75')
        primary_example=current_from_apparent_power(Decimal(75),Decimal(208),'balanced_three_phase')
        assert float(primary_example)==pytest.approx(75000/math.sqrt(3)/208,abs=1e-12)
        assert round(float(primary_example),1)==208.2  #Publisher example is rounded to1 decimal.


def test_upward_displays_are_explicit_confirmation_not_hidden_comparison_operands():
    data=balanced();data['feeder']['supplied_31014_ampacity_a']='20.729472740120'
    out=feeder(data)
    assert Decimal(out.values.calculated_continuous_a)>=Decimal(out.values.raw_continuous_a)
    assert Decimal(out.values.calculated_noncontinuous_a)>=Decimal(out.values.raw_noncontinuous_a)
    assert out.feeder_output.values.supplied_base_ampacity_below_floor is False
    rounded_leaf=copy.deepcopy(out.feeder_output.record.input_snapshot);rounded_leaf.pop('canonical_unrounded_load_handoff')
    assert run('feeder-ampacity',rounded_leaf).data['values']['supplied_base_ampacity_below_floor'] is True
    # Protection must likewise use the same raw floor, not the higher confirmed displays.
    protection=fixture('feeder-protection.json');protection.update(feeder_basis=out.feeder_output.record.input_snapshot,candidate_rating_a='20.729472740120')
    protected=run('feeder-protection-2023',protection)
    assert protected.data['values']['candidate_below_load_minimum'] is False
    protection['feeder_basis']=rounded_leaf
    assert run('feeder-protection-2023',protection).data['values']['candidate_below_load_minimum'] is True


def test_display_rounded_threshold_can_never_pass_a_slightly_undersized_conductor():
    data=balanced();data.update(actual_lighting_basis='current_a',actual_lighting_total_va=None,actual_lighting_current_a='10')
    confirm_displays(data);data['feeder']['supplied_31014_ampacity_a']='19.697825805987'
    out=feeder(data)
    assert out.feeder_output.values.ordinary_load_floor_a=='19.697825805987'
    assert out.feeder_output.values.supplied_base_ampacity_below_floor is True  # Raw floor is19.6978258059870644...


def test_service_and_feeder_use_same_unrounded_floor_at_display_tie():
    data = balanced_service()
    load = data['established_office_loads']
    load.update(actual_lighting_basis='current_a', actual_lighting_total_va=None,
                actual_lighting_current_a='10')
    confirm_displays(load)
    # Invented minimum of 1 A isolates the raw arithmetic; it is not a code minimum.
    data.update(supplied_23079d_minimum_a='1',
                supplied_service_conductor_base_ampacity_a='19.697825805987',
                supplied_disconnect_rating_a='19.697825805987')
    load['feeder']['supplied_31014_ampacity_a'] = '19.697825805987'
    feeder_result = feeder(load)
    service_result = service(data)
    assert feeder_result.feeder_output.values.ordinary_load_floor_a == '19.697825805987'
    assert service_result.values.ordinary_continuous_load_floor_a == '19.697825805987'
    assert feeder_result.feeder_output.values.supplied_base_ampacity_below_floor is True
    assert service_result.values.service_base_below_threshold is True
    assert service_result.values.disconnect_below_threshold is True
    assert service_result.values.supplied_ratings_numerically_adequate is False
    data['supplied_service_conductor_base_ampacity_a'] = '19.697825805988'
    data['supplied_disconnect_rating_a'] = '19.697825805988'
    assert service(data).values.supplied_ratings_numerically_adequate is True


@pytest.mark.parametrize('field',['balanced_three_phase_scope_confirmed','actual_lighting_component_balance_and_whole_system_basis_confirmed','office_receptacle_whole_system_va_and_balance_confirmed','calculated_balanced_split_display_and_parent_basis_confirmed'])
@pytest.mark.parametrize('state',[False,None])
def test_balance_and_parent_confirmation_never_inferred_from_totals(field,state):
    data=balanced();data[field]=state
    out=feeder(data);assert not out.values.feeder_called and out.feeder_output is None
    s=balanced_service();s['established_office_loads']=data
    assert service(s).values.maximum_load_a is None


@pytest.mark.parametrize('basis',['line_to_neutral','across_single_phase_load'])
def test_wrong_voltage_basis_is_held_without_a_guess_or_conversion(basis):
    data=balanced();data['voltage_basis']=basis
    assert not feeder(data).values.feeder_called


@pytest.mark.parametrize('state',[True,None])
def test_neutral_unbalanced_or_special_analysis_is_outside_scope(state):
    data=balanced();data['unbalanced_neutral_or_special_analysis_required']=state
    assert not feeder(data).values.feeder_called


def test_changed_power_needs_confirmed_new_upward_fields_and_legacy_source_cannot_override():
    data=balanced();data['actual_lighting_total_va']='10000'
    assert not feeder(data).values.feeder_called
    assert feeder(confirm_displays(data)).values.feeder_called is True
    data['same_single_phase_ac_voltage_scope_confirmed']=True
    assert not feeder(data).values.feeder_called


@pytest.mark.parametrize('field,state',[('load_basis_confirmed',False),('load_basis_confirmed',None),('article220_calculated_loads_confirmed',False),('article220_calculated_loads_confirmed',None),('special_load_rule',True),('special_load_rule',None)])
def test_balanced_service_cannot_bypass_repaired_load_basis_gates(field,state):
    data=balanced_service();data['established_office_loads']['feeder'][field]=state
    assert service(data).values.maximum_load_a is None


def test_service_keeps_independent_conductor_ratings_and_requires_balanced_service_source():
    data=balanced_service();data['established_office_loads']['feeder'].update(supplied_31014_ampacity_a='1',supplied_adjusted_ampacity_a='1')
    assert service(data).values.supplied_ratings_numerically_adequate is True
    data['balanced_three_phase_service_inventory_and_equipment_scope_confirmed']=None
    assert service(data).values.maximum_load_a is None


def test_other_ordinary_current_must_be_a_separately_balanced_line_current():
    data=balanced()
    data['other_ordinary_loads']=[{'load_id':'other','current_a':'2.5','classification':'continuous','current_and_classification_source_ref':'Invented balanced LINEcurrent2.5A, not total/per-phase VA','demand_treatment_source_ref':'Authored sourced ordinary current after applicable demand/no prior continuous factor','ordinary_article220_current_basis_confirmed':True,'demand_treatment_established_confirmed':True,'already_continuous_factored':False,'special_load_rule_applies':False}]
    row=next(r for r in data['served_load_inventory'] if r['category']=='other_ordinary_equipment');row.update(status='ordinary_sourced_load',other_load_ids=['other'])
    assert not feeder(data).values.feeder_called
    data['other_ordinary_loads'][0]['balanced_line_current_scope_confirmed']=True
    confirm_displays(data);assert feeder(data).values.feeder_called


@pytest.mark.parametrize('change',['parent_false','parent_unknown','c_mismatch','n_mismatch','voltage_mismatch','dc'])
def test_leaf_canonical_handoff_never_silently_overrides_unrelated_legacy_input(change):
    data=copy.deepcopy(feeder(balanced()).feeder_output.record.input_snapshot);h=data['canonical_unrounded_load_handoff']
    if change=='parent_false':h['parent_source_and_balanced_load_basis_confirmed']=False
    if change=='parent_unknown':h['parent_source_and_balanced_load_basis_confirmed']=None
    if change=='c_mismatch':data['continuous_load_a']='10'
    if change=='n_mismatch':data['noncontinuous_load_a']='7'
    if change=='voltage_mismatch':h['line_to_line_voltage_v']='208'
    if change=='dc':data['system']='dc'
    out=run('feeder-ampacity',data)
    assert out.status=='completed' and out.data['values']['ordinary_path_supported_by_inputs'] is False
    assert out.data['values']['raw_load_handoff_used'] is False
    assert out.data['values']['supplied_base_ampacity_below_floor'] is None
    p=fixture('feeder-protection.json');p['feeder_basis']=data
    assert run('feeder-protection-2023',p).data['values']['candidate_within_strict_envelope'] is None


@pytest.mark.parametrize('field,value',[('raw_continuous_a','-1'),('raw_continuous_a','NaN'),('raw_noncontinuous_a','1e-3'),('raw_noncontinuous_a',1.25),('raw_continuous_a','1.'+'1'*81),('raw_noncontinuous_a','1000000000000'),('parent_input_sha256','bad'),('source_ref',' '),('voltage_basis','line_to_neutral')])
def test_malformed_canonical_parent_handoff_returns_no_calculation(field,value):
    data=copy.deepcopy(feeder(balanced()).feeder_output.record.input_snapshot);data['canonical_unrounded_load_handoff'][field]=value
    out=run('feeder-ampacity',data)
    assert out.status=='invalid_input' and not out.data


def test_caller_cannot_inject_leaf_raw_override_into_recomputed_office_parent():
    data=balanced();data['feeder']['canonical_unrounded_load_handoff']=feeder(data).feeder_output.record.input_snapshot['canonical_unrounded_load_handoff']
    assert not feeder(data).values.feeder_called


def test_legacy_single_phase_967d923_numeric_behavior_and_context_preserved():
    old=fixture('commercial-feeder.json');out=feeder(old)
    assert out.values.current_confirmation_policy=='exact_single_phase'
    assert out.values.calculated_continuous_a=='15' and out.values.calculated_noncontinuous_a=='24.934'
    assert out.feeder_output.values.ordinary_load_floor_a=='43.684' and out.feeder_output.values.post_adjustment_load_requirement_a=='39.934'
    assert out.feeder_output.values.raw_load_handoff_used is False
    old_service=service(fixture('commercial-service.json'))
    assert old_service.values.maximum_load_a=='39.934' and old_service.values.service_post_adjustment_threshold_a=='64'
    with localcontext() as ctx:
        ctx.prec=4;ctx.rounding=ROUND_DOWN
        b=feeder(balanced());s=service(balanced_service())
    assert b.feeder_output.values.ordinary_load_floor_a=='20.729472740119'
    assert b.values.raw_continuous_a==s.values.raw_continuous_load_a


def test_actual_balanced_cli_parent_and_leaf_replay(tmp_path):
    data=balanced();path=tmp_path/'balanced confirmed parent.json';path.write_text(json.dumps(data), encoding="utf-8");before=path.read_bytes()
    def cli(tool,source,name):
        proc=subprocess.run([sys.executable,'-m','ohmni_fieldcraft.cli.main','calculate',tool,'--input',str(source),'--output-directory',str(tmp_path/name)],capture_output=True,text=True,check=True,timeout=15, encoding="utf-8")
        envelope=json.loads(proc.stdout);refs={Path(v).name:Path(v) for v in envelope['artifact_refs']}
        assert json.loads(refs['result.json'].read_text(encoding="utf-8"))==envelope['data']
        assert refs['sheet.md'].read_text(encoding="utf-8")==envelope['data']['markdown']
        return envelope['data']
    parent=cli('commercial-feeder-2023',path,'parent')
    leaf_input=parent['feeder_output']['record']['input_snapshot'];leaf=tmp_path/'raw canonical child.json';leaf.write_text(json.dumps(leaf_input), encoding="utf-8")
    assert cli('feeder-ampacity',leaf,'leaf')==parent['feeder_output']
    assert path.read_bytes()==before



def test_canonical_upward_proposal_is_reviewable_before_parent_confirmation():
    data=balanced();data['calculated_balanced_split_display_and_parent_basis_confirmed']=None
    data['feeder'].update(continuous_load_a='0',noncontinuous_load_a='0')
    preview=feeder(data)
    assert preview.values.calculated_continuous_a=='10.825317547306'
    assert preview.values.calculated_noncontinuous_a=='7.197825805988'
    assert preview.values.feeder_called is False and preview.feeder_output is None
    data['feeder'].update(continuous_load_a=preview.values.calculated_continuous_a,noncontinuous_load_a=preview.values.calculated_noncontinuous_a)
    assert feeder(data).values.feeder_called is False  # Matching alone is not permission/confirmation.
    data['calculated_balanced_split_display_and_parent_basis_confirmed']=True
    assert feeder(data).values.feeder_called is True
