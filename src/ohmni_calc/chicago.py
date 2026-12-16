"""The City of Chicago's amendments to the 2017 NEC, as far as this pack's calculators reach.

Source: Municipal Code of Chicago, Title 14E, Electrical Code (American Legal Publishing online edition, read
2026-11-20). 14E-1-010 adopts NFPA 70, 2017 edition, "except as modified by the specific provisions of this title".
Chicago prints each amendment in full and is silent where the NEC stands, so what is not listed here is the 2017 NEC
unchanged. Nobody has checked these entries against the printed code: they are flagged unverified, as are the pack's
other non-NEC tables (only the 56 NEC tables are signed, in verified.json and verified_2023.json). The suburbs adopt
their own codes; this is the City of Chicago only.

A run is a Chicago run when its inputs carry "jurisdiction": "chicago". The core sets that for the length of the
run; a calculator asks `chicago.on()`.
"""
import re

from . import tables

_ON = False
_NAMES = ("chicago", "city of chicago", "chicago il", "chicago, il", "chi", "cook county chicago")
_NEC = ("nec", "nec 2017", "2017", "2017 nec", "nec 2023", "2023", "2023 nec", "none", "national", "")

CODE_USED = "2017 NEC with the City of Chicago's amendments (Municipal Code Title 14E). Suburbs differ."
NO_CHANGE = "Chicago adopts the code sections this calculation uses without change."
NOT_CHECKED = ("Only the Chicago amendments that reach this pack's arithmetic and wiring-method words are applied. Not "
               "checked: services and service entrances (Article 230), outside wiring (225), wiring in plenums and "
               "air spaces (300.22), special-service switchboard construction (408.11), tray cable (336), the protection of conductors where they enter a building from underground (300.5), the branch-circuit rules for SE cable (338.10), dwellings "
               "(Chicago's Articles 560 and 570), temporary wiring (590), fire pumps, emergency systems (700 is "
               "replaced in Chicago), and Chapters 5 through 8.")
SERVICE_MAX_A, DISCONNECT_MAX_A, SEQUENCE_SUM_MAX_A, SPECIAL_SERVICE_OVER_A = 4000.0, 3000.0, 5000.0, 1200.0


def read(value) -> bool:
    """True for Chicago, False for the plain NEC (2023 by default, or 2017). Anything else is refused by name."""
    if value is None:
        return False
    text = re.sub(r"\s+", " ", str(value).strip().lower())
    if text in _NAMES:
        return True
    if text in _NEC:
        return False
    raise ValueError(f"jurisdiction is {value!r}. This pack knows the NEC (2023 by default, or 2017), and the City of "
                     "Chicago's amendments to the 2017 NEC: give \"chicago\" or leave it off. A suburb has its own code and is not keyed here.")


def set_on(flag: bool) -> None:
    global _ON
    _ON = bool(flag)


def on() -> bool:
    return _ON


