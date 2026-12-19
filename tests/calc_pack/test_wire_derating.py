"""Hand-checked cases for wire derating. Run: uv run pytest tests/calc_pack"""
import unittest

import ohmni_calc
from ohmni_calc import tables

# With either continuous or non-continuous amps given, both are must-haves now (review F05). Cases written before
# that gave the other as nothing, which counted as 0, so they give 0 now and their numbers do not move.
# Astra review (2026-11-20): rooftop_in_sun is asked every time, and with more than three current-carrying wires
# so is nipple (or raceway_length_in). Cases written before that are indoor runs in full-length raceway, so they
# give "no" to both and their numbers do not move.
BASE = {"material": "cu", "size": "12", "insulation": "90C", "ambient_c": 40, "ccc": 6, "continuous_amps": 16,
        "noncontinuous_amps": 0, "rooftop_in_sun": "no", "wet_location": "no", "nipple": "no"}
COOL = {"material": "cu", "insulation": "90C", "ambient_c": 30, "ccc": 3, "rooftop_in_sun": "no", "wet_location": "no"}
NIP = {"nipple": "no"}
NC0 = {"noncontinuous_amps": 0}


def by(r, start):
    hits = [c.passed for c in r.checks if c.name.startswith(start)]
    assert len(hits) == 1, (start, [c.name for c in r.checks])
    return hits[0]


