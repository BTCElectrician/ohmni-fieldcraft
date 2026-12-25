"""The fault-current contract (contracts/fault-current.md): its 32 hand cases, its refusals, and the picture.

Every number here is the contract's, worked in an independent script that does not import the calculator.
Run: uv run pytest tests/calc_pack
"""
import copy
import html
import pathlib
import re
import unittest

import ohmni_calc
from ohmni_calc import calc_fault_current as fc

PACK = pathlib.Path(__file__).resolve().parents[2] / "src" / "ohmni_calc"  # Fieldcraft layout
LEAVE_OFF = "leave the utility figure off, and the calculator runs the transformer on an infinite bus, which is higher"


def ex(**kw):
    """The contract's example, with changes. A value of None takes the key out."""
    d = copy.deepcopy(fc.EXAMPLE)
    for k, v in kw.items():
        if v is None:
            d.pop(k, None)
        else:
            d[k] = v
    return d


def to(d, n):
    d = copy.deepcopy(d)
    d["segments"] = d["segments"][:n]
    return d


def run(d):
    # Historical numerical cases exercise the single-transformer wye model.
    # Unknown and unsupported sources go through the public entry below.
    if isinstance(d, dict) and d.get("phase") == 3 and "three_phase_source" not in d:
        d = dict(d, three_phase_source="single_grounded_wye")
    return ohmni_calc.run("fault-current", d)


def refused(test, d, *words):
    with test.assertRaises(ValueError) as cm:
        run(d)
    msg = str(cm.exception)
    for w in words:
        test.assertIn(w, msg)
    return msg


def step(r, starts):
    return next(s for s in r.steps if s.label.startswith(starts))


def check(r, starts):
    return next(c for c in r.checks if c.name.startswith(starts))


def fig(r, where, kind, which):
    """An answer figure: where (terminals, MDP), kind (three-phase bolted, line-to-ground), which (high, lower,
    or "lower, from the utility's letter")."""
    base, _, rest = which.partition(", ")
    want = f"fault current at {where}, {kind}, {base} figure" + (f", {rest}" if rest else "")
    for k, v in r.answer.items():
        if k.startswith(want):
            return v
    raise KeyError((where, kind, which, list(r.answer)))


def duty(r, where):
    return r.answer[f"duty checked at {where}"]


C7 = {"phase": 3, "transformer_kva": 75, "secondary_volts": 208, "percent_impedance": 4.5, "main_amps": 225,
      "motor_load_amps": 0, "utility_fault_amps": 14000, "utility_primary_volts": 480,
      "segments": [{"name": "LP-2", "length_ft": 25, "material": "copper", "size": "4/0", "conduit": "EMT",
                    "sets": 1, "interrupting_rating": 10000, "device_type": "molded case"}]}
C15 = {"phase": 1, "transformer_kva": 167, "secondary_volts": 240, "percent_impedance": 1.8, "main_amps": 600,
       "motor_load_amps": 0,
       "segments": [{"name": "Panel A", "length_ft": 50, "material": "aluminum", "size": "4/0", "conduit": "PVC",
                     "sets": 1, "interrupting_rating": 22000, "device_type": "molded case"}]}
C18 = {"phase": 3, "transformer_kva": 150, "secondary_volts": 480, "percent_impedance": 5.75, "main_amps": 200,
       "motor_load_amps": 0,
       "segments": [{"name": "MDP", "length_ft": 380, "material": "copper", "size": "600", "conduit": "steel",
                     "sets": 4, "interrupting_rating": 65000}]}
C19 = {"phase": 3, "transformer_kva": 167, "secondary_volts": 208, "percent_impedance": 2.0, "main_amps": 1600,
       "motor_load_amps": 0,
       "segments": [{"name": "MSB", "length_ft": 30, "material": "copper", "size": "350", "conduit": "PVC",
                     "sets": 2, "interrupting_rating": 42000}]}
C25 = {"phase": 3, "transformer_kva": 300, "secondary_volts": 240, "percent_impedance": 4.0, "main_amps": 800,
       "motor_load_amps": 0, "terminals_rating": 42000, "terminals_device_type": "molded case"}
C26 = {"phase": 1, "transformer_kva": 50, "secondary_volts": 240, "percent_impedance": 12, "main_amps": 200,
       "motor_load_amps": 0, "terminals_rating": 10000, "terminals_device_type": "molded case"}
C28 = {"phase": 3, "transformer_kva": 112.5, "secondary_volts": 208, "percent_impedance": 4.5, "main_amps": 400,
       "motor_load_amps": 0,
       "segments": [{"name": "DP", "length_ft": 20, "material": "copper", "size": "600", "conduit": "steel",
                     "sets": 1, "interrupting_rating": 10000, "device_type": "molded case"}]}


def letter_no_z(**kw):
    return ex(utility_secondary_fault_amps=28000, percent_impedance=None, **kw)


