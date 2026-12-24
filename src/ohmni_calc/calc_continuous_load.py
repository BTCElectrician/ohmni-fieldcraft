"""Continuous load: the smallest device for a load that runs three hours or more, and when a circuit has to split."""
from __future__ import annotations

import math

from . import chicago, methods, svg, tables
from . import local_codes
from . import core
from .calc_power import current_from_kva, input_kva, power_factor_input
from .core import Result, edge_pct, fmt, need, register, article

tables.TABLES.setdefault("continuous_load_factor", {
    "basis": "rule",
    "believed_to_match": "210.19(A)(1), 210.20(A), 215.2(A)(1), 215.3: the continuous load counts at 125 percent, "
                         "plus 100 percent of the noncontinuous load, for the device and the wire; 100 percent where "
                         "the assembly with its device is listed for 100 percent operation. The wire also has to carry "
                         "the load after correction and adjustment (210.19(A)(1)(b), 215.2(A)(1)(b)), and a grounded "
                         "conductor not landed on a device may be sized at 100 percent (215.2(A)(1) Exception No. 3)",
    "values": {"continuous multiplier": 1.25, "listed 100 percent multiplier": 1.0},
})
tables.TABLES.setdefault("multi_outlet_branch_ratings", {
    "basis": "rule",
    "believed_to_match": "210.18 in the 2017 code and later (210.3 in 2014 and earlier): a branch circuit to more than one outlet "
                         "is rated 15, 20, 30, 40, or 50 A; 210.23(B) and (C) limit what a 30, 40, or 50 A one may "
                         "feed, and over 50 A it feeds only nonlighting outlets on industrial premises with qualified "
                         "maintenance. 210.23(A) also limits 15 and 20 A ones: one cord-and-plug item at most 80 "
                         "percent of the rating, fastened-in-place equipment at most 50 percent when lighting or "
                         "other loads are on it too. The limited list below is the 30, 40 and 50 A ones",
    "values": {"ratings": [15, 20, 30, 40, 50], "limited ratings": [30, 40, 50]},
})
tables.TABLES.setdefault("terminal_60c_wire_sizes", {
    "basis": "rule",
    "believed_to_match": "110.14(C)(1)(a): the 60 C rule covers circuits rated 100 A or less OR terminals marked for "
                         "#14 through #1, unless the equipment is listed and identified for use with the higher "
                         "rated wire. So #1 and smaller is taken at 60 C on a circuit of any rating unless the gear "
                         "is said to be marked 75 C. A motor marked design letter B, C or D may also use 75 C wire "
                         "(110.14(C)(1)(a)(4)); only motor-circuit reads that",
    "values": {"largest 60 C size": "1"},
})

EXAMPLE = {
    "count": 42,
    "amps_each": 0.35,
    "noncontinuous_amps": 0,
    "circuit_amps": 20,
    "material": "cu",
    "wiring_method": "raceway",
    "feeds": "more than one outlet",
}

TALK = [
    "What's on the circuit? Give me how many (a whole count) and the amps of each, in amps, or the total "
    "continuous amps. For lighting give the driver input amps, or its VA, or its electrical input watts with "
    "the total power factor and voltage across the driver.",
    "Anything on it that does not run three hours at a time? How many amps of that? If there is none, say none. "
    "I need an answer here, zero counts.",
    "What size breaker is the circuit, in amps, if you already know?",
    "What does the circuit feed: one load, more than one outlet, or a feeder to a panel? I need this every time "
    "you give me total amps.",
    "Is that non-continuous load on every circuit, or does it sit on one of them? (Only when it has to split.)",
    "Copper or aluminum for the wire? I need to hear it.",
    "Wires in a raceway or MC cable, or NM, Romex, or UF cable?",
    "Are the breaker and its enclosure both listed for 100 percent continuous duty? Most are not. Read the label. "
    "If you have not read it and the load fits only at 100 percent, the answer is MARGINAL until you do.",
    "Are the breaker and the panel marked 75 C? On 100 amps and under I use the 60 C column unless they are. "
    "Over 100 amps I use 75 C unless you tell me the lug says 60 C only. Read me the number on the lug: 60 or 75.",
]


def factor() -> float:
    """The continuous-load multiplier, read from the table so it carries the unverified flag."""
    return float(tables.lookup("continuous_load_factor", "continuous multiplier"))


def yes_no(v, name="terminals_marked_75c") -> bool:
    """True or false from a real yes or no, or the words 'marked' and 'not marked'. A number is refused:
    a 1 or a 60 there was meant for something else. Everything else goes through core.yes_no."""
    if isinstance(v, str) and v.strip().lower() in ("marked", "not marked"):
        return v.strip().lower() == "marked"
    return core.yes_no(v, name)


def _lug_temp(v):
    """60 or 75 when the user gave the marking as a temperature (60, "60", "60C", "60 C", 75, "75C"), else None.
    Any other number is refused: a terminal is marked 60 C or 75 C, and a 90 or a 1 there is a question."""
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        num = float(v)
    else:
        s = str(v).strip().lower().replace(" ", "").replace("degrees", "").replace("deg", "")
        s = s[:-1] if s.endswith("c") else s
        try:
            num = float(s)
        except ValueError:
            return None
    if num == 60:
        return 60
    if num == 75:
        return 75
    raise ValueError(f"Input 'terminals_marked_75c' is {v!r}. Give yes or no, or the temperature on the lug: 60 for "
                     "60 C only, 75 for 75 C. Ask the user to read the breaker and the lug.")


def terminal_marking(inputs: dict) -> tuple:
    """(marked 75 C: None when the user did not say, else True or False; lug marked 60 C only: True or False).

    terminals_marked_75c takes yes or no, or the temperature off the lug. 60, "60", and "60C" all mean the lug
    is marked 60 C only. 75, "75", and "75C" mean marked 75 C. Any other number stops the run."""
    v = inputs.get("terminals_marked_75c")
    marked, only60 = None, False
    if v not in (None, ""):
        both = isinstance(v, str) and v.strip().upper().replace(" ", "").replace("C", "").replace("\u00b0", "") in (
            "60/75", "75/60")
        temp = 75 if both else _lug_temp(v)   # a lug marked 60/75 C takes 75 C wire, the usual breaker marking
        if temp == 60:
            marked, only60 = False, True
        elif temp == 75:
            marked = True
        else:
            marked = yes_no(v)
    w = inputs.get("terminals_marked_60c_only")
    if w not in (None, ""):
        words = ("true", "yes", "y", "false", "no", "n", "marked", "not marked")
        if not isinstance(w, bool) and str(w).strip().lower() not in words:
            raise ValueError(f"Input 'terminals_marked_60c_only' should be yes or no, got {w!r}. Ask the user.")
        only60 = yes_no(w, "terminals_marked_60c_only") or only60
    if only60 and marked:
        raise ValueError("The terminals cannot be both marked 75 C and marked 60 C only. Ask the user to read the "
                         "breaker and the lug again.")
    return marked, bool(only60)


