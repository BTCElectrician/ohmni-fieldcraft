"""Power: kVA, kW, kVAR, amps, volts, and power factor, single-phase or three-phase.

Give any workable set and it fills in the rest:
  kVA = k x V x I / 1000, where k is 1.732 for three-phase and 1 for single-phase
  kW = kVA x PF
  kVAR = square root of (kVA squared minus kW squared)

Three-phase amps from a total are the amps on each phase only when the load is balanced. Give the load on each
phase (kva_per_phase or kw_per_phase) to get each phase's amps. A motor's nameplate kW is shaft output, so the
kW is said as input or motor output, and motor output needs the efficiency to reach the electrical input.
"""
from __future__ import annotations

import math

from . import svg
from .core import SQRT3, Result, edge_pct, fmt, line_to_line, need, phase_of, register, yes_no

EXAMPLE = {
    "phase": 3,
    "volts": 208,
    "kva": 75,
    "power_factor": 0.85,
}

TALK = [
    "Single-phase or three-phase?",
    "What voltage, in volts? On three-phase it is line to line: 208 or 480, never 120 or 277.",
    "What do you know: kVA, kW, amps, or some of each? Say which unit each number is in. kVA and MVA, kW and kWh "
    "are easy to mix up.",
    "If you have kW: is that what it draws (a heater, a meter, an input rating), or a motor's nameplate kW, which is "
    "what the shaft puts out? For a motor, what is the efficiency on the nameplate, like 0.91?",
    "Do you know the power factor? It is a decimal like 0.85. The nameplate or the submittal has it.",
    "Is this a panel or a mix of loads on three-phase? Give the load on each phase, A, B, and C, in kVA or kW, off "
    "the panel schedule or a clamp reading. The amps from a total are right only when the phases are balanced.",
]

_KEYS = ("kva", "kw", "amps", "volts", "power_factor")
# plausible field ranges: a typo past these is a question, not an answer
_RANGE = {"kva": (0, 100000, "kVA. If the user said MVA, pass it with the unit, like '1.5 MVA'."),
          "kw": (0, 100000, "kW. If the user gave kWh off a bill, that is energy, not power; ask for kW."),
          "amps": (0, 20000, "amps."),
          "volts": (12, 34500, "volts.")}

# One tolerance for readings that should agree, everywhere in this calculator. Inside it the gap is rounding and
# the figure carried forward is the one that gives more amps. Outside it the readings disagree.
TOL_PERCENT = 2.0

_KW_INPUT = ("input", "electrical", "electricalinput", "inputkw", "kwinput", "draw", "drawn", "draws", "measured",
             "metered", "meter", "meterreading", "load", "heater", "inputrating")
_KW_OUTPUT = ("motoroutput", "output", "shaft", "shaftoutput", "motor", "motornameplate", "nameplateoutput",
              "ratedoutput", "mechanical", "motorshaft", "outputkw", "kwoutput")


def power_factor_input(inputs, key="power_factor", floor=0.2):
    """A power factor as a decimal, or None when it was not given. '85%', 85, or 0 is a question: give 0.85.
    Under `floor` is refused as a slip. The power calculator passes 0.05; other calculators keep 0.2."""
    v = inputs.get(key)
    if v in (None, ""):
        return None
    if isinstance(v, str) and v.strip().endswith(("%", "percent")):
        raise ValueError(f"Input '{key}' is {v!r}. Power factor goes in as a decimal: give 0.85, not 85%. "
                         "Ask the user if that is what they mean.")
    pf = need(inputs, key, float)
    if 1 < pf <= 100:
        raise ValueError(f"Input '{key}' is {fmt(pf)}. Power factor is a decimal from 0 to 1: give 0.85, not 85. "
                         "Ask the user if that is what they mean.")
    if not 0 < pf <= 1:
        raise ValueError(f"Input '{key}' is {fmt(pf)}. Power factor is a decimal over 0 and up to 1, like 0.85. "
                         "Ask the user.")
    if pf < floor:
        raise ValueError(f"Input '{key}' is {fmt(pf, 3)}, lower than any real load runs. Read it back and ask.")
    return pf


def input_kva(kw: float, power_factor: float) -> float:
    """Apparent power from electrical input kW and supplied total power factor."""
    return kw / power_factor


def current_from_kva(kva: float, volts: float, phase_factor: float) -> float:
    """Unrounded current for one single-phase or balanced three-phase load."""
    return kva * 1000.0 / (phase_factor * volts)


def _phase(inputs) -> int:
    return phase_of(need(inputs, "phase", str), "phase")


