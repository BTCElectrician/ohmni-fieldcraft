"""Read one panel's source positions and prepare branch loads when the evidence supports them.

Oracle's per-sheet structured JSON (`sheets/<discipline>/<sheet>/<sheet>_structured.json`) carries each panel's
circuits with the load printed under each phase. This reader copies those rows as read. It never decides which
rows are continuous, nonlinear or receptacle load, and it refuses the panel rather than invent a missing load,
pole count or unit. Every value it copies is a machine reading to confirm on the printed sheet.
"""

import hashlib
import json
from collections import Counter
from pathlib import Path

from ohmni_calc.calc_panel_schedule_loads import empty_breaker_cell, quantity
from ohmni_fieldcraft.contracts.oracle_panel_rows import OraclePanelRowsInput, OraclePanelRowsOutput
from ohmni_fieldcraft.documents.electrical import literal
from ohmni_fieldcraft.services.oracle_panel_calculation_evidence import (
    PHASES,
    flags,
    known_non_load_main,
    normalized_text,
    paired_group,
    source_text,
    standalone_no_load,
    verified_phases,
    zero_omission_reason,
)
from ohmni_fieldcraft.services.oracle_panel_transcription import (
    fields,
    panel_transcription,
    phase_column_status,
    transcription_markdown,
)

METHOD_ID = "oracle-panel-rows-v2"
HEADER_KEYS = ("voltage", "volts_phase", "phase_wire", "main", "bus_size", "supply_from", "fed_from",
               "aic_rating", "location")
MARKS = ("continuous", "nonlinear", "demand_category")
POSITION_EVIDENCE = (
    "trip", "trip_raw", "poles", "poles_raw", "printed_breaker_source", "load_classification",
    "load_name", "load_name_raw", "load_name_norm", "load_name_mark_raw", "printed_description_mark",
    "load_value", "load_value_raw", "load_value_mark_raw", "unverified_load_raw",
)
MAX_LISTED = 40
def _sheet_number(document: dict) -> str | None:
    meta = document.get("DRAWING_METADATA")
    if isinstance(meta, dict):
        return source_text(meta.get("drawing_number")) or source_text(meta.get("sheet_number"))
    return None


def _panels(document: dict):
    for value in document.values():
        if isinstance(value, dict) and isinstance(value.get("PANELS"), list):
            yield from (panel for panel in value["PANELS"] if isinstance(panel, dict))


def _load(path: Path) -> tuple[dict, bytes]:
    raw = path.read_bytes()
    try:
        document = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError(f"{path.name} is not readable JSON. Check the Oracle export is complete.") from error
    return (document if isinstance(document, dict) else {}), raw


def _find_panel(root: Path, request: OraclePanelRowsInput):
    if not root.is_dir():
        raise ValueError(f"No folder at {root}. Give the path to the Oracle export folder in the job.")
    files = sorted(root.rglob("*_structured.json"))
    if not files:
        raise ValueError(f"No per-sheet structured JSON (*_structured.json) under {root}. This does not look like "
                         "an Ohmni Oracle export. Read the panel from the printed sheet instead.")
    wanted, wanted_sheet = normalized_text(request.panel_name), normalized_text(request.sheet_number)
    matches, seen = [], set()
    for path in files:
        document, raw = _load(path)
        sheet = _sheet_number(document)
        for panel in _panels(document):
            name = source_text(panel.get("panel_name"))
            if name:
                seen.add(name)
            if normalized_text(name) == wanted and (not wanted_sheet or normalized_text(sheet) == wanted_sheet):
                matches.append((path, raw, sheet, panel, document))
    if not matches:
        listed = ", ".join(sorted(seen)[:MAX_LISTED]) or "none"
        where = f" on sheet {request.sheet_number}" if request.sheet_number else ""
        raise ValueError(f"Panel {request.panel_name}{where} is not in this export. Panels it read: {listed}. "
                         "Check the name on the printed sheet; Oracle may have missed or misnamed the panel.")
    picked = [match for match in matches
              if (not request.source_file or match[0].relative_to(root).as_posix() == request.source_file)
              and (not request.panel_occurrence_id or match[3].get("panel_occurrence_id") == request.panel_occurrence_id)]
    if len(picked) != 1:
        places = "; ".join(
            f"sheet {sheet or 'unnumbered'} ({path.relative_to(root)})"
            + (f", panel_occurrence_id {p['panel_occurrence_id']}, crop {p.get('source_bbox')}"
               if p.get("panel_occurrence_id") else "")
            for path, _, sheet, p, _ in matches
        )
        if not picked:
            raise ValueError(f"Panel {request.panel_name} is not in this export at the selected source file or occurrence. "
                             f"Check these sources. {places}.")
        raise ValueError(f"Panel {request.panel_name} appears {len(matches)} times: {places}. Look at the printed "
                         "sheets, then give sheet_number or panel_occurrence_id for the source you mean.")
    choice = picked[0]
    same_sheet_variants = sum(candidate[2] == choice[2] for candidate in matches) > 1
    return (*choice, same_sheet_variants)


