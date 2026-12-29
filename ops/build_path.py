"""Work out every answer on the beginner path ahead of time, with the same calculators the cards run.

Writes docs/site/path/<job>.json for each of the six jobs (each result a screen shows, and the figures its words
name) and docs/site/path/lessons.json (the "Learn it yourself" half of each card's lesson, as HTML). Every right
answer is read out of a calculator's own answer or steps. The only sums made here are wrong answers to choose from.

    python ops/build_path.py            write the files
    python ops/build_path.py --check    change nothing; fail if a file no longer matches the calculators
"""

import argparse
import copy
import html
import importlib.util
import json
import re
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "docs" / "site"
OUT = SITE / "path"
REPO = "https://github.com/BTCElectrician/ohmni-fieldcraft/blob/main/"

_spec = importlib.util.spec_from_file_location("bridge", SITE / "py" / "bridge.py")
bridge = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bridge)
from ohmni_calc.tables import TABLES

HOT_ROOM_C = 40          # the mechanical room, 104 F: the same room as card 08's practice job
PIPES = ["1/2", "3/4", "1", "1-1/4"]
WIRES = ["14", "12", "10", "8", "6", "4", "3"]
# Practice fans. The first is card 07's own practice job. The other nameplate amps are made up, each a little
# under the code book's table, the way most nameplates read.
FANS = [(10, 208, 28), (15, 208, 42), (5, 208, 15), (20, 208, 54), (15, 460, 19), (7.5, 208, 22)]


KINDS = {name: tool["kind"] for name, tool in json.loads((SITE / "py" / "manifest.json").read_text(encoding="utf-8"))["tools"].items()}


def run(tool: str, inputs: dict) -> dict:
    inputs = copy.deepcopy(inputs)
    out = json.loads(bridge.run_tool(KINDS.get(tool, "engine"), tool, json.dumps(inputs)))
    if not out["ok"]:
        raise SystemExit(f"{tool} would not run {inputs}: {out['needs']}")
    kept = {k: out[k] for k in ("ok", "answer", "checks", "steps", "warnings")}
    if tool == "conduit-fill":   # its picture is where the wires sit in the pipe; the others draw from the figures
        kept["figure_svg"] = out["figure_svg"]
    return {"inputs": inputs, "result": kept}


def step(job: dict, label: str) -> dict:
    return next(s for s in job["result"]["steps"] if s["label"].startswith(label))


def amps(text: str) -> str:
    return re.search(r"([\d.,]+) A\b", text).group(1).removesuffix(".0")


def motor(hp, volts, plate) -> dict:
    return run("motor-circuit", {"hp": hp, "volts": volts, "phase": 3, "motor_type": "squirrel cage", "nameplate_fla": plate,
                                 "service_factor": 1.15, "low_speed_or_high_torque": "no", "design_letter": "B",
                                 "terminals_marked_75c": "yes", "material": "cu"})


def heat(size: str, load: float, ccc: int, ambient=HOT_ROOM_C) -> dict:
    return run("wire-derating", {"material": "cu", "size": size, "insulation": "THHN", "ambient_c": ambient, "ccc": ccc, "nipple": "no",
                                 "rooftop_in_sun": "no", "wet_location": "no", "terminals_marked_75c": "yes", "continuous_amps": 0,
                                 "noncontinuous_amps": load})


def pipe(size: str, count: int, ground: str, trade: str) -> dict:
    return run("conduit-fill", {"conduit_type": "EMT", "trade_size": trade, "nipple": False, "conductors": [
        {"size": size, "count": count, "insulation": "THHN", "compact": False},
        {"size": ground, "count": 1, "insulation": "THHN", "compact": False}]})


def fan(hp, volts, plate) -> tuple[dict, dict]:
    m = motor(hp, volts, plate)
    a = m["result"]["answer"]
    wire = re.match(r"#(\S+) Cu", a["branch wire"]).group(1)
    need = amps(step(m, "Branch wire must carry")["result"])
    breaker = amps(a["breaker"])
    g = run("grounding", {"ocpd_amps": float(breaker), "material": "cu", "raceways": 1, "phases_upsized": "no",
                          "installed_phase_size": wire, "installed_sets": 1})
    ground = re.match(r"#(\S+) Cu", g["result"]["answer"]["equipment ground"]).group(1)
    hot = heat(wire, float(need), 3)
    fills = {t: pipe(wire, 3, ground, t) for t in PIPES}
    fits = next(t for t in PIPES if fills[t]["result"]["checks"][0]["state"] == "pass")
    # The path says the wire still carries its load in the hot room. The calculator's own two load checks must agree.
    held = [c["state"] for c in hot["result"]["checks"] if c["name"].startswith("Condition")]
    if held != ["pass", "pass"]:
        raise SystemExit(f"{hp} hp at {volts} V: #{wire} does not hold in the hot room: {held}")
    facts = {"hp": hp, "volts": volts, "plate": plate, "table": amps(a["full-load current"]), "need": need, "wire": wire,
             "needMath": step(m, "Branch wire must carry")["substitution"], "breaker": breaker,
             "breakerMath": step(m, "Short-circuit device, inverse-time breaker")["substitution"],
             "ground": ground, "pipe": fits, "limit": fills[fits]["result"]["answer"]["limit"],
             "fill": {t: fills[t]["result"]["answer"]["fill"] for t in PIPES}, "left": amps(hot["result"]["answer"]["usable ampacity"])}
    return facts, {"motor": m, "ground": g, "heat": hot, "pipe": fills}


