"""Air conditioning and refrigeration circuit against contracts/hvac-equipment.md. Run: python3 -m unittest discover -s tests

Every hand case in the contract is a test here, numbered the same. The arithmetic is in the comments, worked apart
from the calculator. Table values used: Table 310.15(B)(16) copper #14 15/20/20, #12 20/25/30, #10 30/35/40,
#8 40/50/55, #6 55/65/75, #4 70/85/95 (60/75/90 C); Table 250.122 copper 15 A #14, 20 A #12, 60 A #10, 100 A #8;
Table 430.250 at 460 V: 3 hp 4.8 A, 15 hp 21, 20 hp 27, 25 hp 34, 40 hp 52, 50 hp 65; Table 430.251(B) at 460 V:
25 hp 183 A, 30 hp 218 A.
"""
import re
import unittest

import ohmni_calc

B3 = {"phase": 3, "material": "cu"}
# Hand case 1: RTU 480 V 3-ph, MCA 28.5, MOCP 45 max fuse, lugs 75 C, #10 Cu, 45 A fuse.
CASE1 = dict(B3, volts=480, mca=28.5, mocp=45, mocp_marking="max fuse", terminals_marked_75c="yes",
             conductor_size="10", device_amps=45, device_type="fuse")
# Hand case 2: 208 V 3-ph, MCA 18.4, MOCP 30 fuse or HACR breaker, lugs not said, #12 Cu, 30 A HACR breaker.
CASE2 = dict(B3, volts=208, mca=18.4, mocp=30, mocp_marking="fuse or HACR breaker", conductor_size="12",
             device_amps=30, device_type="HACR breaker")
# Hand case 3: bare compressor 460 V 3-ph, RLA 26, BCSC 27, LRA 185.
CASE3 = dict(B3, volts=460, compressor_rla=26, compressor_bcsc=27, compressor_lra=185)


def run(inputs):
    return ohmni_calc.run("hvac-equipment", inputs)


def check(r, start):
    hits = [c for c in r.checks if c.name.startswith(start)]
    assert len(hits) == 1, [c.name for c in r.checks]
    return hits[0]


class HandCases(unittest.TestCase):
    def test_case_1_rtu_fuse_only(self):
        # Wire need = MCA 28.5 A, no second 125 percent. #10 Cu at 75 C (lugs marked) = 35 A >= 28.5: PASS.
        # 45 A fuse <= 45 A MOCP: PASS. Ground: 45 A device -> the 60 A row of Table 250.122 = #10 Cu.
        r = run(CASE1)
        self.assertTrue(r.answer["branch wire"].startswith("#10 Cu at 75C (35 A, needs 28.5 A)"))
        self.assertEqual(r.answer["breaker or fuse"], "45 A maximum, fuse only")
        self.assertEqual(r.answer["ground"], "#10 Cu")
        c = check(r, "#10 Cu at 75C against 28.5 A")
        self.assertTrue(c.passed)
        self.assertTrue(c.detail.startswith("Carries 35 A."))
        self.assertTrue(check(r, "45 A fuse against 45 A MOCP").passed)
        self.assertNotIn("FAILED", r.answer)
        # The same plate with a 45 A breaker: fuse only, so the breaker FAILs (110.3(B), 440.4(B)).
        r = run(dict(CASE1, device_type="breaker"))
        self.assertEqual(check(r, "45 A breaker against the plate's kind").state, "fail")

    def test_case_2_small_wire_on_a_30_amp_mocp(self):
        # Circuit 30 A, lugs not said: 60 C column. #12 Cu at 60 C = 20 A >= 18.4: PASS, and 240.4(G) sends air
        # conditioning to Article 440, so the 20 A small-conductor limit of 240.4(D) does not apply.
        # Ground: 30 A device -> #10 by the table, not larger than the #12 circuit (250.122(A)) -> #12.
        r = run(CASE2)
        self.assertTrue(r.answer["branch wire"].startswith("#12 Cu at 60C (20 A, needs 18.4 A)"))
        c = check(r, "#12 Cu at 60C against 18.4 A")
        self.assertTrue(c.passed)
        self.assertTrue(c.detail.startswith("Carries 20 A."))
        self.assertTrue(check(r, "30 A HACR breaker against 30 A MOCP").passed)
        self.assertEqual(r.answer["ground"], "#12 Cu")
        # 35 A over a 30 A maximum: FAIL, no next size up over a maker's marking.
        r = run(dict(CASE2, device_amps=35))
        self.assertEqual(check(r, "35 A HACR breaker against 30 A MOCP").state, "fail")

    def test_case_3_bare_compressor(self):
        # Current = max(RLA 26, BCSC 27) = 27 A. Wire 1.25 x 27 = 33.75 A: #10 at 60 C is 30 (short), #8 is 40.
        # Device 1.75 x 27 = 47.25: 2023 takes the next standard size up, 50 A (440.22(A) Exception No. 1); 2017 has
        # no next size up, so 45 A. 2.25 x 27 = 60.75, down to 60 A: over the maximum up to 60 MARGINAL, 70 FAILs.
        # Disconnect 1.15 x 27 = 31.05, shown 31.1 A. Horsepower: 27 A is the 20 hp row at 460 V; LRA 185 is over
        # the 25 hp 183 A and under the 30 hp 218 A, so 30 hp. The larger, 30 hp.
        r = run(dict(CASE3, device_amps=45, device_type="breaker"))
        self.assertTrue(r.answer["branch wire"].startswith("#8 Cu at 60C (40 A, needs 33.75 A)"))
        self.assertEqual(r.answer["breaker or fuse"], "50 A maximum; up to 60 A only where the unit will not start")
        self.assertEqual(r.answer["disconnect"], "at least 31.1 A, and 30 hp")
        self.assertTrue(check(r, "45 A breaker against the branch maximum").passed)
        self.assertTrue(check(run(dict(CASE3, device_amps=50, device_type="breaker")),
                              "50 A breaker against the branch maximum").passed)
        self.assertEqual(check(run(dict(CASE3, device_amps=60, device_type="breaker")),
                               "60 A breaker against the branch maximum").state, "marginal")
        self.assertEqual(check(run(dict(CASE3, device_amps=70, device_type="breaker")),
                               "70 A breaker against the branch maximum").state, "fail")
        old = dict(CASE3, nec_edition=2017)
        self.assertEqual(run(old).answer["breaker or fuse"],
                         "45 A maximum; up to 60 A only where the unit will not start")
        for amps in (50, 60):
            self.assertEqual(check(run(dict(old, device_amps=amps, device_type="breaker")),
                                   f"{amps} A breaker against the branch maximum").state, "marginal", amps)
        # A 30 A, 30 hp disconnect: under 31.1 A, allowed only for a listed unfused switch (440.12(A)(1) Exception).
        r = run(dict(CASE3, disconnect_amps=30, disconnect_hp=30))
        self.assertEqual(check(r, "30 A disconnect against 31.1 A").state, "marginal")
        self.assertTrue(check(r, "30 hp disconnect against 30 hp").passed)
        self.assertEqual(check(run(dict(CASE3, disconnect_amps=40, disconnect_hp=20)),
                               "20 hp disconnect against 30 hp").state, "fail")

    def test_case_4_compressor_and_fan(self):
        # Wire 1.25 x 21 + 1.5 = 27.75 A. Device 1.75 x 21 + 1.5 = 38.25, down to 35 A.
        # 2.25 x 21 + 1.5 = 48.75, down to 45 A: a 45 A breaker is MARGINAL. Disconnect 1.15 x 22.5 = 25.875.
        # 2023 only: 1.75 x 21 = 36.75, up to 40 (Exception No. 1), + 1.5 = 41.5, down to 40 A. Whether
        # 440.22(B)(1) takes Exception No. 1 is not settled, so 40 A is MARGINAL; 2017 has no such band.
        unit = dict(B3, volts=460, compressor_rla=18, compressor_bcsc=21, fan_amps=1.5)
        r = run(dict(unit, device_amps=45, device_type="breaker"))
        self.assertIn("needs 27.75 A", r.answer["branch wire"])
        self.assertEqual(r.answer["breaker or fuse"], "35 A maximum; up to 40 A is MARGINAL, holding only if "
                         "440.22(A) Exception No. 1 is read into 440.22(B)(1) or where the unit will not start; up to "
                         "45 A only where the unit will not start")
        self.assertEqual(check(r, "45 A breaker against the branch maximum").state, "marginal")
        c = check(run(dict(unit, device_amps=40, device_type="breaker")), "40 A breaker against the branch maximum")
        self.assertEqual(c.state, "marginal")
        self.assertIn("Exception No. 1", c.detail)
        r = run(dict(unit, nec_edition=2017))
        self.assertEqual(r.answer["breaker or fuse"], "35 A maximum; up to 45 A only where the unit will not start")
        self.assertTrue(r.answer["disconnect"].startswith("at least 25.9 A"))

    def test_case_5_fan_larger_than_the_compressor(self):
        # 125 percent goes on the highest-rated motor, the 16 A fan: 1.25 x 16 + 10 = 30 A, not 1.25 x 10 + 16 = 28.5.
        # The device is 440.22(B)(2), not worked: MARGINAL when one is given.
        r = run(dict(B3, volts=460, compressor_rla=10, fan_amps=16, device_amps=30, device_type="breaker"))
        self.assertIn("needs 30 A", r.answer["branch wire"])
        self.assertEqual(check(r, "30 A breaker, 440.22(B)(2)").state, "marginal")
        self.assertTrue(r.answer["breaker or fuse"].startswith("not worked"))

    def test_case_6_small_compressor(self):
        # 1.75 x 4.8 = 8.4 A, under 15: the maximum is 15 A (440.22(A) Exception No. 3 in 2023; the one 440.22(A)
        # Exception in 2017).
        # Wire 1.25 x 4.8 = 6 A.
        r = run(dict(B3, volts=460, compressor_rla=4.8))
        self.assertEqual(r.answer["breaker or fuse"], "15 A maximum")
        self.assertIn("needs 6 A", r.answer["branch wire"])

    def test_case_7a_disconnect_over_the_mca(self):
        # Three compressors at 20 A: MCA 1.25 x 20 + 20 + 20 = 65. Disconnect 1.15 x 60 = 69 A, over the MCA.
        r = run(dict(B3, volts=460, mca=65, mocp=70, compressor_rla=[20, 20, 20], disconnect_amps=60))
        self.assertTrue(r.answer["disconnect"].startswith("at least 69 A"))
        self.assertEqual(check(r, "60 A disconnect against 69 A").state, "fail")

    def test_case_7b_mca_only(self):
        # 1.15 x 54 = 62.1 > 60 > 1.15 x 54 / 1.25 = 49.68: MARGINAL. No RLA or LRA: horsepower not checked.
        r = run(dict(B3, volts=460, mca=54, mocp=60, disconnect_amps=60))
        self.assertEqual(check(r, "60 A disconnect against 62.1 A").state, "marginal")
        self.assertIn("horsepower not checked: needs RLA and LRA", r.answer["disconnect"])
        self.assertIn("49.7 A at the light end", r.answer["disconnect"])

    def test_case_8_refusals_and_not_pass(self):
        with self.assertRaisesRegex(ValueError, "two figures in one"):
            run(dict(B3, volts=460, mca="45/41", mocp=60))
        with self.assertRaisesRegex(ValueError, "MOCP 25 A is under MCA 28.5 A"):
            run(dict(B3, volts=460, mca=28.5, mocp=25))
        r = run(dict(CASE1, device_type="breaker"))
        self.assertIn("FAILED", r.answer)


