"""EV service capacity, built to contracts/ev-service-capacity.md. The hand cases on that page are tests here.

The existing side is the load-study calculator, run unchanged. Its example (30 days of 15 minute kW, 480 V,
clamps 430/445/460 A at the peak, 760 A conductors under an 800 A service) counts 460.0 x 1.25 = 575.1 A existing,
so 760 - 575.1 = 184.9 A of room.

Run: uv run pytest tests/calc_pack
"""
import copy

import pytest

import ohmni_calc

NAME = "ev-service-capacity"


def job(**changes):
    d = copy.deepcopy(ohmni_calc.REGISTRY[NAME]["example"])
    for block in ("charger", "existing"):
        if block in changes:
            d[block].update(changes.pop(block))
            d[block] = {k: v for k, v in d[block].items() if v is not None}
    d.update(changes)
    return {k: v for k, v in d.items() if v is not None}


def run(**changes):
    return ohmni_calc.run(NAME, job(**changes))


def states(r):
    return {c.name: c.state for c in r.checks}


def test_hand_case_thirty_level_2_chargers():
    # Each: 40 A x 208 V = 8,320 VA (over the 7,200 VA floor). A 208 V charger on a 480 V service sits behind a
    # transformer, so its VA rides a pair of 480 V lines: 17.33 A. Ten on each pair is 173.3 A a pair, and balanced
    # that is 173.3 x 1.732 = 300.2 A a line. 575.1 + 1.25 x 300.2 = 950.4 A, over 760.
    # 13 chargers sit 5, 4, 4 on the pairs: the highest line is 17.33 x sqrt(25 + 16 + 20) = 135.4 A, x 1.25 = 169.2,
    # under the 184.9 A of room. 14 sit 5, 5, 4: 17.33 x sqrt(75) = 150.1 A, x 1.25 = 187.6, over. So 13 fit.
    # Managed at 16 A: 30 x 16 x 208 = 99,840 VA, 120.1 A a line; 575.1 + 1.25 x 120.1 = 725.2 A, under.
    r = run()
    assert r.answer["answer"].startswith("13 of the 30 chargers fit with no management; all 30 fit managed at 16 A")
    assert r.answer["service 30 chargers need, no management"] == "950.4 A, so the next standard service rating, 1000 A"
    assert states(r)["30 chargers, no management, against the limit"] == "fail"
    assert states(r)["30 chargers managed at 16 A each, against the limit"] == "pass"
    # Setpoint: 184.9 / 1.25 = 147.9 A on the lines.
    assert r.answer["energy management setpoint"].startswith("147.9 A at most")


def test_hand_case_load_study_is_called_not_copied():
    r = run()
    assert r.answer["existing load"].startswith("575.1 A")
    assert r.answer["limit"] == "760 A, the conductor ampacity"
    assert "load_study_rule" in r.tables_used


def test_hand_case_7200_floor_only_in_2023():
    # 32 A x 208 = 6,656 VA: NEC 2023 counts 7,200 VA, NEC 2017 counts 6,656 VA.
    assert run(charger={"nameplate_input_amps": 32}).answer["each charger counted"].startswith("7,200 VA")
    r = run(charger={"nameplate_input_amps": 32}, nec_edition=2017)
    assert r.answer["each charger counted"].startswith("6,656 VA")


def test_failure_hand_case_existing_already_over():
    r = run(existing={"rating_amps": 500, "conductor_ampacity_amps": None})
    assert r.answer["answer"].startswith("No chargers fit")
    assert states(r)["30 chargers managed at 16 A each, against the limit"] == "fail"


def test_meter_doubt_turns_a_fit_marginal_and_names_the_way_out():
    r = run(existing={"data_source": "utility", "readings": None, "timestamps": None, "phase_amps": None,
                      "clamp_time": None, "load_not_running_amps": None, "readings_cover": None,
                      "monthly_demands": [300, 310, 305, 290, 280, 295, 314.5, 312, 300, 290, 285, 300],
                      "demand_interval_minutes": 60}, chargers_wanted=2)
    assert states(r)["2 chargers, no management, against the limit"] == "marginal"
    detail = next(c.detail for c in r.checks if c.name == "Charger counts on the meter data as worked")
    assert "15 minute" in detail and "clamp" in detail


def test_missing_and_misplaced_inputs_are_refused():
    with pytest.raises(ValueError, match="chargers_wanted"):
        ohmni_calc.run(NAME, {k: v for k, v in job().items() if k != "chargers_wanted"})
    with pytest.raises(ValueError, match="new_load_amps"):
        run(existing={"new_load_amps": 50})
    with pytest.raises(ValueError, match="min_amps_per_charger"):
        run(min_amps_per_charger=50)


def test_picture_carries_the_headline():
    r = run()
    assert r.figure_svg.startswith("<svg") and "13 fit" in r.figure_svg and "760 A" in r.figure_svg


def test_existing_side_is_read_from_load_study_values_not_its_text():
    ls = ohmni_calc.run("load-study", ohmni_calc.REGISTRY["load-study"]["example"])
    side = ls.existing_side
    assert round(side["existing_amps"], 1) == 575.1 and side["limit_amps"] == 760.0
    assert side["limit_is"] == "conductor ampacity" and side["room_withheld"] is False
    assert side["total_check"] in ls.checks and all(s in ls.steps for s in side["new_load_steps"])
    r = run()
    assert not any(s.label.startswith("Meter data: New load") for s in r.steps)
    assert not any(c.name.startswith("Meter data: Total against the limit") for c in r.checks)


def test_load_study_output_is_unchanged_by_the_values_it_now_exposes():
    from dataclasses import asdict
    ls = ohmni_calc.run("load-study", ohmni_calc.REGISTRY["load-study"]["example"])
    assert "existing_side" not in asdict(ls)


def test_208_charger_on_480_is_behind_a_transformer_said_and_warned():
    r = run()
    where = next(s.substitution for s in r.steps if s.label == "Where it sits")
    assert "through a transformer" in where and "not checked" in where
    assert any("A transformer is assumed" in w for w in r.warnings)


def test_208_charger_on_240_single_phase_is_refused_until_asked():
    with pytest.raises(ValueError, match="behind_transformer"):
        run(existing={"phase": 1, "volts": 240, "phase_amps": None}, charger={"volts": 208})


def test_a_1000_amp_service_at_480_warns_ground_fault_protection():
    r = run()
    assert any("ground-fault protection of equipment" in w and "230.95" in w and "check your book" in w
               for w in r.warnings)
    assert "(230.95)" in r.answer["not checked"]
    assert not any("arc energy reduction" in w for w in r.warnings)
