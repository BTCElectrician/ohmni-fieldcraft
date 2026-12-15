"""Reconstructed readings from the fictional AHU-2 study, supplied by the host."""

import pytest

from ohmni_fieldcraft.documents.print_checks import review_files
from ohmni_fieldcraft.services.print_checks import PrintReview, run_review


@pytest.fixture
def packet():
    plan = {"document": "Power.pdf", "sheet": "E-201", "revision": "1"}
    basis = {"document": "Basis.pdf", "sheet": "E-001", "revision": "0"}
    route = {**plan, "locator": "AHU-2 keynote 1"}
    data = {**basis, "locator": "AHU-2 voltage drop basis"}
    return {
        "sheets": [{**sheet, "state": "current"} for sheet in (plan, basis)],
        "checks": [{
            "label": "AHU-2", "calculator": "voltage-drop-given-impedance", "basis": "printed",
            "sources": [route, data], "recheck": "Reopened both details and reread the values.",
            "inputs": {
                "scenario_id": "fictional", "system": "balanced_three_phase",
                "source_voltage_v": "480", "current_a": "63", "one_way_length_ft": "420",
                "resistance_ohm_per_1000ft": "0.510", "reactance_ohm_per_1000ft": "0.050",
                "power_factor_lagging": "0.88", "limit_percent": "3.0",
                "impedance_source_ref": "E-001 AHU-2", "limit_source_ref": "E-001 AHU-2",
            },
            "second_readings": {
                "source_voltage_v": {"value": "480", "unit": "V", "source": data},
                "current_a": {"value": "63", "unit": "A", "source": data},
                "one_way_length_ft": {"value": "420.00", "unit": "ft", "source": route},
                "resistance_ohm_per_1000ft": {"value": "0.51", "unit": "ohm/1000 ft", "source": data},
                "reactance_ohm_per_1000ft": {"value": "0.05", "unit": "ohm/1000 ft", "source": data},
                "power_factor_lagging": {"value": "0.88", "unit": "ratio", "source": data},
                "limit_percent": {"value": "3", "unit": "%", "source": data},
            },
        }],
    }


def review(packet):
    return run_review(PrintReview.model_validate(packet))["checks"][0]


def test_exact_decimals_match_and_keep_the_actual_comparison(packet):
    row = review(packet)
    assert row["status"] == "failed"
    assert row["result"]["data"]["values"]["exceeds_supplied_limit"] is True
    assert row["second_readings"]["one_way_length_ft"]["value"] == "420.00"
    check = packet["checks"][0]
    del check["inputs"]["limit_percent"], check["inputs"]["limit_source_ref"]
    del check["second_readings"]["limit_percent"]
    assert review(packet)["status"] == "completed"


def test_correct_issue_wrong_length_stops_before_calculating(packet, monkeypatch):
    check = packet["checks"][0]
    check["inputs"]["one_way_length_ft"] = "240"
    readings = check.pop("second_readings")
    legacy = review(packet)
    assert legacy["status"] == "completed" and "second_readings" not in legacy
    monkeypatch.setattr("ohmni_fieldcraft.services.print_checks.run",
                        lambda *args: pytest.fail("A conflict must stop before calculation."))
    check["second_readings"] = readings
    row = review(packet)
    assert row["status"] == "conflict" and row["result"] is None
    assert all(text in row["reason"] for text in ("240 ft", "420.00 ft", "E-201", "AHU-2 keynote 1"))


@pytest.mark.parametrize(("change", "status"), [
    ({"unit": "m"}, "conflict"), ({"unit": "FT"}, "conflict"),
    ({"value": "420.000000000001"}, "conflict"), ({"value": "unreadable"}, "incomplete"),
    ({"unit": "?"}, "incomplete"), ({"source": None}, "incomplete"),
    ({"locator": "different detail"}, "conflict"), ({"revision": "0"}, "conflict"),
    ({"locator": "TBD"}, "incomplete"),
])
def test_unit_value_and_source_holds(packet, change, status):
    reading = packet["checks"][0]["second_readings"]["one_way_length_ft"]
    if "locator" in change or "revision" in change:
        reading["source"] = {**reading["source"], **change}
    else:
        reading.update(change)
    row = review(packet)
    assert row["status"] == status and row["result"] is None


def test_no_implicit_fallback_to_legacy_or_partial_check(packet):
    check = packet["checks"][0]
    readings = check["second_readings"]
    extra = {**readings, "distance": readings["one_way_length_ft"]}
    assert review({**packet, "checks": [{**check, "second_readings": extra}]})["status"] == "conflict"
    del readings["current_a"]
    for incomplete in (readings, {}, None):
        check["second_readings"] = incomplete
        row = review(packet)
        assert row["status"] == "incomplete" and row["result"] is None
    check["calculator"] = "power"
    assert review(packet)["status"] == "unsupported"


def test_identical_wrong_readings_cannot_establish_a_printed_fact(packet):
    row = packet["checks"][0]
    row["inputs"]["one_way_length_ft"] = "240"
    row["second_readings"]["one_way_length_ft"]["value"] = "240"
    model = PrintReview.model_validate(packet)
    report = run_review(model)
    assert report["status"] == "completed" and not report["release_authorized"]
    files = review_files(model.model_dump_json().encode(), report)
    for name in ("review.md", "check-01.md"):
        assert b"cannot verify what the drawing says" in files[name]
    row["second_readings"]["one_way_length_ft"]["value"] = "420"
    report = run_review(PrintReview.model_validate(packet))
    files = review_files(b"{}", report)
    assert b"numeric entries agree" not in files["review.md"]
    assert "check-01.md" not in files
