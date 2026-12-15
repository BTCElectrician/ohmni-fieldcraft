"""Hand-checked cases for offset-bend. Run: python3 -m unittest discover -s tests"""
import unittest

import ohmni_calc


def run(**kw):
    return ohmni_calc.run("offset-bend", kw)


class OffsetBend(unittest.TestCase):
    def test_stock_and_approach_have_to_hold_the_curves_even_when_marks_fit(self):
        # Two 45 degree arcs at 6 in plus 3.5147 in between tangencies.
        for profile in (dict(kind="offset", depth=6), dict(kind="rolling-offset", rise=3.6, roll=4.8)):
            with self.subTest(kind=profile["kind"]):
                e = dict(profile, angle=45, to_obstruction=8, shoe_radius_in=6, stick_length=11,
                         trade_size="1/2", conduit_type="EMT")
                r = run(**e)
                self.assertEqual(state(r, "Marks fit on the stick"), "pass")
                self.assertEqual(r.answer["marks"], '10-1/2" then 2" from the end')
                self.assertIn("FAIL", r.figure_svg)
                self.assertIn("12.939", r.answer["verdict"])
                self.assertIn("10.971", r.answer["verdict"])
                self.assertEqual(state(r, "Developed offset length"), "fail")
                self.assertEqual(state(r, "Room before the obstruction"), "fail")
                e["stick_length"] = 120
                self.assertEqual(state(run(**e), "Room before the obstruction"), "fail")
                e["to_obstruction"] = 24
                self.assertTrue(all(c.state == "pass" for c in run(**e).checks))
                del e["shoe_radius_in"]
                e["to_obstruction"] = 10
                r = run(**e)
                self.assertEqual(state(r, "Room before the obstruction"), "marginal")
                self.assertIn("shoe_radius_in", r.answer["verdict"])
                self.assertIn("MARGINAL", r.figure_svg)

    def test_six_inch_offset_at_30_degrees(self):
        r = run(kind="offset", depth=6, angle=30, to_obstruction=24, trade_size="1/2", stick_length=120)
        # by hand: multiplier 1 / sin 30 = 2.000, so marks are 6 x 2 = 12.000 apart.
        # shrink = 6 x tan 15 = 6 x 0.26795 = 1.6077, about 1-5/8.
        # mark 1 = 24 + 1.6077 = 25.6077 -> 25-5/8 (0.6077 x 16 = 9.72, rounds to 10/16).
        # mark 2 = 25.6077 - 12 = 13.6077 -> 13-5/8.
        # far end of a 120 stick = 120 - 1.6077 = 118.392 = 9 ft 10.392 in -> 9'-10-3/8".
        self.assertEqual(r.answer["marks"], '25-5/8" then 13-5/8" from the end')
        self.assertEqual(r.answer["distance between marks"], '12"')
        self.assertEqual(r.answer["shrink"], '1-5/8"')
        self.assertEqual(r.answer["far end of the stick lands at"], "9'-10-3/8\"")
        self.assertTrue(all(c.state == "pass" for c in r.checks))

    def test_obstruction_too_close_fails(self):
        r = run(kind="offset", depth=10, angle=30, to_obstruction=10, trade_size="1/2", stick_length=120)
        # by hand: marks 10 x 2 = 20 apart, shrink 10 x 0.26795 = 2.6795.
        # mark 1 = 10 + 2.6795 = 12.6795; mark 2 = 12.6795 - 20 = -7.3205.
        # Mark 2 lands 7-5/16 past the end of the pipe, so there is no room for the first bend.
        room = [c for c in r.checks if c.name == "Room for the first bend"][0]
        self.assertFalse(room.passed)
        self.assertIn('7-5/16"', room.detail)
        self.assertIn("FAIL", r.figure_svg)

    def test_marks_past_the_stick_lead_the_answer_and_fail_the_picture(self):
        # Review F17. 6 inch offset at 30, 200 inches to the face, on a 120 inch stick they named.
        # shrink 6 x tan 15 = 1.6077. mark 1 = 200 + 1.6077 = 201.6077 -> 201-5/8 (0.6077 x 16 = 9.72 -> 10/16).
        # mark 2 = 201.6077 - 12 = 189.6077 -> 189-5/8. Both are past 120. It used to answer the marks clean.
        # Since the 2026-11-20 outside review the stick is asked: named as 120, this is a FAIL.
        r = run(kind="offset", depth=6, angle=30, to_obstruction=200, trade_size="1/2", stick_length=120)
        self.assertEqual(list(r.answer)[0], "verdict")
        lead = r.answer["verdict"]
        self.assertTrue(lead.startswith("FAIL"))
        self.assertIn('Mark 2 at 189-5/8"', lead)
        self.assertIn('mark 1 at 201-5/8"', lead)
        self.assertIn('120" piece', lead)
        fit = [c for c in r.checks if c.name == "Marks fit on the stick"][0]
        self.assertFalse(fit.passed)
        self.assertIn("FAIL", r.figure_svg)
        self.assertIn("mark past the end", r.figure_svg)
        # Given a 20 foot stick (240 in), both marks land on it and nothing fails.
        r = run(kind="offset", depth=6, angle=30, to_obstruction=200, stick_length="20 ft", trade_size="1/2")
        self.assertNotIn("verdict", r.answer)
        self.assertTrue(all(c.state == "pass" for c in r.checks))
        self.assertNotIn("FAIL", r.figure_svg)
        # A stub mark past the stick: 200 in stub, 6 in take-up, mark 200 - 6 = 194 in on a 120 in stick.
        r = run(kind="stub", stub_height=200, takeup=6, trade_size="1/2", stick_length=120)
        self.assertIn('Mark 1 at 194"', r.answer["verdict"])
        self.assertIn("FAIL", r.figure_svg)
        # A 10 in stub on the same bender, mark 10 - 6 = 4 in, fits and passes. Legs: stub 10 and long leg
        # 120 - 10 = 110 with no gain, both over 6 + 0.84 / 2 = 6.42 (heavy shoe, thickest 1/2 pipe).
        r = run(kind="stub", stub_height=10, takeup=6, trade_size="1/2", stick_length=120)
        self.assertTrue(all(c.state == "pass" for c in r.checks))

    def test_missing_depth_asks_instead_of_guessing(self):
        with self.assertRaises(ValueError):
            run(kind="offset", angle=30, to_obstruction=24)
        with self.assertRaises(ValueError):
            run(kind="stub", stub_height=10)          # no pipe size and no take-up
        with self.assertRaises(ValueError):
            run(kind="saddle", height=4, to_obstruction=30)   # which saddle? ask

    def test_picture_shows_the_marks(self):
        r = run(kind="offset", depth=6, angle=30, to_obstruction=24, trade_size="1/2", stick_length=120)
        self.assertTrue(r.figure_svg.startswith("<svg"))
        self.assertIn('25-5/8"', r.figure_svg)
        self.assertIn('13-5/8"', r.figure_svg)

    def test_three_point_saddle(self):
        r = run(kind="three-point-saddle", height=4, to_obstruction=30, trade_size="1/2", stick_length=120)
        # by hand: shrink to the center 4 x 3/16 = 0.75, center mark 30 + 0.75 = 30.75 -> 30-3/4.
        # spread 4 x 2.5 = 10, outer marks 20.75 and 40.75. Total shrink 2 x 0.75 = 1.5.
        # the hump with sharp bends rises 10 x sin 22.5 = 3.827 -> 3-13/16, short of 4, and it warns.
        self.assertEqual(r.answer["marks"], 'center 30-3/4", then 20-3/4" and 40-3/4" from the end')
        self.assertEqual(r.answer["total shrink"], '1-1/2"')
        self.assertTrue(any('3-13/16"' in w for w in r.warnings))

    def test_four_point_saddle(self):
        r = run(kind="four-point-saddle", height=6, width=12, to_obstruction=24, angle=30, trade_size="1/2", stick_length=120)
        # by hand: each offset 6 x 2 = 12 between marks, shrink 1.6077 each.
        # mark 1 = 24 + 1.6077 = 25.6077; mark 2 = 13.6077; mark 3 = 25.6077 + 12 = 37.6077;
        # mark 4 = 37.6077 + 12 = 49.6077. Total shrink 3.2154 -> 3-3/16.
        self.assertEqual(r.answer["marks"], '25-5/8", 13-5/8", 37-5/8", 49-5/8" from the end')
        self.assertEqual(r.answer["total shrink"], '3-3/16"')

    def test_rolling_offset(self):
        r = run(kind="rolling-offset", rise=6, roll=8, angle=45, to_obstruction=30, trade_size="1/2", stick_length=120)
        # by hand: true offset sqrt(36 + 64) = 10. At 45: 10 x 1.41421 = 14.142 -> 14-1/8 between marks,
        # shrink 10 x tan 22.5 = 4.142 -> 4-1/8. Mark 1 = 34.142 -> 34-1/8, mark 2 = 34.142 - 14.142 = 20.
        # roll the bends arctan(8 / 6) = 53.13 degrees off plumb.
        self.assertEqual(r.answer["true offset"], '10"')
        self.assertEqual(r.answer["marks"], '34-1/8" then 20" from the end')
        self.assertEqual(r.answer["roll the bends"], "53 degrees off plumb")

    def test_stub_uses_his_takeup_over_the_table(self):
        r = run(kind="stub", stub_height=10, trade_size="1/2", conduit_type="EMT", stick_length=120)
        # by hand with the typical table: 10 - 5 = 5 inches from the end.
        # long leg = 120 - 10 + 2.625 gain = 112.625 = 9'-4-5/8". The gain is the table's, so it says "about".
        self.assertEqual(r.answer["mark"], '5" from the end')
        self.assertTrue(r.answer["long leg to the back of the 90"].startswith("about 9'-4-5/8\""))
        self.assertIn("emt_bender_takeup_in", r.tables_used)
        mine = run(kind="stub", stub_height=10, trade_size="1/2", conduit_type="EMT", takeup=5.5, gain=2.75,
                   stick_length=120)
        # their bender: 10 - 5.5 = 4.5 -> 4-1/2. The table is not read at all.
        self.assertEqual(mine.answer["mark"], '4-1/2" from the end')
        self.assertNotIn("emt_bender_takeup_in", mine.tables_used)

    def test_stub_shorter_than_takeup_fails(self):
        r = run(kind="stub", stub_height=4, trade_size="1/2", conduit_type="EMT", stick_length=120)
        # 4 inch stub on a 5 inch take-up: the mark would be 1 inch past the end.
        self.assertFalse(r.checks[0].passed)

    def test_back_to_back(self):
        r = run(kind="back-to-back", stub_height=10, back_to_back=30, trade_size="1/2", conduit_type="EMT",
                stick_length=120)
        # by hand: mark 1 = 10 - 5 = 5. Mark 2 is 30 from the back of the first 90, which on the
        # straight stick is 10 + 30 - 2.625 = 37.375 -> 37-3/8.
        # far leg = 120 + 2 x 2.625 - 10 - 30 = 85.25 = 7'-1-1/4".
        self.assertEqual(r.answer["mark 1"], '5" from the end')
        self.assertIn('37-3/8"', r.answer["mark 2"])
        self.assertTrue(r.answer["far leg to the back of the second 90"].startswith("about 7'-1-1/4\""))


    def test_feet_and_inches_said_his_way(self):
        # 1-1/2 tall, 4 ft 6 wide (54 in), 30 in to the near face, 30 degrees.
        # By hand: between marks 1.5 x 2 = 3.000. Shrink 1.5 x 0.26795 = 0.4019 each.
        # mark 1 = 30 + 0.4019 = 30.402 -> 30-3/8; mark 2 = 27.402 -> 27-3/8;
        # mark 3 = 30.402 + 54 = 84.402 -> 84-3/8; mark 4 = 87.402 -> 87-3/8. Total shrink 0.8038 -> 13/16.
        r = run(kind="four-point-saddle", height="1-1/2", width="4 ft 6", to_obstruction=30, angle=30,
                trade_size="1/2", stick_length=120)
        self.assertEqual(r.answer["marks"], '30-3/8", 27-3/8", 84-3/8", 87-3/8" from the end')
        self.assertEqual(r.answer["total shrink"], '13/16"')
        # 4'-6" and 54 read the same.
        r2 = run(kind="four-point-saddle", height=1.5, width="4'-6\"", to_obstruction=30, angle=30,
                 trade_size="1/2", stick_length=120)
        self.assertEqual(r2.answer["marks"], r.answer["marks"])

    def test_every_number_has_a_plausible_range(self):
        base = dict(kind="offset", depth=6, angle=30, to_obstruction=24, trade_size="1/2", stick_length=120)
        # 2400 in to the obstruction is 200 feet: refused, and the message says feet.
        with self.assertRaises(ValueError) as cm:
            run(**dict(base, to_obstruction=2400))
        self.assertIn("feet", str(cm.exception))
        # 0.1 in deep is feet or a typo: refused, and the message names the feet slip.
        with self.assertRaises(ValueError) as cm:
            run(**dict(base, depth=0.1))
        self.assertIn("feet", str(cm.exception))
        # A piece of 10 in is a short cut piece, judged by the geometry (short check, 2026-11-20): the marks at
        # 25-5/8 are past its end, so it fails. Zero is refused.
        r = run(**dict(base, stick_length=10))
        self.assertEqual(state(r, "Marks fit on the stick"), "fail")
        with self.assertRaises(ValueError):
            run(**dict(base, stick_length=0))
        for bad in (dict(angle=0.5), dict(angle=95), dict(angle="thirty")):
            with self.assertRaises(ValueError):
                run(**dict(base, **bad))
        # The angle moves every mark, so it is asked, never taken as 30.
        with self.assertRaises(ValueError) as cm:
            run(kind="offset", depth=6, to_obstruction=24, stick_length=120)
        self.assertIn("angle", str(cm.exception))
        # A take-up of 50 in is no hand bender.
        with self.assertRaises(ValueError):
            run(kind="stub", stub_height=10, takeup=50, trade_size="1/2", stick_length=120)

    def test_unknown_pipe_is_refused_and_rigid_never_reads_the_emt_takeup(self):
        with self.assertRaises(ValueError):
            run(kind="offset", depth=6, angle=30, to_obstruction=24, trade_size="7", conduit_type="EMT",
                stick_length=120)
        with self.assertRaises(ValueError):
            run(kind="offset", depth=6, angle=30, to_obstruction=24, trade_size="1/2", conduit_type="flex",
                stick_length=120)
        # A stub with a size but no pipe kind: the EMT take-up could be wrong for rigid. Ask.
        with self.assertRaises(ValueError) as cm:
            run(kind="stub", stub_height=10, trade_size="1/2", stick_length=120)
        self.assertIn("conduit_type", str(cm.exception))
        with self.assertRaises(ValueError):
            run(kind="stub", stub_height=10, trade_size="1/2", conduit_type="rigid", stick_length=120)