class ReviewFixes(unittest.TestCase):
    """Second pass, 2026-12-09: each reproduction from the review, worked by hand apart from the calculator."""

    def test_case_9_heater_inside_the_mca_sizes_the_disconnect(self):
        # Motors give 1.25 x 8 + 2 = 12 A of the MCA; MCA 60 holds 48 A more. The unit draws 60 / 1.25 = 48 to 60 A:
        # disconnect 1.15 x 48 = 55.2 to 1.15 x 60 = 69 A. A 30 A switch FAILs (it used to pass at "11.5 A").
        # Light-end horsepower: 10 + 48 / 1.25 = 48.4 A, the 10 hp row (50 A) at 230 V single-phase: 2 hp FAILs.
        r = run({"volts": 240, "phase": 1, "material": "cu", "mca": 60, "mocp": 60,
                 "mocp_marking": "fuse or HACR breaker", "compressor_rla": 8, "compressor_lra": 40, "fan_amps": 2,
                 "disconnect_amps": 30, "disconnect_hp": 2})
        c = check(r, "30 A disconnect against 69 A")
        self.assertEqual(c.state, "fail")
        self.assertIn("Short of 55.2 A", c.detail)
        self.assertEqual(check(r, "2 hp disconnect against 10 hp").state, "fail")
        self.assertTrue(r.answer["disconnect"].startswith("at least 69 A for the high-end current comparison (55.2 A at the light end)"))
        # 60 A sits between the ends: MARGINAL. 70 A clears the heavy end, and horsepower stays MARGINAL.
        r = run({"volts": 240, "phase": 1, "material": "cu", "mca": 60, "mocp": 60,
                 "mocp_marking": "fuse or HACR breaker", "compressor_rla": 8, "compressor_lra": 40, "fan_amps": 2,
                 "disconnect_amps": 60})
        self.assertEqual(check(r, "60 A disconnect against 69 A").state, "marginal")

    def test_case_10_fan_locked_rotor_from_table_430_251(self):
        # Fan 2.1 A at 460 V is the 1 hp row of Table 430.250; Table 430.251(B) gives 15 A. 50 + 15 = 65 A: over the
        # 7-1/2 hp 63.5 A row, so 10 hp (it used to pass on 6 x 2.1 = 12.6, 62.6 A). That 15 A is an estimate: with
        # the fan at its 2.1 A running, 52.1 A is the 7-1/2 hp row, and 8 + 2.1 = 10.1 A is the 7-1/2 hp (11 A) row of
        # Table 430.250. So a 7-1/2 hp switch is MARGINAL on the estimate, and a 5 hp switch FAILs either way.
        case = dict(B3, volts=460, compressor_rla=8, compressor_lra=50, fan_amps=2.1, disconnect_amps=30,
                    disconnect_hp=7.5)
        r = run(case)
        c = check(r, "7.5 hp disconnect against 10 hp")
        self.assertEqual(c.state, "marginal")
        self.assertIn("fan 1's locked-rotor current was estimated", c.detail)
        self.assertIn("1 hp (estimated from its 2.1 A), 15 A", [s for s in r.steps
                                                               if s.label == "Fan locked-rotor current"][0].substitution)
        self.assertEqual(check(run(dict(case, disconnect_hp=5)), "5 hp disconnect against 10 hp").state, "fail")
        # 10 hp passes the horsepower, but the fan's horsepower was taken from its amps: MARGINAL.
        self.assertEqual(check(run(dict(case, disconnect_hp=10)), "10 hp disconnect against 10 hp").state, "marginal")
        # A marked fan locked-rotor current of 6 A: 56 A, the 7-1/2 hp row (63.5 A): PASS.
        self.assertTrue(check(run(dict(case, fan_lra=6)), "7.5 hp disconnect against 7.5 hp").passed)
        # A fan horsepower given: 1 hp, the same 15 A, and no estimate: 7-1/2 hp FAILs.
        self.assertEqual(check(run(dict(case, fan_hp="1")), "7.5 hp disconnect against 10 hp").state, "fail")
        with self.assertRaisesRegex(ValueError, "one for each fan"):
            run(dict(case, fan_lra=[6, 7]))

    def test_case_11_the_15_amp_floor_after_the_fans(self):
        # 1.75 x 7 + 6 = 18.25, down to 15 A. Not 1.75 x 7 = 12.25 raised to 15, plus 6 = 21, down to 20.
        # 2023: 12.25 up to 15, + 6 = 21, down to 20; the total 18.25 up to 20. 2.25 x 7 + 6 = 21.75, down to 20, so
        # the one 20 A band holds either way, and the answer names it once.
        r = run(dict(B3, volts=460, compressor_rla=7, fan_amps=6))
        self.assertEqual(r.answer["breaker or fuse"], "15 A maximum; up to 20 A is MARGINAL, holding only if 440.22(A) "
                         "Exception No. 1 is read into 440.22(B)(1) or where the unit will not start")
        r17 = run(dict(B3, volts=460, compressor_rla=7, fan_amps=6, nec_edition=2017))
        self.assertEqual(r17.answer["breaker or fuse"], "15 A maximum; up to 20 A only where the unit will not start")
        c = check(run(dict(B3, volts=460, compressor_rla=7, fan_amps=6, device_amps=20, device_type="breaker")),
                  "20 A breaker against the branch maximum")
        self.assertEqual(c.state, "marginal")
        self.assertIn("Exception No. 1", c.detail)
        self.assertIn("will not start on the smaller device (440.22(A) Exception No. 2)", c.detail)

    def test_case_12_larger_wire_raises_the_ground(self):
        # #10 is the minimum (10,380 cmil); #6 pulled (26,240). Ratio 2.528; the #10 table ground x 2.528 = 26,240
        # cmil: #6 Cu (250.122(B)).
        r = run(dict(CASE1, conductor_size="6"))
        self.assertEqual(r.answer["ground"], "#6 Cu")
        self.assertEqual(run(CASE1).answer["ground"], "#10 Cu")

    def test_case_13_ground_on_the_440_22_b_2_path(self):
        # Fan 16 over compressor 10: 300% x 16 = 48, up to 50; + 10 = 60 A; Table 250.122 60 A row: #10 Cu.
        r = run(dict(B3, volts=460, compressor_rla=10, fan_amps=16))
        step = [s for s in r.steps if s.label.startswith("Largest device the code could allow")][0]
        self.assertEqual(step.result, "60 A")
        self.assertEqual(r.answer["ground"], "#10 Cu")

    def test_case_14_the_whole_total_is_not_taken_up_a_size(self):
        # 1.75 x 21 + 4 = 40.75, down to 40. Exception No. 1 read in: 36.75 up to 40, + 4 = 44, down to 40, no band.
        # The whole total is never taken up a size: 440.22(B)(1) adds the fans to the 440.22(A) value, and the
        # exception sits in 440.22(A). 2.25 x 21 + 4 = 51.25, down to 50: a 45 A device only where it will not start.
        r = run(dict(B3, volts=460, compressor_rla=21, fan_amps=4))
        self.assertEqual(r.answer["breaker or fuse"], "40 A maximum; up to 50 A only where the unit will not start")
        self.assertFalse([s for s in r.steps if s.label.startswith("Exception No. 1 read into")])
        c = check(run(dict(B3, volts=460, compressor_rla=21, fan_amps=4, device_amps=45, device_type="breaker")),
                  "45 A breaker")
        self.assertEqual(c.state, "marginal")
        self.assertNotIn("Exception No. 1", c.detail)
        self.assertFalse(check(run(dict(B3, volts=460, compressor_rla=21, fan_amps=4, device_amps=60,
                                        device_type="breaker")), "60 A breaker").passed)

    def test_case_15_no_601_amp_breaker(self):
        # 1.75 x 343 = 600.25: a 601 A fuse is the next size up; no 601 A breaker, a breaker goes to 700.
        r = run(dict(B3, volts=460, compressor_rla=343))
        self.assertEqual(r.answer["breaker or fuse"], "601 A fuse or 700 A breaker maximum (240.6(A) has no 601 A "
                         "breaker); a fuse up to 700 A only where the unit will not start")
        self.assertTrue(check(run(dict(B3, volts=460, compressor_rla=343, device_amps=601, device_type="fuse")),
                              "601 A fuse").passed)
        self.assertEqual(check(run(dict(B3, volts=460, compressor_rla=343, device_amps=700, device_type="breaker")),
                               "700 A breaker against the branch maximum").state, "pass")

    def test_case_16_ground_over_the_maximum(self):
        # 1.75 x 34.5 + 1 = 61.375, down to 60: #10 Cu. 60.375 up to 70, + 1 = 71, down to 70: #8 Cu (100 A row).
        r = run(dict(B3, volts=460, compressor_rla=34.5, fan_amps=1))
        self.assertEqual(r.answer["ground"], "#10 Cu; #8 Cu with a device over 60 A")
        self.assertEqual(run(dict(B3, volts=460, compressor_rla=34.5, fan_amps=1, device_amps=60,
                                  device_type="breaker")).answer["ground"], "#10 Cu")
        self.assertEqual(run(dict(CASE3)).answer["ground"], "#10 Cu")      # 50 and 60 A are both the 60 A row

    def test_ground_over_the_maximum_follows_a_larger_wire(self):
        # Need #6 (44.125 A at 60 C); #4 pulled: 41,740 / 26,240 = 1.5907. #10 x 1.5907 = 16,512 cmil, just over #8:
        # #6. #8 x 1.5907 = 26,262: #4, what a 70 A breaker in the MARGINAL band gets.
        r = run(dict(B3, volts=460, compressor_rla=34.5, fan_amps=1, conductor_size="4"))
        self.assertEqual(r.answer["ground"], "#6 Cu; #4 Cu with a device over 60 A")
        self.assertEqual(run(dict(B3, volts=460, compressor_rla=34.5, fan_amps=1, conductor_size="4", device_amps=70,
                                  device_type="breaker")).answer["ground"], "#4 Cu")

    def test_no_size_up_above_the_table(self):
        # 1.75 x 3500 = 6125, over the largest rating: no next size up, so the largest stands on 2023 too.
        for k in (dict(compressor_rla=3500), dict(compressor_rla=3400, fan_amps=100)):
            self.assertTrue(run(dict(B3, volts=460, **k)).answer["breaker or fuse"].startswith("6,000 A maximum"))

    def test_will_not_start_band_cites_its_exception(self):
        c = check(run(dict(CASE3, device_amps=60, device_type="breaker")), "60 A breaker")
        self.assertIn("440.22(A) Exception No. 2", c.detail)
        c17 = check(run(dict(CASE3, device_amps=60, device_type="breaker", nec_edition=2017)), "60 A breaker")
        self.assertNotIn("Exception No.", c17.detail)

    def test_figure_keeps_the_whole_device_line(self):
        r = run(dict(B3, volts=460, compressor_rla=21, fan_amps=4))
        self.assertIn("40 A maximum; MARGINAL up to 50 A", r.figure_svg)

    def test_unsettled_edition_names_both_answers(self):
        r = run(dict(CASE3, jurisdiction="naperville"))
        # The lower maximum, 2017's, leads: it is the stricter.
        self.assertEqual(r.answer["breaker or fuse"], "On the NEC 2017 tables: 45 A maximum; up to 60 A only where "
                         "the unit will not start. On the NEC 2023 tables: 50 A maximum; up to 60 A only where the "
                         "unit will not start")
        # A device check carries one name on both editions, so the two pair and the stricter detail leads.
        r50 = run(dict(CASE3, jurisdiction="naperville", device_amps=50, device_type="breaker"))
        c50 = [c for c in r50.checks if c.name.startswith("50 A breaker")]
        self.assertEqual(len(c50), 1, [c.name for c in r50.checks])
        self.assertIn("Over the 45 A maximum", c50[0].detail)
        c = check(r, "NEC 2017 and 2023 differ on this job")
        self.assertIn("Both are shown; hold to the stricter.", c.detail)
        self.assertNotIn("The stricter is shown", c.detail)

    def test_plate_mocp_cites_110_3_b_not_the_overload_table(self):
        r = run(dict(CASE2, device_amps=35))
        text = " ".join([s.formula for s in r.steps] + [c.detail for c in r.checks])
        self.assertNotIn("440.22(C)", text)
        self.assertIn("110.3(B) and 440.4(B)", check(r, "35 A HACR breaker against 30 A MOCP").detail)


