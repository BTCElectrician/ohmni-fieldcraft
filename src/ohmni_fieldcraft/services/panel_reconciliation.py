"""Keep the source rows and each panel's arithmetic together on one review sheet."""

import hashlib
import json

from ohmni_fieldcraft.calculations.panel_reconciliation import calculate
from ohmni_fieldcraft.contracts.panel_reconciliation import (
    PanelReconciliationInput,
    PanelReconciliationOutput,
)
from ohmni_fieldcraft.documents.electrical import literal, source_reference


def _signed(gap: str) -> str:
    return gap if gap == "0" or gap.startswith("-") else "+" + gap


def panel_reconciliation(request: PanelReconciliationInput) -> PanelReconciliationOutput:
    values = calculate(request)
    snapshot = request.model_dump(mode="json")
    serialized = json.dumps(snapshot, sort_keys=True, separators=(",", ":"))
    record = {
        "method_id": "panel-reconciliation.printed-va.v1",
        "input_snapshot": snapshot,
        "input_sha256": hashlib.sha256(serialized.encode()).hexdigest(),
        "precision": "Exact decimal arithmetic on the supplied VA, without rounding.",
        "limitations": [
            ("This checks only the transcribed rows. It cannot verify the drawing, revision, "
             "transcription or completeness of the schedule."),
            "Demand VA is read separately. No demand factors, capacity or code checks were applied.",
            "A gap alone does not establish a missing load. This sheet gives no approval for work.",
        ],
        "engineering_use_approved": False,
    }
    lines = ["# Do the panel totals agree with the category rows?", ""]
    if values.source_conflicts:
        lines.append(
            "**Recheck the differences below.** Read the cited rows and totals again on the "
            "same revision. Check units, subtotals, rounding and any adjustments in the notes.",
        )
    else:
        lines += ["**Both columns agree for the rows supplied on each panel.**"]
    lines += [
        "",
        ("Gap = printed total minus the sum of supplied categories. A positive gap means "
         "the printed total is higher."),
        "",
    ]
    if values.repeated_gaps:
        lines += ["## Differences that repeat", ""]
        for gap in values.repeated_gaps:
            names = ", ".join(literal(name) for name in gap.panel_ids)
            lines.append(f"- {gap.column.capitalize()} **{_signed(gap.gap_va)} VA** on {names}.")
        lines += [
            "",
            ("Check whether one panel feeds another. Keep these differences separate. "
             "Do not add them together or assume they share a cause."),
            "",
        ]
    for panel, result in zip(request.panels, values.panels, strict=True):
        lines += [
            f"## Panel {literal(panel.panel_id)}", "",
            "| Column | Category sum (VA) | Printed total (VA) | Gap (VA) |",
            "| --- | ---: | ---: | ---: |",
        ]
        for column, reading in (("Connected", result.connected), ("Demand", result.demand)):
            gap = "0 (agrees)" if reading.matches else f"**{_signed(reading.gap_va)}**"
            lines.append(
                f"| {column} | {reading.category_sum_va} | {reading.printed_total_va} | {gap} |"
            )
        lines.append("")
        for row in panel.categories:
            lines.append(
                f"- {literal(row.category_id)} — {row.connected_va} VA connected, "
                f"{row.demand_va} VA demand. {source_reference(row.source_ref)}"
            )
        lines += [f"- Printed total — {source_reference(panel.printed_total.source_ref)}", ""]
    lines += ["## Scope and method", "", *(f"- {item}" for item in record["limitations"]), "",
              f"Study {literal(request.scenario_id)} · {record['method_id']}. {record['precision']}",
              f"Input SHA-256 `{record['input_sha256']}`.", ""]
    return PanelReconciliationOutput(values=values, record=record, markdown="\n".join(lines))