tables.TABLES.setdefault("chicago_adoption", {
    "basis": "rule",
    "believed_to_match": "Chicago 14E-1-010: NFPA 70, 2017 edition, adopted by reference except as modified by "
                         "Title 14E",
    "values": {"edition": 2017},
})
tables.TABLES.setdefault("chicago_bundling", {
    "basis": "rule",
    "believed_to_match": "Chicago 14E-3-310: 310.15(B)(3)(a) as amended. No more than nine current-carrying "
                         "conductors in a raceway other than nipples; the table has two rows only",
    "columns": ["from", "to", "factor"],
    "values": {"4-6": [4, 6, 0.80], "7-9": [7, 9, 0.70], "most in a raceway other than a nipple": 9},
})
tables.TABLES.setdefault("chicago_voltage_drop", {
    "basis": "rule",
    "believed_to_match": "Chicago 14E-2-210 and 14E-2-215: 210.19(A) and 215.2(A)(1)(b) as amended. Voltage drop is "
                         "code text: 3 percent at the farthest outlet on a branch circuit or a feeder, 5 percent "
                         "total on feeders and branch circuits together",
    "values": {"branch circuit or feeder, percent": 3.0, "feeder and branch circuit together, percent": 5.0},
})
tables.TABLES.setdefault("chicago_wiring_methods", {
    "basis": "rule",
    "believed_to_match": "Chicago 14E-3-320, -330, -334, -338, -340, -352, -355, -356, -362: uses permitted as "
                         "amended, and articles not adopted",
    "values": {
        "NM": "not allowed, except temporary wiring (590.4(B) and (C)) and limited extensions to knob-and-tube in "
              "existing dwelling units in buildings of three stories or less (334.10 and 334.12 as amended)",
        "UF": "not allowed for ordinary wiring inside a building. Allowed underground and direct buried, as "
              "single-conductor cable installed with the rest of its circuit (300.3), for solar PV (690.31), and as "
              "the leads of heating cable (424.43) (340.10 as amended)",
        "MC": "limited: branch circuits fished into existing finished walls, floors or hard surface ceilings, 25 ft "
              "or less between boxes; exposed only in lengths of 6 ft or less at terminations, in attics that are "
              "not habitable, or below basement joists to a cabinet or box (330.10 and 330.12 as amended). Chicago's "
              "own Article 570 allows more in existing dwellings of four stories or less; that is not checked here",
        "AC": "limited: branch circuits fished into existing finished walls, floors or hard surface ceilings, 25 ft "
              "or less between boxes; exposed only in lengths of 6 ft or less at terminations, in attics that are "
              "not habitable, or below basement joists to a cabinet or box (320.10 and 320.12 as amended)",
        "SE": "limited: existing residential buildings of three dwelling units or fewer, as service-entrance "
              "conductors and for ranges, water heaters and clothes dryers (338.10 and 338.12 as amended)",
        "PVC": "limited: underground, in cinder fill, where corrosive, in wet locations such as dairies and "
               "laundries, and to support conduit bodies (352.10 as amended, and 352.12(F)). Not for general use "
               "above ground in a building",
        "RTRC": "limited to the same uses as PVC (355.10 as amended)",
        "ENT": "not adopted (Article 362)",
        "SNR": "not adopted: surface nonmetallic raceway (Article 388)",
        "NMW": "not adopted: nonmetallic wireway (Article 378)",
        "NMX": "not adopted: nonmetallic extensions (Article 382)",
        "TRAY": "limited: for metal cable tray check 392.10(A). For power over 50 V, the "
                "listed methods include EMT, IMC, rigid metal conduit, Type MI, and factory-assembled multiconductor "
                "power cable specifically approved for tray installation (392.10 and 392.12 as amended)",
        "LFNC": "not adopted (Article 356)",
        "FMC": "limited: to connect motors and recessed luminaires, 25 ft or less fished into existing finished "
               "construction, and for flexibility at the end of a conduit run; not over 6 ft otherwise (348.10 and "
               "348.12 as amended)",
        "LFMC": "limited: to connect motors and recessed luminaires in a ceiling that is not a plenum, 6 ft or less "
                "fished into existing finished construction, and for flexibility at the end of a conduit run; not "
                "underground or in poured concrete (350.10 and 350.12 as amended)",
        "EMT": "allowed; not for enclosing service-entrance conductors (14E-3-358)",
        "IMC": "allowed, no change (Article 342)",
        "RMC": "allowed, no change (Article 344)",
    },
})
tables.TABLES.setdefault("chicago_added_requirements", {
    "basis": "rule",
    "believed_to_match": "Chicago 14E-4-450, 14E-1-110, 14E-2-215, 14E-3-368, 14E-1-100, 14E-4-408",
    "values": {
        "transformer": "A transformer, other than a Class 2 or Class 3 one, needs a lockable disconnect for its "
                       "primary in sight of it: visible, not more than 50 ft away, and as close as practicable "
                       "(450.14 as amended, and Chicago's definition of in sight)",
        "added load": "Adding a load the installation was not originally approved for means the installer has to "
                      "bring the existing installation up to what applies to it as modified. Installers of a load, "
                      "generating device or energy storage system are responsible "
                      "for the adequacy of the service afterward (110.12(D), added by Chicago)",
        "plans": "Chicago wants plans before a permit for, among other cases, a new or replacement service or "
                 "feeder of 400 A or more, or over 240 V to ground, with load calculations and the available fault "
                 "current and withstand ratings (215.5 as amended)",
        "service size": "Chicago limits any switchboard, switchgear or AC service to 4,000 A, and any one service "
                        "disconnect to 3,000 A; on a sequence service of up to six disconnects their sum may not "
                        "exceed 5,000 A. Over 4,000 A takes two or more services (408.11(J), added by Chicago)",
        "special service": "A service switchboard with a single disconnect framed over 1,200 A, or a sequence "
                           "service whose frames add to over 1,200 A, is a special service: the builder's drawings "
                           "go to the utility, which stamps them with the available fault current, and then to the "
                           "authority having jurisdiction. The manufacturer needs that authority’s approval before "
                           "delivery or installation (408.11(B), added by Chicago). Use that stamped fault "
                           "current",
        "busway": "Busway where a sprinkler would wet it has to be listed weatherproof or raintight (368.12(F), "
                  "added by Chicago)",
    },
})