class FinalReviewFixes(unittest.TestCase):
    """The independent review of 2026-12-10, each finding that held up, with the arithmetic done apart."""

    def test_parallel_sets_he_gave_get_a_ground_in_each_raceway(self):
        # RLA 200 alone, 2023: 1.75 x 200 = 350, a standard size: 350 A maximum. Wire 250 A: 250 kcmil picked, one
        # set. They give 2 sets of 1/0 (2 x 105,600 = 211,200 cmil, under 250,000: no raise). Table 250.122 at 350 A
        # is the 400 A row, #3 Cu; 2.25 x 200 = 450, a device over 400 A reads #2. Each raceway gets one (250.122(F)).
        r = run(dict(B3, volts=460, compressor_rla=200, conductor_size="1/0", conductor_sets=2))
        self.assertEqual(r.answer["ground"], "#3 Cu in each raceway; #2 Cu in each raceway with a device over 400 A")
        self.assertTrue(any("a full-size ground in each raceway" in w for w in r.warnings))
        # The cap is the phase wire in the same raceway: 6,000 A reads 800 kcmil, held to the 600 kcmil phases.
        r = run(dict(B3, volts=460, compressor_rla=3500))
        self.assertEqual(r.answer["ground"], "600 kcmil Cu in each raceway")

    def test_nm_cable_is_held_to_60_c_whatever_the_lugs(self):
        # MCA 24 on #12 NM-B: 60 C, 20 A, short. Lugs marked 75 C do not lift NM (334.80): FAIL, and #10 is picked.
        unit = dict(volts=240, phase=1, mca=24, mocp=30, mocp_marking="fuse or HACR breaker", material="cu",
                    conductor_size="12", insulation="NM-B", ambient_c=30)
        for lugs in ({"terminals_marked_75c": "yes"}, {}):
            r = run(dict(unit, **lugs))
            c = check(r, "#12 Cu at 60C against 24 A")
            self.assertEqual(c.state, "fail", lugs)
            self.assertIn("334.80", c.detail)
            self.assertTrue(r.answer["branch wire"].startswith("#10 Cu at 60C (30 A"), lugs)
        # NM named as the wiring method is held the same way.
        r = run(dict(unit, insulation=None, ambient_c=None, terminals_marked_75c="yes", wiring_method="NM"))
        self.assertEqual(check(r, "#12 Cu at 60C against 24 A").state, "fail")

    def test_insulation_is_read_without_a_derating_input(self):
        # On a roof, sun said no: still a wet location (300.9). THHN alone is dry only; NM is not permitted wet.
        for ins, words in (("THHN", "a raceway on a roof is wet inside"), ("NM-B", "334.12(B)(4)")):
            with self.assertRaises(ValueError) as e:
                run(dict(CASE1, location="rooftop", rooftop_in_sun="no", insulation=ins))
            self.assertIn(words, str(e.exception), ins)
        # TW is 60 C insulation: #10 is 30 A, not the 35 A of the 75 C lugs.
        c = check(run(dict(CASE1, insulation="TW")), "#10 Cu at 60C against 28.5 A")
        self.assertTrue(c.detail.startswith("Carries 30 A."))
        # A pipe in the sun on a roof is on a roof, with no location said.
        with self.assertRaises(ValueError) as e:
            run(dict(CASE1, rooftop_in_sun="yes", height_above_roof_in=0.5, insulation="THHN"))
        self.assertIn("on a roof is wet inside", str(e.exception))

    def test_case_17_exception_no_1_is_read_one_way_into_the_fans_total(self):
        # RLA 20, fan 15.5: 1.75 x 20 = 35, a standard size; + 15.5 = 50.5, down to 50. No band: before, the whole
        # 50.5 was taken up to 60.
        r = run(dict(B3, volts=460, compressor_rla=20, fan_amps=15.5))
        self.assertEqual(r.answer["breaker or fuse"], "50 A maximum; up to 60 A only where the unit will not start")
        # RLA 6, fan 5: 10.5 up to 15, + 5 = 20, down to 20: the band. 2.25 x 6 + 5 = 18.5, down to 15. A 25 A breaker
        # FAILs, and the 20 A is named as the Exception No. 1 reading, not as Exception No. 2's.
        c = check(run(dict(B3, volts=460, compressor_rla=6, fan_amps=5, device_amps=25, device_type="breaker")),
                  "25 A breaker")
        self.assertEqual(c.state, "fail")
        self.assertIn("the 20 A that holds only if 440.22(A) Exception No. 1 is read into 440.22(B)(1)", c.detail)
        self.assertIn("225 percent still gives no more than 15 A (believed to match 440.22(A) Exception No. 2)",
                      c.detail)
        self.assertNotIn("20 A ceiling", c.detail)
        # RLA 343, fan 0.5, no kind: 600.25 up to a 601 A fuse, + 0.5 = 601.5, down to 601; a breaker goes up to 700,
        # + 0.5, down to 700. 2.25 x 343 + 0.5 = 772.25, down to 700.
        r = run(dict(B3, volts=460, compressor_rla=343, fan_amps=0.5))
        self.assertEqual(r.answer["breaker or fuse"], "600 A maximum; up to 601 A fuse or 700 A breaker is MARGINAL, "
                         "holding only if 440.22(A) Exception No. 1 is read into 440.22(B)(1) or where the unit will "
                         "not start; a fuse up to 700 A only where the unit will not start")
        # Case 15: the step says what the answer says.
        r = run(dict(B3, volts=460, compressor_rla=343))
        step = [s for s in r.steps if s.label == "Breaker or fuse, most it may be"][0]
        self.assertEqual(step.result, "601 A fuse or 700 A breaker maximum")

    def test_unsettled_edition_lines_follow_the_merged_checks(self):
        # Case 3 with a 50 A breaker: 2023 passes (50 A maximum), 2017 is MARGINAL (45 A). The MARGINAL line says so.
        r = run(dict(CASE3, jurisdiction="naperville", device_amps=50, device_type="breaker"))
        self.assertIn("MARGINAL", r.answer)
        self.assertIn("50 A breaker against the branch maximum", r.answer["MARGINAL"])
        # Case 15: 2017's 600 A is the lower maximum and leads, though 2023 says "601 A fuse or 700 A breaker".
        r = run(dict(B3, volts=460, compressor_rla=343, jurisdiction="naperville"))
        self.assertTrue(r.answer["breaker or fuse"].startswith("On the NEC 2017 tables: 600 A maximum"))
        # On a roof in the sun 0.8 in up: 2017 adds 33 C (under 7/8 in), 2023 does not (3/4 in). One wire check,
        # the stricter (2017: 24.22 A, FAIL), and the FAILED line names it.
        r = run(dict(CASE1, location="rooftop", rooftop_in_sun="yes", height_above_roof_in=0.8,
                     insulation="THHN/THWN-2", ambient_c=35, jurisdiction="naperville"))
        c = check(r, "#10 Cu at 75C against 28.5 A")
        self.assertEqual(c.state, "fail")
        self.assertEqual(r.answer["FAILED"], c.name)

    def test_lower_maximum_reads_the_first_figure(self):
        from ohmni_calc.core import _lower_maximum
        self.assertTrue(_lower_maximum("600 A maximum", "601 A fuse or 700 A breaker maximum (240.6(A) has no 601 A "
                                                        "breaker)"))
        self.assertFalse(_lower_maximum("601 A fuse or 700 A breaker maximum", "600 A maximum"))
        self.assertFalse(_lower_maximum("45 A; see the 60 A maximum", "50 A maximum"))

    def test_wire_check_cites_the_rule_the_wire_was_sized_by(self):
        # Worked from the compressor the 125 percent was added: 440.33 with fans, 440.32 alone; 440.35 is the MCA's.
        c = check(run(dict(B3, volts=460, compressor_rla=34.5, fan_amps=1, conductor_size="4")), "#4 Cu")
        self.assertIn("440.33", c.detail)
        self.assertNotIn("440.35", c.detail)
        c = check(run(dict(B3, volts=460, compressor_rla=20, conductor_size="8")), "#8 Cu")
        self.assertIn("440.32", c.detail)
        self.assertIn("440.35", check(run(CASE1), "#10 Cu").detail)

    def test_fan_path_ground_rounds_the_sum_down_and_never_runs_off_the_table(self):
        # Fan 16 over compressor 10.5: 3 x 16 = 48, up to 50; + 10.5 = 60.5, a ceiling, down to 60: #10 Cu (was 70, #8).
        r = run(dict(B3, volts=460, compressor_rla=10.5, fan_amps=16))
        step = [s for s in r.steps if s.label.startswith("Largest device the code could allow")][0]
        self.assertEqual(step.result, "60 A")
        self.assertEqual(r.answer["ground"], "#10 Cu")
        # 3 x 2,100 = 6,300, past the table: 6,000 stands. With a device given the figure is not worked at all.
        run(dict(B3, volts=460, compressor_rla=1000, fan_amps=2100))
        r = run(dict(B3, volts=460, compressor_rla=1000, fan_amps=2100, device_amps=4000, device_type="fuse"))
        self.assertFalse([s for s in r.steps if s.label.startswith("Largest device the code could allow")])

    def test_ground_band_names_the_table_row(self):
        # 2017, RLA 32: 1.75 x 32 = 56, down to 50. #10 holds to the 60 A row, so #8 starts over 60 A, not over 50.
        r = run(dict(B3, volts=460, compressor_rla=32, nec_edition=2017))
        self.assertEqual(r.answer["ground"], "#10 Cu; #8 Cu with a device over 60 A")


