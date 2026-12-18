"""The solar and the battery interconnection tools work one busbar rule (interconnection_common). The same board,
solar only, has to get the same verdict from both. Run: uv run pytest tests/calc_pack

The boards are the independent review's cross-checks. Hand arithmetic, 1.25 x inverter current + main against the
bus, or 1.2 x bus with the solar at the far end:
  200 A bus, 200 A main, 64 A held to 34 A by a power control system, far end: 200 + 42.5 = 242.5 > 240, does not fit
  200 / 200, 64 A held to 32 A, far end: 200 + 40 = 240 <= 240, fits (NEC 2020 on; 2017 has no PCS rule, MARGINAL)
  200 / 200, 32 A, far end: 240 <= 240 fits; not at the far end: 240 > 200 does not
  200 / 200, 48 A: 260 > 240 does not fit at either end
  225 / 200, 40 A, far end: 250 <= 270 fits; not at the far end: 250 > 225 does not
  800 / 800, 156 A: 995 > 960 does not fit
  400 / 400, 40 A, center-fed, not a dwelling: no 120 percent rule, 450 > 400 does not fit
  200 / 200, 32 A, center-fed in a dwelling, either end: 240 <= 240 fits (believed 705.12(B)(2)(3)(d) in 2017,
    (B)(3)(4) in 2020, (B)(4) in 2023), on every edition, with no 2017 hold
The smaller main is the largest standard main at or under (1.2 x bus or bus) - 1.25 x the current counted, a power
control setting in place of the inverters it holds:
  200 / 200, 64 A held to 34 A: 240 - 42.5 = 197.5, so 175 A. 200 / 200, 48 A: 240 - 60 = 180, so 175 A
  800 / 800, 156 A: 960 - 195 = 765, so 700 A; held to 140 A: 960 - 175 = 785, so 700 A
  400 / 400 center-fed, not a dwelling, 40 A: 400 - 50 = 350 A
"""
import re
import unittest

import ohmni_calc
from ohmni_calc import interconnection_common as ic

BOARDS = [
    # (bus, main, inverter amps, far end, center-fed non-dwelling, pcs, verdict on NEC 2023)
    (200, 200, 64, True, False, 34, "fail"),
    (200, 200, 64, True, False, 32, "pass"),
    (200, 200, 32, True, False, None, "pass"),
    (200, 200, 32, False, False, None, "fail"),
    (200, 200, 48, True, False, None, "fail"),
    (200, 200, 48, False, False, None, "fail"),
    (225, 200, 40, True, False, None, "pass"),
    (225, 200, 40, False, False, None, "fail"),
    (800, 800, 156, True, False, None, "fail"),
    (800, 800, 156, False, False, None, "fail"),
    (400, 400, 40, True, True, None, "fail"),
    # center-fed in a dwelling: the 120 percent rule with the solar at either end
    (200, 200, 32, True, "dwelling", None, "pass"),
    (200, 200, 32, False, "dwelling", None, "pass"),
    (200, 200, 48, False, "dwelling", None, "fail"),
]

SMALLER_MAIN = [
    # (bus, main, inverter amps, far end, center-fed, pcs, smaller main)
    (200, 200, 64, True, False, 34, 175),
    (200, 200, 48, True, False, None, 175),
    (800, 800, 156, True, False, None, 700),
    (800, 800, 156, True, False, 140, 700),
    (400, 400, 40, True, True, None, 350),
    (200, 200, 48, False, "dwelling", None, 175),
]


def solar_run(bus, main, amps, far, center, pcs, edition):
    job = {"busbar_amps": bus, "main_ocpd_amps": main, "inverter_output_amps": amps, "inverters": 1,
           "backfeed_at_opposite_end": "yes" if far else "no", "center_fed": "yes" if center else "no"}
    if center:
        job["dwelling"] = "yes" if center == "dwelling" else "no"
    if pcs:
        job["pcs_setting_amps"] = pcs
    if edition:
        job["nec_edition"] = edition
    return ohmni_calc.run("pv-interconnection", job)


def battery_run(bus, main, amps, far, center, pcs, edition):
    row = {"kind": "solar", "output_amps": amps, "count": 1}
    job = {"busbar_amps": bus, "main_amps": main, "sources_at_opposite_end": "yes" if far else "no",
           "center_fed": "yes" if center else "no", "sources": [row]}
    if center:
        job["dwelling_unit"] = "yes" if center == "dwelling" else "no"
    if pcs:
        job["pcs_amps"] = pcs
        row["pcs_controlled"] = "yes"
    if edition:
        job["nec_edition"] = edition
    return ohmni_calc.run("ess-interconnection", job)


def solar(*board):
    r = solar_run(*board)
    return next(c.state for c in r.checks if c.name == "Load-side connection on this board")


def battery(*board):
    r = battery_run(*board)
    return next(c.state for c in r.checks if c.name == "Sources on the bus")


class SameBoardSameVerdict(unittest.TestCase):
    def test_the_review_boards_match_on_the_default_edition(self):
        for board in BOARDS:
            *inputs, expected = board
            with self.subTest(board=board):
                self.assertEqual(solar(*inputs, None), expected)
                self.assertEqual(battery(*inputs, None), expected)

    def test_the_review_boards_match_on_every_named_edition(self):
        # A named edition holds the unchecked code values, so a fit reads as held; both tools hold the same way.
        for edition in (2017, 2020, 2023):
            for board in BOARDS:
                *inputs, _ = board
                with self.subTest(edition=edition, board=board):
                    self.assertEqual(solar(*inputs, edition), battery(*inputs, edition))

    def test_a_center_fed_dwelling_fit_is_not_held_on_2017(self):
        for far in (True, False):
            for tool in (solar_run, battery_run):
                r = tool(200, 200, 32, far, "dwelling", None, 2017)
                self.assertNotIn("MARGINAL", r.answer, (tool.__name__, far))
                self.assertNotIn("FAILED", r.answer, (tool.__name__, far))

    def test_the_smaller_main_matches(self):
        for board in SMALLER_MAIN:
            *inputs, expected = board
            with self.subTest(board=board):
                pv = solar_run(*inputs, None).answer["way out 1"]
                ess = battery_run(*inputs, None).answer["ways out"]
                self.assertEqual(int(re.search(r"a (\d+) A main or smaller", pv).group(1)), expected)
                self.assertEqual(int(re.search(r"Lower the main to (\d+) A", ess).group(1)), expected)

    def test_both_read_one_set_of_factors(self):
        self.assertEqual(ic.factors(), (1.25, 1.2))
        for name in ("pv-interconnection", "ess-interconnection"):
            example = ohmni_calc.REGISTRY[name]["example"]
            used = ohmni_calc.run(name, example).tables_used
            self.assertIn(ic.FACTORS, used, name)
            self.assertIn(ic.SECTIONS, used, name)


if __name__ == "__main__":
    unittest.main()
