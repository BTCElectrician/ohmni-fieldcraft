"""Replay the two published scenarios without selecting the equipment."""

from decimal import Decimal
from pathlib import Path

from ohmni_fieldcraft.services.print_checks import PrintReview, run_review

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "print-review" / "pedestal-check.json"


def test_public_pedestal_scenarios_leave_supply_decision_open():
    packet = PrintReview.model_validate_json(EXAMPLE.read_text(encoding="utf-8"))
    result = run_review(packet)
    assert not result["release_authorized"]
    assert [v["status"] for v in result["checks"]] == ["completed", "completed", "conflict"]
    for check, voltage in zip(result["checks"][:2], (208, 240), strict=True):
        values = check["result"]["data"]["values"]
        assert Decimal(values["apparent_power_kva"]) == Decimal("16.6")
        assert abs(Decimal(values["current_a"]) * voltage - 16600) < Decimal("0.000001")
    assert result["checks"][2]["result"] is None


def test_missing_panel_sheet_prevents_both_comparisons():
    packet = PrintReview.model_validate_json(EXAMPLE.read_text(encoding="utf-8"))
    packet.sheets[-1].state = "missing"
    result = run_review(packet)
    assert all(row["result"] is None for row in result["checks"])
    assert not result["release_authorized"]
