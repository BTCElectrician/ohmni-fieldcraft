"""Independent straight-section mechanics and the real CLI boundary, no product approval."""

import hashlib
import json
import subprocess
import sys
from copy import deepcopy
from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path

import pytest

from ohmni_fieldcraft.services.tools import TOOLS, run

ROOT = Path(__file__).resolve().parents[2]


def example(**changes):
    request = json.loads((ROOT / "examples/calculations/cable-pull.json").read_text(encoding="utf-8"))
    request.update(changes)
    return request


def test_independently_derived_example_preserves_input_and_missing_limit():
    request = example()
    original = deepcopy(request)
    result = run("cable-pull", request)
    assert request == original and result.status == "completed"
    assert Decimal(result.data["values"]["friction_tension_lbf"]) == Decimal(80)
    assert Decimal(result.data["values"]["outgoing_tension_lbf"]) == Decimal(105)
    assert result.data["values"]["exceeds_supplied_tension_limit"] is None
    assert "no limit check was made" in result.data["values"]["missing_information"][0]
    sheet = result.data["markdown"]
    assert "1 × 0.4 × 2 lbf/ft × 100 ft = 80.0 lbf" in sheet
    assert "25 lbf + 80.0 lbf = 105.0 lbf" in sheet
    assert result.data["record"]["engineering_use_approved"] is False
    assert result.data["values"]["disposition"] == "section_arithmetic_only"
    record = result.data["record"]
    assert record["input_snapshot"] == {**original, "tension_limit_lbf": None, "tension_limit_source_ref": None}
    encoded = json.dumps(record["input_snapshot"], sort_keys=True, separators=(",", ":")).encode()
    assert record["input_sha256"] == hashlib.sha256(encoded).hexdigest()
    reference = ROOT / "src/ohmni_fieldcraft/resources/references/cable-pull-v1.json"
    assert record["reference_sha256"] == hashlib.sha256(reference.read_bytes()).hexdigest()


def test_decimal_case_and_scaling_using_independent_rational_arithmetic():
    request = example(length_ft="123.456", cable_weight_lbf_per_ft="1.2345",
                      dynamic_friction_coefficient="0.6789", incoming_tension_lbf="12.3456")
    result = run("cable-pull", request).data["values"]
    friction = Fraction("123.456") * Fraction("1.2345") * Fraction("0.6789")
    assert Fraction(result["friction_tension_lbf"]) == friction
    assert Fraction(result["outgoing_tension_lbf"]) == friction + Fraction("12.3456")
    doubled = run("cable-pull", {**request, "length_ft": "246.912"}).data["values"]
    assert Fraction(doubled["friction_tension_lbf"]) == 2 * friction
    # Friction can exceed 1; this is a supplied coefficient, not a bounded probability.
    assert run("cable-pull", example(dynamic_friction_coefficient="1.2")).status == "completed"


@pytest.mark.parametrize(("limit", "exceeds"), [("105", False), ("104.999999999999", True), ("105.000000000001", False)])
def test_supplied_ceiling_boundaries_do_not_become_an_approval(limit, exceeds):
    result = run("cable-pull", example(tension_limit_lbf=limit,
                                       tension_limit_source_ref="Fictional ceiling; no product authority"))
    assert result.data["values"]["exceeds_supplied_tension_limit"] is exceeds
    assert result.data["values"]["disposition"] == "section_arithmetic_only"
    assert not result.data["values"]["missing_information"]
    assert "does not approve" in result.data["markdown"]


@pytest.mark.parametrize("field", ["length_ft", "cable_weight_lbf_per_ft", "dynamic_friction_coefficient", "incoming_tension_lbf"])
def test_missing_required_quantities_return_questions_without_guessing(field):
    request = example()
    del request[field]
    result = run("cable-pull", request)
    assert result.status == "incomplete" and result.questions[0].field_path == field
    assert not result.data


@pytest.mark.parametrize(("field", "value"), [
    ("length_ft", "0"), ("length_ft", "-1"), ("length_ft", "100 ft"), ("length_ft", 100),
    ("cable_weight_lbf_per_ft", "0"), ("dynamic_friction_coefficient", "0"),
    ("incoming_tension_lbf", "NaN"), ("incoming_tension_lbf", "1e2"),
    ("incoming_tension_lbf", True), ("incoming_tension_lbf", "-1"),
    ("configuration", "three_single_conductors"), ("section_kind", "bend"),
    ("section_kind", "vertical_straight"), ("motion", "starting_pull"),
    ("tension_limit_lbf", "0"), ("tension_limit_lbf", "100"),
    ("tension_limit_source_ref", "source without a value"), ("friction_source_ref", "  "),
    ("source_refs", []), ("source_refs", [" "]), ("bend_angle", "90"),
])
def test_invalid_or_unsupported_input_never_produces_a_pull_estimate(field, value):
    result = run("cable-pull", example(**{field: value}))
    assert result.status == "invalid_input" and not result.data


