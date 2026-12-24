"""Wire derating: what a wire really carries after heat and bundling, capped at the terminals, checked against the load and the device."""
from __future__ import annotations

from . import chicago, svg, tables
from . import local_codes
from . import insulation as ins_reader
from .calc_continuous_load import (TERMINAL_RULE, UF_USES, chicago_uf_use, factor,  # registers its tables
                                   term_col, terminal_marking)
from .core import Result, fmt, need, register, yes_no, article
from .display import half_up, places_apart

EXAMPLE = {
    "material": "cu",
    "size": "12",
    "insulation": "90C",
    "ambient_c": 40,
    "ccc": 6,
    "continuous_amps": 16,
    "noncontinuous_amps": 0,
    "rooftop_in_sun": "no",
    "nipple": "no",    "wet_location": "no",
}

TALK = [
    "Copper or aluminum, and what size?",
    "Is it wire in a pipe, or cable like Romex or UF? What is printed on it? THHN is the 90 C column.",
    "Is any foot of the run wet: outdoors in a pipe, underground, or in a slab on grade? Dry and damp are no.",
    "Only for THHW or NM cable: is any foot of it in a damp spot, like a basement against the earth, under a canopy, "
    "or a barn? THHW is 90 C only when dry, and NM is not allowed damp.",
    "Is any of the run in direct sun on or above a roof? If so, how high is the bottom of the pipe above the roof, "
    "in inches?",
    "How hot is it where the run goes, at the hottest spot all year? Degrees C or F is fine. I'll read it back "
    "both ways.",
    "How many current-carrying wires in the pipe? Count spares as if they carry current. Grounds don't count. A "
    "neutral that only carries unbalance doesn't either. A neutral does count on two hots and a neutral off a three-phase wye, and on computer or LED "
    "driver load.",
    "More than three of them: is the only place they run together a nipple 24 inches or shorter? Or how long do "
    "they run together, in inches?",
    "Are the breaker and the gear marked 75 C? On 100 amps and under, or on #1 and smaller wire, I use the 60 C "
    "column unless they are. Over 100 amps on 1/0 and up I use 75 C unless you tell me the lug says 60 C only. Read "
    "me the number on the lug: 60 or 75.",
    "What's the load in amps, and does it run three hours or more? If it's mixed, give me the continuous amps and "
    "the rest.",
    "Already have a breaker size picked, in amps? I'll check the wire against it.",
    "Is it a multi-outlet receptacle circuit for cord-and-plug loads? Those don't get the next breaker size up.",
]



def _vs(a: float, b: float, a_text: str, b_text: str) -> tuple:
    """A load and a limit as printed side by side. When the usual rounding would print two different figures as
    the same number (84 A against 84.0 A for a derated 83.984 A), the figures get the decimals that tell them apart:
    84 A against 83.98 A. So do two figures printed to different decimals that would read the wrong way round
    (83.96 A against 84.0 A for a derated 83.955 A). A figure already printed exactly keeps its text."""
    sa, sb = float(a_text.replace(",", "")), float(b_text.replace(",", ""))
    if a == b or (sa < sb) == (a < b) and (sa > sb) == (a > b):
        return a_text, b_text
    p = places_apart(a, b, 1)
    return (a_text if float(a_text.replace(",", "")) == a else half_up(a, p),
            b_text if float(b_text.replace(",", "")) == b else half_up(b, p))


def _amps_beside(x: float, load) -> str:
    """An ampacity to the tenth, or to the decimals that keep it apart from the load it is checked against."""
    shown = f"{x:.1f}"
    if load is None:
        return shown
    return _vs(load, x, fmt(load), shown)[1]


def _inch_words(x: float) -> str:
    """0.875 -> '7/8', 0.75 -> '3/4': the rooftop line the way the book prints it."""
    from fractions import Fraction
    f = Fraction(x).limit_denominator(16)
    return str(f.numerator) if f.denominator == 1 else f"{f.numerator}/{f.denominator}"


def _sz(size: str) -> str:
    s = str(size)
    if s.isdigit() and int(s) >= 250:
        return f"{s} kcmil"
    return s if "/" in s else f"#{s}"


tables.TABLES.setdefault("insulation_temperature_column", {
    "basis": "rule",
    "believed_to_match": "Table 310.104(A) and the column headings of Table 310.15(B)(16): the column each "
                         "insulation type starts from in a dry location. THHW is 90 C dry only: damp or wet it is "
                         "75 C (see insulation_damp_rule). NM-B starts from its 90 C wire inside (334.112), which "
                         "334.80 lets NM use for correction and adjustment. UF and UF-B start from 60 C: 340.80 "
                         "(2017) gives UF the ampacity of a 60 C conductor and no 90 C start, whatever the wire "
                         "inside is rated",
    "values": {"THHN": "90C", "THWN-2": "90C", "XHHW-2": "90C", "RHW-2": "90C", "USE-2": "90C",
               "THHW": "90C", "XHHW": "90C",
               "THW": "75C", "THWN": "75C", "RHW": "75C", "USE": "75C",
               "TW": "60C", "UF": "60C", "UF-B": "60C", "NM-B": "90C"},
})
tables.TABLES.setdefault("nmc_cable_rule", {
    "basis": "rule",
    "believed_to_match": "Type NMC, its own cable, not NM-B: 334.10(B)(1) permits it exposed and concealed in dry, "
                         "moist, damp, or corrosive locations, so damp is allowed; wet is not among its uses, so wet "
                         "is refused; 334.112 makes its conductors 90 C, and 334.80 holds NM, NMC and NMS to the 60 C "
                         "ampacity with the 90 C rating used for correction and adjustment",
    "values": {"dry": "90C", "damp": "90C", "wet": "not permitted", "cable": "60C"},
})
tables.TABLES.setdefault("insulation_damp_rule", {
    "basis": "rule",
    "believed_to_match": "Table 310.104(A): THHW is rated 90 C in a dry location and 75 C in a wet one, with no "
                         "damp rating, so damp is worked at its wet column. 334.12(B)(4): NM and NMS are not "
                         "permitted in wet or damp locations. Every other type in the pack is rated the same dry and "
                         "damp, so damp is asked only for these",
    "values": {"damp takes the wet column": ["THHW"], "not permitted damp": ["NM-B"]},
})
tables.TABLES.setdefault("insulation_wet_column", {
    "basis": "rule",
    "believed_to_match": "Table 310.104(A): the column each insulation type is rated for in a wet location. "
                         "'not for wet' means the type is listed for dry and damp only (THHN), or the cable is not "
                         "permitted wet or damp (NM-B, 334.12(B)(4)). UF and UF-B are 60 C wet: 340.80 gives UF "
                         "cable the 60 C ampacity whatever the maker rates the wire inside. USE is printed 75 C with "
                         "'See Article 338'; 338.12(B)(1) keeps USE out of interior wiring",
    "values": {"THHN": "not for wet", "THWN-2": "90C", "XHHW-2": "90C", "RHW-2": "90C", "USE-2": "90C",
               "THHW": "75C", "XHHW": "75C",
               "THW": "75C", "THWN": "75C", "RHW": "75C", "USE": "75C",
               "TW": "60C", "UF": "60C", "UF-B": "60C", "NM-B": "not for wet"},
})
tables.TABLES.setdefault("cable_ampacity_column", {
    "basis": "rule",
    "believed_to_match": "334.80 (NM-B: ampacity of a 60 C conductor; the 90 C rating may be used for correction "
                         "and adjustment if the final number does not exceed the 60 C one) and 340.80 (UF and UF-B: "
                         "ampacity of a 60 C conductor, and the 2017 text gives no 90 C start, so correction and "
                         "adjustment start from the 60 C column too). NM in cable tray goes to 392.80(A), not here",
    "values": {"NM-B": "60C", "UF": "60C", "UF-B": "60C"},
})
tables.TABLES.setdefault("rooftop_sun_adder", {
    "basis": "rule",
    "believed_to_match": "310.15(B)(3)(c), NEC 2017: a raceway or cable in direct sun on or above a roof is to be "
                         "installed at least 7/8 in above the roof; where its bottom is less than 7/8 in above the "
                         "roof, it adds 33 C to the outdoor temperature. "
                         "XHHW-2 is exempt. 7/8 in or more above the roof takes no adder in 2017",
    "values": {"under_in": 0.875, "adder_c": 33},
})
tables.TABLES.setdefault("short_raceway_no_bundling", {
    "basis": "rule",
    "believed_to_match": "310.15(B)(3)(a)(2), NEC 2017 (310.15(C)(1)(b) in 2023): no bundling adjustment for "
                         "conductors in a raceway 24 in or shorter",
    "values": {"max_in": 24},
})

