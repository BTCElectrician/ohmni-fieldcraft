"""Grounding: the equipment ground for a breaker, in every parallel pipe, and bumped up when the phases are.
Also the supply-side bonding jumper on a transformer secondary, which is sized from the secondary wire instead."""
from __future__ import annotations

from . import svg, tables
from . import local_codes
from . import chicago
from .core import Result, fmt, need, register, yes_no

EXAMPLE = {
    "ocpd_amps": 400,
    "material": "cu",
    "raceways": 2,
    "phases_upsized": "yes",
    "original_phase_size": "3/0",
    "original_sets": 2,
    "installed_phase_size": "250",
    "installed_sets": 2,
}

BONDING_EXAMPLE = {
    "bonding_for": "transformer secondary",
    "secondary_conductor_size": "350",
    "secondary_sets": 1,
    "secondary_material": "cu",
    "material": "cu",
}

TALK = [
    "Is this the ground for a breaker or fuse, or the bond on a transformer secondary, between the transformer and "
    "its first disconnect? That bond is sized from the secondary wire, not the breaker.",
    "For a ground: what size breaker or fuse protects the circuit, in amps?",
    "Copper or aluminum for the ground or the bond wire?",
    "One pipe, or parallel sets in more than one pipe? How many pipes?",
    "What size are the phase wires you're pulling, and how many parallel sets?",
    "Are the phase wires bigger than the smallest that would carry the load, for voltage drop or any reason other "
    "than heat or bundling? If yes, what size and how many sets would carry the load, after heat and bundling?",
    "If you have the ground already, what size is it?",
    "For a transformer secondary bond: what size are the secondary wires, how many parallel sets, copper or "
    "aluminum, and how many raceways are the sets in?",
]

tables.TABLES.setdefault("supply_side_bonding_jumper", {
    "basis": "rule",
    "believed_to_match": "250.30(A)(2) and Table 250.102(C)(1): supply-side bonding jumper by the area of the largest "
                         "ungrounded conductor (or the total area of parallel sets), and 12.5 percent of that area "
                         "past the last row. Note 1: never required larger than the largest ungrounded conductor or "
                         "set. Note 2: a jumper of another metal is sized on an assumed set of its own metal",
    "columns": ["copper phase up to", "aluminum phase up to", "copper jumper", "aluminum jumper"],
    "values": {"row 1": ["2", "1/0", "8", "6"], "row 2": ["1/0", "3/0", "6", "4"],
               "row 3": ["3/0", "250", "4", "2"], "row 4": ["350", "500", "2", "1/0"],
               "row 5": ["600", "900", "1/0", "3/0"], "row 6": ["1100", "1750", "2/0", "4/0"],
               "past row 6, percent of phase area": 12.5},
})

# Standard sizes to round up to, smallest to largest. AWG from the shared list, plus the kcmil sizes
# a grounding table can land on.
_KCMIL = ["250", "300", "350", "400", "500", "600", "700", "750", "800", "900", "1000", "1200", "1250", "1500",
          "1750", "2000"]
_LADDER = [s for s in tables.AWG_SIZES] + _KCMIL


def _GEC_CHICAGO() -> str:
    """On a Chicago run, what Chicago does to the grounding electrode conductor. Nothing off one."""
    if not chicago.on():
        return ""
    return (" In Chicago, Table 250.66 is revised and names a conduit size for each conductor, and every grounding "
            "electrode conductor goes in rigid, IMC or EMT (250.66 and 250.64(B) as amended, 14E-2-250).")


def _sz(size: str) -> str:
    s = str(size)
    if s.isdigit() and int(s) >= 250:
        return f"{s} kcmil"
    return s if "/" in s else f"#{s}"


def _round_up(cmil_needed: float) -> str:
    for s in _LADDER:
        if tables.code_cmil(s) >= cmil_needed - 0.5:
            return s
    raise ValueError(f"{cmil_needed:,.0f} circular mils is above the largest standard size here.")