def _opt(inputs, key, said=None):
    """One optional number. kVA said in MVA ('1.5 MVA') is read here, exactly, and noted in `said`."""
    if key == "power_factor":
        return power_factor_input(inputs, key, floor=0.0)
    if inputs.get(key) in ("", None):
        return None
    lo, hi, unit = _RANGE[key]
    raw = inputs[key]
    try:
        if key == "kva" and isinstance(raw, str) and raw.strip().lower().endswith("mva"):
            mva = need({"mva": raw.strip()[:-3].strip()}, "mva", float, positive=True)
            value = mva * 1000.0
            if not lo < value <= hi:
                raise ValueError(f"Input 'kva' is {raw!r}, which is {fmt(value)} kVA, over {fmt(hi)}. Read it back "
                                 "and ask.")
            if said is not None:
                said.append(("kVA given in MVA", "kVA = MVA x 1000", f"{fmt(mva, 3)} x 1000", f"{fmt(value)} kVA"))
            return value
        return need(inputs, key, float, positive=True, minimum=lo, maximum=hi)
    except ValueError as exc:
        raise ValueError(f"{exc} It should be in {unit}")


def _kw_is(inputs, has_kw):
    """'input' or 'output'. A must-have whenever a kW is given: a motor's nameplate kW is shaft output, and reading it
    as input understates the amps by the motor's losses."""
    raw = inputs.get("kw_is")
    if raw in (None, ""):
        if has_kw:
            raise ValueError("Missing input: kw_is. Is the kW what it draws (a heater, a meter, an input rating), or "
                             "a motor's nameplate kW, which is shaft output? Give kw_is as 'input' or 'motor output'. "
                             "Ask the user. Do not guess.")
        return None
    if not has_kw:
        raise ValueError(f"Input 'kw_is' is {raw!r}, but no kW was given. It only says what a kW figure is. "
                         "Ask the user for the kW or leave kw_is out.")
    word = str(raw).strip().lower()
    for ch in " -_.":
        word = word.replace(ch, "")
    if word in _KW_INPUT:
        return "input"
    if word in _KW_OUTPUT:
        return "output"
    raise ValueError(f"Input 'kw_is' is {raw!r}, which I cannot place. Say 'input' for what it draws (a heater, a "
                     "meter, an input rating) or 'motor output' for a motor's nameplate kW. A bare 'nameplate' is "
                     "either one. Ask the user.")


def _efficiency(inputs, kw_kind):
    """A motor's efficiency as a decimal. Only with kW said as motor output, and a must-have there."""
    raw = inputs.get("efficiency")
    if raw in (None, ""):
        if kw_kind == "output":
            raise ValueError("Missing input: efficiency. A motor's nameplate kW is what the shaft puts out, not what "
                             "it draws, so the amps cannot be worked from it without the efficiency (NEMA NOM EFF on "
                             "the nameplate, like 0.91). No amps were worked out. Ask for the efficiency, or give the "
                             "nameplate amps in place of the kW, or run motor-circuit to size the wire and breaker "
                             "from the code's motor table.")
        return None
    if kw_kind != "output":
        raise ValueError(f"Input 'efficiency' is {raw!r}, but the kW was not said as motor output. Efficiency only "
                         "turns a motor's shaft kW into what it draws. Ask the user which the kW is, or leave "
                         "efficiency out.")
    if isinstance(raw, str) and raw.strip().endswith(("%", "percent")):
        raise ValueError(f"Input 'efficiency' is {raw!r}. Give it as a decimal: 0.91, not 91%. Ask the user.")
    eff = need(inputs, "efficiency", float)
    if 1 < eff <= 100:
        raise ValueError(f"Input 'efficiency' is {fmt(eff)}. Give it as a decimal: 0.91, not 91. Ask the user.")
    if not 0.3 <= eff < 1:
        raise ValueError(f"Input 'efficiency' is {fmt(eff, 3)}. A motor runs between about 0.3 and 0.99, never 1. "
                         "Read the nameplate again and ask.")
    return eff


def _per_phase(inputs, ph, pf):
    """The load on each of the three phases as kVA, from kva_per_phase or kw_per_phase, or None."""
    kva_raw, kw_raw = inputs.get("kva_per_phase"), inputs.get("kw_per_phase")
    if kva_raw in (None, "") and kw_raw in (None, ""):
        return None, None
    if kva_raw not in (None, "") and kw_raw not in (None, ""):
        raise ValueError("Both kva_per_phase and kw_per_phase were given. Give one: the panel schedule's kVA on each "
                         "phase, or its kW with the power factor. Ask the user which they have.")
    key = "kva_per_phase" if kva_raw not in (None, "") else "kw_per_phase"
    raw = kva_raw if key == "kva_per_phase" else kw_raw
    if ph != 3:
        raise ValueError(f"Input '{key}' is for three-phase. Single-phase has no A, B, and C. On a 120/240 panel, "
                         "run each 120 V leg as its own single-phase load. Ask the user.")
    if not isinstance(raw, list) or len(raw) != 3:
        raise ValueError(f"Input '{key}' is the load on phases A, B, and C, three numbers like [4, 4, 12], got "
                         f"{raw!r}. Ask the user for all three; a phase with nothing on it is 0.")
    vals = [need({key: v}, key, float, minimum=0, maximum=100000) for v in raw]
    if key == "kw_per_phase":
        if pf is None:
            raise ValueError("Input 'kw_per_phase' needs the power factor to reach kVA on each phase, and amps come "
                             "from kVA. Ask for the power factor, or give kva_per_phase off the schedule.")
        return [v / pf for v in vals], (key, vals)
    return vals, (key, vals)


