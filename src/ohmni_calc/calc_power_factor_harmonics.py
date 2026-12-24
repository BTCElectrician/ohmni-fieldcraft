"""Power factor correction and harmonics: capacitor kVAR, current saved, THD, K-factor, and neutral current."""
from __future__ import annotations

import math
import re

from . import svg, tables
from .core import edge_pct, SQRT3, Result, fmt, line_to_line, need, register, yes_no, article

tables.TABLES.setdefault("capacitor_conductor_percent", {
    "basis": "rule",
    "believed_to_match": "460.8(A), capacitor circuit conductor ampacity: at least 135 percent of the capacitor's "
                         "rated current, and where the capacitor connects to a motor circuit, at least one third of "
                         "the ampacity of the motor circuit conductors and in no case under the 135 percent: the "
                         "larger of the two",
    "values": {"conductor ampacity, percent of rated current": 135,
               "conductor ampacity at a motor, fraction of the motor circuit conductor ampacity": "1/3"},
})
tables.TABLES.setdefault("capacitor_overvoltage", {
    "basis": "rule",
    "believed_to_match": "Not a code value: Eaton SA02607001E, p. 16, continuous operation includes up to 110 percent of rated "
                         "rms voltage for the capacitors described. Check the selected bank's rating and instructions.",
    "values": {"continuous voltage, percent of rated": 110},
})
tables.TABLES.setdefault("transformer_k_ratings", {
    "basis": "product",
    "believed_to_match": "Not a code value: Eaton Price and Performance Considerations for Harmonic Solutions, p. 4, lists these "
                         "K-factor classes. Confirm the rating and availability for the selected transformer.",
    "values": {"ratings": [4, 9, 13, 20, 30, 40, 50]},
})

EXAMPLE = {
    "tool": "correction",
    "kw": 100,
    "pf_existing": 0.75,
    "pf_target": 0.95,
    "volts": 480,
    "phase": 3,
    "nonlinear_share": "no",
    "bank_connects_at": "bus",
}

HARMONICS_EXAMPLE = {
    "tool": "harmonics",
    "harmonics": [{"order": 3, "percent": 30}, {"order": 5, "percent": 20}, {"order": 7, "percent": 10},
                  {"order": 9, "percent": 5}, {"order": 11, "percent": 0}, {"order": 13, "percent": 0},
                  {"order": 15, "percent": 0}],
    "phase_amps": 100,
    "neutral_ampacity_amps": 115,
    "nonlinear_share": "yes",
    "thd_measured_percent": 37.7,
    "meter_highest_order": 50,
}

REQUIRED_ORDERS = (3, 5, 7, 9, 11, 13, 15)

TALK = [
    "Are we fixing power factor, or looking at harmonics?",
    "For power factor: how many kW of real load, what is the power factor now, and what do you want it to be? "
    "Power factor written like 0.85, not 85. I take it as lagging, the usual motor load.",
    "Volts line to line, and single or three-phase, so I can give you the amps before and after.",
    "Are drives, rectifiers, UPS units or LED drivers a large part of this load? Yes or no.",
    "Where does the capacitor tie in: at the bus (a panel, switchboard or MCC bus), or on one motor's circuit "
    "(its starter or MCC bucket, the load side of its overloads, its disconnect or terminals)? "
    "If at a motor, what is the ampacity of that motor's circuit wires?",
    "Do you already have a capacitor bank picked? What size, in kVAR, and what voltage is it rated, off its "
    "nameplate? A bank only gives its full kVAR at its rated voltage.",
    "For harmonics: the percent of the fundamental for the 3rd, 5th, 7th, 9th, 11th, 13th and 15th, off the power "
    "quality meter. A zero is a reading; say it. Percent like 30, not 0.30.",
    "What total current THD does the meter display, and what is the highest harmonic order it reads? That bounds "
    "everything above the 15th.",
    "What do the phase wires carry, in amps, and what is the neutral's usable ampacity after derating? And the "
    "transformer's K rating, if you want it checked?",
]


def _phase(v) -> int:
    s = " ".join(str(v).strip().lower().replace("-", " ").split())
    for word in (" phase", " ph", "phase", "ph"):
        if s.endswith(word) and s != word:
            s = s[: -len(word)].strip()
            break
    if s in ("1", "1.0", "one", "single"):
        return 1
    if s in ("3", "3.0", "three"):
        return 3
    raise ValueError(f"Input 'phase' should be 1 or 3, got {v!r}. Ask the user.")


def _num(inputs, key, kind=float, default=None, lo=None, hi=None, slip=""):
    """need() with a range, and the likely slip named when the number is out of it."""
    try:
        return need(inputs, key, kind, default, minimum=lo, maximum=hi)
    except ValueError as exc:
        if slip and ("which is under" in str(exc) or "which is over" in str(exc)):
            raise ValueError(f"{exc} {slip}") from None
        raise


def _pf(inputs, key) -> float:
    """A power factor as a decimal, lagging. 85 is refused with the decimal to give: 0.85. 'Leading' is refused."""
    raw = inputs.get(key)
    if isinstance(raw, str):
        low = raw.strip().lower()
        if "lead" in low:
            raise ValueError(f"Input '{key}' is {raw!r}, a leading power factor. A capacitor bank adds more leading "
                             "kVAR, so it can only make a leading power factor worse. This calculator corrects a "
                             "lagging power factor only. Ask the user what the meter really shows.")
        low = re.sub(r"\b(lagging|lag)\b", "", low).strip()
        v = _num({key: low}, key, lo=0, hi=100)
    else:
        v = _num(inputs, key, lo=0, hi=100)
    if 1 < v <= 100:
        raise ValueError(f"Input '{key}' is {fmt(v)}. That looks like a percent; give the power factor as a decimal: "
                         f"{v / 100:g}. Ask the user.")
    if not 0.1 <= v <= 1:
        raise ValueError(f"Input '{key}' is {fmt(v, 3)}. A power factor is 0.1 to 1.0, written like 0.85. Ask the user.")
    return v