def state(r, name):
    return [c for c in r.checks if c.name == name][0].state


class OutsideReview20261120(unittest.TestCase):
    """GPT-6 Astra's findings, 2026-11-20, one test each, on Astra's own inputs."""

    def test_f1_offset_under_the_smallest_bend_radius_fails(self):
        # 1/4 offset at 45 on 1 inch EMT. Smallest radius 5-3/4 (Chapter 9 Table 2 as keyed).
        # depth two 45s take = 2 x 5.75 x (1 - cos 45) = 11.5 x 0.29289 = 3.3683 -> 3-3/8. 0.25 < 3.37: FAIL.
        # steepest angle: cos A = 1 - 0.25 / 11.5 = 0.97826, A = 11.96 -> 11.5 degrees or less; 10 works.
        r = run(kind="offset", depth=0.25, angle=45, to_obstruction=24, trade_size="1", conduit_type="EMT",
                stick_length=120)
        self.assertEqual(state(r, "Bend radius room"), "fail")
        self.assertIn('3-3/8"', r.answer["verdict"])
        self.assertIn("11.5 degrees or less; 10 works", r.answer["verdict"])
        self.assertIn("FAIL", r.figure_svg)
        self.assertIn("bend_radius_one_shot_in", r.tables_used)
        # An everyday 6 inch offset at 30 on 1/2: 2 x 4 x (1 - 0.86603) = 1.0718, under 6: passes.
        ok = run(kind="offset", depth=6, angle=30, to_obstruction=24, trade_size="1/2", stick_length=120)
        self.assertTrue(all(c.state == "pass" for c in ok.checks))
        # 1 inch at 30 on 1/2 needs 1.0718: FAIL. cos A = 1 - 1/8 = 0.875, A = 28.96 -> 28.5; 22-1/2 works.
        r = run(kind="offset", depth=1, angle=30, to_obstruction=24, trade_size="1/2", stick_length=120)
        self.assertIn("28.5 degrees or less; 22-1/2 works", r.answer["verdict"])
        # A three-point saddle's rise takes the same test at 22-1/2: 2 x 4 x (1 - cos 22.5) = 8 x 0.07612
        # = 0.609. A 1/2 inch saddle on 1/2 pipe fails.
        r = run(kind="three-point-saddle", height=0.5, to_obstruction=30, trade_size="1/2", stick_length=120)
        self.assertEqual(state(r, "Bend radius room"), "fail")
        self.assertIn("four-point saddle", r.answer["verdict"])
        # The size is a must-have now for every kind the radius decides.
        with self.assertRaises(ValueError) as cm:
            run(kind="offset", depth=6, angle=30, to_obstruction=24, stick_length=120)
        self.assertIn("trade_size", str(cm.exception))

    def test_f2_a_mark_on_the_stick_is_not_enough_pipe(self):
        # Stub 124 on a 120 stick, take-up 5, gain 2.625. Mark 124 - 5 = 119 lands on the stick, but the long leg
        # is 120 - 124 + 2.625 = -1.375: 1-3/8 short. FAIL.
        r = run(kind="stub", stub_height=124, takeup=5, gain=2.625, trade_size="1/2", stick_length=120)
        self.assertEqual(state(r, "Long leg holds the bend"), "fail")
        self.assertIn('-1-3/8"', r.answer["verdict"])
        self.assertNotIn("-", r.answer["long leg to the back of the 90"])
        # Back to back 150 on a 120 stick, no gain. Even at the most gain a 5 take-up bender can have (5):
        # mark 2 = 10 + 150 - 5 = 155, past 120; far leg = 120 + 2 x 5 - 10 - 150 = -30. Both FAIL.
        r = run(kind="back-to-back", stub_height=10, back_to_back=150, takeup=5, trade_size="1/2", stick_length=120)
        self.assertEqual(state(r, "Marks fit on the stick"), "fail")
        self.assertEqual(state(r, "Far leg holds the bend"), "fail")
        # Passes only with gain counted: 115 stub, take-up 5, no gain, 1/2 EMT. Long leg 120 - 115 = 5 with no
        # gain, under the 6 + 0.353 = 6.353 a heavy shoe takes; 5 + 5 = 10 at the most gain. MARGINAL, asking.
        r = run(kind="stub", stub_height=115, takeup=5, trade_size="1/2", conduit_type="EMT", stick_length=120)
        self.assertEqual(state(r, "Long leg holds the bend"), "marginal")
        self.assertIn("gain", r.answer["verdict"])
        self.assertIn("MARGINAL", r.figure_svg)
        # A gain as big as the take-up is two numbers swapped: refused.
        with self.assertRaises(ValueError):
            run(kind="stub", stub_height=12, takeup=2.625, gain=5, trade_size="1/2", stick_length=120)

    def test_f3_hook_faces_the_stub_end(self):
        r = run(kind="stub", stub_height=12, takeup=6, gain=3.25, trade_size="3/4", stick_length=120)
        said = " ".join(r.warnings)
        self.assertIn("hook facing the end you measured from", said)
        self.assertNotIn("away from the hook", said)
        r = run(kind="back-to-back", stub_height=10, back_to_back=30, takeup=5, gain=2.625, trade_size="1/2",
                stick_length=120)
        self.assertIn("Turn the bender around so the hook faces the long end", " ".join(r.warnings))

    def test_f4_close_back_to_back_is_marginal_until_under_the_radius(self):
        # 1/2 EMT, take-up 5. Two take-ups = 10. Smallest the radius allows = 2 x 4 + 0.706 OD = 8.706 -> 8-11/16.
        base = dict(kind="back-to-back", stub_height=10, takeup=5, gain=2.5032903815, trade_size="1/2",
                    conduit_type="EMT", stick_length=120)
        r = run(**dict(base, back_to_back=9.5))
        self.assertEqual(state(r, "Room between the two 90s"), "marginal")
        self.assertIn('8-11/16"', r.answer["verdict"])
        self.assertIn("MARGINAL", r.figure_svg)
        self.assertNotIn("FAIL", r.figure_svg)
        self.assertEqual(state(run(**dict(base, back_to_back=8.5)), "Room between the two 90s"), "fail")
        self.assertEqual(state(run(**dict(base, back_to_back=10)), "Room between the two 90s"), "pass")
        # Closer than two take-ups with no size: the radius decides, so the size is asked.
        with self.assertRaises(ValueError) as cm:
            run(kind="back-to-back", stub_height=10, takeup=5, back_to_back=9.5, stick_length=120)
        self.assertIn("trade_size", str(cm.exception))

    def test_f5_stick_length_is_asked_not_guessed(self):
        # Replaced by the confirming read: the piece's length is a must-have. Not given, it is asked.
        with self.assertRaises(ValueError) as cm:
            run(kind="offset", depth=6, angle=30, to_obstruction=150, trade_size="1/2")
        self.assertIn("stick_length", str(cm.exception))
        # 6 at 30, 150 to the face: mark 1 = 150 + 1.6077 = 151.6, fits a 20 ft stick (240).
        r = run(kind="offset", depth=6, angle=30, to_obstruction=150, trade_size="1/2", stick_length="20 ft")
        self.assertTrue(all(c.state == "pass" for c in r.checks))
        # 239 to the face on 240: mark 1 = 240.6, past the end. FAIL.
        r = run(kind="offset", depth=6, angle=30, to_obstruction=239, trade_size="1/2", stick_length="20 ft")
        self.assertEqual(state(r, "Marks fit on the stick"), "fail")

    def test_f6_typical_gain_is_said_and_the_leg_is_approximate(self):
        # Their take-up 5, no gain, 1/2 EMT: the table's 2.625 is used. 120 - 12 + 2.625 = 110.625 -> 9'-2-5/8".
        r = run(kind="stub", stub_height=12, takeup=5, trade_size="1/2", conduit_type="EMT", stick_length=120)
        self.assertTrue(r.answer["long leg to the back of the 90"].startswith("about 9'-2-5/8\""))
        step = [s for s in r.steps if s.label.startswith("Long leg")][0]
        self.assertIn("typical figure", step.substitution)
        # With their gain 2.503: 120 - 12 + 2.503 = 110.503 -> 9'-2-1/2" (0.503 x 16 = 8.05), no "about".
        r = run(kind="stub", stub_height=12, takeup=5, gain=2.503, trade_size="1/2", conduit_type="EMT",
                stick_length=120)
        self.assertEqual(r.answer["long leg to the back of the 90"], "9'-2-1/2\"")

    def test_f7_angles_said_with_their_unit(self):
        # 1-1/2 at 22-1/2, 2 ft to the face. Multiplier 1 / sin 22.5 = 2.6131, between = 3.9197 -> 3-15/16.
        # shrink 1.5 x tan 11.25 = 0.2984 -> 5/16. mark 1 = 24.2984 -> 24-5/16, mark 2 = 20.3787 -> 20-3/8.
        r = run(kind="offset", depth="1-1/2", angle="22-1/2 degrees", to_obstruction="2 ft", trade_size="1/2",
                stick_length=120)
        self.assertEqual(r.answer["marks"], '24-5/16" then 20-3/8" from the end')
        for said in ("30 degrees", "30\u00b0", "30 deg", "30"):
            r = run(kind="offset", depth=6, angle=said, to_obstruction=24, trade_size="1/2", stick_length=120)
            self.assertEqual(r.answer["marks"], '25-5/8" then 13-5/8" from the end')
        with self.assertRaises(ValueError):
            run(kind="offset", depth=6, angle="thirty degrees", to_obstruction=24, trade_size="1/2",
                stick_length=120)


