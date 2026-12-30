"""What the three EV charging calculators share: the code values they read, one reader for a charger's nameplate,
and the arithmetic that spreads single-phase chargers over a three-phase system.

The three calculators are ev-branch-circuit (one charger's circuit), ev-service-capacity (how many chargers an
existing service takes, from the load-study tool's meter rules) and ev-fleet-demand (a feeder and transformer for a
lot of chargers). Each is built to its contract in contracts/.

Every code value here is from memory and unverified: each table says which section it is believed to match and
which edition. NEC 2017 and NEC 2023 are keyed; a 2020 or 2026 job is worked on both keyed editions by the core and
held. Where a rule changed between editions the worksheet says so (edition_lines).
"""
from __future__ import annotations

import cmath
import math

from . import calc_continuous_load  # noqa: F401  registers continuous_load_factor, the checked 1.25
from . import tables
from .core import SQRT3, fmt, line_to_line, need, phase_of, yes_no, article

# ---------------------------------------------------------------- the code values (rule tables, unverified)
tables.TABLES["ev_continuous_load"] = {
    "basis": "rule",
    "believed_to_match": "625.41 (NEC 2017, 2020 and 2023): the overcurrent device on a branch circuit or feeder "
                         "for EV supply equipment is sized for continuous duty, at least 125 percent of the "
                         "equipment's maximum load, and 625.42 calls EV charging a continuous load. The conductor "
                         "side is 210.19(A)(1)(a) for a branch circuit and 215.2(A)(1)(a) for a feeder in 2017 "
                         "numbering. The 1.25 itself is the checked continuous_load_factor table. Check your book.",
    "values": {"EV charging counts as continuous load": "yes"},
}
tables.TABLES["ev_evse_load_minimum_va"] = {
    "basis": "rule",
    "believed_to_match": "220.57, new in NEC 2023: in a feeder or service load calculation each EV supply equipment "
                         "counts at the larger of 7,200 VA or its nameplate. NEC 2017 and 2020 have no such "
                         "minimum, so the nameplate stands there (625.42, sufficient rating for the load served). "
                         "It is a feeder and service rule; a branch circuit is sized on the nameplate. Check your "
                         "book.",
    "values": {"2017": 0, "2020": 0, "2023": 7200},
}
tables.TABLES["ev_adjustable_setting"] = {
    "basis": "rule",
    "believed_to_match": "625.42, new in NEC 2020, and 625.42(B) in NEC 2023: EV supply equipment whose amp setting "
                         "can be reached only by qualified people (restricted access: a cover that needs a tool, a "
                         "locked door, or password-protected commissioning software; in 2023 by a method in "
                         "750.30(C)) may be rated, and the service and feeder sized, at the adjusted setting, with "
                         "the setting marked on the label. NEC 2020 allows adjustable settings on fixed-in-place "
                         "equipment only. NEC 2017 has no such rule, so there the nameplate stands. Check your "
                         "book.",
    "values": {"editions where a restricted-access setting sets the load": [2020, 2023]},
}
tables.TABLES["ev_load_management"] = {
    "basis": "rule",
    "believed_to_match": "With an automatic load management or energy management system, the EV load on a service or "
                         "feeder is the most the system lets through: 625.42 in NEC 2017 and 2020, worded as an "
                         "automatic load management system with no pointer to Article 750; 625.42(A) in NEC 2023, "
                         "with the system meeting 750.30, and 220.70 (new in 2023) letting the system's setpoint "
                         "stand as one value in the load calculation and counting it as continuous load. Without such "
                         "a system no demand factor applies to EV supply equipment. In 2017 and 2020, counting the "
                         "setpoint at 1.25 as continuous load is this pack's reading of 625.42. Public summaries "
                         "agree on these editions (see calculators/sources/reference-checks.md); check your book.",
    "values": {"pointer, NEC 2017": "625.42", "pointer, NEC 2020": "625.42",
               "pointer, NEC 2023": "625.42(A), 750.30, 220.70",
               "setpoint counted as continuous load": "yes"},
}
tables.TABLES["ev_branch_rules"] = {
    "basis": "rule",
    "believed_to_match": "625.40: in NEC 2017 and 2020 each outlet for EV charging is on an individual branch "
                         "circuit with no other outlets; NEC 2023 asks it only of EV supply equipment over 16 A or "
                         "120 V and adds an exception letting one circuit feed more than one charger under an energy "
                         "management system or locked settings (625.42(A) or (B)). This pack sizes one charger on "
                         "its own circuit in every edition. 625.54: ground-fault protection for personnel on EV "
                         "receptacles; in NEC 2017 (added by TIA 17-2) only single-phase receptacles of 150 V or "
                         "less to ground and 50 A or less, in NEC 2020 and 2023 every EV receptacle, in addition to "
                         "210.8. This pack asks it of every EV receptacle in every edition, stricter than 2017. "
                         "625.22: listed EV supply equipment carries its own personnel protection system. 625.43: "
                         "a disconnecting means for equipment rated over 60 A or over 150 V to ground, readily "
                         "accessible and lockable open (NEC 2023 words it for fixed-in-place equipment and lets the "
                         "cord and plug serve on portable and fastened-in-place equipment). 625.44: receptacle "
                         "connection for smaller equipment, fastened-in-place on 125 V or 250 V single-phase "
                         "receptacles up to 50 A; some editions also list a 250 V three-phase receptacle up to 50 A, "
                         "so this pack holds a three-phase receptacle MARGINAL. Check your book.",
    "values": {"outlets on an EV branch circuit, most": 1,
               "receptacles for EV charging get GFCI for personnel": "yes",
               "disconnect needed over, amps": 60,
               "disconnect needed over, volts to ground": 150,
               "receptacle connection, largest device amps this pack lets through clean": 50,
               "receptacle connection, most volts": 250,
               "receptacle connection, phases this pack lets through clean": 1},
}
tables.TABLES["ev_large_device_rules"] = {
    "basis": "rule",
    "believed_to_match": "230.95 (a service disconnect) and 215.10 (a feeder disconnect): ground-fault protection "
                         "of equipment for a disconnect rated 1000 A or more on a solidly grounded wye system over "
                         "150 V to ground and not over 1000 V phase to phase, such as 480Y/277 V (the NEC 2023 "
                         "second-draft text of 230.95 reads 1000 V; older editions read 600 V, and NEC 2017's figure is "
                         "not checked here; the EV tools stop at 600 V, so either way they warn the same). 240.87: "
                         "arc energy reduction where the highest continuous current trip setting of a circuit breaker is "
                         "1200 A or more; 240.67 is the matching rule for fuses of 1200 A or more, added in NEC 2017 "
                         "and in force from 2020. Not EV rules: the EV tools say them because they size services and "
                         "feeders this large. Check your book.",
    "values": {"ground-fault protection of equipment from, amps": 1000,
               "ground-fault protection, volts to ground over": 150,
               "ground-fault protection, volts phase to phase at most": 1000,
               "arc energy reduction from, amps": 1200},
}

