"""Motor feeder: one feeder to motors, compressors, marked units and other loads. Built to contracts/motor-feeder.md,
which is the authority.

Every input it takes is on that page, and nothing else is read, so core.run refuses anything else by name.
"""
from __future__ import annotations

import itertools
import re

from . import local_codes, svg, tables
from .calc_continuous_load import term_col, terminal_marking
from .calc_hvac_equipment import ROUNDING_AMPS, _amps_list
from .calc_motor_circuit import PLATE_HIGH, PLATE_HIGH_SLOW, PLATE_LOW, SLOW_RPM, _class_cc
from .core import Result, fmt, line_to_line, need, phase_of, register, yes_no, article
from .motor_common import (CC, CC_MAX_AMPS, DRIVE_WORDS, _column, _hp, _min, _motor_type, _num, _row, duty_and_scope,
                           equipment_ground, hp_shown, location, site_checks, sz, wire_text)

# Hand case 9 of the contract: Annex D Example D8, on non-time-delay fuses.
EXAMPLE = {
    "volts": 460,
    "phase": 3,
    "material": "cu",
    "feeder_device": "non-time-delay fuse",
    "motors": [
        {"hp": 25, "motor_type": "squirrel cage, design B", "branch_device": "non-time-delay fuse"},
        {"hp": 30, "motor_type": "wound rotor", "branch_device": "non-time-delay fuse"},
        {"hp": 30, "motor_type": "wound rotor", "branch_device": "non-time-delay fuse"},
    ],
}

TALK = [
    "What does the feeder serve? List each motor with its horsepower and kind, each compressor with its RLA, each unit "
    "with an MCA and MOCP on the plate, and anything else in amps.",
    "What voltage, and is everything three-phase, or everything single-phase? 600 volts and under.",
    "For each motor, what protects its branch: an inverse-time breaker, dual-element fuses, or non-time-delay fuses? "
    "Is any motor on a drive? Then the drive's rated input amps and the breaker or fuse the drive maker calls for.",
    "Is any motor slow (under 1,200 rpm) or built for high torque? Then its nameplate amps. Any shaded-pole or PSC fan "
    "or blower? Then its nameplate amps.",
    "For the other loads: which run three hours or more (continuous), and which are electric heat?",
    "Is anything interlocked so it never runs with something else, like heat and cooling?",
    "Does the feeder use a breaker or fuses? What fuse class is marked? Copper or aluminum? Are the lugs marked 75 C?",
    "What is in now: the feeder wire size and sets, and the feeder breaker or fuse? I will check them.",
    "What does it run in, how long, and is it on a roof?",
]

tables.TABLES.setdefault("motor_feeder_percent", {
    "basis": "rule",
    "believed_to_match": "430.24 (feeder conductors: 125 percent of the highest-rated motor's full-load current, 100 "
                         "percent of the other motors, 125 percent of continuous and 100 percent of noncontinuous "
                         "other loads; Exception No. 2 sends motor-operated electric heat to 424.3(B), 125 percent), "
                         "430.62(A) and 430.63 (the feeder device: the largest branch device's maximum plus the "
                         "full-load currents of the other motors, plus the other loads, continuous at 125 percent as "
                         "215.3 holds a feeder device), and the light end of a marked unit: its minimum circuit "
                         "ampacity divided by 1.25, because the MCA carries 125 percent of the unit's largest motor "
                         "(440.33, 440.4(B))",
    "values": {"largest motor": 125, "other motors": 100, "continuous other load": 125,
               "noncontinuous other load": 100, "electric heat": 125, "MCA light end, divided by": 1.25},
})

BRANCH_DEVICES = ("non-time-delay fuse", "dual-element fuse", "instantaneous-trip breaker", "inverse-time breaker")
BASIS = ("Table ampacity at 30 C with three or fewer current-carrying wires, before any correction for heat or "
         "bundling. Run wire-derating for that")
NOT_FOR = ("It does not do 430.26 demand factors, feeder taps (430.28), motor control centers (430.94), duty other "
           "than continuous, multispeed, synchronous or DC motors, single-phase compressors, units or other loads on "
           "a three-phase feeder, the neutral, or over 600 V.")
INST = "instantaneous-trip breaker"
LINE_NAMES = ("A", "B", "C")
ARRANGEMENTS_MAX = 3 ** 8     # past this many arrangements of unlined rows, the most even spread is used
LINES_ASK = ("Give the lines it is on: A-B, B-C or C-A line to line, or A-N, B-N or C-N line to neutral. Ask the user, "
             "or leave it out and the calculator counts it on the most heavily loaded line.")
VOLTS_RULE = ("The table currents are for the motor's own rated voltage (believed to match 430.6(A)(1) and the notes "
              "to Tables 430.248 and 430.250): a 200 V motor on a 208 V system reads 200 V, 230 V on 240 reads 230, "
              "460 on 480 reads 460, 575 on 600 reads 575")


SLOW = "a motor built for under 1,200 rpm or for high torque"
FAN_TYPE = re.compile(r"\bshaded\s*pole\b|\bpsc\b|\bpermanent\s*split\b|\bsplit\s*capacitor\b")
TABLE_RULE = ("the feeder counts a motor at the table full-load current for its horsepower, never the nameplate "
              "(believed to match 430.6(A)(1)); the nameplate amps set the overload (430.6(A)(2)), which is the "
              "branch's: run motor-circuit for it")
NAMEPLATE_ROWS = (f"Only {SLOW} (low_speed_or_high_torque yes, or an rpm under 1,200), or a shaded-pole or PSC fan or "
                  "blower named in its motor type, is counted at its nameplate amps, given as nameplate_fla")


def _pct(key: str) -> float:
    return float(tables.lookup("motor_feeder_percent", key))


def _words(v) -> str:
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", str(v).lower()).split())


def _type_words(v):
    """Read the motor type for what 430.6(A) turns on: (a torque motor, the low-speed or high-torque words found,
    the type with those words taken out). An rpm pair or a high/low pair is left in for the speed refusal."""
    low = str(v).lower()
    s = _words(v)
    torque = bool(re.search(r"\btorque\s+motors?\b", s)) and not re.search(r"\bhigh\s+torque\s+motors?\b", s)
    found, cleaned = [], low
    if not re.search(r"\d\s*/\s*\d", low):
        for mt in re.finditer(r"(\d+(?:\.\d+)?)\s*rpm\b", low):
            if float(mt.group(1)) < SLOW_RPM:
                found.append(mt.group(0))
                cleaned = cleaned.replace(mt.group(0), " ")
    if not re.search(r"high\s*(?:/|-|,|and|or)?\s*(?:low|slow)[\s-]*speed", cleaned):
        for pat in (r"\b(?:low|slow)[\s-]*speed\b", r"\bslow\b"):
            mt = re.search(pat, cleaned)
            if mt:
                found.append(mt.group(0))
                cleaned = cleaned[:mt.start()] + " " + cleaned[mt.end():]
    mt = re.search(r"\b(?:high|hi)[\s-]*torque\b", cleaned)
    if mt and not torque:
        found.append(mt.group(0))
        cleaned = cleaned[:mt.start()] + " " + cleaned[mt.end():]
    return torque, found, " ".join(cleaned.replace(",", " ").split())


def _plate(row, key, label):
    raw = row.get(key)
    if isinstance(raw, str) and "/" in raw:
        raise ValueError(f"Input '{label}' is {raw!r}, two figures in one. A plate with a heat kit, or a dual-voltage "
                         "plate, prints a row for each. Give the one figure for this job. Ask the user to read it.")
    return need({label: raw}, label, float, positive=True)


def _branch_device(v, label):
    s = " ".join(re.sub(r"[^a-z ]", " ", str(v).lower()).split())
    if "short circuit protector" in s:
        raise ValueError(f"Input '{label}' is {v!r}. A motor short-circuit protector (430.52(C)(7)) is not worked "
                         "here. Tell the user.")
    if _class_cc(s, label):
        return CC
    if "instantaneous" in s or "mcp" in s.split() or "motor circuit protector" in s:
        return INST
    if "non" in s and "delay" in s:
        return "non-time-delay fuse"
    if "dual" in s or ("time delay" in s and "fuse" in s) or s == "time delay":
        return "dual-element fuse"
    if "breaker" in s or s in ("cb", "inverse time"):
        return "inverse-time breaker"
    raise ValueError(f"Input '{label}' is {v!r}. Is the branch protected by an inverse-time breaker, dual-element "
                     "(time delay) fuses, non-time-delay fuses, or Class CC fuses? Ask the user.")


def _feeder_device(v):
    s = " ".join(re.sub(r"[^a-z ]", " ", str(v).lower()).split())
    if _class_cc(s, "feeder_device"):
        return CC
    if "instantaneous" in s:
        raise ValueError(f"Input 'feeder_device' is {v!r}. A feeder is protected by fuses or an inverse-time "
                         "breaker. Ask the user which.")
    if "fuse" in s:
        return "fuse"
    if "breaker" in s or s == "cb":
        return "breaker"
    raise ValueError(f"Input 'feeder_device' is {v!r}. Is the feeder protected by a breaker or by fuses? Ask the user.")


def _feeder_column(v, fkind):
    """The column of Table 430.52 for the feeder's own device, which 430.62(A) Exception No. 1 reads for an
    instantaneous-trip branch: None for fuses not said to be dual-element or non-time-delay."""
    if fkind == "breaker":
        return "inverse-time breaker"
    s = " ".join(re.sub(r"[^a-z ]", " ", str(v).lower()).split())
    if "cc" in s.split() or ("non" in s and "delay" in s):
        return "non-time-delay fuse"       # Table 430.52's note puts time-delay Class CC there too
    if "dual" in s or "time delay" in s:
        return "dual-element fuse"
    return None


def _lines(v, label):
    """(the lines, line to neutral or not) from 'A-B', 'AB', 'C-A', 'A-N', 'A'."""
    s = str(v).strip().upper()
    if not re.fullmatch(r"[ABCN][\s\-/,]*[ABCN]?", s):
        raise ValueError(f"Input '{label}' is {v!r}. {LINES_ASK}")
    got = [c for c in s if c in "ABCN"]
    phases = [c for c in got if c != "N"]
    if len(phases) == 1 and len(got) <= 2:
        return frozenset(phases), True
    if len(phases) == 2 and phases[0] != phases[1]:
        return frozenset(phases), False
    raise ValueError(f"Input '{label}' is {v!r}. {LINES_ASK}")


