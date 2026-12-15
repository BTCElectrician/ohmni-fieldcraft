"""Fault current: bolted fault at one transformer's secondary and at the end of each feeder below it.

Built to contracts/fault-current.md, which is the authority. Every input it takes is on that page. Anything else,
including every input that page took out on purpose, is refused by name before any math.

Higher fault current is the side to lean to: the interrupting check passes when the gear's rating is above the
fault, so anything that lowers the figure can turn a failure into a pass. Every default leans high. The transformer's
size and impedance are each checked against something physical. Feeder length and wire size are not, and the
worksheet says to read them back. Leaving the utility figure off always works: an infinite bus.

Two figures at every point.
  High figure (every interrupting check uses it): nameplate impedance x 0.90, wire at 25 C, motors feeding in at full
    value at every point.
  Lower figure (for arc flash work): nameplate impedance, wire at 75 C, no motors. With a utility letter at the
    secondary, the letter's figure.

  FLA = kVA x 1000 / (V x 1.732) three-phase, kVA x 1000 / V single-phase
  Transformer ohms = Vbase / (FLA / (Z% / 100)), split into R and X at the typical X/R for its size (high end).
  Utility ohms in series = V squared / (utility kVA x 1000), split at the utility X/R (15 when not given).
  A letter at the secondary with the impedance: lower figure the letter; high figure the larger current of the letter
    and the utility it implies in series with 0.90 x the nameplate.
  Each feeder adds (R + jX) x L / 1000 / sets, times 2 on single-phase. R at 75 C lower, 25 C high.
  Motors: multiplier x motor amps (6 for a motor of 50 hp or more), added to the high figure at every point.
  Three-phase outside 220 to 250 V: line to ground of a grounded wye, 3 x Vbase / |2 Z1 + Z0|, Z0 = transformer x 0.85
    (high) or 1.0 (lower) + feeders. At 220 to 250 V: a lighting-winding bound, 1.5 x the three-phase transformer-path
    figure, plus the motors.
  Single-phase at 200 V or more: center-tapped, line to neutral on the half winding. Under 200 V: two-wire.
  A letter with no impedance: bounds with the transformer's share taken as nothing.
  Each fault has its own X/R and multiplying factor. Duty = high figure x factor.

Doubt is MARGINAL, never a flag: the kVA doubt (the main or a feeder too big for the transformer, or a letter over
what the transformer can deliver), the impedance doubt, the chain bound (a board worse if fed from higher up), and the
utility doubt each turn a pass into MARGINAL with the reason. A bound that is the
largest duty is MARGINAL over 85 percent, even past 100; a worked fault over the rating FAILS.
"""
from __future__ import annotations

import math
import re

from . import chicago, methods, svg, tables
from . import local_codes
from .core import edge_pct, SQRT3, Result, fmt, line_to_line, need, number_from_text, register, yes_no
from .core import phase_of as core_phase_of

# ---------------------------------------------------------------- what it takes
TOP_KEYS = ("phase", "transformer_kva", "secondary_volts", "percent_impedance", "main_amps",
            "utility_fault_mva", "utility_fault_kva", "utility_fault_amps", "utility_primary_volts",
            "utility_secondary_fault_amps", "utility_x_r",
            "motor_load_amps", "motors_hp", "motor_multiplier",
            "terminals_name", "terminals_rating", "terminals_device_type", "segments", "chicago_main_is")
SEGMENT_KEYS = ("name", "run", "length_ft", "material", "size", "conduit", "sets", "interrupting_rating",
                "device_type")
WIRE_KEYS = ("length_ft", "material", "size", "conduit", "sets")

# Taken out on purpose. Each lowered the high figure or lifted a stop on somebody's say-so.
TAKEN_OUT = {
    "connection": "The connection is not asked. Three-phase is worked with a grounded wye's line-to-ground fault, "
                  "three-phase at 240 V with a lighting-winding bound, and single-phase at 200 V or more as 120/240 "
                  "center-tapped.",
    "transformer_type": "The impedance is taken 10 percent low on every transformer, dry or liquid, so the type is "
                        "not asked.",
    "impedance_is_tested": "The impedance is taken 10 percent low every time, tested or not. Give the nameplate "
                           "figure as percent_impedance.",
    "x_r": "The transformer's X/R comes from the typical table, at the high end for its size. A typed X/R is not "
           "taken. A utility letter's X/R goes in as utility_x_r.",
    "transformer_kva_confirmed": "There is no confirm flag. A main or a feeder too big for the transformer runs, and "
                                 "every check that would pass is MARGINAL with the reason.",
    "utility_number_confirmed": "There is no confirm flag. A utility figure too weak to be real is refused, and "
                                "leaving it off runs the transformer on an infinite bus, which is higher.",
}

UTILITY_FORMS = ("utility_fault_mva", "utility_fault_kva", "utility_fault_amps", "utility_secondary_fault_amps")
LEAVE_OFF = ("The user can leave the utility figure off, and the calculator runs the transformer on an infinite bus, which "
             "is higher.")
KVA_WAY_OUT = "Read the kVA off the nameplate again: a bank of three goes in at the bank's total."
KVA_LETTER_WAY = "A utility letter for the secondary, with the nameplate impedance, settles it."
LETTER_DOUBT = ("The letter gives more than this transformer can deliver from any utility. Either the kVA or the "
                "impedance entered is not what is on the nameplate (a bank of three goes in at the bank's total kVA), or "
                "the letter was written for a different transformer. Read the nameplate again. If the nameplate stands, "
                "ask the utility which transformer the letter is for, and what impedance it was written on, and run "
                "at that.")
LETTER_CANNOT = ("At this impedance a utility letter cannot tell one unit from a bank of three. Read the kVA off the "
                 "nameplate again: a bank goes in at the bank's total.")
MVA_WORDS = ("If the utility's letter states MVA, give that. Do not work MVA out from these amps: that is the open "
             "question.")
UTILITY_WAY_OUT = ("This pass rests on the utility figure. Get it in writing from the utility, or from the study of "
                   "the board that feeds this transformer, and keep it with the worksheet.")
CHAIN_SAID = ("Each board is worked as fed from the one before it. A board fed from a different board reads lower than "
              "it is here: run it as its own chain, or use one-line-study.")
KVA_RANGE = (3.0, 5000.0)
Z_RANGE = (0.8, 15.0)
SEC_V_RANGE = (120.0, 600.0)
MAIN_RANGE = (15.0, 10000.0)
UTIL_AMPS_MAX = 200000.0
PRIMARY_LV_MAX, PRIMARY_MV_MIN, PRIMARY_MV_MAX, PRIMARY_KV_SLIP = 600.0, 2000.0, 38000.0, 100.0
LETTER_RANGE = (1000.0, 300000.0)
UTIL_XR_RANGE = (3.0, 50.0)
MULT_RANGE = (4.0, 10.0)
MOTOR_TIMES_FLA = 1.5
MAX_RUN_FT, LONG_RUN_FT, MAX_SETS = 5000.0, 1000.0, 20
RATING_MIN, RATING_MAX, RATING_MAX_FUSE = 1000.0, 200000.0, 300000.0
HP_MAX = 200.0
BAND_240 = (220.0, 250.0)
RESERVED_NAMES = ("terminals", "transformer", "the transformer")

# ---------------------------------------------------------------- keyed values
tables.TABLES["transformer_impedance_tolerance"] = {
    "basis": "product",
    "believed_to_match": "Not a code value: this pack's own line. This pack's own figure. The high figure takes every transformer's nameplate impedance "
                         "10 percent low, dry or liquid, tested or not. That is the published worst case: IEEE "
                         "C57.12.00 allows 7.5 percent on a two-winding transformer over 2.5 percent impedance and 10 "
                         "percent at 2.5 percent or under, and listed dry types carry 10 percent. Taking 10 on every "
                         "unit covers both, and also stands in for a service running a little over nominal.",
    "values": {"high figure, times nameplate impedance": 0.90},
}
tables.TABLES["typical_transformer_x_r"] = {
    "basis": "product",
    "believed_to_match": "Not a code value: a typical industry figure, not from the NEC. Typical transformer X/R by "
                         "size. These sit inside the published typical ranges (15 to 75 kVA 2 to 4, 100 to 300 kVA 3 "
                         "to 6, 500 to 1000 kVA 5 to 8, 1500 to 2500 kVA 7 to 12), near the middle, not at the top. "
                         "Over 2500 kVA, 12 may be low for large units. Not checked against the IEEE C37.010 typical "
                         "curves, which are not public. X/R moves both the fault current and the breaker's duty "
                         "factor, in opposite directions, so the maker's nameplate X/R governs.",
    "values": {"75 kVA and under": 3, "over 75 through 300 kVA": 4, "over 300 through 750 kVA": 6,
               "over 750 and under 1500 kVA": 7, "1500 through 2500 kVA": 9, "over 2500 kVA": 12},
}
tables.TABLES["utility_x_r_default"] = {
    "basis": "product",
    "believed_to_match": "Not a code value: a typical industry planning figure, not from the NEC; no published standard value was found to check it against. High-end typical X/R for a utility source at a building service, used when the utility "
                         "gives none. With a secondary letter the larger of this and the transformer's typical X/R "
                         "is used. Not a code value.",
    "values": {"utility source X/R when none given": 15},
}
tables.TABLES["fault_utility_floors"] = {
    "basis": "product",
    "believed_to_match": "Not a code value: this pack's own line. This pack's own lines, not a code value. A utility figure can only lower the fault current, "
                         "so one too weak to be real is refused. A primary under 10 times the transformer kVA would "
                         "sag about 6 percent at the transformer's full load. A primary given in amps at over 600 V "
                         "also has to be 10 MVA on three-phase and 2 MVA on single-phase; that floor is never applied "
                         "to a primary of 600 V or less, to a figure given in MVA or kVA with no voltage, or to a "
                         "secondary letter. A secondary letter under 7 times the transformer's full-load amps would mean over "
                         "15 percent impedance in all, and with the impedance given it has to imply a utility of 10 "
                         "times the kVA. Under 50 times the kVA, given or implied, every point is also worked on an "
                         "infinite bus (the utility doubt). Leaving the figure off always runs, on an infinite bus.",
    "values": {"primary: times the transformer kVA": 10, "primary over 600 V, three-phase, kVA": 10000,
               "primary over 600 V, single-phase, kVA": 2000, "secondary letter: least amps": 1000,
               "secondary letter: times the transformer full-load amps": 7,
               "secondary letter with impedance: implied utility, times the transformer kVA": 10,
               "utility doubt under, times the transformer kVA": 50},
}
tables.TABLES["fault_primary_voltage_rules"] = {
    "basis": "product",
    "believed_to_match": "Not a code value: this pack's own line. This pack's own lines. A primary of 600 V and under within 5 percent of the secondary is a "
                         "secondary letter in the wrong place. A three-phase primary over 600 V within 1 percent of "
                         "the line-to-neutral voltage of a standard wye system could be either: the high figure works "
                         "it as line to neutral, 1.732 times the utility level.",
    "values": {"same as the secondary, within percent": 5, "line-to-neutral match, within percent": 1,
               "line-to-neutral voltages of standard systems": [2400, 4800, 6930, 7200, 7620, 7970, 12000, 13200,
                                                                14400, 19920]},
}
tables.TABLES["fault_kva_doubt"] = {
    "basis": "product",
    "believed_to_match": "Not a code value: this pack's own line. This pack's own lines. A main over 2.5 times the transformer full-load, or a feeder whose 75 "
                         "C ampacity is over 5 times it, puts every interrupting check at MARGINAL at best. The main is "
                         "not held to this when a secondary letter comes with the nameplate impedance: then the letter "
                         "is checked against the transformer, and a letter over the transformer's own infinite-bus "
                         "figure on 0.90 times the impedance is the kVA doubt. The feeder is not held to it with any "
                         "letter. A main or a feeder over 10 times is refused. A secondary main "
                         "is sized near the full load; a small transformer on a standard panel feeder runs to about 4 "
                         "times. A bank entered as one unit reads 3 times, a dropped zero 10.",
    "values": {"main: MARGINAL over, times transformer full-load amps": 2.5,
               "main: refused over, times transformer full-load amps": 10,
               "feeder: MARGINAL over, times transformer full-load amps": 5,
               "feeder: refused over, times transformer full-load amps": 10},
}
tables.TABLES["fault_letter_doubt"] = {
    "basis": "product",
    "believed_to_match": "Not a code value: this pack's own line. This pack's own line. A letter at the secondary over 1.5 times the transformer's own "
                         "infinite-bus figure on 0.90 times the nameplate impedance is the kVA doubt. A letter written "
                         "on a utility's minimum impedance runs up to about a third over the nameplate figure; one unit "
                         "of a bank of three reads about three times, and a dropped zero ten, so the line sits between. "
                         "From 1.0 to 1.5 times it is a warning and the letter is used.",
    "values": {"kVA doubt over, times the transformer's own infinite-bus figure on 0.90 x Z": 1.5},
}
tables.TABLES["fault_impedance_doubt"] = {
    "basis": "product",
    "believed_to_match": "Not a code value: this pack's own line. This pack's own line. A nameplate impedance over 8 percent, three-phase or single-phase, is "
                         "in doubt: a slipped decimal, 12 for 1.2, cuts every figure by ten. At 8 and under a tenth of "
                         "it is under the 0.8 floor, so it cannot be a slipped decimal.",
    "values": {"three-phase: in doubt over, percent": 8, "single-phase: in doubt over, percent": 8},
}
tables.TABLES["fault_lighting_winding_bound"] = {
    "basis": "product",
    "believed_to_match": "Not a code value: this pack's own line. This pack's own figure. At 220 to 250 V three-phase the secondary may be a high-leg delta, "
                         "whose line-to-neutral fault on a lighting winding is bounded at 1.5 times the three-phase "
                         "transformer-path figure, plus the motors. It is a bound, not a worked fault.",
    "values": {"times the three-phase figure": 1.5},
}
tables.TABLES["fault_check_line"] = {
    "basis": "product",
    "believed_to_match": "Not a code value: this pack's own line. This pack's own line, not a code value: a duty over 85 percent of the interrupting rating "
                         "is MARGINAL. Over 100 percent fails.",
    "values": {"MARGINAL over, percent of rating": 85},
}
tables.TABLES["motor_contribution_multiplier"] = {
    "basis": "rule",
    "believed_to_match": "Not a code value: a typical industry figure as remembered, not from the NEC. Common practical estimate of motor short-circuit contribution: 4 times the full-load amps "
                         "of the connected motors, added at full value at every point (conservative). A motor of 50 "
                         "hp or more feeds about 6 times. A given multiplier is taken from 4 to 10, so it can only "
                         "raise the figure.",
    "values": {"times connected motor full-load amps": 4, "a motor of this many hp or more": 50,
               "times full-load amps for those motors": 6},
}
tables.TABLES["single_phase_half_winding_factors"] = {
    "basis": "product",
    "believed_to_match": "Not a code value: an IEEE or UL figure as remembered, not from the NEC. Half-winding model for a line-to-neutral fault on a 120/240 V center-tapped single-phase "
                         "transformer: full-winding R times 1.5 and X times 1.2, on half the voltage, which is 0.375 R "
                         "and 0.30 X of the full winding's ohms (believed to match the IEEE 242 table's 0.75 R and 0.6 "
                         "X on the half winding's own base, for 100 kVA and under). At 167 kVA and over that table "
                         "gives 1.0 X on the half winding's base, 0.50 X of the full winding: the light end, worked "
                         "beside the 0.30 X heavy end (an interlaced winding). The maker's figure governs.",
    "values": {"R multiplier": 1.5, "X multiplier": 1.2, "X multiplier, 167 kVA and over, light end": 2.0,
               "light end from, kVA": 167},
}
tables.TABLES["breaker_test_x_r"] = {
    "basis": "product",
    "believed_to_match": "Not a code value: an IEEE or UL figure as remembered, not from the NEC. X/R of the test circuit a device's interrupting rating was proven at. Molded case by its "
                         "rating, from the test power factor (believed to match UL 489: 50, 30, 20 percent PF). "
                         "Low-voltage power circuit breaker (believed to match IEEE C37.13): unfused 15 percent PF, "
                         "given only at 22,000 A and up, fused 20 percent PF. Fuse over 10,000 A: taken at 4.9. Fuse "
                         "rated 10,000 A or less: taken at 1.7. The fuse maker's test X/R governs.",
    "values": {"molded case, 10 kA and under": 1.7, "molded case, over 10 through 20 kA": 3.2,
               "molded case, over 20 kA": 4.9, "power breaker, unfused": 6.6, "power breaker, fused": 4.9,
               "fuse": 4.9, "fuse, 10 kA and under": 1.7, "power circuit breaker, least rating, amps": 22000},
}
tables.TABLES["parallel_minimum_size"] = {
    "basis": "rule",
    "believed_to_match": "310.10(H)(1): 1/0 and larger for each phase, polarity, neutral or grounded conductor run in parallel. Not worked here: Exception No. 1 (smaller for control power to instruments, contactors, relays and the like, or 360 Hz and up, under its conditions) and Exception No. 2 (2 and 1 AWG neutrals in existing installations under engineering supervision)",
    "values": {"smallest size in parallel": tables.PARALLEL_MIN_SIZE},
}
tables.TABLES["transformer_zero_sequence_ratio"] = {
    "basis": "product",
    "believed_to_match": "Not a code value: a typical industry figure as remembered, not from the NEC. Zero-sequence impedance of a delta-wye transformer as a share of its positive-sequence "
                         "impedance. Three-legged core delta-wye units run about 0.85 to 1.0. The high figure takes "
                         "0.85 (more ground-fault current), the lower figure takes 1.0. The maker's number governs.",
    "values": {"high figure": 0.85, "lower figure": 1.0},
}
tables.TABLES["common_interrupting_ratings"] = {
    "basis": "product",
    "believed_to_match": "Not a code value: maker's or catalog data as remembered, not from the NEC. Interrupting ratings in amps that breakers, switchboards, and fuses are commonly sold "
                         "with. A rating not on this list is usually a misread label. Not a code table.",
    "values": {"ratings in amps": [5000, 7500, 10000, 14000, 18000, 22000, 25000, 30000, 35000, 42000, 50000,
                                   65000, 85000, 100000, 125000, 150000, 200000, 300000]},
}

_FLOORS = tables.TABLES["fault_utility_floors"]["values"]
_PV = tables.TABLES["fault_primary_voltage_rules"]["values"]
_DOUBT = tables.TABLES["fault_kva_doubt"]["values"]
_ZD = tables.TABLES["fault_impedance_doubt"]["values"]
_MOT = tables.TABLES["motor_contribution_multiplier"]["values"]
TOL = float(tables.TABLES["transformer_impedance_tolerance"]["values"]["high figure, times nameplate impedance"])
MARGIN = float(tables.TABLES["fault_check_line"]["values"]["MARGINAL over, percent of rating"]) / 100.0
LIGHT = float(tables.TABLES["fault_lighting_winding_bound"]["values"]["times the three-phase figure"])
PCB_MIN = float(tables.TABLES["breaker_test_x_r"]["values"]["power circuit breaker, least rating, amps"])
LN_PRIMARY = tuple(_PV["line-to-neutral voltages of standard systems"])

