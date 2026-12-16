"""Trapeze weight, built to contracts/trapeze-weight.md. Every hand case on that page is a test here.

Run: python3 -m unittest discover -s tests
"""
import copy
import gzip
import json
import pathlib
import unittest

import ohmni_calc


EVIDENCE = (pathlib.Path(__file__).resolve().parent / "review_evidence" / "contract_reviews" / "trapeze-weight"
            / "second_read")
BETWEEN = "worked with every pipe between the rods; a pipe hung outside a rod needs positions"
CLEAR = "Move the heavy pipe toward the middle, or bring the rods in toward it."


def saved(name):
    """A second-read input saved as {"calculator": ..., "inputs": {...}}."""
    path = EVIDENCE / name
    raw = gzip.open(path, "rt", encoding="utf-8").read() if name.endswith(".gz") else path.read_text(encoding="utf-8")
    return json.loads(raw)["inputs"]


def run(**kw):
    return ohmni_calc.run("trapeze-weight", kw)


def run_dict(d):
    return ohmni_calc.run("trapeze-weight", d)


def example():
    return copy.deepcopy(ohmni_calc.REGISTRY["trapeze-weight"]["example"])


def loads(r):
    return r.answer["load on each rod"].split(". These")[0]


FOUR_500 = [{"size": "500", "count": 4, "material": "copper", "insulation": "THHN"}]

# Wire weights the pack computes, copper, lb per foot: 500 THHN 1.7288; #2 THHN 0.2424; 1/0 THHN 0.3862;
# #6 THHN 0.0987; #10 THHN 0.0397; #12 THHN 0.0250, XHHW-2 0.0278.
# Pipe per foot: 4 in EMT 3.93; 2 in EMT 1.48; 1 in EMT 0.67; 4 in rigid 10.30; 2 in rigid 3.50.
# Outside diameter: 4 in EMT and rigid 4.5; 2 in EMT 2.197; 1 in EMT 1.163.
# Strut per foot: single 1.9, back to back 3.8. Rods: 1/4 is 240 lb, 3/8 is 610, 1/2 is 1,130.
# PVC per foot, JM Eagle's sheet: 4" PVC 40 2.34, 3" 1.63, 2" 0.76. It loads a rod at that and holds one down at
# 0.85 x.
# Every pipe weight is times 1.05 (hardware, the light end). Every pipe's load on the hanger is times 1.25 at the
# heavy end, and at the light end of the weights (light weights on the worst hanger, for a FAIL that holds even
# there). Relief, a pipe holding a rod down, is times 0.929 if it runs through the hanger (13/14, the least a through
# hanger carries on equal spans) and times 0.375 if it ends at it.
# The heavy end of the hardware: couplings (4" EMT 4.85, 2" EMT 1.15, 1" EMT 0.40, 4" rigid 4.90 lb each, one per
# 10 ft stick) set where they load the hanger most, plus one strap (4" 1.0, 2" 0.45, 1" 0.25 lb). Couplings' worth:
# 1.0723 at 8 ft, 1.375 at 10 ft, 1.963 at 15 ft, 2.5625 at 20 ft, 1.0 at 7.4 ft and under. It replaces the 5 percent
# where it is more: extra = pipe x S x 1.25 + coupling x worth + strap - pipe x 1.05 x S x 1.25.
# At 8 ft: 4" EMT 39.3 + 5.201 + 1.0 - 41.265 = +4.236; 2" EMT 14.8 + 1.233 + 0.45 - 15.54 = +0.943;
# 1" EMT 6.7 + 0.429 + 0.25 - 7.035 = +0.344; 4" rigid 103 + 5.254 + 1.0 - 108.15 = +1.104.