def test_exact_extreme_values_are_independent_of_ambient_decimal_context():
    request = example(length_ft="999999999999.999999999999",
                      cable_weight_lbf_per_ft="999999999999.999999999999",
                      dynamic_friction_coefficient="999999999999.999999999999",
                      incoming_tension_lbf="0.000000000001")
    expected = (Fraction(request["length_ft"]) * Fraction(request["cable_weight_lbf_per_ft"])
                * Fraction(request["dynamic_friction_coefficient"]) + Fraction(request["incoming_tension_lbf"]))
    with localcontext() as context:
        context.prec = 4
        result = run("cable-pull", request)
        assert result.status == "completed" and context.prec == 4
    assert Fraction(result.data["values"]["outgoing_tension_lbf"]) == expected


def test_sheet_keeps_inputs_precision_sources_and_limits_without_active_markup():
    hostile = '<script>bad()</script>\n[approve](javascript:bad)'
    request = example(cable_description=hostile, scenario_id=hostile,
                      friction_source_ref="https://[malformed", source_refs=[hostile])
    result = run("cable-pull", request)
    assert result.status == "completed"
    sheet = result.data["markdown"]
    for text in ["100 ft", "2 lbf/ft", "0.4 dimensionless", "25 lbf", "100-digit Decimal",
                 "E-7 and E-16", "qualified technical review", "engineering use", "No sidewall pressure",
                 "no limit check was made", "horizontal straight conduit"]:
        assert text.lower() in sheet.replace("\\", "").lower()
    assert "<script>" not in sheet and "[approve](javascript:" not in sheet
    assert result.data["record"]["input_snapshot"]["cable_description"] == hostile


def test_real_cli_json_markdown_schema_and_input_preservation(tmp_path):
    path = tmp_path / "fictional input.json"
    path.write_text(json.dumps(example()), encoding="utf-8")
    before = path.read_bytes()
    prefix = [sys.executable, "-m", "ohmni_fieldcraft.cli.main"]
    command = prefix + ["calculate", "cable-pull", "--input", str(path)]
    result = subprocess.run(command, capture_output=True, text=True, timeout=15, check=True, encoding="utf-8")
    envelope = json.loads(result.stdout)
    sheet = subprocess.run(command + ["--format", "markdown"], capture_output=True, text=True, timeout=15, check=True, encoding="utf-8")
    assert sheet.stdout.rstrip() == envelope["data"]["markdown"].rstrip()
    schema = subprocess.run(prefix + ["tools", "cable-pull"], capture_output=True, text=True, timeout=15, check=True, encoding="utf-8")
    assert json.loads(schema.stdout)["input_schema"]["title"] == "CablePullInput"
    assert run("cable-pull", TOOLS["cable-pull"].example).status == "completed"
    assert path.read_bytes() == before and list(tmp_path.iterdir()) == [path]


def test_cli_paired_export_can_be_replayed_and_does_not_overwrite(tmp_path):
    path = tmp_path / "input.json"
    path.write_text(json.dumps(example()), encoding="utf-8")
    destination = tmp_path / "saved"
    command = [sys.executable, "-m", "ohmni_fieldcraft.cli.main", "calculate", "cable-pull",
               "--input", str(path), "--output-directory", str(destination)]
    first = subprocess.run(command, capture_output=True, text=True, timeout=15, check=True, encoding="utf-8")
    envelope = json.loads(first.stdout)
    paths = {Path(value).name: Path(value) for value in envelope["artifact_refs"]}
    saved = json.loads(paths["result.json"].read_text(encoding="utf-8"))
    assert saved == envelope["data"]
    assert paths["sheet.md"].read_text(encoding="utf-8") == saved["markdown"]
    replay = run("cable-pull", json.loads(paths["input.json"].read_text(encoding="utf-8")))
    assert replay.data == saved
    paths["sheet.md"].write_text("Electrician review notes; preserve", encoding="utf-8")
    second = subprocess.run(command, capture_output=True, text=True, timeout=15, check=False, encoding="utf-8")
    assert second.returncode == 4 and json.loads(second.stdout)["status"] == "conflict"
    assert paths["sheet.md"].read_text(encoding="utf-8") == "Electrician review notes; preserve"