def build_fan() -> dict:
    fans, first = [], None
    for f in FANS:
        facts, jobs = fan(*f)
        fans.append(facts)
        first = first or jobs
    main = fans[0]
    carries = {}
    for size in WIRES:   # what each wire is good for at 75 C lugs, before heat or a crowded pipe
        carries[size] = amps(step(heat(size, 1, 3, 30), "Terminal limit")["result"])
    # What the code book prints for each wire and pipe, so someone can work the fill out by hand.
    across, area, room = {}, {}, {}
    for size in WIRES:
        job = pipe(size, 3, size, "1")
        across[size] = step(job, "Diameter of one")["result"].split()[0]
        area[size] = step(job, "Area of one")["result"].split()[0]
    for trade in PIPES:
        room[trade] = step(pipe("8", 3, "8", trade), "Permitted area")["result"].split()[0]
    return {
        "fans": fans, "carries": carries, "across": across, "area": area, "room": room, "pipes": PIPES, "motor": first["motor"], "ground": first["ground"],
        "heat": {str(n): heat(main["wire"], float(main["need"]), n * 3) for n in (1, 2, 3, 4)},
        "pipe": {t: first["pipe"][t] for t in ("1/2", "3/4")},
        "more": {str(n): pipe(main["wire"], n, main["ground"], main["pipe"]) for n in range(3, 8)},
        "bend": bend(main["pipe"], 1), "bends": {str(g): slim(bend(main["pipe"], g)) for g in (0.5, 1, 2, 4)},
    }


def bend(trade: str, gap: float) -> dict:
    """The fan's pipe beside a 2 inch that already turns a 90 on the code table's one-shot radius, 9-1/2 inches."""
    return run("matching-bend", {"existing_trade_size": "2", "existing_conduit_type": "EMT", "existing_centerline_radius_in": 9.5, "angle": 90,
                                 "new_trade_size": trade, "new_conduit_type": "EMT", "gap_in": gap, "side": "inside", "to_existing_start_in": 36})


# ---------- the other five jobs ----------

def first(tool: str) -> dict:
    """The inputs of a card's own practice job."""
    return json.loads((SITE / "py" / "first" / f"{tool}.json").read_text(encoding="utf-8"))["inputs"]


def slim(job: dict) -> dict:
    """A result that only a picture and a line or two of words read: its steps without their rules, no fine print."""
    kept = copy.deepcopy(job)
    kept["result"].pop("warnings", None)
    kept["result"]["answer"].pop("not checked", None)
    for s in kept["result"]["steps"]:
        s.pop("formula", None)
    return kept


def turns(tool: str, inputs: dict, values, change) -> dict:
    """The same job at each stop of the "Break it" step."""
    out = {}
    for value in values:
        trial = copy.deepcopy(inputs)
        change(trial, value)
        out[str(value)] = slim(run(tool, trial))
    return out


def setter(*path):
    def change(inputs, value):
        for key in path[:-1]:
            inputs = inputs[key]
        inputs[path[-1]] = value
    return change


def plain(value, digits=1) -> str:
    """12345.0 as "12,345", 32.45 as "32.5"."""
    text = f"{Decimal(str(value)).quantize(Decimal(1).scaleb(-digits), ROUND_HALF_UP):,f}"
    return text.rstrip("0").rstrip(".") if "." in text else text


FLC = TABLES["motor_flc_3ph"]
LRC = TABLES["motor_lrc_3ph"]


def table_amps(table: dict, hp: str) -> str:
    return str(table["values"][hp][table["columns"].index("208V")])


# ---------- the panel the fan hangs on ----------