# The contract's example.
EXAMPLE = {
    "phase": 3,
    "transformer_kva": 1500,
    "secondary_volts": 480,
    "percent_impedance": 5.75,
    "main_amps": 2000,
    "motor_load_amps": 400,
    "terminals_rating": 65000,
    "segments": [
        {"name": "MDP", "length_ft": 380, "material": "copper", "size": "600", "conduit": "steel", "sets": 4,
         "interrupting_rating": 65000},
        {"name": "PP-1", "length_ft": 40, "material": "copper", "size": "3/0", "conduit": "steel", "sets": 1,
         "interrupting_rating": 22000},
        {"name": "LP-1", "length_ft": 60, "material": "copper", "size": "1", "conduit": "steel", "sets": 1,
         "interrupting_rating": 10000},
    ],
}

TALK = [
    "Single-phase or three-phase?",
    "Is it one transformer, or a bank of three single-phase units? For a bank, give me the total kVA of all three.",
    "What size is the transformer, in kVA off the nameplate? Read me the number digit by digit: 150 and 1500 sound "
    "alike.",
    "What's the secondary voltage, in volts, line to line? On three-phase that's 208, 240, 480, or 600.",
    "What's the impedance on the nameplate, in percent, like 5.75? Read it to me digit by digit, with the decimal "
    "point. If you only have a utility letter with the fault current at the secondary, say so.",
    "What's the ampere rating of the main breaker or main fuse on the secondary, in amps? If there is no single "
    "main, the bus rating of the gear.",
    "In the City of Chicago, with a main over 1,200 A: is this main the building's service disconnect, the bus of a "
    "service with no single main, or below the service on a transformer the building owns?",
    "Can anything else feed this bus: a tie breaker that can close, a second transformer, a generator that runs in "
    "parallel? This works one source only.",
    "Do you have a letter from the utility with the available fault current? If not, leave it off and I run the "
    "transformer on an infinite bus, which is the highest it can be. Never make one up.",
    "If you have the letter: what does it give, and in what unit? MVA at the primary, kVA at the primary, amps at "
    "the primary with the primary voltage in volts line to line, or amps at this transformer's secondary? Does it "
    "name this transformer? Read me "
    "the three-phase maximum figure, or on single-phase the 240 V line-to-line figure, not the line-to-ground one. "
    "If it gives one maximum and doesn't say which fault, ask the utility. Does it give an X/R?",
    "How much motor load is on this transformer: the full-load amps, or the horsepower of each motor (three-phase "
    "only)? If you don't know, leave it off and I use the transformer full-load current as an estimate. If there "
    "are no motors, say 0 amps.",
    "Walk me down the feeders in order from the transformer. Is each board fed from the one before it? For each "
    "one: the name of the board at the end, the length in feet one way (not out and back), copper or aluminum, the "
    "wire size, how many parallel sets (one run is 1), and the raceway: EMT, rigid, IMC, PVC, MC cable, tray, "
    "whatever it is. Read every length back digit by digit.",
    "Is any stretch busway or close coupled, with no cable? Then I need no wire for that stretch.",
    "What's the interrupting rating on the gear at the transformer and at each board, in amps, off the label: its "
    "own rating at this system's voltage, not a series rating? Is it "
    "a molded case breaker, an insulated case breaker, a power circuit breaker (fused or unfused), or a fuse? "
    "Drawout is how it is mounted: which of those is it?",
]


# ---------------------------------------------------------------- small helpers
def kA(i: float) -> str:
    return f"{i / 1000.0:.1f} kA"


def amps(i: float) -> str:
    return f"{i:,.0f} A"


def given(d: dict, key: str) -> bool:
    """True when the user gave a value. Reads the key, so an empty optional is never flagged as unused."""
    return d.get(key) not in (None, "")


def flag(d: dict, key: str) -> bool:
    """A strict yes or no that defaults to no when the user didn't say. Used by the one-line study's own flags."""
    if not given(d, key):
        return False
    return yes_no(d.get(key), key)


def num(d: dict, key: str, lo=None, hi=None, why: str = "", positive: bool = False, kind=float):
    """need() with a range, and a line on what the slip probably was when the number is out of range."""
    try:
        return need(d, key, kind, minimum=lo, maximum=hi, positive=positive)
    except ValueError as exc:
        if str(exc).startswith("Missing") or not why:
            raise
        raise ValueError(f"{exc} {why}")


def _keys(d) -> list:
    return [str(k) for k in dict.keys(d)]


def refuse_taken_out(d, where: str = "") -> None:
    for k in _keys(d):
        if k in TAKEN_OUT:
            raise ValueError(f"Input '{k}'{where} is not one this calculator takes. It was taken out on purpose, "
                             f"because it could lower the fault current or lift a stop. {TAKEN_OUT[k]} Nothing was "
                             "calculated.")


def _refuse_keys(d, allowed, where: str) -> None:
    refuse_taken_out(d, where)
    extra = [k for k in _keys(d) if k not in allowed]
    if extra:
        raise ValueError(f"Input{'s' if len(extra) > 1 else ''} {', '.join(repr(k) for k in extra)}{where} "
                         f"{'are' if len(extra) > 1 else 'is'} not one this calculator takes. It takes "
                         f"{', '.join(allowed)} there. Nothing was calculated.")


def _words(raw) -> str:
    t = str(raw).strip().lower()
    for ch in "-_/,.;:()&+":
        t = t.replace(ch, " ")
    return " " + " ".join(t.split()) + " "


def _has(t: str, words) -> bool:
    return any(f" {w} " in t for w in words)


def _split(zmag: float, ratio: float) -> complex:
    rr = zmag / math.sqrt(1 + ratio * ratio)
    return complex(rr, rr * ratio)


def _zt(z: complex) -> str:
    return f"R {z.real:.6f}, X {z.imag:.6f}"


def source_phase(src: dict) -> int:
    """1 or 3, however the user said it, through the shared reader. A must-have: single-phase math is different."""
    need(src, "phase", str)
    return core_phase_of(src.get("phase"), "phase")


def _volts(src: dict, ph: int) -> float:
    """Secondary volts, line to line, 120 to 600. Three-phase is 208 or more and goes through line_to_line."""
    raw = src.get("secondary_volts")
    if isinstance(raw, str) and "/" in raw:
        big = max((number_from_text(p, "") or 0.0) for p in raw.replace("Y", "/").replace("y", "/").split("/"))
        raise ValueError(f"Input 'secondary_volts' is {raw!r}, which is two voltages. Give the line-to-line voltage "
                         f"as one number, the larger one: {fmt(big)}. Ask.")
    try:
        v = need(src, "secondary_volts", float)
    except ValueError as exc:
        if str(exc).startswith("Missing"):
            raise
        raise ValueError(f"{exc} Give the secondary voltage as one number in volts, line to line, like 480.")
    if not SEC_V_RANGE[0] <= v <= SEC_V_RANGE[1]:
        raise ValueError(f"Input 'secondary_volts' is {fmt(v)}. This calculator runs secondaries from 120 to 600 V, "
                         "line to line. If the user said 4800, they probably mean 480. Ask.")
    if ph == 3:
        v = line_to_line(v, ph, "secondary_volts")
        if v < 208:
            raise ValueError(f"A three-phase secondary of {fmt(v)} V is under 208. Give the line-to-line voltage: "
                             "208, 240, 480, or 600. Ask.")
    return v


def in_240_band(ph: int, v: float) -> bool:
    return ph == 3 and BAND_240[0] <= v <= BAND_240[1]


def _typical_xr_key(kva: float) -> str:
    if kva <= 75:
        return "75 kVA and under"
    if kva <= 300:
        return "over 75 through 300 kVA"
    if kva <= 750:
        return "over 300 through 750 kVA"
    if kva < 1500:
        return "over 750 and under 1500 kVA"
    if kva <= 2500:
        return "1500 through 2500 kVA"
    return "over 2500 kVA"


def _flc_column(v: float):
    """The motor table column for a three-phase system voltage, or None when the table has no column for it."""
    for col, lo, hi in (("200V", 199, 201), ("208V", 207, 209), ("230V", 220, 240), ("460V", 440, 480),
                        ("575V", 550, 600)):
        if lo <= v <= hi:
            return col
    return None


def _hp_value(raw):
    """A horsepower from the way the user writes it: 10, 7.5, "7-1/2", "1/2", "10 hp"."""
    if isinstance(raw, bool):
        return None
    if isinstance(raw, (int, float)):
        return float(raw)
    if isinstance(raw, str):
        t = raw.strip().lower()
        for tail in ("horsepower", "hp"):
            if t.endswith(tail):
                t = t[: -len(tail)].strip()
        return number_from_text(t, "")
    return None


class MotorAmps(float):
    """Motor full-load amps, carrying the share that comes from motors of 50 hp or more (they feed in at 6 times), and
    the largest single motor (the one-line study's motor feeder bound). Given as one figure in amps, the whole figure
    is taken as the largest motor."""

    def __new__(cls, value, big=0.0, largest=None, unsized=0.0):
        obj = float.__new__(cls, value)
        obj.big = float(big)
        obj.largest = float(value) if largest is None else float(largest)
        obj.unsized = float(unsized)   # amps given as one figure: how big those motors are is not known
        return obj


def motor_amps(r: Result, d: dict, where: str, v: float, ph: int, cap=None):
    """Motor full-load amps on `d`, as motor_load_amps or as motors_hp (a list, one per motor). None when neither.
    `cap` is the most the motors may be (1.5 times the transformer full-load at the source), in amps or horsepower."""
    a, h = given(d, "motor_load_amps"), given(d, "motors_hp")
    if a and h:
        raise ValueError(f"Motors on {where} were given two ways, motor_load_amps and motors_hp. Give one. Ask which "
                         "is right.")
    if a:
        val = need(d, "motor_load_amps", float, minimum=0)
        hi = cap if cap is not None else 20000.0
        if val > hi + 1e-9:
            if cap is not None:
                raise ValueError(f"A motor load of {fmt(val)} A is more than 1.5 times this transformer's "
                                 f"{cap / MOTOR_TIMES_FLA:,.1f} A full-load ({fmt(cap)} A). One of them is wrong. Check "
                                 "the transformer kVA first: a bank of three entered as one unit reads a third, and "
                                 "150 for 1500 is a dropped zero. Read both back and ask.")
            raise ValueError(f"A motor load of {fmt(val)} A on {where} is over {fmt(hi)} A. Read it back. Ask.")
        return MotorAmps(val, 0.0, unsized=val)
    if not h:
        return None
    if ph != 3:
        raise ValueError(f"Motors on {where} were given in horsepower. The motor table is three-phase only. On "
                         "single-phase give the motors' full-load amps off the nameplates as motor_load_amps. Ask.")
    col = _flc_column(v)
    if col is None:
        raise ValueError(f"The motor table has no column for {fmt(v)} V. Give the motors on {where} as "
                         "motor_load_amps, the full-load amps off the nameplates. Ask.")
    hps = d.get("motors_hp")
    if not isinstance(hps, list) or not hps:
        raise ValueError(f"motors_hp on {where} is a list, one horsepower per motor, like [10, 10, 25]. A total "
                         "horsepower reads the wrong full-load amps. Ask for each motor.")
    big_line = float(_MOT["a motor of this many hp or more"])
    parts, total, big = [], 0.0, 0.0
    for raw in hps:
        hp = _hp_value(raw)
        if hp is None or hp <= 0:
            raise ValueError(f"motors_hp on {where} has {raw!r}. Each motor is a horsepower, like 10, 7.5, or "
                             "\"7-1/2\". Ask.")
        key = f"{hp:g}"
        if hp > HP_MAX or key not in tables.TABLES["motor_flc_3ph"]["values"]:
            raise ValueError(f"There is no {key} hp row in the motor table here (1/2 through 200 hp). Give the motors "
                             f"on {where} as motor_load_amps, off the nameplates. Ask.")
        flc = float(tables.lookup("motor_flc_3ph", key, col))
        parts.append((key, flc))
        total += flc
        if hp >= big_line:
            big += flc
    r.use_table("motor_flc_3ph")
    largest = max(f for _, f in parts)
    r.step(f"Motors on {where}, from horsepower",
           f"full-load amps from the three-phase motor table, {col.replace('V', ' V')} column, added up",
           " + ".join(f"{k} hp {fmt(f)} A" for k, f in parts), f"{fmt(total)} A")
    if cap is not None and total > cap + 1e-9:
        raise ValueError(f"The motors on {where} add up to {fmt(total)} A from the horsepower table, more than 1.5 "
                         f"times this transformer's {cap / MOTOR_TIMES_FLA:,.1f} A full-load ({fmt(cap)} A). One of "
                         "them is wrong. Check the transformer kVA first: a bank of three entered as one unit reads a "
                         "third, and 150 for 1500 is a dropped zero. Ask.")
    return MotorAmps(total, big, largest)


def ways(ph: int) -> str:
    figure = ("the three-phase maximum figure off the letter, not the line-to-ground one" if ph == 3 else
              "the letter's 240 V line-to-line figure, not the 120 V line-to-neutral one")
    return ("Give it one way: utility_fault_mva (MVA at the primary), utility_fault_kva (kVA at the primary), "
            "utility_fault_amps with utility_primary_volts (amps at the primary and the primary volts line to line), "
            f"or utility_secondary_fault_amps (amps at this transformer's secondary), using {figure}.")


def _refuse_utility(text: str):
    raise ValueError(text + " " + LEAVE_OFF)


def _is_ln_primary(pv: float) -> bool:
    share = float(_PV["line-to-neutral match, within percent"]) / 100.0
    return any(abs(pv - x) <= share * x for x in LN_PRIMARY)


