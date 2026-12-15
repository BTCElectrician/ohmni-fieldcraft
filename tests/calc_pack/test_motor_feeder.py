"""Motor feeder against contracts/motor-feeder.md. Run: python3 -m unittest discover -s tests

Every hand case in the contract is a test here, numbered the same. The arithmetic is in the comments, worked apart
from the calculator. Table 430.250 at 460 V: 2 hp 3.4 A, 5 hp 7.6, 20 hp 27, 25 hp 34, 30 hp 40, 50 hp 65,
200 hp 240. Table 430.52 percents: squirrel cage 300 non-time-delay fuse, 175 dual-element fuse, 250 inverse-time
breaker; wound rotor 150 for each. Standard sizes from 240.6(A), with 601 A among the fuse-only ratings.
"""
import re
import unittest

import ohmni_calc

B = {"volts": 460, "phase": 3, "material": "cu"}


def m(hp, kind="squirrel cage", device="inverse-time breaker", **extra):
    return dict(hp=hp, motor_type=kind, branch_device=device, **extra)


def run(inputs):
    return ohmni_calc.run("motor-feeder", inputs)


def check(r, start):
    hits = [c for c in r.checks if c.name.startswith(start)]
    assert len(hits) == 1, [c.name for c in r.checks]
    return hits[0]


D8_FUSE = dict(B, feeder_device="non-time-delay fuse",
               motors=[m(25, "squirrel cage, design B", "non-time-delay fuse"),
                       m(30, "wound rotor", "non-time-delay fuse"), m(30, "wound rotor", "non-time-delay fuse")])
# Hand case 13: two RTUs, three 2 hp fans on inverse-time breakers, 20 A continuous lighting, breaker feeder.
CASE13 = dict(B, feeder_device="breaker", mca_equipment=[dict(mca=32, mocp=45), dict(mca=24, mocp=35)],
              motors=[m(2), m(2), m(2)], other_loads=[dict(amps=20, continuous="yes")])


class HandCases(unittest.TestCase):
    def test_class_cc_feeder_stops_at_30_even_when_the_wire_would_allow_more(self):
        e = dict(B, feeder_device="Class CC fuse", motors=[m(15, device="Class CC"), m(5, device="breaker")])
        with self.assertRaisesRegex(ValueError, "Class CC.*30 A"):
            run(dict(e, device_amps=35))
        for mixed in ("breaker or Class CC fuse", "Class CC not permitted"):
            with self.assertRaisesRegex(ValueError, "ambiguous"):
                run(dict(e, feeder_device=mixed))
        for kind in ("Class CC fuse", "Class CC", "time delay Class CC fuses"):
            r = run(dict(e, feeder_device=kind, device_amps=30, conductor_size="3"))
            self.assertEqual(r.answer["feeder fuse"], "30 A maximum Class CC fuse")
            self.assertIn("Class CC", r.checks[-1].name)
            self.assertEqual(r.checks[-1].state, "pass")
            self.assertIn("Class CC", r.figure_svg)
            self.assertIn("30 A", next(s.result for s in r.steps if s.label == "Larger feeder wire"))
            self.assertFalse(any("Use a larger wire" in w for w in r.warnings))
        self.assertEqual(run(dict(e, feeder_device="fuse")).answer["feeder fuse"], "35 A maximum fuse")
        r = run(dict(e, motors=[m(15, device="instantaneous-trip breaker"), m(5)]))
        self.assertTrue(r.answer["largest branch"].startswith("30 A"))
        self.assertEqual(r.answer["feeder fuse"], "30 A maximum Class CC fuse")

    def test_large_running_load_does_not_suggest_nonexistent_class_cc_fuses(self):
        e = dict(B, feeder_device="Class CC fuse", motors=[m(25), m(5)])
        r = run(e)
        self.assertIn("Class CC", r.answer["FAILED"])
        self.assertIn("41.6 A", r.answer["feeder fuse"])
        self.assertNotIn("next size up", r.answer["feeder fuse"])
        self.assertFalse(any("Use a larger wire" in w for w in r.warnings))
        self.assertIn("FAIL", r.figure_svg)

    def test_case_9_annex_d_example_d8(self):
        # Wire: 1.25 x 40 + 40 + 34 = 124 A (Annex D Example D8). Lugs not said: #14 to #1 is 60 C on a circuit of
        # any rating (a terminal for 14 AWG through 1 AWG, 110.14(C)(1)(a)), so #1 is 110 A, short; 1/0 on a circuit
        # over 100 A is 75 C (110.14(C)(1)(b)), 150 A. Lugs marked 75 C would allow #1 at 130 A, and the answer says so.
        # Fuses: 25 hp 300% x 34 = 102, next up 110; 30 hp wound rotor 150% x 40 = 60. 110 + 40 + 40 = 190, down to 175.
        r = run(D8_FUSE)
        self.assertEqual(r.answer["wire load (430.24)"], "124 A")
        self.assertTrue(r.answer["feeder wire"].startswith("1/0 Cu at 75C (150 A, needs 124 A)"))
        self.assertIn("Every lug marked 75 C allows #1 Cu (130 A at 75C", r.answer["feeder wire"])
        self.assertEqual(r.answer["feeder fuse"], "175 A maximum fuse")
        self.assertEqual(r.answer["largest branch"], "110 A, motors[0] 25 hp")
        # Breakers: 250% x 34 = 85, next up 90; wound rotor 150% x 40 = 60. 90 + 80 = 170, down to 150.
        r = run(dict(D8_FUSE, feeder_device="breaker",
                     motors=[m(25, "squirrel cage, design B"), m(30, "wound rotor"), m(30, "wound rotor")]))
        self.assertEqual(r.answer["feeder breaker"], "150 A maximum breaker")

    def test_case_10_largest_device_on_the_smaller_motor(self):
        # 20 hp non-time-delay fuse 300% x 27 = 81, up to 90. 25 hp dual-element 175% x 34 = 59.5, up to 60.
        # Largest branch value 90 (the 20 hp) + the 25 hp's 34 = 124, down to 110 A, not 125.
        # Wire 1.25 x 34 + 27 = 69.5 A.
        r = run(dict(B, feeder_device="breaker", motors=[m(20, device="non-time-delay fuse"),
                                                         m(25, device="dual-element fuse")]))
        self.assertEqual(r.answer["feeder breaker"], "110 A maximum breaker")
        self.assertEqual(r.answer["largest branch"], "90 A, motors[0] 20 hp")
        self.assertEqual(r.answer["wire load (430.24)"], "69.5 A")

    def test_case_11_larger_wire_430_62_b(self):
        # Wire 1.25 x 7.6 + 15.2 = 24.7 A. 430.62(A): 2.5 x 7.6 = 19, up to 20; 20 + 15.2 = 35.2, down to 35 A.
        # #3 Cu at 75 C = 100 A, more than 24.7: 430.62(B) allows a device by the wire, 100 A: PASS.
        case = dict(B, feeder_device="breaker", motors=[m(5), m(5), m(5)], conductor_size="3",
                    terminals_marked_75c="yes", device_amps=100)
        r = run(case)
        self.assertEqual(r.answer["wire load (430.24)"], "24.7 A")
        self.assertIn("35 A by 430.62(A)", r.answer["feeder breaker"])
        self.assertTrue(r.answer["feeder breaker"].startswith("100 A maximum breaker (430.62(B)"))
        self.assertTrue(check(r, "100 A feeder breaker against the feeder maximum").passed)
        self.assertNotIn("MARGINAL", r.answer)
        # Lugs not said: #3 is held to 60 C, 85 A, so 430.62(B) allows 80 A; at 75 C it would allow 100: MARGINAL.
        r = run({k: v for k, v in case.items() if k != "terminals_marked_75c"})
        self.assertEqual(check(r, "100 A feeder breaker against the feeder maximum").state, "marginal")
        # Without the larger wire, 100 A is over the 35 A maximum.
        r = run(dict(B, feeder_device="breaker", motors=[m(5), m(5), m(5)], device_amps=100))
        self.assertEqual(check(r, "100 A feeder breaker against the feeder maximum").state, "fail")

    def test_case_12_other_loads_430_63(self):
        # Wire 1.25 x 65 + 65 + 1.25 x 40 + 20 = 216.25 A. Branch 2.5 x 65 = 162.5, up to 175.
        # 175 + 65 + 1.25 x 40 + 20 = 310, down to 300 A.
        r = run(dict(B, feeder_device="breaker", motors=[m(50), m(50)],
                     other_loads=[dict(amps=40, continuous="yes"), dict(amps=20, continuous="no")]))
        self.assertEqual(r.answer["wire load (430.24)"], "216.25 A")
        self.assertEqual(r.answer["feeder breaker"], "300 A maximum breaker")

    def test_case_13_rtus_fans_and_lighting(self):
        # Wire 32 + 24 + 3 x 3.4 + 0.25 x 3.4 + 1.25 x 20 = 92.05 A. Branch values: fans 2.5 x 3.4 = 8.5, up to 15;
        # RTUs 45 and 35. Largest 45. Light end 45 + 24 / 1.25 + 10.2 + 25 = 99.4, down to 90 A.
        # Heavy end 45 + 24 + 10.2 + 25 = 104.2, down to 100 A. 90 PASS, 100 MARGINAL, 110 FAIL.
        r = run(dict(CASE13, device_amps=90))
        self.assertEqual(r.answer["wire load (430.24)"], "92.05 A")
        self.assertTrue(r.answer["feeder breaker"].startswith("90 A maximum breaker; up to 100 A is MARGINAL"))
        self.assertTrue(check(r, "90 A feeder breaker against the feeder maximum").passed)
        self.assertEqual(check(run(dict(CASE13, device_amps=100)),
                               "100 A feeder breaker against the feeder maximum").state, "marginal")
        self.assertEqual(check(run(dict(CASE13, device_amps=110)),
                               "110 A feeder breaker against the feeder maximum").state, "fail")

    def test_case_14_fuse_and_breaker_boundary(self):
        # Branch 175% x 240 = 420, up to 450 (a fuse). 450 + 240 = 690: down to 601 A on a fuse feeder (fuse-only
        # rating), 600 A on a breaker. Wire 1.25 x 240 + 240 = 540 A: past 600 kcmil, two sets of 300 kcmil Cu at
        # 75 C, 2 x 285 = 570 A.
        motors = [m(200, device="dual-element fuse"), m(200, device="dual-element fuse")]
        r = run(dict(B, feeder_device="dual-element fuse", motors=motors))
        self.assertEqual(r.answer["feeder fuse"], "601 A maximum fuse")
        self.assertTrue(r.answer["feeder wire"].startswith("2 sets of 300 kcmil Cu at 75C (570 A total, needs 540 A)"))
        r = run(dict(B, feeder_device="breaker", motors=motors))
        self.assertEqual(r.answer["feeder breaker"], "600 A maximum breaker")


