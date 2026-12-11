"""Invented no-table envelope controls and actual registered CLI receipts."""
import json
import subprocess
import sys
from decimal import ROUND_DOWN, localcontext
from pathlib import Path

import pytest

from ohmni_fieldcraft.calculations.feeder_protection import EXCLUDED, REQUIRED
from ohmni_fieldcraft.contracts.feeder_protection import FeederProtectionInput
from ohmni_fieldcraft.services.feeder_protection import feeder_protection

ROOT=Path(__file__).resolve().parents[2]


def example():
    return json.loads((ROOT/'examples/calculations/feeder-protection.json').read_text(encoding="utf-8"))


def run(data):
    return feeder_protection(FeederProtectionInput.model_validate(data))


def held(data):
    out=run(data)
    assert out.values.disposition=='withheld_unsupported_or_unknown'
    assert out.values.ordinary_load_minimum_device_rating_a is None
    assert out.values.direct_conductor_protection_upper_a is None
    assert out.values.candidate_within_strict_envelope is None
    return out


def test_independent_load_and_conductor_envelope_math_and_identity():
    out=run(example());v=out.values
    assert v.ordinary_load_minimum_device_rating_a=='32.5'
    assert v.direct_conductor_protection_upper_a=='55'
    assert v.candidate_within_strict_envelope is True
    assert v.automatic_device_selected is False and v.next_standard_size_rule_applied is False
    assert v.shortcircuit_interrupting_performance_verified is False and v.installation_approved is False
    assert out.record.input_sha256 in out.markdown and out.record.reference_sha256 in out.markdown
    assert '32.5 <= supplied 53 <= 55' in out.markdown


@pytest.mark.parametrize('candidate,below,above,within',[('32.499999999999',True,False,False),('32.5',False,False,True),('55',False,False,True),('55.000000000001',False,True,False)])
def test_exact_candidate_boundaries(candidate,below,above,within):
    data=example();data['candidate_rating_a']=candidate;v=run(data).values
    assert (v.candidate_below_load_minimum,v.candidate_above_direct_conductor_upper,v.candidate_within_strict_envelope)==(below,above,within)


def test_conductor_base_and_adjusted_each_limit_upper_independently():
    data=example();data['feeder_basis']['supplied_31014_ampacity_a']='40'
    out=run(data);assert out.values.direct_conductor_protection_upper_a=='40' and out.values.candidate_within_strict_envelope is False
    data['feeder_basis'].update(supplied_31014_ampacity_a='70',supplied_adjusted_ampacity_a='30')
    assert run(data).values.direct_conductor_protection_upper_a=='30'


@pytest.mark.parametrize('field',REQUIRED)
@pytest.mark.parametrize('state',[False,None])
def test_unconfirmed_candidate_device_conductor_and_fault_scope_hold_every_result(field,state):
    data=example();data[field]=state;held(data)


@pytest.mark.parametrize('field',EXCLUDED)
@pytest.mark.parametrize('state',[True,None])
def test_next_size_or_special_unknown_does_not_become_direct_pass(field,state):
    data=example();data[field]=state;held(data)


@pytest.mark.parametrize('field,state',[('load_basis_confirmed',False),('load_basis_confirmed',None),('article220_calculated_loads_confirmed',False),('article220_calculated_loads_confirmed',None),('special_load_rule',True),('special_load_rule',None),('loads_not_already_continuous_factored_confirmed',None),('rely_on_100_percent_exception',True),('rely_on_pressure_connector_exception',True),('parallel_conductors_present',True)])
def test_relevant_existing_feeder_source_and_exception_gates_propagate(field,state):
    data=example();data['feeder_basis'][field]=state;held(data)


def test_zero_continuous_case_and_range_endpoint():
    data=example();data['feeder_basis'].update(continuous_load_a='0',noncontinuous_load_a='20')
    assert run(data).values.ordinary_load_minimum_device_rating_a=='20'
    data.update(candidate_rating_a='800');data['feeder_basis'].update(supplied_31014_ampacity_a='800',supplied_adjusted_ampacity_a='800')
    assert run(data).values.candidate_within_strict_envelope is True
    data['candidate_rating_a']='800.000000000001';held(data)


def test_closed_strict_window_is_numeric_failure_not_claim_no_exception_exists():
    data=example();data['feeder_basis']['supplied_adjusted_ampacity_a']='30'
    out=run(data)
    assert out.values.ordinary_load_minimum_device_rating_a=='32.5' and out.values.direct_conductor_protection_upper_a=='30'
    assert out.values.candidate_within_strict_envelope is False
    assert 'does not prove no compliant exceptional method exists' in out.markdown


def test_unrounded_load_lower_and_ampacity_upper_decide_before_display():
    data=example();data.update(candidate_rating_a='20.000000000001')
    data['feeder_basis'].update(continuous_load_a='0.000000000001',noncontinuous_load_a='20')
    out=run(data)
    assert out.values.ordinary_load_minimum_device_rating_a=='20.000000000001'
    assert out.values.candidate_below_load_minimum is True  #Exact lower is20+1.25e-12.
    data=example();data['candidate_rating_a']='55'
    data['feeder_basis'].update(supplied_adjusted_ampacity_a=None,adjustment_base_ampacity_a='55',temperature_correction_factor='1.000000000001',conductor_count_adjustment_factor='0.999999999999',adjustment_factors_source_ref='Invented near-unity numeric boundary factors, not table data')
    out=run(data)
    assert out.values.conductor_adjusted_ampacity_a=='55' and out.values.candidate_above_direct_conductor_upper is True


def test_context_source_safety_and_adoption_are_preserved():
    data=example();hostile='<script>x</script>\n[approve](javascript:bad)';data['candidate_device_rating_source_ref']=hostile
    for adoption in [True,False,None]:
        data['edition_adoption_confirmed']=adoption
        with localcontext() as ctx:
            ctx.prec=4;ctx.rounding=ROUND_DOWN;out=run(data)
        assert out.values.candidate_within_strict_envelope is True
        assert '<script>' not in out.markdown and '[approve](javascript:' not in out.markdown
        assert out.record.input_snapshot['candidate_device_rating_source_ref']==hostile
        assert out.record.engineering_use_approved is False


@pytest.mark.parametrize('is_held',[False,True])
def test_actual_cli_paired_original_and_held_envelope(tmp_path,is_held):
    data=example()
    if is_held:data['next_size_2404b_reliance_requested']=None
    path=tmp_path/'synthetic protection.json';path.write_text(json.dumps(data), encoding="utf-8");before=path.read_bytes()
    cmd=[sys.executable,'-m','ohmni_fieldcraft.cli.main','calculate','feeder-protection-2023','--input',str(path)]
    proc=subprocess.run(cmd+['--output-directory',str(tmp_path/'saved')],capture_output=True,text=True,timeout=15,check=True, encoding="utf-8")
    out=json.loads(proc.stdout);refs={Path(v).name:Path(v) for v in out['artifact_refs']}
    assert json.loads(refs['result.json'].read_text(encoding="utf-8"))==out['data']==run(data).model_dump(mode='json')
    assert refs['sheet.md'].read_text(encoding="utf-8")==out['data']['markdown']
    assert json.loads(refs['input.json'].read_text(encoding="utf-8"))==FeederProtectionInput.model_validate(data).model_dump(mode='json')
    assert (out['data']['values']['candidate_within_strict_envelope'] is None) is is_held
    assert path.read_bytes()==before
