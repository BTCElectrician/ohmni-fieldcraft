"""Shared pieces for the three solar calculators (pv-string-voltage, pv-circuit, pv-interconnection).

Every code value here is keyed from memory and is unverified. Each table says which section it is believed to match,
edition by edition, and the worksheet prints it under "What to confirm on this job" until someone checks it against
the printed book. The pack keys NEC 2017 and NEC 2023 tables; NEC 2020 is described on every worksheet, and a 2020
job is held by the edition policy and worked on both keyed editions.
"""
from __future__ import annotations

from . import tables
from .core import need

# ---------------------------------------------------------------- code tables (unverified, keyed from memory)
tables.TABLES.setdefault("pv_voltage_temperature_factors", {
    "basis": "rule",
    "believed_to_match": "Table 690.7(A) in 2017, 2020 and 2023 (Table 690.7 in 2014): voltage correction factors "
                         "for crystalline and multicrystalline silicon modules, by the lowest expected ambient "
                         "temperature in C. Rows run from 24 to 20 C down to -36 to -40 C. Believed to match; check "
                         "your book",
    "columns": ["warmest C in the row", "coldest C in the row", "factor"],
    "values": {"24 to 20": [24, 20, 1.02], "19 to 15": [19, 15, 1.04], "14 to 10": [14, 10, 1.06],
               "9 to 5": [9, 5, 1.08], "4 to 0": [4, 0, 1.10], "-1 to -5": [-1, -5, 1.12],
               "-6 to -10": [-6, -10, 1.14], "-11 to -15": [-11, -15, 1.16], "-16 to -20": [-16, -20, 1.18],
               "-21 to -25": [-21, -25, 1.20], "-26 to -30": [-26, -30, 1.21], "-31 to -35": [-31, -35, 1.23],
               "-36 to -40": [-36, -40, 1.25]},
})
tables.TABLES.setdefault("pv_max_system_voltage", {
    "basis": "rule",
    "believed_to_match": "690.7, the opening paragraph, in 2017, 2020 and 2023: one- and two-family dwellings up "
                         "to 600 V; other buildings up to 1000 V; not on or in a building, listed dc PV equipment up "
                         "to 1500 V. In 2017 a system over 1000 V also takes Part IX of Article 690. In 2023, new "
                         "690.31(G) also lets dc circuits over 1000 V sit on the outside of a building other than a "
                         "dwelling, under conditions (no habitable rooms, under 10 ft above grade); this pack does not "
                         "work that and keeps 1000 V for every building. Believed to match; check your book",
    "values": {"2017": {"dwelling": 600, "building": 1000, "ground": 1500},
               "2020": {"dwelling": 600, "building": 1000, "ground": 1500},
               "2023": {"dwelling": 600, "building": 1000, "ground": 1500}},
})
tables.TABLES.setdefault("pv_circuit_current_rules", {
    "basis": "rule",
    "believed_to_match": "690.8(A)(1): a PV source circuit's maximum current is the parallel modules' rated "
                         "short-circuit current times 125 percent, and a PV output circuit's is the sum of its source "
                         "circuits (2017; the first method of 690.8(A)(1) in 2020 and 2023). 690.8(B): the wire "
                         "carries 125 percent of that maximum before correction and adjustment, and the maximum itself "
                         "after them. 690.9(B): a device at least 125 percent of the maximum. The inverter output "
                         "circuit's maximum is the inverter's continuous output current rating: 690.8(A)(3) in 2017, "
                         "690.8(A)(1)(e) and 705.28(A) in 2020, 705.28(A) in 2023; its wire 125 percent (705.28(B)) and its device 125 percent "
                         "(705.30) in 2020 and 2023. Believed to match; check your book",
    "values": {"short-circuit multiplier": 1.25, "wire before conditions of use": 1.25, "device minimum": 1.25,
               "inverter output wire and device": 1.25},
})
tables.TABLES.setdefault("pv_source_fuse_rule", {
    "basis": "rule",
    "believed_to_match": "690.9(A): no source-circuit fuse is needed where the current that can flow back into a "
                         "faulted string from every other source is no more than the wire's ampacity and the "
                         "module's maximum series fuse rating (the Exception in 2017; a list item of 690.9(A) in 2020 "
                         "and 2023). A fuse used is at least 125 percent of the circuit's maximum and no larger than "
                         "the module's maximum series fuse rating (its listing). Believed to match; check your book",
    "values": {"backfeed per other string": "short-circuit current x 1.25"},
})