class Rules(unittest.TestCase):
    def test_interlocked_rows_count_one_at_a_time_for_the_wire_only(self):
        # Heat 40 A and a compressor of RLA 30 never run together. Wire: the compressor choice 1.25 x 30 = 37.5
        # against the heat choice 1.25 x 40 = 50, plus a 5 hp fan 7.6 either way. Heat: the fan is the largest motor,
        # 1.25 x 7.6 + 50 = 59.5; compressor: 1.25 x 30 + 7.6 = 45.1. Kept: 59.5 A.
        r = run(dict(B, feeder_device="breaker", motors=[m(5)],
                     compressors=[dict(rla=30, interlock_group="hvac")],
                     other_loads=[dict(amps=40, continuous="yes", electric_heat="yes", interlock_group="hvac")]))
        self.assertEqual(r.answer["wire load (430.24)"], "59.5 A")
        # The device counts both. Compressor 175% x 30 = 52.5: 2023 takes the next standard size up, 60 (440.22(A)
        # Exception No. 1), so 60 + 7.6 + 50 = 117.6, down to 110; 2017 rounds down to 50, so 107.6, down to 100.
        self.assertTrue(r.answer["feeder breaker"].startswith("110 A maximum"))
        r = run(dict(B, feeder_device="breaker", motors=[m(5)], nec_edition=2017,
                     compressors=[dict(rla=30, interlock_group="hvac")],
                     other_loads=[dict(amps=40, continuous="yes", electric_heat="yes", interlock_group="hvac")]))
        self.assertTrue(r.answer["feeder breaker"].startswith("100 A maximum"))

    def test_case_15_interlocked_loads_over_the_wire(self):
        # Wire, heat side: 1.25 x 7.6 + 50 = 59.5 A, #4 Cu at 60 C (70 A). The device counts every row (430.62 has no
        # interlock exception): 2023 60 + 7.6 + 50 = 117.6, down to 110 A (2017: 50 + 7.6 + 50 = 107.6, down to
        # 100 A). Rows that run together: 20 + 50 = 70 A.
        case = dict(B, feeder_device="breaker", motors=[m(5)], compressors=[dict(rla=30, interlock_group="hvac")],
                    other_loads=[dict(amps=40, continuous="yes", electric_heat="yes", interlock_group="hvac")])
        for edition, top in ((2023, 110), (2017, 100)):
            ed = dict(case, nec_edition=edition)
            r = run(ed)
            self.assertEqual(r.answer["feeder breaker"], f"{top} A maximum breaker", edition)
            self.assertTrue(any("only because loads that never run together" in w and "at or under 70 A" in w
                                for w in r.warnings), edition)
            self.assertEqual(check(run(dict(ed, device_amps=100)),
                                   f"100 A feeder breaker against the feeder maximum").state, "marginal", edition)
            self.assertTrue(check(run(dict(ed, device_amps=60)),
                                  f"60 A feeder breaker against the feeder maximum").passed, edition)
        # Without an interlock a device over the wire is 430.62(A) as printed (Annex D D8: 175 A on 1/0, 150 A).
        self.assertFalse(any("never run together" in w for w in run(D8_FUSE).warnings))

    def test_case_16_ground_from_the_heavy_end(self):
        # No device: heavy-end maximum 100 A (light end 90 A). Table 250.122 100 A row: #8 Cu.
        r = run(CASE13)
        step = [s for s in r.steps if s.label == "Equipment ground from the table"][0]
        self.assertEqual(step.substitution, "100 A device")
        self.assertEqual(r.answer["ground"], "#8 Cu")

    def test_case_17_larger_wire_raises_the_ground(self):
        # #12 is the minimum (6,530 cmil); #3 pulled (52,620): ratio 8.058. #8 (16,510) x 8.058 = 133,041 cmil, 2/0,
        # not larger than the #3 phases: #3 Cu.
        r = run(dict(B, feeder_device="breaker", motors=[m(5), m(5), m(5)], conductor_size="3",
                     terminals_marked_75c="yes", device_amps=100))
        self.assertEqual(r.answer["ground"], "#3 Cu")

    def test_small_compressor_names_the_floor_apart_from_the_next_size(self):
        # 2023: 1.75 x 4 = 7, next standard size up 10 (10 A is a standard size in 2023); the 15 A is Exception No. 3.
        r = run(dict(phase=3, volts=460, material="cu", compressors=[dict(rla=4)], feeder_device="breaker"))
        how = " ".join(str(s.substitution) for s in r.steps)
        self.assertIn("175% x 4 = 7 A, next standard size up 10 A (440.22(A) Exception No. 1); not under 15 A "
                      "(Exception No. 3), so 15 A", how)

    def test_small_compressor_2017_names_the_floor(self):
        r = run(dict(phase=3, volts=460, material="cu", compressors=[dict(rla=4)], feeder_device="breaker",
                     nec_edition=2017))
        how = " ".join(str(s.substitution) for s in r.steps)
        self.assertIn("175% x 4 = 7 A, under 15 A: not required under 15 A (the 440.22(A) Exception), so 15 A", how)
        self.assertNotIn("rounded down 15 A", how)

    def test_huge_compressor_has_no_size_up_above_the_table(self):
        r = run(dict(phase=3, volts=460, material="cu", compressors=[dict(rla=3500)], feeder_device="breaker"))
        self.assertTrue(r.answer["feeder breaker"].startswith("6000 A maximum"))

    def test_unsettled_edition_leads_with_the_lower_maximum(self):
        r = run(dict(phase=3, volts=460, material="cu", compressors=[dict(rla=30)], feeder_device="breaker",
                     jurisdiction="naperville"))
        self.assertTrue(r.answer["feeder breaker"].startswith("On the NEC 2017 tables: 50 A maximum breaker. On the "
                                                              "NEC 2023 tables: 60 A maximum breaker"))

    def test_single_phase_uses_table_430_248(self):
        # 230 V single-phase: 5 hp 28 A, 3 hp 17 A. Wire 1.25 x 28 + 17 = 52 A. Breakers 250%: 70, up to 70;
        # 42.5 up to 45. 70 + 17 = 87, down to 80.
        r = run({"volts": 230, "phase": 1, "material": "cu", "feeder_device": "breaker",
                 "motors": [{"hp": 5, "branch_device": "breaker"}, {"hp": 3, "branch_device": "breaker"}]})
        self.assertEqual(r.answer["wire load (430.24)"], "52 A")
        self.assertEqual(r.answer["feeder breaker"], "80 A maximum breaker")

    def test_drive_fed_motor_uses_the_drive_input_and_its_branch(self):
        # 25 hp on a drive: 38 A input against 34 A table, so 38; branch 60 A as the drive maker calls for.
        # With a 10 hp (14 A) on a breaker, 2.5 x 14 = 35. Wire 1.25 x 38 + 14 = 61.5. Device 60 + 14 = 74, down to 70.
        r = run(dict(B, feeder_device="breaker",
                     motors=[dict(hp=25, motor_type="squirrel cage", drive_input_amps=38, branch_device_amps=60),
                             m(10)]))
        self.assertEqual(r.answer["wire load (430.24)"], "61.5 A")
        self.assertEqual(r.answer["feeder breaker"], "70 A maximum breaker")

    def test_refusals_by_name(self):
        for extra, words in (({"demand_factor": "yes"}, "430.26"), ({"feeder_tap": "yes"}, "430.28"),
                             ({"motor_control_center": "yes"}, "430.94"), ({"duty": "intermittent"}, "continuous"),
                             ({"volts": 2400}, "600")):
            with self.assertRaises(ValueError, msg=extra) as e:
                run(dict(D8_FUSE, **extra))
            self.assertIn(words, str(e.exception), extra)
        # An instantaneous-trip branch counts at the feeder device's own percent: a feeder said only as "fuse" is
        # asked which kind (it was refused outright before 430.62(A) Exception No. 1 was built).
        with self.assertRaisesRegex(ValueError, "instantaneous"):
            run(dict(B, feeder_device="fuse", motors=[m(10, device="instantaneous-trip breaker")]))
        with self.assertRaisesRegex(ValueError, "on a drive"):
            run(dict(B, feeder_device="breaker", motors=[m(10, branch_device_amps=40)]))
        with self.assertRaisesRegex(ValueError, "No motor"):
            run(dict(B, feeder_device="breaker", other_loads=[dict(amps=20, continuous="no")]))
        with self.assertRaisesRegex(ValueError, "mix of single-phase and three-phase"):
            run(dict(B, feeder_device="breaker", motors=[m(10, phase=1)]))
        with self.assertRaises(ValueError):
            run(dict(D8_FUSE, notes="hi"))

    def test_no_judgment_or_reader_words(self):
        for inputs in (D8_FUSE, dict(CASE13, device_amps=100)):
            r = run(inputs)
            text = " ".join([s.formula + " " + s.substitution + " " + s.result for s in r.steps] + r.warnings
                            + [c.detail for c in r.checks] + list(r.answer.values()))
            for word in ("right", "safe", "legal", "fine", "OK", "machine", "person"):
                self.assertIsNone(re.search(rf"\b{word}\b", text), word)


