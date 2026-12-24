"""Pulling tension: one pull of 600 V building wire through one conduit run, worked from both ends.

Built to contracts/pulling-tension.md, which is the authority. Every input it takes is on that page. Anything else,
including every input that page took out on purpose, is refused by name before any math.
"""
from __future__ import annotations

import math
import re

from . import chicago, svg, methods, tables
from . import local_codes
from . import insulation as ins_reader
from .core import edge_pct, Result, fmt, need, register, article
from .display import never_zero

# ---------------------------------------------------------------- what it takes
TOP_KEYS = ("conductors", "conduit_type", "trade_size", "attachment", "puller_limit_lb", "friction",
            "feed_tension_lb", "end_a", "end_b", "segments")
CHICAGO_KEYS = ("current_carrying",)   # taken on a City of Chicago run only
GROUP_KEYS = ("size", "count", "material", "insulation", "cable_od_in")
SEGMENT_KEYS = ("type", "length_ft", "rise_ft", "angle_deg", "radius_in", "plane", "turn")
STRAIGHT_KEYS = ("type", "length_ft", "rise_ft")
BEND_KEYS = ("type", "angle_deg", "radius_in", "plane", "turn")

# Taken out on purpose. Each was a way to turn a failed pull into a pass. What to say instead, for each one.
TAKEN_OUT = {
    "weight_lb_per_ft": "The weight is the pack's own computed weight for the size, metal, and insulation. A typed "
                        "weight is not taken.",
    "weight_lb_per_kft": "The weight is the pack's own computed weight for the size, metal, and insulation. A typed "
                         "weight is not taken.",
    "weight_correction": "The weight correction comes from the wires and the pipe. A typed figure is not taken.",
    "configuration": "How three cables lie is not asked. Both ways are worked and the worse is used.",
    "sidewall_limit_lb_per_ft": "The sidewall limit is 500 lb per foot of radius. A typed limit is not taken.",
    "max_tension_lb": "A limit from the puller, rope, or swivel goes in as puller_limit_lb, and it can only lower "
                      "the limit.",
    "radius_ft": "Give the radius as radius_in, in inches. If the user said it in feet, give it with the unit, like "
                 "'3 ft', and it is read as inches.",
    "radius_confirmed": "There is no confirm flag. A radius from the tightest standard bend for the pipe up to 240 "
                        "inches runs, and a standard elbow can be left off.",
    "slope_deg": "Give how much the straight climbs as rise_ft, in feet, negative for a drop.",
    "eye_on": "What the eye is made up on is not asked. The conductor limit is figured both ways and the lower is "
              "used.",
    "pulled_on": "What the rope is made up on is not asked. The conductor limit is figured both ways and the lower "
                 "is used.",
    "conduit_id_in": "The pipe goes in as conduit_type and trade_size, and its inside diameter comes from the table.",
}

COUNT_RANGE = (1, 100)
# medium-voltage or shielded cable, by its words: MV-105, 15kV, 5 kV, medium voltage, shielded, EPR
MV_WORDS = re.compile(r"(\bmv\b|\bmv-?\d|\d\s*kv\b|\bkv\b|medium[\s-]*voltage|shield|\bepr\b|\btape[\s-]*shield)",
                      re.IGNORECASE)
LENGTH_MAX_FT = 5000.0
RADIUS_MAX_IN = 240.0
FRICTION_MAX = 1.0
FEED_RANGE_LB = (0.0, 2000.0)
PULLER_RANGE_LB = (50.0, 40000.0)
OD_OVER_BARE_IN = (0.09, 0.50)
GEO_TOL = 1e-9                   # inches: float error only. Geometry fails only when strictly wider than the bore
TRI_FIT = 1 + 2 / math.sqrt(3)   # three equal cables need a pipe at least this many diameters inside: geometry, certain
SLOPE_TOL_DEG = 1.0        # vertical bends that leave the cable this close to the next straight's slope join up
RADIUS_SNAP = 0.05         # a radius this little under the tightest standard bend is that bend, rounded
VSTEPS = 720               # integration steps through one vertical bend

tables.TABLES.setdefault("pulling_limits", {
    "basis": "product",
    "believed_to_match": "Not a code value: Southwire's Power Cable Installation Guide, Tables 4 and 7 and E-6. Conductor limits assume soft copper or AA-8000 aluminum. The 80 "
                         "percent share with more than three, a common sidewall pressure limit for 600 V power cable "
                         "in lb per foot of bend radius, the 1.05 bend ovality comparison, and the bend total "
                         "between pull points (believed to match the 360 degree limit in the raceway articles; check "
                         "your book). Fieldcraft screens 2.5 to 3.2 on either ratio, covering the moderate and "
                         "significant ranges in Southwire's Power Cable Manual, Fig. 7-16, and retaining the upper "
                         "caution through 3.2. YOUR CABLE MAKER'S GUIDE GOVERNS.",
    "values": {"conductor cu lb/cmil": 0.008, "conductor al lb/cmil": 0.006,
               "share when more than 3 conductors": 0.8, "sidewall 600 V power cable lb/ft": 500,
               "jam window low": 2.5, "jam window high": 3.2, "jam ratio oval factor": 1.05,
               "bend total between pull points deg": 360},
})
tables.TABLES.setdefault("pulling_attachment_limits", {
    "basis": "product",
    "believed_to_match": "Not a code value: Southwire's Power Cable Installation Guide, page 10, general screening caps. A basket grip over the "
                         "insulation held to about 1,000 lb, and a pulling eye on the conductors capped near 10,000 lb. "
                         "THE CABLE MAKER'S AND THE GRIP OR EYE MAKER'S OWN FIGURES GOVERN.",
    "values": {"basket grip lb": 1000, "pulling eye cap lb": 10000},
})
tables.TABLES.setdefault("pulling_friction", {
    "basis": "product",
    "believed_to_match": "Not a code value: lubricated-pull scenarios. Table 6 of Southwire's Power Cable "
                         "Installation Guide gives nylon 0.40 with metal and 0.35 with PVC. Other entries are "
                         "Fieldcraft planning assumptions. Confirm the actual jacket, raceway, and lubricant. "
                         "The calculation compares two assumed friction values when the installer supplies none.",
    "values": {"nylon: worked at": 0.25, "nylon in EMT, IMC, or rigid: checked at": 0.40,
               "nylon in PVC: checked at": 0.35, "other: worked at": 0.35, "other: checked at": 0.5},
})
tables.TABLES.setdefault("pull_clearance_minimum_in", {
    "basis": "product",
    "believed_to_match": "Not a code value: a cable maker's guide. Southwire's Power Cable Installation Guide asks "
                         "for clearance over the top cable of at least 10 percent of the conduit's inside diameter, "
                         "or one inch for large cables or pulls with numerous bends. The guide is written for power "
                         "cable, so this pack applies the one inch to large cable, read as 1/0 and larger, with or "
                         "without bends; building wire under 1/0 is held to the 10 percent line however many bends. "
                         "Used here as a MARGINAL flag, never a failure. THE CABLE MAKER'S GUIDE GOVERNS.",
    "values": {"fraction of the conduit inside diameter, MARGINAL under": 0.10,
               "large cable, MARGINAL under, in": 1.0,
               "large cable, at least": "1/0"},
})
tables.TABLES.setdefault("pull_feed_by_hand", {
    "basis": "product",
    "believed_to_match": "Not a code value: this pack's own line. This pack's own figure, from no book: with a helper feeding the wire into the pipe by hand, the "
                         "pull starts at the larger of 5 times the bundle's weight per foot and 1 lb for each "
                         "conductor, about the weight of the 5 ft of wire that hangs between the reel and the pipe. "
                         "Every check is worked at reel drag. One that fails at reel drag and passes fed by hand is "
                         "MARGINAL, never a pass. The crew and the reel setup on the job govern.",
    "values": {"times the bundle weight in lb per ft": 5, "lb for each conductor": 1},
})
tables.TABLES.setdefault("pull_slope_change_stretch_ft", {
    "basis": "product",
    "believed_to_match": "Not a code value: this pack's own line. This pack's own line, from no book: slope changes with less than this much pipe between them "
                         "add up, and a total over the largest slope change taken with no bend (5 degrees) is refused "
                         "as a bend. 5 degrees over 10 ft is a radius of about 115 ft, where the sidewall pressure is "
                         "under a fiftieth of a 2 ft elbow's.",
    "values": {"slope changes closer than this add up, ft": 10},
})

_LIM = tables.TABLES["pulling_limits"]["values"]
_ATT = tables.TABLES["pulling_attachment_limits"]["values"]

GRIP_WORDS = ("grip", "basket", "basket grip", "kellems", "kellems grip", "mesh", "mesh grip", "sock", "tape",
              "taped", "fish tape", "by hand")
EYE_WORDS = ("eye", "pulling eye", "pulling head")

# The contract's hand case 10: the pull fails from one end and passes from the other.
EXAMPLE = {
    "conductors": [{"size": "350", "count": 3, "material": "copper", "insulation": "THHN"}],
    "conduit_type": "EMT",
    "trade_size": "3",
    "attachment": "eye",
    "friction": 0.5,
    "end_a": "the panel",
    "end_b": "the gear",
    "segments": [
        {"type": "straight", "length_ft": 200},
        {"type": "bend", "angle_deg": 90, "radius_in": 13},
    ],
}

TALK = [
    "What's in the pipe? Every wire, the ground too: each size (AWG or kcmil), how many, and copper or aluminum.",
    "What insulation is on each size: THHN, THWN-2, XHHW-2, or bare? Read it off the jacket. If it is something "
    "else, like USE-2, I need the outside diameter off the maker's sheet, in inches.",
    "What pipe: EMT, rigid, IMC, or PVC? If PVC, schedule 40 or 80? What trade size, in inches?",
    "How is the rope made up to the cable: a basket grip over the insulation, taped to the rope, pulled by hand, or "
    "a pulling eye or pulling head on the conductors?",
    "Does the run go through an LB or a pull box? If it does, the pull ends there. Give me one pull at a time, from "
    "pull point to pull point.",
    "What do you call each end? Pick the end you start from. Then walk me down the run from that end to the other, "
    "in order: each straight with its length in feet, and each bend with its angle in degrees.",
    "For each bend, the centerline radius in inches. A standard elbow or a hand bend can be left off, and I use the "
    "tightest standard bend for that pipe. A sweep is whatever it is: 24, 36, 48.",
    "Does any straight go up or down, walking from your starting end? How many feet does it climb or drop over its "
    "length? A riser climbs its whole length.",
    "Every bend that goes up or down, like the 90 at the bottom of a riser or up into the gear, is a vertical bend. "
    "Which way does it turn, up or down?",
    "Do you have the lube maker's friction figure for this wire and this pipe? If not, leave it off and I work the "
    "pull at both ends of a lubricated pull for the jacket. Never make one up.",
    "Do you know the back tension at the reel, in pounds? If not, leave it off and I work it both ways: the puller "
    "dragging the reels, and a helper feeding the wire into the pipe by hand. A number can only raise the reel drag.",
    "Is there a lower rating on the puller, the rope, or the swivel, in pounds? That can only lower the limit.",
]


# ---------------------------------------------------------------- reading the inputs
def _given(d, key) -> bool:
    return dict.__contains__(d, key) and dict.__getitem__(d, key) not in (None, "")


def _keys(d) -> list:
    return [str(k) for k in dict.keys(d)]


def _refuse_keys(d, allowed, where: str):
    """Anything not on the contract page is refused before any math. Taken-out inputs say why."""
    for k in _keys(d):
        if k in TAKEN_OUT:
            raise ValueError(f"Input '{k}'{where} is not one this calculator takes. It was taken out on purpose, "
                             f"because it could turn a failed pull into a pass. {TAKEN_OUT[k]} Nothing was "
                             "calculated.")
    extra = [k for k in _keys(d) if k not in allowed]
    if extra:
        raise ValueError(f"Input{'s' if len(extra) > 1 else ''} {', '.join(repr(k) for k in extra)}{where} "
                         f"{'are' if len(extra) > 1 else 'is'} not one this calculator takes. It takes "
                         f"{', '.join(allowed)} there. Nothing was calculated.")


def _ins_kind(raw, i: int):
    """(name, in_tables). A non-answer like None or unknown is refused even with a diameter."""
    name = str(raw).strip()
    try:
        tables.insulation_table(name)
        return name, True
    except ValueError as exc:
        if "was given as" in str(exc):
            raise ValueError(f"Conductor group {i}: {exc}")
        return name, False


def _groups(r, inputs) -> list:
    cond = inputs.get("conductors")
    if cond in (None, "", []):
        raise ValueError("Missing input: conductors. Ask every wire in the pipe, the ground too: each size, how many, "
                         "copper or aluminum, and the insulation. Do not guess.")
    if not isinstance(cond, list):
        raise ValueError("Input 'conductors' has to be a list of groups, each with size, count, material, and "
                         "insulation. Ask the user.")
    out = []
    for i, g in enumerate(cond, 1):
        if not isinstance(g, dict):
            raise ValueError(f"Conductor group {i} has to say size, count, material, and insulation. Ask the user.")
        _refuse_keys(g, GROUP_KEYS, f" on conductor group {i}")
        size = need(g, "size", str).strip()
        if size not in tables.SIZES:
            raise ValueError(f"Conductor group {i}: wire size {size!r} is not in this pack's tables. It has "
                             f"{', '.join(tables.AWG_SIZES)} AWG and {', '.join(tables.KCMIL_SIZES)} kcmil. Ask the user "
                             "the size again.")
        count = need(g, "count", int)
        if not COUNT_RANGE[0] <= count <= COUNT_RANGE[1]:
            raise ValueError(f"Conductor group {i}: count is {count}. It takes {COUNT_RANGE[0]} to {COUNT_RANGE[1]} "
                             "wires in a group. Read it back and ask.")
        metal = tables.mat(need(g, "material", str))
        for fact in ins_reader.place_facts(g.get("insulation")):
            local_codes.uses(material=metal, size=size, where=f"conductor group {i}", **fact)
        ins_reader.chicago_cable_check(r, g.get("insulation"), f" in conductor group {i}")
        if not _given(g, "insulation"):
            raise ValueError(f"Missing input: insulation on conductor group {i} ({count} x {size}). Ask what is "
                             "printed on the jacket: THHN, THWN-2, XHHW-2, or bare. It sets the diameter and the "
                             "weight. Do not guess.")
        if MV_WORDS.search(re.sub(r"(?i)\b(un|non)[\s-]*shielded\b", "", str(g["insulation"]))):
            raise ValueError(f"Conductor group {i}: insulation {str(g['insulation'])!r} is medium-voltage or shielded "
                             "cable. Its pulling tension, sidewall, and bend limits are the cable maker's, and this "
                             "calculator does 600 V building wire only. Nothing was calculated. Work this pull with the "
                             "cable maker's medium-voltage installation program.")
        ins, in_tables = _ins_kind(g["insulation"], i)
        bare_d = tables.bare_diameter_in(size)
        cm = tables.cmil(size)
        if in_tables:
            if _given(g, "cable_od_in"):
                raise ValueError(f"Conductor group {i}: cable_od_in is given, but the tables have {ins}. The "
                                 "diameter comes from the table for THHN, THWN-2, XHHW-2, and bare. Take "
                                 "cable_od_in off.")
            g.get("cable_od_in")   # read, so an empty value is not reported as unused
            table = tables.insulation_table(ins)
            r.use_table(table)
            d = float(tables.wire_diameter_in(size, ins))
            w = tables.wire_weight_lb_per_ft(metal, size, ins)
            src = f"{ins} diameter from the wire table"
        else:
            if not _given(g, "cable_od_in"):
                raise ValueError(f"Conductor group {i}: {ins} is not in this pack's tables. They have THHN, THWN-2, "
                                 f"XHHW-2, and bare. Ask the user for the outside diameter of the {size} off the maker's "
                                 "sheet, in inches, and give it as cable_od_in on that group.")
            d = need(g, "cable_od_in", float)
            lo, hi = bare_d + OD_OVER_BARE_IN[0], bare_d + OD_OVER_BARE_IN[1]
            r.use_table("bare_diameter_in")
            if not lo - 1e-9 <= d <= hi + 1e-9:
                raise ValueError(f"Conductor group {i}: cable_od_in is {fmt(d, 3)} in. The bare stranded {size} is "
                                 f"{bare_d:.3f} in by itself, so the cable has to be at least {bare_d:.3f} + "
                                 f"{OD_OVER_BARE_IN[0]:.2f} = {lo:.3f} in and no more than {bare_d:.3f} + "
                                 f"{OD_OVER_BARE_IN[1]:.2f} = {hi:.3f} in. Read it back and ask for the outside "
                                 "diameter over the insulation, in inches, off the maker's sheet.")
            metal_a = cm * math.pi / 4.0 * 1e-6
            ins_a = max(math.pi / 4.0 * d * d - metal_a, 0.0)
            w = tables.bare_weight_lb_per_ft(metal, size) + ins_a * 12.0 * tables.INSULATION_DENSITY_LB_PER_IN3
            src = f"{ins}, outside diameter as supplied, confirm with the maker, held to {lo:.3f} to {hi:.3f} in"
        out.append({"n": i, "size": size, "count": count, "material": metal, "ins": ins, "in_tables": in_tables,
                    "d": d, "w": w, "cmil": cm, "bare_d": bare_d, "src": src})
    return out