# ---------------------------------------------------------------- the pack's own figures (product tables)
tables.TABLES["ev_common_wire_sizes"] = {
    "basis": "product",
    "believed_to_match": "Not a code value: this pack's own choice. The EV tools pick feeder and circuit wire from the "
                         "common sizes, up to 600 kcmil, run in parallel sets (1/0 and up) where one wire will not "
                         "do, because that is what crews pull and what gear lugs take. A bigger single size is legal; "
                         "the job can allow it with largest_wire_size, from 1/0 up to 1000 kcmil.",
    "values": {"largest size by default": "600"},
}
WIRE_CAP = str(tables.TABLES["ev_common_wire_sizes"]["values"]["largest size by default"])
SETS_MOST = 12      # the most parallel sets the picker tries; past that it is bus duct or another design


tables.TABLES["ev_nameplate_ranges"] = {
    "basis": "product",
    "believed_to_match": "Not a code value: this pack's own lines, to catch a slip (watts for kW, output for input). "
                         "Level 1 is 120 V up to 16 A and Level 2 up to 80 A, the way SAE J1772 sorts AC charging; "
                         "a DC fast charger's input runs to 1,500 kVA here. A charger takes no less than 6 A on its "
                         "pilot signal, so a managed minimum under 6 A is refused.",
    "values": {"level 1 volts": [100, 130], "level 1 most amps": 16,
               "level 2 volts": [200, 480], "level 2 most amps": 80,
               "dc fast volts": [200, 600], "dc fast most kVA": 1500, "dc fast most amps": 2000,
               "least amps a charger takes": 6},
}

CONT = float(tables.TABLES["continuous_load_factor"]["values"]["continuous multiplier"])   # checked; shared
_RANGE = tables.TABLES["ev_nameplate_ranges"]["values"]
LEAST_AMPS = float(_RANGE["least amps a charger takes"])
_BR = tables.TABLES["ev_branch_rules"]["values"]
DISCONNECT_AMPS = float(_BR["disconnect needed over, amps"])
DISCONNECT_VTG = float(_BR["disconnect needed over, volts to ground"])
RECEPTACLE_AMPS = float(_BR["receptacle connection, largest device amps this pack lets through clean"])
RECEPTACLE_VOLTS = float(_BR["receptacle connection, most volts"])
RECEPTACLE_PHASES = int(_BR["receptacle connection, phases this pack lets through clean"])

