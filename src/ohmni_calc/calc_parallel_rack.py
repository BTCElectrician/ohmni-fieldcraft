"""Parallel rack: the bend mark for every pipe in a rack so the bends nest."""
from __future__ import annotations

import math

from . import chicago, methods, svg, tables
from . import local_codes
from .calc_offset_bend import _Spots, _hdim, _vdim, inch_input
from .core import Result, fmt, inches, need, number_from_text, register, article

# Plausible ranges, inches. Outside one is almost always feet typed as inches or the reverse.
RANGES = {"spacing": (0.5, 48), "first_mark": (0, 240), "offset_depth": (0.25, 120), "inner_radius": (1, 240),
          "pipe_od_in": (0.3, 8), "shoe_radius_in": (1, 60)}

# The minimum radius to the centerline of a conduit bend, inches, by trade size. Two columns of one table.
# The one shot and full shoe column is the same key and the same values another calculator keys: keep them equal.
tables.TABLES.setdefault("bend_radius_one_shot_in", {
    "basis": "rule", "believed_to_match": "Chapter 9 Table 2, one shot and full shoe benders",
    "values": {"1/2": 4.0, "3/4": 4.5, "1": 5.75, "1-1/4": 7.25, "1-1/2": 8.25, "2": 9.5, "2-1/2": 10.5, "3": 13.0,
               "3-1/2": 15.0, "4": 16.0, "5": 24.0, "6": 30.0}})
tables.TABLES.setdefault("bend_radius_other_in", {
    "basis": "rule", "believed_to_match": "Chapter 9 Table 2, other bends (segment bends and every bend not made "
                                          "with a one shot or full shoe bender)",
    "values": {"1/2": 4.0, "3/4": 5.0, "1": 6.0, "1-1/4": 8.0, "1-1/2": 10.0, "2": 12.0, "2-1/2": 15.0, "3": 18.0,
               "3-1/2": 21.0, "4": 24.0, "5": 30.0, "6": 36.0}})

# The shoe's radius, when the user does not give it: the heavy end a hand or one-shot shoe runs to. Same key, entry, and
# value as offset-bend keys, so the two agree whichever loads first.
tables.TABLES.setdefault("bend_shoe_heavy_end_factor", {
    "basis": "product",
    "believed_to_match": "Not a code value: this pack's own line. This pack's own heavy end for a hand or one-shot bender shoe: the centerline radius "
                         "taken as up to this many times the code minimum for the size. Unverified.",
    "values": {"hand or one-shot shoe, times the code minimum": 1.5},
})
SHOE_KEY = "hand or one-shot shoe, times the code minimum"

# This check does not read the IMC diameters that matching-bend keys. IMC runs a little under rigid of the same
# trade size (about 0.970 to 0.994 times rigid in the catalogs). Rigid's diameter is the heavy end; the light end
# is this pack's own figure, 4 percent under rigid, so that no real IMC is smaller.
IMC_LIGHT = 0.96
# Words that mean a coated pipe. A coating makes the pipe fatter than the bare pipe under it.
# With no figure off the maker's sheet, a coated pipe is worked as bare pipe plus this much on the diameter: the
# planning estimate, 1/8 inch a side. The actual coated outside diameter is required for a clearance verdict.
COAT_HEAVY_IN = 0.25

EXAMPLE = {
    "pipes": 6,
    "spacing": 2,
    "angle": 30,
    "first_mark": 20,
    "trade_size": "1/2",
    "conduit_type": "EMT",
}

TALK = [
    "How many pipes in the rack?",
    "Center to center, how far apart are they, in inches?",
    "What angle is the bend, in degrees?",
    "Where is the mark nearest the squared ends on the inside pipe, in inches? From offset-bend, use "
    "parallel_rack_first_mark_in for the unrounded mark 2. The bend made first is farther away.",
    "Is it an offset? If so, how deep, in inches, so I can give you the second marks too.",
    "What size pipe, and EMT, rigid, or IMC? Is it coated? Without the size I cannot check that the pipes clear "
    "each other or that the bends fit.",
    "If it is coated pipe or IMC, what is the outside diameter off the maker's sheet, in inches?",
    "For concentric bends, what radius is the inside pipe, in inches?",
]


def _tape(x: float) -> float:
    """The mark as the tape reads it: rounded to the sixteenth the same way the answer prints it."""
    whole = int(x)
    return whole + round((x - whole) * 16) / 16


def _angle(inputs) -> float:
    """A bend angle in degrees, read the way the user says it: 30, '30 degrees', '30°', '30 deg', '22-1/2 degrees'."""
    raw = inputs.get("angle")
    if raw in (None, ""):
        raise ValueError("Missing input: angle, in degrees. Ask what angle they bend: 10, 22-1/2, 30, 45, 90. Do not "
                         "guess. The marks move with it.")
    if isinstance(raw, str):
        t = raw.strip().lower().replace("°", " ")
        for word in ("degrees", "degree", "degs", "deg"):
            if t.endswith(word):
                t = t[: -len(word)].strip()
                break
        a = number_from_text(t) if t else None
        if a is None:
            raise ValueError(f"Input 'angle' is the bend angle in degrees, written like 30, 22-1/2, or 30 degrees. "
                             f"Got {raw!r}. Ask the user.")
    else:
        a = need(inputs, "angle", float)
    if not 1 <= a <= 90:
        raise ValueError(f"Input 'angle' is {fmt(a, 3)}. It is the bend angle in degrees, from 1 to 90. If that "
                         "number was a length, it went in the wrong place. Ask.")
    return a


