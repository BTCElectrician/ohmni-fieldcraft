"""Table check round three, 2026-11-20: the fit across the bore is the pack's own check, not the code's. It may
FAIL only when the wires certainly cannot go in; otherwise the printed areas alone decide, and where nothing exact is
known it says no more than a note."""
import copy
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import ohmni_calc  # noqa: E402
from ohmni_calc import core, tables  # noqa: E402
from ohmni_calc.calc_conduit_fill import _geometry, packing_need  # noqa: E402


def fill(kind, n, size="12", ts="1/2", nipple=True, ins="THHN"):
    return ohmni_calc.run("conduit-fill", {"conduit_type": kind, "trade_size": ts, "nipple": nipple,
                                           "conductors": [{"size": size, "count": n, "insulation": ins,
                                                           "compact": "no"}]})


class Nipples(unittest.TestCase):
    def test_astra_three_nipples_are_clean_passes_in_half_inch(self):
        # 13 #12 THHN in 1/2 EMT: 13 x 0.0133 = 0.1729 against 0.182 printed at 60 percent. Best known packing of 13
        # circles: 4.2361 x 0.130 = 0.551 in, under the 0.622 bore. 14 in RMC (0.1862 against 0.188, 4.3284 x 0.130
        # = 0.563 under 0.632) and 15 in IMC (0.1995 against 0.205, 4.5214 x 0.130 = 0.588 under 0.660) the same.
        # Before: MARGINAL, and 3/4 inch named as the smallest that works.
        for kind, n in (("EMT", 13), ("RMC", 14), ("IMC", 15)):
            r = fill(kind, n)
            self.assertEqual(r.answer["fits"], "yes", kind)
            self.assertEqual([c.state for c in r.checks][0], "pass", kind)
            self.assertNotIn("MARGINAL", r.figure_svg, kind)
            r = ohmni_calc.run("conduit-fill", {"conduit_type": kind, "nipple": True, "conductors": [
                {"size": "12", "count": n, "insulation": "THHN", "compact": "no"}]})
            self.assertEqual(r.answer["smallest pipe that works"], f"1/2 inch {kind}", kind)
        # One more wire is over the printed area in each: a FAIL by the code's own test, not by the geometry.
        for kind, n in (("EMT", 14), ("RMC", 15), ("IMC", 16)):
            self.assertEqual(fill(kind, n).answer["fits"], "no", kind)


class Geometry(unittest.TestCase):
    def test_no_area_legal_layout_of_equal_wires_is_geometrically_impossible(self):
        # The densest any n equal circles can sit in a circle is n / ratio^2. For every n the table holds it is over
        # 60 percent, the most Chapter 9 Table 1 ever allows (a nipple), and two wires (31 percent) fit side by side
        # whenever they take under half the bore. So an area-legal fill of equal wires never fails the geometry, and
        # no such case exists in the pack's sizes: the impossible-but-legal case asked for cannot be built.
        ratios = tables.TABLES["circle_packing_ratio"]["values"]
        for n in range(3, 38):
            self.assertGreater(n / ratios[str(n)] ** 2, 0.60, n)
        self.assertGreater(2 / 2.0 ** 2, 0.31)

    def test_certain_misfits_fail_and_only_those(self):
        # Three 0.400 in wires need 2.1547 x 0.400 = 0.862 in; a 0.850 bore cannot take them.
        self.assertEqual(_geometry([0.4] * 3, 0.85, 0.66)[0], "fail")
        self.assertEqual(_geometry([0.4] * 3, 0.87, 0.63)[0], "pass")
        # Seven equal wires need 3 x d. 0.300 x 3 = 0.900: a 0.899 bore fails, 0.901 passes.
        self.assertAlmostEqual(packing_need(7, 0.3), 0.9)
        self.assertEqual(_geometry([0.3] * 7, 0.899, 0.78)[0], "fail")
        self.assertEqual(_geometry([0.3] * 7, 0.901, 0.78)[0], "pass")
        # Mixed sizes with no layout found and no exact packing: a note, never a fail.
        self.assertIn(_geometry([0.5, 0.31, 0.3, 0.29, 0.2, 0.2], 0.92, 0.79)[0], ("pass", "note"))

    def test_pulling_triangle_is_exact(self):
        from ohmni_calc.calc_pulling_tension import TRI_FIT
        self.assertAlmostEqual(TRI_FIT, 1 + 2 / 3 ** 0.5, places=12)

    def test_trapeze_takes_one_big_wire_that_fits(self):
        # One 750 kcmil THHN, 1.156 in, in 1-1/4 EMT, 1.380 in bore: 1.0496 / 1.496 = 70 percent, over the code's
        # 53 percent for one wire, so a warning; but it physically goes in. Before: refused as "no pipe holds that".
        ex = copy.deepcopy(core.REGISTRY["trapeze-weight"]["example"])
        ex["raceways"][3] = {"type": "EMT", "trade_size": "1-1/4", "position_in": 18,
                             "conductors": [{"size": "750", "count": 1, "material": "cu"}]}
        r = ohmni_calc.run("trapeze-weight", ex)
        self.assertTrue(any("over the 53 percent fill limit" in w for w in r.warnings))
        # Two of them side by side, 2.312 in, cannot go in a 1.380 bore: refused.
        ex["raceways"][3]["conductors"][0]["count"] = 2
        with self.assertRaises(ValueError) as cm:
            ohmni_calc.run("trapeze-weight", ex)
        self.assertIn("side by side", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
