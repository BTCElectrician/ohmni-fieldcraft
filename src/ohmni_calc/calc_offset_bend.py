"""Offset bend: where the marks go for an offset, a stub 90, back-to-back 90s, saddles, and a rolling offset."""
from __future__ import annotations

import math
import re

from . import chicago, svg, methods, tables
from . import local_codes
from .core import Result, feet_inches, fmt, inches, need, number_from_text, register, article

KINDS = {
    "offset": "offset",
    "stub": "stub", "stub-90": "stub", "stub90": "stub", "90": "stub", "stub-up": "stub",
    "back-to-back": "back-to-back", "back-to-back-90": "back-to-back", "back-to-back-90s": "back-to-back",
    "three-point-saddle": "three-point-saddle", "3-point-saddle": "three-point-saddle",
    "three-point": "three-point-saddle", "3-point": "three-point-saddle",
    "four-point-saddle": "four-point-saddle", "4-point-saddle": "four-point-saddle",
    "four-point": "four-point-saddle", "4-point": "four-point-saddle",
    "rolling-offset": "rolling-offset", "rolling": "rolling-offset", "roll": "rolling-offset",
}

TITLES = {"offset": "Offset", "stub": "Stub 90", "back-to-back": "Back-to-back 90s",
          "three-point-saddle": "Three-point saddle", "four-point-saddle": "Four-point saddle",
          "rolling-offset": "Rolling offset"}

SADDLE3_MULTIPLIER = 2.5        # field number printed on most benders, inches of spread per inch of height
SADDLE3_SHRINK_PER_IN = 3 / 16  # field number, shrink from the pipe end to the center mark
SADDLE3_HALF_ANGLE = 22.5       # each half of a three-point saddle is an offset at 22-1/2 degrees
WORKING_ANGLES = (45, 30, 22.5, 10)      # the angles a crew bends offsets at, steepest first

# Smallest bend radius to the centerline, one shot and full shoe benders. The same key and values are used by
# another calculator in this pack, so the two agree whichever loads first.
tables.TABLES.setdefault("bend_radius_one_shot_in", {
    "basis": "rule",
    "believed_to_match": "Chapter 9 Table 2, one shot and full shoe benders",
    "values": {"1/2": 4.0, "3/4": 4.5, "1": 5.75, "1-1/4": 7.25, "1-1/2": 8.25, "2": 9.5, "2-1/2": 10.5,
               "3": 13.0, "3-1/2": 15.0, "4": 16.0, "5": 24.0, "6": 30.0},
})
# PVC is bent with heat, not a shoe: its bends take the "other bends" minimum. Same key and values as parallel-rack.
tables.TABLES.setdefault("bend_radius_other_in", {
    "basis": "rule",
    "believed_to_match": "Chapter 9 Table 2, other bends. The printed heading is only 'Other Bends'; this pack "
                         "reads it as segment bends and every bend not made with a one shot or full shoe bender",
    "values": {"1/2": 4.0, "3/4": 5.0, "1": 6.0, "1-1/4": 8.0, "1-1/2": 10.0, "2": 12.0, "2-1/2": 15.0,
               "3": 18.0, "3-1/2": 21.0, "4": 24.0, "5": 30.0, "6": 36.0},
})
# The shoe's radius, when the user does not give it: the heavy end a hand or one-shot shoe runs to. A clean pass on a
# radius test has to hold at this radius; a FAIL needs the job to fail at the code minimum. Same key as
# parallel-rack.
tables.TABLES.setdefault("bend_shoe_heavy_end_factor", {
    "basis": "product",
    "believed_to_match": "Not a code value: this pack's own line. This pack's own heavy end for a hand or one-shot bender shoe: the centerline radius "
                         "taken as up to this many times the code minimum for the size. Unverified.",
    "values": {"hand or one-shot shoe, times the code minimum": 1.5},
})


def _heavy_factor() -> float:
    v = tables.TABLES["bend_shoe_heavy_end_factor"]["values"]
    while isinstance(v, (dict, list, tuple)):
        v = next(iter(v.values())) if isinstance(v, dict) else v[0]
    return float(v)

EXAMPLE = {
    "kind": "offset",
    "depth": 6,
    "angle": 30,
    "to_obstruction": 24,
    "trade_size": "1/2",
    "conduit_type": "EMT",
    "stick_length": "10 ft",
}

TALK = [
    "What are you bending: an offset, a stub 90, back-to-back 90s, a three-point saddle, a four-point saddle, or a rolling offset?",
    "How deep is the offset, in inches, or how tall is the thing you are saddling over? For a stub, how tall is the stub, in inches?",
    "How far is it from the end of the pipe to the obstruction, in inches? For a three-point saddle, to the center of it.",
    "What angle are you bending, in degrees? 10, 22-1/2, 30, 45?",
    "What size pipe, and is it EMT or rigid? The size sets the tightest bend the pipe can take, and that decides how "
    "small an offset or saddle can be.",
    "What is the centerline radius of your bender's shoe, off the bender or its chart, in inches?",
    "For a 90, what take-up and what gain are cast on your bender, in inches?",
    "For back-to-back 90s, how far apart outside to outside, in inches? For a four-point saddle, how wide is the "
    "obstruction along the run, in inches? For a rolling offset, the rise and the roll, in inches.",
    "How long is the piece you are bending: a 10 foot stick, a 20, or a cut piece? If cut, how long?",
]

# Plausible ranges, inches unless named. A number outside one is almost always feet typed as inches or the reverse.
RANGES = {
    "depth": (0.25, 120), "to_obstruction": (0, 240), "rise": (0, 120), "roll": (0, 120), "height": (0.25, 60),
    "width": (0, 240), "stub_height": (1, 240), "takeup": (1, 30), "gain": (0.25, 30), "back_to_back": (1, 240),
    "stick_length": (0, 240), "shoe_radius_in": (1, 60),   # a short cut piece is real; the geometry judges it
}
ANGLE_RANGE = (1, 89)   # degrees
_DEGREE_WORDS = re.compile(r"\s*(?:°|degrees?|degs?\.?|deg\.?)\s*$", re.IGNORECASE)


def inch_input(inputs: dict, key: str, lo: float, hi: float, default=None) -> float:
    """An inches input read the way the user says it: 30, '1-1/2', '4 ft 6', 4'-6". Out of range, the refusal names the
    feet-for-inches slip. Shared with parallel-rack."""
    if inputs.get(key) in (None, ""):
        if default is not None:
            return default
        raise ValueError(f"Missing input: {key}, in inches. Ask the user for it. Do not guess.")
    raw = inputs[key]
    if isinstance(raw, str):
        v = number_from_text(raw, key if key.endswith("_in") else key + "_in")
        if v is None:
            raise ValueError(f"Input '{key}' is inches, written like 30, 1-1/2, or 4 ft 6. Got {raw!r}. Ask the user.")
    else:
        v = need(inputs, key, float)
    if v < lo:
        raise ValueError(f"Input '{key}' is {fmt(v, 3)} inches, under {fmt(lo, 3)}. This one is in inches. If the user said "
                         f"feet, pass it with the unit, like '{fmt(v, 3)} ft', and it reads as inches. Read it back and ask.")
    if v > hi:
        raise ValueError(f"Input '{key}' is {fmt(v, 3)} inches, that is {fmt(v / 12, 1)} feet, over the {fmt(hi)} "
                         "inches this takes. Check it was not converted twice or given in the wrong unit. Read it "
                         "back and ask.")
    return v + 0      # "-0" is zero, and never prints as -0


def angle_input(inputs: dict, key: str = "angle", hi: float = ANGLE_RANGE[1]) -> float:
    """A bend angle in degrees, said the user's way: 30, '22-1/2', '22-1/2 degrees', '30 deg', '30°'.
    Shared with parallel-rack, where a rack of 90s is real (hi=90)."""
    if inputs.get(key) in (None, ""):
        raise ValueError(f"Missing input: {key}, in degrees. Ask what angle they bend: 10, 22-1/2, 30, 45. Do not "
                         "guess. The marks move with it.")
    raw = inputs[key]
    if isinstance(raw, str):
        a = number_from_text(_DEGREE_WORDS.sub("", raw.replace("°", " deg")), key)
        if a is None:
            raise ValueError(f"Input '{key}' is the bend angle in degrees, written like 30, 22-1/2, or 22-1/2 "
                             f"degrees. Got {raw!r}. Ask the user.")
    else:
        a = need(inputs, key, float)
    lo = ANGLE_RANGE[0]
    if not lo <= a <= hi:
        raise ValueError(f"Input '{key}' is {fmt(a, 3)}. It is the bend angle in degrees, from {lo} to {hi}. If that "
                         "number was a length, it went in the wrong place. Ask.")
    return a


def pipe_od(conduit_type, trade_size: str) -> tuple:
    """(table column kind, outside diameter) for a pipe the user named. An unknown size is refused, never drawn as 1/2."""
    kind = methods.pipe_kind(conduit_type, "conduit_type")
    col = "EMT" if kind == "EMT" else "RMC"
    ts = tables.norm_trade_size(trade_size)
    vals = tables.TABLES["conduit_od_in"]["values"]
    if ts not in vals:
        raise ValueError(f"Pipe size {trade_size!r} is not one this pack knows. Trade sizes: {', '.join(vals)}. "
                         "Ask the user. Do not guess.")
    od = vals[ts][tables.TABLES["conduit_od_in"]["columns"].index(col)]
    if not od:
        raise ValueError(f"{kind} does not come in {ts} inch in this pack's table. Ask the user which pipe it is.")
    return kind, float(od)