def _row_supply(row, label, phase, volts, col):
    """A motor row's own supply: (phase, motor volts, table, column, line to neutral, lines or None).
    `phase`, `volts`, `col` are the feeder's. Lines None on a single-phase row of a three-phase feeder means not said."""
    rphase = phase_of(row["phase"], f"{label}.phase") if row.get("phase") not in (None, "") else phase
    mv = None
    if row.get("motor_volts") not in (None, ""):
        mv = _num({f"{label}.motor_volts": row["motor_volts"]}, f"{label}.motor_volts", positive=True, maximum=600)
    said = row.get("lines") not in (None, "")
    if phase == 1 and rphase == 3:
        raise ValueError(f"{label} is three-phase on a single-phase feeder. A three-phase motor does not run from it. "
                         "Ask the user which it is.")
    if said and not (phase == 3 and rphase == 1):
        raise ValueError(f"Input '{label}.lines' is for a single-phase motor on a three-phase feeder. "
                         + ("A three-phase motor is on all three lines." if rphase == 3 else
                            "On a single-phase feeder every row is on both lines.") + " Leave it out.")
    if rphase == 3:
        if mv is None:
            return 3, volts, "motor_flc_3ph", col, False, frozenset(LINE_NAMES)
        mv = line_to_line(mv, 3, f"{label}.motor_volts")
        mcol = _column(mv)
        if mcol != col and not (col == "208V" and mcol == "200V"):
            hint = (" A plate marked 208-230 V is rated for 208: give 208." if col == "208V" and mcol == "230V"
                    else "")
            raise ValueError(f"{label}: {article(fmt(mv))} V motor does not belong on {article(fmt(volts))} V feeder. "
                             f"{VOLTS_RULE}.{hint} Ask the user to read the voltage off the nameplate.")
        return 3, mv, "motor_flc_3ph", mcol, False, frozenset(LINE_NAMES)
    # single-phase
    lines, ln_said = _lines(row["lines"], f"{label}.lines") if said else (None, None)
    if phase == 1:
        if mv is None:
            return 1, volts, "motor_flc_1ph", _col_1ph(volts), False, None
        mcol, fcol = _col_1ph(mv), _col_1ph(volts)
        if mcol == "115V" and fcol != "115V":
            raise ValueError(f"{label}: {article(fmt(mv))} V motor on {article(fmt(volts))} V single-phase feeder is connected line "
                             "to neutral. That is not built for a single-phase feeder. Tell the user.")
        if mcol != fcol and not (fcol == "208V" and mcol == "200V"):
            raise ValueError(f"{label}: {article(fmt(mv))} V motor does not belong on {article(fmt(volts))} V feeder. "
                             f"{VOLTS_RULE}. Ask the user to read the voltage off the nameplate.")
        return 1, mv, "motor_flc_1ph", mcol, False, None
    ln = (mv is not None and mv <= 120) or (mv is None and ln_said is True)
    if ln:
        if mv is not None:
            _col_1ph(mv)
        if col not in ("200V", "208V"):
            why = ("a 240 V three-phase feeder is a delta, with no 120 V line to neutral on every line, and a "
                   "high-leg delta is not worked here" if col == "230V" else
                   f"line to neutral on {article(fmt(volts))} V wye is {fmt(round(volts / 3 ** 0.5))} V, and Table 430.248 "
                   "reads only 115, 200, 208 and 230 V")
            raise ValueError(f"{label} is a single-phase motor connected line to neutral: {why}. Tell the user.")
        if ln_said is False:
            raise ValueError(f"{label} is {article(fmt(mv))} V motor, line to neutral, and its lines say "
                             f"{row['lines']!r}, line to line. One of the two was misread. Ask the user.")
        return 1, (mv if mv is not None else 115.0), "motor_flc_1ph", "115V", True, lines
    lv = mv if mv is not None else volts
    try:
        mcol = _col_1ph(lv)
    except ValueError:
        raise ValueError(f"{label} is single-phase on {article(fmt(volts))} V three-phase feeder. In a mix of single-phase "
                         "and three-phase motors a single-phase row reads Table 430.248 at its own voltage, and that "
                         f"table reads 115, 200, 208 and 230 V, not {fmt(lv)} V. Ask the user to read the voltage off the "
                         "nameplate.") from None
    allowed = {"200V": ("200V",), "208V": ("200V", "208V"), "230V": ("230V",)}.get(col, ())
    if mcol not in allowed:
        raise ValueError(f"{label}: {article(fmt(lv))} V single-phase motor does not belong line to line on {article(fmt(volts))} "
                         f"V feeder. {VOLTS_RULE}. Ask the user to read the voltage off the nameplate.")
    if ln_said is True:
        raise ValueError(f"{label} is {article(fmt(lv))} V motor, line to line, and its lines say {row['lines']!r}, line to "
                         "neutral. One of the two was misread. Ask the user.")
    return 1, lv, "motor_flc_1ph", mcol, False, lines


def _col_1ph(volts):
    for lo, hi, col in ((110, 120, "115V"), (200, 200, "200V"), (208, 208, "208V"), (220, 240, "230V")):
        if lo <= volts <= hi:
            return col
    raise ValueError(f"{fmt(volts)} V single-phase is not a column of the single-phase motor table. It reads 115 "
                     "(110 to 120), 200, 208, and 230 (220 to 240). Ask the user to read the voltage.")


def _screen_1ph(v, label):
    """Single-phase motor words: the single-phase row of Table 430.52 covers them, unless they name what is refused."""
    s = " ".join(re.sub(r"[^a-z0-9 ]", " ", str(v).lower()).split())
    words = s.split()
    if "dc" in words or "synchronous" in words or "speed" in s or "spd" in s:
        raise ValueError(f"Input '{label}' is {v!r}. A DC, synchronous or multispeed motor is not worked here. Tell "
                         "the user.")
    if any(w in f" {s} " for w in (f" {d} " for d in DRIVE_WORDS)) or " drive " in f" {s} ":
        raise ValueError(f"Input '{label}' is {v!r}. A motor on a drive is given with drive_input_amps and "
                         "branch_device_amps, not in the motor type.")


def _group(row, label):
    g = row.get("interlock_group")
    if g in (None, ""):
        return None
    return str(g).strip().lower()


@register("motor-feeder", "One feeder to motors, compressors and marked units: wire, breaker or fuse, ground.",
          EXAMPLE, TALK, contract=True)