class FinalReviewFixes(unittest.TestCase):
    """The independent review of 2026-12-10, each finding that held up, with the arithmetic done apart."""

    def test_his_parallel_sets_get_a_ground_in_each_raceway(self):
        # Two 25 hp: 1.25 x 34 + 34 = 76.5 A, one #3 picked. They give 2 sets of 1/0: every raceway gets its ground.
        r = run(dict(B, feeder_device="breaker", motors=[m(25), m(25)], conductor_size="1/0", conductor_sets=2))
        self.assertTrue(r.answer["ground"].endswith(" in each raceway"))
        self.assertTrue(any("a full-size ground in each raceway" in w for w in r.warnings))

    def test_ground_past_the_table_is_held_to_the_phase(self):
        # 6 sets of 1000 kcmil against 3 sets of 600 needed: 400 kcmil x 3.3333 = 1,333,333 cmil, past the table.
        r = run(dict(B, feeder_device="fuse", compressors=[{"rla": 1000}], conductor_size="1000", conductor_sets=6))
        step = [s for s in r.steps if s.label == "Ground goes up with the phases"][0]
        self.assertEqual(step.result, "over 1000 kcmil, the largest size in the table")
        self.assertEqual(r.answer["ground"], "1000 kcmil Cu in each raceway")

    def test_no_breaker_that_small_is_said_plainly(self):
        # Two 1 hp (2.1 A) on dual-element fuses: 175% x 2.1 = 3.675, up to the 6 A fuse; + 2.1 = 8.1 A. No breaker
        # is that small (10 A in 2023, 15 A in 2017): a plain refusal, not a crash.
        for edition, smallest in ((2023, 10), (2017, 15)):
            with self.assertRaises(ValueError) as e:
                run(dict(B, feeder_device="breaker", nec_edition=edition,
                         motors=[m(1, device="dual-element fuse"), m(1, device="dual-element fuse")]))
            self.assertIn(f"no standard breaker is that small: the smallest is {smallest} A", str(e.exception))

    def test_interlocked_device_is_held_to_the_wire_every_way(self):
        # 46 A compressor and 48 A heat interlocked: the heat is kept (48 x 1.25 = 60 A wire, #4 Cu, 70 A).
        # Device side: the light total 46 x 1.75 = 80.5, up to 90, against heat 48: 90, down to 90. A 150 A breaker
        # sits under the 150 A maximum only by adding the two; over the 70 A wire: MARGINAL, use 90 A or less.
        hvac = dict(B, feeder_device="breaker", compressors=[{"rla": 46, "interlock_group": "hvac"}],
                    other_loads=[{"amps": 48, "continuous": "yes", "electric_heat": "yes", "interlock_group": "hvac"}])
        c = check(run(dict(hvac, device_amps=150)), "150 A feeder breaker")
        self.assertEqual(c.state, "marginal")
        self.assertIn("Use 90 A or less", c.detail)
        # With a 5 hp beside them an 80 A breaker carries the load and is under every reading: PASS on both editions.
        both = dict(hvac, motors=[m(5)], other_loads=[dict(hvac["other_loads"][0], amps=46)], device_amps=80)
        for edition in (2023, 2017):
            self.assertEqual(check(run(dict(both, nec_edition=edition)), "80 A feeder breaker").state, "pass", edition)

    def test_device_under_the_running_load_fails(self):
        # D8 runs 34 + 40 + 40 = 114 A. A 15 A or 100 A fuse will not carry it, though under the 175 A maximum.
        for amps in (15, 100):
            c = check(run(dict(D8_FUSE, device_amps=amps)), f"{amps} A feeder fuse")
            self.assertEqual(c.state, "fail", amps)
            self.assertIn("Under the 114 A the loads draw running", c.detail)
        # Hand case 13 runs 3 x 3.4 + 32/1.25 + 24/1.25 + 20 = 75 A: its 90 A breaker carries it.
        self.assertTrue(check(run(dict(CASE13, device_amps=90)), "90 A feeder breaker").passed)

    def test_terminal_column_follows_the_device_he_gives(self):
        # Two 25 hp on 1/0 with a 150 A breaker: a circuit over 100 A, so 75 C (110.14(C)(1)(b)), 150 A: PASS.
        for lugs in ({}, {"terminals_marked_75c": "no"}):
            r = run(dict(B, feeder_device="breaker", motors=[m(25), m(25)], conductor_size="1/0", device_amps=150,
                         **lugs))
            self.assertTrue(check(r, "1/0 Cu carries 150 A at 75C").passed, lugs)
            self.assertEqual(check(r, "150 A feeder breaker").state, "pass", lugs)
        # Two 20 hp on #3 with a 100 A breaker: 100 A or less, 60 C unless marked, 85 A and a 90 A ceiling. At 75 C
        # #3 carries 100 A and 430.62(B) allows 100 A: MARGINAL on the lugs, not FAIL.
        c = check(run(dict(B, feeder_device="breaker", motors=[m(20), m(20)], conductor_size="3", device_amps=100)),
                  "100 A feeder breaker")
        self.assertEqual(c.state, "marginal")
        self.assertIn("110.14(C)(1)", c.detail)

    def test_compressor_past_the_table_says_so(self):
        # 175% x 3,500 = 6,125, over 6,000, the largest standard size.
        r = run(dict(B, feeder_device="fuse", compressors=[{"rla": 3500}]))
        step = [s for s in r.steps if s.label == "compressors[0] compressor"][0]
        self.assertIn("6,125 A, over the largest standard size, so 6,000 A, the top of the table", step.substitution)

    def test_tied_branches_print_both_ends(self):
        # 25 hp dual-element: 175% x 34 = 59.5, up to 60. Unit MCA 40 on a 60 A MOCP: also 60. Light end: the unit
        # is largest, + 34 = 94; heavy end: the motor is largest, + 40 = 100.
        r = run(dict(B, feeder_device="breaker", motors=[m(25, device="dual-element fuse")],
                     mca_equipment=[{"mca": 40, "mocp": 60}]))
        step = [s for s in r.steps if s.label == "Feeder breaker or fuse, most it may be"][0]
        self.assertIn("light end: 60 largest branch (mca_equipment[0] unit, MCA 40) + 34 other motors = 94 A",
                      step.substitution)
        self.assertIn("heavy end: 60 largest branch (motors[0] 25 hp) + 40 marked units = 100 A", step.substitution)


