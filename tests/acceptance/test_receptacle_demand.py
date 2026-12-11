"""Invented non-table tier controls and real consumer-boundary checks."""
import json
import subprocess
import sys
from decimal import ROUND_DOWN, localcontext
from fractions import Fraction
from pathlib import Path

import pytest
from pydantic import ValidationError

from ohmni_fieldcraft.calculations.receptacle_demand import EXCLUDED, REQUIRED
from ohmni_fieldcraft.contracts.receptacle_demand import ReceptacleDemandInput
from ohmni_fieldcraft.services.receptacle_demand import receptacle_demand

ROOT = Path(__file__).resolve().parents[2]


def example():
    return json.loads((ROOT / 'examples/calculations/receptacle-demand.json').read_text(encoding="utf-8"))


def run(data):
    return receptacle_demand(ReceptacleDemandInput.model_validate(data))


@pytest.mark.parametrize('load,first,remainder,expected', [('0','0','0','0'),('1','1','0','0.91'),('7299','7299','0','6642.09'),('7300','7300','0','6643'),('7301','7300','1','6643.47'),('10000','7300','2700','7912')])
def test_independent_breakpoint_zero_and_equality(load, first, remainder, expected):
    data = example(); data['connected_load_va'] = load
    out = run(data)
    assert out.values.first_band_connected_va == first
    assert out.values.remainder_connected_va == remainder
    assert out.values.demand_component_va == expected
    assert out.values.demand_applied_here is True
    assert out.values.continuous_multiplier_applied_here is False
    assert out.values.ready_as_unfactored_ampacity_input is False
    assert out.values.independent_downstream_classification_required is True
    assert out.values.complete_feeder_service_sizing is False


@pytest.mark.parametrize('load', [0,2,23,84,100,113,500])
def test_independent_fraction_oracle_and_changed_private_bands(load):
    data = example();data.update(connected_load_va=str(load),supplied_breakpoint_va='84',supplied_first_band_percent='83',supplied_remainder_percent='29')
    expected = Fraction(min(load,84)*83 + max(load-84,0)*29,100)
    assert Fraction(run(data).values.demand_component_va) == expected


@pytest.mark.parametrize('field', REQUIRED)
@pytest.mark.parametrize('answer', [False,None])
def test_required_unknown_or_false_withholds_all_bands(field, answer):
    data = example();data[field] = answer
    assert_held(data)


@pytest.mark.parametrize('field', EXCLUDED)
@pytest.mark.parametrize('answer', [True,None])
def test_excluded_unknown_or_true_withholds_all_bands(field, answer):
    data = example();data[field] = answer
    assert_held(data)


def assert_held(data):
    out = run(data)
    for field in ['first_band_connected_va','remainder_connected_va','first_band_demand_va','remainder_demand_va','demand_component_va','demand_component_kva']:
        assert getattr(out.values,field) is None
    assert out.values.demand_applied_here is False
    assert out.values.ready_as_unfactored_ampacity_input is False


def test_unselected_path_and_adoption_are_independent():
    data = example();data['ordinary_table_220_47_path_selected'] = False
    assert_held(data)
    for adoption in [True,False,None]:
        data = example();data['edition_adoption_confirmed'] = adoption
        assert run(data).values.demand_component_va == '7912'


@pytest.mark.parametrize('basis', ['220.14(H)','220.14(I)'])
def test_external_connected_basis_and_provenance(basis):
    data = example();data['connected_load_basis'] = basis
    out = run(data)
    assert out.record.input_snapshot == ReceptacleDemandInput.model_validate(data).model_dump(mode="json")
    assert out.record.input_sha256 in out.markdown
    assert out.record.reference_sha256 in out.markdown
    assert 'min(10000, 7300)' in out.markdown
    assert 'max(10000 − 7300, 0)' in out.markdown
    assert 'proposal' in out.markdown and 'not treated as2023 law' in out.markdown
    assert 'WITHHELD' in out.markdown


@pytest.mark.parametrize('field,value', [('connected_load_va','-1'),('supplied_breakpoint_va','0'),('supplied_first_band_percent','101'),('supplied_remainder_percent','-1'),('connected_load_basis','220.14(J)'),('edition','2020'),('first_factor_source_ref','  '),('connected_load_source_ref','')])
def test_invalid_or_unsourced_data(field,value):
    data = example();data[field] = value
    with pytest.raises(ValidationError):run(data)