# What changed between editions, said on every worksheet. Section numbers are written with their edition so the
# 2023 citation pass (nec2023.cite) leaves them alone.
EDITION_LINES = (
    "NEC 2017: each charger counts at its nameplate, as continuous load (625.41, 625.42); an automatic load management "
    "system sets the EV load on a service or feeder (625.42). No 7,200 VA floor and no adjustable-setting rule.",
    "NEC 2020: as 2017, plus a restricted-access amp setting on fixed-in-place equipment may set the load (625.42). "
    "This pack keys no 2020 tables: a 2020 job is worked on the 2017 and 2023 tables, the stricter is shown, and "
    "the code check holds.",
    "NEC 2023: 220.57 counts each charger at the larger of 7,200 VA or its nameplate in a feeder or service "
    "calculation; 625.42(A) lets an energy management system meeting 750.30 set the EV load, and 220.70 lets its "
    "setpoint stand as one value; 625.42(B) keeps the adjustable setting. 625.40 asks a circuit of its own only over "
    "16 A or 120 V, with an exception for chargers sharing a circuit under management.",
    "NEC 2026: not keyed in this pack. Like 2020, a 2026 job is worked on the 2017 and 2023 tables, the stricter is "
    "shown, and the code check holds until the rule is checked in the 2026 book.",
)


def edition() -> int:
    """The edition whose tables this run reads: 2017 or 2023 (the core picks it from nec_edition and jurisdiction)."""
    return tables.active_edition()


def edition_step(r) -> None:
    ed = edition()
    r.step("Which code this run uses", "the tables of the NEC edition the job is on (2017 or 2023 keyed here)",
           "; ".join(EDITION_LINES), f"NEC {ed} tables")


# ---------------------------------------------------------------- reading a charger
_KINDS = {"level 1": "level 1", "l1": "level 1", "level one": "level 1",
          "level 2": "level 2", "l2": "level 2", "level two": "level 2", "ac": "level 2", "ac level 2": "level 2",
          "dc fast": "dc fast", "dcfc": "dc fast", "dc fast charger": "dc fast", "fast": "dc fast",
          "level 3": "dc fast", "l3": "dc fast", "dc": "dc fast", "dc fast charging": "dc fast"}
FORMS = ("nameplate_input_amps", "nameplate_input_kva", "nameplate_input_kw")
CHARGER_KEYS = ("kind", "phase", "volts") + FORMS + ("input_power_factor", "output_kw", "adjusted_setting_amps",
                                                     "setting_restricted_access", "behind_transformer")


def _given(d, key) -> bool:
    return d.get(key) not in (None, "")


def _words(v) -> str:
    return " ".join(str(v).strip().lower().replace("-", " ").replace("_", " ").split())


def read_kind(d, where: str) -> str:
    if not _given(d, "kind"):
        raise ValueError(f"Missing input: {where}kind. Ask what kind of charger it is: 'level 1' (120 V), 'level 2' "
                         "(208 or 240 V AC), or 'dc fast'. Do not guess.")
    word = _words(d.get("kind"))
    if word not in _KINDS:
        raise ValueError(f"Input '{where}kind' is {d.get('kind')!r}. Give 'level 1', 'level 2', or 'dc fast'.")
    return _KINDS[word]