def _off(a, b) -> float:
    """How far apart two readings are, in percent of the smaller."""
    lo = min(a, b)
    return 0.0 if lo <= 0 else abs(a - b) / lo * 100.0


@register("power", "kVA, kW, kVAR, amps, volts, and power factor from whatever you know.", EXAMPLE, TALK)
def power(inputs: dict) -> Result:
    ph = _phase(inputs)
    k = SQRT3 if ph == 3 else 1.0
    kname = "1.732" if ph == 3 else "1"
    said = []
    known = {key: _opt(inputs, key, said) for key in _KEYS}
    if known["volts"] is not None:
        known["volts"] = line_to_line(known["volts"], ph, "volts")
    kw_kind = _kw_is(inputs, known["kw"] is not None)
    eff = _efficiency(inputs, kw_kind)
    phase_kva, phase_said = _per_phase(inputs, ph, known["power_factor"])
    multipole = None   # None: not said. Two-pole loads split on the schedule draw 2 / 1.732 times their share.
    if inputs.get("multipole_loads") not in (None, ""):
        if phase_kva is None:
            raise ValueError("Input 'multipole_loads' only says what is in the load on each phase, and no load on "
                             "each phase was given. Ask for kva_per_phase or kw_per_phase, or leave it out.")
        multipole = yes_no(inputs["multipole_loads"], "multipole_loads")
    given = [key for key, v in known.items() if v is not None] + (["per_phase"] if phase_kva else [])
    if len(given) < 2:
        raise ValueError("Missing input: give at least two of kva, kw, amps, volts, power_factor "
                         "(and enough to reach amps and kVA). Ask the user. Do not guess.")
    if phase_kva is not None and sum(phase_kva) <= 0:
        raise ValueError("The load on each phase is zero on all three. Ask the user for the real loads.")

    r = Result("power", f"Power, {'three' if ph == 3 else 'single'}-phase", inputs, {})
    for st in said:
        r.step(*st)
    S, P, I, V, PF = (known["kva"], known["kw"], known["amps"], known["volts"], known["power_factor"])
    shaft_kw = None
    if kw_kind == "output":
        shaft_kw = P
        P = shaft_kw / eff
        r.step("Electrical input from the motor's shaft output", "input kW = output kW / efficiency",
               f"{fmt(shaft_kw)} / {eff:g}", f"{P:.2f} kW")
    elif kw_kind == "input":
        r.step("kW read as electrical input", "what it draws, as you said", f"{fmt(P)} kW", f"{fmt(P)} kW")
    p_typed, pf_typed = P is not None, PF is not None

    phase_sum = None
    if phase_kva is not None:
        pkey, pvals = phase_said
        if pkey == "kw_per_phase":
            r.step("Load on each phase in kVA", "kVA = kW / PF",
                   ", ".join(f"{n} {fmt(v)} / {PF:g}" for n, v in zip("ABC", pvals)),
                   ", ".join(f"{n} {v:.2f} kVA" for n, v in zip("ABC", phase_kva)))
        phase_sum = sum(phase_kva)
        r.step("Total of the three phases", "kVA = A + B + C", " + ".join(f"{v:.2f}" for v in phase_kva),
               f"{phase_sum:.2f} kVA")
    s_from_phases = False
    if S is None and phase_sum is not None:
        S, s_from_phases = phase_sum, True

    used = set()   # which relation filled something in: "S=kVI" or "P=S*PF"
    for _ in range(4):
        if S is None and V is not None and I is not None:
            S = k * V * I / 1000.0
            used.add("S=kVI")
            r.step("Apparent power", f"kVA = {kname} x V x I / 1000", f"{kname} x {fmt(V)} x {fmt(I)} / 1000", f"{S:.2f} kVA")
        if S is None and P is not None and PF is not None:
            S = input_kva(P, PF)
            used.add("P=S*PF")
            r.step("Apparent power", "kVA = kW / PF", f"{P:.2f} / {PF}", f"{S:.2f} kVA")
        if PF is None and S is not None and P is not None and P <= S * 1.0001:
            PF = min(1.0, P / S)
            used.add("P=S*PF")
            r.step("Power factor", "PF = kW / kVA", f"{P:.2f} / {S:.2f}", f"{PF:.3f}")
        if P is None and S is not None and PF is not None:
            P = S * PF
            used.add("P=S*PF")
            r.step("Real power", "kW = kVA x PF", f"{S:.2f} x {PF}", f"{P:.2f} kW")
        if I is None and S is not None and V is not None:
            I = current_from_kva(S, V, k)
            used.add("S=kVI")
            r.step("Current", f"I = kVA x 1000 / ({kname} x V)", f"{S:.2f} x 1000 / ({kname} x {fmt(V)})", f"{I:.1f} A")
        if V is None and S is not None and I is not None:
            V = S * 1000.0 / (k * I)
            used.add("S=kVI")
            r.step("Voltage", f"V = kVA x 1000 / ({kname} x I)", f"{S:.2f} x 1000 / ({kname} x {fmt(I)})", f"{V:.1f} V")

    # A relation that was not used to fill anything in, but has all its numbers, is a free check. Inside the one
    # tolerance the gap is rounding and the higher kVA goes forward. Outside it the readings disagree: MARGINAL,
    # the two readings named, and nothing built from them.
    conflicts = []
    s_cands = [S] if S is not None else []
    tol = f"{TOL_PERCENT:g}%"
    if S is not None and V is not None and I is not None and "S=kVI" not in used:
        calc_s = k * V * I / 1000.0
        off = _off(calc_s, S)
        r.step("Check kVA against volts and amps", f"kVA = {kname} x V x I / 1000",
               f"{kname} x {fmt(V)} x {fmt(I)} / 1000", f"{calc_s:.2f} kVA")
        name = f"kVA ({S:.2f}) agrees with volts times amps ({calc_s:.2f})"
        if off <= TOL_PERCENT:
            r.check(name, True, f"They differ by {edge_pct(off, (TOL_PERCENT,), 2)}%, inside the {tol} for rounding. The higher goes forward.")
            s_cands.append(calc_s)
        else:
            r.check(name, True, f"MARGINAL. Which is right, the {S:.2f} kVA or the {fmt(V)} V and {fmt(I)} A? They "
                                f"differ by {edge_pct(off, (TOL_PERCENT,), 1)}%. Read them again.")
            conflicts.append(f"{S:.2f} kVA does not match {fmt(V)} V x {fmt(I)} A, which is {calc_s:.2f} kVA "
                             f"({edge_pct(off, (TOL_PERCENT,), 1)}% apart)")
    if phase_sum is not None and not s_from_phases and S is not None:
        off = _off(phase_sum, S)
        name = f"The three phases ({phase_sum:.2f} kVA) agree with the total ({S:.2f} kVA)"
        if off <= TOL_PERCENT:
            r.check(name, True, f"They differ by {edge_pct(off, (TOL_PERCENT,), 2)}%, inside the {tol} for rounding. The higher goes forward.")
            s_cands.append(phase_sum)
        else:
            r.check(name, True, f"MARGINAL. Which is right, the total or the three phases? They differ by "
                                f"{edge_pct(off, (TOL_PERCENT,), 1)}%. Read the schedule again.")
            conflicts.append(f"the three phases add to {phase_sum:.2f} kVA and the total is {S:.2f} kVA "
                             f"({edge_pct(off, (TOL_PERCENT,), 1)}% apart)")
    if S is not None and P is not None and P > S:
        off = _off(P, S)
        name = f"kW ({P:.2f}) is not more than kVA ({S:.2f})"
        if off <= TOL_PERCENT:
            r.check(name, True, f"kW is over kVA by {edge_pct(off, (TOL_PERCENT,), 2)}%, inside the {tol} for rounding: read as a power factor "
                                "of 1. The higher goes forward.")
            s_cands.append(P)
        else:
            r.check(name, True, f"MARGINAL. Which is right, the {P:.2f} kW or the {S:.2f} kVA? Real power can never "
                                f"beat apparent power, and these are {edge_pct(off, (TOL_PERCENT,), 1)}% apart.")
            conflicts.append(f"{P:.2f} kW is more than {S:.2f} kVA, and real power can never beat apparent power")
    elif S is not None and P is not None and PF is not None and "P=S*PF" not in used:
        calc_p = S * PF
        off = _off(calc_p, P)
        r.step("Check kW against kVA and power factor", "kW = kVA x PF", f"{S:.2f} x {PF}", f"{calc_p:.2f} kW")
        name = f"kW ({P:.2f}) agrees with kVA times power factor ({calc_p:.2f})"
        if off <= TOL_PERCENT:
            r.check(name, True, f"They differ by {edge_pct(off, (TOL_PERCENT,), 2)}%, inside the {tol} for rounding. The higher goes forward.")
            s_cands.append(P / PF)
        else:
            r.check(name, True, f"MARGINAL. Which is right, the {P:.2f} kW or the {S:.2f} kVA at {PF:g} power factor? "
                                f"They differ by {edge_pct(off, (TOL_PERCENT,), 1)}%. Read them again.")
            conflicts.append(f"{P:.2f} kW does not match {S:.2f} kVA x {PF:g} PF, which is {calc_p:.2f} kW "
                             f"({edge_pct(off, (TOL_PERCENT,), 1)}% apart)")

    if conflicts:
        # Numbers that disagree build nothing. The user gets back what they gave, and which ones fight.
        gave = {"kva": "kVA", "kw": "kW", "amps": "A", "volts": "V", "power_factor": "PF"}
        given_txt = ", ".join(f"{fmt(known[key], 3)} {unit}" for key, unit in gave.items()
                              if known[key] is not None)
        if phase_said is not None:
            given_txt += ", per phase " + " / ".join(fmt(v, 3) for v in phase_said[1]) + (
                " kVA" if phase_said[0] == "kva_per_phase" else " kW")
        r.warn("The numbers you gave disagree, so nothing was worked out from them: no figure you did not give, and no "
               "triangle. Find which number is off, then run it again with only the ones you trust.")
        r.answer = {"inputs disagree": "Read them again: which is right? " + "; ".join(conflicts)
                    + ". Nothing is worked out until one is fixed or left out.",
                    "what you gave": given_txt, "system": f"{ph}-phase"}
        r.figure_svg = _figure_conflict(ph, conflicts, given_txt)
        return r

    if S is None or I is None or V is None:
        missing = [n for n, v in (("kva", S), ("amps", I), ("volts", V)) if v is None]
        raise ValueError("Missing input: not enough to reach " + ", ".join(missing) + ". "
                         "Ask for volts and one of kVA, amps, or kW with power factor. Do not guess.")

    # Carry forward the higher kVA, and the amps from it: never the lower one typed.
    s_final = max(s_cands)
    if s_final > S * (1 + 1e-9):
        r.step("kVA carried forward", "the highest of the readings that agree",
               ", ".join(f"{v:.2f}" for v in s_cands), f"{s_final:.2f} kVA")
    i_final = s_final * 1000.0 / (k * V)
    if i_final > I * (1 + 1e-9):
        r.step("Current carried forward, the higher of the readings", f"I = kVA x 1000 / ({kname} x V)",
               f"{s_final:.2f} x 1000 / ({kname} x {fmt(V)})", f"{i_final:.1f} A, not the {fmt(I)} A typed")
        I = i_final
    S = s_final

    # Close the triangle. A typed power factor sets the angle. kW and power factor both typed say the kVAR two ways;
    # if those two disagree by more than the tolerance of the kVA, the triangle cannot be drawn and the user is told why.
    Q = theta = None
    withheld = None
    if P is not None and not pf_typed:
        PF = min(1.0, P / S)
    if PF is not None:
        q_pf = S * math.sin(math.acos(min(1.0, PF)))
        if p_typed and pf_typed:
            q_p = math.sqrt(max(0.0, S * S - min(P, S) ** 2))
            if abs(q_p - q_pf) / S * 100.0 > TOL_PERCENT:
                withheld = (f"Which is right, the {PF:.3f} power factor or the {P:.2f} kW? {P:.2f} kW on {S:.2f} kVA "
                            f"puts the power factor at {min(P, S) / S:.3f}. That leaves {q_p:.2f} kVAR one way and "
                            f"{q_pf:.2f} kVAR the other. Read the power factor again, or give the kW and kVA without "
                            "it.")
        if withheld is None:
            P_new = S * PF
            if P is not None and abs(P_new - P) > 0.005:
                r.step("kW carried forward", "kW = kVA x PF, from the kVA carried forward",
                       f"{S:.2f} x {PF:.3f}", f"{P_new:.2f} kW")
            P = P_new
            Q = q_pf
            theta = math.degrees(math.acos(min(1.0, PF)))
            r.step("Reactive power", "kVAR = square root of (kVA squared minus kW squared)",
                   f"square root of ({S:.2f} x {S:.2f} - {P:.2f} x {P:.2f})", f"{Q:.2f} kVAR")
            r.step("Power factor angle", "angle = arccos(PF)", f"arccos({PF:.3f})", f"{theta:.1f} degrees")
    if withheld:
        r.check("kW, kVA, and power factor close one triangle", True, "MARGINAL. " + withheld)
    elif PF is None:
        r.warn("No power factor and no kW, so kW and kVAR are not worked out. Amps and kVA do not need them. "
               "Get the power factor off the nameplate if you want kW.")

    # Amps on each phase when the user gave the load on each phase. Each phase's kVA over the line-to-neutral volts.
    phase_amps = None
    if phase_kva is not None:
        scale = S / phase_sum if S > phase_sum else 1.0
        vln = V / SQRT3
        phase_amps = [v * scale * 1000.0 / vln for v in phase_kva]
        r.step("Amps on each phase" if multipole is False else "Schedule allocation reference",
               "I = kVA on the phase x 1000 / (V / 1.732)",
               ", ".join(f"{n} {v * scale:.2f} x 1000 / {vln:.1f}" for n, v in zip("ABC", phase_kva)),
               ", ".join(f"{n} {a:.1f} A" for n, a in zip("ABC", phase_amps)))
    phase_up = None   # the upper end when two-pole loads may be in the split, else None
    if phase_amps is not None and multipole is not False:
        phase_up = [a * 2 / SQRT3 for a in phase_amps]
        r.step("Upper estimate for two-pole loads split equally on the schedule",
               "Estimate = allocation amps x 2 / 1.732 (two-pole kVA over line-to-line volts)",
               ", ".join(f"{n} {a:.1f} x 1.155" for n, a in zip("ABC", phase_amps)),
               ", ".join(f"{n} {a:.1f} A" for n, a in zip("ABC", phase_up)))
        if multipole is None:
            r.check("Are any two-pole or three-pole loads in the per-phase numbers?", True,
                    "MARGINAL. Are any two-pole or three-pole loads in the per-phase numbers? The schedule gives "
                    "only an allocation reference and an upper estimate. Give multipole_loads as no "
                    "if every load is one-pole to neutral.")

    if ph == 3:
        r.warn("Three-phase volts here are line to line. If the user gave 277 or 120 on a three-phase job, "
               "that is line to neutral and the amps come out wrong by 1.732. Ask which.")
        if phase_amps is None:
            r.warn(f"{I:.1f} A is the amps on each phase only if the load is balanced. All of it on one phase from "
                   f"line to neutral would be {3 * I:.1f} A on that phase. For a panel or a mix of one-pole loads, "
                   "give the load on each phase.")
        elif phase_up is not None:
            r.warn("A schedule allocation cannot establish actual line currents or which line carries the most. "
                   "The upper estimate assumes equal halves of two-pole loads. Mixed loads can combine below the "
                   "allocation reference. Get the connections and load details or measured line currents.")
        else:
            r.warn("The user said no two-pole or three-pole loads are in these numbers, so each phase's amps are its kVA "
                   "over the line-to-neutral volts. If a two-pole load is in there after all, its lines draw 1.155 "
                   "times its share.")
    else:
        r.warn("Single-phase on a 120/240 or 208 system: use the voltage the load actually sees, "
               "240 or 208 for a two-pole load and 120 for a one-pole load. On a 120/240 panel the amps from a "
               "total are each leg's amps only if the legs are balanced.")
    if PF is not None and PF < 0.5:
        r.warn(f"A power factor of {PF:.2f} is unusual. Few real loads run under 0.5. Read it again before using "
               "these numbers.")
    elif PF is not None and PF < 0.8:
        r.warn(f"A power factor of {PF:.2f} is low. That is a lot of amps for the work done. "
               "Run power-factor-harmonics if you want to see what correction buys.")
    if Q is not None:
        r.warn("The kVAR and the angle are a sine-wave triangle. With drives, rectifiers, or LED drivers, part of the "
               "power factor comes from harmonics, and then this kVAR is not what a capacitor would correct. Run "
               "power-factor-harmonics for that.")
    if kw_kind == "output":
        r.warn(f"This is a motor. {I:.1f} A is what it draws at {fmt(shaft_kw)} kW on the shaft. The wire and "
               "breaker for a motor are sized from the code's motor table current, not from this (believed to match "
               "430.6(A)(1); check your book). Run motor-circuit for that, not the general 125 percent.")
    else:
        r.warn("These are the numbers on the load. Sizing the wire and breaker is a separate step. A continuous load "
               "on ordinary gear takes 125 percent; an assembly listed for 100 percent of its rating is the exception "
               "(believed to match 210.20(A) and its exception; check your book). Run continuous-load or "
               "wire-derating next. For a motor, run motor-circuit instead.")

    # The answer: the number carried forward first.
    if phase_amps is not None:
        hi = max(range(3), key=lambda i: phase_amps[i])
        if phase_up is not None:
            r.answer = {"amps": f"{phase_up[hi]:.1f} A upper estimate for the largest schedule allocation, "
                                f"{phase_amps[hi]:.1f} A allocation reference. Actual line currents unresolved.",
                        "allocation references": ", ".join(f"{n} {a:.1f} A" for n, a in zip("ABC", phase_amps)),
                        "upper estimates for equal two-pole splits": ", ".join(
                            f"{n} {u:.1f} A" for n, u in zip("ABC", phase_up))}
        else:
            r.answer = {"amps": f"{phase_amps[hi]:.1f} A on phase {'ABC'[hi]}, the highest phase",
                        "amps on each phase": ", ".join(f"{n} {a:.1f} A" for n, a in zip("ABC", phase_amps))}
        r.answer["if the phases were balanced"] = f"{I:.1f} A on each phase"
    elif ph == 3:
        r.answer = {"amps": f"{I:.1f} A on each phase if the load is balanced",
                    "if not balanced": f"up to {3 * I:.1f} A on one phase if all of it is on that phase, 3 times "
                                       "this. Give the load on each phase for each phase's amps."}
    else:
        r.answer = {"amps": f"{I:.1f} A"}
    r.answer["kVA"] = f"{S:.2f} kVA"
    r.answer["volts"] = f"{V:.1f} V"
    if shaft_kw is not None:
        r.answer["motor"] = f"{fmt(shaft_kw)} kW on the shaft at {eff:g} efficiency draws {shaft_kw / eff:.2f} kW"
    if Q is not None:
        r.answer["kW"] = f"{P:.2f} kW"
        r.answer["kVAR"] = (f"{Q:.2f} kVAR, for a sine wave. With drives, rectifiers, or LED drivers part of the power "
                            "factor comes from harmonics, and then this is not what a capacitor would correct: run "
                            "power-factor-harmonics")
        r.answer["power factor"] = f"{PF:.3f}"
        r.answer["power factor angle"] = (f"{theta:.1f} degrees, for a sine wave. Harmonics make it read wrong for "
                                          "a capacitor, as with the kVAR")
    elif withheld:
        r.answer["kW and kVAR"] = "Not worked out. " + withheld
    r.answer["system"] = f"{ph}-phase"
    if Q is None:
        P = PF = None
    r.figure_svg = _figure(ph, S, P, Q, I, V, PF, theta, phase_amps, withheld, phase_up,
                           multipole is None and phase_up is not None)
    return r


