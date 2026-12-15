"""Turn a printed, phase-assigned panel schedule into commercial-service-study load rows.

The agent reads the drawing and marks each row continuous, nonlinear and its demand category. This module
never guesses those from a load name. It does the arithmetic: the connection each row's printed phases imply,
the receptacle demand, the per-phase totals, the nonlinear share, the current-carrying conductor count and a
labeled harmonic allowance, and it writes them in the shape commercial-service-study reads.
"""

import re
from decimal import Decimal
from fractions import Fraction
from math import ceil

from .calc_commercial_service_study import CONNECTIONS, PHASES
from .commercial_edition_sources import SUPPORTED_EDITIONS
from .core import Result, edge_pct, register, yes_no

D = Decimal
METHOD_ID = "panel-schedule-loads-v1"
CONTINUOUS = Fraction(5, 4)
RECEPTACLE_FULL_VA = Fraction(10000)
RECEPTACLE_REMAINDER = Fraction(1, 2)
HARMONIC_ALLOWANCE = Fraction(1, 2)
MAX_STUDY_LOADS = 200
DEMAND_CATEGORIES = ("receptacle", "none")
UNITS = {"VA": Fraction(1), "kVA": Fraction(1000)}
PLAIN = re.compile(r"(?:0|[1-9][0-9]{0,9})(?:\.[0-9]{1,6})?")
THOUSANDS = re.compile(r"[1-9][0-9]{0,2}(?:,[0-9]{3})+(?:\.[0-9]{1,6})?")
# The edition's own numbering for the two rules this method applies.
RULES = {
    2017: {"receptacle": "Table 220.44", "count": "310.15(B)(5)(a) and (c)", "neutral": "220.61(A)"},
    2023: {"receptacle": "Table 220.47", "count": "310.15(E)(1) and (3)", "neutral": "220.61(A)"},
}

EXAMPLE = {
    "nec_edition": 2023,
    "line_to_line_voltage_v": "208",
    "line_to_neutral_voltage_v": "120",
    "system_basis": "ABC four-wire wye",
    "schedule_source": "fictional Panel LP schedule on sheet E-601",
    "phase_load_unit": "VA",
    "panel_circuits": [
        {"circuit_number": "1", "load_name": "SALES LTG", "poles": 1, "trip": "20", "phase_a": "1800",
         "load_classification": "L", "continuous": True, "nonlinear": True, "demand_category": "none",
         "source": "Fictional E-601 Panel LP ckt 1, 1,800 VA on A. LED lighting, continuous per the lighting note."},
        {"circuit_number": "2", "load_name": "REC", "poles": 1, "trip": "20", "phase_b": "1440",
         "load_classification": "R", "continuous": False, "nonlinear": False, "demand_category": "receptacle",
         "source": "Fictional E-601 Panel LP ckt 2, eight receptacles at 180 VA on B."},
        {"circuit_number": "3,5", "load_name": "WH-1", "poles": 2, "trip": "30", "phase_c": "2250",
         "phase_a": "2250", "load_classification": "M", "continuous": True, "nonlinear": False,
         "demand_category": "none", "source": "Fictional E-601 Panel LP ckts 3/5, water heater WH-1, 208 V."},
        {"circuit_number": "7,9,11", "load_name": "RTU-1", "poles": 3, "trip": "40", "phase_a": "3000",
         "phase_b": "3000", "phase_c": "3000", "load_classification": "M", "continuous": True, "nonlinear": False,
         "demand_category": "none", "source": "Fictional E-601 Panel LP ckts 7/9/11, rooftop unit RTU-1."},
    ],
}


def text(value) -> str | None:
    return value.strip() if isinstance(value, str) and value.strip() else None


def quantity(value, where: str) -> Fraction:
    """A printed VA or kVA cell. A blank cell is no load on that phase."""
    if value is None or value == "":
        return Fraction(0)
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise ValueError(f"{where} should be the number printed on the schedule.")
    raw = str(value).strip()
    if THOUSANDS.fullmatch(raw):
        raw = raw.replace(",", "")
    if not PLAIN.fullmatch(raw):
        raise ValueError(f"{where} is {value!r}. Give the plain number printed on the schedule, with no unit.")
    return Fraction(D(raw))


