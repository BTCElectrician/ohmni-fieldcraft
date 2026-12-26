"""The load study against contracts/load-study.md: the 26 hand cases, the rules, and the picture.

Run: uv run pytest tests/calc_pack/test_load_study.py
"""
import copy
import csv
import gzip
import html
import json
import os
import re
import shutil
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

import ohmni_calc
from ohmni_calc import tables
from ohmni_calc import calc_load_study as ls
from ohmni_calc.calc_load_study import DAY

PACK = Path(__file__).resolve().parents[2] / "src" / "ohmni_calc"  # Fieldcraft layout
SECOND = Path(__file__).resolve().parent / "review_evidence" / "contract_reviews" / "load-study" / "second_read"


def saved(name):
    """One of the second read's saved inputs."""
    p = SECOND / (name + ".json")
    if not p.exists():
        p = SECOND / (name + ".json.gz")
    opener = gzip.open if p.suffix == ".gz" else open
    with opener(p, "rt", encoding="utf-8") as f:  # Fieldcraft: Windows reads cp1252 unless told
        d = json.load(f)
    assert d["calculator"] == "load-study"
    return d["inputs"]


EX = copy.deepcopy(ohmni_calc.REGISTRY["load-study"]["example"])
# Utility data: no recorder questions, no clamps.
UTIL = dict(data_source="utility", readings_cover=None, phase_amps=None, clamp_time=None)


def ex(**kw):
    """The contract's example with changes. None takes an input out."""
    d = copy.deepcopy(EX)
    for k, v in kw.items():
        if v is None:
            d.pop(k, None)
        else:
            d[k] = v
    return d


def run(d):
    return ohmni_calc.run("load-study", d)


def refused(test, d, *parts):
    with test.assertRaises(ValueError) as cm:
        run(d)
    msg = str(cm.exception)
    for p in parts:
        test.assertIn(p, msg)
    return msg


def check(r, start):
    return next(c for c in r.checks if c.name.startswith(start))


def step(r, start):
    return next(s for s in r.steps if s.label.startswith(start))


def has_step(r, start):
    return any(s.label.startswith(start) for s in r.steps)


def stamps(t0, n, minutes=15, fmt="%Y-%m-%d %H:%M"):
    return [(t0 + timedelta(minutes=minutes * i)).strftime(fmt) for i in range(n)]


def year_data(days, t0=datetime(2025, 7, 1), peak_day=100, hot=None):
    """`days` days of 15 minute kW built from DAY. Each day's rise above 135 kW is scaled by its own factor, 0.80
    rising to under 0.90, so no day and no week repeats, and one day at 1.00, so the peak is DAY's 314.5 kW at 15:00
    on that day."""
    vals, ts = [], []
    for d in range(days):
        day = t0 + timedelta(days=d)
        f = 1.0 if d == peak_day else (hot or {}).get(d, 0.80 + 0.10 * d / 400.0)
        for i, kw in enumerate(DAY):
            vals.append(round(135.0 + (kw - 135.0) * f, 1))
            ts.append((day + timedelta(minutes=15 * i)).strftime("%Y-%m-%d %H:%M"))
    return vals, ts


def fits_at_figures(test, r, heavy):
    """A fit at this pack's figures that is over the limit at the heavy end of what nobody measured: MARGINAL."""
    test.assertTrue(r.answer["answer"].startswith("MARGINAL: ") and "on this pack's figures, and under the higher-demand assumptions"
                    in r.answer["answer"], r.answer["answer"])
    test.assertEqual(step(r, "Total at the heavy end").result, heavy)


# The example's worst case with no usable clamps, every amp on one phase: 445.04 A x 3 x 1.25 + 125 = 1,793.9 A.
EX_HEAVY = "1,793.9 A"


def drop(vals, ts, gone):
    gone = set(gone)
    return [v for i, v in enumerate(vals) if i not in gone], [t for i, t in enumerate(ts) if i not in gone]