class HandCases(unittest.TestCase):
    def test_case_01_the_example(self):
        r = run(fc.EXAMPLE)
        # By hand. FLA = 1,500,000 / (480 x 1.732) = 1,804.2 A. Lower, infinite bus: 1,804.2 / 0.0575 = 31,378 A.
        #   High: Z x 0.90 = 5.175 percent, 1,804.2 / 0.05175 = 34,864 A, + 4 x 400 motors = 36,464 A.
        #   Line to ground on an infinite bus: 3 / |2 + 0.85| = 1 / 0.95 of the three-phase figure:
        #   34,864 / 0.95 = 36,699 A, + 1,600 = 38,299 A. X/R 9 (typical, 1,500 kVA), no device type, so the larger
        #   factor, the fused power breaker against test X/R 4.9: sqrt(1 + 2 e^(-2 pi / 9)) / sqrt(1 + 2 e^(-2 pi /
        #   4.9)) = 1.133. Duty 38,299 x 1.133 = 43,384 A, 67 percent of 65,000. Main 2,000 / 1,804.2 = 1.1 times.
        self.assertEqual(step(r, "Transformer full-load").result, "1,804.2 A")
        self.assertEqual(step(r, "Main against the transformer").result, "1.1 times")
        self.assertEqual(fig(r, "terminals", "three-phase bolted", "lower"), "31,378 A")
        self.assertEqual(fig(r, "terminals", "three-phase bolted", "high"), "36,464 A")
        self.assertEqual(fig(r, "terminals", "line-to-ground", "high"), "38,299 A")
        self.assertTrue(duty(r, "terminals").startswith("43,384 A"))
        self.assertIn("x 1.133", duty(r, "terminals"))
        self.assertEqual(check(r, "Terminals:").state, "pass")
        for where, lo, hi, lg, state, pct in (("MDP", "20,151 A", "23,274 A", "23,964 A", "pass", "37%"),
                                              ("PP-1", "16,559 A", "19,419 A", "19,871 A", "marginal", "90%"),
                                              ("LP-1", "11,180 A", "13,912 A", "14,101 A", "fail", "141%")):
            self.assertEqual(fig(r, where, "three-phase bolted", "lower"), lo)
            self.assertEqual(fig(r, where, "three-phase bolted", "high"), hi)
            self.assertEqual(fig(r, where, "line-to-ground", "high"), lg)
            self.assertEqual(check(r, where + ":").state, state)
            self.assertIn(pct, duty(r, where))
        self.assertEqual(r.answer["points checked against a rating"], "4 of 4")
        self.assertEqual(r.answer["fault that governs at MDP"], "line-to-ground")
        self.assertTrue(r.answer["result"].startswith("LP-1 is over the interrupting rating"))
        self.assertIn("one source", r.answer["result"])
        self.assertEqual(list(r.answer)[0], "result")

    def test_case_02_no_motor_input_shows_the_no_motor_duty_beside_it(self):
        r = run(to(ex(motor_load_amps=None), 1))
        self.assertIn("whole transformer", step(r, "Motor load (none given)").formula)
        self.assertEqual(step(r, "Motor contribution").result, "7,217 A")
        self.assertEqual(fig(r, "terminals", "line-to-ground", "high"), "43,916 A")
        self.assertTrue(duty(r, "terminals").startswith("49,746 A"))
        self.assertIn("77%", duty(r, "terminals"))
        self.assertEqual(fig(r, "MDP", "line-to-ground", "high"), "29,581 A")
        self.assertTrue(r.answer["duty with no motors at terminals"].startswith("41,571 A"))

    def test_case_03_zero_motors_is_his_to_say(self):
        r = run(to(ex(motor_load_amps=0), 1))
        self.assertEqual(fig(r, "terminals", "line-to-ground", "high"), "36,699 A")
        self.assertTrue(duty(r, "terminals").startswith("41,571 A"))
        self.assertEqual(fig(r, "MDP", "line-to-ground", "high"), "22,364 A")
        self.assertEqual(r.answer["motor load counted"], "none counted: no motors, by your numbers")
        self.assertNotIn("duty with no motors at terminals", r.answer)

    def test_case_04_utility_150_mva(self):
        r = run(to(ex(utility_fault_mva=150), 1))
        self.assertTrue(step(r, "Utility level against 50 times").result.startswith("100 times, at or over"))
        self.assertEqual(fig(r, "terminals", "three-phase bolted", "lower"), "26,732 A")
        self.assertEqual(fig(r, "terminals", "three-phase bolted", "high"), "30,822 A")
        self.assertEqual(fig(r, "terminals", "line-to-ground", "high"), "33,920 A")
        self.assertTrue(duty(r, "terminals").startswith("38,748 A"))
        self.assertIn("X/R 9.45", duty(r, "terminals"))
        self.assertIn("60%", duty(r, "terminals"))
        self.assertEqual(fig(r, "MDP", "line-to-ground", "high"), "22,277 A")
        self.assertNotIn("duty on an infinite bus at terminals", r.answer)

    def test_case_05_utility_amps_at_the_primary(self):
        r = run(ex(utility_fault_amps=6945, utility_primary_volts=12470, segments=[]))
        # 1.732 x 12.47 x 6,945 = 150,003 kVA: the same figures as case 4, within an amp (lower 26,733 A).
        self.assertEqual(step(r, "Utility fault at the primary, in kVA").result, "150,003 kVA")
        self.assertIn(fig(r, "terminals", "three-phase bolted", "lower"), ("26,732 A", "26,733 A"))
        self.assertEqual(fig(r, "terminals", "three-phase bolted", "high"), "30,822 A")
        self.assertEqual(fig(r, "terminals", "line-to-ground", "high"), "33,920 A")
        self.assertTrue(duty(r, "terminals").startswith("38,748 A"))

    def test_case_06_a_primary_that_could_be_line_to_neutral(self):
        r = run(ex(utility_fault_amps=4000, utility_primary_volts=7200, segments=[]))
        s = step(r, "Primary voltage that could be line to neutral")
        self.assertIn("49,883", s.substitution)
        self.assertEqual(s.result, "86,400 kVA for the high figure")
        self.assertEqual(fig(r, "terminals", "three-phase bolted", "lower"), "20,608 A")
        self.assertEqual(fig(r, "terminals", "three-phase bolted", "high"), "27,711 A")
        self.assertEqual(fig(r, "terminals", "line-to-ground", "high"), "31,310 A")
        self.assertTrue(duty(r, "terminals").startswith("35,948 A"))
        r = run(ex(utility_fault_amps=2500, utility_primary_volts=6930, segments=[]))
        self.assertEqual(step(r, "Utility fault at the primary, in kVA").result, "30,008 kVA")
        self.assertEqual(step(r, "Primary voltage that could be line to neutral").result, "51,975 kVA for the high figure")
        # Within 1 percent: 7,250 is read as 7,200 would be; 7,400 is not.
        r = run(ex(utility_fault_amps=4000, utility_primary_volts=7250, segments=[]))
        self.assertTrue(any(s.label.startswith("Primary voltage that could be") for s in r.steps))
        r = run(ex(utility_fault_amps=4000, utility_primary_volts=7400, segments=[]))
        self.assertFalse(any(s.label.startswith("Primary voltage that could be") for s in r.steps))

    def test_case_07_a_low_voltage_primary(self):
        r = run(C7)
        self.assertEqual(step(r, "Utility fault at the primary, in kVA").result, "11,639 kVA")
        floor = step(r, "Primary fault amps against the floor")
        self.assertIn("10 x 90.2 = 902 A", floor.substitution)
        self.assertIn("input floor", floor.formula)
        self.assertTrue(step(r, "Utility level against 50 times").result.startswith("155 times"))
        self.assertEqual(fig(r, "terminals", "three-phase bolted", "lower"), "4,061 A")
        self.assertEqual(fig(r, "terminals", "three-phase bolted", "high"), "4,452 A")
        self.assertEqual(fig(r, "LP-2", "line-to-ground", "high"), "4,580 A")
        self.assertTrue(duty(r, "LP-2").startswith("5,281 A"))
        self.assertIn("X/R 2.92", duty(r, "LP-2"))
        self.assertIn("53%", duty(r, "LP-2"))
        self.assertEqual(check(r, "LP-2:").state, "pass")
        r = run({k: v for k, v in C7.items() if not k.startswith("utility")})
        self.assertEqual(fig(r, "LP-2", "line-to-ground", "high"), "5,038 A")
        self.assertTrue(duty(r, "LP-2").startswith("5,674 A"))

    def test_case_08_a_low_voltage_primary_under_its_floor(self):
        refused(self, dict(C7, utility_fault_amps=300), "under 902 A", "10 times", "outside the study", LEAVE_OFF)

    def test_case_09_primary_volts_277_and_208(self):
        refused(self, dict(C7, utility_primary_volts=277), "line-to-neutral", LEAVE_OFF)
        refused(self, dict(C7, utility_primary_volts=208), "secondary", "utility_secondary_fault_amps", LEAVE_OFF)

    def test_case_10_a_secondary_letter_with_the_impedance(self):
        r = run(to(ex(utility_secondary_fault_amps=28000), 1))
        self.assertIn("12,630 A", step(r, "Letter against 7 times").substitution)
        implied = step(r, "Utility level the letter implies")
        self.assertTrue(implied.result.startswith("216,250 kVA, 144 times"))
        self.assertEqual(fig(r, "terminals", "three-phase bolted", "lower, from the utility's letter"), "28,000 A")
        self.assertEqual(fig(r, "terminals", "three-phase bolted", "high"), "32,347 A")
        self.assertEqual(fig(r, "terminals", "line-to-ground", "high"), "35,146 A")
        self.assertTrue(duty(r, "terminals").startswith("40,054 A"))
        self.assertIn("X/R 9.32", duty(r, "terminals"))
        self.assertIn("62%", duty(r, "terminals"))
        self.assertEqual(fig(r, "MDP", "line-to-ground", "high"), "22,766 A")
        self.assertIn("from the utility's letter", " ".join(r.warnings))

    def test_case_11_a_letter_with_no_impedance_is_worked_as_bounds(self):
        r = run(letter_no_z())
        self.assertEqual(fig(r, "terminals", "three-phase bolted", "lower, from the utility's letter"), "28,000 A")
        self.assertEqual(fig(r, "terminals", "three-phase bolted", "high"), "29,600 A")
        self.assertEqual(fig(r, "terminals", "line-to-ground bound", "high"), "43,600 A")
        self.assertTrue(duty(r, "terminals").startswith("53,208 A"))
        self.assertIn("82%", duty(r, "terminals"))
        self.assertEqual(check(r, "Terminals:").state, "pass")
        self.assertEqual(fig(r, "MDP", "line-to-ground bound", "high"), "25,898 A")
        self.assertIn("40%", duty(r, "MDP"))
        self.assertEqual(check(r, "MDP:").state, "pass")
        self.assertEqual(fig(r, "PP-1", "three-phase bolted", "high"), "17,578 A")
        self.assertEqual(fig(r, "PP-1", "line-to-ground bound", "high"), "21,163 A")
        self.assertIn("96%", duty(r, "PP-1"))
        c = check(r, "PP-1:")
        self.assertEqual(c.state, "marginal")
        self.assertIn("impedance would let the real figure be worked", c.detail)
        self.assertEqual(fig(r, "LP-1", "three-phase bolted", "high"), "13,151 A")
        self.assertIn("worked three-phase duty 13,151 A, 132%", duty(r, "LP-1"))
        c = check(r, "LP-1:")
        self.assertEqual(c.state, "fail")
        self.assertIn("132 percent", c.detail)

    def test_case_12_a_bound_past_the_rating_is_marginal(self):
        r = run(letter_no_z(terminals_rating=42000, segments=[]))
        self.assertIn("127%", duty(r, "terminals"))
        self.assertIn("worked three-phase duty 36,123 A, 86%", duty(r, "terminals"))
        self.assertEqual(check(r, "Terminals:").state, "marginal")

    def test_case_13_letters_under_the_floor_and_between_the_figures(self):
        refused(self, ex(utility_secondary_fault_amps=4600), "under 7 times", "12,630 A", LEAVE_OFF)
        r = run(ex(utility_secondary_fault_amps=33000, segments=[]))
        self.assertEqual(fig(r, "terminals", "three-phase bolted", "lower, from the utility's letter"), "33,000 A")
        self.assertEqual(fig(r, "terminals", "three-phase bolted", "high"), "36,464 A")
        self.assertEqual(fig(r, "terminals", "line-to-ground", "high"), "38,299 A")
        self.assertTrue(duty(r, "terminals").startswith("43,384 A"))
        self.assertFalse(any("on an infinite bus even with" in w for w in r.warnings))

    def test_case_14_utility_floors_and_the_utility_doubt(self):
        # A figure in MVA names no voltage, so it is held to the 10 times floor only (second read, ruling 7).
        for mva in (5, 12):
            msg = refused(self, ex(utility_fault_mva=mva), "under 10 times the 1,500 kVA transformer", LEAVE_OFF)
            self.assertNotIn("under 10 MVA", msg)
        r = run(ex(utility_fault_mva=15, terminals_rating=42000, segments=[]))
        self.assertTrue(duty(r, "terminals").startswith("20,291 A"))
        self.assertIn("48%", duty(r, "terminals"))
        self.assertEqual(r.answer["duty on an infinite bus at terminals"], "43,384 A, 103%, FAIL")
        c = check(r, "Terminals:")
        self.assertEqual(c.state, "marginal")
        self.assertIn("utility doubt", c.detail)
        self.assertIn("43,384 A", c.detail)
        self.assertIn("This pass rests on the utility figure. Get it in writing from the utility, or from the study of "
                      "the board that feeds this transformer, and keep it with the worksheet", c.detail)

    def test_case_15_single_phase(self):
        r = run(C15)
        self.assertEqual(step(r, "Transformer full-load").result, "695.8 A")
        self.assertEqual(step(r, "Transformer X/R").result, "4")
        self.assertEqual(fig(r, "terminals", "line-to-line bolted", "lower"), "38,657 A")
        self.assertEqual(fig(r, "terminals", "line-to-line bolted", "high"), "42,953 A")
        self.assertEqual(fig(r, "terminals", "line-to-neutral", "lower"), "63,389 A")
        self.assertEqual(fig(r, "terminals", "line-to-neutral", "high"), "70,432 A")
        self.assertEqual(fig(r, "Panel A", "line-to-line bolted", "high"), "17,653 A")
        self.assertEqual(fig(r, "Panel A", "line-to-neutral", "high"), "11,376 A")
        self.assertTrue(duty(r, "Panel A").startswith("17,653 A"))
        self.assertIn("80%", duty(r, "Panel A"))
        self.assertEqual(check(r, "Panel A:").state, "pass")
        self.assertIn("counted out and back", step(r, "Feeder to Panel A: 50 ft one way").label)

    def test_case_16_a_single_phase_letter_with_the_impedance(self):
        r = run(dict(C15, utility_secondary_fault_amps=20000))
        self.assertTrue(step(r, "Utility level the letter implies").result.startswith("9,945 kVA, 60 times"))
        self.assertEqual(fig(r, "terminals", "line-to-line bolted", "lower, from the utility's letter"), "20,000 A")
        self.assertEqual(fig(r, "terminals", "line-to-line bolted", "high"), "21,175 A")
        self.assertEqual(fig(r, "terminals", "line-to-neutral", "high"), "38,341 A")
        self.assertEqual(fig(r, "Panel A", "line-to-line bolted", "high"), "13,095 A")
        self.assertIn("60%", duty(r, "Panel A"))
        self.assertEqual(check(r, "Panel A:").state, "pass")

    def test_case_17_a_single_phase_letter_with_no_impedance(self):
        d = dict(C15, utility_secondary_fault_amps=20000, terminals_rating=42000, terminals_device_type="molded case")
        del d["percent_impedance"]
        r = run(d)
        self.assertEqual(fig(r, "terminals", "line-to-neutral bound", "high"), "40,000 A")
        self.assertTrue(duty(r, "terminals").startswith("47,450 A"))
        self.assertIn("113%", duty(r, "terminals"))
        self.assertIn("56%", duty(r, "terminals"))
        self.assertEqual(check(r, "Terminals:").state, "marginal")
        self.assertEqual(r.answer["fault that governs at Panel A"], "line-to-line")
        self.assertTrue(duty(r, "Panel A").startswith("12,977 A"))
        self.assertIn("59%", duty(r, "Panel A"))
        self.assertEqual(check(r, "Panel A:").state, "pass")

    def test_case_18_the_kva_doubt_from_the_wire_and_from_the_main(self):
        r = run(C18)
        self.assertEqual(step(r, "Transformer full-load").result, "180.4 A")
        self.assertEqual(step(r, "Feeder to MDP against the transformer").result, "9.3 times")
        self.assertEqual(fig(r, "MDP", "line-to-ground", "high"), "3,446 A")
        c = check(r, "MDP:")
        self.assertEqual(c.state, "marginal")
        self.assertIn("kVA in doubt", c.detail)
        self.assertIn("9.3 times", c.detail)
        refused(self, dict(C18, main_amps=2000), "11.1 times")

    def test_case_19_a_bank_entered_as_one_unit(self):
        r = run(C19)
        self.assertEqual(step(r, "Transformer full-load").result, "463.5 A")
        self.assertEqual(step(r, "Main against the transformer").result, "3.5 times")
        self.assertEqual(fig(r, "MSB", "line-to-ground", "high"), "23,373 A")
        self.assertIn("56%", duty(r, "MSB"))
        c = check(r, "MSB:")
        self.assertEqual(c.state, "marginal")
        self.assertIn("the 1,600 A main is 3.5 times", c.detail)
        self.assertIn("If the transformer were 501 kVA (a bank of three)", c.detail)
        self.assertIn("at 1,670 kVA", c.detail)

    def test_case_20_busway(self):
        d = ex()
        d["segments"][0] = {"name": "MDP", "run": "busway", "interrupting_rating": 65000}
        r = run(d)
        self.assertEqual(fig(r, "MDP", "three-phase bolted", "high"), "36,464 A")
        self.assertEqual(fig(r, "MDP", "line-to-ground", "high"), "38,299 A")
        self.assertTrue(duty(r, "MDP").startswith("43,384 A"))
        self.assertEqual(fig(r, "PP-1", "three-phase bolted", "high"), "27,781 A")
        self.assertEqual(fig(r, "PP-1", "line-to-ground", "high"), "28,773 A")
        self.assertIn("131%", duty(r, "PP-1"))
        self.assertEqual(check(r, "PP-1:").state, "fail")
        self.assertIn("no impedance", step(r, "Feeder to MDP: busway").formula)
        for word in ("bus", "bused", "close coupled", "Close-coupled"):
            d["segments"][0]["run"] = word
            self.assertEqual(fig(run(d), "MDP", "line-to-ground", "high"), "38,299 A")

    def test_case_21_raceway_words_that_are_not_steel(self):
        for word in ("rigid nonmetallic", "MC cable", "tray", "rigid PVC", "aluminum rigid", "flex"):
            d = to(ex(), 2)
            d["segments"][1]["conduit"] = word
            r = run(d)
            self.assertEqual(fig(r, "PP-1", "three-phase bolted", "lower"), "16,963 A", word)
            self.assertEqual(fig(r, "PP-1", "three-phase bolted", "high"), "19,887 A", word)
            self.assertEqual(fig(r, "PP-1", "line-to-ground", "high"), "20,362 A", word)
            self.assertIn("93%", duty(r, "PP-1"))
            self.assertEqual(check(r, "PP-1:").state, "marginal")
            s = step(r, "Raceway for the feeder to PP-1")
            self.assertEqual(s.result, "PVC column for the fault")
        for word in ("EMT", "IMC", "rigid", "RMC", "GRC", "rigid steel", "galvanized rigid"):
            d = to(ex(), 2)
            d["segments"][1]["conduit"] = word
            self.assertEqual(fig(run(d), "PP-1", "line-to-ground", "high"), "19,871 A", word)

    def test_case_22_device_words(self):
        def checked(dev, rating=42000):
            d = ex(terminals_rating=rating, segments=[])
            if dev is not None:
                d["terminals_device_type"] = dev
            r = run(d)
            return duty(r, "terminals"), check(r, "Terminals:").state
        for dev in (None, "breaker", "power breaker", "non-fused disconnect", "non-fusible safety switch",
                    "fused power breaker", "unfused switch", "not fusible", "drawout", "drawout breaker",
                    "fuse", "fusible switch"):
            a, st = checked(dev)
            self.assertTrue(a.startswith("43,384 A"), dev)
            self.assertIn("x 1.133", a)
            self.assertIn("103%", a)
            self.assertEqual(st, "fail")
        for dev in ("molded case",):
            a, st = checked(dev)
            self.assertTrue(a.startswith("42,781 A"), dev)
            self.assertIn("102%", a)
            self.assertEqual(st, "fail")
        for dev in ("power circuit breaker", "LVPCB", "drawout power circuit breaker"):
            a, st = checked(dev)
            self.assertTrue(a.startswith("40,639 A"), dev)
            self.assertIn("97%", a)
            self.assertEqual(st, "marginal")
        r = run(ex(terminals_rating=10000, terminals_device_type="power circuit breaker", segments=[]))
        self.assertIn("unknown device", step(r, "Device at Terminals").result)
        self.assertEqual(fc.device_type({"t": "non-fusible safety switch"}, "t"), "unknown")
        self.assertEqual(fc.device_type({"t": "fused switch"}, "t"), "fuse")

    def test_case_23_motors_by_horsepower(self):
        r = run(ex(motor_load_amps=None, motors_hp=[50, 25, "7-1/2"], segments=[]))
        self.assertEqual(step(r, "Motors on the transformer, from horsepower").result, "110 A")
        # 65 A at 6 times and 34 + 11 A at 4 times: 390 + 180 = 570 A.
        self.assertEqual(step(r, "Motor contribution").result, "570 A")
        self.assertEqual(fig(r, "terminals", "line-to-ground", "high"), "37,269 A")
        self.assertTrue(duty(r, "terminals").startswith("42,217 A"))
        refused(self, {"phase": 3, "transformer_kva": 150, "secondary_volts": 480, "percent_impedance": 5.75,
                       "main_amps": 200, "motors_hp": [200, 200, 200]}, "720 A", "Check the transformer kVA")
        for hp in (["1/2"], [7.5], ["7.5"], ["7-1/2 hp"]):
            run(ex(motor_load_amps=None, motors_hp=hp, segments=[]))
        refused(self, ex(motor_load_amps=None, motors_hp=[250], segments=[]), "1/2 through 200 hp")
        refused(self, ex(motors_hp=[50], segments=[]), "two ways")
        refused(self, ex(motor_load_amps=2800, segments=[]), "more than 1.5 times")

    def test_case_24_motor_multiplier(self):
        r = run(ex(motor_multiplier=6, segments=[]))
        self.assertEqual(step(r, "Motor contribution").result, "2,400 A")
        self.assertEqual(fig(r, "terminals", "line-to-ground", "high"), "39,099 A")
        self.assertTrue(duty(r, "terminals").startswith("44,290 A"))
        refused(self, ex(motor_multiplier=3, segments=[]), "under 4", "only raise")
        refused(self, ex(motor_multiplier=12, segments=[]), "over 10")

    def test_case_25_withholds_clearance_for_unresolved_240_v_secondary(self):
        r = run(C25)
        self.assertEqual(step(r, "Transformer X/R").result, "4")
        self.assertEqual(fig(r, "terminals", "three-phase bolted", "lower"), "18,042 A")
        self.assertEqual(fig(r, "terminals", "three-phase bolted", "high"), "20,047 A")
        self.assertIn("high 30,070 A", step(r, "Lighting-winding scenario at Terminals").result)
        self.assertIn("48%, HOLD", duty(r, "terminals"))
        self.assertEqual(check(r, "Terminals:").state, "hold")
        self.assertIn("HOLD", r.answer["result"])
        self.assertIn("HOLD", r.figure_svg)
        self.assertFalse(any("line-to-ground" in k for k in r.answer))
        r = run(dict(C25, terminals_rating=22000))
        self.assertIn("91%, HOLD", duty(r, "terminals"))
        self.assertEqual(check(r, "Terminals:").state, "hold")
        r = run(dict(C25, terminals_rating=18000))
        self.assertEqual(check(r, "Terminals:").state, "fail")

    def test_case_26_the_impedance_doubt(self):
        r = run(C26)
        self.assertEqual(fig(r, "terminals", "line-to-neutral", "high"), "3,128 A")
        self.assertTrue(duty(r, "terminals").startswith("3,417 A"))
        self.assertIn("34%", duty(r, "terminals"))
        c = check(r, "Terminals:")
        self.assertEqual(c.state, "marginal")
        self.assertIn("impedance doubt", c.detail)
        self.assertIn("1.2 percent", c.detail)
        self.assertNotIn("impedance doubt", check(run(dict(C26, percent_impedance=4)), "Terminals:").detail)

    def test_case_27_the_chain_doubt(self):
        d = to(ex(), 2)
        d["segments"].append({"name": "PP-2", "length_ft": 50, "material": "copper", "size": "600",
                              "conduit": "steel", "sets": 1, "interrupting_rating": 22000})
        r = run(d)
        self.assertEqual(fig(r, "PP-2", "line-to-ground", "high"), "17,183 A")
        self.assertIn("78%", duty(r, "PP-2"))
        # Ruling 6 as closed: worked again as fed from the terminals over its own 50 ft of 600: 29,563 A, 134 percent.
        #   A bound over the rating is worse than the 78 percent as entered: MARGINAL with the bound.
        self.assertEqual(step(r, "PP-2 if it is fed from higher up").result, "duty 29,563 A, 134 percent of 22,000 A")
        self.assertEqual(r.answer["duty if fed from higher up at PP-2"], "29,563 A, 134%, FAIL")
        self.assertEqual(check(r, "PP-2:").state, "marginal")
        self.assertIn("If this board is fed from Terminals and not from PP-1 it sees 29,563 A, 134 percent of the "
                      "rating, FAIL. Check the one-line for which board feeds it", check(r, "PP-2:").detail)
        self.assertNotIn("chain doubt", check(r, "PP-2:").detail)
        # The bound covers PP-2 and below only: the points above do not hang on that wire.
        self.assertEqual(check(r, "Terminals:").state, "pass")
        self.assertIn("67%", duty(r, "terminals"))
        self.assertEqual(check(r, "MDP:").state, "pass")
        self.assertIn("37%", duty(r, "MDP"))
        self.assertEqual(check(r, "PP-1:").state, "marginal")
        self.assertIn("90%", duty(r, "PP-1"))
        self.assertNotIn("fed from MDP and not", check(r, "PP-1:").detail)
        # A point below the larger feeder is worked on the bound too. At 65,000 it passes either way: no doubt.
        d["segments"].append({"name": "LP-9", "length_ft": 10, "material": "copper", "size": "4/0", "conduit": "steel",
                              "sets": 1, "interrupting_rating": 65000})
        r = run(d)
        self.assertTrue(step(r, "LP-9 if it is fed from higher up").result.startswith("duty "))
        self.assertEqual(check(r, "LP-9:").state, "pass")
        self.assertEqual(check(r, "MDP:").state, "pass")

    def test_case_28_a_112_kva_transformer_on_a_10_ka_panel(self):
        r = run(C28)
        self.assertEqual(step(r, "Transformer X/R").result, "4")
        self.assertEqual(fig(r, "DP", "line-to-ground", "high"), "7,586 A")
        a = duty(r, "DP")
        self.assertTrue(a.startswith("9,392 A"))
        self.assertIn("X/R 3.82", a)
        self.assertIn("x 1.238", a)
        self.assertIn("94%", a)
        self.assertEqual(check(r, "DP:").state, "marginal")

    def test_case_29_taken_out_inputs(self):
        for key, val in (("connection", "delta-wye"), ("utility_number_confirmed", "yes"),
                         ("transformer_kva_confirmed", "yes"), ("impedance_is_tested", "yes"), ("x_r", 5),
                         ("transformer_type", "liquid")):
            msg = refused(self, ex(**{key: val}), f"'{key}'", "taken out on purpose")
            self.assertIn(fc.TAKEN_OUT[key], msg)

    def test_case_30_slips_are_refused_with_what_to_give(self):
        refused(self, ex(secondary_volts="480Y/277"), "the larger one: 480")
        refused(self, ex(secondary_volts=277), "line to line: 480")
        d = ex()
        d["segments"][2]["interrupting_rating"] = 22
        refused(self, d, "looks like kA", "22,000")
        refused(self, ex(percent_impedance=0.0575), "decimal", "5.75")
        refused(self, ex(transformer_kva=1.5), "1,500 kVA")
        refused(self, ex(main_amps=None), "Missing input: main_amps", "main breaker or main fuse")
        refused(self, ex(main_amps=10), "15 to 10,000")

    def test_case_31_a_point_with_no_rating(self):
        d = ex()
        d["segments"][1]["interrupting_rating"] = None
        r = run(d)
        self.assertEqual(r.answer["points checked against a rating"], "3 of 4; not checked: PP-1")
        self.assertEqual(duty(r, "PP-1"), "not checked, no rating given; PP-1, fed from MDP")
        self.assertIn("3 of 4 points checked against a rating, PP-1 not checked", r.answer["result"])
        self.assertEqual(r.answer["over their rating"], "LP-1")
        d["segments"][2]["interrupting_rating"] = None
        r = run(d)
        self.assertEqual(r.answer["over their rating"], "none of the 2 checked; PP-1, LP-1 not checked")

    def test_case_32_two_forms_an_orphan_x_r_or_a_board_named_terminals(self):
        refused(self, ex(utility_fault_mva=150, utility_secondary_fault_amps=28000), "more than one way",
                "Give it one way", LEAVE_OFF)
        refused(self, ex(utility_x_r=10), "utility_x_r", "Give it one way", LEAVE_OFF)
        for bad in ("terminals", "Transformer"):
            d = ex()
            d["segments"][0]["name"] = bad
            refused(self, d, "Give the board its name off the drawings")
        d = ex(terminals_name="SWBD")
        d["segments"][0]["name"] = "swbd"
        refused(self, d, "share a name")


