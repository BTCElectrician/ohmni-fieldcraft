"""Arc flash prep: a data sheet for the engineer. It calculates NO incident energy, NO PPE level, NO boundary."""
from __future__ import annotations

import math
import re
from datetime import date

from . import svg, tables
from .core import Result, fmt, line_to_line, need, phase_of, register

tables.TABLES.setdefault("arc_flash_model_range", {
    "basis": "rule",
    "believed_to_match": "Not a code value: an IEEE or UL figure as remembered, not from the NEC. IEEE 1584-2018 range of three-phase ac systems its model covers, as remembered. "
                         "Single-phase is believed to be outside it. Check the standard. This range says nothing "
                         "about the energy.",
    "values": {"phases": 3, "volts min": 208, "volts max": 15000,
               "bolted fault kA min, 600 V and under": 0.5, "bolted fault kA max, 600 V and under": 106,
               "bolted fault kA min, over 600 V": 0.2, "bolted fault kA max, over 600 V": 65,
               "gap mm min, 600 V and under": 6.35, "gap mm max, 600 V and under": 76.2,
               "gap mm min, over 600 V": 19.05, "gap mm max, over 600 V": 254,
               "working distance in min": 12},
})

NOT_THIS = "NO INCIDENT ENERGY. NO PPE LEVEL. NO ARC FLASH BOUNDARY."

EXAMPLE = {
    "equipment": "MDP-1 main switchboard",
    "equipment_type": "switchboard",
    "system_volts": 480,
    "phase": 3,
    "frequency_hz": 60,
    "bolted_fault_amps": 31378,
    "fault_current_source": "Ohmni fault-current study, infinite bus",
    "upstream_device": "1600 A power circuit breaker in the transformer secondary",
    "grounding": "solidly grounded wye",
    "source_transformer": "1500 kVA, 5.75% Z",
}

TALK = [
    "Which piece of equipment, by the name on the drawings?",
    "What kind is it: switchgear, switchboard, panelboard, motor control center, disconnect?",
    "What voltage, line to line, and is it three-phase or single-phase? 60 hertz, or a 50 hertz system?",
    "Do we have the bolted fault current there, in amps? If not, we run fault-current first.",
    "What device upstream clears a fault here, and what are its settings? Do we know the clearing time? Seconds or "
    "cycles is fine. If you have both, I'll check they match.",
    "How is the system grounded, and what transformer feeds it?",
    "Do you know the working distance, in inches? The engineer can set it by equipment type.",
    "Anything else off the drawings or the submittal: the inside size of the compartment where the arc would be, "
    "bus gap in millimeters, bus arrangement, when the breaker was last tested? Nobody measures live gear for this.",
]

# key, label on the sheet, what the engineer uses it for, what to do if it is missing
FIELDS = [
    ("equipment", "Equipment", "the label goes on this", "name it the way the drawings do"),
    ("equipment_type", "Equipment type", "sets the enclosure and gap the engineer assumes",
     "switchgear, switchboard, panelboard, MCC, disconnect"),
    ("system_volts", "System volts", "first input to every arc flash model", "read the nameplate or the one-line"),
    ("phase", "Phase", "the common model covers three-phase only", "three-phase or single-phase, off the one-line"),
    ("bolted_fault_amps", "Bolted fault current, A", "drives the arcing current",
     "run fault-current, or get the utility's number"),
    ("fault_current_source", "Where the fault number came from", "tells the engineer how much to trust it",
     "say if it is calculated, infinite bus, or from the utility"),
    ("upstream_device", "Upstream device that clears a fault here", "its curve sets the clearing time",
     "type, frame, and trip rating"),
    ("device_settings", "Trip settings", "long time, short time, instantaneous set points",
     "read the trip unit or the coordination study. A setting looks like LTPU 400 A, STPU 6x, INST 10x, or "
     "fixed, non-adjustable, or a fuse class or part number"),
    ("clearing_time", "Clearing time, seconds", "energy goes up straight with time",
     "the engineer reads it off the curve; leave it blank if unknown"),
    ("working_distance_in", "Working distance, inches", "where the worker's face and chest are",
     "the engineer sets this by equipment type"),
    ("grounding", "System grounding", "changes the model and the hazard",
     "solidly grounded, resistance grounded, or ungrounded"),
    ("source_transformer", "Transformer feeding it", "kVA and percent Z", "read the transformer nameplate"),
    ("enclosure_in", "Arcing compartment size, inches", "inside height x width x depth of the compartment where "
     "the arc would be", "inside dimensions of that compartment from the drawings or the submittal, or measured "
     "with the gear de-energized and locked out. Never measure live gear, and not the outside of the cabinet"),
    ("electrode_config", "Bus arrangement", "vertical or horizontal bus, in a box or open air",
     "the engineer can set it from the equipment type"),
    ("conductor_gap_mm", "Gap between conductors, mm", "bus spacing", "the engineer can set it from the equipment type"),
    ("last_maintained", "Upstream device last tested", "a neglected breaker clears slower than its curve",
     "the date on the test sticker: a year or a date, or never, or new"),
]

