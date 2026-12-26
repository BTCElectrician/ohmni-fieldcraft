"""EV branch circuit, built to contracts/ev-branch-circuit.md. The hand cases on that page are tests here.

Run: uv run pytest tests/calc_pack
"""
import copy

import pytest

import ohmni_calc

NAME = "ev-branch-circuit"


def job(**changes):
    d = copy.deepcopy(ohmni_calc.REGISTRY[NAME]["example"])
    charger = changes.pop("charger", None)
    if charger:
        d["charger"].update(charger)
        d["charger"] = {k: v for k, v in d["charger"].items() if v is not None}
    d.update(changes)
    return {k: v for k, v in d.items() if v is not None}


def run(**changes):
    return ohmni_calc.run(NAME, job(**changes))


def states(r):
    return {c.name: c.state for c in r.checks}


def test_hand_case_48_amp_charger_on_208_volts():
    # 48 A x 1.25 = 60 A, a 60 A breaker. #6 copper carries 65 A at 75 C. Table 250.122 at 60 A: #10 copper.
    r = run()
    assert r.answer["answer"] == "60 A breaker, #6 copper"
    assert r.answer["equipment ground"] == "#10 copper"
    assert r.answer["load counted"] == "48.0 A continuous, x 1.25 = 60.0 A"
    assert r.answer["disconnect"].startswith("not needed")


def test_hand_case_receptacle_at_60c_gets_gfci():
    # 32 A x 1.25 = 40 A. Unmarked terminals at 100 A or less read 60 C: #8 copper carries 40 A at 60 C.
    r = run(charger={"volts": 240, "nameplate_input_amps": 32}, connection="receptacle", terminals_75c=None,
            gfci_provided="yes")
    assert r.answer["answer"] == "40 A breaker, #8 copper"
    assert r.answer["wire"] == "#8 copper at 60C"
    assert r.answer["GFCI"].startswith("required")
    assert set(states(r).values()) == {"pass"}


def test_failure_hand_case_receptacle_without_gfci():
    r = run(charger={"volts": 240, "nameplate_input_amps": 40}, connection="receptacle", gfci_provided="no")
    assert states(r)["GFCI for personnel on the EV receptacle (625.54)"] == "fail"
    assert "FAILED" in r.answer and "see the failed checks" in r.answer["answer"]


def test_failure_hand_case_wire_too_small_for_continuous_load():
    # #8 copper carries 50 A at 75 C, under the 60 A the continuous load needs, and a 60 A breaker is over the
    # next size up from 50 A.
    r = run(wire_size="8")
    assert states(r)["Wire #8 copper against 1.25 x the load"] == "fail"
    assert r.answer["wire"] == "#6 copper at 75C"


def test_failure_hand_case_breaker_under_125_percent():
    r = run(breaker_amps=50)
    assert states(r)["Breaker 50 A against 1.25 x the load"] == "fail"


def test_hand_case_80_amp_charger_needs_disconnect():
    # 80 x 1.25 = 100 A; #3 copper 100 A at 75 C; over 60 A needs a disconnect.
    r = run(charger={"nameplate_input_amps": 80})
    assert r.answer["answer"] == "100 A breaker, #3 copper"
    assert r.answer["disconnect"].startswith("needed")


def test_hand_case_dc_fast_from_kva():
    # 62.5 kVA / (1.732 x 480) = 75.2 A; x 1.25 = 94.0 A; 100 A breaker, #3 copper.
    r = run(charger={"kind": "dc fast", "phase": 3, "volts": 480, "nameplate_input_amps": None,
                     "nameplate_input_kva": 62.5, "output_kw": 50})
    assert r.answer["answer"] == "100 A breaker, #3 copper"
    assert r.answer["load counted"].startswith("75.2 A continuous")


def test_hand_case_aluminum():
    # 60 A needed: #4 aluminum carries 65 A at 75 C; Table 250.122 at 60 A: #8 aluminum.
    r = run(material="al")
    assert r.answer["answer"] == "60 A breaker, #4 aluminum"
    assert r.answer["equipment ground"] == "#8 aluminum"


def test_restricted_setting_counts_in_2023_not_2017():
    setting = {"nameplate_input_amps": 48, "adjusted_setting_amps": 32, "setting_restricted_access": "yes"}
    assert run(charger=setting, nec_edition=2023).answer["breaker"].startswith("40 A")
    assert run(charger=setting, nec_edition=2017).answer["breaker"].startswith("60 A")


def test_missing_must_haves_are_asked_for():
    with pytest.raises(ValueError, match="material"):
        ohmni_calc.run(NAME, {k: v for k, v in job().items() if k != "material"})
    with pytest.raises(ValueError, match="input_power_factor"):
        run(charger={"nameplate_input_amps": None, "nameplate_input_kw": 11.5})


def test_shared_circuit_is_refused_by_name():
    with pytest.raises(ValueError, match="625.40"):
        run(only_outlet_on_circuit="no")


def test_picture_carries_the_headline():
    r = run()
    assert r.figure_svg.startswith("<svg") and "60 A" in r.figure_svg and "#6" in r.figure_svg


def test_a_480_volt_three_phase_receptacle_is_flagged():
    r = run(connection="receptacle", gfci_provided="yes",
            charger={"kind": "dc fast", "phase": 3, "volts": 480, "nameplate_input_amps": None,
                     "nameplate_input_kva": 30, "output_kw": 25})
    c = next(c for c in r.checks if c.name == "Receptacle at 480 V three-phase")
    assert c.state == "marginal" and "625.44" in c.detail


def test_a_failed_check_never_prints_the_two_figures_equal():
    # 40.03 A x 1.25 = 50.04 A. A 50 A breaker and #8 copper (50 A at 75 C) both fail; the text must not read
    # "50 A is under 50.0 A".
    r = run(charger={"volts": 240, "nameplate_input_amps": 40.03}, breaker_amps=50, wire_size="8")
    breaker = next(c for c in r.checks if c.name == "Breaker 50 A against 1.25 x the load")
    wire = next(c for c in r.checks if c.name == "Wire #8 copper against 1.25 x the load")
    assert breaker.state == "fail" and "under 50.04 A" in breaker.detail
    assert wire.state == "fail" and "against 50.04 A" in wire.detail


def test_a_breaker_already_there_is_checked_not_used_to_set_the_answer():
    # The contract: breaker_amps is checked, never used to set the answer. A 48 A charger needs a 60 A breaker and
    # #6 copper with a #10 ground; a 100 A breaker already there is over that, and the warning says what wire and
    # ground it would need (#3 copper, #8 copper ground).
    r = run(breaker_amps=100)
    assert r.answer["answer"] == "60 A breaker, #6 copper"
    assert r.answer["wire"] == "#6 copper at 75C"
    assert r.answer["equipment ground"] == "#10 copper"
    assert any("100 A breaker" in w and "#3 copper" in w and "#8 copper" in w for w in r.warnings)


def test_a_wire_the_table_does_not_have_is_refused_in_plain_words():
    # Aluminum starts at #12 in the ampacity table.
    with pytest.raises(ValueError, match="no aluminum #14"):
        run(wire_size="14", material="al")