def refused(inputs):
    with unittest.TestCase().assertRaises(ValueError) as e:
        run(inputs)
    return str(e.exception)


# A 200 hp eight-pole motor at 890 rpm, 254 A on its plate (WEG W22 NEMA Premium catalog, eight-pole table, printed
# page 31), with a 50 hp (65 A) beside it, on inverse-time breakers.
SLOW200 = dict(B, feeder_device="breaker", motors=[m(200, low_speed_or_high_torque="yes", nameplate_fla=254), m(50)])


class NameplateCurrent(unittest.TestCase):
    """430.6(A)(1): a motor built for under 1,200 rpm or for high torque, and a shaded-pole or PSC fan or blower, count
    at the nameplate current; every other motor at the table. Each was taken at the table, or refused, before."""

    def test_low_speed_motor_counts_at_its_nameplate(self):
        # Wire 1.25 x 254 + 65 = 382.5 A: 600 kcmil Cu at 75 C (420 A); 500 kcmil (380 A) is short. At the table
        # (240 A) it read 365 A and 500 kcmil. Device: 2.5 x 254 = 635, up to 700; 700 + 65 = 765, down to 700 A.
        # Table 250.122 at 700 A (the 800 A row): 1/0 Cu.
        for row in (dict(low_speed_or_high_torque="yes"), dict(rpm=890), dict(rpm=890, low_speed_or_high_torque="no")):
            r = run(dict(SLOW200, motors=[m(200, nameplate_fla=254, **row), m(50)]))
            self.assertEqual(r.answer["wire load (430.24)"], "382.5 A", row)
            self.assertTrue(r.answer["feeder wire"].startswith("600 kcmil Cu at 75C (420 A"), row)
            self.assertEqual(r.answer["feeder breaker"], "700 A maximum breaker", row)
            self.assertEqual(r.answer["ground"], "1/0 Cu", row)
            self.assertEqual(r.answer["largest branch"], "700 A, motors[0] 200 hp, low-speed or high-torque", row)
        # They said no and the rpm says 890: the rpm wins, and a warning says so (as motor-circuit does).
        r = run(dict(SLOW200, motors=[m(200, nameplate_fla=254, rpm=890, low_speed_or_high_torque="no"), m(50)]))
        self.assertTrue(any("The rpm wins" in w for w in r.warnings))
        # "No" with no rpm, or an rpm of 1,200 or more: the table, 240 A.
        r = run(dict(SLOW200, motors=[m(200, low_speed_or_high_torque="no", rpm=1785), m(50)]))
        self.assertEqual(r.answer["wire load (430.24)"], "365 A")

    def test_slow_words_in_the_motor_type_ask_for_the_nameplate(self):
        for kind in ("squirrel cage 900 rpm", "squirrel cage, low speed", "squirrel cage, high torque"):
            text = refused(dict(SLOW200, motors=[m(200, kind), m(50)]))
            self.assertIn("motors[0].nameplate_fla", text, kind)
            self.assertIn("430.6(A)(1)", text, kind)
        # Said slow, the words run: the nameplate counts.
        r = run(dict(SLOW200, motors=[m(200, "squirrel cage 890 rpm", low_speed_or_high_torque="yes",
                                          nameplate_fla=254), m(50)]))
        self.assertEqual(r.answer["feeder breaker"], "700 A maximum breaker")
        # A slow motor still needs its nameplate amps, and a 230 V figure on a 460 V job is refused.
        self.assertIn("Missing input: motors[0].nameplate_fla",
                      refused(dict(SLOW200, motors=[m(200, rpm=890), m(50)])))
        self.assertIn("2.12 times the table current", refused(dict(SLOW200, motors=[
            m(200, low_speed_or_high_torque="yes", nameplate_fla=508), m(50)])))
        # A two-speed pair is still the multispeed refusal.
        self.assertIn("names a speed", refused(dict(SLOW200, motors=[m(200, "squirrel cage, 1800/900 rpm")])))

    def test_design_d_asks_whether_it_is_high_torque(self):
        # 20 hp (27 A) design D. Not said: asked. No: the table, 2.5 x 27 = 67.5, up to 70 A.
        self.assertIn("low_speed_or_high_torque", refused(dict(B, feeder_device="breaker",
                                                               motors=[m(20, "squirrel cage, design D")])))
        r = run(dict(B, feeder_device="breaker", motors=[m(20, "squirrel cage, design D",
                                                           low_speed_or_high_torque="no")]))
        self.assertEqual(r.answer["feeder breaker"], "70 A maximum breaker")
        # Design C runs at the table, as before.
        self.assertEqual(run(dict(B, feeder_device="breaker", motors=[m(20, "squirrel cage, design C")]))
                         .answer["feeder breaker"], "70 A maximum breaker")

    def test_torque_motor_names_its_rule(self):
        self.assertIn("430.6(B)", refused(dict(B, feeder_device="breaker", motors=[m(20, "torque motor")])))

    def test_shaded_pole_and_psc_fans_count_at_their_nameplate(self):
        # 230 V single-phase: a 1/8 hp shaded-pole fan at 1.5 A and a PSC blower at 2.4 A (no horsepower), with a
        # 5 hp (28 A). Wire 1.25 x 28 + 1.5 + 2.4 = 38.9 A. Branches: 2.5 x 28 = 70; the fans 3.75 and 6, up to 10.
        # Device 70 + 3.9 = 73.9, down to 70 A.
        r = run({"volts": 230, "phase": 1, "material": "cu", "feeder_device": "breaker", "motors": [
            {"hp": "1/8", "motor_type": "shaded pole fan", "nameplate_fla": 1.5, "branch_device": "breaker"},
            {"motor_type": "PSC blower", "nameplate_fla": 2.4, "branch_device": "breaker"},
            {"hp": 5, "branch_device": "breaker"}]})
        self.assertEqual(r.answer["wire load (430.24)"], "38.9 A")
        self.assertEqual(r.answer["feeder breaker"], "70 A maximum breaker")
        # Without its nameplate amps a PSC fan is asked for them, not taken at the 3.6 A table row.
        text = refused({"volts": 230, "phase": 1, "material": "cu", "feeder_device": "breaker",
                        "motors": [{"hp": "1/3", "motor_type": "PSC", "branch_device": "breaker"}]})
        self.assertIn("Missing input: motors[0].nameplate_fla", text)
        # Shaded-pole and PSC motors run single-phase: on a three-phase feeder it is the mix refusal.
        self.assertIn("mix of single-phase and three-phase", refused(dict(B, feeder_device="breaker", motors=[
            dict(motor_type="PSC", nameplate_fla=2, branch_device="breaker")])))

    def test_amps_and_service_factor_are_refused_with_the_reason(self):
        text = refused(dict(B, feeder_device="breaker",
                            motors=[dict(motor_type="squirrel cage", branch_device="breaker", nameplate_fla=30)]))
        self.assertIn("gives amps and no horsepower. Give the horsepower off the nameplate", text)
        for extra in (dict(nameplate_fla=30), dict(fla=30)):
            text = refused(dict(B, feeder_device="breaker", motors=[m(25, **extra)]))
            self.assertIn("430.6(A)(1)", text, extra)
            self.assertIn("430.6(A)(2)", text, extra)
            self.assertNotIn("misspelled", text, extra)
        text = refused(dict(B, feeder_device="breaker", motors=[m(25, service_factor=1.15)]))
        self.assertIn("the service factor sets the overload (430.32(A)(1))", text)


# Hand case 13's rooftop line, from the makers' own electrical data tables: Carrier 50TC-28 and 50TC-17 (50TC-15PD,
# component and MCA/MOCP tables), Lennox LCH242H4 (LCH engineering handbook, 20 ton electrical data), Trane THC067E4
# (RT-PRC048R-EN, electrical data tables). 460 V three-phase.
RTUS = [dict(mca=52.9, mocp=60, compressor_rla=[18.6, 18.6], fan_amps=[0.9, 0.9, 0.9, 0.9, 7.4]),
        dict(mca=41.7, mocp=50, compressor_rla=[14.7, 16.7], fan_amps=[0.9, 0.9, 0.9, 3.4]),
        dict(mca=54, mocp=60, compressor_rla=[8, 8, 8, 8], fan_amps=[1.3, 1.3, 1.3, 1.3, 1.3, 1.3, 11]),
        dict(mca=16, mocp=20, compressor_rla=7.6, fan_amps=[1.0, 4.7])]