def _pipe(raw_type, ts: str, typed_od):
    """What is known about the pipe's outside diameter. Returns (name, light, heavy, steps, ask):
    light is the smallest the pipe can be, heavy the largest, None when nothing bounds it (coated pipe with no
    figure). ask is the one figure that would settle a gap between them."""
    m = methods.resolve(raw_type, "conduit_type")     # the pack's one reader; it asks what is under a coating
    coated = m.coated
    kind = methods.table_kind(m)
    if coated and kind not in ("RMC", "IMC", "EMT"):
        kind = "RMC"
    vals = tables.TABLES["conduit_od_in"]["values"]
    cols = tables.TABLES["conduit_od_in"]["columns"]
    if ts not in vals:
        raise ValueError(f"Pipe size {ts!r} is not one this pack knows. Trade sizes: {', '.join(vals)}. "
                         "Ask the user. Do not guess.")
    col = "EMT" if kind == "EMT" else "RMC"
    od = vals[ts][cols.index(col)]
    if not od:
        raise ValueError(f"{kind} does not come in {ts} inch in this pack's table. Ask the user which pipe it is.")
    od = float(od)
    steps = []
    name = {"RMC": "rigid", "IMC": "IMC", "EMT": "EMT", "PVC40": "PVC schedule 40",
            "PVC80": "PVC schedule 80"}[kind]
    if kind == "IMC":
        bare_light, bare_heavy = round(od * IMC_LIGHT, 4), od
        steps.append(("IMC diameter, no table", "heavy end = rigid's diameter; light end = rigid's x 0.96 (pack figure)",
                      f"{od:g}; {od:g} x {IMC_LIGHT:g}", f"{bare_heavy:.3f} to {bare_light:.3f} in. Rigid's "
                      "diameter was used as the heavy end."))
    else:
        bare_light = bare_heavy = od
    if coated:
        name = "PVC-coated " + name
        if typed_od is None:
            top = round(bare_heavy + COAT_HEAVY_IN, 4)
            steps.append(("Coated pipe diameter, no figure from the maker", "light end = bare pipe; heavy end = bare "
                          f"pipe + {COAT_HEAVY_IN:g} in (pack figure, 1/8 in a side)",
                          f"{bare_light:g}; {bare_heavy:g} + {COAT_HEAVY_IN:g}", f"{bare_light:.3f} to {top:.3f} in"))
            return name, bare_light, top, steps, "the coated pipe's outside diameter off the maker's sheet (pipe_od_in)"
        if typed_od < bare_light:
            raise ValueError(f"pipe_od_in is {fmt(typed_od, 3)} inches, under the {bare_light:g} inch bare pipe under "
                             "the coating. A coated pipe is fatter than bare. Read it back off the maker's sheet and "
                             "check the trade size.")
        if typed_od > bare_heavy + 1.0:
            raise ValueError(f"pipe_od_in is {fmt(typed_od, 3)} inches, over an inch fatter than bare {ts} inch pipe. "
                             "That is a different size. Read it back and check the trade size.")
        steps.append(("Coated pipe diameter, from the maker's sheet", "as given", f"{typed_od:g}",
                      f"{typed_od:.3f} in"))
        return name, typed_od, typed_od, steps, ""
    if typed_od is None:
        ask = "the IMC outside diameter off the maker's sheet (pipe_od_in)" if kind == "IMC" else ""
        return name, bare_light, bare_heavy, steps, ask
    if typed_od < bare_light:
        if kind == "IMC":
            raise ValueError(f"pipe_od_in is {fmt(typed_od, 3)} inches. {ts} inch IMC runs a little under rigid's "
                             f"{od:g}, never under {bare_light:g}. Read it back off the maker's sheet and check the "
                             "trade size.")
        steps.append(("Diameter given, smaller than the table", "the table's figure is kept: a smaller pipe could "
                      "only make a pass easier", f"given {typed_od:g}, table {od:g}", f"{od:.3f} in used"))
        return name, od, od, steps, ""
    if typed_od > bare_heavy + 1.0:
        raise ValueError(f"pipe_od_in is {fmt(typed_od, 3)} inches, over an inch fatter than {ts} inch {name}. That "
                         "is a different size. Read it back and check the trade size.")
    steps.append(("Diameter given", "as given, off the maker's sheet", f"{typed_od:g}", f"{typed_od:.3f} in"))
    return name, typed_od, typed_od, steps, ""


def _seg_dist(a, b, c, d) -> float:
    """Shortest distance between segment ab and segment cd, in the plane."""
    def cross(o, p, q):
        return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])

    d1, d2, d3, d4 = cross(c, d, a), cross(c, d, b), cross(a, b, c), cross(a, b, d)
    if ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)) and 0 not in (d1, d2, d3, d4):
        return 0.0

    def pt(p, s, e):
        vx, vy = e[0] - s[0], e[1] - s[1]
        L2 = vx * vx + vy * vy
        t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((p[0] - s[0]) * vx + (p[1] - s[1]) * vy) / L2))
        return math.hypot(p[0] - s[0] - t * vx, p[1] - s[1] - t * vy)

    return min(pt(a, c, d), pt(b, c, d), pt(c, a, b), pt(d, a, b))


