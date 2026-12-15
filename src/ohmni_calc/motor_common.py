"""Motor helpers shared by motor-circuit, motor-feeder and hvac-equipment.

Lifted out of calc_motor_circuit.py unchanged, so motor-circuit reads and refuses exactly as it did. The name does not
start with calc_, so the package does not take it for a calculator.
"""
from __future__ import annotations

import math
import re

from . import chicago, tables
from .core import fmt, need, number_from_text, yes_no

CC_MAX_AMPS = 30
CC = "time-delay Class CC fuse"   # Table 430.52's note puts it in the non-time-delay column
MULTISPEED = ("A multispeed motor is not in this calculator. Each winding has its own current, its own overload, and "
              "a breaker held to the smallest winding, and this calculator takes one current. Tell the user.")
SPEED_TYPE = ("The motor type names a speed. A motor with more than one speed is not covered: each winding has its own "
              "current, its own overload, and a breaker held to the smallest winding. If this is a single-speed motor, "
              "leave the speed out of the type and give the rpm.")
VOLT_WORDS = (115, 120, 200, 208, 220, 230, 240, 380, 400, 415, 440, 460, 480, 550, 575, 600)
POLE_WORDS = ("pole changing", "consequent pole", "pole amplitude", "dahlander", "pam", "two winding", "2 winding")
# Words that mean an electronic drive. "Belt drive", "direct drive", "gear drive" are couplings and run.
DRIVE_WORDS = ("vfd", "vsd", "asd", "afd", "inverter", "variable frequency", "variable speed", "adjustable speed",
               "adjustable frequency", "on a drive", "drive fed", "fed by a drive", "fed from a drive",
               "frequency drive")
# "Drive" refuses unless it is plainly mechanical. These are couplings and run.
MECHANICAL_DRIVE = ("v belt drive", "belt drive", "direct drive", "chain drive", "gear drive", "drive end",
                    "drive side", "drive shaft", "drive belt", "drive pulley", "drive sheave")
INVERTER_DUTY = ("inverter duty", "inverter rated")
ACROSS_LINE = ("across the line", "direct on line", "dol", "atl", "line start", "line started", "full voltage",
               "fvnr", "fvr", "contactor", "starter")
DRIVE = ("A motor fed from a drive is not worked here. The wire to a drive is sized from the drive's rated input "
         "current (believed to match 430.122(A)), and the drive maker's instructions set its protection. Size it "
         "from the drive's nameplate. Tell the user.")


def _num(inputs, key, kind=float, default=None, volts=None, **limits):
    """need(), after refusing a slash. Two figures in one is a dual-voltage plate or a two-speed motor."""
    raw = inputs.get(key)
    if isinstance(raw, str) and "/" in raw:
        if key == "nameplate_fla":
            tail = (f" Give the amps for {fmt(volts)} V." if volts else " Give the amps for the voltage the user is running.")
        else:
            tail = " Give the one figure for this job."
        raise ValueError(f"Input '{key}' is {raw!r}, two figures in one. On a dual-voltage plate, like 6/3 amps, each "
                         "figure is for one of the voltages. On a two-speed motor, like 8/4, each figure is for one "
                         f"speed, and this calculator does not do two-speed motors.{tail} Ask the user.")
    return need(inputs, key, kind, default, **limits)


def _column(volts: float) -> str:
    """The table column. 200 and 208 read their own. 220 to 240 reads 230, 440 to 480 reads 460, 550 to 600 reads 575."""
    if volts == 200:
        return "200V"
    if volts == 208:
        return "208V"
    for lo, hi, col in ((220, 240, "230V"), (440, 480, "460V"), (550, 600, "575V")):
        if lo <= volts <= hi:
            return col
    raise ValueError(f"{fmt(volts)} V is not a voltage the motor table reads. It reads 200, 208, 220 to 240, "
                     "440 to 480, and 550 to 600, line to line. Ask the user to read the voltage off the nameplate.")


