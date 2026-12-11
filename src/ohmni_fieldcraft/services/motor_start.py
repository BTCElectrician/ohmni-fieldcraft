"""Source-traceable preliminary transformer motor-start voltage-dip estimate."""

import hashlib
import json

from ohmni_fieldcraft.calculations.motor_start import calculate
from ohmni_fieldcraft.contracts.motor_start import MotorStartInput, MotorStartOutput
from ohmni_fieldcraft.documents.electrical import literal, source_reference

SOURCE = "https://www.se.com/ca/en/faqs/FA102209/"


def motor_start(request: MotorStartInput) -> MotorStartOutput:
    if (request.limit_percent is None) != (request.limit_source_ref is None):
        raise ValueError("a supplied voltage-drop limit requires both a value and source")
    values = calculate(request)
    snapshot = request.model_dump(mode="json")
    digest = hashlib.sha256(json.dumps(snapshot, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    limitations = ["Preliminary transformer-only estimate, not a complete motor-start or voltage study.",
                   "Locked-rotor current, rated current, impedance and any limit are supplied; their applicability is not verified.",
                   "No upstream or conductor impedance, other loads, motor torque, starter behavior or starting sequence is modeled.",
                   "No code, equipment, transformer or starting approval. Qualified technical review and host acceptance are pending."]
    record = {"method_id": "motor-start.transformer-dip.v1", "method_source": SOURCE,
              "method_source_version": "FAQ last modified 2025-12-15; checked 2026-11-08",
              "input_snapshot": snapshot, "input_sha256": digest,
              "precision": "80-digit Decimal HALF_EVEN, result rounded to 12 decimal places HALF_UP; limit comparisons use unrounded estimate.",
              "limitations": limitations, "engineering_use_approved": False}
    comparison = ("No limit supplied; comparison withheld." if values["exceeds_supplied_limit"] is None else
                  "Estimated dip exceeds the supplied limit." if values["exceeds_supplied_limit"] else
                  "Estimated dip is at or below the supplied limit.")
    rows = ["# Transformer motor-start voltage estimate", "", "**Study estimate; confirm inputs. This does not approve a motor start.**", "",
            f"- Scenario: {literal(request.scenario_id)}.",
            f"- Supplied motor locked-rotor current: {request.locked_rotor_current_a} A; {source_reference(request.locked_rotor_source_ref)}.",
            f"- Transformer secondary rated current: {request.transformer_secondary_rated_current_a} A; impedance: {request.transformer_impedance_percent}%; {source_reference(request.transformer_source_ref)}.",
            (f"- Supplied limit: {request.limit_percent}%; {source_reference(request.limit_source_ref)}." if request.limit_percent is not None else "- Supplied limit: none."),
            "", "## Calculation", "",
            f"- Estimated dip = locked-rotor current ÷ transformer rated secondary current × transformer impedance = {request.locked_rotor_current_a} ÷ {request.transformer_secondary_rated_current_a} × {request.transformer_impedance_percent}% = {values['estimated_drop_percent']}%.",
            f"- {comparison}", "", "## Method and limits", "", f"- Method: {record['method_id']}; [Schneider Electric FAQ]({SOURCE}), accessed 2026-11-08.",
            f"- {record['method_source_version']}.", f"- {record['precision']}", f"- Input SHA-256: {digest}."]
    if values["estimate_at_least_100_percent"]:
        rows.append("- The estimate is at least 100%; do not treat it as a feasible terminal voltage. Recheck inputs and use a detailed starting study.")
    rows += [f"- {limit}" for limit in limitations]
    return MotorStartOutput(values=values, record=record, markdown="\n".join(rows) + "\n")
