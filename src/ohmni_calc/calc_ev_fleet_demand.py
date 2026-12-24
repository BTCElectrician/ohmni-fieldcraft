"""EV fleet demand: a feeder and transformer for a site of chargers, with and without an energy management system.
Built to contracts/ev-fleet-demand.md.

Each group of chargers counts at its input off the plate (a DC fast charger's checked against its output), at
1.25 as continuous load (believed to match 625.41 and 625.42), at the larger of 7,200 VA or the nameplate in NEC 2023
(220.57). Without an energy management system there is no demand factor: every charger counts in full. With one,
the EV load is the system's setpoint (625.42; 625.42(A), 750.30 and 220.70 in NEC 2023), and that is the only
diversity this calculator takes.

  Feeder: device at least 1.25 x the continuous load plus the rest, next standard size up; the wire carries the same
    at the terminal column and is protected by the device (215.2(A)(1)(a), 215.3, 240.4, believed).
  Transformer: kVA = 1.732 x V x the highest line current / 1000 (V x I / 1000 single-phase), the way the
    transformer tools size a load, then the next standard size from the transformer size list.

Answers the feeder and transformer the site needs without management and with it, checks an existing transformer
if given, and checks the setpoint against the energy the fleet needs each night if given.
"""
from __future__ import annotations

from . import calc_transformer  # noqa: F401  registers transformer_kva_standard
from . import ev_common as ev
from . import local_codes, svg, tables
from .core import SQRT3, Result, fmt, line_to_line, name_text, need, phase_of, register, yes_no
from .display import gap, half_up, never_zero, operands, pair

NAME = "ev-fleet-demand"

tables.TABLES["ev_fleet_energy"] = {
    "basis": "product",
    "believed_to_match": "Not a code value: this pack's own floor. Energy into the vehicles is less than what the "
                         "chargers take from the line: charger losses and power factor. A setpoint is taken to cover a "
                         "night's charging cleanly only when its kVA is at least this many times the kWh needed over "
                         "the hours, or more when the job's own chargers show it: the larger of this floor and the "
                         "worst input kVA / output kW among the groups that give an output, never less than the "
                         "floor. Between that and 1.0 it is MARGINAL until the charger maker's efficiency and power "
                         "factor settle it. A group with no output given rests on the floor, and the charger maker's "
                         "efficiency and power factor have to confirm it.",
    "values": {"line kVA per kW into the vehicles, floor": 1.10},
}
ENERGY_X = float(tables.TABLES["ev_fleet_energy"]["values"]["line kVA per kW into the vehicles, floor"])

EXAMPLE = {
    "phase": 3,
    "volts": 480,
    "charger_groups": [
        {"name": "DC fast, depot lane", "count": 4, "kind": "dc fast", "phase": 3, "volts": 480,
         "nameplate_input_kva": 165, "output_kw": 150},
        {"name": "Level 2, overnight", "count": 24, "kind": "level 2", "phase": 1, "volts": 208,
         "nameplate_input_amps": 40},
    ],
    "other_load_amps": 30,
    "other_load_continuous": "yes",
    "management": {"setpoint_amps": 600},
    "material": "cu",
    "terminals_75c": "yes",
    "energy_needed_kwh": 3600,
    "charging_window_hours": 10,
}

TALK = [
    "What is the system at the feeder or the transformer secondary: single-phase or three-phase, and the volts line "
    "to line?",
    "Each group of chargers: how many, Level 2 or DC fast, single-phase or three-phase, the voltage each is connected "
    "at, and the INPUT off the plate in amps, kVA, or kW with its power factor. For DC fast, the output kW too.",
    "Any amp settings turned down and locked so only qualified people can change them?",
    "Anything else on this feeder besides the chargers, in amps on the heaviest line? Zero if it only feeds the "
    "chargers. Does it run three hours or more?",
    "Will an energy management system cap the chargers? Its setpoint in amps on the feeder, or in kVA.",
    "Copper or aluminum feeder? Are the terminals listed and marked 75 C?",
    "Is there a transformer there already? Its kVA.",
    "How much energy does the fleet need each night, in kWh into the vehicles, and how many hours do they sit on "
    "the chargers?",
]