# words the user says for the same thing, read as the table name
_ALIASES = {"NM": "NM-B", "NMB": "NM-B", "ROMEX": "NM-B", "NMC": "NM-B",
            # the long names and "cable" forms, so no spelling changes the cable (round six)
            "NMCABLE": "NM-B", "NMBCABLE": "NM-B", "NONMETALLICSHEATHED": "NM-B", "NONMETALLICSHEATHEDCABLE": "NM-B",
            "UFCABLE": "UF", "UFBCABLE": "UF-B", "UNDERGROUNDFEEDER": "UF", "UNDERGROUNDFEEDERCABLE": "UF"}


def _ins_key(name: str) -> str:
    return "".join(ch for ch in str(name).upper() if ch.isalnum())


def _hot(a: str, b: str) -> str:
    return a if int(a[:2]) >= int(b[:2]) else b


def _insulation(v) -> dict:
    """How the insulation was read, from a column ('90C', 90, '90 C') or a name ('THHN', 'thwn-2', 'Romex').

    dry and wet: the column in a dry or damp spot and in a wet one (wet None: not rated wet). cable: the column a
    cable's own rule holds the answer to (NM-B and UF, 60 C). A dual-rated name like THHN/THWN reads every part:
    dry is the warmer part, wet is the warmest part rated wet."""
    try:
        c = _col(v, "insulation")
        return {"dry": c, "wet": c, "damp": c, "cable": None, "names": [], "xhhw2": False, "nm_read": False,
                "nm": False}
    except ValueError:
        pass
    dry_t = tables.TABLES["insulation_temperature_column"]["values"]
    wet_t = tables.TABLES["insulation_wet_column"]["values"]
    cab_t = tables.TABLES["cable_ampacity_column"]["values"]
    # the one insulation reader: every token accounted for, a cable governs, only real dual ratings combine
    try:
        read = ins_reader.resolve(v, "insulation")
    except ValueError as exc:
        raise ValueError(f"{exc} Or give the column: 60C, 75C, or 90C.") from None
    if read.bare:
        raise ValueError(f"Input 'insulation' is {v!r}. Bare wire has no insulation column. Give the name printed on "
                         "the insulated wire, or the column, 60C, 75C, or 90C. Ask the user.")
    if read.cable == "NMC":
        if chicago.on():
            raise ValueError(f"Input 'insulation' is {v!r}. Type NMC in the City of Chicago: this pack keys Chicago's "
                             "NM rule for NM and NM-B only, and has no ruling for NMC there. Ask what is really there, "
                             "or run it off Chicago.")
        nmc = tables.TABLES["nmc_cable_rule"]["values"]
        wet_col = None if nmc["wet"] == "not permitted" else nmc["wet"]      # NEC 2023 permits NMC wet
        return {"dry": nmc["dry"], "wet": wet_col, "damp": nmc["damp"], "cable": nmc["cable"], "names": ["NMC"],
                "xhhw2": False, "nm_read": False, "nm": False, "dropped": read.dropped, "said": read.name,
                "nmc": True}
    nm_read = read.cable == "NM"                     # plain NM, no B: could be old 60 C wire
    found = ["NM-B"] if nm_read else [m for m in read.members if m in dry_t]
    if not found:
        raise ValueError(f"Input 'insulation' is {v!r}. Give the name printed on the wire, like THHN, or the column, "
                         "60C, 75C, or 90C. Ask the user.")
    dry = dry_t[found[0]]
    for k in found[1:]:
        dry = _hot(dry, dry_t[k])
    wets = [wet_t[k] for k in found if wet_t[k] != "not for wet"]
    wet = None
    for w in wets:
        wet = w if wet is None else _hot(wet, w)
    caps = [cab_t[k] for k in found if k in cab_t]
    cable = min(caps, key=lambda c: int(c[:2])) if caps else None
    # damp: THHW drops to its wet column; every other type is rated the same dry and damp
    damp_rule = tables.TABLES["insulation_damp_rule"]["values"]
    damp = None
    for k in found:
        dc = wet_t[k] if k in damp_rule["damp takes the wet column"] else dry_t[k]
        damp = dc if damp is None else _hot(damp, dc)
    return {"dry": dry, "wet": wet, "damp": damp, "cable": cable, "names": found, "xhhw2": "XHHW-2" in found,
            "nm_read": nm_read, "nm": any(k in damp_rule["not permitted damp"] for k in found),
            "dropped": read.dropped, "said": read.name}


def _col(v, name, allowed=("60C", "75C", "90C")) -> str:
    s = str(v).strip().upper().replace(" ", "").replace("DEGREES", "")
    s = s.rstrip("C") + "C"
    if s not in allowed:
        raise ValueError(f"Input '{name}' should be {', '.join(allowed[:-1])} or {allowed[-1]}, got {v!r}. "
                         "Ask the user.")
    return s


def _ratings() -> list:
    """Every standard rating, the fuse-only ones (1, 3, 6, 10, 601 A) included (believed to match 240.6(A)).
    Under 15 A the next size up is a 10 A fuse, not a 15 A breaker."""
    return sorted(set(tables.TABLES["standard_ocpd"]["values"]["ratings"]) | set(tables.fuse_only_ratings()))


def _fuse_only(x) -> bool:
    """True for a rating that only a fuse comes in."""
    return (x is not None and any(abs(x - f) < 1e-9 for f in tables.fuse_only_ratings())
            and not any(abs(x - b) < 1e-9 for b in tables.TABLES["standard_ocpd"]["values"]["ratings"]))


def _dname(x) -> str:
    """A device rating as the user would say it: '20 A', or '10 A fuse' for a fuse-only rating."""
    return f"{fmt(x)} A fuse" if _fuse_only(x) else f"{fmt(x)} A"


def _receptacle_ratings() -> list:
    """Ratings a circuit to more than one receptacle may have: 210.18's multi-outlet ratings without 10 A. NEC 2023
    adds a 10 A rating and keeps it off receptacle outlets (210.18 Exception No. 2); NEC 2017 has no 10 A rating."""
    return [x for x in tables.lookup("multi_outlet_branch_ratings", "ratings") if x >= 15]


def _rec_most(x):
    """The largest rating at or under x that a multi-outlet receptacle circuit may have, or None. Over 50 A the
    rating stands (210.18's exception for nonlighting outlets on industrial premises)."""
    if x is None:
        return None
    if x > 50 + 1e-9:
        return x
    ok = [v for v in _receptacle_ratings() if v <= x + 1e-9]
    return ok[-1] if ok else None


def _rec_next(x):
    """The smallest rating at or over x that a multi-outlet receptacle circuit may have (15 A at least)."""
    up = [v for v in _receptacle_ratings() if v >= x - 1e-9]
    return up[0] if up else tables.next_standard_ocpd(x)


def _rec_rating_problem(dev):
    """Why a device of this rating cannot protect a circuit to more than one receptacle, or None when it can."""
    ok = _receptacle_ratings()
    if dev is None or dev > 50 + 1e-9 or any(abs(dev - v) < 1e-9 for v in ok):
        return None
    listed = ", ".join(fmt(v) for v in ok[:-1]) + f", or {fmt(ok[-1])} A"
    if abs(dev - 10) < 1e-9 and tables.active_edition() == 2023:
        return ("A 10 A branch circuit does not supply receptacle outlets (believed to match 210.18 Exception No. 2, "
                f"NEC 2023). A circuit to more than one receptacle is rated {listed}.")
    return (f"A circuit to more than one outlet is rated {listed} (believed to match 210.18); {fmt(dev)} A is not "
            "one of those" + (", and NEC 2017 has no 10 A branch-circuit rating" if abs(dev - 10) < 1e-9 else "")
            + ".")


def _lower(a: str, b: str) -> str:
    """The cooler of two columns."""
    return a if int(a[:2]) <= int(b[:2]) else b


def _largest_device(material, size, usable):
    """(largest device that protects the wire with the next size up, largest at or under usable, small-wire limit)."""
    rs = _ratings()
    down = [x for x in rs if x <= usable + 1e-9]
    at_or_below = down[-1] if down else None
    is_std = any(abs(x - usable) < 1e-9 for x in rs)
    device = (tables.next_standard_ocpd(usable, fuses=True) if (not is_std and usable <= tables.next_size_up_limit())
              else at_or_below)
    lim = tables.small_limit(material, size)
    if lim is not None and device and lim < device:
        device = lim
    if lim is not None and at_or_below and lim < at_or_below:
        at_or_below = lim
    return device, at_or_below, lim