def addition(was: list[str], new: str, now_va: str) -> dict:
    return run("commercial-addition", {
        "scenario_id": "path-panel-dp-1", "addition_is_three_wire_no_neutral_confirmed": True,
        "connection_source_ref": "Practice job: three-phase 208 V motors, no neutral",
        "alternatives": [{"label": "Motor group from Table 430.250, 208 V column", "source_ref": "Practice job, not a real building", "boundaries": [{
            "label": "Panel DP-1, 208 V", "voltage_ll_v": "208", "source_ref": "Practice job: the panel's load from the load calculation",
            "baseline_demand_va": now_va, "baseline_demand_includes_existing_group_and_other_loads_unchanged_confirmed": True,
            "delta_method": "ordinary_motor_group",
            "motor_group": {"existing_rating_current_a": [table_amps(FLC, hp) for hp in was], "added_rating_current_a": [table_amps(FLC, new)],
                            "source_ref": "Table 430.250, 208 V column", "ordinary_43024_same_voltage_balanced_group_confirmed": True,
                            "complete_group_currents_and_4306_or_430122d_basis_confirmed": True,
                            "bypass_factory_combination_special_duty_or_demand_exception_present": False}}]}]})


def transformer(load_kva: str) -> dict:
    """A size for a load given in kVA; the job kept gives that load in amps, the way a print does."""
    ask = first("transformer-capacity")
    ask["load"].update(basis="apparent_power_kva", value=load_kva)
    current = run("transformer-capacity", ask)["result"]["answer"]["load"]["current_a"]
    ask["load"].update(basis="current_a", value=plain(current).replace(",", ""))
    return run("transformer-capacity", ask)


def rated_amps(kva: str) -> str:
    ask = first("transformer-capacity")
    del ask["candidates"], ask["reserve_fraction"]
    ask.update(mode="check_nameplate", rated_kva=kva)
    return plain(run("transformer-capacity", ask)["result"]["answer"]["rated_secondary_current_a"])


def starting(lra, rated: str, z: str, limit: str) -> dict:
    return run("motor-start", {"scenario_id": "path-motor-start", "locked_rotor_current_a": str(lra), "transformer_secondary_rated_current_a": rated,
                               "transformer_impedance_percent": z, "locked_rotor_source_ref": "Table 430.251(B), 208 V column, design B",
                               "transformer_source_ref": "Practice job: the transformer's nameplate", "limit_percent": limit,
                               "limit_source_ref": "Practice job's own number, not a code limit"})


def short(kva: float, z: float, motors: list[float], rating=10000) -> dict:
    # The main grows with the transformer, and the feeder stays 25 feet of 4/0.
    main = {75: 225, 112.5: 350, 150: 450, 225: 700, 300: 1000}[kva]
    return run("fault-current", {"phase": 3, "three_phase_source": "single_grounded_wye", "transformer_kva": kva, "secondary_volts": 208,
                                 "percent_impedance": z, "main_amps": main, "terminals_name": "Transformer T1", "motors_hp": motors,
                                 "segments": [{"name": "Panel DP-1", "length_ft": 25, "material": "copper", "size": "4/0", "conduit": "EMT", "sets": 1,
                                               "interrupting_rating": rating, "device_type": "molded case"}]})


def panel_facts(name: str, was: list[str], new: str, now_va: str, z: str, limit: str) -> tuple[dict, dict]:
    add = addition(was, new, now_va)
    found = add["result"]["answer"]["alternatives"][0]["boundaries"][0]
    group = found["motor_group"]
    after_kva = f"{float(found['demand_after_or_sensitivity_va']) / 1000:.2f}"
    size = transformer(after_kva)
    kva = size["result"]["answer"]["candidate_kva"]
    rated = rated_amps(kva)
    dip = starting(table_amps(LRC, new), rated, z, limit)
    own = table_amps(FLC, new)
    return {"name": name, "was": was, "wasAmps": [table_amps(FLC, hp) for hp in was], "new": new, "own": own, "now": plain(float(now_va) / 1000),
            "before": plain(group["before_required_a"], 2), "after": plain(group["after_required_a"], 2), "added": plain(group["delta_required_a"], 2),
            "branch": amps(step(motor(float(new), 208, float(own) * 0.9), "Branch wire must carry")["result"]),
            "takesOver": float(group["after_largest_motor_a"]) > float(group["before_largest_motor_a"]),
            "kva": plain(after_kva), "load": size["inputs"]["load"]["value"], "size": kva, "rated": rated, "lra": table_amps(LRC, new), "z": z, "limit": limit,
            "dip": plain(dip["result"]["answer"]["motor_current_falling_drop_percent"], 2), "quick": plain(dip["result"]["answer"]["estimated_drop_percent"], 2), "dipState": dip["result"]["answer"]["limit_state"]}, {"add": add, "size": size, "dip": dip}