class HandCases(unittest.TestCase):
    """The hand cases of the contract, in its order."""

    def test_unknown_local_spans_cannot_clear_a_rod_by_crediting_counterweight(self):
        pipes = [at("RMC", "4", x) for x in (3, 8, 60)]
        e = dict(hanger_spacing_ft=10, rod_spacing_in=48, rod_size="1/4")
        r = astra(pipes, **e)
        # Left demand is 245.6 lb before crediting the pipe overhanging by 12 in.
        self.assertEqual(r.checks[0].state, "marginal")
        self.assertIn("245.6 lb", r.answer["rod table"])
        self.assertIn("235.5 lb", r.checks[0].detail)
        self.assertIn("local spans", r.figure_svg)
        # Confirm the inboard spans only. The capacity doubt remains but a larger rod clears it.
        for pipe in pipes[:2]:
            pipe["equal_span_ft"] = 10
        self.assertEqual(astra(pipes, **e).checks[0].state, "marginal")
        self.assertEqual(astra(pipes, **dict(e, rod_size="3/8")).checks[0].state, "pass")
        pipes[2]["equal_span_ft"] = "10 ft"
        r = astra(pipes, **e)
        self.assertEqual(r.checks[0].state, "pass")
        self.assertEqual(loads(r), "left rod 235.5 lb, right rod 208.5 lb")
        pipes[2]["equal_span_ft"] = 2
        r = astra(pipes, **e)
        self.assertEqual(r.checks[0].state, "marginal")
        self.assertIn("243.6 lb", r.checks[0].detail)
        for bad in (0, 11):
            pipes[2]["equal_span_ft"] = bad
            with self.assertRaisesRegex(ValueError, "equal_span_ft"):
                astra(pipes, **e)

    def test_lift_can_depend_on_the_unconfirmed_local_spans_of_inside_pipes(self):
        pipes = [at("RMC", "4", x) for x in (3, 8, 60)]
        r = astra(pipes, hanger_spacing_ft=10, rod_spacing_in=48)
        self.assertEqual(r.checks[0].state, "marginal")
        self.assertIn("lift", r.checks[0].detail)
        self.assertIn("local spans", r.checks[0].detail)

    def test_01_example_rack(self):
        # Per foot: 4" EMT 3.93 x 1.05 + 4 x 1.7288 + 0.2424 = 4.1265 + 7.1576 = 11.2841 (two of these)
        #           2" EMT 1.48 x 1.05 + 4 x 0.3862 + 0.0987 = 3.1975; 1" EMT 0.67 x 1.05 + 6 x 0.0397 = 0.9417
        # On the hanger, x 8 x 1.25: 112.84, 112.84, 31.97, 9.42 lb.
        # Strut: -3 to 27 in (pipe edges reach only 1.75 - 1 and 18.58 + 1), 30 in, 1.9 x 30 / 12 = 4.75 lb, middle 12.
        # Heavy end, with couplings and straps: 117.08, 117.08, 32.92, 9.76 lb. Hanger 276.84 + 4.75 = 281.6 lb.
        # Right (117.08 x 4 + 117.08 x 9.5 + 32.92 x 14 + 9.76 x 18 + 4.75 x 12) / 24 = 94.8 lb. Left 186.8 lb.
        r = run_dict(example())
        self.assertEqual(loads(r), "left rod 186.8 lb, right rod 94.8 lb")
        self.assertEqual(r.answer["worst hanger carries"], "281.6 lb")
        self.assertEqual(r.answer["rod table"], "Rod within the table. Anchor, strut span, and deck NOT checked")
        self.assertEqual([c.state for c in r.checks], ["pass", "pass"])
        self.assertTrue(any(s.label == "Strut length" and s.result == "30 in" for s in r.steps))
        # Unrounded wire weights give 11.2840. The contract rounds each wire weight first and gets 11.2841.
        per_ft = [s.result for s in r.steps if s.label == 'Raceway 1: 4" EMT, pipe with hardware plus wire'][0]
        self.assertAlmostEqual(float(per_ft.split()[0]), 11.2841, delta=0.0002)
        # The answer leads with the load on each rod, and says it is for the anchor and strut tables.
        self.assertEqual(list(r.answer)[0], "load on each rod")
        self.assertIn("the numbers for the rod and its anchor", r.answer["load on each rod"])
        self.assertIn("only the listed pipes", r.answer["counted"])
        self.assertIn("rod's own weight", r.answer["not counted"])
        self.assertIn("strut longer than the pipes need", r.answer["not counted"])

    def test_02_strut_not_given_weighs_back_to_back(self):
        # Back to back 3.8 x 30 / 12 = 9.5 lb. Hanger 276.84 + 9.5 = 286.3 lb.
        # Right (2,217.2 + 9.5 x 12) / 24 = 97.1. Left 286.3 - 97.1 = 189.2.
        d = example()
        del d["strut"]
        r = run_dict(d)
        self.assertEqual(r.answer["worst hanger carries"], "286.3 lb")
        self.assertEqual(loads(r), "left rod 189.2 lb, right rod 97.1 lb")
        self.assertTrue(any(s.label == "Strut" and "back to back is weighed" in s.formula for s in r.steps))

    def test_03_one_rod(self):
        # 1.48 x 1.05 + 4 x 0.3862 = 3.0988 lb/ft. x 8 x 1.25 = 30.99, + 0.943 couplings and strap = 31.9 lb on the
        # rod. Within 610. No strut.
        rw = [{"type": "EMT", "trade_size": "2",
               "conductors": [{"size": "1/0", "count": 4, "material": "copper", "insulation": "THHN"}]}]
        r = run(raceways=rw, hanger_spacing_ft=8, rods_per_hanger=1, rod_size="3/8")
        self.assertEqual(loads(r), "one rod 31.9 lb")
        self.assertEqual(r.checks[0].state, "pass")
        # Unrounded 0.386183 gives 3.0987. The contract rounds the wire weight first and gets 3.0988.
        per_ft = [s.result for s in r.steps if s.label == 'Raceway 1: 2" EMT, pipe with hardware plus wire'][0]
        self.assertAlmostEqual(float(per_ft.split()[0]), 3.0988, delta=0.0002)
        self.assertTrue(any(s.label == "Strut" and s.result == "0 lb" for s in r.steps))

    def test_04_two_rigid_packed_toward_the_left(self):
        # Each pipe 10.30 x 1.05 + 6.9152 = 17.7302 lb/ft, x 10 x 1.25 = 221.63 lb. At 10 ft the couplings are 1.375
        # of one: 128.75 + 4.90 x 1.375 + 1.0 - 135.19 = +1.30 lb. 222.93 lb each.
        # Strut -3 to 21 in, 24 in, 3.8 lb, middle 9. Hanger 449.7 lb.
        # Right (222.93 x 3 + 222.93 x 8 + 3.8 x 9) / 18 = 138.1. Left 449.7 - 138.1 = 311.5.
        rw = [{"type": "rigid", "trade_size": "4", "conductors": FOUR_500, "position_in": p} for p in (3, 8)]
        r = run(raceways=rw, hanger_spacing_ft=10, rods_per_hanger=2, rod_size="1/2", rod_spacing_in=18,
                strut="single")
        self.assertEqual(loads(r), "left rod 311.5 lb, right rod 138.1 lb")

    def test_05_pipe_past_the_rod_lifts_the_other_rod(self):
        # Pipe 17.7302 x 8 x 1.25 = 177.30 lb, heavy end + 1.10 = 178.41. Strut -3 to 31.25: 34.25 in, 5.42 lb,
        # middle 14.125. Right (178.41 x 28 + 5.42 x 14.125) / 24 = 211.3. The pipe lifts the left rod, so the lift
        # takes it light and running through, 17.7302 x 8 x 0.929 = 131.77: left 5.42 x 9.875 / 24 - 131.77 x 4 / 24
        # = 2.23 - 21.96 = -19.7. FAIL.
        rw = [{"type": "rigid", "trade_size": "4", "conductors": FOUR_500, "position_in": 28}]
        r = run(raceways=rw, hanger_spacing_ft=8, rods_per_hanger=2, rod_size="1/2", rod_spacing_in=24,
                strut="single")
        self.assertEqual(loads(r), "left rod -19.7 lb, right rod 211.3 lb")
        self.assertTrue(any(s.label == "Strut length" and s.result == "34.25 in" for s in r.steps))
        self.assertEqual(r.checks[0].state, "fail")
        self.assertIn("rocks", r.checks[0].detail)
        self.assertIn("Move the pipes or the rods", r.checks[0].detail)
        self.assertEqual(list(r.answer)[0], "rod table")
        self.assertTrue(r.answer["rod table"].startswith("FAIL"))
        self.assertNotIn("within", r.answer["rod table"].lower())
        self.assertNotIn("PASS", r.figure_svg)
        self.assertNotIn("within the table", r.figure_svg)

    def test_06_pipe_on_a_rod_is_refused(self):
        # 4.5 / 2 = 2.25 in of pipe plus 0.375 / 2 = 0.19 in of rod need 2.44 in. At 1.5 it sits on the left rod.
        rw = [{"type": "EMT", "trade_size": "4", "conductors": [], "position_in": 1.5}]
        with self.assertRaises(ValueError) as cm:
            run(raceways=rw, hanger_spacing_ft=8, rods_per_hanger=2, rod_size="3/8", rod_spacing_in=24)
        self.assertIn("sits on the left rod", str(cm.exception))
        self.assertIn("2.25 in of pipe plus 0.19 in of rod need 2.44 in", str(cm.exception))

    def test_07_overlapping_pipes_are_refused_and_a_second_tier_is_not_covered(self):
        # 4.5 in pipes need (4.5 + 4.5) / 2 = 4.5 in between centers. At 10 and 11 they are 1 in apart.
        rw = [{"type": "EMT", "trade_size": "4", "conductors": [], "position_in": p} for p in (10, 11)]
        with self.assertRaises(ValueError) as cm:
            run(raceways=rw, hanger_spacing_ft=8, rods_per_hanger=2, rod_size="1/2", rod_spacing_in=24)
        self.assertIn("overlap", str(cm.exception))
        self.assertIn("need 4.5 in between centers", str(cm.exception))
        self.assertIn("second tier is not covered", str(cm.exception))
        # Touching is not overlapping: 10 and 14.5 runs.
        rw[1]["position_in"] = 14.5
        run(raceways=rw, hanger_spacing_ft=8, rods_per_hanger=2, rod_size="1/2", rod_spacing_in=24)

    def test_08_inputs_taken_out_are_refused(self):
        for where, key, value in (("pipe", "conduit_lb_per_100ft", 39.3), ("pipe", "od_in", 4.5),
                                  ("top", "spread", "even"), ("top", "strut_length_in", 30)):
            d = example()
            (d["raceways"][0] if where == "pipe" else d)[key] = value
            with self.assertRaises(ValueError) as cm:
                run_dict(d)
            self.assertIn(key, str(cm.exception))

    def test_09_imc_weighed_as_rigid_and_pvc_as_emt(self):
        # IMC loading a rod: rigid, 3.50 x 1.05 = 3.675 lb/ft, x 8 x 1.25 = 36.75, + couplings and strap
        # (35.0 + 1.35 x 1.0723 + 0.45 - 36.75 = +0.15) = 36.9 lb. Holding a rod down: EMT, running through,
        # 1.554 x 8 x 0.929 = 11.5 lb.
        # PVC 40 from JM Eagle's sheet, 0.76 lb/ft, loading a rod at the sheet's weight. 0.76 x 10 = 7.6
        # + 0.22 x 1.0723 + 0.45 = 8.29 against 0.76 x 1.05 x 10 = 7.98: 8.3 lb.
        # 2" PVC is supported at 5 ft (Table 352.30), so 8 ft FAILS the support check.
        r = run(raceways=[{"type": "IMC", "trade_size": "2", "conductors": []}], hanger_spacing_ft=8,
                rods_per_hanger=1, rod_size="3/8")
        self.assertEqual(loads(r), "one rod 36.9 lb")
        step = [s for s in r.steps if "weighed between EMT and rigid" in s.label]
        self.assertEqual(len(step), 1)
        self.assertIn("weighed as rigid, the heavier", step[0].formula)
        self.assertIn("weighed as EMT", step[0].formula)
        r = run(raceways=[{"type": "PVC 40", "trade_size": "2", "conductors": []}], hanger_spacing_ft=8,
                rods_per_hanger=1, rod_size="3/8")
        self.assertEqual(loads(r), "one rod 8.3 lb")
        self.assertTrue(any(s.label.endswith("weighed as PVC") for s in r.steps))
        self.assertIn("over the 5 ft support spacing of Table 352.30", r.answer["rod table"])

    def test_10_no_insulation_uses_the_heavier_and_none_is_refused(self):
        # #12 copper: THHN 0.0250, XHHW-2 0.0278. 0.67 x 1.05 + 6 x 0.0278 = 0.8703 lb/ft.
        # (Unrounded wire weight 0.027816 gives 0.8704. The contract rounds the wire first.)
        rw = [{"type": "EMT", "trade_size": "1", "conductors": [{"size": "12", "count": 6, "material": "cu"}]}]
        r = run(raceways=rw, hanger_spacing_ft=8, rods_per_hanger=1, rod_size="3/8")
        step = [s for s in r.steps if "insulation not given" in s.label]
        self.assertEqual(step[0].result, "XHHW-2, 0.0278 lb/ft")
        per_ft = [s for s in r.steps if s.label.startswith("Raceway 1: 1\" EMT, pipe")][0].result
        self.assertAlmostEqual(float(per_ft.split()[0]), 0.8703, delta=0.0002)
        for word in ("None", "uninsulated"):
            rw[0]["conductors"][0]["insulation"] = word
            with self.assertRaises(ValueError):
                run(raceways=rw, hanger_spacing_ft=8, rods_per_hanger=1, rod_size="3/8")

    def test_11_quarter_rod_at_20_feet(self):
        # Light end, the worst hanger with light weights: 26.7095 x 20 x 1.25 = 667.7 + strut 4.75 = 672.4 lb.
        # Left 447.1, over 240 by 207.1: FAIL even there. Heavy end, couplings 2.5625 of one at 20 ft: left 460.1,
        # right 231.4. EMT over 10 ft FAILS 358.30.
        d = example()
        d["rod_size"] = "1/4"
        d["hanger_spacing_ft"] = 20
        r = run_dict(d)
        self.assertEqual(loads(r), "left rod 460.1 lb, right rod 231.4 lb")
        self.assertEqual([c.state for c in r.checks][:2], ["fail", "pass"])
        self.assertIn("Over by 207.1", r.checks[0].detail)
        self.assertIn('4" EMT hung at 20 ft, over the 10 ft support spacing of 358.30(A)', r.answer["rod table"])

    def test_12_missing_wire_list_is_asked_and_empty_list_runs(self):
        d = example()
        del d["raceways"][2]["conductors"]
        with self.assertRaises(ValueError) as cm:
            run_dict(d)
        self.assertIn("conductors for raceway 3", str(cm.exception))
        d["raceways"][2]["conductors"] = []
        r = run_dict(d)
        self.assertTrue(any(s.label == 'Raceway 3: 2" EMT, an empty pipe' for s in r.steps))

    def test_13_one_rod_takes_one_pipe_and_nothing_for_two_rods(self):
        one = dict(raceways=[{"type": "EMT", "trade_size": "2", "conductors": []}], hanger_spacing_ft=8,
                   rods_per_hanger=1, rod_size="3/8")
        for key, value in (("rod_spacing_in", 24), ("strut", "single")):
            kw = copy.deepcopy(one)
            kw[key] = value
            with self.assertRaises(ValueError) as cm:
                run(**kw)
            self.assertIn(key, str(cm.exception))
            self.assertIn("one rod", str(cm.exception).lower())
        kw = copy.deepcopy(one)
        kw["raceways"][0]["position_in"] = 3
        with self.assertRaises(ValueError) as cm:
            run(**kw)
        self.assertIn("position_in", str(cm.exception))
        kw = copy.deepcopy(one)
        kw["raceways"] = kw["raceways"] * 2
        with self.assertRaises(ValueError) as cm:
            run(**kw)
        self.assertIn("One rod carries one pipe", str(cm.exception))
        self.assertIn("If each pipe hangs from its own rod, run them one at a time. If they share one rod, this "
                      "calculator does not cover it.", str(cm.exception))
        self.assertNotIn("run each pipe on its own rod", str(cm.exception))

    def test_14_no_positions_works_the_packed_bound(self):
        d = example()
        for rw in d["raceways"]:
            del rw["position_in"]
        r = run_dict(d)
        # Strut 24 + 6 = 30 in, 4.75 lb, middle 12. Heavy hanger 281.6 lb (pipes 117.08, 117.08, 32.92, 9.76).
        # Packed against the rod from 0.25 in, heaviest per inch first: 4" (26.02 lb/in) at 2.5 and 7.0,
        # 2" (14.98) at 10.3485, 1" (8.39) at 12.0285.
        # Far rod (117.08 x 2.5 + 117.08 x 7 + 32.92 x 10.3485 + 9.76 x 12.0285 + 4.75 x 12) / 24 = 67.8.
        # Each rod up to 281.6 - 67.8 = 213.8 lb. Light hanger, the worst hanger with light weights:
        # 26.7095 x 8 x 1.25 + 4.75 = 271.8, half 135.9. Within 1,130.
        self.assertEqual(loads(r), "each rod up to 213.8 lb, with the pipes packed against it, because no positions "
                                   "were given. Half the hanger at the light end of the weights is 135.9 lb. This is "
                         + BETWEEN)
        self.assertEqual(r.answer["rod table"], "Rod within the table. Anchor, strut span, and deck NOT checked")
        step = [s for s in r.steps if s.label.startswith("Split between the rods: not worked")][0]
        self.assertIn("heaviest per inch of width first. That order loads the rod the most", step.formula)
        self.assertIn(BETWEEN[0].upper() + BETWEEN[1:], step.formula)
        self.assertIn("at 2.5;", step.substitution)
        self.assertIn("at 12.0285", step.substitution)
        self.assertTrue(any(s.label.startswith("Each rod, upper bound") and s.result == "213.8 lb" for s in r.steps))
        self.assertTrue(any(s.label == "Each rod, lower bound" and s.result == "135.9 lb" for s in r.steps))
        self.assertEqual(len(r.checks), 1)
        self.assertEqual(r.checks[0].state, "pass")
        self.assertIn("213.8 lb", r.checks[0].name)
        self.assertIn("Positions were not given", r.figure_svg)
        self.assertIn(BETWEEN, r.figure_svg)
        # Positions on two of the four: refused.
        d = example()
        for rw in d["raceways"][:2]:
            del rw["position_in"]
        with self.assertRaises(ValueError) as cm:
            run_dict(d)
        self.assertIn("position_in on raceway 1, 2", str(cm.exception))

    def test_15_a_rod_with_almost_nothing_is_marginal(self):
        # Pipe 3.93 x 1.05 + 6.9152 = 11.0417 lb/ft, x 8 x 1.25 = 110.42 lb, heavy end + 4.24 = 114.65 lb.
        # Strut -3 to 51 in, 54 in, 1.9 x 54 / 12 = 8.55 lb, middle 24. Hanger 123.2 lb.
        # Right (114.65 x 3 + 8.55 x 24) / 48 = 11.4 lb, 9.3% of the hanger: MARGINAL. Left 111.8 lb.
        rw = [{"type": "EMT", "trade_size": "4", "conductors": FOUR_500, "position_in": 3}]
        r = run(raceways=rw, hanger_spacing_ft=8, rods_per_hanger=2, rod_size="1/2", rod_spacing_in=48,
                strut="single")
        self.assertEqual(loads(r), "left rod 111.8 lb, right rod 11.4 lb")
        self.assertEqual(r.answer["worst hanger carries"], "123.2 lb")
        self.assertEqual([c.state for c in r.checks], ["pass", "marginal"])
        self.assertIn("9.3%", r.checks[1].detail)
        self.assertIn(CLEAR, r.checks[1].detail)
        self.assertIn("MARGINAL", r.answer["rod table"])
        self.assertIn(CLEAR, r.answer["rod table"])
        self.assertIn("MARGINAL", r.figure_svg)
        self.assertIn(CLEAR, r.figure_svg)
        # With no strut word: back to back, 3.8 x 54 / 12 = 17.1 lb, for the loads. Hanger 131.8.
        # Right (114.65 x 3 + 17.1 x 24) / 48 = 15.7, left 116.0. The 10 percent check takes single: 9.3%, MARGINAL.
        r = run(raceways=rw, hanger_spacing_ft=8, rods_per_hanger=2, rod_size="1/2", rod_spacing_in=48)
        self.assertEqual(loads(r), "left rod 116 lb, right rod 15.7 lb")
        self.assertEqual([c.state for c in r.checks], ["pass", "marginal"])
        self.assertIn("9.3%", r.checks[1].detail)
        self.assertIn("single strut", r.checks[1].detail)
        step = [s for s in r.steps if s.label == "Strut"][0]
        self.assertIn("back to back is weighed", step.formula)
        self.assertIn("usually single", step.formula)

    def test_16_wire_that_cannot_fit_is_refused(self):
        # Four 500 THHN 4 x 0.7073 = 2.83 sq in in a 2" rigid, pi / 4 x 2.083^2 = 3.41 sq in inside: 83 percent.
        with self.assertRaises(ValueError) as cm:
            run(raceways=[{"type": "rigid", "trade_size": "2", "conductors": FOUR_500}], hanger_spacing_ft=8,
                rods_per_hanger=1, rod_size="1/2")
        self.assertIn("2.83 sq in of wire in a pipe 3.41 sq in inside, 83 percent", str(cm.exception))
        self.assertIn("trade size", str(cm.exception))

    def test_17_row_insulation_wins_over_the_top(self):
        # Ground weighed bare: #6 bare 0.0846 lb/ft, under the 0.0987 THHN weight.
        rw = [{"type": "EMT", "trade_size": "2",
               "conductors": [{"size": "1/0", "count": 4, "material": "cu"},
                              {"size": "6", "count": 1, "material": "cu", "insulation": "bare"}]}]
        r = run(raceways=rw, insulation="THHN", hanger_spacing_ft=8, rods_per_hanger=1, rod_size="3/8")
        step = [s for s in r.steps if "pipe with hardware" in s.label][0]
        self.assertIn("(6 cu bare)", step.substitution)
        self.assertIn("(1/0 cu THHN)", step.substitution)

    def test_18_notes_and_underscore_keys_are_refused(self):
        for where, key in (("top", "notes"), ("pipe", "comment"), ("top", "_extra_load_lb")):
            d = example()
            (d["raceways"][0] if where == "pipe" else d)[key] = 50 if key.startswith("_") else "on the roof"
            with self.assertRaises(ValueError) as cm:
                run_dict(d)
            self.assertIn("reads no notes", str(cm.exception))

    def test_19_quarter_rod_at_15_feet_fails_with_the_125(self):
        # Light end, the worst hanger with light weights: 26.7095 x 15 x 1.25 = 500.8 + 4.75 = 505.5 lb. Left 335.9,
        # over 240 by 95.9: FAIL even there. Heavy end, couplings 1.963 of one at 15 ft: left 346.4, right 174.5.
        # The build before the first review read 239.4 lb for this rack.
        d = example()
        d["rod_size"] = "1/4"
        d["hanger_spacing_ft"] = 15
        r = run_dict(d)
        self.assertEqual(loads(r), "left rod 346.4 lb, right rod 174.5 lb")
        self.assertIn("left rod 335.9 lb even at the light end of the weights", r.answer["rod table"])
        self.assertEqual(r.checks[0].state, "fail")

    def test_20_pipes_wider_than_the_rods_with_no_positions(self):
        # Four 4" EMT, 4 x 4.5 = 18 in of pipe. 12 - 0.5 = 11.5 in between 1/2 in rods.
        with self.assertRaises(ValueError) as cm:
            run(raceways=[{"type": "EMT", "trade_size": "4", "conductors": []} for _ in range(4)],
                hanger_spacing_ft=8, rods_per_hanger=2, rod_size="1/2", rod_spacing_in=12)
        self.assertIn("18 in of pipe", str(cm.exception))
        self.assertIn("11.5 in between the rods", str(cm.exception))

    def _example_no_positions(self, **kw):
        d = example()
        for rw in d["raceways"]:
            del rw["position_in"]
        d.update(kw)
        return run_dict(d)

    def test_21_feeder_rack_on_3_8_rod_with_no_positions_is_within(self):
        # The reader's R11. Heavy end at 10 ft (couplings 1.375 of one): 4" 141.05 + 5.21 = 146.26 lb each,
        # 2" 39.97 + 1.11 = 41.07 lb each. Strut 36 in, 5.7 lb, middle 15. Hanger 672.9.
        # Packed from 0.1875: 4" at 2.4375, 6.9375, 11.4375, 15.9375; 2" at 19.286, 21.483. Far rod 237.8.
        # Each rod up to 435.1 lb. Within 610. (Before the couplings and straps: 419.9.)
        r = run_dict(saved("f3_R11_plain.json"))
        self.assertTrue(loads(r).startswith("each rod up to 435.1 lb, with the pipes packed against it"))
        self.assertEqual(r.answer["rod table"], "Rod within the table. Anchor, strut span, and deck NOT checked")
        self.assertEqual(r.checks[0].state, "pass")

    def test_22_bound_over_the_table_and_half_under_is_marginal(self):
        # Heavy hanger 350.5. Packed from 0.125: 4" at 2.375, 6.875; 2" at 10.2235; 1" at 11.9035. Up to 268.2,
        # over 240. Half the light hanger (26.7095 x 10 x 1.25 + 4.75 = 338.6) / 2 = 169.3, under 240. MARGINAL.
        r = self._example_no_positions(rod_size="1/4", hanger_spacing_ft=10)
        self.assertTrue(loads(r).startswith("each rod up to 268.2 lb"))
        self.assertEqual(r.checks[0].state, "marginal")
        self.assertIn("up to 268.2 lb if the heavy pipes sit against one rod", r.checks[0].detail)
        self.assertIn("Give each pipe's position", r.checks[0].detail)
        self.assertTrue(r.answer["rod table"].startswith("Rod MARGINAL: each rod up to 268.2 lb if the heavy pipes "
                                                         "sit against one rod"))
        self.assertIn("MARGINAL", r.figure_svg)

    def test_23_half_the_hanger_over_the_table_fails(self):
        # Light hanger, the worst hanger with light weights: 26.7095 x 20 x 1.25 + 4.75 = 672.4. Half 336.2, over
        # 240 by 96.2: FAIL. Heavy end, up to 530.5.
        r = self._example_no_positions(rod_size="1/4", hanger_spacing_ft=20)
        self.assertEqual(r.checks[0].state, "fail")
        self.assertIn("Over by 96.2 lb", r.checks[0].detail)
        self.assertEqual(list(r.answer)[0], "rod table")
        self.assertTrue(r.answer["rod table"].startswith("FAIL: the heavier rod at least 336.2 lb, half the hanger"))
        self.assertTrue(loads(r).startswith("each rod up to 530.5 lb"))
        self.assertNotIn("within the table", r.figure_svg)

    def test_24_lift_with_no_strut_word_asks_which_strut(self):
        # Strut 32.199 in, middle 13.0993. Pipe 3.0988 x 8 x 0.929 = 23.03 lb light running through, 31.93 heavy,
        # 9.30 if it ends here. With the pipe light and running through, left = -23.03 x 3.1 / 24 + strut x 10.9007
        # / 24: single 5.098 lb, 2.32 - 2.97 = -0.7, lifts; back to back 10.196 lb, 4.63 - 2.97 = +1.7, holds. The
        # strut was not given and the two disagree: MARGINAL, ask which strut. The left rod's most, with the pipe
        # ending here and back to back: 4.63 - 9.30 x 3.1 / 24 = 3.4 lb.
        r = run_dict(saved("f2_out_EMT2_1_x27.1_nostrut.json"))
        self.assertEqual(loads(r), "left rod 3.4 lb, right rod 41.6 lb")
        self.assertEqual(r.checks[0].state, "marginal")
        self.assertIn("lifts 0.7 lb with the single strut and holds 1.7 lb with the back to back strut",
                      r.checks[0].detail)
        self.assertTrue(r.answer["rod table"].startswith("Rod MARGINAL: the left rod lifts with the single strut"))
        self.assertIn("Ask which strut is on the rack", r.answer["rod table"])
        # Named single, a FAIL.
        r = run_dict(saved("f2_out_EMT2_1_x27.1_single.json"))
        self.assertTrue(r.answer["rod table"].startswith("FAIL: left rod lifted 0.7 lb. The rack rocks"))

    def test_25_fill_warning_says_what_the_wire_was_sized_as(self):
        # 16 x pi/4 x 0.152^2 = 0.290 of pi/4 x 0.824^2 = 0.533: 54 percent. As THHN 0.130: 39.8 percent, no warning.
        r = run_dict(saved("f8_fill_34emt_16x12_None.json"))
        warn = [w for w in r.warnings if "percent full" in w]
        self.assertEqual(len(warn), 1)
        self.assertIn("54 percent full", warn[0])
        self.assertIn("#12 sized as XHHW-2, the larger wire, because the insulation was not given", warn[0])
        r = run_dict(saved("f8_fill_34emt_16x12_THHN.json"))
        self.assertFalse(any("percent full" in w for w in r.warnings))

    def test_26_rhw2_use2_thw_refused_by_name(self):
        for name in ("RHW-2", "USE-2", "THW"):
            for where in ("top", "row"):
                with self.assertRaises(ValueError) as cm:
                    run_dict(saved(f"f9_ins_{where}_{name}.json"))
                msg = str(cm.exception)
                self.assertIn(f"no weight for {name}", msg)
                self.assertIn("THHN, THWN-2, XHHW-2, and bare", msg)
                self.assertNotIn("jacket", msg)