def test_zero_factors_are_explicit_data_not_defaults():
    data = example();data.update(supplied_first_band_percent='0',supplied_remainder_percent='0')
    assert run(data).values.demand_component_va == '0'
    del data['supplied_first_band_percent']
    with pytest.raises(ValidationError):run(data)


def test_context_and_safe_sheet():
    data = example();data['connected_load_source_ref'] = '<script>x</script>\n# inject'
    with localcontext() as ctx:
        ctx.prec = 3;ctx.rounding = ROUND_DOWN
        out = run(data)
    assert out.values.demand_component_va == '7912'
    assert '<script>' not in out.markdown and '\n# inject' not in out.markdown
    assert 'HALF_EVEN' in out.record.precision


@pytest.mark.parametrize('held', [False,True])
def test_actual_cli_and_paired_results(tmp_path,held):
    data=example()
    if held:data['noncontinuous_load_independently_confirmed']=None
    path=tmp_path/'invented component.json';path.write_text(json.dumps(data), encoding="utf-8");before=path.read_bytes()
    command=[sys.executable,'-m','ohmni_fieldcraft.cli.main','calculate','receptacle-demand-2023','--input',str(path)]
    proc=subprocess.run(command+['--output-directory',str(tmp_path/'outputs')],capture_output=True,text=True,timeout=15,check=True, encoding="utf-8")
    envelope=json.loads(proc.stdout);refs={Path(v).name:Path(v) for v in envelope['artifact_refs']}
    assert json.loads(refs['result.json'].read_text(encoding="utf-8"))==envelope['data']==run(data).model_dump(mode='json')
    assert json.loads(refs['input.json'].read_text(encoding="utf-8"))==ReceptacleDemandInput.model_validate(data).model_dump(mode='json')
    assert refs['sheet.md'].read_text(encoding="utf-8")==envelope['data']['markdown']
    markdown=subprocess.run(command+['--format','markdown'],capture_output=True,text=True,timeout=15,check=True, encoding="utf-8")
    assert markdown.stdout==envelope['data']['markdown']+'\n'
    assert path.read_bytes()==before
    assert envelope['data']['values']['ready_as_unfactored_ampacity_input'] is False


def test_repeat_demand_and_unclassified_ampacity_handoffs_are_held():
    from copy import deepcopy

    from ohmni_fieldcraft.services.tools import TOOLS
    from ohmni_fieldcraft.services.tools import run as run_tool

    component = run(example())
    repeat = example()
    repeat.update(connected_load_va=component.values.demand_component_va, loads_not_previously_demand_factored_confirmed=False)
    assert_held(repeat)
    power = run_tool('electrical-power', {'system':'single_phase','voltage_basis':'across_single_phase_load', 'voltage_v':'240','basis':'apparent_power_kva','value':component.values.demand_component_kva,'scenario_id':'synthetic negative handoff control','source_refs':['Demanded component; no independent current/classification handoff established']})
    for tool in ['branch-ampacity-2023','feeder-ampacity']:
        for confirmation in [False,None]:
            data = deepcopy(TOOLS[tool].example)
            data.update(continuous_load_a=power.data['values']['current_a'],noncontinuous_load_a='0',loads_not_already_continuous_factored_confirmed=confirmation,load_source_ref='Negative control: no independent applicable split/classification; demand history must not be erased')
            out=run_tool(tool,data)
            assert out.data['values']['adjusted_ampacity_below_requirement'] is None



def yoke_example():
    return json.loads((ROOT / 'examples/calculations/receptacle-yoke-demand.json').read_text(encoding="utf-8"))


@pytest.mark.parametrize('count,connected,demand', [(0,'0','0'),(1,'137','124.67'),(50,'6850','6233.5'),(100,'13700','9651')])
def test_yoke_canonical_connected_load_then_existing_bands(count, connected, demand):
    data=yoke_example();data['ordinary_single_duplex_yoke_count']=count
    out=run(data)
    assert out.values.connected_load_va_used==connected
    assert out.values.connected_load_calculated_from_yokes is True
    assert out.values.demand_component_va==demand
    assert f'{count} ordinary single/duplex yokes × 137 VA/yoke = {connected} VA' in out.markdown
    external=example();external['connected_load_va']=connected
    assert run(external).values.demand_component_va==demand


