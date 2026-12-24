import json
import sys
from pathlib import Path

import pytest

from ohmni_calc import REGISTRY, tables
from ohmni_fieldcraft.cli.main import main

NAME = "commercial-service-study"


@pytest.fixture
def run_cli(tmp_path, monkeypatch, capsys):
    def calculate(request):
        input_file = tmp_path / "request.json"
        input_file.write_text(json.dumps(request), encoding="utf-8")
        monkeypatch.setattr(
            sys, "argv", ["fieldcraft", "calculate", NAME, "--input", str(input_file), "--output-directory", str(tmp_path)],
        )
        with pytest.raises(SystemExit) as exit_status:
            main()
        assert exit_status.value.code == 0
        return json.loads(capsys.readouterr().out)

    return calculate


@pytest.mark.parametrize(
    ("skipped_table", "field", "value", "held_check"),
    [
        ("ampacity_cu", "phase_conductor_size", "250", "Conductor ampacity"),
        ("standard_ocpd", "service_device_a", None, "Direct service protection"),
    ],
)
def test_unsupported_comparison_does_not_register_its_unused_table(
    skipped_table, field, value, held_check, monkeypatch, run_cli,
):
    request = dict(REGISTRY[NAME]["example"], **{field: value})
    monkeypatch.delitem(tables.TABLES[skipped_table], "values")
    packet = run_cli(request)
    data = packet["data"]
    assert data["edition_basis"]["state"] == "hold"
    assert skipped_table not in data["edition_table_evidence"]
    assert next(check["state"] for check in data["checks"] if check["name"] == held_check) == "hold"
    sheet = next(Path(ref) for ref in packet["artifact_refs"] if ref.endswith("sheet.md")).read_text(encoding="utf-8")
    # The unused table leaves the code basis resolved, so only the held check keeps the conclusion open.
    assert "OVERALL CONCLUSION OPEN" in sheet and f"[HOLD] {held_check}." in sheet


@pytest.mark.parametrize("edition", [2017, 2023])
@pytest.mark.parametrize(
    ("exclusion_basis", "neutral_harmonics"),
    [
        (None, "0"),
        ("Fictional schedule records imbalance only and no predominant nonlinear load", "1"),
    ],
)
def test_three_current_carrying_conductors_holds_without_supported_exclusion(
    edition, exclusion_basis, neutral_harmonics, run_cli,
):
    request = dict(
        REGISTRY[NAME]["example"],
        nec_edition=edition,
        load_basis_edition=edition,
        load_basis=f"Fictional complete {edition} demand schedule",
        current_carrying_conductors=3,
        neutral_exclusion_basis=exclusion_basis,
        neutral_harmonic_bound_a=neutral_harmonics,
    )
    data = run_cli(request)["data"]
    assert data["edition_basis"]["state"] == "hold"
    assert "phase_fundamental_a" in data["answer"]
    assert "phase_adjusted_ampacity_a" not in data["answer"]
    checks = {check["name"]: check["state"] for check in data["checks"]}
    assert checks["Neutral exclusion from conductor count"] == "hold"
    assert checks["Direct service protection"] == "hold"


@pytest.mark.parametrize("confirmation", [None, False, "true"])
def test_fault_comparisons_require_explicit_complete_terminal_basis(confirmation, run_cli):
    example = REGISTRY[NAME]["example"]
    fault = dict(example["fault"], source="Fictional transformer-secondary estimate without service-terminal study")
    del fault["complete_terminal_basis_confirmed"]
    if confirmation is not None:
        fault["complete_terminal_basis_confirmed"] = confirmation

    data = run_cli(dict(example, fault=fault))["data"]

    assert data["edition_basis"]["state"] == "hold"
    assert data["answer"]["phase_adjusted_ampacity_a"] == "76"
    checks = {check["name"]: check for check in data["checks"]}
    assert checks["Available fault current and equipment ratings"]["state"] == "hold"
    assert "70 A candidate" in checks["Direct service protection"]["detail"]
    assert "Device interrupting rating" not in checks
    assert "Equipment SCCR threshold" not in checks


def test_a_ceiling_a_hair_under_the_candidate_never_prints_equal_to_it():
    # A 69.996 A equipment limit is under the 70 A candidate: a FAIL, so the ceiling does not print as 70 A.
    import ohmni_calc

    def direct(limit):
        r = ohmni_calc.run(NAME, dict(REGISTRY[NAME]["example"], service_equipment_limit_a=limit))
        return next((c.state, c.detail) for c in r.checks if c.name == "Direct service protection")

    assert direct("69.996") == ("fail", "70 A candidate; needs the 60 A ordinary service minimum; "
                                        "69.996 A conductor/equipment ceiling")
    assert direct("70") == ("pass", "70 A candidate; needs the 60 A ordinary service minimum; "
                                    "70 A conductor/equipment ceiling")


@pytest.mark.parametrize(("field", "value", "said"), [
    ("power_factor", "abc", "Supply power_factor for load row 2 as a plain decimal"),
    ("power_factor", [1], "Supply power_factor for load row 2 as a nonnegative number."),
    ("apparent_va", "lots", "Supply apparent_va for load row 2 as a plain decimal"),
    ("connection", "A-X", "Load row 2 needs a supported phase connection"),
])
def test_a_bad_load_value_names_its_row(field, value, said):
    import copy

    import ohmni_calc

    request = copy.deepcopy(REGISTRY[NAME]["example"])
    request["loads"][1][field] = value
    with pytest.raises(ValueError, match="load row 2|Load row 2") as refused:
        ohmni_calc.run(NAME, request)
    assert str(refused.value).startswith(said)
