"""The matching-bend contract (contracts/matching-bend.md): its hand cases, its refusals, and the picture.

Every number here was worked by hand from the contract's formulas and the pack's tables, not read off the calculator.
Run: uv run pytest tests/calc_pack
"""
import math
import unittest

import ohmni_calc

BASE = dict(existing_trade_size="3", existing_conduit_type="EMT", existing_centerline_radius_in=15, angle=90,
            new_trade_size="1-1/4", new_conduit_type="EMT", gap_in=1, side="inside", to_existing_start_in=36)


def run(**changes):
    kw = dict(BASE)
    for k, v in changes.items():
        if v is None:
            kw.pop(k, None)
        else:
            kw[k] = v
    return ohmni_calc.run("matching-bend", kw)


def step(r, label):
    return next(s for s in r.steps if s.label == label)


def check(r, name):
    return next(c for c in r.checks if c.name.startswith(name))


class OwnersExample(unittest.TestCase):
    def test_inside_ten_shots(self):
        r = run()
        # s = 3.5/2 + 1 + 1.51/2 = 3.505; R = 15 - 3.505 = 11.495; arc = 11.495 x pi/2 = 18.056
        self.assertEqual(step(r, "Centerline spacing").result, '3.505 in (3-1/2")')
        self.assertEqual(r.answer["new radius"], '11-1/2" centerline (11.495 in)')
        self.assertIn("18.056", step(r, "Arc length at that radius").result)
        # spacing 2 x 11.495 x tan 4.5 = 1.8094; 18.056 / 10 = 1.806, the same sixteenth
        d = 2 * 11.495 * math.tan(math.radians(4.5))
        self.assertAlmostEqual(d, 1.8094, places=4)
        self.assertIn("1.8094", step(r, "Shot spacing, center to center").result)
        self.assertEqual(r.answer["matching bend"], 'Segment-bend it: 10 shots of 9 degrees, 1-13/16" apart, '
                                                    'centerline radius 11-1/2"')
        marks = r.answer["shot marks"].replace(" from the end of the new pipe, each the middle of its shot", "")
        marks = marks.split(", ")
        self.assertEqual(len(marks), 10)
        self.assertEqual(marks[0], '36-7/8"')          # 36 + 0.5 x 1.8094 = 36.905
        self.assertEqual(marks[-1], '53-3/16"')        # 36 + 9.5 x 1.8094 = 53.189
        self.assertEqual(r.answer["end of bend"], '54-1/16" from the end of the new pipe')   # 54.094
        # back of the 90: 36 + 11.495 + 0.755 = 48.250
        self.assertEqual(r.answer["back of the 90 lands at"], '48-1/4" from the end of the new pipe')
        self.assertIn("center-of-bend mark", " ".join(r.warnings))
        self.assertEqual(r.answer["gain"], '4-7/8"')   # 2 x 11.495 - 18.094 = 4.896
        # corners bulge 11.495 x (sec 4.5 - 1) = 0.0356 toward the existing pipe
        self.assertEqual(step(r, "Tightest wall to wall gap through the bend").result, "0.964 in")
        self.assertEqual([c.state for c in r.checks], ["pass", "pass", "pass"])

    def test_outside(self):
        r = run(side="outside")
        self.assertEqual(r.answer["new radius"], '18-1/2" centerline (18.505 in)')
        self.assertIn("29.068", step(r, "Arc length at that radius").result)
        self.assertIn('2-15/16" apart', r.answer["matching bend"])     # 2 x 18.505 x tan 4.5 = 2.9128
        self.assertEqual(r.answer["end of bend"], '65-1/8" from the end of the new pipe')
        self.assertEqual(r.answer["back of the 90 lands at"], '55-1/4" from the end of the new pipe')   # 36 + 19.260
        self.assertEqual(r.answer["pipes clear"], 'yes, 1" all the way around')


