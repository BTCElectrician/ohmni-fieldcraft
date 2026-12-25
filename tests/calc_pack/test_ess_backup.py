"""ESS backup against contracts/ess-backup.md. Run: uv run pytest tests/calc_pack

Every hand case in the contract is a test here, numbered the same, with the arithmetic in the comments.
sqrt(3) x 208 = 360.27.
"""
import copy
import math
import unittest

import ohmni_calc

EXAMPLE = ohmni_calc.REGISTRY["ess-backup"]["example"]


def run(job=None, **changes):
    job = copy.deepcopy(EXAMPLE if job is None else job)
    job.update(changes)
    for key in [k for k, v in job.items() if v is None]:
        del job[key]
    return ohmni_calc.run("ess-backup", job)


def state(r, name):
    found = [c.state for c in r.checks if c.name == name]
    assert len(found) == 1, (name, [c.name for c in r.checks])
    return found[0]


def step(r, label):
    return next(s for s in r.steps if s.label == label)


class HandCases(unittest.TestCase):
    def test_01_the_example(self):
        r = run()
        # 120 x 0.90 = 108 kWh of AC.
        self.assertEqual(step(r, "Energy delivered as AC").result, "108 kWh")
        # 8 / 0.95 + 360.27 x 14 / 1000 + 2 / 0.95 + 360.27 x 7.5 / 1000 = 8.421 + 5.044 + 2.105 + 2.702 = 18.27.
        self.assertEqual(step(r, "Running load on the inverter").result, "18.27 kVA of 30 kVA")
        self.assertEqual(state(r, "Inverter carries the running load"), "pass")
        # The answer line and the picture say the same 18.27 the check does.
        self.assertEqual(r.answer["running load"], "18.27 kVA of 30 kVA continuous")
        self.assertIn("18.27 of 30 kVA", r.figure_svg)
        # Cooler: 360.27 x 91 / 1000 = 32.785, + 8.421 + 2.105 + 2.702 = 46.01 against 50.
        self.assertEqual(state(r, "Start Walk-in cooler with the others running"), "pass")
        self.assertEqual(r.answer["hardest start"], "Walk-in cooler: 46 kVA with the others running, against 50 kVA")
        # Pump: 2 hp x 8.99 = 17.98, + 8.421 + 5.044 + 2.105 = 33.55.
        self.assertEqual(step(r, "Sump pump starting with the others running").result, "33.6 kVA")
        # 8 + 4.287 + 2 + 2.702 = 16.989 kW; 108 / 16.989 = 6.36 h.
        # 96 + 68.59 + 48 + 5.40 = 217.99 kWh a day; / 24 = 9.083; 108 / 9.083 = 11.89 h.
        # Worst start, every load's hours from the outage: 16.989 kW for 2 h = 33.978 kWh; then 14.287 kW (the pump
        # off): (108 - 33.978) / 14.287 = 5.181 h more, 7.18 h.
        self.assertEqual(step(r, "Runtime if the outage starts as the loads come on together").result, "7.2 h")
        self.assertEqual(r.answer["runtime"], "About 11.9 h at the hours you gave; 6.4 h with every load running at "
                                              "once; 7.2 h if the outage starts as the loads come on together. No "
                                              "solar recharge counted.")

    def test_02_surge_too_small_fails(self):
        r = run(surge_kva=40)   # 46.01 over 40 at both ends
        self.assertEqual(state(r, "Start Walk-in cooler with the others running"), "fail")
        self.assertIn("Start Walk-in cooler with the others running", r.answer["FAILED"])

    def test_03_lithium_total_half_charged_round_trip(self):
        # 60 x 0.80 = 48; x 0.50 = 24 (percent of usable). Percent of total: 60 x (50 - 20) percent = 18, the smaller.
        # 18 x sqrt(0.90) = 17.08 kWh; / 3 kW = 5.69 h.
        job = {"battery_kwh": 60, "chemistry": "lithium", "charge_at_outage_percent": 50,
               "round_trip_efficiency_percent": 90, "inverter_kw": 7.6,
               "loads": [{"name": "Office", "running_kw": 3, "power_factor": 1}]}
        r = run(job)
        self.assertAlmostEqual(18 * math.sqrt(0.9), 17.076, places=3)
        self.assertEqual(step(r, "Energy delivered as AC").result, "17.08 kWh")
        self.assertEqual(state(r, "Charge at the outage"), "marginal")
        self.assertTrue(r.answer["runtime"].startswith("About 5.7 h"))

    def test_04_lead_acid_in_amp_hours(self):
        # 400 x 48 / 1000 = 19.2; x 0.50 = 9.6; x 0.90 = 8.64; / 1.2 = 7.2 h.
        job = {"battery_amp_hours": 400, "battery_volts": 48, "chemistry": "lead acid",
               "charge_at_outage_percent": 100, "inverter_kva": 6,
               "loads": [{"name": "Gate and lights", "running_kw": 1.2, "power_factor": 1}]}
        r = run(job)
        self.assertEqual(step(r, "Energy delivered as AC").result, "8.64 kWh")
        self.assertTrue(r.answer["runtime"].startswith("About 7.2 h"))

    def test_05_power_typed_as_energy_is_refused(self):
        with self.assertRaisesRegex(ValueError, "which is power"):
            run(battery_kwh="10 kW")
        with self.assertRaisesRegex(ValueError, "under 15 minutes"):
            run(battery_kwh=5, inverter_kva=30)   # 5 / 30 = 0.17 h

    def test_06_power_factor_not_given_is_marginal(self):
        # heavy 9 / 0.8 = 11.25 over 10; light 9 under.
        job = {"battery_kwh": 40, "kwh_basis": "usable", "charge_at_outage_percent": 100, "inverter_kva": 10,
               "loads": [{"name": "Shop", "running_kw": 9}]}
        r = run(job)
        self.assertEqual(state(r, "Inverter carries the running load"), "marginal")
        # The answer line shows the check's 11.25, not 11.2.
        self.assertEqual(r.answer["running load"], "11.25 kVA of 10 kVA continuous")
        self.assertIn("11.25 kVA at the heavy end", next(c.detail for c in r.checks
                                                         if c.name == "Inverter carries the running load"))

    def test_07_no_surge_rating_is_marginal(self):
        # 240 x 10 / 1000 = 2.4 kVA; 240 x 60 / 1000 = 14.4 kVA; + 3 = 17.4 over 10.
        job = {"battery_kwh": 20, "kwh_basis": "usable", "charge_at_outage_percent": 100, "inverter_kva": 10,
               "backup_volts": 240, "backup_phase": 1,
               "loads": [{"name": "Well pump", "amps": 10, "motor": "yes", "lra": 60},
                         {"name": "Lights", "running_kva": 3, "power_factor": 1}]}
        r = run(job)
        self.assertEqual(state(r, "Start Well pump with the others running"), "marginal")

    def test_08_soft_starter(self):
        # 1.732 x 480 x 40 = 33.26 kVA; LRA 240: 199.5 kVA. Across the line: 219.5 over 150, FAIL.
        # Soft starter 300 percent: 99.77 + 20 = 119.8 over 100 continuous, within 150 surge: MARGINAL.
        job = {"battery_kwh": 400, "kwh_basis": "usable", "charge_at_outage_percent": 100, "inverter_kva": 100,
               "surge_kva": 150, "surge_seconds": 10, "backup_volts": 480, "backup_phase": 3,
               "loads": [{"name": "Lift pump", "amps": 40, "motor": "yes", "lra": 240},
                         {"name": "Controls", "running_kva": 20, "power_factor": 1}]}
        self.assertEqual(state(run(job), "Start Lift pump with the others running"), "fail")
        job["loads"][0].update(starts="soft starter", soft_start_percent=300)
        r = run(job)
        self.assertEqual(state(r, "Start Lift pump with the others running"), "marginal")
        self.assertEqual(step(r, "Lift pump starting with the others running").result, "119.8 kVA")

    def test_12_charge_read_two_ways(self):
        # 80 x 60 percent = 48 (usable); 100 x (60 - 20) percent = 40 (total), x 0.9 = 36; 36 / 2 = 18 h.
        job = {"battery_kwh": 100, "chemistry": "lithium", "charge_at_outage_percent": 60, "inverter_kva": 10,
               "loads": [{"name": "Office", "running_kw": 2, "power_factor": 1}]}
        r = run(job)
        self.assertEqual(state(r, "Charge at the outage"), "marginal")
        self.assertTrue(r.answer["runtime"].startswith("About 18 h"))
        # Lead acid, 50 percent usable, 50 percent charged: 25 kWh one way, 0 the other.
        job.update(chemistry="lead acid", charge_at_outage_percent=50)
        self.assertEqual(run(job).answer["energy"].split(" kWh")[0], "0")
        # Full: both readings agree, no MARGINAL.
        job.update(charge_at_outage_percent=100)
        self.assertNotIn("MARGINAL", run(job).answer)

    def test_09_target(self):
        # heavy 11.89 h; light: pump at 2.702 x 0.8 = 2.162 kW, 216.9 kWh a day, 11.95 h: both short of 12.
        self.assertEqual(state(run(target_hours=12), "Runtime meets the target"), "fail")
        # 6 h: 16.989 x 2 + 14.287 x 4 = 91.13 kWh, under 108, even with every load's hours from the outage: PASS.
        self.assertEqual(state(run(target_hours=6), "Runtime meets the target"), "pass")
        # 8 h: 11.9 h on an average day, but 16.989 x 2 + 14.287 x 6 = 119.70 kWh over 108 if the outage starts as
        # the loads come on together (7.18 h): MARGINAL, never a clean pass.
        r = run(target_hours=8)
        self.assertEqual(state(r, "Runtime meets the target"), "marginal")
        detail = next(c.detail for c in r.checks if c.name == "Runtime meets the target")
        self.assertIn("About 11.9 h on an average day", detail)
        self.assertIn("about 7.2 h if the outage starts as the loads come on together", detail)
        self.assertIn("Say which loads run together and when, or shed some from the backup panel.", detail)
        self.assertEqual(step(r, "Most the loads can draw in the target's hours").result,
                         "119.7 kWh against 108 kWh of AC")

    def test_target_holds_whatever_hour_the_outage_starts(self):
        # One 2 kW load, 12 h a day, 20 kWh usable, full, 100 percent efficient: 20 kWh of AC. An average day draws
        # 24 kWh, 1 kW: 20 h. Started as the load comes on: 2 kW for 10 h, empty at 10 h.
        job = {"battery_kwh": 20, "kwh_basis": "usable", "charge_at_outage_percent": 100,
               "discharge_efficiency_percent": 100, "inverter_kva": 5,
               "loads": [{"name": "Heater", "running_kw": 2, "power_factor": 1, "hours_per_day": 12}]}
        r = run(job, target_hours=10)
        self.assertEqual(step(r, "Runtime if the outage starts as the loads come on together").result, "10 h")
        # Exactly at the edge: 2 x 10 = 20 kWh against 20 kWh: PASS.
        self.assertEqual(state(r, "Runtime meets the target"), "pass")
        # Just past it: 2 x 10.01 = 20.02 over 20, though the average day's 20 h clears it: MARGINAL.
        self.assertEqual(state(run(job, target_hours=10.01), "Runtime meets the target"), "marginal")
        # Past the average day's 20 h at the light end too: FAIL.
        self.assertEqual(state(run(job, target_hours=21), "Runtime meets the target"), "fail")

    def test_target_over_a_day(self):
        # The same load on 50 kWh of AC: 24 kWh a day, 1 kW average, 50 h. Started as it comes on: two full days
        # (48 kWh) and then 2 kW for 1 h: empty at 49 h.
        job = {"battery_kwh": 50, "kwh_basis": "usable", "charge_at_outage_percent": 100,
               "discharge_efficiency_percent": 100, "inverter_kva": 5,
               "loads": [{"name": "Heater", "running_kw": 2, "power_factor": 1, "hours_per_day": 12}]}
        r = run(job, target_hours=49)
        self.assertEqual(step(r, "Runtime if the outage starts as the loads come on together").result, "49 h")
        # 49 h: 2 x (2 x 12 + min(12, 1)) = 50 kWh against 50: PASS.
        self.assertEqual(state(r, "Runtime meets the target"), "pass")
        # 49.5 h: 2 x (24 + 1.5) = 51 over 50, while the average day says 50 h: MARGINAL.
        self.assertEqual(state(run(job, target_hours=49.5), "Runtime meets the target"), "marginal")
        # Exactly two days of energy (48 kWh) runs out at 36 h, not 48: 24 kWh the first day, 24 more by noon.
        job["battery_kwh"] = 48
        self.assertEqual(step(run(job), "Runtime if the outage starts as the loads come on together").result, "36 h")

    def test_10_solar(self):
        # 217.99 - 120 = 97.99 kWh; / 24 = 4.083 kW; 108 / 4.083 = 26.4 h.
        r = run(solar_kwh_per_day=120)
        self.assertIn("with 120 kWh of solar a day, about 26.4 h", r.answer["runtime"])