@pytest.mark.parametrize('count,expected', [(99,'6576.57'),(100,'6643'),(101,'6677.31')])
def test_yoke_count_crosses_exact_private_breakpoint(count,expected):
    data=yoke_example();data.update(ordinary_single_duplex_yoke_count=count,supplied_va_per_yoke='73')
    assert run(data).values.demand_component_va==expected


@pytest.mark.parametrize('field,answers', [('ordinary_single_duplex_inventory_confirmed',[False,None]),('supplied_per_yoke_2023_value_and_applicability_confirmed',[False,None]),('special_or_multi_receptacle_equipment_present',[True,None]),('fixed_multioutlet_assemblies_present',[True,None])])
def test_yoke_unknown_or_unsupported_holds_connected_and_demand(field, answers):
    for answer in answers:
        data=yoke_example();data[field]=answer
        assert_held(data)
        assert run(data).values.connected_load_va_used is None


@pytest.mark.parametrize('field,value', [('connected_load_va','6850'),('connected_load_basis','220.14(H)'),('ordinary_single_duplex_yoke_count',True),('ordinary_single_duplex_yoke_count',-1),('supplied_va_per_yoke','0'),('per_yoke_value_source_ref',' ')])
def test_invalid_yoke_mode_cannot_use_stale_supplied_load(field,value):
    data=yoke_example();data[field]=value
    with pytest.raises(ValidationError):run(data)


@pytest.mark.parametrize('field', ['ordinary_single_duplex_yoke_count','supplied_va_per_yoke','per_yoke_value_source_ref'])
def test_yoke_required_private_inputs_never_default(field):
    data=yoke_example();del data[field]
    with pytest.raises(ValidationError):run(data)


def test_legacy_external_api_keeps_its_numbers_and_rejects_ignored_yoke_data():
    data=example()
    assert 'connected_load_mode' not in data
    assert run(data).values.demand_component_va=='7912'
    assert run(data).values.connected_load_calculated_from_yokes is False
    data['ordinary_single_duplex_yoke_count']=1
    with pytest.raises(ValidationError):run(data)


def test_yoke_cli_original_what_if_and_held_scope(tmp_path):
    for count,hold,expected in [(100,False,'9651'),(50,False,'6233.5'),(100,True,None)]:
        data=yoke_example();data['ordinary_single_duplex_yoke_count']=count
        if hold:data['office_building_scope_present']=True
        path=tmp_path/f'input-{count}-{hold}.json';path.write_text(json.dumps(data), encoding="utf-8");before=path.read_bytes()
        proc=subprocess.run([sys.executable,'-m','ohmni_fieldcraft.cli.main','calculate','receptacle-demand-2023','--input',str(path),'--output-directory',str(tmp_path/'saved')],capture_output=True,text=True,timeout=15,check=True, encoding="utf-8")
        out=json.loads(proc.stdout);refs={Path(v).name:Path(v) for v in out['artifact_refs']}
        assert out['data']['values']['demand_component_va']==expected
        assert json.loads(refs['result.json'].read_text(encoding="utf-8"))==out['data']
        assert json.loads(refs['input.json'].read_text(encoding="utf-8"))==ReceptacleDemandInput.model_validate(data).model_dump(mode='json')
        assert refs['sheet.md'].read_text(encoding="utf-8")==out['data']['markdown']
        assert path.read_bytes()==before


def office_example():
    return json.loads((ROOT / 'examples/calculations/office-receptacle-demand.json').read_text(encoding="utf-8"))


@pytest.mark.parametrize('count,bands,final,basis',[(0,'0','8500','area_floor'),(50,'6233.5','8500','area_floor'),(100,'9651','9651','band_demand')])
def test_office_independent_greater_of_after_demand(count,bands,final,basis):
    data=office_example();data['ordinary_single_duplex_yoke_count']=count
    out=run(data)
    assert out.values.band_demand_before_office_floor_va==bands
    assert out.values.office_area_floor_va=='8500'
    assert out.values.demand_component_va==final
    assert out.values.office_controlling_basis==basis
    assert out.values.continuous_multiplier_applied_here is False
    assert out.values.ready_as_unfactored_ampacity_input is False
    assert 'The area floor receives no demand or continuous multiplier' in out.markdown
    # Wrongly demanding the floor would give7207; it must remain8500.
    if count==50:assert out.values.demand_component_va!='7207'


