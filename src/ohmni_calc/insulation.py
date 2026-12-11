"""One reader for every insulation and cable name in the pack.

Every calculator that takes an `insulation` word hands it to `resolve()` and gets back one Insulation. Nothing is read
from part of a name: every token is a type, a cable, a word that says nothing about the rating (copper, stranded,
wire), or the name is refused with the list. Modeled on methods.py, which does the same for raceway words.

Rules (table check round two, 2026-11-20):
  - A cable designation governs. "UF-B/THHN" is UF-B, and "NM-B/THWN-2" is NM-B: the conductor half of a cable name
    never loosens the cable's rule (340.80's 60 C, 334.12(B)(4)'s no wet or damp). Two cables in one name are refused.
  - Dual ratings that exist on building wire are entries of their own (DUALS below), each read by its members. Any
    other combination of conductor types is refused, never merged.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

# conductor types, by the token spelling (dash and spaces taken out) -> the name printed on the wire
TYPES = {"THHN": "THHN", "THWN": "THWN", "THWN2": "THWN-2", "THHW": "THHW", "THW": "THW", "XHHW": "XHHW",
         "XHHW2": "XHHW-2", "RHW": "RHW", "RHW2": "RHW-2", "RHH": "RHH", "USE": "USE", "USE2": "USE-2", "TW": "TW"}
# cables: NM with no B could be old cable with 60 C wire, so plain NM is kept apart from NM-B
# NMC is its own cable, never NM-B: 334.10(B) lets Type NMC run in damp, moist and corrosive places, where 334.12(B)(4)
# bars NM and NM-B. Romex is the trade name for NM-B. UF-B is the UF marking on building cable; 340 treats them alike.
CABLES = {"NM": "NM", "NMB": "NM-B", "NMC": "NMC", "ROMEX": "NM-B", "UF": "UF", "UFB": "UF-B"}
BARE = {"BARE", "BARECOPPER", "BARECU", "BAREALUMINUM", "BAREAL"}
NON_ANSWERS = {"NONE", "UNINSULATED", "NOINSULATION", "NA", "N/A", "UNKNOWN", "NULL"}
FILLER = {"CU", "COPPER", "AL", "ALUMINUM", "ALUMINIUM", "STRANDED", "WIRE", "INSULATION", "CONDUCTOR", "GROUND",
          "GREEN", "TYPE", "BUILDING"}
BUILD = {"COMPACT": "compact", "SOLID": "solid"}
DOUBT = {"OR", "EITHER", "MAYBE", "PROBABLY", "AND"}
# Dual ratings printed on real building wire. Order does not matter; each is read by its members.
DUALS = [frozenset(s) for s in (("THHN", "THWN"), ("THHN", "THWN-2"), ("XHHW", "XHHW-2"), ("RHW-2", "USE-2"),
                                 ("RHH", "RHW-2"), ("RHH", "RHW-2", "USE-2"))]

VOCABULARY = ("THHN, THWN, THWN-2, THHW, THW, XHHW, XHHW-2, RHW, RHW-2, USE, USE-2, TW, bare; the dual ratings "
              "THHN/THWN, THHN/THWN-2, XHHW/XHHW-2, RHW-2/USE-2, RHH/RHW-2, RHH/RHW-2/USE-2; and the cables NM-B "
              "(Romex), plain NM, NMC, UF and UF-B")


@dataclass
class Insulation:
    name: str                     # as the answer prints it: "THHN/THWN-2", "UF-B", "bare"
    members: tuple                # the types read for the columns: ("THHN", "THWN-2"), ("UF-B",)
    cable: str = None             # "NM-B", "NM", "NMC", "UF", "UF-B" when a cable governs
    bare: bool = False
    build: tuple = ()             # "compact", "solid" when said
    dropped: tuple = ()           # conductor types named with a cable, which the cable overrides
    said: str = ""
    extra: dict = field(default_factory=dict)


def tokens(text) -> list:
    """Upper-case tokens. THWN-2, XHHW-2, NM-B and UF-B stay whole; THHN-THWN-2 is two."""
    s = str(text).upper()
    for ch in "/,|&()+;\\":
        s = s.replace(ch, " ")
    out = []
    for w in s.split():
        parts = [p for p in w.replace(".", "").split("-") if p]
        merged = []
        for p in parts:
            if p in ("2", "B") and merged:
                merged[-1] += p
            else:
                merged.append(p)
        out += merged
    # "THWN 2" and "NM B" written with a space: the 2 or the B goes with the name before it when that makes a name
    joined = []
    for t in out:
        if t in ("2", "B") and joined and (joined[-1] + t) in {**TYPES, **CABLES}:
            joined[-1] += t
        else:
            joined.append(t)
    return joined


def refuse(raw, key="insulation", why=""):
    raise ValueError(f"Input '{key}' was given as {raw!r}{why}. This pack reads {VOCABULARY}. Ask what is printed "
                     "on the jacket.")


def resolve(raw, key="insulation", build_ok=False) -> Insulation:
    """The one reading of an insulation or cable name. Refuses what it cannot account for, with the list."""
    if raw is None or str(raw).strip() == "":
        raise ValueError(f"Missing input: {key}. Ask what is printed on the wire or the cable jacket. Do not guess.")
    # "unshielded" says it is ordinary 600 V wire: accounted for, and it changes nothing
    toks = tokens(re.sub(r"(?i)\b(?:un|non)[\s-]*shielded\b", " ", str(raw)))
    if any(t.replace("/", "") in NON_ANSWERS for t in toks) or str(raw).strip().upper() in NON_ANSWERS:
        raise ValueError(f"Insulation was given as {raw!r}. If the wire is bare, say bare. If the user did not say, ask "
                         "what is printed on the jacket. Do not guess.")
    types, cables, bare, build, cable_word = [], [], False, [], False
    for t in toks:
        if t in TYPES:
            types.append(TYPES[t])
        elif t in CABLES:
            cables.append(CABLES[t])
        elif t in BARE:
            bare = True
        elif t in BUILD:
            build.append(BUILD[t])
        elif t == "CABLE":
            cable_word = True
        elif t in FILLER:
            continue
        elif t in DOUBT:
            refuse(raw, key, ", which names more than one insulation; give the one on the jacket")
        else:
            refuse(raw, key, f", and {t!r} is not a name it can place")
    order = list(TYPES.values())
    types = sorted(dict.fromkeys(types), key=order.index)     # one spelling for one entry, whatever order the user said
    cables = list(dict.fromkeys(cables))
    if build and not build_ok:
        refuse(raw, key, f": the word {build[0]} is read by conduit-fill only")
    if len(cables) > 1:
        refuse(raw, key, f", which names two cables ({' and '.join(cables)})")
    if cable_word and not cables:
        refuse(raw, key, ": the word cable with no cable named. Say NM-B, UF, or UF-B, or the wire type")
    if bare and (types or cables):
        refuse(raw, key, ", which is bare and insulated at once")
    if bare:
        return Insulation("bare", ("bare",), bare=True, build=tuple(build), said=str(raw).strip())
    if cables:
        # the cable governs; a conductor type named with it never loosens the cable's rule
        return Insulation(cables[0], (cables[0],), cable=cables[0], build=tuple(build), dropped=tuple(types),
                          said=str(raw).strip())
    if not types:
        refuse(raw, key, ", which names no insulation")
    if len(types) > 1 and frozenset(types) not in DUALS:
        refuse(raw, key, f": {' and '.join(types)} together is not a dual rating this pack carries")
    return Insulation("/".join(types), tuple(types), build=tuple(build), said=str(raw).strip())


def alternatives(raw, key="insulation"):
    """For conduit-fill, which works an unsure answer both ways: a list, or names joined by "or", each resolved."""
    texts = [str(x) for x in raw] if isinstance(raw, (list, tuple)) else [str(raw)]
    out = []
    for t in texts:
        parts = re.split(r"(?i)\b(?:or|either|maybe|probably|and)\b", t)
        for p in parts:
            if p.strip(" /,|&+;-"):
                out.append(resolve(p, key, build_ok=True))
    if not out:
        raise ValueError(f"Insulation was given as {raw!r}, which names no insulation. Ask what is printed on the "
                         "jacket: THHN, THWN-2, XHHW-2, or bare.")
    return out


def diameter_table(ins: Insulation) -> str:
    """Which Chapter 9 diameter table a resolved name reads, or a refusal naming why there is none."""
    if ins.bare:
        return "bare_diameter_in"
    if ins.cable is None and set(ins.members) <= {"THHN", "THWN", "THWN-2"}:
        return "thhn_diameter_in"
    if ins.cable is None and set(ins.members) <= {"XHHW", "XHHW-2"}:
        return "xhhw_diameter_in"
    raise ValueError(f"No diameter table for {ins.said or ins.name!r} yet. This pack has THHN/THWN-2, XHHW-2, and "
                     "bare. Ask the user, or give the cable's outside diameter from the maker's sheet.")


# The town and Chicago checks read wiring methods by kind (methods.py). A cable read here is Article 334 (NM, NM-B,
# NMC) or Article 340 (UF, UF-B), and that article is what the town rule acts on.
CABLE_KIND = {"NM": "NM", "NM-B": "NM", "NMC": "NM", "UF": "UF", "UF-B": "UF"}


def town_facts(raw) -> dict:
    """What every calculator hands local_codes.uses for an insulation word: the governing cable as the method, with
    its kind, so "NMC/THWN-2" reaches a town's Article 334 rule exactly as "NMC" does. A plain conductor type is no
    method; it goes as the insulation (USE and USE-2 reach Article 338 that way). A name the reader refuses is passed
    as said: the calculator refuses it itself."""
    try:
        r = resolve(raw, build_ok=True)
    except ValueError:
        return {"insulation": raw}
    if r.cable:
        return {"method": r.cable, "resolved": CABLE_KIND[r.cable], "insulation": r.cable}
    return {"insulation": r.name}


def _alt_texts(raw) -> list:
    texts = [str(x) for x in raw] if isinstance(raw, (list, tuple)) else [str(raw)]
    out = []
    for t in texts:
        out += [p for p in re.split(r"(?i)\b(?:or|either|maybe|probably|and)\b", t) if p.strip(" /,|&+;-")]
    return out


def place_facts(raw) -> list:
    """Every fact the town check gets for an insulation word, alternatives included (round five). Given "NMC or
    THWN-2", NMC goes to the town as a cable that is only maybe the wire (maybe="NMC or THWN-2"): anything short of
    clean there is MARGINAL, asking which it is. One alternative is town_facts itself."""
    texts = _alt_texts(raw)
    if len(texts) <= 1:
        return [town_facts(raw if not isinstance(raw, (list, tuple)) else (texts[0] if texts else raw))]
    names, facts = [], []
    for t in texts:
        f = town_facts(t)
        names.append(f.get("insulation") or t.strip())
        facts.append(f)
    said = " or ".join(names)
    # every alternative goes to the town marked as one of them, cable or not, so the town combines them (round
    # seven): a USE-2 judged as service-entrance cable is only maybe the wire, exactly as a cable entry is
    return [dict(f, maybe=said) for f in facts]


def chicago_cable_check(r, raw, where: str) -> None:
    """Chicago's cable rules for a wire named by its insulation, in every calculator that takes an insulation word
    (round five: one shared call). NM, NM-B and NMC: Chicago allows NM only for temporary wiring and limited
    knob-and-tube extensions (334.10 as amended), so FAIL; UF and UF-B: four permitted uses (340.10 as amended), so
    MARGINAL asking which. When the cable is only one of the alternatives the user gave, MARGINAL asking which it is."""
    from . import chicago, tables
    if not chicago.on() or raw in (None, ""):
        return
    texts = _alt_texts(raw)
    resolved = []
    for t in texts:
        try:
            resolved.append(resolve(t, build_ok=True))
        except ValueError:
            return                      # the calculator refuses the word itself
    cables = [x for x in resolved if x.cable]
    if not cables:
        return
    r.use_table("chicago_wiring_methods")
    words = tables.TABLES["chicago_wiring_methods"]["values"]
    which = " or ".join(x.name for x in resolved)
    if len(resolved) > 1:
        # alternatives: every one judged; FAIL only when every one is a cable Chicago does not allow (round six)
        rules = [f"If it is {c.cable} cable: Chicago: {c.cable} cable is {words[CABLE_KIND[c.cable]]}." for c in cables]
        if len(cables) == len(resolved) and all(CABLE_KIND[c.cable] == "NM" for c in cables):
            r.check("Wiring method in Chicago", False, f"Whichever it is{where} ({which}), Chicago does not allow it. "
                    + " ".join(rules) + " Run it in a raceway.")
        else:
            r.check("Wiring method in Chicago", True, f"MARGINAL. Which is it{where}: {which}? " + " ".join(rules)
                    + " A raceway with building wire is the way to be sure.")
        return
    for c in cables:
        kind = CABLE_KIND[c.cable]
        said = words[kind]
        rule = f"Chicago: {c.cable} cable is {said}."
        if kind == "NM":
            r.check("Wiring method in Chicago", False, f"{c.cable} cable{where}. {rule} Run it in a raceway.")
        else:
            r.check("Wiring method in Chicago", True, f"MARGINAL. Which of the four uses Chicago permits for UF is "
                    f"the {c.cable}{where}: underground or direct buried, single conductor installed with the rest "
                    f"of its circuit (300.3), solar PV (690.31), or heating cable leads (424.43)? {rule}")