def _phase_values(circuit: dict) -> dict[str, str | None]:
    loads = circuit.get("phase_loads")
    loads = loads if isinstance(loads, dict) else {}
    return {phase: source_text(loads.get(phase)) for phase in PHASES}


def _roster_issues(panel: dict, positions: Counter[str]) -> list[str]:
    """Compare physical positions before joining poles or omitting spares. Never infer a numbered sequence."""
    read = panel.get("raster_panel_read")
    if not isinstance(read, dict) or read.get("status") != "agreed" or "circuit_numbers" not in read:
        return []
    numbers = read["circuit_numbers"]
    if not isinstance(numbers, list) or any(type(n) not in (int, str) or not normalized_text(n) for n in numbers):
        return ["The agreed circuit roster is unreadable. Check the printed schedule."]
    expected = Counter(normalized_text(n) for n in numbers)
    issues = []
    for kind, difference in (("is missing", expected - positions), ("lists unexpected", positions - expected)):
        if difference:
            noun = "position" if difference.total() == 1 else "positions"
            labels = ", ".join(n or "(blank)" for n in difference.elements())
            issues.append(f"Compared with the agreed circuit roster, the export {kind} {noun} {labels}. "
                          "Check the printed schedule.")
    return issues


def _rows(panel: dict, request: OraclePanelRowsInput, cite: str):
    raw_circuits = panel.get("circuits")
    circuits = [c for c in raw_circuits if isinstance(c, dict)] if isinstance(raw_circuits, list) else []
    continuations: dict[str, list[dict]] = {}
    issues, to_confirm, rows = [], [], []
    if not isinstance(raw_circuits, list) or len(circuits) != len(raw_circuits):
        issues.append("The export has unreadable circuit records. Check the printed schedule roster.")
    no_load = {normalized_text(n) for n in request.confirmed_no_load_circuits}
    positions = Counter(normalized_text(c.get("circuit_number")) for c in circuits)
    issues.extend(_roster_issues(panel, positions))
    primaries = {normalized_text(c.get("circuit_number")) for c in circuits if c.get("continuation_state") != "continuation"}
    for repeated in sorted(n for n, count in positions.items() if n and count > 1):
        issues.append(f"ckt {repeated} appears more than once in the export.")
    for circuit in circuits:
        if circuit.get("continuation_state") == "continuation":
            parent = normalized_text(circuit.get("continuation_of"))
            if circuit.get("raster_circuit_membership") is True and any(
                normalized_text(circuit.get(key)) == "space" for key in ("load_name", "load_name_raw")
            ):
                issues.append(f"ckt {circuit.get('circuit_number')} is marked SPACE but also continues ckt {parent}.")
            if not parent or parent not in primaries:
                issues.append(f"ckt {circuit.get('circuit_number')} continues a circuit "
                              f"({circuit.get('continuation_of')}) the export does not have.")
            continuations.setdefault(parent, []).append(circuit)
    skipped = 0
    for circuit in circuits:
        if circuit.get("continuation_state") == "continuation":
            continue
        number = source_text(circuit.get("circuit_number"))
        members = [circuit, *continuations.get(normalized_text(number), [])] if number else [circuit]
        numbers = [source_text(m.get("circuit_number")) or "" for m in members]
        phases: dict[str, str | None] = dict.fromkeys(PHASES)
        label = f"ckt {number}" if number else "a circuit with no number"
        for member in members:
            for phase, value in _phase_values(member).items():
                if value is None:
                    continue
                if phases[phase] is not None:
                    issues.append(f"{label} prints a load on phase {phase} twice across its poles.")
                try:
                    quantity(value, f"{label} phase {phase}")
                except ValueError:
                    issues.append(f"{label} phase {phase} reads {value!r}, not a plain number.")
                    continue
                phases[phase] = value
        name = source_text(circuit.get("load_name")) or source_text(circuit.get("load_name_raw"))
        printed = any(v is not None for v in phases.values())
        loaded = any(quantity(v, label) > 0 for v in phases.values() if v is not None)
        if number and known_non_load_main(circuit, panel, members, numbers):
            skipped += len(members)
            to_confirm.append(f"{label} is the printed main breaker with dashed phase cells, separate from branch loads.")
            continue
        if circuit.get("row_role") == "main_breaker":
            issues.append(f"{label} is labeled as the main breaker, but its source span or non-load phase cells are unresolved.")
            continue
        notes = [note for member in members for note in flags(member)]
        if notes:
            to_confirm.append(f"ckt {','.join(numbers)}: Oracle flagged it ({'; '.join(notes)}).")
        grouped = paired_group(panel, members, numbers)
        primary_flags = flags(circuit, calculation=True)
        blockers = flags(circuit, calculation=True, omit_optional_trip=grouped and loaded)
        trip_held = len(blockers) != len(primary_flags)
        if trip_held:
            to_confirm.append(f"{label} has a disputed trip value. Confirm the trip from the source before using it.")
        blockers.extend(note for member in members[1:]
                        for note in flags(member, calculation=True, grouped_continuation=grouped))
        if any(any(member.get(key) not in (None, "", request.phase_load_unit) for key in ("phase_load_unit", "load_unit"))
               for member in members):
            issues.append(f"{label} has phase load units that conflict with the supplied unit.")
        zero_reason = (zero_omission_reason(panel, members, numbers, blockers, grouped=grouped)
                       if number and not loaded and all(positions[normalized_text(n)] == 1 for n in numbers) else None)
        if zero_reason:
            skipped += len(members)
            if zero_reason == "reserved_space":
                position_list = ", ".join(numbers)
                to_confirm.append(f"Circuits {position_list} are printed SPACE positions for a {len(members)}-pole device. "
                                  "The trip cell is blank or dashed and the positions contribute zero branch load.")
            elif zero_reason == "shaded_mark":
                position_list = ", ".join(numbers)
                to_confirm.append(f"Circuits {position_list} have verified zero loads. The source transcript retains "
                                  "the printed ditto mark in a separate phase column.")
            else:
                to_confirm.append(f"{label} has source-backed zero load. Its unresolved breaker or description evidence "
                                  "stays in the physical transcription.")
            continue
        if any(("phase_load_status" in member or "phase_load_cells" in member) and verified_phases(member) is None
               for member in members):
            issues.append(f"{label} has unconfirmed or conflicting printed phase cells.")
        if blockers:
            issues.append(f"{label} has unresolved source evidence ({'; '.join(dict.fromkeys(blockers))}).")
        standalone = (standalone_no_load(circuit, panel, number, request.phase_load_unit)
                      if number and not loaded and len(members) == 1 and positions[normalized_text(number)] == 1 else None)
        if not printed:
            # A position number can survive even when the reader lost its name and phase values.
            occupied = name or any(not empty_breaker_cell(m.get(key)) for m in members for key in POSITION_EVIDENCE)
            if occupied and standalone is None and normalized_text(number) not in no_load:
                description = name or "unnamed, with breaker or load evidence"
                issues.append(f"{label} ({description}) has no phase load in the export. Read it on the printed sheet. "
                              "If the sheet prints no load there, add it to confirmed_no_load_circuits.")
            else:
                skipped += 1
            continue
        if number is None:
            issues.append(f"A row with a load ({name or 'no name'}) has no circuit number.")
            continue
        poles = circuit.get("poles")
        poles = poles if type(poles) is int and poles in (1, 2, 3) else None
        if loaded and circuit.get("repeat_source") and source_text(circuit.get("poles_raw")) != str(poles):
            poles = None
        if (poles is not None and normalized_text(name) == "space" and circuit.get("raster_circuit_membership") is True
                and "poles_raw" in circuit and empty_breaker_cell(circuit["poles_raw"])):
            issues.append(f"{label} ({name}) has a pole count that conflicts with the printed breaker cell.")
        empty_position = poles is None and normalized_text(name) == "space" and standalone is not None and standalone[1]
        if poles is None and not empty_position and standalone is not None and standalone[1]:
            skipped += 1
            continue
        if poles is None and not empty_position:
            if circuit.get("repeat_source"):
                issues.append(f"{label} ({name or 'no name'}) repeats a printed breaker cell. Its separate breaker or "
                              "multi-pole relationship still needs confirmation.")
            else:
                issues.append(f"{label} ({name or 'no name'}) has no pole count in the export.")
        elif loaded and len(members) != poles:
            issues.append(f"{label} is {poles}-pole but the export links {len(members)} circuit position(s) to it.")
        if loaded and name is None:
            issues.append(f"{label} has a load but no load name in the export.")
        numbers = [n or "?" for n in numbers]
        span = circuit.get("printed_span")
        if isinstance(span, list) and span and [str(s) for s in span] != numbers:
            issues.append(f"{label}: the export's printed span {span} does not match its linked positions "
                          f"{numbers}.")
        trip = None if trip_held else source_text(circuit.get("trip")) or source_text(circuit.get("trip_raw"))
        row = {"circuit_number": ",".join(numbers), "load_name": name, "poles": poles, "trip": trip}
        if empty_position:
            row.update(empty_position=True, trip=None,
                       poles_printed=source_text(circuit.get("poles_raw")) or source_text(circuit.get("poles")),
                       trip_printed=source_text(circuit.get("trip_raw")) or source_text(circuit.get("trip")))
        classification = source_text(circuit.get("load_classification"))
        if classification:
            row["load_classification"] = classification
        row.update({f"phase_{p.lower()}": v for p, v in phases.items() if v is not None})
        row["source"] = f"{cite}, ckt {row['circuit_number']}. Machine reading; confirm on the printed sheet."
        row.update(dict.fromkeys(MARKS))
        rows.append(row)
        if empty_position:
            to_confirm.append(f"{label} (SPACE) reads as an empty position with a printed zero phase load. "
                              "Check the sheet.")
        elif not loaded:
            to_confirm.append(f"ckt {row['circuit_number']} ({name}) reads zero on every phase. Check the sheet.")
    return rows, issues, to_confirm, skipped


