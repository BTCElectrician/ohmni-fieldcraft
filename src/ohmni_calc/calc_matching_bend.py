"""Matching bend: bend a new pipe to follow an existing pipe of another size through its bend, at a steady gap.

Built from contracts/matching-bend.md. Plan view, both pipes in the plane the bend turns in. The new pipe runs on the
inside or the outside of the existing bend. For a single bend (a 90 or any angle) the new pipe is bent concentric with
the existing one, so the gap holds all the way around: same center, radius less or more by the centerline spacing.
For an offset each pipe is bent on its own shoe and the new pipe's marks shift by spacing x tan(angle / 2).
"""
from __future__ import annotations

import math

from . import chicago, local_codes, methods, svg, tables
from .calc_offset_bend import _Spots, _trace, _vdim, angle_input, inch_input
from .core import Result, fmt, inches, need, register, article
from .display import gap as gap_in

# Outside diameters the pack's conduit_od_in table does not carry. EMT and rigid come from that table.
tables.TABLES.setdefault("conduit_od_imc_pvc_in", {
    "basis": "product",
    "believed_to_match": "Not a code value: nominal outside diameters in inches. IMC believed to match ANSI C80.6 "
                         "(Allied/Atkore IMC catalog). PVC schedule 40 and 80 believed to match NEMA TC 2, which keeps "
                         "the iron pipe size outside diameter for both schedules. Unverified. Read the maker's sheet.",
    "columns": ["IMC", "PVC"],
    "values": {"1/2": [0.815, 0.840], "3/4": [1.029, 1.050], "1": [1.290, 1.315], "1-1/4": [1.638, 1.660],
               "1-1/2": [1.883, 1.900], "2": [2.360, 2.375], "2-1/2": [2.857, 2.875], "3": [3.476, 3.500],
               "3-1/2": [3.971, 4.000], "4": [4.466, 4.500], "5": [None, 5.563], "6": [None, 6.625]},
})

SHOE_KEY = "hand or one-shot shoe, times the code minimum"     # the same entry offset-bend and parallel-rack key
MATCH_TOL = 1 / 16          # a shoe this close to the radius needed makes the bend in one shot
MAX_SHOT_DEG = 9.0          # the pack's default shot: no more than 9 degrees, the trade's ten shots on a 90
OD_SLACK = 0.25             # a typed outside diameter this far off the table is a different size
RADIUS_KEYS = ("existing_centerline_radius_in", "existing_inside_radius_in", "existing_outside_radius_in")
SIDES = {"inside": "inside", "inner": "inside", "in": "inside", "outside": "outside", "outer": "outside",
         "out": "outside"}
METHODS = {"concentric": "concentric", "match": "concentric", "matched": "concentric", "segment": "concentric",
           "segmented": "concentric", "shoe": "shoe", "own shoe": "shoe", "one shot": "shoe", "one-shot": "shoe",
           "own-shoe": "shoe"}

EXAMPLE = {
    "existing_trade_size": "3",
    "existing_conduit_type": "EMT",
    "existing_centerline_radius_in": 15,
    "angle": 90,
    "new_trade_size": "1-1/4",
    "new_conduit_type": "EMT",
    "gap_in": 1,
    "side": "inside",
    "to_existing_start_in": 36,
}

TALK = [
    "What is the existing pipe: trade size, and EMT, IMC, rigid, or PVC schedule 40 or 80? Is it coated?",
    "What is the existing bend: a 90, another angle, or an offset? For an offset, how deep, in inches?",
    "What radius is the existing bend? Off the bender's chart it is the centerline radius. Measured in the field, "
    "did you measure to the inside of the bend or to the back of it? For a 90, lay a straightedge on the back of "
    "each leg: from where they cross to where the pipe leaves the straightedge is the outside radius.",
    "Was the existing bend made in shots? If so, how many?",
    "What is the new pipe: trade size and kind?",
    "How much gap do you want between the two pipes, wall to wall, in inches?",
    "Looking down on the bend so both pipes turn in the picture: is the new pipe on the inside of the turn or the "
    "outside? For an offset, at the first bend. If both pipes turn together side by side, like two pipes on a wall "
    "both turning up off it, this is not the tool: bend the new pipe to the same radius with the same start mark.",
    "Where does the existing bend start? Lay a straightedge on its straight run and mark where the pipe leaves it. "
    "How far is that from the end of your new pipe, measured along the run? For a 90 you can instead give how far "
    "the near face of the existing leg is from the end of your new pipe.",
    "What centerline radius is on your bender's shoe for the new pipe, off the bender or its chart, in inches? For "
    "heat-bent PVC, the radius of the form or factory bend.",
]


def _shoe_factor() -> float:
    v = tables.TABLES["bend_shoe_heavy_end_factor"]["values"]
    return float(v[SHOE_KEY]) if SHOE_KEY in v else float(next(iter(v.values())))


def _word(raw, choices: dict, key: str, ask: str) -> str:
    t = " ".join(str(raw).strip().lower().replace("_", " ").split())
    if t not in choices:
        raise ValueError(f"Input '{key}' is {raw!r}. {ask}")
    return choices[t]


def _deg(a: float) -> str:
    """Degrees the way a crew says them: 22-1/2, 7-1/2, 9."""
    whole = int(a)
    if abs(a - whole - 0.5) < 1e-9:
        return f"{whole}-1/2" if whole else "1/2"
    return fmt(a, 2)


def _shots(n: int) -> str:
    return f"{n} shot" if n == 1 else f"{n} shots"


def _default_shots(angle: float) -> int:
    """The fewest shots of no more than 9 degrees, each a whole or half degree where that takes at most a few more."""
    n0 = max(1, math.ceil(angle / MAX_SHOT_DEG - 1e-9))
    for n in range(n0, n0 + 6):
        per = angle / n
        if abs(per * 2 - round(per * 2)) < 1e-9:
            return n
    return n0


def _pipe(inputs, which: str):
    """One pipe: (kind, name, trade size, outside diameter, steps, table used or None)."""
    who = "existing" if which == "existing" else "new"
    ts_key, type_key, od_key = f"{which}_trade_size", f"{which}_conduit_type", f"{which}_od_in"
    raw_ts, raw_type = inputs.get(ts_key), inputs.get(type_key)
    typed = inch_input(inputs, od_key, 0.3, 8) if inputs.get(od_key) not in (None, "") else None
    if raw_ts in (None, ""):
        raise ValueError(f"Missing input: {ts_key}. Ask the {who} pipe's trade size. Do not guess: the spacing "
                         "and the bend radius both go with it.")
    if raw_type in (None, ""):
        raise ValueError(f"Missing input: {type_key}. Ask whether the {who} pipe is EMT, IMC, rigid, or PVC schedule "
                         "40 or 80, and whether it is coated. The outside diameters differ.")
    m = methods.resolve(raw_type, type_key)
    kind = methods.table_kind(m)
    ts = tables.norm_trade_size(raw_ts)
    name = {"EMT": "EMT", "IMC": "IMC", "RMC": "rigid", "PVC40": "PVC schedule 40",
            "PVC80": "PVC schedule 80"}[kind]
    if m.coated:
        name = "PVC-coated " + name
    if ts not in tables.TABLES["bend_radius_one_shot_in"]["values"]:
        raise ValueError(f"Pipe size {raw_ts!r} for the {who} pipe is not one this pack knows. Trade sizes: "
                         f"{', '.join(tables.TABLES['bend_radius_one_shot_in']['values'])}. Ask the user.")
    if kind in ("EMT", "RMC"):
        table, col = "conduit_od_in", kind
    else:
        table, col = "conduit_od_imc_pvc_in", "IMC" if kind == "IMC" else "PVC"
    row = tables.TABLES[table]["values"].get(ts)
    od_t = row[tables.TABLES[table]["columns"].index(col)] if row else None
    od_t = float(od_t) if od_t else None
    label = f"{who.capitalize()} pipe outside diameter"
    if m.coated:
        if typed is None:
            raise ValueError(f"Missing input: {od_key}. The {who} pipe is coated, and a coating makes it fatter by an "
                             "amount only the maker's sheet gives. Ask for the coated outside diameter, in inches. "
                             "Do not guess: the spacing and every mark move with it.")
        if od_t is not None and typed < od_t:
            raise ValueError(f"{od_key} is {fmt(typed, 3)} inches, under the {od_t:g} inch bare {ts} inch pipe under "
                             "the coating. A coated pipe is fatter than bare. Read it back off the maker's sheet.")
        if od_t is not None and typed > od_t + 1.0:
            raise ValueError(f"{od_key} is {fmt(typed, 3)} inches, over an inch fatter than bare {ts} inch pipe. That "
                             "is a different size. Read it back and check the trade size.")
        return kind, name, ts, typed, [(label, "coated, as given off the maker's sheet", f"{typed:g}",
                                        f"{typed:.3f} in")], None
    if typed is not None:
        if od_t is not None and abs(typed - od_t) > OD_SLACK:
            raise ValueError(f"{od_key} is {fmt(typed, 3)} inches, but {ts} inch {name} is about {od_t:g}. That is a "
                             "different size. Read it back and check the trade size and the pipe kind.")
        return kind, name, ts, typed, [(label, "as given off the maker's sheet", f"{typed:g}"
                                        + (f" (the pack's table has {od_t:g})" if od_t else ""),
                                        f"{typed:.3f} in")], None
    if od_t is None:
        raise ValueError(f"{name} does not come in {ts} inch in this pack's diameter table. Ask the user which pipe it "
                         f"is, or for its outside diameter off the maker's sheet ({od_key}).")
    return kind, name, ts, od_t, [(label, f"{ts} inch {name}, from the pack's diameter table", f"{ts} inch",
                                   f"{od_t:.3f} in")], table


