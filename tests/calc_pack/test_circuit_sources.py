"""Known answers for the circuit and load source review."""
from copy import deepcopy
from math import sqrt

import pytest

from ohmni_calc import run
from ohmni_calc.calc_commercial_service_study import EXAMPLE as SERVICE
from ohmni_calc.calc_existing_plus_new_load import EXAMPLE as EXISTING
from ohmni_calc.calc_hvac_equipment import EXAMPLE as HVAC
from ohmni_calc.calc_load_study import EXAMPLE as STUDY
from ohmni_calc.calc_motor_circuit import EXAMPLE as BRANCH
from ohmni_calc.calc_motor_feeder import EXAMPLE as FEEDER
from ohmni_calc.calc_panel_schedule_loads import EXAMPLE as PANEL
from ohmni_calc.calc_transformer import EXAMPLE as TRANSFORMER
from ohmni_calc.calc_voltage_drop import EXAMPLE as DROP
from ohmni_calc.calc_wire_derating import EXAMPLE as WIRE


def test_motor_shaft_power_is_converted_to_electrical_input():
    r = run("power", {"phase": 1, "volts": 240, "kw": 9.6, "kw_is": "motor output",
                      "efficiency": 0.8, "power_factor": 0.8})
    # 9.6 / 0.8 = 12 kW drawn, 15 kVA, 62.5 A, and a 9 kVAR side to the sine-wave triangle.
    assert r.answer["amps"] == "62.5 A"
    assert r.answer["kVA"] == "15.00 kVA"
    assert r.answer["kVAR"].startswith("9.00 kVAR")


def test_sine_wave_power_factor_correction_and_capacitor_current():
    # 4 kW at PF 0.8 forms a 3-4-5 triangle. Unity requires 3 kVAR, or 12.5 A at 240 V.
    r = run("power-factor-harmonics", {"tool": "correction", "phase": 1, "volts": 240, "kw": 4,
                                      "pf_existing": 0.8, "pf_target": 1, "nonlinear_share": "no",
                                      "bank_connects_at": "bus"})
    assert r.answer["capacitor"].startswith("3.0 kVAR")
    assert r.answer["capacitor wire"].startswith("at least 16.9 A")


def _spectrum(skip=()):
    return [{"order": order, "percent": 20 if order == 3 else 0}
            for order in range(2, 16) if order not in skip]


def test_harmonic_tail_can_only_occupy_unread_orders():
    # The entire remaining 11.5% is order 14. With fundamental + 3rd + 14th, K is 3.75.
    # Only the measured 3rd adds to the neutral (58.5 A at 100 A total phase rms).
    r = run("power-factor-harmonics", {"tool": "harmonics", "nonlinear_share": "yes",
                                      "meter_highest_order": 15, "harmonics": _spectrum(skip=(14,)),
                                      "thd_measured_percent": sqrt(20**2 + 11.5**2), "transformer_k": 4,
                                      "phase_amps": 100, "neutral_ampacity_amps": 60})
    assert "up to 3.75" in r.answer["K-factor"]
    assert "14th" in r.answer["K-factor"]
    assert r.answer["neutral"].startswith("58.5 A")
    assert all(check.state == "pass" for check in r.checks)


def test_complete_harmonic_spectrum_must_agree_with_meter_thd():
    with pytest.raises(ValueError, match="complete spectrum adds to 20.00%"):
        run("power-factor-harmonics", {"tool": "harmonics", "nonlinear_share": "yes",
                                       "meter_highest_order": 15, "harmonics": _spectrum(),
                                       "thd_measured_percent": 24})


def test_continuous_and_noncontinuous_amperes_are_weighted_separately():
    r = run("continuous-load", {"continuous_amps": 12, "noncontinuous_amps": 5, "material": "copper",
                                "terminals_marked_75c": False, "circuit_amps": 20,
                                "feeds": "more than one outlet", "wiring_method": "raceway"})
    assert r.answer["sized load"] == "20.0 A (1.25 x 12.00 + 5)"
    assert r.answer["minimum device"] == "20 A"


