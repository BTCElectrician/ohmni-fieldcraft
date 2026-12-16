"""Scope and independent checkpoints for the Free calculator source guides."""
from math import sqrt
from pathlib import Path
import re

import pytest

import ohmni_calc
from ohmni_calc import tables
from ohmni_calc.calc_fault_current import _mf, _test_xr
from ohmni_calc.worksheet_sources import _VERIFICATION_BY_TABLE
from ohmni_fieldcraft.services.tools import TOOLS, run

DOCS = Path(__file__).resolve().parents[2] / "docs"


def test_every_public_tool_has_a_source_or_method_entry():
    names = set()
    for page in ("calculator", "study", "circuit", "installation"):
        text = (DOCS / f"{page}-sources.md").read_text(encoding="utf-8")
        rows = re.findall(r"^(?:#{2,3} |\| )`?([a-z][a-z0-9-]+)`?(?:$| \|)", text, re.M)
        names.update(rows)
    assert set(TOOLS) == names


def test_reference_groups_are_complete_and_separate():
    national = set(tables._signed(2017))
    assert national == set(tables._signed(2023))
    for edition in (2017, 2023):
        for name in national:
            entry = tables.signed_entry(name, edition)
            assert entry and entry["viewer_pages"] and entry["values_compared"], (edition, name)
    local = {name for name in tables.TABLES if name.startswith(("local_", "chicago_"))}
    other = set(_VERIFICATION_BY_TABLE)
    assert not national & (local | other)
    assert not local & other
    assert national | local | other == set(tables.TABLES)


def test_compared_catalog_values_still_match_the_reviewed_data():
    # See docs/calculator-sources.md and linked source notes. These fingerprints
    # prevent silent drift. They confer no NEC or equipment approval.
    reviewed = {
        "conduit_od_in": "4046d72f9fa8", "conduit_weight_lb_per_100ft": "3a96d75e9df9",
        "threaded_rod_load_lb": "7cf7703060e6", "strut_weight_lb_per_ft": "3b0f5da366b2",
        "pvc_conduit_weight_lb_per_100ft": "1a8fe1d28cfe", "arc_flash_model_range": "a18f68657da3",
        "capacitor_overvoltage": "9b1cae76561a", "transformer_k_ratings": "bbdc39cbc8b0",
        "transformer_kva_standard": "f49c798c5ade", "pulling_attachment_limits": "bc1e8b93f9a1",
    }
    for name, fingerprint in reviewed.items():
        assert tables.table_hash(name) == fingerprint, name
    for name in ("conduit_od_in", "conduit_weight_lb_per_100ft"):
        assert tables.TABLES[name]["columns"] == ["EMT", "RMC"]
    # Klein's stub chart says nothing about the other column (gain).
    deducts = tables.TABLES["emt_bender_takeup_in"]
    assert deducts["columns"][0] == "take-up (deduct)"
    assert {key: value[0] for key, value in deducts["values"].items()} == {
        "1/2": 5, "3/4": 6, "1": 8, "1-1/4": 11,
    }


@pytest.mark.parametrize("rating,pf,ratio,factor", [
    (10000, 0.50, 1.73, 1.487), (10001, 0.30, 3.18, 1.260),
    (20000, 0.30, 3.18, 1.260), (20001, 0.20, 4.90, 1.133),
])
def test_molded_case_boundary_and_factor_at_ten_percent_system_pf(rating, pf, ratio, factor):
    # TSEWG TP-6, Tables 1 and 3. Convert test power factor independently.
    assert round(sqrt(1 / pf**2 - 1), 2) == ratio
    assert _test_xr("molded case", rating)[1] == ratio
    assert _mf("molded case", ratio, ratio) == 1
    assert round(_mf("molded case", 9.95, ratio), 3) == factor


def test_power_breaker_factor_matches_or_exceeds_reference_points():
    # TP-6 Tables 2 and 4. The continuous estimate for unfused breakers is
    # slightly higher at the selected high-X/R points. Do not claim equality.
    for device, ratio, factors in (("power breaker", 6.6, [1, 1.07, 1.15]),
                                   ("fused power breaker", 4.9, [1.07, 1.15, 1.26])):
        assert _test_xr(device, 65000)[1] == ratio
        for xr, tabulated in zip([6.6, 9.95, 20], factors, strict=True):
            assert tabulated <= round(_mf(device, xr, ratio), 2) <= tabulated + 0.031


def test_three_phase_source_with_and_without_tolerance():
    # Schneider FA105006, 75 kVA example. Calculate from unrounded current.
    example = dict(phase=3, transformer_kva=75, secondary_volts=208, percent_impedance=5,
                   main_amps=225, motor_load_amps=0)
    r = ohmni_calc.run("fault-current", example)
    base = 75000 / (208 * sqrt(3))
    assert round(base / 0.05) == 4164
    assert round(base / 0.045) == 4626
    prefix = "fault current at terminals, three-phase bolted, "
    assert r.answer[prefix + "lower figure"] == "4,164 A"
    assert r.answer[prefix + "high figure"] == "4,626 A"
    assert "taken at the high end" not in r.worksheet()


def test_one_line_separates_the_two_failed_checks_from_job_assumptions():
    result = run("one-line-study", TOOLS["one-line-study"].example)
    assert result.status == "completed"
    failed = {c["name"] for c in result.data["checks"] if c["state"] == "fail"}
    assert any("DP-2: 29,766 A" in line and "22,000 A" in line for line in failed)
    assert "LP-3A drop from the source: 5.27%" in failed
    notes = result.data["markdown"].split("## What to confirm on this job", 1)[1].split("##", 1)[0]
    assert "Eaton AN 10367" in notes and "estimates X/R" in notes and "85%" in notes
    assert "fault_check_line" not in notes
    assert "fault_check_line" in result.data["unverified_tables"]


def test_local_language_stays_with_the_ordinance():
    assert "aluminum-clad copper" in tables.TABLES["local_wheaton"]["values"]["aluminum"]
    chicago = tables.TABLES["chicago_added_requirements"]["values"]
    assert "delivery or installation" in chicago["special service"]
    assert "energy storage system" in chicago["added load"]


@pytest.mark.parametrize("length,other,needle,expected", [
    (100, 4, "Chicago voltage drop on the other run", "fail"),
    (400, 2.5, "Chicago 5 percent total", "fail"),
    (100, None, "Chicago 5 percent total", "hold"),
])
def test_public_chicago_drop_keeps_the_failure_and_the_local_hold(length, other, needle, expected):
    payload = dict(TOOLS["voltage-drop"].example, conduit="emt", length_ft=length,
                   target_percent=5, jurisdiction="chicago")
    if other is not None:
        payload["upstream_drop_percent"] = other
    data = run("voltage-drop", payload).data
    assert data["edition_basis"]["state"] == "hold"
    assert any(c["state"] == expected and c["name"].startswith(needle) for c in data["checks"])
    assert not any(c["passed"] for c in data["checks"])
    if length == 400:
        assert data["answer"]["smallest copper for the drop alone"] == "4/0"