def _radius_min(ts: str):
    one = float(tables.TABLES["bend_radius_one_shot_in"]["values"][ts])
    other = float(tables.TABLES["bend_radius_other_in"]["values"][ts])
    return one, other


# ---------------------------------------------------------------- geometry

def _dist_piece(px, py, p) -> float:
    """Shortest distance from a point to one traced piece (a straight or an arc), exact."""
    if p[0] == "line":
        _, _, ln, x, y, h = p
        dx, dy = math.cos(h), math.sin(h)
        t = max(0.0, min(ln, (px - x) * dx + (py - y) * dy))
        return math.hypot(px - x - t * dx, py - y - t * dy)
    _, _, ln, cx, cy, h0, sg, rad = p
    sweep = ln / rad
    th0 = h0 - sg * math.pi / 2
    rel = ((math.atan2(py - cy, px - cx) - th0) * sg) % (2 * math.pi)
    if rel <= sweep + 1e-12:
        return abs(math.hypot(px - cx, py - cy) - rad)
    ends = [(cx + rad * math.cos(th0), cy + rad * math.sin(th0)),
            (cx + rad * math.cos(th0 + sg * sweep), cy + rad * math.sin(th0 + sg * sweep))]
    return min(math.hypot(px - ex, py - ey) for ex, ey in ends)


def _samples(pieces):
    """Points along a traced centerline: every 1/4 inch on a straight, every half degree on an arc, every corner."""
    pts = []
    for p in pieces:
        if p[0] == "line":
            n = max(1, int(math.ceil(p[2] / 0.25)))
        else:
            n = max(2, int(math.ceil(math.degrees(p[2] / p[7]) / 0.5)))
        for i in range(n + 1):
            t = p[2] * i / n
            if p[0] == "line":
                _, _, _, x, y, h = p
                pts.append((x + t * math.cos(h), y + t * math.sin(h)))
            else:
                _, _, _, cx, cy, h0, sg, rad = p
                h = h0 + sg * t / rad
                pts.append((cx + sg * rad * math.sin(h), cy - sg * rad * math.cos(h)))
    return pts


def _closest(new_pieces, old_pieces):
    """The closest the new centerline comes to the existing one, and where."""
    best, where = float("inf"), (0.0, 0.0)
    for px, py in _samples(new_pieces):
        d = min(_dist_piece(px, py, p) for p in old_pieces)
        if d < best:
            best, where = d, (px, py)
    return best, where


def _segment_ops(lead: float, radius: float, angle: float, shots: int, leg: float):
    """A segment bend as a trace: straight to the first shot, a sharp turn at every shot, straight off the last.
    The corners sit on a polygon whose sides touch the circle of this radius, so the legs land where a smooth bend
    of this radius puts them."""
    per = angle / shots
    half = radius * math.tan(math.radians(per) / 2)
    ops = [("line", lead + half)]
    for k in range(shots):
        ops.append(("turn", per))
        ops.append(("line", 2 * half if k < shots - 1 else half + leg))
    return ops


def _proj(pt, deg):
    return pt[0] * math.cos(math.radians(deg)) + pt[1] * math.sin(math.radians(deg))


def _end(pieces):
    p = pieces[-1]
    if p[0] == "line":
        _, _, ln, x, y, h = p
        return x + ln * math.cos(h), y + ln * math.sin(h)
    _, _, ln, cx, cy, h0, sg, rad = p
    h = h0 + sg * ln / rad
    return cx + sg * rad * math.sin(h), cy - sg * rad * math.cos(h)


@register("matching-bend", "Bend a new pipe to follow an existing pipe of another size through its bend, at a "
          "steady gap: radius, shots, marks, and whether they clear.", EXAMPLE, TALK, contract=True)
