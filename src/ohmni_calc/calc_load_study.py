"""Load study: from real meter data, does a new load fit on an existing service or feeder.

Built to contracts/load-study.md, which is the authority. Every input it takes is on that page. Anything else,
including every input that page took out on purpose, is refused by name before any math.

A higher measured peak is the side to lean to. The method is the one the code gives for existing loads (believed to
match 220.87; check your book): the highest 15 minute demand, times 1.25, plus the new load, against the rating of the
service or the ampacity of the feeder. The arithmetic was never the problem; what goes into it was. So the data has
to answer two questions before a fit is clean: are the numbers the right size, and are they all there.

  The right size: a recorder's scale is checked against clamp readings taken at a known time, within 15 percent.
    On kW with no power factor given, worked at 0.80, clamps that read lower are fine down to an implied power
    factor of 1.05. Timed clamp evidence also checks a revenue meter when supplied.
  All there: a hole is a gap (a spacing over 1.5 times the interval), a stretch at zero that could hide the peak, or
    a row that could not be read. One zero rule for every source: a zero is a hole in the busy hours when it is not
    routine for that weekday and time of day, beside a window near the peak, in a stretch over 7 days, or in a day or
    more at zero to the end. A hole right beside a window within 10 percent of the peak, a date with half or more of
    its busy hours missing or at zero, or holes over 1 percent of the busy hours, could hide the peak. A frozen stretch and
    the same week twice are doubts.
  The numbers: readings 15 minutes apart or closer are rolled into 15 minute windows; energy readings on their own
    spacing or the usual interval, whichever is shorter. Coarse data on a year or on bills is raised 10 or 15 percent.
    kW to amps at the power factor (0.80 when not given, 0.95 at most). The highest phase from clamps whose average is
    at least 60 percent of the peak, else 10 percent (25 on a 120/240 service and at 220 to 250 V three-phase). Load
    not running and on-site generation are added in. Total = (highest phase + what the meter did not see) x 1.25 +
    the new load (x 1.25 continuous), against the rating or the conductor ampacity, whichever is lower.

Doubt is MARGINAL, never a flag, and every MARGINAL reason says how to clear it. A failure stays a failure.
"""
from __future__ import annotations

import bisect
import csv
import io
import math
import re
from datetime import date, datetime, time, timedelta
from pathlib import Path

from . import chicago, svg, tables
from . import local_codes
from .core import edge_pct, SQRT3, Check, Result, fmt, line_to_line, need, number_from_text, phase_of, register, yes_no, article
from .display import at_most, gap, half_up, operands, pair
from .meter_csv import MeterCsvCapture

# One summer weekday of 15 minute kW off a main, used to build the example and kept for the tests.
DAY = [137.9, 135.8, 141.8, 134.9, 140.4, 138.4, 134.7, 140.1, 134.4, 139.2, 134.8, 135.1,
       139.1, 143.9, 135.5, 136.7, 141.5, 145.4, 140.9, 138.8, 145.7, 134.6, 144.3, 137.5,
       135.7, 135.4, 137.7, 143.8, 136.2, 141.0, 141.7, 140.0, 145.2, 143.5, 148.5, 156.0,
       168.1, 172.0, 178.1, 189.1, 195.5, 201.9, 216.2, 223.4, 226.3, 238.5, 246.0, 258.1,
       263.9, 265.7, 280.8, 276.8, 286.1, 295.4, 292.7, 300.7, 298.6, 308.7, 311.7, 310.5,
       314.5, 307.4, 310.9, 307.8, 305.1, 300.3, 301.0, 297.6, 286.8, 283.3, 269.8, 270.7,
       262.9, 259.5, 249.6, 235.1, 228.0, 223.1, 206.9, 203.8, 192.1, 183.5, 175.0, 176.1,
       161.5, 156.5, 152.5, 153.2, 139.6, 140.9, 140.6, 144.6, 143.8, 144.4, 137.3, 139.0]


def _example_month():
    """30 days of 15 minute kW from 2026-07-01 00:00, built from DAY.

    The daytime rise above 135 kW is scaled per day: weekends 0.62, weekdays 0.88 to 0.96, and one hot
    Thursday, 2026-07-16, at 1.00. So the peak of the month is DAY's 314.5 kW at 2026-07-16 15:00.
    """
    t0 = datetime(2026, 7, 1)
    vals, times = [], []
    for d in range(30):
        day = t0 + timedelta(days=d)
        if d == 15:
            f = 1.0
        elif day.weekday() >= 5:
            f = 0.62
        else:
            f = 0.88 + 0.02 * ((d * 7) % 5)
        for i, kw in enumerate(DAY):
            vals.append(round(135.0 + (kw - 135.0) * f, 1))
            times.append((day + timedelta(minutes=15 * i)).strftime("%Y-%m-%d %H:%M"))
    return vals, times


_EX_VALS, _EX_TIMES = _example_month()

# The contract's example.
EXAMPLE = {
    "data_source": "recorder",
    "readings": _EX_VALS,
    "timestamps": _EX_TIMES,
    "units": "kW",
    "readings_cover": "total",
    "phase": 3,
    "volts": 480,
    "power_factor": 0.85,
    "service_or_feeder": "service",
    "rating_amps": 800,
    "conductor_ampacity_amps": 760,
    "phase_amps": [430, 445, 460],
    "clamp_time": "2026-07-16 15:00",
    "load_not_running_amps": 0,
    "onsite_generation_or_peak_shaving": "no",
    "new_load_amps": 100,
    "new_load_continuous": "yes",
}

TALK = [
    "Whose meter made the data: the utility's revenue meter (its interval data or the bills), or a recorder you or "
    "someone hung?",
    "Does the utility have a year of interval data for this account? Ask them first. The 30 day way is only for when "
    "a year is not to be had.",
    "Send me the readings with the time of each one, or the CSV file with the name of the readings column and the name "
    "of the time column. If the date and the clock time sit in two columns, give me both names.",
    "From the bills: the highest demand at any hour for each of the last 12 or more months, not the on-peak figure, "
    "and the demand interval printed on the bill, 15, 30, or 60 minutes.",
    "What unit are the readings in: amps, kW, kVA, kWh, or kVAh?",
    "If the bill shows a meter multiplier, does the utility's export have it applied already? Ask the utility if "
    "the export does not say.",
    "For a recorder: did it read the whole service in kW or kVA, or one phase only?",
    "For a recorder: clamp each phase while it records, in amps, all at one time, near the busiest hour of the "
    "building's day, and tell me the date and time you read them. Clamps at light load check the recorder but say "
    "little about the peak, and on one leg they mean a second trip. If it sat on one leg, which leg was it: 1, 2, or 3, in the order you read the clamps?",
    "Does every load on this service pass through the point where the meter or recorder sat?",
    "Is there solar, a generator in parallel, wind, a battery, or peak shaving on this service? Yes or no. If yes, "
    "what is its rating in kW?",
    "What was not running while it recorded, in amps: the larger of the heating or cooling load in the off season, "
    "anything down for repair, any empty space? Zero if the building was in use with the big heating or cooling load "
    "running.",
    "Is this a service or a feeder? What is the rating in amps: the service rating, or the feeder's breaker? I'll read "
    "it back to you. For a feeder, what is the ampacity of its conductors, in amps? And does the feeder have a utility "
    "meter of its own, like a tenant's meter in a meter stack? If it does, a year of that meter's data is the way "
    "through.",
    "Single-phase or three-phase, and the volts line to line?",
    "If the readings are kW: do you know the building's power factor, as a decimal like 0.92?",
    "What is the new load: amps, kVA, or kW, one of them only? Is it a continuous load, with its maximum current "
    "expected to continue for three hours or more, yes or "
    "no?",
    "If the new load is in kW, what is its own power factor off the nameplate, as a decimal? If it is in kVA or kW on "
    "a three-phase system, is it single-phase or three-phase? If it is single-phase on a system with more than one "
    "voltage, what voltage does it sit on, in volts?",
]

# ---------------------------------------------------------------- what it takes
DATA_KEYS = ("data_source", "units", "readings", "timestamps", "csv_path", "column", "time_column", "date_column",
             "monthly_demands", "demand_interval_minutes")
SYSTEM_KEYS = ("phase", "volts", "service_or_feeder", "rating_amps", "conductor_ampacity_amps", "power_factor",
               "readings_cover")
CLAMP_KEYS = ("phase_amps", "clamp_time", "metered_phase")
UNSEEN_KEYS = ("onsite_generation_or_peak_shaving", "onsite_generation_kw", "load_not_running_amps")
NEW_KEYS = ("new_load_amps", "new_load_kva", "new_load_kw", "new_load_power_factor", "new_load_phase",
            "new_load_volts", "new_load_continuous")
ALL_KEYS = DATA_KEYS + SYSTEM_KEYS + CLAMP_KEYS + UNSEEN_KEYS + NEW_KEYS

NO_TIMES = ("Readings with no times are refused: the interval, the holes, and the length of the recording all come "
            "from the times. Give the time of each reading in timestamps, or the time column of the file.")

# Taken out on purpose. Each one let the measured peak come out lower than the real one, or was a dead end.
_WIRE = ("The wire path read old 60 C wire at 75 C and had no way to know the insulation. Give "
         "conductor_ampacity_amps, the ampacity of the conductors in amps.")
TAKEN_OUT = {
    "interval_minutes": "The interval comes from the times on the readings. " + NO_TIMES,
    "start_time": "Every reading carries its own time. " + NO_TIMES,
    "conductor_size": _WIRE,
    "conductor_material": _WIRE,
    "conductor_sets": _WIRE,
    "highest_phase_percent_over_average": "A typed percent of zero called the phases balanced. Give clamp readings on "
                                          "each phase as phase_amps with clamp_time.",
    "meter_on_highest_phase": "Nobody can know the recorder sat on the highest phase without clamping every phase, and "
                              "then the clamps say it. Give phase_amps, clamp_time, and metered_phase.",
    "recorded_in_peak_season": "One yes or no for the season left 'no' with nowhere to go. Give "
                               "load_not_running_amps: the load that was not running while it recorded, in amps, "
                               "0 if the building was in use with its larger heating or cooling load running.",
}

# ---------------------------------------------------------------- keyed values
tables.TABLES["load_study_rule"] = {
    "basis": "rule",
    "believed_to_match": "220.87: existing load is the maximum demand from a year of data (the code names no window "
                         "for the year; this pack reads it at 15 minutes, as utility demand meters do), or, by the "
                         "Exception, the highest average kW over a 15 minute interval from at least 30 days of "
                         "recording, times 125 percent, plus the new load. The 30 day recording has to be on the "
                         "highest loaded phase, with the building occupied, and include by measurement or "
                         "calculation the larger of the heating or cooling load and other periodic or seasonal "
                         "loads; this pack's phase allowance and season lines carry those. 'Monthly bills for a year' "
                         "is this pack's reading of 'a 1-year period'; the code does not name bills.",
    "values": {"existing peak multiplier": 1.25, "demand window, minutes": 15, "the 30 day way, least days": 30,
               "monthly bills for a year, least months": 12},
}
tables.TABLES["load_study_continuous_new_load"] = {
    "basis": "product",
    "believed_to_match": "Not a code value: this pack's own application of 125 percent to new continuous load, "
                         "informed by ordinary feeder and service conductor sizing under NEC 215.2 and 230.42. Continuous load means its "
                         "maximum current is expected to continue for three hours or more under Article 100.",
    "values": {"continuous new load multiplier": 1.25},
}
tables.TABLES["load_study_phase_allowance"] = {
    "basis": "product",
    "believed_to_match": "Not a code value: this pack's own line. This pack's own figures, not code values. With no usable clamps, the highest phase is taken "
                         "this many percent over the recorded phase: 25 on a 120/240 service and at 220 to 250 V "
                         "three-phase, where the 120 V load piles onto one or two legs, 20 on 208Y/120 three-phase "
                         "(200 to 219 V), where the 120 V receptacle and lighting load sits line to neutral and "
                         "seldom spreads evenly, 10 everywhere else. Clamps set "
                         "the allowance only when their average is at least the percent here of the recorded peak.",
    "values": {"percent over, 120/240 and 220 to 250 V three-phase": 25,
               "percent over, 208Y/120 three-phase": 20, "percent over, everywhere else": 10,
               "clamps set it at or over, percent of the recorded peak": 60},
}
tables.TABLES["load_study_scale_check"] = {
    "basis": "product",
    "believed_to_match": "Not a code value: this pack's own line. This pack's own lines, not code values. A recorder's reading at the clamp time within this "
                         "percent of the clamps has its scale checked. On kW readings with no power factor given, "
                         "worked at 0.80, the recording may read high of the clamps as long as the power factor the "
                         "clamps imply (recorded kW over the clamps' kVA) is at or under the figure here. A revenue "
                         "meter is accepted without clamps. When timed clamps are supplied the same check applies.",
    "values": {"recording within, percent of the clamps": 15,
               "kW with no power factor given: highest power factor the clamps may imply": 1.05},
}
tables.TABLES["load_study_year"] = {
    "basis": "product",
    "believed_to_match": "Not a code value: this pack's own line. This pack's own lines, not code values. A span of this many days or more with at least this "
                         "percent covered is evaluated as a provisional annual dataset. A span short of a calendar "
                         "year stays open and the days short are counted as holes.",
    "values": {"least span, days": 350, "least covered, percent": 95},
}
tables.TABLES["load_study_holes"] = {
    "basis": "product",
    "believed_to_match": "Not a code value: this pack's own line. This pack's own lines, not code values. A spacing over this many times the interval is a gap. "
                         "Zeros, the same for every source: a zero is a hole when it falls in the busy hours and is not "
                         "routine (that weekday reads zero at that time of day on more than the percent here of its "
                         "dates, and on the dates here at least), when it is not routine and sits beside a window within "
                         "the percent here of the peak, when its stretch runs longer than the days here, or when its "
                         "stretch is the hours here or more and runs to the end of the recording. A hole right beside a "
                         "window within the percent here of the peak, a date with the share here or more of its busy "
                         "hours missing or at zero (zeros there count toward the recording), or holes inside the busy hours "
                         "(the clock hours holding the top percent here of the windows that carry load) over the "
                         "percent here of the busy-hour time, could hide the peak. Holes up to the "
                         "minutes here that together stay under the percent here of a stretch are bridged on the 30 "
                         "day way. One value above zero for the hours here is a frozen stretch. "
                         "Readings farther apart than the coarsest minutes here are refused.",
    "values": {"gap: spacing over, times the interval": 1.5,
               "routine zero: more than, percent of that weekday's dates": 50, "routine zero: least dates": 3,
               "stretch at zero longer than, days": 7, "stretch at zero to the end of the recording, hours": 24,
               "beside a window within, percent of the peak": 10, "busy hours: top percent of windows": 5,
               "busy day missing, percent of its busy hours or more": 50,
               "holes in the busy hours over, percent": 1, "bridged hole, longest minutes": 30,
               "bridged holes, percent of the stretch": 0.1, "frozen stretch, hours": 24,
               "coarsest reading interval, minutes": 60},
}
tables.TABLES["load_study_coarse_raise"] = {
    "basis": "product",
    "believed_to_match": "Not a code value: this pack's own estimates for half-hour and hourly readings. The raises "
                         "do not reconstruct the recorded 15-minute peak. Interval classification allows 1 percent and 1 second for clock drift.",
    "values": {"over 15 up to 30 minutes, percent": 10, "over 30 up to 60 minutes, percent": 15,
               "slack, times the interval": 1.01, "slack, seconds": 1},
}
tables.TABLES["load_study_power_factor"] = {
    "basis": "product",
    "believed_to_match": "Not a code value: this pack's own estimate of 0.80 for unknown power factor. It caps a "
                         "higher stated value at 0.95 unless the worksheet's clamp comparison supports that value.",
    "values": {"when not given": 0.80, "highest worked": 0.95},
}

tables.TABLES.setdefault("load_study_heavy_ends", {
    "basis": "product",
    "believed_to_match": "Not a code value: Fieldcraft sensitivity scenarios for unmeasured inputs. The largest "
                         "nonnegative phase current can be at most 3 times a three-leg mean or 2 times a two-leg mean. A nonnegative "
                         "15-minute window wholly inside a half-hour or hour has an average at most 2 or 4 times "
                         "that period's average, respectively. For unknown power factor, 0.50 and 1.0 are scenario "
                         "inputs. Confirm the actual inputs at the job before relying on the combined comparison.",
    "values": {"highest phase over the average phase, not measured, three-phase: heavy end, times": 3,
               "highest phase over the average phase, not measured, 120/240 single-phase: heavy end, times": 2,
               "15 minute peak over a half-hour demand: heavy end, times": 2,
               "15 minute peak over an hourly demand: heavy end, times": 4,
               "power factor of kW readings, not given: heavy end": 0.50,
               "power factor of kW readings, not given: light end": 1.0},
})

tables.TABLES.setdefault("load_study_bills_season", {
    "basis": "product",
    "believed_to_match": "Not a code value: this pack's own line. This pack's own lines, not code values. On the monthly bills, months at zero are a season off "
                         "when they sit together as one run (it may wrap from the last month to the first), at least "
                         "the months here, with at least the live months here. The study runs on the live months.",
    "values": {"months at zero in the run, at least": 2, "live months, at least": 2},
})

_RULE = tables.TABLES["load_study_rule"]["values"]
MULT = float(_RULE["existing peak multiplier"])
WINDOW = float(_RULE["demand window, minutes"])
DAYS_30 = float(_RULE["the 30 day way, least days"])
MONTHS = int(_RULE["monthly bills for a year, least months"])
CONT = float(tables.TABLES["load_study_continuous_new_load"]["values"]["continuous new load multiplier"])
_PA = tables.TABLES["load_study_phase_allowance"]["values"]
ALLOW_HIGH = float(_PA["percent over, 120/240 and 220 to 250 V three-phase"])
ALLOW_208 = float(_PA["percent over, 208Y/120 three-phase"])
ALLOW = float(_PA["percent over, everywhere else"])
CLAMP_USE = float(_PA["clamps set it at or over, percent of the recorded peak"])
_SC = tables.TABLES["load_study_scale_check"]["values"]
SCALE_PCT = float(_SC["recording within, percent of the clamps"])
PF_IMPLIED_MAX = float(_SC["kW with no power factor given: highest power factor the clamps may imply"])
_YR = tables.TABLES["load_study_year"]["values"]
YEAR_DAYS = float(_YR["least span, days"])
YEAR_PCT = float(_YR["least covered, percent"])
_HO = tables.TABLES["load_study_holes"]["values"]
GAP_X = float(_HO["gap: spacing over, times the interval"])
ROUTINE_PCT = float(_HO["routine zero: more than, percent of that weekday's dates"])
ROUTINE_DATES = int(_HO["routine zero: least dates"])
ZERO_LONG_D = float(_HO["stretch at zero longer than, days"])
ZERO_END_H = float(_HO["stretch at zero to the end of the recording, hours"])
LOST_DAY_PCT = float(_HO["busy day missing, percent of its busy hours or more"])
BESIDE_PCT = float(_HO["beside a window within, percent of the peak"])
BUSY_TOP = float(_HO["busy hours: top percent of windows"])
BUSY_PCT = float(_HO["holes in the busy hours over, percent"])
BRIDGE_MIN = float(_HO["bridged hole, longest minutes"])
BRIDGE_PCT = float(_HO["bridged holes, percent of the stretch"])
FROZEN_H = float(_HO["frozen stretch, hours"])
COARSEST = float(_HO["coarsest reading interval, minutes"])
_CR = tables.TABLES["load_study_coarse_raise"]["values"]
RAISE_30 = float(_CR["over 15 up to 30 minutes, percent"])
RAISE_60 = float(_CR["over 30 up to 60 minutes, percent"])
SLACK_X = float(_CR["slack, times the interval"])
SLACK_S = float(_CR["slack, seconds"])
_PFT = tables.TABLES["load_study_power_factor"]["values"]
PF_DEFAULT = float(_PFT["when not given"])
_HE = tables.TABLES["load_study_heavy_ends"]["values"]
# The heavy ends as percents over, the way the working figures are carried.
ALLOW_HEAVY_3PH = (float(_HE["highest phase over the average phase, not measured, three-phase: heavy end, times"])
                   - 1.0) * 100.0
