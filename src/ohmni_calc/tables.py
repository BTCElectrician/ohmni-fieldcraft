"""Ohmni tables.

Three kinds of numbers live here, and they are not the same thing.

  physics   Computed in this file from a formula. Wire area from the gauge
            formula, resistance from resistivity, weight from density,
            temperature correction from the square-root equation, bend shrink
            from trigonometry. Nobody owns these. Change the formula, the
            table changes.

  product   Measured facts about a manufactured thing: the inside diameter of
            3-inch EMT, the outside diameter of 500 kcmil THHN. They come from
            product standards and catalogs. Keyed in by hand.

  rule      A value the adopted code sets: an ampacity, a ground wire size for
            a breaker, a fill percentage. The number is a fact about the law
            where it is adopted, but it is the code's number, not ours, and it
            changes by edition and by city. Keyed in by hand, tagged with the
            edition it is believed to match.

Every NEC table in the pack (56 of them) is kept for two editions. The 2017
values are the ones registered below and in the calculator modules; nec2023.py
holds the 2023 citation for each and the values where the 2023 page prints a
different number. `use_edition(2023)` lays the 2023 entries over the 2017 ones and
`use_edition(2017)` puts the 2017 ones back. A run picks its edition from the job
(see edition_policy.table_edition): NEC 2023 by default, NEC 2017 where the job's
city is still on 2017. `verified.json` signs each table against the printed
2017 NEC and `verified_2023.json` against the printed 2023 NEC, cell by cell, on
the dates they name, and the worksheet says which. Every other table (maker's data, IEEE figures, this pack's own
lines, local codes) is not checked against a printed code, and every worksheet
that uses one prints a warning. A table whose values change after it was signed
falls back to unchecked, because its hash no longer matches. `python3 -m ohmni_calc check-sheet` prints the sheet to check from.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import threading
from collections.abc import MutableMapping
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path

EDITIONS = (2017, 2023)
DEFAULT_EDITION = 2023
EDITION = ("NEC 2023 by default; NEC 2017 where the job's city is still on 2017 (the City of Chicago, whose "
           "amendments in Municipal Code Title 14E are applied on a run that gives jurisdiction chicago, see "
           "chicago.py; Naperville before April 1, 2026; Glen Ellyn and Itasca).")
_VERIFIED_FILES = {2017: Path(__file__).with_name("verified.json"),
                   2023: Path(__file__).with_name("verified_2023.json")}
_VERIFIED_FILE = _VERIFIED_FILES[2017]
# The edition a run reads is per run, not global: a ContextVar, so one thread or caller (a 2017 check sheet, a
# Chicago run) never changes what another one reads. A new thread starts on the default edition.
_EDITION: ContextVar[int] = ContextVar("ohmni_calc_nec_edition", default=DEFAULT_EDITION)
_GONE = object()   # a 2023 entry deleted while the 2017 one stays


class _EditionTables(MutableMapping):
    """TABLES: every table is registered once with its 2017 entry. Read under NEC 2023, a table that
    nec2023.CHANGES names is the 2017 entry with the 2023 change laid over it (built once and kept, so the same
    object comes back every time). Which edition a read sees is the caller's own (_EDITION), never a shared switch.

    Writes: a new name registers the 2017 entry. Replacing or deleting an existing table that 2023 changes touches
    only the edition being read; any other table is one entry for both editions."""

    def __init__(self, registered: dict):
        self._reg = registered          # name -> the registered (2017) entry
        self._set23: dict = {}          # name -> a 2023 entry written directly (or _GONE)
        self._made23: dict = {}         # name -> (2017 entry it was built from, the 2023 entry)
        self._lock = threading.Lock()

    @staticmethod
    def _changed(name) -> dict | None:
        return _changes().get(name)

    def entry(self, name, edition: int):
        if edition == 2023 and name in self._set23:
            got = self._set23[name]
            if got is _GONE:
                raise KeyError(name)
            return got
        base = self._reg[name]
        change = self._changed(name) if edition == 2023 else None
        if not change:
            return base
        with self._lock:
            made = self._made23.get(name)
            if made is None or made[0] is not base:
                made = (base, {**base, **change})
                self._made23[name] = made
            return made[1]

    def __getitem__(self, name):
        return self.entry(name, _EDITION.get())

    def __setitem__(self, name, value):
        if name in self._reg and _EDITION.get() == 2023 and self._changed(name):
            self._set23[name] = value
        else:
            self._reg[name] = value
            if _EDITION.get() == 2017 or not self._changed(name):
                self._set23.pop(name, None)

    def __delitem__(self, name):
        if name not in self:
            raise KeyError(name)
        if name in self._reg and _EDITION.get() == 2023 and self._changed(name):
            self._set23[name] = _GONE
        else:
            self._reg.pop(name, None)
            self._set23.pop(name, None)
            self._made23.pop(name, None)

    def _names(self, edition: int) -> list:
        if edition != 2023:
            return list(self._reg)
        gone = {k for k, v in self._set23.items() if v is _GONE}
        extra = [k for k, v in self._set23.items() if v is not _GONE and k not in self._reg]
        return [k for k in self._reg if k not in gone] + extra

    def __iter__(self):
        return iter(self._names(_EDITION.get()))

    def __len__(self):
        return len(self._names(_EDITION.get()))

    def __contains__(self, name):
        try:
            self[name]
        except KeyError:
            return False
        return True

# ---------------------------------------------------------------- sizes
AWG_SIZES = ["14", "12", "10", "8", "6", "4", "3", "2", "1", "1/0", "2/0", "3/0", "4/0"]
KCMIL_SIZES = ["250", "300", "350", "400", "500", "600", "700", "750", "800", "900", "1000"]
SIZES = AWG_SIZES + KCMIL_SIZES
_AWG_NUM = {"1/0": 0, "2/0": -1, "3/0": -2, "4/0": -3}


_OUGHTS = {"0": "1/0", "00": "2/0", "000": "3/0", "0000": "4/0", "1/0": "1/0", "2/0": "2/0", "3/0": "3/0",
           "4/0": "4/0"}


def norm_wire_size(size) -> str:
    """The pack's name for a wire size from however the user wrote it: '#12', '12 AWG', '500 MCM', '350 kcmil', '000'.
    A spelling it does not know comes back unchanged, and the lookup that uses it then refuses it by name."""
    t = str(size).strip().upper()
    for word in ("KCMIL", "MCM", "AWG", "NO.", "NUMBER", "#"):
        t = t.replace(word, "")
    t = t.replace(" ", "")
    if re.fullmatch(r"[1-4]-0", t):          # "3-0" the way some write 3/0
        t = t.replace("-", "/")
    if t in _OUGHTS:
        return _OUGHTS[t]
    if re.fullmatch(r"\d+(\.0+)?", t):
        t = str(int(float(t)))
    # every plain AWG number and kcmil size comes back bare, so "#18" and "12 AWG" read wherever they land
    return t if t in SIZES or (t.isdigit() and (int(t) >= 250 or 1 <= int(t) <= 40)) else str(size).strip()


def norm_trade_size(size) -> str:
    """The pack's name for a conduit trade size: '1 1/4', '1.25', '1-1/4 in' all become '1-1/4'."""
    t = str(size).strip().lower().replace("\u00bd", " 1/2").replace("\u00bc", " 1/4").replace("\u00be", " 3/4")
    t = t.replace('"', "").replace("inches", "").replace("inch", "").replace("in.", "")
    t = t.replace("in", "").strip()
    t = re.sub(r"\s+", " ", t).replace(" ", "-")
    decimals = {"0.5": "1/2", ".5": "1/2", "0.75": "3/4", ".75": "3/4", "1.0": "1", "1.25": "1-1/4", "1.5": "1-1/2",
                "2.0": "2", "2.5": "2-1/2", "3.0": "3", "3.5": "3-1/2", "4.0": "4", "5.0": "5", "6.0": "6"}
    return decimals.get(t, t)


def cmil(size: str) -> float:
    """Circular mils. Physics: the AWG formula, or the kcmil name itself."""
    size = norm_wire_size(size)
    if size in KCMIL_SIZES or (size.isdigit() and int(size) >= 250):
        return float(size) * 1000.0
    n = _AWG_NUM.get(size)
    if n is None:
        if not size.isdigit() or not 1 <= int(size) <= 40:
            raise ValueError(f"Wire size {size!r} is not one I know. Say it like 12, 4, 1/0, 4/0, 250, or 500. "
                             "Ask the user.")
        n = int(size)
    d_mil = 5.0 * 92.0 ** ((36 - n) / 39.0)
    return d_mil ** 2