def motor_feeder(inputs: dict) -> Result:
    duty_and_scope(inputs, {
        "demand_factor": "430.26 demand factors need the authority having jurisdiction's permission and are not in "
                         "this version. Size the feeder without them, or ask the inspector. Tell the user.",
        "feeder_tap": "A feeder tap (430.28) is not worked here. Tell the user.",
        "motor_control_center": "A motor control center is sized by 430.94, not worked here. Tell the user."})
    phase = phase_of(need(inputs, "phase", lambda v: v))
    volts = need(inputs, "volts", float, positive=True)
    if volts > 600:
        raise ValueError(f"{fmt(volts)} V is over 600 V. This calculator works 600 V and under. Tell the user.")
    if phase == 3:
        volts = line_to_line(volts, 3, "volts")
        table, col = "motor_flc_3ph", _column(volts)
    else:
        table, col = "motor_flc_1ph", _col_1ph(volts)
    material = tables.mat(need(inputs, "material", str))
    mat = "Cu" if material == "cu" else "Al"
    fkind = _feeder_device(need(inputs, "feeder_device", str))
    fuses = fkind in ("fuse", CC)
    cc_feeder = fkind == CC
    fcolumn = _feeder_column(inputs["feeder_device"], fkind)

    def feeder_limit(amps):
        # A larger conductor, alternate loading or interlock cannot increase the class rating.
        return tables.prev_standard_ocpd(min(amps, CC_MAX_AMPS) if cc_feeder else amps, fuses=fuses)

    marked, only60 = terminal_marking(inputs)
    loc = location(inputs)
    length = need(inputs, "length_ft", float, positive=True) if inputs.get("length_ft") not in (None, "") else None
    gsize = None
    if inputs.get("conductor_size") not in (None, ""):
        gsize = str(inputs["conductor_size"])
        tables.size_index(gsize)
    sets_given = inputs.get("conductor_sets") not in (None, "")
    gsets = need(inputs, "conductor_sets", int, 1, minimum=1, maximum=12)
    if sets_given and gsize is None:
        raise ValueError("Input 'conductor_sets' was given without 'conductor_size'. Ask what size wire is in each "
                         "set.")
    dev = need(inputs, "device_amps", float, minimum=1, maximum=6000) if inputs.get("device_amps") not in (None, "") \
        else None
    if cc_feeder and dev is not None and dev > CC_MAX_AMPS:
        raise ValueError(f"Check the feeder fuse class and rating. Class CC stops at {CC_MAX_AMPS} A.")

    def rows_of(key):
        raw = inputs.get(key)
        if raw in (None, "", []):
            return []
        if not isinstance(raw, list) or not all(isinstance(x, dict) for x in raw):
            raise ValueError(f"Input '{key}' is a list of rows, each a set of named figures. Ask the user for each one.")
        return raw

    def same_phase(row, label):
        if row.get("phase") not in (None, "") and phase_of(row["phase"], f"{label}.phase") != phase:
            raise ValueError(f"{label} is {phase_of(row['phase'])}-phase on a {phase}-phase feeder. In a mix of "
                             "single-phase and three-phase loads only a motor row may be single-phase; a compressor, "
                             "unit or other load is not built that way. Tell the user.")

    # ---- the rows: kind, label, running current (light and heavy), branch value, how, group, lines it is on
    loads = []
    pcts_used = False
    row_warns = []
    flc_tables = {table}
    volts_rows = []        # rows whose own voltage reads a column other than the feeder's
    for i, row in enumerate(rows_of("motors")):
        label = f"motors[{i}]"
        mt_raw = row.get("motor_type")
        typed = mt_raw not in (None, "")
        fan_np = typed and bool(FAN_TYPE.search(_words(mt_raw)))
        if fan_np and phase == 3 and (row.get("phase") in (None, "") or phase_of(row["phase"], f"{label}.phase") != 1):
            raise ValueError(f"{label} is a shaded-pole or PSC motor, which runs single-phase, on a three-phase "
                             "feeder. In a mix of single-phase and three-phase motors each single-phase row says so: "
                             f"give {label}.phase 1, and its lines if the user knows them. Ask the user.")
        rphase, rvolts, rtable, rcol, ln, on = _row_supply(row, label, phase, volts, col)
        flc_tables.add(rtable)
        own = col if rphase == phase else _col_1ph(volts) if 200 <= volts <= 240 else None
        if not ln and row.get("motor_volts") not in (None, "") and rcol != own:
            volts_rows.append(f"{label} {fmt(rvolts)} V on {fmt(volts)} V: the {rcol[:-1]} V column")
        given = lambda k, row=row: row.get(k) not in (None, "")    # noqa: E731
        if not given("hp") and not fan_np and any(given(k) for k in ("nameplate_fla", "fla", "amps")):
            raise ValueError(f"{label} gives amps and no horsepower. Give the horsepower off the nameplate "
                             f"({label}.hp): {TABLE_RULE}. {NAMEPLATE_ROWS}, and a low-speed or high-torque motor "
                             "still needs its horsepower. A plate marked in amps and not horsepower takes the "
                             "horsepower whose table current matches its amps (430.6(A)(1)). Ask the user.")
        for k in ("fla", "amps"):
            if given(k):
                raise ValueError(f"Input '{label}.{k}' is not used: {TABLE_RULE}. {NAMEPLATE_ROWS}. Leave it out, "
                                 "or give it as nameplate_fla on such a row.")
        if given("service_factor"):
            raise ValueError(f"Input '{label}.service_factor' is not used: the service factor sets the overload "
                             "(430.32(A)(1)), which is the branch's, not the feeder. The feeder counts a motor at the "
                             "table full-load current for its horsepower (believed to match 430.6(A)(1)). Leave it "
                             "out, or run motor-circuit for that branch.")
        special = yes_no(row["low_speed_or_high_torque"], f"{label}.low_speed_or_high_torque") \
            if given("low_speed_or_high_torque") else None
        rpm = _num({f"{label}.rpm": row["rpm"]}, f"{label}.rpm", minimum=200, maximum=3600) if given("rpm") else None
        slow_by_rpm = rpm is not None and rpm < SLOW_RPM
        slow = slow_by_rpm or bool(special)
        if slow_by_rpm and special is False:
            row_warns.append(f"{label}: you said it is not low-speed or high-torque, but the nameplate says "
                             f"{fmt(rpm, 0)} rpm, under 1,200. The rpm wins: it is counted at its nameplate amps.")
        mt_used = mt_raw
        if typed:
            torque, found, cleaned = _type_words(mt_raw)
            if torque:
                raise ValueError(f"Input '{label}.motor_type' is {mt_raw!r}. A torque motor is rated at standstill: "
                                 "its rated current is the locked-rotor current on its nameplate, and that sizes the "
                                 "feeder and the branch (believed to match 430.6(B)). It is not worked here. Tell "
                                 "the user.")
            if found and not slow:
                said = " and ".join(repr(w) for w in found)
                if special is False:
                    raise ValueError(f"Input '{label}.motor_type' says {said}, and {label}.low_speed_or_high_torque "
                                     "says no. One of the two was misread. Ask the user.")
                raise ValueError(f"Input '{label}.motor_type' says {said}. {SLOW[0].upper()}{SLOW[1:]} is counted "
                                 "at its nameplate current, not the table (believed to match 430.6(A)(1)). Give "
                                 f"{label}.low_speed_or_high_torque yes (or, for a slow one, {label}.rpm off the nameplate) and "
                                 f"{label}.nameplate_fla, the nameplate amps at {fmt(rvolts)} V. Ask the user.")
            if found:
                mt_used = cleaned
        plate = None
        if given("nameplate_fla"):
            if not (slow or fan_np):
                raise ValueError(f"Input '{label}.nameplate_fla' is not used on this row: {TABLE_RULE}. "
                                 f"{NAMEPLATE_ROWS}. If this motor is low-speed or high-torque, give "
                                 f"{label}.low_speed_or_high_torque yes; if not, leave the nameplate amps out.")
            plate = _num({f"{label}.nameplate_fla": row["nameplate_fla"]}, f"{label}.nameplate_fla",
                         positive=True)
        elif slow or fan_np:
            why = (f"{SLOW} is counted at its nameplate current (believed to match 430.6(A)(1))" if slow else
                   "a shaded-pole or PSC fan or blower marked with its type is counted at its nameplate amps "
                   "(believed to match the 430.6(A)(1) exception for those motors)")
            raise ValueError(f"Missing input: {label}.nameplate_fla. {why[0].upper()}{why[1:]}. Ask the user for the "
                             f"full-load amps off the nameplate, at {fmt(rvolts)} V.")
        prow = "squirrel cage"     # Table 430.52's single-phase row prints the same percents
        key = None
        if fan_np:
            if given("hp"):
                fan_hp = _hp(row, "hp", f"{label}.hp")
                key = (re.sub(r"\s*(?:horsepower|horse|hp)\s*$", "", row["hp"].strip(), flags=re.I)
                       if isinstance(row["hp"], str) else fmt(fan_hp, 3))
            flc, cur_m, src = None, plate, "fan"
        else:
            hp = _hp(row, "hp", f"{label}.hp")
            try:
                key = _row(hp, rvolts, rcol, rtable)
            except ValueError as e:
                if rphase == 1:
                    raise ValueError(f"{e} A shaded-pole or PSC fan or blower: name it in {label}.motor_type and "
                                     f"give its nameplate amps ({label}.nameplate_fla).")
                raise
            flc = float(tables.lookup(rtable, key, rcol))
            if rphase == 3:
                mtype, letter, _eff = _motor_type(need({f"{label}.motor_type": mt_used}, f"{label}.motor_type", str))
                prow = "wound rotor" if mtype == "wound rotor" else "squirrel cage"
                if letter == "D" and special is None and not slow:
                    raise ValueError(f"{label} is design D, built for high starting torque. Say whether it is a "
                                     f"high-torque motor: {label}.low_speed_or_high_torque yes, with "
                                     f"{label}.nameplate_fla ({SLOW} is counted at its nameplate current, believed "
                                     "to match 430.6(A)(1)), or no, and the table current counts. Ask the user.")
            elif typed:
                _screen_1ph(mt_used, f"{label}.motor_type")
            if slow:
                ratio = plate / flc
                if ratio < PLATE_LOW - 1e-9 or ratio > PLATE_HIGH_SLOW + 1e-9:
                    raise ValueError(f"{label}: nameplate amps {fmt(plate)} A is {ratio:.2f} times the table current "
                                     f"of {fmt(flc)} A for {hp_shown(key)} hp at {fmt(rvolts)} V. The usual slip is "
                                     "the 230 V amps read off a 230/460 plate, which comes out near twice the table, "
                                     "or the 460 V amps read for a 230 V job. Ask the user to read the amps for the "
                                     f"voltage they are running, {fmt(rvolts)} V.")
                p_out, p_in = hp * 746, (1.732 if rphase == 3 else 1.0) * rvolts * plate
                if p_out > p_in + 1e-6:
                    raise ValueError(f"{label}: {fmt(hp, 3)} hp is {fmt(p_out, 0)} W out, and {fmt(plate)} A at "
                                     f"{fmt(rvolts)} V is at most {fmt(p_in, 0)} W in. A motor cannot put out more "
                                     "than it takes in. Ask the user to read back the volts and amps pair off the "
                                     "nameplate; a dual-voltage plate has two.")
                if ratio > PLATE_HIGH + 1e-9:
                    row_warns.append(f"{label}: the nameplate ({fmt(plate)} A) is {ratio:.2f} times the table "
                                     f"({fmt(flc)} A). That runs only because this is a low-speed or high-torque "
                                     "motor. Make sure it is the amps for the voltage on this job.")
                cur_m, src = plate, "nameplate"
            else:
                cur_m, src = flc, "table"
        drive = row.get("drive_input_amps") not in (None, "")
        given_branch = row.get("branch_device_amps") not in (None, "")
        kind = None
        if row.get("branch_device") not in (None, ""):
            kind = _branch_device(row["branch_device"], f"{label}.branch_device")
        if drive:
            d_in = need({f"{label}.drive_input_amps": row["drive_input_amps"]}, f"{label}.drive_input_amps", float,
                        positive=True)
            if not given_branch:
                raise ValueError(f"{label} is on a drive. Give {label}.branch_device_amps: the breaker or fuse the "
                                 "drive maker calls for, as installed. It is the branch value 430.62(A) uses.")
            branch = need({f"{label}.branch_device_amps": row["branch_device_amps"]}, f"{label}.branch_device_amps",
                          float, positive=True)
            if kind == CC and branch > CC_MAX_AMPS:
                raise ValueError(f"{label}: check the Class CC marking and rating. Maximum {CC_MAX_AMPS} A.")
            cur = max(cur_m, d_in)
            how = (f"drive-fed: {fmt(cur)} A, the larger of the {fmt(cur_m)} A {'table' if src == 'table' else 'nameplate'} "
                   f"and the {fmt(d_in)} A drive input; branch {fmt(branch)} A as the drive maker calls for")
        else:
            if given_branch:
                raise ValueError(f"Input '{label}.branch_device_amps' is for a motor on a drive. 430.62(A) uses the "
                                 "most the branch device could be, not the one installed. Leave it out, or run "
                                 "motor-circuit to check that branch.")
            if kind is None:
                raise ValueError(f"Missing input: {label}.branch_device. Ask what protects that motor's branch: an "
                                 "inverse-time breaker, dual-element fuses, or non-time-delay fuses.")
            pcts = dict(zip(BRANCH_DEVICES, tables.lookup("motor_short_circuit_percent", prow)))
            pcts_used = True
            cur = cur_m
            row_name = f"{prow if rphase == 3 else 'single-phase'} row"
            if kind == INST:
                # 430.62(A) Exception No. 1: counted at the percent for the feeder's own device, not its setting
                if fcolumn is None:
                    raise ValueError(f"{label} is on an instantaneous-trip breaker. For the feeder it counts at the "
                                     "most Table 430.52 allows for the feeder's own kind of device (believed to "
                                     "match 430.62(A) Exception No. 1), and fuses come two ways. Is the feeder fused "
                                     "with dual-element (time delay) or non-time-delay fuses? Give feeder_device as "
                                     "one of them. Ask the user.")
                p = pcts[fcolumn]
                branch = tables.next_standard_ocpd(cur_m * p / 100, fuses=fuses)
                how = (f"instantaneous-trip breaker, counted as the feeder's {fcolumn}: {p:g}% x {fmt(cur_m)} = "
                       f"{fmt(cur_m * p / 100)} A, next standard size up {branch} A ({row_name})")
            else:
                p = pcts["non-time-delay fuse" if kind == CC else kind]
                branch = tables.next_standard_ocpd(cur_m * p / 100, fuses=("fuse" in kind))
                how = (f"{p:g}% x {fmt(cur_m)} = {fmt(cur_m * p / 100)} A, next standard size up {branch} A ({kind}, "
                       f"{row_name})")
            if (kind == CC or (kind == INST and cc_feeder)) and branch > CC_MAX_AMPS:
                branch = CC_MAX_AMPS
                how = (f"{p:g}% x {fmt(cur_m)} = {fmt(cur_m * p / 100)} A ({row_name}), "
                       f"limited to {branch} A for Class CC")
        if src != "table":
            how = (f"nameplate {fmt(plate)} A" + (f" (table {fmt(flc)} A)" if flc is not None else "") + "; " + how)
        name = (f"{label} {hp_shown(key) if src != 'fan' else key} hp" if key is not None else f"{label}")
        name += {"table": "", "nameplate": ", low-speed or high-torque", "fan": " shaded-pole or PSC fan"}[src]
        if rphase != phase:
            name += f", single-phase {fmt(rvolts)} V " + ("line to neutral" if ln else "line to line")
        loads.append(dict(kind="motor", label=name, light=cur, heavy=cur, branch=branch,
                          how=how, group=_group(row, label), flc=flc, src=src, on=on, single=rphase != phase,
                          inst=(not drive and kind == INST), ln=ln))
    for i, row in enumerate(rows_of("compressors")):
        label = f"compressors[{i}]"
        same_phase(row, label)
        rla = _plate(row, "rla", f"{label}.rla")
        bcsc = _plate(row, "bcsc", f"{label}.bcsc") if row.get("bcsc") not in (None, "") else None
        cur = max(rla, bcsc or 0)
        raw = cur * 1.75
        if tables.active_edition() >= 2023:      # 440.22(A) Exception No. 1: next standard size up; No. 3: 15 A
            up = tables.up_to_standard_ocpd(raw, fuses=True)   # device kind not said: never the larger breaker
            branch = max(up, 15)
            if raw > up + 1e-9:          # past the largest rating there is no size up
                where = f"over the largest standard size, so {fmt(up)} A, the top of the table"
            elif abs(raw - up) < 1e-9:
                where = f"a standard size, {fmt(up)} A"
            else:
                where = f"next standard size up {fmt(up)} A"
            how = (f"175% x {fmt(cur)} = {fmt(raw)} A, {where} (440.22(A) Exception No. 1)"
                   + (f"; not under 15 A (Exception No. 3), so 15 A" if up < 15 else ""))
        else:
            down = tables.prev_standard_ocpd(raw) or 0
            branch = max(down, 15)
            how = (f"175% x {fmt(cur)} = {fmt(raw)} A, under 15 A: not required under 15 A (the 440.22(A) Exception), "
                   "so 15 A" if down < 15 else f"175% x {fmt(cur)} = {fmt(raw)} A, rounded down {branch} A (440.22(A))")
        loads.append(dict(kind="compressor", label=f"{label} compressor", light=cur, heavy=cur, branch=branch,
                          how=how, group=_group(row, label)))
    for i, row in enumerate(rows_of("mca_equipment")):
        label = f"mca_equipment[{i}]"
        same_phase(row, label)
        mca = _plate(row, "mca", f"{label}.mca")
        mocp = _plate(row, "mocp", f"{label}.mocp")
        if mocp < mca - 1e-9:
            raise ValueError(f"{label}: MOCP {fmt(mocp)} A is under MCA {fmt(mca)} A. No nameplate marks that. Ask "
                             "the user to read both off the same row.")
        light, heavy = mca / _pct("MCA light end, divided by"), mca
        # No breaker or fuse is made at a marking like 47 A, so the branch device can be no larger than the largest
        # standard rating at or under it (240.6(A), this edition's list, fuse sizes included): that is the branch
        # value 430.62(A) adds, and the step shows the marking beside it.
        std = tables.prev_standard_ocpd(mocp, fuses=True)
        branch = std if std is not None else mocp
        how = f"marked MOCP {fmt(mocp)} A" + (f", so {fmt(std)} A, the largest standard size at or under it"
                                              if std is not None and abs(std - mocp) > 1e-9 else "")
        parts = None
        rla = _amps_list({f"{label}.compressor_rla": row.get("compressor_rla")}, f"{label}.compressor_rla")
        fans = _amps_list({f"{label}.fan_amps": row.get("fan_amps")}, f"{label}.fan_amps")
        if fans and not rla:
            raise ValueError(f"{label} gives fan_amps without compressor_rla. The unit's running current is its "
                             "compressors and its fans together: give each compressor's RLA too, or leave both out "
                             "and the unit counts from its MCA. Ask the user.")
        if rla:
            motors_ = sum(rla) + sum(fans)
            hi = max(rla + fans)
            est = 1.25 * hi + (motors_ - hi)
            if motors_ > mca + ROUNDING_AMPS + 1e-9:
                raise ValueError(f"{label}: the compressor and fan amps add to {fmt(motors_)} A running, over the "
                                 f"{fmt(mca)} A MCA marked. No plate marks that: they come from different rows, or "
                                 "one was misread. Ask the user to read them off the same plate.")
            rest = max(mca - est, 0.0)
            if est > mca + ROUNDING_AMPS + 1e-9:
                # An inverter unit marks an MCA under 1.25 x its largest motor (Daikin RX18AXVJU: compressor 16.0,
                # fan 0.99, MCA 16.4). The marked MCA governs (440.4(B)), as hvac-equipment takes it; the unit
                # counts at its running amps.
                light = heavy = motors_
                inside = (f"; the marked {fmt(mca)} A MCA is under 1.25 x {fmt(hi)} + {fmt(motors_ - hi)} = "
                          f"{fmt(est)} A, as an inverter unit marks it: the marked MCA governs (believed to match "
                          "440.4(B))")
            elif rest < ROUNDING_AMPS - 1e-6:     # under 1 A over the motors: the maker rounding the MCA up
                light = heavy = motors_
                inside = ""
            else:                               # a heater or other load inside the MCA, running from rest/1.25 to rest
                light, heavy = motors_ + rest / 1.25, motors_ + rest
                inside = f"; {fmt(rest)} A more inside the MCA, a heater or other load, counted {fmt(rest / 1.25)} to " \
                         f"{fmt(rest)} A"
            parts = (f"compressors {' + '.join(fmt(x) for x in rla)}"
                     + (f", fans {' + '.join(fmt(x) for x in fans)}" if fans else "")
                     + f" = {fmt(motors_)} A running" + inside)
            how = f"{parts}; {how}"
        loads.append(dict(kind="mca", label=f"{label} unit, MCA {fmt(mca)}", light=light, heavy=heavy, mca=mca,
                          branch=branch, how=how, parts=parts, group=_group(row, label)))
    for i, row in enumerate(rows_of("other_loads")):
        label = f"other_loads[{i}]"
        same_phase(row, label)
        amps = need({f"{label}.amps": row.get("amps")}, f"{label}.amps", float, positive=True)
        if row.get("continuous") in (None, ""):
            raise ValueError(f"Missing input: {label}.continuous. Does it run three hours or more at a time? Yes or "
                             "no. Ask the user.")
        cont = yes_no(row["continuous"], f"{label}.continuous")
        heat = yes_no(row["electric_heat"], f"{label}.electric_heat") if row.get("electric_heat") not in (None, "") \
            else False
        f = _pct("electric heat" if heat else "continuous other load" if cont else "noncontinuous other load") / 100
        what = "electric heat" if heat else "continuous" if cont else "noncontinuous"
        loads.append(dict(kind="other", label=f"{label} {fmt(amps)} A {what}", light=amps * f, heavy=amps * f,
                          amps=amps, factor=f, branch=None, how=f"{fmt(amps)} x {f:.2f}", group=_group(row, label)))
    if not any(x["kind"] != "other" for x in loads):
        raise ValueError("No motor, compressor, or marked unit on the feeder. This calculator sizes a motor feeder. "
                         "Ask what motors it serves, or run continuous-load for the other loads.")

    r = Result("motor-feeder", "Motor feeder", inputs, {})
    for t in (*sorted(flc_tables), "motor_feeder_percent", "standard_ocpd", "standard_fuse_only_ratings", f"ampacity_{material}",
              "terminal_temperature_rule", f"egc_{material}"):
        r.use_table(t)
    if pcts_used:
        r.use_table("motor_short_circuit_percent")
    if any(x["kind"] == "compressor" for x in loads):
        r.use_table("hvac_percent")
    local_codes.uses(material=material, size=gsize, volts=volts, use="feeder", where="the motor feeder",
                     circuit="power", method=inputs.get("wiring_method"), length_ft=length,
                     location=loc if loc != "indoors" else None)
    pics = []
    reasons = []

    for x in loads:
        if x["kind"] == "motor":
            cur_rule = {"table": "full-load current from the table, never the nameplate (believed to match "
                                 "430.6(A)(1) and Table 430.250 or 430.248)",
                        "nameplate": f"full-load current from the nameplate: {SLOW} (believed to match 430.6(A)(1))",
                        "fan": "full-load current from the nameplate: a shaded-pole or PSC fan or blower marked with "
                               "its type (believed to match the 430.6(A)(1) exception for those motors)"}[x["src"]]
            branch_rule = ("an instantaneous-trip breaker counts not at its setting but at the most Table 430.52 "
                           "allows for the feeder's own kind of device (believed to match 430.62(A) Exception No. "
                           "1), with the next standard size up as every branch here takes (430.52(C)(1) Exception "
                           "No. 1); the exception's words name only the percent, and the size up is how Annex D "
                           "Example D8 reads 430.62(A)"
                           + ("; on the 2017 tables the exception's 2017 wording was not read here, only that the "
                              "table percents for the feeder's device are the same as 2023's"
                              if tables.active_edition() < 2023 else "") if x.get("inst") else
                           "the most its device could be, the Table 430.52 percent with the next standard size up "
                           "(430.52(C)(1) Exception No. 1)")
            r.step(f"{x['label']}", f"{cur_rule}; branch value: {branch_rule}",
                   x["how"], f"{fmt(x['light'])} A, branch {fmt(x['branch'])} A")
        elif x["kind"] == "compressor":
            r.step(f"{x['label']}", "the greater of RLA and BCSC; branch value 175 percent, "
                   + ("next standard size up" if tables.active_edition() >= 2023 else "rounded down")
                   + " (believed to match 440.22(A))", x["how"], f"{fmt(x['light'])} A, branch {fmt(x['branch'])} A")
        elif x["kind"] == "mca" and x["parts"]:
            r.step(f"{x['label']}", "a marked unit with its compressor and fan amps given: running current their "
                   "sum, and any part of the MCA they do not explain by 1 A or more is another load, from its share "
                   "/1.25 to its share; branch value its MOCP (believed to match 440.4(B), 440.6, 440.22(B)(1))",
                   x["how"], (f"{fmt(x['light'])} A" if abs(x["light"] - x["heavy"]) < 1e-9 else
                              f"{fmt(x['light'])} to {fmt(x['heavy'])} A") + f", branch {fmt(x['branch'])} A")
        elif x["kind"] == "mca":
            r.step(f"{x['label']}", "a marked unit: running current between MCA/1.25 and the MCA; branch value its "
                   "MOCP (believed to match 440.4(B), 430.7(D))", x["how"],
                   f"{fmt(x['light'])} to {fmt(x['heavy'])} A, branch {fmt(x['branch'])} A")
        else:
            r.step(f"{x['label']}", "continuous and electric heat at 125 percent, noncontinuous at 100 (believed to "
                   "match 430.24 and 424.3(B))", x["how"], f"{fmt(x['light'])} A")

    # ---- single-phase motors on a three-phase feeder: each line worked on its own
    mixed = any(x.get("single") for x in loads)
    lines_ = LINE_NAMES if mixed else (None,)
    all_lines = frozenset(LINE_NAMES)

    def on_line(rows, line):
        """The rows on one line. A single-phase row whose lines were not said is on every line it could be on,
        so each line is worked with all of them on it: the most that line could carry."""
        if line is None:
            return list(rows)
        return [x for x in rows if x.get("on", all_lines) is None or line in x.get("on", all_lines)]

    if mixed:
        said = [f"{x['label']} on {'C-A' if x['on'] == {'A', 'C'} else '-'.join(sorted(x['on']))}"
                + ("-N" if x["ln"] else "") for x in loads
                if x.get("single") and x["on"] is not None]
        floating = [x["label"] for x in loads if x.get("single") and x["on"] is None]
        r.step("Single-phase motors on a three-phase feeder", "a single-phase motor is on two lines (line to line) "
               "or on one line and the neutral (line to neutral). 430.24 and 430.62(A) are worked line by line, on "
               "the most heavily loaded line, the largest motor on that line taking the 125 percent (believed to "
               "match 430.24 and 430.62(A), read for each conductor)"
               + ("; a motor whose lines were not said is counted on the line that gives the most current, all of "
                  "them stacked on the same line or lines, the most it could be" if floating else ""),
               "; ".join(said + ([("lines not said: " + ", ".join(floating))] if floating else [])),
               "each line worked")
        if floating:
            row_warns.append("Lines not said for " + ", ".join(floating) + ": every single-phase motor without its "
                             "lines was counted on the same line or lines, the most current a line could carry. Give "
                             "each one's lines (like A-B or A-N) and the feeder may come out smaller.")
        if any(x.get("ln") for x in loads):
            row_warns.append("A line-to-neutral motor needs the neutral run with the feeder. The neutral is not "
                             "sized here (220.61).")
    if volts_rows:
        r.step("Motor voltage and the table column", VOLTS_RULE, "; ".join(volts_rows), "each motor's own column")

    # ---- 430.24: the feeder wire, with interlocked rows one at a time
    groups = sorted({x["group"] for x in loads if x["group"] is not None})

    def wire_load(active):
        motors = [x["light"] for x in active if x["kind"] in ("motor", "compressor")]
        big = max(motors) if motors else 0.0
        total = big * _pct("largest motor") / 100 + (sum(motors) - big)
        total += sum(x["mca"] for x in active if x["kind"] == "mca")
        total += sum(x["light"] for x in active if x["kind"] == "other")
        return total, big

    best = None
    for pick_ in itertools.product(*[[x for x in loads if x["group"] == g] for g in groups]):
        for line in lines_:
            active = on_line([x for x in loads if x["group"] is None] + list(pick_), line)
            total, big = wire_load(active)
            if best is None or total > best[0] + 1e-9:
                best = (total, big, active, line)
    need_amps, big, active, wire_line = best
    parts = [f"1.25 x {fmt(big)}"] if big else []
    rest = [x for x in active if x["kind"] in ("motor", "compressor")]
    others_m = sum(x["light"] for x in rest) - big
    if others_m:
        parts.append(fmt(others_m))
    mca_sum = sum(x["mca"] for x in active if x["kind"] == "mca")
    if mca_sum:
        parts.append(f"{fmt(mca_sum)} MCA")
    oth = sum(x["light"] for x in active if x["kind"] == "other")
    if oth:
        parts.append(f"{fmt(oth)} other")
    r.step("Feeder wire must carry", "125 percent of the highest-rated motor or compressor, plus the other motors, "
           "plus each marked unit at its MCA, plus the other loads (believed to match 430.24). The MCA already holds "
           "125 percent of the unit's own largest motor, so its fans are not counted again",
           (f"line {wire_line}, the most heavily loaded: " if wire_line else "") + " + ".join(parts),
           f"{_min(need_amps)} A")
    if groups:
        left = [x["label"] for x in loads if x["group"] is not None and x not in active
                and (wire_line is None or x.get("on", all_lines) is None or wire_line in x.get("on", all_lines))]
        r.step("Interlocked loads", "rows that never run together: the choice with the highest total counts "
               "(believed to match 430.24 Exception No. 3). Not used for the breaker or fuse: 430.62 has no such "
               "exception", "left out: " + ", ".join(left), "highest total kept")

    # ---- the feeder wire picked
    # 110.14(C)(1) reads the circuit's rating, which is its breaker or fuse: the one the user gave, else the wire load,
    # which keeps a feeder whose device is not known on the 60 C column at 100 A and under
    circuit = dev if dev is not None else need_amps

    def usable(size, sets=1):
        c_ = term_col(circuit, marked, only60, size)
        return tables.ampacity(material, size, c_) * sets, c_

    def pick():
        t = tables.TABLES["ampacity_" + material]["values"]
        for z in tables.SIZES[: tables.size_index("600") + 1]:
            if z in t and usable(z)[0] >= need_amps - 1e-9:
                return 1, z
        return tables.pick_conductors(material, need_amps, usable(tables.PARALLEL_MIN_SIZE)[1])

    sets, wire = pick()
    wire_amp, temp = usable(wire, sets)
    wtxt = wire_text(sets, wire, mat)
    r.step("Terminal column", "60 C on a circuit of 100 A or less, and on #14 to #1 on a circuit of any rating (a "
           "terminal for 14 AWG through 1 AWG), unless every lug is marked 75 C (believed to match 110.14(C)(1)(a)); "
           "75 C over 100 A on 1/0 and up (110.14(C)(1)(b))", f"{fmt(circuit)} A circuit, {wtxt}", f"{temp} column")
    lug_note = ""
    if marked is None and not only60:
        def usable75(size, sets_=1):
            return tables.ampacity(material, size, term_col(circuit, True, False, size)) * sets_
        alt = next(((1, z) for z in tables.SIZES[: tables.size_index("600") + 1]
                    if z in tables.TABLES["ampacity_" + material]["values"] and usable75(z) >= need_amps - 1e-9),
                   None) or tables.pick_conductors(material, need_amps, "75C")
        if alt != (sets, wire):
            atxt = wire_text(alt[0], alt[1], mat)
            lug_note = (f" Every lug marked 75 C allows {atxt} ({fmt(usable75(alt[1], alt[0]))} A at 75C, believed "
                        "to match 110.14(C)(1)(a)): read the lugs.")
            r.step("If every lug is marked 75 C", "the lugs were not said, so the wire is held to the 60 C column; "
                   "marked 75 C, the 75 C column (believed to match 110.14(C)(1)(a))",
                   f"{atxt} carries {fmt(usable75(alt[1], alt[0]))} A at 75C against {_min(need_amps)} A", atxt)
    r.step("Smallest feeder wire", f"first size at or above {_min(need_amps)} A in its column"
           + ("; past one 600 kcmil, the fewest equal parallel sets of 1/0 or larger" if sets > 1 else "")
           + f". {BASIS}", f"{wtxt} carries {fmt(wire_amp)} A", wtxt)
    if gsize is None:
        local_codes.uses(size=wire, material=material, volts=volts, use="feeder", picked=True,
                         where="the motor feeder", answer_key="feeder wire", circuit="power",
                         location=loc if loc != "indoors" else None)
    elif (gsets, str(gsize)) == (sets, str(wire)):      # the user's wire is the one the answer line names
        local_codes.uses(size=wire, material=material, volts=volts, use="feeder", where="the motor feeder",
                         answer_key="feeder wire", circuit="power")
    par_sets = gsets if gsize is not None else sets      # the sets the ground runs with: the user's wire, else the pick
    if sets > 1 or par_sets > 1:
        r.use_table("parallel_min_size")
        r.warn("Parallel sets: each set in its own raceway with its own full set of phases, all the same material, "
               "size, length, and insulation (believed to match 310.10(H)), and a full-size ground in each raceway "
               "(250.122(F)).")

    # ---- 430.62(A) and 430.63: the feeder breaker or fuse
    def device_sum(rows):
        """(light total, heavy total, the row counted as largest at the light end, its branch value, the tied rows,
        the row counted as largest at the heavy end). None when no row has a branch value."""
        with_branch = [x for x in rows if x["branch"] is not None]
        if not with_branch:
            return None
        top_ = max(x["branch"] for x in with_branch)
        tied_ = [x for x in with_branch if abs(x["branch"] - top_) < 1e-9]
        best_l_ = best_h_ = None
        for t in tied_:
            rest = [x for x in rows if x is not t]
            light = top_ + sum(x["light"] for x in rest)
            heavy = top_ + sum(x["heavy"] for x in rest)
            if best_l_ is None or light > best_l_[0] + 1e-9:
                best_l_ = (light, t)
            if best_h_ is None or heavy > best_h_[0] + 1e-9:
                best_h_ = (heavy, t)
        return best_l_[0], best_h_[0], best_l_[1], top_, tied_, best_h_[1]

    def sum_text(rows, largest_, end):
        """The 430.62(A) sum as words, with `largest_` counted as the largest; end is 'light', 'heavy' or 'both'."""
        others_ = [x for x in rows if x is not largest_]
        m_ = sum(x["light"] for x in others_ if x["kind"] in ("motor", "compressor"))
        mca_l_ = sum(x["light"] for x in others_ if x["kind"] == "mca")
        mca_h_ = sum(x["heavy"] for x in others_ if x["kind"] == "mca")
        o_ = sum(x["light"] for x in others_ if x["kind"] == "other")
        out = [f"{fmt(largest_['branch'])} largest branch ({largest_['label']})"]
        if m_:
            out.append(f"{fmt(m_)} other motors")
        if mca_h_:
            out.append(f"{fmt(mca_l_)} to {fmt(mca_h_)} marked units" if end == "both" and mca_h_ != mca_l_ else
                       f"{fmt(mca_h_ if end == 'heavy' else mca_l_)} marked units")
        if o_:
            out.append(f"{fmt(o_)} other loads")
        return " + ".join(out), o_

    # 430.62 has no interlock exception: the device counts every row, interlocked ones included. Line by line on a
    # mixed feeder, the most heavily loaded line kept
    def heaviest(rows):
        """(the 430.62(A) sum on the line with the highest, that line, its rows)."""
        best_ = (None, None, rows)
        for line in lines_:
            rows_ = on_line(rows, line)
            got = device_sum(rows_)
            if got is not None and (best_[0] is None or (got[0], got[1]) > (best_[0][0] + 1e-9, best_[0][1] + 1e-9)):
                best_ = (got, line, rows_)
        return best_

    # Lines not said: the wire takes the most any arrangement puts on one line (above), but that raises the device
    # maximum, the unsafe way. The device is worked on every arrangement of those rows and the LEAST maximum kept;
    # the stacked figure is the top of a MARGINAL band
    floating = [x for x in loads if x.get("single") and x["on"] is None]
    sure_loads, spread, stacked, tried_all = loads, None, None, True
    if floating:
        stacked = heaviest(loads)[0]
        opts = [[frozenset(c) for c in ("A", "B", "C")] if x["ln"] else
                [frozenset(c) for c in ("AB", "BC", "AC")] for x in floating]
        if 3 ** len(floating) <= ARRANGEMENTS_MAX:
            choices = itertools.product(*opts)
        else:      # too many to try: the most even spread, the largest rows first, each where the heaviest line is least
            load_on = dict.fromkeys(LINE_NAMES, 0.0)
            for x in loads:
                for c in (x.get("on", all_lines) or ()):
                    load_on[c] += x["light"]
            pick = {}
            for k in sorted(range(len(floating)), key=lambda k_: -floating[k_]["light"]):
                x = floating[k]
                o = min(opts[k], key=lambda o_: (sorted((load_on[c] + (x["light"] if c in o_ else 0)
                                                         for c in LINE_NAMES), reverse=True), sorted(o_)))
                pick[id(x)] = o
                for c in o:
                    load_on[c] += x["light"]
            choices = [tuple(pick[id(x)] for x in floating)]
            tried_all = False
        best_arr = None
        for choice in choices:
            where = {id(x): o for x, o in zip(floating, choice)}
            arranged = [dict(x, on=where[id(x)]) if id(x) in where else x for x in loads]
            got = heaviest(arranged)[0]
            if got is not None and (best_arr is None or (got[0], got[1]) < (best_arr[0][0] - 1e-9,
                                                                           best_arr[0][1] - 1e-9)):
                best_arr = (got, arranged, choice)
        sure_loads, spread = best_arr[1], best_arr[2]
    got_best, dev_line_, dev_rows = heaviest(sure_loads)
    light_raw, heavy_raw, largest, top, tied, largest_h = got_best
    light_dev = feeder_limit(light_raw)
    heavy_dev = feeder_limit(heavy_raw)
    ranged = abs(heavy_raw - light_raw) > 1e-9
    if largest_h is largest:
        txt, o_sum = sum_text(dev_rows, largest, "both")
        sub = txt + f" = {fmt(light_raw)}" + (f" to {fmt(heavy_raw)}" if ranged else "") + " A"
    else:      # a tie: a different row is counted as the largest at each end
        txt, o_sum = sum_text(dev_rows, largest, "light")
        sub = (f"light end: {txt} = {fmt(light_raw)} A; heavy end: {sum_text(dev_rows, largest_h, 'heavy')[0]} = "
               f"{fmt(heavy_raw)} A")
    if dev_line_:
        sub = f"line {dev_line_}, the most heavily loaded: " + sub
    if floating:
        def lines_text(o, ln):
            return ("C-A" if o == {"A", "C"} else "-".join(sorted(o))) + ("-N" if ln else "")
        sub = (("lines not said, so every arrangement of " + ", ".join(x["label"] for x in floating) + " was tried "
                "and the least maximum kept, with " if tried_all else
                f"lines not said, and {len(floating)} unlined rows are too many arrangements to try each one "
                f"({3 ** len(floating):,}), so the most even spread was used, the largest rows first, with ") + ", ".join(f"{x['label'].split(' ')[0]} on {lines_text(o, x['ln'])}"
                                                               for x, o in zip(floating, spread)) + "; " + sub)
    r.step("Feeder breaker or fuse, most it may be", "the largest branch value plus the full-load currents of the "
           "other motors (believed to match 430.62(A)), plus the other loads, continuous at 125 percent (430.63; "
           "215.3). Marked units among the others count from MCA/1.25 (light end) to the MCA (heavy end), or at the "
           "sum of their compressor and fan amps where given (440.22(B)(1)). Rounded "
           f"DOWN to a standard {'fuse' if fuses else 'breaker'} size"
           + (f", Class CC limited to {CC_MAX_AMPS} A" if cc_feeder else
              ", the fuse-only 601 A and the like counted" if fuses else ""), sub,
           (f"{light_dev} A" if light_dev is not None else "no standard size that small")
           + (f" (heavy end {heavy_dev} A)" if ranged and heavy_dev != light_dev and heavy_dev is not None else ""))
    if len(tied) > 1:
        r.step("Two branches tie for largest", "only one is counted as the largest (believed to match 430.62(A)); "
               "each was tried and the larger total kept", ", ".join(x["label"] for x in tied),
               largest["label"] if largest_h is largest else
               f"{largest['label']} at the light end, {largest_h['label']} at the heavy end")
    if o_sum:
        r.step("430.63 reads \"not less than\"", "the code words read as a floor; this worksheet treats the figure as "
               "the ceiling, the way 430.62(A) is a ceiling", f"{fmt(light_raw)} A", "treated as the most it may be")

    # ---- the wire the user has, and 430.62(B)
    ga = gtemp = ga75 = None
    b_ceiling = b75 = None
    amp_ok = par_ok = None
    if gsize is not None:
        if not sets_given:
            r.step("Parallel sets of your wire", "not given", "taken as 1", "1 set")
        ga, gtemp = usable(gsize, gsets)
        gtxt = wire_text(gsets, gsize, mat)
        par_ok = gsets == 1 or tables.size_index(gsize) >= tables.size_index(tables.PARALLEL_MIN_SIZE)
        cname = f"{gtxt} carries {fmt(ga)} A at {gtemp} against {_min(need_amps)} A needed"
        amp_ok = ga >= need_amps - 1e-9
        ga75 = tables.ampacity(material, gsize, "75C") * gsets
        if not par_ok:
            r.use_table("parallel_min_size")
            r.check(cname, False, f"{sz(gsize)} cannot run in parallel. Parallel is 1/0 and larger (believed to "
                    "match 310.10(H)).")
            pics.append(("fail", f"{gtxt}, not allowed in parallel"))
            amp_ok = False
        elif amp_ok:
            r.check(cname, True, f"Big enough (believed to match 430.24). {BASIS}.")
            pics.append(("pass", gtxt))
        elif gtemp == "60C" and not only60 and marked is None and ga75 >= need_amps - 1e-9:
            r.check(cname, True, f"MARGINAL. Read the lugs: every lug marked 75 C? Not said, the wire is held to 60 C, "
                    f"{fmt(ga)} A, short of {_min(need_amps)} A. At 75 C it carries {fmt(ga75)} A, enough (believed "
                    f"to match 110.14(C)(1)). {BASIS}.")
            reasons.append("Read the lugs: every lug marked 75 C?")
            pics.append(("marginal", f"{gtxt}, read the lugs"))
        else:
            r.check(cname, False, f"Too small. Use {wtxt} or bigger. {BASIS}.")
            pics.append(("fail", f"{gtxt}, needs {_min(need_amps)} A"))
            local_codes.uses(size=wire, material=material, volts=volts, use="feeder", offer=True,
                             where="the feeder wire to pull", answer_key="feeder wire", circuit="power")
        if amp_ok and ga > need_amps + 1e-9:
            b_ceiling = feeder_limit(ga)
            r.step("Larger feeder wire", "where the wire carries more than 430.24 needs, the feeder device may be "
                   "based on the wire's ampacity (believed to match 430.62(B))",
                   f"{gtxt} carries {fmt(ga)} A, more than {_min(need_amps)} A", f"up to {b_ceiling} A")
    # Held to 60 C only because the lugs were not said: at 75 C the wire may carry more (a wire short at 60 C and
    # enough at 75 C is the MARGINAL wire check above), and 430.62(B) may allow more on it
    if (gsize is not None and par_ok and gtemp == "60C" and not only60 and marked is None
            and ga75 > max(ga, need_amps) + 1e-9):
        b75 = feeder_limit(ga75)
    use_b = b_ceiling is not None and (light_dev is None or b_ceiling > light_dev)
    ceil_l = max(light_dev or 0, b_ceiling) if use_b else light_dev
    if ceil_l is None:
        smallest = tables.TABLES["standard_ocpd"]["values"]["ratings"][0]
        raise ValueError(f"430.62(A) puts the feeder {'fuse' if fuses else 'breaker'} at no more than "
                         f"{fmt(light_raw)} A, and no standard breaker is that small: the smallest is {smallest} A. "
                         "Use fuses (feeder_device fuse), which come in smaller sizes, or give the feeder wire the user has "
                         "(conductor_size): a wire that carries more than the load lets 430.62(B) set the breaker "
                         "from its ampacity. Tell the user.")
    ceil_h = max(heavy_dev or 0, ceil_l)
    if cc_feeder and ceil_l == CC_MAX_AMPS:
        r.warn(f"Class CC stops at {CC_MAX_AMPS} A even on larger wire. Verify running and starting requirements.")
    elif ceil_l < need_amps - 1e-9:
        r.warn(f"The most the feeder device may be at the light end, {ceil_l} A, is under the {_min(need_amps)} A the "
               "feeder wire is sized for. A device that small may not carry the load as worked here. Use a larger "
               "wire and 430.62(B), or put the other loads on a separate feeder.")

    # ---- rows that run together: every choice of one row from each interlock group
    def running(rows):
        """What the rows draw running: motors at the current they are counted at, marked units at MCA/1.25 (the
        least they draw) or their compressor and fan amps, other loads at their amps, with no percent added."""
        return sum(x["amps"] if x["kind"] == "other" else x["light"] for x in rows)

    def together(rows):
        """(the largest rows-together device sum, the most a line draws running), every interlock choice tried."""
        act_, run_ = None, None
        for pick_ in itertools.product(*[[x for x in rows if x["group"] == g] for g in groups]):
            for line in lines_:
                combo = on_line([x for x in rows if x["group"] is None] + list(pick_), line)
                got = device_sum(combo)
                raw_ = got[0] if got is not None else sum(x["light"] for x in combo)
                if act_ is None or raw_ > act_ + 1e-9:
                    act_ = raw_
                if run_ is None or running(combo) > run_ + 1e-9:
                    run_ = running(combo)
        return act_, run_

    # The floor is the most a line could draw (unlined rows stacked); the rows-together device and the running
    # current that the least maximum must clear are worked on the arrangement that gives that maximum
    run_load = together(loads)[1]
    act_raw, run_sure = together(sure_loads)
    band_top = None
    if floating:
        st_dev = feeder_limit(stacked[1]) or 0
        band_top = max(st_dev, ceil_h)
        r.step("If the single-phase motors share a line", "with their lines not said they may all be on one line; "
               "the maximum then rises, so a device over the least maximum and up to this one holds only for some "
               "arrangements (believed to match 430.62(A), read line by line)",
               f"{fmt(stacked[0])} to {fmt(stacked[1])} A, rounded down" if abs(stacked[1] - stacked[0]) > 1e-9 else
               f"{fmt(stacked[0])} A, rounded down", f"up to {band_top} A is MARGINAL")
        if run_load > run_sure + 1e-9:
            r.step("Running current with the lines not said", "with every unlined motor on the same line, that line "
                   "draws the most it could; a device under it holds only if they are spread",
                   f"{fmt(run_load)} A on one line; {fmt(run_sure)} A spread the way the least maximum is worked",
                   f"{fmt(run_load)} A floor")

    # ---- no standard size between what the loads draw running and the most the device may be
    kind_word = "Class CC fuse" if cc_feeder else fkind
    nofit = ceil_l < (run_sure if floating else run_load) - 1e-9
    up = None
    ways = []
    if nofit and cc_feeder and run_load > CC_MAX_AMPS:
        ways.append("verify loads and select a suitable protective device with the designer")
        if dev is None:
            if floating and run_sure <= CC_MAX_AMPS:
                r.check("Class CC feeder loading", True, "MARGINAL. Confirm which lines carry each motor.")
                pics.append(("marginal", "Class CC, confirm lines"))
            else:
                r.check(f"Class CC feeder limit {CC_MAX_AMPS} A", False,
                        f"Below the {fmt(run_load)} A running load. Larger wire cannot raise the class limit.")
                pics.append(("fail", "Class CC below running load"))
    elif nofit:
        up = tables.up_to_standard_ocpd(run_load, fuses=fuses)
        target = max(up, need_amps + 0.01)     # 430.62(B): a wire carrying more than 430.24 needs, at least `up`
        circuit_b = max(up, circuit)

        def usable_b(size, sets_=1):
            return tables.ampacity(material, size, term_col(circuit_b, marked, only60, size)) * sets_
        b_pick = next(((1, z) for z in tables.SIZES[: tables.size_index("600") + 1]
                       if z in tables.TABLES["ampacity_" + material]["values"] and usable_b(z) >= target - 1e-9),
                      None) or tables.pick_conductors(material, target, term_col(circuit_b, marked, only60, "1/0"))
        b_amp = usable_b(b_pick[1], b_pick[0])
        if any(x["kind"] == "mca" and not x["parts"] for x in loads):
            ways.append("give each marked unit's compressor_rla and fan_amps, and the device is worked from them "
                        "(440.22(B)(1)) instead of from MCA/1.25")
        ways.append(f"{wire_text(b_pick[0], b_pick[1], mat)} {'carry' if b_pick[0] > 1 else 'carries'} "
                    f"{fmt(b_amp)} A, more than the 430.24 load, so "
                    f"430.62(B) allows up to {feeder_limit(b_amp)} A on it: give it as "
                    "conductor_size")
        ways.append(f"{up} A, the next size up, is MARGINAL: " + (
            "it holds only if the marked units draw their MCA" if up <= ceil_h + 1e-9 else
            f"over the {ceil_l} A maximum, for the inspector to accept"))
        r.step("No standard size fits", f"the most the device may be is under what the loads draw running, and no "
               f"standard {kind_word} lies between them (believed to match 430.62 and 240.6(A))",
               f"{fmt(run_load)} A running against the {ceil_l} A maximum", f"next size up {up} A")
        r.warn(f"No standard feeder {kind_word} fits: the most it may be is {ceil_l} A, under the {fmt(run_load)} A "
               "the loads draw running. Ways on: " + "; or ".join(ways) + ".")

    # ---- interlocked rows add to the device and not to the wire: the device must still protect the wire
    w_amp = ga if (gsize is not None and amp_ok) else wire_amp
    w_txt = wire_text(gsets, gsize, mat) if (gsize is not None and amp_ok) else wtxt
    act_dev = (feeder_limit(act_raw) or 0) if groups else None
    by_interlock = act_dev is not None and ceil_l > act_dev and ceil_l > w_amp + 1e-9
    keep = max(act_dev, feeder_limit(w_amp) or 0) if by_interlock else None
    if by_interlock:
        r.step("Interlocked loads in the device", "430.62 has no interlock exception, so the device counts every "
               "row; the wire counts them one at a time (430.24 Exception No. 3). Counting only the rows that run "
               "together, each choice tried and the largest kept, the device would be",
               f"{fmt(act_raw)} A, rounded down", f"{act_dev} A, against the {ceil_l} A maximum and the "
               f"{fmt(w_amp)} A wire")
        r.warn(f"The feeder {kind_word} maximum, {ceil_l} A, is over the {fmt(w_amp)} A {w_txt} only because loads "
               "that never run together were added together for the device. The device must still protect the "
               f"wire: a {kind_word} over {fmt(w_amp)} A leaves the wire to the interlock alone. Keep it at or under "
               f"{keep} A, or pull a larger wire (430.62(B)).")

    # ---- the device the user has
    if dev is not None:
        dname = f"{fmt(dev)} A feeder {kind_word} against the feeder maximum"   # one name on both editions
        why_b = f" 430.62(B): the {fmt(ga)} A wire allows it." if use_b and dev > (light_dev or 0) else ""
        if (floating and run_sure - 1e-9 <= dev <= band_top + 1e-9
                and (dev < run_load - 1e-9 or dev > ceil_h + 1e-9)):
            r.check(dname, True, "MARGINAL. Give the lines: the maximum depends on which lines the single-phase "
                    f"motors are on. Spread the least way it is {ceil_l} A; all on one line it is up to {band_top} A "
                    f"and that line draws {fmt(run_load)} A running. {fmt(dev)} A holds for some arrangements, not "
                    "every one.")
            reasons.append("Give the lines: the maximum depends on which lines the single-phase motors are on")
            pics.append(("marginal", f"{fmt(dev)} A, give the lines"))
        elif dev < run_load - 1e-9:
            r.check(dname, False, f"Under the {fmt(run_load)} A the loads draw running (motors at the current they "
                    "are counted at, marked units at MCA/1.25 or their compressor and fan amps, other loads at their "
                    "amps"
                    + (", the interlocked rows that run together, the largest choice" if groups else "")
                    + f"). It will not carry the load (the maximum is {ceil_l} A).")
            pics.append(("fail", f"{fmt(dev)} A will not carry the load"))
        elif dev <= ceil_l + 1e-9 and by_interlock and dev > w_amp + 1e-9 and dev > act_dev + 1e-9:
            r.check(dname, True, f"MARGINAL. At or under the {ceil_l} A maximum only by adding interlocked loads "
                    f"that never run together, and over the {fmt(w_amp)} A {w_txt}. The device must still protect "
                    f"the wire. Use {keep} A or less, or a larger wire (430.62(B)).")
            reasons.append("Over the wire only because interlocked loads were added")
            pics.append(("marginal", f"{fmt(dev)} A, over the {fmt(w_amp)} A wire"))
        elif dev <= ceil_l + 1e-9:
            r.check(dname, True, f"At or under the {ceil_l} A maximum (believed to match 430.62"
                    + ("(B)" if why_b else "(A) and 430.63") + ")." + why_b)
            pics.append(("pass", f"{fmt(dev)} A feeder {kind_word}"))
        elif (b75 is not None and dev <= b75 + 1e-9) and dev > ceil_h + 1e-9:
            r.check(dname, True, f"MARGINAL. Read the lugs: every lug marked 75 C? Not said, the wire is held to "
                    f"60 C, {fmt(ga)} A, and the most the device may be is {ceil_l} A ("
                    + ("430.62(B), on that wire" if use_b else "430.62(A)") + f"). At 75 C the wire carries "
                    f"{fmt(ga75)} A and 430.62(B) allows {b75} A, enough for this {fmt(dev)} A {kind_word} (believed "
                    "to match 110.14(C)(1) and 430.62(B)).")
            reasons.append("Read the lugs: every lug marked 75 C?")
            pics.append(("marginal", f"{fmt(dev)} A {kind_word}, read the lugs"))
        elif dev <= ceil_h + 1e-9:
            r.check(dname, True, f"MARGINAL. Over the {ceil_l} A light-end maximum and at or under the {ceil_h} A "
                    "heavy end. It holds only if the marked units draw up to their MCA running. Read their rated "
                    "loads, or use the smaller device.")
            reasons.append("Holds only if the marked units draw up to their MCA")
            pics.append(("marginal", f"{fmt(dev)} A, over {ceil_l} A"))
        elif up is not None and dev <= up + 1e-9:
            r.check(dname, True, f"MARGINAL. No standard {kind_word} lies between the {fmt(run_load)} A the loads "
                    f"draw running and the {ceil_l} A maximum. {fmt(dev)} A is the next size up: over the maximum "
                    "(believed to match 430.62), so it is the inspector's call, or pull a larger wire and use "
                    "430.62(B).")
            reasons.append("No standard size fits: the next size up is the inspector's call")
            pics.append(("marginal", f"{fmt(dev)} A, next size up"))
        else:
            top_ = max(ceil_h, band_top or 0)
            r.check(dname, False, f"Over the {top_} A most the feeder device may be"
                    + (" however the single-phase motors are on the lines" if band_top and band_top > ceil_h else "")
                    + " (believed to match 430.62 and 430.63).")
            pics.append(("fail", f"{fmt(dev)} A, over {top_} A max"))

    # ---- equipment ground: from the device given, else from the most the device may be (the heavy end)
    g_dev = dev or max(ceil_h, up or 0, band_top or 0)
    ground = equipment_ground(r, material, g_dev, sets, wire, gsets, gsize,
                              why="" if dev else (f", the next size up, {up} A, where no standard size fits"
                                                  if up is not None and up > max(ceil_h, band_top or 0) else
                                                  f", {band_top} A, the most it may be with the single-phase motors "
                                                  "on one line" if band_top and band_top > ceil_h else
                                                  ", the most it may be, at the heavy end"))
    local_codes.uses(size=ground, material=material, use="egc", picked=True, where="the equipment ground",
                     answer_key="ground", circuit="power")

    site_checks(r, inputs, "the motor feeder", pics)
    r.warn(NOT_FOR)
    for w in row_warns:
        r.warn(w)
    plate_rows = [x["label"] for x in loads if x.get("src") in ("nameplate", "fan")]
    r.warn("Every motor is counted at its table full-load current, never the nameplate"
           + (f", except {', '.join(plate_rows)}, at the nameplate amps (430.6(A)(1))" if plate_rows else "")
           + ". A motor under 1,200 rpm or built for high torque counts at its nameplate amps: say so on its row. "
           "Each branch value is the most that branch's device could be, not the one installed (430.62(A)). Run "
           "motor-circuit for each branch.")
    if any(x["kind"] == "mca" for x in loads):
        r.warn("A marked unit counts at its MCA in the wire, which is conservative, and from MCA/1.25 to its MCA in "
               "the feeder device, or at its compressor and fan amps where given. Its own fans are inside the MCA; "
               "do not list them again as motors.")
    if any(x.get("inst") for x in loads):
        r.warn("An instantaneous-trip breaker is a setting, not a rating. It is allowed only as part of a listed "
               "combination motor controller, set from the maker's table (believed to match 430.52(C)(3)). The feeder "
               "counts it at the feeder device's percent, not its setting. Run motor-circuit for that branch.")
    r.warn("Long feeder? Run voltage-drop.")

    fails = [c.name for c in r.checks if not c.passed]
    margs = [c.name for c in r.checks if c.state == "marginal"]
    answer = {}
    if fails:
        answer["FAILED"] = "; ".join(fails)
    if margs:
        answer["MARGINAL"] = "; ".join(margs) + ". " + " ".join(dict.fromkeys(reasons))
    if nofit:
        dev_line = (f"No standard {kind_word} fits: the most it may be is {ceil_l} A, under the {fmt(run_load)} A the "
                    "loads draw running. " + "; or ".join(ways)[0].upper() + "; or ".join(ways)[1:])
    else:
        dev_line = f"{ceil_l} A maximum {kind_word}"
        if ceil_h > ceil_l:
            dev_line += f"; up to {ceil_h} A is MARGINAL, holding only if the marked units draw their MCA"
    if floating and band_top > max(ceil_h, up or 0):
        dev_line += (f"; up to {band_top} A is MARGINAL: give the lines, the maximum depends on which lines the "
                     "single-phase motors are on")
    if floating and run_load > ceil_l + 1e-9:
        dev_line += (f". With every single-phase motor on one line that line draws {fmt(run_load)} A, over "
                     f"{ceil_l} A: give the lines")
    if use_b:
        dev_line += f" (430.62(B), on the {fmt(ga)} A wire; {light_dev} A by 430.62(A))"
    answer.update({
        "feeder fuse" if fuses else "feeder breaker": dev_line,
        "feeder wire": f"{wtxt} at {temp} ({fmt(wire_amp)} A" + (" total" if sets > 1 else "")
                       + f", needs {_min(need_amps)} A).{lug_note} {BASIS}.",
        "ground": f"{sz(ground)} {mat}" + (" in each raceway" if par_sets > 1 else ""),
        "wire load (430.24)": f"{_min(need_amps)} A",
        "largest branch": f"{fmt(top)} A, {largest['label']}",
    })
    r.answer = answer
    if gsize is not None and amp_ok and (gsets, str(gsize)) != (sets, str(wire)):
        local_codes.table_value(r, "feeder wire", "the smallest wire the feeder needs",
                                f"the {wire_text(gsets, gsize, mat)} you gave is the wire checked")
    r.figure_svg = _figure(volts, phase, loads, wtxt, temp, dev_line, need_amps, pics)
    return r


