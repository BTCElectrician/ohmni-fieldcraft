"""HVAC equipment: one air conditioning or refrigeration unit on one circuit. Built to contracts/hvac-equipment.md,
which is the authority.

Every input it takes is on that page, and nothing else is read, so core.run refuses anything else by name.
"""
from __future__ import annotations

import re

from . import local_codes, methods, svg, tables
from .calc_continuous_load import term_col, terminal_marking
from .calc_wire_derating import _inch_words, _insulation
from .core import Result, fmt, line_to_line, need, phase_of, register, yes_no, article
from .motor_common import (_column, _hp, _min, duty_and_scope, equipment_ground, hp_shown, location,
                           site_checks, sz, wire_text)

# Hand case 1 of the contract.
EXAMPLE = {
    "volts": 480,
    "phase": 3,
    "mca": 28.5,
    "mocp": 45,
    "mocp_marking": "max fuse",
    "material": "cu",
    "terminals_marked_75c": "yes",
    "conductor_size": "10",
    "device_amps": 45,
    "device_type": "fuse",
}

TALK = [
    "Is it one unit on one circuit: a rooftop unit, a condenser, a split-system outdoor unit, an air handler, or a "
    "bare compressor? A window unit or anything on a cord is not this tool, and two units is a feeder.",
    "What voltage and phase is on the nameplate for this job? 600 volts and under.",
    "Read me the nameplate: MCA (minimum circuit ampacity) and MOCP (maximum overcurrent protection). If the plate has "
    "two rows, like 45/41, which row matches the voltage and the heat kit installed?",
    "Does the plate say max fuse, or max fuse or HACR breaker?",
    "No MCA on it? Then the compressor's RLA, its branch-circuit selection current if marked, its locked-rotor amps, "
    "and the amps of each fan. Is each fan single-phase or three-phase? Many three-phase units run single-phase fans.",
    "Does the maker's literature give a disconnect size, an FLA and an LRA for this row? Those settle the disconnect.",
    "Copper or aluminum? Are the lugs on the disconnect and the unit marked 75 C?",
    "What do you have in: the wire size, the breaker or fuse and which kind, and the disconnect's amps and "
    "horsepower? I will check them.",
    "Is it on a roof or outdoors? What does it run in, and how long is the whip? Is the pipe in the sun on the "
    "roof, and how high off the roof?",
]

tables.TABLES.setdefault("hvac_percent", {
    "basis": "rule",
    "believed_to_match": "440.32 (one compressor's wire, 125 percent of the greater of its rated-load current and "
                         "branch-circuit selection current), 440.33 (a compressor with other motors: 25 percent of "
                         "the highest-rated added to the sum), 440.22(A) (branch breaker or fuse, 175 percent, up to "
                         "225 percent where the unit will not start, and not required under 15 A), 440.12(A)(1) and "
                         "(B)(2) (disconnect, 115 percent), 440.12(C) (locked-rotor current taken as 6 times the "
                         "rated-load current where not marked), 440.35 (wire ampacity at least the marked minimum "
                         "circuit ampacity, no percent added)",
    "values": {"compressor wire": 125, "added on the highest-rated motor": 25, "branch device": 175,
               "branch device, will not start": 225, "branch device floor, amps": 15, "disconnect": 115,
               "locked rotor, times the rated-load current": 6, "wire against the marked MCA": 100},
})

CABLE_KINDS = ("NM", "UF", "NMX")      # cable held to its 60 C ampacity (334.80, 340.80), as continuous-load reads it
ROOM = ("room", "window", "ptac", "through the wall", "thru the wall", "cord", "corded", "plug", "portable")
FUSE_ONLY = ("fuse only", "max fuse", "maximum fuse", "fuse", "fuses", "max fuse size", "time delay fuse")
FUSE_OR_HACR = ("fuse or hacr breaker", "hacr", "fuse or breaker", "max fuse/breaker", "max fuse or breaker",
                "max fuse or hacr breaker", "fuse or hacr", "hacr breaker",
                "max fuse/hacr breaker", "fuse/breaker", "fuse/hacr breaker")
# A breaker as plates abbreviate it: 'CKT BRK', 'CKT BKR', 'BKR', 'BRKR', 'CB'. 'circuit breaker' has 'breaker'.
BREAKER_WORDS = {"hacr", "breaker", "breakers", "brk", "brks", "bkr", "bkrs", "brkr", "brkrs", "cb", "cbs"}
# 'MFA' on a ductless or VRF plate is read the way the field reads it: a fuse or an HACR breaker of that size
# (Collin, 2026-12-10). Spelled out, 'max fuse' still reads as fuse only.
MFA_WORDS = {"mfa"}
# Said plainly that a breaker is not allowed: fuse only, fuses only, only fuses, no breaker, not a breaker.
FUSE_ONLY_WORDS = re.compile(r"\bfuses? only\b|\bonly (time delay )?fuses?\b|\bno (hacr )?(circuit |ckt )?(breaker|brk|brkr|bkr|cb)s?\b"
                             r"|\bnot (a |an )?(hacr )?(circuit |ckt )?(breaker|brk|brkr|bkr|cb)s?\b")
# The maker's MCA is worked to the amp, then printed rounded up: to the tenth (Carrier, Goodman), or to the whole amp
# (Trane, Lennox, and a test-data MCA). An MCA under 1 A over the motors' own figure is that rounding, not a load.
ROUNDING_AMPS = 1.0
BLANK = ("", "-", "n/a", "na", "none", "not marked", "unmarked", "blank")
BASIS = ("Table ampacity at 30 C with three or fewer current-carrying wires, before any correction for heat or "
         "bundling. Run wire-derating for that")
NOT_FOR = ("It is not for a room air conditioner or anything on a cord (440 Part VII), a drive added in the field, a "
           "unit with two supply circuits (run each circuit), more than one unit on a feeder (run motor-feeder), or "
           "over 600 V.")



def _cooler(a, b):
    """The cooler of two columns like '60C' and '75C'; None is no limit."""
    if a is None or b is None:
        return a or b
    return a if int(a[:2]) <= int(b[:2]) else b


def _roof_line() -> str:
    """The rooftop line for this run's edition: 7/8 in (NEC 2017), 3/4 in (NEC 2023)."""
    return _inch_words(tables.TABLES["rooftop_sun_adder"]["values"]["under_in"])

def _pct(key: str) -> float:
    return float(tables.lookup("hvac_percent", key))


def _plate(inputs, key, **limits):
    """A nameplate figure, after refusing a slash: two figures are two rows of the plate."""
    raw = inputs.get(key)
    if isinstance(raw, str) and "/" in raw:
        raise ValueError(f"Input '{key}' is {raw!r}, two figures in one. A plate with a heat kit, or a dual-voltage "
                         "plate, prints a row for each. Give the one figure from the row that matches the job voltage "
                         "and the heat kit installed. Ask the user to read it.")
    return need(inputs, key, float, positive=True, **limits)


def _amps_list(inputs, key):
    """One number or a list of numbers, each a nameplate figure."""
    raw = inputs.get(key)
    if raw in (None, "", []):
        return []
    if isinstance(raw, list):
        return [_plate({f"{key}[{i}]": v}, f"{key}[{i}]") for i, v in enumerate(raw)]
    return [_plate(inputs, key)]


def _per_fan(inputs, key, n, read):
    """One figure per fan, in the order of fan_amps, with a blank (None, "", "not marked") for a fan whose plate does
    not mark it: [] when none is given."""
    raw = inputs.get(key)
    if raw in (None, "", []):
        return []
    vals = raw if isinstance(raw, list) else [raw]
    if len(vals) != n:
        raise ValueError(f"Input '{key}' has {len(vals)} figure(s) and fan_amps has {n}. Give one for each fan, in the "
                         "same order, with its amps. Leave a fan's place blank (null) where its plate does not mark it.")
    out = [None if v is None or (isinstance(v, str) and v.strip().lower() in BLANK) else read(f"{key}[{k}]", v)
           for k, v in enumerate(vals)]
    return out if any(v is not None for v in out) else []


def _volts(inputs):
    """The supply volts. A dual-rated plate ('208/230', '208-230') is refused with its own question: which voltage
    the job supplies. A line-to-neutral pair (120/208, 277/480, 120/240) gets the general two-voltage question."""
    raw = inputs.get("volts")
    if isinstance(raw, str):
        m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*v?\s*(?:/|-|to)\s*(\d+(?:\.\d+)?)\s*v?\s*", raw.lower())
        if m:
            lo, hi = sorted(float(x) for x in m.groups())
            if lo > 0 and not (1.68 <= hi / lo <= 1.78 or 1.9 <= hi / lo <= 2.1):
                raise ValueError(f"Input 'volts' is {raw!r}: a dual-rated plate, made to run on either voltage. Give the "
                                 f"voltage this job supplies, {fmt(lo)} or {fmt(hi)}. Then read the MCA and MOCP off the "
                                 f"plate's row for that voltage; where the plate prints one row for both, use that row. "
                                 "Ask the user.")
    return need(inputs, "volts", float, positive=True)


def _marking(v):
    """'fuse only', 'fuse or HACR breaker' or 'breaker only' from the plate's words. A plate's breaker is often
    abbreviated: 'MAX FUSE OR CKT BRK', 'MAX FUSE/CKT BKR', 'max fuse/bkr', 'CB'. 'MFA' reads as a fuse or an HACR
    breaker. A plate that names only a breaker ('Maximum Circuit Breaker', 'MAX. CKT. BKR') is breaker only: the
    maker's instructions say a breaker (Fujitsu, Samsung). Words that say fuse only win over any breaker word."""
    s = " ".join(re.sub(r"[^a-z/ ]", " ", str(v).lower().replace(".", "")).split())      # 'M.F.A.' is 'mfa'
    words = set(re.findall(r"[a-z]+", s))
    if FUSE_ONLY_WORDS.search(s) or re.search(r"\b(breaker|brk|brkr|bkr|cb)s? (not (allowed|permitted)|prohibited)\b", s):
        if "fuse" not in s and "fuses" not in s:
            raise ValueError("Read the complete plate. A breaker prohibition alone does not identify the permitted device.")
        return "fuse only"
    if re.search(r"\b(breaker|brk|brkr|bkr|cb)s? only\b|\bonly (an? )?(hacr )?(circuit |ckt )?(breaker|brk|brkr|bkr|cb)s?\b|\bno fuses?\b", s):
        return "HACR breaker only" if "hacr" in words else "breaker only"
    if words & MFA_WORDS:
        return "fuse or HACR breaker"
    if words & BREAKER_WORDS and "fuse" not in s and "hacr" not in words:
        return "breaker only"
    if s in FUSE_OR_HACR or words & BREAKER_WORDS:
        return "fuse or HACR breaker"
    if s in FUSE_ONLY or "fuse" in s:
        return "fuse only"
    raise ValueError(f"Input 'mocp_marking' is {v!r}. Does the plate say max fuse (fuse only), or max fuse or HACR "
                     "breaker? Ask the user to read it.")