def _load_study_markdown(rows: list[dict]) -> list[str]:
    lines = ["", "## Load study input", "",
             "| Ckt | Load | Poles | Trip | A | B | C |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for row in rows:
        poles = (row.get("poles_printed") or "") if row.get("empty_position") else str(row["poles"])
        trip = row.get("trip_printed") or row["trip"] or ""
        cells = [row["circuit_number"], row["load_name"] or "", poles, trip,
                 row.get("phase_a", ""), row.get("phase_b", ""), row.get("phase_c", "")]
        lines.append("| " + " | ".join(literal(c) for c in cells) + " |")
    return lines


def oracle_panel_rows(request: OraclePanelRowsInput) -> OraclePanelRowsOutput:
    root = Path(request.export_directory).expanduser().resolve()
    path, raw, sheet, panel, document, same_sheet_variants = _find_panel(root, request)
    relative = path.relative_to(root).as_posix()
    name = source_text(panel.get("panel_name")) or request.panel_name
    occurrence = source_text(panel.get("panel_occurrence_id"))
    cite = f"Ohmni Oracle export {relative}, sheet {sheet or 'unnumbered'}, panel {name}"
    if occurrence:
        cite += f", occurrence {occurrence}"
    source = {"source_file": relative, "sheet_number": sheet, "panel_name": name,
              "panel_occurrence_id": occurrence, **fields(document, ("page_number", "source_ref"))}
    transcription = panel_transcription(panel, source)
    aggregate = phase_column_status(panel) == "absent"
    rows, address_issues, issues, to_confirm, skipped = [], [], [], [], 0
    if same_sheet_variants or panel.get("panel_address_status") == "same_name_source_variants":
        address_issues.append("Same-name versions are printed on this sheet. Confirm which source version applies.")
    if panel.get("circuit_address_status") == "non_unique_printed_labels":
        labels = Counter(source_text(row.get("circuit_number_raw")) or source_text(row.get("circuit_number"))
                         for row in transcription["rows"])
        repeats = ", ".join(n for n, count in labels.items() if n and count > 1)
        address_issues.append(f"Printed circuit labels repeat ({repeats}). Confirm unique circuit addresses before calculating.")
    if aggregate:
        issues.append("This schedule prints aggregate amounts. There are no printed branch phase columns.")
    elif not address_issues:
        if request.phase_load_unit is None:
            issues.append("Confirm the branch phase load unit and where it is printed before preparing a calculation.")
        elif panel.get("phase_load_unit") not in (None, "", request.phase_load_unit):
            issues.append("The supplied phase load unit disagrees with the panel heading recorded in the export.")
        else:
            rows, issues, to_confirm, skipped = _rows(panel, request, cite)
            if not issues and not any(quantity(row.get(f"phase_{p.lower()}"), name) > 0 for row in rows for p in PHASES):
                issues.append(f"Panel {name} has no circuit with a positive phase load in the export. "
                              "Confirm the zero-load schedule or transcribe any positive load from the printed sheet.")
    issues = [*address_issues, *issues]
    if issues and request.purpose == "load_study":
        shown = issues[:MAX_LISTED]
        more = f" And {len(issues) - len(shown)} more." if len(issues) > len(shown) else ""
        raise ValueError(f"Panel {name}: the export cannot be copied as printed. " + " ".join(shown) + more
                         + ' Nothing was written. Check the printed sheet or use purpose "transcription" to save the source rows.')
    outcome = "aggregate_only" if aggregate else "held" if issues else "ready_for_marks"
    header = {key: source_text(panel.get(key)) for key in HEADER_KEYS if source_text(panel.get(key))}
    skeleton = None
    still_needed = []
    if not issues:
        skeleton = {"phase_load_unit": request.phase_load_unit,
                    "schedule_source": f"{cite}; unit per {request.phase_load_unit_source}",
                    "panel_circuits": rows}
        still_needed = [
            "Mark each loaded row continuous, nonlinear and demand_category from the drawing. Never from the load name.",
            "nec_edition or jurisdiction (the same one the commercial service study will use).",
            "line_to_line_voltage_v and line_to_neutral_voltage_v from the printed panel heading.",
            "system_basis ('ABC four-wire wye') once the heading confirms a three-phase four-wire wye.",
        ]
    to_confirm.insert(0, "Every row is a machine reading. Confirm values that drive decisions on the printed schedule.")
    if "printed_totals_disagree_with_rows" in transcription["source_review_notes"]:
        to_confirm.append("Oracle flagged a printed-total comparison. Compare like totals in the same units and account "
                          "for printed rounding. Resolve any remaining difference before using these rows for demand. "
                          "Keep the footer separate from the circuit loads.")
    record = {"method_id": METHOD_ID, "input_snapshot": request.model_dump(mode="json"), **source,
              "source_sha256": hashlib.sha256(raw).hexdigest(), "rows_copied": len(rows) if skeleton else 0,
              "positions_transcribed": len(transcription["rows"]), "calculation_status": outcome,
              "blank_rows_left_out": skipped if skeleton else 0, "engineering_use_approved": False}
    lines = [f"# Panel {literal(name)} from the Oracle export", "",
             f"- Sheet {literal(sheet or 'unnumbered')}, file {literal(relative)}."]
    if occurrence:
        lines.append(f"- Source occurrence {literal(occurrence)}.")
    if skeleton:
        lines += ["", "**Load study input prepared. Mark and check loaded rows before calculating.**",
                  "", f"- Unit {request.phase_load_unit}, from {literal(request.phase_load_unit_source)}.",
                  f"- {len(rows)} rows copied; {skipped} positions without branch load left out of the study input."]
    else:
        lines += ["", "**Aggregate schedule only.**" if aggregate else "**Calculation held.**", "",
                  *[f"- {literal(issue)}" for issue in issues]]
    if request.purpose == "transcription":
        lines += transcription_markdown(transcription)
    if skeleton:
        lines += _load_study_markdown(rows)
        lines += ["", "## Still needed", "", *[f"- {item}" for item in still_needed]]
    lines += ["", "## Confirm on the printed sheet", "", *[f"- {literal(item)}" for item in to_confirm]]
    if header and request.purpose != "transcription":
        lines += ["", "## Panel heading as Oracle read it", ""]
        lines += [f"- {literal(key)}: {literal(value)}" for key, value in header.items()]
    return OraclePanelRowsOutput(panel_schedule_loads_input=skeleton, panel_transcription=transcription,
                                 calculation_status=outcome, calculation_holds=issues,
                                 still_needed=still_needed, to_confirm=to_confirm,
                                 oracle_panel_header=header, record=record,
                                 markdown="\n".join(lines) + "\n")