def code_cmil(size: str) -> float:
    """Circular mils as Chapter 9 Table 8 prints them, for rules the code states in circular mils."""
    key = norm_wire_size(size)
    printed = TABLES["conductor_cmil"]["values"].get(key)
    return float(printed) if printed is not None else cmil(key)


def size_index(size: str) -> int:
    key = norm_wire_size(size)
    if key not in SIZES:
        raise ValueError(f"Wire size {size!r} is not in this pack's tables. It has 14 through 4/0 and 250 through "
                         "1000 kcmil. Ask the user.")
    return SIZES.index(key)


def next_size_up(size: str, steps: int = 1) -> str:
    i = min(size_index(size) + steps, len(SIZES) - 1)
    return SIZES[i]


# ---------------------------------------------------------------- physics
RESISTIVITY_20C = {"cu": 10.371, "al": 17.002}   # ohm-cmil per foot at 20 C
TEMP_COEFF_20C = {"cu": 0.00393, "al": 0.00403}  # per degree C, referred to 20 C
STRAND_FACTOR = 1.02                              # stranded conductors run about 2 percent longer
DENSITY_LB_PER_CMIL_FT = {"cu": 3.027e-6, "al": 0.9203e-6}


def mat(material: str) -> str:
    """'cu' or 'al' from however the user said it: cu, copper, CU, al, aluminum, aluminium."""
    m = " ".join(str(material).strip().lower().replace("-", " ").replace("_", " ").split())
    if m in ("cu", "copper", "c"):
        return "cu"
    if m in ("al", "aluminum", "aluminium", "alum", "a"):
        return "al"
    if "clad" in m or m in ("cca", "ccal"):
        raise ValueError("Copper-clad aluminum is not in these tables. Its ampacity is the aluminum column, "
                         "not the copper one. Ask the user if they want it run as aluminum, and say so.")
    raise ValueError(f"Material should be copper or aluminum, got {material!r}. Ask the user.")


def r_dc(material: str, size: str, temp_c: float = 75.0) -> float:
    """DC resistance, ohms per 1000 feet, stranded. Physics."""
    m = mat(material)
    rho = RESISTIVITY_20C[m] * (1 + TEMP_COEFF_20C[m] * (temp_c - 20.0))
    return rho * 1000.0 / cmil(size) * STRAND_FACTOR


def bare_weight_lb_per_ft(material: str, size: str) -> float:
    """Weight of the metal alone, pounds per foot, stranded. Physics."""
    return cmil(size) * DENSITY_LB_PER_CMIL_FT[mat(material)] * STRAND_FACTOR


def ambient_correction(ambient_c: float, insulation_c: float, base_c: float = 30.0) -> float:
    """Ampacity correction for ambient temperature. Physics: sqrt((Tc-Ta)/(Tc-Tbase))."""
    if ambient_c >= insulation_c:
        return 0.0
    return math.sqrt((insulation_c - ambient_c) / (insulation_c - base_c))


def offset_multiplier(angle_deg: float) -> float:
    """Distance between bend marks per inch of offset depth. Physics: cosecant."""
    return 1.0 / math.sin(math.radians(angle_deg))


def offset_shrink_per_inch(angle_deg: float) -> float:
    """How much the pipe shortens per inch of offset depth. Physics: tan(angle/2)."""
    return math.tan(math.radians(angle_deg) / 2.0)


# ---------------------------------------------------------------- keyed tables
_UNCHECKED = "unverified: not checked against a printed code"