class Contract(unittest.TestCase):
    def test_registered_as_a_contract_calculator(self):
        self.assertTrue(ohmni_calc.REGISTRY["fault-current"]["contract"])

    def test_notes_and_unknown_inputs_are_refused(self):
        refused(self, ex(note="per the utility"), "reads no notes")
        refused(self, ex(_job="x"), "reads no notes")
        refused(self, ex(utility_volts=480), "'utility_volts'", "not one this calculator takes")
        d = ex()
        d["segments"][0]["parallel_sets"] = 4
        refused(self, d, "'parallel_sets' on segment 1")

    def test_must_haves_are_asked_for(self):
        for key in ("phase", "transformer_kva", "secondary_volts", "percent_impedance", "main_amps"):
            refused(self, ex(**{key: None}), f"Missing input: {key}")
        for key in ("length_ft", "material", "size", "conduit", "sets"):
            d = ex()
            del d["segments"][0][key]
            refused(self, d, f"Missing input: {key}")

    def test_every_utility_refusal_ends_by_saying_leave_it_off(self):
        cases = [ex(utility_fault_mva=5), ex(utility_fault_amps=4000),
                 ex(utility_primary_volts=12470), ex(utility_fault_amps=4000, utility_primary_volts=1200),
                 ex(utility_fault_amps=4000, utility_primary_volts=12.47),
                 ex(utility_fault_amps=4000, utility_primary_volts=40000),
                 ex(utility_fault_amps=250000, utility_primary_volts=12470),
                 ex(utility_secondary_fault_amps=28), ex(utility_secondary_fault_amps=400000),
                 ex(utility_fault_mva=150, utility_x_r=2), ex(utility_x_r=10),
                 dict(C15, utility_secondary_fault_amps=5000)]
        for d in cases:
            with self.assertRaises(ValueError) as cm:
                run(d)
            self.assertTrue(str(cm.exception).endswith(fc.LEAVE_OFF), str(cm.exception))

    def test_a_letter_with_impedance_has_to_imply_ten_times_the_kva_and_no_mva_floor(self):
        # 167 kVA single-phase, 1.8 percent, 5,000 A letter: utility 240^2 / (0.048 - 0.006208) = 1,378 kVA, under
        #   10 x 167 kVA. Refused. The 2 MVA floor is never applied to a letter.
        msg = refused(self, dict(C15, utility_secondary_fault_amps=5000), "about 1.4 MVA",
                      "under 10 times the 167 kVA", LEAVE_OFF)
        self.assertNotIn("2 MVA", msg)

    def test_a_letter_over_the_high_infinite_bus_runs_with_a_warning_up_to_1_5_times(self):
        # 40,000 is 1.15 times the 34,864 A figure: a warning, the letter used, no doubt.
        r = run(ex(utility_secondary_fault_amps=40000, segments=[]))
        self.assertEqual(fig(r, "terminals", "three-phase bolted", "lower, from the utility's letter"), "40,000 A")
        self.assertTrue(any("on an infinite bus even with" in w and "34,864 A" in w for w in r.warnings))
        self.assertNotIn("kVA in doubt", check(r, "Terminals:").detail)
        self.assertEqual(fc.tables.TABLES["fault_letter_doubt"]["values"][
            "kVA doubt over, times the transformer's own infinite-bus figure on 0.90 x Z"], 1.5)

    def test_case_39_each_side_of_the_letter_line(self):
        # Rated 100,000. 52,000 is 1.49 times 34,864: a warning, duty 65,412 A, 65 percent, passes. 53,000 is 1.52
        #   times: the kVA doubt, duty 66,632 A, 67 percent, MARGINAL.
        r = run(ex(utility_secondary_fault_amps=52000, terminals_rating=100000, segments=[]))
        self.assertTrue(duty(r, "terminals").startswith("65,412 A"))
        self.assertEqual(check(r, "Terminals:").state, "pass")
        r = run(ex(utility_secondary_fault_amps=53000, terminals_rating=100000, segments=[]))
        self.assertTrue(duty(r, "terminals").startswith("66,632 A"))
        c = check(r, "Terminals:")
        self.assertEqual(c.state, "marginal")
        self.assertIn("kVA in doubt: the letter's 53,000 A is 1.52 times the 34,864 A", c.detail)
        self.assertIn(fc.LETTER_DOUBT.rstrip("."), c.detail)

    def test_source_and_board_motors_are_compared_by_current_fed_in(self):
        # The one-line study hands source() its boards' motors. 125 A at the source feeds 4 x 125 = 500 A. One 100 hp
        #   motor on a board is 124 A, fewer amps, but feeds 6 x 124 = 744 A: the boards' motors win.
        from ohmni_calc.core import Result
        src = dict(fc.EXAMPLE, motor_load_amps=125)
        del src["segments"], src["terminals_rating"]
        out = fc.source(Result("x", "x", {}, {}), src, [fc.MotorAmps(124, 124)])
        self.assertEqual(round(out["motor_isc"]), 744)
        # Small motors only: 124 A on the boards feeds 496 A, under the source's 500 A, so the source stands.
        out = fc.source(Result("x", "x", {}, {}), src, [fc.MotorAmps(124, 0)])
        self.assertEqual(round(out["motor_isc"]), 500)

    def test_a_letter_skips_the_kva_doubt(self):
        d = copy.deepcopy(C18)
        d["utility_secondary_fault_amps"] = 3000
        r = run(d)
        self.assertNotIn("kVA in doubt", check(r, "MDP:").detail)

    def test_impedance_is_always_taken_ten_percent_low_and_said(self):
        r = run(fc.EXAMPLE)
        s = step(r, "Impedance for the high figure")
        self.assertEqual(s.result, "5.1750%")
        self.assertIn("10 percent low", s.formula)
        self.assertEqual(step(r, "Transformer X/R").result, "9")
        self.assertIn("grounded wye", step(r, "Secondary worked as a grounded wye").label)
        self.assertIn("Delta secondaries and banks require a separate study",
                      step(r, "Secondary worked as a grounded wye").formula)

    def test_single_phase_under_200_v_is_two_wire(self):
        r = run(dict(C15, secondary_volts=120, transformer_kva=25, main_amps=200))
        self.assertFalse(any("line-to-neutral" in k for k in r.answer))
        self.assertEqual(step(r, "Single-phase under 200 V").result, "two-wire")

    def test_the_fixed_figures_print_as_keyed_tables(self):
        r = run(fc.EXAMPLE)
        for t in ("transformer_impedance_tolerance", "fault_kva_doubt", "fault_check_line", "typical_transformer_x_r",
                  "fault_impedance_doubt"):
            self.assertIn(t, r.tables_used)
        self.assertIn("fault_utility_floors", run(dict(C7)).tables_used)
        self.assertIn("fault_lighting_winding_bound", run(C25).tables_used)
        from ohmni_calc import tables
        self.assertEqual(tables.TABLES["typical_transformer_x_r"]["values"]["over 75 through 300 kVA"], 4)
        self.assertEqual(tables.TABLES["fault_utility_floors"]["values"][
            "utility doubt under, times the transformer kVA"], 50)
        self.assertIn(6930, tables.TABLES["fault_primary_voltage_rules"]["values"][
            "line-to-neutral voltages of standard systems"])
        for t in ("fault_utility_floors", "fault_kva_doubt", "fault_check_line", "fault_primary_voltage_rules",
                  "fault_impedance_doubt", "fault_lighting_winding_bound"):
            self.assertIn("pack's own", tables.TABLES[t]["believed_to_match"])

    def test_primary_voltage_ranges(self):
        refused(self, ex(utility_fault_amps=4000, utility_primary_volts=1500), "between 600 and 2,000 V")
        refused(self, ex(utility_fault_amps=4000, utility_primary_volts=13), "looks like kV")
        r = run(dict(C15, utility_fault_amps=2000, utility_primary_volts=7200))
        self.assertFalse(any(s.label.startswith("Primary voltage that could be") for s in r.steps))

    def test_busway_takes_the_place_of_the_wire(self):
        d = ex()
        d["segments"][0]["run"] = "busway"
        refused(self, d, "busway and with wire inputs too")
        d = ex()
        d["segments"][0] = {"name": "MDP", "run": "cable", "interrupting_rating": 65000}
        refused(self, d, "only \"busway\"")

    def test_every_answer_says_what_is_not_counted_and_one_way(self):
        r = run(fc.EXAMPLE)
        for part in ("one source", "nominal", "current-limiting fuse"):
            self.assertIn(part, r.answer["not counted"])
        self.assertTrue(r.answer["feeder lengths"].startswith("one-way"))
        self.assertIn("digit by digit", r.answer["feeder lengths"])
        self.assertIn("one way", step(r, "Feeder to MDP: 380 ft").label)
        text = " ".join(r.warnings)
        self.assertIn("Read every length and every wire size back digit by digit", text)

    def test_what_leaned_high_claims_only_what_was_done(self):
        line = run(fc.EXAMPLE).answer["what leaned high"]
        for part in ("10 percent low", "cold at 25 C", "motors", "infinite bus"):
            self.assertIn(part, line)
        line = run(to(ex(motor_load_amps=0, utility_fault_mva=150), 1)).answer["what leaned high"]
        self.assertNotIn("motors", line)
        self.assertNotIn("infinite bus", line)

    def test_a_failed_check_stays_failed_under_doubt(self):
        d = copy.deepcopy(C18)
        d["segments"].append({"name": "LP", "length_ft": 10, "material": "copper", "size": "1/0", "conduit": "steel",
                              "sets": 1, "interrupting_rating": 1000})
        r = run(d)
        self.assertEqual(check(r, "LP:").state, "fail")
        self.assertEqual(check(r, "MDP:").state, "marginal")

    def test_parallel_sets_under_1_0_fail(self):
        d = to(ex(), 1)
        d["segments"][0].update(size="2", sets=2)
        r = run(d)
        self.assertFalse(check(r, "MDP parallel sets").passed)
        self.assertIn("1 other failed check", r.answer["result"])

    def test_example_runs_as_is_and_words_stay_plain(self):
        text = run(fc.EXAMPLE).worksheet()
        for word in ("safe", "legal", "passes inspection"):
            self.assertNotIn(word, text.lower())
        for path in (PACK / "calc_fault_current.py", PACK / "skills" / "fault-current" / "SKILL.md"):
            body = path.read_text(encoding="utf-8")
            self.assertNotIn("—", body)
            self.assertNotIn("–", body)

    def test_talk_asks_every_must_have_with_its_unit(self):
        talk = " ".join(fc.TALK).lower()
        for phrase in ("single-phase or three-phase", "bank of three", "kva", "volts, line to line", "in percent",
                       "main breaker or main fuse", "anything else feed this bus", "fed from the one before it",
                       "one way", "busway", "in amps", "leave it off", "digit by digit"):
            self.assertIn(phrase, talk)
        self.assertNotIn("assume", talk)
        self.assertNotIn("connected", talk)
        skill = (PACK / "skills" / "fault-current" / "SKILL.md").read_text(encoding="utf-8").lower()
        for phrase in ("one way", "busway", "never make one up", "leave it off", "bank of three", "main_amps",
                       "digit by digit"):
            self.assertIn(phrase, skill)
        self.assertNotIn("`connection`", skill.replace("`connection`, ", "").split("taken out")[0])