ALLOW_HEAVY_1PH = (float(_HE["highest phase over the average phase, not measured, 120/240 single-phase: heavy end, "
                             "times"]) - 1.0) * 100.0
RAISE_30_HEAVY = (float(_HE["15 minute peak over a half-hour demand: heavy end, times"]) - 1.0) * 100.0
RAISE_60_HEAVY = (float(_HE["15 minute peak over an hourly demand: heavy end, times"]) - 1.0) * 100.0
PF_HEAVY = float(_HE["power factor of kW readings, not given: heavy end"])
PF_LIGHT = float(_HE["power factor of kW readings, not given: light end"])
_BS = tables.TABLES["load_study_bills_season"]["values"]
SEASON_ZERO = int(_BS["months at zero in the run, at least"])
SEASON_LIVE = int(_BS["live months, at least"])
PF_CAP = float(_PFT["highest worked"])

EPS = 1e-6
NOT_DONE = ("It compares one number with one limit. It does not size the overcurrent device, the conductors, or the "
            "bus, and it does not check the fault current for the new total. The code also wants the feeder "
            "protected and the service given overload protection, and that is not checked here. Every load on this "
            "service has to pass through the point where the meter or recorder sat; a recorder on the load side of "
            "part of the load reads low. A new load that replaces an old one gets no credit for the load coming out. "
            "The neutral is not checked. A utility's export is taken at face value: if the bill shows a meter "
            "multiplier, the export has to have it applied. With on-site generation, a reading under zero is the "
            "building sending power out, and it is a reading; the generation's full rating is added back. A zero is a "
            "reading unless it could hide the peak: a zero in the busy hours at a time this building does not usually "
            "read zero, a zero like that beside a window near the peak, a stretch at zero over 7 days, and a day or more "
            "at zero to the end of the recording with such a zero in it are holes. "
            "The 1.25 on the existing peak is the code's; the 1.25 on a continuous new "
            "load is this pack's reading of the feeder and service rules.")


def _slack(minutes: float) -> float:
    return minutes * SLACK_X + SLACK_S / 60.0


# ---------------------------------------------------------------- small readers
def _given(d, key) -> bool:
    return d.get(key) not in (None, "")


# A peak over this many times the rating is a unit slip (watts typed as kW), not a building: refused, not worked.
UNIT_SLIP_X = 20


def _a(x: float) -> str:
    """Amps to one decimal, the way the contract writes them: 445.0, 1,234.5. A half rounds up: 356.25 is 356.3."""
    return half_up(x, 1)


def _against(total: float, limit: float) -> tuple:
    """The total and the limit as printed side by side. When the tenth would print a total that is over (or under)
    the limit as equal to it, or the wrong way round (700.1 A against 700.08 A for a 700.05 A total), both get the
    decimals that show which side it is on."""
    shown, shown_limit = _a(total), fmt(limit)
    st, sl = float(shown.replace(",", "")), float(shown_limit.replace(",", ""))
    if total != limit and ((st < sl) != (total < limit) or (st > sl) != (total > limit)):
        return pair(total, limit, 1)
    return shown, shown_limit


def _words(s) -> str:
    return " ".join(str(s).strip().lower().replace("-", " ").replace("_", " ").split())


def _num(d, key, lo, hi, hint, positive=False):
    try:
        return need(d, key, float, minimum=lo, maximum=hi, positive=positive)
    except ValueError as exc:
        raise ValueError(f"{exc} {hint}")


def _yes_no(d, key, ask) -> bool:
    if not _given(d, key):
        raise ValueError(f"Missing input: {key}. {ask} Yes or no. Do not guess.")
    return yes_no(d.get(key), key)


def _refuse_keys(d) -> None:
    keys = [str(k) for k in dict.keys(d)]
    for k in keys:
        if k in TAKEN_OUT:
            raise ValueError(f"Input '{k}' is not one this calculator takes. It was taken out on purpose. "
                             f"{TAKEN_OUT[k]} Nothing was calculated.")
    extra = [k for k in keys if k not in ALL_KEYS]
    if extra:
        raise ValueError(f"Input{'s' if len(extra) > 1 else ''} {', '.join(repr(k) for k in extra)} "
                         f"{'are' if len(extra) > 1 else 'is'} not one this calculator takes. It takes "
                         f"{', '.join(ALL_KEYS)}. Nothing was calculated.")


_SOURCE = {"utility": "utility", "utility meter": "utility", "revenue meter": "utility", "utility data": "utility",
           "the utility": "utility", "utility interval data": "utility", "bills": "utility", "utility bills": "utility",
           "recorder": "recorder", "logger": "recorder", "data logger": "recorder", "power logger": "recorder",
           "power quality meter": "recorder", "a recorder": "recorder", "my recorder": "recorder"}


def _source(d) -> str:
    if not _given(d, "data_source"):
        raise ValueError("Missing input: data_source. Ask whose meter made the data: 'utility' for a revenue meter's "
                         "interval data or bills, 'recorder' for a logger the user or someone hung. Do not guess.")
    s = _SOURCE.get(_words(d.get("data_source")))
    if s is None:
        raise ValueError(f"Input 'data_source' should be 'utility' or 'recorder', got {d.get('data_source')!r}. Ask "
                         "whose meter made the data.")
    return s


_UNITS = {"a": "amps", "amp": "amps", "amps": "amps", "ampere": "amps", "amperes": "amps",
          "kw": "kw", "kilowatt": "kw", "kilowatts": "kw", "kva": "kva", "kilovolt amps": "kva",
          "kilovolt amperes": "kva", "kwh": "kwh", "kilowatt hour": "kwh", "kilowatt hours": "kwh",
          "kvah": "kvah", "kilovolt amp hours": "kvah"}
_REACTIVE = ("kvar", "kvarh", "kilovar", "kilovars", "var", "vars", "varh", "reactive")
_SHOW = {"amps": "A", "kw": "kW", "kva": "kVA", "kwh": "kWh", "kvah": "kVAh"}
_REACTIVE_WORDS = ("kVAR and kVARh are reactive power. They are not demand and not the current, so they cannot run "
                   "this study.")
_COLUMN_TOKENS = {"kw": "kw", "kva": "kva", "kwh": "kwh", "kvah": "kvah",
                  "amp": "amps", "amps": "amps", "ampere": "amps", "amperes": "amps"}
_ENERGY_WORDS = ("usage", "consumption", "energy")
_UNIT_HEADERS = ("units", "unit", "uom", "unit of measure")

def _units_of(raw) -> str:
    w = _words(raw)
    if w in _REACTIVE or w.replace(" ", "") in _REACTIVE:
        raise ValueError(f"Input 'units' is {raw!r}. {_REACTIVE_WORDS} Ask for the kW, kVA, kWh, kVAh, or amp readings.")
    u = _UNITS.get(w) or _UNITS.get(w.replace(" ", ""))
    if u is None:
        raise ValueError(f"Input 'units' should be amps, kW, kVA, kWh, or kVAh, got {raw!r}. Ask what the meter "
                         "recorded.")
    return u


def _column_units(name):
    s = str(name).lower()
    flat = re.sub(r"[^a-z0-9]", "", s)
    toks = re.split(r"[^a-z0-9]+", s)
    if "kvar" in flat or "reactive" in flat or any(t in ("var", "vars", "varh") for t in toks):
        raise ValueError(f"The column '{name}' reads like reactive power (kVAR or kVARh). {_REACTIVE_WORDS} Ask which "
                         "column holds kW, kVA, kWh, kVAh, or amps, and run that one.")
    found = set()
    if "kvah" in flat:
        found.add("kvah")
    if "kwh" in flat:
        found.add("kwh")
    for t in toks:
        if t in _COLUMN_TOKENS:
            found.add(_COLUMN_TOKENS[t])
    if re.search(r"[\(\[]\s*a\s*[\)\]]", s):
        found.add("amps")
    words = set(re.split(r"[^a-z]+", s))
    energy = next((w for w in _ENERGY_WORDS if w in words), None)
    return found, energy


def _guard_column(col, units):
    """The column name has to agree with units when it names a unit."""
    named, energy = _column_units(col)
    if named and units not in named:
        says = " or ".join(_SHOW[u] for u in sorted(named))
        raise ValueError(f"The column '{col}' says {says}, but units says {_SHOW[units]}. Those are different numbers: "
                         "kWh in 15 minutes is a quarter of the kW, and kW read as amps is a different building. Ask "
                         "which unit the meter recorded and set units to match.")
    if energy and units in ("kw", "kva", "amps"):
        raise ValueError(f"The column '{col}' is named '{energy}', and utility exports put kWh, the energy in each "
                         f"interval, in a column named like that. Read as {_SHOW[units]}, 15 minute kWh comes out four "
                         "times low. Ask what unit the column holds. If it is kWh, set units to kWh.")


def _number(v, where):
    """A reading as a float, or None when it is blank or not a number. A decimal comma is asked about."""
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        x = float(v)
    else:
        s = str(v).strip()
        if not s:
            return None
        x = number_from_text(s)
        if x is None:
            if re.fullmatch(r"[+-]?\d*,\d+", s) or re.fullmatch(r"[+-]?[\d,]*\d,\d{1,2}", s):
                raise ValueError(f"{where} is {s!r}. A comma only goes between thousands, so I cannot tell if that is "
                                 "a decimal. Ask what the number is, and send decimals with a point.")
            return None
    return x if math.isfinite(x) else None


# ---------------------------------------------------------------- the file
def _decode(data: bytes, name: str) -> str:
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        enc = "utf-16"
    elif data[:3] == b"\xef\xbb\xbf":
        enc = "utf-8-sig"
    elif b"\x00" in data[:400]:
        enc = "utf-16-le" if data[1:2] == b"\x00" else "utf-16-be"
    else:
        enc = "utf-8"
    try:
        return data.decode(enc)
    except UnicodeDecodeError:
        raise ValueError(f"{name} is not plain text this calculator can read. If it came out of Excel, save it again "
                         "as 'CSV UTF-8' and send that.")


def _find_col(cols, name, fname, what):
    col = name if name in cols else next((c for c in cols if c.strip().lower() == str(name).strip().lower()), None)
    if col is None:
        raise ValueError(f"No column '{name}' in {fname}. Columns are: {', '.join(cols)}. Ask which one holds the "
                         f"{what}.")
    return col


_CLOCK_ONLY = re.compile(r"\s*\d{1,2}:\d{2}(:\d{2})?\s*([AaPp][Mm])?\s*")
_DATE_ONLY = re.compile(r"\s*(\d{4}-\d{1,2}-\d{1,2}|\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4})\s*")


def _read_csv(path, column, time_column, date_column, meter_csv: MeterCsvCapture | None):
    """Rows of (reading, time text), the real column name, the file's own units if it has a units column, and how
    many lines sat above the header. The header is the first row that holds the named column."""
    p = Path(str(path))
    if meter_csv is not None and meter_csv.expected_digest is not None:
        data = meter_csv.read_saved()
    else:
        p = p.expanduser()
        if p.is_dir():
            raise ValueError(f"{path} is a folder, not a file. Ask for the path to the CSV file itself.")
        if not p.exists():
            raise ValueError(f"No file at {path}. Ask for the right path to the CSV.")
        try:
            data = p.read_bytes()
        except OSError as exc:
            raise ValueError(f"Cannot open {p.name} ({exc.strerror or 'no access'}). Ask the user to check the file.")
    if meter_csv is not None:
        meter_csv.data = data
    text = _decode(data, p.name)
    try:
        lines = [row for row in csv.reader(io.StringIO(text, newline="")) if any(str(c).strip() for c in row)]
    except csv.Error as exc:
        raise ValueError(f"{p.name} cannot be read as a CSV ({exc}). Ask the user to save it again as CSV.")
    if not lines:
        raise ValueError(f"{p.name} is empty. Ask for the file with its column names on top.")
    want = str(column).strip().lower()
    head = next((i for i, row in enumerate(lines) if any(str(c).strip().lower() == want for c in row)), None)
    if head is None:
        widest = max(lines, key=len)
        raise ValueError(f"No column '{column}' in {p.name}. The widest row reads: {', '.join(widest)}. Ask which one "
                         "holds the readings.")
    cols = lines[head]
    twins = [c for c in cols if str(c).strip().lower() == want]
    if len(twins) > 1:
        raise ValueError(f"{p.name} has {len(twins)} columns named '{twins[0]}'. Say which one holds the readings: "
                         "rename the other in the file, or give the column by a name that only one carries.")
    col = _find_col(cols, column, p.name, "readings")
    tcol = _find_col(cols, time_column, p.name, "times")
    dcol = _find_col(cols, date_column, p.name, "dates") if date_column else None
    ucol = next((c for c in cols if str(c).strip().lower() in _UNIT_HEADERS), None)
    at = {nm: cols.index(nm) for nm in (col, tcol, dcol, ucol) if nm is not None}

    def cell(row, nm):
        k = at.get(nm)
        return row[k] if k is not None and k < len(row) else None

    rows, file_units = [], []
    for row in lines[head + 1:]:
        t = cell(row, tcol)
        if dcol:
            t = f"{str(cell(row, dcol) or '').strip()} {str(t or '').strip()}".strip()
        rows.append((cell(row, col), t))
        if ucol is not None:
            u = str(cell(row, ucol) or "").strip()
            if u and u not in file_units:
                file_units.append(u)
    if not dcol:
        seen = [str(t).strip() for _, t in rows if str(t or "").strip()]
        others = [c for c in cols if c not in (col, tcol)]
        if seen and all(_CLOCK_ONLY.fullmatch(s) for s in seen):
            dates = [c for c in others if "date" in str(c).lower()]
            raise ValueError(f"The time column '{tcol}' holds only the time of day, like {seen[0]!r}, with no date. "
                             + (f"The date looks to be in '{dates[0]}'. Give date_column '{dates[0]}' and time_column "
                                f"'{tcol}', and the two are joined." if dates else
                                "Ask which column holds the date and give it as date_column."))
        if len(seen) > 1 and all(_DATE_ONLY.fullmatch(s) for s in seen):
            clocks = [c for c in others if "time" in str(c).lower() or "start" in str(c).lower()]
            raise ValueError(f"The time column '{tcol}' holds only the date, like {seen[0]!r}, with no time of day. "
                             + (f"The time looks to be in '{clocks[0]}'. Give date_column '{tcol}' and time_column "
                                f"'{clocks[0]}', and the two are joined." if clocks else
                                "Ask which column holds the time of day, and give this one as date_column."))
    return rows, col, (ucol, file_units), head


# ---------------------------------------------------------------- times
_SLASH = re.compile(r"(\d{1,2})[/.-](\d{1,2})[/.-](\d{4}|\d{2})[ T,]+(\d{1,2}):(\d{2})(?::(\d{2})(?:\.\d+)?)?\s*"
                    r"([AaPp])\.?[Mm]\.?")
_SLASH_24 = re.compile(r"(\d{1,2})[/.-](\d{1,2})[/.-](\d{4}|\d{2})[ T,]+(\d{1,2}):(\d{2})(?::(\d{2})(?:\.\d+)?)?()")
_ISO = re.compile(r"\d{4}-\d{1,2}-\d{1,2}[ T]\d{1,2}:\d{2}.*")


def _iso(s: str):
    if not _ISO.fullmatch(s):
        return None
    t = s[:-1] + "+00:00" if s[-1] in "Zz" else s
    try:
        return datetime.fromisoformat(t)
    except ValueError:
        return None


def _slash(m, dayfirst: bool):
    a, b, y, h, mi, sec, ap = m.groups()
    a, b, y, h = int(a), int(b), int(y), int(h)
    mo, d = (b, a) if dayfirst else (a, b)
    if y < 100:
        y += 2000
    if ap:
        if not 1 <= h <= 12:
            return None
        h = h % 12 + (12 if ap.lower() == "p" else 0)
    try:
        return datetime(y, mo, d, h, int(mi), int(sec or 0))
    except ValueError:
        return None


def _naive(t):
    return t if t.tzinfo is None else (t - t.utcoffset()).replace(tzinfo=None)


def _backward(ts) -> int:
    """How many steps run backward once the list is turned to run oldest first (by its first and last time). One
    step back of an hour or less each year is the clock falling back, and is not counted."""
    v = [_naive(t) for t in ts if t is not None]
    if len(v) < 2:
        return 0
    if v[0] > v[-1]:
        v = v[::-1]
    back = [a - b for a, b in zip(v, v[1:]) if b < a]
    short = sum(1 for x in back if x <= timedelta(minutes=60))
    years = (v[-1] - v[0]).days // 365 + 1
    return len(back) - min(short, years)


def _read_times(raw):
    """Each time as a datetime, or None when it cannot be read, and a note when the dates were read day first."""
    iso, sl = [None] * len(raw), [None] * len(raw)
    for i, v in enumerate(raw):
        if v is None or isinstance(v, bool):
            continue
        s = str(v).strip()
        if not s:
            continue
        t = _iso(s)
        if t is not None:
            iso[i] = t
            continue
        m = _SLASH.fullmatch(s) or _SLASH_24.fullmatch(s)
        if m:
            sl[i] = m
    ms = [m for m in sl if m]
    dayfirst, note = False, ""
    if ms:
        f1 = any(int(m.group(1)) > 12 for m in ms)
        f2 = any(int(m.group(2)) > 12 for m in ms)
        if f1 and f2:
            raise ValueError("Some dates have a first field over 12 and some a second field over 12, so they are not "
                             "all written one way. Ask for the times written one way, like 2026-07-14 15:00.")
        if f1:
            dayfirst, note = True, "a first field over 12 shows the dates are written day first"
        elif not f2:
            mf = [iso[i] if iso[i] else (_slash(sl[i], False) if sl[i] else None) for i in range(len(raw))]
            df = [iso[i] if iso[i] else (_slash(sl[i], True) if sl[i] else None) for i in range(len(raw))]
            if _backward(mf) > 0 and _backward(df) == 0:
                dayfirst, note = True, "read month first the times run out of order, and read day first they are in order"
    out = [iso[i] if iso[i] is not None else (_slash(sl[i], dayfirst) if sl[i] else None) for i in range(len(raw))]
    return out, note


def _us_changes(year: int):
    mar1, nov1 = date(year, 3, 1), date(year, 11, 1)
    spring = mar1 + timedelta(days=(6 - mar1.weekday()) % 7 + 7)
    fall = nov1 + timedelta(days=(6 - nov1.weekday()) % 7)
    return spring, fall


def _clock_fix(local, usual):
    """Undo a daylight saving change in local times with no zone, only on the United States change dates.
    Spring: the 02:00 hour is skipped. Fall: the 01:00 hour repeats. Returns (times on one clock, notes)."""
    out, shift, notes, used = [local[0]], timedelta(0), [], set()
    one, two, three = time(1, 0), time(2, 0), time(3, 0)
    for i in range(1, len(local)):
        a, b = local[i - 1], local[i]
        d = (b - a).total_seconds() / 60.0
        spring, fall = _us_changes(b.year)
        if (abs(d - (usual + 60.0)) < EPS and ("s", b.year) not in used and a.date() == spring == b.date()
                and a.time() < three and b.time() > two):
            used.add(("s", b.year))
            shift -= timedelta(minutes=60)
            notes.append(f"clock set ahead one hour at {b:%Y-%m-%d %H:%M}")
        elif (abs(d - (usual - 60.0)) < EPS and ("f", b.year) not in used and a.date() == fall == b.date()
              and one <= a.time() <= two and one <= b.time() <= two):
            used.add(("f", b.year))
            shift += timedelta(minutes=60)
            notes.append(f"clock set back one hour at {b:%Y-%m-%d %H:%M}")
        out.append(b + shift)
    return out, notes