def test_metered_peak_and_new_load_are_weighted_separately():
    # The worked recording's 460 A highest phase times 1.25 plus the 125 A new load gives ~700 A.
    r = run("load-study", STUDY)
    assert r.answer["existing x 1.25"] == "575.1 A"
    assert r.answer["new load counted"].startswith("125.0 A")
    assert r.answer["total against the limit"].startswith("700.1 A")
    r = run("existing-plus-new-load", EXISTING)
    # The worked printed figure remains a study estimate, with the upper scenario exceeding the limit.
    assert r.answer["total, as the study counts it"] == "853.97 kVA, 1,027 A"
    assert r.answer["fits"].startswith("MARGINAL:")


def test_ordinary_service_and_panel_receptacle_values():
    r = run("commercial-service-study", SERVICE)
    assert r.answer["conservative_neutral_requirement_a"] == "57.5"
    assert r.answer["phase_pre_adjustment_floors_a"] == {"A": "47.5", "B": "20", "C": "10"}
    for edition in (2017, 2023):
        panel = deepcopy(PANEL)
        panel["nec_edition"] = edition
        panel["panel_circuits"][1]["phase_b"] = "12000"
        r = run("panel-schedule-loads", panel)
        assert r.answer["receptacle_connected_va"] == "12000"
        assert r.answer["receptacle_demand_va"] == "11000"


def test_equipment_ground_increases_by_circular_mil_ratio():
    # 400 A maps to #3 Cu (52,620 cmil); 250,000/167,800 times that is about 78,398 cmil.
    # #2 is 66,360 cmil, so select #1 (83,690 cmil) in each parallel raceway.
    r = run("grounding", {"ocpd_amps": 400, "material": "Cu", "raceways": 2,
                          "original_phase_size": "3/0", "installed_phase_size": "250",
                          "original_sets": 2, "installed_sets": 2})
    assert "#1 Cu" in r.answer["equipment ground"]


def test_hvac_marked_mca_and_mocp_do_separate_jobs():
    r = run("hvac-equipment", HVAC)
    assert r.answer["branch wire"].startswith("#10 Cu at 75C (35 A, needs 28.5 A)")
    assert r.answer["breaker or fuse"] == "45 A maximum, fuse only"


def test_motor_branch_and_feeder_have_different_controlling_limits():
    r = run("motor-circuit", BRANCH)
    assert r.answer["branch wire"].startswith("#8 Cu at 75C (50 A, needs 42.5 A)")
    assert r.answer["overload"].startswith("must trip at or under 40.0 A (125% of 32 A nameplate)")
    r = run("motor-feeder", FEEDER)
    assert r.answer["wire load (430.24)"] == "124 A"
    assert r.answer["feeder fuse"] == "175 A maximum fuse"


def test_transformer_current_matches_both_winding_voltages():
    r = run("transformer", TRANSFORMER)
    assert r.answer["full-load amps"] == "90.2 A primary, 208.2 A secondary"
    assert r.answer["primary only (Way 1)"] == "125 A"


def test_drop_and_derating_examples():
    r = run("voltage-drop", DROP)
    assert r.answer["voltage drop"] == "8.19 V (1.71%)"
    assert r.answer["volts at the load"] == "471.8 V"
    r = run("wire-derating", WIRE)
    assert r.answer["derated"] == "30 x 0.913 x 0.80 = 21.9 A"
    assert r.answer["usable ampacity"] == "20.0 A"


@pytest.mark.parametrize("highest", [2, 14])
@pytest.mark.parametrize("measured", [False, True])
def test_short_meter_range_cannot_clear_the_neutral_or_transformer(highest, measured):
    readings = [{"order": i, "percent": 0} for i in range(2, highest + 1)]
    data = dict(tool="harmonics", nonlinear_share="yes", meter_highest_order=highest,
                harmonics=readings, phase_amps=100, neutral_ampacity_amps=1, transformer_k=4)
    if measured:
        data["thd_measured_percent"] = 0
    r = run("power-factor-harmonics", data)
    checks = [c for c in r.checks if c.name.startswith(("Neutral ", "K-factor"))]
    assert len(checks) == 2
    assert all(c.state == "marginal" and "at least the 15th" in c.detail for c in checks)
    assert "[PASS]" not in r.worksheet()