def read_charger(d, where: str = "") -> dict:
    """One charger's nameplate: kind, phase, the volts it is connected at, and its input in amps, kVA, or kW with
    its power factor. Optional: output_kw (a must-have on a DC fast charger, the cross-check on the input), and a
    restricted-access adjusted setting. Returns the facts and the words for the worksheet; never reads the edition."""
    for k in dict.keys(d):
        if k not in CHARGER_KEYS:
            raise ValueError(f"Input '{where}{k}' is not one a charger takes. It takes {', '.join(CHARGER_KEYS)}.")
    kind = read_kind(d, where)
    if not _given(d, "phase"):
        raise ValueError(f"Missing input: {where}phase. Ask whether the charger is single-phase or three-phase, off "
                         "its plate. Do not guess.")
    ph = phase_of(d.get("phase"), where + "phase")
    try:
        volts = need(d, "volts", float, minimum=100, maximum=600)
    except ValueError as exc:
        raise ValueError(f"{str(exc).replace('volts', where + 'volts', 1)} The volts are the voltage the charger is "
                         "connected at, line to line for a 208 or 240 V charger, 100 to 600.")
    if ph == 3:
        line_to_line(volts, ph, where + "volts")
    lo, hi = _RANGE[f"{kind} volts"]
    if not lo <= volts <= hi:
        raise ValueError(f"A {kind} charger at {fmt(volts)} V does not fit: {kind} runs {lo} to {hi} V. Ask which "
                         "kind it is and the voltage it is connected at.")
    if kind == "level 1" and ph == 3:
        raise ValueError("A Level 1 charger is single-phase at 120 V. Ask what the plate says.")
    forms = [k for k in FORMS if _given(d, k)]
    if not forms:
        raise ValueError(f"Missing input: {where}nameplate_input_amps, nameplate_input_kva, or nameplate_input_kw. "
                         "Ask for the INPUT line on the charger's plate or spec sheet: amps, kVA, or kW with its power "
                         "factor. The charging output in kW is not the input. Do not guess.")
    if len(forms) > 1:
        raise ValueError(f"The charger's input came {len(forms)} ways ({', '.join(forms)}). Give one: the input amps, "
                         "the input kVA, or the input kW with its power factor.")
    form = forms[0]
    div = volts * (SQRT3 if ph == 3 else 1.0)
    pf = None
    if form == "nameplate_input_amps":
        top = _RANGE["dc fast most amps"] if kind == "dc fast" else _RANGE[f"{kind} most amps"]
        amps = need(d, form, float, minimum=1, maximum=top)
        va = amps * div
        how = f"{fmt(amps)} A input x {fmt(volts)} V" + (" x 1.732" if ph == 3 else "")
    else:
        size = need(d, form, float, minimum=0.5, maximum=_RANGE["dc fast most kVA"])
        if form == "nameplate_input_kw":
            if not _given(d, "input_power_factor"):
                raise ValueError(f"Missing input: {where}input_power_factor. kW off the plate needs the charger's own "
                                 "power factor to make amps. Ask for it off the spec sheet, as a decimal, or give the "
                                 "input amps or kVA instead. Do not guess.")
            pf = need(d, "input_power_factor", float, minimum=0.5, maximum=1.0)
            va = size * 1000.0 / pf
            how = f"{fmt(size)} kW / {pf:.2f} power factor"
        else:
            va = size * 1000.0
            how = f"{fmt(size)} kVA"
        amps = va / div
    if pf is None and _given(d, "input_power_factor"):
        raise ValueError(f"Input '{where}input_power_factor' goes with nameplate_input_kw only. Leave it off.")
    top_amps = _RANGE["dc fast most amps"] if kind == "dc fast" else _RANGE[f"{kind} most amps"]
    if amps > top_amps + 1e-9 or (kind == "dc fast" and va / 1000.0 > _RANGE["dc fast most kVA"] + 1e-9):
        raise ValueError(f"That input works out to {fmt(amps)} A, more than a {kind} charger draws (this pack's line "
                         f"is {fmt(top_amps)} A). A figure in watts typed as kW, or a battery's kWh, does that. Read "
                         "the input line on the plate again.")
    if amps < LEAST_AMPS - 1e-9:
        raise ValueError(f"That input works out to {fmt(amps, 2)} A. A charger takes at least {fmt(LEAST_AMPS)} A. "
                         "A kVA figure typed as VA does that. Read the input line on the plate again.")
    out = None
    if _given(d, "output_kw"):
        out = need(d, "output_kw", float, minimum=0.1, maximum=_RANGE["dc fast most kVA"])
        if out > va / 1000.0 + 1e-9:
            raise ValueError(f"The output, {fmt(out)} kW, is more than the input, {fmt(va / 1000.0)} kVA. A charger "
                             "cannot put out more than it takes in. The figure given as the input is probably the "
                             "charging output. Read the input line on the plate: amps, kVA, or kW with its power "
                             "factor.")
    elif kind == "dc fast":
        raise ValueError(f"Missing input: {where}output_kw. A DC fast charger is sold by its output, and the output "
                         "is the number people give as the input by mistake. Give the output kW off the plate too, "
                         "so the input can be checked against it.")
    setting = None
    restricted = None
    if _given(d, "adjusted_setting_amps"):
        setting = need(d, "adjusted_setting_amps", float, minimum=LEAST_AMPS, maximum=top_amps)
        if setting > amps + 1e-9:
            raise ValueError(f"The adjusted setting, {fmt(setting)} A, is over the charger's input, {fmt(amps)} A. A "
                             "setting turns a charger down, never up. Read both off the charger.")
        if not _given(d, "setting_restricted_access"):
            raise ValueError(f"Missing input: {where}setting_restricted_access. Ask whether the amp setting can be "
                             "reached only by qualified people (a locked or software-restricted setting), yes or no.")
        restricted = yes_no(d.get("setting_restricted_access"), where + "setting_restricted_access")
    elif _given(d, "setting_restricted_access"):
        raise ValueError(f"Input '{where}setting_restricted_access' goes with adjusted_setting_amps. Leave it off, or "
                         "give the setting.")
    # Whether a transformer sits between the system and the charger: read here, used where the charger meets a
    # service or feeder (placement). On a branch circuit the charger's own volts are the circuit's volts either way.
    xfmr = yes_no(d.get("behind_transformer"), where + "behind_transformer") if _given(d, "behind_transformer") \
        else None
    return {"kind": kind, "phase": ph, "volts": volts, "va": va, "amps": amps, "how": how, "form": form,
            "output_kw": out, "setting": setting, "restricted": restricted, "div": div, "xfmr": xfmr}


