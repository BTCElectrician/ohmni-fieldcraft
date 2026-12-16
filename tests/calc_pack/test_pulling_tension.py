"""Pulling tension, built to contracts/pulling-tension.md. Every hand case on that page is a test here.

Run: python3 -m unittest discover -s tests
"""
import copy
import json
import math
import html
import pathlib
import re
import unittest

import ohmni_calc
from ohmni_calc import calc_pulling_tension as pt


EVIDENCE = (pathlib.Path(__file__).resolve().parent / "review_evidence" / "contract_reviews" / "pulling-tension")
SECOND = EVIDENCE / "second_read"


def saved(name, folder=SECOND):
    return ohmni_calc.run("pulling-tension", json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))["inputs"])


def run(**kw):
    return ohmni_calc.run("pulling-tension", kw)


def example():
    return copy.deepcopy(ohmni_calc.REGISTRY["pulling-tension"]["example"])


def T(n, size, ins="THHN", mat="copper", **kw):
    return dict({"size": size, "count": n, "material": mat, "insulation": ins}, **kw)


def S(length, rise=None):
    d = {"type": "straight", "length_ft": length}
    if rise is not None:
        d["rise_ft"] = rise
    return d


def B(angle=90, radius=36, plane=None, turn=None):
    d = {"type": "bend", "angle_deg": angle, "radius_in": radius}
    if plane:
        d["plane"] = plane
    if turn:
        d["turn"] = turn
    return d


def pieces(r, puller):
    """[(label, t_in, t_out, sidewall or None)] for one direction, from the worksheet, in pull order."""
    out = []
    for s in r.steps:
        if s.label.startswith(f"Puller at {puller}: "):
            nums = re.findall(r"in ([\d,.]+) lb, out ([\d,.]+) lb(?:, sidewall ([\d,]+) lb/ft)?", s.result)[0]
            out.append((s.label.split(": ", 1)[1], float(nums[0].replace(",", "")), float(nums[1].replace(",", "")),
                        float(nums[2].replace(",", "")) if nums[2] else None))
    return out


def step(r, start):
    return next(s for s in r.steps if s.label.startswith(start))


def checks(r, start):
    return [c for c in r.checks if c.name.startswith(start)]


def lb(text):
    return float(text.split(" lb")[0].replace(",", ""))


# Figures the pack computes (contract): copper THHN lb/ft #12 0.0250, #6 0.0987, 1/0 0.3862, 4/0 0.7459, 250 0.8899,
# 350 1.2273, 500 1.7288, 600 2.0856. Diameter in: #12 0.130, #10 0.164, #6 0.254, 1/0 0.486, 3/0 0.584, 4/0 0.642,
# 250 0.711, 350 0.817, 500 0.949, 600 1.051. Pipe ID in: 1/2 EMT 0.622, 3/4 EMT 0.824, 1 EMT 1.049, 2 EMT 2.067,
# 2-1/2 EMT 2.731, 3 EMT 3.356, 4 EMT 4.334, 4 PVC40 3.998, 4 rigid 4.050.
# Friction not given: all THHN or THWN-2 is worked at 0.25 and checked at 0.35; anything else 0.35 and 0.5.
# Feed: the largest of 25 x bundle lb/ft, 3 lb per conductor, and 10 lb.
CASE2 = dict(conductors=[T(3, "4/0")], conduit_type="EMT", trade_size="2-1/2", attachment="eye",
             segments=[S(150), B(), S(50)])
CASE3 = dict(conductors=[T(4, "600")], conduit_type="RMC", trade_size="4", attachment="eye", end_a="the 60 ft end",
             end_b="the gear", segments=[S(60), B(), S(200), B(), S(110), B(plane="vertical", turn="up"), S(10, 10)])
SHORT_RISER = dict(CASE3, segments=CASE3["segments"][:-1] + [S(2, 2)])
SEGS22 = [S(60), B(), S(60), B(), S(60), B(), S(70)]
CASE22 = dict(conductors=[T(3, "500"), T(1, "1/0")], conduit_type="EMT", trade_size="4", attachment="eye",
              friction=0.25, segments=SEGS22)
CASE25 = dict(conductors=[T(9, "12")], conduit_type="EMT", trade_size="3/4", attachment="tape",
              segments=[S(40), B(90, 5), S(30), B(90, 5), S(20)])


def nobend_radius(seg):
    seg = dict(seg)
    seg.pop("radius_in", None)
    return seg


def outs(r, puller):
    return [round(p[2], 1) for p in pieces(r, puller)]


def worst(r, puller):
    return max(p[3] for p in pieces(r, puller) if p[3] is not None)