def _hp(inputs, key="hp", label="hp") -> float:
    """Horsepower however the user says it: 7.5, 7-1/2, 1/2, or 25 hp. `label` names the input in a message: a feeder row
    says which row."""
    raw = inputs.get(key)
    if isinstance(raw, str) and raw.strip():
        text = re.sub(r"(horsepower|horse|hp)\s*$", "", raw.strip().lower()).strip()
        for top, bottom in re.findall(r"(\d+(?:\.\d+)?)\s*/\s*(\d+(?:\.\d+)?)", text):
            if float(top) >= float(bottom):
                raise ValueError(f"Input '{label}' is {raw!r}. A fraction like that reads as a two-speed nameplate, "
                                 f"one horsepower for each speed. {MULTISPEED}")
        parsed = number_from_text(text)
        if parsed is None:
            raise ValueError(f"Input '{label}' is {raw!r}. Give the horsepower off the nameplate, like 25, 7.5, 7-1/2, "
                             "or 1/2. Ask the user.")
        return need({label: parsed}, label, float, positive=True)
    if label != key:
        return need({label: raw}, label, float, positive=True)
    return need(inputs, key, float, positive=True)


def _row(hp: float, volts: float, col: str, table: str = "motor_flc_3ph") -> str:
    rows = tables.TABLES[table]["values"]
    i = tables.TABLES[table]["columns"].index(col)
    here = [k for k, v in rows.items() if v[i] is not None]
    key = fmt(hp, 2)
    if key in rows and rows[key][i] is None:
        raise ValueError(f"The motor table has no full-load current for {key} hp at {fmt(volts)} V. It lists 250 hp "
                         "and up at 460 V and 575 V only. Ask the user to read the nameplate again.")
    if key not in here:
        raise ValueError(f"{fmt(hp, 3)} hp is not a row of the motor table at {fmt(volts)} V. The rows are "
                         f"{', '.join(here)} hp. Ask the user to read the horsepower off the nameplate.")
    return key


def _motor_type(v) -> tuple:
    """(row, design letter named in the words or None, whether it says energy efficient or premium)."""
    s = " ".join(re.sub(r"[^a-z0-9 ]", " ", str(v).lower()).split())
    words = s.split()
    # "Inverter duty" names what the motor can take, not how it is fed.
    t = f" {s} "
    if any(f" {w} " in t for w in INVERTER_DUTY):
        if not any(f" {w} " in t for w in ACROSS_LINE):
            raise ValueError(f"Input 'motor_type' is {v!r}. An inverter duty motor can run on a drive or across the "
                             "line. Ask the user: is it fed from a drive, or started across the line? If it is started "
                             "across the line, give the type with \"across the line\". " + DRIVE)
        for w in INVERTER_DUTY:
            t = t.replace(f" {w} ", " ")
    for w in MECHANICAL_DRIVE:
        t = t.replace(f" {w} ", " ")
    if (any(f" {w} " in t for w in DRIVE_WORDS) or " drive " in t or " drives " in t):
        raise ValueError(f"Input 'motor_type' is {v!r}. {DRIVE}")
    if any(f" {w} " in f" {s} " for w in POLE_WORDS):
        raise ValueError(f"Input 'motor_type' is {v!r}, a multispeed winding. {MULTISPEED}")
    # Words that say it has one speed say what this calculator covers; take them out before looking for speeds.
    raw = re.sub(r"\b(?:single|one|1|constant)[\s-]*speed\b", " ", str(v).lower())
    # Any other "speed", "speeds" or "spd", run into another word or not, is a speed.
    if "speed" in raw or "spd" in raw:
        raise ValueError(f"Input 'motor_type' is {v!r}. {SPEED_TYPE}")
    for top, bottom in re.findall(r"(\d+(?:\.\d+)?)\s*/\s*(\d+(?:\.\d+)?)", raw):
        a, b = float(top), float(bottom)
        volts_pair = a in VOLT_WORDS and b in VOLT_WORDS
        hp_frac = a < b <= 16
        if "rpm" in raw or not (volts_pair or hp_frac or re.search(r"\b(?:v|volts?|hp|horse\w*)\b", raw)):
            raise ValueError(f"Input 'motor_type' is {v!r}. {SPEED_TYPE}")
        raise ValueError(f"Input 'motor_type' is {v!r}. Leave voltages and horsepower out of the motor type; give "
                         "them in their own inputs.")
    if "synchronous" in words or "sync" in words:
        raise ValueError("A synchronous motor is not in this calculator. Its full-load current comes from its own "
                         "table column and its power factor, and this calculator does not carry them. Tell the user it "
                         "has to be sized from the nameplate by someone who has them.")
    if "dc" in words or "direct current" in s:
        raise ValueError("A DC motor is not in this calculator. It does one three-phase AC motor. Tell the user.")
    # A slip-ring induction motor is a wound rotor motor.
    if "wound" in words or "woundrotor" in words or re.search(r"\bslip\s*rings?\b", s):
        return "wound rotor", None, False
    # The energy efficient class needs "energy efficient" or "premium". "Standard efficiency", "high efficiency",
    # and "efficiency 93" are the squirrel cage row.
    efficient = "premium" in words or bool(re.search(r"\benergy\s*efficien", s))
    plain_eff = any(w.startswith("efficien") for w in words)
    # A letter counts only right after the word "design". "C face" is a mounting.
    named = re.search(r"\bdesign\s+([a-d])\b", s)
    letter = named.group(1).upper() if named else None
    if efficient:
        # Which row is decided with the design letter: 1100 percent only for a motor known to be design B.
        return "energy efficient", letter, True
    if plain_eff or any(w in words for w in ("squirrel", "cage", "induction", "standard")):
        return "squirrel cage", letter, False
    raise ValueError(f"Input 'motor_type' is {v!r}. Give squirrel cage (a standard induction motor), energy "
                     "efficient or premium efficiency, or wound rotor. Ask the user; it is on the nameplate.")