def counted_amps(r, c: dict, label: str = "The charger's load") -> float:
    """The amps the charger counts at on its own circuit: the nameplate, or a restricted-access setting where the
    edition keys one. A setting can only lower the load, so where the rule is not keyed the nameplate stands."""
    ed = edition()
    if c["setting"] is None:
        r.step(label, "the input current off the plate", c["how"] if c["form"] != "nameplate_input_amps" else "",
               f"{fmt(c['amps'])} A")
        return c["amps"]
    r.use_table("ev_adjustable_setting")
    keyed = ed in tables.TABLES["ev_adjustable_setting"]["values"]["editions where a restricted-access setting sets "
                                                                 "the load"]
    if keyed and c["restricted"]:
        r.step(label, "the adjusted setting, which only qualified people can reach (625.42(B), NEC 2023)",
               f"{fmt(c['setting'])} A set, {fmt(c['amps'])} A on the plate", f"{fmt(c['setting'])} A")
        return c["setting"]
    why = ("the setting can be changed by anyone, so the full nameplate counts" if keyed else
           "NEC 2017 has no adjustable-setting rule keyed here, so the full nameplate counts")
    r.step(label, why, f"{fmt(c['amps'])} A on the plate, {fmt(c['setting'])} A set", f"{fmt(c['amps'])} A")
    return c["amps"]


def counted_va(r, c: dict, amps: float, name: str) -> float:
    """VA one charger counts in a feeder or service calculation: amps at its own voltage, then NEC 2023's 220.57
    floor of 7,200 VA. NEC 2017 has none."""
    ed = edition()
    r.use_table("ev_evse_load_minimum_va")
    floor = float(tables.TABLES["ev_evse_load_minimum_va"]["values"][str(ed)])
    va = amps * c["div"]
    if floor > 0:
        got = max(va, floor)
        r.step(f"{name}: counted in the feeder or service", "the larger of 7,200 VA or the nameplate (220.57, NEC 2023)",
               f"larger of {fmt(floor)} and {fmt(va)}", f"{fmt(got)} VA")
        return got
    r.step(f"{name}: counted in the feeder or service", "the nameplate VA (NEC 2017 has no 7,200 VA floor)",
           f"{fmt(amps)} x {fmt(c['volts'])}" + (" x 1.732" if c["phase"] == 3 else ""), f"{fmt(va)} VA")
    return va


# ---------------------------------------------------------------- what a large device brings with it
def large_device_notes(r, device: float, sys_phase: int, sys_volts: float, what: str, service: bool) -> list:
    """Warnings, and the 'not checked' items, for a service or feeder device big enough to bring ground-fault
    protection of equipment (a three-phase wye system only) or arc energy reduction (ev_large_device_rules). Returns
    the not-checked items."""
    r.use_table("ev_large_device_rules")
    v = tables.TABLES["ev_large_device_rules"]["values"]
    out = []
    head = what[:1].upper() + what[1:]
    to_ground = sys_volts / SQRT3 if sys_phase == 3 else sys_volts / 2.0
    if (sys_phase == 3 and device >= v["ground-fault protection of equipment from, amps"]
            and to_ground > v["ground-fault protection, volts to ground over"]
            and sys_volts <= v["ground-fault protection, volts phase to phase at most"]):
        rule = "230.95" if service else "215.10"
        r.warn(f"{head}: on a solidly grounded wye system "
               f"({fmt(sys_volts)}Y/{fmt(to_ground, 0)} V) a disconnect of 1000 A or more needs ground-fault "
               f"protection of equipment (believed to match {rule}; check your book). Not checked here.")
        out.append(f"ground-fault protection of equipment on {what} ({rule})")
    if device >= v["arc energy reduction from, amps"]:
        r.warn(f"{head}: a circuit breaker with a trip setting of 1200 A or more needs arc energy "
               "reduction, such as a maintenance switch or zone interlocking (believed to match 240.87; check your "
               "book). Not checked here.")
        out.append(f"arc energy reduction on {what} (240.87)")
    return out


