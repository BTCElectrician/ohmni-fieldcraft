"""Independent numerical controls for the published study tools."""

from copy import deepcopy
from decimal import Decimal

import pytest

from ohmni_fieldcraft.services import visual as visual_service
from ohmni_fieldcraft.services.tools import TOOLS, run


def study(name, **overrides):
    payload = deepcopy(TOOLS[name].example)
    payload.update(overrides)
    result = run(name, payload)
    assert result.status == "completed", result.errors
    return result.data


@pytest.mark.parametrize(
    ("voltage", "current", "expected"),
    [(240, 175, "42"), (208, 175, "63.046649395507")],
)
def test_schneider_fa101694_power_examples(voltage, current, expected):
    # Schneider displays the balanced example rounded to 63.05 kVA.
    single = voltage == 240
    values = study(
        "electrical-power",
        voltage_v=str(voltage),
        value=str(current),
        system="single_phase" if single else "balanced_three_phase",
        voltage_basis="across_single_phase_load" if single else "line_to_line",
    )["values"]
    assert values["apparent_power_kva"] == expected
    assert values["current_a"] == str(current)


@pytest.mark.parametrize(("part", "expected"), [
    ("belden-2412-0061000-rev-0.790", "5.017600"),
    ("southwire-22968278-spec10003", "1.742400"),
])
def test_exact_product_references_match_published_diameter(part, expected, monkeypatch):
    monkeypatch.setattr(visual_service, "today", lambda: "2026-12-16")
    # With a one-inch ID and one cable, 100 times the published OD squared is the fill.
    data = study(
        "conduit-fill-picture", raceway_inner_diameter_in="1",
        groups=[{"label": "Checked part", "count": 1, "product_id": part}],
    )
    assert data["values"]["fill_percent"] == expected
    assert part in data["evidence"]["reference_versions"]


def test_conduit_limit_compares_positive_area_that_disappears_from_display():
    # The half-diameter conductor alone uses exactly 25%; any second conductor adds area.
    groups = [
        {"label": "Half-diameter", "count": 1, "diameter_in": "50000000000", "source_ref": "control"},
        {"label": "Second", "count": 1, "diameter_in": "0.000000000001", "source_ref": "control"},
    ]
    control = {
        "raceway_inner_diameter_in": "100000000000",
        "allowed_fill_percent": "25",
        "rule_source_ref": "supplied numerical boundary",
    }
    equality = study("conduit-fill-picture", groups=groups[:1], **control)["values"]
    above = study("conduit-fill-picture", groups=groups, **control)["values"]
    assert equality["fill_percent"] == above["fill_percent"] == "25.000000"
    assert equality["within_supplied_limit"] is True
    assert above["within_supplied_limit"] is False


def test_concrete_rounds_half_a_hundredth_only_after_exact_cancellation():
    # (1,000,000,000.000000001 × 1.000000000001 × 1) minus the supplied
    # displacement leaves 0.135000000000000000001 ft³, just over 0.005 yd³.
    values = study(
        "concrete-volume", width_ft="1000000000.000000001", height_ft="1.000000000001",
        length_ft="1", displacement_ft3="999999999.866000001", allowance_fraction="0",
    )
    assert Decimal(values["gross_ft3"]) == Decimal("1000000000.001000001000000000001")
    assert values["net_yd3"] == values["total_yd3"] == "0.01"


def test_concrete_handles_large_dimensions_within_the_input_contract():
    values = study(
        "concrete-volume", width_ft="10000000000", height_ft="10000000000",
        length_ft="10000000000", extra_ft3="0.135", allowance_fraction="0",
    )
    # Decimal cents can be checked independently with the exact quotient and remainder.
    whole_cents, remainder = divmod(100 * 10**30, 27)
    expected = whole_cents + int(2 * remainder + 27 >= 54)
    assert Decimal(values["total_yd3"]) == Decimal(f"{expected // 100}.{expected % 100:02}")
