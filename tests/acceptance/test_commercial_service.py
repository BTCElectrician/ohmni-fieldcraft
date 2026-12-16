"""Independent service-specific numerical controls, not source table data or installation approval."""
import json
import subprocess
import sys
from decimal import ROUND_DOWN, localcontext
from pathlib import Path
from unittest.mock import patch

import pytest

from ohmni_fieldcraft.contracts.commercial_service import CommercialServiceInput
from ohmni_fieldcraft.documents.electrical import literal, source_reference
from ohmni_fieldcraft.services.commercial_feeder import commercial_feeder
from ohmni_fieldcraft.services.commercial_service import commercial_service

ROOT=Path(__file__).resolve().parents[2]


def example():
    return json.loads((ROOT/'examples/calculations/commercial-service.json').read_text(encoding="utf-8"))


def run(data):
    return commercial_service(CommercialServiceInput.model_validate(data))


def held(data):
    out=run(data)
    assert out.values.disposition=='withheld_scope_or_source'
    assert out.values.maximum_load_a is None
    assert out.values.service_base_below_threshold is None
    assert out.values.service_adjusted_ampacity_a is None
    assert out.values.supplied_ratings_numerically_adequate is None
    return out


def test_service_load_specific_minimum_and_separate_equipment_capacities():
    out=run(example());v=out.values
    assert v.maximum_load_a=='39.934' and v.maximum_load_kva=='9.58416'
    assert v.ordinary_continuous_load_floor_a=='43.684'
    assert v.service_pre_correction_threshold_a==v.service_post_adjustment_threshold_a=='64'  #Invented minimum, not actual source data.
    assert v.service_adjusted_ampacity_a=='64.8'  #Invented90×.9×.8.
    assert v.limiting_supplied_equipment_rating_a=='80' and v.limiting_supplied_equipment_rating_kva=='19.2'
    assert v.supplied_ratings_numerically_adequate is True
    assert v.separate_feeder_conductor_pass_required is False
    assert v.utility_deliverable_capacity_verified is False
    assert v.protection_grounding_or_installation_approved is False
    assert out.record.input_sha256 in out.markdown and out.record.reference_sha256 in out.markdown


def test_service_indexes_the_load_basis_sources_used_in_its_handoff():
    data=example();load=data['established_office_loads']
    out=run(data);sources=out.record.source_refs
    expected=[load['voltage_and_same_single_phase_ac_scope_source_ref'],
              load['actual_driver_luminaire_current_and_classification_source_ref'],
              load['minimum_lighting']['unit_load_source_ref'],
              load['office_receptacles']['office_floor_unit_source_ref'],
              load['feeder']['article220_calculation_source_ref']]
    assert all(source in sources and source_reference(source) in out.markdown for source in expected)
    assert load['feeder']['ampacity_source_ref'] not in sources  # Feeder candidate is not used by this service study.
    assert out.record.method_id.endswith('.v5')
    assert out.markdown.index(f"Scenario: {literal(data['scenario_id'])}.") < out.markdown.index('## Outcome')
    load['balanced_voltage_and_component_balance_source_ref']='Conflicting authored balanced-voltage source'
    held_output=held(data)
    assert load['balanced_voltage_and_component_balance_source_ref'] in held_output.record.source_refs
    assert load['voltage_and_same_single_phase_ac_scope_source_ref'] in held_output.record.source_refs


def test_feeder_candidate_failure_neither_limits_nor_invokes_service_candidate():
    data=example();data['established_office_loads']['feeder'].update(supplied_31014_ampacity_a='1',supplied_adjusted_ampacity_a='1')
    failed= commercial_feeder(CommercialServiceInput.model_validate(data).established_office_loads)
    assert failed.feeder_output.values.adjusted_ampacity_below_requirement is True
    with patch('ohmni_fieldcraft.services.commercial_feeder.feeder_ampacity',side_effect=AssertionError('service must not call feeder comparison')):
        assert run(data).values.supplied_ratings_numerically_adequate is True