def matching_bend(inputs: dict) -> Result:
    # ---- read every input first
    kind_e, name_e, ts_e, od_e, steps_e, tab_e = _pipe(inputs, "existing")
    kind_n, name_n, ts_n, od_n, steps_n, tab_n = _pipe(inputs, "new")
    depth = inch_input(inputs, "offset_depth_in", 0.25, 240) if inputs.get("offset_depth_in") not in (None, "") \
        else None
    offset = depth is not None
    angle = angle_input(inputs, "angle", hi=89 if offset else 90)
    given = [k for k in RADIUS_KEYS if inputs.get(k) not in (None, "")]
    if not given:
        raise ValueError("Missing input: existing_centerline_radius_in (or existing_inside_radius_in, or "
                         "existing_outside_radius_in). Ask how they have the existing bend's radius: off the bender's "
                         "chart is the centerline radius; measured in the field, to the inside of the bend or to the "
                         "back of it. Do not guess. The new pipe's radius and every mark come from it.")
    if len(given) > 1:
        raise ValueError(f"Give the existing bend's radius one way only. Got {', '.join(given)}. Ask which one they "
                         "measured.")
    rkey = given[0]
    r_raw = inch_input(inputs, rkey, 1, 600)
    if inputs.get("gap_in") in (None, ""):
        raise ValueError("Missing input: gap_in. Ask how much air they want between the two pipes, wall to wall, in "
                         "inches. Do not guess: the new pipe's radius moves with it.")
    gap = inch_input(inputs, "gap_in", 0, 24)
    if inputs.get("side") in (None, ""):
        raise ValueError("Missing input: side. Ask whether the new pipe runs on the inside of the existing bend or the "
                         "outside" + (" at the first bend" if offset else "") + ". Do not guess: it flips the radius.")
    side = _word(inputs["side"], SIDES, "side", "Say inside or outside: which side of the existing bend's turn the "
                 "new pipe runs on.")
    n_e = need(inputs, "existing_shots", int, minimum=1, maximum=90) \
        if inputs.get("existing_shots") not in (None, "") else None
    shots_in = need(inputs, "shots", int, minimum=1, maximum=90) if inputs.get("shots") not in (None, "") else None
    raw_method = inputs.get("new_bend")
    method = None if raw_method in (None, "") else _word(
        raw_method, METHODS, "new_bend", "Say concentric (bent to the radius that keeps the gap, in shots if need be) "
        "or shoe (one shot on the new pipe's own shoe).")
    r_s = inch_input(inputs, "new_bend_radius_in", 1, 120) if inputs.get("new_bend_radius_in") not in (None, "") \
        else None
    to_start = inch_input(inputs, "to_existing_start_in", 0, 1200) \
        if inputs.get("to_existing_start_in") not in (None, "") else None
    to_leg = inch_input(inputs, "to_existing_leg_in", 0, 1200) if inputs.get("to_existing_leg_in") not in (None, "") \
        else None
    shoe_e = inch_input(inputs, "existing_shoe_radius_in", 1, 600) \
        if inputs.get("existing_shoe_radius_in") not in (None, "") else None

    pvc_n = kind_n.startswith("PVC")
    one_e, oth_e = _radius_min(ts_e)
    one_n, oth_n = _radius_min(ts_n)
    fac = _shoe_factor()
    if to_start is not None and to_leg is not None:
        raise ValueError("Give to_existing_start_in or to_existing_leg_in, not both. They measure the same thing two "
                         "ways, and two numbers can disagree.")
    if to_leg is not None and (offset or abs(angle - 90) > 1e-9):
        raise ValueError("to_existing_leg_in works only for a 90, where the existing leg is square to the run. Ask "
                         "where the existing bend starts instead (to_existing_start_in).")
    if offset:
        if n_e not in (None, 1):
            raise ValueError("existing_shots is for one bend made in shots. An offset's bends are worked as one-shot "
                             "bends here. Leave it off.")
        if shots_in is not None:
            raise ValueError("shots is for a concentric bend. An offset is bent on each pipe's own shoe, with the new "
                             "pipe's marks shifted. Leave it off.")
        if method == "concentric":
            raise ValueError("An offset is matched by bending each pipe on its own shoe and shifting the new pipe's "
                             "marks. Concentric offsets are not covered. Leave new_bend off.")
    if pvc_n and shots_in is not None:
        raise ValueError("PVC is bent with heat, smooth, not in shots. Leave shots off for PVC.")
    if method == "shoe" and shots_in is not None:
        raise ValueError("shots is for a concentric bend. With new_bend: shoe the new pipe is bent in one shot on its "
                         "own shoe. Leave one of them off.")
    if not pvc_n and r_s is not None and r_s < one_n - 1e-9:
        raise ValueError(f"A shoe radius of {inches(r_s)} is under the {inches(one_n)} the code table gives as the "
                         f"smallest for {ts_n} inch pipe, so it is likely misread. It is the centerline radius off the "
                         "bender or its chart. Read it back and ask.")

    r = Result("matching-bend", "Matching bend: new pipe follows the existing one", inputs, {})
    for s_ in steps_e + steps_n:
        r.step(*s_)
    for tab in (tab_e, tab_n):
        if tab:
            r.use_table(tab)
    r.use_table("bend_radius_one_shot_in")
    r.use_table("bend_radius_other_in")
    local_codes.uses(method=inputs.get("new_conduit_type"), resolved=local_codes.pipe_word(kind_n),
                     where="the new pipe")

    # ---- the existing bend's centerline radius
    if rkey == "existing_centerline_radius_in":
        r_e = r_raw
        r.step("Existing bend, centerline radius", "as given (off the bender's chart or measured)", f"{r_raw:g}",
               f"{r_e:.3f} in ({inches(r_e)})")
    elif rkey == "existing_inside_radius_in":
        r_e = r_raw + od_e / 2
        r.step("Existing bend, centerline radius", "inside radius + existing OD / 2", f"{r_raw:g} + {od_e:g} / 2",
               f"{r_e:.3f} in ({inches(r_e)})")
    else:
        r_e = r_raw - od_e / 2
        r.step("Existing bend, centerline radius", "outside (back) radius - existing OD / 2",
               f"{r_raw:g} - {od_e:g} / 2", f"{r_e:.3f} in ({inches(r_e)})")
    if r_e < one_e - 1e-9:
        hint = (" If you measured to the inside of the bend, give it as existing_inside_radius_in."
                if rkey == "existing_centerline_radius_in" else "")
        raise ValueError(f"That puts the existing bend's centerline radius at {inches(r_e)}, under the {inches(one_e)} "
                         f"the code table gives as the tightest for {ts_e} inch pipe, so it is likely misread.{hint} "
                         "Read it back and ask how it was measured.")
    if n_e not in (None, 1) and angle / n_e < 0.5:
        raise ValueError(f"{n_e} shots on {article(fmt(angle))} degree bend is under half a degree a shot. Read the shot "
                         "count back.")
    r.step("Minimum bend radius, both pipes", "code table, one shot and full shoe; other bends (segment and heat)",
           f"existing {ts_e} inch: {one_e:g}, {oth_e:g}; new {ts_n} inch: {one_n:g}, {oth_n:g}",
           "believed to match Chapter 9 Table 2; the pack carries the same values for NEC 2017 and 2023")

    # ---- spacing between the centerlines
    s = od_e / 2 + gap + od_n / 2
    r.step("Centerline spacing", "existing OD / 2 + gap + new OD / 2", f"{od_e:g} / 2 + {gap:g} + {od_n:g} / 2",
           f"{s:.3f} in ({inches(s)})")
    sign = 1.0 if side == "inside" else -1.0
    y_n = sign * s
    half_t = math.tan(math.radians(angle) / 2)
    rad = math.radians(angle)

    # ---- where the existing bend starts, from the new pipe's end
    seg_e = n_e is not None and n_e > 1
    x0_range = None
    if shoe_e is not None:
        if not seg_e:
            raise ValueError("existing_shoe_radius_in is for an existing bend made in shots (give existing_shots). "
                             "A smooth bend's radius is the existing radius itself. Leave it off.")
        if shoe_e < one_e - 1e-9:
            raise ValueError(f"An existing shoe radius of {inches(shoe_e)} is under the {inches(one_e)} the code table "
                             f"gives as the smallest for {ts_e} inch pipe, so it is likely misread. Read it back.")
        if shoe_e > r_e + 1e-9:
            raise ValueError(f"A bend in shots cannot come out tighter than the shoe it was made on, and "
                             f"{inches(shoe_e)} is more than the {inches(r_e)} bend radius. Read both back.")
    if seg_e:
        half_shot = math.tan(math.radians(angle / n_e) / 2)
        r.step("Existing bend in shots", "degrees per shot = angle / shots", f"{fmt(angle)} / {n_e}",
               f"{_deg(angle / n_e)} degrees a shot")
    else:
        r.step("Existing bend", "taken as one smooth bend (one shot or a factory elbow); existing_shots not given"
               if n_e is None else "one smooth bend", "", "smooth")
    if to_start is not None:
        x0 = to_start
        if seg_e:
            # The pipe leaves the straightedge where the first shot's own small bend begins: the shoe radius x
            # tan(shot / 2) before that shot's corner. The start of the whole bend is the bend radius x tan(shot / 2)
            # before the same corner.
            if shoe_e is not None:
                x0 = to_start - (r_e - shoe_e) * half_shot
                r.step("Existing bend's start of bend", "where it leaves the straightedge - (bend radius - shoe "
                       "radius) x tan(shot / 2)", f"{to_start:g} - ({r_e:.3f} - {shoe_e:g}) x "
                       f"tan({_deg(angle / n_e)} / 2)", f"{x0:.3f} in from the end of the new pipe")
            else:
                lo_x, hi_x = to_start - (r_e - one_e) * half_shot, to_start
                x0 = (lo_x + hi_x) / 2
                r.step("Existing bend's start of bend, shoe not given", "where it leaves the straightedge - (bend "
                       "radius - shoe radius) x tan(shot / 2), for a shoe from the code minimum up to the bend "
                       "radius; the marks use the middle", f"{to_start:g} - ({r_e:.3f} - {one_e:g} to {r_e:.3f}) "
                       f"x tan({_deg(angle / n_e)} / 2)", f"{lo_x:.3f} to {hi_x:.3f} in, marks from {x0:.3f}")
                if hi_x - lo_x > 1 / 16:
                    x0_range = (lo_x, hi_x)
        else:
            r.step("Existing bend's start of bend", "where it leaves the straightedge, squared across",
                   f"{to_start:g}", f"{x0:.3f} in from the end of the new pipe")
    elif to_leg is not None:
        x0 = to_leg - r_e + od_e / 2
        r.step("Existing bend's start of bend", "near face of the existing leg - existing radius + existing OD / 2",
               f"{to_leg:g} - {r_e:.3f} + {od_e:g} / 2", f"{x0:.3f} in from the end of the new pipe")
    else:
        x0 = 0.0
    ref = to_start is not None or to_leg is not None
    from_where = "from the end of the new pipe" if ref else "past the start line"

    flags = []        # (state, short words) for the picture
    if x0_range:
        alt = " Or, for a 90, measure to the near face of the existing leg instead (to_existing_leg_in)." \
            if abs(angle - 90) < 1e-9 else ""
        r.check("Where the existing bend starts", True, f"MARGINAL: give existing_shoe_radius_in, the shoe the existing "
                f"bend was made on. On a bend in shots the pipe leaves the straightedge where the first shot begins, "
                f"so the start of the whole bend is {x0_range[0]:.3f} to {x0_range[1]:.3f} in from your end, by that "
                f"shoe. The marks here use the middle.{alt}")
        flags.append(("marginal", "existing start not pinned"))
    lay = {"offset": offset, "angle": angle, "side": side, "s": s, "gap": gap, "od_e": od_e, "od_n": od_n,
           "r_e": r_e, "x0": x0, "y_n": y_n, "ref": ref, "seg_e": n_e if seg_e else None, "x0_range": x0_range,
           "name_e": f"{ts_e} inch {name_e}", "name_n": f"{ts_n} inch {name_n}", "from_where": from_where}
    if offset:
        _offset(r, lay, flags, depth=depth, r_s=r_s, one_n=one_n, oth_n=oth_n, pvc_n=pvc_n, fac=fac,
                ts_n=ts_n, name_n=name_n)
    else:
        _bend(r, lay, flags, n_e=n_e if seg_e else None, shots_in=shots_in, method=method, r_s=r_s, one_n=one_n,
              oth_n=oth_n, pvc_n=pvc_n, fac=fac, ts_n=ts_n, name_n=name_n, rad=rad, half_t=half_t)

    # ---- what every answer says
    r.warn("Find where the existing bend starts with a straightedge along its straight run: the start is where the "
           "pipe leaves it. Square that across to the new pipe. A start mark off by an inch puts the new leg an inch "
           "off." + (" On a bend in shots that is where the first shot begins, which depends on the shoe that made "
                     "it." if seg_e and to_start is not None else ""))
    if gap < 0.5:
        r.warn(f"Under 1/2 inch of gap. Couplings and straps are fatter than the pipe. Keep couplings out of the bend "
               "and check them against the gap.")
    if side == "outside" and not offset and n_e is None:
        r.warn("The existing bend was taken as smooth. If it was made in shots, give existing_shots: on the outside, "
               "each corner of a coarse segment bend comes toward the new pipe.")
    r.warn("This works in one plane: the new pipe beside the existing one in the plane the bend turns in. If both "
           "pipes turn together side by side, bend the new pipe to the same radius with the same start mark.")
    if chicago.on() and (kind_n.startswith("PVC") or kind_e.startswith("PVC")):
        _, _, said = chicago.method("PVC")
        r.use_table("chicago_wiring_methods")
        r.warn(f"In the City of Chicago, PVC is {said}. This calculator cannot see where the pipe runs, so check the "
               "location against that list.")
        r.answer["Chicago, PVC"] = said
    r.answer["not checked"] = ("couplings, straps and supports against the gap; springback and field tolerance on each "
                               "shot; anything else near the bend; whether the existing bend is really the radius given")
    r._layout = lay
    r.figure_svg = _figure(lay, flags)
    return r


