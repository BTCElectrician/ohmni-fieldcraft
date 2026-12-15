"""Motor circuit against contracts/motor-circuit.md. Run: python3 -m unittest discover -s tests

Every hand case in the contract is a test here, numbered the same. The arithmetic is in the comments the way the
contract gives it. Table currents at 460 V: 1/2 hp 1.1 A, 7-1/2 hp 11 A, 10 hp 14 A, 25 hp 34 A, 50 hp 65 A,
60 hp 77 A, 75 hp 96 A, 250 hp 302 A.
"""
import gzip
import json
import pathlib
import re
import unittest

import ohmni_calc
from ohmni_calc import tables

# All 460 V, three-phase, squirrel cage, copper, unless said.
KIND = {"volts": 460, "phase": 3, "motor_type": "squirrel cage", "material": "cu"}
# Hand case 1: 25 hp, nameplate 32, SF 1.15, low-speed or high-torque no, design B, lugs marked 75 yes.
CASE1 = dict(KIND, hp=25, nameplate_fla=32, service_factor=1.15, low_speed_or_high_torque="no",
             design_letter="B", terminals_marked_75c="yes")
BASIS = "Table ampacity at 30 C with three or fewer current-carrying wires, before any correction for heat or bundling"
LINE_LEADS = ("for overloads in the line leads of a full-voltage starter. Set an adjustable relay, or pick heaters, "
              "by the nameplate amps and the maker's instructions. Dialing a relay to this figure sets it too high.")
EVIDENCE = (pathlib.Path(__file__).resolve().parent / "review_evidence" / "contract_reviews" / "motor-circuit"
            / "second_read")


def saved(name):
    """A second-read input saved as {"calculator": ..., "inputs": {...}}."""
    path = EVIDENCE / name
    raw = gzip.open(path, "rt", encoding="utf-8").read() if name.endswith(".gz") else path.read_text(encoding="utf-8")
    return json.loads(raw)["inputs"]


def run(inputs):
    return ohmni_calc.run("motor-circuit", inputs)


def drop(d, *keys):
    return {k: v for k, v in d.items() if k not in keys}


def step(r, label):
    return next(s for s in r.steps if s.label == label)


class Base(unittest.TestCase):
    def wire(self, r, expected):
        """The wire answer starts with the size and says its basis in words."""
        self.assertTrue(r.answer["branch wire"].startswith(expected + "."), r.answer["branch wire"])
        self.assertIn(BASIS, r.answer["branch wire"])

    def overload(self, r, expected):
        self.assertEqual(r.answer["overload"], f"{expected}, {LINE_LEADS}")