def _kind(raw: str) -> str:
    k = str(raw).strip().lower().replace("_", "-").replace(" ", "-")
    if k not in KINDS:
        raise ValueError(f"Unknown kind '{raw}'. Ask which one: offset, stub, back-to-back, "
                         "three-point-saddle, four-point-saddle, or rolling-offset.")
    return KINDS[k]


def _tape(x: float) -> str:
    return f"{x:.3f} in ({inches(x)})"


def _deg(a: float) -> str:
    return "22-1/2" if abs(a - 22.5) < 1e-9 else f"{a:g}"


def _min_radius(r: Result, ts: str, table: str = "bend_radius_one_shot_in") -> float:
    """Smallest centerline bend radius for the trade size, from the code table."""
    vals = tables.TABLES[table]["values"]
    if ts not in vals:
        raise ValueError(f"No smallest bend radius for {ts} inch pipe in this pack. Ask the user the pipe size.")
    v = vals[ts]
    if isinstance(v, (list, tuple)):
        v = v[0]
    r.use_table(table)
    return float(v)


def _steepest(depth: float, radius: float) -> float:
    """The steepest angle two opposite bends at this radius can make this depth with: 2 R (1 - cos A) = depth."""
    x = depth / (2 * radius)
    return 90.0 if x >= 1 else math.degrees(math.acos(1 - x))


def _fit(r: Result, name: str, ok, unknowns: list, say_pass, say_fail, short_fail: str) -> tuple:
    """Work one check at every value an unknown could take. unknowns: (key, least, most, question, short words,
    fail words), where `least` leaves the least room and `most` the most. Known values have least == most.
    Passes at the least: PASS. Fails at the most: FAIL. Between: MARGINAL, asking what settles it.
    Returns (state, long text, short text)."""
    least = {u[0]: u[1] for u in unknowns}
    most = {u[0]: u[2] for u in unknowns}
    still_open = [u for u in unknowns if abs(u[1] - u[2]) > 1e-12]
    if ok(**least):
        r.check(name, True, say_pass(least))
        return "pass", "", ""
    if not ok(**most):
        text = say_fail(most) + "".join(" " + u[5] for u in still_open)
        r.check(name, False, text)
        return "fail", text, short_fail
    settles = [u for u in still_open if ok(**dict(least, **{u[0]: u[2]}))] or still_open
    text = "MARGINAL. " + " ".join(u[3] for u in settles) + " " + say_fail(least)
    r.check(name, True, text)
    return "marginal", text, " or ".join(u[4] for u in settles) + " decides"


def _depth_two_bends(radius: float, angle: float) -> float:
    """Two opposite bends at this centerline radius with nothing straight between them move the pipe this far."""
    return 2 * radius * (1 - math.cos(math.radians(angle)))


def _offset_room(r: Result, depth: float, angle: float, radius: tuple, stick: float, approach: float) -> list:
    """Minimum centerline stock and run with no straight tails. Both increase with bend radius.
    The depth check already covers radii too large to make the offset at all."""
    a = math.radians(angle)
    upper = min(radius[1], depth / _depth_two_bends(1.0, angle))
    radius = ("R", max(upper, radius[2]), *radius[2:])

    def lengths(R):
        straight = max(0.0, depth - _depth_two_bends(R, angle)) / math.sin(a)
        return 2 * R * a + straight, 2 * R * math.sin(a) + straight * math.cos(a), straight

    for R in dict.fromkeys(radius[1:3]):
        developed, travel, straight = lengths(R)
        r.step(f"Offset at {R:g} in radius, no straight tails",
               "straight = (depth - rise of both arcs) / sin(angle). Stock = two arcs + straight. "
               "Run = two arc projections + straight x cos(angle)",
               f"{depth:g} in depth, {a:.5f} radians, {straight:.3f} in between arcs",
               f"{developed:.3f} in of pipe, {travel:.3f} in before the obstruction")

    def compare(name, index, available, unit, short):
        def detail(v):
            return (f"The curves and straight between them need at least {lengths(v['R'])[index]:.3f} in "
                    f"{unit} at {v['R']:g} in radius. You have {available:g} in.")
        return _fit(r, name, lambda R: lengths(R)[index] <= available + 1e-9, [radius], detail, detail, short)

    return [compare("Developed offset length", 0, stick, "of pipe", "piece too short"),
            compare("Room before the obstruction", 1, approach, "before the obstruction", "approach too short")]


@register("offset-bend", "Marks from the pipe end for an offset, stub 90, back-to-back, saddles, or a rolling offset.",
          EXAMPLE, TALK)
