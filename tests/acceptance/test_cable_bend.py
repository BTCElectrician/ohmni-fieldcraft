"""Full horizontal bend mechanics, independent high-precision benchmarks and pressure handoff."""

import json
import math
import subprocess
import sys
from decimal import ROUND_DOWN, ROUND_UP, Decimal, localcontext
from pathlib import Path

import pytest

from ohmni_fieldcraft.contracts.cable_bend import CableBendInput
from ohmni_fieldcraft.contracts.cable_sidewall import CableSidewallInput
from ohmni_fieldcraft.services.cable_bend import cable_bend
from ohmni_fieldcraft.services.cable_sidewall import cable_sidewall
from ohmni_fieldcraft.services.tools import run

ROOT = Path(__file__).resolve().parents[2]


def example(**changes):
    request = json.loads((ROOT / "examples/calculations/cable-bend.json").read_text(encoding="utf-8"))
    request.update(changes)
    return request


def test_independent_mpmath_110_digit_expected_results():
    # Derived outside implementation with mpmath 1.3.0, 110-digit precision.
    # Full E-10 gives 196.932735634659006410867802319452... lbf, unlike E-15.
    result = cable_bend(CableBendInput(**example()))
    assert result.values.outgoing_tension_lbf == "196.932735634659"
    assert result.values.added_tension_lbf == "91.932735634659"
    assert result.values.sidewall_pressure_lbf_per_ft == "65.644245211553"
    assert result.values.sidewall_method_id == "P02.cable-sidewall-single.v1"
    assert result.values.exceeds_supplied_tension_limit is None
    assert result.values.exceeds_supplied_pressure_limit is None
    assert len(result.values.missing_information) == 2
    assert result.record.engineering_use_approved is False
    assert result.values.disposition == "horizontal_bend_arithmetic_only"
    assert "105 × cosh(0.4 × (90 × π / 180))" in result.markdown


def test_zero_incoming_tension_keeps_weight_term_instead_of_zero_exponential_estimate():
    result = cable_bend(CableBendInput(**example(incoming_tension_lbf="0")))
    assert result.values.outgoing_tension_lbf == "4.022903989483"
    assert result.values.sidewall_pressure_lbf_per_ft == "1.340967996494"


@pytest.mark.parametrize(("weight", "mu", "angle", "radius", "incoming"), [
    ("1.5", "0.35", "45", "2.5", "200"), ("2", "1.2", "180", "3", "0"),
    ("0.1", "0.01", "1", "0.5", "5"),
])
def test_different_geometry_against_independent_standard_math(weight, mu, angle, radius, incoming):
    t, w, r = float(incoming), float(weight), float(radius)
    x = float(mu) * math.radians(float(angle))
    expected = t * math.cosh(x) + math.sinh(x) * math.hypot(t, w * r)
    result = cable_bend(CableBendInput(**example(cable_weight_lbf_per_ft=weight,
                       dynamic_friction_coefficient=mu, bend_angle_deg=angle,
                       bend_radius_ft=radius, incoming_tension_lbf=incoming)))
    assert float(result.values.outgoing_tension_lbf) == pytest.approx(expected, rel=1e-12, abs=1e-10)
    assert float(result.values.sidewall_pressure_lbf_per_ft) == pytest.approx(expected / r, rel=1e-12, abs=1e-10)


def test_unrounded_bend_tension_reaches_shared_pressure_kernel_and_ceilings():
    result = cable_bend(CableBendInput(**example(tension_limit_lbf="196.932735634659",
                       tension_limit_source_ref="fictional precision boundary",
                       pressure_limit_lbf_per_ft="65.644245211553",
                       pressure_limit_source_ref="fictional precision boundary")))
    assert result.values.exceeds_supplied_tension_limit is True
    assert result.values.exceeds_supplied_pressure_limit is True
    # The rounded exported tension would lose the original boundary exceedance.
    rounded = cable_sidewall(CableSidewallInput(configuration="one_cable_or_common_jacket",
                            tension_basis="outgoing_bend_tension", scenario_id="precision control",
                            cable_description="fictional", outgoing_tension_lbf=result.values.outgoing_tension_lbf,
                            bend_radius_ft="3", tension_source_ref="rounded control only",
                            radius_source_ref="fictional", pressure_limit_lbf_per_ft="65.644245211553",
                            pressure_limit_source_ref="fictional", source_refs=["precision control"]))
    assert rounded.values.exceeds_supplied_pressure_limit is False