_REGISTERED: dict[str, dict] = {
    "ampacity_cu": {
        "basis": "rule", "believed_to_match": "Table 310.15(B)(16), copper, 30 C ambient, 3 or fewer current-carrying conductors. The ** on #14, #12 and #10: see 240.4(D) for the largest breaker or fuse",
        "columns": ["60C", "75C", "90C"],
        "values": {
            "14": [15, 20, 25], "12": [20, 25, 30], "10": [30, 35, 40], "8": [40, 50, 55],
            "6": [55, 65, 75], "4": [70, 85, 95], "3": [85, 100, 115], "2": [95, 115, 130],
            "1": [110, 130, 145], "1/0": [125, 150, 170], "2/0": [145, 175, 195],
            "3/0": [165, 200, 225], "4/0": [195, 230, 260], "250": [215, 255, 290],
            "300": [240, 285, 320], "350": [260, 310, 350], "400": [280, 335, 380],
            "500": [320, 380, 430], "600": [350, 420, 475], "700": [385, 460, 520],
            "750": [400, 475, 535], "800": [410, 490, 555], "900": [435, 520, 585],
            "1000": [455, 545, 615]},
    },
    "ampacity_al": {
        "basis": "rule", "believed_to_match": "Table 310.15(B)(16), aluminum or copper-clad aluminum, 30 C ambient, 3 or fewer current-carrying conductors. The ** on #12 and #10: see 240.4(D) for the largest breaker or fuse",
        "columns": ["60C", "75C", "90C"],
        "values": {
            "12": [15, 20, 25], "10": [25, 30, 35], "8": [35, 40, 45], "6": [40, 50, 55],
            "4": [55, 65, 75], "3": [65, 75, 85], "2": [75, 90, 100], "1": [85, 100, 115],
            "1/0": [100, 120, 135], "2/0": [115, 135, 150], "3/0": [130, 155, 175],
            "4/0": [150, 180, 205], "250": [170, 205, 230], "300": [195, 230, 260],
            "350": [210, 250, 280], "400": [225, 270, 305], "500": [260, 310, 350],
            "600": [285, 340, 385], "700": [315, 375, 425], "750": [320, 385, 435],
            "800": [330, 395, 445], "900": [355, 425, 480], "1000": [375, 445, 500]},
    },
    "small_conductor_ocpd_limit": {
        "basis": "rule", "believed_to_match": "240.4(D), copper, #14 through #10. 18 AWG (7 A) and 16 AWG (10 A) are in 240.4(D)(1) and (2) with conditions, and are not keyed. 240.4(E) and (G) set other limits for some conductors and loads",
        "values": {"14": 15, "12": 20, "10": 30},
    },
    "small_conductor_ocpd_limit_al": {
        "basis": "rule", "believed_to_match": "240.4(D), aluminum and copper-clad aluminum",
        "values": {"12": 15, "10": 25},
    },
    "terminal_temperature_rule": {
        "basis": "rule", "believed_to_match": "110.14(C)(1)(a): circuits rated 100 A or less, or terminals marked for 14 AWG through 1 AWG, use the 60 C column unless the equipment is listed and identified for the higher rated conductors; a motor marked design letter B, C or D may use 75 C wire at its 75 C ampacity. 110.14(C)(1)(b): over 100 A, or terminals for wire larger than 1 AWG, 75 C",
        "values": {"sixty_c_at_or_under_amps": 100},
    },
    "standard_fuse_only_ratings": {
        "basis": "rule", "believed_to_match": "240.6(A): additional standard ampere ratings for fuses",
        "values": {"ratings": [1, 3, 6, 10, 601]},
    },
    "next_size_up_rule": {
        "basis": "rule", "believed_to_match": "240.4(B): the next standard device size up is allowed at or under this rating, when the conductors are not a branch circuit to more than one receptacle for cord-and-plug loads, and the ampacity is not itself a standard rating. Over 800 A, 240.4(C): the ampacity has to be at least the device",
        "values": {"limit_amps": 800},
    },
    "bundling_adjustment": {
        "basis": "rule", "believed_to_match": "Table 310.15(B)(3)(a), more than 3 current-carrying conductors. The count is every conductor in the raceway or cable, spares included, adjusted by 310.15(B)(5) and (6) for neutrals and grounds, and leaving out conductors that cannot be energized at the same time",
        "columns": ["from", "to", "factor"],
        "values": {"4-6": [4, 6, 0.80], "7-9": [7, 9, 0.70], "10-20": [10, 20, 0.50],
                   "21-30": [21, 30, 0.45], "31-40": [31, 40, 0.40], "41+": [41, 9999, 0.35]},
    },
    "standard_ocpd": {
        "basis": "rule", "believed_to_match": "240.6(A) standard ampere ratings",
        "values": {"ratings": [15, 20, 25, 30, 35, 40, 45, 50, 60, 70, 80, 90, 100, 110, 125, 150, 175,
                               200, 225, 250, 300, 350, 400, 450, 500, 600, 700, 800, 1000, 1200,
                               1600, 2000, 2500, 3000, 4000, 5000, 6000]},
    },
    "egc_cu": {
        "basis": "rule", "believed_to_match": "Table 250.122, copper equipment grounding conductor by the rating of the overcurrent device ahead of it, not exceeding the amps listed. It goes up with the phases when they are upsized (250.122(B)), and it may need to be larger than the table to clear a fault (250.4(A)(5))",
        "values": {"15": "14", "20": "12", "60": "10", "100": "8", "200": "6", "300": "4", "400": "3",
                   "500": "2", "600": "1", "800": "1/0", "1000": "2/0", "1200": "3/0", "1600": "4/0",
                   "2000": "250", "2500": "350", "3000": "400", "4000": "500", "5000": "700", "6000": "800"},
    },
    "egc_al": {
        "basis": "rule", "believed_to_match": "Table 250.122, aluminum or copper-clad aluminum equipment grounding conductor by overcurrent device rating; see 250.120 for where aluminum may be installed. It goes up with the phases when they are upsized (250.122(B))",
        "values": {"15": "12", "20": "10", "60": "8", "100": "6", "200": "4", "300": "2", "400": "1",
                   "500": "1/0", "600": "2/0", "800": "3/0", "1000": "4/0", "1200": "250", "1600": "350",
                   "2000": "400", "2500": "600", "3000": "600", "4000": "750", "5000": "1200", "6000": "1200"},
    },
    "gec_cu_national": {
        "basis": "rule", "believed_to_match": "Table 250.66 (national), keyed by the largest ungrounded service conductor or its equal area for parallel sets (Note 1); with no service conductors, size from the conductor the load would need (Note 2); it also covers derived conductors of a separately derived system. It is never more than 6 AWG copper to a rod, pipe or plate electrode (250.66(A)) or 4 AWG copper to a concrete-encased electrode (250.66(B)), whatever the table says. No calculator in this pack sizes the electrode conductor from it. CHICAGO REPLACES THIS TABLE. Do not use in Chicago until the Chicago table is keyed.",
        "columns": ["largest ungrounded copper service conductor, up to", "copper grounding electrode conductor"],
        "values": {"2": "8", "1/0": "6", "3/0": "4", "350": "2", "600": "1/0", "1100": "2/0", "over 1100": "3/0"},
    },
    "conduit_fill_limit": {
        "basis": "rule", "believed_to_match": "Chapter 9, Table 1, percent of raceway cross-section; Note 4: a nipple not over 24 in between boxes, cabinets and similar enclosures may be filled to 60 percent",
        "values": {"1 conductor": 53, "2 conductors": 31, "over 2 conductors": 40, "nipple 24 in or less": 60},
    },
    "box_volume_allowance": {
        "basis": "rule", "believed_to_match": "Table 314.16(B), volume allowance required per conductor, cubic inches. The double allowance for a device yoke and the single ones for clamps, fittings and grounds are in 314.16(B)(2) to (5), not this table",
        "values": {"18": 1.5, "16": 1.75, "14": 2.0, "12": 2.25, "10": 2.5, "8": 3.0, "6": 5.0},
    },
    "box_volume_standard": {
        "basis": "rule", "believed_to_match": "Table 314.16(A), metal boxes, cubic inches; 4 oct is the printed 4 in round or octagonal box. The 4 x 2-1/8 device boxes, masonry boxes and FS and FD bodies are not keyed",
        "values": {"4 sq x 1-1/4": 18.0, "4 sq x 1-1/2": 21.0, "4 sq x 2-1/8": 30.3,
                   "4-11/16 sq x 1-1/4": 25.5, "4-11/16 sq x 1-1/2": 29.5, "4-11/16 sq x 2-1/8": 42.0,
                   "4 oct x 1-1/4": 12.5, "4 oct x 1-1/2": 15.5, "4 oct x 2-1/8": 21.5,
                   "device 3x2x1-1/2": 7.5, "device 3x2x2": 10.0, "device 3x2x2-1/4": 10.5,
                   "device 3x2x2-1/2": 12.5, "device 3x2x2-3/4": 14.0, "device 3x2x3-1/2": 18.0},
    },
    "transformer_ocpd_percent": {
        "basis": "rule", "believed_to_match": "Table 450.3(B), 1000 V and less, percent of rated current. Note 1: the next higher standard rating is allowed only where the percent is 125; the 167, 300 and 250 figures are maximums. Note 2 (up to six secondary devices together) and Note 3 (transformers with coordinated thermal overload protection) are not worked here",
        "values": {"primary only, 9 A or more": 125, "primary only, 2 A to under 9 A": 167,
                   "primary only, under 2 A": 300, "primary with secondary protection": 250,
                   "secondary, 9 A or more": 125, "secondary, under 9 A": 167},
    },
    "motor_flc_3ph": {
        "basis": "rule", "believed_to_match": "Table 430.250, induction-type squirrel cage and wound rotor motors, full-load current in amps; the 115 V, 2300 V and synchronous columns are not keyed",
        "columns": ["200V", "208V", "230V", "460V", "575V"],
        "values": {"0.5": [2.5, 2.4, 2.2, 1.1, 0.9], "0.75": [3.7, 3.5, 3.2, 1.6, 1.3], "1": [4.8, 4.6, 4.2, 2.1, 1.7],
                   "1.5": [6.9, 6.6, 6.0, 3.0, 2.4], "2": [7.8, 7.5, 6.8, 3.4, 2.7], "3": [11.0, 10.6, 9.6, 4.8, 3.9],
                   "5": [17.5, 16.7, 15.2, 7.6, 6.1], "7.5": [25.3, 24.2, 22, 11, 9], "10": [32.2, 30.8, 28, 14, 11],
                   "15": [48.3, 46.2, 42, 21, 17], "20": [62.1, 59.4, 54, 27, 22], "25": [78.2, 74.8, 68, 34, 27],
                   "30": [92, 88, 80, 40, 32], "40": [120, 114, 104, 52, 41], "50": [150, 143, 130, 65, 52],
                   "60": [177, 169, 154, 77, 62], "75": [221, 211, 192, 96, 77], "100": [285, 273, 248, 124, 99],
                   "125": [359, 343, 312, 156, 125], "150": [414, 396, 360, 180, 144], "200": [552, 528, 480, 240, 192],
                   "250": [None, None, None, 302, 242], "300": [None, None, None, 361, 289],
                   "350": [None, None, None, 414, 336], "400": [None, None, None, 477, 382],
                   "450": [None, None, None, 515, 412], "500": [None, None, None, 590, 472]},
    },
    "motor_flc_1ph": {
        "basis": "rule", "believed_to_match": "Table 430.248, single-phase alternating-current motors, full-load current in amps. Rows by horsepower: 0.17 is 1/6, 0.25 is 1/4, 0.33 is 1/3",
        "columns": ["115V", "200V", "208V", "230V"],
        "values": {"0.17": [4.4, 2.5, 2.4, 2.2], "0.25": [5.8, 3.3, 3.2, 2.9], "0.33": [7.2, 4.1, 4.0, 3.6],
                   "0.5": [9.8, 5.6, 5.4, 4.9], "0.75": [13.8, 7.9, 7.6, 6.9], "1": [16, 9.2, 8.8, 8.0],
                   "1.5": [20, 11.5, 11.0, 10], "2": [24, 13.8, 13.2, 12], "3": [34, 19.6, 18.7, 17],
                   "5": [56, 32.2, 30.8, 28], "7.5": [80, 46.0, 44.0, 40], "10": [100, 57.5, 55.0, 50]},
    },
    "motor_lrc_1ph": {
        "basis": "rule", "believed_to_match": "Table 430.251(A), conversion table of single-phase locked-rotor currents for selection of disconnecting means and controllers as determined from horsepower and voltage rating, maximum locked-rotor current in amps",
        "columns": ["115V", "208V", "230V"],
        "values": {"0.5": [58.8, 32.5, 29.4], "0.75": [82.8, 45.8, 41.4], "1": [96, 53, 48], "1.5": [120, 66, 60],
                   "2": [144, 80, 72], "3": [204, 113, 102], "5": [336, 186, 168], "7.5": [480, 265, 240],
                   "10": [1000, 332, 300]},
    },
    "motor_lrc_3ph": {
        "basis": "rule", "believed_to_match": "Table 430.251(B), conversion table of polyphase design B, C, and D maximum locked-rotor currents for selection of disconnecting means and controllers as determined from horsepower and voltage rating and design letter, in amps. The 115 V column is not keyed. Design A motors are not limited to a maximum locked-rotor current (the table's footnote)",
        "columns": ["200V", "208V", "230V", "460V", "575V"],
        "values": {"0.5": [23, 22.1, 20, 10, 8], "0.75": [28.8, 27.6, 25, 12.5, 10], "1": [34.5, 33, 30, 15, 12],
                   "1.5": [46, 44, 40, 20, 16], "2": [57.5, 55, 50, 25, 20], "3": [73.6, 71, 64, 32, 25.6],
                   "5": [105.8, 102, 92, 46, 36.8], "7.5": [146, 140, 127, 63.5, 50.8],
                   "10": [186.3, 179, 162, 81, 64.8], "15": [267, 257, 232, 116, 93], "20": [334, 321, 290, 145, 116],
                   "25": [420, 404, 365, 183, 146], "30": [500, 481, 435, 218, 174], "40": [667, 641, 580, 290, 232],
                   "50": [834, 802, 725, 363, 290], "60": [1001, 962, 870, 435, 348],
                   "75": [1248, 1200, 1085, 543, 434], "100": [1668, 1603, 1450, 725, 580],
                   "125": [2087, 2007, 1815, 908, 726], "150": [2496, 2400, 2170, 1085, 868],
                   "200": [3335, 3207, 2900, 1450, 1160], "250": [None, None, None, 1825, 1460],
                   "300": [None, None, None, 2200, 1760], "350": [None, None, None, 2550, 2040],
                   "400": [None, None, None, 2900, 2320], "450": [None, None, None, 3250, 2600],
                   "500": [None, None, None, 3625, 2900]},
    },
    "bare_diameter_in": {
        "basis": "rule", "believed_to_match": "Chapter 9, Table 8, stranded conductors, overall diameter in inches (7 strands #14 to #2, 19 strands #1 to 4/0, 37 and 61 strands above). Note 3: compact and compressed stranding run about 9 and 3 percent smaller",
        "values": {"14": 0.073, "12": 0.092, "10": 0.116, "8": 0.146, "6": 0.184, "4": 0.232, "3": 0.260,
                   "2": 0.292, "1": 0.332, "1/0": 0.372, "2/0": 0.418, "3/0": 0.470, "4/0": 0.528,
                   "250": 0.575, "300": 0.630, "350": 0.681, "400": 0.728, "500": 0.813, "600": 0.893,
                   "700": 0.964, "750": 0.998, "800": 1.030, "900": 1.094, "1000": 1.152},
    },
    "impedance_cu": {
        "basis": "rule", "believed_to_match": "Chapter 9, Table 9, copper, ohms to neutral per 1000 ft at 75 C. A computed estimate can replace this.",
        "columns": ["R in PVC", "R in steel", "X in PVC", "X in steel"],
        "values": {"14": [3.1, 3.1, 0.058, 0.073], "12": [2.0, 2.0, 0.054, 0.068], "10": [1.2, 1.2, 0.050, 0.063],
                   "8": [0.78, 0.78, 0.052, 0.065], "6": [0.49, 0.49, 0.051, 0.064], "4": [0.31, 0.31, 0.048, 0.060],
                   "3": [0.25, 0.25, 0.047, 0.059], "2": [0.19, 0.20, 0.045, 0.057], "1": [0.15, 0.16, 0.046, 0.057],
                   "1/0": [0.12, 0.12, 0.044, 0.055], "2/0": [0.10, 0.10, 0.043, 0.054],
                   "3/0": [0.077, 0.079, 0.042, 0.052], "4/0": [0.062, 0.063, 0.041, 0.051],
                   "250": [0.052, 0.054, 0.041, 0.052], "300": [0.044, 0.045, 0.041, 0.051],
                   "350": [0.038, 0.039, 0.040, 0.050], "400": [0.033, 0.035, 0.040, 0.049],
                   "500": [0.027, 0.029, 0.039, 0.048], "600": [0.023, 0.025, 0.039, 0.048],
                   "750": [0.019, 0.021, 0.038, 0.048], "1000": [0.015, 0.018, 0.037, 0.046]},
    },
    "impedance_al": {
        "basis": "rule", "believed_to_match": "Chapter 9, Table 9, aluminum, ohms to neutral per 1000 ft at 75 C",
        "columns": ["R in PVC", "R in steel", "X in PVC", "X in steel"],
        "values": {"12": [3.2, 3.2, 0.054, 0.068], "10": [2.0, 2.0, 0.050, 0.063], "8": [1.3, 1.3, 0.052, 0.065],
                   "6": [0.81, 0.81, 0.051, 0.064], "4": [0.51, 0.51, 0.048, 0.060], "3": [0.40, 0.40, 0.047, 0.059],
                   "2": [0.32, 0.32, 0.045, 0.057], "1": [0.25, 0.25, 0.046, 0.057], "1/0": [0.20, 0.20, 0.044, 0.055],
                   "2/0": [0.16, 0.16, 0.043, 0.054], "3/0": [0.13, 0.13, 0.042, 0.052],
                   "4/0": [0.10, 0.10, 0.041, 0.051], "250": [0.085, 0.086, 0.041, 0.052],
                   "300": [0.071, 0.072, 0.041, 0.051], "350": [0.061, 0.063, 0.040, 0.050],
                   "400": [0.054, 0.055, 0.040, 0.049], "500": [0.043, 0.045, 0.039, 0.048],
                   "600": [0.036, 0.038, 0.039, 0.048], "750": [0.029, 0.031, 0.038, 0.048],
                   "1000": [0.023, 0.025, 0.037, 0.046]},
    },
    "thhn_diameter_in": {
        "basis": "rule", "believed_to_match": "Chapter 9, Table 5, Types THHN, THWN and THWN-2, approximate diameter in inches",
        "values": {"14": 0.111, "12": 0.130, "10": 0.164, "8": 0.216, "6": 0.254, "4": 0.324, "3": 0.352,
                   "2": 0.384, "1": 0.446, "1/0": 0.486, "2/0": 0.532, "3/0": 0.584, "4/0": 0.642,
                   "250": 0.711, "300": 0.766, "350": 0.817, "400": 0.864, "500": 0.949, "600": 1.051,
                   "700": 1.122, "750": 1.156, "800": 1.188, "900": 1.252, "1000": 1.310},
    },
    "xhhw_diameter_in": {
        "basis": "rule", "believed_to_match": "Chapter 9, Table 5, Types XHHW, XHHW-2 and XHH, approximate diameter in inches",
        "values": {"14": 0.133, "12": 0.152, "10": 0.176, "8": 0.236, "6": 0.274, "4": 0.322, "3": 0.350,
                   "2": 0.382, "1": 0.442, "1/0": 0.482, "2/0": 0.528, "3/0": 0.580, "4/0": 0.638,
                   "250": 0.705, "300": 0.760, "350": 0.811, "400": 0.858, "500": 0.943, "600": 1.053,
                   "700": 1.124, "750": 1.158, "800": 1.190, "900": 1.254, "1000": 1.312},
    },
    "conduit_id_in": {
        "basis": "rule", "believed_to_match": "Chapter 9, Table 4, nominal internal diameter in inches, by trade size: EMT (Article 358), RMC (344), PVC schedule 40 (352), IMC (342), PVC schedule 80 (352). EMT and IMC stop at 4",
        "columns": ["EMT", "RMC", "PVC40", "IMC", "PVC80"],
        "values": {"1/2": [0.622, 0.632, 0.602, 0.660, 0.526], "3/4": [0.824, 0.836, 0.804, 0.864, 0.722],
                   "1": [1.049, 1.063, 1.029, 1.105, 0.936], "1-1/4": [1.380, 1.394, 1.360, 1.448, 1.255],
                   "1-1/2": [1.610, 1.624, 1.590, 1.683, 1.476], "2": [2.067, 2.083, 2.047, 2.150, 1.913],
                   "2-1/2": [2.731, 2.489, 2.445, 2.557, 2.290], "3": [3.356, 3.090, 3.042, 3.176, 2.864],
                   "3-1/2": [3.834, 3.570, 3.521, 3.671, 3.326], "4": [4.334, 4.050, 3.998, 4.166, 3.786],
                   "5": [None, 5.073, 5.016, None, 4.768], "6": [None, 6.093, 6.031, None, 5.709]},
    },
    "conduit_area_printed_in2": {
        "basis": "rule", "believed_to_match": "Chapter 9, Table 4, the printed areas in square inches by raceway and trade size: over 2 wires 40 percent, 60 percent (a nipple), 1 wire 53 percent, 2 wires 31 percent, total 100 percent. Fill and the Note 7 count are worked from these printed figures, never recomputed from the diameter",
        "columns": ["over 2 wires 40%", "60%", "1 wire 53%", "2 wires 31%", "total 100%"],
        "values": {"EMT 1/2": [0.122, 0.182, 0.161, 0.094, 0.304],
               "EMT 3/4": [0.213, 0.320, 0.283, 0.165, 0.533],
               "EMT 1": [0.346, 0.519, 0.458, 0.268, 0.864],
               "EMT 1-1/4": [0.598, 0.897, 0.793, 0.464, 1.496],
               "EMT 1-1/2": [0.814, 1.221, 1.079, 0.631, 2.036],
               "EMT 2": [1.342, 2.013, 1.778, 1.040, 3.356],
               "EMT 2-1/2": [2.343, 3.515, 3.105, 1.816, 5.858],
               "EMT 3": [3.538, 5.307, 4.688, 2.742, 8.846],
               "EMT 3-1/2": [4.618, 6.927, 6.119, 3.579, 11.545],
               "EMT 4": [5.901, 8.852, 7.819, 4.573, 14.753],
               "RMC 1/2": [0.125, 0.188, 0.166, 0.097, 0.314],
               "RMC 3/4": [0.220, 0.329, 0.291, 0.170, 0.549],
               "RMC 1": [0.355, 0.532, 0.470, 0.275, 0.887],
               "RMC 1-1/4": [0.610, 0.916, 0.809, 0.473, 1.526],
               "RMC 1-1/2": [0.829, 1.243, 1.098, 0.642, 2.071],
               "RMC 2": [1.363, 2.045, 1.806, 1.056, 3.408],
               "RMC 2-1/2": [1.946, 2.919, 2.579, 1.508, 4.866],
               "RMC 3": [3.000, 4.499, 3.974, 2.325, 7.499],
               "RMC 3-1/2": [4.004, 6.006, 5.305, 3.103, 10.010],
               "RMC 4": [5.153, 7.729, 6.828, 3.994, 12.882],
               "RMC 5": [8.085, 12.127, 10.713, 6.266, 20.212],
               "RMC 6": [11.663, 17.495, 15.454, 9.039, 29.158],
               "PVC40 1/2": [0.114, 0.171, 0.151, 0.088, 0.285],
               "PVC40 3/4": [0.203, 0.305, 0.269, 0.157, 0.508],
               "PVC40 1": [0.333, 0.499, 0.441, 0.258, 0.832],
               "PVC40 1-1/4": [0.581, 0.872, 0.770, 0.450, 1.453],
               "PVC40 1-1/2": [0.794, 1.191, 1.052, 0.616, 1.986],
               "PVC40 2": [1.316, 1.975, 1.744, 1.020, 3.291],
               "PVC40 2-1/2": [1.878, 2.817, 2.488, 1.455, 4.695],
               "PVC40 3": [2.907, 4.361, 3.852, 2.253, 7.268],
               "PVC40 3-1/2": [3.895, 5.842, 5.161, 3.018, 9.737],
               "PVC40 4": [5.022, 7.532, 6.654, 3.892, 12.554],
               "PVC40 5": [7.904, 11.856, 10.473, 6.126, 19.761],
               "PVC40 6": [11.427, 17.140, 15.141, 8.856, 28.567],
               "IMC 1/2": [0.137, 0.205, 0.181, 0.106, 0.342],
               "IMC 3/4": [0.235, 0.352, 0.311, 0.182, 0.586],
               "IMC 1": [0.384, 0.575, 0.508, 0.297, 0.959],
               "IMC 1-1/4": [0.659, 0.988, 0.873, 0.510, 1.647],
               "IMC 1-1/2": [0.890, 1.335, 1.179, 0.690, 2.225],
               "IMC 2": [1.452, 2.178, 1.924, 1.125, 3.630],
               "IMC 2-1/2": [2.054, 3.081, 2.722, 1.592, 5.135],
               "IMC 3": [3.169, 4.753, 4.199, 2.456, 7.922],
               "IMC 3-1/2": [4.234, 6.351, 5.610, 3.281, 10.584],
               "IMC 4": [5.452, 8.179, 7.224, 4.226, 13.631],
               "PVC80 1/2": [0.087, 0.130, 0.115, 0.067, 0.217],
               "PVC80 3/4": [0.164, 0.246, 0.217, 0.127, 0.409],
               "PVC80 1": [0.275, 0.413, 0.365, 0.213, 0.688],
               "PVC80 1-1/4": [0.495, 0.742, 0.656, 0.383, 1.237],
               "PVC80 1-1/2": [0.684, 1.027, 0.907, 0.530, 1.711],
               "PVC80 2": [1.150, 1.725, 1.523, 0.891, 2.874],
               "PVC80 2-1/2": [1.647, 2.471, 2.183, 1.277, 4.119],
               "PVC80 3": [2.577, 3.865, 3.414, 1.997, 6.442],
               "PVC80 3-1/2": [3.475, 5.213, 4.605, 2.693, 8.688],
               "PVC80 4": [4.503, 6.755, 5.967, 3.490, 11.258],
               "PVC80 5": [7.142, 10.713, 9.463, 5.535, 17.855],
               "PVC80 6": [10.239, 15.359, 13.567, 7.935, 25.598]},
    },
    "thhn_area_in2": {
        "basis": "rule", "believed_to_match": "Chapter 9, Table 5, Types THHN, THWN and THWN-2, approximate area in square inches as printed",
        "values": {"14": 0.0097, "12": 0.0133, "10": 0.0211, "8": 0.0366, "6": 0.0507, "4": 0.0824, "3": 0.0973, "2": 0.1158, "1": 0.1562, "1/0": 0.1855, "2/0": 0.2223, "3/0": 0.2679, "4/0": 0.3237, "250": 0.3970, "300": 0.4608, "350": 0.5242, "400": 0.5863, "500": 0.7073, "600": 0.8676, "700": 0.9887, "750": 1.0496, "800": 1.1085, "900": 1.2311, "1000": 1.3478},
    },
    "xhhw_area_in2": {
        "basis": "rule", "believed_to_match": "Chapter 9, Table 5, Types XHHW, XHHW-2 and XHH, approximate area in square inches as printed",
        "values": {"14": 0.0139, "12": 0.0181, "10": 0.0243, "8": 0.0437, "6": 0.0590, "4": 0.0814, "3": 0.0962, "2": 0.1146, "1": 0.1534, "1/0": 0.1825, "2/0": 0.2190, "3/0": 0.2642, "4/0": 0.3197, "250": 0.3904, "300": 0.4536, "350": 0.5166, "400": 0.5782, "500": 0.6984, "600": 0.8709, "700": 0.9923, "750": 1.0532, "800": 1.1122, "900": 1.2351, "1000": 1.3519},
    },
    "bare_area_in2": {
        "basis": "rule", "believed_to_match": "Chapter 9, Table 8, stranded conductors, overall area in square inches as printed (3 places; 12 AWG prints 0.006)",
        "values": {"14": 0.004, "12": 0.006, "10": 0.011, "8": 0.017, "6": 0.027, "4": 0.042, "3": 0.053, "2": 0.067, "1": 0.087, "1/0": 0.109, "2/0": 0.137, "3/0": 0.173, "4/0": 0.219, "250": 0.260, "300": 0.312, "350": 0.364, "400": 0.416, "500": 0.519, "600": 0.626, "700": 0.730, "750": 0.782, "800": 0.834, "900": 0.940, "1000": 1.042},
    },
    "conductor_cmil": {
        "basis": "rule", "believed_to_match": "Chapter 9, Table 8, area in circular mils as printed, 18 AWG through 4/0. Sizes 250 kcmil and up are their own name in thousands of circular mils. Used where the code works in circular mils, as 250.122(B) does",
        "values": {"18": 1620, "16": 2580, "14": 4110, "12": 6530, "10": 10380, "8": 16510, "6": 26240, "4": 41740,
                   "3": 52620, "2": 66360, "1": 83690, "1/0": 105600, "2/0": 133100, "3/0": 167800, "4/0": 211600},
    },
    "circle_packing_ratio": {
        "basis": "product", "believed_to_match": "Not a code value: geometry. The smallest circle that holds n equal circles, as its diameter over one circle's diameter, from the best known packings of equal circles in a circle (E. Specht's Packomania tables, after Graham, Lubachevsky and others), checked against Packomania's published coordinates on 2026-12-09. Proven optimal for n up to 13 and for 19; for the rest it is the best layout known, so a bore under it is taken as one the wires cannot go into",
        "values": {"1": 1.0000, "2": 2.0000, "3": 2.1547, "4": 2.4142, "5": 2.7013, "6": 3.0000, "7": 3.0000, "8": 3.3048, "9": 3.6131, "10": 3.8130, "11": 3.9238, "12": 4.0296, "13": 4.2361, "14": 4.3284, "15": 4.5214, "16": 4.6154, "17": 4.7920, "18": 4.8637, "19": 4.8637, "20": 5.1223, "21": 5.2523, "22": 5.4397, "23": 5.5452, "24": 5.6517, "25": 5.7528, "26": 5.8282, "27": 5.9064, "28": 6.0149, "29": 6.1386, "30": 6.1977, "31": 6.2915, "32": 6.4295, "33": 6.4867, "34": 6.6110, "35": 6.6972, "36": 6.7467, "37": 6.7588},
    },
    "conduit_od_in": {
        "basis": "product", "believed_to_match": "Not a code value: maker's or catalog data as remembered, not from the NEC. Nominal outside diameter, inches, by trade size",
        "columns": ["EMT", "RMC"],
        "values": {"1/2": [0.706, 0.840], "3/4": [0.922, 1.050], "1": [1.163, 1.315], "1-1/4": [1.510, 1.660],
                   "1-1/2": [1.740, 1.900], "2": [2.197, 2.375], "2-1/2": [2.875, 2.875], "3": [3.500, 3.500],
                   "3-1/2": [4.000, 4.000], "4": [4.500, 4.500], "5": [None, 5.563], "6": [None, 6.625]},
    },
    "conduit_weight_lb_per_100ft": {
        "basis": "product", "believed_to_match": "Not a code value: maker's or catalog data as remembered, not from the NEC. Approximate empty weight, pounds per 100 feet, by trade size",
        "columns": ["EMT", "RMC"],
        "values": {"1/2": [30, 82], "3/4": [46, 109], "1": [67, 161], "1-1/4": [101, 218], "1-1/2": [116, 263],
                   "2": [148, 350], "2-1/2": [216, 559], "3": [263, 727], "3-1/2": [349, 880], "4": [393, 1030]},
    },
    "emt_bender_takeup_in": {
        "basis": "product", "believed_to_match": "Not a code value: maker's or catalog data as remembered, not from the NEC. Typical hand bender deduct for a 90 degree stub, inches. YOUR BENDER'S SHOE GOVERNS. Read the number cast into it.",
        "columns": ["take-up (deduct)", "gain"],
        "values": {"1/2": [5.0, 2.625], "3/4": [6.0, 3.25], "1": [8.0, 4.0], "1-1/4": [11.0, 5.625]},
    },
    "threaded_rod_load_lb": {
        "basis": "product", "believed_to_match": "Not a code value: maker's or catalog data as remembered, not from the NEC. Common published safe working loads for mild steel all-thread rod in tension, pounds. THE ANCHOR AND THE DECK USUALLY GOVERN, NOT THE ROD.",
        "values": {"1/4": 240, "3/8": 610, "1/2": 1130, "5/8": 1810, "3/4": 2710},
    },
    "pipe_hardware_allowance": {
        "basis": "product", "believed_to_match": "Not a code value: this pack's own line. This pack's own figure, from no book: empty pipe weight per foot times this covers couplings, straps, and hardware.",
        "values": {"pipe weight multiplier": 1.05},
    },
    "hanger_end_of_run_factor": {
        "basis": "product", "believed_to_match": "Not a code value. A beam theory rule for pipe running on over equal hanger spans: the hanger next to the end of a run carries up to 1.25 times one spacing's load (1.25 on a run over three hangers, 1.10 to 1.14 on longer runs).",
        "values": {"hanger next to the end of a run": 1.25},
    },
    "pull_feed_tension_default": {
        "basis": "product", "believed_to_match": "Not a code value: this pack's own line. This pack's own figures, from no book: when no feed tension is given, or one under this is given, the pull starts at the largest of 25 times the bundle's weight per foot (the drag of about 25 ft of the cable), 3 lb for each conductor, and 10 lb. A heavy reel drags harder, and every bend multiplies it. A flat 50 lb, an older default, failed nine #12s through two 90s, a pull made by hand every day. A published guide using these numbers has not been found. The reel and brake setup on the job governs.",
        "values": {"floor lb": 10, "times the bundle weight in lb per ft": 25, "lb for each conductor": 3},
    },
    "pull_alike_and_riders": {
        "basis": "product", "believed_to_match": "Not a code value: this pack's own line. This pack's own figures, from no book: cables within 10 percent of the largest diameter are alike and are worked as that diameter. Smaller wires are riders, sitting in the gaps, when together they are no more than one of the large cables in circular mils: a code-sized ground, usually. A rider adds its weight but does not change the arrangement.",
        "values": {"alike, at least this times the largest diameter": 0.9,
                   "riders together, at most this many large cables in circular mils": 1},
    },
    "pull_three_with_riders_raise": {
        "basis": "product", "believed_to_match": "Not a code value: this pack's own line. This pack's own figure, from no book, set over an independent reviewer's statics model of round cables in a round pipe: with riders in the pipe, the three-cable weight correction is raised by this, because a rider wedges the three apart (the model showed up to 7 percent). The three-cable sidewall share is worked before the raise.",
        "values": {"three-cable weight correction times, with riders": 1.10},
    },
    "pull_four_and_up_figures": {
        "basis": "product", "believed_to_match": "Not a code value: this pack's own line. This pack's own figures, set over an independent reviewer's statics model of round cables in a round pipe, settled from many starting layouts with the worst kept, at every legal fill: 4 to 13 percent over the model on weight correction for four, 9 percent or more over on the share. x is the largest diameter over (pipe inside diameter less that diameter). The model has no friction between cables and gives each equal tension, which is why there is a margin. The published four-cable figures, 1 + 2 x squared and that less 1, fall under the model at some fills.",
        "values": {"four alike: weight correction, this plus x": 1.05, "four alike: sidewall share, this plus x": 0.3,
                   "five or more alike: weight correction, at least": 1.4, "five or more alike: sidewall share": 0.55,
                   "bundle: weight correction, at least": 1.4},
    },
    "pull_gentle_slope_change_deg": {
        "basis": "product", "believed_to_match": "Not a code value: this pack's own line. This pack's own figure, from no book: two straights whose slopes differ by this many degrees or less, with no bend between, are taken as buried pipe following the trench and worked as a flat bend of that angle for tension, counted in the bend total. A bigger change needs its bend. Factory elbows start at 11-1/4 degrees.",
        "values": {"largest slope change with no bend, deg": 5},
    },
    "pull_tightest_standard_bend_in": {
        "basis": "rule", "believed_to_match": "Chapter 9, Table 2, one shot and full shoe benders column: the tightest standard bend by trade size, centerline radius in inches. Used when no radius is given, and no radius under it is taken.",
        "values": {"1/2": 4, "3/4": 4.5, "1": 5.75, "1-1/4": 7.25, "1-1/2": 8.25, "2": 9.5, "2-1/2": 10.5, "3": 13,
                   "3-1/2": 15, "4": 16, "5": 24, "6": 30},
    },
    "lighting_target_fc": {
        "basis": "product", "believed_to_match": "Not a code value. Common recommended maintained illuminance in foot-candles, IES-type lighting design guidance; each value sits inside the IES-derived ranges published in secondary sources (the IES Handbook itself was not read). The lighting designer and the owner's standard govern.",
        "values": {"storage room": 15, "mechanical room": 30, "electrical room": 50, "corridor": 10,
                   "office": 40, "exam room or lab": 75, "parking garage": 5},
    },
}
TABLES = _EditionTables(_REGISTERED)

