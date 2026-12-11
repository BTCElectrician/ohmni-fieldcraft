"""Published benchmarks, independent math checks, and decision-boundary failures."""

import hashlib
import json
import math
import subprocess
import sys
from copy import deepcopy
from decimal import Decimal, localcontext
from pathlib import Path

import pytest

from ohmni_fieldcraft.services.tools import TOOLS, run

ROOT = Path(__file__).resolve().parents[2]


def fixture(name="transformer-capacity"):
    return json.loads((ROOT / f"examples/calculations/{name}.json").read_text(encoding="utf-8"))


def power(**updates):
    request = {"system": "single_phase", "voltage_basis": "across_single_phase_load",
               "voltage_v": "240", "basis": "current_a", "value": "175",
               "scenario_id": "test", "source_refs": ["independent test input"]}
    request.update(updates)
    return run("electrical-power", request)


def transformer(request=None):
    return run("transformer-capacity", request or fixture())


def test_published_single_and_three_phase_examples():
    one = power()
    assert one.status == "completed" and one.data["values"]["apparent_power_kva"] == "42"
    three = transformer()
    assert three.status == "completed"
    values = three.data["values"]
    assert float(values["required_capacity_kva"]) == pytest.approx(63.05, abs=0.005, rel=0)
    assert float(values["required_capacity_kva"]) == pytest.approx(208 * 175 * math.sqrt(3) / 1000, abs=1e-10, rel=0)
    assert values["candidate_kva"] == "75" and values["disposition"] == "capacity_candidate_only"
    # A hypothetical unsorted supplied catalog is tested independently of the source example.
    request = fixture()
    request.update(system="single_phase", voltage_basis="across_single_phase_load", secondary_voltage_v="240")
    request["load"].update(system="single_phase", voltage_basis="across_single_phase_load", voltage_v="240")
    request["candidates"]["ratings_kva"] = ["75", "50", "25"]
    assert transformer(request).data["values"]["candidate_kva"] == "50"


def test_rated_currents_and_loading_independently_derived():
    result = transformer(fixture("transformer-nameplate"))
    assert result.status == "completed"
    values = result.data["values"]
    assert float(values["rated_primary_current_a"]) == pytest.approx(75000 / (480 * math.sqrt(3)), abs=1e-10, rel=0)
    assert float(values["rated_secondary_current_a"]) == pytest.approx(208.2, abs=0.05, rel=0)
    assert float(values["rated_secondary_current_a"]) == pytest.approx(75000 / (208 * math.sqrt(3)), abs=1e-10, rel=0)
    assert float(values["loading_percent"]) == pytest.approx(208 * 175 * math.sqrt(3) / 750, abs=1e-10, rel=0)
    assert values["capacity_exceeded"] is False
    assert result.data["record"]["engineering_use_approved"] is False


def test_real_power_unity_unknown_and_zero():
    assert power(basis="real_power_kw", value="40", power_factor="0.8").data["values"]["apparent_power_kva"] == "50"
    assert power(basis="real_power_kw", value="40", power_factor="1").data["values"]["apparent_power_kva"] == "40"
    assert power().data["values"]["real_power_kw"] is None
    assert power(value="0").data["values"]["apparent_power_kva"] == "0"
    result = power(basis="real_power_kw", value="40")
    assert result.status == "incomplete" and result.questions[0].field_path == "power_factor"
    assert power(value=None).status == "incomplete"


@pytest.mark.parametrize("field,value", [
    ("value", "NaN"), ("value", "Infinity"), ("value", "1e5000"), ("value", "-1"),
    ("value", 175), ("value", True), ("value", "175 A"), ("value", " 175"),
    ("voltage_v", "0"), ("voltage_v", "1001"), ("power_factor", "0"),
    ("power_factor", "1.01"), ("voltage_basis", "line_to_neutral"), ("system", "three_phase"),
    ("source_refs", []), ("extra", "unsupported"),
])
def test_rejects_invalid_or_ambiguous_power_input(field, value):
    result = power(**{field: value})
    assert result.status == "invalid_input" and result.errors


def test_rejects_wrong_voltage_basis_for_system():
    assert power(system="balanced_three_phase").status == "invalid_input"
    assert power(voltage_basis="line_to_line").status == "invalid_input"