class OtherJobs(unittest.TestCase):
    def test_rigid_measured_on_the_back_from_the_leg(self):
        r = run(existing_trade_size="2", existing_conduit_type="rigid", existing_centerline_radius_in=None,
                existing_outside_radius_in="12-1/2", new_trade_size="3/4", gap_in="1/2", side="outside",
                to_existing_start_in=None, to_existing_leg_in=40)
        # R = 12.5 - 1.1875 = 11.3125; start = 40 - 11.3125 + 1.1875 = 29.875; s = 2.1485; R new = 13.461
        self.assertIn("29.875", step(r, "Existing bend's start of bend").result)
        self.assertEqual(r.answer["new radius"], '13-7/16" centerline (13.461 in)')
        self.assertIn('2-1/8" apart', r.answer["matching bend"])
        # back of the 90: 29.875 + 13.461 + 0.461 = 43.797
        self.assertEqual(r.answer["back of the 90 lands at"], '43-13/16" from the end of the new pipe')

    def test_imc_45_inside(self):
        r = run(existing_trade_size="4", existing_conduit_type="IMC", existing_centerline_radius_in=24, angle=45,
                new_trade_size="2", new_conduit_type="IMC", gap_in=2, to_existing_start_in=30)
        self.assertEqual(r.answer["centerline spacing"], '5-7/16" (5.413 in)')
        self.assertIn("5 shots of 9 degrees", r.answer["matching bend"])
        self.assertEqual(r.answer["end of bend"], '44-5/8" from the end of the new pipe')
        self.assertEqual(r.answer["gain"], '3/4"')
        self.assertEqual(step(r, "Tightest wall to wall gap through the bend").result, "1.943 in")
        self.assertIn("conduit_od_imc_pvc_in", r.tables_used)

    def test_offset_inside_works_both_ends_of_the_shoe(self):
        r = run(angle=30, offset_depth_in=12)
        # corner 36 + 15 tan 15 = 40.019; shift 3.505 tan 15 = 0.939; marks 39.080 and 63.080
        self.assertIn('Marks 39-1/16" and 63-1/16"', r.answer["matching offset"])
        self.assertIn("ahead of", r.answer["matching offset"])
        self.assertEqual(r.answer["distance between marks"], '24"')
        self.assertEqual(r.answer["shrink"], '3-3/16"')
        # pinch at the first bend: at 7.25, 3.505 - 4.245 (sec 15 - 1) - 2.505 = 0.850
        self.assertIn("0.850", step(r, "Tightest wall to wall gap through both bends").result)
        self.assertTrue(check(r, "Pipes clear").passed)

    def test_offset_outside_on_a_shoe(self):
        r = run(existing_trade_size="2", existing_centerline_radius_in=9.5, angle=45, offset_depth_in=8,
                new_trade_size="1", side="outside", new_bend_radius_in="5-3/4", to_existing_start_in=24)
        self.assertIn('Marks 29-1/16" and 40-3/8"', r.answer["matching offset"])
        self.assertIn("behind", r.answer["matching offset"])
        # pinch at the second bend: 2.680 - 1.070 (sec 22.5 - 1) - 1.680 = 0.912
        self.assertIn("0.912", step(r, "Tightest wall to wall gap through both bends").result)

    def test_pvc_is_heat_bent_on_a_form(self):
        r = run(existing_conduit_type="PVC schedule 40", existing_centerline_radius_in=24,
                new_conduit_type="PVC schedule 40", new_trade_size="2")
        self.assertEqual(r.answer["matching bend"], 'Heat-bend it on a form cut to a 20-1/16" centerline radius')
        self.assertEqual(r.answer["gain"], '8-5/8"')
        with self.assertRaises(ValueError):
            run(new_conduit_type="PVC schedule 40", new_trade_size="2", shots=10)


class Failures(unittest.TestCase):
    def test_refuses_a_radius_under_the_minimum(self):
        r = run(existing_trade_size="2", existing_centerline_radius_in=9.5, to_existing_start_in=None)
        # s = 2.853, R = 6.646 under 7.25; largest gap 9.5 - 7.25 - 1.0985 - 0.755 = 0.397
        c = check(r, "New bend at least the minimum radius")
        self.assertFalse(c.passed)
        self.assertIn('Close the gap to 3/8"', c.detail)
        self.assertIn('12-3/8"', r.answer["matching bend"])
        self.assertTrue(r.answer["matching bend"].startswith("NO"))
        self.assertIn("FAIL", r.figure_svg)

    def test_outside_refusal_opens_the_gap(self):
        # 4 in EMT (OD 4.500) outside 2 in EMT R 9.5: s = 1.0985 + 1 + 2.25 = 4.3485, R 13.85 under 16.
        # gap that works: 16 - 9.5 - 1.0985 - 2.25 = 3.152, up to 3-3/16
        r = run(existing_trade_size="2", existing_centerline_radius_in=9.5, new_trade_size="4", side="outside")
        self.assertIn('Open the gap to 3-3/16" or more', r.answer["matching bend"])
        self.assertNotIn("run the new pipe on the outside", r.answer["matching bend"])

    def test_under_the_segment_minimum_says_only_a_shoe_makes_it(self):
        # 4 in PVC R 16 (OD 4.500), 2 in EMT inside, 1 in gap: R = 16 - 4.3485 = 11.652, under the 12 in other bends
        r = run(existing_trade_size="4", existing_conduit_type="PVC schedule 40", existing_centerline_radius_in=16,
                new_trade_size="2")
        self.assertIn('Only a one-shot shoe of 11-5/8" makes it', r.answer["matching bend"])
        self.assertNotIn("Segment-bend it", r.answer["matching bend"])
        self.assertNotIn("shot marks", r.answer)

    def test_offset_clearance_only_at_radii_that_fit(self):
        # 2 in EMT outside 3 in EMT R 13, 45 deg 8 deep: two bends fit up to 8 / (2 (1 - cos 45)) = 13.657, not 14.25
        r = run(existing_centerline_radius_in=13, angle=45, offset_depth_in=8, new_trade_size="2", side="outside")
        s = step(r, "Tightest wall to wall gap through both bends")
        self.assertNotIn("14.25", s.substitution)
        self.assertIn("13.657", s.substitution.replace("13.6569", "13.657"))

    def test_marginal_when_only_the_shoe_decides(self):
        r = run(existing_trade_size="2", existing_centerline_radius_in=9.5, new_trade_size="1")
        self.assertEqual(check(r, "Your bender").state, "marginal")
        self.assertTrue(r.answer["matching bend"].startswith("MARGINAL"))
        r2 = run(existing_trade_size="2", existing_centerline_radius_in=9.5, new_trade_size="1",
                 new_bend_radius_in="5-3/4")
        self.assertEqual(check(r2, "Your bender").state, "pass")

    def test_a_tight_shoe_on_the_inside_hits(self):
        r = run(new_bend="shoe", new_bend_radius_in="7-1/4")
        self.assertEqual(r.answer["start mark"], '40-1/4" from the end of the new pipe')
        c = check(r, "Pipes clear")
        self.assertFalse(c.passed)
        self.assertIn('3/4" into each other', c.detail)


