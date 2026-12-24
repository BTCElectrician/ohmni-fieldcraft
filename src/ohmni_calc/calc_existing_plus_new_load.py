"""Existing plus new load: a demand figure already found for an existing service or feeder, times 1.25, plus the
new load, against the rating of the service or the ampacity of the feeder.

This is the method the code gives for existing loads (220.87 and its Exception; the pack's 1.25, 15 minute, 30 day
and one year figures were checked against the printed NFPA 70-2017 on 2026-11-20 and NFPA 70-2023 on
2026-12-10). load-study works the same
rule from raw meter readings. This calculator starts one step later, from a figure somebody already took off a
meter or a printed load study: a 220.87 load schedule on a switchboard sheet, a utility's demand letter, an
engineer's study. It does the arithmetic the way the study counts it, and then again at this pack's heavy end for
what nobody measured, so a study that only fits on its own assumptions reads MARGINAL and says what clears it.

  As the study counts it: existing peak (kW at its power factor, or kVA, or amps) plus what the record did not
    see, times 1.25, plus each new load at its demand (times 1.25 when it is continuous, this pack's line), less
    the loads coming out, against the lower of the rating and the conductor ampacity.
  Higher study scenario: an assumed power factor worked at 0.80, a figure not from the highest loaded phase raised by the
    pack's phase allowance (10 percent, 25 on 120/240 and 220 to 250 V three-phase), year data on half-hour or
    hourly demand raised 10 or 15 percent, a single-phase new load counted on one phase, and no credit for a load
    coming out. The design's own demand reductions on the new load stand; the
    connected total is shown beside them.
  The conditions of the rule are checked one by one: the record (a year, or 30 days or more), and on the 30 day way
    the building in use, the larger of the heating or cooling load in the figure, and no solar or peak shaving.

Doubt is MARGINAL, never a flag, and every MARGINAL reason says how to clear it. A failure stays a failure.
"""
from __future__ import annotations

from . import calc_load_study  # noqa: F401  defines the load_study_* tables read here
from . import svg, tables
from .core import SQRT3, Result, edge_pct, fmt, line_to_line, need, phase_of, register, yes_no, article

NAME = "existing-plus-new-load"

_PA = tables.TABLES["load_study_phase_allowance"]["values"]
ALLOW_HIGH = float(_PA["percent over, 120/240 and 220 to 250 V three-phase"])
ALLOW_208 = float(_PA["percent over, 208Y/120 three-phase"])
ALLOW = float(_PA["percent over, everywhere else"])
_PF = tables.TABLES["load_study_power_factor"]["values"]
PF_NOT_GIVEN = float(_PF["when not given"])
PF_TOP = float(_PF["highest worked"])
_RULE = tables.TABLES["load_study_rule"]["values"]
EXISTING_MULT = float(_RULE["existing peak multiplier"])
LEAST_DAYS = int(_RULE["the 30 day way, least days"])
CONT_MULT = float(tables.TABLES["load_study_continuous_new_load"]["values"]["continuous new load multiplier"])
_RAISE = tables.TABLES["load_study_coarse_raise"]["values"]
RAISE_30 = float(_RAISE["over 15 up to 30 minutes, percent"])
RAISE_60 = float(_RAISE["over 30 up to 60 minutes, percent"])

RULE_FOLLOWED = ("NEC 220.87 and its Exception: the 1.25, the 15 minute demand, the 30 days and the year were "
                 "checked against the printed NFPA 70-2017 on 2026-11-20 and the printed NFPA 70-2023 on 2026-12-10, "
                 "which keeps the same numbers at 220.87. The 1.25 on a continuous new load is this pack's reading "
                 "of the feeder and service rules.")

EXAMPLE = {
    "service_or_feeder": "service",
    "phase": 3,
    "volts": 480,
    "rating_amps": 1200,
    "existing_basis": "30 day",
    "existing_source": "Fictional sheet E-601, Switchboard MSB load schedule, peak demand row and note 1.",
    "existing_peak_kw": 520,
    "existing_power_factor": 0.9,
    "existing_power_factor_basis": "assumed",
    "existing_on_highest_phase": "no",
    "recording_days": 34,
    "building_in_use": "yes",
    "heating_cooling_included": "yes",
    "onsite_generation_or_peak_shaving": "no",
    "new_loads": [
        {"name": "Panel DP-2", "source": "Fictional E-601 load schedule, added load row.", "kva": 85,
         "continuous": "yes", "phase": 3},
        {"name": "Panel LP-4", "source": "Fictional E-601 load schedule, added load row; racks derated per note 3.",
         "kva": 40, "demand_kva": 30, "demand_basis": "Fictional note 3: racks counted at half their nameplate.",
         "continuous": "yes", "phase": 3},
    ],
    "removed_loads": [
        {"name": "Old server racks", "source": "Fictional E-601 load schedule, removed load row, note 4.",
         "kva": 12, "figure_basis": "estimated", "ran_during_recording": "yes"},
    ],
}