def offset_bend(inputs: dict) -> Result:
    kind = _kind(need(inputs, "kind", str))
    raw_type = inputs.get("conduit_type")
    ctype = methods.pipe_kind(raw_type, "conduit_type") if raw_type not in (None, "") else None
    local_codes.uses(method=raw_type, resolved=local_codes.pipe_word(ctype), where="this pipe")
    r = Result("offset-bend", f"{TITLES[kind]}: bending marks", inputs, {})
    if inputs.get("stick_length") in (None, ""):
        raise ValueError("Missing input: stick_length. Ask how long the piece being bent is: a 10 ft stick, a 20, "
                         "or the cut length. Every fit depends on it. Do not guess.")
    stick = inch_input(inputs, "stick_length", *RANGES["stick_length"])
    if stick <= 0:
        raise ValueError("Input 'stick_length' has to be more than zero inches. Ask how long the piece is.")
    ts = str(inputs.get("trade_size") or "").strip()
    if ts:
        _, od = pipe_od(raw_type if ctype else "EMT", ts)
        ts = tables.norm_trade_size(ts)
        r.use_table("conduit_od_in")
        if ctype is None:
            r.step("Pipe kind for the drawing", "not given; kind does not change these marks", "", "drawn as EMT")
    else:
        od = 0.75
        r.step("Pipe size for the drawing", "not given", "", "drawn as a plain 3/4 inch line, size unknown")
    ctype = ctype or "EMT"
    if ts:
        pipe_desc = f"{ts} inch {ctype}" if raw_type not in (None, "") else f"{ts} inch pipe"
    else:
        pipe_desc = f"{ctype}, size not given" if raw_type not in (None, "") else "pipe size not given"

    def size_needed(why: str) -> None:
        if not ts:
            raise ValueError(f"Missing input: trade_size. Ask the pipe size. {why} Do not guess.")

    def bend_radius(why: str) -> tuple:
        """The radius every bend test uses: the user's shoe when it is given, else from the code minimum (FAIL side)
        to the pack's heavy end (PASS side). Returns the unknown for _fit and the code minimum."""
        size_needed(why)
        heat = raw_type not in (None, "") and ctype in ("PVC40", "PVC80")
        code = _min_radius(r, ts, "bend_radius_other_in" if heat else "bend_radius_one_shot_in")
        if inputs.get("shoe_radius_in") not in (None, ""):
            shoe = inch_input(inputs, "shoe_radius_in", *RANGES["shoe_radius_in"])
            if shoe < code - 1e-9:
                raise ValueError(f"A shoe radius of {inches(shoe)} is under the {inches(code)} the code table gives "
                                 f"as the smallest for {ts} inch pipe, so it is likely misread. It is the centerline "
                                 "radius off the bender or its chart. Read it back and ask.")
            r.step("Bend radius, your shoe", "centerline radius off your bender", "", _tape(shoe))
            return ("R", shoe, shoe, "", "", ""), code
        if heat:
            r.step("Bend radius, PVC bent with heat", "the code's smallest radius for other bends", f"{ts} inch",
                   _tape(code))
            return ("R", code, code, "", "", ""), code
        factor = _heavy_factor()
        r.use_table("bend_shoe_heavy_end_factor")
        heavy = code * factor
        r.step("Bend radius, shoe not given", "code smallest to the pack's heavy end, code smallest x 1.5",
               f"{code:g} to {code:g} x {factor:g}", f"{code:g} in to {heavy:g} in")
        return ("R", heavy, code, "What centerline radius is on your bender's shoe or its chart? Give shoe_radius_in.",
                "the shoe radius", f"That is at the code's smallest radius, {inches(code)}, so no shoe makes it."), code

    def offset_radius(depth: float, angle: float, what: str, saddle3: bool = False, approach=None) -> tuple:
        """Two opposite bends take 2 R (1 - cos A) of depth with nothing straight between them. A three-point
        saddle's rise takes the same test at 22-1/2, each half being an outer bend and half the center 45."""
        unknown, code = bend_radius(f"The tightest bend the pipe can take decides how small a {what} can be.")
        for rad, said in ((unknown[2], "at the smallest radius"), (unknown[1], "at the radius used for a pass")):
            r.step(f"{what[0].upper() + what[1:]} two {_deg(angle)} degree bends take {said}, {rad:g} in",
                   "2 x bend radius to the centerline x (1 - cos angle)",
                   f"2 x {rad:g} x (1 - cos {_deg(angle)})", _tape(_depth_two_bends(rad, angle)))
            if unknown[1] == unknown[2]:
                break

        def fails(v):
            rad = v["R"]
            need_d = _depth_two_bends(rad, angle)
            top = math.floor(_steepest(depth, rad) * 2) / 2
            if saddle3:
                return (f"{article(inches(depth), cap=True)} saddle is too low for a 45 and two 22-1/2s at a radius of {inches(rad)}: "
                        f"the bends take {inches(need_d)} of rise by themselves. Go over it with a four-point "
                        f"saddle at {fmt(top, 1)} degrees or less.")
            works = next((a for a in WORKING_ANGLES if a <= top), None)
            return (f"{article(inches(depth), cap=True)} {what} at {_deg(angle)} degrees cannot be bent at a radius of {inches(rad)}: "
                    f"two bends take {inches(need_d)} by themselves. Bend {fmt(top, 1)} degrees or less" +
                    (f"; {_deg(works)} works." if works else "."))
        fit = _fit(r, "Bend radius room", lambda R: depth >= _depth_two_bends(R, angle) - 1e-9, [unknown],
                    lambda v: f"{inches(depth)} {what} against the {inches(_depth_two_bends(v['R'], angle))} two "
                              f"bends take at a radius of {inches(v['R'])}.",
                    fails, f"{inches(depth)} is under the {inches(_depth_two_bends(unknown[2], angle))} "
                           f"two {_deg(angle)}s need")
        if approach is not None and fit[0] != "fail":
            outcomes.extend(item for item in _offset_room(r, depth, angle, unknown, stick, approach)
                            if item[0] != "pass")
        return fit

    if kind in ("offset", "rolling-offset", "four-point-saddle"):
        angle = angle_input(inputs)

    marks: list = []        # (number in the order the user makes them, inches from the pipe end)
    geo: dict = {}
    outcomes: list = []     # (state, long text, short text) for every check that did not pass clean
    gain_known, gain_val, gain_hi = True, 0.0, 0.0      # only 90s have a gain

    def room_first(name: str, first: float, num: int) -> None:
        if first > 0:
            r.check(name, True, f"Mark {num} is {inches(first)} from the end.")
            return
        text = (f"Mark {num} falls {inches(-first)} past the end of the pipe." if first < 0 else
                f"Mark {num} lands on the end of the pipe, with no pipe for the bender to hold.")
        r.check(name, False, text + " Start farther back or bend a steeper angle.")
        outcomes.append(("fail", text, f"mark {num} past the pipe end" if first < 0 else f"mark {num} at the end"))

    if kind in ("offset", "rolling-offset"):
        x_obs = inch_input(inputs, "to_obstruction", *RANGES["to_obstruction"])
        if kind == "offset":
            depth = inch_input(inputs, "depth", *RANGES["depth"])
            what = "Offset depth"
        else:
            rise = inch_input(inputs, "rise", *RANGES["rise"])
            roll = inch_input(inputs, "roll", *RANGES["roll"])
            if rise < 0 or roll < 0 or rise + roll <= 0:
                raise ValueError("Inputs 'rise' and 'roll' should be zero or more, and not both zero.")
            depth = math.hypot(rise, roll)
            r.step("True offset", "square root of (rise squared + roll squared)",
                   f"sqrt({rise:g} x {rise:g} + {roll:g} x {roll:g}) = sqrt({rise * rise + roll * roll:g})",
                   _tape(depth))
            tilt = math.degrees(math.atan2(roll, rise))
            r.step("Roll of the bend plane", "angle off plumb = arctan(roll / rise)",
                   f"arctan({roll:g} / {rise:g})", f"{tilt:.1f} degrees off plumb")
            what = "True offset"
        size_needed("The smallest bend the pipe can take decides how shallow an offset can be.")
        mult = tables.offset_multiplier(angle)
        per_in = tables.offset_shrink_per_inch(angle)
        between = depth * mult
        shrink = depth * per_in
        r.step(f"Multiplier at {angle:g} degrees", "1 / sin(angle)", f"1 / sin({angle:g})", f"{mult:.3f}")
        r.step("Distance between marks", f"{what.lower()} x multiplier", f"{depth:.3f} x {mult:.3f}", _tape(between))
        r.step(f"Shrink per inch at {angle:g} degrees", "tan(angle / 2)", f"tan({angle / 2:g})", f"{per_in:.3f}")
        r.step("Shrink", f"{what.lower()} x shrink per inch", f"{depth:.3f} x {per_in:.3f}", _tape(shrink))
        m1 = x_obs + shrink
        m2 = m1 - between
        r.step("Mark 1, made first: the bend that lands at the obstruction",
               "distance to the obstruction + shrink", f"{x_obs:g} + {shrink:.3f}", _tape(m1))
        r.step("Mark 2: measure back toward the end", "mark 1 - distance between marks",
               f"{m1:.3f} - {between:.3f}", _tape(m2))
        marks = [(1, m1), (2, m2)]
        far = stick - shrink
        r.step("Where the far end of the stick lands along the run", "stick length - shrink",
               f"{stick:g} - {shrink:.3f}", f"{far:.3f} in ({feet_inches(far)})")
        room_first("Room for the first bend", m2, 2)
        res = offset_radius(depth, angle, "offset" if kind == "offset" else "true offset", approach=x_obs)
        if res[0] != "pass":
            outcomes.append(res)
        if between < 6:
            r.warn(f"The marks are only {inches(between)} apart. On a hand bender the second bend can run into the "
                   "first. Drop to a smaller angle to spread them out.")
        r.warn("Both marks go on the bender's arrow. Bend the first, roll the pipe half a turn, and bend the second "
               "so it comes back parallel. Sight down it before you call it done.")
        r.warn("Shrink here is the trig, tan of half the angle. Bender charts round it (1/4 inch per inch at 30 "
               "degrees, 3/8 at 45). On a deep offset the two part by an eighth or so.")
        if kind == "rolling-offset":
            r.warn(f"Bend it as a plain {inches(depth)} offset, then roll the pipe so the bends lean "
                   f"{tilt:.0f} degrees off plumb before you set it. Check the roll with a torpedo level and a "
                   "square, not by eye.")
        answer_marks = f"{inches(m1)} then {inches(m2)} from the end"
        r.answer = {"marks": answer_marks, "distance between marks": inches(between), "shrink": inches(shrink),
                    "far end of the stick lands at": feet_inches(far)}
        if kind == "rolling-offset":
            r.answer = {"marks": answer_marks, "true offset": inches(depth),
                        "roll the bends": f"{tilt:.0f} degrees off plumb",
                        "distance between marks": inches(between), "shrink": inches(shrink),
                        "far end of the stick lands at": feet_inches(far)}
        r.answer["bend order"] = "Mark 1 is the far bend, made first. Mark 2 is nearest the pipe end."
        headline = f'1 far {inches(m1)}, 2 near {inches(m2)}. Shrink {inches(shrink)}'
        geo = {"angle": angle, "depth": depth, "between": between, "x_obs": x_obs, "label": (
            f'offset {inches(depth)}' if kind == "offset" else f'true offset {inches(depth)}')}
        if kind == "rolling-offset":
            geo["rise"], geo["roll"], geo["tilt"] = rise, roll, tilt
        sub = (f"{inches(depth)} {'true offset' if kind == 'rolling-offset' else 'offset'} at {angle:g} degrees "
               f"in {pipe_desc}. Marks measured from the end of the pipe.")

    elif kind == "four-point-saddle":
        h = inch_input(inputs, "height", *RANGES["height"])
        width = inch_input(inputs, "width", *RANGES["width"])
        x_obs = inch_input(inputs, "to_obstruction", *RANGES["to_obstruction"])
        if h <= 0 or width < 0:
            raise ValueError("Input 'height' should be more than zero and 'width' zero or more.")
        size_needed("The smallest bend the pipe can take decides how low a saddle can be.")
        mult = tables.offset_multiplier(angle)
        per_in = tables.offset_shrink_per_inch(angle)
        between = h * mult
        shrink = h * per_in
        r.step(f"Multiplier at {angle:g} degrees", "1 / sin(angle)", f"1 / sin({angle:g})", f"{mult:.3f}")
        r.step("Distance between marks, each offset", "height x multiplier", f"{h:g} x {mult:.3f}", _tape(between))
        r.step(f"Shrink per inch at {angle:g} degrees", "tan(angle / 2)", f"tan({angle / 2:g})", f"{per_in:.3f}")
        r.step("Shrink, each offset", "height x shrink per inch", f"{h:g} x {per_in:.3f}", _tape(shrink))
        m1 = x_obs + shrink
        m2 = m1 - between
        m3 = m1 + width
        m4 = m3 + between
        r.step("Mark 1, made first: top of the first offset, at the near face",
               "distance to the near face + shrink", f"{x_obs:g} + {shrink:.3f}", _tape(m1))
        r.step("Mark 2: back toward the end", "mark 1 - distance between marks", f"{m1:.3f} - {between:.3f}",
               _tape(m2))
        r.step("Mark 3: top of the second offset, at the far face", "mark 1 + width of the obstruction",
               f"{m1:.3f} + {width:g}", _tape(m3))
        r.step("Mark 4", "mark 3 + distance between marks", f"{m3:.3f} + {between:.3f}", _tape(m4))
        total = 2 * shrink
        far = stick - total
        r.step("Total shrink, two offsets", "2 x shrink", f"2 x {shrink:.3f}", _tape(total))
        r.step("Where the far end of the stick lands along the run", "stick length - total shrink",
               f"{stick:g} - {total:.3f}", f"{far:.3f} in ({feet_inches(far)})")
        marks = [(1, m1), (2, m2), (3, m3), (4, m4)]
        room_first("Room for the first bend", m2, 2)
        res = offset_radius(h, angle, "saddle height")
        if res[0] != "pass":
            outcomes.append(res)
        r.warn("A four-point saddle is two offsets back to back. The width is measured along the run, face to "
               "face of the obstruction. Add a little to it if you want air on both sides.")
        r.warn("Keep all four bends in one plane. Sight down the pipe after each bend. A dog leg here shows on "
               "the wall.")
        r.answer = {"marks": f"{inches(m1)}, {inches(m2)}, {inches(m3)}, {inches(m4)} from the end",
                    "distance between marks": inches(between), "total shrink": inches(total),
                    "far end of the stick lands at": feet_inches(far)}
        headline = (f'Marks {inches(m1)}, {inches(m2)}, {inches(m3)}, {inches(m4)}. '
                    f'Shrink {inches(total)}')
        geo = {"angle": angle, "depth": h, "between": between, "x_obs": x_obs, "width": width,
               "label": f'saddle {inches(h)}'}
        sub = f"{inches(h)} tall, {inches(width)} wide, at {angle:g} degrees in {pipe_desc}. Marks from the pipe end."

    elif kind == "three-point-saddle":
        h = inch_input(inputs, "height", *RANGES["height"])
        x_c = inch_input(inputs, "to_obstruction", *RANGES["to_obstruction"])
        if h <= 0:
            raise ValueError("Input 'height' should be more than zero inches.")
        size_needed("The smallest bend the pipe can take decides how low a saddle can be.")
        shrink_c = h * SADDLE3_SHRINK_PER_IN
        spread = h * SADDLE3_MULTIPLIER
        m1 = x_c + shrink_c
        m2 = m1 - spread
        m3 = m1 + spread
        r.step("Shrink to the center", "height x 3/16", f"{h:g} x 0.1875", _tape(shrink_c))
        r.step("Center mark, made first", "distance to the center of the obstruction + shrink",
               f"{x_c:g} + {shrink_c:.3f}", _tape(m1))
        r.step("Spread to each outer mark", "height x 2-1/2", f"{h:g} x 2.5", _tape(spread))
        r.step("Mark 2, toward the end", "center mark - spread", f"{m1:.3f} - {spread:.3f}", _tape(m2))
        r.step("Mark 3, away from the end", "center mark + spread", f"{m1:.3f} + {spread:.3f}", _tape(m3))
        total = 2 * shrink_c
        far = stick - total
        r.step("Total shrink, both sides", "2 x shrink to the center", f"2 x {shrink_c:.3f}", _tape(total))
        r.step("Where the far end of the stick lands along the run", "stick length - total shrink",
               f"{stick:g} - {total:.3f}", f"{far:.3f} in ({feet_inches(far)})")
        peak = spread * math.sin(math.radians(22.5))
        r.step("How high the hump rises with sharp bends", "spread x sin(22.5)", f"{spread:.3f} x 0.383",
               _tape(peak))
        marks = [(1, m1), (2, m2), (3, m3)]
        room_first("Room for the first outer bend", m2, 2)
        # Each half of the saddle is an offset at 22-1/2 (an outer bend and half the center 45), so the rise
        # takes the same test as an offset at 22-1/2.
        res = offset_radius(h, SADDLE3_HALF_ANGLE, "saddle height", saddle3=True)
        if res[0] != "pass":
            outcomes.append(res)
        r.warn("The center mark goes on the bender's saddle mark (the notch or teardrop), not the arrow. Bend it "
               "to 45. The outer marks go on the arrow at 22-1/2, bent the other way.")
        r.warn(f"2-1/2 and 3/16 are the field numbers on most benders. With sharp bends the hump only rises "
               f"{inches(peak)} on {article(inches(h))} height, and the bend radius takes a little more. Measure to the "
               "top of what you cross and add your air, or bump the outer bends a hair past 22-1/2.")
        r.answer = {"marks": f"center {inches(m1)}, then {inches(m2)} and {inches(m3)} from the end",
                    "spread each side": inches(spread), "total shrink": inches(total),
                    "far end of the stick lands at": feet_inches(far)}
        headline = f'Center {inches(m1)}, outers {inches(m2)} and {inches(m3)}. Shrink {inches(total)}'
        geo = {"depth": h, "spread": spread, "x_obs": x_c, "label": f'saddle {inches(h)}'}
        sub = f"{inches(h)} saddle, 45 in the center, 22-1/2 each side, {pipe_desc}. Marks from the pipe end."

    else:  # stub and back-to-back need the bender's take-up
        s_h = inch_input(inputs, "stub_height", *RANGES["stub_height"])
        rad_u, code_r = bend_radius("Each leg of a 90 has to hold the bend's radius, and the size sets it.")
        if raw_type not in (None, ""):
            od_lo = od_hi = pipe_od(raw_type, ts)[1]
        else:       # pipe kind not said: the thinner pipe leaves the most room, the thicker the least
            ods = [v for v in tables.TABLES["conduit_od_in"]["values"][ts] if v]
            od_lo, od_hi = min(ods), max(ods)
        od_u = ("od", od_hi, od_lo, "Is it EMT or rigid? Give conduit_type.", "the pipe kind",
                "That is on the thinnest pipe of that size.")
        takeup, gain = inputs.get("takeup"), inputs.get("gain")
        table_row = None
        if ts and raw_type not in (None, "") and ctype == "EMT":
            try:
                table_row = tables.lookup("emt_bender_takeup_in", ts)
            except ValueError:
                table_row = None
        his_takeup = takeup not in (None, "")
        if not his_takeup:
            if table_row is None:
                if not ts:
                    raise ValueError("Missing input: trade_size (or takeup). Ask the pipe size, or the take-up "
                                     "cast on the user's bender, in inches. Do not guess.")
                if raw_type in (None, ""):
                    raise ValueError("Missing input: conduit_type (or takeup). The typical take-up in the table is "
                                     "for EMT hand benders only, and rigid takes more. Ask EMT or rigid, or the "
                                     "take-up cast on the user's bender, in inches. Do not guess.")
                raise ValueError(f"No typical take-up for {ts} inch {ctype} in the table. Ask for the take-up "
                                 "cast on the user's bender (input 'takeup', inches). Do not guess.")
            takeup = table_row[0]
            r.use_table("emt_bender_takeup_in")
            r.warn(f"The take-up is a typical value for {article(str(ts))} inch EMT hand bender, not yours. Read the number "
                   "cast on your bender's shoe and give it to me as takeup if it differs.")
        takeup = inch_input(inputs, "takeup", *RANGES["takeup"]) if his_takeup else float(takeup)
        gain_known = gain not in (None, "")
        if gain_known:
            gain_val = inch_input(inputs, "gain", *RANGES["gain"])
            if gain_val >= takeup:
                raise ValueError(f"A gain of {inches(gain_val)} with a take-up of {inches(takeup)} cannot be one "
                                 "bender: on a hand bender the gain is always less than the take-up. They may be "
                                 "swapped. Read both off the shoe and ask.")
            gain_disp = gain_val
        elif table_row is not None:
            gain_disp = float(table_row[1])
            r.use_table("emt_bender_takeup_in")
        else:
            gain_disp = None
        gain_hi = takeup        # a 90's gain is 0.43 R + OD, always under its take-up of about R + OD/2
        typical = (f"gain {gain_disp:g} is the pack's typical figure for {article(str(ts))} inch EMT bender, not yours"
                   if not gain_known and gain_disp is not None else "")
        m1 = s_h - takeup
        r.step("Mark 1: stub mark from the end", "stub height - take-up", f"{s_h:g} - {takeup:g}", _tape(m1))
        if m1 > 0:
            r.check("Stub is taller than the take-up", True, f"{inches(s_h)} stub, {inches(takeup)} take-up.")
        else:
            text = (f"{article(inches(s_h), cap=True)} stub is {'shorter than' if m1 < 0 else 'the same as'} the {inches(takeup)} "
                    "take-up. That bender cannot make it. Cut the stub down after the bend, or use a smaller shoe.")
            r.check("Stub is taller than the take-up", False, text)
            outcomes.append(("fail", text, f"{inches(s_h)} stub is not taller than the take-up"))
        geo = {"stub": s_h, "takeup": takeup, "gain": gain_disp}
        marks = [(1, m1)]
        gain_u = (("g", gain_val, gain_val, "", "", "") if gain_known else
                  ("g", 0.0, gain_hi, "What gain is cast on your bender? Give gain.", "the bender's gain",
                   f"That counts the most gain {article(inches(gain_hi))} take-up bender can have."))
        r.step("Each leg of a 90 holds at least", "bend radius to the centerline + half the pipe's outside diameter",
               f"{rad_u[2]:g} + {od_lo:g} / 2" + ("" if rad_u[1] == rad_u[2] and od_lo == od_hi else
                                                f" up to {rad_u[1]:g} + {od_hi:g} / 2"),
               _tape(rad_u[2] + od_lo / 2) + ("" if rad_u[1] == rad_u[2] and od_lo == od_hi else
                                              f" to {_tape(rad_u[1] + od_hi / 2)}"))

        def leg_check(name, what, leg_of, short):
            """A leg measured to the back of the 90 has to hold the bend: radius + OD / 2. Gain only adds pipe."""
            def says(v):
                leg, room = leg_of(v["g"]), v["R"] + v["od"] / 2
                g_said = "" if what == "stub" else (
                    f", {inches(v['g'])} gain" if v["g"] > 0 else ", no gain counted")
                return (f"The {what} is {inches(leg) if leg >= 0 else '-' + inches(-leg)} to the back of the 90 "
                        f"on {article(inches(stick))} piece{g_said}, against the {inches(room)} the bend itself takes "
                        f"at a radius of {inches(v['R'])}.")
            res = _fit(r, name, lambda g, R, od: leg_of(g) >= R + od / 2 - 1e-9, [gain_u, rad_u, od_u],
                       says, says, short)
            if res[0] != "pass":
                outcomes.append(res)

        leg_check("Stub leg holds the bend", "stub", lambda g: s_h, "stub too short for the bend")

        if kind == "stub":
            leg_check("Long leg holds the bend", "long leg", lambda g: stick - s_h + g, "long leg too short")
            if gain_disp is not None:
                leg = stick - s_h + gain_disp
                r.step("Long leg, to the back of the 90", "stick length - stub height + gain",
                       f"{stick:g} - {s_h:g} + {gain_disp:g}" + (f" ({typical})" if typical else ""),
                       f"{leg:.3f} in ({feet_inches(leg)})")
                leg_said = (feet_inches(leg) if leg > 0 else "none, the stub takes more pipe than the piece has")
                if leg > 0 and not gain_known:
                    leg_said = f"about {leg_said}, figured with a typical gain, not your bender's"
            else:
                leg = stick - s_h
                r.step("Long leg, to the back of the 90, before gain", "stick length - stub height",
                       f"{stick:g} - {s_h:g}", f"{leg:.3f} in ({feet_inches(leg)})")
                leg_said = (f"at least {feet_inches(leg)}, plus your bender's gain" if leg > 0 else
                            "not known without your bender's gain")
                r.warn("Give me your bender's gain and I will say how long the long leg comes out.")
            r.warn("Put the bender on with the hook facing the end you measured from, the end that comes up as the "
                   "stub. Mark on the arrow, bend to a true 90, and check it with a level on the stub, not by eye.")
            r.answer = {"mark": f"{inches(m1)} from the end", "take-up": inches(takeup),
                        "long leg to the back of the 90": leg_said}
            headline = f'Mark at {inches(m1)} from the end for {article(inches(s_h))} stub'
            sub = f"{inches(s_h)} stub, {pipe_desc}, take-up {inches(takeup)}. Mark measured from the end."
        else:
            b2b = inch_input(inputs, "back_to_back", *RANGES["back_to_back"])
            r.step("Mark 2: from the back of the first 90", "back to back distance, outside to outside",
                   f"{b2b:g}", _tape(b2b))
            two_tk = 2 * takeup
            radius = rad_u[2]       # the user's shoe, or the code minimum: the FAIL side
            room_need = 2 * radius + od_lo
            r.step("Least back to back two 90s can make", "2 x bend radius to the centerline + pipe outside diameter",
                   f"2 x {radius:g} + {od_lo:g}", _tape(room_need))
            if b2b < room_need - 1e-9:
                text = (f"{inches(b2b)} back to back is under the {inches(room_need)} two 90s take at a "
                        f"radius of {inches(radius)} on {ts} inch pipe. The bends would run into each other.")
                r.check("Room between the two 90s", False, text)
                outcomes.append(("fail", text, f"{inches(b2b)} back to back is under {inches(room_need)}"))
            elif b2b >= two_tk:
                r.check("Room between the two 90s", True,
                        f"{inches(b2b)} back to back against {inches(two_tk)} for two take-ups.")
            else:
                text = (f"MARGINAL. Does the first 90 clear your bender's shoe and handle with mark 2 on the star? "
                        f"Set it up before you bend and look. {inches(b2b)} back to back is under two take-ups "
                        f"({inches(two_tk)}) and over the {inches(room_need)} the bend radius needs, so the "
                        "bender decides.")
                r.check("Room between the two 90s", True, text)
                outcomes.append(("marginal", text, "shoe clearance"))
            geo["b2b"] = b2b
            m2_at = lambda g: s_h + b2b - g                       # noqa: E731
            far_at = lambda g: stick + 2 * g - s_h - b2b          # noqa: E731

            def past_text(v):
                g = v["g"]
                return (f"Mark 2 at {inches(m2_at(g))} is {'at' if abs(m2_at(g) - stick) < 1e-9 else 'past'} the "
                        f"end of the {inches(stick)} piece, {'no gain counted' if g <= 0 else inches(g) + ' gain'}. "
                        "Bend it on a longer piece, or move the coupling so the bends land on this one.")
            res = _fit(r, "Marks fit on the stick", lambda g: m2_at(g) < stick - 1e-9, [gain_u],
                       lambda v: f"Mark 2 at {inches(m2_at(v['g']))} on the {inches(stick)} piece.",
                       past_text, "mark 2 past the end")
            if res[0] != "pass":
                outcomes.append(res)
            leg_check("Far leg holds the bend", "far leg", far_at, "far leg too short")
            if gain_disp is not None:
                m2 = m2_at(gain_disp)
                r.step("Mark 2 measured on the straight stick, if you lay out both before bending",
                       "stub height + back to back - gain",
                       f"{s_h:g} + {b2b:g} - {gain_disp:g}" + (f" ({typical})" if typical else ""), _tape(m2))
                far_leg = far_at(gain_disp)
                r.step("Far leg, to the back of the second 90", "stick + 2 x gain - stub - back to back",
                       f"{stick:g} + 2 x {gain_disp:g} - {s_h:g} - {b2b:g}", f"{far_leg:.3f} in ({feet_inches(far_leg)})")
                marks = [(1, m1), (2, m2)]
            else:
                m2 = None
                far_leg = None
                r.warn("Without your bender's gain I can give mark 2 only from the back of the first 90.")
            r.warn("Bend the first 90 like a stub: hook facing the end you measured from, mark 1 on the arrow. Then "
                   "measure from the back of that 90 and make mark 2. Turn the bender around so the hook faces the "
                   "long end, away from the first 90, put mark 2 on the star point (the back-of-90 mark), and bend "
                   "so the second leg comes up on the same side as the first.")
            approx = "" if gain_known else "about "
            r.answer = {"mark 1": f"{inches(m1)} from the end",
                        "mark 2": f"{inches(b2b)} from the back of the first 90" +
                                  (f" ({approx}{inches(m2)} from the end on the straight stick)" if m2 is not None
                                   else ""),
                        "take-up": inches(takeup)}
            if far_leg is not None:
                far_said = (feet_inches(far_leg) if far_leg > 0 else
                            "none, the bends take more pipe than the piece has")
                if far_leg > 0 and not gain_known:
                    far_said = f"about {far_said}, figured with a typical gain, not your bender's"
                r.answer["far leg to the back of the second 90"] = far_said
            headline = f'Mark 1 at {inches(m1)}. Mark 2 {inches(b2b)} from the back of the first 90'
            sub = (f"{inches(s_h)} stub, {inches(b2b)} outside to outside, {pipe_desc}, "
                   f"take-up {inches(takeup)}.")

    # Every mark has to land on the piece with pipe past it. For a back to back the gain moves mark 2, so that
    # one is worked above with the gain bounds.
    if kind != "back-to-back":
        last_num, last = max(marks, key=lambda t: t[1])

        def said_past(v):
            past = sorted([(n, m) for n, m in marks if m >= stick - 1e-9], key=lambda t: t[1])
            names = ", ".join(f"mark {n} at {inches(m)}" for n, m in past)
            one = len(past) == 1
            return (f"{names[0].upper() + names[1:]} {'is' if one else 'are'} at or past the end of the "
                    f"{inches(stick)} piece. {'That mark' if one else 'Those marks'} cannot be bent on it. Bend it "
                    "on a longer piece, or move the coupling so the bends land on this one.")
        res = _fit(r, "Marks fit on the stick", lambda: last < stick - 1e-9, [],
                   lambda v: f"Last mark {inches(last)} on the {inches(stick)} piece, {inches(stick - last)} of pipe "
                             "past it.",
                   said_past, "mark past the end")
        if res[0] != "pass":
            outcomes.append(res)

    # City of Chicago: PVC (and RTRC) is limited to the uses 352.10 as amended lists. The calculator cannot see
    # where the pipe runs, so it says the limits and leaves the verdict alone. ENT and LFNC are not in this pack.
    if chicago.on():
        kind_c, status, said = chicago.method(raw_type) if raw_type not in (None, "") else (None, None, "")
        if status == "not allowed":
            r.check("Wiring method in Chicago", False, f"Chicago does not allow {kind_c} here: {said}.")
            outcomes.append(("fail", f"Chicago does not allow {kind_c}: {said}.", f"{kind_c} not allowed in Chicago"))
        elif status == "limited":
            r.use_table("chicago_wiring_methods")
            r.warn(f"In the City of Chicago, {kind_c} conduit is {said}. Check that this run is one of those uses.")
            r.answer[f"{kind_c} in Chicago"] = said
        elif raw_type in (None, ""):
            r.warn("In the City of Chicago, PVC conduit is limited to underground, cinder fill, corrosive and wet "
                   "locations, and supporting conduit bodies (352.10 as amended). Tell me the pipe kind if it is PVC.")
    fails = [o for o in outcomes if o[0] == "fail"]
    margs = [o for o in outcomes if o[0] == "marginal"]
    if fails or margs:
        if fails:
            lead = "FAIL. " + " ".join(o[1] for o in fails)
            if margs:
                lead += " Also open: " + " ".join(o[1][len("MARGINAL. "):] for o in margs)
        else:
            lead = margs[0][1] + "".join(" " + o[1][len("MARGINAL. "):] for o in margs[1:])
        r.answer = dict([("verdict", lead)] + list(r.answer.items()))
    elif kind == "offset":
        r.answer["near mark for parallel-rack"] = inches(m2)
        # Keep the tape reading for layout. The rack needs the original mark to avoid rounding twice.
        r.answer["parallel_rack_first_mark_in"] = m2
        r.answer["rack transfer"] = ("Use the full number in parallel_rack_first_mark_in for first_mark. "
                                     "Use the tape readings to check both marks on pipe 1.")
    fail_text = "; ".join(dict.fromkeys(o[2] for o in fails))
    marg_text = "; ".join(dict.fromkeys(o[2] for o in margs))
    r.figure_svg = _figure(kind, sub, headline, geo, marks, od, fail_text, marg_text)
    return r