BARE = [dict(mca=u["mca"], mocp=u["mocp"]) for u in RTUS]


class NoStandardSizeFits(unittest.TestCase):
    """The printed maximum never fails the answer's own running-load check."""

    def test_marked_units_with_no_size_between_say_so(self):
        # Light end 60 + (41.7 + 54 + 16) / 1.25 = 149.36, down to 125 A; the units draw (52.9 + 41.7 + 54 + 16) /
        # 1.25 = 131.68 A running. No standard size lies between: the answer says so and gives the ways on.
        r = run(dict(B, feeder_device="breaker", mca_equipment=BARE))
        line = r.answer["feeder breaker"]
        self.assertTrue(line.startswith("No standard breaker fits: the most it may be is 125 A, under the 131.68 A"))
        self.assertIn("compressor_rla and fan_amps", line)
        self.assertIn("2/0 Cu carries 175 A, more than the 430.24 load, so 430.62(B) allows up to 175 A", line)
        self.assertIn("150 A, the next size up, is MARGINAL", line)
        self.assertEqual(check(run(dict(B, feeder_device="breaker", mca_equipment=BARE, device_amps=125)),
                               "125 A feeder breaker").state, "fail")
        self.assertEqual(check(run(dict(B, feeder_device="breaker", mca_equipment=BARE, device_amps=150)),
                               "150 A feeder breaker").state, "marginal")

    def test_unit_amps_give_the_figure_worked_from_them(self):
        # Running 48.2 + 37.5 + 50.8 + 13.3 = 149.8 A. Largest MOCP 60 (two tie): 60 + 37.5 + 50.8 + 13.3 = 161.6
        # with the 50TC-28 counted largest, down to 150 A, which carries 149.8 A: PASS. Wire stays at the MCAs.
        r = run(dict(B, feeder_device="breaker", mca_equipment=RTUS))
        self.assertEqual(r.answer["feeder breaker"], "150 A maximum breaker")
        self.assertEqual(r.answer["wire load (430.24)"], "164.6 A")
        self.assertTrue(check(run(dict(B, feeder_device="breaker", mca_equipment=RTUS, device_amps=150)),
                              "150 A feeder breaker").passed)
        # Two units, the 50TC-28 and the LCH242: from the MCAs 60 + 43.2 = 103.2, down to 100 A; from the amps
        # 60 + 50.8 = 110.8 (or 60 + 48.2), down to 110 A.
        self.assertTrue(run(dict(B, feeder_device="breaker", mca_equipment=[BARE[0], BARE[2]]))
                        .answer["feeder breaker"].startswith("100 A maximum breaker"))
        self.assertEqual(run(dict(B, feeder_device="breaker", mca_equipment=[RTUS[0], RTUS[2]]))
                         .answer["feeder breaker"], "110 A maximum breaker")

    def test_unit_amps_that_cannot_make_the_mca_are_refused(self):
        # 35 + 10 = 45 A running against a 40 A MCA: the unit draws more than its own MCA. Not off one plate.
        text = refused(dict(B, feeder_device="breaker", mca_equipment=[dict(mca=40, mocp=50, compressor_rla=35,
                                                                             fan_amps=10)]))
        self.assertIn("over the 40 A MCA marked", text)

    def test_an_inverter_mca_under_125_percent_of_the_compressor_is_taken_as_marked(self):
        # Daikin RX18AXVJU submittal p1: 208 V 1-ph, compressor 16.0, fan 0.99, MCA 16.4, MOP 20. 1.25 x 16 + 0.99 =
        # 20.99 A is over the marked MCA, as inverter units mark it. The marked MCA governs (440.4(B)); the unit
        # counts at its running 16.99 A. This plate used to be refused as "No plate marks that".
        r = run(dict(B, volts=208, phase=1, feeder_device="breaker",
                     mca_equipment=[dict(mca=16.4, mocp=20, compressor_rla=16.0, fan_amps=0.99)]))
        step = [s for s in r.steps if s.label.startswith("mca_equipment[0]")][0]
        self.assertEqual(step.result, "16.99 A, branch 20 A")
        self.assertIn("the marked MCA governs", step.substitution)
        self.assertEqual(r.answer["feeder breaker"], "20 A maximum breaker")
        self.assertEqual(r.answer["ground"], "#12 Cu")

    def test_heater_inside_the_mca_counts_as_a_range(self):
        # 50HC-04 with its heater row: MCA 18.3, compressor 5.8, fans 0.5 and 4.0. Motors 1.25 x 5.8 + 4.5 = 11.75;
        # 6.55 A more inside the MCA, counted 5.24 to 6.55. Running 10.3 + 5.24 = 15.54 to 16.85 A.
        r = run(dict(B, feeder_device="fuse", mca_equipment=[dict(mca=18.3, mocp=20, compressor_rla=5.8,
                                                                  fan_amps=[0.5, 4.0])]))
        step = [s for s in r.steps if s.label.startswith("mca_equipment[0]")][0]
        self.assertEqual(step.result, "15.54 to 16.85 A, branch 20 A")

    def test_motor_feeder_with_no_size_between_offers_the_next_size_up(self):
        # A 50 hp wound rotor (65 A) on a breaker, 150% x 65 = 97.5, up to 100, and 1,090 A noncontinuous:
        # 100 + 1,090 = 1,190, down to 1000 A; it draws 65 + 1,090 = 1,155 A. 1200 A is the next size up: MARGINAL,
        # for the inspector; 1600 A FAILs. Ground for 1200 A: 3/0 Cu.
        case = dict(B, feeder_device="breaker", motors=[m(50, "wound rotor")],
                    other_loads=[dict(amps=1090, continuous="no")])
        r = run(case)
        self.assertTrue(r.answer["feeder breaker"].startswith("No standard breaker fits: the most it may be is 1000 A"))
        self.assertIn("1200 A, the next size up, is MARGINAL: over the 1000 A maximum", r.answer["feeder breaker"])
        self.assertTrue(r.answer["ground"].startswith("3/0 Cu"))
        self.assertEqual(check(run(dict(case, device_amps=1200)), "1,200 A feeder breaker").state, "marginal")
        self.assertEqual(check(run(dict(case, device_amps=1600)), "1,600 A feeder breaker").state, "fail")


class TerminalColumnWording(unittest.TestCase):
    def test_lugs_not_said_names_the_smaller_wire_75c_lugs_allow(self):
        # One 75 hp (96 A): 120 A. Not said, #1 is held to 60 C (110 A), so 1/0 at 75 C (150 A); marked 75 C, #1 at
        # 130 A. Same rule as before; the answer now says it.
        r = run(dict(B, feeder_device="breaker", motors=[m(75)]))
        self.assertTrue(r.answer["feeder wire"].startswith("1/0 Cu at 75C (150 A, needs 120 A). Every lug marked "
                                                           "75 C allows #1 Cu (130 A at 75C"))
        r = run(dict(B, feeder_device="breaker", motors=[m(75)], terminals_marked_75c="yes"))
        self.assertTrue(r.answer["feeder wire"].startswith("#1 Cu at 75C (130 A, needs 120 A). Table"))
        r = run(dict(B, feeder_device="breaker", motors=[m(75)], terminals_marked_75c="no"))
        self.assertNotIn("Every lug marked 75 C", r.answer["feeder wire"])


def answer_numbers(r):
    a = r.answer
    dev = next(v for k, v in a.items() if k in ("feeder breaker", "feeder fuse"))
    return a["wire load (430.24)"], a["feeder wire"].split(" at ")[0], dev, a["ground"]