def test_context_isolation_small_angle_and_largest_supported_values():
    baseline = cable_bend(CableBendInput(**example()))
    for rounding in [ROUND_UP, ROUND_DOWN]:
        with localcontext() as context:
            context.prec = 4
            context.rounding = rounding
            assert cable_bend(CableBendInput(**example())) == baseline
            assert context.prec == 4 and context.rounding == rounding
    tiny = cable_bend(CableBendInput(**example(bend_angle_deg="0.000000000001",
                     dynamic_friction_coefficient="0.000000000001")))
    assert Decimal(tiny.values.outgoing_tension_lbf) == 105
    largest = "999999999999.999999999999"
    large = cable_bend(CableBendInput(**example(incoming_tension_lbf=largest,
                      cable_weight_lbf_per_ft=largest, bend_radius_ft=largest,
                      bend_angle_deg="180", dynamic_friction_coefficient="10")))
    assert Decimal(large.values.outgoing_tension_lbf).is_finite()
    assert Decimal(large.values.sidewall_pressure_lbf_per_ft).is_finite()


@pytest.mark.parametrize("field", ["incoming_tension_lbf", "cable_weight_lbf_per_ft", "dynamic_friction_coefficient", "bend_angle_deg", "bend_radius_ft"])
def test_unknown_required_inputs_return_questions(field):
    request = example()
    del request[field]
    result = run("cable-bend", request)
    assert result.status == "incomplete" and result.questions[0].field_path == field
    assert not result.data


@pytest.mark.parametrize(("field", "value"), [
    ("geometry", "vertical_concave_up"), ("configuration", "three_cables"), ("motion", "restart"),
    ("bend_angle_deg", "0"), ("bend_angle_deg", "180.000000000001"), ("bend_radius_ft", "0"),
    ("dynamic_friction_coefficient", "0"), ("dynamic_friction_coefficient", "10.000000000001"),
    ("incoming_tension_lbf", "-1"), ("incoming_tension_lbf", "1e2"), ("incoming_tension_lbf", 105),
    ("cable_weight_lbf_per_ft", "0"), ("tension_limit_lbf", "500"),
    ("pressure_limit_source_ref", "without value"), ("geometry_source_ref", " "), ("source_refs", [" "]),
])
def test_unsupported_geometry_numbers_and_unsourced_limits_return_no_result(field, value):
    result = run("cable-bend", example(**{field: value}))
    assert result.status == "invalid_input" and not result.data


def test_cli_original_and_what_if_paired_results(tmp_path):
    prefix = [sys.executable, "-m", "ohmni_fieldcraft.cli.main"]
    outputs = []
    for name, radius in [("original", "3"), ("what-if", "6")]:
        path = tmp_path / f"{name}.json"
        path.write_text(json.dumps(example(bend_radius_ft=radius)), encoding="utf-8")
        command = prefix + ["calculate", "cable-bend", "--input", str(path)]
        result = subprocess.run(command + ["--output-directory", str(tmp_path / "saved")],
                                capture_output=True, text=True, timeout=15, check=True, encoding="utf-8")
        data = json.loads(result.stdout)["data"]
        paths = {Path(value).name: Path(value) for value in json.loads(result.stdout)["artifact_refs"]}
        assert json.loads(paths["result.json"].read_text(encoding="utf-8")) == data
        assert paths["sheet.md"].read_text(encoding="utf-8") == data["markdown"]
        assert run("cable-bend", json.loads(paths["input.json"].read_text(encoding="utf-8"))).data == data
        sheet = subprocess.run(command + ["--format", "markdown"], capture_output=True, text=True, timeout=15, check=True, encoding="utf-8")
        assert sheet.stdout.rstrip() == data["markdown"].rstrip()
        outputs.append(data)
    assert outputs[0]["values"]["outgoing_tension_lbf"] == "196.932735634659"
    assert outputs[1]["values"]["outgoing_tension_lbf"] == "197.276158118599"
    assert outputs[1]["values"]["sidewall_pressure_lbf_per_ft"] == "32.879359686433"