def _connects_at(v) -> str:
    """'motor' or 'bus' from the words the user uses. Anything on a motor's own circuit (its starter, its MCC bucket,
    the load side of its overloads, its disconnect, its terminals) is a motor circuit. A bus is a bus. Words that
    fit neither, or a bare 'MCC' that could be the bucket or the bus, are asked."""
    s = " ".join(str(v).strip().lower().replace("-", " ").replace("_", " ").replace("/", " ").split())
    s = re.sub(r"\bmotor control (center|centre)\b", "mcc", s)
    if re.search(r"\b(motors?|starters?|overloads?|buckets?|contactors?)\b", s):
        return "motor"
    if re.search(r"\b(bus|buss|busway|switchboard|board|panel|panelboard|switchgear|gear|main|mains|service|"
                 r"feeder|distribution|transformer|secondary)\b", s):
        return "bus"
    raise ValueError(f"Input 'bank_connects_at' is {v!r}, and I cannot place it. Ask the user: does the bank tie "
                     "to a bus (a panel, switchboard, switchgear or MCC bus), or to one motor's circuit (its "
                     "starter or MCC bucket, the load side of its overloads, its disconnect or its terminals)?")


def _order(h, i) -> int:
    """Harmonic order as a whole number. '3rd', '5th', '3' all read."""
    raw = h["order"] if "order" in h else None
    if isinstance(raw, str):
        m = re.fullmatch(r"\s*(\d+)\s*(st|nd|rd|th)?\s*(harmonic)?\s*", raw.lower())
        if m:
            raw = m.group(1)
    return _num({"order": raw}, "order", int, lo=1, hi=100,
                slip=f"Harmonic {i + 1}: the order is 1 to 100, like 3, 5, 7.")


def _ordinal(n: int) -> str:
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def _say_orders(orders) -> str:
    names = [_ordinal(o) for o in orders]
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


@register("power-factor-harmonics", "Capacitor kVAR to fix power factor, or THD, K-factor, and neutral current.",
          EXAMPLE, TALK)
def power_factor_harmonics(inputs: dict) -> Result:
    tool = need(inputs, "tool", str).strip().lower()
    if tool.startswith("corr") or tool.startswith("pf") or tool.startswith("power"):
        return _correction(inputs)
    if tool.startswith("harm"):
        return _harmonics(inputs)
    raise ValueError(f"Input 'tool' should be 'correction' or 'harmonics', got {inputs['tool']!r}. Ask the user.")


def _verdicts(c, x, y, shown, size=13, gap=40):
    """Every FAIL and MARGINAL; the passes only when nothing failed or is marginal."""
    bad = [(s, t) for s, t in shown if s != "pass"]
    for state, text in (bad or shown):
        if state == "marginal":
            c.tag(x, y, "MARGINAL  " + text, svg.BG, svg.SECONDARY, svg.INK, size, anchor="start")
        else:
            c.verdict(x, y, state == "pass", text, size)
        y += gap


def _lead_answer(r, reasons) -> dict:
    answer = {}
    fails = [c.name for c in r.checks if c.state == "fail"]
    margs = [c.name for c in r.checks if c.state == "marginal"]
    if fails:
        answer["FAILED"] = "; ".join(fails)
    if margs:
        answer["MARGINAL"] = " ".join(dict.fromkeys(reasons)) + " Marginal: " + "; ".join(margs) + "."
    return answer