def _touch(x: float) -> float:
    """A wall to wall gap within 1e-9 in of zero is zero: the walls touch. Float noise is not a hit."""
    return 0.0 if abs(x) < 1e-9 else x


def _gap_words(x: float) -> str:
    """The tightest gap for a step: thousandths, the walls touching, or how far they run into each other."""
    if x == 0:
        return "0.000 in: the walls touch"
    return f"{x:.3f} in" if x > 0 else f"none: {_overlap(-x)} into each other"


def _clear(x: float) -> str:
    """A gap as the answer gives it: 0" only when the walls touch; a gap under 1/32 inch is never rounded to 0"."""
    if x == 0:
        return '0"'
    shown = inches(x)
    return shown if shown != '0"' else 'under 1/32"'


AIR_BENDS = "Under 1/4 inch of air in the bends. Couplings and straps there will hit. Check them."
AIR_BEND = "Under 1/4 inch of air in the bend. Check couplings and straps there."


def _overlap(x: float) -> str:
    """How far the pipes run into each other, never printed as 0": under 1/32 inch it is given in thousandths."""
    shown = inches(x)
    return shown if shown != '0"' else f"{gap_in(x, 3)} in"


def _bend(r, lay, flags, *, n_e, shots_in, method, r_s, one_n, oth_n, pvc_n, fac, ts_n, name_n, rad, half_t):
    """One bend, a 90 or any angle: the new pipe concentric with the existing bend, or one shot on its own shoe."""
    angle, side, s, r_e, x0, y_n = lay["angle"], lay["side"], lay["s"], lay["r_e"], lay["x0"], lay["y_n"]
    gap, od_n, from_where = lay["gap"], lay["od_n"], lay["from_where"]
    r_t = r_e - s if side == "inside" else r_e + s
    r.step("New pipe radius that keeps the gap (concentric)",
           "existing radius - spacing (inside)" if side == "inside" else "existing radius + spacing (outside)",
           f"{r_e:.3f} {'-' if side == 'inside' else '+'} {s:.3f}",
           f"{r_t:.3f} in ({inches(r_t)})" if r_t > 0 else
           f"none: the spacing is {s - r_e:.3f} in more than the existing radius")
    if method is None:
        method = "concentric"
        r.step("How the new pipe is bent", "not given: concentric with the existing bend, so the gap holds all the "
               "way around", "", "concentric")
    lay["r_t"] = r_t
    low = oth_n if pvc_n else one_n
    cname = f"New bend at least the minimum radius for {ts_n} inch {name_n}"

    # ---- the radius cannot be made at all
    if r_t < low - 1e-9 and method == "concentric":
        halves = lay["od_e"] / 2 + od_n / 2
        one_note = "" if pvc_n else " At that gap only a one-shot shoe of that radius makes it"
        if side == "inside":
            g_max = (r_e - low) - halves
            g_seg = (r_e - oth_n) - halves
            parts = []
            if g_max >= 0:
                seg = "" if pvc_n else (f"; to segment it, close the gap to {_down(g_seg)} or less" if g_seg >= 0
                                        else f"; segment bends need at least {inches(oth_n)}, which this bend cannot "
                                        "give on the inside")
                parts.append(f"Close the gap to {_down(g_max)} or less.{one_note}{seg}.")
            if r_e + s >= low:
                parts.append(f"Or run the new pipe on the outside (radius {inches(r_e + s)}).")
            fix = " ".join(parts) or "It cannot follow this bend on either side. Bend it on its own shoe and rerun."
        else:
            g_need = low - r_e - halves
            g_seg = oth_n - r_e - halves
            seg = "" if pvc_n else f"; to segment it, open the gap to {_up(g_seg)} or more"
            fix = (f"Open the gap to {_up(g_need)} or more.{one_note}{seg}. Or bend it on its own shoe "
                   "(new_bend: shoe) and rerun to check it clears.")
        tightest = f"{inches(low)} the code table gives as the tightest {'heat bend' if pvc_n else 'bend'} for {ts_n} inch"
        if r_t > 0:
            r.check(cname, False, f"To keep {article(inches(gap))} gap on the {side} it would bend at {inches(r_t)}, under "
                    f"the {tightest}. It cannot follow this bend. {fix}")
            needs = f"the new pipe would need {article(inches(r_t))} radius, under the {inches(low)} minimum for {ts_n} inch"
        else:
            # the spacing is more than the existing radius: no radius at all keeps the gap (fuzzing, 2026-12-18)
            r.check(cname, False, f"To keep {article(inches(gap))} gap on the {side} the new pipe would need a radius under "
                    f"zero: the spacing is more than the existing radius. The code table gives {inches(low)} as the "
                    f"tightest {'heat bend' if pvc_n else 'bend'} for {ts_n} inch. It cannot follow this bend. {fix}")
            needs = (f"no radius keeps {article(inches(gap))} gap on the inside of this bend (the minimum for {ts_n} inch is "
                     f"{inches(low)})")
        flags.append(("fail", "radius under the minimum"))
        r.answer = {"matching bend": f"NO, {needs}. {fix}",
                    "centerline spacing": f"{inches(s)} ({s:.3f} in)"}
        lay.update(how="none", new=None, rows=[], headline=(f"Cannot follow: needs R {inches(r_t)}" if r_t > 0 else
                                                                "Cannot follow: no radius keeps the gap") + ", minimum "
                   f"{inches(low)}")
        lay["existing"] = _trace((x0 - _lead(lay), 0.0), 0.0, _old_ops(lay, n_e, _lead(lay), _lead(lay)))[0]
        return

    # ---- how the new pipe is bent
    if pvc_n:
        if method == "concentric" and r_s is not None:
            raise ValueError("For a concentric bend in PVC, the form is cut to the radius this gives. Leave "
                             "new_bend_radius_in off, or say new_bend: shoe for a factory bend or form you already "
                             "have.")
        if method == "shoe" and r_s is None:
            raise ValueError("Missing input: new_bend_radius_in. With new_bend: shoe, ask the centerline radius of the "
                             "factory bend or form the PVC goes on, in inches.")
        how = "heat" if method == "concentric" else "form"
    elif method == "shoe":
        if r_s is None:
            raise ValueError("Missing input: new_bend_radius_in. With new_bend: shoe, ask the centerline radius on the "
                             "new pipe's shoe, off the bender or its chart, in inches.")
        how = "one shot"
    elif shots_in is None and r_s is not None and abs(r_s - r_t) <= MATCH_TOL:
        how = "one shot"
    else:
        how = "segment"
    r_n = r_t if how in ("heat", "segment") else r_s
    lay["how"], lay["r_n"] = how, r_n
    # Under the segment minimum with no shoe given, only a one-shot shoe of the concentric radius makes it: the bend
    # is worked as that smooth arc, with no shots, and its marks are the ones a one-shot bend gives.
    shoe_only = how == "segment" and r_t < oth_n - 1e-9 and r_s is None
    segmented = how == "segment" and not shoe_only

    # ---- the new start, and the shots
    x_s = x0 + (r_t - r_n) * half_t
    if how in ("one shot", "form"):
        r.step("New start of bend, on its own radius", "existing start + (radius that keeps the gap - your radius) x "
               "tan(angle / 2)", f"{x0:.3f} + ({r_t:.3f} - {r_n:g}) x {half_t:.4f}", f"{x_s:.3f} in {from_where}")
    else:
        r.step("New start of bend", "square across from the existing start: concentric bends start on the same line",
               f"{x0:.3f}", f"{x_s:.3f} in {from_where}")
    if lay["ref"] and x_s < -1e-9:
        raise ValueError(f"The new bend would start {inches(-x_s)} behind the end of the new pipe. Measure from a "
                         "point farther back on the new pipe (a coupling or a mark) and give that.")
    rows = []
    if segmented:
        if shots_in is not None:
            n = shots_in
            r.step("Shots", "as given", f"{n}", f"{n}")
        elif n_e is not None:
            n = n_e
            r.step("Shots", "the same count as the existing bend, so each shot sits on the same line from the "
                   "center as the existing shot and the gap holds", f"{n_e}", f"{n}")
        else:
            n = _default_shots(angle)
            r.step("Shots", f"not given: the fewest shots of no more than {MAX_SHOT_DEG:g} degrees", f"{fmt(angle)} / "
                   f"{MAX_SHOT_DEG:g}", f"{n}")
        per = angle / n
        d = 2 * r_t * math.tan(math.radians(per) / 2)
        arc = r_t * rad
        r.step("Degrees a shot", "angle / shots", f"{fmt(angle)} / {n}", f"{_deg(per)} degrees")
        r.step("Arc length at that radius", "radius x angle in radians", f"{r_t:.3f} x {rad:.4f}",
               f"{arc:.3f} in ({inches(arc)})")
        r.step("Shot spacing, center to center", "2 x radius x tan(shot / 2), the arc length / shots corrected a "
               "hair so the legs land where a smooth bend puts them", f"2 x {r_t:.3f} x tan({_deg(per)} / 2); "
               f"{arc:.3f} / {n} = {arc / n:.3f}", f"{d:.4f} in ({inches(d)})")
        for k in range(1, n + 1):
            off = (k - 0.5) * d
            rows.append((f"shot {k}", off, x_s + off))
        for k in sorted({k for k in (1, 2, n) if k <= n}):
            off = (k - 0.5) * d
            r.step(f"Shot {k} mark, the middle of that shot", "start + (shot - 1/2) x spacing",
                   f"{x_s:.3f} + {k - 0.5:g} x {d:.4f}", f"{x_s + off:.3f} in ({inches(x_s + off)}) {from_where}")
        end = x_s + n * d
        r.step("End of bend", "start + shots x spacing", f"{x_s:.3f} + {n} x {d:.4f}",
               f"{end:.3f} in ({inches(end)}) {from_where}")
        lay["shots"], lay["per"], lay["d"] = n, per, d
        developed = n * d
    else:
        arc = r_n * rad
        r.step("Developed length of the bend", "radius x angle in radians", f"{r_n:.3f} x {rad:.4f}",
               f"{arc:.3f} in ({inches(arc)})")
        end = x_s + arc
        r.step("End of bend", "start + developed length", f"{x_s:.3f} + {arc:.3f}",
               f"{end:.3f} in ({inches(end)}) {from_where}")
        developed = arc
        lay["shots"] = None
    tangent = r_n * half_t
    gain = 2 * tangent - developed
    r.step("Start of bend to the corner (where the two straight centerlines cross)", "radius x tan(angle / 2)",
           f"{r_n:.3f} x {half_t:.4f}", f"{tangent:.3f} in ({inches(tangent)})")
    r.step("Gain", "2 x (start to corner) - " + ("shots x spacing" if segmented else "developed length"),
           f"2 x {tangent:.3f} - {developed:.3f}", f"{gain:.3f} in ({inches(gain)})")
    middle = x_s + developed / 2
    if how in ("one shot", "form") or shoe_only:
        r.step("Middle of the bend, on the pipe", "start + developed length / 2", f"{x_s:.3f} + {developed:.3f} / 2",
               f"{middle:.3f} in ({inches(middle)}) {from_where}")
    back = None
    if abs(angle - 90) < 1e-9:
        back = x_s + r_n + od_n / 2
        r.step("Back of the new 90, where its far face lands", "start + radius + new OD / 2",
               f"{x_s:.3f} + {r_n:.3f} + {od_n:g} / 2", f"{back:.3f} in ({inches(back)}) {from_where}")
    rows = [("start", 0.0, x_s)] + rows + [("end", end - x_s, end)]

    # ---- can it be made
    _radius_checks(r, flags, how=how, r_n=r_n, r_t=r_t, r_s=r_s, one_n=one_n, oth_n=oth_n, fac=fac, ts_n=ts_n,
                   name_n=name_n, pvc_n=pvc_n)

    # ---- do the pipes clear, through the whole bend
    lead = _lead(lay)
    far = lead + 2 * (r_e + s)
    # where the existing bend really starts: one place, or both ends of the range when its shoe was not given
    olds = [_trace((xe - far, 0.0), 0.0, _old_ops(lay, n_e, far, far))[0] for xe in (lay["x0_range"] or (x0,))]
    # both pipes turn the same way; the side only moves the new pipe over and changes its radius. The new pipe's
    # straight runs in from before both starts: a shoe bigger than the concentric radius starts before the existing.
    x_in = min(x0, x_s) - lead
    new_ops = (_segment_ops(x_s - x_in, r_t, angle, lay["shots"], lead) if segmented
               else [("line", x_s - x_in), ("arc", r_n, angle), ("line", lead)])
    new = _trace((x_in, y_n), 0.0, new_ops)[0]
    _clearance(r, flags, lay, new, olds)
    lay["existing"] = _trace((x0 - lead, 0.0), 0.0, _old_ops(lay, n_e, lead, lead))[0]
    lay["new"] = new
    lay["rows"] = rows
    lay["start"] = x_s
    past = "past" if x_s >= x0 else "before"      # a shoe bigger than the concentric radius starts before the existing
    if segmented:
        lay["headline"] = (f"{_shots(lay['shots'])} of {_deg(lay['per'])} deg, {inches(lay['d'])} apart, "
                           f"R {inches(r_t)}")
    elif how == "heat":
        lay["headline"] = f"Heat-bend on a form, R {inches(r_t)}"
    else:
        lay["headline"] = f"One shot on R {inches(r_n)}, start {inches(abs(x_s - x0))} {past} the existing start" \
            if abs(x_s - x0) >= 1 / 32 else f"One shot on R {inches(r_n)}"

    # ---- the answer, headline first
    lay["shot_marks"] = segmented
    if shoe_only:
        head = (f"Only a one-shot shoe of {inches(r_t)} makes it: segment bends need at least {inches(oth_n)} for "
                f"{ts_n} inch")
        lay["headline"] = f"Only a one-shot {inches(r_t)} shoe makes it"
    elif how == "segment":
        head = (f"Segment-bend it: {_shots(lay['shots'])} of {_deg(lay['per'])} degrees, {inches(lay['d'])} apart, "
                f"centerline radius {inches(r_t)}")
    elif how == "heat":
        head = f"Heat-bend it on a form cut to {article(inches(r_t))} centerline radius"
    elif how == "form":
        head = f"Bend it on your {inches(r_n)} form, starting at {inches(x_s)} {from_where}"
    else:
        head = f"One shot on your {inches(r_n)} shoe"
    worst = [st for st, _ in flags]
    if "fail" in worst:
        head = "NO, see the checks. " + head
    elif "marginal" in worst:
        head = "MARGINAL, see the checks. " + head
    r.answer["matching bend"] = head
    if lay["seg_e"] and abs(x_s - x0) < 1e-9:
        start_words = (f"{inches(x_s)} {from_where}, the start line of the bend: the existing pipe's first shot "
                       "comes after it")
    else:
        start_words = (f"{inches(x_s)} {from_where}" + (", square across from where the existing bend starts"
                                                        if abs(x_s - x0) < 1e-9 else ""))
    r.answer["start mark"] = start_words if lay["ref"] else (
        "square across from where the existing bend starts" if abs(x_s - x0) < 1e-9 else
        f"{inches(abs(x_s - x0))} {past} the line square across from where the existing bend starts")
    if segmented:
        r.answer["shot marks"] = (", ".join(inches(v) for _, _, v in lay["rows"][1:-1]) + f" {from_where}, each the "
                                  "middle of its shot")
    if how in ("one shot", "form") or shoe_only:
        r.answer["middle of the bend"] = f"{inches(middle)} {from_where}"
    r.answer["end of bend"] = f"{inches(end)} {from_where}"
    r.answer["new radius"] = f"{inches(r_n)} centerline ({r_n:.3f} in)"
    r.answer["centerline spacing"] = f"{inches(s)} ({s:.3f} in)"
    if back is not None:
        r.answer["back of the 90 lands at"] = f"{inches(back)} {from_where}"
    r.answer["gain"] = inches(gain)
    r.answer["pipes clear"] = lay["clear_words"]
    if lay["shot_marks"]:
        r.warn("Measure every shot mark from the start mark, not mark to mark. A sixteenth lost on every shot adds up "
               "by the last one.")
        r.warn("Do not square the shots across from the existing pipe's shots. On the inside they close up, on the "
               "outside they open out. Each one sits on a line from the bend's center.")
        r.warn("Segment shots spring back. Check the angle every few shots with a level or a protractor, and finish "
               "on the last shot, not past it.")
        r.warn("Each shot mark is the middle of that shot. Put the same point of the bender on every one: its "
               "center-of-bend mark (on most hand benders the rim notch or teardrop; check your bender's "
               "instructions). Not the arrow, which marks where a bend starts on a stub.")
    elif how == "one shot" or shoe_only:
        r.warn("The start mark is where the bend begins, and most benders do not mark that point. "
               + ("For this 90, put your bender's back-of-90 mark (usually the star) on the back-of-90 line, or take "
                  "your bender's own take-up off the back-of-90 figure and use the arrow. "
                  if back is not None else "")
               + "Or put the bender's center-of-bend mark on the middle of the bend. Your shoe must be the "
               f"{inches(r_n)} radius used here.")
    elif how in ("heat", "form"):
        r.warn("Mark the start and the end of the bend on the PVC and lay them on the start and end of the form.")