def _solve(material, size, ins, amb_c, ccc, marked, sized=None, device_amps=None, receptacle=None, only60=False,
           cable=None):
    """Every number for one wire. The terminal column follows the device: given, else sized to the load,
    else the largest the wire supports. The wire is held to the cooler of its insulation, its terminals, and
    a cable's own column (NM-B and UF: 60 C). `ccc` here is the count the bundling factor uses."""
    base = tables.ampacity(material, size, ins)
    fa = tables.ambient_correction(amb_c, float(ins[:2]))
    fb = tables.bundling_factor(ccc)
    derated = base * fa * fb
    if device_amps:
        term_dev = device_amps
    elif sized is not None:
        term_dev = _rec_next(sized) if receptacle else tables.next_standard_ocpd(sized)
    else:
        u75 = min(derated, tables.ampacity(material, size, _lower(_lower("75C", ins), cable or "90C")))
        d = _largest_device(material, size, u75)
        term_dev = (_rec_most(d[1]) if receptacle else d[0]) or 15
    term = term_col(term_dev, marked, only60, size)
    col = _lower(term, ins)
    if cable:
        col = _lower(col, cable)
    cap = tables.ampacity(material, size, col)
    usable = min(derated, cap)
    device, at_or_below, lim = _largest_device(material, size, usable)
    allowed = _rec_most(at_or_below) if receptacle else device   # never under 15 A on a receptacle circuit
    if not device_amps and sized is None and allowed:
        term_dev = allowed   # same column either way: 60 C stays 100 A or under, 75 C does not move
    return {"base": base, "fa": fa, "fb": fb, "derated": derated, "term_dev": term_dev, "term": term, "col": col,
            "cap": cap, "usable": usable, "device": device, "at_or_below": at_or_below, "lim": lim,
            "allowed": allowed}


def _passes(s, sized, actual, dev):
    """Condition 1, condition 2, and the wire protected by the device."""
    return (sized <= s["cap"] + 1e-9, actual <= s["derated"] + 1e-9, bool(s["allowed"]) and dev <= s["allowed"])


def _smallest(material, ins, amb_c, ccc, marked, sized, actual, dev, device_amps, receptacle, only60=False,
              cable=None):
    for size in tables.SIZES:
        if size not in tables.TABLES[f"ampacity_{material}"]["values"]:
            continue
        s = _solve(material, size, ins, amb_c, ccc, marked, sized, device_amps, receptacle, only60, cable)
        if all(_passes(s, sized, actual, dev)):
            return size, s
    return None, None


def _all_pass(material, size, ins, amb_c, ccc, marked, sized, actual, device_amps, receptacle, only60, cable):
    """True when every check passes on one set of answers, None when there is nothing to check."""
    s = _solve(material, size, ins, amb_c, ccc, marked, sized, device_amps, receptacle, only60, cable)
    if sized is not None:
        dev = device_amps or s["term_dev"]
        ok = all(_passes(s, sized, actual, dev))
        return ok and (not device_amps or device_amps >= sized - 1e-9)
    if device_amps:
        return bool(s["allowed"]) and device_amps <= s["allowed"] + 1e-9
    return None


# What each open question is, how the good answer reads, and the short form for the picture.
_ASK = {
    "terminals": ("Read the temperature marked on the lugs at both ends, the breaker and the equipment: 60 or 75. "
                  "On a circuit of 100 A and under, or on #1 and smaller wire on any circuit, this used 60 C because "
                  "nobody said the gear is listed and marked for 75 C (believed to match 110.14(C)(1)(a)).",
                  "75 C is marked at both ends", "read both lugs, 60 or 75"),
    "damp": ("Is any foot of the run in a damp location, like a basement wall against the earth, under a canopy, or "
             "a barn? THHW is 90 C only when dry; damp or wet it is 75 C (believed to match Table 310.104(A)). Send "
             "damp_location yes or no.", "the run is dry, not damp", "dry or damp?"),
    "ufuse": ("Which of the four uses Chicago permits for UF cable is this: underground or direct buried, single "
              "conductor installed with the rest of its circuit (300.3), solar PV (690.31), or the leads of heating "
              "cable (424.43)? Chicago does not allow UF for ordinary wiring inside a building (340.10 as amended by "
              "Chicago 14E-3-340). Send chicago_uf_use \"underground\", \"single conductor\", \"pv\", \"heating "
              "cable leads\", or \"other\".", "it is one of the four uses Chicago permits", "which UF use? Chicago"),
    "jacket": ("Read the cable jacket: NM-B has 90 C wire inside, old NM with no B has 60 C wire. Give insulation "
               "NM-B or 60C.", "the jacket says NM-B", "read the jacket: NM-B or old NM"),
    "receptacle": ("Is this a multi-outlet receptacle circuit for cord-and-plug loads? Those do not get the next "
                   "size up (believed to match 240.4(B)(1)). Send multi_outlet_receptacle_circuit yes or no.",
                   "it is not a multi-outlet receptacle circuit", "multi-outlet receptacle circuit?"),
}


@register("wire-derating", "What a wire carries after ambient heat and bundling, capped at the terminals, "
          "checked against a continuous or non-continuous load and the device.", EXAMPLE, TALK)
