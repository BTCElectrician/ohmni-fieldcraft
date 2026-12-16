"""Hand-checked cases for voltage drop. Run: python3 -m unittest discover -s tests"""
import unittest

import ohmni_calc

BASE = {"system": "3ph", "volts": 480, "amps": 200, "power_factor": 0.85, "length_ft": 250,
        "material": "cu", "size": "3/0", "conduit": "steel", "target_percent": 3}


def volts_of(r):
    return float(r.answer["voltage drop"].split()[0])


class VoltageDrop(unittest.TestCase):
    def test_200_amps_on_3_0_copper_250_feet(self):
        r = ohmni_calc.run("voltage-drop", BASE)
        # By hand: 3/0 Cu in steel, R 0.079, X 0.052 per 1000 ft. sin = sqrt(1 - 0.85^2) = 0.5268
        # Zeff = 0.079 x 0.85 + 0.052 x 0.5268 = 0.06715 + 0.02739 = 0.09454
        # VD = 1.732 x 200 x 250 / 1000 x 0.09454 = 86.6 x 0.09454 = 8.19 V. 8.19 / 480 = 1.71%. 480 - 8.19 = 471.8 V
        self.assertAlmostEqual(volts_of(r), 8.19, places=2)
        self.assertEqual(r.answer["volts at the load"], "471.8 V")
        self.assertEqual(r.answer["meets target"], "yes")

    def test_long_120_volt_branch_fails(self):
        r = ohmni_calc.run("voltage-drop", {"system": "1ph", "volts": 120, "amps": 16, "power_factor": 0.85,
                                            "length_ft": 150, "material": "cu", "size": "12", "conduit": "pvc"})
        # By hand: #12 Cu in PVC, R 2.0, X 0.054. Zeff = 2.0 x 0.85 + 0.054 x 0.5268 = 1.7 + 0.02845 = 1.72845
        # Book's short method: VD = 2 x 16 x 150 / 1000 x 1.72845 = 4.8 x 1.72845 = 8.30 V.
        # Exact (Astra 2026-11-20, finding 7): loop R = 2 x 2.0 x 0.15 = 0.6, X = 2 x 0.054 x 0.15 = 0.0162.
        # IR = 9.6, IX = 0.2592. a = 9.6 x 0.85 + 0.2592 x 0.5268 = 8.2966. b = 0.2592 x 0.85 - 9.6 x 0.5268 = -4.837.
        # V load = sqrt(120^2 - 4.837^2) - 8.2966 = 119.902 - 8.2966 = 111.606. VD = 8.39 V, 6.99%, over 3.
        self.assertAlmostEqual(volts_of(r), 8.39, places=2)
        self.assertTrue(any(st.result == "8.30 V" for st in r.steps))  # the book's figure stays on the worksheet
        self.assertEqual(r.answer["meets target"], "no")
        self.assertFalse(r.checks[0].passed)
        self.assertTrue(any("3 percent" in w for w in r.warnings))  # default target said out loud

    def test_missing_input_asks_instead_of_guessing(self):
        inputs = dict(BASE)
        del inputs["length_ft"]
        with self.assertRaises(ValueError):
            ohmni_calc.run("voltage-drop", inputs)

    def test_picture_carries_the_drop(self):
        r = ohmni_calc.run("voltage-drop", BASE)
        self.assertTrue(r.figure_svg.startswith("<svg"))
        self.assertIn("8.19 V", r.figure_svg)
        self.assertIn("471.8 V", r.figure_svg)

    def test_two_sets_halve_the_drop_and_default_pf_is_said(self):
        inputs = dict(BASE, sets=2)
        del inputs["power_factor"]
        r = ohmni_calc.run("voltage-drop", inputs)
        # Reworked in the fourth review: no power factor now means the worst one for this wire, not 0.85.
        # 3/0 Cu in steel, R 0.079, X 0.052. Zeff = sqrt(0.079^2 + 0.052^2) = sqrt(0.006241 + 0.002704)
        # = sqrt(0.008945) = 0.094578. Worst PF = 0.079 / 0.094578 = 0.8353.
        # VD = 1.732 x 200 x 250 / 1000 x 0.094578 / 2 = 86.6025 x 0.094578 / 2 = 4.0955 = 4.10 V.
        # (At 0.85 it was 8.19 / 2 = 4.09 V; the worst case is a hair more.)
        self.assertAlmostEqual(volts_of(r), 4.10, places=2)
        self.assertTrue(any("0.835" in w and "most drop" in w for w in r.warnings))

    def test_smallest_size_for_the_target(self):
        r = ohmni_calc.run("voltage-drop", BASE)
        # By hand, #1 Cu in steel: R 0.16, X 0.057. Zeff = 0.136 + 0.03003 = 0.16603.
        # VD = 86.6 x 0.16603 = 14.38 V = 2.996%, under 3. #2 (R 0.20): Zeff 0.19903, 17.24 V = 3.59%, over.
        self.assertEqual(r.answer["smallest copper for the drop alone"], "#1")
        # And the catch: #1 is a #14 through #1 size, so with the lugs not said it is read at 60 C, 110 A (round five
        # prints the column each size is read at), short of 200 A, so it warns about ampacity.
        self.assertTrue(any("110 A at 60C" in w for w in r.warnings))
        # The size to actually look at carries the 200 A too: 3/0 copper is 200 A at 75 C, 2/0 is 175 A.
        # The line says what it is: plain ampacity, before the 125 percent and before derating.
        line = r.answer["smallest copper for the drop and the amps"]
        self.assertTrue(line.startswith("3/0 at 75C: plain ampacity for 200 A"))
        self.assertIn("before the 125 percent", line)
        self.assertIn("wire-derating", line)

    def test_ampacity_column_follows_the_terminals(self):
        # Review F04. 45 A at 208 V three-phase, 40 ft, #8 Cu in steel, PF 0.85.
        # Drop: R 0.78, X 0.065. Zeff = 0.78 x 0.85 + 0.065 x 0.5268 = 0.663 + 0.03424 = 0.69724.
        # Book: VD = 1.732 x 45 x 40 / 1000 x 0.69724 = 2.17 V. Exact: per phase IR = 45 x 0.0312 = 1.404,
        # IX = 45 x 0.0026 = 0.117, a = 1.25504, b = -0.64018, b^2 / (2 x 120.089) = 0.0017, so 1.25675 x 1.732
        # = 2.18 V, 1.05%. Under 3: the drop is fine.
        # 45 A is 100 A or under and no 75 C marking was given. #8 Cu 60C = 40 A, under 45; 75C = 50 A, over.
        # Astra finding 5: that is MARGINAL, read the lugs, not FAIL. Sizes are still picked at 60 C: #6 (55 A).
        case = {"system": "3ph", "volts": 208, "amps": 45, "power_factor": 0.85, "length_ft": 40, "material": "cu",
                "size": "8", "conduit": "steel"}
        r = ohmni_calc.run("voltage-drop", case)
        self.assertAlmostEqual(volts_of(r), 2.18, places=2)
        self.assertEqual(r.answer["meets target"], "yes")
        self.assertTrue(r.answer["carries the amps"].startswith("MARGINAL, #8 Cu is 50 A at 75C and 40 A at 60C"))
        self.assertIn("MARGINAL", r.figure_svg)
        # Said not marked 75 C: then it fails outright.
        r = ohmni_calc.run("voltage-drop", dict(case, terminals_marked_75c="no"))
        self.assertTrue(r.answer["carries the amps"].startswith("no, #8 Cu is 40 A at 60C"))
        r = ohmni_calc.run("voltage-drop", case)
        self.assertTrue(r.answer["smallest copper for the drop and the amps"].startswith("#6 at 60C"))
        self.assertNotIn("PASS", r.figure_svg)
        # Marked 75 C: #8 Cu 75C = 50 A carries 45 A, and #8 is the answer.
        r = ohmni_calc.run("voltage-drop", dict(case, terminals_marked_75c="yes"))
        self.assertTrue(r.answer["carries the amps"].startswith("yes"))
        self.assertTrue(r.answer["smallest copper for the drop and the amps"].startswith("#8 at 75C"))
        self.assertTrue(all(c.passed for c in r.checks))

    def test_his_wire_that_cannot_carry_the_amps_fails_even_when_the_drop_is_fine(self):
        # #10 Cu, 100 A, 480 V three-phase, 10 ft, steel, PF 0.85. R 1.2, X 0.063.
        # Zeff = 1.2 x 0.85 + 0.063 x 0.5268 = 1.02 + 0.03319 = 1.05319. VD = 1.732 x 100 x 10 / 1000 x 1.05319
        # = 1.73205 x 1.05319 = 1.82 V by the book. Exact: a = 1.05319, b = 0.0536 - 0.6322 = -0.5786,
        # b^2 / (2 x 277.13) = 0.0006, so 1.05379 x 1.73205 = 1.83 V, 0.38%.
        # 100 A is 100 A or under: 60 C. #10 Cu 60C = 30 A, and 75C = 35 A: FAIL either way.
        r = ohmni_calc.run("voltage-drop", {"system": "3ph", "volts": 480, "amps": 100, "power_factor": 0.85,
                                            "length_ft": 10, "material": "cu", "size": "10", "conduit": "steel"})
        self.assertAlmostEqual(volts_of(r), 1.83, places=2)
        self.assertEqual(r.answer["meets target"], "yes")
        amp = [c for c in r.checks if "carries" in c.name][0]
        self.assertFalse(amp.passed)
        self.assertIn("The drop is fine, but this wire cannot carry the load", amp.detail)
        self.assertIn("FAIL", r.figure_svg)
        self.assertNotIn("PASS", r.figure_svg)

    def test_parallel_sets_are_1_0_and_larger(self):
        # Review F04. 100 A at 480 V, 50 ft, two sets of #4 Cu in steel. #4 in parallel fails the check.
        # Never suggest a size under 1/0 in parallel: drop alone with 2 sets starts at 1/0, and 1/0 at 60 C is
        # 125 x 2 = 250 A, over 100. So 1/0 for both copper and aluminum (1/0 Al 60C = 100 x 2 = 200 A).
        r = ohmni_calc.run("voltage-drop", {"system": "3ph", "volts": 480, "amps": 100, "power_factor": 0.85,
                                            "length_ft": 50, "material": "cu", "size": "4", "conduit": "steel",
                                            "sets": 2})
        par = [c for c in r.checks if c.name.startswith("Parallel sets")][0]
        self.assertFalse(par.passed)
        self.assertEqual(r.answer["smallest copper for the drop alone"], "1/0")
        self.assertTrue(r.answer["smallest copper for the drop and the amps"].startswith("1/0 at 60C"))
        self.assertTrue(r.answer["smallest aluminum for the drop and the amps"].startswith("1/0 at 60C"))
        self.assertNotIn("PASS", r.figure_svg)

    def test_no_power_factor_uses_the_worst_one(self):
        # Review F10. #12 Cu in PVC, 120 V, 16 A, 60 ft.
        # At unity: 2 x 16 x 0.06 x 2.0 = 3.84 V, 3.84 / 120 = 3.20%. Over 3: FAIL, #10 for the drop
        # (#10: 1.92 x 1.2 = 2.30 V, 1.92%).
        # No PF given: Zeff = sqrt(2.0^2 + 0.054^2) = sqrt(4.002916) = 2.000729, 1.92 x 2.000729 = 3.84 V, 3.20%.
        # It used to take 0.85: 1.92 x 1.72845 = 3.32 V, 2.77%, a pass.
        # Astra finding 4: with no power factor the drop is a range over 0.20 to 1 lagging, everything the
        # calculator takes as a power factor (coordinator ruling, second read). At 0.20: a = 3.84 x 0.2 + 0.10368 x
        # 0.9798 = 0.870, b = 0.0207 - 3.762 = -3.742, b^2 / 240 = 0.058, so 0.93 V, 0.77%. 0.77 to 3.20 straddles
        # 3: MARGINAL, give the power factor. Never a clean pass, and never a FAIL on the worst guess.
        case = {"system": "1ph", "volts": 120, "amps": 16, "length_ft": 60, "material": "cu", "size": "12",
                "conduit": "pvc", "target_percent": 3}
        r = ohmni_calc.run("voltage-drop", dict(case, power_factor=1))
        self.assertEqual(r.answer["voltage drop"], "3.84 V (3.20%)")
        self.assertEqual(r.answer["meets target"], "no")
        self.assertEqual(r.answer["smallest copper for the drop alone"], "#10")
        r = ohmni_calc.run("voltage-drop", case)
        self.assertTrue(r.answer["voltage drop"].startswith("3.84 V (3.20%) at the worst power factor"))
        self.assertIn("0.93 V (0.77%) at power factor 0.20", r.answer["voltage drop"])
        self.assertTrue(r.answer["meets target"].startswith("MARGINAL, give the power factor"))
        self.assertEqual(r.answer["smallest copper for the drop alone"], "#10")
        # Second read, new item 3: 150 ft, no PF. IR = 9.6, IX = 0.2592. Unity: 9.60 V, 8.00%. At 0.20:
        # a = 9.6 x 0.2 + 0.2592 x 0.9798 = 2.1740, b = 0.0518 - 9.4061 = -9.3543,
        # 120 - sqrt(14400 - 87.50) = 0.3652, so 2.54 V, 2.12%. Under 3 at 0.20: MARGINAL, not FAIL.
        # Given 0.85 it fails: a = 8.16 + 0.1365 = 8.297, b^2 / 240 = 0.098, 8.39 V, 6.99%.
        r = ohmni_calc.run("voltage-drop", dict(case, length_ft=150))
        self.assertTrue(r.answer["voltage drop"].startswith("9.60 V (8.00%)"))
        self.assertIn("2.54 V (2.12%) at power factor 0.20", r.answer["voltage drop"])
        self.assertTrue(r.answer["meets target"].startswith("MARGINAL, give the power factor"))
        self.assertIn("heater or incandescent load is 1", r.answer["meets target"])
        self.assertEqual(ohmni_calc.run("voltage-drop", dict(case, length_ft=150, power_factor=0.85))
                         .answer["meets target"], "no")
        self.assertTrue(any("most drop" in st.label for st in r.steps))
        for bad in ("85%", 85, "85"):
            with self.assertRaises(ValueError) as cm:
                ohmni_calc.run("voltage-drop", dict(case, power_factor=bad))
            self.assertIn("give 0.85", str(cm.exception))

    def test_mc_tray_and_burial_run_in_the_steel_column(self):
        # Review F10. 277 V single-phase, 16 A, 150 ft, #10 Cu in MC, no power factor.
        # Steel column for #10 Cu: R 1.2, X 0.063. Zeff = sqrt(1.2^2 + 0.063^2) = sqrt(1.44 + 0.003969)
        # = sqrt(1.443969) = 1.201653. VD = 2 x 16 x 150 / 1000 x 1.201653 = 4.8 x 1.201653 = 5.77 V.
        # 5.77 / 277 = 2.08%. 277 - 5.77 = 271.2 V. Same as the run in steel pipe. The exact worst is the same to the
        # hundredth: the b term is 0 at the worst power factor, 0.9986.
        # Aluminum conduit left this list (Astra finding 3): it has its own column, tested below.
        case = {"system": "1ph", "volts": 277, "amps": 16, "length_ft": 150, "material": "cu", "size": "10"}
        steel = ohmni_calc.run("voltage-drop", dict(case, conduit="steel"))
        for said in ("MC", "mc cable", "AC", "cable tray", "direct burial", "free air"):
            r = ohmni_calc.run("voltage-drop", dict(case, conduit=said))
            self.assertTrue(r.answer["voltage drop"].startswith("5.77 V (2.08%)"), said)
            self.assertEqual(r.answer["voltage drop"], steel.answer["voltage drop"])
            self.assertIn("steel column", r.answer["raceway"])
            self.assertTrue(any("steel column" in st.label or "steel column" in st.result for st in r.steps))
            self.assertIn("steel column", r.figure_svg)
        # A word that is no raceway at all is still a question, never a guess.
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("voltage-drop", dict(case, conduit="pcv"))
        self.assertIn("Ask the user", str(cm.exception))
        # PVC in its own words still reads the PVC column: R 1.2, X 0.050 for #10 Cu, less drop than steel.
        r = ohmni_calc.run("voltage-drop", dict(case, conduit="schedule 40 PVC"))
        self.assertNotIn("raceway", r.answer)

    def test_round_trip_length_is_halved_by_the_calculator(self):
        # Review F10. The first hand case given as 500 ft out and back: 500 / 2 = 250 ft one way, 8.19 V again.
        inputs = dict(BASE)
        del inputs["length_ft"]
        r = ohmni_calc.run("voltage-drop", dict(inputs, length_round_trip_ft=500, system="three-phase"))
        self.assertAlmostEqual(volts_of(r), 8.19, places=2)
        self.assertTrue(any(st.label.startswith("One-way length from the round trip") for st in r.steps))
        # Both given and they agree: fine. Both given and they disagree: a question.
        r = ohmni_calc.run("voltage-drop", dict(BASE, length_round_trip_ft=500))
        self.assertAlmostEqual(volts_of(r), 8.19, places=2)
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("voltage-drop", dict(BASE, length_round_trip_ft=250))
        self.assertIn("do not agree", str(cm.exception))
        # Neither: the missing message names both ways to give it.
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("voltage-drop", inputs)
        self.assertIn("length_round_trip_ft", str(cm.exception))

    def test_slips_are_refused_with_the_reason(self):
        for bad, word in ((dict(BASE, volts=277), "line to line"), (dict(BASE, length_ft=60000), "one way"),
                          (dict(BASE, target_percent=0.03), "3 for 3 percent"), (dict(BASE, material="steel"), "")):
            with self.assertRaises(ValueError) as cm:
                ohmni_calc.run("voltage-drop", bad)
            self.assertIn(word, str(cm.exception))
        # Units that match the key are read: "250 ft" is 250, same 8.19 V as the first case.
        r = ohmni_calc.run("voltage-drop", dict(BASE, length_ft="250 ft", amps="200 A"))
        self.assertAlmostEqual(volts_of(r), 8.19, places=2)