class Scope(unittest.TestCase):
    def test_refusals_by_name(self):
        for extra, words in (({"unit_type": "window unit"}, "Part VII"), ({"unit_type": "PTAC"}, "Part VII"),
                             ({"field_added_drive": "yes"}, "drive"), ({"units": 2}, "motor-feeder"),
                             ({"supply_circuits": 2}, "Run each one separately"), ({"duty": "intermittent"}, "continuous"),
                             ({"volts": 2400}, "600")):
            with self.assertRaises(ValueError, msg=extra) as e:
                run(dict(CASE1, **extra))
            self.assertIn(words, str(e.exception), extra)
        with self.assertRaises(ValueError):
            run(dict(B3, volts=460, mca=30))                        # MCA without MOCP
        with self.assertRaises(ValueError):
            run(dict(B3, volts=460, compressor_rla=[20, 20]))       # two compressors and no MCA
        with self.assertRaises(ValueError):
            run(dict(CASE1, notes="hi"))

    def test_rooftop_sun_unknown_is_marginal_and_derated_when_given(self):
        r = run(dict(CASE1, location="rooftop"))
        self.assertEqual(check(r, "#10 Cu at 75C").state, "marginal")
        # 35 C air + 33 C (under 3/4 in in 2023, 7/8 in in 2017) = 68 C. THWN-2 #10 at 90 C = 40 A, corrected by the
        # 310.15(B)(1) formula (310.15(B)(2)(a) in 2017)
        # sqrt((90 - 68) / (90 - 30)) = 0.6055: 40 x 0.6055 = 24.22 A, under 28.5: FAIL, and #8 (55 x 0.6055 = 33.3).
        r = run(dict(CASE1, location="rooftop", rooftop_in_sun="yes", height_above_roof_in=0.5,
                     insulation="THHN/THWN-2", ambient_c=35))
        c = check(r, "#10 Cu at 75C")
        self.assertEqual(c.state, "fail")
        self.assertTrue(c.detail.startswith("Carries 24.22 A."))
        self.assertTrue(r.answer["branch wire"].startswith("#8 Cu"))

    def test_derating_step_cites_each_section_in_full_in_both_editions(self):
        # A shorthand "and (c)" read as 310.15(C)(1) and (c) once 2023 renumbered the sections around it.
        sun = dict(CASE1, location="rooftop", rooftop_in_sun="yes", height_above_roof_in=0.5,
                   insulation="THHN/THWN-2", ambient_c=35)
        want = {2023: "310.15(B)(1), 310.15(C)(1) and 310.15(B)(2)",
                2017: "310.15(B)(2)(a), 310.15(B)(3)(a) and 310.15(B)(3)(c)"}
        for edition, cites in want.items():
            r = run(dict(sun, nec_edition=edition))
            step = [s for s in r.steps if s.formula.startswith("the insulation's column")]
            self.assertEqual(len(step), 1, edition)
            self.assertIn(cites, step[0].formula, edition)
            self.assertNotIn(" and (c)", step[0].formula, edition)

    def test_wet_raceway_refusal_says_where(self):
        for loc, place in (("rooftop", "a raceway on a roof"), ("outdoors", "a raceway outdoors")):
            with self.assertRaises(ValueError) as e:
                run(dict(CASE1, location=loc, rooftop_in_sun="no", insulation="THHN", ambient_c=35))
            self.assertIn(place + " is wet inside", str(e.exception))

    def test_no_judgment_or_reader_words(self):
        for inputs in (CASE1, CASE2, CASE3, dict(CASE1, device_type="breaker")):
            r = run(inputs)
            text = " ".join([s.formula + " " + s.substitution + " " + s.result for s in r.steps] + r.warnings
                            + [c.detail for c in r.checks] + list(r.answer.values()))
            for word in ("right", "safe", "legal", "fine", "OK", "machine", "person"):
                self.assertIsNone(re.search(rf"\b{word}\b", text), word)


