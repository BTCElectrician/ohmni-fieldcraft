"""Conduit fill: do these wires fit in this pipe, and what is the smallest pipe that takes them."""
from __future__ import annotations

import functools
import itertools
import math

from . import chicago, svg, methods, tables
from . import local_codes
from . import insulation as ins_reader
from .core import edge_pct, Result, fmt, need, register, yes_no, article

TRADE_SIZES = ["1/2", "3/4", "1", "1-1/4", "1-1/2", "2", "2-1/2", "3", "3-1/2", "4", "5", "6"]

EXAMPLE = {
    "conduit_type": "EMT",
    "trade_size": "3",
    "conductors": [{"size": "500", "count": 4, "insulation": "THHN"}, {"size": "3", "count": 1, "insulation": "THHN"}],
    "nipple": False,
}

TALK = [
    "What kind of pipe: EMT, rigid, IMC, or PVC? If PVC, schedule 40 or 80?",
    "What size pipe, in inches trade size, or do you want the smallest that works?",
    "Every wire going in it: size, how many, and the insulation (THHN, THWN-2, XHHW-2, or bare). The ground is "
    "one of the wires, every time: its size, and bare or insulated.",
    "For number 8 and larger: is any of it compact stranded? It says COMPACT on the jacket or the reel tag, and it is "
    "common on aluminum. If it is, read its outside diameter off the cable sheet.",
    "Is it a nipple, 24 inches or shorter? Yes or no.",
]
MAX_WIRES = 1000

# The pack's own figure, not a code value: compact stranding and solid wire run about 5 to 11 percent under the
# table's stranded diameter in the examples that motivated this approximation (Table 8's Note 3 puts compact bare
# stranding about 9 percent smaller). The screen takes the thin end of that range, 11 percent: a fill that fails
# even then is a FAIL, not a question about the jacket. It is a screening input, and the actual product's diameter
# controls.
THIN_FACTOR = 0.89
# A typed diameter under this share of the bare stranded metal is a slip (radius, millimeters), not a wire. Looser
# than THIN_FACTOR on purpose: it only refuses figures no real compact or solid wire reaches.
OD_FLOOR_FACTOR = 0.85
COMPACT_FROM = "8"            # compact stranding is made in 8 AWG and larger

_KINDS = {"THHN": "THHN", "THWN": "THWN", "THWN2": "THWN-2", "XHHW": "XHHW", "XHHW2": "XHHW-2", "BARE": "bare"}
_IGNORE = {"CU", "COPPER", "AL", "ALUMINUM", "ALUMINIUM", "STRANDED", "WIRE", "INSULATION", "CONDUCTOR", "GROUND",
           "GREEN", "TYPE"}
_DOUBT = {"OR", "EITHER", "MAYBE", "PROBABLY", "AND"}


def _limit_percent(n: int, nipple: bool) -> float:
    t = tables.TABLES["conduit_fill_limit"]["values"]
    if nipple:
        return t["nipple 24 in or less"]
    if n == 1:
        return t["1 conductor"]
    if n == 2:
        return t["2 conductors"]
    return t["over 2 conductors"]


def _limit_rule() -> str:
    """The fill rule as the worksheet prints it, read from the same table _limit_percent uses."""
    t = tables.TABLES["conduit_fill_limit"]["values"]
    return (f"1 wire {t['1 conductor']}%, 2 wires {t['2 conductors']}%, more than 2 wires {t['over 2 conductors']}%, "
            f"nipple {t['nipple 24 in or less']}%")


def _words(text: str) -> list:
    """Split what the user said into words, keeping THWN-2 and XHHW-2 whole and splitting THHN-THWN-2 into two."""
    s = str(text).upper()
    for ch in "/,|&()+;":
        s = s.replace(ch, " ")
    out = []
    for w in s.split():
        parts = [p for p in w.replace(".", "").split("-") if p]
        merged = []
        for p in parts:
            if p == "2" and merged:
                merged[-1] += "2"
            else:
                merged.append(p)
        out += merged
    return out


def _aof(row: dict, d: float) -> float:
    """A conductor's area: the printed Table 5 or 8 figure for a table diameter, else pi / 4 x d squared to 4 places
    (a diameter off the cable sheet, or a compact wire at its thinnest)."""
    return row.get("printed", {}).get(round(d, 6)) or tables.wire_area_from_d(d)


def _read_insulation(raw, row: int, has_od: bool):
    """The insulation names the user gave (one, or two or more joined by "or" or in a list when they are not sure), each read
    by the one insulation reader (insulation.py), and the words compact or solid."""
    try:
        alts = ins_reader.alternatives(raw, f"insulation on row {row}")
    except ValueError as exc:
        raise ValueError(f"{exc} RHW, THW, USE and the rest run fatter than THHN; with one of them, give the wire's "
                         "outside diameter off the cable sheet as od_in.") from None
    kinds, compact, solid = [], False, False
    for a in alts:
        compact = compact or "compact" in a.build
        solid = solid or "solid" in a.build
        try:
            ins_reader.diameter_table(a)
        except ValueError:
            if not has_od:
                raise ValueError(f"Insulation on row {row} was given as {raw!r}, and {a.name} has no diameter table "
                                 "here. This pack reads THHN, THWN, THWN-2, XHHW, XHHW-2, and bare. RHW, THW, USE and "
                                 "cable run fatter. Ask what is printed on the jacket, or give the wire's outside "
                                 "diameter off the cable sheet as od_in.") from None
        if a.name not in kinds:
            kinds.append(a.name)
    return kinds, compact, solid