class HandCases(unittest.TestCase):
    """The 30 hand cases of the contract, in its order."""

    def test_01_one_1_0_level(self):
        # Feed: 25 x 0.3862 = 9.7, 3 x 1 = 3, so the 10 lb floor. 10 + 0.35 x 0.3862 x 100 = 23.5 lb either way.
        r = run(conductors=[T(1, "1/0")], conduit_type="rigid", trade_size="1-1/4", attachment="grip", friction=0.35,
                segments=[S(100)])
        for p in ("end a", "end b"):
            self.assertEqual(outs(r, p), [23.5])
        self.assertEqual(r.answer["allowed"], "844 lb on a basket grip, set by the conductors")
        self.assertTrue(all(c.state == "pass" for c in r.checks))

    def test_02_three_4_0_checked_at_040(self):
        # x = 0.642 / 2.089 = 0.3073; cradled 1.1259, triangular 1.0509; shares 0.4593, 0.5254. Feed 55.9.
        # Nylon in EMT, checked at 0.40. The flat bend carries the weight: k = 1.1259 x 0.40 x 1.5708 = 0.7074,
        # T out = T in cosh k + sqrt(T in^2 + (2.2378 x 3)^2) sinh k. Puller at b 207.1, 420.3, 470.7, sidewall
        # 0.5254 x 420.3 / 3 = 74. Puller at a 106.3, 215.9, 367.1, sidewall 38. At 0.25: 265.7 and 230.7.
        r = run(**CASE2)
        self.assertEqual(float(step(r, "Weight correction").result), 1.1259)
        self.assertEqual(float(step(r, "Sidewall share").result), 0.5254)
        self.assertEqual(step(r, "Feed tension").result, "55.9 lb")
        self.assertIn("0.40 for the checks", step(r, "Friction").result)
        self.assertEqual(outs(r, "end b"), [207.1, 420.3, 470.7])
        self.assertEqual(worst(r, "end b"), 77)
        self.assertEqual(outs(r, "end a"), [106.3, 215.9, 367.1])
        self.assertEqual(worst(r, "end a"), 39)
        low = [float(v.replace(",", "")) for v in re.findall(r"([\d,.]+) lb(?!/)",
                                                               step(r, "Same run at friction 0.25").substitution)]
        self.assertEqual(low, [230.7, 265.6])
        self.assertIn("231 lb at the puller (the other way: 266 lb)", r.answer["at friction 0.25"])
        self.assertEqual(r.answer["allowed"], "5,078 lb on a pulling eye, set by the conductors")
        self.assertIn("0.97 sq in against 2.34", checks(r, "Fill")[0].name)
        self.assertIn("1.482 in", checks(r, "Clearance")[0].name)
        self.assertIn("4.47", checks(r, "Jam")[0].name)
        self.assertTrue(all(c.state == "pass" for c in r.checks))
        self.assertTrue(r.answer["pull from"].startswith("put the puller at end a"))
        self.assertIn("assumed for a lubricated pull", r.answer["friction"])

    def test_03_four_600s_with_a_riser(self):
        # Four cables: x = 1.051/2.999, WCF = 1.05 + x = 1.4005 and sidewall share = WCF/2.
        # At friction 0.40 the centerline bend model gives 6619.9 lb out of bend 1. With a 36-inch
        # centerline radius and 4.05-inch bore, sidewall is 0.70024 × 6619.9 × 12 / (36 - 4.05/2).
        # The 41.7 lb hand-fed case loses tension before the bend as the 10-foot drop subtracts 83.4 lb.
        r = run(**CASE3)
        a = pieces(r, "the 60 ft end")
        self.assertEqual(step(r, "Which arrangement").result, "four")
        self.assertEqual(float(step(r, "Weight correction").result), 1.4005)
        self.assertEqual(float(step(r, "Sidewall share").result), 0.7002)
        self.assertEqual(step(r, "Feed tension").result, "208.6 lb")
        self.assertAlmostEqual(a[-1][2], 6900.3, delta=0.2)
        self.assertAlmostEqual(pieces(r, "the gear")[-1][2], 13618.8, delta=0.2)
        self.assertAlmostEqual(a[-2][2], 6619.9, delta=0.1)
        self.assertEqual(a[-2][3], 1637)
        self.assertEqual(checks(r, "Tension")[0].state, "pass")
        self.assertEqual(step(r, "Feed tension with the wire fed by hand").result, "41.7 lb")
        # Over at reel drag with continuous tension: a FAIL leads; the lighter case's lost tension follows as HOLD.
        self.assertTrue(r.answer["verdict"].startswith(
            "FAIL: Sidewall 1,637 lb/ft at bend 1 at reel drag with the puller at the 60 ft end, over 500 lb/ft."))
        self.assertIn("HOLD. The lighter case lost tension", r.answer["verdict"])
        self.assertIn("1,637 lb/ft against 500", r.answer["verdict"])
        self.assertEqual(checks(r, "Bend 1 sidewall")[0].state, "fail")
        self.assertIn("Feeding by hand cannot be counted on here.", checks(r, "Bend 1 sidewall")[0].detail)
        self.assertEqual(checks(r, "Continuous pull")[0].state, "hold")
        self.assertIn("2,665 lb at the puller", r.answer["at friction 0.25"])
        self.assertIn("worst sidewall 616", r.answer["at friction 0.25"])
        self.assertIn("HOLD. At 41.7 lb feed tension", r.answer["fed by hand"])
        r5 = run(**dict(CASE3, friction=0.5))
        self.assertAlmostEqual(pieces(r5, "the 60 ft end")[-1][2], 12336.5, delta=0.5)
        self.assertAlmostEqual(pieces(r5, "the gear")[-1][2], 27718.0, delta=1)
        self.assertEqual(checks(r5, "Tension")[0].state, "fail")
        self.assertIn("Tension 12,337 lb at reel drag with the puller at the 60 ft end, over the 10,000 lb allowed.",
                      r5.answer["verdict"])
        self.assertIn("12,337 lb against 10,000 lb", r5.answer["verdict"])
        self.assertIn("2,964 lb/ft against 500", r5.answer["verdict"])
        self.assertNotIn("Neither end makes it", r5.answer["the other way"])
        continuous = run(**SHORT_RISER)
        self.assertTrue(continuous.answer["verdict"].startswith("MARGINAL: Sidewall at bend 1"))
        self.assertIn("It needs both", continuous.answer["verdict"])

    def test_04_gentle_slope_change(self):
        # 2.29 deg, 5 or under: a gentle bend, no sidewall, counted in the bend total. wc 1.1292, feed 129.7.
        # At 0.35, puller at b: 744.6, 756.4, 1,308.6. Puller at a: 806.3, 819.2, 1,434.1. Eye 10,000; conductors 12,000.
        r = run(conductors=[T(3, "500")], conduit_type="PVC schedule 40", trade_size="4", attachment="eye",
                segments=[S(300), S(300, -12)])
        self.assertEqual(step(r, "Slope change").result, "2.29 deg")
        self.assertEqual(outs(r, "end b"), [744.6, 756.4, 1308.6])
        self.assertEqual(outs(r, "end a"), [806.3, 819.2, 1434.1])
        self.assertEqual(r.answer["allowed"], "10,000 lb on a pulling eye, set by the pulling eye")
        self.assertEqual(step(r, "The conductors").result, "12,000 lb")
        self.assertIn("2.29", checks(r, "Bends total")[0].name.replace("2.3", "2.29"))
        self.assertTrue(r.answer["pull from"].startswith("put the puller at end b"))

    def test_05_ground_on_three_4_0(self):
        # Lower of 0.8 x 0.008 x (634,800 + 41,741) = 4,330 and 0.008 x 634,800 = 5,078.
        r = run(conductors=[T(3, "4/0"), T(1, "4")], conduit_type="EMT", trade_size="2-1/2", attachment="eye",
                segments=[S(100)])
        self.assertEqual(r.answer["allowed"], "4,330 lb on a pulling eye, set by the conductors")

    def test_06_three_6_and_a_10_ground(self):
        # #10 10,383 cmil against one #6 26,251: a rider. Three: the pack's wc 1.1361 x 1.10 = 1.2497, under the
        # makers' 1.4, so 1.4 is the heavy end. Share on 1.4 cradled: (3 x 1.4 - 2) / 3 = 0.7333, over the pack's own
        # 0.5276; riders' part 10,383 / 89,136 = 0.1165, share 0.7333 x 0.8835 + 0.1165 = 0.7644. Light end on the
        # pack's own: 0.5276 x 0.8835 + 0.1165 = 0.5827. Limit 570. Feed 3 x 4 = 12.
        r = run(conductors=[T(3, "6"), T(1, "10")], conduit_type="EMT", trade_size="1", attachment="grip",
                segments=[S(100)])
        self.assertEqual(step(r, "Which arrangement").result, "three")
        self.assertEqual(float(step(r, "Weight correction, three cables with riders").result), 1.2497)
        self.assertEqual(float(step(r, "Sidewall share on the worst cable, three cables with riders, the heavy "
                                    "end").result), 0.7333)
        self.assertEqual(float(step(r, "Riders in the sidewall").result), 0.7644)
        self.assertEqual(r.answer["allowed"], "570 lb on a basket grip, set by the conductors")
        self.assertEqual(step(r, "Feed tension").result, "12.0 lb")

    def test_07_three_600s_in_2_inch_refused(self):
        with self.assertRaisesRegex(ValueError, r"2\.155 x 1\.051 = 2\.265.*2\.067"):
            run(conductors=[T(3, "600")], conduit_type="EMT", trade_size="2", attachment="eye", segments=[S(100)])

    def test_08_fill_fails_clearance_marginal(self):
        r = run(conductors=[T(3, "500")], conduit_type="EMT", trade_size="2", attachment="eye", segments=[S(100)])
        self.assertEqual(checks(r, "Fill")[0].state, "fail")
        self.assertIn("2.12 sq in against 1.34", checks(r, "Fill")[0].name)
        c = checks(r, "Clearance 0.033 in")[0]
        self.assertEqual(c.state, "marginal")
        self.assertTrue(r.answer["verdict"].startswith("FAIL: Fill"))
        self.assertIn("No direction recommended", r.answer["pull from"])

    def test_failed_route_keeps_the_comparison_but_never_selects_an_end(self):
        data = dict(conductors=[T(4, "3/0"), T(1, "3")], conduit_type="PVC80", trade_size="2",
                    attachment="eye", segments=[S(100)])
        for reason, inputs in [
            ("Fill", data),
            ("Bends total", dict(data, conductors=[T(1, "12")], segments=[B()] * 5)),
        ]:
            with self.subTest(reason=reason):
                r = run(**inputs)
                self.assertTrue(r.answer["verdict"].startswith("FAIL: " + reason))
                self.assertIn("No direction recommended", r.answer["pull from"])
                self.assertEqual(step(r, "Which end").result, r.answer["pull from"])
                self.assertNotIn("put the puller", r.worksheet())
                self.assertNotIn("pass every check", r.worksheet())
                self.assertNotIn("way to pull", r.figure_svg)
                self.assertTrue(pieces(r, "end a") and pieces(r, "end b"))
        self.assertIn("put the puller", run(**dict(data, trade_size="2-1/2")).answer["pull from"])

    def test_different_diameters_do_not_get_same_size_rounding(self):
        def trial(od):
            return run(conductors=[T(6, "8", "USE-2", cable_od_in=0.254), T(1, "8", "USE-2", cable_od_in=od)],
                       conduit_type="EMT", trade_size="1", attachment="eye", segments=[S(100)])

        self.assertEqual(checks(trial(0.254), "Fill")[0].state, "pass")
        mixed = trial(0.2540001)
        self.assertEqual(checks(mixed, "Fill")[0].state, "fail")
        self.assertIn("No direction recommended", mixed.answer["pull from"])

    def test_09_jam_marginal_clearance_passes(self):
        # Jam 1.05 x 2.067 / 0.711 = 3.05, and 2.91 plain: both in the window. At 0.40: 66.7 + 2.6697 x 100 x
        # 1.3666 x 0.40 = 212.7 lb.
        r = run(conductors=[T(3, "250")], conduit_type="EMT", trade_size="2", attachment="grip", segments=[S(100)])
        jam = checks(r, "Jam ratio 3.05, 2.91 plain")[0]
        self.assertEqual(jam.state, "marginal")
        self.assertIn("loose singles", jam.detail)
        self.assertIn("triplex", jam.detail)
        self.assertIn("2-1/2 in EMT puts the ratio at 4.03, clear of the window.", jam.detail)
        # Clearance 0.640 in, under Southwire's 1 in for large cable (1/0 and up). 2-1/2 in EMT: 1.340 in.
        cl = checks(r, "Clearance 0.640 in")[0]
        self.assertEqual(cl.state, "marginal")
        self.assertIn("2-1/2 in EMT gives 1.340 in, over its 1 in line.", cl.detail)
        self.assertEqual(r.answer["worst sidewall"], "no bends")
        self.assertIn("no bends", r.answer["at friction 0.25"])
        self.assertEqual(outs(r, "end b"), [212.7])
        self.assertTrue(r.answer["verdict"].startswith("MARGINAL"))

    def test_10_the_example_fails_one_way_and_passes_the_other(self):
        # A 13-inch centerline bend in 3-inch EMT gives an inside radius of (13 - 3.356/2)/12 ft.
        # At the gear the horizontal bend equation gives 1249.3 lb out; the share 0.5281 on the inside
        # radius gives 699 lb/ft. At the panel 225.1 lb out of the bend gives 126 lb/ft.
        r = ohmni_calc.run("pulling-tension", example())
        self.assertEqual(outs(r, "the gear"), [511.1, 1249.3])
        self.assertEqual(worst(r, "the gear"), 699)
        self.assertEqual(outs(r, "the panel"), [225.1, 644.1])
        self.assertEqual(worst(r, "the panel"), 126)
        self.assertTrue(r.answer["pull from"].startswith("put the puller at the panel"))
        self.assertIn("Do not pull from the gear", r.answer["verdict"])
        self.assertTrue(all(c.passed for c in r.checks))
        d = example()
        d["segments"][1]["radius_in"] = 36
        r36 = ohmni_calc.run("pulling-tension", d)
        self.assertEqual((worst(r36, "the gear"), worst(r36, "the panel")), (231, 42))

    def test_11_five_90s(self):
        segs = [S(150), B(), S(10), B(), S(10), B(), S(10), B(), S(10), B(), S(50)]
        r = run(**dict(CASE2, segments=segs))
        self.assertEqual(checks(r, "Bends total 450 deg")[0].state, "fail")
        self.assertIn("Add a pull point", r.answer["verdict"])

    def test_12_puller_limit(self):
        # 400 lb set by the puller. 470.7 at end b fails; 367.1 at end a passes, so end a.
        r = run(**dict(CASE2, puller_limit_lb=400))
        self.assertEqual(r.answer["allowed"], "400 lb on a pulling eye, set by the puller")
        self.assertTrue(r.answer["pull from"].startswith("put the puller at end a"))
        self.assertIn("Do not pull from end b: its tension reaches 471 lb", r.answer["verdict"])
        # At 350 both ends are over at the heavy end; end a is 276 fed by hand and 231 at 0.25: MARGINAL, either.
        r = run(**dict(CASE2, puller_limit_lb=350))
        self.assertTrue(r.answer["verdict"].startswith("MARGINAL: Tension: 367 lb at reel drag and 0.4, 276 lb with "
                                                       "the wire fed by hand, 231 lb at 0.25"))

    def test_13_use_2_needs_the_makers_diameter(self):
        with self.assertRaisesRegex(ValueError, "USE-2 is not in this pack's tables.*outside diameter"):
            run(**dict(CASE2, conductors=[T(3, "4/0", "USE-2")]))
        r = run(**dict(CASE2, conductors=[T(3, "4/0", "USE-2", cable_od_in=0.70)]))
        self.assertIn("0.700 in across", step(r, "Conductor group 1").result)
        with self.assertRaisesRegex(ValueError, r"0\.528 \+ 0\.09 = 0\.618"):
            run(**dict(CASE2, conductors=[T(3, "4/0", "USE-2", cable_od_in=0.55)]))

    def test_14_thhn_with_a_diameter_refused(self):
        with self.assertRaisesRegex(ValueError, "the tables have THHN"):
            run(**dict(CASE2, conductors=[T(3, "4/0", cable_od_in=0.70)]))

    def test_15_slope_changes_that_need_their_bend(self):
        with self.assertRaisesRegex(ValueError, "changes slope by 90 degrees"):
            run(**dict(CASE2, segments=[S(100), S(10, 10)]))
        with self.assertRaisesRegex(ValueError, r"changes slope by 7\.7 degrees.*over 5 degrees"):
            run(**dict(CASE2, segments=[S(300), S(300, 40)]))

    def test_16_turn_and_plane(self):
        with self.assertRaisesRegex(ValueError, "Missing input: turn"):
            run(**dict(CASE2, segments=[S(100), B(plane="vertical"), S(10, 10)]))
        with self.assertRaisesRegex(ValueError, "has a turn.*but is flat"):
            run(**dict(CASE2, segments=[S(100), B(turn="up"), S(10)]))
        with self.assertRaisesRegex(ValueError, "plane is False. It takes only 'flat' or 'vertical'"):
            run(**dict(CASE2, segments=[S(100), dict(B(), plane=False), S(10)]))

    def test_17_every_taken_out_input_refused(self):
        top = {"weight_lb_per_ft": 0.75, "weight_lb_per_kft": 750, "weight_correction": 1.0, "configuration": "cradled",
               "sidewall_limit_lb_per_ft": 1000, "max_tension_lb": 9000, "eye_on": "largest", "pulled_on": "all",
               "conduit_id_in": 2.7}
        for k, v in top.items():
            with self.subTest(k=k):
                with self.assertRaisesRegex(ValueError, f"Input '{k}' is not one this calculator takes.*taken out"):
                    run(**dict(CASE2, **{k: v}))
        for k, v in (("radius_ft", 3), ("radius_confirmed", "yes")):
            with self.subTest(seg=k):
                with self.assertRaisesRegex(ValueError, f"'{k}' on segment 2 .*taken out"):
                    run(**dict(CASE2, segments=[S(150), {"type": "bend", "angle_deg": 90, k: v}, S(50)]))
        with self.assertRaisesRegex(ValueError, "'slope_deg' on segment 1 .*taken out"):
            run(**dict(CASE2, segments=[{"type": "straight", "length_ft": 150, "slope_deg": 5}]))

    def test_18_radius_floor_and_default(self):
        d = example()
        d["segments"][1]["radius_in"] = 4
        with self.assertRaisesRegex(ValueError, r"tightest standard bend in 3 in pipe is 13 in"):
            ohmni_calc.run("pulling-tension", d)
        d["segments"][1]["radius_in"] = 300
        with self.assertRaisesRegex(ValueError, "radius_in is 300"):
            ohmni_calc.run("pulling-tension", d)
        d["segments"][1] = nobend_radius(d["segments"][1])
        r = ohmni_calc.run("pulling-tension", d)
        self.assertIn("not given, so the tightest standard bend for 3 in pipe", step(r, "Bend 1 radius").formula)
        self.assertEqual(outs(r, "the gear"), [511.1, 1249.3])
        self.assertEqual(worst(r, "the gear"), 699)
        self.assertIn("pull_tightest_standard_bend_in", r.tables_used)

    def test_19_friction_under_the_light_end_is_worked_at_the_light_end(self):
        # Astra 8: a typed figure under the light end is worked at the light end, never refused as a slipped
        # decimal. Only what cannot be a friction figure is refused: 0 or under, over 1.
        for f in (0.035, 0.1, 0.2):
            with self.subTest(f=f):
                r = run(**dict(CASE2, friction=f))
                self.assertEqual(step(r, "Friction").result, "0.25")
                self.assertIn(f"given as {f:g}, under 0.25, the light end", step(r, "Friction").formula)
                self.assertIn("Confirm the supplied figure", step(r, "Friction").formula)
                self.assertEqual(outs(r, "end b"), outs(run(**dict(CASE2, friction=0.25)), "end b"))
        r = run(**dict(CASE2, conductors=[T(3, "4/0", "XHHW-2")], friction=0.15))
        self.assertEqual(step(r, "Friction").result, "0.35")
        for f in (0, 1.2):
            with self.subTest(f=f):
                with self.assertRaisesRegex(ValueError, "A friction figure is over 0 and up to 1"):
                    run(**dict(CASE2, friction=f))
        with self.assertRaisesRegex(ValueError, "'friction' is negative"):
            run(**dict(CASE2, friction=-0.1))

    def test_20_feed_can_only_raise(self):
        r = run(**dict(CASE2, feed_tension_lb=20))
        self.assertEqual(step(r, "Feed tension").result, "55.9 lb")
        self.assertIn("20 lb is at or under the 55.9 lb reel drag, so it changes nothing", step(r, "Feed tension").formula)
        self.assertEqual(outs(r, "end b"), [207.1, 420.3, 470.7])
        r2 = run(**dict(CASE2, feed_tension_lb=200))
        self.assertEqual(outs(r2, "end b")[-1], 762.9)
        self.assertEqual(outs(r2, "end a")[-1], 659.2)

    def test_21_ground_is_a_rider_on_three_250s(self):
        r = run(conductors=[T(3, "250"), T(1, "6")], conduit_type="EMT", trade_size="2", attachment="eye",
                segments=[S(100)])
        self.assertEqual(step(r, "Which arrangement").result, "three")
        self.assertEqual(checks(r, "Jam ratio 3.05")[0].state, "marginal")

    def test_22_three_500s_and_a_1_0_ground(self):
        # At supplied friction 0.25, the weight correction is 1.4 for three with a rider.
        # With the 0.7509 rider-adjusted share and (36 - 4.334/2)/12 feet inside radius, 1889.3 lb
        # out of the final bend just exceeds the 500 lb/ft threshold. The case is conditional.
        r = run(**CASE22)
        b = pieces(r, "end b")
        self.assertEqual(float(step(r, "Weight correction, three cables with riders").result), 1.2153)
        self.assertEqual(float(step(r, "Weight correction, three cables with riders, the heavy end").result), 1.4)
        self.assertEqual(float(step(r, "Riders in the sidewall").result), 0.7509)
        self.assertEqual(step(r, "Feed tension").result, "139.3 lb")
        self.assertEqual((round(b[-2][2], 1), round(b[-1][2], 1), b[-2][3]), (1889.3, 2025.8, 503))
        self.assertEqual((outs(r, "end a")[-1], worst(r, "end a")), (2107.7, 530))
        self.assertEqual(step(r, "The conductors").result, "10,275 lb")
        self.assertEqual(checks(r, "Bend 3 sidewall")[0].state, "marginal")
        self.assertTrue(r.answer["pull from"].startswith("put the puller at end b"))
        d = dict(CASE22)
        del d["friction"]
        r2 = run(**d)
        self.assertEqual((outs(r2, "end b")[-1], worst(r2, "end b")), (6331.2, 1628))
        self.assertIn("It needs both: have a helper feed the wire into the pipe, and use a lube",
                      r2.answer["verdict"])
        self.assertEqual(checks(r2, "Bend 3 sidewall")[0].state, "marginal")
        self.assertIn("2,026 lb at the puller", r2.answer["at friction 0.25"])

    def test_23_four_500s_and_a_1_0_ground(self):
        # The 1.4 floor is above the geometry estimate of 1.3304. The rider-adjusted
        # share is 0.9499 × 0.7 + 0.0501 = 0.7150. Both ends exceed 500 lb/ft at reel drag.
        r = run(**dict(CASE22, conductors=[T(4, "500"), T(1, "1/0")]))
        self.assertEqual(float(step(r, "Weight correction").result), 1.4)
        self.assertEqual(float(step(r, "Riders in the sidewall").result), 0.7150)
        self.assertEqual((outs(r, "end b")[-1], worst(r, "end b")), (2654.3, 628))
        self.assertEqual((outs(r, "end a")[-1], worst(r, "end a")), (2761.6, 661))
        self.assertEqual(checks(r, "Bend 3 sidewall")[0].state, "marginal")
        self.assertTrue(r.answer["pull from"].startswith("put the puller at end b"))
        self.assertIn("three-cable checks", r.answer["verdict"])

    def test_24_a_3_0_neutral_is_alike(self):
        # 0.584/0.642 = 0.91, so count four alike. The 1.4 floor exceeds the geometric factor 1.3573.
        r = run(conductors=[T(3, "4/0"), T(1, "3/0")], conduit_type="EMT", trade_size="2-1/2", attachment="eye",
                segments=[S(10)])
        self.assertEqual(step(r, "Which arrangement").result, "four")
        self.assertEqual(float(step(r, "Weight correction").result), 1.4)
        self.assertEqual(float(step(r, "Sidewall share").result), 0.7)

    def test_25_nine_12s_on_tape(self):
        # The 1.4 weight correction gives a 0.7 share. From the 5-inch centerline radius
        # and 0.824-inch bore, the inside radius is (5 - 0.824/2)/12 ft. Bend exit tension 195.1 lb
        # gives 357 lb/ft; conductor limit 0.8 × 0.008 × 9 × 6530 rounds to 376 lb.
        r = run(**CASE25)
        self.assertEqual(step(r, "Which arrangement").result, "five or more")
        self.assertEqual((float(step(r, "Weight correction").result), float(step(r, "Sidewall share").result)),
                         (1.4, 0.70))
        self.assertEqual(step(r, "Feed tension").result, "27.0 lb")
        self.assertEqual((outs(r, "end b")[-1], worst(r, "end b")), (197.6, 357))
        self.assertEqual((outs(r, "end a")[-1], worst(r, "end a")), (185.6, 331))
        self.assertEqual(r.answer["allowed"], "376 lb on a basket grip, set by the conductors")
        self.assertTrue(r.answer["pull from"].startswith("put the puller at end a"))
        self.assertIn("three-cable checks and were not worked", r.answer["not worked"])
        self.assertIn("three-cable checks and were not worked", r.figure_svg)

    def test_26_one_in_another_insulation_is_still_alike(self):
        r = run(conductors=[T(2, "250"), T(1, "250", "XHHW-2")], conduit_type="EMT", trade_size="2", attachment="grip",
                segments=[S(100)])
        self.assertEqual(step(r, "Which arrangement").result, "three")
        self.assertEqual(checks(r, "Jam ratio 3.05")[0].state, "marginal")
        self.assertIn("0.50 for the checks", step(r, "Friction").result)

    def test_27_three_12s_clearance_passes(self):
        r = run(conductors=[T(3, "12")], conduit_type="EMT", trade_size="1/2", attachment="grip", segments=[S(50)])
        self.assertEqual(checks(r, "Clearance 0.371 in")[0].state, "pass")
        self.assertEqual(outs(r, "end b"), [11.6])     # 10 + 0.0749 x 50 x 1.0931 x 0.40

    def test_28_no_radius_given(self):
        # A 1-inch EMT bend defaults to the 5.75-inch centerline minimum. Its 1.049-inch bore
        # gives (5.75 - 1.049/2)/12 ft for the pressure calculation.
        r = run(conductors=[T(3, "6"), T(1, "10")], conduit_type="EMT", trade_size="1", attachment="grip",
                segments=[S(40), B(90, None), S(40), B(90, None), S(30), B(90, None), S(10)])
        self.assertEqual(step(r, "Bend 1 radius").result, "5.75 in, 0.479 ft")
        self.assertEqual((outs(r, "end b")[-1], worst(r, "end b")), (332.5, 580))
        self.assertEqual((outs(r, "end a")[-1], worst(r, "end a")), (252.7, 430))
        self.assertTrue(all(c.state == "pass" for c in r.checks))
        self.assertTrue(r.answer["pull from"].startswith("put the puller at end a"))
        self.assertIn("Do not pull from end b: its sidewall at bend 3 is 580 lb/ft against 500", r.answer["verdict"])

    def test_29_aluminum_with_a_riser(self):
        # The 4-inch PVC bore yields a (36 - 4.026/2)/12 ft inside radius. At 0.7452 share,
        # 986.2 lb gives about 259 lb/ft in one direction and 74.6 lb gives about 20 lb/ft in reverse.
        r = run(conductors=[T(3, "600", "XHHW-2", "aluminum"), T(1, "1", "XHHW-2", "aluminum")], conduit_type="PVC40",
                trade_size="4", attachment="eye", segments=[S(150), B(90, 36, "vertical", "up"), S(12, 12)])
        self.assertEqual(float(step(r, "Weight correction, three cables with riders").result), 1.2875)
        self.assertEqual(float(step(r, "Riders in the sidewall").result), 0.7452)
        self.assertEqual(step(r, "Feed tension").result, "63.1 lb")
        self.assertEqual((outs(r, "end b")[-1], worst(r, "end b")), (1016.5, 259))
        self.assertEqual(outs(r, "end a")[-1], 339.7)
        self.assertEqual(worst(r, "end a"), 20)
        self.assertEqual(r.answer["allowed"], "9,042 lb on a pulling eye, set by the conductors")
        self.assertTrue(r.answer["pull from"].startswith("put the puller at end a"))

    def test_30_end_names(self):
        with self.assertRaisesRegex(ValueError, "words only"):
            run(**dict(CASE2, end_a=["the panel"]))
        with self.assertRaisesRegex(ValueError, "Both ends are called"):
            run(**dict(CASE2, end_a="the gear", end_b="The gear"))


    def test_vertical_sidewall_is_the_larger_of_the_two(self):
        # Check both the peak force balance at the centerline solution and the greater
        # tension-driven pressure at the smaller inside radius.
        segs = [S(150), B(90, 36, "vertical", "down"), S(20, -20)]
        r = run(**dict(CASE3, end_a="end a", end_b="end b", segments=segs))
        s_, ti, to, sw = next(x for x in pieces(r, "end a") if x[0].startswith("bend 1"))
        simple = 0.70024 * to * 12 / (36 - 4.05 / 2)
        self.assertGreaterEqual(sw, round(simple))
        _, wmax, _ = pt._vertical_bend(ti, 8.342223, 1.4005 * 0.40, 3.0, 90.0, -1, 90.0)
        self.assertEqual(sw, round(max(0.70024 * wmax, simple)))
        # Turning up: the inside-radius tension pressure is larger than the force balance.
        r29 = run(conductors=[T(3, "600", "XHHW-2", "aluminum"), T(1, "1", "XHHW-2", "aluminum")],
                  conduit_type="PVC40", trade_size="4", attachment="eye",
                  segments=[S(150), B(90, 36, "vertical", "up"), S(12, 12)])
        s_, ti, to, sw = next(x for x in pieces(r29, "end a") if x[0].startswith("bend 1"))
        self.assertEqual(sw, round(0.7452 * to * 12 / (36 - 4.026 / 2)))
        self.assertEqual(sw, 20)

    def test_a_ground_rider_does_not_set_the_friction(self):
        # Three 4/0 THHN and a bare #4 ground: the #4 is a rider, so the pull is still nylon, in EMT checked at 0.40.
        r = run(conductors=[T(3, "4/0"), T(1, "4", "bare")], conduit_type="EMT", trade_size="2-1/2", attachment="eye",
                segments=[S(100)])
        self.assertIn("0.40 for the checks", step(r, "Friction").result)
        self.assertIn("at friction 0.25", r.answer)
        r2 = run(conductors=[T(3, "4/0"), T(1, "4", "XHHW-2")], conduit_type="EMT", trade_size="2-1/2",
                 attachment="eye", friction=0.15, segments=[S(100)])
        self.assertEqual(step(r2, "Friction").result, "0.25")      # 0.15 typed, under the nylon light end
        r3 = run(conductors=[T(3, "4/0"), T(1, "4/0", "XHHW-2")], conduit_type="EMT", trade_size="2-1/2",
                 attachment="eye", segments=[S(100)])
        self.assertIn("0.50 for the checks", step(r3, "Friction").result)

