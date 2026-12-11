"""One reader for every raceway and cable word in the pack.

Every calculator that takes a raceway or cable word hands it to `resolve()`, gets back one Method, and picks its own
column from the kind: steel or PVC impedance, raceway or cable ampacity, the fill table. No calculator keeps word
matching of its own, so no spelling can change an answer. A word not in the vocabulary is refused here, with the
list. The town check (local_codes) reads the same kinds. Chicago's own reader (chicago.py) is left as it was.

Kinds:
  EMT, RMC, IMC, STEEL (steel pipe, kind not said)            metal rigid raceway
  PVC, ENT, HDPE, RTRC, NONMETALLIC, DUCTBANK                  nonmetallic raceway
  NMW, SNR                                                     nonmetallic wireway, surface nonmetallic raceway
  LFNC                                                         liquidtight flexible nonmetallic conduit
  FMC, LFMC, FMT                                               flexible metal
  ALCONDUIT                                                    aluminum conduit
  NM, UF, NMX, MC, AC, SE, TC                                  cables
  TRAY, BURIAL, AIR                                            cable tray, direct burial, free air or overhead
  RACEWAY                                                      a raceway, kind not said ("conduit", "wires in pipe")
"""
from __future__ import annotations

import re
from dataclasses import dataclass

LABELS = {
    "EMT": "EMT", "RMC": "rigid metal conduit", "IMC": "IMC", "STEEL": "steel pipe",
    "PVC": "PVC conduit", "ENT": "electrical nonmetallic tubing", "HDPE": "HDPE conduit",
    "RTRC": "fiberglass conduit (RTRC)", "NONMETALLIC": "nonmetallic conduit", "DUCTBANK": "duct bank",
    "NMW": "nonmetallic wireway", "SNR": "surface nonmetallic raceway",
    "LFNC": "liquidtight flexible nonmetallic conduit", "FMC": "flexible metal conduit",
    "LFMC": "liquidtight flexible metal conduit", "FMT": "flexible metallic tubing", "ALCONDUIT": "aluminum conduit",
    "NM": "NM cable", "UF": "UF cable", "NMX": "nonmetallic extensions", "MC": "MC cable", "AC": "AC cable",
    "SE": "SE cable", "TC": "tray cable", "TRAY": "cable tray", "BURIAL": "direct burial", "AIR": "free air",
    "OVERHEAD": "overhead open wire", "RACEWAY": "a raceway", "MWW": "metal wireway",
    "SMR": "surface metal raceway", "WIREWAY": "a wireway",
}
METAL_RIGID = ("EMT", "RMC", "IMC", "STEEL")
CABLE_KINDS = ("NM", "UF", "NMX", "MC", "AC", "SE", "TC")
NONMETALLIC_RACEWAY = ("PVC", "ENT", "HDPE", "RTRC", "NONMETALLIC", "DUCTBANK", "NMW", "SNR", "LFNC")
RACEWAY_KINDS = METAL_RIGID + NONMETALLIC_RACEWAY + ("FMC", "LFMC", "FMT", "ALCONDUIT")

