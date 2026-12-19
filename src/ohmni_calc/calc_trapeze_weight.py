"""Trapeze weight: what one tier of pipe weighs, what the worst hanger carries, and what each rod carries.

The longest gap sets the heavy load. Optional equal local spans set balancing credit only.

Every weight has a heavy end and a light end. Weight that loads a rod is taken heavy, and weight that holds a rod
down is taken light. A clean pass is earned at the heavy end, a FAIL is a failure at the light end, and between them
it is MARGINAL and names what settles it.
"""
from __future__ import annotations

import itertools
import re
from fractions import Fraction

from . import chicago, svg, methods, tables
from . import local_codes
from . import insulation as ins_reader
from .core import edge_pct, Result, fmt, inches, need, register
from .display import never_zero

SPACING_FT = (0.25, 20.0)        # longest gap between hangers, feet
ROD_SPACING_IN = (4.0, 120.0)    # rods center to center, inches
POSITION_REACH_IN = 48.0         # a pipe center may sit this far outside either rod
STRUT_PAST_ROD_IN = 3.0          # the strut runs at least this far past each rod
STRUT_PAST_PIPE_IN = 1.0         # and at least this far past the edge of the outermost pipe
COUNT_MAX = 200                  # wires in one row
MARGINAL_SHARE = 10.0            # percent of the hanger. A rod under this is MARGINAL
STICK_FT = 10.0                  # one coupling on every stick of this length
NAME = {"EMT": "EMT", "RMC": "rigid", "IMC": "IMC", "PVC40": "PVC schedule 40", "PVC80": "PVC schedule 80"}
NOT_CHECKED = "Anchor, strut span, and deck NOT checked"
BETWEEN = "worked with every pipe between the rods; a pipe hung outside a rod needs positions"
CLEAR_SHARE = "Move the heavy pipe toward the middle, or bring the rods in toward it."
ENDS_HERE = ("holds only if the pipes on the other side run through this hanger; a pipe that ends here weighs far "
             "less on it")
STRUT_BEAM = ("Read the strut maker's beam table for that pattern of loads: a load at the middle of the strut bends it "
              "twice as hard as the same load spread along it")
DECK_Y, DECK_H = 184.0, 16.0   # the deck line on the picture. All text sits above it

# The contract's example rack, hand case 1.
EXAMPLE = {
    "raceways": [
        {"type": "EMT", "trade_size": "4", "position_in": 4,
         "conductors": [{"size": "500", "count": 4, "material": "cu"}, {"size": "2", "count": 1, "material": "cu"}]},
        {"type": "EMT", "trade_size": "4", "position_in": 9.5,
         "conductors": [{"size": "500", "count": 4, "material": "cu"}, {"size": "2", "count": 1, "material": "cu"}]},
        {"type": "EMT", "trade_size": "2", "position_in": 14,
         "conductors": [{"size": "1/0", "count": 4, "material": "cu"}, {"size": "6", "count": 1, "material": "cu"}]},
        {"type": "EMT", "trade_size": "1", "position_in": 18,
         "conductors": [{"size": "10", "count": 6, "material": "cu"}]},
    ],
    "insulation": "THHN",
    "hanger_spacing_ft": 8,
    "rods_per_hanger": 2,
    "rod_size": "1/2",
    "rod_spacing_in": 24,
    "strut": "single",
}

TALK = [
    "What pipes are on this tier, left to right? For each one: EMT, rigid, IMC, or PVC, and the trade size in inches, "
    "1/2 through 4. For PVC, schedule 40 or schedule 80? Ask it every time: I don't guess the schedule.",
    "What wire is in each pipe: how many, what size, copper or aluminum? THHN, XHHW-2, or bare? If a pipe is empty, "
    "say so. If the insulation is not said, leave it off. Never write none.",
    "What is the longest gap between hangers anywhere on the run, in feet?",
    "One rod on each hanger, or two? What size rod: 1/4, 3/8, 1/2, 5/8, or 3/4 inch? One rod carries one pipe here.",
    "For two rods: how far apart are they, center to center, in inches?",
    "For two rods: hook your tape on the left rod and read me the distance to the middle of each pipe, in inches. "
    "I'll read each one back to you in inches.",
    "No positions? Is every pipe between the two rods, or does any pipe hang outside a rod on the strut's tail? If "
    "any is outside, I need each pipe's position.",
    "If a pipe hangs past a rod, which pipes have equal spans at this hanger? How many feet per span for each, "
    "and which pipes end here? Leave unequal or unknown spans open.",
    "For two rods: single strut or back to back?",
    "Does anything else hang on these rods: another trade's pipe, a pull box, cable tray, a second tier? I don't count "
    "any of that. Only the pipes you list.",
]

tables.TABLES.setdefault("strut_weight_lb_per_ft", {
    "basis": "product",
    "believed_to_match": "Not a code value: nominal weights for solid 12 gauge channel, as cataloged for Unistrut P1000 and P1001. The installed product's "
                         "catalog governs.",
    "values": {"1-5/8 x 1-5/8 single": 1.9, "1-5/8 x 3-1/4 back to back": 3.8},
})
STRUT_ROWS = {"single": "1-5/8 x 1-5/8 single", "back to back": "1-5/8 x 3-1/4 back to back"}

tables.TABLES.setdefault("pvc_conduit_weight_lb_per_100ft", {
    "basis": "product",
    "believed_to_match": "Not a code value: a maker's published data. Empty weight of rigid PVC electrical conduit, "
                         "pounds per 100 feet, from JM Eagle's electrical conduit submittal sheet "
                         "(jmeagle.com, ElectricalConduit_web.pdf), for the supported sizes in schedule 40 and 80. "
                         "The low planning estimate for ordinary hangers is 0.85 times these weights. On an outboard "
                         "rack the calculator gives no favorable credit for the PVC or its hardware. JM Eagle's "
                         "September 2026 catalog lists cellular-core conduit lighter than the 0.85 estimate. "
                         "The maker's sheet for the pipe on the job governs.",
    "columns": ["PVC40", "PVC80"],
    "values": {"1/2": [18, 22], "3/4": [24, 30], "1": [33, 42], "1-1/4": [45, 60], "1-1/2": [56, 72],
               "2": [76, 98], "2-1/2": [126, 160], "3": [163, 213], "3-1/2": [197, 256], "4": [234, 310]},
})

tables.TABLES.setdefault("pipe_coupling_weight_lb", {
    "basis": "product",
    "believed_to_match": "Not a code value: estimated pounds for standard steel compression, threaded "
                         "steel or PVC couplings. Actual fitting weights depend on the product. The calculation "
                         "uses a nominal 10 ft stock length and a beam reaction estimate for coupling locations. "
                         "Confirm the actual fitting and stock length.",
    "columns": ["EMT", "RMC and IMC", "PVC"],
    "values": {"1/2": [0.15, 0.25, 0.03], "3/4": [0.25, 0.35, 0.05], "1": [0.40, 0.55, 0.08],
               "1-1/4": [0.65, 0.75, 0.12], "1-1/2": [0.80, 0.95, 0.15], "2": [1.15, 1.35, 0.22],
               "2-1/2": [2.50, 2.60, 0.40], "3": [4.10, 3.40, 0.55], "3-1/2": [4.10, 4.10, 0.70],
               "4": [4.85, 4.90, 0.90]},
})

tables.TABLES.setdefault("pipe_strap_weight_lb", {
    "basis": "product",
    "believed_to_match": "Not a code value: planning estimates in pounds for one strut pipe clamp with "
                         "its bolt. No matching product-weight set has been established. Confirm the exact clamp "
                         "and hardware weight. The estimate assumes one clamp per pipe per hanger.",
    "values": {"1/2": 0.15, "3/4": 0.2, "1": 0.25, "1-1/4": 0.3, "1-1/2": 0.35, "2": 0.45, "2-1/2": 0.6, "3": 0.7,
               "3-1/2": 0.85, "4": 1.0},
})

tables.TABLES.setdefault("pipe_ends_at_hanger_factor", {
    "basis": "rule",
    "believed_to_match": "Not a code value: a beam theory rule. Beam rule for pipe on two equal spans: the end support carries 0.375 of one span's load "
                         "(3/8 wL), against 1.25 at the middle support. A pipe that ends at this hanger holds a rod "
                         "down with only this much.",
    "values": {"pipe that ends at this hanger": 0.375},
})

tables.TABLES.setdefault("pipe_through_hanger_least_factor", {
    "basis": "rule",
    "believed_to_match": "Not a code value: a beam theory rule. Pipe running on over equal hanger spans: the least "
                         "any hanger it runs through carries is 13/14 of one span's load (about 0.929), at the middle hanger "
                         "of a four-span run. Two spans give 1.25 there, three give 1.10, and long runs settle between "
                         "0.964 and 1.134. A pipe that runs through this hanger holds a rod down with at least this "
                         "much when the spans either side are the spacing given; shorter spans beside it put less on it.",
    "values": {"pipe that runs through this hanger": 13 / 14},
})

tables.TABLES.setdefault("conduit_support_spacing_ft", {
    "basis": "rule",
    "believed_to_match": "NEC 2017 support spacing, feet (the same numbers and sections as 2023): EMT 358.30(A); RMC "
                         "344.30(B)(1) and IMC 342.30(B)(1); RMC and IMC on straight runs made up with threaded "
                         "couplings that keep stress off the terminations, Table 344.30(B)(2), which 342.30(B)(2) "
                         "also uses; rigid PVC Table 352.30. Each also has to be fastened within 3 ft of every box "
                         "or termination, which this spacing does not check. Local amendments are not applied.",
    "columns": ["EMT", "RMC and IMC", "RMC and IMC straight run, threaded couplings", "PVC"],
    "values": {"1/2": [10, 10, 10, 3], "3/4": [10, 10, 10, 3], "1": [10, 10, 12, 3], "1-1/4": [10, 10, 14, 5],
               "1-1/2": [10, 10, 14, 5], "2": [10, 10, 16, 5], "2-1/2": [10, 10, 16, 6], "3": [10, 10, 20, 6],
               "3-1/2": [10, 10, 20, 7], "4": [10, 10, 20, 7]},
})
PVC_LIGHT_MAKER = 0.85  # low planning estimate for an ordinary hanger, not a product minimum
SUPPORT_SECTION = {"EMT": "358.30(A)", "RMC": "344.30(B)(1)", "IMC": "342.30(B)(1)", "PVC40": "Table 352.30",
                   "PVC80": "Table 352.30"}