@pytest.mark.parametrize('field',['whole_service_inventory_and_classified_load_basis_confirmed','one_same_voltage_single_phase_ac_office_service_confirmed','non_dwelling_more_than_two_circuits_category_confirmed','selected_2023_service_minimum_confirmed','same_service_conductor_and_adjustment_scope_confirmed','service_terminal_basis_11014c_confirmed','equipment_rating_voltage_and_ordinary_use_confirmed'])
@pytest.mark.parametrize('state',[False,None])
def test_service_required_confirmation_holds_entire_result(field,state):
    data=example();data[field]=state;held(data)


@pytest.mark.parametrize('field',['parallel_service_conductors_present','grounded_conductor_sizing_requested','multiple_disconnects_or_special_service_systems_present','busway_or_other_unmodeled_capacity_basis_present'])
@pytest.mark.parametrize('state',[True,None])
def test_service_special_or_unknown_cases_are_held(field,state):
    data=example();data[field]=state;held(data)


@pytest.mark.parametrize('field',['rely_on_grounded_conductor_exception','rely_on_100_percent_assembly_exception'])
def test_service_exception_reliance_not_assumed(field):
    data=example();data[field]=True;held(data)
    data[field]=None
    assert run(data).values.supplied_ratings_numerically_adequate is True  #Unused exception eligibility removes nothing.


@pytest.mark.parametrize('count',[0,1,2])
def test_other_disconnect_categories_are_not_misclassified(count):
    data=example();data['branch_circuit_count']=count;held(data)


def test_complete_service_inventory_is_independent_and_load_gates_remain_executable():
    data=example();data['whole_service_inventory'].pop();held(data)
    data=example();data['whole_service_inventory'][0]['status']='unknown_or_special';held(data)
    data=example();data['established_office_loads']['actual_lighting_current_a']='8';data['established_office_loads']['feeder']['continuous_load_a']='8';held(data)
    data=example();data['established_office_loads']['actual_lighting_current_not_continuous_factored_confirmed']=None;held(data)


def test_independent_inventory_load_order_does_not_change_service_result():
    data=example();loads=data['established_office_loads']
    loads['feeder']['noncontinuous_load_a']='27.934'
    loads['other_ordinary_loads']=[{'load_id':identifier,'current_a':current,'classification':'noncontinuous',
        'current_and_classification_source_ref':'Authored ordinary load','demand_treatment_source_ref':'Authored established demand',
        'ordinary_article220_current_basis_confirmed':True,'demand_treatment_established_confirmed':True,
        'already_continuous_factored':False,'special_load_rule_applies':False} for identifier,current in [('one','1'),('two','2')]]
    for inventory in (loads['served_load_inventory'],data['whole_service_inventory']):
        row=next(item for item in inventory if item['category']=='other_ordinary_equipment')
        row.update(status='ordinary_sourced_load',other_load_ids=['one','two'])
    expected=run(data).values
    assert expected.supplied_ratings_numerically_adequate is True
    service_row=data['whole_service_inventory'][-1]
    service_row['other_load_ids'].reverse()
    assert run(data).values == expected
    service_row['other_load_ids']=['one','one']
    held(data)  # Duplicate or missing IDs still differ; sorting does not erase multiplicity.
    load_row=next(item for item in loads['served_load_inventory'] if item['category']=='other_ordinary_equipment')
    load_row['other_load_ids']=['one','one']
    held(data)  # Matching duplicates still fail the independently declared load-row gate.
    service_row['other_load_ids']=load_row['other_load_ids']=['one']
    held(data)  # Matching omissions also cannot erase the second declared load.


@pytest.mark.parametrize('factored', [True, None])
def test_service_does_not_reuse_an_already_factored_or_unknown_ordinary_load(factored):
    data=example();loads=data['established_office_loads']
    loads['other_ordinary_loads']=[{'load_id':'other','current_a':'2.5','classification':'continuous',
        'current_and_classification_source_ref':'Authored load','demand_treatment_source_ref':'Authored demand treatment',
        'ordinary_article220_current_basis_confirmed':True,'demand_treatment_established_confirmed':True,
        'already_continuous_factored':factored,'special_load_rule_applies':False}]
    loads['feeder']['continuous_load_a']='17.5'
    for inventory in (loads['served_load_inventory'],data['whole_service_inventory']):
        row=next(item for item in inventory if item['category']=='other_ordinary_equipment')
        row.update(status='ordinary_sourced_load',other_load_ids=['other'])
    assert any('prior continuous factor' in reason for reason in held(data).values.reasons)
    loads['other_ordinary_loads'][0]['already_continuous_factored']=False
    assert run(data).values.supplied_ratings_numerically_adequate is True


