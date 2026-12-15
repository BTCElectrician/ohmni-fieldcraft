"""Hand-checked cases for parallel-rack. Run: python3 -m unittest discover -s tests"""
import unittest

import ohmni_calc


def run(**kw):
    return ohmni_calc.run("parallel-rack", kw)


class ParallelRack(unittest.TestCase):
    def test_offset_handoff_uses_the_mark_nearest_the_square_ends(self):
        offset = ohmni_calc.run("offset-bend", ohmni_calc.REGISTRY["offset-bend"]["example"])
        e = dict(ohmni_calc.REGISTRY["parallel-rack"]["example"], offset_depth=6)
        # Taking the first bend made as the rack input shifts both marks by a full 12 inches.
        wrong = run(**dict(e, first_mark=25.625))
        self.assertEqual(wrong.answer["second marks"].split(", ")[0], '37-5/8"')
        self.assertEqual(offset.answer["near mark for parallel-rack"], '13-5/8"')
        rack = run(**dict(e, first_mark=offset.answer["parallel_rack_first_mark_in"]))
        pairs = list(zip(rack.answer["marks"].split(", "), rack.answer["second marks"].split(", ")))
        self.assertEqual(pairs[0], ('13-5/8"', '25-5/8"'))
        self.assertEqual(pairs[1], ('14-1/8"', '26-1/8"'))
        self.assertEqual(pairs[3], ('15-3/16"', '27-3/16"'))
        self.assertEqual(pairs[-1], ('16-5/16"', '28-5/16"'))
        self.assertIn("near", rack.answer["mark order"])
        self.assertIn("far", rack.answer["mark order"])
        self.assertIn("near", rack.figure_svg)
        self.assertIn("far", rack.figure_svg)

    def test_offset_handoff_rounds_only_the_final_marks(self):
        pipe = dict(angle=22.5, shoe_radius_in=6, trade_size="1/2", conduit_type="EMT")
        args = dict(pipe, kind="offset", depth=4, to_obstruction=24, stick_length=120)
        offset = ohmni_calc.run("offset-bend", args)
        self.assertEqual(offset.answer["marks"], '24-13/16" then 14-5/16" from the end')
        rack = dict(pipe, pipes=2, spacing=2, offset_depth=4)
        rounded = run(**rack, first_mark=offset.answer["near mark for parallel-rack"])
        self.assertEqual(rounded.answer["second marks"].split(", ")[0], '24-3/4"')
        first = offset.answer["parallel_rack_first_mark_in"]
        self.assertAlmostEqual(first, 14.34314575050762, places=12)
        correct = run(**rack, first_mark=first)
        self.assertEqual(correct.answer["marks"], '14-5/16", 14-3/4"')
        self.assertEqual(correct.answer["second marks"], '24-13/16", 25-3/16"')
        self.assertNotIn("parallel_rack_first_mark_in",
                         ohmni_calc.run("offset-bend", dict(args, stick_length=12)).answer)

    def test_six_pipes_at_two_inches_30_degrees(self):
        r = run(pipes=6, spacing=2, angle=30, first_mark=20, trade_size="1/2", conduit_type="EMT")
        # by hand: shift = 2 x tan 15 = 2 x 0.26795 = 0.5359 per pipe.
        # pipe 1: 20.000 -> 20
        # pipe 2: 20 + 0.5359 = 20.536 -> 20-9/16 (0.536 x 16 = 8.57, rounds to 9)
        # pipe 3: 20 + 1.0718 = 21.072 -> 21-1/16 (1.15 -> 1)
        # pipe 4: 20 + 1.6077 = 21.608 -> 21-5/8 (9.72 -> 10/16)
        # pipe 5: 20 + 2.1436 = 22.144 -> 22-1/8 (2.30 -> 2/16)
        # pipe 6: 20 + 2.6795 = 22.679 -> 22-11/16 (10.87 -> 11)
        self.assertEqual(r.answer["marks"], '20", 20-9/16", 21-1/16", 21-5/8", 22-1/8", 22-11/16"')
        self.assertEqual(r.answer["shift per pipe"], '9/16" (0.536 in)')
        self.assertTrue(r.checks[0].passed)     # 1/2 EMT is 0.706 across, 2 - 0.706 = 1.294 of air

    def test_rounding_the_shift_is_called_out(self):
        r = run(pipes=6, spacing=2, angle=30, first_mark=20)
        # a quick answer rounds 0.5359 to 1/2: pipe 6 = 20 + 5 x 0.5 = 22.5 against 22.679.
        # 5 x 0.0359 = 0.179 -> 3/16 off. Stepping off 9/16 five times: 5 x 0.0266 = 0.133 -> 1/8 long.
        # (the warning used to read "would puts pipe 6"; the grammar is fixed, the number is not touched)
        self.assertTrue(any("put pipe 6 3/16\" off" in w for w in r.warnings))
        self.assertTrue(any("1/8\" long" in w for w in r.warnings))

    def test_pipes_wider_than_the_spacing_fail(self):
        r = run(pipes=3, spacing=1, angle=30, first_mark=12, trade_size="1", conduit_type="EMT")
        # 1 inch EMT is 1.163 across. 1 - 1.163 = -0.163, so the pipes hit.
        self.assertFalse(r.checks[0].passed)

    def test_missing_first_mark_asks(self):
        with self.assertRaises(ValueError):
            run(pipes=6, spacing=2, angle=30)

    def test_picture_shows_every_mark(self):
        r = run(pipes=6, spacing=2, angle=30, first_mark=20, trade_size="1/2", conduit_type="EMT")
        self.assertTrue(r.figure_svg.startswith("<svg"))
        for m in ('20"', '20-9/16"', '21-1/16"', '21-5/8"', '22-1/8"', '22-11/16"'):
            self.assertIn(m, r.figure_svg)

    def test_offset_rack_second_marks(self):
        r = run(pipes=4, spacing=3, angle=45, first_mark=18, offset_depth=10, trade_size="1", conduit_type="EMT")
        # by hand: shift 3 x tan 22.5 = 3 x 0.41421 = 1.2426. Marks 18, 19.243, 20.485, 21.728
        # -> 18, 19-1/4, 20-1/2, 21-3/4. Distance between bends 10 / sin 45 = 14.142 on every pipe.
        # second marks 32.142, 33.385, 34.627, 35.870 -> 32-1/8, 33-3/8, 34-5/8, 35-7/8.
        self.assertEqual(r.answer["marks"], '18", 19-1/4", 20-1/2", 21-3/4"')
        self.assertEqual(r.answer["second marks"], '32-1/8", 33-3/8", 34-5/8", 35-7/8"')

    def test_ninety_and_concentric(self):
        r = run(pipes=5, spacing=2.5, angle=90, first_mark=24, inner_radius=12)
        # at 90 the shift is the spacing itself: tan 45 = 1, so 2.5 per pipe.
        # concentric radii 12, 14.5, 17, 19.5, 22; pipe 5 developed length 22 x pi / 2 = 34.558.
        self.assertEqual(r.answer["marks"], '24", 26-1/2", 29", 31-1/2", 34"')
        self.assertEqual(r.answer["concentric radii"], '12", 14-1/2", 17", 19-1/2", 22"')
        self.assertTrue(any("34.558" in s.result for s in r.steps))


    def test_misspelled_or_missing_pipe_size_never_passes_clearance(self):
        # By hand. 1-1/4 EMT is 1.510 across (conduit_od_in). On 1-1/2 centers: 1.500 - 1.510 = -0.010. They hit.
        # Shift 1.5 x tan 15 = 1.5 x 0.26795 = 0.4019 -> 3/8. Marks 20, 20.402, 20.804, 21.206
        # -> 20, 20-3/8 (6.43 -> 6/16), 20-13/16 (12.86 -> 13/16), 21-3/16 (3.29 -> 3/16).
        kw = dict(pipes=4, spacing=1.5, angle=30, first_mark=20, conduit_type="EMT")
        r = run(trade_size="1 1/4", **kw)
        self.assertFalse(r.checks[0].passed)
        self.assertEqual(r.answer["marks"], '20", 20-3/8", 20-13/16", 21-3/16"')
        self.assertTrue(r.answer["pipes clear each other"].startswith("NO"))
        self.assertIn("PIPES HIT", r.figure_svg)
        # A size it cannot read is refused. It used to skip the check and draw 1/2 inch.
        for bad in ("1 1/4 inch emt", "7", "1-1/3"):
            with self.assertRaises(ValueError):
                run(trade_size=bad, **kw)
        # 5 inch EMT does not exist in the table: refused, not drawn as something else.
        with self.assertRaises(ValueError):
            run(trade_size="5", **kw)
        # A size with no pipe kind: ask EMT or rigid (rigid 1-1/4 is 1.660 across, fatter).
        with self.assertRaises(ValueError):
            run(pipes=4, spacing=1.5, angle=30, first_mark=20, trade_size="1-1/4")
        # No size at all: the marks still come, but no check is run and none passes.
        r = run(**kw)
        self.assertEqual(r.checks, [])
        self.assertEqual(r.answer["pipes clear each other"], "not checked, no pipe size given")
        self.assertNotIn("PASS", r.figure_svg)
        self.assertIn("NOT checked", r.figure_svg)

    def test_inches_said_his_way_and_slips_refused(self):
        # "1-1/2" reads as 1.5 and "1 ft 8" as 20, so this is the same rack as above, same marks.
        r = run(pipes=4, spacing="1-1/2", angle=30, first_mark="1 ft 8")
        self.assertEqual(r.answer["marks"], '20", 20-3/8", 20-13/16", 21-3/16"')
        # 0.2 inch centers is feet or a typo; 600 inch first mark is 50 feet; 120 degrees is no bend here.
        for bad in (dict(spacing=0.2), dict(first_mark=600), dict(angle=120), dict(pipes=1)):
            kw = dict(pipes=4, spacing=2, angle=30, first_mark=20)
            kw.update(bad)
            with self.assertRaises(ValueError):
                run(**kw)
        with self.assertRaises(ValueError) as cm:
            run(pipes=4, spacing=0.2, angle=30, first_mark=20)
        self.assertIn("feet", str(cm.exception))

    # ---- outside review by GPT-6 Astra, 2026-11-20: one test per finding

    def test_astra_1_coated_pipe_is_not_bare_pipe(self):
        # Astra's job: 3 pipes, 7/8 on center, 30 degrees, 1/2 PVC-coated rigid. It used to PASS on bare 0.840.
        # Shift 0.875 x tan 15 = 0.875 x 0.26795 = 0.2345. Marks 20, 20.234 -> 20-1/4, 20.469 -> 20-1/2.
        # Rounded steps 0.25 and 0.25 are over 0.2345, so after the bend 0.875 x cos 30 + 0.25 x sin 30
        # = 0.7578 + 0.125 = 0.8828, over 0.875: the closest is the spacing, 0.875.
        # Bare 0.840 clears by 0.035. Heavy coat 0.840 + 0.25 = 1.090 does not. MARGINAL, asking for the figure.
        kw = dict(pipes=3, spacing="7/8", angle=30, first_mark=20, trade_size="1/2",
                  conduit_type="PVC-coated galvanized rigid")
        r = run(**kw)
        self.assertEqual(r.checks[0].state, "marginal")
        self.assertIn("pipe_od_in", r.checks[0].detail)
        self.assertTrue(r.answer["pipes clear each other"].startswith("MARGINAL"))
        self.assertIn("MARGINAL", r.figure_svg)
        # Robroy's sheet: 0.920 across. 0.875 - 0.920 = -0.045. They hit.
        r = run(pipe_od_in=0.920, **kw)
        self.assertEqual(r.checks[0].state, "fail")
        # A figure under the bare pipe is a slip: refused.
        with self.assertRaises(ValueError):
            run(pipe_od_in=0.80, **kw)
        # The same coated pipe on 2 inch centers clears even at the heavy end: 2 - 1.090 = 0.91 before rounding.
        r = run(pipes=3, spacing=2, angle=30, first_mark=20, trade_size="1/2", conduit_type="Ocal coated rigid")
        self.assertEqual(r.checks[0].state, "pass")
        # A brand name alone does not say what is under the coating: asked, not guessed.
        with self.assertRaises(ValueError):
            run(pipes=3, spacing=2, angle=30, first_mark=20, trade_size="1/2", conduit_type="Ocal")

    def test_astra_2a_concentric_radius_under_the_minimum_fails(self):
        # 2 inch EMT, inside radius 2, spacing 3: radii 2, 5, 8. The one shot minimum for 2 inch is 9-1/2.
        # 2, 5 and 8 are all under 9-1/2: FAIL on every pipe.
        r = run(pipes=3, spacing=3, angle=90, first_mark=24, trade_size="2", conduit_type="EMT", inner_radius=2)
        rc = [c for c in r.checks if c.name.startswith("Concentric")][0]
        self.assertEqual(rc.state, "fail")
        self.assertIn("pipes 1, 2 and 3", rc.detail)
        self.assertIn("FAIL", r.figure_svg)
        # Inside radius 10: 10, 13, 16. Pipe 1 is over the 9-1/2 one shot minimum and under the 12 for
        # segment bends: MARGINAL. Inside radius 12: every radius at least 12, PASS.
        r = run(pipes=3, spacing=3, angle=90, first_mark=24, trade_size="2", conduit_type="EMT", inner_radius=10)
        self.assertEqual([c for c in r.checks if c.name.startswith("Concentric")][0].state, "marginal")
        r = run(pipes=3, spacing=3, angle=90, first_mark=24, trade_size="2", conduit_type="EMT", inner_radius=12)
        self.assertEqual([c for c in r.checks if c.name.startswith("Concentric")][0].state, "pass")
        # No size: the radius cannot be checked, so MARGINAL, never silent.
        r = run(pipes=5, spacing=2.5, angle=90, first_mark=24, inner_radius=12)
        self.assertEqual(r.checks[0].state, "marginal")

    def test_astra_2b_offset_too_shallow_for_two_bends_fails(self):
        # 1 inch EMT, 45 degrees, 1 inch offset. Two bends at the 5-3/4 minimum radius take
        # 2 x 5.75 x (1 - cos 45) = 11.5 x 0.29289 = 3.368. 1 is under 3.368: FAIL.
        # The angle it suggests has to work on any shoe up to the pack's heavy end, 1.5 x 5.75 = 8.625:
        # at 22-1/2, 2 x 8.625 x (1 - 0.92388) = 1.313, over 1. At 15, 17.25 x (1 - 0.96593) = 0.588, under 1.
        r = run(pipes=3, spacing=2, angle=45, first_mark=20, trade_size="1", conduit_type="EMT", offset_depth=1)
        oc = [c for c in r.checks if c.name.startswith("Offset depth")][0]
        self.assertEqual(oc.state, "fail")
        self.assertIn('3-3/8"', oc.detail)
        self.assertIn("15 degrees", oc.detail)
        self.assertTrue(r.answer["bends fit the minimum radius"].startswith("NO"))
        # The existing offset rack, 10 inches at 45 on 1 inch: over 2 x 8.625 x 0.29289 = 5.052 at the heavy end, PASS.
        r = run(pipes=4, spacing=3, angle=45, first_mark=18, offset_depth=10, trade_size="1", conduit_type="EMT")
        self.assertEqual([c for c in r.checks if c.name.startswith("Offset depth")][0].state, "pass")

    def test_astra_3_imc_is_worked_at_both_ends(self):
        # 2 inch IMC at 2.37 centers, 30 degrees. Rigid's 2.375 is the heavy end: 2.37 - 2.375 = -0.005, hits.
        # Light end 2.375 x 0.96 = 2.280: 2.37 - 2.280 = 0.09, clears. Between: MARGINAL. It used to FAIL.
        kw = dict(pipes=3, spacing=2.37, angle=30, first_mark=20, trade_size="2", conduit_type="intermediate")
        r = run(**kw)
        self.assertEqual(r.checks[0].state, "marginal")
        self.assertTrue(any("Rigid's diameter was used as the heavy end" in s.result for s in r.steps))
        # With the maker's 2.360: shift 2.37 x tan 15 = 0.63505. Marks 20, 20.635 -> 20-5/8, 21.270 -> 21-1/4.
        # Rounded step 0.625 each. After the bend 2.37 x cos 30 + 0.625 x sin 30 = 2.05248 + 0.3125 = 2.36498.
        # 2.36498 - 2.360 = 0.005 of air: PASS.
        r = run(pipe_od_in=2.36, **kw)
        self.assertEqual(r.checks[0].state, "pass")
        # At 2.2 centers it hits even at the light end, 2.2 - 2.280 = -0.08: FAIL.
        kw["spacing"] = 2.2
        self.assertEqual(run(**kw).checks[0].state, "fail")

    def test_astra_4_notes_refused_and_one_pipe_kind_said(self):
        # The mixed rack rode in a note and passed. Notes are refused now, and the answer says what it assumes.
        with self.assertRaises(ValueError):
            run(pipes=4, spacing=2, angle=30, first_mark=20, trade_size="1/2", conduit_type="EMT",
                notes="Only the inside pipe is half inch; the other three are 2 inch rigid.")
        r = run(pipes=4, spacing=2, angle=30, first_mark=20, trade_size="1/2", conduit_type="EMT")
        self.assertIn("same size and kind", r.answer["not checked"])

    def test_astra_5_clearance_judged_on_the_marks_as_rounded(self):
        # 1 inch EMT (1.163) at 1.164 centers, 45 degrees. Shift 1.164 x tan 22.5 = 1.164 x 0.41421 = 0.48215.
        # Marks 20, 20.482 -> 20-1/2, 20.964 -> 20-15/16, 21.446 -> 21-7/16. Pipes 2 to 3 step 0.4375.
        # After the bend: 1.164 x cos 45 + 0.4375 x sin 45 = (1.164 + 0.4375) / 1.41421 = 1.1324, under 1.163.
        # Second marks: between = 20 / sin 45 = 28.2843. Exact 48.2843, 48.7664, 49.2486, 49.7307 round to
        # 48-5/16, 48-3/4, 49-1/4, 49-3/4, so the rounded distances between marks are 28.3125, 28.25, 28.3125,
        # 28.3125. Past the second bend pipes 2 and 3 sit 1.164 + (28.25 - 28.3125) x sin 45 = 1.164 - 0.0442
        # = 1.1198 apart, closer still. It used to PASS. Now MARGINAL, naming the spacing that clears: 1-1/4.
        # At 1.25: shift 0.51777, marks 20, 20-1/2, 21-1/16, 21-9/16; steps 0.5, 0.5625, 0.5.
        # (1.25 + 0.5) / 1.41421 = 1.2374, over 1.163.
        r = run(pipes=4, spacing=1.164, angle=45, first_mark=20, trade_size="1", conduit_type="EMT", offset_depth=20)
        self.assertEqual(r.checks[0].state, "marginal")
        self.assertIn('to 1-1/4" on center', r.checks[0].detail)
        self.assertTrue(any(s.result.startswith("1.1198 in") for s in r.steps))
        self.assertIn("MARGINAL", r.figure_svg)
        r = run(pipes=4, spacing=1.25, angle=45, first_mark=20, trade_size="1", conduit_type="EMT", offset_depth=20)
        self.assertEqual(r.checks[0].state, "pass")

    def test_astra_6_angle_said_with_degrees(self):
        # "30 degrees", "30°", "30 deg" are all 30: same marks as the 30 degree rack, 20 to 21-5/8.
        base = run(pipes=4, spacing=2, angle=30, first_mark=20)
        for said in ("30 degrees", "30°", "30 deg", "30 Degrees"):
            self.assertEqual(run(pipes=4, spacing=2, angle=said, first_mark=20).answer["marks"], base.answer["marks"])
        # 22-1/2 degrees: shift 2 x tan 11.25 = 2 x 0.19891 = 0.3978 -> marks 20, 20-3/8, 20-13/16, 21-3/16.
        r = run(pipes=4, spacing=2, angle="22-1/2 degrees", first_mark=20)
        self.assertEqual(r.answer["marks"], '20", 20-3/8", 20-13/16", 21-3/16"')
        with self.assertRaises(ValueError):
            run(pipes=4, spacing=2, angle="thirty", first_mark=20)
        with self.assertRaises(ValueError):
            run(pipes=4, spacing=2, angle="120 degrees", first_mark=20)

    def test_astra_confirming_read_a_pvc_is_heat_bent(self):
        # Astra's second read: three 2 inch PVC schedule 40, 3 on center, 45 degrees, 6 inch offset. It used to
        # PASS at the 9-1/2 one shot radius: 2 x 9.5 x (1 - cos 45) = 19 x 0.29289 = 5.565, under 6.
        # PVC is heat bent, so the other-bends minimum, 12, governs: 2 x 12 x 0.29289 = 7.029. 6 is under: FAIL.
        kw = dict(pipes=3, spacing=3, angle=45, first_mark=20, trade_size="2", conduit_type="PVC schedule 40")
        oc = [c for c in run(offset_depth=6, **kw).checks if c.name.startswith("Offset depth")][0]
        self.assertEqual(oc.state, "fail")
        self.assertIn('7-1/16"', oc.detail)   # 7.029 rounded up to the tape
        # 7-1/8 is over 7.029: PASS. A shoe radius on PVC is refused: there is no shoe.
        self.assertEqual([c for c in run(offset_depth=7.125, **kw).checks
                          if c.name.startswith("Offset depth")][0].state, "pass")
        with self.assertRaises(ValueError):
            run(offset_depth=8, shoe_radius_in=12, **kw)
        # Concentric PVC at 10 is under 12: FAIL (on metal 10 would be MARGINAL).
        self.assertEqual([c for c in run(inner_radius=10, **kw).checks
                          if c.name.startswith("Concentric")][0].state, "fail")

    def test_astra_confirming_read_b_metal_uses_his_shoe(self):
        # 2 inch EMT, 45 degrees, 6 inch offset. 1 - cos 45 = 0.29289.
        # Code minimum 9.5: 2 x 9.5 x 0.29289 = 5.565, under 6, so it does not FAIL.
        # Heavy end 9.5 x 1.5 = 14.25: 2 x 14.25 x 0.29289 = 8.347, over 6, so it does not PASS. MARGINAL.
        kw = dict(pipes=3, spacing=3, angle=45, first_mark=20, trade_size="2", conduit_type="EMT")
        off = lambda r: [c for c in r.checks if c.name.startswith("Offset depth")][0]
        r = run(offset_depth=6, **kw)
        self.assertEqual(off(r).state, "marginal")
        self.assertIn("shoe_radius_in", off(r).detail)
        # Their shoe 9-1/2: needs 5.565, PASS. Their shoe 11: 2 x 11 x 0.29289 = 6.444, over 6, FAIL.
        self.assertEqual(off(run(offset_depth=6, shoe_radius_in=9.5, **kw)).state, "pass")
        self.assertEqual(off(run(offset_depth=6, shoe_radius_in=11, **kw)).state, "fail")
        # 5-1/2 fails even at the code minimum (5.565): FAIL with no shoe. 8-1/2 is over 8.347: PASS.
        self.assertEqual(off(run(offset_depth=5.5, **kw)).state, "fail")
        self.assertEqual(off(run(offset_depth=8.5, **kw)).state, "pass")
        # A shoe under the code minimum is a misreading: refused.
        with self.assertRaises(ValueError):
            run(offset_depth=6, shoe_radius_in=8, **kw)

    def test_astra_short_check_needed_dimension_rounds_up(self):
        # 2 inch PVC, 45 degrees, 7 inch offset. Needs 2 x 12 x 0.29289 = 7.029; 7.029 x 16 = 112.47, rounded
        # up to 113/16 = 7-1/16. It used to read "a 7 in offset is under the 7 in". FAIL, and the need reads 7-1/16.
        r = run(pipes=3, spacing=3, angle=45, first_mark=20, trade_size="2", conduit_type="PVC schedule 40",
                offset_depth=7)
        oc = [c for c in r.checks if c.name.startswith("Offset depth")][0]
        self.assertEqual(oc.state, "fail")
        self.assertIn('under the 7-1/16" two', oc.detail)
        self.assertIn('7-1/16"', r.answer["bends fit the minimum radius"])