def _figure(volts, phase, loads, wtxt, temp, dev_line, need_amps, checks) -> str:
    c = svg.Canvas(900, 560, "Motor feeder", f"{fmt(volts)} V, {'three' if phase == 3 else 'single'}-phase, "
                   f"{len(loads)} loads")
    y = 170
    c.rect(40, y - 22, 70, 44, svg.WHITE, svg.INK, 2, rx=4)
    c.text(75, y + 5, "OCPD", 12, svg.INK, "middle", "700")
    c.line(110, y, 820, y, svg.ACCENT, 4)
    c.text(300, y - 14, f"{wtxt} {temp}, needs {_min(need_amps)} A", 12.5, svg.ACCENT, "middle", "600")
    shown = loads[:6]
    step = 700 / max(len(shown), 1)
    for k, x in enumerate(shown):
        cx = 150 + step * k + step / 2
        c.line(cx, y, cx, y + 50, svg.INK, 2)
        if x["kind"] in ("motor", "compressor"):
            c.circle(cx, y + 80, 28, svg.ACCENT_TINT, svg.ACCENT, 2)
            c.text(cx, y + 86, "M" if x["kind"] == "motor" else "C", 16, svg.INK, "middle", "700")
        else:
            c.rect(cx - 30, y + 52, 60, 56, svg.ACCENT_TINT, svg.ACCENT, 2, rx=4)
            c.text(cx, y + 86, "MCA" if x["kind"] == "mca" else "load", 12, svg.INK, "middle", "700")
        c.text(cx, y + 128, f"{fmt(x['light'])} A" if x["light"] == x["heavy"] else
               f"{fmt(x['light'])}-{fmt(x['heavy'])} A", 12, svg.SECONDARY, "middle")
        if x["branch"] is not None:
            c.text(cx, y + 146, f"branch {fmt(x['branch'])} A", 11.5, svg.SECONDARY, "middle")
    if len(loads) > len(shown):
        c.text(820, y + 170, f"and {len(loads) - len(shown)} more", 12, svg.MUTED, "end")
    c.text(40, 380, "Feeder device:", 13.5, svg.INK, "start", "700")
    c.text(170, 380, dev_line[:100], 13, svg.SECONDARY, "start")
    failed = any(state == "fail" for state, _ in checks)
    shown_c = [(s, t) for s, t in checks if not (failed and s == "pass")]
    for (vx, vy), (state, text) in zip([(40, 440), (470, 440), (40, 476), (470, 476)], shown_c):
        if state == "marginal":
            c.tag(vx, vy, "MARGINAL  " + text, svg.BG, svg.SECONDARY, svg.INK, 14, anchor="start")
        else:
            c.verdict(vx, vy, state == "pass", text)
    c.caption("One feeder to motors and marked units. Each branch is its own circuit: run motor-circuit or "
              "hvac-equipment for it.")
    return c.render()
