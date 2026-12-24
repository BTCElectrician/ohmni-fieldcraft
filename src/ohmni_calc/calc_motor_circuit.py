"""Motor circuit: one three-phase motor on its own branch. Built to contracts/motor-circuit.md, which is the authority.

Every input it takes is on that page, and nothing else is read, so core.run refuses anything else by name.
"""
from __future__ import annotations

import math
import re

from . import svg, tables
from . import local_codes
from .calc_continuous_load import term_col, terminal_marking
from .core import Result, fmt, line_to_line, need, phase_of, register, yes_no, article
from .motor_common import (CC, CC_MAX_AMPS, DRIVE, MULTISPEED, _column, _fuse_type, _hp, _min, _motor_type,  # noqa: F401
                           _num, _row)

# Hand case 1 of the contract.
EXAMPLE = {
    "hp": 25,
    "volts": 460,
    "phase": 3,
    "motor_type": "squirrel cage",
    "nameplate_fla": 32,
    "service_factor": 1.15,
    "low_speed_or_high_torque": "no",
    "design_letter": "B",
    "terminals_marked_75c": "yes",
    "material": "cu",
}

TALK = [
    "Is it one single-speed, three-phase motor on its own branch, continuous duty, started across the line? A "
    "hoist or crane, a drive, a wye-delta or part-winding starter, or an air conditioner compressor is not this tool.",
    "What horsepower is on the nameplate, and what voltage line to line? 600 volts and under.",
    "What kind of motor: squirrel cage (a standard induction motor), energy efficient or premium efficiency, or "
    "wound rotor? I do not do synchronous, DC, or any motor with more than one speed.",
    "What are the full-load amps on the nameplate, in amps, for the voltage you are running? Give me the one "
    "figure. On a 230/460 plate, read the amps for your voltage.",
    "Is it a slow motor (under 1,200 rpm) or a high-torque motor? Yes or no. If you do not know, I size the breaker "
    "from the smaller of the table and the nameplate. What full-load rpm is on the nameplate, if it says?",
    "What is the service factor on the nameplate, written like 1.15? Does the plate mark a temperature RISE, the "
    "figure next to the word RISE, not the one marked AMB or ambient? What is it, in C?",
    "Copper or aluminum? I need to hear it.",
    "Is every lug this wire lands on marked 75 C: the breaker or fused switch, the starter, and the disconnect? Read "
    "me the number: 60 or 75. Does any lug say 60 C only? What design letter is on the nameplate: A, B, C, or D? "
    "On a premium efficiency motor the letter also sets the instantaneous-trip limit.",
    "Already have a breaker in amps, or a fuse in amps and what kind (dual element, non time delay, or Class "
    "CC)? A wire "
    "size, and how many parallel sets? I will check them.",
]

tables.TABLES.setdefault("motor_branch_percent", {
    "basis": "rule",
    "believed_to_match": "430.22 (branch wire, 125 percent of the motor full-load current rating), 430.32(A)(1) "
                         "(overload, percent of the motor NAMEPLATE full-load current: 125 with a marked service "
                         "factor 1.15 or more, 125 with a marked temperature rise of 40 C or less, 115 for all "
                         "others), 430.110(A) (disconnect, at least 115 percent, 1000 V or less; a listed unfused "
                         "motor-circuit switch rated in horsepower at least the motor's may be under it)",
    "values": {"branch conductor": 125,
               "overload, service factor 1.15 or more": 125,
               "overload, temperature rise 40 C or less": 125,
               "overload, all other motors": 115,
               "disconnect": 115},
})
tables.TABLES.setdefault("motor_short_circuit_percent", {
    "basis": "rule",
    "believed_to_match": "Table 430.52, largest short-circuit and ground-fault device, percent of full-load current, "
                         "by motor type. The squirrel cage row is the printed 'squirrel cage, other than Design B "
                         "energy-efficient'. Footnote: the non-time-delay column also covers time-delay Class CC "
                         "fuses. The single-phase, synchronous and DC rows are not keyed",
    "columns": ["non-time-delay fuse", "dual-element fuse", "instantaneous-trip breaker", "inverse-time breaker"],
    "values": {"squirrel cage": [300, 175, 800, 250],
               "design B energy efficient": [300, 175, 1100, 250],
               "wound rotor": [150, 150, 800, 150]},
})
tables.TABLES.setdefault("motor_starting_ceiling_percent", {
    "basis": "rule",
    "believed_to_match": "430.52(C)(1) Exception No. 2, NEC 2017: the most a device may be where the motor will not "
                         "start on the maximum, percent of the same full-load current. (a) a nontime-delay fuse not "
                         "over 600 A, or a time-delay Class CC fuse: 400. (b) a time-delay (dual-element) fuse: 225. "
                         "(c) an inverse time breaker: 400 for a full-load current of 100 A or less, 300 over 100 A "
                         "(the split is the motor's current, not the breaker's rating). (d) any fuse in the 601 to "
                         "6000 A class: 300, dual-element too",
    "values": {"non-time-delay fuse": 400, "dual-element fuse": 225, "fuse rated 601 to 6000 A": 300,
               "inverse-time breaker, 100 A or less": 400, "inverse-time breaker, over 100 A": 300},
})
tables.TABLES.setdefault("parallel_min_size", {
    "basis": "rule",
    "believed_to_match": "310.10(H)(1): 1/0 and larger for each phase, polarity, neutral or grounded conductor run in parallel. Not worked here: Exception No. 1 (smaller for control power to instruments, contactors, relays and the like, or 360 Hz and up, under its conditions) and Exception No. 2 (2 and 1 AWG neutrals in existing installations under engineering supervision)",
    "values": {"smallest size": tables.PARALLEL_MIN_SIZE},
})

DEVICES = ("non-time-delay fuse", "dual-element fuse", "instantaneous-trip breaker", "inverse-time breaker")
PLATE_LOW, PLATE_HIGH, PLATE_HIGH_SLOW = 0.5, 1.3, 1.5   # nameplate amps as times the table current
SLOW_RPM = 1200
OL_SET = ("Set an adjustable relay, or pick heaters, by the nameplate amps and the maker's instructions. Dialing a "
          "relay to this figure sets it too high.")
