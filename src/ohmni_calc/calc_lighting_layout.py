"""Lighting layout: how many fixtures a room needs, laid out in rows and columns, and the light it delivers."""
from __future__ import annotations

import math

from . import svg, tables
from .calc_offset_bend import _Spots, _hdim, _vdim
from .core import Result, feet_inches, fmt, need, register

# This pack's own warning line for a light loss factor. Not from a code or a standard, and not checked against one.
tables.TABLES.setdefault("lighting_llf_bounds", {
    "basis": "product",
    "believed_to_match": "Not a code value: this pack's own line. This pack's own figure: a typed maintained light loss factor (the fixture maker's lumen "
                         "maintenance times the dirt and cleaning allowance) over 0.90 is high and draws a warning. "
                         "Not from a code or a standard. The calculator assumes no light loss factor: it is asked for.",
    "values": {"high for a maintained figure": 0.9},
})
LLF_MISSING = ("Missing input: llf. Ask the user for the light loss factor. It is the fixture maker's lumen maintenance "
               "figure (the share of light left at the hours the lights will run, off the LED data or the lamp sheet) "
               "times the dirt and cleaning allowance for this room. As guidance only: a clean office on LED is "
               "often near 0.8, and a dirty shop runs far lower. Do not guess it; it is a design input like the CU, "
               "and the designer's schedule or the fixture sheet gives it.")
# Where no spacing criterion is given, the grid is laid out at this many mounting heights. It shapes the layout
# only. The spacing check never passes on it: without the sheet's figure the check is MARGINAL.
LAYOUT_GUIDE_SC = 1.5

EXAMPLE = {
    "length_ft": 30,
    "width_ft": 20,
    "mounting_height_ft": 8.5,
    "target_fc": 40,
    "lumens": 4000,
    "cu": 0.65,
    "llf": 0.8,
    "spacing_criterion": 1.5,
    "fixture_length_ft": 4,
    "fixture_width_ft": 2,
}

TALK = [
    "How long and how wide is the room, in feet?",
    "How high are the fixtures above the work surface, in feet? From the desk top up, not from the floor. If you "
    "only know the ceiling, take the desk height off it and give me what is left.",
    "How many foot-candles do you need, or what kind of room is it?",
    "How many lumens does one fixture put out?",
    "What is the coefficient of utilization off the fixture's photometric sheet, as a decimal like 0.62? If you do "
    "not have it yet, I will run the room first and give you the room cavity ratio to look it up.",
    "What light loss factor goes with this fixture? That is the maker's lumen maintenance figure times the dirt "
    "and cleaning allowance for this room. The designer's schedule or the fixture sheet gives it.",
    "What spacing criterion is on the photometric sheet? If it gives two, one along the fixture and one across it, "
    "give me both.",
    "What size is the fixture, in feet, and do the long sides run along the room or across it?",
]

CU_MISSING = ("No CU given yet. Read it off the fixture's photometric sheet, in the CU table, at this room cavity "
              "ratio and the ceiling and wall reflectances, then run it again with cu. Do not guess it and do not "
              "leave it out. The quick formula without CU comes out short by about the share of light the room "
              "eats: with a CU of 0.6 that is about 40 percent short.")

# Plausible ranges. Outside one is almost always inches typed as feet, so the refusal says so.
RANGES = {"length_ft": (2, 1000), "width_ft": (2, 1000), "mounting_height_ft": (1, 60), "lumens": (50, 200000),
          "target_fc": (0.5, 1000), "llf": (0.3, 1.0), "spacing_criterion": (0.5, 3.0),
          "spacing_criterion_along": (0.5, 3.0), "spacing_criterion_across": (0.5, 3.0),
          "fixture_length_ft": (0.1, 16), "fixture_width_ft": (0.1, 16)}
