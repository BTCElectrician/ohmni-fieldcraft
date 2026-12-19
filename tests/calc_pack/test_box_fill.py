"""Hand-checked cases for box fill. Run: uv run pytest tests/calc_pack"""
import unittest

import ohmni_calc


def run(**kw):
    return ohmni_calc.run("box-fill", kw)


# Fixture studs and hickeys are must-haves now (review F07), and long loops and isolated grounds since the outside
# review (2026-11-20). Cases written before that say none of each, which is what they counted, so their numbers do
# not move.
NONE = {"fixture_studs": 0, "hickeys": 0, "long_loops": 0, "isolated_grounds": 0}


class BoxFill(unittest.TestCase):
    def test_existing_stamped_box_reports_volume_and_keeps_the_edition_hold(self):
        # NEC 2020: the pack keys 2017 and 2023 tables only, so the check holds (2020 counts grounds as 2023 does).
        inputs = dict(NONE, box="plastic box", box_volume_cuin=22, nec_edition=2020,
                      conductors=[{"size": "12", "count": 4}], grounds=[{"size": "12", "count": 2}],
                      internal_clamps=1, devices=[{"name": "duplex", "count": 1, "largest_conductor": "12"}])
        result = run(**inputs, existing_box_only=True)
        default = run(**inputs)
        self.assertEqual(result.answer["box fill"], "18 of 22 cu in (82%)")
        self.assertEqual(result.answer["room left"], "4 cu in")
        self.assertEqual(result.code_basis["state"], "hold")
        self.assertEqual(result.edition_table_evidence["box_volume_allowance"]["status"], "wrong_edition")
        self.assertIn("CODE CHECK ON HOLD. The numbers below are provisional.", result.worksheet())
        self.assertNotIn("smallest box in the table that works", result.answer)
        self.assertFalse(any(s.label.startswith("Smallest box") for s in result.steps))
        self.assertEqual(result.tables_used, ["box_volume_allowance"])
        self.assertEqual(default.answer["room left"], "4 cu in, room for 1 more #12")
        self.assertIn("smallest box in the table that works", default.answer)
        self.assertIn("box_yokes_max", default.tables_used)
        self.assertEqual(run(**inputs, existing_box_only=False).answer, default.answer)

        for invalid in ("false", 0, None):
            with self.subTest(value=invalid), self.assertRaisesRegex(ValueError, "existing_box_only"):
                run(**inputs, existing_box_only=invalid)

    def test_existing_box_overfill_keeps_the_deficit_and_standard_volume_checks(self):
        inputs = dict(NONE, box="4 sq x 1-1/2", box_volume_cuin=21, nec_edition=2017,
                      conductors=[{"size": "12", "count": 10}], grounds=0,
                      internal_clamps=0, devices=0, existing_box_only=True)
        result = run(**inputs)
        self.assertEqual(result.answer["room left"], "over by 1.5 cu in")
        self.assertIn("box_volume_standard", result.tables_used)
        self.assertNotIn("box_yokes_max", result.tables_used)
        self.assertTrue(any(w.startswith("Too full") for w in result.warnings))
        self.assertFalse(any("4-11/16" in w for w in result.warnings))
        with self.assertRaisesRegex(ValueError, "given two ways that do not agree"):
            run(**dict(inputs, box_volume_cuin=22))

        extended = run(**dict(inputs, box="stamped box", extension="4 sq x 1-1/2"))
        self.assertEqual(extended.answer["box fill"], "22.5 of 42 cu in (54%)")
        self.assertIn("box_volume_standard", extended.tables_used)

    def test_example_four_square_inch_and_a_half_just_fits(self):
        # By hand. 4 sq x 1-1/2 box = 21.0 cu in.
        # 6 x #12 at 2.25 = 13.50
        # grounds, all together once at #12 = 2.25
        # one duplex, twice at #12 = 2 x 2.25 = 4.50
        # total 13.50 + 2.25 + 4.50 = 20.25 cu in, 20.25 / 21.0 = 96 percent. Fits.
        r = ohmni_calc.run("box-fill", ohmni_calc.REGISTRY["box-fill"]["example"])
        self.assertEqual(r.answer["box fill"], "20.25 of 21 cu in (96%)")
        self.assertEqual(r.answer["big enough"], "yes")
        self.assertTrue(r.checks[0].passed)

    def test_one_more_wire_is_too_many(self):
        # By hand. 7 x 2.25 = 15.75 + 2.25 + 4.50 = 22.50 cu in against 21.0. Over by 1.50.
        r = run(box="4 sq x 1-1/2", conductors=[{"size": "12", "count": 7}], grounds=[{"size": "12", "count": 2}],
                internal_clamps=0, devices=[{"name": "duplex", "count": 1, "largest_conductor": "12"}], **NONE)
        self.assertEqual(r.answer["big enough"], "no")
        self.assertFalse(r.checks[0].passed)
        self.assertIn("over by 1.5", r.answer["room left"])

    def test_missing_inputs_ask_instead_of_guessing(self):
        with self.assertRaises(ValueError):
            run(box="4 sq x 1-1/2")
        with self.assertRaises(ValueError):
            run(conductors=[{"size": "12", "count": 4}])
        with self.assertRaises(ValueError):
            run(box="4 sq x 1-1/2", conductors=[{"size": "12", "count": 4}], devices=[{"name": "switch", "count": 1}])

    def test_picture_carries_the_number(self):
        r = ohmni_calc.run("box-fill", ohmni_calc.REGISTRY["box-fill"]["example"])
        self.assertTrue(r.figure_svg.startswith("<svg"))
        self.assertIn("20.25", r.figure_svg)

    def test_mixed_sizes_clamps_studs_and_a_marked_ring(self):
        # By hand. Box marked 30.3 cu in plus a ring marked 3.6 = 33.9 cu in.
        # 4 x #12 at 2.25 = 9.00; 2 x #10 at 2.50 = 5.00
        # grounds #12 and #10 together once at the largest, #10 = 2.50
        # clamps once at the largest conductor in the box, #10 = 2.50
        # one fixture stud, once for the type at #10 = 2.50
        # one device with a #10 on it, twice = 5.00
        # total 9.00 + 5.00 + 2.50 + 2.50 + 2.50 + 5.00 = 26.50 against 33.9. Fits.
        r = run(box_volume_cuin=30.3, extra_volume_cuin=3.6,
                conductors=[{"size": "12", "count": 4}, {"size": "10", "count": 2}],
                grounds=[{"size": "12", "count": 1}, {"size": "10", "count": 1}],
                internal_clamps=2, fixture_studs=1, hickeys=0, long_loops=0, isolated_grounds=0,
                devices=[{"name": "receptacle", "count": 1, "largest_conductor": "10"}])
        self.assertTrue(r.answer["box fill"].startswith("26.5 of 33.9"))
        self.assertEqual(r.answer["big enough"], "yes")

    def test_studs_and_hickeys_count_once_per_type(self):
        # By hand. Box marked 16.0 cu in. 4 x #12 at 2.25 = 9.00. One #12 ground = 2.25.
        # Two fixture studs: one allowance for the type at the largest conductor, #12 = 2.25.
        # One hickey: one allowance for its type = 2.25.
        # Total 9.00 + 2.25 + 2.25 + 2.25 = 15.75 against 16.0: 98 percent, fits.
        # Counting each stud on its own (the old way) would give 18.00 and a false "too small".
        r = run(box_volume_cuin=16.0, conductors=[{"size": "12", "count": 4}], grounds=[{"size": "12", "count": 1}],
                fixture_studs=2, hickeys=1, internal_clamps=0, devices=0, long_loops=0, isolated_grounds=0)
        self.assertEqual(r.answer["box fill"], "15.75 of 16 cu in (98%)")
        self.assertEqual(r.answer["big enough"], "yes")
        self.assertTrue(any(s.label.startswith("Fixture studs count once for the type") for s in r.steps))
        self.assertTrue(any(s.label.startswith("Hickeys count once for the type") for s in r.steps))

    def test_isolated_ground_second_set_adds_one_allowance(self):
        # By hand. The example box, 4 sq x 1-1/2 = 21.0 cu in, with an isolated ground receptacle.
        # 6 x #12 = 13.50; grounds once at #12 = 2.25; the second set (one #12 isolated ground) once more = 2.25;
        # the receptacle twice at #12 = 4.50. Total 22.50 against 21.0: over by 1.5.
        # In a 4 sq x 2-1/8 (30.3 cu in): 22.50 of 30.3, 74 percent, fits.
        kw = dict(NONE, conductors=[{"size": "12", "count": 6}], grounds=[{"size": "12", "count": 2}],
                  isolated_grounds=[{"size": "12", "count": 1}], internal_clamps=0,
                  devices=[{"name": "IG receptacle", "count": 1, "largest_conductor": "12"}])
        # That is the 2017 count, said. (Under 2020 and later the three grounds are one group: see test_c2 below.)
        kw["nec_edition"] = "2017"
        r = run(box="4 sq x 1-1/2", **kw)
        self.assertEqual(r.answer["box fill"], "22.5 of 21 cu in (107%)")
        self.assertEqual(r.answer["big enough"], "no")
        r = run(box="4 sq x 2-1/8", **kw)
        self.assertEqual(r.answer["box fill"], "22.5 of 30.3 cu in (74%)")
        self.assertEqual(r.answer["big enough"], "yes")

    def test_a_row_with_a_count_of_zero_runs_and_adds_nothing(self):
        # The example with zero grounds (EMT is the ground): 6 x 2.25 = 13.50, grounds 0, duplex 2 x 2.25 = 4.50.
        # Total 18.00 of 21.0, 86 percent. It used to stop on "grounds[0].size never used".
        ex = dict(ohmni_calc.REGISTRY["box-fill"]["example"])
        r = ohmni_calc.run("box-fill", dict(ex, grounds=[{"size": "12", "count": 0}]))
        self.assertEqual(r.answer["box fill"], "18 of 21 cu in (86%)")
        self.assertTrue(any(s.label == "#12 grounds" and s.substitution == "0 counted" for s in r.steps))
        # A zero row in each other list reads every key and adds nothing: still the example's 20.25.
        for extra in (dict(conductors=[{"size": "12", "count": 6}, {"size": "10", "count": 0}]),
                      dict(isolated_grounds=[{"size": "12", "count": 0}]),
                      dict(long_loops=[{"size": "12", "count": 0}]),
                      dict(devices=[{"name": "duplex receptacle", "count": 1, "largest_conductor": "12"},
                                    {"name": "switch", "count": 0, "largest_conductor": "10"}])):
            r = ohmni_calc.run("box-fill", dict(ex, **extra))
            self.assertEqual(r.answer["box fill"], "20.25 of 21 cu in (96%)", extra)
        # A #10 row with 0 wires does not make #10 the largest conductor for the clamp: one clamp at #12 = 2.25.
        # 13.50 + 2.25 + 2.25 + 4.50 = 22.50 of 21.0.
        r = ohmni_calc.run("box-fill", dict(ex, internal_clamps=1,
                                            conductors=[{"size": "12", "count": 6}, {"size": "10", "count": 0}]))
        self.assertEqual(r.answer["box fill"], "22.5 of 21 cu in (107%)")
        # A fraction is a typo, not a count.
        for bad in (dict(conductors=[{"size": "12", "count": 6.5}]), dict(internal_clamps=1.5),
                    dict(grounds=[{"size": "12", "count": 0.5}])):
            with self.assertRaises(ValueError):
                ohmni_calc.run("box-fill", dict(ex, **bad))

    def test_box_name_and_volume_have_to_agree(self):
        # 4 sq x 1-1/2 is 21.0 cu in in the box table. 30.3 stated: they disagree, so it asks.
        ex = dict(ohmni_calc.REGISTRY["box-fill"]["example"])
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("box-fill", dict(ex, box_volume_cuin=30.3))
        self.assertIn("which is right", str(cm.exception))
        # 21 stated agrees: same 20.25 of 21, and the worksheet says both.
        r = ohmni_calc.run("box-fill", dict(ex, box_volume_cuin=21))
        self.assertEqual(r.answer["box fill"], "20.25 of 21 cu in (96%)")
        self.assertTrue(any(s.label == "Box volume, given two ways" for s in r.steps))
        # A name not in the table with a stated volume runs on the volume, as before.
        r = run(box="old cast box", box_volume_cuin=20, conductors=[{"size": "12", "count": 2}], grounds=0,
                internal_clamps=0, devices=[], **NONE)
        self.assertEqual(r.answer["box fill"], "4.5 of 20 cu in (22%)")

    def test_grounds_devices_and_clamps_are_must_haves(self):
        # Review F16. Six #12, two #12 grounds, one duplex in a 4 sq x 1-1/4 (18.0 cu in).
        # 6 x 2.25 = 13.50; grounds once at #12 = 2.25; duplex twice at #12 = 4.50. 20.25 of 18.0: FAIL, over 2.25.
        # With grounds left off it used to count 0 grounds: 18 of 18, "big enough". Now it asks.
        full = dict(box="4 sq x 1-1/4", conductors=[{"size": "12", "count": 6}], grounds=[{"size": "12", "count": 2}],
                    internal_clamps=0, devices=[{"name": "duplex", "count": 1, "largest_conductor": "12"}], **NONE)
        r = run(**full)
        self.assertEqual(r.answer["box fill"], "20.25 of 18 cu in (112%)")
        self.assertEqual(r.answer["big enough"], "no")
        self.assertNotIn("PASS", r.figure_svg)
        for left_off in ("grounds", "internal_clamps", "devices"):
            kw = {k: v for k, v in full.items() if k != left_off}
            with self.assertRaises(ValueError) as cm:
                run(**kw)
            self.assertIn(left_off, str(cm.exception))
            self.assertIn("0", str(cm.exception))
        # An explicit zero is taken and said: EMT is the ground, so grounds 0. 13.50 + 4.50 = 18.00 of 18: fits.
        for zero in (0, "0", [], "none"):
            r = run(**dict(full, grounds=zero))
            self.assertEqual(r.answer["box fill"], "18 of 18 cu in (100%)", zero)
            self.assertTrue(any(st.label == "Grounds" and st.substitution == "you said none, so 0" for st in r.steps))
        # A device row has to say how many: a missing count used to read as 1.
        with self.assertRaises(ValueError):
            run(**dict(full, devices=[{"name": "duplex", "largest_conductor": "12"}]))
        # A ring written with its unit: "6 cu in" is 6. 20.25 of 18 + 6 = 24: fits, 84%.
        r = run(**dict(full, extra_volume_cuin="6 cu in"))
        self.assertEqual(r.answer["box fill"], "20.25 of 24 cu in (84%)")

    def test_suggested_box_takes_the_devices(self):
        # Review F26. Two #14 and two switches with #14 on them in a 4 sq x 1-1/2 (21.0).
        # 2 x 2.0 = 4.0; no grounds (EMT); each switch twice at #14: 2 x 2 x 2.0 = 8.0. Total 12.0 of 21, 57%.
        # 12.0 cu in fits a single-gang 3x2x2-1/2 (12.5), but that box takes one device. The smallest that takes
        # two yokes and 12.0 cu in is the 4 sq x 1-1/4 (18.0) with a two-gang ring.
        kw = dict(box="4 sq x 1-1/2", conductors=[{"size": "14", "count": 2}], grounds=0, internal_clamps=0, **NONE,
                  devices=[{"name": "switch", "count": 2, "largest_conductor": "14"}])
        r = run(**kw)
        self.assertEqual(r.answer["box fill"], "12 of 21 cu in (57%)")
        self.assertEqual(r.answer["smallest box in the table that works"], "4 sq x 1-1/4")
        # One switch: 4.0 + 4.0 = 8.0, and a single-gang 3x2x1-1/2 (7.5) is short, 3x2x2 (10.0) takes it.
        r = run(**dict(kw, devices=[{"name": "switch", "count": 1, "largest_conductor": "14"}]))
        self.assertEqual(r.answer["smallest box in the table that works"], "device 3x2x2")
        # Three switches: 4.0 + 12.0 = 16.0 cu in. No box in the table takes three yokes, so none is suggested.
        r = run(**dict(kw, devices=[{"name": "switch", "count": 3, "largest_conductor": "14"}]))
        self.assertTrue(r.answer["smallest box in the table that works"].startswith("none in the table takes 3"))

    def test_number_4_is_a_pull_box_not_box_fill(self):
        with self.assertRaises(ValueError) as cm:
            run(box="4-11/16 sq x 2-1/8", conductors=[{"size": "4", "count": 3}])
        self.assertIn("pull-box", str(cm.exception))

    def test_fixture_studs_and_hickeys_are_must_haves(self):
        # Review F07. 4 inch octagon by 1-1/2 = 15.5 cu in. Six #14 at 2.0 = 12.0. Three #14 grounds once at #14
        # = 2.0. One fixture stud, once for the type at #14 = 2.0. Total 12.0 + 2.0 + 2.0 = 16.0 against 15.5:
        # over by 0.5, fails. With the stud left off it used to count 14 of 15.5 and say big enough.
        kw = dict(box="4 oct x 1-1/2", conductors=[{"size": "14", "count": 6}],
                  grounds=[{"size": "14", "count": 3}], internal_clamps=0, devices=0, long_loops=0,
                  isolated_grounds=0)
        for left_off in ("fixture_studs", "hickeys"):
            with self.assertRaises(ValueError) as cm:
                given = dict(kw, fixture_studs=1, hickeys=0)
                del given[left_off]
                run(**given)
            self.assertIn(left_off, str(cm.exception))
            self.assertIn("say 0", str(cm.exception))
        r = run(**dict(kw, fixture_studs=1, hickeys=0))
        self.assertEqual(r.answer["box fill"], "16 of 15.5 cu in (103%)")
        self.assertEqual(r.answer["big enough"], "no")
        self.assertFalse(r.checks[0].passed)
        # Zero is an answer they give: 12.0 + 2.0 = 14.0 of 15.5, fits, and the worksheet says they said none.
        r = run(**dict(kw, fixture_studs=0, hickeys="0"))
        self.assertEqual(r.answer["box fill"], "14 of 15.5 cu in (90%)")
        self.assertTrue(any(s.label == "Fixture studs" and s.substitution == "you said none, so 0" for s in r.steps))
        # Isolated grounds said as 0 are said as a step. Left off, they are asked for now (outside review 2026-11-20).
        self.assertTrue(any(s.label == "Isolated grounds" and "you said none" in s.substitution for s in r.steps))

    def test_a_big_junction_box_runs_and_says_pull_box(self):
        # Review F08. A 576 cu in box used to be refused at 500. By hand: 60 x #12 at 2.25 = 135.0; 40 x #10 at 2.5
        # = 100.0; grounds once at #10 = 2.5. Total 237.5 of 576, 41 percent, fits. (2017 count, said.)
        r = run(box_volume_cuin=576, conductors=[{"size": "12", "count": 60}, {"size": "10", "count": 40}],
                grounds=[{"size": "10", "count": 20}], internal_clamps=0, devices=0, nec_edition="2017", **NONE)
        self.assertEqual(r.answer["box fill"], "237.5 of 576 cu in (41%)")
        # Edition not said: the 2023 default, which adds 16 x 0.25 x 2.5 = 10.0 for the grounds past four: 247.5.
        r = run(box_volume_cuin=576, conductors=[{"size": "12", "count": 60}, {"size": "10", "count": 40}],
                grounds=[{"size": "10", "count": 20}], internal_clamps=0, devices=0, **NONE)
        self.assertEqual(r.answer["box fill"], "247.5 of 576 cu in (43%)")
        self.assertEqual(r.answer["big enough"], "yes")
        self.assertEqual(r.code_basis["table_edition"], 2023)
        self.assertTrue(any("576 cu in" in w and "Run pull-box" in w for w in r.warnings))
        # A small box gets no such warning: the example is 21 cu in.
        r = ohmni_calc.run("box-fill", ohmni_calc.REGISTRY["box-fill"]["example"])
        self.assertFalse(any("Run pull-box" in w for w in r.warnings))
        # Over 2,000 cu in is past the limit and asks.
        with self.assertRaises(ValueError):
            run(box_volume_cuin=2500, conductors=[{"size": "12", "count": 2}], grounds=0, internal_clamps=0,
                devices=0, **NONE)

    def test_sizes_said_his_way_read(self):
        # Review F15c. "#18", "12 AWG", "#16" all read. 4 oct x 2-1/8 = 21.5 cu in.
        # 2 x #18 at 1.5 = 3.0; 1 x #16 at 1.75 = 1.75; 4 x #14 at 2.0 = 8.0; grounds once at #14 = 2.0;
        # one fixture stud once at #14 = 2.0. Device row of 0 with "12 AWG" reads and adds 0.
        # Total 3.0 + 1.75 + 8.0 + 2.0 + 2.0 = 16.75 of 21.5, 78 percent.
        # The #18 and #16 are said not to come from a fixture canopy, so each counts (outside review 2026-11-20).
        r = run(box="4 oct x 2-1/8", conductors=[{"size": "#18", "count": 2, "from_fixture_canopy": "no"},
                                                 {"size": "#16", "count": 1, "from_fixture_canopy": "no"},
                                                 {"size": "14", "count": 4}],
                grounds=[{"size": "14", "count": 2}], internal_clamps=0, fixture_studs=1, hickeys=0,
                long_loops=0, isolated_grounds=0,
                devices=[{"name": "none", "count": 0, "largest_conductor": "12 AWG"}])
        self.assertEqual(r.answer["box fill"], "16.75 of 21.5 cu in (78%)")
        # A size the table does not have names every size it does have, 12 among them.
        with self.assertRaises(ValueError) as cm:
            run(box="4 oct x 2-1/8", conductors=[{"size": "2", "count": 2}], grounds=0, internal_clamps=0,
                devices=0, **NONE)
        self.assertIn("#12", str(cm.exception))
        self.assertIn("pull-box", str(cm.exception))