BASIS = ("Table ampacity at 30 C with three or fewer current-carrying wires, before any correction for heat or "
         "bundling. Run wire-derating for that")


def _pct(key: str) -> float:
    return float(tables.lookup("motor_branch_percent", key))


def _sz(size: str) -> str:
    s = str(size)
    if s.isdigit() and int(s) >= 250:
        return f"{s} kcmil"
    return s if "/" in s else f"#{s}"


def _wire(sets: int, size: str, mat: str) -> str:
    return f"{_sz(size)} {mat}" if sets == 1 else f"{sets} sets of {_sz(size)} {mat}"


def _design_letter(v) -> str:
    s = str(v).strip().upper().replace("NEMA", "").replace("DESIGN", "").replace("LETTER", "").strip()
    if s in ("A", "B", "C", "D"):
        return s
    raise ValueError(f"Input 'design_letter' is {v!r}. A motor design letter is A, B, C, or D, off the nameplate. "
                     "That is the design letter, not the code letter. Ask the user.")


def _down(x: float) -> float:
    """To the tenth, rounded down, never up."""
    return math.floor(x * 10 + 1e-6) / 10


def _class_cc(words, field):
    """Reject a mixed or excluded fuse class instead of selecting a device from it."""
    tokens = set(re.findall(r"[a-z]+", str(words).lower()))
    if "cc" not in tokens:
        return False
    if tokens & {"not", "no", "except", "excluding", "prohibited", "or", "breaker", "mcp", "instantaneous"}:
        raise ValueError(f"Input '{field}' is ambiguous. Confirm whether the device is a Class CC fuse.")
    return True


@register("motor-circuit", "One three-phase motor branch: wire, breaker or fuse, overload, disconnect.",
          EXAMPLE, TALK, contract=True)
