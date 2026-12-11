"""Independent area/count checks, source-category controls, geometry reuse and private-value CLI pairing."""

import json
import math
import subprocess
import sys
from decimal import ROUND_DOWN, ROUND_UP, Decimal, localcontext
from fractions import Fraction
from pathlib import Path

import pytest

from ohmni_fieldcraft.calculations.visual import conduit_values
from ohmni_fieldcraft.contracts.conduit_fill_study import ConduitFillStudyInput
from ohmni_fieldcraft.services.conduit_fill_study import conduit_fill_study
from ohmni_fieldcraft.services.tools import run

ROOT = Path(__file__).resolve().parents[2]


def example(**changes):
    request = json.loads((ROOT / "examples/calculations/conduit-fill-study.json").read_text(encoding="utf-8"))
    request.update(changes)
    return request


def comparison(**changes):
    request = example(mode="confirmed_limit_comparison", supplied_fill_percent="4",
                      supplied_limit_category="over_two", selected_limit_lookup_confirmed=True,
                      limit_source_ref="Invented4 percent boundary for arithmetic ONLY; not an actual 2023 Table1 percentage")
    request.update(changes)
    return request


def test_count_and_area_independently_without_shipping_a_reference_percentage():
    result = conduit_fill_study(ConduitFillStudyInput(**example()))
    assert result.values.total_physical_conductor_count == 4
    assert result.values.count_category == "over_two"
    assert Fraction(result.values.fill_percent) == Fraction(4)
    assert float(result.values.occupied_area_in2) == pytest.approx(4 * math.pi * 0.1**2 / 4, abs=0.0000005, rel=0)
    assert float(result.values.raceway_area_in2) == pytest.approx(math.pi / 4, abs=0.0000005, rel=0)
    assert result.values.within_supplied_percentage is None
    assert result.values.supplied_fill_percent is None
    assert result.values.disposition == "category_geometry_study_only"
    assert not result.values.maximum_permitted_count_determined and not result.values.code_compliance_determined
    assert result.record.engineering_use_approved is False
    assert "4 × (0.1 / 1)² × 100" in result.markdown
    assert result.record.input_sha256 in result.markdown and result.record.reference_sha256 in result.markdown


@pytest.mark.parametrize(("ordinary", "ground", "bonding", "category"), [(1, 0, 0, "one"), (1, 1, 0, "two"), (1, 1, 1, "over_two"), (0, 2, 1, "over_two")])
def test_code_category_includes_all_physical_ground_and_bonding_entries(ordinary, ground, bonding, category):
    result = conduit_fill_study(ConduitFillStudyInput(**example(ordinary_insulated_count=ordinary,
                                equipment_grounding_count=ground, bonding_conductor_count=bonding)))
    assert result.values.total_physical_conductor_count == ordinary + ground + bonding
    assert result.values.count_category == category
    assert Fraction(result.values.fill_percent) == Fraction(ordinary + ground + bonding)


@pytest.mark.parametrize(("limit", "within"), [("4", True), ("3.999999999999", False), ("4.000000000001", True)])
def test_invented_non_table_percentage_exact_and_unrounded_boundaries(limit, within):
    result = conduit_fill_study(ConduitFillStudyInput(**comparison(supplied_fill_percent=limit)))
    assert result.values.fill_percent == "4.000000"
    assert result.values.within_supplied_percentage is within
    assert result.values.code_compliance_determined is False
    assert result.values.maximum_permitted_count_determined is False
    assert "not an actual 2023" in result.record.input_snapshot["limit_source_ref"]