# ---------------------------------------------------------------- the source
def source(r: Result, src: dict, bus_motor_amps=None, *, full_motor_fallback=False) -> dict:
    """Transformer, utility, and motors at the secondary, both figures. Writes steps on r.

    `bus_motor_amps` is the one-line study's motors given on its buses: a list of motor amps, a number, or None.
    `full_motor_fallback` keeps that partial list for a separate heavy-motor check when the transformer
    full-load estimate governs at the worked multiplier.
    """
    refuse_taken_out(src)
    ph = source_phase(src)
    try:
        kva = need(src, "transformer_kva", float, positive=True)
    except ValueError as exc:
        if str(exc).startswith("Missing"):
            raise
        raise ValueError(f"{exc} Give the transformer size in kVA off the nameplate, like 1500.")
    if kva < KVA_RANGE[0]:
        raise ValueError(f"A transformer of {fmt(kva, 4)} kVA is under 3 kVA. That is most often MVA typed as kVA: "
                         f"{fmt(kva, 4)} MVA is {fmt(kva * 1000)} kVA. Give the size in kVA off the nameplate. Ask.")
    if kva > KVA_RANGE[1]:
        raise ValueError(f"A transformer of {fmt(kva)} kVA is over 5,000 kVA, past what this calculator covers. Read "
                         "the nameplate back. Ask.")
    v = _volts(src, ph)
    forms = [k for k in UTILITY_FORMS if given(src, k)]
    if len(forms) > 1:
        _refuse_utility("The utility figure was given more than one way: " + ", ".join(forms) + ". Give the one the "
                        "letter states, in the unit it states. " + ways(ph))
    letter_mode = forms == ["utility_secondary_fault_amps"]
    z = None
    if given(src, "percent_impedance") or not letter_mode:
        try:
            z = need(src, "percent_impedance", float, positive=True)
        except ValueError as exc:
            if str(exc).startswith("Missing"):
                raise ValueError("Missing input: percent_impedance. Ask for the impedance off the nameplate, in "
                                 "percent, like 5.75. Do not guess. With only a utility letter at the secondary and no "
                                 "nameplate, give utility_secondary_fault_amps instead.")
            raise ValueError(f"{exc} Give the nameplate impedance in percent, like 5.75.")
        if z < Z_RANGE[0]:
            raise ValueError(f"Percent impedance of {fmt(z, 4)} looks like a decimal. Give percent: {fmt(z * 100, 4)}. "
                             "Nameplates run about 1 to 8 percent. Ask.")
        if z > Z_RANGE[1]:
            raise ValueError(f"Percent impedance of {fmt(z, 4)} is over 15 percent. Nameplates run about 1 to 8 percent. "
                             "Read the nameplate back. Ask.")
    try:
        main = need(src, "main_amps", float, positive=True)
    except ValueError as exc:
        if str(exc).startswith("Missing"):
            raise ValueError("Missing input: main_amps. Ask for the ampere rating of the main breaker or main fuse on "
                             "the secondary, in amps. With no single main, the bus rating of the gear. Do not guess.")
        raise ValueError(f"{exc} Give the main's ampere rating, like 2000.")
    if not MAIN_RANGE[0] <= main <= MAIN_RANGE[1]:
        raise ValueError(f"A main of {fmt(main, 4)} A is outside 15 to 10,000 A. Give the main breaker's or main fuse's "
                         "ampere rating, in amps, off the label. Ask.")

    if ph == 3:
        vb, k, fla = v / SQRT3, 1, kva * 1000.0 / (v * SQRT3)
        r.step("Transformer full-load amps, three-phase", "FLA = kVA x 1000 / (V x 1.732)",
               f"{fmt(kva)} x 1000 / ({fmt(v)} x 1.732)", f"{fla:,.1f} A")
        vb_text = f"({fmt(v)} / 1.732)"
    else:
        vb, k, fla = v, 2, kva * 1000.0 / v
        r.step("Transformer full-load amps, single-phase", "FLA = kVA x 1000 / V",
               f"{fmt(kva)} x 1000 / {fmt(v)}", f"{fla:,.1f} A")
        vb_text = fmt(v)
    lo = " (the whole loop, out and back)" if ph == 1 else " (one conductor to neutral)"
    doubts, kva_doubts = [], []

    # ------------------------------------------------ the main against the transformer
    r.use_table("fault_kva_doubt")
    m_doubt = float(_DOUBT["main: MARGINAL over, times transformer full-load amps"])
    m_refuse = float(_DOUBT["main: refused over, times transformer full-load amps"])
    ratio = main / fla
    letter_checks = letter_mode and z is not None
    r.step("Main against the transformer (the kVA doubt)", "main amps / transformer full-load; over 2.5 times every "
           "check is MARGINAL at best, unless a secondary letter came with the nameplate impedance (then the letter is "
           "checked against the transformer instead); over 10 is refused (this pack's own lines)",
           f"{fmt(main)} / {fla:,.1f}", f"{ratio:.1f} times")
    if ratio > m_refuse + 1e-9:
        raise ValueError(f"A main of {fmt(main)} A is {ratio:.1f} times the {fla:,.1f} A full-load of a {fmt(kva)} kVA "
                         "transformer. Over 10 times, one of the two is wrong. Check the transformer kVA first: a bank "
                         "of three entered as one unit reads a third, and 150 for 1500 is a dropped zero. Then the "
                         "main's rating. Ask.")
    if ratio > m_doubt + 1e-9 and not letter_checks:
        kva_doubts.append({"what": f"the {fmt(main)} A main", "ratio": ratio, "kind": "main",
                           "letter_no_z": letter_mode})
        r.warn(f"The {fmt(main)} A main is {ratio:.1f} times the {fla:,.1f} A full-load of a {fmt(kva)} kVA "
               "transformer. A secondary main is sized near the full load, so the kVA is in doubt: one unit of a bank "
               "of three, or short a zero. Every interrupting check that would pass is MARGINAL. " + KVA_WAY_OUT
               + (" Give the nameplate impedance so the letter can be checked against it." if letter_mode else
                  " " + KVA_LETTER_WAY))

    r.use_table("typical_transformer_x_r")
    xkey = _typical_xr_key(kva)
    xr = float(tables.lookup("typical_transformer_x_r", xkey))
    r.step("Transformer X/R", "typical X/R by size, taken at the high end of the range", xkey, fmt(xr))

    zh = None
    if z is not None:
        r.use_table("transformer_impedance_tolerance")
        zh = z * TOL
        r.step("Impedance for the high figure", f"nameplate x {TOL:g}: always taken 10 percent low, the side that "
               "gives more fault current", f"{fmt(z, 4)} x {TOL:g}", f"{zh:.4f}%")
        r.use_table("fault_impedance_doubt")
        zline = float(_ZD["three-phase: in doubt over, percent" if ph == 3 else "single-phase: in doubt over, percent"])
        r.step("Impedance against the line for its phase (the impedance doubt)",
               f"over {fmt(zline)} percent on {'three' if ph == 3 else 'single'}-phase is in doubt: a slipped decimal "
               "cuts every figure by ten (this pack's own line)", f"{fmt(z, 4)} against {fmt(zline)}",
               "in doubt" if z > zline + 1e-9 else "at or under")
        if z > zline + 1e-9:
            doubts.append(("impedance", f"the impedance doubt: {fmt(z, 4)} percent is over {fmt(zline)} percent on "
                           f"{'three' if ph == 3 else 'single'}-phase. If the nameplate says {fmt(z / 10, 4)} percent, "
                           "every figure here is about ten times low"))

    # ------------------------------------------------ how the secondary is worked, with no connection asked
    if ph == 3 and not in_240_band(ph, v):
        r.step("Secondary worked as a grounded wye", "the line-to-ground fault of a grounded wye is worked at every "
               "point. On a true three-wire delta that fault does not exist, and the figure is a few percent heavy",
               "", "line to ground worked")
    elif ph == 3:
        r.use_table("fault_lighting_winding_bound")
        r.step("Three-phase at 220 to 250 V", f"may be a high-leg delta: the line-to-neutral fault on a lighting "
               f"winding is taken as a bound, {LIGHT:g} x the three-phase transformer-path figure, plus the motors", "",
               "lighting-winding bound")
    elif v >= 200:
        r.step("Single-phase at 200 V or more", "worked as a 120/240 center-tapped secondary, with its line-to-neutral "
               "fault", "", "center-tapped")
        r.warn("Single-phase at 200 V or more is worked as a 120/240 center-tapped secondary, with its line-to-neutral "
               "fault, the larger one near the transformer.")
    else:
        r.step("Single-phase under 200 V", "worked as a two-wire secondary: there is no neutral fault to work", "",
               "two-wire")

    # ------------------------------------------------ the utility
    pv_given, uxr_given = given(src, "utility_primary_volts"), given(src, "utility_x_r")
    form = forms[0] if forms else None
    if pv_given and form != "utility_fault_amps":
        _refuse_utility("utility_primary_volts goes only with utility_fault_amps, the fault amps at the primary. "
                        + ways(ph))
    if form == "utility_fault_amps" and not pv_given:
        _refuse_utility("Missing input: utility_primary_volts. Fault amps at the primary mean nothing without the "
                        "primary voltage. Ask for it in volts, line to line.")
    if uxr_given and form is None:
        _refuse_utility("utility_x_r goes with a utility figure, and none was given. Give the figure with it, or "
                        "leave utility_x_r off. " + ways(ph))
    uxr = None
    if uxr_given:
        uxr = need(src, "utility_x_r", float, positive=True)
        if not UTIL_XR_RANGE[0] <= uxr <= UTIL_XR_RANGE[1]:
            _refuse_utility(f"A utility X/R of {fmt(uxr, 4)} is outside 3 to 50. Utility X/R at a building service "
                            "runs about 5 to 30. Read the letter back.")
    uxr_used = None
    if form is not None:
        r.use_table("fault_utility_floors")
        if uxr is None:
            r.use_table("utility_x_r_default")
            uxr_used = float(tables.lookup("utility_x_r_default", "utility source X/R when none given"))
        else:
            uxr_used = uxr
    floor_times = float(_FLOORS["primary: times the transformer kVA"])
    floor_mv = float(_FLOORS["primary over 600 V, three-phase, kVA"] if ph == 3 else
                     _FLOORS["primary over 600 V, single-phase, kVA"])
    mv_word = "10 MVA on three-phase" if ph == 3 else "2 MVA on single-phase"

    util = util_high = sec = None
    pv = ia = None
    if form == "utility_fault_mva":
        mva = need(src, "utility_fault_mva", float)
        if mva <= 0:
            _refuse_utility(f"utility_fault_mva has to be over 0, got {fmt(mva, 4)}.")
        util = mva * 1000.0
        r.step("Utility fault at the primary, in kVA", "kVA = MVA x 1000", f"{fmt(mva, 4)} x 1000", f"{fmt(util)} kVA")
    elif form == "utility_fault_kva":
        util = need(src, "utility_fault_kva", float)
        if util <= 0:
            _refuse_utility(f"utility_fault_kva has to be over 0, got {fmt(util, 4)}.")
        r.step("Utility fault at the primary", "as given", "", f"{fmt(util)} kVA")
    elif form == "utility_fault_amps":
        pv = need(src, "utility_primary_volts", float)
        if pv < PRIMARY_KV_SLIP:
            _refuse_utility(f"A primary voltage of {fmt(pv, 4)} looks like kV: {fmt(pv, 4)} kV is {fmt(pv * 1000)} V. "
                            "Give the primary in volts, line to line.")
        if PRIMARY_LV_MAX < pv < PRIMARY_MV_MIN:
            _refuse_utility(f"A primary voltage of {fmt(pv)} V is between 600 and 2,000 V. A building bus runs 600 V "
                            "and under and a utility primary runs 2,400 V and up. Read the letter back.")
        if pv > PRIMARY_MV_MAX:
            _refuse_utility(f"A primary voltage of {fmt(pv)} V is over 38,000 V, past a building service. Read the "
                            "letter back.")
        ia = need(src, "utility_fault_amps", float)
        if ia <= 0 or ia > UTIL_AMPS_MAX:
            _refuse_utility(f"Fault amps at the primary of {fmt(ia, 4)} is outside over 0 to 200,000 A. Read the "
                            "letter back.")
        if pv <= PRIMARY_LV_MAX:
            if ph == 3:
                try:
                    pv = line_to_line(pv, ph, "utility_primary_volts")
                except ValueError as exc:
                    _refuse_utility(str(exc))
            same = float(_PV["same as the secondary, within percent"]) / 100.0
            r.use_table("fault_primary_voltage_rules")
            if abs(pv - v) <= same * v:
                _refuse_utility(f"The primary was given as {fmt(pv)} V, within 5 percent of the {fmt(v)} V secondary. "
                                f"{fmt(ia)} A at that voltage is the utility's figure at this transformer's secondary, "
                                "filed as a primary figure. It goes in utility_secondary_fault_amps, and "
                                "utility_primary_volts comes out.")
        if ph == 3:
            util = SQRT3 * pv / 1000.0 * ia
            r.step("Utility fault at the primary, in kVA, from your amps", "kVA = 1.732 x kV x A, primary volts taken "
                   "line to line", f"1.732 x {fmt(pv / 1000.0, 4)} x {fmt(ia)}", f"{fmt(util)} kVA")
        else:
            util = pv / 1000.0 * ia
            r.step("Utility fault at the primary, in kVA, from your amps", "kVA = kV x A (single-phase)",
                   f"{fmt(pv / 1000.0, 4)} x {fmt(ia)}", f"{fmt(util)} kVA")
        if ph == 3 and pv > PRIMARY_LV_MAX and _is_ln_primary(pv):
            r.use_table("fault_primary_voltage_rules")
            util_high = util * SQRT3
            r.step("Primary voltage that could be line to neutral",
                   f"{fmt(pv)} V is within 1 percent of the line-to-neutral voltage of a standard wye system, so it "
                   "could be either. The lower figure uses it as given. The high figure works it as line to neutral: "
                   "utility kVA x 1.732. " + MVA_WORDS.rstrip("."),
                   f"{fmt(util)} x 1.732", f"{fmt(util_high)} kVA for the high figure")
            r.warn(f"A primary of {fmt(pv)} V could be line to neutral. The lower figure took it as line to line "
                   f"({fmt(util)} kVA) and the high figure as line to neutral ({fmt(util_high)} kVA). Ask the utility "
                   "which it is. The high figure never passes the infinite bus. " + MVA_WORDS)
    elif form == "utility_secondary_fault_amps":
        sec = need(src, "utility_secondary_fault_amps", float)
        if sec < LETTER_RANGE[0]:
            _refuse_utility(f"A secondary fault of {fmt(sec, 4)} A is under 1,000 A. That reads like kA: "
                            f"{fmt(sec, 4)} kA is {fmt(sec * 1000)} A. Give it in amps.")
        if sec > LETTER_RANGE[1]:
            _refuse_utility(f"A secondary fault of {fmt(sec)} A is over 300,000 A. Read the letter back.")
        least = float(_FLOORS["secondary letter: times the transformer full-load amps"]) * fla
        r.step("Letter against 7 times the transformer full-load", "a lower figure would mean over 15 percent "
               "impedance in all (this pack's own line)", f"{fmt(sec)} A against 7 x {fla:,.1f} = {amps(least)}",
               "at or over" if sec >= least else "under, refused")
        if sec < least:
            _refuse_utility(f"The letter's {fmt(sec)} A at the secondary is under 7 times this transformer's "
                            f"{fla:,.1f} A full-load, {amps(least)}. That would mean over 15 percent impedance in "
                            "all, which no service has. Most often it is a primary figure, a line-to-ground figure, or "
                            "a different transformer.")

    isc_inf = isc_inf_h = None
    zt_l = zt_h = None
    if z is not None:
        isc_inf = fla / (z / 100.0)
        isc_inf_h = fla / (zh / 100.0)
        zt_l, zt_h = _split(vb / isc_inf, xr), _split(vb / isc_inf_h, xr)
        r.step("Lower figure at the terminals, nameplate impedance, infinite bus", "Isc = FLA / (Z% / 100)",
               f"{fla:,.1f} / ({fmt(z, 4)} / 100)", amps(isc_inf))
        r.step("High figure at the terminals from the transformer, infinite bus", "Isc = FLA / (Z% / 100)",
               f"{fla:,.1f} / ({zh:.4f} / 100)", amps(isc_inf_h))
        r.step("Transformer impedance in ohms" + lo, "Z = Vbase / Isc, R = Z / square root of (1 + X/R squared), "
               "X = R x X/R", f"{vb_text} / {isc_inf:,.0f} and {vb_text} / {isc_inf_h:,.0f}, X/R {fmt(xr)}",
               f"lower {_zt(zt_l)}; high {_zt(zt_h)} ohms")

    level = None   # the utility level, given or implied, in kVA; None for an infinite bus
    zu_l = zu_h = None
    if sec is not None:
        xs = max(uxr_used, xr)
        r.step("X/R at the terminals with a letter", "the larger of the letter's X/R (15 when not given) and the "
               "transformer's typical X/R", f"{fmt(uxr_used)} against {fmt(xr)}", fmt(xs))
        zs = _split(vb / sec, xs)
        r.step("Lower figure at the terminals: the utility's letter", "the letter's secondary amps, used as given",
               amps(sec), amps(sec))
        r.step("Letter ohms" + lo, "Z = Vbase / Isc, split at the X/R above",
               f"{vb_text} / {sec:,.0f}, X/R {fmt(xs)}", f"{abs(zs):.6f} ohms, {_zt(zs)}")
        zs_l = zs
        if z is not None:
            left = abs(zs) - abs(zt_l)
            zu = _split(max(0.0, left), xs)
            level = v * v / left / 1000.0 if left > 1e-12 else None
            need_kva = float(_FLOORS["secondary letter with impedance: implied utility, times the transformer kVA"]) * kva
            r.step("Utility level the letter implies, behind the transformer",
                   "kVA = V squared / (letter ohms - nameplate transformer ohms) / 1000, against at least 10 times the "
                   "transformer kVA (this pack's own line)",
                   f"{fmt(v)} x {fmt(v)} / ({abs(zs):.6f} - {abs(zt_l):.6f}) / 1000, against {fmt(need_kva)} kVA",
                   ("no utility impedance left: the letter is at or over the nameplate infinite bus" if level is None
                    else f"{fmt(level)} kVA, {level / kva:.0f} times the kVA, "
                    + ("at or over" if level >= need_kva else "under, refused")))
            if level is not None and level < need_kva:
                _refuse_utility(f"The letter's {fmt(sec)} A at the secondary, with a {fmt(z, 4)} percent nameplate, "
                                f"means a utility of about {level / 1000.0:,.1f} MVA at the primary, under 10 times the "
                                f"{fmt(kva)} kVA transformer. That is too weak to be real. Most often the letter is for "
                                "another transformer, or the figure is a line-to-ground one.")
            cand = zu + zt_h
            use_cand = abs(cand) < abs(zs)
            zs_h = cand if use_cand else zs
            zu_l = zu_h = zu
            r.step("High figure at the terminals with a letter", "the larger current of the letter and the implied "
                   "utility in series with 0.90 x the nameplate impedance",
                   f"letter {amps(sec)} against {vb_text} / |{_zt(cand)}| = {amps(vb / abs(cand))}",
                   f"{amps(vb / abs(zs_h))}, " + ("the implied utility on 0.90 x the impedance" if use_cand else
                                                   "the letter"))
            r.use_table("fault_letter_doubt")
            line = float(tables.TABLES["fault_letter_doubt"]["values"]
                         ["kVA doubt over, times the transformer's own infinite-bus figure on 0.90 x Z"])
            over_inf = sec > isc_inf_h * line + 1e-6
            r.step("Letter against the transformer's own infinite-bus figure (the kVA doubt)",
                   f"the letter over this transformer's own infinite-bus figure on 0.90 x the nameplate impedance, "
                   f"against the {line:g} times line: over it, the kVA or the impedance entered is not the nameplate's, "
                   "or the letter is for another transformer; a letter on a utility's minimum impedance runs up to "
                   "about a third over (this pack's own line)",
                   f"{amps(sec)} / {amps(isc_inf_h)} = {sec / isc_inf_h:.2f} times, against {line:g}",
                   f"{sec / isc_inf_h:.2f} times: " + ("over the line, the kVA doubt" if over_inf else
                                                       "over the figure, under the line, a warning"
                                                       if sec > isc_inf_h * 1.0001
                                                       else "at or under the figure"))
            # The main is switched off only when the letter rules out a bank three times the size: a transformer of
            # three times the kVA at the same impedance would imply a utility under the 10 times floor for this letter.
            left3 = abs(zs) - abs(zt_l) / 3.0
            level3 = v * v / left3 / 1000.0 if left3 > 1e-12 else None
            rules_out = level3 is not None and level3 < float(
                _FLOORS["secondary letter with impedance: implied utility, times the transformer kVA"]) * 3.0 * kva
            r.step("Does the letter rule out a bank three times the size?",
                   "a transformer of 3 x the kVA at the same impedance would need a utility of V squared / (letter ohms "
                   "- its ohms) / 1000; under 10 times its kVA it is ruled out, and only then is the main not checked",
                   f"{fmt(v)} x {fmt(v)} / ({abs(zs):.6f} - {abs(zt_l) / 3.0:.6f}) / 1000 against "
                   f"{fmt(30 * kva)} kVA",
                   ("ruled out: the main is not checked" if rules_out else
                    "not ruled out: the main is checked as if no letter were given"))
            if not rules_out and ratio > m_doubt + 1e-9:
                kva_doubts.append({"what": f"the {fmt(main)} A main", "ratio": ratio, "kind": "main",
                                   "letter_no_z": False})
                r.warn(f"The {fmt(main)} A main is {ratio:.1f} times the {fla:,.1f} A full-load. " + LETTER_CANNOT)
            if sec > isc_inf_h * 1.0001 and not over_inf:
                r.warn(f"The letter's {amps(sec)} is more than this transformer gives on an infinite bus even with its "
                       f"impedance taken 10 percent low, {amps(isc_inf_h)}. It is used as given, since it is higher. "
                       "Utilities often write a letter on their own minimum impedance: ask what impedance it was "
                       "written on, and run at that. Read the letter back: it may be for another transformer.")
            if over_inf:
                kva_doubts.append({"what": f"the letter's {amps(sec)}", "ratio": sec / isc_inf_h, "kind": "letter",
                                   "inf": isc_inf_h})
                r.warn(f"The letter's {amps(sec)} is more than this transformer gives on an infinite bus even with its "
                       f"impedance taken 10 percent low, {amps(isc_inf_h)}. It is used as given, since it is higher, "
                       "and every interrupting check that would pass is MARGINAL. " + LETTER_DOUBT)
        else:
            zs_h = zs
            r.step("Percent impedance (none given)", "the letter gives the three-phase figure for both; the unbalanced "
                   "fault is worked as a bound, with the transformer's own share taken as nothing", "", "bounds")
    else:
        if util is not None:
            uh = util_high if util_high is not None else util
            zu_l = _split(v * v / (util * 1000.0), uxr_used)
            zu_h = _split(v * v / (uh * 1000.0), uxr_used)
            level = util
            r.step("Utility X/R" + (" (none given)" if uxr is None else ""),
                   "typical utility X/R, high end" if uxr is None else "off the letter", "", fmt(uxr_used))
            r.step("Utility impedance at the secondary, in series", "Zu = V squared / (utility kVA x 1000)",
                   f"{fmt(v)} x {fmt(v)} / ({fmt(util)} x 1000)" +
                   (f"; high: {fmt(v)} x {fmt(v)} / ({fmt(uh)} x 1000)" if util_high is not None else ""),
                   f"lower {abs(zu_l):.6f}, high {abs(zu_h):.6f} ohms, X/R {fmt(uxr_used)}")
            mv = form == "utility_fault_amps" and pv > PRIMARY_LV_MAX
            if form == "utility_fault_amps" and not mv:
                pfla = kva * 1000.0 / (pv * SQRT3) if ph == 3 else kva * 1000.0 / pv
                ia_floor = floor_times * pfla
                r.step("Primary fault amps against the floor", "at least 10 times the transformer's primary full-load "
                       "amps: a weaker bus would sag about 6 percent at full load (this pack's own line)",
                       f"{fmt(ia)} A against 10 x {pfla:,.1f} = {amps(ia_floor)}",
                       "at or over" if ia >= ia_floor - 1e-9 else "under, refused")
                if ia < ia_floor - 1e-9:
                    _refuse_utility(f"Fault amps of {fmt(ia)} at the {fmt(pv)} V primary are under {amps(ia_floor)}, "
                                    f"10 times the transformer's {pfla:,.1f} A primary full-load. A bus that weak "
                                    "would sag about 6 percent at full load. Most often it is kA typed as amps or a "
                                    "figure from somewhere else.")
            else:
                need_kva = floor_times * kva
                r.step("Utility figure against the floor", "at least 10 times the transformer kVA (a weaker supply would "
                       "sag about 6 percent at full load); amps at a primary voltage are held to the same floor as the "
                       "same figure in MVA (this pack's own line)", f"{fmt(util)} kVA against {fmt(need_kva)} kVA",
                       "at or over" if util >= need_kva - 1e-9 else "under, refused")
                if util < need_kva - 1e-9:
                    why = []
                    if util < floor_times * kva - 1e-9:
                        why.append(f"under 10 times the {fmt(kva)} kVA transformer ({fmt(floor_times * kva)} kVA)")
                    _refuse_utility(f"The utility figure works out to {util / 1000.0:,.2f} MVA at the primary, "
                                    + " and ".join(why) + ". That is too weak to be real. Most often it went in under "
                                    "the wrong unit, or it is the line-to-ground figure.")
        else:
            zu_l = zu_h = complex(0.0, 0.0)
            r.step("Utility (none given)", "primary taken as an infinite bus: no utility impedance, the most fault "
                   "current this transformer can deliver", "", "0 ohms")
        zs_l, zs_h = zt_l + zu_l, zt_h + zu_h
        if util is not None:
            r.step("Terminals with the utility in series", "Isc = Vbase / |Zt + Zu|",
                   f"lower {vb_text} / {abs(zs_l):.6f}, high {vb_text} / {abs(zs_h):.6f}",
                   f"lower {amps(vb / abs(zs_l))}, high {amps(vb / abs(zs_h))} from the transformer")

    udoubt_line = float(_FLOORS["utility doubt under, times the transformer kVA"])
    utility_doubt = level is not None and z is not None and level < udoubt_line * kva - 1e-9
    if level is not None:
        r.step("Utility level against 50 times the kVA (the utility doubt)", "under 50 times, every point is also "
               "worked on an infinite bus, and a point that comes out better with the utility figure is MARGINAL at "
               "best (this pack's own line)", f"{fmt(level)} kVA / {fmt(kva)} kVA", f"{level / kva:.0f} times, "
               + ("under: also worked on an infinite bus" if utility_doubt else "at or over"))

    # ------------------------------------------------ motors, added at every point at full value
    r.use_table("motor_contribution_multiplier")
    if given(src, "motor_multiplier"):
        mult = need(src, "motor_multiplier", float, positive=True)
        if mult < MULT_RANGE[0]:
            raise ValueError(f"A motor multiplier of {fmt(mult, 4)} is under 4. It can only raise the figure: 4 is the "
                             "common estimate and big motors run 5 to 6. Leave it off to use 4. Ask.")
        if mult > MULT_RANGE[1]:
            raise ValueError(f"A motor multiplier of {fmt(mult, 4)} is over 10. Motors feed about 4 to 6 times their "
                             "full-load amps. Read it back. Ask.")
    else:
        mult = float(_MOT["times connected motor full-load amps"])
    big_mult = max(float(_MOT["times full-load amps for those motors"]), mult)
    cap = MOTOR_TIMES_FLA * fla
    src_motor = motor_amps(r, src, "the transformer", v, ph, cap=cap)
    if isinstance(bus_motor_amps, (list, tuple)):
        bus_total = MotorAmps(sum(bus_motor_amps), sum(getattr(x, "big", 0.0) for x in bus_motor_amps),
                              unsized=sum(getattr(x, "unsized", 0.0) for x in bus_motor_amps))
    elif bus_motor_amps is not None:
        bus_total = MotorAmps(bus_motor_amps, getattr(bus_motor_amps, "big", 0.0),
                              unsized=getattr(bus_motor_amps, "unsized", 0.0))
    else:
        bus_total = None
    motor_note, motor_defaulted = "", False
    if src_motor is None and (bus_total is None or full_motor_fallback):
        motor, motor_defaulted = MotorAmps(fla, 0.0), True
        if full_motor_fallback:
            r.step("Motor load (partial list)", "the transformer full-load estimate covers the listed contribution "
                   "at the worked multiplier. Check motor sizes separately", "", f"{fla:,.1f} A")
            motor_note = ", partial motor list so the whole transformer full-load was counted"
        else:
            r.step("Motor load (none given)", "the whole transformer full-load is counted as motors, the high side; the "
                   "answer shows the duty with no motors beside it", f"{fla:,.1f}", f"{fla:,.1f} A")
            motor_note = ", none given so the whole transformer full-load was counted"
    elif src_motor is None:
        motor = bus_total
        r.step("Motor load", "sum of the motor loads given on the buses", "", f"{fmt(motor)} A")
        motor_note = ", the sum given on the buses"
    elif bus_total is None or _fed(bus_total, mult, big_mult) <= _fed(src_motor, mult, big_mult) + 1e-9:
        # Compared by the current each feeds into a fault (6 times for a motor of 50 hp or more), never by plain
        # amps: a 100 hp motor on a board feeds more than a slightly larger figure of small motors at the source.
        motor = src_motor
    else:
        motor = bus_total
        r.step("Motor load", "the larger of what the transformer total and the sum on the buses feed into a fault "
               "(4 times their amps, 6 times for a motor of 50 hp or more)",
               f"{fmt(src_motor)} A feeding {fmt(_fed(src_motor, mult, big_mult))} A against {fmt(bus_total)} A "
               f"feeding {fmt(_fed(bus_total, mult, big_mult))} A", f"{fmt(motor)} A, the sum on the buses")
        r.warn(f"The motors on the buses, {fmt(bus_total)} A, feed more into a fault than the {fmt(src_motor)} A given "
               "for the transformer. I used the larger. Read both back.")
        motor_note = ", the sum on the buses (feeds more than the transformer figure)"
    if motor > cap + 1e-9:
        raise ValueError(f"A motor load of {fmt(motor)} A is more than 1.5 times this transformer's {fla:,.1f} A "
                         f"full-load ({fmt(cap)} A). One of them is wrong. Check the transformer kVA first: a bank of "
                         "three entered as one unit reads a third. Read both back and ask.")
    if motor > fla * 1.0001:
        r.warn(f"Motor load of {fmt(motor)} A is more than the transformer full-load of {fla:,.0f} A. It runs as "
               "given, since it raises the figure. Read it back.")
    big = getattr(motor, "big", 0.0)
    m_isc = _fed(motor, mult, big_mult)
    if motor > 0:
        if big > 0:
            r.step("Motor contribution, added at full value at every point (not reduced by the feeders)",
                   f"motors of 50 hp or more x {big_mult:g}, the rest x {mult:g}",
                   f"{big_mult:g} x {fmt(big)} + {mult:g} x {fmt(float(motor) - big)}", amps(m_isc))
        else:
            r.step("Motor contribution, added at full value at every point (not reduced by the feeders)",
                   "motors = multiplier x motor full-load amps", f"{mult:g} x {fmt(motor)}", amps(m_isc))
    else:
        r.step("Motor contribution", "your motor load is 0: no motors on this transformer, by your numbers", "", "0 A")
        r.warn("No motor contribution is counted, because you said there are no motors on this transformer. If any "
               "motor runs on it, give its full-load amps. Motors feed the fault.")
        motor_note = ", none, by your numbers"

    out = {"phase": ph, "k": k, "kva": kva, "v": v, "z": z, "z_high": zh, "xr": xr, "main": main,
           "util": util, "util_high": util_high, "sec": sec, "vb": vb, "vb_text": vb_text, "fla": fla,
           "isc_inf": isc_inf, "isc_inf_h": isc_inf_h, "motor": motor, "motor_big": big,
           "motor_given": not motor_defaulted, "motor_defaulted": motor_defaulted,
           "motor_note": motor_note, "mult": mult, "motor_isc": m_isc, "zs_l": zs_l, "zs_h": zs_h,
           "zt_l": zt_l, "zt_h": zt_h, "zu_l": zu_l, "zu_h": zu_h, "level": level, "utility_doubt": utility_doubt,
           "uxr_used": uxr_used, "letter_settles": _letter_settles(v, vb, kva, zt_l) if (z is not None and sec is None)
           else None,
           "ln": False, "lg": False, "ln_bound": False, "lg_bound": False,
           "light": in_240_band(ph, v), "doubts": doubts, "kva_doubts": kva_doubts}
    if kva_doubts:
        doubts.append(("kva", ""))

    # ------------------------------------------------ unbalanced fault setup
    if ph == 1 and v >= 200:
        if z is not None:
            r.use_table("single_phase_half_winding_factors")
            _set_half_winding(out)
            out["ln"] = True
            r.step("Line-to-neutral source ohms, half winding (120 V side)",
                   "Zn = (1.5 x Rt + Ru) / 4 + j (1.2 x Xt + Xu) / 4, full-loop ohms referred to the half winding", "",
                   f"lower {_zt(out['zn_l'])}; high {_zt(out['zn_h'])} ohms")
        else:
            out["ln_bound"] = True
            r.step("Line-to-neutral bound with a letter and no impedance", "the whole source referred through the half "
                   "winding: (V / 2) / |Zs / 4 + wire out and back|, twice the letter at the terminals", "", "bound")
    if ph == 3 and not out["light"]:
        if z is not None:
            r.use_table("transformer_zero_sequence_ratio")
            kh = float(tables.lookup("transformer_zero_sequence_ratio", "high figure"))
            kl = float(tables.lookup("transformer_zero_sequence_ratio", "lower figure"))
            out.update(lg=True, z0_l=kl * zt_l, z0_h=kh * zt_h)
            r.step("Zero-sequence at the terminals, for line to ground", "Z0 = k x transformer impedance; the utility's "
                   "zero-sequence is left out, an upper bound", f"high: {kh:g} x ({_zt(zt_h)}); lower: {kl:g} x "
                   f"({_zt(zt_l)})", f"high {_zt(out['z0_h'])}; lower {_zt(out['z0_l'])} ohms")
        else:
            out["lg_bound"] = True
            r.step("Line-to-ground bound with a letter and no impedance", "the transformer's zero-sequence taken as "
                   "nothing: 3 x Vbase / |2 x Z1 + feeders|, 1.5 times the letter at the terminals", "", "bound")

    # ------------------------------------------------ the same source on an infinite bus, and with no motors
    if utility_doubt:
        inf = dict(out, zs_l=zt_l, zs_h=zt_h, zu_l=complex(0.0, 0.0), zu_h=complex(0.0, 0.0), utility_doubt=False,
                   motor_defaulted=False, sec=None, util=None)
        if inf["ln"]:
            _set_half_winding(inf)
        out["inf_src"] = inf
    if motor_defaulted:
        out["nomotor_src"] = dict(out, motor_isc=0.0, utility_doubt=False, motor_defaulted=False, inf_src=None)
    # Motors given as one figure in amps: how big they are is not known. The heavy end takes them all as motors of
    # 50 hp or more, at the 6 times the horsepower list uses for those; the figure as worked is the light end.
    # The transformer estimate and listed motors are alternatives. Compare their contributions
    # independently at the heavy end instead of adding a motor increment to the full transformer.
    listed = bus_total if full_motor_fallback and bus_total is not None else motor
    unsized = float(getattr(listed, "unsized", 0.0))
    heavy = _fed(listed, mult, big_mult) + (big_mult - mult) * unsized
    # On a single-phase source no motor is 50 hp or more, so motors in amps are worked at the 4 times figure only.
    if heavy > m_isc + 1e-9 and ph == 3:
        out["heavy_src"] = dict(out, motor_isc=heavy, utility_doubt=False,
                                inf_src=None, nomotor_src=None, heavy_src=None, light_src=None)
        if full_motor_fallback:
            out["motor_note"] += (f" ({amps(m_isc)}). The listed motors alone could contribute {amps(heavy)} "
                                  "if the unknown sizes are 50 hp or more")
        r.step("Motors given in amps, worked both ways",
               ("Compare the full-transformer estimate with the listed motors alone. " if full_motor_fallback else "")
               + f"Unknown motor sizes at {mult:g} times or as motors of 50 hp or more at {big_mult:g} times",
               (f"Transformer {amps(m_isc)} against listed {amps(_fed(listed, mult, big_mult))} + "
                f"({big_mult:g} - {mult:g}) x {fmt(unsized)}" if full_motor_fallback else
                f"{mult:g} x {fmt(unsized)} against {big_mult:g} x {fmt(unsized)}"),
               f"{amps(m_isc)} and {amps(out['heavy_src']['motor_isc'])} of motor contribution")
    # The line-to-neutral fault on a center-tapped winding depends on the winding. At 167 kVA and over the published
    # table gives 0.50 X of the full winding (1.0 on the half winding's base): that is the light end, beside the
    # 0.30 X the calculator works for every size (an interlaced winding), the heavy end. Under 167 kVA one figure.
    hw = tables.TABLES["single_phase_half_winding_factors"]["values"]
    if out["ln"] and kva >= float(hw["light end from, kVA"]) - 1e-9:
        fr = float(hw["R multiplier"])
        fxl = float(hw["X multiplier, 167 kVA and over, light end"])
        light = dict(out, utility_doubt=False, inf_src=None, nomotor_src=None, heavy_src=None, light_src=None)
        for key, zt, zu in (("zn_h", out["zt_h"], out["zu_h"]), ("zn_l", out["zt_l"], out["zu_l"])):
            light[key] = complex(fr * zt.real + zu.real, fxl * zt.imag + zu.imag) / 4.0
        out["light_src"] = light
        r.step("Line to neutral on the half winding, the light end (167 kVA and over)",
               "Zn = (1.5 x Rt + Ru) / 4 + j (2.0 x Xt + Xu) / 4: 0.375 R and 0.50 X of the full winding, the "
               "published figure at 167 kVA and over; the heavy end is 0.30 X, an interlaced winding", "",
               f"lower {_zt(light['zn_l'])}; high {_zt(light['zn_h'])} ohms")
    return out


