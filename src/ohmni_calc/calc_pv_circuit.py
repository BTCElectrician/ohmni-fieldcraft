"""PV circuit: the maximum current of a PV source, PV output or inverter output circuit, the wire that carries it
(the double 125 percent, heat, roof sun and bundling, capped at the terminals) and the overcurrent device. Built
from contracts/pv-circuit.md."""
from __future__ import annotations

from . import chicago, local_codes, pv_common, svg, tables
from . import insulation as ins_reader
from .calc_continuous_load import term_col, terminal_marking   # shared terminal reader
from .calc_wire_derating import _largest_device, _lower         # one implementation of the device-for-wire rule
from .core import Result, fmt, need, register, yes_no, article

EXAMPLE = {
    "circuit": "source",
    "isc_amps": 10.4,
    "strings": 1,
    "material": "cu",
    "size": "10",
    "insulation": "PV wire",
    "wet_location": "yes",
    "ambient_c": 35,
    "rooftop_in_sun": "yes",
    "height_above_roof_in": 0.5,
    "ccc": 4,
}

TALK = [
    "Which circuit: a PV source circuit (one string to the combiner or inverter), a PV output circuit (strings "
    "combined), or the inverter output circuit (AC, inverter to the tie-in)?",
    "For DC: the module's short-circuit current (Isc) off the data sheet, and how many strings this wire carries.",
    "For the inverter output: the inverter's maximum continuous output current off the data sheet, and how many "
    "inverters on this wire.",
    "Copper or aluminum, what size if you have one, and what's printed on the wire: PV wire, USE-2, THWN-2, XHHW-2?",
    "Is any of it in a wet location? Outdoors in a pipe or on a roof is wet.",
    "How hot does it get where the wire runs? The ASHRAE 2 percent design dry bulb for the site is the usual pick.",
    "Is any of it in sun on or above a roof? How high is the bottom of the pipe above the roof, in inches?",
    "How many current-carrying wires in the same pipe? Each DC string is two. Count every string in the pipe.",
    "Are the lugs on both ends marked 75 C? On 100 A and under I use 60 C unless they are.",
    "For a source circuit: how many strings land on the same combiner or inverter input, and what's the module's "
    "maximum series fuse rating? That decides whether a fuse is needed.",
    "Already have a fuse or breaker size? I'll check it.",
]

_CIRCUITS = {"source": "source", "pv source": "source", "source circuit": "source", "pv source circuit": "source",
             "string": "source", "output": "output", "pv output": "output", "output circuit": "output",
             "pv output circuit": "output", "combiner output": "output", "home run": "output",
             "inverter output": "inverter", "inverter output circuit": "inverter", "ac": "inverter",
             "inverter": "inverter", "ac output": "inverter"}
_NAMES = {"source": "PV source circuit", "output": "PV output circuit", "inverter": "inverter output circuit"}


def _sz(size: str) -> str:
    s = str(size)
    if s.isdigit() and int(s) >= 250:
        return f"{s} kcmil"
    return s if "/" in s else f"#{s}"


def _circuit(raw) -> str:
    word = " ".join(str(raw).strip().lower().replace("-", " ").replace("_", " ").split())
    if word not in _CIRCUITS:
        raise ValueError(f"Input 'circuit' is {raw!r}. Say source (one string), output (strings combined), or "
                         "inverter output (the AC side).")
    return _CIRCUITS[word]


