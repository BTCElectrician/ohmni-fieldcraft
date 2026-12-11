"""Section numbers a worksheet prints, by edition (fresh-eyes review, 2026-12-10).

The calculators write citations in 2017 numbering and nec2023.cite() rewrites them on a 2023 run. These are the
numbers that slipped through: 2023 made 430.52(C)(1)'s Exception No. 1 and No. 2 its list items (a) and (b), and
split 210.63 into (A) for heating, air-conditioning and refrigeration equipment and (B) for other equipment.
"""
import unittest

import ohmni_calc
from ohmni_calc import nec2023

MOTOR = {"volts": 460, "phase": 3, "motor_type": "squirrel cage", "material": "cu", "hp": 25,
         "nameplate_fla": 32, "service_factor": 1.15, "low_speed_or_high_torque": "no", "design_letter": "B",
         "terminals_marked_75c": "yes"}
FEEDER = {"volts": 460, "phase": 3, "material": "cu", "feeder_device": "breaker",
          "motors": [{"hp": 2, "motor_type": "squirrel cage", "branch_device": "inverse-time breaker"}]}
HVAC = {"volts": 480, "phase": 3, "material": "cu", "mca": 28.5, "mocp": 45, "mocp_marking": "max fuse",
        "terminals_marked_75c": "yes"}


def editions(name, inputs):
    """The worksheet on the default (2023) run and on a 2017 run."""
    return (ohmni_calc.run(name, inputs).worksheet(),
            ohmni_calc.run(name, dict(inputs, nec_edition=2017)).worksheet())


class WorksheetsPrintTheirEdition(unittest.TestCase):
    def test_motor_circuit_next_size_up_step(self):
        ws23, ws17 = editions("motor-circuit", MOTOR)
        self.assertIn("next standard size up allowed (believed to match 430.52(C)(1)(a))", ws23)
        self.assertNotIn("Exception 1", ws23)
        self.assertIn("next standard size up allowed (believed to match 430.52(C)(1) Exception 1)", ws17)

    def test_motor_circuit_will_not_start_check(self):
        # 100 A breaker on a 34 A table current: over the 90 A maximum, under the 136 A starting ceiling.
        ws23, ws17 = editions("motor-circuit", dict(MOTOR, breaker_amps=100))
        self.assertIn("will not start on the 90 A device (believed to match 430.52(C)(1)(b))", ws23)
        self.assertNotIn("Exception 2", ws23)
        self.assertIn("will not start on the 90 A device (believed to match 430.52(C)(1) Exception 2)", ws17)

    def test_motor_feeder_branch_value_step(self):
        ws23, ws17 = editions("motor-feeder", FEEDER)
        self.assertIn("the Table 430.52(C)(1) percent with the next standard size up (430.52(C)(1)(a))", ws23)
        self.assertNotIn("Exception No. 1", ws23)
        self.assertIn("the Table 430.52 percent with the next standard size up (430.52(C)(1) Exception No. 1)",
                      ws17)

    def test_hvac_receptacle_reminder(self):
        ws23, ws17 = editions("hvac-equipment", HVAC)
        self.assertIn("in an attic, or in a crawl space (210.63(A))", ws23)
        self.assertIn("in an attic, or in a crawl space (210.63)", ws17)
        self.assertNotIn("210.63(A)", ws17)

    def test_hvac_440_22_exceptions_by_edition(self):
        # Read on the printed pages: 2023 440.22(A) has Exception No. 1 (next standard size up), No. 2 (225 percent
        # where the unit will not start) and No. 3 (the 15 A minimum), NFPA 70-2023 printed 70-368, viewer 371;
        # 2017 has the 225 percent in the main text and one Exception, the 15 A minimum, NFPA 70-2017 viewer 330.
        ws23, ws17 = editions("hvac-equipment", {"volts": 460, "phase": 3, "material": "cu", "compressor_rla": 26,
                                                 "compressor_bcsc": 27, "compressor_lra": 185})
        self.assertIn("up to the next standard size; the total is not required under 15 A (believed to match "
                      "440.22(A), 440.22(A) Exception No. 1, and 440.22(A) Exception No. 3)", ws23)
        self.assertIn("rounded down (believed to match 440.22(A) Exception No. 2)", ws23)
        self.assertIn("rounded DOWN to a standard size; the total is not required under 15 A (believed to match "
                      "440.22(A), and the 440.22(A) Exception)", ws17)
        self.assertNotIn("Exception No.", ws17.split("Breaker or fuse, most it may be")[1][:300])


class CiteLeavesOtherExceptionsAlone(unittest.TestCase):
    def test_430_52_exceptions_both_spellings(self):
        self.assertEqual(nec2023.cite("430.52(C)(1) Exception 1; 430.52(C)(1) Exception No. 1; "
                                      "430.52(C)(1), Exception No. 2; 430.52(C)(1) Exception 2, carried into 430.62"),
                         "430.52(C)(1)(a); 430.52(C)(1)(a); 430.52(C)(1)(b); 430.52(C)(1)(b), carried into 430.62")

    def test_other_sections_exceptions_unchanged(self):
        for text in ("430.62(A) Exception No. 1 is not built.",
                     "310.10(G)(1): Not worked here: Exception No. 1 and Exception No. 2",
                     "430.24 Exception No. 3", "215.2(A)(1) Exception No. 3"):
            self.assertEqual(nec2023.cite(text), text)

    def test_210_63_lettered_once(self):
        self.assertEqual(nec2023.cite("(210.63); 210.63(B); 210.63(A)"), "(210.63(A)); 210.63(B); 210.63(A)")
        self.assertEqual(nec2023.cite("210.63, NEC 2017"), "210.63, NEC 2017")
