"""ESS interconnection against contracts/ess-interconnection.md. Run: uv run pytest tests/calc_pack

Every hand case in the contract is a test here, numbered the same, with the arithmetic in the comments.
Unless said: an 800 A bus, an 800 A main, source breakers at the far end, two 48 A solar inverters on 60 A breakers
and one 60 A battery inverter on an 80 A breaker.
"""
import copy
import unittest

import ohmni_calc

SOLAR = {"kind": "solar", "output_amps": 48, "count": 2, "breaker_amps": 60}
BATTERY = {"kind": "battery", "output_amps": 60, "count": 1, "breaker_amps": 80}
BASE = {"busbar_amps": 800, "main_amps": 800, "sources_at_opposite_end": "yes", "center_fed": "no",
        "sources": [SOLAR, BATTERY]}


def run(**changes):
    job = copy.deepcopy(BASE)
    job.update(changes)
    for key in [k for k, v in job.items() if v is None]:
        del job[key]
    return ohmni_calc.run("ess-interconnection", job)


def state(r, name):
    found = [c.state for c in r.checks if c.name == name]
    assert len(found) == 1, (name, [c.name for c in r.checks])
    return found[0]


def controlled(row, yes):
    return dict(row, pcs_controlled="yes" if yes else "no")


class HandCases(unittest.TestCase):
    def test_01_the_example_does_not_fit_and_names_the_ways_out(self):
        # 48 x 2 + 60 = 156 A; 1.25 x 156 = 195 A. 800 + 195 = 995 against 1.2 x 800 = 960: over by 35.
        r = ohmni_calc.run("ess-interconnection", ohmni_calc.REGISTRY["ess-interconnection"]["example"])
        self.assertEqual(state(r, "Sources on the bus"), "fail")
        self.assertEqual(r.answer["counted against the bus"], "195 A: 125 percent of 156 A of inverter output")
        self.assertIn("995 A against 960 A, over by 35 A", r.answer["options"])
        self.assertIn("over by 195 A", r.answer["options"])   # 100 percent: 995 against 800
        ways = r.answer["ways out"]
        self.assertIn("Lower the main to 700 A", ways)          # largest standard at or under 960 - 195 = 765
        self.assertIn("128 A or less", ways)                    # (960 - 800) / 1.25 = 128
        self.assertIn("A bus of 1000 A or more (at least 829.2 A", ways)   # 995 / 1.2 = 829.17
        self.assertIn("supply side", ways)
        # Breakers: 1.25 x 48 = 60 on 60 A, 1.25 x 60 = 75 on 80 A.
        self.assertEqual(state(r, "PV inverters breaker carries its inverter"), "pass")
        self.assertEqual(state(r, "Battery inverter breaker carries its inverter"), "pass")

    def test_02_solar_alone_fits_by_120_percent(self):
        # 1.25 x 96 = 120; 800 + 120 = 920 against 960.
        r = run(sources=[SOLAR])
        self.assertEqual(state(r, "Sources on the bus"), "pass")
        self.assertEqual(r.answer["verdict"], "Fits on this bus by the 120 percent option.")
        self.assertNotIn("ways out", r.answer)

    def test_03_pcs_at_128_fits_at_the_line_and_is_marginal_on_2017(self):
        # held = min(128, 156) = 128; heavy 1.25 x 128 = 160; 800 + 160 = 960 against 960.
        rows = [controlled(SOLAR, True), controlled(BATTERY, True)]
        r = run(sources=rows, pcs_amps=128)
        self.assertEqual(state(r, "Sources on the bus"), "pass")
        self.assertIn("with the power control system setting at 125 percent: 960 A against 960 A",
                      r.answer["options"])
        # NEC 2017: no PCS rule; full 995 does not fit, the PCS credited at 960 would: MARGINAL.
        old = run(sources=rows, pcs_amps=128, nec_edition=2017)
        self.assertEqual(old.answer["verdict"],
                         "Fits only if the inspector accepts the power control system. Get it in writing.")
        self.assertIn("MARGINAL", next(c.detail for c in old.checks if c.name == "Sources on the bus"))

    def test_04_pcs_counts_at_125_percent(self):
        # 1.25 x 140 = 175: 975 over 960 by 15. The setting counts like an inverter's output current.
        rows = [controlled(SOLAR, True), controlled(BATTERY, True)]
        r = run(sources=rows, pcs_amps=140)
        self.assertEqual(state(r, "Sources on the bus"), "fail")
        self.assertIn("975 A against 960 A, over by 15 A", next(c.detail for c in r.checks
                                                                 if c.name == "Sources on the bus"))
        self.assertIn("128 A or less", r.answer["ways out"])
        # the smaller main is worked on the setting at 125 percent: 960 - 175 = 785, so 700 A
        self.assertIn("Lower the main to 700 A, breakers at the far end, with the power control system at its "
                      "setting", r.answer["ways out"])
        with self.assertRaisesRegex(ValueError, "more than the 156 A of output"):
            run(sources=rows, pcs_amps=200)

    def test_05_pcs_on_the_battery_only(self):
        # held = min(20, 60) = 20; 1.25 x 96 + 1.25 x 20 = 145; 945 against 960.
        r = run(sources=[controlled(SOLAR, False), controlled(BATTERY, True)], pcs_amps=20)
        self.assertEqual(state(r, "Sources on the bus"), "pass")
        self.assertIn("145 A with the PCS setting", r.answer["counted against the bus"])

    def test_06_position_not_said_is_marginal(self):
        r = run(sources=[SOLAR], sources_at_opposite_end=None)
        self.assertEqual(state(r, "Sources on the bus"), "marginal")
        self.assertTrue(r.answer["ways out"].startswith("Move the solar and battery breakers to the far end"))
        # (960 - 800) / 1.25 = 128 A is over the 96 A of output: a PCS setting that high limits nothing.
        self.assertNotIn("power control system holding", r.answer["ways out"])

    def test_07_not_at_the_far_end_fails(self):
        # 920 against 800, over by 120.
        r = run(sources=[SOLAR], sources_at_opposite_end="no")
        self.assertEqual(state(r, "Sources on the bus"), "fail")
        self.assertIn("920 A against 800 A, over by 120 A", next(c.detail for c in r.checks
                                                                   if c.name == "Sources on the bus"))
        self.assertTrue(r.answer["ways out"].startswith("Move the solar and battery breakers to the far end"))
        self.assertNotIn("power control system holding", r.answer["ways out"])

    def test_08_the_sum_option(self):
        # 1.25 x 80 = 100; 500 against 480 over; sum 350 against 400 fits.
        rows = [{"kind": "battery", "output_amps": 40, "count": 1, "breaker_amps": 50},
                {"kind": "solar", "output_amps": 40, "count": 1, "breaker_amps": 50}]
        r = run(busbar_amps=400, main_amps=400, sources=rows, sum_of_breakers_amps=350)
        self.assertEqual(r.answer["verdict"], "Fits on this bus by the sum of breakers option.")

    def test_09_supply_side_in_both_editions(self):
        supply = dict(connection="supply side", service_amps=800, service_conductor_ampacity_amps=800,
                      supply_side_ocpd_amps=200, sources_at_opposite_end=None, center_fed=None)
        for edition in (2017, 2023):
            r = run(nec_edition=edition, **supply)
            # 2023: 156 A of output against 800 A; 200 against 1.25 x 156 = 195. 2017: 200 against 800.
            self.assertEqual(r.answer["verdict"], "Fits on the supply side.")
            self.assertTrue(r.figure_svg.startswith("<svg"))
        self.assertEqual(state(run(**supply), "Supply-side disconnect carries the sources"), "pass")
        short = run(**dict(supply, supply_side_ocpd_amps=175))   # 175 under 195
        self.assertEqual(state(short, "Supply-side disconnect carries the sources"), "fail")

    def test_10_hybrid_with_a_backup_panel(self):
        # 1.25 x 48 = 60; 200 + 60 = 260 against 270. Backup: 200 + 1.25 x 32 = 240 against 1.2 x 200 = 240.
        r = run(busbar_amps=225, main_amps=200,
                sources=[{"kind": "hybrid", "output_amps": 48, "count": 1, "breaker_amps": 60}],
                backup_panel={"busbar_amps": 200, "main_amps": 200, "inverter_backup_amps": 48,
                              "pass_through_amps": 200, "solar_output_amps": 32, "solar_at_opposite_end": "yes"})
        for name in ("Sources on the bus", "Backup panel bus protected at its rating",
                     "Backup breaker carries the inverter's backup output",
                     "Backup breaker within the inverter's pass-through", "Solar in the backup panel"):
            self.assertEqual(state(r, name), "pass", name)
        small = run(busbar_amps=225, main_amps=200,
                    sources=[{"kind": "hybrid", "output_amps": 48, "count": 1}],
                    backup_panel={"busbar_amps": 100, "main_amps": 50, "inverter_backup_amps": 48})
        self.assertEqual(state(small, "Backup breaker carries the inverter's backup output"), "fail")   # 50 < 60

    def test_11_battery_breaker_under_125_percent(self):
        r = run(sources=[SOLAR, dict(BATTERY, breaker_amps=60)])
        self.assertEqual(state(r, "battery 2 breaker carries its inverter"), "fail")   # 60 < 75
        self.assertEqual(state(r, "Sources on the bus"), "fail")

    def test_12_bus_not_protected(self):
        r = run(main_amps=1000)
        self.assertEqual(state(r, "Bus protected at its rating"), "fail")
        self.assertIn("1,195 A against 960 A", r.answer["options"])


