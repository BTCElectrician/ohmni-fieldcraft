"""Voltage drop on a feeder or branch circuit, the smallest wire that meets the target, and whether the wire
carries the amps.

The drop is worked exactly, as phasors, not by the book's short method:
  Vs is the source volts on the circuit being worked: line to neutral on three-phase, the two-wire volts on
  single-phase, and 120 on each leg of a 120/240 three-wire run.
  IR and IX are the current times the R and X in the path (out and back on single-phase).
  A 120/240 three-wire run is solved as phasors: each leg's current at its own power factor, the neutral carrying
  their phasor sum, iterated until the load volts settle; the worse leg sets the drop.
  a = IR x PF + IX x sin, b = IX x PF - IR x sin, volts at the load = square root of (Vs squared - b squared) - a.
  Drop = Vs - volts at the load, times 1.732 on three-phase to give it line to line.
The book's short method, VD = k x I x L / 1000 x Zeff / sets with Zeff = R x PF + X x sin (Chapter 9 Table 9
Note 2), stays on the worksheet as a hand check.

With no power factor given the drop is a range over lagging power factors from 0.20 to 1. A clean pass is earned
at the worst end, a failure has to fail at the best end, and between them it is MARGINAL and asks for the power
factor.
"""
from __future__ import annotations

import cmath
import math
import re

from . import chicago, methods, svg, tables
from . import local_codes
from .calc_continuous_load import TERMINAL_RULE, UF_USES, chicago_uf_use, term_col, terminal_marking
from .calc_power import power_factor_input
from .core import edge_pct, SQRT3, Result, fmt, line_to_line, need, phase_of, register, yes_no, article

EXAMPLE = {
    "system": "3ph",
    "volts": 480,
    "amps": 200,
    "power_factor": 0.85,
    "length_ft": 250,
    "material": "cu",
    "size": "3/0",
    "conduit": "steel",
    "sets": 1,
    "target_percent": 3,
}

TALK = [
    "Single-phase or three-phase, and what voltage in volts? On three-phase that is line to line: 208 or 480, "
    "never 120 or 277.",
    "On a single-phase 240 V run: is the load 240 V only, or are there 120 V loads on a neutral? If there are, "
    "it is a 120/240 three-wire run: give me the amps on each leg, the neutral size, and each leg's power factor "
    "if you have it.",
    "How many amps on it? The real load, not the breaker.",
    "How far, one way, in feet? Source to load. Measure the route, not the plan straight line. If you only have "
    "the out-and-back total, give me that and I take it as the round trip.",
    "Copper or aluminum, what size, and how many parallel sets?",
    "Steel pipe, PVC, or aluminum conduit? MC, NM-B (Romex), UF, cable tray, or direct burial is fine too. In "
    "aluminum conduit, read R for your wire off the aluminum conduit column of Chapter 9 Table 9 if you have the "
    "book.",
    "Do you know the power factor, as a decimal like 0.85? A heater or incandescent load is 1. If not, I work the "
    "whole range from 0.20 to 1 and say so.",
    "What drop are you holding to, in percent? If you don't say, I use 3 percent.",
    "On 100 amps and under: are the breaker and the gear marked 75 C? If you don't know, read the lugs.",
]

PF_LOW = 0.20   # everything the calculator takes as a power factor (coordinator ruling, second read)
_PF_GRID = [round(PF_LOW + i * 0.005, 3) for i in range(161)]   # 0.200 through 1.000, lagging


# ---------- small helpers ----------

_SPLIT_WORDS = ("120/240", "240/120", "splitphase", "edison")
_SPLIT_EXACT = ("1ph3w", "1ph3wire", "1phase3wire", "singlephase3wire", "singlephasethreewire",
                "3wiresinglephase", "threewiresinglephase", "1phasethreewire")


_VD_LABELS = {"MC": "MC cable", "AC": "AC cable", "TC": "tray cable", "TRAY": "cable tray", "FMC": "flexible conduit",
              "LFMC": "liquidtight flex", "FMT": "flexible metallic tubing", "NMX": "nonmetallic extensions",
              "BURIAL": "direct burial", "AIR": "free air", "OVERHEAD": "free air"}


def conduit_said(inputs, key="conduit"):
    """(kind, what the user said it is). kind is steel, pvc, alconduit (aluminum conduit), nm (NM or UF cable), or
    other (a cable method with no column of its own, run in the steel column). The word is read by the pack's one
    reader, methods.resolve, and the column is picked here from the kind it returns."""
    raw = need(inputs, key, str).strip()
    m = methods.resolve(raw, key)
    if m.kind in methods.METAL_RIGID:
        return "steel", None
    if m.kind in methods.NONMETALLIC_RACEWAY:
        return "pvc", None
    if m.kind == "ALCONDUIT":
        return "alconduit", "aluminum conduit"
    if m.kind in ("NM", "UF"):
        return "nm", "NM or UF cable"
    if m.kind == "SE":
        raise ValueError(f"Input '{key}' is {raw!r}. Ask the user what kind of cable: MC, AC, NM-B (Romex), UF, "
                         "tray cable, or wire in a pipe. NM and UF are held to the 60 C column, so it matters.")
    if m.kind == "RACEWAY":
        raise ValueError(f"Input '{key}' is {raw!r}, and I do not know what raceway that is. Ask the user: steel pipe "
                         "(EMT, rigid, IMC), PVC, aluminum conduit, or a cable method like MC, NM-B, UF, cable tray, "
                         "or direct burial.")
    return "other", _VD_LABELS.get(m.kind, m.label)


def conduit(inputs, key="conduit") -> str:
    """The impedance column: pvc for PVC, steel for everything else."""
    return "pvc" if conduit_said(inputs, key)[0] == "pvc" else "steel"


def size(inputs, key="size") -> str:
    s = need(inputs, key, str).strip().upper().replace("KCMIL", "").replace("MCM", "").replace("AWG", "")
    s = s.replace("#", "").strip()
    if s in ("0", "1-0"):
        s = "1/0"
    if s in ("00", "2-0"):
        s = "2/0"
    if s in ("000", "3-0"):
        s = "3/0"
    if s in ("0000", "4-0"):
        s = "4/0"
    if s not in tables.SIZES:
        raise ValueError(f"Input '{key}' should be a wire size like 12, 3/0, or 500, got {inputs.get(key)!r}.")
    return s


def size_name(s: str) -> str:
    """How a wire size is said: #12, 3/0, 500 kcmil."""
    if s in tables.KCMIL_SIZES:
        return f"{s} kcmil"
    if "/" in s:
        return s
    return f"#{s}"


def size_short(s: str) -> str:
    return s if (s in tables.KCMIL_SIZES or "/" in s) else f"#{s}"


def mat_name(m: str) -> str:
    return "Cu" if m == "cu" else "Al"


def impedance(r: Result, m: str, s: str, cond: str):
    """R and X per 1000 ft from the table, recorded as used."""
    r.use_table("impedance_" + m)
    return tables.impedance(m, s, cond)


def run_label(length, sets, m, s, cond) -> str:
    """Short feeder description for a picture: '150 ft, 2x500 Cu, steel'."""
    wire = f"{sets}x{size_short(s)}" if sets > 1 else size_short(s)
    return f"{fmt(length)} ft, {wire} {mat_name(m)}, {'PVC' if cond == 'pvc' else 'steel'}"


def zeff_of(R, X, pf):
    """(Zeff, the power factor used) for the book's short method. No power factor: the worst one for this wire."""
    if pf is None:
        z = math.sqrt(R * R + X * X)
        return z, R / z
    return R * pf + X * math.sqrt(max(0.0, 1.0 - pf * pf)), pf


def _num(inputs, key, kind=float, default=None, hint="", **rng):
    """need() with a range, and a plain word on the slip an electrician is likely to make."""
    try:
        return need(inputs, key, kind, default, **rng)
    except ValueError as exc:
        if hint and not str(exc).startswith("Missing input"):
            raise ValueError(f"{exc} {hint}")
        raise


def _system(inputs):
    """(phase, split). split is True for a 120/240 single-phase three-wire run."""
    raw = need(inputs, "system", str)
    k = str(raw).strip().lower()
    for ch in " -_.":
        k = k.replace(ch, "")
    k = k.replace("volts", "").replace("v", "")
    if any(w in k for w in _SPLIT_WORDS) or k in _SPLIT_EXACT:
        return 1, True
    return phase_of(raw, "system"), False


def _length(inputs):
    """(one-way feet, round trip given or None). The user can give the one-way length or the out-and-back total, never
    halved in anybody's head. Any length over zero is a real run."""
    one_given = inputs.get("length_ft") not in (None, "")
    rt_given = inputs.get("length_round_trip_ft") not in (None, "")
    if not one_given and not rt_given:
        raise ValueError("Missing input: length_ft. Ask the user for the one-way length in feet, source to load. "
                         "If the user only has the out-and-back total, pass it as length_round_trip_ft. Do not guess.")
    one = rt = None
    if one_given:
        one = _num(inputs, "length_ft", positive=True, maximum=5000,
                   hint="Length is one way in feet, source to load. If the user gave the out-and-back total, pass it as "
                        "length_round_trip_ft. If the user gave inches, pass it with the unit, like 102 in.")
    if rt_given:
        rt = _num(inputs, "length_round_trip_ft", positive=True, maximum=10000,
                  hint="This is the out-and-back total in feet. If the user gave inches, pass it with the unit, like "
                       "300 in.")
    if one is not None and rt is not None and abs(rt - 2 * one) > 0.01 * rt:
        raise ValueError(f"Inputs 'length_ft' ({fmt(one)}) and 'length_round_trip_ft' ({fmt(rt)}) do not agree: the "
                         "round trip should be twice the one way. Ask the user which one is right and give only "
                         "that one.")
    if one is None:
        one = rt / 2.0
    return one, rt