def _insulation(raw, wet: bool) -> tuple[str, str, bool]:
    """(name, column, XHHW-2) for the wire. PV wire is read here: 90 C wet and dry (believed to match its listing,
    UL 4703). Every other name goes through the pack's insulation reader and its wet and dry columns."""
    text = " ".join(str(raw).strip().upper().replace("-", " ").replace("_", " ").split())
    if text in ("PV", "PV WIRE", "PV CABLE", "PHOTOVOLTAIC WIRE", "PV WIRE 2000V", "PV 2000V"):
        return "PV wire", "90C", False
    info = ins_reader.resolve(raw)
    if info.bare:
        raise ValueError("Bare wire is not a PV circuit conductor. Ask what is printed on the jacket.")
    if info.cable:
        raise ValueError(f"{info.cable} cable is not a PV circuit wiring method this calculator works. Ask what is "
                         "printed on the wire.")
    table = "insulation_wet_column" if wet else "insulation_temperature_column"
    cols = [tables.lookup(table, m) for m in info.members]
    ok = [c for c in cols if c in ("60C", "75C", "90C")]
    if not ok:
        raise ValueError(f"{info.name} is not rated for a wet location (believed to match Table 310.104(A)). PV "
                         "circuits outdoors and on roofs are wet. Ask what is printed on the wire: THWN-2, XHHW-2, "
                         "USE-2 or PV wire.")
    col = max(ok, key=lambda c: int(c[:2]))
    return info.name, col, "XHHW-2" in info.members


@register("pv-circuit", "Maximum current, wire and overcurrent device for a PV source, PV output or inverter output "
          "circuit: the double 125 percent, heat, roof sun and bundling, capped at the terminals.",
          EXAMPLE, TALK, contract=True)