def _closest(spacing, angle, firsts, seconds) -> float:
    """The closest any two neighboring pipe centerlines come, bent on these marks, corners taken sharp.
    On exact marks this is the spacing itself. On rounded marks it can be less, after the bend."""
    th = math.radians(angle)
    d = (math.cos(th), math.sin(th))
    tail = 10.0 * spacing * len(firsts) + 100.0
    lines = []
    for i, m in enumerate(firsts):
        y = -i * spacing
        pts = [(-tail, y), (m, y)]
        if seconds:
            L = seconds[i] - m
            c2 = (m + L * d[0], y + L * d[1])
            pts += [c2, (c2[0] + tail, c2[1])]
        else:
            pts.append((m + tail * d[0], y + tail * d[1]))
        lines.append(pts)
    best = float("inf")
    for i in range(len(lines) - 1):
        a, b = lines[i], lines[i + 1]
        for j in range(len(a) - 1):
            for k in range(len(b) - 1):
                best = min(best, _seg_dist(a[j], a[j + 1], b[k], b[k + 1]))
    return best


def _up(x: float) -> str:
    """A needed dimension on the tape, rounded up: never printed as if it equals what the user has when it is more."""
    return inches(math.ceil(x * 16 - 1e-9) / 16)


def _down(x: float) -> str:
    """A dimension the user clears, on the tape, rounded down: never printed as more than what the user has."""
    return inches(math.floor(x * 16 + 1e-9) / 16)


def _deg(a: float) -> str:
    return "22-1/2" if a == 22.5 else fmt(a)


def _marks(n, spacing, angle, first, depth):
    shift = spacing * math.tan(math.radians(angle) / 2)
    firsts = [first + i * shift for i in range(n)]
    seconds = [m + depth * tables.offset_multiplier(angle) for m in firsts] if depth is not None else []
    return firsts, seconds


@register("parallel-rack", "The bend mark for every pipe in a rack so the bends nest, plus concentric radii.",
          EXAMPLE, TALK)