# ---------------------------------------------------------------- where a charger sits on the system
def placement(c: dict, sys_phase: int, sys_volts: float) -> str:
    """Where a charger sits on the system: '3ph' three-phase, 'll' single-phase across two lines, 'ln' line to
    neutral, or '3phx' / 'llx' behind a transformer whose primary loads this system that way.

    A charger whose volts match a voltage of the system (within 6 percent) is connected straight to it. One a little
    under the line-to-line or line-to-neutral voltage (0.80 to 0.94 of it: 208 on 240, 240 on 277) is refused unless
    behind_transformer says which: a dual plate (208/240) typed at the wrong voltage draws its amps at the system
    voltage, and counting it at the lower voltage undercounts. One at another level of voltage (208 on 480) is taken
    as behind a transformer, said on the worksheet with a warning that the transformer is not checked."""
    v, xfmr = c["volts"], c.get("xfmr")
    if c["phase"] == 3 and sys_phase != 3:
        raise ValueError("A three-phase charger cannot sit on a single-phase system. Ask which is right.")
    ln = sys_volts / (SQRT3 if sys_phase == 3 else 2.0)
    levels = [sys_volts] + ([ln] if c["phase"] == 1 else [])
    match = next((lv for lv in levels if abs(v - lv) <= 0.06 * lv), None)
    direct = "3ph" if c["phase"] == 3 else ("ln" if match is not None and match != sys_volts else "ll")
    if xfmr:
        return "3phx" if c["phase"] == 3 else "llx"
    if match is not None:
        return direct
    if v > sys_volts * 1.06:
        raise ValueError(f"{article(fmt(v), cap=True)} V charger cannot run on {article(fmt(sys_volts))} V system. A 208/240 charger on a "
                         "208 V system runs at 208: give the volts it is connected at.")
    near = [lv for lv in levels if 0.80 * lv <= v < 0.94 * lv]
    if near and xfmr is None:
        raise ValueError(f"{article(fmt(v), cap=True)} V charger on {article(fmt(sys_volts))} V system: is it connected straight to the "
                         f"system, or through a transformer? If the plate is a dual rating (208/240), it runs at "
                         f"{fmt(near[0])} V here: give volts {fmt(near[0])} and the input amps at that voltage. If a "
                         "buck or step-down transformer feeds it, give behind_transformer 'yes'. Ask. Do not guess: "
                         "counted at the lower voltage the load comes out low.")
    if xfmr is False:
        raise ValueError(f"{article(fmt(v), cap=True)} V charger connected straight to {article(fmt(sys_volts))} V system without a "
                         f"transformer does not fit. Give the volts it runs at on this system, or behind_transformer "
                         "'yes'.")
    return "3phx" if c["phase"] == 3 else "llx"


def placement_words(how: str, c: dict, sys_phase: int, sys_volts: float) -> str:
    """The 'Where it sits' line for the worksheet."""
    system = f"{article(fmt(sys_volts))} V {'three' if sys_phase == 3 else 'single'}-phase system"
    base = {"3ph": "three-phase, balanced", "ll": "across two lines", "ln": "line to neutral",
            "3phx": "three-phase, balanced, through a transformer", "llx": "across two lines, through a transformer"}
    words = f"{fmt(c['volts'])} V {base[how]} on {system}"
    if how.endswith("x"):
        words += " (the transformer is assumed and not checked; its losses are not counted)"
    return words


def transformer_warning(r, names: list) -> None:
    """Said once when any charger sits behind a transformer the worksheet assumed."""
    if names:
        r.warn(f"A transformer is assumed between the system and {', '.join(names)}: the charger's voltage is not "
               "one of the system's. Its size, losses, protection and the conductors on its secondary are not "
               "checked here. Size it with the transformer calculator, and if there is no transformer, give the volts "
               "the charger actually runs at.")