def _offset(r, lay, flags, *, depth, r_s, one_n, oth_n, pvc_n, fac, ts_n, name_n):
    """An offset matched to an existing offset: the same depth and angle on both pipes, each on its own shoe."""
    angle, side, s, r_e, x0, y_n = lay["angle"], lay["side"], lay["s"], lay["r_e"], lay["x0"], lay["y_n"]
    from_where = lay["from_where"]
    sign = 1.0 if side == "inside" else -1.0
    th = math.radians(angle)
    half_t = math.tan(th / 2)
    if depth < 2 * r_e * (1 - math.cos(th)) - 1e-6:
        raise ValueError(f"{article(inches(depth), cap=True)} offset at {fmt(angle)} degrees cannot have bends of {article(inches(r_e))} radius: "
                         f"two bends that size take {inches(2 * r_e * (1 - math.cos(th)))}. Read back the depth, the "
                         "angle and the radius.")
    csc = tables.offset_multiplier(angle)
    between = depth * csc
    shrink = depth * tables.offset_shrink_per_inch(angle)
    shift = s * half_t
    v1_e = x0 + r_e * half_t
    m1 = v1_e - sign * shift
    m2 = m1 + between
    r.step("Existing first bend's corner", "existing start + existing radius x tan(angle / 2)",
           f"{x0:.3f} + {r_e:.3f} x {half_t:.4f}", f"{v1_e:.3f} in {from_where}")
    r.step("Shift between the two pipes' marks", "centerline spacing x tan(angle / 2)", f"{s:.3f} x {half_t:.4f}",
           f"{shift:.3f} in ({inches(shift)}), the new pipe's marks "
           + ("before" if side == "inside" else "after") + " the existing pipe's")
    r.step("New mark 1", "existing corner - shift (inside of the first bend)" if side == "inside" else
           "existing corner + shift (outside of the first bend)",
           f"{v1_e:.3f} {'-' if side == 'inside' else '+'} {shift:.3f}", f"{m1:.3f} in ({inches(m1)}) {from_where}")
    r.step("Distance between marks, both pipes", "offset depth x 1 / sin(angle)", f"{depth:g} x {csc:.4f}",
           f"{between:.3f} in ({inches(between)})")
    r.step("New mark 2", "mark 1 + distance between marks", f"{m1:.3f} + {between:.3f}",
           f"{m2:.3f} in ({inches(m2)}) {from_where}")
    r.step("Shrink, both pipes", "offset depth x tan(angle / 2)", f"{depth:g} x {half_t:.4f}",
           f"{shrink:.3f} in ({inches(shrink)})")
    if lay["ref"] and m1 < -1e-9:
        raise ValueError(f"Mark 1 would fall {inches(-m1)} behind the end of the new pipe. Measure from a point farther "
                         "back on the new pipe and give that.")

    # ---- the new pipe's own bend radius: given, or the code minimum up to the pack's heavy end
    base = oth_n if pvc_n else one_n
    if r_s is not None:
        lo = hi = r_s
        r.step("New pipe's bend radius", "your shoe (or form), as given", f"{r_s:g}", f"{r_s:g} in")
        if pvc_n and r_s < oth_n - 1e-9:
            r.check(f"New bends at least the minimum radius for {ts_n} inch {name_n}", False,
                    f"{article(inches(r_s), cap=True)} form is under the {inches(oth_n)} heat-bend minimum for {ts_n} inch.")
            flags.append(("fail", "radius under the minimum"))
    else:
        lo, hi = base, round(base * fac, 4)
        r.use_table("bend_shoe_heavy_end_factor")
        r.step("New pipe's bend radius, not given", f"code minimum to the pack's heavy end, minimum x {fac:g}",
               f"{base:g} to {base:g} x {fac:g}", f"{lo:g} in to {hi:g} in")
    lay["r_n"], lay["r_lo"], lay["r_hi"], lay["how"] = (r_s if r_s is not None else lo), lo, hi, "shoe"

    # ---- room for two bends on the new pipe
    cosf = 1 - math.cos(th)
    need_lo, need_hi = 2 * lo * cosf, 2 * hi * cosf
    oname = f"Offset depth room for two {fmt(angle)} degree bends on {ts_n} inch"
    r.step("Smallest offset two bends can make on the new pipe", "2 x radius x (1 - cos angle)",
           f"2 x {lo:g} x {cosf:.4f}" + (f"; 2 x {hi:g} x {cosf:.4f}" if hi != lo else ""),
           f"{need_lo:.3f} in" + (f" to {need_hi:.3f} in" if hi != lo else ""))
    if depth < need_lo - 1e-9:
        r.check(oname, False, f"{article(inches(depth), cap=True)} offset is under the {inches(need_lo)} two bends take on the new "
                "pipe. It cannot be bent at this angle. Use a smaller angle on both pipes.")
        flags.append(("fail", "offset too shallow for the new bends"))
    elif depth < need_hi - 1e-9:
        r.check(oname, True, f"MARGINAL: give new_bend_radius_in, the centerline radius off your bender's shoe. "
                f"{inches(depth)} fits at {inches(lo)} but not at {inches(hi)}.")
        flags.append(("marginal", "shoe radius needed"))
    else:
        r.check(oname, True, f"{inches(depth)} is at least the {inches(need_hi)} two bends take.")

    # ---- clearance through both bends, at each end of the new radius
    lead = _lead(lay)
    big = lead + 2 * (r_e + s) + depth

    def layout(rn, lead_old, lead_new):
        diag_e = between - 2 * r_e * half_t
        old = _trace((x0 - lead_old, 0.0), 0.0, [("line", lead_old), ("arc", r_e, angle), ("line", diag_e),
                                                 ("arc", r_e, -angle), ("line", lead_old)])[0]
        start_n = m1 - rn * half_t
        diag_n = between - 2 * rn * half_t
        x_in = min(x0, start_n) - lead_new      # a big shoe starts the new pipe's first bend before the existing
        new = _trace((x_in, y_n), 0.0, [("line", start_n - x_in), ("arc", rn, angle),
                                        ("line", max(0.0, diag_n)), ("arc", rn, -angle),
                                        ("line", lead_new)])[0]
        return old, new

    r_fit = depth / (2 * cosf)        # the largest radius whose two bends fit in the depth
    top = min(hi, r_fit)
    trial = sorted({rn for rn in (lo, top, min(top, max(lo, r_e))) if rn <= r_fit + 1e-9}) or [lo]
    gaps = []
    for rn in trial:
        o, n_ = layout(rn, big, lead)
        c, _ = _closest(n_, o)
        gaps.append((_touch(c - lay["od_e"] / 2 - lay["od_n"] / 2), rn))
    worst, best = min(gaps), max(gaps)
    cname = "Pipes clear through both bends"
    r.step("Tightest wall to wall gap through both bends", "closest centerlines - existing OD / 2 - new OD / 2, "
           "worked along the whole offset" + (" at each end of the new radius" if lo != hi else ""),
           "; ".join(f"radius {rn:g}: {g:.3f}" for g, rn in sorted(gaps, key=lambda t: t[1])),
           _gap_words(worst[0]))
    if best[0] < 0:
        r.check(cname, False, f"The pipes hit in the bends: the closest they come is {_overlap(-best[0])} into each other "
                "at the best radius. Open the gap and rerun.")
        flags.append(("fail", "pipes hit in the bends"))
        words = "NO, the pipes hit in the bends"
    elif worst[0] < 0:
        r.check(cname, True, f"MARGINAL: give new_bend_radius_in. On {article(inches(worst[1]))} shoe the pipes hit in the "
                f"bends; on {article(inches(best[1]))} shoe they clear by {_clear(best[0])}.")
        flags.append(("marginal", "shoe radius needed"))
        words = "MARGINAL, give the new pipe's shoe radius"
    elif worst[0] >= lay["gap"] - 1 / 32:
        r.check(cname, True, f"The gap holds at {_clear(lay['gap'])} through both bends.")
        if worst[0] == 0:
            words = 'yes, touching: 0" gap all the way through'
        else:
            words = f"yes, {_clear(lay['gap'])} all the way through"
    else:
        r.check(cname, True, f"The gap closes to {_clear(worst[0])} ({worst[0]:.3f} in) at the tightest point in the "
                f"bends, from {_clear(lay['gap'])} on the straights.")
        words = f"yes, {_clear(worst[0])} at the tightest, {_clear(lay['gap'])} on the straights"
    if 0 <= worst[0] < 0.25 - 1e-9:
        r.warn(AIR_BENDS)
    rn_draw = lay["r_n"]
    lay["existing"], lay["new"] = layout(rn_draw, lead, lead)
    lay["clear_words"] = words
    lay["marks"] = (m1, m2)
    lay["depth"] = depth
    lay["rows"] = [("mark 1", m1 - x0, m1), ("mark 2", m2 - x0, m2)]
    lay["headline"] = f"Marks {inches(between)} apart, shifted {inches(shift)} " + (
        "ahead" if side == "inside" else "back")

    head = (f"Marks {inches(m1)} and {inches(m2)} {from_where}: {inches(between)} apart, the same as the existing "
            f"pipe, shifted {inches(shift)} " + ("ahead of" if side == "inside" else "behind") + " it")
    states = [st for st, _ in flags]
    if "fail" in states:
        head = "NO, see the checks. " + head
    elif "marginal" in states:
        head = "MARGINAL, see the checks. " + head
    r.answer["matching offset"] = head
    r.answer["shift between the pipes"] = (f"{inches(shift)} ({shift:.3f} in) = {inches(s)} x tan({_deg(angle / 2)}). "
                                           "The pipe on the inside of the first bend marks first.")
    r.answer["distance between marks"] = inches(between)
    r.answer["shrink"] = inches(shrink)
    r.answer["centerline spacing"] = f"{inches(s)} ({s:.3f} in)"
    r.answer["pipes clear"] = words
    r.warn("At the second bend the sides swap: the pipe on the inside of the first bend is on the outside of the "
           "second. That is why the shift is the same on both marks.")
    r.warn("Each mark is where that bend's corner falls, the same way offset-bend marks an offset. Both marks go on "
           "the bender's arrow, on both pipes, so the shift between the pipes holds.")