class ConfirmingRead20261120(unittest.TestCase):
    """Astra's confirming read, 2026-11-20, and the PVC radius the coordinator added."""

    def test_c1_each_leg_of_a_90_holds_the_bend(self):
        # 22 stub on a 22 piece of 1/2 EMT, take-up 5, gain 2.503. Long leg = 22 - 22 + 2.503 = 2.503.
        # A leg has to hold radius + OD / 2 = 4 + 0.706 / 2 = 4.353 -> 4-3/8 even at the code minimum. FAIL.
        r = run(kind="stub", stub_height=22, takeup=5, gain=2.5032903815, trade_size="1/2", conduit_type="EMT",
                stick_length=22)
        self.assertEqual(state(r, "Long leg holds the bend"), "fail")
        self.assertIn('4-3/8"', r.answer["verdict"])
        self.assertIn("FAIL", r.figure_svg)
        # Astra's ordinary job: 18 stub on 60, long leg 60 - 18 + 2.503 = 44.503, passes.
        r = run(kind="stub", stub_height=18, takeup=5, gain=2.5032903815, trade_size="1/2", conduit_type="EMT",
                stick_length=60)
        self.assertTrue(all(c.state == "pass" for c in r.checks))

    def test_c2_shoe_radius_decides_between_the_code_minimum_and_the_heavy_end(self):
        # 3-1/2 offset at 45 on 1 inch EMT. 1 - cos 45 = 0.29289.
        # Code minimum 5.75: 2 x 5.75 x 0.29289 = 3.368, under 3.5. Heavy end 1.5 x 5.75 = 8.625:
        # 2 x 8.625 x 0.29289 = 5.052, over 3.5. Shoe not given: MARGINAL asking its radius.
        base = dict(kind="offset", depth=3.5, angle=45, to_obstruction=24, trade_size="1", conduit_type="EMT",
                    stick_length=120)
        r = run(**base)
        self.assertEqual(state(r, "Bend radius room"), "marginal")
        self.assertIn("shoe_radius_in", r.answer["verdict"])
        self.assertIn("bend_shoe_heavy_end_factor", r.tables_used)
        # Their shoe 6-1/2: 2 x 6.5 x 0.29289 = 3.808 -> 3-13/16, over 3.5. FAIL.
        r = run(**dict(base, shoe_radius_in=6.5))
        self.assertEqual(state(r, "Bend radius room"), "fail")
        self.assertIn('3-13/16"', r.answer["verdict"])
        # Their shoe at the code minimum 5-3/4: 3.368 fits. PASS.
        self.assertEqual(state(run(**dict(base, shoe_radius_in=5.75)), "Bend radius room"), "pass")
        # A shoe under the code minimum is a misread: refused.
        with self.assertRaises(ValueError):
            run(**dict(base, shoe_radius_in=5))

    def test_c3_piece_length_is_a_must_have(self):
        with self.assertRaises(ValueError) as cm:
            run(kind="offset", depth=6, angle=30, to_obstruction=24, trade_size="1/2")
        self.assertIn("stick_length", str(cm.exception))
        # A 24 inch cut piece: mark 1 = 25.6 is past it. FAIL.
        r = run(kind="offset", depth=6, angle=30, to_obstruction=24, trade_size="1/2", stick_length=24)
        self.assertEqual(state(r, "Marks fit on the stick"), "fail")

    def test_c4_pvc_takes_the_other_bends_radius(self):
        # 2 inch schedule 40 PVC at 45. Other bends minimum 12: 2 x 12 x (1 - cos 45) = 24 x 0.29289 = 7.029.
        # No heavy end: PVC is bent with heat, not a shoe. 7 is under 7.029: FAIL. 7-1/8 is over: PASS.
        base = dict(kind="offset", angle=45, to_obstruction=48, trade_size="2", conduit_type="schedule 40 PVC",
                    stick_length=120)
        r = run(**dict(base, depth=7))
        self.assertEqual(state(r, "Bend radius room"), "fail")
        self.assertIn("bend_radius_other_in", r.tables_used)
        self.assertEqual(state(run(**dict(base, depth=7.125)), "Bend radius room"), "pass")