def decimal_text(value: Fraction, places: int = 3) -> str:
    """Exact when it ends within `places` decimals, else rounded up at `places`."""
    whole = ceil(value * 10**places)
    base, fraction = divmod(abs(whole), 10**places)
    digits = f"{base}.{fraction:0{places}d}".rstrip("0").rstrip(".")
    return ("-" if whole < 0 else "") + digits


def _study_amount(totals, group, value: Fraction) -> str:
    """Distribute a single 12-place ceiling across electrically equivalent legs."""
    before = totals.get(group, Fraction(0))
    after = totals[group] = before + value
    scale = 10**12
    units = ceil(after * scale) - ceil(before * scale)
    return decimal_text(Fraction(units, scale), 12)


def amps_text(value: Fraction) -> str:
    """Kept exact through four decimals (3.7625 A); a longer value is rounded up to the next 0.01 A (3.34 A)."""
    if (value * 10**4).denominator == 1:
        return decimal_text(value, 4)
    return decimal_text(value, 2)


def kva(value: Fraction) -> str:
    return decimal_text(value / 1000, 3)


def pct(part: Fraction, whole: Fraction) -> str:
    return edge_pct(float(part / whole * 100), lines=(50.0,), places=1) + "%"


def row_label(index: int, row) -> str:
    number, name = row.get("circuit_number"), text(row.get("load_name"))
    return f"Row {index} (ckt {number} {name})" if name else f"Row {index} (ckt {number})"


def empty_breaker_cell(value) -> bool:
    """A blank or printed dash can mark an empty breaker cell. A number never does."""
    return value is None or (isinstance(value, str) and all(c in "-—–" for c in value.strip()))