def _table_d(size: str, kind: str):
    """Keyed diameter for a name the pack has a table for, or None for one it does not (only reached with od_in)."""
    try:
        name = ins_reader.diameter_table(ins_reader.resolve(kind, build_ok=True))
    except ValueError:
        return None, None
    return name, float(tables.lookup(name, size))


def _enclosing(circles) -> float:
    """Smallest circle that holds the given (x, y, r) circles, as a diameter. A convex search, so it settles."""
    px = sum(x for x, _, _ in circles) / len(circles)
    py = sum(y for _, y, _ in circles) / len(circles)
    f = lambda a, b: max(math.hypot(a - x, b - y) + r for x, y, r in circles)
    best, step = f(px, py), max(r for _, _, r in circles)
    while step > 1e-7:
        moved = False
        for dx, dy in ((step, 0), (-step, 0), (0, step), (0, -step), (step, step), (-step, -step), (step, -step),
                       (-step, step)):
            v = f(px + dx, py + dy)
            if v < best - 1e-12:
                best, px, py, moved = v, px + dx, py + dy, True
                break
        if not moved:
            step /= 2.0
    return 2.0 * best


GEO_TOL = 1e-9   # inches: float error only. Geometry fails only when strictly wider; equal is a fit with no room


def packing_need(n: int, d: float):
    """The bore n equal wires of diameter d need in the best known packing, or None past the table. Geometry, not a
    code value (circle_packing_ratio)."""
    row = tables.TABLES["circle_packing_ratio"]["values"].get(str(n))
    return None if row is None else row * d


@functools.lru_cache(maxsize=512)
def _all_lay_in(ds: tuple, D: float) -> bool:
    """Whether the search finds a place for every wire. Each trade size is asked at both ends of the wire diameters,
    and a held edition asks again on the other edition's tables: the same question, so it is worked once (fuzzing
    found runs over 2 s, 2026-12-18)."""
    return len(svg.pack_circles([d / 2 for d in ds], D / 2, tries=4000, all_or_none=True)) == len(ds)


def _geometry(diams: list, D: float, frac: float):
    """Assess ideal circular fit. A proven optimum can establish impossibility.
    A best-known layout can establish fit if it fits the bore. An unsuccessful search leaves the fit open.
    A tangent arrangement can be noted separately from an unresolved one.
    """
    ds = sorted(diams, reverse=True)
    tight = ("note", "", "")
    no_room = ("They touch the bore with no clearance at all: they fit, but the pull is as tight as it can be. "
               "This is a note, not a code limit.")
    if len(ds) == 1:
        if ds[0] > D + GEO_TOL:
            return ("fail", f"{ds[0]:.3f} against {D:.3f}",
                    f"One {ds[0]:.3f} in wire is wider than the {D:.3f} in bore.")
        if ds[0] >= D - GEO_TOL:
            return "note", f"{ds[0]:.3f} against {D:.3f}, exactly the bore", no_room
        return "pass", f"{ds[0]:.3f} against {D:.3f}", ""
    two = ds[0] + ds[1]
    if two > D + GEO_TOL:
        return ("fail", f"{ds[0]:.3f} + {ds[1]:.3f} = {two:.3f} against {D:.3f}",
                f"The two largest wires side by side need {two:.3f} in across and the bore is {D:.3f} in. They do "
                "not fit, whatever the percent says.")
    if two >= D - GEO_TOL:
        tight = ("note", f"{ds[0]:.3f} + {ds[1]:.3f} = {two:.3f}, exactly the {D:.3f} bore", no_room)
        if len(ds) == 2:
            return tight
    if abs(ds[0] - ds[-1]) < 1e-9:
        need = packing_need(len(ds), ds[0])
        if need is not None:
            work = (f"{len(ds)} equal wires of {ds[0]:.3f} in, best known packing "
                    f"{tables.TABLES['circle_packing_ratio']['values'][str(len(ds))]:.4f} x {ds[0]:.3f} = {need:.3f} "
                    f"against {D:.3f}")
            # The table rounds the diameter ratio to four decimal places.
            precision = ds[0] * 0.00005 + GEO_TOL
            proven = len(ds) <= 13 or len(ds) == 19
            if proven and need - precision > D:
                return "fail", work, (f"{len(ds)} wires of {ds[0]:.3f} in need about {need:.3f} in across in the "
                                      f"optimal layout, and the bore is {D:.3f} in. They cannot go in, whatever "
                                      "the percent says.")
            if need + precision < D:
                return tight if tight[1] else ("pass", work, "")
    # Code table areas are rounded. The theorem uses the geometric areas of the disks.
    geometric_fraction = sum((d / D) ** 2 for d in ds)
    if geometric_fraction <= 0.5 + 1e-12:
        # Fekete, Keldenich and Scheffer (2019): round wires with total area at most half the bore always lay in.
        return tight if tight[1] else (
            "pass", f"two largest {two:.3f}, under {D:.3f}; geometric wire area {geometric_fraction * 100:.1f}% of the bore, at or under "
            "half, and round wires that take half the bore or less always lay in", "")
    if len(ds) <= 40:
        if _all_lay_in(tuple(ds), D):
            return tight if tight[1] else ("pass", f"a layout was found for all {len(ds)} wires in {D:.3f}", "")
    return ("open", f"fill is {frac * 100:.1f}%; no exact packing was established here",
            "A fitting arrangement was not established. Verify the actual wire and bore dimensions before the pull. "
            "The fill calculation uses the code area limit separately.")


