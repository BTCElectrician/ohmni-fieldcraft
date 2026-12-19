"""EV service capacity, built to contracts/ev-service-capacity.md. The hand cases on that page are tests here.

The existing side is the load-study calculator, run unchanged. Its example (30 days of 15 minute kW, 480 V,
clamps 430/445/460 A at the peak, 760 A conductors under an 800 A service) counts 460.04 x 1.25 = 575.05 A existing
(shown 575.1), carried unrounded, so 760 - 575.05 = 184.95 A of room.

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


def step(r, label):
    return next(st for st in r.steps if st.label == label)


def states(r):
    return {c.name: c.state for c in r.checks}


def test_hand_case_thirty_level_2_chargers():
    # Each: 40 A x 208 V = 8,320 VA (over the 7,200 VA floor). A 208 V charger on a 480 V service sits behind a
    # transformer, so its VA rides a pair of 480 V lines: 17.33 A. Ten on each pair is 173.3 A a pair, and balanced
    # that is 173.3 x 1.732 = 300.22 A a line. The existing load is carried unrounded, 460.0422 x 1.25 = 575.053 A
    # (shown 575.1): 575.053 + 1.25 x 300.222 = 950.330 A, shown 950.3, over 760.
    # 13 chargers sit 5, 4, 4 on the pairs: across two lines the highest line is 17.33 x sqrt(25 + 16 + 20) = 135.4 A;
    # through a delta-wye transformer it is 14 x 10.01 = 140.1 A, the higher, x 1.25 = 175.1, under the 184.947 A of
    # room. 14 sit 5, 5, 4: 150.1 A across two lines (145.4 A through the delta-wye), x 1.25 = 187.6, over.
    # So 13 fit.
    # Managed at 16 A: 30 x 16 x 208 = 99,840 VA, 120.09 A a line; 575.053 + 1.25 x 120.089 = 725.164 A, under.
    r = run()
    assert r.answer["answer"].startswith("13 of the 30 chargers fit with no management; all 30 fit managed at 16 A")
    assert r.answer["service 30 chargers need, no management"] == "950.3 A, so the next standard service rating, 1000 A"
    assert states(r)["30 chargers, no management, against the limit"] == "fail"
    assert states(r)["30 chargers managed at 16 A each, against the limit"] == "pass"
    # Setpoint: 184.947 / 1.25 = 147.958 A on the lines. A ceiling is cut down, never rounded up: 147.9.
    assert r.answer["energy management setpoint"].startswith("147.9 A at most")
    assert step(r, "Room left for chargers").substitution == "760 - 575.05"
    assert step(r, "Room left for chargers").result == "184.95 A"
    assert step(r, "Largest energy management setpoint").result == "147.9 A at most"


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


def test_one_charger_behind_a_delta_wye_transformer_loads_one_primary_line_double():
    # One 40 A, 208 V charger (8,320 VA) behind a 480 to 208Y/120 delta-wye transformer. The load on secondary pair
    # ab draws +I in winding a and -I in winding b; reflected, delta windings A and B each carry
    # 8,320 / (1.732 x 480) = 10.01 A, and the primary lines are the differences of winding currents: 10.01, 20.01,
    # 10.01 A (1:2:1). Taken across two 480 V lines it would be 8,320 / 480 = 17.33 A on two lines. The higher,
    # 20.01 A, is kept.
    from ohmni_calc import ev_common as ev
    top, lines, words = ev.line_amps(3, 480, [(1, 8320, "llx")])
    assert top == pytest.approx(2 * 8320 / (3 ** 0.5 * 480), abs=1e-6)
    assert sorted(round(x, 2) for x in lines) == [10.01, 10.01, 20.01]
    assert "delta-wye" in words
    # Connected straight across two lines (no transformer) it stays 17.33 A on two lines.
    assert ev.line_amps(3, 480, [(1, 8320, "ll")])[0] == pytest.approx(8320 / 480, abs=1e-6)
    # Balanced pairs come out the same either way: 30 chargers, 300.2 A.
    assert ev.line_amps(3, 480, [(30, 8320, "llx")])[0] == pytest.approx(ev.line_amps(3, 480, [(30, 8320, "ll")])[0])


def test_hand_case_600_amp_service_fits_none_unmanaged():
    # Room 600 - 575.05 = 24.95 A. One charger through the delta-wye transformer puts 20.01 A on a line,
    # x 1.25 = 25.0 A, over 24.95: none fit. Managed at 16 A (3,328 VA): three sit 1, 1, 1, balanced, 3 x 3,328 /
    # (1.732 x 480) = 12.0 A, x 1.25 = 15.0, under; four sit 2, 1, 1: 18.3 A across two lines, 20.0 A through the
    # delta-wye transformer, x 1.25 = 25.0, over.
    r = run(existing={"rating_amps": 600, "conductor_ampacity_amps": None})
    assert r.answer["fit with no management"] == "0 chargers"
    assert r.answer["fit with management"] == "3 chargers at 16 A each"


def test_one_charger_reads_as_one_charger():
    r = run(chargers_wanted=1)
    assert "1 chargers" not in repr(r.answer) and "All 1" not in r.answer["answer"]
    assert not any("1 chargers" in s.label for s in r.steps) and not any("1 chargers" in c.name for c in r.checks)
    assert r.answer["answer"].startswith("The 1 charger fits with no management")


def test_meter_doubt_text_says_marginal_once():
    r = run(existing={"phase_amps": [600, 600, 600]})     # the clamps disagree with the recorder: MARGINAL
    detail = next(c.detail for c in r.checks if c.name == "Charger counts on the meter data as worked")
    assert detail.count("MARGINAL.") == 1


def test_a_verdict_never_prints_its_figures_in_the_wrong_order():
    # 10 chargers: 575.053 + 1.25 x 110.082 = 712.655 A against 712.67 A of conductor: a pass by 0.02 A. To the tenth
    # it would read "712.7 A against the 712.67 A ... under"; both figures go to the hundredth instead.
    r = run(existing={"conductor_ampacity_amps": 712.67}, chargers_wanted=10)
    c = next(c for c in r.checks if c.name == "10 chargers, no management, against the limit")
    assert c.state == "pass" and c.detail.startswith("712.65 A against the 712.67 A")


def test_a_recorder_reading_under_the_clamps_reaches_the_managed_verdict():
    # Clamps 470, 485, 500 A against 445 A recorded: the recorder reads 9 percent under, inside the 15 percent. The 30
    # chargers do not fit unmanaged, so load-study's own run (with that total) raises no clamp-scale doubt. Managed at
    # 16 A they fit by 36.4 A as recorded, but at the clamps' scale the total is 775.1 A, over 760: MARGINAL, with
    # the managed figure, not the unmanaged one. The counts and the setpoint fill the room, so they are MARGINAL too.
    r = run(existing={"phase_amps": [470, 485, 500]})
    st = states(r)
    assert st["30 chargers, no management, against the limit"] == "fail"
    managed = next(c for c in r.checks if c.name == "30 chargers managed at 16 A each, against the limit")
    assert managed.state == "marginal" and "775.1 A at the clamps' scale" in managed.detail
    assert st["Charger counts on the meter data as worked"] == "marginal"
    # 5 chargers fit at the clamps' scale both ways: their verdicts pass; only the counts carry the doubt.
    r = run(existing={"phase_amps": [470, 485, 500]}, chargers_wanted=5)
    st = states(r)
    assert st["5 chargers, no management, against the limit"] == "pass"
    assert st["5 chargers managed at 16 A each, against the limit"] == "pass"
    assert st["Charger counts on the meter data as worked"] == "marginal"


def test_a_verdict_inside_the_last_tenth_still_gets_its_clamp_scale_doubt():
    # 10 chargers: 573.506 + 1.25 x 110.081 = 711.108 A against 711.12 A of conductor, a fit by 0.012 A as recorded.
    # At the clamps' scale (the recorder 9 percent under) it is over. Load-study has to be run on the chargers' own
    # 110.081 A: rounded to 110.1 A its total would be 711.131 A, over the limit, and it would raise no doubt.
    r = run(existing={"phase_amps": [470, 485, 500], "conductor_ampacity_amps": 711.12}, chargers_wanted=10)
    c = next(c for c in r.checks if c.name == "10 chargers, no management, against the limit")
    assert c.state == "marginal" and "at the clamps' scale" in c.detail, (c.state, c.detail)


def test_room_left_never_prints_a_negative_amp_figure():
    # Fuzzing (2026-12-18): 380 A conductors under the 575.05 A existing load printed "Room left ... = -195.05 A".
    # No room is "none", with the amount over the limit stated as a positive figure.
    r = run(existing={"conductor_ampacity_amps": 380})
    assert step(r, "Room left for chargers").result == "none: the existing load is over the limit by 195.05 A"
    assert r.answer["fit with no management"] == "0 chargers"


def test_the_existing_load_line_redoes_from_its_own_figures():
    # It printed 460.0 x 1.25 = 575.1 A: the 460.04 behind it was hidden. The line now shows what it used.
    r = ohmni_calc.run(NAME, ohmni_calc.REGISTRY[NAME]["example"])
    step = next(s for s in r.steps if s.label == "Meter data: Existing load")
    assert (step.substitution, step.result) == ("460.04 x 1.25", "575.1 A")
    assert round(460.04 * 1.25 + 1e-9, 1) == 575.1
