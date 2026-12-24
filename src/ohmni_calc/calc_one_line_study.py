"""One-line study: fault current, feeder loading, and voltage drop at every board on a job.

Built to contracts/one-line-study.md, which is the authority. Every input it takes is on that page. Anything else,
including every input that page took out on purpose, is refused by name before any math. The source follows
contracts/fault-current.md to the letter, through the same code (calc_fault_current.source, feeder, point, judge).

One transformer, and the tree of boards below it, all at one voltage. A board that names a
transformer (a word not right after feeds or serves, a tag like TX-2, or a voltage not the study's) is refused: below
a step-down is its own study. For every board the study works out:

  fault current   by the fault-current page. Motors for the fault are compared by the current they feed in (4 times
                  their amps, 6 for a motor of 50 hp or more). A board whose feeder carries more than the feeder
                  above it, or whose breaker is larger than the breaker above it, is also worked as fed from the
                  transformer's terminals over its own feeder (fc.fed_higher_bound, the same bound as the
                  fault-current chain); a worse state there is MARGINAL, here and below.
  load current    its own load (the calculated load plus its motors) plus everything below, added straight across.
                  Three-phase amps and single-phase amps are carried apart: a board's phase says how it is fed, and
                  on a three-phase job it is a must-have on every board with a load. A board with nothing below it
                  and no load or motors is silent: every load and drop above it is a lower limit, and a pass there
                  reads MARGINAL.
  feeder loading  load through it / (table ampacity at the terminal column x sets). Under 80 passes, 80 to 100
                  MARGINAL. Over 100 fails on a board's own load; on a sum, the largest single board's own load over
                  100 still fails, and otherwise over 100 up to 125 is MARGINAL and over 125 fails. The same bands for
                  the breaker, the main, and the transformer (which has no 80 to 100 band).
  breaker         the feeder at the terminal column has to carry the breaker, or the next size up at 800 A and under.
                  With motors on the board, a breaker larger than its feeder is MARGINAL up to 3 x the largest motor
                  plus the rest of the load, and beyond that only within the bands in the contract: run
                  motor-feeder for the exact figure.
  voltage drop    (1.732 x three-phase amps + 2 x single-phase amps) x L / 1000 x (R x PF + X x sin) / sets, R at
                  75 C, added up from the source. At or under 3 percent passes, over 3 up to 5 MARGINAL, over 5
                  fails. Steel wins (a PVC coating or jacket included), plain PVC takes PVC, any other raceway takes
                  steel with R raised 15 percent. Open overhead wire and busway are not worked: that board and every
                  board below it read MARGINAL for drop.
"""
from __future__ import annotations

import math
import re

from . import chicago, methods, svg, tables
from . import local_codes
from .calc_continuous_load import term_col, terminal_marking
from . import calc_fault_current as fc
from .calc_fault_current import (MotorAmps, amps, checked_count, common_warnings, device_type, duty_answer,
                                 fault_figures, feeder, figure_basis, given, judge, kA, leans_high, motor_amps,
                                 motor_answer, point, rating, refuse_reserved, source, source_label, source_phase,
                                 status_colors, unique_names, _volts, _words, _has)
from .core import edge_pct, SQRT3, Result, fmt, need, phase_of, register, article

# ---------------------------------------------------------------- what it takes
TOP_KEYS = ("source", "buses")
SOURCE_KEYS = ("name", "phase", "three_phase_source", "transformer_kva", "secondary_volts", "percent_impedance", "main_amps",
               "utility_fault_mva", "utility_fault_kva", "utility_fault_amps", "utility_primary_volts",
               "utility_secondary_fault_amps", "utility_x_r", "motor_load_amps", "motors_hp", "motor_multiplier",
               "terminals_rating", "terminals_device_type", "chicago_main_is")
BUS_KEYS = ("name", "description", "feeder", "children", "phase", "interrupting_rating", "device_type",
            "breaker_amps", "load_amps", "load_kva", "load_kw", "load_pf", "motor_load_amps", "motors_hp",
            "terminals_marked_75c", "terminals_marked_60c_only", "feeder_is_tap")
FEEDER_KEYS = ("length_ft", "material", "size", "conduit", "sets")
TAKEN_OUT = {
    "load_confirmed": "A light feeder is never refused: under 2 percent of its ampacity it gets a warning to read the "
                      "load back, so nothing needs confirming.",
    "motor_load_confirmed": "Motors are added to a board's load now, so nothing needs confirming.",
    "load_phase": "What matters is how the board is fed. Give the board's phase: 3 for three hot wires, 1 for a "
                  "single-phase board on two of them.",
    "target_vd_percent": "The drop is held to two lines of its own: at or under 3 percent passes, over 3 up to 5 is "
                         "MARGINAL, over 5 fails.",
}
CLOSE_WORDS = ("close coupled", "bused", "bus", "bussed")
BUSWAY_WORDS = ("busway", "bus way", "bus duct")
XF_WORD_RE = re.compile(r"\b(transformers?|xfmrs?|xfrmrs?|step\s*-?\s*down)\b", re.I)
XF_TAG_RE = re.compile(r"^\s*(tx|xf|xfr|xfmr)\s*(-|\d)", re.I)
KVA_RE = re.compile(r"\d+(?:\.\d+)?\s*-?\s*kva\b", re.I)
FEED_WORDS = ("feeds", "feeding", "serves", "serving", "supplies")
ARTICLES = ("the", "a", "an")
BY_WORDS = ("via", "through", "from", "by", "fed", "off", "behind", "after", "below", "under")
_SUPPLY_BREAK = r"[;:\n)]|\.(?!\d)|\b(?:incoming|incomer|input|supplied|supply|fed|from|source)\b"
FEED_BREAK = re.compile(_SUPPLY_BREAK + r"|,|\bprimary\b", re.I)
# The primary and secondary voltages of a transformer this board feeds belong together.
XF_FEED_BREAK = re.compile(_SUPPLY_BREAK + r"|,(?!\s*secondary\b)", re.I)
TAP_RE = re.compile(r"\btap(?:s|ped)?\b", re.I)
LN_RE = re.compile(r"line[\s-]*to[\s-]*neutral|\bl\s*[-/]\s*n\b|\b(?:one|1)[\s-]*hot\b|\bhot\s+and\s+(?:the\s+)?neutral\b",
                   re.I)
TWO_WIRE_RE = re.compile(r"\b(?:two|2)[\s-]*wire\b|\b1\s*(?:ph|p|ø)\s*,?\s*2\s*w\b", re.I)
TWO_HOT_RE = re.compile(r"\b(?:two|2)[\s-]*hots?\b", re.I)
NOT_TAP_RE = re.compile(r"\b(?:not\s+a|no|non)[\s-]*tap(?:s|ped)?\b", re.I)


def ln_voltage(v: float, ph: int) -> int:
    """The study's line-to-neutral voltage: half the voltage on single-phase, 120 on a 208 or 240 V three-phase
    system, 277 on 480, 347 on 600."""
    if ph == 1:
        return round(v / 2.0)
    if v <= 250:
        return 120
    return 277 if v <= 480 else 347


def is_line_to_neutral(text: str, v: float, ph: int):
    """For a single-phase board: 'words' when its words say line to neutral, L-N, L/N, one hot, or hot and neutral;
    'voltage' when the only voltage they name is the study's line-to-neutral one (120 on 208 or 240, 277 on 480, 347
    on 600, half on single-phase) and no line-to-line voltage; None otherwise. Two hot wires always run."""
    if TWO_HOT_RE.search(text):
        return None
    if LN_RE.search(text):
        return "words"
    named = {int(x) for m in VOLT_RE.finditer(text) for x in (m.group(1), m.group(2)) if x}
    if named and named == {ln_voltage(v, ph)}:
        return "voltage"
    return None
_VN = r"(\d{3})(?:\.0+)?(?![\d.])"
_VU = r"\s*-?\s*v(?:ac|olts?)?(?![a-z])"
VOLT_RE = re.compile(r"(?<![\d.])" + _VN + r"(?:(?:" + _VU + r")?\s*(?:y\s*[/-]|y|/|-|to)\s*" + _VN + r"|" + _VU + r")",
                     re.I)
SYSTEM_VOLTS = (115, 120, 200, 208, 220, 230, 240, 265, 277, 347, 380, 400, 415, 440, 460, 480, 550, 575, 600)
VOLT_OTHER = ("If this board is at the study's voltage and that number is only a nameplate, leave the voltage out of the "
              "description. If the board is at another voltage it is behind a transformer and is its own study.")


def study_family(v: float, ph: int) -> tuple:
    """The voltages that belong to the study's own system, from the shared code (calc_fault_current.voltage_family)."""
    return fc.voltage_family(v, ph)


BREAKER_RANGE = (15.0, 6000.0)
LOAD_AMPS_MAX, LOAD_KVA_MAX = 10000.0, 5000.0
PF_RANGE = (0.5, 1.0)

tables.TABLES["one_line_lines"] = {
    "basis": "product",
    "believed_to_match": "Not a code value: Fieldcraft screens loading at 80% and sums of boards at 125%, flags very "
                         "light feeders below 2%, and raises steel resistance by 15% for other raceways. Its 3% and 5% "
                         "voltage drop flags are design targets. Verify actual duty, raceway, equipment ratings and "
                         "adopted requirements separately.",
    "values": {"loading MARGINAL at, percent": 80, "sum of boards: MARGINAL up to, percent": 125,
               "light feeder warning under, percent of ampacity": 2, "other raceway, R raised by, percent": 15,
               "drop passes at or under, percent": 3, "drop fails over, percent": 5},
}
_L = tables.TABLES["one_line_lines"]["values"]
LOAD_MARGINAL = float(_L["loading MARGINAL at, percent"])
SUM_CAP = float(_L["sum of boards: MARGINAL up to, percent"])
LOAD_LIGHT = float(_L["light feeder warning under, percent of ampacity"]) / 100.0
R_RAISE = 1.0 + float(_L["other raceway, R raised by, percent"]) / 100.0
DROP_PASS = float(_L["drop passes at or under, percent"])
DROP_FAIL = float(_L["drop fails over, percent"])
DROP_LINES = (DROP_PASS, DROP_FAIL, 3.0, 5.0)   # the lines a drop from the source is judged against


def _dp(pct: float) -> str:
    """A drop from the source with enough decimals to show which side of its line it is on: 3.002, never 3.00."""
    return edge_pct(pct, DROP_LINES, 2)
SUM_WORDS = "added straight across; the calculated load decides"
CHI_DROP = "215.2(A)(1)(b) as amended by Chicago, 14E-2-215"

SAID_OUT_LOUD = (
    "Loads are added straight across with no demand factors. Give each board's calculated load off its panel "
    "schedule, not its connected load.",
    "Ampacity is the table value at the terminal column. A derate for ambient, or for more than three current-carrying "
    "conductors in a raceway, is not counted: run wire-derating.",
    "On a circuit over 100 A with #14 through #1 wire, the lug may still be a 60 C lug: read it.",
    "The drop is to the board. The branch circuits beyond it are not in it.",
    "A feeder tap is entered with the device at the tap's own end, not the breaker upstream of it.",
    "Neutral current and harmonic loads are not counted.",
)

EXAMPLE = {
    "source": {"name": "T1", "phase": 3, "three_phase_source": "single_grounded_wye",
               "transformer_kva": 1500, "secondary_volts": 480, "percent_impedance": 5.75,
               "main_amps": 2000, "motor_load_amps": 450},
    "buses": [
        {"name": "MSB", "description": "Main switchboard", "interrupting_rating": 65000,
         "feeder": {"length_ft": 25, "material": "cu", "size": "600", "conduit": "steel", "sets": 5},
         "children": [
             {"name": "DP-1", "description": "Mechanical", "interrupting_rating": 42000, "breaker_amps": 800,
              "phase": 3, "load_amps": 480, "load_pf": 0.85,
              "feeder": {"length_ft": 160, "material": "cu", "size": "500", "conduit": "steel", "sets": 2}},
             {"name": "DP-2", "description": "Lighting and power", "interrupting_rating": 22000,
              "phase": 3, "load_amps": 60, "load_pf": 0.9,
              "feeder": {"length_ft": 45, "material": "cu", "size": "600", "conduit": "steel", "sets": 1},
              "children": [
                  {"name": "LP-2A", "description": "Level 1 lights", "interrupting_rating": 14000,
                   "breaker_amps": 125, "phase": 3, "load_amps": 95, "load_pf": 0.95,
                   "feeder": {"length_ft": 110, "material": "cu", "size": "1", "conduit": "steel", "sets": 1}},
                  {"name": "LP-2B", "description": "Level 2 lights", "interrupting_rating": 14000,
                   "breaker_amps": 125, "phase": 3, "load_amps": 110, "load_pf": 0.95,
                   "feeder": {"length_ft": 175, "material": "cu", "size": "1/0", "conduit": "steel", "sets": 1}},
              ]},
             {"name": "DP-3", "description": "Parking garage", "interrupting_rating": 22000,
              "phase": 3, "load_amps": 45, "load_pf": 0.9,
              "feeder": {"length_ft": 520, "material": "cu", "size": "1/0", "conduit": "pvc", "sets": 1},
              "children": [
                  {"name": "LP-3A", "description": "Garage lights", "interrupting_rating": 10000,
                   "phase": 3, "load_amps": 80, "load_pf": 0.95,
                   "feeder": {"length_ft": 300, "material": "cu", "size": "3", "conduit": "pvc", "sets": 1}},
              ]},
             {"name": "DP-4", "description": "Kitchen", "interrupting_rating": 22000,
              "phase": 3, "load_amps": 230, "load_pf": 0.9,
              "feeder": {"length_ft": 120, "material": "cu", "size": "400", "conduit": "steel", "sets": 1}},
         ]},
    ],
}