class WireDerating(unittest.TestCase):
    def test_number_12_thhn_six_wires_hot_room_16_amps_continuous(self):
        r = ohmni_calc.run("wire-derating", BASE)
        # 90C column #12 Cu = 30 A. Ambient: sqrt((90 - 40) / (90 - 30)) = sqrt(0.8333) = 0.913.
        # Six wires: 0.80. 30 x 0.913 x 0.80 = 21.9 A derated.
        # Sized load: 1.25 x 16 = 20.0 A, so a 20 A device. 20 A is 100 A or under and no 75 C marking given,
        # so the 60 C column: #12 Cu 60C = 20 A. Usable = min(21.9, 20) = 20.0 A.
        # Condition 1: 20.0 <= 20 at the lug, pass. Condition 2: 16 <= 21.9 derated, pass.
        # Device: 20 is a standard rating, #12 Cu small-wire limit 20 A, so the wire allows 20 A. 20 <= 20, pass.
        self.assertEqual(r.answer["usable ampacity"], "20.0 A")
        self.assertEqual(r.answer["largest device"], "20 A")
        self.assertEqual(r.answer["terminal limit"], "20 A at 60C")
        self.assertEqual(r.answer["the load"], "carries it on a 20 A device")
        self.assertTrue(all(c.passed for c in r.checks))
        self.assertTrue(any("60 C" in w and "marked 75 C" in w for w in r.warnings))
        self.assertIn("continuous_load_factor", r.tables_used)

    def test_reviewer_case_number_12_with_24_amps_fails(self):
        # #12 Cu 90C, 30 C, 3 wires: 30 x 1.000 x 1.00 = 30.0 A derated.
        # 24 A non-continuous: sized 24.0 A, smallest device 25 A. 25 A <= 100 A, unmarked: 60C, #12 = 20 A.
        # Condition 1: 24.0 > 20, FAIL. Condition 2: 24 <= 30.0, pass.
        # Device: #12 Cu is held to 20 A (small-wire limit). 25 A device > 20 A, FAIL.
        r = ohmni_calc.run("wire-derating", dict(COOL, size="12", load_amps=24, continuous=False))
        # Round five: each check on its own facts. Condition 1 fails at 60 C (20 A) and passes at 75 C (25 A), and
        # the lugs were not said: MARGINAL, read the lugs. The 20 A small-wire limit fails protection either way.
        self.assertEqual([c.state for c in r.checks if c.name.startswith("Condition 1")], ["marginal"])
        self.assertTrue(by(r, "Condition 2"))
        self.assertFalse(by(r, "The wire is protected"))
        self.assertEqual(r.answer["largest device"], "20 A")
        self.assertTrue(r.answer["the load"].startswith("not protected"))
        self.assertIn("Also MARGINAL: Read the temperature marked on the lugs", r.answer["the load"])
        # #10 Cu: 60C 30 A >= 24.0; derated 40 >= 24; allows 30 A >= 25 A device. Smallest is #10.
        self.assertEqual(r.answer["smallest wire for the load"], "#10 Cu")
        # Marked 75 C: #12 75C = 25 A, so 24.0 <= 25 passes condition 1, but the 25 A device still beats the
        # 20 A small-wire limit. Still a FAIL.
        r75 = ohmni_calc.run("wire-derating", dict(COOL, size="12", load_amps=24, continuous=False,
                                                   terminals_marked_75c=True))
        self.assertTrue(by(r75, "Condition 1"))
        self.assertTrue(by(r75, "Condition 2"))
        self.assertFalse(by(r75, "The wire is protected"))
        # The load itself fits the wire here. What fails is protection, and the answer says that, not "does not
        # carry it" (changed on review: the old wording named the wrong failure).
        self.assertTrue(r75.answer["the load"].startswith("not protected: the 25 A device is over the 20 A"))

    def test_reviewer_case_3_0_at_195_amps_continuous_fails(self):
        # 3/0 Cu 90C = 225 A, 30 C, 3 wires: derated 225.0 A.
        # Sized: 1.25 x 195 = 243.75 A, so a 250 A device. Over 100 A: 75C column, 3/0 = 200 A.
        # Condition 1: 243.75 > 200, FAIL. Condition 2: 195 <= 225.0, pass.
        # Device: usable min(225, 200) = 200 A, a standard rating, so the wire allows 200 A. 250 > 200, FAIL.
        r = ohmni_calc.run("wire-derating", dict(COOL, size="3/0", load_amps=195, continuous=True))
        self.assertFalse(by(r, "Condition 1"))
        self.assertTrue(by(r, "Condition 2"))
        self.assertFalse(by(r, "The wire is protected"))
        self.assertTrue(r.answer["sized load"].startswith("243.8 A"))
        # 4/0 Cu 75C = 230 < 243.75, no. 250 kcmil 75C = 255 >= 243.75; derated 290 >= 195;
        # usable 255 is not standard, next up 300 >= 250 A device. Smallest is 250 kcmil.
        self.assertEqual(r.answer["smallest wire for the load"], "250 kcmil Cu")

    def test_nine_wires_falls_short_and_finds_number_10(self):
        # 30 x 0.913 x 0.70 = 19.2 A derated. 20 A non-continuous: sized 20.0, 20 A device, 60C #12 = 20 A.
        # Condition 1: 20.0 <= 20 pass. Condition 2: 20 > 19.2, FAIL.
        r = ohmni_calc.run("wire-derating", dict(BASE, ccc=9, continuous_amps=None, noncontinuous_amps=None,
                                                 load_amps=20, continuous="no"))
        self.assertEqual(r.answer["usable ampacity"], "19.2 A")
        self.assertFalse(by(r, "Condition 2"))
        # #10: 40 x 0.913 x 0.70 = 25.6 A >= 20; 60C 30 A >= 20.0; allows 30 A >= 20 A. Smallest #10.
        self.assertEqual(r.answer["smallest wire for the load"], "#10 Cu")

    def test_aluminum_small_wire_limits(self):
        # #12 Al, marked 75 C: 90C 25 A, 75C 20 A, usable 20 A. 20 is standard, but #12 Al is held to 15 A.
        r = ohmni_calc.run("wire-derating", dict(COOL, material="al", size="12", terminals_marked_75c=True))
        self.assertEqual(r.answer["usable ampacity"], "20.0 A")
        self.assertEqual(r.answer["largest device"], "15 A")
        # #10 Al, marked 75 C: 90C 35 A, 75C 30 A, usable 30 A. #10 Al is held to 25 A.
        r = ohmni_calc.run("wire-derating", dict(COOL, material="aluminum", size="10", terminals_marked_75c=True))
        self.assertEqual(r.answer["largest device"], "25 A")
        self.assertIn("small_conductor_ocpd_limit_al", r.tables_used)

    def test_missing_wire_count_ambient_or_continuous_asks(self):
        with self.assertRaises(ValueError):
            ohmni_calc.run("wire-derating", {k: v for k, v in BASE.items() if k != "ccc"})
        with self.assertRaises(ValueError):
            ohmni_calc.run("wire-derating", {k: v for k, v in BASE.items() if k != "ambient_c"})
        with self.assertRaises(ValueError):
            ohmni_calc.run("wire-derating", dict(COOL, size="12", load_amps=16))

    def test_picture_has_the_headline(self):
        r = ohmni_calc.run("wire-derating", BASE)
        self.assertTrue(r.figure_svg.startswith("<svg"))
        self.assertIn("Usable 20.0 A", r.figure_svg)
        self.assertIn("21.9", r.figure_svg)
        self.assertIn("60C", r.figure_svg)

    def test_60c_terminals_unless_marked_and_fahrenheit(self):
        # #4 Cu 90C = 95 A. 86 F = (86 - 32) x 5 / 9 = 30 C, factor 1.0. Three wires: 1.0. Derated 95 A.
        # At 75C the wire would allow 85 A -> next up 90 A, which is 100 A or under, so unmarked means 60C:
        # #4 Cu 60C = 70 A. Usable 70 A, a standard rating: 70 A device.
        r = ohmni_calc.run("wire-derating", {"material": "cu", "size": "4", "insulation": "90C",
                                             "ambient_f": 86, "ccc": 3, "rooftop_in_sun": "no", "wet_location": "no"})
        self.assertEqual(r.answer["usable ampacity"], "70.0 A")
        self.assertEqual(r.answer["largest device"], "70 A")
        self.assertTrue(any("85.0 A" in w for w in r.warnings))
        # Marked 75 C: usable 85 A. 85 is not standard, next up 90 A. Round down (multi-outlet): 80 A.
        r = ohmni_calc.run("wire-derating", {"material": "cu", "size": "4", "insulation": "90C",
                                             "ambient_f": 86, "ccc": 3, "terminals_marked_75c": "yes",
                                             "rooftop_in_sun": "no", "wet_location": "no"})
        self.assertEqual(r.answer["usable ampacity"], "85.0 A")
        self.assertTrue(r.answer["largest device"].startswith("90 A"))
        self.assertIn("80 A on a multi-outlet", r.answer["largest device"])

    def test_too_hot_for_the_insulation(self):
        with self.assertRaises(ValueError):
            ohmni_calc.run("wire-derating", dict(BASE, insulation="60C", ambient_c=65))

    def test_60c_insulation_governs_below_75c_terminals(self):
        # #6 Cu, 60C insulation, terminals marked 75 C, 30 C, 3 wires, 45 A continuous.
        # Sized: 1.25 x 45 = 56.25 A, so a 60 A device. Terminals 75 C, insulation 60 C: the cooler is 60 C.
        # #6 Cu 60C = 55 A. Condition 1: 56.25 > 55, FAIL (before the fix it read 65 A at 75 C and passed).
        # #4 Cu 60C = 70 A >= 56.25; derated 70 >= 45; 70 is standard, allows 70 A >= 60 A. Smallest is #4.
        r = ohmni_calc.run("wire-derating", dict(COOL, size="6", insulation="60C", terminals_marked_75c=True,
                                                 continuous_amps=45, **NC0))
        self.assertFalse(by(r, "Condition 1"))
        self.assertEqual(r.answer["terminal limit"], "55 A at 60C")
        self.assertEqual(r.answer["smallest wire for the load"], "#4 Cu")
        self.assertNotIn("carries it", r.answer["the load"])
        # 2/0 Cu, 60C insulation, 117 A continuous: 1.25 x 117 = 146.25 A, a 150 A device. Over 100 A and larger
        # than #1: 75 C terminals, but the 60C insulation governs: 2/0 60C = 145 A. 146.25 > 145, FAIL.
        r = ohmni_calc.run("wire-derating", dict(COOL, size="2/0", insulation="60C", continuous_amps=117, **NC0))
        self.assertFalse(by(r, "Condition 1"))
        self.assertEqual(r.answer["terminal limit"], "145 A at 60C")
        self.assertTrue(r.answer["the load"].startswith("does not carry it"))

    def test_device_with_no_load_is_still_checked(self):
        # #12 Cu 90C, 30 C, 3 wires, a 30 A device and no load. 30 A, unmarked: 60C, #12 = 20 A, usable 20 A,
        # a standard rating, and #12 Cu is held to 20 A. 30 A > 20 A, FAIL.
        r = ohmni_calc.run("wire-derating", dict(COOL, size="12", device_amps=30))
        self.assertFalse(by(r, "The wire is protected by the 30 A device"))
        self.assertIn("over the 20 A", r.answer["the device"])
        self.assertNotIn("the load", r.answer)

    def test_multi_outlet_receptacle_circuit_gets_no_next_size_up(self):
        # #10 Cu 90C = 40 A. 45 C: sqrt((90 - 45) / (90 - 30)) = sqrt(0.75) = 0.866. Nine wires: 0.70.
        # 40 x 0.866 x 0.70 = 24.25 A derated. 20 A continuous: 1.25 x 20 = 25.0 A, a 25 A device.
        # 25 A, unmarked: 60C, #10 = 30 A. Usable min(24.25, 30) = 24.25 A, not standard: next size up 25 A.
        # Not told: passes only on the next size up. Astra review finding 3 changed this from a pass with a warning
        # to MARGINAL that asks the question; the protection check reads MARGINAL, never a clean PASS.
        hot = {"material": "cu", "size": "10", "insulation": "90C", "ambient_c": 45, "ccc": 9, "continuous_amps": 20,
               "noncontinuous_amps": 0, "rooftop_in_sun": "no", "wet_location": "no", "nipple": "no"}
        r = ohmni_calc.run("wire-derating", hot)
        self.assertTrue(by(r, "The wire is protected"))
        self.assertEqual([c.state for c in r.checks if c.name.startswith("The wire is protected")], ["marginal"])
        self.assertTrue(r.answer["the load"].startswith("MARGINAL. Is this a multi-outlet receptacle circuit"))
        self.assertNotIn("carries the", r.figure_svg)
        self.assertIn("MARGINAL", r.figure_svg)
        self.assertTrue(any("multi_outlet_receptacle_circuit" in w for w in r.warnings))
        # Receptacle circuit: round down only, 20 A. 25 A device > 20 A, FAIL.
        # #8: 55 x 0.866 x 0.70 = 33.3 A, 60C 40 A, usable 33.3, round down 30 A >= 25 A. Smallest #8.
        r = ohmni_calc.run("wire-derating", dict(hot, multi_outlet_receptacle_circuit="yes"))
        self.assertFalse(by(r, "The wire is protected"))
        self.assertEqual(r.answer["largest device"], "20 A on a multi-outlet receptacle circuit")
        self.assertEqual(r.answer["smallest wire for the load"], "#8 Cu")
        # Not a receptacle circuit: the next size up stands, and no warning.
        r = ohmni_calc.run("wire-derating", dict(hot, multi_outlet_receptacle_circuit=False))
        self.assertTrue(by(r, "The wire is protected"))
        self.assertEqual(r.answer["the load"], "carries it on a 25 A device")
        self.assertFalse(any("multi_outlet_receptacle_circuit" in w for w in r.warnings))

    def test_number_2_on_110_amps_asks_the_lug_like_100_amps_and_under(self):
        # #2 Cu 90C = 130 A, 30 C, 3 wires: 130 A derated. The 110 A device is over 100 A, but #2 is in the #14
        # through #1 range, and a terminal for those sizes is 60 C on any circuit unless the gear is listed and
        # marked 75 C (110.14(C)(1)(a)). Not said: worked at 60 C, #2 Cu 60C = 95 A, next size up 100 A, 110 over
        # it: fails. At 75 C: 115 A, next size up 125 A, 110 within it: passes. Between: MARGINAL, asking the lug.
        r = ohmni_calc.run("wire-derating", dict(COOL, size="2", device_amps=110))
        self.assertEqual(r.answer["terminal limit"], "95 A at 60C")
        self.assertTrue(r.answer["the device"].startswith("MARGINAL. Read the temperature marked on the lugs"))
        self.assertIn("#1 and smaller wire on any circuit", r.answer["the device"])
        self.assertEqual([c.state for c in r.checks if c.name.startswith("The wire is protected")], ["marginal"])
        # Marked 75 C: 115 A at 75 C, PASS, and no 60 C warning.
        r = ohmni_calc.run("wire-derating", dict(COOL, size="2", device_amps=110, terminals_marked_75c=True))
        self.assertTrue(by(r, "The wire is protected"))
        self.assertEqual(r.answer["terminal limit"], "115 A at 75C")
        self.assertFalse(any("Terminals taken as 60 C" in w for w in r.warnings))

    def test_lug_marked_60c_only_holds_any_circuit_to_60c(self):
        # They read the lug: 60 C only. #2 Cu 60C = 95 A. Usable 95 A, next size up 100 A. 110 > 100, FAIL.
        for said in (dict(terminals_marked_60c_only="yes"), dict(terminal="60C")):
            r = ohmni_calc.run("wire-derating", dict(COOL, size="2", device_amps=110, **said))
            self.assertFalse(by(r, "The wire is protected"))
            self.assertEqual(r.answer["terminal limit"], "95 A at 60C")
            self.assertTrue(any("marked 60 C only" in w for w in r.warnings))
        with self.assertRaises(ValueError):
            ohmni_calc.run("wire-derating", dict(COOL, size="2", device_amps=110, terminal="60C",
                                                 terminals_marked_75c=True))

    def test_number_1_on_125_amps_and_big_wire(self):
        # #1 Cu on a 125 A device, lugs not said. 60 C: 110 A, a standard rating, 125 over it: fails. 75 C: 130 A,
        # next size up 150 A: passes. MARGINAL, asking the lug. Marked 75 C: PASS at 130 A.
        r = ohmni_calc.run("wire-derating", dict(COOL, size="1", device_amps=125))
        self.assertEqual(r.answer["terminal limit"], "110 A at 60C")
        self.assertTrue(r.answer["the device"].startswith("MARGINAL. Read the temperature marked on the lugs"))
        r = ohmni_calc.run("wire-derating", dict(COOL, size="1", device_amps=125, terminals_marked_75c="yes"))
        self.assertTrue(by(r, "The wire is protected"))
        self.assertEqual(r.answer["terminal limit"], "130 A at 75C")
        # 1/0 Cu on 125 A, lugs not said: past the #14 through #1 range and over 100 A, so 75 C, 150 A. PASS clean.
        r = ohmni_calc.run("wire-derating", dict(COOL, size="1/0", device_amps=125))
        self.assertEqual(r.answer["terminal limit"], "150 A at 75C")
        self.assertTrue(by(r, "The wire is protected"))
        self.assertFalse(any("MARGINAL" in str(v) for v in r.answer.values()))
        # 3/0 Cu on 200 A: 75 C, 200 A, and no 60 C warning because the wire is larger than #1.
        r = ohmni_calc.run("wire-derating", dict(COOL, size="3/0", device_amps=200))
        self.assertEqual(r.answer["terminal limit"], "200 A at 75C")
        self.assertFalse(any("Terminals taken as 60 C" in w for w in r.warnings))

    def test_warnings_name_the_neutral_cables_and_heat_adders(self):
        r = ohmni_calc.run("wire-derating", BASE)
        self.assertTrue(any("two phase wires and a neutral off a three-phase wye" in w for w in r.warnings))
        # A column, not a name: the cable limit cannot be applied, so it says to give the cable name.
        self.assertTrue(any("NM and UF" in w and "give the cable name" in w for w in r.warnings))
        # The rooftop adder is now an input (Astra finding 1), so the old "not applied" warning is gone.
        self.assertFalse(any("not applied" in w and "rooftop" in w for w in r.warnings))
        self.assertTrue(any("hottest temperature along the run" in w for w in r.warnings))

    def test_carries_it_never_beside_a_failed_check(self):
        for case in (dict(COOL, size="12", load_amps=24, continuous=False),
                     dict(COOL, size="6", insulation="60C", terminals_marked_75c=True, continuous_amps=45, **NC0),
                     dict(COOL, size="12", continuous_amps=16, device_amps=15, **NC0)):
            r = ohmni_calc.run("wire-derating", case)
            self.assertFalse(all(c.passed for c in r.checks))
            self.assertNotIn("carries it", r.answer.get("the load", ""))
            self.assertNotIn("carries the", r.figure_svg)

    def test_lug_temperature_as_a_number_means_the_same_as_text(self):
        # #1 Cu 90C, 30 C, 3 wires: 145 A derated. 120 A non-continuous on their 125 A device.
        # 60 in any form means the lug is marked 60 C only: #1 Cu 60C = 110 A.
        # Condition 1: 120.0 > 110, FAIL. Usable min(145, 110) = 110 A, a standard rating, so the wire allows
        # 110 A. 125 > 110, FAIL. Before the fix the number 60 read as "not marked" and ran at 75 C: 130 A, pass.
        case = dict(COOL, size="1", load_amps=120, continuous="no", device_amps=125)
        for said in (60, 60.0, "60", "60C", "60 c"):
            r = ohmni_calc.run("wire-derating", dict(case, terminals_marked_75c=said))
            self.assertEqual(r.answer["terminal limit"], "110 A at 60C", said)
            self.assertFalse(by(r, "Condition 1"))
            self.assertFalse(by(r, "The wire is protected"))
            self.assertTrue(r.answer["the load"].startswith("does not carry it"))
            self.assertTrue(any("marked 60 C only" in w for w in r.warnings))
        # 75 in any form means marked 75 C: #1 Cu 75C = 130 A. 120.0 <= 130, and 130 is not standard, next up
        # 150 A >= 125 A. Pass.
        for said in (75, "75", "75C"):
            r = ohmni_calc.run("wire-derating", dict(case, terminals_marked_75c=said))
            self.assertEqual(r.answer["terminal limit"], "130 A at 75C", said)
            self.assertEqual(r.answer["the load"], "carries it on a 125 A device")
        # Any other number is a question, not an answer.
        for said in (90, 1, "90C", 0):
            with self.assertRaises(ValueError):
                ohmni_calc.run("wire-derating", dict(case, terminals_marked_75c=said))

    def test_under_15_amps_the_next_size_up_is_a_10_amp_fuse(self):
        # #14 Cu 90C = 25 A, 30 C, 41 wires: 25 x 1.000 x 0.35 = 8.75 A derated. 15 A device, 60C, #14 = 15 A.
        # Usable min(8.75, 15) = 8.75 A. Not a standard rating. Counting the fuse-only ratings, the next size up
        # is 10 A, a fuse. A 15 A breaker is over that, so the wire is NOT protected.
        # Before the fix the next size up skipped to 15 A and it passed.
        case = dict(COOL, size="14", ccc=41, load_amps=8, continuous="no", nec_edition=2017, **NIP)
        r = ohmni_calc.run("wire-derating", dict(case, device_amps=15))
        self.assertEqual(r.answer["usable ampacity"], "8.8 A")
        self.assertFalse(by(r, "The wire is protected by the 15 A device"))
        self.assertTrue(by(r, "Condition 1"))
        self.assertTrue(by(r, "Condition 2"))
        self.assertEqual(r.answer["the load"].split(".")[0],
                         "not protected: the 15 A device is over the 10 A fuse this wire allows")
        # Round down for a multi-outlet receptacle circuit: none. 210.18 rates one 15, 20, 30, 40 or 50 A, so a 6 A
        # fuse is never offered there (review finding 4, 2026-12-10; it used to say "6 A fuse").
        self.assertEqual(r.answer["largest device"],
                         "10 A fuse (none on a multi-outlet receptacle circuit, which is rated 15 A at least)")
        self.assertTrue(any("No standard breaker is that small" in w for w in r.warnings))
        self.assertIn("standard_fuse_only_ratings", r.tables_used)
        self.assertIn("FAIL  15 A device over the 10 A fuse this wire allows", r.figure_svg)
        # On a 10 A fuse: 8.0 <= 15 at the lug, 8 <= 8.75 derated, 10 >= 8.0, and 10 <= 10. Pass, when they say it
        # is not a multi-outlet receptacle circuit; 10 A is the next size up over 8.75 (Astra finding 3).
        r = ohmni_calc.run("wire-derating", dict(case, device_amps=10, multi_outlet_receptacle_circuit="no"))
        self.assertTrue(all(c.passed for c in r.checks))
        self.assertEqual(r.answer["the load"], "carries it on a 10 A fuse")

    def test_under_15_amps_2023_the_next_size_up_is_a_10_amp_breaker_or_fuse(self):
        # NEC 2023, the same wire: 25 x 1.000 x 0.35 = 8.75 A. Table 240.6(A) 2023 prints 10 A for breakers and
        # fuses, so the next size up is 10 A of either kind; the 15 A device is still over it. On a multi-outlet
        # receptacle circuit: none. 10 A may not feed receptacle outlets (210.18 Exception No. 2, printed 70-83)
        # and 6 A is not a branch-circuit rating (review finding 4, 2026-12-10).
        case = dict(COOL, size="14", ccc=41, load_amps=8, continuous="no", **NIP)
        r = ohmni_calc.run("wire-derating", dict(case, device_amps=15))
        self.assertEqual(r.table_edition, 2023)
        self.assertEqual(r.answer["usable ampacity"], "8.8 A")
        self.assertFalse(by(r, "The wire is protected by the 15 A device"))
        self.assertTrue(r.answer["the load"].startswith("not protected: the 15 A device is over the 10 A"))
        self.assertNotIn("10 A fuse this wire", r.answer["the load"])
        self.assertTrue(r.answer["largest device"].startswith("10 A"))
        self.assertIn("(none on a multi-outlet receptacle circuit", r.answer["largest device"])
        self.assertNotIn("6 A", r.answer["largest device"])
        r = ohmni_calc.run("wire-derating", dict(case, device_amps=10, multi_outlet_receptacle_circuit="no"))
        self.assertTrue(all(c.passed for c in r.checks))

    def test_picture_and_answer_name_the_failure_that_really_failed(self):
        # (a) #12 Cu 90C, 30 C, 9 wires: 30 x 1.000 x 0.70 = 21.0 A derated. Their 25 A device, 16 A non-continuous.
        # 25 A, unmarked: 60C, #12 = 20 A. Usable min(21.0, 20) = 20 A, standard, small-wire limit 20 A.
        # Condition 1: 16.0 <= 20, pass. Condition 2: 16 <= 21.0, pass. Fits: 25 >= 16.0, pass.
        # Protection: 25 > 20, FAIL. So the failure is protection, not the load.
        r = ohmni_calc.run("wire-derating", dict(COOL, size="12", ccc=9, load_amps=16, continuous="no",
                                                 device_amps=25, **NIP))
        self.assertTrue(by(r, "Condition 1") and by(r, "Condition 2"))
        self.assertFalse(by(r, "The wire is protected"))
        self.assertTrue(r.answer["the load"].startswith("not protected: the 25 A device is over the 20 A this wire "
                                                        "allows"))
        svg = r.figure_svg
        self.assertNotIn("short for", svg)
        self.assertIn("your 25 A device", svg)
        self.assertIn("largest this wire allows: 20 A", svg)
        self.assertIn("FAIL  25 A device over the 20 A this wire allows", svg)
        # the two device labels sit on different lines
        import re
        ys = {m.group(2): float(m.group(1)) for m in
              re.finditer(r'<text x="[\d.]+" y="([\d.]+)"[^>]*>(your 25 A device|largest this wire allows: 20 A)<', svg)}
        self.assertEqual(len(ys), 2)
        self.assertGreaterEqual(abs(ys["your 25 A device"] - ys["largest this wire allows: 20 A"]), 24)
        # (b) No load, their 30 A device on #12: the worksheet fails protection and the picture says so and shows 30 A.
        r = ohmni_calc.run("wire-derating", dict(COOL, size="12", device_amps=30))
        self.assertIn("your 30 A device", r.figure_svg)
        self.assertIn("FAIL  30 A device over the 20 A this wire allows", r.figure_svg)
        # A 20 A device on the same wire passes, and the picture says that too, with one label for both.
        r = ohmni_calc.run("wire-derating", dict(COOL, size="12", device_amps=20))
        self.assertIn("PASS  20 A device is within the 20 A this wire allows", r.figure_svg)
        self.assertIn("your 20 A device, the largest this wire allows", r.figure_svg)
        # No load and no device: no check, so no verdict.
        r = ohmni_calc.run("wire-derating", dict(COOL, size="12"))
        self.assertEqual(r.checks, [])
        self.assertNotIn("PASS", r.figure_svg)
        self.assertNotIn("FAIL", r.figure_svg)

    def test_a_load_a_hair_over_the_derated_ampacity_shows_which_side(self):
        # #3 Cu 90C: 115 A. 40 C: sqrt((90 - 40) / 60) = 0.91287. Six wires: 0.80. 115 x 0.91287 x 0.80 = 83.984 A.
        # An 84 A load is over it. To the tenth that is "84 A against 84.0 A": the limit gets the decimals that
        # tell them apart, and the load stays as typed.
        r = ohmni_calc.run("wire-derating", dict(COOL, size="3", ambient_c=40, ccc=6, continuous_amps=0,
                                                 noncontinuous_amps=84, terminals_marked_75c="yes", nipple="no"))
        c2 = next(c for c in r.checks if c.name.startswith("Condition 2"))
        self.assertEqual(c2.state, "fail")
        self.assertEqual(c2.detail, "84 A against 83.98 A. Too small after derating.")
        self.assertIn("the 84 A load is over the 83.98 A derated ampacity", r.answer["the load"])
        self.assertEqual(r.answer["derated"], "115 x 0.913 x 0.80 = 83.98 A")
        self.assertEqual(r.answer["usable ampacity"], "83.98 A")
        self.assertIn("Actual 84 A against 83.98 A derated.", r.figure_svg)
        # Away from the line the tenth stands: 80 A against 84.0 A.
        r = ohmni_calc.run("wire-derating", dict(COOL, size="3", ambient_c=40, ccc=6, continuous_amps=0,
                                                 noncontinuous_amps=80, terminals_marked_75c="yes", nipple="no"))
        self.assertEqual(next(c for c in r.checks if c.name.startswith("Condition 2")).detail,
                         "80 A against 84.0 A. Good.")
        # A load typed to the hundredth against a derated figure to the tenth must not read the wrong way round.
        # 40.035 C: sqrt(49.965 / 60) = 0.912551; 115 x 0.912551 x 0.80 = 83.955 A, which the tenth prints as 84.0.
        # An 83.96 A load is over it, so not "83.96 A against 84.0 A": 83.96 A against 83.95 A.
        r = ohmni_calc.run("wire-derating", dict(COOL, size="3", ambient_c=40.035, ccc=6, continuous_amps=0,
                                                 noncontinuous_amps=83.96, terminals_marked_75c="yes", nipple="no"))
        c2 = next(c for c in r.checks if c.name.startswith("Condition 2"))
        self.assertEqual((c2.state, c2.detail), ("fail", "83.96 A against 83.95 A. Too small after derating."))
        # And under it: 40.07 C gives 83.926 A, the tenth 83.9; an 83.92 A load fits, so 83.92 A against 83.93 A.
        r = ohmni_calc.run("wire-derating", dict(COOL, size="3", ambient_c=40.07, ccc=6, continuous_amps=0,
                                                 noncontinuous_amps=83.92, terminals_marked_75c="yes", nipple="no"))
        self.assertEqual(next(c for c in r.checks if c.name.startswith("Condition 2")).detail,
                         "83.92 A against 83.93 A. Good.")

    def test_cold_ambient_credit_is_said_out_loud_in_c_and_f(self):
        # 0 C is colder than the correction table's coldest row, 10 C or less, so it is worked at 10 C:
        # sqrt((90 - 10) / (90 - 30)) = sqrt(1.3333) = 1.155, above 1. The square root at 0 C would give 1.225:
        # the table stops at 10 C, and the equation is not run past it. 0 C = 0 x 9 / 5 + 32 = 32.0 F.
        r = ohmni_calc.run("wire-derating", dict(COOL, size="12", ambient_c=0))
        cold = [w for w in r.warnings if "colder than 30 C" in w]
        self.assertEqual(len(cold), 1)
        self.assertIn("1.155", cold[0])
        amb = next(st for st in r.steps if st.label == "Ambient correction")
        self.assertIn("worked at 10 C", amb.formula)
        self.assertEqual(amb.substitution, "sqrt((90 - 10.0) / (90 - 30))")
        self.assertEqual(amb.result, "1.155")
        # -40 C is held at the same 1.155, not the equation's 1.472.
        r = ohmni_calc.run("wire-derating", dict(COOL, size="12", ambient_c=-40))
        self.assertEqual(next(st for st in r.steps if st.label == "Ambient correction").result, "1.155")
        # 10 C itself is the table's row: no note.
        r = ohmni_calc.run("wire-derating", dict(COOL, size="12", ambient_c=10))
        amb = next(st for st in r.steps if st.label == "Ambient correction")
        self.assertNotIn("worked at 10 C", amb.formula)
        self.assertEqual(amb.result, "1.155")
        self.assertIn("0.0 C", cold[0])
        self.assertIn("32.0 F", cold[0])
        self.assertIn("every foot of the run", cold[0])
        # 30 F typed as F: (30 - 32) x 5 / 9 = -1.1 C, under 10 C, so 1.155 as above.
        r = ohmni_calc.run("wire-derating", {"material": "cu", "size": "12", "insulation": "90C", "ambient_f": 30,
                                             "ccc": 3, "rooftop_in_sun": "no", "wet_location": "no"})
        cold = [w for w in r.warnings if "colder than 30 C" in w]
        self.assertTrue(cold and "1.155" in cold[0] and "-1.1 C" in cold[0] and "30.0 F" in cold[0])
        # At 30 C the factor is 1.000 and there is no credit to warn about.
        r = ohmni_calc.run("wire-derating", dict(COOL, size="12"))
        self.assertFalse(any("colder than 30 C" in w for w in r.warnings))

    def test_terminal_90c_is_refused(self):
        # Review F05b. #8 Cu 90C, 30 C, 3 wires: 55 x 1.000 x 1.00 = 55.0 A derated. 36 A continuous:
        # 1.25 x 36 = 45.0 A, a 45 A device. "terminal": "90C" used to read as marked 75 C: #8 Cu 75C = 50 A,
        # 45.0 <= 50, a pass. No terminal is 90 C, so it now asks.
        case = dict(COOL, size="8", continuous_amps=36, **NC0)
        for said in ("90C", "90 C", "90", 90):
            with self.assertRaises(ValueError) as cm:
                ohmni_calc.run("wire-derating", dict(case, terminal=said))
            self.assertIn("60 or 75", str(cm.exception))
        # 75C still means marked 75 C: 45.0 <= 50 A, carries it.
        r = ohmni_calc.run("wire-derating", dict(case, terminal="75C"))
        self.assertEqual(r.answer["terminal limit"], "50 A at 75C")
        self.assertEqual(r.answer["the load"], "carries it on a 45 A device")
        # Left off, 45 A is 100 A or under: 60 C, #8 Cu 60C = 40 A. 45.0 > 40 at 60 C, but 45.0 <= 50 at 75 C.
        # Astra review finding 6: it fails only on the 60 C default, so MARGINAL asking for the lugs, not a FAIL.
        # The smallest wire that passes every way is still #6 (#6 Cu 60C = 55 A >= 45.0, 75 A derated >= 36).
        r = ohmni_calc.run("wire-derating", case)
        self.assertEqual([c.state for c in r.checks if c.name.startswith("Condition 1")], ["marginal"])
        self.assertTrue(r.answer["the load"].startswith("MARGINAL. Read the temperature marked on the lugs"))
        self.assertEqual(r.answer["smallest wire for the load"], "#6 Cu")
        # 60C still means 60 C only: same 40 A limit.
        r = ohmni_calc.run("wire-derating", dict(case, terminal="60C"))
        self.assertEqual(r.answer["terminal limit"], "40 A at 60C")

    def test_yes_no_and_ranges(self):
        # "no" for continuous is no, never a yes; a 1 is refused. Both ambients at once asks which.
        case = dict(COOL, size="12", load_amps=16)
        r = ohmni_calc.run("wire-derating", dict(case, continuous="no"))
        self.assertEqual(r.answer["sized load"], "16.0 A (1.25 x 0 + 16)")
        for bad in (1, "1", "maybe"):
            with self.assertRaises(ValueError):
                ohmni_calc.run("wire-derating", dict(case, continuous=bad))
        with self.assertRaises(ValueError):
            ohmni_calc.run("wire-derating", dict(case, continuous="no", ambient_f=86))
        with self.assertRaises(ValueError):
            ohmni_calc.run("wire-derating", dict(case, continuous="no", ccc=3000))

    def test_factor_is_a_flagged_table(self):
        self.assertEqual(tables.lookup("continuous_load_factor", "continuous multiplier"), 1.25)
        # Signed against the printed code (verified.json). A changed value would fall back to unchecked: the hash moves.
        self.assertEqual(tables.status("continuous_load_factor"), "verified")
        saved = tables.TABLES["continuous_load_factor"]["values"]["continuous multiplier"]
        try:
            tables.TABLES["continuous_load_factor"]["values"]["continuous multiplier"] = 1.2
            self.assertNotEqual(tables.status("continuous_load_factor"), "verified")
        finally:
            tables.TABLES["continuous_load_factor"]["values"]["continuous multiplier"] = saved
        self.assertEqual(tables.status("continuous_load_factor"), "verified")


    def test_continuous_and_noncontinuous_both_asked(self):
        # Review F05. Only the non-continuous 18 A given: the continuous amps used to default to 0 and pass.
        # Now it asks for the other one by name.
        hot = {"material": "cu", "size": "12", "insulation": "90C", "ambient_c": 40, "ccc": 6, "rooftop_in_sun": "no", "wet_location": "no",
               "nipple": "no"}
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("wire-derating", dict(hot, noncontinuous_amps=18))
        self.assertIn("continuous_amps", str(cm.exception))
        self.assertIn("say 0", str(cm.exception))
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("wire-derating", dict(hot, continuous_amps=16))
        self.assertIn("noncontinuous_amps", str(cm.exception))
        # Zero is an answer they give. By hand: 1.25 x 0 + 18 = 18.0 A sized, a 20 A device, 60 C, #12 = 20 A.
        # Derated 30 x 0.913 x 0.80 = 21.9 A. Condition 1: 18.0 <= 20, pass. Condition 2: 18 <= 21.9, pass.
        r = ohmni_calc.run("wire-derating", dict(hot, continuous_amps=0, noncontinuous_amps=18))
        self.assertEqual(r.answer["sized load"], "18.0 A (1.25 x 0 + 18)")
        self.assertTrue(all(c.passed for c in r.checks))
        # If the 18 A really runs three hours: 1.25 x 18 = 22.5 A sized, over the 20 A 60 C limit. Fails.
        r = ohmni_calc.run("wire-derating", dict(hot, continuous_amps=18, noncontinuous_amps=0))
        # Round five: 22.5 A passes the 25 A of #12 at 75 C, and the lugs were not said: Condition 1 is MARGINAL,
        # read the lugs. The 25 A device over #12's 20 A limit is the certain FAIL.
        self.assertEqual([c.state for c in r.checks if c.name.startswith("Condition 1")], ["marginal"])
        self.assertFalse(by(r, "The wire is protected"))

    def test_insulation_by_name_or_by_column(self):
        # Review F15a. "THHN" was refused. It is the 90 C column, so it gives the same answer as "90C":
        # #12 Cu 90C 30 A x 0.913 x 0.80 = 21.9 A derated; 1.25 x 16 = 20.0 A on a 20 A device, 60 C lug, 20 A.
        r = ohmni_calc.run("wire-derating", dict(BASE, insulation="THHN"))
        self.assertEqual(r.answer["derated"], "30 x 0.913 x 0.80 = 21.9 A")
        self.assertEqual(r.answer["the load"], "carries it on a 20 A device")
        self.assertIn("insulation_temperature_column", r.tables_used)
        self.assertTrue(any(s.label == "Insulation column" and s.result == "90C column" for s in r.steps))
        # Said their way: lower case, a space, a missing hyphen. THWN-2 is 90 C.
        for said in ("thhn", "THWN-2", "thwn 2", "XHHW2"):
            r = ohmni_calc.run("wire-derating", dict(BASE, insulation=said))
            self.assertEqual(r.answer["derated"], "30 x 0.913 x 0.80 = 21.9 A", said)
        # THW is 75 C: #12 Cu 75C 25 A x sqrt((75 - 40) / (75 - 30)) = sqrt(0.7778) = 0.882 x 0.80 = 17.6 A.
        r = ohmni_calc.run("wire-derating", dict(BASE, insulation="THW"))
        self.assertEqual(r.answer["derated"], "25 x 0.882 x 0.80 = 17.6 A")
        # TW is 60 C: 20 A x sqrt((60 - 40) / (60 - 30)) = sqrt(0.6667) = 0.816 x 0.80 = 13.1 A.
        r = ohmni_calc.run("wire-derating", dict(BASE, insulation="TW"))
        self.assertEqual(r.answer["derated"], "20 x 0.816 x 0.80 = 13.1 A")
        # Dual rated THHN/THWN reads both. Wet (now asked every run): the THWN 75 C rating, 17.6 A.
        # Dry: the THHN 90 C rating, 21.9 A.
        r = ohmni_calc.run("wire-derating", dict(BASE, insulation="THHN/THWN", wet_location="yes"))
        self.assertEqual(r.answer["derated"], "25 x 0.882 x 0.80 = 17.6 A")
        r = ohmni_calc.run("wire-derating", dict(BASE, insulation="THHN/THWN"))
        self.assertEqual(r.answer["derated"], "30 x 0.913 x 0.80 = 21.9 A")
        # A name not in the table is refused, and the message lists the names it has.
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("wire-derating", dict(BASE, insulation="SIS"))
        self.assertIn("THHN", str(cm.exception))
        self.assertIn("90C", str(cm.exception))

    def test_a_75_c_lug_beside_not_marked_is_a_contradiction(self):
        # Sixth review F03. #8 Cu THHN, 45 A non-continuous, 50 A device. They say the breaker is not marked 75 C
        # and the lug says 75. The wire is held to the coolest end: 60 C, 40 A, which does not carry 45 A.
        # It used to run at 75 C (50 A) and say "carries it".
        job = {"material": "cu", "size": "8", "insulation": "THHN", "ambient_c": 30, "ccc": 3,
               "continuous_amps": 0, "noncontinuous_amps": 45, "device_amps": 50, "rooftop_in_sun": "no", "wet_location": "no"}
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("wire-derating", dict(job, terminals_marked_75c="no", terminal="75C"))
        self.assertIn("coolest", str(cm.exception))
        r = ohmni_calc.run("wire-derating", dict(job, terminals_marked_75c="no"))
        self.assertTrue(r.answer["the load"].startswith("does not carry it"))