def _phasor_drop(vs, ir, ix, pf):
    """Exact drop on one circuit. vs: source volts; ir, ix: current x R and current x X in the path, in volts."""
    sin = math.sqrt(max(0.0, 1.0 - pf * pf))
    a = ir * pf + ix * sin
    b = ix * pf - ir * sin
    inside = vs * vs - b * b
    if inside <= 0:
        return vs
    vr = math.sqrt(inside) - a
    return vs if vr <= 0 else vs - vr


def _drop(mode, volts, heavy, light, length, sets, rx, rxn, pf):
    """(drop in volts, the volts it counts against). mode is 3, 1, or 'split'."""
    f = length / 1000.0 / sets
    R, X = rx
    if mode == 3:
        return _phasor_drop(volts / SQRT3, heavy * R * f, heavy * X * f, pf) * SQRT3, volts
    if mode == 1:
        return _phasor_drop(volts, heavy * 2 * R * f, heavy * 2 * X * f, pf), volts
    d = _split_drop(volts, heavy, light, length, sets, rx, rxn, pf[0], pf[1])
    return d[0], volts / 2.0


class _UnsettledDrop(ValueError):
    """The split-leg iteration did not produce a usable solution."""


def _split_drop(volts, la, lb, length, sets, rx, rxn, pa, pb):
    """120/240 three-wire, exact: (drop on the worse leg, neutral amps). Each leg's current lags its own load
    voltage by its own power factor angle. The neutral carries the phasor sum of the leg currents. Load volts, leg
    to neutral = source volts - I leg x Z - I neutral x Z neutral, iterated until it settles."""
    f = length / 1000.0 / sets
    z, zn = complex(rx[0], rx[1]) * f, complex(rxn[0], rxn[1]) * f
    vs = volts / 2.0
    if la == 0 or lb == 0:
        current, pf = (la, pa) if la else (lb, pb)
        return _phasor_drop(vs, current * (z + zn).real, current * (z + zn).imag, pf), current
    vas, vbs = complex(vs, 0.0), complex(-vs, 0.0)
    va, vb = vas, vbs
    i_n = 0j
    for _ in range(200):
        ia = cmath.rect(la, cmath.phase(va) - math.acos(pa))
        ib = cmath.rect(lb, cmath.phase(vb) - math.acos(pb))
        i_n = ia + ib
        va2, vb2 = vas - ia * z - i_n * zn, vbs - ib * z - i_n * zn
        if abs(va2) < 0.05 * vs or abs(vb2) < 0.05 * vs:
            return vs, abs(i_n)   # the wire is far too small to work; it has lost the whole voltage
        settled = abs(va2 - va) + abs(vb2 - vb) < 1e-10
        va, vb = va2, vb2
        if settled:
            break
    else:
        raise _UnsettledDrop("The split-leg voltage solution did not converge. Check the run and loads.")
    return min(vs, max(vs - abs(va), vs - abs(vb))), abs(i_n)


_ANG_TOP = math.acos(PF_LOW)


def _split_span(volts, la, lb, length, sets, rx, rxn, pfs):
    """Over each leg's power factor (given, or 0.20 to 1 each on its own): least and most drop, each with its
    (leg A PF, leg B PF), and the least and most neutral amps. A grid in angle, then two finer grids around each
    end."""
    def free(p, amps):
        return p is None and amps > 0

    def axis(p, amps, center=None, half=None, step=None):
        if not free(p, amps):
            return [p if p else 1.0]
        if center is None:
            return [math.cos(i * _ANG_TOP / 20) for i in range(21)]
        lo, hi = max(0.0, center - half), min(_ANG_TOP, center + half)
        n = int(round((hi - lo) / step))
        return [math.cos(lo + i * (hi - lo) / max(n, 1)) for i in range(n + 1)]

    cache = {}

    def at(a, b):
        k = (round(a, 9), round(b, 9))
        if k not in cache:
            cache[k] = _split_drop(volts, la, lb, length, sets, rx, rxn, a, b)
        return cache[k]

    def best(which, better):
        pts = [(a, b) for a in axis(pfs[0], la) for b in axis(pfs[1], lb)]
        pick = pts[0]
        for half, step in ((None, None), (_ANG_TOP / 20, 0.01), (0.01, 0.001)):
            if half is not None:
                ca, cb = math.acos(min(1.0, pick[0])), math.acos(min(1.0, pick[1]))
                pts = [(a, b) for a in axis(pfs[0], la, ca, half, step) for b in axis(pfs[1], lb, cb, half, step)]
            for q in pts:
                if better(at(*q)[which], at(*pick)[which]):
                    pick = q
        return at(*pick)[which], (min(1.0, pick[0]), min(1.0, pick[1]))

    lt, gt = (lambda x, y: x < y), (lambda x, y: x > y)
    lo, hi = best(0, lt), best(0, gt)
    return lo, hi, (best(1, lt)[0], best(1, gt)[0])


def _span(mode, volts, heavy, light, length, sets, rx, rxn, pf):
    """((least drop, its PF), (most drop, its PF)) over the power factor given, or over 0.20 to 1 lagging. The grid
    finds the neighborhood and a ternary search between the grid points on each side finds the true end: on small
    wire the worst power factor sits between 0.995 and 1, between two grid points."""
    if mode == "split":
        lo, hi, _n = _split_span(volts, heavy, light, length, sets, rx, rxn, pf)
        return lo, hi

    def at(p):
        return _drop(mode, volts, heavy, light, length, sets, rx, rxn, p)[0]
    if pf:
        d = at(pf)
        return (d, pf), (d, pf)
    vals = [at(p) for p in _PF_GRID]
    out = []
    for pick, better in ((min, lambda x, y: x < y), (max, lambda x, y: x > y)):
        i = vals.index(pick(vals))
        lo, hi = _PF_GRID[max(0, i - 1)], _PF_GRID[min(len(_PF_GRID) - 1, i + 1)]
        for _ in range(60):
            m1, m2 = lo + (hi - lo) / 3.0, hi - (hi - lo) / 3.0
            if better(at(m1), at(m2)):
                hi = m2
            else:
                lo = m1
        p = (lo + hi) / 2.0
        best = (vals[i], _PF_GRID[i])
        out.append((at(p), p) if better(at(p), vals[i]) else best)
    return out[0], out[1]


def _columns(m, s, kind, typed_r=None):
    """(R, X) that gives the least drop this wire could have, and the most (None when nothing in this pack bounds
    it: aluminum conduit without its R from the book)."""
    rp, xp = tables.impedance(m, s, "pvc")
    if kind == "pvc":
        return (rp, xp), (rp, xp)
    if kind == "alconduit":
        # Aluminum conduit reads the PVC reactance in Table 9. Its resistance is at least the PVC figure and on big
        # wire runs over steel's, and that column is not in this pack.
        if typed_r is None:
            return (rp, xp), None
        rr = max(typed_r, rp)
        return (rr, xp), (rr, xp)
    return tables.impedance(m, s, "steel"), tables.impedance(m, s, "steel")


def _sizes_from(m, floor):
    start = tables.size_index(floor) if floor else 0
    return [s for s in tables.SIZES[start:] if s in tables.TABLES["impedance_" + m]["values"]]


def _smallest(m, kind, mode, volts, heavy, light, length, pf, sets, target, floor=None, neutral_column=None):
    """Smallest size whose worst drop holds the target. Aluminum conduit reads the steel column here, and the line
    says so. A 120/240 three-wire run takes a full-size neutral here."""
    look = "steel" if kind in ("alconduit", "other", "nm", "steel") else "pvc"
    for s in _sizes_from(m, floor):
        rx = tables.impedance(m, s, look)
        try:
            if mode == "split" and neutral_column:
                _, (vd, _p), (_, peak) = _split_span(volts, heavy, light, length, sets, rx, rx, pf)
                if tables.ampacity(m, s, neutral_column(s)) * sets < peak - 1e-9:
                    continue
            else:
                _, (vd, _p) = _span(mode, volts, heavy, light, length, sets, rx, rx, pf)
        except _UnsettledDrop:
            continue
        base = volts / 2.0 if mode == "split" else volts
        if vd / base * 100.0 <= target + 1e-9:
            return s, vd, base
    return None, None, None


def _smallest_for_amps(m, amps, sets, col, floor=None, col_of=None):
    """First size that carries the amps in the column, and is not over its small-conductor limit (240.4(D)).
    With col_of, each size is read in its own terminal column (#1 and smaller 60 C on any circuit unless marked)."""
    t = tables.TABLES["ampacity_" + m]
    start = tables.size_index(floor) if floor else 0
    for s in tables.SIZES[start:]:
        ci = t["columns"].index(col_of(s) if col_of else col)
        lim = tables.small_limit(m, s) if sets == 1 else None
        if lim is not None and amps > lim + 1e-9:
            continue
        if s in t["values"] and t["values"][s][ci] * sets >= amps - 1e-9:
            return s
    return None


def _pf_word(p):
    if isinstance(p, tuple):
        return f"leg A at {_pf_word(p[0])}, leg B at {_pf_word(p[1])}"
    return "unity" if p >= 0.9995 else f"power factor {p:.2f}"