TALK = [
    "Single-phase or three-phase?", fc.WYE_QUESTION,
    "What size is the transformer, in kVA off the nameplate? Read it to me digit by digit: 150 and 1500 sound alike.",
    "What's the secondary voltage, in volts, line to line? And the impedance off the nameplate, in percent, like "
    "5.75, read digit by digit with the decimal point?",
    "What's the ampere rating of the main breaker or main fuse on the secondary, in amps? With no single main, the "
    "bus rating of the gear. And the interrupting rating of the gear at the transformer's secondary, in amps?",
    "In the City of Chicago, with a main over 1,200 A: is this main the building's service disconnect, the bus of a "
    "service with no single main, or below the service on a transformer the building owns?",
    "Can anything else feed this bus: a tie that can close, a second transformer, a generator that runs in "
    "parallel? This works one source only.",
    "Is there a transformer anywhere below the main, like a 480 to 208 step-down? Everything below it is its own "
    "study, started from that transformer. Stop this tree at the board that feeds it, and say so in that board's "
    "description, like \"feeds XFMR T-2\".",
    "Do you have a letter from the utility with the available fault current? If not, leave it off and I run the "
    "transformer on an infinite bus, the highest it can be. Never make one up. If you have it: what does it give, and "
    "in what unit? MVA at the primary, kVA at the primary, amps at the primary with the primary voltage in volts line "
    "to line, or amps at this transformer's secondary? Does it give an X/R?",
    "How much motor load is on this transformer: the full-load amps, or the horsepower of each motor (three-phase "
    "only)? One total is easiest, or give the motors on the boards they sit on, 0 where there are none. If you don't "
    "know, leave it off. I'll show how I estimated the missing motor load.",
    "Then the boards, one at a time. For each board: its name off the drawings, which board feeds it, and the "
    "feeder from there: the length in feet one way (not out and back), copper or aluminum, the wire size, how many "
    "parallel sets (one run is 1), and the raceway in your words. Read every length back digit by digit. Or is the "
    "board close coupled, bolted to the gear above it, or fed by a run of busway?",
    "Is that board three-phase, on three hot wires, or a single-phase board on two of them? I need it on every board "
    "that has a load or motors.",
    "What size breaker or fuse is at the head of that feeder, in amps? Is the feeder a tap? Then give the device at "
    "the tap's own end. If it's 100 A or under, what temperature is marked on the lugs: 60 C or 75 C?",
    "What's the calculated load on that board off its panel schedule, not counting the boards below it and not "
    "counting its motors? One way: amps, kVA, or kW. kW needs the power factor, as a decimal like 0.9. Then its "
    "motors, in full-load amps or horsepower, listed apart. A panel with no load given is not read as empty: "
    "everything above it reads as at least.",
    "What's the interrupting rating on the gear at each board, in amps, off the label? Is it a molded case breaker, "
    "an insulated case breaker, a power circuit breaker (fused or unfused), or a fuse?",
]


# ---------------------------------------------------------------- reading the inputs
def _keys(d) -> list:
    return [str(k) for k in dict.keys(d)]


def _refuse_keys(d, allowed, where: str) -> None:
    for k in _keys(d):
        if k in TAKEN_OUT:
            raise ValueError(f"Input '{k}'{where} is not one this calculator takes. It was taken out on purpose. "
                             f"{TAKEN_OUT[k]} Nothing was calculated.")
    fc.refuse_taken_out(d, where)
    extra = [k for k in _keys(d) if k not in allowed]
    if extra:
        raise ValueError(f"Input{'s' if len(extra) > 1 else ''} {', '.join(repr(k) for k in extra)}{where} "
                         f"{'are' if len(extra) > 1 else 'is'} not one this calculator takes. It takes "
                         f"{', '.join(allowed)} there. Nothing was calculated.")


def _bus_kind(fd):
    """'close', 'busway', or None for a string feeder that names neither."""
    if not isinstance(fd, str):
        return None
    t = _words(fd).strip()
    if t in CLOSE_WORDS:
        return "close"
    if t in BUSWAY_WORDS:
        return "busway"
    return None


def _after_feed_word(text: str, start: int, right_before: bool = False) -> bool:
    """True when the words that follow describe what the board feeds: feeds, feeding, serves, serving, or supplies
    right before (an article between allowed), or for a kVA size or a voltage, within the three words before."""
    words = re.findall(r"[a-z]+", FEED_BREAK.split(text[:start])[-1].lower())
    if right_before:
        while words and words[-1] in ARTICLES:
            words.pop()
        # Up to three plain words may sit between, none of them a by-word: "feeds lighting isolation transformer".
        for k in range(1, 5):
            if len(words) < k:
                return False
            if words[-k] in FEED_WORDS:
                return True
            if words[-k] in BY_WORDS:
                return False
        return False
    return any(w in FEED_WORDS for w in words[-3:])


def _other_voltage(text: str, v: float, ph: int):
    """A voltage in the text from a different system than the study's, or None. A voltage needs a cue: V or volts
    after it, or a pair like 120/208, 480-208, 480Y/277, 480 to 208. Room 208 is not a voltage. A wye pair is read
    number by number, so 480Y/277 and 277/480 are a 480 V study's own, and 208Y/120 on a 480 V study is another
    system. 115 is a nameplate on a 120 V leg."""
    study = study_family(v, ph)
    found = {int(x) for m in VOLT_RE.finditer(text) for x in m.groups() if x}
    excused = [k.end() for k in XF_WORD_RE.finditer(text) if _after_feed_word(text, k.start(), right_before=True)]
    for m in VOLT_RE.finditer(text):
        if _after_feed_word(text, m.start()):
            continue
        if any(e <= m.start() and not XF_FEED_BREAK.search(text, e, m.start()) for e in excused):
            continue  # a voltage after a transformer word a feed word excused describes that transformer
        pair = {int(x) for x in (m.group(1), m.group(2)) if x}
        if m.group(2) and not pair <= set(SYSTEM_VOLTS):
            continue  # "100-200 A" is a range of something else: both numbers of a pair have to be voltages
        if ph == 3 and 220 <= v <= 250 and pair == {120, 208} and 240 not in found:
            return 208  # 120/208 written as a pair is a wye system; the delta's high leg is 208 on its own
        for x in (m.group(1), m.group(2)):
            if x and int(x) in SYSTEM_VOLTS and all(abs(int(x) - y) > 2.5 for y in study):
                return int(x)
    return None


def names_transformer(text: str, v: float, name: bool = False, ph: int = 3):
    """What makes this board a transformer, or None. A transformer word not right after feeds, feeding, serves,
    serving, or supplies; a voltage that is not the study's or its line-to-neutral ("120/208 panel" on a 480 V study);
    and on the name, a tag: TX, XF, XFR, or XFMR then a dash or a number. A kVA size alone is a load."""
    if name:
        m = XF_TAG_RE.match(text)
        if m:
            return f"the tag {text.strip()!r}"
    for m in XF_WORD_RE.finditer(text):
        if not _after_feed_word(KVA_RE.sub(" ", text[:m.start()]), len(KVA_RE.sub(" ", text[:m.start()])),
                                right_before=True):
            return f"the word {m.group(0)!r}"
    other = _other_voltage(KVA_RE.sub(" ", text), v, ph)
    if other is not None:
        return f"a voltage from another system than this study's, {other} V"
    return None


def _flatten(buses, parent, depth, out, v, ph=3):
    if not isinstance(buses, list):
        raise ValueError("'buses' and every 'children' should be a list of boards.")
    for b in buses:
        if not isinstance(b, dict):
            raise ValueError("Each board should be an object with a name and a feeder.")
        label = b.get("name") if dict.__contains__(b, "name") else len(out) + 1
        _refuse_keys(b, BUS_KEYS, f" on board {label}")
        raw_name = b.get("name")
        if raw_name is None or (isinstance(raw_name, str) and not raw_name.strip()):
            raise ValueError(f"Missing input: name for board {len(out) + 1}. A blank name is refused. Ask for the "
                             "board's name off the drawings, like MDP or LP-2A.")
        name = str(need(b, "name", str)).strip()
        desc = str(b.get("description")).strip() if given(b, "description") else ""
        for said, is_name in ((name, True), (desc, False)):
            why = names_transformer(said, v, is_name, ph) if said else None
            if why and why.startswith("a voltage"):
                raise ValueError(f"Board {name!r} gives {why} ({said!r}). {VOLT_OTHER}")
            if why:
                raise ValueError(f"Board {name!r} names a transformer ({said!r}: {why}). A transformer below the main "
                                 "ends this study: everything below it is at another voltage, with its own amps, drop, "
                                 "and fault current. Stop this tree at the board that feeds the transformer, and run "
                                 "that transformer as its own study. If this board only feeds a transformer, say so in "
                                 "its description, like \"feeds XFMR T-2\".")
        single = ph == 1 or (given(b, "phase") and phase_of(b.get("phase"), "phase") == 1)
        ln = is_line_to_neutral(desc + " " + name, v, ph) if single else None
        if ln == "voltage":
            raise ValueError(f"Board {name!r} is a single-phase board whose words name only {ln_voltage(v, ph)} V, the "
                             f"line-to-neutral voltage ({desc or name!r}). If this board is on two hot wires, leave the "
                             f"voltage out or give both, like {ln_voltage(v, ph)}/{fmt(v)}. If it is on one hot and the "
                             "neutral, it is not worked here: the amps and the drop are worked at the line-to-neutral "
                             "voltage.")
        if ln:
            raise ValueError(f"Board {name!r} is described as a two-wire, line-to-neutral board ({desc or name!r}). "
                             "This study works a single-phase board on two hot wires at the study's voltage. A board "
                             "on one hot and the neutral carries more amps and drops more, and is not worked here. "
                             "Work it by hand at the line-to-neutral voltage, or leave it off and say so.")
        fd = b.get("feeder")
        kind = _bus_kind(fd)
        if kind is not None:
            pass
        elif isinstance(fd, dict):
            _refuse_keys(fd, FEEDER_KEYS, f" in the feeder to {name}")
            kind = "wire"
        elif isinstance(fd, str) and fd.strip():
            raise ValueError(f"The feeder to {name} is {fd!r}. A feeder is the wire (length_ft, material, size, "
                             "conduit, sets), or \"close coupled\" (also bused, bus) for gear bolted together, or "
                             "\"busway\" (also bus duct) for a run of busway. Ask.")
        else:
            raise ValueError(f"Missing input: feeder for board {name}. Ask for its length one way, copper or aluminum, "
                             "size, sets, and the raceway, or whether it is close coupled or fed by busway. Do not "
                             "guess.")
        tap = b.get("feeder_is_tap")
        if tap is not None and not isinstance(tap, bool):
            raise ValueError(f"feeder_is_tap on {name} is {tap!r}. It is true or false: is this feeder a tap?")
        node = {"name": name, "desc": desc, "bus": b, "parent": parent, "depth": depth, "children": [],
                "kind": kind, "tap": (tap if tap is not None else
                                      bool(TAP_RE.search(NOT_TAP_RE.sub(" ", desc + " " + name))))}
        idx = len(out)
        out.append(node)
        if parent is not None:
            out[parent]["children"].append(idx)
        _flatten(b.get("children") or [], idx, depth + 1, out, v, ph)


def _pf(b: dict, name: str) -> float:
    pf = need(b, "load_pf", float, positive=True)
    if not PF_RANGE[0] <= pf <= PF_RANGE[1]:
        raise ValueError(f"Power factor on {name} is {fmt(pf, 4)}. It is a decimal, 0.5 to 1: 85 percent is 0.85. Ask.")
    return pf


LOAD_KEYS = ("load_amps", "load_kva", "load_kw")


def _board_phase(b: dict, name: str, src_ph: int, needs: bool) -> int:
    if src_ph == 1:
        if given(b, "phase") and phase_of(b.get("phase"), "phase") != 1:
            raise ValueError(f"Board {name} is given as three-phase, but the source is single-phase. Read it back.")
        return 1
    if not given(b, "phase"):
        if needs:
            raise ValueError(f"Missing input: phase for {name}. Ask whether {name} is a three-phase board, on three "
                             "hot wires, or a single-phase board on two of them: 3 or 1. On a three-phase source every "
                             "board that gives a load or lists motors needs it: a load in kVA or kW turns into "
                             "different amps, and the drop on every feeder that load passes through is different.")
        return 3
    return phase_of(b.get("phase"), "phase")


