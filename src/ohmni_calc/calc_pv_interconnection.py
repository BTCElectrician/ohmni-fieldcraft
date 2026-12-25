"""PV interconnection: can the solar tie in on the load side of this board (the 100 percent, 120 percent and
sum-of-breakers rules), and if not, the usual ways out with what each one needs. Built from
contracts/pv-interconnection.md. The bus arithmetic is interconnection_common's, shared with ess-interconnection;
the inverter current (with the kW estimate), the solar breaker and the supply side are this calculator's own."""
from __future__ import annotations

from . import chicago, core, pv_common, svg, tables
from . import interconnection_common as ic
from .core import Result, fmt, need, register, yes_no, article
from .display import side_by_side

EXAMPLE = {
    "busbar_amps": 800,
    "main_ocpd_amps": 800,
    "inverter_output_amps": 69.4,
    "inverters": 4,
    "volts": 208,
    "phase": 3,
    "backfeed_at_opposite_end": "yes",
    "center_fed": "no",
    "is_service_equipment": "yes",
}

TALK = [
    "What's the bus rating of the board, off its label, in amps? And the breaker that protects that bus: the main, or "
    "the feeder breaker upstream if the board is main lugs only?",
    "The inverters: their maximum continuous output current off the data sheet, and how many. If you only have kW, "
    "give me kW, volts and phase and I'll work it both ends.",
    "Will the solar breaker land at the opposite end of the bus from the main? That's what the 120 percent rule needs.",
    "Is the board center-fed? Is the building a dwelling?",
    "If you want the sum-of-breakers check: the total of every load breaker in the board, not the main.",
    "Is this board the service equipment? And what are the service conductors good for, in amps?",
    "Is there a power control system that will hold the solar current down at this board? What setting, in amps?",
]


def _std_at_or_under(amps: float):
    return tables.prev_standard_ocpd(amps)


@register("pv-interconnection", "Where the solar can tie in: the load-side 100 percent, 120 percent and sum-of-breakers "
          "rules on this board, and the ways out when it does not fit (smaller main, supply-side tap, power control "
          "system, another tie-in point), each with what the job must check.", EXAMPLE, TALK, contract=True)