def _pf_short(p):
    if isinstance(p, tuple):
        return f"leg A {p[0]:.3f}, leg B {p[1]:.3f}"
    return f"{p:.3f}"


def _split_volts(inputs):
    v = inputs.get("volts")
    if isinstance(v, str) and any(w in v.replace(" ", "") for w in ("120/240", "240/120")):
        return 240.0
    volts = _num(inputs, "volts", minimum=12, maximum=1000)
    if not 220 <= volts <= 250:
        raise ValueError(f"Input 'volts' is {fmt(volts)} on a 120/240 three-wire run. Give 240, the volts between "
                         "the two legs. A 208 V two-leg run off a wye with a neutral carries neutral current that "
                         "is not the difference of the legs, and this calculator does not work it.")
    return volts


def _al_r(inputs, key, kind, m, s):
    """R from the aluminum conduit column, as the user read it. Only on aluminum conduit."""
    if inputs.get(key) in (None, ""):
        return None
    v = _num(inputs, key, positive=True, maximum=5)
    if kind != "alconduit":
        raise ValueError(f"Input '{key}' is only for a run in aluminum conduit. Take it out, or set the conduit to "
                         "aluminum conduit if that is what it is.")
    rs = tables.impedance(m, s, "steel")[0]
    if v > 1.5 * rs + 1e-9:
        raise ValueError(f"Input '{key}' is {fmt(v)} ohms per 1000 ft. In Table 9 the aluminum conduit column runs "
                         f"close to the steel column, and steel is {rs} for {size_name(s)} {mat_name(m)}. Read it "
                         "back: check the row, the copper or aluminum half, and the decimal point.")
    return v


_NM_USES = {"temporary": "temporary wiring (590.4(B) and (C))", "temporary wiring": "temporary wiring (590.4(B) and (C))",
            "temp": "temporary wiring (590.4(B) and (C))",
            "knob and tube extension": "a limited extension to a knob-and-tube circuit in an existing dwelling unit",
            "knob and tube": "a limited extension to a knob-and-tube circuit in an existing dwelling unit",
            "knob-and-tube": "a limited extension to a knob-and-tube circuit in an existing dwelling unit",
            "knob-and-tube extension": "a limited extension to a knob-and-tube circuit in an existing dwelling unit",
            "k&t": "a limited extension to a knob-and-tube circuit in an existing dwelling unit"}
_NM_OTHER = ("no", "none", "neither", "permanent", "other", "new work", "general")


_CHICAGO_NAMES = {"LFNC": "liquidtight flexible nonmetallic conduit", "RTRC": "fiberglass conduit (RTRC)",
                  "ENT": "electrical nonmetallic tubing", "SNR": "surface nonmetallic raceway",
                  "NMW": "nonmetallic wireway", "NMX": "nonmetallic extension", "TRAY": "cable tray"}


def _chicago_method(inputs, r, raw):
    """Chicago's word on the wiring method: (state, check detail or None, answer text or None). State is pass,
    fail, marginal, limited, or None when Chicago says nothing about it."""
    kind, status, said = chicago.method(raw)
    if kind is None:
        return None, None, None
    r.use_table("chicago_wiring_methods")
    if kind == "NM":
        if re.search(r"\bnms\b", str(raw).lower()):
            raise ValueError("Chicago does not allow Type NMS cable at all (334.12(B) as amended by Chicago). Ask the "
                             "user what the run will be wired in.")
        v = inputs.get("chicago_nm_use")
        word = None if v in (None, "") else re.sub(r"\s+", " ", str(v).strip().lower())
        if word is not None and word not in _NM_USES and word not in _NM_OTHER:
            raise ValueError(f"Input 'chicago_nm_use' is {v!r}. Give \"temporary\" or \"knob and tube extension\", the "
                             "only two uses Chicago permits for NM, or \"no\" if it is neither. Ask the user.")
        if word in _NM_USES:
            return "pass", (f"NM cable used for {_NM_USES[word]}, one of the two uses Chicago permits (334.10 as "
                            "amended by Chicago)."), None
        return "fail", ("Chicago does not allow NM, NM-B or NMC cable except for temporary wiring (590.4(B) and (C)) "
                        "and limited extensions to knob-and-tube circuits in existing dwelling units in buildings of "
                        "three stories or less (334.10 and 334.12 as amended by Chicago). If it is one of those, "
                        "give chicago_nm_use as temporary or knob and tube extension. Otherwise run it in a raceway "
                        "Chicago allows."), None
    if kind == "UF":
        v = inputs.get("chicago_uf_use")
        use = None if v in (None, "") else chicago_uf_use(v)
        if use is None:
            return "marginal", ("Which of the four uses Chicago permits for UF is this: underground or direct "
                                "buried, single conductor installed with the rest of its circuit (300.3), solar PV "
                                "(690.31), or the leads of heating cable (424.43)? Chicago does not allow UF for "
                                "ordinary wiring inside a building (340.10 as amended by Chicago). Give "
                                "chicago_uf_use as underground, single conductor, pv, heating cable leads, or "
                                "other."), None
        if use != "other":
            return "pass", (f"UF used {UF_USES[use]}, one of the four uses Chicago permits (340.10 as amended by "
                            "Chicago)."), None
        return "fail", ("Chicago allows UF only underground or direct buried, as single conductor with its circuit, "
                        "for solar PV, and as heating cable leads, not for ordinary wiring inside a building (340.10 "
                        "as amended by Chicago). Run it in a raceway Chicago allows."), None
    if status == "not allowed":
        return "fail", f"In Chicago, {kind} is {said}.", None
    if status == "limited":
        return "limited", None, f"{kind} {said}"
    return None, None, None


# ---------- the calculator ----------

@register("voltage-drop", "Voltage drop on a run, volts at the load, the smallest wire that meets the target, and "
          "whether the wire carries the amps.", EXAMPLE, TALK)