# A value that says nothing is missing, not in hand (outside review, 2026-11-20).
NOTHING = {"", "unknown", "unk", "n/a", "na", "n.a.", "tbd", "tba", "?", "??", "???", "not sure", "unsure",
           "none", "no idea", "idk", "dont know", "don't know", "do not know", "not known", "unknown yet",
           "to be determined", "pending", "missing", "not available", "not given", "-", "--", "---",
           "blank", "null", "nil", "not yet", "nothing"}
NOTHING_STARTS = ("unknown", "not known", "not sure", "dont know", "don't know", "do not know", "no idea", "tbd",
                  "to be determined", "n/a", "unsure")
# Words that say an enclosure size is the outside of the cabinet, which is the wrong dimension for the study.
OUTSIDE_WORDS = ("outside", "overall", "exterior", "external", "outer")


# Words that say the data is not here yet, anywhere in a free-text value (confirming read, 2026-11-20).
NOT_HERE = re.compile(r"\b(pending|awaiting|await|not available|unavailable|requested|to be determined|to follow|"
                      r"missing|no record|no records|not provided|not found|will get|need|needs|needed|ask|"
                      r"unknown|tbd|n/a)\b")
# Denial, any text field (short check, 2026-11-20): a value that says the thing is absent or has not happened is
# missing, whatever else is in it. Caught by form: a negation followed within a few words by a done-word.
_DONE = (r"(recorded|performed|done|tested|available|known|set|provided|found|documented|on file|in hand|verified|"
         r"completed|complete)")
DENIAL = re.compile(r"(\b(not|no|never|without)\b|n't\b)(\W+[\w-]+){0,3}?\W+" + _DONE + r"\b")
DENIAL_NO_NEVER = re.compile(r"(\b(not|no|without)\b|n't\b)(\W+[\w-]+){0,3}?\W+" + _DONE + r"\b")
FUTURE = re.compile(r"\b(scheduled|planned|due|upcoming|to be|will be|pending|awaiting|tbd)\b")
# A trip setting has to carry the setting: a setting word with a figure, a multiple like 6x, a fixed trip, or a
# fuse by class or part number. A frame size, a rating or a breaker size alone is not a setting.
SETTING_WORD = re.compile(r"\b(pickup|pu|ltpu|stpu|gfpu|ltd|std|lt|st|gf|ir|isd|tsd|ii|inst|instantaneous|"
                          r"long[ -]time|short[ -]time|ground fault|lsi|lsig|li|dial|band|tap|delay|multiple|"
                          r"trip unit set|setting|settings|set at|set to)\b[^0-9]{0,12}\d")