# ---------------------------------------------------------------- correction
def _correction(inputs: dict) -> Result:
    kw = _num(inputs, "kw", lo=0.1, hi=50000,
              slip="This takes 0.1 to 50,000 kW. A number that big is usually watts. Ask for kW.")
    pf1 = _pf(inputs, "pf_existing")
    pf2 = _pf(inputs, "pf_target")
    ph = _phase(need(inputs, "phase", str))
    volts = line_to_line(_num(inputs, "volts", lo=100, hi=1000,
                              slip="This takes 100 to 1000 V, line to line. A medium-voltage bank is not covered."),
                         ph, "volts")
    if pf2 < pf1:
        raise ValueError("The target power factor is lower than the one the user has now. Nothing to correct. Ask again.")
    nonlinear = yes_no(need(inputs, "nonlinear_share", str), "nonlinear_share")
    where = _connects_at(need(inputs, "bank_connects_at", str))
    motor_amp = None
    if where == "motor":
        motor_amp = _num(inputs, "motor_wire_ampacity_amps", lo=1, hi=10000,
                         slip="Give the ampacity of the motor's circuit wires in amps, like 65 for 6 AWG at 75 C.")
    elif inputs.get("motor_wire_ampacity_amps") not in (None, ""):
        # a typed number only moves the wire up: the one-third floor is applied, and a step says so
        motor_amp = _num(inputs, "motor_wire_ampacity_amps", lo=1, hi=10000,
                         slip="Give the ampacity of the motor's circuit wires in amps, like 65 for 6 AWG at 75 C.")
    bank = vr = None
    if inputs.get("bank_kvar") not in (None, ""):
        bank = _num(inputs, "bank_kvar", lo=0.5, hi=50000, slip="Give the bank size in kVAR off its nameplate.")
        vr = line_to_line(_num(inputs, "bank_rated_volts", lo=100, hi=1000,
                               slip="Give the bank's rated voltage off its nameplate, line to line."),
                          ph, "bank_rated_volts")
    elif inputs.get("bank_rated_volts") not in (None, ""):
        raise ValueError("A bank rated voltage was given with no bank size. Ask for the bank's kVAR off the same "
                         "nameplate.")

    r = Result("power-factor-harmonics", "Power factor correction", inputs, {})
    reasons = []
    r.step("Power factor taken as lagging", "a capacitor corrects a lagging (inductive) power factor only",
           f"{pf1} now, {pf2} wanted", "lagging")
    a1, a2 = math.acos(pf1), math.acos(pf2)
    t1, t2 = math.tan(a1), math.tan(a2)
    r.step("Angle now", "angle = arccos(PF)", f"arccos({pf1})", f"{math.degrees(a1):.2f} degrees, tan {t1:.4f}")
    r.step("Angle wanted", "angle = arccos(PF)", f"arccos({pf2})", f"{math.degrees(a2):.2f} degrees, tan {t2:.4f}")
    q1, q2 = kw * t1, kw * t2
    kvar = q1 - q2
    r.step("Capacitor kVAR for the target", "kVAR = kW x (tan old angle - tan new angle)",
           f"{fmt(kw)} x ({t1:.4f} - {t2:.4f})", f"{kvar:.1f} kVAR delivered")
    s1, s2 = kw / pf1, kw / pf2
    r.step("kVA before, and at the target", "kVA = kW / PF", f"{fmt(kw)} / {pf1} and {fmt(kw)} / {pf2}",
           f"{s1:.1f} kVA and {s2:.1f} kVA")
    div = volts * SQRT3 if ph == 3 else volts
    form = "I = kVA x 1000 / (V x 1.732)" if ph == 3 else "I = kVA x 1000 / V"

    def sub(x, v=volts):
        return f"{x:.2f} x 1000 / " + (f"({fmt(v)} x 1.732)" if ph == 3 else fmt(v))

    i1, i2 = s1 * 1000 / div, s2 * 1000 / div
    r.step("Current before", form, sub(s1), f"{i1:.1f} A")
    r.step("Current at the target", form, sub(s2), f"{i2:.1f} A")

    # what the bank the user has actually does
    q_show, i_show, pf_show, s_show, delivered, lead = q2, i2, pf2, s2, None, False
    if bank is not None:
        r.use_table("capacitor_overvoltage")
        delivered = bank * (volts / vr) ** 2
        r.step("kVAR the bank delivers here", "rated kVAR x (system volts / rated volts) squared",
               f"{fmt(bank)} x ({fmt(volts)} / {fmt(vr)})^2", f"{delivered:.1f} kVAR")
        q_new = q1 - delivered
        if abs(q_new) < 1e-6 * kw:
            q_new = 0.0   # unity is unity; a rounding crumb is not a leading power factor
        lead = q_new < 0
        s_new = math.hypot(kw, q_new)
        pf_new = kw / s_new
        i_new = s_new * 1000 / div
        r.step("Power factor with the bank you have", "PF = kW / sqrt(kW squared + (kVAR now - delivered) squared)",
               f"{fmt(kw)} / sqrt({fmt(kw)}^2 + ({q1:.1f} - {delivered:.1f})^2)",
               f"{pf_new:.3f}" + (" leading" if lead else " lagging"))
        r.step("Current with the bank you have", form, sub(s_new), f"{i_new:.1f} A")
        q_show, i_show, pf_show, s_show = q_new, i_new, pf_new, s_new

        over = volts / vr
        name_v = f"{fmt(bank)} kVAR bank rated {fmt(vr)} V on {fmt(volts)} V"
        limit_pct = tables.lookup("capacitor_overvoltage", "continuous voltage, percent of rated")
        if over > limit_pct / 100 + 1e-9:
            r.check(name_v, False, f"The bank would run at {edge_pct(over * 100, (limit_pct,))}% of its rated voltage, "
                    f"over this study's {limit_pct}% limit. Get a bank rated for the system voltage.")
        elif over > 1 + 1e-9:
            r.check(name_v, True, f"MARGINAL. Get the bank maker's word that it runs continuously at {fmt(volts)} V, "
                    f"{edge_pct(over * 100, (limit_pct,))}% of its rating. Eaton documents {limit_pct}% for certain "
                    "capacitors. The selected bank's instructions govern.")
            reasons.append(f"Get the bank maker's word on running at {fmt(volts)} V.")
        else:
            r.check(name_v, True, f"Rated at or above the system voltage. It delivers {delivered:.1f} kVAR here.")

        name_b = f"{fmt(bank)} kVAR bank reaches {pf2}"
        if lead:
            r.check(name_b, False, f"Over-corrected. It delivers {delivered:.1f} kVAR and the load needs "
                    f"{q1:.1f} kVAR, so the power factor leads at {pf_new:.3f}. Use a smaller bank or switch it "
                    "in steps.")
        elif nonlinear:
            r.check(name_b, True, f"MARGINAL. Get a power quality reading of displacement power factor and current "
                    f"THD first. On the arithmetic the bank gives PF {pf_new:.3f}, but drives and other "
                    "electronics put a part of the low power factor in harmonics, which a capacitor does not fix.")
        elif pf_new >= pf2 - 1e-9:
            r.check(name_b, True, f"Reaches the target: PF {pf_new:.3f} lagging.")
        else:
            r.check(name_b, False, f"Falls short at PF {pf_new:.3f}. It delivers {delivered:.1f} kVAR here; the "
                    f"target needs {kvar:.1f} kVAR delivered.")

    if nonlinear:
        r.check("Drives and electronics on this bus", True,
                "MARGINAL. Get a power quality reading of displacement power factor and current THD on this bus, "
                "and the bank maker's word on a detuned bank. A capacitor corrects displacement power factor only; "
                "the part harmonics cause stays, and a plain bank can resonate with the drives.")
        reasons.append("Get a power quality reading of displacement power factor and current THD on this bus, and "
                       "the bank maker's word on a detuned bank.")

    # capacitor wire
    r.use_table("capacitor_conductor_percent")
    cap_pct = tables.TABLES["capacitor_conductor_percent"]["values"]["conductor ampacity, percent of rated current"]
    if bank is not None:
        i_cap = bank * 1000 / (vr * SQRT3 if ph == 3 else vr)
        whose = f"the {fmt(bank)} kVAR {fmt(vr)} V bank you named"
        r.step("Bank rated current, at its rated voltage", form.replace("kVA", "rated kVAR").replace("V", "rated V"),
               sub(bank, vr), f"{i_cap:.1f} A")
    else:
        i_cap = kvar * 1000 / div
        whose = "the computed kVAR"
        r.step("Capacitor current, from the computed kVAR", form.replace("kVA", "kVAR"), sub(kvar), f"{i_cap:.1f} A")
    w135 = i_cap * cap_pct / 100
    r.step("Capacitor wire, 135% floor", f"{cap_pct}% of capacitor rated current (believed to match 460.8(A))",
           f"{i_cap:.1f} x {cap_pct / 100:.2f}", f"{w135:.1f} A")
    wire, wire_why = w135, f"{cap_pct}% of {i_cap:.1f} A, sized to {whose}"
    if motor_amp is not None:
        w3 = motor_amp / 3
        if where != "motor":
            r.step("Motor wire ampacity given, bank at the bus", "a typed number only raises the wire",
                   f"{fmt(motor_amp)} A motor wires", "the one-third floor is applied anyway")
        r.step("Capacitor wire, motor floor", "one third of the motor circuit wire ampacity (believed to match "
               "460.8(A))", f"{fmt(motor_amp)} / 3", f"{w3:.1f} A")
        if w3 > w135:
            wire, wire_why = w3, f"one third of the {fmt(motor_amp)} A motor wires, which governs over {cap_pct}% " \
                                 f"of {i_cap:.1f} A ({w135:.1f} A)"
        else:
            wire_why += f", which governs over one third of the {fmt(motor_amp)} A motor wires ({w3:.1f} A)"
        r.step("Capacitor wire, at least", "the larger of the two floors", f"{w135:.1f} A and {w3:.1f} A",
               f"{wire:.1f} A")

    r.warn("Do not correct past 1.0. Leading power factor at light load raises the voltage and can upset generators "
           "and drives. Size the bank for the light-load hours too, or switch it in steps.")
    r.warn("Capacitors and drives on the same bus can resonate. If there are VFDs or lots of electronics, run the "
           "harmonics side first and ask for a detuned bank.")
    r.warn("The capacitor wire number is an ampacity floor. Derating and the breaker or fuse for the bank follow "
           "the maker's instructions.")
    if where == "motor":
        r.warn("A capacitor on a motor's circuit cuts the current the overload sees. The overload setting has to "
               "come off the motor's own figures adjusted for the capacitor (believed to match 460.9 and 430.32); "
               "this calculator does not set it. Keep the bank no bigger than the motor maker allows.")
    if bank is None:
        r.warn("The capacitor wire is sized to the computed kVAR. The bank you buy comes in a standard size, "
               "usually bigger. Give me the bank's kVAR and rated voltage and I'll size the wire to it.")
    r.warn("The utility bills on its own metering and its own rules. The kVAR here is the arithmetic, not the bill.")

    answer = _lead_answer(r, reasons)
    if bank is not None:
        answer["with your bank"] = (f"{delivered:.1f} kVAR delivered at {fmt(volts)} V from {article(fmt(bank))} kVAR "
                                    f"{fmt(vr)} V bank: PF {pf_show:.3f} {'leading' if lead else 'lagging'}, "
                                    f"{i_show:.1f} A")
        answer["current"] = f"{i1:.1f} A before, {i_show:.1f} A with your bank"
        answer["target"] = f"PF {pf2} needs {kvar:.1f} kVAR delivered, which would give {i2:.1f} A"
        answer["kVA"] = f"{s1:.1f} before, {s_show:.1f} with your bank"
        answer["power factor"] = (f"{pf1} now, {pf_show:.3f} {'leading' if lead else 'lagging'} with your bank, "
                                  f"{pf2} wanted")
    else:
        answer["capacitor"] = f"{kvar:.1f} kVAR delivered to reach PF {pf2}"
        answer["current"] = f"{i1:.1f} A before, {i2:.1f} A at the target PF {pf2}"
        answer["kVA"] = f"{s1:.1f} before, {s2:.1f} at the target"
        answer["power factor"] = f"{pf1} now, {pf2} wanted, lagging"
    answer["capacitor wire"] = f"at least {wire:.1f} A ampacity: {wire_why}"
    answer["not checked"] = ("the bank's breaker or fuse, resonance with drives, the light-load hours, "
                             + ("the motor overload setting, " if where == "motor" else "") + "and the utility bill")
    r.answer = answer

    shown = []
    for k in r.checks:
        if k.name.startswith("Drives"):
            shown.append((k.state, "drives on this bus"))
        elif " rated " in k.name:
            shown.append((k.state, "bank volts OK" if k.state == "pass" else
                          ("bank over rated volts" if k.state == "marginal" else "bank rated too low")))
        else:
            shown.append((k.state, "bank reaches target" if k.state == "pass" else
                          ("bank, drives on bus" if k.state == "marginal" else
                           ("bank leads" if lead else "bank misses target"))))
    r.figure_svg = _triangles(kw, pf1, pf2, q1, q_show, kvar, delivered, s1, s_show, i1, i_show, i2, pf_show,
                              lead, shown)
    return r


