"""Hand-checked cases for transformer. Run: python3 -m unittest discover -s tests"""
import unittest

import ohmni_calc
from ohmni_calc import tables

BASE = {"kva": 75, "primary_volts": 480, "secondary_volts": 208, "phase": 3, "material": "cu"}


class Transformer(unittest.TestCase):
    def test_75_kva_480_to_208_hand_case(self):
        r = ohmni_calc.run("transformer", BASE)
        # Primary:   75,000 / (480 x 1.732) = 90.21 A
        # Secondary: 75,000 / (208 x 1.732) = 208.18 A
        self.assertEqual(r.answer["full-load amps"], "90.2 A primary, 208.2 A secondary")
        # Way 1: 90.21 x 1.25 = 112.76 A, next standard size up = 125 A
        self.assertEqual(r.answer["primary only (Way 1)"], "125 A")
        # Way 2: primary 90.21 x 2.50 = 225.53 A, largest standard not over it = 225 A
        #        secondary 208.18 x 1.25 = 260.22 A, next standard size up = 300 A
        self.assertEqual(r.answer["primary with secondary (Way 2)"], "225 A max primary, 300 A max secondary")
        # Every device here is over 100 A, so 75 C on 1/0 and up. #1 and smaller is 60 C on any device unless the
        # gear is marked 75 C (110.14(C)(1)(a), terminals for #14 through #1), and the marking was not given.
        # Secondary wire must carry 300 A, no next size up: 300 kcmil Cu 75C = 285 A (short), 350 kcmil = 310 A
        self.assertEqual(r.answer["secondary wire"], "350 kcmil Cu at 75C (310 A)")
        # Primary wire on Way 1, 125 A: #2 Cu 60C = 95 A, next up 100 < 125, no. #1 60C = 110 A, standard, no bump,
        # no. 1/0 at 75C = 150 A >= 125. So 1/0 (it was #2 at 75 C when the size was not read).
        # Primary wire on Way 2: 3/0 is 200 A (a standard rating, no bump), 4/0 is 230 A >= 225 A
        self.assertEqual(r.answer["primary wire"], "1/0 Cu on Way 1, 4/0 Cu on Way 2")
        self.assertTrue(any("#1 and smaller wire on any device" in w and "#2 Cu instead of 1/0 Cu" in w
                            for w in r.warnings))
        # Marked 75 C: #2 Cu at 75C = 115 A, next size up 125 A. So #2 on Way 1.
        r = ohmni_calc.run("transformer", dict(BASE, terminals_marked_75c="yes"))
        self.assertEqual(r.answer["primary wire"], "#2 Cu on Way 1, 4/0 Cu on Way 2")

    def test_300_kcmil_secondary_and_150_a_primary_fail(self):
        r = ohmni_calc.run("transformer", dict(BASE, secondary_conductor_size="300", primary_device_amps=150,
                                               secondary_device_amps=300))
        by = {c.name: c.passed for c in r.checks}
        # 300 kcmil Cu 75C = 285 A < their 300 A device: fail
        self.assertFalse(by["Secondary wire 300 kcmil Cu against your 300 A secondary device"])
        # Device not given: 285 A fails the 300 A ceiling and carries the 225 A light end (next standard up from
        # 208.2 A), so MARGINAL asking for the secondary device. Was a FAIL on the ceiling taken as their device.
        r2 = ohmni_calc.run("transformer", dict(BASE, secondary_conductor_size="300"))
        self.assertEqual(r2.checks[0].state, "marginal")
        self.assertIn("Give the secondary device size", r2.checks[0].detail)
        # 150 A > 125 A (Way 1): fail.  150 A <= 225 A (Way 2): pass.
        self.assertFalse(by["Primary device 150 A, primary only"])
        self.assertTrue(by["Primary device 150 A, with a secondary device"])

    def test_lug_marked_60c_only_sizes_every_wire_at_60c(self):
        # Same 75 kVA, 480 to 208. Devices do not move: 125 A Way 1, 225 A Way 2 primary, 300 A secondary.
        # 60 C column on every wire because they said the lugs are 60 C only.
        # Way 1 primary on 125 A: #2 Cu 60C = 95 A, next up 100 < 125, no. #1 = 110 A, standard, no bump, no.
        #   1/0 = 125 A >= 125. So 1/0 Cu (it was #2 at 75 C).
        # Way 2 primary on 225 A: 4/0 = 195 A, next up 200 < 225, no. 250 kcmil = 215 A, next up 225 >= 225. Yes.
        # Secondary on 300 A, no next size up: 400 kcmil = 280 A short, 500 kcmil = 320 A. So 500 kcmil.
        for said in ({"terminals_marked_75c": "60"}, {"terminals_marked_75c": 60}, {"terminals_marked_75c": "60C"},
                     {"terminals_marked_60c_only": "yes"}):
            r = ohmni_calc.run("transformer", dict(BASE, **said))
            self.assertEqual(r.answer["primary only (Way 1)"], "125 A")
            self.assertEqual(r.answer["primary wire"], "1/0 Cu on Way 1, 250 kcmil Cu on Way 2", said)
            self.assertEqual(r.answer["secondary wire"], "500 kcmil Cu at 60C (320 A)")
            self.assertTrue(any("60 C only" in w for w in r.warnings))
            self.assertTrue(any(s.label.startswith("Terminal column for the primary wire on the 125 A")
                                and s.result == "60C column" for s in r.steps))
        with self.assertRaises(ValueError):
            ohmni_calc.run("transformer", dict(BASE, terminals_marked_75c=90))
        # Material is a must-have now: copper sizes smaller than aluminum, so a silent copper default leans unsafe.
        # Empty or left off, it asks. "copper" and "aluminum" spelled out are read.
        for bad in ("", None):
            with self.assertRaises(ValueError):
                ohmni_calc.run("transformer", dict(BASE, material=bad))
        with self.assertRaises(ValueError):
            ohmni_calc.run("transformer", {k: v for k, v in BASE.items() if k != "material"})
        self.assertEqual(ohmni_calc.run("transformer", dict(BASE, material="copper")).answer["secondary wire"],
                         "350 kcmil Cu at 75C (310 A)")

    def test_missing_phase_asks(self):
        with self.assertRaises(ValueError):
            ohmni_calc.run("transformer", {"kva": 75, "primary_volts": 480, "secondary_volts": 208})

    def test_picture_has_the_headline(self):
        r = ohmni_calc.run("transformer", BASE)
        self.assertTrue(r.figure_svg.startswith("<svg"))
        self.assertIn("208.2", r.figure_svg)
        self.assertIn("90.2", r.figure_svg)

    def test_next_standard_size_and_unverified_warning(self):
        # 80 kVA of load: 75 is too small, the next three-phase size is 112.5 kVA
        r = ohmni_calc.run("transformer", dict(BASE, load_kva=80))
        self.assertEqual(r.answer["next standard transformer"], "112.5 kVA")
        self.assertFalse(r.checks[-1].passed)
        # transformer_kva_standard is makers' data, never signed: the worksheet still warns on it.
        self.assertIn("TABLE VALUES NOT YET CHECKED: ", r.worksheet())
        self.assertIn("transformer_kva_standard", r.worksheet().split("TABLE VALUES NOT YET CHECKED: ")[1].split("\n")[0])
        self.assertIn("transformer_kva_standard", r.tables_used)
        # Table 450.3(B) was signed against the printed code, and the worksheet says when.
        self.assertEqual(tables.status("transformer_ocpd_percent"), "verified")
        self.assertEqual(tables.status("transformer_ocpd_percent", 2017), "verified")
        self.assertIn("Checked against the printed 2023 NEC on 2026-12-10: ", r.worksheet())
        r = ohmni_calc.run("transformer", dict(BASE, load_kva=80, nec_edition=2017))
        self.assertIn("Checked against the printed 2017 NEC on 2026-11-20: ", r.worksheet())

    def test_tiny_control_transformer_gets_no_round_up(self):
        # 1 kVA, 480 to 120, single-phase: primary 1000 / 480 = 2.083 A, so 167% = 3.48 A, no rounding up.
        # The smallest standard breaker is 15 A, so the answer is a fuse: the largest standard fuse at or under
        # 3.48 A is 3 A (a fuse-only rating, believed to match 240.6(A)).
        r = ohmni_calc.run("transformer", {"kva": 1, "primary_volts": 480, "secondary_volts": 120, "phase": "1",
                                           "material": "cu"})
        self.assertEqual(r.answer["full-load amps"], "2.1 A primary, 8.3 A secondary")
        self.assertEqual(r.answer["primary only (Way 1)"], "3 A fuse, no rounding up past 3.5 A")

    def test_225_kva_secondary_runs_parallel_sets(self):
        # Primary:   225,000 / (480 x 1.732) = 270.63 A. Secondary: 225,000 / (208 x 1.732) = 624.54 A.
        # Way 1: 270.63 x 1.25 = 338.29 A, next up 350 A.
        # Way 2: 270.63 x 2.50 = 676.58 A, round down 600 A. Secondary 624.54 x 1.25 = 780.67 A, next up 800 A.
        # Secondary wire carries 800 A, no next size up: one 600 kcmil is 420 A, so parallel.
        # 2 sets: 500 kcmil 2 x 380 = 760 short, 600 kcmil 2 x 420 = 840 >= 800. 2 sets of 600 kcmil.
        r = ohmni_calc.run("transformer", {"kva": 225, "primary_volts": 480, "secondary_volts": 208, "phase": 3,
                                           "material": "cu"})
        self.assertEqual(r.answer["full-load amps"], "270.6 A primary, 624.5 A secondary")
        self.assertEqual(r.answer["primary with secondary (Way 2)"], "600 A max primary, 800 A max secondary")
        self.assertEqual(r.answer["secondary wire"], "2 sets of 600 kcmil Cu at 75C (840 A total)")
        # Way 1 primary on 350 A: 350 kcmil 310 A, not standard, next up 350 A. 310 >= 270.63 primary amps.
        # Way 2 primary on 600 A: one 600 kcmil 420 A -> next up 450, short. 2 x 250 kcmil = 510 A,
        # not standard, next up 600 A, 600 is 800 A or less. 2 sets of 250 kcmil.
        self.assertEqual(r.answer["primary wire"], "350 kcmil Cu on Way 1, 2 sets of 250 kcmil Cu on Way 2")
        self.assertTrue(any("own raceway" in w and "same material, size, length" in w for w in r.warnings))
        self.assertIn("2 x 600 kcmil", r.figure_svg)

    def test_500_kva_does_not_crash(self):
        # Primary 500,000 / (480 x 1.732) = 601.41 A. Secondary 500,000 / (208 x 1.732) = 1,387.86 A.
        # Secondary device: 1,387.86 x 1.25 = 1,734.83 A, next up 2000 A.
        # 2000 A at 75C: 4 x 420 = 1,680 short; 5 sets, first size with 5 x amps >= 2000 is 600 kcmil (5 x 420 = 2,100).
        r = ohmni_calc.run("transformer", {"kva": 500, "primary_volts": 480, "secondary_volts": 208, "phase": 3,
                                           "material": "cu"})
        self.assertEqual(r.answer["secondary wire"], "5 sets of 600 kcmil Cu at 75C (2,100 A total)")
        # Way 1: 601.41 x 1.25 = 751.76 A, next up 800 A. 2 x 500 kcmil = 760 A, next up 800 A. 2 sets of 500.
        # Way 2: 601.41 x 2.5 = 1,503.5 A, round down 1200 A. Over 800 A, no rounding: 3 x 420 = 1,260 >= 1200.
        self.assertEqual(r.answer["primary wire"], "2 sets of 500 kcmil Cu on Way 1, 3 sets of 600 kcmil Cu on Way 2")

    def test_small_transformer_uses_60c_on_100_amp_devices(self):
        # 30 kVA 480 to 208: primary 30,000 / (480 x 1.732) = 36.08 A. Way 1: 36.08 x 1.25 = 45.1 A -> 50 A.
        # Reviewer case: a 50 A device, unmarked, 60 C column. #8 Cu 60C = 40 A, and 40 is a standard rating,
        # so it gets no round up to 50: not protected. #6 Cu 60C = 55 A >= 50. So #6, not #8.
        r = ohmni_calc.run("transformer", {"kva": 30, "primary_volts": 480, "secondary_volts": 208, "phase": 3,
                                           "material": "cu"})
        self.assertTrue(r.answer["primary wire"].startswith("#6 Cu on Way 1"))
        self.assertTrue(any("would be #8 Cu instead of #6 Cu" in w for w in r.warnings))
        # Marked 75 C: #8 Cu 75C = 50 A >= 50. So #8.
        r = ohmni_calc.run("transformer", {"kva": 30, "primary_volts": 480, "secondary_volts": 208, "phase": 3,
                                           "material": "cu", "terminals_marked_75c": True})
        self.assertTrue(r.answer["primary wire"].startswith("#8 Cu on Way 1"))

    def test_secondary_length_rules_are_flagged_not_checked(self):
        r = ohmni_calc.run("transformer", BASE)
        self.assertTrue(any("10 foot" in w and "25 foot" in w and "NOT checked" in w for w in r.warnings))


    def test_line_to_neutral_volts_on_three_phase_are_refused(self):
        # 277 and 120 are the neutral voltages of 480Y/277 and 208Y/120. Run as line to line they made the Way 1
        # primary 200 A instead of 125 A. Each side is refused on its own and names line to line.
        for vp, vs, key in ((277, 120, "primary_volts"), (480, 120, "secondary_volts"), (277, 208, "primary_volts")):
            with self.assertRaises(ValueError) as cm:
                ohmni_calc.run("transformer", dict(BASE, primary_volts=vp, secondary_volts=vs))
            self.assertIn(key, str(cm.exception))
            self.assertIn("line to line", str(cm.exception))
        # Single-phase 277 to 120 is a real transformer: 10 kVA, primary 10,000 / 277 = 36.1 A, secondary 83.3 A.
        r = ohmni_calc.run("transformer", {"kva": 10, "primary_volts": 277, "secondary_volts": 120, "phase": 1,
                                           "material": "cu"})
        self.assertEqual(r.answer["full-load amps"], "36.1 A primary, 83.3 A secondary")
        # A phase that is not 1 or 3 is refused, and VA typed as kVA names the slip.
        with self.assertRaises(ValueError):
            ohmni_calc.run("transformer", dict(BASE, phase=2))
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("transformer", dict(BASE, kva=75000))
        self.assertIn("VA", str(cm.exception))
        # Units on the end are read when they match the key: "60 kVA" of load.
        self.assertEqual(ohmni_calc.run("transformer", dict(BASE, load_kva="60 kVA")).answer
                         ["next standard transformer"], "75 kVA")

    def test_parallel_secondary_under_1_0_fails(self):
        # 3 sets of #1 Cu at 75 C: 3 x 130 = 390 A, over the 300 A device, but #1 cannot run in parallel.
        # Parallel sets are 1/0 and larger (believed to match 310.10(H)). The check fails and the picture says short.
        r = ohmni_calc.run("transformer", dict(BASE, secondary_conductor_size="1", secondary_sets=3))
        chk = r.checks[0]
        self.assertEqual(chk.name, "Secondary wire 3 sets of #1 Cu against a 300 A secondary device")
        self.assertFalse(chk.passed)
        self.assertIn("1/0 and larger", chk.detail)
        self.assertIn("FAIL  3 x #1 Cu cannot run in parallel", r.figure_svg)
        # 2 sets of 4/0 Cu: 2 x 230 = 460 A >= 300 A, and 4/0 is 1/0 or larger. Passes.
        r = ohmni_calc.run("transformer", dict(BASE, secondary_conductor_size="4/0", secondary_sets=2))
        self.assertTrue(r.checks[0].passed)
        # Sets with no size asks for the size.
        with self.assertRaises(ValueError):
            ohmni_calc.run("transformer", dict(BASE, secondary_sets=2))

    def test_secondary_wire_gets_the_small_wire_limits(self):
        # 3 kVA, 480 to 240, single-phase, terminals marked 75 C.
        # Secondary 3,000 / 240 = 12.5 A. x 1.25 = 15.6 A, next standard up 20 A.
        # #14 Cu 75C carries 20 A, but the small-wire limit caps #14 Cu at 15 A. #12 Cu: 25 A, limit 20 A. So #12.
        f15 = {"kva": 3, "primary_volts": 480, "secondary_volts": 240, "phase": 1, "material": "cu",
               "terminals_marked_75c": "yes"}
        r = ohmni_calc.run("transformer", f15)
        self.assertEqual(r.answer["secondary wire"], "#12 Cu at 75C (25 A)")
        self.assertTrue(any(s.label == "Why not one size smaller" and "15 A" in s.result for s in r.steps))
        # Aluminum: #12 Al 75C 20 A but capped at 15 A. #10 Al 75C 30 A, cap 25 A >= 20. So #10 Al.
        r = ohmni_calc.run("transformer", dict(f15, material="al"))
        self.assertEqual(r.answer["secondary wire"], "#10 Al at 75C (30 A)")
        # 7 kVA, 208 three-phase, marked 75 C: 7,000 / (208 x 1.732) = 19.43 A. x 1.25 = 24.3 A, next up 25 A.
        # Given #12 Cu: 25 A at 75 C covers 25 A, but the cap is 20 A. Fails.
        # On their 25 A secondary device it fails. With no device given, #12 carries the 20 A light end (next up
        # from 19.43 A) and not the 25 A ceiling, so MARGINAL asking for the device.
        f7 = {"kva": 7, "primary_volts": 480, "secondary_volts": 208, "phase": 3, "material": "cu",
              "terminals_marked_75c": "yes", "secondary_conductor_size": "#12"}
        r = ohmni_calc.run("transformer", dict(f7, secondary_device_amps=25))
        chk = [c for c in r.checks if c.name.startswith("Secondary wire")][0]
        self.assertFalse(chk.passed)
        self.assertIn("caps #12 Cu at 20 A", chk.detail)
        self.assertEqual(ohmni_calc.run("transformer", f7).checks[0].state, "marginal")

    def test_bond_points_to_the_supply_side_jumper(self):
        # The secondary bond is sized from the secondary wire, not the ground by breaker size.
        r = ohmni_calc.run("transformer", BASE)
        w = " ".join(r.warnings)
        self.assertIn('bonding_for "transformer secondary"', w)
        self.assertIn('secondary_conductor_size "350"', w)
        self.assertIn("250.102(C)(1)", w)
        self.assertNotIn("Run grounding for the wire", w)

    # ---- outside review by GPT-6 Astra, 2026-11-20

    def test_astra1_heat_and_bundling_are_said_not_counted(self):
        # Astra: 350 kcmil Cu on the 300 A device, "50 C ambient" in a note, passed at 310 A.
        # Notes are refused now. The pass stands at 30 C (310 A >= 300 A), and the answer says heat and
        # bundling are not counted and points to wire-derating.
        with self.assertRaises(ValueError):
            ohmni_calc.run("transformer", dict(BASE, secondary_conductor_size="350", notes="50 C ambient"))
        r = ohmni_calc.run("transformer", dict(BASE, secondary_conductor_size="350"))
        self.assertIn("30 C", r.answer["not checked"])
        self.assertIn("wire-derating", r.answer["not checked"])
        self.assertTrue(any("wire-derating" in w for w in r.warnings))

    def test_astra2_continuous_load_on_the_primary_wire(self):
        # 45 kVA, 480 to 208, marked 75 C. Primary 45,000 / (480 x 1.732) = 54.13 A. Way 1: x 1.25 = 67.66 A,
        # next up 70 A. #6 Cu 75C = 65 A, next up 70 A, so #6 alone. Continuous 45 kVA: 1.25 x 54.13 = 67.66 A,
        # and #6 at 65 A is short; #4 Cu 75C = 85 A. So #4.
        f = {"kva": 45, "primary_volts": 480, "secondary_volts": 208, "phase": 3, "material": "cu",
             "terminals_marked_75c": 75, "load_kva": 45, "phase_loads_kva": [15, 15, 15]}
        r = ohmni_calc.run("transformer", dict(f, load_continuous="yes"))
        self.assertTrue(r.answer["primary wire"].startswith("#4 Cu on Way 1"))
        r = ohmni_calc.run("transformer", dict(f, load_continuous="no"))
        self.assertTrue(r.answer["primary wire"].startswith("#6 Cu on Way 1"))
        # Not said: #4 named (the safe side), MARGINAL asking whether it runs three hours or more.
        r = ohmni_calc.run("transformer", f)
        self.assertTrue(r.answer["primary wire"].startswith("#4 Cu on Way 1"))
        chk = [c for c in r.checks if c.name == "Primary wire under Way 1 and the load"][0]
        self.assertEqual(chk.state, "marginal")
        self.assertIn("three hours", r.answer["MARGINAL"])
        with self.assertRaises(ValueError):
            ohmni_calc.run("transformer", dict(BASE, load_continuous="yes"))

    def test_astra3_one_heavy_phase(self):
        # 75 kVA three-phase: each winding carries 75 / 3 = 25 kVA. Phase loads 40, 10, 10: phase A is
        # 40 / 25 = 160%. FAIL, though the 60 kVA total is 80%.
        r = ohmni_calc.run("transformer", dict(BASE, load_kva=60, phase_loads_kva=[40, 10, 10], load_continuous="no"))
        chk = r.checks[-1]
        self.assertEqual(chk.state, "fail")
        self.assertIn("Phase A carries 40 kVA, 160%", chk.detail)
        # Next size has to carry 3 x 40 = 120 kVA: 150 kVA.
        self.assertEqual(r.answer["next standard transformer"], "150 kVA")
        # Same job in secondary amps: 40,000 / (208 / 1.732) = 333 A against 208.2 A full load.
        r = ohmni_calc.run("transformer", dict(BASE, phase_loads_amps=[333, 83, 83]))
        self.assertEqual(r.checks[-1].state, "fail")
        # Total only, 60 kVA over the 25 kVA one phase can carry: MARGINAL with the balanced 80% and the question.
        r = ohmni_calc.run("transformer", dict(BASE, load_kva=60))
        self.assertEqual(r.checks[-1].state, "marginal")
        self.assertIn("each phase off the panel schedule", r.checks[-1].detail)
        self.assertIn("80%", r.checks[-1].detail)
        # Total only, 20 kVA: fits even all on one phase (20 <= 25). Clean.
        self.assertEqual(ohmni_calc.run("transformer", dict(BASE, load_kva=20)).checks[-1].state, "pass")

    def test_astra4_secondary_device_is_a_ceiling(self):
        # 75 kVA: ceiling 208.18 x 1.25 = 260.2 A, next up 300 A. Their actual device 225 A <= 300 A: pass.
        # 4/0 Cu 75C = 230 A >= 225 A: pass. Load 60,000 / (208 x 1.732) = 166.5 A, 20 kVA a phase, not
        # continuous: 230 >= 166.5 and 225 >= 166.5. Every check passes. It was a FAIL on an invented 300 A.
        r = ohmni_calc.run("transformer", dict(BASE, secondary_conductor_size="4/0", load_kva=60,
                                               secondary_device_amps=225, phase_loads_kva=[20, 20, 20],
                                               load_continuous="no"))
        self.assertEqual([c.state for c in r.checks], ["pass"] * len(r.checks))
        self.assertEqual(r.answer["secondary wire is for"], "your 225 A secondary device")
        self.assertNotIn("FAIL", r.figure_svg)
        # A secondary device over the ceiling fails.
        r = ohmni_calc.run("transformer", dict(BASE, secondary_device_amps=350))
        self.assertEqual(r.checks[0].state, "fail")

    def test_astra5_picture_shows_every_failure(self):
        # 90 kVA on 75 kVA: over nameplate, FAIL. The picture shows it in red and draws no PASS.
        r = ohmni_calc.run("transformer", dict(BASE, secondary_conductor_size="350", load_kva=90))
        self.assertIn("FAIL  90 kVA load over 75 kVA", r.figure_svg)
        self.assertNotIn("PASS", r.figure_svg)
        for c in r.checks:
            if c.state == "marginal":
                self.assertIn("MARGINAL", r.figure_svg)

    def test_astra6_small_fuses_and_device_kind(self):
        # 1 kVA, 480 to 120: primary 1,000 / 480 = 2.083 A. Way 1: 167% = 3.479 A, no rounding up. 3 A <= 3.479.
        # Way 2: 250% = 5.208 A. 3 A <= 5.208. Both pass. They both failed before.
        f = {"kva": 1, "primary_volts": 480, "secondary_volts": 120, "phase": 1, "material": "cu",
             "primary_device_amps": 3}
        r = ohmni_calc.run("transformer", f)
        self.assertEqual([c.state for c in r.checks], ["pass", "pass"])
        r = ohmni_calc.run("transformer", dict(f, primary_device_kind="fuse"))
        self.assertEqual([c.state for c in r.checks], ["pass", "pass"])
        # Kind matters at 600 A: 399.4 kVA gives 399,400 / (480 x 1.732) = 480.4 A, x 1.25 = 600.5 A. Next size
        # up is 700 A for a breaker and 601 A for a fuse. A 650 A device: kind not said, MARGINAL asking which.
        g = dict(BASE, kva=399.4, primary_device_amps=650)
        self.assertEqual(ohmni_calc.run("transformer", g).checks[0].state, "marginal")
        self.assertEqual(ohmni_calc.run("transformer", dict(g, primary_device_kind="breaker")).checks[0].state,
                         "pass")
        self.assertEqual(ohmni_calc.run("transformer", dict(g, primary_device_kind="fused switch")).checks[0].state,
                         "fail")
        with self.assertRaises(ValueError):
            ohmni_calc.run("transformer", dict(g, primary_device_kind="switch"))

    def test_answer_prints_no_python_values(self):
        for extra in ({}, {"load_kva": 60}, {"phase_loads_kva": [40, 10, 10]}, {"secondary_conductor_size": "4/0"}):
            r = ohmni_calc.run("transformer", dict(BASE, **extra))
            for v in r.answer.values():
                for bad in ("None", "[", "{"):
                    self.assertNotIn(bad, v)

    # ---- confirming read by GPT-6 Astra, 2026-11-20

    def test_confirm1_continuous_load_has_to_fit_the_device(self):
        # 45 kVA, 15 kVA a phase continuous. Primary load 1.732 x 15,000 / 480 = 54.13 A. x 1.25 = 67.66 A.
        # A 60 A breaker is short: not 100% rated, FAIL naming 70 A; not said, MARGINAL asking; 100% rated,
        # 60 >= 54.13, pass. It was a clean pass on every check.
        f = {"kva": 45, "primary_volts": 480, "secondary_volts": 208, "phase": 3, "material": "cu",
             "phase_loads_kva": [15, 15, 15], "load_continuous": "yes", "primary_device_amps": 60,
             "primary_device_kind": "breaker", "power_factor": 0.9}
        # One power factor for all three: like power factor, 54.13 A exact (sixth check: without it the light end
        # falls to |Ia - Ib| = 0 and the label question is not the only doubt).
        name = "Primary device 60 A against the load"
        by = lambda r: {c.name: c for c in r.checks}[name]
        chk = by(ohmni_calc.run("transformer", dict(f, rated_100_percent="no")))
        self.assertEqual(chk.state, "fail")
        self.assertIn("Use 70 A", chk.detail)
        # Label not said: short only by the 1.25, so MARGINAL asking for the label, at any size (short check:
        # the 100 A line is withdrawn, a 100 A breaker can be listed for 100 percent).
        chk = by(ohmni_calc.run("transformer", f))
        self.assertEqual(chk.state, "marginal")
        self.assertIn("listed for 100 percent", chk.detail)
        # 100% rated: 54.13 A on 60 A. The power factor is given, so the delta-wye heavy end (Ia + Ib) is not in play.
        self.assertEqual(by(ohmni_calc.run("transformer", dict(f, rated_100_percent="yes", power_factor=0.9))).state,
                         "pass")
        r = ohmni_calc.run("transformer", dict(BASE, nec_edition=2017))
        # A note, not a "not checked" line (fresh-eyes review, 2026-12-10): a held job compares answer lines.
        self.assertIn("no 10 A breaker", " ".join(r.warnings))
        self.assertNotIn("10 A breaker", r.answer["not checked"])
        # NEC 2023 prints a 10 A breaker (Table 240.6(A)), so that limit is not said.
        r = ohmni_calc.run("transformer", BASE)
        self.assertNotIn("10 A breaker", r.answer["not checked"])

    def test_confirm2_light_end_is_the_load_not_the_full_load(self):
        # 75 kVA, 3/0 Cu (200 A at 75 C), 15 kVA a phase, not continuous: 15,000 / (208 / 1.732) = 124.9 A.
        # Smallest standard device over the load is 125 A; 200 >= 125. The 300 A ceiling fails. So MARGINAL
        # asking for the device. It was a FAIL against a 225 A light end from the full-load amps.
        f = dict(BASE, secondary_conductor_size="3/0", phase_loads_kva=[15, 15, 15], load_continuous="no")
        chk = ohmni_calc.run("transformer", f).checks[0]
        self.assertEqual(chk.state, "marginal")
        self.assertIn("125 A secondary device", chk.detail)
        r = ohmni_calc.run("transformer", dict(f, secondary_device_amps=200))
        self.assertEqual({c.state for c in r.checks}, {"pass"})

    # ---- short check by GPT-6 Astra, 2026-11-20

    def test_short1_primary_current_depends_on_the_connection(self):
        # 45 kVA, 480 to 208, 15, 5, 5 kVA continuous, 50 A breaker, not 100% rated.
        # Delta-wye winding currents: 15,000 / 480 = 31.25 A, 5,000 / 480 = 10.42 A, 10.42 A.
        # Largest line: sqrt(31.25^2 + 10.42^2 + 31.25 x 10.42) = sqrt(976.6 + 108.5 + 325.5) = 37.56 A.
        # x 1.25 = 46.95 A <= 50 A: PASS. Wye-wye: 1.732 x 15,000 / 480 = 54.13 A, x 1.25 = 67.66 A: FAIL.
        # Not said: light end 25,000 / (480 x 1.732) = 30.07 A x 1.25 = 37.6 A, heavy end 67.7 A: MARGINAL,
        # asking for the connection. It was a FAIL as built.
        f = {"kva": 45, "primary_volts": 480, "secondary_volts": 208, "phase": 3, "material": "cu",
             "phase_loads_kva": [15, 5, 5], "load_continuous": "yes", "primary_device_amps": 50,
             "primary_device_kind": "breaker", "rated_100_percent": "no"}
        name = "Primary device 50 A against the load"
        st = lambda **k: {c.name: c for c in ohmni_calc.run("transformer", dict(f, **k)).checks}[name]
        chk = st()
        self.assertEqual(chk.state, "marginal")
        self.assertIn("connection off the nameplate", chk.detail)
        # 37.56 A holds at like power factor, so the delta-wye pass needs the power factor (last short check):
        # without it the heavy end is Ia + Ib = 41.67 A, x 1.25 = 52.1 A > 50, MARGINAL.
        self.assertEqual(st(connection="delta-wye", power_factor=1).state, "pass")
        self.assertEqual(st(connection="Delta Y", power_factor=1).state, "pass")
        self.assertEqual(st(connection="delta-wye").state, "marginal")
        self.assertEqual(st(connection="wye-wye").state, "fail")
        r = ohmni_calc.run("transformer", dict(f, connection="delta-wye", power_factor=1))
        self.assertTrue(any(s.result == "37.56 A" for s in r.steps))
        with self.assertRaises(ValueError):
            ohmni_calc.run("transformer", dict(f, connection="open delta"))

    def test_short2_power_factor_on_delta_wye(self):
        # 45 kVA delta-wye, 15, 15, 5 kVA continuous, 70 A breaker, not 100% rated.
        # Winding currents 15,000 / 480 = 31.25 A, 31.25 A, 5,000 / 480 = 10.42 A.
        # Like power factor: sqrt(31.25^2 x 3) = 54.13 A, x 1.25 = 67.66 A <= 70: was a clean PASS.
        # Phase B at 0.8 lagging (36.87 degrees): A and B are 120 + 36.87 = 156.87 degrees apart,
        # sqrt(31.25^2 + 31.25^2 - 2 x 31.25^2 x cos 156.87) = sqrt(1953.1 + 1796.1) = 61.23 A, x 1.25 = 76.54 A > 70: FAIL.
        # Power factors not given: light 54.13 A (67.7 A), heavy Ia + Ib = 62.5 A (78.1 A): MARGINAL.
        f = {"kva": 45, "primary_volts": 480, "secondary_volts": 208, "phase": 3, "material": "cu",
             "phase_loads_kva": [15, 15, 5], "load_continuous": "yes", "primary_device_amps": 70,
             "primary_device_kind": "breaker", "rated_100_percent": "no", "connection": "delta-wye"}
        name = "Primary device 70 A against the load"
        run = lambda **k: ohmni_calc.run("transformer", dict(f, **k))
        chk = {c.name: c for c in run().checks}[name]
        self.assertEqual(chk.state, "marginal")
        self.assertIn("power factor of each phase", chk.detail)
        r = run(phase_power_factors=[1, 0.8, 1])
        self.assertTrue(any(s.result == "61.23 A" for s in r.steps))
        self.assertEqual({c.name: c for c in r.checks}[name].state, "fail")
        # One power factor for all three is like power factor: 54.13 A, x 1.25 = 67.66 A, passes.
        self.assertEqual({c.name: c for c in run(power_factor=0.9).checks}[name].state, "pass")
        # Equal kVA is not equal power factor (last short check). 15, 15, 15 on delta-wye, power factors not given:
        # light 54.13 A x 1.25 = 67.66 A, heavy Ia + Ib = 62.5 A x 1.25 = 78.1 A: MARGINAL. With [1, 0.8, 1]:
        # 61.23 A x 1.25 = 76.5 A > 70, FAIL. One power factor for all three: 67.66 A, passes.
        eq = dict(phase_loads_kva=[15, 15, 15])
        self.assertEqual({c.name: c for c in run(**eq).checks}[name].state, "marginal")
        self.assertEqual({c.name: c for c in run(phase_power_factors=[1, 0.8, 1], **eq).checks}[name].state, "fail")
        self.assertEqual({c.name: c for c in run(power_factor=0.85, **eq).checks}[name].state, "pass")

    def test_short3_power_factor_is_lagging_unless_he_says_leading(self):
        # 15, 15, 5 kVA delta-wye, power factors 0.8, 0.8, 0.8: three lagging loads, all 36.87 degrees back, so the
        # windings stay 120 degrees apart: sqrt(31.25^2 x 3) = 54.13 A, x 1.25 = 67.66 A <= 70: PASS.
        # It printed FAIL at 77.6 A when each sign was worked both ways.
        f = {"kva": 45, "primary_volts": 480, "secondary_volts": 208, "phase": 3, "material": "cu",
             "phase_loads_kva": [15, 15, 5], "load_continuous": "yes", "primary_device_amps": 70,
             "primary_device_kind": "breaker", "rated_100_percent": "no", "connection": "delta-wye"}
        name = "Primary device 70 A against the load"
        r = ohmni_calc.run("transformer", dict(f, phase_power_factors=[0.8, 0.8, 0.8]))
        self.assertEqual({c.name: c for c in r.checks}[name].state, "pass")
        self.assertTrue(any("0.8 lagging, 0.8 lagging, 0.8 lagging" in s.formula for s in r.steps))
        # Phase B leading, said in words: B swings 73.74 degrees toward A, the A-B line drops, and the step says so.
        r = ohmni_calc.run("transformer", dict(f, phase_power_factors=[0.8, "0.8 leading", 0.8]))
        self.assertTrue(any("0.8 leading" in s.formula for s in r.steps))
        with self.assertRaises(ValueError):
            ohmni_calc.run("transformer", dict(f, phase_power_factors=[0.8, 80, 0.8]))

    def test_short4_light_end_is_the_least_a_line_can_carry(self):
        # 15, 15, 5 kVA delta-wye, 60 A breaker, continuous, not 100% rated. Windings 31.25, 31.25, 10.42 A.
        # Power factors not given: a line is at least |Ia - Ib| and at most Ia + Ib.
        # Light end: largest |Ia - Ib| = 31.25 - 10.42 = 20.83 A, x 1.25 = 26.0 A. Heavy end 62.5 A x 1.25 = 78.1 A.
        # 60 A is between: MARGINAL. It was a FAIL at 67.7 A (like power factor taken as the least).
        # With 0.8, 1, 0.8 lagging: A at -36.87 degrees, B at -120, C at 120 - 36.87 = 83.13.
        # A and B are 120 - 36.87 = 83.13 degrees apart:
        #   sqrt(31.25^2 + 31.25^2 - 2 x 31.25^2 x cos 83.13) = sqrt(1953.1 - 233.7) = 41.47 A, the largest line.
        # x 1.25 = 51.83 A <= 60: PASS.
        f = {"kva": 45, "primary_volts": 480, "secondary_volts": 208, "phase": 3, "material": "cu",
             "phase_loads_kva": [15, 15, 5], "load_continuous": "yes", "primary_device_amps": 60,
             "primary_device_kind": "breaker", "rated_100_percent": "no", "connection": "delta-wye"}
        name = "Primary device 60 A against the load"
        r = ohmni_calc.run("transformer", f)
        chk = {c.name: c for c in r.checks}[name]
        self.assertEqual(chk.state, "marginal")
        self.assertIn("26 A to 78.1 A", chk.detail)
        self.assertTrue(any(s.result == "20.83 A" for s in r.steps))
        r = ohmni_calc.run("transformer", dict(f, phase_power_factors=[0.8, 1, 0.8]))
        self.assertTrue(any(s.result == "41.47 A" for s in r.steps))
        self.assertEqual({c.name: c for c in r.checks}[name].state, "pass")


