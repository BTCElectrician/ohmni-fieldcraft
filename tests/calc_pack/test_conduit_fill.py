"""Hand-checked cases for conduit fill. Run: uv run pytest tests/calc_pack/test_conduit_fill.py"""
import math
import unittest

import ohmni_calc


class ConduitFill(unittest.TestCase):
    def test_a_fill_that_fails_even_fully_compact_is_a_fail(self):
        # Four 1/0 THHN and a #6 THHN in 1-1/4 EMT, compact not said. Table 5 areas: 1/0 0.1855, #6 0.0507;
        # 4 x 0.1855 + 0.0507 = 0.7927 sq in over 1.496 = 53.0%. At the thin end of compact, 11 percent under the
        # diameter: x 0.89^2 = 0.7921 on each area, 0.6279 / 1.496 = 42.0%, still over 40%. FAIL, not MARGINAL.
        r = ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "trade_size": "1-1/4", "conductors": [
            {"size": "1/0", "count": 4, "insulation": "THHN"}, {"size": "6", "count": 1, "insulation": "THHN"}]})
        self.assertEqual(r.answer["fill"], "53.0%")
        self.assertEqual(r.answer["fill at the thin end"], "42.0%")
        self.assertEqual(r.checks[0].state, "fail")
        self.assertEqual(r.answer["smallest pipe that works"], "1-1/2 inch EMT")

    def test_four_500s_and_a_ground_in_3_inch_emt(self):
        r = ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "trade_size": "3",
                                            "conductors": [{"size": "500", "count": 4, "insulation": "THHN"}, {"size": "3", "count": 1, "insulation": "THHN"}]})
        wire = 4 * math.pi / 4 * 0.949 ** 2 + math.pi / 4 * 0.352 ** 2      # by hand: 2.9266
        pipe = math.pi / 4 * 3.356 ** 2                                      # by hand: 8.8457
        self.assertAlmostEqual(float(r.answer["fill"].rstrip("%")), wire / pipe * 100, places=1)  # 33.1
        self.assertEqual(r.answer["fits"], "yes")
        self.assertTrue(r.figure_svg.startswith("<svg"))

    def test_same_wires_do_not_fit_2_inch(self):
        r = ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "trade_size": "2",
                                            "conductors": [{"size": "500", "count": 4, "insulation": "THHN"}, {"size": "3", "count": 1, "insulation": "THHN"}]})
        self.assertEqual(r.answer["fits"], "no")
        self.assertFalse(r.checks[0].passed)

    def test_picks_smallest(self):
        r = ohmni_calc.run("conduit-fill", {"conduit_type": "EMT",
                                            "conductors": [{"size": "12", "count": 9, "insulation": "THHN"}]})
        # 9 x #12 = 9 x 0.01327 = 0.1195 sq in. 1/2 EMT 40% = 0.1215 -> fits 1/2.
        self.assertEqual(r.answer["smallest pipe that works"], "1/2 inch EMT")

    def test_missing_input_asks_instead_of_guessing(self):
        with self.assertRaises(ValueError):
            ohmni_calc.run("conduit-fill", {"conduit_type": "EMT"})

    def test_product_geometry_is_listed_separately_from_verified_code_data(self):
        r = ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "conductors": [{"size": "12", "count": 3, "insulation": "THHN"}]})
        worksheet = r.worksheet()
        self.assertIn("Conductor layout. Check the actual outside diameters and bore.", worksheet)
        self.assertIn("Checked against the printed 2023 NEC", worksheet)

    def test_pipe_names_the_way_a_man_says_them(self):
        # "rigid", "PVC sched 40" and "imc" all have to work. Bare "PVC" is refused: it has to say 40 or 80. Nine #12 THHN: 9 x 0.01327 = 0.1195 sq in.
        # 1/2 rigid: pi/4 x 0.632^2 = 0.3137 x 40% = 0.1255, fits. 1/2 PVC 40: 0.2846 x 40% = 0.1139, does not, so 3/4.
        for name, want in (("rigid", "1/2 inch RMC"), ("PVC sched 40", "3/4 inch PVC40"), ("imc", "1/2 inch IMC")):
            r = ohmni_calc.run("conduit-fill", {"conduit_type": name, "conductors": [{"size": "12", "count": 9, "insulation": "THHN"}]})
            self.assertEqual(r.answer["smallest pipe that works"], want)

    def test_xhhw_is_fatter_than_thhn_in_small_sizes(self):
        thhn = ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "trade_size": "1/2",
                                               "conductors": [{"size": "12", "count": 9, "insulation": "THHN"}]})
        xhhw = ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "trade_size": "1/2",
                                               "conductors": [{"size": "12", "count": 9, "insulation": "XHHW-2"}]})
        # 9 x pi/4 x 0.152^2 = 0.1633 sq in against 0.3039 x 40% = 0.1215: too full. THHN at 0.1195 fits.
        self.assertEqual(thhn.answer["fits"], "yes")
        self.assertEqual(xhhw.answer["fits"], "no")

    def test_nipple_no_written_as_text_is_no(self):
        # Review F02. Four 4/0 THHN and one #4 THHN in 2 inch EMT.
        # 4 x pi/4 x 0.642^2 = 4 x 0.32371 = 1.29483; pi/4 x 0.324^2 = 0.08245. Total 1.37728 sq in.
        # 2 inch EMT: pi/4 x 2.067^2 = 3.35564 sq in. 1.37728 / 3.35564 = 41.0%, over the 40% limit: FAIL.
        # 2-1/2 inch EMT: pi/4 x 2.731^2 = 5.85779; 1.37728 / 5.85779 = 23.5%, so 2-1/2 is the smallest.
        # "no" used to read as yes (bool("no") is True) and passed it at the 60% nipple limit.
        # Outside review 2026-11-20: 4/0 and #4 could be compact, which is smaller, so the rows say compact no to
        # keep this a plain FAIL. Left unsaid it is MARGINAL (checked at the end).
        wires = [{"size": "4/0", "count": 4, "insulation": "THHN", "compact": "no"},
                 {"size": "4", "count": 1, "insulation": "THHN", "compact": "no"}]
        for said in ("no", "No", "n", "false", False):
            r = ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "trade_size": "2", "nipple": said,
                                                "conductors": wires})
            self.assertEqual(r.answer["fill"], "41.0%", said)
            self.assertEqual(r.answer["limit"], "40%")
            self.assertEqual(r.answer["fits"], "no")
            self.assertEqual(r.answer["smallest pipe that works"], "2-1/2 inch EMT")
        r = ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "trade_size": "2", "nipple": "yes",
                                            "conductors": wires})
        self.assertEqual(r.answer["limit"], "60%")
        for bad in (1, 0, "24", "maybe"):
            with self.assertRaises(ValueError):
                ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "trade_size": "2", "nipple": bad,
                                                "conductors": wires})
        # Left off, it is a full run at 40%, said as a step.
        r = ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "trade_size": "2", "conductors": wires})
        self.assertEqual(r.answer["limit"], "40%")
        self.assertTrue(any(st.label == "Nipple" for st in r.steps))
        # Compact not said: thin end 0.89 x each diameter, 41.0% x 0.89^2 = 32.5%. Fails standard, passes thin: MARGINAL.
        r = ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "trade_size": "2", "conductors": [
            {"size": "4/0", "count": 4, "insulation": "THHN"}, {"size": "4", "count": 1, "insulation": "THHN"}]})
        self.assertEqual(r.checks[0].state, "marginal")
        self.assertTrue(r.answer["fits"].startswith("not sure"))

    def test_insulation_is_a_must_have_and_the_picture_names_each_row(self):
        # Review F30. Nine #10 in 3/4 EMT. Areas as Chapter 9 prints them: THHN 0.164 in, 0.0211 sq in; 9 x 0.0211
        # = 0.1899. XHHW-2 0.176 in, 0.0243; 9 x 0.0243 = 0.2187. 3/4 EMT 0.824 in, 0.533 sq in.
        # THHN 35.6% fits; XHHW-2 41.0% does not. So the insulation decides it, and leaving it off is refused.
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "trade_size": "3/4",
                                            "conductors": [{"size": "10", "count": 9}]})
        self.assertIn("insulation", str(cm.exception))
        r = ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "trade_size": "3/4",
                                            "conductors": [{"size": "10", "count": 9, "insulation": "THHN"}]})
        self.assertEqual(r.answer["fill"], "35.6%")
        self.assertEqual(r.answer["fits"], "yes")
        r = ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "trade_size": "3/4",
                                            "conductors": [{"size": "10", "count": 9, "insulation": "XHHW-2"}]})
        self.assertEqual(r.answer["fill"], "41.0%")
        self.assertEqual(r.answer["fits"], "no")
        # Review F24. Four #12 XHHW-2 in 1/2 EMT: 4 x 0.0181 = 0.0724 sq in, as Table 5 prints the area. The picture
        # names XHHW-2 and its area, never THHN and 0.053.
        r = ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "trade_size": "1/2",
                                            "conductors": [{"size": "12", "count": 4, "insulation": "XHHW-2"}]})
        self.assertIn("4 x 12 XHHW-2   0.072 sq in", r.figure_svg)
        self.assertNotIn("THHN", r.figure_svg)
        # Two rows of the same size, different insulation, each get their own line.
        r = ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "trade_size": "1",
                                            "conductors": [{"size": "12", "count": 3, "insulation": "THHN"},
                                                           {"size": "12", "count": 3, "insulation": "XHHW-2"}]})
        # THHN 3 x pi/4 x 0.130^2 = 3 x 0.013273 = 0.040; XHHW-2 3 x 0.018146 = 0.054
        self.assertIn("3 x 12 THHN   0.040 sq in", r.figure_svg)
        self.assertIn("3 x 12 XHHW-2   0.054 sq in", r.figure_svg)

    def test_bare_ground_reads_the_bare_table(self):
        # Review F12. Four 1/0 THHN and a #6 bare ground in 2 inch PVC schedule 40.
        # 1/0 THHN 0.486: 4 x pi/4 x 0.486^2 = 4 x 0.185508 = 0.742032 sq in.
        # #6 bare 0.184: pi/4 x 0.184^2 = 0.026590 sq in. Total 0.768622 sq in.
        # 2 inch PVC40: pi/4 x 2.047^2 = 3.290980 sq in. 0.768622 / 3.290980 = 23.36%, so 23.4%. Five wires, 40%.
        r = ohmni_calc.run("conduit-fill", {"conduit_type": "PVC40", "trade_size": "2", "nipple": "no",
                                            "conductors": [{"size": "1/0", "count": 4, "insulation": "THHN"},
                                                           {"size": "6", "count": 1, "insulation": "bare"}]})
        self.assertEqual(r.answer["fill"], "23.4%")
        self.assertEqual(r.answer["wire count"], 5)
        self.assertIn("bare_diameter_in", r.tables_used)
        # A row with no insulation is still refused, bare or not: the skill says it is a must-have.
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("conduit-fill", {"conduit_type": "PVC40", "trade_size": "2",
                                            "conductors": [{"size": "6", "count": 1}]})
        self.assertIn("bare", str(cm.exception))

    # ---- Outside review by GPT-6 Astra, 2026-11-20. One test per finding.

    def test_astra_1_a_percent_is_not_a_fit(self):
        # Two #1 THHN, 0.446 in each, in a 3/4 EMT nipple, inside 0.824 in.
        # Fill: 2 x pi/4 x 0.446^2 = 2 x 0.15623 = 0.31246; pi/4 x 0.824^2 = 0.53327; 58.6%, under the 60% nipple limit.
        # Side by side: 0.446 + 0.446 = 0.892 in, over the 0.824 in bore. They cannot go in: FAIL.
        # 1 inch EMT, inside 1.049: 0.892 under it and 0.31246 / 0.86425 = 36.2%, so 1 inch is the smallest.
        wires = [{"size": "1", "count": 2, "insulation": "THHN", "compact": "no"}]
        r = ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "trade_size": "3/4", "nipple": True, "conductors": wires})
        self.assertEqual(r.answer["fill"], "58.6%")
        self.assertEqual(r.answer["fits"], "no")
        self.assertEqual(r.checks[0].state, "fail")
        self.assertIn("0.892", r.checks[0].detail)
        self.assertEqual(r.answer["smallest pipe that works"], "1 inch EMT")
        self.assertIn("FAIL  does not fit", r.figure_svg)
        self.assertNotIn("PASS", r.figure_svg)
        # Astra's exact input says nothing about compact. Compact #1 at its thinnest, 0.89 x 0.446 = 0.397, two make
        # 0.794, under 0.824. So it is MARGINAL, never a pass, and it asks the question.
        r = ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "trade_size": "3/4", "nipple": True,
                                            "conductors": [{"size": "1", "count": 2, "insulation": "THHN"}]})
        self.assertEqual(r.checks[0].state, "marginal")
        self.assertIn("compact", r.checks[0].detail)
        # Three alike as a triangle: 0.400 x (1 + 2 / sqrt 3) = 0.400 x 2.1547 = 0.862 in, over a 0.850 bore: fail.
        # Area 3 x 0.400^2 / 0.850^2 = 66.4% of the bore, over half, so the triangle decides it.
        from ohmni_calc.calc_conduit_fill import _geometry
        self.assertEqual(_geometry([0.4, 0.4, 0.4], 0.85, 3 * 0.16 / 0.7225)[0], "fail")
        self.assertEqual(_geometry([0.4, 0.4, 0.4], 0.87, 3 * 0.16 / 0.7569)[0], "pass")

    def test_astra_2_two_insulations_are_worked_both_ways(self):
        # Nine #12 in 1/2 EMT, inside 0.622, area 0.304 sq in as Table 4 prints it.
        # THHN 0.0133: 9 x 0.0133 = 0.1197, 39.4%. XHHW-2 0.0181: 9 x 0.0181 = 0.1629, 53.6%. Limit 40%.
        # One passes and one fails, so MARGINAL and it asks for the jacket.
        for said in ("THHN or XHHW-2", ["THHN", "XHHW-2"]):
            r = ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "trade_size": "1/2",
                                                "conductors": [{"size": "12", "count": 9, "insulation": said}]})
            self.assertEqual(r.checks[0].state, "marginal", said)
            self.assertIn("jacket", r.checks[0].detail)
            self.assertEqual(r.answer["fill"], "53.6%")
            self.assertEqual(r.answer["fill at the thin end"], "39.4%")
        # Dual rated wire is one wire: THHN/THWN-2 reads the THHN table and passes clean at 39.4%.
        r = ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "trade_size": "1/2",
                                            "conductors": [{"size": "12", "count": 9, "insulation": "THHN/THWN-2"}]})
        self.assertEqual(r.checks[0].state, "pass")
        # Twelve #12 fail both ways: THHN 12 x 0.0133 = 0.1596, 52.5%. FAIL, not MARGINAL.
        r = ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "trade_size": "1/2",
                                            "conductors": [{"size": "12", "count": 12, "insulation": "THHN or XHHW-2"}]})
        self.assertEqual(r.checks[0].state, "fail")
        # A slash joins only dual ratings real wire carries: THHN/XHHW-2 is not one, so it is refused, not worked
        # as an unsure answer (table check round two). Say "or" for that.
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "trade_size": "1/2",
                                            "conductors": [{"size": "12", "count": 9, "insulation": "thhn / xhhw-2"}]})
        self.assertIn("not a dual rating", str(cm.exception))
        # A word it cannot place is refused by name, never read as THHN.
        for bad in ("THHNX", "RHW", "copper"):
            with self.assertRaises(ValueError) as cm:
                ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "trade_size": "1/2",
                                                "conductors": [{"size": "12", "count": 9, "insulation": bad}]})
            self.assertIn("jacket", str(cm.exception))

    def test_astra_3_the_ground_is_a_wire_and_notes_are_refused(self):
        # A fact in a note is refused, so the ground has to go in as a row.
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "trade_size": "1/2", "notes": "Also one #12 ground",
                                            "conductors": [{"size": "12", "count": 9, "insulation": "THHN"}]})
        self.assertIn("notes", str(cm.exception))
        # Nine #12 THHN and the #12 THHN ground: 10 x 0.0133 = 0.1330 / 0.304 = 43.8%, over 40%: FAIL.
        r = ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "trade_size": "1/2", "conductors": [
            {"size": "12", "count": 9, "insulation": "THHN"}, {"size": "12", "count": 1, "insulation": "THHN"}]})
        self.assertEqual(r.answer["fill"], "43.8%")
        self.assertEqual(r.answer["fits"], "no")
        self.assertIn("grounds included", r.answer["counted"])
        self.assertTrue(any("Note 3" in w for w in r.warnings))

    def test_astra_4_note_7_rounds_up_at_point_8(self):
        # Seven #6 THHN, 0.254 in, in 1 inch EMT, inside 1.049. Areas as Chapter 9 prints them: one wire 0.0507 sq in,
        # pipe 0.864; 40% = 0.3456. 7 x 0.0507 = 0.3549, 41.1%, over the area.
        # 0.3456 / 0.0507 = 6.82; 0.82 is 0.8 or more, so seven are permitted: PASS, and 1 inch is the smallest.
        # Short check: the rounding needs the construction settled, so the #6 says compact no.
        wires = [{"size": "6", "count": 7, "insulation": "THHN", "compact": "no"}]
        r = ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "trade_size": "1", "conductors": wires})
        self.assertEqual(r.answer["fill"], "41.1%")
        self.assertEqual(r.answer["fits"], "yes")
        self.assertIn("Note 7", r.checks[0].detail)
        r = ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "conductors": wires})
        self.assertEqual(r.answer["smallest pipe that works"], "1 inch EMT")
        # Eight are not: 8 > 7. Compact no keeps it a plain FAIL.
        r = ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "trade_size": "1",
                                            "conductors": [{"size": "6", "count": 8, "insulation": "THHN", "compact": "no"}]})
        self.assertEqual(r.answer["fits"], "no")

    def test_astra_5_compact_wire_takes_its_own_diameter(self):
        # Four 4/0 compact XHHW-2 in 2 inch PVC80. Astra's cable sheet figure 0.590 in:
        # 4 x pi/4 x 0.590^2 = 4 x 0.2734 = 1.0936 sq in, areas to 4 places as Table 5 prints them. The pipe,
        # inside 1.913, is 2.874 sq in as Table 4 prints it. 1.0936 / 2.874 = 38.1%: PASS.
        base = {"conduit_type": "PVC80", "trade_size": "2"}
        for row in ({"size": "4/0", "count": 4, "insulation": "XHHW-2", "compact": "yes", "od_in": 0.590},
                    {"size": "4/0 compact", "count": 4, "insulation": "XHHW-2", "od_in": 0.590},
                    {"size": "4/0", "count": 4, "insulation": "compact XHHW-2", "od_in": "0.590"}):
            r = ohmni_calc.run("conduit-fill", dict(base, conductors=[row]))
            self.assertEqual(r.answer["fill"], "38.1%")
            self.assertEqual(r.answer["fits"], "yes")
        # Compact with no diameter is refused, and says what to get.
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("conduit-fill", dict(base, conductors=[{"size": "4/0", "count": 4, "insulation": "XHHW-2",
                                                                  "compact": "yes"}]))
        self.assertIn("cable sheet", str(cm.exception))
        # Standard stranding, 0.638 in: 4 x 0.3197 = 1.2788 / 2.874 = 44.5%: FAIL when they say compact no.
        r = ohmni_calc.run("conduit-fill", dict(base, conductors=[{"size": "4/0", "count": 4, "insulation": "XHHW-2",
                                                                  "compact": "no"}]))
        self.assertEqual(r.answer["fits"], "no")
        # Not said: MARGINAL, the picture says so and shows no PASS.
        r = ohmni_calc.run("conduit-fill", dict(base, conductors=[{"size": "4/0", "count": 4, "insulation": "XHHW-2"}]))
        self.assertEqual(r.checks[0].state, "marginal")
        self.assertIn("MARGINAL", r.figure_svg)
        self.assertNotIn("PASS", r.figure_svg)
        # A typed OD on standard wire under the table only moves toward the safe side: the table's 0.638 is used.
        r = ohmni_calc.run("conduit-fill", dict(base, conductors=[{"size": "4/0", "count": 4, "insulation": "XHHW-2",
                                                                  "compact": "no", "od_in": 0.590}]))
        self.assertEqual(r.answer["fill"], "44.5%")
        # Thinner than the metal (0.85 x 0.528 = 0.449) is a slip: refused.
        with self.assertRaises(ValueError):
            ohmni_calc.run("conduit-fill", dict(base, conductors=[{"size": "4/0", "count": 4, "insulation": "XHHW-2",
                                                                  "compact": "yes", "od_in": 0.3}]))

    def test_three_singles_get_the_same_jam_warning_as_the_pulling_study(self):
        # The range below 2.8 also matters. Southwire Power Cable Manual, Fig. 7-16.
        r = ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "trade_size": "1", "conductors": [
            {"size": "8", "insulation": "THW", "count": 3, "od_in": 0.395}]})
        self.assertTrue(any("Jam ratio is 2.66" in w and "2.79" in w for w in r.warnings))
        self.assertTrue(ohmni_calc.tables.jam_ratios(2.4, 1)[2])  # 2.52 after adjustment
        self.assertFalse(ohmni_calc.tables.jam_ratios(3.21, 1)[2])

    def test_astra_6_jam_reads_diameters_not_names(self):
        # Two 1/0 THHN and one 1/0 THWN-2, all 0.486 in, in 1-1/4 EMT, inside 1.380: 1.380 / 0.486 = 2.84,
        # inside the 2.5 to 3.2 jam window. The names differ, the wires do not.
        r = ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "trade_size": "1-1/4", "conductors": [
            {"size": "1/0", "count": 2, "insulation": "THHN"}, {"size": "1/0", "count": 1, "insulation": "THWN-2"}]})
        self.assertTrue(any("Jam ratio is 2.84" in w for w in r.warnings))


    # ---- Confirming read by GPT-6 Astra, 2026-11-20.

    def test_astra_confirm_1_note_7_only_when_every_area_is_certain(self):
        # Two #4 THHN (0.324) and one #4 "THHN or XHHW-2" (0.324 or 0.322) in 3/4 IMC, inside 0.864:
        # pi/4 x 0.864^2 = 0.58630 sq in; 40% = 0.23452.
        # All THHN: 3 x pi/4 x 0.324^2 = 3 x 0.082448 = 0.24734, 42.2%, over; 0.23452 / 0.082448 = 2.84, and 0.84 is
        # 0.8 or more, so 3 are permitted by Note 7: passes.
        # With XHHW-2: 2 x 0.082448 + pi/4 x 0.322^2 = 0.164896 + 0.081433 = 0.246329, 42.0%; the areas differ,
        # so no rounding: FAIL. One way passes and one fails: MARGINAL, read that jacket.
        wires = [{"size": "4", "count": 2, "insulation": "THHN", "compact": "no"},
                 {"size": "4", "count": 1, "insulation": "THHN or XHHW-2", "compact": "no"}]
        r = ohmni_calc.run("conduit-fill", {"conduit_type": "IMC", "trade_size": "3/4", "nipple": "no",
                                            "conductors": wires})
        self.assertEqual(r.checks[0].state, "marginal")
        self.assertIn("jacket of the 4", r.checks[0].detail)
        self.assertIn("42.0%", r.checks[0].detail)
        self.assertEqual(r.answer["smallest pipe that works"], "1 inch IMC")
        # Settled as THHN, the rounding applies and it passes clean.
        wires[1]["insulation"] = "THHN"
        r = ohmni_calc.run("conduit-fill", {"conduit_type": "IMC", "trade_size": "3/4", "conductors": wires})
        self.assertEqual(r.checks[0].state, "pass")

    def test_astra_confirm_2_small_wire_fail_is_kept_with_words(self):
        # Ten #12 THHN in 1/2 EMT: 10 x 0.013273 = 0.13273 / 0.30386 = 43.7%, over 40%. The code table holds the job
        # to that, so it stays FAIL, and the words say how a solid wire's real diameter gets counted.
        r = ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "trade_size": "1/2",
                                            "conductors": [{"size": "12", "count": 10, "insulation": "THHN"}]})
        self.assertEqual(r.checks[0].state, "fail")
        self.assertIn("Solid wire is a little smaller", r.checks[0].detail)
        # Solid with the maker's 0.123 in: 10 x pi/4 x 0.123^2 = 10 x 0.011882 = 0.11882 / 0.30386 = 39.1%: PASS.
        r = ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "trade_size": "1/2",
                                            "conductors": [{"size": "12", "count": 10, "insulation": "solid THHN",
                                                            "od_in": 0.123}]})
        self.assertEqual(r.answer["fill"], "39.1%")
        self.assertEqual(r.checks[0].state, "pass")


    # ---- Short check by GPT-6 Astra, 2026-11-20.

    def test_astra_short_1_no_rounding_while_construction_is_open(self):
        # Two #4 THHN compact no and one #4 THHN with compact not said, in 3/4 IMC (0.58630 sq in, 40% = 0.23452).
        # All standard: 3 x 0.082448 = 0.24734, 42.2%. Note 7 would allow 3 (2.84), but the third wire's area is not
        # certain: a compact #4 at 0.310 in gives 2 x 0.082448 + pi/4 x 0.310^2 = 0.164896 + 0.075477 = 0.240373,
        # 41.0%, areas unequal, no rounding, FAIL. So no rounding: MARGINAL, settle the construction.
        wires = [{"size": "4", "count": 2, "insulation": "THHN", "compact": "no"},
                 {"size": "4", "count": 1, "insulation": "THHN"}]
        r = ohmni_calc.run("conduit-fill", {"conduit_type": "IMC", "trade_size": "3/4", "conductors": wires})
        self.assertEqual(r.checks[0].state, "marginal")
        self.assertIn("compact", r.checks[0].detail)
        wires[1]["compact"] = "no"
        r = ohmni_calc.run("conduit-fill", {"conduit_type": "IMC", "trade_size": "3/4", "conductors": wires})
        self.assertEqual(r.checks[0].state, "pass")
        # Seven #6 THHN in 1 inch EMT with compact not said: no rounding, MARGINAL.
        r = ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "trade_size": "1",
                                            "conductors": [{"size": "6", "count": 7, "insulation": "THHN"}]})
        self.assertEqual(r.checks[0].state, "marginal")

    def test_the_compact_question_says_what_regular_wire_does_here(self):
        # Four #1 THHN in 1-1/4 EMT: 4 x 0.1562 = 0.6248 against 0.598 (40%), so 41.8%, and 0.598 / 0.1562 = 3.83
        # rounds up to 4 by Note 7. Still a question while compact is open, but regular wire is not "too full".
        four = {"conduit_type": "EMT", "trade_size": "1-1/4", "conductors": [{"size": "1", "count": 4, "insulation": "THHN"}]}
        r = ohmni_calc.run("conduit-fill", four)
        self.assertEqual(r.checks[0].state, "marginal")
        self.assertIn("still fits by Chapter 9 Table 1 Note 7: 3.83 fit, 4 permitted", r.checks[0].detail)
        self.assertNotIn("too full", r.checks[0].detail)
        four["conductors"][0]["compact"] = "no"
        self.assertEqual(ohmni_calc.run("conduit-fill", four).checks[0].state, "pass")
        # With a ground of another size there is no rounding: regular wire is too full, and the words say that.
        r = ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "trade_size": "1-1/4", "conductors": [
            {"size": "1", "count": 4, "insulation": "THHN"}, {"size": "8", "count": 1, "insulation": "THHN"}]})
        self.assertIn("too full here", r.checks[0].detail)

    def test_astra_short_2_the_solid_words_name_what_to_give(self):
        # Ten #12 THHN in 1/2 EMT, 43.8%, FAIL. The words name both: solid in the insulation, and od_in.
        r = ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "trade_size": "1/2",
                                            "conductors": [{"size": "12", "count": 10, "insulation": "THHN"}]})
        self.assertIn('"insulation": "solid THHN"', r.checks[0].detail)
        self.assertIn("od_in", r.checks[0].detail)
        # od_in alone on a wire not said to be solid only counts if larger (rule 3): still 43.8%.
        r = ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "trade_size": "1/2",
                                            "conductors": [{"size": "12", "count": 10, "insulation": "THHN", "od_in": 0.123}]})
        self.assertEqual(r.answer["fill"], "43.8%")


    def test_a_count_over_1000_is_refused(self):
        for rows in ([{"size": "12", "count": 1001, "insulation": "THHN"}],
                     [{"size": "12", "count": 600, "insulation": "THHN"}, {"size": "14", "count": 600, "insulation": "THHN"}]):
            with self.assertRaises(ValueError):
                ohmni_calc.run("conduit-fill", {"conduit_type": "EMT", "conductors": rows})

    def test_unknown_pipe_type_says_so(self):
        with self.assertRaises(ValueError):
            ohmni_calc.run("conduit-fill", {"conduit_type": "flex", "conductors": [{"size": "12", "count": 3, "insulation": "THHN"}]})


