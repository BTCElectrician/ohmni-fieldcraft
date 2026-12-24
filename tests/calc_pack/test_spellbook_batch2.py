"""Spell book cards 07-10: every number on a card and in its lesson's worked example comes from the tool.

Each card's worked example is saved in examples/calculations. If a calculator's output moves, this fails
and the card, the lesson and its practice answers have to be redrawn from the new output.
"""
import json
import pathlib
import unittest

import ohmni_calc

ROOT = pathlib.Path(__file__).resolve().parents[2]


def run(calc, name, **changes):
    inputs = json.loads((ROOT / "examples" / "calculations" / name).read_text(encoding="utf-8"))
    inputs.update(changes)
    return ohmni_calc.run(calc, inputs).answer


class MotorCircuitCard(unittest.TestCase):
    def test_worked_example(self):
        a = run("motor-circuit", "exhaust-fan-motor-circuit.json")
        self.assertTrue(a["branch wire"].startswith("#8 Cu at 75C (50 A, needs 38.5 A)"))
        self.assertEqual(a["breaker"], "80 A maximum inverse-time breaker")
        self.assertEqual(a["fuse"], "60 A maximum dual-element fuse")
        self.assertTrue(a["overload"].startswith("must trip at or under 35.0 A (125% of 28 A nameplate)"))
        self.assertTrue(a["disconnect"].startswith("at least 35.5 A"))
        self.assertEqual(a["full-load current"], "30.8 A from the table (208V column), 28 A nameplate")

    def test_nameplate_mistake_fails_number_10(self):
        inputs = json.loads((ROOT / "examples/calculations/exhaust-fan-motor-circuit.json").read_text(encoding="utf-8"))
        result = ohmni_calc.run("motor-circuit", dict(inputs, conductor_size="10"))
        self.assertTrue(any(c.state == "fail" and "#10 Cu carries 35 A at 75C against 38.5 A" in c.name
                            for c in result.checks))

    def test_practice(self):
        a = run("motor-circuit", "exhaust-fan-motor-circuit.json", hp=25, volts=460, nameplate_fla=30.5)
        self.assertTrue(a["branch wire"].startswith("#8 Cu at 75C (50 A, needs 42.5 A)"))
        self.assertEqual(a["breaker"], "90 A maximum inverse-time breaker")
        self.assertTrue(a["overload"].startswith("must trip at or under 38.1 A"))
        a = run("motor-circuit", "exhaust-fan-motor-circuit.json", nameplate_fla=31)
        self.assertTrue(a["branch wire"].startswith("#8 Cu at 75C (50 A, needs 38.75 A)"))
        self.assertEqual(a["breaker"], "80 A maximum inverse-time breaker")
        self.assertTrue(a["overload"].startswith("must trip at or under 38.7 A"))


class WireDeratingCard(unittest.TestCase):
    def test_worked_example(self):
        a = run("wire-derating", "mechanical-room-derating.json")
        self.assertEqual(a["derated"], "115 x 0.913 x 0.80 = 84.0 A")
        self.assertEqual(a["terminal limit"], "100 A at 75C")
        self.assertEqual(a["usable ampacity"], "84.0 A")
        self.assertEqual(a["the load"], "carries it on an 80 A device")
        self.assertTrue(a["largest device"].startswith("90 A"))

    def test_mistakes_and_practice(self):
        self.assertEqual(run("wire-derating", "mechanical-room-derating.json", insulation="THWN")["derated"],
                         "100 x 0.882 x 0.80 = 70.6 A")
        a = run("wire-derating", "mechanical-room-derating.json", ccc=3)
        self.assertEqual(a["derated"], "115 x 0.913 x 1.00 = 105.0 A")
        self.assertEqual(a["usable ampacity"], "100.0 A")
        a = run("wire-derating", "mechanical-room-derating.json", size="12", ambient_c=35, ccc=9,
                continuous_amps=16, noncontinuous_amps=0, terminals_marked_75c="no", device_amps=20,
                multi_outlet_receptacle_circuit="no")
        self.assertEqual(a["derated"], "30 x 0.957 x 0.70 = 20.1 A")
        self.assertEqual(a["terminal limit"], "20 A at 60C")
        self.assertEqual(a["usable ampacity"], "20.0 A")
        self.assertEqual(a["the load"], "carries it on a 20 A device")


class FaultCurrentCard(unittest.TestCase):
    def test_worked_example(self):
        a = run("fault-current", "panel-la-fault-current.json")
        self.assertEqual(a["transformer full-load amps"], "832.7 A, three-phase, main 1,000 A")
        self.assertEqual(a["fault current at MSB, three-phase bolted, lower figure"], "23,792 A")
        self.assertTrue(a["duty checked at MSB"].startswith("28,047 A"))
        self.assertIn("67%", a["duty checked at MSB"])
        self.assertEqual(a["fault current at Panel LA, three-phase bolted, lower figure"], "14,574 A")
        self.assertTrue(a["duty checked at Panel LA"].startswith("16,726 A"))
        self.assertIn("167%, FAIL", a["duty checked at Panel LA"])
        self.assertEqual(a["motor load counted"], "55 A x 4, at full value at every point")

    def test_practice(self):
        inputs = json.loads((ROOT / "examples/calculations/panel-la-fault-current.json").read_text(encoding="utf-8"))
        inputs["segments"][0]["length_ft"] = 120
        a = ohmni_calc.run("fault-current", inputs).answer
        self.assertTrue(a["duty checked at Panel LA"].startswith("8,941 A"))
        self.assertIn("89%, MARGINAL", a["duty checked at Panel LA"])
        a = ohmni_calc.run("fault-current", {"phase": 3, "three_phase_source": "single_grounded_wye",
                                             "transformer_kva": 500, "secondary_volts": 480,
                                             "percent_impedance": 5.75, "main_amps": 800,
                                             "motor_load_amps": 0}).answer
        self.assertEqual(a["fault current at terminals, three-phase bolted, lower figure"], "10,459 A")
        self.assertTrue(a["transformer full-load amps"].startswith("601.4 A"))


class LoadStudyCard(unittest.TestCase):
    def test_worked_example(self):
        a = run("load-study", "office-load-study-bills.json")
        self.assertEqual(a["answer"], "fits")
        self.assertEqual(a["total against the limit"], "766.5 A against the 800 A service rating (96%)")
        self.assertTrue(a["peak"].startswith("496.8 A on the average phase (380 kW at 0.92 power factor)"))
        self.assertTrue(a["highest phase"].startswith("513.2 A, measured from the clamps, 3.3 percent"))
        self.assertEqual(a["existing x 1.25"], "641.5 A")
        self.assertEqual(a["new load counted"], "125.0 A (100.0 A continuous x 1.25)")
        self.assertEqual(a["largest new load that fits"],
                         "158.5 A as counted (126.8 A of continuous load before the 1.25)")

    def test_practice(self):
        a = run("load-study", "office-load-study-bills.json", new_load_amps=140)
        self.assertEqual(a["answer"], "does not fit")
        self.assertEqual(a["total against the limit"], "816.5 A against the 800 A service rating (102%)")
        inputs = json.loads((ROOT / "examples/calculations/office-load-study-bills.json").read_text(encoding="utf-8"))
        del inputs["phase_amps"]
        a = ohmni_calc.run("load-study", inputs).answer
        self.assertTrue(a["answer"].startswith("MARGINAL: fits only one way"))
        self.assertIn("808.1 A as worked, and 746.0 A without the allowance", a["answer"])
        self.assertTrue(a["highest phase"].startswith("546.5 A, 10 percent"))


if __name__ == "__main__":
    unittest.main()