def pv_circuit(inputs: dict) -> Result:
    r = Result("pv-circuit", "PV circuit current, wire and device", inputs, {})
    ed = pv_common.edition()
    kind = _circuit(need(inputs, "circuit", str))
    name = _NAMES[kind]
    mult = float(pv_common.rule("pv_circuit_current_rules", "short-circuit multiplier"))
    wire_mult = float(pv_common.rule("pv_circuit_current_rules", "wire before conditions of use"))
    dev_mult = float(pv_common.rule("pv_circuit_current_rules", "device minimum"))
    r.use_table("pv_circuit_current_rules")

    # ---- the circuit's maximum current
    estimated = False
    if kind == "inverter":
        for k in ("isc_amps", "strings", "strings_on_combiner", "module_max_fuse_amps"):
            if inputs.get(k) not in (None, ""):
                raise ValueError(f"Input '{k}' is for the DC side. The inverter output circuit is worked from the "
                                 "inverter's continuous output current. Take it out.")
        light, heavy, how = pv_common.inverter_current(inputs, r, line=name)
        estimated = how == "kw"
        imax_light, imax = light, heavy
        r.step("Maximum circuit current", "the inverter's continuous output current rating (believed to match "
               + ("690.8(A)(3), NEC 2017" if ed == 2017 else "705.28(A), NEC 2023") + ")",
               "", f"{fmt(imax)} A" if not estimated else f"{fmt(imax_light)} A to {fmt(imax)} A")
        dc = False
    else:
        for k in ("inverter_output_amps", "inverter_kw", "inverters", "volts", "phase"):
            if inputs.get(k) not in (None, ""):
                raise ValueError(f"Input '{k}' is for the inverter output circuit. A {name} is worked from the "
                                 "module's short-circuit current. Take it out, or set circuit to inverter output.")
        isc = need(inputs, "isc_amps", minimum=1, maximum=30)
        strings = need(inputs, "strings", int, minimum=1, maximum=400)
        if kind == "source" and strings > 2:
            raise ValueError(f"A source circuit carrying {strings} strings is an output circuit: strings combined in "
                             "a combiner. Set circuit to output. A source circuit is one string, or two joined at the "
                             "modules.")
        imax = imax_light = isc * strings * mult
        r.step("Maximum circuit current", "strings x module short-circuit current x 1.25 (believed to match "
               "690.8(A)(1); the 1.25 covers sunlight brighter than the test standard)",
               f"{strings} x {fmt(isc)} A x {mult:g}", f"{fmt(imax)} A")
        dc = True

    need_terminal = imax * wire_mult
    r.step("Wire at the terminals, before heat and bundling", "maximum circuit current x 1.25 (believed to match "
           + ("690.8(B)(1)" if dc or ed == 2017 else "705.28(B), NEC 2023") + "; this is the second 125 percent)",
           f"{fmt(imax)} A x {wire_mult:g}", f"{fmt(need_terminal)} A")
    dev_min_amps = imax * dev_mult
    dev_min = tables.next_standard_ocpd(dev_min_amps, fuses=dc)
    r.step("Smallest overcurrent device", "maximum circuit current x 1.25, then the next standard rating "
           f"(believed to match {'690.9(B)' if dc or ed == 2017 else '705.30, NEC 2023'} and 240.6(A))",
           f"{fmt(imax)} A x {dev_mult:g} = {fmt(dev_min_amps)} A", f"{dev_min} A")
    r.use_table("standard_ocpd")

    # ---- the wire and where it runs
    material = tables.mat(need(inputs, "material", str))
    mat_name = "Cu" if material == "cu" else "Al"
    wet = yes_no(need(inputs, "wet_location", str), "wet_location")
    ins_raw = need(inputs, "insulation", str)
    ins_name, ins_col, xhhw2 = _insulation(ins_raw, wet)
    r.use_table("insulation_wet_column" if wet else "insulation_temperature_column")
    if dc and kind == "source" and not wet:
        r.warn("A source circuit that is not in a wet location is unusual: on a roof or under the array it is. "
               "Check the answer to wet_location.")
    has_c = inputs.get("ambient_c") not in (None, "")
    has_f = inputs.get("ambient_f") not in (None, "")
    if has_c == has_f:
        raise ValueError("Missing input: ambient_c or ambient_f, exactly one. Ask how hot it gets where the wire "
                         "runs: the ASHRAE 2 percent design dry bulb for the site. Do not guess.")
    if has_c:
        amb_air = need(inputs, "ambient_c", minimum=-40, maximum=60)
        amb_said = f"{amb_air:g} C"
    else:
        amb_f = need(inputs, "ambient_f", minimum=-40, maximum=140)
        amb_air = (amb_f - 32) * 5 / 9
        amb_said = f"{amb_f:g} F ({amb_air:.1f} C)"
    roof = yes_no(need(inputs, "rooftop_in_sun", str), "rooftop_in_sun")
    facts = ins_reader.town_facts(ins_raw) if ins_name != "PV wire" else {}
    local_codes.uses(**facts, where="this wire", location="rooftop" if roof else ("outdoors" if wet else None))
    adder = 0.0
    if roof:
        height = need(inputs, "height_above_roof_in", minimum=0, maximum=600)
        roof_t = tables.TABLES["rooftop_sun_adder"]["values"]
        r.use_table("rooftop_sun_adder")
        line = roof_t["under_in"]
        if height < line and not xhhw2:
            adder = float(roof_t["adder_c"])
            r.step("Roof sun", f"under {line:g} in above the roof adds {fmt(adder)} C to the air (believed to match "
                   "310.15(B)(3)(c))", f"{height:g} in is under {line:g} in", f"+{fmt(adder)} C")
        elif height < line:
            r.step("Roof sun", "XHHW-2 is exempt from the roof adder", f"{height:g} in above the roof", "no adder")
        else:
            r.step("Roof sun", f"{line:g} in or more above the roof takes no adder", f"{height:g} in", "no adder")
    elif inputs.get("height_above_roof_in") not in (None, ""):
        need(inputs, "height_above_roof_in", minimum=0, maximum=600)
        r.step("Roof sun", "not in sun on a roof", "the height given is not used", "no adder")
    amb = amb_air + adder
    ccc = need(inputs, "ccc", int, minimum=1, maximum=300)
    if dc and ccc < 2:
        raise ValueError("A DC PV circuit has two current-carrying wires, positive and negative. Give ccc as every "
                         "current-carrying wire in the pipe, at least 2.")
    if kind == "source" and ccc < 2 * strings:
        raise ValueError(f"{strings} strings in this wire is {2 * strings} current-carrying wires at least. Count "
                         "every string's positive and negative in the pipe.")
    marked, only60 = terminal_marking(inputs)
    r.use_table("terminal_temperature_rule")
    fa = tables.ambient_correction(amb, float(ins_col[:2]))
    fb = tables.bundling_factor(ccc)
    r.use_table("bundling_adjustment")
    r.use_table(f"ampacity_{material}")
    r.step("Temperature the wire sees", "design air + roof sun adder", f"{amb_said} + {fmt(adder)} C", f"{amb:.1f} C")
    worked_c = max(amb, tables.AMBIENT_COLDEST_C)
    r.step("Correction for heat", f"square root of ({ins_col[:2]} - {worked_c:.1f}) / ({ins_col[:2]} - 30), the formula "
           "the ampacity correction table is built from (believed to match 310.15(B)(2))"
           + (f". {amb:.1f} C is colder than the table's coldest row, 10 C or less, so it is worked at 10 C"
              if amb < worked_c else ""),
           "", f"{fa:.4f}")
    r.step("Adjustment for bundling", "more than 3 current-carrying wires in a raceway (believed to match "
           "310.15(B)(3)(a))", f"{ccc} wires", f"{fb:g}")
    r.warn("Wire in free air under the modules is worked with the raceway table here. The free-air table runs "
           "higher, so this leans safe.")

    def solve(size):
        base = tables.ampacity(material, size, ins_col)
        derated = base * fa * fb
        term = _lower(term_col(dev_min, marked, only60, size), ins_col)
        cap = tables.ampacity(material, size, term)
        usable = min(derated, cap)
        device_ok, _, lim = _largest_device(material, size, usable)
        return {"base": base, "derated": derated, "term": term, "cap": cap, "usable": usable,
                "device_ok": device_ok, "lim": lim,
                "c1": cap >= need_terminal - 1e-9, "c2": derated >= imax - 1e-9,
                "c3": bool(device_ok) and device_ok >= dev_min - 1e-9}

    sizes = [s for s in tables.SIZES if s in tables.TABLES[f"ampacity_{material}"]["values"]]
    smallest = next((s for s in sizes if all(solve(s)[k] for k in ("c1", "c2", "c3"))), None)
    smallest_no_fuse = next((s for s in sizes if solve(s)["c1"] and solve(s)["c2"]), None)

    # ---- does a source circuit need a fuse at all
    fuse_needed = True
    r.use_table("pv_source_fuse_rule")
    if kind == "source":
        p = need(inputs, "strings_on_combiner", int, default=0, minimum=0, maximum=400) or None
        max_fuse = need(inputs, "module_max_fuse_amps", default=0.0, minimum=0, maximum=60) or None
        if p is not None and p < strings:
            raise ValueError(f"strings_on_combiner ({p}) cannot be fewer than the {strings} strings on this wire.")
        if p is not None and max_fuse is None:
            raise ValueError("Missing input: module_max_fuse_amps. To decide whether a fuse is needed, read the "
                             "module's maximum series fuse rating off its data sheet. Do not guess.")
        if p is None:
            r.step("Is a string fuse needed", "not worked: strings_on_combiner was not given",
                   "the wire is sized as if a fuse protects it, the heavy end", "taken as needed")
            r.warn("Whether this string needs a fuse depends on how many strings share the combiner or inverter input "
                   "and the module's maximum series fuse rating. Give both to settle it.")
        else:
            # A faulted module string is fed by every other string on the input, its parallel partners on this
            # wire included: they reach it ahead of any fuse on this circuit (690.9(A), all sources against the
            # module's maximum series fuse). The wire carries only what comes from the strings off this wire.
            back_module = (p - 1) * isc * mult
            back_wire = (p - strings) * isc * mult
            r.step("Current that can flow back into a faulted module string", "every other string on the input x Isc "
                   "x 1.25 (believed to match 690.9(A))", f"({p} - 1) x {fmt(isc)} A x {mult:g}",
                   f"{fmt(back_module)} A")
            if strings > 1:
                r.step("Current that can flow back into this wire", "the strings off this wire x Isc x 1.25",
                       f"({p} - {strings}) x {fmt(isc)} A x {mult:g}", f"{fmt(back_wire)} A")
            given = need(inputs, "size", str, default="").strip()
            wire_for = given or smallest_no_fuse
            usable = solve(wire_for)["derated"] if wire_for else 0
            fuse_needed = back_module > max_fuse + 1e-9 or back_wire > usable + 1e-9
            r.step("Is a string fuse needed", "needed when the back-feed is over the module's maximum series fuse "
                   "rating, or the wire's back-feed is over its ampacity",
                   f"{fmt(back_module)} A against {fmt(max_fuse)} A; {fmt(back_wire)} A against {fmt(usable)} A",
                   "needed" if fuse_needed else "not needed")
            if fuse_needed:
                fits = dev_min <= max_fuse + 1e-9
                if fits:
                    why = f"{article(str(dev_min), cap=True)} A fuse fits."
                elif strings > 1:
                    why = (f"These {strings} strings are paralleled ahead of one fuse. That fuse has to be at least "
                           f"{dev_min} A for the wire, and each module string needs protection at no more than "
                           f"{fmt(max_fuse)} A. One fuse cannot do both: change the layout. Land each string on its "
                           "own fused input, or keep the strings on the input few enough that no fuse is needed.")
                else:
                    why = (f"No standard fuse sits between {fmt(dev_min_amps)} A and the module's {fmt(max_fuse)} A "
                           "maximum. Ask the module maker, or rearrange so the fuse is not needed.")
                r.check(f"String fuse: at least {dev_min} A and no more than the module's {fmt(max_fuse)} A", fits,
                        why)
    elif inputs.get("strings_on_combiner") not in (None, "") or inputs.get("module_max_fuse_amps") not in (None, ""):
        raise ValueError("strings_on_combiner and module_max_fuse_amps decide a source circuit's string fuse. Take "
                         "them out for this circuit.")

    # ---- the wire given, or the smallest that works
    given = need(inputs, "size", str, default="").strip()
    if given and given not in sizes:
        raise ValueError(f"{given} {mat_name} is not in the ampacity table. Ask the user to confirm the size.")
    pick = given or (smallest if fuse_needed else smallest_no_fuse)
    if pick is None:
        raise ValueError(f"No single {mat_name} wire in the table carries {fmt(imax)} A here. Run parallel sets or "
                         "split the circuit; this calculator works one set.")
    s = solve(pick)
    wire = _sz(pick)
    r.step(f"{wire} {mat_name} {ins_name} at the terminals", f"the {s['term']} column (the cooler of the terminals "
           "and the insulation)", f"{fmt(s['cap'])} A against {fmt(need_terminal)} A", "carries it" if s["c1"]
           else "short")
    r.step(f"{wire} {mat_name} after heat and bundling", f"{ins_col} column x {fa:.4f} x {fb:g}",
           f"{fmt(s['base'])} A x {fa:.4f} x {fb:g} = {fmt(s['derated'])} A against {fmt(imax)} A",
           "carries it" if s["c2"] else "short")
    r.check(f"Wire at the terminals: {wire} {mat_name} at {s['term']}, {fmt(s['cap'])} A of {fmt(need_terminal)} A "
            "needed", s["c1"], "Maximum current x 1.25, no heat or bundling, read in the terminal column.")
    r.check(f"Wire after heat and bundling: {fmt(s['derated'])} A of {fmt(imax)} A needed", s["c2"],
            f"{amb:.1f} C and {ccc} current-carrying wires.")
    ocpd = need(inputs, "ocpd_amps", default=0.0, minimum=0, maximum=6000) or None
    if fuse_needed:
        r.check(f"Device protects the wire: {wire} {mat_name} allows up to {s['device_ok'] or 0} A, "
                f"{dev_min} A needed", s["c3"],
                "The device has to be at least 125 percent of the maximum current, and no larger than the wire "
                "allows (believed to match 240.4, with the next size up where the ampacity is not a standard rating)."
                + (f" Small-wire limit {s['lim']} A." if s["lim"] else ""))
    if ocpd is not None:
        low_ok = ocpd >= dev_min_amps - 1e-9
        high_ok = bool(s["device_ok"]) and ocpd <= s["device_ok"] + 1e-9
        r.check(f"The {fmt(ocpd)} A device you have", low_ok and high_ok,
                "" if low_ok and high_ok else
                (f"Under {fmt(dev_min_amps)} A, the 125 percent minimum." if not low_ok else
                 f"Over the {s['device_ok']} A the wire allows."))
        if kind == "source" and inputs.get("module_max_fuse_amps") not in (None, ""):
            mf = need(inputs, "module_max_fuse_amps", minimum=1, maximum=60)
            r.check(f"The {fmt(ocpd)} A fuse against the module's maximum series fuse", ocpd <= mf + 1e-9,
                    f"The module allows {fmt(mf)} A at most.")
    if estimated:
        # worked both ends: a clean pass is earned at the heavy end, a failure at the light end
        light_ok = (s["cap"] >= imax_light * wire_mult - 1e-9 and s["derated"] >= imax_light - 1e-9)
        if light_ok and not all(s[k] for k in ("c1", "c2")):
            for c in r.checks:
                if c.name.startswith("Wire") and c.state == "fail":
                    c.passed, c.state = True, "marginal"
                    c.detail = ("MARGINAL. It carries the light end of the kW estimate and not the heavy end. Read "
                                "the inverter's maximum continuous output current off its data sheet.")

    if chicago.on():
        r.warn("City of Chicago: the city's amendments to Articles 690 and 705 are not keyed in this pack. Check "
               "Title 14E and the city's solar permit rules.")
    r.warn("The equipment grounding conductor is sized from the device by the grounding table (believed to match "
           "690.45 and 250.122); run the grounding calculator for it.")
    if dc:
        r.warn("At 100 kW or greater, the code allows a documented, stamped engineering method for the maximum "
               "current (believed to match 690.8(A)(1) in 2017, where it sits beside the 125 percent rule, and the "
               "second method of 690.8(A)(1) in 2020 and 2023). This works the 125 percent method.")
    r.warn("Which code applies: " + " ".join(pv_common.edition_lines([
        ("PV source and output circuit current", "690.8(A)(1)", "690.8(A)(1), first method", "690.8(A)(1), first "
         "method"),
        ("Inverter output circuit current", "690.8(A)(3)", "690.8(A)(1)(e) and 705.28(A)", "705.28(A)"),
        ("Roof sun adder", "33 C under 7/8 in", "33 C under 7/8 in, not keyed: a 2020 job is worked on both keyed "
         "editions and the 2017 run matches", "33 C under 3/4 in"),
    ])) + " " + pv_common.EDITION_NOTE + " Your city or state may amend it; check your local rules.")

    failed = [c.name for c in r.checks if c.state == "fail"]
    marg = [c for c in r.checks if c.state == "marginal"]
    if failed:
        r.answer["FAILED"] = "; ".join(failed)
    if marg:
        r.answer["MARGINAL"] = "; ".join(c.name for c in marg) + ". " + marg[0].detail.replace("MARGINAL. ", "")
    r.answer["maximum circuit current"] = (f"{fmt(imax)} A" if not estimated else
                                           f"{fmt(imax_light)} A to {fmt(imax)} A (from kW, worked both ends)")
    r.answer["wire has to carry"] = (f"{fmt(need_terminal)} A at the terminals, and {fmt(imax)} A after heat and "
                                     "bundling")
    ok = all(s[k] for k in ("c1", "c2")) and (s["c3"] or not fuse_needed)
    wire_marg = any(c.state == "marginal" and c.name.startswith("Wire") for c in r.checks)
    r.answer["wire"] = (f"{wire} {mat_name} {ins_name} " + ("works" if ok else "is marginal" if wire_marg else
                                                             "does not work") +
                        f": {fmt(s['cap'])} A at {s['term']}, {fmt(s['derated'])} A after heat and bundling")
    if kind == "source" and not fuse_needed:
        r.answer["overcurrent device"] = f"not needed; if one is used, at least {dev_min} A"
    else:
        r.answer["overcurrent device"] = f"{dev_min} A minimum" + (
            f", {s['device_ok']} A largest on this wire" if s["device_ok"] else "")
    if given and not ok:
        alt = smallest if fuse_needed else smallest_no_fuse
        if alt:
            r.answer["smallest wire that works"] = f"{_sz(alt)} {mat_name} {ins_name}"
            local_codes.uses(material=material, size=alt, use="current", offer=True, where="the wire to pull",
                             answer_key="smallest wire that works", circuit="power")
    else:
        local_codes.uses(material=material, size=pick, use="current", picked=not given, where="the PV circuit wire",
                         answer_key="wire", circuit="power")

    r.figure_svg = _figure(name, imax, need_terminal, dev_min, s, wire, mat_name, ins_name, amb, ccc, r)
    return r