def _fuse_type(v) -> tuple:
    """(kind, whether the user said "time delay" with no class). Class CC goes in the non-time-delay column."""
    s = " ".join(re.sub(r"[^a-z ]", " ", str(v).lower()).split())
    if "cc" in s.split():
        return CC, False
    if s in ("non time delay", "nontime delay"):
        return "non-time-delay fuse", False
    if s in ("dual element", "time delay"):
        return "dual-element fuse", s == "time delay"
    raise ValueError(f"Input 'fuse_type' is {v!r}. Is the fuse dual element (time delay), non time delay, or "
                     "Class CC? Ask the user to read the fuse.")


def _min(x: float, places: int = 2) -> str:
    """A minimum as shown: rounded up, never below itself."""
    if x >= 1000:
        return fmt(math.ceil(x - 1e-6))
    return fmt(math.ceil(x * 10 ** places - 1e-6) / 10 ** places, places)


# ---- shared by hvac-equipment and motor-feeder ----------------------------------------------------------------------

HP_SHOWN = {"0.17": "1/6", "0.25": "1/4", "0.33": "1/3", "0.5": "1/2", "0.75": "3/4", "1.5": "1-1/2", "7.5": "7-1/2"}
LOCATIONS = {"rooftop": "rooftop", "roof": "rooftop", "on the roof": "rooftop", "roof top": "rooftop",
             "outdoors": "outdoors", "outdoor": "outdoors", "outside": "outdoors", "exterior": "outdoors",
             "indoors": "indoors", "indoor": "indoors", "inside": "indoors", "interior": "indoors"}
FLEX = ("FMC", "LFMC")
FLEX_FT = 6.0


def hp_shown(key: str) -> str:
    """A table row as an electrician says it: 1/2, 7-1/2, 25."""
    return HP_SHOWN.get(key, key)


def sz(size: str) -> str:
    s = str(size)
    if s.isdigit() and int(s) >= 250:
        return f"{s} kcmil"
    return s if "/" in s else f"#{s}"


def wire_text(sets: int, size: str, mat: str) -> str:
    return f"{sz(size)} {mat}" if sets == 1 else f"{sets} sets of {sz(size)} {mat}"


def location(inputs):
    """'rooftop', 'outdoors', 'indoors', or None when not said."""
    v = inputs.get("location")
    if v in (None, ""):
        return None
    got = LOCATIONS.get(" ".join(str(v).strip().lower().split()))
    if not got:
        raise ValueError(f"Input 'location' is {v!r}. Say rooftop, outdoors, or indoors. Ask the user where it runs.")
    return got


def duty_and_scope(inputs, refusals):
    """Refuse duty other than continuous, and every yes-no in `refusals` ({key: reason}) answered yes."""
    d = inputs.get("duty")
    if d not in (None, "") and " ".join(str(d).strip().lower().split()) not in ("continuous", "continuous duty"):
        raise ValueError(f"Input 'duty' is {d!r}. Only continuous duty is worked here. Short-time, intermittent, "
                         "periodic and varying duty take other percents (430.22(E)). Tell the user.")
    for key, reason in refusals.items():
        if inputs.get(key) not in (None, "") and yes_no(inputs[key], key):
            raise ValueError(reason)


