"""Independent slope signs, vertical limits, negative-tension stops and CLI acceptance."""

import json
import math
import subprocess
import sys
from decimal import ROUND_DOWN, ROUND_UP, Decimal, localcontext
from pathlib import Path

import pytest

from ohmni_fieldcraft.contracts.cable_incline import CableInclineInput
from ohmni_fieldcraft.services.cable_incline import cable_incline
from ohmni_fieldcraft.services.tools import run

ROOT = Path(__file__).resolve().parents[2]


def example(**changes):
    request = json.loads((ROOT / "examples/calculations/cable-incline.json").read_text(encoding="utf-8"))
    request.update(changes)
    return request


def test_independent_30_degree_uphill_and_zero_degree_agreement():
    result = cable_incline(CableInclineInput(**example()))
    expected = 25 + 200 * (0.4 * math.sqrt(3) / 2 + 0.5)
    assert float(result.values.outgoing_tension_lbf) == pytest.approx(expected, abs=1e-10, rel=0)
    assert result.values.outgoing_tension_lbf == "194.282032302755"
    assert result.values.signed_gravity_tension_lbf == "100"
    assert result.values.disposition == "straight_section_arithmetic_only"
    for direction in ["up_slope", "down_slope"]:
        flat = cable_incline(CableInclineInput(**example(slope_angle_deg="0", pull_direction=direction)))
        straight = run("cable-pull", {"section_kind": "horizontal_straight_conduit", "configuration": "one_cable",
                       "motion": "continuous_dynamic_pull", "scenario_id": "zero-slope comparison", "cable_description": "fictional",
                       "length_ft": "100", "cable_weight_lbf_per_ft": "2", "dynamic_friction_coefficient": "0.4",
                       "incoming_tension_lbf": "25", "length_source_ref": "fictional", "cable_weight_source_ref": "fictional",
                       "friction_source_ref": "fictional", "incoming_tension_source_ref": "fictional", "source_refs": ["control"]})
        assert Decimal(flat.values.outgoing_tension_lbf) == Decimal(straight.data["values"]["outgoing_tension_lbf"])
        assert flat.values.signed_gravity_tension_lbf == "0"


@pytest.mark.parametrize("angle", ["30", "45", "60"])
def test_up_down_gravity_sign_and_positive_friction(angle):
    up = cable_incline(CableInclineInput(**example(slope_angle_deg=angle, incoming_tension_lbf="300")))
    down = cable_incline(CableInclineInput(**example(slope_angle_deg=angle, incoming_tension_lbf="300", pull_direction="down_slope")))
    expected_gravity = 200 * math.sin(math.radians(float(angle)))
    assert float(up.values.signed_gravity_tension_lbf) == pytest.approx(expected_gravity, abs=1e-10, rel=0)
    assert float(down.values.signed_gravity_tension_lbf) == pytest.approx(-expected_gravity, abs=1e-10, rel=0)
    assert up.values.friction_tension_lbf == down.values.friction_tension_lbf
    assert Decimal(up.values.friction_tension_lbf) > 0
    assert float(up.values.outgoing_tension_lbf) - float(down.values.outgoing_tension_lbf) == pytest.approx(2 * expected_gravity, abs=1e-10, rel=0)


def test_vertical_exact_gravity_limit_and_friction_independence():
    for coefficient in ["0.1", "0.9", "1.2"]:
        up = cable_incline(CableInclineInput(**example(slope_angle_deg="90", dynamic_friction_coefficient=coefficient)))
        down = cable_incline(CableInclineInput(**example(slope_angle_deg="90", incoming_tension_lbf="300",
                             dynamic_friction_coefficient=coefficient, pull_direction="down_slope")))
        assert up.values.outgoing_tension_lbf == "225" and down.values.outgoing_tension_lbf == "100"
        assert up.values.friction_tension_lbf == down.values.friction_tension_lbf == "0"
        assert up.values.signed_gravity_tension_lbf == "200" and down.values.signed_gravity_tension_lbf == "-200"


@pytest.mark.parametrize(("incoming", "diagnostic"), [("25", "-175"), ("200", "0"), ("199.999999999999", "-0.000000000001")])
def test_nonpositive_equation_result_is_diagnostic_and_never_physical_tension(incoming, diagnostic):
    result = cable_incline(CableInclineInput(**example(slope_angle_deg="90", pull_direction="down_slope",
                          incoming_tension_lbf=incoming, tension_limit_lbf="300", tension_limit_source_ref="fictional")))
    assert result.values.diagnostic_equation_outgoing_lbf == diagnostic
    assert result.values.outgoing_tension_lbf is None
    assert result.values.maximum_endpoint_tension_lbf is None
    assert result.values.exceeds_supplied_endpoint_tension_limit is None
    assert result.values.disposition == "withheld_nonpositive_tension"
    assert "not physical pulling tension" in result.markdown
    assert "Physical outgoing tension withheld" in result.markdown
    assert result.values.reasons and result.record.engineering_use_approved is False