class Chicago(unittest.TestCase):
    def test_450_14_primary_disconnect_is_said_and_numbers_do_not_move(self):
        # 75 kVA, 480 to 208: 75,000 / (480 x 1.732) = 90.2 A, 208.2 A. 450.3 is unchanged in Chicago, so Way 1
        # 125 A, Way 2 225 A and 300 A, secondary wire 350 kcmil Cu, the same on and off a Chicago run.
        off = ohmni_calc.run("transformer", BASE)
        on = ohmni_calc.run("transformer", dict(BASE, jurisdiction="chicago"))
        for k in ("full-load amps", "primary only (Way 1)", "primary with secondary (Way 2)", "secondary wire",
                  "primary wire"):
            self.assertEqual(on.answer[k], off.answer[k])
        self.assertEqual(off.checks, [])
        self.assertEqual([c.state for c in on.checks], ["hold"])
        self.assertEqual(on.edition_table_evidence["chicago_added_requirements"]["status"], "unverified")
        # On: the 450.14 line, lockable and in sight (50 ft), in the answer and a warning, and the table used.
        self.assertIn("lockable", on.answer["Chicago primary disconnect"])
        self.assertIn("450.14", on.answer["Chicago primary disconnect"])
        self.assertTrue(any(w.startswith("City of Chicago:") and "50 ft" in w for w in on.warnings))
        self.assertIn("chicago_added_requirements", on.tables_used)
        self.assertNotIn("Chicago", on.answer)
        # Off: no answer mentions Chicago.
        self.assertFalse(any("Chicago" in k or "Chicago" in v for k, v in off.answer.items()))

    def test_grounding_electrode_warning_names_chicago_only_on_a_chicago_run(self):
        # The electrode conductor is not sized here either way. Off: no warning names Chicago. On: Chicago's
        # revised Table 250.66 and the rigid, IMC or EMT rule (250.64(B) as amended) are said.
        off = ohmni_calc.run("transformer", BASE)
        self.assertFalse(any("Chicago" in w for w in off.warnings))
        self.assertTrue(any("does not size the grounding electrode conductor" in w for w in off.warnings))
        on = ohmni_calc.run("transformer", dict(BASE, jurisdiction="chicago"))
        self.assertTrue(any("Table 250.66" in w and "250.64(B)" in w and "IMC or EMT" in w for w in on.warnings))


if __name__ == "__main__":
    unittest.main()
