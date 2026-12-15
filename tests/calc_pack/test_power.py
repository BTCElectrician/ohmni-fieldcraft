"""Hand-checked cases for power. Run: python3 -m unittest discover -s tests"""
import unittest

import ohmni_calc


def num(s):
    return float(s.split()[0].replace(",", ""))


class Power(unittest.TestCase):
    def test_split_is_an_allocation_and_upper_estimate(self):
        r = ohmni_calc.run("power", dict(phase=3, volts=208, kva_per_phase=[22, 22, 0], multipole_loads="yes"))
        self.assertIn("211.5 A upper estimate", r.answer["amps"])
        self.assertIn("183.2 A allocation", r.answer["amps"])
        self.assertIn("122.1 A", r.answer["if the phases were balanced"])
        self.assertNotIn("highest phase", str(r.answer).lower())
        self.assertNotIn("highest phase", r.figure_svg.lower())
        self.assertIn("upper estimate", r.figure_svg.lower())
        self.assertTrue(any("line currents" in w for w in r.warnings))

    def test_75_kva_at_208_three_phase(self):
        r = ohmni_calc.run("power", {"phase": 3, "volts": 208, "kva": 75, "power_factor": 0.85})
        # By hand: I = 75 x 1000 / (1.732 x 208) = 75000 / 360.27 = 208.18 A
        # kW = 75 x 0.85 = 63.75. kVAR = sqrt(75^2 - 63.75^2) = sqrt(5625 - 4064.06) = sqrt(1560.94) = 39.51
        self.assertAlmostEqual(num(r.answer["amps"]), 208.2, places=1)
        self.assertAlmostEqual(num(r.answer["kW"]), 63.75, places=2)
        self.assertAlmostEqual(num(r.answer["kVAR"]), 39.51, places=2)

    def test_numbers_that_disagree_fail_the_check(self):
        # They say 75 kVA at 208 V three-phase is 150 A.
        # By hand: 1.732 x 208 x 150 / 1000 = 54.04 kVA, not 75. Off by (75 - 54.04) / 54.04 = 38.8 percent.
        # Astra 2026-11-20 ruling 4: readings that disagree are MARGINAL (which one is right is the question), not FAIL.
        r = ohmni_calc.run("power", {"phase": 3, "volts": 208, "kva": 75, "amps": 150})
        doubt = [c for c in r.checks if c.state == "marginal"]
        self.assertEqual(len(doubt), 1)
        self.assertIn("54.04", doubt[0].name)
        self.assertTrue(doubt[0].detail.startswith("MARGINAL. Which is right"))

    def test_missing_input_asks_instead_of_guessing(self):
        with self.assertRaises(ValueError):
            ohmni_calc.run("power", {"phase": 3, "volts": 208})
        with self.assertRaises(ValueError):
            ohmni_calc.run("power", {"volts": 208, "kva": 75})

    def test_picture_carries_the_amps(self):
        r = ohmni_calc.run("power", {"phase": 3, "volts": 208, "kva": 75, "power_factor": 0.85})
        self.assertTrue(r.figure_svg.startswith("<svg"))
        self.assertIn("208.2 A", r.figure_svg)

    def test_single_phase_from_kw_and_pf(self):
        # By hand: kVA = 4.8 / 1.0 = 4.8. I = 4.8 x 1000 / 240 = 20.0 A. kVAR = 0.
        r = ohmni_calc.run("power", {"phase": "1", "volts": 240, "kw": 4.8, "kw_is": "input",
                                     "power_factor": 1.0})
        self.assertAlmostEqual(num(r.answer["amps"]), 20.0, places=1)
        self.assertAlmostEqual(num(r.answer["kVAR"]), 0.0, places=2)

    def test_no_power_factor_still_gives_amps(self):
        # 45 kVA at 480 V three-phase: 45000 / (1.732 x 480) = 45000 / 831.38 = 54.13 A. No kW without a PF.
        r = ohmni_calc.run("power", {"phase": 3, "volts": 480, "kva": 45})
        self.assertAlmostEqual(num(r.answer["amps"]), 54.1, places=1)
        self.assertNotIn("kW", r.answer)
        self.assertIn("kVA only", r.figure_svg)

    def test_power_factor_over_one_is_refused(self):
        with self.assertRaises(ValueError):
            ohmni_calc.run("power", {"phase": 3, "volts": 480, "kva": 45, "power_factor": 85})

    def test_line_to_neutral_volts_refused_on_three_phase(self):
        # 45 kVA at 277 V "three-phase" would be 45000 / (1.732 x 277) = 93.8 A, 1.732 times the real 54.1 A at
        # 480 V. 277 is the line-to-neutral voltage of 480Y/277, so it asks. On single-phase 277 is a real circuit:
        # 45000 / 277 = 162.5 A.
        for v in (277, "277", 120):
            with self.assertRaises(ValueError) as cm:
                ohmni_calc.run("power", {"phase": 3, "volts": v, "kva": 45})
            self.assertIn("line to line", str(cm.exception))
        r = ohmni_calc.run("power", {"phase": 1, "volts": 277, "kva": 45})
        self.assertAlmostEqual(num(r.answer["amps"]), 162.5, places=1)

    def test_power_factor_as_a_percent_says_give_0_85(self):
        for bad in ("85%", 85, "85", 100):
            with self.assertRaises(ValueError) as cm:
                ohmni_calc.run("power", {"phase": 3, "volts": 480, "kva": 45, "power_factor": bad})
            self.assertIn("give 0.85", str(cm.exception))
        # Units they write on are read when they match the input: 45 kVA at 480 V is 54.1 A, as above.
        r = ohmni_calc.run("power", {"phase": 3, "volts": "480 V", "kva": "45 kVA"})
        self.assertAlmostEqual(num(r.answer["amps"]), 54.1, places=1)
        with self.assertRaises(ValueError):
            ohmni_calc.run("power", {"phase": 3, "volts": 4800000, "kva": 45})

    def test_phase_said_in_words(self):
        # Review F14. 75 kVA at 480 V three-phase: 75000 / (1.732 x 480) = 75000 / 831.38 = 90.21 A.
        for said in ("three-phase", "3ph", "3", "Three Phase", 3):
            r = ohmni_calc.run("power", {"phase": said, "volts": 480, "kva": 75})
            self.assertTrue(r.answer["amps"].startswith("90.2 A on each phase if the load is balanced"), said)
        # Single in words: 75000 / 240 = 312.5 A.
        r = ohmni_calc.run("power", {"phase": "single", "volts": 240, "kva": 75})
        self.assertEqual(r.answer["amps"], "312.5 A")
        with self.assertRaises(ValueError):
            ohmni_calc.run("power", {"phase": "two", "volts": 240, "kva": 75})

    def test_contradiction_leads_and_builds_nothing(self):
        # Review F16. 480 V three-phase, 100 A, 83 kVA, 70 kW, PF 0.95.
        # kVA check: 1.732 x 480 x 100 / 1000 = 83.14 kVA against 83, 0.2% apart: agrees.
        # kW check: 83 x 0.95 = 78.85 kW against 70: (78.85 - 70) / 70 = 12.6% apart. They fight.
        # It used to answer 44.60 kVAR = sqrt(83^2 - 70^2) and a clean triangle, built from the two that fight.
        r = ohmni_calc.run("power", {"phase": 3, "volts": 480, "amps": 100, "kva": 83, "kw": 70, "kw_is": "input",
                                     "power_factor": 0.95})
        self.assertEqual(list(r.answer)[0], "inputs disagree")
        self.assertIn("78.85 kW", r.answer["inputs disagree"])
        self.assertIn("12.6%", r.answer["inputs disagree"])
        self.assertNotIn("kVAR", r.answer)
        self.assertNotIn("amps", r.answer)
        self.assertNotIn("44.6", r.figure_svg)
        self.assertIn("MARGINAL", r.figure_svg)   # Astra ruling 4: a disagreement is MARGINAL, never green
        self.assertNotIn("FAIL", r.figure_svg)
        self.assertNotIn("PASS", r.figure_svg)
        self.assertFalse(any("no kW" in w for w in r.warnings))
        # kW over kVA: 480 V, 100 A three-phase is 83.14 kVA, and they say 90 kW. Same: leads with it, no triangle.
        r = ohmni_calc.run("power", {"phase": 3, "volts": 480, "amps": 100, "kw": 90, "kw_is": "input"})
        self.assertEqual(list(r.answer)[0], "inputs disagree")
        self.assertIn("more than 83.14 kVA", r.answer["inputs disagree"])
        self.assertIn("MARGINAL", r.figure_svg)
        self.assertFalse(any("No power factor and no kW" in w for w in r.warnings))

    def test_mva_said_with_its_unit(self):
        # 1.5 MVA = 1500 kVA. At 4160 V three-phase: 1,500,000 / (1.732 x 4160) = 1,500,000 / 7205.33 = 208.2 A.
        r = ohmni_calc.run("power", {"phase": 3, "volts": 4160, "kva": "1.5 MVA"})
        self.assertEqual(r.answer["kVA"], "1500.00 kVA")
        self.assertTrue(r.answer["amps"].startswith("208.2 A"))
        self.assertTrue(any(st.label == "kVA given in MVA" for st in r.steps))
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("power", {"phase": 3, "volts": 480, "kva": 200000})
        self.assertNotIn("multiply", str(cm.exception))
        self.assertIn("MVA", str(cm.exception))

    # ---- Outside review by GPT-6 Astra, 2026-11-20, one test per finding ----

    def test_astra_1_balance_is_said_and_each_phase_is_worked(self):
        # Astra's input: 12 kVA at 208 V three-phase. Balanced: 12000 / (1.732 x 208) = 12000 / 360.26 = 33.3 A.
        # All on phase A from line to neutral: 12000 / (208 / 1.732) = 12000 / 120.09 = 99.9 A, 3 times 33.3.
        r = ohmni_calc.run("power", {"phase": 3, "volts": 208, "kva": 12})
        self.assertEqual(r.answer["amps"], "33.3 A on each phase if the load is balanced")
        self.assertIn("up to 99.9 A on one phase", r.answer["if not balanced"])
        r = ohmni_calc.run("power", {"phase": 3, "volts": 208, "kva_per_phase": [12, 0, 0], "multipole_loads": "no"})
        self.assertEqual(r.answer["amps"], "99.9 A on phase A, the highest phase")
        self.assertEqual(r.answer["amps on each phase"], "A 99.9 A, B 0.0 A, C 0.0 A")
        self.assertIn("99.9 A", r.figure_svg)
        # kW per phase with the power factor: 4, 4, 12 kW at 0.9 is 4.44, 4.44, 13.33 kVA; C is
        # 13333 / 120.09 = 111.0 A. Total 22.22 kVA against 22.2 typed, 0.1% apart: agrees, the higher goes forward.
        r = ohmni_calc.run("power", {"phase": 3, "volts": 208, "kw_per_phase": [4, 4, 12], "power_factor": 0.9,
                                     "kva": 22.2, "multipole_loads": "no"})
        self.assertEqual(r.answer["amps"], "111.0 A on phase C, the highest phase")
        self.assertEqual(r.answer["kVA"], "22.22 kVA")
        for bad in ({"phase": 1, "volts": 240, "kva_per_phase": [1, 2, 3]},
                    {"phase": 3, "volts": 208, "kva": 12, "multipole_loads": "no"},
                    {"phase": 3, "volts": 208, "kw_per_phase": [4, 4, 12]},
                    {"phase": 3, "volts": 208, "kva_per_phase": [4, 4]}):
            with self.assertRaises(ValueError):
                ohmni_calc.run("power", bad)

    def test_astra_2_motor_shaft_kw_is_not_input_kw(self):
        # Astra's input: 15 kW, 400 V three-phase, PF 0.85. As motor output at 0.90 efficiency:
        # input = 15 / 0.9 = 16.667 kW, kVA = 16.667 / 0.85 = 19.608, I = 19608 / (1.732 x 400) = 19608 / 692.8
        # = 28.3 A. Read as input it was 25.5 A.
        base = {"phase": 3, "volts": 400, "kw": 15, "power_factor": 0.85}
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("power", base)
        self.assertIn("kw_is", str(cm.exception))
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("power", dict(base, kw_is="motor output"))
        self.assertIn("efficiency", str(cm.exception))
        self.assertIn("motor-circuit", str(cm.exception))
        with self.assertRaises(ValueError):
            ohmni_calc.run("power", dict(base, kw_is="nameplate"))
        r = ohmni_calc.run("power", dict(base, kw_is="motor output", efficiency=0.9))
        self.assertTrue(r.answer["amps"].startswith("28.3 A"))
        self.assertEqual(r.answer["kW"], "16.67 kW")
        hand_off = r.warnings[-1]
        self.assertIn("motor-circuit", hand_off)
        self.assertNotIn("125 percent", hand_off.replace("not the general 125 percent", ""))
        r = ohmni_calc.run("power", dict(base, kw_is="input"))
        self.assertTrue(r.answer["amps"].startswith("25.5 A"))

    def test_astra_3_kvar_and_angle_say_sine_wave(self):
        # Astra's input: 120 V, 10 A, PF 0.8. kVA 1.2, kW 0.96, kVAR sqrt(1.44 - 0.9216) = 0.72, angle 36.9.
        r = ohmni_calc.run("power", {"phase": 1, "volts": 120, "amps": 10, "power_factor": 0.8})
        self.assertTrue(r.answer["kVAR"].startswith("0.72 kVAR, for a sine wave"))
        self.assertIn("not what a capacitor would correct", r.answer["kVAR"])
        self.assertIn("power-factor-harmonics", r.answer["kVAR"])
        self.assertTrue(r.answer["power factor angle"].startswith("36.9 degrees, for a sine wave"))
        self.assertIn("capacitor", r.figure_svg)

    def test_astra_4_readings_inside_the_tolerance_carry_the_higher(self):
        # Astra's input: 24 kVA, 240 V single-phase, 98.1 A. 240 x 98.1 = 23.54 kVA, 1.94% under 24: agrees.
        # Carried forward: 24000 / 240 = 100.0 A, never the 98.1 typed.
        r = ohmni_calc.run("power", {"phase": 1, "volts": 240, "kva": 24, "amps": 98.1})
        self.assertEqual(r.answer["amps"], "100.0 A")
        # Astra's input: 100 kVA, 98.1 kW, PF 1, 480 V three-phase. kW to kVA x PF is 1.94% apart, so the amps stand
        # at 100000 / (1.732 x 480) = 120.3 A. The triangle cannot be: kW and kVA give sqrt(100^2 - 98.1^2)
        # = 19.40 kVAR and PF 1 gives 0. It is withheld, MARGINAL, with both numbers named.
        r = ohmni_calc.run("power", {"phase": 3, "volts": 480, "kva": 100, "kw": 98.1, "kw_is": "input",
                                     "power_factor": 1})
        self.assertTrue(r.answer["amps"].startswith("120.3 A"))
        self.assertNotIn("kVAR", r.answer)
        self.assertIn("19.40 kVAR one way and 0.00 kVAR the other", r.answer["kW and kVAR"])
        self.assertTrue(any(c.state == "marginal" for c in r.checks))
        self.assertIn("MARGINAL", r.figure_svg)
        self.assertNotIn("19.40", r.figure_svg)

    def test_astra_5_one_tolerance_and_low_power_factor(self):
        # Astra's input: 240 V, 10 A, 2.41 kW. 240 x 10 = 2.40 kVA; 2.41 is 0.42% over: rounding, not a FAIL.
        # Read as PF 1 with 2.41 kVA carried: 2410 / 240 = 10.04 A, shown 10.0 A.
        r = ohmni_calc.run("power", {"phase": 1, "volts": 240, "amps": 10, "kw": 2.41, "kw_is": "input"})
        self.assertFalse(any(c.state != "pass" for c in r.checks))
        self.assertEqual(r.answer["power factor"], "1.000")
        self.assertEqual(r.answer["amps"], "10.0 A")
        # Astra's input: 120 V, 10 A, PF 0.15. Accepted: kW = 1.2 x 0.15 = 0.18, with a read-it-again warning.
        r = ohmni_calc.run("power", {"phase": 1, "volts": 120, "amps": 10, "power_factor": 0.15})
        self.assertEqual(r.answer["kW"], "0.18 kW")
        self.assertTrue(any("unusual" in w for w in r.warnings))
        # Confirming read: any power factor over 0 is taken, 0 and over 1 are refused (see test_confirming_2).

    def test_astra_6_the_125_percent_names_its_exception(self):
        # Astra's input: 7.2 kW, 240 V, PF 1. 7200 / 240 = 30.0 A.
        r = ohmni_calc.run("power", {"phase": 1, "volts": 240, "kw": 7.2, "kw_is": "input", "power_factor": 1})
        self.assertEqual(r.answer["amps"], "30.0 A")
        hand_off = r.warnings[-1]
        self.assertIn("listed for 100 percent", hand_off)
        self.assertIn("continuous-load", hand_off)

    def test_no_answer_prints_a_python_shape(self):
        runs = [{"phase": 3, "volts": 208, "kva_per_phase": [12, 0, 0]},
                {"phase": 3, "volts": 480, "kva": 100, "kw": 98.1, "kw_is": "input", "power_factor": 1},
                {"phase": 3, "volts": 208, "kva": 75, "amps": 150}]
        for inp in runs:
            r = ohmni_calc.run("power", inp)
            for v in r.answer.values():
                for shape in ("[", "]", "{", "None"):
                    self.assertNotIn(shape, v, inp)

    # ---- Confirming read by GPT-6 Astra, 2026-11-20 ----

    def test_confirming_1_two_pole_loads_on_the_schedule_lead_with_the_upper_end(self):
        # Astra's input: [6, 6, 0] kVA at 208 V. Split: 6000 / (208 / 1.732) = 6000 / 120.09 = 50.0 A on A and B.
        # If it is one 12 kVA two-pole load from A to B: 12000 / 208 = 57.7 A on both lines = 50.0 x 2 / 1.732.
        inp = {"phase": 3, "volts": 208, "kva_per_phase": [6, 6, 0]}
        r = ohmni_calc.run("power", inp)
        self.assertTrue(r.answer["amps"].startswith("57.7 A upper estimate"))
        self.assertIn("50.0 A allocation reference", r.answer["amps"])
        self.assertEqual(r.answer["allocation references"], "A 50.0 A, B 50.0 A, C 0.0 A")
        self.assertEqual(r.answer["upper estimates for equal two-pole splits"], "A 57.7 A, B 57.7 A, C 0.0 A")
        self.assertTrue(any(c.state == "marginal" for c in r.checks))
        self.assertIn("57.7 A", r.figure_svg)
        self.assertIn("MARGINAL", r.figure_svg)
        r = ohmni_calc.run("power", dict(inp, multipole_loads="yes"))
        self.assertTrue(r.answer["amps"].startswith("57.7 A upper estimate"))
        self.assertFalse(any(c.state == "marginal" for c in r.checks))
        r = ohmni_calc.run("power", dict(inp, multipole_loads="no"))
        self.assertEqual(r.answer["amps"], "50.0 A on phase A, the highest phase")
        self.assertNotIn("57.7", r.figure_svg)
        with self.assertRaises(ValueError):
            ohmni_calc.run("power", dict(inp, multipole_loads="maybe"))

    def test_confirming_2_any_power_factor_over_zero_is_taken(self):
        # Astra's input: 120 V, 10 A, PF 0.049. kVA 1.2, kW = 1.2 x 0.049 = 0.0588, shown 0.06 kW, with the warning.
        r = ohmni_calc.run("power", {"phase": 1, "volts": 120, "amps": 10, "power_factor": 0.049})
        self.assertEqual(r.answer["kW"], "0.06 kW")
        self.assertTrue(any("unusual" in w for w in r.warnings))
        for bad in (0, -0.5, 1.2):
            with self.assertRaises(ValueError):
                ohmni_calc.run("power", {"phase": 1, "volts": 120, "amps": 10, "power_factor": bad})


if __name__ == "__main__":
    unittest.main()