def _figure(name, imax, need_terminal, dev_min, s, wire, mat_name, ins_name, amb, ccc, r) -> str:
    c = svg.Canvas(900, 560, "PV circuit: the double 125 percent", f"{name}, {wire} {mat_name} {ins_name}")
    rows = [("Maximum circuit current", imax, svg.ACCENT),
            ("x 1.25 at the terminals", need_terminal, svg.ACCENT),
            ("Smallest device", float(dev_min), svg.INK),
            (f"Wire at {s['term']} terminals", s["cap"], svg.OK if s["c1"] else svg.RISK),
            ("After heat and bundling", s["derated"], svg.OK if s["c2"] else svg.RISK)]
    top = max(v for _, v, _ in rows) * 1.15
    x0, w, y = 330, 440, 110
    for label, v, color in rows:
        c.text(x0 - 12, y + 16, label, 13, svg.INK, "end", "600")
        c.rect(x0, y, w, 22, svg.BG, svg.BORDER, 1, rx=4)
        c.rect(x0, y, w * v / top, 22, color, "none", 0, rx=4)
        c.text(x0 + w * v / top + 8, y + 16, f"{fmt(v)} A", 13, svg.INK, "start", "700")
        y += 52
    bad = [ch for ch in r.checks if ch.state == "fail"]
    marg = [ch for ch in r.checks if ch.state == "marginal"]
    if bad:
        c.verdict(28, 420, False, bad[0].name.split(":")[0])
    elif marg:
        c.tag(28, 420, "MARGINAL  see the worksheet for what settles it", svg.ACCENT_TINT, svg.ACCENT, svg.INK, 13,
              anchor="start")
    else:
        c.verdict(28, 420, True, f"{wire} {mat_name} carries {fmt(need_terminal)} A and {fmt(imax)} A. "
                                 f"Device {dev_min} A")
    c.text(28, 378, f"Heat and bundling: {amb:.0f} C at the wire, {ccc} current-carrying wires in the pipe.", 13,
           svg.SECONDARY)
    c.text(28, 470, "Two 125 percents: one for sun brighter than the test, one so the wire and device run cool.", 13,
           svg.SECONDARY)
    c.caption("Current, wire and device for one PV circuit. Not voltage drop, the ground wire, or conduit fill.")
    return c.render()