def test_endpoint_ceiling_checks_uphill_outgoing_and_downhill_incoming():
    up = cable_incline(CableInclineInput(**example(tension_limit_lbf="150", tension_limit_source_ref="fictional")))
    down = cable_incline(CableInclineInput(**example(incoming_tension_lbf="300", pull_direction="down_slope",
                          tension_limit_lbf="280", tension_limit_source_ref="fictional")))
    assert up.values.exceeds_supplied_endpoint_tension_limit is True
    assert Decimal(down.values.outgoing_tension_lbf) < 280
    assert down.values.maximum_endpoint_tension_lbf == "300"
    assert down.values.exceeds_supplied_endpoint_tension_limit is True
    boundary = cable_incline(CableInclineInput(**example(slope_angle_deg="90", tension_limit_lbf="225", tension_limit_source_ref="fictional")))
    assert boundary.values.exceeds_supplied_endpoint_tension_limit is False
    assert cable_incline(CableInclineInput(**example())).values.exceeds_supplied_endpoint_tension_limit is None


def test_positive_tiny_exit_and_decimal_context_are_preserved():
    request = example(slope_angle_deg="90", pull_direction="down_slope", incoming_tension_lbf="200.000000000001")
    baseline = cable_incline(CableInclineInput(**request))
    assert baseline.values.outgoing_tension_lbf == "0.000000000001"
    for rounding in [ROUND_DOWN, ROUND_UP]:
        with localcontext() as context:
            context.prec = 4
            context.rounding = rounding
            assert cable_incline(CableInclineInput(**request)) == baseline
            assert context.prec == 4 and context.rounding == rounding


@pytest.mark.parametrize("field", ["incoming_tension_lbf", "cable_weight_lbf_per_ft", "dynamic_friction_coefficient", "section_length_ft"])
def test_missing_required_input_does_not_get_guessed(field):
    request = example()
    del request[field]
    result = run("cable-incline", request)
    assert result.status == "incomplete" and result.questions[0].field_path == field
    assert not result.data


@pytest.mark.parametrize(("field", "value"), [
    ("section_kind", "bend"), ("configuration", "three_cables"), ("motion", "restart"),
    ("slope_angle_deg", "31"), ("slope_angle_deg", "30.0"), ("slope_angle_deg", "-30"),
    ("pull_direction", "automatic"), ("section_length_ft", "0"), ("cable_weight_lbf_per_ft", "0"),
    ("incoming_tension_lbf", "-1"), ("incoming_tension_lbf", 25), ("dynamic_friction_coefficient", "0"),
    ("tension_limit_lbf", "100"), ("tension_limit_source_ref", "without value"), ("geometry_source_ref", " "),
])
def test_unsupported_inputs_do_not_produce_a_tension(field, value):
    result = run("cable-incline", example(**{field: value}))
    assert result.status == "invalid_input" and not result.data


def test_cli_uphill_and_withheld_downhill_keep_paired_evidence(tmp_path):
    prefix = [sys.executable, "-m", "ohmni_fieldcraft.cli.main"]
    for direction in ["up_slope", "down_slope"]:
        path = tmp_path / f"{direction}.json"
        path.write_text(json.dumps(example(slope_angle_deg="90", pull_direction=direction)), encoding="utf-8")
        result = subprocess.run(prefix + ["calculate", "cable-incline", "--input", str(path),
                                "--output-directory", str(tmp_path / "saved")], capture_output=True, text=True, timeout=15, check=True, encoding="utf-8")
        envelope = json.loads(result.stdout)
        paths = {Path(value).name: Path(value) for value in envelope["artifact_refs"]}
        assert paths["sheet.md"].read_text(encoding="utf-8") == envelope["data"]["markdown"]
        assert json.loads(paths["result.json"].read_text(encoding="utf-8")) == envelope["data"]
        assert run("cable-incline", json.loads(paths["input.json"].read_text(encoding="utf-8"))).data == envelope["data"]
        if direction == "down_slope":
            assert envelope["data"]["values"]["outgoing_tension_lbf"] is None
            assert envelope["data"]["values"]["disposition"] == "withheld_nonpositive_tension"