class AstraReview(unittest.TestCase):
    """GPT-6 Astra's six findings (2026-11-20), each on Astra's own input with the fact it put in a note given as
    a real input."""

    def state(self, r):
        return [c.state for c in r.checks]

    def test_finding_1_rooftop_sun_adds_33_c(self):
        job = {"material": "cu", "size": "12", "insulation": "THHN", "ambient_c": 40, "ccc": 6, "load_amps": 16,
               "continuous": True, "device_amps": 20, "nipple": "no", "wet_location": "no"}
        # EMT in sun, 1/2 in above the roof. 0.5 < 7/8 in: 40 + 33 = 73 C.
        # sqrt((90 - 73) / (90 - 30)) = sqrt(0.2833) = 0.532. 30 x 0.532 x 0.80 = 12.8 A. 16 A load > 12.8: FAIL,
        # and it fails at 75 C lugs too, because derating is what fails. Before: PASS at 21.9 A.
        r = ohmni_calc.run("wire-derating", dict(job, rooftop_in_sun="yes", height_above_roof_in=0.5))
        self.assertEqual(r.answer["derated"], "30 x 0.532 x 0.80 = 12.8 A")
        self.assertTrue(r.answer["the load"].startswith("does not carry it"))
        self.assertIn("fail", self.state(r))
        self.assertIn("rooftop_sun_adder", r.tables_used)
        # 7/8 in or more above the roof: no adder in 2017. 30 x 0.913 x 0.80 = 21.9 A, carries it.
        r = ohmni_calc.run("wire-derating", dict(job, rooftop_in_sun="yes", height_above_roof_in=1))
        self.assertEqual(r.answer["derated"], "30 x 0.913 x 0.80 = 21.9 A")
        # XHHW-2 is exempt from the adder: 21.9 A again.
        r = ohmni_calc.run("wire-derating", dict(job, insulation="XHHW-2", rooftop_in_sun="yes",
                                                 height_above_roof_in=0))
        self.assertEqual(r.answer["derated"], "30 x 0.913 x 0.80 = 21.9 A")
        # Asked every time, and the height when it is yes.
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("wire-derating", job)
        self.assertIn("rooftop_in_sun", str(cm.exception))
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("wire-derating", dict(job, rooftop_in_sun="yes"))
        self.assertIn("height_above_roof_in", str(cm.exception))

    def test_rooftop_line_is_3_4_in_in_2023_and_7_8_in_in_2017(self):
        # Review finding 1 (2026-12-10). NEC 2023 310.15(B)(2) (printed 70-184): the adder applies under 3/4 in
        # (19 mm). NEC 2017 310.15(B)(3)(c): under 7/8 in. At 0.8 in: 2023 no adder, 2017 adds 33 C.
        job = {"material": "cu", "size": "12", "insulation": "THHN", "ambient_c": 40, "ccc": 6, "load_amps": 16,
               "continuous": True, "device_amps": 20, "nipple": "no", "wet_location": "no",
               "rooftop_in_sun": "yes", "height_above_roof_in": 0.8}
        r = ohmni_calc.run("wire-derating", job)
        self.assertEqual(r.table_edition, 2023)
        self.assertEqual(r.answer["derated"], "30 x 0.913 x 0.80 = 21.9 A")
        step = [s for s in r.steps if s.label == "Rooftop sun adder"][0]
        self.assertEqual(step.result, "no adder: 0.8 in is not under 3/4 in")
        self.assertIn("under 3/4 in above it", step.formula)
        self.assertIn("310.15(B)(2)", step.formula)
        self.assertTrue(any("NEC 2023 rule adds the rooftop heat only under 3/4 inch" in w for w in r.warnings))
        self.assertFalse(any("2017 and 2023 alike" in w for w in r.warnings))
        r = ohmni_calc.run("wire-derating", dict(job, nec_edition=2017))
        self.assertEqual(r.answer["derated"], "30 x 0.532 x 0.80 = 12.8 A")
        self.assertIn("under 7/8 in above it", [s for s in r.steps if s.label == "Rooftop sun adder"][0].formula)
        # Under 3/4 in, both editions add it: 0.5 in.
        r = ohmni_calc.run("wire-derating", dict(job, height_above_roof_in=0.5))
        self.assertEqual(r.answer["derated"], "30 x 0.532 x 0.80 = 12.8 A")

    def test_ten_amp_device_on_a_receptacle_circuit(self):
        # Review finding 4 (2026-12-10). NEC 2023 210.18 Exception No. 2 (printed 70-83): a 10 A branch circuit
        # does not supply receptacle outlets. NEC 2017 has no 10 A branch-circuit rating (210.18: 15, 20, 30, 40,
        # 50 A for more than one outlet). #14 Cu at 30 C allows 15 A, so protection alone passed it before.
        job = {"material": "cu", "size": "14", "insulation": "THHN", "ambient_c": 30, "ccc": 3, "nipple": "no",
               "rooftop_in_sun": "no", "wet_location": "no", "device_amps": 10}
        for ed in (2023, 2017):
            r = ohmni_calc.run("wire-derating", dict(job, multi_outlet_receptacle_circuit="yes", nec_edition=ed))
            rec = [c for c in r.checks if c.name == "A 10 A device on a multi-outlet receptacle circuit"][0]
            self.assertEqual(rec.state, "fail")
            self.assertTrue(r.answer["the device"].startswith("not a rating for a receptacle circuit"))
            self.assertEqual(r.answer["largest device"], "15 A on a multi-outlet receptacle circuit")
            self.assertIn("multi_outlet_branch_ratings", r.tables_used)
            self.assertIn("210.18 Exception No. 2, NEC 2023" if ed == 2023 else "NEC 2017 has no 10 A", rec.detail)
            # not said: MARGINAL on the question, never a pass
            r = ohmni_calc.run("wire-derating", dict(job, nec_edition=ed))
            self.assertEqual([c.state for c in r.checks if "receptacle" in c.name], ["marginal"])
            self.assertTrue(r.answer["the device"].startswith("MARGINAL"))
            # not a receptacle circuit: 10 A on #14 passes
            r = ohmni_calc.run("wire-derating", dict(job, multi_outlet_receptacle_circuit="no", nec_edition=ed))
            self.assertTrue(all(c.passed for c in r.checks))
        # A load that sizes to 7.5 A on a receptacle circuit is put on 15 A, never 10 A.
        r = ohmni_calc.run("wire-derating", dict(job, device_amps=None, continuous_amps=6, noncontinuous_amps=0,
                                                 multi_outlet_receptacle_circuit="yes"))
        self.assertEqual(r.answer["the load"], "carries it on a 15 A device")
        # The largest device is never 10 A (or a 6 A fuse) on a receptacle circuit: 8.8 A usable allows none there.
        r = ohmni_calc.run("wire-derating", dict(job, device_amps=None, ambient_c=60, ccc=12,
                                                 multi_outlet_receptacle_circuit="yes"))
        self.assertEqual(r.answer["largest device"],
                         "none: a multi-outlet receptacle circuit is rated 15 A at least, more than this wire allows")

    def test_finding_2_nm_b_is_held_to_60_c(self):
        # 6/2 NM-B, 60 A non-continuous on a 60 A breaker, 75 C lugs. Derate from 90 C: 75 A. The cable rule holds
        # it to 60 C: #6 Cu 60C = 55 A. 60.0 > 55: FAIL. Before: 65 A, PASS.
        job = {"material": "cu", "size": "6", "ambient_c": 30, "ccc": 2, "load_amps": 60, "continuous": False,
               "device_amps": 60, "terminal": "75C", "rooftop_in_sun": "no", "wet_location": "no",
               "damp_location": "no"}
        for said in ("NM-B", "Romex", "NMB"):   # plain "NM" is worked both ways: AstraConfirmingRead
            r = ohmni_calc.run("wire-derating", dict(job, insulation=said))
            self.assertEqual(r.answer["terminal limit"], "55 A at 60C", said)
            self.assertEqual(r.answer["derated"], "75 x 1.000 x 1.00 = 75.0 A", said)
            self.assertTrue(r.answer["the load"].startswith("does not carry it"), said)
            self.assertIn("cable_ampacity_column", r.tables_used)
        # 50 A on it, not a receptacle circuit: 50 <= 55, and 55 rounds up to the 60 A breaker. Carries it.
        r = ohmni_calc.run("wire-derating", dict(job, insulation="NM-B", load_amps=50,
                                                 multi_outlet_receptacle_circuit="no"))
        self.assertEqual(r.answer["the load"], "carries it on a 60 A device")
        # Plain UF is 60 C start to finish: 55 x 1.000 x 1.00 = 55 A, the same FAIL on 60 A.
        r = ohmni_calc.run("wire-derating", dict(job, insulation="UF"))
        self.assertEqual(r.answer["derated"], "55 x 1.000 x 1.00 = 55.0 A")
        self.assertTrue(r.answer["the load"].startswith("does not carry it"))
        # NM-B in a wet location is refused with what to ask.
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("wire-derating", dict(job, insulation="NM-B", wet_location="yes"))
        self.assertIn("wet", str(cm.exception))

    def test_finding_3_next_size_up_with_receptacle_question_open_is_marginal(self):
        # 30 x 0.913 x 0.70 = 19.2 A derated. 1.25 x 16 = 20.0 A on a 20 A device, 60C #12 = 20 A.
        # 19.2 is not standard: next size up 20 A, which a multi-outlet receptacle circuit does not get (15 A).
        job = {"material": "cu", "size": "12", "insulation": "THHN", "ambient_c": 40, "ccc": 9, "load_amps": 16,
               "continuous": True, "device_amps": 20, "rooftop_in_sun": "no", "wet_location": "no", "nipple": "no"}
        r = ohmni_calc.run("wire-derating", job)
        self.assertEqual(self.state(r), ["pass", "pass", "pass", "marginal"])
        self.assertTrue(r.answer["the load"].startswith("MARGINAL. Is this a multi-outlet receptacle circuit"))
        self.assertIn("MARGINAL", r.figure_svg)
        self.assertNotIn("PASS", r.figure_svg)
        r = ohmni_calc.run("wire-derating", dict(job, multi_outlet_receptacle_circuit="yes"))
        self.assertIn("fail", self.state(r))
        r = ohmni_calc.run("wire-derating", dict(job, multi_outlet_receptacle_circuit="no"))
        self.assertEqual(r.answer["the load"], "carries it on a 20 A device")

    def test_finding_4_xhhw_is_90_c_dry_and_75_c_wet(self):
        job = {"material": "cu", "size": "6", "insulation": "XHHW", "ambient_c": 40, "ccc": 6, "load_amps": 50,
               "continuous": False, "device_amps": 50, "terminal": "75C", "rooftop_in_sun": "no", "wet_location": "no", "nipple": "no"}
        # Dry: 75 x sqrt((90 - 40) / 60) = 75 x 0.913 x 0.80 = 54.8 A >= 50. 75C cap 65 A. 54.8 rounds up to 60 A,
        # over the 50 A device. Carries it. Before: FAIL at 45.9 A.
        r = ohmni_calc.run("wire-derating", dict(job, wet_location="no"))
        self.assertEqual(r.answer["derated"], "75 x 0.913 x 0.80 = 54.8 A")
        self.assertEqual(r.answer["the load"], "carries it on a 50 A device")
        # Wet: 65 x sqrt((75 - 40) / 45) = 65 x 0.882 x 0.80 = 45.9 A < 50. FAIL.
        r = ohmni_calc.run("wire-derating", dict(job, wet_location="yes"))
        self.assertEqual(r.answer["derated"], "65 x 0.882 x 0.80 = 45.9 A")
        self.assertIn("fail", self.state(r))
        # Not said: wet_location is a must-have on every run (confirming read), so it asks.
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("wire-derating", {k: v for k, v in job.items() if k != "wet_location"})
        self.assertIn("wet_location", str(cm.exception))
        # THHW is 90 C dry only; damp is its 75 C wet column (Table 310.104(A)). Said dry: 54.8 A, carries it.
        r = ohmni_calc.run("wire-derating", dict(job, insulation="THHW", wet_location="no", damp_location="no"))
        self.assertEqual(r.answer["the load"], "carries it on a 50 A device")
        # Said damp: 65 x 0.882 x 0.80 = 45.9 A < 50. FAIL.
        r = ohmni_calc.run("wire-derating", dict(job, insulation="THHW", wet_location="no", damp_location="yes"))
        self.assertEqual(r.answer["derated"], "65 x 0.882 x 0.80 = 45.9 A")
        self.assertIn("fail", self.state(r))
        # Dry or damp not said: worked damp, 45.9 A fails; dry it passes. MARGINAL, leading with the question.
        r = ohmni_calc.run("wire-derating", dict(job, insulation="THHW", wet_location="no"))
        self.assertEqual(r.answer["derated"], "65 x 0.882 x 0.80 = 45.9 A")
        self.assertTrue(r.answer["the load"].startswith("MARGINAL. Is any foot of the run in a damp location"))
        self.assertNotIn("fail", self.state(r))
        # A THHW load that passes at 75 C passes clean without the question: 40 A on 40 A.
        r = ohmni_calc.run("wire-derating", dict(job, insulation="THHW", wet_location="no", load_amps=40,
                                                 device_amps=40))
        self.assertEqual(r.answer["the load"], "carries it on a 40 A device")
        # THWN is 75 C wet and dry, so the location changes nothing: 45.9 A FAIL.
        r = ohmni_calc.run("wire-derating", dict(job, insulation="THWN"))
        self.assertIn("fail", self.state(r))
        # THHN/THWN dry is the 90 C THHN rating: 54.8 A, carries it.
        r = ohmni_calc.run("wire-derating", dict(job, insulation="THHN/THWN", wet_location="no"))
        self.assertEqual(r.answer["derated"], "75 x 0.913 x 0.80 = 54.8 A")
        # THHN alone in a wet location is refused: read the whole jacket.
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("wire-derating", dict(job, insulation="THHN", wet_location="yes"))
        self.assertIn("THWN", str(cm.exception))

    def test_finding_5_a_nipple_24_in_or_shorter_takes_no_bundling(self):
        # 12 wires only in an 18 in nipple: no adjustment. 30 x 1.000 x 1.00 = 30 A derated. 1.25 x 16 = 20.0 A,
        # 20 A device, 60C #12 = 20 A. Carries it. Before: 0.50 factor, 15 A, FAIL.
        job = {"material": "cu", "size": "12", "insulation": "THHN", "ambient_c": 30, "ccc": 12, "load_amps": 16,
               "continuous": True, "device_amps": 20, "rooftop_in_sun": "no", "wet_location": "no"}
        for said in (dict(nipple="yes"), dict(raceway_length_in=18), dict(raceway_length_in=24),
                     dict(nipple=True, raceway_length_in=18)):
            r = ohmni_calc.run("wire-derating", dict(job, **said))
            self.assertEqual(r.answer["derated"], "30 x 1.000 x 1.00 = 30.0 A", said)
            self.assertEqual(r.answer["the load"], "carries it on a 20 A device", said)
        # 30 in: the adjustment applies. 30 x 1.000 x 0.50 = 15.0 A < 16. FAIL.
        r = ohmni_calc.run("wire-derating", dict(job, raceway_length_in=30))
        self.assertEqual(r.answer["derated"], "30 x 1.000 x 0.50 = 15.0 A")
        self.assertIn("fail", self.state(r))
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("wire-derating", job)
        self.assertIn("nipple", str(cm.exception))
        with self.assertRaises(ValueError):
            ohmni_calc.run("wire-derating", dict(job, nipple="yes", raceway_length_in=30))

    def test_finding_6_unknown_lugs_fail_only_if_75_c_fails_too(self):
        # #8 THHN, 45 A on a 50 A device. 60 C: 40 A, fails. 75 C: 50 A, 45 <= 50 and 50 <= 50, passes.
        # Lugs not read: MARGINAL. Before: FAIL with #6.
        job = {"material": "cu", "size": "8", "insulation": "THHN", "ambient_c": 30, "ccc": 3, "load_amps": 45,
               "continuous": False, "device_amps": 50, "rooftop_in_sun": "no", "wet_location": "no"}
        r = ohmni_calc.run("wire-derating", job)
        self.assertEqual(self.state(r), ["marginal", "pass", "pass", "marginal"])
        self.assertTrue(r.answer["the load"].startswith("MARGINAL. Read the temperature marked on the lugs at both "
                                                        "ends"))
        self.assertIn("MARGINAL", r.figure_svg)
        self.assertNotIn("FAIL", r.figure_svg)
        r = ohmni_calc.run("wire-derating", dict(job, terminal="75C"))
        self.assertEqual(r.answer["the load"], "carries it on a 50 A device")
        r = ohmni_calc.run("wire-derating", dict(job, terminals_marked_75c="no"))
        self.assertIn("fail", self.state(r))
        # 55 A on it fails at 75 C too (55 > 50): FAIL, lugs or no lugs.
        r = ohmni_calc.run("wire-derating", dict(job, load_amps=55, device_amps=60))
        self.assertIn("fail", self.state(r))
        self.assertNotIn("marginal", self.state(r))