INSULATION_ADDER = 1.06  # kept for older callers. wire_weight_lb_per_ft no longer uses it.
INSULATION_DENSITY_LB_PER_IN3 = 0.049  # PVC with a nylon jacket, about 1.35 g/cc. Product.
TEMP_INFERRED_ZERO = {"cu": 234.5, "al": 228.1}  # where resistance would reach zero, deg C. Physics.


# ---------------------------------------------------------------- lookups
def names() -> list:
    return sorted(TABLES)


def meta(name: str) -> dict:
    return TABLES[name]


def active_edition() -> int:
    """The NEC edition this caller's reads see now (this run's, or the default)."""
    return _EDITION.get()


def _changes() -> dict:
    from . import nec2023
    return nec2023.CHANGES


def edition_entry(name: str, edition: int | None = None) -> dict:
    """The table as the given edition prints it. For the edition being read this is the same entry TABLES gives,
    so a damaged table never borrows a clean copy's hash."""
    return TABLES.entry(name, active_edition() if edition is None else edition)


def _check_edition(edition: int) -> None:
    if edition not in EDITIONS:
        raise ValueError(f"This pack keys NEC {', '.join(map(str, EDITIONS))} tables, not NEC {edition}.")


def use_edition(edition: int):
    """Make this caller's reads of TABLES see the given edition (2023 lays nec2023.CHANGES over the 2017 entries).
    It changes only the current thread or task's context, never another caller's. Returns a token for
    reset_edition; the in_edition() context manager does both."""
    _check_edition(edition)
    return _EDITION.set(edition)