def pv_interconnection(inputs: dict) -> Result:
    r = Result("pv-interconnection", "PV interconnection, where the solar can tie in", inputs, {})
    ed = pv_common.edition()
    s17, s20, s23 = ic.all_sections()
    sec = ic.sections(ed)
    r.use_table(ic.FACTORS)
    r.use_table(ic.SECTIONS)
    r.use_table("standard_ocpd")
    bus = need(inputs, "busbar_amps", minimum=30, maximum=6000)
    main = need(inputs, "main_ocpd_amps", minimum=15, maximum=6000)
    light, heavy, how = pv_common.inverter_current(inputs, r)
    estimated = how == "kw"
    volts = phase = None
    if not estimated:
        if inputs.get("volts") not in (None, "") or inputs.get("phase") not in (None, ""):
            phase = core.phase_of(need(inputs, "phase", str))
            volts = core.line_to_line(need(inputs, "volts", minimum=100, maximum=1000), phase)
    else:
        phase = core.phase_of(inputs["phase"])
        volts = float(core.number_from_text(str(inputs["volts"]), "volts"))

    pcs = need(inputs, "pcs_setting_amps", default=0.0, minimum=0, maximum=6000) or None
    opposite = None
    if inputs.get("backfeed_at_opposite_end") not in (None, ""):
        opposite = yes_no(inputs["backfeed_at_opposite_end"], "backfeed_at_opposite_end")
    center = None
    if inputs.get("center_fed") not in (None, ""):
        center = yes_no(inputs["center_fed"], "center_fed")
    dwelling = None
    if inputs.get("dwelling") not in (None, ""):
        dwelling = yes_no(inputs["dwelling"], "dwelling")
    if opposite and center is None:
        raise ValueError("Missing input: center_fed. The 120 percent rule needs the solar at the opposite end from "
                         "the main, and a center-fed board has two ends. Ask whether the board is center-fed.")
    if center and dwelling is None:
        raise ValueError("Missing input: dwelling. On a center-fed board the 120 percent rule is allowed only in a "
                         "dwelling, with the solar at either end. Ask whether the building is a dwelling.")
    load_total = need(inputs, "load_breakers_total_amps", default=0.0, minimum=0, maximum=60000) or None
    solar_bkr = need(inputs, "solar_breaker_amps", default=0.0, minimum=0, maximum=6000) or None
    service = None
    if inputs.get("is_service_equipment") not in (None, ""):
        service = yes_no(inputs["is_service_equipment"], "is_service_equipment")
    svc_cond = need(inputs, "service_conductor_amps", default=0.0, minimum=0, maximum=20000) or None
    if svc_cond is not None and service is False:
        raise ValueError("service_conductor_amps was given, but the board is not the service equipment. The "
                         "supply-side check is made at the service. Take it out, or say the board is the service.")

    mult, bus_mult = ic.factors()

    # ---- the current the bus sees from the solar
    use_pcs = pcs is not None
    if pcs is not None and ic.pcs_over_output(pcs, heavy):
        raise ValueError(f"The power control setting ({fmt(pcs)} A) is over the inverters' own current "
                         f"({fmt(heavy)} A). Read the setting back.")
    sol_light = pcs if use_pcs else light
    sol_heavy = pcs if use_pcs else heavy
    if use_pcs:
        r.step("Solar current at this board, held by the power control system", "the PCS current setting replaces "
               f"the inverters' rating in the bus rules (believed to match {s23['power control']}, from NEC 2020)",
               f"{fmt(pcs)} A setting", f"{fmt(pcs)} A")
        if ed < 2020:
            r.step("Power control system on this edition", f"not in NEC 2017 ({s23['power control']} arrived in "
                   "2020, believed to match)", "a fit that needs it is held for the inspector", "ask the inspector")
    s125_light = ic.counted(0.0, pcs) if use_pcs else ic.counted(sol_light)
    s125 = ic.counted(0.0, pcs) if use_pcs else ic.counted(sol_heavy)
    r.step("125 percent of the solar current", "solar continuous output current x 1.25",
           f"{fmt(sol_heavy)} A x {mult:g}" + ("" if s125_light == s125 else f" (light end {fmt(sol_light)} A)"),
           f"{fmt(s125)} A" if s125_light == s125 else f"{fmt(s125_light)} A to {fmt(s125)} A")
    # the backfed breaker is sized from the inverters' own current, whatever a power control system holds the bus to
    own125 = heavy * mult
    dev_min = tables.next_standard_ocpd(own125)
    r.step("Smallest solar breaker", "the inverters' own continuous output current x 1.25, next standard size up; a "
           f"power control system does not shrink it (believed to match {s23['source breaker']}, "
           f"{s17['source breaker']} in 2017)",
           f"{fmt(heavy)} A x {mult:g} = {fmt(own125)} A", f"{dev_min} A")
    solar_dev = solar_bkr or dev_min
    if solar_bkr is not None and solar_bkr < own125 - 1e-9:
        r.check(f"Solar breaker: {fmt(solar_bkr)} A against 125 percent of the inverters, {fmt(own125)} A", False,
                "The backfed breaker has to be at least 125 percent of the inverters' continuous output current.")

    if main > bus + 1e-9:
        r.check(f"Main against the bus: {article(fmt(main))} A main on {article(fmt(bus))} A bus", False,
                "The device protecting the bus is larger than the bus. That is a problem before any solar is added. "
                "Read both labels again.")

    # ---- load side, each rule
    rule120_ok = ic.allows_120(opposite, center, dwelling)
    center_dwelling = bool(center and dwelling)
    # the 120 percent rule is shut only for want of the solar breaker at the far end (not said, or "no"); a center-fed
    # board is settled by dwelling above. Where it was not said and the far end fits, the answer is MARGINAL, never FAIL
    far_open = not rule120_ok and not center
    where_far = ("the far end of the bus from the main" + (", on a board that is not center-fed outside a dwelling"
                 if center is None and dwelling is not True else ""))
    board = ic.busbar(bus, main, s125, rule120_ok)
    board_light = ic.busbar(bus, main, s125_light, rule120_ok)
    total = board.total
    hundred = board.fit100
    hundred_light = board_light.fit100
    r.step("100 percent rule", "main + 125% of solar <= bus rating", f"{fmt(main)} + {fmt(s125)} = {fmt(total)} A "
           f"against {fmt(bus)} A", "fits" if hundred else "does not fit")
    limit120 = board.lim120
    if rule120_ok:
        twenty = board.fit120
        twenty_light = board_light.fit120
        r.step("120 percent rule", "main + 125% of solar <= 1.2 x bus, " + (
               f"solar breaker at {sec['center fed ends']} of a center-fed dwelling board (believed to match "
               f"{sec['center fed']}; check your book)" if center_dwelling else
               "solar breaker at the far end from the main"),
               f"{fmt(main)} + {fmt(s125)} = {fmt(total)} A against {fmt(bus)} x {bus_mult:g} = {fmt(limit120)} A",
               "fits" if twenty else "does not fit")
    elif far_open:
        twenty = twenty_light = False
        why = ("the solar breaker is not at the opposite end" if opposite is False else
               "whether the solar breaker is at the opposite end was not said")
        r.step("120 percent rule", f"needs the solar breaker at {where_far}; {why}",
               f"{fmt(main)} + {fmt(s125)} = {fmt(total)} A against {fmt(bus)} x {bus_mult:g} = {fmt(limit120)} A",
               "fits only with the solar breaker at the far end" if ic.fits(total, limit120) else
               "at the far end, fits only at the light end of the kW estimate"
               if ic.fits(board_light.total, limit120) else "does not fit even at the far end")
    else:
        twenty = twenty_light = False
        r.step("120 percent rule", "needs the solar breaker at the far end of the bus from the main",
               "the board is center-fed and not in a dwelling", "not available")
    sum_ok = None
    if load_total is not None:
        sum_total = load_total + solar_dev
        sum_ok = ic.sum_fits(sum_total, bus)
        r.step("Sum of the breakers", "every load breaker + the solar breaker, not the main, <= bus rating; a power "
               "control system does not change it", f"{fmt(load_total)} + {fmt(solar_dev)} = {fmt(sum_total)} A "
               f"against {fmt(bus)} A" + ("" if solar_bkr else f" (the smallest legal solar breaker, {dev_min} A)"),
               "fits" if sum_ok else "does not fit")
    fits = hundred or twenty or bool(sum_ok)
    fits_light = hundred_light or twenty_light or bool(sum_ok)
    # fits by the 120 percent rule if the solar breaker goes at the far end: heavy end, and light end of a kW estimate
    far_fit = far_open and not fits and ic.fits(total, limit120)
    far_fit_light = far_open and not fits_light and ic.fits(board_light.total, limit120)
    far_marginal = far_fit and opposite is None
    far_marginal_light = far_fit_light and opposite is None and estimated
    best_limit = board.limit
    way = ic.ways_out(bus, main, s125, rule120_ok)
    room = max(0.0, way.max_source_amps)
    r.step("Most solar current this board takes on the load side", f"({'1.2 x bus' if rule120_ok else 'bus'} - main) "
           "/ 1.25", f"({fmt(best_limit)} - {fmt(main)}) / {mult:g}", f"{fmt(room)} A")
    kw_note = ""
    if volts is not None:
        k = room * volts * (core.SQRT3 if phase == 3 else 1) / 1000
        kw_note = f", about {fmt(k)} kW at {fmt(volts)} V"
        r.step("The same as power", "amps x volts" + (" x 1.732" if phase == 3 else "") + " / 1000",
               f"{fmt(room)} x {fmt(volts)}" + (" x 1.732" if phase == 3 else ""), f"{fmt(k)} kW")
    # where the far end is open but not settled, the room there too, so no line reads as the whole story
    far_room = ""
    room120 = max(0.0, ic.ways_out(bus, main, s125, True).max_source_amps) if far_open else 0.0
    if far_open and room120 > room + 1e-9:
        k120 = (f", about {fmt(room120 * volts * (core.SQRT3 if phase == 3 else 1) / 1000)} kW"
                if volts is not None else "")
        r.step("Most solar current with the solar breaker at the far end", "(1.2 x bus - main) / 1.25",
               f"({fmt(limit120)} - {fmt(main)}) / {mult:g}", f"{fmt(room120)} A")
        far_room = f"; {fmt(room120)} A{k120} with the solar breaker at the far end"

    show120 = rule120_ok or far_marginal or far_marginal_light
    head = (f"main {fmt(main)} A + 125% of {fmt(sol_heavy)} A = {fmt(total)} A against "
            + (f"{fmt(limit120)} A (120% of the {fmt(bus)} A bus" + (", solar breaker at the far end)" if not
               rule120_ok else ")") if show120 else f"the {fmt(bus)} A bus"))
    by_sum_only = bool(sum_ok) and not (hundred or twenty)
    if by_sum_only:
        head = (f"load breakers {fmt(load_total)} A + solar breaker {fmt(solar_dev)} A = "
                f"{fmt(load_total + solar_dev)} A against the {fmt(bus)} A bus (the sum of the breakers)")
    # a fit that rests on something this job has not settled is held, not passed, naming what settles it
    held_why = []
    if far_marginal:
        held_why.append(f"it fits by the 120 percent rule only with the solar breaker at {where_far}. Look where "
                        "it lands and give backfeed_at_opposite_end")
    if fits or far_marginal:
        no_pcs = main + own125
        if use_pcs and ed < 2020 and not by_sum_only and not ic.fits(no_pcs, limit120 if far_marginal else
                                                                       board.limit):
            held_why.append("it fits only with the power control system, which is not in NEC 2017 "
                            f"({s23['power control']} arrived in 2020, believed to match). On a 2020 or later job "
                            "this settles once the edition is confirmed; on a 2017 job ask the inspector whether it "
                            "will be accepted")
        if by_sum_only and not solar_bkr:
            held_why.append(f"it fits by the sum of the breakers only with {article(str(dev_min))} A solar breaker, the smallest "
                            "allowed; give solar_breaker_amps, the breaker you will use")
    if fits and not held_why:
        r.check("Load-side connection on this board", True, ("Fits: " + ("the 100 percent rule" if hundred else
                "the 120 percent rule" if twenty else "the sum of the breakers") + ". " + head + "."))
    elif fits or far_marginal:
        why = "; and ".join(held_why)
        r.check("Load-side connection on this board", True, "MARGINAL. " + why[:1].upper() + why[1:] + ". The "
                "numbers: " + head + ".")
    elif fits_light and estimated:
        r.check("Load-side connection on this board", True,
                "MARGINAL. It fits at the light end of the kW estimate and not the heavy end. Read the inverters' "
                "maximum continuous output current off the data sheet.")
    elif far_marginal_light:
        r.check("Load-side connection on this board", True,
                f"MARGINAL. It fits by the 120 percent rule only with the solar breaker at {where_far}, and then "
                "only at the light end of the kW estimate. Look where it lands, give backfeed_at_opposite_end, and "
                "read the inverters' maximum continuous output current off the data sheet. The numbers: " + head
                + ".")
    else:
        # a total over its line never prints at it (fuzzing, 2026-12-18): 1,147.01 A against 1,147.00 A
        shown, lim = side_by_side(total, limit120 if rule120_ok else bus, fmt(total),
                                  fmt(limit120 if rule120_ok else bus))
        head = (f"main {fmt(main)} A + 125% of {fmt(sol_heavy)} A = {shown} A against "
                + (f"{lim} A (120% of the {fmt(bus)} A bus)" if rule120_ok else f"the {lim} A bus"))
        r.check("Load-side connection on this board", False, "Does not fit: " + head + ".")
    if (fits and rule120_ok and twenty and not hundred and not center_dwelling) or far_marginal:
        r.warn("The 120 percent rule holds only with the solar breaker at the opposite end of the bus from the main, "
               "and a label at that breaker telling the next electrician not to move it (believed to match 705.12).")
    if by_sum_only:
        r.warn("The sum-of-breakers method takes a label on the panel saying it has more than one source and that "
               "the breakers may not total more than the bus rating (believed to match 705.12).")
    if center_dwelling:
        r.warn(f"Center-fed board in a dwelling: the solar may connect at {sec['center fed ends']} of the bus, "
               f"and the 120 percent rule is worked on that end (believed to match {sec['center fed']}; check your book).")

    # ---- the ways out, each with what the job must check. The answer lines carry no edition's numbers, so a held
    # job compares like for like; each edition's working is a step.
    ways = []
    if not fits and far_fit:
        ways.append(("Solar breaker at the far end", f"at {where_far}, with the label not to move it, the 120 percent "
                     f"rule fits: {fmt(total)} A against {fmt(limit120)} A."))
    if not fits:
        new_main = way.smaller_main
        if new_main and new_main >= 15:
            small = (f" That is under half the present {fmt(main)} A main, which is rarely practical: check it "
                     "against the load first." if new_main < main / 2 else "")
            ways.append(("Smaller main", f"{article(str(new_main))} A main or smaller on this bus fits" +
                         (" with the solar at one end" if center_dwelling else " with the solar at the far end" if rule120_ok
                          else "") +
                         f". Needs a load calculation (or a year of demand data) showing the building's load fits "
                         f"on {new_main} A, and a main that fits the board." + small))
        else:
            ways.append(("Smaller main", "no standard main this small makes sense for this bus."))
        if service is True or service is None:
            where_svc = "this board" if service else "the service (say whether this board is it)"
            if ed < 2020:
                svc_rating = main
                state = "fits" if solar_dev <= svc_rating + 1e-9 else "does not fit"
                r.step("Supply side, NEC 2017", "the sum of the overcurrent devices on the power sources <= the rating "
                       f"of the service (believed to match {s17['supply side']}, 2017); every source already on the "
                       "service counts", f"{solar_dev} A solar device against the {fmt(svc_rating)} A service", state)
            else:
                svc_sol = pcs if use_pcs else heavy
                if svc_cond is not None:
                    state = "fits" if svc_sol <= svc_cond + 1e-9 else "does not fit"
                    how_known = f"the {fmt(svc_cond)} A service conductors"
                else:
                    # the conductors can be smaller than the main where the next size up was used (240.4(B), 800 A
                    # and under): the bound is the next standard rating under the main
                    floor_ = main if main > tables.next_size_up_limit() else (_std_at_or_under(main - 1e-6) or 0)
                    house = dwelling is True or (dwelling is None and phase != 3 and main <= 400 + 1e-9)
                    how_known = (f"service conductors of at least {fmt(floor_)} A (read their size: they can be "
                                 f"under the {fmt(main)} A main"
                                 + (", and a dwelling service sized by the 83 percent rule, 310.12, can be smaller "
                                    "still)" if house else ")"))
                    state = ("fits" if svc_sol <= floor_ + 1e-9 else
                             "probably fits; read the service conductor size" if svc_sol <= main + 1e-9 else
                             "does not fit")
                r.step("Supply side, NEC 2020 and 2023", "the continuous output current of every power source on the "
                       "service <= the service conductors' ampacity; a source held by a power control system is left "
                       "out in 2020 and counted at its setting in 2023, and this counts the setting, the safe side "
                       f"(believed to match {s23['supply side']})", f"{fmt(svc_sol)} A of this solar against {how_known}; add any "
                       "source already on the service", state)
            ways.append(("Supply-side connection at " + where_svc,
                         f"{state} (the worksheet shows the sum). Needs: every power source already on the service "
                         "counted in that sum, the utility's approval and its rules for where a tap may go (many do "
                         "not allow one in the meter enclosure), gear listed or approved for the tap, a fused "
                         "disconnect for the solar close to the tap, conductor sizing and bonding at the tap."))
        else:
            ways.append(("Supply-side connection at the service", "this board is not the service. Work the service "
                         "itself, with its conductor rating."))
        if room + 1e-9 >= heavy:
            # a setting at or over the inverters' full output limits nothing (the battery tool drops it the same way)
            pass
        elif room >= 1:
            ways.append(("Power control system", f"a listed power control system holding the solar to "
                         f"{fmt(room)} A or less at this board{kw_note} makes it fit by the 100 or 120 percent rule. "
                         "Needs: a system listed for the job (UL 1741 power control, believed), its setting locked "
                         "and labeled, and the inspector's acceptance. It is in the code from NEC 2020 on; on a 2017 "
                         "job ask the inspector first. It does not shrink the solar breaker."
                         + (f" With the solar breaker at the far end: {fmt(room120)} A or less."
                            if far_room else "")))
        else:
            ways.append(("Power control system", "no power control setting fits: the main alone fills "
                         f"{'120' if rule120_ok else '100'} percent of the bus."
                         + (f" With the solar breaker at the far end, a setting of {fmt(room120)} A or less fits "
                            "by the 120 percent rule." if far_room and room120 >= 1 else "")))
        ways.append(("Another tie-in point", f"this board takes {fmt(room)} A{kw_note}{far_room}. Tie the rest in at a board "
                     "or feeder with room: a feeder needs ampacity for its breaker plus 125 percent of the solar "
                     "on the part past the tie, or a breaker at the far end; a tap needs its own sizing. Or split "
                     "the inverters across boards."))
        if load_total is None:
            ways.append(("Sum of the breakers", "give the total of the load breakers and the solar breaker to try "
                         "it: it works on a lightly loaded board."))
    for i, (title, text) in enumerate(ways, 1):
        r.step(f"Way out {i}: {title}", text, "", "")

    failed = [c.name for c in r.checks if c.state == "fail"]
    marg = [c for c in r.checks if c.state in ("marginal", "hold")]
    if failed:
        r.answer["FAILED"] = "; ".join(failed)
    if marg:
        r.answer["MARGINAL"] = "; ".join(c.name for c in marg) + ". " + marg[0].detail.replace("MARGINAL. ", "")
    verdict = ("marginal" if ((fits or far_marginal) and held_why) else "fits" if fits else
               "marginal" if ((fits_light and estimated) or far_marginal_light) else "does not fit")
    r.answer["load side on this board"] = verdict + ": " + head
    r.answer["most solar current by the bus rule"] = f"{fmt(room)} A{kw_note}{far_room}"
    for i, (title, text) in enumerate(ways, 1):
        r.answer[f"way out {i}"] = f"{title}: {text}"

    if chicago.on():
        r.warn("City of Chicago: the city's amendments to Articles 690 and 705 are not keyed in this pack. Check "
               "Title 14E and the city's solar permit rules.")
    r.warn("The utility has its own interconnection rules: an application and approval before the solar runs, "
           "size limits, a meter, sometimes a visible disconnect. Those can stop a job that the code allows.")
    r.warn("Backfed breakers have to be suitable for backfeed and fastened in place when they are not marked line "
           f"and load (believed to match {sec['backfed breaker']}; check your book).")
    r.warn("Which code applies: " + " ".join(pv_common.edition_lines([
        (title, s17[key], s20[key], s23[key]) for title, key in (
            ("Load-side connections", "load-side rules"), ("Supply-side connections", "supply-side rule"),
            ("Power control systems", "power control rule"))
    ])) + " " + pv_common.EDITION_NOTE + " Your city or state may amend it, and your utility has its own rules; "
        "check both.")
    r.warn("This works one board's bus. Fault current, the backfed breaker's interrupting rating and the inverter's "
           "own listing are separate checks.")

    r.figure_svg = _figure(bus, main, sol_heavy, s125, show120, limit120, room, kw_note, r,
                           far_only=show120 and not rule120_ok, far_room=far_room)
    return r


