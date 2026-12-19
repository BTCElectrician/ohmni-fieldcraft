"""EV service capacity: how many chargers fit on an existing service or feeder. Built to
contracts/ev-service-capacity.md.

The existing side is the load-study calculator, run as it is: this module hands the `existing` block to load-study
unchanged (core._run, the same refusals, meter readers, hole rules, scale check and 220.87 arithmetic) and reads
back its existing load as counted (highest phase plus what the meter did not see, times 1.25), its limit, and its
verdict on the data. Nothing of load-study is copied here.

The new side is the chargers. Each counts as continuous load at 1.25 (believed to match 625.41 and 625.42): at its
nameplate in NEC 2017, at the larger of 7,200 VA or its nameplate in NEC 2023 (220.57), or at a restricted-access
setting where the edition keys one. Single-phase chargers are spread as evenly as the count allows over the pairs
of lines, and the highest line current is taken as phasors. With an energy management system the EV load is the
system's setpoint (625.42; 625.42(A), 750.30 and 220.70 in NEC 2023), worked here at the chosen minimum amps each
charger keeps while every one of them charges.

Answers: chargers that fit without management, chargers that fit with management, the setpoint the service can
take for the chargers wanted, and the service the chargers wanted would need without management. Doubt about the
meter data is MARGINAL with load-study's own reasons and what clears them. A failure stays a failure.
"""
from __future__ import annotations


from . import calc_load_study  # noqa: F401  registers load-study and its tables
from . import core, ev_common as ev
from . import local_codes, svg, tables
from .core import Result, fmt, need, phase_of, register
from .display import at_most, gap, half_up, pair

NAME = "ev-service-capacity"

_EX_VALS, _EX_TIMES = calc_load_study._EX_VALS, calc_load_study._EX_TIMES

EXAMPLE = {
    "existing": {
        "data_source": "recorder",
        "readings": _EX_VALS,
        "timestamps": _EX_TIMES,
        "units": "kW",
        "readings_cover": "total",
        "phase": 3,
        "volts": 480,
        "power_factor": 0.85,
        "service_or_feeder": "service",
        "rating_amps": 800,
        "conductor_ampacity_amps": 760,
        "phase_amps": [430, 445, 460],
        "clamp_time": "2026-07-16 15:00",
        "load_not_running_amps": 0,
        "onsite_generation_or_peak_shaving": "no",
    },
    "charger": {"kind": "level 2", "phase": 1, "volts": 208, "nameplate_input_amps": 40},
    "chargers_wanted": 30,
    "min_amps_per_charger": 16,
}

TALK = [
    "First the existing service, the same questions as a load study: whose meter made the data, the readings with "
    "their times (or the CSV, or twelve monthly bills), the units, the clamps on every phase with the time you read "
    "them, the service rating, and whether solar or a battery ran.",
    "What charger: Level 2 or DC fast, single-phase or three-phase, the voltage it is connected at, and the INPUT off "
    "its plate in amps, kVA, or kW with its power factor. For DC fast, the output kW too.",
    "Is the amp setting turned down and locked so only qualified people can change it? What is it set to?",
    "How many chargers does the owner want?",
    "Will there be an energy management system sharing the power? If so, the least amps each charger should keep "
    "while every one of them charges at once. 6 A is the least a charger takes; 16 A is a common floor.",
]

LS_NEW_KEYS = ("new_load_amps", "new_load_kva", "new_load_kw", "new_load_power_factor", "new_load_phase",
               "new_load_volts", "new_load_continuous")


def _a(x: float) -> str:
    """Amps to the tenth, a half rounded up, as load-study prints them."""
    return half_up(x, 1)


def _n(n: int) -> str:
    return f"{n} charger" + ("" if n == 1 else "s")


def _most(limit_room: float, per) -> int:
    """The most chargers whose counted line current stays within limit_room. per(n) rises with n."""
    if limit_room < -1e-9:
        return 0
    n = 0
    while n < 5000 and per(n + 1) <= limit_room + 1e-9:
        n += 1
    return n


@register(NAME, "How many EV chargers fit on an existing service or feeder: measured demand by the load-study "
          "rules (220.87) x 1.25, plus each charger at 1.25 as continuous load, with and without an energy "
          "management system.", EXAMPLE, TALK, contract=True)