def _old_ops(lay, n_e, lead, leg):
    angle, r_e = lay["angle"], lay["r_e"]
    if n_e:
        return _segment_ops(lead, r_e, angle, n_e, leg)
    return [("line", lead), ("arc", r_e, angle), ("line", leg)]


def _lead(lay) -> float:
    return max(4.0, 0.6 * lay["r_e"], 2 * lay["s"])


def _up(x: float) -> str:
    return inches(math.ceil(x * 16 - 1e-9) / 16)


def _down(x: float) -> str:
    return inches(math.floor(x * 16 + 1e-9) / 16)


def _radius_checks(r, flags, *, how, r_n, r_t, r_s, one_n, oth_n, fac, ts_n, name_n, pvc_n):
    cname = f"New bend at least the minimum radius for {ts_n} inch {name_n}"
    bname = "Your bender can make it"
    if how in ("heat", "form"):
        if r_n < oth_n - 1e-9:
            r.check(cname, False, f"{inches(r_n)} is under the {inches(oth_n)} heat-bend minimum for {ts_n} inch.")
            flags.append(("fail", "radius under the minimum"))
        else:
            r.check(cname, True, f"{inches(r_n)} is at least the {inches(oth_n)} heat-bend minimum.")
        return
    if how == "one shot":
        r.check(cname, True, f"One shot on {article(inches(r_n))} shoe, at least the {inches(one_n)} one-shot minimum.")
        return
    # segment
    if r_t < oth_n - 1e-9:
        if r_s is not None:
            r.check(cname, False, f"{inches(r_t)} is under the {inches(oth_n)} segment-bend minimum for {ts_n} inch, and "
                    f"your {inches(r_s)} shoe does not make it in one shot. Run it on the outside, or close the gap.")
            flags.append(("fail", "segment radius under the minimum"))
        else:
            r.check(cname, True, f"MARGINAL: give new_bend_radius_in. {inches(r_t)} is under the {inches(oth_n)} "
                    f"segment-bend minimum for {ts_n} inch. Only a one-shot shoe of that radius makes it.")
            flags.append(("marginal", "only a matching shoe makes it"))
        return
    r.check(cname, True, f"{inches(r_t)} is at least the {inches(oth_n)} segment-bend minimum for {ts_n} inch.")
    if r_s is not None:
        if r_t < r_s - 1e-9:
            r.check(bname, False, f"Segment bends cannot come out tighter than the shoe. {inches(r_t)} is under your "
                    f"{inches(r_s)} shoe. Use a smaller shoe, or run it on the outside.")
            flags.append(("fail", "tighter than the shoe"))
        else:
            r.check(bname, True, f"Segment it on your {inches(r_s)} shoe: {inches(r_t)} is at least the shoe.")
        return
    hi = one_n * fac
    if r_t < hi - 1e-9:
        r.check(bname, True, f"MARGINAL: give new_bend_radius_in. Segment bends cannot come out tighter than the shoe, "
                f"and {article(str(ts_n))} inch shoe runs from {inches(one_n)} to about {inches(hi)}. It works if your shoe is "
                f"{inches(r_t)} or less.")
        flags.append(("marginal", "shoe radius needed"))
        r.use_table("bend_shoe_heavy_end_factor")
    else:
        r.check(bname, True, f"{inches(r_t)} is more than any {ts_n} inch shoe (up to about {inches(hi)}), so any "
                "shoe segments it.")
        r.use_table("bend_shoe_heavy_end_factor")