# Each phrase, written with single spaces, is matched as a whole run of words or as the same letters with the spaces
# taken out ("nm or uf" also reads "nmoruf"). Longest phrase first.
_PHRASES = {
    "EMT": ("emt", "electrical metallic tubing", "thin wall", "thinwall"),
    # A bare material or finish word ("galvanized", "steel", "plastic", "aluminum", "fiberglass", "nonmetallic") is
    # not a method: EMT is galvanized steel too, and ENT is plastic. They read only inside a pair that names the
    # raceway (table check round four). "steel" alone stays the generic steel column word (STEEL below).
    "RMC": ("rmc", "rigid", "rigid metal conduit", "rigid metal", "grc", "rgs", "galvanized rigid",
            "heavy wall", "heavywall", "rigid steel", "galvanized rigid steel", "steel rigid",
            "rigid galvanized", "rigid galvanized steel", "galvanized rigid conduit", "rigid steel conduit"),
    "IMC": ("imc", "intermediate", "intermediate metal conduit", "intermediate metal"),
    "STEEL": ("steel",),          # the generic steel impedance column only; never a fill or bend pipe
    "PVC": ("pvc", "pvc conduit", "conduit pvc", "pvc pipe", "pipe pvc", "rigid pvc", "pvc rigid",
            "rigid pvc conduit"),
    "ENT": ("ent", "electrical nonmetallic tubing", "smurf", "smurf tube"),
    "HDPE": ("hdpe", "high density polyethylene", "high density polyethylene conduit"),
    "RTRC": ("rtrc", "fiberglass conduit", "conduit fiberglass", "reinforced thermosetting resin conduit",
             "reinforced thermosetting resin"),
    # Rigid nonmetallic conduit (the older RNC: PVC, HDPE or RTRC) is a generic column word: the nonmetallic
    # impedance column in voltage-drop and the fault calculators, never a fill pipe, no town verdict. Plain
    # "nonmetallic" or "nonmetallic conduit" could be ENT or LFNC too and is refused.
    "NONMETALLIC": ("rigid nonmetallic", "rigid non metallic", "rigid nonmetallic conduit", "nonmetallic rigid",
                    "non metallic rigid", "nonmetallic rigid conduit", "rnc"),
    "DUCTBANK": ("duct bank", "ductbank"),
    "NMW": ("nmw", "nonmetallic wireway", "nonmetallic wireways", "plastic wireway", "non metallic wireway",
            "wireway nonmetallic", "wireway non metallic", "wireway plastic"),
    "MWW": ("metal wireway", "metallic wireway", "steel wireway", "wireway metal", "wireway metallic",
            "wireway steel"),
    "SMR": ("surface metal raceway", "surface metallic raceway", "metal surface raceway"),
    "WIREWAY": ("wireway", "wireways"),
    "SNR": ("snr", "surface nonmetallic raceway", "nonmetallic surface raceway", "plastic raceway",
            "plastic surface raceway", "plastic wiremold", "surface nonmetallic"),
    "LFNC": ("lfnc", "liquidtight flexible nonmetallic conduit", "liquidtight flexible nonmetallic",
             "liquid tight flexible nonmetallic"),
    "FMC": ("fmc", "flex", "flexible metal conduit", "flexible conduit", "flexible", "greenfield",
            "flexible metal"),
    "LFMC": ("lfmc", "liquidtight", "liquid tight", "sealtite", "seal tite", "sealtight", "seal tight",
             "liquidtight flexible metal conduit", "liquidtight flex", "liquidtight flexible metal"),
    "FMT": ("fmt", "flexible metallic tubing"),
    "ALCONDUIT": ("aluminum conduit", "aluminium conduit", "conduit aluminum", "rigid aluminum",
                  "rigid aluminum conduit", "aluminum rigid"),
    "NM": ("nm", "nmb", "nm b", "nmc", "nms", "romex", "nonmetallic sheathed", "non metallic sheathed",
           "nonmetallic sheathed cable", "type nm", "type nmb"),
    "UF": ("uf", "ufb", "uf b", "underground feeder", "type uf"),
    "NMX": ("nmx", "nonmetallic extension", "nonmetallic extensions"),
    "MC": ("mc", "metal clad", "metalclad", "type mc"),   # "raceway or MC" names two methods: round six refuses it
    "AC": ("ac", "bx", "armored", "armored cable", "armor cable", "armor", "type ac", "ac bx"),
    "SE": ("se", "ser", "seu", "service entrance", "service entrance cable", "type se"),
    "TC": ("tc", "tc er", "tray cable", "type tc"),
    "TRAY": ("tray", "cable tray", "ladder", "ladder tray"),
    "BURIAL": ("direct burial", "burial", "buried", "db", "direct buried"),
    "AIR": ("free air", "freeair", "air"),
    "OVERHEAD": ("overhead", "open wire", "aerial", "messenger", "overhead open wire"),
    "RACEWAY": ("raceway", "conduit", "pipe", "tubing", "in raceway", "in a raceway", "in conduit", "in pipe",
                "wires in raceway", "wires in a raceway", "conductors in raceway", "conductors in a raceway"),
}
# Words that say something about the run but name no method: kept, never matched as a method.
_SCHEDULE = {"40": 40, "80": 80, "sch40": 40, "sch80": 80, "sched40": 40, "sched80": 80, "schedule40": 40,
             "schedule80": 80, "pvc40": 40, "pvc80": 80}
