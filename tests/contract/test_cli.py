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
    ("concrete-volume", {**CONCRETE, "width_ft": "1000000000000", "height_ft": LARGEST, "length_ft": LARGEST}),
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


def test_concrete_cli_accepts_the_largest_valid_decimal_dimensions(tmp_path):
    request = tmp_path / "maximum.json"
    request.write_text(json.dumps(dict(CONCRETE, width_ft=LARGEST, height_ft=LARGEST, length_ft=LARGEST)),
                       encoding="utf-8")
    code, output = cli("calculate", "concrete-volume", "--input", str(request))
    assert code == 0 and output["status"] == "completed"
    # Independent integer calculation, with hundredths rounded half up after the 10% allowance.
    numerator = (10**24 - 1)**3 * 110
    denominator = 10**36 * 27
    cents = (2 * numerator + denominator) // (2 * denominator)
    assert output["data"]["total_yd3"] == f"{cents // 100}.{cents % 100:02}"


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


def test_first_calculation_needs_no_shop_profile_or_account(tmp_path):
    env = {"PATH": os.environ["PATH"], "HOME": str(tmp_path), "USERPROFILE": str(tmp_path),
           "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"}
    if "SYSTEMROOT" in os.environ:
        env["SYSTEMROOT"] = os.environ["SYSTEMROOT"]
    example = ROOT / "examples" / "calculations" / "electrical-power.json"
    result = subprocess.run([sys.executable, "-m", "ohmni_fieldcraft.cli.main", "calculate",
                             "electrical-power", "--input", str(example)], cwd=ROOT, env=env,
                            capture_output=True, text=True, encoding="utf-8", timeout=15, check=True)
    answer = json.loads(result.stdout)
    assert answer["status"] == "completed"
    assert answer["data"]["values"]["current_a"] == "208.333333333333"
    assert answer["data"]["values"]["apparent_power_kva"] == "50"


def test_agent_guide_runs_from_a_source_checkout():
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8"}
    result = subprocess.run([sys.executable, "-m", "ohmni_fieldcraft.cli.main", "agent-guide"], cwd=ROOT, env=env,
                            capture_output=True, text=True, encoding="utf-8", timeout=15, check=False)
    assert result.returncode == 0, result.stderr or result.stdout
    assert result.stdout.startswith((ROOT / "SOUL.md").read_text(encoding="utf-8").strip())
    assert result.stdout.strip().endswith((ROOT / "AGENT_GUIDE.md").read_text(encoding="utf-8").strip())
    assert "Show me the free fixture example" in result.stdout
    assert "Never request credentials or edit the estimate." in result.stdout
    assert "workflows/job-questions.md#walk-the-service" in result.stdout
    assert "workflows/receive-prints.md" in result.stdout
    assert "Do not substitute the sample" in result.stdout
    assert f"Agent guide file: {ROOT / 'AGENT_GUIDE.md'}" in result.stdout
    assert f"Workflows: {ROOT / 'workflows'}" in result.stdout
    assert f"Calculators: {ROOT / 'calculators'}" in result.stdout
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


def test_print_review_real_job_path_and_private_packet(tmp_path):
    practice = ROOT / "examples" / "print-review"
    path = practice / "checks.json"
    request = json.loads(path.read_text(encoding="utf-8"))
    for check in request["checks"]:
        assert all((practice / "Prints" / source["document"]).is_file() for source in check["sources"])
    target = tmp_path / "Job reviews"
    args = ["review", "--input", str(path), "--output-directory", str(target)]
    code, output = cli(*args)
    assert code == 1 and output["status"] == "failed" and not output["release_authorized"]
    rows = output["checks"]
    assert [r["status"] for r in rows] == ["failed", "completed", "conflict", "incomplete"]
    assert rows[0]["result"]["status"] == "completed"
    drop = rows[0]["result"]["data"]["values"]
    assert float(drop["drop_percent_of_source"]) == pytest.approx(4.51186, abs=0.00001)
    assert drop["exceeds_supplied_limit"] is True
    assert float(rows[1]["result"]["data"]["values"]["loading_percent"]) == pytest.approx(88.86575)
    assert rows[2]["result"] is None and rows[3]["result"] is None
    files = {Path(p).name: Path(p) for p in output.pop("artifact_refs")}
    assert set(files) == {"checks.json", "result.json", "review.md", "check-01.md", "check-02.md"}
    assert json.loads(files["checks.json"].read_bytes()) == request
    assert json.loads(files["result.json"].read_bytes()) == output
    assert files["check-01.md"].read_text(encoding="utf-8") == rows[0]["result"]["data"]["markdown"]
    index = files["review.md"].read_text(encoding="utf-8")
    assert "(check-01.md)" in index and "(check-02.md)" in index and "No calculation run." in index
    files["review.md"].write_text("Foreman's notes", encoding="utf-8")
    code, duplicate = cli(*args)
    assert code == 4 and duplicate["status"] == "conflict"
    assert files["review.md"].read_text(encoding="utf-8") == "Foreman's notes"