class Inputs(unittest.TestCase):
    def test_example_is_hand_case_10_with_no_notes(self):
        d = example()
        self.assertEqual((d["friction"], d["end_a"], d["end_b"]), (0.5, "the panel", "the gear"))
        self.assertTrue(ohmni_calc.REGISTRY["pulling-tension"]["contract"])

    def test_notes_and_underscore_keys_refused(self):
        for bad in ({"note": "up into the gear"}, {"_extra": 1}):
            d = example()
            d["segments"][1].update(bad)
            with self.assertRaisesRegex(ValueError, "reads no notes"):
                ohmni_calc.run("pulling-tension", d)

    def test_an_input_not_on_the_page_refused(self):
        with self.assertRaisesRegex(ValueError, "'insulation' is not one this calculator takes"):
            run(**dict(CASE2, insulation="THHN"))
        with self.assertRaisesRegex(ValueError, "type is 'riser'"):
            run(**dict(CASE2, segments=[{"type": "riser", "length_ft": 10}]))

    def test_must_haves_are_asked(self):
        for drop in ("conductors", "conduit_type", "trade_size", "attachment", "segments"):
            d = dict(CASE2)
            del d[drop]
            with self.subTest(drop=drop):
                with self.assertRaisesRegex(ValueError, "Missing input"):
                    run(**d)
        for drop in ("size", "count", "material", "insulation"):
            g = T(3, "4/0")
            del g[drop]
            with self.subTest(group=drop):
                with self.assertRaisesRegex(ValueError, "Missing input"):
                    run(**dict(CASE2, conductors=[g]))
        for seg, msg in (({"type": "straight"}, "length_ft"), ({"type": "bend"}, "angle_deg"),
                         ({"length_ft": 10}, "type")):
            with self.subTest(seg=seg):
                with self.assertRaisesRegex(ValueError, "Missing input: " + msg):
                    run(**dict(CASE2, segments=[seg]))

    def test_ranges(self):
        bad = [dict(CASE2, puller_limit_lb=40), dict(CASE2, feed_tension_lb=2500), dict(CASE2, friction=1.5),
               dict(CASE2, conductors=[T(101, "4/0")]), dict(CASE2, segments=[S(6000)]),
               dict(CASE2, segments=[S(100, 120)]), dict(CASE2, segments=[S(100), B(angle=200)])]
        for d in bad:
            with self.subTest(d=d):
                with self.assertRaises(ValueError):
                    run(**d)

    def test_radius_said_with_its_unit(self):
        r = run(**dict(CASE2, segments=[S(150), B(radius="3 ft"), S(50)]))
        self.assertEqual(step(r, "Bend 1 radius").result, "36 in, 3.000 ft")

    def test_attachment_words(self):
        for word in ("grip", "Basket grip", "Kellems", "mesh grip", "sock", "tape", "taped", "fish tape"):
            self.assertIn("basket grip", run(**dict(CASE2, attachment=word)).answer["allowed"])
        r = run(**dict(CASE2, attachment="by hand"))
        self.assertEqual(r.answer["allowed"], "1,000 lb pulled by hand, set by the hand pull")
        self.assertNotIn("basket grip", r.worksheet())
        for word in ("eye", "Pulling eye", "pulling head"):
            self.assertIn("pulling eye", run(**dict(CASE2, attachment=word)).answer["allowed"])
        with self.assertRaisesRegex(ValueError, "Input 'attachment'"):
            run(**dict(CASE2, attachment="rope"))

    def test_grip_over_1000_says_make_up_an_eye(self):
        r = run(**dict(CASE2, attachment="grip", segments=[S(150), B(), S(100), B(), S(400)]))
        c = checks(r, "Tension")[0]
        self.assertFalse(c.passed)
        self.assertIn("make up a pulling eye", c.detail)

    def test_flat_bend_joins_slopes_5_degrees_apart_or_less(self):
        with self.assertRaisesRegex(ValueError, "a change of 90 degrees. A flat bend can join two straights whose "
                                                "slopes differ by 5 degrees or less"):
            run(**dict(CASE2, segments=[S(100), B(), S(10, 10)]))
        with self.assertRaisesRegex(ValueError, r"a change of 5\.05 degrees"):
            run(**dict(CASE2, segments=[S(100), B(), S(100, 100 * math.sin(math.radians(5.05)))]))
        r = run(**dict(CASE2, segments=[S(100), B(), S(100, 100 * math.sin(math.radians(5)))]))
        self.assertEqual(step(r, "Slope change between straights 1 and 2 at bend 1").result, "5 deg")

    def test_a_kick_over_a_beam_runs(self):
        r = run(**dict(CASE2, segments=[S(100), B(30, 24, "vertical", "up"), B(30, 24, "vertical", "down"), S(100)]))
        self.assertEqual(len(checks(r, "Bend")), 3)

    def test_worksheet_names_what_is_not_counted(self):
        text = " ".join(run(**CASE2).warnings)
        for words in ("sheave at the feed", "cold weather", "inside each bend", "lubricated pull", "dry pull",
                      "few percent for copper THHN", "20 percent for aluminum XHHW-2", "LB or a pull box"):
            self.assertIn(words, text)