def _given(d, key) -> bool:
    return d.get(key) not in (None, "")


def _factor(table: str) -> float:
    return float(next(iter(tables.TABLES[table]["values"].values())))


def _strut_word(raw) -> str:
    word = " ".join(str(raw).strip().lower().replace("-", " ").replace("_", " ").split())
    if word not in STRUT_ROWS:
        raise ValueError(f"Input 'strut' is {raw!r}. It takes 'single' or 'back to back'. Ask which strut is on "
                         "the rack.")
    return word


def _insulation_name(raw, where: str) -> str:
    name = str(raw).strip()
    try:
        tables.insulation_table(name)
    except ValueError as exc:
        if "was given as" in str(exc):
            raise ValueError(f"Wire {where}: {exc}")
        raise ValueError(f"Insulation {raw!r} {where}: this calculator has weights for THHN, THWN-2, XHHW-2, and "
                         f"bare wire, and no weight for {name}. It cannot weigh this wire.")
    return name


def _coupling_count(spacing: float) -> float:
    """The most couplings' worth one hanger can carry: couplings every 10 ft stick, set where they load the middle
    support of two equal spans the most. A load at d ft from the hanger puts g(1 - d / spacing) on it, with
    g(t) = t (3 - t^2) / 2. At 10 ft spacing this is 11/8: one coupling at the middle of each span."""
    best = 0.0
    for k in range(1000):
        a = STICK_FT * k / 1000.0
        total, d = 0.0, a - STICK_FT * int(spacing / STICK_FT + 2)
        while d <= spacing:
            if abs(d) <= spacing:
                t = 1.0 - abs(d) / spacing
                total += t * (3.0 - t * t) / 2.0
            d += STICK_FT
        best = max(best, total)
    return best


def _pipe(r, rw, i: int) -> dict:
    """One raceway: its type, size, empty weight per foot at the heavy and light ends, and outside diameter."""
    kind = methods.pipe_kind(need(rw, "type", str), "type")
    local_codes.uses(method=need(rw, "type", str), resolved=local_codes.pipe_word(kind), where=f"raceway {i}")
    size = need(rw, "trade_size", str)
    rows = tables.TABLES["conduit_weight_lb_per_100ft"]["values"]
    if size not in rows:
        raise ValueError(f"Raceway {i} is {size} inch {NAME[kind]}. This calculator weighs 1/2 through 4 inch pipe "
                         "only. Read the trade size back and ask.")
    emt, rmc = (float(v) for v in rows[size])
    label = f'{size}" {NAME[kind]}'
    coup = tables.TABLES["pipe_coupling_weight_lb"]["values"][size]
    if kind == "EMT":
        hi = lo = emt
        coupling = coup[0]
    elif kind == "RMC":
        hi = lo = rmc
        coupling = coup[1]
    elif kind == "IMC":
        # The table has no IMC weight. Loading a rod it is rigid, the heavier; holding a rod down it is EMT. IMC is
        # steel with a wall thicker than EMT's, so EMT is a true floor.
        hi, lo = rmc, emt
        coupling = coup[1]
        r.step(f"Raceway {i}: {label} weighed between EMT and rigid",
               "the table has no IMC weight. Loading a rod it is weighed as rigid, the heavier. Holding a rod down "
               "it is weighed as EMT, the lighter steel pipe. Its outside diameter is taken as rigid's",
               f"rigid {fmt(rmc)}, EMT {fmt(emt)} lb per 100 ft", f"{rmc / 100:.3f} and {emt / 100:.3f} lb/ft")
    else:
        pvc = tables.TABLES["pvc_conduit_weight_lb_per_100ft"]["values"][size]
        keyed = float(pvc[0 if kind == "PVC40" else 1])
        coupling = coup[2]
        r.use_table("pvc_conduit_weight_lb_per_100ft")
        hi, lo = keyed, keyed * PVC_LIGHT_MAKER
        r.step(f"Raceway {i}: {label} weighed as PVC", "PVC from JM Eagle's published sheet. The high estimate "
               f"uses the sheet weight and the low estimate uses {fmt(PVC_LIGHT_MAKER)} times it for ordinary hangers",
               f"{fmt(keyed)} lb per 100 ft", f"{hi / 100:.3f} and {lo / 100:.3f} lb/ft")
    od = float(tables.lookup("conduit_od_in", size, "RMC" if kind != "EMT" else "EMT"))
    return {"label": label, "kind": kind, "size": size, "pipe": hi / 100.0, "pipe_lo": lo / 100.0, "od": od,
            "coupling": float(coupling), "strap": float(tables.TABLES["pipe_strap_weight_lb"]["values"][size])}


def _wire(r, rw, i: int, rack_ins):
    """Every wire row in one raceway. Returns (heavy lb per foot, light lb per foot, parts for the step, wire area,
    wire count, a note on the fill when a row's insulation was not given, and every wire's diameter)."""
    if rw.get("conductors") in (None, ""):
        raise ValueError(f"Missing input: conductors for raceway {i}. Ask what wire is in that pipe: how many, what "
                         "size, copper or aluminum. If it is empty, give an empty list and I weigh it empty. "
                         "Do not guess.")
    rows = rw["conductors"]
    if not isinstance(rows, list):
        raise ValueError(f"Input 'conductors' for raceway {i} has to be a list of wire rows, each with size, count, "
                         "and material, or an empty list for an empty pipe. Ask the user.")
    total, light, parts, area, n, sized = 0.0, 0.0, [], 0.0, 0, []
    diams, items = [], []
    for j, cnd in enumerate(rows, 1):
        if not isinstance(cnd, dict):
            raise ValueError(f"Wire row {j} in raceway {i} has to say size, count, and material. Ask the user.")
        size = need(cnd, "size", str)
        count = need(cnd, "count", int, minimum=0, maximum=COUNT_MAX)
        if not _given(cnd, "material"):
            raise ValueError(f"Missing input: material for wire row {j} in raceway {i}. Ask copper or aluminum. "
                             "Copper weighs about three times as much. Do not guess.")
        metal = tables.mat(cnd["material"])
        for fact in ins_reader.place_facts(cnd.get("insulation")):
            local_codes.uses(material=metal, size=size, where=f"raceway {i}", **fact)
        ins_reader.chicago_cable_check(r, cnd.get("insulation"), f" in raceway {i}")
        if _given(cnd, "insulation"):
            ins = _insulation_name(cnd["insulation"], f"on wire row {j} in raceway {i}")
        else:
            ins = rack_ins
        if ins:
            r.use_table(tables.insulation_table(ins))
            ww = wl = tables.wire_weight_lb_per_ft(metal, size, ins)
        else:
            thhn = tables.wire_weight_lb_per_ft(metal, size, "THHN")
            xhhw = tables.wire_weight_lb_per_ft(metal, size, "XHHW-2")
            r.use_table("thhn_diameter_in")
            r.use_table("xhhw_diameter_in")
            ins, ww = ("XHHW-2", xhhw) if xhhw > thhn else ("THHN", thhn)
            wl = min(thhn, xhhw)
            other = "THHN" if ins == "XHHW-2" else "XHHW-2"
            bigger = tables.wire_area_in2(size, ins) >= tables.wire_area_in2(size, other)
            said = f"#{size}" if size.isdigit() and len(size) <= 2 else size
            sized.append(f"{said} sized as {ins}, the {'larger' if bigger else 'heavier'} wire, because the "
                         "insulation was not given")
            r.step(f"Raceway {i}, wire row {j}: insulation not given",
                   "the heavier of THHN and XHHW-2 is used for weight and for fit. Holding a rod down, the lighter",
                   f"THHN {thhn:.4f} vs XHHW-2 {xhhw:.4f} lb/ft", f"{ins}, {ww:.4f} lb/ft")
        total += ww * count
        light += wl * count
        area += tables.wire_area_in2(size, ins) * count
        n += count
        diams.extend([float(tables.wire_diameter_in(size, ins))] * count)
        items.append((tables.wire_area_in2(size, ins), count))
        parts.append(f"{count} x {ww:.4f} ({size} {metal} {ins})")
    return total, light, parts, area, n, sized, (diams, items)


def _fit_in_pipe(r, it, i: int, area: float, n: int, sized, diams=(), items=()):
    """Wire that certainly cannot go in the pipe is refused: by geometry, the same rule conduit-fill uses (two side by
    side wider than the bore, equal wires past the best known packing, or more wire area than the bore). Over the
    code's fill limit gets a warning that points to conduit-fill."""
    if n == 0:
        return
    from .calc_conduit_fill import _geometry
    inside = tables.conduit_area_in2(it["kind"], it["size"])
    pct = area / inside * 100
    r.use_table("conduit_id_in")
    r.use_table("conduit_fill_limit")
    bore = float(tables.lookup("conduit_id_in", it["size"], it["kind"]))
    geo = _geometry(list(diams), bore, area / inside) if diams else ("pass", "", "")
    if pct > 100 or geo[0] == "fail":
        r.use_table("circle_packing_ratio")
        raise ValueError(f"Raceway {i}, {it['label']}: {area:.2f} sq in of wire in a pipe {inside:.2f} sq in inside, "
                         f"{pct:.0f} percent. " + (geo[2] or "No pipe holds that.") + " Check the trade size and the "
                         "wire with the user.")
    limits = tables.TABLES["conduit_fill_limit"]["values"]
    key = "1 conductor" if n == 1 else "2 conductors" if n == 2 else "over 2 conductors"
    r.use_table("conduit_area_printed_in2")
    # the pack's one fill computation, the same as conduit-fill: printed areas and Chapter 9 Note 7
    fc = tables.fill_check(it["kind"], it["size"], limits[key], items, len({a for a, _ in items}) == 1)
    if not fc["ok"]:
        r.warn(f"Raceway {i}, {it['label']}, is {edge_pct(pct, (float(limits[key]),))} percent full, over the {limits[key]} percent fill limit for "
               f"{key}" + (f", with the {'; '.join(sized)}" if sized else "") +
               ". The weight is figured, but run conduit-fill on that pipe.")