class NameplateFixes(unittest.TestCase):
    """Third pass, 2026-12-10: real nameplates from five makers run through the calculator. Each finding reproduced
    first, then worked by hand apart from the calculator."""

    PLATE = dict(B3, volts=230, phase=1, mca=18.1, mocp=30, device_amps=30, device_type="HACR breaker")

    def test_case_18_plate_breaker_abbreviations_allow_an_hacr_breaker(self):
        # CKT BRK, CKT BKR, BKR and CB are a breaker: the plate allows a fuse or an HACR breaker (they read as fuse only).
        for words in ("MAX FUSE OR CKT BRK", "MAX FUSE/CKT BKR", "max fuse/bkr", "MAX FUSE OR CKT BKR SIZE",
                      "max fuse or cb", "Max Fuse or Circuit Breaker"):
            r = run(dict(self.PLATE, mocp_marking=words))
            c = check(r, "30 A HACR breaker against the plate's kind")
            self.assertEqual(c.state, "pass", words)
            self.assertIn("fuse or HACR breaker", c.detail, words)
        # A plain breaker on such a plate still asks for the HACR marking.
        r = run(dict(self.PLATE, mocp_marking="MAX FUSE OR CKT BRK", device_type="breaker"))
        self.assertEqual(check(r, "30 A breaker against the plate's kind").state, "marginal")

    def test_mfa_on_a_ductless_plate_allows_an_hacr_breaker(self):
        # Hospital set H2 ductless condensers print "MFA". The field reads it as a fuse or an HACR breaker of that size.
        for words in ("MFA", "mfa", "MFA 30", "M.F.A."):
            r = run(dict(self.PLATE, mocp_marking=words))
            c = check(r, "30 A HACR breaker against the plate's kind")
            self.assertEqual(c.state, "pass", words)
            self.assertIn("fuse or HACR breaker", c.detail, words)
        # A plain breaker still asks for the HACR marking, and a fuse is allowed.
        r = run(dict(self.PLATE, mocp_marking="MFA", device_type="breaker"))
        self.assertEqual(check(r, "30 A breaker against the plate's kind").state, "marginal")
        r = run(dict(self.PLATE, mocp_marking="MFA", device_type="fuse"))
        self.assertEqual(check(r, "30 A fuse against the plate's kind").state, "pass")
        # Over the marking still fails, and fuse-only words still win.
        r = run(dict(self.PLATE, mocp_marking="MFA", device_amps=35))
        self.assertTrue(any(c.state == "fail" for c in r.checks))
        r = run(dict(self.PLATE, mocp_marking="MFA, fuse only"))
        self.assertEqual(check(r, "30 A HACR breaker against the plate's kind").state, "fail")

    def test_a_breaker_only_plate_fails_a_fuse(self):
        # Fujitsu and Samsung print "Maximum Circuit Breaker" / "Max. Breaker"; Fujitsu's manual says install a
        # breaker of that size. A fuse at the maximum used to pass as "fuse or HACR breaker".
        for words in ("Maximum Circuit Breaker", "Max. Breaker", "MAX. CKT. BKR", "max breaker", "breaker"):
            r = run(dict(self.PLATE, mocp_marking=words, device_type="fuse"))
            c = check(r, "30 A fuse against the plate's kind")
            self.assertEqual(c.state, "fail", words)
            self.assertIn("breaker only", c.detail, words)
            for kind in ("breaker", "HACR breaker"):
                r = run(dict(self.PLATE, mocp_marking=words, device_type=kind))
                self.assertEqual(check(r, f"30 A {kind} against the plate's kind").state, "pass", (words, kind))
        # Fuse and breaker named together, HACR, and MFA still allow a fuse.
        for words in ("MAX FUSE OR CKT BRK", "max fuse/bkr", "HACR", "HACR breaker or fuse", "MFA"):
            r = run(dict(self.PLATE, mocp_marking=words, device_type="fuse"))
            self.assertEqual(check(r, "30 A fuse against the plate's kind").state, "pass", words)

    def test_case_18_fuse_only_words_still_refuse_a_breaker(self):
        # A fuse-only plate never reads as breaker, even where it names the breaker to rule it out.
        for words in ("max fuse", "fuse only", "MAX FUSE SIZE", "time delay fuse", "fuse only, no breaker",
                      "max fuse - not a breaker"):
            r = run(dict(self.PLATE, mocp_marking=words))
            self.assertEqual(check(r, "30 A HACR breaker against the plate's kind").state, "fail", words)
        # MOCP and Maximum Overcurrent Protection do not say which: still asked.
        for words in ("MOCP", "Maximum Overcurrent Protection", "MAX OCPD"):
            with self.assertRaisesRegex(ValueError, "Does the plate say max fuse"):
                run(dict(self.PLATE, mocp_marking=words))

    def test_case_19_maker_rounding_is_not_a_hidden_load(self):
        # Trane THC067E4, 460 V: compressor 7.6 A, fans 1.0 and 4.7 A. 1.25 x 7.6 + 5.7 = 15.2 A; the plate prints 16
        # (rounded up to the whole amp), 0.8 A over: rounding, not a heater. Disconnect 1.15 x 13.3 = 15.3 A, and the
        # current reads the 10 hp row (14 A at 460 V), not 15 hp from a heater counted at the heavy end.
        trane = dict(B3, volts=460, mca=16, mocp=20, mocp_marking="fuse or HACR breaker", compressor_rla=7.6,
                     compressor_lra=52, fan_amps=[1.0, 4.7], fan_hp=["0.4", "1"])
        r = run(trane)
        self.assertFalse([s for s in r.steps if s.label == "The MCA holds more than the motors"])
        step = [s for s in r.steps if s.label == "The MCA against the motors"][0]
        self.assertEqual(step.result, "0.8 A over: the maker's rounding")
        self.assertIn("not a heater or other load", step.formula)
        self.assertTrue(r.answer["disconnect"].startswith("at least 15.3 A, and 10 hp"))
        hp = [s for s in r.steps if s.label == "Horsepower from the current"][0]
        self.assertEqual(hp.result, "10 hp (14 A row)")
        # Lennox LCH242H4V, 230 V: 4 x 13.5 + 6 x 2.4 + 16.7 = 85.1 A of motors; 1.25 x 16.7 + 68.4 = 89.275, printed
        # 90. A 100 A switch against 1.15 x 85.1 = 97.9 A PASSes (it was MARGINAL against 1.15 x 90 = 103.5).
        lennox = dict(B3, volts=230, mca=90, mocp=100, mocp_marking="fuse or HACR breaker", compressor_rla=[13.5] * 4,
                      compressor_lra=[109] * 4, fan_amps=[2.4] * 6 + [16.7], disconnect_amps=100)
        self.assertEqual(check(run(lennox), "100 A disconnect against 97.9 A").state, "pass")
        # Floating point: 1.25 x 12.2 + 12.2 + 3 x 0.6 + 2.8 = 32.05, printed 32.1 (a hidden load by 32.1 > 32.1).
        r = run(dict(B3, volts=575, mca=32.1, mocp=40, compressor_rla=[12.2, 12.2], compressor_lra=[80, 80],
                     fan_amps=[0.6, 0.6, 0.6, 2.8]))
        self.assertFalse([s for s in r.steps if s.label == "The MCA holds more than the motors"])
        # The edge: 0.99 A over is rounding; a whole 1 A over is a load inside the MCA.
        base = dict(B3, volts=460, mocp=25, compressor_rla=10, compressor_lra=60, fan_amps=2)   # motors 14.5 A
        for mca, inside in ((15.49, False), (15.5, True), (20, True)):
            r = run(dict(base, mca=mca))
            self.assertEqual(bool([s for s in r.steps if s.label == "The MCA holds more than the motors"]), inside, mca)

    def test_case_19_a_real_heater_inside_the_mca_is_still_caught(self):
        # Carrier 50HC-04 with an 8.8 kW heater, 460 V: motors 1.25 x 5.8 + 4.5 = 11.75 A against MCA 18.3: 6.55 A
        # inside. Trane THC037E4 with 12 kW: 1.25 x 5.7 + 4.3 = 11.425 against 24: 12.575 A inside.
        for mca, rla, lra, fans in ((18.3, 5.8, 38, [0.5, 4.0]), (24, 5.7, 38, [0.6, 3.7])):
            r = run(dict(B3, volts=460, mca=mca, mocp=25, compressor_rla=rla, compressor_lra=lra, fan_amps=fans))
            self.assertTrue([s for s in r.steps if s.label == "The MCA holds more than the motors"], mca)
            self.assertIn("the MCA holds a load besides the motors", r.answer["disconnect"])

    def test_case_20_heater_amps_settles_the_load_inside_the_mca(self):
        # Carrier 50HC-04 + 8.8 kW, 460 V: motors 5.8 + 0.5 + 4.0 = 10.3 A; heater 10.6 A. Against the MCA:
        # 1.25 x 5.8 + 4.5 + 1.25 x 10.6 = 25 A, over 18.3: nothing else inside it. Disconnect 1.15 x (10.3 + 10.6)
        # = 24.035, shown 24.1 A. Current 20.9 A: the 15 hp row (21 A at 460 V). Locked rotor with the fans marked
        # 2.5 A each: 38 + 5 + 10.6 = 53.6 A, the 7-1/2 hp row (63.5 A). 15 hp, definite: 30 A and 15 hp PASS.
        unit = dict(B3, volts=460, mca=18.3, mocp=20, mocp_marking="fuse or HACR breaker", compressor_rla=5.8,
                    compressor_lra=38, fan_amps=[0.5, 4.0], fan_lra=[2.5, 2.5], heater_amps=10.6,
                    disconnect_amps=30, disconnect_hp=15)
        r = run(unit)
        self.assertEqual(r.answer["disconnect"], "at least 24.1 A, and 15 hp")
        self.assertEqual([s for s in r.steps if s.label == "The MCA against the motors and the heater"][0].result,
                         "nothing else inside it")
        self.assertEqual(check(r, "30 A disconnect against 24.1 A").state, "pass")
        self.assertEqual(check(r, "15 hp disconnect against 15 hp").state, "pass")
        self.assertNotIn("MARGINAL", r.answer)
        self.assertEqual(check(run(dict(unit, disconnect_hp=10)), "10 hp disconnect against 15 hp").state, "fail")
        # An MCA that holds more than the motors and the heater: 40 - 25 = 15 A of another load. Light end
        # 10.3 + 10.6 + 15 / 1.25 = 32.9 A, the 25 hp row (34 A); heavy end 10.3 + 25.6 = 35.9 A, the 30 hp row (40 A).
        # 30 hp: MARGINAL, the other load not known. 15 hp: under the light end, FAIL.
        r = run(dict(unit, mca=40, mocp=45, disconnect_amps=60, disconnect_hp=30))
        self.assertEqual([s for s in r.steps if s.label == "The MCA against the motors and the heater"][0].result,
                         "15 A more inside it")
        c = check(r, "30 hp disconnect against 30 hp")
        self.assertEqual(c.state, "marginal")
        self.assertIn("Read the other load's amps", c.detail)
        self.assertEqual(check(run(dict(unit, mca=40, mocp=45, disconnect_hp=15)), "15 hp disconnect against 25 hp")
                         .state, "fail")

    def test_case_20_heater_amps_is_checked_against_the_mca(self):
        unit = dict(B3, volts=460, mca=18.3, mocp=20, compressor_rla=5.8, compressor_lra=38, fan_amps=[0.5, 4.0])
        with self.assertRaisesRegex(ValueError, "Heater 20 A is over the 18.3 A MCA"):
            run(dict(unit, heater_amps=20))
        with self.assertRaisesRegex(ValueError, "heater_amps without the MCA and MOCP"):
            run(dict(B3, volts=460, compressor_rla=5.8, heater_amps=10.6))
        with self.assertRaisesRegex(ValueError, "heater_amps without the compressor and fan amps"):
            run(dict(B3, volts=460, mca=18.3, mocp=20, heater_amps=10.6))

    def test_case_21_an_estimated_fan_alone_cannot_fail_the_switch(self):
        # Carrier 50HC-04, 230 V 3-ph: compressor 10.4 A, LRA 73; fans 1.0 and 7.4 A, horsepower not given.
        # Current 18.8 A: the 7-1/2 hp row (22 A at 230 V). Fans estimated: 1.0 A is the 1/2 hp row, 20 A locked;
        # 7.4 A the 3 hp row (9.6 A), 64 A locked. 73 + 84 = 157 A: the 10 hp row (162 A). With the fans at their
        # running amps: 73 + 8.4 = 81.4 A, the 5 hp row (92 A), so 7-1/2 hp. A 7-1/2 hp switch: MARGINAL, not FAIL.
        unit = dict(B3, volts=230, mca=21.4, mocp=30, mocp_marking="fuse or HACR breaker", compressor_rla=10.4,
                    compressor_lra=73, fan_amps=[1.0, 7.4], disconnect_amps=30, disconnect_hp="7-1/2")
        c = check(run(unit), "7.5 hp disconnect against 10 hp")
        self.assertEqual(c.state, "marginal")
        self.assertIn("fans 1 and 2's locked-rotor current was estimated", c.detail)
        self.assertIn("it needs 7-1/2 hp", c.detail)
        # The fans' marked locked-rotor current, 4.5 A each: 82 A, the 5 hp row; 7-1/2 hp from the current: PASS.
        self.assertEqual(check(run(dict(unit, fan_lra=[4.5, 4.5])), "7.5 hp disconnect against 7.5 hp").state, "pass")
        # Short even with the fans at their running amps: 5 hp against 7-1/2 hp from the current stays FAIL.
        c = check(run(dict(unit, disconnect_hp=5)), "5 hp disconnect against 10 hp")
        self.assertEqual(c.state, "fail")
        self.assertIn("even with fans 1 and 2 at their running amps", c.detail)

    def test_case_21_no_switch_given_the_answer_says_the_fan_was_estimated(self):
        r = run(dict(B3, volts=230, mca=21.4, mocp=30, compressor_rla=10.4, compressor_lra=73, fan_amps=[1.0, 7.4]))
        self.assertEqual(r.answer["disconnect"], "at least 21.7 A, and 10 hp; fans 1 and 2's locked-rotor current "
                         "estimated from their amps (7-1/2 hp with them at their running amps): read the fan "
                         "horsepower or locked-rotor amps off their plates")

    def test_case_22_a_fan_lra_can_be_left_blank_for_an_unmarked_fan(self):
        # Trane THC037E3, 230 V: the condenser fan marks 2.4 A locked rotor, the blower marks none. Fan 1 is the
        # marked 2.4 A; fan 2 (7.3 A) is the 3 hp row at 230 V, 64 A locked, estimated and named.
        unit = dict(B3, volts=230, mca=24, mocp=30, compressor_rla=11.6, compressor_lra=73, fan_amps=[1.5, 7.3])
        for blank in (None, "", "not marked"):
            r = run(dict(unit, fan_lra=[2.4, blank]))
            step = [s for s in r.steps if s.label == "Fan locked-rotor current"][0]
            self.assertEqual(step.substitution, "fan 1: 2.4 A marked; fan 2: 3 hp (estimated from its 7.3 A), 64 A")
            self.assertIn("fan 2's locked-rotor current estimated", r.answer["disconnect"])
        r = run(dict(unit, fan_hp=[None, "1"]))
        self.assertIn("fan 2: 1 hp (given)", [s for s in r.steps if s.label == "Fan locked-rotor current"][0]
                      .substitution)
        with self.assertRaisesRegex(ValueError, "one for each fan"):
            run(dict(unit, fan_lra=[2.4]))
        with self.assertRaisesRegex(ValueError, "more than zero"):
            run(dict(unit, fan_lra=[2.4, 0]))

    def test_case_23_a_dual_rated_plate_asks_for_the_supply_voltage(self):
        unit = dict(B3, mca=21.4, mocp=30)
        for volts in ("208/230", "208-230", "208/230 V"):
            with self.assertRaises(ValueError) as e:
                run(dict(unit, volts=volts))
            self.assertIn("dual-rated plate", str(e.exception), volts)
            self.assertIn("Give the voltage this job supplies, 208 or 230", str(e.exception), volts)
            self.assertNotIn("line to neutral", str(e.exception), volts)
        # A line-to-neutral pair keeps its own question.
        for volts in ("277/480", "120/208", "120/240"):
            with self.assertRaisesRegex(ValueError, "line to neutral"):
                run(dict(unit, volts=volts))


def step(r, label):
    hits = [s for s in r.steps if s.label == label]
    assert len(hits) == 1, [s.label for s in r.steps]
    return hits[0]