def site_checks(r, inputs, where, pics):
    """City of Chicago: the wiring method against Chicago's amendments, with a flexible whip held to 6 ft
    (348.12 and 350.12 as amended). Off a Chicago run this does nothing; DuPage towns are judged by local_codes."""
    if not chicago.on():
        return
    raw = inputs.get("wiring_method")
    r.use_table("chicago_wiring_methods")
    if raw in (None, ""):
        r.warn("In Chicago the wiring method is amended: NM and UF are not general wiring, PVC is limited, and a "
               "flexible metal or liquidtight whip is held to 6 ft (348.12 and 350.12 as amended). Say what the "
               "circuit runs in.")
        return
    chicago.generic_check(r, raw, f" on {where}")
    kind, status, said = chicago.method(raw)
    if not kind:
        return
    name = "Wiring method in Chicago"
    length = None
    if inputs.get("length_ft") not in (None, ""):
        length = need(inputs, "length_ft", float, positive=True)
    if status == "not allowed":
        r.check(name, False, f"{kind} in Chicago: {said}. Use a method Chicago adopts.")
        pics.append(("fail", f"{kind} is not allowed in Chicago"))
    elif kind in FLEX:
        if length is None:
            r.check(name, True, f"MARGINAL. How long is the {kind}? In Chicago, {kind} at the end of a conduit run "
                    f"is held to {fmt(FLEX_FT)} ft unless it is fished into existing finished construction: {said}. "
                    "Give length_ft.")
            pics.append(("marginal", f"{kind} in Chicago: give its length"))
        elif length <= FLEX_FT + 1e-9:
            r.check(name, True, f"{kind} whip of {fmt(length)} ft, within Chicago's {fmt(FLEX_FT)} ft: {said}.")
        else:
            r.check(name, False, f"{kind} of {fmt(length)} ft, over Chicago's {fmt(FLEX_FT)} ft for flexibility at "
                    f"the end of a conduit run: {said}. Run conduit to within {fmt(FLEX_FT)} ft of the unit.")
            pics.append(("fail", f"{kind} over {fmt(FLEX_FT)} ft in Chicago"))
    elif status == "limited":
        r.check(name, True, f"MARGINAL. In Chicago, {kind} is {said}. Say whether this run is one of those uses, "
                "or run it in a method Chicago allows.")
        pics.append(("marginal", f"{kind} in Chicago: limited uses"))


def equipment_ground(r, material, g_dev, need_sets, need_size, have_sets=None, have_size=None, why=""):
    """The equipment ground: Table 250.122 from the device; raised in proportion when the wire the user has is larger in
    area than the wire the load needs (250.122(B)); never larger than the phase wire it runs with (250.122(A))."""
    mat = "Cu" if material == "cu" else "Al"
    base = tables.egc(material, g_dev)
    r.step("Equipment ground from the table", "Table 250.122 from the breaker or fuse" + why,
           f"{fmt(g_dev)} A device", f"{sz(base)} {mat}")
    ground = base
    phase = have_size if have_size is not None else need_size
    if have_size is not None:
        c_need = tables.code_cmil(need_size) * need_sets
        c_have = tables.code_cmil(have_size) * have_sets
        if c_have > c_need + 0.5:
            r.use_table("conductor_cmil")
            ratio = c_have / c_need
            want = tables.code_cmil(base) * ratio
            # Past the largest size in the table nothing rounds up to it: the phase wire, never larger, caps it below
            ground = next((z for z in tables.SIZES if tables.code_cmil(z) >= want - 0.5), None)
            r.step("Ground goes up with the phases", "the wire you have is larger in area than the wire the load needs, "
                   "so the table ground goes up by the same ratio, rounded up (believed to match 250.122(B))",
                   f"{c_have:,.0f} / {c_need:,.0f} cmil = {ratio:.4f}; {tables.code_cmil(base):,.0f} x {ratio:.4f} "
                   f"= {want:,.0f} cmil", f"{sz(ground)} {mat}" if ground is not None else
                   f"over {sz(tables.SIZES[-1])}, the largest size in the table")
    past = ground is None          # past the table, so over any phase wire it holds
    if past or tables.code_cmil(ground) > tables.code_cmil(phase) + 0.5:
        r.step("Ground, not larger than the phase wire", "the ground need not be larger than the circuit conductors "
               "(believed to match 250.122(A))",
               f"{'over ' + sz(tables.SIZES[-1]) if past else sz(ground)} against {sz(phase)}", f"{sz(phase)} {mat}")
        ground = phase
    return ground