def _device_type(v):
    s = " ".join(re.sub(r"[^a-z ]", " ", str(v).lower()).split())
    if "hacr" in s:
        return "HACR breaker"
    if "breaker" in s or s in ("cb", "circuit breaker"):
        return "breaker"
    if "fuse" in s:
        return "fuse"
    raise ValueError(f"Input 'device_type' is {v!r}. Is it a fuse, a breaker, or a breaker marked HACR? Ask the user.")


def _fans_named(idx):
    """'fan 2', 'fans 1 and 2', 'fans 1, 2 and 3' from zero-based fan indexes."""
    n = [str(k + 1) for k in idx]
    if len(n) < 2:
        return f"fan {n[0]}" if n else ""
    return "fans " + ", ".join(n[:-1]) + " and " + n[-1]


def _its(idx):
    return "its" if len(idx) == 1 else "their"


def _it(idx):
    return "it" if len(idx) == 1 else "them"


def _flc_col(volts, phase):
    if phase == 3:
        return "motor_flc_3ph", _column(volts)
    for lo, hi, col in ((110, 120, "115V"), (200, 200, "200V"), (208, 208, "208V"), (220, 240, "230V")):
        if lo <= volts <= hi:
            return "motor_flc_1ph", col
    raise ValueError(f"{fmt(volts)} V single-phase is not a column of the single-phase motor table. It reads 115 "
                     "(110 to 120), 200, 208, and 230 (220 to 240). Ask the user to read the voltage off the nameplate.")


def _lrc_col(volts, phase):
    if phase == 3:
        return "motor_lrc_3ph", _column(volts)
    for lo, hi, col in ((110, 120, "115V"), (208, 208, "208V"), (220, 240, "230V")):
        if lo <= volts <= hi:
            return "motor_lrc_1ph", col
    return "motor_lrc_1ph", None          # 200 V single-phase: the printed table has no column


def _equivalent_hp(table, col, amps, factor=1.0):
    """(row key, row value): the first row at or above the amps, the next higher when between. None past the table.
    `factor` scales the column (a single-phase fan over 240 V reads the 230 V column at 230/460 or 230/575)."""
    if col is None:
        return None
    t = tables.TABLES[table]
    i = t["columns"].index(col)
    for key, row in sorted(t["values"].items(), key=lambda kv: float(kv[0])):
        if row[i] is not None and round(row[i] * factor, 6) >= amps - 1e-9:
            return key, round(row[i] * factor, 6)
    return None


def _lrc_row(table, col, hp, factor=1.0):
    """Table 430.251's locked-rotor current for a horsepower: its row, or the next row up; the first row when the
    horsepower is under it. None when the column is missing or the horsepower is past the table."""
    if col is None:
        return None
    t = tables.TABLES[table]
    i = t["columns"].index(col)
    for key, row in sorted(t["values"].items(), key=lambda kv: float(kv[0])):
        if float(key) >= hp - 1e-9 and row[i] is not None:
            return key, round(row[i] * factor, 6)
    return None


def _single_phase_fan_cols(volts):
    """(full-load column, locked-rotor column, factor) for a single-phase fan connected line to line on a three-phase
    unit. Tables 430.248 and 430.251(A) print 115, 200 (full-load only), 208 and 230 V. Over 240 V they print no
    column: the 230 V column is read at 230/460 (or 230/575) of its current, the same horsepower drawing that much
    less at the higher voltage. None for a column the tables do not have (200 V locked rotor)."""
    if volts > 240:
        return "230V", "230V", 230 / float(_column(volts)[:3])
    return _flc_col(volts, 1)[1], _lrc_col(volts, 1)[1], 1.0


@register("hvac-equipment", "One air conditioning or refrigeration unit: wire, breaker or fuse, ground, disconnect.",
          EXAMPLE, TALK, contract=True)