def build_panel() -> dict:
    facts, jobs = panel_facts("DP-1", ["7.5", "5"], "10", "48000", "5.5", "5")
    shorts = {str(k): short(k, 5.5, [10, 7.5, 5]) for k in (75, 112.5, 150, 225, 300)}
    duty = re.search(r"([\d,]+) A line-to-ground duty", shorts[facts["size"]]["result"]["checks"][0]["name"]).group(1)
    motors = {}
    for hp in ("3", "5", "7.5", "10", "15", "20"):
        motors[hp] = addition(["7.5", "5"], hp, "48000")
    return {
        "facts": {**facts, "short": duty, "rating": "10,000"},
        "add": jobs["add"], "adds": {hp: slim(job) for hp, job in motors.items()},
        "size": jobs["size"], "sizes": turns("transformer-capacity", jobs["size"]["inputs"], ["100", "120", "130", facts["load"], "200", "210", "300"], setter("load", "value")),
        "dip": jobs["dip"], "dips": {str(n): slim(starting(int(facts["lra"]) * n, facts["rated"], "5.5", "5")) for n in (1, 2, 3)},
        "short": shorts[facts["size"]], "shorts": {k: slim(job) for k, job in shorts.items()},
        "rated": {k: rated_amps(k) for k in ("30", "45", "75", "112.5", "150")},
        "motors": {hp: [table_amps(FLC, hp), table_amps(LRC, hp)] for hp in ("3", "5", "7.5", "10", "15", "20")},
        "solo": [panel_facts("DP-2", ["10", "5"], "15", "60000", "4.5", "5")[0], panel_facts("DP-3", ["20", "7.5"], "10", "75000", "5", "5")[0],
                 panel_facts("DP-4", ["7.5", "3"], "20", "18000", "5.5", "5")[0]],
    }


# ---------- a small shop's service ----------

SHOP_KW = [7.4, 7.2, 7.1, 7.9, 8.8, 10.1, 11, 10.8, 9.6, 8.1, 7.3, 7.6]


def meter(new_amps: float, months=SHOP_KW, rating=125, clamps=(34, 32, 30), continuous="yes", pf=0.92) -> dict:
    return run("load-study", {"data_source": "utility", "monthly_demands": list(months), "demand_interval_minutes": 15, "units": "kW", "power_factor": pf,
                              "phase": 3, "volts": 208, "service_or_feeder": "service", "rating_amps": rating, "phase_amps": list(clamps),
                              "onsite_generation_or_peak_shaving": "no", "new_load_amps": new_amps, "new_load_continuous": continuous})


def heater(bank_va: str, **service) -> dict:
    ask = first("commercial-service-study")
    for load in ask["loads"]:
        if "EH-1" in load["source"]:
            load["apparent_va"] = bank_va
    return run("commercial-service-study", {**ask, **service})


def heater_amps(kva: str) -> str:
    ask = first("transformer-capacity")
    ask["load"].update(basis="apparent_power_kva", value=kva)
    return plain(run("transformer-capacity", ask)["result"]["answer"]["load"]["current_a"], 0)


def meter_facts(name: str, say: str, new_amps, continuous="yes", **kw) -> dict:
    job = meter(new_amps, continuous=continuous, **kw)
    total = amps(step(job, "Total")["result"])
    peak = amps(step(job, "Highest phase")["result"])
    other = amps(step(meter(new_amps, continuous="no" if continuous == "yes" else "yes", **kw), "Total")["result"])
    straight = plain(float(peak) + float(new_amps), 0)
    return {"name": name, "say": say, "peak": peak, "add": str(new_amps), "continuous": continuous == "yes", "rating": str(job["inputs"]["rating_amps"]),
            "total": plain(total, 0), "other": plain(other, 0), "straight": straight, "math": step(job, "Total")["substitution"],
            "fits": job["result"]["checks"][0]["state"] == "pass", "over": step(job, "Against the limit")["result"]}