SETTING_MULT = re.compile(r"\d+(\.\d+)?\s*x\b")
SETTING_FIXED = re.compile(r"\b(fixed|non-?adjustable|not adjustable|no adjustments?)\b")
FUSE = re.compile(r"\bfuses?\b")
FUSE_ID = re.compile(r"\bclass\s*(j|l|t|g|cc|k1|k5|rk1|rk5|h|cf)\b|\b[a-z]{2,}-?\d{2,}[a-z]*\b")
# A maintenance record has to carry a completed year or date, or say never.
YEAR = re.compile(r"\b((?:19|20)\d{2})\b")
DATE = re.compile(r"\b\d{1,2}[/-]\d{1,2}([/-]\d{2,4})?\b")
NEVER = re.compile(r"\bnever\b")


_MONTHS = {m: i for i, m in enumerate(("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct",
                                        "nov", "dec"), 1)}


def _dates(t: str) -> list:
    """Every full or month-and-year date in the text, as a date (a month alone is taken at its first day)."""
    found = []

    def add(y, m, d):
        try:
            found.append(date(y, m, d))
        except ValueError:
            pass
    for y, m, d in re.findall(r"\b((?:19|20)\d{2})-(\d{1,2})-(\d{1,2})\b", t):
        add(int(y), int(m), int(d))
    for m, d, y in re.findall(r"\b(\d{1,2})[/-](\d{1,2})[/-](\d{4}|\d{2})\b", t):
        add(int(y) + (2000 if len(y) == 2 else 0), int(m), int(d))
    for m, y in re.findall(r"\b(\d{1,2})/((?:19|20)\d{2})\b", t):
        add(int(y), int(m), 1)
    for mon, d, y in re.findall(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+(\d{1,2},?\s+)?"
                                r"((?:19|20)\d{2})\b", t):
        add(int(y), _MONTHS[mon], int(d.strip(" ,")) if d else 1)
    return found


def _not_counted(key: str, v):
    """The reason a typed free-text value does not count as the thing itself, or None when it counts."""
    t = " ".join(str(v).strip().lower().replace("’", "'").split())
    what = {"device_settings": "the setting", "last_maintained": "the test"}.get(key, "it")
    if NOT_HERE.search(t) or FUTURE.search(t):
        return f"says {what} is not in hand or has not happened yet"
    # "never" on its own is an answer for last tested ("never maintained"), so there only not, no and without deny
    if (DENIAL_NO_NEVER if key == "last_maintained" else DENIAL).search(t):
        return f"says {what} is not in hand or has not happened"
    if key == "device_settings":
        if (SETTING_WORD.search(t) or SETTING_MULT.search(t) or SETTING_FIXED.search(t)
                or (FUSE.search(t) and FUSE_ID.search(t))):
            return None
        return "is not a setting (a frame, a rating or a breaker size alone is not one)"
    if key == "last_maintained":
        years = [int(y) for y in YEAR.findall(t)]
        if (years and max(years) > date.today().year) or any(d > date.today() for d in _dates(t)):
            return "is a date after today, so the test has not been done yet"
        if years or DATE.search(t) or NEVER.search(t):
            return None
        return "is not a completed year or date"
    return None


FREE_TEXT = ("equipment_type", "fault_current_source", "upstream_device", "device_settings", "grounding",
             "source_transformer", "enclosure_in", "electrode_config", "last_maintained")


def _typed_but_not_counted(inputs: dict, key: str):
    """(what the user typed, why it does not count) for a free-text field that was filled in but does not carry the
    thing itself, else None."""
    if key not in FREE_TEXT:
        return None
    v = inputs.get(key)
    if _says_nothing(v):
        return None
    why = _not_counted(key, v)
    return (str(v), why) if why else None


def _sec(t: float) -> str:
    """Seconds with enough places to show the number: 0.050 s, and 0.0001 s rather than 0.000 s."""
    if t >= 0.001:
        return f"{t:.3f}"
    return f"{t:.{-math.floor(math.log10(t)) + 1}f}".rstrip("0")


