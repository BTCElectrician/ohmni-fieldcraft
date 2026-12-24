"""EV fleet demand, built to contracts/ev-fleet-demand.md. The hand cases on that page are tests here.

Run: uv run pytest tests/calc_pack
"""
import copy

import pytest

import ohmni_calc

NAME = "ev-fleet-demand"


def job(**changes):
    d = copy.deepcopy(ohmni_calc.REGISTRY[NAME]["example"])
    d.update(changes)
    return {k: v for k, v in d.items() if v is not None}


def run(**changes):
    return ohmni_calc.run(NAME, job(**changes))


def states(r):
    return {c.name: c.state for c in r.checks}


def test_hand_case_depot():
    # DC fast: 4 x 165 kVA = 660 kVA, 660,000 / (1.732 x 480) = 793.9 A. Level 2: 24 x 40 A x 208 = 8,320 VA,
    # 8 on each pair, 66,560 VA a pair, 240.2 A per line. EV in full 1,034.0 A, plus 30 A other = 1,064.0 A.
    # Feeder 1.25 x 1,064.0 = 1,330.0 A, a 1600 A device. Transformer 1.732 x 480 x 1,064.0 / 1000 = 884.6 kVA.
    # Managed at 600 A: 1.25 x 630 = 787.5 A, an 800 A device; 1.732 x 480 x 630 / 1000 = 523.8 kVA.
    r = run()
    assert r.answer["answer"] == "No management: 1600 A feeder, 884.6 kVA. Managed: 800 A feeder, 523.8 kVA"
    assert r.answer["transformer, no management"].endswith("so the next standard size, 1,000 kVA (88% loaded)")
    assert r.answer["transformer, managed"].endswith("so the next standard size, 750 kVA (70% loaded)")
    assert r.answer["demand factor"].startswith("none")


def test_hand_case_energy_covers_the_night():
    # 3,600 kWh / 10 h = 360 kW. The chargers in full: 660,000 + 24 x 8,320 = 859,680 VA. At a 600 A setpoint
    # watching the whole feeder, the chargers get (600 - 30) / 1,034.0 of that: 473.9 kVA, over 360 x 1.10 = 396.
    r = run()
    assert states(r)["Energy for the night"] == "pass"
    assert next(s.result for s in r.steps if s.label == "What the chargers can take") == "473.9 kVA"


def test_failure_hand_case_setpoint_too_low_for_the_night():
    # 300 kVA is 360.84 A; the chargers get 859.68 x (360.84 - 30) / 1,034.03 = 275.1 kVA against 360 kW.
    r = run(management={"setpoint_kva": 300})
    assert states(r)["Energy for the night"] == "fail"
    # The line shows the figures it used, so it redoes: 859.7 x (360.8 - 30.0) / 1,034.0 gave 275.0, not 275.1.
    step = next(s for s in r.steps if s.label == "What the chargers can take")
    assert (step.substitution, step.result) == ("859.68 x (360.84 - 30.0) / 1,034.03", "275.1 kVA")
    assert round(859.68 * (360.84 - 30.0) / 1034.03, 1) == 275.1
    assert "Short by 84.9 kW" in next(c.detail for c in r.checks if c.name == "Energy for the night")


def test_failure_hand_case_existing_transformer_too_small():
    r = run(transformer_kva=500)
    assert states(r)["Transformer 500 kVA, managed"] == "fail"


def test_hand_case_single_phase_site():
    # 10 x 32 A at 240 V single-phase: 320 A in full; 1.25 x 320 = 400 A; 240 x 320 / 1000 = 76.8 kVA.
    r = run(phase=1, volts=240, other_load_amps=0, other_load_continuous=None, management=None,
            energy_needed_kwh=None, charging_window_hours=None,
            charger_groups=[{"name": "Level 2", "count": 10, "kind": "level 2", "phase": 1, "volts": 240,
                             "nameplate_input_amps": 32}])
    assert r.answer["answer"] == "No management: 400 A feeder, 76.8 kVA"