def line_amps(sys_phase: int, sys_volts: float, loads: list) -> tuple:
    """Highest line current, in amps, of loads spread as evenly as the counts allow. `loads` is a list of
    (count, VA each, placement). Each single-phase charger goes, in turn, on the pair of lines (or the line) carrying
    the least so far. Currents are added as phasors at one power factor for every charger, which is the physics of
    a balanced spread: 3 chargers of I amps line to line on three pairs put 1.732 x I on each line, not 2 x I.

    A single-phase charger behind a transformer ('llx') on a three-phase system is worked both ways the transformer
    could be connected, and the higher highest line is kept (the safe side, since the transformer is not known):
    a single-phase transformer puts the charger's VA across two lines; a delta-wye transformer (480 to 208Y/120)
    carries a load on one secondary pair in two of its windings, which puts VA / (1.732 x V) on two primary lines
    and twice that on the third (1:2:1). The two agree when the pairs are balanced.
    Returns (highest line amps, [line amps], words for the worksheet)."""
    if sys_phase == 3:
        vll, vln = sys_volts, sys_volts / SQRT3
        pairs = [0.0, 0.0, 0.0]     # AB, BC, CA, VA (direct and through a transformer)
        xpairs = [0.0, 0.0, 0.0]    # the share of pairs that sits behind a transformer
        phases = [0.0, 0.0, 0.0]    # A, B, C line to neutral, VA
        three = 0.0
        for count, va, how in loads:
            behind = how.endswith("x")
            how = how.rstrip("x")       # behind a transformer: its primary loads the system the same way
            for _ in range(int(count)):
                if how == "3ph":
                    three += va
                elif how == "ll":
                    k = pairs.index(min(pairs))
                    pairs[k] += va
                    if behind:
                        xpairs[k] += va
                else:
                    phases[phases.index(min(phases))] += va
        a = cmath.rect(1, 0.0)
        b = cmath.rect(1, -2 * math.pi / 3)
        c_ = cmath.rect(1, 2 * math.pi / 3)
        d_ab, d_bc, d_ca = (a - b) / SQRT3, (b - c_) / SQRT3, (c_ - a) / SQRT3     # unit, along V_AB, V_BC, V_CA

        def lines_of(ll, delta):
            """ll: VA on AB, BC, CA taken across two lines. delta: [wA, wB, wC] delta winding currents."""
            i_ab, i_bc, i_ca = ll[0] / vll * d_ab, ll[1] / vll * d_bc, ll[2] / vll * d_ca
            bal = three / (SQRT3 * vll)
            wa, wb, wc = delta
            return [abs(i_ab - i_ca + wa - wc + phases[0] / vln * a + bal * a),
                    abs(i_bc - i_ab + wb - wa + phases[1] / vln * b + bal * b),
                    abs(i_ca - i_bc + wc - wb + phases[2] / vln * c_ + bal * c_)]

        across = lines_of(pairs, [0j, 0j, 0j])
        lines, dy = across, None
        if any(xpairs):
            # Delta-wye: the secondary winding on each primary leg is in phase with that leg's delta winding (V_AB,
            # V_BC, V_CA). A load on secondary pair XY draws +I in winding X and -I in winding Y, I along
            # V_X - V_Y; reflected, each delta winding carries VA / (1.732 x V) of the primary.
            dirs = (d_ab, d_bc, d_ca)
            w = [0j, 0j, 0j]
            for k, va in enumerate(xpairs):
                if va:
                    x, y = k, (k + 1) % 3
                    u = (dirs[x] - dirs[y]) / abs(dirs[x] - dirs[y])
                    m = va / (SQRT3 * vll)
                    w[x] += m * u
                    w[y] -= m * u
            direct = [p - q for p, q in zip(pairs, xpairs)]
            dy = lines_of(direct, w)
            if max(dy) > max(across) + 1e-9:
                lines = dy
        words = (f"line to line VA on AB, BC, CA: {fmt(pairs[0])}, {fmt(pairs[1])}, {fmt(pairs[2])}; "
                 + (f"line to neutral VA on A, B, C: {fmt(phases[0])}, {fmt(phases[1])}, {fmt(phases[2])}; "
                    if any(phases) else "")
                 + (f"three-phase VA: {fmt(three)}; " if three else ""))
        if dy is None:
            words += f"lines A, B, C: {fmt(lines[0])}, {fmt(lines[1])}, {fmt(lines[2])} A"
        else:
            words += (f"through a single-phase transformer, lines A, B, C: {fmt(across[0])}, {fmt(across[1])}, "
                      f"{fmt(across[2])} A; through a delta-wye transformer: {fmt(dy[0])}, {fmt(dy[1])}, {fmt(dy[2])} A; "
                      "the higher is kept, since the transformer is not known")
        return max(lines), lines, words
    legs = [0.0, 0.0]
    across = 0.0
    for count, va, how in loads:
        how = how.rstrip("x")
        for _ in range(int(count)):
            if how == "ln":
                legs[legs.index(min(legs))] += va
            else:
                across += va
    vln = sys_volts / 2.0
    lines = [across / sys_volts + legs[0] / vln, across / sys_volts + legs[1] / vln]
    words = (f"across both legs: {fmt(across)} VA; leg to neutral: {fmt(legs[0])} and {fmt(legs[1])} VA; "
             f"legs: {fmt(lines[0])} and {fmt(lines[1])} A")
    return max(lines), lines, words