def wire_derating(inputs: dict) -> Result:
    material = tables.mat(need(inputs, "material", str))
    mat = "Cu" if material == "cu" else "Al"
    size = need(inputs, "size", str).strip()
    ins_raw = need(inputs, "insulation", str)
    local_codes.uses(material=material, size=size, use="current", where="this wire", answer_key="the load")
    if chicago.on() and "NMS" in _ins_key(ins_raw):
        raise ValueError(f"Input 'insulation' is {ins_raw!r}. In the City of Chicago, Type NMS cable shall not be used "
                         "(334.12(B) as amended by Chicago 14E-3-334). Ask what is really there.")
    info = _insulation(ins_raw)
    named = bool(info["names"])
    label = "/".join(info["names"]) if named else info["dry"]
    # wet or dry: decides the column of a wire rated one way dry and another wet (XHHW, THHW, THHN/THWN)
    if inputs.get("wet_location") in (None, ""):
        raise ValueError("Missing input: wet_location. Ask whether any foot of the run is in a wet location: "
                         "outdoors in a pipe, underground, or in a slab on grade, yes or no. Dry and damp are no. "
                         "Do not guess.")
    wet = yes_no(inputs["wet_location"], "wet_location")
    if wet and info["wet"] is None:
        if info.get("nmc"):
            raise ValueError(f"Input 'insulation' is {ins_raw!r} and wet_location is yes. Type NMC is permitted in dry, "
                             "moist, damp, or corrosive locations, not wet ones (believed to match 334.10(B)(1), NEC "
                             "2017; NEC 2023 permits it wet). Ask "
                             "what cable is really there, UF for instance, or whether the run is really wet.")
        if info["cable"]:
            raise ValueError(f"Input 'insulation' is {ins_raw!r} and wet_location is yes. NM cable is not permitted "
                             "in a wet location (believed to match 334.12(B)(4)). Ask what cable is really there, "
                             "UF for instance, or whether the run is really wet.")
        raise ValueError(f"Input 'insulation' is {ins_raw!r} and wet_location is yes. {label} is rated for dry and "
                         "damp locations only (believed to match Table 310.104(A)). Ask the user to read the whole "
                         "marking on the jacket: most THHN is also marked THWN or THWN-2. Give that marking.")
    # damp: asked only where it changes the answer, THHW (75 C damp) and NM (not permitted damp)
    damp = None
    if inputs.get("damp_location") not in (None, ""):
        damp = yes_no(inputs["damp_location"], "damp_location")
    damp_open = not wet and damp is None and info["damp"] != info["dry"]
    if not wet and info["nm"] and damp is None:
        raise ValueError("Missing input: damp_location. NM cable is not permitted in a damp location (believed to "
                         "match 334.12(B)(4)). Ask whether any foot of the run is damp: a basement wall against the "
                         "earth, under a canopy, a barn, yes or no. Do not guess.")
    nm_damp = not wet and info["nm"] and bool(damp)
    ins = ins_best = info["wet"] if wet else info["damp"] if damp else info["dry"]
    col_q = "jacket"
    if info["nm_read"]:
        ins = "60C"          # plain NM: worked as old 60 C wire and as NM-B, and both are checked below
    elif damp_open:
        ins, ins_best, col_q = info["damp"], info["dry"], "damp"   # THHW not said dry or damp: worked at 75 C
    location_open = ins != ins_best      # plain NM, or THHW not said dry or damp, leaves the column open
    cable = info["cable"]
    amb_f = None
    if inputs.get("ambient_c") not in (None, "") and inputs.get("ambient_f") not in (None, ""):
        raise ValueError("Both ambient_c and ambient_f were given. Give one. Ask which one the user read, C or F.")
    if inputs.get("ambient_c") not in (None, ""):
        amb_c = need(inputs, "ambient_c", float, minimum=-40, maximum=90)
        amb_note = f"{fmt(amb_c)} C"
    elif inputs.get("ambient_f") not in (None, ""):
        amb_f = need(inputs, "ambient_f", float, minimum=-40, maximum=194)
        amb_c = (amb_f - 32) * 5 / 9
        amb_note = f"{fmt(amb_f)} F = {amb_c:.1f} C"
    else:
        raise ValueError("Missing input: ambient_c or ambient_f. Ask how hot it gets where the run goes. Do not guess.")
    ccc = need(inputs, "ccc", int, minimum=1, maximum=300)
    if size not in tables.TABLES[f"ampacity_{material}"]["values"]:
        raise ValueError(f"{size} {mat} is not in the ampacity table. Ask the user to confirm the size.")

    # rooftop sun: asked every time, because it can add 33 C to the air
    if inputs.get("rooftop_in_sun") in (None, ""):
        raise ValueError("Missing input: rooftop_in_sun. Ask whether any part of the run is in direct sun on or "
                         "above a roof, yes or no. Do not guess.")
    roof = yes_no(inputs["rooftop_in_sun"], "rooftop_in_sun")
    local_codes.uses(**ins_reader.town_facts(ins_raw), where="this wire", location="outdoors" if roof else None)
    height = None
    if roof or inputs.get("height_above_roof_in") not in (None, ""):
        if roof and inputs.get("height_above_roof_in") in (None, ""):
            raise ValueError("Missing input: height_above_roof_in. The run is on a roof in the sun. Ask how high the "
                             "bottom of the pipe or cable sits above the roof, in inches. Lying on the roof is 0. "
                             "Do not guess.")
        height = need(inputs, "height_above_roof_in", float, minimum=0, maximum=600)
    roof_t = tables.TABLES["rooftop_sun_adder"]["values"]
    adder = 0.0
    if roof:
        if height < roof_t["under_in"] and not info["xhhw2"]:
            adder = float(roof_t["adder_c"])
    amb_air = amb_c
    amb_c = amb_air + adder
    if adder:
        amb_note += f" + {fmt(adder)} C roof sun = {amb_c:.1f} C"

    # bundling: a raceway 24 in or shorter takes no adjustment, so with more than three wires it is asked
    short = None
    if inputs.get("nipple") not in (None, ""):
        short = yes_no(inputs["nipple"], "nipple")
    run_in = None
    if inputs.get("raceway_length_in") not in (None, ""):
        run_in = need(inputs, "raceway_length_in", float, positive=True, maximum=120000)
        by_len = run_in <= tables.TABLES["short_raceway_no_bundling"]["values"]["max_in"] + 1e-9
        if short is not None and short != by_len:
            raise ValueError(f"nipple is {'yes' if short else 'no'} but raceway_length_in is {fmt(run_in)} in. A "
                             "nipple here means 24 inches or shorter. Ask the user which is right.")
        short = by_len
    if ccc > 3 and short is None:
        raise ValueError("Missing input: nipple or raceway_length_in. With more than three current-carrying wires, "
                         "ask whether the only place they run together is a nipple 24 inches or shorter (nipple yes "
                         "or no), or how long they run together in one raceway, in inches. Do not guess.")
    ccc_adj = 3 if (short and ccc > 3) else ccc

    # City of Chicago (14E): wiring methods named in the insulation, and the nine-wire limit
    ch_nm = chicago.on() and "NM-B" in info["names"]
    ch_uf = chicago.on() and bool({"UF", "UF-B"} & set(info["names"]))
    nm_use = uf_use = None
    if ch_nm and inputs.get("chicago_nm_use") not in (None, ""):
        said = " ".join(str(inputs["chicago_nm_use"]).lower().replace("-", " ").replace("&", " and ").split())
        uses = {"temporary": "temporary wiring (590.4(B) and (C))", "temporary wiring": "temporary wiring "
                "(590.4(B) and (C))", "knob and tube extension": "a limited extension to knob-and-tube in an "
                "existing dwelling unit, building of three stories or less", "knob and tube": "a limited extension "
                "to knob-and-tube in an existing dwelling unit, building of three stories or less",
                "k and t extension": "a limited extension to knob-and-tube in an existing dwelling unit, building "
                "of three stories or less"}
        if said not in uses:
            raise ValueError(f"chicago_nm_use is {inputs['chicago_nm_use']!r}. Chicago allows NM for two uses only: "
                             "\"temporary\" or \"knob and tube extension\". If it is neither, leave it off and the "
                             "run fails the Chicago wiring method check.")
        nm_use = uses[said]
    if chicago.on() and inputs.get("chicago_uf_use") not in (None, ""):
        uf_use = chicago_uf_use(inputs["chicago_uf_use"])
        if not ch_uf:
            uf_use = None      # the question is about UF cable only; any other wire ignores it
        elif uf_use == "underground" and not wet:
            raise ValueError("chicago_uf_use is underground and wet_location is no. Underground is a wet location "
                             "(believed to match 300.5(B)). Ask the user and give wet_location yes.")

    if amb_c >= float(ins_best[:2]):
        raise ValueError(f"Ambient {amb_c:.0f} C" + (f" ({fmt(amb_air)} C air plus the {fmt(adder)} C rooftop sun "
                                                    "adder)" if adder else "")
                         + f" is at or above the {ins_best} insulation rating. That wire cannot go there.")

    # terminals: the yes/no inputs, or a 'terminal' column when the user read it off the lug
    marked, only60 = terminal_marking(inputs)
    if inputs.get("terminal") not in (None, ""):
        if str(inputs["terminal"]).strip().upper().replace(" ", "").rstrip("C") == "90":
            raise ValueError(f"Input 'terminal' is {inputs['terminal']!r}. No breaker or lug terminal is rated 90 C. "
                             "Terminals are 60 C or 75 C. 90 C is a wire insulation column. Ask the user to read the "
                             "lug: 60 or 75.")
        named = _col(inputs["terminal"], "terminal", ("60C", "75C"))
        if named == "60C":
            if marked:
                raise ValueError("You gave terminal 60C and also said the terminals are marked 75 C. Ask the user "
                                 "to read the breaker and the lug again.")
            only60 = True
        elif marked is False:
            raise ValueError("You gave terminal 75C and also said the terminals are not marked 75 C. The wire is "
                             "held to the coolest termination on it, so one unmarked end makes it 60 C. Ask the "
                             "user which end says what, and give the cooler one.")
        elif only60:
            raise ValueError(f"You gave terminal {named} and also said the lug is marked 60 C only. Ask the user "
                             "to read the breaker and the lug again.")
        else:
            marked = True
    receptacle = None
    if inputs.get("multi_outlet_receptacle_circuit") not in (None, ""):
        receptacle = yes_no(inputs["multi_outlet_receptacle_circuit"], "multi_outlet_receptacle_circuit")

    # the load: continuous and non-continuous amps, or one load with a continuous yes or no
    cont = nonc = None
    if inputs.get("continuous_amps") not in (None, "") or inputs.get("noncontinuous_amps") not in (None, ""):
        for key, other in (("continuous_amps", "noncontinuous_amps"), ("noncontinuous_amps", "continuous_amps")):
            if inputs.get(key) in (None, ""):
                raise ValueError(f"Missing input: {key}. You gave {other}, so I need both: the amps that run three "
                                 "hours or more, and the rest. If there is none, say 0. Do not guess.")
        cont = need(inputs, "continuous_amps", float, minimum=0, maximum=6000)
        nonc = need(inputs, "noncontinuous_amps", float, minimum=0, maximum=6000)
    elif inputs.get("load_amps") not in (None, ""):
        la = need(inputs, "load_amps", float, minimum=0, maximum=6000)
        if inputs.get("continuous") in (None, ""):
            raise ValueError("Missing input: continuous. Ask whether the load runs three hours or more at a time. "
                             "Do not guess.")
        is_cont = yes_no(inputs["continuous"], "continuous")
        cont, nonc = (la, 0.0) if is_cont else (0.0, la)
    have_load = cont is not None
    device_amps = (need(inputs, "device_amps", float, positive=True, maximum=6000)
                   if inputs.get("device_amps") not in (None, "") else None)
    k = factor()
    sized = k * cont + nonc if have_load else None
    actual = cont + nonc if have_load else None

    r = Result("wire-derating", "Wire derating", inputs, {})
    for t in (f"ampacity_{material}", "bundling_adjustment", "standard_ocpd",
              "standard_fuse_only_ratings", "small_conductor_ocpd_limit" + ("_al" if material == "al" else ""),
              "terminal_temperature_rule", "terminal_60c_wire_sizes", "next_size_up_rule"):
        r.use_table(t)
    if have_load:
        r.use_table("continuous_load_factor")

    s = _solve(material, size, ins, amb_c, ccc_adj, marked, sized, device_amps, receptacle, only60, cable)
    base, fa, fb, derated, term, col, cap, usable = (s[x] for x in ("base", "fa", "fb", "derated", "term", "col",
                                                                     "cap", "usable"))
    device, at_or_below, allowed = s["device"], s["at_or_below"], s["allowed"]

    if named:
        r.use_table("insulation_temperature_column")
        if info.get("nmc"):
            r.use_table("nmc_cable_rule")
        r.use_table("insulation_wet_column")
        dry_t = tables.TABLES["insulation_temperature_column"]["values"]
        wet_t = tables.TABLES["insulation_wet_column"]["values"]
        def wet_word(n):
            return f"{wet_t[n]} wet" if wet_t[n] != "not for wet" else "not for wet"
        said = ", ".join(f"{n} is {dry_t[n]} dry, {wet_word(n)}" if n in dry_t else
                         f"{n} is {info['dry']} dry and damp, not for wet (334.10(B)(1))" for n in info["names"])
        if wet:
            where = "you said wet"
        elif damp:
            where = "you said damp"
        elif damp is False:
            where = "you said dry, not damp"
        elif damp_open:
            where = "dry or damp not said, so worked damp"
        else:
            where = "you said dry or damp"
        r.step("Insulation column", "the column the insulation is rated for where it runs (believed to match "
               "Table 310.104(A))", f"{said}; {where}", f"{ins} column")
        if info.get("dropped"):
            r.step("The cable governs", "a cable name with a wire type in it is the cable: the wire inside never "
                   "loosens the cable's own rule", f"{ins_raw}", f"read as {info['said']} cable; "
                   f"{'/'.join(info['dropped'])} not used")
        if damp_open or info["nm"] or damp:
            r.use_table("insulation_damp_rule")
        if info["nm_read"]:
            r.step("Plain NM worked two ways", "NM with no B can be old cable with 60 C wire, or NM-B with 90 C wire; "
                   "the numbers here are the 60 C case, and the NM-B case is checked too", f"{ins_raw}",
                   "60C column, and NM-B checked")
    if cable:
        r.use_table("cable_ampacity_column")
        r.step("Cable column", "the cable's own rule holds its ampacity to the 60 C column"
               + ("; NM-B's 90 C wire is used for the heat and bundling factors" if ins == "90C" else "")
               + " (believed to match 334.80 for NM-B; 340.80 for UF and UF-B, which start from 60 C as well)",
               f"{label}", f"{cable} column at most")
    if amb_f is not None:
        r.step("Ambient in C", "C = (F - 32) x 5 / 9", f"({fmt(amb_f)} - 32) x 5 / 9", f"{amb_air:.1f} C")
    if roof:
        r.use_table("rooftop_sun_adder")
        line = _inch_words(roof_t["under_in"])
        why_none = ("XHHW-2 is exempt" if info["xhhw2"] and height < roof_t["under_in"] else
                    f"{fmt(height)} in is not under {line} in")
        r.step("Rooftop sun adder", f"in direct sun on or above a roof with the bottom under {line} in above it, add "
               f"{fmt(roof_t['adder_c'])} C to the outdoor air; XHHW-2 is exempt (believed to match 310.15(B)(3)(c))",
               f"{fmt(height)} in above the roof, {label}", f"{fmt(amb_air)} + {fmt(adder)} = {amb_c:.1f} C"
               if adder else f"no adder: {why_none}")
        if not adder and not info["xhhw2"]:
            r.warn(f"The NEC {tables.active_edition()} rule adds the rooftop heat only under {line} inch above the "
                   "roof (7/8 inch in 2017, 3/4 inch in 2023). A pipe higher than that "
                   "still runs hot in the sun, and some cities and later editions handle it differently. Use the "
                   "hottest outdoor temperature the run sees.")
        if adder and not named:
            r.warn("XHHW-2 is exempt from the rooftop adder. If that is the wire, give insulation XHHW-2.")
    if short is not None and ccc > 3:
        r.use_table("short_raceway_no_bundling")
        r.step("Short raceway", "conductors in a raceway 24 in or shorter take no bundling adjustment (believed to "
               "match 310.15(B)(3)(a)(2))", f"{fmt(run_in)} in" if run_in is not None else
               ("you said it is a nipple 24 in or shorter" if short else "you said it is not"),
               "no adjustment" if short else "adjustment applies")
    r.step("Start from the insulation column", f"table ampacity, {ins} column, 30 C, 3 or fewer wires",
           f"{_sz(size)} {mat}", f"{fmt(base)} A")
    worked_c = max(amb_c, tables.AMBIENT_COLDEST_C)
    r.step("Ambient correction", "square root of ((insulation C - ambient C) / (insulation C - 30)), the "
           "equation the code allows in place of its table (believed to match 310.15(B)(2))"
           + (f". The air is {amb_c:.1f} C, colder than the table's coldest row, 10 C or less (believed to match "
              "Table 310.15(B)(1)(1)), so it is worked at 10 C: the equation would keep raising the ampacity past "
              "where the table stops" if amb_c < worked_c else ""),
           f"sqrt(({ins[:2]} - {worked_c:.1f}) / ({ins[:2]} - 30))", f"{fa:.3f}")
    if fa > 1 + 1e-9:
        r.warn(f"The run is colder than 30 C: {amb_c:.1f} C, which is {amb_c * 9 / 5 + 32:.1f} F. So the ambient "
               f"correction of {fa:.3f} raised the ampacity. That only holds if every foot of the run stays that cold "
               "all year. If any of it passes through a warmer space, a boiler room, a ceiling, a roof, use that "
               "temperature. Read the C and the F back to the user: a 30 F typed in as 30 C changes the wire.")
    if chicago.on() and ccc > 3:
        r.use_table("chicago_bundling")
    r.step("Bundling adjustment", "factor for this many current-carrying wires "
           + ("(Chicago's table, 310.15(B)(3)(a) as amended by 14E-3-310: 4 to 6 at 80 percent, 7 to 9 at 70 "
              "percent, and no more than nine in a raceway other than a nipple)" if chicago.on() and ccc > 3 else
              "(believed to match Table 310.15(B)(3)(a))"),
           f"{ccc} wires" + (", together only in 24 in or less" if ccc_adj != ccc else ""), f"{fb:.2f}")
    r.step("Derated ampacity", "table x ambient x bundling", f"{fmt(base)} x {fa:.3f} x {fb:.2f}",
           f"{_amps_beside(derated, actual)} A")
    if have_load:
        r.step("Load sized for the device", f"{k:g} x continuous + non-continuous "
               "(believed to match 210.19(A)(1) and 215.2(A)(1))", f"{k:g} x {fmt(cont)} + {fmt(nonc)}",
               f"{sized:.2f} A")
    if device_amps:
        r.step("Device", "as given", f"{fmt(device_amps)} A", f"{fmt(device_amps)} A")
    elif have_load:
        r.step("Smallest standard device for the load", "next standard rating at or above the sized load",
               f"{sized:.2f} A", f"{s['term_dev']} A")
    why = ("lug marked 60 C only" if only60 else "marked 75 C" if marked else
           "not marked 75 C" if marked is False else "marking not given")
    r.step("Terminal column", TERMINAL_RULE, f"{fmt(s['term_dev'])} A device, {why}", f"{term} column")
    r.step("Column the wire is held to", "the cooler of the insulation column and the terminal column"
           + (", and the cable's own column" if cable else ""),
           f"lower of {ins} and {term}" + (f" and the {cable} cable column" if cable else ""), f"{col} column")
    r.step("Terminal limit", f"the same wire in the {col} column", f"{_sz(size)} {mat} at {col}", f"{fmt(cap)} A")
    r.step("Usable ampacity", "the smaller of derated and terminal limit", f"min({_amps_beside(derated, actual)}, {fmt(cap)})",
           f"{_amps_beside(usable, actual)} A")

    # largest device the wire supports
    r.step("Largest standard device at or under the usable ampacity", "round down, fuse-only ratings counted "
           "(believed to match 240.6(A))", f"{usable:.1f} A", _dname(at_or_below) if at_or_below else "none")
    is_std = any(abs(x - usable) < 1e-9 for x in _ratings())
    nlim = tables.next_size_up_limit()
    if not is_std and usable <= nlim:
        if receptacle:
            r.step("Next size up", "not allowed on a multi-outlet receptacle branch circuit (believed to match "
                   "240.4(B)(1))", "you said it is one", _dname(at_or_below) if at_or_below else "none")
        else:
            r.step("Next size up allowed", f"when the ampacity is not a standard rating, {fmt(nlim)} A or less, and "
                   "not a multi-outlet receptacle circuit (believed to match 240.4(B))", f"{usable:.1f} A",
                   _dname(tables.next_standard_ocpd(usable, fuses=True)))
    if s["lim"] is not None:
        r.step("Small wire limit", "copper #14 on 15 A, #12 on 20 A, #10 on 30 A; aluminum #12 on 15 A, #10 on 25 A "
               "(believed to match 240.4(D))", f"{_sz(size)} {mat}", f"{s['lim']} A at most")

    # the load and the device. Round six: each check computes its own state from its own inputs and keeps it.
    # Worked as given (the numbers shown), the hard way (every open question answered the hard way) and the good
    # way: passes the hard way is PASS; fails the good way is FAIL; between is MARGINAL, naming the questions that
    # clear that check. Nothing downstream overwrites a check because some other check failed.
    carries = None
    protected = None
    smallest = None
    dev = None
    fits = True
    c1 = c2 = True
    rec_hard = True if receptacle is None else receptacle
    unknown = [u for u, open_ in (("terminals", marked is None and not only60), (col_q, location_open),
                                  ("receptacle", receptacle is None)) if open_]

    def solved(goodset):
        return _solve(material, size, ins_best if col_q in goodset else ins, amb_c, ccc_adj,
                      True if "terminals" in goodset else marked, sized, device_amps,
                      receptacle if receptacle is not None else "receptacle" not in goodset, only60, cable)

    def results(sg):
        if have_load:
            return dict(zip(("c1", "c2", "prot"), _passes(sg, sized, actual, dev)))
        return {"prot": bool(sg["allowed"]) and dev <= sg["allowed"] + 1e-9}

    own = {}            # key -> (state, questions)

    def own_state(key):
        hard_r, good_r = results(solved(set())), results(solved(set(unknown)))
        if hard_r[key]:
            return "pass", []
        if not good_r[key]:
            return "fail", []
        return "marginal", [u for u in unknown if results(solved({u}))[key]] or list(unknown)

    def add(key, name, worked_ok, detail):
        st, qs = own_state(key) if key else (("pass", []) if worked_ok else ("fail", []))
        if st == "pass" and not worked_ok:
            st, qs = "marginal", list(unknown)          # never shown as a pass on numbers that fail as worked
        own[key or name] = (st, qs)
        if st == "marginal":
            detail = "MARGINAL. " + " ".join(_ASK[u][0] for u in qs) + " " + detail
        r.check(name, st != "fail", detail)
        r.checks[-1].state = st

    if have_load:
        dev = device_amps or s["term_dev"]
        c1, c2, protected = _passes(s, sized, actual, dev)
        add("c1", f"Condition 1: {k:g} x continuous + non-continuous against the {col} limit", c1,
            "{} A against {} A, before derating. ".format(*_vs(sized, cap, f"{sized:.1f}", fmt(cap)))
            + ("Good." if c1 else "Too small at the lug or for the insulation."))
        add("c2", "Condition 2: the actual load against the derated ampacity", c2,
            "{} A against {} A. ".format(*_vs(actual, derated, fmt(actual), f"{derated:.1f}"))
            + ("Good." if c2 else "Too small after derating."))
        if device_amps:
            fits = device_amps >= sized - 1e-9
            add(None, f"The load fits the {fmt(device_amps)} A device", fits,
                f"Device has to be at least {sized:.1f} A." + ("" if fits else " Too small for the load."))
    elif device_amps:
        dev = device_amps
        protected = bool(allowed) and dev <= allowed + 1e-9
    if dev is not None:
        add("prot", f"The wire is protected by the {fmt(dev)} A device", protected,
            f"This wire allows {_dname(allowed)} at most." if allowed else "This wire allows no standard device.")
        if protected and receptacle is None and at_or_below is not None and dev > at_or_below + 1e-9:
            r.warn(f"The {fmt(dev)} A device passes only because the next size up is allowed: the wire is good for "
                   f"{usable:.1f} A. A multi-outlet receptacle branch circuit does not get the next size up "
                   "(believed to match 240.4(B)(1)), and there this wire stops at "
                   + (_dname(_rec_most(at_or_below)) if _rec_most(at_or_below) else "no rating a receptacle circuit "
                      "may have") + ". Ask if this feeds more than one receptacle and run it again with "
                   "multi_outlet_receptacle_circuit yes or no.")
    if allowed is not None and _fuse_only(allowed):
        r.warn(f"The largest device this wire allows is {article(_dname(allowed))}. "
               + ("No standard breaker is that small; the smallest is 15 A, and a 15 A breaker does not protect "
                  "this wire." if allowed < 15 else f"{fmt(allowed)} A is a fuse rating only; no standard breaker "
                                                    f"is {fmt(allowed)} A.")
               + " (believed to match 240.6(A))")

    # what failed as worked (the numbers shown), and what failed for certain (that check's own state is FAIL)
    worked_failures = []
    if have_load and not c1:
        ls_, lc = _vs(sized, cap, f"{sized:.1f}", fmt(cap))
        worked_failures.append(("terminals", f"{ls_} A sized load is over the {lc} A {col} limit at the "
                                             "terminals or the insulation",
                                f"{ls_} A sized load over the {lc} A {col} limit", "c1"))
    if have_load and not c2:
        la, ld = _vs(actual, derated, fmt(actual), f"{derated:.1f}")
        worked_failures.append(("load", f"the {la} A load is over the {ld} A derated ampacity",
                                f"{la} A load over the {ld} A derated", "c2"))
    if have_load and not fits:
        worked_failures.append(("device", f"the {fmt(device_amps)} A device is under the {sized:.1f} A the load "
                                          "sizes to", f"{fmt(device_amps)} A device under the {sized:.1f} A sized "
                                                      "load", f"The load fits the {fmt(device_amps)} A device"))
    if dev is not None and not protected:
        if allowed:
            worked_failures.append(("protection", f"the {fmt(dev)} A device is over the {_dname(allowed)} this wire "
                                                  "allows", f"{fmt(dev)} A device over the {_dname(allowed)} this "
                                                            "wire allows", "prot"))
        else:
            worked_failures.append(("protection", f"the {fmt(dev)} A device is too big; this wire allows no "
                                                  "standard device", f"{fmt(dev)} A device, and this wire allows "
                                                                     "none", "prot"))
    # Said to be a receptacle circuit: any rating 210.18 does not give one fails. Not said: only a device under
    # 15 A (10 A in 2023, a fuse in 2017) turns on the question, so it is MARGINAL until it is answered.
    rec_bad = (_rec_rating_problem(dev) if receptacle or (receptacle is None and dev is not None and dev < 15 - 1e-9)
               else None)
    if rec_bad:
        r.use_table("multi_outlet_branch_ratings")
        rec_name = f"{article(fmt(dev), cap=True)} A device on a multi-outlet receptacle circuit"
        if receptacle:
            own["rec_rating"] = ("fail", [])
            r.check(rec_name, False, rec_bad + " No wire fixes that: use a device rated for it.")
            worked_failures.append(("rating", f"{fmt(dev)} A is not a rating for a circuit to more than one "
                                              "receptacle", f"{fmt(dev)} A on a receptacle circuit", "rec_rating"))
        else:
            own["rec_rating"] = ("marginal", ["receptacle"])
            r.check(rec_name, True, "MARGINAL. " + _ASK["receptacle"][0] + " " + rec_bad)
        r.checks[-1].state = own["rec_rating"][0]
    failures = [f[:3] for f in worked_failures if own.get(f[3], ("fail",))[0] == "fail"]
    worked_failures = [f[:3] for f in worked_failures]
    ch_checks, ch_block, ch_open = [], False, False   # (name, state, detail)
    if chicago.on() and ccc > 3:
        most = tables.TABLES["chicago_bundling"]["values"]["most in a raceway other than a nipple"]
        over = ccc > most and not short
        ch_checks.append(("No more than nine current-carrying wires in a raceway in Chicago", "fail" if over else
                          "pass", (f"{ccc} current-carrying wires in one raceway longer than a nipple. Chicago allows "
                                   f"no more than {most} in a raceway other than a nipple (310.15(B)(3)(a) as amended "
                                   "by 14E-3-310). Split the wires into more pipes.") if over else
                          f"{ccc} wires" + (", in a nipple" if ccc > most else f", {most} or fewer") + ". Good."))
        if over:
            failures.insert(0, ("chicago", f"{ccc} current-carrying wires in one raceway, and Chicago allows no more "
                                           f"than {most} outside a nipple (310.15(B)(3)(a) as amended); split them "
                                           "into more pipes", f"{ccc} wires in a pipe, Chicago allows {most}"))
    if ch_nm:
        r.use_table("chicago_wiring_methods")
        words = tables.TABLES["chicago_wiring_methods"]["values"]["NM"]
        if nm_use:
            ch_checks.append(("Wiring method in Chicago", "pass", f"NM used for {nm_use}, one of the two uses "
                              f"Chicago permits. Chicago: NM is {words}."))
            r.warn(f"In Chicago, NM is allowed only for temporary wiring and limited knob-and-tube extensions. This "
                   f"run is {nm_use}.")
        else:
            ch_checks.append(("Wiring method in Chicago", "fail", f"NM cable in the City of Chicago: {words}. If this "
                              "is one of those two uses, send chicago_nm_use \"temporary\" or \"knob and tube "
                              "extension\". Otherwise run it in a raceway."))
            failures.insert(0, ("chicago", f"NM cable in Chicago is {words}",
                                "NM cable, not allowed in Chicago"))
    if ch_uf:
        r.use_table("chicago_wiring_methods")
        words = tables.TABLES["chicago_wiring_methods"]["values"]["UF"]
        if uf_use == "other":
            ch_checks.append(("Wiring method in Chicago", "fail", f"UF cable for a use Chicago does not permit. UF is "
                              f"{words}. Run it in a raceway with building wire."))
            failures.insert(0, ("chicago", f"UF cable for a use Chicago does not permit; UF there is {words}",
                                "UF for this use, not allowed in Chicago"))
        elif uf_use:
            ch_checks.append(("Wiring method in Chicago", "pass", f"UF used {UF_USES[uf_use]}, one of the four uses "
                              f"Chicago permits. Chicago: UF is {words}."))
        else:
            ch_open = True
            ch_checks.append(("Wiring method in Chicago", "marginal", f"MARGINAL. {_ASK['ufuse'][0]}"))
    if nm_damp:
        ch_checks.append(("NM cable in a damp location", "fail", "NM cable is not permitted in a damp location "
                          "(believed to match 334.12(B)(4)). Run it as UF, or as wire in a raceway rated for the "
                          "location."))
        failures.insert(0, ("damp", "NM cable is not permitted in a damp location (334.12(B)(4)); run UF or wire in "
                                    "a raceway", "NM cable in a damp location"))
    ch_block = any(st == "fail" for _, st, _ in ch_checks)

    # The run's state is the worst of the checks' own states; it is read from them, never written back to them.
    states = [st for st, _ in own.values()] + [st for _, st, _ in ch_checks]
    state = ("fail" if "fail" in states else "marginal" if "marginal" in states else
             "pass" if dev is not None else None)
    open_qs = []
    for st, qs in own.values():
        if st == "marginal":
            open_qs += [u for u in qs if u not in open_qs]
    ask = " ".join(_ASK[u][0] for u in open_qs)
    also_ask = [ask] if (state == "fail" and open_qs) else []
    if state == "marginal" and open_qs:
        r.step("Worked both ways", "every open question answered the hard way, then the good way, check by check",
               "open: " + ", ".join(_ASK[u][2] for u in open_qs),
               "fails the hard way, passes the good way: MARGINAL")
    if ch_open and state != "fail":
        if not open_qs:
            r.step("Worked both ways", "every open question answered the hard way, then the good way",
                   "open: " + _ASK["ufuse"][2], "the numbers pass; Chicago's question is open: MARGINAL")
        state = "marginal"
        open_qs = open_qs + ["ufuse"]
        ask = " ".join(_ASK[u][0] for u in open_qs)
    for name, st, detail in ch_checks:
        r.check(name, st != "fail", detail)
    if info["nm_read"]:
        if state in ("pass", "fail"):
            r.warn(f"Plain NM was worked as old 60 C wire and as NM-B, and the answer is {state.upper()} both ways.")
        elif state is None:
            r.warn("Plain NM: these numbers are for old NM with 60 C wire. NM-B carries more. Read the jacket and "
                   "give NM-B or 60C.")
    if have_load:
        carries = state == "pass"
        if not fits:
            r.warn(f"The {fmt(device_amps)} A device is smaller than the {sized:.1f} A the load sizes to. "
                   "Fix the device first; no wire fixes that.")
        elif not carries and not ((ch_block or rec_bad) and all(f[0] in ("chicago", "damp", "rating")
                                                                 for f in failures)):
            smallest, ss = _smallest(material, ins, amb_c, ccc_adj, marked, sized, actual, dev, device_amps,
                                     rec_hard, only60, cable)
            if smallest:
                r.step("Smallest wire that passes all of it here, every way", "first size that meets both conditions "
                       f"and is protected by the {fmt(dev)} A device, with every open question answered the hard way",
                       f"{_sz(smallest)} {mat}: {fmt(ss['base'])} x {fa:.3f} x {fb:.2f} = {ss['derated']:.1f} A, "
                       f"{ss['col']} limit {fmt(ss['cap'])} A", f"{_sz(smallest)} {mat}")
            else:
                r.warn("No single wire in the table carries this load under these conditions. Run parallel sets.")

    if only60:
        r.warn("Terminals taken as 60 C because you said the lug is marked 60 C only.")
    elif term == "60C" and marked is None:
        if have_load:
            ref = size if carries else smallest
            s75 = _smallest(material, ins, amb_c, ccc_adj, True, sized, actual, dev, device_amps, rec_hard,
                            False, cable)[0]
            better = (f"With the breaker and the gear both marked 75 C, {_sz(s75)} {mat} would do."
                      if s75 and ref and tables.size_index(s75) < tables.size_index(ref)
                      else "Marked 75 C terminals would not get a smaller wire on this load.")
        else:
            s75 = _solve(material, size, ins, amb_c, ccc_adj, True, sized, device_amps, receptacle, False, cable)
            better = (f"With the breaker and the gear both marked 75 C, this wire is good for {s75['usable']:.1f} A."
                      if s75["usable"] > usable + 1e-9 else "Marked 75 C terminals would not change this wire.")
        why60 = (f"the device is {fmt(s['term_dev'])} A, 100 A or under" if s["term_dev"] <= 100 else
                 f"{_sz(size)} is #1 or smaller, and a terminal made for #14 through #1 is a 60 C terminal on any "
                 "circuit")
        r.warn(f"Terminals taken as 60 C because {why60}, and you did not say the gear is marked 75 C, listed and "
               f"identified for it (believed to match 110.14(C)(1)(a)). {better} Read the breaker and the panel label.")
    if col != term and not (cable and col == cable and _lower(term, ins) == term):
        r.warn(f"The insulation is {ins}, cooler than the {term} terminals, so the {ins} column governs at the lug "
               "too.")
    if cable and col == cable and col != term:
        r.warn(f"{label} cable is held to its {cable} number by its own rule, whatever the lugs are marked.")
    if ccc > 3:
        r.warn("Count every wire that carries current, and count the spares too: the table's count includes spare "
               "wires (believed to match the note to Table 310.15(B)(3)(a)). A neutral that carries only the "
               "unbalance does not count, and neither do wires that can never be on at the same time. A neutral does count when the circuit is two phase wires and a neutral off a three-phase wye "
               "(believed to match 310.15(B)(5)(b)), and when most of the load is computers or LED drivers on a "
               "wye (believed to match 310.15(B)(5)(c)). The count moves the answer the most.")
    if not named:
        r.warn("Cable such as NM and UF is held to its 60 C number by its own rules. You gave a column, so no cable "
               "limit was applied. If this is cable, give the cable name as the insulation: NM-B, Romex, or UF.")
    r.warn("Only the air temperature you gave" + (" and the rooftop sun adder are" if roof else " is")
           + " counted. A run past a boiler, a steam line, or an oven runs hotter: use the hottest temperature along "
             "the run.")
    r.warn("This is ampacity only. Voltage drop is a separate check. Run voltage-drop on long runs.")

    r.answer = {}
    good = " and ".join(_ASK[u][1] for u in open_qs)
    if state == "marginal":
        rec_most = _rec_most(at_or_below)
        as_worked = ("; ".join(f[1] for f in worked_failures) if worked_failures else
                     f"the {_dname(dev)}" + ("" if _fuse_only(dev) else " device") + f" passes, but {fmt(dev)} A is "
                     "not a rating for a circuit to more than one receptacle" if rec_bad else
                     f"the {_dname(dev)} device passes only on the next size up, and on a multi-outlet receptacle "
                     "circuit this wire stops at " + (_dname(rec_most) if rec_most else "no standard device")
                     if "receptacle" in open_qs else "every number passes, and Chicago allows UF only for four uses")
    if have_load:
        if carries:
            r.answer["the load"] = f"carries it on {article(_dname(dev))}" + ("" if _fuse_only(dev) else " device")
        elif state == "marginal":
            r.answer["the load"] = (f"MARGINAL. {ask} As worked, {as_worked}. If {good}, it would carry it on "
                                    f"{article(_dname(dev))}" + ("" if _fuse_only(dev) else " device")
                                    + (f". Smallest wire that passes every way is {_sz(smallest)} {mat}"
                                       if smallest else ""))
        else:
            kinds = {f[0] for f in failures}
            lead = ("not allowed in a damp location: " if "damp" in kinds else
                    "not allowed in Chicago: " if "chicago" in kinds else
                    "not a rating for a receptacle circuit: " if "rating" in kinds else
                    "does not carry it: " if kinds & {"load", "terminals"} else
                    "the device is too small: " if "device" in kinds else "not protected: ")
            r.answer["the load"] = lead + "; ".join(f[1] for f in failures) + (
                f". Smallest wire that passes all of it is {_sz(smallest)} {mat}" if smallest else "") + (
                f". Also MARGINAL: {also_ask[0]}" if also_ask else "")
    elif device_amps and (ch_block or (rec_bad and receptacle)):
        r.answer["the device"] = (("not allowed in a damp location: " if nm_damp else "not allowed in Chicago: "
                                   if ch_block else "not a rating for a receptacle circuit: ")
                                  + "; ".join(f[1] for f in failures))
    elif device_amps:
        r.answer["the device"] = (
            f"MARGINAL. {ask} As worked, {as_worked}. If {good}, {fmt(device_amps)} A would be within what this wire "
            "allows" if state == "marginal" else
            f"{fmt(device_amps)} A is within the {_dname(allowed)} this wire allows" if protected
            else f"{fmt(device_amps)} A is over the {_dname(allowed)} this wire allows" if allowed
            else f"{fmt(device_amps)} A; this wire allows no standard device")
    rec_most = _rec_most(at_or_below)
    if receptacle:
        largest = (f"{_dname(allowed)} on a multi-outlet receptacle circuit" if allowed
                   else "none: a multi-outlet receptacle circuit is rated 15 A at least, more than this wire allows")
    else:
        largest = ((_dname(device) if device else "under the smallest standard rating")
                   + ((f" ({_dname(rec_most)} on a multi-outlet receptacle circuit)" if rec_most else
                       " (none on a multi-outlet receptacle circuit, which is rated 15 A at least)")
                      if receptacle is None and device and rec_most != device
                      and (at_or_below != device or device < 15 - 1e-9) else ""))
    r.answer.update({
        "usable ampacity": f"{_amps_beside(usable, actual)} A",
        "largest device": largest,
        "derated": f"{fmt(base)} x {fa:.3f} x {fb:.2f} = {_amps_beside(derated, actual)} A",
        "terminal limit": f"{fmt(cap)} A at {col}",
    })
    if nm_damp and dev is None:
        r.answer = dict([("wiring method", "; ".join(f[1] for f in failures if f[0] == "damp"))]
                        + list(r.answer.items()))
    ch_fail = any(f[0] == "chicago" for f in failures)
    if (ch_fail or ch_open) and dev is None:
        r.answer = dict([("wiring method in Chicago", "; ".join(f[1] for f in failures if f[0] == "chicago")
                          if ch_fail else f"MARGINAL. {_ASK['ufuse'][0]}")] + list(r.answer.items()))
    if ch_uf and uf_use and uf_use != "other":
        r.answer["wiring method in Chicago"] = (f"UF used {UF_USES[uf_use]}, one of the four uses Chicago permits "
                                                "(340.10 as amended)")
    if have_load:
        r.answer["sized load"] = f"{sized:.1f} A ({k:g} x {fmt(cont)} + {fmt(nonc)})"
    if smallest:
        r.answer["smallest wire for the load"] = f"{_sz(smallest)} {mat}"
        if have_load and carries and str(smallest) == str(size):
            pass                       # the smallest that carries it is the user's own wire: nothing to compare
        elif have_load and carries:    # the user's wire carries it: the smallest that would is a comparison
            local_codes.table_value(r, "smallest wire for the load", "the smallest wire that would carry it",
                                    f"the {_sz(size)} {mat} you gave is the wire checked")
        else:                          # the user's falls short: the answer's smallest wire is a recommendation
            local_codes.uses(size=smallest, material=material, offer=True, where="the wire to pull",
                             answer_key="smallest wire for the load")

    # the picture's verdict: every path with a check gets one, named for what failed or what is open
    verdict = None
    if state == "marginal":
        text = (worked_failures[0][2] if worked_failures else f"{_dname(dev)} only on the next size up" if dev is not None
                else "UF cable")
        qs = ", ".join(_ASK[u][2] for u in open_qs)
        if len(text) + len(qs) > 88:   # keep the tag inside the picture; the worksheet names each question
            qs = f"{len(open_qs)} questions open" if len(open_qs) > 1 else qs
        verdict = ("marginal", text + "; " + qs)
    elif ch_block:
        verdict = ("fail", failures[0][2] + (f", and {len(failures) - 1} more" if len(failures) > 1 else ""))
    elif have_load and carries:
        verdict = ("pass", f"carries the {fmt(actual)} A load on {article(_dname(dev))}"
                   + ("" if _fuse_only(dev) else " device"))
    elif dev is not None and not have_load and protected:
        verdict = ("pass", f"{fmt(dev)} A device is within the {_dname(allowed)} this wire allows")
    elif failures:
        text = failures[0][2]
        if len(failures) > 1:
            text += f", and {len(failures) - 1} more"
        verdict = ("fail", text)
    r.figure_svg = _figure(size, mat, ins, col, amb_note, ccc, base, fa, fb, derated, cap, usable, allowed,
                           device_amps, actual, sized, verdict)
    return r