def motor_circuit(inputs: dict) -> Result:
    # ---- what the motor is
    hp = _hp(inputs)
    if phase_of(need(inputs, "phase", lambda v: v)) != 3:
        raise ValueError("A single-phase motor is not in this calculator. It does three-phase motors only. Tell the user.")
    volts = line_to_line(_num(inputs, "volts"), 3, "volts")
    col = _column(volts)
    key = _row(hp, volts, col)
    mtype, type_letter, efficient = _motor_type(need(inputs, "motor_type", str))
    if inputs.get("multispeed") not in (None, "") and yes_no(inputs["multispeed"], "multispeed"):
        raise ValueError(MULTISPEED)
    if inputs.get("nameplate_fla") in (None, ""):
        raise ValueError("Missing input: nameplate_fla. Ask for the full-load amps off the motor nameplate, at the "
                         "voltage they are running. The overload is set from it.")
    plate = _num(inputs, "nameplate_fla", volts=volts, positive=True)
    material = tables.mat(need(inputs, "material", str))
    mat = "Cu" if material == "cu" else "Al"
    local_codes.uses(material=material, size=inputs.get("conductor_size"), volts=volts, use="branch",
                     where="the motor branch", circuit="power")

    special = None
    if inputs.get("low_speed_or_high_torque") not in (None, ""):
        special = yes_no(inputs["low_speed_or_high_torque"], "low_speed_or_high_torque")
    rpm = None
    if inputs.get("rpm") not in (None, ""):
        rpm = _num(inputs, "rpm", minimum=200, maximum=3600)
    sf = None
    if inputs.get("service_factor") not in (None, ""):
        sf = _num(inputs, "service_factor")
        if not 1.0 <= sf <= 1.5:
            hint = f" That looks like a percent. Give {sf / 100:g}." if 100 <= sf <= 150 else ""
            raise ValueError(f"Input 'service_factor' is {fmt(sf)}. A service factor is 1.0 to 1.5, written like "
                             f"1.15.{hint} Ask the user to read the nameplate.")
    rise = None
    if inputs.get("temperature_rise_c") not in (None, ""):
        rise = _num(inputs, "temperature_rise_c")
        if not 20 <= rise <= 140:
            raise ValueError(f"Input 'temperature_rise_c' is {fmt(rise)}. A motor's marked temperature rise is about "
                             "40 to 115 C, read next to the word RISE on the nameplate. Ask the user to read it again; the "
                             "figure next to AMB is the ambient, not the rise.")
    letter = None
    if inputs.get("design_letter") not in (None, ""):
        letter = _design_letter(inputs["design_letter"])
    marked, only60 = terminal_marking(inputs)
    if type_letter and letter and type_letter != letter:
        raise ValueError(f"The motor type names design {type_letter} and the design letter is {letter}. One of the two "
                         "was misread. Ask the user to read the motor type and the design letter off the nameplate again.")
    # A letter read from the type words after "design" acts everywhere a typed design letter acts.
    letter = letter or type_letter
    ee_note = None
    if efficient:
        known = letter or type_letter
        if known == "B":
            mtype = "design B energy efficient"
        else:
            mtype = "squirrel cage"
            ee_note = (f"design {known}: the squirrel cage row, 800 percent" if known else
                       "1100 percent is for a motor marked design B. Give the design letter.")
    if mtype == "wound rotor" and letter is not None:
        raise ValueError(f"You gave design letter {letter} on a wound rotor motor. Design letters are for squirrel "
                         "cage motors, and a letter on a wound rotor plate is likely the insulation class. Ask the user to "
                         "read the nameplate again, and leave the design letter out.")

    # ---- what the user has, read now so a bad value stops the run before any answer
    gsize = None
    if inputs.get("conductor_size") not in (None, ""):
        gsize = str(inputs["conductor_size"])
        tables.size_index(gsize)
    sets_given = inputs.get("conductor_sets") not in (None, "")
    gsets = _num(inputs, "conductor_sets", int, 1, minimum=1, maximum=12)
    if sets_given and gsize is None:
        raise ValueError("Input 'conductor_sets' was given without 'conductor_size'. Ask what size wire is in each "
                         "set.")
    brk = None
    if inputs.get("breaker_amps") not in (None, ""):
        brk = _num(inputs, "breaker_amps", minimum=1, maximum=6000)
    ftype, td_word = None, False
    if inputs.get("fuse_type") not in (None, ""):
        _class_cc(inputs["fuse_type"], "fuse_type")
        ftype, td_word = _fuse_type(inputs["fuse_type"])
    fuse = None
    if inputs.get("fuse_amps") not in (None, ""):
        fuse = _num(inputs, "fuse_amps", minimum=1, maximum=6000)
        if ftype == CC and fuse > CC_MAX_AMPS:
            raise ValueError(f"A Class CC fuse rated {fmt(fuse)} A does not exist: Class CC stops at "
                             f"{CC_MAX_AMPS} A. Ask the user to read the class and the amps off the fuse again.")
        if ftype is None:
            raise ValueError(f"You gave {article(fmt(fuse))} A fuse but not what kind. A dual-element fuse and a non time "
                             "delay fuse have different limits. Ask the user: dual element (time delay) or non time delay?")

    r = Result("motor-circuit", "Motor branch circuit", inputs, {})
    for t in ("motor_flc_3ph", "motor_branch_percent", "motor_short_circuit_percent", "standard_ocpd",
              "standard_fuse_only_ratings", f"ampacity_{material}", "terminal_temperature_rule"):
        r.use_table(t)

    flc = float(tables.lookup("motor_flc_3ph", key, col))
    r.step("Motor table column", "200 reads 200, 208 reads 208, 220 to 240 reads 230, 440 to 480 reads 460, "
           "550 to 600 reads 575", f"{fmt(volts)} V", f"{col} column")
    r.step("Full-load current from the motor table", "the table value for this horsepower and voltage (believed to "
           "match Table 430.250)", f"{key} hp, {col} column, three-phase", f"{fmt(flc)} A")
    r.step("Nameplate full-load amps", "off the nameplate, at the voltage you run", "you gave it", f"{fmt(plate)} A")

    # ---- whether this is a slow motor
    slow_by_rpm = rpm is not None and rpm < SLOW_RPM
    if rpm is not None:
        r.step("Full-load rpm", "under 1,200 rpm makes it a low-speed motor", f"{fmt(rpm, 0)} rpm",
               "low-speed" if slow_by_rpm else "not low-speed by the rpm")
    slow = slow_by_rpm or bool(special)
    if slow_by_rpm and special is False:
        r.warn(f"You said it is not low-speed or high-torque, but the nameplate says {fmt(rpm, 0)} rpm, under 1,200. "
               "The rpm wins. The breaker and fuse maximums come from the nameplate amps.")

    # ---- a motor cannot put out more than it takes in. No flag lifts this.
    p_out, p_in = hp * 746, 1.732 * volts * plate
    if p_out > p_in + 1e-6:
        raise ValueError(f"{fmt(hp, 3)} hp is {fmt(p_out, 0)} W out. {fmt(plate)} A at {fmt(volts)} V three-phase is "
                         f"at most 1.732 x {fmt(volts)} x {fmt(plate)} = {fmt(p_in, 0)} W in. A motor cannot put out "
                         "more than it takes in. Ask the user to read back the volts and amps pair off the nameplate; a "
                         "dual-voltage plate has two.")
    r.step("Power in against power out", "a motor cannot put out more than it takes in: hp x 746 at most "
           "1.732 x volts x nameplate amps", f"{fmt(p_out, 0)} W out, {fmt(p_in, 0)} W in", "possible")

    # ---- nameplate against the table. No flag lifts this.
    ratio = plate / flc
    top = PLATE_HIGH_SLOW if slow else PLATE_HIGH
    if ratio < PLATE_LOW - 1e-9 or ratio > top + 1e-9:
        ask_rpm = (special is None and rpm is None and PLATE_HIGH + 1e-9 < ratio <= PLATE_HIGH_SLOW + 1e-9)
        raise ValueError(f"Nameplate amps {fmt(plate)} A is {ratio:.2f} times the table current of {fmt(flc)} A for "
                         f"{key} hp at {fmt(volts)} V. The usual slip is the 230 V amps read off a 230/460 plate, "
                         "which comes out near twice the table, or the 460 V amps read for a 230 V job. Ask the user to "
                         f"read the amps for the voltage they are running, {fmt(volts)} V."
                         + (" If this is a slow motor, give the rpm off the nameplate." if ask_rpm else ""))
    r.step("Nameplate amps against the table", f"nameplate / table, has to be {PLATE_LOW} to {fmt(top, 1)} times"
           + (" for a low-speed or high-torque motor" if slow else ""), f"{fmt(plate)} / {fmt(flc)}", f"{ratio:.2f}")
    if ratio > PLATE_HIGH + 1e-9:
        r.warn(f"The nameplate ({fmt(plate)} A) is {ratio:.2f} times the table ({fmt(flc)} A). That runs only because "
               "this is a low-speed or high-torque motor. Make sure it is the amps for the voltage on this job.")

    # ---- the three currents
    big = max(flc, plate)
    big_from = "the nameplate" if plate > flc else ("the table" if flc > plate else "table and nameplate, the same")
    r.step("Current the wire and the disconnect are sized from", "the larger of the table and the nameplate, so the "
           "wire never comes out smaller than either one", f"larger of {fmt(flc)} A table and {fmt(plate)} A nameplate",
           f"{fmt(big)} A, from {big_from}")
    if slow:
        sc = plate
        why_sc = ("the nameplate, because the rpm is under 1,200" if slow_by_rpm else
                  "the nameplate, because you said it is low-speed or high-torque")
    elif special is False:
        sc = flc
        why_sc = "the table, because you said it is an ordinary motor"
    else:
        sc = min(flc, plate)
        why_sc = "the smaller of table and nameplate, because you did not say if it is low-speed or high-torque"
    r.step("Current the breaker and fuse maximums are sized from", "ordinary motor: the table. Low-speed or "
           "high-torque: the nameplate (believed to match 430.6(A)(1)). Not said: the smaller, because a larger "
           "current allows a larger breaker", f"{fmt(flc)} A table, {fmt(plate)} A nameplate", f"{fmt(sc)} A, {why_sc}")
    undecided = special is None and not slow and flc != plate

    # ---- the current the code sizes the wire and disconnect from (430.6(A)(1)): the table on an ordinary motor,
    # the nameplate on a low-speed or high-torque one. Not said: either could be it, so the larger.
    if slow:
        code_cur, code_src = plate, "nameplate"
    elif special is False:
        code_cur, code_src = flc, "table"
    else:
        code_cur, code_src = big, "larger"
    other_src = "table" if code_src == "nameplate" else "nameplate"

    # ---- branch wire
    w_pct = _pct("branch conductor")
    need_amps = big * w_pct / 100
    code_need = code_cur * w_pct / 100
    r.step("Branch wire must carry", f"{w_pct:g}% of the larger current (believed to match 430.22)",
           f"{fmt(big)} x {w_pct / 100:.2f}", f"{_min(need_amps)} A")
    if code_need < need_amps - 1e-9:
        r.step("Code minimum for the wire", f"{w_pct:g}% of the {code_src} current (believed to match 430.6(A)(1) and "
               "430.22). A wire you give between the two is MARGINAL: it meets the code, and the larger is the better "
               "job", f"{fmt(code_cur)} x {w_pct / 100:.2f}", f"{_min(code_need)} A")
    given = [(a, n) for a, n in ((brk, "breaker"), (fuse, "fuse")) if a is not None]
    circuit = min([need_amps] + [a for a, _ in given])
    letter_ok = letter in ("B", "C", "D")

    # 110.14(C)(1)(a): two permissions, each enough on its own. (3) equipment listed and identified for 75 C
    # conductors, for any motor; (4) a motor marked design B, C, or D, for 75 C wire at its 75 C ampacity.
    allow75 = bool(marked) or letter_ok

    def col_of(z, ok=allow75):
        """The column for wire size z: 60 C at 100 A or under, and on #1 and smaller on any circuit (a terminal made
        for #14 through #1), unless every lug is marked 75 C, or the motor is marked design B, C, or D."""
        return term_col(circuit, ok, only60, z)

    def pick(ok=allow75):
        """(sets, size): the first single size that carries the amps in its own column, else parallel sets."""
        t = tables.TABLES["ampacity_" + material]
        for z in tables.SIZES[: tables.size_index("600") + 1]:
            if z in t["values"] and tables.ampacity(material, z, col_of(z, ok)) >= need_amps - 1e-9:
                return 1, z
        return tables.pick_conductors(material, need_amps, col_of(tables.PARALLEL_MIN_SIZE, ok))

    sets, wire = pick()
    temp = col_of(wire)
    small = tables.sixty_c_by_size(wire) and sets == 1
    if only60:
        why = "a lug is marked 60 C only"
    elif temp == "75C" and circuit > 100 and not (small and marked):
        why = f"{_min(need_amps)} A is over 100 A" + (", and so is the device you gave" if given else "") + (
            f", and {_wire(sets, wire, mat)} is past the #14 through #1 terminals" if not small else "")
    else:
        if circuit > 100:
            under = (f"{_wire(sets, wire, mat)} is #1 or smaller, and a terminal made for #14 through #1 is held to "
                     "60 C on any circuit")
        else:
            under = (f"{_min(need_amps)} A is 100 A or under" if need_amps <= 100 else
                     f"the {fmt(min(given)[0])} A {min(given)[1]} you gave is 100 A or under")
        if temp == "75C":
            why = f"{under}, and " + ("every lug is marked 75 C" if marked else
                                      f"the motor is marked design {letter} (110.14(C)(1)(a)(4))")
        else:
            said = []
            if marked is False:
                said.append("you said the lugs are not marked 75 C")
            elif marked is None:
                said.append("the lug marking was not given")
            if mtype == "wound rotor":
                said.append("it is a wound rotor motor, with no design letter")
            elif letter is None:
                said.append("the design letter was not given")
            elif not letter_ok:
                said.append(f"design letter {letter}")
            why = f"{under}, and " + " and ".join(said)
    r.step("Terminal column for the motor wire", "the wire is held to the coolest end it lands on. The circuit is "
           "100 A or under when the wire amps are, or when the breaker or fuse you gave is. Over 100 A on 1/0 and up: "
           "75 C, unless a lug is marked 60 C only. 100 A or under, or #1 and smaller on any circuit (its terminal is "
           "made for #14 through #1): 75 C when every lug is marked 75 C (equipment listed and identified for it), or "
           "when the motor is marked design B, C, or D; either is enough. Otherwise 60 C (believed to match "
           "110.14(C)(1))", why, f"{temp} column")
    if inputs.get("conductor_size") in (None, ""):      # no wire given: this is the wire to pull
        local_codes.uses(size=wire, material=material, volts=volts, use="branch", picked=True,
                         where="the motor branch", answer_key="branch wire", circuit="power")
    wire_amp = tables.ampacity(material, wire, temp) * sets
    wire_txt = _wire(sets, wire, mat)
    r.step("Smallest wire that does it", f"first size at or above {_min(need_amps)} A in its own column, {temp} "
           f"{mat} for this one"
           + ("; past one 600 kcmil, the fewest equal parallel sets of 1/0 or larger" if sets > 1 else "")
           + f". {BASIS}", f"{wire_txt} carries {fmt(wire_amp)} A", wire_txt)
    o_sets, o_wire = pick(True)
    if mtype == "wound rotor" and not only60 and not marked and (circuit <= 100 or (o_sets, o_wire) != (sets, wire)):
        r.step("Wound rotor wire column", "a wound rotor motor has no design letter, so at 100 A or under, and on #1 "
               "and smaller, only lugs marked 75 C allow 75 C", "wound rotor, lugs not marked 75 C",
               "A wound rotor motor at 100 A or under, or on #1 and smaller wire, is sized at 60 C unless every lug "
               "is marked 75 C.")
        if marked is None and (o_sets, o_wire) != (sets, wire):
            r.warn(f"The wire is {wire_txt} at 60 C because the lug marking was not given. With every lug marked "
                   f"75 C, {_wire(o_sets, o_wire, mat)} would do. Read the lugs and tell me.")
    elif not only60 and (o_sets, o_wire) != (sets, wire):
        other = _wire(o_sets, o_wire, mat)
        clears = []                     # either one is enough
        if marked is None:
            clears.append("every lug marked 75 C")
        if letter is None and (type_letter or "") != "A":
            clears.append("a nameplate design letter of B, C, or D")
        if clears:
            r.warn(f"The wire is {wire_txt} because #1 and smaller, or any wire at 100 A or under, is held to 60 C "
                   f"here. With {' or '.join(clears)} (either one is enough, 110.14(C)(1)(a)), 75 C would allow "
                   f"{other}. Read the lugs and the nameplate and tell me.")
    if sets > 1:
        r.use_table("parallel_min_size")
        r.warn("Parallel sets: each set goes in its own raceway with its own full set of phases. Every conductor in "
               "the group has to be the same material, size, length, and insulation, and terminate the same way "
               "(believed to match 310.10(H)). Each raceway gets its own ground.")

    # ---- short-circuit and ground-fault device
    pcts = tables.lookup("motor_short_circuit_percent", mtype)
    r.step("Motor type for the short-circuit device", "the row of the device table for this kind of motor "
           "(believed to match Table 430.52)", mtype, ", ".join(f"{d} {p}%" for d, p in zip(DEVICES, pcts)))
    if ee_note is not None:
        r.step("Energy efficient or premium efficiency", "the 1100 percent instantaneous-trip figure of Table 430.52 is "
               "for a motor marked design B. Without that, the squirrel cage row, the lower setting",
               f"design letter {letter or type_letter}" if (letter or type_letter) else "no design letter given",
               ee_note)
    dev = {}
    alt_cur = max(flc, plate)     # the current a yes or no would bring in, when the user did not say
    alt = {}
    for kind, p in zip(DEVICES, pcts):
        mx = sc * p / 100
        if kind == "instantaneous-trip breaker":
            dev[kind] = (p, mx, None)
            r.step("Short-circuit device, instantaneous-trip breaker", f"a setting not over {p:g}% of the breaker "
                   "current, no next size up (believed to match 430.52(C)(3))", f"{fmt(sc)} x {p / 100:.2f}",
                   f"set at or under {fmt(mx)} A")
            continue
        # fuses count the fuse-only ratings (1, 3, 6, 10, 601 A), breakers do not
        std = tables.next_standard_ocpd(mx, fuses=("fuse" in kind))
        dev[kind] = (p, mx, std)
        alt[kind] = tables.next_standard_ocpd(alt_cur * p / 100, fuses=("fuse" in kind))
        r.step(f"Short-circuit device, {kind}", f"not over {p:g}% of the breaker current, next standard size up "
               "allowed (believed to match 430.52(C)(1) Exception 1)", f"{fmt(sc)} x {p / 100:.2f} = {fmt(mx)} A",
               f"{std} A maximum")
    differ = undecided and any(alt[k] != dev[k][2] for k in alt)
    # With an rpm of 1,200 or more given, only the high-torque question is left.
    yes_w, no_w = ("one of those", "neither") if rpm is None else ("high torque", "not high torque")
    if differ and plate > flc:
        r.warn(f"You did not say if it is low-speed or high-torque, so the breaker and fuses came from the smaller "
               f"current, {fmt(sc)} A. If it is {yes_w}, say so and they come from the {fmt(plate)} A nameplate.")
    elif differ:
        r.warn(f"You did not say if it is low-speed or high-torque, so the breaker and fuses came from the smaller "
               f"current, {fmt(sc)} A. If it is {no_w}, say so and they come from the {fmt(flc)} A table.")
    if sets == 1 and wire in ("14", "12", "10"):
        lim = tables.small_limit(material, wire)
        brk_max = dev["inverse-time breaker"][2]
        r.step("Small-wire breaker limit", "the small-wire limits do not apply to a motor branch circuit. The overload "
               "covers overload, and the breaker or fuse is there for a short or a ground fault (believed to match "
               "240.4(G) and 430.52)", f"{_sz(wire)} {mat}, breaker up to {brk_max} A",
               "not applied" + (f". The rule allows {_sz(wire)} on a device over {lim} A here, with the overload in "
                                "place" if lim is not None and brk_max > lim else ""))

    # ---- overload
    big_sf = sf is not None and sf >= 1.15
    low_rise = rise is not None and rise <= 40
    ol_key = ("overload, service factor 1.15 or more" if big_sf else
              "overload, temperature rise 40 C or less" if low_rise else "overload, all other motors")
    ol_pct = _pct(ol_key)
    said_ol = [f"service factor {fmt(sf)}" if sf is not None else "no service factor given",
               f"temperature rise {fmt(rise)} C" if rise is not None else "no temperature rise given"]
    r.step("Overload percent", "125 when the service factor is marked 1.15 or more, 125 when the temperature rise is "
           "marked 40 C or less, else 115; not given is the smaller figure (believed to match 430.32(A)(1)). The rise "
           "is the figure next to RISE on the plate, not the ambient", ", ".join(said_ol), f"{ol_pct:g}%")
    ol_raw = plate * ol_pct / 100
    ol = _down(ol_raw)
    ol_txt = f"must trip at or under {ol:.1f} A ({ol_pct:g}% of {fmt(plate)} A nameplate)"
    r.step("Overload", f"{ol_pct:g}% of the nameplate amps alone, rounded down, is the most it may trip at (believed "
           "to match 430.6(A)(2) and 430.32). For overloads in the line leads of a full-voltage starter. " + OL_SET,
           f"{fmt(plate)} x {ol_pct / 100:.2f} = {fmt(ol_raw, 3)} A", ol_txt)

    # ---- disconnect
    d_pct = _pct("disconnect")
    disc = big * d_pct / 100
    code_disc = code_cur * d_pct / 100
    disc_txt = f"at least {_min(disc, 1)} A, and horsepower rated"
    if code_disc < disc - 1e-9:
        disc_txt = (f"at least {_min(code_disc, 1)} A by the code ({d_pct:g}% of the {fmt(code_cur)} A "
                    f"{code_src} current); the motor's {other_src} reads higher, so {_min(disc, 1)} A is the better "
                    "job. Horsepower rated")
    r.step("Disconnect ampere rating, at least", f"{d_pct:g}% of the larger current, and horsepower rated (believed "
           "to match 430.110). The code minimum uses the table current on an ordinary motor",
           f"{fmt(big)} x {d_pct / 100:.2f}", disc_txt)

    # ---- checks on what the user gave
    pics = []
    reasons = []

    def verdict(amps, kind, cur):
        """(state, maximum, ceiling, ceiling percent) for one device judged from one current."""
        p = dict(zip(DEVICES, pcts))["non-time-delay fuse" if kind == CC else kind]
        mx = tables.next_standard_ocpd(cur * p / 100, fuses=("fuse" in kind))
        if kind == "inverse-time breaker":
            key = "inverse-time breaker, 100 A or less" if cur <= 100 else "inverse-time breaker, over 100 A"
        elif kind in ("non-time-delay fuse", "dual-element fuse") and amps > 600:
            key = "fuse rated 601 to 6000 A"      # 430.52(C)(1) Exception No. 2(d), any fuse in that class
        elif kind == CC:
            key = "non-time-delay fuse"
        else:
            key = kind
        c_pct = tables.lookup("motor_starting_ceiling_percent", key)
        ceiling = cur * c_pct / 100
        if kind == CC:
            mx = min(mx, CC_MAX_AMPS)
            ceiling = min(ceiling, CC_MAX_AMPS)
        if amps < plate - 1e-9:      # the floor is the motor's own amps, whichever current sets the maximum
            state = "under"
        elif amps <= mx:
            state = "pass"
        elif amps <= ceiling + 1e-9:
            state = "marginal"
        else:
            state = "over"
        return state, mx, ceiling, c_pct

    def device_check(label, amps, kind):
        r.use_table("motor_starting_ceiling_percent")
        state, mx, ceiling, c_pct = verdict(amps, kind, sc)
        name = f"{fmt(amps)} A {label} against {mx} A maximum"
        if undecided:
            # Kind not said: judge it from the table and from the nameplate. Same verdict both ways stands.
            other = verdict(amps, kind, alt_cur)
            if other[0] != state:
                said = {"pass": "is within the maximum",
                        "marginal": "is MARGINAL, over the maximum and within the ceiling",
                        "over": "is FAIL, over the ceiling",
                        "under": "is FAIL, under the nameplate current"}
                tab = verdict(amps, kind, flc)
                nam = verdict(amps, kind, plate)
                if rpm is None:
                    ask, no, yes = ("Say whether the motor is under 1,200 rpm or high torque.", "If it is neither",
                                    "If it is one of those")
                else:
                    ask, no, yes = "Say whether the motor is high torque.", "If it is not", "If it is"
                dev_txt = f"this {fmt(amps)} A {label}"
                parts = [f"{no}, the table current sets the maximum at {tab[1]} A and the ceiling at "
                         f"{fmt(tab[2])} A, and {dev_txt} {said[tab[0]]}.",
                         f"{yes}, the nameplate current sets the maximum at {nam[1]} A and the ceiling at "
                         f"{fmt(nam[2])} A, and {dev_txt} {said[nam[0]]}."]
                r.check(name, True, f"MARGINAL. {ask} " + " ".join(parts))
                reasons.append(ask)
                pics.append(("marginal", f"{fmt(amps)} A {label}, say the motor kind"))
                return
        if state == "under":
            r.check(name, False, f"Under the {fmt(plate)} A nameplate current. It will not carry the motor.")
            pics.append(("fail", f"{fmt(amps)} A {label}, under {fmt(plate)} A"))
        elif state == "pass":
            r.check(name, True, f"From the {fmt(plate)} A nameplate current up to the {mx} A maximum.")
            r.step(f"Starter marking, {label}", "where the starter or controller is marked with a lower maximum "
                   "breaker or fuse, that marking governs (believed to match 430.52(C)(2))", f"{fmt(amps)} A {label}",
                   "read the starter label")
            pics.append(("pass", f"{fmt(amps)} A {label}"))
        elif state == "marginal":
            limit = (f"limited by Class CC to {CC_MAX_AMPS} A" if kind == CC and ceiling == CC_MAX_AMPS
                     else f"{c_pct:g}% of {fmt(sc)} A")
            r.check(name, True, f"MARGINAL. Over the {mx} A maximum, and at or under the {fmt(ceiling)} A starting "
                    f"ceiling ({limit}). Allowed only where the motor will not start on the "
                    f"{mx} A device (believed to match 430.52(C)(1) Exception 2).")
            reasons.append("Allowed only where the motor will not start on the maximum")
            pics.append(("marginal", f"{fmt(amps)} A {label}, over {mx} A max"))
        elif td_word and kind == "dual-element fuse" and amps <= CC_MAX_AMPS and verdict(amps, CC, sc)[0] in ("pass",
                                                                                                    "marginal"):
            cc = verdict(amps, CC, sc)
            r.check(name, True, f"MARGINAL. Over the {mx} A maximum and the {fmt(ceiling)} A ceiling for a "
                    f"dual-element fuse. If this is a Class CC fuse it is within its ceiling ({cc[1]} A maximum, "
                    f"{fmt(cc[2])} A ceiling, believed to match the note to Table 430.52); read the class off the fuse.")
            reasons.append("Read the class off the fuse")
            pics.append(("marginal", f"{fmt(amps)} A {label}, read the class"))
        else:
            r.check(name, False, f"Over the {mx} A maximum, and over the {fmt(ceiling)} A ceiling for a device larger "
                    f"than the maximum ({c_pct:g}% of {fmt(sc)} A). Too big for this motor.")
            pics.append(("fail", f"{fmt(amps)} A {label}, over {mx} A max"))

    if brk is not None:
        device_check("inverse-time breaker", brk, "inverse-time breaker")
    if fuse is not None:
        device_check("Class CC fuse" if ftype == CC else ftype, fuse, ftype)
    elif ftype == CC and plate > CC_MAX_AMPS:
        r.check(f"Class CC fuse limit {CC_MAX_AMPS} A", False, f"Under the {fmt(plate)} A nameplate current.")
        pics.append(("fail", "Class CC below nameplate amps"))
    elif ftype is not None:
        r.step("Fuse kind", "given with no fuse size", ftype, "nothing to check")
    if gsize is not None:
        if not sets_given:
            r.step("Parallel sets of your wire", "not given", "taken as 1", "1 set")
        gtemp = col_of(gsize) if gsets == 1 else col_of(tables.PARALLEL_MIN_SIZE)
        ga = tables.ampacity(material, gsize, gtemp) * gsets
        gtxt = _wire(gsets, gsize, mat)
        amp_ok = ga >= need_amps - 1e-9
        code_ok = ga >= code_need - 1e-9
        par_ok = gsets == 1 or tables.size_index(gsize) >= tables.size_index(tables.PARALLEL_MIN_SIZE)
        detail = []
        low_need = min(flc, plate) * w_pct / 100
        if undecided and not amp_ok and par_ok and ga >= low_need - 1e-9:
            # Kind not said: the code sizes the wire from the table on an ordinary motor and from the nameplate on a
            # slow or high-torque one. It carries one and not the other: a doubt the question settles.
            if rpm is None:
                ask, no, yes = ("Say whether the motor is under 1,200 rpm or high torque.", "If it is neither",
                                "If it is one of those")
            else:
                ask, no, yes = "Say whether the motor is high torque.", "If it is not", "If it is"
            t_need, n_need = flc * w_pct / 100, plate * w_pct / 100

            def says(x):
                return "carries it" if ga >= x - 1e-9 else "is too small"
            r.check(f"{gtxt} carries {fmt(ga)} A at {gtemp} against {_min(need_amps)} A needed", True,
                    f"MARGINAL. {ask} {no}, the code sizes the wire from the {fmt(flc)} A table current, "
                    f"{_min(t_need)} A, and {gtxt} {says(t_need)}. {yes}, from the {fmt(plate)} A nameplate current, "
                    f"{_min(n_need)} A, and {gtxt} {says(n_need)} (believed to match 430.6(A) and 430.22). {BASIS}.")
            reasons.append(ask)
            pics.append(("marginal", f"{gtxt}, say the motor kind"))
            amp_ok = None
        elif not amp_ok and code_ok and par_ok:
            # Meets the code minimum; the larger current only makes the next size the better job.
            r.check(f"{gtxt} carries {fmt(ga)} A at {gtemp} against {_min(need_amps)} A needed", True,
                    f"MARGINAL. Meets the code minimum, {_min(code_need)} A, 125% of the {fmt(code_cur)} A "
                    f"{code_src} current (believed to match 430.6(A)(1) and 430.22). The motor's {other_src} reads "
                    f"higher, {fmt(big)} A, which needs {_min(need_amps)} A, so {wire_txt} is the better job. {BASIS}.")
            reasons.append(f"Meets the code minimum; {wire_txt} is the better job")
            pics.append(("marginal", f"{gtxt}, {wire_txt} is better"))
            amp_ok = None
        elif (not amp_ok and par_ok and gtemp == "60C" and not only60
              and (marked is None or (letter is None and mtype != "wound rotor" and (type_letter or "") != "A"))
              and tables.ampacity(material, gsize, "75C") * gsets >= need_amps - 1e-9):
            # Round four: what was not said (the lug marking, or a B, C, or D letter) decides the column, and the user's
            # wire carries it at 75 C. MARGINAL leading with the question, never a FAIL on the 60 C figure alone.
            ga75 = tables.ampacity(material, gsize, "75C") * gsets
            clears = (["read the lugs: every lug marked 75 C"] if marked is None else []) + (
                ["the nameplate design letter: B, C, or D"] if letter is None and mtype != "wound rotor"
                and (type_letter or "") != "A" else [])
            ask = "Read the lugs and the nameplate: " + ", or ".join(clears) + "."
            r.check(f"{gtxt} carries {fmt(ga)} A at {gtemp} against {_min(need_amps)} A needed", True,
                    f"MARGINAL. {ask} Not said, {gtxt} is held to 60 C, {fmt(ga)} A, short of {_min(need_amps)} A. "
                    f"At 75 C it carries {fmt(ga75)} A, enough (believed to match 110.14(C)(1)(a)). {BASIS}.")
            reasons.append(ask)
            pics.append(("marginal", f"{gtxt}, read the lugs"))
            amp_ok = None
        elif not amp_ok:
            detail.append(f"Too small. Use {wire_txt} or bigger.")
        if not par_ok:
            r.use_table("parallel_min_size")
            detail.append(f"{_sz(gsize)} cannot run in parallel. Parallel is 1/0 and larger (believed to match "
                          "310.10(H)).")
        if amp_ok is not None:
            ok = amp_ok and par_ok
            r.check(f"{gtxt} carries {fmt(ga)} A at {gtemp} against {_min(need_amps)} A needed", ok,
                    ("Big enough." if ok else " ".join(detail)) + f" {BASIS}.")
            pics.append(("pass" if ok else "fail", f"{gtxt}" + ("" if amp_ok else f", needs {_min(need_amps)} A")
                         + ("" if par_ok else ", not allowed in parallel")))

    r.warn("It is not for a hermetic refrigerant compressor, like an air conditioner or a chiller: run "
           "hvac-equipment, which sizes from the nameplate MCA and MOCP, or from the rated-load current and "
           "branch-circuit selection current. It is not for a motor fed from a drive: the wire to a drive is sized "
           "from the drive's input current. It does not do more than one motor on a feeder: run motor-feeder. It does "
           "not do the control circuit. It is not for a multispeed motor. It is not for a motor in "
           "other than continuous duty, like a hoist or a crane: those take a different percent for the wire. It is "
           "not for a wye-delta or part-winding starter: there the overloads sit in the winding leads and are set "
           "lower than the figure here.")
    r.warn("Three currents do three jobs here. The wire and the disconnect use the larger of the table and the "
           "nameplate. The breaker and fuse maximums use the table on an ordinary motor, the nameplate on a "
           "low-speed or high-torque motor, and the smaller when you did not say. The overload uses the nameplate "
           "alone.")
    r.warn("An instantaneous-trip breaker is a setting, not a rating. It is allowed only as part of a listed "
           "combination starter, set from the maker's table (believed to match 430.52(C)(3)).")
    r.warn("The disconnect also has to carry a horsepower rating at least the motor's. Check the switch label.")
    r.warn("Long run? Run voltage-drop. Starting current drops the voltage much more than running current.")

    br, de, ntd, inst = (dev[k] for k in ("inverse-time breaker", "dual-element fuse", "non-time-delay fuse",
                                          "instantaneous-trip breaker"))
    cc_max = min(ntd[2], CC_MAX_AMPS) if ftype == CC else None
    if cc_max is not None:
        r.step("Class CC fuse", "non-time-delay column, subject to the Class CC rating limit",
               f"{ntd[2]} A table size, {CC_MAX_AMPS} A class limit", f"{cc_max} A maximum")
    fails = [c.name for c in r.checks if not c.passed]
    margs = [c.name for c in r.checks if c.state == "marginal"]
    cmp_branch = False
    if inputs.get("conductor_size") not in (None, ""):
        # The user's wire is the one judged (registered above). The computed wire is a comparison unless the user's falls short and
        # the answer tells the user to pull the computed one: then it is judged as a recommendation.
        if amp_ok is True and par_ok:
            cmp_branch = True
        else:
            local_codes.uses(size=wire, material=material, volts=volts, use="branch", offer=True,
                             where="the motor wire to pull", answer_key="branch wire", circuit="power")
    answer = {}
    if fails:
        answer["FAILED"] = "; ".join(fails)
    if margs:
        answer["MARGINAL"] = "; ".join(margs) + ". " + " ".join(dict.fromkeys(reasons))
    answer.update({
        "breaker": f"{br[2]} A maximum inverse-time breaker",
        "fuse": f"{de[2]} A maximum dual-element fuse",
        "non-time-delay fuse": f"{ntd[2]} A maximum",
        "instantaneous-trip breaker": f"set at or under {fmt(inst[1])} A",
        "branch wire": f"{wire_txt} at {temp} ({fmt(wire_amp)} A" + (" total" if sets > 1 else "")
                       + f", needs {_min(need_amps)} A). {BASIS}.",
        "overload": f"{ol_txt}, for overloads in the line leads of a full-voltage starter. {OL_SET}",
        "disconnect": disc_txt,
        "full-load current": f"{fmt(flc)} A from the table ({col} column), {fmt(plate)} A nameplate",
        "wire and disconnect from": f"{fmt(big)} A, from {big_from}",
        "breaker and fuses from": f"{fmt(sc)} A, {why_sc}",
        "motor type": mtype,
    })
    if cc_max is not None:
        answer["dual-element fuse"] = answer["fuse"]
        answer["fuse"] = f"{cc_max} A maximum Class CC fuse"
    r.answer = answer
    if cmp_branch and str(inputs["conductor_size"]) != str(wire):
        local_codes.table_value(r, "branch wire", "the smallest wire the motor needs",
                                f"the {_sz(inputs['conductor_size'])} you gave is the wire checked")
    r.figure_svg = _figure(key, volts, flc, plate, big, sc, need_amps, sets, wire, wire_amp, mat, temp, br, de, ol,
                           ol_pct, pics, cc_max)
    return r