class SecondRead(unittest.TestCase):
    """The second reader's saved inputs, run for the answer each ruling calls for."""

    def test_f1_no_positions_says_it_is_worked_between_the_rods(self):
        for name in ("f1_hc5_no_pos.json", "f1_mix_no_pos.json"):
            r = run_dict(saved(name))
            self.assertIn(BETWEEN, r.answer["load on each rod"])
            self.assertIn(BETWEEN, [s for s in r.steps if s.label.startswith("Split between")][0].formula.lower())
            self.assertIn(BETWEEN, r.figure_svg)
        # The same racks with their positions show the lift.
        for name in ("f1_hc5_with_pos.json", "f1_mix_with_pos.json"):
            r = run_dict(saved(name))
            self.assertTrue(r.answer["rod table"].startswith("FAIL: left rod lifted"))

    def test_f1_talk_asks_about_a_pipe_outside_the_rods(self):
        talk = " ".join(ohmni_calc.REGISTRY["trapeze-weight"]["talk"])
        self.assertIn("Is every pipe between the two rods, or does any pipe hang outside a rod on the strut's tail? If "
                      "any is outside, I need each pipe's position.", talk)
        self.assertIn("read each one back to you in inches", talk)

    def test_f2_hc15_strut_not_said_is_marginal(self):
        r = run_dict(saved("f2_hc15_strut_not_said.json"))
        self.assertEqual([c.state for c in r.checks], ["pass", "marginal"])
        self.assertIn("9.3%", r.checks[1].detail)

    def test_f3_feeder_racks_with_no_positions(self):
        # The reader's own statics gave 419.9 lb on R11 and 439.2 lb on R9 before the couplings and straps. With them,
        # 435.1 and 455.3. Both within 610.
        for name, up in (("f3_R11_plain.json", "435.1"), ("f3_R9.json", "455.3")):
            r = run_dict(saved(name))
            self.assertTrue(loads(r).startswith(f"each rod up to {up} lb"))
            self.assertEqual(r.checks[0].state, "pass")
        # With positions spread across the strut, R11 reads 387.8 and 285.1 lb (374.2 and 275.7 before the
        # couplings and straps).
        r = run_dict(saved("f3_R11_feeder_rack_pos.json"))
        self.assertEqual(loads(r), "left rod 387.8 lb, right rod 285.1 lb")

    def test_f4_marginal_names_what_clears_it(self):
        r = run_dict(saved("f4_hc15_single.json"))
        self.assertEqual(r.checks[1].state, "marginal")
        self.assertIn(CLEAR, r.checks[1].detail)
        r = run_dict(saved("f4_hc15_x3.5.json"))
        self.assertEqual([c.state for c in r.checks], ["pass", "pass"])

    def test_f5_one_pipe_given_in_feet_runs(self):
        # Nothing can catch a single pipe at 1.5 meaning 1.5 ft. The contract says so and TALK reads back in inches.
        r = run_dict(saved("f5_feet_EMT2_1.5.json"))
        self.assertEqual(loads(r), "left rod 39.7 lb, right rod 4.9 lb")

    def test_n1_the_note_names_the_strut_actually_used(self):
        # Strut middle past the right rod, strut not named. The back to back strut leaves the left rod less, and every
        # line that uses it says so. Since the outside review the lift FAILS only at the light end of the weights:
        # with the rigid's couplings and strap holding it down the left rod keeps 8.9 lb, so it is MARGINAL. With
        # the rigid at its light weight running through (17.7302 x 10 x 0.929 = 164.71) and the outboard 1" EMT at its
        # heavy one (9.18): 164.71 x 3.25 / 12 - 9.18 x 45.75 / 12 - 19.74 (back to back, 62.33 in) x 16.166 / 12
        # = 44.61 - 34.98 - 26.59 = -17.0, it lifts 17 lb.
        r = run_dict(saved("n1_midout_left_notsaid.json"))
        b2b = ("with the back to back strut, which leaves this rod the smaller share of the hanger, because the strut "
               "was not given and its middle sits past the right rod")
        self.assertEqual([c.state for c in r.checks], ["marginal", "pass"])
        self.assertIn("can lift 17 lb, " + b2b, r.checks[0].detail)
        self.assertNotIn("single strut", r.answer["rod table"] + r.checks[0].detail)
        self.assertTrue(any(s.label == "Left rod: lift and 10 percent checks use back to back" for s in r.steps))
        self.assertIn("Back to back strut, its middle past the right rod. ", r.figure_svg)
        self.assertNotIn("Single strut", r.figure_svg)
        # If the rigid ends at this hanger, the left rod lifts 18.8 lb: MARGINAL, the run-through reason.
        r = run_dict(saved("n1_midout_share_notsaid.json"))
        self.assertEqual([c.state for c in r.checks], ["marginal", "pass"])
        self.assertIn('If the 4" rigid ends here it lifts 18.8 lb, ' + b2b, r.checks[0].detail)
        self.assertIn("Back to back strut, its middle past the right rod. Move the outboard pipe in", r.figure_svg)
        # Its usual case still names the single strut.
        r = run_dict(saved("f2_hc15_strut_not_said.json"))
        self.assertIn("with the single strut, because the strut was not given", r.checks[1].detail)
        self.assertIn("Single strut, because the strut was not given. " + CLEAR, r.figure_svg)

    def test_p1_back_to_back_reason_is_its_effect_and_only_near_the_line(self):
        # Ordinary racks, strut not named, middle between the rods, no rod near the lift or 10 percent line:
        # no per-rod strut step, and nothing says the middle sits past a rod.
        for name in ("p1_J1.json", "p1_J4b.json", "p1_J5.json", "p1_J6.json"):
            r = run_dict(saved(name))
            self.assertFalse(any("use back to back" in s.label for s in r.steps), name)
            self.assertFalse(any("sits past" in s.formula for s in r.steps), name)
            self.assertFalse(any("sits past" in c.detail for c in r.checks), name)
        # J6 is MARGINAL on the single strut and says so.
        r = run_dict(saved("p1_J6.json"))
        self.assertIn("8.7% of the hanger, with the single strut", r.checks[1].detail)
        # The edge rack: middle between the rods. Since the outside review its right rod is decided by the pipe that
        # holds it down: if the 4" rigid ends at this hanger it lifts 2.8 lb, with the single strut. MARGINAL with
        # that reason, no claim that the middle sits past a rod, and no back to back step, because that case did not
        # take back to back.
        r = run_dict(saved("p1_mid_inside_light_rod.json"))
        self.assertEqual([c.state for c in r.checks], ["pass", "marginal"])
        self.assertIn('If the 4" rigid ends here it lifts 2.8 lb, with the single strut', r.checks[1].detail)
        self.assertNotIn("sits past", r.checks[1].detail + r.answer["rod table"])
        self.assertFalse(any("use back to back" in s.label for s in r.steps))

    def test_no_positions_picture_says_between_the_rods_under_the_headline(self):
        r = run_dict(saved("f3_R11_plain.json"))
        self.assertIn("Positions were not given. Each rod up to 435 lb, with the pipes packed against it. Worked with "
                      "every pipe between the rods.", r.figure_svg)
        self.assertIn("Pipes placed for the picture only: " + BETWEEN + ".", r.figure_svg)