def _attachment(raw) -> str:
    word = " ".join(str(raw).strip().lower().replace("-", " ").replace("_", " ").split())
    if word == "by hand":
        return "hand"          # held to the grip figure, and never told about a basket grip
    if word in GRIP_WORDS:
        return "grip"
    if word in EYE_WORDS:
        return "eye"
    raise ValueError(f"Input 'attachment' is {raw!r}. It takes 'grip' (also basket, Kellems, or mesh) for a grip "
                     "over the insulation, 'by hand', or 'eye' (also pulling eye or pulling head) on the conductors. "
                     "Ask how the rope is made up to the cable.")


def _segments(raw_segs, ts: str, bore_in: float) -> list:
    if raw_segs in (None, "", []):
        raise ValueError("Missing input: segments. Ask the user to walk the run from one end to the other, each straight "
                         "with its length in feet and each bend with its angle. Do not guess.")
    if not isinstance(raw_segs, list):
        raise ValueError("Input 'segments' has to be a list, the run in order from end a to end b. Ask the user.")
    segs, nb, ns = [], 0, 0
    for i, s in enumerate(raw_segs, 1):
        if not isinstance(s, dict):
            raise ValueError(f"Segment {i} has to be a straight or a bend with its numbers. Ask the user.")
        _refuse_keys(s, SEGMENT_KEYS, f" on segment {i}")
        kind = str(need(s, "type", str)).strip().lower()
        if kind == "straight":
            _refuse_keys(s, STRAIGHT_KEYS, f" on segment {i}, a straight,")
            ns += 1
            length = need(s, "length_ft", float)
            if not 0 < length <= LENGTH_MAX_FT:
                raise ValueError(f"Segment {i}: a straight is {fmt(length)} ft. It takes over 0 and up to "
                                 f"{fmt(LENGTH_MAX_FT)} ft. If the user gave inches, give it with the unit, like '30 in'. "
                                 "Read it back and ask.")
            rise = need(s, "rise_ft", float, 0.0) if _given(s, "rise_ft") else 0.0
            s.get("rise_ft")
            if abs(rise) > length + 1e-9:
                raise ValueError(f"Segment {i}: {article(fmt(length))} ft straight cannot {'climb' if rise > 0 else 'drop'} "
                                 f"{fmt(abs(rise))} ft. The rise is never more than the length. A riser's rise "
                                 "equals its length. Read both back and ask.")
            rise = max(-length, min(length, rise))
            slope = math.degrees(math.asin(rise / length))
            segs.append({"kind": "straight", "n": ns, "length": length, "rise": rise, "slope": slope})
        elif kind == "bend":
            _refuse_keys(s, BEND_KEYS, f" on segment {i}, a bend,")
            nb += 1
            angle = need(s, "angle_deg", float)
            if not 0 < angle <= 180:
                raise ValueError(f"Segment {i}: a bend of {fmt(angle)} degrees. It takes over 0 and up to 180. Ask "
                                 "the user the angle in degrees.")
            r_min = float(tables.TABLES["pull_tightest_standard_bend_in"]["values"][ts])
            r_given = _given(s, "radius_in")
            s.get("radius_in")
            snapped = None
            if r_given:
                rad = need(s, "radius_in", float)
                if r_min * (1 - RADIUS_SNAP) - 1e-9 <= rad < r_min - 1e-9:
                    snapped, rad = rad, r_min      # 8 on 1-1/2 in pipe is 8-1/4, said short
                if rad < r_min - 1e-9:
                    raise ValueError(f"Segment {i}: radius_in is {fmt(rad)}. The tightest standard bend in {ts} in pipe "
                                     f"is {fmt(r_min)} in, and no bend that tight is made in that pipe. It is feet typed "
                                     "as inches, or a conduit body (an LB), and an LB is a pull point: the pull ends "
                                     "there. If the user said feet, give it with the unit, like '3 ft'. If it is a standard "
                                     "elbow or a hand bend, leave the radius off. Read it back and ask.")
                if rad > RADIUS_MAX_IN:
                    raise ValueError(f"Segment {i}: radius_in is {fmt(rad)}. It takes {fmt(r_min)} to "
                                     f"{fmt(RADIUS_MAX_IN)} inches in {ts} in pipe. If the user said feet, give it with the "
                                     "unit, like '3 ft'. Read it back and ask.")
            else:
                rad = r_min
            if _given(s, "plane"):
                raw_plane = s["plane"]
                plane = raw_plane.strip().lower() if isinstance(raw_plane, str) else None
                if plane not in ("flat", "vertical"):
                    raise ValueError(f"Segment {i}: plane is {raw_plane!r}. It takes only 'flat' or 'vertical'. Ask the user "
                                     "whether the bend stays level or goes up or down.")
            else:
                s.get("plane")
                plane = "flat"
            has_turn = _given(s, "turn")
            s.get("turn")
            if plane == "flat" and has_turn:
                raise ValueError(f"Segment {i}: bend {nb} has a turn ({s['turn']!r}) but is flat. Only a vertical bend "
                                 "turns up or down. If it goes up or down, give plane 'vertical'. If it stays level, "
                                 "take the turn off.")
            sign = 0
            if plane == "vertical":
                if not has_turn:
                    raise ValueError(f"Missing input: turn on bend {nb} (segment {i}). It is a vertical bend. Ask "
                                     "which way it turns, walking from end a: 'up' or 'down'. Do not guess.")
                turn = str(s["turn"]).strip().lower()
                if turn not in ("up", "down"):
                    raise ValueError(f"Segment {i}: turn is {s['turn']!r}. It takes 'up' or 'down'. Ask which way "
                                     "it turns, walking from end a.")
                sign = 1 if turn == "up" else -1
            segs.append({"kind": "bend", "k": nb, "angle": angle, "r_in": rad, "r_ft": rad / 12.0,
                         "inside_r_ft": (rad - bore_in / 2) / 12.0, "bore_in": bore_in,
                         "vertical": plane == "vertical", "sign": sign, "r_given": r_given, "snapped": snapped})
        else:
            raise ValueError(f"Segment {i}: type is {s.get('type')!r}. Each piece of the run is a 'straight' or a "
                             "'bend'. A riser is a straight whose rise_ft equals its length, joined by vertical "
                             "bends. Ask the user what that piece is.")
    return segs


def _pair(a: float, b: float, places: int = 0, trim: bool = True) -> tuple:
    """Two figures printed with enough digits to show which side of the other each one is on. With trim, trailing
    zeros come off; without it, at least `places` decimals stay."""
    for p in range(places, 7):
        sa, sb = f"{a:,.{p}f}", f"{b:,.{p}f}"
        if sa != sb or abs(a - b) < 1e-12:
            break
    def cut(s_):
        return s_.rstrip("0").rstrip(".") if trim and "." in s_ else s_
    return cut(sa), cut(sb)


def _walk_slopes(segs, gentle_max: float, stretch_ft: float) -> list:
    """Give each vertical bend its slope in and out, put a gentle bend wherever the slope changes by gentle_max or
    less without a vertical bend to carry it (between two straights, or at a flat bend), and refuse a run whose
    slopes do not join up. Slope changes with less than stretch_ft of pipe between them add up, and a total over
    gentle_max is refused as the bend it is."""
    out, cur, known, since = [], 0.0, False, []
    for s in segs:
        if s["kind"] == "straight":
            if known:
                diff = s["slope"] - cur
                way = "up" if diff > 0 else "down"
                if not since:
                    if abs(diff) > 1e-9:
                        if abs(diff) > gentle_max + 1e-9:
                            ds, gs = _pair(abs(diff), gentle_max, 1)
                            raise ValueError(
                                f"Straight {s['n']} changes slope by {ds} degrees from the straight before it, with no "
                                f"bend between. A change over {gs} degrees needs its bend, and factory elbows start at "
                                "11-1/4 degrees: ask the user for that bend's angle and radius, and put it between the two "
                                f"straights as a bend with plane 'vertical' and turn '{way}'.")
                        out.append({"kind": "gentle", "angle": abs(diff), "up": diff > 0, "after": s["n"] - 1, "before": s["n"],
                                    "at": None})
                elif any(b["vertical"] for b in since):
                    if abs(diff) > SLOPE_TOL_DEG:
                        raise ValueError(
                            f"The bends before straight {s['n']} leave the cable at {fmt(cur, 1)} degrees, but that "
                            f"straight is at {fmt(s['slope'], 1)} degrees. Ask the user to walk that part of the run again: "
                            "each vertical bend's angle and which way it turns, and each straight's rise.")
                    if abs(diff) > 1e-6:      # what is left over still turns the cable, so it still multiplies
                        out.append({"kind": "gentle", "angle": abs(diff), "up": diff > 0, "after": s["n"] - 1, "before": s["n"],
                                    "at": since[-1]["k"]})
                elif abs(diff) > 1e-9:
                    flat = since[-1]
                    if abs(diff) > gentle_max + 1e-9:
                        ds, gs = _pair(abs(diff), gentle_max, 1)
                        raise ValueError(
                            f"Bend {flat['k']} is flat, but it joins a straight at {fmt(cur, 1)} degrees to one at "
                            f"{fmt(s['slope'], 1)} degrees, a change of {ds} degrees. A flat bend can join two "
                            f"straights whose slopes differ by {gs} degrees or less, like a sweep where the trench "
                            "grade changes. Over that, ask the user where the run goes up or down, and give that bend "
                            "plane 'vertical' with its turn, or add the vertical bend where the slope changes.")
                    out.append({"kind": "gentle", "angle": abs(diff), "up": diff > 0, "after": s["n"] - 1, "before": s["n"],
                                "at": flat["k"]})
            cur, known, since = s["slope"], True, []
            out.append(s)
            continue
        since.append(s)
        if s["vertical"]:
            a_out = cur + s["sign"] * s["angle"]
            if abs(a_out) > 90.0 + 1e-9:
                raise ValueError(f"Bend {s['k']} turns {'up' if s['sign'] > 0 else 'down'} {fmt(s['angle'])} degrees "
                                 f"from a slope of {fmt(cur, 1)}, past straight up or straight down. Ask the user to walk "
                                 "that part of the run again.")
            s["a_in"], s["a_out"] = cur, a_out
            cur, known = a_out, True
        out.append(s)

    # slope changes close together add up: a row of small ones is a bend given in pieces. A vertical bend between
    # them does not clear the total: its own turn is a bend with a radius and is not added, and the pipe inside it
    # (its arc) counts as feet between the changes. Only the changes between straights are added.
    total, first, run_ft, ways = None, None, 0.0, set()
    for s in out:
        if s["kind"] == "straight":
            run_ft += s["length"]
        elif s["kind"] == "bend" and s["vertical"]:
            run_ft += s["r_ft"] * math.radians(s["angle"])     # the pipe inside the bend; its turn is not added
        elif s["kind"] == "gentle":
            if total is not None and run_ft < stretch_ft - 1e-9:
                total += s["angle"]
                ways.add(s["up"])
            else:
                total, first, ways = s["angle"], s, {s["up"]}
            run_ft = 0.0
            if total > gentle_max + 1e-9:
                ts_, gs = _pair(total, gentle_max, 1)
                head = (f"The slope changes from straight {first['after']} to straight {s['before']} add up to {ts_} "
                        f"degrees, with less than {fmt(stretch_ft)} ft of pipe between one change and the next. Over "
                        f"{gs} degrees in that short a stretch is a bend. ")
                if len(ways) > 1:
                    raise ValueError(head + "It goes up and comes back down, a hump that turns two ways. Ask the user "
                                     "for each change as its own bend with plane 'vertical', its angle, its radius, "
                                     "and its turn, in place of the short straights.")
                raise ValueError(head + "Ask the user for that bend's angle and radius, and give it as one bend with plane "
                                 "'vertical' and its turn in place of the short straights.")
    return out


def _reverse(segs) -> list:
    """The same run walked from end b to end a."""
    rev = []
    for s in reversed(segs):
        if s["kind"] == "straight":
            rev.append(dict(s, slope=-s["slope"], rise=-s["rise"]))
        elif s["kind"] == "bend" and s["vertical"]:
            rev.append(dict(s, a_in=-s["a_out"], a_out=-s["a_in"]))
        else:
            rev.append(s)
    return rev


# ---------------------------------------------------------------- the arithmetic that was matched
def _vertical_bend(t_in, W, mu, R, a_in_deg, sign, angle_deg, peak=None):
    """Walk a bend in a vertical plane by its force balance. Returns (t_out, worst wall force lb/ft, held at 0).
    When a list is passed as peak, the highest tension anywhere in the bend is appended to it.

    Along the bend, with slope a (up is positive) and s the length along the bend:
      wall force per foot N = T / R - sign x W x cos a   (sign +1 turns upward, center above; -1 turns downward)
      dT/ds = friction x |N| + W x sin a
    When the cable stays on one wall this is the cable makers' closed form for vertical bends.
    """
    a0, th = math.radians(a_in_deg), math.radians(angle_deg)
    h = th / VSTEPS

    def wall(T, a):
        return T / R - sign * W * math.cos(a)

    def f(T, a):  # dT per radian of bend
        return R * (mu * abs(wall(T, a)) + W * math.sin(a))

    T, held = t_in, False
    worst, top = abs(wall(T, a0)), t_in
    for k in range(VSTEPS):
        a = a0 + sign * k * h
        k1 = f(T, a)
        k2 = f(T + h / 2 * k1, a + sign * h / 2)
        k3 = f(T + h / 2 * k2, a + sign * h / 2)
        k4 = f(T + h * k3, a + sign * h)
        nxt = T + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        if nxt <= 0:
            nxt, held = 0.0, True
        T = nxt
        top = max(top, T)
        worst = max(worst, abs(wall(T, a + sign * h)))
    if peak is not None:
        peak.append(top)
    return T, worst, held


def _flat_bend(t_in, W, mu_eff, R, angle_deg):
    """A bend in a level plane with the cable's weight in it, the full horizontal-bend equation:
    T out = T in x cosh(k) + sqrt(T in^2 + (W x R)^2) x sinh(k), k = weight correction x friction x angle in radians.
    It is never under T in x e^k."""
    k = mu_eff * math.radians(angle_deg)
    return t_in * math.cosh(k) + math.sqrt(t_in * t_in + (W * R) ** 2) * math.sinh(k)


class _Rows(list):
    """The rows of one direction, and the highest tension anywhere along it: the feed at the entry, every piece's
    start and end, and the highest inside a vertical bend."""
    peaks: list


def _walk(seq, W, mu_eff, t0, share):
    """Walk one direction. Rows of (seg, t_in, t_out, sidewall or None, held at 0); rows.peaks holds the highest
    tension on each piece, its start and end and anything inside it."""
    rows, t = _Rows(), t0
    rows.peaks = []
    for s in seq:
        t_in = t
        inside = []
        if s["kind"] == "bend" and s["vertical"]:
            t, wmax, held = _vertical_bend(t_in, W, mu_eff, s["r_ft"], s["a_in"], s["sign"], s["angle"], inside)
            # weight can add to the sidewall and never takes away: the larger of T out / R and the largest wall force
            rows.append((s, t_in, t, share * max(wmax, t / s["inside_r_ft"]), held))
        elif s["kind"] == "bend":
            t = _flat_bend(t_in, W, mu_eff, s["r_ft"], s["angle"])
            rows.append((s, t_in, t, share * t / s["inside_r_ft"], False))
        elif s["kind"] == "gentle":
            t = t_in * math.exp(mu_eff * math.radians(s["angle"]))
            rows.append((s, t_in, t, None, False))
        else:
            th = math.radians(s["slope"])
            cosine = 0.0 if abs(s["slope"]) == 90 else math.cos(th)
            raw = t_in + W * s["length"] * (mu_eff * cosine + math.sin(th))
            t = max(0.0, raw)
            if raw <= 0:
                s = dict(s, raw_exit=raw)
            rows.append((s, t_in, t, None, raw <= 0))
        rows.peaks.append(max([t_in, t] + inside))
    return rows