@register("conduit-fill", "Do these wires fit in this pipe, and the smallest pipe that takes them.", EXAMPLE, TALK)
def conduit_fill(inputs: dict) -> Result:
    methods.refuse_alternatives(inputs.get("conduit_type"), "conduit_type")   # a list or "or" is a question
    pipe_said = need(inputs, "conduit_type", str)
    if local_codes.town_on():   # resolved the way the fill table reads it, so every spelling reaches the town
        try:
            said_kind = local_codes.pipe_word(methods.pipe_kind(pipe_said, "conduit_type"))
        except ValueError:
            said_kind = None
        local_codes.uses(method=pipe_said, resolved=said_kind, where="this pipe")
    methods.refuse_alternatives(pipe_said, "conduit_type")      # alternatives are a question, never one of them
    c_kind, c_status, c_text = chicago.method(pipe_said)      # all None off a Chicago run
    if c_status == "not allowed":
        raise ValueError(f"{pipe_said!r} on a City of Chicago job: Chicago has {c_text}, believed to match 14E-3. "
                         "It has no fill table there. Ask what pipe is really going in.")
    kind = methods.pipe_kind(pipe_said, "conduit_type")
    nipple_given = inputs.get("nipple") not in (None, "")
    nipple = yes_no(inputs["nipple"], "nipple") if nipple_given else False
    conductors = inputs.get("conductors") or []
    if not conductors:
        raise ValueError("Missing input: conductors. Ask for each wire size and how many, the ground too. Do not guess.")
    r = Result("conduit-fill", "Conduit fill", inputs, {})
    for t in ("conduit_id_in", "conduit_fill_limit", "conduit_area_printed_in2"):
        r.use_table(t)

    if not isinstance(conductors, list):
        conductors = [conductors]
    rows, n, thin_steps = [], 0, []
    for i, c in enumerate(conductors):
        if not isinstance(c, dict):
            raise ValueError(f"Row {i + 1} of conductors is not shaped like a wire row: {c!r}. Each row is a size, "
                             "a count, and the insulation, like {\"size\": \"500\", \"count\": 4, \"insulation\": "
                             "\"THHN\"}. Ask the user and write it that way.")
        size = need(c, "size", str)
        local_codes.uses(size=size, where=f"row {i + 1} of the conductors")
        count = need(c, "count", int, minimum=1, maximum=MAX_WIRES)
        has_od = c.get("od_in") not in (None, "")
        if c.get("insulation") in (None, "", []):
            raise ValueError(f"Missing input: insulation on row {i + 1} ({count} x {size}). Ask what the wire is: "
                             "THHN, THWN-2, XHHW-2, or bare. Thicker insulation takes more room, so do not guess.")
        ins_raw = c["insulation"]
        for fact in ins_reader.place_facts(ins_raw):
            local_codes.uses(**fact, where=f"row {i + 1} of the conductors")
        ins_reader.chicago_cable_check(r, ins_raw, f" on row {i + 1} of the conductors")
        kinds, compact_word, solid = _read_insulation(ins_raw, i + 1, has_od)
        size_words = str(size).upper().split()
        if "COMPACT" in size_words or "SOLID" in size_words:
            compact_word = compact_word or "COMPACT" in size_words
            solid = solid or "SOLID" in size_words
            size = tables.norm_wire_size(" ".join(w for w in str(size).split() if w.upper() not in ("COMPACT", "SOLID")))
        tables.size_index(size)
        compact_given = c.get("compact") not in (None, "")
        compact = yes_no(c["compact"], f"compact on row {i + 1}") if compact_given else None
        if compact is False and compact_word:
            raise ValueError(f"Row {i + 1} says compact in its words and compact no. Ask which it is.")
        if compact_word:
            compact = True
        thin_made = compact or solid
        od = None
        if has_od:
            od = need(c, "od_in", float, minimum=0.05, maximum=3.0)
            floor = OD_FLOOR_FACTOR * tables.bare_diameter_in(size)
            if od < floor:
                raise ValueError(f"od_in on row {i + 1} is {od} in, thinner than the metal of {article(str(size))} wire (about "
                                 f"{floor:.3f} in even compacted). Read it back: inches, the whole diameter, not the "
                                 "radius or millimeters.")
            top = 3 * tables.bare_diameter_in(size) + 0.25
            if od > top:
                raise ValueError(f"od_in on row {i + 1} is {od} in, more than {top:.2f} in for one {size} wire. Read it "
                                 "back: inches, one conductor, not millimeters or a whole cable.")
        elif thin_made:
            what = "Compact" if compact else "Solid"
            raise ValueError(f"{what} wire is smaller than the table's. Give its diameter off the cable sheet as od_in "
                             f"on row {i + 1} ({count} x {size}), and run it again.")

        known, printed = [], {}
        for k in kinds:
            tname, d = _table_d(size, k)
            if tname:
                r.use_table(tname)
                r.use_table(tables.AREA_TABLE[tname])
                known.append((k, d))
                printed[round(d, 6)] = tables.printed_wire_area_in2(tname, size)   # Table 5 or 8, as printed
        label_one = (str(ins_raw).strip().upper() if not isinstance(ins_raw, list) else " / ".join(kinds)) \
            if len(kinds) == 1 else None
        why = ""
        if od is not None:
            if thin_made or not known:
                d_fat = d_thin = od
                lab_fat = lab_thin = label_one or kinds[0]
                r.step(f"Diameter of one {size} {lab_fat}", "off the cable sheet", f"od_in {od}", f"{od:.3f} in")
            else:
                big = max(known, key=lambda z: z[1])
                d_fat = d_thin = max(od, big[1])
                # A larger stated OD must never reduce the printed area through rounding.
                if d_fat > big[1]:
                    printed[round(d_fat, 6)] = max(max(printed.values()), tables.wire_area_from_d(d_fat))
                lab_fat = lab_thin = label_one or big[0]
                r.step(f"Diameter of one {size} {lab_fat}", "the larger of the typed OD and the table's; a typed "
                       "figure only moves toward the safe side. If the wire is compact, say compact yes",
                       f"larger of {od} and {big[1]}", f"{d_fat:.3f} in")
        else:
            big = max(known, key=lambda z: z[1])
            small = min(known, key=lambda z: z[1])
            d_fat, d_thin = big[1], small[1]
            lab_fat = label_one or big[0]
            lab_thin = label_one or small[0]
            if len(known) > 1 and d_fat != d_thin:
                why = "insulation"
                r.step(f"Diameter of one {size}, insulation not settled", f"{' or '.join(k for k, _ in known)}: "
                       "worked at both ends", f"{small[0]} {d_thin} to {big[0]} {d_fat}", f"{d_thin:.3f} to {d_fat:.3f} in")
            else:
                r.step(f"Diameter of one {size} {lab_fat}", "the table's stranded diameter", "", f"{d_fat:.3f} in")
            if (compact is None and "bare" not in [k for k, _ in known]
                    and tables.size_index(size) >= tables.size_index(COMPACT_FROM)):
                thin_steps.append((f"If the {size} is compact (not said)", f"assumed compact screening diameter: {THIN_FACTOR} x "
                                   "the table diameter (Fieldcraft planning assumption)",
                                   f"{THIN_FACTOR} x {d_thin}", f"{THIN_FACTOR * d_thin:.3f} in"))
                d_thin = THIN_FACTOR * d_thin
                why = why or "compact"
        a = printed.get(round(d_fat, 6)) or tables.wire_area_from_d(d_fat)
        r.step(f"Area of one {size} {lab_fat}", "the area Chapter 9 Table 5 (Table 8 for bare) prints; a diameter "
               "off the cable sheet is pi / 4 x diameter squared, to 4 places" if round(d_fat, 6) in printed else
               "pi / 4 x diameter squared, to 4 places",
               f"pi / 4 x {d_fat:.3f} x {d_fat:.3f}", f"{a:.4f} sq in")
        if od is not None:
            cands = [(lab_fat, d_fat)]
        else:
            cands = []
            for k, d in sorted(known, key=lambda z: -z[1]):
                if all(abs(d - e) > 1e-9 for _, e in cands):
                    cands.append((label_one or k, d))
            if why == "compact" or (compact is None and d_thin < min(e for _, e in cands) - 1e-12):
                cands += [(f"{lab} compact at its thinnest", THIN_FACTOR * d) for lab, d in list(cands)]
        rows.append({"size": size, "count": count, "d_fat": d_fat, "d_thin": d_thin, "lab_fat": lab_fat,
                     "lab_thin": lab_thin, "why": why, "cands": cands, "od": od is not None, "printed": printed,
                     "build_open": len(cands) > 1 and any("compact" in lab for lab, _ in cands)})
        n += count
    if n > MAX_WIRES:
        raise ValueError(f"That is {n} wires in one pipe, more than {MAX_WIRES:,}. Read the counts back and ask.")
    if not nipple_given:
        r.step("Nipple", "not given", "taken as no, a full run (the lower limit)", "no")
    limit = _limit_percent(n, nipple)
    r.step("Fill limit for this many wires", _limit_rule(),
           f"{n} wires, grounds counted" + (", nipple" if nipple else ""), f"{limit:.0f}%")
    doubt = any(row["d_thin"] != row["d_fat"] for row in rows)

    def fill_of(ts, area, dd, regular=False):
        """Fill and Note 7 for one diameter per row, on the printed areas: each conductor's Table 5 (or 8) area
        against the permitted area Table 4 prints for this pipe and this fill percent. Note 7 only where every wire
        has the same area for certain. `regular` answers "and if none of it is compact?", for the words only."""
        # Note 7 only where every area is certain: no wire whose construction is still open (compact not said).
        items = [(_aof(row, d), row["count"]) for d, row in zip(dd, rows)]
        same = (len({area for area, _ in items}) == 1 and len(set(dd)) == 1
                and (regular or not any(row["build_open"] for row in rows)))
        f = tables.fill_check(kind, ts, limit, items, same)
        note7 = f["note7"] + (f["allowed"],) if f["note7"] else None
        return f["total"], f["total"] / area * 100.0, f["ok"], note7

    n_combos = 1
    for row in rows:
        n_combos *= len(row["cands"])

    def judge(ts, end):
        """Fill, Note 7, and physical fit for one trade size at one end ('fat' or 'thin'), and every combination
        of the unsettled wires, each with its own Note 7."""
        did = tables.lookup("conduit_id_in", ts, kind)
        if did is None:
            raise ValueError(f"{kind} is not made in {ts} inch.")
        did = float(did)
        area = tables.conduit_area_in2(kind, ts)
        dd = [row["d_" + end] for row in rows]
        ds = [d for d, row in zip(dd, rows) for _ in range(row["count"])]
        total, pct, fill_ok, note7 = fill_of(ts, area, dd)
        geo, geo_work, geo_why = _geometry(ds, did, total / area)
        combos = []
        if n_combos <= 4096:
            for pick in itertools.product(*[row["cands"] for row in rows]):
                combos.append((pick,) + fill_of(ts, area, [d for _, d in pick]))
        return {"ts": ts, "did": did, "area": area, "total": total, "pct": pct, "fill_ok": fill_ok, "note7": note7,
                "geo": geo, "geo_work": geo_work, "geo_why": geo_why, "combos": combos,
                "clean": fill_ok and geo in ("pass", "note"), "fails": (not fill_ok) or geo == "fail"}

    def settle(F, T):
        """Clean only when every combination passes; a fail only when every combination fails."""
        if F["combos"]:
            F["clean"] = all(c[3] for c in F["combos"]) and F["geo"] in ("pass", "note")
            T["fails"] = all(not c[3] for c in F["combos"]) or T["geo"] == "fail"
        elif F["note7"]:
            F["clean"] = False                 # too many to work through: no rounding on a guess
        return F, T

    smallest = None
    for ts in TRADE_SIZES:
        try:
            if settle(judge(ts, "fat"), judge(ts, "thin") if doubt else {"fails": False, "geo": "pass"})[0]["clean"]:
                smallest = ts
                break
        except ValueError:
            continue

    chosen = str(inputs["trade_size"]) if inputs.get("trade_size") else smallest
    if chosen is None:
        raise ValueError("These wires do not fit in any single pipe in the table. Split them into more pipes.")
    F = judge(chosen, "fat")
    T = judge(chosen, "thin") if doubt else dict(F)
    settle(F, T)
    did, area = F["did"], F["area"]
    r.step("Total wire area", "sum of area x count",
           " + ".join(f"{_aof(row, row['d_fat']):.4f} x {row['count']}" for row in rows), f"{F['total']:.4f} sq in")
    r.step(f"Inside area of {chosen} inch {kind}", "the total area Chapter 9 Table 4 prints (100 percent column)",
           f"{chosen} inch {kind}, inside {did} in", f"{area:.3f} sq in")
    r.step(f"Permitted area at {limit:.0f}%", "the area Chapter 9 Table 4 prints for this fill percent, not a percent "
           "worked here", f"{chosen} inch {kind}, {limit:.0f}% column",
           f"{tables.permitted_area_in2(kind, chosen, limit):.3f} sq in against {F['total']:.4f} sq in of wire")
    r.step("Fill", "wire area / pipe area x 100", f"{F['total']:.4f} / {area:.3f} x 100", f"{edge_pct(F['pct'], (limit,), 1)}%")
    show_thin = doubt and not F["clean"]
    if show_thin:
        for st in thin_steps:
            r.step(*st)
        r.step("Fill at the thin end", "the same, using the smaller listed diameter or assumed compact diameter",
               f"{T['total']:.4f} / {area:.3f} x 100", f"{edge_pct(T['pct'], (limit,), 1)}%")
    for end, J in (("", F), (" at the thin end", T if show_thin else None)):
        if J and J["note7"]:
            one, cap, permitted, allowed = J["note7"]
            r.step("How many fit, every wire the same size" + end, "allowed area / one wire's area; Chapter 9 Table 1 "
                   "Note 7 rounds 0.8 or more up to the next whole wire (believed to match; check your book)",
                   f"{allowed:.4f} / {one:.4f} = {cap:.2f}", f"{permitted} permitted, {n} in the pipe")
    r.use_table("circle_packing_ratio")
    r.step("Do they lay in the bore", "the pack's own check, not the code's: it fails only when the wires certainly "
           "cannot go in (two side by side wider than the bore, or equal wires beyond a proven optimal packing)",
           F["geo_work"], {"pass": "they lay in", "fail": "they cannot go in", "note": "touching the bore",
                           "open": "fit unresolved"}[F["geo"]])
    if show_thin and T["geo_work"] != F["geo_work"]:
        r.step("Do they lay in the bore at the thin end", "the same, at the smaller diameter", T["geo_work"], T["geo"])

    name = (f"{chosen} inch {kind} at {edge_pct(F['pct'], (limit,), 1)}% against {article(format(limit, '.0f'))}% limit, and the wires "
            "across the bore")
    up = f" The smallest {kind} that works is {smallest} inch." if smallest and smallest != chosen else ""
    pic_why = ""
    if F["clean"]:
        state = "pass"
        detail = ("It fits by Chapter 9 Table 1 Note 7: " + f"{F['note7'][1]:.2f} fit, {F['note7'][2]} permitted."
                  if F["note7"] else "It fits.")
    elif T["fails"]:
        state = "fail"
        if not T["fill_ok"] or (F["combos"] and all(not c[3] for c in F["combos"])):
            detail = "Too full." + (f" Even at the thin end it is {edge_pct(T['pct'], (limit,), 1)}%." if doubt else "") + up
            small = [row["size"] for row in rows if not row["od"] and row["size"] in ("14", "12", "10")]
            if small:
                detail += (" This is the code table's diameter. Solid wire is a little smaller: if the inspector takes "
                           "the maker's actual diameter, give \"insulation\": \"solid THHN\" (solid and its type) with the "
                           "diameter as od_in, and run it again.")
            pic_why = "too full"
        else:
            detail = T["geo_why"] + up
            pic_why = "the wires do not fit across the bore"
    elif F["geo"] == "open" and F["fill_ok"]:
        state = "marginal"
        detail = "MARGINAL: " + F["geo_why"] + up
        pic_why = "physical fit unresolved"
    else:
        state = "marginal"
        ins_rows = [row for row in rows if row["why"] == "insulation"]
        cmp_rows = [row for row in rows if row["why"] == "compact"]
        bad = [c for c in F["combos"] if not c[3]]
        good = [c for c in F["combos"] if c[3]]
        if ins_rows and bad and good:
            row = ins_rows[0]
            j = rows.index(row)
            b = max(bad, key=lambda c: c[2])
            g = next((c for c in good if c[0][j][0] != b[0][j][0]), good[0])
            how = (f", by Chapter 9 Table 1 Note 7 ({g[4][1]:.2f} fit, {g[4][2]} permitted)" if g[4] else "")
            detail = (f"MARGINAL: read the marking on the jacket of the {row['size']}. As {b[0][j][0]} it is "
                      f"{edge_pct(b[2], (limit,), 1)}% against {limit:.0f}% and does not fit; as {g[0][j][0]} it is {edge_pct(g[2], (limit,), 1)}% and "
                      f"fits{how}." + up)
            pic_why = f"read the jacket of the {row['size']}"
        elif ins_rows:
            row = ins_rows[0]
            detail = (f"MARGINAL: read the marking on the jacket of the {row['size']}. As {row['lab_fat']} it is "
                      f"{edge_pct(F['pct'], (limit,), 1)}%, as {row['lab_thin']} it is {edge_pct(T['pct'], (limit,), 1)}%, against {limit:.0f}%." + up)
            pic_why = f"read the jacket of the {row['size']}"
        elif cmp_rows:
            row = cmp_rows[0]
            std = f"Standard stranding is {edge_pct(F['pct'], (limit,), 1)}% against {limit:.0f}%"
            _, _, regular_ok, regular_note7 = fill_of(chosen, area, [z["d_fat"] for z in rows], regular=True)
            if F["fill_ok"]:
                std = "With standard stranding, " + (F["geo_why"][0].lower() + F["geo_why"][1:]
                                                     if F["geo_why"] and F["geo"] == "fail" else "it fits by area.")
            elif regular_ok and F["geo"] in ("pass", "note"):
                std += (f", and it still fits by Chapter 9 Table 1 Note 7: {regular_note7[1]:.2f} fit, "
                        f"{regular_note7[2]} permitted.")
            else:
                std += ", too full here."
            detail = (f"MARGINAL: is the {row['size']} compact stranded? Look for COMPACT on the jacket or the reel tag. "
                      + std + " Compact is smaller: give its diameter off the cable sheet as od_in, or say compact no, "
                      "and run it again." + up)
            pic_why = f"is the {row['size']} compact?"
        else:
            detail = "MARGINAL: the fill is settled one way and not the other." + up
            pic_why = "fill not settled"
    r.check(name, state != "fail", detail)
    if F["geo"] == "note" and state != "fail":
        r.warn(F["geo_why"])

    # The City of Chicago: no more than nine current-carrying wires in a raceway other than a nipple
    # (310.15(B)(3)(a) as amended by 14E-3-310). The list does not say which wires carry current, so it is asked.
    ch_state = ch_ask = None
    if chicago.on():
        cc = (need(inputs, "current_carrying", int, minimum=0, maximum=n)
              if inputs.get("current_carrying") not in (None, "") else None)
        most = int(tables.TABLES["chicago_bundling"]["values"]["most in a raceway other than a nipple"])
        if n > most and not nipple:
            r.use_table("chicago_bundling")
            rule = (f"Chicago allows no more than {most} current-carrying wires in a raceway other than a nipple "
                    "(310.15(B)(3)(a) as amended by Chicago 14E-3-310)")
            r.step("Current-carrying wires in the pipe, City of Chicago", f"no more than {most} in a raceway other "
                   "than a nipple (Chicago 14E-3-310, 310.15(B)(3)(a) as amended)",
                   f"{n} wires in the pipe, current_carrying " + ("not given" if cc is None else str(cc)),
                   "not known" if cc is None else f"{cc} carry current")
            ch_name = "No more than nine current-carrying wires in a raceway in Chicago"
            if cc is None:
                ch_state = "marginal"
                ch_ask = (f"How many of these {n} wires carry current? Do not count the grounds, or a neutral that "
                          "carries only the unbalance of the other wires.")
                r.check(ch_name, True, f"MARGINAL: {ch_ask} {rule}. Give the count as current_carrying and run it "
                        "again.")
            elif cc > most:
                ch_state = "fail"
                r.check(ch_name, False, f"{cc} current-carrying wires in this pipe. {rule}. Split them into more "
                        "pipes.")
            else:
                ch_state = "pass"
                r.check(ch_name, True, f"{cc} of the {n} wires carry current, {most} or fewer. Good.")

    jam_seen = False
    for J, end in ((F, "fat"), (T, "thin")):
        ds = {round(row["d_" + end], 9) for row in rows}
        if n == 3 and len(ds) == 1 and not jam_seen:
            ratio, adjusted, risk = tables.jam_ratios(did, rows[0]["d_" + end])
            if risk:
                r.use_table("pulling_limits")
                jam_seen = True
                r.warn(f"Jam ratio is {ratio:.2f} (bore over wire diameter), {adjusted:.2f} with the bend allowance. "
                       "Three wires this size in this pipe can "
                       "wedge side by side in a bend. Go up a pipe size or expect a hard pull. Run pulling-tension.")
    r.warn("Every wire in the pipe counts, the grounds too (believed to match Chapter 9 Table 1 Note 3). If a ground "
           "or any other wire was left off, the answer is wrong. Read the list back.")
    r.warn("Fill is only the first test. More than three current-carrying wires in a pipe means the ampacity "
           "gets derated. Run wire-derating next.")
    fits = {"pass": "yes", "fail": "no", "marginal": "not sure: " + pic_why}[state]
    r.answer = {"pipe": f"{chosen} inch {kind}", "fill": f"{edge_pct(F['pct'], (limit,), 1)}%", "limit": f"{limit:.0f}%",
                "fits": fits, "smallest pipe that works": f"{smallest} inch {kind}" if smallest else "none",
                "wire count": n, "counted": "every wire listed, grounds included"}
    if show_thin:
        r.answer["fill at the thin end"] = f"{edge_pct(T['pct'], (limit,), 1)}%"
    pic_state, pic_head = state, None
    if ch_state == "fail":
        r.answer["fits"] = (f"no, not in Chicago: {cc} current-carrying wires in one pipe, and Chicago allows {most} "
                            f"outside a nipple. Split them into more pipes. By fill alone: {fits}")
        r.answer["current-carrying wires in Chicago"] = f"{cc}, over the {most} Chicago allows (14E-3-310)"
        if state != "fail":
            pic_state, pic_why, pic_head = "fail", f"{cc} carry current, Chicago allows {most}: split the pipe", \
                "not in Chicago"
    elif ch_state == "marginal":
        if state != "fail":
            r.answer["fits"] = (f"not sure: {ch_ask[0].lower() + ch_ask[1:]} Chicago allows {most} in a raceway "
                                f"other than a nipple. By fill alone: {fits}")
        r.answer["current-carrying wires in Chicago"] = (f"not given. {ch_ask} Chicago allows {most} outside a "
                                                         "nipple (14E-3-310)")
        if state == "pass":
            pic_state, pic_why = "marginal", f"how many of the {n} carry current? Chicago allows {most}"
    elif ch_state == "pass":
        r.answer["current-carrying wires in Chicago"] = f"{cc}, {most} or fewer (14E-3-310)"
    r.answer["not checked"] = ("pulling tension and jamming in the bends (pulling-tension), ampacity derating "
                               "(wire-derating)" + ("" if chicago.on() else ", and local amendments"))
    if chicago.on() and kind in ("PVC40", "PVC80"):
        r.use_table("chicago_wiring_methods")
        said = tables.TABLES["chicago_wiring_methods"]["values"]["PVC"]
        r.answer["PVC in Chicago"] = said[0].upper() + said[1:] + ", believed to match 14E-3-352"
        r.warn("City of Chicago: PVC is " + said + ", believed to match 14E-3-352. The fill above holds; this "
               "calculator cannot see where the pipe runs, so check the location is one Chicago allows.")
    r.figure_svg = _figure(kind, chosen, did, rows, F["pct"], T["pct"] if show_thin else None, limit, pic_state,
                           pic_why, smallest, state == "fail" and (F["geo"] == "fail"), pic_head)
    return r