def _fed(m, mult: float, big_mult: float) -> float:
    """The current a motor load feeds into a fault: its 50 hp and over share at big_mult, the rest at mult."""
    big = getattr(m, "big", 0.0)
    return mult * (float(m) - big) + big_mult * big


def _set_half_winding(s: dict) -> None:
    fr = float(tables.lookup("single_phase_half_winding_factors", "R multiplier"))
    fx = float(tables.lookup("single_phase_half_winding_factors", "X multiplier"))
    zt_l, zt_h, zu_l, zu_h = s["zt_l"], s["zt_h"], s["zu_l"], s["zu_h"]
    s["zn_l"] = complex(fr * zt_l.real + zu_l.real, fx * zt_l.imag + zu_l.imag) / 4.0
    s["zn_h"] = complex(fr * zt_h.real + zu_h.real, fx * zt_h.imag + zu_h.imag) / 4.0


# ---------------------------------------------------------------- one run of wire
def material(f: dict) -> str:
    need(f, "material", str)
    try:
        return tables.mat(f["material"])
    except ValueError:
        raise ValueError(f"Input 'material' should be copper or aluminum, got {f['material']!r}. Ask the user.")


def size(f: dict, m: str = "cu") -> str:
    s = str(need(f, "size", str)).strip()
    if s not in tables.TABLES["impedance_" + m]["values"]:
        raise ValueError(f"Input 'size' should be a wire size in the impedance table, like 12, 3/0, or 500, got "
                         f"{f.get('size')!r}. Ask.")
    return s


def size_short(s: str) -> str:
    return s if (s in tables.KCMIL_SIZES or "/" in s) else f"#{s}"


def size_name(s: str) -> str:
    if s in tables.KCMIL_SIZES:
        return f"{s} kcmil"
    return s if "/" in s else f"#{s}"


def mat_name(m: str) -> str:
    return "Cu" if m == "cu" else "Al"


def conduit(f: dict):
    """(fault column, drop column, the user's words). The word is read by the pack's one reader, methods.resolve. Only steel
    raceway takes the steel column for the fault: EMT, IMC, rigid (coated or not), or steel pipe. Every other kind takes
    the PVC column, the lower impedance. For voltage drop, a nonmetallic raceway reads the PVC column and every other
    kind the steel column, the higher."""
    raw = need(f, "conduit", str)
    m = methods.resolve(raw, "conduit")
    if m.kind in methods.METAL_RIGID:
        return "steel", "steel", raw.strip()
    return "pvc", ("pvc" if m.kind in methods.NONMETALLIC_RACEWAY else "steel"), raw.strip()


def run_label(length, sets, m, s, col) -> str:
    wire = f"{sets}x{size_short(s)}" if sets > 1 else size_short(s)
    return f"{fmt(length)} ft, {wire} {mat_name(m)}, {'steel' if col == 'steel' else 'PVC col.'}"