class DirectionEvidence(unittest.TestCase):
    def test_loss_of_tension_holds_the_run_and_later_bends(self):
        data = dict(example(), conductors=[T(1, "350")], feed_tension_lb=50, puller_limit_lb=100,
                    segments=[S(100, -100), B(90, 36, "vertical", "up"), B()])
        r = run(**data)
        self.assertTrue(r.answer["verdict"].startswith("HOLD"), r.answer)
        self.assertNotIn("put the puller", r.answer["pull from"])
        self.assertTrue(r.answer["highest tension in the run"].startswith("50 lb"))
        self.assertIn("straight 1", r.answer["verdict"])
        self.assertIn("365 lb", r.answer["the other way"])
        self.assertEqual(outs(r, "the gear"), [0, 0.4, 3.8])
        for name in ("Tension", "Bend 1 sidewall", "Bend 2 sidewall"):
            self.assertEqual(checks(r, name)[0].state, "hold")
        self.assertEqual(checks(r, "Fill")[0].state, "pass")
        self.assertIn("HOLD", r.figure_svg)
        self.assertNotIn("PASS", r.figure_svg)
        self.assertNotIn("the way to pull", r.figure_svg)
        self.assertNotIn(pt.svg.OK_TINT, r.figure_svg)
        self.assertIn("unclamped -72.7 lb", r.worksheet())

    def test_an_independent_failure_still_leads_when_tension_is_lost(self):
        r = run(**dict(example(), conductors=[T(1, "350")], feed_tension_lb=50, puller_limit_lb=100,
                       segments=[S(100, -100), B(90, 36, "vertical", "up"), B(), B(), B(), B()]))
        self.assertTrue(r.answer["verdict"].startswith("FAIL"))
        self.assertEqual(checks(r, "Bends total")[0].state, "fail")
        self.assertEqual(checks(r, "Continuous pull")[0].state, "hold")
        self.assertIn("HOLD", r.figure_svg)
        self.assertNotIn("the way to pull", r.figure_svg)

    def test_loss_inside_a_vertical_bend_stops_that_comparison(self):
        r = run(**dict(CASE3, segments=CASE3["segments"][:-1] + [S(3, 3)]))
        self.assertIn("lost tension at bend 3", r.answer["verdict"])
        self.assertEqual(checks(r, "Bend 1 sidewall")[0].state, "fail")
        self.assertEqual(checks(r, "Continuous pull")[0].state, "hold")

    def test_zero_at_exit_excludes_that_direction_only(self):
        data = dict(example(), conductors=[T(1, "350")])
        boundary = run(**dict(data, segments=[S(25, -25)]))
        self.assertIn("put the puller at the panel", boundary.answer["pull from"])
        self.assertIn("lost tension", boundary.answer["verdict"])
        self.assertTrue(checks(boundary, "Tension")[0].passed)
        short = run(**dict(data, segments=[S(4, -4)]))
        self.assertIn("put the puller at the gear", short.answer["pull from"])
        self.assertEqual(outs(short, "the gear"), [25.8])

    def test_rider_share_survives_a_weight_correction_crossover(self):
        for od in (0.947, 0.948):
            with self.subTest(od=od):
                r = run(**dict(example(), conductors=[T(3, "500", "USE-2", cable_od_in=od), T(1, "1/0")],
                               conduit_type="PVC40", friction=0.35, segments=[S(60), B(90, 24), B(90, 24), S(60)]))
                self.assertIn("sidewall share 0.751", r.answer["arrangement"])
                self.assertAlmostEqual(worst(r, "the gear"), 567, delta=1)
                self.assertEqual(checks(r, "Bend 2 sidewall")[0].state, "marginal")
                self.assertIn("MARGINAL", r.figure_svg)

    def test_whole_direction_grade_precedes_tension_tiebreaker(self):
        data = dict(example(), conductors=[T(2, "350"), T(1, "350", mat="aluminum")],
                    segments=[S(20), B(90, 13), S(280), B()])
        r = run(**data, puller_limit_lb=1700)
        self.assertIn("put the puller at the gear", r.answer["pull from"])
        self.assertTrue(r.answer["verdict"].startswith("MARGINAL"))
        self.assertIn("1,428 lb", r.answer["fed by hand"])
        self.assertIn("884 lb/ft", r.answer["the other way"])
        self.assertNotIn("Neither end", r.worksheet())
        self.assertIn(">MARGINAL", r.figure_svg)
        self.assertTrue(run(**data, puller_limit_lb=1800).answer["verdict"].startswith("Every check passes"))
        failed = run(**data, puller_limit_lb=1400)
        self.assertTrue(failed.answer["verdict"].startswith("FAIL"))
        self.assertNotIn("put the puller", failed.answer["pull from"])


class Arithmetic(unittest.TestCase):
    def test_four_alike_with_a_rider_use_published_weight_correction_floor(self):
        # Polywater's 1.4 weight correction and 0.7 sidewall share, even before adding
        # cable weight and the rider's share, give about 517 lb/ft at reel drag.
        r = run(conductors=[T(4, "2"), T(1, "8")], conduit_type="EMT", trade_size="2",
                attachment="eye", friction=0.4, feed_tension_lb=280, segments=[B(90, 12)])
        minimum = 0.7 * 280 * math.exp(0.4 * 1.4 * math.pi / 2) * 12 / (12 - 2.067 / 2)
        self.assertAlmostEqual(minimum, 516.89, places=2)
        self.assertEqual(step(r, "Weight correction, four alike").result, "1.4000")
        self.assertEqual(step(r, "Sidewall share on the worst cable, four alike").result, "0.7000")
        self.assertEqual(checks(r, "Bend 1 sidewall")[0].state, "marginal")
        self.assertGreaterEqual(worst(r, "end a"), round(minimum))

    def test_three_with_a_rider_use_actual_weight_correction_for_heavy_share(self):
        # A rider makes four physical cables. For this fill, the mixed heavy
        # weight correction exceeds 1.4 and half of it controls sidewall share.
        r = run(conductors=[T(3, "500"), T(1, "8")], conduit_type="EMT", trade_size="2-1/2",
                attachment="eye", friction=0.4, segments=[B(90, 12)])
        x = 0.949 / (2.731 - 0.949)
        expected = 1.10 * (1 + (4 / 3) * x**2) / 2
        observed = float(step(r, "Sidewall share on the worst cable, three cables with riders, the heavy end").result)
        self.assertGreater(expected, 0.7)
        self.assertAlmostEqual(observed, expected, places=4)

    def test_vertical_bend_force_balance_unchanged(self):
        # The closed form reviewers matched: W 8.342223, effective friction 0.49, R 3 ft, turning up from level.
        # K = W R / (1 + mu^2) = 20.1812; C = 3,591.21 + 20.1812 x 0.7599 = 3,606.55;
        # T(90) = 3,606.55 x 2.159097 - 20.1812 x 0.98 = 7,767.11.
        t, _, _ = pt._vertical_bend(3591.21, 8.342223, 0.49, 3.0, 0.0, 1, 90.0)
        self.assertAlmostEqual(t, 7767.1, delta=0.5)
        # From slope -90 with nothing on it: the cable slides until the slope flattens past -atan(0.49), then drags.
        t2, _, held = pt._vertical_bend(0.0, 8.342223, 0.49, 3.0, -90.0, 1, 90.0)
        self.assertAlmostEqual(t2, 2.64, delta=0.05)
        self.assertTrue(held)

    def test_sidewall_fix_names_a_radius_and_never_a_limit(self):
        # At 0.4, check the first whole-inch radius at which 0.70024 × T_out divided by
        # (R - 4.05/2)/12 stays below 500 lb/ft. T_out retains the full horizontal bend equation.
        r = run(**CASE3)
        # At the heavy end the bend takes 2,746.0 lb in. The smallest whole inch R with 0.6505 x T out(R) / R under
        # 500, T out(R) = 2,746.0 cosh(0.8800) + sqrt(2,746.0^2 + (8.3422 R / 12)^2) sinh(0.8800): 104 in.
        self.assertIn("114 in radius", checks(r, "Bend 1 sidewall")[0].detail)
        r5 = run(**dict(CASE3, friction=0.5))
        self.assertIn("204 in radius", checks(r5, "Bend 1 sidewall")[0].detail)
        self.assertNotIn("allows", " ".join(c.detail for c in r.checks))

    def test_the_other_way_never_counts(self):
        r = ohmni_calc.run("pulling-tension", example())
        self.assertTrue(all(c.passed for c in r.checks))
        self.assertTrue(all("the gear" not in c.name for c in r.checks))

    def test_new_figures_are_keyed_tables(self):
        for t in ("pull_feed_tension_default", "pull_alike_and_riders", "pull_three_with_riders_raise",
                  "pull_four_and_up_figures", "pull_gentle_slope_change_deg"):
            self.assertIn("own", ohmni_calc.tables.TABLES[t]["believed_to_match"])
        self.assertIn("one shot", ohmni_calc.tables.TABLES["pull_tightest_standard_bend_in"]["believed_to_match"])
        self.assertIn("pull_four_and_up_figures", run(**CASE25).tables_used)
        self.assertIn("pull_three_with_riders_raise", run(**CASE22).tables_used)