def _clearance(r, flags, lay, new, olds):
    c = min(_closest(new, old)[0] for old in olds)
    tight = _touch(c - lay["od_e"] / 2 - lay["od_n"] / 2)
    gap = lay["gap"]
    r.step("Tightest wall to wall gap through the bend", "closest centerlines - existing OD / 2 - new OD / 2, worked "
           "along the whole bend" + (", with the existing start at each end of its range" if len(olds) > 1 else ""),
           f"{c:.4f} - {lay['od_e']:g} / 2 - {lay['od_n']:g} / 2",
           _gap_words(tight))
    name = "Pipes clear through the bend"
    if tight < 0:
        r.check(name, False, f"The pipes hit in the bend: {_overlap(-tight)} into each other at the tightest point. "
                + ("A tight shoe on the inside cuts into a big sweep. Bend it concentric instead."
                   if lay["how"] in ("one shot", "form") else "Use more shots, or open the gap."))
        flags.append(("fail", "pipes hit in the bend"))
        lay["clear_words"] = "NO, the pipes hit in the bend"
    elif tight < gap - 1 / 32:
        r.check(name, True, f"The gap closes to {_clear(tight)} ({tight:.3f} in) at the tightest point, from "
                f"{_clear(gap)} on the straights" + (": the corners of the shots." if lay["how"] == "segment" else "."))
        lay["clear_words"] = f"yes, {_clear(tight)} at the tightest, {_clear(gap)} on the straights"
    else:
        r.check(name, True, f"The gap holds at {_clear(gap)} all the way around.")
        if tight == 0:
            lay["clear_words"] = 'yes, touching: 0" gap all the way around'
        else:
            lay["clear_words"] = f"yes, {_clear(gap)} all the way around"
    if 0 <= tight < 0.25 - 1e-9:
        r.warn(AIR_BEND)
    lay["tight"] = tight


# ---------------------------------------------------------------- picture

