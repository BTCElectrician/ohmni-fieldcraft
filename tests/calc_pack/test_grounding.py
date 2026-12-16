"""Hand-checked cases for grounding. Run: python3 -m unittest discover -s tests"""
import unittest

import ohmni_calc
from ohmni_calc import tables
from ohmni_calc.calc_grounding import BONDING_EXAMPLE


class Grounding(unittest.TestCase):
    def test_400_a_in_two_pipes_gets_a_full_size_ground_in_each(self):
        r = ohmni_calc.run("grounding", {"ocpd_amps": 400, "material": "cu", "raceways": 2, "phases_upsized": "no"})
        # Grounding table at 400 A, copper: #3. Parallel in two pipes: one #3 in EACH pipe, not split.
        self.assertEqual(r.answer["equipment ground"], "#3 Cu in each of 2 pipes")
        self.assertEqual(r.answer["grounds to pull"], "2")

    def test_upsized_for_voltage_drop(self):
        # 100 A breaker, load needed #3 Cu, pulling 1/0 Cu for voltage drop.
        # Book areas: #3 = 52,620 cmil, 1/0 = 105,600 cmil. Ratio 105,600 / 52,620 = 2.007.
        # Table ground for 100 A: #8 = 16,510 cmil. 16,510 x 2.007 = 33,133 cmil.
        # Next standard size up: #6 is 26,240 (short), #4 is 41,740. Answer #4.
        r = ohmni_calc.run("grounding", {"ocpd_amps": 100, "material": "cu", "phases_upsized": "yes",
                                         "original_phase_size": "3", "original_sets": 1,
                                         "installed_phase_size": "1/0", "installed_sets": 1})
        self.assertEqual(r.answer["equipment ground"], "#4 Cu")
        # Round nine: a size shown only for comparison says so on its own line.
        self.assertTrue(r.answer["from the table"].startswith("#8 Cu for 100 A (the table minimum"))
        self.assertIn("shown for comparison only", r.answer["from the table"])
        self.assertTrue(r.answer["upsized by"].startswith("2.00"))

    def test_upsize_at_a_size_boundary_uses_the_printed_areas(self):
        # 100 A breaker, #3 Cu needed, #1 Cu pulled. Table 8 printed areas: #3 = 52,620, #1 = 83,690 cmil.
        # 16,510 x 83,690 / 52,620 = 26,258 cmil, over #6's printed 26,240, so the ground is #4.
        # With the AWG formula areas (#6 = 26,251) this came out #6, one size small.
        r = ohmni_calc.run("grounding", {"ocpd_amps": 100, "material": "cu", "phases_upsized": "yes",
                                         "original_phase_size": "3", "original_sets": 1,
                                         "installed_phase_size": "1", "installed_sets": 1})
        self.assertEqual(r.answer["equipment ground"], "#4 Cu")
        self.assertEqual(tables.code_cmil("6"), 26240.0)

    def test_upsized_parallel_and_a_short_ground_fails(self):
        # 400 A in two pipes, phases 3/0 upsized to 250 kcmil: ratio 250,000 / 167,800 = 1.490.
        # #3 = 52,620 x 1.490 = 78,397 cmil -> #2 is 66,360 (short), #1 is 83,690. #1 in each pipe.
        r = ohmni_calc.run("grounding", {"ocpd_amps": 400, "material": "cu", "raceways": 2,
                                         "phases_upsized": "yes", "original_phase_size": "3/0", "original_sets": 2,
                                         "installed_phase_size": "250", "installed_sets": 2, "ground_size": "3"})
        self.assertEqual(r.answer["equipment ground"], "#1 Cu in each of 2 pipes")
        self.assertFalse(r.checks[0].passed)

    def test_missing_material_or_half_the_upsize_asks(self):
        with self.assertRaises(ValueError):
            ohmni_calc.run("grounding", {"ocpd_amps": 400})
        # Said upsized with only the size pulled: asks for the minimum and the sets.
        with self.assertRaises(ValueError):
            ohmni_calc.run("grounding", {"ocpd_amps": 100, "material": "cu", "phases_upsized": "yes",
                                         "installed_phase_size": "1/0", "installed_sets": 1})

    def test_picture_has_the_headline(self):
        r = ohmni_calc.run("grounding", {"ocpd_amps": 100, "material": "cu", "phases_upsized": "yes",
                                         "original_phase_size": "3", "original_sets": 1,
                                         "installed_phase_size": "1/0", "installed_sets": 1})
        self.assertTrue(r.figure_svg.startswith("<svg"))
        self.assertIn("#4 Cu", r.figure_svg)

    def test_ground_capped_at_phase_size_and_aluminum(self):
        # Motor circuit: 200 A breaker on #8 Cu needed, #6 pulled. Table ground #6 = 26,240 cmil.
        # Ratio 26,240 / 16,510 = 1.589. 26,240 x 1.589 = 41,700 -> #4, bigger than the #6 phases.
        # The ground need not be bigger than the phases, so #6.
        r = ohmni_calc.run("grounding", {"ocpd_amps": 200, "material": "cu", "phases_upsized": "yes",
                                         "original_phase_size": "8", "original_sets": 1,
                                         "installed_phase_size": "6", "installed_sets": 1})
        self.assertEqual(r.answer["equipment ground"], "#6 Cu")
        # Aluminum at 2000 A: 400 kcmil.
        r = ohmni_calc.run("grounding", {"ocpd_amps": 2000, "material": "al", "phases_upsized": "no"})
        self.assertEqual(r.answer["equipment ground"], "400 kcmil Al")
        # Off a Chicago run no warning names Chicago; the electrode conductor warning still stands.
        self.assertFalse(any("Chicago" in w for w in r.warnings))
        self.assertTrue(any("grounding electrode conductor" in w for w in r.warnings))
        self.assertIn("Checked against the printed 2023 NEC on 2026-12-10: egc_al", r.worksheet())


    def test_supply_side_bonding_jumper_hand_cases(self):
        # Transformer to first disconnect: sized from the secondary wire, not the breaker.
        # 350 kcmil Cu phase: over 3/0, through 350, is row 4: #2 Cu. (The ground for its 300 A breaker is #4.)
        r = ohmni_calc.run("grounding", BONDING_EXAMPLE)
        self.assertEqual(r.answer["supply-side bonding jumper"], "#2 Cu")
        self.assertIn("supply_side_bonding_jumper", r.tables_used)
        # Signed 2026-11-20 against the printed 2017 table (verified.json).
        self.assertEqual(tables.status("supply_side_bonding_jumper"), "verified")
        self.assertTrue(r.figure_svg.startswith("<svg"))
        self.assertIn("#2 Cu", r.figure_svg)
        # 600 kcmil Cu: over 350 through 600, row 5: 1/0 Cu.
        self.assertEqual(ohmni_calc.run("grounding", dict(BONDING_EXAMPLE, secondary_conductor_size="600"))
                         .answer["supply-side bonding jumper"], "1/0 Cu")
        # 2/0 Cu: 2/0 or 3/0, row 3: #4 Cu.
        self.assertEqual(ohmni_calc.run("grounding", dict(BONDING_EXAMPLE, secondary_conductor_size="2/0"))
                         .answer["supply-side bonding jumper"], "#4 Cu")
        # Aluminum jumper on 350 Cu: row 4, aluminum column: 1/0 Al.
        self.assertEqual(ohmni_calc.run("grounding", dict(BONDING_EXAMPLE, material="aluminum"))
                         .answer["supply-side bonding jumper"], "1/0 Al")
        # Aluminum phase 1/0 or smaller: row 1, #8 Cu. Aluminum phase 500: row 4, #2 Cu.
        for size, want in (("1/0", "#8 Cu"), ("500", "#2 Cu")):
            self.assertEqual(ohmni_calc.run("grounding", dict(BONDING_EXAMPLE, secondary_conductor_size=size,
                                                              secondary_material="al"))
                             .answer["supply-side bonding jumper"], want)

    def test_supply_side_bonding_jumper_is_never_larger_than_the_phase(self):
        # Table 250.102(C)(1) Note 1: the bond is not required to be larger than the largest ungrounded conductor.
        # #10 Cu phase: row 1 says #8 Cu, larger than the phase, so #10 Cu. #8 Cu phase: #8, the same. #6: #8.
        for size, want in (("10", "#10 Cu"), ("8", "#8 Cu"), ("6", "#8 Cu")):
            r = ohmni_calc.run("grounding", dict(BONDING_EXAMPLE, secondary_conductor_size=size))
            self.assertEqual(r.answer["supply-side bonding jumper"], want, size)
        r = ohmni_calc.run("grounding", dict(BONDING_EXAMPLE, secondary_conductor_size="10"))
        self.assertTrue(any(st.label == "Bond no larger than the phase" for st in r.steps))

    def test_supply_side_bonding_jumper_parallel_sets(self):
        par = dict(BONDING_EXAMPLE, secondary_conductor_size="250", secondary_sets=2)
        # Sets with no raceway count asks.
        with self.assertRaises(ValueError):
            ohmni_calc.run("grounding", par)
        # 2 x 250 kcmil Cu in one raceway: total 500,000 cmil, over 350 through 600, row 5: 1/0 Cu.
        r = ohmni_calc.run("grounding", dict(par, raceways=1))
        self.assertEqual(r.answer["supply-side bonding jumper"], "1/0 Cu")
        self.assertTrue(any("total area" in s.formula for s in r.steps))
        # In 2 raceways: each from 250,000 cmil, row 4: #2 Cu in each.
        r = ohmni_calc.run("grounding", dict(par, raceways=2))
        self.assertEqual(r.answer["supply-side bonding jumper"], "#2 Cu in each of 2 raceways")
        self.assertTrue(any("in each of the 2 raceways" in s.formula for s in r.steps))
        # 5 x 600 kcmil Cu in one raceway: 3,000,000 cmil, past 1100. 12.5% = 375,000 cmil, round up 400 kcmil Cu.
        r = ohmni_calc.run("grounding", dict(BONDING_EXAMPLE, secondary_conductor_size="600", secondary_sets=5,
                                             raceways=1))
        self.assertEqual(r.answer["supply-side bonding jumper"], "400 kcmil Cu")
        # Past the last row with a copper phase and an aluminum bond: refused, the pack does not convert metals.
        with self.assertRaises(ValueError):
            ohmni_calc.run("grounding", dict(BONDING_EXAMPLE, secondary_conductor_size="600", secondary_sets=5,
                                             raceways=1, material="al"))
        # 4 x 500 kcmil Al in one raceway totals 2,000 kcmil, above the 1,750 kcmil Al threshold.
        # Note 2 applies in both directions when the materials differ.
        with self.assertRaisesRegex(ValueError, "equivalent ampacity"):
            ohmni_calc.run("grounding", dict(BONDING_EXAMPLE, secondary_conductor_size="500", secondary_sets=4,
                                             secondary_material="al", raceways=1))
        # Uneven split, and a breaker size in bonding mode, are refused.
        with self.assertRaises(ValueError):
            ohmni_calc.run("grounding", dict(par, secondary_sets=3, raceways=2))
        with self.assertRaises(ValueError):
            ohmni_calc.run("grounding", dict(BONDING_EXAMPLE, ocpd_amps=300))
        with self.assertRaises(ValueError):
            ohmni_calc.run("grounding", {k: v for k, v in BONDING_EXAMPLE.items() if k != "secondary_material"})

    def test_copper_spelled_out_and_added_sets(self):
        # "copper" used to be refused. 100 A copper: #8 Cu.
        self.assertEqual(ohmni_calc.run("grounding", {"ocpd_amps": 100, "material": "copper",
                                                      "phases_upsized": "no"})
                         .answer["equipment ground"], "#8 Cu")
        with self.assertRaises(ValueError):
            ohmni_calc.run("grounding", {"ocpd_amps": 100, "material": "copper-clad aluminum"})
        # Load needed 2 sets of 500, pulling 3 sets of 500 for voltage drop: ratio 3 x 500,000 / 2 x 500,000 = 1.5.
        # 800 A copper: table 1/0 = 105,535 cmil (gauge formula). x 1.5 = 158,303 cmil.
        # 2/0 = 133,079 short, 3/0 = 167,806. So 3/0 Cu in each of 3 pipes.
        r = ohmni_calc.run("grounding", {"ocpd_amps": 800, "material": "cu", "raceways": 3,
                                         "original_phase_size": "500", "installed_phase_size": "500",
                                         "original_sets": 2, "installed_sets": 3})
        self.assertEqual(r.answer["equipment ground"], "3/0 Cu in each of 3 pipes")
        self.assertTrue(r.answer["upsized by"].startswith("1.500"))
        # Same sizes and no sets given: it used to take the sets as equal, which hides added sets. Now it asks.
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("grounding", {"ocpd_amps": 800, "material": "cu", "raceways": 3,
                                         "original_phase_size": "500", "installed_phase_size": "500"})
        self.assertIn("installed_sets", str(cm.exception))
        # With the sets, 3 to 3: ratio 1, read from the sizes as a step, and the table ground stands.
        r = ohmni_calc.run("grounding", {"ocpd_amps": 800, "material": "cu", "raceways": 3,
                                         "original_phase_size": "500", "installed_phase_size": "500",
                                         "original_sets": 3, "installed_sets": 3})
        self.assertEqual(r.answer["equipment ground"], "1/0 Cu in each of 3 pipes")
        self.assertTrue(any(s.label == "Phases upsized" for s in r.steps))
        # Sets with no sizes, or more sets pulled with no raceway count, ask.
        with self.assertRaises(ValueError):
            ohmni_calc.run("grounding", {"ocpd_amps": 800, "material": "cu", "installed_sets": 3})
        with self.assertRaises(ValueError):
            ohmni_calc.run("grounding", {"ocpd_amps": 800, "material": "cu", "original_phase_size": "500",
                                         "installed_phase_size": "500", "original_sets": 2, "installed_sets": 3})

    def test_sets_have_to_split_evenly_into_the_raceways(self):
        # Review F25. 400 A copper, 2 pipes, load needed 2 sets of 3/0, they say 1 set of 500 pulled.
        # One set can't run in two pipes, so the ground count (2) and the ratio both rest on something that can't be.
        # It used to answer #1 Cu in each of 2 pipes off a 500,000 / 335,612 = 1.490 ratio. Now it asks.
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("grounding", {"ocpd_amps": 400, "material": "cu", "raceways": 2,
                                         "original_phase_size": "3/0", "installed_phase_size": "500",
                                         "original_sets": 2, "installed_sets": 1})
        self.assertIn("installed_sets", str(cm.exception))
        self.assertIn("split", str(cm.exception))
        # 3 sets in 2 pipes does not split evenly: asked.
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("grounding", {"ocpd_amps": 800, "material": "cu", "raceways": 2,
                                         "original_phase_size": "500", "installed_phase_size": "500",
                                         "original_sets": 2, "installed_sets": 3})
        self.assertIn("evenly", str(cm.exception))
        # 4 sets in 2 pipes, 2 in each, from 2 sets of 3/0 to 4 sets of 3/0: ratio 4 / 2 = 2.000.
        # 400 A table #3 = 52,620 cmil (gauge formula 52,634) x 2 = 105,268 cmil. #1 = 83,694 short, 1/0 = 105,535.
        # So 1/0 Cu in each of 2 pipes.
        r = ohmni_calc.run("grounding", {"ocpd_amps": 400, "material": "cu", "raceways": 2,
                                         "original_phase_size": "3/0", "installed_phase_size": "3/0",
                                         "original_sets": 2, "installed_sets": 4})
        self.assertEqual(r.answer["equipment ground"], "1/0 Cu in each of 2 pipes")
        self.assertTrue(r.answer["upsized by"].startswith("2.000"))
        # The bonding mode already held this line: 2 sets in 3 raceways is refused there too.
        with self.assertRaises(ValueError):
            ohmni_calc.run("grounding", dict(BONDING_EXAMPLE, secondary_sets=2, raceways=3))

    def test_bond_of_a_different_metal_uses_entered_table_columns(self):
        # 350 kcmil Cu secondary, aluminum bond: row 4 (Cu phase up to 350), Al jumper 1/0. Read as the row prints.
        r = ohmni_calc.run("grounding", dict(BONDING_EXAMPLE, material="al"))
        self.assertEqual(r.answer["supply-side bonding jumper"], "1/0 Al")
        self.assertTrue(any("columns for that pair" in w for w in r.warnings))
        # Same metal: no such warning. Copper bond on copper 350: #2 Cu.
        r = ohmni_calc.run("grounding", BONDING_EXAMPLE)
        self.assertEqual(r.answer["supply-side bonding jumper"], "#2 Cu")
        self.assertFalse(any("mixed metals" in w for w in r.warnings))

    def test_size_spellings_and_ranges(self):
        # "500 MCM" to "600 MCM" used to raise a raw int() message. 400 A copper: #3 = 52,620 cmil.
        # Ratio 600,000 / 500,000 = 1.2. 52,620 x 1.2 = 63,144 cmil. #2 = 66,360. So #2 Cu.
        r = ohmni_calc.run("grounding", {"ocpd_amps": "400 A", "material": "cu", "phases_upsized": "Yes",
                                         "original_phase_size": "500 MCM", "original_sets": 1,
                                         "installed_phase_size": "600 MCM", "installed_sets": 1})
        self.assertEqual(r.answer["equipment ground"], "#2 Cu")
        for bad in ({"ocpd_amps": 8000, "material": "cu"}, {"ocpd_amps": 100, "material": "cu", "raceways": 50},
                    {"ocpd_amps": 100, "material": "cu", "ground_size": "13"},
                    {"ocpd_amps": 100, "material": "cu", "bonding_for": "the panel"}):
            with self.assertRaises(ValueError):
                ohmni_calc.run("grounding", bad)
        # Raceways left off is said as one pipe.
        r = ohmni_calc.run("grounding", {"ocpd_amps": 100, "material": "cu"})
        self.assertTrue(any(s.label == "Raceways" for s in r.steps))
        self.assertTrue(any("supply-side bonding jumper" in w for w in r.warnings))


    def test_astra_1_upsizing_not_answered_is_marginal(self):
        # Astra 1. 100 A, #8 Cu ground, nothing said about upsizing. It used to PASS "Big enough."
        # Table at 100 A Cu: #8 = 16,510 cmil. If the phases went #3 to 1/0: 105,535 / 52,635 = 2.005,
        # 16,510 x 2.005 = 33,103 cmil, next size #4 (41,740). So #8 passes one way and fails the other: MARGINAL.
        base = {"ocpd_amps": 100, "material": "cu", "ground_size": "8"}
        r = ohmni_calc.run("grounding", base)
        self.assertEqual(r.checks[0].state, "marginal")
        self.assertTrue(r.checks[0].detail.startswith("MARGINAL: Were the phase wires made bigger"))
        self.assertIn("only if the phases were not upsized", r.answer["equipment ground"])
        self.assertIn("MARGINAL", r.figure_svg)
        self.assertNotIn("PASS", r.figure_svg)
        # Answered yes with Astra's sizes: #4 needed, #8 FAILS, and the picture shows the failure.
        r = ohmni_calc.run("grounding", dict(base, phases_upsized="yes", original_phase_size="3", original_sets=1,
                                             installed_phase_size="1/0", installed_sets=1))
        self.assertEqual(r.answer["equipment ground"], "#4 Cu")
        self.assertEqual(r.checks[0].state, "fail")
        self.assertIn("FAIL", r.figure_svg)
        self.assertIn("2020", r.answer["upsize rule"])
        # Answered no: the table #8 stands, a clean PASS.
        r = ohmni_calc.run("grounding", dict(base, phases_upsized="no"))
        self.assertEqual(r.checks[0].state, "pass")
        # No ground given and not answered: a MARGINAL check, never a bare answer.
        r = ohmni_calc.run("grounding", {"ocpd_amps": 100, "material": "cu"})
        self.assertEqual([c.state for c in r.checks], ["marginal"])
        self.assertIn("settle first", r.answer)
        # Phase size known and the ground already that size: it passes every way (the cap), so PASS.
        r = ohmni_calc.run("grounding", {"ocpd_amps": 100, "material": "cu", "installed_phase_size": "8",
                                         "ground_size": "8"})
        self.assertEqual(r.checks[0].state, "pass")
        # Said yes and no minimum: asks. Said no with a bigger size pulled: asks which. Said yes, same area: asks.
        for bad in (dict(base, phases_upsized="yes"),
                    dict(base, phases_upsized="no", original_phase_size="3", original_sets=1,
                         installed_phase_size="1/0", installed_sets=1),
                    dict(base, phases_upsized="yes", original_phase_size="3", original_sets=1,
                         installed_phase_size="3", installed_sets=1),
                    dict(base, phases_upsized="maybe")):
            with self.assertRaises(ValueError):
                ohmni_calc.run("grounding", bad)

    def test_astra_2_phase_cap_applies_without_upsizing(self):
        # Astra 2. 70 A breaker on #10 Cu phases (a motor circuit), not upsized, #10 Cu ground.
        # Table at 70 A: next row 100 A, #8. The ground need not be bigger than the #10 phases, so #10. It used to FAIL.
        r = ohmni_calc.run("grounding", {"ocpd_amps": 70, "material": "cu", "phases_upsized": "no",
                                         "installed_phase_size": "10", "ground_size": "10"})
        self.assertEqual(r.answer["equipment ground"], "#10 Cu")
        self.assertEqual(r.checks[0].state, "pass")
        self.assertTrue(any(s.label == "Cap at the phase size" for s in r.steps))
        # Astra's own shape, sizes equal with the sets given: read as not upsized, same #10.
        r = ohmni_calc.run("grounding", {"ocpd_amps": 70, "material": "cu", "original_phase_size": "10",
                                         "original_sets": 1, "installed_phase_size": "10", "installed_sets": 1,
                                         "ground_size": "10"})
        self.assertEqual(r.checks[0].state, "pass")
        # Phase size not given: a #10 under the #8 table size could still be enough, so MARGINAL asking the size.
        r = ohmni_calc.run("grounding", {"ocpd_amps": 70, "material": "cu", "phases_upsized": "no",
                                         "ground_size": "10"})
        self.assertEqual(r.checks[0].state, "marginal")
        self.assertTrue(r.checks[0].detail.startswith("MARGINAL: What size are the phase wires?"))
        # #12 ground on #10 phases fails every way: FAIL.
        r = ohmni_calc.run("grounding", {"ocpd_amps": 70, "material": "cu", "phases_upsized": "no",
                                         "installed_phase_size": "10", "ground_size": "12"})
        self.assertEqual(r.checks[0].state, "fail")

    def test_astra_3_heat_and_bundling_size_is_the_minimum(self):
        # Astra 3. 60 A, #4 Cu is the minimum after 50 C and six current-carrying wires. That is not an upsize.
        # Said that way (not upsized, pulling #4): table at 60 A is #10, #10 ground passes. It used to FAIL asking #8
        # because #6 was typed as the minimum: 41,740 / 26,240 = 1.59, 10,380 x 1.59 = 16,500 -> #8.
        r = ohmni_calc.run("grounding", {"ocpd_amps": 60, "material": "cu", "phases_upsized": "no",
                                         "installed_phase_size": "4", "ground_size": "10"})
        self.assertEqual(r.answer["equipment ground"], "#10 Cu")
        self.assertEqual(r.checks[0].state, "pass")
        # The worksheet and answer say the minimum is after heat and bundling whenever a minimum is used.
        r = ohmni_calc.run("grounding", {"ocpd_amps": 60, "material": "cu", "phases_upsized": "yes",
                                         "original_phase_size": "4", "original_sets": 1,
                                         "installed_phase_size": "3", "installed_sets": 1})
        self.assertIn("after the heat and bundling", r.answer["upsize rule"])
        self.assertTrue(any("after heat and bundling" in s.formula for s in r.steps))

    def test_astra_4_table_size_1200_kcmil_reads(self):
        # Astra 4. 6000 A aluminum: the table gives 1200 kcmil Al. Typed back as the ground it used to be refused.
        r = ohmni_calc.run("grounding", {"ocpd_amps": 6000, "material": "al", "phases_upsized": "no",
                                         "ground_size": "1200", "nec_edition": 2017})
        self.assertEqual(r.answer["equipment ground"], "1200 kcmil Al")
        self.assertEqual(r.checks[0].state, "pass")
        # NEC 2023 prints 1250 kcmil for 5000 and 6000 A aluminum (Table 250.122, printed 70-158; hand2023 case 4):
        # 1200 kcmil is short, and 1250 passes.
        r = ohmni_calc.run("grounding", {"ocpd_amps": 6000, "material": "al", "phases_upsized": "no"})
        self.assertEqual(r.answer["equipment ground"], "1250 kcmil Al")
        r = ohmni_calc.run("grounding", {"ocpd_amps": 5000, "material": "al", "phases_upsized": "no",
                                         "ground_size": "1250"})
        self.assertEqual(r.checks[0].state, "pass")
        r = ohmni_calc.run("grounding", {"ocpd_amps": 6000, "material": "al", "phases_upsized": "no",
                                         "installed_phase_size": "2000", "ground_size": "1200"})
        self.assertEqual(r.checks[0].state, "fail")
        # 1000 kcmil Al is short of 1200 (1,000,000 < 1,200,000). With 1000 kcmil or bigger phases it fails every
        # way: FAIL. With the phase size unknown it could still be capped, so MARGINAL asking the size.
        r = ohmni_calc.run("grounding", {"ocpd_amps": 6000, "material": "al", "phases_upsized": "no",
                                         "installed_phase_size": "2000", "ground_size": "1000"})
        self.assertEqual(r.checks[0].state, "fail")
        r = ohmni_calc.run("grounding", {"ocpd_amps": 6000, "material": "al", "phases_upsized": "no",
                                         "ground_size": "1000"})
        self.assertEqual(r.checks[0].state, "marginal")


    def test_confirming_read_cap_settles_without_the_upsize_question(self):
        # Astra's confirming read. 70 A Cu, #10 phases, #10 ground, upsizing not answered. Table #8 (16,510 cmil) is
        # bigger than the #10 phases (10,380), so the ground is capped at #10. An upsize only raises the need, and the
        # cap holds it at #10, so the answer is #10 either way: no condition, no question, a clean PASS.
        r = ohmni_calc.run("grounding", {"ocpd_amps": 70, "material": "cu", "installed_phase_size": "10",
                                         "ground_size": "10"})
        self.assertEqual(r.answer["equipment ground"], "#10 Cu")
        self.assertNotIn("settle first", r.answer)
        self.assertEqual(r.checks[0].state, "pass")
        self.assertEqual(r.checks[0].detail, "Big enough.")
        # No ground given, same job: still plain, and no MARGINAL check.
        r = ohmni_calc.run("grounding", {"ocpd_amps": 70, "material": "cu", "installed_phase_size": "10"})
        self.assertEqual(r.answer["equipment ground"], "#10 Cu")
        self.assertEqual(r.checks, [])
        # Below the cap it still matters: 100 A on 1/0 phases, table #8 under 1/0, so the question stays.
        r = ohmni_calc.run("grounding", {"ocpd_amps": 100, "material": "cu", "installed_phase_size": "1/0"})
        self.assertIn("settle first", r.answer)



class Chicago(unittest.TestCase):
    """The City of Chicago: 250.122 and 250.102 are adopted without change (14E-2-250)."""

    def test_the_ground_is_the_same_and_the_electrode_warning_names_chicago(self):
        import copy
        ex = copy.deepcopy(ohmni_calc.REGISTRY["grounding"]["example"])
        off = ohmni_calc.run("grounding", copy.deepcopy(ex))
        on = ohmni_calc.run("grounding", dict(copy.deepcopy(ex), jurisdiction="chicago"))
        strip = lambda a: {k: v for k, v in a.items() if k not in ("code used", "Chicago", "Chicago, not checked")}
        self.assertEqual(strip(on.answer), strip(off.answer))
        self.assertIn("Chicago", on.answer["code used"])
        self.assertTrue(any("250.64(B) as amended" in w for w in on.warnings))
        self.assertFalse(any("Chicago" in w for w in off.warnings))

if __name__ == "__main__":
    unittest.main()
