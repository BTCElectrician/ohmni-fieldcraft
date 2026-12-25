"""ESS interconnection: solar and a battery on one panel or switchboard bus, what fits and the ways out.

Built to contracts/ess-interconnection.md. Every solar inverter and every battery inverter on the bus counts at
125 percent of its rated output current. That figure plus the breaker that protects the bus is compared with the
bus (100 percent), with 120 percent of the bus when the source breakers sit at the far end from the main, and the
sum of every breaker but the main is compared with the bus. A power control system setting counts in place of the
inverters it controls (NEC 2020 and later), at 125 percent like an inverter's output current. The bus arithmetic
and the ways-out numbers are interconnection_common's, shared with pv-interconnection; the source rows, the supply
side and the backup panel are this calculator's own.
"""
from __future__ import annotations

from . import chicago, core, svg, tables
from . import interconnection_common as ic
from .core import Result, fmt, need, register, article
from .display import never_zero, side_by_side

tables.TABLES.setdefault("ess_common_bus_ratings", {
    "basis": "product",
    "believed_to_match": "Not a code value. Common panelboard and switchboard bus ratings in amps, from makers' "
                         "catalogs, used only to name the next bus size worth asking the supplier about. The gear "
                         "you can buy is what the supplier quotes",
    "values": {"ratings": [100, 125, 150, 200, 225, 250, 400, 600, 800, 1000, 1200, 1600, 2000, 2500, 3000, 4000,
                           5000, 6000]},
})

EXAMPLE = {
    "busbar_amps": 800,
    "main_amps": 800,
    "sources_at_opposite_end": "yes",
    "center_fed": "no",
    "sources": [
        {"kind": "solar", "name": "PV inverters", "output_amps": 48, "count": 2, "breaker_amps": 60},
        {"kind": "battery", "name": "Battery inverter", "output_amps": 60, "count": 1, "breaker_amps": 80},
    ],
}

TALK = [
    "What's the bus rating of the panel or switchboard the solar and battery land in, in amps? Read it off the "
    "label inside the door, not the main breaker.",
    "What protects that bus: the main breaker, or for a main-lug board the breaker upstream that feeds it? How many "
    "amps?",
    "List every inverter that lands on this bus: solar, battery, or a hybrid that does both. For each, the rated "
    "maximum continuous output current in amps off its nameplate or data sheet, and how many of them.",
    "What breaker does each inverter land on, in amps?",
    "Are the solar and battery breakers at the far end of the bus from the main? Yes, no, or you don't know.",
    "Is the board center fed (the main in the middle of the bus, not at one end)? If so, is it in a dwelling unit?",
    "Is there a power control system that holds the inverters' combined current at this bus? If so, what is the "
    "current setting in amps, and which inverters does it control?",
    "If you add up every breaker in the board except the main, solar and battery breakers included, what do you get?",
    "Does a hybrid inverter feed a backup (critical loads) panel? If so: that panel's bus rating, the breaker that "
    "protects it, the inverter's backup output current, and its grid pass-through rating.",
    "Is this on the load side of the service disconnect, or tapped on the supply side?",
]

KINDS = {"solar": "solar", "pv": "solar", "photovoltaic": "solar", "battery": "battery", "storage": "battery",
         "ess": "battery", "energy storage": "battery", "hybrid": "hybrid", "multimode": "hybrid",
         "multi-mode": "hybrid", "hybrid inverter": "hybrid", "multimode inverter": "hybrid"}
CONNECTIONS = {"load side": "load side", "load": "load side", "bus": "load side", "panel": "load side",
               "backfed breaker": "load side", "supply side": "supply side", "supply": "supply side",
               "line side": "supply side", "line side tap": "supply side", "supply side tap": "supply side",
               "service tap": "supply side"}


def _row(row, i: int, key: str, kind=float, **limits):
    """need() on one source row, with the row named in the message."""
    try:
        return need(row, key, kind, **limits)
    except ValueError as exc:
        raise ValueError(f"Source row {i + 1}: {exc}") from None


def _amps_text_guard(value, where: str) -> None:
    """A power figure typed where the rated output current belongs (rule 17)."""
    if isinstance(value, str) and "kw" in value.lower().replace(" ", ""):
        raise ValueError(f"{where} is given as {value!r}, which is power. The rule counts the inverter's rated "
                         "maximum continuous output current in amps, printed on its nameplate and data sheet. kW "
                         "divided by volts runs a little low, so read the amps.")