def _lower_median(xs):
    s = sorted(xs)
    return s[(len(s) - 1) // 2]


def _parse_one(s, dayfirst: bool):
    """One time, read the way the data was read."""
    s = str(s).strip()
    t = _iso(s)
    if t is not None:
        return t
    m = _SLASH.fullmatch(s) or _SLASH_24.fullmatch(s)
    return _slash(m, dayfirst) if m else None


def _windows(starts, ends, vals, blocks, window):
    """Every window of `window` minutes that starts or ends on a reading boundary, inside one unbroken run. A run
    shorter than the window is used as one window of the time it has. Returns (end, value, reading index, start),
    sorted by end."""
    found = {}
    for i0, i1 in blocks:
        lo, hi = starts[i0], ends[i1]
        if hi - lo < window - EPS:
            tot = sum(vals[k] * (ends[k] - starts[k]) for k in range(i0, i1 + 1))
            found[round(hi, 6)] = (hi, tot / (hi - lo), i1, lo)
            continue
        cands = []
        for j in range(i0, i1 + 1):
            if starts[j] + window <= hi + EPS:
                cands.append(starts[j] + window)
            if ends[j] - window >= lo - EPS:
                cands.append(ends[j])
        for e in cands:
            key = round(e, 6)
            if key in found:
                continue
            a = e - window
            k = bisect.bisect_right(ends, a + EPS, i0, i1 + 1)
            tot = 0.0
            while k <= i1 and starts[k] < e - EPS:
                x0, x1 = max(starts[k], a), min(ends[k], e)
                if x1 > x0:
                    tot += vals[k] * (x1 - x0)
                k += 1
            j_end = min(bisect.bisect_left(ends, e - EPS, i0, i1 + 1), i1)
            found[key] = (e, tot / window, j_end, a)
    return [found[k] for k in sorted(found)]


def _frozen_runs(vals, starts, ends, minutes):
    """Runs of one value above zero repeated, each `minutes` or longer. Returns (first index, last index)."""
    out, j, n = [], 0, len(vals)
    while j < n:
        k = j
        while k + 1 < n and vals[k + 1] == vals[j]:
            k += 1
        if vals[j] <= 0:
            j = k + 1
            continue
        if ends[k] - starts[j] >= minutes - EPS:
            out.append((j, k))
        j = k + 1
    return out


def _dur(minutes: float) -> str:
    if minutes >= 2880:
        return f"{fmt(minutes / 1440.0, 1)} days"
    if minutes >= 120:
        return f"{fmt(minutes / 60.0, 1)} h"
    return f"{fmt(minutes, 1)} min"


def _days(minutes: float) -> str:
    d = minutes / 1440.0
    if abs(d - round(d)) <= 1.0 / 1440.0:
        n = int(round(d))
        return "1 day" if n == 1 else f"{n} days"
    if d < 2:
        return f"{fmt(minutes / 60.0, 1)} h"
    return f"{math.floor(d * 10 + 1e-9) / 10:.1f} days"


def _zone(t) -> str:
    if t.tzinfo is None:
        return "clock time as recorded, no zone given"
    off = t.utcoffset().total_seconds() / 60.0
    sign = "+" if off >= 0 else "-"
    off = abs(off)
    return f"UTC{sign}{int(off // 60):02d}:{int(off % 60):02d}"


def _busy_hours(wins, wall_at) -> list:
    """The clock hours of the day that hold the top 5 percent of the windows given (the windows that carry load)."""
    top = max(1, int(math.ceil(len(wins) * BUSY_TOP / 100.0)))
    ranked = sorted(range(len(wins)), key=lambda i: -wins[i][1])[:top]
    return sorted({wall_at((wins[i][0] + wins[i][3]) / 2.0).hour for i in ranked})


def _zero_runs(vals) -> list:
    """Stretches of readings at zero, one after another. A reading under zero is not part of one: without on-site
    generation it is refused before this, and with it the building is sending power out, which is a reading."""
    out, j, n = [], 0, len(vals)
    while j < n:
        if vals[j] != 0:
            j += 1
            continue
        k = j
        while k + 1 < n and vals[k + 1] == 0:
            k += 1
        out.append((j, k))
        j = k + 1
    return out


def _zero_holes(raw, starts, ends, wall, interval, busy, loaded, peak):
    """The one zero rule, the same for every source. Returns (holes, dark days). Each
    hole is (first index, last index, rule): 1 busy and not routine, 2 beside the peak and not routine, 3 over 7 days
    whatever the schedule, 4 a day or more to the end unless every zero in it is routine. Rules 3 and 4 take the whole
    stretch; rules 1 and 2 take only its zeros that are not routine. A dark day (zeros that are not routine on every
    busy hour of a date) is read as a day the load never came on, and counts toward the recording. It is always a
    doubt: if the recorder or the data was off that day, the peak may be in it."""
    n = len(raw)
    runs = _zero_runs(raw)
    if not runs:
        return [], [], (0, [])
    slot = max(1.0, round(interval))
    mids = [wall[j] - timedelta(minutes=(ends[j] - starts[j]) / 2.0) for j in range(n)]

    def key(j):
        t = mids[j]
        return t.weekday(), int((t.hour * 60 + t.minute + t.second / 60.0) // slot)

    # Routine: that weekday reads zero at that time of day on more than half of its dates, and on 3 at least. A
    # date is at zero there when every reading at that time of day is at zero or under.
    at = {}
    for j in range(n):
        dk = (key(j), mids[j].date())
        at[dk] = at.get(dk, True) and raw[j] <= 0
    dates, zdates = {}, {}
    for (k, _), z in at.items():
        dates[k] = dates.get(k, 0) + 1
        if z:
            zdates[k] = zdates.get(k, 0) + 1
    routine = {k for k, z in zdates.items() if z >= ROUTINE_DATES and z > ROUTINE_PCT / 100.0 * dates[k]}
    line = (1.0 - BESIDE_PCT / 100.0) * peak - 1e-12
    near = sorted((w for w in loaded if w[1] >= line), key=lambda w: w[0])
    near_e = [w[0] for w in near]

    # Rules 3 and 4 come first and take the whole stretch.
    whole = {}
    for a, b in runs:
        length = ends[b] - starts[a]
        if length > ZERO_LONG_D * 1440.0 + EPS:
            whole[(a, b)] = 3
        elif (length >= ZERO_END_H * 60.0 - EPS and b == n - 1
              and not all(key(j) in routine for j in range(a, b + 1))):
            # A day or more at zero to the end: a recorder that came off does not come back. A tail whose every zero
            # is routine (a closed weekend at the end) is what the building does then, and could not hide the peak.
            whole[(a, b)] = 4
    in_whole = set()
    for a, b in whole:
        in_whole.update(range(a, b + 1))

    # A half-dark day: zeros on half or more of a date's busy minutes, on a date with a zero in its busy hours that is
    # not routine. The
    # load never fully came on that day; a dark day is where the half is the whole. Those zeros are readings, and the
    # date a doubt.
    busy_set = set(busy)
    half = LOST_DAY_PCT / 100.0 * len(busy_set) * 60.0 - 1e-6
    # The half counts every zero of the date's busy hours, routine or not, on a date that has zeros that are not
    # routine: a feeder whose units stop early on most days reads routine zeros in its busy hours, and its cool day
    # never came on at all.
    # That zero has to fall in the busy hours itself: a store dark every Sunday whose night load flickers at the
    # meter's cutoff has stray night zeros, and they say nothing about its Sunday.
    def in_busy(j):
        t0, t1 = wall[j] - timedelta(minutes=ends[j] - starts[j]), wall[j]
        while t0 < t1:
            if t0.hour in busy_set:
                return True
            t0 = t0.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
        return False

    nr_dates = {mids[j].date() for j in range(n)
                if raw[j] == 0 and key(j) not in routine and j not in in_whole and in_busy(j)}
    zmin = {}
    for j in range(n):
        if raw[j] != 0 or j in in_whole or mids[j].date() not in nr_dates:
            continue
        t0 = wall[j] - timedelta(minutes=ends[j] - starts[j])
        t1 = wall[j]
        while t0 < t1:
            nxt = min(t0.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1), t1)
            if t0.hour in busy_set:
                zmin[t0.date()] = zmin.get(t0.date(), 0.0) + (nxt - t0).total_seconds() / 60.0
            t0 = nxt
    dark = sorted((dd, m) for dd, m in zmin.items() if m >= half)
    dark_set = {dd for dd, _ in dark}

    def counts(j):
        """A zero that rules 1 and 2 can call a hole: not routine, and not on a half-dark day."""
        return key(j) not in routine and mids[j].date() not in dark_set

    out = []
    for a, b in runs:
        why = whole.get((a, b))
        if why:
            out.append((a, b, why))
            continue
        if any(mids[j].hour in busy_set and counts(j) for j in range(a, b + 1)):
            why = 1
        else:
            # A window near the peak within one interval of the stretch, and a zero of it, near that window, that is
            # not routine.
            k = bisect.bisect_left(near_e, starts[a] - interval - EPS)
            while why is None and k < len(near) and near[k][3] <= ends[b] + interval + EPS:
                s0, e0 = near[k][3], near[k][0]
                for j in range(a, b + 1):
                    if starts[j] <= e0 + interval + EPS and ends[j] >= s0 - interval - EPS and counts(j):
                        why = 2
                        break
                k += 1
        if not why:
            continue
        # Rules 1 and 2 take only the part that is not routine; the routine zeros joined to it stay readings.
        j = a
        while j <= b:
            if not counts(j):
                j += 1
                continue
            k = j
            while k + 1 <= b and counts(k + 1):
                k += 1
            out.append((j, k, why))
            j = k + 1
    # Zeros that are not routine and that no rule called a hole or a dark day: a night that reads zero where every
    # other night reads load. They stay readings, and the answer says they are there.
    taken = set(in_whole)
    for a, b, _ in out:
        taken.update(range(a, b + 1))
    stray = [j for j in range(n) if raw[j] == 0 and j not in taken and key(j) not in routine
             and mids[j].date() not in dark_set]
    return out, dark, (sum(ends[j] - starts[j] for j in stray), sorted({mids[j].date() for j in stray}))


# ---------------------------------------------------------------- the interval data
def _interval(r: Result, rows, units: str, onsite: bool, where: str) -> dict:
    """Read timed readings, find and place every hole, and roll the rest into 15 minute demand."""
    total_rows = len(rows)
    vals_in = [_number(v, f"Reading {i + 1}") for i, (v, _) in enumerate(rows)]
    times_in, df_note = _read_times([t for _, t in rows])
    keep = [i for i in range(total_rows) if vals_in[i] is not None and times_in[i] is not None]
    bad = total_rows - len(keep)
    # A numeric row can fall outside the timed span and leave no gap in it.
    unplaced = [(i + 1, v) for i, v in enumerate(vals_in) if v is not None and times_in[i] is None]
    if not keep:
        shown = next((t for _, t in rows if str(t or "").strip()), None)
        if any(v is not None for v in vals_in) and shown is not None:
            raise ValueError(f"None of the times could be read, so nothing was calculated. One of them is {shown!r}. "
                             "Ask for times like 2026-07-14 15:00, 07/14/2026 3:00 PM, or 2026-07-14T15:00-05:00.")
        raise ValueError("The meter data has no readable readings in it. Ask for the data again.")
    raw = [vals_in[i] for i in keep]
    parsed = [times_in[i] for i in keep]
    rown = [i + 1 for i in keep]
    neg = [k for k, x in enumerate(raw) if x < 0]
    if neg and not onsite:
        k = neg[0]
        raise ValueError(f"Reading {rown[k]} is {fmt(raw[k], 2)}, below zero, and {len(neg)} reading(s) in all are "
                         "below zero. That is a CT on backward or power flowing out. Negative readings are taken only "
                         "when solar, a generator in parallel, or a battery ran: give onsite_generation_or_peak_shaving "
                         "yes if one did. Otherwise ask for the data with the CT the right way round.")
    aware = [t.tzinfo is not None for t in parsed]
    if any(aware) and not all(aware):
        raise ValueError("Some times carry a zone (like -05:00 or Z) and some do not. Times with and without a zone "
                         "may not be mixed. Ask for the times all one way.")
    r.step("Meter data", "readings in, as recorded, each with its own time", where,
           f"{len(raw)} readings, {_SHOW[units]}" + (f", {bad} unreadable row(s) excluded" if bad else ""))
    if df_note:
        r.step("Dates read day first", df_note, f"first time {rows[keep[0]][1]!r}", "day, month, year")
    if len(raw) < 2:
        raise ValueError("One reading is not a recording: the interval comes from the times, and one time has no "
                         "spacing. Ask for the data.")
    if _naive(parsed[0]) > _naive(parsed[-1]):
        raw.reverse()
        parsed.reverse()
        rown.reverse()
        r.step("Newest first", "the file runs newest first, so it was turned around to run oldest first", "",
               "turned around")
    if all(aware):
        real = [_naive(t) for t in parsed]
        wall = [t.replace(tzinfo=None) for t in parsed]
    else:
        wall = list(parsed)
        usual0 = _lower_median([(b - a).total_seconds() / 60.0 for a, b in zip(wall, wall[1:])])
        real, notes = _clock_fix(wall, usual0)
        if notes:
            r.step("Daylight saving", "only on the United States change dates: the second Sunday of March, when the "
                   "02:00 hour is skipped, and the first Sunday of November, when the 01:00 hour repeats",
                   "; ".join(notes), f"{len(notes)} clock change(s), kept on one clock")
    for k in range(1, len(real)):
        if real[k] <= real[k - 1]:
            same = real[k] == real[k - 1]
            raise ValueError(f"Reading {rown[k]} ({wall[k]:%Y-%m-%d %H:%M}) "
                             + ("has the same time as the one before it. Two readings with one time are refused, "
                                "except the repeated hour when the clocks go back in November."
                                if same else f"is earlier than the one before it ({wall[k - 1]:%Y-%m-%d %H:%M})."
                                " The times have to run in order.")
                             + " Ask for the data again.")
    n = len(raw)
    ends = [(t - real[0]).total_seconds() / 60.0 for t in real]
    diffs = [b - a for a, b in zip(ends, ends[1:])]
    interval = _lower_median(diffs)
    r.use_table("load_study_holes")
    r.use_table("load_study_coarse_raise")
    if interval > _slack(COARSEST) + EPS:
        raise ValueError(f"The readings are {_dur(interval)} apart. Data coarser than {fmt(COARSEST)} minutes is "
                         "refused: it averages the peak away. Ask for 15 minute data, the utility's interval data, or "
                         "the highest demand off each of 12 bills as monthly_demands.")
    r.step("Reading interval", "the usual spacing of the times", f"{len(diffs)} spacings", f"{fmt(interval, 2)} min")
    gap_limit = interval * GAP_X
    starts, brk = [ends[0] - interval], [True]
    for j in range(1, n):
        if diffs[j - 1] <= gap_limit + EPS:
            starts.append(ends[j - 1])
            brk.append(False)
        else:
            starts.append(ends[j] - interval)
            brk.append(True)
    energy = units in ("kwh", "kvah")
    if energy:
        to = "kw" if units == "kwh" else "kva"
        own = [min(e - s, interval) for s, e in zip(starts, ends)]
        dem = [x * 60.0 / m for x, m in zip(raw, own)]
        big = max(range(n), key=lambda j: dem[j])
        longer = [j for j in range(n) if ends[j] - starts[j] > _slack(interval) + EPS]
        r.step(f"{_SHOW[units]} to {_SHOW[to]}", f"{_SHOW[to]} = {_SHOW[units]} / hours of the reading's own spacing "
               "or of the usual interval, whichever is shorter. A reading after a gap is not stretched back across it",
               f"largest: {fmt(raw[big], 3)} / ({fmt(own[big], 2)} / 60)", f"{fmt(dem[big], 1)} {_SHOW[to]}")
        if longer:
            r.step("Energy readings worked high", "these follow a spacing longer than the usual interval and still "
                   "under a gap. Each may be a long reading or the one after a dropped row, so each was worked on the "
                   "usual interval, the shorter time",
                   "; ".join(f"reading {rown[j]} at {wall[j]:%Y-%m-%d %H:%M}, after {fmt(ends[j] - starts[j], 2)} min"
                             for j in longer[:5]) + (f"; and {len(longer) - 5} more" if len(longer) > 5 else ""),
                   f"{len(longer)} reading(s)")
        units = to
    else:
        dem = list(raw)

    def wall_at(m):
        k = min(bisect.bisect_left(ends, m - EPS), n - 1)
        return wall[k] - timedelta(minutes=ends[k] - m)

    # ---- the busy hours, found once, before anything is called a hole: the clock hours that hold the top 5 percent
    # of the windows that carry load, from the readings as they came, zero windows left out of the count.
    heads0 = [j for j in range(n) if brk[j]]
    blocks0 = [(a, (heads0[k + 1] - 1) if k + 1 < len(heads0) else n - 1) for k, a in enumerate(heads0)]
    pre = (_windows(starts, ends, dem, blocks0, WINDOW) if interval <= WINDOW + EPS else
           [(ends[j], dem[j], j, starts[j]) for j in range(n)])
    loaded = [w for w in pre if w[1] > 0]
    if not loaded:
        raise ValueError("Every reading is at zero or under, so there is no load to study. Ask for the data again, and "
                         "check that the recorder or the export carries the readings.")
    busy = _busy_hours(loaded, wall_at)
    pre_peak = max(w[1] for w in loaded)

    # ---- holes: gaps, zeros the one rule calls a hole, and the rows that could not be read.
    zero, dark, stray = _zero_holes(raw, starts, ends, wall, interval, busy, loaded, pre_peak)
    if dark:
        r.step("Dark days", f"zeros that are not routine on {fmt(LOST_DAY_PCT)} percent or more of a date's busy "
               "hours: the load never fully came on. They are readings and count toward the recording, and each date "
               "is a doubt, whatever the days beside it read",
               "; ".join(f"{dd:%Y-%m-%d} ({fmt(m, 0)} of {fmt(len(busy) * 60.0, 0)} busy min at zero)"
                         for dd, m in dark[:6]) + (f"; and {len(dark) - 6} more" if len(dark) > 6 else ""),
               f"{len(dark)} dark or half-dark day(s)")
    why_n = {k: sum(1 for z in zero if z[2] == k) for k in (1, 2, 3, 4)}
    zero_words = (f"a stretch at zero is a hole when a zero in it falls in the busy hours and is not routine (that "
                  f"weekday reads zero at that time of day on more than {fmt(ROUTINE_PCT)} percent of its dates, and "
                  f"on {ROUTINE_DATES} at least), when it is not routine and sits beside a window within "
                  f"{fmt(BESIDE_PCT)} percent of the peak, when it runs longer than {fmt(ZERO_LONG_D)} days, or when "
                  f"it is {fmt(ZERO_END_H)} hours or more and runs to the end with a zero in it that is not routine. "
                  "The same for every source; other zeros are readings")
    gone = [False] * n
    for a, b, _ in zero:
        for j in range(a, b + 1):
            gone[j] = True
    K = [j for j in range(n) if not gone[j]]
    if not K:
        raise ValueError("Every reading sits in a stretch at zero that counts as a hole. Ask for the data again.")
    s2, e2, v2 = [starts[j] for j in K], [ends[j] for j in K], [dem[j] for j in K]
    blocks = []
    for c, j in enumerate(K):
        if blocks and not brk[j] and K[c - 1] == j - 1:
            blocks[-1][1] = c
        else:
            blocks.append([c, c])
    segs = [(s2[a], e2[b]) for a, b in blocks]
    lo_all, hi_all = starts[0], ends[-1]
    holes = []
    cur = lo_all
    for a, b in segs:
        if a > cur + EPS:
            holes.append((cur, a))
        cur = max(cur, b)
    if hi_all > cur + EPS:
        holes.append((cur, hi_all))
    span = hi_all - lo_all
    covered = sum(b - a for a, b in segs)
    hole_min = span - covered

    def wall_len(a, b):
        w = (wall[b] - wall[a]).total_seconds() / 60.0 + (ends[a] - starts[a])
        return max(ends[b] - starts[a], w)

    span_wall = wall_len(0, n - 1)
    tol = min(interval / 2.0, 1.0)      # a clock that drifts a few seconds still records 30 days
    r.step("Calendar time the data covers", "last time - first time + one interval",
           f"{wall[0]:%Y-%m-%d %H:%M} to {wall[-1]:%Y-%m-%d %H:%M}, + {fmt(interval, 2)} min", _days(span_wall))
    r.step("Holes", f"gaps (a spacing over {fmt(GAP_X)} x the interval), zeros ({zero_words}), and rows that could "
           "not be read. Readings in a hole are not counted as load",
           f"{len(holes)} hole(s)" + (f", {len(zero)} of them stretches at zero: " + ", ".join(
               f"{why_n[k]} {w}" for k, w in ((1, "in the busy hours, not routine"), (2, "beside the peak"),
                                               (3, f"over {fmt(ZERO_LONG_D)} days"), (4, "to the end"))
               if why_n[k]) if zero else ""),
           f"{_dur(hole_min)} in all" if holes else "none")
    cov_pct = covered / span * 100.0 if span > 0 else 0.0
    r.step("Covered time", "calendar time - holes", f"{_dur(span)} - {_dur(hole_min)}",
           f"{_dur(covered)}, {cov_pct:.1f}% of the calendar time")

    # ---- the 30 day way: the longest stretch with no hole, bridging short ones
    best = (0.0, (0, 0), 0, 0.0)
    ca, cb, bm, nb = blocks[0][0], blocks[0][1], 0.0, 0
    stretches = []
    for a, b in blocks[1:]:
        gapm = s2[a] - e2[cb]
        if gapm <= BRIDGE_MIN + EPS and bm + gapm < BRIDGE_PCT / 100.0 * (e2[b] - s2[ca]) - 1e-9:
            bm, nb, cb = bm + gapm, nb + 1, b
        else:
            stretches.append((ca, cb, nb, bm))
            ca, cb, bm, nb = a, b, 0.0, 0
    stretches.append((ca, cb, nb, bm))
    for ca, cb, nb, bm in stretches:
        ln = wall_len(K[ca], K[cb])
        if ln > best[0]:
            best = (ln, (ca, cb), nb, bm)
    longest = best[0]
    sa, sb = K[best[1][0]], K[best[1][1]]

    r.use_table("load_study_year")
    first_interval_start = wall[0] - timedelta(minutes=interval)
    if (first_interval_start.month, first_interval_start.day) == (2, 29):
        anniversary = first_interval_start.replace(year=first_interval_start.year + 1, month=3, day=1)
    else:
        anniversary = first_interval_start.replace(year=first_interval_start.year + 1)
    annual_days = (anniversary - first_interval_start).days
    short_days = max(0.0, annual_days - span_wall / 1440.0)
    if short_days * 1440.0 <= tol:
        short_days = 0.0
    if span_wall >= YEAR_DAYS * 1440.0 - tol and cov_pct >= YEAR_PCT - 1e-9:
        way = "year"
        r.step("Annual dataset", f"use {fmt(YEAR_DAYS)} days and {fmt(YEAR_PCT)}% coverage for diagnostic arithmetic; "
               "NEC 220.87 annual demand requires a full year", f"{_days(span_wall)}, {cov_pct:.1f}% covered",
               f"{_days(span_wall)}, short of the {annual_days}-day anniversary" if short_days else "a full year")
    elif longest >= DAYS_30 * 1440.0 - tol:
        way = "30 day"
        r.step("The 30 day way", f"the longest stretch with no hole, {fmt(DAYS_30)} days or more and short of a year. "
               f"Holes of {fmt(BRIDGE_MIN)} minutes or less that together are under {fmt(BRIDGE_PCT)} percent of the "
               "stretch are bridged", f"{wall[sa]:%Y-%m-%d %H:%M} to {wall[sb]:%Y-%m-%d %H:%M}"
               + (f", {best[2]} hole(s) bridged, {_dur(best[3])}" if best[2] else ""), _days(longest))
    else:
        way = "preview"
        r.step("Not enough recording", f"short of a year, and no stretch of {fmt(DAYS_30)} days with no hole",
               f"longest stretch {_dur(longest)}", "a preview")

    # ---- 15 minute demand
    coarse = interval > _slack(WINDOW) + EPS
    if interval <= WINDOW + EPS:
        wins = _windows(s2, e2, v2, [tuple(b) for b in blocks], WINDOW)
        r.step(f"Rolling {fmt(WINDOW)} minute demand", "each reading is the average over its own interval; each window "
               f"is the time-weighted average over {fmt(WINDOW)} minutes, tried starting and ending on every reading "
               "boundary. No window crosses a hole, and a short run between two holes is a window of the time it has",
               f"{len(K)} readings in {len(blocks)} run(s)", f"{len(wins)} windows")
    else:
        wins = [(e2[c], v2[c], c, s2[c]) for c in range(len(K))]
        r.step(f"Readings coarser than {fmt(WINDOW)} minutes", "each reading stands as one demand; the highest reading "
               "is the peak", f"every {fmt(interval, 2)} min", f"{len(K)} readings")
    peak_i = max(range(len(wins)), key=lambda i: wins[i][1])
    pe, peak_raw, pj, ps = wins[peak_i]
    at = wall_at(pe)
    zone = _zone(parsed[K[pj]])
    when = f"at {at:%Y-%m-%d %H:%M} ({zone})"
    r.step(f"Highest {fmt(WINDOW)} minute demand" if not coarse else f"Highest reading, every {fmt(interval, 2)} min",
           "largest window" if not coarse else "largest reading", when, f"{fmt(peak_raw, 2)} {_SHOW[units]}")
    days = {}
    for e, v, _, _ in wins:
        dd = wall_at(e).date()
        if dd not in days or v > days[dd]:
            days[dd] = v
    others = [(f"{dd:%Y-%m-%d}", v) for dd, v in sorted(days.items(), key=lambda kv: (-kv[1], kv[0]))
              if dd != at.date()][:2]

    # A service off for a season: a calendar month whose every reading is at zero or under, which the bills refuse.
    month_hi = {}
    for j in range(n):
        mk = (wall[j].year, wall[j].month)
        month_hi[mk] = max(month_hi.get(mk, -1e18), raw[j])
    season_off = any(v <= 0 for v in month_hi.values())
    # Would its twelve bills run? Months at zero as one run (wrapping the year end), with enough live months.
    mlist = [month_hi[k] for k in sorted(month_hi)]
    mz = [i for i, v in enumerate(mlist) if v <= 0]
    season_bills = (len(mlist) >= MONTHS and len(mz) >= SEASON_ZERO and len(mlist) - len(mz) >= SEASON_LIVE
                    and sum(1 for i in range(len(mlist)) if mlist[i] <= 0 and mlist[(i + 1) % len(mlist)] > 0) == 1)

    # ---- holes that could hide the peak, in the busy hours found above
    busy_holes = 0.0
    per_date = {}
    for a, b in holes:
        t, tb = wall_at(a), wall_at(b)
        while t < tb:
            nxt = min(t.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1), tb)
            if t.hour in busy:
                m = (nxt - t).total_seconds() / 60.0
                busy_holes += m
                per_date[t.date()] = per_date.get(t.date(), 0.0) + m
            t = nxt
    # A date with half or more of its busy hours not covered, whether missing or at zero that is not routine, is a
    # doubt whatever the days beside it read. The half-dark dates are found above; these are the dates missing.
    dark_dates = {dd for dd, _ in dark}
    lost_days = [dd for dd in sorted(per_date)
                 if per_date[dd] + dict(dark).get(dd, 0.0) >= LOST_DAY_PCT / 100.0 * len(busy) * 60.0 - 1e-6
                 and dd not in dark_dates]
    lost_day = lost_days[0] if lost_days else None
    day_count = span_wall / 1440.0
    if way == "year":
        busy_holes += short_days * len(busy) * 60.0
        day_count = max(day_count, annual_days)
    else:
        short_days = 0.0
    busy_time = day_count * len(busy) * 60.0
    busy_pct = busy_holes / busy_time * 100.0 if busy_time > 0 else 0.0
    r.step("Busy hours", f"the clock hours that hold the top {fmt(BUSY_TOP)} percent of the windows that carry load, "
           "found from the readings as they came, zero windows left out. Holes in them "
           + ("(and the days short of a full year) " if way == "year" else "") + "against the busy-hour time",
           ", ".join(f"{h:02d}:00" for h in busy) + (f"; {fmt(short_days, 1)} days short of {annual_days}"
                                                      if short_days else ""),
           f"{edge_pct(busy_pct, (BUSY_PCT,), 2)}% of the busy-hour time in holes")
    near = [w for w in wins if w[1] >= (1.0 - BESIDE_PCT / 100.0) * peak_raw - 1e-12]
    h_ends = [b for _, b in holes]
    h_starts = [a for a, _ in holes]
    beside = None
    for e, v, _, s in sorted(near, key=lambda w: -w[1]):
        k = bisect.bisect_right(h_ends, s + EPS) - 1
        if k >= 0 and s - h_ends[k] <= interval + EPS:
            beside = (holes[k], v)
            break
        k = bisect.bisect_left(h_starts, e - EPS)
        if k < len(holes) and h_starts[k] - e <= interval + EPS:
            beside = (holes[k], v)
            break

    # ---- frozen stretches, and the same week twice
    frozen = [(starts[a], ends[b], raw[a], wall[a], wall[b]) for a, b in _frozen_runs(raw, starts, ends,
                                                                                       FROZEN_H * 60.0)]
    per_day = int(round(1440.0 / interval))
    by_date = {}
    for j in range(n):
        by_date.setdefault(wall[j].date(), []).append(raw[j])
    full = sorted(dd for dd, v in by_date.items() if len(v) == per_day)
    seen, same_week = {}, None
    for i in range(len(full) - 6):
        run = full[i:i + 7]
        if (run[-1] - run[0]).days != 6:
            continue
        vals7 = [x for dd in run for x in by_date[dd]]
        if max(vals7) == min(vals7):
            continue
        key = tuple(hash(tuple(by_date[dd])) for dd in run)
        if key in seen and (run[0] - seen[key]).days >= 7:
            same_week = (seen[key], run[0])
            break
        seen.setdefault(key, run[0])

    def window_at(t):
        """The window that holds time t, real minutes: the earliest-ending one that starts at or before it."""
        es = [w[0] for w in wins]
        k = bisect.bisect_left(es, t - EPS)
        while k < len(wins) and wins[k][3] > t + EPS:
            k += 1
            if k < len(wins) and wins[k][0] - t > WINDOW + interval:
                return None
        return wins[k] if k < len(wins) else None

    return {"units": units, "series": [w[1] for w in wins], "xs": [w[0] for w in wins], "peak_raw": peak_raw,
            "peak_i": peak_i, "when": when, "others": others, "way": way, "coarse": coarse, "interval": interval,
            "span_wall": span_wall, "covered": covered, "cov_pct": cov_pct, "longest": longest, "bad": bad,
            "unplaced": unplaced,
            "holes": [(wall_at(a), wall_at(b), b - a) for a, b in holes], "hole_mins": list(holes), "busy": busy,
            "busy_pct": busy_pct,
            "short_days": short_days, "lost_day": lost_day, "zero_holes": len(zero),
            "dark": [(dd, m >= len(busy) * 60.0 - 1e-6) for dd, m in dark], "lost_days": lost_days, "stray": stray,
            "long_zero": sum(1 for z in zero if z[2] == 3), "season_off": season_off, "season_bills": season_bills,
            "beside": beside and (wall_at(beside[0][0]), wall_at(beside[0][1]), beside[1]),
            "frozen": frozen, "same_week": same_week, "t0": wall[0], "monthly": False, "dayfirst": bool(df_note),
            "aware": all(aware), "real0": real[0], "wall": wall, "ends": ends, "lo": lo_all, "hi": hi_all,
            "window_at": window_at, "wall_at": wall_at, "zone": zone}


