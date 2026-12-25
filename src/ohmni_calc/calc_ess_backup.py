"""ESS backup: how long a battery runs the critical loads, whether its inverter carries them, and whether it can
start each motor with the others running.

Built to contracts/ess-backup.md. Energy is worked from the battery's usable kWh, the charge it holds when the
power goes out, and the discharge efficiency to AC. Running load is added in kVA for the inverter and in kW for the
energy. A motor start is its locked-rotor kVA added to the running kVA of everything else, against the inverter's
surge rating, arithmetically: the upper bound. No solar recharge is counted unless it is given. A target runtime
passes clean only if the battery covers it whatever hour the outage starts: every load's hours a day counted from
the outage, so they all run together first.
"""
from __future__ import annotations

import itertools
import math

from . import core, svg, tables
from .core import Result, fmt, need, register, article
from .display import side_by_side

tables.TABLES.setdefault("ess_code_letter_kva_per_hp", {
    "basis": "rule",
    "believed_to_match": "Table 430.7(B), locked-rotor kVA per horsepower by the code letter on a motor nameplate, "
                         "NEC 2017 and 2023 (believed unchanged). Each letter is a range; this pack takes the top of "
                         "the range for the start and the bottom for the light end. Letter V has no top. Believed "
                         "to match; check your book",
    "columns": ["from", "to"],
    "values": {"A": [0.0, 3.14], "B": [3.15, 3.54], "C": [3.55, 3.99], "D": [4.0, 4.49], "E": [4.5, 4.99],
               "F": [5.0, 5.59], "G": [5.6, 6.29], "H": [6.3, 7.09], "J": [7.1, 7.99], "K": [8.0, 8.99],
               "L": [9.0, 9.99], "M": [10.0, 11.19], "N": [11.2, 12.49], "P": [12.5, 13.99], "R": [14.0, 15.99],
               "S": [16.0, 17.99], "T": [18.0, 19.99], "U": [20.0, 22.39], "V": [22.4, None]},
})
tables.TABLES.setdefault("ess_backup_defaults", {
    "basis": "product",
    "believed_to_match": "Not a code value. This pack's own figures for a battery backup study when the job does not "
                         "give them, each the heavy end of what is common: usable share of a battery's total "
                         "(lithium 80 percent, lead acid 50 percent, any other or unknown 50 percent), battery to AC "
                         "efficiency 90 percent, power factor 0.8 to turn kW into kVA, a motor's across-the-line "
                         "start lasting up to 2 seconds, a drive start at 1.5 times running kVA, and a battery under "
                         "15 minutes at its inverter's rating read as a power figure typed as energy. Your battery "
                         "and inverter data sheets govern",
    "values": {"usable percent of total, lithium": 80, "usable percent of total, lead acid": 50,
               "usable percent of total, other or unknown": 50, "battery to AC efficiency percent": 90,
               "power factor for kVA from kW": 0.8, "motor start seconds": 2,
               "drive start, times running kVA": 1.5, "shortest battery hours at the inverter rating": 0.25},
})

EXAMPLE = {
    "battery_kwh": 120,
    "kwh_basis": "usable",
    "charge_at_outage_percent": 100,
    "inverter_kva": 30,
    "surge_kva": 50,
    "surge_seconds": 10,
    "backup_volts": 208,
    "backup_phase": 3,
    "loads": [
        {"name": "Lights and receptacles", "running_kw": 8, "power_factor": 0.95, "hours_per_day": 12},
        {"name": "Walk-in cooler", "amps": 14, "power_factor": 0.85, "hours_per_day": 16, "motor": "yes",
         "lra": 91},
        {"name": "IT rack and security", "running_kw": 2, "power_factor": 0.95, "hours_per_day": 24},
        {"name": "Sump pump", "amps": 7.5, "hours_per_day": 2, "motor": "yes", "hp": 2, "code_letter": "K"},
    ],
}

TALK = [
    "How big is the battery, in kWh? Is that the usable figure off the data sheet, or the total on the label? If you "
    "only have amp-hours, give the amp-hours and the battery voltage.",
    "Lithium or lead acid?",
    "When the power goes out, how full is it, in percent of its usable energy? If it's set for backup only, say "
    "full. If it also shaves peaks or runs the building every day, give the backup reserve it keeps. Is that "
    "percent of the usable energy or of the total? If it's of the total, or you're not sure, give the total kWh and "
    "I work it both ways.",
    "What's the inverter's continuous rating, in kVA or kW, and its surge (peak) rating and for how many seconds?",
    "What voltage and phase is the backup side: 208 three-phase, 480 three-phase, 120/240 single-phase?",
    "List the critical loads. For each: running kW, kVA or amps, single-phase or three-phase and its voltage, which "
    "line or lines a single-phase load is on if you know, its power factor if you know it, and how many hours "
    "a day it runs.",
    "Which ones are motors or compressors? For each motor, the locked-rotor amps (LRA) off the nameplate, or the "
    "horsepower and code letter. Does it start across the line, on a drive, or on a soft starter?",
    "Does solar recharge the battery during an outage? If so, about how many kWh on a day like that? If not, I "
    "count none.",
    "Is there a runtime you have to hit, in hours?",
]

CHEM = {"lithium": "lithium", "li": "lithium", "li-ion": "lithium", "lithium ion": "lithium",
        "lithium-ion": "lithium", "lfp": "lithium", "lifepo4": "lithium", "lithium iron phosphate": "lithium",
        "nmc": "lithium", "lead acid": "lead acid", "lead-acid": "lead acid", "agm": "lead acid",
        "flooded": "lead acid", "gel": "lead acid", "vrla": "lead acid", "nickel": "other", "flow": "other",
        "other": "other", "sodium": "other"}
STARTS = {"across the line": "across the line", "across-the-line": "across the line", "atl": "across the line",
          "full voltage": "across the line", "dol": "across the line", "direct on line": "across the line",
          "vfd": "drive", "drive": "drive", "variable frequency drive": "drive", "inverter drive": "drive",
          "soft starter": "soft starter", "soft start": "soft starter", "softstart": "soft starter"}


def _pct(inputs, key, low, high, default=None):
    """A percent, refusing a decimal fraction (rule 17: 0.9 is 90 percent)."""
    raw = inputs.get(key)
    if raw in (None, ""):
        return default
    value = need(inputs, key, minimum=0, maximum=high)
    if 0 < value <= 1 and low > 1:
        raise ValueError(f"Input '{key}' is {value}. Give it in percent: 90, not 0.9.")
    if value < low:
        raise ValueError(f"Input '{key}' is {value} percent, under {low}. Read it back and ask.")
    return value


