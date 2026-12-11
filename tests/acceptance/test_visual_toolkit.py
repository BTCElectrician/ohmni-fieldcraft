"""Independent arithmetic, source identity, negative cases and printable surface."""

import hashlib
import json
import math
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import date, timedelta
from pathlib import Path

import pytest

from ohmni_fieldcraft.services import visual as visual_service
from ohmni_fieldcraft.services.tools import run

ROOT = Path(__file__).resolve().parents[2]


PINNED_TODAY = '2026-10-13'  # before every local product's review_due


@pytest.fixture(autouse=True)
def pinned_today(monkeypatch):
    """Keep dated product records from expiring the suite on a future calendar day."""
    monkeypatch.setattr(visual_service, 'today', lambda: PINNED_TODAY)


def example(name: str) -> dict:
    return json.loads((ROOT / 'examples/visuals' / f'{name}.json').read_text(encoding='utf-8'))


def visual(kind: str, request: dict):
    return run(kind, request)


@pytest.mark.parametrize(('name', 'kind'), [
    ('building-wire', 'conduit-fill-picture'), ('data-cable', 'conduit-fill-picture'),
    ('rolling-offset', 'rolling-offset'),
])
def test_pre_rendered_sample_matches_checked_python(name, kind):
    rendered = visual(kind, example(name))
    assert rendered.status == 'completed'
    sample = (ROOT / 'examples/visuals' / f'{name}.svg').read_text(encoding='utf-8')
    assert sample.rstrip() == rendered.data['svg'].rstrip()
    lesson = (ROOT / 'examples/visuals' / f'{name}.md').read_text(encoding='utf-8')
    assert lesson == rendered.data['markdown']
    assert '## Work the math' in lesson and '## Try the next one' in lesson
    assert '## Ask for ten practice problems' in lesson
    visible = ' '.join(node.text or '' for node in ET.fromstring(sample).iter()
                       if node.tag.endswith('text'))
    assert 'OHMNI  /  FIELDCRAFT' in visible
    assert 'technical review pending' not in visible.lower()
    assert 'compliance unresolved' not in visible.lower()
    assert rendered.data['evidence']['input_sha256'] in lesson
    assert 'Engineering use is not approved' in lesson
    for key in rendered.data['evidence']['input_snapshot']:
        assert key.replace('_', r'\_') in lesson
    for value in rendered.data['values'].values():
        if isinstance(value, str):
            assert value.replace('.', r'\.').replace('-', r'\-') in lesson


@pytest.mark.parametrize(('name', 'count', 'od'), [
    ('building-wire', 4, .132), ('data-cable', 6, .224),
])
def test_exact_product_geometry_and_evidence(name, count, od):
    result = visual('conduit-fill-picture', example(name))
    assert result.status == 'completed'
    data = result.data
    assert float(data['values']['fill_percent']) == pytest.approx(100 * count * od**2 / .824**2, abs=1e-6)
    assert data['values']['within_supplied_limit'] is None
    assert data['evidence']['engineering_use_approved'] is False
    assert data['evidence']['reference_versions']
    assert len(data['evidence']['input_sha256']) == 64
    assert 'No fill limit has been checked' in data['svg']
    assert 'RACEWAY INSIDE DIAMETER' in data['svg'] and '0.824 in' in data['svg']


def test_count_scaling_limit_boundary_and_source():
    req = example('building-wire')
    first = visual('conduit-fill-picture', req).data['values']['fill_percent']
    req['groups'][0]['count'] = 5
    second = visual('conduit-fill-picture', req).data['values']['fill_percent']
    assert float(second) == pytest.approx(1.25 * float(first), abs=1e-6)
    req['allowed_fill_percent'] = second
    assert visual('conduit-fill-picture', req).status == 'invalid_input'
    req['rule_source_ref'] = 'fictional training limit, not a code claim'
    assert visual('conduit-fill-picture', req).data['values']['within_supplied_limit'] is True
    req['allowed_fill_percent'] = '10'
    assert visual('conduit-fill-picture', req).data['values']['within_supplied_limit'] is False


