"""Preserve source positions and printed evidence independently from a load calculation."""

from ohmni_fieldcraft.documents.electrical import literal

POSITION_FIELDS = (
    "circuit_number", "circuit_number_raw", "circuit_position_id", "printed_side", "printed_row_index",
    "circuit_address_status", "source", "source_text", "source_bbox", "raster_circuit_membership",
    "row_role", "row_role_source",
    "load_name", "load_name_raw", "load_name_mark_raw", "printed_description_mark",
    "description_repeat_of", "description_repeat_status", "load_value", "load_value_raw", "load_value_mark_raw",
    "trip", "trip_raw", "poles", "poles_raw", "phase_loads", "phase_load_cells", "phase_load_status",
    "unverified_load_raw", "phase_load_unit", "load_unit", "load_unit_source", "load_classification",
    "continuation_state", "continuation_of", "printed_span", "printed_breaker_source", "printed_breaker_fields_blank",
    "continuation_of_position_id", "printed_breaker_span_position_ids",
    "repeat_source", "printed_cell_recovery", "printed_comments", "review_flags", "arbitration_flags",
)
PANEL_FIELDS = (
    "printed_title", "source_bbox", "panel_occurrence_id", "panel_address_status", "circuit_address_status",
    "new_existing", "phase_load_units", "phase_load_unit", "phase_load_unit_source", "printed_header_lines",
    "source_context_rows", "context_coverage", "note_capture", "panel_totals", "total_load", "total_phase_amps",
    "voltage", "volts_phase", "phase_wire", "main", "bus_rating", "bus_size", "mains_rating", "supply_from",
    "fed_from", "aic_rating", "location", "load_unit", "load_unit_source",
)


def fields(value, keys) -> dict:
    return {key: value[key] for key in keys if key in value} if isinstance(value, dict) else {}


def _printed_details(panel: dict) -> dict:
    details = panel.get("printed_panel_details")
    return details if isinstance(details, dict) else {}


def phase_column_status(panel: dict) -> str:
    status = _printed_details(panel).get("phase_column_status")
    return status if status in ("printed", "absent", "unresolved") else "unreported"


def panel_transcription(panel: dict, source: dict) -> dict:
    details = _printed_details(panel)
    raw_rows = panel.get("circuits")
    rows = [fields(row, POSITION_FIELDS) for row in raw_rows if isinstance(row, dict)] if isinstance(raw_rows, list) else []
    review_notes = details.get("second_reader_reasons")
    return {
        "schema_version": "panel-transcription.v1",
        "source": source,
        "schedule_kind": "aggregate_only" if phase_column_status(panel) == "absent" else "circuit_schedule",
        "phase_column_status": phase_column_status(panel),
        "roster_status": details.get("roster_status"),
        "source_review_notes": review_notes if isinstance(review_notes, list) else [],
        "printed_columns": fields(panel.get("raster_panel_read"), ("columns",)).get("columns"),
        "printed_heading": details.get("heading", {}),
        "printed_summary": details.get("summary", {}),
        "schedule": fields(panel, PANEL_FIELDS),
        "rows": rows,
    }


def _render_cell(value) -> str:
    return literal(str(value)) if isinstance(value, (str, int, float)) and not isinstance(value, bool) else ""


def _printed_cell(row: dict, raw: str, typed: str) -> str:
    # A present blank or dash belongs to the source. Only older rows without
    # a raw field fall back to the recorded reading.
    return _render_cell(row.get(raw, row.get(typed)))


def _display_phase(row: dict, phase: str) -> str:
    state = fields(row.get("phase_load_status"), (phase,)).get(phase)
    cells = fields(row.get("phase_load_cells"), (phase,))
    loads = fields(row.get("phase_loads"), (phase,))
    if state and state not in ("printed", "blank", "mark"):
        return literal(f"[{str(state).replace('_', ' ')}]")
    return _render_cell(cells.get(phase, loads.get(phase)))


def _observations(block: dict, title: str) -> list[str]:
    lines = []
    if not isinstance(block, dict):
        return lines
    for key, entry in block.items():
        if not isinstance(entry, dict) or entry.get("status") == "absent":
            continue
        name = _render_cell(entry.get("label") or key)
        value = " ".join(filter(None, (_render_cell(entry.get("amount", entry.get("text"))),
                                       _render_cell(entry.get("unit")))))
        state = _render_cell(entry.get("quantity_status") or entry.get("status"))
        lines.append(f"- {name}: {value or state}" + (f" ({state})" if value and state != "printed" else ""))
    return ["", f"## {title}", "", *lines] if lines else []


def transcription_markdown(transcription: dict) -> list[str]:
    rows = transcription["rows"]
    aggregate = transcription["schedule_kind"] == "aggregate_only"
    title = "Aggregate schedule transcription" if aggregate else "Physical circuit positions"
    columns = ["Position", "Printed circuit", "Printed description", "Poles", "Trip"]
    columns += ["Printed load"] if aggregate else ["A", "B", "C"]
    lines = ["", f"## {title}", "", f"{len(rows)} recorded positions.", "",
             "| " + " | ".join(columns) + " |", "| " + " | ".join(["---"] * len(columns)) + " |"]
    for row in rows:
        position = " ".join(str(row[key]) for key in ("printed_side", "printed_row_index") if key in row)
        cells = [_render_cell(position), _printed_cell(row, "circuit_number_raw", "circuit_number"),
                 _printed_cell(row, "load_name_raw", "load_name"), _printed_cell(row, "poles_raw", "poles"),
                 _printed_cell(row, "trip_raw", "trip")]
        cells += [_printed_cell(row, "load_value_raw", "load_value")] if aggregate else [
            _display_phase(row, p) for p in "ABC"
        ]
        lines.append("| " + " | ".join(cells) + " |")
    lines += _observations(transcription["printed_heading"], "Printed heading")
    lines += _observations(transcription["printed_summary"], "Printed totals")
    return lines