def feeder(r: Result, f: dict, where: str, src: dict, for_drop: bool = False) -> dict:
    """One feeder as R and X in ohms, warm (75 C) for the lower figure and cold (25 C) for the high one.

    Length is one-way; single-phase counts it out and back. R_vd and X_vd are the per-1000 ft values the one-line
    study uses for voltage drop. Writes the kVA doubt onto src when this feeder is too big for the transformer.
    """
    length = need(f, "length_ft", float, minimum=0)
    if length > MAX_RUN_FT:
        raise ValueError(f"The feeder to {where} is {fmt(length)} ft. That is over {fmt(MAX_RUN_FT)} ft, longer than a "
                         f"building feeder runs. Is there an extra zero ({fmt(length / 10)} ft)? The length is one "
                         "way. Read it back. Ask.")
    m = material(f)
    s = size(f, m)
    col, drop_col, words = conduit(f)
    local_codes.uses(method=words, material=m, size=s, length_ft=length, use="feeder", volts=src.get("v"),
                     where=f"the feeder to {where}", circuit="power")   # the town reads the user's word, never a column
    if not given(f, "sets"):
        raise ValueError(f"Missing input: sets for the feeder to {where}. Ask how many parallel sets. One run is 1.")
    sets = need(f, "sets", int, positive=True)
    if sets > MAX_SETS:
        raise ValueError(f"The feeder to {where} has {sets} parallel sets, over {MAX_SETS}. That is bus duct "
                         "territory. Read it back. Ask.")
    if length > LONG_RUN_FT:
        r.warn(f"The feeder to {where} is {fmt(length)} ft one way. That is a long run. If it is really "
               f"{fmt(length / 10)} ft, an extra zero drops every fault figure past it a long way. Read it back.")
    r.use_table("ampacity_" + m)
    r.use_table("fault_kva_doubt")
    amp75 = tables.ampacity(m, s, "75C") * sets
    ratio = amp75 / src["fla"]
    wire = f"{sets} sets of {size_name(s)}" if sets > 1 else size_name(s)
    r.step(f"Feeder to {where} against the transformer (the kVA doubt)",
           "75 C ampacity x sets / transformer full-load; over 5 times every check is MARGINAL at best unless a "
           "secondary letter was given, over 10 is refused (this pack's own lines)",
           f"{fmt(amp75 / sets)} x {sets} / {src['fla']:,.1f}", f"{ratio:.1f} times")
    big = (f"The feeder to {where} ({wire} {mat_name(m)}) carries {fmt(amp75)} A at 75 C, {ratio:.1f} times the "
           f"{src['fla']:,.1f} A full-load of a {fmt(src['kva'])} kVA transformer.")
    if ratio > float(_DOUBT["feeder: refused over, times transformer full-load amps"]) + 1e-9:
        raise ValueError(big + " Over 10 times, one of the two is wrong. Check the transformer kVA first: 150 for 1500 "
                         "is a dropped zero, and a bank of three entered as one unit reads a third. Then the wire size "
                         "and sets. Ask.")
    if ratio > float(_DOUBT["feeder: MARGINAL over, times transformer full-load amps"]) + 1e-9 and src["sec"] is None:
        src["kva_doubts"].append({"what": f"the feeder to {where}", "ratio": ratio, "kind": "feeder"})
        if not any(d[0] == "kva" for d in src["doubts"]):
            src["doubts"].append(("kva", ""))
        r.warn(big + " Over 5 times, the kVA is in doubt: a dropped zero puts every figure here about ten times low. "
               "Every interrupting check that would pass is MARGINAL. " + KVA_WAY_OUT + " " + KVA_LETTER_WAY)
    r.use_table("impedance_" + m)
    R75, X = tables.impedance(m, s, col)
    R25, _ = tables.impedance(m, s, col, temp_c=25.0)
    R_vd, X_vd = tables.impedance(m, s, drop_col)
    col_name = "steel" if col == "steel" else "PVC"
    if col == "steel":
        why = f"\"{words}\" is steel raceway, so the steel column"
    else:
        why = (f"\"{words}\" has no impedance column of its own in the table (the steel column is for EMT, IMC, rigid, RMC, GRC), so the PVC column, the lower "
               "impedance, which leans the fault high")
    if for_drop and drop_col != col:
        why += "; the voltage drop uses the steel column, the higher impedance, so the drop leans high"
    r.step(f"Raceway for the feeder to {where}", why, f"{col_name}: R {R75}, X {X} per 1000 ft",
           f"{col_name} column for the fault" + (", steel column for the drop" if for_drop and drop_col != col else ""))
    k = src["k"]
    path = f"{k} x " if k > 1 else ""
    r75 = k * R75 * length / 1000.0 / sets
    r25 = k * R25 * length / 1000.0 / sets
    xs = k * X * length / 1000.0 / sets
    r.step(f"Feeder to {where}: {fmt(length)} ft one way, {wire} {mat_name(m)}, {col_name} column"
           + (" (single-phase, counted out and back)" if k > 1 else ""),
           f"R = {path}R per 1000 ft x L / 1000 / sets, R at 75 C for the lower figure and 25 C for the high one; "
           "X the same way. Length and wire size lower the figure and nothing here can check them: read them back",
           f"R75 {path}{R75} x {fmt(length)} / 1000 / {sets}, R25 {path}{R25:.4f} x {fmt(length)} / 1000 / {sets}, "
           f"X {path}{X} x {fmt(length)} / 1000 / {sets}",
           f"R75 {r75:.6f}, R25 {r25:.6f}, X {xs:.6f} ohms")
    small_parallel = sets > 1 and tables.size_index(s) < tables.size_index(tables.PARALLEL_MIN_SIZE)
    if sets > 1:
        r.use_table("parallel_minimum_size")
    if small_parallel:
        r.check(f"{where} parallel sets: {sets} sets of {size_name(s)}", False,
                "Parallel sets have to be 1/0 or larger, believed to match 310.10(H). Run one bigger conductor "
                "or go to 1/0 and up.")
    return {"length": length, "m": m, "s": s, "cond": col, "sets": sets, "R": R75, "R25": R25, "X": X,
            "R_vd": R_vd, "X_vd": X_vd, "bus": False, "amp75": amp75,
            "r_low": r75, "r_high": r25, "x": xs, "small_parallel": small_parallel,
            "label": run_label(length, sets, m, s, col)}


# ---------------------------------------------------------------- the gear at a point
def rating(d: dict, key: str = "interrupting_rating", dev=None, r: Result = None, where: str = ""):
    """The interrupting rating in amps, or None. Read the device type first: a fuse may go higher."""
    if not given(d, key):
        return None
    v = need(d, key, float, positive=True)
    at = f" at {where}" if where else ""
    if v < RATING_MIN:
        raise ValueError(f"An interrupting rating of {fmt(v, 4)}{at} looks like kA. Give amps: {fmt(v * 1000)}. Ask.")
    cap = RATING_MAX_FUSE if dev == "fuse" else RATING_MAX
    if v > cap:
        raise ValueError(f"An interrupting rating of {fmt(v)} A{at} is over {fmt(cap)} A. Breakers and gear top out at "
                         "200,000 A and fuses at 300,000 A. Read the label back: 22,000 with an extra zero is 220,000. "
                         "Ask.")
    if r is not None:
        r.use_table("common_interrupting_ratings")
        common = tables.lookup("common_interrupting_ratings", "ratings in amps")
        if not any(abs(v - c) < 0.5 for c in common):
            r.warn(f"The {fmt(v)} A rating{at} is not one of the usual interrupting ratings (10,000, 14,000, 22,000, "
                   "42,000, 65,000 and so on). Read the label back before you count on it.")
    return v


OTHER_DEVICE_RE = re.compile(r"\b(?:upstream|downstream|other breaker|line[- ]side|load[- ]side)\b", re.I)


def _device_clauses(words):
    return [part for part in re.split(r"[;\n]|,(?!\d)", str(words)) if not OTHER_DEVICE_RE.search(part)]


def device_type(d: dict, key: str = "device_type", r: Result = None, where: str = ""):
    """'molded case', 'power breaker', 'fused power breaker', 'fuse', 'unknown', or None when not given.

    Read narrowly, because naming a device can only lower the duty. A fuse only when the words say fuse or fusible and
    not non, not, or un. The unfused power breaker only for power circuit breaker or LVPCB (and point() holds it to
    22,000 A and up). "Drawout" is a way of mounting, not a kind of breaker. Any other words are an unknown device,
    never a refusal."""
    if not given(d, key):
        return None
    raw = d.get(key)
    t = _words(" ".join(_device_clauses(raw)))
    fuse_word = bool(re.search(r"fus(e|es|ed|ible)\b", t))
    negated = bool(re.search(r"\b(non|not|un)\s*fus", t)) or _has(t, ("non", "not", "no", "without"))
    fused = fuse_word and not negated
    if _has(t, ("molded case", "moulded case", "mccb", "insulated case", "iccb")):
        if fused and r is not None:
            r.warn(f"{where or 'That device'} is a molded case breaker with fuses or limiters. I checked it as molded "
                   "case with the molded case test X/R. The listed combination's rating is what counts; the engineer "
                   "checks it.")
        return "molded case"
    if _has(t, ("power circuit breaker", "lvpcb")):
        return "fused power breaker" if fused else "power breaker"
    if fused and not _has(t, ("breaker", "breakers", "cb")):
        return "fuse"
    return "unknown"


POWER_TYPES = ("power breaker", "fused power breaker")


def _test_xr(dev: str, rated: float):
    if dev == "power breaker":
        key = "power breaker, unfused"
    elif dev == "fused power breaker":
        key = "power breaker, fused"
    elif dev == "fuse":
        key = "fuse, 10 kA and under" if rated <= 10000 else "fuse"
    elif rated <= 10000:
        key = "molded case, 10 kA and under"
    elif rated <= 20000:
        key = "molded case, over 10 through 20 kA"
    else:
        key = "molded case, over 20 kA"
    return key, tables.lookup("breaker_test_x_r", key)


def _mf(dev: str, xr: float, xr_test: float) -> float:
    if xr <= xr_test:
        return 1.0
    if dev in POWER_TYPES:
        f = math.sqrt(1 + 2 * math.exp(-2 * math.pi / xr)) / math.sqrt(1 + 2 * math.exp(-2 * math.pi / xr_test))
    else:
        f = (1 + math.exp(-math.pi / xr)) / (1 + math.exp(-math.pi / xr_test))
    return max(1.0, f)


def _xr(z: complex) -> float:
    return z.imag / z.real if z.real > 0 else float("inf")


def _quiet() -> Result:
    return Result("scratch", "scratch", {}, {})


def point(r: Result, src: dict, name: str, frl: float, frh: float, fx: float,
          rated, dev, terminals: bool = False, fed_from=None) -> dict:
    """Every fault figure at one point, worked faults and bounds, each with its X/R, factor, and duty.

    With a rating, the governing fault is the one with the largest duty. The largest worked duty is kept apart from a
    bound, because a bound over the rating is MARGINAL and a worked fault over it FAILS. frl, frh, fx are the feeder
    ohms from the terminals (R warm, R cold, X).
    """
    vb, m = src["vb"], src["motor_isc"]
    zl = src["zs_l"] + complex(frl, fx)
    zh = src["zs_h"] + complex(frh, fx)
    il = vb / abs(zl)
    ih = vb / abs(zh) + m
    bal = "three-phase" if src["phase"] == 3 else "line-to-line"
    r.step(f"Fault current at {name}" + (f", {bal}" if terminals else "") + (f", fed from {fed_from}" if fed_from else ""),
           "Isc = Vbase / square root of (R total squared + X total squared); the high figure adds the motors",
           f"lower: {src['vb_text']} / square root of ({zl.real:.6f}^2 + {zl.imag:.6f}^2); "
           f"high: {src['vb_text']} / square root of ({zh.real:.6f}^2 + {zh.imag:.6f}^2) + {m:,.0f}",
           f"lower {amps(il)}, high {amps(ih)}")
    cands = [(bal, il, ih, _xr(zh), False)]
    if src["ln"]:
        vn = src["v"] / 2.0
        znl = src["zn_l"] + complex(frl, fx)
        znh = src["zn_h"] + complex(frh, fx)
        nl, nh = vn / abs(znl), vn / abs(znh) + m
        r.step(f"Line-to-neutral fault at {name}",
               "Isc = (V / 2) / |half-winding source + wire out on the line and back on the neutral|; high adds motors",
               f"lower: {fmt(vn)} / square root of ({znl.real:.6f}^2 + {znl.imag:.6f}^2); "
               f"high: {fmt(vn)} / square root of ({znh.real:.6f}^2 + {znh.imag:.6f}^2) + {m:,.0f}",
               f"lower {amps(nl)}, high {amps(nh)}")
        cands.append(("line-to-neutral", nl, nh, _xr(znh), False))
    if src["ln_bound"]:
        vn = src["v"] / 2.0
        znl = src["zs_l"] / 4.0 + complex(frl, fx)
        znh = src["zs_h"] / 4.0 + complex(frh, fx)
        nl, nh = vn / abs(znl), vn / abs(znh) + m
        r.step(f"Line-to-neutral bound at {name}", "the whole source referred through the half winding: (V / 2) / "
               "|Zs / 4 + wire out and back|; high adds motors. A bound, not a worked fault",
               f"lower: {fmt(vn)} / {abs(znl):.6f}; high: {fmt(vn)} / {abs(znh):.6f} + {m:,.0f}",
               f"lower {amps(nl)}, high {amps(nh)}")
        cands.append(("line-to-neutral bound", nl, nh, _xr(znh), True))
    if src["lg"]:
        dl = 2 * zl + src["z0_l"] + complex(frl, fx)
        dh = 2 * zh + src["z0_h"] + complex(frh, fx)
        gl = 3 * vb / abs(dl)
        gh = 3 * vb / abs(dh) + m
        r.step(f"Line-to-ground fault at {name}",
               "I_LG = 3 x Vln / |2 x Z1 + Z0|, Z1 = source + feeders, Z0 = k x transformer + feeders; high adds motors",
               f"lower: 3 x {src['vb_text']} / square root of ({dl.real:.6f}^2 + {dl.imag:.6f}^2); "
               f"high: 3 x {src['vb_text']} / square root of ({dh.real:.6f}^2 + {dh.imag:.6f}^2) + {m:,.0f}",
               f"lower {amps(gl)}, high {amps(gh)}")
        cands.append(("line-to-ground", gl, gh, _xr(dh), False))
    if src["lg_bound"]:
        dl = 2 * zl + complex(frl, fx)
        dh = 2 * zh + complex(frh, fx)
        gl = 3 * vb / abs(dl)
        gh = 3 * vb / abs(dh) + m
        r.step(f"Line-to-ground bound at {name}", "the transformer's zero-sequence taken as nothing: 3 x Vln / |2 x Z1 "
               "+ feeders|; high adds motors. A bound, not a worked fault",
               f"lower: 3 x {src['vb_text']} / {abs(dl):.6f}; high: 3 x {src['vb_text']} / {abs(dh):.6f} + {m:,.0f}",
               f"lower {amps(gl)}, high {amps(gh)}")
        cands.append(("line-to-ground bound", gl, gh, _xr(dh), True))
    if src["light"]:
        bl = LIGHT * vb / abs(zl)
        bh = LIGHT * vb / abs(zh) + m
        r.step(f"Lighting-winding bound at {name}", f"{LIGHT:g} x the three-phase transformer-path figure, plus the "
               "motors, at the X/R of the three-phase path. A bound, not a worked fault",
               f"lower: {LIGHT:g} x {amps(il)}; high: {LIGHT:g} x {amps(vb / abs(zh))} + {m:,.0f}",
               f"lower {amps(bl)}, high {amps(bh)}")
        cands.append(("line-to-neutral bound", bl, bh, _xr(zh), True))
    biggest = max(cands, key=lambda c: c[2])
    p = {"name": name, "rating": rated, "dev": dev, "mf": 1.0, "status": None, "n_kinds": len(cands),
         "passed_over": None, "doubts": src["doubts"], "fz": (frh, fx), "_src": src, "doubt_marginal": False,
         "cands": cands, "gov_is_bound": False, "worked_duty": None, "worked_kind": None, "reasons": [],
         "fed_from": fed_from, "fz_all": (frl, frh, fx)}
    dev_eff = dev
    if rated is not None and dev == "power breaker" and rated < PCB_MIN:
        dev_eff = "unknown"
        r.step(f"Device at {name}", f"a power circuit breaker rated under {fmt(PCB_MIN)} A: none is sold that low, so it "
               "is taken as an unknown device", f"{fmt(rated)} A", "unknown device")
    p["dev_eff"] = dev_eff
    if rated is None:
        gov, mf = biggest, 1.0
        if len(cands) > 1:
            r.step(f"Larger fault at {name}", "with no rating to check, the largest high figure governs",
                   " against ".join(f"{c[0]} {amps(c[2])}" for c in cands), f"{gov[0]} governs, {amps(gov[2])}")
        p["worked_duty"] = max(c[2] for c in cands if not c[4])
    else:
        r.use_table("breaker_test_x_r")
        if dev_eff in (None, "unknown"):
            opts = [("molded case",) + _test_xr("molded case", rated),
                    ("fused power breaker",) + _test_xr("fused power breaker", rated)]
            said = "none given" if dev is None else "words that name no device here"
            r.step(f"Device at {name} ({said})", "an unknown device: worked as a molded case breaker and as a fused "
                   "power breaker; each fault uses the larger of the two factors", "",
                   f"{opts[0][1]}, test X/R {opts[0][2]:g}; {opts[1][1]}, test X/R {opts[1][2]:g}")
        else:
            opts = [(dev_eff,) + _test_xr(dev_eff, rated)]

        def formula(d):
            return ("MF = square root of (1 + 2 e^(-2 pi / XR)) / square root of (1 + 2 e^(-2 pi / XR test)), never "
                    "under 1" if d in POWER_TYPES else "MF = (1 + e^(-pi / XR)) / (1 + e^(-pi / XR test)), never under 1")

        scored = []
        for c in cands:
            tried = [(o, _mf(o[0], c[3], o[2])) for o in opts]
            o, f = tried[0]
            for o2, f2 in tried[1:]:
                if f2 > f + 1e-12:
                    o, f = o2, f2
            duty = c[2] * f
            scored.append((c, f, duty, o))
            kind_txt = f", {c[0]}" if len(cands) > 1 else ""
            tail = "" if f > 1 else " (at or under the test value, no factor)"
            if len(opts) > 1:
                r.step(f"X/R and duty at {name}{kind_txt}, unknown device: the larger factor of molded case and fused "
                       "power breaker",
                       f"X/R = X total / R total on the high figure. Molded case: {formula('molded case')}. Fused power "
                       f"breaker: {formula('fused power breaker')}. Duty = high figure x the larger MF",
                       f"X/R {c[3]:.2f}; molded case MF {tried[0][1]:.3f} against {tried[0][0][2]:g}, fused power "
                       f"breaker MF {tried[1][1]:.3f} against {tried[1][0][2]:g}; {c[2]:,.0f} x {f:.3f}",
                       f"MF {f:.3f}{tail}, {o[0]} sets the factor, duty {amps(duty)}")
            else:
                r.step(f"X/R and duty at {name}{kind_txt}, against the test X/R ({o[1]})",
                       f"X/R = X total / R total on the high figure. {formula(o[0])}. Duty = high figure x MF",
                       f"X/R {c[3]:.2f} against {o[2]}; {c[2]:,.0f} x {f:.3f}",
                       f"MF {f:.3f}{tail}, duty {amps(duty)}")
        best = max(scored, key=lambda sc: sc[2])
        best_worked = max((sc for sc in scored if not sc[0][4]), key=lambda sc: sc[2])
        gov, mf = best[0], best[1]
        if len(cands) > 1:
            r.step(f"Largest duty at {name}", "the check uses the largest duty: each fault's high figure times its "
                   "own multiplying factor; a bound is kept apart from the worked faults",
                   " against ".join(f"{sc[0][0]} {amps(sc[2])}" for sc in scored),
                   f"{gov[0]} governs, duty {amps(best[2])}")
        if best_worked[0] is not biggest and not biggest[4]:
            p["passed_over"] = (biggest[0], biggest[2], best_worked[0][0], best_worked[2])
        p["xr_test"] = best[3][2]
        p["dev_used"] = best[3][0]
        p["worked_duty"] = best_worked[2]
        p["worked_kind"] = best_worked[0][0]
        p["worked_mf"] = best_worked[1]
        p["gov_is_bound"] = best[0][4] and best[2] > best_worked[2] + 1e-9
    kind, il_g, ih_g, xr, _b = gov
    p.update({"isc_low": il_g, "isc_high": ih_g, "isc_high_bal": cands[0][2], "isc_low_bal": cands[0][1], "kind": kind,
              "unbalanced": kind not in ("three-phase", "line-to-line"), "xr": xr, "mf": mf, "duty": ih_g * mf})
    if rated is not None:
        if src.get("inf_src") is not None:
            p["inf"] = point(_quiet(), src["inf_src"], name, frl, frh, fx, rated, dev)
        if src.get("nomotor_src") is not None:
            p["nomotor"] = point(_quiet(), src["nomotor_src"], name, frl, frh, fx, rated, dev)
        if src.get("heavy_src") is not None:
            p["heavy"] = point(_quiet(), src["heavy_src"], name, frl, frh, fx, rated, dev)
        if src.get("light_src") is not None:
            p["ln_light"] = point(_quiet(), src["light_src"], name, frl, frh, fx, rated, dev)
    return p


def _base_state(p: dict) -> str:
    """The state from the duties alone: the largest worked duty sets it; a bound over 85 percent makes a pass
    MARGINAL. Doubts come after."""
    rated = p["rating"]
    w = p["worked_duty"] / rated
    st = "fail" if w > 1 + 1e-12 else ("marginal" if w > MARGIN + 1e-12 else "ok")
    if p["gov_is_bound"] and st == "ok" and p["duty"] / rated > MARGIN + 1e-12:
        st = "marginal"
    return st