class OutsideReview20261120(unittest.TestCase):
    """GPT-6 Astra's eight findings, each on Astra's own input with the fact it parked in a note made a real input."""

    def test_f1_code_edition_not_said_is_worked_both_ways(self):
        # 4 sq x 2-1/8 = 30.3 cu in. 12 x #12 at 2.25 = 27.00. Six #12 grounds.
        # 2017: all grounds once at #12 = 2.25. 27.00 + 2.25 = 29.25 of 30.3: fits.
        # 2020 and later: 2.25 + (6 - 4) x 0.25 x 2.25 = 2.25 + 1.125 = 3.375. 27.00 + 3.375 = 30.375: over by 0.075.
        kw = dict(NONE, box="4 sq x 2-1/8", conductors=[{"size": "12", "count": 12}],
                  grounds=[{"size": "12", "count": 6}], internal_clamps=0, devices=0)
        # Not said: the pack's 2023 default counts the 2020-and-later way, and the worksheet says which edition and
        # why. (Before the 2023 default this was worked both ways and read MARGINAL.)
        r = run(**kw)
        self.assertEqual(r.checks[0].state, "fail")
        self.assertIn("Code edition: NEC 2023, the default: no jurisdiction was given.", r.worksheet())
        for said, state in (("2017", "pass"), (2017, "pass"), ("Chicago", "pass"), ("NEC 2020", "fail"),
                            ("2023", "fail"), (2026, "fail")):
            r = run(**dict(kw, nec_edition=said))
            self.assertEqual(r.checks[0].state, state, said)
        r = run(**dict(kw, nec_edition="2023"))
        # 30.375 of 30.3 is over the box: round six prints the percent on its true side, 100.2, never 100.
        self.assertEqual(r.answer["box fill"], "30.38 of 30.3 cu in (100.2%)")
        with self.assertRaises(ValueError) as cm:
            run(**dict(kw, nec_edition="2014"))
        self.assertIn("2017", str(cm.exception))
        # Four grounds or fewer: both editions count the same. 27.0 + 2.25 = 29.25, fits.
        r = run(**dict(kw, grounds=[{"size": "12", "count": 4}]))
        self.assertEqual(r.answer["box fill"], "29.25 of 30.3 cu in (97%)")
        r = run(**dict(kw, grounds=[{"size": "12", "count": 4}], nec_edition=2017))
        self.assertEqual(r.answer["box fill"], "29.25 of 30.3 cu in (97%)")

    def test_f2_a_two_gang_device_counts_four_wires(self):
        # 20 cu in. 6 x #12 = 13.50. A receptacle that fills two gangs: 2 x 2 x 2.25 = 9.00. Total 22.50: over 2.50.
        kw = dict(NONE, box_volume_cuin=20, conductors=[{"size": "12", "count": 6}], grounds=0, internal_clamps=0,
                  devices=[{"name": "two-gang wide receptacle", "count": 1, "largest_conductor": "12", "gangs": 2}])
        r = run(**kw)
        self.assertEqual(r.answer["box fill"], "22.5 of 20 cu in (112%)")
        self.assertEqual(r.answer["big enough"], "no")
        # Gangs left off on a device whose name says it is wide: asked, not counted as one gang.
        for name in ("two-gang wide receptacle", "range receptacle", "dryer receptacle", "2 gang device"):
            with self.assertRaises(ValueError) as cm:
                run(**dict(kw, devices=[{"name": name, "count": 1, "largest_conductor": "12"}]))
            self.assertIn("gangs", str(cm.exception))
        with self.assertRaises(ValueError):
            run(**dict(kw, devices=[{"name": "duplex", "count": 1, "largest_conductor": "12", "gangs": 0}]))

    def test_f3_long_loops_are_asked_and_count_twice(self):
        # 7.5 cu in. 2 x #12 = 4.50, both looped through uncut 18 in: once more each, 2 x 2.25 = 4.50. 9.00: over 1.5.
        kw = dict(box_volume_cuin=7.5, conductors=[{"size": "12", "count": 2}], grounds=0, internal_clamps=0,
                  fixture_studs=0, hickeys=0, isolated_grounds=0, devices=0)
        with self.assertRaises(ValueError) as cm:
            run(**kw)
        self.assertIn("long_loops", str(cm.exception))
        r = run(**dict(kw, long_loops=[{"size": "12", "count": 2}]))
        self.assertEqual(r.answer["box fill"], "9 of 7.5 cu in (120%)")
        self.assertEqual(r.answer["big enough"], "no")
        # More loops than wires of that size is a slip: asked.
        with self.assertRaises(ValueError):
            run(**dict(kw, long_loops=[{"size": "12", "count": 3}]))

    def test_f4_isolated_grounds_are_asked(self):
        # 4 sq x 1-1/2 = 21.0. 6 x #12 = 13.50; grounds once at #12 = 2.25; IG set once at #12 = 2.25;
        # IG receptacle twice at #12 = 4.50. Total 22.50: over by 1.5.
        kw = dict(box="4 sq x 1-1/2", conductors=[{"size": "12", "count": 6}], grounds=[{"size": "12", "count": 2}],
                  internal_clamps=0, fixture_studs=0, hickeys=0, long_loops=0,
                  devices=[{"name": "isolated ground receptacle", "count": 1, "largest_conductor": "12"}])
        with self.assertRaises(ValueError) as cm:
            run(**kw)
        self.assertIn("isolated_grounds", str(cm.exception))
        r = run(**dict(kw, isolated_grounds=[{"size": "12", "count": 2}], nec_edition="2017"))
        self.assertEqual(r.answer["box fill"], "22.5 of 21 cu in (107%)")
        self.assertEqual(r.answer["big enough"], "no")

    def test_f5_a_divided_box_is_refused(self):
        for name in ("4 square with divider, all #12 on one half", "4 sq x 2-1/8 with barrier", "partitioned box"):
            with self.assertRaises(ValueError) as cm:
                run(**dict(NONE, box=name, box_volume_cuin=21, conductors=[{"size": "12", "count": 6}], grounds=0,
                           internal_clamps=0, devices=0))
            self.assertIn("its own box", str(cm.exception))

    def test_f6_an_unmarked_standard_extension_takes_the_table_volume(self):
        # 4 sq x 1-1/2 (21.0) with an unmarked 4 sq x 1-1/2 extension (21.0) = 42.0.
        # 10 x #12 = 22.50; grounds once at #12 = 2.25. Total 24.75 of 42: fits, 59%.
        kw = dict(NONE, box="4 sq x 1-1/2", conductors=[{"size": "12", "count": 10}],
                  grounds=[{"size": "12", "count": 2}], internal_clamps=0, devices=0)
        for ext in ("4 sq x 1-1/2", "4 square 1 1/2 deep extension ring", "4\" SQ BY 1-1/2"):
            r = run(**dict(kw, extension=ext))
            self.assertEqual(r.answer["box fill"], "24.75 of 42 cu in (59%)", ext)
        # Not a standard size and not marked: counts 0, and the answer says so. 24.75 of 21: over 3.75.
        r = run(**dict(kw, extension="odd cast ring"))
        self.assertEqual(r.answer["box fill"], "24.75 of 21 cu in (118%)")
        self.assertIn("counts 0", r.answer["extension"])
        # The extension named inside the box name is refused, so it is never dropped in silence.
        with self.assertRaises(ValueError):
            run(**dict(kw, box="4 sq x 1-1/2 with unmarked same-size extension", box_volume_cuin=21))

    def test_f7_fixture_wires_from_a_canopy(self):
        # 15.5 cu in. 6 x #14 = 12.00; 2 x #18 = 3.00; one #14 ground = 2.00. Counted: 17.00, over by 1.5.
        # From a domed canopy the two #18 are left out: 12.00 + 2.00 = 14.00, fits.
        def kw(**row):
            return dict(NONE, box_volume_cuin=15.5, grounds=[{"size": "14", "count": 1}], internal_clamps=0,
                        devices=0, conductors=[{"size": "14", "count": 6}, dict({"size": "18", "count": 2}, **row)])
        r = run(**kw(from_fixture_canopy="yes"))
        self.assertEqual(r.answer["box fill"], "14 of 15.5 cu in (90%)")
        self.assertEqual(r.answer["big enough"], "yes")
        r = run(**kw(from_fixture_canopy="no"))
        self.assertEqual(r.answer["big enough"], "no")
        r = run(**kw())
        self.assertEqual(r.checks[0].state, "marginal")
        self.assertIn("canopy", r.answer["big enough"])
        # Five from a canopy is over four, so the exception does not apply: 12.0 + 5 x 1.5 + 2.0 = 21.5. Fails.
        r = run(**kw(from_fixture_canopy="yes", count=5))
        self.assertEqual(r.answer["box fill"], "21.5 of 15.5 cu in (139%)")
        self.assertEqual(r.answer["big enough"], "no")

    def test_f8_clamp_counts_at_the_largest_wire_device_wires_included(self):
        # 12.5 cu in. 3 x #14 = 6.00; one clamp at the largest wire, the #12 on the switch = 2.25;
        # the switch twice at #12 = 4.50. Total 12.75: over by 0.25. It used to count the clamp at #14: 12.5, fit.
        r = run(**dict(NONE, box_volume_cuin=12.5, conductors=[{"size": "14", "count": 3}], grounds=0,
                       internal_clamps=1,
                       devices=[{"name": "switch on #12 pigtails", "count": 1, "largest_conductor": "12"}]))
        self.assertEqual(r.answer["box fill"], "12.75 of 12.5 cu in (102%)")
        self.assertEqual(r.answer["big enough"], "no")
        for v in r.answer.values():
            self.assertNotRegex(v, r"[\[\]{}]|None")