class RealExamples(unittest.TestCase):
    """Published worked examples and feeders built from real motor plates, against hand values worked apart from the
    calculator. Annex D Example D8 is hand case 9 above. Numbers only."""

    def test_eepower_2024_example_1(self):
        # EEPower technical article on motor feeder short-circuit protection (L. Mari, 2024-10-15), Example 1: 200 V
        # motors on dual-element fuses, 40 hp wound rotor (120 A), two 25 hp (78.2 A), 10 hp (32.2), 5 hp (17.5);
        # breaker feeder. Wire 1.25 x 120 + 78.2 + 78.2 + 32.2 + 17.5 = 356.1 A, 500 kcmil Cu (380 A). Branches:
        # wound rotor 1.5 x 120 = 180, up to 200; 25 hp 1.75 x 78.2 = 136.85, up to 150. 200 + 206.1 = 406.1, down to
        # 400 A. Ground #3 Cu. (Its motors are 200 V on a 208 V supply; entered at 200 V.)
        r = run(dict(B, volts=200, feeder_device="breaker", motors=[
            m(40, "wound rotor", "dual-element fuse"), m(25, device="dual-element fuse"),
            m(25, device="dual-element fuse"), m(10, device="dual-element fuse"), m(5, device="dual-element fuse")]))
        self.assertEqual(answer_numbers(r), ("356.1 A", "500 kcmil Cu", "400 A maximum breaker", "#3 Cu"))

    def test_eepower_2024_example_1_as_200_volt_motors_on_208(self):
        # The same Example 1 entered the way the job reads it: 200 V motors (motor_volts 200) on the 208 V supply.
        # Each motor reads the 200 V column, so the same 356.1 A, 500 kcmil Cu, 400 A, #3 Cu.
        r = run(dict(B, volts=208, feeder_device="breaker", motors=[
            m(40, "wound rotor", "dual-element fuse", motor_volts=200), m(25, device="dual-element fuse", motor_volts=200),
            m(25, device="dual-element fuse", motor_volts=200), m(10, device="dual-element fuse", motor_volts=200),
            m(5, device="dual-element fuse", motor_volts=200)]))
        self.assertEqual(answer_numbers(r), ("356.1 A", "500 kcmil Cu", "400 A maximum breaker", "#3 Cu"))
        # Entered at 208 V with no motor voltage it reads the 208 V column, a smaller feeder: the column matters.
        r = run(dict(B, volts=208, feeder_device="breaker", motors=[
            m(40, "wound rotor", "dual-element fuse"), m(25, device="dual-element fuse"),
            m(25, device="dual-element fuse"), m(10, device="dual-element fuse"), m(5, device="dual-element fuse")]))
        self.assertNotEqual(r.answer["wire load (430.24)"], "356.1 A")

    def test_eepower_2024_example_2_mixed_phase(self):
        # Example 2: 208Y/120 V; 10 hp (32.2 A) and 7.5 hp (25.3 A) three-phase 200 V motors, and a 1-1/2 hp
        # single-phase 115 V motor (20 A, Table 430.248) line to neutral; inverse-time breakers, breaker feeder, 75 C
        # lugs. The heaviest line carries all three: wire 1.25 x 32.2 + 25.3 + 20 = 85.55 A, #3 Cu at 75 C (100 A).
        # Branches 2.5 x 32.2 = 80.5, up to 90; 63.25 up to 70; 50. 90 + 25.3 + 20 = 135.3, down to 125 A. #6 Cu.
        r = run(dict(B, volts=208, feeder_device="breaker", terminals_marked_75c="yes", motors=[
            m(10, motor_volts=200), m(7.5, motor_volts=200),
            dict(hp=1.5, phase=1, motor_volts=115, branch_device="breaker")]))
        self.assertEqual(answer_numbers(r), ("85.55 A", "#3 Cu", "125 A maximum breaker", "#6 Cu"))

    def test_holt_ecm_2004_example_2_mixed_phase(self):
        # Mike Holt, EC&M 2004-05-01, Example 2 (NEC 2002): 208Y/120 V; three 1 hp 120 V single-phase (16 A), three
        # 5 hp 208 V single-phase (30.8 A), one 15 hp 208 V three-phase wound rotor (46.2 A); inverse-time breakers.
        # The article spreads them one 1 hp to each line and one 5 hp to each pair, so a line carries the 15 hp, two
        # 5 hp and one 1 hp: 1.25 x 46.2 + 30.8 + 30.8 + 16 = 135.35 A (printed as about 136), 1/0 Cu at 75 C (150 A).
        # The article gives no feeder device; worked apart: branches 5 hp 2.5 x 30.8 = 77, up to 80; 15 hp wound
        # rotor 1.5 x 46.2 = 69.3, up to 70; 1 hp 40. Line A: 80 + 46.2 + 30.8 + 16 = 173, down to 150 A. #6 Cu.
        motors = [m(15, "wound rotor"),
                  *[dict(hp=5, phase=1, branch_device="breaker", lines=x) for x in ("A-B", "B-C", "C-A")],
                  *[dict(hp=1, phase=1, motor_volts=120, branch_device="breaker", lines=x) for x in ("A-N", "B-N", "C-N")]]
        r = run(dict(B, volts=208, feeder_device="breaker", motors=motors))
        self.assertEqual(answer_numbers(r), ("135.35 A", "1/0 Cu", "150 A maximum breaker", "#6 Cu"))
        # Lines not said: the wire takes all of them on the same line, the most it could carry: 57.75 + 3 x 30.8 +
        # 3 x 16 = 198.15 A, 3/0 Cu (200 A). The device takes the least maximum of every arrangement (see MixedPhase):
        # 150 A, MARGINAL up to the stacked 225 A; ground from 225 A, #4 Cu.
        r = run(dict(B, volts=208, feeder_device="breaker", motors=[{k: v for k, v in x.items() if k != "lines"}
                                                                    for x in motors]))
        self.assertEqual(answer_numbers(r)[0:2] + answer_numbers(r)[3:], ("198.15 A", "3/0 Cu", "#4 Cu"))
        self.assertTrue(r.answer["feeder breaker"].startswith("150 A maximum breaker; up to 225 A is MARGINAL: give "
                                                              "the lines"))
        self.assertTrue(any(w.startswith("Lines not said for motors[1]") for w in r.warnings))

    def test_eepower_2024_example_3_instantaneous_trip(self):
        # Example 3: 480 V, 100 hp (124 A) and 50 hp (65 A) squirrel cage on instantaneous-trip breakers, inverse-time
        # breaker feeder. Each counts at the inverse-time breaker's 250 percent: 310, up to 350; 162.5, up to 175.
        # Wire 1.25 x 124 + 65 = 220 A, 4/0 Cu at 75 C (230 A). 350 + 65 = 415, down to 400 A. Ground #3 Cu.
        case = dict(B, volts=480, feeder_device="breaker", motors=[m(100, device="instantaneous-trip breaker"),
                                                                   m(50, device="instantaneous-trip breaker")])
        for edition in (2023, 2017):
            r = run(dict(case, nec_edition=edition))
            self.assertEqual(answer_numbers(r), ("220 A", "4/0 Cu", "400 A maximum breaker", "#3 Cu"), edition)

    def test_eepower_2024_example_4(self):
        # Example 4: Example 1 plus 50 A continuous lighting. Wire 356.1 + 62.5 = 418.6 A: 600 kcmil Cu carries 420 A
        # (the article prints 800 kcmil beside a 420 A ampacity, a publication error: 420 A is 600 kcmil).
        # Device 406.1 + 62.5 = 468.6, down to 450 A. Ground #2 Cu.
        r = run(dict(B, volts=200, feeder_device="breaker", other_loads=[dict(amps=50, continuous="yes")], motors=[
            m(40, "wound rotor", "dual-element fuse"), m(25, device="dual-element fuse"),
            m(25, device="dual-element fuse"), m(10, device="dual-element fuse"), m(5, device="dual-element fuse")]))
        self.assertEqual(answer_numbers(r), ("418.6 A", "600 kcmil Cu", "450 A maximum breaker", "#2 Cu"))

    def test_holt_ecm_2016(self):
        # Mike Holt, EC&M "Stumped by the Code", 2016-06-20: 460 V, 20 hp (27 A) and 10 hp (14 A) on inverse-time
        # breakers, 75 C terminals. Wire 1.25 x 27 + 14 = 47.75 A, #8 Cu at 75 C (50 A). Branches 2.5 x 27 = 67.5, up
        # to 70; 35. 70 + 14 = 84, down to 80 A. Ground #8 Cu.
        r = run(dict(B, feeder_device="breaker", terminals_marked_75c="yes", motors=[m(20), m(10)]))
        self.assertEqual(answer_numbers(r), ("47.75 A", "#8 Cu", "80 A maximum breaker", "#8 Cu"))

    def test_holt_ecm_2004_examples_1_and_3(self):
        # Mike Holt, EC&M "Motor Calculations, Part 2: Feeders", 2004-05-01 (NEC 2002). 230 V single-phase.
        # Example 1: 7.5 hp (40 A) and 5 hp (28 A), 75 C terminals. Wire 1.25 x 40 + 28 = 78 A, #4 Cu (85 A). The
        # article gives no branch device; on inverse-time breakers: 2.5 x 40 = 100; 100 + 28 = 128, down to 125 A,
        # ground #6 Cu.
        r = run({"volts": 230, "phase": 1, "material": "cu", "feeder_device": "breaker", "terminals_marked_75c": "yes",
                 "motors": [{"hp": 7.5, "branch_device": "breaker"}, {"hp": 5, "branch_device": "breaker"}]})
        self.assertEqual(answer_numbers(r), ("78 A", "#4 Cu", "125 A maximum breaker", "#6 Cu"))
        # Example 3: 5 hp (28 A) and 3 hp (17 A) on inverse-time breakers. Wire 1.25 x 28 + 17 = 52 A, #6 Cu at 60 C
        # (55 A). Branches 70 and 42.5, up to 45. 70 + 17 = 87, down to 80 A. Ground #8 Cu.
        r = run({"volts": 230, "phase": 1, "material": "cu", "feeder_device": "breaker",
                 "motors": [{"hp": 5, "branch_device": "breaker"}, {"hp": 3, "branch_device": "breaker"}]})
        self.assertEqual(answer_numbers(r), ("52 A", "#6 Cu", "80 A maximum breaker", "#8 Cu"))

    def test_pump_station_with_interlocked_standby(self):
        # Three 40 hp pumps (52 A; Nidec HOLLOSHAFT plates read 45 A, under the table), two of them lead and standby
        # in one interlock group, a 5 hp fan (7.6 A), 10 A continuous; 460 V, inverse-time breakers. Wire 1.25 x 52
        # + 52 + 7.6 + 12.5 = 137.1 A, 1/0 Cu (150 A). Device counts every row: 2.5 x 52 = 130, up to 150;
        # 150 + 52 + 52 + 7.6 + 12.5 = 274.1, down to 250 A. Ground #4 Cu.
        r = run(dict(B, feeder_device="breaker", other_loads=[dict(amps=10, continuous="yes")],
                     motors=[m(40), m(40, interlock_group="lag"), m(40, interlock_group="lag"), m(5)]))
        self.assertEqual(answer_numbers(r), ("137.1 A", "1/0 Cu", "250 A maximum breaker", "#4 Cu"))

    def test_mcc_with_a_continuous_load(self):
        # 460 V, fuse feeder: 25 hp (34 A) and 5 hp (7.6 A) on dual-element fuses; 15 hp (21), 10 hp (14), two 1 hp
        # (2.1) on breakers; 30 A continuous, 12 A noncontinuous. Wire 1.25 x 34 + 21 + 14 + 7.6 + 4.2 + 37.5 + 12 =
        # 138.8 A, 1/0 Cu. Branches tie at 60: 25 hp 1.75 x 34 = 59.5, up to 60; 15 hp 2.5 x 21 = 52.5, up to 60.
        # Counting the 15 hp as the largest: 60 + 34 + 14 + 7.6 + 4.2 + 37.5 + 12 = 169.3, down to 150 A. Ground #6.
        r = run(dict(B, feeder_device="fuse", other_loads=[dict(amps=30, continuous="yes"), dict(amps=12, continuous="no")],
                     motors=[m(25, device="dual-element fuse"), m(15), m(10), m(5, device="dual-element fuse"), m(1),
                             m(1)]))
        self.assertEqual(answer_numbers(r), ("138.8 A", "1/0 Cu", "150 A maximum fuse", "#6 Cu"))

    def test_575_volt_feeder(self):
        # 575 V: 75 hp (77 A), 40 hp (41), 10 hp (11) on inverse-time breakers. Wire 1.25 x 77 + 41 + 11 = 148.25 A,
        # 1/0 Cu. Branch 2.5 x 77 = 192.5, up to 200; 200 + 52 = 252, down to 250 A. Ground #4 Cu.
        r = run(dict(B, volts=575, feeder_device="breaker", motors=[m(75), m(40), m(10)]))
        self.assertEqual(answer_numbers(r), ("148.25 A", "1/0 Cu", "250 A maximum breaker", "#4 Cu"))

    def test_low_speed_200_hp(self):
        # The WEG eight-pole 200 hp, 254 A at 890 rpm (W22 catalog, printed page 31), and a 50 hp. Worked in
        # NameplateCurrent above: 382.5 A, 600 kcmil Cu, 700 A, 1/0 Cu.
        r = run(dict(SLOW200, motors=[m(200, rpm=890, nameplate_fla=254), m(50)]))
        self.assertEqual(answer_numbers(r), ("382.5 A", "600 kcmil Cu", "700 A maximum breaker", "1/0 Cu"))