def _least_share(entries):
    """The smallest share of the hanger one rod can carry. Each entry is (lever, light, heavy): the rod carries lever
    x weight. Each weight may sit anywhere from light to heavy. The least share takes each weight at an end; this
    walks to it (Dinkelbach). Returns (share, load on the rod, hanger, the weights taken)."""
    w = [hi for _, _, hi in entries]
    for _ in range(60):
        H = sum(w)
        L = sum(c * x for (c, _, _), x in zip(entries, w))
        ratio = L / H if H > 0 else 1.0
        new = [hi if c < ratio else lo for c, lo, hi in entries]
        if new == w:
            break
        w = new
    H = sum(w)
    L = sum(c * x for (c, _, _), x in zip(entries, w))
    return (L / H if H > 0 else 1.0), L, H, w


def _rod_cases(items, xs, span, side, strut_opts, strut_mid):
    """One rod, positions known. The lever of each pipe on this rod is (span - x) / span for the left rod and
    x / span for the right. A positive lever holds the rod down; a negative one lifts it.
    Returns the rod's loads at each end of the weights, and which strut each case took."""
    lev = [((span - x) / span if side == "left" else x / span) for x in xs]
    cs = (span - strut_mid) / span if side == "left" else strut_mid / span
    s_lo = min(strut_opts, key=lambda t: t[1])
    s_hi = max(strut_opts, key=lambda t: t[1])
    s_hold = s_hi if cs > 0 else s_lo        # the strut that loads this rod most
    s_worst = s_lo if cs > 0 else s_hi       # the strut that holds it down least
    hi = [it["P"] for it in items]
    lo = [it["P_lo"] for it in items]
    lo_w = [it["P_lo_w"] for it in items]
    end = [it["P_end"] for it in items]
    most = sum(c * (h if c > 0 else l) for c, h, l in zip(lev, hi, lo)) + cs * s_hold[1]
    # The most a rod can carry: the pipes that relieve it at their lightest, ending at this hanger.
    most_end = sum(c * (h if c > 0 else e) for c, h, e in zip(lev, hi, end)) + cs * s_hold[1]
    least = sum(c * (l if c > 0 else h) for c, h, l in zip(lev, hi, lo)) + cs * s_worst[1]
    # The FAIL even at the light end: the worst hanger itself, with every weight at its light end.
    least_w = sum(c * (l if c > 0 else h) for c, h, l in zip(lev, hi, lo_w)) + cs * s_worst[1]
    # The lift FAIL: the weights at the end that holds the rod down, every pipe running through, the strut that
    # holds it down least.
    fav = sum(c * (h if c > 0 else l) for c, h, l in zip(lev, hi, lo)) + cs * s_worst[1]
    # A lift is a FAIL only when the rod lifts with either strut. This one is with the strut that holds it down most.
    fav_hold = sum(c * (h if c > 0 else l) for c, h, l in zip(lev, hi, lo)) + cs * s_hold[1]
    ends = sum(c * (e if c > 0 else h) for c, h, e in zip(lev, hi, end)) + cs * s_worst[1]
    # A longest gap alone cannot guarantee the counterweight. For each extreme, remove
    # only the favorable reactions whose equal local spans have not been established.
    unknown = [(c, e) for c, e, it in zip(lev, end, items) if not it["span_given"]]
    no_relief = most_end - sum(c * e for c, e in unknown if c < 0)
    no_hold = ends - sum(c * e for c, e in unknown if c > 0)
    strut_entry = (cs, s_lo[1], s_hi[1])
    sh_b = _least_share([(c, l, h) for c, l, h in zip(lev, lo, hi)] + [strut_entry])
    sh_c = _least_share([(c, e, h) for c, e, h in zip(lev, end, hi)] + [strut_entry])
    strut_b = s_hi[0] if sh_b[3][-1] == s_hi[1] and s_hi[1] != s_lo[1] else s_lo[0]
    strut_c = s_hi[0] if sh_c[3][-1] == s_hi[1] and s_hi[1] != s_lo[1] else s_lo[0]
    lifters = [it["label"] for it, c in zip(items, lev) if c < 0]
    holders = [it["label"] for it, c in zip(items, lev) if c > 0]
    return {"most": most, "most_end": most_end, "fav_hold": fav_hold, "s_hold": s_hold[0], "least": least,
            "least_w": least_w, "fav": fav, "ends": ends, "share_b": sh_b, "share_c": sh_c,
            "strut_worst": s_worst[0], "strut_b": strut_b, "strut_c": strut_c, "lifters": lifters,
            "holders": holders, "cs": cs, "no_relief": no_relief, "no_hold": no_hold}


def _strut_note(word, strut_given, past):
    if strut_given:
        return ""
    if word == "single":
        return ", with the single strut, because the strut was not given"
    return (", with the back to back strut, which leaves this rod the smaller share of the hanger, because the strut "
            "was not given" + (f" and its middle sits past the {past} rod" if past else ""))


def _weights_rest_on(items, strut_given, wire_unsaid):
    what = ["the couplings and straps"]
    if any(it["kind"] in ("PVC40", "PVC80") for it in items):
        what.append("the PVC weights, which vary by maker")
    if any(it["kind"] == "IMC" for it in items):
        what.append("the IMC, weighed between EMT and rigid")
    if wire_unsaid:
        what.append("the insulation that was not given")
    if not strut_given:
        what.append("the strut, single or back to back")
    return ", ".join(what[:-1]) + (" and " if len(what) > 1 else "") + what[-1]


