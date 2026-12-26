"""EV branch circuit: one charger on its own circuit. Built to contracts/ev-branch-circuit.md.

The charger's input off the plate (amps, kVA, or kW with its power factor; a DC fast charger's output kW as the
cross-check), or a restricted-access setting where the edition keys one. EV charging is a continuous load, so the
breaker is at least 1.25 x that, next standard size up, and the wire carries 1.25 x that at the terminal column
and is protected by the breaker (believed to match 625.41, 210.19(A)(1)(a), 210.20(A), 240.4; check your book).
A receptacle for EV charging gets GFCI for personnel (625.54); hardwired, listed equipment carries its own
personnel protection (625.22). Each charger on a circuit of its own (625.40; NEC 2023 lets managed chargers share
one, which this calculator does not size). Over 60 A, or over 150 V to ground,
a lockable disconnect (625.43).

What it does not do: the 220.57 7,200 VA floor (a feeder and service rule), voltage drop, ambient and bundling
(wire-derating), conduit fill, the maker's own breaker size, or a circuit shared by two chargers.
"""
from __future__ import annotations

from . import ev_common as ev
from . import local_codes, svg, tables
from .core import Result, fmt, need, register, yes_no, article
from .display import half_up, pair

NAME = "ev-branch-circuit"

EXAMPLE = {
    "charger": {"kind": "level 2", "phase": 1, "volts": 208, "nameplate_input_amps": 48},
    "connection": "hardwired",
    "material": "cu",
    "terminals_75c": "yes",
    "only_outlet_on_circuit": "yes",
}

TALK = [
    "What kind of charger: Level 2 (208 or 240 V AC), Level 1 (120 V), or DC fast?",
    "Off the plate or the spec sheet, the INPUT: amps, or kVA, or kW with its power factor. Not the charging output. "
    "For a DC fast charger, give me the output kW too, so I can check one against the other.",
    "Single-phase or three-phase, and the voltage it is connected at?",
    "Is the amp setting turned down? If it is, what is it set to, and can only qualified people change it (locked "
    "or password)?",
    "Hardwired, or plugged into a receptacle? If a receptacle, is there GFCI protection for it?",
    "Copper or aluminum wire?",
    "Are the breaker and the charger's terminals listed and marked 75 C? If you don't know, I'll use 60 C.",
    "Is this charger the only outlet on the circuit?",
    "Do you have a breaker or a wire size picked already? I'll check them.",
]

_CONNECT = {"hardwired": "hardwired", "hard wired": "hardwired", "fixed": "hardwired", "permanently wired":
            "hardwired", "direct wired": "hardwired", "fastened in place": "hardwired",
            "receptacle": "receptacle", "plug": "receptacle", "plug in": "receptacle", "cord and plug": "receptacle",
            "outlet": "receptacle", "nema 14 50": "receptacle", "14 50": "receptacle", "6 50": "receptacle"}


def _a(x: float) -> str:
    """Amps to the tenth, a half rounded up."""
    return half_up(x, 1)


def _against(minimum: float, rating: float) -> str:
    """The 1.25 figure as it is printed against a whole-amp rating: decimals enough that 50.04 never reads 50.0."""
    return pair(minimum, rating)[0]


@register(NAME, "One EV charger's own branch circuit: the input off the plate at 1.25 as continuous load, the "
          "breaker, the wire at its terminal column, GFCI and the disconnect.", EXAMPLE, TALK, contract=True)
