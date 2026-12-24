"""Hand-checked cases for PV string voltage (contracts/pv-string-voltage.md). Run: uv run pytest tests/calc_pack"""
import copy
import unittest

import ohmni_calc

NAME = "pv-string-voltage"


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


class PvStringVoltage(unittest.TestCase):
    def test_hand_case_ten_modules_on_a_house(self):
        # 49.5 x (1 + (25 - (-23)) x 0.27 / 100) = 49.5 x 1.1296 = 55.9152 V; x 10 = 559.15 V, under 600 V.
        # 600 / 55.9152 = 10.73, so 10 at most. Hot: 35 + 35 = 70 C cell, 45 C over 25.
        # Light 41.6 x (1 - 45 x 0.0034) = 35.2352; heavy 41.6 x (1 - 45 x 0.0040) = 34.112. 250 / 34.112 = 7.33 -> 8.
        r = job()
        self.assertEqual(r.answer["highest string voltage"], "559.2 V (10 x 55.92 V on a -23 C morning)")
        self.assertEqual(r.answer["modules per string"], "8 to 10 work; you have 10")
        self.assertEqual(r.answer["lowest working voltage"], "341.1 to 352.4 V on a 35 C afternoon")
        self.assertTrue(all(c.passed for c in r.checks))
        self.assertNotIn("FAILED", r.answer)
        self.assertIn("pv_voltage_temperature_factors", r.tables_used)

    def test_eleven_modules_go_over_600_volts(self):
        # 11 x 55.9152 = 615.07 V: over the inverter and the dwelling limit
        r = job(modules_in_series=11)
        self.assertEqual(state(r, "Highest string voltage"), "fail")
        self.assertEqual(state(r, "Code voltage limit"), "fail")
        self.assertIn("615.1 V", r.answer["FAILED"])

    def test_table_method_without_a_coefficient(self):
        # -23 C sits in the -21 to -25 row: 1.20. 49.5 x 1.20 = 59.4 V; x 10 = 594 V
        r = job(drop=("voc_coeff_pct_per_c",), module_type="mono")
        self.assertEqual(r.answer["highest string voltage"], "594.0 V (10 x 59.40 V on a -23 C morning)")
        self.assertIn("table", r.answer["method"])

    def test_table_method_refuses_thin_film(self):
        with self.assertRaisesRegex(ValueError, "thin-film"):
            job(drop=("voc_coeff_pct_per_c",), module_type="CdTe")

    def test_missing_coefficient_and_module_type_is_asked(self):
        with self.assertRaisesRegex(ValueError, "voc_coeff_pct_per_c"):
            job(drop=("voc_coeff_pct_per_c",))

    def test_volts_per_c_given_in_millivolts_is_refused(self):
        with self.assertRaisesRegex(ValueError, "millivolts"):
            job(drop=("voc_coeff_pct_per_c",), voc_coeff_v_per_c=134)
        r = job(drop=("voc_coeff_pct_per_c",), voc_coeff_v_per_c=0.134)
        # 49.5 + 48 x 0.134 = 55.932 V; x 10 = 559.32 V
        self.assertTrue(r.answer["highest string voltage"].startswith("559.3 V"))

    def test_fahrenheit_cold_day(self):
        # -10 F = -23.333 C. 49.5 x (1 + 48.333 x 0.0027) = 55.9598 V; x 10 = 559.6 V
        r = job(coldest={"ambient_f": -10})
        self.assertTrue(r.answer["highest string voltage"].startswith("559.6 V"))

    def test_power_coefficient_leaves_a_marginal_mppt_low_end(self):
        # MPPT low end 345 V sits between 341.1 V (heavy) and 352.4 V (light)
        r = job(mppt_min_volts=345)
        self.assertEqual(state(r, "Lowest working voltage"), "marginal")
        self.assertIn("Vmp coefficient", r.answer["MARGINAL"])
        # with the Vmp coefficient 0.36: 41.6 x (1 - 45 x 0.0036) = 34.8608; x 10 = 348.6 V, clean
        r = job(mppt_min_volts=345, vmp_coeff_pct_per_c=0.36)
        self.assertEqual(state(r, "Lowest working voltage"), "pass")
        self.assertEqual(r.answer["modules per string"], "10 to 10 work; you have 10")

    def test_power_coefficient_leaves_a_short_string_marginal_too(self):
        # 8 in series, MPPT low end 275 V. Heavy end 8 x 34.112 = 272.9 V, light end 8 x 35.24 = 281.9 V:
        # the working voltage is MARGINAL, so the length is MARGINAL for the same reason, not FAILED
        r = job(modules_in_series=8, mppt_min_volts=275)
        self.assertEqual(state(r, "Lowest working voltage"), "marginal")
        self.assertEqual(state(r, "String length"), "marginal")
        self.assertNotIn("FAILED", r.answer)
        self.assertIn("Vmp coefficient", r.answer["MARGINAL"])
        self.assertIn("8 works at the light end only", r.answer["modules per string"])

    def test_no_string_length_works(self):
        r = job(mppt_min_volts=360)
        self.assertEqual(state(r, "Lowest working voltage"), "fail")
        self.assertIn("no length works", r.answer["modules per string"])

    def test_no_length_works_names_both_fewest_counts(self):
        # 6 in series, MPPT low end 450 V, 50 C afternoon: 85 C cells, 60 C over 25. Light 41.6 x (1 - 60 x 0.0034)
        # = 33.11 V; heavy 41.6 x (1 - 60 x 0.0040) = 31.62 V. Fewest 450 / 31.616 = 14.23, so 15 at the heavy end;
        # 450 / 33.1136 = 13.59, so 14 at the light end. Most is still 10, so no length works at either end.
        r = job(modules_in_series=6, mppt_min_volts=450, hottest={"ambient_c": 50})
        fewest = [s.result for s in r.steps if s.label == "Fewest modules per string"]
        self.assertEqual(fewest, ["15 (14 at the light end)"])
        self.assertEqual(state(r, "String length"), "fail")
        self.assertIn("String length: no length works, at least 15 (14 at the light end) needed and at most 10 allowed",
                      r.answer["FAILED"])
        self.assertEqual(r.answer["modules per string"], "no length works: at least 15 (14 at the light end) for the "
                         "MPPT window, at most 10 for the voltage limit")
        # under the low end at both ends: FAILED, and the name gives the whole range, heavy end first
        self.assertEqual(state(r, "Lowest working voltage"), "fail")
        self.assertIn("Lowest working voltage against the MPPT low end: 189.7 to 198.7 V, low end 450 V",
                      r.answer["FAILED"])
        # when both ends need the same count, the words do not change
        r = job()
        self.assertEqual([s.result for s in r.steps if s.label == "Fewest modules per string"], ["8"])
        r = job(mppt_min_volts=360)
        self.assertEqual(r.answer["modules per string"],
                         "no length works: at least 11 for the MPPT window, at most 10 for the voltage limit")

    def test_ground_mount_1500_volts_and_2017(self):
        common = dict(coldest={"ambient_c": -10}, inverter_max_dc_volts=1500, mounted_on="ground",
                      modules_in_series=27, mppt_min_volts=700, mppt_max_volts=1300, module_max_system_volts=1500)
        # -10 C: 49.5 x (1 + 35 x 0.0027) = 54.17775 V; x 27 = 1462.8 V
        r = job(**common)
        self.assertTrue(r.answer["highest string voltage"].startswith("1462.8 V"))
        self.assertTrue(all(c.passed for c in r.checks))
        # NEC 2017 already allows 1500 V off a building, but over 1000 V also takes Part IX: held, not failed
        r = job(nec_edition=2017, **common)
        self.assertIn("Part IX", r.answer["MARGINAL"])
        self.assertNotIn("FAILED", r.answer)
        self.assertEqual(state(r, "String length"), "hold")   # an explicit edition holds every passing check
        self.assertEqual(r.answer["has to stay under"], "1500 V, the inverter's maximum input")
        # the same job on a building in 2017 under 1000 V: no Part IX, no hold
        r = job(nec_edition=2017, **dict(common, mounted_on="commercial roof", modules_in_series=18, mppt_min_volts=500))
        self.assertNotIn("MARGINAL", r.answer)
        self.assertNotIn("FAILED", r.answer)
        # 2017 on a building other than a dwelling is 1000 V, like 2020 and 2023: 21 x 54.17775 = 1137.7 V fails.
        # Most 1000 / 54.17775 = 18.46, so 18; the MPPT 700 V floor needs 700 / 34.112 = 20.52, so 21 at the heavy
        # end, and 700 / 35.2352 = 19.87, so 20 at the light end.
        r = job(nec_edition=2017, **dict(common, mounted_on="commercial roof", modules_in_series=21))
        self.assertEqual(state(r, "Code voltage limit"), "fail")
        self.assertIn("1137.7 V of 1000 V", r.answer["FAILED"])
        self.assertNotIn("Part IX", r.answer.get("MARGINAL", ""))
        self.assertEqual(r.answer["has to stay under"], "1000 V, the code limit")
        self.assertEqual(r.answer["modules per string"],
                         "no length works: at least 21 (20 at the light end) for the MPPT window, at most 18 for the "
                         "voltage limit")

    def test_optimizers_and_microinverters_are_refused(self):
        for word, why in (("optimizers", "optimizer"), ("microinverters", "no DC string")):
            with self.assertRaisesRegex(ValueError, why):
                job(string_electronics=word)

    def test_negative_coefficients_are_refused_by_the_guard(self):
        with self.assertRaises(ValueError):
            job(voc_coeff_pct_per_c=-0.27)

    def test_cold_morning_working_voltage_bound_uses_the_heavy_coefficient(self):
        # Only the Pmax coefficient: the working-voltage coefficient can be up to 0.34 + 0.06 = 0.40 %/C, so the
        # bound is 41.6 x (1 + 48 x 0.0040) x 10 = 495.9 V (the Pmax figure alone, 0.34, gives 483.9 V and is not
        # a bound). Over a 490 V MPPT high end it warns.
        r = job(mppt_max_volts=490)
        self.assertTrue(any(s.result == "495.9 V" for s in r.steps))
        self.assertTrue(any("MPPT high end of 490 V" in w for w in r.warnings))
        # with the Vmp coefficient itself, 0.36: 41.6 x (1 + 48 x 0.0036) x 10 = 487.9 V, under 490 V
        r = job(mppt_max_volts=490, vmp_coeff_pct_per_c=0.36)
        self.assertFalse(any("MPPT high end" in w for w in r.warnings))

    def test_picture_carries_the_headline(self):
        svg = job().figure_svg
        self.assertIn("559.2 V cold", svg)
        self.assertIn("inverter max and code limit 600 V", svg)


if __name__ == "__main__":
    unittest.main()


class CountsAreNotLengths(unittest.TestCase):
    # The "in" of modules_in_series once read as inches: "abc" got the feet-and-inches hint and "1 ft" ran as
    # 12 modules. A count now gets a count hint, and a length never reads as one.
    def test_a_word_for_the_module_count_gets_a_count_hint(self):
        with self.assertRaises(ValueError) as cm:
            job(modules_in_series="abc")
        self.assertIn("Give it as a plain whole number, like 10.", str(cm.exception))
        self.assertNotIn("feet or inches", str(cm.exception))

    def test_a_length_is_never_read_as_a_module_count(self):
        for said in ("1 ft", "8 ft 6", "10 in"):
            with self.assertRaises(ValueError, msg=said):
                job(modules_in_series=said)

    def test_only_a_name_ending_in_in_is_inches(self):
        from ohmni_calc.core import _key_unit

        self.assertIsNone(_key_unit("modules_in_series"))
        self.assertIsNone(_key_unit("building_in_use"))
        self.assertEqual(_key_unit("box_length_in"), "in")
        self.assertEqual(_key_unit("raceway_length_in_building_ft"), "ft")