class MixedPhase(unittest.TestCase):
    """Single-phase motors on a three-phase feeder: 430.24 and 430.62(A) worked line by line, on the heaviest line."""

    def test_lines_said_and_not_said(self):
        # 208 V on breakers: a 10 hp three-phase (30.8 A), a 3 hp single-phase 208 V (18.7 A) on A-B, and a 1 hp
        # 115 V (16 A) on C-N. Line A (and B): 1.25 x 30.8 + 18.7 = 57.2 A; line C: 38.5 + 16 = 54.5. Heaviest 57.2 A.
        r = run(dict(B, volts=208, feeder_device="breaker", motors=[
            m(10), dict(hp=3, phase=1, branch_device="breaker", lines="A-B"),
            dict(hp=1, phase=1, motor_volts=115, branch_device="breaker", lines="C-N")]))
        self.assertEqual(r.answer["wire load (430.24)"], "57.2 A")
        self.assertTrue(any(s.label == "Single-phase motors on a three-phase feeder" for s in r.steps))
        self.assertTrue(any("neutral is not sized here" in w for w in r.warnings))
        # Lines not said: both on line A, 38.5 + 18.7 + 16 = 73.2 A.
        r = run(dict(B, volts=208, feeder_device="breaker", motors=[
            m(10), dict(hp=3, phase=1, branch_device="breaker"),
            dict(hp=1, phase=1, motor_volts=115, branch_device="breaker")]))
        self.assertEqual(r.answer["wire load (430.24)"], "73.2 A")

    def test_lines_not_said_keep_the_least_maximum(self):
        # Holt 2004 Example 2 with no lines: 15 hp wound rotor (46.2 A, branch 70), three 5 hp 208 V (30.8 A, branch
        # 80), three 1 hp 120 V (16 A, branch 40); 208 V, breakers. Stacking every single-phase motor on line A would
        # make the maximum 80 + 46.2 + 2 x 30.8 + 3 x 16 = 235.8, down to 225 A: too high if they are spread. Every
        # arrangement: three line-to-line motors touch the three lines six times, so some line has two 5 hp; the
        # three line-to-neutral motors put one 1 hp on each line or two on one. The least heaviest line is the even
        # spread: 80 + 46.2 + 30.8 + 16 = 173, down to 150 A. Floor: all on one line draws 46.2 + 92.4 + 48 = 186.6
        # A; spread, 46.2 + 61.6 + 16 = 123.8 A. So 150 A is the sure maximum, and 125 to 225 A is MARGINAL (give the
        # lines); 100 A is under every arrangement's running current and 250 A over every maximum: FAIL.
        case = dict(B, volts=208, feeder_device="breaker", motors=[
            m(15, "wound rotor"), *[dict(hp=5, phase=1, branch_device="breaker") for _ in range(3)],
            *[dict(hp=1, phase=1, motor_volts=120, branch_device="breaker") for _ in range(3)]])
        r = run(case)
        self.assertTrue(r.answer["feeder breaker"].startswith("150 A maximum breaker; up to 225 A is MARGINAL"))
        self.assertIn("that line draws 186.6 A, over 150 A: give the lines", r.answer["feeder breaker"])
        self.assertEqual(r.answer["ground"], "#4 Cu")
        for amps, state in ((100, "fail"), (125, "marginal"), (150, "marginal"), (225, "marginal"), (250, "fail")):
            got = check(run(dict(case, device_amps=amps)), f"{amps} A feeder breaker")
            self.assertEqual(got.state, state, amps)
        self.assertIn("Give the lines", check(run(dict(case, device_amps=200)), "200 A feeder breaker").detail)
        self.assertIn("however the single-phase motors are on the lines",
                      check(run(dict(case, device_amps=250)), "250 A feeder breaker").detail)
        # With the lines said and spread, 150 A passes.
        lined = dict(case, motors=[case["motors"][0]]
                     + [dict(x, lines=ln) for x, ln in zip(case["motors"][1:], ("A-B", "B-C", "C-A", "A", "B", "C"))])
        self.assertTrue(check(run(dict(lined, device_amps=150)), "150 A feeder breaker").passed)
        self.assertEqual(check(run(dict(lined, device_amps=150)), "150 A feeder breaker").state, "pass")

    def test_too_many_unlined_rows_use_the_most_even_spread(self):
        # Nine unlined single-phase motors are 19,683 arrangements: past the cap the most even spread is used and
        # the worksheet says so; the stacked figure still tops the MARGINAL band.
        r = run(dict(B, volts=208, feeder_device="breaker", motors=[m(10)] + [
            dict(hp=h, phase=1, branch_device="breaker") for h in (5, 3, 2, 1, 5, 3, 2, 1, 5)]))
        step = [x for x in r.steps if x.label == "Feeder breaker or fuse, most it may be"][0]
        self.assertIn("the most even spread was used", step.substitution)
        self.assertIn("is MARGINAL: give the lines", r.answer["feeder breaker"])

    def test_largest_motor_is_the_largest_on_that_line(self):
        # 208 V: 5 hp three-phase (16.7 A) and a 10 hp single-phase 208 V (55 A) on B-C. Line B: 1.25 x 55 + 16.7 =
        # 85.45 A; line A has only the 5 hp. The 125 percent goes on the single-phase motor, the largest on line B.
        r = run(dict(B, volts=208, feeder_device="breaker", motors=[
            m(5), dict(hp=10, phase=1, branch_device="breaker", lines="B-C")]))
        self.assertEqual(r.answer["wire load (430.24)"], "85.45 A")

    def test_psc_fan_on_a_three_phase_feeder(self):
        # 208 V: 5 hp (16.7 A) and a PSC fan, 2 A nameplate, phase 1. 1.25 x 16.7 + 2 = 22.875 A.
        r = run(dict(B, volts=208, feeder_device="breaker", motors=[
            m(5), dict(motor_type="PSC", nameplate_fla=2, branch_device="breaker", phase=1)]))
        self.assertEqual(r.answer["wire load (430.24)"], "22.88 A")

    def test_refusals(self):
        three = dict(B, volts=208, feeder_device="breaker")
        self.assertIn("not 460 V", refused(dict(B, feeder_device="breaker", motors=[m(10), m(10, phase=1)])))
        self.assertIn("277 V", refused(dict(B, volts=480, feeder_device="breaker", motors=[
            m(10), dict(hp=1, phase=1, motor_volts=115, branch_device="breaker")])))
        self.assertIn("delta", refused(dict(B, volts=240, feeder_device="breaker", motors=[
            m(10), dict(hp=1, phase=1, motor_volts=115, branch_device="breaker")])))
        self.assertIn("misread", refused(dict(three, motors=[
            m(10), dict(hp=1, phase=1, motor_volts=115, branch_device="breaker", lines="A-B")])))
        self.assertIn("misread", refused(dict(three, motors=[
            m(10), dict(hp=1, phase=1, motor_volts=208, branch_device="breaker", lines="A-N")])))
        self.assertIn("A-B, B-C or C-A", refused(dict(three, motors=[
            m(10), dict(hp=1, phase=1, branch_device="breaker", lines="A-A")])))
        self.assertIn("all three lines", refused(dict(three, motors=[m(10, lines="A-B")])))
        self.assertIn("only a motor row may be single-phase", refused(dict(three, motors=[m(10)],
                                                                          compressors=[dict(rla=10, phase=1)])))
        self.assertIn("three-phase on a single-phase feeder", refused(dict(
            B, phase=1, volts=230, feeder_device="breaker", motors=[m(10, phase=3)])))