# ---------------------------------------------------------------- picture

def _seg_hits(x1, y1, x2, y2, box):
    """True when segment (x1,y1)-(x2,y2) touches the box (x0, y0, x1, y1)."""
    xmin, ymin, xmax, ymax = box
    dx, dy = x2 - x1, y2 - y1
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, x1 - xmin), (dx, xmax - x1), (-dy, y1 - ymin), (dy, ymax - y1)):
        if abs(p) < 1e-12:
            if q < 0:
                return False
        else:
            t = q / p
            if p < 0:
                t0 = max(t0, t)
            else:
                t1 = min(t1, t)
            if t0 > t1:
                return False
    return True


class _Spots:
    """Keeps text off other text and off lines. Boxes are (x0, y0, x1, y1) in pixels."""

    def __init__(self, c):
        self.c, self.boxes, self.segs = c, [], []

    @staticmethod
    def box(x, y, s, size, anchor="middle", rotate=None):
        w = len(str(s)) * size * 0.58
        if rotate is None:
            x0 = x - w / 2 if anchor == "middle" else (x if anchor == "start" else x - w)
            return (x0, y - size * 0.8, x0 + w, y + size * 0.25)
        a = math.radians(rotate)
        hw = w / 2 * abs(math.cos(a)) + size * 0.55 * abs(math.sin(a))
        hh = w / 2 * abs(math.sin(a)) + size * 0.55 * abs(math.cos(a))
        cx, cy = x + size * 0.3 * math.sin(a), y - size * 0.3 * math.cos(a)
        return (cx - hw, cy - hh, cx + hw, cy + hh)

    def line(self, x1, y1, x2, y2, hw=1.0):
        self.segs.append((x1, y1, x2, y2, hw))

    def poly(self, pts, hw=1.0):
        for a, b in zip(pts, pts[1:]):
            self.line(a[0], a[1], b[0], b[1], hw)

    def ok(self, b, gap=12.0, line_gap=3.0):
        c = self.c
        if b[0] < 28 or b[2] > c.w - 28 or b[1] < c.top - 4 or b[3] > c.bottom + 4:
            return False
        for o in self.boxes:
            if b[0] < o[2] + gap and o[0] < b[2] + gap and b[1] < o[3] + gap and o[1] < b[3] + gap:
                return False
        for x1, y1, x2, y2, hw in self.segs:
            m = hw + line_gap
            if _seg_hits(x1, y1, x2, y2, (b[0] - m, b[1] - m, b[2] + m, b[3] + m)):
                return False
        return True

    def text(self, cands, s, size=12.5, fill=svg.INK, anchor="middle", weight="600", rotate=None, gap=12.0,
             force=True):
        for x, y in cands:
            b = self.box(x, y, s, size, anchor, rotate)
            if self.ok(b, gap):
                self.c.text(x, y, s, size, fill, anchor, weight, rotate=rotate)
                self.boxes.append(b)
                return True
        for x, y in cands:      # second pass: allow text closer to text, never on a line
            b = self.box(x, y, s, size, anchor, rotate)
            if self.ok(b, 4.0):
                self.c.text(x, y, s, size, fill, anchor, weight, rotate=rotate)
                self.boxes.append(b)
                return True
        if not force:
            return False
        x, y = cands[0]
        self.c.text(x, y, s, size, fill, anchor, weight, rotate=rotate)
        self.boxes.append(self.box(x, y, s, size, anchor, rotate))
        return False


