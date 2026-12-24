"""Transformer: full-load amps both sides, primary and secondary protection, secondary wire, next size up."""
from __future__ import annotations

from . import chicago, svg, tables
from . import local_codes
from .calc_continuous_load import TERMINAL_RULE, term_col, terminal_marking
from .core import edge_pct, SQRT3, Result, fmt, line_to_line, need, register, yes_no, article

tables.TABLES.setdefault("transformer_kva_standard", {
    "basis": "product",
    "believed_to_match": "Not a code value: selected kVA classes in HPS Transformer Tap Specifications, Tables 2-1 and 2-2, and "
                         "Schneider Electric FA91532 (2000 and 2500 kVA in its medium-voltage list). Confirm that "
                         "the maker offers the voltage, winding and capacity combination for this job.",
    "columns": ["kVA ratings"],
    "values": {"three-phase": [15, 30, 45, 75, 112.5, 150, 225, 300, 500, 750, 1000, 1500, 2000, 2500],
               "single-phase": [10, 15, 25, 37.5, 50, 75, 100, 167, 250, 333, 500]},
})

tables.TABLES.setdefault("parallel_min_size", {
    "basis": "rule",
    "believed_to_match": "310.10(H): the smallest conductor that may run in parallel",
    "values": {"smallest size": tables.PARALLEL_MIN_SIZE},
})

EXAMPLE = {
    "kva": 75,
    "primary_volts": 480,
    "secondary_volts": 208,
    "phase": 3,
    "material": "cu",
    "load_kva": 60,
    "phase_loads_kva": [20, 20, 20],
    "load_continuous": "no",
}

TALK = [
    "What size transformer, in kVA? Off the nameplate, kVA and not VA.",
    "Primary volts and secondary volts, line to line? On three-phase that's 480 and 208, not 277 and 120.",
    "Three-phase or single-phase?",
    "Copper or aluminum for the wire? I need you to say it. Aluminum runs bigger.",
    "Are the breakers and the gear marked 75 C? On 100 amps and under I use the 60 C column unless they are. "
    "Over 100 amps I use 75 C unless the lug says 60 C only. Read me the number on the lug: 60 or 75.",
    "Do you know the load in kVA? I can tell you the next standard transformer size.",
    "On three-phase, are these winding loads or a schedule splitting two-pole loads? Give verified winding kVA or amps "
    "per phase on the secondary. One heavy phase can overload its winding while the total looks fine.",
    "Does that load run three hours or more at a time? Yes or no. Continuous load needs wire at 125 percent.",
    "Already have a secondary wire size picked, and how many parallel sets? I'll check it against the secondary "
    "device.",
    "Already have a secondary breaker or fuse picked, in amps? Is it a breaker or a fuse?",
    "Already have a primary breaker or fuse, in amps? Is it a breaker or a fuse? I'll check it both ways.",
]

_BREAKER_WORDS = {"breaker", "breakers", "cb", "circuit breaker", "inverse time", "inverse time breaker",
                  "molded case", "molded case breaker", "mccb", "thermal magnetic", "thermal magnetic breaker"}
_FUSE_WORDS = {"fuse", "fuses", "fused", "fusible", "fused switch", "fused disconnect", "fusible switch",
               "time delay fuse", "dual element fuse", "fuse and switch"}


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


def _sz(size: str) -> str:
    s = str(size)
    if s.isdigit() and int(s) >= 250:
        return f"{s} kcmil"
    return s if "/" in s else f"#{s}"


def _ratings() -> list:
    return tables.TABLES["standard_ocpd"]["values"]["ratings"]


def _list(fuse: bool) -> list:
    """Standard ratings for a breaker, or for a fuse with the fuse-only ratings added (believed to match 240.6(A))."""
    return sorted(set(_ratings()) | set(tables.fuse_only_ratings())) if fuse else list(_ratings())


def _up(amps: float, fuse: bool):
    """Smallest standard rating at or above amps, or None."""
    for x in _list(fuse):
        if x >= amps - 1e-9:
            return x
    return None


def _down(amps: float, fuse: bool):
    """Largest standard rating that does not exceed amps, or None."""
    rs = [x for x in _list(fuse) if x <= amps + 1e-9]
    return rs[-1] if rs else None


def _kind(inputs, key: str, side: str):
    """'breaker', 'fuse', or None when the user did not say."""
    v = inputs.get(key)
    if v in (None, ""):
        return None
    w = " ".join(str(v).strip().lower().replace("-", " ").replace("_", " ").split())
    if w in _BREAKER_WORDS:
        return "breaker"
    if w in _FUSE_WORDS:
        return "fuse"
    raise ValueError(f"Input '{key}' should be breaker or fuse, got {v!r}. Ask the user whether the {side} "
                     "device is a breaker or a fuse.")


def _pick(limit: float, up: bool, kind):
    """(device, label): the device to name for this side. Kind not said: the breaker list, and a fuse when no
    breaker is that small. label is 'fuse', 'breaker', or '' when either kind gives the same."""
    if kind == "fuse":
        d = _up(limit, True) if up else _down(limit, True)
        lab = "fuse"
    else:
        d = _up(limit, False) if up else _down(limit, False)
        lab = "breaker" if kind == "breaker" else ""
        if d is None and kind is None:
            d = _up(limit, True) if up else _down(limit, True)
            lab = "fuse"
    if d is None and up:
        raise ValueError(f"{limit:.0f} A is above the largest standard rating in the table.")
    return d, lab


def _dev_txt(d, lab: str) -> str:
    return f"{d} A" + (f" {lab}" if lab else "")


def _ceilings(limit: float, up: bool, kind) -> dict:
    """The most a device may be, for each kind it could be. With rounding up, the next standard size of that kind."""
    kinds = [kind] if kind else ["breaker", "fuse"]
    return {k: ((_up(limit, k == "fuse") or limit) if up else limit) for k in kinds}


def _dy_lines(wi: list, pfs: list, leads: list) -> list:
    """Delta-wye primary line currents: each line is the phasor difference of two winding currents, each winding
    at its phase angle less its power factor angle (lagging), or plus it (leading)."""
    import cmath
    import math
    base = (0.0, -120.0, 120.0)
    w = [cmath.rect(wi[k], math.radians(base[k] + (1 if leads[k] else -1) * math.degrees(math.acos(min(1.0, pfs[k])))))
         for k in range(3)]
    return [abs(w[a] - w[b]) for a, b in ((0, 1), (1, 2), (2, 0))]


def _pf(raw, key: str):
    """(power factor, leading) from 0.8, "0.8", "0.8 lagging" or "0.8 leading". Lagging unless the user says leading."""
    lead = False
    if isinstance(raw, str):
        t = raw.strip().lower()
        for word, is_lead in (("leading", True), ("lead", True), ("lagging", False), ("lag", False)):
            if t.endswith(word):
                t, lead = t[: -len(word)].strip(), is_lead
                break
        raw = t
    v = _num({key: raw}, key, lo=0.05, hi=1, slip="Power factor is a decimal: 0.8, not 80. Say leading after it "
                                                     "for a leading load, like \"0.9 leading\".")
    return v, lead


def _three(inputs, key: str, hi: float, unit: str):
    v = inputs.get(key)
    if v in (None, ""):
        return None
    if not isinstance(v, (list, tuple)) or len(v) != 3:
        raise ValueError(f"Input '{key}' takes three numbers, one for each phase, like [40, 10, 10]. Got {v!r}. "
                         "Ask for the load on phase A, B and C off the panel schedule.")
    return [_num({key: x}, key, lo=0, hi=hi, slip=f"Each phase load is in {unit}.") for x in v]


def _col_for(device: float, marked, only60: bool = False, size=None) -> str:
    """Terminal column for wire on this device: 60 C at 100 A and under, and on #1 and smaller wire on any device,
    unless marked 75 C; 75 C over 100 A on 1/0 and up; 60 C on any device when the lug is marked 60 C only. Same
    rule as continuous-load (believed to match 110.14(C)(1))."""
    return term_col(device, marked, only60, size)