def _says_nothing(v) -> bool:
    if v is None:
        return True
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return False
    t = " ".join(str(v).strip().lower().replace("’", "'").split())
    if t.strip(" ?.-_/") == "" or t in NOTHING:
        return True
    return t.startswith(NOTHING_STARTS)


# Plausible ranges for each number, and the slip a number outside one most likely is.
# Clearing time has no range: any documented time above zero is recorded, and a very short or very long one
# gets a line for the engineer (outside review, 2026-11-20).
RANGES = {
    "system_volts": (100, 69000, "Volts line to line. A number this size is likely kV typed as volts, or the reverse."),
    "bolted_fault_amps": (100, 300000, "Amps, not kA. 31.4 kA goes in as 31400."),
    "working_distance_in": (6, 120, "Inches, 18 to 36 is usual. A number this big may be millimeters, or "
                                    "another number in the wrong place."),
    "conductor_gap_mm": (3, 500, "Millimeters. A gap of 1 to 2 is likely inches typed as millimeters (1-1/4 in is "
                                 "about 32 mm)."),
}


def _frequency(inputs: dict):
    """(hertz, said). 50 or 60. Not said, or said as 'unknown', is taken as 60 and a step says so."""
    raw = inputs.get("frequency_hz")
    if _says_nothing(raw) or raw == "":
        return 60.0, False
    if isinstance(raw, bool):
        raise ValueError(f"Input 'frequency_hz' should be 50 or 60, got {raw!r}. Ask the user.")
    t = str(raw).strip().lower()
    for w in ("hertz", "hz", "cycles", "cycle", "cps", "~"):
        t = t.replace(w, "")
    try:
        hz = float(t.strip())
    except ValueError:
        raise ValueError(f"Input 'frequency_hz' is not a number I can read: {raw!r}. Give 50 or 60. In North "
                         "America it is 60.")
    if hz not in (50.0, 60.0):
        raise ValueError(f"Input 'frequency_hz' is {raw!r}. The study model covers 50 and 60 hertz systems. Give 50 "
                         "or 60; in North America it is 60.")
    return hz, True


def _numbers(inputs: dict) -> dict:
    """Every number on the sheet read through need(), so '31,378' reads, and range checked so a slip is caught.
    A number field that says 'unknown' or the like is missing, not refused."""
    nums = {}
    for key, (lo, hi, slip) in RANGES.items():
        if _says_nothing(inputs.get(key)):
            continue
        v = need(inputs, key, float)
        if not lo <= v <= hi:
            raise ValueError(f"Input '{key}' is {fmt(v, 3)}, outside {fmt(lo, 3)} to {fmt(hi, 3)}. {slip} Nothing was "
                             "filled in. Read it back and ask.")
        nums[key] = v
    for key in ("clearing_time_s", "clearing_time_cycles"):
        if not _says_nothing(inputs.get(key)):
            nums[key] = need(inputs, key, float, positive=True)
    if not _says_nothing(inputs.get("phase")):
        nums["phase"] = phase_of(inputs["phase"], "phase")
    if nums.get("phase") == 3 and "system_volts" in nums:
        # 277 or 120 on a three-phase system is the line-to-neutral voltage, and the study needs line to line
        line_to_line(nums["system_volts"], 3, "system_volts")
    return nums


def _seconds(nums: dict, hz: float):
    sec, cyc = nums.get("clearing_time_s"), nums.get("clearing_time_cycles")
    return sec if sec is not None else (cyc / hz if cyc is not None else None)


def _wrong_enclosure(inputs: dict):
    v = inputs.get("enclosure_in")
    if _says_nothing(v):
        return None
    low = str(v).lower()
    return v if any(w in low for w in OUTSIDE_WORDS) else None