MAX_FIXTURES = 2000     # more than this in one room is a slip in the inputs, not a layout
CU_RANGE = (0.1, 1.2)   # over 1.0 is real on some sheets at a low room cavity ratio
ALONG = ("along", "with", "lengthwise", "long way", "along the room", "along the length", "along the room length",
         "along the room's length", "room length", "length", "with the length", "with the room length")
ACROSS = ("across", "crosswise", "short way", "across the room", "along the width", "along the room width",
          "along the room's width", "room width", "width", "across the width", "across the room width")


def _num(inputs: dict, key: str, default=None) -> float:
    lo, hi = RANGES[key]
    v = need(inputs, key, float, default)
    if v is None:
        return v
    if v <= 0:
        raise ValueError(f"Input '{key}' should be more than zero.")
    if not lo <= v <= hi:
        if key.endswith("_ft"):
            slip = (" These are feet. If the user gave inches, pass the number with its unit, like '102 in', and it "
                    "reads as feet.")
        elif key == "llf":
            slip = (" A light loss factor is a decimal at or under 1.0, like 0.8: the maker's lumen maintenance "
                    "times the dirt allowance. If the user said 80, that is 0.8. Read it back and ask.")
        else:
            slip = " Read it back and ask."
        raise ValueError(f"Input '{key}' is {fmt(v, 3)}, outside {fmt(lo, 3)} to {fmt(hi, 3)}.{slip}")
    return v


def _arrange(n: int, length: float, width: float, lim_l, lim_w, f_along: float = 0.0, f_across: float = 0.0):
    """The grid (rows x columns, every row the same) to hang. lim_l and lim_w are (limit, from the sheet) for
    the spacing along the room's length and across its width. In order: a grid the fixtures fit on without
    overlapping; then one inside the sheet's spacing limits; then one inside the layout guide where the sheet gave
    none; then the fewest fixtures at or over n; then the most even spacing; then fewer rows. f_along and
    f_across are the fixture's size along the room's length and across it."""
    def need_count(span, lim):
        return max(1, math.ceil(span / lim - 1e-9))
    c_sheet = need_count(length, lim_l[0]) if lim_l[1] else 1
    r_sheet = need_count(width, lim_w[0]) if lim_w[1] else 1
    c_all, r_all = need_count(length, lim_l[0]), need_count(width, lim_w[0])
    best = None
    for rows in range(1, max(n, r_all, r_sheet) + 1):
        for c_min in {1, c_sheet, c_all}:
            cols = max(c_min, math.ceil(n / rows))
            total = rows * cols
            s_l, s_w = length / cols, width / rows
            fits = s_l >= f_along - 1e-9 and s_w >= f_across - 1e-9
            sheet_ok = (not lim_l[1] or s_l <= lim_l[0] + 1e-9) and (not lim_w[1] or s_w <= lim_w[0] + 1e-9)
            guide_ok = s_l <= lim_l[0] + 1e-9 and s_w <= lim_w[0] + 1e-9
            ratio = max(s_l, s_w) / min(s_l, s_w)
            key = (not fits, not sheet_ok, not guide_ok, total, round(ratio, 6), rows)
            if best is None or key < best[0]:
                best = (key, rows, cols)
    return best[1], best[2]


@register("lighting-layout", "How many fixtures a room needs, the grid, the spacing, and the foot-candles delivered.",
          EXAMPLE, TALK)