class Chicago(unittest.TestCase):
    """City of Chicago runs (Title 14E). PVC is limited to 352.10 as amended; nothing else here changes."""

    def test_pvc_rack_gets_chicago_limits_and_same_verdict(self):
        # 1/2 PVC schedule 40 (0.840 across) at 2 on center, 30 degrees. Shift 2 x tan 15 = 0.5359:
        # marks 20, 20-9/16, 21-1/16. The same numbers and the same PASS on both runs; Chicago adds the limits.
        kw = dict(pipes=3, spacing=2, angle=30, first_mark=20, trade_size="1/2", conduit_type="PVC schedule 40")
        off = ohmni_calc.run("parallel-rack", kw)
        on = ohmni_calc.run("parallel-rack", dict(kw, jurisdiction="chicago"))
        self.assertEqual(on.answer["marks"], off.answer["marks"])
        self.assertEqual([c.state for c in on.checks], [c.state for c in off.checks])
        self.assertIn("352.10", on.answer["Chicago, PVC"])
        self.assertTrue(any("City of Chicago, PVC" in w for w in on.warnings))
        self.assertIn("chicago_wiring_methods", on.tables_used)
        self.assertFalse(any("Chicago" in k or "Chicago" in v for k, v in off.answer.items()))
        self.assertFalse(any("Chicago" in w for w in off.warnings))

    def test_metal_rack_unchanged_in_chicago(self):
        # 1/2 EMT, and 1/2 PVC-coated rigid (rigid under the coating, not PVC conduit): no Chicago limit.
        # Chapter 9 Table 2 is adopted without change, so a 2 inch EMT 6 inch offset at 45 is MARGINAL on both:
        # 2 x 9.5 x 0.29289 = 5.565 fits, 2 x 14.25 x 0.29289 = 8.347 does not.
        for t in ("EMT", "PVC-coated rigid"):
            kw = dict(pipes=3, spacing=2, angle=30, first_mark=20, trade_size="1/2", conduit_type=t)
            on = ohmni_calc.run("parallel-rack", dict(kw, jurisdiction="chicago"))
            self.assertNotIn("Chicago, PVC", on.answer)
            self.assertIn("without change", on.answer["Chicago"])
        kw = dict(pipes=3, spacing=3, angle=45, first_mark=20, trade_size="2", conduit_type="EMT", offset_depth=6)
        off = ohmni_calc.run("parallel-rack", kw)
        on = ohmni_calc.run("parallel-rack", dict(kw, jurisdiction="chicago"))
        self.assertEqual([c.state for c in on.checks], [c.state for c in off.checks])
        self.assertEqual(on.checks[-1].state, "marginal")


if __name__ == "__main__":
    unittest.main()