class AstraOutsideReview(unittest.TestCase):
    """GPT-6 Astra's outside review, 2026-11-20. One test per finding, on Astra's own inputs."""

    def run_vd(self, case):
        r = ohmni_calc.run("voltage-drop", case)
        for k, v in r.answer.items():   # no answer value prints a Python list, dict, or None
            self.assertIsInstance(v, str, k)
            for bad in ("None", "[", "{"):
                self.assertNotIn(bad, v, k)
        return r

    def test_f1_nm_b_is_held_to_60c_whatever_the_terminals(self):
        # #6 Cu NM-B, 60 A, 240 V two-wire, 50 ft, terminals marked 75 C, PF 1. NM has no column: steel.
        # Loop R = 2 x 0.49 x 0.05 = 0.049, X = 2 x 0.064 x 0.05 = 0.0064. IR = 2.94, IX = 0.384.
        # Exact: 2.94 + 0.384^2 / 480 = 2.9403 V, 1.23%. Drop passes.
        # Ampacity: NM is 60 C (believed 334.80): #6 Cu 60C = 55 A, under 60 A: FAIL, whatever the lugs say.
        # It used to read 65 A at 75 C and pass.
        case = {"system": "1ph", "volts": 240, "amps": 60, "length_ft": 50, "material": "cu", "size": "6",
                "conduit": "NM-B cable", "terminals_marked_75c": "yes", "power_factor": 1, "neutral_loads": "no"}
        r = self.run_vd(case)
        self.assertEqual(r.answer["voltage drop"], "2.94 V (1.23%)")
        self.assertTrue(r.answer["carries the amps"].startswith("no, #6 Cu is 55 A at 60C"))
        self.assertTrue(r.answer["smallest copper for the drop and the amps"].startswith("#4 at 60C"))
        self.assertIn("FAIL", r.figure_svg)
        self.assertNotIn("PASS", r.figure_svg)
        for said in ("Romex", "NM", "nmb", "UF-B", "uf cable"):
            self.assertIn("NM or UF", self.run_vd(dict(case, conduit=said)).answer["raceway"], said)
        # "cable" alone is a question: NM and MC carry different amps.
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("voltage-drop", dict(case, conduit="cable"))
        self.assertIn("NM-B", str(cm.exception))

    def test_f2_120_240_three_wire_works_the_heavy_leg(self):
        # 80 A all on one leg, 0 on the other, #3 Cu in PVC, full-size #3 neutral, 150 ft, PF 1.
        # R = 0.25 x 0.15 = 0.0375, X = 0.047 x 0.15 = 0.00705 per conductor.
        # Leg out 80 A, neutral back 80 - 0 = 80 A: IR = (80 + 80) x 0.0375 = 6.0, IX = 160 x 0.00705 = 1.128.
        # Exact: 6.0 + 1.128^2 / 240 = 6.0053 = 6.01 V against 120 = 5.00%. Over 3: FAIL. It used to say 2.50%.
        case = {"system": "120/240 3-wire", "volts": 240, "leg_a_amps": 80, "leg_b_amps": 0, "neutral_size": "3",
                "length_ft": 150, "material": "cu", "size": "3", "conduit": "pvc", "power_factor": 1}
        r = self.run_vd(case)
        self.assertEqual(r.answer["voltage drop"], "6.01 V (5.00%) on the worse 120 V leg")
        self.assertEqual(r.answer["meets target"], "no")
        for said in ("120/240", "split phase", "single phase 3 wire", "120/240V 3-wire"):
            self.assertEqual(self.run_vd(dict(case, system=said)).answer["meets target"], "no", said)
        # Said as single-phase 240 with 120 V loads on a neutral: the same run.
        same = dict(case, system="single phase", neutral_loads="yes")
        self.assertEqual(self.run_vd(same).answer["voltage drop"], r.answer["voltage drop"])
        # Balanced 40 and 40: the neutral carries 0. IR = 40 x 0.0375 = 1.5, IX = 0.282: 1.50 V, 1.25%.
        bal = self.run_vd(dict(case, leg_a_amps=40, leg_b_amps=40))
        self.assertTrue(bal.answer["voltage drop"].startswith("1.50 V (1.25%)"))
        # Single-phase 240 with nothing said about the neutral is a question, never a guess.
        plain = {"system": "single phase", "volts": 240, "amps": 80, "length_ft": 150, "material": "cu",
                 "size": "3", "conduit": "pvc", "power_factor": 1}
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("voltage-drop", plain)
        self.assertIn("neutral_loads", str(cm.exception))
        # 240 V only: IR = 2 x 80 x 0.0375 = 6.0, IX = 1.128, 6.0 + 1.128^2 / 480 = 6.00 V against 240 = 2.50%.
        two = self.run_vd(dict(plain, neutral_loads="no"))
        self.assertEqual(two.answer["voltage drop"], "6.00 V (2.50%)")
        self.assertEqual(two.answer["meets target"], "yes")

    def test_f3_aluminum_conduit_is_not_run_as_steel(self):
        # 350 A, 480 V, 800 ft, 500 Cu, PF 1. Per phase Vs = 277.128.
        # Least it can be, PVC column: R 0.027 x 0.8 = 0.0216, X 0.039 x 0.8 = 0.0312. IR = 7.56, IX = 10.92.
        # sqrt(76800 - 119.25) = 276.913, V load 269.353, 7.775 x 1.732 = 13.47 V, 2.81%. Under 3, but the
        # aluminum conduit R is not in the pack: MARGINAL, read it from Table 9.
        case = {"system": "3ph", "volts": 480, "amps": 350, "length_ft": 800, "material": "cu", "size": "500",
                "conduit": "aluminum conduit", "power_factor": 1}
        r = self.run_vd(case)
        self.assertTrue(r.answer["voltage drop"].startswith("at least 13.47 V (2.81%)"))
        self.assertTrue(r.answer["meets target"].startswith("MARGINAL, read R for 500 kcmil Cu"))
        self.assertIn("aluminum_conduit_r", r.answer["meets target"])
        self.assertIn("MARGINAL", r.figure_svg)
        self.assertNotIn("PASS", r.figure_svg)
        # With Astra's 0.032 read off the book: IR = 350 x 0.0256 = 8.96, IX = 10.92 (PVC reactance).
        # V load = 276.913 - 8.96 = 267.953, 9.175 x 1.732 = 15.89 V, 3.31%. FAIL.
        r = self.run_vd(dict(case, aluminum_conduit_r=0.032))
        self.assertEqual(r.answer["voltage drop"], "15.89 V (3.31%)")
        self.assertEqual(r.answer["meets target"], "no")
        # A figure under the PVC column only moves the answer the unsafe way: PVC is used. A slip is refused.
        self.assertTrue(self.run_vd(dict(case, aluminum_conduit_r=0.02)).answer["voltage drop"].startswith("13.47 V"))
        with self.assertRaises(ValueError):
            ohmni_calc.run("voltage-drop", dict(case, aluminum_conduit_r=0.32))
        with self.assertRaises(ValueError):
            ohmni_calc.run("voltage-drop", dict(case, conduit="steel", aluminum_conduit_r=0.032))

    def test_f4_unknown_power_factor_is_a_range(self):
        # 300 A, 480 V, 550 ft, 500 Cu in steel, no PF. Unity: R 0.029 x 0.55 = 0.01595, X 0.048 x 0.55 = 0.0264.
        # IR = 4.785, IX = 7.92. sqrt(76800 - 62.73) = 277.015, V load 272.230, 4.898 x 1.732 = 8.48 V, 1.77%.
        # Worst (PF 0.52): book 1.732 x 300 x 0.55 x 0.05608 = 16.03 V, 3.34%. Straddles 3: MARGINAL.
        case = {"system": "3ph", "volts": 480, "amps": 300, "length_ft": 550, "material": "cu", "size": "500",
                "conduit": "steel"}
        r = self.run_vd(case)
        self.assertTrue(r.answer["voltage drop"].startswith("16.03 V (3.34%) at the worst power factor"))
        self.assertIn("8.48 V (1.77%) at unity", r.answer["voltage drop"])
        self.assertTrue(r.answer["meets target"].startswith("MARGINAL, give the power factor"))
        self.assertEqual(r.checks[0].state, "marginal")
        self.assertIn("MARGINAL", r.figure_svg)
        self.assertEqual(self.run_vd(dict(case, power_factor=1)).answer["meets target"], "yes")
        # 1000 ft: unity is 8.48 x 1000 / 550 = about 15.4 V, 3.2%, over 3 at the best end: FAIL.
        self.assertEqual(self.run_vd(dict(case, length_ft=1000)).answer["meets target"], "no")

    def test_f5_unknown_terminals_read_the_lugs(self):
        # 45 A, #8 Cu, no marking, no PF. 60C = 40 A fails, 75C = 50 A carries: MARGINAL, read the lugs.
        r = self.run_vd({"system": "3ph", "volts": 208, "amps": 45, "length_ft": 40, "material": "cu", "size": "8",
                         "conduit": "steel"})
        amp = [c for c in r.checks if "carries" in c.name][0]
        self.assertEqual(amp.state, "marginal")
        self.assertIn("terminals_marked_75c", amp.detail)
        self.assertTrue(any("load amps decide the 100 A line" in st.formula for st in r.steps))

    def test_f6_small_conductor_limit(self):
        # 24 A on #12 Cu, 75 C lugs. #12 Cu 75C = 25 A carries it, but #12 Cu may be protected at 20 A
        # (believed 240.4(D)): MARGINAL unless a 240.4(G) circuit. The size it takes is #10 (30 A limit).
        case = {"system": "1ph", "volts": 120, "amps": 24, "length_ft": 20, "material": "cu", "size": "12",
                "conduit": "pvc", "terminals_marked_75c": "75C"}
        r = self.run_vd(case)
        self.assertTrue(r.answer["carries the amps"].startswith("MARGINAL"))
        self.assertIn("240.4(G)", r.answer["carries the amps"])
        self.assertTrue(r.answer["smallest copper for the drop and the amps"].startswith("#10 at 75C"))
        self.assertNotIn("PASS", r.figure_svg)
        # 20 A on #12 is a clean pass on the wire.
        r = self.run_vd(dict(case, amps=20, power_factor=1))
        self.assertTrue(r.answer["carries the amps"].startswith("yes"))
        self.assertIn("PASS", r.figure_svg)

    def test_f7_exact_drop_not_the_approximation(self):
        # 350 A, 208 V, 350 ft, 500 Cu in steel, PF 1. Vs = 120.089. R 0.029 x 0.35 = 0.01015, X 0.048 x 0.35
        # = 0.0168. IR = 3.5525, IX = 5.88. sqrt(14421.33 - 34.57) = 119.945, V load 116.392, 3.697 x 1.732
        # = 6.40 V, 3.08%: over 3, FAIL. The book's short method gives 6.15 V, 2.96%, and stays on the worksheet.
        r = self.run_vd({"system": "3ph", "volts": 208, "amps": 350, "length_ft": 350, "material": "cu",
                         "size": "500", "conduit": "steel", "power_factor": 1})
        self.assertEqual(r.answer["voltage drop"], "6.40 V (3.08%)")
        self.assertEqual(r.answer["meets target"], "no")
        self.assertTrue(any(st.result == "6.15 V" and "short method" in st.label for st in r.steps))

    def test_f8_six_inches_is_a_run(self):
        # 6 in = 0.5 ft. Loop R = 2 x 2.0 x 0.0005 = 0.002, 16 A x 0.002 = 0.03 V.
        # Second read, new item 5: down to 1 inch runs. 1 in = 0.08333 ft: 2 x 2.0 x 0.00008333 x 16 = 0.0053 V.
        case = {"system": "1ph", "volts": 120, "amps": 16, "length_ft": "6 in", "material": "cu", "size": "12",
                "conduit": "pvc"}
        r = self.run_vd(case)
        self.assertTrue(r.answer["voltage drop"].startswith("0.03 V (0.03%)"))
        self.assertEqual(r.answer["meets target"], "yes")
        for short in ("4 in", "1 in"):
            self.assertEqual(self.run_vd(dict(case, length_ft=short)).answer["meets target"], "yes", short)
        self.assertTrue(self.run_vd(dict(case, length_ft="1 in", power_factor=1)).answer["voltage drop"]
                        .startswith("0.01 V (0.00%)"))
        # Short check: any length over zero runs. 0.5 in = 0.041667 ft: 2 x 2.0 x 0.000041667 x 16 = 0.0027 V.
        r = self.run_vd(dict(case, length_ft="0.5 in", power_factor=1))
        self.assertTrue(r.answer["voltage drop"].startswith("0.00 V (0.00%)"))
        self.assertEqual(r.answer["meets target"], "yes")
        for bad in (0, "0 in", -1):
            with self.assertRaises(ValueError):
                ohmni_calc.run("voltage-drop", dict(case, length_ft=bad))


