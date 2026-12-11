"""A number printed beside a pass or fail line never rounds onto that line.

The Nov 30 review: the voltage drop worksheet showed 3.00% next to a FAIL when the drop was just over 3 percent.
The comparison was right; the printed figure hid why. These cases sit just over a line and check that every place
the worksheet prints the figure shows it on its true side. Run: python3 -m unittest discover -s tests"""
import re
import unittest

import ohmni_calc

VD = {"system": "3ph", "volts": 480, "amps": 200, "power_factor": 0.85, "material": "cu", "size": "3/0",
      "conduit": "steel", "target_percent": 3}


def _percents(text):
    return [float(x) for x in re.findall(r"(\d+(?:\.\d+)?)%", text)]


class LimitEdgeDisplay(unittest.TestCase):
    def test_voltage_drop_just_over_three_percent_never_reads_three(self):
        # 3/0 Cu in steel at 200 A, PF 0.85: 3 percent of 480 V is reached near 439.9 ft. At 440 ft the exact drop
        # is a hair over 3 percent: a FAIL, and the figure has to say so.
        r = ohmni_calc.run("voltage-drop", dict(VD, length_ft=440))
        self.assertEqual(r.answer["meets target"], "no")
        drop = _percents(r.answer["voltage drop"])[0]
        self.assertGreater(drop, 3.0, r.answer["voltage drop"])
        step = next(s for s in r.steps if s.label == "Percent drop")
        self.assertGreater(_percents(step.result)[0], 3.0, step.result)
        failed = [c for c in r.checks if not c.passed]
        self.assertTrue(failed)
        self.assertGreater(_percents(failed[0].name)[0], 3.0, failed[0].name)
        self.assertNotIn("3.00%", r.worksheet())
        self.assertNotIn("3.00%", r.figure_svg)

    def test_voltage_drop_far_from_the_line_keeps_two_decimals(self):
        r = ohmni_calc.run("voltage-drop", dict(VD, length_ft=250))
        self.assertRegex(r.answer["voltage drop"], r"\(\d\.\d\d%\)")

    def test_voltage_drop_just_over_chicagos_limit(self):
        # Chicago holds a feeder to its own percent; the Chicago check prints the drop on its true side too.
        r = ohmni_calc.run("voltage-drop", dict(VD, length_ft=440, jurisdiction="Chicago"))
        chi = [c for c in r.checks if c.name == "Chicago voltage drop limit"]
        self.assertTrue(chi)
        self.assertFalse(chi[0].passed)
        self.assertGreater(_percents(chi[0].detail)[0], 3.0, chi[0].detail)

    def test_continuous_load_just_over_the_circuit(self):
        # 16.004 A continuous x 1.25 = 20.005 A on a 20 A circuit: over, and it must not read 20.0 A.
        r = ohmni_calc.run("continuous-load", {"continuous_amps": 16.004, "noncontinuous_amps": 0,
                                                "circuit_amps": 20, "material": "cu", "wiring_method": "raceway",
                                                "feeds": "more than one outlet"})
        self.assertFalse(r.checks[0].passed)
        sized = float(r.answer["sized load"].split()[0])
        self.assertGreater(sized, 20.0, r.answer["sized load"])
        self.assertNotIn("20.0 A sized", r.checks[0].name)

    def test_power_readings_just_outside_the_rounding_tolerance(self):
        # 100 V x 100 A = 10 kVA against 10.204 kVA given: 2.04 percent apart, outside the 2 percent tolerance.
        r = ohmni_calc.run("power", {"phase": 1, "volts": 100, "amps": 100, "kva": 10.204})
        marg = [c for c in r.checks if "MARGINAL" in c.detail]
        self.assertTrue(marg)
        self.assertGreater(_percents(marg[0].detail)[0], 2.0, marg[0].detail)


if __name__ == "__main__":
    unittest.main()