class Lines(unittest.TestCase):
    JOB = {"battery_kwh": 60, "kwh_basis": "usable", "charge_at_outage_percent": 100, "inverter_kva": 30,
           "surge_kva": 45, "surge_seconds": 10, "backup_volts": 208, "backup_phase": 3,
           "loads": [{"name": "Compressor", "amps": 25, "phase": 1, "volts": 208, "motor": "yes", "lra": 150,
                      "power_factor": 0.85},
                     {"name": "Receptacles", "amps": 60, "phase": 1, "volts": 120, "power_factor": 1}]}

    def test_11_single_phase_loads_are_worked_line_by_line(self):
        # Per line: 30,000 / 360.27 = 83.3 A running, 45,000 / 360.27 = 124.9 A surge.
        # The kVA sum (31.2 + 7.2 = 38.4 against 45) would have passed the start.
        r = run(self.JOB)
        # Running: heavy 25 + 60 = 85 A (30.62 kVA) over 30; light 60 A (21.62 kVA): MARGINAL.
        self.assertEqual(state(r, "Inverter carries the running load"), "marginal")
        # Start: light 150 A (54.0 kVA) even with the receptacles on the third line, over 45: FAIL.
        self.assertEqual(state(r, "Start Compressor with the others running"), "fail")
        self.assertEqual(step(r, "Compressor starting with the others running").result, "75.7 kVA")   # 210 A

    def test_11_lines_given(self):
        job = copy.deepcopy(self.JOB)
        job["loads"][0]["line"] = "AB"
        job["loads"][1]["line"] = "C"
        r = run(job)
        self.assertEqual(state(r, "Inverter carries the running load"), "pass")          # 60 A on C
        self.assertEqual(state(r, "Start Compressor with the others running"), "fail")   # 150 A on A and B
        job["loads"][1]["line"] = "AB"
        with self.assertRaisesRegex(ValueError, "does not fit this load"):
            run(job)

    def test_split_phase_legs(self):
        # 120/240 V, 7.6 kVA: 31.7 A a leg. Two 120 V loads of 2.4 kVA (20 A) each: 4.8 kVA in all, under 7.6,
        # but both on one leg is 40 A (9.6 kVA as 240 V); spread, 20 A (4.8 kVA).
        job = {"battery_kwh": 20, "kwh_basis": "usable", "charge_at_outage_percent": 100, "inverter_kva": 7.6,
               "backup_volts": 240, "backup_phase": 1,
               "loads": [{"name": "Fridge", "running_kva": 2.4, "volts": 120, "phase": 1, "power_factor": 1},
                         {"name": "Lights", "running_kva": 2.4, "volts": 120, "phase": 1, "power_factor": 1}]}
        self.assertEqual(state(run(job), "Inverter carries the running load"), "marginal")