def reset_edition(token) -> None:
    _EDITION.reset(token)


@contextmanager
def in_edition(edition: int):
    """with tables.in_edition(2017): ... reads the 2017 tables inside the block, in this context only."""
    token = use_edition(edition)
    try:
        yield edition
    finally:
        _EDITION.reset(token)


def table_hash(name: str, edition: int | None = None) -> str:
    values = TABLES[name]["values"] if edition is None else edition_entry(name, edition)["values"]
    return hashlib.sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()[:12]


def _signed(edition: int = 2017) -> dict:
    try:
        return json.loads(_VERIFIED_FILES[edition].read_text(encoding="utf-8"))
    except (OSError, ValueError, KeyError):
        return {}


def signed_entry(name: str, edition: int | None = None):
    """The sign-off for this table in the given edition (default: the active one) when it holds that edition's
    current hash, else None."""
    edition = active_edition() if edition is None else edition
    entry = _signed(edition).get(name)
    if name in TABLES and entry and entry.get("hash") == table_hash(name, edition):
        return entry
    return None


def status(name: str, edition: int | None = None) -> str:
    """'verified' only when the edition's sign-off file holds this table's current hash."""
    if name not in TABLES:
        return "computed from a formula"
    return "verified" if signed_entry(name, edition) else _UNCHECKED