def _figure(bus, main, sol, s125, rule120_ok, limit120, room, kw_note, r, far_only=False, far_room="") -> str:
    c = svg.Canvas(900, 560, "PV interconnection, load side", f"{fmt(bus)} A bus, {fmt(main)} A main, "
                   f"{fmt(sol)} A of solar")
    top = max(main + s125, limit120, bus) * 1.12
    x0, w, y = 60, 780, 190

    def px(v):
        return x0 + w * v / top

    c.text(x0, y - 52, "What the bus sees", 15, svg.INK, "start", "700")
    c.rect(x0, y, px(main) - x0, 40, svg.INK, "none", 0, rx=3)
    c.text((x0 + px(main)) / 2, y + 26, f"main {fmt(main)} A", 14, svg.WHITE, "middle", "700")
    over = not ic.fits(main + s125, limit120 if rule120_ok else bus)
    c.rect(px(main), y, px(main + s125) - px(main), 40, svg.RISK if over else svg.ACCENT, "none", 0, rx=3)
    sol_label = f"125% solar {fmt(s125)} A"
    if px(main + s125) - px(main) > len(sol_label) * 7.5:
        c.text((px(main) + px(main + s125)) / 2, y + 26, sol_label, 13, svg.WHITE, "middle", "700")
    else:
        c.text(px(main + s125) + 8, y + 26, sol_label, 13, svg.INK, "start", "700")
    c.line(px(bus), y - 26, px(bus), y + 66, svg.INK, 2)
    c.text(px(bus), y + 84, f"bus {fmt(bus)} A (100%)", 12, svg.INK, "middle", "600")
    if rule120_ok:
        c.line(px(limit120), y - 26, px(limit120), y + 66, svg.INK, 2, dash="6 4")
        if far_only:   # a longer label, ended at its line so it stays on the sheet
            c.text(px(limit120), y - 32, f"120% {fmt(limit120)} A if the solar breaker is at the far end", 12, svg.INK,
                   "end", "600")
        else:
            c.text(px(limit120), y - 32, f"120% {fmt(limit120)} A", 12, svg.INK, "middle", "600")
    c.text(x0, y + 130, f"Total {fmt(main + s125)} A. This board takes up to {fmt(room)} A of solar{kw_note}.", 14,
           svg.INK, "start", "600")
    if far_room:
        c.text(x0, y + 154, "With the solar breaker at the far end: " + far_room[2:].replace(
            " with the solar breaker at the far end", "") + ".", 13, svg.INK, "start", "600")
    # the verdict is the worksheet's: any failed check, then any MARGINAL one, before a pass
    bad = [ch for ch in r.checks if ch.state == "fail"]
    if any(ch.name.startswith("Load-side") for ch in bad):
        c.verdict(28, 400, False, "does not fit on the load side. See the ways out")
    elif bad:
        c.verdict(28, 400, False, bad[0].name.split(":")[0])
    elif any(ch.state in ("marginal", "hold") for ch in r.checks):
        c.tag(28, 400, "MARGINAL  see the worksheet for what settles it", svg.ACCENT_TINT, svg.ACCENT, svg.INK, 13,
              anchor="start")
    else:
        c.verdict(28, 400, True, "fits on the load side of this board")
    moves = any(str(v).startswith("Solar breaker at the far end") for k, v in r.answer.items()
                if k.startswith("way out"))
    c.text(28, 450, "Ways out: " + ("the solar breaker at the far end, " if moves else "") + "a smaller main, a "
           "supply-side tap, a power control system, another tie-in point.", 13, svg.SECONDARY)
    c.caption("One board's bus against the load-side rules. Not fault current or the utility's own rules.")
    return c.render()