class AstraConfirmingRead(unittest.TestCase):
    """Astra's second read (2026-11-20): three new findings, each on Astra's input."""

    def state(self, r):
        return [c.state for c in r.checks]

    def test_1_wet_location_is_asked_on_every_run(self):
        # #12 THHN, 30 C, 2 wires, 16 A continuous on 20 A. It used to PASS without knowing where it runs.
        job = {"material": "cu", "size": "12", "insulation": "THHN", "ambient_c": 30, "ccc": 2, "load_amps": 16,
               "continuous": True, "device_amps": 20, "rooftop_in_sun": False}
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("wire-derating", job)
        self.assertIn("wet_location", str(cm.exception))
        # Dry: 30 x 1.000 x 1.00 = 30 A, 1.25 x 16 = 20.0 A at the 60 C lug, 20 A. Carries it.
        r = ohmni_calc.run("wire-derating", dict(job, wet_location=False))
        self.assertEqual(r.answer["the load"], "carries it on a 20 A device")
        # Wet: plain THHN is dry and damp only, refused with what to read.
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("wire-derating", dict(job, wet_location=True))
        self.assertIn("THWN", str(cm.exception))
        # THHN/THWN-2 wet is read by its wet rating, 90 C: 30 A.
        r = ohmni_calc.run("wire-derating", dict(job, insulation="THHN/THWN-2", wet_location=True))
        self.assertEqual(r.answer["derated"], "30 x 1.000 x 1.00 = 30.0 A")

    def test_2_uf_b_starts_from_60_c_like_uf(self):
        # 2017 340.80 gives UF the ampacity of a 60 C conductor and, unlike 334.80 for NM, no 90 C start for
        # correction and adjustment. So #12 UF-B, 40 C, dry: 20 x sqrt((60 - 40) / 30) = 20 x 0.816 = 16.3 A.
        # Condition 1: 1.25 x 16 = 20.0 A against the 60 C limit, 20 A: passes. Condition 2: 16 <= 16.3 passes. 16.3 rounds down to 15 A on a receptacle circuit; 20 A over it: FAIL.
        # Before (90 C start): 27.4 A, PASS.
        job = {"material": "cu", "size": "12", "insulation": "UF-B", "ambient_c": 40, "ccc": 2, "load_amps": 16,
               "continuous": True, "device_amps": 20, "rooftop_in_sun": False, "wet_location": False,
               "multi_outlet_receptacle_circuit": True}
        r = ohmni_calc.run("wire-derating", job)
        self.assertEqual(r.answer["derated"], "20 x 0.816 x 1.00 = 16.3 A")
        self.assertEqual(r.answer["terminal limit"], "20 A at 60C")
        self.assertIn("fail", self.state(r))
        # Plain UF reads the same.
        r = ohmni_calc.run("wire-derating", dict(job, insulation="UF"))
        self.assertEqual(r.answer["derated"], "20 x 0.816 x 1.00 = 16.3 A")
        self.assertIn("fail", self.state(r))
        # At 30 C: 20 x 1.000 = 20 A, 16 A continuous on 20 A carries it, dry or wet.
        for wet in (False, True):
            r = ohmni_calc.run("wire-derating", dict(job, ambient_c=30, wet_location=wet))
            self.assertEqual(r.answer["derated"], "20 x 1.000 x 1.00 = 20.0 A")
            self.assertEqual(r.answer["the load"], "carries it on a 20 A device")

    def test_3_plain_nm_is_worked_both_ways(self):
        # #6 NM, 40 C, 2 wires, 50 A on 50 A, 75 C lugs. Old 60 C wire: 55 x sqrt(20/30) = 55 x 0.816 = 44.9 A < 50.
        # NM-B: 75 x 0.913 = 68.5 A, held to 55 A, 50 <= 55, 55 rounds down to 50 A. Differ: MARGINAL.
        # Before: PASS at 55 A.
        job = {"material": "cu", "size": "6", "insulation": "NM", "ambient_c": 40, "ccc": 2, "load_amps": 50,
               "continuous": False, "device_amps": 50, "terminal": "75C", "rooftop_in_sun": False,
               "wet_location": False, "damp_location": False}
        r = ohmni_calc.run("wire-derating", job)
        self.assertEqual(r.answer["derated"], "55 x 0.816 x 1.00 = 44.9 A")
        self.assertIn("marginal", self.state(r))
        self.assertTrue(r.answer["the load"].startswith("MARGINAL. Read the cable jacket"))
        self.assertIn("MARGINAL", r.figure_svg)
        r = ohmni_calc.run("wire-derating", dict(job, insulation="NM-B"))
        self.assertEqual(r.answer["the load"], "carries it on a 50 A device")
        # Same both ways: 40 A at 30 C. 60 C wire 55 A, NM-B held to 55 A. PASS, and it says so.
        r = ohmni_calc.run("wire-derating", dict(job, ambient_c=30, load_amps=40))
        self.assertEqual(r.answer["the load"], "carries it on a 50 A device")
        self.assertTrue(any("PASS both ways" in w for w in r.warnings))
        # 60 A on 60 A at 30 C fails both ways on condition 1 (55 A either way): FAIL, said so. Condition 2 alone
        # depends on the jacket (55 A old wire, 75 A NM-B derated): round five keeps that one MARGINAL, asking.
        r = ohmni_calc.run("wire-derating", dict(job, ambient_c=30, load_amps=60, device_amps=60))
        self.assertEqual([c.state for c in r.checks if c.name.startswith("Condition 1")], ["fail"])
        self.assertEqual([c.state for c in r.checks if c.name.startswith("Condition 2")], ["marginal"])
        self.assertTrue(r.answer["the load"].startswith("does not carry it"))
        self.assertTrue(any("FAIL both ways" in w for w in r.warnings))

    def test_uf_b_wet_is_60_c_and_the_maker_rating_is_not_asked(self):
        # #12 UF-B, 40 C, wet: 60 C, the same as dry, whatever the maker rates the wire inside (340.80).
        # 20 x 0.816 = 16.3 A; 16 A continuous on 20 A, receptacle circuit: 16.3 rounds down to 15 A. FAIL, not
        # MARGINAL: no answer about the wire inside changes it.
        job = {"material": "cu", "size": "12", "insulation": "UF-B", "ambient_c": 40, "ccc": 2, "load_amps": 16,
               "continuous": True, "device_amps": 20, "rooftop_in_sun": False, "wet_location": True,
               "multi_outlet_receptacle_circuit": True}
        r = ohmni_calc.run("wire-derating", job)
        self.assertEqual(r.answer["derated"], "20 x 0.816 x 1.00 = 16.3 A")
        self.assertIn("fail", self.state(r))
        self.assertNotIn("marginal", self.state(r))
        self.assertFalse(any("75" in st.substitution for st in r.steps if st.label == "Insulation column"))
        # The old input for the maker's wet rating is gone; the core refuses it by name.
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("wire-derating", dict(job, uf_wet_rating_c=75))
        self.assertIn("uf_wet_rating_c", str(cm.exception))

    def test_nm_damp_fails_and_not_said_is_asked(self):
        # 334.12(B)(4): NM is not permitted in a wet or damp location. #12 NM-B, 30 C, 2 wires, 16 A on 20 A.
        job = {"material": "cu", "size": "12", "insulation": "NM-B", "ambient_c": 30, "ccc": 2, "load_amps": 16,
               "continuous": False, "device_amps": 20, "rooftop_in_sun": "no", "wet_location": "no"}
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("wire-derating", job)
        self.assertIn("damp_location", str(cm.exception))
        # Dry: 30 x 1.000 = 30 A held to 20 A, 16 A on 20 A carries it.
        r = ohmni_calc.run("wire-derating", dict(job, damp_location="no"))
        self.assertEqual(r.answer["the load"], "carries it on a 20 A device")
        # Damp: the numbers pass and the wiring method fails. No wire size fixes it.
        r = ohmni_calc.run("wire-derating", dict(job, damp_location="yes"))
        self.assertTrue(r.answer["the load"].startswith("not allowed in a damp location: NM cable"))
        self.assertEqual([c.state for c in r.checks if c.name == "NM cable in a damp location"], ["fail"])
        self.assertNotIn("smallest wire for the load", r.answer)
        self.assertIn("FAIL", r.figure_svg)
        # With no load, the answer leads with the wiring method.
        r = ohmni_calc.run("wire-derating", {k: v for k, v in dict(job, damp_location="yes").items()
                                             if k not in ("load_amps", "continuous", "device_amps")})
        self.assertTrue(list(r.answer)[0] == "wiring method")
        # Other insulations are never asked: THHN dry needs no damp answer.
        r = ohmni_calc.run("wire-derating", dict(job, insulation="THHN"))
        self.assertEqual(r.answer["the load"], "carries it on a 20 A device")