@pytest.mark.parametrize('field',['supplied_service_conductor_base_ampacity_a','supplied_disconnect_rating_a','supplied_bus_rating_a'])
def test_each_supplied_service_rating_has_its_own_boundary(field):
    data=example();data[field]='64'
    assert run(data).values.supplied_ratings_numerically_adequate is True
    data[field]='63.999999999999'
    assert run(data).values.supplied_ratings_numerically_adequate is False


def test_service_adjusted_boundary_and_unrounded_near_unity_factor_control():
    data=example();data.update(service_adjustment_base_ampacity_a='64',service_temperature_factor='1',service_conductor_count_factor='1')
    assert run(data).values.service_adjusted_below_threshold is False
    #Invented non-table near-unity factors give64*(1−10^-24), displayed64 but below64.
    data.update(service_temperature_factor='1.000000000001',service_conductor_count_factor='0.999999999999')
    out=run(data)
    assert out.values.service_adjusted_ampacity_a=='64'
    assert out.values.service_adjusted_below_threshold is True


def test_conflicting_service_minimum_is_withheld_even_when_attested():
    data = example()
    data.update(supplied_23079d_minimum_a="50", supplied_service_conductor_base_ampacity_a="50",
                service_adjustment_base_ampacity_a="50", service_temperature_factor="1",
                service_conductor_count_factor="1", supplied_disconnect_rating_a="50", supplied_bus_rating_a="50")
    for minimum in ("50", "59.999999999999"):
        data["supplied_23079d_minimum_a"] = minimum
        held = run(data)
        assert held.values.disposition == "withheld_scope_or_source"
        assert held.values.supplied_ratings_numerically_adequate is None
        assert "below 60 A" in held.markdown
        assert "230.79(D)" in held.values.reasons[0]
    data["supplied_23079d_minimum_a"] = "60"
    assert run(data).values.supplied_ratings_numerically_adequate is False


def test_ordinary_load_floor_and_maximum_remain_distinct_when_above_supplied_minimum():
    data = example()
    load = data["established_office_loads"]
    load["actual_lighting_current_a"] = "40"
    load["feeder"]["continuous_load_a"] = "40"
    data["supplied_23079d_minimum_a"] = "60"
    out = run(data)
    assert out.values.service_pre_correction_threshold_a == "74.934"
    assert out.values.service_post_adjustment_threshold_a == "64.934"
    assert out.values.conservative_equipment_threshold_a == "74.934"


def test_zero_continuous_case_uses_maximum_requirement_without_invented_multiplier():
    data = example()
    load = data["established_office_loads"]
    load.update(actual_lighting_classification="noncontinuous", actual_lighting_current_a="40")
    load["feeder"].update(continuous_load_a="0", noncontinuous_load_a="64.934")
    data["supplied_23079d_minimum_a"] = "60"
    out = run(data)
    assert out.values.continuous_load_a == "0" and out.values.ordinary_continuous_load_floor_a == "64.934"
    assert out.values.maximum_load_a == "64.934"


def test_service_context_safe_source_identity_and_adoption_are_preserved():
    data=example();hostile='<script>x</script>\n[approve](javascript:bad)';data['service_minimum_source_ref']=hostile
    for adoption in [None,False,True]:
        data['edition_adoption_confirmed']=adoption
        with localcontext() as context:
            context.prec=4;context.rounding=ROUND_DOWN
            out=run(data)
        assert out.values.supplied_ratings_numerically_adequate is True
        assert '<script>' not in out.markdown and '[approve](javascript:' not in out.markdown
        assert out.record.input_snapshot['service_minimum_source_ref']==hostile
        assert out.record.input_snapshot['edition_adoption_confirmed'] is adoption
        assert out.record.engineering_use_approved is False