class CenterFed(unittest.TestCase):
    def test_13_center_fed_is_a_must_have(self):
        battery = [{"kind": "battery", "output_amps": 32, "count": 1}]
        with self.assertRaisesRegex(ValueError, "Missing input: center_fed"):
            run(busbar_amps=200, main_amps=200, sources=battery, center_fed=None)
        # 1.25 x 32 = 40; 200 + 40 = 240 against 1.2 x 200 = 240.
        r = run(busbar_amps=200, main_amps=200, sources=battery)
        self.assertEqual(state(r, "Sources on the bus"), "pass")

    def test_14_center_fed_outside_a_dwelling_works_ways_out_at_100_percent(self):
        # 1.25 x 40 = 50; 450 against 400; 120 percent not allowed.
        r = run(busbar_amps=400, main_amps=400, center_fed="yes", dwelling_unit="no",
                sources=[{"kind": "battery", "output_amps": 40, "count": 1}])
        self.assertEqual(state(r, "Sources on the bus"), "fail")
        self.assertIn("120 percent: not allowed on a center-fed board outside a dwelling unit", r.answer["options"])
        ways = r.answer["ways out"]
        self.assertIn("Lower the main to 350 A, on the 100 percent option", ways)
        self.assertIn("No power control setting fits: the main alone fills 100 percent of the bus", ways)
        self.assertIn("A bus of 600 A or more (at least 450 A", ways)
        self.assertNotIn("far end", ways)

    def test_center_fed_dwelling_gets_120_percent(self):
        # at either end of a center-fed dwelling board: 200 + 40 = 240 against 240
        for end in (None, "yes", "no"):
            r = run(busbar_amps=200, main_amps=200, center_fed="yes", dwelling_unit="yes", sources_at_opposite_end=end,
                    sources=[{"kind": "battery", "output_amps": 32, "count": 1}])
            self.assertEqual(state(r, "Sources on the bus"), "pass", end)
            # the options line says either end, as the step does, not "at the far end"
            self.assertIn("120 percent, sources at either end", r.answer["options"])
            self.assertNotIn("far end", r.answer["options"])