class Chicago(unittest.TestCase):
    """City of Chicago, Title 14E: the 2017 NEC as amended. Each rule on a Chicago run and the same input off it."""

    def run_both(self, job):
        return (ohmni_calc.run("wire-derating", dict(job, jurisdiction="chicago")),
                ohmni_calc.run("wire-derating", job))

    def states(self, r):
        return [c.state for c in r.checks]

    def test_no_more_than_nine_in_a_raceway(self):
        # #10 THHN, 30 C, 12 current-carrying in one raceway. 40 x 1.000 x 0.50 = 20.0 A derated. 16 A
        # non-continuous on 20 A, 60 C lug 30 A. The numbers pass both places. Chicago allows no more than nine
        # in a raceway other than a nipple: FAIL there.
        job = {"material": "cu", "size": "10", "insulation": "THHN", "ambient_c": 30, "ccc": 12, "nipple": "no",
               "load_amps": 16, "continuous": False, "device_amps": 20, "rooftop_in_sun": "no",
               "wet_location": "no"}
        ch, nec = self.run_both(job)
        self.assertEqual(ch.answer["derated"], "40 x 1.000 x 0.50 = 20.0 A")
        self.assertFalse([c for c in ch.checks if c.name.startswith("No more than nine")][0].passed)
        self.assertTrue(ch.answer["the load"].startswith("not allowed in Chicago: 12 current-carrying wires"))
        self.assertIn("split them into more pipes", ch.answer["the load"])
        self.assertIn("chicago_bundling", ch.tables_used)
        self.assertIn("FAIL", ch.figure_svg)
        self.assertEqual(nec.answer["the load"], "carries it on a 20 A device")
        self.assertFalse(any("Chicago" in str(v) for v in nec.answer.values()))
        # In a nipple Chicago allows them: 40 x 1.000 x 1.00 = 40.0 A, carries it.
        ch = ohmni_calc.run("wire-derating", dict(job, nipple="yes", jurisdiction="chicago"))
        self.assertEqual(ch.answer["the load"], "carries it on a 20 A device")
        # Seven wires use the same 70 percent, and the step cites Chicago: 40 x 1.000 x 0.70 = 28.0 A.
        ch = ohmni_calc.run("wire-derating", dict(job, ccc=7, jurisdiction="chicago"))
        self.assertEqual(ch.answer["derated"], "40 x 1.000 x 0.70 = 28.0 A")
        self.assertTrue(any(st.label == "Bundling adjustment" and "14E-3-310" in st.formula for st in ch.steps))

    def test_nm_only_for_temporary_or_knob_and_tube(self):
        # #12 NM-B, 30 C, 2 wires: 30 x 1.000 x 1.00 = 30 A, held to 60 C 20 A. 16 A non-continuous on 20 A passes
        # the numbers. Chicago allows NM only for temporary wiring or a knob-and-tube extension.
        job = {"material": "cu", "size": "12", "insulation": "Romex", "ambient_c": 30, "ccc": 2, "load_amps": 16,
               "continuous": False, "device_amps": 20, "rooftop_in_sun": "no", "wet_location": "no",
               "damp_location": "no"}
        ch, nec = self.run_both(job)
        self.assertEqual(self.states(ch)[-1], "fail")
        self.assertTrue(ch.answer["the load"].startswith("not allowed in Chicago: NM cable in Chicago is not allowed"))
        self.assertNotIn("smallest wire for the load", ch.answer)
        self.assertEqual(nec.answer["the load"], "carries it on a 20 A device")
        for use in ("temporary", "knob and tube extension", "Knob-and-tube extension"):
            ch = ohmni_calc.run("wire-derating", dict(job, chicago_nm_use=use, jurisdiction="chicago"))
            self.assertEqual(ch.answer["the load"], "carries it on a 20 A device", use)
            self.assertEqual(self.states(ch)[-1], "pass")
        with self.assertRaises(ValueError):
            ohmni_calc.run("wire-derating", dict(job, chicago_nm_use="basement", jurisdiction="chicago"))
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("wire-derating", dict(job, insulation="NMS", jurisdiction="chicago"))
        self.assertIn("NMS", str(cm.exception))

    def test_uf_only_for_the_four_uses_chicago_permits(self):
        # #12 UF-B, 30 C, 2 wires. Dry: 30 x 1.000 = 30 A, held to 20 A; 16 A on 20 A passes the numbers.
        job = {"material": "cu", "size": "12", "insulation": "UF-B", "ambient_c": 30, "ccc": 2, "load_amps": 16,
               "continuous": False, "device_amps": 20, "rooftop_in_sun": "no", "wet_location": "no"}
        ch, nec = self.run_both(job)
        # Not said: MARGINAL, and the answer leads with the question.
        self.assertEqual(self.states(ch)[-1], "marginal")
        self.assertTrue(ch.answer["the load"].startswith("MARGINAL. Which of the four uses Chicago permits for UF"))
        self.assertEqual(nec.answer["the load"], "carries it on a 20 A device")
        self.assertFalse(any("Chicago" in str(v) or "Chicago" in k for k, v in nec.answer.items()))
        # Off Chicago the fact is not read, so the core refuses it as an input that does not belong, and the old
        # Chicago underground yes or no is gone on a Chicago run too.
        with self.assertRaises(ValueError):
            ohmni_calc.run("wire-derating", dict(job, chicago_uf_use="other"))
        with self.assertRaises(ValueError):
            ohmni_calc.run("wire-derating", dict(job, underground="yes", wet_location="yes", jurisdiction="chicago"))
        # "other": FAIL on the Chicago wiring method check, whatever the numbers say.
        ch = ohmni_calc.run("wire-derating", dict(job, chicago_uf_use="other", jurisdiction="chicago"))
        self.assertEqual(self.states(ch)[-1], "fail")
        self.assertEqual([c.state for c in ch.checks if c.name == "Wiring method in Chicago"], ["fail"])
        self.assertTrue(ch.answer["the load"].startswith("not allowed in Chicago: UF cable for a use Chicago does "
                                                         "not permit"))
        # The three dry uses pass on the same numbers, and the answer names the use.
        for use, said in (("single conductor", "single-conductor"), ("pv", "solar PV"),
                          ("Heating cable leads", "heating cable")):
            ch = ohmni_calc.run("wire-derating", dict(job, chicago_uf_use=use, jurisdiction="chicago"))
            self.assertEqual(ch.answer["the load"], "carries it on a 20 A device", use)
            self.assertEqual(self.states(ch)[-1], "pass", use)
            self.assertIn(said, ch.answer["wiring method in Chicago"], use)
        # Underground is wet. UF-B wet at the 60 C end: 20 x 1.000 = 20 A, 16 A on 20 A, passes either end.
        ch = ohmni_calc.run("wire-derating", dict(job, chicago_uf_use="underground", wet_location="yes",
                                                  jurisdiction="chicago"))
        self.assertEqual(ch.answer["the load"], "carries it on a 20 A device")
        self.assertIn("underground", ch.answer["wiring method in Chicago"])
        with self.assertRaises(ValueError):
            ohmni_calc.run("wire-derating", dict(job, chicago_uf_use="underground", jurisdiction="chicago"))
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("wire-derating", dict(job, chicago_uf_use="garage", jurisdiction="chicago"))
        self.assertIn("chicago_uf_use", str(cm.exception))

    def test_off_chicago_a_plain_run_says_no_chicago(self):
        r = ohmni_calc.run("wire-derating", dict(BASE, jurisdiction="chicago"))
        self.assertIn("code used", r.answer)
        r = ohmni_calc.run("wire-derating", BASE)
        self.assertFalse(any("Chicago" in str(v) or "Chicago" in k for k, v in r.answer.items()))


if __name__ == "__main__":
    unittest.main()