TALK = [
    "Where does the existing figure come from: a load study printed on the drawings, the utility, or a meter "
    "somebody read? Give me the sheet or the document and the row.",
    "Was it a year of maximum demand data, or a recording of 30 days or more? If 30 days, how many days and the "
    "dates?",
    "Is the figure in kW, kVA, or amps? If kW, what power factor did the study use, and was it measured or assumed?",
    "Is this a system total or the highest loaded phase? For highest-phase power, did the source measure just "
    "that phase at a stated voltage, or convert its amps to equivalent system power?",
    "On the 30 day way: was the building in use while it recorded, was the larger of the heating or cooling load "
    "running or added in, and does the service have solar, a generator in parallel, or any peak shaving?",
    "On a year of data: what demand interval does the record use, 15, 30, or 60 minutes?",
    "Is this a service or a feeder? What is the rating in amps, and for a feeder the ampacity of its conductors?",
    "Single-phase or three-phase, and the volts line to line?",
    "Each new load: its name, where it is printed, its kVA or VA or amps, whether it runs three hours or more, and "
    "whether it is single-phase or three-phase. If the design counts it at a lower demand, the demand figure and "
    "why.",
    "Anything coming out: its figure, where it is printed, whether that figure was measured or estimated, and "
    "whether it was running while the existing figure was recorded.",
]

UNKNOWN_WORDS = ("unknown", "not known", "not stated", "not given", "don't know", "dont know", "?")
BASIS_WORDS = {
    "year": ("year", "1 year", "one year", "a year", "12 months", "twelve months", "annual"),
    "30 day": ("30 day", "30 days", "30-day", "30_day", "30day", "thirty day", "thirty days", "recording"),
}


def _tri(inputs, key) -> str:
    """yes, no, or unknown. A missing value is asked for, never assumed."""
    raw = inputs.get(key)
    if raw in (None, ""):
        raise ValueError(f"Missing input: {key}. Ask the user: yes, no, or unknown. Do not guess.")
    if isinstance(raw, str) and raw.strip().lower() in UNKNOWN_WORDS:
        return "unknown"
    return "yes" if yes_no(raw, key) else "no"


def _text(inputs, key, where="") -> str:
    raw = inputs.get(key)
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError(f"Missing input: {where}{key}. Give where it is printed (the sheet or document and the "
                         "row) so every number carries its source.")
    return raw.strip()


def _basis(inputs) -> str:
    raw = inputs.get("existing_basis")
    if raw in (None, ""):
        raise ValueError("Missing input: existing_basis. Ask how the existing figure was found: 'year' for a year "
                         "of maximum demand data, '30 day' for a recording of 30 days or more, or 'unknown'.")
    word = str(raw).strip().lower().replace("_", " ")
    if word in UNKNOWN_WORDS:
        return "unknown"
    for basis, words in BASIS_WORDS.items():
        if word in words:
            return basis
    raise ValueError(f"Input 'existing_basis' is {raw!r}. Give 'year', '30 day', or 'unknown'.")


def _one_of(inputs, keys, where):
    given = [k for k in keys if inputs.get(k) not in (None, "")]
    if len(given) != 1:
        names = ", ".join(keys)
        if not given:
            raise ValueError(f"Missing input: {where} needs one of {names}. Ask the user for the figure as printed.")
        raise ValueError(f"{where} has {', '.join(given)}. Give one of {names}, the one the source prints.")
    return given[0]


def _va(row, where, k3, volts, *, prefix="") -> tuple[float, str]:
    """A load's VA from kva, va, or amps at the supplied connection voltage and phase factor."""
    key = _one_of(row, (prefix + "kva", prefix + "va", prefix + "amps"), where)
    value = need(row, key, float, minimum=0, maximum=1e8)
    if key.endswith("kva"):
        return value * 1000, f"{fmt(value)} kVA"
    if key.endswith("amps"):
        return value * k3 * volts, f"{fmt(value)} A at {fmt(volts)} V, {'three' if k3 != 1 else 'single'}-phase"
    return value, f"{fmt(value)} VA"


@register(NAME, "From a demand figure already found (a printed 220.87 load study, the utility, a meter): existing "
          "peak x 1.25 plus the new load, less what comes out, against the rating or the feeder's ampacity.",
          EXAMPLE, TALK, contract=True)