def _row_need(row, i, key, kind=float, **limits):
    try:
        return need(row, key, kind, **limits)
    except ValueError as exc:
        raise ValueError(f"Load row {i + 1}: {exc}") from None


def _given(d, key) -> bool:
    return d.get(key) not in (None, "")


def _kva_from_amps(amps, volts, phase) -> float:
    return (math.sqrt(3) if phase == 3 else 1.0) * volts * amps / 1000.0


def _loads(inputs, sys_volts, sys_phase, defaults) -> list:
    raw = inputs.get("loads")
    if not isinstance(raw, list) or not raw:
        raise ValueError("Missing input: loads. List the critical loads, each with running kW, kVA or amps. Ask the "
                         "user. Do not guess.")
    pf_default = float(defaults["power factor for kVA from kW"])
    rows = []
    for i, row in enumerate(raw):
        if not isinstance(row, dict):
            raise ValueError(f"Load row {i + 1} has to be a set of named values: name, running_kw, hours_per_day.")
        name = core.worksheet_line(str(core.name_text(row.get("name"), f"loads[{i}].name") or f"load {i + 1}").strip())[:40] or f"load {i + 1}"
        kw = _row_need(row, i, "running_kw", minimum=0.001, maximum=100000) if _given(row, "running_kw") else None
        kva = _row_need(row, i, "running_kva", minimum=0.001, maximum=100000) if _given(row, "running_kva") else None
        amps = _row_need(row, i, "amps", minimum=0.01, maximum=100000) if _given(row, "amps") else None
        volts_given, phase_given = _given(row, "volts"), _given(row, "phase")
        volts = _row_need(row, i, "volts", minimum=100, maximum=1000) if volts_given else sys_volts
        if phase_given:
            phase = core.phase_of(row["phase"], f"loads[{i}].phase")
        elif volts_given and sys_phase == 3 and not _near(volts, sys_volts):
            phase = 1   # a 120 V or 277 V load on a three-phase side is single-phase, line to neutral
        elif volts_given and _line_to_neutral(volts):
            phase = 1   # 120 or 277 V is never three-phase line to line, whatever the backup side is
        else:
            phase = sys_phase
        if amps is not None and (volts is None or phase is None):
            raise ValueError(f"Load row {i + 1} ({name}) is in amps. Give backup_volts and backup_phase, or this "
                             "row's own volts and phase.")
        if phase == 3 and volts is not None:
            volts = core.line_to_line(volts, 3, f"loads[{i}].volts")
        pf = _row_need(row, i, "power_factor", minimum=0.1, maximum=1) if _given(row, "power_factor") else None
        if kw is None and kva is None and amps is None:
            raise ValueError(f"Missing input: loads[{i}].running_kw. Load row {i + 1} ({name}) needs running kW, kVA "
                             "or amps. Ask the user.")
        hours = _row_need(row, i, "hours_per_day", minimum=0, maximum=24) if _given(row, "hours_per_day") else None
        motor = core.yes_no(row["motor"], f"loads[{i}].motor") if _given(row, "motor") else False
        # running kVA: what the inverter carries
        if kva is None and amps is not None:
            kva = _kva_from_amps(amps, volts, phase)
            src = f"{fmt(amps)} A at {fmt(volts)} V {'three' if phase == 3 else 'single'}-phase"
        elif kva is not None:
            src = "running kVA given"
            if amps is not None:
                kva = max(kva, _kva_from_amps(amps, volts, phase))
                src = "the larger of the kVA given and the amps"
        else:
            src = ""
        if kw is not None and kva is not None and kw > kva * 1.01:
            raise ValueError(f"Load row {i + 1} ({name}): {fmt(kw)} kW is more than its {fmt(kva)} kVA. Real power can "
                             "never be more than kVA. One of them is wrong. Read them back and ask.")
        if kw is not None and kva is not None and pf is not None and abs(kw - kva * pf) > 0.05 * kva:
            raise ValueError(f"Load row {i + 1} ({name}): {fmt(kw)} kW, {fmt(kva)} kVA and power factor {fmt(pf)} do "
                             "not agree (kW = kVA x power factor). Give two of them.")
        pf_defaulted = False
        if kva is not None:
            kva_heavy = kva_light = kva
        elif pf is not None:
            kva_heavy = kva_light = kw / pf
            src = f"{fmt(kw)} kW / power factor {fmt(pf)}"
        else:
            kva_heavy, kva_light = kw / pf_default, kw
            pf_defaulted = True
            src = f"{fmt(kw)} kW / power factor {fmt(pf_default)} (not given; the pack's heavy figure)"
        # running kW: what drains the battery
        if kw is not None:
            kw_heavy = kw_light = kw
        elif pf is not None:
            kw_heavy = kw_light = kva * pf
        else:
            kw_heavy, kw_light = kva, kva * pf_default
            pf_defaulted = True
        rows.append({"name": name, "kva": kva_heavy, "kva_light": kva_light, "kw": kw_heavy, "kw_light": kw_light,
                     "hours": 24.0 if hours is None else hours, "hours_given": hours is not None,
                     "motor": motor, "pf_defaulted": pf_defaulted, "src": src, "row": row, "i": i,
                     "volts": volts, "phase": phase, "phase_given": phase_given, "volts_given": volts_given,
                     "line": str(row["line"]) if _given(row, "line") else None})
        start_keys = ("locked_rotor_kva", "lra", "code_letter", "hp", "starts", "soft_start_percent")
        if not motor and any(_given(row, k) for k in start_keys):
            raise ValueError(f"Load row {i + 1} ({name}) has starting data but is not marked a motor. Is it a motor "
                             "or compressor? Set motor yes, or take the starting data out.")
    return rows