def _col_step(r, what: str, device: float, marked, only60: bool = False, size=None) -> None:
    col = _col_for(device, marked, only60, size)
    if device > 100 and not only60 and col == "75C":
        return
    why = ("lug marked 60 C only" if only60 else "marked 75 C" if marked else
           "not marked 75 C" if marked is False else "marking not given")
    r.step(f"Terminal column for the {what}", TERMINAL_RULE, f"{device} A device"
           + (f", {_sz(size)} wire" if size else "") + f", {why}", f"{col} column")


def _wire(sets: int, size: str, mat: str) -> str:
    return f"{_sz(size)} {mat}" if sets == 1 else f"{sets} sets of {_sz(size)} {mat}"


def _short(sets: int, size: str, mat: str) -> str:
    return f"{_sz(size)} {mat}" if sets == 1 else f"{sets} x {_sz(size)} {mat}"


def _protected_by(material: str, device: float, temp: str, min_amps: float = 0.0, largest: str = "600",
                  terms=None):
    """(sets, size, total amps): the smallest conductor set a device of this rating protects.

    Total ampacity at least the device, or the next standard rating above the total reaches the device
    and the device is 800 A or less (believed to match 240.4(B)). Small wire is capped by the
    small-conductor limits (believed to match 240.4(D)). Past one 600 kcmil, equal parallel sets of 1/0
    and larger, like tables.pick_conductors. With terms = (marked, only60) the column is the terminal column for
    each size in turn (#1 and smaller is 60 C on any device unless marked 75 C), and temp is not read.
    """
    m = tables.mat(material)
    t = tables.TABLES["ampacity_" + m]
    col = t["columns"].index(temp) if terms is None else None
    top = tables.size_index(largest)
    floor = tables.size_index(tables.PARALLEL_MIN_SIZE)
    for sets in range(1, 13):
        for size in tables.SIZES[(0 if sets == 1 else floor): top + 1]:
            if size not in t["values"]:
                continue
            c = col if terms is None else t["columns"].index(_col_for(device, terms[0], terms[1], size))
            amp = t["values"][size][c] * sets
            if amp < min_amps - 1e-9:
                continue
            lim = tables.small_limit(m, size) if sets == 1 else None
            if lim is not None and lim < device:
                continue
            if amp >= device - 1e-9:
                return sets, size, amp
            if device <= 800 and amp not in _ratings() and tables.next_standard_ocpd(amp) >= device:
                return sets, size, amp
    return None


@register("transformer", "Transformer full-load amps, primary and secondary protection, secondary wire, next size up.",
          EXAMPLE, TALK)