def marked_75c(inputs: dict):
    """None when the user did not say, else True or False. For calculators that only take the 75 C yes or no.
    A lug marked 60 C only reads as not marked 75 C here; use terminal_marking to hold it to 60 C."""
    return terminal_marking({"terminals_marked_75c": inputs.get("terminals_marked_75c")})[0]


def small_wire_60c(size: str) -> bool:
    """True for #14 through #1: a terminal for those sizes is 60 C on any circuit unless the gear is listed and
    marked for 75 C (believed to match 110.14(C)(1)(a)). It decides the column, through term_col."""
    largest = tables.lookup("terminal_60c_wire_sizes", "largest 60 C size")
    return tables.size_index(size) <= tables.size_index(largest)


TERMINAL_RULE = ("100 A and under, or #1 and smaller wire on any circuit: 60 C unless the breaker and the gear are "
                 "listed and marked 75 C. Over 100 A on 1/0 and up: 75 C. A lug marked 60 C only is 60 C on any "
                 "circuit (believed to match 110.14(C)(1))")


def term_col(device: float, marked, only60: bool = False, size=None) -> str:
    """Terminal column for this device and wire. 100 A and under is 60 C unless marked 75 C; #1 and smaller is 60 C
    on any circuit unless marked 75 C, because its terminal is made for #14 through #1; over 100 A on 1/0 and up is
    75 C; a lug marked 60 C only is 60 C. Give the size wherever there is one."""
    if only60:
        return "60C"
    return tables.terminal_column(device, bool(marked), size)


def _sz(size: str) -> str:
    s = str(size)
    if s.isdigit() and int(s) >= 250:
        return f"{s} kcmil"
    return s if "/" in s else f"#{s}"


def _ratings() -> list:
    return tables.TABLES["standard_ocpd"]["values"]["ratings"]


def _all_ratings() -> list:
    """Every standard rating, the fuse-only ones (1, 3, 6, 10, 601 A) included."""
    return sorted(set(_ratings()) | set(tables.fuse_only_ratings()))


def _wire_for(material: str, device: float, min_amps: float, marked, only60: bool = False):
    """Smallest wire with ampacity at least min_amps that the device protects (240.4(B) and (D) as believed).
    Returns (size, ampacity, column, leans on next size up) or Nones."""
    t = tables.TABLES["ampacity_" + material]
    for size in tables.SIZES:
        if size not in t["values"]:
            continue
        col = term_col(device, marked, only60, size)
        amp = t["values"][size][t["columns"].index(col)]
        lim = tables.small_limit(material, size)
        if amp < min_amps - 1e-9 or (lim is not None and lim < device):
            continue
        if amp >= device - 1e-9:
            return size, amp, col, False
        # the next size up counts the fuse-only ratings too (believed to match 240.6(A)): a 601 A fuse sits
        # between 600 and 700, and a wire that reaches it gets no 700 A device
        if (device <= tables.next_size_up_limit() and amp not in _all_ratings()
                and tables.next_standard_ocpd(amp, fuses=True) >= device):
            return size, amp, col, True
    return None, None, None, False




def _word(v) -> str:
    s = str(v).strip().lower()
    for ch in " -_./,()'\"":
        s = s.replace(ch, "")
    return s


def wiring_method(v):
    """'raceway' (conductors in a raceway, or MC cable), 'cable' (NM or UF, held to 60 C), 'ac' (AC cable, 60 C
    only through thermal insulation), or None when the user did not say. The word is read by the pack's one reader,
    methods.resolve, which refuses a word it does not know; the column is picked here from the kind."""
    if v in (None, ""):
        return None
    m = methods.resolve(v, "wiring_method")
    if m.kind in ("NM", "UF", "NMX"):
        return "cable"
    if m.kind == "AC":
        return {True: "cable", False: "raceway"}.get(m.in_insulation, "ac")
    if m.kind == "SE":
        raise ValueError(f"Input 'wiring_method' is {v!r}. SE and SER cable inside a building have their own "
                         "ampacity rule, and this calculator does not take it. Size it with wire-derating, or say "
                         "raceway or NM.")
    if m.kind in ("TRAY", "BURIAL", "AIR", "OVERHEAD"):
        raise ValueError(f"Input 'wiring_method' is {v!r}, and I cannot place it. Say raceway (conduit, EMT, or MC "
                         "cable), NM (Romex), UF, or AC cable. Ask the user what the wire runs in.")
    return "raceway"


_NM_USES = {"temporary": "temporary", "temporarywiring": "temporary", "temp": "temporary",
            "knobandtubeextension": "knob and tube extension", "knobandtube": "knob and tube extension",
            "kandtextension": "knob and tube extension", "ktextension": "knob and tube extension",
            "extensiontoknobandtube": "knob and tube extension", "kt": "knob and tube extension"}


def _chicago_kind(raw):
    """Which of Chicago's wiring-method entries the wiring_method words name: (kind, status, text)."""
    if methods.try_kind(raw) == "AC":
        said = tables.TABLES["chicago_wiring_methods"]["values"]["AC"]
        return "AC", "limited", said
    return chicago.method(raw)


# City of Chicago: the uses Chicago permits for UF cable (340.10 as amended by 14E-3-340), and how each reads.
UF_USES = {"underground": "underground or direct buried", "single conductor": "as single-conductor cable installed "
           "with the rest of its circuit (300.3)", "pv": "for solar PV (690.31)",
           "heating cable leads": "as the leads of heating cable (424.43)"}
_UF_SAID = {"underground": "underground", "directburial": "underground", "directburied": "underground",
            "undergroundordirectburied": "underground", "singleconductor": "single conductor",
            "pv": "pv", "solarpv": "pv", "solar": "pv", "photovoltaic": "pv", "heatingcableleads":
            "heating cable leads", "heatingcablelead": "heating cable leads", "heatingcable": "heating cable leads",
            "other": "other"}


def chicago_uf_use(v) -> str:
    """The chicago_uf_use answer read as one of the four uses or "other". Anything else is refused."""
    got = _UF_SAID.get("".join(ch for ch in str(v).lower() if ch.isalnum()))
    if not got:
        raise ValueError(f"Input 'chicago_uf_use' is {v!r}. Chicago permits UF cable for four uses: \"underground\" "
                         "(or direct buried), \"single conductor\", \"pv\", or \"heating cable leads\". Say "
                         "\"other\" if it is none of them. Ask the user which.")
    return got


_CHICAGO_AS = {"NM": "cable", "UF": "cable", "AC": "ac", "NMX": None, "SE": "refuse"}


def _chicago_reads(raw, err):
    """On a Chicago run, the wiring method for a word wiring_method() could not place but chicago.method() knows.
    Raceways, MC and cable tray (Chicago puts power conductors in tray in EMT, IMC or rigid, or MI) are raceway.
    Re-raises the original refusal off a Chicago run, for a word Chicago does not name, and for SE cable."""
    methods.refuse_alternatives(raw, "wiring_method")            # alternatives are never one of them
    kind = chicago.method(raw)[0] if chicago.on() else None
    got = _CHICAGO_AS.get(kind, "raceway") if kind else "refuse"
    if got == "refuse":
        raise err
    return got