GROUP_KEYS = ("name", "count")


def _a(x: float) -> str:
    """Amps to the tenth, a half rounded up."""
    return half_up(x, 1)


def _kva(volts: float, phase: int, amps: float) -> float:
    return (SQRT3 if phase == 3 else 1.0) * volts * amps / 1000.0


@register(NAME, "A feeder and transformer for a fleet or DC fast charging site, with and without an energy "
          "management system. No demand factor without one.", EXAMPLE, TALK, contract=True)
def ev_fleet_demand(inputs: dict) -> Result:
    if not ev._given(inputs, "phase"):
        raise ValueError("Missing input: phase. Ask whether the feeder is single-phase or three-phase.")
    phase = phase_of(inputs.get("phase"), "phase")
    volts = need(inputs, "volts", float, minimum=100, maximum=600)
    if phase == 3:
        line_to_line(volts, phase, "volts")
    groups = inputs.get("charger_groups")
    if not isinstance(groups, list) or not groups:
        raise ValueError("Missing input: charger_groups, a list of the chargers, one entry per kind (count, kind, "
                         "phase, volts, and the input off the plate). Ask for them. Do not guess.")
    if not ev._given(inputs, "material"):
        raise ValueError("Missing input: material. Ask whether the feeder is copper or aluminum. Aluminum takes a "
                         "bigger wire, so it is never assumed.")
    material = tables.mat(inputs.get("material"))
    marked = yes_no(inputs.get("terminals_75c"), "terminals_75c") if ev._given(inputs, "terminals_75c") else False
    largest, allowed = ev.largest_wire(inputs)
    if "other_load_amps" not in inputs or inputs.get("other_load_amps") in (None, ""):
        raise ValueError("Missing input: other_load_amps. Ask what else this feeder carries besides the chargers, in "
                         "amps on its heaviest line. Zero if it only feeds the chargers. Do not guess.")
    other = need(inputs, "other_load_amps", float, minimum=0, maximum=6000)
    other_cont = False
    if other > 0:
        if not ev._given(inputs, "other_load_continuous"):
            raise ValueError("Missing input: other_load_continuous. Ask whether the other load runs three hours or "
                             "more, yes or no.")
        other_cont = yes_no(inputs.get("other_load_continuous"), "other_load_continuous")
    idle_cont = None
    if other == 0 and ev._given(inputs, "other_load_continuous"):
        idle_cont = yes_no(inputs.get("other_load_continuous"), "other_load_continuous")

    r = Result(NAME, "EV fleet and fast charging site", inputs, {})
    ev.edition_step(r)
    r.use_table("ev_continuous_load")
    r.use_table("continuous_load_factor")
    r.use_table("ev_load_management")
    ed = ev.edition()
    if idle_cont is not None:
        r.step("Other load", "none on this feeder, so whether it runs three hours or more changes nothing",
               f"0 A, continuous: {'yes' if idle_cont else 'no'}", "0 A")
    # loads: as counted in the feeder (the 7,200 VA floor in NEC 2023). drawn: what the chargers actually take,
    # for the energy check; the floor is a counting rule, not power.
    loads, drawn, summary, total_count, behind, full_va = [], [], [], 0, [], 0.0
    ratios, no_output = [], []      # (name, input kVA / output kW) where the output is given; names where it is not
    for i, g in enumerate(groups):
        if not isinstance(g, dict):
            raise ValueError(f"charger_groups[{i}] has to be a set of named values. Compare with the example.")
        name = str(name_text(g.get("name"), f"charger_groups[{i}].name") or f"Group {i + 1}")
        count = int(need(g, "count", int, minimum=1, maximum=2000))
        block = {k: v for k, v in dict.items(g) if k not in GROUP_KEYS}
        for k in block:
            g.get(k)        # marks each key read on the tracked input, so a misspelled key is still refused
        c = ev.read_charger(block, f"charger_groups[{i}].")
        r.step(f"{name}: the charger", "as you gave it", f"{count} x {c['kind']}, "
               f"{'three' if c['phase'] == 3 else 'single'}-phase, {fmt(c['volts'])} V", c["how"])
        if c["output_kw"] is not None:
            ratio = c["va"] / 1000.0 / c["output_kw"]
            ratios.append((name, ratio))
            r.step(f"{name}: input against output", "input kVA / output kW, over 1 by the charger's losses",
                   f"{fmt(c['va'] / 1000.0, 2)} / {fmt(c['output_kw'], 2)}", f"{ratio:.3f}")
            if ratio < 1.03:
                r.warn(f"{name}: the input is within 3 percent of the output. A charger loses more than that. Check "
                       "that the input figure is the input line off the plate.")
        else:
            no_output.append(name)
        amps = ev.counted_amps(r, c, f"{name}: each charger's input")
        va = ev.counted_va(r, c, amps, f"{name}: each charger")
        how = ev.placement(c, phase, volts)
        r.step(f"{name}: where it sits", "on the feeder's lines", ev.placement_words(how, c, phase, volts), how)
        if how.endswith("x"):
            behind.append(name)
        loads.append((count, va, how))
        drawn.append((count, amps * c["div"], how))
        full_va += count * amps * c["div"]
        summary.append(f"{count} x {name} at {fmt(va)} VA")
        total_count += count
    ev_u, lines, spread = ev.line_amps(phase, volts, loads)
    ev.transformer_warning(r, behind)
    r.step("EV load, no management", "every charger in full (no demand factor without an energy management "
           "system), single-phase ones spread over the lines, currents added as phasors; the highest line", spread,
           f"{_a(ev_u)} A")

    # ---- management
    man = inputs.get("management")
    ev_m = None
    if man not in (None, ""):
        if not isinstance(man, dict):
            raise ValueError("Input 'management' has to be a set of named values: setpoint_amps, or setpoint_kva, or "
                             "setpoint_kw with setpoint_power_factor.")
        forms = [k for k in ("setpoint_amps", "setpoint_kva", "setpoint_kw") if ev._given(man, k)]
        extra = [k for k in dict.keys(man) if k not in ("setpoint_amps", "setpoint_kva", "setpoint_kw",
                                                       "setpoint_power_factor")]
        if extra:
            raise ValueError(f"Input 'management.{extra[0]}' is not taken. Give setpoint_amps, or setpoint_kva, or "
                             "setpoint_kw with setpoint_power_factor.")
        if len(forms) != 1:
            raise ValueError("Give the energy management setpoint one way: setpoint_amps on the feeder's lines, or "
                             "setpoint_kva, or setpoint_kw with setpoint_power_factor.")
        f = forms[0]
        div = (SQRT3 if phase == 3 else 1.0) * volts
        if f == "setpoint_amps":
            ev_m = need(man, f, float, minimum=1, maximum=6000)
            words = f"{fmt(ev_m)} A as given"
        else:
            size = need(man, f, float, minimum=1, maximum=5000)
            if f == "setpoint_kw":
                if not ev._given(man, "setpoint_power_factor"):
                    raise ValueError("Missing input: management.setpoint_power_factor. A setpoint in kW needs the "
                                     "chargers' power factor to make amps, or give it in amps or kVA.")
                pf = need(man, "setpoint_power_factor", float, minimum=0.5, maximum=1.0)
                size = size / pf
            ev_m = size * 1000.0 / div
            words = f"{fmt(size)} kVA x 1000 / {fmt(div)}"
        if f != "setpoint_kw" and ev._given(man, "setpoint_power_factor"):
            raise ValueError("Input 'management.setpoint_power_factor' goes with setpoint_kw only.")
        pointer = tables.TABLES["ev_load_management"]["values"][f"pointer, NEC {ed}"]
        r.step("EV load, managed", f"the energy management system's setpoint stands as the EV load ({pointer}, NEC "
               f"{ed})", words, f"{_a(ev_m)} A")
        if ev_m >= ev_u - 1e-9:
            r.step("The setpoint against the chargers", "a setpoint at or over every charger in full limits nothing",
                   f"{_a(ev_m)} against {_a(ev_u)}", f"{_a(ev_u)} A, the chargers in full")
            r.warn(f"The setpoint, {_a(ev_m)} A, is at or over all the chargers in full, {_a(ev_u)} A. It limits "
                   "nothing, so the managed answer is the same as the unmanaged one.")
            ev_m = ev_u

    # ---- feeder and transformer for each case
    r.use_table("standard_ocpd")
    r.use_table("ampacity_" + material)
    r.use_table("terminal_temperature_rule")
    r.use_table("transformer_kva_standard")
    r.use_table("ev_common_wire_sizes")
    sizes = tables.TABLES["transformer_kva_standard"]["values"]["three-phase" if phase == 3 else "single-phase"]
    big = []
    cases = [("no management", ev_u)] + ([("managed", ev_m)] if ev_m is not None else [])
    out = {}
    for label, evl in cases:
        cont = evl + (other if other_cont else 0.0)
        non = 0.0 if other_cont else other
        minimum = ev.CONT * cont + non
        r.step(f"Feeder, {label}: least device and wire ampacity", "1.25 x the continuous load + the rest "
               "(215.2(A)(1)(a), 215.3)", f"1.25 x {_a(cont)} + {_a(non)}", f"{_a(minimum)} A")
        try:
            device = tables.next_standard_ocpd(minimum)
        except ValueError:
            raise ValueError(f"The feeder, {label}, needs {_a(minimum)} A, more than the largest standard rating in "
                             "this pack's list. Split the site over more than one feeder.") from None
        sets, size, each, col, up, fewer = ev.pick_wire(material, device, minimum, marked, largest)
        wire = ev.size_words(sets, size, material)
        r.step(f"Feeder, {label}: device and wire", "next standard device; the smallest wire at the terminal column "
               "that carries the minimum and that the device protects (240.4(B)); " + ev.wire_rule(largest, allowed),
               f"{_a(minimum)} A; {wire} carries {fmt(each * sets)} A at {col}", f"{device} A, {wire}")
        if fewer:
            r.step(f"Feeder, {label}: a bigger size", "a size over the limit would do it in fewer sets",
                   f"over {ev.size_name(largest)}", f"{ev.size_words(*fewer, material)}, if you allow it with "
                   "largest_wire_size")
        key = f"feeder, {label}"
        local_codes.uses(size=size, material=material, volts=volts, use="feeder", picked=True,
                         where=f"the feeder, {label}", circuit="power", answer_key=key)
        amps = evl + other
        kva = _kva(volts, phase, amps)
        r.step(f"Transformer, {label}: the load", "1.732 x V x the highest line current / 1000" if phase == 3 else
               "V x I / 1000", f"1.732 x {fmt(volts)} x {_a(amps)} / 1000" if phase == 3 else
               f"{fmt(volts)} x {_a(amps)} / 1000", f"{fmt(kva, 1)} kVA")
        bigger = [k for k in sizes if k >= kva - 1e-9]
        if bigger:
            pick = bigger[0]
            r.step(f"Transformer, {label}: next standard size", "the first size in the list at or over the load",
                   f"{fmt(kva, 1)} kVA", f"{fmt(pick)} kVA, {fmt(kva / pick * 100, 0)}% loaded")
            tx = f"{fmt(kva, 1)} kVA of load, so the next standard size, {fmt(pick)} kVA ({fmt(kva / pick * 100, 0)}% loaded)"
        else:
            tx = f"{fmt(kva, 1)} kVA of load, more than the largest size in this pack's list ({fmt(sizes[-1])} kVA)"
            r.step(f"Transformer, {label}: next standard size", "none in the list", f"{fmt(kva, 1)} kVA", tx)
        big += ev.large_device_notes(r, device, phase, volts, f"the {device} A feeder, {label}", False)
        out[label] = {"device": device, "wire": wire, "col": col, "minimum": minimum, "kva": kva, "tx": tx,
                      "amps": amps}

    # ---- an existing transformer
    runs = "managed" if ev_m is not None else "no management"
    if ev._given(inputs, "transformer_kva"):
        have = need(inputs, "transformer_kva", float, minimum=3, maximum=10000)
        kva = out[runs]["kva"]
        ok = kva <= have + 1e-9
        r.check(f"Transformer {fmt(have)} kVA, {runs}", ok,
                f"{fmt(kva, 1)} kVA of load, {fmt(kva / have * 100, 0)}% loaded." if ok else
                f"{fmt(kva, 1)} kVA of load: over by {never_zero(kva - have, fmt(kva - have, 1))} kVA, {fmt(kva / have * 100, 0)}% loaded.")
        if runs == "managed" and out["no management"]["kva"] > have + 1e-9:
            r.warn(f"Without the energy management system the site would put {fmt(out['no management']['kva'], 1)} kVA "
                   f"on the {fmt(have)} kVA transformer. The system has to be working and its setpoint locked.")

    # ---- the night's energy
    has_e, has_h = ev._given(inputs, "energy_needed_kwh"), ev._given(inputs, "charging_window_hours")
    if has_e != has_h:
        raise ValueError("Give energy_needed_kwh and charging_window_hours together: the kWh the fleet needs and the "
                         "hours it sits on the chargers.")
    if has_e:
        r.use_table("ev_fleet_energy")
        kwh = need(inputs, "energy_needed_kwh", float, minimum=1, maximum=500000)
        hours = need(inputs, "charging_window_hours", float, minimum=0.25, maximum=24)
        avg = kwh / hours
        r.step("Average power the fleet needs", "kWh into the vehicles / hours on the chargers",
               f"{fmt(kwh)} / {fmt(hours)}", f"{fmt(avg, 1)} kW")
        if ev_m is None:
            have_kva = full_va / 1000.0
            r.step("What the chargers can take", "every charger in full at its own input, its VA added (not the "
                   "7,200 VA floor, a counting rule; not 1.732 x V x the highest line, which overstates an unbalanced "
                   "site)", f"{fmt(full_va)} / 1000", f"{fmt(have_kva, 1)} kVA")
        else:
            ev_drawn = ev.line_amps(phase, volts, drawn)[0]
            share = max(0.0, min(1.0, (ev_m - other) / ev_drawn)) if ev_drawn else 0.0
            have_kva = full_va / 1000.0 * share
            shown = fmt(have_kva, 1)
            kva_t, ev_t, other_t, drawn_t = operands(
                lambda k, e, o, w: k * max(0.0, min(1.0, (e - o) / w)) if w else 0.0,
                (full_va / 1000.0, ev_m, other, ev_drawn), shown, show=lambda x: fmt(x, 1)) \
                if ev_drawn else (fmt(full_va / 1000.0, 1), _a(ev_m), _a(other), _a(ev_drawn))
            r.step("What the chargers can take", "the chargers in full at their own input, cut back in proportion to "
                   "(setpoint - other load) / the chargers' highest line in full: the setpoint taken as watching the "
                   "whole feeder, so the other load comes out of it (the safe side for energy)",
                   f"{kva_t} x ({ev_t} - {other_t}) / {drawn_t}", f"{shown} kVA")
        x, basis, unknown = _losses(r, ratios, no_output)
        heavy = avg * x
        if have_kva >= heavy - 1e-9:
            r.check("Energy for the night", True,
                    f"{fmt(have_kva, 1)} kVA against {fmt(avg, 1)} kW needed. Covers it: {fmt(heavy, 1)} kVA with "
                    f"the charger losses at {basis}." + (
                        f" {', '.join(unknown)} {'gives' if len(unknown) == 1 else 'give'} no output: the charger "
                        "maker's efficiency and power factor have to confirm it." if unknown else ""))
        elif have_kva >= avg - 1e-9:
            have_t, heavy_t = pair(have_kva, heavy)
            r.check("Energy for the night", True,
                    f"MARGINAL. {have_t} kVA against {fmt(avg, 1)} kW needed. Covers the energy into the vehicles but "
                    f"is short of {heavy_t} kVA, the charger losses at {basis}. The charger maker's efficiency and "
                    "power factor settle it, or raise the setpoint or the hours.")
        else:
            have_t, avg_t = pair(have_kva, avg)
            r.check("Energy for the night", False,
                    f"{have_t} kVA against {avg_t} kW needed. Short by {gap(avg - have_kva)} kW even with no losses. "
                    f"The fleet will not finish charging in {fmt(hours)} hours. Raise the setpoint, add hours, or add "
                    "capacity.")

    # ---- answer
    failed = [x.name for x in r.checks if x.state == "fail"]
    marginal = [x.name for x in r.checks if x.state == "marginal"]
    u = out["no management"]
    head = f"No management: {u['device']} A feeder, {fmt(u['kva'], 1)} kVA"
    if "managed" in out:
        m = out["managed"]
        head += f". Managed: {m['device']} A feeder, {fmt(m['kva'], 1)} kVA"
    r.answer["answer"] = head
    if marginal:
        r.answer["MARGINAL"] = "; ".join(marginal)
    if failed:
        r.answer["FAILED"] = "; ".join(failed)
    for label, o in out.items():
        r.answer[f"feeder, {label}"] = f"{o['device']} A device, {o['wire']} at {o['col']} ({_a(o['minimum'])} A " \
                                       "minimum)"
        r.answer[f"transformer, {label}"] = o["tx"]
    r.answer["chargers"] = f"{total_count} in all: " + "; ".join(summary)
    r.answer["EV load"] = f"{_a(ev_u)} A on the highest line in full" + (
        f", {_a(ev_m)} A managed" if ev_m is not None else "")
    r.answer["demand factor"] = ("none: without an energy management system every charger counts in full. The "
                                 "setpoint is the only diversity taken.")
    r.answer["not checked"] = ("Voltage drop, ambient and bundling (wire-derating), fault current, each charger's "
                               "branch circuit (ev-branch-circuit), the utility's service rules, and harmonics from "
                               "the chargers" + "".join(f"; {x}" for x in big) + ".")

    r.warn("No demand factor was taken. Fleet charging runs many chargers at full output for hours together, and "
           "without an energy management system the code counts each one in full.")
    r.warn("The transformer is sized to the load the way the transformer tools size it. Hours of charging at full "
           "output keep it hot: ask the engineer and the utility what margin to carry, and whether the chargers' "
           "harmonics call for a K-rated unit.")
    if ev_m is not None and other > 0:
        r.warn("The feeder and transformer take the setpoint as the chargers alone, with the other load added on top. "
               "If the energy management system watches the whole feeder, that counts the other load twice, the safe "
               "side for sizing. The energy check takes it the other way, the setpoint watching the whole feeder so "
               "the chargers get only what the other load leaves, the safe side for charging. Ask which it watches.")
    if ev_m is not None:
        r.warn("An energy management system used to size the feeder has to be the kind the code accepts "
               f"({tables.TABLES['ev_load_management']['values'][f'pointer, NEC {ed}']}, NEC {ed}), with a setpoint "
               "only qualified people can raise. Put the setpoint on the drawings.")
    if has_e:
        r.warn("The energy check uses average power, the kWh over the hours, as if every vehicle is plugged in the "
               "whole time and charges at an even rate with no taper near full. Vehicles that come in late, leave "
               "early or slow down near full need more than this.")
    r.warn("Every EV code value here is from memory and unverified: section numbers, the 1.25 and the 7,200 VA are "
           "believed to match your book. Check them.")
    r.figure_svg = _figure(out, ev_u, ev_m, other, failed, marginal)
    return r