def _value(inputs: dict, nums: dict, key: str, hz: float = 60.0):
    if key == "clearing_time":
        sec, cyc = nums.get("clearing_time_s"), nums.get("clearing_time_cycles")
        if sec is not None and cyc is not None:
            return f"{_sec(sec)} s ({fmt(cyc)} cycles)"
        if sec is not None:
            return f"{_sec(sec)} s"
        if cyc is not None:
            return f"{_sec(cyc / hz)} s"
        return None
    if key == "phase":
        return None if "phase" not in nums else ("three-phase" if nums["phase"] == 3 else "single-phase")
    if key in RANGES:
        if key not in nums:
            return None
        v = nums[key]
        return {"bolted_fault_amps": f"{v:,.0f} A", "system_volts": f"{fmt(v)} V",
                "working_distance_in": f"{fmt(v)} in", "conductor_gap_mm": f"{fmt(v)} mm"}[key]
    if key == "enclosure_in" and _wrong_enclosure(inputs) is not None:
        return None
    v = inputs.get(key)
    if _says_nothing(v) or _typed_but_not_counted(inputs, key):
        return None
    return str(v)


def _range_check(r, states, key, what, value, lo_lv, hi_lv, lo_mv, hi_mv, volts, unit):
    """One range check whose limits depend on the voltage. With no voltage: PASS only if inside both ranges,
    FAIL only if outside both, and otherwise MARGINAL asking for the line-to-line voltage."""
    if volts is not None:
        lv = volts <= 600
        lo, hi = (lo_lv, hi_lv) if lv else (lo_mv, hi_mv)
        tag = "600 V and under" if lv else "over 600 V"
        ok = lo <= value <= hi
        r.check(f"{what} inside the model's range", ok, f"Range {lo} to {hi} {unit} at {tag}.")
        states[key] = "pass" if ok else "fail"
        return
    in_lv, in_mv = lo_lv <= value <= hi_lv, lo_mv <= value <= hi_mv
    both = f"{lo_lv} to {hi_lv} {unit} at 600 V and under, {lo_mv} to {hi_mv} {unit} over 600 V"
    if in_lv and in_mv:
        r.check(f"{what} inside the model's range", True, f"Inside it at either voltage: {both}.")
        states[key] = "pass"
    elif not in_lv and not in_mv:
        r.check(f"{what} inside the model's range", False, f"Outside it at any voltage: {both}.")
        states[key] = "fail"
    else:
        fits = "600 V and under" if in_lv else "over 600 V"
        r.check(f"{what} inside the model's range", True,
                f"MARGINAL. What is the line-to-line voltage? The range depends on it ({both}), and this fits only "
                f"{fits}. No voltage was given, so it is neither passed nor failed.")
        states[key] = "marginal"


@register("arc-flash-prep", "Arc flash DATA SHEET for the engineer. No incident energy, no PPE level, no boundary.",
          EXAMPLE, TALK)
