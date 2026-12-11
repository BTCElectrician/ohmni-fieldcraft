"""Independent route benchmarks, unrounded boundaries, reversal and explicit stop conditions."""

import json
import subprocess
import sys
from copy import deepcopy
from decimal import ROUND_DOWN, ROUND_UP, localcontext
from pathlib import Path

import pytest

from ohmni_fieldcraft.contracts.cable_route import CableRouteInput
from ohmni_fieldcraft.services.cable_route import cable_route
from ohmni_fieldcraft.services.tools import run

ROOT = Path(__file__).resolve().parents[2]


def example(**changes):
    request = json.loads((ROOT / "examples/calculations/cable-route.json").read_text(encoding="utf-8"))
    request.update(changes)
    return request


def slope(**changes):
    request = example(geometry="collinear_straight_slope", slope_angle_deg="90", forward_slope_direction="up_slope",
                      sections=[{"kind": "straight", "label": label, "length_ft": "50", "geometry_source_ref": "fictional collinear path"}
                                for label in ["Lower half", "Upper half"]])
    request.update(changes)
    return request


def test_mpmath_independent_sequence_and_retained_source_order():
    # Independently evaluated at 110 digits using mpmath 1.3.0: final
    # 236.9327356346590064108678023194521207212959002538544972344... lbf.
    request = example()
    original = deepcopy(request)
    result = cable_route(CableRouteInput(**request))
    assert result.values.disposition == "route_arithmetic_only"
    assert result.values.final_tension_lbf == "236.932735634659"
    assert result.values.sections_evaluated == result.values.sections_total == 3
    assert [step.original_section_index for step in result.values.steps] == [1, 2, 3]
    assert result.values.steps[0].outgoing_tension_lbf == "105"
    assert result.values.steps[1].outgoing_tension_lbf == "196.932735634659"
    assert result.values.steps[1].sidewall_pressure_lbf_per_ft == "65.644245211553"
    assert "105 × cosh(0.4 × (90 × π / 180))" in result.markdown
    assert "196.932735634659 + 2 × 50" in result.markdown
    assert "next section receives the unrounded result" in result.markdown
    assert len(result.values.missing_information) == 2
    assert result.record.engineering_use_approved is False and request == original


def test_unrounded_state_survives_bend_to_later_straight_limit_boundary():
    result = cable_route(CableRouteInput(**example(tension_limit_lbf="236.932735634659",
                         tension_limit_source_ref="fictional precision control")))
    assert result.values.steps[-1].outgoing_tension_lbf == "236.932735634659"
    assert result.values.steps[-1].exceeds_supplied_tension_limit is True
    assert result.values.disposition == "halted_supplied_limit_exceeded"
    assert result.values.final_tension_lbf is None


def test_pressure_ceiling_stops_before_following_section():
    result = cable_route(CableRouteInput(**example(pressure_limit_lbf_per_ft="65.644245211553",
                         pressure_limit_source_ref="fictional precision control")))
    assert result.values.sections_evaluated == 2
    assert result.values.steps[-1].exceeds_supplied_pressure_limit is True
    assert result.values.final_tension_lbf is None
    assert result.values.disposition == "halted_supplied_limit_exceeded"


def test_reverse_uses_new_entry_tension_and_reverses_supported_planar_order():
    result = cable_route(CableRouteInput(**example(direction="reverse", reverse_starting_tension_lbf="10",
                         reverse_starting_tension_source_ref="Separately confirmed reverse reel/feed tension",
                         reverse_geometry_confirmed=True)))
    assert [step.original_section_index for step in result.values.steps] == [3, 2, 1]
    assert result.values.steps[0].incoming_tension_lbf == "10"
    assert result.values.steps[0].outgoing_tension_lbf == "50"
    # Independent standard/high-precision expectation is checked separately from forward.
    assert result.values.final_tension_lbf == "173.963315872048"


def test_reverse_never_reuses_forward_start_or_assumes_path_validity():
    missing = run("cable-route", example(direction="reverse", reverse_geometry_confirmed=True))
    assert missing.status == "incomplete" and missing.questions[0].field_path == "reverse_starting_tension_lbf"
    for confirmation in [None, False]:
        result = cable_route(CableRouteInput(**example(direction="reverse", reverse_starting_tension_lbf="10",
                             reverse_starting_tension_source_ref="confirmed reverse entry", reverse_geometry_confirmed=confirmation)))
        assert result.values.disposition == "withheld_reverse_geometry"
        assert not result.values.steps and result.values.final_tension_lbf is None


