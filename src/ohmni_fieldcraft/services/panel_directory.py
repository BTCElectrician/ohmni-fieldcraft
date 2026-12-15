"""Keep the position totals, questions and exact transcriptions together."""

from ohmni_fieldcraft.calculations.panel_directory import calculate
from ohmni_fieldcraft.contracts.panel_directory import PanelDirectoryInput, PanelDirectoryOutput
from ohmni_fieldcraft.documents.electrical import literal


def panel_directory(request: PanelDirectoryInput) -> PanelDirectoryOutput:
    values = calculate(request)
    roster = request.roster
    lines = [
        "# Which panel entries need a second look before labeling rooms?",
        "",
        "**Hold for review.**" if values.reasons else "**No flags in the supplied positions.**",
        f"Roster · {literal(roster.scope_id)} · {literal(roster.issue_id)} · {len(roster.panel_ids)} panels",
        f"Readings · {literal(request.readings.scope_id)} · {literal(request.readings.issue_id)}",
        "",
        *(f"- {literal(reason)}" for reason in values.reasons),
        "",
        "Repeats can be legitimate. Check the room plan, ties and notes before changing a label.",
        "Only the supplied roster and positions were compared. Verify the readings on the prints.",
        "No load, destination or approval for work is inferred.",
    ]
    if values.by_position:
        lines += [
            "",
            "| Position | Named | Loaded blank | Spare | Unused | Continuation | Unreadable | Unknown | Omitted |",
            "|---|---|---|---|---|---|---|---|---|",
        ]
        for row in values.by_position:
            counts = [str(len(names)) for names in row.model_dump(exclude={"position"}).values()]
            lines.append(f"| {row.position} | {' | '.join(counts)} |")
    lines += [
        "",
        "## Sources and readings",
        "",
        "Expected panels · " + literal(", ".join(roster.panel_ids)),
        "Expected positions · " + ", ".join(map(str, roster.positions)),
        "",
    ]
    panels = {panel.panel_id: panel for panel in request.readings.panels}
    for name, src in request.citations():
        ref = literal(f"{src.document}, {src.sheet}, Rev {src.revision}, {src.locator}")
        lines.append(f"- **{literal(name)}** · {ref}")
        if name in panels and src == panels[name].source:
            entries = [
                f"{pos} {state} “{literal(text)}”" for pos, state, text in panels[name].cells
            ]
            lines.append("  " + " · ".join(entries))
    lines += ["", f"Study · {literal(request.scenario_id)} · panel-directory.v1"]
    return PanelDirectoryOutput(
        values=values,
        record={
            "method_id": "panel-directory.v1",
            "input_snapshot": request.model_dump(mode="json"),
            "engineering_use_approved": False,
        },
        markdown="\n".join(lines) + "\n",
    )