class AstraSecondRead(unittest.TestCase):
    """GPT-6 Astra's confirming read of voltage-drop, 2026-11-20. One test per new item."""

    SPLIT = {"system": "120/240 3-wire", "volts": 240, "leg_a_amps": 80, "leg_b_amps": 80, "neutral_size": "3",
             "length_ft": 150, "material": "cu", "size": "3", "conduit": "pvc"}

    def test_n1_legs_at_different_power_factors(self):
        # #3 Cu in PVC, 150 ft: Z per conductor = (0.25 + j0.047) x 0.15 = 0.0375 + j0.00705 ohm.
        # Legs 80 A at 1.0 and 80 A at 0.50, each current lagging its own load volts. Worked as phasors,
        # V load = Vs - I leg x Z - I neutral x Z, until it settles: the load volts swing about 4 degrees apart, so
        # the angle between leg A and the reverse of leg B is 56.0, not 60: neutral = 2 x 80 x sin(28.0) = 75.17 A.
        # Leg A, at unity, drops 3.90 V, 3.25% of 120. Over 3: FAIL. As built it was 2.54% with no neutral current.
        r = ohmni_calc.run("voltage-drop", dict(self.SPLIT, leg_a_power_factor=1, leg_b_power_factor=0.5))
        self.assertEqual(r.answer["voltage drop"], "3.90 V (3.25%) on the worse 120 V leg")
        self.assertEqual(r.answer["meets target"], "no")
        self.assertTrue(any(st.label == "Neutral current" and st.result == "75.2 A" for st in r.steps))
        # Neither given: each leg ranges over 0.20 to 1 on its own. Both at 0.20: 0.99%; leg A near 1 and leg B at
        # 0.20: 4.00%. Straddles 3: MARGINAL, asking for each leg's power factor. Never the old clean pass.
        r = ohmni_calc.run("voltage-drop", self.SPLIT)
        self.assertTrue(r.answer["meets target"].startswith("MARGINAL, give each leg's power factor"))
        self.assertIn("leg_b_power_factor", r.answer["meets target"])
        self.assertIn("MARGINAL", r.figure_svg)
        self.assertNotIn("PASS", r.figure_svg)
        # Both legs at 1.0: the neutral carries 0 and each leg drops 80 x 0.0375 = 3.0 V plus a hair: 2.50%.
        r = ohmni_calc.run("voltage-drop", dict(self.SPLIT, power_factor=1))
        self.assertTrue(r.answer["voltage drop"].startswith("3.0"))
        self.assertEqual(r.answer["meets target"], "yes")
        with self.assertRaises(ValueError):
            ohmni_calc.run("voltage-drop", dict(self.SPLIT, power_factor=1, leg_a_power_factor=0.9))

    def test_n2_reduced_neutral_reads_the_lugs(self):
        # 45 A on one leg, 0 on the other, #8 Cu neutral: the neutral carries 45 A. #8 Cu is 40 A at 60 C and
        # 50 A at 75 C. Terminals not said: MARGINAL, read the lugs. It was FAIL.
        case = {"system": "120/240 3-wire", "volts": 240, "leg_a_amps": 45, "leg_b_amps": 0, "neutral_size": "8",
                "length_ft": 20, "material": "cu", "size": "3", "conduit": "pvc", "power_factor": 1}
        r = ohmni_calc.run("voltage-drop", case)
        neu = [c for c in r.checks if "neutral" in c.name][0]
        self.assertEqual(neu.state, "marginal")
        self.assertIn("terminals_marked_75c", neu.detail)
        r = ohmni_calc.run("voltage-drop", dict(case, terminals_marked_75c="yes"))
        self.assertEqual([c for c in r.checks if "neutral" in c.name][0].state, "pass")
        r = ohmni_calc.run("voltage-drop", dict(case, terminals_marked_75c="no"))
        self.assertEqual([c for c in r.checks if "neutral" in c.name][0].state, "fail")

    def test_n4_aluminum_conduit_neutral_is_asked_for(self):
        # #3 phase with its R given, #6 neutral without: no top end, and the answer names the missing input.
        # Least, PVC for the neutral: it was an internal error.
        case = {"system": "120/240 3-wire", "volts": 240, "leg_a_amps": 50, "leg_b_amps": 30, "neutral_size": "6",
                "length_ft": 100, "material": "cu", "size": "3", "conduit": "aluminum conduit", "power_factor": 1,
                "aluminum_conduit_r": 0.26}
        r = ohmni_calc.run("voltage-drop", case)
        self.assertTrue(r.answer["meets target"].startswith("MARGINAL, read R for the #6 neutral as "
                                                            "aluminum_conduit_r_neutral"))
        self.assertTrue(r.answer["voltage drop"].startswith("at least"))
        # With it: #3 R 0.26, #6 R 0.49 (PVC floor 0.49), both at unity: leg A 50 A out, neutral 20 A back.
        # 50 x 0.026 + 20 x 0.049 = 1.30 + 0.98 = 2.28 V plus a hair, 1.90%. Under 3: yes.
        r = ohmni_calc.run("voltage-drop", dict(case, aluminum_conduit_r_neutral=0.49))
        self.assertTrue(r.answer["voltage drop"].startswith("2.28 V (1.90%)"))
        self.assertEqual(r.answer["meets target"], "yes")