def voltage_drop(inputs: dict) -> Result:
    ph, split = _system(inputs)
    said_split = split
    if split:
        volts = _split_volts(inputs)
    else:
        volts = _num(inputs, "volts", minimum=12, maximum=1000,
                     hint="This calculator is for 1000 V and under, line to line on three-phase.")
        if ph == 3:
            volts = line_to_line(volts, 3, "volts")
    nl = inputs.get("neutral_loads")
    if ph == 1 and not said_split and 220 <= volts <= 250:
        if nl in (None, ""):
            raise ValueError("Missing input: neutral_loads. Ask the user: on this 240 V single-phase run, is the "
                             "load 240 V only (no), or are there 120 V loads on a neutral (yes)? With 120 V loads "
                             "the drop on the heavier leg counts against 120, and I need the amps on each leg.")
        split = yes_no(nl, "neutral_loads")
    elif nl not in (None, ""):
        said = yes_no(nl, "neutral_loads")
        if said_split and not said:
            raise ValueError("The system is a 120/240 three-wire run, and neutral_loads says no 120 V loads. Ask "
                             "the user which: a 240 V two-wire load, or 120 V loads on a neutral.")
        if not said_split:
            raise ValueError("Input 'neutral_loads' is only for a 240 V single-phase run. Take it out.")
    mode = "split" if split else ph

    if split:
        if inputs.get("amps") not in (None, ""):
            raise ValueError("On a 120/240 three-wire run give the amps on each leg as leg_a_amps and leg_b_amps, "
                             "not one amps figure. The neutral carries the phasor sum of the legs, and the worse "
                             "leg sets the drop.")
        la = _num(inputs, "leg_a_amps", minimum=0, maximum=10000, hint="Give the amps on that leg, not kVA.")
        lb = _num(inputs, "leg_b_amps", minimum=0, maximum=10000, hint="Give the amps on that leg, not kVA.")
        heavy, light = max(la, lb), min(la, lb)
        if heavy <= 0:
            raise ValueError("Both legs are at zero amps. Ask the user for the load on each leg.")
        amps = heavy
    else:
        amps = _num(inputs, "amps", positive=True, maximum=10000, hint="Give the load in amps, not kVA or watts.")
        heavy, light = amps, amps
    length, round_trip = _length(inputs)
    m = tables.mat(need(inputs, "material", str))
    s = size(inputs)
    ns = size(inputs, "neutral_size") if split else s
    local_codes.uses(material=m, size=s, length_ft=length, volts=volts, use="current", where="this run",
                     answer_key=("carries the amps", "parallel sets"))
    if split and ns != s:
        local_codes.uses(material=m, size=ns, volts=volts, use="current", where="the neutral")
    if chicago.on() and re.search(r"\bnms\b", str(inputs.get("conduit", "")).lower()):
        raise ValueError("Chicago does not allow Type NMS cable at all (334.12(B) as amended by Chicago). Ask the user "
                         "what the run will be wired in.")
    try:
        kind, method = conduit_said(inputs)
    except ValueError:
        # In Chicago a word Chicago names is read by Chicago first, so a method it does not adopt fails its check
        # below. Such a word has no column here: it runs in the steel column, the worse of the two.
        methods.refuse_alternatives(inputs.get("conduit"), "conduit")      # alternatives are never one of them
        ch_kind = chicago.method(inputs.get("conduit"))[0]
        if not ch_kind or ch_kind == "SE":
            raise
        kind, method = "other", _CHICAGO_NAMES.get(ch_kind, str(inputs.get("conduit")).strip())
    said_m = methods.try_method(inputs.get("conduit"))
    local_codes.uses(method=inputs.get("conduit"), resolved=said_m.kind if said_m else None,
                     length_ft=length, volts=volts, where="this run",
                     location="underground" if said_m and (said_m.burial or said_m.kind == "BURIAL") else None)
    typed_r = _al_r(inputs, "aluminum_conduit_r", kind, m, s)
    typed_rn = _al_r(inputs, "aluminum_conduit_r_neutral", kind, m, ns) if split else None
    if split and ns == s and typed_rn is None:
        typed_rn = typed_r
    pf = power_factor_input(inputs)
    if split:
        pa = power_factor_input(inputs, "leg_a_power_factor")
        pb = power_factor_input(inputs, "leg_b_power_factor")
        if pf is not None and (pa is not None or pb is not None):
            raise ValueError("Give power_factor for both legs, or leg_a_power_factor and leg_b_power_factor, not "
                             "both. Ask the user which they have.")
        if pf is not None:
            pa = pb = pf
        if la == 0:
            pa = pb   # a leg with no current has no power factor that matters
        if lb == 0:
            pb = pa
        pf = (pa, pb)
        pf_open = (pa is None and la > 0) or (pb is None and lb > 0)
    else:
        pf_open = pf is None
    ia_, ib_ = (la, lb) if split else (heavy, light)
    sets = _num(inputs, "sets", int, 1, minimum=1, maximum=20)
    target_given = inputs.get("target_percent") not in (None, "")
    target = _num(inputs, "target_percent", float, 3.0, minimum=0.5, maximum=20,
                  hint="Give it in percent: 3 for 3 percent, not 0.03.")
    marked, only60 = terminal_marking(inputs)
    r = Result("voltage-drop", "Voltage drop", inputs, {})
    floor = tables.PARALLEL_MIN_SIZE if sets > 1 else None
    base_name = "120 V" if split else f"{fmt(volts)} V"

    in_chicago = chicago.on()
    chicago_drop_limits = in_chicago and volts <= 600
    upstream = None
    if chicago_drop_limits:
        r.use_table("chicago_voltage_drop")
        cvd = tables.TABLES["chicago_voltage_drop"]["values"]
        c_one, c_total = cvd["branch circuit or feeder, percent"], cvd["feeder and branch circuit together, percent"]
    if (in_chicago or local_codes.drop_limit()) and inputs.get("upstream_drop_percent") not in (None, ""):
        upstream = _num(inputs, "upstream_drop_percent", minimum=0, maximum=20,
                        hint="Give it in percent: 2 for 2 percent, not 0.02.")
    if not target_given and chicago_drop_limits:
        r.warn("No target given, so I held it to 3 percent. In the City of Chicago that is code, not advice: 3 "
               "percent on a branch circuit or a feeder and 5 percent on the two together (210.19(A) and "
               "215.2(A)(1)(b) as amended by Chicago).")
    elif not target_given and in_chicago:
        r.warn("No target given, so this run uses a 3 percent study target. Confirm the project’s target.")
    elif not target_given:
        r.warn("No target given, so I held it to 3 percent on this run. The common recommendation is 3 percent "
               "on a branch or a feeder and 5 percent total (believed to match the informational notes in "
               "210.19(A) and 215.2(A); those are advice, not a requirement; check your book and your spec).")
    elif chicago_drop_limits and target > c_one + 1e-9:
        r.warn(f"Your {fmt(target)} percent target is looser than Chicago's {fmt(c_one)} percent. The run is held to "
               f"{fmt(c_one)} percent or less when sizing for the Chicago limits.")
    if "sets" not in inputs:
        r.step("Parallel sets", "not given", "taken as 1 set", "1")
    elif sets > 1:
        r.step("Parallel sets", "as given", f"{sets} sets", f"{sets}")
    if round_trip is not None:
        r.step("One-way length from the round trip", "one way = out-and-back total / 2",
               f"{fmt(round_trip)} / 2", f"{fmt(length)} ft")
    if split:
        r.step("120/240 three-wire run", "each leg worked from 120 V out on its wire and back on the neutral; the "
               "neutral carries the phasor sum of the leg currents, each at its own power factor; the worse leg sets "
               "the drop, counted against 120 V", f"legs {fmt(la)} A and {fmt(lb)} A", "worse leg")
    elif ph == 1 and 220 <= volts <= 250:
        r.step("240 V single-phase", "no 120 V loads on a neutral, as you said", "two-wire, out and back",
               f"against {fmt(volts)} V")

    # the columns
    r.use_table("impedance_" + m)
    low_rx, high_rx = _columns(m, s, kind, typed_r)
    low_rxn, high_rxn = _columns(m, ns, kind, typed_rn) if split else (low_rx, high_rx)
    if high_rx is None or high_rxn is None:   # no top end unless both the phase and the neutral have their R
        high_rx = high_rxn = None
    if kind == "alconduit":
        rp, xp = tables.impedance(m, s, "pvc")
        r.step("Raceway: aluminum conduit", "Table 9 gives aluminum conduit the PVC reactance and its own resistance "
               "column. This pack has the reactance, not that resistance column",
               f"X = {xp}; R at least the PVC {rp}", "R from the book, or no top end")
        if typed_r is not None:
            r.step(f"R for {size_name(s)} {mat_name(m)} in aluminum conduit", "as you read it off Table 9; never "
                   "under the PVC figure", f"{fmt(typed_r)} read, PVC {rp}",
                   f"R {max(typed_r, rp)}" + (" (your figure was under PVC, so PVC is used)" if typed_r < rp else ""))
        r.warn("Aluminum conduit has its own resistance column in Chapter 9 Table 9, and on big wire it runs over "
               "steel. This pack does not carry that column. Read R for your wire from it and give it as "
               "aluminum_conduit_r.")
    elif kind in ("other", "nm"):
        r.step(f"Raceway: {method}", "no impedance column of its own, so the steel column, the worse of the two "
               "this pack has", f"{method} read as steel", "steel column")
        r.warn(f"{method[0].upper() + method[1:]} has no column in the impedance table, so I ran it in the steel "
               "column, the worse of the steel and PVC columns. The cable maker's sheet gives the real R and X if "
               "it comes out close.")
    col_name = {"pvc": "PVC", "alconduit": "aluminum conduit"}.get(kind, "steel")
    R, X = low_rx if high_rx is None else high_rx
    r.step(f"R and X for {size_name(s)} {mat_name(m)} in {col_name}",
           "from the impedance table, ohms per 1000 ft per conductor at 75 C", f"R = {R}, X = {X}",
           f"R {R}, X {X} ohms per 1000 ft" + (" (PVC figures: the least it can be)" if high_rx is None else ""))
    if split and ns != s:
        Rn, Xn = low_rxn if high_rxn is None else high_rxn
        r.step(f"R and X for the {size_name(ns)} {mat_name(m)} neutral", "same table", f"R = {Rn}, X = {Xn}",
               f"R {Rn}, X {Xn} ohms per 1000 ft")

    # the book's short method, kept for an electrician checking by hand
    zrx = low_rx if high_rx is None else high_rx
    zrxn = low_rxn if high_rxn is None else high_rxn
    one_pf = pf if not split else (pf[0] if pf[0] == pf[1] else "two")
    zeff, pf_book = zeff_of(zrx[0], zrx[1], None if one_pf == "two" else one_pf)
    zeffn = zeff_of(zrxn[0], zrxn[1], pf_book)[0]
    if one_pf == "two":
        pass
    elif split:
        book = (heavy * zeff + (heavy - light) * zeffn) * length / 1000.0 / sets
        book_f = (f"({fmt(heavy)} x {zeff:.5f} + {fmt(heavy - light)} x {zeffn:.5f}) x {fmt(length)} / 1000 / "
                  f"{sets}")
        book_w = "VD = (I leg x Zeff + I neutral x Zeff neutral) x L / 1000 / sets"
    else:
        kname = "1.732" if ph == 3 else "2"
        book = (SQRT3 if ph == 3 else 2.0) * amps * length / 1000.0 * zeff / sets
        book_f = f"{kname} x {fmt(amps)} x {fmt(length)} / 1000 x {zeff:.5f} / {sets}"
        book_w = f"VD = {kname} x I x L / 1000 x Zeff / sets"
    if one_pf == "two":
        r.step("The book's short method", "not used: the two legs are at different or unknown power factors, and "
               "the short method takes the neutral as the plain difference of the legs", "", "exact only")
    else:
        r.step("Effective impedance, the book's short method",
               "Zeff = R x PF + X x sin" + ("; with no PF, the PF that gives the most drop, R / square root of (R "
                                            "squared + X squared)" if pf_open else ""),
               f"{zrx[0]} x {pf_book:.4f} + {zrx[1]} x {math.sqrt(max(0.0, 1 - pf_book * pf_book)):.4f}",
               f"{zeff:.5f} ohms per 1000 ft")
        r.step("Drop by the book's short method (Chapter 9 Table 9 Note 2), for checking by hand",
               book_w + ". An approximation; the answer uses the exact drop below", book_f, f"{book:.2f} V")

    # the exact drop
    (lo_d, lo_pf), _ = _span(mode, volts, ia_, ib_, length, sets, low_rx, low_rxn, pf)
    if high_rx is not None:
        _, (hi_d, hi_pf) = _span(mode, volts, ia_, ib_, length, sets, high_rx, high_rxn, pf)
    else:
        hi_d, hi_pf = None, None
    if split:   # the neutral amps over the power factors, on the columns that bound the drop
        in_lo, in_hi = _split_span(volts, la, lb, length, sets, high_rx or low_rx, high_rxn or low_rxn, pf)[2]
    base = volts / 2.0 if split else volts
    lo_p = lo_d / base * 100.0
    hi_p = hi_d / base * 100.0 if hi_d is not None else None
    local_codes.uses(drop_pct=(lo_p, hi_p), upstream_pct=upstream, where="this run")
    # Every percent printed against a line it is judged by (the target, and Chicago's limits) shows enough decimals
    # to land on its true side: a drop of 3.002 percent against 3 reads 3.002, never 3.00 beside a FAIL.
    town_lim = local_codes.drop_limit()
    vd_lines = ((target,) + ((c_one, c_total) if chicago_drop_limits else ())
                + ((float(town_lim["percent"]),) if town_lim else ()))

    def pc(x):
        return edge_pct(x, vd_lines, 2)
    vs_word = ("120 V, leg to neutral" if split else f"{fmt(volts)} / 1.732 = {volts / SQRT3:.1f} V line to neutral"
               if ph == 3 else f"{fmt(volts)} V")
    def path(rx, rxn):
        """IR and IX in the path worked, in volts, for the worksheet."""
        f = length / 1000.0 / sets
        if split:
            return ((heavy * rx[0] + (heavy - light) * rxn[0]) * f, (heavy * rx[1] + (heavy - light) * rxn[1]) * f)
        n = 2.0 if ph == 1 else 1.0
        return heavy * n * rx[0] * f, heavy * n * rx[1] * f

    def sub(rx, rxn, p):
        if split:
            n_a = _split_drop(volts, la, lb, length, sets, rx, rxn, p[0], p[1])[1]
            return f"Vs = {vs_word}, {_pf_word(p)}, neutral {n_a:.1f} A"
        ir, ix = path(rx, rxn)
        return f"Vs = {vs_word}, IR = {ir:.4f} V, IX = {ix:.4f} V, {_pf_word(p)}"
    exact_w = ("a = IR x PF + IX x sin, b = IX x PF - IR x sin, V load = square root of (Vs squared - b squared) "
               "- a, VD = Vs - V load" + (", times 1.732 for line to line" if ph == 3 and not split else ""))
    if split:
        exact_w = ("V load, leg to neutral = Vs - I leg x Z - I neutral x Z neutral, as phasors, each leg's current "
                   "lagging its own load volts by its power factor angle, worked until it settles; VD = Vs - V load "
                   "on the worse leg")
    if pf_open:
        r.step("Power factor: not given, so worked over the range from 0.20 to 1, lagging"
               + (", each leg on its own" if split else "") + "; the worst is the one that gives the most drop",
               "drop worked across the range, then finer around each end",
               f"least at {_pf_word(lo_pf)}" + (f", most at {_pf_word(hi_pf)}" if hi_pf else ""),
               "a range")
        if hi_d is not None:
            r.warn(f"No power factor given, so I worked the range. At {_pf_word(lo_pf)} it is {pc(lo_p)}%, at "
                   f"{_pf_short(hi_pf)}, the power factor that gives the most drop on this wire, it is {pc(hi_p)}%. "
                   "Give me the real one if you have it.")
    if hi_d is not None and abs(hi_d - lo_d) < 0.005:
        r.step("Voltage drop, exact", exact_w, sub(high_rx, high_rxn, hi_pf), f"{hi_d:.2f} V")
    else:
        r.step("Voltage drop, exact, least", exact_w, sub(low_rx, low_rxn, lo_pf) +
               (", PVC column" if high_rx is None else ""), f"{lo_d:.2f} V")
        if hi_d is not None:
            r.step("Voltage drop, exact, most", exact_w, sub(high_rx, high_rxn, hi_pf), f"{hi_d:.2f} V")
    if hi_d is not None and abs(hi_d - lo_d) < 0.005:
        r.step("Percent drop", "VD / V x 100", f"{hi_d:.2f} / {fmt(base)} x 100", f"{pc(hi_p)}%")
        r.step("Volts at the load", "V - VD", f"{fmt(base)} - {hi_d:.2f}", f"{base - hi_d:.1f} V")
    else:
        top = f"{pc(hi_p)}%" if hi_p is not None else "no top end"
        r.step("Percent drop", "VD / V x 100", f"{lo_d:.2f} / {fmt(base)} x 100" +
               (f" to {hi_d:.2f} / {fmt(base)} x 100" if hi_d is not None else ""), f"{pc(lo_p)}% to {top}")

    if hi_p is not None and hi_p <= target + 1e-9:
        drop_state = "pass"
    elif lo_p > target + 1e-9:
        drop_state = "fail"
    else:
        drop_state = "marginal"
    asks = []
    if hi_d is None:
        need_r = [] if typed_r is not None else [f"R for {size_name(s)} {mat_name(m)} as aluminum_conduit_r"]
        if split and ns != s and typed_rn is None:
            need_r.append(f"R for the {size_name(ns)} neutral as aluminum_conduit_r_neutral")
        asks.append("Read " + " and ".join(need_r) + " from the aluminum conduit column of Chapter 9 Table 9. This "
                    "pack has no aluminum conduit column, and on big wire it runs over steel.")
    if pf_open:
        asks.append(("Give each leg's power factor as leg_a_power_factor and leg_b_power_factor (power_factor sets "
                     "both); a heater or incandescent load is 1. " if split else
                     "Give the power factor of the load; a heater or incandescent load is 1. ")
                    + (f"At {_pf_word(lo_pf)} it is {pc(lo_p)}%, at the worst power factor ({_pf_short(hi_pf)}) it is "
                       f"{pc(hi_p)}%." if hi_d is not None else f"At {_pf_word(lo_pf)} it is at least {pc(lo_p)}%."))
    if drop_state == "pass":
        r.check(f"{pc(hi_p)}% drop against {article(fmt(target))}% target", True,
                "Under the target" + (" at the worst power factor." if pf_open else "."))
    elif drop_state == "fail":
        r.check(f"{pc(lo_p)}% drop against {article(fmt(target))}% target", False,
                "Over the target" + (" even at the power factor that gives the least drop" if pf_open else "")
                + ". Go up a size, add a set, or shorten the run.")
    else:
        r.check(f"Drop against {article(fmt(target))}% target: {pc(lo_p)}% to "
                f"{f'{pc(hi_p)}%' if hi_p is not None else 'no top end in this pack'}", True,
                "MARGINAL. " + " ".join(asks))

    # the City of Chicago
    chi_marks = []
    if chicago_drop_limits:
        cite = "210.19(A) and 215.2(A)(1)(b) as amended by Chicago"
        if hi_p is not None and hi_p <= c_one + 1e-9:
            c_state = "pass"
            r.check("Chicago voltage drop limit", True, f"{pc(hi_p)}%, at or under Chicago's {fmt(c_one)} percent on a "
                    f"branch circuit or a feeder ({cite}).")
        elif lo_p > c_one + 1e-9:
            c_state = "fail"
            r.check("Chicago voltage drop limit", False, f"{pc(lo_p)}%" + (" at the least" if hi_p != lo_p else "")
                    + f", over Chicago's {fmt(c_one)} percent on a branch circuit or a feeder ({cite}). Go up a size, "
                    "add a set, or shorten the run.")
            chi_marks.append(("fail", f"over Chicago's {fmt(c_one)}%"))
        else:
            c_state = "marginal"
            r.check("Chicago voltage drop limit", True, f"MARGINAL. {pc(lo_p)}% to "
                    + (f"{pc(hi_p)}%" if hi_p is not None else "no top end in this pack")
                    + f" against Chicago's {fmt(c_one)} percent ({cite}). " + " ".join(asks))
            chi_marks.append(("marginal", f"Chicago {fmt(c_one)}%, " + ("give the power factor" if pf_open
                                                                          else "read R for aluminum conduit")))
        r.step("Chicago's limit on this run", f"{fmt(c_one)} percent on a branch circuit or a feeder, code text in "
               f"Chicago ({cite})", f"{pc(lo_p)}%" + (f" to {pc(hi_p)}%" if hi_p is not None and hi_p != lo_p else ""),
               {"pass": "under", "fail": "over", "marginal": "between"}[c_state])
        tname = f"Chicago {fmt(c_total)} percent total, feeder and branch circuit"
        if upstream is not None:
            if upstream > c_one + 1e-9:
                r.check("Chicago voltage drop on the other run", False,
                        f"{pc(upstream)}% exceeds {fmt(c_one)}% on that run ({cite}). "
                        "Changing this run alone cannot correct that violation.")
                chi_marks.append(("fail", f"other run over Chicago's {fmt(c_one)}%"))
            r.warn("The Chicago total assumes both percentages use the same voltage basis and cover the path "
                   "to the farthest applicable outlet. Confirm both before using the total.")
            t_lo, t_hi = lo_p + upstream, (hi_p + upstream if hi_p is not None else None)
            r.step("Total drop, this run and the run ahead of or after it", "this run's percent + upstream_drop_percent; "
                   "percents of the same nominal voltage add", f"{pc(lo_p)} + {fmt(upstream)}" +
                   (f" to {pc(hi_p)} + {fmt(upstream)}" if t_hi is not None and hi_p != lo_p else ""),
                   f"{pc(t_lo)}%" + (f" to {pc(t_hi)}%" if t_hi is not None and hi_p != lo_p else ""))
            if t_hi is not None and t_hi <= c_total + 1e-9:
                r.check(tname, True, f"{pc(t_hi)}% total, at or under {fmt(c_total)} percent ({cite}).")
            elif t_lo > c_total + 1e-9:
                r.check(tname, False, f"{pc(t_lo)}% total, over {fmt(c_total)} percent ({cite}). Go up a size on this "
                        "run or the other one.")
                chi_marks.append(("fail", f"over Chicago's {fmt(c_total)}% total"))
            else:
                r.check(tname, True, f"MARGINAL. {pc(t_lo)}% to " + (f"{pc(t_hi)}%" if t_hi is not None else
                        "no top end") + f" total against {fmt(c_total)} percent ({cite}). " + " ".join(asks))
                chi_marks.append(("marginal", f"Chicago {fmt(c_total)}% total"))
        else:
            r.check(tname, False, "Give the other run’s drop on the same voltage basis to the farthest applicable "
                    "outlet. The result for this run alone cannot establish the total.", state="hold")
            chi_marks.append(("marginal", "Chicago total drop needs the other run"))
    elif in_chicago:
        scope_detail = (
            "Chicago’s cited 3% and 5% limits cover branch circuits and feeders at 600 V or less "
            "(210.19(A) and 215.2(A)(1)(b) as amended). Verify the applicable limits for this run. "
            "The study target is applied to this run alone."
        )
        r.check("Chicago voltage drop scope", False, scope_detail, state="hold")
        chi_marks.append(("marginal", "Chicago voltage drop limits above 600 V need review"))

    if in_chicago:
        raw_c = inputs.get("conduit")
        if chicago.method(raw_c)[0] is None and method:   # "AC" alone reads as AC cable, as the pack reads it
            raw_c = method
        chicago.generic_check(r, inputs.get("conduit"), " on this run")
        c_state_m, c_detail, c_limits = _chicago_method(inputs, r, raw_c)
        if c_state_m in ("pass", "fail", "marginal"):
            r.check("Wiring method in Chicago", c_state_m != "fail",
                    ("MARGINAL. " if c_state_m == "marginal" else "") + c_detail)
            if c_state_m != "pass":
                chi_marks.append((c_state_m, "wiring method in Chicago"))
        elif c_state_m == "limited":
            r.warn(f"Chicago limits this wiring method: {c_limits}. The calculator cannot see where the run goes, so "
                   "the verdict does not change. Check the run against those uses.")

    # the user's own wire against the amps
    nm = kind == "nm"
    if nm:
        col = "60C"
        how = "NM or UF cable"
        rule = ("NM and UF cable: the 60 C column whatever the terminals (believed to match 334.80 and 340.80)")
    else:
        col = term_col(amps, marked, only60, s)
        how = ("lug marked 60 C only" if only60 else "marked 75 C" if marked else
               "not marked 75 C" if marked is False else "marking not given")
        rule = (TERMINAL_RULE + ". No breaker input here, so the load amps decide the 100 A line; a breaker over "
                "100 A on 1/0 and up could allow 75 C")
    unknown = (not nm and col == "60C" and marked is None and not only60)
    r.use_table("ampacity_" + m)
    r.use_table("terminal_temperature_rule")
    r.step("Terminal column for the ampacity check", rule, f"{fmt(amps)} A load, {how}", f"{col} column")
    each = tables.ampacity(m, s, col)
    carry = each * sets
    r.step(f"What {size_name(s)} {mat_name(m)} carries", f"table ampacity, {col} column, x sets",
           f"{fmt(each)} x {sets}", f"{fmt(carry)} A")
    carry75 = tables.ampacity(m, s, "75C") * sets if unknown else None
    lim = tables.small_limit(m, s) if sets == 1 else None
    if lim is not None:
        r.use_table("small_conductor_ocpd_limit" + ("_al" if m == "al" else ""))
        r.step(f"Small-conductor limit for {size_name(s)} {mat_name(m)}", "largest breaker this size may have "
               "(believed to match 240.4(D))", f"{size_name(s)} {mat_name(m)}", f"{lim} A")
    over_small = lim is not None and amps > lim + 1e-9
    small_words = (f"{fmt(amps)} A is over the {lim} A breaker {size_name(s)} {mat_name(m)} may be protected at "
                   "(believed to match 240.4(D)), unless this is one of the circuits 240.4(G) lists, like a motor, "
                   "an HVAC unit, or a welder. Say which." if over_small else "")
    tail = " Plain ampacity only, before the 125 percent for a continuous load and before derating."
    if carry >= amps - 1e-9:
        if over_small:
            carry_state = "marginal"
            r.check(f"{size_name(s)} {mat_name(m)} carries {fmt(amps)} A at {col}", True,
                    f"MARGINAL. {small_words} It carries {fmt(carry)} A at {col}." + tail)
        else:
            carry_state = "pass"
            r.check(f"{size_name(s)} {mat_name(m)} carries {fmt(amps)} A at {col}", True,
                    f"{fmt(carry)} A at {col}." + tail)
    elif unknown and carry75 >= amps - 1e-9:
        carry_state = "marginal"
        r.check(f"{size_name(s)} {mat_name(m)} carries {fmt(amps)} A at 75C, not at 60C", True,
                f"MARGINAL. Read the breaker and the gear: marked 75 C, it carries {fmt(carry75)} A and holds "
                f"{fmt(amps)} A; not marked, it is {fmt(carry)} A at 60 C and does not (believed to match "
                "110.14(C)(1)(a)). Give it as terminals_marked_75c." + (" " + small_words if over_small else "")
                + tail)
    else:
        carry_state = "fail"
        r.check(f"{size_name(s)} {mat_name(m)} carries {fmt(amps)} A at {col}", False,
                f"{fmt(carry)} A at {col}, under the {fmt(amps)} A load. "
                + ("The drop is fine, but " if drop_state == "pass" else "") + "this wire cannot carry the load. "
                "Go up in size.")
    parallel_ok = True
    neutral_parallel_ok = True
    if sets > 1:
        parallel_ok = tables.size_index(s) >= tables.size_index(tables.PARALLEL_MIN_SIZE)
        r.check(f"Parallel sets of {size_name(s)}", parallel_ok,
                f"{size_name(s)} is 1/0 or larger." if parallel_ok else
                f"Parallel sets have to be 1/0 or larger (believed to match 310.10(H)). {size_name(s)} is not. "
                "Go to 1/0 or run one set of a bigger wire.")
        if split and ns != s:
            neutral_parallel_ok = tables.size_index(ns) >= tables.size_index(tables.PARALLEL_MIN_SIZE)
            r.check(f"Parallel neutral sets of {size_name(ns)}", neutral_parallel_ok,
                    "Neutral size meets the modeled 1/0 parallel minimum." if neutral_parallel_ok else
                    f"{size_name(ns)} neutral is below the modeled 1/0 parallel minimum.")
    neutral_state = None
    if split:
        n_txt = f"{in_hi:.1f} A" if in_hi - in_lo < 0.05 else f"{in_lo:.1f} to {in_hi:.1f} A"
        r.step("Neutral current", "phasor sum of the leg currents, each at its own power factor", n_txt, n_txt)
        n_col = col if nm else term_col(amps, marked, only60, ns)
        n_unknown = not nm and n_col == "60C" and marked is None and not only60
        n_carry = tables.ampacity(m, ns, n_col) * sets
        n_best = tables.ampacity(m, ns, "75C") * sets if n_unknown else n_carry
        nname = f"{size_name(ns)} {mat_name(m)} neutral carries {n_txt}"
        if n_carry >= in_hi - 1e-9:
            neutral_state = "pass"
            r.check(nname + f" at {n_col}", True, f"{fmt(n_carry)} A at {n_col}." + tail)
        elif n_best < in_lo - 1e-9:
            neutral_state = "fail"
            r.check(nname + f" at {n_col}", False, f"{fmt(n_carry)} A at {n_col}, under the {in_lo:.1f} A the neutral "
                    "carries at the least. Go up on the neutral.")
        else:
            neutral_state = "marginal"
            n_ask = []
            if n_unknown:
                n_ask.append(f"Read the breaker and the gear: marked 75 C, the neutral carries {fmt(n_best)} A; not "
                             f"marked, {fmt(n_carry)} A at 60 C (believed to match 110.14(C)(1)(a)). Give it as "
                             "terminals_marked_75c.")
            if pf_open and n_best < in_hi - 1e-9:
                n_ask.append("Give each leg's power factor as leg_a_power_factor and leg_b_power_factor: the neutral "
                             f"carries {in_lo:.1f} A at the least and {in_hi:.1f} A at the most.")
            r.check(nname, True, "MARGINAL. " + " ".join(n_ask) + tail)

    # what size it takes
    size_to = min(target, c_one) if chicago_drop_limits else target
    if chicago_drop_limits and upstream is not None and upstream <= c_one + 1e-9:
        size_to = min(size_to, c_total - upstream)
        r.step("Drop available for this run", "smaller of target, single-run limit and remaining total",
               f"{fmt(target)}%, {fmt(c_one)}%, {fmt(c_total)}% minus {pc(upstream)}%", f"{pc(size_to)}%")
    acol = col

    def cfor(z):
        """The column a recommended size is selected and printed at: its own terminal column (round five)."""
        return col if nm else term_col(amps, marked, only60, z)
    best, both, alt75 = {}, {}, {}
    look_word = {"pvc": "PVC"}.get(kind, "steel")
    for mm in ("cu", "al"):
        word = "copper" if mm == "cu" else "aluminum"
        r.use_table("impedance_" + mm)
        r.use_table("ampacity_" + mm)
        sm, vdm, bm = _smallest(mm, kind, mode, volts, ia_, ib_, length, pf, sets, size_to, floor)
        best[mm] = sm
        since = f"{sets} sets, 1/0 and larger only" if sets > 1 else "1 set"
        r.step(f"Smallest {word} that holds {fmt(size_to)}%" + (" (Chicago's limit, 210.19(A) and 215.2(A)(1)(b) as "
                                                               "amended)" if size_to < target else ""),
               f"try each size up the {look_word} column until the exact drop is at or under the target"
               + ("" if not pf_open else ", each at its own worst power factor")
               + (", with a full-size neutral" if split else "")
               + ("; aluminum conduit read in the steel column, not a bound" if kind == "alconduit" else ""),
               f"{since}, same run and load",
               f"{size_name(sm)}, {vdm:.2f} V, {pc(vdm / bm * 100)}%" if sm else "none in the table. Add sets.")
        ca = _smallest_for_amps(mm, amps, sets, acol, floor,
                                None if nm else (lambda z: term_col(amps, marked, only60, z)))
        r.step(f"Smallest {word} that carries {fmt(amps)} A", "first size whose ampacity x sets in its own terminal "
               "column is at or over the load, and not over its small-conductor limit; plain ampacity, before the "
               "125 percent and before derating", since,
               f"{size_name(ca)} at {cfor(ca)}" if ca else "none in the table. Add sets.")
        def combined(amp_floor, column, sm=sm, mm=mm, word=word):
            if not sm or not amp_floor:
                return None
            if not split and tables.size_index(sm) >= tables.size_index(amp_floor):
                return sm
            # Ampacity tables include sizes without an impedance row. Check the actual candidate.
            candidate, _, _ = _smallest(mm, kind, mode, volts, ia_, ib_, length, pf, sets, size_to, amp_floor, column)
            if candidate and candidate != amp_floor:
                r.warn(f"{size_name(amp_floor)} {word} meets plain phase ampacity. "
                       f"{size_name(candidate)} is the first checked size meeting drop and ampacity"
                       + (" with a full-size neutral." if split else "."))
            return candidate

        both[mm] = combined(ca, cfor)
        if both[mm] and not nm and marked is None and not only60:
            # the marking was not said: the wire named works at 60 C; name the smaller one 75 C lugs would allow
            ca75 = _smallest_for_amps(mm, amps, sets, "75C", floor)
            b75 = combined(ca75, lambda _: "75C")
            if b75 and tables.size_index(b75) < tables.size_index(both[mm]):
                alt75[mm] = b75
        if sm and ca and tables.size_index(sm) < tables.size_index(ca):
            r.warn(f"The {size_name(sm)} {word} that holds the drop only carries "
                   f"{fmt(tables.ampacity(mm, sm, cfor(sm)) * sets)} A at {cfor(sm)} (believed to match Table "
                   f"310.15(B)(16)), or is over its small-conductor limit. To carry {fmt(amps)} A it takes "
                   f"{size_name(ca)}.")

    r.warn("This ampacity is plain table ampacity for the amps you gave, in the terminal column. It is before the "
           "125 percent for a continuous load and before derating for heat and bundling. Run wire-derating on the "
           "size you pick.")
    if unknown:
        r.warn(f"The load is {fmt(amps)} A" + (", 100 A or under" if amps <= 100 else "")
               + ", and you did not say the breaker and the gear are marked 75 C, so "
               + ("sizes are picked in the 60 C column" if amps <= 100 else "#1 and smaller are picked in the 60 C "
                  "column, because a terminal made for #14 through #1 is 60 C on any circuit")
               + " (believed to match 110.14(C)(1)(a)). Read the breaker and the panel label.")
    if kind == "alconduit":
        r.warn("The smallest sizes are picked in the steel column. Aluminum conduit can run over steel on big wire: "
               "read the size you pick in the aluminum conduit column of Table 9 and run it again.")
    r.warn("Length is one way, source to load. Take it off the routed path with the rises and drops, "
           "not a straight line on the plan.")
    if split:
        r.warn("On a 120/240 three-wire run each 120 V leg is worked with the neutral carrying the phasor sum of the "
               "leg currents, and the worse leg sets the drop. With the legs at different power factors the neutral "
               "carries more than the difference of the amps. The smallest sizes take a full-size neutral.")
    elif ph == 1:
        r.warn("Single-phase uses 2 for the out-and-back path. On a 120 V circuit the drop counts against 120. "
               "On a two-pole 208 or 240 circuit it counts against that voltage.")
    worst_p = hi_p if hi_p is not None else lo_p
    if worst_p > 5:
        r.warn("Over 5 percent on one run is enough that motors start hard and LED drivers can drop out. "
               "Check what is upstream too: the total from the service counts.")
    if pf_open:
        r.warn("The power factor range is lagging, from 0.20 to 1, the way motors, drivers, and transformers run. "
               "A leading load would drop less.")

    # the answer
    on = " on the worse 120 V leg" if split else ""
    if hi_d is not None and abs(hi_d - lo_d) < 0.005:
        drop_txt = f"{hi_d:.2f} V ({pc(hi_p)}%){on}"
        load_txt = f"{base - hi_d:.1f} V"
    elif hi_d is not None:
        drop_txt = (f"{hi_d:.2f} V ({pc(hi_p)}%) at the worst power factor ({_pf_short(hi_pf)}), {lo_d:.2f} V "
                    f"({pc(lo_p)}%) at {_pf_word(lo_pf)}{on}")
        load_txt = f"{base - hi_d:.1f} V at the worst power factor, {base - lo_d:.1f} V at {_pf_word(lo_pf)}"
    else:
        drop_txt = (f"at least {lo_d:.2f} V ({pc(lo_p)}%){on}; the top end needs the aluminum conduit column of "
                    "Table 9")
        load_txt = f"{base - lo_d:.1f} V at most"
    meets = ("yes" if drop_state == "pass" else "no" if drop_state == "fail" else
             "MARGINAL, " + asks[0][0].lower() + asks[0][1:])
    wire_word = f"{sets} sets of {size_name(s)}" if sets > 1 else size_name(s)
    def stail(mm):
        z = both[mm]
        t = (f" at {cfor(z)}: plain ampacity for {fmt(amps)} A, before the 125 percent for a continuous load and "
             "before derating. Run wire-derating.")
        if mm in alt75:
            t += f" With the lugs marked 75 C, {size_name(alt75[mm])} would do."
        return t
    if carry_state == "pass":
        carry_txt = f"yes, {wire_word} {mat_name(m)} is {fmt(carry)} A at {col}"
    elif carry_state == "marginal" and carry >= amps - 1e-9:
        carry_txt = f"MARGINAL, {wire_word} {mat_name(m)} is {fmt(carry)} A at {col}, but {small_words[0].lower()}" \
                    + small_words[1:]
    elif carry_state == "marginal":
        carry_txt = (f"MARGINAL, {wire_word} {mat_name(m)} is {fmt(carry75)} A at 75C and {fmt(carry)} A at 60C; "
                     "read the breaker and the gear for a 75 C marking")
    else:
        carry_txt = f"no, {wire_word} {mat_name(m)} is {fmt(carry)} A at {col}, under {fmt(amps)} A"
    r.answer = {"voltage drop": drop_txt, "volts at the load": load_txt + (" leg to neutral" if split else ""),
                "target": f"{fmt(target)}%", "meets target": meets, "carries the amps": carry_txt,
                "smallest copper for the drop alone": size_name(best["cu"]) if best["cu"] else "none, add sets",
                "smallest aluminum for the drop alone": size_name(best["al"]) if best["al"] else "none, add sets",
                "smallest copper for the drop and the amps": (size_name(both["cu"]) + stail("cu")) if both["cu"]
                else "none, add sets",
                "smallest aluminum for the drop and the amps": (size_name(both["al"]) + stail("al")) if both["al"]
                else "none, add sets"}
    for metal, pick, key in (("cu", best, "smallest copper for the drop alone"),
                             ("al", best, "smallest aluminum for the drop alone"),
                             ("cu", both, "smallest copper for the drop and the amps"),
                             ("al", both, "smallest aluminum for the drop and the amps")):
        if pick[metal]:
            local_codes.uses(material=metal, size=pick[metal], volts=volts, offer=True, answer_key=key,
                             where=key.replace("smallest ", "the smallest "))
    if split:
        r.answer["carries the amps"] = f"Phase conductors: {carry_txt}. Neutral: {neutral_state}."
        r.answer["neutral current"] = f"{n_txt} against {fmt(n_carry)} A at {n_col}. Sizing alternatives use a full-size neutral."
    if sets > 1 and not parallel_ok:
        r.answer["parallel sets"] = f"no, {size_name(s)} is under 1/0; parallel sets are 1/0 and larger"
    if not neutral_parallel_ok:
        r.answer["parallel neutral"] = f"no, {size_name(ns)} neutral is under 1/0"
    if kind != "pvc" and kind != "steel":
        r.answer["raceway"] = (f"{method}, run in the steel column (the worse of steel and PVC)" if kind != "alconduit"
                               else "aluminum conduit: PVC reactance, R " + (f"{fmt(typed_r)} as read from Table 9"
                                                                              if typed_r is not None
                                                                              else "not in this pack"))
    if nm:
        r.answer["NM or UF cable"] = "checked in the 60 C column whatever the terminals"
    if chicago_drop_limits:
        if upstream is not None and upstream > c_one + 1e-9:
            r.answer["Chicago other run"] = f"no, {pc(upstream)}% exceeds {fmt(c_one)}%. Correct that run first."
            for key in r.answer:
                if key.startswith("smallest "):
                    r.answer[key] += " (this run alone, other run over limit)"
        lim_c = [c for c in r.checks if c.name == "Chicago voltage drop limit"][0]
        r.answer["Chicago voltage drop limit"] = ({"pass": "yes", "fail": "no"}.get(lim_c.state, "MARGINAL")
                                                  + f", {fmt(c_one)} percent on a branch circuit or a feeder is code in "
                                                  "Chicago (210.19(A) and 215.2(A)(1)(b) as amended)")
        tot = [c for c in r.checks if c.name.startswith(f"Chicago {fmt(c_total)} percent total")]
        r.answer["Chicago 5 percent total"] = (
            {"pass": "yes", "fail": "no"}.get(tot[0].state, "MARGINAL") + f", {tot[0].detail.replace('MARGINAL. ', '')}"
            if tot and tot[0].state != "hold" else
            "not checked. Give upstream_drop_percent: the drop already on the feeder ahead of this "
                        "branch circuit, or on the branch circuit after this feeder, in percent")
    elif in_chicago:
        r.answer["Chicago voltage drop scope"] = scope_detail
    if in_chicago:
        meth = [c for c in r.checks if c.name == "Wiring method in Chicago"]
        if meth:
            words = meth[0].detail.replace("MARGINAL. ", "")
            first = words.split()[0]
            if first != "Chicago" and not first[:2].isupper():   # keep UF, NM and Chicago as written
                words = words[0].lower() + words[1:]
            r.answer["Wiring method in Chicago"] = ({"pass": "yes", "fail": "no"}.get(meth[0].state, "MARGINAL")
                                                    + ", " + words)
        elif c_state_m == "limited":
            r.answer["Wiring method in Chicago"] = c_limits
    margs = [c.name for c in r.checks if c.state == "marginal"]
    if margs:
        r.answer["MARGINAL"] = "; ".join(margs) + ". " + " ".join(
            c.detail[len("MARGINAL. "):].split(" Plain ampacity")[0] for c in r.checks if c.state == "marginal")

    marks = []
    if drop_state == "fail":
        marks.append(("fail", "over the target"))
    elif drop_state == "marginal":
        bits = (["give the power factor"] if pf_open else []) + (["read R for aluminum conduit"]
                                                                     if hi_d is None else [])
        marks.append(("marginal", f"drop {pc(lo_p)}% to " + (f"{pc(hi_p)}%" if hi_p is not None else "unknown")
                      + ", " + " and ".join(bits)))
    if chi_marks:
        worst = "fail" if any(st == "fail" for st, _ in chi_marks) else "marginal"
        marks.append((worst, "; ".join(tx for _, tx in chi_marks)))
    if carry_state == "fail":
        marks.append(("fail", f"{size_name(s)} {mat_name(m)} cannot carry {fmt(amps)} A"))
    elif carry_state == "marginal":
        marks.append(("marginal", f"{size_name(s)} {mat_name(m)} at {fmt(amps)} A, "
                      + ("read the lugs" if carry < amps - 1e-9 else f"over the {lim} A small-wire limit")))
    if not parallel_ok:
        marks.append(("fail", "parallel sets under 1/0"))
    if not neutral_parallel_ok:
        marks.append(("fail", "parallel neutral under 1/0"))
    if neutral_state == "fail":
        marks.append(("fail", f"{size_name(ns)} neutral cannot carry {in_lo:.1f} A"))
    elif neutral_state == "marginal":
        marks.append(("marginal", f"{size_name(ns)} neutral at {in_hi:.1f} A, "
                      + ("read the lugs" if unknown else "give each leg's power factor")))
    if len(marks) > 4:   # the picture has room for four lines; the rest share the fourth
        rest = marks[3:]
        marks = marks[:3] + [("fail" if any(st == "fail" for st, _ in rest) else "marginal",
                              "; ".join(tx for _, tx in rest))]
    r.figure_svg = _figure(mode, base, lo_d, hi_d, lo_p, hi_p, target, drop_state, length, m, s, kind, method,
                           sets, amps, light, split, both, acol, marks)
    return r