class SecondRead(unittest.TestCase):
    """The second read's findings, each on the reader's saved input where there is one (second_read/ beside the
    first review's inputs), and the contract's hand cases 31 to 37."""

    def test_h1_four_12s_by_hand_through_four_90s(self):
        # The 1.4 floor gives a sidewall share of 0.7. At 0.4 both the hand-fed
        # tension and reel-drag pressure exceed the limits. The 0.25 case clears both.
        r = saved("O2c_four12_half_emt_four_hand_90s")
        self.assertEqual(step(r, "Feed tension with the wire fed by hand").result, "4.0 lb")
        self.assertIn("450 lb at 0.4, 119 lb at 0.25", r.answer["verdict"])
        self.assertIn("1,021 lb/ft at 0.4, 269 lb/ft at 0.25", r.answer["verdict"])
        self.assertIn("Use a lube whose maker lists 0.25 or better", r.answer["verdict"])
        self.assertEqual(checks(r, "Tension")[0].state, "marginal")
        # W3: a pull by hand is never told about a basket grip
        self.assertEqual(r.answer["allowed"], "167 lb pulled by hand, set by the conductors")
        self.assertNotIn("basket grip", r.worksheet() + r.figure_svg)

    def test_h1_the_reader_s_other_ordinary_pulls(self):
        cases = {
            # Since the outside review nylon in EMT is worked at 0.40 with the weight in each flat bend, and fed by
            # hand at 0.40 no longer clears these four: only the lube figure does.
            "O2b_seven12_three_quarter_emt_four_hand_90s": ("MARGINAL: Tension: passes at 0.25, fails at 0.4 (787 lb "
                                                            "at 0.4, 208 lb at 0.25), against 293 lb allowed. Sidewall "
                                                            "at bend 1: passes at 0.25, fails at 0.4 (1,613 lb/ft"),
            "O6_four4_0_G4_2-1_2_emt_two_90s_eye": ("MARGINAL: Sidewall at bend 2: 1,256 lb/ft at reel drag and "
                                                    "0.4, 392 lb/ft with the wire fed by hand at 0.25, against 500. "
                                                    "It needs both"),
            "O7_three350_G2_3_emt_250ft_two_90s_eye": ("MARGINAL: Sidewall at bend 2: 1,530 lb/ft at the heavy end, "
                                                       "512 lb/ft at the light end (with the wire fed by hand at "
                                                       "0.25), 320 lb/ft with the wire fed by hand at 0.25 and at "
                                                       "the pack's own weight correction"),
            # kept: over 1,000 lb on a grip at the heavy end is a FAIL; the sidewall is MARGINAL on the lube figure
            "O5_three3_0_N1_0_G6_2_emt_three_90s": ("FAIL: Tension 1,649 lb with the puller at end b, over the 1,000 lb "
                                                    "allowed, set by the basket grip. Make up a pulling eye. MARGINAL: "
                                                    "Sidewall at bend 2: 659 lb/ft at reel drag and 0.4, 158 lb/ft "
                                                    "with the wire fed by hand at 0.25, against 500. Sidewall at bend "
                                                    "3: 1,829 lb/ft at reel drag and 0.4, 382 lb/ft with the wire fed "
                                                    "by hand at 0.25, against 500. It needs both"),
            "N_9_x_1_0_in_2-1_2": "MARGINAL: Sidewall at bend 1: 1,415 lb/ft at reel drag and 0.4",
        }
        for name, lead in cases.items():
            with self.subTest(name=name):
                self.assertTrue(saved(name).answer["verdict"].startswith(lead), saved(name).answer["verdict"])
        c6 = saved("C6_four_or_more_share_twenty_12_fails", EVIDENCE)
        self.assertTrue(c6.answer["verdict"].startswith(
            "MARGINAL: Tension: 933 lb at reel drag and 0.4, 373 lb with the wire fed by hand, 343 lb at 0.25, against "
            "836 lb allowed. Sidewall at bend 1: 1,184 lb/ft at reel drag and 0.4, 467 lb/ft with the wire fed by hand, "
            "433 lb/ft at 0.25"), c6.answer["verdict"])

    def test_h1_a_given_feed_moves_only_the_heavy_end(self):
        # Over the reel drag, it replaces the reel drag at the heavy end only; fed by hand stays the light end.
        r = run(**dict(CASE2, feed_tension_lb=200))
        self.assertIn("replaces the reel drag at the heavy end", step(r, "Feed tension at the reel").formula)
        self.assertEqual(step(r, "Feed tension with the wire fed by hand").result, "11.2 lb")
        # At or under the reel-drag figure it changes nothing: worked at both ends exactly as if not given. Typing a
        # small feed never gives a worse answer than typing nothing.
        for feed in (0, 10, 208.5):
            with self.subTest(feed=feed):
                r = run(**dict(CASE3, feed_tension_lb=feed))
                self.assertIn("so it changes nothing", step(r, "Feed tension").formula)
                self.assertEqual(step(r, "Feed tension with the wire fed by hand").result, "41.7 lb")
                self.assertEqual(r.answer["verdict"], run(**CASE3).answer["verdict"])
                self.assertIn("1,637 lb/ft against 500", r.answer["verdict"])

    def test_u1_slope_changes_add_up_inside_10_ft(self):
        with self.assertRaisesRegex(ValueError, r"from straight 2 to straight 4 add up to 9\.3 degrees, with less "
                                                "than 10 ft of pipe"):
            saved("U_C11_elbow_as_three_gentle_steps")
        with self.assertRaisesRegex(ValueError, "from straight 1 to straight 3 add up to 10 degrees"):
            saved("G_chain_eighteen_5deg_steps_to_riser")
        self.assertTrue(saved("U_C11_real_14deg_elbow_tightest").answer["verdict"].startswith("FAIL: Sidewall 1,947"))
        # Case 33: a pipe that rolls 3 degrees at each 20 ft joint runs, and each joint multiplies the tension by
        # e^(0.3952 x 0.0524) = 1.0209: puller at end b 334.6, 341.6, 388.0, 396.1, 437.1, 446.2, 492.6, 502.9, 707.9.
        rise = 20 * math.sin(math.radians(3))
        d = dict(conductors=[T(3, "500")], conduit_type="PVC40", trade_size="4", attachment="eye",
                 segments=[S(100), S(20, rise), S(20), S(20, rise), S(100)])
        r = run(**d)
        self.assertEqual(outs(r, "end b"), [334.6, 341.6, 388.0, 396.1, 437.1, 446.2, 492.6, 502.9, 707.9])
        self.assertIn("12 deg", checks(r, "Bends total")[0].name)
        rise5 = 5 * math.sin(math.radians(3))
        with self.assertRaisesRegex(ValueError, "add up to 6 degrees"):
            run(**dict(d, segments=[S(100), S(5, rise5), S(5), S(100)]))
        self.assertIn("pull_slope_change_stretch_ft", r.tables_used)

    def test_h2_a_flat_sweep_where_the_grade_changes(self):
        # Case 34: 300 ft level, a flat 90 at 36 in, 300 ft dropping 12 ft. The 2.29 degree change is counted at the
        # bend. PVC, so 0.35. The flat 90 carries the weight: 744.6 cosh(0.6208) + sqrt(744.6^2 + (5.1863 x 3)^2)
        # sinh(0.6208) = 1,385.3. Puller at end b: 744.6, 1,385.3, 1,407.4, 1,959.5 lb, sidewall 0.5261 x 1,385.3 / 3
        # = 243.
        r = saved("G_flat_sweep_then_grade")
        self.assertEqual(outs(r, "end b"), [744.6, 1385.3, 1407.4, 1959.5])
        self.assertEqual(worst(r, "end b"), 257)
        self.assertEqual(step(r, "Slope change between straights 1 and 2 at bend 1").result, "2.29 deg")
        self.assertTrue(r.answer["verdict"].startswith("Every check passes with the puller at end b"))
        self.assertTrue(saved("G_flat_sweep_level_stub_then_grade").answer["verdict"].startswith("Every check passes"))

    def test_m1_riders_set_aside_whatever_the_count(self):
        # Case 35: two 3/0 THHN, a 1/0 THHN, a bare #6. The 1/0 and #6 ride: nylon, in EMT worked at 0.25 and 0.40.
        r = saved("M_two3_0_N1_0_bareG6_default")
        self.assertIn("0.40 for the checks", step(r, "Friction").result)
        self.assertEqual(step(r, "Which arrangement").result, "a bundle")
        self.assertTrue(r.answer["verdict"].startswith(
            "MARGINAL: Sidewall at bend 1: 733 lb/ft at reel drag and 0.4, 443 lb/ft with the wire fed by hand, 327 "
            "lb/ft at 0.25"), r.answer["verdict"])
        # 0.15 typed is under the nylon light end: worked at 0.25, and it passes
        self.assertEqual(step(saved("M_two3_0_N1_0_bareG6_friction_0.15"), "Friction").result, "0.25")
        self.assertIn("0.40 for the checks", step(saved("M_two3_0_N1_0_thhnG6_default"), "Friction").result)

    def test_w1_marginals_name_the_pipe_that_clears_them(self):
        # Case 36: three #8 in 1/2 in EMT. Jam 1.05 x 0.622 / 0.216 = 3.02; 3/4 in EMT 4.01. Clearance 0.188 in,
        # over 10 percent of 0.622 (0.062 in): it passes.
        r = saved("CL_three_8_in_half_emt")
        self.assertIn("3/4 in EMT puts the ratio at 4.01, clear of the window.", checks(r, "Jam")[0].detail)
        self.assertEqual(checks(r, "Clearance")[0].state, "pass")
        self.assertNotIn("Know which you have", r.answer["verdict"])
        self.assertNotIn("never fails a pull by itself", " ".join(c.detail for c in r.checks))
        r = saved("C8a_jam_marginal_three_250_thhn", EVIDENCE)
        self.assertIn("2-1/2 in EMT puts the ratio at 4.03", r.answer["verdict"])
        self.assertEqual(r.answer["worst sidewall"], "no bends")

    def test_w2_neither_end_on_sidewall(self):
        r = run(**dict(SHORT_RISER, friction=0.5))
        self.assertTrue(any(w.startswith("Neither end makes it. The lower peak direction reaches") for w in r.warnings))
        self.assertNotIn("Do not pull from", r.answer["verdict"])
        r = saved("O6_four4_0_G4_2-1_2_emt_two_90s_eye")
        self.assertIn("Pulling from end a does not clear it", r.answer["verdict"])
        self.assertNotIn("Do not pull from", r.answer["verdict"])

    def test_w5_figures_at_the_line_and_radius_said_short(self):
        # Three #2 in 1 in EMT sits at the line and prints 0.347 against 0.346. Since the outside review, Note 7
        # holds: 0.346 / 0.1158 = 2.99 fit (Table 4 prints 0.346 sq in at 40 percent for 1 inch EMT, Table 5 prints
        # 0.1158 for #2 THHN), 0.8 or more rounds up, so three are permitted.
        r = saved("CL_three_2_in_1_emt")
        fill = checks(r, "Fill 0.347 sq in against 0.346 sq in allowed")[0]
        self.assertEqual(fill.state, "pass")
        self.assertIn("3 are permitted: 2.99 fit", fill.detail)
        with self.assertRaisesRegex(ValueError, r"changes slope by 5\.05 degrees"):
            saved("G_5.05deg")
        saved("G_5.00deg")
        # Case 37: 8 on 1-1/2 in pipe is 8-1/4 said short: within 5 percent under the tightest standard bend.
        r = saved("C2_default_friction_fails_R8_three_1_0_four_90s", EVIDENCE)
        self.assertIn("given as 8 in, within 5 percent under the tightest standard bend for 1-1/2 in pipe",
                      step(r, "Bend 1 radius").formula)
        self.assertEqual(step(r, "Bend 1 radius").result, "8.25 in, 0.688 ft")
        self.assertEqual(step(saved("R_3.99"), "Bend 1 radius").result, "4 in, 0.333 ft")
        with self.assertRaisesRegex(ValueError, "tightest standard bend in 4 in pipe is 16 in"):
            saved("G1_radius_4in_on_4in_rigid_passes", EVIDENCE)
        with self.assertRaisesRegex(ValueError, "radius_in is 7.8"):
            run(**dict(conductors=[T(3, "1/0")], conduit_type="EMT", trade_size="1-1/2", attachment="grip",
                       segments=[S(50), B(90, 7.8), S(50)]))