# ---------------------------------------------------------------- the picture
_ATTR = re.compile(r'([\w-]+)="([^"]*)"')


def _attrs(s):
    return dict(_ATTR.findall(s))


def text_boxes(svg):
    out = []
    for m in re.finditer(r"<text ([^>]*)>(.*?)</text>", svg):
        a = _attrs(m.group(1))
        s = html.unescape(m.group(2))
        size = float(a["font-size"])
        bold = int(a.get("font-weight", "400")) >= 600
        w = len(s) * size * (0.62 if bold else 0.57)
        x, y = float(a["x"]), float(a["y"])
        anchor = a.get("text-anchor", "start")
        x0 = x if anchor == "start" else (x - w / 2 if anchor == "middle" else x - w)
        out.append((x0, y - 0.78 * size, x0 + w, y + 0.22 * size, s))
    return out


def line_segments(svg):
    out = []
    for m in re.finditer(r"<line ([^>]*)/>", svg):
        a = _attrs(m.group(1))
        out.append((float(a["x1"]), float(a["y1"]), float(a["x2"]), float(a["y2"]), float(a["stroke-width"])))
    return out


def rects(svg):
    out = []
    for m in re.finditer(r"<rect ([^>]*)/>", svg):
        a = _attrs(m.group(1))
        if "x" not in a:
            continue
        out.append((float(a["x"]), float(a["y"]), float(a["x"]) + float(a["width"]),
                    float(a["y"]) + float(a["height"])))
    return out