def _radius_to_pass(s, t_in, W, mu_eff, share, limit):
    """Smallest whole-inch radius that brings this bend's sidewall to the limit, or None past 240 in."""
    def sw(r_in):
        inside_r_ft = (r_in - s["bore_in"] / 2) / 12
        if not s["vertical"]:
            return share * _flat_bend(t_in, W, mu_eff, r_in / 12.0, s["angle"]) / inside_r_ft
        t_out, wmax, _ = _vertical_bend(t_in, W, mu_eff, r_in / 12.0, s["a_in"], s["sign"], s["angle"])
        return share * max(wmax, t_out / inside_r_ft)

    top = int(RADIUS_MAX_IN)
    if sw(top) > limit:
        return None
    lo, hi = int(math.floor(s["r_in"])), top    # sw(lo) is over, sw(hi) is under
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if sw(mid) > limit:
            lo = mid
        else:
            hi = mid
    return hi


# ---------------------------------------------------------------- words
def _lb(x) -> str:
    return f"{x:,.1f}"


def _lb0(x) -> str:
    return f"{x:,.0f}"


def _piece(s) -> str:
    if s["kind"] == "bend":
        v = "" if not s["vertical"] else (", vertical, turning up" if s["sign"] > 0 else ", vertical, turning down")
        return f"bend {s['k']}: {fmt(s['angle'])} deg at {fmt(s['r_in'])} in radius{v}"
    if s["kind"] == "gentle":
        at = f" at bend {s['at']}" if s.get("at") else ""
        return f"slope change of {fmt(s['angle'], 2)} deg{at} between straights {s['after']} and {s['before']}"
    way = ""
    if abs(s["rise"]) > 1e-9:
        way = (f", climbing {fmt(abs(s['rise']))} ft" if s["rise"] > 0 else f", dropping {fmt(abs(s['rise']))} ft")
    return f"straight {s['n']}: {fmt(s['length'])} ft{way}"


def _desc(groups) -> str:
    return " + ".join(f"{g['count']} x {g['size']}" for g in groups)


@register("pulling-tension", "Pulling tension both ways, which end to pull from, sidewall at each bend, and the "
          "fit, fill, clearance, jam, and bend total checks.", EXAMPLE, TALK, contract=True, independent_checks=True)