def parallel_rack(inputs: dict) -> Result:
    n = need(inputs, "pipes", int)
    if not 2 <= n <= 40:
        raise ValueError(f"Input 'pipes' is {n}. It should be 2 to 40 pipes in the rack. One pipe needs no rack math. "
                         "Read it back and ask.")
    spacing = inch_input(inputs, "spacing", *RANGES["spacing"])
    angle = _angle(inputs)
    first = inch_input(inputs, "first_mark", *RANGES["first_mark"])
    raw_type = inputs.get("conduit_type")
    ts = str(inputs.get("trade_size") or "").strip()
    typed_od = inch_input(inputs, "pipe_od_in", *RANGES["pipe_od_in"]) \
        if inputs.get("pipe_od_in") not in (None, "") else None
    depth = inch_input(inputs, "offset_depth", *RANGES["offset_depth"]) \
        if inputs.get("offset_depth") not in (None, "") else None
    inner_r = inch_input(inputs, "inner_radius", *RANGES["inner_radius"]) \
        if inputs.get("inner_radius") not in (None, "") else None
    shoe = inch_input(inputs, "shoe_radius_in", *RANGES["shoe_radius_in"]) \
        if inputs.get("shoe_radius_in") not in (None, "") else None
    if shoe is not None and not ts:
        raise ValueError("shoe_radius_in was given with no trade_size. Give the pipe size and kind with it, so the "
                         "shoe can be checked against the code minimum for that size.")
    pipe = None
    if ts:
        if raw_type in (None, ""):
            raise ValueError("Missing input: conduit_type. Ask EMT, rigid, or IMC, and whether it is coated. Rigid is "
                             "fatter, and the check that the pipes clear each other reads it. Do not guess.")
        ts = tables.norm_trade_size(ts)
        pipe = _pipe(raw_type, ts, typed_od)
        ctype = pipe[0]
    else:
        if typed_od is not None:
            raise ValueError("pipe_od_in was given with no trade_size. Give the trade size and the pipe kind with it, "
                             "so the diameter can be checked against the pipe.")
        ctype = methods.pipe_kind(raw_type, "conduit_type") if raw_type not in (None, "") else ""
    local_codes.uses(method=raw_type, resolved=local_codes.pipe_word(ctype), where="this rack")

    r = Result("parallel-rack", "Parallel rack: marks for every pipe", inputs, {})
    t_half = math.tan(math.radians(angle) / 2)
    shift = spacing * t_half
    r.step("Shift per pipe", "center to center x tan(angle / 2)", f"{spacing:g} x tan({angle / 2:g}) = "
           f"{spacing:g} x {t_half:.4f}", f"{shift:.4f} in ({inches(shift)})")
    marks, second = _marks(n, spacing, angle, first, depth)
    for i, m in enumerate(marks):
        r.step(f"Pipe {i + 1} mark", "first mark + (pipe number - 1) x shift",
               f"{first:g} + {i} x {shift:.4f}", f"{m:.3f} in ({inches(m)})")

    if depth is not None:
        between = depth * tables.offset_multiplier(angle)
        r.step("Distance between marks, same on every pipe", "offset depth x 1 / sin(angle)",
               f"{depth:g} x {tables.offset_multiplier(angle):.3f}", f"{between:.3f} in ({inches(between)})")
        for i, m in enumerate(marks):
            r.step(f"Pipe {i + 1} second mark", "first mark of this pipe + distance between marks",
                   f"{m:.3f} + {between:.3f}", f"{second[i]:.3f} in ({inches(second[i])})")

    # what a quick answer gets wrong
    half = round(shift * 2) / 2 or round(shift * 4) / 4      # a quick answer: nearest half, or quarter if tiny
    err_half = (n - 1) * abs(shift - half)
    six = round(shift * 16) / 16
    err_step = (n - 1) * abs(shift - six)
    r.step(f"Pipe {n} if the shift is rounded to {inches(half)}", "(pipes - 1) x (shift - rounded shift)",
           f"{n - 1} x ({shift:.4f} - {half:g})", f"{err_half:.3f} in off ({inches(err_half)})")
    if err_half >= 1 / 32:
        r.warn(f"Rounding the shift to {inches(half)} as a quick answer would put pipe {n} "
               f"{inches(err_half)} off. Use each pipe's own mark from this list.")
    if err_step >= 1 / 32:
        r.warn(f"Do not step off a rounded shift with the tape. Stepping {inches(six)} {n - 1} times puts pipe {n} "
               f"{inches(err_step)} {'long' if six > shift else 'short'}. Measure every mark from the pipe ends.")

    # concentric bends, if the user gave the inside radius
    conc = []
    if inner_r is not None:
        rad_ang = math.radians(angle)
        for i in range(n):
            rad = inner_r + i * spacing
            arc = rad * rad_ang
            conc.append((rad, arc))
            r.step(f"Concentric: pipe {i + 1} radius and developed length",
                   "radius = inside radius + (pipe number - 1) x spacing; length = radius x angle in radians",
                   f"{inner_r:g} + {i} x {spacing:g} = {rad:g}; {rad:g} x {rad_ang:.4f}",
                   f"radius {inches(rad)}, developed {arc:.3f} in ({inches(arc)})")
        r.warn("Concentric bends all start on one line square across the rack, so every pipe gets the same start "
               "mark and a bigger radius. That takes a segment or hydraulic bender set to each radius. The shifted "
               "marks above are for bending every pipe on the same shoe.")

    # ---- does it clear: judged on the marks as the tape reads them
    clear = None          # None not checked, else "pass", "marginal", "fail"
    clear_ans = "not checked, no pipe size given"
    flags = []            # short words for the picture, one per FAIL or MARGINAL
    if pipe is not None:
        name, light, heavy, psteps, ask = pipe
        r.use_table("conduit_od_in")
        for s in psteps:
            r.step(*s)
        tf = [_tape(m) for m in marks]
        tsec = [_tape(m) for m in second]
        closest = _closest(spacing, angle, tf, tsec)
        r.step("Closest the pipes come, on the marks as the tape reads them",
               "smallest distance between neighboring centerlines, bent on the rounded marks",
               f"marks {', '.join(inches(m) for m in tf)}"
               + (f"; second marks {', '.join(inches(m) for m in tsec)}" if tsec else ""),
               f"{closest:.4f} in (spacing {spacing:g})")
        od_for = heavy
        gap = closest - od_for
        r.step("Air between pipes", "closest centerlines - outside diameter", f"{closest:.4f} - {od_for:.4f}",
               f"{gap:.3f} in ({inches(gap) if gap >= 0 else 'overlap'})")
        cname = f"{ts} inch {name} fits at {inches(spacing)} on center"
        if spacing - light < 0:
            clear = "fail"
            r.check(cname, False, f"The pipes are at least {_up(light)} ({light:.3f} in) across, wider than the "
                                  f"{inches(spacing)} spacing. They hit.")
            clear_ans = f"NO, {ts} inch {name} is at least {_up(light)} across, the pipes hit"
            flags.append(("fail", "pipes hit"))
            r.warn(f"The pipes hit at {inches(spacing)} on center. The marks below are the trig for that spacing, "
                   "but the rack cannot be built on it. Open the spacing or go to a smaller pipe.")
        elif ask and name.startswith("PVC-coated") and gap >= 0:
            clear = "marginal"
            r.check(cname, True, f"MARGINAL: give {ask}. The planning estimate leaves {gap:.3f} in between "
                    "the pipes. The actual coated diameter is needed to confirm clearance.")
            clear_ans = f"MARGINAL, give {ask}; estimated clearance {gap:.3f} in"
            flags.append(("marginal", "coated diameter needed"))
        elif ask and gap < 0:
            clear = "marginal"
            coated = name.startswith("PVC-coated")
            fat = "coated" if coated else "IMC"
            r.check(cname, True, f"MARGINAL: give {ask}. " + ("Bare pipe" if coated else "At the light end, the pipe")
                    + f" ({light:.3f} in) clears at {inches(spacing)}, but "
                    + (f"with a heavy coat ({heavy:.3f} in) the pipes come within {gap:.3f} in of each other. Only the "
                       "maker's sheet says which." if coated else
                       f"at rigid's {heavy:.3f} in they do not, and IMC is a little under rigid by an amount only "
                       "the maker's sheet gives."))
            clear_ans = f"MARGINAL, give {ask}; it clears only if the pipe is under {inches(spacing)} across"
            flags.append(("marginal", f"{fat} diameter needed"))
        elif gap < 0:
            clear = "marginal"
            new = None
            for k in range(1, 97):
                s2 = spacing + k / 16
                f2, sec2 = _marks(n, s2, angle, first, depth)
                if _closest(s2, angle, [_tape(m) for m in f2], [_tape(m) for m in sec2]) - heavy >= 0:
                    new = s2
                    break
            fix = (f"Open the spacing by {inches(new - spacing)}, to {inches(new)} on center, and rerun for the new "
                   "marks." if new else "Open the spacing and rerun.")
            r.check(cname, True, f"MARGINAL: {fix} On the exact marks the pipes clear by {spacing - heavy:.3f} in, "
                    f"but on the marks rounded to the sixteenth they come within {closest:.3f} in after the bend, "
                    f"under the {heavy:.3f} in pipe.")
            clear_ans = f"MARGINAL, clears only before the marks are rounded to the tape. {fix}"
            flags.append(("marginal", "rounded marks pinch"))
        else:
            clear = "pass"
            r.check(cname, True, f"{inches(gap)} of air between pipes, on the marks as rounded"
                    + (f", at the heavy end ({heavy:.3f} in)." if ask else "."))
            clear_ans = f"yes, {inches(gap)} of air"
        if clear == "pass" and gap < 0.5:
            r.warn("Under 1/2 inch of air. Couplings and straps are wider than the pipe. Check that they clear.")
    else:
        r.warn("No pipe size given, so I did NOT check that the pipes clear each other. The picture draws them as "
               "thin lines. Give me the size and EMT, rigid, or IMC and I will check it.")

    # ---- can the bends be made: the minimum radius for the size
    radius_ans = None
    if depth is not None or inner_r is not None:
        one = tables.TABLES["bend_radius_one_shot_in"]["values"]
        other = tables.TABLES["bend_radius_other_in"]["values"]
        cosf = 1 - math.cos(math.radians(angle))
        if not ts:
            fac = float(tables.TABLES["bend_shoe_heavy_end_factor"]["values"][SHOE_KEY])
            worst_one, worst_other = max(max(one.values()) * fac, max(other.values())), max(other.values())
            short = []
            if depth is not None and depth < 2 * worst_one * cosf:
                short.append("offset depth")
            if inner_r is not None and inner_r < worst_other:
                short.append("concentric radii")
            if short:
                r.check("Bends fit the minimum radius", True, "MARGINAL: give the pipe size. The minimum bend radius "
                        f"goes with the size, so the {' and '.join(short)} could not be checked.")
                radius_ans = "MARGINAL, give the pipe size so the bend radius can be checked"
                flags.append(("marginal", "bend radius not checked"))
        else:
            r_one = one.get(ts)
            r_oth = other.get(ts)
            pvc = ctype.startswith("PVC schedule")
            factor = float(tables.TABLES["bend_shoe_heavy_end_factor"]["values"][SHOE_KEY])
            if pvc and shoe is not None:
                raise ValueError("shoe_radius_in was given for PVC. PVC is bent with heat, not on a shoe, so the "
                                 "code's other-bends minimum governs. Leave the shoe radius off.")
            if shoe is not None and r_one and shoe < r_one - 1e-9:
                raise ValueError(f"A shoe radius of {inches(shoe)} is under the {inches(r_one)} the code table gives as "
                                 f"the smallest for {ts} inch pipe, so it is likely misread. It is the centerline "
                                 "radius off the bender or its chart. Read it back and ask.")
            if r_one:
                r.use_table("bend_radius_one_shot_in")
                if pvc:
                    r.use_table("bend_radius_other_in")
                    r.step("Bend radius, PVC heat bend", "the other-bends minimum for the size (no shoe on PVC)",
                           f"{ts} inch", f"{r_oth:g} in")
                    r_lo = r_hi = r_oth
                    how = f"the {inches(r_oth)} heat-bend minimum"
                elif shoe is not None:
                    r.step("Bend radius, your shoe", "centerline radius off your bender", f"{shoe:g}", f"{shoe:g} in")
                    r_lo = r_hi = shoe
                    how = f"your shoe's {inches(shoe)} radius"
                else:
                    r_lo, r_hi = r_one, round(r_one * factor, 4)
                    r.use_table("bend_shoe_heavy_end_factor")
                    r.step("Bend radius, shoe not given", "code minimum to the pack's heavy end, code minimum x "
                           f"{factor:g}", f"{r_one:g} to {r_one:g} x {factor:g}", f"{r_lo:g} in to {r_hi:g} in")
                    how = f"the {inches(r_one)} code minimum"
            if depth is not None and r_one:
                need_lo, need_hi = 2 * r_lo * cosf, 2 * r_hi * cosf
                r.step("Smallest offset two bends can make at this angle", "2 x bend radius x (1 - cos angle)",
                       f"2 x {r_lo:g} x {cosf:.4f}" + (f"; 2 x {r_hi:g} x {cosf:.4f}" if r_hi != r_lo else ""),
                       f"{need_lo:.3f} in ({_up(need_lo)})" + (f" to {need_hi:.3f} in ({_up(need_hi)})"
                                                                   if r_hi != r_lo else ""))
                oname = f"Offset depth room for two {fmt(angle)} degree bends on {ts} inch"
                if depth < need_lo:
                    deeper = None
                    for a in (45, 30, 22.5, 15, 10):
                        if a < angle and depth >= 2 * r_hi * (1 - math.cos(math.radians(a))):
                            deeper = a
                            break
                    tip = (f" Go to {_deg(deeper)} degrees, or make the offset deeper." if deeper else
                           " Make the offset deeper or use a smaller angle.")
                    r.check(oname, False, f"{article(inches(depth), cap=True)} offset is under the {_up(need_lo)} two "
                                          f"{fmt(angle)} degree bends take at {how}. It cannot be bent.{tip}")
                    flags.append(("fail", "offset too shallow for the bends"))
                    radius_ans = f"NO, {article(inches(depth))} offset is under the {_up(need_lo)} two bends take"
                elif depth < need_hi:
                    r.check(oname, True, f"MARGINAL: give shoe_radius_in, the centerline radius off your bender's "
                                         f"shoe or its chart. {inches(depth)} fits at the {inches(r_lo)} code minimum "
                                         f"(needs {_down(need_lo)}) but not at {article(inches(r_hi))} shoe (needs "
                                         f"{_up(need_hi)}). The offset fits if 2 x shoe radius x "
                                         f"(1 - cos {fmt(angle)}) is {inches(depth)} or less.")
                    flags.append(("marginal", "shoe radius needed"))
                    radius_ans = (f"MARGINAL, give the shoe's radius: {article(inches(depth))} offset needs a shoe of "
                                  f"{depth / (2 * cosf):.2f} in or less")
                else:
                    r.check(oname, True, f"{inches(depth)} is at least the {_down(need_hi)} two bends take at "
                            + (how if r_hi == r_lo else f"{article(inches(r_hi))} shoe, the pack's heavy end") + ".")
            if inner_r is not None and r_one:
                r.use_table("bend_radius_other_in")
                low = r_oth if pvc else r_one
                under = [i + 1 for i, (rad, _) in enumerate(conc) if rad < low - 1e-9]
                tight = [] if pvc else [i + 1 for i, (rad, _) in enumerate(conc)
                                        if r_one <= rad < r_oth and not (shoe is not None and abs(rad - shoe) < 1 / 32)]
                r.step("Minimum radius to the centerline for this size",
                       "other bends (heat bent PVC)" if pvc else "one shot or full shoe; other bends",
                       f"{ts} inch", f"{inches(r_oth)}" if pvc else f"{inches(r_one)}; {inches(r_oth)}")
                cname = f"Concentric radii at least the minimum for {ts} inch"
                pl = lambda ps: ("pipe " + str(ps[0])) if len(ps) == 1 else \
                    "pipes " + ", ".join(str(p) for p in ps[:-1]) + " and " + str(ps[-1])
                if under:
                    r.check(cname, False, f"{pl(under)} would bend under {inches(low)}, the least radius "
                            + ("a heat bend may make" if pvc else "any bender may make")
                            + f" on {ts} inch. Start the inside pipe at {inches(low)} or more.")
                    flags.append(("fail", "radius under minimum"))
                    radius_ans = (f"NO, {pl(under)} under the {inches(low)} minimum radius; start the inside pipe "
                                  f"at {inches(low)} or more")
                elif tight:
                    r.check(cname, True, f"MARGINAL: bend {pl(tight)} on a one shot or full shoe bender with a shoe "
                                         f"of that radius, or start the inside pipe at {inches(r_oth)}. Segment "
                                         f"bends need at least {inches(r_oth)} on {ts} inch.")
                    flags.append(("marginal", "radius fits a full shoe only"))
                    radius_ans = (f"MARGINAL, {pl(tight)} under {inches(r_oth)}: only a one shot or full shoe of "
                                  "that radius makes it")
                else:
                    r.check(cname, True, f"Every radius is at least {inches(low if pvc else r_oth)}"
                            + (" or on your shoe" if shoe is not None and not pvc else "")
                            + f", the minimum for {'heat' if pvc else 'segment'} bends on {ts} inch.")
                    radius_ans = "yes, every radius is at least the minimum"
    r.warn("Pipe 1 is the inside pipe, on the side the bend turns toward. Number from there. Start from the "
           "wrong side and every mark runs backwards.")
    r.warn("Every mark is measured from where the pipe ends line up. Square them on a line or a strut first.")
    r.answer = {"shift per pipe": f"{inches(shift)} ({shift:.3f} in)",
                "marks": ", ".join(inches(m) for m in marks),
                f"pipe {n} mark": inches(marks[-1]),
                "pipes clear each other": clear_ans}
    if second:
        r.answer["second marks"] = ", ".join(inches(m) for m in second)
        r.answer["mark order"] = ("From the squared ends, marks are near and second marks are far. "
                                  "For an offset, bend the far mark first. Check both against the inside pipe. "
                                  "If either differs, recheck the unrounded near mark from offset-bend.")
    if conc:
        r.answer["concentric radii"] = ", ".join(inches(c[0]) for c in conc)
    if radius_ans:
        r.answer["bends fit the minimum radius"] = radius_ans
    r.answer["rounded-shift error on pipe " + str(n)] = inches(err_half)
    # City of Chicago: PVC is limited to the uses 352.10 as amended lists (14E-3-352). The rack's marks, clearance,
    # and bend radius do not change (Chapter 9 Table 2 adopted without change), and the verdict does not either.
    is_pvc = ctype.startswith("PVC schedule") or ctype in ("PVC40", "PVC80")
    if chicago.on() and is_pvc:
        kind, status, said = chicago.method("PVC")
        r.use_table("chicago_wiring_methods")
        r.warn(f"In the City of Chicago, PVC is {said}. This calculator cannot see where the rack runs, so check "
               "the location against that list.")
        r.answer["Chicago, PVC"] = said
    r.answer["not checked"] = ("every pipe in the rack is taken as the same size and kind; couplings, straps, and "
                               "strut against the spacing; the bender's own shoe radius; field tolerance on the bends")
    od_draw = None if pipe is None else pipe[2]
    r.figure_svg = _figure(n, spacing, angle, marks, second, depth, shift, od_draw, ts, ctype, clear, flags)
    return r