_KINDS = (
    ("NM", r"\bnm\b|\bnm-?b\b|\bnmc\b|\bnms\b|romex|non-?metallic[\s-]*sheathed"),
    ("UF", r"\buf\b|\buf-?b\b|underground feeder"),
    ("MC", r"\bmc\b|metal[\s-]*clad"),
    ("AC", r"\bac cable\b|\bbx\b|armored cable|\btype ac\b"),
    ("SE", r"\bse\b|\bser\b|\bseu\b|\bse cable\b|service[\s-]*entrance cable"),
    ("SNR", r"surface non-?metallic|non-?metallic surface|plastic (surface )?raceway|plastic wiremold"),
    ("NMW", r"non-?metallic wireway|plastic wireway"),
    ("NMX", r"non-?metallic extension"),
    ("TRAY", r"cable tray|\btray\b"),
    ("ENT", r"\bent\b|smurf|electrical nonmetallic tubing"),
    ("LFNC", r"\blfnc\b|liquid[\s-]*tight flexible non"),
    ("RTRC", r"\brtrc\b|fiberglass conduit"),
    ("PVC", r"\bpvc|schedule\s*(40|80)|sch\.?\s*(40|80)"),
    ("LFMC", r"\blfmc\b|seal[\s-]*tite|liquid[\s-]*tight"),
    ("FMC", r"\bfmc\b|\bgreenfield\b|flexible metal conduit|\bflex\b|flexible conduit|\bflexible\b"),
    ("EMT", r"\bemt\b|thin[\s-]*wall"),
    ("IMC", r"\bimc\b|intermediate"),
    ("RMC", r"\brmc\b|\brigid\b|\bgrc\b|galvanized rigid"),
)


def method(word):
    """What Chicago does with a wiring method named in words: (kind, status, text). Status is "not allowed",
    "limited", "allowed", or None when the word names nothing Chicago amends. Always None off a Chicago run."""
    if not _ON or word is None:
        return None, None, ""
    text = str(word).strip().lower()
    # Coated rigid is rigid conduit with a jacket, not PVC conduit.
    if re.search(r"coated|\bocal\b|plasti[\s-]*bond|robroy", text):
        text = re.sub(r"pvc[\s-]*coated|pvc", " ", text) + " rigid"
    for kind, pat in _KINDS:
        if re.search(pat, text):
            said = tables.TABLES["chicago_wiring_methods"]["values"][kind]
            status = ("not allowed" if said.startswith("not a") else "limited" if said.startswith("limited")
                      else "allowed")
            return kind, status, said
    return None, None, ""


def requirement(key: str) -> str:
    return tables.TABLES["chicago_added_requirements"]["values"][key]


def generic_check(r, word, where: str = "") -> None:
    """Round five: a word that covers more than one article ("steel", "rigid nonmetallic", "raceway", "conduit")
    on a Chicago run. Clean only when Chicago treats every article it could mean alike and allows them; otherwise
    MARGINAL on "Wiring method in Chicago", asking which raceway. One shared call for every calculator that keeps
    such a word as a column."""
    if not _ON or word in (None, ""):
        return
    from . import local_codes, methods
    kind = methods.try_kind(word)
    if kind not in local_codes.GENERIC_KINDS:
        return
    vals = tables.TABLES["chicago_wiring_methods"]["values"]
    could = local_codes.GENERIC_KINDS[kind]
    short = [k for k in could if k not in vals or not vals[k].startswith("allowed")]
    if not short:
        return
    r.use_table("chicago_wiring_methods")
    names = ", ".join(local_codes.KIND_NAMES.get(k, k) for k in could)
    r.check("Wiring method in Chicago", True, f"MARGINAL. Which raceway is it{where}: {names}? \"{str(word).strip()}\" "
            "could be any of them, and Chicago does not treat them alike: "
            + " ".join(f"{local_codes.KIND_NAMES.get(k, k)} is "
                       + (f"{vals[k]}." if k in vals else "not keyed for Chicago in this pack.") for k in short))
