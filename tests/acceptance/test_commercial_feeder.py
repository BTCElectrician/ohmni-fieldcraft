"""Actual consumer acceptance with invented non-table values and executable negative controls."""
import json
import subprocess
import sys
from decimal import ROUND_DOWN, localcontext
from pathlib import Path
from unittest.mock import patch

import pytest

from ohmni_fieldcraft.contracts.commercial_feeder import CommercialFeederInput
from ohmni_fieldcraft.services.commercial_feeder import commercial_feeder

ROOT=Path(__file__).resolve().parents[2]


def example():
    return json.loads((ROOT/'examples/calculations/commercial-feeder.json').read_text(encoding="utf-8"))


def run(data):
    return commercial_feeder(CommercialFeederInput.model_validate(data))


def test_actual_consumer_and_independent_expected_math():
    out=run(example())
    assert out.values.minimum_lighting_gate_va=='2700'  # Source minimum before invented demand.
    assert out.values.actual_unfactored_lighting_va=='3600'  #15A×240V, not a reversed minimum.
    assert out.values.calculated_continuous_a=='15'
    assert out.values.calculated_noncontinuous_a=='24.934'  #48×137×.91/240; floor1700 is lower.
    assert out.values.feeder_called is True
    assert out.feeder_output.values.ordinary_load_floor_a=='43.684'  #1.25×15+24.934.
    assert out.feeder_output.values.post_adjustment_load_requirement_a=='39.934'
    assert out.feeder_output.values.adjusted_ampacity_below_requirement is False
    assert out.record.input_sha256 in out.markdown and out.record.reference_sha256 in out.markdown
    assert out.values.installation_approved is False and out.values.service_sizing_determined is False
    assert out.record.input_snapshot==CommercialFeederInput.model_validate(example()).model_dump(mode='json')


def assert_no_feeder(data):
    with patch('ohmni_fieldcraft.services.commercial_feeder.feeder_ampacity',side_effect=AssertionError('consumer must not be called')):
        out=run(data)
    assert out.values.feeder_called is False and out.feeder_output is None
    assert out.values.disposition=='withheld_handoff' and out.values.reasons
    return out


@pytest.mark.parametrize('field',['same_single_phase_ac_voltage_scope_confirmed','all_served_lighting_receptacles_and_other_loads_accounted_for_confirmed','lighting_and_receptacles_same_whole_office_scope_confirmed','actual_driver_ratings_and_classification_confirmed','all_actual_luminaires_and_drivers_accounted_for_confirmed','actual_lighting_current_not_continuous_factored_confirmed','receptacle_component_as_noncontinuous_maximum_load_confirmed'])
@pytest.mark.parametrize('state',[False,None])
def test_each_critical_source_scope_treatment_gate_is_executable(field,state):
    data=example();data[field]=state;assert_no_feeder(data)


def test_missing_load_inventory_and_actual_below_minimum_never_reach_consumer():
    data=example();data['served_load_inventory'].pop(0);assert_no_feeder(data)
    data=example();data['actual_lighting_current_a']='8';data['feeder']['continuous_load_a']='8'
    out=assert_no_feeder(data)
    assert out.values.actual_lighting_meets_strict_minimum_gate is False
    assert out.values.actual_unfactored_lighting_va=='1920'


@pytest.mark.parametrize('category',['hvac','motors','space_heating','water_heating','commercial_kitchen','evse','sign_show_window_track'])
@pytest.mark.parametrize('status',['ordinary_sourced_load','unknown_or_special'])
def test_every_served_or_unknown_special_category_holds(category,status):
    data=example();next(row for row in data['served_load_inventory'] if row['category']==category)['status']=status
    assert_no_feeder(data)


def test_unknown_classification_stale_split_and_uncertain_feeder_treatment_hold():
    data=example();data['actual_lighting_classification']='unknown';assert_no_feeder(data)
    data=example();data['feeder']['noncontinuous_load_a']='24.9';assert_no_feeder(data)
    data=example();data['feeder']['loads_not_already_continuous_factored_confirmed']=None;assert_no_feeder(data)
    data=example();data['office_receptacles']['noncontinuous_load_independently_confirmed']=None;assert_no_feeder(data)


def ordinary_load(data,classification='continuous'):
    data['other_ordinary_loads']=[{'load_id':'ordinary-1','current_a':'2.5','classification':classification,'current_and_classification_source_ref':'Invented ordinary equipment2.5A at same voltage; independent class','demand_treatment_source_ref':'Externally established ordinary Article220 current; no further factor applied here','ordinary_article220_current_basis_confirmed':True,'demand_treatment_established_confirmed':True,'already_continuous_factored':False,'special_load_rule_applies':False}]
    row=next(row for row in data['served_load_inventory'] if row['category']=='other_ordinary_equipment')
    row.update(status='ordinary_sourced_load',other_load_ids=['ordinary-1'])


@pytest.mark.parametrize('classification,continuous,noncontinuous,floor',[('continuous','17.5','24.934','46.809'),('noncontinuous','15','27.434','46.184')])
def test_separately_sourced_ordinary_load_is_classified_once(classification,continuous,noncontinuous,floor):
    data=example();ordinary_load(data,classification)
    data['feeder'].update(continuous_load_a=continuous,noncontinuous_load_a=noncontinuous)
    out=run(data)
    assert out.values.feeder_called is True
    assert out.feeder_output.values.ordinary_load_floor_a==floor


