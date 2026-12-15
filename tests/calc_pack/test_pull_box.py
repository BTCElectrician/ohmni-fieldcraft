"""Hand-checked cases for pull box sizing. Run: python3 -m unittest discover -s tests"""
import unittest

import ohmni_calc
from ohmni_calc import tables
from ohmni_calc.calc_pull_box import trade_num


def run(**kw):
    return ohmni_calc.run("pull-box", kw)


class PullBox(unittest.TestCase):
    def test_angle_pull_two_threes_each_wall(self):
        # By hand. West wall: 6 x 3 + 3 = 21 in to the east wall. North wall: same, 21 in to the south wall.
        # Layout, rigid 3 inch OD 3.500, radius 1.75, clear 1.5:
        #   pair 1 set back 18 / 1.4142 + 1.75 = 12.728 + 1.75 = 14.478 in from the corner
        #   pipe 2 at 14.478 + 1.75 + 1.75 + 1.5 = 19.478 in
        #   wall it takes: 19.478 + 1.75 + 1.5 = 22.728 in, searched up in sixteenths: 22-3/4 = 22.75 in
        # The example gives the pairs as nested: west 1 with north 1, west 2 with north 2, the case above.
        # A 24 x 24 box covers 21 and 22.75 both ways.
        r = ohmni_calc.run("pull-box", ohmni_calc.REGISTRY["pull-box"]["example"])
        self.assertEqual(r.answer["code minimum"], "21 long x 21 wide (in)")
        self.assertEqual(r.answer["with room to lay out the entries"], "22.75 x 22.75 in")
        self.assertEqual(r.answer["between entries of the same conductor"], "18 in minimum")
        self.assertTrue(all(c.passed for c in r.checks))
        self.assertTrue(r.answer["box"].endswith("big enough"))

    def test_straight_pull_four_inch_needs_32(self):
        # By hand. Straight pull, largest 4 inch: 8 x 4 = 32 in. A 30 inch box is 2 in short.
        r = run(pull="straight", walls={"west": [{"trade_size": "4", "count": 2}], "east": [{"trade_size": "4", "count": 2}]},
                box_length_in=30, box_width_in=18, splices="no")
        self.assertEqual(r.answer["code minimum"], "32 long x no rule wide (in)")
        self.assertFalse(r.checks[0].passed)
        self.assertIn("Short by 2", r.checks[0].detail)

    def test_pull_said_any_way(self):
        # Review F15b. The straight pull above, 8 x 4 = 32 in, said with the word pull and without.
        walls = {"west": [{"trade_size": "4", "count": 2}], "east": [{"trade_size": "4", "count": 2}]}
        for said in ("straight pull", "Straight", "straight-pull", "STRAIGHT PULL"):
            r = run(pull=said, walls=walls, splices="no")
            self.assertEqual(r.answer["code minimum"], "32 long x no rule wide (in)", said)
        # The example angle pull, 6 x 3 + 3 = 21 in each way, said as "angle pull".
        ex = dict(ohmni_calc.REGISTRY["pull-box"]["example"])
        r = ohmni_calc.run("pull-box", dict(ex, pull="Angle Pull"))
        self.assertEqual(r.answer["code minimum"], "21 long x 21 wide (in)")
        # A U pull: in and out the same wall. Every spelling reads the same.
        u_walls = {"west": [{"trade_size": "2", "count": 2}]}
        base = run(pull="u", walls=u_walls).answer
        for said in ("U", "u pull", "U-pull", "upull"):
            self.assertEqual(run(pull=said, walls=u_walls).answer, base, said)
        for bad in ("sideways", "pull", "uu"):
            with self.assertRaises(ValueError):
                run(pull=bad, walls=walls, splices="no")

    def test_box_size_message_names_the_unit_not_arithmetic(self):
        # Review F21. A 2 inch box is a slip. The message says to pass feet with the unit, never to multiply.
        ex = dict(ohmni_calc.REGISTRY["pull-box"]["example"])
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("pull-box", dict(ex, box_length_in=2, box_width_in=2))
        self.assertNotIn("multiply", str(cm.exception))
        self.assertIn("'2 ft 6'", str(cm.exception))
        # "2 ft" on an inches input reads as 24 in: the example's 21 by 21 minimum, a 24 by 24 box, big enough.
        r = ohmni_calc.run("pull-box", dict(ex, box_length_in="2 ft", box_width_in="2 ft"))
        self.assertTrue(r.answer["box"].endswith("big enough"))

    def test_missing_inputs_ask_instead_of_guessing(self):
        with self.assertRaises(ValueError):
            run(pull="angle")
        with self.assertRaises(ValueError):
            run(walls={"west": [{"trade_size": "3", "count": 1}]})

    def test_picture_carries_the_number(self):
        r = ohmni_calc.run("pull-box", ohmni_calc.REGISTRY["pull-box"]["example"])
        self.assertTrue(r.figure_svg.startswith("<svg"))
        self.assertIn("box 24 x 24 in", r.figure_svg)

    def test_rows_counted_separately_worst_row_governs(self):
        # By hand. West wall, row 1: 3, 3, 2 -> 6 x 3 + 3 + 2 = 23. Row 2: one 4 -> 6 x 4 = 24. Row 2 governs: 24.
        r = run(pull="angle", walls={"west": [{"trade_size": "3", "count": 2, "row": 1}, {"trade_size": "2", "count": 1, "row": 1},
                                              {"trade_size": "4", "count": 1, "row": 2}],
                                     "north": [{"trade_size": "4", "count": 1}]})
        self.assertTrue(r.answer["code minimum"].startswith("24 long x 24 wide"))

    def test_u_pull_and_trade_size_parsing(self):
        # By hand. U pull, four 2 inch on the south wall: depth 6 x 2 + 2 + 2 + 2 = 18 in to the north wall.
        # Inner pair 12 in apart between openings.
        self.assertEqual(trade_num("2-1/2"), 2.5)
        self.assertEqual(trade_num("1/2"), 0.5)
        self.assertEqual(trade_num("1-1/4"), 1.25)
        r = run(pull="u", walls={"south": [{"trade_size": "2", "count": 4}]})
        self.assertEqual(r.answer["code minimum"], "no rule long x 18 wide (in)")
        self.assertEqual(r.answer["between entries of the same conductor"], "12 in minimum")
        self.assertTrue(r.figure_svg.startswith("<svg"))

    def test_the_walls_decide_the_pull(self):
        # Review F12. One 4 inch pipe on the west wall and one on the east wall is a straight pull: 8 x 4 = 32 in.
        # Called "angle", it used to run 6 x 4 = 24 in and pass a 24 x 12 box. Now the label is checked against
        # the walls and refused with what the walls say.
        walls = {"west": [{"trade_size": "4", "count": 1}], "east": [{"trade_size": "4", "count": 1}]}
        with self.assertRaises(ValueError) as cm:
            run(pull="angle", walls=walls, box_length_in=24, box_width_in=12)
        self.assertIn("straight pull", str(cm.exception))
        r = run(pull="straight", walls=walls, box_length_in=24, box_width_in=12, splices="no")
        self.assertEqual(r.answer["code minimum"], "32 long x no rule wide (in)")
        self.assertFalse(r.checks[0].passed)
        self.assertIn("Short by 8", r.checks[0].detail)
        self.assertNotIn("PASS", r.figure_svg)
        # One wall is a U pull; two walls side by side are an angle pull.
        with self.assertRaises(ValueError) as cm:
            run(pull="straight", walls={"south": [{"trade_size": "2", "count": 4}]})
        self.assertIn("U pull", str(cm.exception))
        with self.assertRaises(ValueError) as cm:
            run(pull="u", walls={"west": [{"trade_size": "3", "count": 2}], "north": [{"trade_size": "3", "count": 2}]})
        self.assertIn("angle pull", str(cm.exception))
        # A count of 0 gets a plain question, never a list index error.
        with self.assertRaises(ValueError) as cm:
            run(pull="angle", walls={"west": [{"trade_size": "3", "count": 0}], "north": [{"trade_size": "3", "count": 1}]})
        self.assertIn("count of 0", str(cm.exception))
        # "24 in" on an inch input reads as 24.
        r = run(pull="straight", walls=walls, box_length_in="36 in", box_width_in="12 in", splices="no")
        self.assertTrue(r.answer["box"].endswith("big enough"))

    def test_spacing_is_green_only_when_proved_for_every_pairing(self):
        # Review F13, updated for the 2026-11-20 rulings. The spacing used to go unchecked whenever the walls did not
        # pair up one to one. Now every way the pipes could pair is held to it, so these cases are proved.
        # Angle pull, two 3s on the west wall and one 3 on the north wall, in a 24 x 24 box.
        # West: 6 x 3 + 3 = 21 in. North: 6 x 3 = 18 in. Both under 24.
        # Spots: west 1 center 15-1/8, west 2 center 20-1/8 from the north wall; north 1 center 17-5/8 from the west.
        # Near edges: 15.125 - 1.75 = 13.375 and 17.625 - 1.75 = 15.875. Root of (13.375^2 + 15.875^2) = 20.76 in,
        # over 18, and west 2 sits farther out still. Given that both west pipes go to north 1, it passes there.
        # Astra's confirming read: with the pairs not given, west 1 and west 2 could be a U turn, which needs
        # 3.5 + 18 + 3.5 + 2 x 1.5 = 28 in of west wall, over 24. So unpaired it is MARGINAL, never green.
        walls = {"west": [{"trade_size": "3", "count": 2}], "north": [{"trade_size": "3", "count": 1}]}
        r = run(pull="angle", walls=walls, box_length_in=24, box_width_in=24)
        self.assertEqual(r.answer["code minimum"], "21 long x 18 wide (in)")
        self.assertIn("not proven", r.answer["box"])
        self.assertNotIn("PASS", r.figure_svg)
        r = run(pull="angle", walls=walls, box_length_in=24, box_width_in=24,
                pairs=[["west 1", "north 1"], ["west 2", "north 1"]])
        self.assertTrue(r.answer["box"].endswith("big enough"))
        self.assertIn("west 1 center 15-1/8", r.answer["where the pipes sit"])
        self.assertIn("PASS", r.figure_svg)
        # Three walls: west 1, north 2, east 1, a 30 x 21 box. West and east both have pipes, so any of them may run
        # straight across: 8 x 3 = 24 in passes either way; 6 x 3 = 18 in is the least it could be.
        # North: 6 x 3 + 3 = 21 in. The box meets 24 and 21. Unpaired, north 1 and north 2 could share wires:
        # 3.5 + 18 + 3.5 + 2 x 1.5 = 28 in of north wall fits 30, but held apart from the west and east pipes too
        # it does not lay out in 21 in of width: MARGINAL, naming the short pair.
        r = run(pull="angle", walls={"west": [{"trade_size": "3", "count": 1}], "north": [{"trade_size": "3", "count": 2}],
                                     "east": [{"trade_size": "3", "count": 1}]}, box_length_in=30, box_width_in=21)
        self.assertTrue(r.answer["code minimum"].startswith("18 to 24 long x 21 wide (in)"))
        self.assertIn("North 1 and north 2 fall short of 18 in", r.answer["box"])
        # An odd U pull: three 2s on the south wall of a 24 x 18 box. 6 x 2 + 2 + 2 = 16 in. Held apart every way
        # they could pair, three 2s need 3 x 2.375 + 2 x 12 + 2 x 1.5 = 34.13 in of wall, over 24. Not proved, not
        # disproved: MARGINAL, never green.
        r = run(pull="u", walls={"south": [{"trade_size": "2", "count": 3}]}, box_length_in=24, box_width_in=18)
        self.assertEqual(r.answer["code minimum"], "no rule long x 16 wide (in)")
        marg = [c for c in r.checks if c.name.startswith("Same-conductor spacing")]
        self.assertEqual(len(marg), 1)
        self.assertTrue(marg[0].detail.startswith("MARGINAL: which pipes carry the same wires?"))
        self.assertIn("[MARGINAL] Same-conductor spacing", r.worksheet())
        self.assertIn("not proven", r.answer["box"])
        self.assertNotIn("PASS", r.figure_svg)

    # ---- the outside review by GPT-6 Astra, 2026-11-20. One test per finding, on its own input.

    def test_astra_1_u_pull_pairs_decide_the_spacing(self):
        # Four 2 inch on the west wall of a 24 x 30 box, U pull. Rigid 2 inch OD 2.375, clear 1.5, spacing 6 x 2 = 12.
        # Pairs 1-4 and 2-3 (nested): 4 x 2.375 + 12 + 4 x 1.5 = 9.5 + 12 + 6 = 27.5 in of wall, under 30: lays out.
        # Pairs 1-2 and 3-4 (side by side): 9.5 + 2 x 12 + 1.5 + 2 x 1.5 = 38 in, over 30: no layout works.
        # It used to say "big enough" on the nested guess. Not given, it is MARGINAL and names both pairings.
        u = {"west": [{"trade_size": "2", "count": 4}]}
        r = run(pull="u", walls=u, box_length_in=24, box_width_in=30)
        self.assertIn("not proven", r.answer["box"])
        self.assertIn("fall short of 12 in", r.answer["box"])
        self.assertNotIn("PASS", r.figure_svg)
        # Unpaired, any two of the four could share wires: 4 x 2.375 + 3 x 12 + 2 x 1.5 = 48.5 in of wall.
        self.assertEqual(r.answer["with room to lay out the entries"],
                         "18 x 48.5 in, working for every way the pipes could pair")
        r = run(pull="u", walls=u, box_length_in=24, box_width_in=30, pairs=[["west 1", "west 2"], ["west 3", "west 4"]])
        self.assertIn("too small", r.answer["box"])
        self.assertIn("FAIL", r.figure_svg)
        r = run(pull="u", walls=u, box_length_in=24, box_width_in=30, pairs=["w1 to w4", "west #2 and west 3"])
        self.assertTrue(r.answer["box"].endswith("big enough"))
        self.assertIn("west 1 center", r.answer["where the pipes sit"])

    def test_astra_2_a_side_not_given_is_never_a_pass(self):
        # Angle pull, one 3 on the west and one on the north, width 24 given, length not. 6 x 3 = 18 in each way.
        # It used to say "? x 24 in: big enough" and draw an invented length under PASS.
        r = run(pull="angle", walls={"west": [{"trade_size": "3", "count": 1}], "north": [{"trade_size": "3", "count": 1}]},
                box_width_in=24)
        self.assertTrue(r.answer["box"].startswith("? x 24 in: not proven. Give the box's inside length"))
        self.assertIn("at least 18 in", r.answer["box"])
        self.assertNotIn("PASS", r.figure_svg)
        self.assertIn("not given", r.figure_svg)
        self.assertNotIn("where the pipes sit", r.answer)

    def test_astra_3_splices_take_the_angle_rule(self):
        # Straight pull, four 2s on the west and four on the east, a 16 x 24 box.
        # Pulled through: 8 x 2 = 16 in, meets 16. Spliced: 6 x 2 + 2 + 2 + 2 = 18 in, short by 2.
        walls = {"west": [{"trade_size": "2", "count": 4}], "east": [{"trade_size": "2", "count": 4}]}
        with self.assertRaises(ValueError) as cm:
            run(pull="straight", walls=walls, box_length_in=16, box_width_in=24)
        self.assertIn("Missing input: splices", str(cm.exception))
        self.assertTrue(run(pull="straight", walls=walls, box_length_in=16, box_width_in=24,
                            splices="no").answer["box"].endswith("big enough"))
        for kw in ({"pull": "straight", "splices": "yes"}, {"pull": "splice"}, {"pull": "Splice box"}):
            r = run(walls=walls, box_length_in=16, box_width_in=24, **kw)
            self.assertIn("Short by 2", r.answer["box"], kw)
            self.assertEqual(r.answer["code minimum"], "18 long x no rule wide (in)")
        # Not known yet: passes only at 18, fails only under 16. At 17 it is MARGINAL and asks.
        r = run(pull="straight", walls=walls, box_length_in=17, box_width_in=24, splices="not sure")
        self.assertIn("Are any wires spliced", r.answer["box"])
        self.assertNotIn("PASS", r.figure_svg)

    def test_astra_4_best_placement_not_a_suggested_one(self):
        # Angle pull, one 2 on the west and one on the north, a 12 x 18 box. Code 6 x 2 = 12 each way.
        # It used to demand 12.36 in both ways from an even setback and fail. Unequal setbacks are fine.
        # Spots: west 1 center 14-1/4 from the north wall, north 1 center 6 from the west wall. Near edges
        # 14.25 - 1.1875 = 13.0625 and 6 - 1.1875 = 4.8125. Root of (13.0625^2 + 4.8125^2) = 13.92 in, over 12.
        r = run(pull="angle", walls={"west": [{"trade_size": "2", "count": 1}], "north": [{"trade_size": "2", "count": 1}]},
                box_length_in=12, box_width_in=18)
        self.assertTrue(r.answer["box"].endswith("big enough"))
        self.assertEqual(r.answer["where the pipes sit"],
                         'west 1 center 14-1/4" from the north wall; north 1 center 6" from the west wall')
        # A 10 x 10 box fails every way: the code distance is 12.
        r = run(pull="angle", walls={"west": [{"trade_size": "2", "count": 1}], "north": [{"trade_size": "2", "count": 1}]},
                box_length_in=10, box_width_in=10)
        self.assertIn("too small", r.answer["box"])
        # Measured centers 9 and 9: near edges 7.8125 each, root of (2 x 7.8125^2) = 11.05 in, under 12: fails.
        r = run(pull="angle", walls={"west": [{"trade_size": "2", "count": 1, "positions_in": [9]}],
                                     "north": [{"trade_size": "2", "count": 1, "positions_in": [9]}]},
                box_length_in=12, box_width_in=18)
        self.assertIn("too small", r.answer["box"])

    def test_astra_5_rows_are_kept(self):
        # Straight pull, two rows of two 2s on each wall, a 16 x 12 box. 8 x 2 = 16 in long.
        # Each row: 2 x 2.375 + 3 x 1.5 = 9.25 in, under 12. It used to flatten the rows to 17 in and fail.
        job = dict(pull="straight", walls={"west": [{"trade_size": "2", "count": 2, "row": 1}, {"trade_size": "2", "count": 2, "row": 2}],
                                        "east": [{"trade_size": "2", "count": 2, "row": 1}, {"trade_size": "2", "count": 2, "row": 2}]},
                box_length_in=16, box_width_in=12, splices="no")
        unknown = run(**job)
        self.assertIn("row_spacing_in", unknown.answer["box"])
        self.assertEqual(unknown.answer["with room to lay out the entries"], "16 x 9.25 in")
        r = run(**job, row_spacing_in=4)
        self.assertTrue(r.answer["box"].endswith("big enough"))
        self.assertEqual(r.answer["with room to lay out the entries"], "16 x 9.25 in")
        self.assertIn("depth", r.answer["not checked"])

    def test_astra_6_opposite_walls_are_not_proof_of_a_straight_pull(self):
        # Angle pull, one 4 on the west, one on the east, two on the north, a 24 x 36 box.
        # If one runs straight across: 8 x 4 = 32 in, 8 short. If both turn north: 6 x 4 = 24 in long and
        # 6 x 4 + 4 = 28 in wide. It used to fail on 32. Pairs not given: MARGINAL.
        walls = {"west": [{"trade_size": "4", "count": 1}], "east": [{"trade_size": "4", "count": 1}],
                 "north": [{"trade_size": "4", "count": 2}]}
        r = run(pull="angle", walls=walls, box_length_in=24, box_width_in=36)
        self.assertIn("not proven. Which pipes carry the same wires?", r.answer["box"])
        self.assertTrue(r.answer["code minimum"].startswith("24 to 32 long x 28 wide (in)"))
        r = run(pull="angle", walls=walls, box_length_in=24, box_width_in=36,
                pairs=[["west 1", "north 1"], ["east 1", "north 2"]])
        self.assertTrue(r.answer["box"].endswith("big enough"))
        self.assertEqual(r.answer["code minimum"], "24 long x 28 wide (in)")
        r = run(pull="angle", walls=walls, box_length_in=24, box_width_in=36, splices="no",
                pairs=[["west 1", "east 1"], ["north 1", "north 2"]])
        self.assertIn("Short by 8", r.answer["box"])

    def test_astra_7_one_wall_named_twice_is_refused(self):
        with self.assertRaises(ValueError) as cm:
            run(pull="straight", splices="no", box_length_in=8, box_width_in=12,
                walls={"West": [{"trade_size": "4", "count": 1}], "west": [{"trade_size": "1", "count": 1}],
                       "east": [{"trade_size": "1", "count": 1}]})
        self.assertIn("names the west wall twice", str(cm.exception))

    def test_astra_8_a_thin_clear_space_cannot_pass_alone(self):
        # Straight pull, two 4s each wall, 32 x 10.5 box, clear typed 0.5. 8 x 4 = 32 in long.
        # Width: at 0.5 clear, 2 x 4.5 + 3 x 0.5 = 10.5 in; at the pack's 1.5, 9 + 4.5 = 13.5 in. MARGINAL.
        r = run(pull="straight", splices="no", walls={"west": [{"trade_size": "4", "count": 2}],
                                                      "east": [{"trade_size": "4", "count": 2}]},
                box_length_in=32, box_width_in=10.5, clear_between_in=0.5)
        self.assertIn("not proven", r.answer["box"])
        self.assertIn("fitting maker", r.answer["box"])
        self.assertNotIn("PASS", r.figure_svg)
        # At 9 in it is short even at 0.5: FAIL.
        r = run(pull="straight", splices="no", walls={"west": [{"trade_size": "4", "count": 2}],
                                                      "east": [{"trade_size": "4", "count": 2}]},
                box_length_in=32, box_width_in=9, clear_between_in=0.5)
        self.assertIn("too small", r.answer["box"])

    # ---- Astra's confirming read, 2026-11-20.

    def test_confirming_1_straight_pipes_count_in_the_angle_row(self):
        # West wall: a 3 that turns north and a 2 that runs straight to the east wall, one row.
        # Angle rule on the west row counts every raceway in it: 6 x 3 + 2 = 20 in. An 18 in box is 2 short.
        # It used to leave the straight 2 out (6 x 3 = 18) and pass.
        r = run(pull="angle", splices="no", box_length_in=18, box_width_in=24,
                walls={"west": [{"trade_size": "3", "count": 1}, {"trade_size": "2", "count": 1}],
                       "east": [{"trade_size": "2", "count": 1}], "north": [{"trade_size": "3", "count": 1}]},
                pairs=[["west 1", "north 1"], ["west 2", "east 1"]])
        self.assertIn("Short by 2", r.answer["box"])
        self.assertTrue(r.answer["code minimum"].startswith("20 long"))

    def test_confirming_2_an_angle_pull_can_hold_a_u_turn(self):
        # Four 2s on the west wall, two on the north, 18 x 24. If west 1 and west 2 pair as a U, with west 3 and
        # west 4 going north, the west wall needs 4 x 2.375 + 12 + 2 x 1.5 between + 2 x 1.5 at the ends
        # = 9.5 + 12 + 3 + 3 = 27.5 in, over 24: no layout fits. It used to print "big enough, whichever pipes
        # pair up" by leaving U turns out.
        walls = {"west": [{"trade_size": "2", "count": 4}], "north": [{"trade_size": "2", "count": 2}]}
        r = run(pull="angle", walls=walls, box_length_in=18, box_width_in=24)
        self.assertIn("not proven", r.answer["box"])
        self.assertIn("fall short of 12 in", r.answer["box"])
        self.assertNotIn("PASS", r.figure_svg)
        r = run(pull="angle", walls=walls, box_length_in=18, box_width_in=24,
                pairs=[["west 1", "west 2"], ["west 3", "north 1"], ["west 4", "north 2"]])
        self.assertIn("too small", r.answer["box"])

    def test_confirming_3_stacked_rows_need_the_row_spacing(self):
        # A U pair, two 2s at the same 6 in mark, one in row 1 and one in row 2. In plan they sit on top of each
        # other, so plan alone cannot settle it: MARGINAL, asking for the row spacing, never "no placement".
        # Rows 15 in apart, center to center: 15 - 1.1875 - 1.1875 = 12.625 in edge to edge, over 12: PASS.
        # Rows 8 in apart: 8 - 2.375 = 5.625 in, under 12: FAIL.
        u = dict(pull="u", box_length_in=12, box_width_in=12, pairs=[["west 1", "west 2"]],
                 walls={"west": [{"trade_size": "2", "count": 1, "row": 1, "positions_in": [6]},
                                 {"trade_size": "2", "count": 1, "row": 2, "positions_in": [6]}]})
        r = run(**u)
        self.assertIn("row_spacing_in", r.answer["box"])
        self.assertNotIn("PASS", r.figure_svg)
        self.assertTrue(run(row_spacing_in=15, **u).answer["box"].endswith("big enough"))
        self.assertIn("too small", run(row_spacing_in=8, **u).answer["box"])

    def test_short_check_one_pipe_can_feed_several(self):
        # Two 2s on the west, two on the north, 18 x 18, no pairs. It used to pass on one-to-one pairings.
        # West 2 can feed west 1, north 1 and north 2 at once. The two west openings then need 12 in between:
        # 2 x 2.375 + 12 + 2 x 1.5 = 19.75 in of west wall, over 18. Given those pairs: FAIL. Unpaired: MARGINAL.
        walls = {"west": [{"trade_size": "2", "count": 2}], "north": [{"trade_size": "2", "count": 2}]}
        r = run(pull="angle", walls=walls, box_length_in=18, box_width_in=18)
        self.assertIn("not proven", r.answer["box"])
        self.assertIn("West 1 and west 2 fall short of 12 in", r.answer["box"])
        self.assertNotIn("PASS", r.figure_svg)
        r = run(pull="angle", walls=walls, box_length_in=18, box_width_in=18,
                pairs=[["west 2", "west 1"], ["west 2", "north 1"], ["west 2", "north 2"]])
        self.assertIn("too small", r.answer["box"])
        self.assertEqual(r.answer["with room to lay out the entries"], "14 x 19.75 in")

    def test_short_check_too_small_only_when_no_routing_works(self):
        # Three 2s on the west, one on the north, 16 x 18, no pairs. It used to say "too small, whichever pipes pair
        # up" from one-to-one pairings. All three west pipes can go to north 1: west centers 3, 7, 11 from the north
        # wall and north 1 at 13.25 from the west wall: north 1's near edge is 13.25 - 1.1875 = 12.0625. The closest pipe is west 1: 3 - 1.1875 = 1.8125, root of (1.8125^2 + 12.0625^2) = 12.20 in,
        # over 12; west 2 and west 3 sit farther out. So it is MARGINAL, not FAIL,
        # and with those pairs given it passes.
        walls = {"west": [{"trade_size": "2", "count": 3}], "north": [{"trade_size": "2", "count": 1}]}
        r = run(pull="angle", walls=walls, box_length_in=16, box_width_in=18)
        self.assertIn("not proven", r.answer["box"])
        r = run(pull="angle", walls=walls, box_length_in=16, box_width_in=18,
                pairs=[["west 1", "north 1"], ["west 2", "north 1"], ["west 3", "north 1"]])
        self.assertTrue(r.answer["box"].endswith("big enough"))
        # A U pull of three 2s on a 15 in wall: they fit in a row (3 x 2.375 + 4 x 1.5 = 13.125 in), but any two of
        # them alone need 2 x 2.375 + 12 + 2 x 1.5 = 19.75 in, over 15, so west 1 cannot get its 12 in from any
        # pipe: FAIL whatever the routing.
        r = run(pull="u", walls={"west": [{"trade_size": "2", "count": 3}]}, box_length_in=16, box_width_in=15)
        self.assertIn("too small", r.answer["box"])
        spacing = [c for c in r.checks if c.name.startswith("Same-conductor spacing")][0]
        self.assertFalse(spacing.passed)
        self.assertIn("West 1 cannot get its 12 in", spacing.detail)

    def test_no_answer_prints_python(self):
        cases = [dict(pull="u", walls={"west": [{"trade_size": "2", "count": 4}]}, box_length_in=24, box_width_in=30),
                 dict(pull="angle", walls={"west": [{"trade_size": "3", "count": 1}], "north": [{"trade_size": "3", "count": 1}]},
                      box_width_in=24),
                 dict(pull="angle", walls={"west": [{"trade_size": "4", "count": 1}], "east": [{"trade_size": "4", "count": 1}],
                                           "north": [{"trade_size": "4", "count": 2}]})]
        for kw in cases:
            for v in run(**kw).answer.values():
                self.assertIsInstance(v, str)
                for bad in ("[", "{", "None", "()"):
                    self.assertNotIn(bad, v)

    def test_multipliers_come_from_the_rule_table(self):
        # The 8 and the 6 live in the pull_box_rule table, not in the code. Change them and the answer moves.
        # Straight pull of 4 inch with the straight multiplier set to 10: 10 x 4 = 40 in.
        # Angle pull, two 3s each wall, angle multiplier 7 and same-conductor multiplier 7:
        #   7 x 3 + 3 = 24 in each way; same conductor 7 x 3 = 21 in.
        vals = tables.TABLES["pull_box_rule"]["values"]
        old = dict(vals)
        self.addCleanup(vals.update, old)
        vals.update({"straight pull multiplier": 10, "angle or U pull multiplier": 7, "same conductor entry multiplier": 7})
        r = run(pull="straight", walls={"west": [{"trade_size": "4", "count": 1}], "east": [{"trade_size": "4", "count": 1}]},
                splices="no")
        self.assertTrue(r.answer["code minimum"].startswith("40 long"))
        r = ohmni_calc.run("pull-box", ohmni_calc.REGISTRY["pull-box"]["example"])
        self.assertEqual(r.answer["code minimum"], "24 long x 24 wide (in)")
        self.assertEqual(r.answer["between entries of the same conductor"], "21 in minimum")
        self.assertIn("pull_box_rule", r.tables_used)


if __name__ == "__main__":
    unittest.main()