def read_row(index: int, row, unit: Fraction) -> dict:
    if not isinstance(row, dict):
        raise ValueError(f"Row {index} must be a named set of the schedule's fields.")
    number = row.get("circuit_number")
    if isinstance(number, bool) or not isinstance(number, (int, str)) or not str(number).strip():
        raise ValueError(f"Row {index} needs circuit_number as printed on the schedule.")
    name = text(row.get("load_name"))
    if name is None:
        raise ValueError(f"Row {index} (ckt {number}) needs load_name as printed on the schedule.")
    label = row_label(index, row)
    poles = row.get("poles")
    empty_position = row.get("empty_position", False)
    if type(empty_position) is not bool:
        raise ValueError(f"{label}: empty_position must be true or false.")
    if not empty_position and (type(poles) is not int or poles not in (1, 2, 3)):
        raise ValueError(f"{label} needs poles as printed: 1, 2 or 3.")
    trip = row.get("trip")
    classification = row.get("load_classification")
    if classification is not None and not isinstance(classification, str):
        raise ValueError(f"{label}: load_classification is the printed text, such as L, R or M.")
    phase_va = {p: quantity(row.get(f"phase_{p.lower()}"), f"{label} phase_{p.lower()}") * unit for p in PHASES}
    loaded = [p for p in PHASES if phase_va[p] > 0]
    judgments = {key: row.get(key) for key in ("continuous", "nonlinear", "demand_category")}
    source = text(row.get("source"))
    pf, direction = row.get("power_factor"), row.get("reactive_direction")
    entry = {"index": index, "label": label, "circuit_number": str(number).strip(), "poles": poles, "trip": trip,
             "load_classification": classification, "phase_va": phase_va, "loaded": loaded, "source": source}
    printed_phase = any(row.get(f"phase_{p.lower()}") not in (None, "") for p in PHASES)
    if empty_position:
        if (name.casefold() != "space" or not re.fullmatch(r"[0-9]+", str(number).strip())
                or int(number) <= 0 or poles is not None or not empty_breaker_cell(trip)
                or not all(empty_breaker_cell(row.get(key)) for key in ("poles_printed", "trip_printed"))
                or classification or not source or loaded or not printed_phase):
            raise ValueError(f"{label}: an empty position needs a sourced SPACE at one circuit number, with an "
                             "explicit zero phase load and blank or dashed breaker cells.")
        entry["empty_position"] = {"circuit_number": entry["circuit_number"], "load_name": name,
                                   "poles": None, "poles_printed": text(row.get("poles_printed")),
                                   "trip": None, "trip_printed": text(row.get("trip_printed")) or text(trip),
                                   "source": source}
        entry["empty_position"].update({f"phase_{p.lower()}": row[f"phase_{p.lower()}"] for p in PHASES
                                        if row.get(f"phase_{p.lower()}") not in (None, "")})
        return entry
    if not loaded:
        if not printed_phase and name.casefold() not in ("spare", "space"):
            raise ValueError(f"{label} has no printed phase load. Check the schedule and enter the printed values. "
                             "A blank row cannot establish zero load. Nothing was calculated.")
        if name.casefold() not in ("spare", "space"):
            entry["unresolved_zero"] = not (source and text(row.get("no_load_basis")))
        return entry
    missing = [key for key, value in judgments.items() if value is None]
    if missing:
        raise ValueError(
            f"{label} is missing {', '.join(missing)}. Read the drawing and mark each loaded row: continuous "
            "(true or false), nonlinear (true or false) and demand_category (receptacle or none). Fieldcraft "
            "does not guess these from the load name. Nothing was calculated.")
    continuous = yes_no(judgments["continuous"], f"{label} continuous")
    nonlinear = yes_no(judgments["nonlinear"], f"{label} nonlinear")
    category = judgments["demand_category"]
    if category not in DEMAND_CATEGORIES:
        raise ValueError(f"{label}: demand_category is 'receptacle' (the receptacle demand table) or 'none' "
                         "(counted at its full value).")
    if category == "receptacle" and continuous:
        raise ValueError(f"{label} is marked both continuous and receptacle. The receptacle demand factor is for "
                         "the general receptacle load. If this receptacle load is continuous, mark demand_category "
                         "none so it counts at full value with the 125% continuous factor.")
    if source is None:
        raise ValueError(f"{label} needs a source naming the sheet, panel and circuit it was read from.")
    if pf is None and direction is None:
        pf_text, direction = "1", "unity"
    else:
        pf_value = quantity(pf, f"{label} power_factor") if pf is not None else None
        if (pf_value is None or not 0 < pf_value <= 1 or direction not in ("unity", "leading", "lagging")
                or (pf_value == 1) != (direction == "unity")):
            raise ValueError(f"{label}: give power_factor with reactive_direction. PF 1 is unity; below 1 is "
                             "leading or lagging. Leave both out when the schedule gives VA only.")
        pf_text = decimal_text(pf_value, 6)
    if poles != len(loaded):
        raise ValueError(f"{label} prints load on {len(loaded)} phase(s) ({', '.join(loaded)}) but has {poles} "
                         f"pole(s). Read the row again. A load on part of a multi-pole row needs its own row.")
    if poles > 1 and len({phase_va[p] for p in loaded}) != 1:
        shown = ", ".join(f"{p} {decimal_text(phase_va[p])} VA" for p in loaded)
        raise ValueError(f"{label} prints different load on its phases ({shown}). A line-to-line or three-phase "
                         "load draws the same current on each pole. Read the row again; if part of the load uses "
                         "the neutral, enter that part as its own row.")
    entry.update(continuous=continuous, nonlinear=nonlinear, category=category, power_factor=pf_text,
                 reactive_direction=direction)
    return entry


def connections(entry) -> list[str]:
    loaded = entry["loaded"]
    if len(loaded) == 1:
        return [f"{loaded[0]}-N"]
    if len(loaded) == 2:
        return [c for c in CONNECTIONS if set(c.split("-")) == set(loaded)]
    return ["A-B", "B-C", "C-A"]


@register("panel-schedule-loads",
          "Printed phase-assigned panel schedule rows to commercial-service-study load rows, nonlinear share and "
          "conductor count.",
          EXAMPLE, contract=True, method_edition=2023, supported_editions=SUPPORTED_EDITIONS)