# ---------------------------------------------------------------- the pack's own figures (not code values)
tables.TABLES.setdefault("pv_design_figures", {
    "basis": "rule",
    "believed_to_match": "Not a code value. The pack's own figures for solar design checks: 35 C of cell rise over "
                         "the air for the hot-day working voltage (the heavy end for modules mounted close to a "
                         "roof; open racks run cooler); 0.06 percent per C, the most a mainstream silicon module's "
                         "current coefficient adds, so a power coefficient stands in for a working-voltage "
                         "coefficient only with that added; 1.10, the most an inverter's published maximum continuous "
                         "output current runs over kW / (1.732 x nominal volts), because many hold their power down "
                         "to a low line voltage. Check the module and inverter data sheets",
    "values": {"cell rise over air C": 35, "current coefficient allowance pct per C": 0.06,
               "inverter current over nominal": 1.10},
})

PV_TABLES = ("pv_voltage_temperature_factors", "pv_max_system_voltage", "pv_circuit_current_rules",
             "pv_source_fuse_rule", "pv_design_figures")

EDITION_NOTE = ("This pack keys NEC 2017 and 2023. NEC 2020 is described here but has no tables of its own: a 2020 "
                "job is held and worked on both keyed editions. NEC 2026 is not keyed.")


def figure(name: str) -> float:
    return float(tables.lookup("pv_design_figures", name))


def rule(table: str, name: str):
    return tables.lookup(table, name)


def edition() -> int:
    """The keyed edition this run reads: 2017 or 2023 (edition_policy picks it from the job)."""
    return tables.active_edition()


def temperature_c(inputs: dict, key: str, low: float, high: float) -> tuple[float, str]:
    """A design temperature from a nested {"ambient_c": x} or {"ambient_f": x}. Below-zero temperatures are real here,
    and the shared guard lets a negative through only under those exact names, so the reading sits one level down."""
    if key not in inputs or inputs[key] in ("", None):
        raise ValueError(f"Missing input: {key}. Ask the user for it as {{\"ambient_c\": ...}} or "
                         "{\"ambient_f\": ...}. Do not guess.")
    box = inputs[key]
    if not isinstance(box, dict):
        raise ValueError(f"Input '{key}' takes the temperature as {{\"ambient_c\": -23}} or {{\"ambient_f\": -10}}, "
                         f"got {box!r}. Ask which unit they read it in.")
    has_c = box.get("ambient_c") not in (None, "")
    has_f = box.get("ambient_f") not in (None, "")
    if has_c == has_f:
        raise ValueError(f"Input '{key}' needs exactly one of ambient_c or ambient_f. Ask which unit they have.")
    if has_c:
        c = need(box, "ambient_c", minimum=low, maximum=high)
        return c, f"{c:g} C"
    f = need(box, "ambient_f", minimum=low * 9 / 5 + 32, maximum=high * 9 / 5 + 32)
    c = (f - 32) * 5 / 9
    return c, f"{f:g} F ({c:.1f} C)"