def _monthly(r: Result, d, units: str, onsite: bool) -> dict:
    vals = d.get("monthly_demands")
    if not isinstance(vals, (list, tuple)):
        raise ValueError("monthly_demands has to be a list of numbers, one per month, like [280, 275, 290]. Ask for them "
                         "that way.")
    if units in ("kwh", "kvah"):
        raise ValueError(f"monthly_demands are the highest demand in each month, in kW, kVA, or amps. The "
                         f"{_SHOW[units]} on a bill is the energy for the month and says nothing about the peak. Ask "
                         "for the highest demand off each bill.")
    if not _given(d, "demand_interval_minutes"):
        raise ValueError("Missing input: demand_interval_minutes. Ask for the demand interval printed on the bill: 15, "
                         "30, or 60 minutes. Do not guess.")
    iv = _num(d, "demand_interval_minutes", 1, 60, "The demand interval on a bill is 15, 30, or 60 minutes.")
    if iv not in (15.0, 30.0, 60.0):
        raise ValueError(f"Input 'demand_interval_minutes' is {fmt(iv)}. A bill gives demand over 15, 30, or 60 "
                         "minutes. Read it off the bill and ask.")
    if not vals:
        raise ValueError("monthly_demands is empty. Ask for the highest demand off each of the last 12 or more bills.")
    out = []
    for i, v in enumerate(vals):
        x = _number(v, f"Month {i + 1} of monthly_demands")
        if x is None:
            raise ValueError(f"Month {i + 1} of monthly_demands is blank or not a number ({v!r}). Ask for that month's "
                             "highest demand off the bill.")
        if x < 0:
            raise ValueError(f"Month {i + 1} of monthly_demands is {fmt(x, 2)}, below zero. A billing demand is not "
                             "below zero. Ask for the highest demand at any hour off that bill.")
        out.append(x)
    n = len(out)
    # A season off: months at zero that sit together as one run (it may wrap from the last month to the first), two or
    # more of them, with at least 6 live months. The study runs on the live months. Anything else at zero is refused.
    zeros = [i for i in range(n) if out[i] <= 0]
    off = []
    if zeros and n > MONTHS:
        raise ValueError(f"monthly_demands has {n} months with a month at zero in them. A season off is read on one "
                         f"year of bills. Give the latest {MONTHS} months.")
    if zeros:
        breaks = sum(1 for i in range(n) if out[i] <= 0 and out[(i + 1) % n] > 0)
        live = n - len(zeros)
        if len(zeros) >= SEASON_ZERO and live >= SEASON_LIVE and breaks == 1:
            off = zeros
        elif live < SEASON_LIVE:
            raise ValueError(f"monthly_demands has {live} live month(s) and the rest at zero. That is too little to "
                             "call a year by the bills. Record 30 days while it runs, or give the utility's interval "
                             "data for the season.")
        else:
            i = zeros[0]
            raise ValueError(f"Month {i + 1} of monthly_demands is 0. A month at zero is refused: a live service "
                             f"always has a demand. A season off is taken when {SEASON_ZERO} or more months at zero "
                             f"sit together as one run and {SEASON_LIVE} or more months are live; this is not that. Ask for the "
                             "highest demand at any hour off that bill.")
    way = "monthly" if n >= MONTHS else "preview"
    r.step("Meter data", "the utility's billing demand, the highest at any hour each month", f"{n} months, on "
           f"{article(fmt(iv))} minute demand interval", f"{n} months, {_SHOW[units]}")
    r.step("By the monthly bills" if way == "monthly" else "Not enough recording",
           f"{MONTHS} months or more of billing demand is a year by the bills; under {MONTHS} is a preview",
           f"{n} months", "the monthly bills" if way == "monthly" else "a preview")
    if off:
        r.use_table("load_study_bills_season")
        r.step("A season off", f"months at zero sitting together as one run, with {SEASON_LIVE} or more live months: the "
               "service is off for a season, and the study runs on the live months",
               "months " + ", ".join(str(i + 1) for i in off) + " at zero", f"{n - len(off)} live months")
    peak_i = max(range(n), key=lambda i: out[i])
    when = f"in month {peak_i + 1} of {n}"
    r.step("Highest monthly demand", "largest month", when, f"{fmt(out[peak_i], 2)} {_SHOW[units]}")
    ranked = sorted((i for i in range(n) if out[i] > 0), key=lambda i: (-out[i], i))
    others = [(f"month {i + 1}", out[i]) for i in ranked if i != peak_i][:2]
    return {"units": units, "series": out, "xs": list(range(n)), "peak_raw": out[peak_i], "peak_i": peak_i,
            "when": when, "others": others, "way": way, "coarse": iv > WINDOW, "interval": iv, "bad": 0, "holes": [],
            "busy": [], "busy_pct": 0.0, "short_days": 0.0, "beside": None, "lost_day": None, "zero_holes": 0,
            "dark": [], "lost_days": [], "long_zero": 0, "season_off": False,
            "frozen": [], "same_week": None,
            "t0": None, "monthly": True, "months": n, "window_at": None, "zone": ""}


# ---------------------------------------------------------------- the calculator
_COVER_WORDS = {"total": "total", "one phase": "one", "1 phase": "one", "one leg": "one"}


@register("load-study", "From real meter data: the highest 15 minute demand x 1.25 plus the new load, against the "
          "rating of the service or the ampacity of the feeder.", EXAMPLE, TALK, contract=True)