class ConfirmingRead20261120(unittest.TestCase):
    """Astra's confirming read: four more findings, each on Astra's own input."""

    def test_c1_a_row_with_no_count_is_asked_on_every_list(self):
        # Astra's input: grounds [{"size": "12"}] passed as one ground, 29.25 of 30.3. Six of them under 2023 is
        # 27.0 + 2.25 + 2 x 0.25 x 2.25 = 30.375 and fails, so the count is asked, never taken as one.
        base = dict(NONE, box="4 sq x 2-1/8", conductors=[{"size": "12", "count": 12}],
                    grounds=[{"size": "12", "count": 6}], internal_clamps=0, devices=0)
        for key, rows in (("grounds", [{"size": "12"}]), ("isolated_grounds", [{"size": "12"}]),
                          ("conductors", [{"size": "12"}]), ("long_loops", [{"size": "12"}]),
                          ("devices", [{"name": "duplex", "largest_conductor": "12"}])):
            with self.assertRaises(ValueError) as cm:
                run(**dict(base, **{key: rows}))
            self.assertIn("count", str(cm.exception), key)

    def test_c2_isolated_grounds_join_the_one_group_under_2020_and_later(self):
        # 4 sq x 1-1/2 = 21.0. 6 x #12 = 13.50; device twice at #12 = 4.50.
        # 2023: two grounds + two isolated grounds = four, one group: 1 x 2.25. Total 20.25 of 21: fits.
        # 2017: grounds once 2.25 + second set once 2.25 = 4.50. Total 22.50: over by 1.5.
        kw = dict(NONE, box="4 sq x 1-1/2", conductors=[{"size": "12", "count": 6}],
                  grounds=[{"size": "12", "count": 2}], isolated_grounds=[{"size": "12", "count": 2}],
                  internal_clamps=0, devices=[{"count": 1, "largest_conductor": "12"}])
        r = run(**dict(kw, nec_edition=2023))
        self.assertEqual(r.answer["box fill"], "20.25 of 21 cu in (96%)")
        self.assertEqual(r.answer["big enough"], "yes")
        r = run(**dict(kw, nec_edition=2017))
        self.assertEqual(r.answer["big enough"], "no")
        r = run(**kw)          # not said: the 2023 default
        self.assertEqual(r.answer["big enough"], "yes")
        # Six together under 2023: 2.25 + 2 x 0.25 x 2.25 = 3.375. 13.50 + 3.375 + 4.50 = 21.375: over.
        r = run(**dict(kw, nec_edition=2023, isolated_grounds=[{"size": "12", "count": 4}]))
        self.assertEqual(r.answer["big enough"], "no")

    def test_c3_a_ground_from_a_canopy_is_left_out(self):
        # 13 cu in. 6 x #14 = 12.0. The one #14 ground comes from a domed canopy and ends in the box: 0.
        # Total 12.0 of 13: fits. Counted, it was 14.0 and failed.
        kw = dict(NONE, box_volume_cuin=13, conductors=[{"size": "14", "count": 6}], internal_clamps=0, devices=0)
        r = run(**dict(kw, grounds=[{"size": "14", "count": 1, "from_fixture_canopy": True}]))
        self.assertEqual(r.answer["box fill"], "12 of 13 cu in (92%)")
        self.assertEqual(r.answer["big enough"], "yes")
        r = run(**dict(kw, grounds=[{"size": "14", "count": 1, "from_fixture_canopy": "no"}]))
        self.assertEqual(r.answer["box fill"], "14 of 13 cu in (108%)")
        self.assertEqual(r.answer["big enough"], "no")

    def test_c4_unsaid_fixture_wires_are_worked_from_none_to_four(self):
        # 15.5 cu in. 6 x #14 = 12.0; 5 x #18 = 7.5; one #14 ground = 2.0. None excepted: 21.5, over.
        # Four #18 and the ground from a canopy: 12.0 + 1 x 1.5 = 13.5, fits. Between them: MARGINAL, asks how many.
        kw = dict(NONE, box_volume_cuin=15.5, grounds=[{"size": "14", "count": 1}], internal_clamps=0, devices=0,
                  conductors=[{"size": "14", "count": 6}, {"size": "18", "count": 5}])
        r = run(**kw)
        self.assertEqual(r.checks[0].state, "marginal")
        self.assertTrue(r.answer["big enough"].startswith("MARGINAL. How many of the 5 #16 or #18"))
        self.assertEqual(r.answer["box fill"], "13.5 to 21.5 of 15.5 cu in (87% to 139%), by the counts that could "
                                               "apply")
        # Split the way they say it, four from the canopy with the ground, one not: 12.0 + 1.5 = 13.5, fits.
        r = run(**dict(kw, conductors=[{"size": "14", "count": 6},
                                       {"size": "18", "count": 4, "from_fixture_canopy": "yes"},
                                       {"size": "18", "count": 1, "from_fixture_canopy": "no"}],
                       grounds=[{"size": "14", "count": 1, "from_fixture_canopy": "yes"}]))
        self.assertEqual(r.answer["box fill"], "13.5 of 15.5 cu in (87%)")
        self.assertEqual(r.answer["big enough"], "yes")
        # Fits with none excepted is a clean pass: in 30.3 cu in, 21.5 fits however they are counted.
        r = run(**dict(kw, box_volume_cuin=30.3))
        self.assertEqual(r.answer["big enough"], "yes")
        # Fails even with four and the ground excepted is a FAIL: in 12 cu in, 13.5 is over.
        r = run(**dict(kw, box_volume_cuin=12))
        self.assertEqual(r.answer["big enough"], "no")