def _trace(start, heading_deg, ops):
    """Walk a pipe centerline. ops: ('line', L), ('turn', deg) sharp, ('arc', R, deg). Left turns positive."""
    x, y = start
    h = math.radians(heading_deg)
    s = 0.0
    pieces = []
    for op in ops:
        if op[0] == "line":
            ln = max(0.0, op[1])
            pieces.append(("line", s, ln, x, y, h))
            x, y, s = x + ln * math.cos(h), y + ln * math.sin(h), s + ln
        elif op[0] == "turn":
            h += math.radians(op[1])
        else:
            rad, d = op[1], math.radians(op[2])
            sg = 1.0 if d > 0 else -1.0
            cx, cy = x - sg * rad * math.sin(h), y + sg * rad * math.cos(h)
            pieces.append(("arc", s, rad * abs(d), cx, cy, h, sg, rad))
            h += d
            x, y, s = cx + sg * rad * math.sin(h), cy - sg * rad * math.cos(h), s + rad * abs(d)
    return pieces, s


def _at(pieces, s):
    """(x, y, heading) at developed length s along the traced pipe."""
    for p in pieces:
        if s <= p[1] + p[2] + 1e-9:
            t = max(0.0, s - p[1])
            if p[0] == "line":
                _, _, _, x, y, h = p
                return x + t * math.cos(h), y + t * math.sin(h), h
            _, _, _, cx, cy, h0, sg, rad = p
            h = h0 + sg * t / rad
            return cx + sg * rad * math.sin(h), cy - sg * rad * math.cos(h), h
    p = pieces[-1]
    return _at(pieces, p[1] + p[2])