_SCHEDULE_WORDS = ("sch", "sched", "schedule")
_COATED = ("coated", "pvc coated", "plastic coated", "coating", "coat", "pvc coating", "pvc jacket", "jacket",
           "with pvc jacket", "with a pvc jacket", "ocal", "robroy", "plasti bond", "plastibond", "permacote",
           "korkap")
_INSULATION = {"in insulation": True, "in thermal insulation": True, "through insulation": True,
               "through thermal insulation": True, "not in insulation": False, "not in thermal insulation": False,
               "out of insulation": False, "out of thermal insulation": False}
_FILLER = ("a", "the", "in", "of", "type", "wire", "wires", "conductors", "conductor", "thhn", "thwn",
           "xhhw", "thhn thwn", "concrete", "indoors", "outdoors", "inside", "outside", "exposed", "concealed",
           "wet", "dry", "location", "slab", "underground", "and", "with", "run")


@dataclass
class Method:
    kind: str            # one of LABELS
    label: str           # plain words for the answer
    schedule: int = 0    # 40 or 80 for PVC when said
    coated: bool = False
    in_insulation: object = None   # True, False, or None (AC cable through thermal insulation)
    burial: bool = False           # a direct-burial word came with another method ("UF direct burial")
    said: str = ""


def _norm(text: str) -> list:
    t = str(text).strip().lower().replace("aluminium", "aluminum")
    t = re.sub(r"[^a-z0-9]+", " ", t)
    t = re.sub(r"([a-z])(\d)", r"\1 \2", t)          # "PVC40" is "PVC" and "40"
    t = re.sub(r"(\d)([a-z])", r"\1 \2", t)
    return t.split()


def _squash(words) -> str:
    return "".join(words)


_INDEX = {}
for _kind, _ps in _PHRASES.items():
    for _p in _ps:
        _INDEX[_squash(_p.split())] = ("kind", _kind)
for _p, _v in _INSULATION.items():
    _INDEX[_squash(_p.split())] = ("insulation", _v)
for _p in _COATED:
    _INDEX[_squash(_p.split())] = ("coated", True)
for _p, _v in _SCHEDULE.items():
    _INDEX[_p] = ("schedule", _v)
for _p in _SCHEDULE_WORDS:
    _INDEX[_p] = ("filler", None)
for _p in _FILLER:
    _INDEX.setdefault(_squash(_p.split()), ("filler", None))
# combined squashed forms the calculators were given before ("accablethroughinsulation", "thhninconduit")
for _p, _v in _INSULATION.items():
    for _a in ("ac", "ac cable", "bx", "armored cable"):
        _INDEX.setdefault(_squash((_a + " " + _p).split()), ("kind+insulation", ("AC", _v)))
for _a in ("thhn", "thhn thwn", "wires", "conductors"):
    for _b in ("in conduit", "in raceway", "in a raceway", "in pipe"):
        _INDEX.setdefault(_squash((_a + " " + _b).split()), ("kind", "RACEWAY"))
# A bare material word is not a method name, so it takes no "cable" or "conduit" tail of its own: "plastic cable"
# is refused, and "plastic conduit" is read below as the material with a conduit word, which agree.
MATERIAL_WORDS = ("pvc", "plastic", "nonmetallic", "non metallic", "steel", "aluminum", "aluminium", "fiberglass",
                  "galvanized", "galv", "metal", "metallic")
_MATERIAL_SQUASHED = {_squash(w.split()) for w in MATERIAL_WORDS}
for _kind, _ps in list(_PHRASES.items()):
    for _p in _ps:
        if _p in MATERIAL_WORDS or _kind in ("RACEWAY", "WIREWAY"):
            continue
        for _tail in ("cable", "conduit"):
            _INDEX.setdefault(_squash(_p.split()) + _tail, ("kind", _kind))
_INDEX["cable"] = ("cableword", None)

VOCABULARY = ", ".join(sorted({ps[0] if len(ps[0]) > 3 else ps[0].upper() for ps in _PHRASES.values() if ps}
                              | {"PVC schedule 40", "PVC schedule 80", "MC", "AC", "NM", "UF", "SE", "TC"}))