class InstantaneousTrip(unittest.TestCase):
    """430.62(A) Exception No. 1: an instantaneous-trip branch counts at the Table 430.52 percent for the feeder's own
    kind of device, then the next standard size up as every branch value here."""

    def test_fuse_feeders_use_their_own_column(self):
        motors = [m(100, device="instantaneous-trip breaker"), m(50, device="MCP")]
        # Dual-element fuse feeder, 175 percent: 217, up to 225; 113.75, up to 125. 225 + 65 = 290, down to 250 A.
        r = run(dict(B, volts=480, feeder_device="dual-element fuse", motors=motors))
        self.assertEqual(r.answer["feeder fuse"], "250 A maximum fuse")
        # Non-time-delay fuse feeder, 300 percent: 372, up to 400; 195, up to 200. 400 + 65 = 465, down to 450 A.
        r = run(dict(B, volts=480, feeder_device="non-time-delay fuse", motors=motors))
        self.assertEqual(r.answer["feeder fuse"], "450 A maximum fuse")
        self.assertTrue(any("listed combination motor controller" in w for w in r.warnings))
        self.assertIn("dual-element (time delay) or non-time-delay", refused(dict(B, feeder_device="fuse",
                                                                                   motors=motors)))

    def test_wound_rotor_row(self):
        # 460 V: 50 hp wound rotor (65 A) on an instantaneous-trip breaker, 10 hp (14 A) on an inverse-time breaker;
        # breaker feeder. Wound rotor 150 percent: 97.5, up to 100; 2.5 x 14 = 35. 100 + 14 = 114, down to 110 A.
        r = run(dict(B, feeder_device="breaker", motors=[m(50, "wound rotor", "instantaneous-trip breaker"), m(10)]))
        self.assertEqual(r.answer["feeder breaker"], "110 A maximum breaker")
        self.assertIn("not worked here", refused(dict(B, feeder_device="breaker", motors=[
            m(50, device="motor short-circuit protector")])))


class MotorVoltage(unittest.TestCase):
    """A motor rated a little under the system reads its own column of the motor table (430.6(A)(1))."""

    def test_belonging_voltages_read_the_motor_column(self):
        # 460 V motors on a 480 V feeder read the 460 V column, the same as the feeder alone: Holt 2016 again.
        r = run(dict(B, volts=480, feeder_device="breaker", terminals_marked_75c="yes",
                     motors=[m(20, motor_volts=460), m(10, motor_volts=460)]))
        self.assertEqual(answer_numbers(r), ("47.75 A", "#8 Cu", "80 A maximum breaker", "#8 Cu"))
        # 575 on 600 and 230 on 240 read their own columns: 75 hp 77 A; 10 hp 28 A.
        r = run(dict(B, volts=600, feeder_device="breaker", motors=[m(75, motor_volts=575)]))
        self.assertEqual(r.answer["wire load (430.24)"], "96.25 A")
        r = run(dict(B, volts=240, feeder_device="breaker", motors=[m(10, motor_volts=230)]))
        self.assertEqual(r.answer["wire load (430.24)"], "35 A")

    def test_voltage_that_does_not_belong_is_refused(self):
        self.assertIn("does not belong on a 208 V feeder", refused(dict(B, volts=208, feeder_device="breaker",
                                                                        motors=[m(10, motor_volts=460)])))
        self.assertIn("208-230 V is rated for 208", refused(dict(B, volts=208, feeder_device="breaker",
                                                                 motors=[m(10, motor_volts=230)])))
        self.assertIn("does not belong on a 240 V feeder", refused(dict(B, volts=240, feeder_device="breaker",
                                                                        motors=[m(10, motor_volts=200)])))


class LocalCodes(unittest.TestCase):
    def test_glen_ellyn_rooftop_emt_fails(self):
        r = run(dict(D8_FUSE, jurisdiction="glen ellyn", wiring_method="EMT", location="rooftop"))
        self.assertEqual(check(r, "Wiring method in Glen Ellyn").state, "fail")

    def test_aluminum_where_banned_fails(self):
        r = run(dict(D8_FUSE, material="al", jurisdiction="darien"))
        self.assertEqual(check(r, "Aluminum in Darien").state, "fail")


class MarkingNotAStandardSize(unittest.TestCase):
    """No device is rated 47 A (240.6(A): 40, 45, 50), so a unit marked MOCP 47 has a 45 A branch device at most,
    and 45 A is the branch value 430.62(A) adds. A marking that is a standard size counts as marked."""

    def run_with(self, mocp):
        return run(dict(B, feeder_device="breaker", mca_equipment=[dict(mca=38, mocp=mocp), dict(mca=20, mocp=30)]))

    def unit_step(self, r):
        return [s for s in r.steps if s.label == "mca_equipment[0] unit, MCA 38"][0]

    def test_a_47_amp_marking_counts_as_45(self):
        r = self.run_with(47)
        self.assertEqual(r.answer["largest branch"], "45 A, mca_equipment[0] unit, MCA 38")
        step = self.unit_step(r)
        self.assertEqual(step.substitution, "marked MOCP 47 A, so 45 A, the largest standard size at or under it")
        self.assertEqual(step.result, "30.4 to 38 A, branch 45 A")

    def test_an_exact_standard_marking_counts_as_marked(self):
        r = self.run_with(45)
        self.assertEqual(r.answer["largest branch"], "45 A, mca_equipment[0] unit, MCA 38")
        self.assertEqual(self.unit_step(r).substitution, "marked MOCP 45 A")
        self.assertEqual(r.answer["feeder breaker"], self.run_with(47).answer["feeder breaker"])


if __name__ == "__main__":
    unittest.main()