def _chicago_method(r, inputs, raw, pics, answer_lines):
    """City of Chicago: NM and UF as amended (334.10, 340.10), MC, AC, PVC and the rest from chicago.py.
    Called only on a Chicago run with a wiring method given."""
    kind, status, said = _chicago_kind(raw)
    if not kind:
        return
    name = "Wiring method in Chicago"
    if kind == "NM":
        r.use_table("chicago_wiring_methods")
        if "nms" in _word(raw):
            raise ValueError("NMS cable is not used in the City of Chicago (334.12(B) as amended by Chicago). Ask "
                             "the user what the wire really runs in.")
        use = inputs.get("chicago_nm_use")
        if use in (None, ""):
            r.check(name, False, f"NM cable in Chicago: {said}. Run it in raceway. If this is temporary wiring or "
                    "a knob-and-tube extension, say chicago_nm_use: temporary or knob and tube extension.")
            pics.append(("fail", "NM cable is not allowed in Chicago (334.10)"))
            answer_lines.append("FAIL. NM is not allowed here except temporary wiring or a knob and tube extension "
                                "(334.10 as amended); run it in raceway")
        else:
            got = _NM_USES.get(_word(use).replace("&", "and"))
            if not got:
                raise ValueError(f"Input 'chicago_nm_use' is {use!r}. Chicago allows NM only as temporary wiring or "
                                 "a knob and tube extension. Say one of those, or run it in raceway.")
            r.check(name, True, f"NM cable as {got}, one of the two uses Chicago permits (334.10 as amended by "
                    "Chicago).")
            answer_lines.append(f"NM as {got} only (334.10 as amended)")
        return
    if kind == "UF":
        r.use_table("chicago_wiring_methods")
        use = inputs.get("chicago_uf_use")
        use = None if use in (None, "") else chicago_uf_use(use)
        if use is None:
            r.check(name, True, "MARGINAL. Which of the four uses Chicago permits for UF is this: underground or "
                    "direct buried, single conductor installed with the rest of its circuit (300.3), solar PV "
                    "(690.31), or the leads of heating cable (424.43)? Say chicago_uf_use: underground, single "
                    f"conductor, pv, heating cable leads, or other. Chicago: UF is {said}.")
            pics.append(("marginal", "UF in Chicago: which of the four uses? Say which"))
        elif use == "other":
            r.check(name, False, f"UF cable for a use Chicago does not permit: {said}. Run it in raceway.")
            pics.append(("fail", "UF for this use is not allowed in Chicago (340.10)"))
            answer_lines.append("FAIL. UF only underground, single conductor, PV, or heating cable leads (340.10 as "
                                "amended); run it in raceway")
        else:
            r.check(name, True, f"UF used {UF_USES[use]}, one of the four uses Chicago permits (340.10 as amended "
                    "by Chicago).")
            answer_lines.append(f"UF used {UF_USES[use]} (340.10 as amended)")
        return
    if status == "not allowed":
        r.use_table("chicago_wiring_methods")
        r.check(name, False, f"{kind} in Chicago: {said}. Use a method Chicago adopts.")
        pics.append(("fail", f"{kind} is not adopted in Chicago"))
        answer_lines.append(f"FAIL. {kind}: {said}")
    elif status == "limited":
        r.use_table("chicago_wiring_methods")
        r.warn(f"{kind} in Chicago is {said}. This calculator cannot see the run; check it is one of those uses.")
        answer_lines.append(f"{kind} {said}")


_FEEDS = {
    "one": ("oneload", "individual", "individualcircuit", "individualbranchcircuit", "singleload", "dedicated",
            "dedicatedcircuit", "one", "onemachine", "oneunit", "oneoutlet", "singleoutlet"),
    "multi": ("morethanoneoutlet", "multioutlet", "multipleoutlets", "severaloutlets", "severalloads",
              "morethanoneload", "multipleloads", "several", "multiple", "multioutletbranchcircuit"),
    "feeder": ("feeder", "afeeder", "panel", "subpanel", "apanel", "asubpanel", "feedsapanel", "panelboard",
               "distributionboard", "switchboard"),
}


def _feeds(v):
    """'one' (one load), 'multi' (more than one outlet), 'feeder', or None when not said."""
    if v in (None, ""):
        return None
    w = _word(v)
    for k_, words in _FEEDS.items():
        if w in words:
            return k_
    raise ValueError(f"Input 'feeds' is {v!r}. Say one load, more than one outlet, or feeder. Ask the user what "
                     "the circuit feeds.")


def _rated_100(v):
    """True when the breaker and its enclosure are both listed for 100 percent continuous duty."""
    if v in (None, ""):
        return None
    if not isinstance(v, bool):
        w = _word(v).replace("percent", "").replace("%", "").replace("rated", "")
        if w == "100":
            return True
        if w in ("80", "standard"):
            return False
    try:
        return core.yes_no(v, "rated_100_percent")
    except ValueError:
        raise ValueError(f"Input 'rated_100_percent' is {v!r}. Say yes only if the breaker and its enclosure are "
                         "both listed for 100 percent continuous duty, else no. Ask the user to read the label.")


def _nonc_on(v):
    """'each' when the non-continuous load is on every circuit, 'one' when it sits on one, None when not said."""
    if v in (None, ""):
        return None
    w = _word(v)
    if w in ("each", "every", "eachcircuit", "everycircuit", "all", "allcircuits", "oneach", "oneverycircuit",
             "oneveryone"):
        return "each"
    if w in ("one", "onecircuit", "single", "justone", "ononecircuit", "ononeofthem", "oneofthem"):
        return "one"
    raise ValueError(f"Input 'noncontinuous_on' is {v!r}. Say each if the non-continuous load is on every circuit, "
                     "or one if it sits on one of them. Ask the user.")


def _split(count, each, nonc, rating, k):
    """How the loads split onto circuits of this rating. None when one load alone is over the circuit.
    first: most on a circuit that carries the non-continuous load; full: most on a circuit without it;
    each: circuits when the non-continuous load is on every one (None when it leaves no room);
    one: circuits when it sits on one."""
    unit = k * each
    full = math.floor(rating / unit + 1e-9)
    if full == 0:
        return None
    first = max(0, math.floor((rating - nonc) / unit + 1e-9)) if nonc <= rating + 1e-9 else 0
    each_n = math.ceil(count / first) if first > 0 else None
    one_n = 1 if first >= count else 1 + math.ceil((count - first) / full)
    return {"full": full, "first": first, "each": each_n, "one": one_n}