def _num(inputs, key, kind=float, default=None, lo=None, hi=None, slip=""):
    """need() with a range, and the likely slip named when the number is out of it."""
    try:
        return need(inputs, key, kind, default, minimum=lo, maximum=hi)
    except ValueError as exc:
        if slip and ("which is under" in str(exc) or "which is over" in str(exc)):
            raise ValueError(f"{exc} {slip}") from None
        raise


def _size(inputs, key) -> str:
    """A wire size the user gave, checked against the gauge formula so a misspelling stops the run by name."""
    s = tables.norm_wire_size(str(need(inputs, key, str)).strip())
    if s not in _LADDER:
        raise ValueError(f"Input '{key}' is {s!r}, not a standard wire size here. Say it like 4, 1/0, 250, or 500. "
                         "This takes #14 through 4/0 and 250 through 2000 kcmil. Ask the user.")
    return s


def _bonding_mode(v) -> bool:
    s = " ".join(str(v).strip().lower().replace("-", " ").replace("_", " ").split())
    if s in ("transformer secondary", "transformer", "secondary", "supply side", "supply side bonding jumper",
             "supply side bond", "transformer secondary bond", "sbj"):
        return True
    if s in ("equipment ground", "equipment grounding conductor", "egc", "ground", "breaker", "feeder", "branch"):
        return False
    raise ValueError(f"Input 'bonding_for' is {v!r}. Give \"transformer secondary\" for the bond from a transformer "
                     "to its first disconnect, or leave it off for the ground by breaker size. Ask the user.")


_ASK_UPSIZED = ("Were the phase wires made bigger than the smallest size that would carry the load, for voltage "
                "drop or any reason other than heat or bundling? If yes, give the minimum size and sets and the size "
                "and sets being pulled.")
_UPSIZE_RULE = ("The minimum size is the smallest that carries the load after the heat and bundling corrections. "
                "Believed to match 250.122(B): in 2017 the ground goes up when the phases are bigger than \"the "
                "minimum size that has sufficient ampacity for the intended installation\", and 2020 and later say "
                "outright that a size heat or bundling required does not count. Check your book.")


def _given(inputs, key) -> bool:
    return inputs.get(key) not in (None, "")


@register("grounding", "Equipment grounding conductor by breaker size, in parallel pipes, upsized with the phases; "
          "or the supply-side bonding jumper on a transformer secondary.", EXAMPLE, TALK)