class Refusals(unittest.TestCase):
    def test_missing_charge(self):
        with self.assertRaisesRegex(ValueError, "charge_at_outage_percent"):
            run(charge_at_outage_percent=None)

    def test_percent_as_decimal(self):
        with self.assertRaisesRegex(ValueError, "in percent"):
            run(discharge_efficiency_percent=0.9)

    def test_lra_that_is_running_amps(self):
        job = copy.deepcopy(EXAMPLE)
        job["loads"][1]["lra"] = 15
        with self.assertRaisesRegex(ValueError, "running amps"):
            run(job)

    def test_motor_needs_starting_data(self):
        job = copy.deepcopy(EXAMPLE)
        del job["loads"][1]["lra"]
        with self.assertRaisesRegex(ValueError, "LRA"):
            run(job)

    def test_kw_over_kva(self):
        job = copy.deepcopy(EXAMPLE)
        job["loads"][0] = {"name": "Lights", "running_kw": 9, "running_kva": 8}
        with self.assertRaisesRegex(ValueError, "never be more than kVA"):
            run(job)

    def test_usable_with_depth_of_discharge(self):
        with self.assertRaisesRegex(ValueError, "already has the depth of discharge"):
            run(depth_of_discharge_percent=80)


class Picture(unittest.TestCase):
    def test_picture_carries_the_headline_number(self):
        r = run()
        self.assertTrue(r.figure_svg.startswith("<svg"))
        self.assertIn("11.9 h", r.figure_svg)
        self.assertIn("46 of 50 kVA", r.figure_svg)