def existing_plus_new_load(inputs: dict) -> Result:
    r = Result(NAME, "Existing plus new load", {}, {})
    r.use_table("load_study_rule")
    r.use_table("load_study_continuous_new_load")
    r.use_table("load_study_power_factor")
    r.use_table("load_study_phase_allowance")

    # ---------------------------------------------------------------- the system and the limit
    sof = str(need(inputs, "service_or_feeder", str)).strip().lower()
    if sof not in ("service", "feeder"):
        raise ValueError(f"Input 'service_or_feeder' is {inputs['service_or_feeder']!r}. Give 'service' or 'feeder'.")
    phase = phase_of(need(inputs, "phase", str), "phase")
    volts = need(inputs, "volts", float, minimum=100, maximum=35000, positive=True)
    if phase == 3:
        volts = line_to_line(volts, phase)
    k3 = SQRT3 if phase == 3 else 1.0
    kname = "1.732 x " if phase == 3 else ""
    rating = need(inputs, "rating_amps", float, minimum=15, maximum=10000, positive=True)
    if sof == "feeder" or inputs.get("conductor_ampacity_amps") not in (None, ""):
        ampacity = need(inputs, "conductor_ampacity_amps", float, minimum=1, maximum=20000, positive=True)
    else:
        ampacity = None
    limit = min(rating, ampacity) if ampacity is not None else rating
    limit_name = ("the conductor ampacity" if ampacity is not None and ampacity < rating
                  else ("the feeder's breaker" if sof == "feeder" else "the service rating"))
    r.step("The limit", "the lower of the rating and the conductor ampacity" if ampacity is not None
           else "the service rating",
           f"rating {fmt(rating)} A" + (f", conductors {fmt(ampacity)} A" if ampacity is not None else ""),
           f"{fmt(limit)} A ({limit_name})")

    # ---------------------------------------------------------------- the existing figure
    basis = _basis(inputs)
    source = _text(inputs, "existing_source")
    key = _one_of(inputs, ("existing_peak_kw", "existing_peak_w", "existing_peak_kva", "existing_peak_va",
                           "existing_peak_amps"), "The existing figure")
    raw = need(inputs, key, float, positive=True, maximum=1e9)
    pf = pf_basis = None
    if key in ("existing_peak_kw", "existing_peak_w"):
        kw = raw if key == "existing_peak_kw" else raw / 1000
        pf = need(inputs, "existing_power_factor", float, minimum=0.5, maximum=1.0)
        pf_basis = str(need(inputs, "existing_power_factor_basis", str)).strip().lower()
        if pf_basis not in ("measured", "assumed"):
            raise ValueError(f"Input 'existing_power_factor_basis' is {inputs['existing_power_factor_basis']!r}. "
                             "Give 'measured' (the meter or recorder read it) or 'assumed' (the study took a "
                             "figure).")
        pf_used = min(pf, PF_TOP)
        existing_va = kw * 1000 / pf_used
        r.step("Existing peak in kVA", "kW / power factor", f"{fmt(kw)} kW / {pf_used:g}",
               f"{fmt(existing_va / 1000)} kVA")
        if pf > PF_TOP:
            r.step("Power factor over the top worked", f"a power factor over {PF_TOP:g} is worked at {PF_TOP:g}",
                   f"{pf:g} given", f"{PF_TOP:g} used")
        shown = f"{fmt(kw)} kW at {pf:g} ({pf_basis})"
    else:
        for extra in ("existing_power_factor", "existing_power_factor_basis"):
            if inputs.get(extra) not in (None, ""):
                raise ValueError(f"Input '{extra}' goes with a kW figure. The existing figure here is "
                                 f"{key}, which needs no power factor. Take it out.")
        if key == "existing_peak_kva":
            existing_va = raw * 1000
        elif key == "existing_peak_va":
            existing_va = raw
        else:
            existing_va = raw * k3 * volts
            r.step("Existing peak in kVA", f"amps x {kname}volts / 1000", f"{fmt(raw)} x {kname}{fmt(volts)} / 1000",
                   f"{fmt(existing_va / 1000)} kVA")
        shown = {"existing_peak_kva": f"{fmt(raw)} kVA", "existing_peak_va": f"{fmt(raw)} VA",
                 "existing_peak_amps": f"{fmt(raw)} A"}[key]
    on_highest = _tri(inputs, "existing_on_highest_phase")
    power_basis = str(inputs.get("existing_power_basis", "")).strip().lower()
    multi_leg = phase == 3 or volts >= 200
    highest_power = key != "existing_peak_amps" and on_highest == "yes" and multi_leg
    if power_basis and not highest_power:
        raise ValueError("Give existing_power_basis only for highest-phase power on a multi-leg system. "
                         "Highest phase amps need no power conversion.")
    if power_basis not in ("", "unknown", "one_phase", "system_equivalent"):
        raise ValueError("Give existing_power_basis as 'one_phase', 'system_equivalent' or 'unknown'.")
    if power_basis == "one_phase":
        phase_volts = need(inputs, "existing_phase_volts", float, positive=True, maximum=volts)
        phase_amps = existing_va / phase_volts
        r.step("Highest phase amps", "one phase VA / voltage across that phase",
               f"{fmt(existing_va)} / {fmt(phase_volts)}", f"{fmt(phase_amps)} A")
        existing_va = phase_amps * k3 * volts
        r.step("Equivalent system power", f"highest phase amps x {kname}line volts / 1000",
               f"{fmt(phase_amps)} x {kname}{fmt(volts)} / 1000", f"{fmt(existing_va / 1000)} kVA")
        shown += f" on one phase at {fmt(phase_volts)} V"
    elif inputs.get("existing_phase_volts") not in (None, ""):
        raise ValueError("Give existing_phase_volts only with existing_power_basis 'one_phase'.")
    elif power_basis == "system_equivalent":
        shown += " as equivalent system power from the highest phase"
    existing_amps = existing_va / (k3 * volts)
    if existing_amps > 4 * rating:
        raise ValueError(f"The existing figure ({shown}) is {fmt(existing_amps)} A, over four times the "
                         f"{fmt(rating)} A rating. No service carries that. Check the unit: VA typed as kVA, or W "
                         "as kW. Read it back and ask.")
    not_running = need(inputs, "load_not_running_kva", float, default=0.0, minimum=0, maximum=1e6) * 1000
    r.step("Existing figure", "as the source prints it", shown, f"{source} Record: {basis}.")

    # ---------------------------------------------------------------- the conditions of the rule
    reasons_condition = []          # (text) MARGINAL reasons from the rule's conditions
    days = None
    generation = _tri(inputs, "onsite_generation_or_peak_shaving")
    interval = None
    highest_phase_open = basis == "30 day" and multi_leg and on_highest != "yes"
    if basis == "30 day":
        days = need(inputs, "recording_days", float, minimum=1, maximum=400, positive=True)
        in_use = _tri(inputs, "building_in_use")
        hvac = _tri(inputs, "heating_cooling_included")
        if days < LEAST_DAYS:
            r.check("The record", False, f"{article(fmt(days), cap=True)} day recording is short of the {LEAST_DAYS} days the 30 day "
                    "way needs. Record the rest, or get a year of maximum demand data.")
        else:
            r.check("The record", True, f"{article(fmt(days), cap=True)} day recording, the 30 day way: the highest 15 minute demand.")
        if highest_phase_open:
            reason = ("Get the maximum 15-minute demand recorded on the highest-loaded phase. "
                      "A phase allowance cannot establish the NEC 220.87 30-day basis.")
            reasons_condition.append(reason)
            r.check("Highest-loaded phase for the 30-day recording", True, "MARGINAL: " + reason)
        if in_use == "no":
            r.check("Building in use while it recorded", False, "The 30 day way has to record with the building or "
                    "space in use. Record again with it in use.")
        elif in_use == "unknown":
            reasons_condition.append("Nobody has said the building was in use while it recorded. The engineer's "
                                     "study or the recording dates settle it.")
            r.check("Building in use while it recorded", True, "MARGINAL: not stated. Ask the engineer, or check the "
                    "recording dates against the building's use.")
        else:
            r.check("Building in use while it recorded", True, "Stated in use.")
        if hvac == "yes" or not_running > 0:
            r.check("Larger of heating or cooling in the figure", True,
                    "Running while it recorded." if hvac == "yes" else
                    f"Added by calculation: {fmt(not_running / 1000)} kVA not running.")
        else:
            reasons_condition.append("The figure may not hold the larger of the heating or cooling load. Ask "
                                     "whether it ran while the meter recorded, or give it as load_not_running_kva.")
            r.check("Larger of heating or cooling in the figure", True,
                    "MARGINAL: " + ("not running while it recorded" if hvac == "no" else "not stated")
                    + ". Give what was not running as load_not_running_kva, or confirm it ran.")
        if generation == "yes":
            r.check("No solar or peak shaving on the 30 day way", False, "The 30 day way is not allowed with a "
                    "renewable system or peak shaving on the service (believed 220.87, 2020 and later; this pack "
                    "holds it on every edition). Get a year of maximum demand data.")
        elif generation == "unknown":
            reasons_condition.append("Nobody has said whether solar, a generator in parallel, or peak shaving runs "
                                     "on this service. The 30 day way is not allowed with them; the one-line or the "
                                     "engineer settles it.")
            r.check("No solar or peak shaving on the 30 day way", True, "MARGINAL: not stated. Check the one-line.")
        else:
            r.check("No solar or peak shaving on the 30 day way", True, "None on this service.")
    elif basis == "year":
        raw_interval = inputs.get("demand_interval_minutes")
        if raw_interval in (None, ""):
            raise ValueError("Missing input: demand_interval_minutes. Ask what demand interval the year of data uses: "
                             "15, 30, or 60 minutes, or 'unknown'.")
        if isinstance(raw_interval, str) and raw_interval.strip().lower() in UNKNOWN_WORDS:
            interval = "unknown"
        else:
            interval = need(inputs, "demand_interval_minutes", float, minimum=1, maximum=60, positive=True)
        r.check("The record", True, "A year of maximum demand data.")
        if generation == "yes" and not_running == 0:
            reasons_condition.append("Solar, a generator in parallel, or peak shaving runs on this service, so the "
                                     "meter read less than the building uses. Give its rating as load_not_running_kva.")
            r.check("Generation added back", True, "MARGINAL: give the generation's rating as load_not_running_kva.")
        elif generation == "unknown":
            reasons_condition.append("Nobody has said whether solar, a generator in parallel, or peak shaving runs "
                                     "on this service. If one does, the meter read less than the building uses.")
            r.check("Generation added back", True, "MARGINAL: not stated. Check the one-line.")
    else:
        reasons_condition.append("The source does not say how the existing figure was found. Ask the engineer: a "
                                 "year of maximum demand data, or a recording of 30 days or more with the building "
                                 "in use.")
        r.check("The record", True, "MARGINAL: not stated. The rule takes a year of data or a 30 day recording.")
    for key in ("recording_days", "building_in_use", "heating_cooling_included"):
        if basis != "30 day" and inputs.get(key) not in (None, ""):
            raise ValueError(f"Input '{key}' goes with the 30 day way. existing_basis is '{basis}'. Take it out, or "
                             "correct existing_basis.")
    if basis != "year" and inputs.get("demand_interval_minutes") not in (None, ""):
        raise ValueError("Input 'demand_interval_minutes' goes with a year of data. The 30 day way is the highest 15 "
                         "minute demand by rule. Take it out, or correct existing_basis.")

    # ---------------------------------------------------------------- new loads
    rows = inputs.get("new_loads")
    if not isinstance(rows, list) or not rows:
        raise ValueError("Missing input: new_loads. Give each new load with its name, source, kva (or va or amps), "
                         "continuous, and phase.")
    new_base = new_heavy = new_connected = 0.0
    single_note = []
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            raise ValueError(f"new_loads row {i} must be a named set of values.")
        where = f"new_loads row {i} "
        name = _text(row, "name", where)
        src = _text(row, "source", where)
        lphase = phase_of(need(row, "phase", str), f"{where}phase")
        if lphase == 3 and phase == 1:
            raise ValueError(f"new_loads row {i} ({name}) is three-phase on a single-phase system. Read it back.")
        lv = volts
        if lphase == 1 and (phase == 3 or volts >= 200 or row.get("volts") not in (None, "")):
            lv = need(row, "volts", float, minimum=100, maximum=35000, positive=True)
            if lv > volts * 1.01:
                raise ValueError(f"new_loads row {i} ({name}) is at {fmt(lv)} V on {article(fmt(volts))} V system.")
        elif row.get("volts") not in (None, ""):
            raise ValueError(f"new_loads row {i} ({name}): volts goes with a single-phase load only.")
        connected, said = _va(row, f"new_loads row {i} ({name})", 1.0 if lphase == 1 else k3, lv)
        demand_key = [k for k in ("demand_kva", "demand_va") if row.get(k) not in (None, "")]
        if len(demand_key) > 1:
            raise ValueError(f"new_loads row {i} ({name}) has demand_kva and demand_va. Give one.")
        if demand_key:
            d = need(row, demand_key[0], float, minimum=0, maximum=1e8)
            demand = d * 1000 if demand_key[0] == "demand_kva" else d
            basis_text = _text(row, "demand_basis", where)
            if demand > connected + 1e-6:
                raise ValueError(f"new_loads row {i} ({name}): the demand figure is over the connected figure. "
                                 "Read both back.")
        else:
            demand, basis_text = connected, ""
            if row.get("demand_basis") not in (None, ""):
                raise ValueError(f"new_loads row {i} ({name}) has demand_basis but no demand_kva or demand_va.")
        continuous = yes_no(need(row, "continuous", str), f"{where}continuous")
        mult = CONT_MULT if continuous else 1.0
        # Use the load's own VA above, then place its current on the worst phase only once.
        factor = k3 * volts / lv if lphase == 1 else 1.0
        if factor > 1:
            single_note.append(f"{name}: {fmt(demand * mult / lv)} A on its phase at {fmt(lv)} V")
        new_base += demand * mult
        new_heavy += demand * mult * factor
        new_connected += connected * mult
        r.step(f"New load: {name}", "demand x 1.25 when continuous" if continuous else "demand",
               (f"{fmt(demand / 1000)} kVA (connected {said}; {basis_text})" if demand_key else said)
               + (" x 1.25" if continuous else "") + f". {src}",
               f"{fmt(demand * mult / 1000)} kVA")

    # ---------------------------------------------------------------- loads coming out
    credit_base = 0.0
    removed = inputs.get("removed_loads") or []
    if not isinstance(removed, list):
        raise ValueError("removed_loads has to be a list of loads coming out.")
    for i, row in enumerate(removed, 1):
        if not isinstance(row, dict):
            raise ValueError(f"removed_loads row {i} must be a named set of values.")
        where = f"removed_loads row {i} "
        name = _text(row, "name", where)
        src = _text(row, "source", where)
        va, said = _va(row, f"removed_loads row {i} ({name})", k3, volts)
        fbasis = str(need(row, "figure_basis", str)).strip().lower()
        if fbasis not in ("measured", "estimated"):
            raise ValueError(f"{where}figure_basis is {row['figure_basis']!r}. Give 'measured' or 'estimated'.")
        ran = _tri(row, "ran_during_recording")
        if ran == "no":
            r.step(f"Coming out: {name}", "no credit: it was not running when the figure was recorded, so it is "
                   "not in the figure", f"{said}. {src}", "0 kVA")
            continue
        credit_base += va
        r.step(f"Coming out: {name}", "credited only in the supplied study scenario", f"{said} ({fbasis}). {src}",
               f"-{fmt(va / 1000)} kVA")

    # Finish validating the other inputs even when the source cannot yet establish phase current.
    if highest_power and power_basis in ("", "unknown"):
        reason = ("Get the highest phase amps, or confirm how the source reports power. For one phase give "
                  "existing_power_basis 'one_phase' and its existing_phase_volts. For a confirmed system "
                  "equivalent give 'system_equivalent'.")
        r.check("Highest phase power basis", True, "MARGINAL: " + reason)
        failed = [c for c in r.checks if c.state == "fail"]
        if failed:
            r.answer["fits"] = "Does not fit: the record fails a required condition."
            r.answer["why it does not fit"] = " ".join(f"{c.name}: {c.detail}" for c in failed)
        else:
            r.answer["fits"] = "MARGINAL: the highest phase power basis is unknown."
        r.answer["what clears it"] = " ".join([reason, *reasons_condition])
        r.answer["existing figure"] = f"{shown}, {source}"
        r.answer["limit"] = f"{fmt(limit)} A, {limit_name}"
        r.answer["room left, as the study counts it"] = "withheld until the phase current is established"
        r.answer["rule followed"] = RULE_FOLLOWED
        return r

    if credit_base > existing_va + 1e-6:
        raise ValueError(f"Removed-load credit ({fmt(credit_base / 1000)} kVA) exceeds the recorded existing "
                         f"demand ({fmt(existing_va / 1000)} kVA before the 125% multiplier). Check the credit "
                         "and peak figures and whether they use the same phase basis.")

    # ---------------------------------------------------------------- as the study counts it
    base_existing = (existing_va + not_running) * EXISTING_MULT
    base_total = base_existing + new_base - credit_base
    base_amps = base_total / (k3 * volts)
    base_pct = base_amps / limit * 100
    if not_running:
        r.step("Load the figure did not see", "added with the existing peak", f"{fmt(not_running / 1000)} kVA",
               f"{fmt((existing_va + not_running) / 1000)} kVA")
    r.step("Existing at 1.25", "(existing peak + not running) x 1.25",
           f"{fmt((existing_va + not_running) / 1000)} x 1.25", f"{fmt(base_existing / 1000)} kVA")
    r.step("Total, as the study counts it", "existing x 1.25 + new loads - loads coming out",
           f"{fmt(base_existing / 1000)} + {fmt(new_base / 1000)} - {fmt(credit_base / 1000)}",
           f"{fmt(base_total / 1000)} kVA")
    r.step("In amps", f"kVA x 1000 / ({kname}volts)", f"{fmt(base_total)} / ({kname}{fmt(volts)})",
           f"{fmt(base_amps)} A, {edge_pct(base_pct, places=1)} percent of {fmt(limit)} A")

    # ---------------------------------------------------------------- the heavy end
    heavy_reasons = []
    h_existing = existing_va
    if pf is not None and pf_basis == "assumed" and min(pf, PF_TOP) > PF_NOT_GIVEN:
        h_existing = existing_va * min(pf, PF_TOP) / PF_NOT_GIVEN
        heavy_reasons.append(f"The power factor ({pf:g}) is assumed; at {PF_NOT_GIVEN:g} the same kW is "
                             f"{fmt(h_existing / 1000)} kVA. The recorder's kVA or amps, or its measured power "
                             "factor, clears it.")
        r.step("Heavy end: power factor", f"an assumed power factor is worked at {PF_NOT_GIVEN:g}",
               f"{fmt(existing_va * min(pf, PF_TOP) / 1000)} kW / {PF_NOT_GIVEN:g}", f"{fmt(h_existing / 1000)} kVA")
    allow = 0.0
    if on_highest != "yes" and not (phase == 1 and volts < 200):
        allow = ALLOW_HIGH if (phase == 1 or 220 <= volts <= 250) else (
            ALLOW_208 if (phase == 3 and 200 <= volts < 220) else ALLOW)
        heavy_reasons.append(f"The figure is not shown to be from the highest loaded phase; the heavy phase can run "
                             f"over the average. The recording's highest phase amps (existing_peak_amps with "
                             "existing_on_highest_phase 'yes') clear it.")
        r.step("Heavy end: highest phase", f"the figure raised {allow:g} percent for the heaviest phase (this pack's "
               "figure)", f"{fmt(h_existing / 1000)} x {1 + allow / 100:g}",
               f"{fmt(h_existing * (1 + allow / 100) / 1000)} kVA")
        h_existing *= 1 + allow / 100
    if basis == "year" and interval is not None and (interval == "unknown" or interval > 15):
        r.use_table("load_study_coarse_raise")
        raise_pct = RAISE_60 if interval == "unknown" or interval > 30 else RAISE_30
        heavy_reasons.append("The year's demand is on a " + ("demand interval nobody stated" if interval == "unknown"
                             else f"{fmt(interval)} minute interval") + ", which sits under the 15 minute peak. "
                             "15 minute data clears it.")
        r.step("Heavy end: demand interval", f"raised {raise_pct:g} percent (this pack's figure)",
               f"{fmt(h_existing / 1000)} x {1 + raise_pct / 100:g}",
               f"{fmt(h_existing * (1 + raise_pct / 100) / 1000)} kVA")
        h_existing *= 1 + raise_pct / 100
    if new_heavy > new_base + 1e-6:
        heavy_reasons.append("A single-phase new load lands on one phase: " + "; ".join(single_note) + ". Where it "
                             "lands on the board, and what else is on that phase, settles it.")
    if credit_base > 1e-6:
        heavy_reasons.append(f"The supplied study credits {fmt(credit_base / 1000)} kVA for removed loads. "
                             "Even a measured load may have been off during a demand interval that controls after "
                             "removal. Use a qualified existing peak recalculated from the demand record without "
                             "the removed loads before relying on that credit.")
    heavy_total = (h_existing + not_running) * EXISTING_MULT + new_heavy
    heavy_amps = heavy_total / (k3 * volts)
    heavy_pct = heavy_amps / limit * 100
    r.step("Total at the heavy end", "higher study scenario with no credit for removed loads",
           f"({fmt(h_existing / 1000)} + {fmt(not_running / 1000)}) x 1.25 + {fmt(new_heavy / 1000)}",
           f"{fmt(heavy_total / 1000)} kVA, {fmt(heavy_amps)} A, {edge_pct(heavy_pct, places=1)} percent")
    connected_total = base_existing + new_connected - credit_base
    connected_amps = connected_total / (k3 * volts)
    if new_connected > new_base + 1e-6:
        r.step("New loads at connected, for comparison", "the study's total with each new load at its connected "
               "figure, not the design's demand", f"{fmt(base_existing / 1000)} + {fmt(new_connected / 1000)} - "
               f"{fmt(credit_base / 1000)}", f"{fmt(connected_amps)} A")

    # ---------------------------------------------------------------- the verdict
    fits_base = base_amps <= limit + 1e-9
    fits_heavy = heavy_amps <= limit + 1e-9
    failed = [c for c in r.checks if c.state == "fail"]
    room = limit - base_amps
    if not fits_base:
        r.check("Within the limit", False, f"{fmt(base_amps)} A against {fmt(limit)} A ({limit_name}), "
                f"{edge_pct(base_pct, places=1)} percent, as the study counts it.")
    elif not fits_heavy:
        r.check("Within the limit", True, f"MARGINAL: {fmt(base_amps)} A as the study counts it, but "
                f"{fmt(heavy_amps)} A ({edge_pct(heavy_pct, places=1)} percent) at the heavy end, against "
                f"{fmt(limit)} A. " + " ".join(heavy_reasons))
    elif highest_phase_open:
        r.check("Within the limit", True, f"MARGINAL: the arithmetic is at or below {fmt(limit)} A ({limit_name}). "
                "The 30-day record still needs demand from the highest-loaded phase.")
    elif credit_base > 0:
        r.check("Within the limit", True, f"{fmt(heavy_amps)} A without the credit against {fmt(limit)} A "
                f"({limit_name}). The supplied credit was used only in the comparison.")
    else:
        r.check("Within the limit", True, f"{fmt(base_amps)} A as the study counts it and {fmt(heavy_amps)} A at "
                f"the heavy end, both at or below {fmt(limit)} A ({limit_name}).")
    marginal = [c for c in r.checks if c.state == "marginal"]
    if failed or not fits_base:
        head = "Does not fit"
    elif marginal:
        head = "MARGINAL"
    else:
        head = "Fits"
    r.answer["fits"] = (f"{head}: {fmt(base_amps)} A of {fmt(limit)} A ({edge_pct(base_pct, places=1)} percent) as the "
                        f"study counts it; {fmt(heavy_amps)} A ({edge_pct(heavy_pct, places=1)} percent) at the heavy "
                        "end.")
    if head == "Fits" and credit_base > 0:
        r.answer["fits"] = (f"Fits: {fmt(heavy_amps)} A of {fmt(limit)} A ({edge_pct(heavy_pct, places=1)} percent) "
                            f"without removed-load credit. The supplied study counts {fmt(base_amps)} A.")
    if failed:
        r.answer["why it does not fit"] = " ".join(f"{c.name}: {c.detail}" for c in failed)
    reasons = list(reasons_condition) + (heavy_reasons if fits_base and not fits_heavy else [])
    if head == "MARGINAL":
        r.answer["what clears it"] = " ".join(reasons)
    r.answer["total, as the study counts it"] = f"{fmt(base_total / 1000)} kVA, {fmt(base_amps)} A"
    r.answer["at the heavy end"] = f"{fmt(heavy_total / 1000)} kVA, {fmt(heavy_amps)} A"
    r.answer["limit"] = f"{fmt(limit)} A, {limit_name}"
    if highest_phase_open:
        r.answer["room left, as the study counts it"] = "withheld until the highest-loaded phase's demand is established"
    elif credit_base > 0:
        r.answer["room left, as the study counts it"] = "withheld until a qualifying net peak supports the credit"
    else:
        r.answer["room left, as the study counts it"] = (f"{fmt(room)} A, about {fmt(room * k3 * volts / 1000)} kVA of "
                                                        "non-continuous load" if room >= 0 else "none")
    if new_connected > new_base + 1e-6:
        r.answer["new loads at connected"] = f"{fmt(connected_amps)} A ({edge_pct(connected_amps / limit * 100, places=1)} percent)"
    r.answer["existing figure"] = f"{shown}, {source}"
    r.answer["rule followed"] = RULE_FOLLOWED

    # ---------------------------------------------------------------- what a veteran says
    if heavy_reasons:
        r.warn("The heavy-end figure is a comparison under stated study assumptions. It gives no assured maximum "
               "for unmeasured power factor, phase balance or peak demand.")
    if pf is not None and pf_basis == "assumed":
        r.warn(f"The existing kVA rests on an assumed power factor of {pf:g}. A 30 day power study usually records kVA "
               "and amps too; ask for them.")
    if new_connected > new_base + 1e-6:
        r.warn(f"The new loads are counted at the design's demand figures. At their connected figures the total is "
               f"{fmt(connected_amps)} A. The demand basis is the designer's, not a code value.")
        if connected_amps > limit:
            r.warn("At connected load the total is over the limit. The design's demand reduction is carrying the fit.")
    r.warn("Checked against the rating or ampacity only. It does not check the bus, the main's trip setting, the "
           "conductors' terminals, the neutral, the fault current, or the overload and overcurrent protection the rule "
           "also requires (240.4 on a feeder, 230.90 on a service).")
    r.warn("A load that is on the source sheet but left out of the new loads is not counted. Check the one-line for "
           "every load this study adds to the board.")

    r.figure_svg = _figure(head, limit, limit_name, base_existing, new_base, credit_base, base_amps, heavy_amps,
                           k3, volts)
    return r