def pulling_tension(inputs: dict) -> Result:
    # current_carrying is a Chicago question only: off a Chicago run it is refused like any input not on the contract.
    _refuse_keys(inputs, TOP_KEYS + (CHICAGO_KEYS if chicago.on() else ()), "")
    r = Result("pulling-tension", "Pulling tension", inputs, {})
    for t in ("pulling_limits", "pulling_attachment_limits", "conduit_id_in", "conduit_fill_limit",
              "pull_feed_tension_default", "pull_alike_and_riders", "pulling_friction"):
        r.use_table(t)

    groups = _groups(r, inputs)
    ch_cc = None
    if chicago.on() and _given(inputs, "current_carrying"):
        ch_cc = need(inputs, "current_carrying", int, minimum=0, maximum=sum(g["count"] for g in groups))
    kind = methods.pipe_kind(need(inputs, "conduit_type", str), "conduit_type")
    local_codes.uses(method=need(inputs, "conduit_type", str), resolved=local_codes.pipe_word(kind),
                     where="this pull")
    ts = need(inputs, "trade_size", str)
    id_rows = tables.TABLES["conduit_id_in"]["values"]
    if ts not in id_rows:
        raise ValueError(f"Trade size {ts!r} is not in the pipe table. It has {', '.join(id_rows)} inch. Ask the user the "
                         "trade size again.")
    D = tables.lookup("conduit_id_in", ts, kind)
    pipe_names = {"EMT": "EMT", "RMC": "rigid", "IMC": "IMC", "PVC40": "PVC schedule 40", "PVC80": "PVC schedule 80"}
    pipe = f"{ts} in {pipe_names[kind]}"
    if D is None:
        raise ValueError(f"{pipe_names[kind]} is not made in {ts} inch. Ask the user the pipe again.")
    D = float(D)
    attach = _attachment(need(inputs, "attachment", str))

    # ---- friction: a floor by jacket when given; a lubricated-pull pair by jacket when not
    fr_tab = tables.TABLES["pulling_friction"]["values"]
    # Riders do not set the class: every cable that is not a rider has to be THHN or THWN-2.
    _ar = tables.TABLES["pull_alike_and_riders"]["values"]
    _dmax = max(g["d"] for g in groups)
    _alike = [g for g in groups if g["d"] >= float(_ar["alike, at least this times the largest diameter"]) * _dmax - 1e-12]
    _rest = [g for g in groups if g not in _alike]
    _riders_ok = (sum(g["cmil"] * g["count"] for g in _rest)
                  <= float(_ar["riders together, at most this many large cables in circular mils"])
                  * max(g["cmil"] for g in _alike) + 1e-9)
    _jacketed = _alike if _riders_ok else groups     # riders aside, whatever the count of the large cables
    nylon = all(g["in_tables"] and tables.insulation_table(g["ins"]) == "thhn_diameter_in" for g in _jacketed)
    jacket = "nylon" if nylon else "other"
    metal_pipe = kind in ("EMT", "RMC", "IMC")
    fr_light = float(fr_tab[f"{jacket}: worked at"])
    fr_heavy = float(fr_tab["other: checked at"] if not nylon else
                     fr_tab["nylon in EMT, IMC, or rigid: checked at"] if metal_pipe else fr_tab["nylon in PVC: checked at"])
    fr_given = _given(inputs, "friction")
    inputs.get("friction")
    fr_typed = None
    if fr_given:
        mu = need(inputs, "friction", float)
        if not 0 < mu <= FRICTION_MAX:
            raise ValueError(f"Input 'friction' is {mu:g}. A friction figure is over 0 and up to {FRICTION_MAX:g}. "
                             "Ask the user for the lube maker's figure for this jacket and this pipe. If the user has none, leave "
                             "it off and a lubricated-pull figure is used.")
        if mu < fr_light - 1e-9:
            fr_typed, mu = mu, fr_light      # a typed number only moves toward the safe side
        mu_low = None
    else:
        mu_low, mu = fr_light, fr_heavy
    puller_given = _given(inputs, "puller_limit_lb")
    inputs.get("puller_limit_lb")
    if puller_given:
        puller_lim = need(inputs, "puller_limit_lb", float)
        if not PULLER_RANGE_LB[0] <= puller_lim <= PULLER_RANGE_LB[1]:
            raise ValueError(f"Input 'puller_limit_lb' is {fmt(puller_lim)}. It takes {fmt(PULLER_RANGE_LB[0])} to "
                             f"{fmt(PULLER_RANGE_LB[1])} lb, the lowest rating of the puller, the rope, or the swivel. "
                             "If the user said kips or tons, give it in pounds with the unit. Read it back and ask.")
    feed_given = _given(inputs, "feed_tension_lb")
    inputs.get("feed_tension_lb")
    if feed_given:
        feed_in = need(inputs, "feed_tension_lb", float)
        if not FEED_RANGE_LB[0] <= feed_in <= FEED_RANGE_LB[1]:
            raise ValueError(f"Input 'feed_tension_lb' is {fmt(feed_in)}. It takes {fmt(FEED_RANGE_LB[0])} to "
                             f"{fmt(FEED_RANGE_LB[1])} lb of drag at the reel. Read it back and ask.")
    ends = []
    for key, default in (("end_a", "end a"), ("end_b", "end b")):
        raw = inputs.get(key)
        if raw in (None, ""):
            ends.append(default)
            continue
        if not isinstance(raw, str) or not raw.strip():
            raise ValueError(f"Input '{key}' is {raw!r}. It takes words only, the name the user uses for that end, like 'the "
                             "panel' or 'the gear'. Ask the user.")
        ends.append(raw.strip())
    end_a, end_b = ends
    if end_a.lower() == end_b.lower():
        raise ValueError(f"Both ends are called {end_a!r}. Ask the user what they call each end, so the answer can say "
                         "which end to put the puller on.")
    gentle_max = float(next(iter(tables.TABLES["pull_gentle_slope_change_deg"]["values"].values())))
    stretch_ft = float(next(iter(tables.TABLES["pull_slope_change_stretch_ft"]["values"].values())))
    segs = _walk_slopes(_segments(inputs.get("segments"), ts, D), gentle_max, stretch_ft)

    # ---- the pipe and the wires: which are alike, which ride, and will they go in. Refused before any tension math.
    r.step("Pipe inside diameter", "from the pipe table", pipe, f'{D:.3f} in')
    for g in groups:
        r.step(f"Conductor group {g['n']}: {g['count']} x {g['size']} {'copper' if g['material'] == 'cu' else 'aluminum'}"
               f" {g['ins']}", g["src"], "", f"{g['d']:.3f} in across")
    ar = tables.TABLES["pull_alike_and_riders"]["values"]
    alike_k = float(ar["alike, at least this times the largest diameter"])
    rider_k = float(ar["riders together, at most this many large cables in circular mils"])
    n_total = sum(g["count"] for g in groups)
    d = max(g["d"] for g in groups)
    alike = [g for g in groups if g["d"] >= alike_k * d - 1e-12]
    rest = [g for g in groups if g not in alike]
    n_alike = sum(g["count"] for g in alike)
    big_cm = max(g["cmil"] for g in alike)
    rest_cm = sum(g["cmil"] * g["count"] for g in rest)
    riders_ok = rest_cm <= rider_k * big_cm + 1e-9
    ods = sorted((g["d"] for g in groups for _ in range(g["count"])), reverse=True)
    if ods[0] > D + GEO_TOL:          # certain only when wider; exactly the bore fits with no clearance
        raise ValueError(f"{article(format(ods[0], '.3f'), cap=True)} in cable is wider than the {D:.3f} in pipe. It will not go in. Ask for a "
                         "bigger pipe.")
    if n_alike >= 3 and TRI_FIT * d > D + GEO_TOL:
        raise ValueError(f"Three {d:.3f} in cables need a pipe at least {TRI_FIT:.3f} x {d:.3f} = {TRI_FIT * d:.3f} in "
                         f"inside. The {pipe} is {D:.3f} in. They will not go in. Ask for a bigger pipe.")
    if len(ods) >= 2 and ods[0] + ods[1] > D + GEO_TOL:
        raise ValueError(f"The two largest cables, {ods[0]:.3f} and {ods[1]:.3f} in, are {ods[0] + ods[1]:.3f} in "
                         f"side by side, wider than the {D:.3f} in pipe. They will not go in. Ask for a bigger pipe.")
    pipe_area = tables.conduit_area_in2(kind, ts)          # the total Chapter 9 Table 4 prints

    def g_area(g):
        """A group's area as Table 5 (or 8, bare) prints it; a cable off its sheet is pi / 4 x OD squared."""
        if g["in_tables"]:
            return tables.wire_area_in2(g["size"], g["ins"])
        return tables.wire_area_from_d(g["d"])
    cable_area = sum(g_area(g) * g["count"] for g in groups)
    if cable_area > pipe_area:
        raise ValueError(f"The cables take {cable_area:.2f} sq in and the pipe has {pipe_area:.2f} sq in inside. They "
                         "will not go in. Ask for a bigger pipe.")

    if n_total == 1:
        arr = "one"
    elif riders_ok and n_alike == 3:
        arr = "three"
    elif riders_ok and n_alike == 4:
        arr = "four"
    elif riders_ok and n_alike >= 5:
        arr = "five"
    else:
        arr = "bundle"
    two_wire = arr == "bundle" and riders_ok and n_alike == 2     # how two wires lie is not known
    wc_lo = None
    share_pack = None        # three with riders: the share on the pack's own figure, the light end
    rider_doubt = False      # the mixed-size alternative raises drag, sidewall share, or both
    riders = rest if arr in ("three", "four", "five") else []
    words = {"one": "one cable", "three": "three", "four": "four", "five": "five or more", "bundle": "a bundle"}
    r.step("Which arrangement",
           f"cables within {fmt((1 - alike_k) * 100, 0)} percent of the largest diameter are alike. Smaller wires are "
           "riders when together they are no more than one large cable in circular mils. One cable alone is one. "
           "Three, four, or five or more alike with nothing else but riders is three, four, or five or more. "
           "Anything else is a bundle. Every formula uses the largest diameter",
           f"largest {d:.3f} in; alike ({alike_k} x {d:.3f} = {alike_k * d:.3f} in or more): "
           + ", ".join(f"{g['count']} x {g['size']} {g['ins']} ({g['d']:.3f} in)" for g in alike)
           + "; smaller: " + (", ".join(f"{g['count']} x {g['size']} ({g['d']:.3f} in)" for g in rest) or "none")
           + (f", {fmt(rest_cm, 0)} cmil against {fmt(big_cm, 0)} for one large cable" if rest else ""),
           words[arr])

    # ---- weight
    W = sum(g["w"] * g["count"] for g in groups)
    for g in groups:
        bare = tables.bare_weight_lb_per_ft(g["material"], g["size"])
        r.step(f"Weight of one {g['size']} {g['ins']}",
               "metal: cmil x density x 1.02 stranding; insulation: (pi/4 x OD^2 - metal area) x 12 in x "
               f"{tables.INSULATION_DENSITY_LB_PER_IN3} lb per cu in",
               f"{fmt(g['cmil'], 0)} x {tables.DENSITY_LB_PER_CMIL_FT[g['material']]:.4g} x 1.02 = {bare:.4f}; "
               f"insulation on {article(format(g['d'], '.3f'))} in cable = {g['w'] - bare:.4f}", f"{g['w']:.4f} lb/ft")
    r.step("Weight of the whole bundle, every wire in the pipe", "sum of (one conductor x count)",
           " + ".join(f"{g['w']:.4f} x {g['count']}" for g in groups), f"{W:.4f} lb/ft")

    # ---- weight correction and sidewall share
    x = d / (D - d)
    up = tables.TABLES["pull_four_and_up_figures"]["values"]
    if arr == "one":
        wc, share0 = 1.0, 1.0
        r.step("Weight correction", "one cable: no correction", "", "1.0000")
        r.step("Sidewall share on the worst cable", "one cable: the whole tension", "", "1.0000")
    elif arr == "three":
        wc_c = 1 + 4.0 / 3.0 * x * x
        wc_t = 1 / math.sqrt(1 - x * x)
        wc0 = max(wc_c, wc_t)
        sh_c, sh_t = (3 * wc_c - 2) / 3, wc_t / 2
        share0 = max(sh_c, sh_t)
        r.step("Weight correction, three cables",
               "the larger of cradled 1 + 4/3 x x^2 and triangular 1 / sqrt(1 - x^2), x = d / (D - d). How they lie "
               "is not asked, so the larger is used",
               f"x = {d:.3f} / ({D:.3f} - {d:.3f}) = {x:.4f}; cradled {wc_c:.4f}; triangular {wc_t:.4f}", f"{wc0:.4f}")
        wc = wc0
        if riders:
            raise_k = float(next(iter(tables.TABLES["pull_three_with_riders_raise"]["values"].values())))
            r.use_table("pull_three_with_riders_raise")
            wc_mod = wc0 * raise_k
            pub = float(up["bundle: weight correction, at least"])
            r.use_table("pull_four_and_up_figures")
            r.step("Weight correction, three cables with riders", f"raised {fmt((raise_k - 1) * 100, 0)} percent "
                   "as a Fieldcraft estimate. Check the actual layout with the cable maker",
                   f"{wc0:.4f} x {raise_k}", f"{wc_mod:.4f}")
            if pub > wc_mod + 1e-9:
                wc, wc_lo, rider_doubt = pub, wc_mod, True
                r.step("Weight correction, three cables with riders, the heavy end",
                       f"the cable makers' published {fmt(pub)} for four or more cables or mixed sizes (Polywater; "
                       "Cerrowire gives it for four or more), over the "
                       "pack's own figure. A check passes clean only here; one that fails here and passes at the "
                       "pack's figure is MARGINAL, and FAIL only when it is over there too",
                       f"larger of {fmt(pub)} and {wc_mod:.4f}", f"{wc:.4f}")
            else:
                wc = wc_mod
        r.step("Sidewall share on the worst cable, three cables",
               "the larger of cradled (3 x wc - 2) / 3 and triangular wc / 2, each on its own weight correction, "
               "before any raise for riders",
               f"(3 x {wc_c:.4f} - 2) / 3 = {sh_c:.4f}; {wc_t:.4f} / 2 = {sh_t:.4f}", f"{share0:.4f}")
        # Drag and sidewall share can cross their respective alternatives at different diameters.
        if riders:
            mixed_share = max((3 * pub - 2) / 3, wc / 2)
            if mixed_share > share0 + 1e-9:
                share_pack, share0 = share0, mixed_share
                rider_doubt = True
                r.step("Sidewall share on the worst cable, three cables with riders, the heavy end",
                       "the larger of the cradled share on the published mixed-size correction and half the "
                       f"weight correction actually used. The light end keeps the three-cable share {share_pack:.4f}",
                       f"larger of (3 x {fmt(pub)} - 2) / 3 and {wc:.4f} / 2", f"{share0:.4f}")
    else:
        r.use_table("pull_four_and_up_figures")
        if arr == "four":
            a4, s4 = float(up["four alike: weight correction, this plus x"]), float(up["four alike: sidewall share, this plus x"])
            floor = float(up["bundle: weight correction, at least"])
            wc = max(floor, a4 + x)
            share0 = max(s4 + x, wc / 2)
            r.step("Weight correction, four alike", f"the larger of Polywater's {fmt(floor)} and Fieldcraft's "
                   f"{fmt(a4)} + x, x = d / (D - d)",
                   f"x = {d:.3f} / ({D:.3f} - {d:.3f}) = {x:.4f}; larger of {fmt(floor)} and {a4 + x:.4f}",
                   f"{wc:.4f}")
            r.step("Sidewall share on the worst cable, four alike", f"greater of the pack figure {fmt(s4)} + x and Polywater's WCF / 2",
                   f"greater of {s4 + x:.4f} and {wc / 2:.4f}", f"{share0:.4f}")
        else:
            key = "five or more alike: weight correction, at least" if arr == "five" else \
                "bundle: weight correction, at least"
            fl = float(up[key])
            wc = max(fl, 1.05 + x)
            r.step(f"Weight correction, {'five or more alike' if arr == 'five' else 'a bundle'}",
                   f"the larger of {fmt(fl)} and 1.05 + x, x = d / (D - d). Fieldcraft's own linear estimate"
                   + (". For two wires this is the heavy end: two can lie side by side on the bottom or one can ride "
                      "the other, and nobody on the floor knows which" if two_wire else ""),
                   f"x = {d:.3f} / ({D:.3f} - {d:.3f}) = {x:.4f}; larger of {fmt(fl)} and {1.05 + x:.4f}", f"{wc:.4f}")
            if two_wire:
                wc_lo = 1 / math.sqrt(1 - x * x)
                r.step("Weight correction, two wires, the light end", "Southwire's figure for two cables, 1 / sqrt(1 - "
                       "(d / (D - d))^2). A check passes clean only at the heavy end; one that fails there and "
                       "passes here is MARGINAL, and FAIL only when it is over here too",
                       f"1 / sqrt(1 - {x:.4f}^2)", f"{wc_lo:.4f}")
            if arr == "five":
                share0 = wc / 2
                r.step("Sidewall share on the worst cable, five or more alike", "Polywater: weight correction / 2",
                       f"{wc:.4f} / 2", f"{share0:.4f}")
            else:
                share0 = max(1.0, wc / 2) if n_total >= 4 else 1.0
                r.step("Sidewall share on the worst cable, a bundle",
                       "the whole tension on one cable, with a floor of half the weight correction for four or more",
                       "", f"{share0:.4f}")
    rider_cmil = sum(g["cmil"] * g["count"] for g in riders)
    if wc_lo is None:
        wc_lo = wc
    total_cmil = sum(g["cmil"] * g["count"] for g in groups)
    share = share0
    # Published two-cable, side-by-side alternative.
    share_lo0 = wc_lo / 2 if two_wire else (share_pack if share_pack is not None else share0)
    share_lo = share_lo0
    if rider_cmil > 0:
        part = rider_cmil / total_cmil
        share = share0 * (1 - part) + part
        share_lo = share_lo0 * (1 - part) + part
        r.step("Riders in the sidewall", "the riders carry their part of the tension, by circular mils, and that "
               "part is put on the worst cable in full: share x (1 - riders' part) + riders' part",
               f"riders' part {fmt(rider_cmil, 0)} / {fmt(total_cmil, 0)} = {part:.4f}; "
               f"{share0:.4f} x {1 - part:.4f} + {part:.4f}", f"{share:.4f}")
    if two_wire:
        r.step("Sidewall share, two wires, the light end", "the two side by side use weight correction / 2; one riding the "
               "other puts it all on the bottom wire, the heavy end. A sidewall check passes clean only at the heavy "
               "end, and FAILS only when it is over here too", "", f"{share_lo:.4f}")

    # ---- friction and feed
    if fr_given:
        if fr_typed is not None:
            r.step("Friction", f"given as {fr_typed:g}, under {fr_light:g}, the light end of a lubricated pull for "
                   "this jacket and this pipe, so it is worked at the light end. Confirm the supplied figure with "
                   "the lubricant maker for this jacket and raceway", "", f"{mu:.2f}")
        else:
            r.step("Friction", "as supplied for a lubricated pull", "", f"{mu:.2f}")
    else:
        r.step("Friction", "not given, so assumed for a lubricated pull: "
               + ("every cable is THHN or THWN-2, the nylon jacket, riders aside" if nylon else
                  "not every cable is THHN or THWN-2, riders aside")
               + f", so worked at {mu_low:g} and at {mu:g}. A check passes clean only at {mu:g}. One that fails at "
               f"{mu:g} and passes at {mu_low:g} is MARGINAL until the lube maker's figure is given", "",
               f"{mu:.2f} for the checks")
    mu_eff = wc * mu
    r.step("Effective friction", "weight correction x friction", f"{wc:.4f} x {mu:.2f}", f"{mu_eff:.4f}")
    fdef = tables.TABLES["pull_feed_tension_default"]["values"]
    floor_lb, times, per_c = (float(fdef["floor lb"]), float(fdef["times the bundle weight in lb per ft"]),
                              float(fdef["lb for each conductor"]))
    feed_default = max(times * W, per_c * n_total, floor_lb)
    feed_sub = (f"largest of {fmt(times)} x {W:.4f} = {times * W:.2f}, {fmt(per_c)} x {n_total} = "
                f"{per_c * n_total:.2f}, and {fmt(floor_lb)}")
    feed_formula = (f"the largest of {fmt(times)} x the bundle weight per foot, {fmt(per_c)} lb for each conductor, and "
                    f"{fmt(floor_lb)} lb. A heavy bundle drags a reel harder, and every bend multiplies it")
    feed_used = feed_given and feed_in > feed_default + 1e-9    # at or under the reel drag, it changes nothing
    if feed_used:
        t0 = feed_in
        r.step("Feed tension at the reel", f"as given, over the reel drag ({feed_formula}), so it replaces the reel "
               "drag at the heavy end. A helper feeding the wire takes the place of reel drag whatever the reel "
               "measures, so fed by hand stays the light end", feed_sub, f"{_lb(t0)} lb")
    elif feed_given:
        t0 = feed_default
        r.step("Feed tension at the reel", f"a feed figure can only raise the reel drag. {fmt(feed_in, 1)} lb is at "
               f"or under the {_lb(feed_default)} lb reel drag, so it changes nothing: worked as if not given, at "
               f"reel drag and fed by hand. Reel drag is {feed_formula}", f"{fmt(feed_in, 1)} given; {feed_sub}",
               f"{_lb(t0)} lb")
    else:
        t0 = feed_default
        r.step("Feed tension at the reel", f"not given, so reel drag: {feed_formula}", feed_sub, f"{_lb(t0)} lb")
    # fed by hand stays the light end, whatever the reel measures
    r.use_table("pull_feed_by_hand")
    hdef = tables.TABLES["pull_feed_by_hand"]["values"]
    h_times, h_per = float(hdef["times the bundle weight in lb per ft"]), float(hdef["lb for each conductor"])
    t_hand = min(t0, max(h_times * W, h_per * n_total))
    r.step("Feed tension with the wire fed by hand", f"the larger of {fmt(h_times)} x the bundle weight per foot "
           f"and {fmt(h_per)} lb for each conductor, about the weight of the {fmt(h_times)} ft of wire hanging "
           "between the reel and the pipe. Every check is worked at reel drag. One that fails at reel drag and "
           "passes fed by hand is MARGINAL",
           f"larger of {fmt(h_times)} x {W:.4f} = {h_times * W:.2f} and {fmt(h_per)} x {n_total} = "
           f"{h_per * n_total:.2f}", f"{_lb(t_hand)} lb")

    # ---- the run, as given
    for s in segs:
        if s["kind"] == "bend":
            if s["snapped"] is not None:
                r.use_table("pull_tightest_standard_bend_in")
                r.step(f"Bend {s['k']} radius", f"given as {fmt(s['snapped'], 3)} in, within "
                       f"{fmt(RADIUS_SNAP * 100, 0)} percent under the tightest standard bend for {ts} in pipe, so read "
                       "as that standard bend, said short; feet = inches / 12", f"{fmt(s['r_in'])} / 12",
                       f"{fmt(s['r_in'])} in, {s['r_ft']:.3f} ft")
            elif s["r_given"]:
                r.step(f"Bend {s['k']} radius", "as given, in inches; feet = inches / 12",
                       f"{fmt(s['r_in'])} / 12", f"{fmt(s['r_in'])} in, {s['r_ft']:.3f} ft")
            else:
                r.use_table("pull_tightest_standard_bend_in")
                r.step(f"Bend {s['k']} radius", f"not given, so the tightest standard bend for {ts} in pipe, the "
                       "heavy side; feet = inches / 12", f"{fmt(s['r_in'])} / 12",
                       f"{fmt(s['r_in'])} in, {s['r_ft']:.3f} ft")
            r.step(f"Bend {s['k']} inside radius for sidewall", "centerline radius minus half the conduit bore",
                   f"({fmt(s['r_in'])} - {D:.3f} / 2) / 12", f"{s['inside_r_ft']:.3f} ft")
        elif s["kind"] == "straight" and abs(s["rise"]) > 1e-9:
            r.step(f"Straight {s['n']} slope, from its rise", "slope = arcsin(rise / length), walking from "
                   f"{end_a} to {end_b}; a drop is negative", f"arcsin({fmt(s['rise'])} / {fmt(s['length'])})",
                   f"{fmt(s['slope'], 2)} deg, {'climbing' if s['rise'] > 0 else 'dropping'} toward {end_b}")
        elif s["kind"] == "gentle":
            at = (f" at bend {s['at']}, which is flat" if s["at"] and not any(
                b["kind"] == "bend" and b["k"] == s["at"] and b["vertical"] for b in segs) else
                  f" left over at bend {s['at']}" if s["at"] else ", no bend given")
            r.step(f"Slope change between straights {s['after']} and {s['before']}{at}",
                   f"{fmt(gentle_max)} degrees or less: buried pipe following the trench. It turns the cable all the "
                   "same, so it multiplies the tension the way a bend of that angle does, with no radius and no "
                   "sidewall check, and it counts in the bend total. Slope changes with less than "
                   f"{fmt(stretch_ft)} ft of pipe between them add up, and over {fmt(gentle_max)} degrees in all is "
                   "refused as a bend", "", f"{fmt(s['angle'], 2)} deg")
    if any(s["kind"] == "gentle" for s in segs):
        r.use_table("pull_gentle_slope_change_deg")
        r.use_table("pull_slope_change_stretch_ft")

    # ---- both directions
    rev = _reverse(segs)

    def both(m_eff, t_start, sh=None):
        sh = share if sh is None else sh
        return {"b": _walk(segs, W, m_eff, t_start, sh), "a": _walk(rev, W, m_eff, t_start, sh)}

    # The heavy end (the higher friction, reel drag) and the light end (the lower friction, fed by hand), and the two
    # mixed cases between them. A friction the user gave collapses its pair. A feed the user gave moves only the heavy end.
    HH, LH, HF, LF = ("hi", "reel"), ("lo", "reel"), ("hi", "hand"), ("lo", "hand")
    mu_lo_eff = mu_eff if fr_given else wc * mu_low
    rows = both(mu_eff, t0)
    low = None if fr_given else both(mu_lo_eff, t0)
    corner = {HH: rows, LH: low or rows, HF: both(mu_eff, t_hand), LF: both(mu_lo_eff, t_hand)}
    lube_in_play = not fr_given
    hand_in_play = t_hand < t0 - 1e-9
    # Past the light end, what a heavy assumption alone can still hide: a lube maker's figure under the pack's light
    # end, and two wires lying side by side. They can turn a FAIL into MARGINAL, never into a pass.
    LL = ("least", "hand")
    mu_least = fr_typed if fr_typed is not None else (mu if fr_given else mu_low)
    beyond = fr_typed is not None or two_wire or rider_doubt
    corner[LL] = both(wc_lo * mu_least, t_hand, share_lo) if beyond else corner[LF]

    lim_cmil = {m: float(_LIM[f"conductor {m} lb/cmil"]) for m in ("cu", "al")}
    k_share = float(_LIM["share when more than 3 conductors"])
    big_cmil = max(g["cmil"] for g in groups)
    big_c = [g for g in groups if abs(g["cmil"] - big_cmil) < 1e-6]
    n_bigc = sum(g["count"] for g in big_c)
    all_raw = sum(lim_cmil[g["material"]] * g["cmil"] * g["count"] for g in groups)
    big_raw = sum(lim_cmil[g["material"]] * g["cmil"] * g["count"] for g in big_c)
    all_lim = all_raw * (k_share if n_total > 3 else 1.0)
    big_lim = big_raw * (k_share if n_bigc > 3 else 1.0)
    cond_lim = min(all_lim, big_lim)
    r.step("The conductors, on every conductor in the pipe",
           "lb per cmil x cmil x count" + (f", x {k_share} with more than three" if n_total > 3 else ""),
           " + ".join(f"{lim_cmil[g['material']]} x {fmt(g['cmil'], 0)} x {g['count']}" for g in groups)
           + (f", x {k_share}" if n_total > 3 else ""), f"{_lb0(all_lim)} lb")
    r.step("The conductors, on the largest only",
           "lb per cmil x cmil x count" + (f", x {k_share} with more than three of them" if n_bigc > 3 else ""),
           " + ".join(f"{lim_cmil[g['material']]} x {fmt(g['cmil'], 0)} x {g['count']}" for g in big_c)
           + (f", x {k_share}" if n_bigc > 3 else ""), f"{_lb0(big_lim)} lb")
    r.step("The conductors", "the lower of the two. It covers a ground that is or is not made up into the eye, and a "
           "grip that is or is not over the small wire", f"lower of {_lb0(all_lim)} and {_lb0(big_lim)}",
           f"{_lb0(cond_lim)} lb")
    grip_like = attach in ("grip", "hand")
    att_name = {"grip": "basket grip", "hand": "pull by hand", "eye": "pulling eye"}[attach]
    att_lim = float(_ATT["basket grip lb"] if grip_like else _ATT["pulling eye cap lb"])
    if attach == "hand":
        r.step("Pulled by hand", "held to the grip figure, a common one; nobody pulls this by hand", "",
               f"{_lb0(att_lim)} lb")
    else:
        r.step(f"The {att_name}", "a common figure; the grip or eye maker's rating governs"
               + ("; tape is held to the grip figure" if attach == "grip" else ""), "", f"{_lb0(att_lim)} lb")
    on_att = "pulled by hand" if attach == "hand" else f"on a {att_name}"
    limits = [(cond_lim, "set by the conductors"),
              (att_lim, "set by the hand pull" if attach == "hand" else f"set by the {att_name}")]
    if puller_given:
        r.step("The puller, rope, or swivel", "as given, the lowest of their ratings", "", f"{_lb0(puller_lim)} lb")
        limits.append((puller_lim, "set by the puller"))
    allow, governs = min(limits, key=lambda v: v[0])
    r.step("Allowed tension", "the lowest of these", "lowest of " + ", ".join(_lb0(v) for v, _ in limits),
           f"{_lb0(allow)} lb, {governs}")
    sw_lim = float(_LIM["sidewall 600 V power cable lb/ft"])

    def summary(key, rws):
        # A zero clamp preserves worksheet arithmetic, not a continuous pull. Keep the established entry peak.
        stop = next((i for i, row in enumerate(rws) if row[4]), len(rws))
        held = stop < len(rws)
        peaks = rws.peaks[:stop] + ([rws[stop][1]] if held else [])
        tmax_k = max(range(len(peaks)), key=lambda k: peaks[k])
        tmax = peaks[tmax_k]
        where = ("end" if tmax_k == len(rws) - 1 and tmax <= rws[-1][2] + 1e-9 else
                 "entry" if tmax_k == 0 and tmax <= rws[0][1] + 1e-9 else
                 "out" if tmax <= rws[tmax_k][2] + 1e-9 else "inside")
        sws = [(row[0]["k"], row[3]) for row in rws if row[3] is not None]
        open_bends = {row[0]["k"] for row in rws[stop:] if row[3] is not None}
        sw_fails = [(k, v) for k, v in sws if k not in open_bends and v > sw_lim + 1e-9]
        t_ok = tmax <= allow + 1e-9
        ok = False if not t_ok or sw_fails else None if held else True
        return {"key": key, "puller": end_b if key == "b" else end_a, "feed": end_a if key == "b" else end_b,
                "rows": rws, "tend": rws[-1][2], "tmax": tmax, "tmax_at": tmax_k, "tmax_where": where,
                "swmax": max((v for _, v in sws), default=0.0), "sws": sws, "sw_fails": sw_fails,
                "t_ok": t_ok, "held": held, "stop": stop, "open_bends": open_bends, "ok": ok}

    def need_of(ok):
        # None means no physical result at that feed/friction combination. Never suggest it as a remedy.
        if ok[HH]:
            return "pass"
        h, lu = hand_in_play and ok[HF], lube_in_play and ok[LH]
        if h or lu:
            return "either" if h and lu else "hand" if h else "lube"
        if ok[LF]:
            return "both"
        if beyond and ok[LL]:
            return "beyond"
        return "hold" if None in ok.values() else "fail"

    def direction_grade(cases):
        if grip_like and cases[HH]["tmax"] > att_lim + 1e-9:
            return "fail"
        return need_of({c: case["ok"] for c, case in cases.items()})

    scenarios = {k: {c: summary(k, pair[k]) for c, pair in corner.items()} for k in ("b", "a")}
    dirs = {k: cases[HH] for k, cases in scenarios.items()}
    for k in ("b", "a"):
        d_ = dirs[k]
        d_["grade"] = direction_grade(scenarios[k])
        for index, (s, ti, to, sw, held) in enumerate(d_["rows"]):
            if index == d_["stop"]:
                r.step(f"HOLD at {_piece(s)} toward {d_['puller']}", "Positive tension was lost. "
                       "This and all following rows in this direction are diagnostic only.")
            if s["kind"] == "straight":
                th = math.radians(s["slope"])
                cs, sn = math.cos(th), math.sin(th)
                cs, sn = (0.0 if abs(cs) < 1e-12 else cs), (0.0 if abs(sn) < 1e-12 else sn)
                r.step(f"Puller at {d_['puller']}: {_piece(s)}",
                       "T out = T in + W x L x (effective friction x cos slope + sin slope), never under 0",
                       f"{_lb(ti)} + {W:.4f} x {fmt(s['length'])} x ({mu_eff:.4f} x {cs:.4f} "
                       f"{'-' if sn < 0 else '+'} {abs(sn):.4f})",
                       f"in {_lb(ti)} lb, out {_lb(to)} lb" + (f" (unclamped {_lb(s['raw_exit'])} lb, held at 0)"
                                                               if held else ""))
            elif s["kind"] == "gentle":
                r.step(f"Puller at {d_['puller']}: {_piece(s)}",
                       "worked as a flat bend: T out = T in x e^(effective friction x angle in radians); no sidewall",
                       f"{_lb(ti)} x e^({mu_eff:.4f} x {math.radians(s['angle']):.4f})",
                       f"in {_lb(ti)} lb, out {_lb(to)} lb")
            elif s["vertical"]:
                r.step(f"Puller at {d_['puller']}: {_piece(s)}",
                       f"walked through the bend in {VSTEPS} small steps by its force balance: dT/ds = effective "
                       "friction x |N| + W x sin(slope), wall force N = T / radius "
                       f"{'-' if s['sign'] > 0 else '+'} W x cos(slope); sidewall = share x the larger of T out / inside radius "
                       "and the largest N: weight can add to it and never takes away",
                       f"from {_lb(ti)} lb, slope {fmt(s['a_in'], 1)} to {fmt(s['a_out'], 1)} deg, W {W:.4f}, "
                       f"effective friction {mu_eff:.4f}, centerline radius {s['r_ft']:.3f} ft, "
                       f"inside radius {s['inside_r_ft']:.3f} ft, share {share:.4f}",
                       f"in {_lb(ti)} lb, out {_lb(to)} lb, sidewall {fmt(sw, 0)} lb/ft"
                       + (" (the cable runs on its own weight for part of it; held at 0)" if held else ""))
            else:
                r.step(f"Puller at {d_['puller']}: {_piece(s)}",
                       "the full horizontal-bend equation, with the cable's weight in the bend: T out = T in x cosh(k) "
                       "+ sqrt(T in^2 + (W x R)^2) x sinh(k), k = effective friction x angle in radians, R in feet; "
                       "sidewall = share x T out / inside radius in feet",
                       f"k = {mu_eff:.4f} x {math.radians(s['angle']):.4f} = {mu_eff * math.radians(s['angle']):.4f}; "
                       f"{_lb(ti)} x cosh(k) + sqrt({_lb(ti)}^2 + ({W:.4f} x {s['r_ft']:.3f})^2) x sinh(k); "
                       f"{share:.4f} x {_lb(to)} / {s['inside_r_ft']:.3f}",
                       f"in {_lb(ti)} lb, out {_lb(to)} lb, sidewall {fmt(sw, 0)} lb/ft")

    B, A = dirs["b"], dirs["a"]

    def rank(direction):
        grade = {"pass": 0, "hold": 2, "fail": 3}.get(direction["grade"], 1)
        return grade, direction["tmax"], direction["tend"]

    rec = min(dirs, key=lambda k: rank(dirs[k]))
    R, O = dirs[rec], dirs["a" if rec == "b" else "b"]
    at = scenarios[rec]
    p_need = R["grade"]
    held = p_need == "hold" or R["held"]
    if held:
        lost_case = next(case for case in at.values() if case["held"])
        lost_piece = _piece(lost_case["rows"][lost_case["stop"]][0])
        scenario = "The reel-drag case" if R["held"] else "The lighter case"
        why = f"{scenario} lost tension at {lost_piece} toward {R['puller']}. Confirm continuous tension."
        if not R["held"]:
            if R["sw_fails"]:
                k, v = max(R["sw_fails"], key=lambda pair: pair[1])
                why += f" At reel drag, bend {k} reaches {_lb0(v)} lb/ft against {_lb0(sw_lim)} lb/ft."
            if not R["t_ok"]:
                why += f" Reel tension reaches {_lb0(R['tmax'])} lb against {_lb0(allow)} lb."
    elif rank(R)[0] != rank(O)[0]:
        why = "the only end that passes every check" if R["ok"] else "the only end with a conditional solution"
    else:
        why = "the lower tension, " + ("since both pass every check" if R["ok"] else "both over at reel drag")
    lr = lo_ = None
    if low is not None:
        lr, lo_ = at[LH], scenarios[O["key"]][LH]
        lsw = f"worst sidewall {fmt(lr['swmax'], 0)} lb/ft" if lr["sws"] else "no bends"
        r.step(f"Same run at friction {mu_low:g}, the low end of a lubricated pull",
               "worked the same way, not shown piece by piece",
               f"puller at {R['puller']}: {_lb(lr['tend'])} lb, {lsw}; puller "
               f"at {O['puller']}: {_lb(lo_['tend'])} lb", f"{_lb0(lr['tend'])} lb and {_lb0(lo_['tend'])} lb")
    if hand_in_play:
        hsw = lambda c: (f"worst sidewall {fmt(at[c]['swmax'], 0)} lb/ft" if at[c]["sws"] else "no bends")
        r.step(f"Same run with the wire fed by hand, puller at {R['puller']}",
               "worked the same way from the hand-fed figure, not shown piece by piece",
               f"at {mu:g}: {_lb(at[HF]['tmax'])} lb highest, {hsw(HF)}"
               + (f"; at {mu_low:g}: {_lb(at[LF]['tmax'])} lb highest, {hsw(LF)}" if lube_in_play else ""),
               f"{_lb0(at[HF]['tmax'])} lb" + (f" and {_lb0(at[LF]['tmax'])} lb" if lube_in_play else ""))

    # ---- checks on the recommended direction. A clean pass is earned only at the heavy end (the higher friction,
    # reel drag). A failure at the light end (the lower friction, fed by hand) is a FAIL. Between them is MARGINAL,
    # and the two mixed cases say what the pull needs: fed by hand, the lube figure, or both.
    fails, notes, short, pic_notes = [], [], [], []   # short: the failures worded to fit the picture

    lube_fig = f"use a lube whose maker lists {mu_low:g} or better for this jacket and give me the figure" \
        if lube_in_play else ""
    # nobody can feed wire off a reel that drags what the user measured: free the reel first
    feed_fig = ("free the reel (take the brake off, set it on jacks or a stand so it turns by hand) and have a helper "
                "feed the wire into the pipe" if feed_used else "have a helper feed the wire into the pipe")
    remedy = {"hand": feed_fig[:1].upper() + feed_fig[1:] + ".",
              "lube": lube_fig[:1].upper() + lube_fig[1:] + ".",
              "either": f"{feed_fig[:1].upper() + feed_fig[1:]}, or {lube_fig}.",
              "both": f"It needs both: {feed_fig}, and {lube_fig}."}
    by_hand = "free the reel and feed it by hand" if feed_used else "feed it by hand"
    remedy_short = {"hand": "free the reel and feed the wire in" if feed_used else "have a helper feed the wire in",
                    "lube": f"get a lube figure of {mu_low} or better",
                    "either": f"{by_hand} or get a lube figure", "both": f"{by_hand} and get a lube figure"}
    light = ("with the wire fed by hand" if hand_in_play else "") + (
        (" at " if hand_in_play else "at ") + f"{mu_low:g}" if lube_in_play else "")
    least_parts = ([f"at the supplied friction of {fr_typed:g}"] if fr_typed is not None else []) + (
        [f"with the two wires side by side ({wc_lo:.4f})"] if two_wire else []) + (
        [f"at the pack's own weight correction for three with a rider ({wc_lo:.4f})"] if rider_doubt else [])
    doubt_why = []
    if fr_typed is not None:
        doubt_why.append(f"It passes only at the supplied friction of {fr_typed:g}. The study uses {fr_light:g} "
                         "as the light end of a lubricated pull on the job")
    if two_wire:
        doubt_why.append(f"How the two wires lie is not known: at {wc:.2f} one rides the other, at {wc_lo:.4f} they "
                         "lie side "
                   "by side")
    if rider_doubt and wc == wc_lo:
        least_parts[-1] = f"at the pack's own sidewall share with riders ({share_lo:.4f})"
        doubt_why.append(f"The sidewall share with riders is uncertain. The mixed-size share gives {share:.4f} "
                         f"and the three-cable model gives {share_lo:.4f}")
    elif rider_doubt:
        doubt_why.append(f"How hard a rider wedges the three is not known: the cable makers publish {wc:.2f} for mixed "
                         f"sizes, and this pack's own model gives {wc_lo:.4f}")
    least = " and ".join(least_parts)
    clear_words = "Rerun any proposed change to pipe size, pull length or friction before relying on it"
    remedy["beyond"] = ". ".join(doubt_why) + ". " + clear_words + "."
    why_sw = [w_ + (" and the side-by-side share is half the weight correction" if w_.startswith("How the two") and
                    share_lo < share - 1e-9 else "") for w_ in doubt_why]
    remedy["beyond_sw"] = ". ".join(why_sw) + ". Rerun any proposed bend radius or route change."
    remedy_short["beyond"] = "rerun any proposed change"

    def figures(n, v, lim, unit):
        def f(c):
            return _pair(v[c], lim)[0] + unit
        if n == "hand":
            return f"{f(HH)} at reel drag, {f(HF)} with the wire fed by hand"
        if n == "lube":
            return f"passes at {mu_low:g}, fails at {mu:g} ({f(HH)} at {mu:g}, {f(LH)} at {mu_low:g})"
        if n == "either":
            return (f"{f(HH)} at reel drag and {mu:g}, {f(HF)} with the wire fed by hand, {f(LH)} at "
                    f"{mu_low:g}")
        if n == "beyond":
            return (f"{f(HH)} at the heavy end, {f(LF)} at the light end" + (f" ({light})" if light else "")
                    + f", {f(LL)} " + (f"{light} and " if light else "") + least)
        return f"{f(HH)} at reel drag and {mu:g}, {f(LF)} with the wire fed by hand at {mu_low:g}"

    def still(v, lim, unit):
        c, words_ = (LL, (light + " and " if light else "") + least) if beyond else (LF, light)
        return (f", and still {_pair(v[c], lim)[0]}{unit} {words_}" if words_ else "")

    # tension
    tv = {c: at[c]["tmax"] for c in at}
    t_need = need_of({c: None if case["held"] and case["t_ok"] else case["t_ok"] for c, case in at.items()})
    grip_over = grip_like and tv[HH] > att_lim + 1e-9
    if grip_over:
        t_need = "fail"        # kept: over 1,000 lb on a grip at the heavy end is a FAIL, and an eye is at hand
    if grip_over and attach == "hand":
        eye_words = (" Over 1,000 lb is no pull by hand. Make up a pulling eye on the conductors and put it on a "
                     "puller.")
    elif grip_over:
        eye_words = (" Over 1,000 lb on a grip: make up a pulling eye. A grip over the jacket can skin the wire or "
                     "let go, and a rope that lets go under load is the worst thing on a pull.")
    else:
        eye_words = ""
    t_s, a_s = _pair(tv[HH], allow)
    pct = f"{edge_pct(tv[HH] / allow * 100)} percent of the limit."
    if t_need == "hold":
        t_detail = "Continuous tension is unresolved. The peak shown is diagnostic only."
        if not R["t_ok"]:
            t_detail = f"At reel drag {t_s} lb exceeds {a_s} lb. The lighter comparison lost tension."
    elif t_need == "pass":
        t_detail = pct
    elif t_need == "fail":
        t_detail = pct + " Over" + (still(tv, allow, " lb") if not grip_over else "") + "." + eye_words
    else:
        t_detail = f"MARGINAL: {figures(t_need, tv, allow, ' lb')}, against {a_s} lb allowed. {remedy[t_need]}"
    # A lighter case that lost tension cannot excuse a reel-drag figure that stayed continuous and is over: lead with it.
    reel_over = t_need == "hold" and not R["held"] and not R["t_ok"]
    if reel_over:
        t_detail += " Feeding by hand cannot be counted on here."
    r.check(f"Tension with the puller at {R['puller']}: highest {t_s} lb against {a_s} lb allowed, {governs}",
            t_need != "fail" and not reel_over, t_detail, state="hold" if t_need == "hold" and not reel_over else "")
    if reel_over:
        fails.append(f"Tension {t_s} lb at reel drag with the puller at {R['puller']}, over the {a_s} lb allowed.")
        short.append(f"Tension {t_s} lb at reel drag, over {a_s}")
    if t_need == "fail":
        fails.append(f"Tension {t_s} lb with the puller at {R['puller']}, over the {a_s} lb allowed, {governs}"
                     + (still(tv, allow, " lb") if not grip_over else "") + "."
                     + (" Make up a pulling eye." if grip_over else ""))
        short.append(f"Tension {t_s} lb, over {a_s} lb" + (", make up an eye" if grip_over else ""))
    marg = []      # (words for the verdict, words for the picture, values, limit, unit)
    if t_need not in ("pass", "fail", "hold"):
        marg.append(("Tension", f"Tension {t_s} lb", tv, allow, " lb", f" allowed"))

    # sidewall at each bend
    rec_rows = R["rows"] if rec == "b" else list(reversed(R["rows"]))
    sw_state, sw_fail, sw_reel_over = {}, [], []   # sw_reel_over: over at reel drag, lighter case lost tension
    for s, ti, to, sw, _ in rec_rows:
        if sw is None:
            continue
        k = s["k"]
        sv = {c: dict(at[c]["sws"])[k] for c in at}
        n = need_of({c: None if k in case["open_bends"] else sv[c] <= sw_lim + 1e-9 for c, case in at.items()})
        if n == "hold":
            sw_state[k] = "hold"
            detail = "Continuous tension through this bend is unresolved. Diagnostic figures only."
            over = k not in R["open_bends"] and sw > sw_lim + 1e-9
            if k not in R["open_bends"]:
                detail = f"At reel drag {_lb0(sw)} lb/ft exceeds {_lb0(sw_lim)} lb/ft. The lighter case lost tension."
                need_in = _radius_to_pass(s, ti, W, mu_eff, share, sw_lim)
                if need_in is not None:
                    detail += f" {article(str(need_in), cap=True)} in radius would bring this bend under the limit at reel drag only."
            if over:
                # The reel-drag figure stayed continuous through this bend and is over: a failure, not a hold.
                sw_state[k] = "fail"
                detail += " Feeding by hand cannot be counted on here."
                sw_reel_over.append((k, sw))
            r.check(f"Bend {k} sidewall, puller at {R['puller']}", False, detail, state="" if over else "hold")
            continue
        sw_state[k] = "pass" if n == "pass" else "fail" if n == "fail" else "marginal"
        s_s, l_s = _pair(sw, sw_lim)
        if n == "pass":
            detail = "Under the limit."
        else:
            need_in = _radius_to_pass(s, ti, W, mu_eff, share, sw_lim)
            fix = (f"{article(str(need_in), cap=True)} in radius there would bring it under." if need_in is not None else
                   f"Even {article(fmt(RADIUS_MAX_IN))} in radius would not bring it under. Add a pull point before this "
                   "bend or change the route.")
            if n == "fail":
                detail = "Over" + still(sv, sw_lim, " lb/ft") + ". " + fix
                sw_fail.append((k, sw, sv))
            else:
                detail = (f"MARGINAL: {figures(n, sv, sw_lim, ' lb/ft')}, against {l_s}. "
                          f"{remedy['beyond_sw' if n == 'beyond' else n]}"
                          + (f" {article(str(need_in), cap=True)} in radius clears this bend alone at reel drag." if need_in is not None else ""))
                marg.append((f"Sidewall at bend {k}", f"Sidewall {s_s} lb/ft at bend {k}", sv, sw_lim, " lb/ft", ""))
        r.check(f"Bend {k} sidewall, puller at {R['puller']}: {s_s} lb/ft against {l_s} lb/ft", n != "fail", detail)
    if sw_fail:
        worst_k, worst_v, worst_sv = max(sw_fail, key=lambda kv: kv[1])
        ks = sorted(k for k, _, _ in sw_fail)
        w_s, l_s = _pair(worst_v, sw_lim)
        if len(ks) == 1:
            fails.insert(0, f"Sidewall {w_s} lb/ft at bend {worst_k} with the puller at {R['puller']}, over {l_s} "
                            f"lb/ft{still(worst_sv, sw_lim, ' lb/ft')}.")
            short.insert(0, f"Sidewall {w_s} lb/ft at bend {worst_k}, over {l_s}")
        else:
            where = "bends " + ", ".join(str(k) for k in ks[:-1]) + f" and {ks[-1]}"
            fails.insert(0, f"Sidewall over {l_s} lb/ft at {where} with the puller at {R['puller']}, worst "
                            f"{w_s} lb/ft at bend {worst_k}{still(worst_sv, sw_lim, ' lb/ft')}.")
            short.insert(0, f"Sidewall over {l_s} lb/ft at {len(ks)} bends, worst {w_s} at bend {worst_k}")

    if sw_reel_over:
        worst_k, worst_v = max(sw_reel_over, key=lambda kv: kv[1])
        w_s, l_s = _pair(worst_v, sw_lim)
        if len(sw_reel_over) == 1:
            fails.insert(0, f"Sidewall {w_s} lb/ft at bend {worst_k} at reel drag with the puller at {R['puller']}, "
                            f"over {l_s} lb/ft.")
        else:
            fails.insert(0, f"Sidewall over {l_s} lb/ft at {len(sw_reel_over)} bends at reel drag with the puller at "
                            f"{R['puller']}, worst {w_s} lb/ft at bend {worst_k}.")
        short.insert(0, f"Sidewall {w_s} lb/ft at bend {worst_k} at reel drag, over {l_s}")

    # what the whole pull needs, from the two mixed cases
    h1_note = h1_pic = ""
    # what the MARGINAL checks need, together: the whole pull's need, or theirs alone when another check fails
    m_need = p_need
    if marg and p_need == "fail":
        m_need = need_of({c: None if case["held"] else all(v[c] <= lim + 1e-9 for _, _, v, lim, _, _ in marg)
                          for c, case in at.items()})
    if marg and not held and m_need in remedy_short:
        items = [f"{w}: {figures(m_need, v, lim, u)}, against {_pair(v[HH], lim)[1]}{u.replace(' lb/ft', '')}{x}"
                 for w, _, v, lim, u, x in marg]
        sw_in = any(w.startswith("Sidewall") for w, _, _, _, _, _ in marg)
        h1_note = ". ".join(items) + ". " + remedy["beyond_sw" if m_need == "beyond" and sw_in else m_need]
        more = f" (+{len(marg) - 1} more)" if len(marg) > 1 else ""
        h1_pic = f"{marg[0][1]} at reel drag{more}: {remedy_short[m_need]}"

    fill_key = "1 conductor" if n_total == 1 else ("2 conductors" if n_total == 2 else "over 2 conductors")
    fill_pct = float(tables.TABLES["conduit_fill_limit"]["values"][fill_key])
    # the pack's one fill computation (tables.fill_check): printed areas, Table 4's permitted area, Note 7
    fc = tables.fill_check(kind, ts, fill_pct, [(g_area(g), g["count"]) for g in groups],
                           len({(g["size"], g["d"], g_area(g)) for g in groups}) == 1)
    fill_allowed, fill_ok = fc["allowed"], fc["ok"]
    fa_s, fl_s = _pair(cable_area, fill_allowed, 2, trim=False)
    r.use_table("conduit_area_printed_in2")
    r.step("Fill: cable area against the pipe", f"sum of each conductor's printed area x count (Chapter 9 Table 5, "
           f"Table 8 for bare; pi/4 x OD^2 for a cable off its sheet); allowed = the {fmt(fill_pct)} percent area "
           f"Chapter 9 Table 4 prints for this pipe ({fill_key}, believed to match Chapter 9 Table 1)",
           " + ".join(f"{g_area(g):.4f} x {g['count']}" for g in groups) + f"; {ts} {kind} at {fmt(fill_pct)}% = "
           f"{fill_allowed:.3f}", f"{fa_s} sq in against {fl_s} sq in")
    # Chapter 9, Note 7: every conductor the same size, the count that fits is rounded up at 0.8 or more
    note7 = ""
    if fc["note7"]:
        one, cap, permitted = fc["note7"]
        r.step("Fill: how many fit, every conductor the same size", "allowed area / one conductor's area; Chapter 9 "
               "Note 7 rounds 0.8 or more up to the next whole conductor (believed to match; check your book)",
               f"{fill_allowed:.4f} / {one:.4f} = {cap:.2f}", f"{permitted} permitted")
        if fill_ok:
            note7 = (f" {n_total} are permitted: {cap:.2f} fit, and Chapter 9 Note 7 rounds 0.8 or more up when every "
                     "conductor is the same size.")
    r.check(f"Fill {fa_s} sq in against {fl_s} sq in allowed", fill_ok,
            ("Over the area, and within the limit by Note 7." + note7 + " Run conduit-fill for the full fill check.")
            if note7 else
            "Under the fill limit. Run conduit-fill for the full fill check." if fill_ok else
            "Over the fill limit. This pipe is too full for these wires. Run conduit-fill and size the pipe up.")
    if not fill_ok:
        fails.append(f"Fill {fa_s} sq in, over the {fl_s} sq in allowed. Run conduit-fill.")
        short.append(f"Fill {fa_s} sq in, over {fl_s}")

    def larger_pipe(clears):
        """The smallest larger trade size of the same pipe where clears(inside diameter) holds: (size, ID) or None."""
        sizes = list(id_rows)
        for ts2 in sizes[sizes.index(ts) + 1:]:
            D2 = tables.lookup("conduit_id_in", ts2, kind)
            if D2 is not None and clears(float(D2)):
                return ts2, float(D2)
        return None

    not_worked = ""
    if arr == "three":
        cl = tables.TABLES["pull_clearance_minimum_in"]["values"]
        cl_frac = float(cl["fraction of the conduit inside diameter, MARGINAL under"])
        cl_big = float(cl["large cable, MARGINAL under, in"])
        r.use_table("pull_clearance_minimum_in")
        big_size = big_cm >= tables.cmil(str(cl["large cable, at least"])) - 1e-6
        why_big = "1/0 and larger" if big_size else ""

        def clearance(D_):
            x_ = d / (D_ - d)
            return D_ / 2 - 1.366 * d + (D_ - d) / 2 * math.sqrt(max(0.0, 1 - x_ * x_))
        clear = clearance(D)
        r.step("Clearance over the top cable, three alike, on the largest diameter",
               "D / 2 - 1.366 x d + ((D - d) / 2) x sqrt(1 - (d / (D - d))^2)",
               f"{D:.3f} / 2 - 1.366 x {d:.3f} + ({D - d:.3f} / 2) x sqrt(1 - {x:.4f}^2)", f"{clear:.3f} in")
        def line_for(D_):
            return max(cl_frac * D_, cl_big if big_size else 0.0)
        line = line_for(D)
        c_s, ln_s = _pair(clear, line, 3, trim=False)[0], fmt(line, 3)
        if clear < line - 1e-9:
            up_ = larger_pipe(lambda D2: clearance(D2) >= line_for(D2) - 1e-9)
            fix = (f"{up_[0]} in {pipe_names[kind]} gives {clearance(up_[1]):.3f} in, over its "
                   f"{fmt(line_for(up_[1]), 3)} in line."
                   if up_ else f"No larger {pipe_names[kind]} in the table clears it.")
            r.check(f"Clearance {c_s} in over the top cable", True,
                    f"MARGINAL: under {ln_s} in" + (f" for {why_big}" if why_big else ", 10 percent of the pipe's inside "
                    "diameter") + ". The top cable can "
                    f"ride the pipe wall and the pull can bind. {fix}")
            notes.append(f"Clearance {c_s} in over the top cable, under {ln_s} in. {fix}")
            pic_notes.append(f"Clearance {c_s} in, under {ln_s} in" + (f": {up_[0]} in clears it" if up_ else ""))
        else:
            r.check(f"Clearance {c_s} in over the top cable", True,
                    f"Over {ln_s} in" + (f" for {why_big}." if why_big else ", 10 percent of the pipe's inside "
                    "diameter."))
        oval, jlo, jhi = (float(_LIM["jam ratio oval factor"]), float(_LIM["jam window low"]),
                          float(_LIM["jam window high"]))
        plain, jam, jam_risk = tables.jam_ratios(D, d)
        r.step("Jam ratio, three alike, on the largest diameter",
               f"{oval} x pipe ID / cable OD ({oval} allows for the pipe going oval in a bend)",
               f"{oval} x {D:.3f} / {d:.3f}", f"{jam:.2f}")
        r.step("Jam ratio, plain", "pipe ID / cable OD, the ratio of the Chapter 9 Table 1 note (believed to match; "
               "check your book). A doubt when either figure is in the window", f"{D:.3f} / {d:.3f}", f"{plain:.2f}")
        near = jlo if abs(jam - jlo) <= abs(jam - jhi) else jhi
        j_s = _pair(jam, near, 2, trim=False)[0]
        p_s = _pair(plain, jlo if abs(plain - jlo) <= abs(plain - jhi) else jhi, 2, trim=False)[0]
        if jam_risk:
            up_ = larger_pipe(lambda D2: D2 / d > jhi + 1e-9)
            fix = (f"{up_[0]} in {pipe_names[kind]} puts the ratio at {oval * up_[1] / d:.2f}, clear of the window."
                   if up_ else f"No larger {pipe_names[kind]} in the table clears it.")
            r.check(f"Jam ratio {j_s}, {p_s} plain, against the {jlo} to {jhi} jam window", True,
                    "MARGINAL: inside the jam window. Three loose singles can line up side by side in a bend and "
                    f"wedge in this range. Factory triplex is twisted together and cannot line up this way. {fix}")
            notes.insert(0, f"Jam ratio {j_s} ({p_s} plain), inside the {jlo} to {jhi} window: loose singles can "
                            f"jam. Factory triplex cannot line up this way. {fix}")
            pic_notes.insert(0, f"Jam ratio {j_s} ({p_s} plain), inside the {jlo} to {jhi} window"
                             + (f": {up_[0]} in clears it" if up_ else ""))
        else:
            r.check(f"Jam ratio {j_s}, {p_s} plain, against the {jlo} to {jhi} jam window", True,
                    "Clear of the jam window both ways.")
    else:
        not_worked = "Clearance and jam are three-cable checks and were not worked here."
        r.step("Clearance and jam", "three-cable checks", "", f"not worked: {words[arr]}")
    if h1_note:
        notes.insert(0, h1_note)
        pic_notes.insert(0, h1_pic)

    bend_items = [s for s in segs if s["kind"] in ("bend", "gentle")]
    bend_max = float(_LIM["bend total between pull points deg"])
    if bend_items:
        total_b = sum(s["angle"] for s in bend_items)
        tb_s, bm_s = _pair(total_b, bend_max, 1)
        r.step("Total of the bends between the pull points", "every bend angle added up, flat and vertical"
               + (", and each slope change worked as a bend" if any(s["kind"] == "gentle" for s in bend_items)
                  else ""), " + ".join(fmt(s["angle"], 2) for s in bend_items), f"{fmt(total_b, 2)} deg")
        b_ok = total_b <= bend_max + 1e-9
        r.check(f"Bends total {tb_s} deg against {bm_s} deg between pull points", b_ok,
                (f"At or under {fmt(bend_max)} (believed to match the 360 degree limit in the raceway articles; check "
                 "your book)." if b_ok else
                 f"Over by {never_zero(total_b - bend_max, fmt(total_b - bend_max, 1))} deg (believed to match the 360 degree limit in the raceway "
                 "articles; check your book). Add a pull point, so no stretch between pull points has more than "
                 f"{fmt(bend_max)} degrees, and run each stretch on its own."))
        if not b_ok:
            fails.append(f"Bends total {tb_s} deg, over {bm_s}. Add a pull point.")
            short.append(f"Bends total {tb_s} deg, add a pull point")

    # ---- the City of Chicago: no more than nine current-carrying wires in a raceway other than a nipple
    # (310.15(B)(3)(a) as amended by 14E-3-310). This calculator has no nipples: every run is a raceway.
    ch_most = int(tables.TABLES["chicago_bundling"]["values"]["most in a raceway other than a nipple"])
    if chicago.on() and n_total > ch_most:
        r.use_table("chicago_bundling")
        ch_name = "No more than nine current-carrying wires in a raceway in Chicago"
        ch_rule = (f"Chicago allows no more than {ch_most} current-carrying wires in a raceway other than a nipple "
                   "(310.15(B)(3)(a) as amended by Chicago 14E-3-310)")
        r.step("Current-carrying wires in the pipe, City of Chicago", f"no more than {ch_most} in a raceway other "
               "than a nipple (Chicago 14E-3-310, 310.15(B)(3)(a) as amended)",
               f"{n_total} wires in the pipe, current_carrying " + ("not given" if ch_cc is None else str(ch_cc)),
               "not known" if ch_cc is None else f"{ch_cc} carry current")
        if ch_cc is None:
            ask = (f"How many of these {n_total} wires carry current? Do not count the grounds, or a neutral that "
                   "carries only the unbalance of the other wires.")
            r.check(ch_name, True, f"MARGINAL: {ask} {ch_rule}. Give the count as current_carrying and run it again.")
            notes.append(f"{ask} {ch_rule}. Give the count as current_carrying and run it again.")
            pic_notes.append(f"How many of the {n_total} wires carry current? Chicago allows {ch_most}")
        elif ch_cc > ch_most:
            r.check(ch_name, False, f"{ch_cc} current-carrying wires in this pipe. {ch_rule}. Split them into more "
                    "pipes.")
            fails.append(f"{ch_cc} current-carrying wires in one pipe, and {ch_rule}. Split them into more pipes.")
            short.append(f"{ch_cc} current-carrying wires, Chicago allows {ch_most}: split the pipe")
        else:
            r.check(ch_name, True, f"{ch_cc} of the {n_total} wires carry current, {ch_most} or fewer. Good.")

    # A mechanical comparison alone cannot establish a direction for a failed route.
    selection = ("HOLD. No direction recommended." if held else "Neither end makes it." if p_need == "fail"
                 else "No direction recommended. The route failed a check." if fails
                 else f"put the puller at {R['puller']} and feed from {R['feed']}, {why}")
    r.step("Which end to pull from", "compare tension and every bend together at each feed and friction. "
           "Prefer a pass, then a conditional result. Break ties by peak tension.",
           f"puller at {R['puller']}: highest {_lb(R['tmax'])} lb; puller at {O['puller']}: highest "
           f"{_lb(O['tmax'])} lb", selection)

    # ---- the other way, at the heavy end, shown and never counted against the verdict
    rec_fails = p_need == "fail"
    other_why = []
    if O["held"] or O["grade"] == "hold":
        other_why.append("the calculation lost tension" + ("" if O["held"] else " in the lighter case"))
    if not O["t_ok"]:
        ot_s, oa_s = _pair(O["tmax"], allow)
        other_why.append(f"its tension reaches {ot_s} lb against {oa_s} lb allowed")
    if O["sw_fails"]:
        k, v = max(O["sw_fails"], key=lambda kv: kv[1])
        ov_s, ol_s = _pair(v, sw_lim)
        other_why.append(f"its sidewall at bend {k} is {ov_s} lb/ft against {ol_s}")
    if not other_why:
        other_line = ""
    elif O["held"] or O["grade"] == "hold":
        other_line = f"Hold the direction toward {O['puller']} because " + " and ".join(other_why) + "."
    elif fails and not rec_fails:
        other_line = f"Mechanical comparison at {O['puller']}, " + " and ".join(other_why) + "."
    elif p_need == "pass":
        other_line = f"Do not pull from {O['puller']}: " + " and ".join(other_why) + "."
    elif rec_fails:
        other_line = f"Neither end makes it. With the puller at {O['puller']}, " + " and ".join(other_why) + "."
    else:
        other_line = (f"Pulling from {O['puller']} does not clear it: at reel drag " + " and ".join(other_why)
                      + ".")
    r.step(f"The other way, puller at {O['puller']} (shown, not counted in the verdict)",
           "the same checks on tension and sidewall, at reel drag" + ("" if fr_given else f" and {mu:g}"),
           f"highest {_lb(O['tmax'])} lb against {_lb0(allow)}; "
           + (f"worst sidewall {fmt(O['swmax'], 0)} lb/ft" if O["sws"] else "no bends"),
           ("HOLD. " if O["held"] or O["grade"] == "hold" else "fails: ") + "; ".join(other_why)
           if other_why else "passes tension and sidewall")

    # ---- the answer, leading with any failure
    passes = "Every check that applies passes" if not_worked else "Every check passes"
    if held:
        r.check("Continuous pull", False, why, state="hold")
    if fails:
        verdict = "FAIL: " + " ".join(fails) + "".join(f" MARGINAL: {n}" for n in notes)
        if held:
            verdict += " HOLD. " + why
    elif held:
        verdict = "HOLD. No direction recommended. " + why + "".join(f" MARGINAL: {n}" for n in notes)
    elif notes:
        verdict = (" ".join(f"MARGINAL: {n}" for n in notes)
                   + f" {passes.replace('Every check', 'Every other check')} with the puller at {R['puller']}."
                   + (" " + other_line if other_line else ""))
    else:
        verdict = f"{passes} with the puller at {R['puller']}." + (" " + other_line if other_line else "")
    if not_worked:
        verdict += " " + not_worked
    lsw = lambda s_: f"{fmt(s_['swmax'], 0)} lb/ft worst sidewall" if s_["sws"] else "no bends"
    if fr_given:
        fr_words = (f"at friction {mu:.2f}, the light end, for the {fr_typed:g} given" if fr_typed is not None else
                    f"at friction {mu:.2f}, as given")
        fr_line = (f"{fr_typed:g} supplied, below the light end. Worked at {mu:.2f}. The lower figure can turn a "
                   "FAIL into MARGINAL only." if fr_typed is not None else
                   f"{mu:.2f} as supplied for a lubricated pull")
    else:
        fr_words = f"at friction {mu:.2f}, assumed for a lubricated pull"
        fr_line = (f"not given, so assumed for a lubricated pull: worked at {mu_low:g} and {mu:g}, and a clean pass "
                   f"is earned at {mu:g}; at {mu_low:g}, {_lb0(lr['tend'])} lb at the puller and {lsw(lr)}")
    answer = {
        "verdict": verdict,
        "pull from": selection,
        "tension at the puller": f"{_lb0(R['tend'])} lb (the other way: {_lb0(O['tend'])} lb), {fr_words}",
        "highest tension in the run": f"{_lb0(R['tmax'])} lb" + {
            "end": "",
            "entry": ", where the wire enters the pipe: the feed tension, before the run takes any off",
            "out": f", coming out of {_piece(R['rows'][R['tmax_at']][0])}, before the puller",
            "inside": f", inside {_piece(R['rows'][R['tmax_at']][0])}, before the puller"}[R["tmax_where"]]
        + f" (the other way: {_lb0(O['tmax'])} lb)",
        "allowed": f"{_lb0(allow)} lb {on_att}, {governs}",
        "worst sidewall": (f"{fmt(R['swmax'], 0)} lb/ft against {fmt(sw_lim)} lb/ft (the other way: "
                           f"{fmt(O['swmax'], 0)} lb/ft)" if R["sws"] else "no bends"),
        "friction": fr_line,
        "arrangement": f"{words[arr]}, weight correction {wc:.3f}, sidewall share {share:.3f}",
        "bundle weight": f"{W:.4f} lb/ft; feed tension {_lb(t0)} lb" + ("" if feed_used else " at reel drag"),
    }
    # both feed tensions, when they give different verdicts
    if R["held"]:
        answer["tension at the puller"] = "HOLD. Diagnostic figures only. " + answer["tension at the puller"]
        if R["open_bends"]:
            answer["worst sidewall"] = "HOLD. Diagnostic figures only. " + answer["worst sidewall"]
    if at[HF]["held"] or at[LF]["held"]:
        answer["fed by hand"] = (f"HOLD. At {_lb(t_hand)} lb feed tension the calculation lost tension in at "
                                 "least one friction case. Later values in that case are diagnostic only.")
    elif hand_in_play and not held and (at[HF]["ok"] != R["ok"] or at[LF]["ok"] != at[LH]["ok"]):
        answer["fed by hand"] = (f"feed tension {_lb(t_hand)} lb against {_lb(t0)} lb at reel drag: highest "
                                 f"{_lb0(at[HF]['tmax'])} lb, {lsw(at[HF])} at {mu:g}"
                                 + (f"; {_lb0(at[LF]['tmax'])} lb, {lsw(at[LF])} at {mu_low:g}" if lube_in_play
                                    else ""))
    if other_line and (fails or notes or held):
        answer["the other way"] = other_line
    if low is not None:
        answer[f"at friction {mu_low:g}"] = (f"{_lb0(lr['tend'])} lb at the puller (the other way: "
                                             f"{_lb0(lo_['tend'])} lb), "
                                             + (f"worst sidewall {fmt(lr['swmax'], 0)} lb/ft" if lr["sws"] else
                                                "no bends")
                                             + f". A check that passes only here is MARGINAL, never a pass")
    if not_worked:
        answer["not worked"] = not_worked
    # ---- the City of Chicago: PVC is limited to the uses 352.10 lists as Chicago amends it. The calculator cannot see
    # where the run goes, so it is a warning and an answer line, and the verdict does not change.
    if chicago.on():
        ck, cst, ctext = chicago.method(f"{pipe_names[kind]} {need(inputs, 'conduit_type', str)}")
        # Every pipe this calculator takes is allowed or limited in Chicago: ENT, LFNC, and RTRC are not in its
        # tables and are refused before any math, on a Chicago run or off it.
        if cst == "limited":
            r.use_table("chicago_wiring_methods")
            line = f"{pipe_names[kind]} in the City of Chicago is {ctext} (Chicago 14E-3-352)"
            answer["in Chicago"] = line + ". Make sure this run is one of those uses."
            r.warn(f"Chicago: {line}. The calculator cannot see where the run goes. Make sure it is one of those uses, "
                   "or pull it in EMT, IMC, or rigid.")
    r.answer = answer

    # ---- warnings
    r.warn("Confirm tension per circular mil and sidewall limits in the cable maker's pulling guide. "
           "Confirm friction for the actual jacket and raceway with the lubricant maker. "
           "Use the maker's pulling program and check the attachment and pulling equipment ratings.")
    r.warn("These figures are for a lubricated pull. A dry pull runs higher, and this calculator does not do one.")
    r.warn("The rope, the swivel, and the puller each have their own rating. The lowest one in the chain governs. If "
           "one is under the allowed tension here, give it as puller_limit_lb and rerun.")
    r.warn("This covers one pull of 600 V building wire through one conduit run. It does not do medium-voltage "
           "cable or multiconductor cable. An LB or a pull box in the run is a pull point: the pull ends there, and "
           "each side is its own pull.")
    r.warn("Not counted here: a sheave at the feed, the cable's stiffness in cold weather, and the length of pipe "
           "inside each bend. Each one adds to the tension.")
    if grip_over:
        r.warn(eye_words.strip())
    if rec_fails and other_why and not held and O["grade"] == "fail":
        worst = []
        if t_need == "fail":
            worst.append(f"{_lb0(R['tmax'])} lb against {_lb0(allow)} lb")
        if sw_fail:
            worst.append(f"{fmt(max(v for _, v, _ in sw_fail), 0)} lb/ft of sidewall against {fmt(sw_lim)}")
        r.warn(f"Neither end makes it. The lower peak direction reaches {' and '.join(worst)}. "
               "Rerun any proposed change to the route or friction.")
    if other_line:
        r.warn(other_line + " The bends multiply whatever tension is already on the cable, so where they sit in "
               "the pull decides it.")
    r.warn(("The feed tension given was worked as the reel drag" if feed_used else
            "No feed tension over the reel drag was given, so the reel drag was figured") + ", and the pull was "
           f"worked two ways: the puller dragging the reels, {_lb(t0)} lb, and a helper feeding the wire into the pipe "
           f"by hand, {_lb(t_hand)} lb. A clean pass is earned at reel drag. A check that passes only fed by hand is "
           "MARGINAL.")
    if low is not None:
        r.warn(f"No friction was given, so it was assumed for a lubricated pull: worked at {mu_low:g} and at {mu:g}. "
               f"A clean pass is earned at {mu:g}, and a check that passes only at {mu_low:g} is MARGINAL. At "
               f"{mu_low:g}: {_lb0(lr['tend'])} lb with the puller at {R['puller']}, {_lb0(lo_['tend'])} lb the "
               "other way. Get the lube maker's figure and rerun.")
        if (lr["tmax"], lr["tend"]) > (lo_["tmax"], lo_["tend"]) and B["ok"] == A["ok"]:
            r.warn(f"At friction {mu_low:g} the other end has the lower tension. Which end is easier depends on "
                   "the lube. Get the number.")
    else:
        r.warn(f"Friction of {mu:.2f} has to hold the whole way. A dry stretch runs far higher.")
    if arr in ("four", "five"):
        r.warn("The bundle weight correction includes a Fieldcraft estimate. Sidewall uses at least the published "
               "weight correction divided by two for four or more cables. Check the actual arrangement and limits "
               "in the cable maker's program.")
    if arr == "bundle":
        r.warn("This is a bundle: not one cable, and not three, four, or five or more alike with only riders. The "
               "weight correction is at least 1.4 and the sidewall share starts at the whole tension on one cable. "
               "For four or more conductors the share is at least half the weight correction. Check mixed "
               "bundles with the cable maker's program.")
    if arr == "three":
        r.warn("Three alike: how they lie is not asked, so the weight correction and the sidewall share are each the "
               "larger of the cradled and the triangular figures, on the largest diameter."
               + (" With riders in the pipe the weight correction is raised 10 percent." if riders else ""))
    if not_worked:
        r.warn(not_worked + " They are published for three cables.")
    if any(s["kind"] == "gentle" for s in segs):
        r.warn("A slope change with no vertical bend was worked as a gentle bend: it multiplies the tension like a "
               "bend of that angle, with no sidewall check. If there is a real elbow or sweep there, give it as a "
               "vertical bend with its radius and rerun.")
    if any(s["kind"] == "bend" and not s["r_given"] for s in segs):
        r.warn(f"A bend with no radius was worked at the tightest standard bend for {ts} in pipe. A bigger sweep "
               "lowers the sidewall. Give the radius if you know it.")
    if any(s["kind"] == "bend" and s["snapped"] is not None for s in segs):
        r.warn(f"A radius a little under the tightest standard bend for {ts} in pipe was read as that bend, said "
               "short. If it is something else, like a conduit body, the pull ends there.")
    if any(s["kind"] == "bend" and s["vertical"] for s in segs):
        r.warn("Vertical bends are walked by their force balance: the cable's weight helps or fights the pull and "
               "presses on the wall or lifts off it. Where the cable stays on one wall this matches the cable makers' "
               "closed formula for vertical bends.")
    if any(s["kind"] == "bend" and not s["vertical"] for s in segs):
        r.warn("Flat bends use the full horizontal-bend equation, which carries the cable's own weight in the bend. It "
               "is never under T in x e^(friction x angle).")
    for key, cases in scenarios.items():
        if any(case["held"] for case in cases.values()):
            affected = "reel drag" if cases[HH]["held"] else "a lighter case"
            r.warn(f"Toward {dirs[key]['puller']}, {affected} lost tension. Calculations from that point are "
                   "diagnostic only. Confirm continuous tension before using that scenario.")
    r.warn("Cable weight is computed: the metal plus the insulation's volume times one insulation density. It runs "
           "above catalog weight, a few percent for copper THHN and up to about 20 percent for aluminum XHHW-2, the "
           "heavy side.")
    r.warn("The fill check here is a quick one on the cable diameters. Run conduit-fill on this pipe for the full "
           "fill check.")
    r.warn("Watch the feed end. Cable fed off a reel at a bad angle can see more tension at the feed than the math "
           "says. Line the reel up with the pipe and use a feed sheave.")

    pic_fr = (f"friction {mu:.2f} for {fr_typed:g} given" if fr_typed is not None else
              f"friction {mu:.2f} supplied" if fr_given else
              f"friction {mu:.2f} assumed for a lubricated pull")
    fr_pic = (f"Friction {fr_typed:g} given, worked at the light end {mu:.2f}." if fr_typed is not None else
              f"Friction {mu:.2f} as supplied for a lubricated pull." if fr_given else
              f"Friction not given: assumed for a lubricated pull, checked at {mu:g}. At {mu_low:g}: "
              f"{_lb0(lr['tend'])} lb, " + (f"worst sidewall {fmt(lr['swmax'], 0)} lb/ft." if lr["sws"] else
                                           "no bends."))
    r.figure_svg = _figure(segs, dirs, rec, allow, sw_lim, groups, pipe, attach, pic_fr, short, pic_notes, other_why,
                           end_a, end_b, fr_pic, not_worked, sw_state, p_need == "pass")
    return r