def load_study(inputs: dict, *, meter_csv: MeterCsvCapture | None = None) -> Result:
    _refuse_keys(inputs)
    local_codes.uses(services=True, circuit="power")
    source = _source(inputs)
    units = _units_of(need(inputs, "units", str))
    given_units = units

    # ---- the data, exactly one way
    ways = [k for k in ("readings", "csv_path", "monthly_demands") if _given(inputs, k)]
    if not ways:
        raise ValueError("Missing input: readings with timestamps, csv_path with column and time_column, or "
                         "monthly_demands with demand_interval_minutes. Ask for the meter data. Do not guess.")
    if len(ways) > 1:
        raise ValueError(f"The meter data came {len(ways)} ways ({', '.join(ways)}). Give one way only: readings with "
                         "timestamps, a CSV file, or monthly_demands. Ask which one is the data for this study.")
    way_in = ways[0]
    if meter_csv is not None and meter_csv.expected_digest is not None and way_in != "csv_path":
        raise ValueError("The saved CSV fingerprint requires the original csv_path from input.json.")
    belongs = {"readings": ("readings", "timestamps"), "csv_path": ("csv_path", "column", "time_column", "date_column"),
               "monthly_demands": ("monthly_demands", "demand_interval_minutes")}[way_in]
    for k in ("timestamps", "column", "time_column", "date_column", "demand_interval_minutes"):
        if k not in belongs and _given(inputs, k):
            owner = {"timestamps": "readings", "demand_interval_minutes": "monthly_demands"}.get(k, "csv_path")
            raise ValueError(f"{k} goes with {owner}, not with {way_in}. Leave {k} off.")
    onsite = _yes_no(inputs, "onsite_generation_or_peak_shaving", "Ask whether solar, a generator in parallel, or a "
                     "battery ran while the data was recorded.")
    if not _given(inputs, "service_or_feeder"):
        raise ValueError("Missing input: service_or_feeder. Ask whether the data is from a service or a feeder. For a "
                         "feeder the conductors' ampacity is the limit, so ask for that too. Do not guess.")
    sf = _words(inputs.get("service_or_feeder"))
    sf = "service" if sf in ("service", "the service", "main", "service entrance") else (
        "feeder" if sf in ("feeder", "a feeder", "the feeder") else None)
    if sf is None:
        raise ValueError(f"Input 'service_or_feeder' should be 'service' or 'feeder', got "
                         f"{inputs.get('service_or_feeder')!r}. Ask which one the data is from.")
    r = Result("load-study", "Load study from meter data", inputs, {})
    about_new_steps = []    # the steps that carry the new load; a calculator building on this one leaves them out

    def new_step(*args):
        r.step(*args)
        about_new_steps.append(r.steps[-1])

    r.use_table("load_study_rule")
    if way_in == "monthly_demands":
        if source != "utility":
            raise ValueError("Bills are utility data. Give data_source 'utility' with monthly_demands.")
        d = _monthly(r, inputs, units, onsite)
    else:
        if way_in == "readings":
            vals = inputs.get("readings")
            if not isinstance(vals, (list, tuple)):
                raise ValueError("The readings came as one piece of text. Readings have to be a list of numbers, one per "
                                 "reading, like [212.5, 220.1]. Ask for them that way, or for the CSV file.")
            if not _given(inputs, "timestamps"):
                raise ValueError(f"Readings came with no timestamps. {NO_TIMES}")
            ts = inputs.get("timestamps")
            if not isinstance(ts, (list, tuple)):
                raise ValueError("The times came as one piece of text. Times have to be a list, one per reading, like "
                                 "[\"2026-07-14 15:00\", \"2026-07-14 15:15\"].")
            if len(ts) != len(vals):
                count = (f"{len(vals)} reading{'' if len(vals) == 1 else 's'} and "
                         f"{len(ts)} time{'' if len(ts) == 1 else 's'}")
                raise ValueError(f"There {'is' if len(vals) == 1 else 'are'} {count}. They have to be two lists the "
                                 "same length, one time per reading. Ask for them again.")
            rows = list(zip(vals, ts))
            where = f"{len(rows)} reading{'' if len(rows) == 1 else 's'} given with their times"
        else:
            col_in = need(inputs, "column", str)
            if not _given(inputs, "time_column"):
                raise ValueError(f"Missing input: time_column. {NO_TIMES}")
            tcol = str(inputs.get("time_column"))
            dcol = str(inputs.get("date_column")) if _given(inputs, "date_column") else None
            rows, col, (ucol, fu), above = _read_csv(inputs.get("csv_path"), col_in, tcol, dcol, meter_csv)
            _guard_column(col, units)
            for u in fu:
                if _words(u) in _REACTIVE or _words(u).replace(" ", "") in _REACTIVE:
                    raise ValueError(f"The file's own '{ucol}' column says {u}. {_REACTIVE_WORDS} Ask for the kW, kVA, "
                                     "kWh, or amp data instead.")
                if (_UNITS.get(_words(u)) or _UNITS.get(_words(u).replace(" ", ""))) != units:
                    raise ValueError(f"The file's own '{ucol}' column says {u}, but units says {_SHOW[units]}. Ask "
                                     "which is right. The file's own units column is usually the truth.")
            where = (f"{len(rows)} rows in {Path(str(inputs.get('csv_path'))).name}, column '{col}', times from "
                     + (f"'{dcol}' and '{tcol}' joined" if dcol else f"'{tcol}'")
                     + (f"; {above} line(s) above the header passed over" if above else ""))
        d = _interval(r, rows, units, onsite, where)
    units = d["units"]
    power = units in ("kw", "kva")
    r.step("Whose meter", "as you said", "", "the utility's revenue meter" if source == "utility" else "a recorder")

    # ---- the system and the limit
    if not _given(inputs, "phase"):
        raise ValueError("Missing input: phase. Ask whether the system is single-phase or three-phase. Do not guess.")
    phase = phase_of(inputs.get("phase"), "phase")
    try:
        volts = need(inputs, "volts", float, minimum=100, maximum=600)
    except ValueError as exc:
        raise ValueError(f"{exc} The system voltage is line to line, 100 to 600 volts. If the user said 4800, they probably "
                         "means 480.")
    if phase == 3:
        line_to_line(volts, phase, "volts")
    multi = phase == 3 or volts > 150
    rating = _num(inputs, "rating_amps", 15, 6000, "The rating of the service, or of the feeder's breaker, is in amps, "
                  "15 to 6,000. A kA figure is the interrupting rating, not this one.")
    r.step("Rating", f"the {'service rating' if sf == 'service' else 'feeder breaker'}, as you gave it, read back", "",
           f"{fmt(rating)} A")
    if sf == "feeder" and not _given(inputs, "conductor_ampacity_amps"):
        raise ValueError("Missing input: conductor_ampacity_amps. This is a feeder, and a feeder's limit is its "
                         "conductors: the code names the conductor's ampacity. Ask for the ampacity of the feeder's "
                         "conductors in amps. Do not guess.")
    cond = None
    if _given(inputs, "conductor_ampacity_amps"):
        cond = _num(inputs, "conductor_ampacity_amps", 15, 10000, "Conductor ampacity is in amps, 15 to 10,000, all "
                    "parallel sets together.")
    if cond is not None and cond < rating:
        limit, governs = cond, "conductor ampacity"
    else:
        limit, governs = rating, ("service rating" if sf == "service" else "feeder breaker rating")
    r.step("The limit", "the rating, or the conductor ampacity when it is lower",
           f"lower of {fmt(rating)} and {fmt(cond)}" if cond is not None else f"{fmt(rating)}, no conductor ampacity "
           "given", f"{fmt(limit)} A, the {governs}")
    if d["way"] == "30 day" and onsite:
        raise ValueError("The 30 day way with on-site generation or peak shaving is refused: the code does not allow "
                         "the 30 day way there (believed 220.87, 2020 and later; whether 2017 says it too is not "
                         "checked, and this pack refuses it on every edition). A year of the utility's interval data is the way through: give it with "
                         "data_source 'utility' and onsite_generation_kw.")

    # ---- power factor: a kW reading's is decided with the amps below, once the clamps are read
    if units != "kw" and _given(inputs, "power_factor"):
        r.step("Power factor", f"given, but it is only for kW readings. These are {_SHOW[given_units]}, so it is not "
               "used", f"{inputs.get('power_factor')}", "not used")

    # ---- what the readings cover
    cover = "total"
    if _given(inputs, "readings_cover"):
        word = _words(inputs.get("readings_cover"))
        if word in ("three phase", "3 phase", "three phases", "all three phases", "3ph", "3 ph"):
            raise ValueError(f"Input 'readings_cover' is {inputs.get('readings_cover')!r}. Three phase names the "
                             "service, not what was read. Give 'total' if the recorder read the whole service, or "
                             "'one phase' if it read one phase only.")
        cover = _COVER_WORDS.get(word)
        if cover is None:
            raise ValueError(f"Input 'readings_cover' is {inputs.get('readings_cover')!r}. It takes 'total' or 'one "
                             "phase' only. Ask whether the recorder read the whole service or one phase.")
    if not multi:
        one_leg = False
        if _given(inputs, "readings_cover"):
            r.step("What the readings cover", "a two-wire service of 150 V or less has one current", "",
                   "one current")
    elif source == "utility":
        if _given(inputs, "readings_cover") and cover != "total":
            raise ValueError("Utility data is the total of the service. Leave readings_cover off, or give 'total'.")
        one_leg = False
        if _given(inputs, "readings_cover"):
            r.step("What the readings cover", "utility data is the total", "", "total")
    elif power:
        if not _given(inputs, "readings_cover"):
            raise ValueError(f"Missing input: readings_cover. Ask whether the recorder's {_SHOW[given_units]} readings "
                             "are the whole service ('total') or one phase only ('one phase'). One phase taken as the "
                             "total comes out a third of the real current on three-phase. Do not guess.")
        one_leg = cover == "one"
    else:
        if _given(inputs, "readings_cover") and cover != "one":
            raise ValueError("A recorder's amp readings are one leg. Leave readings_cover off; give phase_amps, "
                             "clamp_time, and metered_phase so the clamps say which leg it was.")
        one_leg = True

    # ---- the clamps
    clamps, ct_m, metered = None, None, None
    if _given(inputs, "phase_amps"):
        pa = inputs.get("phase_amps")
        want = 3 if phase == 3 else (2 if multi else 1)
        if not isinstance(pa, (list, tuple)) or len(pa) != want:
            raise ValueError(f"phase_amps has to be {want} clamp reading(s) in amps, one per "
                             f"{'phase' if phase == 3 else 'leg'}, all read together. Ask for each one.")
        clamps = []
        for i, v in enumerate(pa):
            x = _number(v, f"Clamp reading {i + 1} of phase_amps")
            if x is None or x < 0 or x > 10000:
                raise ValueError(f"Clamp reading {i + 1} of phase_amps is {v!r}. Each one is amps on one phase, zero "
                                 "to 10,000. Read them back and ask.")
            clamps.append(x)
        if max(clamps) <= 0:
            raise ValueError("Every clamp reading in phase_amps is zero. Clamps read with nothing running say nothing "
                             "about the peak. Read them at a busy hour and ask.")
        if d["monthly"]:
            if _given(inputs, "clamp_time"):
                raise ValueError("clamp_time goes with timed readings. Bills have no times. Leave it off.")
        else:
            if not _given(inputs, "clamp_time"):
                raise ValueError("Missing input: clamp_time. Ask for the date and time the clamps were read, like "
                                 "2026-07-16 15:00. The recording at that time is checked against them. Do not guess.")
            ct = _parse_one(inputs.get("clamp_time"), d["dayfirst"])
            if ct is None:
                raise ValueError(f"Input 'clamp_time' is {inputs.get('clamp_time')!r}. Ask for it like 2026-07-16 15:00.")
            if (ct.tzinfo is not None) != d["aware"]:
                raise ValueError("clamp_time has to be written the way the readings' times are: with a zone if they "
                                 "have one, without if they do not.")
            if d["aware"]:
                ct_m = (_naive(ct) - d["real0"]).total_seconds() / 60.0
            else:
                wl = d["wall"]
                k = max(0, min(bisect.bisect_right(wl, ct) - 1, len(wl) - 1))
                ct_m = d["ends"][k] + (ct - wl[k]).total_seconds() / 60.0
            if ct_m < d["lo"] - EPS or ct_m > d["hi"] + EPS:
                raise ValueError(f"clamp_time {inputs.get('clamp_time')!r} is outside the recording, which runs from "
                                 f"{d['wall_at'](d['lo']):%Y-%m-%d %H:%M} to {d['wall_at'](d['hi']):%Y-%m-%d %H:%M}. "
                                 "The clamps have to be read while it records. Ask for the time again.")
        if one_leg:
            if not _given(inputs, "metered_phase"):
                raise ValueError(f"Missing input: metered_phase. Ask which of the {want} clamp readings is the leg the "
                                 "recorder sat on: 1, 2, or 3 in the order the user read them. Do not guess.")
            metered = need(inputs, "metered_phase", int, minimum=1, maximum=want)
        elif _given(inputs, "metered_phase"):
            raise ValueError("metered_phase is for readings in amps or one phase of kW or kVA. These readings are the "
                             "total. Leave it off.")
    else:
        for k in ("clamp_time", "metered_phase"):
            if _given(inputs, k):
                raise ValueError(f"{k} goes with phase_amps. Give the clamp readings too, or leave {k} off.")
    clamp_ref = None
    if clamps:
        clamp_ref = clamps[metered - 1] if one_leg else sum(clamps) / len(clamps)
        if clamp_ref <= 0:
            raise ValueError(f"The clamp on the metered leg, leg {metered}, reads zero. The recording is that leg, so "
                             "a zero there checks nothing. Read the clamps at a busy hour and ask.")

    # ---- the peak in amps, the way the readings are
    kk = SQRT3 if phase == 3 else 1.0
    if power and one_leg:
        if phase == 3 and 220 <= volts <= 250:
            vln, how = 120.0, "at 220 to 250 V three-phase, 120 V"
        elif phase == 3:
            vln, how = volts / SQRT3, "V / 1.732 on three-phase"
        else:
            vln, how = volts / 2.0, "V / 2 on single-phase"
        r.step("Line-to-neutral volts", "one phase of kW or kVA is worked at the line-to-neutral voltage: " + how,
               f"{fmt(volts)} V", f"{fmt(vln, 1)} V")
        div_unit = vln / 1000.0
        basis = "on the metered leg"
    elif power:
        div_unit = kk * volts / 1000.0
        basis = "on the average phase" if multi else "on the one current"
    else:
        div_unit = 1.0
        basis = "on the metered leg" if one_leg else ("on the average phase" if multi else "on the one current")

    # The power factor of kW readings. Not given: 0.80, with the table's heavy end worked beside it. Given over 0.95:
    # worked at 0.95, unless clamp readings agree with the recording at the power factor given.
    pf, pf_in, pf_capped, pf_implied = None, None, False, None
    if units == "kw":
        r.use_table("load_study_power_factor")
        if _given(inputs, "power_factor"):
            pf_in = _num(inputs, "power_factor", 0.5, 1.0, "Power factor is a decimal from 0.5 to 1, like 0.85. If the user "
                         "said 85, ask whether they meant 0.85.")
            pf = min(pf_in, PF_CAP)
            if pf_in > PF_CAP + 1e-12:
                val = None
                if clamps and d["monthly"]:
                    val = d["peak_raw"]
                elif clamps:
                    w0 = d["window_at"](ct_m)
                    val = w0[1] if w0 is not None else None
                ref = (clamps[metered - 1] if one_leg else sum(clamps) / len(clamps)) if clamps else None
                if val is not None and ref and abs(val / (div_unit * pf_in) - ref) / ref * 100.0 <= SCALE_PCT + 1e-9:
                    pf = pf_in
                    r.step("Power factor", f"over {PF_CAP:.2f}, and the clamps agree with the recording at the power "
                           f"factor given, within {fmt(SCALE_PCT)} percent, so it is used",
                           f"{fmt(val / (div_unit * pf_in), 1)} A at {pf_in:.2f} against {fmt(ref, 1)} A on the clamps",
                           f"{pf:.2f}")
                else:
                    pf_capped = True
                    r.step("Power factor", f"over {PF_CAP:.2f} is worked at {PF_CAP:.2f}, this pack's cap, unless "
                           "clamp readings agree with the recording at the power factor given. A higher power factor "
                           "means fewer amps", f"{pf_in:.2f} given", f"{pf:.2f}")
            else:
                r.step("Power factor", "as given", f"{pf_in:.2f} given", f"{pf:.2f}")
        else:
            # Clamps read with timed data, at a time the load was 60 percent of the peak or more, measured the amps:
            # the study is worked at the power factor they imply, capped at 1.0, for a utility's data and a recorder's.
            w0 = d["window_at"](ct_m) if clamps and not d["monthly"] else None
            ref0 = (clamps[metered - 1] if one_leg else sum(clamps) / len(clamps)) if clamps else None
            if (w0 is not None and ref0 and w0[1] > 0
                    and w0[1] >= CLAMP_USE / 100.0 * d["peak_raw"] - 1e-9):
                pf_implied = w0[1] / (ref0 * div_unit)
                pf = min(pf_implied, PF_LIGHT)
                r.step("Power factor", f"not given, so the one the clamps imply: recorded kW at the clamp time / the kVA "
                       f"the clamps carry, capped at {PF_LIGHT:.2f}. The clamps were read at {fmt(CLAMP_USE)} percent "
                       "of the peak or more, so they measured the amps",
                       f"{fmt(w0[1], 2)} / {fmt(ref0 * div_unit, 2)} = {pf_implied:.2f}", f"{pf:.2f}")
            else:
                pf = PF_DEFAULT
                r.step("Power factor", f"not given, so the study estimates at {PF_DEFAULT:.2f}. It compares "
                       f"{PF_HEAVY:.2f} and {PF_LIGHT:.2f}; a lower measured power factor implies more current.", "",
                       f"{pf:.2f}")
    div = div_unit * (pf or 1.0)

    def amps(v):
        return v / div

    # ---- what the meter did not see, and the coarse-data raise
    gen_kw = 0.0
    if _given(inputs, "onsite_generation_kw"):
        if not onsite:
            raise ValueError("onsite_generation_kw goes with onsite_generation_or_peak_shaving yes. Ask which is right.")
        gen_kw = _num(inputs, "onsite_generation_kw", 0, 10000, "The rating of the generation or battery is in kW, "
                      "over 0 and up to 10,000.", positive=True)
    if units == "kw":
        gen_raw = gen_kw
    elif units == "kva":
        gen_raw = gen_kw / PF_DEFAULT
    else:
        gen_raw = gen_kw * 1000.0 / (kk * volts * PF_DEFAULT)
    lnr = None
    if _given(inputs, "load_not_running_amps"):
        lnr = _num(inputs, "load_not_running_amps", 0, 6000, "Load not running is in amps, 0 to 6,000.")
    elif d["way"] == "30 day":
        raise ValueError("Missing input: load_not_running_amps. This is the 30 day way. Ask what load was not running "
                         "while it recorded, in amps: the larger of the heating or cooling load in the off season, "
                         "anything down for repair, any empty space. 0 says the building was in use with its larger "
                         "heating or cooling load running. Do not guess.")
    raise_pct = 0.0
    if d["coarse"]:
        raise_pct = RAISE_30 if d["interval"] <= _slack(30.0) + EPS else RAISE_60
    peak_raw = d["peak_raw"]
    rec_amps = amps(peak_raw)
    if rec_amps > UNIT_SLIP_X * rating:
        what = {"kw": "watts, not kW", "kva": "VA, not kVA"}.get(units, "something other than amps")
        raise ValueError(f"The peak works out to {fmt(rec_amps)} A, over {UNIT_SLIP_X} times the {fmt(rating)} A "
                         f"rating. The readings look like {what}. A building does not draw that through this "
                         f"{'feeder' if sf == 'feeder' else 'service'}. Read the units off the bill or the recorder and "
                         "run it again. Do not guess.")
    peak_up = peak_raw * (1.0 + raise_pct / 100.0) + gen_raw
    base = amps(peak_up)
    base0 = amps(peak_raw + gen_raw)
    sh = _SHOW[units]
    if raise_pct:
        r.step("Raised for coarse data", f"readings every {fmt(d['interval'], 2)} minutes sit under the 15 minute peak, "
               f"so the peak is raised {fmt(raise_pct)} percent, this pack's own figure set over the usual 3 to 10",
               f"{fmt(peak_raw, 2)} x {fmt(1 + raise_pct / 100.0, 2)}",
               f"{fmt(peak_raw * (1 + raise_pct / 100.0), 2)} {sh}")
    if gen_raw:
        r.step("On-site generation added back", "its rating in full" + ("" if units == "kw" else
               f", as {sh} at {PF_DEFAULT:.2f} power factor"), f"+ {fmt(gen_raw, 2)} {sh}", f"{fmt(peak_up, 2)} {sh}")
    if units == "kw":
        r.step(f"Peak {basis}", f"kW x 1000 / ({'line-to-neutral V' if one_leg else ('1.732 x V' if phase == 3 else 'V')}"
               " x power factor)", f"{fmt(peak_up, 2)} x 1000 / {fmt(div * 1000.0, 2)}", f"{_a(base)} A")
    elif units == "kva":
        r.step(f"Peak {basis}", f"kVA x 1000 / {'line-to-neutral V' if one_leg else ('(1.732 x V)' if phase == 3 else 'V')}",
               f"{fmt(peak_up, 2)} x 1000 / {fmt(div * 1000.0, 2)}", f"{_a(base)} A")
    elif gen_raw or raise_pct:
        r.step(f"Peak {basis}", "as recorded, raised and with the generation in amps", "", f"{_a(base)} A")

    # ---- the right size
    r.use_table("load_study_scale_check")
    scale = {"state": "utility"} if source == "utility" else {"state": "none"}
    rec_at = None
    agree = False
    pf_free = units == "kw" and not _given(inputs, "power_factor")
    if clamps and not d["monthly"]:
        w = d["window_at"](ct_m)
        if w is not None:
            rec_at = amps(w[1])
            off = abs(rec_at - clamp_ref) / clamp_ref * 100.0
            high = rec_at > clamp_ref
            against = f"{'average of the clamps' if not one_leg else 'metered leg clamp'}"
            ipf = kva = None
            if pf_free and pf_implied is not None:
                # Worked at the power factor the clamps imply, so the recording at the clamp time is the clamps'
                # amps. A low power factor and a recorder that reads low look the same to a clamp; either way the
                # amps are the clamps'. Over 1.05 the recorder reads more power than the clamps can carry.
                kva = clamp_ref * div_unit
                ipf = pf_implied
                ok = ipf <= PF_IMPLIED_MAX + 1e-9
                r.step("The recording at the clamp time", f"the window that holds {inputs.get('clamp_time')}, in amps "
                       f"{basis} at the power factor the clamps imply, against the {against}. Over "
                       f"{PF_IMPLIED_MAX:.2f} the scale is off", f"{_a(rec_at)} A against {_a(clamp_ref)} A, "
                       f"implied {ipf:.2f}", ("at or under" if ok else "over") + f" {PF_IMPLIED_MAX:.2f}")
            elif pf_free:
                # With the 0.80 estimate, check low recorder readings against the 15 percent allowance.
                # Check high recorder readings against the power factor implied by the clamps.
                kva = clamp_ref * div / pf
                ipf = w[1] / kva
                low = rec_at < clamp_ref * (1.0 - SCALE_PCT / 100.0) - 1e-9
                ok = not low and ipf <= PF_IMPLIED_MAX + 1e-9
                r.step("The recording at the clamp time", f"the window that holds {inputs.get('clamp_time')}, in amps "
                       f"{basis} at {PF_DEFAULT:.2f}, against the {against}. With kW and no power factor given, the "
                       f"bottom is checked at {fmt(SCALE_PCT)} percent and the top by the power factor the clamps imply",
                       f"{_a(rec_at)} A against {_a(clamp_ref)} A, "
                       + (f"{edge_pct(off, (SCALE_PCT,), 1)}% under" if not high else f"{edge_pct(off, (SCALE_PCT,), 1)}% over"),
                       ("not more" if not low else "more") + f" than {fmt(SCALE_PCT)} percent under")
                r.step("Power factor the clamps imply", f"recorded kW / the kVA the clamps carry. At or under "
                       f"{PF_IMPLIED_MAX:.2f} the scale is checked. "
                       + (f"The study is worked at {PF_DEFAULT:.2f}, which gives more amps than the clamps"
                          if ipf >= PF_DEFAULT - 1e-9 else
                          f"Under {PF_DEFAULT:.2f}, so the recording reads under the clamps, within the "
                          f"{fmt(SCALE_PCT)} percent"), f"{fmt(w[1], 2)} / {fmt(kva, 2)}",
                       f"{edge_pct(ipf, (PF_IMPLIED_MAX,), 2)}, " + ("at or under" if ipf <= PF_IMPLIED_MAX + 1e-9 else "over")
                       + f" {PF_IMPLIED_MAX:.2f}")
            else:
                ok = off <= SCALE_PCT + 1e-9
                r.step("The recording at the clamp time", f"the window that holds {inputs.get('clamp_time')}, in amps "
                       f"{basis}, against the {against}", f"{_a(rec_at)} A against {_a(clamp_ref)} A, off by {edge_pct(off, (SCALE_PCT,), 1)}%",
                       ("within" if ok else "over") + f" {fmt(SCALE_PCT)} percent")
            agree = ok
            scale = {"state": "ok" if ok else "off", "rec": rec_at, "clamp": clamp_ref, "off": off, "high": high,
                     "ipf": ipf, "kw": w[1], "kva": kva}
        else:
            scale = {"state": "hole"}
    elif clamps and clamp_ref > amps(peak_raw * (1.0 + raise_pct / 100.0)) + 1e-9:
        # Bills carry no times, so clamps cannot be matched to one. They still cannot read over the year's own peak
        # by much: the bills or the clamps are off, or the load is new since the bills.
        rec_at = amps(peak_raw * (1.0 + raise_pct / 100.0))
        off = (clamp_ref - rec_at) / rec_at * 100.0
        r.step("Clamps against the bills", "the average of the clamps against the highest month's demand in amps. "
               f"Over {fmt(SCALE_PCT)} percent more is a doubt; under that, the total is worked again at the clamps",
               f"{_a(clamp_ref)} A against {_a(rec_at)} A", f"{edge_pct(off, (SCALE_PCT,), 1)}% more")
        scale = {"state": "over" if off > SCALE_PCT + 1e-9 else "utility", "rec": rec_at, "clamp": clamp_ref,
                 "off": off, "high": False, "ipf": None}

    # ---- the highest phase
    r.use_table("load_study_phase_allowance")
    allow_pct, measured = 0.0, False
    strong = bool(clamps) and multi and (sum(clamps) / len(clamps)) >= CLAMP_USE / 100.0 * rec_amps - 1e-9
    usable = strong and (d["monthly"] or agree)
    if multi:
        if clamps and not strong:
            r.step("Clamps too light to set the allowance", f"their average, {_a(sum(clamps) / len(clamps))} A, is under "
                   f"{fmt(CLAMP_USE)} percent of the recorded peak, {_a(rec_amps)} A. Clamps at light load say little "
                   "about the peak, so they check the scale only", "", "not used for the allowance")
        if usable:
            measured = True
            if one_leg:
                allow_pct = (max(clamps) / clamps[metered - 1] - 1.0) * 100.0
                r.step("Phase allowance, measured", "the highest clamp over the metered leg's clamp, less 1",
                       f"{fmt(max(clamps), 1)} / {fmt(clamps[metered - 1], 1)} - 1", f"{fmt(allow_pct, 2)}%")
            else:
                avg = sum(clamps) / len(clamps)
                allow_pct = (max(clamps) / avg - 1.0) * 100.0
                r.step("Phase allowance, measured", "the highest clamp over the average of the clamps, less 1",
                       f"{fmt(max(clamps), 1)} / {fmt(avg, 2)} - 1", f"{fmt(allow_pct, 2)}%")
        else:
            high = (phase == 1) or (phase == 3 and 220 <= volts <= 250)
            mid = phase == 3 and 200 <= volts < 220
            allow_pct = ALLOW_HIGH if high else (ALLOW_208 if mid else ALLOW)
            r.step("Phase allowance, not measured", f"no usable clamps, so {fmt(allow_pct)} percent, this pack's own "
                   "figure" + (": a 120/240 service or 220 to 250 V three-phase, where the 120 V load piles onto one "
                               "or two legs" if high else (": 208Y/120, where receptacle and lighting load runs out "
                               "of balance" if mid else "")), "", f"{fmt(allow_pct)}%")
    highest = base * (1.0 + allow_pct / 100.0)
    r.step("Highest phase", f"peak {basis} x (1 + allowance / 100)", f"{_a(base)} x (1 + {fmt(allow_pct, 2)} / 100)",
           f"{_a(highest)} A")
    plus = highest + (lnr or 0.0)
    if lnr is not None:
        r.step("Load not running added", "the highest phase + load that was not running while it recorded",
               f"{_a(highest)} + {_a(lnr)}", f"{_a(plus)} A")
    elif d["way"] != "30 day":
        r.step("Load not running", "not given, so none added. On a year the recording caught every season", "", "0 A")

    # ---- the new load
    forms = [k for k in ("new_load_amps", "new_load_kva", "new_load_kw") if _given(inputs, k)]
    if not forms:
        raise ValueError("Missing input: new_load_amps, new_load_kva, or new_load_kw. Ask for the new load in one of "
                         "those. Do not guess.")
    if len(forms) > 1:
        raise ValueError(f"The new load came {len(forms)} ways ({', '.join(forms)}). Give it one way only: amps, kVA, "
                         "or kW.")
    aside = []
    nph = None
    if forms[0] == "new_load_amps":
        new_in = _num(inputs, "new_load_amps", 0, 6000, "The new load is in amps, over 0 and up to 6,000.",
                      positive=True)
        for k in ("new_load_power_factor", "new_load_phase", "new_load_volts"):
            if _given(inputs, k):
                aside.append(f"{k} {inputs.get(k)}")
        new_step("New load", "as given, the amps it adds to the highest phase", "", f"{_a(new_in)} A")
    else:
        if forms[0] == "new_load_kva":
            size = _num(inputs, "new_load_kva", 0, 5000, "The new load is in kVA, over 0 and up to 5,000.",
                        positive=True)
            npf = None
            if _given(inputs, "new_load_power_factor"):
                aside.append(f"new_load_power_factor {inputs.get('new_load_power_factor')}")
        else:
            size = _num(inputs, "new_load_kw", 0, 5000, "The new load is in kW, over 0 and up to 5,000.", positive=True)
            if not _given(inputs, "new_load_power_factor"):
                raise ValueError("Missing input: new_load_power_factor. Ask for the new load's own power factor as a "
                                 "decimal from 0.3 to 1, like 0.85, off its nameplate or the maker's sheet. The "
                                 "building's power factor is not the new load's. Do not guess.")
            npf = _num(inputs, "new_load_power_factor", 0.3, 1.0, "The new load's power factor is a decimal from 0.3 "
                       "to 1, like 0.85.")
        if _given(inputs, "new_load_phase"):
            nph = phase_of(inputs.get("new_load_phase"), "new_load_phase")
            if nph == 3 and phase == 1:
                raise ValueError("The new load is three-phase but the system is single-phase. A three-phase load on a "
                                 "single-phase system is refused. Ask which is right.")
        elif phase == 1:
            nph = 1
        else:
            raise ValueError("Missing input: new_load_phase. Ask whether the new load in kVA or kW is single-phase or "
                             "three-phase (1 or 3). A single-phase load puts all its amps on one phase. Do not guess.")
        word = "kVA" if npf is None else "kW"
        if nph == 1:
            if multi and not _given(inputs, "new_load_volts"):
                raise ValueError(f"Missing input: new_load_volts. Ask what voltage the single-phase load sits on, in "
                                 f"volts: line to line ({fmt(volts)} V) or line to neutral on this system. Do not "
                                 "guess.")
            nv = volts
            if _given(inputs, "new_load_volts"):
                nv = _num(inputs, "new_load_volts", 100, 600, "The new load's voltage is 100 to 600 volts.")
                if nv > volts + 1e-9:
                    raise ValueError(f"The new load sits on {fmt(nv)} V but the system is {fmt(volts)} V. A load "
                                     "cannot sit on more than the system voltage. Ask which is right.")
            new_in = size * 1000.0 / (nv * (npf or 1.0))
            new_step("New load in amps", f"single-phase at {fmt(nv)} V, all of it on the highest phase: {word} x 1000 / "
                   "(V" + (" x power factor)" if npf else ")"),
                   f"{fmt(size, 2)} x 1000 / ({fmt(nv)}" + (f" x {npf:.2f})" if npf else ")"), f"{_a(new_in)} A")
        else:
            if _given(inputs, "new_load_volts"):
                nv = _num(inputs, "new_load_volts", 100, 600, "The new load's voltage is 100 to 600 volts.")
                if abs(nv - volts) > 0.03 * volts:
                    raise ValueError(f"A three-phase load sits on the system voltage, {fmt(volts)} V, but "
                                     f"new_load_volts says {fmt(nv)} V. Ask which is right.")
                aside.append(f"new_load_volts {fmt(nv)}")
            new_in = size * 1000.0 / (SQRT3 * volts * (npf or 1.0))
            new_step("New load in amps", f"three-phase: {word} x 1000 / (1.732 x V" + (" x power factor)" if npf else ")"),
                   f"{fmt(size, 2)} x 1000 / (1.732 x {fmt(volts)}" + (f" x {npf:.2f})" if npf else ")"),
                   f"{_a(new_in)} A")
    if aside:
        new_step("Given but not needed", "read and set aside: not needed for a new load given this way",
               ", ".join(aside), "not used")
    continuous = _yes_no(inputs, "new_load_continuous",
                         "Ask whether the new load's maximum current is expected to continue for three hours or more.")
    r.use_table("load_study_continuous_new_load")
    cmult = CONT if continuous else 1.0
    new_a = new_in * cmult
    new_step("New load counted", (f"continuous, so x {fmt(CONT)}, this pack's reading of the feeder and service rules"
                                if continuous else "not continuous, so as it is"),
           f"{_a(new_in)} x {fmt(cmult)}", f"{_a(new_a)} A")

    # ---- the total
    existing = plus * MULT
    total = existing + new_a
    plus_t, = operands(lambda p: p * MULT, (plus,), _a(existing))
    r.step("Existing load", f"(highest phase + what the meter did not see) x {fmt(MULT)}", f"{plus_t} x {fmt(MULT)}",
           f"{_a(existing)} A")
    new_step("Total", "existing + new load as counted", f"{_a(existing)} + {_a(new_a)}", f"{_a(total)} A")
    pct_l = total / limit * 100.0
    new_step("Against the limit", "total / limit x 100", f"{_a(total)} / {fmt(limit)} x 100", f"{edge_pct(pct_l)}%")
    room = limit - existing
    unplaced_peak = ""
    if d.get("unplaced"):
        row, value = max(d["unplaced"], key=lambda item: item[1])
        # Energy needs the reading's actual duration. Never infer one from adjacent timed rows.
        if value > (0 if given_units in ("kwh", "kvah") else peak_raw):
            unplaced_peak = (f"reading {row} has {fmt(value, 3)} {_SHOW[given_units]} without a readable timestamp. "
                             "The total uses only timed readings. Get the corrected timestamp and rerun the study")
    withhold_room = bool(unplaced_peak or d["short_days"]) or scale["state"] in ("off", "hole", "over")
    fits = total <= limit + 1e-9

    def total_with(allow_x, raise_x, pf_x):
        """The total worked again with other figures for the phase allowance, the coarse-data raise, and the power
        factor of kW readings."""
        dv = div_unit * (pf_x or 1.0)
        b = (peak_raw * (1.0 + raise_x / 100.0) + gen_raw) / dv
        return (b * (1.0 + allow_x / 100.0) + (lnr or 0.0)) * MULT + new_a

    # The figures nobody measured, each with the light way out of "fits only one way" and its heavy end.
    pf_clamped = pf_free and pf_implied is not None
    loose = {}
    if multi and not measured:
        loose["allow"] = (0.0, ALLOW_HEAVY_1PH if phase == 1 else ALLOW_HEAVY_3PH)
    if raise_pct:
        loose["raise"] = (0.0, RAISE_30_HEAVY if raise_pct <= RAISE_30 + 1e-9 else RAISE_60_HEAVY)
    if pf_free and not pf_clamped:
        loose["pf"] = (PF_LIGHT, PF_HEAVY)
    if pf_capped:
        loose["cap"] = (pf_in, None)

    def figures(take):
        """allowance, raise, power factor with the figures in `take` moved: 'light' or 'heavy'."""
        a, rs, f = allow_pct, raise_pct, pf
        for k, how in take.items():
            light, heavy = loose[k]
            v = light if how == "light" else heavy
            if v is None:
                continue
            if k == "allow":
                a = v
            elif k == "raise":
                rs = v
            else:
                f = v
        return a, rs, f

    alts = []
    if "allow" in loose:
        t0 = total_with(*figures({"allow": "light"}))
        new_step("Total without the allowance nobody measured", f"(peak {basis} + not running) x {fmt(MULT)} + new load",
               f"({_a(base)} + {_a(lnr or 0.0)}) x {fmt(MULT)} + {_a(new_a)}", f"{_a(t0)} A")
        alts.append((("allow",), t0))
    if "raise" in loose:
        t1 = total_with(*figures({"raise": "light"}))
        new_step("Total without the raise for coarse data", "the same, on the peak as recorded", "", f"{_a(t1)} A")
        alts.append((("raise",), t1))
    if "cap" in loose:
        tc = total_with(*figures({"cap": "light"}))
        new_step("Total at the power factor given", f"the same, worked at {pf_in:.2f} as given, not the {PF_CAP:.2f} cap",
               "", f"{_a(tc)} A")
        alts.append((("cap",), tc))
    if "pf" in loose:
        tf = total_with(*figures({"pf": "light"}))
        new_step(f"Total at power factor {PF_LIGHT:.2f}", f"the same, kW worked at {PF_LIGHT:.2f}, the light end of a "
               "power factor nobody gave", "", f"{_a(tf)} A")
        alts.append((("pf",), tf))
    light_keys = [k for k in ("allow", "raise", "cap", "pf") if k in loose]
    for i in range(len(light_keys)):
        for j in range(i + 1, len(light_keys)):
            pair = (light_keys[i], light_keys[j])
            tp = total_with(*figures({k: "light" for k in pair}))
            if pair == ("allow", "raise"):
                t2 = tp
                new_step("Total without both", f"(peak {basis} as recorded + not running) x {fmt(MULT)} + new load",
                       f"({_a(base0)} + {_a(lnr or 0.0)}) x {fmt(MULT)} + {_a(new_a)}", f"{_a(tp)} A")
            else:
                new_step("Total without " + " and ".join({"allow": "the allowance", "raise": "the raise",
                                                        "cap": "the cap", "pf": f"the {PF_DEFAULT:.2f}"}[k]
                                                       for k in pair), "", "", f"{_a(tp)} A")
            alts.append((pair, tp))
    if len(light_keys) >= 3:
        alts.append((tuple(light_keys), total_with(*figures({k: "light" for k in light_keys}))))
    one_way = []
    if not fits:
        for size in (1, 2, 3):
            one_way = [ks for ks, t in alts if len(ks) == size and t <= limit + 1e-9]
            if one_way:
                break

    # The heavy end: every figure nobody measured at its heavy end.
    heavy_keys = [k for k in ("allow", "raise", "pf") if k in loose]
    total_h = None
    if heavy_keys:
        r.use_table("load_study_heavy_ends")
        ah, rh, fh = figures({k: "heavy" for k in heavy_keys})
        total_h = total_with(ah, rh, fh)
        new_step("Total at the heavy end", "unmeasured inputs at the study's higher-demand assumptions: "
               + ", ".join(f"the highest phase {fmt(1 + ah / 100.0)} times the average" if k == "allow" else
                           f"the 15 minute peak {fmt(1 + rh / 100.0)} times the demand" if k == "raise" else
                           f"power factor {fh:.2f}" for k in heavy_keys), "", f"{_a(total_h)} A")
    heavy_over = fits and total_h is not None and total_h > limit + 1e-9
    # Every figure nobody measured is in play: measuring one of them does not settle the others.
    in_play = list(heavy_keys) if heavy_over else []

    # ---- the doubts: (the reason with how to clear it, a short line for the picture)
    doubts = []
    about_new_load = []     # doubts that read the total with the new load in it, not the meter data alone
    if unplaced_peak:
        doubts.append((unplaced_peak, f"reading {row} could change the peak. Recover its timestamp"))
    preview = d["way"] == "preview"
    # The way out of a hole follows the source: a recorder records again; a utility's data gets those hours from the
    # utility or runs on the twelve monthly bills, whose demand figure has no holes.
    # A service off for a season (a stretch over 7 days and a calendar month at zero): the bills refuse a month at
    # zero and the utility has no other hours, so the way out is what will run. Otherwise the source's way out stands.
    bills = "run it on the twelve monthly bills, whose demand figure has no holes"
    season = ("A stretch at zero runs over 7 days. Record 30 days in the season it runs, and give what was not running "
              "as load_not_running_amps")
    long_zero = bool(d.get("long_zero")) and bool(d.get("season_off"))
    if long_zero and d.get("season_bills"):
        season = ("A stretch at zero runs over 7 days: a season off. Run it on the twelve monthly bills, which take a "
                  "season off, or record 30 days in the season it runs and give what was not running as "
                  "load_not_running_amps")

    def way_out(utility_words, recorder_words, short_u, short_r):
        if long_zero:
            return season, "record 30 days in the season it runs"
        return (utility_words, short_u) if source == "utility" else (recorder_words, short_r)

    if preview:
        cutoff = ((". The recorder's zeros there are counted as a hole: an outage, a lead off, a low cutoff, or the "
                   "load switched off. Set the cutoff down" + (", or use the utility's data" if sf == "service" else ""))
                  if source == "recorder" and d.get("zero_holes") else "")
        if sf == "feeder":
            doubts.append(("not enough recording to decide. Get a year of data from the meter that serves this feeder "
                           "if it has one, or record it for 30 days with no hole" + cutoff,
                           "not enough recording to decide: get a year, or record 30 days with no hole"))
        else:
            doubts.append(("not enough recording to decide. Get a year of the utility's interval data, or 30 days "
                           "with no hole" + cutoff,
                           "not enough recording to decide: get a year, or 30 days with no hole"))
    # The reading that settles each figure nobody measured, said first and once.
    legs = "the three phases" if phase == 3 else "both legs" if multi else "the live conductor"
    act = {"allow": f"Clamp {legs} at a busy hour and give me the readings",
           "raise": ("Get the utility's 15 minute interval data, or bills on a 15 minute demand" if d["monthly"] else
                     "Get 15 minute interval data, or the bills if they are on a 15 minute demand"),
           "pf": "Give the power factor off the bill, or readings in kVA or amps",
           "cap": f"Clamp {legs} at a busy hour, so the clamps confirm the power factor given"}
    what_of = {"allow": "the split between the phases", "raise": "the coarse data",
               "pf": "the power factor nobody gave", "cap": f"the {PF_CAP:.2f} cap on the power factor given"}
    short_of = {"allow": "without the allowance", "raise": "without the raise", "cap": "at the power factor given",
                "pf": f"at power factor {PF_LIGHT:.2f}"}

    def actions(keys):
        """Each action once: the clamps for the phases also confirm a capped power factor, and on timed data with a
        recorder they settle the power factor too."""
        out = []
        for k in keys:
            if k == "cap" and "allow" in keys:
                continue
            a = act[k]
            if k == "pf" and not d["monthly"] and "allow" not in keys:
                a += f", or clamp {legs} while it records"
            elif k == "pf" and not d["monthly"]:
                a += " (the clamps settle it too)"
            out.append(a)
        return out

    t_of = dict(alts)
    if one_way:
        ks = sorted({k for combo in one_way for k in combo}, key=["allow", "raise", "cap", "pf"].index)
        if len(one_way[0]) == 1:
            nums = ", ".join(f"{_a(t_of[(k,)])} A {short_of[k]}" for k in ks)
        else:
            nums = f"{_a(t_of[one_way[0]])} A without " + " and ".join(what_of[k] for k in one_way[0])
        doubts.append(("fits only one way. " + ". ".join(actions(ks)) + f". It is {_a(total)} A as worked, and "
                       f"{nums}", "fits only one way: " + "; ".join(actions(ks))))
        about_new_load.append(doubts[-1])
    if scale["state"] == "none":
        doubts.append(("the recorder's scale was never checked. Clamp every phase while it records, note the time, "
                       "and give phase_amps and clamp_time", "scale never checked: clamp the phases while it records"))
    elif scale["state"] == "ok" and fits and not scale["high"] and scale["clamp"] > scale["rec"] > 0:
        # The recording reads under the clamps, inside the 15 percent: amps, kVA, kW at a given power factor, or kW
        # worked at 0.80 with none given. A typed number only moves toward the safe side: when the job fits on the
        # recording and not at the clamps' scale, the gap is the whole margin. Only what the recorder measured is
        # raised; generation added back from its rating and load not running are not.
        ratio = scale["clamp"] / scale["rec"]
        meas = amps(peak_raw * (1.0 + raise_pct / 100.0)) * (1.0 + allow_pct / 100.0)
        gen_a = amps(gen_raw) * (1.0 + allow_pct / 100.0)
        t_gap = (meas * ratio + gen_a + (lnr or 0.0)) * MULT + new_a
        new_step("Total at the clamps' scale", f"the recording reads {scale['off']:.1f} percent under the clamps at the "
               "clamp time: measured demand raised by clamps / recording, generation added back and load "
               "not running as they were", f"({_a(meas)} x {ratio:.3f} + {_a(gen_a)} + {_a(lnr or 0.0)}) x "
               f"{fmt(MULT)} + {_a(new_a)}", f"{_a(t_gap)} A")
        if t_gap > limit + 1e-9:
            at80 = (f", worked at {pf:.2f} with no power factor given," if scale["ipf"] is not None else "")
            instrument = "recorder" if source == "recorder" else "utility meter"
            action = "check the recorder's CT ratio" if source == "recorder" else "check the utility multiplier"
            doubts.append((f"fits only if the {instrument} reads right: it reads {_a(scale['rec'])} A at the clamp time"
                           f"{at80} and the clamps read {_a(scale['clamp'])} A, {edge_pct(scale['off'], (float(SCALE_PCT),))} percent more. At the "
                           f"clamps' scale the total is {_a(t_gap)} A, over the limit. Clamp again at a steady hour "
                           f"and {action}"
                           + (", or give the power factor off the bill" if scale["ipf"] is not None else ""),
                           f"fits only if the {instrument} reads right: {_a(t_gap)} A at the clamps' scale"))
    elif d["monthly"] and scale.get("clamp"):
        t_gap = (amps(peak_raw * (1.0 + raise_pct / 100.0)) * (1.0 + allow_pct / 100.0) * scale["clamp"] / scale["rec"]
                 + amps(gen_raw) * (1.0 + allow_pct / 100.0) + (lnr or 0.0)) * MULT + new_a
        new_step("Total at the clamps' scale", "the bills' peak raised to what the clamps read, everything else as it "
                 "was", "", f"{_a(t_gap)} A")
        there = f"At the clamps the total is {_a(t_gap)} A, {'over' if t_gap > limit + 1e-9 else 'under'} the limit"
        if scale["state"] == "over":
            doubts.append((f"the clamps read {_a(scale['clamp'])} A and the highest month on the bills comes to "
                           f"{_a(scale['rec'])} A, so the clamps read more than the year ever did. {there}. Check the "
                           "bills for a meter multiplier, the power factor and load added since, then clamp again",
                           "the clamps read more than the year's bills. Check the multiplier and clamp again"))
        elif fits and t_gap > limit + 1e-9:
            doubts.append((f"fits only on the bills: the clamps read {_a(scale['clamp'])} A, over the highest month's "
                           f"{_a(scale['rec'])} A. {there}. Check the bills for a meter multiplier and load added "
                           "since, then clamp again", f"fits only on the bills: {_a(t_gap)} A at the clamps"))
    elif scale["state"] == "off" and source == "utility":
        doubts.append((f"the utility interval gives {_a(scale['rec'])} A at the clamp time and the clamps read "
                       f"{_a(scale['clamp'])} A. Verify the utility multiplier, time alignment, power factor and "
                       "clamp readings before relying on the peak",
                       "utility and clamps disagree. Check the multiplier and readings"))
    elif scale["state"] == "off" and scale["ipf"] is not None and scale["high"]:
        doubts.append((f"the recorder reads {fmt(scale['kw'], 2)} kW at the clamp time, and the clamps carry "
                       f"{fmt(scale['kva'], 2)} kVA: a power factor of {scale['ipf']:.2f}, over {PF_IMPLIED_MAX:.2f}. "
                       "The recorder reads more power than the clamps can carry. Check the recorder's CT ratio and "
                       "that every CT is on, then clamp again",
                       f"scale off: the recorder reads more power than the clamps carry (power factor "
                       f"{scale['ipf']:.2f}); check the CT ratio"))
    elif scale["state"] == "off":
        side = ("" if scale["ipf"] is None else f", worked at {pf:.2f},")
        pf_note = (f". If the power factor given, {pf:.2f}, is lower than the building's, the recording reads high "
                   "too: check it" if units == "kw" and scale["high"] else "")
        doubts.append((f"the recorder reads {_a(scale['rec'])} A at the clamp time{side} and the clamps read "
                       f"{_a(scale['clamp'])} A, off by {edge_pct(scale['off'], (float(SCALE_PCT),))} percent, over {fmt(SCALE_PCT)}. Check the "
                       "recorder's CT ratio and that every CT is on, then clamp again" + pf_note,
                       f"scale off: {_a(scale['rec'])} A recorded, {_a(scale['clamp'])} A on the clamps; check the CT "
                       "ratio" + ("; check the power factor" if pf_note else "")))
    elif scale["state"] == "hole":
        doubts.append(("the clamps were read inside a hole in the recording, so the scale was not checked. Clamp again "
                       "while it records and give that time", "clamps read in a hole: clamp again while it records"))
    if one_leg and clamps and multi and not strong:
        doubts.append((f"the clamps were read at light load, under {fmt(CLAMP_USE)} percent of the recorded peak, so "
                       "they check the scale but cannot say whether the metered leg is the lightest at the peak. Clamp "
                       "again near the peak", "clamps read at light load on one leg: clamp again near the peak"))
    if d.get("lost_day"):
        dd = d["lost_day"]
        more = len(d.get("lost_days", [])) - 1
        out_l, out_s = way_out(f"Get that day from the utility, or {bills}", "Record again, with that day whole",
                               "get that day, or use the bills", "record again")
        doubts.append((f"half or more of the busy hours of {dd:%Y-%m-%d} are missing"
                       + (f" ({more} more day(s) like it)" if more > 0 else "")
                       + ", so the peak may sit in that day. " + out_l,
                       f"busy hours of {dd:%m/%d} missing: {out_s}"))
    if d.get("dark"):
        dd, whole_day = d["dark"][0]
        more = len(d["dark"]) - 1
        rec_out = ("Use the utility's data, or record again, or give 30 days of the recording that leave that day out"
                   if sf == "service" else
                   "Use the data of the meter that serves this feeder if it has one, or record again on days the "
                   "equipment runs, or give 30 days of the recording that leave that day out")
        out_l, out_s = way_out(f"Get that day from the utility, or {bills}", rec_out,
                               "get that day, or use the bills", "record again, or leave that day out")
        doubts.append((f"{dd:%Y-%m-%d} reads zero on "
                       + ("every busy hour" if whole_day else "half or more of its busy hours")
                       + (f" ({more} more day(s) like it)" if more else "")
                       + ". The load never came on that day. If the building or the equipment was off, the peak is "
                       "not in it. If the recorder or the data was off, it may be. " + out_l,
                       f"{dd:%m/%d} dark, the load never came on: {out_s}"))
    if one_leg and not clamps:
        doubts.append(("the recorder sat on one leg and nobody clamped the phases, so that leg may be the lightest. "
                       "Clamp every phase, and say which leg the recorder sat on",
                       "one leg, no clamps: clamp every phase and name the metered leg"))
    if d["beside"]:
        a, b, v = d["beside"]
        doubts.append((f"a hole from {a:%Y-%m-%d %H:%M} to {b:%Y-%m-%d %H:%M} sits right beside a window within "
                       f"{fmt(BESIDE_PCT)} percent of the peak, so the peak may sit in it. "
                       + way_out(f"Get those hours from the utility, or {bills}", "Record again, with no hole there",
                                 "", "")[0],
                       f"hole beside the peak, {a:%m/%d %H:%M} to {b:%m/%d %H:%M}: "
                       + way_out("", "", "get those hours, or use the bills", "record again")[1]))
    if d["busy_pct"] > BUSY_PCT + 1e-9:
        hrs = ", ".join(f"{h:02d}:00" for h in d["busy"])
        doubts.append((f"holes{' and the days short of a full year' if d['short_days'] else ''} take "
                       f"{edge_pct(d['busy_pct'], (BUSY_PCT,), 1)} percent of the busy hours ({hrs}), over {fmt(BUSY_PCT)} percent, so the "
                       "peak may sit in one. " + way_out(f"Fill them from the utility, or {bills}",
                                                          "Record again, with no hole in the busy hours", "", "")[0],
                       f"{edge_pct(d['busy_pct'], (BUSY_PCT,), 1)}% of the busy hours are holes: "
                       + way_out("", "", "fill them, or use the bills", "record again")[1]))
    if d["short_days"]:
        doubts.append(("the interval data is short of a full year. Add the missing annual demand data or use a "
                       "separately qualified 30-day study", "annual demand data is incomplete"))
    for a_m, b_m, v, wa, wb in d["frozen"]:
        if ct_m is not None and a_m - EPS <= ct_m <= b_m + EPS and agree:
            r.step("Frozen stretch cleared", "a clamp reading taken inside it agrees with it",
                   f"{fmt(v, 2)} from {wa:%Y-%m-%d %H:%M} to {wb:%Y-%m-%d %H:%M}", "cleared")
            continue
        doubts.append((f"one value, {fmt(v, 2)}, repeated for {_dur(b_m - a_m)}, from {wa:%Y-%m-%d %H:%M} to "
                       f"{wb:%Y-%m-%d %H:%M}: a stopped recorder or a steady load. A clamp reading taken inside that "
                       "stretch that agrees with it clears this",
                       f"one value for {_dur(b_m - a_m)}, {wa:%m/%d} to {wb:%m/%d}: clamp inside it to clear"))
    if d["same_week"]:
        w1, w2 = d["same_week"]
        ct_day = d["wall_at"](ct_m).date() if ct_m is not None else None
        in_weeks = ct_day is not None and any(0 <= (ct_day - w).days <= 6 for w in (w1, w2))
        if agree and in_weeks:
            r.step("Same week twice cleared", "a clamp reading taken in one of the two weeks agrees with the recording",
                   f"the weeks of {w1:%Y-%m-%d} and {w2:%Y-%m-%d}, clamps read {ct_day:%Y-%m-%d}", "cleared")
        else:
            doubts.append((f"the same week appears more than once (the week of {w1:%Y-%m-%d} and the week of "
                           f"{w2:%Y-%m-%d}): a week copied to fill the recording, or a load on a timer that reads the "
                           "same every week. Clamp readings taken in one of those weeks that agree with the recording "
                           "clear it" + (", or get the interval data again from the utility" if source == "utility"
                                         else ", or use the utility's interval data"),
                           "the same week twice: clamp in one of those weeks, or get the utility's data"))
    if onsite and not gen_kw:
        doubts.append(("on-site generation or peak shaving ran, so the meter saw less than the load. Give its rating "
                       "as onsite_generation_kw and it is added back",
                       "on-site generation, the meter saw less than the load: give its rating"))
    net_metered = onsite and d["way"] != "30 day"      # the 30 day way with it is refused above
    if net_metered:
        r.warn("Solar, wind, a battery or peak shaving is on this service, so the meter reads the building net of it: "
               "the recorded peak understates the real load by whatever it supplied at that moment. The code may not "
               "allow a recorded demand here at all, the year of data included (believed 220.87, 2020 and later; "
               "check your book). Work a full load calculation of the building instead, and use this study only as "
               "a check on it.")
        doubts.append(("solar, wind, a battery or peak shaving is on this service: the meter reads net of it, so the "
                       "recorded peak can understate the real load, and the code may rule out a recorded demand here "
                       "(believed 220.87, 2020 and later; check your book). Work a full load calculation instead",
                       "on-site generation or peak shaving: the code may rule out a recorded demand here; work a full "
                       "load calculation"))
    if d["coarse"] and d["way"] == "30 day":
        doubts.append((f"readings every {fmt(d['interval'], 2)} minutes on the 30 day way. The code names the 15 "
                       "minute demand there. Get 15 minute data",
                       f"{fmt(d['interval'], 2)} minute data on the 30 day way: get 15 minute data"))
    # The heavy end comes last: the data's own doubts read first.
    if heavy_over:
        doubts.append((". ".join(actions(in_play)) + f". It fits at {_a(total)} A on this pack's figures, and under the "
                       f"higher-demand assumptions for {', '.join(what_of[k] for k in in_play)} it is "
                       f"{_a(total_h)} A, over the {fmt(limit)} A limit",
                       "; ".join(actions(in_play)) + f": {_a(total_h)} A in that scenario"))
        about_new_load.append(doubts[-1])
    elif fits and "pf" in loose:
        doubts.append((f"{actions(['pf'])[0]}. The {_a(total)} A total is provisional because power factor "
                       f"is unknown. Actual power factor can be below {PF_HEAVY:.2f} and imply more current",
                       "provisional until power factor is confirmed"))
        about_new_load.append(doubts[-1])
    state = "fail" if (not fits and not one_way) else ("marginal" if doubts else "pass")

    # Keep the worksheet's working estimate separate from a claimed maximum.
    withhold_room = withhold_room or bool(heavy_keys)
    if not withhold_room:
        new_step("Largest new load that fits", "limit - existing, as counted", f"{fmt(limit)} - {_a(existing)}",
               f"{at_most(max(room, 0.0))} A")

    # ---- the checks
    def add(name, st, detail):
        r.checks.append(Check(name, st != "fail", detail, st))

    shown_total, shown_limit = _against(total, limit)
    head = f"{shown_total} A against the {shown_limit} A {governs}"
    if state == "pass":
        add(f"Total against the limit: {head}", "pass", f"{gap(limit - total)} A under. {edge_pct(pct_l)} percent.")
    elif state == "marginal":
        lead = (f"Over by {gap(total - limit)} A as worked." if not fits else
                f"{gap(limit - total)} A under, {edge_pct(pct_l)} percent.")
        add(f"Total against the limit: {head}", "marginal", "MARGINAL. " + lead + " But " + "; ".join(x[0] for x in
                                                                                                    doubts) + ".")
    else:
        add(f"Total against the limit: {head}", "fail", f"Over by {gap(total - limit)} A. {edge_pct(pct_l)} percent.")
    total_check = r.checks[-1]
    if d["monthly"]:
        rec_ok = d["way"] == "monthly"
        add(f"Recording: {d['months']} months of billing demand", "pass" if rec_ok else "marginal",
            f"{MONTHS} or more, the monthly bills." if rec_ok else f"MARGINAL. Short of {MONTHS} months.")
    else:
        annual_label = "partial annual dataset" if d["short_days"] else "a year"
        name = {"year": f"Recording: {annual_label}, {_days(d['span_wall'])}, {d['cov_pct']:.1f}% covered",
                "30 day": f"Recording: {_days(d['longest'])} with no hole, the 30 day way",
                "preview": f"Recording: {_dur(d['covered'])} covered"}[d["way"]]
        if preview or d["short_days"]:
            add(name, "marginal", "MARGINAL. The annual dataset is incomplete." if d["short_days"] else
                "MARGINAL. Not enough recording to decide.")
        else:
            add(name, "pass", "A year." if d["way"] == "year" else f"At least {fmt(DAYS_30)} days with no hole.")
        hid = d["beside"] or d["lost_day"] or d["busy_pct"] > BUSY_PCT + 1e-9
        add(f"Holes that could hide the peak: {edge_pct(d['busy_pct'], (BUSY_PCT,), 2)}% of the busy hours"
            + (", one beside the peak" if d["beside"] else "") + (", half or more of a busy day missing"
                                                                 if d["lost_day"] else ""),
            "marginal" if hid else "pass",
            ("MARGINAL. The peak may sit in a hole. " + way_out(f"Get those hours from the utility, or {bills}",
                                                                 "Record again, with no hole there", "", "")[0] + ".")
            if hid else
            "None beside the peak, no busy day missing, and few in the busy hours.")
    if unplaced_peak:
        add("Reading without a timestamp", "marginal", "MARGINAL. " + unplaced_peak + ".")
    scale_name = {"utility": "The scale: a utility revenue meter, taken as right",
                  "none": "The scale: a recorder with no clamp readings",
                  "ok": "The scale: checked against the clamps", "off": "The scale: off from the clamps",
                  "over": "The scale: clamps read more than the year's bills",
                  "hole": "The scale: clamps read inside a hole"}[scale["state"]]
    add(scale_name, "pass" if scale["state"] in ("utility", "ok") else "marginal",
        ("Within the line." if scale["state"] == "ok" else "Taken as right." if scale["state"] == "utility" else
         "MARGINAL. Check the bills for a meter multiplier, then clamp again." if scale["state"] == "over" else
         "MARGINAL. Reconcile the utility multiplier and timed clamps." if source == "utility" else
         "MARGINAL. Clamp the phases while it records, and note the time."))
    if not d["monthly"]:
        add(f"Reading interval: {fmt(d['interval'], 2)} min", "marginal" if (d["coarse"] and d["way"] == "30 day")
            else "pass", ("MARGINAL. The 30 day way needs 15 minute data." if d["coarse"] and d["way"] == "30 day" else
                          f"Raised {fmt(raise_pct)} percent." if raise_pct else "15 minutes or shorter."))
    add(f"On-site generation or peak shaving: {'yes' if onsite else 'no'}",
        "marginal" if onsite else "pass",
        ("MARGINAL. " + ("Give its rating. " if not gen_kw else f"{fmt(gen_kw)} kW added back. ")
         + "The meter reads net of it, and the code may rule out a recorded demand here (believed 220.87, 2020 and "
         "later; check your book): work a full load calculation." if onsite else "None ran, as you said."))
    if preview:
        for c in r.checks:
            if c.state == "pass":
                c.state = "marginal"
                c.detail = "MARGINAL. Not enough recording to decide. " + c.detail

    # ---- the answer
    reasons = "; ".join(x[0] for x in doubts)
    if state == "pass":
        headline = "fits"
    elif state == "marginal":
        headline = "MARGINAL: " + reasons
    else:
        headline = "does not fit" + (f". Also in doubt: {reasons}" if doubts else "")
    r.answer = {"answer": headline,
                "total against the limit": f"{shown_total} A against the {shown_limit} A {governs} "
                                           f"({edge_pct(pct_l)}%)"}
    if units == "kw":
        raw_words = f"{fmt(peak_raw, 2)} kW at {pf:.2f} power factor" + (", from kWh" if given_units == "kwh" else "")
    elif units == "kva":
        raw_words = f"{fmt(peak_raw, 2)} kVA" + (", from kVAh" if given_units == "kvah" else "")
    else:
        raw_words = "amp readings"
    r.answer["peak"] = f"{_a(rec_amps)} A {basis} ({raw_words}), {d['when']}"
    if d["others"]:
        r.answer["next two highest months" if d["monthly"] else "next two highest days"] = "; ".join(
            f"{dd}: {fmt(v, 2)} {sh}" for dd, v in d["others"])
    if not multi:
        src = "one current"
    elif measured:
        src = (f"measured from the clamps, {fmt(allow_pct, 2)} percent over the "
               + ("metered leg" if one_leg else "average"))
    else:
        src = f"{fmt(allow_pct)} percent, this pack's allowance, not measured"
    r.answer["highest phase"] = f"{_a(highest)} A, {src}" + (f", raised {fmt(raise_pct)} percent for coarse data"
                                                            if raise_pct else "") + (
        f", with {fmt(gen_kw)} kW of generation added back" if gen_kw else "")
    if lnr:
        r.answer["with what the meter did not see"] = f"{_a(plus)} A ({_a(lnr)} A not running)"
    r.answer[f"existing x {fmt(MULT)}"] = f"{_a(existing)} A"
    r.answer["new load counted"] = f"{_a(new_a)} A" + (f" ({_a(new_in)} A continuous x {fmt(CONT)})" if continuous
                                                        else "")
    r.answer["scale"] = {"utility": "a utility revenue meter, taken as right",
                         "none": "not checked: a recorder with no clamp readings",
                         "over": f"in doubt: {_a(scale.get('clamp', 0))} A on the clamps, and the bills never went "
                                 f"over {_a(scale.get('rec', 0))} A",
                         "hole": "not checked: the clamps were read inside a hole"}.get(
        scale["state"], f"{'checked' if scale['state'] == 'ok' else 'off'} against the clamps at "
                        f"{inputs.get('clamp_time')}: {_a(scale.get('rec', 0))} A recorded, "
                        f"{_a(scale.get('clamp', 0))} A on the clamps"
                        + ((f"; the clamps imply a power factor of {scale['ipf']:.2f}, and it is worked at "
                            f"{pf:.2f}" + (", the cap" if scale["ipf"] > PF_LIGHT + 1e-9 else "")
                            if pf_implied is not None else
                            f"; the clamps imply a power factor of {scale['ipf']:.2f}, and it is worked at "
                            f"{PF_DEFAULT:.2f}, which gives more amps" if scale["ipf"] >= PF_DEFAULT - 1e-9 else
                            f"; the clamps imply a power factor of {scale['ipf']:.2f}, under {PF_DEFAULT:.2f}, so "
                            f"the recording reads under the clamps, within the {fmt(SCALE_PCT)} percent")
                           if scale.get("ipf") is not None else ""))
    if d["monthly"]:
        rec_words = (f"{d['months']} months, by the monthly bills" if d["way"] == "monthly" else
                     f"{d['months']} months of bills, a preview")
    elif d["way"] == "year":
        annual_label = "partial annual dataset" if d["short_days"] else "a year"
        rec_words = f"{annual_label}, {_days(d['span_wall'])}, {d['cov_pct']:.1f} percent covered"
    elif d["way"] == "30 day":
        rec_words = f"{_days(d['longest'])} with no hole, the 30 day way"
    else:
        rec_words = f"{_dur(d['covered'])} covered, a preview"
    r.answer["recording"] = rec_words
    if not d["monthly"]:
        hl = d["holes"]
        r.answer["holes"] = ("none" if not hl else "; ".join(
            f"{a:%Y-%m-%d %H:%M} to {b:%Y-%m-%d %H:%M} ({_dur(m)})" for a, b, m in hl[:5])
            + (f"; and {len(hl) - 5} more" if len(hl) > 5 else ""))
        if d["unplaced"]:
            r.answer["holes"] += f" in timed data. {len(d['unplaced'])} numeric reading(s) have no usable timestamp."
        sm, sd = d.get("stray", (0, []))
        if sm > 0:
            r.answer["zeros outside the busy hours"] = (
                f"{_dur(sm)} at zero where that time of day usually reads load, on {sd[0]:%Y-%m-%d}"
                + (f" and {len(sd) - 1} more date(s)" if len(sd) > 1 else "") + ". Counted as readings")
        if sm > 0 or hl:
            r.warn("Some of the recording outside the busy hours is missing or reads zero where it usually reads "
                   "load. The fit takes those hours as like the same hours on other days. A load that ran only then, "
                   "a night process or a test run, is not in this number. If the building has one, get those hours "
                   "from the utility or record again.")
    r.answer["largest new load that fits"] = ("withheld until the meter evidence and demand inputs are confirmed"
                                              if withhold_room else
                                              f"{at_most(max(room, 0.0))} A as counted"     # a maximum: cut down
                                              + (f" ({at_most(max(room, 0.0) / CONT)} A of continuous load before the "
                                                 f"{fmt(CONT)})" if continuous else ""))
    if chicago.on():
        # The City of Chicago adopts Article 220 without change, so 220.87 and every number here stand. It adds two
        # sentences that reach a load study: 110.12(D) on added load, and 215.5's plans for a service or feeder
        # rated 400 A or more, or over 240 V to ground.
        r.use_table("chicago_added_requirements")
        over_240 = phase == 3 and volts > 240.0 * SQRT3 + 1e-9
        said = [chicago.requirement("added load")]
        if rating >= 400.0 - 1e-9 or over_240:
            said.append(chicago.requirement("plans"))
        r.step("In the City of Chicago", "Article 220 is adopted without change, so 220.87 and this study's numbers "
               "stand. 110.12(D), added by Chicago, applies to added load; 215.5 as amended wants plans for a service "
               "or feeder rated 400 A or more, or over 240 V to ground",
               f"rated {fmt(rating)} A, {fmt(volts)} V {'three' if phase == 3 else 'single'}-phase",
               "110.12(D)" + (" and 215.5" if len(said) > 1 else ""))
        if sf == "service":
            # 408.11(J), added by Chicago: no AC service over 4,000 A. Over that takes two or more services, so a
            # bigger service is never the way out past 4,000 A. 408.11(A) and (B): over 1,200 A is a special service.
            cap = chicago.SERVICE_MAX_A
            big = rating > cap + 1e-9
            r.step("Service size in Chicago", f"the service rating against Chicago's {fmt(cap)} A (408.11(J), added "
                   "by Chicago); over 1,200 A is a special service (408.11(A))", f"{fmt(rating)} A against "
                   f"{fmt(cap)} A", "over, FAIL" if big else "within")
            if big:
                add("Chicago service size", "fail", f"FAIL. {article(fmt(rating), cap=True)} A service is over the {fmt(cap)} A "
                    f"Chicago allows. {chicago.requirement('service size')}.")
                headline = (f"the load fits on the arithmetic, but the service fails in Chicago: {fmt(rating)} A is "
                            f"over the {fmt(cap)} A Chicago allows" if state == "pass" else
                            headline + f". In Chicago the {fmt(rating)} A service also fails: it is over the "
                            f"{fmt(cap)} A Chicago allows")
                r.answer["answer"] = headline
            else:
                add("Chicago service size", "pass", f"{fmt(rating)} A, within the {fmt(cap)} A Chicago allows for "
                    "one service (408.11(J), added by Chicago).")
            if total > cap + 1e-9:
                two = (f"With the new load the service needs {_a(total)} A. A bigger service is not the way out in "
                       f"Chicago: Chicago limits a service to {fmt(cap)} A, so this load takes two or more services "
                       "(408.11(J), added by Chicago).")
                said.insert(0, two)
                r.warn(two)
            elif big:
                said.insert(0, chicago.requirement("service size") + ".")
            if rating > chicago.SPECIAL_SERVICE_OVER_A + 1e-9:
                said.append(chicago.requirement("special service") + ".")
        r.answer["Chicago"] = " ".join(x if x.endswith(".") else x + "." for x in said)
    r.answer["not checked"] = NOT_DONE

    # ---- warnings
    if multi and not measured:
        r.warn(f"Nobody measured the phases, so the highest phase was taken {fmt(allow_pct)} percent over. That figure "
               "is this pack's own, not a code value. Clamp every phase together near the peak and give them with the "
               "time.")
    if units == "kw" and not _given(inputs, "power_factor"):
        if pf_implied is not None:
            r.warn(f"kW does not show power factor. It was worked at {pf:.2f}, the one the clamps imply"
                   + (f", capped at {PF_LIGHT:.2f}" if pf_implied > PF_LIGHT + 1e-9 else "")
                   + ". The utility's kVA or a power quality meter confirms it.")
        else:
            r.warn(f"Demand in kW leaves power factor unknown. The current estimate uses {PF_DEFAULT:.2f}. "
                   "Confirm it with the utility's kVA or a power quality meter.")
    if rec_amps > rating:
        r.warn(f"The recorded peak, {_a(rec_amps)} A, is over the {fmt(rating)} A rating. Check the scale. It fails on "
               "the arithmetic either way.")
    if d["monthly"]:
        r.warn("Use the highest demand at any hour on each bill, not the on-peak figure.")
    else:
        r.warn("Each reading is taken as the average over its own interval. A logger that stores a snapshot every few "
               "minutes can miss the peak between snapshots. Ask what the recorder stores.")
    if d["way"] == "30 day":
        r.warn(f"The code allows {article(fmt(DAYS_30))} day recording only when a year of data is not to be had. Ask the "
               "utility first.")
    if forms[0] != "new_load_amps" and nph == 1 and phase == 3:
        r.warn("The single-phase new load was put all on the highest phase.")
    r.warn(NOT_DONE)

    hp_series = [amps(v * (1.0 + raise_pct / 100.0) + gen_raw) * (1.0 + allow_pct / 100.0) for v in d["series"]]
    every = ("monthly bills, " + f"{fmt(d['interval'])} minute demand" if d["monthly"] else
             f"readings every {fmt(d['interval'], 2)} min")
    r.figure_svg = _figure(hp_series, d, highest, plus if lnr else None, existing, total, rating, cond, limit, governs,
                           state, [x[1] for x in doubts], pct_l, every)
    # The existing side as values, for a calculator that builds on this one (ev-service-capacity) so it reads numbers
    # and objects, never worksheet text. An attribute, not a field: it is not in the answer or a saved result.
    r.existing_side = {
        "existing_amps": existing,                  # (highest phase + what the meter did not see) x MULT
        "limit_amps": limit,
        "limit_is": governs,                        # "service rating", "feeder breaker rating" or "conductor ampacity"
        "room_withheld": withhold_room,             # the largest new load is withheld on this data
        "to_settle": actions(heavy_keys),           # what settles each figure nobody measured, each once
        "data_doubts": [x[1] for x in doubts if x not in about_new_load],   # short reasons, meter data only
        "total_check": total_check,                 # this run's own total with its new load, to leave out
        "new_load_steps": about_new_steps,          # steps that carry the new load, to leave out
    }
    return r