class Refusals(unittest.TestCase):
    def test_missing_bus_rating(self):
        with self.assertRaises(ValueError):
            run(busbar_amps=None)

    def test_missing_count(self):
        with self.assertRaisesRegex(ValueError, "count"):
            run(sources=[{"kind": "solar", "output_amps": 48}])

    def test_kw_for_amps(self):
        with self.assertRaisesRegex(ValueError, "which is power"):
            run(sources=[dict(SOLAR, output_amps="40 kW")])
        with self.assertRaisesRegex(ValueError, "which is power"):
            run(backup_panel={"busbar_amps": 200, "main_amps": 200, "inverter_backup_amps": "7.6 kW"})

    def test_feeder_connection(self):
        with self.assertRaisesRegex(ValueError, "feeder"):
            run(connection="feeder tap")

    def test_pcs_needs_rows_answered(self):
        with self.assertRaisesRegex(ValueError, "pcs_controlled"):
            run(pcs_amps=100)
        with self.assertRaisesRegex(ValueError, "pcs_amps"):
            run(sources=[controlled(SOLAR, True)])

    def test_supply_inputs_on_the_load_side(self):
        with self.assertRaisesRegex(ValueError, "supply-side"):
            run(service_amps=800)

    def test_sum_smaller_than_the_source_breakers(self):
        with self.assertRaisesRegex(ValueError, "include the solar and battery breakers"):
            run(sum_of_breakers_amps=150)   # 60 x 2 + 80 = 200