def _board_load(r: Result, b: dict, name: str, v: float, bph: int):
    """(amps, power factor or None, the key, the number the user gave, a load was given)."""
    keys = [k for k in LOAD_KEYS if given(b, k)]
    if len(keys) > 1:
        raise ValueError(f"The load on {name} was given more than one way ({', '.join(keys)}). Give one: amps, kVA, "
                         "or kW with its power factor. Ask which is right.")
    pf = _pf(b, name) if given(b, "load_pf") else None
    if not keys:
        return 0.0, pf, None, None, False
    k = keys[0]
    if k == "load_amps":
        a = need(b, "load_amps", float, minimum=0)
        if a > LOAD_AMPS_MAX:
            raise ValueError(f"The load on {name} is {fmt(a)} A, over {fmt(LOAD_AMPS_MAX)} A. Read it back. Ask.")
        return a, pf, k, a, True
    said = need(b, k, float, minimum=0)
    if said > LOAD_KVA_MAX:
        raise ValueError(f"The load on {name} is {fmt(said)} {'kVA' if k == 'load_kva' else 'kW'}, over "
                         f"{fmt(LOAD_KVA_MAX)}. Read it back: is it in VA or W? Ask.")
    vk = v * SQRT3 if bph == 3 else v
    vk_txt = f"{fmt(v)} x 1.732" if bph == 3 else fmt(v)
    word = "three-phase board" if bph == 3 else "single-phase board"
    if k == "load_kva":
        a = said * 1000.0 / vk
        r.step(f"Load on {name}, from kVA, {word}", f"A = kVA x 1000 / ({'V x 1.732' if bph == 3 else 'V'})",
               f"{fmt(said)} x 1000 / ({vk_txt})", f"{fmt(a)} A")
    else:
        if pf is None:
            raise ValueError(f"Missing input: load_pf for {name}. A load in kW needs its power factor to turn into "
                             "amps, and a guess runs the amps low. Ask for it, or give the load in amps or kVA.")
        a = said * 1000.0 / (vk * pf)
        r.step(f"Load on {name}, from kW, {word}", f"A = kW x 1000 / ({'V x 1.732' if bph == 3 else 'V'} x PF)",
               f"{fmt(said)} x 1000 / ({vk_txt} x {fmt(pf, 3)})", f"{fmt(a)} A")
    return a, pf, k, said, True


def _drop_column(words: str) -> str:
    """'steel', 'pvc', 'other', or 'overhead', for the drop, from the kind the pack's one reader (methods.resolve)
    gives the word. Steel raceway (coated rigid included) takes the steel column, a nonmetallic raceway the PVC
    column, open overhead wire is not worked, and every other kind is 'other'."""
    m = methods.resolve(words, "conduit")
    if m.kind == "OVERHEAD":
        return "overhead"
    if m.kind in methods.METAL_RIGID:
        return "steel"
    if m.kind in methods.NONMETALLIC_RACEWAY:
        return "pvc"
    return "other"


def pct_txt(pct: float) -> str:
    """A percent with enough digits to show which side of a line it is on (core.edge_pct)."""
    return edge_pct(pct)


def _and(names) -> str:
    names = list(names)
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def _band(pct: float, is_sum: bool, low_band: bool = True, single=None, motors_only: bool = False):
    """(state, words) for a loading percent. Over 100 fails on a board's own load. On a sum of two or more boards the
    largest single board's own load is a floor: over 100 on its own fails, however many boards are added to it; only
    then does the sum get over 100 up to 125 as MARGINAL, over 125 FAIL. low_band False drops the 80 to 100 MARGINAL
    band (the transformer). single is (percent, board name) of the largest own load at or below this point."""
    p = pct_txt(pct)
    if is_sum and single is not None and single[0] > 100.0 + 1e-9:
        return "fail", (f"Over 100 percent ({p}). {single[1]}'s own load alone is {pct_txt(single[0])} percent, over "
                        "the line however many boards are added to it.")
    if pct > 100.0 + 1e-9:
        if is_sum and pct <= SUM_CAP + 1e-9:
            return "marginal", f"MARGINAL. {p} percent, over 100 on a sum of boards, {SUM_WORDS}."
        return "fail", (f"Over 100 percent ({p}), " + ("over 125 on a sum of boards." if is_sum else
                                                       "on the board's own load."))
    if low_band and pct >= LOAD_MARGINAL - 1e-9:
        tail = ("If this load already counts the largest motor at 125 percent, it is within the rating. If it does "
                "not, run motor-circuit." if motors_only else
                "If this load already counts its continuous part at 125 percent, it is within the rating. If it does "
                "not, run continuous-load with the continuous part.")
        return "marginal", f"MARGINAL. {p} percent, 80 to 100. " + tail
    return "ok", f"{p} percent" + (", under the 80 percent line." if low_band else ", at or under nameplate.")


def _give(names) -> str:
    return "Give its load." if len(names) == 1 else "Give their loads."


RANK = {"ok": 0, "marginal": 1, "fail": 2}


def _silent_mark(st: str, words: str, st_hi: str, lo: str, hi: str, sil: list, unb: list):
    """A point with a silent board below it. With a bound for each (its breaker, or its feeder at the terminal
    column), the point is worked again with them at that figure: the same state, no mark; worse, MARGINAL with both
    figures. A silent board with no bound marks the point as a lower limit. A failure stays a failure.
    Returns (state, words, marked)."""
    if unb:
        names = unb + [x[0] for x in sil]
        note = f"At least {lo}. No load was given for {_and(names)}. {_give(names)}"
    elif sil and RANK[st_hi] > RANK[st]:
        names = [x[0] for x in sil]
        note = (f"At least {lo}, and up to {hi} with " + _and(f"{a} {b}" for a, b in sil) +
                f". No load was given for {_and(names)}. {_give(names)}")
    else:
        return st, words, False
    if st == "ok":
        return "marginal", "MARGINAL. " + words + " " + note, True
    return st, words + " " + note, st == "marginal"


def _no_load_label(lo: str, sil: list, unb: list) -> str:
    return f"at least {lo}, no load given for {_and(unb + [x[0] for x in sil])}"


def _worst(states):
    for s in ("fail", "marginal", "ok"):
        if s in states:
            return s
    return None


def _breaker_checks(r: Result, n: dict) -> list:
    """Load against the breaker, and the feeder against the breaker. Returns the states it found."""
    marked = n["marked"]
    brk = n["brk"]
    if brk is None:
        return []
    f = n["f"]
    states = []
    if n["loaded"]:
        pct = n["i"] / brk * 100.0
        st, words = _band(pct, n["is_sum"], single=(n["own_max"][0] / brk * 100.0, n["own_max"][1]),
                          motors_only=n["motors_only"])
        if st == "ok":
            words = f"{pct_txt(pct)} percent of the breaker rating, under the 80 percent line."
        st_hi = _band(n["i_hi"] / brk * 100.0, n["is_sum_hi"],
                      single=(n["own_max"][0] / brk * 100.0, n["own_max"][1]))[0]
        base = st
        st, words, marked = _silent_mark(st, words, st_hi, f"{fmt(n['i'])} A", f"{fmt(n['i_hi'])} A", n["sil"],
                                         n["sil_unb"])
        name = f"{n['name']} load on its breaker: {fmt(n['i'])} A on {article(fmt(brk))} A breaker ({pct_txt(pct)}%)"
        states.append(st)
        r.check(name, st != "fail", words)
        if st == "marginal":
            n["margs"].append(_no_load_label(f"{fmt(n['i'])} A", n["sil"], n["sil_unb"]) if marked and base == "ok"
                              else "breaker load")
        elif st == "fail":
            n["fails"].append("breaker load")
    if n["kind"] != "wire":
        r.step(f"Feeder against the breaker on {n['name']}", "close coupled or busway: no wire for the breaker to "
               "protect here", "", "not checked")
        return states
    r.use_table("standard_ocpd")
    col = n["col"]
    col_txt = col.replace("C", " C")
    amp = n["amp"]
    r.step(f"Feeder ampacity against the breaker on {n['name']}",
           "table ampacity at the terminal column x sets; 100 A and under, and #1 and smaller on any breaker, is "
           "60 C unless marked 75 C",
           f"{col_txt} column, {fmt(amp / f['sets'])} x {f['sets']}" + (", terminals marked 75 C" if marked else "")
           + (", lug marked 60 C only" if n["only60"] else ""),
           f"{fmt(amp)} A")
    lim = tables.small_limit(f["m"], f["s"]) if f["sets"] == 1 else None
    if lim is not None:
        r.use_table("small_conductor_ocpd_limit" + ("_al" if f["m"] == "al" else ""))
    cname = f"{n['name']} feeder protected by its breaker: {fmt(amp)} A feeder at {col_txt} on {article(fmt(brk))} A breaker"
    def over(words: str) -> None:
        if n["m_through"] > 0:
            # A motor feeder's device has a limit too: 3 x the largest motor's full-load amps (the largest column of
            # the motor table for a device on a feeder) plus every other motor and the rest of the load through this
            # feeder, the boards below included (believed to match 430.62 and 430.63). Motors given as one figure in
            # amps count as one motor. Up to 4 x the largest plus the rest is MARGINAL when the largest motor is 100 A
            # or less: an inverse time breaker may go to 400 percent when the smaller one will not start it (believed
            # to match 430.52(C)(1) Exception 2, carried into 430.62).
            big = n["m_largest"]
            bound = n["i"] + 2.0 * big
            bound4 = n["i"] + 3.0 * big if big <= 100.0 + 1e-9 else None
            # Motors given in amps do not say how big the largest is: it may be 100 A or less at 4 times, with the
            # rest beside it. The upper bound is the larger of the two readings; a FAIL only over it.
            upper = None
            if n["m_unsized"] > 0 and big > 100.0 + 1e-9:
                upper = n["i"] + 300.0
                if upper <= bound + 1e-9:
                    upper = None
            r.step(f"Motor feeder bound on {n['name']}", "3 x the largest motor fed through this feeder + the other "
                   "motors + the rest of the load (believed to match 430.62 and 430.63); 4 x when the largest motor is "
                   "100 A or less (430.52(C)(1) Exception 2). A coarse bound: run motor-feeder for the exact figure",
                   f"3 x {fmt(big)} + {fmt(n['i'] - big)}",
                   f"{fmt(bound)} A" + (f", {fmt(bound4)} A at 4 times" if bound4 else "") +
                   f" against {article(fmt(brk))} A breaker")
            silent = n["silent_below"]  # the motor bound with an unknown load below is a lower limit
            if brk > bound + 1e-9 and silent:
                states.append("marginal")
                n["margs"].append("breaker over feeder, motors, bound a lower limit")
                r.check(cname, True, "MARGINAL. " + words + f" With motors fed through this feeder, the motor feeder "
                        f"bound is at least {fmt(bound)} A: 3 x the largest motor's {fmt(big)} A plus the rest of the "
                        f"load (believed to match 430.62 and 430.63). No load was given for {_and(silent)}. "
                        f"{_give(silent)} Then run motor-feeder for the exact figure.")
                return
            if brk <= bound + 1e-9:
                states.append("marginal")
                n["margs"].append("breaker over feeder, motors")
                r.check(cname, True, "MARGINAL. " + words + f" With motors fed through this feeder, a breaker larger "
                        f"than its feeder is MARGINAL up to the motor feeder bound, {fmt(bound)} A here: 3 x the "
                        f"largest motor's {fmt(big)} A plus the rest of the load (believed to match 430.62 and 430.63). "
                        "Run motor-feeder for the exact figure.")
                return
            if bound4 is not None and brk <= bound4 + 1e-9:
                states.append("marginal")
                n["margs"].append("breaker over feeder, motors, up to 400 percent")
                r.check(cname, True, "MARGINAL. " + words + f" The breaker is over the 3 times motor feeder bound, "
                        f"{fmt(bound)} A, and within {fmt(bound4)} A, 4 x the largest motor's {fmt(big)} A plus the "
                        "rest. An inverse time breaker may go to 400 percent for a motor of 100 A or less when the "
                        "smaller one will not start it (believed to match 430.52(C)(1) Exception 2, carried into "
                        "430.62). Run motor-feeder for the exact figure.")
                return
            if upper is not None and brk <= upper + 1e-9:
                states.append("marginal")
                n["margs"].append("breaker over feeder, motors in amps")
                r.check(cname, True, "MARGINAL. " + words + f" The breaker is over the 3 times motor feeder bound, "
                        f"{fmt(bound)} A, taking the {fmt(n['m_unsized'])} A of motors given in amps as one motor. "
                        f"Given in amps, the largest motor is not known: if it is 100 A or less, at 4 times with the "
                        f"rest beside it, the bound is {fmt(upper)} A, and the breaker is within it (believed to match "
                        "430.52(C)(1) Exception 2, carried into 430.62). Give the motors as a list of horsepower, and "
                        "run motor-feeder for the exact figure.")
                return
            if upper is not None:
                states.append("fail")
                n["fails"].append("breaker")
                r.check(cname, False, words + f" The breaker is over the upper bound for motors whose sizes were not "
                        f"given, {fmt(upper)} A: the {fmt(n['m_unsized'])} A of motors given in amps, with the largest "
                        f"taken at 100 A at 4 times and the rest beside it, is {fmt(n['m_unsized'])} + 300 = "
                        f"{fmt(n['m_unsized'] + 300.0)} A, plus {fmt(n['i'] - n['m_unsized'])} A of other load "
                        "(believed to match 430.52(C)(1) Exception 2, carried into 430.62). It fails whatever the "
                        "motors' sizes.")
                return
            states.append("fail")
            n["fails"].append("breaker")
            r.check(cname, False, words + f" The motors fed through this feeder do not cover it: the motor feeder "
                    f"bound is {fmt(bound)} A, 3 x the largest motor's {fmt(big)} A plus the rest of the load "
                    "(believed to match 430.62 and 430.63)" + (f", and {fmt(bound4)} A at 400 percent" if bound4 else
                                                              ", and its largest motor is over 100 A, so 400 percent "
                                                              "does not apply") +
                    ". The breaker is over it.")
        else:
            states.append("fail")
            n["fails"].append("breaker")
            r.check(cname, False, words)

    if lim is not None and brk > lim + 1e-9:
        over(f"The small-conductor rule caps {f['s']} {'aluminum' if f['m'] == 'al' else 'copper'} at {lim} A "
             "(believed to match 240.4(D)). Smaller breaker or bigger wire.")
    elif amp + 1e-9 >= brk:
        states.append("ok")
        r.check(cname, True, f"{fmt(amp)} A at the {col_txt} column is at or above the {fmt(brk)} A breaker.")
    elif n.get("tap"):
        states.append("fail")
        n["fails"].append("breaker")
        r.check(cname, False, f"{fmt(amp)} A at the {col_txt} column is under the {fmt(brk)} A device at the tap's "
                "end. A tap conductor does not get the next size up (believed to match 240.21(B), which rules out "
                "240.4(B) for taps). Bigger wire or a smaller device. The tap rules themselves, its length and its "
                "size against the device upstream, are not checked here.")
    else:
        nxt = tables.next_standard_ocpd(amp)
        limit = tables.next_size_up_limit()
        r.use_table("next_size_up_rule")
        if brk <= limit + 1e-9 and abs(nxt - brk) < 1e-9 and nxt > amp + 1e-9:
            states.append("ok")
            r.check(cname, True,
                    f"{fmt(brk)} A is the next standard size above {fmt(amp)} A and is {fmt(limit)} A or less, believed "
                    "to match 240.4(B). That rule has conditions (not a multioutlet branch circuit for cord-and-plug "
                    "loads). Check them.")
            r.step(f"Next size up on {n['name']}",
                   f"next standard rating above the feeder ampacity, only at {fmt(limit)} A and under",
                   f"next above {fmt(amp)} A", f"{nxt} A")
        else:
            why = (f"{fmt(brk)} A is over {fmt(limit)} A, so the next-size-up allowance does not apply (believed to "
                   "match 240.4(B))." if brk > limit else
                   f"The most the next-size-up allowance gives is {nxt} A (believed to match 240.4(B)).")
            amp75 = tables.ampacity(f["m"], f["s"], "75C") * f["sets"]
            ok75 = amp75 + 1e-9 >= brk or (brk <= limit + 1e-9 and amp75 not in tables.TABLES["standard_ocpd"][
                "values"]["ratings"] and tables.next_standard_ocpd(amp75) >= brk - 1e-9)
            if (col == "60C" and n["marked"] is None and not n["only60"] and n["m_through"] <= 0 and ok75):
                # Round three: the lug marking was not said, and it decides this (rule 33): MARGINAL, with the question.
                states.append("marginal")
                n["margs"].append("feeder against its breaker, lugs not read")
                r.check(cname, True, f"MARGINAL. Read the lugs on the breaker and the panel: 60 C or 75 C? Not said, "
                        f"the feeder is held to 60 C, {fmt(amp)} A, and {why[0].lower() + why[1:]} Marked 75 C, it is "
                        f"{fmt(amp75)} A and the {fmt(brk)} A breaker protects it (believed to match 110.14(C)(1)(a) "
                        "and 240.4(B)). Give terminals_marked_75c.")
                return states
            over("The breaker is bigger than the feeder can be protected by. " + why +
                 " Bigger wire, more sets, or a smaller breaker.")
    return states