def location_word(raw) -> str:
    """What the array is on: a one- or two-family dwelling, another building, or not on a building."""
    word = " ".join(str(raw).strip().lower().replace("-", " ").replace("_", " ").split())
    dwelling = ("dwelling", "house", "home", "residence", "residential", "one family dwelling",
                "two family dwelling", "one or two family dwelling", "one and two family dwelling", "single family",
                "duplex")
    building = ("building", "other building", "commercial", "commercial building",
                "commercial roof", "multifamily", "apartment", "warehouse", "carport on a building")
    ground = ("ground", "ground mount", "ground mounted", "not on a building", "field", "solar farm", "pole mount")
    if word in dwelling:
        return "dwelling"
    if word in building:
        return "building"
    if word in ground:
        return "ground"
    raise ValueError(f"Input 'mounted_on' is {raw!r}. Say one of: one- or two-family dwelling, other building, or "
                     "ground (not on or in a building). Ask the user: a bare roof could be a house or not. A carport or canopy on its own is ground; "
                     "one attached to a building is a building.")


LOCATION_WORDS = {"dwelling": "a one- or two-family dwelling", "building": "a building other than a dwelling",
                  "ground": "the ground, not on or in a building"}


def inverter_current(inputs: dict, r, *, line="inverter output"):
    """(light, heavy, how) for the inverters' total continuous output current. The nameplate figure is one number;
    kW with volts and phase is worked both ends, because kW / (1.732 x V) is at nominal volts and many inverters
    publish a higher maximum (pv_design_figures). Returns light == heavy when the nameplate was given."""
    from . import core
    count = need(inputs, "inverters", int, 1, minimum=1, maximum=500)
    has_amps = inputs.get("inverter_output_amps") not in (None, "")
    has_kw = inputs.get("inverter_kw") not in (None, "")
    if has_amps and has_kw:
        raise ValueError("Give the inverter's continuous output current (inverter_output_amps) or its kW "
                         "(inverter_kw), not both. The data sheet's current is the one the code uses.")
    if has_amps:
        each = need(inputs, "inverter_output_amps", minimum=1, maximum=3000)
        total = each * count
        r.step(f"Inverter continuous output current, {line}",
               "inverters x continuous output current rating off the data sheet",
               f"{count} x {core.fmt(each)} A", f"{core.fmt(total)} A")
        return total, total, "nameplate"
    if not has_kw:
        raise ValueError("Missing input: inverter_output_amps. Read the inverter's maximum continuous output current "
                         "off its data sheet, in amps per inverter. If they only have kW, give inverter_kw with volts "
                         "and phase. Do not guess.")
    kw = need(inputs, "inverter_kw", minimum=0.1, maximum=5000)
    phase = core.phase_of(need(inputs, "phase", str))
    volts = core.line_to_line(need(inputs, "volts", minimum=100, maximum=1000), phase)
    if kw * 1000 / (volts * (core.SQRT3 if phase == 3 else 1)) > 3000:
        raise ValueError(f"{kw:g} kW at {volts:g} V is over 3,000 A per inverter. Is that the plant total? Give one "
                         "inverter's kW and the count in inverters.")
    each = kw * 1000 / (volts * (core.SQRT3 if phase == 3 else 1))
    over = figure("inverter current over nominal")
    r.use_table("pv_design_figures")
    light = each * count
    heavy = light * over
    form = "kW x 1000 / (1.732 x volts)" if phase == 3 else "kW x 1000 / volts"
    r.step(f"Inverter output current from kW, {line} (an estimate, worked both ends)",
           f"{form}, times the inverters; the heavy end x {over:g}, the pack's figure for a data sheet maximum "
           "above the nominal current",
           f"{count} x {core.fmt(kw)} kW at {core.fmt(volts)} V: light {core.fmt(light)} A, heavy "
           f"{core.fmt(light)} x {over:g} = {core.fmt(heavy)} A",
           f"{core.fmt(light)} A to {core.fmt(heavy)} A")
    return light, heavy, "kw"


def edition_lines(rows: list[tuple[str, str, str, str]]) -> list[str]:
    """Worksheet lines for the 'which code applies' record: (rule, 2017, 2020, 2023)."""
    out = []
    for name, e17, e20, e23 in rows:
        out.append(f"{name}. NEC 2017: {e17}. NEC 2020: {e20}. NEC 2023: {e23}. Believed to match; check your book.")
    return out