def build_service() -> dict:
    asbid, addendum = heater_amps("18"), heater_amps("30")
    bigger = {"service_device_a": "200", "service_equipment_limit_a": "200", "phase_conductor_size": "4/0"}
    now, new = heater("10000"), heater("10000", **bigger)
    job = meter(float(asbid))
    phases = lambda j: plain(max(float(v) for v in j["result"]["answer"]["phase_pre_adjustment_with_angles_a"].values()), 0)
    return {
        "facts": {**meter_facts("Corner shop", "", int(asbid)), "asbid": asbid, "addendum": addendum, "needs": phases(now), "main": now["inputs"]["service_device_a"],
                  "newMain": new["inputs"]["service_device_a"], "newWire": new["inputs"]["phase_conductor_size"], "kw": plain(max(SHOP_KW)),
                  "left": plain(125 - Decimal(amps(step(job, "Total")["result"])), 0)},
        "meter": job, "meters": {str(a): slim(meter(a)) for a in (10, 25, 50, 60, 70, 85)},
        "heat": now, "heats": turns("commercial-service-study", first("commercial-service-study"), ["4000", "6000", "7000", "8000", "10000", "12000"],
                                    lambda i, v: [load.update(apparent_va=v) for load in i["loads"] if "EH-1" in load["source"]]),
        "bigger": new,
        "solo": [meter_facts("Bakery", "a new oven that runs all morning", 60, rating=200, months=[30, 31, 30, 32, 33, 35, 36, 36, 34, 33, 31, 30], clamps=(112, 108, 105)),
                 meter_facts("Print shop", "a press that runs all day", 48, rating=150, months=[21, 20, 21, 22, 22, 23, 24, 24, 23, 22, 21, 21], clamps=(74, 72, 70)),
                 meter_facts("Car wash", "a vacuum that runs an hour at a time", 30, "no", rating=150, months=[24, 23, 25, 26, 27, 28, 29, 29, 27, 26, 24, 24], clamps=(90, 87, 85))],
    }


# ---------- car chargers in a garage ----------

WANTED, SHARED_AT = 20, 140


def charger(plate: float) -> dict:
    ask = first("ev-branch-circuit")
    ask["charger"]["nameplate_input_amps"] = plate
    return run("ev-branch-circuit", ask)


def garage(count: int, plate=48) -> dict:
    ask = first("ev-service-capacity")
    ask["chargers_wanted"] = count
    ask["charger"]["nameplate_input_amps"] = plate
    job = run("ev-service-capacity", ask)
    for long in ("readings", "timestamps"):   # a month of meter readings: the calculator needs them, the page does not
        job["inputs"]["existing"].pop(long)
    return job


def shared_feeder(count: int, plate: float, limit: float) -> dict:
    return run("ev-fleet-demand", {
        "phase": 3, "volts": 480, "charger_groups": [{"name": "Level 2, garage", "count": count, "kind": "level 2", "phase": 1, "volts": 208, "nameplate_input_amps": plate}],
        "other_load_amps": 0, "other_load_continuous": "no", "management": {"setpoint_amps": limit}, "material": "cu", "terminals_75c": "yes",
        "energy_needed_kwh": 600, "charging_window_hours": 8})


def device(job: dict, side: str) -> str:
    return re.match(r"([\d,]+) A device", job["result"]["answer"][f"feeder, {side}"]).group(1)


def charger_facts(name: str, plate: int, count: int, limit: int) -> dict:
    one, feed = charger(plate)["result"], shared_feeder(count, plate, limit)
    return {"name": name, "plate": str(plate), "count": count, "limit": str(limit), "counted": plain(step({"result": one}, "Continuous load")["result"].split(" A")[0]),
            "breaker": amps(one["answer"]["breaker"]), "wire": re.match(r"#(\S+)", one["answer"]["wire"]).group(1),
            "feeder": device(feed, "managed"), "unshared": device(feed, "no management"),
            "least": amps(step(feed, "Feeder, managed: least")["result"]), "leastMath": step(feed, "Feeder, managed: least")["substitution"]}


def carries(sizes: list[str]) -> dict:
    return {size: amps(step(heat(size, 1, 3, 30), "Terminal limit")["result"]) for size in sizes}


def build_chargers() -> dict:
    lot, feed = garage(WANTED), shared_feeder(WANTED, 48, SHARED_AT)
    most = re.search(r"([\d.]+) A at most", lot["result"]["answer"]["energy management setpoint"]).group(1)
    if float(most) < SHARED_AT:
        raise SystemExit(f"The garage's limit has to be {most} A or less.")
    return {
        "facts": {**charger_facts("Garage", 48, WANTED, SHARED_AT), "alone": re.match(r"(\d+)", lot["result"]["answer"]["fit with no management"]).group(1), "most": most, "clamp": plain(step(lot, "Meter data: Highest phase")["result"].split()[0], 0),
                  "room": plain(amps(step(lot, "Room left for chargers")["result"]), 0), "counts": plain(amps(step(lot, "Meter data: Existing load")["result"]), 0),
                  "least16": plain(amps(step(lot, f"{WANTED} chargers managed")["result"]), 0), "straight": plain(amps(step(lot, f"Total with {WANTED}")["result"]), 0),
                  "kva": step(feed, "Transformer, managed: next")["result"].split()[0]},
        "one": charger(48), "ones": turns("ev-branch-circuit", first("ev-branch-circuit"), [16, 24, 32, 40, 48, 64, 80], setter("charger", "nameplate_input_amps")),
        "lot": lot, "lots": {str(n): slim(garage(n)) for n in (10, 12, 20, 30, 36, 40)},
        "feed": feed, "feeds": {str(a): slim(shared_feeder(WANTED, 48, a)) for a in (60, 80, 100, 120, 140)},
        "carries": carries(["12", "10", "8", "6", "4", "3"]),
        "solo": [charger_facts("Clinic", 32, 8, 60), charger_facts("Hotel", 40, 12, 100), charger_facts("Bus barn", 80, 6, 120)],
    }