def astra(raceways, **kw):
    """Astra's racks: two 3/8 in rods 24 in apart, single strut, 8 ft hangers unless changed."""
    d = dict(raceways=raceways, hanger_spacing_ft=8, rods_per_hanger=2, rod_size="3/8", rod_spacing_in=24,
             strut="single")
    d.update(kw)
    return run_dict(d)


def at(kind, size, x=None, loaded=False):
    d = {"type": kind, "trade_size": size, "conductors": FOUR_500 if loaded else []}
    if x is not None:
        d["position_in"] = x
    return d


class AstraReview(unittest.TestCase):
    """The outside review by GPT-6 Astra, 2026-11-20: one test per finding, Astra's own inputs."""

    def test_outboard_rack_cannot_pass_on_unsourced_pvc_counterweight(self):
        # The old 1.989 lb/ft lower estimate gave a clean pass here. JM Eagle's September 2026
        # submittal lists 1.670 lb/ft for the same size and schedule in its cellular-core product.
        pipes = [at("PVC40", "4", x) for x in (3, 8, 13, 18)] + [at("EMT", "4", 27.8)]
        for pipe in pipes:
            pipe["equal_span_ft"] = 6
        r = astra(pipes, hanger_spacing_ft=6)
        self.assertEqual(r.checks[0].state, "marginal")
        self.assertIn("can lift", r.answer["rod table"])
        step = next(s for s in r.steps if s.label == "PVC balancing weight")
        self.assertEqual(step.result, "conductor weight only")

    def test_1_pvc_is_weighed_as_pvc_and_the_rack_rocks(self):
        # Three empty 4" PVC 40 at 3, 8, 13 and a loaded 4" EMT, 7 ft. Astra had the EMT at 36; with relief from a
        # pipe running through taken at 0.929, at 36 in the rod keeps 10.5 lb and is not a FAIL, so the EMT sits at 40.
        # PVC 2.34 lb/ft, heavy 20.475 + 0.90 + 1.0 = 22.38. EMT light running through 11.0417 x 7 x 0.929 = 71.80.
        # Strut -3 to 43.25: 46.25 in, 7.32 lb, middle 20.125.
        # Left, even with the PVC at its heavy end and the EMT at its light end: 22.38 x (21 + 16 + 11) / 24
        # - 71.80 x 16 / 24 + 7.32 x 3.875 / 24 = 44.75 - 47.87 + 1.18 = -1.9 lb. FAIL.
        r = astra([at("PVC40", "4", x) for x in (3, 8, 13)] + [at("EMT", "4", 40, True)], hanger_spacing_ft=7)
        self.assertEqual(r.checks[0].state, "fail")
        self.assertTrue(r.answer["rod table"].startswith("FAIL: left rod lifted 1.9 lb. The rack rocks"))
        self.assertTrue(any(s.label == 'Raceway 1: 4" PVC schedule 40 weighed as PVC' for s in r.steps))

    def test_2_a_pipe_that_ends_here_holds_far_less(self):
        # Two loaded 4" rigid at 3 and 34. As built 83.1 and 277.9, clean. Rigid at 8 ft: light running through
        # 17.7302 x 8 x 0.929 = 131.77, heavy 178.41, ending here 17.7302 x 8 x 0.375 = 53.19. Strut -3 to 37.25: 40.25 in, 6.37 lb, middle 17.125.
        # Left with the inboard pipe ending here and the outboard one running through:
        # 53.19 x 21 / 24 - 178.41 x 10 / 24 + 6.37 x 6.875 / 24 = 46.54 - 74.34 + 1.83 = -26.0 lb. MARGINAL.
        # With both running through (the inboard heavy, the outboard light) it keeps 156.11 - 131.77 x 10 / 24 + 1.83
        # = 103.0 lb, so it is not a FAIL.
        r = astra([at("RMC", "4", 3, True), at("RMC", "4", 34, True)])
        self.assertEqual([c.state for c in r.checks], ["marginal", "pass"])
        self.assertIn("holds only if the pipes on the other side run through this hanger", r.checks[0].detail)
        self.assertIn('If the 4" rigid ends here it lifts 26 lb', r.checks[0].detail)
        self.assertIn("Move the outboard pipe in, or add a third rod", r.checks[0].detail)

    def test_3_couplings_and_straps_have_a_heavy_end(self):
        # Eight empty 4" EMT at 3 to 38, 46 in rods, 10 ft, 1/4 in rod. Light: 3.93 x 1.05 x 12.5 = 51.58 each.
        # Heavy: 49.125 + 4.85 x 1.375 + 1.0 = 56.79 each. Levers on the left rod add to (8 x 46 - 164) / 46 = 4.435.
        # Strut -3 to 49: 52 in, 8.23 lb, middle 23. Left light 51.58 x 4.435 + 4.12 = 232.9; heavy 56.79 x 4.435
        # + 4.12 = 256.0. Over 240 only at the heavy end: MARGINAL, naming the couplings and straps.
        r = astra([at("EMT", "4", x) for x in (3, 8, 13, 18, 23, 28, 33, 38)], rod_spacing_in=46, hanger_spacing_ft=10,
                  rod_size="1/4")
        self.assertEqual(r.checks[0].state, "marginal")
        self.assertIn("256 lb at the heavy end of the weights", r.checks[0].detail)
        self.assertIn("232.9 lb at the light end, within it", r.checks[0].detail)
        self.assertIn("couplings and straps", r.checks[0].detail)

    def test_4_no_positions_judges_the_far_rod_too(self):
        # One loaded 4" EMT, 48 in rods, no position. Packed against the left rod at 0.1875 + 2.25 = 2.4375, lever
        # on the right rod 0.0508. Heavy pipe 114.65, single strut 8.55 at the middle. Right rod
        # 114.65 x 0.0508 + 8.55 x 0.5 = 10.1 lb, / 123.2 = 8.2% of the hanger: MARGINAL, give positions.
        r = astra([at("EMT", "4", None, True)], rod_spacing_in=48)
        self.assertEqual(r.checks[0].state, "marginal")
        self.assertIn("as little as 10.1 lb, 8.2% of the hanger", r.checks[0].detail)
        self.assertIn("Give each pipe's position", r.checks[0].detail)

    def test_5_pvc_weight_is_not_a_fail(self):
        # Four loaded 4" PVC 40 at 3, 8, 13, 18, 30 in rods, 7 ft, 1/4 in rod. As built 254.0 lb FAIL with PVC as EMT.
        # PVC: light (2.34 x 0.85 x 1.05 + 6.9152) x 7 x 0.929 = 58.55, heavy (2.457 + 6.9152) x 8.75 = 82.007
        # + 0.876 couplings and strap = 82.88. Levers (120 - 42) / 30 = 2.6. Strut 36 in, 5.7 lb.
        # Left heavy 82.88 x 2.6 + 2.85 = 218.3 (218.35 from the rounded wire weight), within 240.
        r = astra([at("PVC40", "4", x, True) for x in (3, 8, 13, 18)], rod_spacing_in=30, hanger_spacing_ft=7,
                  rod_size="1/4")
        self.assertEqual(loads(r), "left rod 218.3 lb, right rod 118.9 lb")
        self.assertEqual(r.checks[0].state, "pass")

    def test_6_close_supports_run(self):
        # 9 in spacing runs: 1" EMT empty, 0.67 x 0.75 x 1.25 = 0.63 + one coupling 0.40 + strap 0.25 = 1.28 lb.
        r = astra([at("EMT", "1", 12)], hanger_spacing_ft=0.75)
        self.assertIn('1" EMT 1.3 lb at 12 in', r.answer["for the strut"])
        self.assertEqual(run_dict(dict(raceways=[at("EMT", "1", 12)], hanger_spacing_ft=0.5, rods_per_hanger=2,
                                       rod_size="3/8", rod_spacing_in=24)).checks[0].state, "pass")
        with self.assertRaises(ValueError) as cm:
            astra([at("EMT", "1", 12)], hanger_spacing_ft=0.2)
        self.assertIn("resting on its supports, not spanning between them", str(cm.exception))
        self.assertNotIn("inches (96", str(cm.exception))

    def test_7_support_spacing_is_checked_against_the_code(self):
        # 1" PVC at 10 ft: Table 352.30 gives 3 ft. FAIL.
        r = astra([at("PVC40", "1", 12)], hanger_spacing_ft=10)
        self.assertTrue(r.answer["rod table"].startswith('FAIL: 1" PVC schedule 40 hung at 10 ft, over the 3 ft '
                                                         "support spacing of Table 352.30"))
        # 4" rigid at 12 ft: over 10 ft (344.30(B)(1)), within 20 ft on a straight run with threaded couplings.
        r = astra([at("RMC", "4", 12)], hanger_spacing_ft=12)
        sup = [c for c in r.checks if c.name.startswith("Support spacing")]
        self.assertEqual([c.state for c in sup], ["marginal"])
        self.assertIn("straight run with threaded couplings", sup[0].detail)
        # 4" EMT at 12 ft FAILS 358.30(A).
        r = astra([at("EMT", "4", 12)], hanger_spacing_ft=12)
        self.assertIn("over the 10 ft support spacing of 358.30(A)", r.answer["rod table"])
        # EMT at 10 ft is within, and says so in a step.
        r = astra([at("EMT", "4", 12)], hanger_spacing_ft=10)
        self.assertTrue(any(s.label == "Support spacing" and s.result == "within for every pipe" for s in r.steps))

    def test_8_rod_loads_are_for_the_rod_and_anchor_the_strut_gets_the_pattern(self):
        # One loaded 4" EMT at 24 on 48 in rods. Each rod (114.65 + 8.55) / 2 = 61.6 lb: for the rod and its anchor.
        # The strut gets the pipe's 114.7 lb at 24 in, and a load at the middle bends it twice as hard as the same load
        # spread out.
        r = astra([at("EMT", "4", 24, True)], rod_spacing_in=48)
        self.assertEqual(r.answer["load on each rod"], "left rod 61.6 lb, right rod 61.6 lb. These are the numbers "
                                                       "for the rod and its anchor")
        self.assertIn('4" EMT 114.7 lb at 24 in', r.answer["for the strut"])
        self.assertIn("a load at the middle of the strut bends it twice as hard as the same load spread along it",
                      r.answer["for the strut"])
        self.assertNotIn("strut maker", r.answer["load on each rod"])