def test_canonical_geometry_owner_is_reused_and_context_isolated():
    request = comparison()
    canonical = conduit_values(Decimal(1), [(4, Decimal("0.1"))], Decimal(4))
    expected = conduit_fill_study(ConduitFillStudyInput(**request))
    assert expected.values.fill_percent == canonical["fill_percent"]
    assert expected.values.occupied_area_in2 == canonical["occupied_area_in2"]
    assert expected.values.within_supplied_percentage == canonical["within_supplied_limit"]
    for rounding in [ROUND_DOWN, ROUND_UP]:
        with localcontext() as context:
            context.prec = 4
            context.rounding = rounding
            assert conduit_fill_study(ConduitFillStudyInput(**request)) == expected
            assert context.prec == 4 and context.rounding == rounding


def test_count_category_change_cannot_reuse_previously_confirmed_percentage():
    result = conduit_fill_study(ConduitFillStudyInput(**comparison(ordinary_insulated_count=1)))
    assert result.values.total_physical_conductor_count == 2
    assert result.values.count_category == "two"
    assert result.values.disposition == "withheld_unsupported_or_unknown"
    assert result.values.within_supplied_percentage is None and result.values.fill_percent is None
    assert "rather than reusing" in result.values.reasons[0]


@pytest.mark.parametrize("field", ["cable_or_bundled_assembly_present", "nipple_case_present", "elliptical_or_nonround_present",
                                  "protective_sleeve_only_present", "bare_or_other_special_conductor_rule_present", "other_special_fill_rule_present"])
@pytest.mark.parametrize("state", [True, None])
def test_every_special_or_unknown_condition_withholds_reference_geometry_comparison(field, state):
    result = conduit_fill_study(ConduitFillStudyInput(**comparison(**{field: state})))
    assert result.values.disposition == "withheld_unsupported_or_unknown"
    assert result.values.within_supplied_percentage is None and result.values.fill_percent is None
    assert result.values.reasons


@pytest.mark.parametrize("field", ["complete_raceway_system_confirmed", "all_physical_entries_counted_confirmed",
                                  "identical_round_individual_insulated_conductors_confirmed", "dimensions_source_basis_confirmed"])
@pytest.mark.parametrize("state", [False, None])
def test_unconfirmed_actual_dimensions_or_inventory_do_not_become_complete_results(field, state):
    result = conduit_fill_study(ConduitFillStudyInput(**comparison(**{field: state})))
    assert result.values.within_supplied_percentage is None
    assert result.values.fill_percent is None and result.values.reasons


def test_note7_rounding_is_not_applied_or_confused_with_numeric_area_comparison():
    blocked = conduit_fill_study(ConduitFillStudyInput(**comparison(rely_on_maximum_count_rounding=True)))
    assert blocked.values.within_supplied_percentage is None and blocked.values.reasons
    ordinary = conduit_fill_study(ConduitFillStudyInput(**comparison(supplied_fill_percent="3.999999999999",
                                 rely_on_maximum_count_rounding=None)))
    assert ordinary.values.within_supplied_percentage is False
    assert ordinary.values.code_compliance_determined is False
    assert ordinary.values.maximum_permitted_count_determined is False
    assert "does not establish a code violation" in ordinary.markdown


@pytest.mark.parametrize("state", [False, None])
def test_unconfirmed_private_lookup_withholds_limit_use(state):
    result = conduit_fill_study(ConduitFillStudyInput(**comparison(selected_limit_lookup_confirmed=state)))
    assert result.values.within_supplied_percentage is None and result.values.fill_percent is None


@pytest.mark.parametrize("adoption", [False, None, True])
def test_adoption_is_separate_from_study_arithmetic(adoption):
    result = conduit_fill_study(ConduitFillStudyInput(**comparison(edition_adoption_confirmed=adoption)))
    assert result.values.within_supplied_percentage is True
    assert result.values.disposition == "supplied_percentage_study_only"
    assert result.values.code_compliance_determined is False