def _figure(head, limit, limit_name, base_existing, new_base, credit_base, base_amps, heavy_amps, k3, volts):
    c = svg.Canvas(900, 560, "Existing plus new load", f"220.87: existing peak x 1.25 plus new load, against "
                   f"{fmt(limit)} A")
    left, width = 40, 780
    top = max(heavy_amps, base_amps, limit) * 1.04
    px = width / top
    to_amps = 1 / (k3 * volts)

    def bar(y, label, segments, total_amps, note):
        over = total_amps > limit + 1e-9
        pct = edge_pct(total_amps / limit * 100, places=1)
        c.text(left, y - 30, f"{label}: {fmt(total_amps)} A, {pct} percent", 15,
               svg.RISK if over else svg.INK, "start", "700")
        c.text(left, y - 12, note, 12.5, svg.SECONDARY)
        x = left
        for amps, fill in segments:
            w = max(0.0, amps * px)
            c.rect(x, y, w, 34, fill, "none", 0)
            x += w
        end = left + total_amps * px
        c.line(end, y - 4, end, y + 38, svg.RISK if over else svg.INK, 2)

    seg_existing = base_existing / 1.25 * to_amps
    seg_25 = base_existing * 0.25 / 1.25 * to_amps
    seg_new = new_base * to_amps
    credit = credit_base * to_amps
    bar(150, "As the study counts it", [(seg_existing - credit, svg.ACCENT), (seg_25, "#7aa7f5"),
                                         (seg_new, svg.STEEL)],
        base_amps, "the existing peak less the supplied credit, its original 25 percent, then the new loads")
    bar(270, "At the heavy end", [(heavy_amps, svg.MUTED)], heavy_amps,
        "the higher study comparison without removed-load credit")
    lx = left + limit * px
    c.line(lx, 140, lx, 318, svg.INK, 2.5, dash="6 4")
    c.text(lx, 340, f"limit {fmt(limit)} A", 13, svg.INK, "end" if lx > 700 else "middle", "700")
    c.legend(left, 390, [(svg.ACCENT, "existing peak less supplied credit"),
                         ("#7aa7f5", "the 25 percent of 220.87"), (svg.STEEL, "new loads")])
    if head == "Fits":
        verdict_amps = heavy_amps if credit else base_amps
        c.verdict(left, 470, True, f"{fmt(verdict_amps)} A of {fmt(limit)} A")
    elif head == "Does not fit":
        c.verdict(left, 470, False, f"{fmt(base_amps)} A of {fmt(limit)} A")
    else:
        c.tag(left, 470, f"MARGINAL  {fmt(base_amps)} A of {fmt(limit)} A", anchor="start", size=14)
    c.caption(f"Bars to scale against {limit_name}. A load study's arithmetic, not a measurement and not a design.")
    return c.render()
