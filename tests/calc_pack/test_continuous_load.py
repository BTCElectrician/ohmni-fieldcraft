"""Hand-checked cases for continuous load. Run: python3 -m unittest discover -s tests"""
import unittest

import ohmni_calc
from ohmni_calc import tables


class ContinuousLoad(unittest.TestCase):
    def test_driver_watts_use_supplied_total_power_factor_before_rounding(self):
        base = dict(count=50, driver_volts=120, circuit_amps=20, noncontinuous_amps=0,
                    material="cu", wiring_method="raceway")
        r = ohmni_calc.run("continuous-load", dict(base, driver_input_watts_each=36, driver_power_factor=0.90))
        self.assertEqual(r.checks[0].state, "fail")
        self.assertEqual(r.answer["most per circuit"], "48")
        self.assertEqual(r.answer["circuits needed"], "2")
        self.assertTrue(r.answer["sized load"].startswith("20.8 A"))
        self.assertIn("0.333333", r.worksheet())
        self.assertNotIn("amps = watts / volts", r.worksheet())
        self.assertEqual(ohmni_calc.run("continuous-load", dict(base, driver_va_each=40)).answer, r.answer)
        unity = ohmni_calc.run("continuous-load", dict(base, driver_input_watts_each=36, driver_power_factor=1))
        self.assertEqual(unity.answer["circuits needed"], "1")
        self.assertEqual(unity.answer["most per circuit"], "53")
        for data in (dict(driver_input_watts_each=36), dict(driver_va_each=40, amps_each=0.3),
                     dict(driver_va_each=40, driver_power_factor=0.90), dict(driver_va_each=40, lighting="no")):
            with self.subTest(data=data), self.assertRaises(ValueError):
                ohmni_calc.run("continuous-load", dict(base, **data))

    def test_alternative_device_restrictions_apply_to_minimum_and_wire(self):
        base = dict(ohmni_calc.REGISTRY["continuous-load"]["example"], count=120)
        r = ohmni_calc.run("continuous-load", base)
        self.assertEqual(r.answer["circuits needed"], "3")
        self.assertIn("nonlighting", r.answer["minimum device"])
        self.assertIn("next size up", r.answer["wire on the minimum device"])
        self.assertTrue(any("55 A" in w and "next size up" in w for w in r.warnings))
        self.assertIn("nonlighting", r.figure_svg)
        known = ohmni_calc.run("continuous-load", dict(base, lighting="yes"))
        self.assertIn("split", known.answer["minimum device"])
        self.assertNotIn("wire on the minimum device", known.answer)
        self.assertNotIn("60 A device", known.worksheet())
        self.assertEqual(known.answer["circuits needed"], "3")
        illegal = ohmni_calc.run("continuous-load", dict(base, lighting="yes", circuit_amps=60))
        self.assertTrue(any(c.state == "fail" for c in illegal.checks))
        self.assertNotIn("circuits needed", illegal.answer)
        self.assertNotIn("wire", illegal.answer)
        for feed in ("one load", "feeder"):
            same = ohmni_calc.run("continuous-load", dict(base, count=1, amps_each=42, feeds=feed))
            self.assertEqual(same.answer["minimum device"], "60 A")
            self.assertNotIn("nonlighting", same.worksheet())

    def test_42_fixtures_fit_a_20_amp_circuit(self):
        r = ohmni_calc.run("continuous-load", {"noncontinuous_amps": 0, "wiring_method": "raceway", "material": "cu", "count": 42, "amps_each": 0.35, "circuit_amps": 20})
        # 42 x 0.35 = 14.7 A continuous. 14.7 x 1.25 = 18.375 = 18.4 A. Next standard size: 20 A.
        self.assertEqual(r.answer["minimum device"], "20 A")
        self.assertTrue(r.answer["sized load"].startswith("18.4 A"))
        self.assertTrue(r.checks[0].passed)
        # Most per 20 A circuit: 20 / (1.25 x 0.35) = 20 / 0.4375 = 45.7, round down to 45
        self.assertEqual(r.answer["most per circuit"], "45")
        # 20 A device, no 75 C marking given: 60 C column. #14 Cu 60C = 15 A < 18.4, no.
        # #12 Cu 60C = 20 A >= 18.4 and >= 20 A device, and #12 Cu is allowed 20 A. So #12.
        self.assertEqual(r.answer["wire"], "#12 Cu at 60C on a 20 A device")
        self.assertIn("continuous_load_factor", r.tables_used)

    def test_48_fixtures_split(self):
        r = ohmni_calc.run("continuous-load", {"noncontinuous_amps": 0, "wiring_method": "raceway", "material": "cu", "count": 48, "amps_each": 0.35, "circuit_amps": 20})
        # 48 x 0.35 = 16.8 A. 16.8 x 1.25 = 21.0 A, over 20 A. Needs a 25 A device or it splits. At 100 A
        # and under an unread 100 percent label stays a FAIL: nobody has a 100 percent breaker on a branch circuit.
        self.assertFalse(r.checks[0].passed)
        self.assertTrue(r.answer["sized load"].startswith("21.0 A"))
        # 25 A is the next standard rating, but 48 fixtures is a circuit to more than one outlet, and those come in
        # 15, 20, 30, 40, 50 A only (outside review, 2026-11-20). So the minimum is 30 A, and the answer is the split.
        self.assertTrue(r.answer["minimum device"].startswith("30 A"))
        # 48 / 45 = 1.07, round up to 2 circuits
        self.assertEqual(r.answer["circuits needed"], "2")
        self.assertEqual(r.answer["on a 20 A circuit"], "over, split it")

    def test_missing_load_asks(self):
        with self.assertRaises(ValueError):
            ohmni_calc.run("continuous-load", {"noncontinuous_amps": 0, "wiring_method": "raceway", "material": "cu", "circuit_amps": 20})
        with self.assertRaises(ValueError):
            ohmni_calc.run("continuous-load", {"noncontinuous_amps": 0, "wiring_method": "raceway", "material": "cu", "count": 42})

    def test_picture_has_the_headline(self):
        r = ohmni_calc.run("continuous-load", {"noncontinuous_amps": 0, "wiring_method": "raceway", "material": "cu", "count": 42, "amps_each": 0.35, "circuit_amps": 20})
        self.assertTrue(r.figure_svg.startswith("<svg"))
        self.assertIn("18.4", r.figure_svg)

    def test_reviewer_case_50_amp_device_needs_number_6_at_60c(self):
        # 40 A continuous: 1.25 x 40 = 50.0 A, a 50 A device. 50 A is 100 A or under, unmarked: 60 C column.
        # #8 Cu 60C = 40 A < 50.0, no. #6 Cu 60C = 55 A >= 50.0 and >= 50 A device. So #6, not #8.
        r = ohmni_calc.run("continuous-load", {"feeds": "one load", "noncontinuous_amps": 0, "wiring_method": "raceway", "material": "cu", "continuous_amps": 40})
        self.assertEqual(r.answer["minimum device"], "50 A")
        self.assertEqual(r.answer["wire"], "#6 Cu at 60C on a 50 A device")
        self.assertTrue(any("#8 Cu would do" in w for w in r.warnings))
        # Marked 75 C: #8 Cu 75C = 50 A >= 50.0 and >= 50 A device. So #8.
        r = ohmni_calc.run("continuous-load", {"feeds": "one load", "noncontinuous_amps": 0, "wiring_method": "raceway", "material": "cu", "continuous_amps": 40, "terminals_marked_75c": True})
        self.assertEqual(r.answer["wire"], "#8 Cu at 75C on a 50 A device")

    def test_mixed_load_landing_exactly_on_a_rating(self):
        # 40 A continuous + 30 A non-continuous: 1.25 x 40 + 30 = 50 + 30 = 80 A exactly. 80 A is standard, so 80 A.
        # 60 C column (80 A, unmarked): #4 Cu 70 A < 80, no. #3 Cu 85 A >= 80. So #3.
        r = ohmni_calc.run("continuous-load", {"feeds": "one load", "wiring_method": "raceway", "material": "cu", "continuous_amps": 40, "noncontinuous_amps": 30})
        self.assertEqual(r.answer["minimum device"], "80 A")
        self.assertEqual(r.answer["wire"], "#3 Cu at 60C on a 80 A device")
        # Marked 75 C: #6 Cu 65 A (65 is not standard, next up 70, short of 80), #4 Cu 85 A >= 80. So #4.
        r = ohmni_calc.run("continuous-load", {"feeds": "one load", "wiring_method": "raceway", "material": "cu", "continuous_amps": 40, "noncontinuous_amps": 30,
                                               "terminals_marked_75c": "yes"})
        self.assertEqual(r.answer["wire"], "#4 Cu at 75C on a 80 A device")

    def test_aluminum_small_wire_limits(self):
        # 16 A continuous aluminum: 1.25 x 16 = 20.0 A, 20 A device, 60 C column.
        # #12 Al 60C = 15 A < 20.0, and #12 Al is held to 15 A anyway. #10 Al 60C = 25 A >= 20, held to 25 A. So #10.
        r = ohmni_calc.run("continuous-load", {"feeds": "one load", "noncontinuous_amps": 0, "wiring_method": "raceway", "continuous_amps": 16, "material": "al"})
        self.assertEqual(r.answer["wire"], "#10 Al at 60C on a 20 A device")
        # Marked 75 C: #12 Al 75C = 20 A would carry 20.0 A, but the small-wire limit holds #12 Al to 15 A.
        r = ohmni_calc.run("continuous-load", {"feeds": "one load", "noncontinuous_amps": 0, "wiring_method": "raceway", "continuous_amps": 16, "material": "aluminum",
                                               "terminals_marked_75c": True})
        self.assertEqual(r.answer["wire"], "#10 Al at 75C on a 20 A device")
        self.assertIn("small_conductor_ocpd_limit_al", r.tables_used)

    def test_wire_follows_his_circuit_not_the_minimum_device(self):
        # 10 x 0.35 = 3.5 A continuous. 1.25 x 3.5 = 4.375 A, so the minimum device is 15 A.
        # Their circuit is 20 A. Wire for 20 A, 60C: #14 Cu 15 A >= 4.375 but #14 is held to 15 A < 20 A, no.
        # #12 Cu 20 A >= 20 A device. So #12 on their 20 A circuit, and #14 would do on the 15 A minimum.
        r = ohmni_calc.run("continuous-load", {"noncontinuous_amps": 0, "wiring_method": "raceway", "material": "cu", "count": 10, "amps_each": 0.35, "circuit_amps": 20})
        self.assertEqual(r.answer["minimum device"], "15 A")
        self.assertEqual(r.answer["wire"], "#12 Cu at 60C on a 20 A device")
        self.assertEqual(r.answer["wire on the minimum device"], "#14 Cu at 60C on a 15 A device")

    def test_over_100_amps_small_wire_asks_the_same_lug_question(self):
        # 88 A continuous: 1.25 x 88 = 110 A, a 110 A device. Over 100 A, but 110.14(C)(1)(a) also covers terminals
        # for #14 through #1, so #1 and smaller is 60 C on any circuit unless the gear is listed and marked 75 C.
        # Not said: #2 Cu 60C = 95 A < 110, no. #1 Cu 60C = 110 A >= 110. So #1 at 60 C, and it names #2 at 75 C.
        r = ohmni_calc.run("continuous-load", {"feeds": "one load", "noncontinuous_amps": 0, "wiring_method": "raceway", "material": "cu", "continuous_amps": 88})
        self.assertEqual(r.answer["wire"], "#1 Cu at 60C on a 110 A device")
        self.assertTrue(any("#1 or smaller" in w and "#2 Cu would do" in w for w in r.warnings))
        # Saying it is marked 75 C: #2 Cu 75C = 115 A >= 110. So #2 at 75 C, and no 60 C warning.
        r = ohmni_calc.run("continuous-load", {"feeds": "one load", "noncontinuous_amps": 0, "wiring_method": "raceway", "material": "cu", "continuous_amps": 88, "terminals_marked_75c": True})
        self.assertEqual(r.answer["wire"], "#2 Cu at 75C on a 110 A device")
        self.assertFalse(any("60 C column" in w for w in r.warnings))
        # 100 A continuous: 125 A device. Not said: #1 Cu 60C = 110 A, a standard rating, so no next size up: no.
        # 1/0 is past the #14 through #1 terminals, 75 C by the circuit rating: 150 A >= 125. So 1/0 at 75 C.
        r = ohmni_calc.run("continuous-load", {"feeds": "one load", "noncontinuous_amps": 0, "wiring_method": "raceway", "material": "cu", "continuous_amps": 100})
        self.assertEqual(r.answer["wire"], "1/0 Cu at 75C on a 125 A device")
        self.assertTrue(any("#1 Cu would do instead" in w for w in r.warnings))
        # Marked 75 C: #1 Cu 75C = 130 A >= 125. So #1 at 75 C.
        r = ohmni_calc.run("continuous-load", {"feeds": "one load", "noncontinuous_amps": 0, "wiring_method": "raceway", "material": "cu", "continuous_amps": 100, "terminals_marked_75c": "yes"})
        self.assertEqual(r.answer["wire"], "#1 Cu at 75C on a 125 A device")

    def test_lug_marked_60c_only_is_60c_on_any_circuit(self):
        # Same 110 A device, but they read the lug and it says 60 C only.
        # #2 Cu 60C = 95 A < 110, no. #1 Cu 60C = 110 A >= 110. So #1 at 60 C.
        r = ohmni_calc.run("continuous-load", {"feeds": "one load", "noncontinuous_amps": 0, "wiring_method": "raceway", "material": "cu", "continuous_amps": 88, "terminals_marked_60c_only": "yes"})
        self.assertEqual(r.answer["wire"], "#1 Cu at 60C on a 110 A device")
        self.assertTrue(any("marked 60 C only" in w for w in r.warnings))
        # Both markings at once is a contradiction, so it stops.
        with self.assertRaises(ValueError):
            ohmni_calc.run("continuous-load", {"feeds": "one load", "noncontinuous_amps": 0, "wiring_method": "raceway", "material": "cu", "continuous_amps": 88, "terminals_marked_60c_only": "yes",
                                               "terminals_marked_75c": "yes"})

    def test_big_wire_over_100_amps_gets_no_lug_reminder(self):
        # 160 A continuous: 200 A device, 3/0 Cu 75C = 200 A. Larger than #1, so no reminder.
        r = ohmni_calc.run("continuous-load", {"feeds": "one load", "noncontinuous_amps": 0, "wiring_method": "raceway", "material": "cu", "continuous_amps": 160})
        self.assertEqual(r.answer["wire"], "3/0 Cu at 75C on a 200 A device")
        self.assertFalse(any("Read the lug" in w for w in r.warnings))

    def test_count_is_a_whole_number_of_one_or_more(self):
        # 45.9 used to be cut down to 45: 45 x 0.35 = 15.75, x 1.25 = 19.7 A, "fits". A count is how many loads.
        for bad in (45.9, 0.4, 0, "45.9"):
            with self.assertRaises(ValueError) as cm:
                ohmni_calc.run("continuous-load", {"noncontinuous_amps": 0, "wiring_method": "raceway", "material": "cu", "count": bad, "amps_each": 0.35, "circuit_amps": 20})
            self.assertIn("whole number", str(cm.exception))
        # 45 still runs: 45 x 0.35 = 15.75 A, x 1.25 = 19.6875 = 19.7 A on 20 A. Fits.
        r = ohmni_calc.run("continuous-load", {"noncontinuous_amps": 0, "wiring_method": "raceway", "material": "cu", "count": 45, "amps_each": 0.35, "circuit_amps": 20})
        self.assertEqual(r.answer["on a 20 A circuit"], "fits")

    def test_material_is_a_must_have(self):
        # Sweep, fourth review: left off, it used to run as copper. Aluminum needs a bigger wire, so a silent copper
        # default leans the unsafe way. Now it asks. 10 A continuous: 1.25 x 10 = 12.5 A, a 15 A device either way.
        for given in ({}, {"material": ""}, {"material": None}):
            with self.assertRaises(ValueError) as cm:
                ohmni_calc.run("continuous-load", dict({"continuous_amps": 10, "noncontinuous_amps": 0, "feeds": "one load"}, **given))
            self.assertIn("material", str(cm.exception))
        r = ohmni_calc.run("continuous-load", {"feeds": "one load", "noncontinuous_amps": 0, "wiring_method": "raceway", "continuous_amps": 10, "material": "cu"})
        self.assertEqual(r.answer["minimum device"], "15 A")
        for bad in ("steel", "copper-clad aluminum"):
            with self.assertRaises(ValueError):
                ohmni_calc.run("continuous-load", {"feeds": "one load", "noncontinuous_amps": 0, "wiring_method": "raceway", "continuous_amps": 10, "material": bad})

    def test_numbers_out_of_range_and_yes_no_words(self):
        # A count over 1,000, a 1 typed for "marked 75 C", and amps written with the unit on.
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("continuous-load", {"noncontinuous_amps": 0, "wiring_method": "raceway", "material": "cu", "count": 4200, "amps_each": 0.35})
        self.assertIn("1,000", str(cm.exception))
        with self.assertRaises(ValueError):
            ohmni_calc.run("continuous-load", {"feeds": "one load", "noncontinuous_amps": 0, "wiring_method": "raceway", "material": "cu", "continuous_amps": 88,
                                               "terminals_marked_60c_only": "1"})
        # "40 A" reads as 40: 1.25 x 40 = 50 A device, same as test_reviewer_case_50_amp_device_needs_number_6_at_60c.
        r = ohmni_calc.run("continuous-load", {"feeds": "one load", "noncontinuous_amps": 0, "wiring_method": "raceway", "material": "cu", "continuous_amps": "40 A"})
        self.assertEqual(r.answer["minimum device"], "50 A")
        with self.assertRaises(ValueError):
            ohmni_calc.run("continuous-load", {"feeds": "one load", "noncontinuous_amps": 0, "wiring_method": "raceway", "material": "cu", "continuous_amps": 0})

    def test_non_continuous_alone_over_the_circuit_is_not_a_split(self):
        # 5 x 1 = 5 A continuous. 1.25 x 5 + 25 = 6.25 + 25 = 31.25 A. Next standard is 35 A, but five loads is a
        # multi-outlet circuit (15, 20, 30, 40, 50 A only), so the minimum is 40 A (outside review, 2026-11-20).
        # The 25 A non-continuous load alone is over the 20 A circuit, so no split of the continuous loads helps.
        r = ohmni_calc.run("continuous-load", {"wiring_method": "raceway", "material": "cu", "count": 5, "amps_each": 1, "noncontinuous_amps": 25,
                                               "circuit_amps": 20})
        self.assertTrue(r.answer["minimum device"].startswith("40 A"))
        self.assertTrue(r.answer["on a 20 A circuit"].startswith("too small for the 25 A non-continuous load alone"))
        self.assertIn("will not fix it", r.answer["on a 20 A circuit"])
        self.assertNotIn("most per circuit", r.answer)
        self.assertNotIn("circuits needed", r.answer)
        self.assertFalse(r.checks[0].passed)
        self.assertIn("non-continuous load alone", r.checks[0].name)
        self.assertNotIn("split it", r.figure_svg)
        # 20 A non-continuous on 20 A: room (20 - 20) / (1.25 x 1) = 0 per circuit. No "most per circuit 0".
        r = ohmni_calc.run("continuous-load", {"wiring_method": "raceway", "material": "cu", "count": 5, "amps_each": 1, "noncontinuous_amps": 20,
                                               "circuit_amps": 20})
        self.assertNotIn("most per circuit", r.answer)
        self.assertIn("its own circuit", r.answer["on a 20 A circuit"])

    def test_lug_temperature_as_a_number(self):
        # 88 A continuous, 110 A device. 60 in any form is a lug marked 60 C only: #2 Cu 60C = 95 A < 110, no.
        # #1 Cu 60C = 110 A >= 110. So #1 at 60 C. 75 in any form is marked 75 C: #2 Cu 75C = 115 A. So #2.
        for said in (60, "60", "60C"):
            r = ohmni_calc.run("continuous-load", {"feeds": "one load", "noncontinuous_amps": 0, "wiring_method": "raceway", "material": "cu", "continuous_amps": 88, "terminals_marked_75c": said})
            self.assertEqual(r.answer["wire"], "#1 Cu at 60C on a 110 A device", said)
        for said in (75, "75C"):
            r = ohmni_calc.run("continuous-load", {"feeds": "one load", "noncontinuous_amps": 0, "wiring_method": "raceway", "material": "cu", "continuous_amps": 88, "terminals_marked_75c": said})
            self.assertEqual(r.answer["wire"], "#2 Cu at 75C on a 110 A device", said)
        for said in (90, 1):
            with self.assertRaises(ValueError):
                ohmni_calc.run("continuous-load", {"feeds": "one load", "noncontinuous_amps": 0, "wiring_method": "raceway", "material": "cu", "continuous_amps": 88, "terminals_marked_75c": said})
        with self.assertRaises(ValueError):
            ohmni_calc.run("continuous-load", {"feeds": "one load", "noncontinuous_amps": 0, "wiring_method": "raceway", "material": "cu", "continuous_amps": 88, "terminals_marked_60c_only": 75})

    def test_factor_lives_in_a_flagged_table(self):
        self.assertEqual(tables.lookup("continuous_load_factor", "continuous multiplier"), 1.25)
        r = ohmni_calc.run("continuous-load", {"feeds": "one load", "noncontinuous_amps": 0, "wiring_method": "raceway", "material": "cu", "continuous_amps": 10})
        # Every table this run reads was signed against the printed code: the worksheet says that, with the date,
        # and prints no unchecked line.
        self.assertIn("Checked against the printed 2023 NEC on 2026-12-10: continuous_load_factor", r.worksheet())
        self.assertNotIn("NOT YET CHECKED", r.worksheet())
        self.assertIn("continuous_load_factor", r.worksheet())

    def test_a_lug_marked_60_75_reads_as_75(self):
        # "60/75 C" is the usual marking on a breaker lug: good for 60 C or 75 C wire. It is a yes to 75 C.
        from ohmni_calc.calc_continuous_load import terminal_marking
        for said in ("60/75", "60/75C", "60/75 C", "75/60"):
            self.assertEqual(terminal_marking({"terminals_marked_75c": said}), (True, False))
        self.assertEqual(terminal_marking({"terminals_marked_75c": "60"}), (False, True))

    # ---- outside review by GPT-6 Astra, 2026-11-20. Its inputs carried facts in notes; those are refused now, so
    # each fact is a real input here.

    def _clean(self, r):
        for v in r.answer.values():
            for bad in ("[", "]", "{", "}", "None"):
                self.assertNotIn(bad, v)

    def test_astra_1_nm_cable_is_held_to_60c(self):
        # 40 A continuous, 0 non-continuous: 1.25 x 40 = 50.0 A on a 50 A circuit, lugs marked 75 C.
        # In raceway, 75 C column: #8 Cu = 50 A >= 50. In NM-B, 60 C whatever the lugs say: #8 Cu = 40 A < 50, no;
        # #6 Cu = 55 A >= 50. Old answer: "#8 Cu at 75C" with nothing asked about the cable.
        base = {"material": "cu", "continuous_amps": 40, "noncontinuous_amps": 0, "circuit_amps": 50,
                "terminals_marked_75c": 75, "feeds": "one load"}
        for said in ("NM-B", "nm b", "Romex", "UF", "type NM"):
            r = ohmni_calc.run("continuous-load", dict(base, wiring_method=said))
            self.assertEqual(r.answer["wire"], "#6 Cu at 60C on a 50 A device", said)
            self.assertEqual(r.answer["on a 50 A circuit"], "fits")
        r = ohmni_calc.run("continuous-load", dict(base, wiring_method="EMT"))
        self.assertEqual(r.answer["wire"], "#8 Cu at 75C on a 50 A device")
        # Not said: both named, and the circuit verdict is the same.
        r = ohmni_calc.run("continuous-load", base)
        self.assertEqual(r.answer["wire in raceway or MC"], "#8 Cu at 75C on a 50 A device")
        self.assertEqual(r.answer["wire in NM or UF cable"], "#6 Cu at 60C on a 50 A device")
        self.assertNotIn("wire", r.answer)
        self.assertEqual(r.answer["on a 50 A circuit"], "fits")
        self._clean(r)
        # AC cable: 60 C only through thermal insulation, so both ways unless they say which.
        r = ohmni_calc.run("continuous-load", dict(base, wiring_method="BX"))
        self.assertIn("wire in AC cable through thermal insulation", r.answer)
        r = ohmni_calc.run("continuous-load", dict(base, wiring_method="AC in insulation"))
        self.assertEqual(r.answer["wire"], "#6 Cu at 60C on a 50 A device")
        for bad in ("SER", "knob and tube"):
            with self.assertRaises(ValueError):
                ohmni_calc.run("continuous-load", dict(base, wiring_method=bad))

    def test_astra_2_multi_outlet_circuit_ratings(self):
        # 48 x 0.35 = 16.8 A. 1.25 x 16.8 = 21.0 A, under 25 A, so the load fits. But 48 fixtures is a circuit to
        # more than one outlet, and 25 A is not a rating one can have (15, 20, 30, 40, 50 A). FAIL, with the count
        # on 20 A beside it: 20 / (1.25 x 0.35) = 45.7, 45 each; 48 / 45 = 1.07, 2 circuits. Old answer: "fits".
        r = ohmni_calc.run("continuous-load", {"material": "cu", "count": 48, "amps_each": 0.35,
                                               "noncontinuous_amps": 0, "circuit_amps": 25, "wiring_method": "raceway"})
        rate = [c for c in r.checks if "more than one outlet" in c.name][0]
        self.assertEqual(rate.state, "fail")
        self.assertIn("45 on each, 2 circuits", rate.detail)
        self.assertIn("not a rating", r.answer["on a 25 A circuit"])
        self.assertNotIn("circuits needed", r.answer)
        self.assertIn("FAIL", r.figure_svg)
        self._clean(r)
        # Same fixtures on 30 A: MARGINAL, 210.23 limits what a 30 A multi-outlet circuit may feed.
        r = ohmni_calc.run("continuous-load", {"material": "cu", "count": 48, "amps_each": 0.35,
                                               "noncontinuous_amps": 0, "circuit_amps": 30, "wiring_method": "raceway"})
        self.assertEqual([c.state for c in r.checks], ["pass", "marginal"])
        self.assertIn("heavy-duty lampholders", r.answer["MARGINAL"])
        self.assertIn("MARGINAL", r.figure_svg)
        self.assertNotIn("PASS", r.figure_svg)
        # One load on 25 A is an individual circuit: any standard rating. 1 x 16.8 x 1.25 = 21.0 A. Fits clean.
        r = ohmni_calc.run("continuous-load", {"material": "cu", "count": 1, "amps_each": 16.8, "feeds": "one load",
                                               "noncontinuous_amps": 0, "circuit_amps": 25, "wiring_method": "raceway"})
        self.assertEqual([c.state for c in r.checks], ["pass"])
        # A total in amps on 25 A, outlets not said: one load passes, several fail, so MARGINAL with the question.
        # A total in amps: what it feeds is a must-have (see test_astra_7).
        tot = {"material": "cu", "continuous_amps": 16.8, "noncontinuous_amps": 0, "circuit_amps": 25,
               "wiring_method": "raceway"}
        r = ohmni_calc.run("continuous-load", dict(tot, feeds="one load"))
        self.assertEqual([c.state for c in r.checks], ["pass"])
        r = ohmni_calc.run("continuous-load", dict(tot, feeds="multi-outlet"))
        self.assertEqual(r.checks[-1].state, "fail")
        # 48 loads said to be one load is a contradiction.
        with self.assertRaises(ValueError):
            ohmni_calc.run("continuous-load", {"material": "cu", "count": 48, "amps_each": 0.35,
                                               "noncontinuous_amps": 0, "circuit_amps": 20, "feeds": "one load"})

    def test_astra_3_non_continuous_is_a_must_have(self):
        # 16 A continuous: 1.25 x 16 = 20.0 A, exactly 20 A. 1 A more non-continuous is 21 A and over, so a blank
        # cannot be read as 0. Old answer: PASS with the blank taken as 0.
        for given in ({}, {"noncontinuous_amps": None}, {"noncontinuous_amps": ""}):
            with self.assertRaises(ValueError) as cm:
                ohmni_calc.run("continuous-load", dict({"material": "cu", "continuous_amps": 16, "circuit_amps": 20, "feeds": "one load"},
                                                       **given))
            self.assertIn("noncontinuous_amps", str(cm.exception))
        r = ohmni_calc.run("continuous-load", {"feeds": "one load", "material": "cu", "continuous_amps": 16, "noncontinuous_amps": 0,
                                               "circuit_amps": 20})
        self.assertEqual(r.answer["on a 20 A circuit"], "fits")
        # 1.25 x 16 + 1 = 21.0 A on 20 A: over.
        r = ohmni_calc.run("continuous-load", {"feeds": "one load", "material": "cu", "continuous_amps": 16, "noncontinuous_amps": 1,
                                               "circuit_amps": 20, "rated_100_percent": "no"})
        self.assertFalse(r.checks[0].passed)

    def test_astra_4_a_note_is_refused(self):
        # "About sixteen amps, could be eighteen" rode in a note the answer never read. Notes stop the run now;
        # anyone not sure of their amps gives the higher figure: 1.25 x 18 = 22.5 A, over 20 A.
        with self.assertRaises(ValueError):
            ohmni_calc.run("continuous-load", {"feeds": "one load", "material": "cu", "continuous_amps": 16, "noncontinuous_amps": 0,
                                               "circuit_amps": 20, "notes": "About sixteen amps, could be eighteen"})
        r = ohmni_calc.run("continuous-load", {"feeds": "one load", "material": "cu", "continuous_amps": 18, "noncontinuous_amps": 0,
                                               "circuit_amps": 20, "rated_100_percent": "no"})
        self.assertTrue(r.answer["sized load"].startswith("22.5 A"))
        self.assertFalse(r.checks[0].passed)

    def test_astra_5_gear_listed_for_100_percent(self):
        # 180 A continuous on a 200 A circuit. Ordinary breaker: 1.25 x 180 = 225 A, over 200. FAIL.
        # Breaker and enclosure listed for 100 percent: 1.0 x 180 = 180 A, under 200. Fits. Old answer: FAIL always.
        base = {"material": "cu", "continuous_amps": 180, "noncontinuous_amps": 0, "circuit_amps": 200,
                "wiring_method": "raceway", "feeds": "feeder"}
        r = ohmni_calc.run("continuous-load", dict(base, rated_100_percent="yes"))
        self.assertTrue(r.answer["sized load"].startswith("180.0 A"))
        self.assertEqual(r.answer["minimum device"], "200 A")
        self.assertEqual(r.answer["on a 200 A circuit"], "fits")
        self.assertTrue(all(c.state == "pass" for c in r.checks))
        # 200 A, 75 C: 3/0 Cu = 200 A >= 200. So 3/0.
        self.assertEqual(r.answer["wire"], "3/0 Cu at 75C on a 200 A device")
        # Not said: MARGINAL since the confirming read (test_astra_8).
        # Said no: FAIL with no hint.
        r = ohmni_calc.run("continuous-load", dict(base, rated_100_percent="no"))
        self.assertEqual(r.checks[0].state, "fail")
        self.assertNotIn("100 percent", r.checks[0].detail)
        with self.assertRaises(ValueError):
            ohmni_calc.run("continuous-load", dict(base, rated_100_percent="maybe"))

    def test_astra_6_where_the_non_continuous_load_sits(self):
        # 40 x 0.5 A, 10 A non-continuous, 20 A circuits. Each fixture counts 1.25 x 0.5 = 0.625 A.
        # With the 10 A on a circuit: (20 - 10) / 0.625 = 16. Without it: 20 / 0.625 = 32.
        # On every circuit: 40 / 16 = 2.5, 3 circuits. On one: 16 there, 24 left, 24 / 32 = 0.75, 1 more: 2 circuits.
        base = {"material": "cu", "count": 40, "amps_each": 0.5, "noncontinuous_amps": 10, "circuit_amps": 20,
                "wiring_method": "raceway"}
        r = ohmni_calc.run("continuous-load", dict(base, noncontinuous_on="one"))
        self.assertEqual(r.answer["circuits needed"], "2")
        self.assertIn("16 on the circuit with the 10 A", r.answer["most per circuit"])
        r = ohmni_calc.run("continuous-load", dict(base, noncontinuous_on="every circuit"))
        self.assertEqual(r.answer["circuits needed"], "3")
        self.assertEqual(r.answer["most per circuit"], "16")
        r = ohmni_calc.run("continuous-load", base)
        self.assertEqual(r.answer["circuits needed"],
                         "2 if the 10 A non-continuous load sits on one circuit, 3 if it is on every circuit")
        self._clean(r)
        with self.assertRaises(ValueError):
            ohmni_calc.run("continuous-load", dict(base, noncontinuous_on="sometimes"))

    # ---- confirming read by Astra, 2026-11-20

    def test_astra_7_what_the_circuit_feeds_is_a_must_have_on_total_amps(self):
        # 16.8 A continuous on 30 A, nothing said: 1.25 x 16.8 = 21.0 A, under 30 A. One load or a feeder: any
        # standard rating, fits clean. More than one outlet: 30 A is limited by 210.23, MARGINAL. So it asks first.
        # Before: PASS, "fits", with nothing asked.
        tot = {"material": "cu", "continuous_amps": 16.8, "noncontinuous_amps": 0, "circuit_amps": 30,
               "wiring_method": "raceway"}
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("continuous-load", tot)
        self.assertIn("feeds", str(cm.exception))
        for said in ("one load", "individual", "feeder", "sub-panel"):
            r = ohmni_calc.run("continuous-load", dict(tot, feeds=said))
            self.assertEqual([c.state for c in r.checks], ["pass"], said)
        r = ohmni_calc.run("continuous-load", dict(tot, feeds="more than one outlet"))
        self.assertEqual(r.checks[-1].state, "marginal")
        self.assertIn("MARGINAL", r.figure_svg)
        with self.assertRaises(ValueError):
            ohmni_calc.run("continuous-load", dict(tot, feeds="yes"))
        # The built-in example carries it.
        self.assertIn("feeds", ohmni_calc.core.REGISTRY["continuous-load"]["example"])

    def test_astra_8_unread_100_percent_label_is_marginal(self):
        # 180 A continuous on 200 A, listing not said. At 100 percent: 180 A, under 200, fits. At 125 percent:
        # 1.25 x 180 = 225 A, over 200. It fails one way only, so MARGINAL with the label question. Before: FAIL.
        base = {"material": "cu", "continuous_amps": 180, "noncontinuous_amps": 0, "circuit_amps": 200,
                "wiring_method": "raceway", "feeds": "feeder"}
        r = ohmni_calc.run("continuous-load", base)
        self.assertEqual(r.checks[0].state, "marginal")
        self.assertTrue(r.answer["MARGINAL"].startswith("Are the breaker and its enclosure both listed for 100 "
                                                        "percent continuous duty? Read the label."))
        self.assertTrue(r.answer["on a 200 A circuit"].startswith("MARGINAL"))
        self.assertIn("MARGINAL", r.figure_svg)
        self.assertNotIn("PASS", r.figure_svg)
        # 201 A fails at 100 percent too (201 > 200), so that is a FAIL with nothing to ask.
        r = ohmni_calc.run("continuous-load", dict(base, continuous_amps=201))
        self.assertEqual(r.checks[0].state, "fail")

    def test_astra_9_multi_outlet_citation(self):
        # The 15, 20, 30, 40, 50 A rule is 210.18 in the 2017 code and later, 210.3 in 2014 and earlier.
        r = ohmni_calc.run("continuous-load", {"material": "cu", "count": 48, "amps_each": 0.35, "nec_edition": 2017,
                                               "noncontinuous_amps": 0, "circuit_amps": 25, "wiring_method": "raceway"})
        rate = [c for c in r.checks if "more than one outlet" in c.name][0]
        self.assertIn("210.18 in 2017 and later, 210.3 in 2014 and earlier", rate.detail)
        self.assertNotIn("in 2020", r.worksheet())
        # NEC 2023 210.18 adds a 10 A rating (printed 70-83).
        r = ohmni_calc.run("continuous-load", {"material": "cu", "count": 48, "amps_each": 0.35,
                                               "noncontinuous_amps": 0, "circuit_amps": 25, "wiring_method": "raceway"})
        rate = [c for c in r.checks if "more than one outlet" in c.name][0]
        self.assertIn("10, 15, 20, 30, 40, or 50 A (believed to match 210.18, NEC 2023)", rate.detail)

    def test_2023_ten_amp_ratings(self):
        # NEC 2023 hand2023 case 7: 6 A continuous on its own circuit, 1.25 x 6 = 7.5 A, next standard 10 A
        # (Table 240.6(A) 2023); NEC 2017 goes to 15 A.
        job = {"feeds": "one load", "noncontinuous_amps": 0, "wiring_method": "raceway", "material": "cu",
               "continuous_amps": 6}
        self.assertEqual(ohmni_calc.run("continuous-load", job).answer["minimum device"], "10 A")
        self.assertEqual(ohmni_calc.run("continuous-load", dict(job, nec_edition=2017)).answer["minimum device"], "15 A")
        # A multi-outlet circuit is not picked at 10 A: the pack cannot see whether a receptacle is on it (210.18
        # Exception No. 2), so it stays at 15 A; a given 10 A multi-outlet circuit is MARGINAL, read what it feeds.
        multi = {"feeds": "more than one outlet", "noncontinuous_amps": 0, "wiring_method": "raceway",
                 "material": "cu", "continuous_amps": 6}
        self.assertEqual(ohmni_calc.run("continuous-load", multi).answer["minimum device"], "15 A")
        r = ohmni_calc.run("continuous-load", dict(multi, circuit_amps=10))
        rate = [c for c in r.checks if "more than one outlet" in c.name][0]
        self.assertEqual(rate.state, "marginal")
        self.assertIn("never a receptacle outlet", rate.detail)

    def test_210_23_citations_shift_once(self):
        # Review finding 3 (2026-12-10): text already in 2023 numbering was shifted again, printing "210.23(B)" for
        # the 10 A rule and "210.23(D) and (D)" for 30 to 50 A. 2023 (printed 70-85): (A) 10 A, (B) 15 and 20 A,
        # (C) 30 A, (D) 40 and 50 A, (E) over 50 A. 2017: (A) 15 and 20 A, (B) 30 A, (C) 40 and 50 A, (D) over 50 A.
        multi = {"feeds": "more than one outlet", "noncontinuous_amps": 0, "wiring_method": "raceway",
                 "material": "cu", "continuous_amps": 6}

        def rate(job):
            r = ohmni_calc.run("continuous-load", job)
            return [c for c in r.checks if "more than one outlet" in c.name][0].detail, r.worksheet()

        ten, ws = rate(dict(multi, circuit_amps=10))
        self.assertIn("210.18 Exception No. 2 and 210.23(A), NEC 2023", ten)
        self.assertIn("loads 210.23(A), NEC 2023, lists", ten)
        self.assertNotIn("210.23(B)", ten)
        lim23, ws23 = rate(dict(multi, circuit_amps=30))
        self.assertIn("match 210.23(C) and 210.23(D))", lim23)
        self.assertNotIn("(D) and (D)", ws23)
        lim17, _ = rate(dict(multi, circuit_amps=30, nec_edition=2017))
        self.assertIn("match 210.23(B) and 210.23(C))", lim17)
        big = dict(multi, continuous_amps=40)
        over23, _ = rate(dict(big, circuit_amps=60))
        self.assertIn("and 210.23(E))", over23)
        over17, _ = rate(dict(big, circuit_amps=60, nec_edition=2017))
        self.assertIn("and 210.23(D))", over17)
        from ohmni_calc import nec2023
        self.assertEqual(nec2023.cite("210.23(A), NEC 2023; 210.23(B); 2023: 310.15(B)(2); 310.15(B)(2), NEC 2017"),
                         "210.23(A), NEC 2023; 210.23(C); 2023: 310.15(B)(2); 310.15(B)(2), NEC 2017")

    def test_short_check_1_a_count_of_one_asks_what_it_feeds(self):
        # 1 x 16 A continuous + 1 A non-continuous: 1.25 x 16 + 1 = 21.0 A on 25 A. One load: fits. The 1 A on
        # another outlet makes it more than one outlet, and 25 A is not a multi-outlet rating. So it asks.
        # Before: PASS with nothing said.
        base = {"material": "cu", "count": 1, "amps_each": 16, "noncontinuous_amps": 1, "circuit_amps": 25,
                "wiring_method": "raceway"}
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("continuous-load", base)
        self.assertIn("feeds", str(cm.exception))
        r = ohmni_calc.run("continuous-load", dict(base, feeds="one load"))
        self.assertEqual([c.state for c in r.checks], ["pass"])
        r = ohmni_calc.run("continuous-load", dict(base, feeds="more than one outlet"))
        self.assertEqual(r.checks[-1].state, "fail")

    def test_short_check_2_unread_label_goes_by_what_it_feeds(self):
        # 90 A continuous on 100 A: 1.25 x 90 = 112.5 A, over 100; at 100 percent 90 A fits.
        # A feeder or one load, label not read: MARGINAL at any size. Before: FAIL on a 100 A feeder.
        base = {"material": "cu", "continuous_amps": 90, "noncontinuous_amps": 0, "circuit_amps": 100,
                "wiring_method": "raceway", "feeds": "feeder"}
        r = ohmni_calc.run("continuous-load", base)
        self.assertEqual(r.checks[0].state, "marginal")
        self.assertIn("Read the label", r.answer["MARGINAL"])
        r = ohmni_calc.run("continuous-load", dict(base, feeds="one load"))
        self.assertEqual(r.checks[0].state, "marginal")
        # 20 A one load: 16.8 A, 1.25 x 16.8 = 21.0 A over 20, fits at 100 percent. MARGINAL too.
        r = ohmni_calc.run("continuous-load", dict(base, continuous_amps=16.8, circuit_amps=20, feeds="one load"))
        self.assertEqual(r.checks[0].state, "marginal")
        # More than one outlet: a multi-outlet branch circuit out of a panelboard is not a 100 percent assembly. FAIL,
        # with the words on what a listing would change. 48 x 0.35 = 16.8 A on 20 A: 21.0 A sized.
        r = ohmni_calc.run("continuous-load", {"material": "cu", "count": 48, "amps_each": 0.35,
                                               "noncontinuous_amps": 0, "circuit_amps": 20, "wiring_method": "raceway"})
        self.assertEqual(r.checks[0].state, "fail")
        self.assertIn("100 percent", r.checks[0].detail)
        # An explicit yes is honored anywhere: 16.8 A on 20 A multi-outlet fits.
        r = ohmni_calc.run("continuous-load", {"material": "cu", "count": 48, "amps_each": 0.35,
                                               "noncontinuous_amps": 0, "circuit_amps": 20, "wiring_method": "raceway",
                                               "rated_100_percent": "yes"})
        self.assertEqual(r.answer["on a 20 A circuit"], "fits")

    def test_last_check_multi_outlet_over_50_amps_unread_label_is_marginal(self):
        # 360 A continuous on 400 A, more than one outlet: 1.25 x 360 = 450 A, over 400; 360 A at 100 percent fits.
        # Over 50 A a multi-outlet circuit is industrial gear, so an unread label is MARGINAL. Before: FAIL.
        base = {"material": "cu", "continuous_amps": 360, "noncontinuous_amps": 0, "circuit_amps": 400,
                "feeds": "more than one outlet", "wiring_method": "raceway"}
        r = ohmni_calc.run("continuous-load", base)
        self.assertEqual(r.checks[0].state, "marginal")
        self.assertIn("Read the label", r.answer["MARGINAL"])
        # 50 A and under stays FAIL: 36 A on a 40 A multi-outlet circuit is 45 A sized, over 40.
        r = ohmni_calc.run("continuous-load", dict(base, continuous_amps=36, circuit_amps=40))
        self.assertEqual(r.checks[0].state, "fail")
        self.assertIn("100 percent", r.checks[0].detail)