class Picture(unittest.TestCase):
    def test_picture_carries_the_headline_number(self):
        r = run()
        self.assertTrue(r.figure_svg.startswith("<svg"))
        self.assertIn("995", r.figure_svg)
        self.assertIn("960", r.figure_svg)


class Editions(unittest.TestCase):
    def test_section_numbers_follow_the_edition(self):
        new = run().worksheet()
        old = run(nec_edition=2017).worksheet()
        # 705.12 was renumbered in 2023: the busbar methods moved from (B)(3)(1) to (6) up to (B)(1) to (6)
        self.assertIn("120 percent option (705.12(B)(2))", new)
        self.assertNotIn("705.12(B)(3)(2)", new)
        self.assertIn("706.15", new)
        self.assertIn("705.12(B)(2)(3)(b)", old)
        self.assertIn("706.7", old)

    def test_backup_panel_breaker_cites_the_breaker_rule(self):
        for edition, cite in ((2023, "(705.30)"), (2017, "(705.60(B))")):
            r = run(nec_edition=edition, backup_panel={"busbar_amps": 200, "main_amps": 100, "inverter_backup_amps": 60})
            formula = next(s.formula for s in r.steps if s.label.startswith("Backup panel: the breaker"))
            self.assertIn(cite, formula, edition)

    def test_breaker_check_cites_the_breaker_rule(self):
        # The breaker on each inverter is the overcurrent device rule: 705.30 in 2020 and 2023 (705.28 is the
        # output current the conductors carry). In 2017 one section held both, 705.60(B); 690.9(B) is solar's own.
        def detail(r):
            return next(c.detail for c in r.checks if c.name == "Battery inverter breaker carries its inverter")
        for edition, cite in ((2023, "(705.30)"), (2020, "(705.30)"), (2017, "(705.60(B))")):
            r = run(nec_edition=edition, sources=[SOLAR, dict(BATTERY, name="Battery inverter")])
            self.assertIn(cite, detail(r), edition)
            self.assertNotIn("705.28", detail(r))
            short = run(nec_edition=edition, sources=[SOLAR, dict(BATTERY, name="Battery inverter", breaker_amps=70)])
            self.assertIn(cite, detail(short), edition)   # 70 < 1.25 x 60 = 75

    def test_2020_is_worked_on_both_and_held(self):
        r = run(nec_edition=2020)
        self.assertEqual(r.code_basis["state"], "hold")
        self.assertEqual(state(r, "Sources on the bus"), "fail")

    def test_unchecked_values_say_so(self):
        sheet = run().worksheet()
        self.assertIn("What to confirm on this job", sheet)
        self.assertIn("interconnection_busbar_factors", sheet)
        self.assertIn("interconnection_code_sections", sheet)


class VerdictNeverPassesOverAFailure20261218(unittest.TestCase):
    def test_a_failed_breaker_keeps_the_verdict_from_reading_fits(self):
        # Fuzzing: one solar inverter (48 A) and the battery's 60 A on a 40 A breaker. The bus fits by the 120 percent
        # option (800 + 1.25 x 108 = 935 A against 960 A), but 40 A is under 1.25 x 60 A. The verdict said "Fits on
        # this bus" over a FAILED line (BUILD_SPEC rule 14).
        r = run(sources=[dict(SOLAR, count=1), dict(BATTERY, breaker_amps=40)])
        self.assertEqual(state(r, "battery 2 breaker carries its inverter"), "fail")
        self.assertEqual(state(r, "Sources on the bus"), "pass")
        self.assertEqual(r.answer["verdict"], "Not as it is: 1 check failed (see FAILED). The bus alone: fits on "
                                              "this bus by the 120 percent option.")
        self.assertIn("Not as it is", r.figure_svg)
        # With the breakers right, the verdict is the bus's own.
        self.assertEqual(run(sources=[dict(SOLAR, count=1), BATTERY]).answer["verdict"],
                         "Fits on this bus by the 120 percent option.")


if __name__ == "__main__":
    unittest.main()