def transformer(inputs: dict) -> Result:
    kva = _num(inputs, "kva", lo=0.05, hi=5000,
               slip="This takes 0.05 to 5000 kVA. A number that big is usually VA. Ask for the kVA on the nameplate.")
    ph = _phase(need(inputs, "phase", str))
    vp = line_to_line(_num(inputs, "primary_volts", lo=100, hi=1000,
                           slip="This takes 100 to 1000 V, line to line. A medium-voltage primary is not covered "
                                "here, and 13.2 is kV, not volts."), ph, "primary_volts")
    vs = line_to_line(_num(inputs, "secondary_volts", lo=12, hi=1000,
                           slip="This takes 12 to 1000 V, line to line. Ask for the nameplate voltage."),
                      ph, "secondary_volts")
    material = tables.mat(need(inputs, "material", str))
    marked, only60 = terminal_marking(inputs)
    given = inputs.get("secondary_conductor_size")
    given = None if given in (None, "") else str(given)
    local_codes.uses(material=material, size=given, volts=vs, use="feeder", where="the secondary conductors", circuit="power")
    if given is not None:
        tables.size_index(given)
    gsets = _num(inputs, "secondary_sets", int, 1, lo=1, hi=12,
                 slip="That is the number of parallel sets on the secondary: 1 for one set of wire.")
    if gsets > 1 and given is None:
        raise ValueError("Input 'secondary_sets' was given without 'secondary_conductor_size'. Ask what size wire is "
                         "in each set.")
    gp = None
    if inputs.get("primary_device_amps") not in (None, ""):
        gp = _num(inputs, "primary_device_amps", lo=1, hi=6000,
                  slip="Give the primary breaker or fuse rating in amps.")
    kp = _kind(inputs, "primary_device_kind", "primary")
    gs = None
    if inputs.get("secondary_device_amps") not in (None, ""):
        gs = _num(inputs, "secondary_device_amps", lo=1, hi=6000,
                  slip="Give the secondary breaker or fuse rating in amps.")
    ks = _kind(inputs, "secondary_device_kind", "secondary")
    load = None
    if inputs.get("load_kva") not in (None, ""):
        load = _num(inputs, "load_kva", lo=0, hi=20000,
                    slip="Give the load in kVA, not VA or watts.")
    ph_kva_in = _three(inputs, "phase_loads_kva", 20000, "kVA, not VA or watts")
    ph_amp_in = _three(inputs, "phase_loads_amps", 60000, "amps on the secondary side")
    cont = None
    if inputs.get("load_continuous") not in (None, ""):
        cont = yes_no(inputs["load_continuous"], "load_continuous")
    rated100 = None
    conn = None
    if inputs.get("connection") not in (None, ""):
        w = " ".join(str(inputs["connection"]).strip().lower().replace("-", " ").replace("/", " ").replace("_", " ")
                     .replace(" to ", " ").split())
        if w in ("delta wye", "delta y", "d y", "dy", "dyn", "dyn1", "dyn11", "delta star", "delta wye grounded"):
            conn = "delta-wye"
        elif w in ("wye wye", "y y", "yy", "yyn", "star star", "wye grounded wye grounded"):
            conn = "wye-wye"
        else:
            raise ValueError(f"Input 'connection' should be delta-wye or wye-wye, got {inputs['connection']!r}. Read "
                             "the connection off the nameplate. Any other connection is not covered here; leave it "
                             "out and the primary current is worked at both ends.")
    if inputs.get("rated_100_percent") not in (None, ""):
        rated100 = yes_no(inputs["rated_100_percent"], "rated_100_percent")
    pfs = leads = None
    pf_list = inputs.get("phase_power_factors")
    pf_one = inputs.get("power_factor")
    if pf_list not in (None, "") and pf_one not in (None, ""):
        raise ValueError("Both 'phase_power_factors' and 'power_factor' were given. Give one: three figures, one for "
                         "each phase, or one figure for all three.")
    if pf_list not in (None, ""):
        if not isinstance(pf_list, (list, tuple)) or len(pf_list) != 3:
            raise ValueError(f"Input 'phase_power_factors' takes three figures, one for each phase, like [1, 0.8, 1]. "
                             f"Got {pf_list!r}. Ask for the power factor of the load on A, B and C.")
        got = [_pf(x, "phase_power_factors") for x in pf_list]
        pfs, leads = [g[0] for g in got], [g[1] for g in got]
    elif pf_one not in (None, ""):
        v, ld = _pf(pf_one, "power_factor")
        pfs, leads = [v] * 3, [ld] * 3
    if ph_kva_in is not None and ph_amp_in is not None:
        raise ValueError("Both 'phase_loads_kva' and 'phase_loads_amps' were given. Ask which one is off the panel "
                         "schedule and give only that one.")
    phases_in = ph_kva_in if ph_kva_in is not None else ph_amp_in
    if phases_in is not None and ph != 3:
        raise ValueError("Phase loads are for a three-phase transformer. On single-phase give 'load_kva'.")
    mat_name = "Cu" if material == "cu" else "Al"

    r = Result("transformer", "Transformer protection and secondary wire", inputs, {})
    for t in ("transformer_ocpd_percent", "standard_ocpd", f"ampacity_{material}",
              "small_conductor_ocpd_limit" + ("_al" if material == "al" else ""), "terminal_temperature_rule"):
        r.use_table(t)
    pct = tables.TABLES["transformer_ocpd_percent"]["values"]
    pics = []   # (state, short text) for every check, in order, for the picture

    # ---- full-load amps
    if ph == 3:
        ip = kva * 1000 / (vp * SQRT3)
        is_ = kva * 1000 / (vs * SQRT3)
        r.step("Primary full-load amps", "I = kVA x 1000 / (V x 1.732)", f"{fmt(kva)} x 1000 / ({fmt(vp)} x 1.732)",
               f"{ip:.1f} A")
        r.step("Secondary full-load amps", "I = kVA x 1000 / (V x 1.732)", f"{fmt(kva)} x 1000 / ({fmt(vs)} x 1.732)",
               f"{is_:.1f} A")
    else:
        ip = kva * 1000 / vp
        is_ = kva * 1000 / vs
        r.step("Primary full-load amps", "I = kVA x 1000 / V", f"{fmt(kva)} x 1000 / {fmt(vp)}", f"{ip:.1f} A")
        r.step("Secondary full-load amps", "I = kVA x 1000 / V", f"{fmt(kva)} x 1000 / {fmt(vs)}", f"{is_:.1f} A")
    vln = vs / SQRT3

    # ---- the load: total, heaviest phase, and the currents it makes on each side
    if inputs.get("multipole_loads") not in (None, "") and yes_no(inputs["multipole_loads"], "multipole_loads"):
        if ph_kva_in is None:
            raise ValueError("Use multipole_loads with panel phase_loads_kva only, not with measured line currents.")
        r.check("Secondary winding loading", False,
                "Panel kVA split across poles does not establish winding current. Obtain the actual connections "
                "and per-winding loads. Only independent nameplate and protection comparisons follow.", state="hold")
        pics.append(("marginal", "winding and load comparisons withheld"))
        phases_in = load = cont = None
    ph_kva = None
    if phases_in is not None:
        ph_kva = list(phases_in) if ph_kva_in is not None else [a * vln / 1000 for a in phases_in]
        if ph_amp_in is not None:
            r.step("Phase loads in kVA", "kVA = A x (V / 1.732) / 1000, line to neutral",
                   ", ".join(f"{fmt(a)} x {fmt(vln, 1)}" for a in phases_in) + " / 1000",
                   ", ".join(fmt(k) for k in ph_kva) + " kVA")
        if load is not None:
            tot = sum(ph_kva)
            if abs(tot - load) > max(0.5, 0.02 * max(tot, load)):
                raise ValueError(f"The phase loads add to {fmt(tot)} kVA and 'load_kva' is {fmt(load)} kVA. They "
                                 "have to agree. Ask which is right, or give only the phase loads.")
    has_load = load is not None or ph_kva is not None
    if cont is not None and not has_load:
        raise ValueError("Input 'load_continuous' was given without a load. Give 'load_kva' or the phase loads too.")
    total = load if load is not None else (sum(ph_kva) if ph_kva is not None else None)
    s_light = s_heavy = p_light = p_heavy = None
    p_ask = ""
    if has_load:
        if ph_kva is not None:
            mx = max(ph_kva)
            s_light = s_heavy = mx * 1000 / vln
            r.step("Secondary load current, heaviest phase", "I = phase kVA x 1000 / (V / 1.732)",
                   f"{fmt(mx)} x 1000 / {fmt(vln, 1)}", f"{s_light:.1f} A")
            every = SQRT3 * mx * 1000 / vp
            wi = [k * 1000 / vp for k in ph_kva]
            pairs = ((0, 1), (1, 2), (2, 0))
            like = [(wi[a] ** 2 + wi[b] ** 2 + wi[a] * wi[b]) ** 0.5 for a, b in pairs]
            if pfs is not None:
                dy = _dy_lines(wi, pfs, leads)
                dy_l = dy_h = max(dy)
                dy_how = ("each line is the phasor difference of two winding currents, each at its own power "
                          "factor (" + ", ".join(f"{fmt(pf)} {'leading' if ld else 'lagging'}"
                                                  for pf, ld in zip(pfs, leads)) + ")", dy)
            else:
                # power factors unknown: a line is at least |Ia - Ib| and at most Ia + Ib
                dy_l, dy_h = max(abs(wi[a] - wi[b]) for a, b in pairs), max(wi[a] + wi[b] for a, b in pairs)
                dy_how = None
            p_ask = ("Give the transformer connection off the nameplate, delta-wye or wye-wye, or clamp the primary "
                     "lines under load." if conn is None else
                     "Give the power factor of each phase's load, or clamp the primary lines under load.")
            if conn == "delta-wye":
                p_light, p_heavy = dy_l, dy_h
                r.step("Primary winding currents, delta-wye", "I = phase kVA x 1000 / primary V",
                       ", ".join(fmt(k) for k in ph_kva) + f" kVA x 1000 / {fmt(vp)}",
                       ", ".join(f"{x:.2f}" for x in wi) + " A")
                if dy_how:
                    r.step("Primary line current, the largest line", dy_how[0],
                           ", ".join(f"{x:.2f}" for x in dy_how[1]) + " A", f"{p_light:.2f} A")
                else:
                    r.step("Primary line current at like power factor, the working number", "square root of "
                           "(Ia squared + Ib squared + Ia x Ib)", ", ".join(f"{x:.2f}" for x in like) + " A",
                           f"{max(like):.2f} A")
                    r.step("Primary line current, light end: power factors not given", "the difference of the two "
                           "winding currents, |Ia - Ib|, the least a line can carry",
                           ", ".join(f"{abs(wi[a] - wi[b]):.2f}" for a, b in pairs) + " A", f"{dy_l:.2f} A")
                    r.step("Primary line current, heavy end: power factors not given", "Ia + Ib, the two winding "
                           "currents in line", ", ".join(f"{wi[a] + wi[b]:.2f}" for a, b in pairs) + " A",
                           f"{dy_h:.2f} A")
            else:
                p_heavy = every if conn == "wye-wye" else max(every, dy_h)
                p_light = every if conn == "wye-wye" else min(dy_l, every)
                r.step("Primary load current, every phase at the heaviest" + (" (exact on wye-wye)" if conn else
                       ", or delta-wye at its worst (the heavy end)"), "I = 1.732 x phase kVA x 1000 / V",
                       f"1.732 x {fmt(mx)} x 1000 / {fmt(vp)}" + ("" if conn or p_heavy <= every + 1e-9 else
                                                                   f"; delta-wye Ia + Ib up to {dy_h:.2f}"),
                       f"{p_heavy:.1f} A")
                if conn is None:
                    r.step("Primary load current, the light end", "the smaller of delta-wye at its least and "
                           "wye-wye. Which is real depends on the connection", f"delta-wye {dy_l:.2f} A, wye-wye "
                           f"{every:.2f} A", f"{p_light:.2f} A")
        elif ph == 3:
            s_light, p_light = total * 1000 / (SQRT3 * vs), total * 1000 / (SQRT3 * vp)
            s_heavy, p_heavy = total * 1000 / vln, SQRT3 * total * 1000 / vp
            r.step("Load current, balanced (the light end)", "I = kVA x 1000 / (V x 1.732)",
                   f"{fmt(total)} x 1000 / ({fmt(vs)} x 1.732), and on the primary at {fmt(vp)} V",
                   f"{s_light:.1f} A secondary, {p_light:.1f} A primary")
            r.step("Load current, all on one phase (the heavy end)", "I = kVA x 1000 / (V / 1.732)",
                   f"{fmt(total)} x 1000 / {fmt(vln, 1)}", f"{s_heavy:.1f} A secondary")
        else:
            s_light = s_heavy = total * 1000 / vs
            p_light = p_heavy = total * 1000 / vp
            r.step("Load current", "I = kVA x 1000 / V", f"{fmt(total)} x 1000 / {fmt(vs)}, and / {fmt(vp)}",
                   f"{s_light:.1f} A secondary, {p_light:.1f} A primary")
        r.step("Continuous load", "a load that runs three hours or more needs wire at 125% of its current "
               "(believed to match 215.2(A)(1))",
               "you said " + ("yes" if cont else "no") if cont is not None else "not said",
               "125%" if cont else "100%" if cont is False else "worked both ways: 100% and 125%")
    m_light = 1.25 if cont else 1.0
    m_heavy = 1.0 if cont is False else 1.25

    # ---- way 1: primary only
    if ip >= 9:
        p1_pct, p1_up = pct["primary only, 9 A or more"], True
    elif ip >= 2:
        p1_pct, p1_up = pct["primary only, 2 A to under 9 A"], False
    else:
        p1_pct, p1_up = pct["primary only, under 2 A"], False
    p1_max = ip * p1_pct / 100
    p1_dev, p1_lab = _pick(p1_max, p1_up, kp)
    r.use_table("standard_fuse_only_ratings")
    r.step("Way 1, primary device only", f"{p1_pct}% of primary amps, "
           + ("next standard size up allowed" if p1_up else "no rounding up"),
           f"{ip:.1f} x {p1_pct / 100:.2f} = {p1_max:.1f} A",
           f"{_dev_txt(p1_dev, p1_lab)} device" if p1_dev else f"no standard breaker that small; fuse at or under "
                                                             f"{p1_max:.1f} A")

    # ---- way 2: primary and secondary
    p2_pct = pct["primary with secondary protection"]
    p2_max = ip * p2_pct / 100
    p2_dev, p2_lab = _pick(p2_max, False, kp)
    r.step("Way 2, primary device when there is also a secondary device",
           f"not over {p2_pct}% of primary amps, largest standard size that does not go over",
           f"{ip:.1f} x {p2_pct / 100:.2f} = {p2_max:.1f} A",
           f"{_dev_txt(p2_dev, p2_lab)} device at most" if p2_dev else
           f"no standard breaker that small; fuse at or under {p2_max:.1f} A")
    if is_ >= 9:
        s_pct, s_up = pct["secondary, 9 A or more"], True
    else:
        s_pct, s_up = pct["secondary, under 9 A"], False
    s_max = is_ * s_pct / 100
    s_dev, s_lab = _pick(s_max, s_up, ks)
    r.step("Way 2, secondary device, the most it may be (a ceiling, believed to match Table 450.3(B))",
           f"{s_pct}% of secondary amps, " + ("next standard size up allowed" if s_up else "no rounding up"),
           f"{is_:.1f} x {s_pct / 100:.2f} = {s_max:.1f} A",
           f"{_dev_txt(s_dev, s_lab)} device at most" if s_dev else
           f"no standard breaker that small; fuse at or under {s_max:.1f} A")

    # ---- given devices against their ceilings
    def three_state(name, ok_heavy, ok_light, ask, pass_d, fail_d, mid_d, pic_pass, pic_fail, pic_mid):
        if ok_heavy:
            r.check(name, True, pass_d)
            pics.append(("pass", pic_pass))
        elif not ok_light:
            r.check(name, False, fail_d)
            pics.append(("fail", pic_fail))
        else:
            r.check(name, True, f"MARGINAL. {ask} {mid_d}")
            pics.append(("marginal", pic_mid))

    def device_check(name, amps, limit, pct_, up, kind, side, short):
        ceil = _ceilings(limit, up, kind)
        how = (f"{pct_}% of the full-load amps is {fmt(limit)} A, and the next standard size up is allowed" if up
               else f"{pct_}% of the full-load amps is {fmt(limit)} A, with no rounding up")
        oks = [amps <= c + 1e-9 for c in ceil.values()]
        most = "; ".join(f"as a {k}, {fmt(c)} A" for k, c in ceil.items()) if len(set(ceil.values())) > 1 \
            else f"{fmt(list(ceil.values())[0])} A"
        three_state(name, all(oks), any(oks), f"Say whether the {side} device is a breaker or a fuse.",
                    f"{how}. The most is {most}.", f"{how}. The most is {most}. {fmt(amps)} A is over it.",
                    f"{how}. The most is {most}.", f"{short} within the most", f"{short} over the most",
                    f"{short}, say breaker or fuse")

    if gp is not None:
        device_check(f"Primary device {fmt(gp)} A, primary only", gp, p1_max, p1_pct, p1_up, kp, "primary",
                     f"primary {fmt(gp)} A (Way 1)")
        device_check(f"Primary device {fmt(gp)} A, with a secondary device", gp, p2_max, p2_pct, False, kp,
                     "primary", f"primary {fmt(gp)} A (Way 2)")
    if gs is not None:
        device_check(f"Secondary device {fmt(gs)} A against the most allowed", gs, s_max, s_pct, s_up, ks,
                     "secondary", f"secondary device {fmt(gs)} A")

    # ---- secondary conductors: ampacity at least the device, no next size up, and the load
    dev_w = gs if gs is not None else s_dev
    sec = sec_nc = need_s = None
    s_col = _col_for(dev_w, marked, only60) if dev_w else ("60C" if only60 else "75C")
    terms = (marked, only60)
    if dev_w:
        need_s = max(dev_w, m_heavy * s_light) if has_load else dev_w
        sec = _protected_by(material, dev_w, s_col, need_s, terms=terms)
        if sec is None:
            raise ValueError(f"No set of {mat_name} wire up to 12 parallel sets of 600 kcmil carries {fmt(need_s)} A. "
                             "That is bus duct territory. Tell the user.")
        if has_load and cont is None:
            sec_nc = _protected_by(material, dev_w, s_col, max(dev_w, s_light), terms=terms)
        sets, size = sec[0], sec[1]
        s_col = _col_for(dev_w, marked, only60, size)
        if given is None:      # no secondary wire given: this is the wire to pull
            local_codes.uses(size=size, material=material, volts=vs, use="feeder", picked=True, where="the secondary",
                             answer_key="secondary wire", circuit="power")
        whose = f"your {fmt(dev_w)} A secondary device" if gs is not None else f"the {dev_w} A secondary device"
        _col_step(r, f"secondary wire on {whose}", dev_w, marked, only60, size)
        r.step("Secondary conductors", "ampacity at least the secondary device rating, no next size up "
               "(believed to match 240.21(C)), and the small-wire limits held on the secondary too, leaning safe "
               "(believed to match 240.4(D))" + (", and at least the load current, at 125% when continuous"
                                                  if has_load else "")
               + ("; past one 600 kcmil, equal parallel sets" if sets > 1 else ""),
               f"need {fmt(need_s, 1)} A in the {s_col} {mat_name} column, on {whose}",
               f"{_wire(*sec[:2], mat_name)} ({fmt(sec[2])} A" + (" total)" if sets > 1 else ")"))
        sizes = [x for x in tables.SIZES if x in tables.TABLES[f"ampacity_{material}"]["values"]]
        i = sizes.index(size)
        if i > 0 and (sets == 1 or tables.size_index(sizes[i - 1]) >= tables.size_index(tables.PARALLEL_MIN_SIZE)):
            one_down = sizes[i - 1]
            amp_down = tables.ampacity(material, one_down, _col_for(dev_w, marked, only60, one_down)) * sets
            lim_down = tables.small_limit(material, one_down) if sets == 1 else None
            if amp_down >= need_s - 1e-9 and lim_down is not None:
                why_not = (f"it carries enough, but the small-wire limit caps {_sz(one_down)} {mat_name} at "
                           f"{lim_down} A (believed to match 240.4(D))")
            else:
                why_not = f"short of {fmt(need_s, 1)} A, and secondary wire gets no next size up"
            r.step("Why not one size smaller", "the next size down" + (", same number of sets" if sets > 1 else ""),
                   f"{_wire(sets, one_down, mat_name)} carries {fmt(amp_down)} A", why_not)

    # ---- primary conductors protected by each primary device, and the load
    p1_col = _col_for(p1_dev, marked, only60) if p1_dev else ("60C" if only60 else "75C")
    p2_col = _col_for(p2_dev, marked, only60) if p2_dev else ("60C" if only60 else "75C")
    p_rec = (p_heavy if ph_kva is not None else p_light) if has_load else None
    conn_doubt = has_load and ph_kva is not None and p_heavy > p_light + 1e-9
    need_p = max(ip, m_heavy * p_rec) if has_load else ip
    p1_wire = _protected_by(material, p1_dev, p1_col, need_p, terms=terms) if p1_dev else None
    p2_wire = _protected_by(material, p2_dev, p2_col, need_p, terms=terms) if p2_dev else None
    if p1_wire:
        p1_col = _col_for(p1_dev, marked, only60, p1_wire[1])
    if p2_wire:
        p2_col = _col_for(p2_dev, marked, only60, p2_wire[1])
    for pw in (p1_wire, p2_wire):
        if pw:
            local_codes.uses(size=pw[1], material=material, volts=vp, use="feeder", picked=True, where="the primary",
                             answer_key="primary wire" if pw is (p1_wire or p2_wire) else None, circuit="power")
    p_nc = {}
    need_pl = max(ip, m_light * p_light) if has_load else ip
    if has_load and (cont is None or conn_doubt):
        p_nc = {"Way 1": _protected_by(material, p1_dev, p1_col, need_pl, terms=terms) if p1_dev else None,
                "Way 2": _protected_by(material, p2_dev, p2_col, need_pl, terms=terms) if p2_dev else None}
    for way, dev_, col_, w in (("Way 1", p1_dev, p1_col, p1_wire), ("Way 2", p2_dev, p2_col, p2_wire)):
        if not w:
            continue
        _col_step(r, f"primary wire on the {dev_} A device ({way})", dev_, marked, only60, w[1])
        r.step(f"Primary wire under {way}", "smallest wire the primary device protects, and at least the primary "
               "full-load amps (believed to match 240.4(B))" + (", and at least the primary load current, at 125% "
                                                                "when continuous (believed to match 215.2(A)(1))"
                                                                if has_load else ""),
               f"{dev_} A device, need {fmt(need_p, 1)} A, {col_} {mat_name} column",
               f"{_wire(*w[:2], mat_name)} ({fmt(w[2])} A" + (" total)" if w[0] > 1 else ")"))

    # ---- 60 C terminals said out loud, with what marked 75 C terminals would buy
    if only60:
        r.warn("Every wire here is sized in the 60 C column because you said the lugs are marked 60 C only. A lug "
               "marked 60 C only is 60 C on any circuit, over 100 A too (believed to match 110.14(C)(1)). If some "
               "of the gear is marked 75 C, tell me which and run it again.")
    elif marked is None:
        notes = []
        for name, dev_, col_, w, fn in (
                ("the secondary wire", dev_w, s_col, sec,
                 lambda: (_protected_by(material, dev_w, "75C", need_s) or (None, None))[:2]),
                ("the Way 1 primary wire", p1_dev, p1_col, p1_wire,
                 lambda: (_protected_by(material, p1_dev, "75C", need_p) or (None, None))[:2]),
                ("the Way 2 primary wire", p2_dev, p2_col, p2_wire,
                 lambda: (_protected_by(material, p2_dev, "75C", need_p) or (None, None))[:2])):
            if not w:
                continue
            alt = fn()
            if alt[1] and (alt[0], tables.size_index(alt[1])) < (w[0], tables.size_index(w[1])):
                # also when the wire picked is 1/0 or up at 75 C only because #1 and smaller were held to 60 C
                notes.append(f"{name} on the {fmt(dev_)} A device would be {_wire(alt[0], alt[1], mat_name)} "
                             f"instead of {_wire(w[0], w[1], mat_name)}")
            elif col_ == "60C":
                notes.append(f"{name} on the {fmt(dev_)} A device would not change")
        if notes:
            r.warn("Wire on devices of 100 A and under, and #1 and smaller wire on any device, is sized in the 60 C "
                   "column because you did not say the terminals are marked 75 C (believed to match "
                   "110.14(C)(1)(a)). With the breakers and the gear "
                   "marked 75 C, " + "; ".join(notes) + ". Read the labels.")

    # ---- the secondary wire the user gave, against the device
    lug_open = marked is None and not only60     # round four: worked at 60 C and at 75 C when not said
    LUGS = ("Read the lugs on the breaker and the panel: 60 C or 75 C? Not said, the wire is held to 60 C; marked "
            "75 C it carries more (believed to match 110.14(C)(1)(a)).")

    def wire_vs(g, dev, at75=False):
        col = "75C" if at75 else _col_for(dev, marked, only60, g)
        amp = tables.ampacity(material, g, col) * gsets
        par_ok = gsets == 1 or tables.size_index(g) >= tables.size_index(tables.PARALLEL_MIN_SIZE)
        lim = tables.small_limit(material, g) if gsets == 1 else None
        lim_ok = lim is None or lim >= dev
        why = []
        if amp < dev:
            why.append(f"Short of {fmt(dev)} A, and secondary wire gets no next size up.")
        if not par_ok:
            why.append(f"{_sz(g)} cannot run in parallel. Parallel sets are 1/0 and larger (believed to match "
                       "310.10(H)).")
        if not lim_ok:
            why.append(f"The small-wire limit caps {_sz(g)} {mat_name} at {lim} A (believed to match 240.4(D)).")
        return amp >= dev and par_ok and lim_ok, amp, col, why, par_ok, lim_ok

    if given is not None and dev_w:
        g = given
        gw = _wire(gsets, g, mat_name)
        gshort = _short(gsets, g, mat_name)
        if not (gsets == 1 or tables.size_index(g) >= tables.size_index(tables.PARALLEL_MIN_SIZE)):
            r.use_table("parallel_min_size")
        ok_h, amp_h, col_h, why_h, par_ok, lim_ok_h = wire_vs(g, dev_w)

        def bad_word(amp_ok, par_ok_, lim_ok_, dev):
            if not par_ok_:
                return f"{gshort} cannot run in parallel"
            if not lim_ok_:
                return f"{gshort} over its small-wire limit on {fmt(dev)} A"
            return f"{gshort} short of {fmt(dev)} A"
        if gs is not None or not s_dev:
            ok75, amp75 = (wire_vs(g, dev_w, True)[:2] if lug_open and col_h == "60C" and not ok_h else (False, None))
            name_w = (f"Secondary wire {gw} against your {fmt(dev_w)} A secondary device" if gs is not None else
                      f"Secondary wire {gw} against {article(fmt(dev_w))} A secondary device")
            if ok75:
                r.check(name_w, True, f"MARGINAL. {LUGS} It carries {fmt(amp_h)} A at 60 C, short of {fmt(dev_w)} A; "
                        f"{fmt(amp75)} A at 75 C, enough.")
                pics.append(("marginal", f"{gshort}, read the lugs"))
            else:
                r.check(name_w, ok_h, f"It carries {fmt(amp_h)} A at {col_h}."
                        + ("" if ok_h else " " + " ".join(why_h) + f" Use {_wire(sec[0], sec[1], mat_name)} or bigger."))
                pics.append(("pass", f"{gshort} carries {fmt(dev_w)} A") if ok_h else
                            ("fail", bad_word(amp_h >= dev_w, par_ok, lim_ok_h, dev_w)))
        else:
            # no secondary device given: heavy end is the most Table 450.3(B) allows, light end is the smallest
            # standard device that carries the load (125% when continuous), or the full-load amps with no load
            light_amps = m_light * s_light if has_load else is_
            light_what = (f"the {fmt(light_amps, 1)} A load" + (" at 125%" if cont else "") if has_load
                          else f"the {is_:.1f} A full load")
            light_dev = _up(light_amps, ks != "breaker") or s_dev
            light_dev = min(light_dev, s_dev)
            ok_l, amp_l, col_l, why_l, _, lim_ok_l = wire_vs(g, light_dev)
            lug_q = ""
            if not ok_l and lug_open and col_l == "60C" and wire_vs(g, light_dev, True)[0]:
                ok_l, lug_q = True, " " + LUGS         # the light end passes only with 75 C lugs
            three_state(f"Secondary wire {gw} against {article(fmt(s_dev))} A secondary device", ok_h, ok_l,
                        "Give the secondary device size." + lug_q,
                        f"It carries {fmt(amp_h)} A at {col_h}, enough for the largest secondary device allowed.",
                        f"It carries {fmt(amp_l)} A at {col_l}. " + " ".join(why_l) + f" Even the smallest device "
                        f"that carries {light_what}, {fmt(light_dev)} A, is too much for it. Use "
                        f"{_wire(sec[0], sec[1], mat_name)} or bigger on the {fmt(s_dev)} A device.",
                        f"It carries {fmt(amp_h)} A at {col_h}: enough for {article(fmt(light_dev))} A secondary device, "
                        f"short of the {fmt(s_dev)} A most the table allows. On {article(fmt(s_dev))} A device use "
                        f"{_wire(sec[0], sec[1], mat_name)}.",
                        f"{gshort} carries {fmt(s_dev)} A",
                        bad_word(amp_l >= light_dev, par_ok, lim_ok_l, light_dev),
                        f"{gshort}, give the secondary device")
    elif given is not None:
        r.warn(f"Your secondary wire, {_wire(gsets, given, mat_name)}, was NOT checked. There is no standard breaker "
               "that small for the secondary, so size the wire to the fuse you pick.")

    # ---- the load against the wire and the device the user gave
    if has_load:
        ask = []
        if cont is None:
            ask.append("Say whether the load runs three hours or more.")
        if s_heavy > s_light + 1e-9 and ph_kva is None:
            ask.append("Give the load on each phase off the panel schedule.")
        ask_t = " ".join(ask)
        need_l, need_h = m_light * s_light, m_heavy * s_heavy
        span = (f"{fmt(need_l, 1)} A" if abs(need_h - need_l) < 0.05 else
                f"{fmt(need_l, 1)} A to {fmt(need_h, 1)} A, light end to heavy end")
        if given is not None and dev_w:
            g_col = _col_for(dev_w, marked, only60, given)
            g_amp = tables.ampacity(material, given, g_col) * gsets
            gshort = _short(gsets, given, mat_name)
            g75 = (tables.ampacity(material, given, "75C") * gsets if lug_open and g_col == "60C" else g_amp)
            ask_g = ask_t + ((" " + LUGS) if g75 > g_amp + 1e-9 and g_amp < need_h - 1e-9 else "")
            three_state(f"Secondary wire {_wire(gsets, given, mat_name)} against the load", g_amp >= need_h - 1e-9,
                        g75 >= need_l - 1e-9, ask_g.strip(),
                        f"It carries {fmt(g_amp)} A at {g_col}; the load needs {span}.",
                        f"It carries {fmt(g_amp)} A at {g_col}; the load needs {span}.",
                        f"It carries {fmt(g_amp)} A at {g_col}; the load needs {span}.",
                        f"{gshort} carries the load", f"{gshort} short of the load",
                        f"{gshort} vs load, see questions")
        # a device carries 125% of a continuous load unless it and its enclosure are listed for 100% (believed
        # to match 215.3). Light end: 125% only when the user said continuous and said not 100% rated.
        for side, dev_amps, cur_l, cur_h, kind in (("Primary", gp, p_light, p_heavy, kp),
                                                   ("Secondary", gs, s_light, s_heavy, ks)):
            if dev_amps is None:
                continue
            r100 = rated100
            d_light = 1.25 if (cont and r100 is False) else 1.0
            d_heavy = 1.0 if (cont is False or r100) else 1.25
            d_ask = list(ask[:1])
            if cont is not False and r100 is None:
                d_ask.append("Say whether the breaker and its enclosure are listed for 100 percent.")
            d_ask += ask[1:]
            if side == "Primary" and conn_doubt:
                d_ask.append(p_ask)
            dl, dh = d_light * cur_l, d_heavy * cur_h
            dspan = (f"{fmt(dl, 1)} A" if abs(dh - dl) < 0.05 else
                     f"{fmt(dl, 1)} A to {fmt(dh, 1)} A, light end to heavy end")
            nxt = _up(dl, kind == "fuse")
            why = (f"The load needs {dspan} on the device (believed to match 215.3"
                   + ("; listed for 100 percent, so 100%" if rated100 and cont else "") + ").")
            three_state(f"{side} device {fmt(dev_amps)} A against the load", dev_amps >= dh - 1e-9,
                        dev_amps >= dl - 1e-9, " ".join(d_ask), why,
                        why + (f" Use {nxt} A or bigger." if nxt else ""), why,
                        f"{side.lower()} device {fmt(dev_amps)} A carries the load",
                        f"{side.lower()} device {fmt(dev_amps)} A short of the load",
                        f"{side.lower()} device {fmt(dev_amps)} A vs load, see questions")
        for way, w in (("Way 1", p1_wire), ("Way 2", p2_wire)):
            nc = p_nc.get(way)
            if w and nc and (nc[0], tables.size_index(nc[1])) != (w[0], tables.size_index(w[1])):
                qs = (["Say whether the load runs three hours or more."] if cont is None else []) + \
                     ([p_ask] if conn_doubt else [])
                r.check(f"Primary wire under {way} and the load", True,
                        f"MARGINAL. {' '.join(qs)} At the heavy end it takes {_wire(w[0], w[1], mat_name)} "
                        f"({fmt(need_p, 1)} A); at the light end {_wire(nc[0], nc[1], mat_name)} does it "
                        f"({fmt(need_pl, 1)} A).")
                pics.append(("marginal", f"primary wire {way}, see questions"))
        if cont is None:
            if given is None and sec and sec_nc and \
                    (sec_nc[0], tables.size_index(sec_nc[1])) != (sec[0], tables.size_index(sec[1])):
                r.check("Secondary wire and a continuous load", True,
                        f"MARGINAL. Say whether the load runs three hours or more. Continuous, it takes "
                        f"{_wire(sec[0], sec[1], mat_name)}; not continuous, {_wire(sec_nc[0], sec_nc[1], mat_name)}.")
                pics.append(("marginal", "secondary wire, say if continuous"))

    # ---- transformer loading, winding by winding, and the next size up
    next_kva = None
    if has_load:
        r.use_table("transformer_kva_standard")
        sizes = tables.TABLES["transformer_kva_standard"]["values"]["three-phase" if ph == 3 else "single-phase"]
        eff = total
        if ph_kva is not None and 3 * max(ph_kva) > total + 1e-9:
            eff = 3 * max(ph_kva)
            r.step("Load the next size has to carry", "each phase carries a third of a three-phase unit, so 3 x the "
                   "heaviest phase", f"3 x {fmt(max(ph_kva))}", f"{fmt(eff)} kVA")
        bigger = [k for k in sizes if k >= eff - 1e-9]
        next_kva = bigger[0] if bigger else None
        r.step("Next standard transformer for the load", "smallest class in the study list at or above the load",
               f"load {fmt(eff)} kVA", f"{fmt(next_kva)} kVA" if next_kva else "above the largest size in the table")
        share = kva / 3
        if ph_kva is not None:
            names = "ABC"
            worst = max(range(3), key=lambda k: ph_kva[k])
            over = [k for k in range(3) if ph_kva[k] > share + 1e-9]
            if ph_amp_in is not None:
                cname = (f"Phase loads {', '.join(fmt(a) for a in ph_amp_in)} A on the secondary against "
                         f"{is_:.1f} A full load per phase")
            else:
                cname = (f"Phase loads {', '.join(fmt(k) for k in ph_kva)} kVA on {article(fmt(kva))} kVA transformer "
                         f"({fmt(share)} kVA per phase)")
            if over:
                r.check(cname, False, "; ".join(
                    (f"Phase {names[k]} carries {fmt(ph_amp_in[k])} A, {edge_pct(ph_kva[k] / share * 100)}% of its "
                     f"{is_:.1f} A" if ph_amp_in is not None else
                     f"Phase {names[k]} carries {fmt(ph_kva[k])} kVA, {edge_pct(ph_kva[k] / share * 100)}% of its "
                     f"{fmt(share)} kVA share") for k in over) + ". That winding is overloaded. Move load to the "
                    "light phases or go bigger.")
                pics.append(("fail", f"phase {names[worst]} at {edge_pct(ph_kva[worst] / share * 100)}% of its winding"))
            else:
                r.check(cname, True, f"Heaviest phase, {names[worst]}, is {edge_pct(ph_kva[worst] / share * 100)}% of "
                        f"its {fmt(share)} kVA share.")
                pics.append(("pass", f"heaviest phase {edge_pct(ph_kva[worst] / share * 100)}% of its winding"))
        else:
            cname = f"{fmt(total)} kVA of load on {article(fmt(kva))} kVA transformer"
            pcent = total / kva * 100
            if total > kva + 1e-9:
                r.check(cname, False, f"{edge_pct(pcent)}% of nameplate. Over nameplate. Go bigger.")
                pics.append(("fail", f"{fmt(total)} kVA load over {fmt(kva)} kVA"))
            elif ph == 1 or total <= share + 1e-9:
                r.check(cname, True, f"{edge_pct(pcent)}% loaded." + (f" Even all on one phase it fits that phase's "
                                                                 f"{fmt(share)} kVA." if ph == 3 else ""))
                pics.append(("pass", f"load {edge_pct(pcent)}% of nameplate"))
            else:
                r.check(cname, True, f"MARGINAL. Give the load on each phase off the panel schedule. Balanced it "
                        f"is {edge_pct(pcent)}% loaded, but each phase carries only {fmt(share)} kVA, and more than that "
                        "on one phase overloads its winding.")
                pics.append(("marginal", f"load {edge_pct(pcent)}% balanced, give each phase"))

    # ---- warnings
    if any(w and w[0] > 1 for w in (sec, p1_wire, p2_wire)):
        r.warn("Parallel sets: each set goes in its own raceway with its own full set of phases and neutral. Every "
               "conductor in the group has to be the same material, size, length, and insulation, and terminate the "
               "same way (believed to match 310.10(H)). Each raceway gets its own bond or ground wire.")
    r.warn("The secondary is a new source, a separately derived system. It needs its own system bonding jumper "
           "and its own grounding electrode conductor. This calculator does not size the grounding electrode "
           "conductor.")
    if given or sec:
        bond_size, bond_sets = (given, gsets) if given else (sec[1], sec[0])
        bond_basis = "the supplied secondary" if given else "a comparison size only"
        r.warn("The bond wire run with the secondary conductors, from the transformer to its first disconnect, is the "
               "supply-side bonding jumper. It is sized from the secondary conductors, not from the breaker, and it "
               "comes out bigger than the ground by breaker size (believed to match 250.30(A)(2) and Table "
               "250.102(C)(1)). Do not use the ground by breaker size here. Run grounding with bonding_for "
               f"\"transformer secondary\", secondary_conductor_size \"{bond_size}\", secondary_sets {bond_sets}, "
               f"secondary_material \"{material}\", and the jumper material. This uses {bond_basis}. If the sets are in more than one "
               "raceway, give the number of raceways too.")
    else:
        r.warn("The bond wire run with the secondary conductors is the supply-side bonding jumper, sized from the "
               "secondary conductors, not from the breaker (believed to match 250.30(A)(2) and Table 250.102(C)(1)). "
               "Run grounding with bonding_for \"transformer secondary\" once the secondary wire is picked.")
    r.warn("Secondary conductor length is NOT checked here. The 10 foot and 25 foot conditions for secondary "
           "conductors that land on a device away from the transformer (believed to match 240.21(C)) still apply. "
           "This sizes the wire to the device, not the length.")
    r.warn("Every wire here is in the ampacity table at 30 C with no more than three current-carrying wires in the "
           "raceway. A hot room, a roof, or more wires in the pipe lowers what it carries. Run wire-derating for "
           "those; this calculator does not count them.")
    if gs is None and s_dev:
        r.warn(f"The {s_dev} A secondary device is the most the table allows, not the one you must use. A smaller "
               "secondary device that still carries the load takes smaller wire. Give secondary_device_amps and "
               "I will check the wire against it.")
    r.warn("Way 1 protects the transformer only. A 3-phase 4-wire secondary still needs a device where its wire lands.")
    r.warn("Inrush can trip a primary breaker sized at 125%. That is why Way 2 allows up to 250% on the primary.")
    r.warn("Neutral size, voltage drop, and harmonics on the secondary are separate checks. Lots of computers or "
           "drives on it? Run power-factor-harmonics for the K-factor.")

    cmp_secondary = False
    if given is not None and sec:
        # The user's secondary wire is the one judged. The computed wire is a comparison, judged as a recommendation only
        # when the user's falls short and the answer tells the user to pull the computed one.
        if dev_w and ok_h:
            cmp_secondary = True
        else:
            local_codes.uses(size=sec[1], material=material, volts=vs, use="feeder", offer=True,
                             where="the secondary wire to pull", answer_key="secondary wire", circuit="power")

    # ---- the answer
    if p1_dev:
        p1_txt = _dev_txt(p1_dev, p1_lab) + ("" if p1_up else f", no rounding up past {p1_max:.1f} A")
    else:
        p1_txt = f"no standard breaker at or under {p1_max:.1f} A; use a fuse at or under it"
    r.answer = {
        "full-load amps": f"{ip:.1f} A primary, {is_:.1f} A secondary",
        "primary only (Way 1)": p1_txt,
        "primary with secondary (Way 2)": (f"{_dev_txt(p2_dev, p2_lab)} max primary, {_dev_txt(s_dev, s_lab)} max "
                                           "secondary" if p2_dev and s_dev else "see worksheet"),
        "secondary wire": (f"{_wire(sec[0], sec[1], mat_name)} at {s_col} ({fmt(sec[2])} A"
                           + (" total)" if sec[0] > 1 else ")")) if sec else "see worksheet",
    }
    if sec:
        r.answer["secondary wire is for"] = (f"your {fmt(gs)} A secondary device" if gs is not None else
                                             f"the {s_dev} A secondary device, the most allowed. A smaller one "
                                             "takes smaller wire")
    if p1_wire or p2_wire:
        r.answer["primary wire"] = ", ".join(
            x for x in ((f"{_wire(p1_wire[0], p1_wire[1], mat_name)} on Way 1" if p1_wire else ""),
                        (f"{_wire(p2_wire[0], p2_wire[1], mat_name)} on Way 2" if p2_wire else "")) if x)
    if next_kva:
        r.answer["next standard transformer"] = f"{fmt(next_kva)} kVA"
    if cmp_secondary and (str(given), gsets) != (str(sec[1]), sec[0]):
        local_codes.table_value(r, "secondary wire", "the smallest secondary wire for the device",
                                f"the {_short(gsets, given, mat_name)} you gave is the wire checked")
    fails = [c.name for c in r.checks if c.state == "fail"]
    margs = [c for c in r.checks if c.state == "marginal"]
    if fails:
        r.answer["FAIL"] = "; ".join(fails)
    if margs:
        qs = []
        for c in margs:
            for sent in c.detail[len("MARGINAL. "):].split(". "):
                if sent.startswith(("Say ", "Give ")):
                    qs.append(sent.rstrip(".") + ".")
        r.answer["MARGINAL"] = "; ".join(c.name for c in margs) + ". " + " ".join(dict.fromkeys(qs))
    nc = ["Wire is checked at 30 C with no more than three current-carrying wires in a raceway; heat and bundling "
          "are not counted, run wire-derating for those."]
    if not has_load:
        nc.append("Continuous loading is not counted without a load; give the load and whether it runs three hours "
                  "or more.")
    if ph == 1 and round(vs) == 240:
        nc.append("On a 120/240 V secondary each 120 V half carries half the kVA; that split is not checked.")
    nc.append("Secondary conductor length, the 10 foot and 25 foot rules, is not checked.")
    r.answer["not checked"] = " ".join(nc)
    if tables.active_edition() == 2017:
        # A note, not a "not checked" item: an answer line that differs only by edition would read as a difference
        # on a job worked on both editions (core._stricter_of_both).
        r.warn("Standard breaker sizes are the 2017 list, with no 10 A breaker (NEC 2017 tables).")
    if chicago.on():
        # Chicago 14E-4-450: 450.14 as amended. 450.3 is adopted unchanged, so no number here moves.
        r.use_table("chicago_added_requirements")
        need_ = chicago.requirement("transformer")
        r.answer["Chicago primary disconnect"] = need_ + ". Not checked here."
        r.warn("City of Chicago: " + need_ + ". This calculator does not see the disconnect, so it is not checked. "
               "The protection percents (450.3) are Chicago's too, unchanged.")
        r.warn("City of Chicago: Chicago revises the grounding electrode conductor table, Table 250.66, adding the "
               "conduit size for each conductor, and every grounding electrode conductor runs in rigid, IMC or EMT "
               "(250.64(B) as amended). This calculator does not size that conductor.")

    r.figure_svg = _figure(kva, vp, vs, ph, ip, is_, p1_pct, p1_max, p1_dev, p2_max, p2_dev, s_pct, s_max, s_dev,
                           sec, mat_name, s_col, p1_wire, p2_wire, pics, gs, dev_w)
    return r