class Chicago(unittest.TestCase):
    """City of Chicago runs: wiring_method words as Chicago amends them (334.10, 340.10, 330.10, 320.10)."""
    # 16 A continuous, 0 non-continuous, one load on 20 A: 1.25 x 16 = 20.0 A, fits a 20 A circuit. #12 Cu at 60 C.
    BASE = {"material": "cu", "continuous_amps": 16, "noncontinuous_amps": 0, "circuit_amps": 20,
            "feeds": "one load", "rated_100_percent": "no"}

    def run_both(self, **extra):
        off = ohmni_calc.run("continuous-load", dict(self.BASE, **extra))
        on = ohmni_calc.run("continuous-load", dict(self.BASE, jurisdiction="chicago", **extra))
        return off, on

    def method_check(self, r):
        found = [c for c in r.checks if c.name == "Wiring method in Chicago"]
        return found[0] if found else None

    def test_nm_fails_unless_temporary_or_knob_and_tube(self):
        # Same 20.0 A on 20 A both ways. Off Chicago NM-B passes clean; in Chicago NM is not allowed (334.10).
        off, on = self.run_both(wiring_method="NM-B")
        self.assertIsNone(self.method_check(off))
        self.assertEqual([c.state for c in off.checks], ["pass"])
        self.assertNotIn("Chicago", " ".join(off.answer.values()) + " ".join(off.answer))
        self.assertEqual(self.method_check(on).state, "fail")
        self.assertIn("334.10", self.method_check(on).detail)
        self.assertTrue(on.answer["wiring method in Chicago"].startswith("FAIL"))
        self.assertIn("FAIL", on.figure_svg)
        # The wire itself does not change: #12 Cu at 60 C either way.
        self.assertEqual(off.answer["wire"], on.answer["wire"])
        for use in ("temporary", "knob and tube extension", "K&T extension"):
            r = ohmni_calc.run("continuous-load", dict(self.BASE, jurisdiction="chicago", wiring_method="Romex",
                                                       chicago_nm_use=use))
            self.assertEqual(self.method_check(r).state, "pass", use)
        with self.assertRaises(ValueError):
            ohmni_calc.run("continuous-load", dict(self.BASE, jurisdiction="chicago", wiring_method="NM",
                                                   chicago_nm_use="new office"))
        with self.assertRaises(ValueError):
            ohmni_calc.run("continuous-load", dict(self.BASE, jurisdiction="chicago", wiring_method="NMS"))

    def test_uf_only_for_the_four_uses_chicago_permits(self):
        # Off Chicago UF runs at 60 C and passes: 1.25 x 16 = 20.0 A on 20 A, #12 Cu. In Chicago (340.10 as amended):
        # not said MARGINAL with the question first, "other" FAIL, the four uses PASS and the answer names the use.
        off, on = self.run_both(wiring_method="UF")
        self.assertEqual([c.state for c in off.checks], ["pass"])
        self.assertEqual(self.method_check(on).state, "marginal")
        self.assertTrue(on.answer["MARGINAL"].startswith("Which of the four uses Chicago permits for UF"))
        r = ohmni_calc.run("continuous-load", dict(self.BASE, jurisdiction="chicago", wiring_method="UF",
                                                   chicago_uf_use="other"))
        self.assertEqual(self.method_check(r).state, "fail")
        self.assertEqual(r.answer["on a 20 A circuit"], "the load fits; the wiring method fails in Chicago")
        self.assertTrue(r.answer["wiring method in Chicago"].startswith("FAIL"))
        for use, said in (("underground", "underground"), ("direct burial", "underground"),
                          ("single conductor", "single-conductor"), ("PV", "solar PV"),
                          ("heating cable leads", "heating cable")):
            r = ohmni_calc.run("continuous-load", dict(self.BASE, jurisdiction="chicago", wiring_method="UF-B",
                                                       chicago_uf_use=use))
            self.assertEqual(self.method_check(r).state, "pass", use)
            self.assertEqual(r.answer["on a 20 A circuit"], "fits", use)
            self.assertIn(said, r.answer["wiring method in Chicago"], use)
        with self.assertRaises(ValueError):
            ohmni_calc.run("continuous-load", dict(self.BASE, jurisdiction="chicago", wiring_method="UF",
                                                   chicago_uf_use="basement"))
        # The old underground yes or no is gone: the core refuses it as an input nothing reads.
        with self.assertRaises(ValueError):
            ohmni_calc.run("continuous-load", dict(self.BASE, jurisdiction="chicago", wiring_method="UF",
                                                   underground="yes"))

    def test_methods_chicago_does_not_adopt_fail(self):
        # Same 20.0 A on 20 A, #12 Cu, every way. Off Chicago surface nonmetallic raceway and nonmetallic wireway
        # read as raceway and fit. In Chicago Articles 388, 378 and 382 are not adopted: FAIL, never "fits" and
        # never "without change".
        for said, art in (("surface nonmetallic raceway", "388"), ("nonmetallic wireway", "378")):
            off, on = self.run_both(wiring_method=said)
            self.assertEqual(off.answer["on a 20 A circuit"], "fits", said)
            self.assertIsNone(self.method_check(off))
            self.assertFalse(any("Chicago" in k or "Chicago" in v for k, v in off.answer.items()), said)
            self.assertEqual(self.method_check(on).state, "fail", said)
            self.assertIn(art, self.method_check(on).detail)
            self.assertEqual(on.answer["on a 20 A circuit"], "the load fits; the wiring method fails in Chicago")
            self.assertFalse(any("without change" in v for v in on.answer.values()), said)
            self.assertIn("FAIL", on.figure_svg)
        # Round six: "nonmetallic extension" reads the way its abbreviation NMX does, as a cable; in Chicago it is
        # still read by Chicago first and fails.
        ohmni_calc.run("continuous-load", dict(self.BASE, wiring_method="nonmetallic extension"))
        on = ohmni_calc.run("continuous-load", dict(self.BASE, jurisdiction="chicago",
                                                    wiring_method="nonmetallic extension"))
        self.assertEqual(self.method_check(on).state, "fail")
        self.assertIn("382", self.method_check(on).detail)

    def test_cable_tray_is_limited_in_chicago(self):
        # Off Chicago "cable tray" is a word this calculator refuses. In Chicago it is limited (392.10 as amended):
        # power conductors in tray go in EMT, IMC or rigid, or are MI, so it works as raceway, 20.0 A fits.
        with self.assertRaises(ValueError):
            ohmni_calc.run("continuous-load", dict(self.BASE, wiring_method="cable tray"))
        on = ohmni_calc.run("continuous-load", dict(self.BASE, jurisdiction="chicago", wiring_method="cable tray"))
        self.assertIsNone(self.method_check(on))
        self.assertEqual(on.answer["on a 20 A circuit"], "fits")
        self.assertIn("392.10", on.answer["wiring method in Chicago"])
        self.assertTrue(any("TRAY in Chicago" in w for w in on.warnings))

    def test_mc_and_ac_are_limited_words_only(self):
        # MC and AC: a warning and an answer line with Chicago's limits; the verdict stays a clean fit.
        for said, kind in (("MC", "MC"), ("MC cable", "MC"), ("BX", "AC"), ("AC", "AC")):
            off, on = self.run_both(wiring_method=said)
            self.assertNotIn("wiring method in Chicago", off.answer)
            self.assertEqual([c.state for c in on.checks], ["pass"], said)
            self.assertEqual(on.answer["on a 20 A circuit"], "fits")
            self.assertTrue(on.answer["wiring method in Chicago"].startswith(kind + " limited"), said)
            self.assertIn("25 ft", on.answer["wiring method in Chicago"])
            self.assertTrue(any("in Chicago" in w for w in on.warnings))
            self.assertIn("chicago_wiring_methods", on.tables_used)

    def test_conduit_is_unchanged_and_says_so(self):
        # EMT: Chicago adopts the sections this uses without change. Same 20.0 A, same wire, same verdict.
        off, on = self.run_both(wiring_method="EMT")
        self.assertEqual(off.answer["wire"], on.answer["wire"])
        self.assertEqual(on.answer["on a 20 A circuit"], "fits")
        self.assertIn("without change", on.answer["Chicago"])
        # ENT is not adopted in Chicago: FAIL there, nothing off it.
        off, on = self.run_both(wiring_method="ENT")
        self.assertIsNone(self.method_check(off))
        self.assertEqual(self.method_check(on).state, "fail")


if __name__ == "__main__":
    unittest.main()
