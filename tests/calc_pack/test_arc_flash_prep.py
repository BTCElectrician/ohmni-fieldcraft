"""Cases for arc flash prep. It calculates no incident energy. Run: python3 -m unittest discover -s tests"""
import unittest

import ohmni_calc
from ohmni_calc.calc_arc_flash_prep import EXAMPLE, FIELDS


class ArcFlashPrep(unittest.TestCase):
    def test_example_sheet_counts_what_is_in_hand(self):
        r = ohmni_calc.run("arc-flash-prep", EXAMPLE)
        # Given: equipment, type, volts, phase, bolted fault, its source, upstream device, grounding, transformer
        # = 9 of 16 (phase is new on the sheet; it was 8 of 15).
        self.assertEqual(r.answer["in hand"], "9 of 16")
        self.assertIn("Trip settings", r.answer["still missing"])
        # 31,378 A = 31.4 kA, inside 0.5 to 106 kA at 480 V
        self.assertTrue(all(c.passed for c in r.checks))

    def test_says_no_energy_no_ppe_no_boundary_first(self):
        r = ohmni_calc.run("arc-flash-prep", EXAMPLE)
        first_line = r.worksheet().splitlines()[0]
        for words in ("NO INCIDENT ENERGY", "NO PPE LEVEL", "NO ARC FLASH BOUNDARY"):
            self.assertIn(words, first_line)
        self.assertTrue(list(r.answer)[0] == "what this is")
        self.assertIn("NO PPE LEVEL", r.answer["what this is"])
        self.assertIn("NO INCIDENT ENERGY", r.warnings[0])
        self.assertNotIn("cal/cm", r.worksheet())

    def test_out_of_range_data_fails_the_range_checks(self):
        # 150,000 A = 150 kA, above 106 kA. 200 V, below 208 V. 10 in, below 12 in. Three-phase passes.
        # (This case used 120 V. On three-phase that is a line-to-neutral voltage and is now refused, review F04.)
        r = ohmni_calc.run("arc-flash-prep", {"equipment": "P-1", "system_volts": 200, "phase": 3,
                                              "bolted_fault_amps": 150000, "working_distance_in": 10})
        # The sheet check comes last and is MARGINAL (stored as passed): most of the sheet is missing.
        self.assertEqual([c.passed for c in r.checks], [True, False, False, False, True])
        self.assertEqual(r.checks[-1].state, "marginal")
        self.assertTrue(r.answer["sheet"].startswith("FAIL"))

    def test_missing_equipment_asks(self):
        with self.assertRaises(ValueError):
            ohmni_calc.run("arc-flash-prep", {"system_volts": 480})
        with self.assertRaises(ValueError):
            ohmni_calc.run("arc-flash-prep", {"equipment": "P-1", "system_volts": "four eighty"})

    def test_picture_shows_the_banner_and_the_count(self):
        r = ohmni_calc.run("arc-flash-prep", EXAMPLE)
        self.assertTrue(r.figure_svg.startswith("<svg"))
        self.assertIn("NO INCIDENT ENERGY", r.figure_svg)
        self.assertIn("9 of 16 in hand", r.figure_svg)

    def test_cycles_convert_and_a_full_sheet(self):
        full = {k: "x" for k, _, _, _ in FIELDS if k != "clearing_time"}
        full.update({"system_volts": 480, "phase": "three", "bolted_fault_amps": 22000, "working_distance_in": 18,
                     "conductor_gap_mm": 32, "clearing_time_cycles": 3,
                     # "x" is not a setting or a date (confirming read), so these two carry real ones
                     "device_settings": "LTPU 400 A, INST 10x", "last_maintained": "2025-03-01"})
        r = ohmni_calc.run("arc-flash-prep", full)
        # 3 cycles / 60 = 0.050 s
        self.assertTrue(any(s.result == "0.050 s" for s in r.steps))
        self.assertEqual(r.answer["in hand"], "16 of 16")
        self.assertEqual(r.answer["still missing"], "nothing on the sheet")
    def test_clearing_time_given_two_ways_has_to_agree(self):
        # 30 cycles / 60 = 0.500 s against 0.05 s: they disagree, so it stops and asks which is right.
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("arc-flash-prep", {"equipment": "P-1", "clearing_time_s": 0.05,
                                              "clearing_time_cycles": 30})
        self.assertIn("which one is right", str(cm.exception))
        # 5 cycles / 60 = 0.0833 s. 0.08 s is off by 4 percent: asks. 0.083 s is rounding: runs and shows both.
        with self.assertRaises(ValueError):
            ohmni_calc.run("arc-flash-prep", {"equipment": "P-1", "clearing_time_s": 0.08, "clearing_time_cycles": 5})
        r = ohmni_calc.run("arc-flash-prep", {"equipment": "P-1", "clearing_time_s": 0.083, "clearing_time_cycles": 5})
        self.assertTrue(any(s.substitution == "0.083 s (5 cycles)" for s in r.steps))
        self.assertTrue(any(s.label == "Clearing time, given two ways" and s.result.startswith("they agree")
                            for s in r.steps))
        self.assertIn("5 cycles", r.figure_svg)


    def test_numbers_read_his_way_single_phase_and_slips(self):
        # "31,378" reads as 31,378 A = 31.4 kA, inside 0.5 to 106 kA.
        r = ohmni_calc.run("arc-flash-prep", {"equipment": "MDP", "system_volts": 480, "phase": 3,
                                              "bolted_fault_amps": "31,378"})
        self.assertTrue(all(c.passed for c in r.checks))
        self.assertTrue(any(s.substitution == "31,378 A" for s in r.steps))
        # A 120/240 single-phase panel is outside the three-phase model: that check fails and says so.
        r = ohmni_calc.run("arc-flash-prep", {"equipment": "LP-1", "system_volts": 240, "phase": 1,
                                              "bolted_fault_amps": 10000})
        ph = [c for c in r.checks if "phase" in c.name.lower()][0]
        self.assertFalse(ph.passed)
        self.assertIn("another method", ph.detail)
        # Phase not given: the voltage range is not called a pass. It is a warning to ask.
        r = ohmni_calc.run("arc-flash-prep", {"equipment": "LP-1", "system_volts": 240})
        # (The only check left is the sheet's own completeness, MARGINAL, since 14 of 16 are missing.)
        self.assertEqual([c.name for c in r.checks], ["Data sheet complete for the engineer"])
        self.assertTrue(any("Phase not given" in w for w in r.warnings))
        # Slips: 455 in working distance, 31.4 typed as kA, 1.25 in for mm. (A clearing time of 30 s used to be
        # refused as a slip; since the outside review it is recorded with a line for the engineer, see F5 below.)
        for k, v, word in (("working_distance_in", 455, "Inches"), ("bolted_fault_amps", 31.4, "kA"),
                           ("conductor_gap_mm", 1.25, "inches")):
            with self.assertRaises(ValueError) as cm:
                ohmni_calc.run("arc-flash-prep", {"equipment": "P-1", k: v})
            self.assertIn(word, str(cm.exception))
        with self.assertRaises(ValueError):
            ohmni_calc.run("arc-flash-prep", {"equipment": "P-1", "phase": "two"})


    def test_line_to_neutral_volts_on_three_phase_are_refused(self):
        # Review F04. 277 V on a three-phase system is the neutral voltage of 480Y/277. It used to fill the sheet
        # with 277 V and pass the model's voltage range. Now it stops and names 480 V. 120 names 208 V.
        for v, ll in ((277, "480 V"), (120, "208 V"), ("277", "480 V")):
            for ph in (3, "three-phase", "3ph"):
                with self.assertRaises(ValueError) as cm:
                    ohmni_calc.run("arc-flash-prep", {"equipment": "LP-1", "equipment_type": "panelboard",
                                                      "system_volts": v, "phase": ph, "bolted_fault_amps": 14000})
                self.assertIn(ll, str(cm.exception))
        # 480 V three-phase fills in, and 277 V single-phase is a real system and fills in too.
        r = ohmni_calc.run("arc-flash-prep", {"equipment": "LP-1", "system_volts": 480, "phase": "3ph"})
        self.assertTrue(any(s.label == "System volts" and s.substitution == "480 V" for s in r.steps))
        r = ohmni_calc.run("arc-flash-prep", {"equipment": "LP-1", "system_volts": 277, "phase": "single"})
        self.assertTrue(any(s.label == "Phase" and s.substitution == "single-phase" for s in r.steps))

    # ---- Outside review by GPT-6 Astra, 2026-11-20 ----

    def test_f1_unknown_is_missing_not_in_hand(self):
        # Astra's input. device_settings and last_maintained say "unknown". Before: 16 of 16, "nothing on the
        # sheet", green. Now: 14 of 16 in hand, both listed, the sheet is MARGINAL and leads with trip settings.
        inp = {"equipment": "MCC-1", "equipment_type": "MCC", "system_volts": 480, "phase": 3,
               "bolted_fault_amps": 22000, "fault_current_source": "utility letter", "upstream_device": "400 A breaker",
               "device_settings": "unknown", "clearing_time_s": 0.05, "working_distance_in": 18,
               "grounding": "solidly grounded", "source_transformer": "500 kVA 5.75%", "enclosure_in": "20 x 20 x 20",
               "electrode_config": "VCB", "conductor_gap_mm": 32, "last_maintained": "unknown"}
        r = ohmni_calc.run("arc-flash-prep", inp)
        self.assertEqual(r.answer["in hand"], "14 of 16")
        self.assertEqual(r.answer["still missing"], "Trip settings; Upstream device last tested")
        self.assertTrue(r.answer["sheet"].startswith("MARGINAL"))
        self.assertIn("Trip settings: read the trip unit", r.answer["sheet"])
        self.assertEqual(r.checks[-1].state, "marginal")
        self.assertIn("MARGINAL", r.figure_svg)
        self.assertNotIn("COMPLETE", r.figure_svg)
        # Other words that say nothing, in number fields too: missing, never refused, never in hand.
        for word in ("n/a", "TBD", "?", "not sure", "None", "  ", "don't know yet"):
            r = ohmni_calc.run("arc-flash-prep", dict(inp, device_settings=word, last_maintained="2025-03-01",
                                                      working_distance_in=word))
            self.assertEqual(r.answer["still missing"], "Trip settings; Working distance, inches")
        # Every field filled with real words and numbers: COMPLETE, and the tag is green.
        r = ohmni_calc.run("arc-flash-prep", dict(inp, device_settings="LSI, LT 400, ST 6x, I 10x",
                                                  last_maintained="2025-03-01"))
        self.assertEqual(r.answer["in hand"], "16 of 16")
        self.assertTrue(r.answer["sheet"].startswith("COMPLETE"))
        self.assertIn("COMPLETE", r.figure_svg)

    def test_f2_no_voltage_is_marginal_not_low_voltage(self):
        # Limits: 0.5 to 106 kA and 6.35 to 76.2 mm at 600 V and under; 0.2 to 65 kA and 19.05 to 254 mm over.
        # 80 kA and 10 mm fit only low voltage. Before: both PASS. Now: both MARGINAL, asking for the voltage.
        r = ohmni_calc.run("arc-flash-prep", {"equipment": "MV", "phase": 3, "bolted_fault_amps": 80000,
                                              "conductor_gap_mm": 10})
        st = {c.name: c.state for c in r.checks}
        self.assertEqual(st["80.0 kA bolted fault inside the model's range"], "marginal")
        self.assertEqual(st["10 mm gap inside the model's range"], "marginal")
        self.assertIn("line-to-line voltage", r.answer["sheet"])
        self.assertIn("needs the voltage", r.figure_svg)
        # 0.3 kA and 104 mm fit only over 600 V. Before: both FAIL. Now: both MARGINAL.
        r = ohmni_calc.run("arc-flash-prep", {"equipment": "MV-1", "phase": 3, "bolted_fault_amps": 300,
                                              "conductor_gap_mm": 104})
        self.assertEqual([c.state for c in r.checks][1:3], ["marginal", "marginal"])
        # 150 kA is over 106 and over 65, 300 mm over 76.2 and over 254: they fail at any voltage.
        # 22 kA and 32 mm fit both ranges: they pass at any voltage.
        r = ohmni_calc.run("arc-flash-prep", {"equipment": "X", "bolted_fault_amps": 150000, "conductor_gap_mm": 300})
        self.assertEqual([c.state for c in r.checks][:2], ["fail", "fail"])
        self.assertIn("FAIL", r.figure_svg)
        r = ohmni_calc.run("arc-flash-prep", {"equipment": "X", "bolted_fault_amps": 22000, "conductor_gap_mm": 32})
        self.assertEqual([c.state for c in r.checks][:2], ["pass", "pass"])
        # With 4160 V given, 80 kA is over 65 kA: a plain FAIL, as before.
        r = ohmni_calc.run("arc-flash-prep", {"equipment": "MV", "system_volts": 4160, "phase": 3,
                                              "bolted_fault_amps": 80000})
        self.assertEqual({c.name: c.state for c in r.checks}["80.0 kA bolted fault inside the model's range"], "fail")

    def test_f3_enclosure_is_the_inside_of_the_arcing_compartment(self):
        # Before: "90 x 36 x 24 outside cabinet" was in hand, and the hint said "measure outside". Now it is
        # flagged as the wrong dimension, counted missing, and no hint tells them to measure outside or live gear.
        r = ohmni_calc.run("arc-flash-prep", {"equipment": "MCC-1", "enclosure_in": "90 x 36 x 24 outside cabinet"})
        self.assertIn("Arcing compartment size", r.answer["still missing"])
        self.assertIn("outside", r.answer["still missing"])
        self.assertTrue(any(s.substitution.startswith("WRONG DIMENSION") for s in r.steps))
        self.assertIn("WRONG: outside size", r.figure_svg)
        hint = [f[3] for f in FIELDS if f[0] == "enclosure_in"][0]
        self.assertIn("de-energized", hint)
        self.assertIn("not the outside", hint)
        for word in ("Overall 90x36x24", "exterior 90 x 36 x 24"):
            r = ohmni_calc.run("arc-flash-prep", {"equipment": "MCC-1", "enclosure_in": word})
            self.assertIn("Arcing compartment size", r.answer["still missing"])
        r = ohmni_calc.run("arc-flash-prep", {"equipment": "MCC-1", "enclosure_in": "20 x 20 x 20 bucket, submittal"})
        self.assertNotIn("Arcing compartment", r.answer["still missing"])

    def test_f4_cycles_convert_at_the_system_frequency(self):
        # 5 cycles at 50 Hz = 5 / 50 = 0.100 s, which agrees with 0.1 s. Before: refused (5 / 60 = 0.083 s).
        r = ohmni_calc.run("arc-flash-prep", {"equipment": "50Hz MCC", "system_volts": 400, "phase": 3,
                                              "clearing_time_cycles": 5, "clearing_time_s": 0.1, "frequency_hz": 50})
        self.assertTrue(any(s.substitution == "0.100 s (5 cycles)" for s in r.steps))
        # Cycles alone at 50 Hz: 0.100 s, not 0.083 s.
        r = ohmni_calc.run("arc-flash-prep", {"equipment": "50Hz MCC", "clearing_time_cycles": 5,
                                              "frequency_hz": "50 Hz"})
        self.assertTrue(any(s.substitution == "0.100 s" for s in r.steps))
        # Not said: taken as 60, a step says so, and a mismatch that would agree at 50 says so.
        r = ohmni_calc.run("arc-flash-prep", {"equipment": "MCC", "clearing_time_cycles": 5})
        self.assertTrue(any(s.label == "System frequency" and "taken as 60" in s.result for s in r.steps))
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("arc-flash-prep", {"equipment": "50Hz MCC", "clearing_time_cycles": 5,
                                              "clearing_time_s": 0.1})
        self.assertIn("frequency_hz 50", str(cm.exception))
        for bad in (55, "400", "fast"):
            with self.assertRaises(ValueError):
                ohmni_calc.run("arc-flash-prep", {"equipment": "MCC", "frequency_hz": bad})

    def test_f5_any_documented_clearing_time_is_recorded(self):
        # 0.2 cycles / 60 = 0.00333 s, under a quarter cycle. Before: refused. Now: recorded with a line.
        r = ohmni_calc.run("arc-flash-prep", {"equipment": "Fuse", "clearing_time_cycles": 0.2})
        self.assertTrue(any(s.substitution == "0.003 s" for s in r.steps))
        self.assertTrue(any("under a quarter cycle" in w for w in r.warnings))
        # 12 s. Before: refused. Now: recorded, over 2 s gets the engineer's line and the cycles read-back (12 x 60).
        r = ohmni_calc.run("arc-flash-prep", {"equipment": "MCC", "system_volts": 480, "phase": 3,
                                              "clearing_time_s": 12})
        self.assertTrue(any(s.substitution == "12.000 s" for s in r.steps))
        w = [w for w in r.warnings if "over 2 seconds" in w][0]
        self.assertIn("engineer's call", w)
        self.assertIn("12.000 s x 60 Hz = 720 cycles", w)
        # Zero or below is still refused: there is no such clearing time.
        for v in (0, -0.05):
            with self.assertRaises(ValueError):
                ohmni_calc.run("arc-flash-prep", {"equipment": "MCC", "clearing_time_s": v})

    # ---- Astra's confirming read, 2026-11-20 ----

    def test_c1_free_text_counts_only_when_it_carries_the_thing(self):
        # Astra's input. Before: COMPLETE, all 16 in hand. Now: 14 of 16, MARGINAL, and each missing field shows
        # what was typed so they see why it did not count.
        inp = {"equipment": "MCC-1", "equipment_type": "MCC", "system_volts": 480, "phase": 3, "frequency_hz": 60,
               "bolted_fault_amps": 22000, "fault_current_source": "utility letter", "upstream_device": "400 A breaker",
               "device_settings": "pending coordination study", "clearing_time_s": 0.05, "working_distance_in": 18,
               "grounding": "solidly grounded", "source_transformer": "500 kVA 5.75%",
               "enclosure_in": "20 x 20 x 20 inside arcing compartment", "electrode_config": "VCB",
               "conductor_gap_mm": 32, "last_maintained": "not available from owner"}
        r = ohmni_calc.run("arc-flash-prep", inp)
        self.assertEqual(r.answer["in hand"], "14 of 16")
        self.assertTrue(r.answer["sheet"].startswith("MARGINAL"))
        self.assertIn("'pending coordination study'", r.answer["still missing"])
        self.assertIn("'not available from owner'", r.answer["still missing"])
        self.assertIn("pending coordination", r.figure_svg)
        # A setting has to carry the setting; a maintenance record a year, a date, never or new.
        for setting, counts in (("LSI, LT 400, ST 6x, I 10x", True), ("fixed, non-adjustable", True),
                                ("Class J fuse", True), ("LPJ-400SP fuses", True), ("per study", False),
                                ("thermal-magnetic", False), ("fuse", False), ("LTPU 400 A, ST to follow", False)):
            r = ohmni_calc.run("arc-flash-prep", dict(inp, device_settings=setting, last_maintained="2025-03-01"))
            self.assertEqual("Trip settings" in r.answer["still missing"], not counts, setting)
        for record, counts in (("2025-03-01", True), ("March 2024", True), ("never", True), ("new", False),
                               ("not since install 2019", True), ("owner says recent", False), ("last year", False)):
            # ("new" counted until the short check: it is not a completed date or year, so now it is missing.)
            r = ohmni_calc.run("arc-flash-prep", dict(inp, device_settings="fixed", last_maintained=record))
            self.assertEqual("last tested" in r.answer["still missing"], not counts, record)
        # The widened words on the other free-text fields.
        for k, v in (("upstream_device", "awaiting submittal"), ("source_transformer", "no record"),
                     ("fault_current_source", "requested from the utility"), ("grounding", "need to check")):
            r = ohmni_calc.run("arc-flash-prep", dict(inp, device_settings="fixed", last_maintained="never", **{k: v}))
            self.assertEqual(r.answer["in hand"], "15 of 16", v)

    def test_c2_a_sub_millisecond_time_is_never_printed_as_zero(self):
        # 0.0001 s used to print 0.000 s. Now 0.0001 s. 0.05 s still prints 0.050 s.
        r = ohmni_calc.run("arc-flash-prep", {"equipment": "Fuse", "clearing_time_s": 0.0001})
        self.assertTrue(any(s.substitution == "0.0001 s" for s in r.steps))
        self.assertNotIn("0.000 s", r.worksheet())
        r = ohmni_calc.run("arc-flash-prep", {"equipment": "Fuse", "clearing_time_s": 0.05})
        self.assertTrue(any(s.substitution == "0.050 s" for s in r.steps))

    # ---- Astra's short check, 2026-11-20 ----

    SHORT = {"equipment": "MCC-1", "equipment_type": "MCC", "system_volts": 480, "phase": 3, "frequency_hz": 60,
             "bolted_fault_amps": 22000, "fault_current_source": "utility letter", "upstream_device": "400 A breaker",
             "device_settings": "400 A frame; trip settings not recorded", "clearing_time_s": 0.05,
             "working_distance_in": 18, "grounding": "solidly grounded", "source_transformer": "500 kVA 5.75%",
             "enclosure_in": "20 x 20 x 20 inside arcing compartment", "electrode_config": "VCB",
             "conductor_gap_mm": 32, "last_maintained": "2025 test scheduled, not performed"}

    def _missing(self, **kw):
        return ohmni_calc.run("arc-flash-prep", dict(self.SHORT, **kw)).answer["still missing"]

    def test_s0_astras_exact_input(self):
        # Before: COMPLETE, all 16 in hand. Now: MARGINAL, 14 of 16, each shown with what was typed and why.
        r = ohmni_calc.run("arc-flash-prep", self.SHORT)
        self.assertEqual(r.answer["in hand"], "14 of 16")
        self.assertTrue(r.answer["sheet"].startswith("MARGINAL"))
        self.assertIn("'400 A frame; trip settings not recorded' says the setting", r.answer["still missing"])
        self.assertIn("'2025 test scheduled, not performed' says the test", r.answer["still missing"])

    def test_s_a_denial_on_any_text_field(self):
        ok = dict(device_settings="LTPU 400 A, INST 10x", last_maintained="2024-06-12")
        self.assertEqual(self._missing(**ok), "nothing on the sheet")
        # Negative: denial forms, on fields with no shape test of their own.
        for k, v in (("upstream_device", "breaker type not documented"), ("grounding", "isn't known"),
                     ("source_transformer", "nameplate not on file"), ("electrode_config", "no drawing found"),
                     ("fault_current_source", "utility letter, not yet verified"),
                     ("upstream_device", "replacement planned")):
            self.assertNotEqual(self._missing(**dict(ok, **{k: v})), "nothing on the sheet", v)
        # Positive: "never" alone is an answer for last tested; "non-adjustable" is not a denial.
        self.assertEqual(self._missing(device_settings="fixed, non-adjustable", last_maintained="never maintained"),
                         "nothing on the sheet")

    def test_s_b_a_setting_has_to_carry_a_setting(self):
        # Negative: a frame, a rating or a breaker size alone.
        for v in ("400 A frame", "400 A", "400AF/400AT breaker"):
            self.assertIn("Trip settings", self._missing(device_settings=v, last_maintained="2024"), v)
        # Positive: a setting word with a figure, a multiple, a fixed trip, a fuse class.
        for v in ("LTPU 0.9, STPU 4, INST 8", "LSI, ST 6x", "thermal-magnetic, no adjustment", "Class RK1 fuses"):
            self.assertNotIn("Trip settings", self._missing(device_settings=v, last_maintained="2024"), v)

    def test_s_c_last_tested_has_to_be_a_completed_date(self):
        # Negative: scheduled, due, a year that has not come, no date at all.
        for v in ("2025 test scheduled, not performed", "due 2026", "2099-01-01", "recently"):
            self.assertIn("last tested", self._missing(device_settings="fixed", last_maintained=v), v)
        # Positive: a completed date, a year, never.
        for v in ("tested 2024-06-12", "March 2024", "never"):
            self.assertNotIn("last tested", self._missing(device_settings="fixed", last_maintained=v), v)

    def test_s_short_time_warning_shows_the_value(self):
        # 0.00001 s: the sheet and the warning both show 0.00001 s, never 0.0000 s.
        r = ohmni_calc.run("arc-flash-prep", {"equipment": "Fuse", "clearing_time_s": 0.00001})
        w = [w for w in r.warnings if "quarter cycle" in w][0]
        self.assertIn("0.00001 s", w)
        self.assertNotIn("0.0000 s", r.worksheet())

    def test_s_d_a_date_after_today_is_not_a_completed_test(self):
        # Astra's YES read, rare edge. A date after today has not happened. Years far ahead so the test never
        # depends on the day it is run; a date far back still counts.
        for v in ("2099-12-01", "12/01/2099", "December 2099", "Dec 1, 2099", "2099"):
            m = self._missing(device_settings="fixed", last_maintained=v)
            self.assertIn(f"'{v}' is a date after today", m, v)
        for v in ("2001-12-01", "12/01/2001", "December 2001"):
            self.assertNotIn("last tested", self._missing(device_settings="fixed", last_maintained=v), v)


if __name__ == "__main__":
    unittest.main()
