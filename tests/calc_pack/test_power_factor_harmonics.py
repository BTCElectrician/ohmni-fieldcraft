"""Hand-checked cases for power factor and harmonics. Run: python3 -m unittest discover -s tests"""
import unittest

import ohmni_calc

PF = {"tool": "correction", "kw": 100, "pf_existing": 0.75, "pf_target": 0.95, "volts": 480, "phase": 3,
      "nonlinear_share": "no", "bank_connects_at": "bus"}
FULL = [{"order": 3, "percent": 30}, {"order": 5, "percent": 20}, {"order": 7, "percent": 10},
        {"order": 9, "percent": 5}, {"order": 11, "percent": 0}, {"order": 13, "percent": 0},
        {"order": 15, "percent": 0}]
HARM = {"tool": "harmonics", "phase_amps": 100, "neutral_ampacity_amps": 115, "nonlinear_share": "yes",
        "thd_measured_percent": 37.7, "harmonics": FULL}


def run(d):
    return ohmni_calc.run("power-factor-harmonics", d)


def zeros(*given):
    """A full 3rd through 15th spectrum: the given orders, zero for the rest."""
    g = dict(given)
    return [{"order": o, "percent": g.get(o, 0)} for o in (3, 5, 7, 9, 11, 13, 15)]


class PowerFactorHarmonics(unittest.TestCase):
    def test_100_kw_from_75_to_95(self):
        r = run(PF)
        # tan(arccos 0.75) = 0.6614 / 0.75 = 0.8819. tan(arccos 0.95) = 0.3122 / 0.95 = 0.3287.
        # kVAR = 100 x (0.8819 - 0.3287) = 55.3
        self.assertEqual(r.answer["capacitor"], "55.3 kVAR delivered to reach PF 0.95")
        # Before: 100 / 0.75 = 133.33 kVA, 133,333 / (480 x 1.732) = 160.4 A
        # At the target: 100 / 0.95 = 105.26 kVA, 105,263 / (480 x 1.732) = 126.6 A
        self.assertEqual(r.answer["current"], "160.4 A before, 126.6 A at the target PF 0.95")
        # Capacitor current: 55,323 / (480 x 1.732) = 66.5 A. Wire at 135%: 66.5 x 1.35 = 89.8 A
        self.assertTrue(r.answer["capacitor wire"].startswith("at least 89.8 A ampacity"))
        self.assertIn("the computed kVAR", r.answer["capacitor wire"])
        self.assertIn("Checked against the printed 2023 NEC on 2026-12-10: capacitor_conductor_percent", r.worksheet())
        self.assertTrue(any(s.label == "Power factor taken as lagging" for s in r.steps))

    def test_small_bank_misses_and_big_bank_leads(self):
        # 40 kVAR bank: 88.19 - 40 = 48.19 kVAR left. PF = 100 / sqrt(100^2 + 48.19^2) = 100 / 111.0 = 0.901 < 0.95
        r = run(dict(PF, bank_kvar=40, bank_rated_volts=480))
        self.assertIn("PF 0.901 lagging", r.answer["with your bank"])
        self.assertEqual(r.checks[1].state, "fail")
        # 100 kVAR bank: 88.19 - 100 = -11.8, leading. Fails.
        r = run(dict(PF, bank_kvar=100, bank_rated_volts=480))
        self.assertEqual(r.checks[1].state, "fail")
        self.assertIn("leading", r.answer["power factor"])

    def test_missing_inputs_ask(self):
        for k in ("pf_target", "tool", "nonlinear_share", "bank_connects_at"):
            with self.assertRaises(ValueError):
                run({kk: v for kk, v in PF.items() if kk != k})
        with self.assertRaises(ValueError):
            run({"tool": "harmonics"})
        with self.assertRaises(ValueError):
            run({k: v for k, v in HARM.items() if k != "nonlinear_share"})
        # A bank with no rated voltage asks for it.
        with self.assertRaises(ValueError) as cm:
            run(dict(PF, bank_kvar=60))
        self.assertIn("bank_rated_volts", str(cm.exception))

    def test_pictures_have_the_headline(self):
        r = run(PF)
        self.assertTrue(r.figure_svg.startswith("<svg"))
        self.assertIn("55.3", r.figure_svg)
        h = run(HARM)
        self.assertTrue(h.figure_svg.startswith("<svg"))
        self.assertIn("37.7", h.figure_svg)

    def test_harmonics_hand_case(self):
        r = run(dict(HARM, transformer_k=4))
        # THD = sqrt(30^2 + 20^2 + 10^2 + 5^2) / 100 = sqrt(1425) / 100 = 37.7%
        self.assertEqual(r.answer["THD"], "37.7%")
        # K top = 1x1 + 0.09x9 + 0.04x25 + 0.01x49 + 0.0025x81 = 1 + 0.81 + 1.0 + 0.49 + 0.2025 = 3.5025
        # K bottom = 1 + 0.09 + 0.04 + 0.01 + 0.0025 = 1.1425.  K = 3.5025 / 1.1425 = 3.07
        self.assertEqual(r.answer["K-factor"], "3.07")
        # Fundamental = 100 / sqrt(1.1425) = 93.56 A. Neutral = 3 x sqrt(0.09 + 0.0025) x 93.56
        #             = 3 x 0.3041 x 93.56 = 85.4 A, under the 115 A neutral ampacity
        self.assertEqual(r.answer["neutral"], "85.4 A on a 100 A phase")
        self.assertTrue(all(c.state == "pass" for c in r.checks))
        # K 3.07 -> smallest common rating at or above it: K-4
        self.assertEqual(r.answer["K-rated transformer"], "K-4 or higher")

    def test_heavy_third_overloads_a_small_neutral(self):
        # 3rd at 60%: fundamental = 100 / sqrt(1.36) = 85.75 A. Neutral = 3 x 0.60 x 85.75 = 154.3 A > 150 A ampacity.
        r = run(dict(HARM, harmonics=zeros((3, 60)), neutral_ampacity_amps=150, thd_measured_percent=60))
        self.assertEqual(r.answer["neutral"], "154.3 A on a 100 A phase")
        self.assertEqual(r.checks[0].state, "fail")
        self.assertIn("FAIL", r.figure_svg)

    def test_wire_is_sized_to_the_bank_he_names(self):
        # 75 kVAR 480 V bank at 480 V three-phase: 75,000 / (480 x 1.732) = 75,000 / 831.4 = 90.2 A.
        # Wire at 135%: 90.2 x 1.35 = 121.8 A. It used to size to the computed 55.3 kVAR: 89.8 A.
        r = run(dict(PF, bank_kvar=75, bank_rated_volts=480))
        self.assertTrue(r.answer["capacitor wire"].startswith("at least 121.8 A ampacity"))
        self.assertIn("the 75 kVAR 480 V bank you named", r.answer["capacitor wire"])
        self.assertTrue(any(s.label == "Bank rated current, at its rated voltage" and s.result == "90.2 A"
                            for s in r.steps))
        # The kVAR the target needs still shows, labeled as the target: 55.3.
        self.assertIn("needs 55.3 kVAR", r.answer["target"])
        # "75 kVAR" with its unit reads.
        self.assertEqual(run(dict(PF, bank_kvar="75 kVAR", bank_rated_volts=480)).answer["capacitor wire"],
                         r.answer["capacitor wire"])

    def test_percent_power_factor_and_line_to_neutral_volts_are_refused(self):
        with self.assertRaises(ValueError) as cm:
            run(dict(PF, pf_existing=75))
        self.assertIn("0.75", str(cm.exception))
        for bad in (dict(PF, volts=277), dict(PF, volts=120), dict(PF, phase=2), dict(PF, kw=100000),
                    dict(PF, pf_existing=0.05), dict(PF, bank_kvar=0, bank_rated_volts=480)):
            with self.assertRaises(ValueError):
                run(bad)
        # 277 single-phase is real: 100 kW at 0.75 is 133.33 kVA, 133,333 / 277 = 481.3 A.
        r = run(dict(PF, volts=277, phase=1))
        self.assertTrue(r.answer["current"].startswith("481.3 A before"))

    def test_ordinal_orders_read_and_duplicates_ask(self):
        # "3rd", "5th", "7th", "9th" read as 3, 5, 7, 9: same 37.7% as the hand case. "30%" reads as 30.
        words = dict(HARM, harmonics=[{"order": "3rd", "percent": "30%"}, {"order": "5th", "percent": 20},
                                      {"order": "7th", "percent": 10}, {"order": "9th", "percent": 5}]
                     + FULL[4:])
        self.assertEqual(run(words).answer["THD"], "37.7%")
        for bad in ([{"order": 3, "percent": 30}, {"order": "3rd", "percent": 20}],
                    [{"order": "third", "percent": 30}], [{"order": 0, "percent": 30}],
                    [{"order": 3, "percent": 500}], "3rd 30%"):
            with self.assertRaises(ValueError):
                run(dict(HARM, harmonics=bad))

    # ---- outside review by GPT-6 Astra, 2026-11-20: one test per finding

    def test_astra_1_rated_volts_drives_and_leading(self):
        base = {"tool": "correction", "kw": 100, "pf_existing": 0.8, "pf_target": 0.95, "volts": 480, "phase": 3,
                "bank_kvar": 60, "bank_connects_at": "bus"}
        # (a) 60 kVAR at 600 V on 480 V: 60 x (480 / 600)^2 = 60 x 0.64 = 38.4 kVAR delivered.
        # tan(arccos 0.8) = 0.75, so 75 kVAR now. 75 - 38.4 = 36.6. PF = 100 / sqrt(100^2 + 36.6^2) = 100 / 106.49
        # = 0.939, under 0.95: FAIL. It used to PASS at 0.989 on the nameplate 60 kVAR.
        r = run(dict(base, bank_rated_volts=600, nonlinear_share="no"))
        self.assertIn("38.4 kVAR delivered", r.answer["with your bank"])
        self.assertIn("PF 0.939", r.answer["with your bank"])
        self.assertEqual([c.state for c in r.checks], ["pass", "fail"])
        # A 240 V bank on 480 V runs at 200% of rating: FAIL every way.
        self.assertEqual(run(dict(base, bank_rated_volts=240, nonlinear_share="no")).checks[0].state, "fail")
        # (b) Drives on the bus: 60 kVAR at 480 V reaches 0.989 on the arithmetic, but MARGINAL, and the
        # answer leads with the power quality reading.
        r = run(dict(base, bank_rated_volts=480, nonlinear_share="yes"))
        self.assertEqual([c.state for c in r.checks], ["pass", "marginal", "marginal"])
        self.assertEqual(list(r.answer)[0], "MARGINAL")
        self.assertTrue(r.answer["MARGINAL"].startswith("Get a power quality reading of displacement power factor"))
        self.assertNotIn("PASS  bank reaches", r.figure_svg)
        # (c) "lagging" reads; "leading" is refused with the reason.
        self.assertIn("0.989", run(dict(base, bank_rated_volts=480, nonlinear_share="no",
                                        pf_existing="0.8 lagging")).answer["with your bank"])
        with self.assertRaises(ValueError) as cm:
            run(dict(base, bank_rated_volts=480, nonlinear_share="no", pf_existing="0.8 leading"))
        self.assertIn("lagging power factor only", str(cm.exception))

    def test_astra_2_motor_circuit_wire_floor(self):
        # 10 kVAR 480 V bank: 10,000 / 831.4 = 12.0 A rated, x 1.35 = 16.2 A.
        # On a motor whose wires carry 100 A: 100 / 3 = 33.3 A, which governs.
        d = {"tool": "correction", "kw": 30, "pf_existing": 0.9, "pf_target": 0.95, "volts": 480, "phase": 3,
             "bank_kvar": 10, "bank_rated_volts": 480, "nonlinear_share": "no", "bank_connects_at": "motor",
             "motor_wire_ampacity_amps": 100}
        self.assertTrue(run(d).answer["capacitor wire"].startswith("at least 33.3 A ampacity: one third"))
        with self.assertRaises(ValueError):   # at a motor, the motor wire ampacity is a must-have
            run({k: v for k, v in d.items() if k != "motor_wire_ampacity_amps"})
        with self.assertRaises(ValueError):   # a word it cannot place is refused
            run(dict(d, bank_connects_at="over there"))
        # The MCC bus is the bus: 16.2 A. (A bare "MCC" could be the bus or a motor's bucket, so it is asked.)
        r = run(dict({k: v for k, v in d.items() if k != "motor_wire_ampacity_amps"}, bank_connects_at="MCC bus"))
        self.assertTrue(r.answer["capacitor wire"].startswith("at least 16.2 A"))

    def test_astra_3_neutral_against_its_own_ampacity(self):
        # 3rd at 60%: neutral 154.3 A (hand case above). A 200 A neutral carries it: PASS, not FAIL for being
        # over the 100 A phase.
        r = run(dict(HARM, harmonics=zeros((3, 60)), neutral_ampacity_amps=200, thd_measured_percent=60))
        self.assertEqual(r.checks[0].state, "pass")
        # No neutral ampacity: MARGINAL asking for it, never FAIL, and never PASS for being under the phase.
        for h in (zeros((3, 60)), zeros((3, 10))):
            r = run({k: v for k, v in dict(HARM, harmonics=h).items()
                     if k not in ("neutral_ampacity_amps", "thd_measured_percent")})
            neut = [c for c in r.checks if c.name.startswith("Neutral")][0]
            self.assertEqual(neut.state, "marginal")
            self.assertIn("usable ampacity", neut.detail)

    def test_astra_4_holes_in_the_spectrum(self):
        # Only the 5th at 10%: K = (1 + 0.01 x 25) / 1.01 = 1.24, neutral 0 A, but the 3rd, 7th, 9th, 11th,
        # 13th and 15th were never read. MARGINAL naming them, and no K or neutral verdict rests on them.
        r = run({"tool": "harmonics", "phase_amps": 100, "transformer_k": 4, "neutral_ampacity_amps": 100,
                 "nonlinear_share": "yes", "harmonics": [{"order": 5, "percent": 10}]})
        # (No meter THD either, so the orders above the 15th add their own MARGINAL.)
        self.assertEqual([c.state for c in r.checks], ["marginal", "marginal", "marginal", "marginal"])
        self.assertIn("3rd, 7th, 9th, 11th, 13th and 15th", r.checks[0].name)
        self.assertTrue(r.answer["MARGINAL"].startswith("Read the 3rd, 7th"))
        self.assertIn("?", r.figure_svg)
        self.assertNotIn("PASS", r.figure_svg)
        # With every order read (zeros are readings): 1.24, 0 A neutral, both PASS.
        r = run({"tool": "harmonics", "phase_amps": 100, "transformer_k": 4, "neutral_ampacity_amps": 100,
                 "nonlinear_share": "yes", "thd_measured_percent": 10, "harmonics": zeros((5, 10))})
        self.assertEqual(r.answer["K-factor"], "1.24")
        self.assertTrue(all(c.state == "pass" for c in r.checks))

    def test_astra_5_fundamental_must_be_100(self):
        with self.assertRaises(ValueError) as cm:
            run(dict(HARM, harmonics=[{"order": 1, "percent": 300}] + zeros((9, 30))))
        self.assertIn("100 by definition", str(cm.exception))
        # Given as 100 it reads. 9th at 30%: K = (1 + 0.09 x 81) / 1.09 = 8.29 / 1.09 = 7.61.
        r = run(dict(HARM, harmonics=[{"order": 1, "percent": "100%"}] + zeros((9, 30)), thd_measured_percent=30))
        self.assertEqual(r.answer["K-factor"], "7.61")

    def test_astra_6_neutral_counting_follows_the_load(self):
        # 3rd at 10%: neutral = 3 x 0.10 x 100 / sqrt(1.01) = 29.9 A. The half-the-phase trigger is gone;
        # the counting words follow the nonlinear answer.
        r = run(dict(HARM, harmonics=zeros((3, 10)), thd_measured_percent=10))
        self.assertEqual(r.answer["neutral"], "29.9 A on a 100 A phase")
        self.assertTrue(any("current-carrying conductor when you derate" in w for w in r.warnings))
        r = run(dict(HARM, harmonics=zeros((3, 10)), nonlinear_share="no"))
        self.assertTrue(any("does not make the neutral count" in w for w in r.warnings))

    def test_astra_7_headline_is_the_bank_he_has(self):
        # 20 kVAR bank on 100 kW at 0.75: 88.19 - 20 = 68.19 kVAR. kVA = sqrt(100^2 + 68.19^2) = 121.04.
        # 121,040 / 831.4 = 145.6 A, not the 126.6 A the target would give.
        r = run(dict(PF, bank_kvar=20, bank_rated_volts=480))
        self.assertEqual(r.answer["current"], "160.4 A before, 145.6 A with your bank")
        self.assertEqual(r.answer["target"], "PF 0.95 needs 55.3 kVAR delivered, which would give 126.6 A")
        self.assertIn("145.6 A", r.figure_svg)
        self.assertIn("Target: 55.3 kVAR", r.figure_svg)
        self.assertIn("FAIL  bank misses target", r.figure_svg)

    def test_astra_8_low_readings_and_no_confirm_flag(self):
        # "0.4%" is 0.4 percent: THD 0.4%.
        r = run(dict(HARM, harmonics=zeros((3, "0.4%")), thd_measured_percent="0.4%"))
        self.assertEqual(r.answer["THD"], "0.4%")
        # A bare 0.4 is refused with both readings: 0.40% or 40.0%.
        with self.assertRaises(ValueError) as cm:
            run(dict(HARM, harmonics=zeros((3, 0.4))))
        self.assertIn("0.40%", str(cm.exception))
        self.assertIn("40.0%", str(cm.exception))
        # A bare 0.5 among real percents is a percent: 3rd 30, 15th 0.5.
        self.assertIn("THD", run(dict(HARM, harmonics=zeros((3, 30), (15, 0.5)), thd_measured_percent=30)).answer)
        # The old confirm flag is gone: it is an unread input now.
        with self.assertRaises(ValueError):
            run(dict(HARM, harmonics_confirmed="yes"))

    def test_astra_9_unity_is_not_leading(self):
        # 120 kW at 0.8: 120 x 0.75 = 90 kVAR. A 90 kVAR bank leaves 0 (a -2.8e-14 crumb in floating point).
        r = run({"tool": "correction", "kw": 120, "pf_existing": 0.8, "pf_target": 1, "volts": 480, "phase": 3,
                 "bank_kvar": 90, "bank_rated_volts": 480, "nonlinear_share": "no", "bank_connects_at": "bus"})
        self.assertEqual([c.state for c in r.checks], ["pass", "pass"])
        self.assertIn("PF 1.000 lagging", r.answer["with your bank"])

    # ---- confirming read by GPT-6 Astra, 2026-11-20

    def test_astra_confirm_1_orders_above_the_15th_are_bounded(self):
        h = zeros((5, 20), (7, 12), (11, 8), (13, 6))
        base = {"tool": "harmonics", "nonlinear_share": "yes", "transformer_k": 4, "harmonics": h}
        # Listed: top = 1 + 0.04 x 25 + 0.0144 x 49 + 0.0064 x 121 + 0.0036 x 169 = 4.0884,
        # bottom = 1.0644, K = 3.84. With no meter THD nothing bounds the 17th and up: MARGINAL, never PASS.
        r = run(base)
        self.assertEqual([c.state for c in r.checks], ["marginal", "marginal"])
        self.assertTrue(r.answer["MARGINAL"].startswith("Give the total current THD the meter displays"))
        # Meter THD 25.4: listed squares 400 + 144 + 64 + 36 = 644. Remainder = sqrt(645.16 - 644) = 1.08%,
        # r^2 = 0.000116. At the 50th: (4.0884 + 0.000116 x 2500) / 1.0645 = 4.11 > 4, and at the 2nd it is
        # 3.84 < 4: MARGINAL.
        self.assertEqual(run(dict(base, thd_measured_percent=25.4)).checks[0].state, "marginal")
        # Same meter reading to the 25th only: (4.0884 + 0.000116 x 625) / 1.0645 = 3.91 <= 4: PASS.
        r = run(dict(base, thd_measured_percent=25.4, meter_highest_order=25))
        self.assertEqual([c.state for c in r.checks], ["pass"])
        # Astra's 17th at 5% read: top 4.0884 + 0.0025 x 289 = 4.8109, bottom 1.0669, K = 4.51. Meter 25.9:
        # remainder sqrt(670.81 - 669) = 1.35%. Even at the 2nd, (4.8109 + 0.000181 x 4) / 1.0671 = 4.51 > 4: FAIL.
        r = run(dict(base, harmonics=h + [{"order": 17, "percent": 5}], thd_measured_percent=25.9))
        self.assertEqual([c.state for c in r.checks], ["fail"])
        self.assertTrue(r.answer["K-factor"].startswith("4.51 from the orders listed"))
        # A meter total under the listed orders (25.38%) is refused with both numbers.
        with self.assertRaises(ValueError) as cm:
            run(dict(base, thd_measured_percent=20))
        self.assertIn("25.38%", str(cm.exception))
        # Neutral heavy end: 3rd 30 on 100 A, meter 31.6. Remainder sqrt(998.56 - 900) = 9.93%, r^2 = 0.00986.
        # Fundamental 100 / sqrt(1.09 + 0.00986) = 95.35 A. Listed: 3 x 0.30 x 95.35 = 85.8 A. Heavy:
        # 3 x sqrt(0.09 + 0.00986) x 95.35 = 3 x 0.3160 x 95.35 = 90.4 A. A 88 A neutral sits between: MARGINAL.
        n = {"tool": "harmonics", "nonlinear_share": "yes", "phase_amps": 100, "neutral_ampacity_amps": 88,
             "thd_measured_percent": 31.6, "harmonics": zeros((3, 30))}
        r = run(n)
        self.assertEqual(r.answer["neutral"], "up to 90.4 A on a 100 A phase (85.8 A from the orders listed)")
        self.assertEqual(r.checks[0].state, "marginal")
        self.assertEqual(run(dict(n, neutral_ampacity_amps=95)).checks[0].state, "pass")
        self.assertEqual(run(dict(n, neutral_ampacity_amps=80)).checks[0].state, "fail")

    def test_astra_confirm_2_connection_words(self):
        # 10 kVAR 480 V bank: 12.0 A rated, x 1.35 = 16.2 A. Motor wires 100 A: 100 / 3 = 33.3 A governs.
        d = {"tool": "correction", "kw": 30, "pf_existing": 0.9, "pf_target": 0.95, "volts": 480, "phase": 3,
             "bank_kvar": 10, "bank_rated_volts": 480, "nonlinear_share": "no"}
        for w in ("load side of MCC motor starter", "MCC bucket", "load side of the overloads", "at the motor",
                  "motor terminals", "motor disconnect"):
            with self.assertRaises(ValueError) as cm:
                run(dict(d, bank_connects_at=w))
            self.assertIn("motor_wire_ampacity_amps", str(cm.exception))
            r = run(dict(d, bank_connects_at=w, motor_wire_ampacity_amps=100))
            self.assertTrue(r.answer["capacitor wire"].startswith("at least 33.3 A"), w)
        for w in ("bus", "switchboard", "panel bus", "main", "feeder", "MCC bus"):
            self.assertTrue(run(dict(d, bank_connects_at=w)).answer["capacitor wire"].startswith("at least 16.2 A"))
        # A motor ampacity given with bus words only raises the wire; it is never refused.
        self.assertTrue(run(dict(d, bank_connects_at="bus", motor_wire_ampacity_amps=100))
                        .answer["capacitor wire"].startswith("at least 33.3 A"))
        for w in ("MCC", "over there"):
            with self.assertRaises(ValueError):
                run(dict(d, bank_connects_at=w))

    def test_astra_short_check_neutral_multiplier_carries_the_remainder(self):
        # No phase amps. 5th 20%, meter 30% to the 25th: remainder sqrt(900 - 400) = 22.36%, r^2 = 0.05.
        # Heavy end, all of it triplen: 3 x sqrt(0 + 0.05) = 3 x 0.2236 = 0.671 x fundamental, not 0.00.
        r = run({"tool": "harmonics", "nonlinear_share": "yes", "transformer_k": 40, "thd_measured_percent": 30,
                 "meter_highest_order": 25, "harmonics": zeros((5, 20))})
        self.assertEqual(r.answer["neutral"], "up to 0.671 x fundamental (0.000 from the orders listed)")
        self.assertIn("Neutral up to 0.67", r.figure_svg)


if __name__ == "__main__":
    unittest.main()
