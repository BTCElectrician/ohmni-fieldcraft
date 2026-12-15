"""Compare every expected panel and position, independently of transcription order."""

from collections import defaultdict

from ohmni_fieldcraft.contracts.circuit_crosscheck import identity
from ohmni_fieldcraft.contracts.panel_directory import (
    DirectoryValues,
    PanelDirectoryInput,
    PositionReview,
    Repeat,
)


def _basis(request: PanelDirectoryInput) -> list[str]:
    reasons = []
    if not request.roster.independent_confirmed:
        reasons.append("Read panel headers and expected positions independently of the cell list.")
    for field, name in (("scope_id", "layout scope"), ("issue_id", "drawing issue")):
        if getattr(request.roster, field) != getattr(request.readings, field):
            reasons.append(f"Reconcile the {name} between the roster and readings.")
    sheets = {}
    locators = set()
    for name, source in request.citations():
        sheet = identity(source.sheet)
        version = (identity(source.document), identity(source.revision))
        if sheets.setdefault(sheet, version) != version:
            reasons.append(f"Resolve competing issues of {source.sheet}.")
        key = sheet, identity(source.locator)
        if key in locators:
            reasons.append(f"Give {name} a distinct locator on {source.sheet}.")
        locators.add(key)
    return list(dict.fromkeys(reasons))


def calculate(request: PanelDirectoryInput) -> DirectoryValues:
    roster = request.roster
    panels = {panel.panel_id: panel for panel in request.readings.panels}
    missing = [name for name in roster.panel_ids if name not in panels]
    extra = [name for name in panels if name not in roster.panel_ids]
    reasons = _basis(request)
    result = DirectoryValues(
        disposition="withheld",
        reasons=reasons,
        missing_panels=missing,
        unexpected_panels=extra,
        by_position=[],
        repeated_descriptions=[],
    )
    if reasons:
        return result

    if missing:
        result.reasons.append(f"Missing panels · {', '.join(missing)}.")
    if extra:
        result.reasons.append(f"Panels outside the roster · {', '.join(extra)}.")
    rows = {pos: PositionReview(position=pos) for pos in roster.positions}
    for name in roster.panel_ids:
        cells = panels[name].cells if name in panels else []
        supplied = {pos: (state, text) for pos, state, text in cells}
        if unexpected := sorted(supplied.keys() - rows.keys()):
            result.reasons.append(f"{name} has positions outside the roster · {unexpected}.")
        labels = defaultdict(list)
        for pos, row in rows.items():
            if pos not in supplied:
                row.omitted.append(name)
                continue
            state, text = supplied[pos]
            if state != "loaded":
                getattr(row, state).append(name)
            elif not text.strip():
                row.loaded_blank.append(name)
            elif identity(text) in {
                "?",
                "-",
                "—",
                "unknown",
                "tbd",
                "n/a",
                "blank",
                "unreadable",
                "spare",
                "unused",
                "space",
                "continuation",
                "missing",
                "none",
                "not shown",
            }:
                row.unknown.append(name)
                result.reasons.append(
                    f"{name} position {pos} marked loaded with “{text}”. Resolve the row."
                )
            else:
                row.named.append(name)
                labels[identity(text)].append(pos)
        for positions in labels.values():
            if len(positions) > 1:
                description = supplied[positions[0]][1]
                result.repeated_descriptions.append(
                    Repeat(panel_id=name, description=description, positions=positions)
                )
                result.reasons.append(
                    f"{name} positions {', '.join(map(str, positions))} repeat “{description}”. "
                    "Check whether they serve the same room."
                )

    result.by_position = list(rows.values())
    for row in result.by_position:
        for field, label in (
            ("loaded_blank", "loaded with no destination"),
            ("omitted", "not transcribed"),
            ("unreadable", "unreadable"),
            ("unknown", "unresolved"),
        ):
            if names := getattr(row, field):
                result.reasons.append(
                    f"Position {row.position} {label} ({len(names)}) · {', '.join(names)}."
                )
    if not result.reasons:
        result.disposition = "checked"
    return result