RANK = {"ok": 0, "marginal": 1, "fail": 2}


def _letter_settles(v: float, vb: float, kva: float, zt_l: complex):
    """With no letter: the largest secondary letter that rules out a bank three times the size (a bank at the same
    impedance would need a utility under its 10 times floor), and whether an ordinary letter for one unit (on a
    utility of 50 times its kVA, the utility-doubt line) comes in at or under it. Returns (largest letter, can)."""
    floor = float(_FLOORS["secondary letter with impedance: implied utility, times the transformer kVA"])
    largest = vb / (abs(zt_l) / 3.0 + v * v / (1000.0 * floor * 3.0 * kva))
    udoubt = float(_FLOORS["utility doubt under, times the transformer kVA"])
    ordinary = vb / (abs(zt_l) + v * v / (1000.0 * udoubt * kva))
    return largest, ordinary < largest * 0.999


def _alt_high_letter(src: dict, frh: float, fx: float) -> float:
    """The three-phase high figure at a point if the transformer were a bank of three times the kVA, with the same
    letter: the utility the letter would imply behind the bank, in series with 0.90 x the bank's impedance."""
    xb = float(tables.lookup("typical_transformer_x_r", _typical_xr_key(src["kva"] * 3.0)))
    xs = max(src["uxr_used"], xb)
    zs = _split(src["vb"] / src["sec"], xs)
    zl3, zh3 = abs(src["zt_l"]) / 3.0, abs(src["zt_h"]) / 3.0
    zu = _split(max(0.0, abs(zs) - zl3), xs)
    cand = zu + _split(zh3, xb)
    zh = cand if abs(cand) < abs(zs) else zs
    m = src["motor_isc"] * (3.0 if src["motor_defaulted"] else 1.0)
    return src["vb"] / abs(zh + complex(frh, fx)) + m


def _alt_high(src: dict, frh: float, fx: float, times: float) -> float:
    """The three-phase high figure at a point if the transformer were `times` the kVA the user gave."""
    zsh = src["zt_h"] / times + src["zu_h"]
    m = src["motor_isc"] * (times if src["motor_defaulted"] else 1.0)
    return src["vb"] / abs(zsh + complex(frh, fx)) + m


def doubt_reasons(p: dict) -> list:
    """Why a check that would pass is MARGINAL at this point, one line per doubt that covers the whole job."""
    out = []
    src = p["_src"]
    for key, text in p["doubts"]:
        if key == "kva":
            sized = [d for d in src["kva_doubts"] if d.get("kind") != "letter"]
            letter = [d for d in src["kva_doubts"] if d.get("kind") == "letter"]
            if sized:
                parts = [f"{d['what']} is {d['ratio']:.1f} times the transformer full-load" for d in sized]
                word = "three-phase" if src["phase"] == 3 else "line-to-line"
                both = ""
                if src["zt_h"] is not None and src["sec"] is not None:
                    alt3 = _alt_high_letter(src, *p["fz"])
                    alt = (f" If the transformer were {fmt(src['kva'] * 3)} kVA (a bank of three) with the same "
                           f"letter, the {word} high figure here would be about {amps(alt3)}.")
                elif src["zt_h"] is not None:
                    alt3, alt10 = _alt_high(src, *p["fz"], 3.0), _alt_high(src, *p["fz"], 10.0)
                    alt = (f" If the transformer were {fmt(src['kva'] * 3)} kVA (a bank of three), the {word} high "
                           f"figure here would be about {amps(alt3)}; at {fmt(src['kva'] * 10)} kVA, about "
                           f"{amps(alt10)}.")
                else:
                    alt3 = None
                    alt = (" With the letter and no impedance, the kVA still sets the motors counted when none are "
                           "given: one unit of a bank counts a third of them.")
                if alt3 is not None:
                    both = (f" If you have seen it is one transformer, show the engineer both {word} high figures: "
                            f"{amps(p['isc_high_bal'])} as entered, and {amps(alt3)} if it were a bank of three.")
                if src["sec"] is None:
                    largest, can = src["letter_settles"] if src["letter_settles"] else (None, False)
                    if largest is None:
                        way = ""
                    elif can:
                        way = f" A utility letter for the secondary of {amps(largest)} or less settles it."
                    else:
                        way = " " + LETTER_CANNOT.split(". ")[0] + "."
                    lead = " " + KVA_WAY_OUT
                elif src["z"] is None:
                    way = " Give the nameplate impedance so the letter can be checked against it."
                    lead = " " + KVA_WAY_OUT
                else:
                    way, lead = "", " " + LETTER_CANNOT
                out.append(("kVA in doubt: " + "; ".join(parts) + "." + alt + lead + way + both).rstrip("."))
            for d in letter:
                out.append(f"kVA in doubt: the letter's {amps(src['sec'])} is {d['ratio']:.2f} times the "
                           f"{amps(d['inf'])} this {fmt(src['kva'])} kVA transformer gives on an infinite bus with its "
                           "impedance taken 10 percent low, over the 1.5 times line. " + LETTER_DOUBT.rstrip("."))
        else:
            out.append(text)
    return out + list(p.get("point_doubts") or [])


def _bound_reason(p: dict) -> str:
    src = p["_src"]
    if src["light"]:
        what = ("a 240 V three-phase secondary may be a high-leg delta, and the line-to-neutral fault on a lighting "
                "winding is a bound here. An engineer has to work the lighting winding. This bound is the most it can "
                "be; on a wye or a delta with no neutral that fault is not there")
    else:
        what = ("the unbalanced fault is a bound with the transformer's share taken as nothing. The nameplate percent "
                "impedance would let the real figure be worked")
    return (f"the {p['kind']} is {edge_pct(p['duty'] / p['rating'] * 100, DUTY_LINES)} percent of the rating; the worked {p['worked_kind']} "
            f"duty is {edge_pct(p['worked_duty'] / p['rating'] * 100, DUTY_LINES)} percent. {_cap(what)}")


def _cap(x: str) -> str:
    """Capitalize a sentence, leaving a word like kVA alone."""
    return x if (len(x) > 1 and x[1].isupper()) or x.startswith("kVA") else x[0].upper() + x[1:]


def fed_higher_bound(r: Result, src: dict, p: dict, removed: tuple, moves: list) -> None:
    """The bound for a board that may be fed from higher up (fault-current ruling 6, one-line H1). A feeder larger than
    the one above it is ordinary when a far run was upsized for drop, so the board is also worked with the feeders
    above it taken out: what it sees if it is fed from the transformer's terminals over its own feeder. `removed` is (R warm, R cold, X) of the feeders taken out; `moves` lists (board, fed from, not from).
    Sets p["moved"]; judge() compares the bound's state with the point's own, and only a worse state is a doubt."""
    if p["rating"] is None or not moves:
        return
    frl, frh, fx = p["fz_all"]
    q = point(_quiet(), src, p["name"], max(0.0, frl - removed[0]), max(0.0, frh - removed[1]),
              max(0.0, fx - removed[2]), p["rating"], p["dev"])
    p["moved"] = {"p": q, "moves": list(moves)}
    r.step(f"{p['name']} if it is fed from higher up (a bound)",
           "the duty with the feeders above taken out: what this board sees if it is fed from the transformer's "
           "terminals over its own feeder, the most it can see wherever it is really fed from. A worse state than as "
           "entered is MARGINAL",
           "; ".join(f"{b} fed from {x} and not from {y}" for b, x, y in moves),
           f"duty {amps(q['duty'])}, {edge_pct(q['duty'] / p['rating'] * 100, DUTY_LINES)} percent of {amps(p['rating'])}")


def moved_reason(p: dict, mv: dict, mst: str) -> str:
    d = mv["p"]["duty"]
    mine = all(b == p["name"] for b, _, _ in mv["moves"])
    ifs = " and ".join(f"{'this board' if b == p['name'] else b} is fed from {x} and not from {y}"
                       for b, x, y in mv["moves"])
    return (f"if {ifs} {'it' if mine else 'this board'} sees {amps(d)}, {edge_pct(d / p['rating'] * 100, DUTY_LINES)} percent of the "
            f"rating, {'FAIL' if mst == 'fail' else 'MARGINAL'}. Check the one-line for which board feeds it")


SERIES_RE = re.compile(r"\bseries\b", re.I)
NOT_SERIES_RE = re.compile(r"\b(?:not|non)[\s-]*series\b", re.I)
# A frame or trip marking such as "400 A at 480 V" is not an interrupting rating.
_FIG = (r"(?:(\d+(?:\.\d+)?)\s*-?\s*k\s*a(?:ic)?\b|\ba\.?\s*i\.?\s*c\.?\s*(\d[\d,]*)"
        r"|(\d[\d,]*)\s*-?\s*a\.?\s*i\.?\s*c\b\.?)")
KA_RE = re.compile(_FIG, re.I)
AT_V_RE = re.compile(_FIG + r"\s*(?:@|at)\s*(\d{3})(?:\s*(?:y\s*)?/\s*(\d{3}))?(?:\s*-?\s*v(?:ac)?)?(?![\d])", re.I)


def voltage_family(v: float, ph: int) -> tuple:
    """The voltages that belong to this system: its line-to-line, its line-to-neutral, and the nameplate voltages that
    run on it (460 on 480, 230 on 208, the high leg's 208 on a 240 V delta). The one-line study uses the same."""
    if ph == 1:
        return (240, 230, 220, 120, 115) if 220 <= v <= 250 else (v, v / 2.0)
    if 440 <= v <= 480:
        return (480, 460, 440, 277, 265)
    if 199 <= v <= 209:
        return (208, 200, 120, 115, 230)
    if 220 <= v <= 250:
        return (240, 230, 220, 208, 120, 115)
    if 550 <= v <= 600:
        return (600, 575, 550, 347)
    return (v, v / SQRT3)


def _fig_amps(m) -> float:
    if m.group(1):
        return float(m.group(1)) * 1000.0
    a = float((m.group(2) or m.group(3)).replace(",", ""))
    return a * 1000.0 if a < 1000 else a


def rating_at_voltage(r: Result, words, rated, src: dict, where: str):
    """A rating the device's words tie to this system's voltage ("AIC 14000 at 480V") is the rating checked, and a
    step says so. For an interrupting rating only the line-to-line voltage counts: a rating at the system voltage or
    a higher one (600 on a 480 V job), or a slash rating that names the system ("480Y/277"), is this system's; one at
    a lower voltage (277 or 240 on 480, 120 on 208) is not. Returns (rating to check, the pairs found as (amps,
    volts, counts here or not))."""
    if not words or rated is None:
        return rated, []
    pairs = []
    cap = RATING_MAX_FUSE if device_type({"device_type": words}) == "fuse" else RATING_MAX
    for clause in _device_clauses(words):
        for m in AT_V_RE.finditer(clause):
            a = _fig_amps(m)
            if RATING_MIN <= a <= cap:
                vv = max(int(m.group(4)), int(m.group(5) or 0))
                pairs.append((a, vv, vv >= src["v"] - 2.5))
    # The rating that counts: the one at this system's line-to-line voltage (or a slash rating naming it); if none,
    # the one at the lowest stated voltage above it; if every stated voltage is under it, none (MARGINAL elsewhere).
    at_sys = [a for a, vv, _ in pairs if abs(vv - src["v"]) <= 2.5]
    above = [(vv, a) for a, vv, _ in pairs if vv > src["v"] + 2.5]
    if at_sys:
        mine = [min(at_sys)]
    elif above:
        low = min(vv for vv, _ in above)
        mine = [min(a for vv, a in above if vv == low)]
    else:
        mine = []
    if mine:
        use = mine[0]
        # A higher figure in free text cannot clear a failure against the entered rating.
        # Leave the disagreement with device_doubts until the actual marking is confirmed.
        if use > rated:
            return rated, []
        if abs(use - rated) > 0.005 * rated:
            r.step(f"Rating at {where} from the device's words", "the rating the words give at this system's line-to-line "
                   "voltage, or with none there at the lowest stated voltage above it, is the device's rating here "
                   "(believed to match 110.9)", f"{words!r}; given {amps(rated)}",
                   f"{amps(use)} checked")
            return use, pairs
    return rated, pairs


def device_doubts(p: dict) -> list:
    """Words on the device that leave its rating in doubt. A series rating holds only for the listed pair, and an
    interrupting figure in the words that is not the rating given (or two of them) asks which is the device's own
    rating at this system's voltage. Sets p["dev_doubt"] when one applies."""
    words = p.get("dev_words")
    if not words or p["rating"] is None:
        return []
    out = []
    if SERIES_RE.search(NOT_SERIES_RE.sub(" ", str(words))):
        out.append("the device is series rated. A series rating holds only for the listed pair of devices, and motors "
                   "connected between the two are limited (believed to match 240.86). Give the device's own "
                   "interrupting rating at this voltage, or the listed combination from the maker")
    pairs = p.get("dev_pairs") or []
    mine = [a for a, _, ok in pairs if ok]
    figs = list(dict.fromkeys(_fig_amps(m) for m in KA_RE.finditer(str(words))))
    if p.get("rating_from_words"):
        out.append(f"the device's words give {amps(p['rating'])} at the voltage that counts here, so the check uses "
                   f"that, not "
                   f"the {amps(p['rating_from_words'])} given (believed to match 110.9)")
    elif pairs and not mine:
        src = p["_src"]
        out.append("the device's words give its rating only at " + ", ".join(f"{fmt(vv)} V" for _, vv, _ in pairs) +
                   f", under this system's {fmt(src['v'])} V line to line. An interrupting rating counts only at the "
                   f"system voltage or higher: give its rating at {fmt(src['v'])} V (believed to match 110.9)")
    unmatched = set(figs) - {a for a, _, _ in pairs}
    if any(abs(a - p["rating"]) > 0.005 * p["rating"] for a in unmatched):
        out.append(f"the device's words carry {', '.join(amps(f) for f in figs)} and the rating given is "
                   f"{amps(p['rating'])}. Which is the device's rating at this system's voltage? A breaker marked 65 kA "
                   "at 240 V may be 14 kA at 480 V (believed to match 110.9)")
    p["dev_doubt"] = bool(out) and not (p.get("rating_from_words") and len(out) == 1)
    return out


def chicago_methods(r: Result, runs: list) -> dict:
    """On a Chicago run, each feeder's raceway words against Chicago's wiring methods. A method Chicago does not
    allow is refused; a limited one gets one warning and one answer line naming the boards, with Chicago's limits.
    `runs` is a list of (board, raceway words). Returns the answer lines. Off a Chicago run this does nothing."""
    if not chicago.on():
        return {}
    limited, lines = {}, {}
    for name, words in runs:
        chicago.generic_check(r, words, f" on the feeder to {name}")
        kind, status, said = chicago.method(words)
        if status is not None:
            r.use_table("chicago_wiring_methods")
        if status == "not allowed":
            raise ValueError(f"The feeder to {name} is {words!r}, {kind}. Chicago does not allow it here: {said}. Give "
                             "the raceway it is really in, or a method Chicago allows, like EMT, IMC, or rigid.")
        if status == "limited":
            limited.setdefault((kind, said), []).append(name)
    for (kind, said), names in limited.items():
        line = f"{', '.join(names)}: {kind}, which Chicago limits: {said}"
        r.warn(f"The feeder to {', '.join(names)} is in {kind}. Chicago limits it: {said}. The calculator cannot see "
               "the run, so check that the use is one Chicago allows.")
        lines[f"Chicago wiring method, {kind}"] = line
    return lines


DUTY_LINES = (85.0, 100.0)     # the fault-duty lines: MARGINAL from 85 percent, FAIL over 100


CHI_MAIN_KEY = "chicago_main_is"
CHI_MAIN_ASK = ("Is this main the building's service disconnect, is it the bus of a service with no single main (up to "
                "six service disconnects), or is it below the service, on a transformer the building owns? Give "
                "chicago_main_is: \"service disconnect\", \"service bus\", or \"below the service\"")

def _chicago_main_is(raw):
    """"disconnect", "bus", "below", or None when not given. Anything else is refused by name."""
    if raw in (None, ""):
        return None
    # Exact words only. Reading loose words let "service bus with no single main" land on "below" through its "no".
    said = " ".join(str(raw).lower().replace("-", " ").split())
    exact = {"service disconnect": "disconnect", "service bus": "bus", "below the service": "below"}
    if said in exact:
        return exact[said]
    raise ValueError(f"Input '{CHI_MAIN_KEY}' is {raw!r}. Give \"service disconnect\", \"service bus\", or \"below "
                     "the service\". Ask the user.")


def chicago_service(r: Result, src_in: dict, main: float) -> dict:
    """Chicago's 408.11 at the main, on a Chicago run. Returns the answer lines and adds the check and warnings.

    The limits are on a service: 4,000 A for the switchboard or the service, 3,000 A for one service disconnect, and
    over 1,200 A a special service whose utility-stamped drawings carry the available fault current. A transformer's
    secondary main can be the service disconnect (the utility's transformer) or sit below the service (a transformer
    the building owns), and nothing else in the inputs tells the two apart, so it is asked: chicago_main_is.
    Not given over 3,000 A: MARGINAL, leading with the question. Not given over 1,200 A up to 3,000 A: the special
    service words, said as "if this main is the service", with the question. Off a Chicago run the input is refused."""
    raw = src_in.get(CHI_MAIN_KEY)
    if not chicago.on():
        if raw not in (None, ""):
            raise ValueError(f"'{CHI_MAIN_KEY}' only counts on a City of Chicago run (jurisdiction \"chicago\"). "
                             "Leave it off, or give the jurisdiction. Nothing was calculated.")
        return {}
    what = _chicago_main_is(raw)
    dis_cap, svc_cap, special_over = chicago.DISCONNECT_MAX_A, chicago.SERVICE_MAX_A, chicago.SPECIAL_SERVICE_OVER_A
    special = main > special_over + 1e-9
    lines = {}
    name = "Chicago service size"
    if what == "below":
        r.step("Service size in Chicago", "Chicago's limits (408.11(J)) and its special service (408.11(A) and (B)) "
               "are on the service; this main is below it, as you said", f"{fmt(main)} A main", "not a service")
        lines["Chicago service size"] = (f"not checked here: the {fmt(main)} A main is below the service, as given. "
                                         "Chicago's 4,000 A service limit and its special service apply at the service")
        return lines
    if what is None and not special:
        return lines
    r.use_table("chicago_added_requirements")
    if what is None:
        r.step("Service size in Chicago", "Chicago limits one service disconnect to 3,000 A and a service to 4,000 A, "
               "and over 1,200 A is a special service (408.11, added by Chicago); whether this main is the service "
               "was not given", f"{fmt(main)} A main", "asked")
        if main > dis_cap + 1e-9:
            r.check(name, True, f"MARGINAL. {CHI_MAIN_ASK}. If it is the service disconnect, a {fmt(main)} A main is "
                    f"over the {fmt(dis_cap)} A Chicago allows for one service disconnect"
                    + (f", and over the {fmt(svc_cap)} A it allows for a service" if main > svc_cap + 1e-9 else "")
                    + f", and it fails. {chicago.requirement('service size')}.")
            lines["Chicago service size"] = f"MARGINAL: {CHI_MAIN_ASK}"
        else:
            lines["Chicago service size"] = (f"not checked: {CHI_MAIN_ASK}. A {fmt(main)} A main is within the "
                                             f"{fmt(dis_cap)} A Chicago allows for one service disconnect")
        said = (f"If this {fmt(main)} A main is the service, it is over 1,200 A: "
                + chicago.requirement("special service")[0].lower() + chicago.requirement("special service")[1:])
        r.warn(said + f". {CHI_MAIN_ASK}.")
        lines["Chicago special service"] = said
        return lines
    cap = dis_cap if what == "disconnect" else svc_cap
    kind = "one service disconnect" if what == "disconnect" else "a service switchboard"
    r.step("Service size in Chicago", f"{kind} against Chicago's {fmt(cap)} A (408.11(J), added by Chicago)",
           f"{fmt(main)} A against {fmt(cap)} A", "over, FAIL" if main > cap + 1e-9 else "within")
    if main > cap + 1e-9:
        more = (f" Over {fmt(svc_cap)} A takes two or more services in Chicago, not a bigger one."
                if main > svc_cap + 1e-9 else "")
        r.check(name, False, f"FAIL. A {fmt(main)} A main as {kind} is over the {fmt(cap)} A Chicago allows."
                + more + f" {chicago.requirement('service size')}.")
        lines["Chicago service size"] = f"FAIL: {fmt(main)} A is over the {fmt(cap)} A Chicago allows for {kind}"
    else:
        extra = (". On a service with no single main, no one disconnect may be over 3,000 A and together they may not "
                 "be over 5,000 A; check the disconnects" if what == "bus" else "")
        r.check(name, True, f"{fmt(main)} A, within the {fmt(cap)} A Chicago allows for {kind} (408.11(J), added by "
                f"Chicago){extra}.")
        lines["Chicago service size"] = f"{fmt(main)} A, within Chicago's {fmt(cap)} A for {kind}{extra}"
    if special:
        said = chicago.requirement("special service")
        if not any(given(src_in, k) for k in UTILITY_FORMS):
            said += (". No utility figure was given, so this ran on an infinite bus, the highest it can be; give the "
                     "stamped figure as the utility figure when you have it")
        r.warn(said + ".")
        lines["Chicago special service"] = said
    return lines