def _figure_conflict(ph, conflicts, given_txt) -> str:
    """No triangle when the numbers given fight. The doubt and the numbers given, nothing built from them."""
    c = svg.Canvas(900, 560, "Power: the numbers disagree", f"{ph}-phase. Nothing is worked out from numbers that "
                   "do not agree.")
    c.tag(28, 110, "MARGINAL  the inputs disagree, read them again", svg.BG, svg.SECONDARY, svg.INK, 14,
          anchor="start")
    c.text(28, 160, "What you gave", 15, svg.INK, "start", "700")
    c.text(28, 186, given_txt, 14, svg.INK)
    c.text(28, 236, "Where they fight", 15, svg.INK, "start", "700")
    y = 262
    for line in conflicts:
        words, row = line.split(), ""
        for w in words:                      # wrap at about 100 characters so nothing runs off the right
            if len(row) + len(w) + 1 > 100:
                c.text(28, y, row, 13.5, svg.INK, "start", "600")
                y += 24
                row = w
            else:
                row = (row + " " + w).strip()
        c.text(28, y, row, 13.5, svg.INK, "start", "600")
        y += 36
    c.caption("No triangle: the numbers you gave do not agree. Find which one is off and run it again.")
    return c.render()


def _figure(ph, S, P, Q, I, V, PF, theta, phase_amps=None, withheld=None, phase_up=None, multipole_unsaid=False) -> str:
    sub = f"{ph}-phase, {fmt(V)} V, {I:.1f} A" + (" on each phase if balanced" if ph == 3 else "")
    c = svg.Canvas(900, 560, "Power triangle", sub + (", drawn to scale" if P is not None else ""))
    if phase_up is not None:
        c.tag(28, 108, ("MARGINAL  Confirm pole counts. " if multipole_unsaid else "")
              + "Schedule split only. Actual line currents unresolved.", svg.BG,
              svg.SECONDARY, svg.INK, 13, anchor="start")
    # Right panel: the numbers, headline first.
    px = 640
    if phase_amps is not None:
        hi = max(range(3), key=lambda i: phase_amps[i])
        if phase_up is not None:
            head, head_label = f"{phase_up[hi]:.1f} A", "Two-pole upper estimate"
        else:
            head, head_label = f"{phase_amps[hi]:.1f} A", f"Highest phase, {'ABC'[hi]}"
    else:
        head, head_label = f"{I:.1f} A", ("Current per phase, if balanced" if ph == 3 else "Current")
    c.text(px, 120, head_label, 13, svg.SECONDARY, "start", "600")
    c.tag(px, 156, head, size=20, anchor="start")
    rows = []
    if phase_amps is not None:
        if phase_up is not None:
            rows += [(f"{n} estimate", f"{u:.1f} A") for n, u in zip("ABC", phase_up)]
            rows += [(f"{'ABC'[hi]} allocation", f"{phase_amps[hi]:.1f} A")]
        else:
            rows += [(f"Phase {n}", f"{a:.1f} A") for n, a in zip("ABC", phase_amps)]
    elif ph == 3:
        rows += [("All on 1 phase", f"{3 * I:.1f} A")]
    rows += [("kVA", f"{S:.2f}"), ("Volts", f"{fmt(V)}")]
    if P is not None:
        rows += [("kW", f"{P:.2f}"), ("kVAR", f"{Q:.2f}"), ("Power factor", f"{PF:.3f}"), ("Angle", f"{theta:.1f} deg")]
    for i, (k, v) in enumerate(rows):
        y = 210 + i * 30
        c.text(px, y, k, 14, svg.SECONDARY)
        c.text(px + 200, y, v, 14, svg.INK, "end", "700")
        c.line(px, y + 9, px + 200, y + 9, svg.BORDER, 1)

    if P is None:
        # No triangle: only kVA is known, or the kW and power factor disagree. Draw kVA as a bar and say why.
        c.text(80, 200, "kVA only", 15, svg.INK, "start", "700")
        c.rect(80, 220, 460, 30, svg.ACCENT_TINT, svg.ACCENT, 1.5, rx=4)
        c.text(310, 240, f"{S:.2f} kVA", 15, svg.INK, "middle", "700")
        if withheld:
            c.tag(80, 300, "MARGINAL  kW and power factor disagree", svg.BG, svg.SECONDARY, svg.INK, 14,
                  anchor="start")
            c.text(80, 342, "kW and power factor give two different kVAR,", 13.5, svg.INK)
            c.text(80, 364, "so the triangle is not drawn. Read the power factor again.", 13.5, svg.INK)
            c.caption("kVA only: the kW and power factor you gave do not close one triangle.")
        else:
            c.text(80, 300, "No power factor given, so the triangle cannot be drawn.", 13.5, svg.SECONDARY)
            c.text(80, 322, "kW and kVAR need it. The nameplate or submittal has it.", 13.5, svg.SECONDARY)
            c.caption("kVA only. Give a power factor to see kW and kVAR.")
        return c.render()

    # Triangle to scale. Origin bottom left; kW to the right, kVAR up.
    ox, oy = 110, 430
    s = svg.scale_to_fit(max(P, 1e-9), max(Q, 1e-9), 440, 290)
    bx = ox + P * s
    ty = oy - Q * s
    c.polygon([(ox, oy), (bx, oy), (bx, ty)], svg.ACCENT_TINT, "none", 0)
    c.line(ox, oy, bx, oy, svg.INK, 3)            # kW
    c.line(bx, oy, bx, ty, svg.SECONDARY, 3)      # kVAR
    c.line(ox, oy, bx, ty, svg.ACCENT, 4)         # kVA
    if Q * s > 14:
        c.rect(bx - 12, oy - 12, 12, 12, "none", svg.MUTED, 1)
    c.dim(ox, oy, bx, oy, f"{P:.2f} kW (real)", 26)
    if Q * s > 40:
        c.dim(bx, oy, bx, ty, f"{Q:.2f} kVAR", 24)
    else:
        c.text(bx + 12, ty - 8, f"{Q:.2f} kVAR", 13, svg.SECONDARY, "start", "600")
    # kVA label outside the hypotenuse, rotated along it.
    a = math.atan2(ty - oy, bx - ox)
    mx, my = (ox + bx) / 2, (oy + ty) / 2
    nx, ny = math.sin(a), -math.cos(a)          # unit normal pointing up and left
    lx, ly = mx + nx * 16, my + ny * 16
    deg = math.degrees(a)
    c.text(lx, ly, f"{S:.2f} kVA (apparent)", 14, svg.ACCENT, "middle", "700",
           rotate=round(deg, 1) if abs(deg) > 1 else None)
    # Angle arc at the origin.
    ar = 56
    th = math.radians(theta)
    if theta > 2:
        ex, ey = ox + ar * math.cos(th), oy - ar * math.sin(th)
        c.path(f"M {ox + ar:.1f} {oy:.1f} A {ar} {ar} 0 0 0 {ex:.1f} {ey:.1f}", svg.SECONDARY, 1.5)
    if theta >= 25:
        c.text(ox + ar + 8, oy - 8, f"{theta:.1f} deg", 12, svg.SECONDARY, "start", "600")
    else:
        c.text(ox - 10, oy + 4, f"{theta:.1f} deg", 12, svg.SECONDARY, "end", "600")
    c.caption("The load to scale for a sine wave, not the wire; with drives its kVAR is not what a capacitor corrects.")
    return c.render()