def _sources(inputs, pcs_given: bool) -> list:
    raw = inputs.get("sources")
    if not isinstance(raw, list) or not raw:
        raise ValueError("Missing input: sources. List every solar, battery or hybrid inverter on this bus with its "
                         "rated output current in amps and how many. Ask the user. Do not guess.")
    rows = []
    for i, row in enumerate(raw):
        if not isinstance(row, dict):
            raise ValueError(f"Source row {i + 1} has to be a set of named values: kind, output_amps, count.")
        word = row.get("kind")
        if word in (None, ""):
            raise ValueError(f"Missing input: sources[{i}].kind. Solar, battery, or hybrid? Ask the user.")
        kind = KINDS.get(str(word).strip().lower())
        if kind is None:
            raise ValueError(f"Source row {i + 1}: kind {word!r} is not one this calculator reads. Say solar, "
                             "battery, or hybrid (a multimode inverter that does both).")
        _amps_text_guard(row.get("output_amps"), f"Source row {i + 1} output_amps")
        out = _row(row, i, "output_amps", minimum=1, maximum=2000)
        count = _row(row, i, "count", int, minimum=1, maximum=200)
        brk = _row(row, i, "breaker_amps", minimum=10, maximum=6000) if row.get("breaker_amps") not in (None, "") \
            else None
        name = str(core.name_text(row.get("name"), f"sources[{i}].name") or "").strip() or f"{kind} {i + 1}"
        name = core.worksheet_line(name)[:40]
        controlled = None
        if "pcs_controlled" in row and row.get("pcs_controlled") not in (None, ""):
            controlled = core.yes_no(row["pcs_controlled"], f"sources[{i}].pcs_controlled")
        if pcs_given and controlled is None:
            raise ValueError(f"Missing input: sources[{i}].pcs_controlled. A power control system setting was given. "
                             "Does it control this inverter, yes or no? Ask the user.")
        if not pcs_given and controlled:
            raise ValueError(f"Source row {i + 1} says the power control system controls it, but no pcs_amps was "
                             "given. Give the PCS current setting in amps, or take the yes off.")
        rows.append({"kind": kind, "name": name, "out": out, "count": count, "breaker": brk,
                     "controlled": bool(controlled)})
    return rows


def _connection(inputs) -> str:
    raw = inputs.get("connection")
    if raw in (None, ""):
        return ""
    word = str(raw).strip().lower().replace("-", " ")
    if "feeder" in word:
        s17, s20, s23 = ic.all_sections()
        raise ValueError(f"A connection on a feeder or a tap ({s17['feeders and taps']} in NEC 2017, "
                         f"{s20['feeders and taps']} in 2020, {s23['feeders and taps']} in 2023) is not worked here. "
                         "This calculator works a bus. Work the panel or switchboard bus the feeder lands in, and "
                         "check the feeder's own ampacity on its own.")
    if word not in CONNECTIONS:
        raise ValueError(f"Input 'connection' is {raw!r}. Say load side (a backfed breaker on the bus) or supply "
                         "side (tapped ahead of the service disconnect).")
    return CONNECTIONS[word]


def _bus_rating_up(amps: float):
    for b in tables.TABLES["ess_common_bus_ratings"]["values"]["ratings"]:
        if b >= amps - 1e-9:
            return b
    return None


def _a(x: float) -> str:
    return f"{fmt(x, 1)} A"


def _over(x: float) -> str:
    """An overage: never printed as 0 A when it is not zero."""
    return f"{never_zero(x, fmt(x, 1))} A"


@register("ess-interconnection",
          "Solar and a battery on one panel or switchboard: what counts against the bus (125 percent of every "
          "inverter's output, or the power control system setting), the 100 percent, 120 percent and sum options, "
          "a supply-side tap, the backup panel a hybrid inverter feeds, and the ways out when it does not fit.",
          EXAMPLE, TALK, contract=True)