class Chicago(unittest.TestCase):
    """City of Chicago runs (Municipal Code 14E). The fill arithmetic is the NEC's: Chicago keeps Chapter 9 Table 1's
    percents and Notes 4 and 7. Only the pipe's uses change."""

    WIRES = [{"size": "1/0", "count": 4, "insulation": "THHN"}, {"size": "6", "count": 1, "insulation": "bare"}]

    def test_pvc_is_limited_in_chicago_and_the_fill_does_not_move(self):
        # Four 1/0 THHN and a #6 bare in 2 inch PVC40: 0.742032 + 0.026590 = 0.768622 / 3.290980 = 23.4%, both runs.
        inputs = {"conduit_type": "PVC sched 40", "trade_size": "2", "conductors": self.WIRES}
        off = ohmni_calc.run("conduit-fill", inputs)
        on = ohmni_calc.run("conduit-fill", dict(inputs, jurisdiction="chicago"))
        self.assertEqual(off.answer["fill"], "23.4%")
        self.assertEqual(on.answer["fill"], "23.4%")
        self.assertEqual(on.checks[0].state, off.checks[0].state)
        self.assertIn("underground", on.answer["PVC in Chicago"])
        self.assertIn("14E-3-352", on.answer["PVC in Chicago"])
        self.assertTrue(any(w.startswith("City of Chicago: PVC") for w in on.warnings))
        self.assertIn("chicago_wiring_methods", on.tables_used)
        self.assertNotIn("Chicago", off.worksheet())
        self.assertFalse(any("Chicago" in str(v) for v in off.answer.values()))

    def test_ent_and_lfnc_are_refused_in_chicago(self):
        # Chicago did not adopt Articles 356 and 362. Off a Chicago run the pack has no ENT table either.
        for pipe in ("ENT", "LFNC"):
            with self.assertRaises(ValueError) as cm:
                ohmni_calc.run("conduit-fill", {"conduit_type": pipe, "trade_size": "1", "conductors": self.WIRES,
                                                "jurisdiction": "chicago"})
            self.assertIn("not adopted", str(cm.exception))
            with self.assertRaises(ValueError):
                ohmni_calc.run("conduit-fill", {"conduit_type": pipe, "trade_size": "1", "conductors": self.WIRES})

    def test_emt_is_unchanged_in_chicago(self):
        # 2 inch EMT: 0.768622 / (pi/4 x 2.067^2 = 3.35564) = 22.9%, both runs; the answer says no change.
        inputs = {"conduit_type": "EMT", "trade_size": "2", "conductors": self.WIRES}
        off = ohmni_calc.run("conduit-fill", inputs)
        on = ohmni_calc.run("conduit-fill", dict(inputs, jurisdiction="chicago"))
        self.assertEqual(off.answer["fill"], on.answer["fill"])
        self.assertEqual(on.answer["fill"], "22.9%")
        self.assertIn("without change", on.answer["Chicago"])

    # Chicago 14E-3-310 (310.15(B)(3)(a) as amended): no more than nine current-carrying wires in a raceway other
    # than a nipple. Twelve #12 THHN in 1 inch EMT: 12 x 0.0133 = 0.1596 sq in / 0.864 = 18.5%, it fits by fill
    # (areas as Chapter 9 Tables 4 and 5 print them).
    TWELVE = {"conduit_type": "EMT", "trade_size": "1", "conductors": [{"size": "12", "count": 12, "insulation": "THHN"}]}
    NINE_NAME = "No more than nine current-carrying wires in a raceway in Chicago"

    def chi(self, **extra):
        return ohmni_calc.run("conduit-fill", dict(self.TWELVE, jurisdiction="chicago", **extra))

    def nine(self, r):
        return [c for c in r.checks if c.name == self.NINE_NAME]

    def test_twelve_wires_in_chicago_without_the_count_is_marginal_and_asks(self):
        # Astra's input: on a Chicago run it said "fits" with a clean pass and "without change". 12 wires is over 9 and
        # the list does not say which carry current, so it asks.
        on = self.chi()
        self.assertEqual(on.answer["fill"], "18.5%")
        self.assertEqual(on.checks[0].state, "pass")                  # the fill itself still passes
        [ck] = self.nine(on)
        self.assertEqual(ck.state, "marginal")
        self.assertTrue(ck.detail.startswith("MARGINAL: How many of these 12 wires carry current?"))
        self.assertTrue(on.answer["fits"].startswith("not sure: how many of these 12 wires carry current?"))
        self.assertNotEqual(on.answer["fits"], "yes")
        self.assertIn("chicago_bundling", on.tables_used)
        self.assertNotIn("Chicago", on.answer)                        # no "without change" line
        self.assertIn("MARGINAL", on.figure_svg)

    def test_over_nine_current_carrying_fails_in_chicago(self):
        # current_carrying 12, over 9: FAIL, split them into more pipes. The fill is the same 18.5%.
        on = self.chi(current_carrying=12)
        [ck] = self.nine(on)
        self.assertEqual(ck.state, "fail")
        self.assertIn("Split them into more pipes", ck.detail)
        self.assertIn("14E-3-310", ck.detail)
        self.assertTrue(on.answer["fits"].startswith("no, not in Chicago"))
        self.assertIn("not in Chicago", on.figure_svg)
        self.assertEqual(self.nine(self.chi(current_carrying=10))[0].state, "fail")

    def test_nine_or_fewer_current_carrying_passes_in_chicago(self):
        # Three circuits of three, a neutral that carries only unbalance, two grounds: 9 of 12 carry current. Pass.
        for cc in (9, 0):
            on = self.chi(current_carrying=cc)
            [ck] = self.nine(on)
            self.assertEqual(ck.state, "pass")
            self.assertEqual(on.answer["fits"], "yes")
            self.assertIn("chicago_bundling", on.tables_used)

    def test_nine_wires_or_fewer_in_all_asks_nothing(self):
        # Nine #12 in 1/2 inch EMT: nine at most can carry current, so nothing is asked and no check is added.
        inputs = {"conduit_type": "EMT", "trade_size": "1/2", "conductors": [{"size": "12", "count": 9,
                                                                               "insulation": "THHN"}]}
        on = ohmni_calc.run("conduit-fill", dict(inputs, jurisdiction="chicago"))
        off = ohmni_calc.run("conduit-fill", inputs)
        self.assertEqual(self.nine(on), [])
        self.assertEqual(on.answer["fits"], off.answer["fits"])
        self.assertNotIn("chicago_bundling", on.tables_used)
        self.assertNotIn("current-carrying wires in Chicago", on.answer)

    def test_a_nipple_in_chicago_asks_nothing(self):
        # Chicago's limit is for a raceway other than a nipple.
        on = self.chi(nipple=True)
        self.assertEqual(self.nine(on), [])
        self.assertNotIn("chicago_bundling", on.tables_used)

    def test_off_chicago_twelve_wires_are_unchanged(self):
        off = ohmni_calc.run("conduit-fill", self.TWELVE)
        self.assertEqual(off.answer["fits"], "yes")
        self.assertEqual(len(off.checks), 1)
        self.assertNotIn("Chicago", off.worksheet())
        self.assertNotIn("current", " ".join(map(str, off.answer.values())))
        with self.assertRaises(ValueError):           # not a question off a Chicago run
            ohmni_calc.run("conduit-fill", dict(self.TWELVE, current_carrying=9))

    def test_current_carrying_is_refused_when_it_is_not_a_count_of_these_wires(self):
        for bad in (13, -1, 2.5, True, "some"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    self.chi(current_carrying=bad)


class Nec2023TradeSizes(unittest.TestCase):
    """Chapter 9 Table 4, NFPA 70-2023 (printed 70-716 and 70-717): EMT and IMC gain trade sizes 5 and 6."""

    def job(self, ct, ts, **kw):
        return dict({"conduit_type": ct, "trade_size": ts, "nipple": False,
                     "conductors": [{"size": "500", "count": 11, "insulation": "THHN"}]}, **kw)

    def test_five_and_six_inch_emt_and_imc(self):
        # 11 x 500 kcmil THHN at 0.7073 in2 (Table 5) = 7.7803 in2. 5 in EMT, 100% 20.212: 38.5%, fits 40%.
        # 6 in IMC, 100% 30.76: 25.3%. (hand2023 case 6 works the count: 8.085 / 0.7073 = 11.43, 11 fit.)
        r = ohmni_calc.run("conduit-fill", self.job("EMT", "5"))
        self.assertEqual(r.answer["fill"], "38.5%")
        self.assertEqual(r.answer["fits"], "yes")
        self.assertEqual(r.answer["smallest pipe that works"], "5 inch EMT")
        r = ohmni_calc.run("conduit-fill", self.job("IMC", "6"))
        self.assertEqual(r.answer["fill"], "25.3%")
        self.assertEqual(r.answer["smallest pipe that works"], "5 inch IMC")
        # The 4 inch pipe is over; 2023 names the 5 inch, 2017 has none bigger.
        self.assertEqual(ohmni_calc.run("conduit-fill", self.job("EMT", "4")).answer["smallest pipe that works"],
                         "5 inch EMT")
        self.assertEqual(ohmni_calc.run("conduit-fill", self.job("EMT", "4", nec_edition=2017))
                         .answer["smallest pipe that works"], "none")

    def test_2017_has_no_five_inch_emt(self):
        with self.assertRaisesRegex(ValueError, "not made in 5 inch"):
            ohmni_calc.run("conduit-fill", self.job("EMT", "5", nec_edition=2017))
        with self.assertRaisesRegex(ValueError, "not made in 6 inch"):
            ohmni_calc.run("conduit-fill", self.job("IMC", "6", jurisdiction="chicago"))


class FuzzFindings20261218(unittest.TestCase):
    def test_the_packing_search_is_worked_once_and_stops_at_a_miss(self):
        # 40 x 4/0 XHHW-2 in 4 inch PVC 80 on a held edition took 3.9 s: the same packing search ran for each end of
        # the diameters and again on the other edition's tables, and ran on after a wire would not go in.
        from ohmni_calc import calc_conduit_fill, svg
        self.assertEqual(len(svg.pack_circles([1.0] * 3, 1.5, tries=400, all_or_none=True)), 1)
        calc_conduit_fill._all_lay_in.cache_clear()
        ohmni_calc.run("conduit-fill", {"conduit_type": "PVC schedule 80", "trade_size": "4", "nec_edition": 2020,
                                        "conductors": [{"size": "4/0", "count": 40, "insulation": "XHHW-2"}]})
        info = calc_conduit_fill._all_lay_in.cache_info()
        self.assertGreater(info.misses, 0)
        self.assertGreater(info.hits, 0)


if __name__ == "__main__":
    unittest.main()