def test_collinear_reverse_flips_gravity_and_keeps_section_order_evidence():
    forward = cable_route(CableRouteInput(**slope()))
    reverse = cable_route(CableRouteInput(**slope(direction="reverse", reverse_starting_tension_lbf="300",
                          reverse_starting_tension_source_ref="Separate reverse source", reverse_geometry_confirmed=True)))
    assert forward.values.final_tension_lbf == "225"
    assert reverse.values.final_tension_lbf == "100"
    assert [step.original_section_index for step in reverse.values.steps] == [2, 1]
    assert reverse.values.steps[0].outgoing_tension_lbf == "200"


def test_nonpositive_exit_stops_without_clamping_or_propagation():
    result = cable_route(CableRouteInput(**slope(direction="reverse", reverse_starting_tension_lbf="50",
                         reverse_starting_tension_source_ref="Separate reverse source", reverse_geometry_confirmed=True)))
    assert result.values.disposition == "halted_nonpositive_tension"
    assert result.values.sections_evaluated == 1
    assert result.values.steps[0].diagnostic_equation_outgoing_lbf == "-50"
    assert result.values.steps[0].outgoing_tension_lbf is None
    assert result.values.steps[0].maximum_endpoint_tension_lbf is None
    assert result.values.final_tension_lbf is None


def test_supplied_starting_limit_stops_before_any_section():
    result = cable_route(CableRouteInput(**example(tension_limit_lbf="20", tension_limit_source_ref="fictional")))
    assert result.values.disposition == "halted_supplied_limit_exceeded"
    assert result.values.sections_evaluated == 0 and not result.values.steps
    assert result.values.final_tension_lbf is None


def test_numeric_ceiling_is_reported_as_software_stop():
    section = {"kind": "horizontal_bend", "label": "fictional high-friction turn", "bend_angle_deg": "180",
               "bend_radius_ft": "3", "geometry_source_ref": "authored stress control"}
    result = cable_route(CableRouteInput(**example(dynamic_friction_coefficient="10", sections=[section] * 10)))
    assert result.values.disposition == "halted_numeric_domain"
    assert result.values.sections_evaluated < 10 and result.values.final_tension_lbf is None
    assert result.values.steps[-1].outgoing_tension_lbf is None
    assert "not a product limit" in result.values.reasons[0]


def test_caller_decimal_context_does_not_change_route():
    expected = cable_route(CableRouteInput(**example()))
    for rounding in [ROUND_UP, ROUND_DOWN]:
        with localcontext() as context:
            context.prec = 4
            context.rounding = rounding
            assert cable_route(CableRouteInput(**example())) == expected
            assert context.prec == 4 and context.rounding == rounding


@pytest.mark.parametrize(("field", "value"), [
    ("geometry", "mixed_slope_route"), ("configuration", "three_cables"), ("motion", "restart"),
    ("direction", "auto_compare"), ("forward_starting_tension_lbf", "-1"),
    ("reverse_starting_tension_lbf", "10"), ("tension_limit_lbf", "100"),
    ("dynamic_friction_coefficient", "10.000000000001"), ("source_refs", [" "]),
    ("sections", []),
])
def test_invalid_scope_or_unsourced_fields_return_no_route(field, value):
    result = run("cable-route", example(**{field: value}))
    assert result.status == "invalid_input" and not result.data


def test_vertical_bends_and_hidden_slope_changes_are_rejected():
    request = example()
    request["sections"][1]["kind"] = "vertical_concave_up_bend"
    assert run("cable-route", request).status == "invalid_input"
    request = slope()
    request["sections"][1]["slope_angle_deg"] = "30"
    assert run("cable-route", request).status == "invalid_input"
    request = slope()
    request["sections"] = example()["sections"]
    assert run("cable-route", request).status == "invalid_input"


def test_cli_pairing_and_source_snapshot_keep_all_sections(tmp_path):
    path = tmp_path / "synthetic route.json"
    path.write_text(json.dumps(example()), encoding="utf-8")
    before = path.read_bytes()
    prefix = [sys.executable, "-m", "ohmni_fieldcraft.cli.main"]
    command = prefix + ["calculate", "cable-route", "--input", str(path)]
    result = subprocess.run(command + ["--output-directory", str(tmp_path / "saved")],
                            capture_output=True, text=True, timeout=15, check=True, encoding="utf-8")
    envelope = json.loads(result.stdout)
    paths = {Path(value).name: Path(value) for value in envelope["artifact_refs"]}
    assert paths["sheet.md"].read_text(encoding="utf-8") == envelope["data"]["markdown"]
    assert json.loads(paths["result.json"].read_text(encoding="utf-8")) == envelope["data"]
    assert run("cable-route", json.loads(paths["input.json"].read_text(encoding="utf-8"))).data == envelope["data"]
    sheet = subprocess.run(command + ["--format", "markdown"], capture_output=True, text=True, timeout=15, check=True, encoding="utf-8")
    assert sheet.stdout.rstrip() == envelope["data"]["markdown"].rstrip()
    assert path.read_bytes() == before