def _losses(r: Result, ratios: list, no_output: list) -> tuple:
    """Line kVA per kW into the vehicles: the larger of the pack's floor and the worst ratio the job's own groups
    give (input kVA / output kW, only where the output is given), never under the floor. Steps it and returns the
    figure and the words for the check: which figure was used and why."""
    floor_t = f"{ENERGY_X:.2f}"
    worst = max(ratios, key=lambda g: g[1]) if ratios else None
    if worst is not None and worst[1] > ENERGY_X + 1e-9:
        x, x_t = worst[1], f"{worst[1]:.3f}"
        basis = (f"{x_t} kVA per kW, the worst of the job's own plates ({worst[0]}: input over output), over this "
                 f"pack's {floor_t} floor")
    else:
        x, x_t = ENERGY_X, floor_t
        basis = f"{floor_t} kVA per kW, this pack's floor (" + (
            "no plate here shows worse)" if ratios else "no group gives its output)")
    shown = [f"{n} {v:.3f}" for n, v in ratios] + [f"{n}: no output given" for n in no_output]
    r.step("Line kVA per kW into the vehicles", "the larger of this pack's floor and the worst input kVA / output kW "
           "among the groups that give an output, never under the floor"
           + ("; a group with no output given rests on the floor, and the charger maker's efficiency and power "
              "factor have to confirm it" if no_output else ""),
           f"floor {floor_t}; " + "; ".join(shown), x_t)
    return x, basis, no_output