# ---------------------------------------------------------------- the picture
XL, XR = 130.0, 860.0            # the run and the plot, left and right
VERDICT_Y = 98
LINE_YS = (128, 146, 164)        # the lines under the banner
ROUTE_Y = 200
STRAIGHT_LABEL_Y = ROUTE_Y - 10
BEND_ROWS = (ROUTE_Y + 22, ROUTE_Y + 46)
LEGEND_Y = 272
PLOT_T, PLOT_B = 292.0, 418.0
ENDS_Y = 448
SW_ROWS = (476, 504)
GAP = 12.0                       # least room between two pieces of text


def _w(s, size) -> float:
    """Width of a line of text, the way svg.tag estimates it."""
    return len(str(s)) * size * 0.56


def _short(s, n) -> str:
    s = str(s)
    return s if len(s) <= n else s[:n - 3] + "..."


def _rows(items, rows, width_of):
    """Put each (x center, label) in the first row where it keeps GAP from the rest. Returns [(x, row, label)]."""
    placed = {k: [] for k in range(len(rows))}
    out = []
    for xc, labels in items:
        for lab in labels:
            w = width_of(lab)
            lo, hi = xc - w / 2, xc + w / 2
            spot = next((k for k in range(len(rows))
                         if lo >= XL - 100 and hi <= XR + 12 and
                         all(hi + GAP <= a or lo >= b + GAP for a, b in placed[k])), None)
            if spot is not None:
                placed[spot].append((lo, hi))
                out.append((xc, spot, lab))
                break
    return out