def test_review_keeps_raw_record_and_holds_only_checks_using_unresolved_issue(tmp_path):
    inputs = {key: value for key, value in TOOLS["power"].example.items() if key != "source_refs"}
    records = [{"document": "M-08", "revision": "2", "state": "unresolved"},
               {"document": "M-09", "revision": "1", "state": "current"}]
    checks = [
        {"label": item["document"], "calculator": "power", "basis": "confirmed", "inputs": inputs,
         "sources": [{"kind": "record", "document": item["document"], "revision": item["revision"],
                      "locator": "p. 3, EF-1 row"}]}
        for item in records
    ]
    path = tmp_path / "record-study.json"
    original = json.dumps({"records": records, "checks": checks}, indent=4).encode()
    path.write_bytes(original)
    code, output = cli("review", "--input", str(path), "--output-directory", str(tmp_path))
    assert code == 4 and output["release_authorized"] is False
    held, current = output["checks"]
    assert held["status"] == "conflict" and held["result"] is None
    assert current["status"] == "completed" and current["result"] is not None
    files = {Path(p).name: Path(p) for p in output["artifact_refs"]}
    assert files["checks.json"].read_bytes() == original and "check-01.md" not in files
    assert json.loads(files["result.json"].read_bytes())["records"] == records
    assert b"unresolved" in files["review.md"].read_bytes()
    assert b"approval" in files["check-02.md"].read_bytes()


def test_review_rejects_checkout_bad_input_and_untrusted_markup(tmp_path):
    path = tmp_path / "job.json"
    path.write_text('{"checks":[],"checks":[]}', encoding="utf-8")
    code, error = cli("review", "--input", str(path))
    assert code == 2 and "Duplicate JSON field" in error["explanation"]
    job = {"checks": [{"label": "../<img src=x>", "calculator": "power",
                       "basis": "incomplete", "reason": "Missing [link](file:///tmp/fake)"}]}
    path.write_text(json.dumps(job), encoding="utf-8")
    args = ["review", "--input", str(path), "--output-directory"]
    code, error = cli(*args, str(ROOT / "private-jobs"))
    assert code == 2 and error["status"] == "invalid_input"
    code, output = cli(*args, str(tmp_path))
    assert code == 3 and output["status"] == "incomplete"
    index = next(Path(p) for p in output["artifact_refs"] if p.endswith("review.md"))
    text = index.read_text(encoding="utf-8")
    assert "<img" not in text and "[link](" not in text
    assert index.parent.parent == tmp_path