def ev_branch_circuit(inputs: dict) -> Result:
    raw = inputs.get("charger")
    if not isinstance(raw, dict):
        raise ValueError("Missing input: charger, the charger's plate as a set of named values (kind, phase, volts, "
                         "and its input). Ask for them. Do not guess.")
    c = ev.read_charger(raw, "charger.")
    if not ev._given(inputs, "connection"):
        raise ValueError("Missing input: connection. Ask whether the charger is hardwired or plugged into a "
                         "receptacle. It decides the GFCI rule. Do not guess.")
    conn = _CONNECT.get(ev._words(inputs.get("connection")).replace("-", " "))
    if conn is None:
        raise ValueError(f"Input 'connection' is {inputs.get('connection')!r}. Give 'hardwired' or 'receptacle'.")
    if not ev._given(inputs, "material"):
        raise ValueError("Missing input: material. Ask whether the wire is copper or aluminum. Aluminum takes a "
                         "bigger wire, so it is never assumed.")
    material = tables.mat(inputs.get("material"))
    if not ev._given(inputs, "only_outlet_on_circuit"):
        raise ValueError("Missing input: only_outlet_on_circuit. Ask whether this charger is the only outlet on the "
                         "circuit, yes or no.")
    if not yes_no(inputs.get("only_outlet_on_circuit"), "only_outlet_on_circuit"):
        raise ValueError("This calculator sizes one charger on a circuit of its own. In NEC 2017 and 2020 each outlet "
                         "for EV charging gets an individual circuit with no other outlets (believed to match 625.40; "
                         "check your book). NEC 2023 lets one circuit feed more than one charger when an energy "
                         "management system or locked settings hold the load (believed 625.40 exception, with "
                         "625.42(A) or (B)). Two chargers sharing a circuit is outside this calculator: check 625.40 "
                         "in your edition and the chargers' listing, or give each charger its own circuit.")
    marked = False
    if ev._given(inputs, "terminals_75c"):
        marked = yes_no(inputs.get("terminals_75c"), "terminals_75c")
    breaker = need(inputs, "breaker_amps", float, minimum=1, maximum=4000) if ev._given(inputs, "breaker_amps") \
        else None
    wire = inputs.get("wire_size") if ev._given(inputs, "wire_size") else None
    if wire is not None and str(wire) not in tables.SIZES:
        raise ValueError(f"Input 'wire_size' is {wire!r}, not a size in this pack's tables. Give it like 6, 4, 1/0, "
                         "or 500.")
    if wire is not None and str(wire) not in tables.TABLES["ampacity_" + material]["values"]:
        raise ValueError(f"There is no {'aluminum' if material == 'al' else 'copper'} #{wire} in the "
                         "ampacity table. Aluminum starts at #12. Ask what the jacket says: the size and CU or AL.")
    wire_sets = int(need(inputs, "wire_sets", int, minimum=1, maximum=12)) if ev._given(inputs, "wire_sets") else 1
    largest, allowed = ev.largest_wire(inputs)
    if ev._given(inputs, "wire_sets") and wire is None:
        raise ValueError("Input 'wire_sets' goes with wire_size. Give the size too, or leave wire_sets off.")

    r = Result(NAME, "EV charger branch circuit", inputs, {})
    ev.edition_step(r)
    r.use_table("ev_continuous_load")
    r.use_table("continuous_load_factor")
    r.use_table("ev_branch_rules")
    r.step("The charger", "as you gave it", f"{c['kind']}, {'three' if c['phase'] == 3 else 'single'}-phase, "
           f"{fmt(c['volts'])} V", c["how"])
    if c["output_kw"] is not None:
        ratio = c["va"] / 1000.0 / c["output_kw"]
        r.step("Input against the output", "input kVA / output kW: has to be over 1, the charger's losses",
               f"{fmt(c['va'] / 1000.0, 2)} / {fmt(c['output_kw'], 2)}", f"{ratio:.3f}")
        if ratio < 1.03:
            r.warn(f"The input, {fmt(c['va'] / 1000.0, 2)} kVA, is within 3 percent of the output, "
                   f"{fmt(c['output_kw'], 2)} kW. A charger loses more than that. Check that the input figure is "
                   "the input line off the plate, not the output.")
    load = ev.counted_amps(r, c)
    minimum = load * ev.CONT
    r.step("Continuous load", "EV charging runs three hours and more, so x 1.25 (625.41)",
           f"{_a(load)} x {fmt(ev.CONT)}", f"{_a(minimum)} A")
    device = tables.next_standard_ocpd(minimum)
    r.use_table("standard_ocpd")
    r.step("Smallest breaker", "the next standard size at or over 1.25 x the load (210.20(A), 240.6(A))",
           f"next standard at or over {_a(minimum)}", f"{device} A")
    # A breaker already there is checked against the same numbers, never used to set the answer (the contract).
    used = device
    if breaker is not None:
        used = breaker
        ok = breaker >= minimum - 1e-9
        r.check(f"Breaker {fmt(breaker)} A against 1.25 x the load", ok,
                (f"{fmt(breaker)} A is at or over {_against(minimum, breaker)} A." if ok else
                 f"{fmt(breaker)} A is under {_against(minimum, breaker)} A. A continuous load needs the device at "
                 f"1.25 x. Use {device} A or larger."))
        if breaker not in tables.TABLES["standard_ocpd"]["values"]["ratings"]:
            r.warn(f"{fmt(breaker)} A is not a standard breaker rating in this pack's list. Read it back.")
    r.use_table("ampacity_" + material)
    r.use_table("terminal_temperature_rule")
    r.use_table("small_conductor_ocpd_limit" + ("_al" if material == "al" else ""))
    r.use_table("egc_" + material)
    if breaker is not None and breaker > device + 1e-9:
        b_sets, b_size, _, _, _, _ = ev.pick_wire(material, breaker, minimum, marked, largest)
        b_wire = ev.size_words(b_sets, b_size, material)
        b_egc = ev.size_words(1, tables.egc(material, breaker), material)
        r.step(f"With your {fmt(breaker)} A breaker", "the wire the breaker protects (240.4) and the ground from its "
               "rating (Table 250.122)", f"{fmt(breaker)} A breaker", f"{b_wire}, {b_egc} ground")
        r.warn(f"The {fmt(breaker)} A breaker is over the smallest that works, {device} A. Use what the charger "
               "maker's instructions call for: many list a largest breaker. The wire has to be protected by whatever "
               f"goes in: with the {fmt(breaker)} A breaker, at least {b_wire} and a {b_egc} ground.")
    r.step("Terminal temperature", "100 A and under, or #1 and smaller: 60 C unless the gear is listed and marked "
           "75 C (110.14(C)(1))", "marked 75 C as you said" if marked else "not said, so 60 C where the rule allows it",
           "75 C" if marked else "60 C at 100 A and under or on #1 and smaller; 75 C over 100 A on 1/0 and up")
    r.use_table("ev_common_wire_sizes")
    sets, size, each, col, up, fewer = ev.pick_wire(material, device, minimum, marked, largest)
    wire_text = ev.size_words(sets, size, material)
    r.step("Smallest wire", "ampacity at the terminal column at least 1.25 x the load, and protected by the breaker "
           "(210.19(A)(1)(a), 240.4(B), 240.4(D)); " + ev.wire_rule(largest, allowed),
           f"{_a(minimum)} A needed, {device} A breaker; {wire_text} carries {fmt(each * sets)} A at {col}",
           wire_text + (" (the breaker is the next standard size up from its ampacity)" if up else ""))
    if fewer:
        r.step("A bigger size", "a size over the limit would do it in fewer sets", f"over {ev.size_name(largest)}",
               f"{ev.size_words(*fewer, material)}, if you allow it with largest_wire_size")
    if sets > 1:
        r.warn(f"The circuit is {sets} sets of {ev.size_name(size)} in parallel. Check that the charger's and the "
               f"breaker's lugs take {sets} wires of that size on each terminal; if not, ask the maker for a lug kit, "
               "or allow a bigger size with largest_wire_size.")
    local_codes.uses(size=size, material=material, volts=c["volts"], use="branch", picked=wire is None,
                     where="this charger's circuit", circuit="power", answer_key=("answer", "wire"))
    egc = tables.egc(material, device)
    egc_text = ev.size_words(1, egc, material)
    local_codes.uses(size=egc, material=material, use="egc", picked=True, where="the equipment ground",
                     circuit="power", answer_key="equipment ground")
    r.step("Equipment ground", "from the breaker rating (Table 250.122)", f"{device} A breaker", egc_text)
    if wire is not None:
        t = tables.TABLES["ampacity_" + material]
        wcol = tables.terminal_column(used, marked, wire)
        amp = t["values"][wire][t["columns"].index(wcol)] * wire_sets
        lim = tables.small_limit(material, wire)
        carries = amp >= minimum - 1e-9
        protected = (amp >= used - 1e-9 or (used <= tables.next_size_up_limit()
                                             and tables.next_standard_ocpd(amp, fuses=True) >= used))
        small_ok = lim is None or wire_sets > 1 or used <= lim
        parallel_ok = wire_sets == 1 or tables.size_index(wire) >= tables.size_index(tables.PARALLEL_MIN_SIZE)
        given = ev.size_words(wire_sets, wire, material)
        r.step("Your wire", f"its ampacity at {wcol}", given, f"{fmt(amp)} A")
        r.check(f"Wire {given} against 1.25 x the load", carries,
                f"{fmt(amp)} A at {wcol} against {_against(minimum, amp)} A. "
                f"{'Carries it.' if carries else 'Too small for the continuous load.'} Smallest that works: {wire_text}.")
        r.check(f"Wire {given} protected by the {fmt(used)} A breaker", protected and small_ok and parallel_ok,
                ("Protected." if protected and small_ok and parallel_ok else
                 ("Parallel sets have to be 1/0 and larger (310.10(H)). " if not parallel_ok else "")
                 + (f"The small-wire rule holds this size to {fmt(lim)} A (240.4(D)). " if not small_ok else "")
                 + ("The breaker is more than the next size up from the wire's ampacity (240.4(B))."
                    if not protected else "")).strip())
        local_codes.uses(size=wire, material=material, volts=c["volts"], use="branch", picked=False,
                         where="your wire", circuit="power")

    # ---- personnel protection
    gfci = None
    if ev._given(inputs, "gfci_provided"):
        gfci = yes_no(inputs.get("gfci_provided"), "gfci_provided")
    if conn == "receptacle":
        if gfci is None:
            r.step("GFCI", "every receptacle for EV charging gets GFCI for personnel (625.54; NEC 2017 asks it of "
                   "single-phase receptacles up to 150 V to ground and 50 A, and this pack asks it of all)", "receptacle",
                   "required: a GFCI breaker or GFCI protection ahead of the receptacle")
        else:
            r.check("GFCI for personnel on the EV receptacle (625.54)", gfci,
                    "Provided, as you said." if gfci else "Not provided. Every receptacle for EV charging gets GFCI "
                    "protection for personnel.")
        if used > ev.RECEPTACLE_AMPS + 1e-9:
            r.check(f"Receptacle on {article(fmt(used))} A circuit", True,
                    f"MARGINAL. Receptacle connection is for smaller chargers (believed to match 625.44; this pack "
                    f"takes the line at {fmt(ev.RECEPTACLE_AMPS)} A). {article(fmt(used), cap=True)} A circuit means hardwiring it. "
                    "Check 625.44 in your book and the charger's instructions, or hardwire it.")
        if c["volts"] > ev.RECEPTACLE_VOLTS + 1e-9 or c["phase"] > ev.RECEPTACLE_PHASES:
            r.check(f"Receptacle at {fmt(c['volts'])} V {'three' if c['phase'] == 3 else 'single'}-phase", True,
                    f"MARGINAL. Receptacle connection is believed to be for 125 V and 250 V receptacles, "
                    f"single-phase (some editions also list a 250 V three-phase one), up to 50 A (625.44; this pack "
                    f"takes the line at {fmt(ev.RECEPTACLE_VOLTS)} V, single-phase). "
                    f"{article(fmt(c['volts']), cap=True)} V {'three' if c['phase'] == 3 else 'single'}-phase receptacle means "
                    "hardwiring it. Check 625.44 in your book and the charger's listing, or hardwire it.")
    else:
        if gfci is not None:
            r.step("GFCI", "given, but 625.54 is for receptacles. Hardwired listed equipment carries its own "
                   "personnel protection (625.22)", "yes" if gfci else "no", "not needed by 625.54")
        else:
            r.step("GFCI", "hardwired: listed EV supply equipment carries its own personnel protection (625.22); "
                   "625.54 is for receptacles", "hardwired", "no GFCI breaker called for by 625.54")
        r.warn("Follow the charger maker's instructions on what goes ahead of a hardwired charger. Some say what "
               "kind of breaker to use.")

    # ---- disconnect
    over_vtg = c["volts"] > 250.0 or (c["phase"] == 3 and c["volts"] > 220.0)
    need_disc = c["amps"] > ev.DISCONNECT_AMPS + 1e-9 or over_vtg
    r.step("Disconnect", "over 60 A, or over 150 V to ground: a disconnect, lockable open (625.43)",
           f"{fmt(c['amps'])} A rated; " + ("150 V or less to ground" if not over_vtg else
                                           "over 150 V to ground on this system, or could be (a 240 V three-phase "
                                           "delta with a high leg is worked as over)"),
           "needed" if need_disc else "not needed by 625.43")

    # ---- answer
    failed = [x.name for x in r.checks if x.state == "fail"]
    marginal = [x.name for x in r.checks if x.state == "marginal"]
    r.answer["breaker"] = f"{device} A minimum" + (f" (you have {fmt(breaker)} A)" if breaker is not None else "")
    r.answer["wire"] = wire_text + f" at {col}"
    r.answer["equipment ground"] = egc_text
    r.answer["load counted"] = f"{_a(load)} A continuous, x 1.25 = {_a(minimum)} A"
    r.answer["GFCI"] = ("required on the receptacle (625.54)" if conn == "receptacle" else
                        "not called for by 625.54: hardwired, protection built in (625.22)")
    r.answer["disconnect"] = "needed, lockable open (625.43)" if need_disc else "not needed by 625.43"
    if failed:
        r.answer = {"FAILED": "; ".join(failed), **r.answer}
    if marginal:
        r.answer = {"MARGINAL": "; ".join(marginal), **r.answer}
    head = f"{device} A breaker, {wire_text}"
    r.answer = {"answer": head + (" (see the failed checks)" if failed else ""), **r.answer}
    r.answer["not checked"] = ("Voltage drop, ambient and bundling (run wire-derating), conduit fill, the charger "
                               "maker's own breaker size, and the feeder or service. Each charger counts on the "
                               "service too: run ev-service-capacity.")

    r.warn("This sizes the circuit on the charger's own input, not the 7,200 VA that NEC 2023 uses for feeders and "
           "services (220.57).")
    r.warn("No ambient or bundling correction was applied. A parking garage roof in the sun, or many circuits in one "
           "pipe, can make this wire too small. Run wire-derating.")
    if c["kind"] == "dc fast":
        r.warn("A DC fast charger's input comes off its plate, never from the charging output. Read the input line "
               "again before ordering.")
    if c["phase"] == 1 and not over_vtg and c["volts"] > 200:
        r.warn("If this circuit comes off a 240 V delta with a high leg, one line is over 150 V to ground and 625.43 "
               "wants the disconnect. Check which lines it lands on.")
    if c["setting"] is not None:
        r.warn("A turned-down setting counts only with the new rating marked on the label, and only if qualified "
               "people alone can change it. NEC 2020 also limits it to fixed-in-place equipment.")
    r.warn("Every code value here is from memory and unverified: section numbers and the 1.25 are believed to match "
           "your book. Check them.")
    r.figure_svg = _figure(c, load, minimum, device, wire_text, col, conn, need_disc, failed, marginal)
    return r