def judge(r: Result, p: dict) -> None:
    """At or under 85 percent passes, over 85 up to 100 is MARGINAL, a worked fault over the rating fails. A bound that
    is the largest duty is MARGINAL over 85 percent, even past 100. Each doubt turns a pass into MARGINAL with the
    reason. A failed check stays failed."""
    if p["rating"] is None:
        return
    duty, rated = p["duty"], p["rating"]
    pct = duty / rated * 100.0
    wpct = p["worked_duty"] / rated * 100.0
    kind = f" {p['kind']}" if p["n_kinds"] > 1 else ""
    what = f"{amps(duty)}{kind} duty" if p["mf"] > 1 else f"{amps(duty)}{kind} high figure"
    name = f"{p['name']}: {what} against a {amps(rated)} interrupting rating"
    st = _base_state(p)
    reasons = []
    if p["gov_is_bound"] and pct > MARGIN * 100 + 1e-9:
        reasons.append(_bound_reason(p))
    st0 = st
    inf = p.get("inf")
    if inf is not None:
        ist = _base_state(inf)
        if RANK[ist] > RANK[st0]:
            p["inf_shown"] = (inf["duty"], inf["duty"] / rated * 100.0, ist)
            src = p["_src"]
            reasons.append(f"the utility doubt: the utility figure is {src['level'] / src['kva']:.0f} times the kVA, "
                           f"under 50. On an infinite bus the duty here is {amps(inf['duty'])}, "
                           f"{edge_pct(inf['duty'] / rated * 100, DUTY_LINES)} percent, {'FAIL' if ist == 'fail' else 'MARGINAL'}. "
                           + UTILITY_WAY_OUT.rstrip("."))
            if st == "ok":
                st = "marginal"
    mv = p.get("moved")
    if mv is not None:
        mst = _base_state(mv["p"])
        if RANK[mst] > RANK[st0]:
            md = mv["p"]["duty"]
            p["moved_shown"] = (md, md / rated * 100.0, mst)
            reasons.append(moved_reason(p, mv, mst))
            if st == "ok":
                st = "marginal"
    hv = p.get("heavy")
    if hv is not None:
        hst = _base_state(hv)
        if RANK[hst] > RANK[st0]:
            p["heavy_shown"] = (hv["duty"], hv["duty"] / rated * 100.0, hst)
            reasons.append(f"the listed motor totals in amps leave motor sizes unknown. Taken as "
                           f"motors of 50 hp or more, at 6 times, the duty here is {amps(hv['duty'])}, "
                           f"{edge_pct(hv['duty'] / rated * 100, DUTY_LINES)} percent, {'FAIL' if hst == 'fail' else 'MARGINAL'}. Give "
                           "a list of horsepower (motors_hp) and confirm any unreported motor loads")
            if st == "ok":
                st = "marginal"
    lt = p.get("ln_light")
    if lt is not None:
        lst = _base_state(lt)
        if RANK[lst] < RANK[st0]:
            p["light_shown"] = (lt["duty"], lt["duty"] / rated * 100.0, lst)
            reasons.append(f"the line-to-neutral fault on a center-tapped winding depends on the winding. This figure "
                           f"is the heavy end, an interlaced winding at 0.30 X of the full winding. At the light end, "
                           f"0.50 X (the published figure at 167 kVA and over), the duty here is {amps(lt['duty'])}, "
                           f"{edge_pct(lt['duty'] / rated * 100, DUTY_LINES)} percent. The transformer maker's half-winding impedance "
                           "clears it")
            st = "marginal"
    reasons += device_doubts(p)
    job = doubt_reasons(p)
    if (job or p.get("dev_doubt")) and st == "ok":
        st = "marginal"
    reasons += job
    p["reasons"] = reasons
    p["status"] = st
    because = " " + "; ".join(_cap(x) for x in reasons) + "." if reasons else ""
    if st == "fail":
        lead = (f"Over the rating ({edge_pct(wpct, DUTY_LINES)} percent, the worked {p['worked_kind']} duty, {amps(p['worked_duty'])})."
                if p["gov_is_bound"] else f"Over the rating ({edge_pct(pct, DUTY_LINES)} percent).")
        r.check(name, False, lead + " That gear cannot be counted on to clear this fault. Higher-rated gear, a listed "
                "series rating, or a current-limiting device upstream has to be looked at by the engineer." + because)
    elif st == "marginal":
        p["doubt_marginal"] = wpct <= MARGIN * 100 + 1e-9
        if wpct > 100.0 + 1e-9:
            lead = (f"MARGINAL. {edge_pct(wpct, DUTY_LINES)} percent of the rating on the worked {p['worked_kind']} duty, over it at the "
                    "heavy end, under it at the light end.")
        elif wpct > MARGIN * 100 + 1e-9:
            lead = (f"MARGINAL. {edge_pct(wpct, DUTY_LINES)} percent of the rating on the worked {p['worked_kind']} duty, inside the last "
                    "15 percent. Not a failure, but the engineer should confirm it with the utility's figure, the real "
                    "motor load, and the maker's impedance.")
            r.warn(f"{p['name']} is marginal: {amps(p['worked_duty'])} against {amps(rated)}, {edge_pct(wpct, DUTY_LINES)} percent of the "
                   "rating. Have the engineer confirm it before anybody counts on that gear.")
        else:
            lead = (f"MARGINAL. {edge_pct(wpct, DUTY_LINES)} percent of the rating on the worked {p['worked_kind']} duty, at or under the "
                    "85 percent line, but it does not read as a clean pass.")
        r.check(name, True, lead + because)
    else:
        r.check(name, True, f"{edge_pct(pct, DUTY_LINES)} percent of the rating, at or under the 85 percent line.")
    r.use_table("fault_check_line")
    if p["passed_over"]:
        big_kind, big_amps, gov_kind, gov_duty = p["passed_over"]
        r.warn(f"At {p['name']} the {big_kind} high figure, {amps(big_amps)}, is the largest worked fault, but the "
               f"{gov_kind} fault has the bigger duty once its own X/R factor is on it, {amps(gov_duty)}. The check uses "
               f"the bigger duty.")
    if p["dev"] == "fuse":
        why = ("a fuse rated 10,000 A or less is believed tested near 0.45 to 0.5 power factor, the same as a molded "
               "case breaker of that rating" if p["rating"] <= 10000 else
               "fuses over 10,000 A are believed tested at 20 percent power factor or less")
        r.warn(f"{p['name']} is a fuse. I checked it against a test X/R of {p['xr_test']:g} ({why}). X/R there is "
               f"{p['xr']:.1f}. The fuse maker's test X/R governs; the engineer confirms it.")


def duty_answer(p: dict) -> str:
    """What was checked at a point, in one line."""
    if p["rating"] is None:
        return "not checked, no rating given"
    how = (f"{p['kind']} high figure {amps(p['isc_high'])} x {p['mf']:.3f} for X/R {p['xr']:.2f}" if p["mf"] > 1 else
           f"{p['kind']} high figure, X/R {p['xr']:.2f} at or under the test value, no factor")
    word = {"fail": ", FAIL", "marginal": ", MARGINAL"}.get(p["status"], "")
    s = f"{amps(p['duty'])} ({how}) against {amps(p['rating'])}, {edge_pct(p['duty'] / p['rating'] * 100, DUTY_LINES)}%{word}"
    if p["gov_is_bound"]:
        s += (f"; worked {p['worked_kind']} duty {amps(p['worked_duty'])}, "
              f"{edge_pct(p['worked_duty'] / p['rating'] * 100, DUTY_LINES)}%")
    return s


def figure_basis(src: dict) -> str:
    """One line saying what went into the high figure."""
    if src["sec"] is not None:
        zpart = f"utility letter {amps(src['sec'])}" + (f", Z {fmt(src['z'], 4)}% x {TOL:g}" if src["z"] else "")
    else:
        zpart = f"Z {fmt(src['z'], 4)}% x {TOL:g}"
    motors = f"motors {amps(src['motor_isc'])} at every point" if src["motor"] > 0 else "no motors, by your numbers"
    return f"High figure: {zpart}, 25 C wire, {motors}"


def fault_figures(prefix: str, p: dict, src: dict) -> list:
    """Answer lines for one point: every fault worked or bounded, high and lower. "used for the check" on the one
    whose duty was checked."""
    out = []
    for c in p["cands"]:
        kind = c[0]
        label = ("three-phase bolted" if kind == "three-phase" else
                 "line-to-line bolted" if kind == "line-to-line" else kind)
        bal = kind in ("three-phase", "line-to-line")
        use = ", used for the check" if (p["rating"] is not None and kind == p["kind"]) else ""
        low = "lower figure, from the utility's letter" if (bal and src["sec"] is not None) else "lower figure"
        out += [(f"{prefix}, {label}, high figure{use}", amps(c[2])), (f"{prefix}, {label}, {low}", amps(c[1]))]
    return out


def unique_names(names: list, what: str) -> None:
    """Names are compared without capitals."""
    low = [n.strip().lower() for n in names]
    dupes = sorted({names[i] for i, x in enumerate(low) if low.count(x) > 1}, key=str.lower)
    if dupes:
        raise ValueError("Two points share a name: " + ", ".join(dupes) + " (names are compared without capitals). "
                         f"Every {what} needs its own name so the results can't get mixed up. Ask what each one is "
                         "called on the drawings.")


def refuse_reserved(names: list, what: str) -> None:
    bad = [n for n in names if n.strip().lower() in RESERVED_NAMES]
    if bad:
        raise ValueError(f"A {what} is named {bad[0]!r}. The answer already uses that word for the transformer, so the "
                         "results would get mixed up. Give the board its name off the drawings, like MDP or SWBD-1.")


def checked_count(points: list) -> tuple:
    return sum(1 for p in points if p["rating"] is not None), len(points)


def leans_high(src: dict) -> str:
    """One line on what leaned high, claiming only what was done."""
    parts = []
    if src["sec"] is not None:
        parts.append("the utility letter used as given, with the larger X/R" +
                     (", and the high figure on 0.90 x the impedance" if src["z"] is not None else ""))
    else:
        parts.append(f"the impedance taken 10 percent low ({fmt(src['z'], 4)} x {TOL:g})")
    parts.append("the wire cold at 25 C")
    if src["motor"] > 0:
        parts.append(f"the motors feeding {amps(src['motor_isc'])} in at every point" +
                     (", the whole transformer counted as motors" if src["motor_defaulted"] else ""))
    if src["util"] is None and src["sec"] is None:
        parts.append("no utility figure, so an infinite bus")
    if src["lg"]:
        parts.append("line to ground worked as a grounded wye")
    return ", ".join(parts[:-1]) + ", and " + parts[-1] if len(parts) > 1 else parts[0]


def lower_figure(src: dict) -> str:
    if src["sec"] is not None:
        return ("The lower figure is from the utility's letter, used as given, with warm wire and no motors. It is "
                "not the lowest the fault can be: the arc itself pulls it lower. For arc flash the engineer needs both "
                "figures.")
    s = "The lower figure is the nameplate impedance, warm wire at 75 C, and no motors"
    if src["util"] is None:
        s += ", on an infinite bus"
        pull = "A real utility, impedance at the top of its tolerance, and the arc itself all pull it lower"
    else:
        pull = "Impedance at the top of its tolerance and the arc itself both pull it lower"
    return s + ". It is not the lowest the fault can be. " + pull + ". For arc flash the engineer needs both figures."


NOT_COUNTED = ("worked for one source only: a closed tie, a second transformer in parallel, or a generator that can "
               "run in parallel roughly doubles it; voltage taken at nominal, and a service running 5 percent high "
               "has 5 percent more (the 10 percent off the impedance covers that); a current-limiting fuse upstream "
               "and the primary feeder's own impedance not counted; a wye-wye bank with a delta tertiary not covered")


def common_warnings(r: Result, src: dict, points: list) -> None:
    r.warn("The high figure is the one every interrupting check uses. It leans high on purpose: " + leans_high(src)
           + ". " + lower_figure(src))
    r.warn("Not counted here: " + NOT_COUNTED + ".")
    r.warn("Feeder length and wire size lower the figure, and nothing here can check them. Read every length and every "
           "wire size back digit by digit.")
    unb = [p["name"] for p in points if p["unbalanced"]]
    if src["ln"]:
        r.warn("Line to neutral is worked with the half-winding model (transformer R x 1.5, X x 1.2, on half the "
               "voltage), with the neutral taken the same size as the line wires. It runs highest near the "
               "transformer. An unbalanced fault governed at: " + (", ".join(unb) if unb else "no point") + ".")
    if src["lg"]:
        r.warn("Line to ground is worked at every point as a grounded wye: I_LG = 3 x Vln / |2 x Z1 + Z0|, with the "
               "transformer's zero-sequence at 0.85 of its impedance for the high figure and the feeder's equal to its "
               "positive-sequence. On a true three-wire delta that fault does not exist and the figure is a few percent "
               "heavy. An unbalanced fault governed at: " + (", ".join(unb) if unb else "no point") + ".")
    if src["light"]:
        r.warn("Three-phase at 220 to 250 V may be a high-leg delta. The line-to-neutral fault on a lighting winding is "
               "taken as a bound, 1.5 times the three-phase figure. A bound at or under 85 percent of a rating passes; "
               "over that it is MARGINAL, and the engineer works the real one.")
    if src["lg_bound"] or src["ln_bound"]:
        r.warn("A letter with no percent impedance: the three-phase figure is the letter's, and the unbalanced fault is "
               "a bound with the transformer's own share taken as nothing. Give the nameplate impedance and the real "
               "figure can be worked.")
    if src["phase"] == 1 and not (src["ln"] or src["ln_bound"]):
        r.warn("Single-phase under 200 V is worked as two-wire: no line-to-neutral fault.")
    unknown = [p["name"] for p in points if p["rating"] is not None and p.get("dev_eff", p["dev"]) in (None, "unknown")]
    if unknown:
        r.warn("No device the calculator knows for " + ", ".join(unknown) + ", so the multiplying factor was worked as "
               "a molded case breaker and as a fused power breaker and the larger was used. Tell me the device: molded "
               "case, insulated case, power circuit breaker (fused or unfused, 22,000 A and up), or fuse.")
    dev_only = [p["name"] for p in points if p["rating"] is None and p["dev"] is not None]
    if dev_only:
        r.warn("A device type was given for " + ", ".join(dev_only) + " but no interrupting rating, so nothing was "
               "checked there. Read the rating off the label and run it again.")
    over_test = [p for p in points if p["mf"] > 1]
    if over_test:
        r.warn("X/R runs past the device's test X/R at " + ", ".join(p["name"] for p in over_test) +
               ", so a multiplying factor raised the duty there. The factor formula is believed to match IEEE 1015; "
               "the engineer confirms it.")
    ph_word = "three" if src["phase"] == 3 else "single"
    r.warn(f"I read the transformer as {fmt(src['kva'])} kVA, {src['fla']:,.1f} A full-load at {fmt(src['v'])} V "
           f"{ph_word}-phase, with a {fmt(src['main'])} A main. Read the kVA and the impedance back digit by digit. A "
           "bank of three entered as one unit puts every figure about three times low, and a dropped zero ten.")
    r.warn("This is not an arc-flash study and gives no PPE level. A lower fault can mean a slower trip and more "
           "energy. Run arc-flash-prep to gather what the engineer needs.")


def motor_answer(src: dict) -> str:
    if src["motor"] > 0:
        big = src.get("motor_big", 0.0)
        tail = f" ({fmt(big)} A of motors of 50 hp or more at 6 times or more)" if big > 0 else ""
        return f"{fmt(src['motor'])} A x {src['mult']:g}{tail}{src['motor_note']}, at full value at every point"
    return "none counted: no motors, by your numbers"


# ---------------------------------------------------------------- the calculator
BUS_RUN_WORDS = ("busway", "bus way", "bus", "bused", "bussed", "close coupled")


def _run_is_bus(seg: dict, where: str) -> bool:
    if not given(seg, "run"):
        return False
    raw = seg.get("run")
    t = _words(raw).strip()
    if t not in BUS_RUN_WORDS:
        raise ValueError(f"Input 'run' on {where} is {raw!r}. It takes only \"busway\" (also bus, bused, close "
                         "coupled), for a stretch with no cable. For cable, leave run off and give length_ft, "
                         "material, size, conduit, and sets. Ask.")
    wire = [k for k in WIRE_KEYS if k in _keys(seg)]
    if wire:
        raise ValueError(f"{where} was given as busway and with wire inputs too ({', '.join(wire)}). Busway takes the "
                         "place of the wire. Ask which it is: busway with no cable, or a cable feeder.")
    return True


def _name(seg: dict, key: str, default: str) -> str:
    if not given(seg, key):
        return default
    raw = seg.get(key)
    if isinstance(raw, bool) or not isinstance(raw, (str, int, float)):
        raise ValueError(f"Input '{key}' should be the board's name in words, got {raw!r}. Ask.")
    return str(raw).strip()