def grounding(inputs: dict) -> Result:
    if _given(inputs, "bonding_for") and _bonding_mode(inputs["bonding_for"]):
        return _bonding(inputs)

    ocpd = _num(inputs, "ocpd_amps", lo=1, hi=6000,
                slip="Give the breaker or fuse rating in amps. The grounding table stops at 6000 A.")
    material = tables.mat(need(inputs, "material", str))
    mat = "Cu" if material == "cu" else "Al"
    local_codes.uses(material=material, use="egc", where="the equipment grounding conductor", circuit="power")
    raceways_given = _given(inputs, "raceways")
    up = yes_no(inputs["phases_upsized"], "phases_upsized") if _given(inputs, "phases_upsized") else None
    has_o, has_i = _given(inputs, "original_phase_size"), _given(inputs, "installed_phase_size")
    o_sets_given, i_sets_given = _given(inputs, "original_sets"), _given(inputs, "installed_sets")

    if up is True and not (has_o and has_i and o_sets_given and i_sets_given):
        miss = [k for k, g in (("original_phase_size", has_o), ("original_sets", o_sets_given),
                               ("installed_phase_size", has_i), ("installed_sets", i_sets_given)) if not g]
        raise ValueError("The phases were upsized, so the ground goes up by the same ratio, and that needs the "
                         "smallest size and number of sets that would carry the load (after heat and bundling) and "
                         "the size and number of sets being pulled. Missing: " + ", ".join(miss) + ". Ask the user.")
    if (has_o or o_sets_given) and not has_i:
        raise ValueError("A minimum phase size or set count was given without the size being pulled. Ask the user "
                         "for installed_phase_size and installed_sets.")
    if o_sets_given and not has_o:
        raise ValueError("Set counts were given without the phase sizes. To upsize the ground I need the size and "
                         "number of sets the load needed, and the size and number being pulled. Ask for the sizes.")
    if up is None and has_o and not (o_sets_given and i_sets_given):
        raise ValueError("Both phase sizes were given, so the ground may go up by the ratio of total area. Ask how "
                         "many parallel sets the load needed (original_sets) and how many are being pulled "
                         "(installed_sets): 1 for one set. Adding sets raises the ground the same as a bigger wire.")

    orig = _size(inputs, "original_phase_size") if has_o else None
    inst = _size(inputs, "installed_phase_size") if has_i else None
    o_sets = _num(inputs, "original_sets", int, 1, lo=1, hi=20,
                  slip="That is the number of parallel sets the load needed: 1 for one set of wire.")
    i_sets = _num(inputs, "installed_sets", int, 1, lo=1, hi=20,
                  slip="That is the number of parallel sets being pulled: 1 for one set of wire.")
    if i_sets > 1 and not raceways_given:
        raise ValueError(f"You are pulling {i_sets} parallel sets. How many raceways are they in? Every raceway gets "
                         "its own ground. Ask the user, and give it as raceways.")
    n = _num(inputs, "raceways", int, 1, lo=1, hi=20, slip="That is the number of pipes the circuit runs in.")
    if i_sets_given and n > i_sets:
        raise ValueError(f"{i_sets} set{'s' if i_sets > 1 else ''} of wire in {n} raceways does not work: one set can't "
                         "be split between pipes. Every raceway carries whole sets. Ask the user how many sets are "
                         "being pulled (installed_sets) and how many raceways they run in (raceways).")
    if i_sets_given and i_sets % n:
        raise ValueError(f"{i_sets} sets in {n} raceways is not the same number in each. Parallel sets split evenly. "
                         "Ask the user how the sets are run (installed_sets and raceways).")
    given = _size(inputs, "ground_size") if _given(inputs, "ground_size") else None

    ratio = None
    if orig:
        t_o, t_i = tables.code_cmil(orig) * o_sets, tables.code_cmil(inst) * i_sets
        if t_i < t_o - 0.5:
            raise ValueError("The phase area being pulled is smaller than the minimum the load needed. A minimum "
                             "can't be bigger than what is pulled. Ask the user to check the two sizes and the "
                             "number of sets.")
        ratio = t_i / t_o
        if up is False and ratio > 1.0 + 1e-9:
            raise ValueError("You said the phases were not upsized, but the size and sets being pulled are bigger "
                             "than the minimum given. Which is it? If heat or bundling made the wire bigger, the "
                             "minimum is that bigger size, and the phases were not upsized. Ask the user.")
        if up is True and ratio <= 1.0 + 1e-9:
            raise ValueError("You said the phases were upsized, but the minimum and the size being pulled are the "
                             "same area. Which is it? Ask the user.")

    r = Result("grounding", "Equipment grounding conductor", inputs, {})
    r.use_table(f"egc_{material}")
    r.use_table("conductor_cmil")
    if not raceways_given:
        r.step("Raceways", "not given", "taken as one pipe", "said out loud: tell me if it runs in more than one")

    base = tables.egc(material, ocpd)
    r.step("Ground from the table", "look up the breaker or fuse rating, use the next row at or above it "
           "(believed to match Table 250.122; check your book)", f"{fmt(ocpd)} A, {mat}", f"{_sz(base)} {mat}")
    ground = base
    upsized = bool(ratio and ratio > 1.0 + 1e-9)
    if up is None and orig:
        r.step("Phases upsized", "not answered", "read from the sizes and sets given",
               "yes" if upsized else "no, the minimum and the size pulled are the same area")
    if orig:
        c_o, c_i, c_g = tables.code_cmil(orig), tables.code_cmil(inst), tables.code_cmil(base)
        r.step("Phase wire area the load needed", "circular mils of the minimum size x sets (minimum after heat "
               "and bundling)", f"{_sz(orig)}: {c_o:,.0f} x {o_sets}", f"{c_o * o_sets:,.0f} cmil")
        r.step("Phase wire area being pulled", "circular mils of that size x sets",
               f"{_sz(inst)}: {c_i:,.0f} x {i_sets}", f"{c_i * i_sets:,.0f} cmil")
        r.step("How much the phases went up", "pulled area / needed area",
               f"{c_i * i_sets:,.0f} / {c_o * o_sets:,.0f}", f"{ratio:.4f}")
        if upsized:
            need_c = c_g * ratio
            r.step("Ground goes up the same ratio", "table ground area x ratio (believed to match 250.122(B))",
                   f"{c_g:,.0f} x {ratio:.4f}", f"{need_c:,.0f} cmil")
            ground = _round_up(need_c)
            r.step("Round up to a standard size", "next size at or above that area", f"{need_c:,.0f} cmil",
                   f"{_sz(ground)} {mat} ({tables.code_cmil(ground):,.0f} cmil)")
        else:
            r.step("Ground goes up the same ratio", "the phases did not go up", "ratio 1", f"{_sz(base)} {mat}")
    if inst and tables.code_cmil(ground) > tables.code_cmil(inst) + 0.5:
        r.step("Cap at the phase size", "the ground need not be bigger than the phase wires "
               "(believed to match 250.122(A))", f"{_sz(ground)} is bigger than {_sz(inst)}", f"{_sz(inst)} {mat}")
        ground = inst
    if n > 1:
        r.step("Parallel sets in separate pipes", "a full-size ground in every pipe, sized on the one breaker "
               "(believed to match 250.122(F)), not split between them",
               f"{n} pipes x one {_sz(ground)} {mat}", f"{n} grounds, each {_sz(ground)} {mat}")

    # nobody said whether the phases were upsized, and it matters: once the ground is at the phase-size cap, no
    # upsize can raise it, so the answer is settled either way and carries no condition
    capped = bool(inst) and tables.code_cmil(ground) >= tables.code_cmil(inst) - 0.5
    unknown = up is None and not orig and not capped
    each = " in each pipe" if n > 1 else ""
    if given:
        g, name = tables.code_cmil(given), f"{_sz(given)} {mat} ground against {_sz(ground)} {mat} needed{each}"
        if g >= tables.code_cmil(ground) - 0.5:
            if unknown and not (inst and g >= tables.code_cmil(inst) - 0.5):
                r.check(name, True, "MARGINAL: " + _ASK_UPSIZED + f" Not upsized, {_sz(given)} is big enough. "
                        "Upsized, the ground goes up by the same ratio" +
                        (f", up to the {_sz(inst)} phase size" if inst else "") + ".")
            else:
                r.check(name, True, "Big enough.")
        elif not inst and not upsized:
            r.check(name, True, f"MARGINAL: What size are the phase wires? {_sz(given)} is smaller than the "
                    f"{_sz(ground)} the table gives, and it is enough only if the phase wires are {_sz(given)} or "
                    "smaller, since the ground need not be bigger than the phases. With bigger phases, pull "
                    f"{_sz(ground)} {mat}.")
        else:
            r.check(name, False, f"Too small. Pull {_sz(ground)} {mat}.")
    elif unknown:
        r.check("Phase upsizing answered", True, "MARGINAL: " + _ASK_UPSIZED + f" The {_sz(ground)} {mat} stands "
                "only if they were not.")

    r.warn("The grounding electrode conductor is a different wire and a different table (250.66). Do not size the "
           "electrode conductor from this." + _GEC_CHICAGO())
    r.warn("Between a transformer and its first disconnect, the bond wire is the supply-side bonding jumper, sized "
           "from the secondary conductors, not from this table. Run this again with bonding_for \"transformer "
           "secondary\" for that one.")
    if n > 1:
        r.warn("Every parallel pipe gets its own full-size ground. Splitting one ground's area across the pipes "
               "is the mistake this catches.")
    if upsized:
        r.warn("The minimum size you gave sets the ratio, and nothing here can check it. A bigger minimum makes a "
               "smaller ground. It has to be the smallest size that carries the load after heat and bundling.")
    if not inst:
        r.warn("The ground need not be bigger than the phase wires. On a motor circuit with small phases and a big "
               "breaker, give the phase size and I'll cap it.")
    r.warn("A metal raceway can be the ground path in some installs. A wire ground is what this sizes. "
           "Check the spec; most specs want the wire anyway.")
    r.warn("The table is by the breaker or fuse rating, not by the load and not by the wire size.")

    head = f"{_sz(ground)} {mat}" + (f" in each of {n} pipes" if n > 1 else "")
    r.answer = {"equipment ground": head + (", only if the phases were not upsized" if unknown else "")}
    if unknown:
        r.answer["settle first"] = _ASK_UPSIZED
    r.answer["from the table"] = f"{_sz(base)} {mat} for {fmt(ocpd)} A"
    same = lambda x, y: abs(tables.code_cmil(x) - tables.code_cmil(y)) < 0.5      # noqa: E731
    if given:
        # The size the user gave is the conductor on the job, and it is the one judged. A line that shows the user's size is that
        # conductor; a line that shows another size is a comparison, judged only as a recommendation when the user's is too
        # small and the answer tells the user to pull it.
        local_codes.uses(material=material, size=given, use="egc", where="the equipment ground you gave",
                         circuit="power", answer_key=tuple(k for k, s in (("equipment ground", ground),
                                                                          ("from the table", base)) if same(given, s)))
        if same(given, ground):
            pass
        elif tables.code_cmil(given) >= tables.code_cmil(ground) - 0.5:
            local_codes.table_value(r, "equipment ground", "the smallest ground this job needs",
                                    f"the {_sz(given)} {mat} you gave is the size checked")
        else:
            local_codes.uses(material=material, size=ground, use="egc", offer=True, answer_key="equipment ground",
                             where="the equipment ground to pull", circuit="power")
    else:
        local_codes.uses(material=material, size=ground, use="egc", picked=True,
                         answer_key=("equipment ground",) + (("from the table",) if same(base, ground) else ()),
                         where="the equipment grounding conductor", circuit="power")
    if upsized:
        before = (f"{o_sets} x " if o_sets > 1 else "") + _sz(orig)
        after = (f"{i_sets} x " if i_sets > 1 else "") + _sz(inst)
        r.answer["upsized by"] = f"{ratio:.3f} (phases {before} to {after})"
    if orig:
        r.answer["upsize rule"] = _UPSIZE_RULE
    r.answer["grounds to pull"] = f"{n}"
    if not same(given or ground, base):
        local_codes.table_value(r, "from the table", "the table minimum for the breaker, before any upsizing",
                                f"the {_sz(given)} {mat} you gave is the size checked" if given else
                                "the equipment ground line is the size to pull")
    states = [(k.state, k.name) for k in r.checks]
    pics = []
    for st, nm in states:
        if nm.startswith("Phase upsizing"):
            pics.append((st, "phases upsized?"))
        elif st == "pass":
            pics.append((st, "ground big enough"))
        elif st == "marginal":
            pics.append((st, "ground not settled"))
        else:
            pics.append((st, "ground too small"))
    r.figure_svg = _figure("Equipment grounding conductor",
                           f"{fmt(ocpd)} A device, {n} raceway{'s' if n > 1 else ''}, looking into the pipes",
                           mat, n, ground, inst or None,
                           [f"Table: {_sz(base)} {mat} for {fmt(ocpd)} A"]
                           + ([f"Phases upsized x {ratio:.3f}", f"ground goes to {_sz(ground)}"] if upsized else [])
                           + ([f"Capped at the {_sz(inst)} phases"] if inst and ground == inst and ground != base
                              and not upsized else [])
                           + (["Upsized phases? Not answered"] if unknown else []),
                           "equipment ground", "Ground in every pipe" if n > 1 else "Ground in the pipe", pics,
                           "Wires to scale with each other. Pipe not to scale. Electrode conductor not covered.")
    return r