@pytest.mark.parametrize(("field", "value"), [
    ("ordinary_insulated_count", True), ("equipment_grounding_count", "1"), ("bonding_conductor_count", -1),
    ("ordinary_insulated_count", 201), ("common_insulated_outer_diameter_in", "0"),
    ("raceway_inner_diameter_in", "1000000"), ("raceway_inner_diameter_in", "0.0000001"),
    ("common_insulated_outer_diameter_in", 0.1), ("reference_edition", "2020"),
    ("inventory_source_ref", " "), ("source_refs", []),
])
def test_invalid_types_dimensions_or_edition_return_no_result(field, value):
    result = run("conduit-fill-2023", example(**{field: value}))
    assert result.status == "invalid_input" and not result.data


def test_empty_inventory_and_unsourced_limit_are_not_inferred():
    assert run("conduit-fill-2023", example(ordinary_insulated_count=0, equipment_grounding_count=0)).status == "invalid_input"
    assert run("conduit-fill-2023", comparison(limit_source_ref=None)).status == "invalid_input"
    assert run("conduit-fill-2023", comparison(supplied_fill_percent="0")).status == "invalid_input"
    assert run("conduit-fill-2023", comparison(supplied_fill_percent="100.000000000001")).status == "invalid_input"


def test_extreme_supported_dimensions_and_inert_labels():
    result = conduit_fill_study(ConduitFillStudyInput(**example(common_insulated_outer_diameter_in="999999.999999", raceway_inner_diameter_in="0.000001")))
    assert Decimal(result.values.fill_percent).is_finite()
    assert result.values.individual_fits_inner_diameter is False
    hostile = '<script>bad</script>\n[approve](javascript:bad)'
    result = conduit_fill_study(ConduitFillStudyInput(**example(raceway_description=hostile,
                                conductor_dimension_source_ref="https://[malformed", source_refs=[hostile])))
    assert "<script>" not in result.markdown and "[approve](javascript:" not in result.markdown
    assert result.record.input_snapshot["raceway_description"] == hostile


def test_cli_category_geometry_and_invented_limit_pairing(tmp_path):
    prefix = [sys.executable, "-m", "ohmni_fieldcraft.cli.main"]
    for name, request in [("geometry", example()), ("invented-limit", comparison())]:
        path = tmp_path / f"{name}.json"
        path.write_text(json.dumps(request), encoding="utf-8")
        before = path.read_bytes()
        command = prefix + ["calculate", "conduit-fill-2023", "--input", str(path)]
        result = subprocess.run(command + ["--output-directory", str(tmp_path / "saved")], capture_output=True, text=True, timeout=15, check=True, encoding="utf-8")
        envelope = json.loads(result.stdout)
        refs = {Path(value).name: Path(value) for value in envelope["artifact_refs"]}
        assert refs["sheet.md"].read_text(encoding="utf-8") == envelope["data"]["markdown"]
        assert json.loads(refs["result.json"].read_text(encoding="utf-8")) == envelope["data"]
        assert run("conduit-fill-2023", json.loads(refs["input.json"].read_text(encoding="utf-8"))).data == envelope["data"]
        sheet = subprocess.run(command + ["--format", "markdown"], capture_output=True, text=True, timeout=15, check=True, encoding="utf-8")
        assert sheet.stdout.rstrip() == envelope["data"]["markdown"].rstrip()
        assert path.read_bytes() == before


def mixed_example(**changes):
    request = json.loads((ROOT / 'examples/calculations/conduit-fill-mixed-study.json').read_text(encoding="utf-8"))
    request.update(changes)
    return request


def mixed_result(data):
    return conduit_fill_study(ConduitFillStudyInput.model_validate(data))


def assert_mixed_held(data):
    result=mixed_result(data)
    assert result.values.fill_percent is None
    assert result.values.occupied_area_in2 is None
    assert result.values.raceway_area_in2 is None
    assert result.values.individual_fits_inner_diameter is None
    assert result.values.within_supplied_percentage is None
    assert result.values.maximum_permitted_count_determined is False
    assert result.values.code_compliance_determined is False


