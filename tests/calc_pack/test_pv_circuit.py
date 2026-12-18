"""Hand-checked cases for PV circuits (contracts/pv-circuit.md). Run: uv run pytest tests/calc_pack"""
import copy
import unittest

import ohmni_calc

NAME = "pv-circuit"
INVERTER = {"circuit": "inverter output", "inverter_output_amps": 48, "insulation": "THWN-2", "ccc": 3,
            "rooftop_in_sun": "no"}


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


class PvCircuit(unittest.TestCase):
    def test_hand_case_one_string_on_a_roof(self):
        # 10.4 x 1.25 = 13.0 A; x 1.25 = 16.25 A at the 60 C terminals (#10 Cu 30 A).
        # Roof: 0.5 in is under 3/4 in, 35 + 33 = 68 C. sqrt((90 - 68) / 60) = 0.60553; 4 wires 0.80.
        # 40 x 0.60553 x 0.80 = 19.38 A >= 13.0. Device 16.25 -> 20 A; #10 allows 20 A.
        r = job()
        self.assertEqual(r.answer["maximum circuit current"], "13 A")
        self.assertEqual(r.answer["wire"], "#10 Cu PV wire works: 30 A at 60C, 19.38 A after heat and bundling")
        self.assertEqual(r.answer["overcurrent device"], "20 A minimum, 20 A largest on this wire")
        self.assertTrue(all(c.passed for c in r.checks))

    def test_number_12_with_eight_wires_is_short(self):
        # 30 x 0.60553 x 0.70 = 12.72 A < 13.0 A, and #12 allows 15 A < 20 A
        r = job(size="12", ccc=8)
        self.assertEqual(state(r, "Wire after heat"), "fail")
        self.assertEqual(state(r, "Device protects"), "fail")
        self.assertEqual(r.answer["smallest wire that works"], "#10 Cu PV wire")

    def test_output_circuit_six_strings(self):
        # 6 x 10.4 x 1.25 = 78 A; x 1.25 = 97.5 A -> 100 A. 60 C terminals: #1 Cu 110 A.
        # Not on a roof, 35 C: sqrt(55/60) = 0.957427; #1 at 90 C 145 A x 0.957427 = 138.83 A
        common = dict(circuit="output", strings=6, ccc=2, rooftop_in_sun="no", drop=("height_above_roof_in", "size"))
        r = job(**common)
        self.assertEqual(r.answer["wire"], "#1 Cu PV wire works: 110 A at 60C, 138.83 A after heat and bundling")
        r = job(terminals_marked_75c="yes", **common)
        self.assertTrue(r.answer["wire"].startswith("#3 Cu PV wire works: 100 A at 75C"))

    def test_inverter_output_circuit(self):
        # 48 A continuous; 60 A at the terminals and a 60 A breaker. 60 C: #4 Cu 70 A. 75 C marked: #6 Cu 65 A.
        r = job(drop=("height_above_roof_in", "size", "isc_amps", "strings"), **INVERTER)
        self.assertTrue(r.answer["wire"].startswith("#4 Cu THWN-2 works: 70 A at 60C"))
        self.assertTrue(r.answer["overcurrent device"].startswith("60 A minimum"))
        r = job(drop=("height_above_roof_in", "size", "isc_amps", "strings"), terminals_marked_75c="yes", **INVERTER)
        self.assertTrue(r.answer["wire"].startswith("#6 Cu THWN-2 works: 65 A at 75C"))

    def test_roof_height_edition_difference(self):
        # 0.8 in: under 7/8 in (2017, adder) and not under 3/4 in (2023, no adder)
        r = job(height_above_roof_in=0.8, size="12")
        self.assertTrue(all(c.passed for c in r.checks))      # 30 x 0.957427 x 0.8 = 22.98 A, 20 A device
        r = job(height_above_roof_in=0.8, size="12", nec_edition=2017)
        self.assertEqual(state(r, "Device protects"), "fail")  # 14.53 A usable, 15 A device < 20 A

    def test_string_fuse_rule(self):
        # 2 strings on the combiner: (2 - 1) x 13.0 = 13.0 A back into a fault, under 20 A and the wire: no fuse
        r = job(strings_on_combiner=2, module_max_fuse_amps=20)
        self.assertTrue(r.answer["overcurrent device"].startswith("not needed"))
        # 3 strings: 26.0 A > 20 A, fuse needed, 20 A fits
        r = job(strings_on_combiner=3, module_max_fuse_amps=20)
        self.assertEqual(state(r, "String fuse"), "pass")
        # Isc 13.9: 17.375 A x 1.25 = 21.72 A -> 25 A fuse, over the module's 20 A
        r = job(isc_amps=13.9, strings_on_combiner=3, module_max_fuse_amps=20)
        self.assertEqual(state(r, "String fuse"), "fail")

    def test_strings_paralleled_at_the_modules_count_their_partner(self):
        # 2 strings on this wire, 4 on the combiner, module fuse 30 A. A faulted module string is fed by all
        # three others, its partner on this wire included: (4 - 1) x 10.4 x 1.25 = 39 A > 30 A, fuse needed.
        # The wire's fuse is 26 x 1.25 = 32.5 -> 35 A, over the 30 A module rating: the layout has to change.
        r = job(strings=2, strings_on_combiner=4, module_max_fuse_amps=30, size="8")
        self.assertEqual(state(r, "String fuse"), "fail")
        self.assertIn("String fuse: at least 35 A and no more than the module's 30 A", r.answer["FAILED"])
        detail = next(c.detail for c in r.checks if c.name.startswith("String fuse"))
        self.assertIn("change the layout", detail)
        self.assertTrue(any(s.result == "39 A" for s in r.steps))

    def test_combiner_count_without_the_module_fuse_rating_is_asked(self):
        with self.assertRaisesRegex(ValueError, "module_max_fuse_amps"):
            job(strings_on_combiner=3)

    def test_missing_rooftop_answer_is_asked(self):
        with self.assertRaisesRegex(ValueError, "rooftop_in_sun"):
            job(drop=("rooftop_in_sun",))

    def test_dc_inputs_on_the_ac_side_are_refused(self):
        with self.assertRaisesRegex(ValueError, "DC side"):
            job(drop=("height_above_roof_in", "size"), **INVERTER)

    def test_dry_only_insulation_in_a_wet_location_is_refused(self):
        with self.assertRaisesRegex(ValueError, "wet"):
            job(insulation="THHN")

    def test_aluminum_in_darien(self):
        r = job(material="al", jurisdiction="darien")
        self.assertEqual(state(r, "Aluminum in Darien"), "fail")

    def test_picture_carries_the_headline(self):
        svg = job().figure_svg
        self.assertIn("16.25 A", svg)
        self.assertIn("Device 20 A", svg)


if __name__ == "__main__":
    unittest.main()