class AstraConfirmingRead(unittest.TestCase):
    """Astra's confirming read, 2026-11-20: one test per new finding, Astra's own inputs."""

    def test_1_relief_from_an_outboard_pipe_is_taken_light(self):
        # Two loaded 4" rigid at 3 and 8, a loaded 4" EMT at 28, 1/4 in rod. Astra hung it at 7.4 ft; with the EMT's
        # relief taken at 0.929 for a pipe running through, 7.4 ft is over even then (244.2), so it hangs at 7.2 ft.
        # Couplings 1.0 of one at 7.2 ft. Rigid heavy 17.7302 x 9 + 4.90 x 1.0 + 1.0 - 10.30 x 9 x 0.05 = 160.84.
        # EMT light running through 11.0417 x 7.2 x 0.929 = 73.86, ending here 11.0417 x 7.2 x 0.375 = 29.81.
        # Strut 34.25 in, 5.42 lb, middle 14.125. Left with the EMT running through:
        # 160.84 x (21 + 16) / 24 + 5.42 x 9.875 / 24 - 73.86 x 4 / 24 = 247.96 + 2.23 - 12.31 = 237.9, within 240.
        # With the EMT ending here: 247.96 + 2.23 - 29.81 x 4 / 24 = 245.2, over. MARGINAL, the run-through reason.
        # Right (160.84 x 11 + 103.46 x 28 + 5.42 x 14.125) / 24 = 197.6.
        r = astra([at("RMC", "4", 3, True), at("RMC", "4", 8, True), at("EMT", "4", 28, True)], hanger_spacing_ft=7.2,
                  rod_size="1/4")
        self.assertEqual(r.checks[0].state, "marginal")
        self.assertIn('245.2 lb if the 4" EMT on the other side ends at this hanger', r.checks[0].detail)
        self.assertIn("237.9 lb if it runs through, within it", r.checks[0].detail)
        self.assertIn("holds only if the pipes on the other side run through this hanger", r.checks[0].detail)
        self.assertEqual(loads(r), "left rod 245.2 lb, right rod 197.6 lb")
        # Moving the outboard EMT in loads this rod more (261.1 lb at 21.5 in), so the overload doubt never
        # offers it. It names a larger rod, or the heavy pipes toward the middle.
        for text in (r.checks[0].detail, r.answer["rod table"]):
            self.assertNotIn("move the outboard pipe in", text.lower())
            self.assertIn("A larger rod clears it, or move the heavy pipes toward the middle and run it again", text)

    def test_2_pvc_weights_from_the_sheet_or_with_a_margin(self):
        # Five loaded 3" PVC 40 at 3 to 19, 40.5 in rods, 6 ft, 1/4 in rod. 3" schedule 40 from JM Eagle, 1.63 lb/ft:
        # heavy 1.63 x 6 x 1.25 = 12.225 + 0.55 + 0.7 = 13.475 against 12.836 at the 5 percent, so +0.64;
        # with the wire (1.7115 + 6.9151) x 7.5 = 64.70, heavy 65.34. Light, 0.85 x on the worst hanger:
        # (1.63 x 0.85 x 1.05 + 6.9151) x 7.5 = 62.77. Levers on the left add to 3.642.
        # Strut -3 to 43.5: 46.5 in, single 7.36 lb, middle 20.25. Left heavy 65.34 x 3.642 + 3.68 = 241.6, over 240;
        # light 62.77 x 3.642 + 3.68 = 232.3, within. MARGINAL.
        r = astra([at("PVC40", "3", x, True) for x in (3, 7, 11, 15, 19)], rod_spacing_in=40.5, hanger_spacing_ft=6,
                  rod_size="1/4")
        self.assertEqual(r.checks[0].state, "marginal")
        self.assertIn("241.6 lb at the heavy end of the weights", r.checks[0].detail)
        self.assertIn("232.3 lb at the light end", r.checks[0].detail)
        # Ordinary hangers retain the sheet weight and the 0.85 low planning estimate.
        # 2" PVC 40: 0.76 and 0.76 x 0.85 = 0.646 lb/ft.
        r = astra([at("PVC40", "2", 12)])
        step = [s for s in r.steps if s.label.endswith("weighed as PVC")][0]
        self.assertIn("JM Eagle's published sheet", step.formula)
        self.assertIn("low estimate uses 0.85 times it for ordinary hangers", step.formula)
        self.assertEqual(step.result, "0.760 and 0.646 lb/ft")

    def test_3_spacing_down_to_a_quarter_foot(self):
        # 5 in spacing runs: 1" EMT 0.67 x 0.4167 x 1.25 = 0.35 + coupling 0.40 + strap 0.25 = 1.0 lb.
        r = astra([at("EMT", "1", 12)], hanger_spacing_ft=5 / 12)
        self.assertIn('1" EMT 1 lb at 12 in', r.answer["for the strut"])
        astra([at("EMT", "1", 12)], hanger_spacing_ft=0.25)
        with self.assertRaises(ValueError):
            astra([at("EMT", "1", 12)], hanger_spacing_ft=0.24)

    def test_4_an_unknown_strut_cannot_make_a_lift_fail(self):
        # One 2" EMT with four 1/0 at 27.1, 1/2 in rods, strut not given. Single: left -1.7. Back to back: +0.6.
        d = saved("f2_out_EMT2_1_x27.1_nostrut.json")
        d["rod_size"] = "1/2"
        r = run_dict(d)
        self.assertEqual(r.checks[0].state, "marginal")
        self.assertIn("Ask which strut is on the rack", r.checks[0].detail)
        self.assertFalse(r.answer["rod table"].startswith("FAIL"))