def _meet(a, b, pad=0.0):
    return a[0] < b[2] + pad and b[0] < a[2] + pad and a[1] < b[3] + pad and b[1] < a[3] + pad


def _seg_hits_box(seg, box):
    x1, y1, x2, y2, sw = seg
    half = sw / 2
    bx0, by0, bx1, by1 = box[0] - half, box[1] - half, box[2] + half, box[3] + half
    for i in range(41):
        t = i / 40
        x, y = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
        if bx0 < x < bx1 and by0 < y < by1:
            return True
    return False


def picture_jobs():
    many = ex(transformer_kva=5000, main_amps=6000)
    many["segments"] = [dict(fc.EXAMPLE["segments"][0], name="SWBD-MAIN-NORTH-01")] + [
        {"name": f"PANEL-{i:02d}-LONG-NAME-HERE", "length_ft": 4999, "material": "aluminum", "size": "1000",
         "conduit": "rigid nonmetallic", "sets": 1, "interrupting_rating": 200000} for i in range(9)]
    bus = ex()
    bus["segments"][0] = {"name": "MDP", "run": "busway", "interrupting_rating": 65000}
    small = ex()
    small["segments"][0].update(size="2", sets=2)
    unrated = ex(terminals_rating=None)
    for s in unrated["segments"]:
        s["interrupting_rating"] = None
    every_doubt = dict(C19, percent_impedance=9, utility_fault_amps=5000, utility_primary_volts=480)
    every_doubt["segments"] = C19["segments"] + [{"name": "Panel with a long name", "length_ft": 30,
                                                   "material": "copper", "size": "600", "conduit": "EMT", "sets": 3,
                                                   "interrupting_rating": 42000}]
    chain = to(ex(), 2)
    chain["segments"].append({"name": "PP-2", "length_ft": 50, "material": "copper", "size": "600",
                              "conduit": "steel", "sets": 1, "interrupting_rating": 22000})
    return {"example": fc.EXAMPLE, "case 3": to(ex(motor_load_amps=0), 1), "case 11": letter_no_z(),
            "case 12": letter_no_z(terminals_rating=42000, segments=[]), "case 14": ex(
                utility_fault_mva=15, terminals_rating=42000, segments=[]), "case 15": C15, "case 18": C18,
            "case 19": C19, "case 20": bus, "case 25b": dict(C25, terminals_rating=22000), "case 26": C26,
            "case 27": chain, "every doubt": every_doubt, "ten points": many, "small parallel": small,
            "unrated": unrated, "terminals only": ex(segments=[])}


class Picture(unittest.TestCase):
    def test_the_picture_carries_the_headline(self):
        r = run(fc.EXAMPLE)
        self.assertTrue(r.figure_svg.startswith("<svg"))
        self.assertIn("38,299 A", r.figure_svg)
        self.assertIn("14,101 A", r.figure_svg)
        self.assertIn("FAIL  1 over rating, 1 marginal, 4 of 4 checked", r.figure_svg)
        self.assertIn("main 2,000 A", r.figure_svg)

    def test_every_job_in_the_picture_set_runs(self):
        jobs = picture_jobs()
        r = run(jobs["every doubt"])
        notes = re.findall(r">(MARGINAL: [^<]*)<", r.figure_svg)
        self.assertGreaterEqual(len(notes), 2, notes)
        # The larger feeder below MSB is worked on its bound, which reads no worse, so it adds no chain note.
        for word in ("kVA in doubt", "impedance 9% in doubt"):
            self.assertTrue(any(word in n for n in notes), (word, notes))

    def test_no_text_overlaps_text(self):
        for name, d in picture_jobs().items():
            boxes = text_boxes(run(d).figure_svg)
            for i in range(len(boxes)):
                for j in range(i + 1, len(boxes)):
                    self.assertFalse(_meet(boxes[i], boxes[j], 2.0), (name, boxes[i][4], boxes[j][4]))

    def test_no_text_crosses_a_line(self):
        for name, d in picture_jobs().items():
            svg = run(d).figure_svg
            for seg in line_segments(svg):
                for box in text_boxes(svg):
                    self.assertFalse(_seg_hits_box(seg, box), (name, seg, box[4]))

    def test_text_sits_in_its_tag_or_clear_of_every_box(self):
        for name, d in picture_jobs().items():
            svg = run(d).figure_svg
            rs = rects(svg)
            for box in text_boxes(svg):
                cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
                for rc in rs:
                    if rc[0] <= cx <= rc[2] and rc[1] <= cy <= rc[3]:
                        continue
                    self.assertFalse(_meet(box, rc), (name, box[4], rc))

    def test_everything_stays_inside_the_margins(self):
        for name, d in picture_jobs().items():
            svg = run(d).figure_svg
            h = float(re.search(r'height="(\d+)"', svg).group(1))
            for box in text_boxes(svg):
                self.assertGreaterEqual(box[0], 27.5, (name, box[4]))
                self.assertLessEqual(box[2], 872.5, (name, box[4]))
            for x0, y0, x1, y1 in rects(svg):
                if x1 - x0 >= 899:
                    continue
                self.assertGreaterEqual(x0, 27.5, name)
                self.assertLessEqual(x1, 872.5, name)
                self.assertLessEqual(y1, h - 44, name)

    def test_red_only_for_a_failure_and_green_only_for_a_clean_pass(self):
        for name, d in picture_jobs().items():
            r = run(d)
            failed = any(c.state == "fail" for c in r.checks)
            self.assertEqual("#b42318" in r.figure_svg, failed, name)
            clean = any(c.state == "pass" for c in r.checks)
            self.assertEqual("#067647" in r.figure_svg, clean, name)

    def test_a_bound_past_the_rating_draws_blue_not_red(self):
        for name in ("case 12", "case 25b"):
            r = run(picture_jobs()[name])
            self.assertNotIn("#b42318", r.figure_svg, name)
            self.assertIn("HOLD 22.0 kA" if name == "case 25b" else "MARGINAL 42.0 kA", r.figure_svg)

    def test_a_bound_over_the_line_prints_its_reason(self):
        jobs = picture_jobs()
        for name, want in (("case 11", "MARGINAL: L-G upper bound; the transformer %Z works it"),
                           ("case 12", "MARGINAL: L-G upper bound; the transformer %Z works it")):
            notes = re.findall(r">(MARGINAL: [^<]*)<", html.unescape(run(jobs[name]).figure_svg))
            self.assertIn(want, notes, name)
        # A bound under the line prints none.
        notes = re.findall(r">(MARGINAL: [^<]*)<", run(C25).figure_svg)
        self.assertEqual(notes, [])

    def test_the_chain_note_is_printed_whole(self):
        notes = re.findall(r">(MARGINAL: [^<]*)<", run(picture_jobs()["case 27"]).figure_svg)
        self.assertIn("MARGINAL: chain in doubt, feeder larger than the one above", notes)

    def test_doubt_never_draws_a_pass(self):
        for name in ("case 14", "case 18", "case 19", "case 26"):
            r = run(picture_jobs()[name])
            self.assertNotIn("#067647", r.figure_svg, name)
            self.assertNotIn("PASS", r.figure_svg, name)
            self.assertIn("MARGINAL: ", r.figure_svg, name)
            self.assertFalse(any(c.state == "pass" for c in r.checks), name)

    def test_an_unrated_job_draws_no_verdict(self):
        r = run(picture_jobs()["unrated"])
        self.assertIn("0 of 4 points checked against a rating", r.figure_svg)
        self.assertNotIn("PASS", r.figure_svg)
        self.assertNotIn("All ", r.figure_svg)


SECOND = (pathlib.Path(__file__).resolve().parent / "review_evidence" / "contract_reviews" / "fault-current"
          / "second_read")


def saved(name):
    import json
    d = json.loads((SECOND / f"{name}.json").read_text(encoding="utf-8"))
    return d["inputs"]