def _start(r, m, defaults) -> None:
    """Locked-rotor and starting kVA of one motor row: heavy and light ends."""
    row, i, name = m["row"], m["i"], m["name"]
    starts_word = str(row.get("starts") or "").strip().lower()
    starts = STARTS.get(starts_word) if starts_word else "across the line"
    if starts is None:
        raise ValueError(f"Load row {i + 1} ({name}): starts {row.get('starts')!r} is not one this calculator reads. "
                         "Say across the line, drive (VFD), or soft starter.")
    if not starts_word:
        r.step(f"{name}: how it starts", "not said, so across the line: the hardest start", "", "across the line")
    lr = []
    if _given(row, "locked_rotor_kva"):
        v = _row_need(row, i, "locked_rotor_kva", minimum=0.1, maximum=200000)
        lr.append((v, v, f"{fmt(v)} kVA given"))
    if _given(row, "lra"):
        lra = _row_need(row, i, "lra", minimum=0.5, maximum=200000)
        if m["volts"] is None or m["phase"] is None:
            raise ValueError(f"Load row {i + 1} ({name}) gives LRA. Give backup_volts and backup_phase, or the row's "
                             "own volts and phase.")
        v = _kva_from_amps(lra, m["volts"], m["phase"])
        if v < m["kva"] * 1.5:
            raise ValueError(f"Load row {i + 1} ({name}): {fmt(lra)} LRA is only {fmt(v / m['kva'], 2)} times its running "
                             "kVA. Locked-rotor current is usually 4 to 8 times running. Was that the running amps? "
                             "Read the LRA off the nameplate and ask.")
        lr.append((v, v, f"{'1.732 x ' if m['phase'] == 3 else ''}{fmt(m['volts'])} V x {fmt(lra)} LRA / 1000"))
    letter_given, hp_given = _given(row, "code_letter"), _given(row, "hp")
    if letter_given != hp_given:
        raise ValueError(f"Load row {i + 1} ({name}): the code letter and the horsepower go together. Give both, or "
                         "give the LRA instead.")
    if letter_given:
        hp = _row_need(row, i, "hp", minimum=0.1, maximum=5000)
        letter = str(row["code_letter"]).strip().upper()
        table = tables.TABLES["ess_code_letter_kva_per_hp"]["values"]
        if letter not in table:
            raise ValueError(f"Load row {i + 1} ({name}): code letter {row['code_letter']!r} is not on the table. "
                             "Letters run A to V, with no I, O or Q. Read it off the nameplate.")
        low, high = table[letter]
        if high is None:
            raise ValueError(f"Load row {i + 1} ({name}): code letter V has no top to its range. Give the LRA off the "
                             "nameplate instead.")
        r.use_table("ess_code_letter_kva_per_hp")
        lr.append((hp * high, hp * low, f"{fmt(hp)} hp x {fmt(high)} kVA per hp (letter {letter}, top of its range)"))
    if starts == "across the line" and not lr:
        raise ValueError(f"Missing input: loads[{i}].lra. Load row {i + 1} ({name}) is a motor that starts across the "
                         "line. Give its locked-rotor amps (LRA) off the nameplate, or its horsepower and code letter. "
                         "Ask the user.")
    lr_heavy = max(v[0] for v in lr) if lr else None
    lr_light = max(v[1] for v in lr) if lr else None
    if lr:
        best = max(lr, key=lambda v: v[0])
        r.step(f"{name}: locked-rotor kVA", "the largest figure given (more information never lowers the start)",
               best[2], f"{fmt(lr_heavy, 1)} kVA")
    pct = None
    if _given(row, "soft_start_percent") and starts != "soft starter":
        raise ValueError(f"Load row {i + 1} ({name}): soft_start_percent is read only when it starts on a soft "
                         "starter.")
    if starts == "across the line":
        heavy, light = lr_heavy, lr_light
    elif starts == "drive":
        k = float(defaults["drive start, times running kVA"])
        heavy, light = k * m["kva"], m["kva_light"]
        r.step(f"{name}: drive start", "running kVA x the pack's drive figure", f"{fmt(m['kva'], 2)} x {fmt(k)}",
               f"{fmt(heavy, 1)} kVA")
        r.warn(f"{name} starts on a drive. If the drive has a bypass, the bypass starts it across the line: run it "
               "again as across the line for that case.")
    else:
        pct = _row_need(row, i, "soft_start_percent", minimum=100, maximum=800) \
            if _given(row, "soft_start_percent") else None
        if pct is None:
            raise ValueError(f"Missing input: loads[{i}].soft_start_percent. Load row {i + 1} ({name}) starts on a "
                             "soft starter. Read its current limit setting, in percent of full-load current. Ask "
                             "the user.")
        heavy = pct / 100.0 * m["kva"]
        if lr_heavy is not None:
            heavy = min(heavy, lr_heavy)
        light = heavy
        r.step(f"{name}: soft starter", "current limit percent x running kVA (never more than locked rotor)",
               f"{fmt(pct)} percent x {fmt(m['kva'], 2)}", f"{fmt(heavy, 1)} kVA")
        r.warn(f"{name} starts on a soft starter set to {fmt(pct)} percent. Read the setting on the starter; the start "
               "also lasts longer than across the line, so it is held to the inverter's continuous rating here.")
    m["start"], m["start_light"], m["starts"] = heavy, light, starts


def _hours_in(hours: float, t: float) -> float:
    """The most hours a load that runs `hours` a day can run in the first t hours of an outage: its hours for each
    full day, and at most its hours of what is left."""
    days = math.floor(t / 24.0 + 1e-12)
    return days * hours + min(hours, max(0.0, t - 24.0 * days))


def _worst_start_kwh(rows, key: str, t: float) -> float:
    """The most the loads can draw in the first t hours of an outage: each load's hours a day counted from the
    moment the power goes out, so they all run together first."""
    return sum(m[key] * _hours_in(m["hours"], t) for m in rows)


