"""Hand-checked cases for existing-plus-new-load. Run: python3 -m unittest discover -s tests

Every case is fictional. 480 V three-phase: 1.7320508 x 480 = 831.3844 volts in the amps divisor.
"""
import copy
import unittest

import ohmni_calc

NAME = "existing-plus-new-load"

BASE = {
    "service_or_feeder": "service", "phase": 3, "volts": 480, "rating_amps": 800,
    "existing_basis": "30 day", "existing_source": "Fictional E-601 load schedule, peak demand row.",
    "existing_peak_kva": 300, "existing_on_highest_phase": "yes", "recording_days": 31,
    "existing_power_basis": "system_equivalent",
    "building_in_use": "yes", "heating_cooling_included": "yes", "onsite_generation_or_peak_shaving": "no",
    "new_loads": [{"name": "Panel DP-2", "source": "Fictional E-601 added load row.", "kva": 100,
                   "continuous": "no", "phase": 3}],
}


def job(**changes):
    inputs = copy.deepcopy(BASE)
    for key, value in changes.items():
        if value is None:
            inputs.pop(key, None)
        else:
            inputs[key] = value
    return inputs


def check(r, name):
    return next(c for c in r.checks if c.name == name)


class ExistingPlusNewLoad(unittest.TestCase):
    def test_highest_phase_power_needs_a_basis(self):
        r = ohmni_calc.run(NAME, job(existing_power_basis=None, existing_peak_kva=None,
                                     existing_peak_w=33240, existing_power_factor=0.8,
                                     existing_power_factor_basis="measured", rating_amps=200,
                                     existing_source="Fictional 277 V phase B peak",
                                     new_loads=[{"name": "Pump", "source": "Fictional P1", "amps": 20,
                                                 "continuous": "no", "phase": 3}]))
        self.assertTrue(r.answer["fits"].startswith("MARGINAL"))
        self.assertIn("highest phase amps", r.answer["what clears it"])
        self.assertIn("withheld", r.answer["room left, as the study counts it"])

    def test_highest_phase_power_matches_amps(self):
        base = job(existing_peak_kva=None, existing_power_basis=None, rating_amps=200,
                   existing_source="Fictional 277 V phase B peak",
                   new_loads=[{"name": "Pump", "source": "Fictional P1", "amps": 20,
                               "continuous": "no", "phase": 3}])
        direct = ohmni_calc.run(NAME, dict(base, existing_peak_amps=150))
        self.assertTrue(direct.answer["fits"].startswith("Does not fit: 207.5 A"))
        pf = dict(existing_power_factor=0.8, existing_power_factor_basis="measured")
        for power in (dict(existing_peak_w=33240, **pf), dict(existing_peak_kw=33.24, **pf),
                      dict(existing_peak_va=41550), dict(existing_peak_kva=41.55)):
            with self.subTest(power=power):
                r = ohmni_calc.run(NAME, dict(base, existing_power_basis="one_phase",
                                              existing_phase_volts=277, **power))
                self.assertEqual(r.answer["fits"], direct.answer["fits"])
                self.assertIn("277 V", r.answer["existing figure"])

    def test_highest_phase_power_rejects_contradictory_or_missing_inputs(self):
        for data in (job(existing_power_basis="one_phase"),
                     job(existing_power_basis="one_phase", existing_phase_volts=600),
                     job(existing_power_basis="total"),
                     job(existing_phase_volts=277),
                     job(existing_on_highest_phase="no"),
                     job(existing_peak_kva=None, existing_peak_amps=150)):
            with self.subTest(data=data), self.assertRaises(ValueError):
                ohmni_calc.run(NAME, data)
        failed = ohmni_calc.run(NAME, job(existing_power_basis="unknown", recording_days=20))
        self.assertTrue(failed.answer["fits"].startswith("Does not fit"))

    def test_exact_limit_has_no_margin(self):
        r = ohmni_calc.run(NAME, job(
            rating_amps=600, existing_peak_kva=None, existing_peak_amps=440,
            existing_power_basis=None, new_loads=[{"name": "H-1", "source": "M-01",
                                                   "amps": 40, "continuous": "yes", "phase": 3}]))
        self.assertIn("600 A of 600 A", r.answer["fits"])
        self.assertIn("at or below 600 A", check(r, "Within the limit").detail)

    def test_fits_clean(self):
        r = ohmni_calc.run(NAME, job())
        # 300 kVA x 1.25 = 375 kVA. + 100 kVA = 475 kVA. 475,000 / 831.3844 = 571.339 A of 800 A = 71.4 percent.
        # Nothing is assumed, so the heavy end is the same 571.34 A.
        self.assertTrue(r.answer["fits"].startswith("Fits: 571.34 A of 800 A (71.4 percent)"))
        self.assertEqual(r.answer["at the heavy end"], "475 kVA, 571.34 A")
        self.assertEqual(check(r, "Within the limit").state, "pass")
        self.assertEqual(r.answer["limit"], "800 A, the service rating")

    def test_does_not_fit(self):
        r = ohmni_calc.run(NAME, job(new_loads=[dict(BASE["new_loads"][0], kva=300)]))
        # 375 + 300 = 675 kVA. 675,000 / 831.3844 = 811.896 A, over 800 A.
        self.assertTrue(r.answer["fits"].startswith("Does not fit: 811.9 A of 800 A"))
        self.assertEqual(check(r, "Within the limit").state, "fail")

    def test_missing_must_haves_ask(self):
        for key in ("rating_amps", "existing_source", "existing_basis", "existing_on_highest_phase",
                    "onsite_generation_or_peak_shaving", "new_loads", "building_in_use"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                ohmni_calc.run(NAME, job(**{key: None}))
        with self.assertRaises(ValueError):
            ohmni_calc.run(NAME, job(new_loads=[{"name": "DP-2", "source": "E-601", "kva": 100, "phase": 3}]))

    def test_picture_carries_the_headline(self):
        r = ohmni_calc.run(NAME, job())
        self.assertTrue(r.figure_svg.startswith("<svg"))
        self.assertIn("571.34 A", r.figure_svg)

    def test_assumed_power_factor_is_marginal_until_measured(self):
        kw = job(existing_peak_kva=None, existing_peak_kw=400, existing_power_factor=0.9,
                 existing_power_factor_basis="assumed", new_loads=[dict(BASE["new_loads"][0], kva=60)])
        r = ohmni_calc.run(NAME, kw)
        # 400 kW / 0.9 = 444.444 kVA x 1.25 = 555.556 + 60 = 615.556 kVA / 831.3844 = 740.40 A, 92.55 percent, printed 92.5.
        # Heavy end: 400 / 0.80 = 500 kVA x 1.25 = 625 + 60 = 685 kVA / 831.3844 = 823.93 A, over 800 A.
        self.assertTrue(r.answer["fits"].startswith("MARGINAL: 740.4 A of 800 A (92.5 percent)"))
        self.assertIn("823.93 A", r.answer["at the heavy end"])
        self.assertIn("power factor", r.answer["what clears it"])
        measured = ohmni_calc.run(NAME, dict(kw, existing_power_factor_basis="measured"))
        self.assertTrue(measured.answer["fits"].startswith("Fits: 740.4 A"))

    def test_thirty_day_study_needs_highest_phase_even_when_both_estimates_fit(self):
        for edition in (2017, 2023):
            for highest in ("no", "unknown"):
                with self.subTest(edition=edition, highest=highest):
                    r = ohmni_calc.run(NAME, job(nec_edition=edition, existing_on_highest_phase=highest,
                                                 existing_power_basis=None,
                                                 new_loads=[dict(BASE["new_loads"][0], kva=230)]))
                    # The diagnostic calculations still report 727.7 A and 772.81 A against 800 A.
                    self.assertTrue(r.answer["fits"].startswith("MARGINAL: 727.7 A"))
                    self.assertIn("772.81 A", r.answer["at the heavy end"])
                    self.assertEqual(check(r, "Highest-loaded phase for the 30-day recording").state, "marginal")
                    self.assertEqual(check(r, "Within the limit").state, "marginal")
                    self.assertIn("maximum 15-minute demand", r.answer["what clears it"])
                    self.assertIn("withheld", r.answer["room left, as the study counts it"])

    def test_the_rules_conditions(self):
        r = ohmni_calc.run(NAME, job(onsite_generation_or_peak_shaving="yes"))
        self.assertEqual(check(r, "No solar or peak shaving on the 30 day way").state, "fail")
        self.assertTrue(r.answer["fits"].startswith("Does not fit"))
        short = ohmni_calc.run(NAME, job(recording_days=20))
        self.assertEqual(check(short, "The record").state, "fail")
        unknown = ohmni_calc.run(NAME, job(heating_cooling_included="unknown"))
        self.assertEqual(check(unknown, "Larger of heating or cooling in the figure").state, "marginal")
        self.assertTrue(unknown.answer["fits"].startswith("MARGINAL"))
        added = ohmni_calc.run(NAME, job(heating_cooling_included="no", load_not_running_kva=40))
        # (300 + 40) x 1.25 = 425 + 100 = 525 kVA / 831.3844 = 631.48 A.
        self.assertTrue(added.answer["fits"].startswith("Fits: 631.48 A"))
        with self.assertRaises(ValueError):
            ohmni_calc.run(NAME, job(existing_basis="year"))   # 30 day inputs on a year of data

    def test_year_of_hourly_data_is_raised_at_the_heavy_end(self):
        r = ohmni_calc.run(NAME, job(existing_basis="year", recording_days=None, building_in_use=None,
                                     heating_cooling_included=None, rating_amps=1000, existing_peak_kva=500,
                                     demand_interval_minutes=60, new_loads=[dict(BASE["new_loads"][0], kva=50)]))
        # Base: 500 x 1.25 = 625 + 50 = 675 kVA = 811.9 A. Heavy: 500 x 1.15 = 575 x 1.25 = 718.75 + 50 = 768.75 kVA
        # = 924.66 A. Both under 1000 A.
        self.assertTrue(r.answer["fits"].startswith("Fits: 811.9 A of 1,000 A"))
        self.assertIn("924.66 A", r.answer["at the heavy end"])

    def test_feeder_is_held_to_its_conductors(self):
        r = ohmni_calc.run(NAME, job(service_or_feeder="feeder", conductor_ampacity_amps=760))
        # 571.34 A against the lower of 800 A and 760 A: 75.2 percent of 760 A.
        self.assertEqual(r.answer["limit"], "760 A, the conductor ampacity")
        self.assertIn("(75.2 percent)", r.answer["fits"])
        with self.assertRaises(ValueError):
            ohmni_calc.run(NAME, job(service_or_feeder="feeder"))

    def test_loads_coming_out(self):
        out = {"name": "Old racks", "source": "Fictional E-601 removed load row.", "kva": 50,
               "figure_basis": "estimated", "ran_during_recording": "yes"}
        r = ohmni_calc.run(NAME, job(removed_loads=[out]))
        # The supplied 475 - 50 = 425 kVA comparison is 511.2 A.
        # The verdict uses 475 kVA or 571.34 A without the unproven credit.
        self.assertIn("511.2 A", r.answer["total, as the study counts it"])
        self.assertTrue(r.answer["fits"].startswith("Fits: 571.34 A"))
        self.assertIn("571.34 A", r.answer["at the heavy end"])
        self.assertIn("withheld", r.answer["room left, as the study counts it"])
        not_running = ohmni_calc.run(NAME, job(removed_loads=[dict(out, ran_during_recording="no")]))
        self.assertTrue(not_running.answer["fits"].startswith("Fits: 571.34 A"))
        measured = ohmni_calc.run(NAME, job(removed_loads=[dict(out, figure_basis="measured")]))
        self.assertIn("571.34 A", measured.answer["at the heavy end"])
        self.assertTrue(measured.answer["fits"].startswith("Fits: 571.34 A"))
        self.assertIn("withheld", measured.answer["room left, as the study counts it"])
        # Credits must not consume the added load or the demand multiplier.
        for combined in ([dict(out, kva=700)], [dict(out, kva=175), dict(out, kva=175)]):
            with self.subTest(combined=combined), self.assertRaisesRegex(ValueError, "exceeds the recorded existing"):
                ohmni_calc.run(NAME, job(removed_loads=combined))
        # A 550 A installation would appear to fit if a load measured elsewhere
        # in the recording were also assumed to have run in the controlling demand window.
        unresolved = ohmni_calc.run(NAME, job(rating_amps=550, removed_loads=[dict(out, figure_basis="measured")]))
        self.assertTrue(unresolved.answer["fits"].startswith("MARGINAL: 511.2 A"))
        self.assertIn("qualified existing peak", unresolved.answer["what clears it"])
        self.assertIn("withheld", unresolved.answer["room left, as the study counts it"])

    def test_single_phase_new_load_lands_on_one_phase(self):
        r = ohmni_calc.run(NAME, job(new_loads=[{"name": "Heater", "source": "Fictional E-601", "kva": 20,
                                                 "continuous": "yes", "phase": 1, "volts": 277}]))
        # Base: 375 + 20 x 1.25 = 400 kVA = 481.13 A. Heavy: 25 kVA x (831.3844 / 277) = 75.035 kVA on its phase,
        # 375 + 75.035 = 450.035 kVA = 541.31 A.
        self.assertTrue(r.answer["fits"].startswith("Fits: 481.13 A"))
        self.assertIn("541.31 A", r.answer["at the heavy end"])

    def test_single_phase_new_amps_use_the_load_voltage_once(self):
        for phase, volts, load_volts, counted, heavy in ((3, 480, 277, "109.41 A", "117.75 A"),
                                                         (1, 240, 120, "370.83 A", "377.08 A")):
            data = job(phase=phase, volts=volts, rating_amps=600, existing_peak_kva=70)
            row = dict(name="Heater", source="Fictional H1", continuous="yes", phase=1, volts=load_volts)
            amps = ohmni_calc.run(NAME, dict(data, new_loads=[dict(row, amps=10)]))
            va = ohmni_calc.run(NAME, dict(data, new_loads=[dict(row, va=10 * load_volts)]))
            self.assertEqual(amps.answer["fits"], va.answer["fits"])
            self.assertIn(counted, amps.answer["total, as the study counts it"])
            self.assertIn(heavy, amps.answer["at the heavy end"])
            with self.assertRaises(ValueError):
                ohmni_calc.run(NAME, dict(data, new_loads=[dict(row, amps=10, demand_va=10 * load_volts + 1,
                                                              demand_basis="Fictional value above connected")]))

    def test_design_demand_on_new_load_shows_the_connected_total(self):
        r = ohmni_calc.run(NAME, job(new_loads=[dict(BASE["new_loads"][0], kva=100, demand_kva=60,
                                                     demand_basis="Fictional note 3 rack derate.")]))
        # Base: 375 + 60 = 435 kVA = 523.22 A. At connected: 375 + 100 = 475 kVA = 571.34 A.
        self.assertTrue(r.answer["fits"].startswith("Fits: 523.22 A"))
        self.assertEqual(r.answer["new loads at connected"], "571.34 A (71.4 percent)")
        with self.assertRaises(ValueError):
            ohmni_calc.run(NAME, job(new_loads=[dict(BASE["new_loads"][0], demand_kva=60)]))   # no basis

    def test_unit_slip_is_refused(self):
        with self.assertRaises(ValueError) as caught:
            ohmni_calc.run(NAME, job(existing_peak_kva=448950))
        self.assertIn("VA typed as kVA", str(caught.exception))

    def test_names_the_rule_and_its_edition(self):
        r = ohmni_calc.run(NAME, job())
        self.assertIn("load_study_rule", r.tables_used)
        self.assertIn("220.87", r.answer["rule followed"])
        self.assertIn("NFPA 70-2017", r.answer["rule followed"])
        self.assertEqual(r.to_dict()["table_status"]["load_study_rule"], "machine_checked")

    def test_example_runs(self):
        r = ohmni_calc.run(NAME, ohmni_calc.REGISTRY[NAME]["example"])
        self.assertTrue(r.answer["fits"].startswith("MARGINAL"))


if __name__ == "__main__":
    unittest.main()