@pytest.mark.parametrize('held_case',[False,True])
def test_actual_service_cli_and_paired_receipt(tmp_path,held_case):
    data=example()
    if held_case:data['whole_service_inventory'].pop()
    path=tmp_path/'synthetic service.json';path.write_text(json.dumps(data), encoding="utf-8");before=path.read_bytes()
    command=[sys.executable,'-m','ohmni_fieldcraft.cli.main','calculate','commercial-service-2023','--input',str(path)]
    proc=subprocess.run(command+['--output-directory',str(tmp_path/'saved')],capture_output=True,text=True,check=True,timeout=15, encoding="utf-8")
    envelope=json.loads(proc.stdout);refs={Path(v).name:Path(v) for v in envelope['artifact_refs']}
    assert json.loads(refs['result.json'].read_text(encoding="utf-8"))==envelope['data']==run(data).model_dump(mode='json')
    assert json.loads(refs['input.json'].read_text(encoding="utf-8"))==CommercialServiceInput.model_validate(data).model_dump(mode='json')
    assert refs['sheet.md'].read_text(encoding="utf-8")==envelope['data']['markdown']
    assert path.read_bytes()==before



@pytest.mark.parametrize('field,state', [
    ('load_basis_confirmed',False),('load_basis_confirmed',None),
    ('article220_calculated_loads_confirmed',False),('article220_calculated_loads_confirmed',None),
    ('special_load_rule',True),('special_load_rule',None),
    ('rely_on_100_percent_exception',True),('rely_on_pressure_connector_exception',True),('rely_on_grounded_conductor_exception',True),
])
def test_service_propagates_relevant_load_basis_uncertainty_before_any_capacity_result(field,state):
    data=example();data['established_office_loads']['feeder'][field]=state
    out=held(data)
    assert any(field in reason for reason in out.values.reasons)
    assert out.values.load_basis_established is False


@pytest.mark.parametrize('field',['same_conductor_confirmed','adjustment_scope_confirmed'])
@pytest.mark.parametrize('state',[False,None])
def test_separate_feeder_ampacity_confirmation_is_not_a_service_load_prerequisite(field,state):
    data=example();data['established_office_loads']['feeder'][field]=state
    # Feeder candidate's own rating/adjustment confirmations do not define the service load or ratings.
    failed=commercial_feeder(CommercialServiceInput.model_validate(data).established_office_loads)
    assert failed.feeder_output.values.ordinary_path_supported_by_inputs is False
    assert run(data).values.supplied_ratings_numerically_adequate is True


@pytest.mark.parametrize('field',['rely_on_100_percent_exception','rely_on_pressure_connector_exception','rely_on_grounded_conductor_exception'])
def test_unused_exception_eligibility_does_not_remove_ordinary_service_loads(field):
    data=example();data['established_office_loads']['feeder'][field]=None
    out=run(data)
    assert out.values.supplied_ratings_numerically_adequate is True
    assert out.values.ordinary_continuous_load_floor_a=='43.684'


@pytest.mark.parametrize('field,state',[('special_load_rule',True),('special_load_rule',None),('article220_calculated_loads_confirmed',False),('article220_calculated_loads_confirmed',None),('load_basis_confirmed',False),('load_basis_confirmed',None)])
def test_actual_service_cli_withholds_unestablished_load_basis(tmp_path,field,state):
    data=example();data['established_office_loads']['feeder'][field]=state
    path=tmp_path/'load basis negative.json';path.write_text(json.dumps(data), encoding="utf-8");before=path.read_bytes()
    proc=subprocess.run([sys.executable,'-m','ohmni_fieldcraft.cli.main','calculate','commercial-service-2023','--input',str(path),'--output-directory',str(tmp_path/'saved')],capture_output=True,text=True,check=True,timeout=15, encoding="utf-8")
    envelope=json.loads(proc.stdout);v=envelope['data']['values']
    assert v['disposition']=='withheld_scope_or_source' and v['maximum_load_a'] is None
    assert v['supplied_ratings_numerically_adequate'] is None
    refs={Path(value).name:Path(value) for value in envelope['artifact_refs']}
    assert json.loads(refs['result.json'].read_text(encoding="utf-8"))==envelope['data']
    assert refs['sheet.md'].read_text(encoding="utf-8")==envelope['data']['markdown']
    assert path.read_bytes()==before
