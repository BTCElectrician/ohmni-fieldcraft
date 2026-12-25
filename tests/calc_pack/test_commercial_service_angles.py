"""The commercial service study works each phase two ways: with the phase angles, the way a panel schedule counts a
phase, and with every load's current added straight, the safe bound. A comparison passes only on the straight sum,
fails on the figure with the angles, and is MARGINAL between them. Hand-worked cases and a sweep."""

import itertools
import json
import math
from decimal import Decimal
from pathlib import Path

import pytest

import ohmni_calc
from ohmni_calc import REGISTRY

NAME = "commercial-service-study"
ROOT = Path(__file__).resolve().parents[2]
HEAT = 10000 / 208  # one 10,000 VA line-to-line bank at 208 V, in amps on each of its two lines


def study(**changes):
    inputs = json.loads(json.dumps(REGISTRY[NAME]["example"]))
    # Two equal continuous heat banks, A-B and C-A: they meet on phase A 60 degrees apart.
    inputs["loads"] = [
        {"connection": c, "apparent_va": "10000", "power_factor": "1", "reactive_direction": "unity",
         "classification": "continuous", "source": f"Fictional heat bank {c}"} for c in ("A-B", "C-A")
    ]
    inputs.update(phase_conductor_size="1/0", neutral_conductor_size="6", service_equipment_limit_a="200",
                  service_device_a="125")
    inputs.update(changes)
    return ohmni_calc.run(NAME, inputs)


def check(r, name):
    return next(c for c in r.checks if c.name == name)


def test_phase_a_is_worked_with_the_angles_and_added_straight():
    a = study().answer
    with_angles = 2 * HEAT * math.cos(math.radians(30))  # 83.27 A, what a panel schedule shows
    assert float(a["phase_post_adjustment_with_angles_a"]["A"]) == pytest.approx(with_angles, abs=1e-9)
    assert float(a["phase_post_adjustment_loads_a"]["A"]) == pytest.approx(2 * HEAT, abs=1e-9)  # 96.15 A
    assert float(a["phase_pre_adjustment_with_angles_a"]["A"]) == pytest.approx(1.25 * with_angles, abs=1e-9)
    assert float(a["phase_pre_adjustment_floors_a"]["A"]) == pytest.approx(1.25 * 2 * HEAT, abs=1e-9)
    # Phases B and C carry one bank each, so the two ways agree there.
    assert float(a["phase_post_adjustment_with_angles_a"]["B"]) == pytest.approx(HEAT, abs=1e-9)
    assert a["method_id"] == "commercial-service-study-v7"


@pytest.mark.parametrize(("size", "state"), [("1", "pass"), ("2", "marginal"), ("3", "fail")])
def test_terminals_pass_on_the_straight_sum_and_fail_on_the_angles(size, state):
    # 75 C column: 1 is 130 A, 2 is 115 A, 3 is 100 A, against 104.09 A with the angles and 120.19 A straight.
    c = check(study(phase_conductor_size=size, service_device_a="100", service_equipment_limit_a="100"),
              "Phase conductor at terminals")
    assert c.state == state
    assert "104.09 A with the phase angles" in c.detail and "120.19 A added straight" in c.detail
    if state == "marginal":
        assert c.detail.startswith("MARGINAL: 115 A covers 104.09 A with the phase angles but not 120.19 A")
        assert "What settles it" in c.detail


@pytest.mark.parametrize(("size", "state"), [("2", "pass"), ("3", "marginal"), ("4", "fail")])
def test_after_adjustment_pass_on_the_straight_sum_and_fail_on_the_angles(size, state):
    # 90 C column x 0.8 for four conductors: 2 is 104 A, 3 is 92 A, 4 is 76 A, against 83.27 A and 96.15 A.
    c = check(study(phase_conductor_size=size, neutral_conductor_size="8", service_device_a="70",
                    service_equipment_limit_a="70"), "Phase conductor after adjustment")
    assert c.state == state
    assert "83.27 A with the phase angles" in c.detail and "96.15 A added straight" in c.detail


@pytest.mark.parametrize(("device", "state"), [("125", "pass"), ("110", "marginal"), ("100", "fail")])
def test_the_main_passes_on_the_straight_sum_and_fails_on_the_angles(device, state):
    c = check(study(service_device_a=device), "Direct service protection")
    assert c.state == state
    assert "lower bound" not in c.detail
    if state == "marginal":
        assert c.detail.startswith("MARGINAL: 110 A candidate covers 104.09 A with the phase angles but not "
                                   "120.19 A added straight")
        assert "What settles it" in c.detail
    else:
        assert "needs 104.09 A with the phase angles and 120.19 A added straight" in c.detail


def test_a_main_over_the_ceiling_still_fails():
    c = check(study(service_device_a="175", service_equipment_limit_a="150"), "Direct service protection")
    assert c.state == "fail" and "136 A conductor/equipment ceiling" in c.detail  # 1/0 after adjustment


def test_the_service_minimum_is_named_as_that():
    c = check(study(loads=[{"connection": "A-N", "apparent_va": "1200", "power_factor": "1",
                            "reactive_direction": "unity", "classification": "noncontinuous",
                            "source": "Fictional one row"}], service_device_a="60"), "Direct service protection")
    assert c.state == "pass" and "needs the 60 A ordinary service minimum" in c.detail