def _split_check(r, name, case, cap, rod, strut_given, past, rests_on, b2b_lb, s_lo_lb):
    """One rod with the positions given. Returns (state, line, the strut the deciding case took)."""
    most1, least1 = round(case["most"], 1), round(case["least"], 1)
    worst_lo1 = round(case["least_w"], 1)
    fav1, ends1 = round(case["fav"], 1), round(case["ends"], 1)
    end1, hold1 = round(case["most_end"], 1), round(case["fav_hold"], 1)
    note = _strut_note(case["strut_worst"], strut_given, past)
    shown = fav1 if fav1 < 0 and hold1 < 0 else end1
    title = f"{name}: {fmt(shown, 1)} lb against {fmt(cap, 0)} lb for {rod} in rod"
    if fav1 < 0 and hold1 >= 0:
        # The strut is not named, and the two struts disagree: it lifts with one and holds with the other.
        r.check(title, True,
                f"MARGINAL: this rod lifts {fmt(-fav1, 1)} lb with the {case['strut_worst']} strut and holds "
                f"{fmt(hold1, 1)} lb with the {case['s_hold']} strut. The strut was not given. Ask which strut is on "
                f"the rack; with the {case['strut_worst']} strut the rack rocks, so move the pipes or the rods. "
                f"Within the rod table. {NOT_CHECKED}.")
        return "marginal", (f"Rod MARGINAL: the {name.lower()} lifts with the {case['strut_worst']} strut and holds "
                            f"with the {case['s_hold']} strut. Ask which strut is on the rack. {NOT_CHECKED}"), None
    if fav1 < 0:
        r.check(f"{name}: {fmt(fav1, 1)} lb, lifted, not loaded", False,
                f"Lifted {fmt(-fav1, 1)} lb{note}. The rack rocks. Move the pipes or the rods.")
        return "fail", (f"{name.lower()} lifted {fmt(-fav1, 1)} lb{note}. The rack rocks. Move the pipes or "
                        "the rods"), case["strut_worst"]
    if worst_lo1 > cap:
        r.check(title, False, f"Over by {never_zero(worst_lo1 - cap, fmt(worst_lo1 - cap, 1))} lb at the light end of the weights.")
        return "fail", (f"{name.lower()} {fmt(worst_lo1, 1)} lb even at the light end of the weights, over the "
                        f"{fmt(cap, 0)} lb rod table for {rod} in rod by {fmt(worst_lo1 - cap, 1)} lb"), None
    if least1 < 0:
        r.check(title, True,
                f"MARGINAL: this rod can lift {fmt(-least1, 1)} lb{note}, with the pipes that hold it down at the "
                f"light end of their weights and the pipes that lift it at the heavy end. It rests on {rests_on}. The "
                "maker's "
                f"weights for them settle it, or move the outboard pipe in. Within the rod table. {NOT_CHECKED}.")
        return "marginal", (f"Rod MARGINAL: the {name.lower()} can lift at the light end of the weights. It rests on "
                            f"{rests_on}. {NOT_CHECKED}"), case["strut_worst"]
    if ends1 < 0:
        clears = "Move the outboard pipe in, or add a third rod"
        if not strut_given and case["cs"] > 0 and ends1 + case["cs"] * (b2b_lb - s_lo_lb) >= 0:
            clears += ", or hang it on back to back strut"
        verb = "ends" if len(case["holders"]) == 1 else "end"
        r.check(title, True,
                f"MARGINAL: this rod {ENDS_HERE}. If the {', '.join(case['holders'])} {verb} here it lifts "
                f"{fmt(-ends1, 1)} lb{note}. {clears}. Within the rod table. {NOT_CHECKED}.")
        return "marginal", (f"Rod MARGINAL: the {name.lower()} {ENDS_HERE}. {clears}. {NOT_CHECKED}"), \
            case["strut_worst"]
    if most1 <= cap < end1:
        r.check(title, True,
                f"MARGINAL: {fmt(end1, 1)} lb if the {', '.join(case['lifters'])} on the other side "
                f"{'ends' if len(case['lifters']) == 1 else 'end'} at this hanger, over the table by "
                f"{fmt(end1 - cap, 1)} lb; {fmt(most1, 1)} lb if it runs through, within it. This rod holds only if "
                "the pipes on the other side run through this hanger; a pipe that ends here weighs far less on it. "
                "A larger rod clears it, or move the heavy pipes toward the middle and run it again. "
                f"{NOT_CHECKED}.")
        return "marginal", (f"Rod MARGINAL: the {name.lower()} {fmt(end1, 1)} lb if the pipes on the other side end "
                            f"here, over the {fmt(cap, 0)} lb rod table for {rod} in rod. It holds only if they run "
                            "through this hanger. A larger rod clears it, or move the heavy pipes toward the middle "
                            f"and run it again. {NOT_CHECKED}"), None
    if most1 > cap:
        through = f" The load is {fmt(most1, 1)} lb with the outboard pipes running through." if end1 > most1 else ""
        r.check(title, True,
                f"MARGINAL: {fmt(end1, 1)} lb at the heavy end of the weights, over the table by "
                f"{fmt(end1 - cap, 1)} lb.{through} {fmt(worst_lo1, 1)} lb at the light end, within it. "
                f"It rests on {rests_on}: the maker's weights for "
                f"them settle it. {NOT_CHECKED}.")
        return "marginal", (f"Rod MARGINAL: the {name.lower()} {fmt(end1, 1)} lb at the heavy end of the weights, "
               f"over the {fmt(cap, 0)} lb rod table for {rod} in rod, and {fmt(worst_lo1, 1)} lb at the light "
                            f"end, within it. The maker's weights for {rests_on} settle it. {NOT_CHECKED}"), None
    if case["no_relief"] > cap >= case["most_end"] or case["no_hold"] < -1e-9 <= case["ends"]:
        risks = []
        if case["no_relief"] > cap:
            risks.append(f"{fmt(case['no_relief'], 1)} lb against {fmt(cap, 0)} lb without outboard relief")
        if case["no_hold"] < -1e-9:
            risks.append(f"{fmt(-case['no_hold'], 1)} lb of lift without the balancing pipes")
        risk = " or ".join(risks)
        ask = "Confirm the local spans and which pipes end here. The longest gap alone cannot establish relief."
        r.check(title, True, f"MARGINAL: {fmt(end1, 1)} lb assumes equal spans. This rod could see {risk}. "
                             f"{ask} {NOT_CHECKED}.")
        return "marginal", f"Rod MARGINAL: {name.lower()} could see {risk}. {ask} {NOT_CHECKED}", None
    share_b, _, _, _ = case["share_b"]
    share_c, Lc, Hc, _ = case["share_c"]
    if share_b * 100 < MARGINAL_SHARE:
        note_b = _strut_note(case["strut_b"], strut_given, past)
        r.check(title, True,
                f"MARGINAL: {share_b * 100:.1f}% of the hanger{note_b}. Nearly all of the rack hangs on the other "
                "rod, and "
                f"a bump or an uneven neighbor can lift this side. {CLEAR_SHARE} Within the rod table. {NOT_CHECKED}.")
        return "marginal", (f"Rod within the table, but MARGINAL: the {name.lower()} carries under "
                            f"{fmt(MARGINAL_SHARE)}% of the hanger and can lift. {CLEAR_SHARE} {NOT_CHECKED}"), \
            case["strut_b"]
    if share_c * 100 < MARGINAL_SHARE:
        note_c = _strut_note(case["strut_c"], strut_given, past)
        r.check(title, True,
                f"MARGINAL: {share_c * 100:.1f}% of the hanger{note_c} if the pipes nearest this rod end at this "
                "hanger. It carries its share only if they run through; a pipe that ends here weighs far less on it. "
                f"{CLEAR_SHARE} Within the rod table. {NOT_CHECKED}.")
        return "marginal", (f"Rod within the table, but MARGINAL: the {name.lower()} can carry under "
                            f"{fmt(MARGINAL_SHARE)}% of the hanger if the pipes nearest it end here. {CLEAR_SHARE} "
                            f"{NOT_CHECKED}"), case["strut_c"]
    r.check(title, True, f"Within the rod table, {edge_pct(end1 / cap * 100)}% of it. {NOT_CHECKED}.")
    return "pass", None, None


def _bound_check(r, up, half_light, least, cap, rod):
    """No positions: the packed bound against the table, and the least a rod can carry. Returns (state, line)."""
    up1, half1 = round(up, 1), round(half_light, 1)
    share, L_least, H_least, ends_only = least
    if half1 > cap:
        r.check(f"The heavier rod: at least {fmt(half1, 1)} lb against {fmt(cap, 0)} lb for {rod} in rod", False,
                f"Over by {never_zero(half1 - cap, fmt(half1 - cap, 1))} lb. One rod carries at least half the hanger wherever the pipes sit, "
                "even at the light end of the weights.")
        return "fail", (f"the heavier rod at least {fmt(half1, 1)} lb, half the hanger, over the {fmt(cap, 0)} lb rod "
                        f"table for {rod} in rod by {fmt(half1 - cap, 1)} lb")
    title = f"Each rod: up to {fmt(up1, 1)} lb against {fmt(cap, 0)} lb for {rod} in rod"
    if up1 > cap:
        r.check(title, True,
                f"MARGINAL: up to {fmt(up1, 1)} lb if the heavy pipes sit against one rod, over the table by "
                f"{fmt(up1 - cap, 1)} lb. Half the hanger, {fmt(half1, 1)} lb, is within it. Give each pipe's "
                f"position. {NOT_CHECKED}.")
        return "marginal", (f"Rod MARGINAL: each rod up to {fmt(up1, 1)} lb if the heavy pipes sit against one rod, "
                            f"over the {fmt(cap, 0)} lb rod table for {rod} in rod. Give each pipe's position. "
                            f"{NOT_CHECKED}")
    if share * 100 < MARGINAL_SHARE:
        why = " and the pipes nearest it end at this hanger" if ends_only else ""
        r.check(title, True,
                f"MARGINAL: with no positions, a rod can carry as little as {fmt(L_least, 1)} lb, {share * 100:.1f}% "
                "of "
                f"the hanger, if the pipes sit packed against the other rod{why}. Nearly all of the rack would hang on "
                f"one rod, and a bump can lift the other. Give each pipe's position. Within the rod table. "
                f"{NOT_CHECKED}.")
        return "marginal", (f"Rod MARGINAL: with no positions, a rod can carry under {fmt(MARGINAL_SHARE)}% of the "
                            f"hanger if the pipes sit against the other rod. Give each pipe's position. {NOT_CHECKED}")
    r.check(title, True,
            f"Within the rod table, {edge_pct(up1 / cap * 100)}% of it, with the pipes packed against it. "
            f"{BETWEEN[0].upper() + BETWEEN[1:]}. {NOT_CHECKED}.")
    return "pass", None


def _support_checks(r, items, spacing):
    """The hanger spacing against the code's support spacing for each pipe. Returns (fail lines, marginal lines)."""
    r.use_table("conduit_support_spacing_ft")
    rows = tables.TABLES["conduit_support_spacing_ft"]["values"]
    fails, margs, seen = [], [], set()
    for it in items:
        key = (it["kind"], it["size"])
        if key in seen:
            continue
        seen.add(key)
        row = rows[it["size"]]
        sec = SUPPORT_SECTION[it["kind"]]
        if it["kind"] == "EMT":
            limit, straight = row[0], None
        elif it["kind"] in ("RMC", "IMC"):
            limit, straight = row[1], row[2]
        else:
            limit, straight = row[3], None
        if spacing <= limit:
            continue
        if straight is not None and spacing <= straight:
            r.check(f"Support spacing, {it['label']}: {fmt(spacing)} ft against {fmt(limit)} ft, {sec}", True,
                    f"MARGINAL: over {fmt(limit)} ft is allowed up to {fmt(straight)} ft only on a straight run with "
                    "threaded couplings, Table 344.30(B)(2). Confirm the run is straight and the couplings are "
                    "threaded, or hang it at 10 ft.")
            margs.append(f"Support MARGINAL: {it['label']} at {fmt(spacing)} ft needs a straight run with threaded "
                         "couplings")
        else:
            top = straight if straight is not None else limit
            r.check(f"Support spacing, {it['label']}: {fmt(spacing)} ft against {fmt(top)} ft, {sec}", False,
                    f"Over the code's support spacing by {fmt(spacing - top)} ft. Add hangers.")
            fails.append(f"{it['label']} hung at {fmt(spacing)} ft, over the {fmt(top)} ft support spacing of {sec}")
    if not fails and not margs:
        r.step("Support spacing", "the hanger spacing against the code's spacing for each pipe: EMT 358.30, rigid "
               "344.30, IMC 342.30, PVC Table 352.30", f"{fmt(spacing)} ft", "within for every pipe")
    return fails, margs


@register("trapeze-weight", "What a loaded trapeze rack weighs and what each rod carries.", EXAMPLE, TALK,
          contract=True)