CLOSE = {"length": 0.0, "bus": True, "r_low": 0.0, "r_high": 0.0, "x": 0.0, "small_parallel": False,
         "sets": 1, "m": None, "s": None, "amp75": None}


def _fla_of(src_in: dict, ph: int, v: float) -> float:
    """The transformer's full-load amps, read ahead of source() for the motor rule. source() checks the kVA itself."""
    kva = need(src_in, "transformer_kva", float, positive=True)
    return kva * 1000.0 / (v * SQRT3) if ph == 3 else kva * 1000.0 / v


def _mult_of(src_in: dict) -> float:
    """The motor multiplier the user gave, or the table's 4. source() checks its range itself."""
    if given(src_in, "motor_multiplier"):
        return max(4.0, need(src_in, "motor_multiplier", float, positive=True))
    return float(tables.TABLES["motor_contribution_multiplier"]["values"]["times connected motor full-load amps"])


@register("one-line-study", "Fault current, feeder loading, and voltage drop at every board on a one-line.", EXAMPLE,
          TALK, contract=True)
def one_line_study(inputs: dict) -> Result:
    _refuse_keys(inputs, TOP_KEYS, "")
    local_codes.uses(services=True, circuit="power")
    src_in = inputs.get("source")
    if not isinstance(src_in, dict):
        raise ValueError("Missing input: source. Ask for single-phase or three-phase, the transformer kVA, "
                         "secondary volts, percent impedance, and the main's ampere rating.")
    _refuse_keys(src_in, SOURCE_KEYS, " in the source")
    buses_in = inputs.get("buses")
    if not buses_in:
        raise ValueError("Missing input: buses. Ask for the first board the transformer feeds and its feeder.")
    r = Result("one-line-study", "One-line study", inputs, {})
    for line in SAID_OUT_LOUD:
        r.warn(line)
    ph0 = source_phase(src_in)
    v0 = _volts(src_in, ph0)
    nodes: list = []
    _flatten(buses_in, None, 0, nodes, v0, ph0)
    tname = str(src_in.get("name") or "Transformer").strip()
    refuse_reserved([n["name"] for n in nodes], "board")
    unique_names([tname] + [n["name"] for n in nodes], "board")
    r.use_table("one_line_lines")

    # 1. Each board's own load: the calculated load plus its motors. Read before the source, for the motor rule.
    pf_defaulted = []
    for n in nodes:
        b = n["bus"]
        n["motor"] = (motor_amps(r, b, n["name"], v0, ph0)
                      if (given(b, "motor_load_amps") or given(b, "motors_hp")) else None)
        m = float(n["motor"]) if n["motor"] is not None else 0.0
        some_load = any(given(b, k) and need(b, k, float, minimum=0) > 0 for k in LOAD_KEYS)
        n["bph"] = _board_phase(b, n["name"], ph0, some_load or m > 0)
        if n["bph"] == 1 and ph0 == 3 and given(b, "motors_hp"):
            raise ValueError(f"Motors on {n['name']} were given in horsepower, and {n['name']} is a single-phase board. "
                             "The motor table here is three-phase only: a single-phase motor draws far more for its "
                             "horsepower. Give the motors' full-load amps off the nameplates as motor_load_amps. Ask.")
        load, pf, lkey, said, load_given = _board_load(r, b, n["name"], v0, n["bph"])
        n["own"] = load + m
        n["own_pf"] = pf if n["own"] > 0 else None
        a = n["parent"]
        while a is not None and ph0 == 3 and n["bph"] == 3:
            if nodes[a]["bph"] == 1:
                raise ValueError(f"Board {n['name']} is three-phase, and it is below {nodes[a]['name']}, a single-phase "
                                 "board on two hot wires. A three-phase board needs three. Ask which board feeds "
                                 f"{n['name']}.")
            a = nodes[a]["parent"]
        # A board that lists motors has given its load: its load is its motors.
        n["load_given"] = load_given or m > 0
        n["has_motors"] = m > 0
        n["motor_amps"] = m
        if n["motor"] is not None:
            r.step(f"Own load on {n['name']}", "the calculated load plus the motors on this board",
                   f"{fmt(load)} A + {fmt(m)} A of motors", f"{fmt(n['own'])} A")
        if n["own"] > 0 and n["own_pf"] is None:
            pf_defaulted.append(n["name"])
            r.step(f"Power factor on {n['name']} (none given)",
                   "worked at the power factor that gives the most drop on each feeder it passes through: R x cos + "
                   "X x sin = square root of (R squared + X squared)", "", "the worst case on each feeder")

    # 2. Loads summed from the bottom up, straight across. Three-phase and single-phase amps are kept apart, and the
    #    amps with a power factor apart from the ones with none.
    for n in reversed(nodes):
        kids = [nodes[c] for c in n["children"]]
        known = n["own_pf"] is not None
        three = n["bph"] == 3 and ph0 == 3
        own = n["own"]
        n["k3"] = (own if known and three else 0.0) + sum(k["k3"] for k in kids)
        n["k1"] = (own if known and not three else 0.0) + sum(k["k1"] for k in kids)
        n["u3"] = (own if not known and three else 0.0) + sum(k["u3"] for k in kids)
        n["u1"] = (own if not known and not three else 0.0) + sum(k["u1"] for k in kids)
        n["w"] = (own * n["own_pf"] if known else 0.0) + sum(k["w"] for k in kids)
        n["i"] = n["k3"] + n["k1"] + n["u3"] + n["u1"]
        n["ik"] = n["k3"] + n["k1"]
        n["pf"] = n["w"] / n["ik"] if n["ik"] > 0 else None
        n["loaded"] = n["i"] > 0
        n["nboards"] = (1 if own > 0 else 0) + sum(k["nboards"] for k in kids)
        n["is_sum"] = n["nboards"] > 1
        n["motors_below"] = n["has_motors"] or any(k["motors_below"] for k in kids)
        n["m_through"] = n["motor_amps"] + sum(k["m_through"] for k in kids)
        n["m_largest"] = max([float(getattr(n["motor"], "largest", n["motor_amps"])) if n["motor"] is not None
                              else 0.0] + [k["m_largest"] for k in kids])
        n["m_unsized"] = (float(getattr(n["motor"], "unsized", 0.0)) if n["motor"] is not None else 0.0) + \
            sum(k["m_unsized"] for k in kids)
        n["motors_only"] = n["i"] > 0 and abs(n["m_through"] - n["i"]) < 1e-9
        # The largest single board's own load at or below this point: a floor under the sum.
        n["own_max"] = max([(own, n["name"])] + [k["own_max"] for k in kids], key=lambda x: x[0])
        # A board with nothing below it that gave no load and no motors is silent: its load is unknown, not zero.
        n["silent"] = not kids and not n["load_given"]
        n["silent_below"] = ([n["name"]] if n["silent"] else []) + [x for k in kids for x in k["silent_below"]]
        if kids and not n["load_given"]:
            r.step(f"Own load on {n['name']} (none given)", "a board with boards below it and no load of its own is "
                   "taken as carrying only what is below it", "", "0 A of its own")
    total = sum(n["i"] for n in nodes if n["parent"] is None)
    job_sum = sum(n["nboards"] for n in nodes if n["parent"] is None) > 1
    roots = [n for n in nodes if n["parent"] is None]
    job_max = max((n["own_max"] for n in roots), key=lambda x: x[0])
    job_silent = [x for n in roots for x in n["silent_below"]]
    job_motors_only = total > 0 and abs(sum(n["m_through"] for n in roots) - total) < 1e-9
    if job_silent:
        r.step("Boards that gave no load", "a board with nothing below it, no load, and no motors: its load is "
               "unknown, so every load and drop above it is a lower limit", "", ", ".join(job_silent))

    # 3. Motors for the fault, compared by the current they feed in.
    motors = [n["motor"] for n in nodes if n["motor"] is not None]
    src_has_m = given(src_in, "motor_load_amps") or given(src_in, "motors_hp")
    silent = [n["name"] for n in nodes if n["motor"] is None]
    bus_motors = motors if motors else None
    held = None
    full_motor_fallback = False
    if silent and not src_has_m:
        fla0 = _fla_of(src_in, ph0, v0)
        mult0 = _mult_of(src_in)
        no_load = [n["name"] for n in nodes if not n["load_given"]]
        every_load = not no_load
        whole = min(fla0, total) if every_load else fla0
        listed_big = sum(getattr(x, "big", 0.0) for x in motors)
        board_isc = fc._fed(MotorAmps(sum(float(x) for x in motors), listed_big), mult0, max(6.0, mult0)) \
            if motors else 0.0
        # Held to the job's load, the motors of 50 hp or more that are listed still feed in at 6 times.
        held_big = min(listed_big, whole) if whole < fla0 - 1e-9 else 0.0
        # Only the listed amp totals have unknown motor sizes. Keep their heavy-end
        # comparison without counting a silent board or a known large motor twice.
        unsized = sum(x.unsized for x in motors)
        held_m = MotorAmps(whole, held_big, unsized=min(unsized, whole - held_big))
        whole_isc = fc._fed(held_m, mult0, max(6.0, mult0))
        use_boards = board_isc > whole_isc + 1e-9
        big_txt = (f"{max(6.0, mult0):g} x {fmt(held_m.big)} + {mult0:g} x {fmt(whole - held_m.big)}" if held_m.big > 0
                   else f"{fmt(whole)} A x {mult0:g}")
        r.step("Motors for the fault, with boards that gave nothing",
               "no motor figure at the source and some boards silent about motors: the whole transformer is counted"
               + (", held to the job's whole load since every board gave its load (a board's listed motors are its "
                  "load), with listed motors of 50 hp or more at 6 times" if every_load else
                  ". It is not held to the job's load, because no load was given for " + ", ".join(no_load))
               + "; or the boards' motors when they feed more. Compared by the current fed in. Silent about motors: "
               + ", ".join(silent),
               f"boards feed {fmt(board_isc)} A against the whole transformer, {big_txt} = {fmt(whole_isc)} A",
               "the boards' motors" if use_boards else
               ("the whole transformer, held to the job's whole load" if whole < fla0 - 1e-9 else
                "the whole transformer"))
        if not use_boards:
            if whole < fla0 - 1e-9:
                held = whole
                bus_motors = [held_m]
            else:
                full_motor_fallback = bool(motors)
        if motors:
            r.warn("Motors were given on some boards and not on " + ", ".join(silent) + ", with none at the source. "
                   "Silence is never read as no motors: " + ("the boards' motors feed more, so they were used."
                   if use_boards else "the worked estimate uses the transformer current limited to the known load."
                   if held is not None else "the worked estimate uses the transformer full-load current.") + " Give "
                   "motor_load_amps on every board (0 where there are none), or one total at the source.")
    src = source(r, src_in, bus_motors, full_motor_fallback=full_motor_fallback)
    if held is not None:
        src["motor_note"] = ", the whole transformer held to the job's whole load (every board gave its load)"
        src["motor_defaulted"] = True
        src["nomotor_src"] = dict(src, motor_isc=0.0, utility_doubt=False, motor_defaulted=False, inf_src=None)
    v = src["v"]

    # 4. Feeders and fault current, top down.
    tdev = device_type(src_in, "terminals_device_type", r, tname)
    given_t = rating(src_in, "terminals_rating", tdev, r, tname)
    rated_t, pairs_t = fc.rating_at_voltage(r, src_in.get("terminals_device_type"), given_t, src, tname)
    tp = point(r, src, tname, 0.0, 0.0, 0.0, rated_t, tdev, terminals=True)
    tp.update(dev_words=src_in.get("terminals_device_type"), dev_pairs=pairs_t,
              rating_from_words=given_t if rated_t != given_t else None)
    for n in nodes:
        b = n["bus"]
        fd = b.get("feeder")
        above = tname if n["parent"] is None else nodes[n["parent"]]["name"]
        if n["kind"] == "wire":
            f = feeder(r, fd, n["name"], src)
            words = fc.conduit(fd)[2]
            col = _drop_column(words)
            f["drop_col"] = col
            if col == "overhead":
                f["R_vd"] = f["X_vd"] = None
                r.step(f"Drop column for the feeder to {n['name']}: open overhead wire",
                       f"\"{words}\" is open overhead wire, with two to three times the reactance of any column here: "
                       "the drop on this feeder is not worked, and the drop here and below is MARGINAL", "",
                       "not worked")
            else:
                tcol = "steel" if col in ("steel", "other") else "pvc"
                R, X = tables.impedance(f["m"], f["s"], tcol)
                if col == "other":
                    f["R_vd"], f["X_vd"] = R * R_RAISE, X
                    r.step(f"Drop column for the feeder to {n['name']}: \"{words}\"",
                           "neither steel nor PVC: the steel column with R raised 15 percent (aluminum conduit runs "
                           "about 10 to 14 percent over steel in R at the large sizes); the fault takes its own column, "
                           "by the fault-current page", f"steel R {R} x {R_RAISE:g}, X {X}",
                           f"R {f['R_vd']:.4f}, X {X} per 1000 ft")
                else:
                    f["R_vd"], f["X_vd"] = R, X
                    r.step(f"Drop column for the feeder to {n['name']}: \"{words}\"",
                           ("names steel" + (", a PVC coating included" if methods.resolve(words, "conduit").coated else "")
                            if col == "steel" else "plain PVC") + f": the {'steel' if col == 'steel' else 'PVC'} "
                           "column for the drop; the fault takes its own column, by the fault-current page",
                           f"R {R}, X {X} per 1000 ft", f"{'steel' if col == 'steel' else 'PVC'} column for the drop")
            n["f"] = f
        else:
            n["f"] = dict(CLOSE, label="close coupled" if n["kind"] == "close" else "busway, drop not worked",
                          drop_col="busway" if n["kind"] == "busway" else None)
            r.step(f"Feeder to {n['name']}: " + ("close coupled" if n["kind"] == "close" else "busway"),
                   (f"bolted to {above}: no impedance, so the fault here is the fault at {above}; no loading or drop "
                    "check" if n["kind"] == "close" else
                    "a run of busway: no impedance for the fault, which leans high; its own drop is not worked and its "
                    "ampere rating is not an input, so its loading is not checked and the drop here and below is "
                    "MARGINAL"), f"feeder: {fd}", "0 ohms")
        up = (0.0, 0.0, 0.0) if n["parent"] is None else nodes[n["parent"]]["fz"]
        n["fz"] = (up[0] + n["f"]["r_low"], up[1] + n["f"]["r_high"], up[2] + n["f"]["x"])
        dev = device_type(b, "device_type", r, n["name"])
        given_b = rating(b, "interrupting_rating", dev, r, n["name"])
        rated_b, pairs_b = fc.rating_at_voltage(r, b.get("device_type"), given_b, src, n["name"])
        n["p"] = point(r, src, n["name"], *n["fz"], rated_b, dev, fed_from=above)
        n["p"].update(dev_words=b.get("device_type"), dev_pairs=pairs_b,
                      rating_from_words=given_b if rated_b != given_b else None)
        n["marked"], n["only60"] = terminal_marking(b)
        if given(b, "breaker_amps"):
            brk = need(b, "breaker_amps", float, positive=True)
            if not BREAKER_RANGE[0] <= brk <= BREAKER_RANGE[1]:
                raise ValueError(f"The breaker feeding {n['name']} is {fmt(brk, 4)} A, outside 15 to 6,000 A. Give its "
                                 "ampere rating off the label. Ask.")
            n["brk"] = brk
        else:
            n["brk"] = None

    chi_lines = fc.chicago_methods(r, [(n["name"], n["bus"]["feeder"].get("conduit")) for n in nodes
                                       if n["kind"] == "wire"])
    chi_lines.update(fc.chicago_service(r, src_in, src["main"]))

    # 5. A board in the wrong place: its feeder carries more than the feeder above it, or its breaker is larger than
    #    the breaker above it. That is ordinary when a far panel's feeder was upsized for drop, so it is worked as a
    #    bound: the board fed from the transformer's terminals over its own feeder, the most it can see wherever it is
    #    really fed from. The same for every board below it. A worse state on the bound is MARGINAL. Close-coupled
    #    gear and busway are looked through.
    for n in nodes:
        n["misplaced"], n["skip"] = [], []
        a = n["parent"]
        while a is not None and nodes[a]["kind"] != "wire":
            a = nodes[a]["parent"]
        if a is None:
            continue
        up = nodes[a]
        if n["kind"] == "wire" and n["f"]["amp75"] > up["f"]["amp75"] + 1e-9:
            n["misplaced"].append(f"the feeder to {n['name']} carries {fmt(n['f']['amp75'])} A at 75 C, more than the "
                                  f"{fmt(up['f']['amp75'])} A feeder to {up['name']} above it")
        if n["brk"] is not None and up["brk"] is not None and n["brk"] > up["brk"] + 1e-9:
            n["misplaced"].append(f"the {fmt(n['brk'])} A breaker on {n['name']} is larger than the {fmt(up['brk'])} A "
                                  f"breaker on {up['name']} above it")
        r.step(f"{n['name']} against the board above it (a board in the wrong place)",
               "a feeder carrying more, or a breaker larger, than the one above it is worked again as fed from the "
               "transformer's terminals", f"against {up['name']}",
               "larger, worked as a bound" if n["misplaced"] else "in order")
        if n["misplaced"]:
            ancs, a = [], n["parent"]
            while a is not None:
                ancs.append(a)
                a = nodes[a]["parent"]
            # Fed from the transformer's terminals over its own feeder: the most it can see wherever it is fed.
            n["skip"], n["fed_higher"] = ancs, tname
    for i, n in enumerate(nodes):
        chain, skip, moves = [], set(), []
        anc = i
        while anc is not None:
            chain.append(anc)
            anc = nodes[anc]["parent"]
        for a in reversed(chain):
            if nodes[a]["misplaced"]:
                skip.update(nodes[a]["skip"])
                above = tname if nodes[a]["parent"] is None else nodes[nodes[a]["parent"]]["name"]
                moves.append((nodes[a]["name"], nodes[a]["fed_higher"], above))
        if moves:
            gone = tuple(sum(nodes[k]["f"][key] for k in skip) for key in ("r_low", "r_high", "x"))
            fc.fed_higher_bound(r, src, n["p"], gone, moves)

    # Silent boards, worked as a bound: one cannot carry more than its breaker, or with no breaker its feeder at the
    # terminal column. With neither (close coupled or busway, no breaker), it has no bound and marks every point
    # above it as a lower limit.
    sixty = tables.TABLES["terminal_temperature_rule"]["values"]["sixty_c_at_or_under_amps"]
    for n in reversed(nodes):
        kids = [nodes[c] for c in n["children"]]
        n["sil"] = [x for k in kids for x in k["sil"]]
        n["sil_unb"] = [x for k in kids for x in k["sil_unb"]]
        n["xs3"] = sum(k["xs3"] for k in kids)
        n["xs1"] = sum(k["xs1"] for k in kids)
        n["nsil"] = sum(k["nsil"] for k in kids)
        if n["silent"]:
            cap = None
            if n["brk"] is not None:
                cap, how = n["brk"], f"at its {fmt(n['brk'])} A breaker"
            elif n["kind"] == "wire":
                f = n["f"]
                col = ("60C" if n["only60"] or (f["amp75"] <= sixty + 1e-9 and not n["marked"]) else "75C")
                cap = tables.ampacity(f["m"], f["s"], col) * f["sets"]
                how = f"at its {fmt(cap)} A feeder"
            if cap is None:
                n["sil_unb"] = [n["name"]]
                r.step(f"Bound on silent {n['name']}", "no breaker and no feeder to bound it", "", "no bound")
            else:
                n["sil"] = [(n["name"], how)]
                n["nsil"] = 1
                # With no phase given, the bound takes the worse drop factor, 2: a single-phase board.
                if n["bph"] == 3 and ph0 == 3 and given(n["bus"], "phase"):
                    n["xs3"] = cap
                else:
                    n["xs1"] = cap
                r.step(f"Bound on silent {n['name']}", "the most it can carry: its breaker, or its feeder at the "
                       "terminal column with no breaker", "", f"{fmt(cap)} A")
        n["i_hi"] = n["i"] + n["xs3"] + n["xs1"]
        n["is_sum_hi"] = n["nboards"] + n["nsil"] > 1
    total_hi = total + sum(n["xs3"] + n["xs1"] for n in roots)
    job_sum_hi = sum(n["nboards"] + n["nsil"] for n in roots) > 1
    job_sil = [x for n in roots for x in n["sil"]]
    job_unb = [x for n in roots for x in n["sil_unb"]]
    for n in nodes:
        par = None if n["parent"] is None else nodes[n["parent"]]
        ps, pu = (par["path_sil"], par["path_unb"]) if par is not None else ([], [])
        # Only a feeder on this board's own path from the source carries a silent board's load into its drop.
        mine = n["kind"] == "wire"
        n["path_sil"] = ps + [x for x in (n["sil"] if mine else []) if x not in ps]
        n["path_unb"] = pu + [x for x in (n["sil_unb"] if mine else []) if x not in pu]

    # 6. Ampacity and voltage drop, top down.
    sixty_under = tables.TABLES["terminal_temperature_rule"]["values"]["sixty_c_at_or_under_amps"]
    kd3 = SQRT3 if src["phase"] == 3 else 2.0
    light = []
    for n in nodes:
        f = n["f"]
        par = None if n["parent"] is None else nodes[n["parent"]]
        up = 0.0 if par is None else par["cum"]
        up_hi = 0.0 if par is None else par["cum_hi"]
        n["cum_hi"] = up_hi
        own_unworked = f.get("drop_col") in ("overhead", "busway")
        n["vd_unworked"] = (par is not None and par["vd_unworked"]) or own_unworked
        n["vd_unworked_at"] = ((n["name"], "overhead wire" if f.get("drop_col") == "overhead" else "busway")
                               if own_unworked else (par["vd_unworked_at"] if par is not None else None))
        n["col"], n["amp"] = None, None
        if n["kind"] == "wire":
            r.use_table("ampacity_" + f["m"])
            amp75 = f["amp75"]
            if n["brk"] is not None:
                r.use_table("terminal_temperature_rule")
                n["col"] = term_col(n["brk"], n["marked"], n["only60"], f["s"])
                small = n["brk"] > sixty_under and n["col"] == "60C" and not n["only60"]
                n["col_why"] = (f"{n['col'].replace('C', ' C')} column, the terminal column for the {fmt(n['brk'])} A "
                                "breaker" + (", lug marked 60 C only" if n["only60"] else "")
                                + (", and #1 and smaller is 60 C on any breaker unless the terminals are marked 75 C"
                                   if small else ""))
            else:
                if n["only60"]:
                    n["col"], why = "60C", "the lug is marked 60 C only"
                elif amp75 <= sixty_under + 1e-9 and not n["marked"]:
                    n["col"] = "60C"
                    why = (f"no breaker given, and the feeder carries {fmt(amp75)} A at 75 C, {fmt(sixty_under)} A or "
                           "under, so 60 C unless the terminals are marked 75 C")
                elif tables.sixty_c_by_size(f["s"]) and not n["marked"]:
                    n["col"] = "60C"
                    why = ("no breaker given, and the feeder is #1 or smaller: a terminal made for #14 through #1 is "
                           "60 C on any circuit unless marked 75 C")
                else:
                    n["col"] = "75C"
                    why = ("no breaker given, terminals marked 75 C" if amp75 <= sixty_under + 1e-9 else
                           f"no breaker given, and the feeder carries {fmt(amp75)} A at 75 C, over {fmt(sixty_under)} A")
                if amp75 <= sixty_under + 1e-9 or n["only60"] or n["col"] == "60C":
                    r.use_table("terminal_temperature_rule")
                    r.step(f"Terminal column for the feeder to {n['name']}", "100 A and under is 60 C unless marked "
                           "75 C; a lug marked 60 C only is 60 C (believed to match 110.14(C))", why,
                           n["col"].replace("C", " C"))
                n["col_why"] = f"{n['col'].replace('C', ' C')} column, " + why
            n["amp"] = tables.ampacity(f["m"], f["s"], n["col"]) * f["sets"]
            if n["loaded"]:
                share = n["i"] / n["amp"]
                r.step(f"Load through the feeder to {n['name']} against its ampacity (the light feeder warning)",
                       "under 2 percent gets a warning to read the load back (this pack's own line)",
                       f"{fmt(n['i'])} / {fmt(n['amp'])}", f"{share * 100:.1f}%" + (", under 2 percent" if
                                                                                share < LOAD_LIGHT else ""))
                if share < LOAD_LIGHT:
                    light.append(n["name"])
                    r.warn(f"The load through the feeder to {n['name']} is {fmt(n['i'])} A, {share * 100:.1f} percent of "
                           f"its {fmt(n['amp'])} A. That is light for that wire. Read the load back: if it was meant "
                           "in kVA, the loading and the drop below it are both different.")
        parts = [f"{fmt(n['own'])} own"] + [f"{fmt(nodes[c]['i'])} {nodes[c]['name']}" for c in n["children"]]
        r.step(f"Load through the feeder to {n['name']}", "own load + everything downstream, added straight across; "
               "three-phase and single-phase amps kept apart",
               " + ".join(parts), (f"{fmt(n['i'])} A: three-phase {fmt(n['k3'] + n['u3'])} A, single-phase "
                                    f"{fmt(n['k1'] + n['u1'])} A" if n["loaded"] else "0 A, no load"))
        n["load_pct"], n["vd"], n["vd_pct"], n["cum"] = 0.0, 0.0, 0.0, up
        if not n["loaded"] or n["kind"] != "wire" or own_unworked:
            if n["kind"] == "wire" and n["loaded"]:
                n["load_pct"] = n["i"] / n["amp"] * 100.0
                r.step(f"Feeder loading to {n['name']}", f"load A / (table ampacity x sets), {n['col_why']}",
                       f"{fmt(n['i'])} / ({fmt(n['amp'] / f['sets'])} x {f['sets']})", f"{edge_pct(n['load_pct'])}%")
            r.step(f"Voltage drop on the feeder to {n['name']}", "no load through it" if not n["loaded"] else
                   ("open overhead wire: not worked" if f.get("drop_col") == "overhead" else
                    "busway: not worked" if n["kind"] == "busway" else "close coupled: no feeder, no drop"),
                   "", "not worked" if n["loaded"] and own_unworked else "none")
            continue
        n["load_pct"] = n["i"] / n["amp"] * 100.0
        r.step(f"Feeder loading to {n['name']}", f"load A / (table ampacity x sets), {n['col_why']}",
               f"{fmt(n['i'])} / ({fmt(n['amp'] / f['sets'])} x {f['sets']})", f"{edge_pct(n['load_pct'])}%")
        Rv, Xv = f["R_vd"], f["X_vd"]
        zu = math.hypot(Rv, Xv)
        if n["ik"] > 0:
            sin = math.sqrt(max(0.0, 1 - n["pf"] ** 2))
            zk = Rv * n["pf"] + Xv * sin
        else:
            sin = zk = 0.0
        amps_k = kd3 * n["k3"] + 2.0 * n["k1"]
        amps_u = kd3 * n["u3"] + 2.0 * n["u1"]
        n["vd"] = f["length"] / 1000.0 * (amps_k * zk + amps_u * zu) / f["sets"]
        n["vd_pct"] = n["vd"] / v * 100.0
        k_txt = "1.732" if src["phase"] == 3 else "2"
        r.step(f"Voltage drop on the feeder to {n['name']}",
               f"VD = ({k_txt} x three-phase amps + 2 x single-phase amps) x L / 1000 x (R x PF + X x sin) / sets, R at "
               "75 C, L one way. Amps with no power factor are taken at the angle that gives the most drop",
               f"({k_txt} x {fmt(n['k3'] + n['u3'])} + 2 x {fmt(n['k1'] + n['u1'])}) x {fmt(f['length'])} / 1000, "
               f"R {Rv:.4g}, X {Xv}" + (f", PF {n['pf']:.3f}" if n["pf"] is not None else "") + f" / {f['sets']}",
               f"{n['vd']:.2f} V, {n['vd_pct']:.2f}%")
        n["cum"] = up + n["vd_pct"]
        extra = f["length"] / 1000.0 * (kd3 * n["xs3"] + 2.0 * n["xs1"]) * zu / f["sets"]
        n["cum_hi"] = up_hi + n["vd_pct"] + extra / v * 100.0
        r.step(f"Drop from the source to {n['name']}", "upstream drop + this feeder" +
               ("; a feeder above was not worked, so this is only part of it" if n["vd_unworked"] else ""),
               f"{up:.2f} + {n['vd_pct']:.2f}", f"{_dp(n['cum'])}%")

    # Chicago makes the drop code (215.2(A)(1)(b) as amended): 3 percent on the feeders is a FAIL line, not a note.
    chi = chicago.on()
    drop_fail = DROP_FAIL
    if chi:
        r.use_table("chicago_voltage_drop")
        drop_fail = float(tables.TABLES["chicago_voltage_drop"]["values"]["branch circuit or feeder, percent"])
        r.step("Voltage drop lines in Chicago", "Chicago makes the drop code text: 3 percent on a feeder, 5 percent on "
               "feeders and branch circuits together (" + CHI_DROP + ")", "",
               f"over {fmt(drop_fail)} percent from the source on the feeders FAILS")

    # 7. Checks: the transformer terminals when rated, then board by board.
    judge(r, tp)
    problems, marginal, load_marginal = [], [], []
    for n in nodes:
        p = n["p"]
        n["fails"], n["margs"] = [], []
        judge(r, p)
        if p["status"] == "fail":
            n["fails"].append("fault over rating")
        elif p["status"] == "marginal":
            n["margs"].append("fault")
        if n["kind"] == "wire" and n["f"]["small_parallel"]:
            n["fails"].append("parallel sets under 1/0")
        load_state = None
        n["checked_ld"] = n["loaded"] and n["kind"] == "wire"
        if n["checked_ld"]:
            col_txt = n["col"].replace("C", " C")
            pct = n["load_pct"]
            st, words = _band(pct, n["is_sum"], single=(n["own_max"][0] / n["amp"] * 100.0, n["own_max"][1]),
                              motors_only=n["motors_only"])
            if st == "ok":
                words = f"{pct_txt(pct)} percent of the {col_txt} column, under the 80 percent line."
            st_hi = _band(n["i_hi"] / n["amp"] * 100.0, n["is_sum_hi"],
                          single=(n["own_max"][0] / n["amp"] * 100.0, n["own_max"][1]))[0]
            if st == "fail" and n["col"] == "60C" and n["marked"] is None and not n["only60"]:
                # Round four: the lug marking was not said and the column hangs on it. Worked at 75 C too: a FAIL
                # only when it fails there as well; passing only at 75 C is MARGINAL, leading with the question.
                f = n["f"]
                amp75 = tables.ampacity(f["m"], f["s"], "75C") * f["sets"]
                st75, _ = _band(n["i"] / amp75 * 100.0, n["is_sum"],
                                single=(n["own_max"][0] / amp75 * 100.0, n["own_max"][1]), motors_only=n["motors_only"])
                if st75 != "fail":
                    st = "marginal"
                    words = (f"MARGINAL. Read the lugs on the breaker and the panel: 60 C or 75 C? Not said, the feeder "
                             f"is held to 60 C, {fmt(n['amp'])} A, and {fmt(n['i'])} A is {pct_txt(pct)} percent: "
                             f"over. Marked 75 C, it is {fmt(amp75)} A, {pct_txt(n['i'] / amp75 * 100.0)} percent "
                             "(believed to match 110.14(C)(1)(a)). Give terminals_marked_75c.")
            base = st
            st, words, marked = _silent_mark(st, words, st_hi, f"{fmt(n['i'])} A", f"{fmt(n['i_hi'])} A", n["sil"],
                                             n["sil_unb"])
            name = (f"{n['name']} feeder ampacity: {fmt(n['i'])} A on {fmt(n['amp'])} A at {col_txt} "
                    f"({pct_txt(pct)}%)")
            load_state = st
            r.check(name, st != "fail", words)
            if st == "fail":
                n["fails"].append("feeder overloaded")
            elif st == "marginal" and marked and base == "ok":
                n["margs"].append(_no_load_label(f"{fmt(n['i'])} A", n["sil"], n["sil_unb"]))
            elif st == "marginal":
                n["margs"].append("feeder loading")
                load_marginal.append(n["name"])
        n["load_state"] = load_state
        brk_states = _breaker_checks(r, n)
        n["amp_state"] = _worst([load_state] + brk_states +
                                (["fail"] if n["kind"] == "wire" and n["f"]["small_parallel"] else []))
        n["checked_vd"] = n["loaded"] and n["kind"] != "close"
        n["vd_state"] = None
        if n["checked_vd"]:
            cum = n["cum"]
            if n["vd_unworked"] and cum <= drop_fail + 1e-9:
                at, what = n["vd_unworked_at"]
                n["vd_state"] = "marginal"
                r.check(f"{n['name']} drop from the source: not worked", True,
                        f"MARGINAL. The {what} to {at} was not worked for drop"
                        + (": open overhead wire runs two to three times the reactance of any column here" if
                           what == "overhead wire" else ": its own drop and rating are not inputs")
                        + (". " if at == n["name"] else f". The drop here is at least {_dp(cum)} percent. ")
                        + ("Work that run's drop from the maker's figures." if what == "overhead wire" else
                           "The drop shown does not count the busway. Add the busway's drop from the maker's table at "
                           "this load."))
                n["margs"].append(f"drop not worked, {what}")
            else:
                st = "fail" if cum > drop_fail + 1e-9 else ("marginal" if cum > DROP_PASS + 1e-9 else "ok")
                n["vd_state"] = st
                detail = ({"ok": f"{_dp(cum)} percent from the source on the feeders, at or under 3 percent, Chicago's "
                                 f"code limit for a feeder ({CHI_DROP}); 5 percent with the branch circuits.",
                           "fail": f"Over 3 percent from the source on the feeders, {_dp(cum)} percent. In Chicago that "
                                   f"is a code limit, not a note ({CHI_DROP}): 3 percent on the feeders, 5 percent "
                                   "with the branch circuits. Upsize the worst feeder on the path, add a set, or move "
                                   "the load."} if chi else
                          {"ok": f"{_dp(cum)} percent from the source, at or under 3 percent.",
                          "marginal": f"MARGINAL. {_dp(cum)} percent from the source, over 3 up to 5: it leaves little "
                                      "for the branch circuits. A larger feeder or a shorter run clears it, or a "
                                      "branch drop that keeps the two together at or under 5 percent.",
                          "fail": "Over 5 percent from the source, feeder and branch together. That is the design line "
                                  "from the NEC's informational notes (215.2(A)(1)), not a code requirement outside "
                                  "Chicago; the engineer's spec may set its own. Upsize the worst feeder on the path, "
                                  "add a set, or move the load."})[st]
                if n["vd_unworked"]:
                    detail += " A run above was not worked, so the real drop is higher."
                hi = n["cum_hi"]
                st_hi = "fail" if hi > drop_fail + 1e-9 else ("marginal" if hi > DROP_PASS + 1e-9 else "ok")
                base = st
                st, detail, marked = _silent_mark(st, detail, st_hi, f"{_dp(cum)} percent", f"{_dp(hi)} percent",
                                                  n["path_sil"], n["path_unb"])
                n["vd_state"] = st
                r.check(f"{n['name']} drop from the source: {_dp(cum)}%", st != "fail", detail)
                if st == "fail":
                    n["fails"].append(f"drop {_dp(cum)}%")
                elif st == "marginal" and marked and base == "ok":
                    n["margs"].append("drop " + _no_load_label(f"{_dp(cum)}%", n["path_sil"], n["path_unb"]))
                elif st == "marginal":
                    n["margs"].append(f"drop {_dp(cum)}%")
        if n["fails"]:
            n["margs"] = list(dict.fromkeys(n["margs"]))
            also = f"; also marginal: {', '.join(n['margs'])}" if n["margs"] else ""
            problems.append(f"{n['name']} ({', '.join(n['fails'])}{also})")
        elif n["margs"]:
            n["margs"] = list(dict.fromkeys(n["margs"]))
            marginal.append(f"{n['name']} ({', '.join(n['margs'])})")

    # The main and the transformer, against the whole load.
    main = src["main"]
    m_state = t_state = None
    m_marked = t_marked = False
    t_pct = total / src["fla"] * 100.0
    m_pct = total / main * 100.0
    if total > 0:
        m_state, words = _band(m_pct, job_sum, single=(job_max[0] / main * 100.0, job_max[1]),
                               motors_only=job_motors_only)
        if m_state == "ok":
            words = f"{pct_txt(m_pct)} percent of the main, under the 80 percent line."
        m_hi = _band(total_hi / main * 100.0, job_sum_hi, single=(job_max[0] / main * 100.0, job_max[1]))[0]
        m_base = m_state
        m_state, words, m_marked = _silent_mark(m_state, words, m_hi, f"{fmt(total)} A", f"{fmt(total_hi)} A",
                                                job_sil, job_unb)
        m_marked = m_marked and m_base == "ok"
        r.step("Main loading", "whole load / main amps", f"{fmt(total)} / {fmt(main)}", f"{pct_txt(m_pct)}%")
        r.check(f"Main: {fmt(total)} A on {article(fmt(main))} A main ({pct_txt(m_pct)}%)", m_state != "fail", words)
        r.step("Transformer loading", "whole load / transformer nameplate full-load amps; at or under nameplate passes, "
               "over it follows the rule for a sum", f"{fmt(total)} / {src['fla']:.1f}", f"{pct_txt(t_pct)}%")
        t_state, words = _band(t_pct, job_sum, low_band=False, single=(job_max[0] / src["fla"] * 100.0, job_max[1]))
        if t_state == "ok":
            words = f"{pct_txt(t_pct)} percent of nameplate full-load amps, at or under nameplate."
        t_hi = _band(total_hi / src["fla"] * 100.0, job_sum_hi, low_band=False,
                     single=(job_max[0] / src["fla"] * 100.0, job_max[1]))[0]
        t_base = t_state
        t_state, words, t_marked = _silent_mark(t_state, words, t_hi, f"{fmt(total)} A", f"{fmt(total_hi)} A",
                                                job_sil, job_unb)
        t_marked = t_marked and t_base == "ok"
        r.check(f"Transformer: {fmt(total)} A on {src['fla']:,.0f} A full-load", t_state != "fail", words)
    else:
        r.step("Main and transformer loading", "no load given anywhere", "", "not checked")

    # 8. Warnings a veteran would say out loud.
    unloaded = [n["name"] for n in nodes if not n["loaded"]]
    closed = [n["name"] for n in nodes if n["kind"] == "close"]
    busways = [n["name"] for n in nodes if n["kind"] == "busway"]
    if total == 0:
        r.warn("No loads given anywhere. This is a fault study only. Voltage drop and feeder loading were not "
               "checked at any board, and neither was the main or the transformer. Give me the load on each board.")
    else:
        bare = [n["name"] for n in nodes if not n["children"] and n["own"] == 0]
        if bare:
            r.warn("No load given on " + ", ".join(bare) + ", and nothing is fed from " +
                   ("it" if len(bare) == 1 else "them") + ". Drop and loading there were not checked.")
        if job_silent:
            r.warn(f"No load was given for {_and(job_silent)}. Every load and drop above "
                   + ("it" if len(job_silent) == 1 else "them") + " is at least what is shown. Each point above was "
                   "worked again with " + ("it" if len(job_silent) == 1 else "them") + " at "
                   + ("its" if len(job_silent) == 1 else "their") + " breaker, or "
                   + ("its" if len(job_silent) == 1 else "their") + " feeder with no breaker; where that reads worse, "
                   "the check is MARGINAL, \"at least X A, no load given for ...\". " + _give(job_silent))
    if closed:
        r.warn("Close coupled at " + ", ".join(closed) + ": no feeder impedance, so the fault there is the fault above "
               "it, and no feeder loading or drop was checked there.")
    if chi and (busways or src["main"] >= 400 - 1e-9):
        r.use_table("chicago_added_requirements")
    if chi and busways:
        r.warn(chicago.requirement("busway") + ". Busway at " + ", ".join(busways) + ".")
    if chi and src["main"] >= 400 - 1e-9:
        r.warn(chicago.requirement("plans") + f". The main here is {fmt(src['main'])} A.")
    if busways:
        r.warn("Busway at " + ", ".join(busways) + ": no impedance for the fault, which leans high. Its own drop was "
               "not worked and its loading was not checked: the busway's rating is not an input. Every board from "
               "there down reads MARGINAL for drop.")
    if pf_defaulted:
        r.warn("No power factor given for the load on " + ", ".join(pf_defaulted) + ", so the drop used the power "
               "factor that gives the most drop on each feeder. Give me the power factor and the drop can only come "
               "down.")
    unrated = [n["name"] for n in nodes if n["p"]["rating"] is None]
    if unrated:
        r.warn("No interrupting rating given for " + ", ".join(unrated) + ". The fault current there was not checked "
               "against anything. Read the rating off the gear and run it again.")
    nobrk = [n["name"] for n in nodes if n["brk"] is None]
    if nobrk:
        r.warn("No breaker given for " + ", ".join(nobrk) + ". The load on the breaker and the feeder against its "
               "breaker were not checked there.")
    overhead = [n["name"] for n in nodes if n["f"].get("drop_col") == "overhead"]
    if overhead:
        r.warn("Open overhead wire on the feeder to " + ", ".join(overhead) + ": its drop was not worked, and every "
               "board from there down reads MARGINAL for drop.")
    if any(n["misplaced"] for n in nodes):
        r.warn("A feeder or breaker larger than the one above it at " + ", ".join(n["name"] for n in nodes
                                                                               if n["misplaced"]) +
               ". That is ordinary when a far panel's feeder was upsized for drop. Each was also worked as fed from the "
               "transformer's terminals over its own feeder, the most it can see, and so was every board below "
               "it. Where that reads worse, the fault check is MARGINAL: check the one-line for which board feeds "
               "it.")
    if load_marginal:
        r.warn("Feeder loading is 80 percent or more of its column at " + ", ".join(load_marginal) + ". Continuous load "
               "has not been checked against it. Run continuous-load.")
    small_brk = [n["name"] for n in nodes if n["brk"] is not None and n["brk"] <= 100 and n["kind"] == "wire"]
    if small_brk:
        r.warn("Breakers 100 A and under at " + ", ".join(small_brk) + ": the feeder loading and the feeder-to-breaker "
               "check both used the 60 C column (believed to match 110.14(C)) unless the terminals are marked 75 C.")
    small_wire = [n["name"] for n in nodes if n["brk"] is not None and n["brk"] > 100 and n["kind"] == "wire"
                  and n["col"] == "60C" and not n["only60"]]
    if small_wire:
        r.warn("Feeders of #1 and smaller on breakers over 100 A at " + ", ".join(small_wire) + ": the loading and the "
               "feeder-to-breaker check used the 60 C column, because a terminal made for #14 through #1 is a 60 C "
               "terminal on any circuit unless the gear is listed and marked 75 C (believed to match "
               "110.14(C)(1)(a)). Read the lugs and give terminals_marked_75c.")
    small_nobrk = [n["name"] for n in nodes if n["brk"] is None and n["col"] == "60C" and not n["only60"]]
    if small_nobrk:
        r.warn("No breaker given at " + ", ".join(small_nobrk) + ", and the feeder there carries 100 A or less at "
               "75 C, so its loading used the 60 C column (believed to match 110.14(C)).")
    lug60 = [n["name"] for n in nodes if n["only60"]]
    if lug60:
        r.warn("Lugs marked 60 C only at " + ", ".join(lug60) + ": loading there used the 60 C column whatever the "
               "breaker size.")
    r.warn("Everything here is at one voltage. A step-down transformer below the main starts a new study, with that "
           "transformer as the source.")
    r.warn("Voltage drop through the transformer itself is not counted. It sags under load too.")
    common_warnings(r, src, [tp] + [n["p"] for n in nodes])

    # 9. The answer.
    n_all = len(nodes)
    n_fault, _ = checked_count([tp] + [n["p"] for n in nodes])
    ld = [n for n in nodes if n["checked_ld"]]
    vd = [n for n in nodes if n["checked_vd"] and not n["vd_unworked"]]
    bk = [n for n in nodes if n["brk"] is not None]
    unb = [f"{p['name']} ({p['kind']})" for p in [tp] + [n["p"] for n in nodes] if p["unbalanced"]]
    if vd:
        worst = max(vd, key=lambda n: n["cum"])
        local_codes.uses(drop_pct=(worst["cum"], max(worst["cum"], worst["cum_hi"])), drop_scope="feeders",
                         where=worst["name"])
        worst_txt = f"{worst['name']}, {_dp(worst['cum'])}%"
        if any(n["vd_unworked"] for n in nodes if n["checked_vd"]):
            worst_txt += "; not worked below " + ", ".join(sorted({n["vd_unworked_at"][0] for n in nodes
                                                                  if n["vd_unworked"]}))
    else:
        worst_txt = "not checked, no loads given" if total == 0 else "not worked at any board"
    top = []
    if t_state == "fail":
        top.append(f"{tname} (load over nameplate)")
    if m_state == "fail":
        top.append(f"main (load over its {fmt(main)} A)")
    if tp["status"] == "fail":
        top.append(f"{tname} terminals (fault over rating)")
    chi_svc = next((c.state for c in r.checks if c.name == "Chicago service size"), None)
    if chi_svc == "fail":
        top.append(f"main ({chi_lines['Chicago service size'].removeprefix('FAIL: ')})")
    all_problems = top + problems
    no_load_txt = _no_load_label(f"{fmt(total)} A", job_sil, job_unb) if (job_sil or job_unb) else ""
    t_marg = ([f"{tname} terminals (fault)"] if tp["status"] == "marginal" else []) + \
        ([f"{tname} ({no_load_txt})" if t_marked else f"{tname} (load over nameplate, {SUM_WORDS})"]
         if t_state == "marginal" else []) + \
        ([f"main ({no_load_txt})" if m_marked else f"main ({pct_txt(m_pct)}% of {fmt(main)} A)"]
         if m_state == "marginal" else [])
    if chi_svc == "marginal":
        t_marg.insert(0, f"main (Chicago: {fc.CHI_MAIN_ASK})")
    unchecked = (n_fault < n_all + 1) or len(ld) < n_all or len(vd) < n_all or len(bk) < n_all or total == 0
    if all_problems:
        prob_txt = "; ".join(all_problems)
    elif src["source_hold"]:
        prob_txt = "source configuration on hold"
    elif src["light"]:
        prob_txt = "unbalanced fault duty on hold"
    elif unchecked:
        prob_txt = "none among the checks that ran; some checks did not run (see the counts)"
    else:
        prob_txt = "none"
    not_ld = [x for x in unloaded if x not in closed + busways]
    r.answer = {
        "boards with a problem": prob_txt,
        "boards marginal, engineer to confirm": "; ".join(t_marg + marginal) if (t_marg or marginal) else "none",
        "checked against an interrupting rating": f"{n_fault} of {n_all + 1}, the transformer's terminals included"
        + (f"; not checked: {', '.join(([tname + ' terminals'] if tp['rating'] is None else []) + unrated)}"
           if n_fault < n_all + 1 else ""),
        "boards checked for loading": f"{len(ld)} of {n_all}" + (f"; no load at {', '.join(not_ld)}" if not_ld else "")
        + (f"; close coupled at {', '.join(closed)}" if closed else "")
        + (f"; busway, loading not checked, at {', '.join(busways)}" if busways else ""),
        "boards checked for drop": f"{len(vd)} of {n_all}"
        + (f"; not worked at {', '.join(n['name'] for n in nodes if n['checked_vd'] and n['vd_unworked'])}"
           if any(n["checked_vd"] and n["vd_unworked"] for n in nodes) else ""),
        "boards checked against a breaker": f"{len(bk)} of {n_all}" + (f"; no breaker at {', '.join(nobrk)}"
                                                                       if nobrk else ""),
        "light feeders, read the load back": ", ".join(light) if light else "none",
        **({"drop limits": f"Chicago: 3 percent on the feeders is code, and over it FAILS; 5 percent with the branch "
                           f"circuits ({CHI_DROP})"} if chi else {}),
        "boards that gave no load": (", ".join(job_silent) + "; every load and drop above "
                                     + ("it" if len(job_silent) == 1 else "them") + " is at least what is shown"
                                     if job_silent else "none"),
    }
    if src["source_hold"]:
        r.answer["three-phase source"] = f"HOLD. {fc.WYE_HOLD}"
    if src["light"]:
        r.answer["unbalanced fault duty"] = f"HOLD. {fc.LIGHTING_FAULT_HOLD}"
    r.answer.update(chi_lines)
    r.answer.update(fault_figures("fault current at the transformer", tp, src))
    if tp["rating"] is not None:
        r.answer["duty checked at the transformer terminals"] = duty_answer(tp)
    for p in [tp] + [n["p"] for n in nodes]:
        where = "the transformer terminals" if p is tp else p["name"]
        if p is not tp and p["rating"] is not None:
            r.answer[f"duty checked at {where}"] = duty_answer(p)
        if p.get("nomotor") is not None and p["rating"] is not None:
            r.answer[f"duty with no motors at {where}"] = (f"{amps(p['nomotor']['duty'])}, "
                                                          f"{edge_pct(p['nomotor']['duty'] / p['rating'] * 100, (85.0, 100.0))}%")
        if p.get("inf_shown"):
            d, pc, st = p["inf_shown"]
            r.answer[f"duty on an infinite bus at {where}"] = f"{amps(d)}, {edge_pct(pc, (85.0, 100.0))}%, {st.upper()}"
    r.answer.update({
        "unbalanced fault governs at": ", ".join(unb) if unb else "none",
        "worst drop from the source": worst_txt,
        "total load": (f"{fmt(total)} A: {edge_pct(m_pct)}% of the {fmt(main)} A main, {edge_pct(t_pct)}% of the "
                       f"{src['fla']:,.0f} A transformer" if total > 0 else "none given, so this is a fault study only"),
        "motor load counted": motor_answer(src),
        "what leaned high": leans_high(src),
        "not counted": fc.NOT_COUNTED,
        "feeder lengths": "one-way, from the board above; read every length back digit by digit",
        "boards studied": str(n_all),
    })
    r.figure_svg = _figure(src, tname, tp, nodes, total, t_pct, t_state, m_state, problems, marginal)
    return r