def test_oversize_single_cable_is_called_out():
    req = example('data-cable')
    req['raceway_inner_diameter_in'] = '0.20'
    data = visual('conduit-fill-picture', req).data
    assert data['values']['individual_fits_inner_diameter'] is False
    assert 'A cable outside diameter is larger' in data['svg']


@pytest.mark.parametrize('change', [
    {'raceway_inner_diameter_in': '0'}, {'raceway_inner_diameter_in': 'NaN'},
    {'groups': [{'label': 'unknown', 'count': 2, 'product_id': 'cat6'}]},
    {'groups': [{'label': 'unknown', 'count': 2, 'diameter_in': '0.2'}]},
    {'groups': [{'label': 'unknown', 'count': 2, 'diameter_in': '0.2', 'product_id': 'x', 'source_ref': 'x'}]},
])
def test_conduit_rejects_ambiguous_or_invalid_inputs(change):
    req = example('data-cable'); req.update(change)
    assert visual('conduit-fill-picture', req).status == 'invalid_input'


def test_due_or_unknown_product_never_gets_a_cached_dimension(monkeypatch):
    req = example('data-cable')
    original_catalog, digest = visual_service.cable_catalog()
    original_catalog['products'][0]['review_due'] = '2000-01-01'
    monkeypatch.setattr(visual_service, 'cable_catalog', lambda: (original_catalog, digest))
    assert visual('conduit-fill-picture', req).status == 'invalid_input'


def test_product_past_its_real_review_due_takes_the_stale_path(monkeypatch):
    catalog, _ = visual_service.cable_catalog()
    product_id = example('data-cable')['groups'][0]['product_id']
    due = next(item['review_due'] for item in catalog['products'] if item['id'] == product_id)
    monkeypatch.setattr(visual_service, 'today', lambda: due)
    assert visual('conduit-fill-picture', example('data-cable')).status == 'completed'
    day_after = (date.fromisoformat(due) + timedelta(days=1)).isoformat()
    monkeypatch.setattr(visual_service, 'today', lambda: day_after)
    stale = visual('conduit-fill-picture', example('data-cable'))
    assert stale.status == 'invalid_input'
    assert 'review due' in stale.errors[0].message and stale.errors[0].next_action


def test_ten_distinct_practice_inputs_use_checked_math():
    observed = set()
    for count in (2, 3, 4, 5, 6, 7, 8):
        req = example('building-wire')
        req['groups'][0]['count'] = count
        result = visual('conduit-fill-picture', req)
        assert result.status == 'completed'
        assert float(result.data['values']['fill_percent']) == pytest.approx(
            100 * count * .132**2 / .824**2, abs=1e-6)
        assert '## Work the math' in result.data['markdown']
        observed.add(('raceway', result.data['values']['fill_percent']))
    for angle in (15, 30, 45):
        req = example('rolling-offset')
        req['bend_angle_deg'] = angle
        result = visual('rolling-offset', req)
        assert result.status == 'completed'
        assert float(result.data['values']['centerline_travel_in']) == pytest.approx(
            5 / math.sin(math.radians(angle)), abs=1e-6)
        assert '## Work the math' in result.data['markdown']
        observed.add(('offset', result.data['values']['centerline_travel_in']))
    assert len(observed) == 10


def test_rolling_345_geometry_and_scaled_case():
    req = example('rolling-offset')
    result = visual('rolling-offset', req)
    assert result.status == 'completed'
    assert result.data['values']['true_offset_in'] == '5.000000'
    assert result.data['values']['centerline_travel_in'] == '10.000000'
    assert all(term in result.data['svg'] for term in ('PLAN', 'ELEVATION', 'ISOMETRIC'))
    viewer = result.data['viewer_html']
    assert viewer.count('<g id="view-') == 8
    assert 'https://' not in viewer and 'fetch(' not in viewer
    req['rise_in'] = '6'; req['lateral_in'] = '8'
    assert result.data['values']['centerline_travel_in'] != visual('rolling-offset', req).data['values']['centerline_travel_in']
    assert visual('rolling-offset', req).data['values']['centerline_travel_in'] == '20.000000'
    req['bend_angle_deg'] = 45
    assert float(visual('rolling-offset', req).data['values']['centerline_travel_in']) == pytest.approx(10 / math.sin(math.pi / 4), abs=1e-6)
    req['bend_angle_deg'] = 37
    assert visual('rolling-offset', req).status == 'invalid_input'


