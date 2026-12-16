"""Compare supplied ampacity constraints and shared voltage-drop estimates."""

import hashlib
import json

from ohmni_fieldcraft.calculations.conductor_options import calculate
from ohmni_fieldcraft.contracts.conductor_options import (
    ConductorOptionsInput,
    ConductorOptionsOutput,
    circuit_differences,
)
from ohmni_fieldcraft.documents.electrical import literal, source_reference
from ohmni_fieldcraft.services.voltage_drop import SOURCE, SOURCE_LOCATION, SOURCE_VERSION


def conductor_options(request: ConductorOptionsInput) -> ConductorOptionsOutput:
    values = calculate(request)
    snapshot = request.model_dump(mode="json")
    digest = hashlib.sha256(json.dumps(snapshot, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    limits = ["Ampacity figures and their applicability are supplied; no NEC edition, adjustment, correction, termination or protection rules are derived or verified.",
              "Voltage drop is an approximation under the restrictions in the voltage-drop method; upstream drop and other conductor requirements are not checked.",
              "Passing supplied comparisons is not a conductor selection, code compliance or installation approval. Qualified technical review is pending."]
    record = {"method_id": "conductor-options.supplied-constraints.v2", "input_snapshot": snapshot,
              "input_sha256": digest, "voltage_drop_method": "voltage-drop.ac-impedance.v1",
              "voltage_drop_source": SOURCE, "voltage_drop_source_version": SOURCE_VERSION,
              "voltage_drop_source_location": SOURCE_LOCATION,
              "limitations": limits, "engineering_use_approved": False}
    differences = circuit_differences(request.options)
    lines = ["# Conductor option comparison", "", "**Study comparison; no conductor is selected. Confirm inputs and independent requirements.**",
             "", f"- Scenario: {literal(request.scenario_id)}",
             f"- Supplied required ampacity: {request.required_ampacity_a} A; source: {source_reference(request.required_ampacity_source_ref)}.", ""]
    if differences:
        lines += ["**Confirmed comparison across distinct circuit scenarios.**",
                  "- Changed assumptions: " + ", ".join(literal(field.replace("_", " ")) for field in differences) + ".",
                  "- Compare the individual values listed for each option; they do not represent the same circuit conditions.", ""]
    for option, value in zip(request.options, values, strict=True):
        d = option.voltage_drop
        result = value["voltage_drop"]
        lines += [f"## {literal(option.label)}", "",
                  f"- Supplied allowable ampacity: {option.allowable_ampacity_a} A; source: {source_reference(option.ampacity_source_ref)}.",
                  ("- Ampacity is below the supplied requirement." if value["ampacity_below_supplied_requirement"] else "- Ampacity is at or above the supplied requirement."),
                  f"- Effective impedance: {result['effective_impedance_ohm_per_1000ft']} ohms/1000 ft.",
                  f"- Drop: {result['drop_v']} V ({result['drop_percent_of_source']}% of source voltage).",
                  (f"- Estimated load voltage: {result['estimated_load_voltage_v']} V." if result["estimated_load_voltage_v"] is not None else
                   "- Load voltage withheld because estimated drop is at least the source voltage."),
                  ("- No drop limit supplied." if result["exceeds_supplied_limit"] is None else
                   "- Drop exceeds the supplied limit." if result["exceeds_supplied_limit"] else "- Drop is at or below the supplied limit."),
                  f"- Circuit: {literal(d.system)}; {d.source_voltage_v} V; {d.current_a} A; {d.one_way_length_ft} ft one-way; lagging power factor {d.power_factor_lagging}.",
                  f"- Resistance: {d.resistance_ohm_per_1000ft}; reactance: {d.reactance_ohm_per_1000ft} ohms/1000 ft; source: {source_reference(d.impedance_source_ref)}.",
                  f"- Supplied drop limit: {d.limit_percent if d.limit_percent is not None else 'not supplied'}% of source voltage." if d.limit_percent is not None else "- Supplied drop limit: not supplied.",
                  f"- Voltage scenario: {literal(d.scenario_id)}."]
        lines += [f"- Voltage input source: {source_reference(source)}" for source in d.source_refs]
        if d.limit_source_ref is not None:
            lines.append(f"- Voltage limit source: {source_reference(d.limit_source_ref)}")
        lines.append("")
    lines += ["## Method and limits", "", f"- Method: {record['method_id']}; input SHA-256: {digest}.",
              f"- Voltage drop uses {record['voltage_drop_method']}; [Southwire Power Cable Manual]({SOURCE}), {SOURCE_LOCATION}.",
              f"- {record['voltage_drop_source_version']}.",
              "- Effective impedance = resistance × power factor + reactance × √(1 − power factor²); approximate drop = phase factor × current × effective impedance × one-way feet / 1000, with factor 2 for single-phase and √3 for balanced three-phase.",
              "- Voltage calculations use 80-digit Decimal; returned values round to 12 decimal places HALF_UP; comparisons use unrounded numbers."]
    lines += [f"- {limit}" for limit in limits]
    return ConductorOptionsOutput(values=values, record=record, markdown="\n".join(lines) + "\n")