def _points(pieces):
    pts = []
    for p in pieces:
        n = 1 if p[0] == "line" else max(4, int(p[2] / p[7] / math.radians(4)))
        for i in range(n + 1):
            x, y, _ = _at([p], p[1] + p[2] * i / n)
            if not pts or abs(pts[-1][0] - x) + abs(pts[-1][1] - y) > 1e-9:
                pts.append((x, y))
    return pts


def _points_between(pieces, a, b):
    """Centerline points from developed length a to b, corners and arc samples included."""
    ss = {a, b}
    for p in pieces:
        ss.update((p[1], p[1] + p[2]))
        if p[0] == "arc":
            n = max(4, int(p[2] / p[7] / math.radians(4)))
            ss.update(p[1] + p[2] * i / n for i in range(n + 1))
    pts = []
    for s in sorted(v for v in ss if a - 1e-9 <= v <= b + 1e-9):
        x, y, _ = _at(pieces, s)
        if not pts or abs(pts[-1][0] - x) + abs(pts[-1][1] - y) > 1e-9:
            pts.append((x, y))
    return pts


def _hatch(c, x, y, w, h, gap=7.0):
    t = -h
    while t < w:
        xa, ya, xb, yb = x + t, y + h, x + t + h, y
        if xa < x:
            ya, xa = ya - (x - xa), x
        if xb > x + w:
            yb, xb = yb + (xb - (x + w)), x + w
        if xb > xa:
            c.line(xa, ya, xb, yb, svg.MUTED, 1, cap="butt")
        t += gap


def _break(c, x, y, half):
    """A break mark across a pipe end, so the stick reads as continuing."""
    c.polyline([(x - 3, y - half - 4), (x + 3, y - half / 3), (x - 3, y + half / 3), (x + 3, y + half + 4)],
               svg.INK, 1.5)


def _hdim(c, sp, xa, xb, ya, yb, y_line, label, above=False, size=12.5):
    """Horizontal dimension from xa to xb on a line at y_line, extension lines from ya and yb."""
    sgn = -1 if above else 1
    c.line(xa, ya + sgn * 3, xa, y_line + sgn * 5, svg.SECONDARY, 1)
    c.line(xb, yb + sgn * 3, xb, y_line + sgn * 5, svg.SECONDARY, 1)
    sp.line(xa, ya + sgn * 3, xa, y_line + sgn * 5, 0.5)
    sp.line(xb, yb + sgn * 3, xb, y_line + sgn * 5, 0.5)
    mx = (xa + xb) / 2
    if abs(xb - xa) > 16:
        c.arrow(mx, y_line, xa, y_line, svg.SECONDARY, 1.2, 7)
        c.arrow(mx, y_line, xb, y_line, svg.SECONDARY, 1.2, 7)
    else:
        c.line(xa, y_line, xb, y_line, svg.SECONDARY, 1.2)
    sp.line(xa, y_line, xb, y_line, 0.6)
    yt = y_line - 8 if above else y_line + 16
    w = len(label) * size * 0.58
    cands = [(mx, yt)] if abs(xb - xa) > w + 10 else []
    cands += [(min(xa, xb) - 8 - w / 2, y_line + 4), (max(xa, xb) + 8 + w / 2, y_line + 4),
              (mx, yt), (mx, yt + sgn * 14)]
    sp.text(cands, label, size, svg.SECONDARY, "middle", "600")


def _vdim(c, sp, x, ya, yb, label, side=1, off=22, size=12.5):
    """Vertical dimension between pixel heights ya and yb, drawn off pixel x. Label reads bottom to top."""
    xl = x + side * off
    for yy in (ya, yb):
        c.line(x + side * 3, yy, xl + side * 5, yy, svg.SECONDARY, 1)
        sp.line(x + side * 3, yy, xl + side * 5, yy, 0.5)
    ym = (ya + yb) / 2
    if abs(yb - ya) > 16:
        c.arrow(xl, ym, xl, ya, svg.SECONDARY, 1.2, 7)
        c.arrow(xl, ym, xl, yb, svg.SECONDARY, 1.2, 7)
    else:
        c.line(xl, ya, xl, yb, svg.SECONDARY, 1.2)
    sp.line(xl, ya, xl, yb, 0.6)
    tx = xl + 6 + 0.85 * size if side > 0 else xl - 6 - 0.25 * size
    w = len(label) * size * 0.58
    span = abs(yb - ya)
    cands = [(tx, ym), (tx, max(ya, yb) - w / 2 - 2), (tx, min(ya, yb) + w / 2 + 2)]
    for d in (w / 2 + 10, -(w / 2 + 10), span / 2 + w / 2 + 8, -(span / 2 + w / 2 + 8)):
        cands.append((tx, ym + d))
    sp.text(cands, label, size, svg.SECONDARY, "middle", "600", rotate=-90)