def test_refusals():
    with pytest.raises(ValueError, match="other_load_amps"):
        run(other_load_amps=None)
    with pytest.raises(ValueError, match="material"):
        run(material=None)
    with pytest.raises(ValueError, match="more than the input"):
        run(charger_groups=[{"name": "DC", "count": 2, "kind": "dc fast", "phase": 3, "volts": 480,
                             "nameplate_input_kva": 140, "output_kw": 150}])
    with pytest.raises(ValueError, match="together"):
        run(charging_window_hours=None)


def test_picture_carries_the_headline():
    r = run()
    assert r.figure_svg.startswith("<svg") and "1600 A device" in r.figure_svg and "523.8 kVA" in r.figure_svg


def test_energy_without_management_adds_the_chargers_not_the_highest_line():
    # The VA added (660,000 + 199,680 = 859,680) is what the chargers can draw; 1.732 x V x the highest line
    # overstates it whenever the lines are unbalanced.
    r = run(management=None)
    assert next(s.result for s in r.steps if s.label == "What the chargers can take") == "859.7 kVA"


def test_charger_a_little_under_the_system_voltage_is_refused_not_undercounted():
    # 10 x 40 A typed at 208 V on a 240 V single-phase feeder: at 240 V that is 400 A, at 208 V 346.7 A.
    groups = [{"name": "Level 2", "count": 10, "kind": "level 2", "phase": 1, "volts": 208,
               "nameplate_input_amps": 40}]
    with pytest.raises(ValueError, match="behind_transformer"):
        run(phase=1, volts=240, charger_groups=groups, management=None, other_load_amps=0,
            other_load_continuous=None, energy_needed_kwh=None, charging_window_hours=None)
    groups[0]["volts"] = 240
    r = run(phase=1, volts=240, charger_groups=groups, management=None, other_load_amps=0,
            other_load_continuous=None, energy_needed_kwh=None, charging_window_hours=None)
    assert r.answer["EV load"].startswith("400.0 A")
    groups[0].update(volts=208, behind_transformer="yes")
    r = run(phase=1, volts=240, charger_groups=groups, management=None, other_load_amps=0,
            other_load_continuous=None, energy_needed_kwh=None, charging_window_hours=None)
    assert any("transformer is assumed" in w for w in r.warnings)


def test_charger_at_another_voltage_level_is_taken_as_behind_a_transformer_and_said():
    r = run()
    where = next(s.result for s in r.steps if s.label == "Level 2, overnight: where it sits")
    assert where == "llx"
    assert any("A transformer is assumed between the system and Level 2, overnight" in w for w in r.warnings)


def test_large_feeder_devices_warn_ground_fault_and_arc_energy():
    r = run()
    gfpe = [w for w in r.warnings if "ground-fault protection of equipment" in w]
    arc = [w for w in r.warnings if "arc energy reduction" in w]
    assert len(gfpe) == 1 and "1600 A" in gfpe[0] and "215.10" in gfpe[0] and "check your book" in gfpe[0]
    assert len(arc) == 1 and "240.87" in arc[0]
    assert "(215.10)" in r.answer["not checked"] and "(240.87)" in r.answer["not checked"]
    assert "ev_large_device_rules" in r.tables_used


def test_other_load_continuous_with_no_other_load_is_said_and_changes_nothing():
    a = run(other_load_amps=0, other_load_continuous="yes")
    b = run(other_load_amps=0, other_load_continuous="no")
    assert a.answer["answer"] == b.answer["answer"]
    assert any(s.label == "Other load" and s.result == "0 A" for s in a.steps)


def test_setpoint_and_other_load_assumption_is_warned():
    r = run()
    assert any("Ask which it watches" in w for w in r.warnings)


