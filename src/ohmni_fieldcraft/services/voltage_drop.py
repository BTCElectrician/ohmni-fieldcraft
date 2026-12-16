"""Traceable adapter for the shared voltage-drop arithmetic."""

import hashlib
import json

from ohmni_fieldcraft.calculations.voltage_drop import calculate
from ohmni_fieldcraft.contracts.voltage_drop import VoltageDropInput, VoltageDropOutput
from ohmni_fieldcraft.documents.electrical import literal, source_reference

SOURCE = "https://www.southwire.com/medias/sys_master/installation-manuals/installation-manuals/hc5/hcd/8887676076062/Power-Cable-Installation-Guide-Southwire.pdf#page=68"
SOURCE_VERSION = "Southwire Power Cable Manual, 4th edition, cover code 7500/1216"
SOURCE_LOCATION = "Chapter 6, pages 6-11 to 6-13, equations 6-26, 6-27, 6-30"


def voltage_drop(request: VoltageDropInput) -> VoltageDropOutput:
    values = calculate(request)
    snapshot = request.model_dump(mode="json")
    digest = hashlib.sha256(json.dumps(snapshot, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    limitations = [
        "Approximation for a concentrated load at the end of one uniform run, with negligible shunt capacitance and supplied lagging power factor.",
        "Assumes supplied AC resistance at operating temperature and reactance match conductor arrangement and frequency; no parallel-set calculation.",
        "No conductor ampacity, code compliance, upstream voltage drop, motor starting, unbalance, harmonics or equipment suitability determination.",
        "Technical review and native-host acceptance are pending; engineering use is not approved.",
    ]
    record = {"method_id": "voltage-drop.ac-impedance.v1", "method_source": SOURCE,
              "method_source_location": SOURCE_LOCATION,
              "method_source_version": SOURCE_VERSION,
              "input_snapshot": snapshot, "input_sha256": digest,
              "precision": "80-digit Decimal; results rounded to 12 decimal places HALF_UP; limit comparison uses unrounded values.",
              "limitations": limitations, "engineering_use_approved": False}
    lines = ["# Voltage drop estimate", "", "**Study sheet; technical review is pending. Confirm the inputs.**", "",
             "## Estimate", "",
              f"- Approximate drop: **{values.drop_v} V**, **{values.drop_percent_of_source}% of source voltage**.",
              (f"- Estimated load voltage: {values.estimated_load_voltage_v} V." if values.estimated_load_voltage_v is not None
               else "- Estimated load voltage withheld: calculated drop is at least the source voltage; recheck assumptions and use a more detailed analysis."),
              ("- No voltage-drop limit was supplied." if values.exceeds_supplied_limit is None else
               "- The supplied limit is exceeded." if values.exceeds_supplied_limit else "- The supplied limit is not exceeded."),
              "", "## Confirmed inputs", ""]
    labels = {"system": "Circuit", "source_voltage_v": "Source voltage (V)", "current_a": "Load current (A)",
              "one_way_length_ft": "One-way route length (ft)", "resistance_ohm_per_1000ft": "AC resistance at operating temperature (ohms/1000 ft)",
              "reactance_ohm_per_1000ft": "Reactance (ohms/1000 ft)", "power_factor_lagging": "Lagging power factor",
              "limit_percent": "Supplied limit (% of source voltage)", "scenario_id": "Scenario"}
    for key, label in labels.items():
        lines.append(f"- {label}: {literal(str(snapshot[key])) if snapshot[key] is not None else 'not supplied' }")
    lines += [f"- Impedance source: {source_reference(request.impedance_source_ref)}"]
    if request.limit_source_ref is not None:
        lines += [f"- Limit source: {source_reference(request.limit_source_ref)}"]
    lines += [f"- Input source: {source_reference(source)}" for source in request.source_refs]
    lines += ["", "## Calculation", "",
              "- Effective impedance = resistance × power factor + reactance × √(1 − power factor²).",
              f"- Effective impedance: {values.effective_impedance_ohm_per_1000ft} ohms/1000 ft.",
              "- Approximate drop = phase factor × current × effective impedance × one-way feet / 1000; phase factor is 2 for single-phase, √3 for balanced three-phase.",
              "", "## Method and limitations", "",
              f"- Method: {record['method_id']}; {record['method_source_location']}; [Southwire Power Cable Manual]({SOURCE}).",
              f"- {record['method_source_version']}.", f"- {record['precision']}", f"- Input SHA-256: {digest}"]
    lines += [f"- {item}" for item in limitations]
    return VoltageDropOutput(values=values, record=record, markdown="\n".join(lines) + "\n")