class ShortCheck20261120(unittest.TestCase):
    def test_short_cut_piece_runs(self):
        # 7 stub on an 11-1/2 piece of 1/2 EMT, take-up 5, gain 2.503, shoe 4-3/16. Mark = 7 - 5 = 2.
        # Long leg = 11.5 - 7 + 2.503 = 7.003. Each leg needs 4.1875 + 0.706 / 2 = 4.541; 7 and 7.003 both clear.
        r = run(kind="stub", stub_height=7, takeup=5, gain=2.5032903815, trade_size="1/2", conduit_type="EMT",
                stick_length=11.5, shoe_radius_in=4.1875)
        self.assertEqual(r.answer["mark"], '2" from the end')
        self.assertTrue(all(c.state == "pass" for c in r.checks))


class Chicago(unittest.TestCase):
    """City of Chicago amendments: 352.10 as amended limits PVC. Chapter 9 Table 2 is unchanged."""

    def test_pvc_gets_chicagos_limits_and_the_same_verdict(self):
        # 2 inch schedule 40 PVC, 8 inch offset at 45, 48 to the face, 120 piece. Other bends radius 12:
        # 2 x 12 x (1 - cos 45) = 7.029, under 8: radius PASS. Shrink 8 x tan 22.5 = 3.314; mark 1 = 51.314.
        base = dict(kind="offset", depth=8, angle=45, to_obstruction=48, trade_size="2",
                    conduit_type="schedule 40 PVC", stick_length=120)
        off = ohmni_calc.run("offset-bend", base)
        on = ohmni_calc.run("offset-bend", dict(base, jurisdiction="chicago"))
        self.assertNotIn("PVC in Chicago", off.answer)
        self.assertFalse(any("Chicago" in w for w in off.warnings))
        self.assertIn("352.10 as amended", on.answer["PVC in Chicago"])
        self.assertTrue(any("City of Chicago" in w for w in on.warnings))
        self.assertIn("chicago_wiring_methods", on.tables_used)
        # The verdict and the marks do not move.
        self.assertEqual([c.state for c in on.checks], [c.state for c in off.checks])
        self.assertEqual(on.answer["marks"], off.answer["marks"])

    def test_emt_is_unchanged_in_chicago(self):
        # 6 at 30 on 1/2 EMT: marks 25-5/8 and 13-5/8 either way; Chicago adds only the no-change line.
        base = dict(kind="offset", depth=6, angle=30, to_obstruction=24, trade_size="1/2", conduit_type="EMT",
                    stick_length=120)
        off = ohmni_calc.run("offset-bend", base)
        on = ohmni_calc.run("offset-bend", dict(base, jurisdiction="chicago"))
        self.assertEqual(on.answer["marks"], off.answer["marks"])
        self.assertNotIn("EMT in Chicago", on.answer)
        self.assertNotIn("code used", off.answer)
        self.assertIn("code used", on.answer)


if __name__ == "__main__":
    unittest.main()