# ---------------------------------------------------------------- a wire for a device
def largest_wire(inputs) -> tuple[str, bool]:
    """The largest conductor the picker may use: the job's largest_wire_size, or this pack's 600 kcmil. Returns the
    pack's spelling of the size and whether the job gave it."""
    if not _given(inputs, "largest_wire_size"):
        return WIRE_CAP, False
    raw = inputs.get("largest_wire_size")
    allowed = ("Input 'largest_wire_size' is {!r}. Give a size in this pack's tables from 1/0 up to 1000 kcmil, "
               "for example 500, 600 or 750 kcmil. Under 1/0 no parallel sets are allowed, so it is not taken.")
    key = tables.norm_wire_size(raw)
    if key not in tables.SIZES or tables.SIZES.index(key) < tables.size_index(tables.PARALLEL_MIN_SIZE):
        raise ValueError(allowed.format(raw))
    return key, True


def size_name(size: str) -> str:
    """A size alone, the way the worksheet says it: 600 kcmil, 4/0, #2."""
    return f"{size} kcmil" if size.isdigit() and int(size) >= 250 else (size if "/" in size else f"#{size}")


def _pick(material: str, device: float, min_amps: float, marked75: bool, top: int):
    """The smallest single conductor at or under SIZES[top], else the fewest parallel sets (1/0 and up, then the
    smallest size in them) at or under it. None if nothing fits in SETS_MOST sets."""
    from .calc_continuous_load import _wire_for
    size, amp, col, up = _wire_for(tables.mat(material), device, min_amps, marked75)
    if size is not None and tables.size_index(size) <= top:
        return 1, size, amp, col, up
    t = tables.TABLES["ampacity_" + tables.mat(material)]
    floor = tables.size_index(tables.PARALLEL_MIN_SIZE)
    for sets in range(2, SETS_MOST + 1):
        for size in tables.SIZES[floor:top + 1]:
            if size not in t["values"]:
                continue
            col = tables.terminal_column(device, marked75, size)
            each = t["values"][size][t["columns"].index(col)]
            total = each * sets
            if total < min_amps - 1e-9:
                continue
            if total >= device - 1e-9:
                return sets, size, each, col, False
            if device <= tables.next_size_up_limit() and tables.next_standard_ocpd(total, fuses=True) >= device:
                return sets, size, each, col, True
    return None


def pick_wire(material: str, device: float, min_amps: float, marked75: bool, largest: str | None = None):
    """The conductor (and parallel sets, 1/0 and up) whose ampacity at the terminal column is at least min_amps and
    that the device protects: the conductor at or over the device, or, at 800 A and under, the next standard size up
    from its ampacity (believed to match 240.4(B)), and the small-wire limits (240.4(D)). One conductor first, through
    the continuous-load calculator's own reader; then parallel sets. Only common sizes are used, up to `largest`
    (this pack's 600 kcmil unless the job allows bigger; ev_common_wire_sizes): a pack choice, not code.
    Returns (sets, size, ampacity of one, column, leaned on the next size up, fewer), where fewer is (sets, size)
    of a bigger size over the cap that would do it in fewer sets, or None."""
    largest = WIRE_CAP if largest is None else tables.norm_wire_size(largest)
    top = tables.size_index(largest)
    picked = _pick(material, device, min_amps, marked75, top)
    biggest = len(tables.SIZES) - 1
    free = _pick(material, device, min_amps, marked75, biggest) if top < biggest else picked
    if picked is None:
        if free is not None:
            raise ValueError(f"No conductor up to {size_name(largest)} carries {fmt(min_amps)} A in {SETS_MOST} "
                             f"parallel sets. {size_name(largest)} is the largest size allowed here (this pack's "
                             "common-size choice, not code): allow bigger with largest_wire_size, up to 1000 kcmil, "
                             "or split the load.")
        raise ValueError(f"No conductor in this pack's tables carries {fmt(min_amps)} A in {SETS_MOST} parallel sets. "
                         "That is bus duct or a different design.")
    fewer = (free[0], free[1]) if free is not None and free[0] < picked[0] else None
    return (*picked, fewer)


def wire_rule(largest: str, allowed: bool) -> str:
    """The words for the step: common sizes up to the cap, the pack's choice."""
    if allowed:
        return f"common sizes, up to {size_name(largest)}, as you allowed (largest_wire_size)"
    return (f"common sizes, up to {size_name(largest)}, unless you allow bigger (this pack's choice, not code; "
            "largest_wire_size)")


def size_words(sets: int, size: str, material: str) -> str:
    s = size_name(size)
    m = "copper" if tables.mat(material) == "cu" else "aluminum"
    return (f"{sets} sets of " if sets > 1 else "") + f"{s} {m}"