class SecondRead(unittest.TestCase):
    """The second reader's saved inputs, each with the answer its ruling calls for (2026-11-19)."""

    def test_ruling_1_a_bank_entered_as_one_unit_with_a_letter(self):
        # 500 kVA entered for a 1,500 bank: the transformer's own infinite bus on 0.90 x 5.75 percent is 11,621 A, and
        #   the letter is 27,000. The kVA doubt: 34,882 A, 83 percent, MARGINAL. Entered right, it fails.
        r = run(saved("U1c_bank1500_as_500_letter27k_42k"))
        c = check(r, "SWBD:")
        self.assertEqual(c.state, "marginal")
        self.assertIn("83%", duty(r, "SWBD"))
        self.assertIn("is 2.32 times the 11,621 A this 500 kVA transformer gives on an infinite bus", c.detail)
        self.assertIn(fc.LETTER_DOUBT.rstrip("."), c.detail)
        self.assertEqual(step(r, "Letter against the transformer's own").result,
                         "2.32 times: over the line, the kVA doubt")
        # U1e: the letter is 1.29 times, under the line, so a warning. It does not confirm the kVA, so the main is
        #   still checked: 3.3 times, the kVA doubt.
        r = run(saved("U1e_bank_as_500_motors0_letter15k_22k"))
        c = check(r, "SWBD:")
        self.assertEqual(c.state, "marginal")
        self.assertIn("81%", duty(r, "SWBD"))
        self.assertIn("the 2,000 A main is 3.3 times", c.detail)
        self.assertIn(fc.LETTER_CANNOT, c.detail)
        self.assertTrue(duty(run(saved("U1c_bank1500_as_500_letter27k_42k")), "SWBD").startswith("34,882 A"))
        for name in ("U1d_bank1500_entered_right_letter27k_42k", "U1f_bank_1500_motors0_letter15k_22k"):
            self.assertEqual(check(run(saved(name)), "SWBD:").state, "fail", name)
        # A letter with no impedance: the main check stays on, and its reason asks for the impedance.
        c = check(run(saved("U3_bank_as_500_letter_noZ")), "SWBD:")
        self.assertEqual(c.state, "marginal")
        self.assertIn("the 2,000 A main is 3.3 times the transformer full-load", c.detail)
        self.assertIn("Give the nameplate impedance so the letter can be checked against it", c.detail)
        self.assertEqual(check(run(saved("U3b_bank_1500_letter_noZ")), "SWBD:").state, "marginal")
        # A letter at or under the transformer's own figure agrees with it, and the main is not checked.
        r = run(ex(utility_secondary_fault_amps=28000, main_amps=5000, segments=[]))
        self.assertEqual(step(r, "Letter against the transformer's own").result,
                         "0.80 times: at or under the figure")
        self.assertEqual(step(r, "Does the letter rule out a bank").result, "ruled out: the main is not checked")
        self.assertNotIn("kVA in doubt", check(r, "Terminals:").detail)

    def test_ruling_2_every_point_names_what_it_is_fed_from(self):
        r = run(saved("U2_siblings_PP2_18k_listed_as_chain"))
        self.assertEqual(check(r, "PP-2:").state, "pass")
        self.assertTrue(duty(r, "PP-2").endswith("; PP-2, fed from PP-1"))
        self.assertTrue(step(r, "Fault current at PP-2, fed from PP-1"))
        self.assertTrue(any(w.startswith(fc.CHAIN_SAID) for w in r.warnings))
        self.assertEqual(check(run(saved("U2b_PP2_18k_fed_from_MDP")), "PP-2:").state, "fail")

    def test_ruling_3_single_phase_impedance_line_is_8_percent(self):
        r = run(saved("E1_1ph_50kVA_dry_4p5pct"))
        c = check(r, "LP-S:")
        self.assertEqual(c.state, "pass")
        self.assertIn("77%", duty(r, "LP-S"))
        self.assertNotIn("impedance doubt", c.detail)
        refused(self, saved("E1b_1ph_50kVA_0p45pct"), "looks like a decimal")

    def test_ruling_4_the_utility_doubt_says_what_settles_it(self):
        for name, pt in (("H5_300kVA_dry_from_480_bus_15kA", "DP-2:"), ("E5_2000kVA_80MVA_util_doubt", "Terminals:")):
            c = check(run(saved(name)), pt)
            self.assertEqual(c.state, "marginal", name)
            self.assertIn("The utility doubt", c.detail)
            self.assertIn(fc.UTILITY_WAY_OUT.rstrip("."), c.detail)

    def test_ruling_5_the_kva_doubt_names_both_ways_out(self):
        r = run(saved("O10_150kVA_208_pad_1200A_service"))
        for pt in ("MSB:", "LP-A:"):
            c = check(r, pt)
            self.assertEqual(c.state, "marginal")
            self.assertIn(fc.KVA_WAY_OUT, c.detail)
            # Second closing check: at 2.0 percent on 150 kVA a letter cannot tell one unit from a bank, so the text
            #   does not send them for one.
            self.assertIn("At this impedance a utility letter cannot tell one unit from a bank of three.", c.detail)
            self.assertNotIn("settles it", c.detail)
        # Closing check N1: at 150 kVA the letter cannot rule out a bank of three, so the main is still checked.
        r = run(saved("W1_O10_with_letter"))
        self.assertEqual([c.state for c in r.checks if "interrupting" in c.name], ["marginal", "marginal"])

    def test_ruling_6_a_feeder_upsized_for_drop_is_worked_as_a_bound(self):
        # Remote panel: 5,965 A as entered, 43 percent. Fed from the terminals with the 1/0 taken out: 6,564 A, 47
        #   percent. The same state, so no doubt.
        r = run(saved("E3_chain_upsized_for_drop"))
        self.assertEqual(step(r, "Remote panel if it is fed from higher up").result, "duty 6,564 A, 47 percent of 14,000 A")
        self.assertEqual(check(r, "Remote panel:").state, "pass")
        self.assertNotIn("in doubt", r.answer["result"])

    def test_ruling_7_no_10_mva_floor_on_a_figure_with_no_voltage(self):
        r = run(saved("M1_75kVA_dry_480bus_as_5MVA"))
        self.assertEqual(check(r, "LP-2:").state, "pass")
        self.assertIn("48%", duty(r, "LP-2"))
        self.assertIn("48%", duty(run(saved("M1b_same_bus_as_6014A_at_480")), "LP-2"))
        # Astra F5: amps at a primary are held to the same floor as MVA. 300 A at 13,800 V is 7.17 MVA, under 10
        #   times the 1,500 kVA transformer: refused by that floor, not by a 10 MVA one.
        msg = refused(self, ex(utility_fault_amps=300, utility_primary_volts=13800), "under 10 times", LEAVE_OFF)
        self.assertNotIn("10 MVA", msg)

    def test_ruling_8_drawout_is_a_way_of_mounting(self):
        r = run(saved("E7_drawout_ICCB"))
        self.assertTrue(duty(r, "terminals").startswith("43,384 A"))
        self.assertEqual(check(r, "Terminals:").state, "fail")

    def test_ruling_9_13200_v_names_its_way_out(self):
        r = run(saved("L1_1500kVA_13200V_primary_amps"))
        self.assertIn(fc.MVA_WORDS.rstrip("."),
                      step(r, "Primary voltage that could be line to neutral").formula)

    def test_ruling_10_the_main_runs_to_10000(self):
        r = run(saved("R1_5000kVA_480_8000A_main"))
        self.assertEqual(step(r, "Main against the transformer").result, "1.3 times")
        self.assertEqual(check(r, "Terminals:").state, "fail")
        refused(self, ex(main_amps=12000), "15 to 10,000")

    def test_ruling_11_the_240_v_fault_hold_requests_verified_winding_data(self):
        c = check(run(saved("E6_300kVA_240_highleg")), "LP:")
        self.assertEqual(c.state, "hold")
        self.assertIn("Have the engineer verify the winding", c.detail)


CLOSING = SECOND / "closing"


def closing(name):
    import json
    return json.loads((CLOSING / f"{name}.json").read_text(encoding="utf-8"))["inputs"]


class ClosingCheck(unittest.TestCase):
    """The second reader's closing-check inputs (2026-11-19)."""

    def test_n1_a_low_impedance_bank_entered_as_one_unit(self):
        # Three 167 kVA units at 2.0 percent: a 501 kVA bank would imply a 14,507 kVA utility for a 25,500 A letter,
        #   over its 10 times floor, so the letter cannot rule it out. The 1,600 A main is 3.45 times the 167 kVA
        #   full-load: the kVA doubt, with what a letter cannot do here.
        for name in ("N1c_motors0_as_167", "N1_bank3x167_as_167_2pct_letter25500"):
            r = run(closing(name))
            c = check(r, "MSB:")
            self.assertEqual(c.state, "marginal", name)
            self.assertIn(fc.LETTER_CANNOT, c.detail)
            self.assertEqual(step(r, "Does the letter rule out a bank").result,
                             "not ruled out: the main is checked as if no letter were given")
        self.assertEqual(check(run(closing("N1d_motors0_as_501")), "MSB:").state, "fail")
        # Ordinary jobs: J1 and F13 stay clean; the main there is within 2.5 times.
        self.assertEqual([c.state for c in run(closing("J1_1000kVA_letter_1p2x_main_ok")).checks
                          if "interrupting" in c.name], ["pass", "pass"])

    def test_n2_the_bound_is_taken_from_the_terminals(self):
        r = run(closing("N2_PP2_larger_third_listed_chain_25k"))
        self.assertEqual(step(r, "PP-2 if it is fed from higher up").result, "duty 29,540 A, 118 percent of 25,000 A")
        self.assertEqual(check(r, "PP-2:").state, "marginal")
        r = run(closing("J3_chain_DP_then_far_upsized"))
        self.assertEqual(step(r, "Shop panel if it is fed from higher up").result, "duty 8,511 A, 61 percent of 14,000 A")
        self.assertEqual(check(r, "Shop panel:").state, "pass")

    def test_n3_the_13200_v_step_does_not_invite_converting_amps(self):
        r = run(closing("N3_13200V_amps"))
        s = step(r, "Primary voltage that could be line to neutral")
        self.assertIn(fc.MVA_WORDS.rstrip("."), s.formula)
        self.assertNotIn("goes away", s.formula)

    def test_n4_the_letter_doubt_asks_what_impedance_it_was_written_on(self):
        c = check(run(closing("J2_300kVA_208_letter_on_utility_min_Z")), "LP-1:")
        self.assertIn("what impedance it was written on, and run at that", c.detail)

    def test_n5_the_ratio_prints_to_two_decimals(self):
        r = run(closing("C39_letter_53000"))
        self.assertEqual(step(r, "Letter against the transformer's own").result, "1.52 times: over the line, the kVA doubt")
        r = run(closing("C39_letter_52000"))
        self.assertEqual(step(r, "Letter against the transformer's own").result,
                         "1.49 times: over the figure, under the line, a warning")