def _figure(kind, ts, did, rows, pct, thin_pct, limit, state, why, smallest, geo_fail, head=None) -> str:
    c = svg.Canvas(900, 560, "Conduit fill", f"{ts} inch {kind}, looking into the end of the pipe")
    cx, cy, R = 250, 300, 170
    c.circle(cx, cy, R + 12, svg.STEEL, svg.INK, 1.5)
    c.circle(cx, cy, R, svg.WHITE, svg.INK, 1.5)
    scale = R / (did / 2.0)
    radii, sizes = [], []
    for row in rows:
        radii += [row["d_fat"] / 2.0 * scale] * row["count"]
        sizes += [(row["size"], row["lab_fat"])] * row["count"]
    order = sorted(range(len(radii)), key=lambda i: -radii[i])
    placed = svg.pack_circles(radii, R - 2)
    palette = [svg.ACCENT, svg.COPPER, svg.OK, svg.SECONDARY, svg.RISK]
    uniq = []
    for row in sorted(rows, key=lambda z: (tables.size_index(z["size"]), z["lab_fat"]), reverse=True):
        key = (row["size"], row["lab_fat"])
        if key not in uniq:
            uniq.append(key)
    for (x, y, rr), idx in zip(placed, order):
        col = palette[uniq.index(sizes[idx]) % len(palette)]
        c.circle(cx + x, cy + y, rr, col, svg.INK, 1, 0.9)
        c.circle(cx + x, cy + y, rr * 0.62, svg.COPPER if col != svg.COPPER else "#d98c3f", "none", 0, 0.95)
    if len(placed) < len(radii):
        c.text(cx, cy + R + 44, f"{len(radii) - len(placed)} more wires would not draw."
               + (" They do not fit." if geo_fail else ""), 13, svg.RISK, "middle", "600")
    c.dim(cx - R, cy + R + 14, cx + R, cy + R + 14, f'{did}" inside', 14)

    x0 = 500
    c.text(x0, 120, "How full", 15, svg.INK, "start", "700")
    c.bar(x0, 136, 300, 26, pct / 100.0, svg.ACCENT, limit / 100.0, f"{edge_pct(pct, (limit,), 1)}%")
    c.text(x0 + limit / 100.0 * 300, 184, f"limit {limit:.0f}%", 12, svg.SECONDARY, "middle")
    if state == "marginal":
        c.tag(x0, 228, "MARGINAL  not sure", svg.BG, svg.SECONDARY, svg.INK, 14, anchor="start")
    else:
        c.verdict(x0, 228, state == "pass", head or ("it fits" if state == "pass" else
                                                     ("does not fit" if geo_fail else "too full")))
    notes = []
    if why and state != "pass":
        notes.append((why[0].upper() + why[1:], svg.RISK if state == "fail" else svg.INK))
    if thin_pct is not None:
        notes.append((f"{edge_pct(thin_pct, (limit,), 1)}% at the thin end", svg.INK))
    for i, (t, col) in enumerate(notes):
        c.text(x0, 258 + i * 18, t, 13, col, "start", "600")
    y = 280 + 18 * len(notes)
    c.text(x0, y, "What is in it", 15, svg.INK, "start", "700")
    area = {}
    count = {}
    for row in rows:
        key = (row["size"], row["lab_fat"])
        area[key] = _aof(row, row["d_fat"])
        count[key] = count.get(key, 0) + row["count"]
    cap = max(2, int((510 - 44 - y) / 26))
    shown = uniq if len(uniq) <= cap else uniq[:cap - 1]   # the lines stay above the caption
    for i, key in enumerate(shown):
        c.rect(x0, y + 16 + i * 26, 14, 14, palette[i % len(palette)], "none", 0, rx=3)
        c.text(x0 + 24, y + 28 + i * 26, f"{count[key]} x {key[0]} {key[1]}   {area[key] * count[key]:.3f} sq in",
               13.5, svg.INK)
    if len(uniq) > len(shown):
        c.text(x0 + 24, y + 28 + len(shown) * 26, f"and {len(uniq) - len(shown)} more on the worksheet", 12,
               svg.SECONDARY)
    if smallest:
        c.text(x0, y + 44 + (len(shown) + (1 if len(uniq) > len(shown) else 0)) * 26,
               f"Smallest {kind} that works: {smallest} inch", 13.5, svg.SECONDARY, "start", "600")
    c.caption("Wire sizes drawn to scale. The packing is a picture. The percent and the fit across the bore are the test.")
    return c.render()
