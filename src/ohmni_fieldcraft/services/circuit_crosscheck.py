"""Show both cited assignments without picking a governing circuit."""

import hashlib
import json

from ohmni_fieldcraft.calculations.circuit_crosscheck import calculate
from ohmni_fieldcraft.contracts.circuit_crosscheck import (
    CircuitCrosscheckInput,
    CircuitCrosscheckOutput,
)
from ohmni_fieldcraft.documents.electrical import literal


def circuit_crosscheck(request: CircuitCrosscheckInput) -> CircuitCrosscheckOutput:
    values = calculate(request)
    snapshot = request.model_dump(mode="json")
    serialized = json.dumps(snapshot, sort_keys=True, separators=(",", ":"))
    record = {
        "method_id": "circuit-crosscheck.v1",
        "input_snapshot": snapshot,
        "input_sha256": hashlib.sha256(serialized.encode()).hexdigest(),
        "engineering_use_approved": False,
        "limitations": [
            "Only the supplied dedicated equipment entries were checked. Verify both drawings.",
            "A one-sided entry does not prove a job omission. Never infer assignments from blanks or spares.",
            "Matching transcriptions can both be wrong. No circuit selection or approval for work.",
        ],
    }
    lines = ["# Do the plan and panel schedule agree on each equipment circuit?", ""]
    if values.reasons:
        lines.append("**Comparison withheld.**")
    elif values.source_conflicts:
        lines.append("**Recheck these entries before relying on either assignment.**")
    else:
        lines.append("**The supplied tags, panels and position sets agree.**")
    lines.extend(f"- {literal(item)}" for item in values.reasons + values.source_conflicts)
    for name, readings in (("Plan", request.plan), ("Schedule", request.schedule)):
        lines += [
            "",
            f"## {name} · {readings.scope} · {literal(readings.area_id)} · {literal(readings.issue_id)}",
            "",
        ]
        for row in readings.entries:
            src = row.source
            reference = f"{src.document}, {src.sheet}, Rev {src.revision}, {src.locator}"
            positions = ", ".join(map(str, row.positions))
            lines.append(
                f"- **{literal(row.tag)}** · {literal(row.panel_id)} · {positions} · {literal(reference)}"
            )
    lines += [
        "",
        *record["limitations"],
        "",
        f"Study {literal(request.scenario_id)} · {record['method_id']}",
        f"Input SHA-256 `{record['input_sha256']}`.",
        "",
    ]
    return CircuitCrosscheckOutput(values=values, record=record, markdown="\n".join(lines))
