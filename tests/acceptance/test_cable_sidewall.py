"""Independent E-20 arithmetic, source gaps, limits and real CLI pairing."""

import hashlib
import json
import subprocess
import sys
from copy import deepcopy
from decimal import ROUND_DOWN, ROUND_UP, Decimal, localcontext
from fractions import Fraction
from pathlib import Path

import pytest

from ohmni_fieldcraft.contracts.cable_sidewall import CableSidewallInput
from ohmni_fieldcraft.services.cable_sidewall import cable_sidewall
from ohmni_fieldcraft.services.tools import run

ROOT = Path(__file__).resolve().parents[2]


def example(**changes):
    request = json.loads((ROOT / "examples/calculations/cable-sidewall.json").read_text(encoding="utf-8"))
    request.update(changes)
    return request


def test_independently_derived_example_and_receipt():
    request = example()
    original = deepcopy(request)
    result = cable_sidewall(CableSidewallInput(**request)).model_dump(mode="json")
    assert Decimal(result["values"]["sidewall_pressure_lbf_per_ft"]) == 200
    assert result["values"]["disposition"] == "bend_sidewall_arithmetic_only"
    assert result["values"]["exceeds_supplied_pressure_limit"] is None
    assert "no limit check was made" in result["values"]["missing_information"][0]
    assert result["record"]["engineering_use_approved"] is False
    assert request == original
    record = result["record"]
    encoded = json.dumps(record["input_snapshot"], sort_keys=True, separators=(",", ":")).encode()
    assert hashlib.sha256(encoded).hexdigest() == record["input_sha256"]
    reference = ROOT / "src/ohmni_fieldcraft/resources/references/cable-sidewall-v1.json"
    assert hashlib.sha256(reference.read_bytes()).hexdigest() == record["reference_sha256"]
    assert "600 lbf / 3 ft ≈ 200 lbf/ft" in result["markdown"]


def test_repeating_quotient_radius_scaling_and_context_isolation():
    expected = Fraction(100, 3)
    baseline = cable_sidewall(CableSidewallInput(**example(outgoing_tension_lbf="100")))
    for rounding in [ROUND_DOWN, ROUND_UP]:
        with localcontext() as context:
            context.prec = 4
            context.rounding = rounding
            result = cable_sidewall(CableSidewallInput(**example(outgoing_tension_lbf="100")))
            assert result == baseline
            assert context.prec == 4 and context.rounding == rounding
    assert abs(Fraction(result.values.sidewall_pressure_lbf_per_ft) - expected) < Fraction(1, 2_000_000_000_000)
    doubled = cable_sidewall(CableSidewallInput(**example(bend_radius_ft="6")))
    assert doubled.values.sidewall_pressure_lbf_per_ft == "100"


@pytest.mark.parametrize(("ceiling", "exceeds"), [("200", False), ("199.999999999999", True), ("200.000000000001", False)])
def test_supplied_pressure_ceiling_is_only_a_comparison(ceiling, exceeds):
    result = cable_sidewall(CableSidewallInput(**example(
        pressure_limit_lbf_per_ft=ceiling, pressure_limit_source_ref="Fictional limit, no product authority")))
    assert result.values.exceeds_supplied_pressure_limit is exceeds
    assert result.values.disposition == "bend_sidewall_arithmetic_only"
    assert "does not establish" in result.markdown


def test_unrounded_ceiling_comparison_survives_equal_display():
    result = cable_sidewall(CableSidewallInput(**example(
        outgoing_tension_lbf="100", pressure_limit_lbf_per_ft="33.333333333333",
        pressure_limit_source_ref="Fictional precision boundary")))
    assert result.values.sidewall_pressure_lbf_per_ft == "33.333333333333"
    assert result.values.exceeds_supplied_pressure_limit is True


@pytest.mark.parametrize("field", ["outgoing_tension_lbf", "bend_radius_ft"])
def test_missing_geometry_or_outgoing_tension_never_gets_inferred(field):
    request = example()
    del request[field]
    result = run("cable-sidewall", request)
    assert result.status == "incomplete" and result.questions[0].field_path == field
    assert not result.data


@pytest.mark.parametrize(("field", "value"), [
    ("bend_radius_ft", "0"), ("bend_radius_ft", "-1"), ("bend_radius_ft", "36 in"),
    ("outgoing_tension_lbf", "1e3"), ("outgoing_tension_lbf", 600), ("outgoing_tension_lbf", True),
    ("configuration", "three_cables_cradled"), ("tension_basis", "incoming_bend_tension"),
    ("pressure_limit_lbf_per_ft", "0"), ("pressure_limit_lbf_per_ft", "500"),
    ("pressure_limit_source_ref", "source without value"), ("radius_source_ref", " "),
    ("source_refs", []), ("source_refs", [" "]), ("bend_angle", "90"),
])
def test_invalid_or_unsupported_cases_return_no_pressure(field, value):
    result = run("cable-sidewall", example(**{field: value}))
    assert result.status == "invalid_input" and not result.data


def test_source_labels_are_inert_and_returned_values_reproducible():
    hostile = '<script>bad</script>\n[approve](javascript:bad)'
    result = cable_sidewall(CableSidewallInput(**example(cable_description=hostile,
                            tension_source_ref="https://[malformed", source_refs=[hostile])))
    assert "<script>" not in result.markdown and "[approve](javascript:" not in result.markdown
    assert result.record.input_snapshot["cable_description"] == hostile
    assert "not psi" in result.markdown
    assert "straight-section result cannot stand in" in result.markdown.replace("\\", "")
    assert result == cable_sidewall(CableSidewallInput(**result.record.input_snapshot))


def test_real_cli_json_markdown_and_paired_export(tmp_path):
    path = tmp_path / "practice input.json"
    path.write_text(json.dumps(example()), encoding="utf-8")
    before = path.read_bytes()
    prefix = [sys.executable, "-m", "ohmni_fieldcraft.cli.main"]
    command = prefix + ["calculate", "cable-sidewall", "--input", str(path)]
    result = subprocess.run(command, capture_output=True, text=True, timeout=15, check=True, encoding="utf-8")
    data = json.loads(result.stdout)["data"]
    sheet = subprocess.run(command + ["--format", "markdown"], capture_output=True, text=True, timeout=15, check=True, encoding="utf-8")
    assert sheet.stdout.rstrip() == data["markdown"].rstrip()
    saved = subprocess.run(command + ["--output-directory", str(tmp_path / "saved")],
                           capture_output=True, text=True, timeout=15, check=True, encoding="utf-8")
    refs = {Path(value).name: Path(value) for value in json.loads(saved.stdout)["artifact_refs"]}
    assert json.loads(refs["result.json"].read_text(encoding="utf-8")) == data
    assert refs["sheet.md"].read_text(encoding="utf-8") == data["markdown"]
    assert run("cable-sidewall", json.loads(refs["input.json"].read_text(encoding="utf-8"))).data == data
    assert path.read_bytes() == before