@pytest.mark.parametrize('field,state',[('classification','unknown'),('ordinary_article220_current_basis_confirmed',None),('demand_treatment_established_confirmed',False),('already_continuous_factored',True),('special_load_rule_applies',True)])
def test_unestablished_or_factored_other_equipment_is_held(field,state):
    data=example();ordinary_load(data);data['other_ordinary_loads'][0][field]=state;assert_no_feeder(data)


def test_other_load_inventory_has_no_unlinked_or_duplicate_rows():
    data=example();ordinary_load(data)
    next(row for row in data['served_load_inventory'] if row['category']=='other_ordinary_equipment')['other_load_ids']=[]
    assert_no_feeder(data)
    data=example();ordinary_load(data)
    next(row for row in data['served_load_inventory'] if row['category']=='other_ordinary_equipment')['other_load_ids']=['ordinary-1','ordinary-1']
    assert_no_feeder(data)


def test_area_voltage_or_nested_component_mismatch_holds():
    data=example();data['minimum_lighting']['floor_area_ft2']='1001';assert_no_feeder(data)
    data=example();data['feeder']['nominal_voltage_v']='120';assert_no_feeder(data)
    data=example();data['minimum_lighting']['source_values_and_footnotes_confirmed']=None;assert_no_feeder(data)


def test_no_display_rounding_can_make_minimum_gate_pass_or_splits_match():
    data=example()
    data['minimum_lighting'].update(floor_area_ft2='0.000000000001',supplied_unit_load_va_per_ft2='0.1')
    data['office_receptacles']['office_floor_area_ft2']='0.000000000001'
    data['actual_lighting_current_a']='0';data['feeder']['continuous_load_a']='0'
    out=assert_no_feeder(data)
    assert out.values.actual_unfactored_lighting_va==out.values.minimum_lighting_gate_va=='0'
    assert out.values.actual_lighting_meets_strict_minimum_gate is False  #Unrounded1e-13 minimum is positive.
    data['actual_lighting_current_a']='15';data['feeder']['continuous_load_a']='15'
    data['office_receptacles']['ordinary_single_duplex_yoke_count']=0
    data['feeder']['noncontinuous_load_a']='0'
    out=assert_no_feeder(data)
    assert out.values.calculated_noncontinuous_a=='0' and out.values.exact_confirmed_split_matches is False


def test_context_and_hostile_source_are_safe_without_changing_inputs():
    data=example();hostile='<script>bad</script>\n[approve](javascript:bad)'
    data['actual_driver_luminaire_current_and_classification_source_ref']=hostile
    with localcontext() as ctx:
        ctx.prec=4;ctx.rounding=ROUND_DOWN
        out=run(data)
    assert out.values.feeder_called is True
    assert out.feeder_output.values.ordinary_load_floor_a=='43.684'
    assert '<script>' not in out.markdown and '[approve](javascript:' not in out.markdown
    assert out.record.input_snapshot['actual_driver_luminaire_current_and_classification_source_ref']==hostile


@pytest.mark.parametrize('held',[False,True])
def test_actual_cli_composition_and_saved_canonical_consumer_receipt(tmp_path,held):
    data=example()
    if held:data['served_load_inventory'].pop()
    path=tmp_path/'confirmed synthetic office.json';path.write_text(json.dumps(data), encoding="utf-8");before=path.read_bytes()
    command=[sys.executable,'-m','ohmni_fieldcraft.cli.main','calculate','commercial-feeder-2023','--input',str(path)]
    proc=subprocess.run(command+['--output-directory',str(tmp_path/'saved')],capture_output=True,text=True,check=True,timeout=15, encoding="utf-8")
    envelope=json.loads(proc.stdout);refs={Path(v).name:Path(v) for v in envelope['artifact_refs']}
    assert json.loads(refs['result.json'].read_text(encoding="utf-8"))==envelope['data']==run(data).model_dump(mode='json')
    assert refs['sheet.md'].read_text(encoding="utf-8")==envelope['data']['markdown']
    assert json.loads(refs['input.json'].read_text(encoding="utf-8"))==CommercialFeederInput.model_validate(data).model_dump(mode='json')
    assert envelope['data']['values']['feeder_called'] is (not held)
    assert path.read_bytes()==before



@pytest.mark.parametrize('field,state',[
    ('load_basis_confirmed',False),('load_basis_confirmed',None),
    ('article220_calculated_loads_confirmed',False),('article220_calculated_loads_confirmed',None),
    ('special_load_rule',True),('special_load_rule',None),
    ('rely_on_100_percent_exception',True),('rely_on_pressure_connector_exception',True),('rely_on_grounded_conductor_exception',True),
])
def test_shared_load_basis_uncertainty_prevents_even_calling_feeder(field,state):
    data=example();data['feeder'][field]=state
    out=assert_no_feeder(data)
    assert any(field in reason for reason in out.values.reasons)