class ClosingCheckTwo(unittest.TestCase):
    """The second closing check (2026-11-19): the kVA doubt's words say only what a letter can do."""

    def test_p1_no_letter_names_the_letter_that_settles_it_or_says_none_can(self):
        # 1,500 kVA at 5.75 percent: a letter of 34,366 A or less rules out a 4,500 kVA bank; one unit on a 50 times
        #   utility reads 23,280 A, under it, so a letter can settle it.
        c = check(run(ex(main_amps=5000, segments=[])), "Terminals:")
        self.assertIn("A utility letter for the secondary of 34,366 A or less settles it.", c.detail)
        self.assertIn("If you have seen it is one transformer, show the engineer both three-phase high figures: "
                      "36,464 A as entered, and 106,192 A if it were a bank of three", c.detail)
        # 150 kVA at 2.0 percent (O10): the largest such letter, 10,409 A, is what one unit on a 50 times utility
        #   reads, so no ordinary letter can tell them apart.
        c = check(run(saved("O10_150kVA_208_pad_1200A_service")), "MSB:")
        self.assertIn("At this impedance a utility letter cannot tell one unit from a bank of three.", c.detail)
        self.assertIn("23,331 A as entered, and 69,593 A if it were a bank of three", c.detail)

    def test_p1_with_a_letter_the_bank_figure_uses_the_same_letter(self):
        c = check(run(saved("W1_O10_with_letter")), "MSB:")
        self.assertIn("If the transformer were 450 kVA (a bank of three) with the same letter, the three-phase high "
                      "figure here would be about 20,883 A", c.detail)
        self.assertIn("22,340 A as entered, and 20,883 A if it were a bank of three", c.detail)

    def test_p2_talk_asks_whether_the_letter_names_this_transformer(self):
        self.assertIn("name this transformer", " ".join(fc.TALK))


def astra_t(ph, kva, v, z, main, mot, rating, **kw):
    d = {"phase": ph, "transformer_kva": kva, "secondary_volts": v, "percent_impedance": z, "main_amps": main,
         "terminals_device_type": "molded case"}
    if mot is not None:
        d["motor_load_amps"] = mot
    if rating is not None:
        d["terminals_rating"] = rating
    d.update(kw)
    return d


class AstraReview(unittest.TestCase):
    """GPT-6 Astra's outside review, 2026-11-20: its exact inputs, with the answer each ruling calls for."""

    def test_f1_a_series_rating_is_not_a_clean_pass(self):
        # 1,000 kVA, 480 V, 5.75 percent, 200 A of motors, busway to P: 27,115 A, 42 percent of 65,000. Clean before.
        d = astra_t(3, 1000, 480, 5.75, 1600, 200, 65000, segments=[{"name": "P", "run": "busway",
            "interrupting_rating": 65000, "device_type": "series-rated molded case breaker, 10 kA standalone, "
            "65 kA series"}])
        c = check(run(d), "P:")
        self.assertEqual(c.state, "marginal")
        self.assertIn("series rated", c.detail)
        self.assertIn("240.86", c.detail)
        self.assertIn("own rating at this system's voltage, not a series rating", " ".join(fc.TALK))

    def test_f2_a_second_figure_in_the_device_words(self):
        # Confirming read: a figure the words give at this system's voltage is the rating checked. Against 14,000 A
        #   the molded case test X/R is 3.18, not 4.9: line to ground 25,266 A x 1.194 = 30,164 A, 215 percent, FAIL.
        d = astra_t(3, 1000, 480, 5.75, 1600, 200, 65000,
                    terminals_device_type="molded case breaker 65 kA at 240 V, 14 kA at 480 V")
        c = check(run(d), "Terminals:")
        self.assertEqual(c.state, "fail")
        self.assertIn("30,164 A line-to-ground duty against a 14,000 A", c.name)
        self.assertIn("110.9", c.detail)
        d["terminals_device_type"] = "molded case, 65 kA and 14 kA"
        self.assertEqual(check(run(d), "Terminals:").state, "marginal")
        # One figure that agrees changes nothing.
        d["terminals_device_type"] = "molded case, 65 kA"
        self.assertEqual(check(run(d), "Terminals:").state, "pass")

    def test_f3_motors_in_amps_are_worked_both_ways(self):
        # 1,988 A of motors: light end 4 x 1,988 = 7,952 A, 14,333 A at MCC, 80 percent. Heavy end 6 x 1,988 =
        #   11,928 A, 3,976 A more: 18,309 A, 102 percent. Clean only at the heavy end, so MARGINAL.
        d = astra_t(3, 1500, 480, 5.75, 2500, 1988, None, segments=[{"name": "MCC", "length_ft": 5000,
            "material": "copper", "size": "600", "conduit": "PVC", "sets": 6, "interrupting_rating": 18000,
            "device_type": "molded case"}])
        r = run(d)
        c = check(r, "MCC:")
        self.assertEqual(c.state, "marginal")
        self.assertTrue(duty(r, "MCC").startswith("14,333 A"))
        self.assertIn("at 6 times, the duty here is 18,309 A, 102 percent, FAIL", c.detail)
        self.assertIn("list of horsepower", c.detail)
        del d["motor_load_amps"]
        d["motors_hp"] = [200] * 8 + [25, 25]
        self.assertEqual(check(run(d), "MCC:").state, "fail")
        # No motors, or motors too small to move the state: no doubt.
        self.assertEqual(check(run(ex(motor_load_amps=0, segments=[])), "Terminals:").state, "pass")
        self.assertNotIn("one figure in amps", check(run(ex(segments=[])), "Terminals:").detail)

    def test_f4_the_half_winding_has_a_heavy_and_a_light_end(self):
        # Confirming read: at 167 kVA and over the light end is 0.50 X and 0.375 R of the full winding (the IEEE 242
        #   table's 1.0 X and 0.75 R on the half winding's base). Heavy 63,389 A, 127 percent; light about 39,900
        #   A, under 50,000: MARGINAL.
        d = astra_t(1, 167, 240, 2, 800, 0, 50000)
        c = check(run(d), "Terminals:")
        self.assertEqual(c.state, "marginal")
        self.assertIn("0.50 X", c.detail)
        self.assertIn("half-winding impedance", c.detail)

    def test_f5_amps_at_a_primary_are_read_as_mva(self):
        # 1.732 x 12.47 x 200 = 4,320 kVA, 57.6 times the 75 kVA: runs, the same as 4.32 MVA.
        d = astra_t(3, 75, 208, 4.5, 225, 0, 10000, utility_fault_amps=200, utility_primary_volts=12470)
        a = run(d)
        b = run(astra_t(3, 75, 208, 4.5, 225, 0, 10000, utility_fault_mva=4.319735))
        self.assertEqual(duty(a, "terminals"), duty(b, "terminals"))
        self.assertTrue(duty(a, "terminals").startswith("5,143 A"))


class AstraConfirmingRead(unittest.TestCase):
    """GPT-6 Astra's confirming read, 2026-11-20: its exact inputs."""

    def test_1_a_rating_tied_to_a_voltage(self):
        d = astra_t(3, 1000, 480, 5.75, 1600, 200, 65000, terminals_device_type="molded case 65 kA at 240 V")
        c = check(run(d), "Terminals:")
        self.assertEqual(c.state, "marginal")
        self.assertIn("only at 240 V, under this system's 480 V line to line", c.detail)
        d["terminals_device_type"] = "molded case AIC 65000 at 240V, AIC 14000 at 480V"
        r = run(d)
        self.assertEqual(check(r, "Terminals:").state, "fail")
        self.assertEqual(step(r, "Rating at Terminals from the device's words").result, "14,000 A checked")

    def test_2_the_half_winding_light_end_at_167_kva_and_over(self):
        r = run(astra_t(1, 167, 240, 2, 800, 0, 50000))
        self.assertTrue(step(r, "Line to neutral on the half winding, the light end"))
        self.assertEqual(check(r, "Terminals:").state, "marginal")
        # 250 kVA at 3 percent: not a definite FAIL unless the light end is over.
        c = check(run(astra_t(1, 250, 240, 3, 1200, 0, 50000)), "Terminals:")
        self.assertNotEqual(c.state, "fail")
        # Under 167 kVA there is one figure: 100 kVA has no light end.
        r = run(astra_t(1, 100, 240, 2, 400, 0, 22000))
        self.assertFalse(any(s.label.startswith("Line to neutral on the half winding, the light end")
                             for s in r.steps))

    def test_3_not_series_rated_is_no_doubt(self):
        d = astra_t(3, 1000, 480, 5.75, 1600, 200, 65000,
                    terminals_device_type="molded case 65 kA standalone, not series rated")
        self.assertEqual(check(run(d), "Terminals:").state, "pass")
        d["terminals_device_type"] = "non-series molded case"
        self.assertEqual(check(run(d), "Terminals:").state, "pass")

    def test_4_single_phase_motors_in_amps_have_no_heavy_end(self):
        r = run(astra_t(1, 50, 240, 2.1, 225, 200, 22000))
        c = check(r, "Terminals:")
        self.assertNotIn("list of horsepower", c.detail)
        self.assertFalse(any(s.label.startswith("Motors given in amps, worked both ways") for s in r.steps))


class AstraLastRead(unittest.TestCase):
    def test_a_rating_at_the_line_to_neutral_voltage_is_not_this_system_s(self):
        # 65 kA at 277 V on a 480 V job passed clean at 27,115 A. Only the line-to-line voltage counts: MARGINAL.
        d = astra_t(3, 1000, 480, 5.75, 1600, 200, 65000, terminals_device_type="molded case 65 kA at 277 V")
        c = check(run(d), "Terminals:")
        self.assertEqual(c.state, "marginal")
        self.assertIn("only at 277 V, under this system's 480 V line to line", c.detail)
        for words in ("molded case 65 kA at 480Y/277 V", "molded case 65 kA at 480/277V", "molded case 65 kA at 600 V"):
            d["terminals_device_type"] = words
            self.assertEqual(check(run(d), "Terminals:").state, "pass", words)