def test_printed_offset_views_follow_zero_axes_and_bend_angle():
    req = example('rolling-offset')

    def route(name):
        svg = visual('rolling-offset', req).data['svg']
        return re.search(rf'id="route-{name}" d="([^"]+)"', svg).group(1)

    both = (route('plan'), route('elevation'))
    req['lateral_in'] = '0'
    assert re.fullmatch(r'M110 484\.0 H255 L[0-9.]+ 484\.0 H705', route('plan'))
    assert route('elevation') != both[1]
    req['lateral_in'] = '4'
    req['rise_in'] = '0'
    assert re.fullmatch(r'M110 620\.0 H255 L[0-9.]+ 620\.0 H705', route('elevation'))
    req['rise_in'] = '3'
    req['bend_angle_deg'] = 45
    assert route('plan') != both[0]


def test_area_diagram_responds_to_raceway_and_oversize():
    req = example('building-wire')
    original = visual('conduit-fill-picture', req).data['svg']
    original_sector = re.search(r'id="area-sector" d="([^"]+)"', original).group(1)
    req['raceway_inner_diameter_in'] = '0.2'
    overfilled = visual('conduit-fill-picture', req).data['svg']
    assert 'CABLE AREA EXCEEDS RACEWAY' in overfilled
    assert '<circle id="area-sector"' in overfilled
    assert original_sector not in overfilled
    req['raceway_inner_diameter_in'] = '0.1'
    assert 'CABLE OD EXCEEDS RACEWAY ID' in visual('conduit-fill-picture', req).data['svg']


def test_many_items_and_long_label_use_exact_count_without_clipping():
    req = example('building-wire')
    req['groups'][0]['count'] = 200
    req['groups'][0]['label'] = 'A very long product description for a printed sheet label'
    result = visual('conduit-fill-picture', req)
    assert '200 ×' in result.data['svg']
    assert req['groups'][0]['label'] not in result.data['svg']
    assert req['groups'][0]['label'] in result.data['markdown']
    assert 'CABLE AREA EXCEEDS RACEWAY' in result.data['svg']


def test_input_hash_reproducibility_and_svg_escaping():
    req = example('building-wire')
    req['raceway_label'] = '<script>alert(1)</script>'
    req['raceway_source_ref'] = '```\n## forged result\n[click](https://invalid.example)'
    first, second = visual('conduit-fill-picture', req), visual('conduit-fill-picture', req)
    assert first.status == second.status == 'completed' and first.data == second.data
    assert '<script>' not in first.data['svg']
    assert '\n## forged result' not in first.data['markdown']
    assert '\n```' not in first.data['markdown']
    snapshot = first.data['evidence']['input_snapshot']
    digest = hashlib.sha256(json.dumps(snapshot, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()
    assert digest == first.data['evidence']['input_sha256']


def test_cli_saves_versioned_packet_without_replacing_it(tmp_path):
    request = ROOT / 'examples/visuals/rolling-offset.json'
    args = [sys.executable, '-m', 'ohmni_fieldcraft.cli.main', 'calculate',
            'rolling-offset', '--input', str(request), '--output-directory', str(tmp_path)]
    first = subprocess.run(args, text=True, capture_output=True, check=False, encoding="utf-8")
    assert first.returncode == 0, first.stderr
    payload = json.loads(first.stdout)
    paths = [Path(path) for path in payload['artifact_refs']]
    assert {path.name for path in paths} == {'result.json', 'sheet.svg', 'sheet.md', 'rotate.html'}
    assert all(path.exists() for path in paths)
    original = (paths[0].parent / 'sheet.svg').read_bytes()
    second = subprocess.run(args, text=True, capture_output=True, check=False, encoding="utf-8")
    assert second.returncode == 4
    assert (paths[0].parent / 'sheet.svg').read_bytes() == original