def lighting_layout(inputs: dict) -> Result:
    length = _num(inputs, "length_ft")
    width = _num(inputs, "width_ft")
    mh = _num(inputs, "mounting_height_ft")
    r = Result("lighting-layout", "Lighting layout", inputs, {})
    cu_missing = inputs.get("cu") in (None, "")
    lumens = _num(inputs, "lumens") if not cu_missing or inputs.get("lumens") not in (None, "") else None
    if cu_missing:
        cu = None
    else:
        raw_cu = inputs["cu"]
        as_percent = isinstance(raw_cu, str) and raw_cu.strip().endswith("%")
        if as_percent:
            pct = need({"cu": raw_cu.strip()[:-1].strip()}, "cu", float)
            cu = pct / 100.0
        else:
            cu = need(inputs, "cu", float)
        if not CU_RANGE[0] <= cu <= CU_RANGE[1]:
            raise ValueError(f"Input 'cu' is {raw_cu!r}. CU is a decimal from 0.1 to 1.2, like 0.62, read off the "
                             "fixture's photometric sheet. If the sheet prints it as a whole number like 62, pass it "
                             "with a percent sign, '62%', and it reads as 0.62. Ask the user to read it again.")
        if as_percent:
            r.step("CU given as a percent", "CU = percent / 100", f"{fmt(pct)} / 100", f"{cu:g}")
        if cu > 1.0 + 1e-9:
            r.warn(f"CU {cu:g} is over 1.0. Some sheets print that at a low room cavity ratio, so it runs. Check it "
                   "was read at this room cavity ratio and your ceiling, wall, and floor reflectances.")
    from_table = False
    if inputs.get("target_fc") in (None, "") and inputs.get("space_type"):
        space = " ".join(str(inputs["space_type"]).strip().lower().split())
        try:
            target = float(tables.lookup("lighting_target_fc", space))
        except ValueError:
            known = ", ".join(tables.TABLES["lighting_target_fc"]["values"])
            raise ValueError(f"No target for '{space}' in the table. It knows: {known}. Ask the user for the "
                             "foot-candles the user needs, or which of those the room is.")
        from_table = True
        r.use_table("lighting_target_fc")
        r.warn(f"Target {fmt(target)} fc for a {space} is this pack's guidance figure, typical of IES practice and "
               "not checked against a printed standard. It is not code: the NEC sets no foot-candle figure, and 110.26(D) asks "
               "only for illumination at the working space around electrical equipment, with no number. The "
               "lighting designer, the owner's standard, and the energy code govern. Use theirs if you have it.")
    elif not cu_missing or inputs.get("target_fc") not in (None, ""):
        target = _num(inputs, "target_fc")
        if inputs.get("space_type") not in (None, ""):
            r.step("Target", "the foot-candles you gave", f"{fmt(target)} fc",
                   f"used; the guidance figure for '{' '.join(str(inputs['space_type']).lower().split())}' was not")
    else:
        target = None
    llf_given = inputs.get("llf") not in (None, "")
    if not llf_given and not cu_missing:
        raise ValueError(LLF_MISSING)
    llf = _num(inputs, "llf") if llf_given else None
    bounds = tables.TABLES["lighting_llf_bounds"]["values"]
    if llf is not None and llf > bounds["high for a maintained figure"] + 1e-9:
        r.use_table("lighting_llf_bounds")
        r.warn(f"A light loss factor of {llf:g} is high for a maintained figure. Make sure it is the maker's lumen "
               "maintenance at the hours you plan to run, times the dirt and cleaning allowance, and not the "
               "initial output.")
    sc_one = _num(inputs, "spacing_criterion") if inputs.get("spacing_criterion") not in (None, "") else None
    sc_al = (_num(inputs, "spacing_criterion_along")
             if inputs.get("spacing_criterion_along") not in (None, "") else None)
    sc_ac = (_num(inputs, "spacing_criterion_across")
             if inputs.get("spacing_criterion_across") not in (None, "") else None)
    if sc_one is not None and (sc_al is not None or sc_ac is not None):
        raise ValueError("Give one spacing criterion (spacing_criterion, used both ways) or the sheet's two "
                         "(spacing_criterion_along and spacing_criterion_across), not both. Ask which the sheet "
                         "prints.")
    if sc_one is not None:
        sc_al = sc_ac = sc_one
    if any(inputs.get(k) not in (None, "") and need(inputs, k, float) == 0
           for k in ("fixture_length_ft", "fixture_width_ft")):
        raise ValueError("A fixture needs a real size for the picture and the fit check. For a round fixture, give "
                         "its diameter as both fixture_length_ft and fixture_width_ft. Ask the user.")
    f_len = _num(inputs, "fixture_length_ft", 4.0)
    f_wid = _num(inputs, "fixture_width_ft", 2.0)
    raw_orientation = inputs.get("fixture_orientation")
    orient = ("along" if raw_orientation in (None, "") else
              " ".join(str(raw_orientation).lower().replace("’", "'").split()))
    if orient in ACROSS:
        across = True
    elif orient in ALONG:
        across = False
    else:
        raise ValueError(f"Input 'fixture_orientation' is {orient!r}. Does the long side run with the room "
                         "length ('along') or the room width ('across')? Give one direction.")
    if inputs.get("fixture_length_ft") in (None, ""):
        r.warn("No fixture size given, so I drew a 2 by 4. Size changes the picture and the fit check, not the count.")
    if inputs.get("fixture_orientation") in (None, ""):
        r.step("Fixture direction", "not given", "", "long side along the room's length. It moves the fit check "
               "and which spacing criterion goes which way")
    else:
        r.step("Fixture direction", "long side of fixture", orient, "room width" if across else "room length")

    area = length * width
    r.step("Floor area", "length x width", f"{fmt(length)} x {fmt(width)}", f"{fmt(area)} sq ft")
    rcr = 5 * mh * (length + width) / area
    r.step("Room cavity ratio, to find CU on the sheet", "5 x mounting height x (length + width) / area",
           f"5 x {fmt(mh)} x ({fmt(length)} + {fmt(width)}) / {fmt(area)}", f"{rcr:.2f}")
    if cu_missing:
        r.warn(CU_MISSING)
        r.answer = {"room cavity ratio": f"{rcr:.2f}",
                    "do next": f"Look up the CU on the fixture's photometric sheet at a room cavity ratio of "
                               f"{rcr:.2f} and your ceiling and wall reflectances. Then run it again with cu.",
                    "fixtures": "not figured yet. No CU, so no count and no spacing check"}
        r.figure_svg = _figure_rcr(length, width, mh, rcr)
        return r

    per = lumens * cu * llf
    r.step("Lumens one fixture puts on the work surface", "lumens x CU x LLF", f"{fmt(lumens)} x {cu:g} x {llf:g}",
           f"{fmt(per)} lm")
    raw = area * target / per
    if raw > MAX_FIXTURES:
        raise ValueError(f"That works out to {fmt(raw, 0)} fixtures for one room, more than {MAX_FIXTURES:,}. One of the "
                         "inputs is off. Read back the room size, the foot-candles, the lumens, and the CU, and ask. If the "
                         "room really is that big, run it in sections.")
    n = math.ceil(raw - 1e-9)
    r.step("Fixtures needed", "area x target fc / (lumens x CU x LLF)",
           f"{fmt(area)} x {fmt(target)} / {fmt(per)} = {raw:.2f}", f"{n}, rounded up")

    # Spacing criterion by direction. "Along the fixture" is spacing measured the way its long side runs.
    # Fixtures turned along the room: spacing along the room's length is along the fixture.
    sc_l, sc_w = (sc_ac, sc_al) if across else (sc_al, sc_ac)
    lim_l = ((sc_l if sc_l is not None else LAYOUT_GUIDE_SC) * mh, sc_l is not None)
    lim_w = ((sc_w if sc_w is not None else LAYOUT_GUIDE_SC) * mh, sc_w is not None)
    along_l, along_w = (f_wid, f_len) if across else (f_len, f_wid)
    if math.ceil(width / lim_w[0] - 1e-9) * math.ceil(length / lim_l[0] - 1e-9) > MAX_FIXTURES:
        raise ValueError(f"Holding the spacing limit in a {fmt(length)} by {fmt(width)} ft room takes more than "
                         f"{MAX_FIXTURES:,} fixtures. One of the inputs is off. Read back the room size, the mounting "
                         "height, and the spacing criterion, and ask. If the room really is that big, run it in "
                         "sections.")
    rows, cols = _arrange(n, length, width, lim_l, lim_w, along_l, along_w)
    total = rows * cols
    s_l, s_w = length / cols, width / rows
    fdir_l = "across the fixture" if across else "along the fixture"
    fdir_w = "along the fixture" if across else "across the fixture"
    if sc_one is not None:
        r.step("Widest spacing allowed", "spacing criterion x mounting height, one figure used both ways",
               f"{sc_one:g} x {fmt(mh)}", f"{lim_l[0]:.2f} ft ({feet_inches(lim_l[0] * 12)}) each way")
    else:
        for room_dir, fdir, sc, lim in (("along the length", fdir_l, sc_l, lim_l),
                                        ("across the width", fdir_w, sc_w, lim_w)):
            if sc is not None:
                r.step(f"Widest spacing allowed {room_dir} ({fdir})",
                       f"spacing criterion {fdir} x mounting height", f"{sc:g} x {fmt(mh)}",
                       f"{lim[0]:.2f} ft ({feet_inches(lim[0] * 12)})")
            else:
                r.step(f"Spacing {room_dir} ({fdir})", "no spacing criterion from the sheet for this way",
                       f"grid laid out at {LAYOUT_GUIDE_SC:g} x {fmt(mh)} = {lim[0]:.2f} ft as a layout guide only",
                       "checked when the sheet's figure is in")
    r.step("Grid", "a grid the fixtures fit on; inside the spacing limits; the fewest fixtures at or over the "
           "count; the most even spacing. Rows across the width x fixtures in each row", f"{rows} x {cols}",
           f"{total} fixtures")
    r.step("Spacing along the length", "length / fixtures in a row", f"{fmt(length)} / {cols}",
           f"{s_l:.2f} ft ({feet_inches(s_l * 12)}), {feet_inches(s_l * 6)} to the end walls")
    r.step("Spacing across the width", "width / rows", f"{fmt(width)} / {rows}",
           f"{s_w:.2f} ft ({feet_inches(s_w * 12)}), {feet_inches(s_w * 6)} to the side walls")
    fc = total * per / area
    r.step("Foot-candles this layout delivers", "fixtures x lumens x CU x LLF / area",
           f"{total} x {fmt(per)} / {fmt(area)}", f"{fc:.1f} fc average")
    reasons = []
    r.check(f"Average {fc:.1f} fc against a {fmt(target)} fc target", fc >= target - 1e-9,
            "Meets it." if fc >= target - 1e-9 else "Short. Add fixtures or use brighter ones.")

    over = []
    unknown = []
    for room_dir, fdir, s, sc, lim in (("along the length", fdir_l, s_l, sc_l, lim_l),
                                       ("across the width", fdir_w, s_w, sc_w, lim_w)):
        if sc is None:
            unknown.append((room_dir, fdir, s))
        elif s > lim[0] + 1e-9:
            over.append(f"{feet_inches(s * 12)} {room_dir} against {feet_inches(lim[0] * 12)} allowed ({fdir})")
    worst = max(s_l, s_w)
    if over:
        sp_state = "fail"
        sp_detail = "Too far apart: " + "; ".join(over) + ". You get bright spots and dark bands between rows."
    elif unknown:
        sp_state = "marginal"
        needs = " and ".join(f"at least {math.ceil(s / mh * 100 - 1e-6) / 100:.2f} {fdir} ({room_dir})"
                             for room_dir, fdir, s in unknown)
        which = ("no spacing criterion given" if len(unknown) == 2
                 else f"no spacing criterion {unknown[0][1]} given")
        why = (f"{which}. Read it off the fixture's photometric sheet and run it again. This layout needs "
               f"{needs} to clear.")
        reasons.append("Spacing: " + why)
        sp_detail = "MARGINAL: " + why
    else:
        sp_state = "pass"
        sp_detail = "Even enough."
    r.check(f"Spacing {feet_inches(s_l * 12)} along the length, {feet_inches(s_w * 12)} across the width",
            sp_state != "fail", sp_detail)
    if total > n:
        r.warn(f"The light needs {n} fixtures. The grid holds {total}, {rows} {'row' if rows == 1 else 'rows'} of "
               f"{cols}: the fewest that fill even rows with the fixtures fitting and the spacing inside the limit"
               + ("." if sc_l is not None and sc_w is not None else
                  f", where the sheet gave none, the {LAYOUT_GUIDE_SC:g} times mounting height layout guide. "
                  "The sheet's figure can change the grid."))
        if fc > 1.25 * target:
            r.warn(f"Spacing sets the count here, not light. {rows} rows of {cols} delivers {fc:.0f} fc against "
                   f"{fmt(target)}. A lower-lumen fixture on that grid does the same job.")

    fits = s_l >= along_l - 1e-9 and s_w >= along_w - 1e-9
    r.check("Fixtures fit on the grid without overlapping", fits,
            f"{feet_inches(along_l * 12)} by {feet_inches(along_w * 12)} fixtures on "
            f"{feet_inches(s_l * 12)} by {feet_inches(s_w * 12)} centers."
            + ("" if fits else " No grid in this room fits them inside the spacing limits. Turn them, use shorter "
                               "fixtures, or run them as continuous rows on a design from the sheet."))

    no_cu = math.ceil(area * target / (lumens * llf) - 1e-9)
    no_cu_fc = no_cu * per / area
    short = (1 - no_cu_fc / target) * 100
    r.step("What the quick formula without CU gives", "area x target / (lumens x LLF), then the light it really delivers",
           f"{fmt(area)} x {fmt(target)} / ({fmt(lumens)} x {llf:g}) = {no_cu} fixtures; "
           f"{no_cu} x {fmt(per)} / {fmt(area)}", f"{no_cu_fc:.1f} fc")
    if short > 0:
        r.warn(f"Leave CU out, as the quick formula does, and you hang {no_cu} fixtures and get {no_cu_fc:.1f} fc. "
               f"That is {short:.0f} percent short of {fmt(target)}.")
    r.warn("This is the average on the work surface. Corners and walls run lower than the middle. If the job has "
           "a point-by-point from the designer, that governs.")
    r.warn("Mounting height here is fixture to work surface, not to the floor. Use the floor and you overstate "
           "the allowed spacing.")

    answer = {}
    fails = [c.name for c in r.checks if not c.passed]
    if fails:
        answer["FAILED"] = "; ".join(fails)
    if reasons:
        answer["MARGINAL"] = " ".join(reasons)
    answer.update({
        "fixtures": f"{total} ({rows} {'row' if rows == 1 else 'rows'} of {cols})",
        "delivers": f"{fc:.1f} fc average (target {fmt(target)})" + (" from the pack's guidance table"
                                                                      if from_table else ""),
    })
    answer.update({
        "spacing along the length": f"{feet_inches(s_l * 12)}, {feet_inches(s_l * 6)} to the walls",
        "spacing across the width": f"{feet_inches(s_w * 12)}, {feet_inches(s_w * 6)} to the walls",
        "spacing check": {"pass": "pass", "marginal": "MARGINAL, needs the spacing criterion off the sheet",
                          "fail": "fail, " + "; ".join(over)}[sp_state],
        "room cavity ratio": f"{rcr:.2f}",
        "without CU you would get": f"{no_cu} fixture{'' if no_cu == 1 else 's'}, {no_cu_fc:.1f} fc",
    })
    r.answer = answer
    sub = (f"{feet_inches(length * 12)} x {feet_inches(width * 12)} room, {fmt(lumens)} lm fixtures, CU {cu:g}, "
           f"LLF {llf:g}, {feet_inches(mh * 12)} above the work surface. "
           "Plan view.")
    r.figure_svg = _figure(sub, length, width, rows, cols, s_l, s_w, along_l, along_w, fc, target, r.checks,
                           sp_state)
    return r


