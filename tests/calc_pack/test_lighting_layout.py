"""Hand-checked cases for lighting-layout. Run: uv run pytest tests/calc_pack"""
import unittest

import ohmni_calc

OFFICE = {"length_ft": 30, "width_ft": 20, "mounting_height_ft": 8.5, "target_fc": 40, "lumens": 4000,
          "cu": 0.65, "llf": 0.8, "spacing_criterion": 1.5, "fixture_length_ft": 4, "fixture_width_ft": 2}
# Astra's inputs (outside review, 2026-11-20), with the facts it parked in notes taken out.
ASTRA_F2 = {"length_ft": 26, "width_ft": 26, "mounting_height_ft": 10, "target_fc": 30, "lumens": 15000, "cu": 0.6,
            "llf": 0.8, "fixture_length_ft": 4, "fixture_width_ft": 2}


def run(**kw):
    return ohmni_calc.run("lighting-layout", kw)


class LightingLayout(unittest.TestCase):
    def test_orientation_requires_one_complete_direction(self):
        base = dict(OFFICE, fixture_length_ft=6, spacing_criterion=0.75)
        across = run(**base, fixture_orientation="across")
        self.assertEqual(across.answer["fixtures"], "12 (3 rows of 4)")
        self.assertIn("FAILED", across.answer)
        self.assertEqual(run(**base, fixture_orientation="Along the ROOM width").answer, across.answer)
        along = run(**base, fixture_orientation="along")
        self.assertEqual(along.answer["fixtures"], "20 (4 rows of 5)")
        self.assertEqual(run(**base, fixture_orientation="along the room length").answer, along.answer)
        for value in ("along or across", "across or along", "alongside", "width and length", False):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "fixture_orientation"):
                run(**base, fixture_orientation=value)

    def test_office_30_by_20(self):
        r = run(**OFFICE)
        # by hand: area 30 x 20 = 600 sq ft. One fixture lands 4000 x 0.65 x 0.8 = 2080 lm.
        # fixtures = 600 x 40 / 2080 = 11.54 -> 12. Most even grid of 12: 3 rows of 4.
        # along the length 30 / 4 = 7.5 ft = 7'-6", 3'-9" to the walls.
        # across 20 / 3 = 6.667 ft = 6'-8", 3'-4" to the walls.
        # delivered = 12 x 2080 / 600 = 41.6 fc. Widest spacing 7.5 against 1.5 x 8.5 = 12.75. Passes.
        # room cavity ratio = 5 x 8.5 x 50 / 600 = 3.54.
        self.assertEqual(r.answer["fixtures"], "12 (3 rows of 4)")
        self.assertEqual(r.answer["delivers"], "41.6 fc average (target 40)")
        self.assertEqual(r.answer["spacing along the length"], "7'-6\", 3'-9\" to the walls")
        self.assertEqual(r.answer["spacing across the width"], "6'-8\", 3'-4\" to the walls")
        self.assertEqual(r.answer["room cavity ratio"], "3.54")
        self.assertTrue(all(c.state == "pass" for c in r.checks))
        self.assertNotIn("MARGINAL", r.answer)

    def test_too_few_bright_fixtures_go_to_the_grid_spacing_needs(self):
        r = run(length_ft=40, width_ft=12, mounting_height_ft=7, target_fc=30, lumens=12000, cu=0.7, llf=0.8,
                spacing_criterion=1.5, fixture_length_ft=4, fixture_width_ft=1)
        # Reworked by hand for the new rule (smallest full grid at or over the count that meets spacing).
        # It used to hang 3 in one row at 13'-4" and fail spacing. Now:
        # the light needs 480 x 30 / (12000 x 0.7 x 0.8) = 14400 / 6720 = 2.14 -> 3.
        # spacing limit 1.5 x 7 = 10.5 ft. Rows across 12 ft: 12 / 10.5 = 1.14 -> at least 2.
        # Fixtures along 40 ft: 40 / 10.5 = 3.81 -> at least 4. Smallest full grid: 2 rows of 4 = 8.
        # spacing 40 / 4 = 10 ft and 12 / 2 = 6 ft, both under 10.5. Passes.
        # it delivers 8 x 6720 / 480 = 112.0 fc against 30: spacing sets the count, and it says so.
        spacing = [c for c in r.checks if c.name.startswith("Spacing")][0]
        self.assertTrue(spacing.passed)
        self.assertEqual(r.answer["fixtures"], "8 (2 rows of 4)")
        self.assertEqual(r.answer["delivers"], "112.0 fc average (target 30)")
        self.assertTrue(any("2 rows of 4" in w for w in r.warnings))
        self.assertTrue(any("lower-lumen" in w for w in r.warnings))

    def test_smallest_even_grid_not_extra_fixtures(self):
        r = run(length_ft=40, width_ft=30, mounting_height_ft=9, target_fc=50, lumens=5000, cu=0.6, llf=0.8,
                spacing_criterion=1.5)
        # by hand: 1200 x 50 / (5000 x 0.6 x 0.8) = 60000 / 2400 = 25.0 -> 25.
        # limit 1.5 x 9 = 13.5 ft. 5 rows of 5: 40 / 5 = 8 ft, 30 / 5 = 6 ft. Even, inside the limit.
        # 25 x 2400 / 1200 = 50.0 fc. It used to hang 28 (4 rows of 7).
        self.assertEqual(r.answer["fixtures"], "25 (5 rows of 5)")
        self.assertEqual(r.answer["delivers"], "50.0 fc average (target 50)")
        self.assertFalse(any("grid holds" in w for w in r.warnings))

    def test_no_cu_gives_the_room_cavity_ratio_and_no_count(self):
        inputs = dict(OFFICE)
        del inputs["cu"]
        r = run(**inputs)
        # by hand: room cavity ratio = 5 x 8.5 x (30 + 20) / 600 = 2125 / 600 = 3.54.
        self.assertEqual(r.answer["room cavity ratio"], "3.54")
        self.assertIn("3.54", r.answer["do next"])
        self.assertIn("photometric sheet", r.answer["do next"])
        self.assertTrue(r.answer["fixtures"].startswith("not figured"))
        self.assertEqual(r.checks, [])
        self.assertNotIn("PASS", r.figure_svg)
        self.assertIn("3.54", r.figure_svg)
        # Only the room is needed to look the CU up.
        r = run(length_ft=30, width_ft=20, mounting_height_ft=8.5)
        self.assertEqual(r.answer["room cavity ratio"], "3.54")

    def test_short_without_cu_is_worked_not_a_third_by_rote(self):
        r = run(**dict(OFFICE, cu=0.8))
        # by hand with CU 0.8: quick formula 600 x 40 / (4000 x 0.8) = 7.5 -> 8 fixtures.
        # they really deliver 8 x (4000 x 0.8 x 0.8) / 600 = 8 x 2560 / 600 = 34.13 fc, 14.7 -> 15 percent short.
        self.assertTrue(any("15 percent short" in w for w in r.warnings))
        self.assertFalse(any("third" in w for w in r.warnings))

    def test_feet_slips_and_spoken_lengths(self):
        # 102 for an 8-1/2 ft mounting height is inches: refused, and the message says so.
        with self.assertRaises(ValueError) as cm:
            run(**dict(OFFICE, mounting_height_ft=102))
        self.assertIn("inches", str(cm.exception))
        # "8 ft 6" reads as 8.5, same 12 fixtures as the office case.
        r = run(**dict(OFFICE, mounting_height_ft="8 ft 6"))
        self.assertEqual(r.answer["fixtures"], "12 (3 rows of 4)")
        with self.assertRaises(ValueError):
            run(**dict(OFFICE, fixture_orientation="sideways"))
        with self.assertRaises(ValueError):
            run(**dict(OFFICE, fixture_length_ft=48))     # 48 is inches

    def test_picture_shows_the_foot_candles(self):
        r = run(**OFFICE)
        self.assertTrue(r.figure_svg.startswith("<svg"))
        self.assertIn("41.6 fc", r.figure_svg)
        self.assertEqual(r.figure_svg.count('stroke="#1570EF" stroke-width="1.5"'), 12)   # every fixture drawn

    def test_leaving_cu_out_under_lights(self):
        r = run(**OFFICE)
        # the quick formula: 600 x 40 / (4000 x 0.8) = 7.5 -> 8 fixtures.
        # those 8 really deliver 8 x 2080 / 600 = 27.7 fc, 31 percent short of 40.
        self.assertEqual(r.answer["without CU you would get"], "8 fixtures, 27.7 fc")
        self.assertTrue(any("31 percent short" in w for w in r.warnings))

    def test_cu_given_as_a_percent_is_refused(self):
        inputs = dict(OFFICE, cu=65)
        with self.assertRaises(ValueError):
            run(**inputs)

    def test_cu_outside_a_tenth_to_one_is_refused_and_never_hangs(self):
        # Review F19. CU 0.00001 used to ask for 600 x 40 / (4000 x 0.00001 x 0.8) = 750,000 fixtures and hang.
        # Astra 2026-11-20: the top of the range is 1.2 now (CU over 1.0 is real at a low room cavity ratio).
        for bad in (1e-05, 0.05, 1.25, 65):
            with self.assertRaises(ValueError) as cm:
                run(**dict(OFFICE, cu=bad))
            self.assertIn("0.1 to 1.2", str(cm.exception))
        # The ends of the range run. CU 1.0: 600 x 40 / (4000 x 1.0 x 0.8) = 7.5 -> 8.
        self.assertTrue(run(**dict(OFFICE, cu=1.0)).answer["fixtures"].startswith("8 "))
        # CU 1.2: 24000 / (4000 x 1.2 x 0.8) = 24000 / 3840 = 6.25 -> 7. Spacing 1.5 x 8.5 = 12.75 ft needs
        # 30 / 12.75 = 2.35 -> 3 along and 20 / 12.75 = 1.57 -> 2 rows. 7 in even rows: 2 rows of 4 = 8.
        self.assertEqual(run(**dict(OFFICE, cu=1.2)).answer["fixtures"], "8 (2 rows of 4)")
        # CU 0.1: 24000 / 320 = 75 fixtures, a real count.
        self.assertTrue(run(**dict(OFFICE, cu=0.1)).answer["fixtures"].startswith("75 "))
        # "65%" off a sheet that prints whole numbers reads as 0.65: same 12 fixtures as the office case.
        r = run(**dict(OFFICE, cu="65%"))
        self.assertEqual(r.answer["fixtures"], "12 (3 rows of 4)")
        self.assertTrue(any(st.label == "CU given as a percent" for st in r.steps))

    def test_more_than_2000_fixtures_is_a_slip(self):
        # 1000 x 1000 ft at 50 fc, 4000 lm, CU 0.6, LLF 0.8: 1,000,000 x 50 / 1920 = 26,042 fixtures. Refused.
        with self.assertRaises(ValueError) as cm:
            run(length_ft=1000, width_ft=1000, mounting_height_ft=20, target_fc=50, lumens=4000, cu=0.6, llf=0.8)
        self.assertIn("2,000", str(cm.exception))
        self.assertIn("sections", str(cm.exception))

    def test_mounting_height_in_inches_reads_on_a_feet_input(self):
        # Review F13. "102 in" is 102 / 12 = 8.5 ft, the office case again: 12 fixtures, 3 rows of 4.
        r = run(**dict(OFFICE, mounting_height_ft="102 in"))
        self.assertEqual(r.answer["fixtures"], "12 (3 rows of 4)")
        self.assertEqual(r.answer["room cavity ratio"], "3.54")
        # A bare 102 on a feet input is refused, and the message names the way through without arithmetic.
        with self.assertRaises(ValueError) as cm:
            run(**dict(OFFICE, mounting_height_ft=102))
        self.assertIn("'102 in'", str(cm.exception))
        self.assertNotIn("divide", str(cm.exception))

    def test_grid_choice_fits_the_fixture(self):
        # Review F20. 8 ft by 1 ft strips, long side along the 30 ft length. 12 fixtures needed (office numbers).
        # 3 rows of 4: 30 / 4 = 7.5 ft centers along the length, under the 8 ft strip. They would touch.
        # 4 rows of 3: 30 / 3 = 10 ft along, 20 / 4 = 5 ft across. 10 >= 8 and 5 >= 1: they fit.
        # Both are 12, both inside 1.5 x 8.5 = 12.75 ft. So 4 rows of 3. 12 x 2080 / 600 = 41.6 fc.
        r = run(**dict(OFFICE, fixture_length_ft=8, fixture_width_ft=1, fixture_orientation="along"))
        self.assertEqual(r.answer["fixtures"], "12 (4 rows of 3)")
        self.assertEqual(r.answer["spacing along the length"], "10'-0\", 5'-0\" to the walls")
        self.assertEqual(r.answer["spacing across the width"], "5'-0\", 2'-6\" to the walls")
        self.assertEqual(r.answer["delivers"], "41.6 fc average (target 40)")
        self.assertTrue(all(c.state == "pass" for c in r.checks))
        # 2 by 4s fit either way, so the most even grid still wins: 3 rows of 4.
        self.assertEqual(run(**OFFICE).answer["fixtures"], "12 (3 rows of 4)")

    def test_corridor_target_from_the_table(self):
        r = run(length_ft=80, width_ft=8, mounting_height_ft=6.5, space_type="corridor", lumens=3000, cu=0.55,
                llf=0.8, spacing_criterion=1.5)
        # table says 10 fc for a corridor (IES range 5 to 10). LLF 0.8:
        # 640 x 10 / (3000 x 0.55 x 0.8) = 6400 / 1320 = 4.85 -> 5 for light.
        # Spacing governs: at most 1.5 x 6.5 = 9.75 ft apart, so 80 / 9.75 = 8.2 -> 9 in one row.
        self.assertEqual(r.answer["fixtures"], "9 (1 row of 9)")
        self.assertIn("lighting_target_fc", r.tables_used)
        # Astra finding 5: the table is the pack's guidance, never NEC. 110.26(D) is named with no number.
        w = [x for x in r.warnings if x.startswith("Target 10 fc")][0]
        self.assertIn("pack's guidance figure", w)
        self.assertIn("not code", w)
        self.assertIn("110.26(D)", w)
        self.assertIn("no number", w)
        self.assertIn("guidance table", r.answer["delivers"])

    def test_a_fixture_with_no_size_is_refused_with_the_round_fixture_hint(self):
        # A round downlight has a diameter. A length of 0 is not its size, and 0 must never fall back to a 2 by 4.
        ex = dict(ohmni_calc.REGISTRY["lighting-layout"]["example"])
        for bad in (dict(ex, fixture_length_ft=0), dict(ex, fixture_width_ft=0)):
            with self.assertRaises(ValueError) as cm:
                ohmni_calc.run("lighting-layout", bad)
            self.assertIn("diameter", str(cm.exception))
        # 6 inch round: 0.5 by 0.5 runs, and the count does not change with fixture size (12 on the example).
        r = ohmni_calc.run("lighting-layout", dict(ex, fixture_length_ft=0.5, fixture_width_ft=0.5))
        self.assertTrue(r.answer["fixtures"].startswith("12"))

    # ---- Outside review by GPT-6 Astra, 2026-11-20

    def test_astra_1_light_loss_factor_is_a_must_have(self):
        # Confirming read, 2026-11-20. Astra's input: 30 x 20, 15 fc, no llf. It passed clean on a 0.60 "low end",
        # and an ordinary 0.70 lumen maintenance x 0.80 dirt = 0.56 gives less. No figure is a bound, so llf is
        # asked for, like the CU.
        astra = {k: v for k, v in dict(OFFICE, target_fc=15, spacing_criterion=1.2).items() if k != "llf"}
        with self.assertRaises(ValueError) as cm:
            run(**astra)
        msg = str(cm.exception)
        self.assertTrue(msg.startswith("Missing input: llf."))
        self.assertIn("lumen maintenance", msg)
        self.assertIn("dirt and cleaning allowance", msg)
        self.assertIn("guidance only", msg)
        # With 0.56: 600 x 15 / (4000 x 0.65 x 0.56) = 9000 / 1456 = 6.18 -> 7. Limit 1.2 x 8.5 = 10.2 ft needs
        # 30 / 10.2 = 2.94 -> 3 along and 20 / 10.2 = 1.96 -> 2 rows. 7 in even rows: 2 rows of 4 = 8.
        # 8 x 1456 / 600 = 19.4 fc. Clean.
        r = run(**dict(astra, llf=0.56))
        self.assertEqual(r.answer["fixtures"], "8 (2 rows of 4)")
        self.assertEqual(r.answer["delivers"], "19.4 fc average (target 15)")
        self.assertTrue(all(c.state == "pass" for c in r.checks))
        # No CU yet: the room cavity ratio still comes back without llf.
        self.assertEqual(run(length_ft=30, width_ft=20, mounting_height_ft=8.5).answer["room cavity ratio"], "3.54")
        # A typed 0.95 runs with a warning; over 1.0 is refused.
        r = run(**dict(OFFICE, llf=0.95))
        self.assertTrue(any("high for a maintained figure" in w for w in r.warnings))
        with self.assertRaises(ValueError) as cm:
            run(**dict(OFFICE, llf=1.05))
        self.assertIn("at or under 1.0", str(cm.exception))

    def test_astra_confirming_target_given_with_a_room_type(self):
        # Astra's input: 35 fc given, plus "electrical room" (table 50). It was refused as an unused input.
        # The 35 they gave is used: 600 x 35 / 2080 = 10.10 -> 11; 1.5 x 8.5 = 12.75 ft needs 3 along, 2 rows;
        # 11 in even rows: 3 rows of 4 = 12 (most even). 12 x 2080 / 600 = 41.6 fc.
        r = run(**dict(OFFICE, target_fc=35, space_type="electrical room"))
        self.assertEqual(r.answer["fixtures"], "12 (3 rows of 4)")
        self.assertEqual(r.answer["delivers"], "41.6 fc average (target 35)")
        self.assertTrue(any(st.label == "Target" and "was not" in st.result for st in r.steps))
        self.assertNotIn("lighting_target_fc", r.tables_used)

    def test_astra_2_spacing_criterion_is_never_invented_and_takes_two_directions(self):
        # Astra's input: 26 x 26, 10 ft up, 15000 lm, CU 0.6, LLF 0.8, 30 fc.
        # 676 x 30 / (15000 x 0.6 x 0.8) = 20280 / 7200 = 2.82 -> 3. It passed 4 at 13 ft on an assumed 1.5.
        # No criterion: laid out at 1.5 x 10 = 15 ft as a guide only, 2 rows of 2 at 13 ft. MARGINAL, and it
        # names the figure that clears: 13 / 10 = 1.30 each way.
        r = run(**ASTRA_F2)
        sp = [c for c in r.checks if c.name.startswith("Spacing")][0]
        self.assertEqual(sp.state, "marginal")
        self.assertTrue(r.answer["MARGINAL"].startswith("Spacing: no spacing criterion given. Read it off"))
        self.assertIn("1.30 along the fixture", r.answer["MARGINAL"])
        # The sheet's two figures, 1.3 along the fixture and 1.1 across, fixtures along the room:
        # along the length 1.3 x 10 = 13 ft, needs 26 / 13 = 2 per row; across 1.1 x 10 = 11 ft, needs
        # 26 / 11 = 2.36 -> 3 rows. 3 rows of 2 = 6 at 13 ft by 8'-8". 6 x 7200 / 676 = 63.9 fc. Clean.
        r = run(**dict(ASTRA_F2, spacing_criterion_along=1.3, spacing_criterion_across=1.1))
        self.assertEqual(r.answer["fixtures"], "6 (3 rows of 2)")
        self.assertEqual(r.answer["spacing across the width"], "8'-8\", 4'-4\" to the walls")
        self.assertTrue(all(c.state == "pass" for c in r.checks))
        # Turned across, the 1.1 goes along the room's length instead: 2 rows of 3.
        r = run(**dict(ASTRA_F2, spacing_criterion_along=1.3, spacing_criterion_across=1.1,
                       fixture_orientation="across"))
        self.assertEqual(r.answer["fixtures"], "6 (2 rows of 3)")
        # Only one direction known: the other is MARGINAL by name.
        r = run(**dict(ASTRA_F2, spacing_criterion_along=1.3))
        self.assertIn("no spacing criterion across the fixture", r.answer["MARGINAL"])
        # One figure and the pair together is refused.
        with self.assertRaises(ValueError):
            run(**dict(ASTRA_F2, spacing_criterion=1.3, spacing_criterion_along=1.3))

    def test_astra_3_the_grid_that_fits_beats_the_smaller_one_that_overlaps(self):
        # Astra's input: 8 ft by 1 ft strips along a 30 x 20 room, 42 fc, SC 1.5, LLF 0.8.
        # 600 x 42 / 2080 = 12.12 -> 13. It chose 2 rows of 7 = 14 at 30 / 7 = 4.29 ft centers and failed fit.
        # Limit 1.5 x 8.5 = 12.75 ft. Fits need 30 / cols >= 8, so cols <= 3. 13 in 3 per row: 5 rows of 3 = 15,
        # 10 ft by 4 ft centers. 7 rows of 2 fits but 15 ft along is over 12.75. 15 x 2080 / 600 = 52.0 fc.
        r = run(length_ft=30, width_ft=20, mounting_height_ft=8.5, target_fc=42, lumens=4000, cu=0.65, llf=0.8,
                spacing_criterion=1.5, fixture_length_ft=8, fixture_width_ft=1)
        self.assertEqual(r.answer["fixtures"], "15 (5 rows of 3)")
        self.assertEqual(r.answer["delivers"], "52.0 fc average (target 42)")
        self.assertTrue(all(c.state == "pass" for c in r.checks))
        # Nothing fits: 16 ft strips in a 26 ft room fit only one per row, at 26 ft centers, over the 10 ft
        # limit (SC 1.0 x 10). The grid that fits is shown and its spacing fails.
        r = run(**dict(ASTRA_F2, spacing_criterion=1.0, fixture_length_ft=16, fixture_width_ft=1))
        self.assertIn("FAILED", r.answer)
        self.assertIn("FAIL", r.figure_svg)

    def test_astra_4_a_cu_over_one_runs_with_a_check_line(self):
        # Astra's input: 50 x 50 at 5 ft, CU 1.08, LLF 0.8, SC 1.3. It was refused.
        # RCR = 5 x 5 x 100 / 2500 = 1.00. 2500 x 40 / (4000 x 1.08 x 0.8) = 100000 / 3456 = 28.94 -> 29.
        # Spacing 1.3 x 5 = 6.5 ft: 50 / 6.5 = 7.69 -> 8 each way, 8 rows of 8 = 64. 64 x 3456 / 2500 = 88.5 fc.
        r = run(length_ft=50, width_ft=50, mounting_height_ft=5, target_fc=40, lumens=4000, cu=1.08, llf=0.8,
                spacing_criterion=1.3, fixture_length_ft=4, fixture_width_ft=2)
        self.assertEqual(r.answer["fixtures"], "64 (8 rows of 8)")
        self.assertEqual(r.answer["delivers"], "88.5 fc average (target 40)")
        self.assertTrue(any("over 1.0" in w and "room cavity ratio" in w for w in r.warnings))
        self.assertEqual(run(**dict(OFFICE, cu="108%")).answer["fixtures"].split()[0], "8")

    def test_a_spacing_a_hair_under_a_foot_prints_as_the_next_foot(self):
        # A 59.99 ft room (59'-11-7/8") with 5 along the length: 59.99 / 5 = 11.998 ft = 143.976 in, which is
        # 144 in to the sixteenth: 12'-0", and 5.999 ft = 71.988 in = 6'-0" to the walls. It printed 11'-12" and
        # 5'-12", a tape reading that does not exist.
        r = run(**dict(OFFICE, length_ft=59.99, width_ft=24, target_fc=25, lumens=5000, cu=0.6))
        self.assertEqual(r.answer["fixtures"], "15 (3 rows of 5)")
        self.assertEqual(r.answer["spacing along the length"], "12'-0\", 6'-0\" to the walls")
        self.assertNotIn("-12\"", r.figure_svg)
        from ohmni_calc.core import feet_inches
        self.assertEqual(feet_inches(47.99), "4'-0\"")
        self.assertEqual(feet_inches(11.99), "1'-0\"")
        self.assertEqual(feet_inches(47.9), "3'-11-7/8\"")
        self.assertEqual(feet_inches(150.5), "12'-6-1/2\"")


if __name__ == "__main__":
    unittest.main()