def _sdim(c, sp, p1, p2, label, size=12.5, off=20):
    """Dimension along a slanted run, drawn on the left of the direction p1 -> p2 (screen pixels)."""
    a = math.atan2(p2[1] - p1[1], p2[0] - p1[0])
    nx, ny = math.sin(a), -math.cos(a)      # left of travel on screen
    ax, ay = p1[0] + nx * off, p1[1] + ny * off
    bx, by = p2[0] + nx * off, p2[1] + ny * off
    for (px, py), (qx, qy) in (((p1[0], p1[1]), (ax, ay)), ((p2[0], p2[1]), (bx, by))):
        c.line(px + nx * 4, py + ny * 4, qx + nx * 5, qy + ny * 5, svg.SECONDARY, 1)
        sp.line(px + nx * 4, py + ny * 4, qx + nx * 5, qy + ny * 5, 0.5)
    mx, my = (ax + bx) / 2, (ay + by) / 2
    c.arrow(mx, my, ax, ay, svg.SECONDARY, 1.2, 7)
    c.arrow(mx, my, bx, by, svg.SECONDARY, 1.2, 7)
    sp.line(ax, ay, bx, by, 0.6)
    deg = math.degrees(a)
    if deg > 90:
        deg -= 180
    elif deg < -90:
        deg += 180
    ux, uy = math.cos(a), math.sin(a)
    cands = []
    for along in (0, 18, -18, 36, -36):
        for out in (12, 22):
            cands.append((mx + nx * out + ux * along, my + ny * out + uy * along + 4))
    sp.text(cands, label, size, svg.SECONDARY, "middle", "600", rotate=round(deg, 1))


def _figure(kind, sub, headline, geo, marks, od, fail_text, marg_text="") -> str:
    c = svg.Canvas(900, 560, f"{TITLES[kind]}: bending marks", sub)
    sp = _Spots(c)
    x0 = 70.0                        # the pipe end, in both views
    tag_w = c.tag(28, 100, headline, anchor="start")
    sp.boxes.append((28, 85, 28 + tag_w, 112))

    # ---- the bent pipe in real inches, pipe end at the origin
    sharp = kind in ("offset", "rolling-offset", "four-point-saddle", "three-point-saddle")
    obst = []
    dev = {n: m for n, m in marks}
    ghost = max(0.0, -dev[2]) if sharp else 0.0     # pipe the marks call for that is not there
    if sharp:
        d = geo["depth"]
        if kind == "three-point-saddle":
            spread = geo["spread"]
            near = max(dev[2], 0.0)
            tail = max(6.0, spread * 0.6)
            ops = [("line", near), ("turn", 22.5), ("line", spread), ("turn", -45), ("line", spread),
                   ("turn", 22.5), ("line", tail)]
            corners = [near, near + spread, near + 2 * spread]
        elif kind == "four-point-saddle":
            th, ln, wd = geo["angle"], geo["between"], geo["width"]
            near = max(dev[2], 0.0)
            tail = max(6.0, ln * 0.5)
            ops = [("line", near), ("turn", th), ("line", ln), ("turn", -th), ("line", wd), ("turn", -th),
                   ("line", ln), ("turn", th), ("line", tail)]
            corners = [near, near + ln, near + ln + wd, near + 2 * ln + wd]
        else:
            th, ln = geo["angle"], geo["between"]
            near = max(dev[2], 0.0)
            tail = max(8.0, ln * 0.6)
            ops = [("line", near), ("turn", th), ("line", ln), ("turn", -th), ("line", tail)]
            corners = [near, near + ln]
        pieces, total = _trace((0.0, 0.0), 0.0, ops)
        cpts = [_at(pieces, s) for s in corners]
        # obstruction, sitting on the same surface as the pipe
        if kind == "three-point-saddle":
            cx = cpts[1][0]
            obst.append(("circle", cx, -od / 2 + d / 2, d / 2))
        elif kind == "four-point-saddle":
            obst.append(("rect", cpts[1][0], -od / 2, cpts[2][0] - cpts[1][0], d))
        else:
            xr = cpts[1][0]
            w_obs = max(1.5, min(10.0, tail - 2.0))
            obst.append(("rect", xr, -od / 2, w_obs, d))
    else:
        s_h, tk = geo["stub"], geo["takeup"]
        rad = max(tk - od / 2, od)
        straight = max(s_h - tk, 0.0)
        if kind == "stub":
            leg = max(12.0, s_h * 0.8)
            ops = [("line", straight), ("arc", rad, 90), ("line", leg)]
        else:
            b2b = geo["b2b"]
            mid = max(b2b - 2 * tk, 0.0)
            ops = [("line", straight), ("arc", rad, 90), ("line", mid), ("arc", rad, 90), ("line", max(s_h, 6.0))]
        pieces, total = _trace((0.0, straight + rad + od / 2), -90.0, ops)
    pts = _points(pieces)
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    for o in obst:
        if o[0] == "rect":
            xs += [o[1], o[1] + o[3]]
            ys += [o[2], o[2] + o[4]]
        else:
            xs += [o[1] - o[3], o[1] + o[3]]
            ys += [o[2] - o[3], o[2] + o[3]]
    xmin, xmax = min(xs) - od / 2, max(xs) + od / 2
    ymin, ymax = min(ys) - od / 2, max(ys) + od / 2

    # ---- scale: the stick and the bent pipe share one scale so the shrink shows
    n = len(marks)
    left_room = 0.0 if sharp else 70.0
    right_lim = 600.0 if kind == "rolling-offset" else 740.0
    k = 1.0
    for _ in range(3):
        k_h = min((right_lim - x0) / total, (right_lim - x0 - left_room) / max(xmax - xmin, 1e-6))
        odpx = max(3.0, od * k)
        stick_y = 128 + odpx / 2 + 8
        rows_bottom = stick_y + odpx / 2 + 24 + 26 * (n - 1) + 8
        bent_top = rows_bottom + 30
        floor_lim = 466.0
        avail = floor_lim - bent_top - 46
        k_v = avail / max(ymax - ymin, 1e-6)
        k = min(k_h, k_v)
    odpx = max(3.0, od * k)
    stick_y = 128 + odpx / 2 + 8
    rows_bottom = stick_y + odpx / 2 + 24 + 26 * (n - 1) + 8
    bent_top = rows_bottom + 30
    floor_lim = 466.0
    avail = floor_lim - bent_top - 46
    draw_h = (ymax - ymin) * k
    floor_px = floor_lim - max(0.0, (avail - draw_h) / 2)

    # ---- view 1: the straight stick as marked
    x_end = x0 + total * k
    xe = x0 + ghost * k              # the real pipe end on the stick
    c.rect(xe, stick_y - odpx / 2, x_end - xe, odpx, svg.ACCENT, svg.INK, 1)
    sp.line(xe, stick_y, x_end, stick_y, odpx / 2)
    if ghost > 0:
        c.rect(x0, stick_y - odpx / 2, xe - x0, odpx, svg.RISK_TINT, svg.RISK, 1.2, dash="5 3")
        sp.line(x0, stick_y, xe, stick_y, odpx / 2)
    _break(c, x_end, stick_y, odpx / 2)
    sp.line(x_end, stick_y - odpx / 2 - 4, x_end, stick_y + odpx / 2 + 4, 3)
    if ghost > 0:
        sp.text([(xe, stick_y - odpx / 2 - 10), (xe + 16, stick_y - odpx / 2 - 10)], "end", 12, svg.SECONDARY,
                "middle", "600", gap=6)
    else:
        sp.text([(x0 - 6, stick_y + 4)], "end", 12, svg.SECONDARY, "end", "600", gap=6)
    for num, m in marks:
        xm = x0 + (m + ghost) * k
        c.line(xm, stick_y - odpx / 2 - 6, xm, stick_y + odpx / 2 + 6, svg.INK, 2)
        sp.line(xm, stick_y - odpx / 2 - 6, xm, stick_y + odpx / 2 + 6, 1)
    for num, m in marks:
        xm = x0 + (m + ghost) * k
        ytop = stick_y - odpx / 2 - 10
        sp.text([(xm, ytop), (xm - 9, ytop), (xm + 9, ytop), (xm - 16, ytop), (xm + 16, ytop)], str(num), 12.5,
                svg.RISK if m < 0 else svg.INK, "middle", "700", gap=6)
    for i, (num, m) in enumerate(sorted(marks, key=lambda t: t[1])):
        y_line = stick_y + odpx / 2 + 24 + 26 * i
        xm = x0 + (m + ghost) * k
        _hdim(c, sp, xe, xm, stick_y + odpx / 2, stick_y + odpx / 2, y_line, f"mark {num}  {inches(m)}", above=True)
    sp.text([(x_end + 16, stick_y + 4), (x_end + 16, stick_y - 14)], "straight stick", 12.5,
            svg.SECONDARY, "start", "600")

    # ---- view 2: the bent pipe, to scale
    ox = x0 + left_room - (xmin + od / 2 if not sharp else 0.0) * k
    oy = floor_px + ymin * k

    def P(x, y):
        return ox + x * k, oy - y * k

    for o in obst:
        if o[0] == "rect":
            px, py = P(o[1], o[2] + o[4])
            c.rect(px, py, o[3] * k, o[4] * k, svg.BG, svg.SECONDARY, 1.2)
            _hatch(c, px, py, o[3] * k, o[4] * k)
            sp.poly([(px, py), (px + o[3] * k, py), (px + o[3] * k, py + o[4] * k), (px, py + o[4] * k), (px, py)],
                    1)
            sp.boxes.append((px, py, px + o[3] * k, py + o[4] * k))
        else:
            px, py = P(o[1], o[2])
            c.circle(px, py, o[3] * k, svg.STEEL, svg.INK, 1.2, 0.55)
            sp.boxes.append((px - o[3] * k, py - o[3] * k, px + o[3] * k, py + o[3] * k))
    if not sharp:
        fx0, fy = P(xmin, ymin)
        fx0 -= 6
        fx1, _ = P(xmax + 1.5, ymin)
        c.line(fx0, fy, fx1, fy, svg.SECONDARY, 1.5)
        _hatch(c, fx0, fy, fx1 - fx0, 8, 8)
        sp.line(fx0, fy, fx1, fy, 1)
        sp.line(fx0, fy + 4, fx1, fy + 4, 4)
    ppx = [P(x, y) for x, y in _points_between(pieces, ghost, total)]
    c.polyline(ppx, svg.INK, odpx + 2.4)
    c.polyline(ppx, svg.ACCENT, odpx)
    sp.poly(ppx, odpx / 2 + 1)
    if ghost > 0:
        gpx = [P(x, y) for x, y in _points_between(pieces, 0.0, ghost)]
        c.polyline(gpx, svg.RISK, max(2.0, odpx * 0.6), dash="6 4")
        sp.poly(gpx, odpx / 2 + 1)
    ex, ey, eh = _at(pieces, total)
    exp, eyp = P(ex, ey)
    if sharp:
        _break(c, exp, eyp, odpx / 2)
    else:
        c.polyline([(exp - odpx / 2 - 4, eyp + 3), (exp - odpx / 6, eyp - 3), (exp + odpx / 6, eyp + 3),
                    (exp + odpx / 2 + 4, eyp - 3)], svg.INK, 1.5)

    # ticks on the bent pipe, where each mark ends up
    tick_info = []
    for num, m in marks:
        s = min(max(m + ghost, 0.0), total)
        x, y, h_in = _at(pieces, max(s - 1e-6, 0.0))
        _, _, h_out = _at(pieces, s + 1e-6)
        x, y, _ = _at(pieces, s)
        hm = (h_in + h_out) / 2
        ux, uy = -math.sin(hm), -math.cos(hm)       # perpendicular, screen pixels
        px, py = P(x, y)
        half = odpx / 2 + 6
        c.line(px - ux * half, py - uy * half, px + ux * half, py + uy * half, svg.INK, 2)
        sp.line(px - ux * half, py - uy * half, px + ux * half, py + uy * half, 1)
        tick_info.append((num, px, py, ux, uy))

    # dimensions on the bent view
    if sharp:
        d = geo["depth"]
        bottom = floor_px + 26
        p_end = P(0, 0)
        xo = P(cpts[1][0], 0)[0]
        if ghost <= 0:
            to = "to center" if kind == "three-point-saddle" else "to face"
            _hdim(c, sp, p_end[0], xo, p_end[1] + odpx / 2, floor_px, bottom, f'{inches(geo["x_obs"])} {to}')
        if kind == "three-point-saddle":
            _sdim(c, sp, P(*cpts[0][:2]), P(*cpts[1][:2]), f'{inches(geo["spread"])} each side')
        elif kind == "four-point-saddle":
            xw = P(cpts[2][0], 0)[0]
            _hdim(c, sp, xo, xw, floor_px, floor_px, bottom, f'{inches(geo["width"])} wide')
            _sdim(c, sp, P(*cpts[0][:2]), P(*cpts[1][:2]), f'{inches(geo["between"])} each')
        else:
            _sdim(c, sp, P(*cpts[0][:2]), P(*cpts[1][:2]), inches(geo["between"]))
        # depth, against dashed reference lines at both elevations
        xr = exp + 14
        lo, hi = P(0, 0)[1], P(0, d)[1]
        if kind in ("offset", "rolling-offset"):
            c.line(P(*cpts[0][:2])[0] + 6, lo, xr, lo, svg.MUTED, 1, dash="5 4")
            sp.line(P(*cpts[0][:2])[0] + 6, lo, xr, lo, 0.5)
        else:
            top_from = P(*cpts[-2][:2])[0] + 6 if kind == "four-point-saddle" else P(*cpts[1][:2])[0] + 6
            c.line(top_from, hi, xr, hi, svg.MUTED, 1, dash="5 4")
            sp.line(top_from, hi, xr, hi, 0.5)
        _vdim(c, sp, xr, lo, hi, geo["label"], side=1, off=14)
    else:
        s_h, tk = geo["stub"], geo["takeup"]
        back_x = P(-od / 2, 0)[0]
        y_floor = P(0, 0)[1]
        y_top = P(0, s_h)[1]
        y_mark = P(0, tk)[1]
        _vdim(c, sp, back_x, y_floor, y_mark, f"take-up {inches(tk)}", side=-1, off=16)
        _vdim(c, sp, back_x, y_floor, y_top, f"stub {inches(s_h)}", side=-1, off=46)
        if kind == "back-to-back":
            b2b = geo["b2b"]
            xb = P(b2b - od / 2, 0)[0]
            _hdim(c, sp, back_x, xb, y_floor + 9, y_floor + 9, y_floor + 30, f'{inches(b2b)} back to back')

    # mark numbers at the ticks
    for num, px, py, ux, uy in tick_info:
        cands = []
        for dist in (14, 24, 36):
            for sgn in (1, -1):
                bx, by = px + sgn * ux * (odpx / 2 + dist), py + sgn * uy * (odpx / 2 + dist) + 4
                cands += [(bx, by), (bx + 10, by), (bx - 10, by)]
        sp.text(cands, str(num), 12.5, svg.INK, "middle", "700", gap=8)
    # pipe end label on the bent view
    px, py = P(*_at(pieces, ghost)[:2]) if sharp else P(0, geo["stub"])
    sp.text([(px - odpx / 2 - 18, py + 4), (px, py + odpx / 2 + 18), (px, py - odpx / 2 - 10),
             (px + 22, py + odpx / 2 + 16), (px - 22, py - odpx / 2 - 10), (px + 24, py - odpx / 2 - 10),
             (px - 30, py + odpx / 2 + 16)], "end", 12, svg.SECONDARY, "middle", "600", gap=6)
    sp.text([(28, bent_top + 2), (c.w - 28 - 70, bent_top + 2), (28, bent_top + 22)], "bent, to scale", 12.5,
            svg.SECONDARY, "start", "600")
    if kind == "rolling-offset":
        _roll_inset(c, sp, geo, bent_top)
    # every FAIL and every MARGINAL the worksheet has, never a pass while either is open
    spot_y = 100 + 30
    for state, text in (("fail", fail_text), ("marginal", marg_text)):
        if not text:
            continue
        txt = ("FAIL  " if state == "fail" else "MARGINAL  ") + text
        w = len(txt) * 14 * 0.56 + 16
        for x, y in ((28 + tag_w + 16, 100), (c.w - 28 - w, bent_top + 6), (28, bent_top + 24),
                     (c.w - 28 - w, c.bottom - 8), (28, c.bottom - 8)):
            b = (x, y - 16, x + w, y + 12)
            if x >= 28 and x + w <= c.w - 28 and sp.ok(b, 6):
                break
        else:
            x, y = 28, spot_y
            b = (x, y - 16, x + w, y + 12)
            spot_y += 30
        if state == "fail":
            c.verdict(x, y, False, text)
        else:
            c.tag(x, y, txt, svg.BG, svg.SECONDARY, svg.INK, 14, anchor="start")
        sp.boxes.append(b)
    c.caption("Marks to the sixteenth from the pipe end. Bends drawn sharp at the real angle, pipe and "
              "obstruction to scale." if sharp else
              "Marks to the sixteenth from the pipe end. Pipe drawn to scale with the take-up's radius. "
              "Your bender's shoe governs.")
    return c.render()