def checked_words(name: str, edition: int | None = None) -> str:
    """How a signed table prints: what it was compared with, and when."""
    edition = active_edition() if edition is None else edition
    e = signed_entry(name, edition)
    if not e:
        return _UNCHECKED
    return f"checked against the printed {edition} NEC ({e.get('nec', '')}) on {e.get('date', '')}"


def lookup(name: str, key, column: str | None = None):
    t = TABLES[name]
    key = str(key)
    if key not in t["values"]:
        for alt in (norm_wire_size(key), norm_trade_size(key)):
            if alt in t["values"]:
                key = alt
                break
    if key not in t["values"]:
        raise ValueError(f"'{key}' is not in table {name}. Known: {', '.join(t['values'])}")
    row = t["values"][key]
    if column is None:
        return row
    return row[t["columns"].index(column)]


def ampacity(material: str, size: str, temp: str = "75C") -> float:
    return lookup("ampacity_" + mat(material), size, temp)


def smallest_for_amps(material: str, amps: float, temp: str = "75C") -> str:
    """Smallest conductor whose table ampacity is at least `amps`."""
    t = TABLES["ampacity_" + mat(material)]
    col = t["columns"].index(temp)
    for size in SIZES:
        if size in t["values"] and t["values"][size][col] >= amps:
            return size
    raise ValueError(f"No single {material} conductor in the table carries {amps:.0f} A at {temp}. Run parallel sets.")