def ev_service_capacity(inputs: dict) -> Result:
    raw_c = inputs.get("charger")
    if not isinstance(raw_c, dict):
        raise ValueError("Missing input: charger, the charger's plate as a set of named values (kind, phase, volts, "
                         "and its input). Ask for them. Do not guess.")
    c = ev.read_charger(raw_c, "charger.")
    wanted = int(need(inputs, "chargers_wanted", int, minimum=1, maximum=2000))
    min_amps = None
    if ev._given(inputs, "min_amps_per_charger"):
        min_amps = need(inputs, "min_amps_per_charger", float, minimum=ev.LEAST_AMPS, maximum=2000)
    raw_e = inputs.get("existing")
    if not isinstance(raw_e, dict):
        raise ValueError("Missing input: existing, the meter data for the service or feeder, as a set of named values "
                         "in the load-study calculator's own names (data_source, units, the readings, phase, volts, "
                         "service_or_feeder, rating_amps, the clamps, onsite_generation_or_peak_shaving). Ask for the "
                         "meter data. Do not guess.")
    sub = core._plain(raw_e.copy())
    for k in LS_NEW_KEYS:
        if k in sub:
            raise ValueError(f"Input 'existing.{k}' is not taken here: the new load is the chargers, and this "
                             "calculator puts them in. Leave it out.")
    if sub.get("phase") in (None, ""):
        raise ValueError("Missing input: existing.phase. Ask whether the service is single-phase or three-phase.")
    sys_phase = phase_of(sub.get("phase"), "existing.phase")
    try:
        sys_volts = need(sub, "volts", float, minimum=100, maximum=600)
    except ValueError as exc:
        raise ValueError(f"The existing service: {exc} The service voltage is line to line, 100 to 600.") from None

    r = Result(NAME, "EV chargers on an existing service", inputs, {})
    ev.edition_step(r)
    r.use_table("ev_continuous_load")
    r.use_table("continuous_load_factor")
    how = ev.placement(c, sys_phase, sys_volts)
    r.step("The charger", "as you gave it", f"{c['kind']}, {'three' if c['phase'] == 3 else 'single'}-phase, "
           f"{fmt(c['volts'])} V", c["how"])
    load = ev.counted_amps(r, c, "Each charger's input")
    va = ev.counted_va(r, c, load, "Each charger")
    r.step("Where it sits", "on the service's lines", ev.placement_words(how, c, sys_phase, sys_volts), how)
    ev.transformer_warning(r, ["the chargers"] if how.endswith("x") else [])

    def line(n: int, each_va: float) -> float:
        return ev.line_amps(sys_phase, sys_volts, [(n, each_va, how)])[0] if n else 0.0

    ev_wanted = line(wanted, va)
    _, _, spread = ev.line_amps(sys_phase, sys_volts, [(wanted, va, how)])
    r.step(f"{_n(wanted)}, no management", "each charger in turn on the lines carrying least, currents added "
           "as phasors; the highest line", spread, f"{_a(ev_wanted)} A")

    # ---- the existing side: load-study, run as it is
    def study(new_amps: float):
        """Load-study on the meter data with new_amps of continuous new load. Run once for each verdict: whether a
        total fits at the clamps' scale (a recorder reading a little under the clamps) depends on that total. The amps
        go in unrounded, so load-study's total is this calculator's own (up to load-study's 6,000 A ceiling)."""
        job = dict(sub, new_load_amps=min(new_amps, 6000.0), new_load_continuous="yes")
        try:
            return core._run("load-study", job)
        except ValueError as exc:
            raise ValueError(f"The existing service's data (load-study): {exc}") from None

    ls = study(ev_wanted)
    for t in ls.tables_used:
        r.use_table(t)
    side = ls.existing_side     # load-study's own values (calc_load_study.py, end of load_study)
    skip = {id(x) for x in side["new_load_steps"]}
    for s in ls.steps:
        if id(s) not in skip:
            r.step(s.label if s.label.startswith("Meter data") else f"Meter data: {s.label}", s.formula,
                   s.substitution, s.result)
    existing = float(side["existing_amps"])     # worked unrounded; printed to the tenth
    limit = float(side["limit_amps"])
    governs = side["limit_is"]
    carried = [x for x in ls.checks if x is not side["total_check"]]
    for x in carried:
        r.check(f"Meter data: {x.name}", x.passed, x.detail, state=x.state)

    def doubt_of(run) -> tuple:
        """(shaky, the reason) for a verdict on this load-study run: its MARGINAL meter checks, what it leaves to
        settle, its doubts on the data (one of which, the clamps' scale, turns on the run's own total)."""
        sd = run.existing_side
        items = [t[:1].lower() + t[1:] for t in dict.fromkeys(list(sd["to_settle"]) + list(sd["data_doubts"]))]
        marg = [x for x in run.checks if x is not sd["total_check"] and x.state == "marginal"]
        held = bool(sd["room_withheld"])
        why = "; ".join(x.detail[len("MARGINAL. "):].rstrip(".") if x.detail.startswith("MARGINAL. ")
                        else x.detail for x in marg)
        if held or items:
            why = (why + "; " if why else "") + (
                "load-study leaves the meter evidence open: " + "; ".join(items) if items else
                "load-study withholds the room left until the meter evidence and demand inputs are confirmed")
        return bool(marg) or held or bool(items), why

    doubt_u = doubt_of(ls)
    room = limit - existing
    r.step("Room left for chargers", "limit - existing, as load-study worked it", f"{fmt(limit)} - {half_up(existing, 2)}",
           f"{half_up(room, 2)} A" if room >= 0 else f"none: the existing load is over the limit by {gap(-room, 2)} A")

    # ---- without management
    cont = ev.CONT
    total_u = existing + cont * ev_wanted
    fit_u = _most(room, lambda n: cont * line(n, va))
    r.step("Chargers that fit, no management", "the most n with existing + 1.25 x (highest line of n chargers) at or "
           "under the limit", f"{half_up(existing, 2)} + 1.25 x line(n) <= {fmt(limit)}", f"{fit_u}")
    r.step(f"Total with {wanted}, no management", "existing + 1.25 x the chargers' highest line",
           f"{half_up(existing, 2)} + {fmt(cont)} x {half_up(ev_wanted, 2)}", f"{_a(total_u)} A")
    try:
        svc = tables.next_standard_ocpd(total_u)
        svc_words = f"{_a(total_u)} A, so the next standard service rating, {svc} A"
    except ValueError:
        svc = None
        svc_words = f"{_a(total_u)} A, more than the largest standard rating in this pack's list"
    r.use_table("standard_ocpd")
    big = ev.large_device_notes(r, svc, sys_phase, sys_volts, f"the {svc} A service {_n(wanted)} would need",
                                True) if svc else []
    r.step(f"Service {_n(wanted)} would need, no management", "the total, then the next standard rating, with "
           "conductors to match", f"{_a(total_u)} A", svc_words)

    def state_of(total: float, doubt: tuple) -> tuple:
        shown, shown_limit = _a(total), fmt(limit)
        a, b = float(shown.replace(",", "")), float(shown_limit.replace(",", ""))
        if total != limit and (a == b or (a > b) != (total > limit)):
            shown, shown_limit = pair(total, limit, 1)     # never equal, never in the wrong order
        said = f"{shown} A against the {shown_limit} A {governs}."
        if total > limit + 1e-9:
            return "fail", f"{said} Over by {gap(total - limit)} A."
        if doubt[0]:
            return "marginal", (f"MARGINAL. {said} Fits by {gap(limit - total)} A on the meter data as worked; "
                                f"{doubt[1]}")
        return "pass", f"{said} {gap(limit - total)} A under."

    st, detail = state_of(total_u, doubt_u)
    r.check(f"{_n(wanted)}, no management, against the limit", st != "fail", detail, state=st)

    # ---- with management
    fit_m = None
    total_m = None
    r.use_table("ev_load_management")
    ed = ev.edition()
    pointer = tables.TABLES["ev_load_management"]["values"][f"pointer, NEC {ed}"]
    setpoint = max(room, 0.0) / cont
    one_amp = line(wanted, c["div"])     # highest line current per amp each charger draws, all charging at once
    each_at_set = setpoint / one_amp if one_amp else 0.0
    # The counts and the setpoint fill the room: load-study run at the setpoint says whether they stand if the
    # recorder reads under the clamps.
    doubt_c = doubt_of(study(setpoint)) if setpoint > 0 else doubt_u
    r.step("Largest energy management setpoint", f"room / 1.25: the EV load the system lets through counts as "
           f"continuous load ({pointer}, NEC {ed})", f"{half_up(max(room, 0.0), 2)} / {fmt(cont)}",
           f"{at_most(setpoint)} A at most")
    r.step(f"Each of {_n(wanted)} at that setpoint", "setpoint / the highest line current per amp of charging",
           f"{at_most(setpoint, 2)} / {fmt(one_amp, 3)}", f"{at_most(min(each_at_set, load))} A each"
           + (" (all of the charger's own input: management not needed)" if each_at_set >= load else ""))
    if min_amps is not None:
        if min_amps > load + 1e-9:
            raise ValueError(f"min_amps_per_charger, {fmt(min_amps)} A, is over the charger's own {fmt(load)} A. The "
                             "minimum each charger keeps under management has to be at or under what it draws.")
        va_min = min_amps * c["div"]
        ev_min = line(wanted, va_min)
        total_m = existing + cont * ev_min
        fit_m = _most(room, lambda n: cont * line(n, va_min))
        r.step(f"{_n(wanted)} managed at {fmt(min_amps)} A each", "the least the system must let through: "
               "the highest line with every charger at the minimum, x 1.25", f"{half_up(existing, 2)} + {fmt(cont)} x "
               f"{half_up(ev_min, 2)}", f"{_a(total_m)} A")
        r.step(f"Chargers that fit, managed at {fmt(min_amps)} A", "the most n with existing + 1.25 x (highest line "
               "of n chargers at the minimum) at or under the limit", "", f"{fit_m}")
        st_m, detail_m = state_of(total_m, doubt_of(study(ev_min)))
        r.check(f"{_n(wanted)} managed at {fmt(min_amps)} A each, against the limit", st_m != "fail", detail_m,
                state=st_m)
    if doubt_c[0]:
        r.check("Charger counts on the meter data as worked", True,
                f"MARGINAL. The counts and the setpoint stand on the existing load as load-study worked it; "
                f"{doubt_c[1]}", state="marginal")
    local_codes.uses(services=True, circuit="power")

    # ---- answer
    failed = [x.name for x in r.checks if x.state == "fail"]
    marginal = [x.name for x in r.checks if x.state == "marginal"]
    tail = " (MARGINAL: see the meter data)" if marginal else ""
    one = wanted == 1
    if fit_u >= wanted:
        head = ("The 1 charger fits" if one else f"All {wanted} chargers fit") + f" with no management ({fit_u} would)"
    else:
        head = ("The 1 charger does not fit" if one else f"{fit_u} of the {wanted} chargers fit") + " with no management"
    if fit_m is not None:
        if fit_m >= wanted:
            head += f"; {'it fits' if one else f'all {wanted} fit'} managed at {fmt(min_amps)} A"
        else:
            head += f"; {'it does not fit' if one else f'{fit_m} fit'} managed at {fmt(min_amps)} A"
        head += "" if one else " each"
    if room <= 0:
        head = (f"No chargers fit: the existing load as counted, {_a(existing)} A, already uses the {fmt(limit)} A "
                f"{governs}")
    r.answer["answer"] = head + tail
    if marginal:
        r.answer["MARGINAL"] = "; ".join(marginal)
    if failed:
        r.answer["FAILED"] = "; ".join(failed)
    r.answer["fit with no management"] = _n(fit_u)
    if fit_m is not None:
        r.answer["fit with management"] = f"{_n(fit_m)} at {fmt(min_amps)} A each"
    else:
        r.answer["fit with management"] = ("not worked: give min_amps_per_charger, the least each charger keeps while "
                                           "all charge")
    every = "it" if one else f"all {wanted}"
    r.answer["energy management setpoint"] = (f"{at_most(setpoint)} A at most on the service lines, about "
                                              f"{at_most(min(each_at_set, load))} A each with {every} charging")
    if each_at_set < ev.LEAST_AMPS:
        r.answer["energy management setpoint"] += (f", under the {fmt(ev.LEAST_AMPS)} A a charger needs to charge at "
                                                   "all" + ("" if one else f": not all {wanted} can charge at once"))
    r.answer[f"service {_n(wanted)} " + ("need" if wanted > 1 else "needs") + ", no management"] = svc_words
    r.answer["each charger counted"] = (f"{fmt(va)} VA" + (f" ({_a(load)} A input)" if va > load * c['div'] + 1e-6
                                                           else f", {_a(load)} A input")
                                        + ", x 1.25 as continuous load")
    r.answer["existing load"] = (f"{_a(existing)} A as counted (load-study: highest phase, plus any load not "
                                "running, x 1.25)")
    r.answer["limit"] = f"{fmt(limit)} A, the {governs}"
    for key in ("peak", "highest phase", "scale", "recording", "holes", "Chicago"):
        if key in ls.answer:
            r.answer[f"meter data: {key}"] = ls.answer[key]
    r.answer["not checked"] = ("Branch circuits (run ev-branch-circuit), feeders to charger panels, fault current, the "
                               "utility's transformer and its rules for added load, and the neutral"
                               + "".join(f"; {x}" for x in big) + ".")

    # ---- warnings
    for w in ls.warnings:
        if w != calc_load_study.NOT_DONE and not w.startswith("The single-phase new load"):
            r.warn(f"Meter data: {w}")
    r.warn("Each charger is counted at 1.25 as continuous load. Without an energy management system no demand factor "
           "applies: every charger counts in full, even if they never all run together.")
    r.warn(f"An energy management system used this way has to be the kind the code accepts ({pointer}, NEC {ed}), "
           "with its setpoint set by qualified people and kept from being raised. Get the setpoint and the system's "
           "listing on the drawings.")
    if how in ("ll", "llx") and sys_phase == 3:
        r.warn("Single-phase chargers are taken as spread as evenly as the count allows over the three pairs of lines. "
               "Put that on the panel schedule. Piled on one pair, the highest line runs higher than this.")
    r.warn("The utility has its own rules for added load and new service capacity. Call them before you promise "
           "the owner a count.")
    r.warn("Every EV code value here is from memory and unverified: section numbers, the 1.25 and the 7,200 VA are "
           "believed to match your book. Check them.")
    r.figure_svg = _figure(wanted, existing, limit, governs, cont * ev_wanted, total_u, fit_u,
                           None if total_m is None else total_m - existing, total_m, fit_m, min_amps, failed,
                           marginal)
    return r