class Chicago(unittest.TestCase):
    """The City of Chicago's amendments. Only one reaches this calculator: PVC's uses are limited (352.10 as
    amended, 352.12(F)). Weights, Chapter 9, and the support spacing articles are unchanged."""

    PVC = dict(raceways=[{"type": "PVC40", "trade_size": "2", "conductors": [], "position_in": 12}],
               hanger_spacing_ft=5, rods_per_hanger=2, rod_size="3/8", rod_spacing_in=24, strut="single")

    def test_pvc_gets_chicagos_limits_and_the_same_verdict(self):
        # 2" PVC 40 empty at 12 in, 5 ft: 0.76 x 5 x 1.25 = 4.75 + 0.22 x 1.0 + 0.45 = 5.42 lb against
        # 0.76 x 1.05 x 6.25 = 4.99, so 5.42. Strut 30 in, 4.75 lb. Each rod (5.42 + 4.75) / 2 = 5.1 lb.
        # The same numbers and verdict on and off a Chicago run; on it, the limits are said.
        off = run_dict(copy.deepcopy(self.PVC))
        on = ohmni_calc.run("trapeze-weight", dict(copy.deepcopy(self.PVC), jurisdiction="chicago"))
        self.assertEqual(loads(on), loads(off))
        self.assertEqual(loads(on), "left rod 5.1 lb, right rod 5.1 lb")
        self.assertEqual(on.answer["rod table"], off.answer["rod table"])
        self.assertEqual([c.state for c in on.checks], [c.state for c in off.checks])
        self.assertIn("is limited: underground, in cinder fill", on.answer["in Chicago"])
        self.assertIn("352.10 as amended", on.answer["in Chicago"])
        self.assertTrue(any(w.startswith("City of Chicago: PVC is limited") for w in on.warnings))
        self.assertNotIn("Chicago", on.answer)
        self.assertNotIn("in Chicago", off.answer)
        self.assertFalse(any("Chicago" in w for w in off.warnings))
        self.assertFalse(any("Chicago" in str(v) for v in off.answer.values()))

    def test_steel_rack_in_chicago_is_unchanged(self):
        # The example rack, all EMT: nothing Chicago changes reaches it. Left 186.8, right 94.8 either way, and the
        # answer says Chicago adopts these sections without change.
        on = ohmni_calc.run("trapeze-weight", dict(example(), jurisdiction="chicago"))
        self.assertEqual(loads(on), "left rod 186.8 lb, right rod 94.8 lb")
        self.assertNotIn("in Chicago", on.answer)
        self.assertIn("without change", on.answer["Chicago"])