def test_office_equal_and_unrounded_controlling_basis():
    data=example();data.update(office_example())
    # Use the existing supplied-VA mode, separate from ordinary-yoke count mode.
    for key in ['ordinary_single_duplex_yoke_count','supplied_va_per_yoke','per_yoke_value_source_ref','ordinary_single_duplex_inventory_confirmed','supplied_per_yoke_2023_value_and_applicability_confirmed','special_or_multi_receptacle_equipment_present','fixed_multioutlet_assemblies_present']:
        data.pop(key,None)
    data.update(connected_load_mode='supplied_connected_va',connected_load_va='200',supplied_first_band_percent='85',office_floor_area_ft2='100')
    equal=run(data)
    assert equal.values.office_area_floor_va=='170' and equal.values.demand_component_va=='170'
    assert equal.values.office_controlling_basis=='equal'
    data.update(connected_load_va='1',supplied_first_band_percent='100',office_floor_area_ft2='1.000000000001',supplied_office_floor_va_per_ft2='0.999999999999')
    unrounded=run(data)
    assert unrounded.values.office_area_floor_va=='1'
    assert unrounded.values.band_demand_before_office_floor_va=='1'
    assert unrounded.values.office_controlling_basis=='band_demand'  # Exact floor is1−10^-24.


@pytest.mark.parametrize('field',['whole_office_building_inventory_and_area_confirmed','office_gross_floor_area_2205c_basis_confirmed','supplied_office_2023_floor_rate_applicability_confirmed','office_floor_not_previously_factored_confirmed','office_building_scope_present'])
@pytest.mark.parametrize('answer',[False,None])
def test_office_required_confirmation_holds_entire_component(field,answer):
    data=office_example();data[field]=answer
    assert_held(data)
    assert run(data).values.office_area_floor_va is None
    assert run(data).values.band_demand_before_office_floor_va is None


@pytest.mark.parametrize('field',['mixed_occupancy_or_partial_office_scope_present','continuous_or_mixed_classification_present','specific_equipment_or_other_special_loads_present','alternative_table_or_other_demand_treatment_requested'])
@pytest.mark.parametrize('answer',[True,None])
def test_office_unsupported_or_unknown_withholds_every_comparison(field,answer):
    data=office_example();data[field]=answer
    assert_held(data)
    assert run(data).values.office_controlling_basis is None


@pytest.mark.parametrize('change',['missing_rate','missing_source','zero_area','wrong_H_basis','unused_floor_on_nonoffice'])
def test_office_invalid_or_stale_mode_data(change):
    data=office_example()
    if change=='missing_rate':del data['supplied_office_floor_va_per_ft2']
    if change=='missing_source':del data['office_floor_unit_source_ref']
    if change=='zero_area':data['office_floor_area_ft2']='0'
    if change=='wrong_H_basis':data['connected_load_basis']='220.14(H)'
    if change=='unused_floor_on_nonoffice':data['occupancy_path']='nonoffice'
    with pytest.raises(ValidationError):run(data)


def test_office_cli_floor_control_what_if_inventory_control_and_paired_receipts(tmp_path):
    for count,expected in [(50,'8500'),(100,'9651')]:
        data=office_example();data['ordinary_single_duplex_yoke_count']=count
        path=tmp_path/f'office-{count}.json';path.write_text(json.dumps(data), encoding="utf-8");before=path.read_bytes()
        command=[sys.executable,'-m','ohmni_fieldcraft.cli.main','calculate','receptacle-demand-2023','--input',str(path)]
        proc=subprocess.run(command+['--output-directory',str(tmp_path/'saved')],capture_output=True,text=True,check=True,timeout=15, encoding="utf-8")
        out=json.loads(proc.stdout);refs={Path(v).name:Path(v) for v in out['artifact_refs']}
        assert out['data']['values']['demand_component_va']==expected
        assert json.loads(refs['result.json'].read_text(encoding="utf-8"))==out['data']==run(data).model_dump(mode='json')
        assert json.loads(refs['input.json'].read_text(encoding="utf-8"))==ReceptacleDemandInput.model_validate(data).model_dump(mode='json')
        assert refs['sheet.md'].read_text(encoding="utf-8")==out['data']['markdown']
        assert out['data']['record']['input_sha256'] in refs['sheet.md'].read_text(encoding="utf-8")
        assert out['data']['values']['ready_as_unfactored_ampacity_input'] is False
        assert path.read_bytes()==before