def _figure_rcr(length, width, mh, rcr) -> str:
    """The room alone, before the CU is in hand: no fixtures, no count, no pass."""
    c = svg.Canvas(900, 560, "Lighting layout: room first",
                   f"{feet_inches(length * 12)} x {feet_inches(width * 12)} room, {feet_inches(mh * 12)} above the "
                   "work surface. Plan view. No CU yet.")
    c.tag(28, 100, f"Room cavity ratio {rcr:.2f}. Look up the CU at {rcr:.2f}, then run it again", anchor="start")
    bx0, bx1, top, by1 = 84.0, 816.0, 150.0, 470.0
    k = svg.scale_to_fit(length, width, bx1 - bx0, by1 - top)
    rw, rh = length * k, width * k
    rx0 = bx0 + (bx1 - bx0 - rw) / 2
    ry0 = top + (by1 - top - rh) / 2
    c.rect(rx0, ry0, rw, rh, svg.BG, svg.INK, 3)
    c.text(rx0 + rw / 2, ry0 + rh / 2 + 5, "no fixtures until the CU is in", 13, svg.SECONDARY, "middle", "600")
    c.caption("Room to scale. No fixture count and no spacing check until the CU comes off the photometric sheet.")
    return c.render()


def _figure(sub, length, width, rows, cols, s_l, s_w, f_l, f_w, fc, target, checks, sp_state) -> str:
    c = svg.Canvas(900, 560, "Lighting layout", sub)
    sp = _Spots(c)
    states = [ch.state for ch in checks]
    worst_state = "fail" if "fail" in states else ("marginal" if "marginal" in states else "pass")
    head = f"{rows * cols} fixtures, {rows} x {cols}. Delivers {fc:.1f} fc (target {fmt(target)})"
    fill, stroke = {"pass": (svg.OK_TINT, svg.OK), "marginal": (svg.BG, svg.SECONDARY),
                    "fail": (svg.RISK_TINT, svg.RISK)}[worst_state]
    tw = c.tag(28, 100, head, fill=fill, stroke=stroke, anchor="start")
    sp.boxes.append((28, 85, 28 + tw, 112))
    # A tag for every check that is not a clean pass. The green spacing tag shows only when everything passed.
    tags = []
    if sp_state != "pass" or worst_state == "pass":
        tags.append((sp_state, "spacing " + {"pass": "inside the sheet's limit",
                                             "marginal": "needs the sheet's criterion",
                                             "fail": "over the sheet's limit"}[sp_state]))
    for ch in checks:
        if ch.name.startswith("Average") and ch.state != "pass":
            tags.append((ch.state, "short of the target"))
        if ch.name.startswith("Fixtures fit") and ch.state != "pass":
            tags.append((ch.state, "fixtures do not fit on the grid"))
    x, y = 28.0, 134.0
    for state, text in tags:
        word = {"pass": "PASS  ", "marginal": "MARGINAL  ", "fail": "FAIL  "}[state]
        w = len(word + text) * 14 * 0.56 + 16
        if x > 28 and x + w > c.w - 28:
            x, y = 28.0, y + 34
        if state == "marginal":
            c.tag(x, y, word + text, svg.BG, svg.SECONDARY, svg.INK, 14, anchor="start")
        else:
            c.verdict(x, y, state == "pass", text)
        sp.boxes.append((x, y - 16, x + w, y + 12))
        x += w + 16
    top = y + 36

    bx0, bx1, by1 = 84.0, 790.0, 446.0
    k = svg.scale_to_fit(length, width, bx1 - bx0, by1 - top)
    rw, rh = length * k, width * k
    rx0 = bx0 + (bx1 - bx0 - rw) / 2
    ry0 = top + (by1 - top - rh) / 2
    rx1, ry1 = rx0 + rw, ry0 + rh
    c.rect(rx0, ry0, rw, rh, svg.BG, svg.INK, 3)
    for x1, y1, x2, y2 in ((rx0, ry0, rx1, ry0), (rx1, ry0, rx1, ry1), (rx1, ry1, rx0, ry1), (rx0, ry1, rx0, ry0)):
        sp.line(x1, y1, x2, y2, 2)
    xs = [rx0 + (i + 0.5) * s_l * k for i in range(cols)]
    ys = [ry0 + (j + 0.5) * s_w * k for j in range(rows)]
    for x in xs:
        c.line(x, ry0 + 2, x, ry1 - 2, svg.BORDER, 1, dash="4 4")
    for y in ys:
        c.line(rx0 + 2, y, rx1 - 2, y, svg.BORDER, 1, dash="4 4")
    fw_px, fh_px = f_l * k, f_w * k
    for x in xs:
        for y in ys:
            c.rect(x - fw_px / 2, y - fh_px / 2, fw_px, fh_px, svg.ACCENT_TINT, svg.ACCENT, 1.5, rx=1)
            sp.boxes.append((x - fw_px / 2, y - fh_px / 2, x + fw_px / 2, y + fh_px / 2))
            if fw_px >= fh_px:
                c.line(x - fw_px / 2 + 3, y, x + fw_px / 2 - 3, y, svg.ACCENT, 1)
            else:
                c.line(x, y - fh_px / 2 + 3, x, y + fh_px / 2 - 3, svg.ACCENT, 1)
    # along the length, under the room
    y1, y2 = ry1 + 22, ry1 + 50
    if cols > 1:
        _hdim(c, sp, xs[0], xs[1], ry1, ry1, y1, feet_inches(s_l * 12), size=12)
    _hdim(c, sp, rx0, xs[0], ry1, ry1, y1, feet_inches(s_l * 6), size=12)
    _hdim(c, sp, rx0, rx1, ry1 + 4, ry1 + 4, y2, feet_inches(length * 12), size=12.5)
    # across the width, right of the room
    if rows > 1:
        _vdim(c, sp, rx1, ys[1], ys[0], feet_inches(s_w * 12), side=1, off=18, size=12)
    _vdim(c, sp, rx1, ys[0], ry0, feet_inches(s_w * 6), side=1, off=18, size=12)
    _vdim(c, sp, rx1 + 4, ry1, ry0, feet_inches(width * 12), side=1, off=44, size=12.5)
    # the light it delivers, on the room itself
    lab = f"{fc:.1f} fc average"
    mids_y = [(ys[j] + ys[j + 1]) / 2 for j in range(rows - 1)] + [(ry0 + ys[0]) / 2, (ys[-1] + ry1) / 2]
    mids_x = [(rx0 + rx1) / 2] + [(xs[i] + xs[i + 1]) / 2 for i in range(cols - 1)]
    w = len(lab) * 13 * 0.56 + 16
    cands = [(x, y + 5) for y in mids_y for x in mids_x] + [((rx0 + rx1) / 2, ry0 - 20), (rx0 + w / 2, ry0 - 20),
                                                            (rx0 - 12 - w / 2, ry0 + 24), (rx0 - 12 - w / 2, ry1)]
    for x, y in cands:
        b = (x - w / 2, y - 15, x + w / 2, y + 10)
        if b[1] > ry0 + 3 and b[3] < ry1 - 3 and b[0] > rx0 + 3 and b[2] < rx1 - 3 and sp.ok(b, 4) \
                or ((y < ry0 or b[2] < rx0) and sp.ok(b, 4)):
            c.tag(x, y, lab, svg.WHITE, svg.ACCENT, svg.ACCENT)
            sp.boxes.append(b)
            break
    c.caption("Room and fixtures to scale. Wall gaps are half the spacing. The foot-candles are a room average.")
    return c.render()