MATERIAL_ONLY = {"galvanized", "galv", "plastic", "steel", "metal", "metallic", "aluminum", "nonmetallic",
                 "fiberglass"}


def refuse(raw, key="conduit"):
    words = set(_norm(raw))
    if words & MATERIAL_ONLY:
        raise ValueError(f"Input '{key}' is {raw!r}. That names a material or a finish, not a raceway: EMT is "
                         "galvanized steel too, and ENT is plastic. Ask which raceway it is: EMT, IMC, or rigid (RMC) "
                         "in steel; PVC schedule 40 or 80, ENT, HDPE, or fiberglass (RTRC) in plastic; or aluminum "
                         "conduit.")
    raise ValueError(f"Input '{key}' is {raw!r}, and that is not a raceway or cable word this pack reads. It reads: "
                     f"{VOCABULARY}, each also followed by \"cable\" or \"conduit\". Ask the user which it is.")


ALTERNATIVE_WORDS = re.compile(r"(?i)\b(?:or|either|maybe|probably)\b")


def refuse_alternatives(raw, key="conduit") -> None:
    """Round six: a method given as alternatives ("NM-B or THWN-2", a list) is a question. The calculators that
    take a raceway or cable word work one method at a time, so they refuse alternatives by name, in every place,
    Chicago included, and never silently take one of them."""
    if isinstance(raw, (list, tuple)) or (raw is not None and ALTERNATIVE_WORDS.search(str(raw))):
        raise ValueError(f"Input '{key}' is {raw!r}, which names more than one wiring method. This calculator works "
                         "one method at a time: ask which it is, and run each one if the user is not sure.")