LABEL_SIZE = 12.0


def _label_x(label, is_tag, right):
    """Left and right of a puller label: a tag with its padding, or plain text."""
    w = _w(label, LABEL_SIZE) + (16 if is_tag else 0)
    x = XR - 8 if right else XL + 8
    return (x - w, x) if right else (x, x + w)


def _label_box_y(y, is_tag):
    """Top and bottom of a puller label at baseline y."""
    return (y - LABEL_SIZE - 2, y + 10) if is_tag else (y - LABEL_SIZE * 0.8, y + LABEL_SIZE * 0.25)


def _y_range(poly, x0, x1):
    """Lowest and highest y a polyline reaches between x0 and x1, or None if it never gets there."""
    ys = []
    for (ax, ay), (bx, by) in zip(poly, poly[1:]):
        lo, hi = min(ax, bx), max(ax, bx)
        if hi < x0 or lo > x1:
            continue
        if bx == ax:
            ys += [ay, by]
            continue
        for xx in (max(lo, x0), min(hi, x1)):
            ys.append(ay + (by - ay) * (xx - ax) / (bx - ax))
    return (min(ys), max(ys)) if ys else None


def _label_y(label, is_tag, right, own, others, placed, y_end):
    """Baseline for a puller label inside the chart, clear of its own line by the text height, clear of the other
    lines, and clear of labels already placed. The spot nearest its own end point wins. When no spot is clear, the
    one farthest from its own line is used on a paper backing. Returns (y, needs a backing)."""
    x0, x1 = _label_x(label, is_tag, right)
    own_r = _y_range(own, x0 - 4, x1 + 4)
    other_r = [rg for rg in (_y_range(o, x0 - 4, x1 + 4) for o in others) if rg]
    best, fallback = None, None
    y = PLOT_T
    while y <= PLOT_B + 20:
        top, bot = _label_box_y(y, is_tag)
        if top >= PLOT_T + 2 and bot <= PLOT_B - 2:
            gap_own = 1e9 if own_r is None else max(own_r[0] - bot, top - own_r[1])
            clear_others = all(lo > bot + 3 or hi < top - 3 for lo, hi in other_r)
            clear_labels = all(x1 + 4 <= a or x0 >= b + 4 or bot + 4 <= t or top >= u + 4 for a, t, b, u in placed)
            if gap_own >= LABEL_SIZE and clear_others and clear_labels:
                if best is None or abs(y - y_end) < abs(best - y_end):
                    best = y
            if clear_labels and (fallback is None or gap_own > fallback[1]):
                fallback = (y, gap_own)
        y += 1.0
    if best is not None:
        return best, False
    return (fallback[0] if fallback else PLOT_T + 16), True