def fuse_only_ratings() -> list:
    """Standard ratings that exist for fuses only."""
    return list(TABLES["standard_fuse_only_ratings"]["values"]["ratings"])


def next_standard_ocpd(amps: float, fuses: bool = False) -> int:
    """Next standard rating at or above `amps`. With fuses=True the fuse-only ratings (10 A and the like) count,
    which matters under 15 A: the next size up from 8.8 A is a 10 A fuse, not a 15 A breaker."""
    ratings = TABLES["standard_ocpd"]["values"]["ratings"]
    if fuses:
        ratings = sorted(set(ratings) | set(fuse_only_ratings()))
    for r in ratings:
        if r >= amps - 1e-9:
            return r
    raise ValueError(f"{amps:.0f} A is above the largest standard rating in the table.")


def up_to_standard_ocpd(amps: float, fuses: bool = False) -> int:
    """A rule that permits the next standard size up (440.22(A) Exception No. 1, 2023): the next rating at or above
    `amps`; above the largest rating in the table there is no size up, so the largest at or under it stands."""
    try:
        return next_standard_ocpd(amps, fuses=fuses)
    except ValueError:
        return prev_standard_ocpd(amps, fuses=fuses)


def prev_standard_ocpd(amps: float, fuses: bool = False):
    """Largest standard rating at or under `amps`, None when even the smallest is over it. A maximum that is not a
    standard size rounds DOWN with this. With fuses=True the fuse-only ratings count (601 A is a fuse, not a
    breaker); a breaker never rounds to one."""
    ratings = TABLES["standard_ocpd"]["values"]["ratings"]
    if fuses:
        ratings = sorted(set(ratings) | set(fuse_only_ratings()))
    under = [r for r in ratings if r <= amps + 1e-9]
    return under[-1] if under else None


def egc(material: str, ocpd_amps: float) -> str:
    """Equipment grounding conductor for an overcurrent device rating."""
    t = TABLES["egc_" + mat(material)]["values"]
    for rating in sorted(t, key=int):
        if int(rating) >= ocpd_amps:
            return t[rating]
    raise ValueError(f"{ocpd_amps:.0f} A is above the grounding table.")


def bundling_factor(ccc: int) -> float:
    if ccc <= 3:
        return 1.0
    for row in TABLES["bundling_adjustment"]["values"].values():
        if row[0] <= ccc <= row[1]:
            return row[2]
    return 0.35


def impedance(material: str, size: str, conduit: str = "steel", temp_c: float = 75.0):
    """(R, X) ohms to neutral per 1000 feet. The table is at 75 C. Other temperatures scale R by physics.

    Use 75 C for voltage drop (hot wire, most drop). Use 25 C for fault current
    (cold wire, least resistance, most fault current).
    """
    m = mat(material)
    name = "impedance_" + m
    c = str(conduit).lower().replace(" ", "")
    if c in ("steel", "emt", "rmc", "imc", "rigid", "grc"):
        kind = "steel"
    elif c in ("pvc", "pvc40", "sch40"):
        kind = "PVC"
    else:
        raise ValueError(f"Conduit {conduit!r} has no impedance column. This pack has steel and PVC.")
    if norm_wire_size(size) in ("700", "800", "900") and norm_wire_size(size) not in TABLES[name]["values"]:
        raise ValueError(f"Chapter 9 Table 9 prints no resistance or reactance for {norm_wire_size(size)} kcmil "
                         "(it goes 600, 750, 1000), so this pack has none and will not guess one. Tell the user; this "
                         "size cannot be worked here.")
    r, x = lookup(name, size, f"R in {kind}"), lookup(name, size, f"X in {kind}")
    if abs(temp_c - 75.0) > 1e-9:
        t0 = TEMP_INFERRED_ZERO[m]
        r = r * (t0 + temp_c) / (t0 + 75.0)
    return r, x


def small_limit(material: str, size: str):
    """Largest breaker the small-conductor rule allows on this wire, or None if the rule does not apply."""
    name = "small_conductor_ocpd_limit" + ("_al" if mat(material) == "al" else "")
    return TABLES[name]["values"].get(str(size))


SIXTY_C_LARGEST_WIRE = "1"   # 110.14(C)(1)(a): terminals for 14 AWG through 1 AWG conductors


def sixty_c_by_size(size) -> bool:
    """True for #14 through #1. A terminal for those sizes is a 60 C terminal on a circuit of any rating unless the
    equipment is listed and identified for 75 C (110.14(C)(1)(a)). A size this pack cannot read counts as small."""
    try:
        return size_index(size) <= size_index(SIXTY_C_LARGEST_WIRE)
    except ValueError:
        return True


def terminal_column(device_amps: float, marked_75c: bool = False, size=None) -> str:
    """Which ampacity column the terminals allow (110.14(C)(1)). 60 C when the circuit is rated 100 A or less, or
    when the wire is #14 through #1 (its terminal is made for those sizes), unless the equipment is listed and
    identified for 75 C, which is what marked_75c says. Otherwise 75 C (110.14(C)(1)(b)). Without a size, only the
    circuit rating is read: give the size wherever there is one."""
    limit = TABLES["terminal_temperature_rule"]["values"]["sixty_c_at_or_under_amps"]
    if marked_75c:
        return "75C"
    if device_amps <= limit or (size is not None and sixty_c_by_size(size)):
        return "60C"
    return "75C"


def next_size_up_limit() -> float:
    """The largest device rating where the next standard size up may protect a conductor."""
    return TABLES["next_size_up_rule"]["values"]["limit_amps"]


PARALLEL_MIN_SIZE = "1/0"   # smallest conductor that may be run in parallel. Rule, believed to match 310.10(H).


def pick_conductors(material: str, amps: float, temp: str = "75C", largest: str = "600"):
    """(sets, size) to carry `amps`: one conductor if one will do, else the fewest equal parallel sets.

    Parallel sets use 1/0 and larger only. Each set is its own raceway, so no bundling derate is applied here.
    """
    m = mat(material)
    t = TABLES["ampacity_" + m]
    col = t["columns"].index(temp)
    top = size_index(largest)
    for size in SIZES[: top + 1]:
        if size in t["values"] and t["values"][size][col] >= amps:
            return 1, size
    floor = size_index(PARALLEL_MIN_SIZE)
    for sets in range(2, 13):
        for size in SIZES[floor: top + 1]:
            if size in t["values"] and t["values"][size][col] * sets >= amps:
                return sets, size
    raise ValueError(f"{amps:.0f} A is more than 12 parallel sets of {largest} {material} carry. That is bus duct territory.")


