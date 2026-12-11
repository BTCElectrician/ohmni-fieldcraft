import json
import os
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

import pytest

from ohmni_fieldcraft.services.tools import TOOLS

ROOT = Path(__file__).resolve().parents[2]


def cli(*args):
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    result = subprocess.run([sys.executable, "-m", "ohmni_fieldcraft.cli.main", *args], cwd=ROOT, env=env, capture_output=True, text=True, timeout=15, check=False, encoding="utf-8")
    assert "Traceback" not in result.stderr
    return result.returncode, json.loads(result.stdout)


@pytest.mark.parametrize("args", [
    ["calculate", "absent-tool", "--input", "x.json"],
    ["calculate", "unit-convert", "--input", "absent.json"],
    ["tools", "absent-tool"],
    ["describe", "--operation", "calculate.unit-convert"],
])
def test_cli_errors_are_one_actionable_json_object(args):
    code, output = cli(*args)
    assert code == 2
    assert output["errors"][0]["next_action"]


CONCRETE = {"width_ft": "3", "height_ft": "2", "length_ft": "90", "displacement_ft3": "0",
            "extra_ft3": "0", "allowance_fraction": "0.10"}
LARGEST = "999999999999.999999999999"


@pytest.mark.parametrize(("tool", "request_body"), [
    ("concrete-volume", {**CONCRETE, "width_ft": "1e30", "height_ft": "1e30", "length_ft": "1e30"}),
    ("concrete-volume", {**CONCRETE, "width_ft": LARGEST, "height_ft": LARGEST, "length_ft": LARGEST}),
    ("concrete-volume", {**CONCRETE, "allowance_fraction": "10"}),
    ("unit-convert", {"value": "9e999999", "source_unit": "ft", "target_unit": "in"}),
    ("unit-convert", {"value": "1E+2", "source_unit": "ft", "target_unit": "in"}),
])
def test_extreme_or_loose_numbers_return_the_json_error_contract(tmp_path, tool, request_body):
    request = tmp_path / "input.json"
    request.write_text(json.dumps(request_body), encoding="utf-8")
    code, output = cli("calculate", tool, "--input", str(request))
    assert code == 2 and output["status"] == "invalid_input"
    assert output["errors"][0]["next_action"]


def test_tools_lists_every_calculator_and_describes_one():
    code, listing = cli("tools")
    assert code == 0 and [item["name"] for item in listing] == list(TOOLS)
    code, described = cli("tools", "concrete-volume")
    assert code == 0 and described["example"]["width_ft"] == "3"
    assert "width_ft" in described["input_schema"]["properties"]


def test_malformed_json_does_not_become_a_traceback(tmp_path):
    request = tmp_path / "input.json"
    request.write_text("{not JSON", encoding="utf-8")
    code, output = cli("calculate", "unit-convert", "--input", str(request))
    assert code == 2 and output["status"] == "invalid_input"


def test_missing_value_returns_a_question_not_a_guess(tmp_path):
    request = tmp_path / "input.json"
    request.write_text(json.dumps({"source_unit": "ft3", "target_unit": "yd3"}), encoding="utf-8")
    code, output = cli("calculate", "unit-convert", "--input", str(request), "--json")
    assert code == 3 and output["status"] == "incomplete"
    assert output["questions"][0]["field_path"] == "value"


def test_unit_conversion_supports_paired_output_and_rejects_svg(tmp_path):
    request = tmp_path / "input.json"
    request.write_text(json.dumps(TOOLS["unit-convert"].example), encoding="utf-8")
    code, output = cli("calculate", "unit-convert", "--input", str(request), "--format", "svg")
    assert code == 2 and output["errors"][0]["field"] == "format"
    code, output = cli("calculate", "unit-convert", "--input", str(request), "--output-directory", str(tmp_path / "out"))
    assert code == 0 and output["status"] == "completed"
    saved = {Path(p).name: Path(p) for p in output["artifact_refs"]}
    assert set(saved) == {"input.json", "result.json", "sheet.md"}
    assert json.loads(saved["input.json"].read_text(encoding="utf-8"))["value"] == "27"
    code, output = cli("calculate", "unit-convert", "--input", str(request), "--output-directory", str(tmp_path / "out"))
    assert code == 4 and output["status"] == "conflict"