def _figure(size, mat, ins, term, amb, ccc, base, fa, fb, derated, cap, usable, allowed, his, load, sized,
            verdict) -> str:
    c = svg.Canvas(900, 560, "Wire derating", f"{_sz(size)} {mat}, {ins} insulation, {amb}, {ccc} current-carrying")
    x_lab, x0, w = 40, 330, 400
    top = max(base, cap, usable, float(allowed or 0), float(his or 0), float(load or 0), float(sized or 0))
    px = w / top
    rows = [
        (f"Table, {ins} column", base, svg.SECONDARY, False),
        (f"x {fa:.3f} for {amb.split(' = ')[-1]} ambient", base * fa, svg.MUTED, False),
        (f"x {fb:.2f} for {ccc} wires together", derated, svg.MUTED, False),
        (f"Terminal limit, {term} column", cap, svg.STEEL, False),
        ("Usable", usable, svg.ACCENT, True),
    ]
    y = 110
    for label, val, col, strong in rows:
        c.text(x_lab, y + 21, label, 14 if strong else 13.5, svg.INK, "start", "700" if strong else "500")
        c.rect(x0, y, w, 30, svg.BG, svg.BORDER, 1, rx=4)
        c.rect(x0, y, val * px, 30, col, "none", 0, rx=4)
        c.text(x0 + w + 12, y + 21, f"{val:.1f} A", 14 if strong else 13.5, svg.ACCENT if strong else svg.INK,
               "start", "700" if strong else "600")
        y += 52
    # y is now 370. Device lines run down the bars; each label sits on its own line under them.
    marks = []
    if his and allowed and abs(his - allowed) < 1e-9:
        marks.append((his, f"your {_dname(his)} device, the largest this wire allows", svg.INK, ""))
    else:
        if allowed:
            marks.append((allowed, f"largest this wire allows: {_dname(allowed)}", svg.INK, "5 4"))
        if his:
            over = allowed is None or his > allowed + 1e-9
            red = over and verdict is not None and verdict[0] == "fail"   # red only for a failure
            marks.append((his, f"your {fmt(his)} A device", svg.RISK if red else svg.INK, "2 3"))
    for i, (amps, label, colr, dash) in enumerate(marks):
        dx = x0 + amps * px
        c.line(dx, 104, dx, y - 16, colr, 1.8, dash)
        ly = y + 2 + i * 26
        anchor = "end" if dx > x0 + w - 120 else "middle"
        c.text(dx + (6 if anchor == "end" else 0), ly, label, 12.5, colr, anchor, "600")
    c.tag(x_lab, 436, f"Usable {_amps_beside(usable, load)} A   Largest device " + (_dname(allowed) if allowed else "none standard"),
          anchor="start", size=15)
    if verdict is not None and verdict[0] == "marginal":
        c.tag(x_lab, 476, "MARGINAL  " + verdict[1], svg.BG, svg.SECONDARY, svg.INK, 14, anchor="start")
    elif verdict is not None:
        c.verdict(x_lab, 476, verdict[0] == "pass", verdict[1])
    if load is not None:
        s1, s2 = _vs(sized, cap, f"{sized:.1f}", fmt(cap))
        a1, a2 = _vs(load, derated, fmt(load), f"{derated:.1f}")
        c.text(x_lab, 508, f"Sized for the device: {s1} A against {s2} A at the {term} lug. "
               f"Actual {a1} A against {a2} A derated.", 13, svg.SECONDARY)
    c.caption("Each bar is the ampacity after one more step. The shortest one governs.")
    return c.render()