def test_review_mixed_decimal_evidence_and_untrusted_note(tmp_path):
    request = json.loads((ROOT / "examples/print-review/checks.json").read_text(encoding="utf-8"))
    service = json.loads(json.dumps(TOOLS["commercial-service-study"].example))
    service["phase_harmonic_bound_a"]["A"] = 1e-12
    request["checks"][:0] = [
        {"label": "Unverified source", "calculator": "power", "basis": "incomplete",
         "reason": "~~~", "inputs": {"volts": 1e-5, "power_factor": 1e-5, "samples": [1e-5]}},
        {"label": "Separate service study", "calculator": "commercial-service-study",
         "basis": "confirmed", "inputs": service,
         "sources": [{"kind": "record", "document": "Load letter", "locator": "December study"}]},
    ]
    path = tmp_path / "mixed.json"
    path.write_bytes(json.dumps(request, indent=4).replace("1e-05", "0.00001").encode())
    code, output = cli("review", "--input", str(path), "--output-directory", str(tmp_path))
    assert code == 1
    held, precise, ahu = output["checks"][:3]
    assert held["inputs"] == request["checks"][0]["inputs"]
    assert precise["result"]["data"]["record"]["input_snapshot"]["phase_harmonic_bound_a"]["A"] == "0.000000000001"
    assert ahu["status"] == "failed"
    files = {Path(p).name: Path(p) for p in output["artifact_refs"]}
    assert files["checks.json"].read_bytes() == path.read_bytes()
    index = files["review.md"].read_text(encoding="utf-8")
    assert "~~~" not in index and "(check-03.md)" in index


def test_review_requires_matching_drawing_and_worksheet_evidence(tmp_path):
    job = json.loads((ROOT / "examples/print-review/checks.json").read_text(encoding="utf-8"))
    air, transformer = job["checks"][:2]
    air["sources"][1].update(revision="0", document="E-201_rev0_2026-11-04.pdf")
    source = transformer["sources"][0]
    source.pop("sheet")
    source.pop("revision")
    source["locator"] = "E-001 on partial print"
    path = tmp_path / "stale.json"
    path.write_text(json.dumps(job), encoding="utf-8")
    code, data = cli("review", "--input", str(path))
    assert code == 4 and [c["status"] for c in data["checks"][:2]] == ["conflict", "incomplete"]
    assert all(c["result"] is None for c in data["checks"])
    assert "Worksheet references differ" in data["checks"][0]["reason"]


def test_agent_can_omit_duplicate_citation_list(tmp_path):
    row = json.loads((ROOT / "examples/print-review/checks.json").read_text(encoding="utf-8"))["checks"][1]
    refs = row["inputs"].pop("source_refs")
    path = tmp_path / "check.json"
    path.write_text(json.dumps({"checks": [row]}), encoding="utf-8")
    code, data = cli("review", "--input", str(path))
    assert code == 0
    check = data["checks"][0]
    assert check["inputs"]["source_refs"] == refs
    assert check["result"]["data"]["record"]["input_snapshot"]["source_refs"] == refs


@pytest.mark.parametrize("number", ["1e999", "1e-1100", "1e123456789012345678901"])
def test_print_review_never_rounds_an_out_of_range_input_to_zero(tmp_path, number):
    path = tmp_path / "out-of-range.json"
    path.write_text('{"checks":[{"label":"Load","calculator":"power","basis":"confirmed",'
                    '"sources":[{"kind":"record","document":"Notes","locator":"nameplate"}],'
                    '"inputs":{"volts":' + number + '}}]}', encoding="utf-8")
    code, result = cli("review", "--input", str(path))
    assert code == 2 and result["status"] == "invalid_input"
    assert "range" in result["explanation"]


def test_printed_study_preserves_decimal_tokens_and_second_read(tmp_path):
    service = json.loads(json.dumps(TOOLS["commercial-service-study"].example))
    service["phase_harmonic_bound_a"]["A"] = 1e-12
    issue = {"document": "Practice.pdf", "sheet": "E-1", "revision": "A"}
    check = {"label": "Service", "basis": "printed", "calculator": "commercial-service-study",
             "sources": [{**issue, "locator": "Panel P"}], "inputs": service,
             "recheck": "Checked phase schedule against text layer."}
    path = tmp_path / "printed.json"
    path.write_text(json.dumps({"sheets": [{**issue, "state": "current"}], "checks": [check]}), encoding="utf-8")
    code, output = cli("review", "--input", str(path), "--output-directory", str(tmp_path))
    assert code == 0
    row = output["checks"][0]
    assert row["result"]["data"]["record"]["input_snapshot"]["phase_harmonic_bound_a"]["A"] == "0.000000000001"
    sheet = next(Path(p) for p in output["artifact_refs"] if p.endswith("check-01.md"))
    assert "Drawing study only" in sheet.read_text(encoding="utf-8")