# ---------- solar on a store roof ----------

ROOF = {"inverter_max_dc_volts": 1000, "mppt_min_volts": 450, "mppt_max_volts": 850, "module_max_system_volts": 1000, "mounted_on": "building"}


def string(count: int, **changes) -> dict:
    return run("pv-string-voltage", {**first("pv-string-voltage"), **ROOF, "modules_in_series": count, **changes})


def solar_wire(ccc: int, height: float, isc=10.4, size="10") -> dict:
    return run("pv-circuit", {**first("pv-circuit"), "ccc": ccc, "height_above_roof_in": height, "isc_amps": isc, "size": size})


def solar_board(inverters: int, main: int, bus=800, each=69.4) -> dict:
    return run("pv-interconnection", {**first("pv-interconnection"), "inverters": inverters, "main_ocpd_amps": main, "busbar_amps": bus, "inverter_output_amps": each})


def solar_facts(name: str, voc: float, coldest: int, isc: float, bus: int, main: int, inverters: int, each: float) -> dict:
    job = string(16, voc_volts=voc, vmp_volts=round(voc * 0.84, 1), coldest={"ambient_c": coldest})
    cold = re.search(r"\(\d+ x ([\d.]+) V", job["result"]["answer"]["highest string voltage"]).group(1)
    most = re.search(r"to (\d+) work", job["result"]["answer"]["modules per string"]).group(1)
    wire = solar_wire(4, 1, isc)
    board = solar_board(inverters, main, bus, each)
    said = board["result"]["answer"]["load side on this board"]
    mild = int(1000 / voc)   # the wrong answer: the count that forgets the cold
    return {"name": name, "voc": str(voc), "cold": cold, "coldC": coldest, "mildMost": str(mild), "counts": [str(int(most) - 2), most, str(mild)], "most": most, "limit": "1,000", "isc": str(isc), "fuse": amps(step(wire, "Smallest overcurrent device")["result"]),
            "fuseMath": amps(step(wire, "Wire at the terminals")["result"]), "bus": plain(bus), "main": plain(main), "inverters": inverters, "each": str(each),
            "counted": amps(step(board, "125 percent of the solar current")["result"]), "total": plain(re.search(r"= ([\d,.]+) A against", said).group(1).replace(",", ""), 0),
            "line": plain(re.search(r"against ([\d,.]+) A", said).group(1).replace(",", ""), 0), "fits": board["result"]["checks"][0]["state"] == "pass"}


def build_solar() -> dict:
    long, good = string(18), string(17)
    wire, board = solar_wire(4, 0.5), solar_board(4, 800)
    volts = lambda j: re.match(r"([\d.]+) V", j["result"]["answer"]["highest string voltage"]).group(1)
    return {
        "facts": {**solar_facts("Roof", 49.5, -23, 10.4, 800, 800, 4, 69.4), "wants": 18, "mild": plain(18 * 49.5), "fitsAt": plain(amps(solar_board(4, 600)["result"]["answer"]["load side on this board"].split("= ")[1]).replace(",", ""), 0), "tooMany": plain(volts(long)), "peak": plain(volts(good)), "smaller": "600"},
        "string": long, "stringFits": good, "strings": {str(n): slim(string(n)) for n in (12, 13, 14, 15, 16, 17, 18, 19)},
        "wire": wire, "wires": {str(n): slim(solar_wire(n, 0.5)) for n in (2, 4, 6, 8, 10, 12)}, "lifted": {str(n): slim(solar_wire(n, 1)) for n in (10, 12)},
        "board": board, "boardFits": solar_board(4, 600), "boards": {str(n): slim(solar_board(n, 800)) for n in (1, 2, 3, 4, 5)},
        "solo": [solar_facts("School", 41.2, -10, 13.9, 400, 400, 1, 48.1), solar_facts("Warehouse", 52.1, -18, 11.6, 1200, 1000, 3, 120.3),
                 solar_facts("Clinic", 38.4, -5, 9.2, 225, 225, 1, 41.6)],
    }