def _on20(count, each, nonc, k, mode) -> str:
    """The same loads on 20 A circuits, in words."""
    if count is None:
        return "Split it onto 20 A circuits."
    if nonc > 20 + 1e-9:
        return f"The {fmt(nonc)} A non-continuous load alone is over 20 A, so it needs its own circuit."
    sp = _split(count, each, nonc, 20.0, k)
    if sp is None:
        return "One of these alone is over 20 A."
    if not nonc or sp["each"] == sp["one"]:
        n = sp["each"] or sp["one"]
        return f"On 20 A circuits: at most {sp['first']} on each, {n} circuit{'s' if n != 1 else ''}."
    if mode == "one":
        return f"On 20 A circuits: {sp['one']} circuits, the non-continuous load on one of them."
    if mode == "each":
        return (f"On 20 A circuits: {sp['each']} circuits." if sp["each"] else
                "On 20 A circuits the non-continuous load leaves no room; give it its own circuit.")
    return (f"On 20 A circuits: {sp['one']} if the non-continuous load sits on one, "
            f"{sp['each'] if sp['each'] else 'none'} if it is on every one.")


def _rating_kind(rating, ratings, limited):
    """The same use restrictions apply to supplied and proposed multi-outlet ratings."""
    if not any(abs(rating - x) < 1e-9 for x in ratings):
        return "over50" if rating > 50 else "not"
    if abs(rating - 10) < 1e-9:
        return "ten"
    return "limited" if any(abs(rating - x) < 1e-9 for x in limited) else "fine"


def _driver_current(inputs: dict, r: Result) -> float:
    """One single-phase driver, at its actual input voltage. Keep full precision through the split."""
    volts = need(inputs, "driver_volts", float, positive=True, maximum=600)
    if inputs.get("driver_input_watts_each") not in (None, ""):
        if inputs.get("driver_va_each") not in (None, ""):
            raise ValueError("Give one driver rating, input watts with total power factor or VA.")
        watts = need(inputs, "driver_input_watts_each", float, positive=True)
        pf = power_factor_input(inputs, "driver_power_factor", floor=0)
        if pf is None:
            raise ValueError("Input watts need driver_power_factor. Get the total power factor, input VA or amps "
                             "from the driver sheet at this voltage.")
        kva = input_kva(watts / 1000, pf)
        r.step("Driver apparent power", "electrical input watts / total power factor",
               f"{fmt(watts, 6)} / {pf:g}", f"{fmt(kva * 1000, 6)} VA")
    else:
        if inputs.get("driver_power_factor") not in (None, ""):
            raise ValueError("driver_power_factor goes with driver_input_watts_each. VA already gives apparent power.")
        kva = need(inputs, "driver_va_each", float, positive=True) / 1000
    amps = current_from_kva(kva, volts, 1.0)
    if not 0 < amps <= 400:
        raise ValueError("Driver input current must be above zero and no more than 400 A. Check the ratings.")
    r.step("Single-phase driver current", "input VA / volts across the driver",
           f"{fmt(kva * 1000, 6)} / {fmt(volts, 6)}", f"{fmt(amps, 9)} A, unrounded current used below")
    return amps


def _sized_txt(sized: float, circuit, multi_ratings) -> str:
    """The sized load to a tenth, with more decimals when a tenth would land it on a rating it is judged against:
    20.004 A on a 20 A circuit reads 20.004, never 20.0 beside an Over."""
    lines = {float(x) for x in _all_ratings()} | {float(x) for x in multi_ratings or ()}
    if circuit is not None:
        lines.add(float(circuit))
    return edge_pct(sized, tuple(sorted(lines)), 1)


@register("continuous-load", "Smallest breaker for a continuous load, and how many loads fit on a circuit.",
          EXAMPLE, TALK)