def trapeze_weight(inputs: dict) -> Result:
    raceways = inputs.get("raceways")
    if raceways in (None, "", []):
        raise ValueError("Missing input: raceways. Ask every pipe on the tier, left to right, its type and size, and "
                         "the wire in it. Do not guess.")
    if not isinstance(raceways, list):
        raise ValueError("Input 'raceways' has to be a list of pipes, left to right. Ask the user.")
    spacing = need(inputs, "hanger_spacing_ft", float)
    if spacing < SPACING_FT[0]:
        raise ValueError(f"Input 'hanger_spacing_ft' is {fmt(spacing)}. Hangers closer than {fmt(SPACING_FT[0])} ft "
                         "(3 in) are not worked here: the pipe is resting on its supports, not spanning between them, "
                         "and the 1.25 for pipe running on over the hangers does not describe it. Read the spacing "
                         "back and ask.")
    if spacing > SPACING_FT[1]:
        raise ValueError(f"Input 'hanger_spacing_ft' is {fmt(spacing)}. That is the longest gap between hangers in "
                         f"feet, and it has to be {fmt(SPACING_FT[1])} or less. If the user said inches (96 for 8 feet), "
                         "give it in feet, or as '8 ft'. Read it back and ask.")
    rods = need(inputs, "rods_per_hanger", int)
    if rods not in (1, 2):
        raise ValueError(f"Input 'rods_per_hanger' is {rods}. It has to be 1, a single rod hanger, or 2, a trapeze. "
                         "With three or more rods the split depends on how stiff the strut is, and I do not do that.")
    rod = tables.norm_trade_size(need(inputs, "rod_size", str))
    rod_table = tables.TABLES["threaded_rod_load_lb"]["values"]
    if rod not in rod_table:
        raise ValueError(f"Rod size {rod} is not in the rod table. It has {', '.join(rod_table)} inch. Ask what rod "
                         "is hung.")
    rod_d = float(Fraction(rod))

    if rods == 1:
        extra = [k for k in ("rod_spacing_in", "strut") if _given(inputs, k)]
        extra += [f"position_in on raceway {i}" for i, rw in enumerate(raceways, 1)
                  if isinstance(rw, dict) and _given(rw, "position_in")]
        if extra:
            raise ValueError("With one rod on each hanger there is no rod spacing, no strut, and no split. The one rod "
                             "carries its one pipe, so " + ", ".join(extra) + (" do" if len(extra) > 1 else " does") +
                             " not belong. Ask if it is one rod or two. If it is two, set rods_per_hanger to 2.")
        if len(raceways) != 1:
            raise ValueError(f"One rod carries one pipe here, and {len(raceways)} were given. Ask if it is a trapeze "
                             "with two rods. If each pipe hangs from its own rod, run them one at a time. If they "
                             "share one rod, this calculator does not cover it.")
        span = 0.0
    else:
        if not _given(inputs, "rod_spacing_in"):
            raise ValueError("Missing input: rod_spacing_in. Ask how far apart the two rods are, center to center, in "
                             "inches. The split between the rods hangs on it. Do not guess.")
        span = need(inputs, "rod_spacing_in", float)
        if not ROD_SPACING_IN[0] <= span <= ROD_SPACING_IN[1]:
            raise ValueError(f"Input 'rod_spacing_in' is {fmt(span)}. That is inches between the rods, and it has to "
                             f"land between {fmt(ROD_SPACING_IN[0])} and {fmt(ROD_SPACING_IN[1])}. If the user said feet (2 "
                             "for 24 inches), give it in inches, or as '2 ft'. Read it back and ask.")

    r = Result("trapeze-weight", "Trapeze rack weight and rod load", inputs, {})
    for t in ("threaded_rod_load_lb", "conduit_weight_lb_per_100ft", "conduit_od_in", "pipe_hardware_allowance",
              "hanger_end_of_run_factor", "pipe_coupling_weight_lb", "pipe_strap_weight_lb",
              "pipe_ends_at_hanger_factor", "pipe_through_hanger_least_factor"):
        r.use_table(t)
    hw = _factor("pipe_hardware_allowance")
    end = _factor("hanger_end_of_run_factor")
    ends_f = _factor("pipe_ends_at_hanger_factor")
    thru_f = _factor("pipe_through_hanger_least_factor")
    r.step("Rods on each hanger", "as given", "", f"{rods}, {rod} in rod")
    if rods == 2:
        r.step("Rod spacing, center to center", "as given", "", inches(span))

    # pipe and wire, raceway by raceway
    rack_ins = _insulation_name(inputs["insulation"], "for the whole rack") if _given(inputs, "insulation") else None
    for fact in ins_reader.place_facts(inputs.get("insulation")):
        local_codes.uses(**fact, where="the rack")
    items, wire_unsaid = [], False
    for i, rw in enumerate(raceways, 1):
        if not isinstance(rw, dict):
            raise ValueError(f"Raceway {i} has to say its type, trade size, and the wire in it. Ask the user.")
        it = _pipe(r, rw, i)
        wire, wire_lo, parts, area, n, sized, (diams, wire_items) = _wire(r, rw, i, rack_ins)
        wire_unsaid = wire_unsaid or bool(sized)
        _fit_in_pipe(r, it, i, area, n, sized, diams, wire_items)
        it["w"] = it["pipe"] * hw + wire
        it["w_lo"] = it["pipe_lo"] * hw + wire_lo
        sub = f"{it['pipe']:.3f} x {fmt(hw)}" + ("".join(f" + {p}" for p in parts) if parts else " + no wire")
        if parts:
            r.step(f"Raceway {i}: {it['label']}, pipe with hardware plus wire",
                   f"pipe lb/ft x {fmt(hw)} for hardware + sum of (count x wire lb/ft). This is the light end of the "
                   "hardware; the couplings and straps are added on the hanger",
                   sub, f"{it['w']:.4f} lb/ft")
        else:
            r.step(f"Raceway {i}: {it['label']}, an empty pipe",
                   f"pipe lb/ft x {fmt(hw)} for hardware. No wire, because the list is empty. The couplings and straps "
                   "are added on the hanger", sub, f"{it['w']:.4f} lb/ft")
        it["pos_given"] = _given(rw, "position_in")
        if rods == 2 and it["pos_given"]:
            it["x"] = need(rw, "position_in", float)
        it["span_given"] = _given(rw, "equal_span_ft")
        it["relief_span"] = spacing
        if it["span_given"]:
            local_span = need(rw, "equal_span_ft", float)
            if rods != 2 or not it["pos_given"] or not SPACING_FT[0] <= local_span <= spacing:
                raise ValueError(f"Raceway {i}: equal_span_ft needs two rods, pipe positions and confirmed equal "
                                 f"local spans between {SPACING_FT[0]} and {fmt(spacing)} ft.")
            it["relief_span"] = local_span
            r.step(f"Raceway {i}, equal local spans", "for balancing credit only. Heavy loads still use the "
                   "longest spacing", "", f"{fmt(local_span)} ft")
        items.append(it)
    W = sum(it["w"] for it in items)
    r.step("Rack weight per foot", "sum of every raceway", " + ".join(f"{it['w']:.4f}" for it in items),
           f"{W:.3f} lb/ft")

    outboard = any(it["pos_given"] and not 0 <= it["x"] <= span for it in items)
    if outboard:
        pvc_items = [it for it in items if it["kind"] in ("PVC40", "PVC80")]
        for it in pvc_items:
            it["w_lo"] -= it["pipe_lo"] * hw
        if pvc_items:
            r.step("PVC balancing weight", "The exact PVC product and hardware weight have not been established. "
                   "No empty conduit or hardware weight is credited at the light end on this outboard rack.",
                   ", ".join(it["label"] for it in pvc_items), "conductor weight only")

    n_coup = _coupling_count(spacing)
    for it in items:
        it["one"] = it["w"] * spacing
        base = it["one"] * end
        # The heavy end of the hardware: the couplings where they load this hanger most, and one strap. Where the
        # 5 percent already covers more, it stands.
        heavy_hw = it["pipe"] * spacing * end + it["coupling"] * n_coup + it["strap"]
        light_hw = it["pipe"] * hw * spacing * end
        it["extra"] = max(0.0, heavy_hw - light_hw)
        it["P"] = base + it["extra"]
        it["P_lo"] = it["w_lo"] * it["relief_span"] * thru_f
        it["P_lo_w"] = it["w_lo"] * spacing * end
        it["P_end"] = it["w_lo"] * it["relief_span"] * ends_f
    r.step("Each raceway, one spacing", "lb/ft x longest hanger spacing",
           "; ".join(f"{it['w']:.4f} x {fmt(spacing)}" for it in items), "; ".join(f"{it['one']:.2f} lb" for it in items))
    r.step("Each raceway on the worst hanger", f"one spacing x {fmt(end)}: pipe runs on over the hangers, and the "
           "hanger next to the end of a run carries more than one spacing",
           "; ".join(f"{it['one']:.2f} x {fmt(end)}" for it in items),
           "; ".join(f"{it['one'] * end:.2f} lb" for it in items))
    r.step("Couplings and straps, heavy end",
           f"one coupling on every {fmt(STICK_FT)} ft stick, set where it loads this hanger most ({n_coup:.3f} "
           f"couplings' worth at {fmt(spacing)} ft), and one strap on each pipe. Added where it is more than the "
           f"{fmt(hw)} covers",
           "; ".join(f"{it['coupling']:.3f} x {n_coup:.3f} + {it['strap']:.2f}" for it in items),
           "; ".join(f"+{it['extra']:.2f} lb" for it in items))
    r.step("Each raceway on the worst hanger, heavy end", "with the pipe at its heavy weight, the couplings, and the "
           "straps. This loads the rods", "", "; ".join(f"{it['P']:.2f} lb" for it in items))
    r.step("Each raceway, light end", f"holding a rod down: light-end weight per foot, x "
           f"{thru_f:g} if it runs through this hanger (the least a through hanger carries on equal spans), x "
           f"{ends_f:g} if it ends here",
           "; ".join(f"{it['w_lo']:.4f} x {fmt(it['relief_span'])}" for it in items),
           "; ".join(f"{it['P_lo']:.2f} or {it['P_end']:.2f} lb" for it in items))
    r.step("Each raceway on the worst hanger, light end", f"light-end weight per foot, x "
           f"{fmt(end)}. A rod over its table even here fails",
           "; ".join(f"{it['w_lo']:.4f} x {fmt(spacing)} x {fmt(end)}" for it in items),
           "; ".join(f"{it['P_lo_w']:.2f} lb" for it in items))
    pipes_lb = sum(it["P"] for it in items)
    pipes_lo = sum(it["P_lo_w"] for it in items)

    split = False
    strut_lb, strut_lo_lb, strut_lo, strut_hi = 0.0, 0.0, 0.0, span
    strut_given = _given(inputs, "strut")
    strut_opts, b2b_lb = [], 0.0
    if rods == 2:
        n_pos = sum(1 for it in items if it["pos_given"])
        if 0 < n_pos < len(items):
            missing = [str(i) for i, it in enumerate(items, 1) if not it["pos_given"]]
            raise ValueError("Missing input: position_in on raceway " + ", ".join(missing) + ". Positions go on every "
                             "pipe or on none. Ask the user to hook their tape on the left rod and read the distance to the "
                             "middle of each pipe, in inches. Do not guess.")
        split = n_pos == len(items)
        if split:
            for i, it in enumerate(items, 1):
                x = it["x"]
                if not -POSITION_REACH_IN <= x <= span + POSITION_REACH_IN:
                    raise ValueError(f"Raceway {i} is at {fmt(x)} in from the left rod. A pipe has to sit between "
                                     f"{fmt(POSITION_REACH_IN)} in left of the left rod and {fmt(POSITION_REACH_IN)} in "
                                     "right of the right rod. If the user said feet, give it in inches. Ask.")
                need_in = it["od"] / 2 + rod_d / 2
                for side, at in (("left", 0.0), ("right", span)):
                    if abs(x - at) < need_in - 1e-9:
                        raise ValueError(f"Raceway {i} at {fmt(x)} in sits on the {side} rod. {fmt(it['od'] / 2, 2)} in "
                                         f"of pipe plus {fmt(rod_d / 2, 2)} in of rod need {fmt(need_in, 2)} in from the "
                                         "rod to the pipe's center. Read the position back. If the user said feet, give it "
                                         "in inches. Ask.")
            for a in range(len(items)):
                for b in range(a + 1, len(items)):
                    p, q = items[a], items[b]
                    need_in = (p["od"] + q["od"]) / 2
                    if abs(p["x"] - q["x"]) < need_in - 1e-9:
                        raise ValueError(f"Raceways {a + 1} and {b + 1} overlap. They sit at {fmt(p['x'])} and "
                                         f"{fmt(q['x'])} in, {fmt(abs(p['x'] - q['x']))} in apart, and pipes "
                                         f"{fmt(p['od'], 3)} and {fmt(q['od'], 3)} in across need {fmt(need_in, 3)} in "
                                         "between centers. If one sits above the other, that is a second tier, and "
                                         "a second tier is not covered here. Read the positions back and ask.")
            r.step("Where the pipes sit", "as given, center of each pipe in inches from the left rod", "",
                   ", ".join(fmt(it["x"]) for it in items))
            strut_lo = min([-STRUT_PAST_ROD_IN] + [it["x"] - it["od"] / 2 - STRUT_PAST_PIPE_IN for it in items])
            strut_hi = max([span + STRUT_PAST_ROD_IN] + [it["x"] + it["od"] / 2 + STRUT_PAST_PIPE_IN for it in items])
        else:
            sum_od = sum(it["od"] for it in items)
            clear = span - rod_d
            if sum_od > clear + 1e-9:
                raise ValueError(f"The pipes add up to {fmt(sum_od, 2)} in of pipe and there is {fmt(clear, 2)} in "
                                 "between the rods. They don't fit between the rods. A pipe hung outside the rods "
                                 "needs positions. Ask for each pipe's position_in, or the real rod spacing.")
            strut_lo, strut_hi = -STRUT_PAST_ROD_IN, span + STRUT_PAST_ROD_IN
        word = _strut_word(inputs["strut"]) if strut_given else "back to back"
        strut_rows = tables.TABLES["strut_weight_lb_per_ft"]["values"]
        lbft = float(strut_rows[STRUT_ROWS[word]])
        lbft_lift = lbft if strut_given else float(strut_rows[STRUT_ROWS["single"]])
        r.use_table("strut_weight_lb_per_ft")
        if not strut_given:
            r.step("Strut", "not given, so back to back is weighed, the heavier one, for the rod loads and the worst "
                   "hanger. The lifted-rod check and the under-10-percent check take whichever leaves the rod less, "
                   "usually single, the lighter one", "",
                   f"{fmt(lbft)} lb/ft for the loads, {fmt(lbft_lift)} lb/ft for the lift and 10 percent checks")
        strut_len = strut_hi - strut_lo
        r.step("Strut length", f"from {fmt(STRUT_PAST_ROD_IN)} in past each rod, or {fmt(STRUT_PAST_PIPE_IN)} in past "
               "the outermost pipe edge, whichever reaches farther",
               f"{fmt(strut_lo, 3)} to {fmt(strut_hi, 3)} in from the left rod", f"{fmt(strut_len, 3)} in")
        strut_lb = lbft * strut_len / 12.0
        strut_lo_lb = lbft_lift * strut_len / 12.0
        b2b_lb = float(strut_rows[STRUT_ROWS["back to back"]]) * strut_len / 12.0
        strut_opts = [(word, strut_lb)] if strut_given else [("single", strut_lo_lb), ("back to back", strut_lb)]
        r.step("Strut weight", f"lb/ft x length / 12, {word}. Not multiplied by {fmt(end)}",
               f"{fmt(lbft)} x {fmt(strut_len, 3)} / 12", f"{fmt(strut_lb, 3)} lb")
    else:
        r.step("Strut", "one rod, so no strut is weighed", "", "0 lb")

    H = pipes_lb + strut_lb
    H_lo = pipes_lo + strut_lo_lb
    r.step("Load on the worst hanger", "sum of each raceway on the worst hanger at the heavy end + strut",
           f"{pipes_lb:.2f} + {strut_lb:.3f}", f"{fmt(H, 1)} lb")

    cap = float(rod_table[rod])
    rests_on = _weights_rest_on(items, strut_given, wire_unsaid)
    lift_loads, lift_notes, results = None, None, []
    strut_mid = (strut_lo + strut_hi) / 2
    if rods == 2 and split:
        xs = [it["x"] for it in items]
        right = (sum(it["P"] * it["x"] for it in items) + strut_lb * strut_mid) / span
        left = H - right
        r.step("Right rod (levers about the left rod)",
               "(sum of load x position + strut weight x position of its middle) / rod spacing",
               "(" + " + ".join(f"{it['P']:.2f} x {fmt(it['x'])}" for it in items) +
               f" + {strut_lb:.3f} x {fmt(strut_mid, 3)}) / {fmt(span)}", f"{fmt(right, 1)} lb")
        r.step("Left rod", "hanger load - right rod", f"{fmt(H, 1)} - {fmt(right, 1)}", f"{fmt(left, 1)} lb")
        past = "left" if strut_mid < 0 else "right" if strut_mid > span else ""
        cases = {side: _rod_cases(items, xs, span, side, strut_opts, strut_mid) for side in ("left", "right")}
        rod_loads, lift_loads, lift_notes = [], [], []
        for side in ("left", "right"):
            name = f"{side.capitalize()} rod"
            case = cases[side]
            # The heavier pipes on the far side of a rod lift it: its load at the heavy end takes the pipes that
            # lift it at their light end. When nothing lifts it, that is the plain lever split.
            if case["lifters"]:
                lifted = round(case["fav"], 1) < 0 and round(case["fav_hold"], 1) < 0
                most = case["fav"] if lifted else case["most_end"]
            else:
                most = case["most_end"] = case["most"] = left if side == "left" else right
            rod_loads.append((name, most))
            lift_loads.append((name, most))
            lift_notes.append(_strut_note(case["strut_worst"], strut_given, past))
            if case["lifters"]:
                r.step(f"{name}, ends of the weights",
                       "on equal spans, pipes that load it at the heavy end and pipes that lift it at the light end, "
                       "ending at this hanger (x 0.375); then running through; then the other way round", "",
                       f"{fmt(case['most_end'], 1)} lb at most, {fmt(case['most'], 1)} lb with every pipe running "
                       f"through, {fmt(case['least'], 1)} lb at least")
                if case["no_relief"] > case["most_end"] or case["no_hold"] < case["ends"]:
                    r.step(f"{name}, local spans unconfirmed",
                           "omit favorable pipe reactions with no confirmed equal spans, one extreme at a time",
                           "", f"{fmt(case['no_hold'], 1)} to {fmt(case['no_relief'], 1)} lb")
            state, line, used = _split_check(r, name, case, cap, rod, strut_given, past, rests_on, b2b_lb, strut_lo_lb)
            results.append((state, line))
            lift_notes[-1] = _strut_note(used, strut_given, past) if used else ""
            if not strut_given and used == "back to back":
                why = (f"the strut's middle sits past the {past} rod, and " if past else "") + \
                      f"the heavier strut leaves the {name.lower()} less"
                r.step(f"{name}: lift and 10 percent checks use back to back",
                       f"{why}. The check takes the strut that leaves it with less", "",
                       f"{name.lower()} {fmt(case['least'], 1)} lb at least, with back to back")
    elif rods == 2:
        order = sorted(items, key=lambda it: -it["P"] / it["od"])
        at, pack_mom, where = rod_d / 2, 0.0, []
        for it in order:
            c = at + it["od"] / 2
            pack_mom += it["P"] * c
            where.append(f"{it['label']} {it['P']:.2f} lb, {it['P'] / it['od']:.2f} lb per inch, at {fmt(c, 4)}")
            at = c + it["od"] / 2
        far = (pack_mom + strut_lb * span / 2) / span
        up = H - far
        half = H_lo / 2
        r.step("Split between the rods: not worked, so a bound is worked",
               f"no positions were given. {BETWEEN[0].upper() + BETWEEN[1:]}. The pipes are packed against one rod, "
               "clear of it and of each other, heaviest per inch of width first. That order loads the rod the most",
               "; ".join(where), "centers in inches from the rod")
        r.step("Each rod, upper bound (pipes packed against it)",
               "hanger - (sum of load x distance from the rod + strut x its middle) / rod spacing. Both rods get the "
               "same figure",
               f"{fmt(H, 1)} - ({fmt(pack_mom, 1)} + {fmt(strut_lb, 3)} x {fmt(span / 2)}) / {fmt(span)} = "
               f"{fmt(H, 1)} - {fmt(far, 1)}", f"{fmt(up, 1)} lb")
        r.step("Each rod, lower bound", "half the hanger at the light end of the weights. One rod always carries at "
               "least this", f"{fmt(H_lo, 1)} / 2", f"{fmt(half, 1)} lb")
        least = _least_no_positions(items, span, rod_d, strut_opts)
        r.step("Each rod, the least it can carry",
               "every pipe between the rods and packed against the other rod, each weight at the end that leaves "
               "this rod the smallest share", "",
               f"{fmt(least[1], 1)} lb, {least[0] * 100:.1f}% of the hanger")
        rod_loads = [("Each rod", up)]
        results.append(_bound_check(r, up, half, least, cap, rod))
    else:
        r.step("Load on the one rod", "the whole hanger at the heavy end", "", f"{fmt(H, 1)} lb")
        rod_loads = [("The rod", H)]
        L1, Llo = round(H, 1), round(H_lo, 1)
        title = f"The rod: {fmt(L1, 1)} lb against {fmt(cap, 0)} lb for {rod} in rod"
        if Llo > cap:
            r.check(title, False, f"Over by {never_zero(Llo - cap, fmt(Llo - cap, 1))} lb at the light end of the weights.")
            results.append(("fail", f"the rod {fmt(Llo, 1)} lb even at the light end of the weights, over the "
                                    f"{fmt(cap, 0)} lb rod table for {rod} in rod by {fmt(Llo - cap, 1)} lb"))
        elif L1 > cap:
            r.check(title, True, f"MARGINAL: {fmt(L1, 1)} lb at the heavy end of the weights, over the table by "
                    f"{fmt(L1 - cap, 1)} lb. {fmt(Llo, 1)} lb at the light end, within it. It rests on {rests_on}: the "
                    f"maker's weights for them settle it. {NOT_CHECKED}.")
            results.append(("marginal", f"Rod MARGINAL: the rod {fmt(L1, 1)} lb at the heavy end of the weights, over "
                                        f"the {fmt(cap, 0)} lb rod table for {rod} in rod, and {fmt(Llo, 1)} lb at the "
                                        f"light end, within it. The maker's weights for {rests_on} settle it. "
                                        f"{NOT_CHECKED}"))
        else:
            r.check(title, True, f"Within the rod table, {edge_pct(L1 / cap * 100)}% of it. {NOT_CHECKED}.")
            results.append(("pass", None))

    sup_fails, sup_margs = _support_checks(r, items, spacing)
    failed = [line for state, line in results if state == "fail"] + sup_fails
    marginal = [line for state, line in results if state == "marginal"] + sup_margs

    if split:
        loads = ", ".join(f"{name.lower()} {fmt(L, 1)} lb" for name, L in rod_loads)
    elif rods == 2:
        loads = (f"each rod up to {fmt(rod_loads[0][1], 1)} lb, with the pipes packed against it, because no positions "
                 f"were given. Half the hanger at the light end of the weights is {fmt(H_lo / 2, 1)} lb. This is "
                 f"{BETWEEN}")
    else:
        loads = f"one rod {fmt(H, 1)} lb"
    loads_line = f"{loads}. These are the numbers for the rod and its anchor"
    if split and any(c["lifters"] for c in cases.values()) and any(not it["span_given"] for it in items):
        loads_line = f"{loads}. These loads assume equal spans. Verify local spans before sizing rods or anchors."
    if failed:
        table_line = "FAIL: " + "; ".join(failed) + f". {NOT_CHECKED}"
    elif marginal:
        table_line = marginal[0]
    else:
        table_line = f"Rod within the table. {NOT_CHECKED}"
    answer = {"load on each rod": loads_line, "rod table": table_line}
    if failed:
        answer = {"rod table": table_line, "load on each rod": loads_line}
    if rods == 2:
        if split:
            pattern = "; ".join(f"{it['label']} {fmt(it['P'], 1)} lb at {fmt(it['x'])} in" for it in items)
            answer["for the strut"] = (f"each pipe's load and where it sits, from the left rod: {pattern}; the strut "
                                       f"itself {fmt(strut_lb, 1)} lb. {STRUT_BEAM}")
        else:
            pattern = "; ".join(f"{it['label']} {fmt(it['P'], 1)} lb" for it in items)
            answer["for the strut"] = (f"each pipe's load: {pattern}; the strut itself {fmt(strut_lb, 1)} lb. Where "
                                       f"they sit is not known without positions. {STRUT_BEAM}")
    answer.update({
        "worst hanger carries": f"{fmt(H, 1)} lb",
        "rack weight": f"{W:.2f} lb/ft, with the hardware allowance. Couplings and straps are added on the hanger",
        "counted": "only the listed pipes. Anything else on these rods is not counted",
        "not counted": "the rod's own weight on the anchor, and a strut longer than the pipes need",
    })
    if chicago.on():
        # Chicago limits where PVC may be used (352.10 as amended, 352.12(F)). The calculator cannot see where the
        # run goes, so it says the limits and does not change the verdict. Weights and support spacing are unchanged.
        pvc = sorted({it["label"] for it in items if it["kind"] in ("PVC40", "PVC80")})
        if pvc:
            r.use_table("chicago_wiring_methods")
            _, _, said = chicago.method("PVC")
            answer["in Chicago"] = (f"PVC on this rack ({', '.join(pvc)}) is {said}. Check the run is one of those "
                                    "uses")
            r.warn(f"City of Chicago: PVC is {said}. This calculator cannot see where the run goes, so the verdict "
                   "does not change. The weights and support spacing here are unchanged in Chicago.")
    r.answer = answer

    r.warn("This checks the rod and nothing else. The rod table carries a large margin, so the rod is rarely what "
           "gives out. The anchor, the strut's span, and the deck usually go first, and none of them is checked here. "
           "Take the rod loads to the anchor maker's table. For the strut, take each pipe's load and where it sits to "
           "the strut maker's beam table.")
    r.warn("Only the listed pipes are counted. Another trade's pipe, a pull box, cable tray, or a second tier on these "
           "rods is not. Neither is the rod's own weight on the anchor, or a strut longer than the pipes need.")
    if rods == 2:
        r.warn(f"The strut is a beam. {fmt(H, 0)} lb on {fmt(span)} in between rods has to stay inside the strut "
               "maker's beam table for that span and that pattern of loads. A load at the middle of the strut bends it "
               "twice as hard as the same load spread along it. That is not checked here.")
    r.warn("Pulling wire adds load. A pull through the rack drags the pipes along the strut, and the tension at a "
           "bend pulls sideways and down on the nearest hanger. Do not pull hard against a rack that is just hung.")
    r.warn(f"The {fmt(end)} covers the hanger next to the end of a run. A loose or missing hanger doubles the load on "
           "the next one, and that is not in the number.")
    r.warn("No seismic bracing is figured here.")
    marginal_strut = ""
    if marginal and lift_notes and any(lift_notes):
        note = [n for (state, _), n in zip(results, lift_notes) if state == "marginal"]
        note = note[0] if note else ""
        if "sits past the" in note:
            marginal_strut = "Back to back strut, its middle past the " + note.split("sits past the ")[1] + ". "
        elif "back to back" in note:
            marginal_strut = "Back to back strut, which leaves this rod the smaller share. "
        elif note:
            marginal_strut = "Single strut, because the strut was not given. "
    r.figure_svg = _figure(items, rod_loads, lift_loads, cap, rod, span, rod_d, strut_lb, strut_lo, strut_hi, H, W,
                           spacing, failed, marginal, split, marginal_strut)
    return r