class RooftopGaps(unittest.TestCase):
    """Fourth pass, 2026-12-10: single-phase fans inside a three-phase unit, and the maker's published disconnect
    figures. Numbers only from the makers' public literature; each source named where it is used."""

    # Trane THC037E3, 230 V 3-ph. https://elibrary.tranetechnologies.com/public/commercial-hvac/Literature/
    # Product%20Catalog/RT-PRC048R-EN_12202022.pdf Table 26 (page 51): compressor RLA 11.6, LRA 73; condenser fan
    # single-phase, 1.5 A, 2.4 A locked rotor. Table 27 (page 52): blower single-phase, 7.3 A, no locked rotor marked.
    T037 = dict(B3, volts=230, mca=24, mocp=30, compressor_rla=11.6, compressor_lra=73, fan_amps=[1.5, 7.3],
                fan_lra=[2.4, None])
    # Carrier 50HC-04, 230 V 3-ph. https://www.shareddocs.com/hvac/docs/1009/Public/07/50HC-11PD.pdf Table 68
    # (page 73) components; Table 76 (page 76) MCA 21.4, MOCP 30, disconnect FLA 22, LRA 82.
    C04 = dict(B3, volts=230, mca=21.4, mocp=30, mocp_marking="fuse or HACR breaker", compressor_rla=10.4,
               compressor_lra=73, fan_amps=[1.0, 7.4])
    # Carrier 50HC-04 with an 8.8 kW heater, 460 V 3-ph. Same source, Tables 68 and 78 (pages 73, 78): MCA 18.3,
    # MOCP 20, heater 10.6 A, disconnect FLA 17, LRA 43.
    C04H = dict(B3, volts=460, mca=18.3, mocp=20, mocp_marking="fuse or HACR breaker", compressor_rla=5.8,
                compressor_lra=38, fan_amps=[0.5, 4.0], heater_amps=10.6)

    def test_case_24_single_phase_fans_read_the_single_phase_tables(self):
        # Trane THC037E3: the blower's 7.3 A on Table 430.248 at 230 V is the 1 hp row (8.0 A); Table 430.251(A) at
        # 230 V, 1 hp, 48 A locked. On the three-phase tables it was the 3 hp row (9.6 A), 64 A. Locked-rotor sum
        # 73 + 2.4 + 48 = 123.4 A: the 7-1/2 hp row (127 A at 230 V), was 139.4 A, the 10 hp row (162 A). Current
        # 11.6 + 1.5 + 7.3 = 20.4 A: the 7-1/2 hp row (22 A). Disconnect 7-1/2 hp, was 10 hp.
        r = run(dict(self.T037, fan_phase=[1, 1]))
        self.assertEqual(step(r, "Fan locked-rotor current").substitution,
                         "fan 1: 2.4 A marked; fan 2: single-phase, 1 hp (estimated from its 7.3 A), 48 A")
        self.assertEqual(step(r, "Horsepower from the locked-rotor current").result, "7-1/2 hp (127 A row)")
        self.assertTrue(r.answer["disconnect"].startswith("at least 23.5 A, and 7-1/2 hp; fan 2's locked-rotor"))
        s = step(r, "Single-phase fans in a three-phase unit")
        self.assertEqual(s.result, "added at full value")
        self.assertIn("Tables 430.248 and 430.251(A)", s.formula)
        self.assertIn("as if every single-phase fan sat on the same two lines", s.formula)
        # A 7-1/2 hp switch: enough, MARGINAL only for the blower's estimate (was MARGINAL against 10 hp).
        c = check(run(dict(self.T037, fan_phase=[1, 1], disconnect_hp="7-1/2")), "7.5 hp disconnect against 7.5 hp")
        self.assertEqual(c.state, "marginal")
        self.assertIn("Enough on the estimate", c.detail)
        # Not said: the unit's phase, as before.
        self.assertTrue(run(self.T037).answer["disconnect"].startswith("at least 23.5 A, and 10 hp"))
        self.assertTrue(run(dict(self.T037, fan_phase=[None, "three"])).answer["disconnect"]
                        .startswith("at least 23.5 A, and 10 hp"))
        # The blower's horsepower given: 1 hp on Table 430.251(A), 48 A, no estimate.
        r = run(dict(self.T037, fan_phase=["single", "single-phase"], fan_hp=[None, "1"]))
        self.assertIn("fan 2: single-phase, 1 hp (given), 48 A", step(r, "Fan locked-rotor current").substitution)
        self.assertEqual(r.answer["disconnect"], "at least 23.5 A, and 7-1/2 hp")
        # The 2017 tables read the same rows.
        self.assertTrue(run(dict(self.T037, fan_phase=[1, 1], nec_edition=2017)).answer["disconnect"]
                        .startswith("at least 23.5 A, and 7-1/2 hp"))

    def test_case_24_single_phase_fan_over_240_volts(self):
        # The single-phase tables print no column over 240 V: the 230 V column at 230/460 (or 230/575).
        # Trane THC067E4, 460 V (same source, Tables 26 and 27, pages 51-52): blower 4.7 A is 9.4 A at 230 V, the
        # 1-1/2 hp row (10 A), 60 A locked at 230 V, 30 A at 460. Was 3 hp on the three-phase table (4.8 A), 32 A.
        r = run(dict(B3, volts=460, mca=16, mocp=20, compressor_rla=7.6, compressor_lra=52, fan_amps=[1.0, 4.7],
                     fan_lra=[2.2, None], fan_phase=[1, 1]))
        self.assertEqual(step(r, "Fan locked-rotor current").substitution,
                         "fan 1: 2.2 A marked; fan 2: single-phase, 1-1/2 hp (estimated from its 4.7 A), 30 A")
        s = step(r, "Single-phase fans in a three-phase unit")
        self.assertIn("the 230 V column is read at 230/460 of its current", s.formula)
        self.assertIn("inferred, not printed", s.formula)
        # Trane THC037E4 with 12 kW, 460 V: blower 3.7 A is 7.4 A at 230 V, the 1 hp row, 48 / 2 = 24 A.
        r = run(dict(B3, volts=460, mca=24, mocp=25, compressor_rla=5.7, compressor_lra=38, fan_amps=[0.6, 3.7],
                     fan_lra=[1.3, None], fan_phase=[1, 1], heater_amps=14.4))
        self.assertIn("fan 2: single-phase, 1 hp (estimated from its 3.7 A), 24 A",
                      step(r, "Fan locked-rotor current").substitution)
        # Trane YHC067EW, 575 V: blower 3.8 A is 9.5 A at 230 V, the 1-1/2 hp row, 60 x 230/575 = 24 A.
        r = run(dict(B3, volts=575, mca=12, mocp=15, compressor_rla=5.3, compressor_lra=38.9, fan_amps=[0.8, 3.8],
                     fan_lra=[2.0, None], fan_phase=[1, 1]))
        self.assertIn("fan 2: single-phase, 1-1/2 hp (estimated from its 3.8 A), 24 A",
                      step(r, "Fan locked-rotor current").substitution)
        self.assertIn("230/575", step(r, "Single-phase fans in a three-phase unit").formula)

    def test_case_24_fan_phase_refusals(self):
        with self.assertRaisesRegex(ValueError, "three-phase on a single-phase unit"):
            run(dict(B3, phase=1, volts=230, mca=18.1, mocp=30, compressor_rla=14.1, fan_amps=[0.5], fan_phase=[3]))
        with self.assertRaisesRegex(ValueError, "one for each fan"):
            run(dict(self.T037, fan_phase=[1]))
        with self.assertRaisesRegex(ValueError, "single-phase or three-phase"):
            run(dict(self.T037, fan_phase=[1, 2]))
        # 200 V: Table 430.251(A) has no 200 V column, so an estimated single-phase fan leaves the horsepower open.
        r = run(dict(self.T037, volts=200, fan_phase=[1, 1]))
        self.assertIn("horsepower from the maker", r.answer["disconnect"])

    def test_case_25_the_makers_disconnect_figures_settle_the_switch(self):
        # Carrier 50HC-04, 230 V: FLA 22 is the 7-1/2 hp row (22 A, Table 430.250 at 230 V); LRA 82 the 5 hp row
        # (92 A, Table 430.251(B)). 7-1/2 hp. A 30 A, 7-1/2 hp switch PASSes; worked from the components the fans
        # were estimated (157 A, 10 hp) and it was MARGINAL.
        unit = dict(self.C04, disconnect_amps=30, disconnect_hp="7-1/2")
        self.assertEqual(check(run(unit), "7.5 hp disconnect against 10 hp").state, "marginal")
        r = run(dict(unit, disconnect_fla=22, disconnect_lra=82))
        self.assertEqual(check(r, "30 A disconnect against 22 A").state, "pass")
        self.assertEqual(check(r, "7.5 hp disconnect against 7.5 hp").state, "pass")
        self.assertNotIn("MARGINAL", r.answer)
        self.assertEqual(r.answer["disconnect"], "at least 22 A, and 7-1/2 hp, from the maker's disconnect figures "
                                                 "(FLA 22 A, LRA 82 A)")
        s = step(r, "The maker's disconnect figures")
        self.assertIn("110.3(B)", s.formula)
        self.assertEqual(s.substitution, "FLA 22 A, LRA 82 A")
        self.assertFalse([s for s in r.steps if s.label == "Fan locked-rotor current"])
        self.assertEqual(check(run(dict(unit, disconnect_fla=22, disconnect_lra=82, disconnect_hp=5)),
                               "5 hp disconnect against 7.5 hp").state, "fail")
        # MCA and MOCP only: the range and "horsepower not checked" give way to the maker's figures.
        plate = dict(B3, volts=230, mca=21.4, mocp=30)
        self.assertIn("not checked", run(plate).answer["disconnect"])
        self.assertTrue(run(dict(plate, disconnect_fla=22, disconnect_lra=82)).answer["disconnect"]
                        .startswith("at least 22 A, and 7-1/2 hp"))

    def test_case_25_the_makers_figures_replace_the_heater_assumption(self):
        # Carrier 50HC-04 + 8.8 kW, 460 V: worked with the heater running with every motor, 1.15 x 20.9 = 24.1 A.
        # Carrier's figure is 17 A (heat and cooling not together). FLA 17 is the 15 hp row (21 A at 460 V); LRA
        # 43 the 5 hp row (46 A). A 20 A, 15 hp switch: short of 24.1 A worked (MARGINAL, listed unfused only), PASS
        # against the maker's 17 A.
        unit = dict(self.C04H, disconnect_amps=20, disconnect_hp=15)
        self.assertEqual(check(run(unit), "20 A disconnect against 24.1 A").state, "marginal")
        r = run(dict(unit, disconnect_fla=17, disconnect_lra=43))
        self.assertEqual(r.answer["disconnect"], "at least 17 A, and 15 hp, from the maker's disconnect figures "
                                                 "(FLA 17 A, LRA 43 A)")
        self.assertEqual(check(r, "20 A disconnect against 17 A").state, "pass")
        self.assertEqual(check(r, "15 hp disconnect against 15 hp").state, "pass")
        self.assertNotIn("MARGINAL", r.answer)
        self.assertFalse([s for s in r.steps if s.label.startswith("The MCA against")])
        # The heater with no compressor data is allowed when the maker's figures are given.
        r = run(dict(B3, volts=460, mca=18.3, mocp=20, heater_amps=10.6, disconnect_fla=17, disconnect_lra=43))
        self.assertTrue(r.answer["disconnect"].startswith("at least 17 A, and 15 hp"))

    def test_case_25_refusals(self):
        with self.assertRaisesRegex(ValueError, "disconnect_fla without disconnect_lra"):
            run(dict(self.C04, disconnect_fla=22))
        with self.assertRaisesRegex(ValueError, "disconnect_lra without disconnect_fla"):
            run(dict(self.C04, disconnect_lra=82))
        with self.assertRaisesRegex(ValueError, "disconnect_lra 20 A is under disconnect_fla 22 A"):
            run(dict(self.C04, disconnect_fla=22, disconnect_lra=20))
        # Over 1.15 x MCA: 1.15 x 21.4 = 24.61; 26 is past that and the half amp of printing.
        with self.assertRaisesRegex(ValueError, "over 1.15 x the 21.4 A MCA"):
            run(dict(self.C04, disconnect_fla=26, disconnect_lra=82))
        # Under the least the summed current can be: Carrier 50TC-17 230 V (50TC-15PD Table 35, page 49), MCA
        # 79.1; a compressor's 29.5 A RLA read as the FLA: (79.1 - 1) / 1.25 = 62.48.
        with self.assertRaisesRegex(ValueError, "under the least the unit's summed current can be"):
            run(dict(B3, volts=230, mca=79.1, mocp=100, disconnect_fla=29.5, disconnect_lra=195))
        # Under the compressor and fan amps given: 10.4 + 1.0 + 7.4 = 18.8.
        with self.assertRaisesRegex(ValueError, "under the 18.8 A the compressor and fan amps add to"):
            run(dict(self.C04, disconnect_fla=18, disconnect_lra=82))
        with self.assertRaisesRegex(ValueError, "two figures in one"):
            run(dict(self.C04, disconnect_fla="22/25", disconnect_lra=82))

    def test_case_25_a_summed_current_is_held_to_115_percent(self):
        # Carrier 50HC-08, 230 V (50HC-11PD Tables 68 and 76): compressors 13.6 + 13.6, fans 1.5 + 1.5 + 10 = 40.2 A.
        # Carrier prints FLA 46 (1.15 x 40.2 = 46.23). Given 40.2, the bare sum: under 1.15 x 40.2 less half an amp,
        # so it reads as the summed current and the switch is held to 1.15 x 40.2 = 46.23, shown 46.3 A.
        unit = dict(B3, volts=230, mca=43.6, mocp=50, compressor_rla=[13.6, 13.6], compressor_lra=[83, 83],
                    fan_amps=[1.5, 1.5, 10.0], disconnect_lra=245)
        r = run(dict(unit, disconnect_fla=40.2))
        self.assertTrue(r.answer["disconnect"].startswith("at least 46.3 A, and 20 hp"))
        self.assertIn("reads as the summed current", step(r, "Disconnect amps").formula)
        self.assertTrue(run(dict(unit, disconnect_fla=46)).answer["disconnect"].startswith("at least 46 A, and 20 hp"))