def _rows(pics, width=844):
    """Pack the FAIL and MARGINAL items (or the passes, when nothing failed) into at most two tag rows.
    Returns (font size, [(state, text)])."""
    fails = [t for s, t in pics if s == "fail"]
    margs = [t for s, t in pics if s == "marginal"]
    passes = [t for s, t in pics if s == "pass"]
    groups = [("fail", fails), ("marginal", margs)] if (fails or margs) else [("pass", passes)]
    groups = [(s, items) for s, items in groups if items]
    word = {"fail": "FAIL  ", "marginal": "MARGINAL  ", "pass": "PASS  "}
    for size in (13, 12, 11, 10, 9):
        per = int((width - 16) / (size * 0.56))
        rows = []
        for state, items in groups:
            line = ""
            for t in items:
                cand = (line + "; " + t) if line else t
                if len(word[state] + cand) > per and line:
                    rows.append((state, word[state] + line))
                    line = t
                else:
                    line = cand
            rows.append((state, word[state] + line))
        if len(rows) <= 2 and all(len(t) <= per for _, t in rows):
            return size, rows
    if len(rows) > 2:   # never drop one: the rest ride on the second row, small
        rows = [rows[0], (rows[1][0], "; ".join(t for _, t in rows[1:]))]
    return 9, rows