# ---------------------------------------------------------------- picture
C1, C2, C3 = 556, 694, 812      # column centers: fault current, drop, loading
TREE_RIGHT = 480                # nothing in the tree goes past this x
ROW = 54
Y0 = 160                        # transformer row
TRUNK_T = 56                    # transformer trunk x
BAR = 56                        # bus bar length


def _w(s: str, size: float, bold=False) -> float:
    """Rough text width in pixels."""
    return len(s) * size * (0.61 if bold else 0.56)


def _k(a: float) -> str:
    return f"{a / 1000.0:.1f}"


def _figure_fault_point(c, y, point, detail):
    state = point["status"]
    current = kA(point["duty"] if point["rating"] else point["isc_high"])
    if state == "hold":
        c.tag(C1, y + 4, f"HOLD  {current}", svg.ACCENT_TINT, svg.ACCENT, svg.ACCENT, 13)
        c.text(C1, y + 28, "provisional duty", 11, svg.ACCENT, "middle")
        return
    fill, stroke = status_colors(state)
    c.tag(C1, y + 4, current, fill, stroke, svg.INK, 13)
    detail_color = {"fail": svg.RISK, "marginal": svg.ACCENT}.get(state, svg.SECONDARY)
    c.text(C1, y + 28, detail if point["rating"] else "raw high, not checked", 11, detail_color, "middle")