def _least_no_positions(items, span, rod_d, strut_opts):
    """No positions: the least one rod can carry, with every pipe between the rods and packed against the other rod,
    every order tried up to seven pipes. Returns (share, load, hanger, whether it needs pipes that end here)."""
    s_lo = min(lb for _, lb in strut_opts)
    s_hi = max(lb for _, lb in strut_opts)
    strut_entry = (0.5, s_lo, s_hi)
    orders = (itertools.permutations(items) if len(items) <= 7
              else [sorted(items, key=lambda it: -it["P"] / it["od"])])
    best_c = best_b = None
    for order in orders:
        at, lev = rod_d / 2, []
        for it in order:
            c = at + it["od"] / 2
            lev.append(c / span)
            at = c + it["od"] / 2
        b = _least_share([(c, it["P_lo"], it["P"]) for c, it in zip(lev, order)] + [strut_entry])
        c_ = _least_share([(c, it["P_end"], it["P"]) for c, it in zip(lev, order)] + [strut_entry])
        if best_b is None or b[0] < best_b[0]:
            best_b = b
        if best_c is None or c_[0] < best_c[0]:
            best_c = c_
    ends_only = best_b[0] * 100 >= MARGINAL_SHARE > best_c[0] * 100
    return best_c[0], best_c[1], best_c[2], ends_only