def _bonding(inputs: dict) -> Result:
    """Supply-side bonding jumper, transformer to first disconnect, sized from the secondary conductors."""
    for k in ("ocpd_amps", "phases_upsized", "original_phase_size", "installed_phase_size", "original_sets", "installed_sets",
              "ground_size"):
        if inputs.get(k) not in (None, ""):
            raise ValueError(f"Input '{k}' belongs to the ground by breaker size. The transformer secondary bond is "
                             "sized from the secondary wire, not the breaker. Leave it off, or run without "
                             "bonding_for for the ground on the far side of the first disconnect.")
    size = _size(inputs, "secondary_conductor_size")
    sets_given = inputs.get("secondary_sets") not in (None, "")
    sets = _num(inputs, "secondary_sets", int, 1, lo=1, hi=20,
                slip="That is the number of parallel sets on the secondary: 1 for one set of wire.")
    smat = tables.mat(need(inputs, "secondary_material", str))
    jmat = tables.mat(need(inputs, "material", str))
    local_codes.uses(material=smat, size=size, use="feeder", where="the transformer secondary conductors",
                     circuit="power")
    local_codes.uses(material=jmat, use="bonding", where="the bonding jumper", circuit="power")
    if sets > 1 and inputs.get("raceways") in (None, ""):
        raise ValueError(f"There are {sets} parallel sets on the secondary. How many raceways are they in? In one "
                         "raceway the bond is sized from the total area; in separate raceways each gets its own "
                         "bond. Ask the user, and give it as raceways.")
    n = _num(inputs, "raceways", int, 1, lo=1, hi=sets,
             slip=f"The raceways can't outnumber the {sets} set{'s' if sets > 1 else ''} of wire.")
    if sets % n:
        raise ValueError(f"{sets} sets in {n} raceways is not the same number in each. Parallel sets split evenly. "
                         "Ask the user how the sets are run.")
    per = sets // n
    S, J = ("Cu" if smat == "cu" else "Al"), ("Cu" if jmat == "cu" else "Al")

    r = Result("grounding", "Supply-side bonding jumper, transformer secondary", inputs, {})
    r.use_table("supply_side_bonding_jumper")
    r.use_table("conductor_cmil")
    t = tables.TABLES["supply_side_bonding_jumper"]
    pcol = t["columns"].index("copper phase up to" if smat == "cu" else "aluminum phase up to")
    jcol = t["columns"].index("copper jumper" if jmat == "cu" else "aluminum jumper")

    if not sets_given:
        r.step("Secondary sets", "not given", "taken as one set", "said out loud: tell me if the secondary runs "
               "parallel")
    c1 = tables.code_cmil(size)
    area = c1 * per
    if n == 1:
        how = ("one raceway holds all the sets, so the bond is sized from their total area" if sets > 1
               else "one set, one raceway")
    else:
        how = (f"a bond in each of the {n} raceways, each sized from the {per} set{'s' if per > 1 else ''} in that "
               "raceway")
    r.step("Phase area the bond is sized from", "circular mils of one conductor x sets in the raceway "
           f"({how})", f"{_sz(size)} {S}: {c1:,.0f} x {per}", f"{area:,.0f} cmil")

    jumper = None
    for key, row in t["values"].items():
        if not isinstance(row, list):
            continue
        if area <= tables.code_cmil(row[pcol]) + 0.5:
            jumper = row[jcol]
            r.step("Bond from the table", f"{S} phase area up to {_sz(row[pcol])}, {J} bond "
                   "(believed to match Table 250.102(C)(1); check your book)", f"{area:,.0f} cmil, {key}",
                   f"{_sz(jumper)} {J}")
            break
    if jumper is None:
        pct = t["values"]["past row 6, percent of phase area"]
        if smat == "cu" and jmat == "al":
            raise ValueError("Past the last row, a bond of a different metal than the phases is converted by "
                             "ampacity, and this pack does not do that conversion. Run it with a copper bond, or ask "
                             "the engineer of record.")
        need_c = area * pct / 100
        jumper = _round_up(need_c)
        r.step("Bond past the last row", f"{pct}% of the phase area (believed to match Table 250.102(C)(1), note 1), "
               "round up to a standard size", f"{area:,.0f} x {pct / 100:.3f} = {need_c:,.0f} cmil",
               f"{_sz(jumper)} {J} ({tables.code_cmil(jumper):,.0f} cmil)")
    if smat == jmat and per == 1 and tables.code_cmil(jumper) > c1 + 0.5:
        r.step("Bond no larger than the phase", "the bond is not required to be larger than the largest ungrounded "
               "conductor (believed to match Table 250.102(C)(1), note 1)", f"{_sz(jumper)} {J} from the table, "
               f"{_sz(size)} {S} phase", f"{_sz(size)} {J}")
        jumper = size
    if n > 1:
        r.step("Bonds to pull", "one bond in each raceway", f"{n} raceways", f"{n} bonds, each {_sz(jumper)} {J}")

    r.warn("This is the supply-side bonding jumper, from the transformer to its first disconnect. It is sized from "
           "the secondary wire, not the breaker, and it is bigger than the ground by breaker size. Past the first "
           "disconnect, the equipment ground by breaker size applies again; run grounding without bonding_for.")
    r.warn("The system bonding jumper and the grounding electrode conductor are separate wires, and this does not "
           "size the electrode conductor (250.66)." + _GEC_CHICAGO())
    if sets > 1:
        r.warn("Parallel secondary: " + ("all the sets share one raceway here, so the bond came from their total "
                                         "area." if n == 1 else
                                         f"one bond in each of the {n} raceways, each from the wire in that "
                                         "raceway. If the sets are really in one raceway, it gets bigger. Tell me."))
    if smat != jmat:
        r.warn(f"The bond is {'copper' if jmat == 'cu' else 'aluminum'} and the secondary wires are "
               f"{'copper' if smat == 'cu' else 'aluminum'}. I read the table row as it prints for that pair. The table's "
               "note on mixed metals may ask for a bond with ampacity equal to the one the table gives in the "
               "phase metal. Check your book before you pull it.")
    r.warn("A metal raceway or enclosure can serve as this bond in some installs. A wire bond is what this sizes.")

    local_codes.uses(material=jmat, size=jumper, use="bonding", picked=True, answer_key="supply-side bonding jumper",
                     where="the bonding jumper", circuit="power")
    local_codes.uses(material=smat, size=size, use="feeder", answer_key="sized from",
                     where="the transformer secondary conductors", circuit="power")
    r.answer = {"supply-side bonding jumper": f"{_sz(jumper)} {J}" + (f" in each of {n} raceways" if n > 1 else ""),
                "sized from": f"{per} x {_sz(size)} {S} in " + ("each raceway" if n > 1 else "the raceway")
                              + f" ({area:,.0f} cmil)",
                "bonds to pull": f"{n}"}
    r.figure_svg = _figure("Supply-side bonding jumper",
                           f"Transformer secondary, {sets} set{'s' if sets > 1 else ''} of {_sz(size)} {S}, "
                           f"{n} raceway{'s' if n > 1 else ''}, looking into the pipes",
                           J, n, jumper, size, [f"From {per} x {_sz(size)} {S}", "per raceway" if n > 1 else
                                                "in the raceway", "Not the ground by breaker size"],
                           "bonding jumper", "Bond in every pipe" if n > 1 else "Bond in the pipe", [],
                           "Wires to scale with each other. Pipe not to scale. Transformer to first disconnect only.")
    return r