def hvac_equipment(inputs: dict) -> Result:
    # ---- what it is, and what it is not
    duty_and_scope(inputs, {
        "field_added_drive": "A drive added in the field is not worked here. The wire to a drive is sized from the "
                             "drive's rated input, and the drive maker sets its protection (430.122). A drive built "
                             "into a listed unit with a marked MCA and MOCP is covered: leave this out and give "
                             "the plate. Tell the user."})
    if inputs.get("unit_type") not in (None, ""):
        words = f" {' '.join(str(inputs['unit_type']).lower().replace('-', ' ').split())} "
        if any(f" {w} " in words for w in ROOM):
            raise ValueError(f"Input 'unit_type' is {inputs['unit_type']!r}. A room air conditioner, window unit, "
                             "PTAC, or any unit on a cord and plug is 440 Part VII, not worked here. Tell the user.")
    for key, why in (("supply_circuits", "A unit with two supply circuits is two circuits. Run each one separately, "
                                         "with its own nameplate row."),
                     ("units", "More than one unit on a circuit is a feeder. Run motor-feeder.")):
        if inputs.get(key) not in (None, "") and need(inputs, key, int, minimum=1) > 1:
            raise ValueError(f"Input '{key}' is {inputs[key]!r}. {why}")
    phase = phase_of(need(inputs, "phase", lambda v: v))
    volts = _volts(inputs)
    if volts > 600:
        raise ValueError(f"{fmt(volts)} V is over 600 V. This calculator works 600 V and under. Tell the user.")
    if phase == 3:
        volts = line_to_line(volts, 3, "volts")
    has_mca = inputs.get("mca") not in (None, "")
    has_mocp = inputs.get("mocp") not in (None, "")
    if has_mca != has_mocp:
        given, missing = ("mca", "mocp") if has_mca else ("mocp", "mca")
        raise ValueError(f"You gave {given} without {missing}. A plate that marks one marks both. Ask the user to read "
                         "the MCA and the MOCP off the same row.")
    mca = mocp = None
    if has_mca:
        mca = _plate(inputs, "mca", maximum=6000)
        mocp = _plate(inputs, "mocp", maximum=6000)
        if mocp < mca - 1e-9:
            raise ValueError(f"MOCP {fmt(mocp)} A is under MCA {fmt(mca)} A. No nameplate marks that: one of the two "
                             "was misread. Ask the user to read both off the same row of the plate.")
    marking = None
    if inputs.get("mocp_marking") not in (None, ""):
        marking = _marking(inputs["mocp_marking"])
    rla = _amps_list(inputs, "compressor_rla")
    bcsc = _amps_list(inputs, "compressor_bcsc")
    lra = _amps_list(inputs, "compressor_lra")
    fans = _amps_list(inputs, "fan_amps")
    # Per fan, a blank where the plate does not mark it (Trane marks the condenser fan's LRA, not the ECM blower's).
    fan_lra = _per_fan(inputs, "fan_lra", len(fans), lambda k, v: _plate({k: v}, k))
    fan_hp = _per_fan(inputs, "fan_hp", len(fans), lambda k, v: _hp({k: v}, k, k))
    # Per fan, its phase: many three-phase units run single-phase condenser fans and blowers, line to line.
    fan_phase = _per_fan(inputs, "fan_phase", len(fans), lambda k, v: phase_of(v, k))
    if phase == 1 and 3 in fan_phase:
        k = fan_phase.index(3)
        raise ValueError(f"Input 'fan_phase[{k}]' is three-phase on a single-phase unit. A three-phase fan cannot run "
                         "on a single-phase supply: one of the two was misread. Ask the user to read the unit's plate and "
                         "the fan's.")
    # The maker's published disconnect figures (Carrier's "DISC. SIZE" FLA and LRA), given together.
    has_dfla = inputs.get("disconnect_fla") not in (None, "")
    has_dlra = inputs.get("disconnect_lra") not in (None, "")
    if has_dfla != has_dlra:
        given, missing = ("disconnect_fla", "disconnect_lra") if has_dfla else ("disconnect_lra", "disconnect_fla")
        raise ValueError(f"You gave {given} without {missing}. The maker publishes the disconnect's full-load and "
                         "locked-rotor amps together, on the same row. Ask the user to read both, or leave both out.")
    disc = None
    if has_dfla:
        disc = (_plate(inputs, "disconnect_fla", maximum=6000), _plate(inputs, "disconnect_lra", maximum=60000))
        if disc[1] < disc[0] - 1e-9:
            raise ValueError(f"disconnect_lra {fmt(disc[1])} A is under disconnect_fla {fmt(disc[0])} A. Locked-rotor "
                             "current is never under the running current: the two were swapped or misread. Ask the user to "
                             "read both off the same row.")
    heater = None
    if inputs.get("heater_amps") not in (None, ""):
        heater = _plate(inputs, "heater_amps", maximum=6000)
        if not has_mca:
            raise ValueError("You gave heater_amps without the MCA and MOCP. A unit with a heater is marked with "
                             "both, from the row for the heat installed. Ask the user to read them off the plate.")
        if not rla and disc is None:
            raise ValueError("You gave heater_amps without the compressor and fan amps. The disconnect counts the "
                             "heater with every motor (440.12(B)), so it needs the compressor's RLA and LRA and each "
                             "fan's amps too. Ask the user to read them off the plate.")
        if heater > mca + 1e-9:
            raise ValueError(f"Heater {fmt(heater)} A is over the {fmt(mca)} A MCA. No plate marks that: one of the "
                             "two was misread, or they come from different rows. Ask the user to read both off the row for "
                             "the heat installed.")
    for key, vals in (("compressor_bcsc", bcsc), ("compressor_lra", lra)):
        if vals and len(vals) != len(rla):
            raise ValueError(f"Input '{key}' has {len(vals)} figure(s) and compressor_rla has {len(rla)}. Give one "
                             "for each compressor, in the same order.")
    if not has_mca:
        if not rla:
            raise ValueError("Missing input: mca and mocp, or compressor_rla. Ask for the MCA and MOCP off the "
                             "nameplate. If the plate has none, ask for the compressor's rated-load current (RLA).")
        if len(rla) > 1:
            raise ValueError("More than one compressor and no MCA marked. The maker marks an MCA and MOCP on a unit "
                             "with more than one compressor. Ask the user to read them off the plate.")
    comp = [max(a, b) for a, b in zip(rla, bcsc or rla)]
    disc_held = False      # the maker's FLA reads as the summed current, not a size with the 115 percent in it
    if disc is not None:
        d_fla = disc[0]
        if has_mca:
            # The disconnect size is 115 percent of the summed currents, and the MCA (125 percent of the largest plus
            # the rest) is at least that sum: no plate prints a disconnect FLA over 1.15 x MCA. The summed current is
            # at least MCA/1.25, less the maker's rounding of the MCA. Half an amp for the FLA printed to the amp.
            if d_fla > 1.15 * mca + 0.5:
                raise ValueError(f"disconnect_fla {fmt(d_fla)} A is over 1.15 x the {fmt(mca)} A MCA "
                                 f"({fmt(1.15 * mca)} A). The MCA is at least the summed current, so no plate prints "
                                 "that: the two come from different rows, or one was misread. Ask the user to read both off "
                                 "the row for this voltage and the heat installed.")
            if d_fla < (mca - ROUNDING_AMPS) / 1.25 - 0.5:
                raise ValueError(f"disconnect_fla {fmt(d_fla)} A is under the least the unit's summed current can be "
                                 f"against the {fmt(mca)} A MCA (MCA less 1 A of rounding, / 1.25: "
                                 f"{fmt((mca - ROUNDING_AMPS) / 1.25)} A). No plate prints that: the two come from "
                                 "different rows, or one was misread. Ask the user to read both off the same row.")
            disc_held = d_fla < 1.15 * (mca - ROUNDING_AMPS) / 1.25 - 0.5
        if comp or fans:
            motors_given = sum(comp) + sum(fans)
            if d_fla < motors_given - 0.5:
                raise ValueError(f"disconnect_fla {fmt(d_fla)} A is under the {fmt(motors_given)} A the compressor and "
                                 "fan amps add to. The maker's disconnect figure counts every motor, so no plate "
                                 "prints that: the two come from different rows, or one was misread. Ask the user.")
            disc_held = disc_held or d_fla < 1.15 * motors_given - 0.5
    material = tables.mat(need(inputs, "material", str))
    mat = "Cu" if material == "cu" else "Al"
    marked, only60 = terminal_marking(inputs)
    loc = location(inputs)
    gsize = None
    if inputs.get("conductor_size") not in (None, ""):
        gsize = str(inputs["conductor_size"])
        tables.size_index(gsize)
    sets_given = inputs.get("conductor_sets") not in (None, "")
    gsets = need(inputs, "conductor_sets", int, 1, minimum=1, maximum=12)
    if sets_given and gsize is None:
        raise ValueError("Input 'conductor_sets' was given without 'conductor_size'. Ask what size wire is in each "
                         "set.")
    dev = dtype = None
    if inputs.get("device_type") not in (None, ""):
        dtype = _device_type(inputs["device_type"])
    if inputs.get("device_amps") not in (None, ""):
        dev = need(inputs, "device_amps", float, minimum=1, maximum=6000)
        if dtype is None:
            raise ValueError(f"You gave {article(fmt(dev))} A device but not what kind. Is it a fuse, a breaker, or a "
                             "breaker marked HACR? Ask the user.")
    d_amps = d_hp = None
    if inputs.get("disconnect_amps") not in (None, ""):
        d_amps = need(inputs, "disconnect_amps", float, positive=True)
    if inputs.get("disconnect_hp") not in (None, ""):
        d_hp = _hp(inputs, "disconnect_hp", "disconnect_hp")
    sccr = None
    if inputs.get("sccr_amps") not in (None, ""):
        sccr = need(inputs, "sccr_amps", float, positive=True)
    length = None
    if inputs.get("length_ft") not in (None, ""):
        length = need(inputs, "length_ft", float, positive=True)

    # ---- derating, only when the user gave a condition that derates
    amb_in = need(inputs, "ambient_c", float, minimum=-40, maximum=90) if inputs.get("ambient_c") not in (None, "") \
        else None
    ccc = need(inputs, "current_carrying_conductors", int, minimum=1, maximum=200) \
        if inputs.get("current_carrying_conductors") not in (None, "") else None
    sun = yes_no(inputs["rooftop_in_sun"], "rooftop_in_sun") if inputs.get("rooftop_in_sun") not in (None, "") \
        else None
    height = None
    if inputs.get("height_above_roof_in") not in (None, ""):
        height = need(inputs, "height_above_roof_in", float, minimum=0, maximum=600)
    if sun and height is None:
        raise ValueError("Missing input: height_above_roof_in. The run is on a roof in the sun. Ask how high the "
                         "bottom of the pipe sits above the roof, in inches. Lying on the roof is 0.")
    ins_raw = inputs.get("insulation")
    derate = amb_in is not None or (ccc or 0) > 3 or bool(sun)
    ins = ins_col = None
    if ins_raw not in (None, ""):
        ins = _insulation(ins_raw)
    if derate and ins is None:
        raise ValueError("Missing input: insulation. A derating condition was given, and the correction starts from "
                         "the insulation's column. Ask what is printed on the wire, like THHN/THWN-2 or XHHW-2.")
    # The insulation, whenever it is given, holds the wire: a raceway on a roof or outdoors is wet inside (300.9),
    # a pipe in the sun on a roof is on a roof, and NM or UF cable is held to 60 C (334.80, 340.80), as wire-derating
    # reads them. A cable named in the wiring method is held the same way, as continuous-load reads it.
    wet = loc in ("rooftop", "outdoors") or bool(sun)
    cable_col = None
    if inputs.get("wiring_method") not in (None, "") and methods.try_kind(inputs["wiring_method"]) in CABLE_KINDS:
        cable_col = "60C"
    if ins is not None:
        ins_col = ins["wet"] if wet else ins["dry"]
        if ins_col is None:
            place = "on a roof" if loc == "rooftop" or sun else "outdoors"
            if ins["cable"]:
                raise ValueError(f"Insulation {ins_raw!r} is NM cable, and NM is not permitted in a wet location "
                                 f"(believed to match 334.12(B)(4)). A run {place} is wet (300.9). Ask what is really "
                                 "there: UF, or wire in a raceway marked for wet locations.")
            raise ValueError(f"Insulation {ins_raw!r} is not rated for a wet location, and a raceway {place} is wet "
                             "inside (300.9). Ask what wire is really there: most THHN is also marked THWN or "
                             "THWN-2.")
        if ins["cable"]:
            cable_col = _cooler(cable_col, ins["cable"])

    r = Result("hvac-equipment", "Air conditioning and refrigeration circuit", inputs, {})
    for t in ("hvac_percent", "standard_ocpd", "standard_fuse_only_ratings", f"ampacity_{material}",
              "terminal_temperature_rule", f"egc_{material}"):
        r.use_table(t)
    local_codes.uses(material=material, size=gsize, volts=volts, use="branch", where="the unit's circuit",
                     circuit="power", method=inputs.get("wiring_method"), length_ft=length,
                     location=loc if loc != "indoors" else None)
    pics = []
    reasons = []
    fuses = dtype == "fuse" or (dtype is None and marking == "fuse only")
    ed23 = tables.active_edition() >= 2023
    # Next size up (2023 Exception No. 1) with no device kind said: the fuse list, never the larger breaker size
    # (600.25 A goes to a 601 A fuse; a breaker would go to 700 A).
    up_fuses = fuses or dtype is None
    brk_note = None

    # ---- the currents
    running = None
    b2 = False
    b1_alt = b1_txt = None     # 2023, compressor and fans: the top of the band 440.22(B)(1) leaves unsettled
    ws_cite = "440.22(A) Exception No. 2" if ed23 else "440.22(A)"
    if has_mca:
        r.step("Nameplate", "the row for this job's voltage and heat kit", f"MCA {fmt(mca)} A, MOCP {fmt(mocp)} A"
               + (f", {marking}" if marking else ", device kind not said"), "marked by the maker (440.4(B))")
        need_amps = mca
        r.step("Wire must carry", "at least the marked MCA, with no percent added: the maker's MCA already holds "
               "the 125 percent (believed to match 440.35 and 440.4(B))", f"MCA {fmt(mca)} A", f"{fmt(mca)} A")
        max_dev = int(mocp) if float(mocp).is_integer() else mocp
        # No breaker or fuse is made at a marking like 47 A: the answer names the largest standard rating at or
        # under it (240.6(A), this edition's list), with the marking beside it. The device check still holds to
        # the marking itself, and the ground and terminal column still read from it.
        mocp_std, std_kind = tables.prev_standard_ocpd(mocp, fuses=fuses), ""
        breaker_only = marking in ("breaker only", "HACR breaker only")
        if mocp_std is None and dtype in (None, "fuse") and not breaker_only:
            mocp_std, std_kind = tables.prev_standard_ocpd(mocp, fuses=True), " fuse"
        if mocp_std is None and breaker_only:
            r.check("Standard breaker rating", False, "No standard breaker at or below this marking in the selected "
                    "table. Verify the device and edition. A fuse rating cannot substitute.", state="hold")
            pics.append(("marginal", "standard breaker rating unresolved"))
        if mocp_std is not None and abs(mocp_std - mocp) > 1e-9:
            mocp_shown = mocp_std
            mocp_note = (f" (the plate marks {fmt(mocp)} A; {fmt(mocp_std)} A is the largest standard{std_kind} size "
                         "at or under it)")
            r.step("Breaker or fuse, most it may be", "the marked MOCP, rounded DOWN to a standard size: there is "
                   "no breaker or fuse at the marking, and no next size up over it (believed to match 110.3(B), "
                   "440.4(B) and 240.6(A))", f"MOCP {fmt(mocp)} A", f"{fmt(mocp_std)} A maximum")
        else:
            mocp_shown, mocp_note = mocp, ""
            r.step("Breaker or fuse, most it may be", "the marked MOCP. A lower maker's marking governs; there is "
                   "no next size up over it (believed to match 110.3(B) and 440.4(B))", f"MOCP {fmt(mocp)} A",
                   f"{fmt(mocp)} A maximum")
        ws_max = max_dev
    else:
        i = comp[0]
        r.step("Compressor current", "the greater of the rated-load current and the branch-circuit selection "
               "current (believed to match 440.4(C), 440.6(A) and 440.32)",
               f"RLA {fmt(rla[0])} A" + (f", BCSC {fmt(bcsc[0])} A" if bcsc else ", no BCSC given"), f"{fmt(i)} A")
        if fans:
            r.step("Fan and blower motors", "their marked amps (believed to match 440.6(B))",
                   " + ".join(fmt(f) for f in fans) + " A", f"{fmt(sum(fans))} A")
        hi = max([i] + fans)
        need_amps = hi * _pct("compressor wire") / 100 + (i + sum(fans) - hi)
        if fans:
            which = "a fan" if hi > i else "the compressor"
            r.step("Wire must carry", "125 percent of the highest-rated motor or compressor, which may be a fan, plus "
                   "all the others (believed to match 440.33)",
                   f"1.25 x {fmt(hi)} + {fmt(i + sum(fans) - hi)}", f"{_min(need_amps)} A ({which} is highest)")
        else:
            r.step("Wire must carry", "125 percent of the compressor current (believed to match 440.32)",
                   f"1.25 x {fmt(i)}", f"{_min(need_amps)} A")
        running = i + sum(fans)
        floor = _pct("branch device floor, amps")
        if fans and max(fans) > i:
            b2 = True
            max_dev = ws_max = None
            r.step("Breaker or fuse", "a fan larger than the compressor is 440.22(B)(2), not worked here",
                   f"fan {fmt(max(fans))} A over compressor {fmt(i)} A", "use the maker's marking")
        else:
            p, wp = _pct("branch device"), _pct("branch device, will not start")
            raw = i * p / 100 + sum(fans)
            sec = "440.22(B)(1)" if fans else "440.22(A)"
            # 2023 numbers 440.22(A)'s exceptions: No. 1 next standard size up where 175 percent is not a standard
            # size, No. 2 up to 225 percent where the unit will not start, No. 3 the 15 A minimum. 2017 has only
            # the 15 A exception, with the 225 percent in the main text, and no next size up.
            floor_rule = "440.22(A) Exception No. 3" if ed23 else "the 440.22(A) Exception"
            sub = f"{p / 100:.2f} x {fmt(i)}" + (f" + {fmt(sum(fans))}" if fans else "")
            low = raw < floor
            if ed23 and not fans:
                max_dev = max(tables.up_to_standard_ocpd(raw, fuses=up_fuses), floor)
                if dtype is None and tables.up_to_standard_ocpd(raw) > max_dev:
                    brk_note = tables.up_to_standard_ocpd(raw)
                how_round, also = "up to the next standard size", " 440.22(A) Exception No. 1,"
            else:
                max_dev = max(tables.prev_standard_ocpd(raw, fuses=fuses) or 0, floor)
                how_round, also = "rounded DOWN to a standard size", ""
            r.step("Breaker or fuse, most it may be", f"{p:g} percent of the compressor current"
                   + (" plus the fans" if fans else "") + f", {how_round}; the total is not "
                   f"required under {fmt(floor)} A (believed to match {sec},{also} and {floor_rule})",
                   f"{sub} = {fmt(raw)} A" + (f"; under {fmt(floor)} A, so {fmt(floor)} A" if low else ""),
                   f"{fmt(max_dev)} A fuse or {fmt(brk_note)} A breaker maximum" if brk_note else
                   f"{fmt(max_dev)} A maximum")
            if ed23 and fans:
                # 440.22(B)(1) adds the fans to "the value specified in 440.22(A)", and Exception No. 1 sits in
                # 440.22(A): read that way, the compressor's 175 percent goes up a size, the fans are added, and the
                # total rounds down. One list both ways: the device kind's, or with none said the fuse list, and the
                # breaker list named too where the two part (a 601 A fuse, no 601 A breaker).
                def band(fl):
                    up_ = tables.up_to_standard_ocpd(i * p / 100, fuses=fl)
                    return up_, max(tables.prev_standard_ocpd(up_ + sum(fans), fuses=fl) or 0, floor)
                comp_up, part = band(up_fuses)
                b1_each = {"fuse" if up_fuses else "breaker": (comp_up, part)}
                if dtype is None and band(False)[1] != part:
                    b1_each["breaker"] = band(False)
                b1_each = {k: v for k, v in b1_each.items() if v[1] > max_dev}
                if b1_each:
                    b1_alt = max(v[1] for v in b1_each.values())
                    if len(b1_each) > 1 or (dtype is None and "breaker" in b1_each):
                        b1_txt = " or ".join(f"{fmt(v[1])} A {k}" for k, v in b1_each.items())
                    else:
                        b1_txt = f"{fmt(b1_alt)} A"
                    r.step("Exception No. 1 read into 440.22(B)(1)", "Exception No. 1 sits in 440.22(A), and "
                           "440.22(B)(1) adds the fans to the value 440.22(A) gives. Read that way, the compressor's "
                           "175 percent goes up to the next standard size before the fans are added, then the total "
                           "rounds down. Whether 440.22(B)(1) carries the exception is not settled here, so a device "
                           "up to that is MARGINAL",
                           "; ".join((f"{k}: " if len(b1_each) > 1 else "") + f"{fmt(i * p / 100)} A up to "
                                     f"{fmt(v[0])} A, + {fmt(sum(fans))} = {fmt(v[0] + sum(fans))} A, down to "
                                     f"{fmt(v[1])} A" for k, v in b1_each.items()), b1_txt)
            ws_raw = i * wp / 100 + sum(fans)
            ws_max = max(tables.prev_standard_ocpd(ws_raw, fuses=fuses) or 0, max_dev)
            r.step("Only where the unit will not start", f"up to {wp:g} percent of the compressor current"
                   + (" plus the fans" if fans else "") + ", rounded down (believed to match "
                   + ws_cite + ")",
                   f"{wp / 100:.2f} x {fmt(i)}" + (f" + {fmt(sum(fans))}" if fans else "")
                   + f" = {fmt(i * wp / 100 + sum(fans))} A", f"{fmt(ws_max)} A")

    # ---- the wire
    circuit = dev or max_dev or tables.next_standard_ocpd(need_amps)
    sun_adder = 0.0
    fa = fb = 1.0
    amb = None
    if derate:
        r.use_table("insulation_temperature_column")
        r.use_table("insulation_wet_column")
        amb = amb_in if amb_in is not None else 30.0
        if sun:
            roof_t = tables.TABLES["rooftop_sun_adder"]["values"]
            r.use_table("rooftop_sun_adder")
            if height < roof_t["under_in"] and not ins["xhhw2"]:
                sun_adder = float(roof_t["adder_c"])
        fa = tables.ambient_correction(amb + sun_adder, float(ins_col[:2]))
        if fa <= 0:
            raise ValueError(f"{fmt(amb + sun_adder)} C is at or over the {ins_col} insulation's limit. No ampacity "
                             "is left. Ask for the real temperature, or a hotter-rated wire.")
        if ccc and ccc > 3:
            r.use_table("bundling_adjustment")
            fb = tables.bundling_factor(ccc)
        r.step("Derating", "the insulation's column, corrected for the air (and the rooftop sun adder: 33 C "
               f"under {_roof_line()} in above the roof, XHHW-2 exempt) and for bundling, then held to the terminal column "
               "(believed to match 310.15(B)(2)(a), 310.15(B)(3)(a) and 310.15(B)(3)(c))",
               f"{ins_col} column; {fmt(amb)} C" + (f" + {fmt(sun_adder)} C sun" if sun_adder else "")
               + (" (worked at 10 C, the correction table's coldest row)"
                  if amb + sun_adder < tables.AMBIENT_COLDEST_C else "")
               + f": x {fa:.3f}; " + (f"{ccc} wires: x {fb:.2f}" if fb != 1 else "3 or fewer wires: x 1.00"),
               f"x {fa * fb:.3f}")

    def usable(size, sets=1, term=None):
        """(ampacity, column): the terminal column (`term` to try another), held to NM or UF cable's 60 C and, with
        no derating, to the insulation's own column; derated, the insulation's column corrected, held to those."""
        col = _cooler(term or term_col(circuit, marked, only60, size), cable_col)
        if not derate:
            col = _cooler(col, ins_col)
        cap = tables.ampacity(material, size, col)
        if derate:
            return min(tables.ampacity(material, size, ins_col) * fa * fb, cap) * sets, col
        return cap * sets, col

    def pick():
        t = tables.TABLES["ampacity_" + material]["values"]
        for z in tables.SIZES[: tables.size_index("600") + 1]:
            if z in t and usable(z)[0] >= need_amps - 1e-9:
                return 1, z
        for n in range(2, 13):
            for z in tables.SIZES[tables.size_index(tables.PARALLEL_MIN_SIZE): tables.size_index("600") + 1]:
                if z in t and usable(z, n)[0] >= need_amps - 1e-9:
                    return n, z
        raise ValueError(f"{fmt(need_amps)} A is more than 12 parallel sets carry here. Ask the user to check the plate.")

    sets, wire = pick()
    wire_amp, temp = usable(wire, sets)
    wtxt = wire_text(sets, wire, mat)
    held = []           # what holds the wire below its terminal column, said wherever the column is
    if cable_col:
        held.append("NM and UF cable are held to 60 C whatever the lugs say (believed to match 334.80 and 340.80)")
    if ins_col and not derate and int(ins_col[:2]) < int(_cooler(term_col(circuit, marked, only60, wire),
                                                                     cable_col)[:2]):
        held.append(f"the {ins_col} insulation holds the wire to its own column (believed to match Table "
                    "310.15(B)(16))")
    basis = (f"Derated: {ins_col} insulation at {fmt(amb + sun_adder)} C" + (f" with {ccc} wires" if fb != 1 else "")
             + ", held to the terminal column" if derate else BASIS) + "".join(f". {h[0].upper()}{h[1:]}" for h in held)
    r.step("Terminal column", "the wire is held to the coolest end it lands on: 60 C on a circuit of 100 A or less, "
           "or on #1 and smaller, unless every lug is marked 75 C (believed to match 110.14(C)(1))"
           + "".join(f"; {h}" for h in held),
           f"{fmt(circuit)} A circuit, lugs " + ("marked 75 C" if marked else "marked 60 C only" if only60 else
                                                 "not marked 75 C" if marked is False else "marking not said"),
           f"{temp} column")
    r.step("Smallest wire that does it", f"first size at or above {_min(need_amps)} A. {basis}",
           f"{wtxt} carries {fmt(wire_amp)} A", wtxt)
    r.step("Small-wire limits", "Article 440 Parts III and VI protect this wire, so the 15, 20 and 30 A limits of "
           "240.4(D) and the next-size-up rule of 240.4(B) do not apply (believed to match 240.4(G))",
           f"{sz(wire)} {mat}", "not applied")
    if gsize is None:
        local_codes.uses(size=wire, material=material, volts=volts, use="branch", picked=True,
                         where="the unit's circuit", answer_key="branch wire", circuit="power",
                         location=loc if loc != "indoors" else None)
    elif (gsets, str(gsize)) == (sets, str(wire)):      # the user's wire is the one the answer line names
        local_codes.uses(size=wire, material=material, volts=volts, use="branch", where="the unit's circuit",
                         answer_key="branch wire", circuit="power")
    par_sets = gsets if gsize is not None else sets      # the sets the ground runs with: the user's wire, else the pick
    if sets > 1 or par_sets > 1:
        r.use_table("parallel_min_size")
        r.warn("Parallel sets: each set in its own raceway with its own full set of phases, all the same material, "
               "size, length, and insulation (believed to match 310.10(H)), and a full-size ground in each raceway "
               "(250.122(F)).")

    # ---- the device the user has
    if dev is not None:
        name = f"{fmt(dev)} A {dtype}"
        if has_mca:
            if marking is None:
                r.check(f"{name} against the plate's kind", True, "MARGINAL. Read the plate: does it say max fuse, or "
                        "max fuse or HACR breaker? A breaker on a fuse-only plate is not allowed (110.3(B)).")
                reasons.append("Read the plate for the device kind")
                pics.append(("marginal", "read the plate: fuse or breaker"))
            elif marking == "fuse only" and dtype != "fuse":
                r.check(f"{name} against the plate's kind", False, "The plate says max fuse: fuse only. A breaker "
                        "is not allowed on it (believed to match 110.3(B) and 440.4(B)). Use fuses.")
                pics.append(("fail", f"{fmt(dev)} A {dtype} on a fuse-only plate"))
            elif marking in ("breaker only", "HACR breaker only") and dtype == "fuse":
                r.check(f"{name} against the plate's kind", False, "The plate names a breaker only. A fuse departs "
                        "from the maker's marking and instructions (believed to match 110.3(B) and 440.4(B)). Use a "
                        "breaker.")
                pics.append(("fail", f"{fmt(dev)} A fuse on a breaker-only plate"))
            elif marking in ("fuse or HACR breaker", "HACR breaker only") and dtype == "breaker":
                r.check(f"{name} against the plate's kind", True, f"MARGINAL. The plate says {marking}. "
                        "Read the breaker for the HACR marking.")
                reasons.append("Read the breaker for the HACR marking")
                pics.append(("marginal", f"{fmt(dev)} A breaker: read for HACR"))
            else:
                r.check(f"{name} against the plate's kind", True, f"The plate allows it: {marking}.")
            low = mca / 1.25
            if dev > mocp + 1e-9:
                r.check(f"{name} against {fmt(mocp)} A MOCP", False, f"Over the marked {fmt(mocp)} A maximum. There "
                        "is no next size up over a maker's marking (believed to match 110.3(B) and 440.4(B)).")
                pics.append(("fail", f"{fmt(dev)} A over the {fmt(mocp)} A MOCP"))
            elif dev < low - 1e-9:
                r.check(f"{name} against {fmt(mocp)} A MOCP", False, f"Under {fmt(low)} A, the most the unit can draw "
                        f"running (MCA {fmt(mca)} / 1.25). It will not carry the unit.")
                pics.append(("fail", f"{fmt(dev)} A will not carry the unit"))
            elif dev < mca - 1e-9:
                r.check(f"{name} against {fmt(mocp)} A MOCP", True, f"MARGINAL. Under the {fmt(mca)} A MCA. It may "
                        "trip when the unit starts. Check the maker's minimum.")
                reasons.append("Under the MCA; check the maker's minimum")
                pics.append(("marginal", f"{fmt(dev)} A, under the MCA"))
            else:
                r.check(f"{name} against {fmt(mocp)} A MOCP", True, f"From the {fmt(mca)} A MCA up to the "
                        f"{fmt(mocp)} A maximum.")
                pics.append(("pass", f"{fmt(dev)} A {dtype}"))
        elif b2:
            r.check(f"{name}, 440.22(B)(2)", True, "MARGINAL. A fan is the largest load, so the device is sized by "
                    "440.22(B)(2), which is not worked here. Use the maker's marked maximum.")
            reasons.append("440.22(B)(2) is not worked here")
            pics.append(("marginal", f"{fmt(dev)} A: 440.22(B)(2), use the marking"))
        else:
            cname = f"{name} against the branch maximum"   # one name on both editions, so held runs pair it
            if dev < running - 1e-9:
                r.check(cname, False, f"Under the {fmt(running)} A running current. It will not carry the unit "
                        f"(the maximum is {fmt(max_dev)} A).")
                pics.append(("fail", f"{fmt(dev)} A will not carry the unit"))
            elif dev <= max_dev + 1e-9:
                r.check(cname, True, f"From the {fmt(running)} A running current up to the {fmt(max_dev)} A "
                        "maximum.")
                pics.append(("pass", f"{fmt(dev)} A {dtype}"))
            elif b1_alt is not None and dev <= b1_alt + 1e-9:
                also_ws = dev <= ws_max + 1e-9
                r.check(cname, True, f"MARGINAL. Over the {fmt(max_dev)} A maximum and at or under {fmt(b1_alt)} A, "
                        "which holds only where 440.22(A) Exception No. 1's next standard size up is read into the "
                        "440.22(B)(1) total" + (f", or where the unit will not start on the smaller device ({ws_cite})"
                                                if also_ws else "") + f". Ask the inspector, or use {fmt(max_dev)} A.")
                reasons.append("Holds only if Exception No. 1 is read into 440.22(B)(1)"
                               + (", or where the unit will not start" if also_ws else ""))
                pics.append(("marginal", f"{fmt(dev)} A, over {fmt(max_dev)} A max"))
            elif dev <= ws_max + 1e-9:
                r.check(cname, True, f"MARGINAL. Over the {fmt(max_dev)} A maximum and at or under {fmt(ws_max)} A. "
                        f"Allowed only where the unit will not start on the smaller device (believed to match "
                        f"{ws_cite}).")
                reasons.append("Allowed only where the unit will not start on the maximum")
                pics.append(("marginal", f"{fmt(dev)} A, over {fmt(max_dev)} A max"))
            else:
                over = [f"the {fmt(max_dev)} A maximum"]
                if b1_alt is not None:
                    over.append(f"the {fmt(b1_alt)} A that holds only if 440.22(A) Exception No. 1 is read into "
                                "440.22(B)(1)")
                if ws_max > max_dev:
                    over.append(f"the {fmt(ws_max)} A allowed only where the unit will not start (believed to match "
                                f"{ws_cite})")
                    tail = ""
                else:
                    tail = (f" Where the unit will not start, {_pct('branch device, will not start'):g} percent still "
                            f"gives no more than {fmt(max_dev)} A (believed to match {ws_cite}).")
                said = " and ".join(over) if len(over) < 3 else ", ".join(over[:-1]) + ", and " + over[-1]
                r.check(cname, False, f"Over {said}.{tail} Too big for this compressor.")
                pics.append(("fail", f"{fmt(dev)} A, over {fmt(max_dev)} A max"))

    # ---- the wire the user has
    amp_ok = None
    if gsize is not None:
        if not sets_given:
            r.step("Parallel sets of your wire", "not given", "taken as 1", "1 set")
        ga, gtemp = usable(gsize, gsets)
        gtxt = wire_text(gsets, gsize, mat)
        par_ok = gsets == 1 or tables.size_index(gsize) >= tables.size_index(tables.PARALLEL_MIN_SIZE)
        # one name on both editions (the rooftop line moves the derated ampacity), so a held run pairs the two
        cname = f"{gtxt} at {gtemp} against {_min(need_amps)} A needed"
        amp_ok = ga >= need_amps - 1e-9
        tail = f" {basis}."
        said = f"Carries {fmt(ga)} A. "
        if not par_ok:
            r.use_table("parallel_min_size")
            r.check(cname, False, f"{sz(gsize)} cannot run in parallel. Parallel is 1/0 and larger (believed to "
                    "match 310.10(H)).")
            pics.append(("fail", f"{gtxt}, not allowed in parallel"))
        elif amp_ok and loc == "rooftop" and sun is None:
            r.check(cname, True, "MARGINAL. " + said + "Is the pipe in the sun on the roof, and how high off it? Under "
                    f"{_roof_line()} in the wire takes 33 C more (believed to match 310.15(B)(3)(c)). Say rooftop_in_sun." + tail)
            reasons.append("Say whether the pipe is in the sun on the roof")
            pics.append(("marginal", f"{gtxt}: in the sun on the roof?"))
        elif amp_ok:
            r.check(cname, True, said + ("Big enough, with no second 125 percent (believed to match 440.35)."
                                         if has_mca else "Big enough (believed to match "
                                         + ("440.33)." if fans else "440.32).")) + tail)
            pics.append(("pass", gtxt))
        elif (gtemp == "60C" and not only60 and marked is None
              and usable(gsize, gsets, term="75C")[0] >= need_amps - 1e-9):
            r.check(cname, True, "MARGINAL. " + said + "Read the lugs: every lug marked 75 C? Not said, the wire is "
                    f"held to 60 C, {fmt(ga)} A, short of {_min(need_amps)} A. At 75 C it carries "
                    f"{fmt(usable(gsize, gsets, term='75C')[0])} A, enough (believed to match 110.14(C)(1)(a))."
                    + tail)
            reasons.append("Read the lugs: every lug marked 75 C?")
            pics.append(("marginal", f"{gtxt}, read the lugs"))
        else:
            r.check(cname, False, said + f"Too small. Use {wtxt} or bigger." + tail)
            pics.append(("fail", f"{gtxt}, needs {_min(need_amps)} A"))
            local_codes.uses(size=wire, material=material, volts=volts, use="branch", offer=True,
                             where="the wire to pull", answer_key="branch wire", circuit="power")
    elif loc == "rooftop" and sun is None:
        r.warn(f"On a roof: is the pipe in the sun, and how high off the roof? Under {_roof_line()} in the wire takes 33 C more "
               "(310.15(B)(3)(c)). Say rooftop_in_sun, and give the height, and I will derate it.")

    # ---- equipment ground
    b2_max = None
    if b2 and dev is None:      # a device the user gives sizes the ground itself
        big_fan = max(fans)
        pct_top = float(tables.lookup("motor_short_circuit_percent", "squirrel cage")[0])
        r.use_table("motor_short_circuit_percent")
        fan_dev = tables.up_to_standard_ocpd(big_fan * pct_top / 100, fuses=True)
        b2_max = tables.prev_standard_ocpd(fan_dev + (sum(fans) - big_fan) + i, fuses=True)
        r.step("Largest device the code could allow, for the ground", "440.22(B)(2) by way of 430.53(C)(4): the "
               f"largest fan at the largest Table 430.52 percent ({pct_top:g}, a non-time-delay fuse), next size up, "
               "plus the other fans and the compressor current, a ceiling, so rounded down. Used only to size the "
               "ground",
               f"{pct_top / 100:.2f} x {fmt(big_fan)} = {fmt(big_fan * pct_top / 100)}, up to {fmt(fan_dev)}; + "
               f"{fmt(sum(fans) - big_fan + i)} = {fmt(fan_dev + sum(fans) - big_fan + i)}, down to {fmt(b2_max)}",
               f"{fmt(b2_max)} A")
    g_dev = dev or max_dev or b2_max or circuit
    ground = equipment_ground(r, material, g_dev, sets, wire, gsets, gsize)
    g_top = g_row = None  # no device given: a MARGINAL device over the maximum may need a larger ground
    if dev is None and not has_mca and not b2 and max(ws_max, b1_alt or 0) > max_dev:
        big = tables.egc(material, max(ws_max, b1_alt or 0))
        if gsize is not None:                   # raised with a larger wire, as the ground above (250.122(B))
            c_need, c_have = tables.code_cmil(wire) * sets, tables.code_cmil(gsize) * gsets
            if c_have > c_need + 0.5:
                want = tables.code_cmil(big) * c_have / c_need
                big = next((z for z in tables.SIZES if tables.code_cmil(z) >= want - 0.5), tables.SIZES[-1])
        big = min(big, gsize if gsize is not None else wire, key=tables.code_cmil)
        if tables.code_cmil(big) > tables.code_cmil(ground) + 0.5:
            g_top = big
            # the larger ground starts past the Table 250.122 row the maximum reads, not at the maximum itself
            g_row = min(int(k) for k in tables.TABLES[f"egc_{material}"]["values"] if int(k) >= max_dev - 1e-9)
            r.step("Ground, if the device is over the maximum", "Table 250.122 from the top of the MARGINAL "
                   "band, for a device over the maximum, raised with a larger wire (250.122(B)) and not over the "
                   "phase wire (250.122(A))",
                   f"{fmt(max(ws_max, b1_alt or 0))} A device", f"{sz(big)} {'Cu' if material == 'cu' else 'Al'}")
    local_codes.uses(size=ground, material=material, use="egc", picked=True, where="the equipment ground",
                     answer_key="ground", circuit="power")

    # ---- disconnect (440.12)
    d_pct = _pct("disconnect")
    hp_need = hp_low = hp_note = None
    floor_key = low_floor = None   # the horsepower with the estimated fans at their running amps, the least it could be
    d_need = d_low = None
    lra_est = inside = False
    est_fans = []                  # fans whose locked-rotor current was estimated from their amps
    fan_note = named = ""
    if disc is not None:
        d_fla, d_lra = disc
        ft, fc = _flc_col(volts, phase)
        lt, lc = _lrc_col(volts, phase)
        r.use_table(ft)
        r.use_table(lt)
        r.step("The maker's disconnect figures", "the maker's published disconnect full-load and locked-rotor amps "
               "for this row are the unit's figures for 440.12, used in place of the sum worked from the compressor, "
               "the fans and any heater (believed to match 110.3(B) and 440.12)",
               f"FLA {fmt(d_fla)} A, LRA {fmt(d_lra)} A", "the maker's figures used")
        if disc_held:
            d_need = d_pct / 100 * d_fla
            r.step("Disconnect amps", f"the maker's FLA is under 115 percent of the least the unit's summed current "
                   "can be (from the MCA, or from the compressor and fan amps given), so it reads as the summed "
                   f"current, not a disconnect size: {d_pct:g} percent of it (believed to match 440.12(A)(1) and "
                   "(B)(2))", f"{d_pct / 100:.2f} x {fmt(d_fla)}", f"{_min(d_need, 1)} A")
        else:
            d_need = d_fla
            r.step("Disconnect amps", f"at least the maker's FLA as printed. A maker's disconnect FLA already holds "
                   f"the {d_pct:g} percent of 440.12(A)(1) and (B)(2): it is the switch's least ampere rating, so "
                   f"{d_pct:g} percent is not taken again (believed to match 110.3(B) and 440.12)",
                   f"FLA {fmt(d_fla)} A", f"{_min(d_need, 1)} A")
        by_flc = _equivalent_hp(ft, fc, d_fla)
        by_lrc = _equivalent_hp(lt, lc, d_lra)
        r.step("Horsepower from the current", "the motor-table row at or above the maker's FLA, the next higher when "
               "between (believed to match 440.12(A)(2), 440.12(B)(1) and Table 430.250 or 430.248)"
               + ("" if disc_held else "; the FLA holds the 115 percent, so this reads at or above the row the bare "
                  "sum would"), f"{fmt(d_fla)} A",
               f"{hp_shown(by_flc[0])} hp ({fmt(by_flc[1])} A row)" if by_flc else "past the table")
        r.step("Horsepower from the locked-rotor current", "the locked-rotor row at or above the maker's LRA "
               "(believed to match 440.12(A)(2), 440.12(B)(1) and Table 430.251)", f"{fmt(d_lra)} A",
               f"{hp_shown(by_lrc[0])} hp ({fmt(by_lrc[1])} A row)" if by_lrc else
               ("no 200 V column in Table 430.251(A)" if lc is None else "past the table"))
        if by_flc and by_lrc:
            hp_need = max(float(by_flc[0]), float(by_lrc[0]))
            hp_key = by_flc[0] if float(by_flc[0]) >= float(by_lrc[0]) else by_lrc[0]
            r.step("Disconnect horsepower, at least", "the larger of the two (believed to match 440.12(A)(2))",
                   f"{hp_shown(by_flc[0])} hp and {hp_shown(by_lrc[0])} hp", f"{hp_shown(hp_key)} hp")
        else:
            hp_note = "not found in the tables: read the maker's literature for the disconnect"
        disc_txt = (f"at least {_min(d_need, 1)} A, and "
                    + (f"{hp_shown(hp_key)} hp" if hp_need else "horsepower from the maker")
                    + f", from the maker's disconnect figures (FLA {fmt(d_fla)} A, LRA {fmt(d_lra)} A)")
    elif comp:
        motors = sum(comp) + sum(fans)
        comp_need = motors * d_pct / 100
        r.step("Disconnect amps from the motors", f"{d_pct:g} percent of the compressor current, or of the sum of "
               "every motor in the unit (believed to match 440.12(A)(1) and (B)(2))",
               f"{d_pct / 100:.2f} x {fmt(motors)}", f"{_min(comp_need, 1)} A")
        d_need = comp_need
        extra_hi = extra_lo = 0.0
        if has_mca:
            hi = max(comp + fans)
            est = hi * _pct("compressor wire") / 100 + (motors - hi)
            motor_sub = f"1.25 x {fmt(hi)} + {fmt(motors - hi)} = {fmt(est)} A"
            if heater is not None:
                r.step("Heater", "its marked amps. A resistance load: the disconnect counts it with every motor, the "
                       "sum of all currents (believed to match 440.12(B)), taken as running with them all at once, "
                       "the most it could be. Where the heat and the compressor never run together the maker's own "
                       "disconnect figure can be lower", f"heater {fmt(heater)} A",
                       f"{fmt(heater)} A")
                accounted = est + _pct("compressor wire") / 100 * heater
                rest = round(mca - accounted, 6)
                r.step("The MCA against the motors and the heater", "the motors give 125 percent of the largest plus "
                       "the rest, and the heater adds at most 125 percent of its amps. An MCA 1 A or more over that "
                       "holds another load besides; under 1 A is the maker rounding up",
                       f"MCA {fmt(mca)} A against 1.25 x {fmt(hi)} + {fmt(motors - hi)} + 1.25 x {fmt(heater)} = "
                       f"{fmt(accounted)} A",
                       "nothing else inside it" if rest < ROUNDING_AMPS - 1e-6 else f"{fmt(rest)} A more inside it")
            else:
                rest = round(mca - est, 6)
                if 1e-6 < rest < ROUNDING_AMPS - 1e-6:
                    r.step("The MCA against the motors", "the motors give an MCA of 125 percent of the largest plus "
                           "the rest. The marked MCA is over that by less than 1 A: the maker rounding the MCA up, to "
                           "the tenth or to the whole amp, not a heater or other load. A heater on the plate: give its "
                           "amps (heater_amps)", f"MCA {fmt(mca)} A against {motor_sub}",
                           f"{fmt(rest)} A over: the maker's rounding")
            if rest >= ROUNDING_AMPS - 1e-6:
                inside = True
                heat = heater or 0.0
                extra_hi, extra_lo = heat + rest, heat + rest / 1.25
                if heater is None:
                    d_low = max(comp_need, d_pct / 100 * mca / 1.25)
                    d_need = max(comp_need, d_pct / 100 * mca)
                    r.step("The MCA holds more than the motors", "the motors give an MCA of 125 percent of the "
                           "largest plus the rest; the marked MCA is larger by 1 A or more, more than the maker "
                           "rounds, so a heater or other load is inside it. The disconnect counts the sum of all "
                           "currents, resistance loads included (believed to match 440.12(B)). The unit draws from "
                           "MCA/1.25 up to the MCA",
                           f"MCA {fmt(mca)} A against {motor_sub}; "
                           f"{d_pct / 100:.2f} x {fmt(mca)} / 1.25 to {d_pct / 100:.2f} x {fmt(mca)}",
                           f"{_min(d_low, 1)} to {_min(d_need, 1)} A")
                else:
                    d_low = d_pct / 100 * max(motors + extra_lo, mca / 1.25)
                    d_need = d_pct / 100 * max(motors + extra_hi, mca)
                    r.step("Disconnect amps, the motors, the heater and the load besides", "the sum of all currents: "
                           "the motors, the heater, and the other load inside the MCA from its share / 1.25 to the "
                           "whole of its share, and never under the MCA's own range (believed to match 440.12(B))",
                           f"{d_pct / 100:.2f} x ({fmt(motors)} + {fmt(heater)} + {fmt(rest)} / 1.25 to "
                           f"{fmt(rest)})", f"{_min(d_low, 1)} to {_min(d_need, 1)} A")
            elif heater is not None:
                extra_hi = extra_lo = heater
                d_need = d_pct / 100 * (motors + heater)
                r.step("Disconnect amps, the motors and the heater", f"{d_pct:g} percent of the sum of all currents, "
                       "the heater included (believed to match 440.12(B)(2))",
                       f"{d_pct / 100:.2f} x ({fmt(motors)} + {fmt(heater)})", f"{_min(d_need, 1)} A")
        r.use_table("motor_flc_3ph" if phase == 3 else "motor_flc_1ph")
        r.use_table("motor_lrc_3ph" if phase == 3 else "motor_lrc_1ph")
        ft, fc = _flc_col(volts, phase)
        lt, lc = _lrc_col(volts, phase)
        lr = []
        for k, a in enumerate(rla):
            if lra:
                lr.append(lra[k])
            else:
                lr.append(a * _pct("locked rotor, times the rated-load current"))
                lra_est = True
        fan_words = []
        fan_lr_ok = True
        est_lr = est_run = 0.0
        one_ph = [k for k in range(len(fans)) if phase == 3 and fan_phase and fan_phase[k] == 1]
        one_read = scaled = None     # a single-phase fan read on the single-phase tables; the scale over 240 V
        for k, f in enumerate(fans):
            if fan_lra and fan_lra[k] is not None:
                lr.append(fan_lra[k])
                fan_words.append(f"fan {k + 1}: {fmt(fan_lra[k])} A marked")
                continue
            ftk, fck, ltk, lck, fac, ph_word = ft, fc, lt, lc, 1.0, ""
            if k in one_ph:
                fck, lck, fac = _single_phase_fan_cols(volts)
                ftk, ltk, ph_word = "motor_flc_1ph", "motor_lrc_1ph", "single-phase, "
                one_read = True
                if fac != 1.0:
                    scaled = fac
            if fan_hp and fan_hp[k] is not None:
                hp_k, how = fan_hp[k], "given"
            else:
                row = _equivalent_hp(ftk, fck, f, fac)
                hp_k, how = (float(row[0]), f"estimated from its {fmt(f)} A") if row else (None, "")
                est_fans.append(k)
            got = _lrc_row(ltk, lck, hp_k, fac) if hp_k is not None else None
            if got is None:
                fan_lr_ok = False
                continue
            lr.append(float(got[1]))
            if k in est_fans:
                est_lr += float(got[1])
                est_run += f
            fan_words.append(f"fan {k + 1}: {ph_word}{hp_shown(got[0])} hp ({how}), {fmt(got[1])} A")
        if one_ph:
            if one_read:
                r.use_table("motor_flc_1ph")
                r.use_table("motor_lrc_1ph")
            r.step("Single-phase fans in a three-phase unit", "a single-phase fan is connected line to line, so it is "
                   "read on the single-phase tables (Tables 430.248 and 430.251(A)) at the unit's line-to-line "
                   "voltage"
                   + (f". Those tables print no column over 240 V: the 230 V column is read at 230/"
                      f"{fmt(round(230 / scaled))} of its current, the same horsepower drawing that much less at the "
                      "higher voltage (inferred, not printed in the tables)" if scaled else "")
                   + ". Its running and locked-rotor current are added to the three-phase sums at full value, as if "
                   "every single-phase fan sat on the same two lines: the most any one line could carry. 440.12(B)(1) "
                   "sums all currents as one motor and does not say how a load on two of the three lines adds; this "
                   "is the conservative reading (believed to match 440.12(B)(1))",
                   f"{_fans_named(one_ph)} single-phase at {fmt(volts)} V", "added at full value")
        if fans:
            r.step("Fan locked-rotor current", "Table 430.251 by the fan's horsepower; a shaded-pole or "
                   "permanent split-capacitor fan marked with its locked-rotor current uses the marked figure "
                   "(believed to match 440.12(B)(1)(b)). A fan whose plate gives neither is estimated: the smallest "
                   "row whose full-load current is at or above the fan's amps; under the locked-rotor table's first "
                   "row, that first row", "; ".join(fan_words) or "not found in the table",
                   f"{fmt(sum(lr) - sum(lr[:len(rla)]))} A" if fan_lr_ok else "not found")
        named = "every fan" if len(fans) > 2 and len(est_fans) == len(fans) else _fans_named(est_fans)
        lrc_motors = sum(lr)
        by_flc = _equivalent_hp(ft, fc, motors + extra_hi)
        by_lrc = _equivalent_hp(lt, lc, lrc_motors + extra_hi) if fan_lr_ok else None
        load_word = "the heater counted at its marked amps" if heater is not None and not inside else \
            "the load inside the MCA counted at its heavy end"
        r.step("Horsepower from the current", "the motor-table row at or above the summed current, the next higher "
               "when between (believed to match 440.12(A)(2), 440.12(B)(1)(a) and Table 430.250 or 430.248)"
               + (f"; {load_word}" if extra_hi else ""),
               f"{fmt(motors + extra_hi)} A",
               f"{hp_shown(by_flc[0])} hp ({fmt(by_flc[1])} A row)" if by_flc else "past the table")
        r.step("Horsepower from the locked-rotor current", "the locked-rotor row at or above the summed locked-rotor "
               "current (believed to match 440.12(A)(2), 440.12(B)(1)(b) and Table 430.251)"
               + ("; a compressor with no LRA given as 6 times its RLA (440.12(C))" if lra_est else "")
               + ("; the load inside the MCA added at its running amps, heavy end" if inside else
                  "; the heater added at its running amps" if heater is not None else ""),
               f"{fmt(lrc_motors + extra_hi)} A" if fan_lr_ok else "a fan's row not found",
               f"{hp_shown(by_lrc[0])} hp ({fmt(by_lrc[1])} A row)" if by_lrc else
               ("no 200 V column in Table 430.251(A)" if lc is None else "past the table"))
        if by_flc and by_lrc:
            hp_need = max(float(by_flc[0]), float(by_lrc[0]))
            hp_key = by_flc[0] if float(by_flc[0]) >= float(by_lrc[0]) else by_lrc[0]
            r.step("Disconnect horsepower, at least", "the larger of the two (believed to match 440.12(A)(2))",
                   f"{hp_shown(by_flc[0])} hp and {hp_shown(by_lrc[0])} hp", f"{hp_shown(hp_key)} hp")
            if est_fans:
                # The least the horsepower could be: the estimated fans' locked-rotor current is at least their
                # running amps. A switch between that and the estimate waits on the fan's plate.
                lrc_floor = lrc_motors - est_lr + est_run + extra_hi
                fl = _equivalent_hp(lt, lc, lrc_floor)
                if fl:
                    floor_key = by_flc[0] if float(by_flc[0]) >= float(fl[0]) else fl[0]
                    if float(floor_key) < hp_need - 1e-9:
                        r.step("Horsepower with the estimated fans at their running amps", f"{named}'s locked-rotor "
                               "current counted at the running amps instead of the estimate: the least the "
                               "horsepower could be. A switch from this up to the estimate is MARGINAL until the "
                               "fan's plate is read",
                               f"{fmt(lrc_floor)} A: {hp_shown(fl[0])} hp ({fmt(fl[1])} A row); with "
                               f"{hp_shown(by_flc[0])} hp from the current", f"{hp_shown(floor_key)} hp")
        else:
            hp_note = "not found in the tables: read the maker's literature for the disconnect"
        if inside:
            lo_f = _equivalent_hp(ft, fc, motors + extra_lo)
            lo_l = _equivalent_hp(lt, lc, lrc_motors + extra_lo) if fan_lr_ok else None
            if lo_f and lo_l:
                hp_low = max(float(lo_f[0]), float(lo_l[0]))
                if est_fans:
                    lo_fl = _equivalent_hp(lt, lc, lrc_motors - est_lr + est_run + extra_lo)
                    if lo_fl:
                        low_floor = max(float(lo_f[0]), float(lo_fl[0]))
        hp_txt = (f"{hp_shown(hp_key)} hp" if hp_need else "horsepower from the maker")
        if hp_need and est_fans:
            fan_note = (f"; {named}'s locked-rotor current estimated from {_its(est_fans)} amps"
                        + (f" ({hp_shown(floor_key)} hp with {_it(est_fans)} at {_its(est_fans)} running amps)"
                           if floor_key is not None and float(floor_key) < hp_need - 1e-9 else "")
                        + f": read the fan horsepower or locked-rotor amps off {_its(est_fans)} "
                        + ("plate" if len(est_fans) == 1 else "plates"))
        if inside:
            disc_txt = (f"at least {_min(d_need, 1)} A for the high-end current comparison ({_min(d_low, 1)} A at the light end), and "
                        + hp_txt + " at the heavy end; the MCA holds a load besides the motors"
                        + (" and the heater" if heater is not None else "") + ", so read its amps" + fan_note)
        else:
            disc_txt = f"at least {_min(d_need, 1)} A, and " + hp_txt + fan_note
    else:
        d_need, d_low = 1.15 * mca, 1.15 * mca / 1.25
        r.step("Disconnect amps, at least", "no rated-load currents given: they sum to between MCA/1.25 and the MCA, "
               f"so {d_pct:g} percent of that runs from 1.15 x MCA/1.25 to 1.15 x MCA (believed to match 440.12)",
               f"1.15 x {fmt(mca)} / 1.25 to 1.15 x {fmt(mca)}", f"{_min(d_low, 1)} to {_min(d_need, 1)} A")
        r.step("Disconnect horsepower", "needs the rated-load and locked-rotor currents", "MCA only",
               "not checked: needs RLA and LRA")
        disc_txt = (f"at least {_min(d_need, 1)} A for the high-end current comparison ({_min(d_low, 1)} A at the light end); "
                    "horsepower not checked: needs RLA and LRA")
    hp_sure = hp_need is not None and not inside
    other = "the other load's" if heater is not None else "the heater or other load's"
    if d_amps is not None:
        dname = f"{fmt(d_amps)} A disconnect against {_min(d_need, 1)} A"
        hp_ok = d_hp is not None and hp_sure and d_hp >= hp_need - 1e-9
        if d_amps >= d_need - 1e-9:
            r.check(dname, True, "Enough amps" + (" for the maker's disconnect figure (believed to match 110.3(B) "
                                                  "and 440.12)." if disc is not None else
                                                  " (believed to match 440.12)."))
            pics.append(("pass", f"{fmt(d_amps)} A disconnect"))
        elif d_low is not None and d_amps >= d_low - 1e-9:
            if inside:
                r.check(dname, True, f"MARGINAL. The MCA holds a load besides the motors"
                        + (" and the heater" if heater is not None else "") + f", and the unit could need "
                        f"{_min(d_need, 1)} A; {fmt(d_amps)} A covers only the light end ({_min(d_low, 1)} A). Read "
                        f"{other} amps off the plate (440.12(B)).")
                reasons.append("Read the amps of the load inside the MCA")
            else:
                r.check(dname, True, f"MARGINAL. With only the MCA known, the rated-load currents could need up to "
                        f"{_min(d_need, 1)} A, and {fmt(d_amps)} A covers only the light end ({_min(d_low, 1)} A). "
                        "Read the compressor and fan amps off the plate.")
                reasons.append("Read the compressor and fan amps for the disconnect")
            pics.append(("marginal", f"{fmt(d_amps)} A disconnect: read the amps"))
        elif hp_ok:
            r.check(dname, True, f"MARGINAL. Short of {_min(d_need, 1)} A, and allowed only for a listed unfused "
                    "motor-circuit switch with a horsepower rating at least the equivalent (believed to match the "
                    "exceptions to 440.12(A)(1) and (B)(2)). Read the switch label.")
            reasons.append("Allowed only for a listed unfused motor-circuit switch")
            pics.append(("marginal", f"{fmt(d_amps)} A switch: listed unfused only"))
        else:
            r.check(dname, False, f"Short of {_min(d_need if d_low is None else d_low, 1)} A (believed to match "
                    "440.12" + ("(B), the sum of all currents, resistance loads included" if inside or heater
                                is not None else "") + ").")
            pics.append(("fail", f"{fmt(d_amps)} A disconnect, needs {_min(d_need, 1)} A"))
    est_said = (f"{named}'s locked-rotor current was estimated from {_its(est_fans)} amps (Table 430.251 by the "
                "horsepower row the amps fall in)")
    read_fan = ("Read the fan's horsepower, or its marked locked-rotor current, off its plate (440.12(B)(1)(b))."
                if len(est_fans) < 2 else "Read each fan's horsepower, or its marked locked-rotor current, off its "
                "plate (440.12(B)(1)(b)).")
    still = (f" That holds even with {named} at {_its(est_fans)} running amps." if est_fans else "")
    if d_hp is not None:
        hname = f"{fmt(d_hp, 3)} hp disconnect"
        if hp_need is None and not (inside and hp_low is not None and d_hp < hp_low - 1e-9):
            r.check(hname, True, "MARGINAL. " + ("Not checked: needs RLA and LRA." if not comp and disc is None
                                                 else f"The equivalent horsepower was {hp_note}."))
            reasons.append("Disconnect horsepower not checked")
        elif inside and hp_low is not None and d_hp < hp_low - 1e-9:
            if low_floor is not None and d_hp >= low_floor - 1e-9:
                r.check(f"{hname} against {fmt(hp_low, 3)} hp", True, f"MARGINAL. Under the {fmt(hp_low, 3)} hp at "
                        f"the light end of the load inside the MCA, but {est_said}. With {_it(est_fans)} at "
                        f"{_its(est_fans)} running amps the light end needs {fmt(low_floor, 3)} hp, which this switch "
                        f"meets. {read_fan} Then read {other} amps off the plate.")
                reasons.append("Read the fan horsepower or locked-rotor current")
                pics.append(("marginal", f"{fmt(d_hp, 3)} hp: read the fan plate"))
            else:
                r.check(f"{hname} against {fmt(hp_low, 3)} hp", False, "Under the equivalent horsepower even at the "
                        "light end of the load inside the MCA (believed to match 440.12(B))." + still)
                pics.append(("fail", f"{fmt(d_hp, 3)} hp disconnect, needs {fmt(hp_low, 3)} hp"))
        elif d_hp < hp_need - 1e-9 and not inside:
            if floor_key is not None and d_hp >= float(floor_key) - 1e-9:
                r.check(f"{hname} against {fmt(hp_need, 3)} hp", True, f"MARGINAL. Under the {fmt(hp_need, 3)} hp "
                        f"worked here, but {est_said}. With {_it(est_fans)} at {_its(est_fans)} running amps it needs "
                        f"{hp_shown(floor_key)} hp, which this switch meets. {read_fan}")
                reasons.append("Read the fan horsepower or locked-rotor current")
                pics.append(("marginal", f"{fmt(d_hp, 3)} hp: read the fan plate"))
            else:
                r.check(f"{hname} against {fmt(hp_need, 3)} hp", False, "Under the equivalent horsepower (believed to "
                        "match 440.12(A)(2) and (B))." + still)
                pics.append(("fail", f"{fmt(d_hp, 3)} hp disconnect, needs {fmt(hp_need, 3)} hp"))
        elif inside:
            r.check(f"{hname} against {fmt(hp_need, 3)} hp", True, "MARGINAL. The MCA holds a load besides the "
                    "motors" + (" and the heater" if heater is not None else "") + ", and the whole unit's "
                    "locked-rotor sum is not known (440.12(B): the sum of all currents, resistance loads included). "
                    f"Read {other} amps off the plate.")
            reasons.append("The whole unit's locked-rotor sum is not known")
        elif lra_est:
            r.check(f"{hname} against {fmt(hp_need, 3)} hp", True, "MARGINAL. The locked-rotor current was taken as "
                    "6 times the RLA, which 440.12(C) allows only for a small compressor not marked with one. Read "
                    "the LRA off the compressor plate.")
            reasons.append("Read the LRA off the compressor plate")
        elif est_fans:
            r.check(f"{hname} against {fmt(hp_need, 3)} hp", True, f"MARGINAL. Enough on the estimate, but "
                    f"{est_said}. {read_fan}")
            reasons.append("Read the fan horsepower or locked-rotor current")
        else:
            r.check(f"{hname} against {fmt(hp_need, 3)} hp", True, "Enough horsepower (believed to match "
                    "440.12(A)(2)).")
    elif d_amps is not None and hp_need is not None:
        r.warn(f"The disconnect also has to be rated at least {fmt(hp_need, 3)} hp" + (
            f" ({hp_shown(floor_key)} hp with {named} at {_its(est_fans)} running amps; {named}'s locked-rotor "
            "current was estimated from its amps)" if est_fans and floor_key is not None
            and float(floor_key) < hp_need - 1e-9 else "") + ". Read the switch label.")

    site_checks(r, inputs, "the unit's circuit", pics)

    # ---- reminders
    r.warn("Disconnect within sight of the unit and readily accessible (440.14).")
    r.warn("A 125 V receptacle within 25 ft of equipment on a roof, in an attic, or in a crawl space (210.63)"
           + ("; on a roof it is GFCI protected (210.8(B))." if loc == "rooftop" else
              ". A receptacle on a roof is GFCI protected (210.8(B))."))
    r.warn("The unit's short-circuit current rating"
           + (f" ({fmt(sccr)} A on the plate)" if sccr is not None else "")
           + " has to be at least the available fault current where it is installed (110.10 and 440.4(B)). Run "
           "fault-current to get that figure.")
    r.warn("Use the nameplate row for this job's voltage and the heat kit installed. A plate with a heat kit prints "
           "a row for each.")
    r.warn(NOT_FOR)

    fails = [c.name for c in r.checks if not c.passed]
    margs = [c.name for c in r.checks if c.state == "marginal"]
    answer = {}
    if fails:
        answer["FAILED"] = "; ".join(fails)
    if margs:
        answer["MARGINAL"] = "; ".join(margs) + ". " + " ".join(dict.fromkeys(reasons))
    fig_dev = None
    if has_mca:
        kind_txt = f", {marking}" if marking else ", read the plate for fuse or breaker"
        dev_txt = f"{fmt(mocp_shown)} A maximum{kind_txt}{mocp_note}"
        if mocp_note:      # the picture's line is short: the marking, without the sentence
            fig_dev = f"{fmt(mocp_shown)} A maximum{kind_txt} (plate marks {fmt(mocp)} A)"
    elif b2:
        dev_txt = "not worked: a fan is the largest load (440.22(B)(2)); use the maker's marking"
    else:
        if brk_note:      # no device kind given, and the fuse and breaker sizes part (175 percent just over 600 A)
            dev_txt = (f"{fmt(max_dev)} A fuse or {brk_note} A breaker maximum (240.6(A) has no {fmt(max_dev)} A "
                       "breaker)")
        else:
            dev_txt = f"{fmt(max_dev)} A maximum"
        if b1_alt is not None:
            dev_txt += (f"; up to {b1_txt} is MARGINAL, holding only if 440.22(A) Exception No. 1 is read into "
                        "440.22(B)(1)" + (" or where the unit will not start" if ws_max >= b1_alt else ""))
        if brk_note:
            if ws_max > max_dev:
                dev_txt += f"; a fuse up to {fmt(ws_max)} A only where the unit will not start"
            if ws_max > brk_note:
                dev_txt += f"; a breaker up to {fmt(ws_max)} A only where the unit will not start"
        elif b1_alt is not None and " or " in b1_txt:     # the fuse and breaker sizes part: each kind its own
            for word, v in b1_each.items():
                if ws_max > v[1]:
                    dev_txt += f"; a {word} up to {fmt(ws_max)} A only where the unit will not start"
        elif ws_max > max(max_dev, b1_alt or 0):
            dev_txt += f"; up to {fmt(ws_max)} A only where the unit will not start"
        top = max(ws_max, b1_alt or 0)
        fig_dev = ((f"{fmt(max_dev)} A fuse, {brk_note} A breaker maximum" if brk_note else f"{fmt(max_dev)} A maximum")
                   + (f"; MARGINAL up to {fmt(top)} A" if top > (brk_note or max_dev) else
                      f"; a fuse MARGINAL up to {fmt(top)} A" if top > max_dev else ""))
    each = " in each raceway" if par_sets > 1 else ""      # a full-size ground in every raceway (250.122(F))
    answer.update({
        "branch wire": f"{wtxt} at {temp} ({fmt(wire_amp)} A" + (" total" if sets > 1 else "")
                       + f", needs {_min(need_amps)} A). {basis}.",
        "breaker or fuse": dev_txt,
        "ground": f"{sz(ground)} {mat}{each}" + (f"; {sz(g_top)} {mat}{each} with a device over {fmt(g_row)} A"
                                                 if g_top is not None else ""),
        "disconnect": disc_txt,
        "wire sized from": (f"the marked MCA, {fmt(mca)} A" if has_mca else
                            f"{_min(need_amps)} A worked from the compressor"
                            + (" and fans (440.33)" if fans else " (440.32)")),
    })
    r.answer = answer
    if gsize is not None and amp_ok and (gsets, str(gsize)) != (sets, str(wire)):
        local_codes.table_value(r, "branch wire", "the smallest wire the unit needs",
                                f"the {wire_text(gsets, gsize, mat)} you gave is the wire checked")
    r.figure_svg = _figure(volts, phase, mca, need_amps, wtxt, temp, dev_txt if fig_dev is None else fig_dev,
                           sz(ground) + " " + mat, disc_txt, pics)
    return r