def conduit_kind(name: str) -> str:
    """The table column for however the user named the pipe, in any word order: EMT, rigid, IMC, PVC with its schedule.
    'schedule 40 PVC', 'PVC sch 80', 'galvanized rigid' and 'intermediate' all read."""
    k = str(name).upper()
    for ch in " -._,/()":
        k = k.replace(ch, "")
    k = k.replace("CONDUIT", "").replace("PIPE", "")
    has = lambda *words: any(w in k for w in words)
    if has("ALUMINUM", "ALUMINIUM") or k in ("RAC", "ARC"):
        raise ValueError("Aluminum conduit is not in this pack's tables. Its inside diameter is close to rigid "
                         "steel's, but it weighs about a third as much. Ask the user whether to run it as rigid "
                         "for fill, and give the weight from the maker's sheet.")
    steel_word = has("STEEL", "GALVANIZED", "RMC", "GRC", "RGS", "COATED")
    if has("NONMETALLIC", "FIBERGLASS", "RNC", "RTRC", "HDPE") and not steel_word:
        raise ValueError(f"{name!r} is a non-metallic pipe. This pack has PVC schedule 40 and schedule 80. Ask the "
                         "user which it is, or give the inside diameter from the maker's sheet.")
    if has("PVC", "SCH", "SCHEDULE", "PLASTIC") and not steel_word:
        if "80" in k:
            return "PVC80"
        if "40" in k:
            return "PVC40"
        raise ValueError("PVC comes in schedule 40 and schedule 80, and schedule 80 is smaller inside. Ask the user "
                         "which one it is.")
    if has("EMT", "THINWALL", "ELECTRICALMETALLICTUBING"):
        return "EMT"
    if has("IMC", "INTERMEDIATE"):
        return "IMC"
    if has("RMC", "RIGID", "GRC", "RGS", "HEAVYWALL", "GALVANIZED", "STEEL"):
        return "RMC"
    raise ValueError(f"Pipe type {name!r} is not in this pack. It has EMT, rigid (RMC), IMC, and PVC schedule 40 "
                     "and 80. Ask the user.")


RACEWAY_AREA_PLACES = 3   # Chapter 9 Table 4 prints raceway areas to 3 decimal places
WIRE_AREA_PLACES = 4      # Chapter 9 Tables 5 and 8 print conductor areas to 4 decimal places


def raceway_area_from_d(d: float) -> float:
    """A raceway's inside area from its inside diameter, rounded the way Chapter 9 Table 4 prints it (3 places).
    Every fill and count works from this figure, so the count agrees with the book's own area column."""
    return round(math.pi / 4.0 * d * d, RACEWAY_AREA_PLACES)


def wire_area_from_d(d: float) -> float:
    """A conductor's area from its outside diameter, rounded the way Chapter 9 Tables 5 and 8 print it (4 places).
    14 THHN: pi / 4 x 0.111 x 0.111 = 0.009677, printed 0.0097."""
    return round(math.pi / 4.0 * d * d, WIRE_AREA_PLACES)


_PERCENT_COLUMN = {40: "over 2 wires 40%", 60: "60%", 53: "1 wire 53%", 31: "2 wires 31%", 100: "total 100%"}


def _printed_row(kind: str, trade_size: str) -> list:
    k = conduit_kind(kind)
    ts = norm_trade_size(trade_size)
    if lookup("conduit_id_in", ts, k) is None:
        raise ValueError(f"{kind} is not made in {trade_size} inch.")
    return lookup("conduit_area_printed_in2", f"{k} {ts}")


def conduit_area_in2(kind: str, trade_size: str) -> float:
    """Total inside area as Chapter 9 Table 4 prints it (100 percent column)."""
    return float(_printed_row(kind, trade_size)[-1])


def permitted_area_in2(kind: str, trade_size: str, percent: float) -> float:
    """The area Chapter 9 Table 4 prints for this fill percent: 40 (over 2 wires), 53 (1 wire), 31 (2 wires), 60
    (a nipple), 100. Fill and the Note 7 count use this printed figure, never a percent of the total."""
    col = _PERCENT_COLUMN.get(int(round(percent)))
    if col is None:
        raise ValueError(f"Chapter 9 Table 4 prints no {percent} percent column.")
    t = TABLES["conduit_area_printed_in2"]
    return float(_printed_row(kind, trade_size)[t["columns"].index(col)])


def fill_check(kind: str, trade_size: str, percent: float, items, same_size: bool) -> dict:
    """The pack's one fill computation (Chapter 9 Table 1 and Note 7), used by every calculator that judges fill.
    items: (area of one conductor as printed, count). The wire area is summed and held against the permitted area
    Table 4 prints for this pipe and this percent. Over it, and every conductor the same size for certain
    (same_size), Note 7: permitted / one conductor's area, 0.8 or more rounds up to the next whole conductor.
    Returns total, allowed, ok, and note7 = (one, cap, permitted) or None."""
    items = list(items)
    total = sum(a * c for a, c in items)
    n = sum(c for _, c in items)
    allowed = permitted_area_in2(kind, trade_size, percent)
    ok = total <= allowed + 1e-12
    note7 = None
    if not ok and same_size and items:
        one = items[0][0]
        cap = allowed / one
        permitted = math.ceil(cap - 1e-9) if cap - math.floor(cap) >= 0.8 - 1e-9 else math.floor(cap)
        note7 = (one, cap, permitted)
        ok = n <= permitted
    return {"total": total, "allowed": allowed, "ok": ok, "note7": note7, "n": n}


AREA_TABLE = {"thhn_diameter_in": "thhn_area_in2", "xhhw_diameter_in": "xhhw_area_in2",
              "bare_diameter_in": "bare_area_in2"}


def printed_wire_area_in2(diameter_table: str, size: str) -> float:
    """A conductor's area as Chapter 9 Table 5 (insulated) or Table 8 (bare, stranded) prints it."""
    return float(lookup(AREA_TABLE[diameter_table], norm_wire_size(size)))


def insulation_table(insulation: str = "THHN") -> str:
    """Which diameter table an insulation type reads from. The name is read by the one insulation reader
    (insulation.py), so nothing is read from part of a name: 'THHN-X' is refused, 'UF-B/THHN' is a cable."""
    from . import insulation as ins_reader
    return ins_reader.diameter_table(ins_reader.resolve(insulation))


def bare_diameter_in(size: str) -> float:
    """Overall diameter of the bare stranded conductor. No insulated cable can be thinner than this."""
    return float(lookup("bare_diameter_in", norm_wire_size(size)))


def wire_diameter_in(size: str, insulation: str = "THHN") -> float:
    return lookup(insulation_table(insulation), size)


def wire_area_in2(size: str, insulation: str = "THHN") -> float:
    """Insulated cross-section as Chapter 9 Table 5 prints it (Table 8 for bare)."""
    return printed_wire_area_in2(insulation_table(insulation), size)


def wire_weight_lb_per_ft(material: str, size: str, insulation: str = "THHN") -> float:
    """Insulated wire weight: the metal, plus the insulation's own volume times its density."""
    metal_area = cmil(size) * math.pi / 4.0 * 1e-6
    d = wire_diameter_in(size, insulation)
    ins_area = max(math.pi / 4.0 * d * d - metal_area, 0.0)   # weight: the full area, not the printed rounding
    return bare_weight_lb_per_ft(material, size) + ins_area * 12.0 * INSULATION_DENSITY_LB_PER_IN3


def check_sheet(edition: int | None = None) -> str:
    """A sheet to check against the book, table by table, for one edition (default: the active one)."""
    edition = active_edition() if edition is None else edition
    with in_edition(edition):   # this context only: a run in another thread keeps its own edition
        return _check_sheet(edition)


def _check_sheet(edition: int) -> str:
    out = ["OHMNI TABLES: CHECK SHEET", "",
           f"Edition on this sheet: NEC {edition}. The pack runs {EDITION}",
           f"A table marked 'checked against the printed {edition} NEC' was compared cell by cell with",
           f"the printed {edition} NEC in NFPA's free access viewer on the date shown.",
           "Every other table is not checked against a printed code: maker's data, IEEE figures,",
           "this pack's own lines and local codes. Check those against your own book or catalog.",
           "Mark each one right or write the right number.", ""]
    for name in names():
        t = TABLES[name]
        out += [f"## {name}   [{t['basis']}]   hash {table_hash(name)}   status: {checked_words(name)}",
                f"Believed to match: {t['believed_to_match']}"]
        if "disputed" in t:
            out.append("TWO READERS DISAGREED: " + t["disputed"])
        if "columns" in t:
            out.append("Columns: " + " | ".join(t["columns"]))
        for k, v in t["values"].items():
            out.append(f"  [ ] {k}: {v}")
        out.append("")
    return "\n".join(out)