def _triangles(kw, pf1, pf2, q1, q_show, kvar, delivered, s1, s_show, i1, i_show, i2, pf_show, lead,
               shown) -> str:
    have = delivered is not None
    c = svg.Canvas(900, 560, "Power factor correction",
                   f"{fmt(kw)} kW from PF {pf1}" + (", with the bank you have" if have else f" to PF {pf2}")
                   + ", drawn to scale")
    s = svg.scale_to_fit(kw, max(q1, 1e-9), 380, 320)
    x0, y0 = 70, 440
    x1 = x0 + kw * s
    yb = y0 - q1 * s
    ya = y0 - q_show * s if q_show >= 0 else y0 + min(-q_show * s, 50)
    c.polygon([(x0, y0), (x1, y0), (x1, yb)], svg.BG, svg.SECONDARY, 1.5)
    c.polygon([(x0, y0), (x1, y0), (x1, ya)], svg.RISK_TINT if lead else svg.ACCENT_TINT,
              svg.RISK if lead else svg.ACCENT, 2)
    c.line(x0, y0, x1, yb, svg.SECONDARY, 2, "7 5")
    c.line(x0, y0, x1, ya, svg.RISK if lead else svg.ACCENT, 3)
    c.line(x1, ya, x1, yb, svg.ACCENT, 6, cap="butt")
    c.line(x0, y0, x1, y0, svg.INK, 3)
    c.text((x0 + x1) / 2, y0 - 10 if lead else y0 + 24, f"{fmt(kw)} kW", 14, svg.INK, "middle", "700")
    cut = delivered if have else kvar
    after_y = (y0 + ya) / 2 + 5
    cap_y = (ya + yb) / 2 + 5
    if lead:
        c.text(x1 + 14, after_y + 8, f"leading: {-q_show:.1f} kVAR", 13, svg.RISK, "start", "600")
        cap_y = min(cap_y, after_y - 24)
    elif q_show * s > 1:
        c.text(x1 + 14, after_y, f"left after: {q_show:.1f} kVAR", 13, svg.SECONDARY, "start", "600")
        cap_y = min(cap_y, after_y - 24)
    c.text(x1 + 14, cap_y, f"capacitor: {cut:.1f} kVAR", 14, svg.ACCENT, "start", "700")

    px = 640
    c.tag(px, 112, f"Bank gives {delivered:.1f} kVAR" if have else f"Add {kvar:.1f} kVAR", size=15,
          anchor="start")
    c.text(px, 160, "Before", 14, svg.INK, "start", "700")
    c.line(px + 64, 155, px + 104, 155, svg.SECONDARY, 2, "7 5")
    c.text(px, 184, f"PF {pf1}, {s1:.1f} kVA", 13, svg.SECONDARY)
    c.text(px, 206, f"{q1:.1f} kVAR, {i1:.1f} A", 13, svg.SECONDARY)
    c.text(px, 244, "With your bank" if have else "At the target", 14, svg.INK, "start", "700")
    c.line(px + 124, 239, px + 164, 239, svg.RISK if lead else svg.ACCENT, 3)
    c.text(px, 268, f"PF {pf_show:.3f}{' leading' if lead else ''}, {s_show:.1f} kVA", 13, svg.INK)
    c.text(px, 290, f"{abs(q_show):.1f} kVAR, {i_show:.1f} A", 13, svg.INK)
    if have:
        c.text(px, 328, f"Target: {kvar:.1f} kVAR, {i2:.1f} A", 13, svg.SECONDARY, "start", "600")
    else:
        c.text(px, 328, f"{i1 - i2:.1f} A less on the feeder", 13.5, svg.INK, "start", "700")
    if shown:
        _verdicts(c, px, 372, shown, 12)
    c.caption("Power triangles to scale, before and " + ("with the bank you have" if have else "at the target")
              + ". The capacitor cuts kVAR, not kW.")
    return c.render()