def arc_flash_prep(inputs: dict) -> Result:
    name = need(inputs, "equipment", str)
    nums = _numbers(inputs)
    hz, hz_said = _frequency(inputs)

    # clearing time given both ways: they have to agree at the system's frequency, or the user has to say which is right
    both_ways = None
    if "clearing_time_s" in nums and "clearing_time_cycles" in nums:
        sec, cyc = nums["clearing_time_s"], nums["clearing_time_cycles"]
        from_cyc = cyc / hz

        def agree(a, b):  # to the third decimal of a second or within 1 percent, whichever is looser
            return abs(a - b) <= max(0.001, 0.01 * max(a, b)) + 1e-12
        if not agree(from_cyc, sec):
            other = 50.0 if hz == 60.0 else 60.0
            hint = (f" They would agree on a {fmt(other, 0)} hertz system ({fmt(cyc)} / {fmt(other, 0)} = "
                    f"{_sec(cyc / other)} s): if that is this system, give frequency_hz {fmt(other, 0)}."
                    if agree(cyc / other, sec) else "")
            raise ValueError(f"Clearing time was given two ways that do not agree: {fmt(cyc)} cycles is "
                             f"{fmt(cyc)} / {fmt(hz, 0)} = {_sec(from_cyc)} s at {fmt(hz, 0)} hertz, but clearing_time_s "
                             f"is {fmt(sec, 3)} s.{hint} Nothing was filled in. Ask the user which one is right and "
                             "give only that one.")
        both_ways = (sec, cyc, from_cyc)

    r = Result("arc-flash-prep", f"Arc flash DATA SHEET for {name}: {NOT_THIS}", inputs, {})
    r.use_table("arc_flash_model_range")
    r.step("What this sheet is", "data an engineer needs to run an arc flash study and print a label",
           NOT_THIS, "Do not put a PPE level or a boundary on anything from this sheet.")

    wrong_enc = _wrong_enclosure(inputs)
    have, missing = [], []
    for key, label, use, hint in FIELDS:
        v = _value(inputs, nums, key, hz)
        if key == "enclosure_in" and wrong_enc is not None:
            missing.append((label + " (the size given is the outside; the study needs the inside of the arcing "
                            "compartment)", hint))
            r.step(label, use, f"WRONG DIMENSION: '{wrong_enc}' is the outside or overall size. Get the "
                   f"{hint}.", "missing")
        elif v is None and _typed_but_not_counted(inputs, key):
            typed, why = _typed_but_not_counted(inputs, key)
            missing.append((f"{label} ('{_clip(typed, 40)}' {why})", hint))
            r.step(label, use, f"MISSING: '{typed}' {why}, so it does not count. Get it: {hint}", "missing")
        elif v is None:
            missing.append((label, hint))
            r.step(label, use, f"MISSING: {hint}", "missing")
        else:
            have.append((label, v))
            r.step(label, use, v, "in hand")
    if hz_said:
        r.step("System frequency", "the model covers 50 and 60 hertz; cycles convert at this frequency",
               f"{fmt(hz, 0)} Hz given", f"{fmt(hz, 0)} Hz")
    else:
        r.step("System frequency", "the model covers 50 and 60 hertz; cycles convert at this frequency",
               "not given", "taken as 60 Hz, as in North America. On a 50 hertz system give frequency_hz 50.")
    if both_ways:
        sec, cyc, from_cyc = both_ways
        r.step("Clearing time, given two ways", f"seconds = cycles / {fmt(hz, 0)}, and the two have to agree",
               f"{fmt(cyc)} / {fmt(hz, 0)} = {_sec(from_cyc)} s, and {_sec(sec)} s given",
               f"they agree: {_sec(sec)} s used")
    elif "clearing_time_cycles" in nums and "clearing_time_s" not in nums:
        cyc = nums["clearing_time_cycles"]
        r.step("Clearing time in seconds", f"seconds = cycles / {fmt(hz, 0)}", f"{fmt(cyc)} / {fmt(hz, 0)}",
               f"{_sec(cyc / hz)} s")
    t = _seconds(nums, hz)
    if t is not None and t > 2:
        r.warn(f"Clearing time {t:.3f} s is over 2 seconds. It is on the sheet as given. Many studies cap the time "
               "at 2 seconds on the idea that a worker can move away; whether this one does is the engineer's call. "
               f"Read it back: if it was read in cycles, it is {t:.3f} / {fmt(hz, 0)} = {t / hz:.3f} s.")
    elif t is not None and t < 0.25 / hz:
        r.warn(f"Clearing time {_sec(t)} s is under a quarter cycle at {fmt(hz, 0)} hertz. It is on the sheet as given. "
               "That is current-limiting fuse territory, and how the study treats it is the engineer's call. Read "
               "it back: a number this small may be seconds typed as cycles.")
    total = len(FIELDS)
    r.step("How complete", "items in hand / items on the sheet", f"{len(have)} / {total}",
           f"{len(have) / total * 100:.0f}%")

    # inside the range the common model covers (says nothing about energy)
    rng = tables.TABLES["arc_flash_model_range"]["values"]
    states = {}
    v = nums.get("system_volts")
    ph = nums.get("phase")
    if ph is not None:
        r.check(f"{'Three' if ph == 3 else 'Single'}-phase inside the model", ph == rng["phases"],
                "The model covers three-phase ac." if ph == 3 else
                "The common model (believed to match IEEE 1584-2018) covers three-phase ac only. A single-phase "
                "system is outside it, and the engineer needs another method. Tell the user so up front.")
        states["phase"] = "pass" if ph == rng["phases"] else "fail"
    if v is not None:
        in_v = rng["volts min"] <= v <= rng["volts max"]
        if ph is None:
            r.warn(f"Phase not given, so I did not say whether {fmt(v)} V is inside the model. The model covers "
                   "three-phase only, and a 240 V panel is often single-phase. Ask.")
        else:
            r.check(f"{fmt(v)} V inside the model's voltage range", in_v,
                    f"Range {rng['volts min']} to {rng['volts max']} V. Outside it the engineer needs another method.")
            states["system_volts"] = "pass" if in_v else "fail"
    f = nums.get("bolted_fault_amps")
    if f is not None:
        _range_check(r, states, "bolted_fault_amps", f"{f / 1000:.1f} kA bolted fault", f / 1000,
                     rng["bolted fault kA min, 600 V and under"], rng["bolted fault kA max, 600 V and under"],
                     rng["bolted fault kA min, over 600 V"], rng["bolted fault kA max, over 600 V"], v, "kA")
    wd = nums.get("working_distance_in")
    if wd is not None:
        ok = wd >= rng["working distance in min"]
        r.check(f"{fmt(wd)} in working distance inside the model's range", ok,
                f"At least {rng['working distance in min']} in.")
        states["working_distance_in"] = "pass" if ok else "fail"
    g = nums.get("conductor_gap_mm")
    if g is not None:
        _range_check(r, states, "conductor_gap_mm", f"{fmt(g)} mm gap", g,
                     rng["gap mm min, 600 V and under"], rng["gap mm max, 600 V and under"],
                     rng["gap mm min, over 600 V"], rng["gap mm max, over 600 V"], v, "mm")

    # the sheet itself: complete, or MARGINAL naming what is missing and how to get each
    if missing:
        first_label, first_hint = missing[0]
        r.check("Data sheet complete for the engineer", True,
                f"MARGINAL. {len(missing)} of {total} still missing. First: {first_label}: {first_hint}."
                + (" Each of the others has a line on the worksheet saying how to get it." if len(missing) > 1
                   else ""))
    else:
        r.check("Data sheet complete for the engineer", True, f"All {total} in hand.")

    r.warn("THIS SHEET GIVES NO INCIDENT ENERGY, NO PPE LEVEL, AND NO ARC FLASH BOUNDARY. Only an engineer's "
           "study does. Do not guess a PPE category from the fault current.")
    r.warn("Collect this with the covers on: nameplates, drawings, submittals, the coordination study. Do not open "
           "energized gear to read a number.")
    r.warn("Higher fault current does not always mean more energy. Arcing current is lower than bolted fault "
           "current, and a lower current can ride a breaker's curve longer. Only the study tells.")
    if inputs.get("fault_current_source") and "infinite" in str(inputs["fault_current_source"]).lower():
        r.warn("An infinite-bus fault number is high on purpose. For arc flash the engineer also needs the low case, "
               "so get the utility's real number.")
    r.warn("Labels go stale. A changed transformer, breaker setting, or utility feed changes the answer. "
           "Write down the date and where every number came from.")

    fails = [c.name for c in r.checks if c.state == "fail"]
    margs = [c for c in r.checks if c.state == "marginal"]
    if fails:
        ready = (f"FAIL: outside the range the study model covers: {'; '.join(fails)}. The engineer needs another "
                 "method for this gear.")
        if missing:
            ready += f" Also {len(missing)} of {total} still missing."
    elif margs:
        need_v = [c.name for c in margs if c.name != "Data sheet complete for the engineer"]
        ready = "MARGINAL: "
        if need_v:
            ready += ("What is the line-to-line voltage? The model's range depends on it, so these are neither "
                      f"passed nor failed: {'; '.join(need_v)}. ")
        if missing:
            ready += margs[-1].detail[len("MARGINAL. "):]
    else:
        ready = f"COMPLETE: all {total} in hand, and every number given is inside the model's range."
    r.answer = {
        "what this is": f"Data sheet only. {NOT_THIS}",
        "sheet": ready,
        "in hand": f"{len(have)} of {total}",
        "still missing": "; ".join(lbl for lbl, _ in missing) if missing else "nothing on the sheet",
    }
    if missing and any(lbl.startswith("Bolted fault") for lbl, _ in missing):
        r.answer["do next"] = "run fault-current for this bus"
    verdict = "fail" if fails else ("marginal" if margs else "pass")
    r.figure_svg = _figure(name, inputs, nums, hz, len(have), total, states, wrong_enc, verdict)
    return r