def _figure(kva, vp, vs, ph, ip, is_, p1_pct, p1_max, p1_dev, p2_max, p2_dev, s_pct, s_max, s_dev,
            sec, mat, s_col, p1_wire, p2_wire, pics, gs, dev_w) -> str:
    c = svg.Canvas(900, 560, "Transformer protection",
                   f"{fmt(kva)} kVA, {fmt(vp)} V to {fmt(vs)} V, {'three' if ph == 3 else 'single'}-phase")
    y = 230
    # one-line: source, primary device, transformer, secondary device, load
    c.line(40, y, 210, y, svg.INK, 2)
    c.rect(210, y - 16, 40, 32, svg.WHITE, svg.INK, 2, rx=3)
    c.line(250, y, 371, y, svg.INK, 2)
    c.circle(415, y, 44, svg.ACCENT_TINT, svg.ACCENT, 2.5)
    c.circle(485, y, 44, svg.ACCENT_TINT, svg.ACCENT, 2.5, 0.85)
    c.circle(415, y, 44, "none", svg.ACCENT, 2.5)
    c.line(529, y, 640, y, svg.INK, 2)
    c.rect(640, y - 16, 40, 32, svg.WHITE, svg.INK, 2, rx=3)
    c.arrow(680, y, 860, y, svg.INK, 2, 10)
    c.text(40, y - 12, "source", 11, svg.MUTED)
    c.text(860, y - 12, "to load", 11, svg.MUTED, "end")
    c.text(230, y - 24, "primary device", 11, svg.SECONDARY, "middle")
    c.text(660, y - 24, "secondary device", 11, svg.SECONDARY, "middle")
    c.tag(450, 166, f"{fmt(kva)} kVA")
    c.text(450, 296, f"{fmt(vp)} V to {fmt(vs)} V", 13, svg.SECONDARY, "middle", "600")

    # left: primary
    c.text(40, 108, f"PRIMARY  {fmt(vp)} V", 15, svg.INK, "start", "700")
    c.tag(40, 140, f"Full load {ip:.1f} A", anchor="start")
    lx = 40
    c.text(lx, 326, "Way 1: primary device only", 13.5, svg.INK, "start", "700")
    c.text(lx, 348, f"{p1_pct}% of {ip:.1f} A = {p1_max:.1f} A", 13, svg.SECONDARY)
    c.text(lx, 370, (f"Device {p1_dev} A" if p1_dev else "Under 15 A: use a fuse")
           + (f"   Wire {_short(p1_wire[0], p1_wire[1], mat)}" if p1_wire else ""), 13, svg.INK, "start", "600")
    c.text(lx, 400, "Way 2: with a secondary device", 13.5, svg.INK, "start", "700")
    c.text(lx, 422, f"250% of {ip:.1f} A = {p2_max:.1f} A, round down", 13, svg.SECONDARY)
    c.text(lx, 444, (f"Device {p2_dev} A max" if p2_dev else "Under 15 A: use a fuse")
           + (f"   Wire {_short(p2_wire[0], p2_wire[1], mat)}" if p2_wire else ""), 13, svg.INK, "start", "600")

    # right: secondary
    rx = 560
    c.text(rx, 108, f"SECONDARY  {fmt(vs)} V", 15, svg.INK, "start", "700")
    c.tag(rx, 140, f"Full load {is_:.1f} A", anchor="start")
    c.text(rx, 326, "Secondary device (Way 2)", 13.5, svg.INK, "start", "700")
    c.text(rx, 348, f"{s_pct}% of {is_:.1f} A = {s_max:.1f} A", 13, svg.SECONDARY)
    c.text(rx, 370, (f"Yours {fmt(gs)} A, most {s_dev} A" if gs is not None else
                     f"Device {s_dev} A at most" if s_dev else "Under 15 A: use a fuse"), 13, svg.INK, "start", "600")
    c.text(rx, 400, "Secondary wire", 13.5, svg.INK, "start", "700")
    c.text(rx, 422, f"Must carry {fmt(dev_w)} A. No next size up." if dev_w else "Size to the fuse.", 13,
           svg.SECONDARY)
    if sec:
        c.text(rx, 444, (f"{_sz(sec[1])} {mat} at {s_col} carries {fmt(sec[2])} A" if sec[0] == 1 else
                         f"{_short(sec[0], sec[1], mat)}, {s_col}, {fmt(sec[2])} A total"), 13, svg.INK, "start", "600")

    # every FAIL and MARGINAL the worksheet has; green only when every check passed
    if pics:
        size, rows = _rows(pics)
        for i, (state, text) in enumerate(rows):
            vy = 474 + i * 30
            if state == "marginal":
                c.tag(28, vy, text, svg.BG, svg.SECONDARY, svg.INK, size, anchor="start")
            elif state == "fail":
                c.tag(28, vy, text, svg.RISK_TINT, svg.RISK, svg.RISK, size, anchor="start")
            else:
                c.tag(28, vy, text, svg.OK_TINT, svg.OK, svg.OK, size, anchor="start")
    c.caption("One-line of both protection schemes. Not the neutral, the bond, tap length, heat, or bundling.")
    return c.render()