class HandCases(Base):
    def test_class_cc_keeps_its_own_maximum_and_ceiling(self):
        e = dict(CASE1, hp=15, nameplate_fla=21, fuse_type="Class CC", fuse_amps=30)
        r = run(e)
        self.assertEqual(r.checks[0].state, "pass")
        self.assertIn("Class CC fuse against 30 A maximum", r.checks[0].name)
        self.assertIn("30 A maximum Class CC fuse", r.answer["fuse"])
        self.assertIn("40 A maximum dual-element fuse", r.answer["dual-element fuse"])
        self.assertEqual(r.answer["non-time-delay fuse"], "70 A maximum")
        self.assertIn("Class CC 30 A max", r.figure_svg)
        self.assertNotIn("Fuse 40 A max", r.figure_svg)
        self.assertIn("Dual-element", run(CASE1).figure_svg)
        self.assertIn("30 A maximum Class CC fuse", run(drop(e, "fuse_amps")).answer["fuse"])
        r = run(dict(e, hp=5, nameplate_fla=7.2))
        self.assertEqual(r.checks[0].state, "marginal")
        self.assertIn("25 A maximum", r.checks[0].detail)
        self.assertIn("30 A starting ceiling", r.checks[0].detail)
        self.assertNotIn("30.4 A starting ceiling", r.checks[0].detail)
        self.assertIn("Class CC", r.checks[0].detail)
        self.assertIn("Class CC", run(dict(CASE1, fuse_type="Class CC")).answer["FAILED"])
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            run(dict(e, fuse_type="not Class CC"))

    def test_case_01_the_built_in_example(self):
        r = run(CASE1)
        # Wire 34 x 1.25 = 42.5 A, 75 C, #8 (50 A)
        self.wire(r, "#8 Cu at 75C (50 A, needs 42.5 A)")
        # Breaker 34 x 2.5 = 85, so 90 A
        self.assertEqual(r.answer["breaker"], "90 A maximum inverse-time breaker")
        # Dual-element 34 x 1.75 = 59.5, so 60 A
        self.assertEqual(r.answer["fuse"], "60 A maximum dual-element fuse")
        # Non-time-delay 34 x 3 = 102, so 110 A
        self.assertEqual(r.answer["non-time-delay fuse"], "110 A maximum")
        # Instantaneous 34 x 8 = 272 A
        self.assertEqual(r.answer["instantaneous-trip breaker"], "set at or under 272 A")
        # Overload 32 x 1.25 = 40.0 A, the most it may trip at, never a dial setting.
        self.overload(r, "must trip at or under 40.0 A (125% of 32 A nameplate)")
        self.assertEqual(step(r, "Overload").result, "must trip at or under 40.0 A (125% of 32 A nameplate)")
        self.assertIn("Overload trips at or under 40.0 A", r.figure_svg)
        # Disconnect 34 x 1.15 = 39.1 A
        self.assertEqual(r.answer["disconnect"], "at least 39.1 A, and horsepower rated")
        self.assertTrue(r.answer["breaker and fuses from"].startswith("34 A, the table"))
        # The built-in example is this case.
        self.assertEqual(ohmni_calc.REGISTRY["motor-circuit"]["example"], CASE1)

    def test_case_02_lugs_not_said_design_b_is_75_c_on_its_own(self):
        # 110.14(C)(1)(a)(4): a motor marked design B, C, or D permits 75 C wire at its 75 C ampacity, on its own.
        # Case 1 is design B, so with the lugs not said it is still 75 C: #8, 50 A, for 42.5 A. Before: #6 at 60 C.
        r = run(drop(CASE1, "terminals_marked_75c"))
        self.wire(r, "#8 Cu at 75C (50 A, needs 42.5 A)")
        self.assertFalse(any("75 C would allow" in w for w in r.warnings))
        # With no letter and no marking: 60 C, #6, and the warning says either one would allow #8.
        r = run(drop(CASE1, "terminals_marked_75c", "design_letter"))
        self.wire(r, "#6 Cu at 60C (55 A, needs 42.5 A)")
        self.assertTrue(any("75 C would allow #8 Cu" in w and "either one is enough" in w for w in r.warnings))

    def test_case_03_low_speed_not_said_uses_the_smaller(self):
        # Breaker from the smaller, 32: 32 x 2.5 = 80, so 80 A. Dual-element 32 x 1.75 = 56, so 60 A.
        # Wire still from 34: 42.5 A.
        r = run(drop(CASE1, "low_speed_or_high_torque"))
        self.assertEqual(r.answer["breaker"], "80 A maximum inverse-time breaker")
        self.assertEqual(r.answer["fuse"], "60 A maximum dual-element fuse")
        self.wire(r, "#8 Cu at 75C (50 A, needs 42.5 A)")
        self.assertIn("smaller", step(r, "Current the breaker and fuse maximums are sized from").result)
        # From 34 the breaker would be 90 A, so the warning names the larger, the 34 A table.
        self.assertTrue(any("If it is neither, say so and they come from the 34 A table" in w for w in r.warnings))
        # 90 A: over 80, within 90. MARGINAL, and the question that clears it comes first.
        r = run(drop(dict(CASE1, breaker_amps=90), "low_speed_or_high_torque"))
        self.assertEqual(r.checks[0].state, "marginal")
        self.assertTrue(r.checks[0].detail.startswith("MARGINAL. Say whether the motor is under 1,200 rpm or high "
                                                      "torque. If it is neither, the table current sets the maximum "
                                                      "at 90 A and the ceiling at 136 A, and this 90 A inverse-time "
                                                      "breaker is within the maximum."), r.checks[0].detail)
        self.assertNotIn("will not start", r.checks[0].detail)
        self.assertNotIn("will not start", r.answer["MARGINAL"])
        # 100 A: over 80 and 90, under both ceilings (128 and 136 A). Same verdict both ways: will not start.
        r = run(drop(dict(CASE1, breaker_amps=100), "low_speed_or_high_torque"))
        self.assertEqual(r.checks[0].state, "marginal")
        self.assertIn("will not start on the 80 A device", r.checks[0].detail)

    def test_case_04_nameplate_over_table_kind_not_said(self):
        # 10 hp, nameplate 18, SF 1.15. Breaker from the smaller, 14: 14 x 2.5 = 35, so 35 A.
        # Dual-element 14 x 1.75 = 24.5, so 25 A. Non-time-delay 14 x 3 = 42, so 45 A.
        # Wire from 18: 18 x 1.25 = 22.5 A, 60 C (nothing said), #12 is 20 A short, #10 is 30 A.
        # Overload 18 x 1.25 = 22.5 A.
        r = run(dict(KIND, hp=10, nameplate_fla=18, service_factor=1.15))
        self.assertEqual(r.answer["breaker"], "35 A maximum inverse-time breaker")
        self.assertEqual(r.answer["fuse"], "25 A maximum dual-element fuse")
        self.assertEqual(r.answer["non-time-delay fuse"], "45 A maximum")
        self.wire(r, "#10 Cu at 60C (30 A, needs 22.5 A)")
        self.overload(r, "must trip at or under 22.5 A (125% of 18 A nameplate)")
        # From 18 the breaker would be 45 A: the warning names the 18 A nameplate.
        self.assertTrue(any("they come from the 18 A nameplate" in w for w in r.warnings))
        # 45 A breaker: within the nameplate's maximum. MARGINAL, asking the question.
        r = run(dict(KIND, hp=10, nameplate_fla=18, service_factor=1.15, breaker_amps=45))
        self.assertEqual(r.checks[0].state, "marginal")
        self.assertIn("If it is one of those, the nameplate current sets the maximum at 45 A", r.checks[0].detail)
        # The small-wire limits do not apply, and the step says what the rule allows, never that it is right.
        s = step(r, "Small-wire breaker limit")
        self.assertIn("240.4(G)", s.formula)
        self.assertIn("The rule allows #10 on a device over 30 A", s.result)

    def test_case_05_low_speed_yes_uses_the_nameplate(self):
        # Breaker from 18: 18 x 2.5 = 45 A. Dual-element 18 x 1.75 = 31.5, so 35 A. Non-time-delay 18 x 3 = 54, so 60 A.
        r = run(dict(KIND, hp=10, nameplate_fla=18, low_speed_or_high_torque="yes"))
        self.assertEqual(r.answer["breaker"], "45 A maximum inverse-time breaker")
        self.assertEqual(r.answer["fuse"], "35 A maximum dual-element fuse")
        self.assertEqual(r.answer["non-time-delay fuse"], "60 A maximum")

    def test_case_06_rpm_under_1200_is_slow(self):
        # 50 hp, rpm 880, under 1,200. Breaker from 60: 60 x 2.5 = 150 A.
        # Wire from 65: 65 x 1.25 = 81.25 A, 60 C, #4 is 70 A short, #3 is 85 A.
        r = run(dict(KIND, hp=50, rpm=880, nameplate_fla=60))
        self.assertEqual(r.answer["breaker"], "150 A maximum inverse-time breaker")
        self.wire(r, "#3 Cu at 60C (85 A, needs 81.25 A)")
        self.assertIn("rpm", step(r, "Current the breaker and fuse maximums are sized from").result)
        # The rpm says slow and they said no: the rpm wins, and a warning says so.
        r = run(dict(KIND, hp=50, rpm=880, nameplate_fla=60, low_speed_or_high_torque="no"))
        self.assertEqual(r.answer["breaker"], "150 A maximum inverse-time breaker")
        self.assertTrue(any("The rpm wins" in w for w in r.warnings))
        # 1,750 rpm is not slow: said no, the breaker comes from the 65 A table, 65 x 2.5 = 162.5, so 175 A.
        r = run(dict(KIND, hp=50, rpm=1750, nameplate_fla=60, low_speed_or_high_torque="no"))
        self.assertEqual(r.answer["breaker"], "175 A maximum inverse-time breaker")
        for bad in (150, 3700):
            with self.assertRaises(ValueError):
                run(dict(KIND, hp=50, rpm=bad, nameplate_fla=60))

    def test_case_07_breaker_between_maximum_and_ceiling_is_marginal(self):
        # Maximum 90. Ceiling 34 x 4 = 136 (400 percent, 34 A is 100 A or less). 125 is MARGINAL.
        r = run(dict(CASE1, breaker_amps=125))
        self.assertEqual(r.checks[0].state, "marginal")
        self.assertIn("136 A", r.checks[0].detail)
        self.assertIn("430.52(C)(1)(b)", r.checks[0].detail)
        self.assertIn("MARGINAL", list(r.answer)[0])
        # At the maximum it passes, with the step about the starter's own marking.
        r = run(dict(CASE1, breaker_amps=90))
        self.assertEqual(r.checks[0].state, "pass")
        self.assertIn("430.52(C)(2)", step(r, "Starter marking, inverse-time breaker").formula)

    def test_case_08_breaker_over_the_ceiling_fails(self):
        # 150 is over 136. FAIL, and the answer leads with it.
        r = run(dict(CASE1, breaker_amps=150))
        self.assertEqual(r.checks[0].state, "fail")
        self.assertEqual(list(r.answer)[0], "FAILED")
        self.assertNotIn("PASS", r.figure_svg)

    def test_case_09_fuse_without_its_kind_is_refused(self):
        with self.assertRaises(ValueError) as cm:
            run(dict(CASE1, fuse_amps=60))
        self.assertIn("dual element", str(cm.exception))
        # With the kind: 60 A dual element is at the 60 A maximum. A 110 A non time delay is at its maximum.
        self.assertEqual(run(dict(CASE1, fuse_amps=60, fuse_type="dual element")).checks[0].state, "pass")
        self.assertEqual(run(dict(CASE1, fuse_amps=110, fuse_type="non time delay")).checks[0].state, "pass")
        # Dual element ceiling 34 x 2.25 = 76.5: 70 A is MARGINAL, 80 A fails.
        self.assertEqual(run(dict(CASE1, fuse_amps=70, fuse_type="time delay")).checks[0].state, "marginal")
        self.assertEqual(run(dict(CASE1, fuse_amps=80, fuse_type="dual-element")).checks[0].state, "fail")
        # Non time delay ceiling 34 x 4 = 136: 125 A is MARGINAL, 150 A fails.
        self.assertEqual(run(dict(CASE1, fuse_amps=125, fuse_type="non-time-delay")).checks[0].state, "marginal")
        self.assertEqual(run(dict(CASE1, fuse_amps=150, fuse_type="non time delay")).checks[0].state, "fail")
        with self.assertRaises(ValueError):
            run(dict(CASE1, fuse_amps=60, fuse_type="fast"))
        # A fuse kind with no fuse size is read, and a step says there was nothing to check.
        r = run(dict(CASE1, fuse_type="dual element"))
        self.assertEqual(step(r, "Fuse kind").result, "nothing to check")

    def test_case_10_wound_rotor(self):
        # 34 x 1.5 = 51, so 60 A breaker, 60 A either fuse.
        r = run(dict(drop(CASE1, "design_letter"), motor_type="wound rotor"))
        self.assertEqual(r.answer["breaker"], "60 A maximum inverse-time breaker")
        self.assertEqual(r.answer["fuse"], "60 A maximum dual-element fuse")
        self.assertEqual(r.answer["non-time-delay fuse"], "60 A maximum")

    def test_case_11_synchronous_and_dc_are_refused(self):
        for bad in ("synchronous", "sync", "DC", "dc shunt"):
            with self.assertRaises(ValueError):
                run(dict(CASE1, motor_type=bad))

    def test_case_12_nameplate_far_over_the_table_is_refused(self):
        # 64 / 34 = 1.88 times, over 1.3, and the kind was not said.
        for extra in ({}, {"low_speed_or_high_torque": "no"}):
            with self.assertRaises(ValueError) as cm:
                run(dict(KIND, hp=25, nameplate_fla=64, **extra))
            msg = str(cm.exception)
            for bit in ("64", "34", "1.88", "230/460", "read the amps for the voltage they are running"):
                self.assertIn(bit, msg)

    def test_case_13_nameplate_over_the_table_runs_on_a_slow_motor(self):
        # 48 / 34 = 1.41 times: runs with a warning. Breaker from 48: 48 x 2.5 = 120, so 125 A.
        # Overload 48 x 1.25 = 60.0 A.
        r = run(dict(KIND, hp=25, nameplate_fla=48, service_factor=1.15, low_speed_or_high_torque="yes"))
        self.assertEqual(r.answer["breaker"], "125 A maximum inverse-time breaker")
        self.overload(r, "must trip at or under 60.0 A (125% of 48 A nameplate)")
        self.assertTrue(any("1.41 times" in w for w in r.warnings))

    def test_case_14_the_dual_voltage_slip_is_refused_even_slow(self):
        # 62 / 34 = 1.82 times, over 1.5. The 62/31 plate read at the wrong voltage.
        for extra in ({"low_speed_or_high_torque": "yes"}, {"rpm": 880}):
            with self.assertRaises(ValueError) as cm:
                run(dict(KIND, hp=25, nameplate_fla=62, **extra))
            msg = str(cm.exception)
            self.assertIn("1.82", msg)
            self.assertIn("read the amps for the voltage they are running", msg)
            # It never says what answer would get the job through.
            for hint in ("1.5", "1.3", "low-speed", "high-torque", "slow", "say so"):
                self.assertNotIn(hint, msg)
        # Under half the table is refused either way: 16 / 34 = 0.47.
        for extra in ({}, {"low_speed_or_high_torque": "yes"}):
            with self.assertRaises(ValueError):
                run(dict(KIND, hp=25, nameplate_fla=16, **extra))
        # The edges run: 44.2 / 34 = 1.30, 51 / 34 = 1.50 slow. The 0.5 edge on a 1/2 hp motor: 0.55 / 1.1 = 0.50
        # runs (power in 1.732 x 460 x 0.55 = 438 W, over 373 W out), 0.54 is 0.49 and refused. On 25 hp the
        # physical check refuses before 0.5: 17 A is 13,544 W in against 18,650 W out.
        run(dict(KIND, hp=25, nameplate_fla=44.2))
        run(dict(KIND, hp="1/2", nameplate_fla=0.55))
        with self.assertRaises(ValueError):
            run(dict(KIND, hp="1/2", nameplate_fla=0.54))
        run(dict(KIND, hp=25, nameplate_fla=51, low_speed_or_high_torque="yes"))

    def test_case_15_no_service_factor_is_115_percent(self):
        # Overload 32 x 1.15 = 36.8 A, and a step says why.
        r = run(drop(CASE1, "service_factor"))
        self.overload(r, "must trip at or under 36.8 A (115% of 32 A nameplate)")
        self.assertIn("no service factor given", step(r, "Overload percent").substitution)
        self.assertIn("no temperature rise given", step(r, "Overload percent").substitution)
        self.assertIn("not the ambient", step(r, "Overload percent").formula)
        # Service factor 1.0: 115 too.
        self.overload(run(dict(CASE1, service_factor=1.0)), "must trip at or under 36.8 A (115% of 32 A nameplate)")

    def test_temperature_rise_40_c_or_less_is_125_percent(self):
        # 430.32(A)(1), 2017: 125 percent for a marked service factor 1.15 or more, 125 percent for a marked
        # temperature rise of 40 C or less, 115 for all others, each of the NAMEPLATE full-load current.
        # Service factor 1.0 and rise 40 C: 32 x 1.25 = 40.0 A. Rise 50 C: 32 x 1.15 = 36.8 A.
        r = run(dict(CASE1, service_factor=1.0, temperature_rise_c=40))
        self.overload(r, "must trip at or under 40.0 A (125% of 32 A nameplate)")
        self.assertIn("temperature rise 40 C", step(r, "Overload percent").substitution)
        self.overload(run(dict(CASE1, service_factor=1.0, temperature_rise_c=50)),
                      "must trip at or under 36.8 A (115% of 32 A nameplate)")
        # No service factor, rise 40 C: 125 too.
        self.overload(run(dict(drop(CASE1, "service_factor"), temperature_rise_c=40)),
                      "must trip at or under 40.0 A (125% of 32 A nameplate)")
        # The percent is taken on the nameplate, not the table: table 34 A, nameplate 32 A, 40.0 not 42.5.
        r = run(dict(CASE1, service_factor=1.0, temperature_rise_c="40"))
        self.assertIn("32 x 1.25", step(r, "Overload").substitution)
        # A rise outside what motors are marked is refused with what to read.
        for bad in (10, 400):
            with self.assertRaises(ValueError) as cm:
                run(dict(CASE1, temperature_rise_c=bad))
            self.assertIn("RISE", str(cm.exception))

    def test_case_16_250_hp(self):
        # Wire 302 x 1.25 = 377.5 A, 75 C, 400 kcmil is 335 A short, 500 kcmil is 380 A.
        # Breaker 302 x 2.5 = 755, so 800 A. Dual-element 302 x 1.75 = 528.5, so 600 A. Disconnect 302 x 1.15 = 347.3 A.
        r = run(dict(KIND, hp=250, nameplate_fla=290, service_factor=1.15, low_speed_or_high_torque="no"))
        self.wire(r, "500 kcmil Cu at 75C (380 A, needs 377.5 A)")
        self.assertEqual(r.answer["breaker"], "800 A maximum inverse-time breaker")
        self.assertEqual(r.answer["fuse"], "600 A maximum dual-element fuse")
        self.assertEqual(r.answer["disconnect"], "at least 347.3 A, and horsepower rated")
        # Breaker current over 100 A: the breaker ceiling is 300 percent, 302 x 3 = 906 A. 900 A is MARGINAL.
        self.assertEqual(run(dict(KIND, hp=250, nameplate_fla=290, low_speed_or_high_torque="no",
                                  breaker_amps=900)).checks[0].state, "marginal")
        # 250 hp at 230 V has no row: refused.
        with self.assertRaises(ValueError) as cm:
            run(dict(KIND, hp=250, volts=230, nameplate_fla=600))
        self.assertIn("460 V and 575 V", str(cm.exception))

    def test_case_17_over_100_a_small_wire_asks_the_lug_like_100_a_and_under(self):
        # 96 x 1.25 = 120 A, over 100. #1 and smaller lands on a terminal made for #14 through #1, which is 60 C on
        # any circuit unless every lug is marked 75 C and the design letter is B, C or D (110.14(C)(1)(a)), the same
        # question as 100 A and under. Not said: #1 at 60 C is 110 A, short; 1/0 is past those terminals, 75 C,
        # 150 A. So 1/0, and the warning names #1 at 75 C.
        r = run(dict(KIND, hp=75, nameplate_fla=92, low_speed_or_high_torque="no"))
        self.wire(r, "1/0 Cu at 75C (150 A, needs 120 A)")
        self.assertTrue(any("75 C would allow #1 Cu" in w for w in r.warnings))
        # Lugs marked 75 C and design B: #1 at 75 C, 130 A, and no warning.
        r = run(dict(KIND, hp=75, nameplate_fla=92, low_speed_or_high_torque="no", terminals_marked_75c="yes",
                     design_letter="B"))
        self.wire(r, "#1 Cu at 75C (130 A, needs 120 A)")
        self.assertFalse(any("75 C would allow" in w for w in r.warnings))
        # A lug marked 60 C only holds it at 60 C: #1 is 110 A short, 1/0 is 125 A.
        r = run(dict(KIND, hp=75, nameplate_fla=92, low_speed_or_high_torque="no", terminals_marked_60c_only="yes"))
        self.wire(r, "1/0 Cu at 60C (125 A, needs 120 A)")
        # Their #1 on it, lugs and letter not said: 110 A at 60 C against 120 A, 130 A at 75 C. What was not said
        # decides it: MARGINAL leading with "Read the lugs", never a FAIL on the 60 C figure alone (round four).
        r = run(dict(KIND, hp=75, nameplate_fla=92, low_speed_or_high_torque="no", conductor_size="1"))
        self.assertNotIn("FAILED", r.answer)
        self.assertIn("#1 Cu carries 110 A at 60C", r.answer["MARGINAL"])
        self.assertIn("Read the lugs", r.answer["MARGINAL"])
        # Said not marked and design A: nothing unsaid can clear it, so FAIL.
        r = run(dict(KIND, hp=75, nameplate_fla=92, low_speed_or_high_torque="no", conductor_size="1",
                     terminals_marked_75c="no", design_letter="A"))
        self.assertIn("#1 Cu carries 110 A at 60C", r.answer["FAILED"])
        r = run(dict(KIND, hp=75, nameplate_fla=92, low_speed_or_high_torque="no", conductor_size="1",
                     terminals_marked_75c="yes", design_letter="B"))
        self.assertNotIn("FAILED", r.answer)

    def test_case_18_parallel_under_1_0_fails(self):
        # 2 sets of #1 at 75 C carry 260 A, enough, but parallel is 1/0 and larger.
        r = run(dict(CASE1, conductor_size="1", conductor_sets=2))
        self.assertEqual(r.checks[0].state, "fail")
        self.assertIn("1/0 and larger", r.checks[0].detail)
        self.assertIn(BASIS, r.checks[0].detail)
        # #8 alone, sets not given: taken as 1, said as a step, and 50 A is at least 42.5 A.
        r = run(dict(CASE1, conductor_size="#8"))
        self.assertEqual(r.checks[0].state, "pass")
        self.assertIn(BASIS, r.checks[0].detail)
        self.assertEqual(step(r, "Parallel sets of your wire").substitution, "taken as 1")
        # #10 is 35 A, short of 42.5 A.
        self.assertEqual(run(dict(CASE1, conductor_size="10")).checks[0].state, "fail")
        with self.assertRaises(ValueError):
            run(dict(CASE1, conductor_sets=2))

    def test_case_19_voltages_off_the_table_are_refused(self):
        with self.assertRaises(ValueError) as cm:
            run(dict(CASE1, volts=277))
        self.assertIn("line to line", str(cm.exception))
        with self.assertRaises(ValueError) as cm:
            run(dict(CASE1, volts=400))
        self.assertIn("440 to 480", str(cm.exception))

    def test_case_20_horsepower_has_to_be_a_row(self):
        with self.assertRaises(ValueError) as cm:
            run(dict(CASE1, hp=12))
        self.assertIn("7.5, 10, 15", str(cm.exception))
        # 7-1/2 hp: table 11 A. 1/2 hp: table 1.1 A.
        self.assertTrue(run(dict(KIND, hp="7-1/2", nameplate_fla=11)).answer["full-load current"]
                        .startswith("11 A from the table"))
        self.assertTrue(run(dict(KIND, hp="1/2", nameplate_fla=1.1)).answer["full-load current"]
                        .startswith("1.1 A from the table"))
        self.assertTrue(run(dict(CASE1, hp="25 hp")).answer["breaker"].startswith("90 A"))

    def test_case_21_taken_out_inputs_are_refused(self):
        for extra in ({"temp": 75}, {"nameplate_fla_confirmed": "yes"}, {"temp_rise_c": 40}, {"poles": 4},
                      {"hz": 60}, {"low_speed_high_torque_or_multispeed": "no"}):
            with self.assertRaises(ValueError) as cm:
                run(dict(CASE1, **extra))
            self.assertIn("never used", str(cm.exception))
            self.assertIn(list(extra)[0], str(cm.exception))

    def test_case_22_premium_with_letter_c_runs_on_the_squirrel_cage_row(self):
        # Squirrel cage row: instantaneous 34 x 8 = 272 A, and a step says 1100 is for design B. Wire #8 at 75 C.
        r = run(dict(CASE1, motor_type="premium efficiency", design_letter="C"))
        self.assertEqual(r.answer["instantaneous-trip breaker"], "set at or under 272 A")
        self.assertEqual(r.answer["motor type"], "squirrel cage")
        self.assertIn("design B", step(r, "Energy efficient or premium efficiency").formula)
        self.wire(r, "#8 Cu at 75C (50 A, needs 42.5 A)")
        # A letter in the type words that differs from the design letter: one was misread.
        with self.assertRaises(ValueError) as cm:
            run(dict(CASE1, motor_type="design B energy efficient", design_letter="C"))
        self.assertIn("misread", str(cm.exception))
        # With letter B it runs: instantaneous 34 x 11 = 374 A.
        self.assertEqual(run(dict(CASE1, motor_type="premium efficiency")).answer["instantaneous-trip breaker"],
                         "set at or under 374 A")

    def test_case_23_multispeed_is_refused(self):
        with self.assertRaises(ValueError) as cm:
            run(dict(CASE1, multispeed="yes"))
        self.assertIn("each winding", str(cm.exception).lower())
        run(dict(CASE1, multispeed="no"))
        with self.assertRaises(ValueError):
            run(dict(CASE1, multispeed=2))

    def test_case_24_non_time_delay_fuse_over_600_a_has_a_300_percent_ceiling(self):
        # Non-time-delay maximum 302 x 3 = 906, so 1000 A. A fuse over 600 A: ceiling 302 x 3 = 906 A.
        # 1200 is over it: FAIL. 1000 is the maximum: PASS.
        base = dict(KIND, hp=250, nameplate_fla=290, low_speed_or_high_torque="no", fuse_type="non time delay")
        r = run(dict(base, fuse_amps=1200))
        self.assertEqual(r.answer["non-time-delay fuse"], "1000 A maximum")
        self.assertEqual(r.checks[0].state, "fail")
        self.assertIn("906 A", r.checks[0].detail)
        self.assertEqual(run(dict(base, fuse_amps=1000)).checks[0].state, "pass")

    def test_case_25_breaker_under_the_current_fails(self):
        # The floor is the motor's own amps, the 32 A nameplate. 30 is under it: FAIL, it will not carry the motor.
        r = run(dict(CASE1, breaker_amps=30))
        self.assertEqual(r.checks[0].state, "fail")
        self.assertIn("Under the 32 A nameplate current. It will not carry the motor.", r.checks[0].detail)
        # 32 A is at the nameplate and under the 34 A table: PASS (it failed while the floor was the table).
        self.assertEqual(run(dict(CASE1, breaker_amps=32)).checks[0].state, "pass")
        # 35 A is not under 34 A: PASS. A 1 A breaker fails.
        self.assertEqual(run(dict(CASE1, breaker_amps=35)).checks[0].state, "pass")
        self.assertEqual(run(dict(CASE1, breaker_amps=1)).checks[0].state, "fail")

    def test_case_26_slash_in_the_amps_is_a_dual_voltage_plate(self):
        with self.assertRaises(ValueError) as cm:
            run(dict(CASE1, nameplate_fla="64/32"))
        msg = str(cm.exception)
        self.assertIn("dual-voltage", msg)
        self.assertIn("amps for 460 V", msg)
        # Every number but hp refuses a slash, and names the two-speed motor.
        for k, v in (("rpm", "1800/900"), ("breaker_amps", "30/20"), ("service_factor", "1.15/1.0"),
                     ("volts", "460/230"), ("fuse_amps", "8/4"), ("conductor_sets", "2/1")):
            extra = {k: v, "fuse_type": "dual element"} if k == "fuse_amps" else {k: v}
            if k == "conductor_sets":
                extra["conductor_size"] = "8"
            with self.assertRaises(ValueError) as cm:
                run(dict(CASE1, **extra))
            self.assertIn("two-speed", str(cm.exception), k)

    def test_case_27_design_letter_on_a_wound_rotor_is_refused(self):
        with self.assertRaises(ValueError) as cm:
            run(dict(KIND, hp=25, motor_type="wound rotor", nameplate_fla=32, design_letter="B"))
        self.assertIn("squirrel cage", str(cm.exception))

    def test_case_28_design_a_premium_runs_on_the_squirrel_cage_row(self):
        # Instantaneous 34 x 8 = 272 A, and a step says 1100 is for design B.
        for said, letter in (("design A premium efficiency", "A"), ("Design C energy efficient", "C"),
                             ("NEMA design D premium", "D")):
            r = run(dict(drop(CASE1, "design_letter"), motor_type=said))
            self.assertEqual(r.answer["instantaneous-trip breaker"], "set at or under 272 A")
            self.assertEqual(step(r, "Energy efficient or premium efficiency").result,
                             f"design {letter}: the squirrel cage row, 800 percent")
        # "NEMA D premium" names no design: D right after NEMA is not taken as a letter.
        r = run(dict(drop(CASE1, "design_letter"), motor_type="NEMA D premium"))
        self.assertEqual(step(r, "Energy efficient or premium efficiency").result,
                         "1100 percent is for a motor marked design B. Give the design letter.")
        # Design B in the type words: the 1100 row, 34 x 11 = 374 A.
        r = run(dict(drop(CASE1, "design_letter"), motor_type="design B energy efficient"))
        self.assertEqual(r.answer["instantaneous-trip breaker"], "set at or under 374 A")

    def test_case_29_a_100_a_breaker_makes_it_100_a_or_under(self):
        # Wire 65 x 1.25 = 81.25 A, 60 C, #3 (85 A). Breaker 65 x 1.5 = 97.5, so 100 A: PASS.
        r = run(dict(KIND, hp=50, motor_type="wound rotor", nameplate_fla=62, low_speed_or_high_torque="no",
                     breaker_amps=100))
        self.wire(r, "#3 Cu at 60C (85 A, needs 81.25 A)")
        self.assertEqual(r.answer["breaker"], "100 A maximum inverse-time breaker")
        self.assertEqual(r.checks[0].state, "pass")
        # Wire amps over 100 with the 100 A breaker they gave: 50 hp wound rotor, nameplate 84 (1.29 times).
        # 84 x 1.25 = 105 A, but the breaker is 100 A, so 60 C: #2 is 95 A short, #1 is 110 A.
        r = run(dict(KIND, hp=50, motor_type="wound rotor", nameplate_fla=84, low_speed_or_high_torque="no",
                     breaker_amps=100))
        self.wire(r, "#1 Cu at 60C (110 A, needs 105 A)")
        self.assertIn("100 A breaker you gave", step(r, "Terminal column for the motor wire").substitution)

    def test_case_30_lugs_no_under_100_a(self):
        # Table 77 A. Wire 77 x 1.25 = 96.25 A, 100 or under, 60 C: #2 is 95 A short, #1 is 110 A. No reminder.
        r = run(dict(KIND, hp=60, nameplate_fla=75, low_speed_or_high_torque="no", terminals_marked_75c="no"))
        self.wire(r, "#1 Cu at 60C (110 A, needs 96.25 A)")
        # The lugs were said; the design letter was not, and B, C, or D alone would allow 75 C (#3 at 100 A).
        warn = [w for w in r.warnings if "75 C would allow" in w]
        self.assertTrue(warn and "design letter of B, C, or D" in warn[0] and "lug marked" not in warn[0])
        self.wire(run(dict(KIND, hp=60, nameplate_fla=75, low_speed_or_high_torque="no", terminals_marked_75c="no",
                           design_letter="B")), "#3 Cu at 75C (100 A, needs 96.25 A)")

    def test_case_31_lugs_no_over_100_a_small_wire_is_60_c(self):
        # Wire 96 x 1.25 = 120 A, over 100. They said the lugs are not marked 75 C, so #1 is held to 60 C, 110 A,
        # short. 1/0 at 75 C, 150 A. The letter was not given, and B, C, or D alone would allow #1 at 75 C.
        r = run(dict(KIND, hp=75, nameplate_fla=92, low_speed_or_high_torque="no", terminals_marked_75c="no"))
        self.wire(r, "1/0 Cu at 75C (150 A, needs 120 A)")
        self.assertTrue(any("75 C would allow #1 Cu" in w and "design letter" in w for w in r.warnings))
        # Design A, lugs not marked: nothing can clear it, so no warning.
        r = run(dict(KIND, hp=75, nameplate_fla=92, low_speed_or_high_torque="no", terminals_marked_75c="no",
                     design_letter="A"))
        self.wire(r, "1/0 Cu at 75C (150 A, needs 120 A)")
        self.assertFalse(any("75 C would allow" in w for w in r.warnings))

    def test_case_32_60_75_reads_as_marked_75(self):
        self.wire(run(dict(CASE1, terminals_marked_75c="60/75")), "#8 Cu at 75C (50 A, needs 42.5 A)")

    def test_case_33_overload_rounds_down(self):
        # 11 x 1.25 = 13.75, printed as 13.7 A at most.
        r = run(dict(CASE1, hp="7-1/2", nameplate_fla=11))
        self.overload(r, "must trip at or under 13.7 A (125% of 11 A nameplate)")

    def test_case_34_premium_under_the_table_kind_not_said(self):
        # 480 V reads 460. From 29.5: 73.75, so 80 A. From 34: 85, so 90 A. 90 is MARGINAL with the question.
        r = run(saved("fD_premium_25hp_90A_breaker_not_said.json"))
        self.assertEqual(r.answer["breaker"], "80 A maximum inverse-time breaker")
        self.assertEqual(r.checks[0].state, "marginal")
        self.assertTrue(r.checks[0].detail.startswith("MARGINAL. Say whether the motor is under 1,200 rpm or high "
                                                      "torque. If it is neither, the table current sets the maximum "
                                                      "at 90 A and the ceiling at 136 A, and this 90 A inverse-time "
                                                      "breaker is within the maximum. If it is one of those, the "
                                                      "nameplate current sets the maximum at 80 A and the ceiling at "
                                                      "118 A, and this 90 A inverse-time breaker is MARGINAL"))
        self.assertTrue(r.answer["MARGINAL"].endswith("Say whether the motor is under 1,200 rpm or high torque."))
        self.assertTrue(any("they come from the 34 A table" in w for w in r.warnings))
        # Answering no clears it: PASS.
        self.assertEqual(run(dict(saved("fD_premium_25hp_90A_breaker_not_said.json"),
                                  low_speed_or_high_torque="no")).checks[0].state, "pass")

    def test_case_35_dual_element_fuse_over_600_a_takes_the_601_to_6000_a_ceiling(self):
        # Maximum 302 x 1.75 = 528.5, so 600 A. 2017 430.52(C)(1) Exception No. 2(d): a fuse in the 601 to 6000 A
        # class may go to 300 percent, dual-element included. Ceiling 302 x 3 = 906 A. 601, 700 and 800 are over the
        # maximum and within the ceiling: MARGINAL. 1000 is over 906: FAIL. Before: 225 percent, 679.5 A.
        for name in ("fA1_de_fuse_700_on_250hp.json", "fA2_de_fuse_800_on_250hp.json",
                     "fA3_de_fuse_600_on_250hp.json"):
            r = run(saved(name))
            self.assertEqual(r.answer["fuse"], "600 A maximum dual-element fuse")
            self.assertEqual(r.checks[0].state, "marginal", name)
            self.assertIn("906 A starting ceiling (300% of 302 A)", r.checks[0].detail)
        r = run(dict(saved("fA1_de_fuse_700_on_250hp.json"), fuse_amps=1000))
        self.assertEqual(r.checks[0].state, "fail")
        self.assertTrue(r.checks[0].detail.startswith("Over the 600 A maximum, and over the 906 A ceiling"))
        # 600 A and under keeps 225 percent: a 450 A dual-element fuse on 125 hp (156 A): maximum 156 x 1.75 = 273,
        # so 300 A; ceiling 156 x 2.25 = 351 A; 450 is over it: FAIL.
        r = run(dict(KIND, hp=125, nameplate_fla=150, low_speed_or_high_torque="no", fuse_type="dual element",
                     fuse_amps=450))
        self.assertEqual(r.checks[0].state, "fail")
        self.assertIn("351 A ceiling", r.checks[0].detail)

    def test_case_36_premium_with_no_letter_asks_for_it(self):
        # Squirrel cage row: 34 x 8 = 272 A. Wire at 60 C, #6: no design letter.
        r = run(dict(drop(CASE1, "design_letter"), motor_type="premium efficiency"))
        self.assertEqual(r.answer["instantaneous-trip breaker"], "set at or under 272 A")
        self.assertEqual(step(r, "Energy efficient or premium efficiency").result,
                         "1100 percent is for a motor marked design B. Give the design letter.")
        # Lugs marked 75 C: listed and identified equipment allows 75 C whatever the letter. #8 at 75 C.
        self.wire(r, "#8 Cu at 75C (50 A, needs 42.5 A)")
        # "Energy efficient" alone runs the same way.
        r = run(dict(drop(CASE1, "design_letter"), motor_type="energy efficient"))
        self.assertEqual(r.answer["instantaneous-trip breaker"], "set at or under 272 A")
        # The reader's saved inputs: premium with design C, and NEMA premium design A in the words.
        for name in ("fE1_premium_design_C.json", "fE2_nema_premium_design_A_type.json"):
            self.assertEqual(run(saved(name)).answer["instantaneous-trip breaker"], "set at or under 272 A", name)

    def test_case_37_wound_rotor_under_100_a_takes_its_lugs(self):
        # Table 52. Wire 52 x 1.25 = 65 A. Breaker 52 x 1.5 = 78, so 80 A. The saved input says the lugs are marked
        # 75 C: listed and identified equipment allows 75 C for any motor, wound rotor too. #6 at 75 C, 65 A.
        # Before (both permissions required): #4 at 60 C.
        i = saved("fC1_wound_rotor_lugs_75_warning.json")
        r = run(i)
        self.wire(r, "#6 Cu at 75C (65 A, needs 65 A)")
        self.assertEqual(r.answer["breaker"], "80 A maximum inverse-time breaker")
        self.assertFalse(any("design letter" in w for w in r.warnings))
        # Lugs not said: a wound rotor has no design letter, so only the lugs can clear it. 60 C, #4, and a step.
        r = run(drop(i, "terminals_marked_75c"))
        self.wire(r, "#4 Cu at 60C (70 A, needs 65 A)")
        self.assertEqual(step(r, "Wound rotor wire column").result,
                         "A wound rotor motor at 100 A or under, or on #1 and smaller wire, is sized at 60 C unless every "
                         "lug is marked 75 C.")
        self.assertFalse(any("design letter" in w for w in r.warnings))
        with self.assertRaises(ValueError):
            run(saved("fC2_wound_rotor_then_letter.json"))

    def test_case_38_slow_motor_in_the_window_asks_the_rpm(self):
        # Table 7.6 A. 10.2 / 7.6 = 1.34: refused, keeps both numbers and the slip, asks the rpm.
        with self.assertRaises(ValueError) as cm:
            run(saved("fG_slow_motor_not_said_1.34x.json"))
        msg = str(cm.exception)
        for bit in ("10.2", "7.6", "1.34", "230/460", "If this is a slow motor, give the rpm off the nameplate."):
            self.assertIn(bit, msg)
        # With the rpm it runs.
        run(dict(saved("fG_slow_motor_not_said_1.34x.json"), rpm=1150))

    def test_case_39_over_the_ceiling_names_the_maximum_first(self):
        # Maximum 1.1 x 2.5 = 2.75, so 15 A. Ceiling 1.1 x 4 = 4.4 A. 20 A: FAIL.
        r = run(dict(saved("fF_half_hp_20A_breaker.json"), nec_edition=2017))
        self.assertEqual(r.checks[0].state, "fail")
        self.assertTrue(r.checks[0].detail.startswith("Over the 15 A maximum, and over the 4.4 A ceiling for a device "
                                                      "larger than the maximum"))
        # NEC 2023: 2.75 A goes up to the 10 A breaker Table 240.6(A) now prints (hand2023 case 3); still FAIL.
        r23 = run(saved("fF_half_hp_20A_breaker.json"))
        self.assertEqual(r23.checks[0].state, "fail")
        self.assertTrue(r23.checks[0].detail.startswith("Over the 10 A maximum, and over the 4.4 A ceiling for a "
                                                        "device larger than the maximum"))
        # #14 at 60 C and at 75 C: nothing printed about 75 C.
        self.assertFalse(any("75 C would allow" in w for w in r.warnings))

    def test_case_40_two_speed_words_are_refused(self):
        for name in ("fB_two_speed_in_motor_type.json", "fB2_two_speed_said_ordinary_90A.json"):
            with self.assertRaises(ValueError) as cm:
                run(saved(name))
            self.assertIn("The motor type names a speed.", str(cm.exception))
        for words in ("2 speed squirrel cage", "two-speed", "2-speed induction", "dual speed", "multispeed",
                      "multi-speed induction", "multi speed", "pole changing", "consequent pole squirrel cage"):
            with self.assertRaises(ValueError):
                run(dict(CASE1, motor_type=words))
        for hp in ("10/5", "4/2", "2/2"):
            with self.assertRaises(ValueError) as cm:
                run(dict(CASE1, hp=hp))
            self.assertIn("two-speed nameplate", str(cm.exception))
        for hp, plate in (("1/2", 1.1), ("3/4", 1.6), ("7-1/2", 11), ("1-1/2", 3)):
            run(dict(KIND, hp=hp, nameplate_fla=plate))

    def test_closing_n1_any_speed_in_the_type_is_refused(self):
        with self.assertRaises(ValueError) as cm:
            run(saved("n_three_speed_said_ordinary_90A.json"))
        self.assertIn("If this is a single-speed motor, leave the speed out of the type and give the rpm.",
                      str(cm.exception))
        for words in ("3-speed", "two speeds", "2 spd", "2spd", "twospeed", "high/low speed",
                      "squirrel cage, 1800/900 rpm"):
            with self.assertRaises(ValueError) as cm:
                run(dict(CASE1, motor_type=words))
            self.assertIn("The motor type names a speed.", str(cm.exception), words)

    def test_closing_n2_efficiency_alone_is_squirrel_cage(self):
        # Design B, but "standard efficiency": the squirrel cage row, 34 x 8 = 272 A.
        self.assertEqual(run(saved("n_standard_efficiency_design_B.json")).answer["instantaneous-trip breaker"],
                         "set at or under 272 A")
        for words in ("high efficiency", "efficiency 93", "standard efficiency"):
            r = run(dict(CASE1, motor_type=words))
            self.assertEqual(r.answer["motor type"], "squirrel cage", words)
            self.assertEqual(r.answer["instantaneous-trip breaker"], "set at or under 272 A", words)
        # "energy efficient", with or without a hyphen, and "premium", with design B: 34 x 11 = 374 A.
        for words in ("energy efficient", "energy-efficient", "premium"):
            self.assertEqual(run(dict(CASE1, motor_type=words)).answer["instantaneous-trip breaker"],
                             "set at or under 374 A", words)

    def test_closing_n3_rpm_line_only_from_1_3_to_1_5(self):
        # 25 hp at 230 V: table 68 A. 32 / 68 = 0.47, under 0.5: refused, and no rpm line. Since the outside review,
        # the physical check refuses it first: 1.732 x 230 x 32 = 12,748 W in against 18,650 W out.
        with self.assertRaises(ValueError) as cm:
            run(saved("n_low_ratio_asks_rpm.json"))
        self.assertIn("cannot put out more than it takes in", str(cm.exception))
        self.assertNotIn("rpm", str(cm.exception))

    def test_closing_n4_c_face_is_a_mounting(self):
        # "NEMA C face" with design letter B runs as design B: no misread refusal.
        r = run(saved("n_nema_c_face_design_B.json"))
        self.assertEqual(r.answer["motor type"], "squirrel cage")
        self.assertEqual(r.answer["breaker"], "90 A maximum inverse-time breaker")
        run(dict(CASE1, motor_type="squirrel cage C-face"))
        # "design-B" in the words counts as a letter: it disagrees with design letter C.
        with self.assertRaises(ValueError):
            run(dict(CASE1, motor_type="premium design-B", design_letter="C"))

    def test_closing_n5_rpm_given_asks_only_high_torque(self):
        for name, plate_way in (("n_rpm1750_plate_under_90A.json", "If it is not, the table current"),
                                ("n_rpm1750_plate_over_45A.json", "If it is, the nameplate current")):
            r = run(saved(name))
            self.assertEqual(r.checks[0].state, "marginal", name)
            d = r.checks[0].detail
            self.assertTrue(d.startswith("MARGINAL. Say whether the motor is high torque. If it is not,"), d)
            self.assertIn(plate_way, d)
            for word in ("one of those", "neither", "1,200"):
                self.assertNotIn(word, d)

    def test_closing_n6_judged_both_ways_when_not_said(self):
        # 25 hp, nameplate 29.5, table 34, 125 A breaker. Table: maximum 90, ceiling 136: MARGINAL.
        # Nameplate: maximum 80, ceiling 29.5 x 4 = 118: FAIL. They differ: MARGINAL with the question.
        r = run(saved("n_not_said_125A_ceiling_band.json"))
        self.assertEqual(r.checks[0].state, "marginal")
        d = r.checks[0].detail
        self.assertIn("If it is neither, the table current sets the maximum at 90 A and the ceiling at 136 A, and "
                      "this 125 A inverse-time breaker is MARGINAL", d)
        self.assertIn("If it is one of those, the nameplate current sets the maximum at 80 A and the ceiling at "
                      "118 A, and this 125 A inverse-time breaker is FAIL", d)
        # Said no: the table alone, MARGINAL, will not start.
        r = run(saved("n_said_no_125A_ceiling_band.json"))
        self.assertIn("will not start", r.checks[0].detail)
        # 150 A fails both ways (over 136 and over 118): still FAIL.
        self.assertEqual(run(dict(saved("n_not_said_125A_ceiling_band.json"), breaker_amps=150)).checks[0].state,
                         "fail")
        # 15 hp, nameplate 18.5, table 21, dual-element 40 A: within the table's 40 A maximum, MARGINAL from 18.5.
        r = run(saved("n_de_fuse_40_not_said.json"))
        self.assertEqual(r.checks[0].state, "marginal")
        self.assertIn("is within the maximum", r.checks[0].detail)

    def test_closing2_p1_warning_with_rpm_names_high_torque(self):
        for name, words in (("n_rpm1750_plate_over_45A.json", "If it is high torque, say so and they come from the "
                                                              "18 A nameplate."),
                            ("n_rpm1750_plate_under_90A.json", "If it is not high torque, say so and they come from "
                                                               "the 34 A table.")):
            w = [w for w in run(saved(name)).warnings if w.startswith("You did not say")]
            self.assertEqual(len(w), 1, name)
            self.assertIn(words, w[0])
            self.assertNotIn("one of those", w[0])
            self.assertNotIn("neither", w[0])

    def test_closing2_p2_single_speed_words_and_other_slashes(self):
        # Single-speed words say what it covers: they run.
        r = run(saved("p_single_speed_type.json"))
        self.assertEqual(r.answer["motor type"], "squirrel cage")
        for words in ("single-speed squirrel cage", "one speed induction", "1 speed squirrel cage",
                      "constant speed squirrel cage"):
            run(dict(CASE1, motor_type=words))
        # A voltage pair or a horsepower in the type: its own message.
        with self.assertRaises(ValueError) as cm:
            run(saved("p_voltage_pair_in_type.json"))
        self.assertIn("Leave voltages and horsepower out of the motor type; give them in their own inputs.",
                      str(cm.exception))
        for words in ("3/4 hp squirrel cage", "208-230/460"):
            with self.assertRaises(ValueError) as cm:
                run(dict(CASE1, motor_type=words))
            self.assertIn("Leave voltages and horsepower out", str(cm.exception), words)
        # An rpm pair is still a speed.
        for words in ("squirrel cage, 1800/900 rpm", "squirrel cage 1800/900"):
            with self.assertRaises(ValueError) as cm:
                run(dict(CASE1, motor_type=words))
            self.assertIn("The motor type names a speed.", str(cm.exception), words)

    def test_closing2_p3_the_floor_is_the_nameplate(self):
        # Nameplate 29.5 A, table 34 A, kind not said. A 30 A dual-element fuse is at or over 29.5: PASS on the
        # 29.5 x 1.75 = 51.6, so 60 A maximum. Before, it was judged under the 34 A table.
        r = run(saved("p_backup_fuse_30A_sf10_not_said.json"))
        self.assertEqual(r.checks[0].state, "pass")
        self.assertIn("From the 29.5 A nameplate current", r.checks[0].detail)
        # A 30 A breaker, kind not said: judged on the maximum alone, PASS (the known effect is gone).
        self.assertEqual(run(saved("p_known_effect_30A_under_table.json")).checks[0].state, "pass")
        # 29 A is under the nameplate: FAIL both ways.
        r = run(dict(saved("p_known_effect_30A_under_table.json"), breaker_amps=29))
        self.assertEqual(r.checks[0].state, "fail")
        self.assertIn("Under the 29.5 A nameplate current", r.checks[0].detail)
        # A slow motor, nameplate 48 over the 34 A table: 40 A is under 48, FAIL.
        self.assertEqual(run(dict(KIND, hp=25, nameplate_fla=48, low_speed_or_high_torque="yes",
                                  breaker_amps=40)).checks[0].state, "fail")
        # The reader's six ordinary jobs still run with the same verdicts: one wire FAIL on the 7.5 hp at 208 V.
        states = {}
        for name in ("q1_15hp_480_premiumB_40A_10cu.json", "q2_7.5hp_208_DE30_10cu.json",
                     "q3_20hp_460_said_no_NTD60_8cu.json", "q4_5hp_230_rpm1745_30A_12cu.json",
                     "q5_40hp_480_premiumB_125A_6cu.json", "q6_100hp_480_premium_noletter_300A_2-0.json"):
            states[name] = [c.state for c in run(saved(name)).checks]
        # q2, kind not said: #10 at 60 C carries 30 A; 24.2 x 1.25 = 30.25 A from the table, 22 x 1.25 = 27.5 A
        # from the nameplate. It fails one way only: MARGINAL since the confirming read of the outside review.
        self.assertEqual(states["q2_7.5hp_208_DE30_10cu.json"], ["pass", "marginal"])
        for name, st in states.items():
            if name != "q2_7.5hp_208_DE30_10cu.json":
                self.assertEqual(st, ["pass", "pass"], name)

    # ---- Outside review by GPT-6 Astra, 2026-11-20. Base: Astra's case 1 input.
    ASTRA = dict(CASE1, conductor_size="8", breaker_amps=90)

    def test_astra_1_slip_ring_is_wound_rotor(self):
        # Wound rotor row: 34 x 1.5 = 51, next standard 60 A. 90 A is over 60 and under 34 x 4 = 136: MARGINAL.
        for words in ("slip ring induction", "slip-ring", "slipring motor", "woundrotor induction", "wound-rotor"):
            r = run(dict(drop(self.ASTRA, "design_letter"), motor_type=words, conductor_size="6"))
            self.assertEqual(r.answer["motor type"], "wound rotor", words)
            self.assertEqual(r.answer["breaker"], "60 A maximum inverse-time breaker")
            self.assertEqual(r.checks[0].state, "marginal", words)

    def test_astra_2_drive_and_multispeed_winding_words_are_refused(self):
        for words in ("squirrel cage fed by VFD", "VSD", "ASD squirrel cage", "inverter duty induction",
                      "variable frequency", "variable speed", "adjustable speed squirrel cage"):
            with self.assertRaises(ValueError) as cm:
                run(dict(self.ASTRA, motor_type=words))
            self.assertIn("430.122(A)", str(cm.exception), words)
        for words in ("Dahlander squirrel cage", "PAM induction", "two winding", "2-winding squirrel cage",
                      "pole changing", "consequent pole"):
            with self.assertRaises(ValueError) as cm:
                run(dict(self.ASTRA, motor_type=words))
            self.assertIn("multispeed motor is not in this calculator", str(cm.exception), words)
        for words in ("single speed squirrel cage", "one speed induction", "constant speed squirrel cage"):
            run(dict(self.ASTRA, motor_type=words))

    def test_astra_3_more_out_than_in_is_refused(self):
        # 25 hp x 746 = 18,650 W out. 1.732 x 460 x 17 = 13,544 W in. Refused.
        with self.assertRaises(ValueError) as cm:
            run(dict(self.ASTRA, nameplate_fla=17, breaker_amps=20))
        msg = str(cm.exception)
        for bit in ("18,650 W", "13,544 W", "volts and amps pair", "dual-voltage plate has two"):
            self.assertIn(bit, msg)
        # 23.5 A: 1.732 x 460 x 23.5 = 18,723 W in, more than 18,650 out: runs.
        run(dict(self.ASTRA, nameplate_fla=23.5, breaker_amps=None, conductor_size=None))

    def test_astra_4_wire_at_the_code_minimum_is_marginal(self):
        # 10 hp, said ordinary: table 14 A, code 14 x 1.25 = 17.5 A. #14 Cu at 75 C carries 20 A: meets it.
        # Nameplate 17 A x 1.25 = 21.25 A: #12 is the better job. MARGINAL, not FAIL.
        r = run(dict(self.ASTRA, hp=10, nameplate_fla=17, conductor_size="14", breaker_amps=35))
        c = r.checks[1]
        self.assertEqual(c.state, "marginal")
        self.assertIn("17.5 A, 125% of the 14 A table current", c.detail)
        self.assertIn("#12 Cu is the better job", c.detail)
        # Disconnect: code 14 x 1.15 = 16.1 A; the better job 17 x 1.15 = 19.55, shown 19.6 A.
        self.assertTrue(r.answer["disconnect"].startswith("at least 16.1 A by the code"))
        self.assertIn("19.6 A is the better job", r.answer["disconnect"])
        # #14 under the code minimum still fails: 12 hp is not a row, so 15 hp, table 21, code 26.25 A > 20 A.
        self.assertEqual(run(dict(self.ASTRA, hp=15, nameplate_fla=22, conductor_size="14", breaker_amps=None))
                         .checks[0].state, "fail")
        # Kind not said: see test_astra_confirm_1.

    def test_astra_5_letter_in_the_words_sets_the_column(self):
        # "NEMA design B", lugs 75: 75 C, #8 carries 50 A against 34 x 1.25 = 42.5 A. PASS.
        r = run(dict(drop(self.ASTRA, "design_letter"), motor_type="NEMA design B squirrel cage"))
        self.wire(r, "#8 Cu at 75C (50 A, needs 42.5 A)")
        self.assertEqual(r.checks[1].state, "pass")

    def test_astra_6_class_cc_fuse(self):
        # 5 hp, table 7.6 A. Class CC in the non-time-delay column: 7.6 x 3 = 22.8, next 25 A. PASS.
        base = dict(drop(self.ASTRA, "breaker_amps"), hp=5, nameplate_fla=7.2, conductor_size="14", fuse_amps=25)
        for words in ("time delay Class CC", "cc time delay", "class CC"):
            r = run(dict(base, fuse_type=words))
            self.assertEqual(r.checks[0].state, "pass", words)
        # "time delay" with no class, over the dual-element ceiling 7.6 x 2.25 = 17.1 and within the Class CC
        # ceiling 7.6 x 4 = 30.4: MARGINAL, read the class.
        r = run(dict(base, fuse_type="time delay"))
        self.assertEqual(r.checks[0].state, "marginal")
        self.assertIn("If this is a Class CC fuse it is within its ceiling", r.checks[0].detail)
        # "dual element" names a kind Class CC is not: still FAIL.
        self.assertEqual(run(dict(base, fuse_type="dual element")).checks[0].state, "fail")

    def test_astra_confirm_1_wire_kind_not_said_is_judged_both_ways(self):
        # 10 hp, kind not said. Table 14 x 1.25 = 17.5 A, nameplate 17 x 1.25 = 21.25 A. #14 Cu 75 C carries 20 A:
        # it carries one and not the other. MARGINAL with the question.
        base = drop(dict(self.ASTRA, hp=10, nameplate_fla=17, conductor_size="14", breaker_amps=35),
                    "low_speed_or_high_torque")
        c = run(base).checks[1]
        self.assertEqual(c.state, "marginal")
        self.assertTrue(c.detail.startswith("MARGINAL. Say whether the motor is under 1,200 rpm or high torque."))
        self.assertIn("17.5 A, and #14 Cu carries it", c.detail)
        self.assertIn("21.25 A, and #14 Cu is too small", c.detail)
        # Fails both ways: 15 hp, table 21, nameplate 22: 26.25 and 27.5 A against 20 A. FAIL.
        self.assertEqual(run(dict(base, hp=15, nameplate_fla=22, breaker_amps=None)).checks[0].state, "fail")
        # With the rpm 1,750 given, only the high-torque question is left.
        c = run(dict(base, rpm=1750)).checks[1]
        self.assertTrue(c.detail.startswith("MARGINAL. Say whether the motor is high torque. If it is not,"))

    def test_astra_confirm_2_only_electronic_drives_are_refused(self):
        for words in ("squirrel cage belt drive", "squirrel cage direct drive", "chain drive induction",
                      "gear drive squirrel cage", "squirrel cage, drive end bearing"):
            r = run(dict(self.ASTRA, motor_type=words))
            self.assertFalse(any("says drive" in w for w in r.warnings), words)
        for words in ("AFD squirrel cage", "adjustable frequency", "squirrel cage on a drive", "drive fed induction",
                      "fed by a drive", "fed from a drive", "frequency drive"):
            with self.assertRaises(ValueError) as cm:
                run(dict(self.ASTRA, motor_type=words))
            self.assertIn("430.122(A)", str(cm.exception), words)
        # A bare "drive" is refused since the last read: see test_astra_last_1.

    def test_astra_confirm_3_class_cc_over_30_a_is_refused(self):
        with self.assertRaises(ValueError) as cm:
            run(dict(drop(self.ASTRA, "breaker_amps"), fuse_type="class CC", fuse_amps=60))
        self.assertIn("read the class and the amps off the fuse again", str(cm.exception))
        # The 30 A Class CC limit is under the 32 A nameplate: FAIL, a real fuse.
        self.assertEqual(run(dict(drop(self.ASTRA, "breaker_amps"), fuse_type="class CC", fuse_amps=30))
                         .checks[0].state, "fail")

    def test_astra_last_1_drive_refuses_unless_plainly_mechanical(self):
        for words in ("squirrel cage fed by an electronic drive", "squirrel cage AC drive", "squirrel cage drive",
                      "squirrel cage drives"):
            with self.assertRaises(ValueError) as cm:
                run(dict(self.ASTRA, motor_type=words))
            self.assertIn("430.122(A)", str(cm.exception), words)
        for words in ("squirrel cage v-belt drive", "belt drive", "direct drive squirrel cage", "chain drive",
                      "gear drive induction", "squirrel cage, drive end", "drive side", "drive shaft", "drive belt",
                      "drive pulley", "drive sheave", "squirrel cage soft-start"):
            r = run(dict(self.ASTRA, motor_type=words if "squirrel" in words or "induction" in words
                         else f"squirrel cage {words}"))
            self.assertEqual([c.state for c in r.checks], ["pass", "pass"], words)

    def test_astra_last_2_inverter_duty_across_the_line_runs(self):
        for words in ("inverter duty squirrel cage, across the line", "inverter rated induction, line start",
                      "inverter duty squirrel cage full voltage", "inverter duty squirrel cage on a starter"):
            self.assertEqual(run(dict(self.ASTRA, motor_type=words)).checks[0].state, "pass", words)
        with self.assertRaises(ValueError) as cm:
            run(dict(self.ASTRA, motor_type="inverter duty squirrel cage"))
        self.assertIn("is it fed from a drive, or started across the line?", str(cm.exception))
        # Inverter duty on a VFD is still a drive.
        with self.assertRaises(ValueError):
            run(dict(self.ASTRA, motor_type="inverter duty on a VFD, starter"))

    def test_astra_check_inverter_duty_started_words(self):
        # Every way of saying how it is started runs: the breaker is 90 A against 90 A, PASS.
        for words in ("direct on line", "direct-on-line", "DOL", "across-the-line", "ATL", "line started",
                      "full voltage", "FVNR", "FVR", "contactor", "starter"):
            r = run(dict(self.ASTRA, motor_type=f"inverter duty squirrel cage, {words}"))
            self.assertEqual(r.checks[0].state, "pass", words)

    def test_astra_7_shown_minimums_round_up(self):
        # 5 hp table 7.6 A: disconnect 7.6 x 1.15 = 8.74, shown 8.8 A, never 8.7.
        r = run(dict(KIND, hp=5, nameplate_fla=7.6, low_speed_or_high_torque="no"))
        self.assertEqual(r.answer["disconnect"], "at least 8.8 A, and horsepower rated")

    def test_second_read_ordinary_jobs(self):
        # Finding 1: the 25 hp premium job prints the overload as a trip limit, never a setting.
        r = run(saved("j03_25hp_480_premium_90A_brk.json"))
        self.assertTrue(r.answer["overload"].startswith("must trip at or under"))
        self.assertIn("Dialing a relay to this figure sets it too high.", r.answer["overload"])
        # Finding 9: where 75 C gives the same wire, nothing is printed about 75 C.
        for name in ("j05_3hp_208_20A_12cu.json", "j07_1hp_460_15A_14cu.json", "j10_7.5hp_230_DE35_lug6075.json"):
            self.assertFalse(any("75 C would allow" in w for w in run(saved(name)).warnings), name)
        # Design A in the type words: no warning asks for the letter. The lugs alone could still clear it, so the
        # warning names only the lug marking (table check round two: either permission is enough).
        r = run(saved("fE2_nema_premium_design_A_type.json"))
        warn = [w for w in r.warnings if "75 C would allow" in w]
        self.assertTrue(warn and "lug marked 75 C" in warn[0] and "design letter" not in warn[0])