def test_load_study_cli_replays_exact_meter_bytes_and_saves_changed_csv_beside_original(tmp_path):
    live_csv = tmp_path / "practice-meter.csv"
    original = (b"Time,kW,Unused\r\n2026-07-01 12:00,5,practice-export-note\r\n"
                b"2026-07-01 12:15,6,\r\n2026-07-01 12:30,7,\r\n2026-07-01 12:45,8,\r\n")
    revised = original.replace(b"12:45,8,", b"12:45,9,")
    live_csv.write_bytes(original)
    request = tmp_path / "request.json"
    inputs = {"data_source": "utility", "units": "kW", "phase": 1, "volts": 120,
              "service_or_feeder": "service", "rating_amps": 200, "conductor_ampacity_amps": 200,
              "onsite_generation_or_peak_shaving": "no", "new_load_amps": 100,
              "new_load_continuous": "no", "power_factor": 1, "load_not_running_amps": 0,
              "csv_path": str(live_csv), "column": "kW", "time_column": "Time"}
    request.write_text(json.dumps(inputs), encoding="utf-8")
    command = ("calculate", "load-study", "--input")
    save = ("--output-directory", str(tmp_path / "job"))

    code, first = cli(*command, str(request), *save)
    assert code == 0
    assert first["data"]["answer"]["total against the limit"].startswith("187.7 A ")
    assert "practice-export-note" not in json.dumps(first)
    original_folder = Path(first["artifact_refs"][0]).parent
    packet = {file.name: file.read_bytes() for file in original_folder.iterdir()}
    assert packet["meter-source.csv"] == original
    assert json.loads(packet["input.json"]) == {**inputs, "csv_sha256": sha256(original).hexdigest()}

    live_csv.write_bytes(revised)
    code, replay = cli(*command, str(original_folder / "input.json"))
    assert code == 0 and replay["data"]["answer"] == first["data"]["answer"]
    assert replay["data"]["record"] == first["data"]["record"]
    assert replay["data"]["markdown"] == first["data"]["markdown"]
    assert live_csv.name in replay["data"]["markdown"]
    code, second = cli(*command, str(request), *save)
    assert code == 0
    assert second["data"]["answer"]["total against the limit"].startswith("198.7 A ")
    revised_folder = Path(second["artifact_refs"][0]).parent
    assert revised_folder != original_folder
    assert (revised_folder / "meter-source.csv").read_bytes() == revised
    assert {file.name: file.read_bytes() for file in original_folder.iterdir()} == packet
    assert cli(*command, str(request), *save)[0] == 4
    assert cli(*command, str(original_folder / "input.json"), *save)[0] == 4

    moved = original_folder.rename(tmp_path / "moved-study")
    captured_csv = moved / "meter-source.csv"
    captured_csv.write_bytes(revised)
    code, error = cli(*command, str(moved / "input.json"))
    assert code == 2 and "does not match" in error["explanation"]
    captured_csv.unlink()
    code, error = cli(*command, str(moved / "input.json"))
    assert code == 2 and "Restore meter-source.csv" in error["explanation"]
    captured_csv.write_bytes(packet["meter-source.csv"])
    live_csv.unlink()
    code, replay = cli(*command, str(moved / "input.json"))
    assert code == 0 and replay["data"]["answer"] == first["data"]["answer"]
    code, replay = cli(*command, str(revised_folder / "input.json"))
    assert code == 0 and replay["data"]["answer"] == second["data"]["answer"]
    native = subprocess.run([sys.executable, "-m", "ohmni_calc", "run", "load-study",
                             str(moved / "input.json")], cwd=ROOT, capture_output=True,
                            text=True, encoding="utf-8", timeout=15, check=True)
    assert "187.7 A against the 200 A service rating" in native.stdout