def _worst_start_hours(rows, key: str, energy: float) -> tuple[float, str]:
    """(hours, words): how long `energy` kWh lasts when every load's hours start at the outage, the soonest the
    battery can run out at the hours given. The words are the stretches it runs through, for the worksheet."""
    daily = sum(m[key] * m["hours"] for m in rows)
    if energy <= 0:
        return 0.0, "no energy to draw"
    days = int(energy // daily)
    left = energy - days * daily
    if left <= 1e-12 and days > 0:
        days, left = days - 1, daily
    words = [f"{days} full {'day' if days == 1 else 'days'} of {fmt(daily, 2)} kWh"] if days else []
    marks = sorted({min(24.0, m["hours"]) for m in rows if m["hours"] > 0} | {24.0})
    start, used, off = 0.0, 0.0, 24.0 * days
    for end in marks:
        if end <= start:
            continue
        power = sum(m[key] for m in rows if m["hours"] >= end - 1e-12)
        if power > 0:
            if used + power * (end - start) >= left - 1e-12:
                at = start + (left - used) / power
                words.append(f"{fmt(power, 2)} kW from {fmt(off + start, 2)} h to {fmt(off + at, 2)} h")
                return off + at, ", then ".join(words)
            used += power * (end - start)
            words.append(f"{fmt(power, 2)} kW from {fmt(off + start, 2)} h to {fmt(off + end, 2)} h")
        start = end
    return 24.0 * (days + 1), ", then ".join(words)    # unreachable: left is at most a day's energy


def _near(a, b) -> bool:
    return abs(a - b) <= 0.1 * b


def _line_to_neutral(volts) -> bool:
    """A voltage the engine refuses as three-phase line to line (120, 277...): only a single-phase load runs on it."""
    try:
        core.line_to_line(volts, 3)
    except ValueError:
        return True
    return False


def _line_setup(r, rows, sys_volts, sys_phase):
    """Which lines each load can land on. Returns (lines, mult) when any load sits on fewer than all the lines of the
    backup side, else None (every load is spread evenly, and kVA added straight is exact)."""
    if sys_phase is None:
        if any(m["phase"] == 1 for m in rows) or any(m["line"] for m in rows):
            r.warn("Some loads are single-phase, but the backup side's voltage and phase were not given, so they are "
                   "added in kVA against the whole inverter. On a three-phase or 120/240 inverter a single-phase load "
                   "loads one or two lines only. Give backup_volts and backup_phase to check each line.")
        return None
    v = sys_volts
    if sys_phase == 3:
        lines, mult = ("A", "B", "C"), math.sqrt(3) * v
        ln_v = (v / math.sqrt(3),)
    else:
        lines, mult = ("A", "B"), v
        ln_v = (v / 2.0, v / math.sqrt(3))
    for m in rows:
        rv = m["volts"] if m["volts"] is not None else v
        tag = f"Load row {m['i'] + 1} ({m['name']})"
        if m["phase"] == 3:
            if sys_phase != 3:
                raise ValueError(f"{tag} is three-phase, but the backup side is single-phase. Read both back and ask.")
            if not _near(rv, v):
                raise ValueError(f"{tag} is {fmt(rv)} V three-phase on {article(fmt(v))} V backup side. Read both back.")
            m["div"], m["options"] = math.sqrt(3) * v, [lines]
        elif _near(rv, v):
            m["div"] = rv
            m["options"] = [("A", "B"), ("B", "C"), ("A", "C")] if sys_phase == 3 else [("A", "B")]
        elif any(_near(rv, x) for x in ln_v):
            m["div"], m["options"] = rv, [(x,) for x in lines]
        else:
            raise ValueError(f"{tag} is {fmt(rv)} V single-phase, which is neither line to line nor line to neutral on "
                             f"the {fmt(v)} V backup side. Read both back and ask.")
        if m["line"]:
            word = m["line"].upper().replace("L1", "A").replace("L2", "B").replace("L3", "C")
            pick = tuple(sorted({ch for ch in word if ch in "ABC"}))
            if pick not in m["options"] or m["options"] == [lines]:
                raise ValueError(f"{tag}: line {m['line']!r} does not fit this load on this backup side. A "
                                 "line-to-neutral load is on one line (A, B or C); a line-to-line single-phase load "
                                 "on two (AB, BC or CA). Leave it out for a load spread on every line.")
            m["options"] = [pick]
    if all(o == lines for m in rows for o in m["options"]):
        return None
    return lines, mult


def _worst_line(entries, lines, mult, worst: bool) -> float:
    """The most-loaded line, as equivalent kVA (amps x mult / 1000). worst: the arrangement of the single-phase
    loads that loads one line most; otherwise the best spread of them."""
    combos = 1
    for options, _ in entries:
        combos *= len(options)
    if combos > 20000:
        if worst:
            return sum(a for _, a in entries) * mult / 1000.0
        return sum(a * len(o[0]) for o, a in entries) / len(lines) * mult / 1000.0
    best = None
    for pick in itertools.product(*[o for o, _ in entries]):
        load = dict.fromkeys(lines, 0.0)
        for (_, a), chosen in zip(entries, pick):
            for ln in chosen:
                load[ln] += a
        top = max(load.values())
        if best is None or (top > best if worst else top < best):
            best = top
    return best * mult / 1000.0


@register("ess-backup",
          "Battery backup for critical loads: how many hours the battery runs them, whether the inverter carries the "
          "running load, and whether it can start each motor with the others running.",
          EXAMPLE, TALK, contract=True)
def calculate(inputs: dict) -> Result:
    defaults = tables.TABLES["ess_backup_defaults"]["values"]
    r = Result("ess-backup", "Battery backup runtime and starting", {}, {})
    r.use_table("ess_backup_defaults")

    # ---- the battery's energy
    raw_kwh = inputs.get("battery_kwh")
    if isinstance(raw_kwh, str) and "kw" in raw_kwh.lower().replace(" ", "") and "kwh" not in raw_kwh.lower():
        raise ValueError(f"Input 'battery_kwh' is {raw_kwh!r}, which is power (kW). The battery's size is energy, in "
                         "kWh, on its label or data sheet. Ask the user.")
    if _given(inputs, "battery_kwh") and (_given(inputs, "battery_amp_hours") or _given(inputs, "battery_volts")):
        raise ValueError("Give the battery as kWh, or as amp-hours with its voltage, not both.")
    if _given(inputs, "battery_kwh"):
        kwh = need(inputs, "battery_kwh", minimum=0.1, maximum=1000000)
        how = f"{fmt(kwh)} kWh"
    elif _given(inputs, "battery_amp_hours") or _given(inputs, "battery_volts"):
        ah = need(inputs, "battery_amp_hours", minimum=1, maximum=10000000)
        vb = need(inputs, "battery_volts", minimum=6, maximum=1500)
        kwh = ah * vb / 1000.0
        how = f"{fmt(ah)} Ah x {fmt(vb)} V / 1000"
        r.step("Battery energy from amp-hours", "Ah x battery volts / 1000", how, f"{fmt(kwh, 2)} kWh")
    else:
        need(inputs, "battery_kwh")
        kwh = 0.0
    basis_word = str(inputs.get("kwh_basis") or "").strip().lower()
    if basis_word in ("usable", "usable energy", "available"):
        basis = "usable"
    elif basis_word in ("total", "nameplate", "rated", "nominal", "label", ""):
        basis = "total"
    else:
        raise ValueError(f"Input 'kwh_basis' is {inputs.get('kwh_basis')!r}. Say usable (the data sheet's usable "
                         "energy) or total (the label's rated energy).")
    chem_word = str(inputs.get("chemistry") or "").strip().lower()
    chem = CHEM.get(chem_word) if chem_word else None
    if chem_word and chem is None:
        raise ValueError(f"Input 'chemistry' is {inputs.get('chemistry')!r}. Say lithium or lead acid (or nickel, "
                         "flow).")
    dod = _pct(inputs, "depth_of_discharge_percent", 10, 100)
    if basis == "usable":
        if dod is not None:
            raise ValueError("The kWh given is the usable figure, which already has the depth of discharge in it. "
                             "Take depth_of_discharge_percent out, or give the total kWh.")
        usable = kwh
        r.step("Usable energy", "the usable figure given", how, f"{fmt(usable, 2)} kWh")
    else:
        if not basis_word:
            r.step("Which kWh this is", "not said, so taken as the total on the label, the smaller usable figure",
                   "kwh_basis not given", "total")
        if dod is None:
            key = {"lithium": "usable percent of total, lithium", "lead acid": "usable percent of total, lead acid"}\
                .get(chem or "", "usable percent of total, other or unknown")
            dod = float(defaults[key])
            r.step("Usable share of the total", "not given; the pack's heavy figure for this chemistry",
                   chem or "chemistry not said", f"{fmt(dod)} percent")
        usable = kwh * dod / 100.0
        r.step("Usable energy", "total kWh x usable percent", f"{fmt(kwh, 2)} x {fmt(dod)} percent",
               f"{fmt(usable, 2)} kWh")
    charge = need(inputs, "charge_at_outage_percent", minimum=0, maximum=100)
    if 0 < charge <= 1:
        raise ValueError(f"Input 'charge_at_outage_percent' is {charge}. Give it in percent: 100 for full, not 1.")
    if charge < 5:
        raise ValueError(f"Input 'charge_at_outage_percent' is {charge} percent. At that charge there is no backup "
                         "to study. Read it back and ask.")
    if _given(inputs, "discharge_efficiency_percent") and _given(inputs, "round_trip_efficiency_percent"):
        raise ValueError("Give the discharge efficiency or the round-trip efficiency, not both.")
    eff = _pct(inputs, "discharge_efficiency_percent", 50, 100)
    rte = _pct(inputs, "round_trip_efficiency_percent", 50, 100)
    if eff is not None:
        r.step("Battery to AC efficiency", "given", "", f"{fmt(eff)} percent")
    elif rte is not None:
        eff = 100.0 * math.sqrt(rte / 100.0)
        r.step("Battery to AC efficiency", "square root of the round trip: the trip out is half the losses",
               f"sqrt({fmt(rte)} percent)", f"{fmt(eff, 1)} percent")
    else:
        eff = float(defaults["battery to AC efficiency percent"])
        r.step("Battery to AC efficiency", "not given; the pack's heavy figure", "", f"{fmt(eff)} percent")
    avail = usable * charge / 100.0
    ac_light = avail * eff / 100.0
    r.step("Energy when the power goes out", "usable kWh x charge at the outage, the charge read as percent of the "
           "usable energy", f"{fmt(usable, 2)} x {fmt(charge)} percent", f"{fmt(avail, 2)} kWh")
    avail_heavy = avail
    if basis == "total" and charge < 100:
        # Read as percent of the total, the bottom (100 - usable share) percent is never used.
        avail_heavy = max(0.0, kwh * (charge - (100.0 - dod)) / 100.0)
        r.step("The same, with the charge read as percent of the total", "total kWh x (charge - the share never "
               "used)", f"{fmt(kwh, 2)} x ({fmt(charge)} - {fmt(100 - dod)}) percent", f"{fmt(avail_heavy, 2)} kWh")
    ac = avail_heavy * eff / 100.0
    r.step("Energy delivered as AC", "that x efficiency" + (" (the smaller reading)" if avail_heavy < avail else ""),
           f"{fmt(avail_heavy, 2)} x {fmt(eff, 1)} percent", f"{fmt(ac, 2)} kWh")
    if avail_heavy + 1e-9 < avail:
        r.check("Charge at the outage", True, f"MARGINAL. If the {fmt(charge)} percent is of the battery's usable "
                f"energy, it holds {fmt(avail, 2)} kWh; if it is of the total, {fmt(avail_heavy, 2)} kWh above the part "
                "it never uses. The runtime uses the smaller. Ask which the battery's display or backup reserve "
                "setting means, or give the usable kWh.")

    # ---- the inverter
    if _given(inputs, "inverter_kva") and _given(inputs, "inverter_kw"):
        raise ValueError("Give the inverter's continuous rating once, as kVA or kW.")
    if _given(inputs, "inverter_kw"):
        inv = need(inputs, "inverter_kw", minimum=0.5, maximum=100000)
        r.step("Inverter continuous rating", "kW taken as kVA: at unity power factor they are the same, and an "
               "inverter rated more kVA than kW only carries more", f"{fmt(inv)} kW", f"{fmt(inv)} kVA")
    else:
        inv = need(inputs, "inverter_kva", minimum=0.5, maximum=100000)
    short = float(defaults["shortest battery hours at the inverter rating"])
    if usable / inv < short:
        raise ValueError(f"The battery's {fmt(usable, 2)} usable kWh runs its {fmt(inv)} kVA inverter for under "
                         f"{int(short * 60)} minutes at full output. That is a power figure (kW) typed as energy "
                         "(kWh), or the wrong inverter. Read the battery label for kWh. A UPS ride-through battery is "
                         "not what this calculator studies.")
    if abs(kwh - inv) < 1e-9:
        r.warn(f"The battery ({fmt(kwh)} kWh) and the inverter ({fmt(inv)} kVA) are the same number. Check that one "
               "is not the other typed twice.")
    sys_phase = core.phase_of(inputs["backup_phase"], "backup_phase") if _given(inputs, "backup_phase") else None
    sys_volts = need(inputs, "backup_volts", minimum=100, maximum=1000) if _given(inputs, "backup_volts") else None
    if (sys_phase is None) != (sys_volts is None):
        raise ValueError("Give backup_volts and backup_phase together: the backup side's voltage and phase.")
    if sys_phase == 3:
        sys_volts = core.line_to_line(sys_volts, 3, "backup_volts")
    surge = None
    if _given(inputs, "surge_kva") and _given(inputs, "surge_amps"):
        raise ValueError("Give the inverter's surge once, as kVA or as amps.")
    if _given(inputs, "surge_kva"):
        surge = need(inputs, "surge_kva", minimum=0.5, maximum=500000)
    elif _given(inputs, "surge_amps"):
        sa = need(inputs, "surge_amps", minimum=1, maximum=1000000)
        if sys_volts is None:
            raise ValueError("The surge is in amps. Give backup_volts and backup_phase so it can be turned into kVA.")
        surge = _kva_from_amps(sa, sys_volts, sys_phase)
        r.step("Inverter surge", "amps x volts (x 1.732 three-phase) / 1000", f"{fmt(sa)} A at {fmt(sys_volts)} V",
               f"{fmt(surge, 1)} kVA")
    surge_s = need(inputs, "surge_seconds", minimum=0.01, maximum=3600) if _given(inputs, "surge_seconds") else None
    if surge_s is not None and surge is None:
        raise ValueError("surge_seconds is given with no surge rating. Give surge_kva or surge_amps, or take it out.")
    if surge is not None and surge + 1e-9 < inv:
        raise ValueError(f"The surge rating, {fmt(surge, 1)} kVA, is under the continuous {fmt(inv)} kVA. A surge is "
                         "the short-time peak, at or over continuous. Read both back and ask.")

    rows = _loads(inputs, sys_volts, sys_phase, defaults)
    for m in rows:
        r.step(f"{m['name']}: running", "kVA for the inverter, kW for the battery", m["src"] or "given",
               f"{fmt(m['kva'], 2)} kVA, {fmt(m['kw'], 2)} kW, {fmt(m['hours'])} h a day"
               + ("" if m["hours_given"] else " (not given: all day)"))
    defaulted = [m["name"] for m in rows if m["pf_defaulted"]]

    # ---- continuous
    run_kva = sum(m["kva"] for m in rows)
    run_kva_light = sum(m["kva_light"] for m in rows)
    r.step("Running load on the inverter", "sum of running kVA (added straight: the upper bound)",
           " + ".join(fmt(m["kva"], 2) for m in rows), f"{fmt(run_kva, 2)} kVA of {fmt(inv)} kVA")
    if sys_phase == 3 and any(not m["phase_given"] and m["phase"] == 3 for m in rows):
        r.warn("Loads with no phase given are taken as spread evenly across the three lines. A single-phase load "
               "loads one or two lines only: give its phase and volts so each line is checked.")
    setup = _line_setup(r, rows, sys_volts, sys_phase)
    per_line = ""
    unplaced = []
    if setup is not None:
        lines, mult = setup
        unplaced = [m["name"] for m in rows if len(m["options"]) > 1]
        how_eq = f"amps x {'1.732 x ' if sys_phase == 3 else ''}{fmt(sys_volts)} V / 1000"
        run_kva = _worst_line([(m["options"], m["kva"] * 1000 / m["div"]) for m in rows], lines, mult, True)
        run_kva_light = _worst_line([(m["options"], m["kva_light"] * 1000 / m["div"]) for m in rows], lines, mult,
                                    False)
        per_line = " on the worst line"
        r.step("Running load on the worst line", "single-phase loads land on one or two lines, so each line is "
               "checked: the most-loaded line, turned back into kVA (" + how_eq + "), with the single-phase loads "
               "all on one line at the heavy end and spread best at the light end",
               f"{fmt(run_kva * 1000 / mult, 1)} A heavy, {fmt(run_kva_light * 1000 / mult, 1)} A light, against "
               f"{fmt(inv * 1000 / mult, 1)} A a line", f"{fmt(run_kva, 2)} kVA of {fmt(inv)} kVA")
    why = []
    if unplaced:
        why.append("the line each single-phase load is on (" + ", ".join(unplaced) + ")")
    if defaulted:
        why.append("the power factor, kVA or amps of: " + ", ".join(defaulted))
    name = "Inverter carries the running load"
    if run_kva <= inv + 1e-9:
        r.check(name, True, f"{fmt(run_kva, 2)} kVA{per_line} against the {fmt(inv)} kVA continuous rating "
                            f"({fmt(100 * run_kva / inv, 0)} percent).")
    elif run_kva_light > inv + 1e-9:
        shown, lim = side_by_side(run_kva_light, inv, fmt(run_kva_light, 2), fmt(inv))
        r.check(name, False, f"{shown} kVA{per_line} even at the light end, over the {lim} kVA "
                             "continuous rating. Shed a load from the backup panel, move single-phase loads to "
                             "other lines, or add inverter capacity.")
    else:
        r.check(name, True, f"MARGINAL. {fmt(run_kva, 2)} kVA{per_line} at the heavy end, {fmt(run_kva_light, 2)} kVA "
                            f"at the light end, against {fmt(inv)} kVA. Give " + "; and ".join(why) + ".")

    # ---- motor starting
    motors = [m for m in rows if m["motor"]]
    worst = None
    start_s = float(defaults["motor start seconds"])
    for m in motors:
        _start(r, m, defaults)
        if setup is None:
            others = sum(o["kva"] for o in rows) - m["kva"]
            others_light = sum(o["kva_light"] for o in rows) - m["kva_light"]
            heavy, light = m["start"] + others, m["start_light"] + others_light
            r.step(f"{m['name']} starting with the others running", "its starting kVA + the others' running kVA "
                   "(added straight: the upper bound)", f"{fmt(m['start'], 1)} + {fmt(others, 2)}",
                   f"{fmt(heavy, 1)} kVA")
        else:
            heavy = _worst_line([(o["options"], (m["start"] if o is m else o["kva"]) * 1000 / o["div"])
                                 for o in rows], lines, mult, True)
            light = _worst_line([(o["options"], (m["start_light"] if o is m else o["kva_light"]) * 1000 / o["div"])
                                 for o in rows], lines, mult, False)
            r.step(f"{m['name']} starting with the others running", "its starting amps + the others' running amps on "
                   "the worst line, turned back into kVA (" + how_eq + ")",
                   f"{fmt(heavy * 1000 / mult, 1)} A heavy, {fmt(light * 1000 / mult, 1)} A light",
                   f"{fmt(heavy, 1)} kVA")
        cname = f"Start {m['name']} with the others running"
        ramp = m["starts"] in ("drive", "soft starter")
        if ramp or surge is None:
            cap, what = inv, "the continuous rating"
        else:
            cap, what = surge, "the surge rating"
        if heavy <= cap + 1e-9:
            if not ramp and surge is not None and surge_s is None and heavy > inv + 1e-9:
                r.check(cname, True, f"MARGINAL. {fmt(heavy, 1)} kVA is within the {fmt(surge, 1)} kVA surge, but how "
                                     "long the surge lasts was not given. Read the seconds off the data sheet.")
            elif not ramp and surge_s is not None and surge_s + 1e-9 < start_s and heavy > inv + 1e-9:
                r.check(cname, True, f"MARGINAL. {fmt(heavy, 1)} kVA is within the {fmt(surge, 1)} kVA surge, but the "
                                     f"surge lasts {fmt(surge_s)} s and a start can take {fmt(start_s)} s or more.")
            else:
                r.check(cname, True, f"{fmt(heavy, 1)} kVA{per_line} against {what}, {fmt(cap, 1)} kVA.")
        elif surge is None and not ramp:
            r.check(cname, True, f"MARGINAL. {fmt(heavy, 1)} kVA is over the {fmt(inv)} kVA continuous rating and no "
                                 "surge rating was given. Give the inverter's surge kVA and seconds.")
        elif ramp and surge is not None and heavy <= surge + 1e-9:
            r.check(cname, True, f"MARGINAL. {fmt(heavy, 1)} kVA is over the {fmt(inv)} kVA continuous rating and "
                                 f"within the surge. A {m['starts']} ramp can outlast the surge: read the ramp time.")
        elif light > cap + 1e-9:
            shown, lim = side_by_side(light, cap, fmt(light, 1), fmt(cap, 1))
            r.check(cname, False, f"{shown} kVA{per_line} even at the light end, over {what}, {lim} "
                                  "kVA. Start it with fewer loads on, a soft starter or drive, or more inverter.")
        else:
            gaps = []
            if m["start"] > m["start_light"] + 1e-9:
                gaps.append("the LRA in place of the code letter" if m["starts"] == "across the line" else
                            "the drive's starting current (its current limit; the pack takes "
                            f"{fmt(defaults['drive start, times running kVA'])} times running)")
            gaps += why
            if not gaps:
                gaps.append("the power factor or kVA of the other loads")
            r.check(cname, True, f"MARGINAL. {fmt(heavy, 1)} kVA{per_line} at the heavy end, {fmt(light, 1)} kVA at "
                                 f"the light end, against {what}, {fmt(cap, 1)} kVA. Give " + "; and ".join(gaps)
                                 + ".")
        margin = cap - heavy
        if worst is None or margin < worst[0]:
            worst = (margin, m, heavy, cap)

    # ---- runtime
    all_kw = sum(m["kw"] for m in rows)
    all_kw_light = sum(m["kw_light"] for m in rows)
    daily = sum(m["kw"] * m["hours"] for m in rows)
    daily_light = sum(m["kw_light"] * m["hours"] for m in rows)
    r.step("Every load running at once", "sum of running kW", " + ".join(fmt(m["kw"], 2) for m in rows),
           f"{fmt(all_kw, 2)} kW")
    t_all = ac / all_kw
    r.step("Runtime with every load running", "AC kWh / kW", f"{fmt(ac, 2)} / {fmt(all_kw, 2)}",
           f"{fmt(t_all, 1)} h")
    if daily <= 0:
        raise ValueError("Every load runs zero hours a day, so nothing draws the battery. Read the hours back.")
    avg = daily / 24.0
    r.step("Energy in a day at the hours given", "sum of kW x hours a day",
           " + ".join(f"{fmt(m['kw'], 2)} x {fmt(m['hours'])}" for m in rows), f"{fmt(daily, 1)} kWh a day")
    t_duty = ac / avg
    r.step("Runtime at the hours given", "AC kWh / (kWh a day / 24)", f"{fmt(ac, 2)} / {fmt(avg, 2)} kW average",
           f"{fmt(t_duty, 1)} h")
    t_duty_light = ac_light / (daily_light / 24.0)
    t_worst, worst_words = _worst_start_hours(rows, "kw", ac)
    r.step("Runtime if the outage starts as the loads come on together",
           "each load's hours a day counted from the moment the power goes out, so they all run together first: "
           "the soonest the battery can run out at the hours given",
           f"{fmt(ac, 2)} kWh drawn at {worst_words}", f"{fmt(t_worst, 1)} h")
    solar = need(inputs, "solar_kwh_per_day", minimum=0, maximum=1000000) if _given(inputs, "solar_kwh_per_day") \
        else 0.0
    solar_words = ""
    if solar > 0:
        net = daily - solar
        if net <= 0:
            solar_words = (f"with {fmt(solar)} kWh of solar a day, the battery does not run down over a full day on a "
                           "day like that; the first night still comes out of the battery")
        else:
            t_solar = ac / (net / 24.0)
            solar_words = f"with {fmt(solar)} kWh of solar a day, about {fmt(t_solar, 1)} h"
        r.step("With solar recharge", "kWh a day less the solar kWh a day", f"{fmt(daily, 1)} - {fmt(solar)}",
               solar_words)
        r.warn("Solar recharges the battery in an outage only if the solar is on the backup side and the system is "
               "built to keep it running off grid. Cloudy days make less. The runtime without solar is the one to "
               "plan on.")
    else:
        r.step("Solar recharge", "none counted unless it is given", "solar_kwh_per_day not given", "none")
    target = need(inputs, "target_hours", minimum=0.1, maximum=100000) if _given(inputs, "target_hours") else None
    if target is not None:
        tname = "Runtime meets the target"
        # A clean pass holds whatever hour the outage starts: the heavy end's energy covers the most the loads can
        # draw in the target's hours, every load's hours counted from the outage.
        worst_need = _worst_start_kwh(rows, "kw", target)
        r.step("Most the loads can draw in the target's hours", "each load's kW x the hours it can run in that time, "
               "its hours a day counted from the outage (full days x hours a day + the hours of what is left)",
               " + ".join(f"{fmt(m['kw'], 2)} x {fmt(_hours_in(m['hours'], target), 2)}" for m in rows),
               f"{fmt(worst_need, 2)} kWh against {fmt(ac, 2)} kWh of AC")
        if worst_need <= ac + 1e-9:
            r.check(tname, True, f"About {fmt(t_worst, 1)} h even if the outage starts as the loads come on together "
                                 f"({fmt(t_duty, 1)} h on an average day at the hours given), against {fmt(target)} "
                                 "h. No solar counted.")
        elif t_duty_light + 1e-9 < target:
            r.check(tname, False, f"About {fmt(t_duty_light, 1)} h even at the light end, short of {fmt(target)} h. "
                                  "A bigger battery, fewer loads, or fewer hours on them.")
        else:
            open_ = []
            # The defaults are named where settling them can clear it: always when the average day is short at the
            # heavy end; when only the start hour is in doubt, only if the light end covers the worst start.
            settles = (t_duty + 1e-9 < target
                       or _worst_start_kwh(rows, "kw_light", target) <= ac_light + 1e-9)
            if settles and avail_heavy + 1e-9 < avail:
                open_.append("the usable kWh, or say whether the charge percent is of the usable energy or the total")
            if settles and defaulted:
                open_.append("the power factor or kW of: " + ", ".join(defaulted))
            if t_duty + 1e-9 >= target:
                head = (f"MARGINAL. About {fmt(t_duty, 1)} h on an average day at the hours given, against "
                        f"{fmt(target)} h, but about {fmt(t_worst, 1)} h if the outage starts as the loads come on "
                        "together.")
            else:
                head = (f"MARGINAL. {fmt(t_duty, 1)} h at the heavy end, {fmt(t_duty_light, 1)} h at the light end, "
                        f"against {fmt(target)} h; about {fmt(t_worst, 1)} h at the heavy end if the outage starts as "
                        "the loads come on together.")
            r.check(tname, True, head + (" Give " + "; and ".join(open_) + "." if open_ else "")
                    + " Say which loads run together and when, or shed some from the backup panel.")

    # ---- what is not worked
    r.warn("Runtime is an estimate. Cold shortens it, an aging battery holds less, and the inverter draws its own "
           "power while idle, which is not counted. A lithium battery may not charge below freezing.")
    r.warn("Starting kVA is added straight to the running kVA, the upper bound: a motor starts at a low power factor, "
           "so the real peak is a little less. The inverter maker's own motor-start figure (often in LRA it can "
           "start) is the better number if they publish one.")
    r.warn("If this battery is an emergency or legally required source, the code sets a minimum runtime at full load "
           "(Articles 700 and 701, believed 1.5 hours; check your book) and much more besides. This calculator "
           "studies optional standby backup (Article 702).")
    r.warn("Where the battery may go, its disconnect, working space and fire code limits: use the battery "
           "installation checklist. Fire code limits come from the fire marshal and the adopted fire code, and vary "
           "a lot by place.")

    # ---- the answer
    failed = [c.name for c in r.checks if c.state == "fail"]
    marginal = [c.name for c in r.checks if c.state == "marginal"]
    head = (f"About {fmt(t_duty, 1)} h at the hours you gave; {fmt(t_all, 1)} h with every load running at once; "
            f"{fmt(t_worst, 1)} h if the outage starts as the loads come on together")
    r.answer = {"runtime": head + ". No solar recharge counted." if not solar_words else head + "; " + solar_words + "."}
    r.answer["energy"] = (f"{fmt(ac, 1)} kWh delivered as AC from {fmt(kwh, 1)} kWh "
                          f"({basis}), {fmt(charge)} percent charged")
    r.answer["running load"] = f"{fmt(run_kva, 2)} kVA{per_line} of {fmt(inv)} kVA continuous"
    if worst is not None:
        r.answer["hardest start"] = (f"{worst[1]['name']}: {fmt(worst[2], 1)} kVA{per_line} with the others running, against "
                                     f"{fmt(worst[3], 1)} kVA")
    if failed:
        r.answer["FAILED"] = "; ".join(failed)
    if marginal:
        r.answer["MARGINAL"] = "; ".join(marginal)
    r.figure_svg = _figure(r, ac, t_all, t_duty, t_worst, target, run_kva, inv, worst)
    return r


def _figure(r, ac, t_all, t_duty, t_worst, target, run_kva, inv, worst) -> str:
    c = svg.Canvas(900, 560, "Battery backup runtime and starting",
                   f"{fmt(ac, 1)} kWh delivered as AC, {fmt(inv)} kVA inverter")
    x, w = 250, 440
    hmax = max(t_duty, t_all, target or 0, 0.1) * 1.15
    y = c.top + 40
    c.text(40, y - 12, "Runtime", 15, svg.INK, "start", "700")
    c.text(40, y + 18, "every load running", 12.5, svg.SECONDARY)
    c.bar(x, y, w, 24, t_all / hmax, svg.INK, None, f"{fmt(t_all, 1)} h")
    c.text(40, y + 62, "at the hours given", 12.5, svg.SECONDARY)
    c.bar(x, y + 44, w, 24, t_duty / hmax, svg.ACCENT, None, f"{fmt(t_duty, 1)} h")
    c.text(40, y + 106, "outage as loads come on", 12.5, svg.SECONDARY)
    c.bar(x, y + 88, w, 24, t_worst / hmax, svg.ACCENT, None, f"{fmt(t_worst, 1)} h")
    if target:
        tx = x + w * target / hmax
        short = any(ch.name == "Runtime meets the target" and ch.state == "fail" for ch in r.checks)
        c.line(tx, y - 6, tx, y + 118, svg.RISK if short else svg.INK, 2, "5 4")
        c.text(tx, y + 134, f"target {fmt(target)} h", 12, svg.INK, "middle", "600")
    y2 = y + 184
    c.text(40, y2 - 12, "Inverter", 15, svg.INK, "start", "700")
    c.text(40, y2 + 18, "running load", 12.5, svg.SECONDARY)
    scale = max(1.25, run_kva / inv * 1.1)
    c.bar(x, y2, w, 24, run_kva / inv / scale, svg.ACCENT, 1 / scale, f"{fmt(run_kva, 2)} of {fmt(inv)} kVA")
    if worst is not None:
        margin, m, heavy, cap = worst
        s2 = max(1.25, heavy / cap * 1.1)
        c.text(40, y2 + 62, "hardest start", 12.5, svg.SECONDARY)
        c.bar(x, y2 + 44, w, 24, heavy / cap / s2, svg.ACCENT, 1 / s2, f"{fmt(heavy, 1)} of {fmt(cap, 1)} kVA")
        c.text(40, y2 + 82, m["name"][:30], 11.5, svg.SECONDARY)
    failed = any(ch.state == "fail" for ch in r.checks)
    c.tag(450, y2 + 150, f"about {fmt(t_duty, 1)} h at the hours given", size=15)
    words = r.answer.get("FAILED") or r.answer.get("MARGINAL") or "Runs and starts every load given."
    c.text(40, y2 + 196, ("Over: " if failed else "Check: " if "MARGINAL" in r.answer else "") + words[:90], 13.5,
           svg.RISK if failed else svg.INK, "start", "700")
    c.caption("Hours of battery at the loads given, and the inverter against the running load and the hardest "
              "motor start. No solar counted.")
    return c.render()