def continuous_load(inputs: dict) -> Result:
    r = Result("continuous-load", "Continuous load", inputs, {})
    count = inputs.get("count")
    each = inputs.get("amps_each")
    driver = any(inputs.get(key) not in (None, "") for key in ("driver_input_watts_each", "driver_va_each"))
    lighting = core.yes_no(inputs["lighting"], "lighting") if inputs.get("lighting") not in (None, "") else driver
    if driver and (each not in (None, "") or not lighting):
        raise ValueError("Give one lighting rating per driver. Choose amps_each, driver_va_each or "
                         "driver_input_watts_each with driver_power_factor.")
    if count not in (None, "") or each not in (None, "") or driver:
        try:
            count = need(inputs, "count", int, minimum=1, maximum=1000)
        except ValueError as exc:
            if str(exc).startswith("Missing input"):
                raise
            if "over 1000" in str(exc):
                raise ValueError(f"Input 'count' is {inputs.get('count')!r}. That is more than 1,000 loads on one "
                                 "study. Read it back and ask.")
            raise ValueError(f"Input 'count' is {inputs.get('count')!r}. The count is how many loads, a whole number, "
                             "1 or more. Ask how many there are.")
        each = _driver_current(inputs, r) if driver else need(inputs, "amps_each", float, positive=True, maximum=400)
        cont = count * each
    else:
        cont = need(inputs, "continuous_amps", float, minimum=0, maximum=6000)
        count = None
    # outside review, 2026-11-20: a blank used to count as 0 A, and 1 A more changes the verdict. Zero is an answer.
    if inputs.get("noncontinuous_amps") in (None, ""):
        raise ValueError("Missing input: noncontinuous_amps. Ask the user: is anything on this circuit that does not "
                         "run three hours at a time, and how many amps? If there is none, that is 0. A blank is not "
                         "a zero. Do not guess.")
    nonc = need(inputs, "noncontinuous_amps", float, minimum=0, maximum=6000)
    if cont + nonc <= 0:
        raise ValueError("The continuous and the non-continuous load are both 0 A. There is nothing to size. Ask "
                         "what is on the circuit.")
    material = tables.mat(need(inputs, "material", str))
    mat = "Cu" if material == "cu" else "Al"
    local_codes.uses(material=material, use="branch", where="this circuit", circuit="power")
    marked, only60 = terminal_marking(inputs)
    if cont < 0 or nonc < 0:
        raise ValueError("Amps cannot be negative. Ask the user again.")
    circuit = (need(inputs, "circuit_amps", float, positive=True, maximum=6000)
               if inputs.get("circuit_amps") not in (None, "") else None)
    try:
        method = wiring_method(inputs.get("wiring_method"))
    except ValueError as err:
        # In Chicago a word Chicago names is read by Chicago first: a method it does not adopt fails its check
        # below, whatever this calculator would make of the word.
        method = _chicago_reads(inputs.get("wiring_method"), err)
    local_codes.uses(method=inputs.get("wiring_method"), where="this circuit",
                     resolved=methods.try_kind(inputs.get("wiring_method")), circuit="power")
    feeds = _feeds(inputs.get("feeds"))
    rated = _rated_100(inputs.get("rated_100_percent"))
    on_said = _nonc_on(inputs.get("noncontinuous_on"))

    # what the circuit feeds decides which ratings it may have (confirming read, 2026-11-20). A count of more
    # than one load is more than one outlet. Given total amps or a count of one, it is a must-have: one load or a feeder takes any standard rating, more than one outlet does not.
    if count is not None and count > 1:
        if feeds in ("one", "feeder"):
            raise ValueError(f"You gave {count} loads and said the circuit feeds "
                             + ("one load" if feeds == "one" else "a feeder") + f". {count} loads on one circuit is "
                             "more than one outlet. Ask the user which is right.")
        feeds = "multi"
    elif feeds is None:   # total amps, or a count of one: one load, a feeder, or several outlets all read differently
        raise ValueError("Missing input: feeds. Ask the user what this circuit feeds: one load, more than one "
                         "outlet, or a feeder to a panel. A circuit to more than one outlet comes in 15, 20, 30, 40, "
                         "or 50 A only. Do not guess.")
    multi = feeds == "multi"

    k125 = factor()
    k = float(tables.lookup("continuous_load_factor", "listed 100 percent multiplier")) if rated else k125

    for t in ("continuous_load_factor", "standard_ocpd", "standard_fuse_only_ratings", f"ampacity_{material}",
              "small_conductor_ocpd_limit" + ("_al" if material == "al" else ""), "terminal_temperature_rule",
              "terminal_60c_wire_sizes", "next_size_up_rule", "multi_outlet_branch_ratings"):
        r.use_table(t)

    if count is not None:
        r.step("Continuous load", "count x amps each", f"{count} x {fmt(each, 9)}", f"{cont:.2f} A")
    else:
        r.step("Continuous load", "as given", f"{fmt(cont)} A", f"{cont:.2f} A")
    if rated:
        r.step("Breaker and enclosure listed for 100 percent continuous duty", "continuous load counts at 100 percent "
               "(believed to match the exceptions to 210.19(A)(1), 210.20(A), and 215.3)", "you said yes", "x 1")
    sized = k * cont + nonc
    r.step("What the device has to be sized to", f"{k:g} x continuous + non-continuous "
           "(believed to match 210.20(A) and 215.3)", f"{k:g} x {cont:.2f} + {fmt(nonc)}", f"{fmt(sized, 3)} A")
    dev_std = tables.next_standard_ocpd(sized)
    mr = tables.lookup("multi_outlet_branch_ratings", "ratings")
    limited = tables.lookup("multi_outlet_branch_ratings", "limited ratings")
    # NEC 2023 adds a 10 A multi-outlet rating that may not feed a receptacle outlet (210.18 Exception No. 2) and
    # feeds only what 210.23(A) allows. This calculator cannot see what is on the circuit, so it picks from 15 A up.
    dev_multi = next((x for x in mr if x >= sized - 1e-9 and x >= 15), None)
    dev = dev_multi if (multi and dev_multi) else dev_std
    dev_kind = _rating_kind(dev, mr, limited) if multi else "fine"
    blocked = dev_kind == "over50" and lighting
    if blocked:
        dev_txt = "none for one multi-outlet lighting circuit. Check a split"
    elif dev_kind == "over50":
        dev_txt = f"{dev} A only for nonlighting industrial outlets with qualified maintenance"
    elif dev_kind == "limited":
        dev_txt = f"{dev} A (210.23 limits what this multi-outlet circuit may feed)"
    else:
        dev_txt = f"{dev} A"
    minimum_note = ("No single multi-outlet circuit carries this lighting load. Check a split." if blocked else
                    f"The minimum for the unsplit load is {dev_txt}.")
    sized_txt = _sized_txt(sized, circuit, mr)
    r.step("Smallest standard device", "next standard rating at or above"
           + (", a multi-outlet rating (15, 20, 30, 40, 50 A)" if multi and dev_multi else ""),
           f"{sized_txt} A", dev_txt)

    # ---- the wire. The wiring method can change it: NM and UF are held to 60 C whatever the lugs say.
    wire_dev = circuit if circuit is not None else float(dev)
    whose = "your circuit" if circuit is not None else "the minimum device"
    min_amps = min(sized, wire_dev)       # on a split, each circuit carries no more than its own rating
    how_marked = ("lug marked 60 C only" if only60 else "marked 75 C" if marked else
                  "not marked 75 C" if marked is False else "marking not given")
    labels = (("in raceway or MC", "in NM or UF cable") if method is None else
              ("in AC cable out of thermal insulation", "in AC cable through thermal insulation"))

    def wires(device, need_amps):
        """[(label, (size, amp, col, leans))]: one entry when the method is known or both ways agree."""
        race = _wire_for(material, device, need_amps, marked, only60)
        cab = _wire_for(material, device, need_amps, marked, True)
        if method == "raceway":
            return [("", race)]
        if method == "cable":
            return [("", cab)]
        if race[0] == cab[0]:
            return [("", race)]
        return [(labels[0], race), (labels[1], cab)]

    def next_size_warning(size, amp, column, device):
        r.warn(f"{_sz(size)} {mat} at {column} is {amp} A, under the {fmt(device)} A device. It works only "
               "because the next size up is allowed, and a multi-outlet receptacle branch circuit does not get "
               "that (believed to match 240.4(B)(1)). If this feeds receptacles, go up a size.")

    main = [] if multi and lighting and wire_dev > 50 else wires(wire_dev, min_amps)
    wire = col = None
    if main:
        wire, _, col, _ = main[0][1]
        col_now = "60C" if method == "cable" else (col or term_col(wire_dev, marked, only60))
        r.step("Terminal column for the wire", TERMINAL_RULE + ("; NM and UF cable take 60 C whatever the lugs say "
               "(believed to match 334.80 and 340.80)" if method == "cable" else ""),
               f"{fmt(wire_dev)} A device ({whose}), {how_marked}" + (f", {_sz(wire)} {mat}" if wire else ""),
               f"{col_now} column")
    for lab, (w_, a_, c_, l_) in main:
        if not w_:
            continue
        r.step(f"Smallest wire for {whose}" + (f", {lab}" if lab else ""), "ampacity at least the sized load (or "
               "the circuit rating on a split), and protected by the device",
               f"{fmt(min_amps)} A needed, {fmt(wire_dev)} A device, {mat}", f"{_sz(w_)} {mat} at {c_} ({a_} A)")
        if l_:
            next_size_warning(w_, a_, c_, wire_dev)
    if len(main) == 1 and method is None and wire:
        r.step("Wiring method", "NM or UF cable is held to 60 C (believed to match 334.80 and 340.80)",
               "not given", "same wire in raceway, MC, or NM cable")
    if main and not wire:
        r.warn(f"No single {mat} wire in the table is protected by {article(fmt(wire_dev))} A device here. Run parallel "
               "sets, and size them with wire-derating.")
    mins = []
    if not blocked and circuit is not None and abs(circuit - dev) > 1e-9:
        mins = wires(dev, sized)
        for lab, (w_, a_, c_, l_) in mins:
            if w_:
                r.step("Smallest wire for the minimum device" + (f", {lab}" if lab else ""),
                       "same rule, on the minimum device instead", dev_txt,
                       f"{_sz(w_)} {mat} at {c_} ({a_} A)")
                if l_:
                    next_size_warning(w_, a_, c_, dev)
    if method == "cable":
        r.warn("Wire sized in the 60 C column because NM and UF cable are held to their 60 C ampacity whatever the "
               "breaker lugs are marked (believed to match 334.80 and 340.80). Check the cable is made in that size.")
    elif only60:
        r.warn("Wire sized in the 60 C column because you said the lug is marked 60 C only.")
    elif col == "60C" and marked is None:
        w75 = _wire_for(material, wire_dev, min_amps, True)[0]
        if w75 and wire and tables.size_index(w75) < tables.size_index(wire):
            better = f"With the breaker and the gear both marked 75 C, {_sz(w75)} {mat} would do instead."
        else:
            better = "Marked 75 C terminals would not change the wire here."
        if method is None:
            better += " That holds in raceway or MC; NM and UF stay at 60 C."
        why60 = (f"the device is {fmt(wire_dev)} A, 100 A or under" if wire_dev <= 100 else
                 f"{_sz(wire)} is #1 or smaller, and a terminal made for #14 through #1 is a 60 C terminal on any "
                 "circuit")
        r.warn(f"Wire sized in the 60 C column because {why60}, and you did not say the terminals are listed and "
               f"marked 75 C (believed to match 110.14(C)(1)(a)). {better} Read the breaker and the panel label.")
    elif col == "75C" and marked is None and wire and wire_dev > 100:
        # 1/0 or up at 75 C, picked only because #1 and smaller were held to 60 C
        w75 = _wire_for(material, wire_dev, min_amps, True)[0]
        if w75 and tables.size_index(w75) < tables.size_index(wire):
            r.warn(f"#1 and smaller wire was held to the 60 C column, because a terminal made for #14 through #1 is "
                   "a 60 C terminal on any circuit unless the gear is listed and marked 75 C (believed to match "
                   f"110.14(C)(1)(a)). So {_sz(wire)} {mat}. With the breaker and the gear both marked 75 C, "
                   f"{_sz(w75)} {mat} would do instead. Read the breaker and the panel label.")
    if len(main) > 1 or len(mins) > 1:
        r.warn("The wire depends on what it runs in, and you did not say. "
               + ("NM and UF cable take the 60 C column whatever the lugs say (believed to match 334.80 and 340.80). "
                  if method is None else
                  "AC cable run through thermal insulation takes the 60 C column (believed to match 320.80(A)). ")
               + "Both are named; tell me which and I will name one. The breaker verdict does not change.")

    # ---- the circuit
    rating = circuit if circuit is not None else float(dev)
    ok = sized <= rating + 1e-9
    nonc_over = circuit is not None and nonc > rating + 1e-9     # splitting the continuous loads cannot fix this
    nonc_full = alone_over = False
    per_text = circ_text = None
    split_line = None
    mode = "each" if not nonc else on_said
    pics = []                                                    # (state, short words) for every non-pass check
    if circuit is not None:
        pct = f"{100 / k:g}%"
        r.step(f"Continuous load against {pct} of the circuit", f"breaker / {k:g}",
               f"{fmt(rating)} / {k:g}", f"{rating / k:.1f} A line; continuous is {cont:.2f} A")
        if nonc_over:
            r.check(f"The {fmt(nonc)} A non-continuous load alone on {article(fmt(rating))} A circuit", False,
                    f"{fmt(nonc)} A is over {fmt(rating)} A before a single continuous load goes on. Splitting the "
                    "continuous loads will not fix it. The circuit is too small for the non-continuous load.")
            pics.append(("fail", f"{fmt(nonc)} A non-continuous alone is over {article(fmt(rating))} A circuit"))
        fits100 = (not ok and rated is None and not nonc_over and cont + nonc <= rating + 1e-9)
        # short check, 2026-11-20: decided by what it feeds, not by size (100 A breakers listed for 100 percent
        # exist). One load or a feeder with the label unread: MARGINAL. A multi-outlet branch circuit out of a
        # panelboard is not a 100 percent assembly: FAIL, with the words on what a listing would change.
        hint100 = fits100 and (not multi or rating > 50 + 1e-9)   # over 50 A multi-outlet is industrial gear
        low100 = fits100 and not hint100
        detail = ("Fits." if ok else f"Over. {minimum_note}" + ("" if nonc_over or blocked else " Check the split."))
        if hint100:
            # confirming read, 2026-11-20: it fits at 100 percent and not at 125, and the label decides. MARGINAL.
            detail = (f"MARGINAL. Are the breaker and its enclosure both listed for 100 percent continuous duty? "
                      f"Read the label. Listed: {fmt(cont + nonc)} A on {fmt(rating)} A fits. Not listed (most "
                      f"are not): {sized_txt} A is over. {minimum_note}")
        if low100:
            detail += (f" If the breaker and its enclosure are both listed for 100 percent continuous duty, it "
                       f"carries {fmt(cont + nonc)} A and fits. Read the label and tell me; most are not.")
        r.check(f"{sized_txt} A sized load on {article(fmt(rating))} A circuit", ok or hint100, detail)
        if hint100:
            pics.append(("marginal", f"fits only on gear listed for 100%: read the label"))
        elif not ok:
            pics.append(("fail", f"{sized_txt} A sized is over {article(fmt(rating))} A circuit"))
        if count is not None and not nonc_over and not (multi and lighting and rating > 50):
            sp = _split(count, each, nonc, rating, k)
            if sp is None:
                alone_over = not ok
                r.step("Most of these on one circuit", f"breaker / ({k:g} x amps each), round down",
                       f"{fmt(rating)} / ({k:g} x {fmt(each, 3)})", "0")
                if alone_over:
                    r.warn(f"One of these at {fmt(each, 3)} A is over {article(fmt(rating))} A circuit by itself. "
                           "Splitting will not help; it needs a bigger circuit.")
            else:
                r.step("Most of these on a circuit with the non-continuous load",
                       f"(breaker - non-continuous) / ({k:g} x amps each), round down",
                       f"({fmt(rating)} - {fmt(nonc)}) / ({k:g} x {fmt(each, 3)})", f"{sp['first']}")
                if nonc:
                    r.step("Most of these on a circuit without it", f"breaker / ({k:g} x amps each), round down",
                           f"{fmt(rating)} / ({k:g} x {fmt(each, 3)})", f"{sp['full']}")
                nonc_full = bool(nonc) and sp["first"] == 0
                same = sp["each"] == sp["one"]
                if mode == "each" or (mode is None and same):
                    if nonc_full:
                        r.warn(f"The {fmt(nonc)} A non-continuous load leaves no room on {article(fmt(rating))} A circuit "
                               f"for even one of these at {fmt(each, 3)} A. Put the non-continuous load on its own "
                               "circuit, or go bigger, and run it again.")
                    else:
                        per_text, circ_text = f"{sp['first']}", f"{sp['each']}"
                        r.step("Circuits needed", "count / most per circuit, round up", f"{count} / {sp['first']}",
                               f"{sp['each']}")
                        split_line = (f"At most {sp['first']} at {fmt(each, 3)} A on one {fmt(rating)} A circuit. "
                                      f"{count} need {sp['each']} circuit{'s' if sp['each'] != 1 else ''}.")
                else:
                    own = (f"the {fmt(nonc)} A non-continuous load on a circuit of its own" if nonc_full else
                           f"{sp['first']} on the circuit with the {fmt(nonc)} A non-continuous load")
                    r.step("Circuits needed, the non-continuous load on one circuit",
                           "1 + (count - most on that one) / most on the others, round up",
                           f"1 + ({count} - {sp['first']}) / {sp['full']}", f"{sp['one']}")
                    if mode == "one":
                        per_text = f"{own}, {sp['full']} on each of the others"
                        circ_text = f"{sp['one']}"
                        split_line = f"{own}, {sp['full']} on each other circuit: {sp['one']} circuits."
                    else:
                        if not nonc_full:
                            r.step("Circuits needed, the non-continuous load on every circuit",
                                   "count / most per circuit, round up", f"{count} / {sp['first']}", f"{sp['each']}")
                            per_text = (f"{sp['first']} if the {fmt(nonc)} A non-continuous load is on every circuit; "
                                        f"if it sits on one, {own} and {sp['full']} on each of the others")
                        circ_text = (f"{sp['one']} if the {fmt(nonc)} A non-continuous load sits on one circuit"
                                     + (f" ({own})" if nonc_full else "")
                                     + (f", {sp['each']} if it is on every circuit" if sp["each"] else
                                        "; on every circuit it leaves no room"))
                        split_line = (f"{count} need {sp['one']} circuits with the non-continuous load on one"
                                      + (f", {sp['each']} with it on every one." if sp["each"] else "."))
                        r.warn("Where the non-continuous load goes changes the circuit count. Both are given. Tell "
                               "me whether it is on every circuit or on one, and I will give one count.")
                if not ok and circ_text:
                    r.check(f"Split into {circ_text.split(' ')[0]} circuits of {fmt(rating)} A", True,
                            f"Circuits needed: {circ_text}.")

    # ---- the rating itself. A circuit to more than one outlet comes in 15, 20, 30, 40, 50 A only (and 10 A in 2023).
    ed23 = tables.active_edition() == 2023
    kind = _rating_kind(rating, mr, limited)
    rating_list = ("10, 15, 20, 30, 40, or 50 A (believed to match 210.18, NEC 2023)" if ed23 else
                   "15, 20, 30, 40, or 50 A (believed to match 210.18 in 2017 and later, 210.3 in 2014 and earlier)")
    on20 = _on20(count, each, nonc, k, mode)
    rate_words = None
    if kind == "fine" or not multi:
        r.step("Circuit rating", "an individual circuit to one load may be any standard rating; a multi-outlet "
               "one " + rating_list,
               f"{fmt(rating)} A, " + {"one": "one load", "feeder": "a feeder", "multi": "more than one outlet"}[feeds],
               "stands")
    else:
        what = {
            "not": f"{fmt(rating)} A is not a rating a circuit to more than one outlet can have. Those come in "
                   + rating_list + ".",
            "ten": "A 10 A circuit to more than one outlet may feed only the loads 210.23(A), NEC 2023, lists, and "
                   "never a receptacle outlet (believed to match 210.18 Exception No. 2 and 210.23(A), NEC 2023).",
            "limited": f"{article(fmt(rating), cap=True)} A circuit to more than one outlet may feed only certain loads (believed to "
                       "match 210.23(B) and 210.23(C)): at 30 A, fixed lighting with heavy-duty lampholders outside a "
                       "dwelling, or utilization equipment; at 40 and 50 A, cooking appliances fastened in place, or "
                       "outside a dwelling fixed lighting with heavy-duty lampholders, infrared heat, or other "
                       "utilization equipment. LED fixtures and troffers do not have heavy-duty lampholders.",
            "over50": f"Over 50 A, a circuit to more than one outlet may feed only nonlighting outlets on industrial "
                      "premises where qualified people maintain it (believed to match the exception to 210.18, 210.3 before 2017, "
                      "and 210.23(D)). Lighting on it fails.",
        }[kind]
        name = f"{fmt(rating)} A rating for a circuit to more than one outlet"
        if kind == "not" or (kind == "over50" and lighting):
            r.check(name, False, f"{what} {on20}")
            pics.append(("fail", "Lighting above 50 A needs separate circuits" if kind == "over50" else
                         f"{fmt(rating)} A is not a multi-outlet rating; use 20 A circuits"))
            per_text = circ_text = None            # counts on a rating it cannot have would mislead
            r.checks = [c for c in r.checks if not c.name.startswith("Split into")]
            split_line = on20 if count is not None else None
        else:
            rate_words = ("Read what is on it. " + what + (" If that is what is on it, use 20 A circuits."
                                                           if kind == "limited" else
                                                           " If a receptacle is on it, use 15 or 20 A circuits."
                                                           if kind == "ten" else ""))
            r.check(name, True, f"MARGINAL. {rate_words} {on20}")
            pics.append(("marginal", f"{fmt(rating)} A multi-outlet: read what it feeds" if kind in ("limited", "ten")
                         else f"over 50 A multi-outlet: nonlighting industrial only"))

    chicago_lines = []
    if chicago.on():
        if inputs.get("wiring_method") not in (None, ""):
            _chicago_method(r, inputs, inputs.get("wiring_method"), pics, chicago_lines)
            chicago.generic_check(r, inputs.get("wiring_method"), " on this circuit")
        else:
            r.use_table("chicago_wiring_methods")
            r.warn("In Chicago, NM is allowed only for temporary wiring and knob-and-tube extensions, and UF only "
                   "underground, as single conductor, for solar PV, or as heating cable leads (334.10 and 340.10 as "
                   "amended). Say what the wire runs in.")
    r.warn("Continuous means the load runs three hours or more at a time. Lighting in a store or office counts. "
           "If you are not sure, treat it as continuous. If you are not sure of the amps, give the higher figure.")
    if rated:
        r.warn("You said the breaker and its enclosure are both listed for 100 percent continuous duty. Both have to "
               "say so, and the listing usually sets the wire's temperature rating too. Read the labels.")
    else:
        r.warn("A breaker and enclosure both listed for 100% continuous duty are the exception to the 125%. Most are "
               "not. It has to say so on the breaker and the assembly."
               + (" You said no, so 125% is used." if rated is False else " Not said, so 125% is used."))
    r.warn("This is the device size. The wire still gets derated for heat and bundling. Run wire-derating.")
    r.warn("Use driver input amps at the actual voltage, apparent VA, or electrical input watts with total power "
           "factor. Keep the unrounded current through the count. Lamp watts alone cannot establish driver amps.")

    margs = [c.detail[len("MARGINAL. "):] for c in r.checks if c.state == "marginal"]
    answer = {}
    if margs:
        answer["MARGINAL"] = " ".join(margs)
    answer["minimum device"] = dev_txt
    answer["sized load"] = f"{sized_txt} A ({k:g} x {cont:.2f} + {fmt(nonc)})"
    if circuit is not None:
        fails = [c for c in r.checks if not c.passed and "more than one outlet" in c.name]
        if not ok:
            txt = (f"too small for the {fmt(nonc)} A non-continuous load alone; splitting the continuous loads will "
                   f"not fix it. {minimum_note}" if nonc_over else
                   f"over; one of these alone is over the circuit. {minimum_note}" if alone_over else
                   f"over; the {fmt(nonc)} A non-continuous load leaves no room for even one, so it goes on its own "
                   "circuit" if nonc_full else "over, split it")
            if low100 and not multi:
                txt += "; it fits if the breaker and its enclosure are listed for 100 percent continuous duty"
            if hint100:
                txt = ("MARGINAL: fits only if the breaker and its enclosure are listed for 100 percent continuous "
                       "duty; read the label. Not listed: " + txt)
        elif fails and kind == "over50":
            txt = f"Lighting fails on a multi-outlet circuit above 50 A. {on20}"
        elif fails:
            txt = f"the load fits, but {fmt(rating)} A is not a rating a multi-outlet circuit can have. {on20}"
        elif any(c.name == "Wiring method in Chicago" and not c.passed for c in r.checks):
            txt = "the load fits; the wiring method fails in Chicago"
        elif margs:
            txt = ("the load fits; MARGINAL on the rating, see MARGINAL"
                   if any(c.state == "marginal" and "more than one outlet" in c.name for c in r.checks)
                   else "the load fits; see MARGINAL")
        else:
            txt = "fits"
        answer["on a " + f"{fmt(rating)} A circuit"] = txt
    if per_text is not None:
        answer["most per circuit"] = per_text
    if circ_text is not None:
        answer["circuits needed"] = circ_text
    for lab, (w_, a_, c_, l_) in main:
        if w_:
            local_codes.uses(size=w_, material=material, use="branch", picked=True, where="this circuit",
                             answer_key="wire" + (f" {lab}" if lab else ""), circuit="power")
            answer["wire" + (f" {lab}" if lab else "")] = f"{_sz(w_)} {mat} at {c_} on {article(fmt(wire_dev))} A device"
    for lab, (w_, a_, c_, l_) in mins:
        if w_:
            local_codes.uses(size=w_, material=material, use="branch", offer=True, where="the minimum device",
                             answer_key="wire on the minimum device" + (f" {lab}" if lab else ""), circuit="power")
            answer["wire on the minimum device" + (f" {lab}" if lab else "")] = \
                (f"{_sz(w_)} {mat} at {c_} on {article(str(dev))} A device"
                 + (" for qualified nonlighting industrial use only" if dev_kind == "over50" else "")
                 + (f" ({a_} A, depends on the next size up rule)" if l_ else ""))
    if chicago_lines:
        answer["wiring method in Chicago"] = "; ".join(chicago_lines)
    r.answer = answer
    dev_label = ("Split lighting" if blocked else f"{dev} A, nonlighting industrial only" if dev_kind == "over50"
                 else f"{dev} A, restricted use" if dev_kind == "limited" else f"{dev} A")
    if circuit is not None or not blocked:
        r.figure_svg = _figure(cont, nonc, sized, rating, dev_label, ok or (circuit is not None and hint100),
                               count, each, k, pics, split_line, sized_txt)
    return r