# Carrier's published disconnect FLA and LRA, with the MCA, MOCP and components of the same row. Carrier 50HC:
# https://www.shareddocs.com/hvac/docs/1009/Public/07/50HC-11PD.pdf Tables 68/70/72 (pages 73-74), Tables 76/78/80
# (pages 76, 78, 80). Carrier 50TC: https://www.shareddocs.com/hvac/docs/1009/Public/05/50TC-15PD.pdf Tables 33-34
# (pages 47-48), Tables 35 and 38 (pages 49, 52). Horsepower worked by hand: the row at or above the FLA on Table
# 430.250 (Table 430.248 on 1-ph) and at or above the LRA on Table 430.251(B) (430.251(A)), the larger. Rows used:
# 230 V 3-ph full load 7-1/2 hp 22, 10 hp 28, 15 hp 42, 20 hp 54, 40 hp 104; locked rotor 5 hp 92, 20 hp 290,
# 40 hp 580. 460 V full load 7-1/2 hp 11, 10 hp 14, 15 hp 21, 40 hp 52, 50 hp 65; locked rotor 5 hp 46, 15 hp 116,
# 40 hp 290, 50 hp 363. 575 V full load 7-1/2 hp 9, 10 hp 11, 30 hp 32, 40 hp 41; locked rotor 7-1/2 hp 50.8,
# 40 hp 232. 230 V 1-ph full load 5 hp 28, 7-1/2 hp 40; locked rotor 3 hp 102.
CARRIER_DISC = [
    # (volts, phase, MCA, MOCP, RLA, LRA, fans, heater, disconnect FLA, LRA, hp by hand)
    (230, 1, 29.2, 45, [16.6], [79], [1.0, 7.4], None, 29, 88, "7-1/2"),          # 50HC-04: 7-1/2 (40) / 3 (102)
    (230, 3, 21.4, 30, [10.4], [73], [1.0, 7.4], None, 22, 82, "7-1/2"),          # 50HC-04: 7-1/2 (22) / 5 (92)
    (460, 3, 11.8, 15, [5.8], [38], [0.5, 4.0], None, 12, 43, "10"),              # 50HC-04: 10 (14) / 5 (46)
    (575, 3, 9.3, 15, [3.8], [37], [0.5, 4.0], None, 10, 42, "10"),               # 50HC-04: 10 (11) / 7-1/2 (50.8)
    (460, 3, 18.3, 20, [5.8], [38], [0.5, 4.0], 10.6, 17, 43, "15"),              # 50HC-04 + heat: 15 (21) / 5 (46)
    (460, 3, 13.1, 20, [7.0], [52], [0.9, 3.4], None, 13, 82, "15"),              # 50HC-06: 10 (14) / 15 (116)
    (230, 3, 43.6, 50, [13.6, 13.6], [83, 83], [1.5, 1.5, 10.0], None, 46, 245, "20"),       # 50HC-08: 20 / 20
    (460, 3, 17.9, 20, [6.1, 6.1], [41, 41], [0.8, 0.8, 2.6], None, 19, 95, "15"),           # 50HC-08: 15 / 15
    (230, 3, 79.1, 100, [29.5, 30.1], [195, 225], [1.5] * 3 + [7.5], None, 82, 485, "40"),   # 50TC-17: 40 / 40
    (460, 3, 41.7, 50, [14.7, 16.7], [95, 114], [0.9] * 3 + [3.4], None, 43, 243, "40"),     # 50TC-17: 40 / 40
    (575, 3, 32.1, 40, [12.2, 12.2], [80, 80], [0.6] * 3 + [2.8], None, 33, 188, "40"),      # 50TC-17: 40 / 40
    (460, 3, 52.9, 60, [18.6, 18.6], [125, 125], [0.9] * 4 + [7.4], None, 55, 299, "50"),    # 50TC-28: 50 / 50
]


class CarrierDisconnectFigures(unittest.TestCase):
    def test_every_carrier_row_reads_the_makers_figures(self):
        for volts, ph, mca, mocp, rla, lra, fans, heat, fla, dlra, hp in CARRIER_DISC:
            plate = dict(B3, volts=volts, phase=ph, mca=mca, mocp=mocp, disconnect_fla=fla, disconnect_lra=dlra)
            full = dict(plate, compressor_rla=rla, compressor_lra=lra, fan_amps=fans)
            if heat:
                full["heater_amps"] = heat
            want = f"at least {fla} A, and {hp} hp, from the maker's disconnect figures (FLA {fla} A, LRA {dlra} A)"
            for inputs in (plate, full):
                self.assertEqual(run(inputs).answer["disconnect"], want, (volts, mca))
            # A switch at the figure's amps and the hand horsepower PASSes, with nothing MARGINAL.
            r = run(dict(full, disconnect_amps=fla, disconnect_hp=hp))
            self.assertEqual(check(r, f"{fla} A disconnect against {fla} A").state, "pass", (volts, mca))
            self.assertNotIn("MARGINAL", r.answer, (volts, mca))
            self.assertNotIn("FAILED", r.answer, (volts, mca))


# Real units from the makers' public product literature, numbers only, collected 2026-12-10. Each one: the device at
# the marked MOCP of the kind the plate allows PASSes; the wire at the 60 C and the 75 C lug columns and the ground
# were worked by hand from the MCA (Table 310.15(B)(16): copper #14 15/20, #12 20/25, #10 30/35, #8 40/50, #6 55/65,
# #3 85/100, #2 95/115, 2/0 145/175 at 60/75 C; Table 250.122 copper 15 A #14, 20 A #12, 60 A #10, 100 A #8, 200 A
# #6, never larger than the phase wire); and a single-compressor unit's MCA worked by 440.33 sits within the maker's
# rounding of the printed MCA. A unit with no heater reads no load hidden inside its MCA.
REAL = {
    # Carrier 24ACC636A003, 230 V 1-ph. https://www.shareddocs.com/hvac/docs/1009/Public/0B/24ACC6-8PD.pdf page 8.
    "carrier_24acc636": dict(volts=230, phase=1, mca=18.1, mocp=30, mark="MAX FUSE OR CKT BRK", rla=[14.1],
                             lra=[77], fans=[0.5], w60="#12", w75="#14", ground="#12 Cu", worked=18.125),
    # Goodman GSX160601F, 230 V 1-ph. https://apps.goodmanmfg.com/brochures/files/6062166241d6dSS-GSX16.pdf pages 3-4.
    "goodman_gsx160601": dict(volts=230, phase=1, mca=29.6, mocp=50, mark="max fuse or HACR breaker", rla=[21.4],
                              lra=[135], fans=[2.8], w60="#10", w75="#10", ground="#10 Cu", worked=29.55),
    # Goodman GSX16S181A, 230 V 1-ph (15 A floor). Same source, pages 3-4.
    "goodman_gsx16s181": dict(volts=230, phase=1, mca=8.5, mocp=15, mark="max fuse or HACR breaker", rla=[6.0],
                              lra=[37.5], fans=[0.95], w60="#14", w75="#14", ground="#14 Cu", worked=8.45),
    # Carrier 50HC-04, 230 V 3-ph. https://www.shareddocs.com/hvac/docs/1009/Public/07/50HC-11PD.pdf pages 73-76.
    "carrier_50hc04_230": dict(volts=230, phase=3, mca=21.4, mocp=30, mark="fuse or HACR breaker", rla=[10.4],
                               lra=[73], fans=[1.0, 7.4], w60="#10", w75="#12", ground="#10 Cu", worked=21.4),
    # Carrier 50HC-04, 575 V 3-ph, the blower larger than the compressor. Same source, pages 73-80.
    "carrier_50hc04_575": dict(volts=575, phase=3, mca=9.3, mocp=15, mark="fuse or HACR breaker", rla=[3.8],
                               lra=[37], fans=[0.5, 4.0], w60="#14", w75="#14", ground="#14 Cu", worked=9.3),
    # Carrier 50HC-04 with an 8.8 kW heater, 460 V 3-ph: the heating row. Same source, pages 73-78.
    "carrier_50hc04_heat": dict(volts=460, phase=3, mca=18.3, mocp=20, mark="fuse or HACR breaker", rla=[5.8],
                                lra=[38], fans=[0.5, 4.0], w60="#12", w75="#14", ground="#12 Cu", heater=10.6),
    # Carrier 50TC-17, 460 V 3-ph, two compressors. https://www.shareddocs.com/hvac/docs/1009/Public/05/50TC-15PD.pdf
    # pages 47-49.
    "carrier_50tc17_460": dict(volts=460, phase=3, mca=41.7, mocp=50, mark="fuse or HACR breaker", rla=[14.7, 16.7],
                               lra=[95, 114], fans=[0.9, 0.9, 0.9, 3.4], w60="#6", w75="#8", ground="#10 Cu"),
    # Trane THC067E4, 460 V 3-ph. https://elibrary.tranetechnologies.com/public/commercial-hvac/Literature/
    # Product%20Catalog/RT-PRC048R-EN_12202022.pdf pages 50-52.
    "trane_thc067e4": dict(volts=460, phase=3, mca=16, mocp=20, mark="max fuse size or max circuit breaker",
                           rla=[7.6], lra=[52], fans=[1.0, 4.7], w60="#12", w75="#14", ground="#12 Cu", worked=15.2),
    # Trane YHC067EW, 575 V 3-ph. Same source, pages 50-52.
    "trane_yhc067ew": dict(volts=575, phase=3, mca=12, mocp=15, mark="max fuse size or max circuit breaker",
                           rla=[5.3], lra=[38.9], fans=[0.8, 3.8], w60="#14", w75="#14", ground="#14 Cu",
                           worked=11.225),
    # Daikin DP14UM48, 230 V 3-ph: an MCA from test data, 0.925 A over the worked figure.
    # https://www.daikinac.com/docs/default-source/dp14um---m-series/ss-dp14umc.pdf page 3.
    "daikin_dp14um48": dict(volts=230, phase=3, mca=24.7, mocp=35, mark="max fuse or HACR breaker", rla=[13.1],
                            lra=[83.1], fans=[2.0, 5.4], w60="#10", w75="#12", ground="#10 Cu", worked=23.775),
    # Lennox LCH242H4V, 460 V 3-ph, four compressors, the 7-1/2 hp blower the largest motor.
    # https://www.lennox.com/dA/a143377bac/ehb_lch_dbox_2309.pdf page 37.
    "lennox_lch242_460": dict(volts=460, phase=3, mca=54, mocp=60, mark="HACR breaker or fuse", rla=[8] * 4,
                              lra=[59] * 4, fans=[1.3] * 6 + [11], w60="#6", w75="#6", ground="#10 Cu"),
    # Lennox LCH360H4V, 230 V 3-ph, four compressors: over 100 A, so the 75 C column either way. Same source, page 41.
    "lennox_lch360_230": dict(volts=230, phase=3, mca=153, mocp=175, mark="HACR breaker or fuse", rla=[25] * 4,
                              lra=[164] * 4, fans=[2.4] * 6 + [30.8], w60="2/0", w75="2/0", ground="#6 Cu"),
}