# ---------------------------------------------------------------- picture
def _short(s: str, n: int) -> str:
    return s if len(s) <= n else s[: n - 1].rstrip() + "."


def _nice(v):
    raw = v / 6.0
    mag = 10 ** math.floor(math.log10(raw)) if raw > 0 else 1
    for m in (1, 2, 2.5, 5, 10):
        if m * mag >= raw:
            return m * mag
    return 10 * mag


def _badge(c, x, y, label, fill, stroke, color, size=14):
    w = len(label) * size * 0.62 + 16
    c.rect(x, y - size - 2, w, size + 12, fill, stroke, 1.2, rx=5)
    c.text(x + 8, y + 3, label, size, color, "start", "700")


XL, XR, LABEL_X = 96.0, 630.0, 642.0
HOLE_MARKS = 40  # the most short holes the picture marks one by one


def _figure(amps, d, highest, plus, existing, total, rating, cond, limit, governs, state, notes, pct_l, every) -> str:
    annual_label = "partial annual dataset" if d["short_days"] else "a year"
    way = {"year": annual_label, "30 day": "the 30 day way", "preview": "a preview",
           "monthly": "a year by the bills"}[d["way"]]
    c = svg.Canvas(900, 560, "Load study", _short(f"{way}, {every}. Highest phase against the {fmt(limit)} A limit",
                                                  104))
    shown_total, shown_limit = _against(total, limit)
    lim_word = f"{shown_total} A of the {shown_limit} A limit, {edge_pct(pct_l)}%"
    if state == "pass":
        _badge(c, 28, 104, "FITS  " + lim_word, svg.OK_TINT, svg.OK, svg.OK)
        tot_col = svg.OK
    elif state == "fail":
        _badge(c, 28, 104, "DOES NOT FIT  " + lim_word, svg.RISK_TINT, svg.RISK, svg.RISK)
        tot_col = svg.RISK
    else:
        _badge(c, 28, 104, "MARGINAL  " + lim_word, svg.ACCENT_TINT, svg.ACCENT, svg.INK)
        tot_col = svg.ACCENT
    lead = "MARGINAL: " if state == "marginal" else "Also in doubt: "
    ny = 136
    for note in notes:
        c.text(28, ny, _short(lead + note, 112), 12, svg.INK, "start", "600")
        ny += 18
    legend_y = ny + 6 if notes else 140.0
    c.text(XL, legend_y, "Blue curve: the demand on the highest phase, in amps", 12, svg.ACCENT, "start", "600")
    # The holes get a line of their own under the legend, so the plot starts lower when there are any.
    hm = sorted(d.get("hole_mins") or [])
    yt = legend_y + (44 if hm else 26)
    yb = yt + 270.0
    if yb + 76 > c.h:
        c.h = int(yb + 76)
        c.bottom = c.h - 44
    lo = min(0.0, min(amps))
    top = max(rating, cond or 0.0, total, highest) * 1.08
    step = _nice(top - lo)
    ymax = math.ceil(top / step) * step
    if lo < 0:
        lo = -math.ceil(-lo / step) * step

    def Y(a):
        return yb - (a - lo) / (ymax - lo) * (yb - yt)

    xs = d["xs"]
    n = len(amps)
    # The holes are drawn where they are, so the time axis runs to the end of a hole that ends the recording.
    x0 = min([xs[0]] + [a for a, _ in hm])
    x1 = max([xs[-1]] + [b for _, b in hm])

    def X(m):
        return XL + (m - x0) / (x1 - x0) * (XR - XL) if x1 > x0 else (XL + XR) / 2

    c.line(XL, yt, XL, yb, svg.INK, 1.2)
    c.line(XL, yb, XR, yb, svg.INK, 1.2)
    v = lo
    while v <= ymax + 1e-9:
        c.line(XL - 5, Y(v), XL, Y(v), svg.INK, 1)
        c.text(XL - 9, Y(v) + 4, f"{fmt(v, 0)} A", 11.5, svg.INK, "end")
        v += step
    if d["monthly"]:
        stepm = max(1, math.ceil(n / 12))
        for i in range(0, n, stepm):
            c.line(X(xs[i]), yb, X(xs[i]), yb + 5, svg.INK, 1)
            c.text(X(xs[i]), yb + 20, f"month {i + 1}" if n <= 6 else f"{i + 1}", 11.5, svg.INK, "middle")
    else:
        hours = (x1 - x0) / 60.0
        hstep = next((h for h in (1, 2, 3, 6, 12, 24, 48, 72, 120, 168, 336, 720, 1440, 2160) if hours / h <= 8), 2160)
        h = 0.0
        while h <= hours + 1e-9:
            x = XL + h / hours * (XR - XL) if hours > 0 else XL
            c.line(x, yb, x, yb + 5, svg.INK, 1)
            t = d["wall_at"](x0 + h * 60.0)
            lab = f"{t.month}/{t.day}" if hours > 48 else f"{t:%H:%M}"
            c.text(x, yb + 20, lab, 11.5, svg.INK, "middle")
            h += hstep
    # A hole is a band with no curve in it: the curve stops at one edge and starts again at the other. A hole too
    # short to show as a band at this scale is a thin line. Past HOLE_MARKS of those the picture stops marking them
    # and says so, and the worksheet still lists every one.
    wide = [(X(a), X(b)) for a, b in hm if X(b) - X(a) >= 1.5]
    thin = [X((a + b) / 2.0) for a, b in hm if X(b) - X(a) < 1.5]
    # Gray, not red: red is kept for a failure.
    for xa, xb in wide:
        c.rect(xa, yt, xb - xa, yb - yt, svg.BORDER, svg.INK, 1, dash="3 3", opacity=0.75)
    for x in thin[:HOLE_MARKS]:
        c.line(x, yt, x, yb, svg.INK, 1, dash="2 3")
    if hm:
        words = "Gray band or dashed line: no reading there, a hole"
        if len(thin) > HOLE_MARKS:
            words += f". {len(thin) - HOLE_MARKS} more short ones are in the worksheet"
        c.text(XL, legend_y + 18, words, 12, svg.INK, "start", "600")
    runs, k = [[]], 0
    for m, a in zip(xs, amps):
        crossed = False
        while k < len(hm) and hm[k][0] < m - 1e-9:
            # A hole that starts before this window: the curve breaks when the last point drawn sat before it.
            if runs[-1] and runs[-1][-1][0] <= hm[k][0] + 1e-9:
                crossed = True
            k += 1
        if crossed:
            runs.append([])
        runs[-1].append((m, a))
    width = int(XR - XL)
    for run_pts in runs:
        if not run_pts:
            continue
        if n > width:
            cols = {}
            for m, a in run_pts:
                px = int(round(X(m)))
                cols[px] = max(cols.get(px, a), a)
            pts = [(float(px), Y(a)) for px, a in sorted(cols.items())]
        else:
            pts = [(X(m), Y(a)) for m, a in run_pts]
        if len(pts) == 1:
            pts = [(pts[0][0] - 2, pts[0][1]), (pts[0][0] + 2, pts[0][1])]
        c.polygon([(pts[0][0], Y(max(lo, 0.0)))] + pts + [(pts[-1][0], Y(max(lo, 0.0)))], svg.ACCENT_TINT, "none", 0)
        c.polyline(pts, svg.ACCENT, 1.6)
    rows = []
    if cond is not None and cond < rating:
        rows.append((cond, f"limit {shown_limit} A, conductors", svg.INK, "", 2.5))
        rows.append((rating, f"rating {fmt(rating)} A", svg.INK, "5 4", 1.5))
    else:
        rows.append((rating, f"limit {shown_limit} A, rating", svg.INK, "", 2.5))
        if cond is not None:
            rows.append((cond, f"conductors {fmt(cond)} A", svg.INK, "5 4", 1.5))
    rows.append((total, f"total {shown_total} A", tot_col, "", 2.5))
    rows.append((existing, f"existing x {fmt(MULT)}: {_a(existing)} A", svg.INK, "6 4", 1.5))
    if plus is not None:
        rows.append((plus, f"+ not running: {_a(plus)} A", svg.INK, "1 3", 1.5))
    rows.append((highest, f"highest phase {_a(highest)} A", svg.ACCENT, "2 3", 1.5))
    for a, _, col, dash, sw in rows:
        c.line(XL, Y(a), XR, Y(a), col, sw, dash=dash)
    labs = sorted(((Y(a) + 4, txt, col) for a, txt, col, _, _ in rows), key=lambda t: t[0])
    ys = [y for y, _, _ in labs]
    for i in range(1, len(ys)):
        ys[i] = max(ys[i], ys[i - 1] + 18)
    over = ys[-1] - (yb + 4)
    if over > 0:
        ys = [y - over for y in ys]
        for i in range(len(ys) - 2, -1, -1):
            ys[i] = min(ys[i], ys[i + 1] - 18)
    for y, (_, txt, col) in zip(ys, labs):
        c.text(LABEL_X, y, txt, 12, col, "start", "600")
    pi = d["peak_i"]
    c.circle(X(xs[pi]), Y(amps[pi]), 4.5, svg.ACCENT, svg.INK, 1.2)
    c.caption("Recorded demand on the highest phase, the 1.25 line, the new total, and the limit. Not a sizing study.")
    return c.render()