# ---------- a battery ----------

BATTERY_AMPS = "83.3"   # 30 kVA at 208 V: build_battery checks it
BATTERIES = {"27.8": 35, "41.6": 60, "55.5": 70, "83.3": 110}   # 10, 15, 20 and 30 kVA at 208 V, and each one's breaker


def bus_with(battery: str, main: int) -> dict:
    ask = first("ess-interconnection")
    ask["main_amps"] = main
    ask["sources"][1].update(output_amps=float(battery), breaker_amps=BATTERIES[battery])
    return run("ess-interconnection", ask)


def outage(hours: float, **changes) -> dict:
    return run("ess-backup", {**first("ess-backup"), "target_hours": hours, **changes})


def battery_facts(name: str, bus: int, main: int, solar: tuple, battery: tuple, kwh: float, kw: float) -> dict:
    ask = first("ess-interconnection")
    ask.update(busbar_amps=bus, main_amps=main)
    ask["sources"][0].update(output_amps=solar[0], count=1, breaker_amps=solar[1])
    ask["sources"][1].update(output_amps=battery[0], breaker_amps=battery[1])
    board = run("ess-interconnection", ask)
    run_time = outage(4, battery_kwh=kwh, loads=[{"name": "Everything on the backup panel", "running_kw": kw, "power_factor": 1, "hours_per_day": 24}])
    fits = next(c for c in board["result"]["checks"] if c["name"] == "Sources on the bus")
    counted = Decimal(amps(board["result"]["answer"]["counted against the bus"]))
    bare, one = Decimal(str(solar[0])) + Decimal(str(battery[0])), Decimal(str(solar[0])) * Decimal("1.25")   # wrong answers: no 25 percent, no battery
    total = step(board, "120 percent option")
    return {"name": name, "bus": plain(bus), "main": plain(main), "solar": str(solar[0]), "battery": str(battery[0]), "kwh": plain(kwh), "kw": plain(kw),
            "counted": plain(counted, 0), "counts": [plain(one, 0), plain(bare, 0), plain(counted, 0)], "sum": plain(bare), "total": plain(total["result"].split(" A")[0].replace(",", ""), 0),
            "line": plain(total["substitution"].split("= ")[-1].replace(",", "")), "fits": fits["state"] == "pass",
            "hours": step(run_time, "Runtime with every load running")["result"].split()[0], "hoursMath": step(run_time, "Runtime with every load running")["substitution"],
            "noLoss": plain(kwh / kw), "flat": plain(kwh / 30), "ac": step(run_time, "Energy delivered as AC")["result"].split()[0]}


def build_battery() -> dict:
    ask = first("transformer-capacity")
    ask["load"].update(basis="apparent_power_kva", value=plain(first("ess-backup")["inverter_kva"]))
    if plain(run("transformer-capacity", ask)["result"]["answer"]["load"]["current_a"]) != BATTERY_AMPS:
        raise SystemExit("The battery inverter's amps no longer match its kVA.")
    board, fits, night = bus_with(BATTERY_AMPS, 800), bus_with(BATTERY_AMPS, 700), outage(6)
    said = next(c for c in board["result"]["checks"] if c["name"] == "Sources on the bus")["detail"]
    total, line, over = re.search(r"([\d,.]+) A against ([\d,.]+) A, over by ([\d,.]+) A", said).groups()
    whole = lambda text: plain(text.replace(",", ""), 0)
    spell = lambda name: step(night, name)["result"].split()[0]
    return {
        "facts": {"total": whole(total), "line": whole(line), "over": whole(over), "counted": whole(amps(board["result"]["answer"]["counted against the bus"])),
                  "smaller": "700", "fitsAt": whole(step(fits, "120 percent option")["result"].split(" A")[0]), "kwh": "120", "kva": "30", "amps": BATTERY_AMPS,
                  "wants": "6", "hours": spell("Runtime at the hours given"), "flat": plain(120 / 30), "worst": spell("Runtime if the outage starts"), "kw": spell("Every load running at once")},
        "board": board, "boardFits": fits, "boards": {a: slim(bus_with(a, 800)) for a in BATTERIES},
        "night": night, "nights": {str(h): slim(outage(h)) for h in (4, 6, 8, 10, 12, 16)},
        "solo": [battery_facts("Office", 400, 400, (48.1, 70), (27.8, 35), 80, 12), battery_facts("Pharmacy", 225, 200, (24, 30), (27.8, 35), 60, 10),
                 battery_facts("Fire station", 600, 500, (96.2, 125), (83.3, 110), 200, 22)],
    }


JOBS = {"fan": build_fan, "panel": build_panel, "service": build_service, "chargers": build_chargers, "solar": build_solar, "battery": build_battery}