def test_agent_guide_runs_from_a_source_checkout():
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8"}
    result = subprocess.run([sys.executable, "-m", "ohmni_fieldcraft.cli.main", "agent-guide"], cwd=ROOT, env=env,
                            capture_output=True, text=True, encoding="utf-8", timeout=15, check=False)
    assert result.returncode == 0, result.stderr or result.stdout
    assert result.stdout.startswith((ROOT / "SOUL.md").read_text(encoding="utf-8").strip())
    assert result.stdout.strip().endswith((ROOT / "AGENT_GUIDE.md").read_text(encoding="utf-8").strip())
    assert f"Agent guide file: {ROOT / 'AGENT_GUIDE.md'}" in result.stdout
    assert f"Calculation workflows: {ROOT / 'workflows'}" in result.stdout
    assert "General workflows are available in this checkout." in result.stdout


@pytest.mark.parametrize("inside", [".", "__would_be_job_data__"])
def test_picture_results_are_refused_inside_the_toolkit_checkout(inside):
    before = sorted(path.name for path in ROOT.iterdir())
    request = str(ROOT / "examples/visuals/rolling-offset.json")
    code, output = cli("calculate", "rolling-offset", "--input", request, "--output-directory", inside)
    assert code == 2 and output["errors"][0]["field"] == "output_directory"
    assert "outside the toolkit checkout" in output["errors"][0]["message"]
    assert sorted(path.name for path in ROOT.iterdir()) == before


def test_new_registered_sheet_tool_automatically_supports_paired_save(tmp_path, monkeypatch, capsys):
    from ohmni_fieldcraft.cli.main import dispatch, parser

    # An alias added only to the tool registry needs no second CLI capability list.
    monkeypatch.setitem(TOOLS, 'new-sheet-alias', TOOLS['commercial-addition'])
    request = tmp_path / 'addition.json'
    request.write_text(json.dumps(TOOLS['new-sheet-alias'].example), encoding='utf-8')
    args = parser().parse_args(['calculate', 'new-sheet-alias', '--input', str(request),
                               '--output-directory', str(tmp_path / 'saved')])
    assert dispatch(args) == 0
    output = json.loads(capsys.readouterr().out)
    assert {Path(path).name for path in output['artifact_refs']} == {'input.json', 'result.json', 'sheet.md'}
    assert TOOLS['unit-convert'].supports_paired_save is True
    assert TOOLS['conduit-fill-picture'].supports_paired_save is False


@pytest.mark.parametrize('tool', ['commercial-addition', 'transformer-capacity'])
def test_utf8_cli_and_saved_sheet_survive_legacy_stream_encoding(tmp_path, tool):
    request = json.loads(json.dumps(TOOLS[tool].example))
    request['scenario_id'] = 'Authoréd motor → service 工程'
    path = tmp_path / 'unicode-input.json'
    path.write_text(json.dumps(request, ensure_ascii=False), encoding='utf-8')
    env = {**os.environ, 'PYTHONIOENCODING': 'cp1252', 'PYTHONUTF8': '0'}
    prefix = [sys.executable, '-m', 'ohmni_fieldcraft.cli.main', 'calculate', tool, '--input', str(path)]
    # Read bytes first: the producer must emit real UTF-8, not substitutions or a locale encoding.
    plain = subprocess.run(prefix + ['--format', 'markdown'], env=env, capture_output=True, timeout=15, check=True)
    markdown = plain.stdout.decode('utf-8')
    assert '工程' in markdown and '→' in markdown
    saved = subprocess.run(prefix + ['--output-directory', str(tmp_path / 'saved')], env=env,
                           capture_output=True, timeout=15, check=True)
    envelope = json.loads(saved.stdout.decode('utf-8'))
    sheet = next(Path(ref) for ref in envelope['artifact_refs'] if Path(ref).name == 'sheet.md')
    assert sheet.read_text(encoding='utf-8') == envelope['data']['markdown'] == markdown.rstrip('\r\n') + '\n'