def _figure(cont, nonc, sized, rating, dev, ok, count, each, k, pics, split_line, sized_txt) -> str:
    sub = (f"{count} loads at {fmt(each, 3)} A" if count is not None else f"{cont:.2f} A continuous") + \
          (f" plus {fmt(nonc)} A non-continuous" if nonc else "") + f", {fmt(rating)} A breaker"
    c = svg.Canvas(900, 560, "Continuous load on a breaker", sub)
    c.tag(60, 112, f"Minimum device {dev}   Sized load {sized_txt} A", anchor="start", size=14)
    x0, w = 60, 600
    axis = max(rating, sized, cont + nonc)
    px = w / axis
    bar_col = svg.ACCENT if ok else svg.RISK

    # bar 1: what it draws, with the 80 percent line (100 percent on gear listed for it)
    c.text(x0, 168, f"What it draws: {cont + nonc:.1f} A", 14, svg.INK, "start", "700")
    y1, h = 182, 40
    c.rect(x0, y1, w, h, svg.BG, svg.BORDER, 1, rx=4)
    c.rect(x0, y1, cont * px, h, bar_col, "none", 0, rx=4)
    if nonc:
        c.rect(x0 + cont * px, y1, nonc * px, h, svg.ACCENT_TINT if ok else svg.RISK_TINT, bar_col, 1, rx=0)
    lx = x0 + rating / k * px
    c.line(lx, y1 - 6, lx, y1 + h + 6, svg.INK, 2.5, "6 3")
    c.text(lx, y1 + h + 22, f"{100 / k:g}% line {rating / k:.1f} A", 12.5, svg.INK, "middle", "600")
    c.text(x0 + w + 12, y1 + h / 2 + 5, f"{cont + nonc:.1f} A", 14, bar_col, "start", "700")

    # bar 2: what it sizes to, against the full rating
    c.text(x0, 300, f"What it sizes to: {k:g} x {cont:.2f} + {fmt(nonc)} = {sized_txt} A", 14, svg.INK, "start", "700")
    y2 = 314
    c.rect(x0, y2, w, h, svg.BG, svg.BORDER, 1, rx=4)
    c.rect(x0, y2, sized * px, h, bar_col, "none", 0, rx=4)
    rx_ = x0 + rating * px
    c.line(rx_, y2 - 6, rx_, y2 + h + 6, svg.INK, 2.5)
    c.text(rx_, y2 + h + 22, f"breaker {fmt(rating)} A", 12.5, svg.INK, "middle", "600")
    c.text(x0 + w + 12, y2 + h / 2 + 5, f"{sized_txt} A", 14, bar_col, "start", "700")

    # every FAIL and MARGINAL the worksheet has; green only for a clean pass
    vy = 428
    if not pics:
        c.verdict(x0, vy, True, f"fits {article(fmt(rating))} A circuit")
    else:
        state, text = next((p for p in pics if p[0] == "fail"), pics[0])
        if state == "fail":
            c.verdict(x0, vy, False, text)
        else:
            c.tag(x0, vy, "MARGINAL  " + text, svg.BG, svg.SECONDARY, svg.INK, 14, anchor="start")
        y = vy + 34
        for st, tx in pics:
            if (st, tx) == (state, text):
                continue
            c.text(x0, y, ("FAIL  " if st == "fail" else "MARGINAL  ") + tx, 13.5,
                   svg.RISK if st == "fail" else svg.INK, "start", "600")
            y += 22
    if split_line:
        c.text(x0, 506, split_line, 14, svg.INK, "start", "600")
    c.caption("Breaker as a bar, load on it, the continuous line marked. Wire derating is not shown.")
    return c.render()