def _figure(c, load, minimum, device, wire_text, col, conn, need_disc, failed, marginal) -> str:
    cv = svg.Canvas(900, 560, "EV charger branch circuit",
                    f"{c['kind'].capitalize()}, {fmt(c['volts'])} V {'three' if c['phase'] == 3 else 'single'}-phase, "
                    f"{_a(load)} A counted")
    y = 250
    # panel and breaker
    cv.rect(60, 150, 140, 200, svg.WHITE, svg.INK, 2, rx=4)
    cv.text(130, 140, "PANEL", 13, svg.SECONDARY, "middle", "700")
    cv.rect(100, y - 20, 60, 40, svg.ACCENT_TINT, svg.ACCENT, 2, rx=3)
    cv.text(130, y + 6, f"{device} A", 15, svg.INK, "middle", "700")     # the answer, with the wire it sizes
    cv.text(130, 380, "breaker", 13, svg.SECONDARY, "middle")
    # the run
    cv.line(160, y, 600, y, svg.COPPER, 6)
    cv.text(380, y - 22, wire_text, 15, svg.INK, "middle", "700")
    cv.text(380, y + 32, f"at the {col} column", 13, svg.SECONDARY, "middle")
    if conn == "receptacle":
        cv.rect(580, y - 26, 40, 52, svg.WHITE, svg.INK, 2, rx=6)
        cv.text(600, y + 50, "GFCI receptacle", 12, svg.SECONDARY, "middle")
    if need_disc:
        cv.rect(470, y - 18, 44, 36, svg.WHITE, svg.INK, 2, rx=3)
        cv.text(492, y + 56, "disconnect", 12, svg.SECONDARY, "middle")
    # the charger
    cv.rect(640, 160, 150, 190, svg.WHITE, svg.INK, 2, rx=10)
    cv.text(715, 200, c["kind"].upper(), 14, svg.INK, "middle", "700")
    cv.text(715, 230, f"{fmt(c['amps'])} A input", 13, svg.SECONDARY, "middle")
    cv.text(715, 254, f"{_a(load)} A counted", 13, svg.SECONDARY, "middle")
    cv.text(715, 278, f"x 1.25 = {_a(minimum)} A", 13, svg.SECONDARY, "middle")
    if failed:
        cv.verdict(60, 450, False, "; ".join(failed)[:80])
    elif marginal:
        cv.tag(60, 450, "MARGINAL  " + "; ".join(marginal)[:70], svg.ACCENT_TINT, svg.SECONDARY, svg.INK, 14,
               anchor="start")
    else:
        cv.tag(60, 450, f"{device} A breaker minimum, {wire_text}", svg.ACCENT_TINT, svg.ACCENT, svg.INK, 14,
               anchor="start")
    cv.caption("One charger on its own circuit, sized at 1.25 x its input. Not to scale. No voltage drop or "
               "derating.")
    return cv.render()