def _seg_box_gap(a, b, box):
    """Least distance from segment a-b to the box (x0, y0, x1, y1). Zero when they touch or cross."""
    x0, y0, x1, y1 = box

    def inside(p):
        return x0 <= p[0] <= x1 and y0 <= p[1] <= y1

    if inside(a) or inside(b):
        return 0.0

    def cross(p, q, r_, s_):
        def orient(u, v, w):
            return (v[0] - u[0]) * (w[1] - u[1]) - (v[1] - u[1]) * (w[0] - u[0])
        d1, d2, d3, d4 = orient(r_, s_, p), orient(r_, s_, q), orient(p, q, r_), orient(p, q, s_)
        return (d1 > 0) != (d2 > 0) and (d3 > 0) != (d4 > 0)

    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    if any(cross(a, b, corners[i], corners[(i + 1) % 4]) for i in range(4)):
        return 0.0

    def pt_seg(p, u, v):
        dx, dy = v[0] - u[0], v[1] - u[1]
        t = 0.0 if dx == dy == 0 else max(0.0, min(1.0, ((p[0] - u[0]) * dx + (p[1] - u[1]) * dy) / (dx * dx + dy * dy)))
        return math.hypot(p[0] - u[0] - t * dx, p[1] - u[1] - t * dy)

    def pt_box(p):
        return math.hypot(max(x0 - p[0], 0.0, p[0] - x1), max(y0 - p[1], 0.0, p[1] - y1))

    return min([pt_box(a), pt_box(b)] + [pt_seg(c_, a, b) for c_ in corners])