def _figure(wanted, existing, limit, governs, ev_u, total_u, fit_u, ev_m, total_m, fit_m, min_amps, failed,
            marginal) -> str:
    cv = svg.Canvas(900, 560, "EV chargers on an existing service",
                    f"{_n(wanted)} wanted. Existing load as counted {_a(existing)} A, limit {fmt(limit)} A "
                    f"({governs})")
    x0, w = 220, 560
    top = max(limit, total_u, total_m or 0.0) * 1.08
    sx = w / top
    rows = [("Existing", existing, 0.0, None)]
    rows.append((f"+ {wanted}, no management", existing, ev_u, total_u))
    if total_m is not None:
        rows.append((f"+ {wanted}, managed {fmt(min_amps)} A", existing, ev_m, total_m))
    y = 140
    for label, ex, add, total in rows:
        cv.text(x0 - 12, y + 24, label, 14, svg.INK, "end", "600")
        cv.rect(x0, y, ex * sx, 36, svg.INK, "none", 0)
        if add:
            over = total > limit + 1e-9
            cv.rect(x0 + ex * sx, y, add * sx, 36, svg.RISK if over else svg.ACCENT, "none", 0)
            tx = x0 + (ex + add) * sx + 8
            if tx - 78 < x0 + limit * sx < tx + 70:      # keep the number off the limit line
                tx = x0 + limit * sx + 8
            cv.text(tx, y + 24, f"{_a(total)} A", 14, svg.RISK if over else svg.INK, "start", "700")
        else:
            cv.text(x0 + ex * sx + 8, y + 24, f"{_a(ex)} A", 14, svg.INK, "start", "700")
        y += 80
    lx = x0 + limit * sx
    cv.line(lx, 120, lx, y - 20, svg.INK, 2, dash="6 4")
    cv.text(lx, 112, f"{fmt(limit)} A limit", 13, svg.INK, "middle", "700")
    cv.legend(x0, y + 10, [(svg.INK, "existing, x 1.25 (load-study)"), (svg.ACCENT, "chargers, x 1.25"),
                           (svg.RISK, "over the limit")])
    ty = 470
    cv.tag(60, ty, f"No management: {fit_u} fit", svg.ACCENT_TINT, svg.ACCENT, svg.INK, 14, anchor="start")
    if fit_m is not None:
        cv.tag(330, ty, f"Managed at {fmt(min_amps)} A: {fit_m} fit", svg.ACCENT_TINT, svg.ACCENT, svg.INK, 14,
               anchor="start")
    if marginal and not failed:
        cv.text(840, ty + 4, "MARGINAL", 14, svg.SECONDARY, "end", "700")
    cv.caption("Highest line current as counted, against the service limit. Chargers spread evenly. Not the utility "
               "transformer.")
    return cv.render()