def _figure(lay, flags) -> str:
    side = lay["side"]
    what = "offset" if lay["offset"] else (f"{fmt(lay['angle'])} degree bend")
    sub = (f"Existing {lay['name_e']}, R {inches(lay['r_e'])}, {what}. New {lay['name_n']} on the {side}, "
           f"{inches(lay['gap'])} gap. Plan view to scale.")
    c = svg.Canvas(900, 560, "Matching bend: the new pipe follows the existing one", sub)
    sp = _Spots(c)
    x = 28.0
    fails = [w for st, w in flags if st == "fail"]
    margs = [w for st, w in flags if st == "marginal"]
    if fails:
        vt = "FAIL  " + ", ".join(fails)
        vw = c.tag(x, 100, vt, svg.RISK_TINT, svg.RISK, svg.RISK, 13, anchor="start")
    elif margs:
        vt = "MARGINAL  " + ", ".join(margs)
        vw = c.tag(x, 100, vt, svg.BG, svg.SECONDARY, svg.INK, 13, anchor="start")
    else:
        vt = "PASS  pipes clear"
        vw = c.tag(x, 100, vt, svg.OK_TINT, svg.OK, svg.OK, 13, anchor="start")
    sp.boxes.append((x, 85, x + vw, 112))
    x += vw + 12
    head = lay["headline"]
    if x + len(head) * 13 * 0.56 + 16 > c.w - 28:
        head = head.split(",")[0]
    if x + len(head) * 13 * 0.56 + 16 <= c.w - 28:
        tw = c.tag(x, 100, head, anchor="start")
        sp.boxes.append((x, 85, x + tw, 112))

    old, new = lay["existing"], lay["new"]
    pts_e = _samples(old)
    pts_n = _samples(new) if new else []
    od_e, od_n = lay["od_e"], lay["od_n"]
    xs = [p[0] for p in pts_e + pts_n]
    ys = [p[1] for p in pts_e + pts_n]
    pad = max(od_e, od_n) / 2 + 0.5
    xmin, xmax, ymin, ymax = min(xs) - pad, max(xs) + pad, min(ys) - pad, max(ys) + pad
    rows = lay.get("rows") or []
    table_w = 230 if rows and len(rows) <= 20 else 0
    bx0, bx1 = 70.0, c.w - 40 - table_w
    by0, by1 = 140.0, 496.0
    k = svg.scale_to_fit(xmax - xmin, ymax - ymin, bx1 - bx0, by1 - by0)
    w_px, h_px = (xmax - xmin) * k, (ymax - ymin) * k
    left = bx0 + max(0.0, (bx1 - bx0 - w_px) / 2)
    top = by0 + max(0.0, (by1 - by0 - h_px) / 2)

    def P(px, py):
        return left + (px - xmin) * k, top + (ymax - py) * k

    if table_w:
        sp.boxes.append((c.w - 28 - table_w, 128, c.w - 28, 150 + 22 * (len(rows) + 1)))
    pe = [P(*q) for q in pts_e]
    c.polyline(pe, svg.INK, od_e * k + 2.4)
    c.polyline(pe, svg.STEEL, od_e * k)
    sp.poly(pe, od_e * k / 2 + 1)
    hit = any(w.startswith("pipes hit") for w in fails)
    color = svg.RISK if (fails and lay.get("how") == "none") or hit else svg.ACCENT
    if pts_n:
        pn = [P(*q) for q in pts_n]
        c.polyline(pn, svg.INK, od_n * k + 2.4)
        c.polyline(pn, color, od_n * k)
        sp.poly(pn, od_n * k / 2 + 1)
        c.polyline(pn, svg.WHITE, 0.9, dash="7 3 2 3")
    c.polyline(pe, svg.WHITE, 0.9, dash="7 3 2 3")

    # the start line, square across both pipes
    x0 = lay["x0"]
    ya, yb = P(x0, max(0.0, lay["y_n"]) + max(od_e, od_n) / 2 + 0.6), P(x0, min(0.0, lay["y_n"]) - max(od_e, od_n) / 2
                                                                         - 0.6)
    c.line(ya[0], ya[1], yb[0], yb[1], svg.INK, 1.4, dash="5 3")
    sp.line(ya[0], ya[1], yb[0], yb[1], 1)
    start_words = "start of bend" if not lay["offset"] else "existing start"
    sp.text([(yb[0], yb[1] + 16), (yb[0] - 6, yb[1] + 30), (ya[0], ya[1] - 8)], start_words, 12, svg.SECONDARY,
            "middle", "600")

    # gap and spacing on the straight before the bend
    lead_x = x0 - _lead(lay)           # at the pipe ends, clear of the pipes
    y_top_e, y_bot_e = od_e / 2, -od_e / 2
    yn = lay["y_n"]
    if lay["side"] == "inside":
        g0, g1 = P(lead_x, y_top_e), P(lead_x, yn - od_n / 2)
    else:
        g0, g1 = P(lead_x, yn + od_n / 2), P(lead_x, y_bot_e)
    _vdim(c, sp, g0[0] - 4, g0[1], g1[1], f"{inches(lay['gap'])} gap", side=-1, off=10, size=11.5)

    # the bend's center and both radii, for a single bend
    if not lay["offset"]:
        cx, cy = x0, lay["r_e"]
        pc = P(cx, cy)
        c.line(pc[0] - 6, pc[1], pc[0] + 6, pc[1], svg.INK, 1.2)
        c.line(pc[0], pc[1] - 6, pc[0], pc[1] + 6, svg.INK, 1.2)
        mid = math.radians(-90 + lay["angle"] / 2)
        labels = []
        for rr, lab in ((lay["r_e"], f"R {inches(lay['r_e'])} existing"),
                        (lay.get("r_n") if lay.get("how") in ("segment", "heat") else None,
                         f"R {inches(lay.get('r_n') or 0)} new")):
            if not rr or rr <= 0:
                continue
            q = P(cx + rr * math.cos(mid), cy + rr * math.sin(mid))
            c.line(pc[0], pc[1], q[0], q[1], svg.SECONDARY, 1, dash="3 3")
            sp.line(pc[0], pc[1], q[0], q[1], 0.5)
            c.circle(q[0], q[1], 2.6, svg.WHITE, svg.INK, 1.2)
            labels.append(lab)
        # the radii read beside the center mark, one under the other
        for i, lab in enumerate(labels):
            sp.text([(pc[0] - 12, pc[1] - 8 + 16 * i), (pc[0] + 12, pc[1] - 22 - 16 * i),
                     (pc[0] - 12, pc[1] - 40 - 16 * i)], lab, 11.5, svg.INK,
                    "end", "600")
        sp.text([(pc[0] - 12, pc[1] - 8 + 16 * len(labels)), (pc[0] + 10, pc[1] + 18)], "center of both bends"
                if len(labels) > 1 else "center", 11, svg.SECONDARY, "end", "400", force=False)

    # marks on the new pipe: shots (numbered), or the two offset marks
    marks = []
    if new and not lay["offset"] and lay.get("shot_marks"):
        per, d, n = lay["per"], lay["d"], lay["shots"]
        hx, hy, h = lay["start"], yn, 0.0
        step0 = lay["r_t"] * math.tan(math.radians(per) / 2)
        hx += step0
        for i in range(n):
            h_mid = h + math.radians(per) / 2
            marks.append((hx, hy, h_mid, str(i + 1)))
            h += math.radians(per)
            hx += d * math.cos(h)
            hy += d * math.sin(h)
    elif new and lay["offset"]:
        th = math.radians(lay["angle"])
        m1, m2 = lay["marks"]
        p1 = (m1, yn)
        p2 = (m1 + (m2 - m1) * math.cos(th), yn + (m2 - m1) * math.sin(th))
        marks += [(p1[0], p1[1], th / 2, "1"), (p2[0], p2[1], th / 2, "2")]
    elif new:
        marks.append((lay["start"], yn, 0.0, "S"))
    half = od_n * k / 2 + 5
    away = -1.0 if side == "inside" else 1.0         # number the marks on the side away from the existing pipe
    for mx_, my_, h, lab in marks:
        px, py = P(mx_, my_)
        nx, ny = -math.sin(h), -math.cos(h)          # across the pipe, in pixels (y flipped)
        c.line(px - nx * half, py - ny * half, px + nx * half, py + ny * half, svg.INK, 2)
        sp.line(px - nx * half, py - ny * half, px + nx * half, py + ny * half, 1)
        tx, ty = px + away * -nx * (half + 9), py + away * -ny * (half + 9)
        sp.text([(tx, ty + 4), (tx + away * -nx * 10, ty + away * -ny * 10 + 4)], lab, 11, svg.INK, "middle", "700",
                gap=2, force=False)

    if lay["offset"]:
        e_end = _end(old)
        lo_p, hi_p = P(e_end[0], 0.0), P(e_end[0], lay["depth"])
        _vdim(c, sp, lo_p[0] + od_e * k / 2 + 4, lo_p[1], hi_p[1], f"offset {inches(lay['depth'])}", side=1, off=14,
              size=11.5)

    # the table, so every mark reads off the picture
    if table_w:
        x0t = c.w - 28 - table_w + 10
        y = 150
        c.text(x0t, y, "mark", 12, svg.SECONDARY, "start", "700")
        c.text(x0t + 62, y, "from start", 12, svg.SECONDARY, "start", "700")
        c.text(x0t + 146, y, "from end" if lay["ref"] else "", 12, svg.SECONDARY, "start", "700")
        c.line(x0t, y + 7, x0t + table_w - 20, y + 7, svg.BORDER, 1)
        step = min(22.0, (480 - y - 10) / len(rows))
        for i, (lab, off, absol) in enumerate(rows):
            yy = y + 24 + i * step
            c.text(x0t, yy, lab, 12, svg.INK, "start", "600")
            c.text(x0t + 62, yy, inches(off), 12.5, svg.ACCENT, "start", "700")
            if lay["ref"]:
                c.text(x0t + 146, yy, inches(absol), 12.5, svg.ACCENT, "start", "700")
    c.caption("Plan view to scale, centerlines dash-dot. Marks to the sixteenth, measured along the new pipe. "
              "Not a stamped layout.")
    return c.render()