class RealUnits(unittest.TestCase):
    def unit(self, key):
        u = REAL[key]
        plate = dict(B3, volts=u["volts"], phase=u["phase"], mca=u["mca"], mocp=u["mocp"], mocp_marking=u["mark"],
                     compressor_rla=u["rla"], compressor_lra=u["lra"], fan_amps=u["fans"])
        r = run(dict(plate, device_amps=u["mocp"], device_type="HACR breaker"))
        self.assertEqual(check(r, f"{fmt_a(u['mocp'])} HACR breaker against the plate's kind").state, "pass", key)
        self.assertEqual(check(r, f"{fmt_a(u['mocp'])} HACR breaker against {fmt_a(u['mocp'])} MOCP").state, "pass",
                         key)
        self.assertNotIn("FAILED", r.answer, key)
        col60 = "75C" if u["mca"] > 100 else "60C"
        self.assertTrue(r.answer["branch wire"].startswith(f"{u['w60']} Cu at {col60}"), (key, r.answer["branch wire"]))
        self.assertEqual(r.answer["ground"], u["ground"], key)
        r75 = run(dict(plate, terminals_marked_75c="yes"))
        self.assertTrue(r75.answer["branch wire"].startswith(f"{u['w75']} Cu at 75C"), (key, r75.answer["branch wire"]))
        hidden = bool([s for s in r.steps if s.label == "The MCA holds more than the motors"])
        self.assertEqual(hidden, "heater" in u, key)
        if "worked" in u:
            # 440.33 from the compressor and fans, apart from the calculator: within the maker's rounding of the MCA.
            hi = max(u["rla"] + u["fans"])
            by_hand = 1.25 * hi + sum(u["rla"] + u["fans"]) - hi
            self.assertAlmostEqual(by_hand, u["worked"], places=6)
            self.assertTrue(-0.05 - 1e-9 <= u["mca"] - by_hand < 1.0, key)
            w = run({k: v for k, v in plate.items() if k not in ("mca", "mocp", "mocp_marking")})
            self.assertEqual(w.answer["wire sized from"], f"{_two(by_hand)} A worked from the compressor and fans "
                             "(440.33)", key)
        if "heater" in u:
            r = run(dict(plate, heater_amps=u["heater"]))
            self.assertFalse([s for s in r.steps if s.label == "The MCA holds more than the motors"], key)

    def test_carrier_24acc636_230_1(self):
        self.unit("carrier_24acc636")

    def test_goodman_gsx160601_230_1(self):
        self.unit("goodman_gsx160601")

    def test_goodman_gsx16s181_230_1(self):
        self.unit("goodman_gsx16s181")

    def test_carrier_50hc04_230_3(self):
        self.unit("carrier_50hc04_230")

    def test_carrier_50hc04_575_3(self):
        self.unit("carrier_50hc04_575")

    def test_carrier_50hc04_heater_460_3(self):
        self.unit("carrier_50hc04_heat")

    def test_carrier_50tc17_two_compressors_460_3(self):
        self.unit("carrier_50tc17_460")

    def test_trane_thc067e4_460_3(self):
        self.unit("trane_thc067e4")

    def test_trane_yhc067ew_575_3(self):
        self.unit("trane_yhc067ew")

    def test_daikin_dp14um48_230_3(self):
        self.unit("daikin_dp14um48")

    def test_lennox_lch242_four_compressors_460_3(self):
        self.unit("lennox_lch242_460")

    def test_lennox_lch360_four_compressors_230_3(self):
        self.unit("lennox_lch360_230")


def fmt_a(amps):
    return f"{amps:g} A"


def _two(x):
    """The worksheet's figure: at most two places, trailing zeros dropped (18.125 shows 18.13)."""
    return f"{round(x + 1e-9, 2):g}"


class LocalCodes(unittest.TestCase):
    def test_glen_ellyn_rooftop_emt_and_pvc_fail_rigid_does_not(self):
        for method in ("EMT", "PVC"):
            r = run(dict(CASE1, jurisdiction="glen ellyn", wiring_method=method, location="rooftop"))
            c = check(r, "Wiring method in Glen Ellyn")
            self.assertEqual(c.state, "fail", method)
            self.assertIn("on a roof", c.detail)
        r = run(dict(CASE1, jurisdiction="glen ellyn", wiring_method="RMC", location="rooftop"))
        self.assertNotEqual(check(r, "Wiring method in Glen Ellyn").state, "fail")

    def test_chicago_flex_at_the_unit(self):
        self.assertEqual(check(run(dict(CASE1, jurisdiction="chicago", wiring_method="LFMC", length_ft=8)),
                               "Wiring method in Chicago").state, "fail")
        # No length: MARGINAL, held while Chicago's wiring-method table waits on its own sign-off.
        c = check(run(dict(CASE1, jurisdiction="chicago", wiring_method="LFMC")), "Wiring method in Chicago")
        self.assertIn(c.state, ("marginal", "hold"))
        self.assertIn("MARGINAL. How long is the LFMC?", c.detail)
        r = run(dict(CASE1, jurisdiction="chicago", wiring_method="LFMC", length_ft=4))
        self.assertNotEqual(check(r, "Wiring method in Chicago").state, "fail")

    def test_aluminum_where_banned_fails(self):
        r = run(dict(CASE1, material="al", jurisdiction="darien"))
        self.assertEqual(check(r, "Aluminum in Darien").state, "fail")


class MarkingNotAStandardSize(unittest.TestCase):
    """Hand case 26. No breaker or fuse is rated 47 A (240.6(A): 40, 45, 50). A plate marked MOCP 47 leaves 45 A
    as the largest device, on 2017 and 2023 alike, and the device check still holds to the 47 A marking."""
    PLATE = dict(B3, volts=460, mca=38, mocp=47, mocp_marking="fuse or HACR breaker")

    def test_a_47_amp_marking_names_45_with_the_marking(self):
        for ed in (2017, 2023):
            r = run(dict(self.PLATE, nec_edition=ed))
            self.assertEqual(r.answer["breaker or fuse"], "45 A maximum, fuse or HACR breaker (the plate marks 47 A; "
                             "45 A is the largest standard size at or under it)", ed)
            step = [s for s in r.steps if s.label == "Breaker or fuse, most it may be"][0]
            self.assertEqual(step.result, "45 A maximum")
            self.assertIn("MOCP 47 A", step.substitution)
            self.assertIn("(plate marks 47 A)", r.figure_svg)

    def test_pass_and_fail_still_hold_to_the_marking(self):
        self.assertTrue(check(run(dict(self.PLATE, device_amps=45, device_type="HACR breaker")),
                              "45 A HACR breaker against 47 A MOCP").passed)
        self.assertTrue(check(run(dict(self.PLATE, device_amps=47, device_type="fuse")),
                              "47 A fuse against 47 A MOCP").passed)
        c = check(run(dict(self.PLATE, device_amps=50, device_type="fuse")), "50 A fuse against 47 A MOCP")
        self.assertEqual(c.state, "fail")
        self.assertIn("no next size up", c.detail)

    def test_an_exact_standard_marking_prints_as_marked(self):
        for ed in (2017, 2023):
            r = run(dict(self.PLATE, mocp=45, nec_edition=ed))
            self.assertEqual(r.answer["breaker or fuse"], "45 A maximum, fuse or HACR breaker", ed)
        self.assertEqual(run(CASE1).answer["breaker or fuse"], "45 A maximum, fuse only")

    def test_the_edition_list_decides_a_small_marking(self):
        # MCA 9, MOCP 12: 2023 lists a 10 A rating (240.6(A)); 2017 has 10 A only as a fuse-only rating.
        small = dict(self.PLATE, mca=9, mocp=12)
        self.assertEqual(run(dict(small, nec_edition=2023)).answer["breaker or fuse"], "10 A maximum, fuse or HACR "
                         "breaker (the plate marks 12 A; 10 A is the largest standard size at or under it)")
        self.assertEqual(run(dict(small, nec_edition=2017)).answer["breaker or fuse"], "10 A maximum, fuse or HACR "
                         "breaker (the plate marks 12 A; 10 A is the largest standard fuse size at or under it)")


if __name__ == "__main__":
    unittest.main()