# Hand case 1, worked by hand. The example month: 2,880 readings of 15 minute kW, 2026-07-01 00:00 to 07-30 23:45,
#   from a recorder. Peak 314.5 kW at 2026-07-16 15:00. On the average phase: 314,500 / (480 x 1.7320508 x 0.85)
#   = 314,500 / 706.677 = 445.04 A. Clamps 430, 445, 460 at 15:00 average 445 A against 445.04 A recorded: checked.
#   Their average is 100 percent of the peak, so they set the allowance: 460 / 445 - 1 = 3.37 percent. Highest phase
#   445.04 x 1.03371 = 460.04 A. + 0 not running. x 1.25 = 575.05 A. New load 100 A continuous x 1.25 = 125 A.
#   Total 700.05 A against the 760 A conductors (lower than the 800 A service): 92.1 percent. Room 760 - 575.05 =
#   184.95 A as counted.
class HandCases(unittest.TestCase):
    def test_utility_clamps_can_disprove_the_scale(self):
        r = run(ex(data_source="utility", readings=[v / 2 for v in EX["readings"]], new_load_amps=200))
        self.assertTrue(r.answer["answer"].startswith("MARGINAL"))
        self.assertIn("222.5 A recorded, 445.0 A on the clamps", r.answer["scale"])
        self.assertIn("not measured", r.answer["highest phase"])
        self.assertEqual(check(r, "The scale").state, "marginal")
        self.assertIn("withheld", r.answer["largest new load that fits"])
        corrected = run(ex(data_source="utility", new_load_amps=200))
        self.assertTrue(corrected.answer["answer"].startswith("does not fit"))
        self.assertIn("825.1 A", corrected.answer["total against the limit"])
        self.assertEqual(run(ex(data_source="utility")).answer["answer"], "fits")

    def test_unplaced_numeric_peak(self):
        readings = EX["readings"] + [400]
        times = EX["timestamps"] + [""]
        r = run(ex(readings=readings, timestamps=times))
        self.assertTrue(r.answer["answer"].startswith("MARGINAL"))
        for word in ("2881", "400 kW", "timestamp"):
            self.assertIn(word, r.answer["answer"])
        self.assertIn("700.1 A", r.answer["total against the limit"])
        self.assertIn("withheld", r.answer["largest new load that fits"])
        self.assertNotEqual(r.answer["holes"], "none")
        failed = run(ex(readings=readings, timestamps=times, new_load_amps=200))
        self.assertTrue(failed.answer["answer"].startswith("does not fit"))
        corrected = run(ex(readings=readings, timestamps=EX["timestamps"] + ["2026-07-31 00:00"]))
        self.assertTrue(corrected.answer["answer"].startswith("does not fit"))
        self.assertIn("856.4 A", corrected.answer["total against the limit"])
        footer = run(ex(readings=EX["readings"] + [""], timestamps=times))
        self.assertEqual(footer.answer["answer"], "fits")

    def test_the_largest_load_that_fits_is_never_printed_over_what_fits(self):
        # The example's room is 760 - 460.04 x 1.25 = about 184.95 A as counted, 147.96 A of continuous load before
        # the 1.25. It printed "148.0 A of continuous load", and a 148.0 A continuous load does not fit. A maximum
        # is cut down to the tenth, never rounded up: 147.9 A.
        said = run(ex()).answer["largest new load that fits"]
        self.assertEqual(said, "184.9 A as counted (147.9 A of continuous load before the 1.25)")
        self.assertEqual(run(ex(new_load_amps=147.9)).answer["answer"], "fits")
        self.assertEqual(run(ex(new_load_amps=148.0)).answer["answer"], "does not fit")

    def test_case_01_the_example(self):
        r = run(ex())
        self.assertEqual(r.answer["answer"], "fits")
        self.assertEqual(r.answer["total against the limit"], "700.1 A against the 760 A conductor ampacity (92%)")
        self.assertEqual(r.answer["highest phase"], "460.0 A, measured from the clamps, 3.37 percent over the average")
        self.assertEqual(r.answer["existing x 1.25"], "575.1 A")
        self.assertEqual(r.answer["new load counted"], "125.0 A (100.0 A continuous x 1.25)")
        self.assertTrue(r.answer["largest new load that fits"].startswith("184.9 A as counted"))
        self.assertEqual(r.answer["scale"], "checked against the clamps at 2026-07-16 15:00: 445.0 A recorded, 445.0 A "
                                            "on the clamps")
        self.assertEqual(r.answer["recording"], "30 days with no hole, the 30 day way")
        self.assertEqual(r.answer["peak"], "445.0 A on the average phase (314.5 kW at 0.85 power factor), at "
                                           "2026-07-16 15:00 (clock time as recorded, no zone given)")
        self.assertEqual(r.answer["next two highest days"], "2026-07-03: 307.3 kW; 2026-07-08: 307.3 kW")
        self.assertEqual(r.answer["holes"], "none")
        for part in ("fault current", "overload protection", "pass through the point", "no credit", "neutral",
                     "this pack's reading"):
            self.assertIn(part, r.answer["not checked"])
        self.assertTrue(all(c.state == "pass" for c in r.checks))

    def test_case_02_a_recorder_with_no_clamps(self):
        # 445.04 x 1.10 = 489.54; x 1.25 = 611.93; + 125 = 736.93 A, 97 percent.
        r = run(ex(phase_amps=None, clamp_time=None))
        self.assertEqual(r.answer["highest phase"], "489.5 A, 10 percent, this pack's allowance, not measured")
        self.assertEqual(r.answer["total against the limit"], "736.9 A against the 760 A conductor ampacity (97%)")
        self.assertTrue(r.answer["answer"].startswith("MARGINAL: the recorder's scale was never checked. Clamp every "
                                                      "phase while it records"))
        self.assertEqual(r.answer["scale"], "not checked: a recorder with no clamp readings")

    def test_case_03_a_recorder_at_half_scale(self):
        # At 15:00, 157.25 kW = 222.52 A recorded against 445 A on the clamps.
        r = run(ex(readings=[v / 2.0 for v in EX["readings"]]))
        self.assertTrue(r.answer["answer"].startswith("MARGINAL: the recorder reads 222.5 A at the clamp time and the "
                                                      "clamps read 445.0 A, off by 50 percent"))
        self.assertIn("CT ratio", r.answer["answer"])
        self.assertTrue(r.answer["scale"].startswith("off against the clamps"))

    def test_case_04_utility_data_needs_no_clamp_for_scale(self):
        r = run(ex(**UTIL))
        fits_at_figures(self, r, EX_HEAVY)
        self.assertEqual(r.answer["total against the limit"], "736.9 A against the 760 A conductor ampacity (97%)")
        self.assertEqual(r.answer["scale"], "a utility revenue meter, taken as right")

    def test_clamps_over_the_years_bills_leave_the_answer_open(self):
        # 380 kW at 0.92 on 480 V is 496.8 A, the year's peak. Clamps averaging 455 A sit under it: nothing added.
        # 900 A is 81 percent over it: the bills or the clamps are off, and no pass stands on that.
        # 530 A is 7 percent over it: (496.8 x 530 / 496.8) x 1.25 + 125 = 787.5 A fits 800. 550 A: 812.5 A does not.
        months = [252, 248, 266, 291, 334, 362, 380, 376, 341, 297, 262, 255]

        def at(amps):
            return run(ex(**dict(UTIL, readings=None, timestamps=None, clamp_time=None, monthly_demands=months,
                                 demand_interval_minutes=15, units="kW", power_factor=0.92, rating_amps=800,
                                 conductor_ampacity_amps=None, new_load_amps=100, phase_amps=[amps] * 3)))
        self.assertEqual({c.state for c in at(455).checks}, {"pass"})
        far = at(900)
        self.assertTrue(far.answer["answer"].startswith("MARGINAL: the clamps read 900.0 A"))
        self.assertIn("At the clamps the total is 1,250.0 A, over the limit", far.answer["answer"])   # 900 x 1.25 + 125
        self.assertTrue(far.answer["scale"].startswith("in doubt: 900.0 A on the clamps"))
        self.assertTrue(far.existing_side["room_withheld"])
        near = at(530)
        self.assertEqual({c.state for c in near.checks}, {"pass"})
        self.assertEqual(step(near, "Total at the clamps' scale").result, "787.5 A")
        self.assertTrue(at(550).answer["answer"].startswith("MARGINAL: fits only on the bills: the clamps read 550.0"))

    def test_case_05_clamps_at_two_in_the_morning(self):
        # At 02:00 on July 16 the reading is 134.4 kW = 190.19 A. Clamps 180, 190, 200 average 190: checked. 190 is
        # 43 percent of the 445.04 A peak, under 60, so the 10 percent stands: 736.9 A.
        r = run(ex(phase_amps=[180, 190, 200], clamp_time="2026-07-16 02:00"))
        fits_at_figures(self, r, EX_HEAVY)
        self.assertEqual(r.answer["total against the limit"], "736.9 A against the 760 A conductor ampacity (97%)")
        self.assertTrue(r.answer["scale"].startswith("checked against the clamps at 2026-07-16 02:00: 190.2 A"))
        self.assertIn("under 60 percent", step(r, "Clamps too light").formula)

    def test_case_06_the_peak_hours_zero_filled_or_deleted(self):
        lo, hi = 15 * 96 + 40, 15 * 96 + 80        # July 16, 10:00 to 19:45
        zeroed = list(EX["readings"])
        for i in range(lo, hi):
            zeroed[i] = 0.0
        cut_v, cut_t = drop(EX["readings"], EX["timestamps"], range(lo, hi))
        # The rows left out: a hole in the busy hours, and it breaks the 30 days. A preview.
        r = run(ex(readings=cut_v, timestamps=cut_t))
        self.assertTrue(r.answer["answer"].startswith("MARGINAL: not enough recording to decide"))
        self.assertIn("2026-07-16 09:45 to 2026-07-16 19:45", r.answer["holes"])
        self.assertIn("busy hours", r.answer["answer"])
        self.assertIn("307.3 kW", r.answer["peak"])
        # The zeros cover every busy hour of July 16 (13:00 to 16:00): a dark day. It counts toward the 30 days, and
        # a dark day is always a doubt. The clamps read at 15:00 that day
        # find the recorder at 0 A against 445 A: the scale doubt. The zeros are still not the peak: 307.3 kW.
        r = run(ex(readings=zeroed))
        self.assertEqual(r.answer["recording"], "30 days with no hole, the 30 day way")
        self.assertTrue(r.answer["answer"].startswith("MARGINAL: the recorder reads 0.0 A at the clamp time and the "
                                                      "clamps read 445.0 A"))
        self.assertIn("2026-07-16 reads zero on every busy hour. The load never came on that day", r.answer["answer"])
        self.assertIn("If the recorder or the data was off, it may be. Use the utility's data, or record again",
                      r.answer["answer"])
        self.assertIn("307.3 kW", r.answer["peak"])

    def test_case_07_holes_at_three_in_the_morning(self):
        # Two hours, 03:00 to 05:00, gone on 160 nights: 320 hours of 8,760, 3.7 percent of the year, so 96.3 percent
        # is covered. None of it in the busy hours, so no doubt: a year, and it fits on its numbers.
        vals, ts = year_data(365)
        gone = [d * 96 + i for d in range(1, 161) for i in range(13, 21)]
        vals, ts = drop(vals, ts, gone)
        r = run(ex(readings=vals, timestamps=ts, load_not_running_amps=None, **UTIL))
        self.assertTrue(r.answer["recording"].startswith("a year, 365 days, 96.3 percent covered"))
        fits_at_figures(self, r, EX_HEAVY)
        self.assertEqual(check(r, "Holes that could hide the peak").state, "pass")

    def test_case_08_the_rows_around_the_peak_deleted(self):
        vals, ts = year_data(365)
        vals, ts = drop(vals, ts, range(100 * 96 + 56, 100 * 96 + 64))       # 14:00 to 15:45 on the peak day
        r = run(ex(readings=vals, timestamps=ts, load_not_running_amps=None, **UTIL))
        self.assertTrue(r.answer["answer"].startswith("MARGINAL: a hole from 2025-10-09 13:45 to 2025-10-09 15:45 "
                                                      "sits right beside a window within 10 percent of the peak"))

    def test_case_09_a_frozen_stretch_and_the_clamp_that_clears_it(self):
        vals = list(EX["readings"])
        for i in range(2 * 96, 28 * 96):
            vals[i] = 200.0
        r = run(ex(readings=vals))
        self.assertIn("repeated for 26 days, from 2026-07-03 00:00 to 2026-07-28 23:45: a stopped recorder or a "
                      "steady load", r.answer["answer"])
        self.assertTrue(r.answer["answer"].startswith("MARGINAL: "))
        # Clamps read inside the stretch that agree with it: 200 kW = 283.0 A, clamps 270, 283, 296.
        r = run(ex(readings=vals, phase_amps=[270, 283, 296], clamp_time="2026-07-10 12:00"))
        self.assertEqual(step(r, "Frozen stretch cleared").result, "cleared")
        self.assertEqual(r.answer["answer"], "fits")

    def test_case_10_a_year_of_hourly_data_is_raised_and_judged(self):
        # Highest hour 280 kW, raised 15 percent: 322.0 kW. 322,000 / 706.677 = 455.65 A x 1.10 = 501.21; x 1.25 =
        # 626.52; + 125 = 751.52 A, 98.9 percent. At 310.15 kW: 356.67 kW, 504.72 A, 555.19, 693.99, + 125 = 818.99 A;
        # without the raise 438.89 x 1.10 x 1.25 + 125 = 728.47 A.
        vals, _ = year_data(365)
        hourly = [sum(vals[i:i + 4]) / 4.0 for i in range(0, len(vals), 4)]
        top = max(hourly)
        ts = stamps(datetime(2025, 7, 1), len(hourly), 60)
        r = run(ex(readings=[v * 280.0 / top for v in hourly], timestamps=ts, load_not_running_amps=None, **UTIL))
        self.assertEqual(step(r, "Raised for coarse data").result, "322 kW")
        self.assertTrue(r.answer["highest phase"].startswith("501.2 A"))
        self.assertEqual(r.answer["total against the limit"], "751.5 A against the 760 A conductor ampacity (99%)")
        # Worst case: 280 x 4 = 1,120 kW = 1,584.88 A x 3 = 4,754.6; x 1.25 = 5,943.3; + 125 = 6,068.3 A.
        fits_at_figures(self, r, "6,068.3 A")
        self.assertIn("Get 15 minute interval data, or the bills if they are on a 15 minute demand", r.answer["answer"])
        r = run(ex(readings=[v * 310.15 / top for v in hourly], timestamps=ts, load_not_running_amps=None, **UTIL))
        self.assertEqual(r.answer["total against the limit"], "819.0 A against the 760 A conductor ampacity (108%)")
        self.assertEqual(step(r, "Total without the raise").result, "728.5 A")
        self.assertTrue(r.answer["answer"].startswith("MARGINAL: fits only one way"))
        self.assertIn("Get 15 minute interval data, or the bills if they are on a 15 minute demand", r.answer["answer"])
        # Both ways out are named: without the allowance it is 755.9 A, which fits too.
        self.assertEqual(step(r, "Total without the allowance").result, "755.9 A")
        self.assertIn("Clamp the three phases at a busy hour", r.answer["answer"])

    def test_case_11_monthly_bills(self):
        months = [280, 275, 290, 300, 310, 305, 298, 287, 270, 265, 268, 279]
        bills = dict(readings=None, timestamps=None, monthly_demands=months, demand_interval_minutes=15,
                     load_not_running_amps=None, **UTIL)
        # 15: 310,000 / 706.677 = 438.67 A x 1.10 = 482.54; x 1.25 = 603.17; + 125 = 728.17 A, 95.8 percent.
        r = run(ex(**bills))
        # Worst case: 438.67 x 3 x 1.25 + 125 = 1,770.0 A.
        fits_at_figures(self, r, "1,770.0 A")
        self.assertTrue(r.answer["peak"].startswith("438.7 A on the average phase"))
        self.assertTrue(r.answer["highest phase"].startswith("482.5 A"))
        self.assertEqual(r.answer["existing x 1.25"], "603.2 A")
        self.assertEqual(r.answer["total against the limit"], "728.2 A against the 760 A conductor ampacity (96%)")
        self.assertEqual(r.answer["recording"], "12 months, by the monthly bills")
        # 30: raised 10 percent to 341.0 kW: 482.54 A x 1.10 x 1.25 + 125 = 788.49 A; 728.2 A without the raise.
        r = run(ex(**dict(bills, demand_interval_minutes=30)))
        self.assertEqual(step(r, "Raised for coarse data").result, "341 kW")
        self.assertEqual(r.answer["total against the limit"], "788.5 A against the 760 A conductor ampacity (104%)")
        self.assertEqual(step(r, "Total without the raise").result, "728.2 A")
        self.assertTrue(r.answer["answer"].startswith("MARGINAL: fits only one way"))
        self.assertIn("Clamp the three phases", r.answer["answer"])
        self.assertIn("Get the utility's 15 minute interval data", r.answer["answer"])
        self.assertNotIn("the bills", r.answer["answer"])
        r = run(ex(**dict(bills, monthly_demands=months[:11])))
        self.assertTrue(r.answer["answer"].startswith("MARGINAL: not enough recording to decide"))
        refused(self, ex(**dict(bills, monthly_demands=months[:11] + [0])), "A month at zero is refused")

    def test_case_12_onsite_generation(self):
        refused(self, ex(onsite_generation_or_peak_shaving="yes"), "30 day way with on-site generation",
                "refused", "A year of the utility's interval data is the way through")
        vals, ts = year_data(365)
        year = dict(readings=vals, timestamps=ts, load_not_running_amps=None, conductor_ampacity_amps=None,
                    onsite_generation_or_peak_shaving="yes", **UTIL)
        # 314.5 + 100 = 414.5 kW = 586.55 A x 1.10 = 645.20; x 1.25 = 806.50; + 125 = 931.50 A of 800 A, 116 percent.
        r = run(ex(onsite_generation_kw=100, **year))
        self.assertTrue(r.answer["highest phase"].startswith("645.2 A"))
        self.assertEqual(r.answer["total against the limit"], "931.5 A against the 800 A service rating (116%)")
        self.assertTrue(r.answer["answer"].startswith("does not fit. Also in doubt: solar, wind, a battery or peak "
                                                      "shaving is on this service"))
        r = run(ex(**year))
        self.assertTrue(r.answer["answer"].startswith("MARGINAL: on-site generation or peak shaving ran, so the meter "
                                                      "saw less than the load"))
        self.assertIn("believed 220.87, 2020 and later", r.answer["answer"])

    def test_case_12b_onsite_generation_on_a_year_is_never_a_pass(self):
        # The 2020 text may rule out the recorded demand wherever solar, wind, a battery or peak shaving runs, not
        # only the 30 day way. A year of data with 10 kW of solar added back and a small new load fits on the
        # numbers: 314.5 + 10 = 324.5 kW = 459.21 A x 1.10 = 505.13; x 1.25 = 631.41; + 12.5 = 643.9 A of 800 A.
        # It is MARGINAL, never a pass, with the warning and the way out: a full load calculation.
        vals, ts = year_data(365)
        r = run(ex(readings=vals, timestamps=ts, load_not_running_amps=None, conductor_ampacity_amps=None,
                   onsite_generation_or_peak_shaving="yes", onsite_generation_kw=10, new_load_amps=10, **UTIL))
        self.assertTrue(r.answer["answer"].startswith("MARGINAL: "), r.answer["answer"])
        self.assertIn("solar, wind, a battery or peak shaving is on this service", r.answer["answer"])
        self.assertIn("full load calculation", r.answer["answer"])
        self.assertNotIn("pass", {c.state for c in r.checks if c.name.startswith(("Total", "On-site"))})
        self.assertEqual(check(r, "On-site generation").state, "marginal")
        warn = [w for w in r.warnings if "net of it" in w]
        self.assertEqual(len(warn), 1)
        self.assertIn("believed 220.87, 2020 and later; check your book", warn[0])
        self.assertIn("full load calculation", warn[0])
        # Without on-site generation the same year carries no such doubt, and the on-site line passes.
        r = run(ex(readings=vals, timestamps=ts, load_not_running_amps=None, conductor_ampacity_amps=None,
                   new_load_amps=10, **UTIL))
        self.assertNotIn("220.87, 2020", r.answer["answer"])
        self.assertEqual(check(r, "On-site generation").state, "pass")
        self.assertFalse([w for w in r.warnings if "net of it" in w])
        # The 30 day way with it stays refused.
        refused(self, ex(onsite_generation_or_peak_shaving="yes"), "30 day way with on-site generation")

    def test_case_13_load_not_running(self):
        # 460.04 + 40 = 500.04 A; x 1.25 = 625.05; + 125 = 750.05 A, 98.7 percent.
        r = run(ex(load_not_running_amps=40))
        self.assertEqual(r.answer["with what the meter did not see"], "500.0 A (40.0 A not running)")
        self.assertEqual(r.answer["existing x 1.25"], "625.1 A")
        self.assertEqual(r.answer["total against the limit"], "750.1 A against the 760 A conductor ampacity (99%)")
        self.assertEqual(r.answer["answer"], "fits")
        # 460.04 + 150 = 610.04; x 1.25 = 762.55; + 125 = 887.55 A, 116.8 percent.
        r = run(ex(load_not_running_amps=150))
        self.assertEqual(r.answer["existing x 1.25"], "762.6 A")
        self.assertEqual(r.answer["total against the limit"], "887.6 A against the 760 A conductor ampacity (117%)")
        self.assertEqual(r.answer["answer"], "does not fit")

    def test_case_14_a_feeder_is_checked_against_its_conductors(self):
        # 150,000 / 706.677 = 212.26 A x 1.10 = 233.49; x 1.25 = 291.86; + 100 not continuous = 391.86 A of 380 A.
        feeder = dict(readings=[v * 150.0 / 314.5 for v in EX["readings"]], service_or_feeder="feeder",
                      rating_amps=400, new_load_continuous="no", **UTIL)
        refused(self, ex(conductor_ampacity_amps=None, **feeder), "Missing input: conductor_ampacity_amps",
                "a feeder's limit is its conductors")
        r = run(ex(conductor_ampacity_amps=380, **feeder))
        self.assertTrue(r.answer["peak"].startswith("212.3 A"))
        self.assertTrue(r.answer["highest phase"].startswith("233.5 A"))
        self.assertEqual(r.answer["existing x 1.25"], "291.9 A")
        self.assertEqual(r.answer["total against the limit"], "391.9 A against the 380 A conductor ampacity (103%)")
        # Without the 10 percent nobody measured: 212.26 x 1.25 + 100 = 365.33 A, under 380. Fits only one way:
        # MARGINAL, clamp the phases.
        self.assertEqual(step(r, "Total without the allowance").result, "365.3 A")
        self.assertTrue(r.answer["answer"].startswith("MARGINAL: fits only one way"))
        self.assertIn("Clamp the three phases at a busy hour", r.answer["answer"])
        # A new load of 150 A, not continuous: 291.86 + 150 = 441.86 A with the allowance, 265.33 + 150 = 415.33 A
        # without it. Over 380 either way: does not fit.
        r = run(ex(conductor_ampacity_amps=380, new_load_amps=150, **feeder))
        self.assertEqual(r.answer["total against the limit"], "441.9 A against the 380 A conductor ampacity (116%)")
        self.assertEqual(step(r, "Total without the allowance").result, "415.3 A")
        self.assertEqual(r.answer["answer"], "does not fit")

    def test_case_15_one_minute_data_with_a_drifting_clock(self):
        # Each minute takes its quarter hour's value; 14:50 to 15:20 on July 16 is flat at 314.5 kW, so any 15 minute
        # window inside reads 314.5 whatever the clock does. The stamps drift up to 3 seconds either way.
        t0 = datetime(2026, 7, 1)
        n = 30 * 1440
        vals, exact, drift = [], [], []
        for i in range(n):
            m = i % 1440
            day = i // 1440
            q = EX["readings"][day * 96 + m // 15]
            if day == 15 and 14 * 60 + 50 <= m < 15 * 60 + 20:
                q = 314.5
            vals.append(q)
            t = t0 + timedelta(minutes=i)
            exact.append(t.strftime("%Y-%m-%d %H:%M:%S"))
            off = 0 if i in (0, n - 1) else (i * 37) % 7 - 3
            drift.append((t + timedelta(seconds=off)).strftime("%Y-%m-%d %H:%M:%S"))
        a = run(ex(readings=vals, timestamps=exact, clamp_time="2026-07-16 15:00:00"))
        b = run(ex(readings=vals, timestamps=drift, clamp_time="2026-07-16 15:00:00"))
        self.assertEqual(a.answer["peak"].split(",")[0], b.answer["peak"].split(",")[0])
        self.assertTrue(a.answer["peak"].startswith("445.0 A"))
        self.assertEqual(a.answer["recording"], "30 days with no hole, the 30 day way")
        self.assertEqual(b.answer["recording"], "30 days with no hole, the 30 day way")

    def test_case_16_a_45_minute_hole_every_day_in_kwh(self):
        gone = [d * 96 + i for d in range(30) for i in (12, 13, 14)]        # 03:00 to 03:30 stamps, every day
        kv, kt = drop(EX["readings"], EX["timestamps"], gone)
        kwh = run(ex(units="kWh", readings=[v / 4.0 for v in kv], timestamps=kt))
        kw = run(ex(readings=kv, timestamps=kt))
        self.assertTrue(kwh.answer["answer"].startswith("MARGINAL: not enough recording to decide"))
        self.assertEqual(kwh.answer["recording"], kw.answer["recording"])
        self.assertEqual(kwh.answer["total against the limit"], kw.answer["total against the limit"])
        self.assertEqual(kwh.answer["holes"], kw.answer["holes"])

    def test_case_17_a_120_240_service_takes_25_percent(self):
        # 30,000 / (240 x 0.85) = 147.06 A on the average leg. x 1.25 = 183.82 A; x 1.25 = 229.78 A.
        r = run(ex(readings=[v * 30.0 / 314.5 for v in EX["readings"]], phase=1, volts=240, rating_amps=400,
                   conductor_ampacity_amps=None, new_load_amps=20, **UTIL))
        self.assertTrue(r.answer["peak"].startswith("147.1 A on the average phase"))
        self.assertEqual(r.answer["highest phase"], "183.8 A, 25 percent, this pack's allowance, not measured")
        self.assertEqual(r.answer["existing x 1.25"], "229.8 A")

    def test_case_18_power_factor_defaults_to_0_80(self):
        # 314,500 / (831.384 x 0.80) = 472.86 A x 1.10 = 520.15; x 1.25 = 650.18; + 125 = 775.18 A, 102 percent.
        r = run(ex(power_factor=None, **UTIL))
        self.assertTrue(r.answer["peak"].startswith("472.9 A on the average phase (314.5 kW at 0.80 power factor)"))
        self.assertTrue(r.answer["highest phase"].startswith("520.1 A"))
        self.assertEqual(r.answer["existing x 1.25"], "650.2 A")
        self.assertEqual(r.answer["total against the limit"], "775.2 A against the 760 A conductor ampacity (102%)")
        # Without the 10 percent nobody measured: 472.86 x 1.25 + 125 = 716.08 A, under 760. Fits only one way.
        self.assertEqual(step(r, "Total without the allowance").result, "716.1 A")
        self.assertTrue(r.answer["answer"].startswith("MARGINAL: fits only one way"))
        r = run(ex(power_factor=1.0, **UTIL))
        self.assertIn("worked at 0.95", step(r, "Power factor").formula)

    def test_case_19_amps_on_one_leg(self):
        # 314.5 A recorded against the leg 2 clamp of 300 A: 4.8 percent off, checked. Clamps average 300, 95 percent
        # of the peak. 314.5 x 320 / 300 = 335.47 A; x 1.25 = 419.33; + 125 = 544.33 A, 71.6 percent.
        leg = dict(units="amps", readings_cover=None, power_factor=None)
        r = run(ex(phase_amps=[280, 300, 320], metered_phase=2, **leg))
        self.assertTrue(r.answer["scale"].startswith("checked against the clamps at 2026-07-16 15:00: 314.5 A recorded, "
                                                     "300.0 A on the clamps"))
        self.assertEqual(r.answer["highest phase"], "335.5 A, measured from the clamps, 6.67 percent over the "
                                                    "metered leg")
        self.assertEqual(r.answer["existing x 1.25"], "419.3 A")
        self.assertEqual(r.answer["total against the limit"], "544.3 A against the 760 A conductor ampacity (72%)")
        self.assertEqual(r.answer["answer"], "fits")
        r = run(ex(phase_amps=None, clamp_time=None, **leg))
        self.assertIn("the recorder's scale was never checked", r.answer["answer"])
        self.assertIn("the recorder sat on one leg and nobody clamped the phases", r.answer["answer"])
        # Clamps at 2 in the morning: the 02:00 reading is 134.4 A against the leg 2 clamp of 134 A, 0.3 percent off,
        # checked. Their average, 134.67 A, is 43 percent of the 314.5 A peak, under 60, so the 10 percent stands:
        # 314.5 x 1.10 = 345.95; x 1.25 = 432.44; + 125 = 557.44 A, 73 percent. MARGINAL: clamp again near the peak.
        r = run(ex(phase_amps=[130, 134, 140], metered_phase=2, clamp_time="2026-07-16 02:00", **leg))
        self.assertTrue(r.answer["scale"].startswith("checked against the clamps at 2026-07-16 02:00: 134.4 A"))
        self.assertEqual(r.answer["total against the limit"], "557.4 A against the 760 A conductor ampacity (73%)")
        self.assertTrue(r.answer["answer"].startswith("MARGINAL: the clamps were read at light load"))
        self.assertIn("Clamp again near the peak", r.answer["answer"])

    def test_case_20_a_year_that_is_one_week_repeated(self):
        week_v = EX["readings"][:7 * 96]
        vals = (week_v * 53)[:365 * 96]
        r = run(ex(readings=vals, timestamps=stamps(datetime(2025, 7, 1), 365 * 96), load_not_running_amps=None,
                   **UTIL))
        self.assertTrue(r.answer["recording"].startswith("a year"))
        self.assertTrue(r.answer["answer"].startswith("MARGINAL: the same week appears more than once"))

    def test_case_21_two_columns_of_one_name_three_phase_and_energy_after_a_gap(self):
        tmp = tempfile.mkdtemp()
        try:
            path = os.path.join(tmp, "two.csv")
            with open(path, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(["Time", "kW", "kW"])
                for v, t in zip(EX["readings"], EX["timestamps"]):
                    w.writerow([t, v, v / 3])
            refused(self, ex(readings=None, timestamps=None, csv_path=path, column="kW", time_column="Time"),
                    "2 columns named 'kW'", "Say which one holds the readings")
        finally:
            shutil.rmtree(tmp)
        refused(self, ex(readings_cover="three phase"), "Three phase names the service", "'total'", "'one phase'")
        # 50 / 0.25 h = 200 kW twice; 100 after a 30 minute spacing, a gap, is worked on 15 minutes: 400 kW.
        r = run(ex(units="kWh", readings=[50, 50, 100],
                   timestamps=["2026-07-01 00:15", "2026-07-01 00:30", "2026-07-01 01:00"], phase_amps=None,
                   clamp_time=None))
        self.assertEqual(step(r, "Highest 15 minute demand").result, "400 kW")
        self.assertEqual(r.answer["holes"], "2026-07-01 00:30 to 2026-07-01 00:45 (15 min)")

    def test_case_22_newest_first_and_day_first(self):
        r = run(ex(readings=EX["readings"][::-1], timestamps=EX["timestamps"][::-1]))
        self.assertEqual(r.answer["total against the limit"], "700.1 A against the 760 A conductor ampacity (92%)")
        self.assertEqual(step(r, "Newest first").result, "turned around")
        dayfirst = stamps(datetime(2026, 7, 1), 2880, fmt="%d/%m/%Y %H:%M")
        r = run(ex(timestamps=dayfirst, clamp_time="16/07/2026 15:00"))
        self.assertEqual(r.answer["total against the limit"], "700.1 A against the 760 A conductor ampacity (92%)")
        self.assertIn("first field over 12", step(r, "Dates read day first").formula)
        self.assertEqual(r.answer["answer"], "fits")

    def test_case_23_a_362_day_year_and_350_days_that_stop_on_july_16(self):
        vals, ts = year_data(362)
        r = run(ex(readings=vals, timestamps=ts, load_not_running_amps=None, **UTIL))
        self.assertIn("362 days, short of the 365-day anniversary", step(r, "Annual dataset").result)
        self.assertIn("short of a full year", r.answer["answer"])
        self.assertTrue(r.answer["answer"].startswith("MARGINAL:"))
        self.assertEqual(check(r, "Recording:").state, "marginal")
        self.assertIn("withheld", r.answer["largest new load that fits"])
        self.assertIn("partial annual dataset", r.figure_svg)
        vals, ts = year_data(350, t0=datetime(2025, 8, 1))
        self.assertTrue(ts[-1].startswith("2026-07-16"))
        r = run(ex(readings=vals, timestamps=ts, load_not_running_amps=None, **UTIL))
        self.assertTrue(r.answer["recording"].startswith("partial annual dataset, 350 days"))
        self.assertIn("15 days short of 365", step(r, "Busy hours").substitution)
        self.assertTrue(r.answer["answer"].startswith("MARGINAL: holes and the days short of a full year take 4.1 "
                                                      "percent of the busy hours"))
        # A full year from 2025-07-01, its peak on July 16, with July 17 from 10:00 to 20:00 gone: 40 rows, 10 hours,
        # far under 1 percent of a year's busy hours. Still MARGINAL: every busy hour of July 17 is missing and the
        # day before it is the peak day.
        full, fts = year_data(365, peak_day=15)
        vals, ts = drop(full, fts, range(16 * 96 + 40, 16 * 96 + 80))
        r = run(ex(readings=vals, timestamps=ts, load_not_running_amps=None, **UTIL))
        self.assertLess(float(step(r, "Busy hours").result.split("%")[0]), 1.0)
        self.assertTrue(r.answer["answer"].startswith("MARGINAL: half or more of the busy hours of 2025-07-17 are "
                                                      "missing, so the peak may sit in that day"))
        self.assertIn("Get that day from the utility, or run it on the twelve monthly bills", r.answer["answer"])
        # The busy hours of that year are 12:00 to 17:00, 360 minutes. The rows stamped 13:00 to 16:45 gone leave a
        # hole from 12:45 to 16:45: 15 + 180 + 45 = 240 busy minutes, half or more, beside the peak day. July 17 peaks
        # at 135 + 179.5 x 0.804 = 279.3 kW, under the 283.05 kW line, so only the half-day rule catches it.
        vals, ts = drop(full, fts, range(16 * 96 + 52, 16 * 96 + 68))
        r = run(ex(readings=vals, timestamps=ts, load_not_running_amps=None, **UTIL))
        self.assertEqual(step(r, "Busy hours").substitution, "12:00, 13:00, 14:00, 15:00, 16:00, 17:00")
        self.assertTrue(r.answer["answer"].startswith("MARGINAL: half or more of the busy hours of 2025-07-17"))
        self.assertEqual(r.answer["total against the limit"], "736.9 A against the 760 A conductor ampacity (97%)")
        # The rows stamped 14:00 to 15:45 gone: 13:45 to 15:45, 120 busy minutes, a third. No doubt from the hole:
        # it fits at the figures, and only the heavy end of the phases nobody measured holds it at MARGINAL.
        vals, ts = drop(full, fts, range(16 * 96 + 56, 16 * 96 + 64))
        r = run(ex(readings=vals, timestamps=ts, load_not_running_amps=None, **UTIL))
        self.assertEqual(check(r, "Holes that could hide the peak").state, "pass")
        fits_at_figures(self, r, EX_HEAVY)
        self.assertNotIn("busy hours of 2025-07-17", r.answer["answer"])

    def test_case_24_a_200_amp_new_load(self):
        # 575.05 + 250 = 825.05 A, 108.6 percent.
        r = run(ex(new_load_amps=200))
        self.assertEqual(r.answer["total against the limit"], "825.1 A against the 760 A conductor ampacity (109%)")
        self.assertEqual(r.answer["answer"], "does not fit")

    def test_case_26_zeros(self):
        # Utility data for a service: three readings at zero at 15:00 on the day after the peak day. That day runs at
        # 0.95: 135 + (310.5 - 135) x 0.95 = 301.7 kW at 14:45, within 10 percent of 314.5 (283.05). The three zeros
        # are a hole right beside it: MARGINAL.
        vals, ts = year_data(365, hot={101: 0.95})
        for i in (101 * 96 + 60, 101 * 96 + 61, 101 * 96 + 62):
            vals[i] = 0.0
        r = run(ex(readings=vals, timestamps=ts, load_not_running_amps=None, **UTIL))
        self.assertTrue(r.answer["answer"].startswith("MARGINAL: a hole from 2025-10-10 14:45 to 2025-10-10 15:30 "
                                                      "sits right beside a window within 10 percent of the peak"))
        # The example as a feeder on 760 A conductors, every night from 22:00 to 05:00 at zero. On a feeder zeros are
        # readings: 30 days, the 30 day way, and the example's 700.1 A.
        nights = list(EX["readings"])
        for dd in range(30):
            for i in list(range(88, 96)) + list(range(0, 20)):
                nights[dd * 96 + i] = 0.0
        feeder = dict(service_or_feeder="feeder", conductor_ampacity_amps=760)
        r = run(ex(readings=nights, **feeder))
        self.assertEqual(r.answer["recording"], "30 days with no hole, the 30 day way")
        self.assertEqual(r.answer["total against the limit"], "700.1 A against the 760 A conductor ampacity (92%)")
        self.assertEqual(r.answer["answer"], "fits")
        # Its last three days at zero: the night of July 27 is at zero from the 22:00 reading (21:45 on) and joins
        # them, so the stretch at zero to the end runs 72 h + 2.25 h = 74.25 h, a hole. 30 d - 74.25 h = 26.9 days
        # covered: a preview.
        for i in range(27 * 96, 30 * 96):
            nights[i] = 0.0
        r = run(ex(readings=nights, **feeder))
        self.assertEqual(r.answer["recording"], "26.9 days covered, a preview")
        self.assertTrue(r.answer["answer"].startswith("MARGINAL: not enough recording to decide"))
        # A feeder is sent to the meter that serves it, if it has one, or to 30 days of recording; never to "the
        # utility" when its data is a recorder's.
        self.assertIn("Get a year of data from the meter that serves this feeder if it has one, or record it for 30 "
                      "days with no hole", r.answer["answer"])
        self.assertNotIn("utility", r.answer["answer"].split("Set the cutoff down")[0].replace(
            "meter that serves", ""))
        # A year of utility data with on-site generation of 100 kW and readings under zero at midday on 200 days.
        # With generation, zeros and readings under zero are readings: a year, and case 12's numbers, 931.5 A.
        vals, ts = year_data(365)
        for dd in [x for x in range(201) if x != 100]:
            vals[dd * 96 + 48] = -20.0
        r = run(ex(readings=vals, timestamps=ts, load_not_running_amps=None, conductor_ampacity_amps=None,
                   onsite_generation_or_peak_shaving="yes", onsite_generation_kw=100, **UTIL))
        self.assertTrue(r.answer["recording"].startswith("a year, 365 days, 100.0 percent covered"))
        self.assertEqual(r.answer["total against the limit"], "931.5 A against the 800 A service rating (116%)")
        self.assertTrue(r.answer["answer"].startswith("does not fit"))
        # The example itself, a recorder on a service, with every night from 01:00 to 04:00 at zero. The busy hours
        # are found first with those zeros as readings, and the nights fall outside them: readings, 30 days, the 30
        # day way, and the example's 700.1 A.
        nights = list(EX["readings"])
        for dd in range(30):
            for i in range(4, 16):
                nights[dd * 96 + i] = 0.0
        r = run(ex(readings=nights))
        self.assertEqual(r.answer["holes"], "none")
        self.assertEqual(r.answer["recording"], "30 days with no hole, the 30 day way")
        self.assertEqual(r.answer["total against the limit"], "700.1 A against the 760 A conductor ampacity (92%)")
        self.assertEqual(r.answer["answer"], "fits")

    def test_case_25_refusals(self):
        for key, val in (("conductor_size", "500"), ("conductor_material", "copper"), ("conductor_sets", 2),
                         ("highest_phase_percent_over_average", 0), ("interval_minutes", 15), ("start_time", "07:00"),
                         ("meter_on_highest_phase", "yes"), ("recorded_in_peak_season", "yes")):
            msg = refused(self, ex(**{key: val}), f"'{key}'", "taken out on purpose")
            self.assertIn(ls.TAKEN_OUT[key], msg)
        refused(self, ex(timestamps=None), "no timestamps", "Give the time of each reading")
        refused(self, ex(new_load_amps=None, new_load_kw=50, new_load_phase=3),
                "Missing input: new_load_power_factor", "decimal")
        refused(self, ex(monthly_demands=[300] * 12), "2 ways", "Give one way only")
        vals = list(EX["readings"])
        vals[100] = -12.0
        refused(self, ex(readings=vals), "below zero", "onsite_generation_or_peak_shaving yes")


class Rules(unittest.TestCase):
    def test_registered_as_a_contract_calculator(self):
        self.assertTrue(ohmni_calc.REGISTRY["load-study"]["contract"])

    def test_notes_and_unknown_inputs_are_refused(self):
        refused(self, ex(note="meter on phase B"), "reads no notes")
        refused(self, ex(_job="x"), "reads no notes")
        refused(self, ex(rating=800), "'rating'", "not one this calculator takes")

    def test_must_haves_are_asked_for(self):
        for key in ("data_source", "units", "phase", "volts", "service_or_feeder", "rating_amps",
                    "onsite_generation_or_peak_shaving", "new_load_continuous", "readings_cover",
                    "load_not_running_amps", "clamp_time"):
            refused(self, ex(**{key: None}), f"Missing input: {key}")
        refused(self, ex(new_load_amps=None), "Missing input: new_load_amps, new_load_kva, or new_load_kw")
        refused(self, ex(readings=None, timestamps=None), "Missing input: readings")
        refused(self, ex(units="amps", readings_cover=None, power_factor=None), "Missing input: metered_phase")
        refused(self, ex(new_load_amps=None, new_load_kva=20, new_load_phase=1), "Missing input: new_load_volts")
        refused(self, ex(readings=None, timestamps=None, monthly_demands=[300] * 12, **UTIL),
                "Missing input: demand_interval_minutes")

    def test_bills_are_utility_data(self):
        refused(self, ex(readings=None, timestamps=None, monthly_demands=[300] * 12, demand_interval_minutes=15,
                         phase_amps=None, clamp_time=None), "Bills are utility data")
        refused(self, ex(readings=None, timestamps=None, monthly_demands=[300] * 12, demand_interval_minutes=20,
                         **UTIL), "15, 30, or 60")

    def test_clamp_time_has_to_be_inside_the_recording(self):
        refused(self, ex(clamp_time="2026-08-15 12:00"), "outside the recording")

    def test_a_preview_shows_no_pass_but_a_failure_stays_a_failure(self):
        week = 7 * 96
        r = run(ex(readings=EX["readings"][:week], timestamps=EX["timestamps"][:week], clamp_time="2026-07-03 15:00"))
        self.assertTrue(r.answer["answer"].startswith("MARGINAL: not enough recording to decide"))
        self.assertFalse(any(c.state == "pass" for c in r.checks))
        r = run(ex(readings=EX["readings"][:week], timestamps=EX["timestamps"][:week], new_load_amps=300,
                   clamp_time="2026-07-03 15:00"))
        self.assertTrue(r.answer["answer"].startswith("does not fit"))
        self.assertEqual(check(r, "Total against the limit").state, "fail")
        self.assertFalse(any(c.state == "pass" for c in r.checks))

    def test_one_zero_rule_for_every_source(self):
        # The example's busy hours (the top 5 percent of its windows that carry load) are afternoon hours. An hour at
        # zero at 02:00 on July 4, one night only: not routine, but outside the busy hours and nowhere near the peak,
        # so it is a reading.
        vals = list(EX["readings"])
        for i in range(3 * 96 + 8, 3 * 96 + 12):
            vals[i] = 0.0
        for src in ({}, UTIL, dict(service_or_feeder="feeder")):
            r = run(ex(readings=vals, **src))
            self.assertEqual(r.answer["holes"], "none", src)
        # 45 minutes at zero at 15:00 on July 4 is in the busy hours on one date only: not routine, a hole, whatever
        # the source and whatever its length.
        vals = list(EX["readings"])
        for i in range(3 * 96 + 60, 3 * 96 + 63):
            vals[i] = 0.0
        for src in ({}, UTIL, dict(service_or_feeder="feeder")):
            r = run(ex(readings=vals, **src))
            self.assertEqual(r.answer["holes"], "2026-07-04 14:45 to 2026-07-04 15:30 (45 min)", src)
            self.assertIn("1 in the busy hours, not routine", step(r, "Holes").substitution)
        # A run from 02:00 to 15:45 on July 4 covers 165 of the 240 busy minutes (13:00 to 16:00), half or more:
        # a half-dark day. Its zeros count toward the recording, and the date is a doubt.
        vals = list(EX["readings"])
        for i in range(3 * 96 + 8, 3 * 96 + 64):
            vals[i] = 0.0
        r = run(ex(readings=vals))
        self.assertEqual(r.answer["holes"], "none")
        self.assertIn("2026-07-04 reads zero on half or more of its busy hours", r.answer["answer"])
        # From 02:00 to 13:45 it covers 45 of them, under half: the stretch's part that is not routine is a hole.
        vals = list(EX["readings"])
        for i in range(3 * 96 + 8, 3 * 96 + 56):
            vals[i] = 0.0
        self.assertIn("2026-07-04 01:45 to 2026-07-04 13:45", run(ex(readings=vals)).answer["holes"])
        # Zeros for the last three days, running to the end: a hole, and a preview that names the way out.
        vals = list(EX["readings"])
        for i in range(27 * 96, 30 * 96):
            vals[i] = 0.0
        r = run(ex(readings=vals))
        self.assertIn("2026-07-27 23:45 to 2026-07-30 23:45", r.answer["holes"])
        self.assertTrue(r.answer["answer"].startswith("MARGINAL: not enough recording to decide"))
        self.assertIn("Set the cutoff down, or use the utility's data", r.answer["answer"])
        # A stretch at zero over 7 days is a hole by its length, the first rule checked: July 2 23:45 to July 10 11:45.
        vals = list(EX["readings"])
        for i in range(2 * 96, 9 * 96 + 48):
            vals[i] = 0.0
        r = run(ex(readings=vals))
        self.assertIn("2026-07-02 23:45 to 2026-07-10 11:45 (7.5 days)", r.answer["holes"])
        self.assertIn("1 over 7 days", step(r, "Holes").substitution)
        # Every night from 22:00 to 05:00 at zero is routine on every source, including a utility's data for a
        # service, which used to make every zero a hole.
        nights = list(EX["readings"])
        for dd in range(30):
            for i in list(range(88, 96)) + list(range(0, 20)):
                nights[dd * 96 + i] = 0.0
        r = run(ex(readings=nights, **UTIL))
        self.assertEqual(r.answer["holes"], "none")
        fits_at_figures(self, r, EX_HEAVY)
        # With on-site generation a reading under zero is a reading, and a zero follows the same rule as any other:
        # the 45 minutes at 15:00 are a hole there too.
        vals, ts = year_data(365)
        for i in range(3 * 96 + 60, 3 * 96 + 63):
            vals[i] = 0.0
        r = run(ex(readings=vals, timestamps=ts, load_not_running_amps=None, conductor_ampacity_amps=None,
                   onsite_generation_or_peak_shaving="yes", onsite_generation_kw=100, **UTIL))
        self.assertEqual(r.answer["holes"], "2025-07-04 14:45 to 2025-07-04 15:30 (45 min)")
        # Every reading at zero is refused: there is no load to study.
        refused(self, ex(readings=[0.0] * len(EX["readings"])), "Every reading is at zero or under")

    def test_a_short_run_between_two_holes_is_still_used(self):
        # Two readings standing alone between two holes on the peak day: 15:00 and 15:15 are kept and the rest of
        # 13:00 to 17:00 is gone. Their own time is a window, so the 314.5 kW still counts.
        gone = [i for i in range(15 * 96 + 52, 15 * 96 + 68) if i not in (15 * 96 + 60, 15 * 96 + 61)]
        v, t = drop(EX["readings"], EX["timestamps"], gone)
        r = run(ex(readings=v, timestamps=t))
        self.assertTrue(r.answer["peak"].startswith("445.0 A"))

    def test_the_clocks_going_back_is_not_a_repeat_and_spring_still_counts_30_days(self):
        t0 = datetime(2026, 3, 1)
        times = [t0 + timedelta(minutes=15 * i) for i in range(30 * 96)]
        times = [t for t in times if not (t.date() == datetime(2026, 3, 8).date() and t.hour == 2)]
        vals = [EX["readings"][i] for i in range(len(times))]
        r = run(ex(readings=vals, timestamps=[t.strftime("%Y-%m-%d %H:%M") for t in times],
                   clamp_time="2026-03-16 15:00", phase_amps=[430, 445, 460]))
        self.assertEqual(r.answer["recording"], "30 days with no hole, the 30 day way")
        ts = list(EX["timestamps"])
        ts[6] = ts[5]
        refused(self, ex(timestamps=ts), "same time as the one before it")
        ts = list(EX["timestamps"])
        ts[5] = "2026-07-01T01:15-05:00"
        refused(self, ex(timestamps=ts), "may not be mixed")

    def test_times_with_a_zone_name_the_zone(self):
        ts = [(datetime(2026, 7, 1) + timedelta(minutes=15 * i)).strftime("%Y-%m-%dT%H:%M") + "-05:00"
              for i in range(2880)]
        r = run(ex(timestamps=ts, clamp_time="2026-07-16T15:00-05:00"))
        self.assertIn("at 2026-07-16 15:00 (UTC-05:00)", r.answer["peak"])
        self.assertEqual(r.answer["answer"], "fits")

    def test_new_load_forms(self):
        r = run(ex(new_load_amps=None, new_load_kva=50, new_load_phase=3, new_load_continuous="no"))
        self.assertEqual(step(r, "New load in amps").result, "60.1 A")
        r = run(ex(new_load_amps=None, new_load_kw=20, new_load_power_factor=0.9, new_load_phase=1,
                   new_load_volts=277, new_load_continuous="no"))
        self.assertEqual(step(r, "New load in amps").result, "80.2 A")
        refused(self, ex(new_load_amps=None, new_load_kva=20, new_load_phase=1, new_load_volts=600),
                "more than the system voltage")
        refused(self, ex(new_load_amps=50, new_load_kva=20), "2 ways")

    def test_slips_are_refused(self):
        refused(self, ex(power_factor=85), "0.85")
        refused(self, ex(volts=277), "line to line: 480")
        refused(self, ex(units="kVAR"), "reactive")
        refused(self, ex(rating_amps=10), "15 to 6,000")
        refused(self, ex(timestamps=EX["timestamps"][:-1]), "two lists the same length")
        refused(self, ex(readings="1,2,3"), "one piece of text")
        refused(self, ex(data_source="my cousin"), "'utility' or 'recorder'")
        refused(self, ex(service_or_feeder="panel"), "'service' or 'feeder'")
        refused(self, ex(phase_amps=[400, 420]), "3 clamp reading(s)")
        refused(self, ex(metered_phase=2), "metered_phase is for readings in amps")
        vals = list(EX["readings"])
        vals[3] = "281,6"
        refused(self, ex(readings=vals), "A comma only goes between thousands")

    def test_the_fixed_figures_print_as_keyed_tables(self):
        r = run(ex())
        for t in ("load_study_rule", "load_study_continuous_new_load", "load_study_phase_allowance",
                  "load_study_scale_check", "load_study_year", "load_study_holes", "load_study_coarse_raise",
                  "load_study_power_factor"):
            self.assertIn(t, r.tables_used)
            self.assertIn(t, r.to_dict()["table_status"])
        self.assertEqual(tables.TABLES["load_study_rule"]["basis"], "rule")
        self.assertIn("220.87", tables.TABLES["load_study_rule"]["believed_to_match"])
        for t in ("load_study_continuous_new_load", "load_study_phase_allowance", "load_study_scale_check",
                  "load_study_year", "load_study_holes", "load_study_coarse_raise", "load_study_power_factor"):
            self.assertEqual(tables.TABLES[t]["basis"], "product")
            self.assertIn("pack's own", tables.TABLES[t]["believed_to_match"])
        v = tables.TABLES
        self.assertEqual(v["load_study_phase_allowance"]["values"]["percent over, everywhere else"], 10)
        self.assertEqual(v["load_study_phase_allowance"]["values"]["percent over, 120/240 and 220 to 250 V "
                                                                   "three-phase"], 25)
        self.assertEqual(v["load_study_phase_allowance"]["values"]["clamps set it at or over, percent of the recorded "
                                                                   "peak"], 60)
        self.assertEqual(v["load_study_scale_check"]["values"]["recording within, percent of the clamps"], 15)
        self.assertEqual(v["load_study_year"]["values"]["least span, days"], 350)
        self.assertEqual(v["load_study_holes"]["values"]["gap: spacing over, times the interval"], 1.5)
        self.assertEqual(v["load_study_holes"]["values"]["frozen stretch, hours"], 24)
        self.assertEqual(v["load_study_coarse_raise"]["values"]["over 30 up to 60 minutes, percent"], 15)
        self.assertEqual(v["load_study_power_factor"]["values"]["when not given"], 0.80)

    def test_words_stay_plain(self):
        for d in (ex(), ex(new_load_amps=200), ex(phase_amps=None, clamp_time=None)):
            text = run(d).worksheet().lower()
            for word in ("safe", "legal", "passes inspection"):
                self.assertNotIn(word, text)
        for path in (PACK / "calc_load_study.py", PACK / "skills" / "load-study" / "SKILL.md",
                     Path(__file__)):
            body = path.read_text(encoding="utf-8")
            self.assertNotIn(chr(0x2014), body)
            self.assertNotIn(chr(0x2013), body)

    def test_every_marginal_reason_says_how_to_clear_it(self):
        jobs = picture_jobs()
        for name, d in jobs.items():
            r = run(d)
            if not r.answer["answer"].startswith("MARGINAL"):
                continue
            for reason in r.answer["answer"][len("MARGINAL: "):].split("; "):
                self.assertTrue(any(w in reason.lower() for w in ("get ", "clamp", "give ", "measure", "fill",
                                                                   "record again", "check ")), (name, reason))

    def test_talk_and_skill_ask_without_assuming_or_doing_arithmetic(self):
        talk = " ".join(ls.TALK).lower()
        for phrase in ("utility's revenue meter", "recorder", "a year of interval data", "clamp each phase",
                       "date and time", "which leg", "pass through the point", "solar, a generator", "battery",
                       "rating in kw", "not running", "meter multiplier", "in amps", "service or a feeder", "ampacity", "highest demand at "
                       "any hour", "not the on-peak figure", "demand interval", "read it back", "volts line to line",
                       "one of them only", "continuous", "as a decimal"):
            self.assertIn(phrase, talk)
        skill = (PACK / "skills" / "load-study" / "SKILL.md").read_text(encoding="utf-8").lower()
        for text in (talk, skill):
            for bad in ("assume", "divide", "multiply", "convert it", "add it up", "work out the percent"):
                self.assertNotIn(bad, text)
        for phrase in ("data_source", "phase_amps", "clamp_time", "metered_phase", "load_not_running_amps",
                       "onsite_generation_kw", "service_or_feeder", "demand_interval_minutes", "taken out", "marginal",
                       "never do the arithmetic"):
            self.assertIn(phrase, skill)


class SecondRead(unittest.TestCase):
    """The second read's findings, on the reader's own saved inputs and on hand cases 26b, 27, and 28."""

    def test_case_26b_zeros_filled_into_the_peak_are_holes_on_every_source(self):
        # Utility data on a feeder (U2) and a small array (U3): the peak afternoon at zero, one date only, in the
        # busy hours. A hole, and half of July 16's busy hours missing beside July 15: MARGINAL. Each was a clean fit
        # with "holes: none"; the true data does not fit.
        for name, total, truth in (("p3j_feeder_utility_peak_day_zero_filled", "641.9 A against the 760 A conductor "
                                    "ampacity (84%)", "p3k_feeder_utility_true"),
                                   ("p11e_small_solar_peak_afternoon_zero_filled", "727.4 A against the 800 A service "
                                    "rating (91%)", "p11d_small_solar_true")):
            # The zeros cover every busy hour of July 16 (12:00 to 16:00): a dark day, counted toward the year, and
            # always a doubt: MARGINAL.
            r = run(saved(name))
            self.assertEqual(r.answer["holes"], "none", name)
            self.assertTrue(r.answer["answer"].startswith("MARGINAL:"), name)
            self.assertIn("2025-07-16 reads zero on every busy hour. The load never came on that day",
                          r.answer["answer"], name)
            self.assertIn("Get that day from the utility, or run it on the twelve monthly bills, whose demand figure "
                          "has no holes", r.answer["answer"])
            self.assertEqual(r.answer["total against the limit"], total)
            full = saved(truth)
            if truth == "p11d_small_solar_true":
                # Both solar files have a second issue. 324.7 A at the clamp time conflicts with 445 A.
                # The working allowance is 10%, and even the full data cannot establish phase balance.
                self.assertIn("324.7 A recorded, 445.0 A on the clamps", r.answer["scale"])
                unresolved = run(full)
                self.assertTrue(unresolved.answer["answer"].startswith("MARGINAL"))
                self.assertIn("838.5 A", unresolved.answer["total against the limit"])
                # Control with aligned, synthetic clamps. The peak still overloads the service at 801.2 A.
                full = dict(full, phase_amps=[314, 325, 335])
            self.assertTrue(run(full).answer["answer"].startswith("does not fit"))
        # A recorder's 55 minutes at zero at the peak (U4): a hole, and the 31 days break at it.
        r = run(saved("p4_recorder_zero_55min_on_at_peak"))
        self.assertEqual(r.answer["holes"], "2026-07-16 14:00 to 2026-07-16 14:55 (55 min)")
        self.assertEqual(r.answer["recording"], "31 days covered, a preview")
        self.assertEqual(r.answer["total against the limit"], "729.7 A against the 800 A service rating (91%)")
        # A feeder's recorder at zero for three days in the middle (U5): July 15, 16, and 17 are dark days, counted,
        # and the doubt. It does not fit.
        r = run(saved("p13a_feeder_recorder_ct_off_3_days_mid"))
        self.assertEqual(step(r, "Dark days").result, "3 dark or half-dark day(s)")
        self.assertIn("(2 more day(s) like it)", r.answer["answer"])
        self.assertIn("Use the data of the meter that serves this feeder if it has one, or record again",
                      r.answer["answer"])
        self.assertEqual(r.answer["recording"], "31 days with no hole, the 30 day way")
        self.assertTrue(r.answer["answer"].startswith("does not fit. Also in doubt: 2026-07-15 reads zero on every busy "
                                                      "hour"))
        self.assertEqual(r.answer["total against the limit"], "439.4 A against the 380 A conductor ampacity (116%)")

    def test_case_26b_routine_zeros_are_readings(self):
        # An office closed nights and weekends (H2), a church busy two mornings a week, and a lighting service by
        # day on a year of utility data (H3): every zero routine. Each was a preview.
        for name, rec, total in (
                ("p6b_quiet_office_zero_nights_and_weekends", "33 days with no hole, the 30 day way",
                 "194.7 A against the 200 A service rating (97%)"),
                ("p5a_church_recorder_zero_weekdays", "35 days with no hole, the 30 day way",
                 "359.6 A against the 400 A service rating (90%)"),
                ("p2c_lot_lights_utility_year_kwh_fits", "a year, 365 days, 100.0 percent covered",
                 "140.8 A against the 200 A service rating (70%)")):
            r = run(saved(name))
            self.assertEqual(r.answer["holes"], "none", name)
            self.assertEqual(r.answer["recording"], rec, name)
            self.assertEqual(r.answer["total against the limit"], total, name)
            if name.startswith("p2c"):
                # Its zeros are readings. Nobody clamped its legs: 66.11 A x 2 x 1.25 + 37.5 = 202.8 A at the worst
                # case on a 120/240 service, over 200 A: MARGINAL, clamp both legs.
                fits_at_figures(self, r, "202.8 A")
                self.assertIn("Clamp both legs at a busy hour", r.answer["answer"])
            else:
                self.assertEqual(r.answer["answer"], "fits", name)
        # The church's busy hours are its Sunday mornings, not midnight: zero windows are left out of the count.
        r = run(saved("p5a_church_recorder_zero_weekdays"))
        self.assertEqual(step(r, "Busy hours").substitution, "08:00, 09:00, 11:00, 12:00")

    def test_case_26b_a_week_dark_is_a_hole_whatever_the_schedule(self):
        # A church busy only Sunday 8 to 1: dark 6.79 days a week, every zero routine, under 7 days: readings.
        # 73.40 kW = 226.4 A; clamps 5 percent over, 237.7 A; x 1.25 + 37.5 = 334.6 A.
        r = run(saved("s7a_church_sunday_only"))
        self.assertEqual(r.answer["holes"], "none")
        self.assertEqual(r.answer["recording"], "35 days with no hole, the 30 day way")
        self.assertEqual(r.answer["total against the limit"], "334.6 A against the 400 A service rating (84%)")
        self.assertEqual(r.answer["answer"], "fits")
        # A recorder off for 21 days of 35: each weekday slot reads zero in 3 of its 5 weeks, so every zero is
        # routine, and only the 7 day rule catches it. A hole, 14 days covered, a preview.
        r = run(saved("s7b_recorder_off_21_of_35_days"))
        self.assertEqual(r.answer["holes"], "2026-07-08 00:00 to 2026-07-29 00:00 (21 days)")
        self.assertEqual(step(r, "Holes").substitution, "1 hole(s), 1 of them stretches at zero: 1 over 7 days")
        self.assertEqual(r.answer["recording"], "14 days covered, a preview")
        self.assertTrue(r.answer["answer"].startswith("MARGINAL: not enough recording to decide"))
        self.assertEqual(r.answer["total against the limit"], "336.0 A against the 400 A service rating (84%)")

    def test_closing_n1_n2_a_day_the_load_never_came_on(self):
        # A quiet office closed for a holiday (July 3, then Labor Day) and a feeder whose units sit off on cool days:
        # each dark day counts toward the recording, and with a day beside it near the peak it is the doubt that says
        # both things it can be. Each was a preview.
        for name, day, total in (("c1b_quiet_office_july3_closed", "2026-07-03", "194.7 A against the 200 A service "
                                  "rating (97%)"),
                                 ("c1c_quiet_office_labor_day", "2026-09-07", "194.9 A against the 200 A service "
                                  "rating (97%)")):
            r = run(saved(name))
            self.assertEqual(r.answer["holes"], "none", name)
            self.assertEqual(r.answer["recording"], "33 days with no hole, the 30 day way", name)
            self.assertEqual(r.answer["total against the limit"], total)
            self.assertTrue(r.answer["answer"].startswith(f"MARGINAL: {day} reads zero on every busy hour"), name)
            self.assertIn("The load never came on that day. If the building or the equipment was off, the peak is not "
                          "in it. If the recorder or the data was off, it may be. Use the utility's data, or record "
                          "again", r.answer["answer"])
        self.assertEqual(run(saved("c1a_quiet_office_no_holiday")).answer["answer"], "fits")
        r = run(saved("c5a_rtu_feeder_no_cycling"))
        self.assertEqual(r.answer["recording"], "32 days with no hole, the 30 day way")
        self.assertEqual(step(r, "Dark days").result, "12 dark or half-dark day(s)")
        self.assertIn("(11 more day(s) like it)", r.answer["answer"])
        # Zeros over part of a busy day are still a hole, and the reason names the load switched off too.
        r = run(saved("c4_zeros_jul17_1200_1445"))
        self.assertEqual(r.answer["holes"], "2025-07-17 12:00 to 2025-07-17 14:45 (2.8 h)")
        self.assertTrue(r.answer["answer"].startswith("MARGINAL: a hole from 2025-07-17 12:00"))
        r = run(saved("p4_recorder_zero_55min_on_at_peak"))
        self.assertIn("an outage, a lead off, a low cutoff, or the load switched off", r.answer["answer"])

    def test_case_26c_a_dark_day_is_always_a_doubt(self):
        # A lone hot day (1.00) between two cool days (0.60), its busy afternoon zero-filled from 12:00 to 18:00. The
        # days beside it are not near the peak, and still it is the doubt: the zeros may hide the year's peak. The
        # true data is 786.9 A; with the zeros the remaining peak gives 748.8 A, which would fit clean.
        r = run(saved("dark_day_risk_lone_hot_day_zero_filled"))
        self.assertEqual(r.answer["holes"], "none")
        self.assertEqual(r.answer["total against the limit"], "748.8 A against the 760 A conductor ampacity (99%)")
        self.assertTrue(r.answer["answer"].startswith("MARGINAL: 2025-10-09 reads zero on every busy hour. The load "
                                                      "never came on that day. If the building or the equipment was "
                                                      "off, the peak is not in it. If the recorder or the data was off, "
                                                      "it may be. Get that day from the utility, or run it on the "
                                                      "twelve monthly bills"))
        self.assertEqual(check(r, "Total against the limit").state, "marginal")

    def test_closing2_p1_p2_half_a_busy_day_at_zero_is_always_a_doubt(self):
        # A day with most but not all of its busy hours zero-filled used to fit clean at 716.8 A; the true data is
        # 801.8 A against 800 A. Half or more of the busy hours at zero that is not routine: a doubt, always.
        r = run(saved("d1b_fill_oct9_1200_1800"))
        self.assertTrue(r.answer["answer"].startswith("MARGINAL: 2025-10-09 reads zero on half or more of its busy "
                                                      "hours. The load never came on that day"))
        self.assertEqual(r.answer["total against the limit"], "716.8 A against the 800 A service rating (90%)")
        self.assertEqual(run(saved("d1b_true_172")).answer["answer"], "does not fit")
        # Units that stop early on mild days, and an office that closed at 14:00: counted, and the doubt.
        r = run(saved("d2a_rtu_feeder_mild_days_stop_early"))
        self.assertEqual(r.answer["recording"], "32 days with no hole, the 30 day way")
        self.assertTrue(r.answer["answer"].startswith("MARGINAL: 2026-09-04 reads zero on every busy hour"))
        self.assertIn("record again on days the equipment runs, or give 30 days of the recording that leave that day "
                      "out", r.answer["answer"])
        r = run(saved("d3_quiet_office_early_close_jul2_1400"))
        self.assertEqual(r.answer["recording"], "33 days with no hole, the 30 day way")
        self.assertTrue(r.answer["answer"].startswith("MARGINAL: 2026-07-02 reads zero on half or more of its busy "
                                                      "hours"))
        self.assertIn("Use the utility's data, or record again, or give 30 days of the recording that leave that day "
                      "out", r.answer["answer"])
        # The way out it names runs: the c1b office given without July 1 to 3 fits.
        self.assertEqual(run(saved("d6_c1b_given_without_july_1_to_3")).answer["answer"], "fits")

    def test_confirm_q1_stray_night_zeros_do_not_make_a_closed_sunday_a_doubt(self):
        # The confirming read (2026-11-20). A store dark every Sunday, with a night load that flickers at the meter's
        # cutoff: the stray night zeros are not routine, and used to make each routine Sunday a half-dark day.
        r = run(saved("q1_store_closed_sundays_nights_flicker"))
        self.assertNotIn("MARGINAL", r.answer["answer"])
        self.assertFalse(any(c.state != "pass" for c in r.checks))

    def test_closing2_p3_ten_days_zero_filled_keeps_the_bills(self):
        # A 10 day zero-fill in May on a year of utility data: no calendar month at zero, so the bills still run.
        r = run(saved("d4c_office_year_10_day_zero_fill_may"))
        self.assertIn("2025-05-04 23:45 to 2025-05-14 23:45 (10 days)", r.answer["holes"])
        self.assertIn("run it on the twelve monthly bills", r.answer["answer"])
        self.assertNotIn("in the season it runs", r.answer["answer"])
        # Its bills: 315.06 kW at 0.90 = 421.06 A x 1.10 x 1.25 + 75 = 654.0 A fits; worst case x 3: 1,654.0 A.
        fits_at_figures(self, run(saved("d4d_same_office_as_bills")), "1,654.0 A")
        # The season words stay for a service off for a season.
        self.assertIn("in the season it runs", run(saved("c2f_seasonal_service_utility_year")).answer["answer"])

    def test_closing_n3_n4_a_season_off_and_a_photocell(self):
        # A service off from November to March: two stretches over 7 days, the whole of each a hole, and the way out
        # is what will run. Since the outside review its bills run too: five months at zero as one run across the
        # year end, seven live, a season off.
        r = run(saved("c2f_seasonal_service_utility_year"))
        self.assertIn("2025-01-01 00:00 to 2025-03-31 23:45 (90 days)", r.answer["holes"])
        self.assertIn("A stretch at zero runs over 7 days: a season off. Run it on the twelve monthly bills, which take "
                      "a season off, or record 30 days in the season it runs and give what was not running as "
                      "load_not_running_amps", r.answer["answer"])
        r = run(dict(saved("c2f_seasonal_service_utility_year"), readings=None, timestamps=None,
                     monthly_demands=[0, 0, 0, 30, 35, 40, 44, 42, 38, 30, 0, 0], demand_interval_minutes=15))
        self.assertEqual(step(r, "A season off").substitution, "months 1, 2, 3, 11, 12 at zero")
        self.assertFalse(has_step(r, "Dark days"))
        # A photocell lighting service: MARGINAL on its dusk and dawn holes, a year. Its twelve bills clear the holes;
        # nobody clamped its legs, so they leave the worst case of the split: 66.11 A x 2 x 1.25 + 37.5 = 202.8 A.
        r = run(saved("c2e_photocell_lot_utility_year"))
        self.assertEqual(r.answer["recording"], "a year, 365 days, 95.4 percent covered")
        self.assertTrue(r.answer["answer"].startswith("MARGINAL: "))
        fits_at_figures(self, run(saved("c2b_photocell_lot_bills")), "202.8 A")

    def test_closing_n5_clamps_that_imply_under_0_80(self):
        # Clamps at the peak that imply 0.68: the study is worked at 0.68, and the answer says so.
        r = run(saved("c3f_pf095_reads_low_x0_72"))
        self.assertEqual(step(r, "Power factor").result, "0.68")
        self.assertIn("the clamps imply a power factor of 0.68, and it is worked at 0.68", r.answer["scale"])
        r = run(saved("c3b_pf095_true_scale"))
        self.assertIn("the clamps imply a power factor of 0.95, and it is worked at 0.95", r.answer["scale"])

    def test_u1_half_a_busy_day_missing_beside_the_peak(self):
        r = run(saved("p8c_rows_gone_jul17_1200_1700"))
        self.assertTrue(r.answer["answer"].startswith("MARGINAL: half or more of the busy hours of 2025-07-17 are "
                                                      "missing, so the peak may sit in that day"))
        self.assertEqual(run(saved("p8c_true_with_clamps")).answer["answer"], "does not fit")

    def test_h4_an_outage_beside_the_peak_names_the_bills(self):
        r = run(saved("p9_outage_heatwave_zeros"))
        self.assertTrue(r.answer["answer"].startswith("MARGINAL: a hole from 2025-07-15 15:00 to 2025-07-15 16:30 "
                                                      "sits right beside a window within 10 percent of the peak"))
        self.assertIn("Get those hours from the utility, or run it on the twelve monthly bills, whose demand figure "
                      "has no holes", r.answer["answer"])
        self.assertIn("run it on the twelve monthly bills", check(r, "Holes that could hide the peak").detail)

    def test_case_27_the_scale_on_kw_with_no_power_factor(self):
        # Clamps read at the peak measured the amps, so the study is worked at the power factor they imply, capped at
        # 1.0. 430, 445, 460 carry 445 x 0.8314 = 369.97 kVA; 314.5 / 369.97 = 0.85. The peak is then 445.0 A, the
        # highest phase 460.0 A; x 1.25 + 125 = 700.0 A.
        r = run(ex(power_factor=None))
        self.assertEqual(step(r, "Power factor").substitution, "314.5 / 369.97 = 0.85")
        self.assertEqual(r.answer["total against the limit"], "700.0 A against the 760 A conductor ampacity (92%)")
        self.assertEqual(r.answer["answer"], "fits")
        # A building at 0.95: clamps 386, 398, 410. 314.5 / 330.89 = 0.95: highest 410 A x 1.25 + 125 = 637.5 A.
        r = run(ex(power_factor=None, phase_amps=[386, 398, 410]))
        self.assertEqual(r.answer["total against the limit"], "637.5 A against the 760 A conductor ampacity (84%)")
        self.assertIn("the clamps imply a power factor of 0.95, and it is worked at 0.95", r.answer["scale"])
        # 300, 310, 320: an implied 1.22, over 1.05: the scale doubt. Worked at the cap, 1.00: 314.5 / 0.8314 =
        # 378.3 A x 1.10 x 1.25 + 125 = 645.1 A. Contradictory clamps cannot set the phase ratio.
        r = run(ex(power_factor=None, phase_amps=[300, 310, 320]))
        self.assertTrue(r.answer["answer"].startswith("MARGINAL: the recorder reads 314.5 kW at the clamp time, and the "
                                                      "clamps carry 257.73 kVA: a power factor of 1.22, over 1.05. The "
                                                      "recorder reads more power than the clamps can carry"))
        self.assertEqual(r.answer["total against the limit"], "645.1 A against the 760 A conductor ampacity (84.9%)")
        self.assertIn("not measured", r.answer["highest phase"])
        # Halved readings: the clamps cannot tell a recorder reading low from a low power factor, and either way the
        # amps are the clamps'. 157.25 / 369.97 = 0.43; the peak is 445.0 A again, and 700.0 A.
        r = run(ex(power_factor=None, readings=[v / 2.0 for v in EX["readings"]]))
        self.assertEqual(r.answer["total against the limit"], "700.0 A against the 760 A conductor ampacity (92%)")
        # With a power factor given the check is 15 percent both ways, and reading high names the power factor.
        r = run(ex(phase_amps=[300, 310, 320]))
        self.assertIn("If the power factor given, 0.85, is lower than the building's", r.answer["answer"])
        # The reader's p1a: a building at 0.95, clamps 417, 429.8, 442.7 at the peak: 0.95, 442.7 x 1.25 + 75 = 628.4 A.
        r = run(saved("p1a_recorder_kw_no_pf_real_pf_095"))
        self.assertEqual(r.answer["answer"], "fits")
        self.assertEqual(r.answer["total against the limit"], "628.4 A against the 800 A service rating (79%)")
        self.assertTrue(run(saved("p1c_recorder_kw_no_pf_real_pf_093")).answer["scale"].startswith("checked"))

    def test_case_28_two_unmeasured_figures_stacked(self):
        # 208Y/120, so the phase allowance not measured is 20 percent.
        # 84,000 / (1.732 x 208 x 0.80) = 291.45 A. x 1.20 x 1.10 x 1.25 + 25 = 505.9 A; without both 389.3 A.
        r = run(saved("p12b_restaurant_bills_30"))
        self.assertEqual(r.answer["total against the limit"], "505.9 A against the 400 A service rating (126%)")
        self.assertEqual(step(r, "Total without the allowance").result, "425.7 A")   # x 1.10 x 1.25 + 25
        self.assertEqual(step(r, "Total without the raise").result, "462.2 A")       # x 1.20 x 1.25 + 25
        self.assertEqual(step(r, "Total without both").result, "389.3 A")
        # The power factor alone no longer brings it under: 233.16 x 1.20 x 1.10 x 1.25 + 25 = 409.7 A. So the
        # reason asks for all three readings.
        self.assertEqual(r.answer["answer"], "MARGINAL: fits only one way. Clamp the three phases at a busy hour and "
                                             "give me the readings. Get the utility's 15 minute interval data, or "
                                             "bills on a 15 minute demand. Give the power factor off the bill, or "
                                             "readings in kVA or amps. It is 505.9 A as worked, and 389.3 A without "
                                             "the split between the phases and the coarse data")
        self.assertEqual(check(r, "Total against the limit").state, "marginal")


class AstraReview(unittest.TestCase):
    """The outside review by GPT-6 Astra (2026-11-20)."""

    BASE = dict(phase=3, volts=480, service_or_feeder="service", onsite_generation_or_peak_shaving="no",
                new_load_continuous="yes")

    def test_a_recording_that_reads_under_the_clamps_carries_the_gap_to_the_verdict(self):
        # 100 A recorded, 111.1 A on the clamps, inside the 15 percent. 100 x 1.25 + 15 x 1.25 = 143.8 A fits 150 A.
        # At the clamps' scale: 111.1 x 1.25 + 18.75 = 157.6 A, over. So it fits only if the recorder reads right.
        d = dict(self.BASE, rating_amps=150, new_load_amps=15, data_source="recorder", units="amps",
                 readings=[100] * 2880, timestamps=stamps(datetime(2025, 7, 1), 2880), metered_phase=1,
                 phase_amps=[1000 / 9.0] * 3, clamp_time="2025-07-01 13:00", load_not_running_amps=0)
        r = run(d)
        self.assertTrue(r.answer["answer"].startswith("MARGINAL: fits only if the recorder reads right"))
        self.assertIn("157.6 A", r.answer["answer"])
        self.assertEqual(run(dict(d, rating_amps=200)).answer["answer"], "fits")
        self.assertEqual(run(dict(d, phase_amps=[100, 100, 100])).answer["answer"], "fits")

    def test_a_dead_phase_on_the_clamps_runs(self):
        d = dict(self.BASE, rating_amps=200, new_load_amps=20, data_source="utility", units="kVA",
                 demand_interval_minutes=15, monthly_demands=[55.42562584220407 - 11 + i for i in range(12)])
        r = run(dict(d, phase_amps=[0, 100, 100]))
        self.assertEqual(r.answer["answer"], "fits")
        self.assertEqual(r.answer["total against the limit"], "150.0 A against the 200 A service rating (75%)")
        refused(self, dict(d, phase_amps=[0, 0, 0]), "Every clamp reading in phase_amps is zero")
        refused(self, dict(d, phase_amps=[-1, 100, 100]), "is negative")

    def test_zeros_at_night_that_are_not_routine_are_said_out_loud(self):
        vals, ts = year_data(365)
        day = ts[96 * 16][:10]
        z = [0.0 if (t.startswith(day) and t[11:13] == "01") else v for v, t in zip(vals, ts)]
        r = run(ex(readings=z, timestamps=ts, load_not_running_amps=None, **UTIL))
        self.assertIn("at zero where that time of day usually reads load", r.answer["zeros outside the busy hours"])
        self.assertTrue(any("A load that ran only then" in w for w in r.warnings))
        clean = run(ex(readings=vals, timestamps=ts, load_not_running_amps=None, **UTIL))
        self.assertNotIn("zeros outside the busy hours", clean.answer)
        self.assertFalse(any("A load that ran only then" in w for w in clean.warnings))
        self.assertEqual(r.answer["answer"], clean.answer["answer"])


Q = 1.7320508075688772 * 480 / 1000          # kVA per amp at 480 V three-phase


def astra_bills(p, units, limit, interval, **kw):
    d = dict(data_source="utility", monthly_demands=[p] * 12, units=units, rating_amps=limit,
             demand_interval_minutes=interval, phase=3, volts=480, service_or_feeder="service",
             onsite_generation_or_peak_shaving="no", new_load_amps=15, new_load_continuous="yes")
    d.update(kw)
    return d


def astra_recorder(p, units, limit, n, **kw):
    d = dict(data_source="recorder", readings=[p] * n, timestamps=stamps(datetime(2025, 7, 1), n), units=units,
             rating_amps=limit, readings_cover="total", phase_amps=[1000 / 9] * 3, clamp_time="2025-07-01 13:00",
             load_not_running_amps=0, phase=3, volts=480, service_or_feeder="service",
             onsite_generation_or_peak_shaving="no", new_load_amps=15, new_load_continuous="yes")
    d.update(kw)
    return d


class OutsideReviewAstra(unittest.TestCase):
    """GPT-6 Astra, 2026-11-20: a heavy end for each figure nobody measured, and the five other findings."""

    def test_l2_the_phases_nobody_measured(self):
        # 120 x 0.8314 kVA = 120 A on the average phase. x 1.10 x 1.25 + 18.75 = 183.75 A fits 200 A at the figure.
        # Worst case, every amp on one phase: 120 x 3 x 1.25 + 18.75 = 468.75 A, over. Phases 170, 100, 90: 231.25 A.
        r = run(astra_bills(120 * Q, "kVA", 200, 15))
        self.assertEqual(r.answer["total against the limit"], "183.8 A against the 200 A service rating (92%)")
        fits_at_figures(self, r, "468.8 A")
        self.assertTrue(r.answer["answer"].startswith("MARGINAL: Clamp the three phases at a busy hour and give me the "
                                                      "readings."))
        # The clamps settle it: 170, 100, 90 at 120 A average are 41.7 percent over, and the job does not fit.
        r = run(astra_bills(120 * Q, "kVA", 200, 15, phase_amps=[170, 100, 90]))
        self.assertEqual(r.answer["total against the limit"], "231.3 A against the 200 A service rating (116%)")
        self.assertEqual(r.answer["answer"], "does not fit")

    def test_l3_hourly_demand(self):
        # 87.5 A hourly: x 1.15 x 1.10 x 1.25 + 12.5 = 150.86 A at the figures. Worst case: x 4 x 3 x 1.25 + 12.5 =
        # 1,325.0 A. Both actions are named, each once.
        r = run(astra_bills(87.5 * Q, "kVA", 200, 60, new_load_amps=10))
        self.assertEqual(r.answer["total against the limit"], "150.9 A against the 200 A service rating (75%)")
        fits_at_figures(self, r, "1,325.0 A")
        self.assertIn("Get the utility's 15 minute interval data, or bills on a 15 minute demand", r.answer["answer"])

    def test_l4_power_factor_not_given(self):
        # 80 x 0.8314 kW at 0.80 = 100 A; x 1.10 x 1.25 + 18.75 = 156.25 A fits 175 A. Worst case: at 0.50, 160 A x 3
        # x 1.25 + 18.75 = 618.75 A. Given 0.80 off the bill, the power factor is out of play, the phases are not.
        r = run(astra_bills(80 * Q, "kW", 175, 15))
        self.assertEqual(r.answer["total against the limit"], "156.3 A against the 175 A service rating (89%)")
        fits_at_figures(self, r, "618.8 A")
        self.assertIn("Give the power factor off the bill, or readings in kVA or amps", r.answer["answer"])
        r = run(astra_bills(80 * Q, "kW", 175, 15, power_factor=0.8))
        self.assertNotIn("Give the power factor", r.answer["answer"])
        # A measured job clears at the heavy end: kVA readings, clamps that set the phases. Clean.
        r = run(astra_bills(80 * Q, "kVA", 175, 15, phase_amps=[80, 80, 80]))
        self.assertEqual(r.answer["answer"], "fits")
        self.assertFalse(has_step(r, "Total at the heavy end"))

    def test_l1_kw_with_no_power_factor_under_the_clamps(self):
        # 66.511 kW, clamps 111.1 A at the peak: they imply 66.511 / (111.11 x 0.8314) = 0.72, and the study is worked
        # there: 111.11 x 1.25 + 18.75 = 157.6 A, over 150 A. It printed fits at 143.8 A, then MARGINAL.
        r = run(astra_recorder(66.511, "kW", 150, 2880))
        self.assertEqual(step(r, "Power factor").result, "0.72")
        self.assertEqual(r.answer["total against the limit"], "157.6 A against the 150 A service rating (105%)")
        self.assertEqual(r.answer["answer"], "does not fit")

    def test_l5_a_power_factor_over_0_95(self):
        # 100 x 0.8314 kW at power factor 1 is 100 A; the clamps read 100, 100, 100 and agree, so 1.00 is used.
        # 100 x 1.25 + 20 = 145 A against 150 A: fits. It printed 151.6 A, does not fit.
        r = run(astra_bills(100 * Q, "kW", 150, 15, power_factor=1, phase_amps=[100] * 3, new_load_amps=20,
                            new_load_continuous="no"))
        self.assertEqual(r.answer["total against the limit"], "145.0 A against the 150 A service rating (97%)")
        self.assertEqual(r.answer["answer"], "fits")
        # No clamps: worked at 0.95, 105.26 A x 1.10 x 1.25 + 20 = 164.7 A. At 1.00 and without the allowance,
        # 145.0 A fits: MARGINAL, fits only one way, and it asks for clamps.
        r = run(astra_bills(100 * Q, "kW", 150, 15, power_factor=1, new_load_amps=20, new_load_continuous="no"))
        self.assertEqual(r.answer["total against the limit"], "164.7 A against the 150 A service rating (110%)")
        self.assertTrue(r.answer["answer"].startswith("MARGINAL: fits only one way"))
        self.assertIn("Clamp the three phases at a busy hour and give me the readings", r.answer["answer"])
        # Clamps that do not agree at 1.00 (100 A against 80 A, 25 percent off) leave the cap.
        r = run(astra_bills(100 * Q, "kW", 150, 15, power_factor=1, phase_amps=[80] * 3, new_load_amps=20,
                            new_load_continuous="no"))
        self.assertIn("worked at 0.95", step(r, "Power factor").formula)

    def test_l6_generation_is_not_scaled_to_the_clamps(self):
        # 100 A recorded in kVA, clamps 111.1 A. 10 kW of generation at 0.80 = 12.5 kVA = 15.04 A, not scaled.
        # (100 + 15.04) x 1.25 + 18.75 = 162.55 A on the recording; (111.11 + 15.04) x 1.25 + 18.75 = 176.43 A at the
        # clamps' scale, under 178 A: fits on the numbers. It printed MARGINAL at 178.5 A. Since the on-site rule
        # (case 12b) it is MARGINAL again, but only for the generation itself: the recorded demand may be ruled out
        # where generation runs, so the way out is a full load calculation.
        r = run(astra_recorder(100 * Q, "kVA", 178, 35040, onsite_generation_or_peak_shaving="yes",
                               onsite_generation_kw=10))
        self.assertEqual(step(r, "Total at the clamps' scale").result, "176.4 A")
        self.assertTrue(r.answer["answer"].startswith("MARGINAL: solar, wind, a battery or peak shaving is on this "
                                                      "service"), r.answer["answer"])
        self.assertEqual(r.answer["answer"].count("; "), 1)     # the one doubt (its own text holds one semicolon)

    def test_l7_a_season_off_on_the_bills(self):
        # Off January to April and October to December, one run wrapping the year end, 5 live months. Peak 30 kVA =
        # 36.08 A x 1.10 x 1.25 + 18.75 = 68.37 A; heavy end x 1.50: 86.40 A. Fits.
        r = run(dict(astra_bills(30, "kVA", 200, 15), monthly_demands=[0, 0, 0, 0, 20, 25, 30, 28, 20, 0, 0, 0]))
        self.assertEqual(step(r, "A season off").substitution, "months 1, 2, 3, 4, 10, 11, 12 at zero")
        self.assertEqual(r.answer["total against the limit"], "68.4 A against the 200 A service rating (34%)")
        self.assertEqual(r.answer["answer"], "fits")
        # A lone month at zero between live months is still refused.
        refused(self, dict(astra_bills(30, "kVA", 200, 15),
                           monthly_demands=[20, 25, 30, 0, 28, 20, 22, 24, 26, 21, 20, 23]), "A month at zero is refused")

    def test_a7_the_same_week_names_what_clears_it(self):
        v, t = [], []
        for i in range(35 * 96):
            tt = datetime(2025, 7, 1, 0, 15) + timedelta(minutes=15 * i)
            mid = tt - timedelta(minutes=7.5)
            v.append(Q * (100.0 if 12 <= mid.hour < 16 else 20.0))
            t.append(tt.strftime("%Y-%m-%d %H:%M"))
        d = dict(data_source="recorder", readings=v, timestamps=t, units="kVA", readings_cover="total", phase=3,
                 volts=480, service_or_feeder="service", rating_amps=200, phase_amps=[100] * 3,
                 clamp_time="2025-07-01 13:00", load_not_running_amps=0, onsite_generation_or_peak_shaving="no",
                 new_load_amps=20, new_load_continuous="yes")
        r = run(d)
        self.assertIn("a load on a timer that reads the same every week. Clamp readings taken in one of those weeks "
                      "that agree with the recording clear it", r.answer["answer"])
        # Clamps that agree, read on July 10, inside the second week: cleared. 100 x 1.25 + 25 = 150 A fits 200 A.
        r = run(dict(d, clamp_time="2025-07-10 13:00"))
        self.assertEqual(step(r, "Same week twice cleared").result, "cleared")
        self.assertEqual(r.answer["answer"], "fits")


class AstraConfirmingRead(unittest.TestCase):
    """GPT-6 Astra's confirming read, 2026-11-20: the heavy ends become the worst case."""

    def test_r1_phases_nobody_measured_go_to_one_phase(self):
        # 90 x 0.8314 kVA = 90 A average. x 1.10 x 1.25 + 18.75 = 142.5 A fits at the figure. Every amp on one phase:
        # 90 x 3 x 1.25 + 18.75 = 356.25 A, over 200 A: MARGINAL, clamp the phases. It printed a clean fit.
        r = run(astra_bills(90 * Q, "kVA", 200, 15))
        fits_at_figures(self, r, "356.3 A")
        # Phases 150, 60, 60 average 90: 150 / 90 = 1.667; 90 x 1.667 x 1.25 + 18.75 = 206.25 A: does not fit.
        r = run(astra_bills(90 * Q, "kVA", 200, 15, phase_amps=[150, 60, 60]))
        self.assertEqual(r.answer["total against the limit"], "206.3 A against the 200 A service rating (103%)")
        self.assertEqual(r.answer["answer"], "does not fit")

    def test_r2_coarse_data_goes_to_four_times_and_clamps_do_not_clear_it(self):
        # 87.5 A hourly, clamps 85, 85, 85 settle the phases at 0 percent. 87.5 x 1.15 x 1.25 + 12.5 = 138.3 A at
        # the figure. The 15 minute peak can be 4 times the hourly: 87.5 x 4 x 1.25 + 12.5 = 450.0 A, over.
        r = run(astra_bills(87.5 * Q, "kVA", 200, 60, new_load_amps=10, phase_amps=[85] * 3))
        self.assertEqual(r.answer["total against the limit"], "138.3 A against the 200 A service rating (69%)")
        fits_at_figures(self, r, "450.0 A")
        self.assertTrue(r.answer["answer"].startswith("MARGINAL: Get the utility's 15 minute interval data"))
        # Bills on a 15 minute demand need no raise: 87.5 x 1.25 + 12.5 = 121.9 A, clean.
        r = run(astra_bills(87.5 * Q, "kVA", 200, 15, new_load_amps=10, phase_amps=[85] * 3))
        self.assertEqual(r.answer["answer"], "fits")
        self.assertEqual(r.answer["total against the limit"], "121.9 A against the 200 A service rating (61%)")

    def test_r3_power_factor_nobody_gave_from_0_50_to_1_00(self):
        # 8.4 kW at 120 V two-wire, at 0.80: 87.5 A x 1.25 + 18.75 = 128.1 A fits 150 A. At 0.50: 140 A x 1.25 +
        # 18.75 = 193.75 A, over: MARGINAL. It printed a clean fit.
        r = run(astra_bills(8.4, "kW", 150, 15, phase=1, volts=120, service_or_feeder="feeder",
                            conductor_ampacity_amps=150))
        fits_at_figures(self, r, "193.8 A")
        self.assertTrue(r.answer["answer"].startswith("MARGINAL: Give the power factor off the bill"))
        # 100 x 0.8314 kW, clamps 100, 100, 100 (they settle the phases, not the power factor on bills). At 0.80
        # 125 A x 1.25 + 20 = 176.25 A, over; at 1.00, 100 x 1.25 + 20 = 145 A: MARGINAL, not "does not fit".
        d = astra_bills(100 * Q, "kW", 150, 15, phase_amps=[100] * 3, new_load_amps=20, new_load_continuous="no")
        r = run(d)
        self.assertEqual(r.answer["total against the limit"], "176.3 A against the 150 A service rating (117%)")
        self.assertEqual(step(r, "Total at power factor 1.00").result, "145.0 A")
        self.assertEqual(r.answer["answer"], "MARGINAL: fits only one way. Give the power factor off the bill, or "
                                             "readings in kVA or amps. It is 176.3 A as worked, and 145.0 A at power "
                                             "factor 1.00")
        # A failure only when it is over at 1.00: a new load of 40 A, 125 + 40 = 165 A.
        r = run(dict(d, new_load_amps=40))
        self.assertEqual(r.answer["answer"], "does not fit")

    def test_r4_a_season_off_with_3_live_months(self):
        # May at zero too: four live months, one run of zeros across the year end: 30 kVA = 36.08 A x 1.10 x 1.25 +
        # 18.75 = 68.4 A, and every amp on one phase 36.08 x 3 x 1.25 + 18.75 = 154.1 A: fits.
        base = astra_bills(30, "kVA", 200, 15)
        r = run(dict(base, monthly_demands=[0, 0, 0, 0, 0, 25, 30, 28, 20, 0, 0, 0]))
        self.assertEqual(r.answer["answer"], "fits")
        self.assertEqual(step(r, "Total at the heavy end").result, "154.1 A")
        # Three live months still run, and since the last read, two: 28 kVA = 33.68 A x 1.10 x 1.25 + 18.75 = 65.1 A.
        # One live month is refused.
        self.assertEqual(run(dict(base, monthly_demands=[0, 0, 0, 0, 0, 0, 30, 28, 20, 0, 0, 0])).answer["answer"],
                         "fits")
        r = run(dict(base, monthly_demands=[0] * 7 + [28, 20] + [0] * 3))
        self.assertEqual(r.answer["total against the limit"], "65.1 A against the 200 A service rating (33%)")
        self.assertEqual(r.answer["answer"], "fits")
        refused(self, dict(base, monthly_demands=[0] * 8 + [20] + [0] * 3), "too little to call a year by the bills")
        # Twenty-four months with a season in them: refused, and it says to give the latest twelve.
        refused(self, dict(base, monthly_demands=[0, 0, 0, 0, 20, 25, 30, 28, 20, 0, 0, 0] * 2),
                "Give the latest 12 months")


class AstraLastRead(unittest.TestCase):
    """Astra's last read, 2026-11-20: clamps at the peak set the power factor of kW readings, both directions."""

    def _d(self, **kw):
        ts = stamps(datetime(2025, 7, 1), 2880)
        d = dict(phase=3, volts=480, service_or_feeder="service", units="kW", onsite_generation_or_peak_shaving="no",
                 load_not_running_amps=0, new_load_amps=20, new_load_continuous="no", clamp_time="2025-07-01 13:00",
                 timestamps=ts)
        d.update(kw)
        return d

    def test_a_low_power_factor_the_clamps_show_now_fails(self):
        # Utility kW of 100 x 0.8314 (100 A at unity), clamps 166.7 A: implied 83.14 / (166.67 x 0.8314) = 0.60.
        # 166.67 x 1.25 + 20 = 228.3 A against 200 A: does not fit. It printed fits at 176.2 A, worked at 0.80.
        r = run(self._d(data_source="utility", rating_amps=200, phase_amps=[500 / 3] * 3,
                        readings=[100 * Q * (1 - i / 1e6) for i in range(2880)]))
        self.assertEqual(step(r, "Power factor").result, "0.60")
        self.assertEqual(r.answer["total against the limit"], "228.3 A against the 200 A service rating (114%)")
        self.assertEqual(r.answer["answer"], "does not fit")

    def test_a_unity_power_factor_the_clamps_show_now_fits(self):
        # Recorder kW of 100 x 0.8314, clamps 100 A: implied 1.00. 100 x 1.25 + 20 = 145.0 A against 150 A: fits.
        # It printed does not fit at 176.2 A, worked at 0.80.
        r = run(self._d(data_source="recorder", readings_cover="total", rating_amps=150, phase_amps=[100] * 3,
                        readings=[100 * Q] * 2880))
        self.assertEqual(step(r, "Power factor").result, "1.00")
        self.assertEqual(r.answer["total against the limit"], "145.0 A against the 150 A service rating (97%)")
        self.assertEqual(r.answer["answer"], "fits")

    def test_no_word_names_0_80_when_the_clamps_set_the_power_factor(self):
        # Clamps 100 A against kW that is 100 A at unity: worked at 1.00, 145.0 A fits. Nothing on the worksheet
        # says 0.80; the warning names 1.00.
        r = run(self._d(data_source="recorder", readings_cover="total", rating_amps=150, phase_amps=[100] * 3,
                        readings=[100 * Q] * 2880))
        self.assertEqual(r.answer["total against the limit"], "145.0 A against the 150 A service rating (97%)")
        self.assertNotIn("0.80", r.worksheet())
        self.assertTrue(any("It was worked at 1.00, the one the clamps imply" in w for w in r.warnings))

    def test_one_live_month_is_refused_without_asking_for_a_dormant_demand(self):
        base = astra_bills(30, "kVA", 200, 15)
        msg = refused(self, dict(base, monthly_demands=[0] * 8 + [20] + [0] * 3),
                      "too little to call a year by the bills", "Record 30 days while it runs, or give the utility's "
                      "interval data for the season")
        self.assertNotIn("highest demand at any hour off that bill", msg)

    def test_clamps_at_light_load_change_nothing(self):
        # Clamps read at night, under 60 percent of the peak: 0.80 stands, with its ends.
        vals = [100 * Q if 12 <= (i % 96) // 4 < 16 else 20 * Q for i in range(2880)]
        r = run(self._d(data_source="recorder", readings_cover="total", rating_amps=400, phase_amps=[20] * 3,
                        clamp_time="2025-07-01 03:00", readings=vals))
        pf = step(r, "Power factor")
        self.assertEqual(pf.result, "0.80")
        self.assertIn("the study estimates", pf.formula)


class DemandHeadroom(unittest.TestCase):
    base = {
        "data_source": "utility",
        "monthly_demands": list(range(7, 19)),
        "units": "kW",
        "rating_amps": 400,
        "phase": 1,
        "volts": 120,
        "demand_interval_minutes": 15,
        "service_or_feeder": "service",
        "new_load_amps": 10,
        "new_load_continuous": False,
        "load_not_running_amps": 0,
        "onsite_generation_or_peak_shaving": False,
    }

    def assert_headroom_withheld(self, result):
        self.assertIn("withheld", result.answer["largest new load that fits"])
        self.assertFalse(has_step(result, "Largest new load that fits"))

    def test_unknown_power_factor_stays_provisional_when_both_scenarios_fit(self):
        r = run(self.base)
        self.assertTrue(r.answer["answer"].startswith("MARGINAL: Give the power factor"))
        self.assertIn("provisional", r.answer["answer"])
        self.assertTrue(any("current estimate uses 0.80" in warning for warning in r.warnings))
        self.assertTrue(r.answer["total against the limit"].startswith("244.4 A "))
        self.assertEqual(step(r, "Total at the heavy end").result, "385.0 A")
        self.assert_headroom_withheld(r)

        # A lower actual power factor can exceed the limit even for the 10 A addition.
        kva = run(dict(self.base, units="kVA", monthly_demands=[kw / 0.45 for kw in self.base["monthly_demands"]]))
        self.assertEqual(kva.answer["answer"], "does not fit")
        self.assertTrue(kva.answer["total against the limit"].startswith("426.7 A "))

    def test_larger_load_does_not_inherit_headroom_from_default_power_factor(self):
        estimate = run(dict(self.base, new_load_amps=165))
        self.assertTrue(estimate.answer["answer"].startswith("MARGINAL:"))
        self.assertEqual(step(estimate, "Total at the heavy end").result, "540.0 A")
        self.assert_headroom_withheld(estimate)

        known = run(dict(self.base, new_load_amps=165, power_factor=0.60))
        self.assertEqual(known.answer["answer"], "does not fit")
        self.assertTrue(known.answer["total against the limit"].startswith("477.5 A "))
        self.assertEqual(known.answer["largest new load that fits"], "87.5 A as counted")

    def test_unknown_phase_split_and_coarse_data_each_withhold_headroom(self):
        apparent_power = dict(self.base, units="kVA")
        for changes in ({"phase": 3, "volts": 480}, {"demand_interval_minutes": 30}):
            with self.subTest(changes=changes):
                estimate = run(dict(apparent_power, **changes))
                self.assert_headroom_withheld(estimate)
        known = run(apparent_power)
        self.assertEqual(known.answer["answer"], "fits")
        self.assertEqual(known.answer["largest new load that fits"], "212.5 A as counted")


class Chicago(unittest.TestCase):
    """The City of Chicago: Article 220 is adopted without change, so 220.87 and every number stand. Chicago adds
    110.12(D) on added load, and 215.5 wants plans for a service or feeder rated 400 A or more, or over 240 V to
    ground."""

    def chi(self, d):
        return ohmni_calc.run("load-study", dict(d, jurisdiction="chicago"))

    def test_the_numbers_stand_and_added_load_is_named(self):
        # The example: 700.1 A against 760 A on both runs. Chicago adds the 110.12(D) sentence and says which code.
        off, on = run(ex()), self.chi(ex())
        self.assertEqual(off.answer["total against the limit"], on.answer["total against the limit"])
        self.assertEqual(off.answer["answer"], on.answer["answer"])
        self.assertNotIn("Chicago", off.answer)
        self.assertNotIn("code used", off.answer)
        self.assertNotIn("chicago", off.worksheet().lower())
        self.assertIn("110.12(D), added by Chicago", on.answer["Chicago"])
        self.assertIn("chicago_added_requirements", on.tables_used)
        self.assertIn("City of Chicago", on.answer["code used"])

    def test_plans_at_400_amps_or_over_240_volts_to_ground(self):
        # The example is rated 800 A at 480 V: plans (215.5). Off Chicago, no word of it.
        self.assertIn("215.5 as amended", self.chi(ex()).answer["Chicago"])
        self.assertNotIn("Chicago", run(ex()).answer)
        # A 200 A service at 208 V three-phase is 120 V to ground: no plans sentence, the added-load one stays.
        small = ex(readings=[v * 40.0 / 314.5 for v in EX["readings"]], volts=208, rating_amps=200,
                   conductor_ampacity_amps=None, new_load_amps=10, **UTIL)
        r = self.chi(small)
        self.assertIn("110.12(D)", r.answer["Chicago"])
        self.assertNotIn("215.5", r.answer["Chicago"])
        self.assertEqual(r.answer["total against the limit"], run(small).answer["total against the limit"])
        # The same 200 A at 480 V three-phase is 277 V to ground, over 240: plans. Rated 400 A at 208 V: plans.
        self.assertIn("215.5", self.chi(dict(small, volts=480)).answer["Chicago"])
        self.assertIn("215.5", self.chi(dict(small, rating_amps=400)).answer["Chicago"])

    @staticmethod
    def big(f, rating, new=100, **kw):
        """The example's readings times f, utility data, no conductor ampacity: the rating is the limit."""
        return ex(readings=[v * f for v in EX["readings"]], rating_amps=rating, conductor_ampacity_amps=None,
                  new_load_amps=new, **UTIL, **kw)

    def test_a_service_over_4000_amps_fails_in_chicago(self):
        # Readings x 7.5: highest phase 3,671.6 A (10 percent allowance), x 1.25 = 4,589.5, + 100 x 1.25 = 4,714.5 A
        #   against a 5,000 A service, 94 percent. The arithmetic is the same on and off. In Chicago a service is
        #   limited to 4,000 A (408.11(J)): 5,000 > 4,000, FAIL. 4,714.5 A is over 4,000 too, so the words say
        #   two or more services, not a bigger one. Over 1,200 A: the special service sentence.
        d = self.big(7.5, 5000)
        on, off = self.chi(d), run(d)
        self.assertEqual(on.answer["total against the limit"], off.answer["total against the limit"])
        self.assertTrue(on.answer["total against the limit"].startswith("4,714.5 A against the 5,000 A"))
        c = check(on, "Chicago service size")
        self.assertEqual(c.state, "fail")
        self.assertIn("5,000 A service is over the 4,000 A Chicago allows", c.detail)
        self.assertIn("408.11(J), added by Chicago", c.detail)
        self.assertIn("the 5,000 A service also fails", on.answer["answer"])
        self.assertIn("two or more services", on.answer["Chicago"])
        self.assertIn("A bigger service is not the way out", on.answer["Chicago"])
        self.assertIn("special service", on.answer["Chicago"])
        self.assertTrue(any("two or more services" in w for w in on.warnings))
        self.assertFalse(any(x.name.startswith("Chicago") for x in off.checks))
        self.assertNotIn("Chicago", off.answer)
        self.assertNotIn("chicago", off.worksheet().lower())

    def test_a_bigger_service_past_4000_amps_is_two_services(self):
        # Readings x 5.2: highest phase 2,545.6 A, x 1.25 = 3,182.0, + 1,000 x 1.25 = 4,432.0 A against a 3,000 A
        #   service: does not fit, on and off. The service itself, 3,000 A, is within Chicago's 4,000 A: the check
        #   passes. But the load needs 4,432.0 A, past 4,000: in Chicago that is two or more services.
        d = self.big(5.2, 3000, new=1000)
        on, off = self.chi(d), run(d)
        self.assertEqual(on.answer["answer"], off.answer["answer"])
        self.assertTrue(on.answer["answer"].startswith("does not fit"))
        self.assertEqual(check(on, "Chicago service size").state, "pass")
        self.assertIn("the service needs 4,432.0 A", on.answer["Chicago"])
        self.assertIn("Chicago limits a service to 4,000 A, so this load takes two or more services",
                      on.answer["Chicago"])
        self.assertNotIn("Chicago", off.answer)

    def test_4000_amps_is_within_and_1200_is_not_special(self):
        # A 4,000 A service is at Chicago's limit, not over it: pass. Readings x 5.2 with 600 A new: 3,182.0 +
        #   750 = 3,932.0 A, under 4,000, so no two-services words. Over 1,200 A: special service.
        on = self.chi(self.big(5.2, 4000, new=600))
        self.assertEqual(check(on, "Chicago service size").state, "pass")
        self.assertNotIn("two or more services", on.answer["Chicago"])
        self.assertIn("special service", on.answer["Chicago"])
        # Readings x 2: 1,348.9 A. On 1,600 A, over 1,200: special service. On 1,200 A, at the line: no special
        #   service sentence (it does not fit, 112 percent, on and off). The 800 A example: none.
        self.assertIn("special service", self.chi(self.big(2, 1600)).answer["Chicago"])
        at = self.chi(self.big(2, 1200))
        self.assertNotIn("special service", at.answer["Chicago"])
        self.assertEqual(at.answer["answer"], run(self.big(2, 1200)).answer["answer"])
        self.assertNotIn("special service", self.chi(ex()).answer["Chicago"])
        self.assertEqual(check(self.chi(ex()), "Chicago service size").state, "pass")

    def test_a_feeder_is_not_held_to_the_service_limit(self):
        # A 5,000 A feeder breaker (conductors 6,000 A): 4,714.5 A against 5,000 A. Chicago's 4,000 A is on a
        #   service, so no service check and no service words on a feeder.
        d = self.big(7.5, 5000, service_or_feeder="feeder")
        d["conductor_ampacity_amps"] = 6000
        on = self.chi(d)
        self.assertFalse(any(x.name.startswith("Chicago") for x in on.checks))
        self.assertNotIn("two or more services", on.answer["Chicago"])
        self.assertNotIn("special service", on.answer["Chicago"])
        self.assertEqual(on.answer["answer"], run(d).answer["answer"])


class CsvFiles(unittest.TestCase):
    def test_unplaced_numeric_csv_energy_keeps_its_units(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "meter.csv"
            with path.open("w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["Time", "Usage (kWh)"])
                writer.writerows((t, v / 4) for t, v in zip(EX["timestamps"], EX["readings"]))
                writer.writerow(["bad time", 100])
            r = run(ex(readings=None, timestamps=None, csv_path=str(path), column="Usage (kWh)",
                       time_column="Time", units="kWh"))
            self.assertTrue(r.answer["answer"].startswith("MARGINAL"))
            self.assertIn("reading 2881 has 100 kWh", r.answer["answer"])
            self.assertIn("700.1 A", r.answer["total against the limit"])

    def test_a_utility_export_with_account_lines_and_two_time_columns(self):
        tmp = tempfile.mkdtemp()
        try:
            rows = [["Account 1234", "Main St"], [], ["Date", "Start", "Usage (kWh)"]]
            for v, t in zip(EX["readings"], EX["timestamps"]):
                dd, hh = t.split()
                rows.append([dd, hh, f"{v / 4.0:.3f}"])
            path = os.path.join(tmp, "data.csv")
            with open(path, "w", newline="", encoding="utf-8") as f:
                csv.writer(f).writerows(rows)
            d = ex(readings=None, timestamps=None, csv_path=path, column="Usage (kWh)", time_column="Start",
                   date_column="Date", units="kWh", **UTIL)
            r = run(d)
            fits_at_figures(self, r, EX_HEAVY)
            self.assertTrue(r.answer["peak"].startswith("445.0 A on the average phase"))
            refused(self, dict(d, units="kW"), "kWh")
            refused(self, {k: v for k, v in d.items() if k != "time_column"}, "Missing input: time_column")
            refused(self, dict(d, timestamps=EX["timestamps"]), "timestamps goes with readings")
        finally:
            shutil.rmtree(tmp)


# ---------------------------------------------------------------- the picture
_ATTR = re.compile(r'([\w-]+)="([^"]*)"')


def _attrs(s):
    return dict(_ATTR.findall(s))


def text_boxes(svg):
    out = []
    for m in re.finditer(r"<text ([^>]*)>(.*?)</text>", svg):
        a = _attrs(m.group(1))
        s = html.unescape(m.group(2))
        size = float(a["font-size"])
        bold = int(a.get("font-weight", "400")) >= 600
        w = len(s) * size * (0.62 if bold else 0.57)
        x, y = float(a["x"]), float(a["y"])
        anchor = a.get("text-anchor", "start")
        x0 = x if anchor == "start" else (x - w / 2 if anchor == "middle" else x - w)
        out.append((x0, y - 0.78 * size, x0 + w, y + 0.22 * size, s))
    return out


def line_segments(svg):
    out = []
    for m in re.finditer(r"<line ([^>]*)/>", svg):
        a = _attrs(m.group(1))
        out.append((float(a["x1"]), float(a["y1"]), float(a["x2"]), float(a["y2"]), float(a["stroke-width"])))
    return out


def rects(svg):
    out = []
    for m in re.finditer(r"<rect ([^>]*)/>", svg):
        a = _attrs(m.group(1))
        if "x" not in a:
            continue
        out.append((float(a["x"]), float(a["y"]), float(a["x"]) + float(a["width"]),
                    float(a["y"]) + float(a["height"])))
    return out


def _meet(a, b, pad=0.0):
    return a[0] < b[2] + pad and b[0] < a[2] + pad and a[1] < b[3] + pad and b[1] < a[3] + pad


def _seg_hits_box(seg, box):
    x1, y1, x2, y2, sw = seg
    half = sw / 2
    bx0, by0, bx1, by1 = box[0] - half, box[1] - half, box[2] + half, box[3] + half
    for i in range(81):
        t = i / 80
        x, y = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
        if bx0 < x < bx1 and by0 < y < by1:
            return True
    return False


def picture_jobs():
    v = EX["readings"]
    week = 7 * 96
    months = [280, 275, 290, 300, 310, 305, 298, 287, 270, 265, 268, 279]
    frozen = list(v)
    for i in range(2 * 96, 28 * 96):
        frozen[i] = 200.0
    zeroed = list(v)
    for i in range(15 * 96 + 40, 15 * 96 + 80):
        zeroed[i] = 0.0
    hourly = [sum(v[i:i + 4]) / 4.0 for i in range(0, len(v), 4)]
    every_doubt = ex(readings=hourly, timestamps=stamps(datetime(2026, 7, 1), 720, 60), units="amps",
                     readings_cover=None, power_factor=None, phase_amps=None, clamp_time=None,
                     load_not_running_amps=30)
    return {
        "example": ex(),
        "case 2": ex(phase_amps=None, clamp_time=None),
        "case 3": ex(readings=[x / 2.0 for x in v]),
        "case 4": ex(**UTIL),
        "case 6": ex(readings=zeroed),
        "case 9": ex(readings=frozen),
        "case 11": ex(readings=None, timestamps=None, monthly_demands=months, demand_interval_minutes=15,
                      load_not_running_amps=None, **UTIL),
        "case 11 30 min": ex(readings=None, timestamps=None, monthly_demands=months, demand_interval_minutes=30,
                             load_not_running_amps=None, **UTIL),
        "case 13": ex(load_not_running_amps=40),
        "case 13 150": ex(load_not_running_amps=150),
        "case 17": ex(readings=[x * 30.0 / 314.5 for x in v], phase=1, volts=240, rating_amps=400,
                      conductor_ampacity_amps=None, new_load_amps=20, **UTIL),
        "case 19": ex(units="amps", readings_cover=None, power_factor=None, phase_amps=[280, 300, 320],
                      metered_phase=2),
        "case 21 kwh": ex(units="kWh", readings=[50, 50, 100], phase_amps=None, clamp_time=None,
                          timestamps=["2026-07-01 00:15", "2026-07-01 00:30", "2026-07-01 01:00"]),
        "case 24": ex(new_load_amps=200),
        "preview fail": ex(readings=v[:week], timestamps=EX["timestamps"][:week], new_load_amps=300,
                           clamp_time="2026-07-03 15:00"),
        "every doubt": every_doubt,
        "big service": ex(rating_amps=6000, conductor_ampacity_amps=None, new_load_amps=4000),
    }


class Picture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results = {name: run(d) for name, d in picture_jobs().items()}

    def test_the_picture_carries_the_headline_and_the_answers_figure(self):
        r = self.results["example"]
        self.assertTrue(r.figure_svg.startswith("<svg"))
        self.assertIn("FITS  700.1 A of the 760 A limit, 92%", r.figure_svg)
        self.assertIn("limit 760 A, conductors", r.figure_svg)
        self.assertIn("highest phase 460.0 A", r.figure_svg)
        self.assertIn("the demand on the highest phase", r.figure_svg)
        self.assertIn("readings every 15 min", r.figure_svg)
        self.assertIn("DOES NOT FIT  825.1 A", self.results["case 24"].figure_svg)
        for name, res in self.results.items():
            fig = res.answer["highest phase"].split(" A")[0]
            self.assertIn(f"highest phase {fig} A", res.figure_svg, name)

    def test_a_hole_is_drawn_as_a_gray_band_and_the_curve_stops_at_it(self):
        # The example has no hole: one curve, and no word about holes.
        fig = self.results["example"].figure_svg
        self.assertEqual(fig.count("<polyline"), 1)
        self.assertNotIn("a hole", fig)
        # The peak day zeroed from 10 in the morning to 8 at night is one hole in the busy hours: one gray band
        # with a dashed edge, the curve in two pieces, and a line saying what the band is. Gray, since red is kept
        # for a failure.
        # (10 to 3 covers part of the busy hours, 13:00 to 16:00, so it stays a hole; a whole day would be a dark day.)
        zeroed = [0.0 if (t.startswith("2026-07-16") and 10 <= int(t[11:13]) < 15) else v
                  for t, v in zip(EX["timestamps"], EX["readings"])]
        fig = run(ex(readings=zeroed, clamp_time="2026-07-15 15:00")).figure_svg
        self.assertEqual(fig.count("<polyline"), 2)
        bands = re.findall(r'<rect [^>]*stroke-dasharray="3 3"[^>]*/>', fig)
        self.assertEqual(len(bands), 1)
        self.assertIn('fill="#d9e0e7"', bands[0])
        self.assertIn("Gray band or dashed line: no reading there, a hole", fig)
        # A feeder whose last three days read zero: the band runs to the end of the recording, so the time axis
        # does too, and the curve is one piece that stops at the band.
        tail = [0.0 if i >= 27 * 96 else v for i, v in enumerate(EX["readings"])]
        fig = run(ex(readings=tail, service_or_feeder="feeder")).figure_svg
        self.assertEqual(fig.count("<polyline"), 1)
        band = re.findall(r'<rect [^>]*stroke-dasharray="3 3"[^>]*/>', fig)[0]
        x, w = (float(re.search(k + r'="([0-9.]+)"', band).group(1)) for k in ("x", "width"))
        self.assertAlmostEqual(x + w, ls.XR, delta=0.2)

    def test_the_subtitle_names_the_real_interval(self):
        self.assertIn("readings every 60 min", self.results["every doubt"].figure_svg)
        self.assertIn("30 minute demand", self.results["case 11 30 min"].figure_svg)

    def test_no_text_overlaps_text(self):
        for name, r in self.results.items():
            boxes = text_boxes(r.figure_svg)
            for i in range(len(boxes)):
                for j in range(i + 1, len(boxes)):
                    self.assertFalse(_meet(boxes[i], boxes[j], 2.0), (name, boxes[i][4], boxes[j][4]))

    def test_no_text_crosses_a_line(self):
        for name, r in self.results.items():
            svg = r.figure_svg
            for seg in line_segments(svg):
                for box in text_boxes(svg):
                    self.assertFalse(_seg_hits_box(seg, box), (name, seg, box[4]))

    def test_text_sits_in_its_tag_or_clear_of_every_box(self):
        for name, r in self.results.items():
            svg = r.figure_svg
            rs = rects(svg)
            for box in text_boxes(svg):
                cy = (box[1] + box[3]) / 2
                for rc in rs:
                    if rc[0] <= box[0] and box[2] <= rc[2] and rc[1] <= cy <= rc[3]:
                        continue
                    self.assertFalse(_meet(box, rc), (name, box[4], rc))

    def test_everything_stays_inside_the_margins(self):
        for name, r in self.results.items():
            svg = r.figure_svg
            h = float(re.search(r'height="(\d+)"', svg).group(1))
            for box in text_boxes(svg):
                self.assertGreaterEqual(box[0], 27.5, (name, box[4]))
                self.assertLessEqual(box[2], 872.5, (name, box[4]))
                self.assertLessEqual(box[3], h, (name, box[4]))
            for x0, y0, x1, y1 in rects(svg):
                if x1 - x0 >= 899:
                    continue
                self.assertGreaterEqual(x0, 27.5, name)
                self.assertLessEqual(x1, 872.5, name)
                self.assertLessEqual(y1, h - 44, name)

    def test_red_only_for_a_failure_and_green_only_for_a_clean_fit(self):
        for name, r in self.results.items():
            state = check(r, "Total against the limit").state
            self.assertEqual("#b42318" in r.figure_svg, state == "fail", name)
            self.assertEqual("#067647" in r.figure_svg, state == "pass", name)

    def test_a_marginal_prints_every_reason(self):
        for name, r in self.results.items():
            if check(r, "Total against the limit").state != "marginal":
                continue
            notes = re.findall(r">(MARGINAL: [^<]*)<", html.unescape(r.figure_svg))
            reasons = r.answer["answer"][len("MARGINAL: "):].split("; ")
            self.assertGreaterEqual(len(notes), 1, name)
            self.assertIn("MARGINAL  ", r.figure_svg, name)
            self.assertNotIn("FITS", r.figure_svg, name)
        notes = re.findall(r">(MARGINAL: [^<]*)<", html.unescape(self.results["every doubt"].figure_svg))
        for word in ("scale never checked", "one leg, no clamps", "60 minute data on the 30 day way"):
            self.assertTrue(any(word in n for n in notes), (word, notes))
        notes = re.findall(r">(MARGINAL: [^<]*)<", html.unescape(self.results["case 9"].figure_svg))
        self.assertTrue(any("one value for 26 days" in n for n in notes), notes)


class ShownFiguresAndUnitSlips(unittest.TestCase):
    """Case 31: a figure never prints as if it said the opposite of its check, and watts typed as kW are refused."""

    def test_readings_in_watts_are_refused(self):
        # The example's peak is 314.5 kW at 480 V, 0.85: 314.5 x 1000 / (1.732 x 480 x 0.85) = 445.04 A. In watts it is
        # a thousand times that, 445,041 A, over 20 x 800 = 16,000 A: refused, and the refusal names the slip.
        refused(self, ex(readings=[x * 1000 for x in EX["readings"]]), "445,041 A", "over 20 times the 800 A rating",
                "look like watts, not kW")
        # In kVA it names VA.
        refused(self, ex(readings=[x * 1000 for x in EX["readings"]], units="kVA", power_factor=None),
                "look like VA, not kVA")
        # Twenty times the readings is 8,900 A, 11 times the rating: worked, and it does not fit.
        r = run(ex(readings=[x * 20 for x in EX["readings"]]))
        self.assertTrue(r.answer["answer"].startswith("does not fit"))

    def test_a_hair_over_the_limit_shows_which_side_it_is_on(self):
        # 575.0528 existing + 1.25 x 147.958 = 760.0003 A against 760 A: over. The tenth would print 760.0 against
        # 760; the decimals go on until the two differ.
        r = run(ex(new_load_amps=147.958))
        self.assertEqual(r.answer["answer"], "does not fit")
        self.assertTrue(r.answer["total against the limit"].startswith(
            "760.0003 A against the 760.0000 A conductor ampacity"), r.answer["total against the limit"])
        c = check(r, "Total against the limit")
        self.assertEqual(c.state, "fail")
        self.assertTrue(c.detail.startswith("Over by 0.0003 A."), c.detail)
        self.assertIn("760.0003 A of the 760.0000 A limit", r.figure_svg)
        self.assertNotIn("760.0 A of the 760 A limit", r.figure_svg)
        # A hair under: 759.999 A, 0.001 A under, a fit.
        r = run(ex(new_load_amps=147.957))
        self.assertTrue(r.answer["total against the limit"].startswith(
            "759.999 A against the 760.000 A conductor ampacity"), r.answer["total against the limit"])
        self.assertTrue(check(r, "Total against the limit").detail.startswith("0.001 A under."))
        # Away from the line the figures print to the tenth as before.
        self.assertTrue(run(EX).answer["total against the limit"].startswith(
            "700.1 A against the 760 A conductor ampacity"))
        # A limit typed to the hundredth: the 700.05 A total fits 700.08 A, so not "700.1 A against 700.08 A".
        r = run(ex(conductor_ampacity_amps=700.08))
        self.assertEqual(r.answer["answer"], "fits")
        self.assertTrue(r.answer["total against the limit"].startswith(
            "700.05 A against the 700.08 A conductor ampacity"), r.answer["total against the limit"])

    def test_a_half_rounds_up(self):
        self.assertEqual(ls._a(356.25), "356.3")
        self.assertEqual(ls._a(468.75), "468.8")
        self.assertEqual(ls._a(125 * 1.25 + 20.0000000000001 - 1e-13), "176.3")
        self.assertEqual(ls._a(1234.55), "1,234.6")


if __name__ == "__main__":
    unittest.main()


class ReadingCountWording(unittest.TestCase):
    # "There are 1 readings and 2880 times" read wrong; one reading or one time is singular.
    def test_one_reading_against_many_times_reads_singular(self):
        refused(self, ex(readings=[212.5]), "There is 1 reading and 2880 times.")

    def test_many_readings_against_one_time_reads_plural(self):
        refused(self, ex(timestamps=["2026-07-14 15:00"]), "There are 2880 readings and 1 time.")