# ---------------------------------------------------------------- harmonics
def _harmonics(inputs: dict) -> Result:
    hs = inputs.get("harmonics")
    if not hs:
        raise ValueError("Missing input: harmonics. Ask for each harmonic order and its percent of the "
                         "fundamental off the meter. Do not guess.")
    if not isinstance(hs, list):
        raise ValueError("Input 'harmonics' should be a list, each with an order and a percent, like "
                         "[{\"order\": 3, \"percent\": 30}]. Ask the user.")
    nonlinear = yes_no(need(inputs, "nonlinear_share", str), "nonlinear_share")
    pairs, signed = [], False
    for i, h in enumerate(hs):
        if not isinstance(h, dict):
            raise ValueError(f"Harmonic {i + 1} should have an order and a percent, got {h!r}. Ask the user.")
        order = _order(h, i)
        raw = h.get("percent")
        if isinstance(raw, str) and re.search(r"%|percent|pct", raw.lower()):
            signed = True
        pct = _num(h, "percent", lo=0, hi=300,
                   slip=f"Harmonic {i + 1}: percent of the fundamental, off the meter, 0 to 300.")
        if any(o == order for o, _ in pairs):
            raise ValueError(f"Harmonic order {order} is in the list twice. Ask the user which reading is right.")
        if order == 1:
            if abs(pct - 100) > 1e-9:
                raise ValueError(f"The fundamental is given as {fmt(pct, 3)}. Every harmonic percent is a percent "
                                 "of the fundamental, so the fundamental is 100 by definition. Leave it out or give "
                                 "it as 100, and give each harmonic as the meter's percent of the fundamental. Ask "
                                 "the user.")
            continue
        pairs.append((order, pct))
    if not pairs:
        raise ValueError("Only the fundamental was given. Ask for the 3rd, 5th, 7th, 9th, 11th, 13th and 15th "
                         "harmonic percents off the meter.")
    nonzero = [p for _, p in pairs if p > 0]
    if nonzero and not signed and max(nonzero) < 1:
        sq = math.sqrt(sum(p * p for _, p in pairs))
        raise ValueError(f"Every harmonic given is under 1 with no percent sign. Read as percents, THD is "
                         f"{sq:.2f}%. Read as decimals of the fundamental, THD is {sq * 100:.1f}%. Ask the user "
                         "which the meter shows. If it is percent, give it with the sign, like \"0.4%\"; if it is "
                         "a decimal, give it times 100, like 40.")
    fund = 100.0
    pairs = sorted([(1, fund)] + pairs)
    given = {o for o, _ in pairs}

    r = Result("power-factor-harmonics", "Harmonics: THD, K-factor, neutral current", inputs, {})
    reasons = []
    others = [(o, p) for o, p in pairs if o > 1]
    sumsq = sum(p * p for _, p in others)
    thd = math.sqrt(sumsq) / fund * 100
    r.step("Total harmonic distortion", "THD (%) = 100 x sqrt(sum of harmonic squares) / fundamental",
           "100 x sqrt(" + " + ".join(f"{fmt(p)}^2" for _, p in others) + f") / {fmt(fund)}", f"{thd:.1f}%")
    pu = [(o, p / fund) for o, p in pairs]
    num = sum((i * i) * (o * o) for o, i in pu)
    den = sum(i * i for _, i in pu)
    k = num / den
    r.step("K-factor, top", "sum of (Ih squared x h squared), Ih per unit of the fundamental",
           " + ".join(f"{i:.2f}^2 x {o}^2" for o, i in pu), f"{num:.4f}")
    r.step("K-factor, bottom", "sum of Ih squared", " + ".join(f"{i:.2f}^2" for _, i in pu), f"{den:.4f}")
    r.step("K-factor", "top / bottom", f"{num:.4f} / {den:.4f}", f"{k:.2f}")
    trip = [(o, i) for o, i in pu if o % 3 == 0]
    trip_pu = math.sqrt(sum(i * i for _, i in trip))
    neutral_pu = 3 * trip_pu
    r.step("Neutral current on a wye, per unit of the fundamental",
           "3 x sqrt(sum of the triplen harmonics squared); triplens (3rd, 9th, 15th) add in the neutral",
           "3 x sqrt(" + (" + ".join(f"{i:.2f}^2" for _, i in trip) or "0") + ")", f"{neutral_pu:.3f}")

    # A declared meter range sets which orders could have contributed to its THD.
    top_given = max(given)
    if inputs.get("meter_highest_order") not in (None, ""):
        hmax = _num(inputs, "meter_highest_order", int, lo=2, hi=100,
                    slip="Give the highest harmonic order the meter reads, like 25, 40 or 50.")
        if hmax < top_given:
            raise ValueError(f"The meter's highest order is given as {hmax}, but the {_ordinal(top_given)} is in the "
                             "list. Ask the user which is right.")
        r.step("Highest order the meter reads", "as you gave it", f"{hmax}", f"the {_ordinal(hmax)}")
    else:
        hmax = max(50, top_given)
        r.step("Highest order the meter reads", "study assumption: at least the 50th order if not given",
               "", f"the {_ordinal(hmax)}")
    unread = [o for o in range(2, hmax + 1) if o not in given]
    # A narrower instrument cannot waive the readings needed for a conclusion.
    missing = [o for o in REQUIRED_ORDERS if o not in given]

    hole_words = ""
    if missing:
        hole_words = (f"Read the {_say_orders(missing)} harmonic too; a zero is a reading. Without "
                      f"{'it' if len(missing) == 1 else 'them'} the neutral and the K-factor can be higher or lower "
                      "than shown.")
        if max(missing) > hmax:
            hole_words += " Use a meter that reads through at least the 15th harmonic."
        r.check(f"Readings for the {_say_orders(missing)} harmonic", True, "MARGINAL. " + hole_words)
        reasons.append(hole_words)

    thd_m = None
    if inputs.get("thd_measured_percent") not in (None, ""):
        thd_m = _num(inputs, "thd_measured_percent", lo=0, hi=300,
                     slip="Give the total current THD the meter displays, in percent, like 32.5.")
        tolerance = max(0.1, 0.01 * thd)
        if not unread and abs(thd_m - thd) > tolerance:
            raise ValueError(f"The meter shows {fmt(thd_m, 2)}% THD, but the complete spectrum adds to {thd:.2f}%. "
                             "Check that the spectrum and THD are from the same reading and meter range.")
        if thd_m < thd - tolerance:
            raise ValueError(f"The meter's total THD is given as {fmt(thd_m, 2)}%, but the orders listed add up to "
                             f"{thd:.2f}%. The total cannot be less than its parts. Ask the user to read both off "
                             "the meter again, the total current THD and each order, from the same reading.")
    rem = 0.0
    open_top = False
    if thd_m is not None and unread:
        rem = math.sqrt(max(0.0, thd_m * thd_m - sumsq))
        r.step("Unread remainder", "sqrt(meter THD squared - sum of the listed orders squared), never under zero",
               f"sqrt({fmt(thd_m, 2)}^2 - {sumsq:.2f})", f"{rem:.2f}% of the fundamental")
    elif unread:
        open_top = True
    r2 = (rem / 100) ** 2
    den_t = den + r2
    lo_order = unread[0] if unread else hmax
    hi_order = unread[-1] if unread else hmax
    # The remainder can only contribute to the neutral if a multiple of three remains unread.
    triplen_r2 = r2 if any(order % 3 == 0 for order in unread) else 0.0
    k_hi = (num + r2 * hi_order * hi_order) / den_t
    k_lo = (num + r2 * lo_order * lo_order) / den_t
    if rem > 0:
        r.step("K-factor, heavy end", f"whole remainder at the {_ordinal(hi_order)}: (top + r^2 x {hi_order}^2) / "
               "(bottom + r^2)", f"({num:.4f} + {r2:.6f} x {hi_order * hi_order}) / ({den:.4f} + {r2:.6f})", f"{k_hi:.2f}")
        r.step("K-factor, light end", f"whole remainder at the {_ordinal(lo_order)}, the lowest order not read",
               f"({num:.4f} + {r2:.6f} x {lo_order * lo_order}) / {den_t:.4f}", f"{k_lo:.2f}")
    open_words = ("Give the total current THD the meter displays, or every order it reads up to its highest. The "
                  "orders missing from the spectrum are unbounded and can raise the K-factor or neutral current.")
    if open_top:
        r.check("Orders above the ones listed", True, "MARGINAL. " + open_words)
        reasons.append(open_words)
    between_words = ("Read the missing orders off the meter's spectrum screen. The unread "
                     f"{rem:.1f}% could sit anywhere from the {_ordinal(lo_order)} to the {_ordinal(hi_order)}, "
                     "and where it sits decides this.")

    r.use_table("transformer_k_ratings")
    ks = tables.TABLES["transformer_k_ratings"]["values"]["ratings"]
    k_next = next((x for x in ks if x >= k_hi - 1e-9), None)
    r.step("Smallest standard K rating that covers it", "first common rating at or above the heavy-end K-factor",
           f"K {k_hi:.2f}", f"K-{k_next}" if k_next else "above the common ratings")

    amps = None
    if inputs.get("phase_amps") not in (None, ""):
        amps = _num(inputs, "phase_amps", lo=0.1, hi=10000, slip="Give the phase current in amps, off the meter.")
    n_amp = None
    if inputs.get("neutral_ampacity_amps") not in (None, ""):
        n_amp = _num(inputs, "neutral_ampacity_amps", lo=1, hi=10000,
                     slip="Give the neutral's usable ampacity in amps, after derating.")
    neutral = n_hi = i_fund = None
    if amps is not None:
        i_fund = amps / math.sqrt(den_t)
        neutral = neutral_pu * i_fund
        n_hi = 3 * math.sqrt(trip_pu * trip_pu + triplen_r2) * i_fund
        r.step("Fundamental amps in the phase", "phase rms amps / sqrt(sum of Ih squared, remainder included)",
               f"{fmt(amps)} / sqrt({den_t:.4f})", f"{i_fund:.1f} A")
        r.step("Neutral amps, from the orders listed", "neutral per unit x fundamental amps",
               f"{neutral_pu:.3f} x {i_fund:.1f}", f"{neutral:.1f} A")
        if triplen_r2 > 0:
            r.step("Neutral amps, heavy end", "whole remainder taken as triplen: 3 x sqrt(triplens^2 + r^2) x "
                   "fundamental amps", f"3 x sqrt({trip_pu:.4f}^2 + {triplen_r2:.6f}) x {i_fund:.1f}", f"{n_hi:.1f} A")
        if n_amp is None:
            name = f"Neutral {n_hi:.1f} A against its ampacity"
            words = (f"Give the neutral's size and its usable ampacity after derating. It carries up to {n_hi:.1f} A "
                     f"on {article(fmt(amps))} A phase; being over or under the phase current does not settle it.")
            r.check(name, True, "MARGINAL. " + words)
            reasons.append(words)
        else:
            name = f"Neutral {n_hi:.1f} A against its {fmt(n_amp)} A ampacity"
            if missing:
                r.check(name, True, "MARGINAL. " + hole_words)
            elif open_top:
                r.check(name, True, "MARGINAL. " + open_words)
            elif n_hi <= n_amp + 1e-9:
                r.check(name, True, "The neutral's ampacity covers it, with the unread remainder taken as triplen."
                        if triplen_r2 > 0 else "The neutral's ampacity covers it.")
            elif neutral > n_amp + 1e-9:
                r.check(name, False, "The neutral carries more than its ampacity on the orders read alone. Size the "
                        "neutral up, or run a double neutral.")
            else:
                r.check(name, True, f"MARGINAL. {between_words} The neutral is {neutral:.1f} A on the orders read and "
                        f"up to {n_hi:.1f} A if the rest is triplen.")
                reasons.append(between_words)
    elif n_amp is not None:
        words = "Give the phase current in amps so the neutral comes out in amps to compare with its ampacity."
        r.check(f"Neutral against its {fmt(n_amp)} A ampacity", True, "MARGINAL. " + words)
        reasons.append(words)
    if inputs.get("transformer_k") not in (None, ""):
        kr = _num(inputs, "transformer_k", lo=1, hi=50,
                  slip="Give the K rating off the transformer nameplate: 4, 9, 13, 20, and so on.")
        name = f"K-factor up to {k_hi:.2f} against a K-{fmt(kr)} transformer"
        if missing:
            r.check(name, True, "MARGINAL. " + hole_words)
        elif open_top:
            r.check(name, True, "MARGINAL. " + open_words)
        elif k_hi <= kr + 1e-9:
            r.check(name, True, f"The rating covers it, with the unread remainder at the {_ordinal(hi_order)}."
                    if rem > 0 else "The rating covers it.")
        elif k_lo > kr + 1e-9:
            r.check(name, False, "Above the rating wherever the unread remainder sits. Go to a higher K or derate it.")
        else:
            r.check(name, True, f"MARGINAL. {between_words} K is {k_lo:.2f} to {k_hi:.2f} against K-{fmt(kr)}.")
            reasons.append(between_words)

    if nonlinear:
        r.warn("You said nonlinear loads are a large part of this load. On a four-wire wye where the major portion "
               "of the load is nonlinear, the neutral counts as a current-carrying conductor when you derate "
               "(believed to match 310.15(E)(3) in the 2023 book, 310.15(B)(5)(c) in 2017; check your book). The "
               "neutral ampacity you give has to be the figure derated with the neutral counted.")
    else:
        r.warn("You said nonlinear loads are not a large part of this load, so that rule does not make the "
               "neutral count as current-carrying. If the major portion of the load turns out to be drives, "
               "rectifiers, UPS or LED drivers, it counts (believed to match 310.15(E)(3) in 2023, "
               "310.15(B)(5)(c) in 2017).")
    r.warn("This assumes the three phases are balanced and carry the same harmonics. Unbalance adds fundamental "
           "current to the neutral on top of this.")
    r.warn("Harmonic percents come off a power quality meter on the actual load. A clamp meter that reads only "
           "true rms does not give them.")
    r.warn("K-factor here is the plain sum. Transformer makers also use a factor-K method for derating standard "
           "units. Ask which one the spec means.")
    r.warn("High THD and capacitors do not mix. Check for resonance before adding a power factor bank.")

    answer = _lead_answer(r, reasons)
    part = " from the orders given" if (missing or open_top) else ""
    answer["THD"] = f"{thd:.1f}%" + (" in the orders listed" if rem > 0 else part)
    if thd_m is not None:
        answer["THD on the meter"] = f"{fmt(thd_m, 2)}%"
    answer["K-factor"] = (f"{k:.2f}{part}" if rem <= 0 else
                          f"{k:.2f} from the orders listed, up to {k_hi:.2f} with the unread {rem:.1f}% at the "
                          f"{_ordinal(hi_order)}")
    if neutral is None:
        n_pu_hi = 3 * math.sqrt(trip_pu * trip_pu + triplen_r2)   # the unread remainder taken as triplen: the heavy end
        answer["neutral"] = (f"up to {n_pu_hi:.3f} x fundamental ({neutral_pu:.3f} from the orders listed)"
                             if triplen_r2 > 0 else f"{neutral_pu:.2f} x fundamental{part}")
    elif triplen_r2 > 0:
        answer["neutral"] = (f"up to {n_hi:.1f} A on {article(fmt(amps))} A phase ({neutral:.1f} A from the orders "
                             "listed)")
    else:
        answer["neutral"] = f"{neutral:.1f} A on {article(fmt(amps))} A phase{part}"
    if k_next:
        answer["K-rated transformer"] = f"K-{k_next} or higher" + (
            ", from the orders given; the orders not read can change it" if (missing or open_top) else "")
    if i_fund is not None:
        answer["fundamental"] = f"{i_fund:.1f} A"
    answer["not checked"] = "unbalance between phases, resonance, and the transformer's own derating"
    r.answer = answer

    shown = []
    for chk in r.checks:
        if chk.name.startswith("Readings"):
            shown.append((chk.state, "readings missing"))
        elif chk.name.startswith("Orders above"):
            shown.append((chk.state, "meter total THD needed"))
        elif chk.name.startswith("Neutral"):
            shown.append((chk.state, {"pass": "neutral within ampacity", "fail": "neutral over ampacity"}.get(
                chk.state, "neutral size not given" if n_amp is None or amps is None else "neutral: read more")))
        else:
            shown.append((chk.state, {"pass": "K rating covers it", "fail": "K rating too low"}.get(
                chk.state, "K: read more orders")))
    tail = (f"to {hmax}", None if open_top else rem) if (open_top or rem > 0) else None
    r.figure_svg = _bars(pairs, missing, tail, thd, k, k_hi, 3 * math.sqrt(trip_pu * trip_pu + triplen_r2), neutral, n_hi,
                         amps, shown)
    return r