def _clip(s: str, n: int) -> str:
    s = str(s)
    return s if len(s) <= n else s[: n - 3].rstrip() + "..."


def _figure(name, inputs, nums, hz, n_have, total, states, wrong_enc, verdict) -> str:
    c = svg.Canvas(900, 560, "Arc flash data sheet", _clip(f"{name}. For the engineer. Not a label.", 90))
    c.rect(28, 82, 844, 44, svg.RISK_TINT, svg.RISK, 2, rx=6)
    c.text(450, 110, "NO INCIDENT ENERGY.  NO PPE LEVEL.  NO BOUNDARY.  Data only.", 15.5, svg.RISK,
           "middle", "700")
    cols = [40, 466]
    y0, rh, per = 140, 40, 9
    for i, (key, label, _, _) in enumerate(FIELDS):
        col, row = divmod(i, per)
        x, y = cols[col], y0 + row * rh
        v = _value(inputs, nums, key, hz)
        st = states.get(key)
        c.text(x, y + 13, label, 11.5, svg.SECONDARY)
        if key == "enclosure_in" and wrong_enc is not None:
            c.text(x, y + 31, "WRONG: outside size, need inside", 13.5, svg.RISK, "start", "700")
        elif v is None and _typed_but_not_counted(inputs, key):
            c.text(x, y + 31, _clip(f"MISSING  '{_typed_but_not_counted(inputs, key)[0]}'", 44), 13.5, svg.RISK,
                   "start", "700")
        elif v is None:
            c.text(x, y + 31, "MISSING", 13.5, svg.RISK, "start", "700")
        elif st == "fail":
            c.text(x, y + 31, _clip(f"FAIL  {v}  outside the model", 44), 13.5, svg.RISK, "start", "700")
        elif st == "marginal":
            c.text(x, y + 31, _clip(f"CHECK  {v}  needs the voltage", 44), 13.5, svg.ACCENT, "start", "700")
        else:
            c.text(x, y + 31, _clip(v, 44), 13.5, svg.INK, "start", "600")
        c.line(x, y + rh - 3, x + 394, y + rh - 3, svg.BORDER, 1)
    # summary in the last slot of the second column (16 fields fill 9 + 7, so the last two slots are free)
    sy = y0 + (per - 1) * rh + 26
    word = {"fail": "FAIL", "marginal": "MARGINAL", "pass": "COMPLETE"}[verdict]
    fill, stroke = {"fail": (svg.RISK_TINT, svg.RISK), "marginal": (svg.ACCENT_TINT, svg.ACCENT),
                    "pass": (svg.OK_TINT, svg.OK)}[verdict]
    c.tag(cols[1], sy, f"{word}  {n_have} of {total} in hand, {total - n_have} missing", fill, stroke, svg.INK, 14,
          anchor="start")
    c.caption("Data for the engineer's study. It is not a label and sets no PPE.")
    return c.render()
