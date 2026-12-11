"""Readable, source-traceable arithmetic for supplied load entries."""

import hashlib
import json

from ohmni_fieldcraft.calculations.load_schedule import calculate
from ohmni_fieldcraft.contracts.load_schedule import LoadScheduleInput, LoadScheduleOutput
from ohmni_fieldcraft.documents.electrical import literal, source_reference


def load_schedule(request: LoadScheduleInput) -> LoadScheduleOutput:
    values = calculate(request)
    snapshot = request.model_dump(mode="json")
    digest = hashlib.sha256(json.dumps(snapshot, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    limitations = ["Supplied apparent VA and demand factors are not authenticated or derived from an adopted code.",
                   "Sum of apparent VA is arithmetic, not a phasor aggregation or proven coincident maximum demand.",
                   "The supplied factors have already been applied. The total is not automatically a suitable unfactored branch/feeder input; establish load classification and avoid applying a continuous multiplier twice.",
                   "No phase assignment, neutral, motor, continuous-load, feeder, service, equipment or code determination.",
                   "Technical review and native-host acceptance are pending; engineering use is not approved."]
    record = {"method_id": "load-schedule.supplied-demand.v2", "input_snapshot": snapshot,
              "input_sha256": digest, "precision": "100-digit Decimal arithmetic; exact for supported inputs, no rounding.",
              "demand_factors_already_applied": True, "ready_as_unfactored_ampacity_input": False,
              "limitations": limitations, "engineering_use_approved": False}
    rows = ["# Supplied load schedule", "", "**Study sheet. Confirm all values and factors; this is not a service or feeder design.**", "",
            f"- Scenario: {literal(request.scenario_id)}", "", "## Entries", ""]
    for entry, result in zip(request.entries, values["entries"], strict=True):
        rows += [f"- {literal(entry.label)}: {entry.connected_va} VA × {entry.demand_factor} = {result['demand_va']} VA.",
                 f"  Load source: {source_reference(entry.source_ref)}; factor source: {source_reference(entry.demand_source_ref)}; continuous treatment in supplied load: {literal(entry.continuous_treatment)}."]
    rows += ["", "## Totals", "", f"- Sum of connected apparent power: {values['sum_connected_va']} VA.",
             f"- Sum after supplied factors: {values['sum_supplied_demand_va']} VA.", "", "## Method and limits", "",
             f"- Method: {record['method_id']}; input SHA-256: {digest}.", f"- {record['precision']}"]
    rows += [f"- {limit}" for limit in limitations]
    return LoadScheduleOutput(values=values, record=record, markdown="\n".join(rows) + "\n")