@pytest.mark.parametrize("flag", ["unbalanced_load", "motor_starting", "nonlinear_load", "special_requirements"])
@pytest.mark.parametrize("value", [True, None])
def test_special_or_unknown_application_withholds_candidates(flag, value):
    request = fixture()
    request["application"][flag] = value
    result = transformer(request)
    assert result.status == "completed"
    assert result.data["values"]["candidate_kva"] is None
    assert result.data["values"]["disposition"] == "withheld"
    assert flag in result.data["values"]["reasons"][0]


def test_missing_screen_never_implies_negative_answers():
    request = fixture()
    del request["application"]
    assert len(transformer(request).data["values"]["reasons"]) == 4
    request["application"] = {"motor_starting": "false"}
    assert transformer(request).status == "invalid_input"


def test_candidate_boundary_uses_unrounded_values():
    request = fixture()
    request["load"].update(basis="real_power_kw", value="40", power_factor="0.8")
    request["candidates"]["ratings_kva"] = ["75", "50"]
    assert transformer(request).data["values"]["candidate_kva"] == "50"
    request["load"]["value"] = "40.000000000001"
    assert transformer(request).data["values"]["candidate_kva"] == "75"
    request["candidates"]["ratings_kva"] = ["50"]
    assert transformer(request).data["values"]["disposition"] == "withheld"
    request["load"]["value"] = "40"
    request["reserve_fraction"] = "0.1"
    assert transformer(request).data["values"]["required_capacity_kva"] == "55"
    assert transformer(request).data["values"]["candidate_kva"] is None


@pytest.mark.parametrize("ratings", [["0"], ["-1"], ["50", "50.0"], [], [50], ["NaN"]])
def test_rejects_invalid_candidate_sets(ratings):
    request = fixture()
    request["candidates"]["ratings_kva"] = ratings
    assert transformer(request).status == "invalid_input"


def test_no_candidates_zero_load_and_missing_required_fields():
    request = fixture()
    request["candidates"] = None
    assert transformer(request).data["values"]["candidate_kva"] is None
    request = fixture(); request["load"]["value"] = "0"
    assert transformer(request).data["values"]["disposition"] == "withheld"
    for field in ("load", "reserve_fraction"):
        request = fixture(); del request[field]
        result = transformer(request)
        assert result.status == "incomplete" and result.questions[0].field_path == field
    request = fixture(); request["load"]["value"] = None
    assert transformer(request).questions[0].field_path == "load.value"
    request = fixture(); request["load"].update(basis="real_power_kw", value="40")
    assert transformer(request).questions[0].field_path == "load.power_factor"


def test_nameplate_missing_load_and_overload():
    request = fixture("transformer-nameplate"); del request["load"]
    values = transformer(request).data["values"]
    assert values["load"] is None and values["loading_percent"] is None
    request["load"] = fixture()["load"]; request["load"].update(basis="apparent_power_kva", value="80")
    assert transformer(request).data["values"]["capacity_exceeded"] is True
    del request["rated_kva"]
    assert transformer(request).questions[0].field_path == "rated_kva"


@pytest.mark.parametrize("change", [
    {"primary_voltage_v": "0"}, {"secondary_voltage_v": "1001"},
    {"reserve_fraction": "1.01"}, {"rated_kva": "75"},
    {"secondary_voltage_v": "240"}, {"voltage_basis": "across_single_phase_load"},
])
def test_rejects_incoherent_transformer_inputs(change):
    request = fixture(); request.update(change)
    assert transformer(request).status == "invalid_input"


def test_inverse_scaling_and_decimal_context_isolation():
    for system, basis in [("single_phase", "across_single_phase_load"), ("balanced_three_phase", "line_to_line")]:
        first = power(system=system, voltage_basis=basis, value="100", voltage_v="480")
        kva = first.data["values"]["apparent_power_kva"]
        inverse = power(system=system, voltage_basis=basis, basis="apparent_power_kva", value=kva, voltage_v="480")
        assert float(inverse.data["values"]["current_a"]) == pytest.approx(100, abs=1e-10, rel=0)
        second = power(system=system, voltage_basis=basis, value="200", voltage_v="480")
        assert float(second.data["values"]["apparent_power_kva"]) == pytest.approx(2 * float(kva), abs=1e-10, rel=0)
    expected = transformer().data
    with localcontext() as context:
        context.prec = 4
        assert transformer().data == expected
        assert context.prec == 4


def test_extreme_valid_inputs_remain_finite_without_decimal_crash():
    result = power(voltage_v="0.000000000001", basis="real_power_kw", value="999999999999.999999999999", power_factor="0.000000000001")
    assert result.status == "completed"
    assert Decimal(result.data["values"]["current_a"]).is_finite()