def _marginal_tag(line):
    """The short line across the top of the picture for a MARGINAL, and what clears it. The tag holds about 100
    characters."""
    if "Confirm the local spans" in line:
        return ("MARGINAL: verify local spans before taking relief.",
                line.split("MARGINAL: ")[1].split(". Confirm")[0] + ".")
    m = re.match(r"Rod MARGINAL: the (left|right) rod can lift", line)
    if m:
        return (f"MARGINAL: the {m.group(1)} rod can lift at the light end of the weights.",
                "The makers' weights settle it, or move the outboard pipe in.")
    m = re.match(r"Rod MARGINAL: the (left|right) rod holds only if", line)
    if m:
        return (f"MARGINAL: the {m.group(1)} rod lifts if the pipes holding it end here.",
                "Move the outboard pipe in, or add a third rod.")
    m = re.match(r"Rod MARGINAL: the (left|right) rod ([\d,.]+) lb at the heavy end", line)
    if m:
        return (f"MARGINAL: {m.group(1)} rod over the table only at the heavy end.",
                "The makers' weights for the couplings and straps settle it.")
    m = re.match(r"Rod within the table, but MARGINAL: the (left|right) rod can carry under", line)
    if m:
        return (f"MARGINAL: the {m.group(1)} rod carries under 10% if the pipes near it end here.", CLEAR_SHARE)
    m = re.match(r"Rod within the table, but MARGINAL: the (left|right) rod carries under", line)
    if m:
        return f"MARGINAL: the {m.group(1)} rod carries under 10% and can lift.", CLEAR_SHARE
    m = re.match(r"Support MARGINAL: (.+) at ([\d.]+) ft needs", line)
    if m:
        return (f"MARGINAL: {m.group(1)} at {m.group(2)} ft: straight run, threaded couplings only.",
                "Confirm the run is straight with threaded couplings, or hang it at 10 ft.")
    return line.split(". ")[0] + ".", ""