def _figure(out, ev_u, ev_m, other, failed, marginal) -> str:
    cv = svg.Canvas(900, 560, "EV fleet and fast charging site",
                    "Feeder device and transformer size, without and with an energy management system")
    labels = list(out)
    top = max(o["device"] for o in out.values()) * 1.12
    base, height = 400, 250
    sy = height / top
    for i, label in enumerate(labels):
        o = out[label]
        x = 150 + i * 300
        evl = ev_u if label == "no management" else ev_m
        h_ev = 1.25 * evl * sy
        cv.rect(x, base - h_ev, 90, h_ev, svg.ACCENT, "none", 0)
        rest = (o["minimum"] - 1.25 * evl) * sy
        if rest > 0.5:
            cv.rect(x, base - h_ev - rest, 90, rest, svg.STEEL, "none", 0)
        dy = base - o["device"] * sy
        cv.line(x - 20, dy, x + 110, dy, svg.INK, 2, dash="6 4")
        cv.text(x + 118, dy + 5, f"{o['device']} A device", 13, svg.INK, "start", "700")
        top_y = base - o["minimum"] * sy
        if base - top_y > 40:       # inside the bar, clear of the device line just above it
            cv.text(x + 45, top_y + 24, f"{_a(o['minimum'])} A", 13, "white", "middle", "700")
        else:
            cv.text(x + 45, top_y - 10, f"{_a(o['minimum'])} A", 13, svg.INK, "middle", "700")
        cv.text(x + 45, base + 24, label.upper(), 13, svg.INK, "middle", "700")
        cv.text(x + 45, base + 44, o["wire"], 12, svg.SECONDARY, "middle")
        cv.tag(x + 45, base + 76, f"{fmt(o['kva'], 1)} kVA", svg.ACCENT_TINT, svg.ACCENT, svg.INK, 13)
    cv.line(120, base, 800, base, svg.INK, 1.5)
    cv.legend(720, 130, [(svg.ACCENT, "chargers x 1.25"), (svg.STEEL, "other load")])
    if failed:
        cv.text(720, 200, "FAIL: see checks", 13, svg.RISK, "start", "700")
    elif marginal:
        cv.text(720, 200, "MARGINAL: see checks", 13, svg.SECONDARY, "start", "700")
    cv.caption("Feeder minimum on the highest line with the device over it; transformer load in kVA below. Not to "
               "scale with the transformer.")
    return cv.render()