class ShortCheck20261120(unittest.TestCase):
    """Astra's short check: two rare canopy edges."""

    def test_s1_a_fifth_fixture_wire_of_unsaid_origin_is_worked_both_ways(self):
        # 15.5 cu in. 6 x #14 = 12.0; one #14 ground = 2.0; four #18 said from the canopy, one #18 not said.
        # Fifth not from the canopy: four left out, 12.0 + 1.5 + 2.0 = 15.5, fits (13.5 with the ground off too).
        # Fifth from the canopy: five from the canopy is over four, so the exception does not apply and all five
        # count: 12.0 + 7.5 + 2.0 = 21.5, over. It used to say PASS at 13.5 to 15.5. Now MARGINAL, asking.
        kw = dict(NONE, box_volume_cuin=15.5, grounds=[{"size": "14", "count": 1}], internal_clamps=0, devices=0,
                  conductors=[{"size": "14", "count": 6}, {"size": "18", "count": 4, "from_fixture_canopy": True},
                              {"size": "18", "count": 1}])
        r = run(**kw)
        self.assertEqual(r.checks[0].state, "marginal")
        self.assertIn("1 #16 or #18 fixture wire whose origin was not said", r.answer["big enough"])
        self.assertIn("21.5", r.answer["box fill"])
        conductors = [dict(c) for c in kw["conductors"]]
        conductors[2]["from_fixture_canopy"] = "no"
        r = run(**dict(kw, conductors=conductors))
        self.assertEqual(r.answer["big enough"], "yes")
        conductors[2]["from_fixture_canopy"] = "yes"
        r = run(**dict(kw, conductors=conductors))
        self.assertEqual(r.answer["box fill"], "21.5 of 15.5 cu in (139%)")
        self.assertEqual(r.answer["big enough"], "no")

    def test_s2_the_ground_is_asked_only_where_a_fixture_is_plausible(self):
        # Astra's input: 13 cu in, 6 x #14 = 12.0, one #14 ground = 2.0. 14 of 13. Nothing says a fixture is
        # there (no fixture wires, no stud, no hickey), so the ground counts and it is a FAIL, not a question.
        kw = dict(NONE, box_volume_cuin=13, conductors=[{"size": "14", "count": 6}],
                  grounds=[{"size": "14", "count": 1}], internal_clamps=0, devices=0)
        r = run(**kw)
        self.assertEqual(r.answer["box fill"], "14 of 13 cu in (108%)")
        self.assertEqual(r.answer["big enough"], "no")
        # A fixture stud in the box: one allowance at #14 = 2.0. Counted 16.0 of 15.5 fails; with the fixture's
        # ground from the canopy 14.0 fits. It fails only by the ground, so MARGINAL asking where it comes from.
        r = run(**dict(kw, box_volume_cuin=15.5, fixture_studs=1))
        self.assertEqual(r.checks[0].state, "marginal")
        self.assertIn("Does the ground come in from a domed fixture canopy", r.answer["big enough"])
        # A hair under the heavy count, 16.0 of 15.997: over by 0.003, never "over by 0".
        r = run(**dict(kw, box_volume_cuin=15.997, fixture_studs=1))
        self.assertTrue(r.answer["room left"].endswith("over by 0.003 cu in counted the heavy way"),
                        r.answer["room left"])
        # Same box, ground said not from a canopy: a plain FAIL.
        r = run(**dict(kw, box_volume_cuin=15.5, fixture_studs=1,
                       grounds=[{"size": "14", "count": 1, "from_fixture_canopy": "no"}]))
        self.assertEqual(r.answer["big enough"], "no")
        # Fits with the ground counted: a clean PASS, no question, no range. 12.0 + 2.0 + 2.0 = 16.0 of 21.5.
        r = run(**dict(kw, box_volume_cuin=21.5, fixture_studs=1))
        self.assertEqual(r.answer["box fill"], "16 of 21.5 cu in (74%)")
        self.assertEqual(r.answer["big enough"], "yes")