def test_record_reproducibility_no_mutation_and_injection_is_inert():
    request = fixture()
    request["source_refs"] = ['```\n<script>alert(1)</script>\n[misleading](https://invalid.example)']
    original = deepcopy(request)
    one, two = transformer(request), transformer(request)
    assert request == original and one.data == two.data
    record = one.data["record"]
    digest = hashlib.sha256(json.dumps(record["input_snapshot"], sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    assert record["input_sha256"] == digest
    assert len(record["reference_sha256"]) == 64
    assert "<script>" not in one.data["markdown"].split("## Information to verify")[1]
    assert "Next size in the supplied transformer ratings: **75 kVA**" in one.data["markdown"]
    assert record["reference_sha256"] in one.data["markdown"]
    assert record["input_sha256"] in one.data["markdown"]
    assert "candidate_kva" not in one.data["markdown"]
    assert "## Job values used" in one.data["markdown"]
    request["reserve_fraction"] = "0.1"
    assert transformer(request).data["record"]["input_sha256"] != digest


def test_tool_listing_and_real_cli_rendering_preserve_input(tmp_path):
    assert "transformer-capacity" in TOOLS
    request = tmp_path / "input with spaces.json"; request.write_text(json.dumps(fixture()), encoding="utf-8")
    before = request.read_bytes()
    prefix = [sys.executable, "-m", "ohmni_fieldcraft.cli.main"]
    result = subprocess.run(prefix + ["calculate", "transformer-capacity", "--input", str(request), "--json"], capture_output=True, text=True, check=True, encoding="utf-8")
    data = json.loads(result.stdout)["data"]
    sheet = subprocess.run(prefix + ["calculate", "transformer-capacity", "--input", str(request), "--format", "markdown"], capture_output=True, text=True, check=True, encoding="utf-8")
    assert sheet.stdout.rstrip() == data["markdown"].rstrip()
    described = subprocess.run(prefix + ["tools", "transformer-capacity"], capture_output=True, text=True, check=True, encoding="utf-8")
    assert json.loads(described.stdout)["input_schema"]["title"] == "TransformerInput"
    assert request.read_bytes() == before and list(tmp_path.iterdir()) == [request]


def test_readable_sheet_keeps_power_factor_reserve_and_application_context():
    request = fixture()
    request["load"].update(basis="real_power_kw", value="40", power_factor="0.8")
    request["reserve_fraction"] = "0.1"
    output = transformer(request).data
    sheet = output["markdown"]
    # Independent arithmetic: 40 / 0.8 = 50 kVA, then 10% extra = 55 kVA.
    assert output["values"]["required_capacity_kva"] == "55"
    for text in ["balanced three-phase", "line-to-line RMS", "electrical input real power",
                 "Stated load: 40 kW", "Supplied power factor: 0\\.8",
                 "Requested spare capacity fraction: 0\\.1", "Load plus requested spare capacity: 55 kVA",
                 "Candidate manufacturer: Schneider Electric", "Supplied candidate ratings:",
                 "Motor starting current: reported absent", "80", "12 decimal places",
                 "qualified technical review pending", "Engineering use is not approved",
                 "T01\\.transformer", "Method sources:", "## Assumptions"]:
        assert text in sheet
    assert "not a code factor" in sheet
    # Every full returned numeric load quantity is visible, not just its shortened headline.
    for field, unit in [("apparent_power_kva", "kVA"), ("current_a", "A"), ("real_power_kw", "kW")]:
        assert f'{output["values"]["load"][field]} {unit}' in sheet


def test_sheets_keep_unknowns_overload_and_withholding_visible():
    sheet = power().data["markdown"]
    assert "Supplied power factor: unknown (not assumed)" in sheet
    assert "Load real power: unknown (power factor not supplied)" in sheet
    request = fixture("transformer-nameplate")
    request["load"].update(basis="apparent_power_kva", value="80")
    output = transformer(request).data
    assert "Stated load exceeds nameplate kVA: yes" in output["markdown"]
    assert output["values"]["rated_secondary_current_a"] + " A" in output["markdown"]
    del request["load"]
    sheet = transformer(request).data["markdown"]
    assert "Load: not supplied" in sheet
    assert "Load real power:" not in sheet
    request = fixture()
    request.pop("application")
    request["candidates"] = None
    sheet = transformer(request).data["markdown"]
    assert "Motor starting current: unknown" in sheet
    assert "Manufacturer candidate ratings and source: not supplied" in sheet
    assert "transformer capacity selection withheld" in sheet
    assert "Next size in the supplied" not in sheet


def test_sheet_treats_all_supplied_labels_as_inert_text():
    request = fixture()
    hostile = '<script>alert(1)</script>\n[replace](javascript:alert(1)) | **approved**'
    request["scenario_id"] = hostile
    request["candidates"].update(manufacturer=hostile, product_family=hostile, source_ref="https://[invalid")
    request["source_refs"] = [hostile, "javascript:alert(1)", "https://example.test/x) [go](javascript:bad)"]
    result = transformer(request)
    assert result.status == "completed"
    sheet = result.data["markdown"]
    assert "<script>" not in sheet and "**approved**" not in sheet
    assert "[replace](javascript:" not in sheet and "[go](javascript:" not in sheet
    assert "[Reference document](javascript:" not in sheet
    assert result.data["record"]["input_snapshot"]["scenario_id"] == hostile


@pytest.mark.parametrize("tool", ["electrical-power", "transformer-capacity"])
def test_cli_saves_paired_electrical_results_preserving_user_edits(tmp_path, tool):
    request = tmp_path / "input.json"
    request.write_text(json.dumps(fixture(tool)), encoding="utf-8")
    before = request.read_bytes()
    destination = tmp_path / "results"
    command = [sys.executable, "-m", "ohmni_fieldcraft.cli.main", "calculate", tool,
               "--input", str(request), "--output-directory", str(destination)]
    first = subprocess.run(command, capture_output=True, text=True, timeout=15, check=True, encoding="utf-8")
    envelope = json.loads(first.stdout)
    paths = {Path(path).name: Path(path) for path in envelope["artifact_refs"]}
    assert set(paths) == {"input.json", "result.json", "sheet.md"}
    saved = json.loads(paths["result.json"].read_text(encoding="utf-8"))
    assert saved == envelope["data"]
    assert paths["sheet.md"].read_text(encoding="utf-8") == saved["markdown"]
    assert json.loads(paths["input.json"].read_text(encoding="utf-8")) == saved["record"]["input_snapshot"]
    replay = run(tool, json.loads(paths["input.json"].read_text(encoding="utf-8")))
    assert replay.data == saved
    paths["sheet.md"].write_text("User annotations; preserve", encoding="utf-8")
    repeat = subprocess.run(command, capture_output=True, text=True, timeout=15, check=False, encoding="utf-8")
    assert repeat.returncode == 4 and json.loads(repeat.stdout)["status"] == "conflict"
    assert paths["sheet.md"].read_text(encoding="utf-8") == "User annotations; preserve"
    assert request.read_bytes() == before
    updated = json.loads(request.read_text(encoding="utf-8"))
    updated["scenario_id"] = "corrected practice scenario"
    request.write_text(json.dumps(updated), encoding="utf-8")
    corrected = subprocess.run(command, capture_output=True, text=True, timeout=15, check=True, encoding="utf-8")
    assert json.loads(corrected.stdout)["artifact_refs"] != envelope["artifact_refs"]
    assert len(list(destination.iterdir())) == 2


@pytest.mark.parametrize("tool", ["electrical-power", "transformer-capacity"])
def test_electrical_saved_results_refuse_toolkit_destination(tool):
    prefix = [sys.executable, "-m", "ohmni_fieldcraft.cli.main"]
    result = subprocess.run(prefix + ["calculate", tool, "--input", str(ROOT / f"examples/calculations/{tool}.json"),
                                     "--output-directory", str(ROOT / "__never_write_calculations__")],
                            capture_output=True, text=True, timeout=15, check=False, encoding="utf-8")
    assert result.returncode == 2
    assert json.loads(result.stdout)["errors"][0]["field"] == "output_directory"
    assert not (ROOT / "__never_write_calculations__").exists()


def test_readable_sheet_explains_actual_power_and_reserve_inputs():
    request = fixture()
    request["load"].update(basis="real_power_kw", value="40", power_factor="0.8")
    request["reserve_fraction"] = "0.1"
    sheet = transformer(request).data["markdown"]
    assert "40 kW ÷ power factor 0\\.8 = 50 kVA" in sheet
    assert "supplied spare fraction 0\\.1" in sheet
    assert "= 55 kVA" in sheet