def test_cancellation_inside_a_class_is_credited_only_on_the_angled_figure():
    # A lagging motor and a leading capacitor bank on A-N: with the angles they partly cancel.
    loads = [{"connection": "A-N", "apparent_va": "6000", "power_factor": "0.6", "reactive_direction": d,
              "classification": "noncontinuous", "source": f"Fictional {d} row"} for d in ("lagging", "leading")]
    a = study(loads=loads).answer
    assert float(a["phase_post_adjustment_with_angles_a"]["A"]) == pytest.approx(2 * 50 * 0.6, abs=1e-9)
    assert float(a["phase_post_adjustment_loads_a"]["A"]) == pytest.approx(100, abs=1e-9)


NORTHLINE = {  # option: (terminals, after adjustment, main)
    "Bid": ("pass", "pass", "pass"),
    "Addendum": ("marginal", "marginal", "fail"),
    "Intermediate": ("pass", "pass", "marginal"),
    "Reprice": ("pass", "pass", "pass"),
    "Wire": ("pass", "pass", "fail"),
}


@pytest.mark.parametrize("option", NORTHLINE)
def test_every_northline_option(option):
    inputs = json.loads((ROOT / "examples/calculations/northline" / f"{option}.json").read_text(encoding="utf-8"))
    r = ohmni_calc.run(NAME, inputs)
    got = tuple(check(r, n).state for n in ("Phase conductor at terminals", "Phase conductor after adjustment",
                                             "Direct service protection"))
    assert got == NORTHLINE[option]


def _straight_states(r, device, equipment):
    """What the straight sum alone decides, the v5 method: pass when the bound passes, else fail."""
    a = r.answer
    need_pre = max(max(Decimal(v) for v in a["phase_pre_adjustment_floors_a"].values()), Decimal(60))
    need_post = max(max(Decimal(v) for v in a["phase_post_adjustment_loads_a"].values()), Decimal(60))
    term, adj = Decimal(a["phase_terminal_ampacity_a"]), Decimal(a["phase_adjusted_ampacity_a"])
    return {
        "Phase conductor at terminals": term >= need_pre,
        "Phase conductor after adjustment": adj >= need_post,
        "Direct service protection": need_pre <= Decimal(device) <= min(term, adj, Decimal(equipment)),
    }


SWEEP = list(itertools.product(
    ("0", "4000", "6000", "6700", "8000", "10000", "15000"),   # heat VA a bank
    ("1", "0.8"),                                              # heat power factor
    ("2", "1/0", "2/0", "3/0"),                                # phase size
    ("100", "125", "150", "175", "200"),                       # main
))


@pytest.mark.parametrize(("va", "pf", "size", "device"), SWEEP)
def test_sweep_nothing_passes_that_the_straight_sum_fails(va, pf, size, device):
    loads = [{"connection": c, "apparent_va": va, "power_factor": pf,
              "reactive_direction": "unity" if pf == "1" else "lagging", "classification": "continuous",
              "source": f"Fictional bank {c}"} for c in ("A-B", "B-C", "C-A")]
    loads.append({"connection": "A-N", "apparent_va": "4800", "power_factor": "1", "reactive_direction": "unity",
                  "classification": "noncontinuous", "source": "Fictional receptacles"})
    r = study(loads=loads, phase_conductor_size=size, neutral_conductor_size=size, service_device_a=device,
              service_equipment_limit_a="200")
    for name, bound_passes in _straight_states(r, device, "200").items():
        state = check(r, name).state
        assert state in ("pass", "marginal", "fail")
        assert (state == "pass") == bound_passes, (name, state, check(r, name).detail)


def _balanced(neutral, minimum="40"):
    # 9,000 VA line to neutral on each phase at 120 V: 75 A a phase, a real neutral near 0, 225 A added straight.
    loads = [{"connection": f"{p}-N", "apparent_va": "9000", "power_factor": "1", "reactive_direction": "unity",
              "classification": "noncontinuous", "source": f"Fictional lighting {p}"} for p in "ABC"]
    r = study(loads=loads, phase_conductor_size="1/0", neutral_conductor_size=neutral, neutral_minimum_a=minimum)
    return check(r, "Neutral conductor at terminals and after adjustment")


# 90 C column x 0.8 for four conductors: 6 is 60 A, 3 is 92 A; 1/0 is 136 A. The heaviest phase is 75 A.
@pytest.mark.parametrize(("neutral", "state"), [("6", "fail"), ("3", "marginal"), ("1/0", "marginal")])
def test_a_full_size_neutral_on_a_balanced_board_is_not_failed(neutral, state):
    c = _balanced(neutral)
    assert c.state == state, c.detail
    assert "75 A on the heaviest phase" in c.detail and "225 A added straight" in c.detail


def test_the_supplied_neutral_minimum_still_fails_a_smaller_neutral():
    c = _balanced("3", minimum="100")
    assert c.state == "fail" and "92 A compared with 100 A as the supplied minimum" in c.detail


def test_a_neutral_passes_only_on_the_straight_sum():
    loads = [{"connection": f"{p}-N", "apparent_va": "3000", "power_factor": "1", "reactive_direction": "unity",
              "classification": "continuous", "source": f"Fictional {p}"} for p in "ABC"]  # 25 A each, 93.75 A straight
    for neutral, state in (("3", "marginal"), ("2", "pass")):  # 92 A and 104 A
        c = check(study(loads=loads, neutral_conductor_size=neutral), "Neutral conductor at terminals and after adjustment")
        assert c.state == state, c.detail