def test_mixed_independent_geometry_and_disjoint_physical_count():
    result=mixed_result(mixed_example())
    assert result.values.total_physical_conductor_count==5
    assert result.values.count_category=='over_two'
    # Independent ratio: (2*(1/5)^2+3*(1/10)^2)*100=11 percent.
    assert Fraction(result.values.fill_percent)==11
    assert float(result.values.occupied_area_in2)==pytest.approx(11*math.pi/400,abs=0.0000005,rel=0)
    assert result.values.within_supplied_percentage is None
    assert '2 × (0.2 / 1)² + 3 × (0.1 / 1)²' in result.markdown
    for group in mixed_example()['conductor_groups']:
        assert group['dimension_source_ref'] in result.record.source_refs
        assert group['dimension_source_ref'] in result.markdown.replace('\\','')
    assert result.record.input_sha256 in result.markdown
    assert result.record.reference_sha256 in result.markdown


@pytest.mark.parametrize('limit,within',[('11',True),('10.999999999999',False),('11.000000000001',True)])
def test_mixed_private_numeric_limit_endpoint(limit,within):
    data=mixed_example(mode='confirmed_limit_comparison',supplied_fill_percent=limit,supplied_limit_category='over_two',selected_limit_lookup_confirmed=True,limit_source_ref='Invented non-table percentage boundary')
    result=mixed_result(data)
    assert result.values.within_supplied_percentage is within
    assert result.values.code_compliance_determined is False


@pytest.mark.parametrize('field',['ordinary_insulated_count','equipment_grounding_count','bonding_conductor_count'])
def test_each_aggregate_must_reconcile_group_inventory(field):
    data=mixed_example();data[field]+=1
    assert_mixed_held(data)


def test_mixed_category_change_invalidates_previous_limit_and_note7_is_held():
    data=mixed_example(mode='confirmed_limit_comparison',supplied_fill_percent='11',supplied_limit_category='over_two',selected_limit_lookup_confirmed=True,limit_source_ref='Invented non-table boundary')
    data['ordinary_insulated_count']=1;data['bonding_conductor_count']=0
    data['conductor_groups'][0]['ordinary_insulated_count']=1
    data['conductor_groups'][1]['ordinary_insulated_count']=0
    data['conductor_groups'][1]['bonding_conductor_count']=0
    assert_mixed_held(data)
    assert mixed_result(data).values.count_category=='two'
    data['supplied_limit_category']='two'
    assert mixed_result(data).values.fill_percent=='5.000000'
    data['rely_on_maximum_count_rounding']=True
    assert_mixed_held(data)


@pytest.mark.parametrize('field',['cable_or_bundled_assembly_present','nipple_case_present','elliptical_or_nonround_present','protective_sleeve_only_present','bare_or_other_special_conductor_rule_present','other_special_fill_rule_present'])
@pytest.mark.parametrize('answer',[True,None])
def test_mixed_preserves_all_special_and_unknown_holds(field,answer):
    data=mixed_example();data[field]=answer
    assert_mixed_held(data)


@pytest.mark.parametrize('answer',[False,None])
def test_each_mixed_source_and_round_inventory_confirmation_required(answer):
    data=mixed_example();data['all_groups_round_individual_insulated_conductors_confirmed']=answer
    assert_mixed_held(data)
    data=mixed_example();data['conductor_groups'][1]['round_insulated_dimension_applicability_confirmed']=answer
    assert_mixed_held(data)