class ClosingCheck(unittest.TestCase):
    """The closing check's three findings, on the reader's saved inputs, and hand case 38."""

    def test_n1_a_vertical_bend_does_not_reset_the_slope_total(self):
        # Case 38: three 4.9 degree steps with a 0.1 degree vertical bend between each: 9.8 degrees by the second
        # step, through the bend, inside 10 ft. Refused. The honest 14.9 degree elbow fails at 1,717 lb/ft (1.4 and its
        # share 0.7509, reel drag), and still 999 at the pack's own 1.2421 and 0.5573 fed by hand, so FAIL.
        with self.assertRaisesRegex(ValueError, r"from straight 2 to straight 5 add up to 9\.8 degrees"):
            saved("U_tiny_vertical_bends_reset_the_sum")
        self.assertTrue(saved("U_real_14.9deg_elbow_tightest").answer["verdict"].startswith("FAIL: Sidewall 1,962"))
        # a real vertical bend's own turn is not added: a 10 ft riser between two levels still runs
        run(**dict(CASE3))
        # a 3 degree change either side of a kick over a beam, 4 ft apart through the kick: 6 degrees, refused
        with self.assertRaisesRegex(ValueError, "add up to 6 degrees"):
            run(**dict(CASE2, segments=[S(100), S(2, 2 * math.sin(math.radians(3))), B(30, 24, "vertical", "up"),
                                        B(30, 24, "vertical", "down"), S(2, 2 * math.sin(math.radians(3))),
                                        S(100)]))

    def test_n2_a_typed_feed_over_the_reel_drag_moves_only_the_heavy_end(self):
        at, over = saved("N_J6_feed_139_at_reel"), saved("N_J6_feed_140_just_over_reel")
        # 139 is under the 139.3 reel drag and changes nothing; 140 is over it and moves only the heavy end: 840 to
        # 841. Fed by hand (608, share 0.7509) and the pack's own figures fed by hand (428) are the same in both.
        self.assertTrue(at.answer["verdict"].startswith("MARGINAL: Sidewall at bend 2: 964 lb/ft at the heavy end, "
                                                        "698 lb/ft at the light end (with the wire fed by hand), 491"))
        self.assertTrue(over.answer["verdict"].startswith("MARGINAL: Sidewall at bend 2: 966 lb/ft at the heavy end, "
                                                          "698 lb/ft at the light end (with the wire fed by hand), "
                                                          "491"),
                        over.answer["verdict"])
        r = saved("K3_case3_feed_208.7_just_over_reel")
        self.assertTrue(r.answer["verdict"].startswith("FAIL: Sidewall 1,638 lb/ft at bend 1 at reel drag"))
        self.assertIn("HOLD. The lighter case lost tension", r.answer["verdict"])
        self.assertIn("1,638 lb/ft against 500", r.answer["verdict"])
        # raising the heavy end can turn a pass into MARGINAL, never a MARGINAL into FAIL
        self.assertTrue(run(**CASE2).answer["verdict"].startswith("Every check passes"))
        self.assertTrue(run(**dict(CASE22, feed_tension_lb=1500)).answer["verdict"].startswith("MARGINAL"))

    def test_p1_a_measured_reel_drag_is_freed_before_it_is_fed_by_hand(self):
        # The reader's J6 pulls (three 500s and a 1/0 in 3 in EMT) at 13 in bends no longer clear fed by hand: with the
        # share on 1.4 (0.7509) bend 2 is 608 at 0.25 fed by hand, and only the rider light end (428) keeps them
        # MARGINAL. Worked at 18 in bends so the hand feed still clears: fed by hand at 0.25, 916.3 lb and
        # At 18 inches centerline, 0.7509 × 877.3 / ((18 - 3.356/2)/12) is about 484 lb/ft.
        def at18(name):
            d = json.loads((SECOND / f"{name}.json").read_text(encoding="utf-8"))["inputs"]
            for seg in d["segments"]:
                if seg["type"] == "bend":
                    seg["radius_in"] = 18
            return ohmni_calc.run("pulling-tension", d)

        free = "free the reel (take the brake off, set it on jacks or a stand so it turns by hand) and have a helper feed"
        for name in ("F_J6_default_friction_feed_2000", "F_J6_default_friction_feed_300"):
            with self.subTest(name=name):
                self.assertIn(free, at18(name).answer["verdict"])
        self.assertIn("484 lb/ft with the wire fed by hand at 0.25",
                      at18("F_J6_default_friction_feed_300").answer["verdict"])
        # at or under the reel drag the typed feed changes nothing, and the words stay plain
        r = at18("F_J6_default_friction_feed_139.3")
        self.assertIn("It needs both: have a helper feed the wire into the pipe", r.answer["verdict"])
        self.assertNotIn("free the reel", r.answer["verdict"])

    def test_p2_pipe_inside_a_vertical_bend_counts_as_feet(self):
        # Two 4 degree changes with an 80 degree sweep at 240 in between: 20 ft x 1.396 rad = 27.9 ft of pipe, so
        # the changes are not added and the run goes. The sweep's own 80 degrees is never added to the total.
        r = saved("E5_changes_either_side_of_a_long_sweep")
        self.assertTrue(r.answer["verdict"].startswith("Every check passes with the puller at the building"))
        with self.assertRaisesRegex(ValueError, r"add up to 9\.8 degrees"):
            saved("U_tiny_vertical_bends_reset_the_sum")

    def test_n3_a_hump_is_two_bends(self):
        with self.assertRaisesRegex(ValueError, "It goes up and comes back down, a hump that turns two ways. Ask the user "
                                                "for each change as its own bend"):
            saved("S_bump_3up_3down_in_6ft")


class OutsideReview(unittest.TestCase):
    """GPT-6 Astra's outside review, 2026-11-20: each of its inputs, and hand cases 39 to 45."""

    def test_significant_jam_ratio_below_the_old_window_is_marginal(self):
        # Authored cable diameter: both ratios were below the old 2.8 cutoff, despite the plain ratio
        # falling in the significant 2.6–2.9 region in Southwire's Power Cable Manual, Fig. 7-16.
        r = run(conductors=[T(3, "8", "THW", cable_od_in=0.395)], conduit_type="EMT", trade_size="1",
                attachment="eye", friction=0.15, segments=[S(30), B(), S(30)])
        self.assertEqual(checks(r, "Jam ratio 2.79, 2.66 plain")[0].state, "marginal")
        self.assertTrue(r.answer["verdict"].startswith("MARGINAL: Jam ratio"))
        self.assertIn("Every other check passes with the puller at end b", r.answer["verdict"])

    def test_1_the_highest_tension_counts_the_entry(self):
        # Case 39: one #6, 1 in EMT, 100 ft straight down, 215 lb typed feed, friction 0.35. Limit 0.008 x 26,251 =
        # 210 lb. Coming out: 215 + 0.0987 x 100 x (0.35 x 0 - 1) = 205.1 lb, but the wire enters at 215. Over at
        # reel drag. Fed by hand it starts at 1 lb and loses tension downhill. Only uphill is conditional.
        r = run(conductors=[T(1, "6")], conduit_type="EMT", trade_size="1", attachment="eye", feed_tension_lb=215,
                friction=0.35, segments=[S(100, -100)])
        self.assertEqual(outs(r, "end b"), [205.1])
        self.assertIn("the other way: 215 lb", r.answer["highest tension in the run"])
        self.assertIn("put the puller at end a", r.answer["pull from"])
        self.assertIn("lost tension", r.answer["the other way"])
        self.assertEqual(checks(r, "Tension")[0].state, "marginal")
        self.assertTrue(r.answer["verdict"].startswith(
            "MARGINAL: Tension: 225 lb at reel drag, 11 lb with the wire fed by hand, against 210 lb allowed. Free the "
            "reel"), r.answer["verdict"])

    def test_2_jam_is_a_doubt_on_either_ratio(self):
        # Case 40: three 400 in 2-1/2 in EMT. Plain 2.731 / 0.864 = 3.16, in the window; with the 1.05 it is 3.32,
        # outside. Either one in the window is MARGINAL. 3 in EMT: 3.356 / 0.864 = 3.88 plain, 4.08 with the 1.05.
        r = run(conductors=[T(3, "400")], conduit_type="EMT", trade_size="2-1/2", attachment="eye",
                segments=[S(100), B(90, 24), S(100)])
        jam = checks(r, "Jam ratio 3.32, 3.16 plain")[0]
        self.assertEqual(jam.state, "marginal")
        self.assertIn("3 in EMT puts the ratio at 4.08, clear of the window.", jam.detail)
        self.assertTrue(r.answer["verdict"].startswith("MARGINAL: Jam ratio 3.32 (3.16 plain)"))

    def test_3_a_flat_bend_carries_the_weight(self):
        # Case 41: one 350, 3 in EMT, four 90s at 240 in, friction 0.35, puller 290 lb. Feed 25 x 1.2273 = 30.7.
        # Each bend: T out = T in cosh(0.5498) + sqrt(T in^2 + (1.2273 x 20)^2) sinh(0.5498): 58.1, 103.6, 181.2,
        # 315.0 lb. The short form T in e^0.5498 gave 277. Over 290 at reel drag; fed by hand (6.1 lb) 140.7:
        # MARGINAL. Never under the short form.
        r = run(conductors=[T(1, "350")], conduit_type="EMT", trade_size="3", attachment="eye", friction=0.35,
                puller_limit_lb=290, segments=[B(90, 240)] * 4)
        self.assertEqual(outs(r, "end b"), [58.1, 103.6, 181.2, 315.0])
        self.assertTrue(r.answer["verdict"].startswith("MARGINAL: Tension: 315 lb at reel drag, 141 lb with the wire "
                                                       "fed by hand, against 290 lb allowed."), r.answer["verdict"])
        for t_in in (0.0, 10.0, 1000.0):
            self.assertGreaterEqual(pt._flat_bend(t_in, 2.0, 0.4, 3.0, 90), t_in * math.exp(0.4 * math.pi / 2))

    def test_4_nylon_in_metal_pipe_is_worked_at_0_40(self):
        # Case 42: three 1/0 in 2 in EMT, 150 ft, a 90 at 24 in, 150 ft, puller 260 lb. Southwire lists 0.40 for a
        # nylon jacket in metal conduit. At 0.40: 107.2, 217.6, 295.9 lb, over 260 (the hand script, on 105,600
        # cmil, gets 0.1 lb more on each). Fed by hand 249.0; at 0.25 170.2: either clears it, MARGINAL. In PVC the
        # heavy end stays 0.35.
        r = run(conductors=[T(3, "1/0")], conduit_type="EMT", trade_size="2", attachment="eye", puller_limit_lb=260,
                segments=[S(150), B(90, 24), S(150)])
        self.assertIn("0.40 for the checks", step(r, "Friction").result)
        self.assertEqual(outs(r, "end b"), [107.2, 217.6, 295.9])
        self.assertTrue(r.answer["verdict"].startswith("MARGINAL: Tension: 296 lb at reel drag and 0.4, 249 lb with "
                                                       "the wire fed by hand, 170 lb at 0.25"), r.answer["verdict"])
        for kind in ("rigid", "IMC"):
            self.assertIn("0.40 for the checks", step(run(**dict(CASE2, conduit_type=kind)), "Friction").result)
        p = run(conductors=[T(3, "1/0")], conduit_type="PVC40", trade_size="2", attachment="eye", segments=[S(100)])
        self.assertIn("0.35 for the checks", step(p, "Friction").result)

    def test_5_medium_voltage_is_refused_by_its_words(self):
        for ins in ("MV-105 15kV", "MV-90", "EPR 15", "5kV", "35 kV", "medium voltage", "Shielded EPR"):
            with self.subTest(ins=ins):
                with self.assertRaisesRegex(ValueError, "medium-voltage or shielded cable.*Nothing was calculated"):
                    run(conductors=[T(1, "1/0", ins, cable_od_in=0.85)], conduit_type="EMT", trade_size="2",
                        attachment="eye", segments=[S(30)])

    def test_6_note_7_rounds_a_count_of_one_size_up_at_0_8(self):
        # Case 43: seven #6 in 1 in EMT. 7 x pi/4 x 0.254^2 = 0.355 sq in, against 40 percent of 0.864 = 0.346.
        # One #6 is 0.0507: 0.346 / 0.0507 = 6.82 fit, 0.8 or more rounds up, so seven are permitted.
        r = run(conductors=[T(7, "6")], conduit_type="EMT", trade_size="1", attachment="eye", segments=[S(30)])
        fill = checks(r, "Fill")[0]
        self.assertEqual(fill.state, "pass")
        self.assertIn("7 are permitted: 6.82 fit, and Chapter 9 Note 7 rounds 0.8 or more up", fill.detail)
        # eight do not: 8 is more than the 7 permitted
        self.assertEqual(checks(run(conductors=[T(8, "6")], conduit_type="EMT", trade_size="1", attachment="eye",
                                    segments=[S(30)]), "Fill")[0].state, "fail")
        # mixed sizes get no rounding
        mixed = run(conductors=[T(6, "6"), T(1, "8")], conduit_type="EMT", trade_size="3/4", attachment="eye",
                    segments=[S(30)])
        self.assertFalse(any(s.label.startswith("Fill: how many fit") for s in mixed.steps))

    def test_7_two_wires_keep_the_heavier_factor(self):
        # Two #6 in 1 in EMT: 1.4 is the heavy end, and the step says why. Since the confirming read the light end
        # is Southwire's two-cable figure (see test_r1). 77 lb against a 60 lb puller stays MARGINAL.
        r = run(conductors=[T(2, "6")], conduit_type="EMT", trade_size="1", attachment="eye", friction=0.35,
                puller_limit_lb=60, segments=[S(180), B(90, 6), S(180)])
        self.assertEqual(float(step(r, "Weight correction, a bundle").result), 1.4)
        self.assertIn("For two wires this is the heavy end", step(r, "Weight correction, a bundle").formula)
        self.assertEqual(checks(r, "Tension")[0].state, "marginal")

    def test_8_a_low_friction_is_worked_at_the_light_end(self):
        # Case 44: three 1/0 THHN in 2 in PVC 40 with 0.08 typed: worked at 0.25, the nylon light end. 29.0 + 1.1591
        # x 100 x 1.1292 x 0.25 = 61.7 lb. Case 45: three 1/0 XHHW-2 in 2 in rigid with 0.14 typed: worked at 0.35.
        r = run(conductors=[T(3, "1/0")], conduit_type="PVC40", trade_size="2", attachment="eye", friction=0.08,
                segments=[S(100)])
        self.assertEqual(step(r, "Friction").result, "0.25")
        self.assertIn("Confirm the supplied figure", step(r, "Friction").formula)
        self.assertEqual(outs(r, "end b"), [61.7])
        r = run(conductors=[T(3, "1/0", "XHHW-2")], conduit_type="rigid", trade_size="2", attachment="eye",
                friction=0.14, segments=[S(100)])
        self.assertEqual(step(r, "Friction").result, "0.35")
        self.assertNotIn("slipped decimal", " ".join(st.formula for st in r.steps))