class Inputs(unittest.TestCase):
    """The rest of what the contract takes, how it reads it, and what it refuses."""

    def test_must_haves_are_asked(self):
        rw = [{"type": "EMT", "trade_size": "2", "conductors": []}]
        for drop in ("raceways", "hanger_spacing_ft", "rods_per_hanger", "rod_size"):
            kw = dict(raceways=rw, hanger_spacing_ft=8, rods_per_hanger=1, rod_size="3/8")
            del kw[drop]
            with self.assertRaises(ValueError) as cm:
                run(**kw)
            self.assertIn(drop, str(cm.exception))
        with self.assertRaises(ValueError) as cm:
            run(raceways=rw, hanger_spacing_ft=8, rods_per_hanger=2, rod_size="3/8")
        self.assertIn("rod_spacing_in", str(cm.exception))
        self.assertNotIn("rename", str(cm.exception).lower())

    def test_every_wire_row_needs_size_count_and_material(self):
        for row in ({"size": "1/0", "count": 4},
                    {"size": "1/0", "count": 4, "material": "co"},
                    {"count": 4, "material": "cu"},
                    {"size": "1/0", "material": "cu"},
                    {"size": "1/0", "count": 201, "material": "cu"}):
            with self.assertRaises(ValueError):
                run(raceways=[{"type": "EMT", "trade_size": "2", "conductors": [row]}], hanger_spacing_ft=8,
                    rod_size="1/2", rods_per_hanger=1)

    def test_material_or_insulation_on_the_pipe_is_refused(self):
        row = {"size": "1/0", "count": 4, "material": "cu"}
        for key, value in (("material", "cu"), ("insulation", "THHN")):
            with self.assertRaises(ValueError) as cm:
                run(raceways=[{"type": "EMT", "trade_size": "2", key: value, "conductors": [row]}],
                    hanger_spacing_ft=8, rod_size="1/2", rods_per_hanger=1)
            self.assertIn(key, str(cm.exception))

    def test_pipe_types_and_sizes(self):
        base = dict(hanger_spacing_ft=8, rod_size="1/2", rods_per_hanger=1)
        for kind, size in (("flex", "2"), ("RMC", "5"), ("PVC 40", "6")):
            with self.assertRaises(ValueError):
                run(raceways=[{"type": kind, "trade_size": size, "conductors": []}], **base)
        # PVC with no schedule: asked.
        with self.assertRaises(ValueError):
            run(raceways=[{"type": "PVC", "trade_size": "2", "conductors": []}], **base)

    def test_ranges_name_the_feet_and_inches_slip(self):
        rw = [{"type": "EMT", "trade_size": "2", "conductors": []}]
        with self.assertRaises(ValueError) as cm:
            run(raceways=rw, hanger_spacing_ft=96, rod_size="1/2", rods_per_hanger=1)
        self.assertIn("inches", str(cm.exception))
        with self.assertRaises(ValueError) as cm:
            run(raceways=rw, hanger_spacing_ft=8, rod_size="1/2", rods_per_hanger=2, rod_spacing_in=2)
        self.assertIn("feet", str(cm.exception))
        for k, v in (("rods_per_hanger", 3), ("rod_size", "7/8")):
            kw = dict(raceways=rw, hanger_spacing_ft=8, rod_size="1/2", rods_per_hanger=1)
            kw[k] = v
            with self.assertRaises(ValueError):
                run(**kw)
        # A position 1 typed for 1 ft lands on the left rod (2.197 / 2 + 0.5 / 2 = 1.35 in needed) and is refused.
        with self.assertRaises(ValueError):
            run(raceways=[dict(rw[0], position_in=1)], hanger_spacing_ft=8, rod_size="1/2", rods_per_hanger=2,
                rod_spacing_in=24)
        # Past 48 in outside a rod: refused. Said their way, "1 ft" reads as 12 in.
        for x in (-48.5, 72.5):
            with self.assertRaises(ValueError):
                run(raceways=[dict(rw[0], position_in=x)], hanger_spacing_ft=8, rod_size="1/2", rods_per_hanger=2,
                    rod_spacing_in=24)
        r = run(raceways=[dict(rw[0], position_in="1 ft")], hanger_spacing_ft="8 ft", rod_size="1/2 in",
                rods_per_hanger=2, rod_spacing_in="2 ft")
        self.assertTrue(any(s.label == "Where the pipes sit" and s.result == "12" for s in r.steps))

    def test_a_pipe_left_of_the_left_rod_runs(self):
        # 2" EMT empty, 1.554 x 8 x 1.25 = 15.54 lb at -6 in, heavy end 16.48. Strut from -6 - 1.0985 - 1 = -8.0985
        # to 27: 35.0985 in, 1.9 x 35.0985 / 12 = 5.557 lb, middle 9.45. The pipe lifts the right rod, taken light
        # and running through there, 1.554 x 8 x 0.929 = 11.55: (11.55 x -6 + 5.557 x 9.45) / 24 = -0.7 lb. FAIL.
        # The left rod at the heavy end: 16.48 x 30 / 24 + 5.557 x 14.55 / 24 = 24.0 lb.
        r = run(raceways=[{"type": "EMT", "trade_size": "2", "conductors": [], "position_in": -6}],
                hanger_spacing_ft=8, rod_size="1/2", rods_per_hanger=2, rod_spacing_in=24, strut="single")
        self.assertEqual(loads(r), "left rod 24 lb, right rod -0.7 lb")
        self.assertEqual(r.checks[1].state, "fail")

    def test_rod_equal_to_the_table_is_within(self):
        # One 4" rigid with four 500s on one rod. At 10 ft: 17.7302 x 10 x 1.25 = 221.6 lb, heavy end 222.9 lb,
        # against 1/4 in rod 240: within. The check is to the tenth. Never "over by 0".
        rw = [{"type": "rigid", "trade_size": "4", "conductors": FOUR_500}]
        r = run(raceways=rw, hanger_spacing_ft=10, rods_per_hanger=1, rod_size="1/4")
        self.assertEqual(loads(r), "one rod 222.9 lb")
        self.assertEqual(r.checks[0].state, "pass")
        # 10.83 ft: light end 17.7302 x 10.83 x 1.25 = 240.02, 240.0 lb to the tenth, heavy end 241.2. Over only at
        # the heavy end: MARGINAL, not FAIL.
        r = run(raceways=rw, hanger_spacing_ft=10.83, rods_per_hanger=1, rod_size="1/4")
        self.assertEqual(loads(r), "one rod 241.2 lb")
        self.assertEqual(r.checks[0].state, "marginal")
        self.assertIn("240 lb at the light end, within it", r.checks[0].detail)
        self.assertNotIn("Over by 0", r.checks[0].detail)

    def test_fill_over_the_limit_warns(self):
        # Three 4/0 THHN in 1-1/4" EMT: about 0.3237 sq in each, 0.971 of 1.496 sq in, 65 percent: refused.
        # Two 4/0 THHN: 0.647 of 1.496, 43 percent, over the 31 percent limit for 2 wires: a warning.
        two = [{"type": "EMT", "trade_size": "1-1/4",
                "conductors": [{"size": "4/0", "count": 2, "material": "cu", "insulation": "THHN"}]}]
        r = run(raceways=two, hanger_spacing_ft=8, rods_per_hanger=1, rod_size="1/2")
        self.assertTrue(any("conduit-fill" in w for w in r.warnings))
        two[0]["conductors"][0]["count"] = 3
        with self.assertRaises(ValueError):
            run(raceways=two, hanger_spacing_ft=8, rods_per_hanger=1, rod_size="1/2")

    def test_strut_words(self):
        rw = [{"type": "EMT", "trade_size": "2", "conductors": [], "position_in": 12}]
        kw = dict(raceways=rw, hanger_spacing_ft=10, rod_size="1/2", rods_per_hanger=2, rod_spacing_in=24)
        run(strut="back-to-back", **kw)
        with self.assertRaises(ValueError):
            run(strut="1-5/8 single", **kw)

    def test_factors_are_keyed_tables(self):
        r = run_dict(example())
        self.assertIn("pipe_hardware_allowance", r.tables_used)
        self.assertIn("hanger_end_of_run_factor", r.tables_used)
        self.assertTrue(any("x 1.25" in s.substitution for s in r.steps))
        self.assertTrue(any("x 1.05" in s.substitution for s in r.steps))