def calculate(inputs: dict) -> Result:
    edition = tables.active_edition()
    sec = ic.sections(edition)
    pcs_given = inputs.get("pcs_amps") not in (None, "")
    bus = need(inputs, "busbar_amps", minimum=30, maximum=6000)
    main = need(inputs, "main_amps", minimum=15, maximum=6000)
    connection = _connection(inputs)
    pcs = need(inputs, "pcs_amps", minimum=1, maximum=6000) if pcs_given else None
    rows = _sources(inputs, pcs_given)
    far = core.yes_no(inputs["sources_at_opposite_end"], "sources_at_opposite_end") \
        if inputs.get("sources_at_opposite_end") not in (None, "") else None
    center_fed = core.yes_no(inputs["center_fed"], "center_fed") if inputs.get("center_fed") not in (None, "") \
        else None
    dwelling = core.yes_no(inputs["dwelling_unit"], "dwelling_unit") \
        if inputs.get("dwelling_unit") not in (None, "") else False
    sum_breakers = need(inputs, "sum_of_breakers_amps", minimum=1, maximum=100000) \
        if inputs.get("sum_of_breakers_amps") not in (None, "") else None
    supply = connection == "supply side"
    service = svc_cond = tap_ocpd = None
    for key in ("service_amps", "service_conductor_ampacity_amps", "supply_side_ocpd_amps"):
        if not supply and inputs.get(key) not in (None, ""):
            raise ValueError(f"Input '{key}' is read only on a supply-side connection. Set connection to supply "
                             "side, or take it out.")
    if not supply and center_fed is None:
        raise ValueError("Missing input: center_fed. Is the board center fed (the main in the middle of the bus)? "
                         "Yes or no. A center-fed board outside a dwelling unit does not get the 120 percent option, "
                         "so this calculator does not assume. Ask the user.")
    if supply:
        service = need(inputs, "service_amps", minimum=30, maximum=6000)
        svc_cond = need(inputs, "service_conductor_ampacity_amps", minimum=30, maximum=12000)
        tap_ocpd = need(inputs, "supply_side_ocpd_amps", minimum=15, maximum=6000)
    backup = inputs.get("backup_panel")
    if backup is not None and not isinstance(backup, dict):
        raise ValueError("Input 'backup_panel' has to be a set of named values: busbar_amps, main_amps, "
                         "inverter_backup_amps, and optional pass_through_amps, solar_output_amps, "
                         "solar_at_opposite_end.")

    r = Result("ess-interconnection", "Solar and battery on one bus", {}, {})
    k125, _ = ic.factors()
    r.use_table(ic.FACTORS)
    r.use_table(ic.SECTIONS)
    pcs_rule = edition >= 2020
    r.step("Code edition for this run", "the edition's section numbers are used on every line below",
           f"NEC {edition}", f"load-side bus rule {sec['load side']}; supply side {sec['supply side']}; power "
           f"control system {sec['power control']}")
    if not connection:
        r.step("Where the sources connect", "not said, so the load side (a backfed breaker on the bus) is worked: "
               "that is the check that can stop a job", "connection not given", "load side")
        connection = "load side"

    # ---- what each source puts on the bus
    total = unctrl = ctrl = 0.0
    for row in rows:
        amps = row["out"] * row["count"]
        row["amps"] = amps
        total += amps
        if row["controlled"]:
            ctrl += amps
        else:
            unctrl += amps
        r.step(f"{row['name']} ({row['kind']}): rated output current", "output current x how many",
               f"{fmt(row['out'])} A x {row['count']}", _a(amps))
    full = ic.counted(total)
    r.step("Every inverter at 125 percent", f"1.25 x total output current ({sec['output current']})",
           f"1.25 x {fmt(total, 1)} A", _a(full))

    # ---- each inverter's own breaker: the overcurrent device rule (705.30 from 2020). In 2017 one section, 705.60(B),
    # held both the output current and the device rating; the 2017 "source breaker" pointer, 690.9(B), is solar's own.
    brk_sec = sec["source breaker"] if edition >= 2020 else sec["output current"]
    for row in rows:
        if row["breaker"] is None:
            continue
        need_brk = k125 * row["out"]
        name = f"{row['name']} breaker carries its inverter"
        if row["breaker"] + 1e-9 < need_brk:
            r.check(name, False, f"{fmt(row['breaker'])} A is under 1.25 x {fmt(row['out'])} A = {fmt(need_brk, 1)} A "
                                 f"({brk_sec}). Use the next standard size at or over "
                                 f"{fmt(need_brk, 1)} A, or the size the inverter maker lists.")
        elif row["breaker"] > 3 * need_brk and row["breaker"] >= 30:
            r.check(name, True, f"MARGINAL. {fmt(row['breaker'])} A is more than three times 1.25 x "
                                f"{fmt(row['out'])} A. Check that {fmt(row['out'])} is the output current in amps "
                                "and not kW, and that the breaker is the one the inverter maker allows.")
        else:
            r.check(name, True, f"{fmt(row['breaker'])} A is at least 1.25 x {fmt(row['out'])} A = "
                                f"{fmt(need_brk, 1)} A ({brk_sec}).")

    # ---- the power control system
    heavy = full
    pcs_note = ""
    if pcs is not None:
        if ctrl <= 0:
            raise ValueError("A power control system setting was given, but no source row says it is controlled. "
                             "Say which inverters it controls (pcs_controlled yes), or take pcs_amps out.")
        if ic.pcs_over_output(pcs, ctrl):
            raise ValueError(f"The PCS setting, {fmt(pcs)} A, is more than the {fmt(ctrl, 1)} A of output from the "
                             "inverters it controls. A setting over their output limits nothing. Read the setting "
                             "back, and which inverters it controls, and ask.")
        heavy = ic.counted(unctrl, pcs)
        r.step("Counted against the bus with the PCS", "1.25 x uncontrolled output + 1.25 x PCS setting (the setting "
               "counts like an inverter's output current)", f"1.25 x {fmt(unctrl, 1)} + 1.25 x {fmt(pcs)}",
               _a(heavy))
        if pcs_rule:
            pcs_note = (f"The PCS setting counts in place of the inverters it controls ({sec['power control']}), "
                        "and this pack counts it at 125 percent in the bus options, the same as an inverter's "
                        "output current. Believed to match; check your book. The power control section's own "
                        "method, which works from the bus's monitored current, can allow more: that needs the "
                        "engineer's design and the PCS maker's data.")
        else:
            pcs_note = ("NEC 2017 has no power control system rule (it first appears in NEC 2020, 705.13). On a "
                        "2017 job the inverters count at full output unless the inspector accepts the PCS.")
            r.step("Power control system on an NEC 2017 job", "no rule in this edition credits it", "",
                   f"full output counted: {_a(full)}")
        r.warn(pcs_note + " The PCS has to be listed for the purpose and its setting locked so only qualified "
               "people can change it. Get the setting in writing from the commissioning record.")
    code_heavy = heavy if pcs_rule else full

    # ---- bus protected at or under its rating
    if not ic.fits(main, bus):
        r.check("Bus protected at its rating", False, f"The {fmt(main)} A main is over the {fmt(bus)} A bus. The bus "
                "is not protected before any source is added. Fix that first.")
    else:
        r.check("Bus protected at its rating", True, f"The {fmt(main)} A main is at or under the {fmt(bus)} A bus.")

    answers = {}
    options = []
    ways = []
    if not supply:
        # a center-fed board in a dwelling takes the sources at either end; elsewhere they have to be at the far end
        allow120 = ic.allows_120(far, center_fed, dwelling)
        board = ic.busbar(bus, main, code_heavy, allow120)
        lim100, lim120 = board.lim100, board.lim120
        if center_fed and not dwelling:
            r.step("Center-fed board", f"the 120 percent option on a center-fed board is for dwellings only "
                   f"({sec['center fed']})", "center fed, not a dwelling unit" if inputs.get("dwelling_unit")
                   not in (None, "") else "center fed; dwelling_unit not given, so taken as no (the safe side)",
                   "120 percent not counted")
        elif center_fed and dwelling:
            r.step("Center-fed board in a dwelling", f"120 percent with the sources at {sec['center fed ends']} "
                   f"({sec['center fed']})", "", "120 percent counted")
        elif far is None:
            r.step("Where the source breakers sit", "not said, so the 120 percent option is not counted",
                   "sources_at_opposite_end not given", "100 percent and sum only")
        elif not far:
            r.step("Where the source breakers sit", "not at the far end from the main, so the 120 percent option "
                   "is not counted", "sources_at_opposite_end no", "100 percent and sum only")

        r.step(f"100 percent option ({sec['100 percent']})", "main + counted current against the bus",
               f"{fmt(main)} + {fmt(code_heavy, 1)} against {fmt(bus)}", _a(main + code_heavy))
        r.step(f"120 percent option ({sec['120 percent']})", "main + counted current against 1.2 x bus",
               f"{fmt(main)} + {fmt(code_heavy, 1)} against 1.2 x {fmt(bus)} = {fmt(lim120, 1)}",
               _a(main + code_heavy) + ("" if allow120 else
                                        " (not counted: not allowed on a center-fed board outside a dwelling unit)"
                                        if center_fed else " (not counted: breakers not at the far end)"))
        sum_fit = None
        if sum_breakers is not None:
            sum_fit = ic.sum_fits(sum_breakers, bus)
            r.step(f"Sum of breakers option ({sec['sum']})", "every breaker but the main, sources included, against "
                   "the bus", f"{fmt(sum_breakers)} against {fmt(bus)}", "fits" if sum_fit else "over")
            given = sum(row["breaker"] * row["count"] for row in rows if row["breaker"] is not None)
            if all(row["breaker"] is not None for row in rows) and given > sum_breakers + 1e-9:
                raise ValueError(f"sum_of_breakers_amps is {fmt(sum_breakers)} A, but the source breakers alone add "
                                 f"to {fmt(given)} A. The sum has to include the solar and battery breakers. "
                                 "Read it back and ask.")

        # The verdict: a clean pass is earned at the heavy end (rule 33).
        fit100, fit120 = board.fit100, board.fit120
        clean = fit100 or fit120 or bool(sum_fit)
        pcs_2017 = not pcs_rule and pcs is not None and ic.busbar(bus, main, heavy, allow120).fits
        far_would = (not allow120) and ic.fits(main + code_heavy, lim120) and not center_fed
        name = "Sources on the bus"
        by = [w for w, ok in (("100 percent", fit100), ("120 percent", fit120), ("sum of breakers", sum_fit)) if ok]
        if clean:
            r.check(name, True, f"Fits by the {' and the '.join(by)} option. Counted {_a(code_heavy)} with "
                                f"{article(fmt(main))} A main on the {fmt(bus)} A bus.")
            verdict = f"Fits on this bus by the {' and the '.join(by)} option."
        elif pcs_2017:
            r.check(name, True, f"MARGINAL. Fits with the PCS setting counted ({_a(heavy)} at 125 percent), but "
                                "NEC 2017 has no power control system rule, so at full output it does not "
                                f"({_a(main + full)}). Get the inspector's acceptance of the PCS in writing.")
            verdict = "Fits only if the inspector accepts the power control system. Get it in writing."
        elif far_would and far is None:
            r.check(name, True, f"MARGINAL. Fits by the 120 percent option only if the source breakers sit at the far "
                                f"end of the bus from the main ({_a(main + code_heavy)} against "
                                f"{fmt(lim120, 1)} A). Look at where they are.")
            verdict = "Fits only if the solar and battery breakers sit at the far end of the bus from the main."
        else:
            over = main + code_heavy - (lim120 if allow120 else lim100)
            shown, lim = side_by_side(main + code_heavy, lim120 if allow120 else lim100, fmt(main + code_heavy, 1),
                                      fmt(lim120 if allow120 else lim100, 1))
            r.check(name, False, f"Does not fit. {shown} A against {lim} A, over by {_over(over)}."
                                 + ("" if sum_breakers is not None else " The sum option was not worked: give the sum "
                                    "of every breaker but the main."))
            verdict = "Does not fit on this bus as it is."
        answers["verdict"] = verdict
        answers["counted against the bus"] = (f"{_a(full)}: 125 percent of {fmt(total, 1)} A of inverter output"
                                              + (f" ({_a(heavy)} with the PCS setting at 125 percent)"
                                                 if pcs is not None else ""))
        options.append(f"100 percent: {_a(main + full)} against the {fmt(bus)} A bus"
                       + (" fits" if ic.fits(main + full, lim100) else f", over by {_over(main + full - lim100)}"))
        if center_fed and not dwelling:
            options.append("120 percent: not allowed on a center-fed board outside a dwelling unit")
        elif allow120 or far_would:
            at = f"sources at {sec['center fed ends']}" if center_fed else "source breakers at the far end"
            options.append(f"120 percent, {at}: {_a(main + full)} against {_a(lim120)}"
                           + (" fits" if ic.fits(main + full, lim120) else f", over by {_over(main + full - lim120)}"))
        else:
            options.append(f"120 percent: needs the source breakers at the far end; {_a(main + full)} against "
                           f"{_a(lim120)}")
        if pcs is not None:
            options.append(f"with the power control system setting at 125 percent: {_a(main + heavy)} against "
                           f"{_a(lim120 if allow120 else lim100)}")
        options.append("sum of breakers: " + ("not worked; give the sum of every breaker but the main"
                                              if sum_breakers is None else
                                              f"{fmt(sum_breakers)} A against the {fmt(bus)} A bus "
                                              + ("fits" if sum_fit else "is over")))
        answers["options"] = "; ".join(options)

        # ---- ways out, worked on the inverters' full output so they read the same in every edition; the smaller
        # main is worked on the power control setting at 125 percent when one is given, as the solar check does
        if not clean or (pcs is not None):
            # A center-fed board outside a dwelling has the 100 percent option only (with the sum).
            can120 = ic.allows_120(True, center_fed, dwelling)
            way = ic.ways_out(bus, main, full, can120)
            where = (", breakers at the far end" if not center_fed else "") if can120 else ", on the 100 percent option"
            pct = "120 percent" if can120 else "100 percent"
            if not allow120 and ic.fits(main + full, lim120) and not center_fed:
                ways.append("Move the solar and battery breakers to the far end of the bus from the main, with the "
                            "warning label, and the 120 percent option fits")
            new_main = (ic.ways_out(bus, main, heavy, can120) if pcs is not None else way).smaller_main
            r.use_table("standard_ocpd")
            main_way = None
            if new_main is not None and new_main >= 15 and new_main < main:
                main_way = (f"Lower the main to {new_main} A{where}"
                            + (", with the power control system at its setting," if pcs is not None else
                               "," if where else "")
                            + " if a load calculation shows the building fits under it")
                ways.append(main_way)
            p_max = way.max_source_amps
            if p_max + 1e-9 >= total:
                # A setting at or over the inverters' full output limits nothing (the same reason a setting over
                # the controlled output is refused above): the board's fix here is not a power control system.
                pass
            elif p_max >= 1:
                ways.append(f"A power control system holding the inverters to {fmt(p_max, 1)} A or less at this "
                            f"bus{where} (NEC 2020 and later; on an NEC 2017 job only if the inspector accepts it)")
            else:
                ways.append(f"No power control setting fits: the main alone fills {pct} of the bus")
            b_min = way.min_bus
            b_up = _bus_rating_up(max(b_min, main))
            r.use_table("ess_common_bus_ratings")
            if b_up is not None and b_up > bus:
                ways.append(f"A bus of {b_up} A or more (at least {_a(b_min)}{where})")
            ways.append("Tap on the supply side of the service disconnect, where the bus does not carry the "
                        "sources; it has its own service checks and needs the utility's approval")
            if sum_breakers is None:
                ways.append(f"If every breaker but the main adds up to {fmt(bus)} A or less, the sum option fits: "
                            "give that sum")
            if not clean:
                answers["ways out"] = "; ".join(ways)
            for w in ways:
                r.step("A way out", "worked on the power control setting at 125 percent" if (w == main_way and pcs
                       is not None) else "worked on the inverters' full output", "", w)
    else:
        # ---- supply side: the bus does not carry the sources
        r.step("Supply-side connection", "the bus does not carry the sources; the service does",
               f"{sec['supply side']}", "bus options not worked")
        out_counted = (unctrl + pcs) if (pcs is not None and pcs_rule) else total
        name = "Supply-side connection against the service"
        if edition < 2020:
            ok = tap_ocpd <= service + 1e-9
            r.step(f"Supply-side limit, NEC 2017 ({sec['supply side']})", "the source disconnect's rating against "
                   "the service rating", f"{fmt(tap_ocpd)} A against {fmt(service)} A", "fits" if ok else "over")
            detail = f"The {fmt(tap_ocpd)} A source disconnect against the {fmt(service)} A service."
        else:
            ok = out_counted <= svc_cond + 1e-9
            r.step(f"Supply-side limit ({sec['supply side']})", "sources' continuous output current (PCS setting "
                   "where it controls them) against the service conductors' ampacity",
                   f"{fmt(out_counted, 1)} A against {fmt(svc_cond)} A", "fits" if ok else "over")
            detail = f"{_a(out_counted)} of source output against {fmt(svc_cond)} A of service conductor."
        r.check(name, ok, detail if ok else detail + " Over: the service is too small for these sources.")
        tap_need = k125 * out_counted
        tap_ok = tap_ocpd + 1e-9 >= tap_need
        r.check("Supply-side disconnect carries the sources", tap_ok,
                f"{fmt(tap_ocpd)} A against 1.25 x {fmt(out_counted, 1)} A = {fmt(tap_need, 1)} A.")
        r.warn("A supply-side tap has its own rules: the tap conductors, the disconnect and its fuse or breaker "
               "within a short distance of the tap, the connection method the gear maker allows, and the utility's "
               "own approval. Read the supply-side section of Article 705 in your book and the utility's "
               "interconnection rules.")
        answers["verdict"] = ("Fits on the supply side." if ok and tap_ok else
                              "Does not fit on the supply side as it is.")
        answers["counted against the service"] = _a(out_counted)

    # ---- the backup (critical loads) panel a hybrid inverter feeds
    if backup is not None:
        answers["backup panel"] = _backup(r, backup, sec, brk_sec, k125)

    # ---- battery disconnect, labels, and what is not worked
    if any(row["kind"] in ("battery", "hybrid") for row in rows):
        r.step("Battery disconnect", "the edition's section for the energy storage system disconnect",
               f"NEC {edition}", sec["ess disconnect"])
        r.warn(f"The battery needs its own disconnect ({sec['ess disconnect']} in this edition): where it goes, how "
               "it is marked, and the remote control or outside switch some editions ask for. Use the battery "
               "installation checklist. Fire code limits on size and location come from the fire marshal, not "
               "this calculator.")
    if not supply:
        r.warn("Every backfed breaker has to be suitable for backfeed (not marked line and load). A plug-in "
               "breaker backfed from a listed interactive inverter is believed not to need the extra fastener; "
               f"other backfed plug-in breakers are fastened in place ({sec['backfed breaker']}; believed to match, "
               "check your book). The 120 percent option needs a permanent label at "
               "the source breaker saying not to move it; the sum option needs a permanent label on the board.")
        r.warn("Every bus between the inverters and the utility gets this same check: the subpanel they land in, "
               "and each board it backfeeds. Run it once for each.")
        r.warn("A hybrid inverter's breaker in this board also carries the backup loads when the grid is up. For "
               "the sum option its breaker rating counts, not its output current.")
    r.warn("Battery charging from the grid is a load on this bus, not a source, and is not counted here. A charger "
           "that runs three hours or more is a continuous load in the panel's load calculation.")
    r.warn("Your city, state, fire marshal and utility can add rules for solar and batteries: interconnection "
           "limits, a visible lockable switch, a fire department shutoff, setbacks. Check them with the local rules "
           "guide before you price the job.")
    if chicago.on():
        r.use_table("chicago_added_requirements")
        r.warn("City of Chicago: " + chicago.requirement("added load") + ".")

    failed = [c.name for c in r.checks if c.state == "fail"]
    marginal = [c.name for c in r.checks if c.state == "marginal"]
    if failed and answers.get("verdict", "").startswith("Fits"):
        # The verdict works the bus (or the supply side) only. A failed breaker check elsewhere keeps it from reading
        # as a pass (BUILD_SPEC rule 14; fuzzing, 2026-12-18).
        v = answers["verdict"]
        answers["verdict"] = (f"Not as it is: {len(failed)} {'check' if len(failed) == 1 else 'checks'} failed (see "
                              f"FAILED). The {'supply side' if supply else 'bus'} alone: {v[0].lower()}{v[1:]}")
    r.answer = dict(answers)
    if failed:
        r.answer["FAILED"] = "; ".join(failed)
    if marginal:
        r.answer["MARGINAL"] = "; ".join(marginal)
    if supply:
        r.figure_svg = _supply_figure(service, svc_cond, tap_ocpd, out_counted, edition, r)
    else:
        r.figure_svg = _figure(bus, main, full, code_heavy, rows, far, r)
    r.title = "Solar and battery on one bus"
    return r