def _figure(volts, phase, mca, need_amps, wtxt, temp, dev_txt, ground, disc_txt, checks) -> str:
    c = svg.Canvas(900, 520, "Air conditioning circuit", f"{fmt(volts)} V, {'three' if phase == 3 else 'single'}-phase"
                   + (f", MCA {fmt(mca)} A" if mca is not None else ", worked from the compressor"))
    y = 200
    c.line(40, y, 130, y, svg.INK, 2)
    c.text(40, y - 12, "source", 11, svg.MUTED)
    c.rect(130, y - 22, 60, 44, svg.WHITE, svg.INK, 2, rx=4)
    c.text(160, y + 5, "OCPD", 12, svg.INK, "middle", "700")
    c.line(190, y, 430, y, svg.ACCENT, 4)
    c.text(310, y - 14, f"{wtxt} {temp}", 12.5, svg.ACCENT, "middle", "600")
    c.rect(430, y - 22, 60, 44, svg.WHITE, svg.INK, 2, rx=4)
    c.text(460, y + 5, "DISC", 12, svg.INK, "middle", "700")
    c.line(490, y, 600, y, svg.ACCENT, 4)
    c.rect(600, y - 50, 180, 100, svg.ACCENT_TINT, svg.ACCENT, 2.5, rx=6)
    c.text(690, y + 6, "Unit", 18, svg.INK, "middle", "700")
    rows = [("Breaker or fuse", dev_txt), ("Wire", f"{wtxt} at {temp}, needs {_min(need_amps)} A"),
            ("Ground", ground), ("Disconnect", disc_txt)]
    for k, (head, txt) in enumerate(rows):
        c.text(40, 300 + k * 26, f"{head}:", 13.5, svg.INK, "start", "700")
        c.text(190, 300 + k * 26, txt[:92], 13, svg.SECONDARY, "start")
    failed = any(state == "fail" for state, _ in checks)
    shown = [(s, t) for s, t in checks if not (failed and s == "pass")]
    for (vx, vy), (state, text) in zip([(40, 430), (470, 430), (40, 466), (470, 466)], shown):
        if state == "marginal":
            c.tag(vx, vy, "MARGINAL  " + text, svg.BG, svg.SECONDARY, svg.INK, 14, anchor="start")
        else:
            c.verdict(vx, vy, state == "pass", text)
    c.caption("One unit on its own circuit, sized from the nameplate. Not a feeder, a drive added in the field, or "
              "a cord-connected unit.")
    return c.render()