def _roll_inset(c, sp, geo, top):
    """Looking down the run: rise, roll, and the true offset as a right triangle."""
    rise, roll, tilt = geo["rise"], geo["roll"], geo["tilt"]
    x_l, x_r = 660.0, 840.0
    y_t, y_b = top + 40, top + 190
    kk = svg.scale_to_fit(max(roll, 0.01), max(rise, 0.01), x_r - x_l - 70, y_b - y_t - 50)
    ax, ay = x_l + 10, y_b - 30                   # start of the run, low corner
    bx, by = ax + roll * kk, ay                   # after the roll
    tx, ty = bx, ay - rise * kk                   # after the rise
    sp.text([(x_l, y_t - 14)], "looking down the run", 12.5, svg.SECONDARY, "start", "600")
    c.polygon([(ax, ay), (bx, by), (tx, ty)], svg.ACCENT_TINT, svg.BORDER, 1)
    c.line(ax, ay, tx, ty, svg.ACCENT, 3)
    c.line(ax, ay, bx, by, svg.INK, 1.2, dash="4 3")
    c.line(bx, by, tx, ty, svg.INK, 1.2, dash="4 3")
    c.circle(ax, ay, 4, svg.ACCENT, svg.INK, 1)
    c.circle(tx, ty, 4, svg.ACCENT, svg.INK, 1)
    for seg in (((ax, ay), (bx, by)), ((bx, by), (tx, ty)), ((ax, ay), (tx, ty))):
        sp.line(seg[0][0], seg[0][1], seg[1][0], seg[1][1], 1.5)
    sp.text([((ax + bx) / 2, ay + 18)], f"roll {inches(roll)}", 12.5, svg.INK, "middle", "600", gap=6)
    sp.text([(bx + 8, (by + ty) / 2 + 4)], f"rise {inches(rise)}", 12.5, svg.INK, "start", "600", gap=6)
    a = math.degrees(math.atan2(ty - ay, tx - ax))
    mx, my = (ax + tx) / 2, (ay + ty) / 2
    nx, ny = math.sin(math.radians(a)), -math.cos(math.radians(a))
    sp.text([(mx + nx * 14, my + ny * 14 + 4), (mx + nx * 24, my + ny * 24 + 4)],
            f"true {inches(math.hypot(rise, roll))}", 12.5, svg.ACCENT, "middle", "700", rotate=round(a, 1), gap=6)
    sp.text([(x_l, y_b + 4)], f"bends lean {tilt:.0f} deg off plumb", 12.5, svg.SECONDARY, "start", "600", gap=6)