class Readers(Base):
    def test_must_haves_ask(self):
        for k in ("hp", "volts", "phase", "motor_type", "nameplate_fla", "material"):
            with self.assertRaises(ValueError) as cm:
                run(drop(CASE1, k))
            self.assertIn(k, str(cm.exception))

    def test_single_phase_is_refused(self):
        for bad in (1, "single", "1 phase", 2):
            with self.assertRaises(ValueError):
                run(dict(CASE1, phase=bad))
        for ok in ("three-phase", "3ph", "3 phase", "three"):
            run(dict(CASE1, phase=ok))

    def test_voltage_ranges_read_their_column(self):
        # 10 hp: 200V 32.2, 208V 30.8, 230V 28, 460V 14, 575V 11.
        for v, col in ((200, "200V"), (208, "208V"), (220, "230V"), (236, "230V"), (240, "230V"), (440, "460V"),
                       (480, "460V"), (550, "575V"), (600, "575V")):
            plate = tables.lookup("motor_flc_3ph", "10", col)
            r = run(dict(KIND, hp=10, volts=v, nameplate_fla=plate))
            self.assertIn(f"({col} column)", r.answer["full-load current"])
        for bad in (204, 380, 415, 690):
            with self.assertRaises(ValueError):
                run(dict(KIND, hp=10, volts=bad, nameplate_fla=14))

    def test_motor_type_words(self):
        for said, row in (("induction", "squirrel cage"), ("standard", "squirrel cage"),
                          ("premium efficiency", "design B energy efficient"),
                          ("energy efficient", "design B energy efficient"),
                          ("design B energy efficient", "design B energy efficient")):
            self.assertEqual(run(dict(CASE1, motor_type=said)).answer["motor type"], row)
        for bad in ("pancake",):
            with self.assertRaises(ValueError):
                run(dict(CASE1, motor_type=bad))

    def test_service_factor_range(self):
        with self.assertRaises(ValueError) as cm:
            run(dict(CASE1, service_factor=115))
        self.assertIn("give 1.15", str(cm.exception).lower())
        for bad in (0.9, 1.6):
            with self.assertRaises(ValueError):
                run(dict(CASE1, service_factor=bad))

    def test_wire_column_takes_either_marking_or_letter(self):
        # 110.14(C)(1)(a)(3) and (4) are independent; either one is enough. 42.5 A.
        # Astra's input: design A, lugs marked 75 C, #8 Cu: 50 A at 75 C, enough. Before: FAIL, #6 demanded.
        r = run(dict(CASE1, design_letter="A", conductor_size="8"))
        self.wire(r, "#8 Cu at 75C (50 A, needs 42.5 A)")
        self.assertNotIn("FAILED", r.answer)
        # Marked 75 with no letter: 75 C, #8.
        self.wire(run(drop(CASE1, "design_letter")), "#8 Cu at 75C (50 A, needs 42.5 A)")
        # Design B with the lugs said not marked: 75 C on the letter alone, #8.
        self.wire(run(dict(CASE1, terminals_marked_75c="no")), "#8 Cu at 75C (50 A, needs 42.5 A)")
        # Neither: design A and lugs not marked: 60 C, #6, and nothing can clear it, so no warning.
        r = run(dict(CASE1, design_letter="A", terminals_marked_75c="no"))
        self.assertTrue(r.answer["branch wire"].startswith("#6 Cu at 60C"))
        self.assertFalse(any("75 C would allow" in w for w in r.warnings))
        for extra in ({"design_letter": "C"}, {"design_letter": "design D"}, {"terminals_marked_75c": 75}):
            self.assertTrue(run(dict(CASE1, **extra)).answer["branch wire"].startswith("#8 Cu at 75C"))
        with self.assertRaises(ValueError):
            run(dict(CASE1, terminals_marked_60c_only="yes"))
        with self.assertRaises(ValueError):
            run(dict(CASE1, design_letter="E"))

    def test_small_motor_fuse_counts_the_fuse_only_ratings(self):
        # 1/2 hp at 460 V: table 1.1 A. Fuse 1.1 x 1.75 = 1.925 A, next fuse up is 3 A.
        # Breaker 1.1 x 2.5 = 2.75 A, next breaker up is 15 A.
        r = run(dict(KIND, hp=0.5, nameplate_fla=1.1, nec_edition=2017))
        self.assertEqual(r.answer["fuse"], "3 A maximum dual-element fuse")
        self.assertEqual(r.answer["breaker"], "15 A maximum inverse-time breaker")
        # NEC 2023: the next breaker up from 2.75 A is 10 A (hand2023 case 3); the fuse is still 3 A.
        r23 = run(dict(KIND, hp=0.5, nameplate_fla=1.1))
        self.assertEqual(r23.answer["fuse"], "3 A maximum dual-element fuse")
        self.assertEqual(r23.answer["breaker"], "10 A maximum inverse-time breaker")
        self.assertIn("standard_fuse_only_ratings", r.tables_used)

    def test_200_hp_at_208_v_runs_parallel_sets(self):
        # 200 hp at 208 V: 528 A. Wire 528 x 1.25 = 660 A, over 100 so 75 C. One 600 kcmil is 420 A, so parallel.
        # 2 x 350 = 620 short, 2 x 400 kcmil = 670 A. Breaker 528 x 2.5 = 1,320, so 1600 A.
        r = run(dict(KIND, hp=200, volts=208, nameplate_fla=528, low_speed_or_high_torque="no"))
        self.wire(r, "2 sets of 400 kcmil Cu at 75C (670 A total, needs 660 A)")
        self.assertEqual(r.answer["breaker"], "1600 A maximum inverse-time breaker")
        self.assertTrue(any("own raceway" in w for w in r.warnings))

    def test_picture_and_tables(self):
        r = run(CASE1)
        self.assertTrue(r.figure_svg.startswith("<svg"))
        self.assertIn("Breaker 90 A max", r.figure_svg)
        for t in ("motor_flc_3ph", "motor_branch_percent", "motor_short_circuit_percent"):
            self.assertIn(t, r.tables_used)
            # Signed 2026-11-20 against the printed 2017 NEC and 2026-12-10 against the printed 2023 NEC.
            self.assertEqual(tables.status(t), "verified")
            self.assertEqual(tables.status(t, 2017), "verified")
        self.assertIn("Checked against the printed 2023 NEC on 2026-12-10: ", r.worksheet())
        self.assertIn("Checked against the printed 2017 NEC on 2026-11-20: ",
                      run(dict(CASE1, nec_edition=2017)).worksheet())
        unchecked = [ln for ln in r.worksheet().splitlines() if ln.startswith("TABLE VALUES NOT YET CHECKED")]
        self.assertFalse(any("motor_flc_3ph" in ln for ln in unchecked))
        self.assertNotIn("synchronous", tables.TABLES["motor_short_circuit_percent"]["values"])
        self.assertIn("MARGINAL", run(dict(CASE1, breaker_amps=125)).figure_svg)

    def test_every_worksheet_says_what_it_is_not_for(self):
        w = " ".join(run(CASE1).warnings)
        for bit in ("hermetic", "drive", "more than one motor", "control circuit", "multispeed",
                    "other than continuous duty", "wye-delta or part-winding"):
            self.assertIn(bit, w)

    def test_no_judgment_words(self):
        # A step says what a rule allows, never that the job is right, safe, legal, fine, or OK.
        for inputs in (CASE1, dict(KIND, hp=10, nameplate_fla=18, service_factor=1.15), dict(CASE1, breaker_amps=90),
                       dict(CASE1, conductor_size="8")):
            r = run(inputs)
            text = " ".join([s.formula + " " + s.substitution + " " + s.result for s in r.steps] + r.warnings
                            + [c.detail for c in r.checks] + list(r.answer.values()))
            for word in ("right", "safe", "legal", "fine", "OK"):
                self.assertIsNone(re.search(rf"\b{word}\b", text), word)


if __name__ == "__main__":
    unittest.main()