def _figure(src, tname, tp, nodes, total, t_pct, t_state, m_state, problems, marginal) -> str:
    n_rows = len(nodes)
    y_last = Y0 + n_rows * ROW
    height = max(560, y_last + 150)
    ph = "single" if src["phase"] == 1 else "three"
    c = svg.Canvas(900, height, "One-line study",
                   f"{tname} {fmt(src['kva'])} kVA, {fmt(src['v'])} V {ph}-phase, {fmt(src['z'], 4) if src['z'] else '-'}"
                   f"% Z, {source_label(src)}. {n_rows} board{'s' if n_rows != 1 else ''}.")
    c.text(28, 84, figure_basis(src) + ". Rated points show duty with the X/R factor.", 12, svg.SECONDARY)
    n_checked, n_all = checked_count([tp, *(n["p"] for n in nodes)])

    labels = []
    for n in nodes:
        name_w = _w(n["name"], 13, True) + (8 + _w(n["desc"], 12) if n["desc"] else 0)
        labels.append(max(name_w, 24 + _w(_label(n), 11), BAR))
    step = 80.0
    for n, lw in zip(nodes, labels):
        room = TREE_RIGHT - (TRUNK_T - 14) - lw
        step = min(step, room / (n["depth"] + 1))
    show_desc = step >= 34
    if not show_desc:
        step = 80.0
        for n in nodes:
            lw = max(_w(n["name"], 13, True), 24 + _w(_label(n), 11), BAR)
            step = min(step, (TREE_RIGHT - (TRUNK_T - 14) - lw) / (n["depth"] + 1))
    step = max(step, 24.0)

    rated_sub = "duty vs rating" if n_checked == n_all else f"{n_checked} of {n_all} rated"
    load_sub = ("vs ampacity at 75 C" if all(n["col"] in ("75C", None) for n in nodes)
                else "vs terminal column")
    for cx, head, sub in ((C1, "Fault current", rated_sub),
                          (C2, "Drop from source", "3% and 5%"),
                          (C3, "Feeder loading", load_sub)):
        c.text(cx, 108, head, 12.5, svg.INK, "middle", "700")
        c.text(cx, 124, sub, 11, svg.MUTED, "middle")

    c.circle(TRUNK_T, Y0 - 9, 11, svg.WHITE, svg.INK, 2)
    c.circle(TRUNK_T, Y0 + 9, 11, svg.WHITE, svg.INK, 2)
    c.text(TRUNK_T + 24, Y0 - 3, f"{tname}  {fmt(src['kva'])} kVA", 13, svg.INK, "start", "700")
    c.text(TRUNK_T + 24, Y0 + 14, f"{fmt(src['v'])} V, main {fmt(src['main'])} A, FLA {src['fla']:,.0f} A", 11,
           svg.RISK if m_state == "fail" else (svg.ACCENT if m_state == "marginal" else svg.SECONDARY))
    c.line(TRUNK_T + 24 + 190, Y0, TREE_RIGHT, Y0, svg.MUTED, 1, dash="2 4")
    terminal_sub = f"lower {_k(tp['isc_low'])}, terminals" + (", L-G" if tp["unbalanced"] and "ground" in
                   tp["kind"] else (", L-N" if tp["unbalanced"] else ""))
    _figure_fault_point(c, Y0, tp, terminal_sub)
    c.text(C2, Y0 + 5, "source", 12, svg.MUTED, "middle")
    if t_state is None:
        c.tag(C3, Y0 + 4, "no load", svg.BG, svg.MUTED, svg.INK, 13)
        c.text(C3, Y0 + 28, f"of {src['fla']:,.0f} A", 11, svg.SECONDARY, "middle")
    else:
        fill, stroke = status_colors(t_state)
        c.tag(C3, Y0 + 4, f"{edge_pct(t_pct)}%", fill, stroke, svg.INK, 13)
        c.text(C3, Y0 + 28, f"{fmt(total)} of {src['fla']:,.0f} A", 11,
               svg.RISK if t_state == "fail" else (svg.ACCENT if t_state == "marginal" else svg.SECONDARY), "middle")

    for i, n in enumerate(nodes):
        n["y"] = Y0 + (i + 1) * ROW
        n["x"] = (TRUNK_T - 14) + step * (n["depth"] + 1)

    roots = [n for n in nodes if n["parent"] is None]
    c.line(TRUNK_T, Y0 + 20, TRUNK_T, roots[-1]["y"], svg.INK, 2)
    for n in nodes:
        px = TRUNK_T if n["parent"] is None else nodes[n["parent"]]["x"] + 14
        c.line(px, n["y"], n["x"], n["y"], svg.INK, 2)
        if n["children"]:
            c.line(n["x"] + 14, n["y"], n["x"] + 14, nodes[n["children"][-1]]["y"], svg.INK, 2)

    for n in nodes:
        x, y = n["x"], n["y"]
        p = n["p"]
        bad = bool(n["fails"])
        col = svg.RISK if bad else svg.INK
        c.line(x, y, x + BAR, y, col, 6, cap="butt")
        c.text(x, y - 10, n["name"], 13, col, "start", "700")
        if show_desc and n["desc"]:
            c.text(x + _w(n["name"], 13, True) + 8, y - 10, n["desc"], 12, svg.SECONDARY)
        wire_bad = n["amp_state"] == "fail"
        c.text(x + 24, y + 18, _label(n), 11, svg.RISK if wire_bad else svg.SECONDARY)
        c.line(x + BAR + 6, y, TREE_RIGHT, y, svg.MUTED, 1, dash="2 4")
        sub = f"lower {_k(p['isc_low'])}, rated {p['rating'] / 1000:g}" if p["rating"] else ""
        _figure_fault_point(c, y, p, sub)
        fill, stroke = status_colors(n["vd_state"])
        own_unworked = n["f"].get("drop_col") in ("overhead", "busway")
        if n["kind"] == "close":
            c.tag(C2, y + 4, "bused", svg.BG, svg.MUTED, svg.INK, 13)
            c.text(C2, y + 28, "close coupled", 11, svg.MUTED, "middle")
        elif n["loaded"] and own_unworked:
            c.tag(C2, y + 4, "not worked", fill, stroke, svg.INK, 13)
            c.text(C2, y + 28, "overhead wire" if n["f"]["drop_col"] == "overhead" else "busway", 11, svg.ACCENT,
                   "middle")
        elif n["loaded"]:
            c.tag(C2, y + 4, f"{_dp(n['cum'])}%", fill, stroke, svg.INK, 13)
            c.text(C2, y + 28, "above not worked" if n["vd_unworked"] else f"feeder {n['vd_pct']:.2f}%", 11,
                   svg.ACCENT if n["vd_unworked"] else svg.SECONDARY, "middle")
        else:
            c.tag(C2, y + 4, "no load", svg.BG, svg.MUTED, svg.INK, 13)
            c.text(C2, y + 28, "not checked", 11, svg.MUTED, "middle")
        if n["kind"] != "wire":
            fill, stroke = status_colors(n["amp_state"]) if n["amp_state"] else (svg.BG, svg.MUTED)
            c.tag(C3, y + 4, "bused" if n["kind"] == "close" else "busway", fill, stroke, svg.INK, 13)
            c.text(C3, y + 28, f"{fmt(n['i'])} A, breaker only" if n["amp_state"] else "not checked", 11,
                   svg.RISK if n["amp_state"] == "fail" else (svg.ACCENT if n["amp_state"] == "marginal" else
                                                               svg.MUTED), "middle")
            continue
        fill, stroke = status_colors(n["amp_state"]) if n["loaded"] else (svg.BG, svg.MUTED)
        c.tag(C3, y + 4, f"{edge_pct(n['load_pct'])}%" if n["loaded"] else "no load", fill, stroke, svg.INK, 13)
        c.text(C3, y + 28, f"{fmt(n['i'])} of {fmt(n['amp'])} A" if n["loaded"] else "not checked", 11,
               svg.RISK if n["amp_state"] == "fail" else (svg.ACCENT if n["amp_state"] == "marginal" else svg.SECONDARY),
               "middle")

    vy = y_last + 72
    t_fault = tp["status"]
    t_marg = (["the terminals"] if t_fault == "marginal" else []) + (["the transformer"] if t_state == "marginal"
                                                                     else []) + (["the main"] if m_state == "marginal"
                                                                                 else [])
    every_checked = (n_checked == n_all and all(n["checked_ld"] and n["checked_vd"] and not n["vd_unworked"] and
                                               n["brk"] is not None for n in nodes))
    has_failure = bool(problems) or "fail" in (t_state, t_fault, m_state)
    on_hold = src["light"] or src["source_hold"]
    hold_label = "HOLD  unbalanced fault duty" if src["light"] else "HOLD  source configuration"
    if has_failure:
        parts = []
        if problems:
            parts.append(f"{len(problems)} of {n_rows} boards need a look" if len(problems) > 1
                         else f"1 of {n_rows} boards needs a look")
        if t_state == "fail":
            parts.append("transformer over nameplate")
        if m_state == "fail":
            parts.append("main over its rating")
        if t_fault == "fail":
            parts.append("terminals over rating")
        if marginal or t_marg:
            parts.append(f"{len(marginal) + len(t_marg)} marginal")
        c.verdict(28, vy, False, ", ".join(parts))
    elif on_hold:
        c.tag(28, vy, hold_label, svg.ACCENT_TINT, svg.ACCENT, svg.ACCENT, 14, anchor="start")
    elif marginal or t_marg:
        said = ([f"{len(marginal)} of {n_rows} boards"] if marginal else []) + t_marg
        c.tag(28, vy, f"CHECK  {' and '.join(said)} marginal", svg.ACCENT_TINT, svg.ACCENT, svg.ACCENT, 14,
              anchor="start")
    elif total == 0:
        c.tag(28, vy, "Fault study only. Drop and loading not checked", svg.BG, svg.MUTED, svg.INK, 14,
              anchor="start")
    elif every_checked:
        c.verdict(28, vy, True, f"all {n_rows} boards inside every limit checked")
    else:
        c.tag(28, vy, "Some checks are open. See the worksheet.", svg.BG,
              svg.MUTED, svg.INK, 14, anchor="start")
    note_y = vy + 26
    if has_failure and on_hold:
        c.text(28, note_y, hold_label, 12, svg.ACCENT, "start", "700")
        note_y += 18
    legend = [(svg.OK, "none", "passes"), (svg.ACCENT, "none", "marginal"), (svg.RISK, "none", "fails")]
    if on_hold:
        legend.append((svg.ACCENT_TINT, svg.ACCENT, "on hold"))
    legend.append((svg.MUTED, "none", "not checked"))
    lx = 470
    for fill, stroke, label in legend:
        c.rect(lx, vy - 13, 12, 12, fill, stroke, 1, rx=2)
        c.text(lx + 18, vy - 2, label, 12, svg.SECONDARY)
        lx += 18 + _w(label, 12) + 15
    unworked = [f"{n['name']} ({'overhead' if n['f']['drop_col'] == 'overhead' else 'busway'})" for n in nodes
                if n["f"].get("drop_col") in ("overhead", "busway")]
    if unworked:
        note = "MARGINAL: drop not worked at " + ", ".join(unworked)
        c.text(28, note_y, note if len(note) <= 100 else note[:99] + ".", 11, svg.ACCENT, "start", "600")
    c.caption("Bolted fault, high figure for the checks, one source. Loads added straight across. Branch circuits "
              "not counted.")
    return c.render()


def _label(n: dict) -> str:
    if n["kind"] == "close":
        return "close coupled, no feeder"
    if n["kind"] == "busway":
        return "busway"
    return n["f"]["label"]