def calculate(inputs, *, edition):
    ll = quantity(inputs.get("line_to_line_voltage_v"), "line_to_line_voltage_v")
    ln = quantity(inputs.get("line_to_neutral_voltage_v"), "line_to_neutral_voltage_v")
    if not 0 < ln <= ll <= 1000 or abs(float(ll) - 3 ** 0.5 * float(ln)) > float(ll) * 0.02:
        raise ValueError("The voltages do not fit an ordinary four-wire wye (for example 208 and 120, or 480 "
                         "and 277). Read them from the panel heading.")
    system = text(inputs.get("system_basis"))
    if system is None or system.lower() != "abc four-wire wye":
        raise ValueError("Set system_basis to 'ABC four-wire wye' after confirming the panel is a three-phase "
                         "four-wire wye. Say in the load basis if the phase sequence is assumed.")
    schedule = text(inputs.get("schedule_source"))
    if schedule is None:
        raise ValueError("Supply schedule_source naming the panel schedule and sheet the rows were read from.")
    unit_name = inputs.get("phase_load_unit")
    if unit_name not in UNITS:
        raise ValueError("Supply phase_load_unit as 'VA' or 'kVA', the unit the schedule prints its phase loads in.")
    rows = inputs.get("panel_circuits")
    if not isinstance(rows, list) or not rows:
        raise ValueError("Supply panel_circuits, one row per printed circuit or part of a circuit.")
    entries = [read_row(i, row, UNITS[unit_name]) for i, row in enumerate(rows, 1)]
    loaded = [e for e in entries if e["loaded"]]
    if not loaded:
        raise ValueError("No row prints any load. Read the schedule's phase columns again.")
    if edition is None:
        result = Result("panel-schedule-loads", "Panel schedule to study loads", {}, {"method_id": METHOD_ID})
        result.check("Code basis", False, "Establish a supported NEC edition (2017 or 2023) for the job, the same "
                     "one the commercial service study will use. The receptacle demand and conductor count rules "
                     "follow it.", state="hold")
        return result
    rules = RULES[edition]
    result = Result("panel-schedule-loads", f"Panel schedule to study loads, NEC {edition}", {},
                    {"method_id": METHOD_ID})
    unresolved = [e["label"] for e in entries if e.get("unresolved_zero")]
    if unresolved:
        result.check("Unresolved zero-load rows", False,
                     f"{'; '.join(unresolved)}. Verify what the named circuits serve. Record a source and "
                     "no_load_basis before excluding them from demand, or supply the missing loads. "
                     "The totals cover only the populated rows.", state="hold")
    result.warn("The continuous, nonlinear and receptacle marks are the reader's judgment from the drawing. "
                "Check them against the schedule and notes before relying on the study.")

    # Receptacle demand: the whole receptacle group at 100% up to 10 kVA and 50% above, shared in proportion.
    receptacle = sum((sum(e["phase_va"].values()) for e in loaded if e["category"] == "receptacle"), Fraction(0))
    demand = min(receptacle, RECEPTACLE_FULL_VA) + max(receptacle - RECEPTACLE_FULL_VA, 0) * RECEPTACLE_REMAINDER
    factor = demand / receptacle if receptacle else Fraction(1)
    result.step(f"Receptacle demand, NEC {edition} {rules['receptacle']}",
                "first 10,000 VA at 100%, the remainder at 50%, shared across the receptacle rows in proportion",
                f"{decimal_text(receptacle)} VA connected", f"{decimal_text(demand)} VA demand")

    loads, connected, demand_va = [], {p: Fraction(0) for p in PHASES}, {p: Fraction(0) for p in PHASES}
    neutral_demand = {p: Fraction(0) for p in PHASES}
    harmonic = {p: Fraction(0) for p in PHASES}
    neutral_harmonic = Fraction(0)
    study_totals = {}
    totals = {"connected": Fraction(0), "demand": Fraction(0), "ln": Fraction(0),
              "nl_connected": Fraction(0), "nl_demand": Fraction(0), "nl_ln": Fraction(0)}
    for e in loaded:
        row_factor = factor if e["category"] == "receptacle" else Fraction(1)
        weight = CONTINUOUS if e["continuous"] else Fraction(1)
        row_connected = sum(e["phase_va"].values())
        row_demand = row_connected * row_factor * weight
        totals["connected"] += row_connected
        totals["demand"] += row_demand
        if e["nonlinear"]:
            totals["nl_connected"] += row_connected
            totals["nl_demand"] += row_demand
        legs = connections(e)
        line_to_neutral = legs[0].endswith("-N")
        if line_to_neutral:
            totals["ln"] += row_connected
            if e["nonlinear"]:
                totals["nl_ln"] += row_connected
        for p in e["loaded"]:
            connected[p] += e["phase_va"][p]
            demand_va[p] += e["phase_va"][p] * row_factor * weight
            if line_to_neutral:
                neutral_demand[p] += e["phase_va"][p] * row_factor * weight
        # A line-to-line row carries its whole VA at line-to-line voltage, so the study puts its full current on
        # both phases. A three-pole row prints one third on each phase, which is each equal leg.
        leg_va = e["phase_va"][e["loaded"][0]] if len(legs) == 3 else row_connected
        for leg in legs:
            source = e["source"]
            if len(legs) == 3:
                source += f" Three-pole load entered as three equal line-to-line legs; this is leg {leg}."
            if row_factor != 1:
                source += (f" Receptacle demand applied: {decimal_text(leg_va)} VA x "
                           f"{decimal_text(row_factor, 6)} ({rules['receptacle']}).")
            group = (leg, e["continuous"], e["power_factor"], e["reactive_direction"])
            loads.append({"connection": leg, "apparent_va": _study_amount(study_totals, group, leg_va * row_factor),
                          "power_factor": e["power_factor"], "reactive_direction": e["reactive_direction"],
                          "classification": "continuous" if e["continuous"] else "noncontinuous",
                          "source": source})
            if e["nonlinear"]:
                volts = ln if line_to_neutral else ll
                allowance = HARMONIC_ALLOWANCE * leg_va / volts
                for p in leg.split("-"):
                    if p != "N":
                        harmonic[p] += allowance
                if line_to_neutral:
                    neutral_harmonic += allowance
        kind = ("line to neutral" if line_to_neutral else "line to line" if len(legs) == 1
                else "three-phase, three equal line-to-line legs")
        marks = ", ".join(("continuous" if e["continuous"] else "noncontinuous",
                           "nonlinear" if e["nonlinear"] else "linear",
                           "receptacle demand" if e["category"] == "receptacle" else "full value"))
        result.step(f"{e['label']}: {' '.join(legs)}, {kind}", marks,
                    " + ".join(f"{p} {decimal_text(e['phase_va'][p])} VA" for p in e["loaded"]),
                    f"{decimal_text(leg_va * row_factor)} VA per study row")
    if len(loads) > MAX_STUDY_LOADS:
        raise ValueError(f"This schedule makes {len(loads)} study rows; commercial-service-study takes up to "
                         f"{MAX_STUDY_LOADS}. Split the study by panel.")
    skipped = [e["label"] for e in entries if not e["loaded"]]
    if skipped:
        result.step("Printed zeros and blank spares or spaces left out", "", "", "; ".join(skipped))

    # The neutral counts only when nonlinear load is the major portion (more than half). Every measure is checked
    # and the neutral counts if any one of them is over half.
    measures = [("connected load", totals["nl_connected"], totals["connected"]),
                ("demand load", totals["nl_demand"], totals["demand"])]
    if totals["ln"]:
        measures.append(("line-to-neutral connected load", totals["nl_ln"], totals["ln"]))
    shares = [(name, part, whole, part * 2 > whole) for name, part, whole in measures]
    stated = "; ".join(f"{pct(part, whole)} of the {kva(whole)} kVA {name} ({kva(part)} kVA nonlinear)"
                       for name, part, whole, _ in shares)
    over = [name for name, _, _, is_over in shares if is_over]
    count = 4 if over else 3
    if over:
        reason = (f"Nonlinear load is more than half of the {' and the '.join(over)}: {stated}. Under NEC {edition} "
                  f"{rules['count']} the neutral of a 3-phase 4-wire wye then counts as a current-carrying "
                  "conductor, so the count is 4.")
    else:
        reason = (f"Nonlinear load is not the major portion (more than half) by any measure: {stated}. Under NEC "
                  f"{edition} {rules['count']} the neutral of this 3-phase 4-wire wye carries mainly the unbalanced "
                  "current and is not counted, so the count is 3.")
    result.step("Nonlinear share and current-carrying conductors", "neutral counts when nonlinear load is more than "
                "half by any measure", stated, f"{count} current-carrying conductors")

    harmonic_text = {p: amps_text(harmonic[p]) for p in PHASES}
    per_phase = "; ".join(f"phase {p} {decimal_text(harmonic[p] * 2, 4)} A nonlinear x 0.5 = {harmonic_text[p]} A"
                          for p in PHASES)
    neutral_bound = amps_text(neutral_harmonic)
    neutral_words = (f"Neutral bound {neutral_bound} A: every line-to-neutral nonlinear allowance is taken as "
                     "triplen, so the three phases add in the neutral.")
    if count == 3 and neutral_harmonic:
        result.check("Neutral exclusion from conductor count", False,
                     "The schedule suggests three current-carrying conductors, but the modeled neutral harmonic "
                     f"allowance is {neutral_bound} A. Verify neutral treatment and the harmonic basis before "
                     "using a three-conductor service comparison. Do not replace the allowance with zero.",
                     state="hold")
    label = "Assumed by Fieldcraft's panel-schedule-loads method; not the engineer's or utility's record."
    harmonic_basis = (f"{label} The drawing gives no harmonic data. Allowance: harmonic RMS current equal to 50% of "
                      f"the fundamental current of the rows marked nonlinear, from their connected load. {per_phase}. "
                      f"Line-to-line nonlinear rows count on both of their phases. {neutral_words}")
    worst = max(PHASES, key=lambda p: neutral_demand[p])
    neutral_min = neutral_demand[worst] / ln
    neutral_basis = (f"Fieldcraft reconstruction from {schedule} under {rules['neutral']}, not the engineer's neutral "
                     f"calculation: the largest phase's line-to-neutral demand with continuous rows at 125% and no "
                     f"neutral reduction. Phase {worst}: {decimal_text(neutral_demand[worst])} VA / "
                     f"{decimal_text(ln)} V = {amps_text(neutral_min)} A.")
    receptacle_words = (f"Receptacle rows total {decimal_text(receptacle)} VA; NEC {edition} {rules['receptacle']} "
                        f"takes the first 10,000 VA at 100% and the rest at 50%, {decimal_text(demand)} VA, shared "
                        "in proportion" if receptacle else "No row is marked receptacle demand")
    load_basis = (f"Fieldcraft reconstruction from {schedule}, not the engineer's phase calculation. Each circuit is "
                  f"placed on the phase or phases the schedule prints (connected "
                  f"{' / '.join(kva(connected[p]) for p in PHASES)} kVA on A / B / C). Continuous, nonlinear and "
                  "receptacle marks were read from the drawing for each row (see each row's source); continuous rows "
                  f"take 125% in the study. {receptacle_words}. Line-to-line loads are entered at full line-to-line "
                  "current on both phases; three-pole loads as three equal line-to-line legs. Assumed where a row "
                  "gives none: power factor 1 (the schedule gives VA only, and the study's sizing sums current "
                  "magnitudes). Total demand used: "
                  f"{kva(totals['demand'])} kVA.")
    block = {
        "line_to_line_voltage_v": decimal_text(ll, 6),
        "line_to_neutral_voltage_v": decimal_text(ln, 6),
        "system_basis": "ABC four-wire wye",
        "load_basis": load_basis,
        "load_basis_edition": edition,
        "load_basis_established": not unresolved,
        "loads": loads,
        "phase_harmonic_bound_a": harmonic_text,
        "neutral_harmonic_bound_a": neutral_bound,
        "harmonic_basis": harmonic_basis,
        "current_carrying_conductors": count,
        "neutral_minimum_a": amps_text(neutral_min),
        "neutral_minimum_basis": neutral_basis,
    }
    if count == 3 and not neutral_harmonic:
        block["neutral_exclusion_basis"] = f"Fieldcraft reading of {schedule}, not the engineer's statement. {reason}"
    result.answer.update({
        "connected_va_by_phase": {p: decimal_text(connected[p]) for p in PHASES},
        "demand_va_by_phase": {p: decimal_text(demand_va[p]) for p in PHASES},
        "receptacle_connected_va": decimal_text(receptacle),
        "receptacle_demand_va": decimal_text(demand),
        "nonlinear_share": {name: pct(part, whole) for name, part, whole, _ in shares},
        "current_carrying_conductors": count,
        "current_carrying_conductors_reason": reason,
        "study_load_rows": len(loads),
        "commercial_service_study_input": block,
    })
    empty_positions = [entry["empty_position"] for entry in entries if "empty_position" in entry]
    if empty_positions:
        result.answer["empty_panel_positions"] = empty_positions
    result.warn("Merge commercial_service_study_input into the commercial-service-study input with the same "
                "nec_edition or jurisdiction. Conductors, terminals, insulation, ambient, the service device and "
                "fault data still come from the drawing or are labeled assumed there.")
    return result