def _backup(r: Result, b, sec: dict, brk_sec: str, k125: float) -> str:
    def get(key, **limits):
        try:
            return need(b, key, **limits)
        except ValueError as exc:
            raise ValueError(f"backup_panel: {exc}") from None

    bus = get("busbar_amps", minimum=30, maximum=1200)
    main = get("main_amps", minimum=15, maximum=1200)
    _amps_text_guard(b.get("inverter_backup_amps"), "backup_panel inverter_backup_amps")
    inv = get("inverter_backup_amps", minimum=1, maximum=2000)
    through = get("pass_through_amps", minimum=1, maximum=2000) if b.get("pass_through_amps") not in (None, "") \
        else None
    solar = get("solar_output_amps", minimum=1, maximum=2000) if b.get("solar_output_amps") not in (None, "") \
        else None
    far = core.yes_no(b["solar_at_opposite_end"], "backup_panel.solar_at_opposite_end") \
        if b.get("solar_at_opposite_end") not in (None, "") else None
    if far is not None and solar is None:
        raise ValueError("backup_panel: solar_at_opposite_end is given with no solar_output_amps. Is there solar in "
                         "the backup panel? Give its output current, or take the yes or no out.")
    need_main = k125 * inv
    r.step("Backup panel: the breaker that protects it, against the inverter's backup output",
           f"1.25 x backup output current ({brk_sec})", f"1.25 x {fmt(inv)} A", _a(need_main))
    r.check("Backup panel bus protected at its rating", ic.fits(main, bus),
            f"The {fmt(main)} A breaker against the {fmt(bus)} A backup bus.")
    r.check("Backup breaker carries the inverter's backup output", main + 1e-9 >= need_main,
            f"{fmt(main)} A against 1.25 x {fmt(inv)} A = {fmt(need_main, 1)} A.")
    words = [f"{fmt(bus)} A bus, {fmt(main)} A breaker, {fmt(inv)} A of backup output"]
    if through is not None:
        r.check("Backup breaker within the inverter's pass-through", main <= through + 1e-9,
                f"The {fmt(main)} A breaker against the inverter's {fmt(through)} A grid pass-through. With the grid "
                "up, the backup loads draw through the inverter up to the breaker.")
        words.append(f"{fmt(through)} A pass-through")
    else:
        r.warn("The inverter's grid pass-through rating was not given. With the grid up, the backup loads draw "
               "through the inverter. Read the largest breaker its manual allows on the backup output.")
    if solar is not None:
        # the backup panel's own bus, worked by the same rule: no center-fed question, so the far end alone opens 120
        panel = ic.busbar(bus, main, ic.counted(solar), bool(far))
        counted, lim = panel.total, panel.limit
        r.step("Backup panel: solar landed in it", "breaker that protects it + 1.25 x solar output against the bus "
               "(1.2 x bus with the solar breaker at the far end)",
               f"{fmt(main)} + 1.25 x {fmt(solar)} against {fmt(lim, 1)}", _a(counted))
        name = "Solar in the backup panel"
        if panel.fits:
            r.check(name, True, f"{_a(counted)} against {_a(lim)}.")
        elif far is None and ic.fits(counted, panel.lim120):
            r.check(name, True, f"MARGINAL. Fits only with the solar breaker at the far end from the backup panel's "
                                f"feed ({_a(counted)} against {_a(panel.lim120)}). Look at where it is.")
        else:
            r.check(name, False, f"{_a(counted)} against {_a(lim)}, over by {_over(counted - lim)}. A bigger backup "
                                 "bus, a smaller breaker ahead of it, or the solar on the main panel instead.")
        words.append(f"{fmt(solar)} A of solar in it")
    r.warn("Size the backup panel's loads against the inverter's continuous and surge ratings with ess-backup: the "
           "panel may carry less than its calculated load, but it has to start and run the largest single load on "
           f"it ({sec['stand-alone output']}). Some inspectors read a grid-tied battery's backup as optional standby "
           "instead (Article 702): with an automatic transfer it has to carry the whole load it picks up unless an "
           "energy management system limits it. Ask the inspector which they apply. A 120 V-only backup output "
           "feeding a 120/240 V panel cannot carry multiwire branch circuits.")
    return "; ".join(words)