def _line_box_gap(poly, box):
    return min((_seg_box_gap(a, b, box) for a, b in zip(poly, poly[1:])), default=1e9)


LABEL_REACH = 30.0     # a label sits within this of its own line's end point
LABEL_CLEAR_OTHER = 6.0  # and no nearer than this to the other line


def _place_label(label, is_tag, right, end_pt, own, others, placed):
    """Where a puller label goes: beside its own line's end, inboard of it, above or below, within LABEL_REACH of
    the end point, clear of its own line by the text height, clear of the other lines, clear of labels already
    placed, and inside the chart. The spot nearest the end point wins. Returns (x anchor, baseline y, backed)."""
    w = _w(label, LABEL_SIZE) + (16 if is_tag else 0)
    ex, ey = end_pt
    best, fallback = None, None
    for shift in (8.0, 16.0, 24.0):
        xa = ex - shift if right else ex + shift
        x0, x1 = (xa - w, xa) if right else (xa, xa + w)
        y = PLOT_T
        while y <= PLOT_B + 20:
            top, bot = _label_box_y(y, is_tag)
            box = (x0, top, x1, bot)
            y += 1.0
            if top < PLOT_T + 2 or bot > PLOT_B - 2:
                continue
            if not all(x1 + 4 <= a or x0 >= b + 4 or bot + 4 <= t or top >= u + 4 for a, t, b, u in placed):
                continue
            reach = math.hypot(max(x0 - ex, 0.0, ex - x1), max(top - ey, 0.0, ey - bot))
            gap_own = _line_box_gap(own, box)
            clear_others = all(_line_box_gap(o, box) >= need for o, need in others)
            score = (reach, abs((top + bot) / 2 - ey))
            if reach <= LABEL_REACH and gap_own >= LABEL_SIZE and clear_others:
                if best is None or score < best[0]:
                    best = (score, xa, y - 1.0)
            if clear_others and gap_own >= LABEL_SIZE:
                if fallback is None or score < fallback[0]:
                    fallback = (score, xa, y - 1.0)
    if best is not None:
        return best[1], best[2], False
    if fallback is not None:
        return fallback[1], fallback[2], False
    xa = ex - 8 if right else ex + 8
    return xa, min(max(ey - 14, PLOT_T + 16), PLOT_B - 8), True


def _figure(segs, dirs, rec, allow, sw_lim, groups, pipe, attach, fr_sub, fails, notes, other_why, end_a, end_b,
            fr_line, not_worked, sw_state, rec_clean) -> str:
    total = sum(s["length"] for s in segs if s["kind"] == "straight")
    metals = {g["material"] for g in groups}
    metal = "copper" if metals == {"cu"} else "aluminum" if metals == {"al"} else "copper and aluminum"
    sub = f"{_desc(groups)} {metal} in {pipe}, {fmt(total)} ft, {fr_sub}"
    c = svg.Canvas(900, 560, "Pulling tension", _short(sub, 108))
    R, O = dirs[rec], dirs["a" if rec == "b" else "b"]
    held = R["held"] or R["grade"] == "hold"

    # verdict: a failure leads; a marginal never reads as a pass
    on = {"grip": "on a grip", "hand": "by hand", "eye": "on an eye"}[attach]
    if fails:
        head = ". ".join(fails)
        k = len(fails)
        while len(head) > 96 and k > 1:
            k -= 1
            head = ". ".join(fails[:k]) + f" (+{len(fails) - k} more)"
        c.verdict(28, VERDICT_Y, False, _short(head, 96))
    elif held:
        c.tag(28, VERDICT_Y, "HOLD  Positive tension lost. No direction recommended.",
              svg.ACCENT_TINT, svg.COPPER, svg.INK, 14, anchor="start")
    elif notes:
        more = f" (+{len(notes) - 1} more)" if len(notes) > 1 else ""
        c.tag(28, VERDICT_Y, _short("MARGINAL  " + notes[0][0].upper() + notes[0][1:], 104 - len(more)) + more,
              svg.ACCENT_TINT, svg.COPPER, svg.INK, 14, anchor="start")
    else:
        lead = "Every check that applies passes" if not_worked else "Every check passes"
        c.verdict(28, VERDICT_Y, True, _short(f"{lead} with the puller at {R['puller']}.", 96))
    line2 = (f"Puller at {_short(R['puller'], 24)}: {_lb0(R['tend'])} lb. Allowed {_lb0(allow)} lb {on}. "
             f"Other way {_lb0(O['tmax'])} lb" + ("." if not other_why else ", do not pull from there." if rec_clean
                                                  else ", no better."))
    if fails and not held:
        line2 = (f"No direction recommended. Peak at {_short(R['puller'], 20)} {_lb0(R['tmax'])} lb. "
                 f"Peak at {_short(O['puller'], 20)} {_lb0(O['tmax'])} lb.")
    if held:
        context = "Peak before loss" if R["held"] else "Lighter case lost tension. Reel-drag peak"
        line2 = f"HOLD. {context} {_lb0(R['tmax'])} lb. Other way {_lb0(O['tmax'])} lb."
    lines = ([not_worked] if not_worked else []) + [line2, fr_line]
    for ly, txt in zip(LINE_YS, lines):
        c.text(28, ly, _short(txt, 118), 12.5, svg.INK, "start", "600")

    # x layout: a slot for every bend and slope change, the straights share the rest by length
    nb = sum(1 for s in segs if s["kind"] != "straight")
    lengths = [s["length"] for s in segs if s["kind"] == "straight"]
    avail = XR - XL
    bw = min(64.0, avail * 0.6 / nb) if nb else 0.0
    rest = avail - bw * nb
    min_w = min(60.0, rest / len(lengths)) if lengths else 0.0
    small = set()
    while True:
        big_len = sum(L for i, L in enumerate(lengths) if i not in small)
        k = (rest - min_w * len(small)) / big_len if big_len > 0 else 0.0
        new = {i for i, L in enumerate(lengths) if L * k < min_w} | small
        if new == small:
            break
        small = new
    spans, xpos, si = [], XL, 0
    for s in segs:
        if s["kind"] == "straight":
            w = min_w if si in small else lengths[si] * k
            si += 1
        else:
            w = bw
        spans.append((xpos, xpos + w))
        xpos += w

    # the run: a line, with every label above or below it
    c.line(XL, ROUTE_Y, XR, ROUTE_Y, svg.INK, 3)
    for s, (a, b) in zip(segs, spans):
        if s["kind"] == "straight":
            c.line(a, ROUTE_Y - 5, a, ROUTE_Y + 5, svg.INK, 1.5)
            way = "" if abs(s["rise"]) < 1e-9 else (" up" if s["rise"] > 0 else " down")
            for lab in (f"{fmt(s['length'])} ft{way}", f"{fmt(s['length'])} ft", fmt(s["length"])):
                if _w(lab, 12) <= (b - a) - 8:
                    c.text((a + b) / 2, STRAIGHT_LABEL_Y, lab, 12, svg.INK, "middle", "600")
                    break
    c.line(XR, ROUTE_Y - 5, XR, ROUTE_Y + 5, svg.INK, 1.5)
    items = []
    for s, (a, b) in zip(segs, spans):
        xc = (a + b) / 2
        if s["kind"] == "bend":
            c.circle(xc, ROUTE_Y, 6, svg.ACCENT, svg.INK, 1)
            way = "" if not s["vertical"] else (" up" if s["sign"] > 0 else " down")
            items.append((xc, [f"{fmt(s['angle'])}°{way} R{fmt(s['r_in'])}\"", f"{fmt(s['angle'])}°{way}",
                               f"{fmt(s['angle'])}°"]))
        elif s["kind"] == "gentle":
            c.circle(xc, ROUTE_Y, 4, svg.WHITE, svg.INK, 1.5)
            items.append((xc, [f"{fmt(s['angle'], 1)}° slope", f"{fmt(s['angle'], 1)}°"]))
    for xc, row, lab in _rows(items, BEND_ROWS, lambda s_: _w(s_, 11.5)):
        c.text(xc, BEND_ROWS[row], lab, 11.5, svg.INK, "middle", "600")

    # legend, sized to fit
    data_max = max(R["tmax"], O["tmax"], 1.0)
    show_allow = allow <= data_max * 1.25
    n = 26
    while True:
        t1 = f"Puller at {_short(R['puller'], n)}" + (", HOLD" if held else "" if fails else ", the way to pull")
        t2 = f"Puller at {_short(O['puller'], n)}" + (", HOLD" if O["held"] or O["grade"] == "hold" else "")
        t3 = f"Allowed {_lb0(allow)} lb" + ("" if show_allow else ", above this chart")
        width = sum(_w(t, 12) + 32 for t in (t1, t2, t3)) + 2 * 24
        if 28 + width <= 872 or n <= 8:
            break
        n -= 2
    lx = 28.0
    for t, color, sw_, dash in ((t1, svg.ACCENT, 3, ""), (t2, svg.SECONDARY, 2, "6 4"), (t3, svg.INK, 1.5, "8 4")):
        if t is t3 and not show_allow:
            c.text(lx, LEGEND_Y, t, 12, svg.INK, "start", "600")
            lx += _w(t, 12) + 24
            continue
        c.line(lx, LEGEND_Y - 4, lx + 24, LEGEND_Y - 4, color, sw_, dash=dash)
        c.text(lx + 32, LEGEND_Y, t, 12, svg.INK, "start", "600")
        lx += 32 + _w(t, 12) + 24

    # the plot
    # room above the highest line for its label: the highest point sits at least 40 px under the top
    top = max(data_max * (PLOT_B - PLOT_T) / (PLOT_B - PLOT_T - 40), (allow if show_allow else 0.0) * 1.08)
    raw = top / 4.0
    mag = 10 ** math.floor(math.log10(raw)) if raw > 0 else 1
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw)
    ymax = math.ceil(top / step) * step

    def Y(t):
        return PLOT_B - t / ymax * (PLOT_B - PLOT_T)

    v = 0.0
    while v <= ymax + 1e-9:
        c.line(XL, Y(v), XR, Y(v), svg.BORDER, 1)
        c.text(XL - 6, Y(v) + 4, f"{_lb0(v)} lb", 11, svg.INK, "end")
        v += step
    for a, b in spans[:-1]:
        c.line(b, PLOT_T, b, PLOT_B, svg.BORDER, 1, dash="2 4")

    def pts(d_):
        p, order = [], list(zip(segs, spans))
        if d_["key"] == "a":
            order = list(reversed(order))
        for (s, (a, b)), (_, ti, to, _, loss) in zip(order, d_["rows"]):
            p += [(a, Y(ti)), (b, Y(to))] if d_["key"] == "b" else [(b, Y(ti)), (a, Y(to))]
            if loss:
                break
        return p

    o_pts, r_pts = pts(O), pts(R)
    c.polyline(o_pts, svg.SECONDARY, 2, dash="6 4")
    c.polyline(r_pts, svg.ACCENT, 3)
    lines = {"b": None, "a": None}
    lines[O["key"]], lines[R["key"]] = o_pts, r_pts
    allow_line = [(XL, Y(allow)), (XR, Y(allow))] if show_allow else None
    if show_allow:
        c.line(XL, Y(allow), XR, Y(allow), svg.INK, 1.5, dash="8 4")
    placed = []
    for d_, is_rec in ((R, True), (O, False)):
        if d_["held"]:
            continue
        right = d_["key"] == "b"
        label = f"{_lb0(d_['tend'])} lb at the puller"
        # the other direction's line is kept 6 px off; the allowed-tension guide line 3 px
        others = [(lines["a" if d_["key"] == "b" else "b"], LABEL_CLEAR_OTHER)] + ([(allow_line, 3.0)] if allow_line
                                                                                   else [])
        end_pt = (XR if right else XL, Y(d_["tend"]))
        x, y, backed = _place_label(label, is_rec, right, end_pt, lines[d_["key"]], others, placed)
        w = _w(label, LABEL_SIZE) + (16 if is_rec else 0)
        x0, x1 = (x - w, x) if right else (x, x + w)
        top, bot = _label_box_y(y, is_rec)
        placed.append((x0, top, x1, bot))
        if is_rec:
            c.tag(x, y, label, anchor="end" if right else "start", size=12)
        else:
            if backed:
                c.rect(x0 - 3, top - 1, x1 - x0 + 6, bot - top + 2, svg.WHITE, "none", 0, rx=3)
            c.text(x, y, label, 12, svg.INK, "end" if right else "start", "600")

    c.text(XL, ENDS_Y, _short(end_a, 30), 12.5, svg.INK, "start", "700")
    c.text(XR, ENDS_Y, _short(end_b, 30), 12.5, svg.INK, "end", "700")

    # sidewall at each bend, the way to pull
    sw_by_k = dict(R["sws"])
    tags = []
    for s, (a, b) in zip(segs, spans):
        if s["kind"] == "bend":
            tags.append(((a + b) / 2, s["k"]))
    if tags:
        def tag_w(lab):
            return _w(lab, 12) + 16
        label = "Sidewall lb/ft"
        placed = _rows([(xc, ["HOLD" if sw_state[k] == "hold" else fmt(sw_by_k[k], 0)]) for xc, k in tags],
                       SW_ROWS, tag_w)
        bad = {k for k, st in sw_state.items() if st == "fail"}
        warm = {k for k, st in sw_state.items() if st in ("marginal", "hold")}
        first_left = min((xc - tag_w(lab) / 2 for xc, row, lab in placed if row == 0), default=XR)
        if 28 + _w(label, 11.5) + GAP <= first_left:
            c.text(28, SW_ROWS[0] + 3, label, 11.5, svg.INK, "start", "600")
        k_at = {xc: k for xc, k in tags}
        for xc, row, lab in placed:
            if k_at[xc] in bad:
                c.tag(xc, SW_ROWS[row], lab, svg.RISK_TINT, svg.RISK, svg.RISK, 12)
            elif k_at[xc] in warm:
                c.tag(xc, SW_ROWS[row], lab, svg.ACCENT_TINT, svg.COPPER, svg.INK, 12)
            else:
                c.tag(xc, SW_ROWS[row], lab, svg.OK_TINT, svg.OK, svg.OK, 12)
    c.caption("Curves stop at a section with loss of tension. Later values are diagnostic only." if R["held"] or O["held"] else
              "Reel-drag tension in both directions. Sidewall tags show unresolved comparisons." if held else
              "Reel-drag tension in both directions. Sidewall tags show the lower peak direction." if fails else
              "Tension to scale both ways on a run drawn flat to read; tags along the bottom are sidewall, lb/ft, the "
              "way to pull." if tags else "Tension to scale both ways on a run drawn flat and spread out to read.")
    return c.render()