class Chicago(unittest.TestCase):
    """The City of Chicago's amendments (Title 14E). Each rule on a Chicago run and the same input off it."""

    FEEDER = {"system": "3ph", "volts": 480, "amps": 200, "power_factor": 0.85, "length_ft": 450, "material": "cu",
              "size": "3/0", "conduit": "emt", "target_percent": 5}
    BRANCH = {"system": "1ph", "volts": 120, "amps": 16, "length_ft": 50, "material": "cu", "size": "12",
              "power_factor": 1}

    def chi(self, case):
        return ohmni_calc.run("voltage-drop", dict(case, jurisdiction="chicago"))

    def test_three_percent_is_code(self):
        # 3/0 Cu in EMT, 450 ft, 200 A at 0.85. Per phase R = 0.079 x 0.45 = 0.03555, X = 0.052 x 0.45 = 0.0234.
        # IR = 7.11, IX = 4.68. a = 7.11 x 0.85 + 4.68 x 0.5268 = 8.509, b = 0.2325 (b^2 term 0.0001).
        # 8.509 x 1.732 = 14.74 V, 3.07%. Under their 5 percent target, over Chicago's 3: FAIL in Chicago only.
        off = ohmni_calc.run("voltage-drop", self.FEEDER)
        self.assertEqual(off.answer["voltage drop"], "14.74 V (3.07%)")
        self.assertTrue(all(c.passed for c in off.checks))
        self.assertFalse(any("Chicago" in k or "Chicago" in v for k, v in off.answer.items()))
        r = self.chi(self.FEEDER)
        self.assertEqual(r.answer["meets target"], "yes")          # their own target still stands
        lim = [c for c in r.checks if c.name == "Chicago voltage drop limit"][0]
        self.assertFalse(lim.passed)
        self.assertIn("215.2(A)(1)(b) as amended", lim.detail)
        self.assertTrue(r.answer["Chicago voltage drop limit"].startswith("no"))
        self.assertIn("chicago_voltage_drop", r.tables_used)
        self.assertIn("FAIL", r.figure_svg)
        # Sizes are picked at Chicago's 3. Off: their 5 percent. 1/0 (R 0.12, X 0.055): Zeff 0.102 + 0.029 = 0.131,
        # 1.732 x 200 x 0.45 x 0.131 = 20.4 V, 4.25%, under 5; #1 (R 0.16) is 5.4%, over. In Chicago 3/0 is 3.07%,
        # over 3, so 4/0 (R 0.063: Zeff 0.0536 + 0.0269 = 0.0805, 12.5 V, 2.6%).
        self.assertEqual(off.answer["smallest copper for the drop alone"], "1/0")
        self.assertEqual(r.answer["smallest copper for the drop alone"], "4/0")
        # 400 ft: 14.74 x 400 / 450 = 13.10 V, 2.73%: under 3, a pass in Chicago too.
        self.assertTrue([c for c in self.chi(dict(self.FEEDER, length_ft=400)).checks
                         if c.name == "Chicago voltage drop limit"][0].passed)

    def test_chicago_voltage_drop_scope_ends_at_600_volts(self):
        boundary = self.chi(dict(self.FEEDER, volts=600, upstream_drop_percent=1))
        self.assertIn("chicago_voltage_drop", boundary.tables_used)
        self.assertIn("Chicago voltage drop limit", boundary.answer)

        case = dict(self.FEEDER, volts=690, length_ft=650)
        reference = ohmni_calc.run("voltage-drop", case)
        result = self.chi(dict(case, upstream_drop_percent=1))
        self.assertEqual(result.answer["voltage drop"], reference.answer["voltage drop"])
        self.assertEqual(result.answer["smallest copper for the drop alone"],
                         reference.answer["smallest copper for the drop alone"])
        self.assertEqual(result.answer["meets target"], "yes")
        self.assertNotIn("chicago_voltage_drop", result.tables_used)
        self.assertNotIn("Chicago voltage drop limit", result.answer)
        self.assertNotIn("Chicago 5 percent total", result.answer)
        scope = next(check for check in result.checks if check.name == "Chicago voltage drop scope")
        self.assertEqual(scope.state, "hold")
        self.assertIn("600 V or less", scope.detail)

        no_target = dict(case)
        del no_target["target_percent"]
        result = self.chi(no_target)
        self.assertTrue(any("3 percent study target" in warning for warning in result.warnings))

    def test_five_percent_total(self):
        # 400 ft: 2.73%. With 2.5% already on the feeder ahead: 2.73 + 2.5 = 5.23%, over 5: FAIL.
        # With 2.0%: 4.73%, under 5: pass. Without it: the answer says the total was not checked.
        case = dict(self.FEEDER, length_ft=400)
        r = self.chi(dict(case, upstream_drop_percent=2.5))
        tot = [c for c in r.checks if c.name.startswith("Chicago 5 percent total")][0]
        self.assertFalse(tot.passed)
        self.assertIn("5.23%", tot.detail)
        # 2.5% remaining. At 400 ft, 3/0 drops 2.73%, 4/0 drops about 2.32%.
        self.assertEqual(r.answer["smallest copper for the drop alone"], "4/0")
        self.assertTrue(r.answer["smallest copper for the drop and the amps"].startswith("4/0"))
        other = self.chi(dict(case, length_ft=100, upstream_drop_percent=4))
        self.assertTrue(other.answer["Chicago other run"].startswith("no,"))
        self.assertIn("other run over limit", other.answer["smallest copper for the drop alone"])
        self.assertTrue(any(c.state == "fail" and "other run" in c.name for c in other.checks))
        self.assertIn("FAIL", other.figure_svg)
        r = self.chi(dict(case, upstream_drop_percent=2.0))
        self.assertTrue([c for c in r.checks if c.name.startswith("Chicago 5 percent total")][0].passed)
        r = self.chi(case)
        total = next(c for c in r.checks if c.name.startswith("Chicago 5 percent total"))
        self.assertEqual(total.state, "hold")
        self.assertFalse(total.passed)
        self.assertIn("farthest", total.detail)
        self.assertTrue(r.answer["Chicago 5 percent total"].startswith("not checked. Give upstream_drop_percent"))
        with self.assertRaises(ValueError):   # off a Chicago run the input is not read, so it is refused by name
            ohmni_calc.run("voltage-drop", dict(case, upstream_drop_percent=2.0))

    def test_nm_cable(self):
        # #12 Cu NM-B, 16 A, 50 ft, unity: 2 x 16 x 0.05 x 2.0 = 3.20 V, 2.67%. Off Chicago: all pass.
        # In Chicago NM is not allowed except temporary wiring or a knob-and-tube extension: FAIL unless they say so.
        case = dict(self.BRANCH, conduit="NM-B")
        off = ohmni_calc.run("voltage-drop", case)
        self.assertTrue(all(c.passed for c in off.checks))
        r = self.chi(case)
        meth = [c for c in r.checks if c.name == "Wiring method in Chicago"][0]
        self.assertFalse(meth.passed)
        self.assertIn("334.10", meth.detail)
        self.assertIn("FAIL", r.figure_svg)
        r = self.chi(dict(case, chicago_nm_use="temporary"))
        self.assertTrue([c for c in r.checks if c.name == "Wiring method in Chicago"][0].passed)
        r = self.chi(dict(case, chicago_nm_use="knob and tube extension"))
        self.assertTrue([c for c in r.checks if c.name == "Wiring method in Chicago"][0].passed)
        with self.assertRaises(ValueError):
            self.chi(dict(case, conduit="NMS cable"))

    def test_uf_cable(self):
        # Same run in UF: 2 x 16 x 0.05 x 2.0 = 3.20 V, 2.67%, all pass off Chicago. Chicago permits UF for four
        # uses (340.10 as amended). Not said: MARGINAL, the question first; other: FAIL; the four: pass, named.
        case = dict(self.BRANCH, conduit="UF-B")
        self.assertTrue(all(c.passed for c in ohmni_calc.run("voltage-drop", case).checks))
        states = {}
        for said in (None, "other", "underground", "single conductor", "pv", "heating cable leads"):
            r = self.chi(dict(case, chicago_uf_use=said) if said else case)
            states[said] = [c for c in r.checks if c.name == "Wiring method in Chicago"][0].state
        self.assertEqual(states, {None: "marginal", "other": "fail", "underground": "pass",
                                  "single conductor": "pass", "pv": "pass", "heating cable leads": "pass"})
        r = self.chi(case)
        self.assertTrue(r.answer["Wiring method in Chicago"].startswith("MARGINAL, which of the four uses"))
        r = self.chi(dict(case, chicago_uf_use="PV"))
        self.assertEqual(r.answer["Wiring method in Chicago"], "yes, UF used for solar PV (690.31), one of the four "
                         "uses Chicago permits (340.10 as amended by Chicago).")
        with self.assertRaises(ValueError):
            self.chi(dict(case, chicago_uf_use="attic"))
        with self.assertRaises(ValueError):   # the old underground yes or no is not read any more
            self.chi(dict(case, underground="yes"))

    def test_methods_chicago_does_not_adopt_fail(self):
        # 2.67% either way. Words Chicago does not adopt FAIL the method check in Chicago and never answer
        # "without change"; off Chicago nothing about Chicago appears.
        for said, art in (("surface nonmetallic raceway", "388"), ("nonmetallic wireway", "378"),
                          ("nonmetallic extension", "382"), ("ENT", "362")):
            case = dict(self.BRANCH, conduit=said)
            off, r = ohmni_calc.run("voltage-drop", case), self.chi(case)
            self.assertFalse(any("Chicago" in k or "Chicago" in str(v) for k, v in off.answer.items()), said)
            meth = [c for c in r.checks if c.name == "Wiring method in Chicago"][0]
            self.assertEqual(meth.state, "fail", said)
            self.assertIn(art, meth.detail)
            self.assertTrue(r.answer["Wiring method in Chicago"].startswith("no, "), said)
            self.assertFalse(any("without change" in str(v) for v in r.answer.values()), said)
        # Words this calculator cannot place off Chicago are read by Chicago first on a Chicago run. They have
        # no column here, so they run in the steel column; the drop is the same 2.67%.
        # Rounds six and seven: LFNC and "smurf tube" (ENT) are accepted off Chicago, as their long names are; the
        # pack's one reader knows them.
        for said, art in (("LFNC", "356"), ("smurf tube", "362")):
            ohmni_calc.run("voltage-drop", dict(self.BRANCH, conduit=said))
            r = self.chi(dict(self.BRANCH, conduit=said))
            meth = [c for c in r.checks if c.name == "Wiring method in Chicago"][0]
            self.assertEqual(meth.state, "fail", said)
            self.assertIn(art, meth.detail)
        with self.assertRaises(ValueError):
            self.chi(dict(self.BRANCH, conduit="SE cable"))

    def test_cable_tray_is_limited(self):
        # Cable tray: limited in Chicago (392.10 as amended), a warning and the limit words, no new check.
        case = dict(self.BRANCH, conduit="cable tray")
        off, r = ohmni_calc.run("voltage-drop", case), self.chi(case)
        self.assertEqual(off.answer["voltage drop"], r.answer["voltage drop"])
        self.assertFalse(any(c.name == "Wiring method in Chicago" for c in r.checks))
        self.assertIn("392.10", r.answer["Wiring method in Chicago"])
        self.assertIn("power cable specifically approved for tray installation", r.answer["Wiring method in Chicago"])

    def test_pvc_is_limited_and_the_verdict_stands(self):
        # PVC in Chicago: a warning and an answer line with the limits, no new check, the same verdicts.
        case = dict(self.BRANCH, conduit="pvc")
        off, r = ohmni_calc.run("voltage-drop", case), self.chi(case)
        self.assertEqual(off.answer["voltage drop"], r.answer["voltage drop"])
        self.assertFalse(any(c.name == "Wiring method in Chicago" for c in r.checks))
        self.assertIn("352.10", r.answer["Wiring method in Chicago"])
        self.assertTrue(any("Chicago limits this wiring method" in w for w in r.warnings))
        self.assertNotIn("Wiring method in Chicago", off.answer)


if __name__ == "__main__":
    unittest.main()