def _figure(items, rod_loads, lift_loads, cap, rod, span, rod_d, strut_lb, strut_lo, strut_hi, H, W, spacing, failed,
            marginal, split, marginal_strut="") -> str:
    c = svg.Canvas(900, 560, "Trapeze rack",
                   f"Section through the worst hanger, {fmt(spacing)} ft longest spacing, {rod} in rod, pipes to scale "
                   "across")
    if failed:
        short = failed[0].replace(", with the single strut, because the strut was not given", " with a single strut")
        short = re.sub(r", with the back to back strut, which leaves this rod the smaller share of the hanger, because "
                       r"the strut was not given( and its middle sits past the (left|right) rod)?",
                       " with a back to back strut", short)
        if len(short) > 96:     # the tag holds about 100 characters across the picture
            short = short.replace(", half the hanger,", " (half the hanger),")
            short = short.replace(" lb rod table for ", " lb table, ")
        c.verdict(28, 96, False, short[0].upper() + short[1:])
    elif marginal and split:
        tag, clear = _marginal_tag(marginal[0])
        c.tag(28, 96, f"{tag} {NOT_CHECKED}", svg.ACCENT_TINT, svg.COPPER, svg.INK, 14, anchor="start")
        c.text(28, 168, marginal_strut + clear, 12.5, svg.INK, "start", "600")
    elif marginal and "can carry under" in marginal[0]:
        c.tag(28, 96, f"MARGINAL: a rod can carry under 10%. Give each pipe's position. {NOT_CHECKED}",
              svg.ACCENT_TINT, svg.COPPER, svg.INK, 14, anchor="start")
    elif marginal and marginal[0].startswith("Support"):
        c.tag(28, 96, f"{_marginal_tag(marginal[0])[0]} {NOT_CHECKED}", svg.ACCENT_TINT, svg.COPPER, svg.INK, 14,
              anchor="start")
    elif marginal:
        c.tag(28, 96, f"MARGINAL: up to {fmt(rod_loads[0][1], 0)} lb of {fmt(cap, 0)}. Give each pipe's position. "
              f"{NOT_CHECKED}", svg.ACCENT_TINT, svg.COPPER, svg.INK, 14, anchor="start")
    else:
        c.tag(28, 96, f"Rod within the table. {NOT_CHECKED}", svg.OK_TINT, svg.OK, svg.OK, 14, anchor="start")
    c.text(28, 130, "Only the listed pipes are counted. The anchor, the strut span, and the deck usually give out "
           "first.", 12.5, svg.INK, "start", "700")
    strut_txt = f" + {fmt(strut_lb, 1)} lb strut" if strut_lb > 0 else ", no strut"
    two = span > 0
    # Every line of text sits above the deck, where no rod can run through it.
    c.text(28, 150, f"Worst hanger: {fmt(spacing)} ft x {W:.1f} lb/ft x 1.25, couplings and straps{strut_txt} = "
           f"{fmt(H, 0)} lb", 13, svg.INK, "start", "600")
    if two and not split:
        c.text(28, 168, f"Positions were not given. Each rod up to {fmt(rod_loads[0][1], 0)} lb, with the pipes packed "
               "against it. Worked with every pipe between the rods.", 12.5, svg.INK, "start", "600")

    max_od = max(it["od"] for it in items)
    if two and not split:
        # positions not given: draw the pipes spread out between the rods
        gap = (span - sum(it["od"] for it in items)) / (len(items) + 1)
        x = 0.0
        for it in items:
            x += gap + it["od"] / 2
            it["x_draw"] = x
            x += it["od"] / 2
    elif two:
        for it in items:
            it["x_draw"] = it["x"]
    if two:
        lo = min([strut_lo, 0.0] + [it["x_draw"] - it["od"] / 2 for it in items])
        hi = max([strut_hi, span] + [it["x_draw"] + it["od"] / 2 for it in items])
    else:
        lo, hi = 0.0, max_od + 4.0
    width_in = max(hi - lo, 1.0)
    s = min(560.0 / width_in, 110.0 / max_od)
    cx = 450.0
    x0 = cx - (lo + hi) / 2 * s      # pixel x of the left rod
    strut_top = 400.0
    strut_h = min(1.625 * s, 28.0)
    anchor_bottom = DECK_Y + DECK_H + 12
    if two:
        rod_xs = [x0, x0 + span * s]
        sx0, sx1 = x0 + strut_lo * s, x0 + strut_hi * s
        loads = rod_loads if split else [rod_loads[0], rod_loads[0]]
    else:
        rod_xs = [cx]
        loads = rod_loads

    # deck and anchors
    c.rect(60, DECK_Y, 780, DECK_H, svg.BG, svg.INK, 1.5)
    for hx in range(66, 836, 14):
        c.line(hx, DECK_Y + DECK_H, hx + 10, DECK_Y, svg.MUTED, 1)
    c.text(840, DECK_Y + DECK_H + 14, "deck", 11, svg.SECONDARY, "end", "600")
    lifts = lift_loads if split else loads
    for k, (rx, (name, L), (_, LL)) in enumerate(zip(rod_xs, loads, lifts)):
        L1 = round(L, 1)
        lift1 = round(LL, 1)
        # With no positions the bound over the table is a doubt, not a failure: only half the hanger over it fails.
        bad = (L1 > cap or lift1 < 0) if split else (not two and L1 > cap) or (two and round(H / 2, 1) > cap)
        doubt = two and not split and not bad and L1 > cap
        col = svg.RISK if bad else svg.COPPER if doubt else svg.INK
        c.rect(rx - 7, DECK_Y + DECK_H, 14, 12, svg.INK, svg.INK, 1)
        if split and lift1 < 0:
            lab = f"lifted {fmt(-lift1, 1 if -lift1 < 10 else 0)} lb"  # 0.1 lb must not print as 0
        elif two and not split:
            lab = f"up to {fmt(L1, 0)} lb of {fmt(cap, 0)}"
        else:
            lab = f"{fmt(L1, 0)} lb of {fmt(cap, 0)}"
        fill, stroke = ((svg.RISK_TINT, svg.RISK) if bad else (svg.ACCENT_TINT, svg.COPPER) if doubt
                        else (svg.BG, svg.INK))
        if not two:
            # one pipe hung from one rod in a clevis loop around the pipe
            it = items[0]
            rr = it["od"] / 2 * s
            cy = strut_top - rr
            loop_r = rr + 5
            c.line(rx, anchor_bottom, rx, cy - loop_r - 8, col, max(rod_d * s, 3.5))
            c.rect(rx - 9, cy - loop_r - 10, 18, 8, svg.INK, svg.INK, 1, rx=2)
            c.circle(rx, cy, loop_r, "none", svg.INK, 3)
            c.tag(rx + 14, 260, lab, fill, stroke, stroke, 13, anchor="start")
        else:
            c.line(rx, anchor_bottom, rx, strut_top + strut_h + 10, col, max(rod_d * s, 3.5))
            c.rect(rx - 8, strut_top + strut_h, 16, 6, svg.INK, svg.INK, 1)
            c.tag(rx - 10 if k == 0 else rx + 10, 290, lab, fill, stroke, stroke, 13,
                  anchor="end" if k == 0 else "start")

    if two:
        c.rect(sx0, strut_top, sx1 - sx0, strut_h, svg.STEEL, svg.INK, 1.5, rx=2)

    for it in items:
        it["x_px"] = (rod_xs[0] + it["x_draw"] * s) if two else cx
        rr = it["od"] / 2 * s
        c.circle(it["x_px"], strut_top - rr, rr, svg.STEEL, svg.INK, 1.5)
        c.circle(it["x_px"], strut_top - rr, rr * 0.86, svg.ACCENT_TINT, svg.INK, 1)
    xs = [it["x_px"] for it in items]
    tight = any(abs(b - a) < 80 for a, b in zip(xs, xs[1:]))
    ly = (strut_top + strut_h + 22) if two else strut_top + 30
    for i, it in enumerate(items):
        y = ly + (34 if tight and i % 2 else 0)
        c.text(it["x_px"], y, it["label"], 12, svg.INK, "middle", "700")
        c.text(it["x_px"], y + 15, f"{it['w']:.1f} lb/ft", 11.5, svg.SECONDARY, "middle")

    if two:
        c.dim(rod_xs[0], 224, rod_xs[1], 224, f'{fmt(span)}" rod to rod', 0)
        if split:
            c.caption("Pipes and strut to scale across, rod length is not. Rod loads come from levers about the left "
                      "rod.")
        else:
            c.caption(f"Pipes placed for the picture only: {BETWEEN}.")
    else:
        c.caption("Pipe to scale across, rod length is not. The one rod carries the whole hanger.")
    return c.render()