CARDS = {(ROOT / c["lesson"]).resolve(): c["number"] for c in json.loads((SITE / "cards.json").read_text(encoding="utf-8"))}


# ---------- lessons: the plain Markdown the lesson pages use, and nothing else ----------

def inline(text: str, folder: Path) -> str:
    text = html.escape(text, quote=False)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"(?<![\w*])\*([^*]+)\*(?!\w)", r"<i>\1</i>", text)

    def link(m):
        words, to = m.group(1), m.group(2)
        if not to.startswith(("http", "#")):
            path, _, at = to.partition("#")
            where = (folder / path).resolve()
            if where in CARDS:   # another card's lesson: stay on this site
                return f'<a href="#lesson-{CARDS[where].lower().replace(" ", "-")}">{words}</a>'
            to = REPO + where.relative_to(ROOT).as_posix() + (f"#{at}" if at else "")
        return f'<a href="{html.escape(to)}">{words}</a>'
    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link, text)


def lesson(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    title = re.search(r"^# (.+)$", text, re.MULTILINE).group(1)
    body = re.search(r"^## Learn it yourself\n(.*?)(?=^## )", text, re.MULTILINE | re.DOTALL).group(1)
    folder, lines, out, i = path.parent, body.split("\n"), [], 0
    say = lambda t: inline(t, folder)
    item = re.compile(r"^(\d+\.|[-*]) +(.*)$")
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
        elif line.startswith("#"):
            out.append(f"<h2>{say(line.lstrip('# '))}</h2>")
            i += 1
        elif line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            head, *rest = [r for r in rows if not all(re.fullmatch(r":?-+:?", c) for c in r)]
            out.append("<div class='p-table'><table><thead><tr>" + "".join(f"<th>{say(c)}</th>" for c in head) + "</tr></thead><tbody>"
                       + "".join("<tr>" + "".join(f"<td>{say(c)}</td>" for c in r) + "</tr>" for r in rest) + "</tbody></table></div>")
        elif line.startswith("```"):
            code = []
            i += 1
            while not lines[i].startswith("```"):
                code.append(lines[i])
                i += 1
            i += 1
            out.append("<pre>" + html.escape("\n".join(code)) + "</pre>")
        elif line.startswith(">"):
            quote = []
            while i < len(lines) and lines[i].startswith(">"):
                quote.append(lines[i].lstrip("> "))
                i += 1
            out.append(f"<blockquote>{say(' '.join(quote))}</blockquote>")
        elif line.startswith("<"):   # <details>, <summary> and their ends, as written
            out.append(line)
            i += 1
        elif item.match(line):
            kind = "ol" if line[0].isdigit() else "ul"
            items = []
            while i < len(lines) and (item.match(lines[i]) or lines[i].startswith("  ") or (not lines[i].strip() and i + 1 < len(lines)
                                      and (item.match(lines[i + 1]) or lines[i + 1].startswith("   ")))):
                found = item.match(lines[i])
                if found:
                    items.append([found.group(2)])
                elif lines[i].strip():
                    items[-1].append(lines[i].strip())
                i += 1
            out.append(f"<{kind}>" + "".join(f"<li>{say(' '.join(t))}</li>" for t in items) + f"</{kind}>")
        else:
            words = []
            while i < len(lines) and lines[i].strip() and not re.match(r"^(#|\||>|<|```)", lines[i]) and not (words and item.match(lines[i])):
                words.append(lines[i].strip())
                i += 1
            out.append(f"<p>{say(' '.join(words))}</p>")
    return {"title": title, "html": "\n".join(out)}


def files() -> dict[Path, str]:
    cards = json.loads((SITE / "cards.json").read_text(encoding="utf-8"))
    out = {OUT / f"{name}.json": json.dumps(build(), ensure_ascii=False, separators=(",", ":")) for name, build in JOBS.items()}
    out[OUT / "lessons.json"] = json.dumps({c["number"]: lesson(ROOT / c["lesson"]) for c in cards}, ensure_ascii=False, indent=0)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--check", action="store_true", help="change nothing; fail if a file no longer matches")
    check = parser.parse_args().check
    stale = []
    for path, text in files().items():
        if path.exists() and path.read_text(encoding="utf-8") == text:
            continue
        stale.append(path.name)
        if not check:
            path.write_text(text, encoding="utf-8")
    if check and stale:
        sys.exit(f"Out of date: {', '.join(stale)}. Run python ops/build_path.py")
    print(f"{'Checked' if check else 'Wrote'} {len(JOBS) + 1} files, {len(stale)} changed.")


if __name__ == "__main__":
    main()