def test_mixed_canonical_geometry_and_context_are_shared_without_rounding_inputs():
    data=mixed_example(mode='confirmed_limit_comparison',supplied_fill_percent='11',supplied_limit_category='over_two',selected_limit_lookup_confirmed=True,limit_source_ref='Invented boundary')
    canonical=conduit_values(Decimal(1),[(2,Decimal('0.2')),(3,Decimal('0.1'))],Decimal(11))
    for rounding in [ROUND_UP,ROUND_DOWN]:
        with localcontext() as ctx:
            ctx.prec=4;ctx.rounding=rounding
            result=mixed_result(data)
            assert result.values.fill_percent==canonical['fill_percent']
            assert result.values.occupied_area_in2==canonical['occupied_area_in2']
            assert result.values.within_supplied_percentage==canonical['within_supplied_limit']
            assert ctx.prec==4 and ctx.rounding==rounding
    data['conductor_groups'].reverse()
    assert mixed_result(data).values.fill_percent==canonical['fill_percent']


@pytest.mark.parametrize('change',['duplicate','empty_group','bad_diameter','missing_source','missing_groups','stale_common','contradictory_identical'])
def test_mixed_invalid_or_unsourced_dimensions_cannot_be_used(change):
    data=mixed_example()
    if change=='duplicate':data['conductor_groups'][1]['group_id']=data['conductor_groups'][0]['group_id']
    if change=='empty_group':
        for field in ['ordinary_insulated_count','equipment_grounding_count','bonding_conductor_count']:data['conductor_groups'][0][field]=0
    if change=='bad_diameter':data['conductor_groups'][0]['insulated_outer_diameter_in']='0'
    if change=='missing_source':del data['conductor_groups'][0]['dimension_source_ref']
    if change=='missing_groups':del data['conductor_groups']
    if change=='stale_common':data['common_insulated_outer_diameter_in']='0.1'
    if change=='contradictory_identical':data['identical_round_individual_insulated_conductors_confirmed']=True
    assert run('conduit-fill-2023',data).status=='invalid_input'


def test_legacy_common_api_same_geometry_and_group_input_not_silently_ignored():
    data=example();assert 'geometry_basis' not in data
    assert mixed_result(data).values.fill_percent=='4.000000'
    data['conductor_groups']=mixed_example()['conductor_groups']
    assert run('conduit-fill-2023',data).status=='invalid_input'


def test_mixed_actual_cli_pair_and_what_if(tmp_path):
    for changed in [False,True]:
        data=mixed_example()
        if changed:
            data['ordinary_insulated_count']=1;data['conductor_groups'].pop(0)
        path=tmp_path/f'mixed-{changed}.json';path.write_text(json.dumps(data), encoding="utf-8");before=path.read_bytes()
        command=[sys.executable,'-m','ohmni_fieldcraft.cli.main','calculate','conduit-fill-2023','--input',str(path)]
        proc=subprocess.run(command+['--output-directory',str(tmp_path/'saved')],capture_output=True,text=True,check=True,timeout=15, encoding="utf-8")
        envelope=json.loads(proc.stdout);refs={Path(v).name:Path(v) for v in envelope['artifact_refs']}
        assert envelope['data']['values']['fill_percent']==('3.000000' if changed else '11.000000')
        assert json.loads(refs['result.json'].read_text(encoding="utf-8"))==envelope['data']
        assert refs['sheet.md'].read_text(encoding="utf-8")==envelope['data']['markdown']
        assert run('conduit-fill-2023',json.loads(refs['input.json'].read_text(encoding="utf-8"))).data==envelope['data']
        assert path.read_bytes()==before



def test_group_count_reconciliation_is_separate_even_when_total_is_unchanged():
    data=mixed_example();data['ordinary_insulated_count']=2;data['equipment_grounding_count']=2
    assert_mixed_held(data)


def test_group_hostile_labels_are_inert_and_source_snapshot_preserved():
    data=mixed_example();hostile='<script>x</script>\n[approve](javascript:bad)'
    data['conductor_groups'][0]['group_id']=hostile
    data['conductor_groups'][0]['dimension_source_ref']=hostile
    result=mixed_result(data)
    assert '<script>' not in result.markdown and '[approve](javascript:' not in result.markdown
    assert result.record.input_snapshot['conductor_groups'][0]['dimension_source_ref']==hostile