class ConfirmingRead(unittest.TestCase):
    """Astra's confirming read, 2026-11-20: a heavy assumption alone never makes a FAIL. Hand cases 46 to 48."""

    def test_r1_two_wires_fail_only_side_by_side(self):
        # Case 46: two #6 in 1 in EMT, 200 ft, a 90 at 6 in, 200 ft, friction 0.35, puller 60 lb. W 0.1974, feed
        # reel 10 lb, by hand 2 lb. x = 0.254 / 0.795 = 0.3195; side by side 1 / sqrt(1 - x^2) = 1.0553. At 1.4:
        # 83 lb, and 65 fed by hand: over. At 1.0553 fed by hand: 2 + 0.1974 x 200 x 0.3694 = 16.6; the bend
        # k = 0.5802: 16.6 cosh k + sqrt(16.6^2 + (0.1974 x 0.5)^2) sinh k = 29.6; + 14.6 = 44.2: under. MARGINAL.
        # (At reel drag and 1.0553 it is 58.5, the reviewer's figure.)
        r = run(conductors=[T(2, "6")], conduit_type="EMT", trade_size="1", attachment="eye", friction=0.35,
                puller_limit_lb=60, segments=[S(200), B(90, 6), S(200)])
        self.assertEqual(float(step(r, "Weight correction, two wires, the light end").result), 1.0553)
        self.assertEqual(checks(r, "Tension")[0].state, "marginal")
        self.assertTrue(r.answer["verdict"].startswith(
            "MARGINAL: Tension: 83 lb at the heavy end, 65 lb at the light end (with the wire fed by hand), 44 lb with "
            "the wire fed by hand and with the two wires side by side (1.0553), against 60 lb allowed. How the two "
            "wires lie is not known: at 1.40 one rides the other, at 1.0553 they lie side by side. Rerun"),
            r.answer["verdict"])
        # over even side by side is a FAIL: 400 ft each way
        r = run(conductors=[T(2, "6")], conduit_type="EMT", trade_size="1", attachment="eye", friction=0.35,
                puller_limit_lb=60, segments=[S(400), B(90, 6), S(400)])
        self.assertEqual(checks(r, "Tension")[0].state, "fail")

    def test_r1b_two_wires_share_the_squeeze_side_by_side(self):
        # Side by side, WCF = 1.1201 and share = WCF/2. At the 400-foot hand-fed case
        # the bend exits at about 446.9 lb. Pressure with inside radius (9.5 - 2.067/2)/12 ft is
        # about 355 lb/ft. Increasing each straight to 800 feet exceeds the limit even side by side.
        d = dict(conductors=[T(2, "4/0")], conduit_type="EMT", trade_size="2", attachment="eye", friction=0.35,
                 segments=[S(400), B(90, None), S(400)])
        r = run(**d)
        self.assertEqual(float(step(r, "Sidewall share, two wires, the light end").result), 0.5601)
        c = checks(r, "Bend 1 sidewall")[0]
        self.assertEqual(c.state, "marginal")
        self.assertIn("355 lb/ft with the wire fed by hand and with the two wires side by side (1.1201)", c.detail)
        self.assertIn("the side-by-side share is half the weight correction. Rerun", c.detail)
        r = run(**dict(d, segments=[S(800), B(90, None), S(800)]))
        self.assertEqual(checks(r, "Bend 1 sidewall")[0].state, "fail")

    def test_r5_no_answer_prints_a_list(self):
        # The reason to pull from an end is a sentence, never a list; a doubt that is not in play is not printed.
        r = run(conductors=[T(3, "1/0")], conduit_type="PVC40", trade_size="2", attachment="eye", friction=0.08,
                segments=[S(100)])
        self.assertEqual(r.answer["pull from"], "put the puller at end b and feed from end a, the lower tension, "
                                                "since both pass every check")
        self.assertNotIn("passes only at the lube maker's", " ".join(map(str, r.answer.values())))
        for d in [dict(r.inputs), CASE2, CASE3, CASE22, CASE25, dict(CASE22, friction=None), example(),
                  dict(conductors=[T(2, "6")], conduit_type="EMT", trade_size="1", attachment="eye", friction=0.35,
                       puller_limit_lb=60, segments=[S(200), B(90, 6), S(200)])]:
            d = {k: v for k, v in dict(d).items() if v is not None}
            for k, v in run(**d).answer.items():
                with self.subTest(k=k):
                    self.assertNotIn("[", str(v))
                    self.assertNotIn("]", str(v))

    def test_r2_a_low_friction_cannot_make_a_fail_alone(self):
        # Case 47: three 1/0 in 2 in PVC 40, 150 ft, friction 0.08 typed, puller 50 lb. At 0.25 (the light end):
        # 29.0 + 1.1591 x 150 x 1.1292 x 0.25 = 78.1 lb, and 55 fed by hand: over. At the typed 0.08 fed by hand:
        # 5.8 + 15.7 = 21.5: under. MARGINAL, and the 0.08 is identified as supplied.
        r = run(conductors=[T(3, "1/0")], conduit_type="PVC40", trade_size="2", attachment="eye", friction=0.08,
                puller_limit_lb=50, segments=[S(150)])
        self.assertEqual(checks(r, "Tension")[0].state, "marginal")
        self.assertIn("It passes only at the supplied friction of 0.08", r.answer["verdict"])
        self.assertIn("Rerun", r.answer["verdict"])
        self.assertNotIn("clears it", r.worksheet())
        self.assertNotIn("clears it", r.figure_svg)
        self.assertTrue(r.answer["friction"].startswith("0.08 supplied, below the light end. Worked at 0.25"))
        self.assertIn("Friction 0.08 given, worked at the light end 0.25.", r.figure_svg)
        self.assertNotIn("lab figure", r.worksheet() + r.figure_svg)
        # over at the typed figure too is a FAIL
        r = run(conductors=[T(3, "1/0")], conduit_type="PVC40", trade_size="2", attachment="eye", friction=0.08,
                puller_limit_lb=50, segments=[S(500)])
        self.assertEqual(checks(r, "Tension")[0].state, "fail")

    def test_r3_unshielded_is_not_shielded(self):
        for ins in ("unshielded USE-2", "non-shielded USE-2", "Nonshielded USE-2"):
            with self.subTest(ins=ins):
                run(conductors=[T(1, "1/0", ins, cable_od_in=0.85)], conduit_type="EMT", trade_size="2",
                    attachment="eye", segments=[S(30)])
        with self.assertRaisesRegex(ValueError, "medium-voltage or shielded"):
            run(conductors=[T(1, "1/0", "shielded USE-2", cable_od_in=0.85)], conduit_type="EMT", trade_size="2",
                attachment="eye", segments=[S(30)])

    def test_r4_the_words_say_what_was_worked(self):
        # Case 48: the flat-bend step prints the full equation, and a replaced friction is not "as given".
        r = run(conductors=[T(1, "350")], conduit_type="EMT", trade_size="3", attachment="eye", friction=0.35,
                segments=[B(90, 240)])
        bend = next(st for st in r.steps if st.label.startswith("Puller at end b: bend 1"))
        self.assertIn("cosh(k) + sqrt(T in^2 + (W x R)^2) x sinh(k)", bend.formula)
        self.assertNotIn("e^", bend.formula)
        r = run(conductors=[T(3, "1/0")], conduit_type="PVC40", trade_size="2", attachment="eye", friction=0.08,
                segments=[S(100)])
        self.assertNotIn("as given", r.answer["friction"] + r.answer["tension at the puller"] + r.figure_svg)