def _figure(mode, base, lo_d, hi_d, lo_p, hi_p, target, drop_state, length, m, s, kind, method, sets, amps, light,
            split, best, col, marks) -> str:
    wire = f"{sets} sets of {size_name(s)}" if sets > 1 else size_name(s)
    where = (f"{method} (steel column)" if kind in ("other", "nm") else
             {"pvc": "PVC", "alconduit": "aluminum conduit"}.get(kind, "steel"))
    sysw = "120/240 three-wire" if split else f"{mode}-phase"
    loadw = f"{fmt(amps)} A and {fmt(light)} A legs" if split else f"{fmt(amps)} A"
    c = svg.Canvas(900, 560, "Voltage drop",
                   f"{sysw}, {loadw}, {wire} {'copper' if m == 'cu' else 'aluminum'} in {where}")
    # The run: source box, the wire, load box.
    sx0, sx1, lx0, lx1, by0, by1 = 60, 170, 730, 840, 150, 230
    ry = (by0 + by1) / 2
    c.rect(sx0, by0, sx1 - sx0, by1 - by0, svg.ACCENT_TINT, svg.INK, 1.5, rx=6)
    c.text((sx0 + sx1) / 2, ry - 4, "Source", 14, svg.INK, "middle", "700")
    c.text((sx0 + sx1) / 2, ry + 16, "panel or service", 11.5, svg.SECONDARY, "middle")
    c.rect(lx0, by0, lx1 - lx0, by1 - by0, svg.WHITE, svg.INK, 1.5, rx=6)
    c.text((lx0 + lx1) / 2, ry - 4, "Load", 14, svg.INK, "middle", "700")
    c.text((lx0 + lx1) / 2, ry + 16, f"{fmt(amps)} A", 11.5, svg.SECONDARY, "middle")
    for dy in (-10, 0, 10):
        c.line(sx1, ry + dy, lx0, ry + dy, svg.COPPER if m == "cu" else svg.STEEL, 2.5)
    c.text((sx1 + lx0) / 2, ry - 22, wire + (" Cu" if m == "cu" else " Al"), 13, svg.INK, "middle", "600")
    c.dim(sx1, by1, lx0, by1, f"{fmt(length)} ft one way", 26)
    # Voltage at each end.
    worst = hi_d if hi_d is not None else lo_d
    c.tag((sx0 + sx1) / 2, by0 - 22, f"{base:.1f} V", size=15)
    load_tag = f"{base - worst:.1f} V" if hi_d is not None else f"{base - lo_d:.1f} V or less"
    fill, stroke = {"pass": (svg.ACCENT_TINT, svg.ACCENT), "fail": (svg.RISK_TINT, svg.RISK)}.get(
        drop_state, (svg.BG, svg.SECONDARY))
    c.tag((lx0 + lx1) / 2, by0 - 22, load_tag, size=15, fill=fill, stroke=stroke)

    # The drop bar against the target.
    top_p = hi_p if hi_p is not None else lo_p
    full = max(target * 2.0, top_p * 1.15)
    bx, bw, bh, byy = 120, 560, 28, 330
    c.text(bx, 308, "Drop on this run" + (" (worse 120 V leg)" if split else ""), 15, svg.INK, "start", "700")
    if hi_d is not None and abs(hi_d - lo_d) >= 0.005:
        label = f"{edge_pct(lo_p, (target,), 2)}% to {edge_pct(hi_p, (target,), 2)}%"
    elif hi_d is not None:
        label = f"{hi_d:.2f} V  {edge_pct(hi_p, (target,), 2)}%"
    else:
        label = f"{lo_d:.2f} V  {edge_pct(lo_p, (target,), 2)}% or more"
    c.bar(bx, byy, bw, bh, top_p / full, svg.ACCENT, target / full, label)
    if hi_d is not None and abs(hi_d - lo_d) >= 0.005:
        lx = bx + min(lo_p / full, 1.0) * bw
        c.line(lx, byy, lx, byy + bh, svg.INK, 1.5, dash="3 3")
    c.text(bx + target / full * bw, byy + bh + 22, f"target {fmt(target)}%", 12, svg.SECONDARY, "middle", "600")
    c.text(bx, byy + bh + 22, "0", 12, svg.MUTED, "middle")
    # Every FAIL and MARGINAL the worksheet has. Green only for a clean pass.
    spots = [418, 450, 482, 512]
    shown = marks if marks else [("pass", "under the target and carries the amps")]
    for y, (state, text) in zip(spots, shown):
        if state == "marginal":
            c.tag(60, y, "MARGINAL  " + text, svg.BG, svg.SECONDARY, svg.INK, 14, anchor="start")
        else:
            c.verdict(60, y, state == "pass", text)
    cu, al = best["cu"], best["al"]
    if len(shown) < 4:   # four verdicts fill the space; the sizes are in the answer
        ty = spots[len(shown)] if len(shown) < 3 else 512
        label = "Drop and amps with full-size neutral:" if split else "Smallest for the drop and the plain amps:"
        c.text(60, ty, label, 13.5, svg.SECONDARY, "start", "600")
        c.text(400, ty, f"copper {size_name(cu) if cu else 'none'}    aluminum {size_name(al) if al else 'none'}",
               13.5, svg.INK, "start", "700")
    c.caption("Drop is for this run only. Sizes are plain ampacity in each size's terminal column, before the 125 "
              "percent and derating.")
    return c.render()