def test_energy_check_counts_what_the_chargers_draw_not_the_7200_va_floor():
    # 12 Level 2 at 16 A, 208 V: each counts 7,200 VA in the feeder (NEC 2023, 220.57), but draws 3,328 VA. Together
    # they take 39.9 kVA, short of 450 kWh / 10 h = 45 kW. The floor is a counting rule, not power.
    r = run(phase=3, volts=208, other_load_amps=0, other_load_continuous=None, management=None,
            energy_needed_kwh=450, charging_window_hours=10,
            charger_groups=[{"name": "L2", "count": 12, "kind": "level 2", "phase": 1, "volts": 208,
                             "nameplate_input_amps": 16}])
    assert states(r)["Energy for the night"] == "fail"
    assert next(s.result for s in r.steps if s.label == "What the chargers can take") == "39.9 kVA"
    # Managed at 100 A on the 208 V lines: the chargers draw 3,328 VA each, 12 balanced = 110.8 A in full, so a
    # 100 A setpoint lets 100 / 110.85 of 39.9 kVA through: 36.03, printed 36 kVA.
    r = run(phase=3, volts=208, other_load_amps=0, other_load_continuous=None, management={"setpoint_amps": 100},
            energy_needed_kwh=300, charging_window_hours=10,
            charger_groups=[{"name": "L2", "count": 12, "kind": "level 2", "phase": 1, "volts": 208,
                             "nameplate_input_amps": 16}])
    assert next(s.result for s in r.steps if s.label == "What the chargers can take") == "36 kVA"


def test_ground_fault_warning_is_for_a_wye_system_only():
    # A single-phase 480 V feeder is not a 480Y/277 V wye: no "480Y/240 V" ground-fault warning.
    r = run(phase=1, volts=480, other_load_amps=0, other_load_continuous=None, management=None,
            energy_needed_kwh=None, charging_window_hours=None,
            charger_groups=[{"name": "L2", "count": 30, "kind": "level 2", "phase": 1, "volts": 480,
                             "nameplate_input_amps": 80}])
    assert not any("ground-fault protection of equipment" in w for w in r.warnings)
    assert any("arc energy reduction" in w for w in r.warnings)


def _dc(**changes):
    groups = copy.deepcopy(ohmni_calc.REGISTRY[NAME]["example"]["charger_groups"])
    groups[0].update(changes)
    return groups


def test_energy_check_uses_the_jobs_own_ratio_when_it_is_worse_than_the_pack_floor():
    # DC fast at 180 kVA in for 150 kW out is 1.200 kVA per kW, worse than the pack's 1.10. The chargers in full:
    # 4 x 180,000 + 24 x 8,320 = 919,680 VA; DC fast 720,000 / (1.732 x 480) = 866.0 A + 240.2 = 1,106.2 A in full.
    # At 600 A they get 919.7 x (600 - 30) / 1,106.2 = 473.9 kVA. 4,100 kWh / 10 h = 410 kW. At 1.10 that is
    # 451 kVA and would pass; at the job's own 1.200 it is 492 kVA, so 473.9 is over 410 but short of 492: MARGINAL.
    r = run(charger_groups=_dc(nameplate_input_kva=180), energy_needed_kwh=4100)
    assert states(r)["Energy for the night"] == "marginal"
    detail = next(c.detail for c in r.checks if c.name == "Energy for the night")
    assert "short of 492.0 kVA" in detail and "DC fast, depot lane" in detail and "1.200" in detail
    ratio = next(s for s in r.steps if s.label == "Line kVA per kW into the vehicles")
    assert ratio.result == "1.200"
    assert "DC fast, depot lane" in ratio.substitution
    # the Level 2 group gives no output, so its losses rest on the floor and the charger maker has to confirm it
    assert "Level 2, overnight" in ratio.formula + ratio.substitution
    assert "charger maker" in ratio.formula + ratio.substitution


def test_energy_check_never_goes_under_the_pack_floor():
    # 160 kVA in for 150 kW out is 1.067, better than 1.10: the floor stands. The card's own job, 165 / 150, is
    # exactly 1.10 and keeps its answer, 473.9 kVA over 396.
    r = run(charger_groups=_dc(nameplate_input_kva=160))
    ratio = next(s for s in r.steps if s.label == "Line kVA per kW into the vehicles")
    assert ratio.result == "1.10"
    card = run()
    assert states(card)["Energy for the night"] == "pass"
    detail = next(c.detail for c in card.checks if c.name == "Energy for the night")
    assert detail.startswith("473.9 kVA against 360 kW needed. Covers it: 396 kVA with the charger losses at 1.10")
    assert next(s.result for s in card.steps if s.label == "Line kVA per kW into the vehicles") == "1.10"


def test_energy_check_warns_that_average_power_assumes_every_vehicle_plugged_in_without_taper():
    r = run()
    assert any("plugged in the whole time" in w and "taper" in w for w in r.warnings)