def _figure(title, subtitle, mat, n, ground, phase, lines, gname, head, verdicts, caption) -> str:
    """verdicts: (state, text) with state pass, marginal or fail. Green labels only when every check passed clean."""
    c = svg.Canvas(900, 560, title, subtitle)
    states = {st for st, _ in verdicts}
    if "fail" in states:
        ink, tint = svg.RISK, svg.RISK_TINT
    elif "marginal" in states:
        ink, tint = svg.SECONDARY, svg.BG
    elif states:
        ink, tint = svg.OK, svg.OK_TINT
    else:
        ink, tint = svg.ACCENT, svg.ACCENT_TINT
    shown = min(n, 6)
    left, right = 40, 620
    slot = (right - left) / shown
    R = min(110.0, slot / 2 - 14)
    cy = 120 + 110
    # wire sizes to scale with each other; the pipe is not to scale
    d_ph = tables.lookup("thhn_diameter_in", phase) if phase and phase in tables.TABLES["thhn_diameter_in"]["values"] else None
    d_g = tables.lookup("thhn_diameter_in", ground) if ground in tables.TABLES["thhn_diameter_in"]["values"] else None
    rp = R * 0.30
    rg = rp * (d_g / d_ph) if (d_ph and d_g) else rp * 0.6
    rg = max(4.0, min(rg, rp))
    for i in range(shown):
        cx = left + slot * (i + 0.5)
        c.circle(cx, cy, R + 6, svg.STEEL, svg.INK, 1.2)
        c.circle(cx, cy, R, svg.WHITE, svg.INK, 1.2)
        for dx in (-2.1, 0.0, 2.1):
            c.circle(cx + dx * rp, cy - 0.5 * rp, rp, svg.PHASES[0], svg.INK, 1, 0.85)
            c.circle(cx + dx * rp, cy - 0.5 * rp, rp * 0.6, svg.COPPER, "none", 0, 0.9)
        gy = cy + 0.5 * rp + 1.1 * rp + rg
        c.circle(cx, gy, rg, svg.PHASES[4], svg.INK, 1)   # the ground's own green, not a verdict
        c.circle(cx, gy, rg * 0.6, svg.COPPER, "none", 0, 0.9)
        c.text(cx, cy + R + 30, f"pipe {i + 1}", 12, svg.SECONDARY, "middle")
        c.text(cx, cy + R + 50, f"{_sz(ground)} {mat}", 13, ink, "middle", "700")
    if n > shown:
        c.text(right, cy + R + 76, f"+ {n - shown} more pipes, same wire in each", 12.5, svg.SECONDARY, "end", "600")

    x0 = 650
    c.text(x0, 120, head, 15, svg.INK, "start", "700")
    c.tag(x0, 156, f"{_sz(ground)} {mat}" + (f" x {n}" if n > 1 else ""), tint, ink, ink, 16,
          anchor="start")
    yy = 200
    for line in lines:
        c.text(x0, yy, line, 13, svg.INK)
        yy += 24
    c.legend(x0, yy + 20, [(svg.PHASES[0], "phase wire"), (svg.PHASES[4], gname)])
    yy += 70
    failed = "fail" in states
    for st, text in verdicts:
        if failed and st == "pass":
            continue
        if st == "marginal":
            c.tag(x0, yy + 10, "MARGINAL  " + text, svg.BG, svg.SECONDARY, svg.INK, 14, anchor="start")
        else:
            c.verdict(x0, yy + 10, st == "pass", text)
        yy += 34
    c.caption(caption)
    return c.render()
