"""The wire the EV tools pick: common sizes, up to 600 kcmil unless the job allows bigger, in parallel sets of 1/0 and
up where one wire will not do. ev-fleet-demand and ev-branch-circuit share the picker, so they never disagree.

Run: uv run pytest tests/calc_pack
"""
import copy

import pytest

import ohmni_calc
from ohmni_calc import ev_common as ev
from ohmni_calc import tables

FLEET, BRANCH = "ev-fleet-demand", "ev-branch-circuit"


def fleet(**changes):
    d = copy.deepcopy(ohmni_calc.REGISTRY[FLEET]["example"])
    d.update(changes)
    return ohmni_calc.run(FLEET, {k: v for k, v in d.items() if v is not None})


def big_dc(**changes):
    # 360 kVA in at 480 V three-phase: 360,000 / (1.732 x 480) = 433.0 A, x 1.25 = 541.3 A, a 600 A breaker.
    d = {"charger": {"kind": "dc fast", "phase": 3, "volts": 480, "nameplate_input_kva": 360, "output_kw": 330},
         "connection": "hardwired", "material": "cu", "terminals_75c": "yes", "only_outlet_on_circuit": "yes"}
    d.update(changes)
    return ohmni_calc.run(BRANCH, d)


def step(r, label):
    return next(s for s in r.steps if s.label == label)


def test_card_feeder_is_four_sets_of_600_not_three_of_1000():
    # 1,330.0 A minimum on a 1600 A device. Over 800 A the wire has to carry the device: 600 kcmil copper at 75 C is
    # 420 A, 3 x 420 = 1,260 is short, 4 x 420 = 1,680 carries it. 1000 kcmil would do it in 3 sets (3 x 545).
    r = fleet()
    assert r.answer["feeder, no management"] == "1600 A device, 4 sets of 600 kcmil copper at 75C (1,330.0 A minimum)"
    s = step(r, "Feeder, no management: device and wire")
    assert "common sizes, up to 600 kcmil, unless you allow bigger" in s.formula
    assert "this pack's choice, not code" in s.formula
    bigger = step(r, "Feeder, no management: a bigger size")
    assert "3 sets of 1000 kcmil copper" in bigger.result and "largest_wire_size" in bigger.result
    # the managed feeder is already 2 sets of 600 and takes no line about a bigger size
    assert r.answer["feeder, managed"].startswith("800 A device, 2 sets of 600 kcmil copper")
    assert not [x for x in r.steps if x.label == "Feeder, managed: a bigger size"]


def test_allowing_bigger_gives_the_old_pick():
    r = fleet(largest_wire_size="1000 kcmil")
    assert r.answer["feeder, no management"].startswith("1600 A device, 3 sets of 1000 kcmil copper")
    assert "up to 1000 kcmil, as you allowed" in step(r, "Feeder, no management: device and wire").formula


@pytest.mark.parametrize("bad", ["2", "#6", "1250", "two hundred"])
def test_a_size_outside_the_table_is_refused_saying_what_is_allowed(bad):
    with pytest.raises(ValueError, match=r"largest_wire_size.*1/0.*1000 kcmil"):
        fleet(largest_wire_size=bad)
    with pytest.raises(ValueError, match=r"largest_wire_size.*1/0.*1000 kcmil"):
        big_dc(largest_wire_size=bad)


def test_nothing_under_the_cap_in_12_sets_says_the_cap_is_why():
    groups = copy.deepcopy(ohmni_calc.REGISTRY[FLEET]["example"]["charger_groups"])
    groups[0]["count"] = 20         # 6000 A feeder with no management
    with pytest.raises(ValueError, match=r"up to 600 kcmil.*largest_wire_size"):
        fleet(charger_groups=groups)
    r = fleet(charger_groups=groups, largest_wire_size="1000")
    assert "12 sets of 900 kcmil copper" in r.answer["feeder, no management"]


def test_branch_circuit_picks_two_sets_and_asks_about_the_lugs():
    # 541.3 A on a 600 A breaker. One wire would be 1000 kcmil (545 A at 75 C; 900 kcmil's 520 A is short of 541.3).
    # Under 600 kcmil: 2 x 300 kcmil at 285 A = 570 A, carries 541.3 and the 600 A breaker is the next size up.
    r = big_dc()
    assert r.answer["wire"].startswith("2 sets of 300 kcmil copper")
    assert any("lugs" in w and "2 wires" in w for w in r.warnings)
    one = big_dc(largest_wire_size="1000")
    assert one.answer["wire"].startswith("1000 kcmil copper")
    assert "1000 kcmil copper" in step(r, "A bigger size").result
    assert not any("lugs" in w for w in one.warnings)


def test_the_two_tools_pick_the_same_wire_for_the_same_amps():
    r = big_dc()
    sets, size, *_ = ev.pick_wire("cu", 600, 541.3, True)
    assert r.answer["wire"].startswith(ev.size_words(sets, size, "cu"))


CAPS = ["1/0", "4/0", "250", "500", "600", "750", "1000"]


@pytest.mark.parametrize("material", ["cu", "al"])
@pytest.mark.parametrize("cap", CAPS)
def test_sweep_the_pick_always_carries_the_load_and_never_passes_the_cap(material, cap):
    t = tables.TABLES["ampacity_" + material]
    floor = tables.size_index(tables.PARALLEL_MIN_SIZE)
    for device in tables.TABLES["standard_ocpd"]["values"]["ratings"]:
        if device < 15 or device > 6000:
            continue
        for share in (0.8, 0.9, 0.99, 1.0):
            minimum = device * share
            try:
                sets, size, each, col, up, _ = ev.pick_wire(material, device, minimum, True, largest=cap)
            except ValueError as e:
                assert "largest_wire_size" in str(e) or "bus duct" in str(e), (device, cap, str(e))
                continue
            assert tables.size_index(size) <= tables.size_index(cap), (device, cap, size)
            if sets > 1:
                assert tables.size_index(size) >= floor, (device, cap, sets, size)
            assert each == t["values"][size][t["columns"].index(col)]
            assert sets * each >= minimum - 1e-9, (device, cap, sets, size)
            protected = sets * each >= device - 1e-9 or (device <= tables.next_size_up_limit()
                                                       and tables.next_standard_ocpd(sets * each, fuses=True) >= device)
            assert protected, (device, cap, sets, size)


def test_contract_case_4_setpoint_300_kva_takes_two_sets_of_250():
    # 1.25 x (360.8 + 30) = 488.6 A on a 500 A device: 250 kcmil copper at 75 C is 255 A, 2 x 255 = 510 A.
    r = fleet(management={"setpoint_kva": 300})
    assert r.answer["feeder, managed"] == "500 A device, 2 sets of 250 kcmil copper at 75C (488.6 A minimum)"
    assert "800 kcmil copper" in step(r, "Feeder, managed: a bigger size").result


def test_contract_case_5_aluminum_no_other_load():
    # 1,292.5 A on 1600 A: 600 kcmil aluminum is 340 A at 75 C, 4 x 340 = 1,360 short of the device, 5 x 340 = 1,700.
    # Managed 750.0 A on 800 A: 2 x 340 = 680 is short; 350 kcmil is 250 A, 3 x 250 = 750, and 800 A is the next size
    # up from 750.
    r = fleet(material="al", other_load_amps=0, other_load_continuous=None)
    assert r.answer["feeder, no management"] == "1600 A device, 5 sets of 600 kcmil aluminum at 75C (1,292.5 A minimum)"
    assert r.answer["feeder, managed"] == "800 A device, 3 sets of 350 kcmil aluminum at 75C (750.0 A minimum)"