class Refusals(unittest.TestCase):
    def test_missing_inputs_are_asked_not_guessed(self):
        for key in ("gap_in", "side", "existing_centerline_radius_in", "new_trade_size", "existing_conduit_type"):
            with self.assertRaises(ValueError) as cm:
                run(**{key: None})
            self.assertIn("Missing input", str(cm.exception), key)

    def test_a_radius_under_the_existing_minimum_is_misread(self):
        with self.assertRaises(ValueError) as cm:
            run(existing_centerline_radius_in=11)
        self.assertIn("existing_inside_radius_in", str(cm.exception))

    def test_coated_pipe_needs_its_diameter(self):
        with self.assertRaises(ValueError):
            run(existing_conduit_type="PVC-coated rigid")
        r = run(existing_conduit_type="PVC-coated rigid", existing_od_in=3.6)
        self.assertEqual(r.answer["centerline spacing"], '3-9/16" (3.555 in)')

    def test_a_typed_diameter_far_off_is_a_different_size(self):
        with self.assertRaises(ValueError):
            run(new_od_in=1.9)

    def test_reads_no_notes(self):
        with self.assertRaises(ValueError):
            run(note="the existing pipe is 4 inch")
        self.assertTrue(ohmni_calc.REGISTRY["matching-bend"]["contract"])

    def test_offsets_refuse_shots_and_concentric(self):
        with self.assertRaises(ValueError):
            run(angle=30, offset_depth_in=12, shots=4)
        with self.assertRaises(ValueError):
            run(angle=30, offset_depth_in=12, new_bend="concentric")
        with self.assertRaises(ValueError):
            run(angle=30, offset_depth_in=1)    # two 15 in bends at 30 take 4.02


class EdgesAndPicture(unittest.TestCase):
    def test_segmented_existing_bend_needs_its_shoe_for_the_start(self):
        # The pipe leaves the straightedge where the first shot begins: shoe x tan 9 before that shot's corner.
        # The whole bend starts 15 x tan 9 before the same corner. With a 13 inch shoe:
        # start = 36 - (15 - 13) x 0.15838 = 35.683
        r = run(side="outside", existing_shots=5, existing_shoe_radius_in=13)
        self.assertIn("5 shots of 18 degrees", r.answer["matching bend"])
        self.assertTrue(r.answer["start mark"].startswith('35-11/16"'))
        self.assertEqual(r.answer["pipes clear"], 'yes, 1" all the way around')
        # Without the shoe the start is 35.683 to 36 (shoe 13 to 15): MARGINAL, marks from the middle, 35.842,
        # and the far leg closes by half the range, 1 - 0.158 = 0.842.
        r = run(side="outside", existing_shots=5)
        self.assertEqual(check(r, "Where the existing bend starts").state, "marginal")
        self.assertIn("existing_shoe_radius_in", check(r, "Where the existing bend starts").detail)
        self.assertIn("to_existing_leg_in", check(r, "Where the existing bend starts").detail)
        self.assertTrue(r.answer["start mark"].startswith('35-13/16"'))
        self.assertEqual(step(r, "Tightest wall to wall gap through the bend").result, "0.842 in")
        with self.assertRaises(ValueError):
            run(side="outside", existing_shots=5, existing_shoe_radius_in=16)    # tighter than its shoe
        with self.assertRaises(ValueError):
            run(existing_shoe_radius_in=13)                                     # smooth bend: no shoe to give

    def test_zero_gap_and_no_reference(self):
        r = run(gap_in=0, to_existing_start_in=None)
        self.assertEqual(r.answer["start mark"], "square across from where the existing bend starts")
        self.assertIn("past the start line", r.answer["end of bend"])

    def test_picture(self):
        r = run()
        svg = r.figure_svg
        self.assertTrue(svg.startswith("<svg"))
        self.assertIn("Matching bend", svg)
        self.assertIn("10 shots of 9 deg", svg)
        self.assertIn("53-3/16", svg)
        self.assertIn("PASS", svg)


if __name__ == "__main__":
    unittest.main()