class Chicago(unittest.TestCase):
    """City of Chicago runs: Chicago adopts the 2017 NEC (14E-1-010) and leaves 314.16 unchanged, so the edition is
    settled and never asked."""

    JOB = dict(NONE, box="4 sq x 2-1/8", conductors=[{"size": "12", "count": 12}],
               grounds=[{"size": "12", "count": 6}], internal_clamps=0, devices=0)

    def test_the_edition_is_2017_in_the_city(self):
        # 4 sq x 2-1/8 = 30.3. 12 x #12 = 27.00. Six #12 grounds.
        # Chicago, 2017 count: grounds once at #12 = 2.25. 27.00 + 2.25 = 29.25 of 30.3: fits, 97%.
        r = ohmni_calc.run("box-fill", dict(self.JOB, jurisdiction="chicago"))
        self.assertEqual(r.answer["box fill"], "29.25 of 30.3 cu in (97%)")
        self.assertEqual(r.answer["big enough"], "yes")
        self.assertIn("14E-1-010", r.answer["code edition"])
        self.assertIn("chicago_adoption", r.tables_used)
        self.assertNotIn("Chicago", r.answer)          # the core's "without change" line does not print
        self.assertTrue(any(st.label == "Code edition, City of Chicago" for st in r.steps))
        # Same input off a Chicago run: edition not said, so the 2023 default: 30.38 (2020 and later adds 2 x 0.25 x
        # 2.25 = 1.125), over, and no answer mentions Chicago.
        r = run(**self.JOB)
        self.assertEqual(r.checks[0].state, "fail")
        self.assertFalse(any("Chicago" in v or "chicago" in v for v in r.answer.values()))
        self.assertNotIn("chicago_adoption", r.tables_used)

    def test_another_edition_with_chicago_is_a_conflict(self):
        for said in ("2023", 2020, "NEC 2026"):
            with self.assertRaises(ValueError) as cm:
                ohmni_calc.run("box-fill", dict(self.JOB, jurisdiction="chicago", nec_edition=said))
            self.assertIn("14E-1-010", str(cm.exception))
        for said in ("2017", 2017, "chicago"):
            r = ohmni_calc.run("box-fill", dict(self.JOB, jurisdiction="chicago", nec_edition=said))
            self.assertEqual(r.answer["box fill"], "29.25 of 30.3 cu in (97%)")
        # Off Chicago, 2023 runs: 27.00 + 3.375 = 30.375 of 30.3, over.
        r = run(**dict(self.JOB, nec_edition="2023"))
        self.assertEqual(r.answer["big enough"], "no")

    def test_isolated_grounds_count_the_2017_way_in_the_city(self):
        # 4 sq x 1-1/2 = 21.0. 6 x #12 = 13.50; grounds once 2.25; isolated set once more 2.25; device 4.50.
        # Chicago (2017): 22.50 of 21, over by 1.5. Off Chicago, edition not said: the 2023 default, 20.25, fits.
        kw = dict(NONE, box="4 sq x 1-1/2", conductors=[{"size": "12", "count": 6}],
                  grounds=[{"size": "12", "count": 2}], isolated_grounds=[{"size": "12", "count": 2}],
                  internal_clamps=0, devices=[{"count": 1, "largest_conductor": "12"}])
        r = ohmni_calc.run("box-fill", dict(kw, jurisdiction="chicago"))
        self.assertEqual(r.answer["box fill"], "22.5 of 21 cu in (107%)")
        self.assertEqual(r.answer["big enough"], "no")
        r = run(**kw)
        self.assertEqual(r.checks[0].state, "pass")


if __name__ == "__main__":
    unittest.main()