@register("fault-current", "Available fault current at one transformer and down its feeders, against each "
          "interrupting rating.", EXAMPLE, TALK, contract=True)
def fault_current(inputs: dict) -> Result:
    _refuse_keys(inputs, TOP_KEYS, "")
    local_codes.uses(services=True, circuit="power")
    segs = inputs.get("segments") if given(inputs, "segments") else []
    if not isinstance(segs, list):
        raise ValueError("'segments' should be a list of feeders, in order from the transformer.")
    for i, seg in enumerate(segs):
        if not isinstance(seg, dict):
            raise ValueError(f"Segment {i + 1} should be a feeder with its name, length, and wire. Ask.")
        _refuse_keys(seg, SEGMENT_KEYS, f" on segment {i + 1}")
    r = Result("fault-current", "Available fault current", inputs, {})
    tname = _name(inputs, "terminals_name", "Terminals")
    names = [tname] + [_name(seg, "name", f"Point {i + 1}") for i, seg in enumerate(segs)]
    refuse_reserved(names[1:], "segment")
    unique_names(names, "point")
    src = source(r, inputs)
    tdev = device_type(inputs, "terminals_device_type", r, tname)
    given_t = rating(inputs, "terminals_rating", tdev, r, tname)
    rated_t, pairs_t = rating_at_voltage(r, inputs.get("terminals_device_type"), given_t, src, tname)
    points = [point(r, src, tname, 0.0, 0.0, 0.0, rated_t, tdev, terminals=True)]
    points[0].update(label=None, bad_wire=False, busway=False, dev_words=inputs.get("terminals_device_type"),
                     dev_pairs=pairs_t, rating_from_words=given_t if rated_t != given_t else None)
    frl = frh = fx = 0.0
    bus_names, chain, prev_amp = [], [], None
    runs = []   # per segment: (75 C ampacity or None for busway, (R warm, R cold, X) of that feeder)
    for name, seg in zip(names[1:], segs):
        if _run_is_bus(seg, name):
            above = points[-1]["name"]
            r.step(f"Feeder to {name}: busway", "busway is taken to add no impedance, which leans high: the fault at "
                   f"{name} is the fault at {above}", f"run: {seg.get('run')}", "0 ohms")
            f = {"r_low": 0.0, "r_high": 0.0, "x": 0.0, "small_parallel": False, "label": "busway, 0 ohms"}
            bus_names.append(name)
        else:
            f = feeder(r, seg, name, src)
            if prev_amp is not None:
                bigger = f["amp75"] > prev_amp + 1e-9
                r.step(f"Feeder to {name} against the feeder above it (the chain doubt)", "a chain gets smaller as it "
                       "goes; a feeder with more ampacity than the one above it is worked again as fed from higher up",
                       f"{fmt(f['amp75'])} A against {fmt(prev_amp)} A",
                       "larger, worked as a bound" if bigger else "not larger")
                if bigger:
                    chain.append((name, f["amp75"], prev_amp))
            prev_amp = f["amp75"]
        runs.append((None if name in bus_names else f["amp75"], (f["r_low"], f["r_high"], f["x"])))
        frl, frh, fx = frl + f["r_low"], frh + f["r_high"], fx + f["x"]
        dev = device_type(seg, "device_type", r, name)
        above = points[-1]["name"]
        given_s = rating(seg, "interrupting_rating", dev, r, name)
        rated_s, pairs_s = rating_at_voltage(r, seg.get("device_type"), given_s, src, name)
        p = point(r, src, name, frl, frh, fx, rated_s, dev, fed_from=above)
        p.update(dev_words=seg.get("device_type"), dev_pairs=pairs_s,
                 rating_from_words=given_s if rated_s != given_s else None)
        p.update(label=f["label"], bad_wire=f["small_parallel"], busway=name in bus_names)
        points.append(p)
    # The chain doubt, worked as a bound: a board whose feeder carries more than the one above it is also worked as fed
    # from the transformer's terminals, over its own feeder, and so is every board below it. That is the most it can
    # see wherever it is really fed from, the gear at the terminals included.
    removed_idx, moves = set(), []
    for i, (amp_i, _) in enumerate(runs):
        if amp_i is not None and any(c[0] == names[i + 1] for c in chain):
            removed_idx.update(range(0, i))
            moves.append((names[i + 1], names[0], names[i]))
        if moves:
            gone = tuple(sum(runs[k][1][t] for k in removed_idx) for t in range(3))
            fed_higher_bound(r, src, points[i + 1], gone, moves)
    chi_lines = chicago_methods(r, [(nm, sg.get("conduit")) for nm, sg in zip(names[1:], segs)
                                    if given(sg, "conduit")])
    chi_lines.update(chicago_service(r, inputs, src["main"]))
    if len(segs) > 1:
        r.warn(CHAIN_SAID)
    if chain:
        r.warn("A feeder carries more than the feeder above it at " + ", ".join(n for n, _, _ in chain) + ". That is "
               "ordinary when a long run was upsized for drop. Each board from there down was also worked as fed from "
               "the transformer's terminals, over its own feeder; where that reads worse, the check is MARGINAL.")

    for p in points:
        judge(r, p)
    unrated = [p["name"] for p in points if p["rating"] is None]
    if unrated:
        r.warn("No interrupting rating given for " + ", ".join(unrated) + ". Nothing was checked there. Read the "
               "rating off the breaker or the gear label and run it again.")
    if bus_names and chicago.on():
        r.use_table("chicago_added_requirements")
        r.warn(chicago.requirement("busway") + ". Busway at " + ", ".join(bus_names) + ".")
    if bus_names:
        r.warn("Busway at " + ", ".join(bus_names) + " is taken to add no impedance, which leans high. A long busway "
               "run brings the real figure down a little.")
    if not segs:
        r.warn("No feeders given, so only the transformer terminals are worked.")
    common_warnings(r, src, points)

    n_checked, n_all = checked_count(points)
    fails = [p["name"] for p in points if p["status"] == "fail"]
    marg = [p["name"] for p in points if p["status"] == "marginal"]
    failed = [c.name for c in r.checks if not c.passed]
    r.answer = {"result": headline(points, failed, src)}
    if any(c.name == "Chicago service size" and c.state == "marginal" for c in r.checks):
        r.answer["result"] = f"MARGINAL in Chicago: {CHI_MAIN_ASK}. " + r.answer["result"]
    r.answer.update(chi_lines)
    t = points[0]
    for p in points:
        where = p["name"].lower() if p is t and p["name"] == "Terminals" else p["name"]
        r.answer.update(fault_figures(f"fault current at {where}", p, src))
        r.answer[f"fault that governs at {where}"] = p["kind"]
        r.answer[f"duty checked at {where}"] = duty_answer(p) + (f"; {p['name']}, fed from {p['fed_from']}"
                                                                  if p.get("fed_from") else "")
        if p.get("moved_shown"):
            d, pc, st = p["moved_shown"]
            r.answer[f"duty if fed from higher up at {where}"] = f"{amps(d)}, {edge_pct(pc, DUTY_LINES)}%, {st.upper()}"
        if p.get("inf_shown"):
            d, pc, st = p["inf_shown"]
            r.answer[f"duty on an infinite bus at {where}"] = f"{amps(d)}, {edge_pct(pc, DUTY_LINES)}%, {st.upper()}"
        if p.get("nomotor") is not None:
            nm = p["nomotor"]
            r.answer[f"duty with no motors at {where}"] = f"{amps(nm['duty'])}, {edge_pct(nm['duty'] / p['rating'] * 100, DUTY_LINES)}%"
    not_checked = f"; not checked: {', '.join(unrated)}" if unrated else ""
    r.answer["points checked against a rating"] = f"{n_checked} of {n_all}{not_checked}"
    if fails:
        r.answer["over their rating"] = ", ".join(fails)
    elif unrated:
        r.answer["over their rating"] = (f"none of the {n_checked} checked; {', '.join(unrated)} not checked"
                                         if n_checked else f"nothing checked; {', '.join(unrated)} not checked")
    else:
        r.answer["over their rating"] = "none"
    r.answer["marginal, engineer to confirm"] = ", ".join(marg) if marg else "none"
    r.answer["failed checks"] = "; ".join(failed) if failed else "none"
    wires = [p["name"] for p in points if p["bad_wire"]]
    if wires:
        r.answer["parallel sets under 1/0"] = ", ".join(wires)
    if src["doubts"]:
        r.answer["in doubt, so no clean pass"] = "; ".join(doubt_reasons(points[0]))
    r.answer["what leaned high"] = leans_high(src)
    r.answer["not counted"] = NOT_COUNTED
    r.answer["feeder lengths"] = ("one-way, from the board above" +
                                  (", counted out and back on single-phase" if src["phase"] == 1 else "") +
                                  "; read every length back digit by digit")
    r.answer["transformer full-load amps"] = (f"{src['fla']:,.1f} A, {'single' if src['phase'] == 1 else 'three'}-phase, "
                                              f"main {fmt(src['main'])} A")
    r.answer["motor load counted"] = motor_answer(src)
    r.figure_svg = _figure(src, points, len(failed))
    return r


def headline(points: list, failed: list, src: dict) -> str:
    n_checked, n_all = checked_count(points)
    fails = [p["name"] for p in points if p["status"] == "fail"]
    marg = [p["name"] for p in points if p["status"] == "marginal"]
    unrated = [p["name"] for p in points if p["rating"] is None]
    parts = []
    if fails:
        parts.append(", ".join(fails) + (" is" if len(fails) == 1 else " are") + " over the interrupting rating")
    other = [c for c in failed if not any(c.startswith(f"{n}: ") for n in fails)]
    if other:
        parts.append(f"{len(other)} other failed check" + ("s" if len(other) > 1 else "") + ": " + "; ".join(other))
    if marg:
        parts.append(", ".join(marg) + " MARGINAL")
    if not fails and not other and not marg and n_checked:
        parts.append("every checked point at or under 85 percent of its rating")
    parts.append(f"{n_checked} of {n_all} points checked against a rating" +
                 (f", {', '.join(unrated)} not checked" if unrated else ""))
    if src["doubts"] or any(p.get("inf_shown") or p.get("point_doubts") or p.get("moved_shown") for p in points):
        parts.append("no clean pass while the answer is in doubt")
    parts.append("worked for one source only")
    return ". ".join(_cap(x) for x in parts) + "."


# ---------------------------------------------------------------- picture
def status_colors(status):
    """Fill and stroke for a check state. Green clean, blue marginal, red fail, grey nothing to check."""
    if status == "ok":
        return svg.OK_TINT, svg.OK
    if status == "marginal":
        return svg.ACCENT_TINT, svg.ACCENT
    if status == "fail":
        return svg.RISK_TINT, svg.RISK
    return svg.BG, svg.MUTED


def source_label(src: dict) -> str:
    if src["sec"] is not None:
        return f"utility letter {kA(src['sec'])} at secondary"
    if src["util"] is not None:
        if src["util_high"] is not None:
            return f"utility {fmt(src['util'] / 1000)}/{fmt(src['util_high'] / 1000)} MVA (low/high)"
        return f"utility {fmt(src['util'] / 1000)} MVA"
    return "infinite bus"


def _short(s: str, n: int) -> str:
    return s if len(s) <= n else s[: n - 1].rstrip() + "."


def text_width(s: str, size: float, bold: bool = False) -> float:
    """Rough rendered width in pixels, a little generous."""
    return len(s) * size * (0.62 if bold else 0.57)


NAME_RIGHT = 172      # point names end here
SX = 230              # the one-line runs down this x
BUS_HALF = 45         # bus bar half length
TAG_X = 300           # high-figure tag starts here
LABEL_X = SX + 14     # feeder labels between rows start here
BAR_X, BAR_W = 470, 250
RIGHT_X = 732         # rating words start here; they end by 872
ROW_GAP_MIN, ROW_GAP_MAX = 70, 112
KIND_SHORT = {"line-to-neutral": "L-N governs", "line-to-ground": "L-G governs",
              "line-to-neutral bound": "L-N bound governs", "line-to-ground bound": "L-G bound governs"}


def _doubt_notes(src: dict, points: list) -> list:
    notes = []
    for key, _ in src["doubts"]:
        if key == "kva":
            d = max(src["kva_doubts"], key=lambda x: x["ratio"])
            if d.get("kind") == "letter":
                # The letter is measured against what the transformer can deliver, not against full-load amps.
                notes.append(f"kVA in doubt, letter {d['ratio']:.1f} x what it can give")
            else:
                what = ("main" if d["what"].endswith("main")
                        else _short(d["what"].replace("the feeder to ", ""), 12) + " feeder")
                notes.append(f"kVA in doubt, {what} {d['ratio']:.1f} x FLA")
        elif key == "impedance":
            notes.append(f"impedance {fmt(src['z'], 4)}% in doubt, a slipped decimal?")
    if any(p.get("point_doubts") or p.get("moved_shown") for p in points):
        notes.append("chain in doubt, feeder larger than the one above")
    if any(p.get("inf_shown") for p in points):
        notes.append(f"utility {src['level'] / src['kva']:.0f} x kVA, infinite bus worse")
    over = [p for p in points if p["rating"] is not None and p["gov_is_bound"] and p["status"] in ("marginal", "fail")
            and p["duty"] / p["rating"] > MARGIN + 1e-12]
    if over:
        kind = "L-G" if "ground" in over[0]["kind"] else "L-N"
        if src["light"]:
            notes.append("240 V L-N bound; an engineer's study works it")
        else:
            notes.append(f"{kind} upper bound; the transformer %Z works it")
    return notes


def _figure(src, points, n_failed: int) -> str:
    n = len(points)
    notes = _doubt_notes(src, points)
    head_y = 164 + 18 * len(notes)
    first_y = head_y + 34
    gap = ROW_GAP_MAX if n < 2 else max(ROW_GAP_MIN, min(ROW_GAP_MAX, (560 - 88 - first_y) / (n - 1)))
    ys = [first_y + i * gap for i in range(n)]
    height = max(560, int(ys[-1] + 88))
    zword = f"{fmt(src['z'], 4)}% Z nameplate" if src["z"] is not None else "Z not given"
    sub = (f"{fmt(src['kva'])} kVA, {fmt(src['v'])} V {'single' if src['phase'] == 1 else 'three'}-phase, "
           f"{zword}, X/R {fmt(src['xr'])}, main {fmt(src['main'])} A, {source_label(src)}")
    c = svg.Canvas(900, height, "Available fault current", _short(sub, 110))
    # The legend words go on only when the whole line fits; a line cut in the middle of them reads as a mistake.
    basis = figure_basis(src)
    legend = basis + ". Tag: high figure. Bar: duty."
    c.text(28, 86, legend if len(legend) <= 118 else _short(basis, 118), 12, svg.SECONDARY)
    c.circle(SX, 112, 12, svg.WHITE, svg.INK, 2)
    c.circle(SX, 132, 12, svg.WHITE, svg.INK, 2)
    c.text(SX + 26, 118, f"{fmt(src['kva'])} kVA transformer", 13, svg.INK, "start", "700")
    c.text(SX + 26, 136, f"FLA {src['fla']:,.0f} A", 11.5, svg.SECONDARY)
    c.line(SX, 144, SX, ys[-1], svg.INK, 2.5)

    rated = [p for p in points if p["rating"] is not None]
    fails = [p for p in rated if p["status"] == "fail"]
    marg = [p for p in rated if p["status"] == "marginal"]
    n_checked, n_all = checked_count(points)
    count = f"{n_checked} of {n_all} checked"
    if n_failed:
        lead = f"{len(fails)} over rating" if len(fails) == n_failed else f"{n_failed} failed"
        c.verdict(470, 122, False, lead + (f", {len(marg)} marginal" if marg else "") + f", {count}")
    elif marg:
        c.tag(470, 122, f"CHECK  {len(marg)} marginal, {count}", svg.ACCENT_TINT, svg.ACCENT, svg.ACCENT, 14,
              anchor="start")
    elif rated and n_checked == n_all:
        c.tag(470, 122, f"All {n_all} points at or under 85% of rating", svg.OK_TINT, svg.OK, svg.OK, 14,
              anchor="start")
    else:
        c.tag(470, 122, f"{n_checked} of {n_all} points checked against a rating", svg.BG, svg.MUTED, svg.INK, 14,
              anchor="start")
    for i, note in enumerate(notes):
        c.text(470, 156 + 18 * i, _short("MARGINAL: " + note, 58), 11, svg.ACCENT, "start", "600")
    c.text(470, head_y, "Duty against the gear rating (dashed line is 85%)", 12.5, svg.SECONDARY, "start", "600")

    full = max([p["duty"] for p in points] + [p["rating"] for p in rated]) * 1.08
    for i, (p, y) in enumerate(zip(points, ys)):
        st = p["status"]
        bad = st == "fail" or p["bad_wire"]
        col = svg.RISK if bad else svg.INK
        c.text(NAME_RIGHT, y + 5, _short(p["name"], 17), 13, col, "end", "700")
        if p["unbalanced"]:
            c.text(NAME_RIGHT, y + 22, KIND_SHORT[p["kind"]], 11, svg.SECONDARY, "end")
        c.line(SX - BUS_HALF, y, SX + BUS_HALF, y, col, 5, cap="butt")
        fill, stroke = status_colors(st)
        c.tag(TAG_X, y + 4, amps(p["isc_high"]), fill, stroke, svg.INK, 14, anchor="start")
        bar_col = {"ok": svg.OK, "marginal": svg.ACCENT, "fail": svg.RISK}.get(st, svg.MUTED)
        # The rating mark is drawn here, not by the bar, so a bound past the rating that is MARGINAL stays blue.
        c.bar(BAR_X, y - 7, BAR_W, 14, p["duty"] / full, bar_col, None)
        if p["rating"]:
            rx = BAR_X + BAR_W * min(1.0, p["rating"] / full)
            c.line(rx, y - 13, rx, y + 13, svg.INK, 2)
            mx = BAR_X + BAR_W * MARGIN * p["rating"] / full
            c.line(mx, y - 11, mx, y + 11, svg.INK, 1.2, dash="3 2")
            word = {"ok": "rated", "marginal": "MARGINAL", "fail": "OVER"}.get(st, "rated")
            c.text(RIGHT_X, y + 5, f"{word} {kA(p['rating'])}",
                   12.5, svg.RISK if st == "fail" else (svg.ACCENT if st == "marginal" else svg.SECONDARY),
                   "start", "600")
            c.text(RIGHT_X, y + 26, f"X/R {p['xr']:.1f}" + (f", x{p['mf']:.3f}" if p["mf"] > 1 else ""), 11,
                   svg.SECONDARY, "start")
        else:
            c.text(RIGHT_X, y + 5, "no rating given", 12.5, svg.MUTED, "start")
        low = f"lower {amps(p['isc_low'])}" + (f", duty {amps(p['duty'])}" if p["mf"] > 1 else "")
        c.text(BAR_X, y + 26, low, 11, svg.SECONDARY, "start")
        if p["label"]:
            c.text(LABEL_X, (ys[i - 1] + y) / 2 + 4, _short(p["label"], 28), 11.5,
                   svg.RISK if p["bad_wire"] else svg.SECONDARY, "start", "600")
    c.caption("Bolted fault, high figure for the checks, one source. Lengths one-way. Not an arc-flash study.")
    return c.render()