def _figure(n, spacing, angle, marks, second, depth, shift, od, ts, ctype, clear, flags) -> str:
    pipe = f"{ts} inch {ctype}" if ts else "no pipe size, clearance NOT checked"
    if clear == "fail":
        pipe += ", PIPES HIT"
    sub = (f"{n} pipes, {inches(spacing)} on center, {angle:g} degree bend, {pipe}. "
           f"Plan view. Pipe 1 is the inside pipe.")
    od = od if od is not None else 0.0
    c = svg.Canvas(900, 560, "Parallel rack: marks for every pipe", sub)
    sp = _Spots(c)
    # the verdict first: every FAIL and MARGINAL the worksheet has, green only for a clean pass
    x = 28.0
    fails = [w for st, w in flags if st == "fail"]
    margs = [w for st, w in flags if st == "marginal"]
    vt = None
    if fails:
        vt = "FAIL  " + ", ".join(fails) + ("; MARGINAL  " + ", ".join(margs) if margs else "")
        vw = c.tag(x, 100, vt, svg.RISK_TINT, svg.RISK, svg.RISK, 13, anchor="start")
    elif margs:
        vt = "MARGINAL  " + ", ".join(margs)
        vw = c.tag(x, 100, vt, svg.BG, svg.SECONDARY, svg.INK, 13, anchor="start")
    elif clear == "pass":
        vt = "PASS  pipes clear"
        vw = c.tag(x, 100, vt, svg.OK_TINT, svg.OK, svg.OK, 13, anchor="start")
    if vt:
        sp.boxes.append((x, 85, x + vw, 112))
        x += vw + 12
    head = f'Shift {inches(shift)} per pipe ({shift:.3f}"). Marks {inches(marks[0])} to {inches(marks[-1])}'
    if x + len(head) * 13 * 0.56 + 16 > c.w - 28:
        head = f'Shift {inches(shift)} per pipe ({shift:.3f}")'
    tw = c.tag(x, 100, head, anchor="start")
    sp.boxes.append((x, 85, x + tw, 112))

    th = math.radians(angle)
    dvec = (math.cos(th), math.sin(th))
    after = max(6.0, 0.35 * marks[0], 2.5 * spacing)
    between = depth / math.sin(th) if depth else 0.0
    tail = max(5.0, 0.25 * marks[0])
    # real coordinates: x along the run from the line where the pipe ends square, y toward the inside of the bend
    paths = []
    c1 = (marks[0], 0.0)
    if depth:
        x_cut = marks[-1] + between * dvec[0] + tail
    else:
        e1 = (c1[0] + after * dvec[0], c1[1] + after * dvec[1])
    for i, m in enumerate(marks):
        y = -i * spacing
        pts = [(0.0, y), (m, y)]
        if depth:
            p2 = (m + between * dvec[0], y + between * dvec[1])
            pts += [p2, (x_cut, p2[1])]
        else:
            t = (e1[0] - m) * dvec[0] + (e1[1] - y) * dvec[1]
            pts.append((m + t * dvec[0], y + t * dvec[1]))
        paths.append(pts)
    xs = [p[0] for ps in paths for p in ps]
    ys = [p[1] for ps in paths for p in ps]
    xmin, xmax = min(xs), max(xs)
    ymin, ymax = min(ys) - od / 2, max(ys) + od / 2

    table_w = 190 if n <= 14 else 0
    bx0, bx1 = 100.0, c.w - 40 - table_w
    by0, by1 = 160.0, 466.0
    k = svg.scale_to_fit(xmax - xmin, ymax - ymin, bx1 - bx0, by1 - by0)
    draw_h = (ymax - ymin) * k
    top = by0 + max(0.0, (by1 - by0 - draw_h) / 2)

    def P(x, y):
        return bx0 + (x - xmin) * k, top + (ymax - y) * k

    odpx = max(3.0, od * k)
    if table_w:
        sp.boxes.append((c.w - 28 - table_w + 12, 136, c.w - 28, 150 + 24 + n * min(22.0, (470 - 170) / n)))
    # the line the pipe ends square on
    sx, sy_top = P(0, od / 2 + 0.8)
    _, sy_bot = P(0, -(n - 1) * spacing - od / 2 - 0.8)
    c.line(sx, sy_top, sx, sy_bot, svg.INK, 1.5, dash="6 4")
    sp.line(sx, sy_top, sx, sy_bot, 1)
    # the line the marks fall on
    ca = P(*c1)
    cb = P(marks[-1], -(n - 1) * spacing)
    ux, uy = cb[0] - ca[0], cb[1] - ca[1]
    ln = math.hypot(ux, uy) or 1.0
    ux, uy = ux / ln, uy / ln
    la, lb = (ca[0] - ux * 18, ca[1] - uy * 18), (cb[0] + ux * 26, cb[1] + uy * 26)
    c.line(la[0], la[1], lb[0], lb[1], svg.MUTED, 1.2, dash="4 4")
    sp.line(la[0], la[1], lb[0], lb[1], 1)
    if depth:
        cc = P(*paths[0][2])
        cd = P(*paths[-1][2])
        c.line(cc[0], cc[1], cd[0], cd[1], svg.MUTED, 1.2, dash="4 4")
        sp.line(cc[0], cc[1], cd[0], cd[1], 1)
    # pipes
    for i, pts in enumerate(paths):
        pp = [P(*q) for q in pts]
        c.polyline(pp, svg.INK, odpx + 2.4)
        c.polyline(pp, svg.ACCENT, odpx)
        sp.poly(pp, odpx / 2 + 1)
    # ticks at every bend
    hm = th / 2
    tx, ty = -math.sin(hm), -math.cos(hm)
    half = odpx / 2 + 5
    corners = [(i, paths[i][1]) for i in range(n)] + ([(i, paths[i][2]) for i in range(n)] if depth else [])
    for _, q in corners:
        px, py = P(*q)
        c.line(px - tx * half, py - ty * half, px + tx * half, py + ty * half, svg.INK, 2)
        sp.line(px - tx * half, py - ty * half, px + tx * half, py + ty * half, 1)
    # pipe numbers at the square line
    for i in range(n):
        px, py = P(0, -i * spacing)
        sp.text([(px - 10, py + 4), (px - 10, py + 2)], str(i + 1), 12, svg.INK, "end", "700", gap=3)
    # center to center between pipes 1 and 2
    p1y = P(0, 0)[1]
    p2y = P(0, -spacing)[1]
    _vdim(c, sp, sx - 22, p2y, p1y, f"{inches(spacing)} c-c", side=-1, off=14, size=12)
    # first mark from the square line, above pipe 1
    y_dim = sy_top - 18
    datum = "near" if depth else "first"
    _hdim(c, sp, sx, ca[0], sy_top, ca[1] - odpx / 2 - 2, y_dim, f"{datum} mark {inches(marks[0])}", above=True,
          size=12)
    # each pipe's mark, in the gap above it, just short of its bend
    placed_all = True
    for i, m in enumerate(marks):
        px, py = P(m, -i * spacing)
        lab = inches(m)
        if i == 0:
            continue
        sx_px = shift * k
        yb = py - odpx / 2 - 7
        ok = sp.text([(px - 8, yb), (px - sx_px - 10, yb), (px - 2 * sx_px - 12, yb), (px - 3 * sx_px - 14, yb)],
                     lab, 11.5, svg.INK, "end", "600", gap=4, force=False)
        placed_all = placed_all and ok
    if depth:
        for i, m in enumerate(second):
            px, py = P(*paths[i][2])
            yb = py - odpx / 2 - 7
            sp.text([(px + 8, yb), (px + shift * k + 10, yb), (px + 2 * shift * k + 12, yb)], inches(m), 11.5,
                    svg.INK, "start", "600", gap=4, force=False)
        # offset depth on pipe 1, at the far end
        e_lo = P(paths[0][1][0], 0)
        e_hi = P(*paths[0][3])
        c.line(e_lo[0] + 6, e_lo[1], e_hi[0], e_lo[1], svg.MUTED, 1, dash="5 4")
        sp.line(e_lo[0] + 6, e_lo[1], e_hi[0], e_lo[1], 0.5)
        _vdim(c, sp, e_hi[0] + 6, e_lo[1], e_hi[1], f"offset {inches(depth)}", side=1, off=12, size=12)
    # the angle, at the last pipe
    qx, qy = P(*paths[-1][1])
    rr = 34
    arc = [(qx + rr * math.cos(-a), qy + rr * math.sin(-a)) for a in [th * j / 12 for j in range(13)]]
    c.line(qx, qy, qx + rr + 10, qy, svg.MUTED, 1, dash="3 3")
    c.polyline(arc, svg.SECONDARY, 1.2)
    sp.poly(arc, 0.6)
    sp.line(qx, qy, qx + rr + 10, qy, 0.5)
    sp.text([(qx + rr + 14, qy + 4), (qx + rr + 6, qy + 20), (qx + rr * 0.6, qy + 22)], f"{angle:g} deg", 12,
            svg.SECONDARY, "start", "600", gap=6)
    # labels for the two dashed lines
    sp.text([(sx, sy_bot + 16), (sx + 4, sy_bot + 16)], "pipe ends square here", 12, svg.SECONDARY, "start", "600",
            gap=6)
    sp.text([(lb[0] + 6, lb[1] + 12), (lb[0] - 4, lb[1] + 16), (lb[0] + 10, lb[1] + 2)], "marks fall on this line",
            12, svg.SECONDARY, "start", "600", gap=6)
    # the list, so every mark can be read off the picture
    if table_w:
        x0 = c.w - 28 - table_w + 16
        y = 150
        c.text(x0, y, "pipe", 12, svg.SECONDARY, "start", "700")
        c.text(x0 + 52, y, "mark" if not depth else "near", 12, svg.SECONDARY, "start", "700")
        if depth:
            c.text(x0 + 118, y, "far", 12, svg.SECONDARY, "start", "700")
        c.line(x0, y + 7, x0 + table_w - 20, y + 7, svg.BORDER, 1)
        step = min(22.0, (470 - y - 20) / n)
        for i, m in enumerate(marks):
            yy = y + 24 + i * step
            c.text(x0 + 10, yy, str(i + 1), 12, svg.INK, "start", "700")
            c.text(x0 + 52, yy, inches(m), 12.5, svg.ACCENT, "start", "700")
            if depth:
                c.text(x0 + 118, yy, inches(second[i]), 12.5, svg.ACCENT, "start", "700")
    c.caption("Plan view to scale. Every mark measured from the line where the pipe ends square, to the sixteenth."
              if placed_all else
              "Plan view to scale. Pipes too close to label at the bends, so read each mark from the list.")
    return c.render()