def resolve(raw, key="conduit") -> Method:
    """The one reading of a raceway or cable word. Refuses a word it does not know, with the vocabulary."""
    refuse_alternatives(raw, key)
    if raw is None or str(raw).strip() == "":
        raise ValueError(f"Missing input: {key}. Ask the user what the wire runs in.")
    words = _norm(raw)
    # A schedule says which PVC; it is taken out first, so "PVC schedule 40 conduit" reads as "PVC conduit" + 40.
    sched_words = []
    keep = []
    for w in words:
        if w in ("40", "80"):
            sched_words.append(int(w))
        elif w in _SCHEDULE_WORDS:
            continue
        else:
            keep.append(w)
    words = keep
    kinds, schedule, coated, insul, schedules, cable_word, from_material = [], 0, False, None, set(), False, False
    for v in sched_words:
        schedule = v
        schedules.add(v)
    i = 0
    while i < len(words):
        hit = None
        for j in range(len(words), i, -1):
            found = _INDEX.get(_squash(words[i:j]))
            if found:
                hit = (j, found)
                break
        if hit is None:
            refuse(raw, key)
        j, (what, val) = hit
        if what == "kind":
            kinds.append(val)
            if _squash(words[i:j]) in _MATERIAL_SQUASHED:
                from_material = True
        elif what == "kind+insulation":
            kinds.append(val[0])
            insul = val[1]
        elif what == "schedule":
            schedule = val
            schedules.add(val)
        elif what == "coated":
            coated = True
        elif what == "insulation":
            insul = val
        elif what == "cableword":
            cable_word = True
        i = j
    # Every word is accounted for by the entry that matched it; nothing is merged here. A combination a person says
    # ("rigid PVC", "PVC-coated rigid", "rigid aluminum") is an entry of its own. "Conduit", "pipe" and "raceway"
    # say nothing more next to a named method; a direct-burial or free-air word with a cable says where it runs.
    specific = [k for k in dict.fromkeys(kinds) if k not in ("RACEWAY",)]
    # A kind word is never dropped: "conduit", "pipe", "raceway" or "tubing" goes only with a raceway, and "cable"
    # only with a cable. Anything else is refused, never read as the other word's kind. (Round-nine ruling.)
    if ("RACEWAY" in kinds or cable_word) and from_material:
        refuse(raw, key)               # a material word with a kind word that are not an entry together
    if ("RACEWAY" in kinds and specific and any(k not in RACEWAY_KINDS + ("BURIAL", "AIR", "OVERHEAD")
                                                 for k in specific)):
        raise ValueError(f"Input '{key}' is {raw!r}: a conduit or raceway word with "
                         f"{', '.join(LABELS[k] for k in specific)}, which is not a conduit. Ask the user which it is.")
    if cable_word and specific and any(k not in CABLE_KINDS + ("BURIAL", "AIR", "OVERHEAD") for k in specific):
        raise ValueError(f"Input '{key}' is {raw!r}: the word cable with "
                         f"{', '.join(LABELS[k] for k in specific)}, which is not a cable. Ask the user which it is.")
    burial = "BURIAL" in specific and len(specific) > 1
    if burial or ({"AIR", "OVERHEAD"} & set(specific) and len(specific) > 1):
        specific = [k for k in specific if k not in ("BURIAL", "AIR", "OVERHEAD")] or specific
    if coated and (not specific or any(k not in ("RMC", "IMC", "EMT", "STEEL") for k in specific)):
        raise ValueError(f"{str(raw).strip()!r} is coated pipe, and the coating goes on rigid, IMC, or EMT. Ask what is "
                         "under the coating, and pass it like 'PVC-coated rigid'.")
    if len(schedules) > 1:
        raise ValueError(f"Input '{key}' is {raw!r}, which names both schedule 40 and schedule 80. Ask which it is.")
    if schedule and specific == ["NONMETALLIC"]:                 # "nonmetallic schedule 40" is PVC
        specific = ["PVC"]
    if schedule and specific and specific != ["PVC"]:
        raise ValueError(f"Input '{key}' is {raw!r}. A schedule belongs to PVC conduit only, and this names "
                         f"{', '.join(LABELS[k] for k in specific)}. Ask the user which pipe it is.")
    if schedule and not specific:
        specific = ["PVC"]
    if specific == ["WIREWAY"]:              # "wireway" with no type is the generic word it has been
        specific = []
        kinds.append("RACEWAY")
    if not specific:
        if "RACEWAY" in kinds:
            specific = ["RACEWAY"]
        elif cable_word or {"wire", "wires"} & set(words):
            raise ValueError(f"Input '{key}' is {raw!r}. Ask the user what kind of cable: MC, AC, NM-B (Romex), UF, "
                             "tray cable, or wire in a pipe. NM and UF are held to the 60 C column, so it matters.")
        else:
            refuse(raw, key)
    if len(specific) > 1:
        raise ValueError(f"Input '{key}' is {raw!r}, which names more than one wiring method "
                         f"({', '.join(LABELS[k] for k in specific)}). Ask the user which one this run is.")
    kind = specific[0]
    return Method(kind=kind, label=LABELS[kind], schedule=schedule if kind == "PVC" else 0,
                  coated=coated and kind in ("RMC", "IMC", "EMT", "STEEL"), in_insulation=insul, burial=burial, said=str(raw).strip())


def pipe_name(m: Method) -> str:
    """The spelling tables.conduit_kind reads for a resolved pipe: the fill, weight and bend tables key on it."""
    if m.kind == "PVC":
        return f"PVC{m.schedule}" if m.schedule else "PVC"
    return {"STEEL": "RMC", "RMC": "RMC", "EMT": "EMT", "IMC": "IMC", "ALCONDUIT": "aluminum conduit",
            "RTRC": "RTRC", "HDPE": "HDPE", "NONMETALLIC": "nonmetallic", "ENT": "ENT"}.get(m.kind, m.kind)


def table_kind(m: Method) -> str:
    """The fill and bend table's pipe kind for a resolved Method, keyed by tables.conduit_kind. "Steel" with no
    raceway named is a column word for impedance, never a pipe: EMT, IMC and rigid differ inside."""
    from . import tables
    if m.kind == "STEEL":
        refuse(m.said)
    return tables.conduit_kind(pipe_name(m))


def pipe_kind(raw, key="conduit_type") -> str:
    """The fill and bend table's pipe kind for a word: resolved here, then keyed by tables.conduit_kind."""
    return table_kind(resolve(raw, key))


def try_method(raw):
    """The Method, or None when the word is not in the vocabulary."""
    try:
        return resolve(raw)
    except ValueError:
        return None


def try_kind(raw):
    """The kind, or None when the word is not in the vocabulary. For the town check, which never refuses."""
    try:
        return resolve(raw).kind
    except ValueError:
        return None