def _bars(pairs, missing, tail, thd, k, k_hi, neutral_pu, neutral, n_hi, amps, shown) -> str:
    c = svg.Canvas(900, 560, "Harmonic spectrum", "Each harmonic as a percent of the fundamental")
    gx0, gx1, gy0, gy1 = 90, 580, 112, 440
    top = max(p for _, p in pairs)
    top = max(25.0, math.ceil(top / 25.0) * 25.0)
    py = (gy1 - gy0) / top
    step = 25.0 if top <= 150 else 50.0
    v = 0.0
    while v <= top + 1e-9:
        yy = gy1 - v * py
        c.line(gx0, yy, gx1, yy, svg.BORDER, 1)
        c.text(gx0 - 10, yy + 4, f"{v:.0f}%", 11.5, svg.SECONDARY, "end")
        v += step
    slots = [(str(o), p, o) for o, p in sorted([(o, p) for o, p in pairs] + [(o, None) for o in missing])]
    if tail is not None:
        slots.append((tail[0], tail[1], None))   # the orders above the list: a dashed bar, or "?" when unbounded
    n = len(slots)
    slot = (gx1 - gx0) / n
    bw = min(42.0, slot * 0.62)
    for i, (label, p, o) in enumerate(slots):
        cx = gx0 + slot * (i + 0.5)
        if slot >= 22 or o is None:
            c.text(cx, gy1 + 20, label, 12 if o is not None else 11, svg.INK, "middle", "600")
        if p is None:   # a hole is drawn where it is
            c.rect(cx - bw / 2, gy1 - 40, bw, 40, svg.WHITE, svg.MUTED, 1.5, rx=2, dash="4 3")
            c.text(cx, gy1 - 16, "?", 15, svg.SECONDARY, "middle", "700")
            continue
        if o is None:   # the unread remainder, bounded by the meter's total THD
            hgt = max(p * py, 2.0)
            c.rect(cx - bw / 2, gy1 - hgt, bw, hgt, svg.WHITE, svg.MUTED, 1.5, rx=2, dash="4 3")
            c.text(cx, gy1 - hgt - 8, f"{fmt(p, 1)}%", 11.5, svg.SECONDARY, "middle", "600")
            continue
        col = svg.INK if o == 1 else (svg.COPPER if o % 3 == 0 else svg.ACCENT)
        c.rect(cx - bw / 2, gy1 - p * py, bw, max(p * py, 0.5), col, "none", 0, rx=2)
        if slot >= 34:
            c.text(cx, gy1 - p * py - 8, f"{fmt(p, 1)}%", 11.5, svg.INK, "middle", "600")
    c.line(gx0, gy1, gx1, gy1, svg.INK, 1.5)
    c.text((gx0 + gx1) / 2, gy1 + 44, "harmonic order", 12.5, svg.SECONDARY, "middle")

    px = 630
    c.tag(px, 112, f"THD {thd:.1f}%", size=16, anchor="start")
    c.tag(px, 160, f"K {k:.2f} to {k_hi:.2f}" if k_hi > k + 0.005 else f"K-factor {k:.2f}", size=16,
          anchor="start")
    if neutral is not None:
        c.text(px, 208, f"Neutral up to {n_hi:.1f} A" if n_hi > neutral + 0.05 else f"Neutral {neutral:.1f} A",
               15, svg.INK, "start", "700")
        c.text(px, 230, f"on {article(fmt(amps))} A phase", 13, svg.SECONDARY)
    else:
        c.text(px, 208, f"Neutral up to {neutral_pu:.2f} x fund." if tail and tail[1] else
               f"Neutral {neutral_pu:.2f} x fundamental", 15, svg.INK, "start", "700")
    c.legend(px, 270, [(svg.INK, "fundamental"), (svg.ACCENT, "harmonic"),
                       (svg.COPPER, "triplen: adds in the neutral"), (svg.MUTED, "dashed: not read on its own")])
    if shown:
        _verdicts(c, px, 370, shown, 12)
    c.caption("Harmonic percents as measured. Triplens add in a wye neutral; the rest cancel.")
    return c.render()