class Picture(unittest.TestCase):
    def test_picture_never_shows_pass_alone(self):
        r = run_dict(example())
        self.assertTrue(r.figure_svg.startswith("<svg"))
        self.assertIn("187 lb", r.figure_svg)
        self.assertNotIn("PASS", r.figure_svg)
        self.assertIn("Rod within the table. Anchor, strut span, and deck NOT checked", r.figure_svg)
        self.assertIn("Only the listed pipes are counted", r.figure_svg)
        self.assertIn("levers about the left rod", r.figure_svg)

    def _text_y(self, svg_text, starts):
        import re
        m = re.search(r'<text x="[\d.]+" y="([\d.]+)"[^>]*>' + re.escape(starts), svg_text)
        self.assertIsNotNone(m, starts)
        return float(m.group(1))

    def _deck_y(self, svg_text):
        import re
        m = re.search(r'<rect x="60.0" y="([\d.]+)" width="780.0"', svg_text)
        self.assertIsNotNone(m)
        return float(m.group(1))

    def test_text_sits_above_the_deck_where_no_rod_crosses_it(self):
        # Hand case 5, the one-rod picture, and the example with no positions.
        case5 = run(raceways=[{"type": "rigid", "trade_size": "4", "conductors": FOUR_500, "position_in": 28}],
                    hanger_spacing_ft=8, rods_per_hanger=2, rod_size="1/2", rod_spacing_in=24, strut="single")
        one = run(raceways=[{"type": "EMT", "trade_size": "2", "conductors": []}], hanger_spacing_ft=8,
                  rods_per_hanger=1, rod_size="3/8")
        d = example()
        for rw in d["raceways"]:
            del rw["position_in"]
        nopos = run_dict(d)
        for r in (case5, one, nopos):
            deck = self._deck_y(r.figure_svg)
            self.assertLess(self._text_y(r.figure_svg, "Worst hanger:"), deck)
        note = self._text_y(nopos.figure_svg, "Positions were not given")
        self.assertLess(note, self._deck_y(nopos.figure_svg))
        self.assertIn('fill="#16283c" text-anchor="start" font-weight="600">Positions were not given', nopos.figure_svg)

    def test_one_rod_picture_has_no_strut_box_or_diagonals(self):
        r = run(raceways=[{"type": "EMT", "trade_size": "2", "conductors": []}], hanger_spacing_ft=8,
                rods_per_hanger=1, rod_size="3/8")
        self.assertNotIn("stroke-dasharray", r.figure_svg)
        self.assertIn('fill="none" stroke="#16283c" stroke-width="3"', r.figure_svg)   # the clevis loop

    def test_one_rod_picture(self):
        r = run(raceways=[{"type": "EMT", "trade_size": "2", "conductors": []}], hanger_spacing_ft=8,
                rods_per_hanger=1, rod_size="3/8")
        self.assertIn("16 lb", r.figure_svg)
        self.assertNotIn("levers about the left rod", r.figure_svg)
        self.assertNotIn("PASS", r.figure_svg)


if __name__ == "__main__":
    unittest.main()