def _figure(hp, volts, flc, plate, big, sc, need_amps, sets, wire, wire_amp, mat, temp, br, de, ol, ol_pct,
            checks, cc_max=None) -> str:
    short = f"{_sz(wire)} {mat}" if sets == 1 else f"{sets} x {_sz(wire)} {mat}"
    c = svg.Canvas(900, 560, "Motor branch circuit", f"{hp} hp, {fmt(volts)} V, three-phase")
    fuse_kind = "Class CC" if cc_max is not None else "Dual-element"
    fuse_max = cc_max if cc_max is not None else de[2]
    c.tag(40, 112, f"Breaker {br[2]} A max   {fuse_kind} {fuse_max} A max   Wire {_wire(sets, wire, mat)} {temp}   "
          f"Overload trips at or under {ol:.1f} A", anchor="start", size=14)
    y = 230
    c.line(40, y, 130, y, svg.INK, 2)
    c.text(40, y - 12, "source", 11, svg.MUTED)
    c.rect(130, y - 22, 60, 44, svg.WHITE, svg.INK, 2, rx=4)
    c.text(160, y + 5, "CC" if cc_max is not None else "CB", 14, svg.INK, "middle", "700")
    c.line(190, y, 470, y, svg.ACCENT, 4)
    c.text(330, y - 14, f"{short} branch wire", 12.5, svg.ACCENT, "middle", "600")
    c.rect(470, y - 22, 70, 44, svg.WHITE, svg.INK, 2, rx=4)
    c.text(505, y + 5, "OL", 14, svg.INK, "middle", "700")
    c.line(540, y, 650, y, svg.ACCENT, 4)
    c.circle(700, y, 50, svg.ACCENT_TINT, svg.ACCENT, 2.5)
    c.text(700, y + 7, "M", 22, svg.INK, "middle", "700")

    def column(x, rows):
        for i, (txt, strong) in enumerate(rows):
            c.text(x, 318 + i * 24, txt, 13.5 if i == 0 else 13, svg.INK if strong else svg.SECONDARY, "middle",
                   "700" if i == 0 else ("600" if strong else "400"))

    fuse_basis = "Class CC fuse" if cc_max is not None else f"Dual {de[0]:g}%: {fmt(de[1])} A"
    column(160, [("Breaker or fuse", True), (f"from {fmt(sc)} A", False),
                 (f"Breaker {br[0]:g}%: {fmt(br[1])} A", False), (f"Use up to {br[2]} A", True),
                 (fuse_basis, False), (f"Maximum {fuse_max} A", True)])
    column(338, [("Branch wire", True), (f"125% x {fmt(big)} A", False), (f"= {_min(need_amps)} A", False),
                 (f"{short} {temp}", True), (f"carries {fmt(wire_amp)} A" + (" total" if sets > 1 else ""), False)])
    column(515, [("Overload", True), (f"{ol_pct:g}% x {fmt(plate)} A", False), (f"trips at or under {ol:.1f} A", True),
                 ("line leads only", False)])
    column(700, [("Motor", True), (f"{hp} hp at {fmt(volts)} V", False), (f"Table {fmt(flc)} A", True),
                 (f"Nameplate {fmt(plate)} A", True)])

    # no pass is drawn while a check failed
    failed = any(state == "fail" for state, _ in checks)
    shown = [(s, t) for s, t in checks if not (failed and s == "pass")]
    spots = [(40, 472), (470, 472), (40, 508)]
    for (vx, vy), (state, text) in zip(spots, shown):
        if state == "marginal":
            c.tag(vx, vy, "MARGINAL  " + text, svg.BG, svg.SECONDARY, svg.INK, 14, anchor="start")
        else:
            c.verdict(vx, vy, state == "pass", text)
    c.caption("The branch from breaker to motor, each device sized. Not the feeder, a drive, or a compressor.")
    return c.render()
