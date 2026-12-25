"""Hand-checked cases for PV interconnection (contracts/pv-interconnection.md). Run: uv run pytest tests/calc_pack"""
import copy
import unittest

import ohmni_calc

NAME = "pv-interconnection"
HOUSE = {"busbar_amps": 200, "main_ocpd_amps": 200, "inverter_output_amps": 32, "inverters": 1, "volts": 240,
         "phase": 1}


def job(drop=(), **changes):
    d = copy.deepcopy(ohmni_calc.REGISTRY[NAME]["example"])
    for k in drop:
        d.pop(k, None)
    d.update(changes)
    return ohmni_calc.run(NAME, d)


def state(r, start):
    hits = [c.state for c in r.checks if c.name.startswith(start)]
    assert len(hits) == 1, (start, [c.name for c in r.checks])
    return hits[0]


class PvInterconnection(unittest.TestCase):
    def test_hand_case_800_amp_board_does_not_fit(self):
        # 4 x 69.4 = 277.6 A; x 1.25 = 347 A. 800 + 347 = 1147 A > 1.2 x 800 = 960 A.
        # Room: (960 - 800) / 1.25 = 128 A = 128 x 208 x 1.732 / 1000 = 46.11 kW.
        # Smaller main: 960 - 347 = 613 A -> 600 A. Supply side: 700 A conductors at least, 277.6 A fits.
        r = job()
        self.assertEqual(state(r, "Load-side connection"), "fail")
        self.assertTrue(r.answer["load side on this board"].startswith("does not fit: main 800 A + 125% of 277.6 A"))
        self.assertEqual(r.answer["most solar current by the bus rule"], "128 A, about 46.11 kW at 208 V")
        self.assertIn("600 A main", r.answer["way out 1"])
        self.assertTrue(r.answer["way out 2"].startswith("Supply-side connection at this board: fits"))
        self.assertTrue(any("277.6 A of this solar against service conductors of at least 700 A" in s.substitution
                            for s in r.steps))
        self.assertIn("128 A or less", r.answer["way out 3"])

    def test_power_control_system_makes_it_fit(self):
        # PCS 128 A: 800 + 160 = 960 A, exactly the 120 percent limit
        r = job(pcs_setting_amps=128)
        self.assertEqual(state(r, "Load-side connection"), "pass")

    def test_house_120_percent_rule(self):
        # 200 + 1.25 x 32 = 240 A, exactly 1.2 x 200
        r = job(**HOUSE)
        self.assertEqual(state(r, "Load-side connection"), "pass")
        # not at the opposite end: only the 100 percent rule, 240 > 200
        r = job(backfeed_at_opposite_end="no", **HOUSE)
        self.assertEqual(state(r, "Load-side connection"), "fail")
        self.assertIn("150 A main", r.answer["way out 2"])   # way out 1 moves the breaker to the far end

    def test_breaker_end_not_said_is_marginal_where_the_far_end_fits(self):
        # 200 + 1.25 x 32 = 240 A: over the 200 A bus, exactly 1.2 x 200 = 240 A. Where the solar breaker goes was
        # not said: it fits only at the far end from the main, so MARGINAL, never FAIL.
        r = job(drop=("backfeed_at_opposite_end", "center_fed"), **HOUSE)
        self.assertEqual(state(r, "Load-side connection"), "marginal")
        self.assertNotIn("FAILED", r.answer)
        self.assertTrue(r.answer["load side on this board"].startswith(
            "marginal: main 200 A + 125% of 32 A = 240 A against 240 A (120% of the 200 A bus"))
        detail = next(c.detail for c in r.checks if c.name.startswith("Load-side"))
        self.assertIn("only with the solar breaker at the far end of the bus from the main", detail)
        # center_fed not given either: a center-fed board outside a dwelling would rule it out
        self.assertIn("not center-fed outside a dwelling", detail)
        self.assertTrue(any(v.startswith("Solar breaker at the far end") for k, v in r.answer.items()
                            if k.startswith("way out")))
        # the room both ways: (200 - 200) / 1.25 = 0 A; at the far end (240 - 200) / 1.25 = 32 A x 240 V = 7.68 kW
        self.assertEqual(r.answer["most solar current by the bus rule"],
                         "0 A, about 0 kW at 240 V; 32 A, about 7.68 kW with the solar breaker at the far end")
        self.assertIn("120% 240 A if the solar breaker is at the far end", r.figure_svg)
        self.assertIn("MARGINAL", r.figure_svg)
        # a board said not center-fed: no center-fed words; a dwelling: a center-fed board takes either end anyway
        for given in ({"center_fed": "no"}, {"dwelling": "yes"}):
            r = job(drop=("backfeed_at_opposite_end", "center_fed"), **HOUSE, **given)
            self.assertEqual(state(r, "Load-side connection"), "marginal", given)
            detail = next(c.detail for c in r.checks if c.name.startswith("Load-side"))
            self.assertNotIn("center-fed", detail, given)
        # already settled against it: a center-fed board outside a dwelling has no 120 percent rule, 240 > 200
        r = job(drop=("backfeed_at_opposite_end",), **dict(HOUSE, center_fed="yes", dwelling="no"))
        self.assertEqual(state(r, "Load-side connection"), "fail")
        # over even at the far end: 200 + 1.25 x 47.5 = 259.4 > 240, still FAIL
        r = job(drop=("backfeed_at_opposite_end", "center_fed"), **dict(HOUSE, inverter_output_amps=47.5))
        self.assertEqual(state(r, "Load-side connection"), "fail")

    def test_breaker_end_not_said_with_a_kw_estimate(self):
        # 100 kW at 480 V: 800 + 150.35 = 950.35 A fits 960 A at the light end, 800 + 165.39 = 965.39 A does not at
        # the heavy end; the far end not said. A FAIL has to hold at the light end: MARGINAL.
        r = job(drop=("inverter_output_amps", "backfeed_at_opposite_end", "center_fed"), inverter_kw=100,
                inverters=1, volts=480)
        self.assertEqual(state(r, "Load-side connection"), "marginal")
        self.assertTrue(r.answer["load side on this board"].startswith("marginal"))
        detail = next(c.detail for c in r.checks if c.name.startswith("Load-side"))
        self.assertIn("far end", detail)
        self.assertIn("data sheet", detail)

    def test_breaker_not_at_the_far_end_names_moving_it(self):
        # "no" stays FAIL: 240 > 200. Moving it to the far end fits 240 against 240: a way out.
        r = job(backfeed_at_opposite_end="no", **HOUSE)
        ways = [v for k, v in r.answer.items() if k.startswith("way out")]
        self.assertTrue(ways[0].startswith("Solar breaker at the far end"), ways)
        self.assertIn("240 A against 240 A", ways[0])
        # the 800 A example: 1,147 A is over 960 A even at the far end, so no such way
        r = job(backfeed_at_opposite_end="no")
        self.assertFalse(any(v.startswith("Solar breaker at the far end") for k, v in r.answer.items()
                             if k.startswith("way out")))

    def test_sum_of_breakers(self):
        # 225 A bus, 200 A main: 100 percent rule 240 > 225; loads 160 + solar 40 = 200 <= 225 fits
        common = dict(backfeed_at_opposite_end="no", load_breakers_total_amps=160, **{**HOUSE, "busbar_amps": 225})
        r = job(solar_breaker_amps=40, **common)
        self.assertEqual(state(r, "Load-side connection"), "pass")
        self.assertIn("sum of the breakers", r.answer["load side on this board"])
        self.assertTrue(any("multiple sources" in w or "more than one source" in w for w in r.warnings))
        # without the breaker it would use, the fit rests on the smallest allowed: MARGINAL, asking for it
        r = job(**common)
        self.assertEqual(state(r, "Load-side connection"), "marginal")
        self.assertIn("solar_breaker_amps", r.answer["MARGINAL"])
        # a 60 A breaker: 160 + 60 = 220 A, still fits
        self.assertEqual(state(job(solar_breaker_amps=60, **common), "Load-side connection"), "pass")

    def test_power_control_system_does_not_shrink_the_solar_breaker(self):
        # 60 A inverter held to 30 A: the breaker is still 60 x 1.25 = 75 -> 80 A. 150 + 80 = 230 A > 200 A
        r = job(**{**HOUSE, "inverter_output_amps": 60}, pcs_setting_amps=30, backfeed_at_opposite_end="no",
                load_breakers_total_amps=150)
        self.assertEqual(state(r, "Load-side connection"), "fail")
        self.assertTrue(any("150 + 80 = 230 A against 200 A" in s.substitution for s in r.steps))

    def test_2017_supply_side_uses_the_source_devices(self):
        # 170 A inverter: 1.25 x 170 = 212.5 -> 225 A device, over the 200 A service rating (705.12(A), 2017)
        common = dict(busbar_amps=200, main_ocpd_amps=200, inverter_output_amps=170, inverters=1, volts=240, phase=1,
                      service_conductor_amps=200)
        r = job(nec_edition=2017, **common)
        self.assertTrue(r.answer["way out 2"].startswith("Supply-side connection at this board: does not fit"))
        # NEC 2023: 170 A of continuous current against 200 A service conductors fits (705.11)
        r = job(**common)
        self.assertTrue(r.answer["way out 2"].startswith("Supply-side connection at this board: fits"))

    def test_a_tiny_smaller_main_is_called_impractical(self):
        r = job(**{**HOUSE, "inverter_output_amps": 160})
        self.assertIn("rarely practical", r.answer["way out 1"])

    def test_smaller_main_way_out(self):
        # 47.5 A: 200 + 59.375 = 259.4 > 240. 240 - 59.375 = 180.6 -> 175 A main
        r = job(**{**HOUSE, "inverter_output_amps": 47.5})
        self.assertEqual(state(r, "Load-side connection"), "fail")
        self.assertIn("175 A main", r.answer["way out 1"])

    def test_kw_estimate_leaves_it_marginal(self):
        # 100 kW at 480 V: 120.28 A light, x 1.10 = 132.31 A heavy. 800 + 150.35 = 950.35 fits; 800 + 165.39 does not
        r = job(drop=("inverter_output_amps",), inverter_kw=100, inverters=1, volts=480)
        self.assertEqual(state(r, "Load-side connection"), "marginal")
        self.assertTrue(r.answer["load side on this board"].startswith("marginal"))

    def test_center_fed_outside_a_dwelling_has_no_120_percent_rule(self):
        r = job(center_fed="yes", dwelling="no")
        self.assertIn("the 800 A bus", r.answer["load side on this board"])
        with self.assertRaisesRegex(ValueError, "dwelling"):
            job(center_fed="yes")

    def test_main_larger_than_the_bus_fails(self):
        r = job(main_ocpd_amps=1000)
        self.assertEqual(state(r, "Main against the bus"), "fail")

    def test_no_useless_power_control_setting_is_suggested(self):
        # 200 A main on a 200 A bus, solar not at the far end: (200 - 200) / 1.25 = 0 A of room. A setting of 0 A
        # holds the solar to nothing, so the way out says no setting fits (as the battery tool does), not "0 A".
        r = job(backfeed_at_opposite_end="no", **dict(HOUSE, inverter_output_amps=60, pcs_setting_amps=30))
        pcs_way = [v for k, v in r.answer.items() if k.startswith("way out") and v.startswith("Power control")]
        self.assertEqual(len(pcs_way), 1)
        self.assertIn("no power control setting fits", pcs_way[0])
        self.assertNotIn("0 A or less", pcs_way[0])

    def test_missing_bus_rating_is_asked(self):
        with self.assertRaisesRegex(ValueError, "busbar_amps"):
            job(drop=("busbar_amps",))

    def test_pcs_on_2017_is_held(self):
        r = job(pcs_setting_amps=128, nec_edition=2017)
        self.assertNotIn("FAILED", r.answer)
        self.assertIn("not in NEC 2017", r.answer["MARGINAL"])

    def test_pcs_on_2020_is_worked_with_the_pcs(self):
        # NEC 2020 has 705.13: worked on both keyed editions, held only on the edition question, never FAILED
        r = job(pcs_setting_amps=128, nec_edition=2020)
        self.assertNotIn("FAILED", r.answer)
        self.assertEqual(state(r, "Load-side connection"), "hold")

    def test_center_fed_dwelling_takes_120_percent_at_either_end_in_every_edition(self):
        # 200 + 1.25 x 32 = 240 A against 1.2 x 200 = 240 A. Believed 705.12(B)(2)(3)(d) in 2017, (B)(4) in 2023.
        house = dict(HOUSE, center_fed="yes", dwelling="yes")
        for end in ("yes", "no"):
            r = job(backfeed_at_opposite_end=end, **house)
            self.assertEqual(state(r, "Load-side connection"), "pass", end)
            self.assertNotIn("MARGINAL", r.answer)
        self.assertTrue(any("705.12(B)(2)(3)(d)" in s.formula for s in job(nec_edition=2017, **house).steps))
        r = job(nec_edition=2017, backfeed_at_opposite_end="no", **house)
        self.assertNotIn("FAILED", r.answer)
        self.assertNotIn("MARGINAL", r.answer)
        with self.assertRaisesRegex(ValueError, "dwelling"):
            job(backfeed_at_opposite_end="no", **dict(HOUSE, center_fed="yes"))

    def test_picture_carries_the_headline(self):
        svg = job().figure_svg
        self.assertIn("1,147", svg)
        self.assertIn("does not fit on the load side", svg)

    def test_picture_verdict_follows_the_checks(self):
        # A fit by the sum of the breakers with no breaker named is MARGINAL (100 + 80 = 180 <= 200), and a 225 A
        # main on a 200 A bus fails even where 225 + 12.5 = 237.5 <= 240 fits the 120 percent rule. The picture
        # must say the same as the worksheet, never PASS.
        r = job(**dict(HOUSE, inverter_output_amps=60, load_breakers_total_amps=100))
        self.assertEqual(state(r, "Load-side connection"), "marginal")
        self.assertNotIn("PASS", r.figure_svg)
        self.assertIn("MARGINAL", r.figure_svg)
        r = job(**dict(HOUSE, main_ocpd_amps=225, inverter_output_amps=10))
        self.assertEqual(state(r, "Load-side connection"), "pass")
        self.assertEqual(state(r, "Main against the bus"), "fail")
        self.assertNotIn("PASS", r.figure_svg)
        self.assertIn("Main against the bus", r.figure_svg)


if __name__ == "__main__":
    unittest.main()