def _supply_figure(service, svc_cond, tap_ocpd, out, edition, r) -> str:
    c = svg.Canvas(900, 560, "Solar and battery tapped on the supply side",
                   f"{fmt(service)} A service, {fmt(tap_ocpd)} A source disconnect")
    bx, bw, y = 300, 480, c.top + 90
    limit, label = (service, "service rating") if edition < 2020 else (svc_cond, "service conductors")
    shown = tap_ocpd if edition < 2020 else out
    what = "source disconnect" if edition < 2020 else "source output"
    top = max(limit, shown) * 1.15
    c.text(40, y + 20, what, 14, svg.INK, "start", "700")
    c.bar(bx, y, bw, 28, shown / top, svg.ACCENT, limit / top, f"{fmt(shown, 1)} of {fmt(limit)} A")
    c.text(bx + bw * limit / top, y + 58, f"{label} {fmt(limit)} A", 12, svg.INK, "middle", "600")
    c.text(40, y + 130, "The bus does not carry the sources on a supply-side tap.", 14, svg.INK)
    c.text(40, y + 156, "The tap, its disconnect and the utility's approval are separate checks.", 13, svg.SECONDARY)
    c.tag(450, y + 220, r.answer.get("verdict", ""), size=15)
    c.caption("The sources against the service on a supply-side tap. Not a load calculation.")
    return c.render()