class Edges(unittest.TestCase):
    def test_code_letter_range_both_ends(self):
        # A letter-only start is MARGINAL when the top of the range is over and the bottom is under.
        # 2 hp letter K: 17.98 top, 16.0 bottom. Others 15.57. Surge 33: top 33.55 over, bottom 31.57 under.
        r = run(surge_kva=33)
        self.assertEqual(state(r, "Start Sump pump with the others running"), "marginal")

    def test_more_information_never_lowers_the_start(self):
        job = copy.deepcopy(EXAMPLE)
        job["loads"][1]["locked_rotor_kva"] = 20   # under the LRA's 32.785: the larger is kept
        r = run(job)
        self.assertEqual(step(r, "Walk-in cooler: locked-rotor kVA").result, "32.8 kVA")

    def test_amps_with_no_phase_anywhere_is_refused(self):
        # 14 A at 480 V is 11.64 kVA three-phase but 6.72 kVA single-phase: with no phase, never guess the low one.
        job = {"battery_kwh": 100, "kwh_basis": "usable", "charge_at_outage_percent": 100, "inverter_kva": 10,
               "loads": [{"name": "Chiller", "amps": 14, "volts": 480, "power_factor": 0.9}]}
        with self.assertRaisesRegex(ValueError, "phase"):
            run(job)
        job["loads"][0] = {"name": "Chiller", "running_kva": 5, "volts": 480, "motor": "yes", "lra": 60}
        with self.assertRaisesRegex(ValueError, "phase"):
            run(job)

    def test_start_within_continuous_needs_no_surge_seconds(self):
        # 10 kVA start on a 30 kVA continuous inverter: the surge's seconds do not matter.
        job = {"battery_kwh": 100, "kwh_basis": "usable", "charge_at_outage_percent": 100, "inverter_kva": 30,
               "surge_kva": 40,
               "loads": [{"name": "Pump", "running_kva": 2, "power_factor": 0.8, "motor": "yes",
                          "locked_rotor_kva": 10}]}
        self.assertEqual(state(run(job), "Start Pump with the others running"), "pass")
        job["loads"][0]["locked_rotor_kva"] = 35   # over continuous, within the surge: the seconds matter
        self.assertEqual(state(run(job), "Start Pump with the others running"), "marginal")

    def test_target_marginal_from_the_charge_reading_names_it(self):
        # 48 kWh (of usable) or 40 kWh (of total): 21.6 h or 18 h against 20 h, every power factor given.
        job = {"battery_kwh": 100, "chemistry": "lithium", "charge_at_outage_percent": 60, "inverter_kva": 10,
               "target_hours": 20, "loads": [{"name": "Office", "running_kw": 2, "power_factor": 1}]}
        r = run(job)
        self.assertEqual(state(r, "Runtime meets the target"), "marginal")
        detail = next(c.detail for c in r.checks if c.name == "Runtime meets the target")
        self.assertNotIn(": .", detail)
        self.assertIn("charge", detail)

    def test_drive_start_marginal_does_not_ask_for_an_lra(self):
        # Drive: heavy 1.5 x 7.5 = 11.25 + 1 = 12.25 over 10 continuous; light 7.5 + 1 = 8.5 under.
        job = {"battery_kwh": 100, "kwh_basis": "usable", "charge_at_outage_percent": 100, "inverter_kva": 10,
               "surge_kva": 12, "surge_seconds": 10,
               "loads": [{"name": "Fan", "running_kva": 7.5, "power_factor": 0.9, "motor": "yes", "starts": "vfd"},
                         {"name": "Lights", "running_kw": 1, "power_factor": 1}]}
        r = run(job)
        self.assertEqual(state(r, "Start Fan with the others running"), "marginal")
        detail = next(c.detail for c in r.checks if c.name == "Start Fan with the others running")
        self.assertNotIn("code letter", detail)
        self.assertIn("drive", detail)

    def test_line_to_line_volts_with_no_phase_warns(self):
        # 208 V given on a 208 V three-phase side with no phase: taken as three-phase, so say so.
        job = {"battery_kwh": 100, "kwh_basis": "usable", "charge_at_outage_percent": 100, "inverter_kva": 10,
               "backup_volts": 208, "backup_phase": 3,
               "loads": [{"name": "Heater", "running_kw": 9, "power_factor": 1, "volts": 208}]}
        self.assertTrue(any("spread evenly" in w for w in run(job).warnings))

    def test_line_to_neutral_volts_with_no_phase_anywhere_are_single_phase(self):
        # 120 V and 277 V are never three-phase line to line (the engine refuses them as three-phase), so a row in
        # amps at those volts needs no phase: 6 A x 120 V = 0.72 kVA, 10 A x 277 V = 2.77 kVA. Only volts that could
        # be either (480 V above) are refused.
        job = {"battery_kwh": 100, "kwh_basis": "usable", "charge_at_outage_percent": 100, "inverter_kva": 10,
               "loads": [{"name": "Fridge", "amps": 6, "volts": 120},
                         {"name": "Lights", "amps": 10, "volts": 277}]}
        r = run(job)
        self.assertEqual(next(s.result for s in r.steps if s.label == "Running load on the inverter"),
                         "3.49 kVA of 10 kVA")
        self.assertTrue(any("single-phase" in w and "backup_volts" in w for w in r.warnings))
        job["loads"] = [{"name": "Compressor", "running_kva": 1, "volts": 120, "motor": "yes", "lra": 50}]
        self.assertEqual(next(s.result for s in run(job).steps if s.label == "Compressor: locked-rotor kVA"),
                         "6 kVA")


if __name__ == "__main__":
    unittest.main()