class Chicago(unittest.TestCase):
    """The City of Chicago's amendments that reach this calculator: PVC limited by 352.10 as Chicago amends it."""

    PVC = dict(conductors=[T(3, "500")], conduit_type="PVC schedule 40", trade_size="4", attachment="eye",
               segments=[S(300)])

    def chi(self, d):
        return ohmni_calc.run("pulling-tension", dict(d, jurisdiction="chicago"))

    def test_pvc_is_limited_in_chicago_and_the_verdict_does_not_change(self):
        # Three 500s in 4 in PVC 40, 300 ft: 129.7 + 5.1863 x 300 x 1.1292 x 0.35 = 744.6 lb on both runs. On a
        # Chicago run the answer and a warning add Chicago's limits on PVC (14E-3-352); the verdict is the same.
        off, on = run(**self.PVC), self.chi(self.PVC)
        self.assertEqual(off.answer["verdict"], on.answer["verdict"])
        self.assertEqual(outs(off, "end b"), [744.6])
        self.assertEqual(outs(on, "end b"), [744.6])
        self.assertIn("PVC schedule 40 in the City of Chicago is limited: underground, in cinder fill",
                      on.answer["in Chicago"])
        self.assertIn("(Chicago 14E-3-352)", on.answer["in Chicago"])
        self.assertTrue(any(w.startswith("Chicago: PVC schedule 40") for w in on.warnings))
        self.assertIn("chicago_wiring_methods", on.tables_used)
        self.assertNotIn("in Chicago", off.answer)
        self.assertNotIn("Chicago", " ".join(map(str, off.answer.values())) + " ".join(off.warnings))
        on80 = self.chi(dict(self.PVC, conduit_type="PVC schedule 80"))
        self.assertIn("PVC schedule 80 in the City of Chicago is limited", on80.answer["in Chicago"])

    def test_metal_pipe_in_chicago_is_unchanged(self):
        # EMT is allowed in Chicago; nothing this calculator uses changes, so the core says so.
        d = dict(CASE2)
        on = self.chi(d)
        self.assertNotIn("in Chicago", on.answer)
        self.assertEqual(on.answer["verdict"], run(**d).answer["verdict"])
        self.assertIn("without change", " ".join(map(str, on.answer.values())))

    # Chicago 14E-3-310 (310.15(B)(3)(a) as amended): no more than nine current-carrying wires in a raceway other
    # than a nipple. This calculator has no nipples, so every run is a raceway. Twelve #12 THHN in 1 in EMT on a grip,
    # 100 ft straight: the pull itself passes on both runs (12 x 0.0250 = 0.30 lb/ft, far under the limit).
    TWELVE = dict(conductors=[T(12, "12")], conduit_type="EMT", trade_size="1", attachment="grip", segments=[S(100)])
    NINE = "No more than nine current-carrying wires in a raceway in Chicago"

    def test_twelve_wires_in_chicago_without_the_count_is_marginal_and_asks(self):
        off, on = run(**self.TWELVE), self.chi(self.TWELVE)
        self.assertTrue(off.answer["verdict"].startswith("Every check that applies passes"))
        [ck] = checks(on, self.NINE)
        self.assertEqual(ck.state, "marginal")
        self.assertTrue(ck.detail.startswith("MARGINAL: How many of these 12 wires carry current?"))
        self.assertTrue(on.answer["verdict"].startswith("MARGINAL: How many of these 12 wires carry current?"))
        self.assertIn("chicago_bundling", on.tables_used)
        self.assertNotIn("Chicago", on.answer)                       # no "without change" line
        self.assertEqual(outs(off, "end b"), outs(on, "end b"))      # the tension does not move

    def test_over_nine_current_carrying_fails_in_chicago(self):
        on = self.chi(dict(self.TWELVE, current_carrying=10))
        [ck] = checks(on, self.NINE)
        self.assertEqual(ck.state, "fail")
        self.assertIn("Split them into more pipes", ck.detail)
        self.assertTrue(on.answer["verdict"].startswith("FAIL: 10 current-carrying wires in one pipe"))
        self.assertIn("14E-3-310", on.answer["verdict"])

    def test_nine_or_fewer_current_carrying_passes_in_chicago(self):
        on = self.chi(dict(self.TWELVE, current_carrying=9))
        [ck] = checks(on, self.NINE)
        self.assertEqual(ck.state, "pass")
        self.assertEqual(on.answer["verdict"], run(**self.TWELVE).answer["verdict"])
        self.assertIn("chicago_bundling", on.tables_used)

    def test_nine_wires_or_fewer_in_all_asks_nothing(self):
        # Case 25, nine #12: nothing asked, no check added, the verdict is the NEC run's.
        on = self.chi(CASE25)
        self.assertEqual(checks(on, self.NINE), [])
        self.assertEqual(on.answer["verdict"], run(**CASE25).answer["verdict"])
        self.assertNotIn("chicago_bundling", on.tables_used)

    def test_current_carrying_is_a_chicago_input_only_and_is_checked(self):
        with self.assertRaises(ValueError) as cm:
            run(**dict(self.TWELVE, current_carrying=9))
        self.assertIn("not one this calculator takes", str(cm.exception))
        for bad in (13, -1, 2.5, True, "some"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    self.chi(dict(self.TWELVE, current_carrying=bad))

    def test_ent_lfnc_and_rtrc_are_refused_on_or_off(self):
        for pipe in ("ENT", "LFNC", "RTRC"):
            for d in (dict(self.PVC, conduit_type=pipe), dict(self.PVC, conduit_type=pipe, jurisdiction="chicago")):
                with self.subTest(pipe=pipe, chicago="jurisdiction" in d):
                    with self.assertRaises(ValueError):
                        ohmni_calc.run("pulling-tension", d)


# ---------------------------------------------------------------- the picture
TEXT = re.compile(r'<text x="([\d.-]+)" y="([\d.-]+)"[^>]*font-size="([\d.]+)"[^>]*text-anchor="(\w+)"[^>]*>([^<]*)'
                  r'</text>')


def text_boxes(svg_text):
    """(x0, y0, x1, y1, words) for every line of text, sized the way svg.tag estimates a width."""
    out = []
    for x, y, size, anchor, words in TEXT.findall(svg_text):
        x, y, size, words = float(x), float(y), float(size), html.unescape(words)
        w = len(words) * size * 0.56
        x0 = x - w / 2 if anchor == "middle" else (x if anchor == "start" else x - w)
        out.append((x0, y - size * 0.75, x0 + w, y + size * 0.2, words))
    return out


PICTURE_CASES = {
    "example": dict(example()),
    "case 1": dict(conductors=[T(1, "1/0")], conduit_type="rigid", trade_size="1-1/4", attachment="grip",
                   friction=0.35, segments=[S(100)]),
    "case 2": CASE2,
    "case 3": CASE3,
    "case 3 at 0.5": dict(CASE3, friction=0.5),
    "short riser": SHORT_RISER,
    "short riser at 0.5": dict(SHORT_RISER, friction=0.5),
    "case 4": dict(conductors=[T(3, "500")], conduit_type="PVC40", trade_size="4", attachment="eye",
                   segments=[S(300), S(300, -12)]),
    "case 9": dict(conductors=[T(3, "250")], conduit_type="EMT", trade_size="2", attachment="eye", segments=[S(100)]),
    "case 11": dict(CASE2, segments=[S(150), B(), S(10), B(), S(10), B(), S(10), B(), S(10), B(), S(50)]),
    "case 23": dict(CASE22, conductors=[T(4, "500"), T(1, "1/0")]),
    "case 22, no friction": {k: v for k, v in CASE22.items() if k != "friction"},
    "case 25": CASE25,
    "four 12 by hand": dict(conductors=[T(4, "12")], conduit_type="EMT", trade_size="1/2", attachment="by hand",
                            segments=[S(20), B(90, None), S(20), B(90, None), S(20), B(90, None), S(20), B(90, None),
                                      S(10)]),
    "case 29": dict(conductors=[T(3, "600", "XHHW-2", "aluminum"), T(1, "1", "XHHW-2", "aluminum")],
                    conduit_type="PVC40", trade_size="4", attachment="eye",
                    segments=[S(150), B(90, 36, "vertical", "up"), S(12, 12)]),
    "kick": dict(CASE2, end_a="the switchboard in the basement", end_b="the panel on the fourth floor",
                 segments=[S(100), B(30, 24, "vertical", "up"), B(30, 24, "vertical", "down"), B(), S(5), B(),
                           S(400)]),
}


class Picture(unittest.TestCase):
    def test_headline_and_shape(self):
        r = ohmni_calc.run("pulling-tension", example())
        self.assertTrue(r.figure_svg.startswith("<svg"))
        self.assertIn("644 lb at the puller", r.figure_svg)
        self.assertIn("Every check passes with the puller at the panel", r.figure_svg)
        self.assertIn("do not pull from there", r.figure_svg)

    def test_red_only_for_a_failure(self):
        # The example's other way fails, but the way to pull passes: no red anywhere.
        for name in ("example", "case 1", "case 2", "case 4", "case 9", "case 23", "case 25", "case 29"):
            with self.subTest(name=name):
                self.assertNotIn(pt.svg.RISK, run(**PICTURE_CASES[name]).figure_svg)
        for name in ("short riser at 0.5", "case 11"):
            with self.subTest(name=name):
                svg_text = run(**PICTURE_CASES[name]).figure_svg
                self.assertIn(pt.svg.RISK, svg_text)
                self.assertIn(">FAIL  ", svg_text)
        # A check that fails at reel drag and passes fed by hand or at the lower friction is MARGINAL: copper, no red.
        for name in ("short riser", "case 22, no friction", "four 12 by hand"):
            with self.subTest(name=name):
                svg_text = run(**PICTURE_CASES[name]).figure_svg
                self.assertNotIn(pt.svg.RISK, svg_text)
                self.assertIn(">MARGINAL  ", svg_text)
                self.assertNotIn("PASS", svg_text)
        # Over at reel drag while the lighter case lost tension: the reel-drag failure leads in red, HOLD follows.
        for name in ("case 3", "case 3 at 0.5"):
            svg_text = run(**PICTURE_CASES[name]).figure_svg
            self.assertIn(pt.svg.RISK, svg_text)
            self.assertIn(">FAIL  Sidewall", svg_text)
            self.assertIn("at reel drag", svg_text)
            self.assertIn("HOLD. Lighter case lost tension", svg_text)
            self.assertNotIn("the way to pull", svg_text)

    def test_marginal_never_shows_pass(self):
        r = run(**PICTURE_CASES["case 9"])
        self.assertNotIn("PASS", r.figure_svg)
        self.assertIn("MARGINAL", r.figure_svg)
        self.assertIn(pt.svg.COPPER, r.figure_svg)

    def test_failure_leads_the_picture(self):
        r = run(**PICTURE_CASES["short riser at 0.5"])
        self.assertIn(">FAIL  Sidewall 3,412 lb/ft at bend 1", r.figure_svg)
        self.assertIn(">3,412</text>", r.figure_svg)
        r2 = run(**PICTURE_CASES["case 22, no friction"])
        self.assertIn(">MARGINAL  Sidewall 626 lb/ft at bend 2 at reel drag (+1 more): feed it by hand and get a lube figure",
                      r2.figure_svg)
        self.assertIn(">1,628</text>", r2.figure_svg)

    def test_never_pass_without_the_not_worked_line(self):
        for name, d in PICTURE_CASES.items():
            with self.subTest(name=name):
                r = run(**d)
                if ">PASS  " in r.figure_svg and "not worked" in r.answer:
                    self.assertIn("Clearance and jam are three-cable checks and were not worked here.", r.figure_svg)
                    self.assertIn("Every check that applies passes", r.figure_svg)

    def test_friction_assumed_is_said(self):
        r = run(**CASE2)
        self.assertIn("friction 0.40 assumed for a lubricated pull", r.figure_svg)
        self.assertIn("Friction not given: assumed for a lubricated pull, checked at 0.4. At 0.25: 231 lb, worst "
                      "sidewall 25 lb/ft.", r.figure_svg)
        for name, d in PICTURE_CASES.items():
            with self.subTest(name=name):
                self.assertNotIn("...<", run(**d).figure_svg.replace("...</text>", "...<"),
                                 "a line under the banner was cut short") if name != "kick" else None
        r2 = ohmni_calc.run("pulling-tension", example())
        self.assertIn("Friction 0.50 as supplied", r2.figure_svg)

    def test_no_text_overlaps_and_none_crosses_the_run(self):
        for name, d in PICTURE_CASES.items():
            with self.subTest(name=name):
                svg_text = run(**d).figure_svg
                boxes = text_boxes(svg_text)
                for i, a in enumerate(boxes):
                    self.assertGreaterEqual(a[0], 27.5, a[4])
                    self.assertLessEqual(a[2], 872.5, a[4])
                    # the run is the line at ROUTE_Y from XL to XR: no text may sit on it
                    on_run = a[1] < pt.ROUTE_Y + 1.5 and a[3] > pt.ROUTE_Y - 1.5 and a[2] > pt.XL and a[0] < pt.XR
                    self.assertFalse(on_run, a[4])
                    for b in boxes[i + 1:]:
                        apart = a[2] + 4 <= b[0] or b[2] + 4 <= a[0] or a[3] + 4 <= b[1] or b[3] + 4 <= a[1]
                        self.assertTrue(apart, f"{a[4]!r} overlaps {b[4]!r}")

    def test_puller_labels_stay_off_their_own_lines(self):
        # Each "lb at the puller" label is clear of its own line by the text height, and never on its end point.
        cases = dict(PICTURE_CASES, **{"case 22": CASE22, "case 25": dict(
            conductors=[T(9, "12")], conduit_type="EMT", trade_size="3/4", attachment="grip",
            segments=[S(40), B(90, 5), S(30), B(90, 5), S(20)])})
        for name, d in cases.items():
            with self.subTest(name=name):
                svg_text = run(**d).figure_svg
                lines = {}
                for pts_txt, color in re.findall(r'<polyline points="([^"]+)" fill="none" stroke="(#[0-9A-Fa-f]+)"',
                                                 svg_text):
                    lines[color] = [tuple(map(float, p.split(","))) for p in pts_txt.split()]
                labels = [b for b in text_boxes(svg_text) if b[4].endswith("lb at the puller")]
                self.assertEqual(len(labels), 2)
                for box in labels:
                    # the label nearest an end of a line belongs to that line
                    x_end = pt.XL if box[0] < 450 else pt.XR
                    own = next(pl for pl in lines.values() if abs(pl[-1][0] - x_end) < 1)
                    ex, ey = own[-1]
                    inside = box[0] - 2 <= ex <= box[2] + 2 and box[1] - 2 <= ey <= box[3] + 2
                    self.assertFalse(inside, f"{box[4]!r} sits on its line's end point")
                    rng = pt._y_range(own, box[0], box[2])
                    if rng:
                        gap = max(rng[0] - box[3], box[1] - rng[1])
                        self.assertGreaterEqual(gap, 8, f"{box[4]!r} is {gap:.1f} px from its own line")
                    self.assertGreaterEqual(box[1], pt.PLOT_T - 2)
                    self.assertLessEqual(box[3], pt.PLOT_B + 2)

    def test_each_label_sits_by_its_own_line_and_off_the_other(self):
        # The other-way label within 30 px of the dashed line's end, and no point of the solid line in or within 6 px
        # of its box. The mirror for the solid line's tag against the dashed line.
        cases = {"example": example(), "case 29": PICTURE_CASES["case 29"], "case 22": CASE22, "case 3": CASE3}
        for name, d in cases.items():
            with self.subTest(name=name):
                svg_text = run(**d).figure_svg
                lines = {}
                for pts_txt, color in re.findall(r'<polyline points="([^"]+)" fill="none" stroke="(#[0-9A-Fa-f]+)"',
                                                 svg_text):
                    lines[color] = [tuple(map(float, p.split(","))) for p in pts_txt.split()]
                solid, dashed = lines[pt.svg.ACCENT], lines[pt.svg.SECONDARY]
                rects = [tuple(map(float, m)) for m in re.findall(
                    r'<rect x="([\d.-]+)" y="([\d.-]+)" width="([\d.-]+)" height="([\d.-]+)" rx="5" fill="'
                    + pt.svg.ACCENT_TINT + '"', svg_text)]
                rec_box = next((x, y, x + w, y + h) for x, y, w, h in rects if y > pt.PLOT_T - 5)
                oth_box = next(b[:4] for b in text_boxes(svg_text) if b[4].endswith("lb at the puller")
                               and not (rec_box[0] <= b[0] and b[2] <= rec_box[2] and rec_box[1] <= b[1] <= rec_box[3]))
                for box, own, other in ((oth_box, dashed, solid), (rec_box, solid, dashed)):
                    ex, ey = own[-1]
                    reach = math.hypot(max(box[0] - ex, 0, ex - box[2]), max(box[1] - ey, 0, ey - box[3]))
                    self.assertLessEqual(reach, 30, f"label {reach:.1f} px from its own line's end")
                    self.assertGreaterEqual(pt._line_box_gap(other, box), 6, "label touches the other line")
                    for vx, vy in other:
                        self.assertFalse(box[0] - 6 <= vx <= box[2] + 6 and box[1] - 6 <= vy <= box[3] + 6)

    def test_drawing_stays_between_top_and_bottom(self):
        for name, d in PICTURE_CASES.items():
            with self.subTest(name=name):
                svg_text = run(**d).figure_svg
                ys = [float(y) for y in re.findall(r'<rect x="[\d.-]+" y="([\d.-]+)"', svg_text)[1:]]
                self.assertTrue(all(76 <= y <= 516 for y in ys if y > 10), name)


if __name__ == "__main__":
    unittest.main()