def _figure(bus, main, full, counted, rows, far, r) -> str:
    c = svg.Canvas(900, 560, "Solar and battery on one bus",
                   f"{fmt(bus)} A bus, {fmt(main)} A main, inverters counted at 125 percent")
    # the bus as a vertical bar on the left
    x0, top, bot = 70, c.top + 40, c.bottom - 70
    c.rect(x0 + 40, top, 26, bot - top, svg.COPPER, svg.INK, 1.5, rx=3)
    c.text(x0 + 53, top - 12, f"{fmt(bus)} A bus", 13, svg.INK, "middle", "700")
    # main at the top
    c.rect(x0 + 8, top + 10, 90, 34, svg.WHITE, svg.INK, 1.5, rx=4)
    c.text(x0 + 53, top + 32, f"main {fmt(main)} A", 12, svg.INK, "middle", "600")
    # sources at the far end (or beside the main when not at the far end)
    ys = bot - 44 if (far or far is None) else top + 60
    shown = rows[:3]
    for i, row in enumerate(shown):
        y = ys - i * 42 if (far or far is None) else ys + i * 42
        c.rect(x0 + 8, y, 90, 32, svg.ACCENT_TINT, svg.ACCENT, 1.5, rx=4)
        c.text(x0 + 53, y + 20, f"{row['kind']} {fmt(row['amps'], 1)} A", 11.5, svg.INK, "middle", "600")
    if len(rows) > 3:
        c.text(x0 + 53, bot + 22, f"+ {len(rows) - 3} more", 11, svg.SECONDARY, "middle")
    # the bar: main + counted current against the bus and 120 percent of it
    bx, bw = 300, 520
    scale_top = max(1.2 * bus, main + full) * 1.08
    def px(a):
        return bx + bw * a / scale_top
    y = top + 60
    c.text(bx, y - 18, "What the bus is asked to carry", 14, svg.INK, "start", "700")
    c.rect(bx, y, bw, 30, svg.BG, svg.BORDER, 1, rx=4)
    c.rect(bx, y, px(main) - bx, 30, svg.INK, "none", 0, rx=4)
    over = any(ch.name == "Sources on the bus" and ch.state == "fail" for ch in r.checks)
    c.rect(px(main), y, px(main + counted) - px(main), 30, svg.RISK if over else svg.ACCENT, "none", 0)
    for amps, label, dy in ((bus, f"100% {fmt(bus)} A", 52), (1.2 * bus, f"120% {fmt(1.2 * bus, 1)} A", 72)):
        c.line(px(amps), y - 8, px(amps), y + 38, svg.INK, 2)
        c.text(px(amps), y + dy, label, 12, svg.INK, "middle", "600")
    c.legend(bx, y + 110, [(svg.INK, f"main breaker {fmt(main)} A"),
                           (svg.RISK if over else svg.ACCENT, f"inverters at 125 percent {fmt(counted, 1)} A")])
    head = r.answer.get("verdict", "")
    c.tag(bx + bw / 2, y + 190, f"main + inverters = {fmt(main + counted, 1)} A", size=15)
    c.text(bx, y + 236, head[:80], 14, svg.RISK if over else svg.INK, "start", "700")
    c.caption("The bus, its main and the inverter breakers, and the current counted against it. "
              "Not a load calculation.")
    return c.render()