class AstraFifthRead(unittest.TestCase):
    def test_foreign_power_breaker_cannot_change_device_test_basis(self):
        for words in ("breaker", "breaker; upstream LVPCB", "breaker, downstream power circuit breaker"):
            with self.subTest(words=words):
                r = run(ex(segments=[], terminals_rating=42000, terminals_device_type=words))
                c = check(r, "Terminals:")
                self.assertEqual(c.state, "fail", c.name)
                self.assertIn("43,384 A", c.name)
        r = run(ex(segments=[], terminals_rating=42000, terminals_device_type="LVPCB; upstream breaker"))
        self.assertEqual(check(r, "Terminals:").state, "marginal")

    def test_device_words_cannot_replace_a_breaker_with_a_different_rating(self):
        for words in ("MCCB 480 V 14 kAIC; upstream breaker 65 kAIC at 480 V",
                      "MCCB 400 A at 480 V, 14 kAIC", "MCCB 400 kA at 480 V",
                      "MCCB 65 kA at 480 V"):
            with self.subTest(words=words):
                d = astra_t(3, 1000, 480, 5.75, 1600, 200, 65000, segments=[
                    {"name": "DP", "run": "busway", "interrupting_rating": 14000, "device_type": words}])
                c = check(run(d), "DP:")
                self.assertEqual(c.state, "fail", c.name)
                self.assertIn("30,164 A line-to-ground duty against a 14,000 A", c.name)

    def test_foreign_or_ambiguous_marking_keeps_the_entered_rating_open(self):
        for words in ("MCCB 65 kAIC; upstream breaker 14 kAIC at 480 V",
                      "MCCB 65 kA at 480 V, 14 kA", "MCCB 65 kA at 480 V; 400 kA at 600 V",
                      "MCCB 65 kAIC and 100 kAIC at 480 V", "MCCB AIC 400000 at 480V"):
            with self.subTest(words=words):
                d = astra_t(3, 1000, 480, 5.75, 1600, 200, 65000, terminals_device_type=words)
                c = check(run(d), "Terminals:")
                self.assertEqual(c.state, "marginal", c.name)
                self.assertIn("against a 65,000 A", c.name)

    def test_the_rating_that_counts_among_several_voltages(self):
        # Order: the rating at 480 V; with none, the lowest stated voltage above 480; all under, MARGINAL.
        def st(words):
            return check(run(astra_t(3, 1000, 480, 5.75, 1600, 200, 35000 if "35 kA" in words else 65000,
                                     terminals_device_type=words)), "Terminals:")
        c = st("molded case 35 kA at 480 V, 25 kA at 600 V")
        # 27,115 A against 35,000: 77 percent, the 480 V rating agrees with the one given.
        self.assertEqual(c.state, "pass")
        self.assertIn("77 percent", c.detail)
        self.assertEqual(st("molded case 65 kA at 240 V").state, "marginal")
        c = st("molded case AIC 65000 at 240V, AIC 14000 at 480V")
        self.assertEqual(c.state, "fail")
        self.assertIn("against a 14,000 A", c.name)
        self.assertEqual(st("molded case 65 kA at 277 V").state, "marginal")
        self.assertEqual(st("molded case 65 kA at 480Y/277 V").state, "pass")
        self.assertEqual(st("molded case 65 kA at 600 V").state, "pass")
        # With no 480 V figure, the lowest stated voltage above it counts: 25 kA at 600 V, not 18 kA at 690 V. Given
        #   65,000, the check runs on 25,000.
        c = st("molded case 25 kA at 600 V, 18 kA at 690 V")
        self.assertIn("against a 25,000 A", c.name)


class Chicago(unittest.TestCase):
    """The City of Chicago's amendments: nothing changes the fault arithmetic; busway gets Chicago's sentence."""

    def test_a_segment_in_pvc_gets_chicago_s_limits(self):
        d = ex()
        d["segments"][2]["conduit"] = "PVC"
        on = ohmni_calc.run("fault-current", dict(d, jurisdiction="chicago"))
        self.assertIn("LP-1: PVC", on.answer["Chicago wiring method, PVC"])
        self.assertNotIn("Chicago wiring method, PVC", run(d).answer)

    def test_busway_sentence_and_the_same_figures(self):
        d = ex()
        d["segments"][0] = {"name": "MDP", "run": "busway", "interrupting_rating": 65000}
        on = ohmni_calc.run("fault-current", dict(d, jurisdiction="chicago"))
        off = run(d)
        self.assertTrue(any("Busway where a sprinkler would wet it" in w for w in on.warnings))
        self.assertFalse(any("sprinkler" in w for w in off.warnings))
        for where in ("terminals", "MDP", "PP-1", "LP-1"):
            self.assertEqual(duty(on, where), duty(off, where))

    def chi(self, d):
        return ohmni_calc.run("fault-current", dict(d, jurisdiction="chicago"))

    def test_a_main_of_1200_or_less_says_chicago_adopts_without_change(self):
        # An 800 A main on a 500 kVA transformer: not over 1,200 A, so no special service and nothing asked. No
        #   busway, no limited raceway: Chicago adopts what this uses without change.
        d = ex(transformer_kva=500, main_amps=800)
        on = self.chi(d)
        self.assertIn("without change", on.answer["Chicago"])
        self.assertNotIn("Chicago service size", on.answer)
        self.assertFalse(any(c.name.startswith("Chicago") for c in on.checks))
        self.assertNotIn("Chicago", run(d).answer)

    def test_the_example_s_2000_amp_main_asks_and_says_special_service_if_it_is_the_service(self):
        # The example's 2,000 A main is over 1,200 A, and nothing says whether it is the service. Within the 3,000 A
        #   for one disconnect either way, so no verdict moves: the question, and the special service words said as
        #   "if this main is the service". Off Chicago, none of it, and every duty is the same.
        on, off = self.chi(fc.EXAMPLE), run(fc.EXAMPLE)
        self.assertTrue(on.answer["Chicago service size"].startswith("not checked: Is this main the building's "
                                                                     "service disconnect"))
        self.assertTrue(on.answer["Chicago special service"].startswith("If this 2,000 A main is the service"))
        self.assertIn("stamps them with the available fault current", on.answer["Chicago special service"])
        self.assertFalse(any(c.name.startswith("Chicago") for c in on.checks))
        self.assertEqual(on.answer["result"], off.answer["result"])
        for where in ("terminals", "MDP", "PP-1", "LP-1"):
            self.assertEqual(duty(on, where), duty(off, where))
        self.assertFalse(any("Chicago" in k for k in off.answer))
        self.assertFalse(any("special service" in w for w in off.warnings))

    def test_over_3000_amps_with_no_answer_is_marginal_and_asks(self):
        # 3,000 kVA at 480 V: full-load 3,000 x 1000 / (480 x 1.732) = 3,608.4 A, so a 3,500 A main is 0.97 times
        #   it, no kVA doubt. 3,500 A is over Chicago's 3,000 A for one service disconnect, but nothing says it is
        #   the service: MARGINAL, and the result leads with the question.
        d = ex(transformer_kva=3000, main_amps=3500)
        on = self.chi(d)
        c = check(on, "Chicago service size")
        self.assertEqual(c.state, "marginal")
        self.assertTrue(c.detail.startswith("MARGINAL. Is this main the building's service disconnect"))
        self.assertTrue(on.answer["result"].startswith("MARGINAL in Chicago: Is this main"))
        self.assertFalse(any(x.name.startswith("Chicago") for x in run(d).checks))

    def test_the_main_as_the_service_disconnect_bus_or_below(self):
        d = ex(transformer_kva=3000, main_amps=3500)
        # The service disconnect: 3,500 > 3,000 A for one service disconnect (408.11(J)): FAIL, named in the result.
        #   Over 1,200 A: special service, and with no utility figure, give the stamped one.
        on = self.chi(dict(d, chicago_main_is="service disconnect"))
        self.assertEqual(check(on, "Chicago service size").state, "fail")
        self.assertIn("Chicago service size", on.answer["result"])
        self.assertIn("over the 3,000 A Chicago allows for one service disconnect", on.answer["Chicago service size"])
        self.assertIn("give the stamped figure as the utility figure", on.answer["Chicago special service"])
        # The bus of a service with no single main: 3,500 is within 4,000 A for the switchboard: pass, with the
        #   disconnect limits to check. 5,000 A on a 4,000 kVA (4,811.3 A full-load) is over 4,000: FAIL, two
        #   or more services.
        bus = self.chi(dict(d, chicago_main_is="service bus"))
        self.assertEqual(check(bus, "Chicago service size").state, "pass")
        self.assertIn("no one disconnect may be over 3,000 A", bus.answer["Chicago service size"])
        big = check(self.chi(dict(d, transformer_kva=4000, main_amps=5000, chicago_main_is="service bus")),
                    "Chicago service size")
        self.assertEqual(big.state, "fail")
        self.assertIn("two or more services", big.detail)
        # Below the service, on a transformer the building owns: Chicago's limits are on the service. No check, no
        #   special service; the answer says why.
        below = self.chi(dict(d, chicago_main_is="below the service"))
        self.assertFalse(any(x.name.startswith("Chicago") for x in below.checks))
        self.assertNotIn("Chicago special service", below.answer)
        self.assertIn("below the service", below.answer["Chicago service size"])
        # Every duty is the same whatever the answer.
        for where in ("terminals", "MDP", "PP-1", "LP-1"):
            self.assertEqual(duty(on, where), duty(run(d), where))

    def test_with_a_utility_figure_the_stamped_figure_note_is_not_added(self):
        on = self.chi(ex(transformer_kva=3000, main_amps=2500, chicago_main_is="service disconnect",
                         utility_fault_mva=500))
        self.assertEqual(check(on, "Chicago service size").state, "pass")
        self.assertIn("Use that stamped fault current", on.answer["Chicago special service"])
        self.assertNotIn("infinite bus", on.answer["Chicago special service"])

    def test_the_answer_is_refused_off_chicago_or_in_other_words(self):
        refused(self, ex(chicago_main_is="service disconnect"), "only counts on a City of Chicago run")
        with self.assertRaises(ValueError) as cm:
            self.chi(ex(chicago_main_is="maybe"))
        self.assertIn("service disconnect", str(cm.exception))

if __name__ == "__main__":
    unittest.main()


class ChicagoMainWords(unittest.TestCase):
    """Astra's input: a 5,000 A service said in loose words must not slip past the 4,000 A limit as 'below'."""
    BASE = {"jurisdiction": "chicago", "phase": 3, "transformer_kva": 4000, "secondary_volts": 480,
            "percent_impedance": 5.75, "main_amps": 5000, "motor_load_amps": 0, "terminals_rating": 200000,
            "terminals_device_type": "fuse"}

    def test_loose_words_are_refused_not_guessed(self):
        import ohmni_calc
        for said in ("service bus with no single main", "not below the service", "no", "yes", "service"):
            with self.assertRaises(ValueError):
                ohmni_calc.run("fault-current", dict(self.BASE, chicago_main_is=said))

    def test_the_exact_words_fail_a_5000_a_service(self):
        import ohmni_calc
        r = ohmni_calc.run("fault-current", dict(self.BASE, chicago_main_is="service bus"))
        states = {c.name: c.state for c in r.checks}
        self.assertEqual(states["Chicago service size"], "fail")


class FuseDutyIsAsymmetricalRms(unittest.TestCase):
    """A low-voltage fuse is rated on the total asymmetrical rms first-cycle current at 20 percent power factor
    (X/R 4.9), like a fused power breaker (IEEE C37.13; ECM, Short-Circuit Current Duties, Part 2). Its factor is
    sqrt(1 + 2 e^(-2 pi / XR)) / sqrt(1 + 2 e^(-2 pi / 4.9)), not the molded case peak ratio. Worked by hand: the
    example's terminals at X/R 9 give 1.133; the peak ratio would give 1.117, a smaller duty."""

    def test_a_fuse_at_the_terminals_uses_the_rms_factor(self):
        import math
        r = run(ex(terminals_device_type="fuse", segments=[]))
        s = step(r, "X/R and duty at Terminals, three-phase")
        want = math.sqrt(1 + 2 * math.exp(-2 * math.pi / 9)) / math.sqrt(1 + 2 * math.exp(-2 * math.pi / 4.9))
        self.assertAlmostEqual(want, 1.1325, places=3)
        self.assertIn(f"MF {want:.3f}", s.result)
        self.assertIn("square root of (1 + 2 e^(-2 pi / XR))", s.formula)
