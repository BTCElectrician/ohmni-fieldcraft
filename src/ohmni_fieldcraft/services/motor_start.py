"""Source-traceable preliminary transformer motor-start voltage-dip estimate: the maker's quick figure and the
most a motor whose current falls with the voltage can give, both for the transformer alone."""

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
    limitations = ["Preliminary transformer-only estimates, not a complete motor-start or voltage study.",
                   "Locked-rotor current, rated current, impedance and any limit are supplied; their applicability is not verified.",
                   "No upstream or conductor impedance, other loads, motor torque, starter behavior or starting sequence is modeled.",
                   "No code, equipment, transformer or starting approval. Qualified technical review and host acceptance are pending."]
    record = {"method_id": "motor-start.transformer-dip.v2", "method_source": SOURCE,
              "method_source_version": "FAQ last modified 2025-12-15; checked 2026-11-08",
              "input_snapshot": snapshot, "input_sha256": digest,
              "second_figure": "Motor as a fixed impedance: dip = 1 - |Zm| / |Zt + Zm| <= d / (1 + d), equal only when the "
                               "motor and the transformer have the same X/R (triangle inequality); d is the quick figure.",
              "precision": "80-digit Decimal HALF_EVEN, results rounded to 12 decimal places HALF_UP; limit comparisons use the unrounded figures.",
              "limitations": limitations, "engineering_use_approved": False}
    lra, rated, z = request.locked_rotor_current_a, request.transformer_secondary_rated_current_a, request.transformer_impedance_percent
    state = values["limit_state"]
    broken = values["estimate_at_least_100_percent"]
    comparison = {
        None: "No limit supplied; comparison withheld.",
        "pass": "The quick figure is at or under the supplied limit, so both are. Passes: the transformer's share only.",
        "marginal": ("The quick figure is over the supplied limit; the figure with the motor's current falling is at or under it. "
                     "Marginal: a study with the real X/R and the rest of the system decides."),
        "fail": ("The quick figure has broken down, so this does not pass this estimate; a study with the real X/R can come out lower." if broken else
                 "Both figures are over the supplied limit: does not pass this estimate; a study with the real X/R can come out lower."),
    }[state]
    quick = (f"- Quick figure (the maker's) = locked-rotor current ÷ transformer rated secondary current × transformer impedance = "
             f"{lra} ÷ {rated} × {z}% = {values['estimated_drop_percent']}%." if not broken else
             f"- Quick figure (the maker's) = {lra} ÷ {rated} × {z}% reaches 100% or more, so it has broken down: "
             "this motor is far too big for this transformer. No percentage is given for it.")
    falling = (f"- With the motor's current falling as the voltage falls = locked-rotor current × impedance ÷ (rated current + "
               f"locked-rotor current × impedance) = {lra} × {z}% ÷ ({rated} + {lra} × {z}%) = "
               f"{values['motor_current_falling_drop_percent']}%. This is the most a motor that behaves as a fixed impedance "
               "gives on this transformer, whatever the X/R; a different X/R for the motor and the transformer makes the real "
               "figure lower still.")
    rows = ["# Transformer motor-start voltage estimate", "", "**Study estimate; confirm inputs. This does not approve a motor start.**", "",
            f"- Scenario: {literal(request.scenario_id)}.",
            f"- Supplied motor locked-rotor current: {request.locked_rotor_current_a} A; {source_reference(request.locked_rotor_source_ref)}.",
            f"- Transformer secondary rated current: {request.transformer_secondary_rated_current_a} A; impedance: {request.transformer_impedance_percent}%; {source_reference(request.transformer_source_ref)}.",
            (f"- Supplied limit: {request.limit_percent}%; {source_reference(request.limit_source_ref)}." if request.limit_percent is not None else "- Supplied limit: none."),
            "", "## Calculation", "",
            quick, falling,
            "- Not in either figure: the utility, the wire to the motor and other motors running.",
            f"- {comparison}", "", "## Method and limits", "", (f"- Method: {record['method_id']}; quick figure from the "
             f"[Schneider Electric FAQ]({SOURCE}), accessed 2026-11-08."),
            f"- {record['method_source_version']}.", f"- Second figure: {record['second_figure']}", f"- {record['precision']}",
            f"- Input SHA-256: {digest}."]
    if broken:
        rows.append("- The quick figure reaches 100% or more; do not treat either figure as a feasible terminal voltage. "
                    "Recheck inputs and use a detailed starting study.")
    rows += [f"- {limit}" for limit in limitations]
    return MotorStartOutput(values=values, record=record, markdown="\n".join(rows) + "\n")
