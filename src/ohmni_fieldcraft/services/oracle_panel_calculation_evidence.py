"""Check which source fields can safely enter a panel load-study draft."""

from ohmni_calc.calc_panel_schedule_loads import empty_breaker_cell, quantity
from ohmni_fieldcraft.services.oracle_panel_transcription import fields

PHASES = ("A", "B", "C")
REVIEWED_CELL_FIELDS = ("load_name", "trip", "poles")
UNREADABLE_CELL_REASONS = ("illegible", "raster_reads_disagree")
OMITTABLE_ZERO_FLAGS = {
    f"{field} {reason}" for field in REVIEWED_CELL_FIELDS for reason in UNREADABLE_CELL_REASONS
} | {"continuation_state printed_breaker_link_unresolved"}
GROUP_DESCRIPTION_FLAGS = {
    "load_name independent_printed_cell_unresolved", "load_name printed_description_truncated",
}
INDEPENDENT_EVIDENCE_KEYS = (
    "source_pdf_sha256", "independent_observation_sha256", "paired_source_readings_sha256",
)


def normalized_text(value) -> str:
    return " ".join(str(value).split()).casefold() if value is not None else ""


def source_text(value) -> str | None:
    if value is None or isinstance(value, bool):
        return None
    text = " ".join(str(value).split())
    return text or None


def flags(circuit: dict, *, calculation=False, grouped_continuation=False, omit_optional_trip=False) -> list[str]:
    """Oracle's own review notes on this circuit, except the unit flag the request answers for the whole panel."""
    notes = []
    for key in ("review_flags", "arbitration_flags"):
        flags = circuit.get(key)
        if flags is None:
            continue
        if not isinstance(flags, list):
            notes.append(f"{key} unreadable")
            continue
        for flag in flags:
            if isinstance(flag, dict):
                field, reason = source_text(flag.get("field")), source_text(flag.get("reason"))
                if reason == "unit_not_proven" or (calculation and field == "comments"):
                    continue
                if reason in UNREADABLE_CELL_REASONS:
                    if grouped_continuation and field in REVIEWED_CELL_FIELDS and _continuation_cell(circuit, field):
                        continue
                    if omit_optional_trip and field == "trip":
                        continue
                notes.append(" ".join(part for part in (field, reason) if part) or "unspecified")
            elif source_text(flag):
                notes.append(source_text(flag)[:80])
    return notes


def _ditto(mark) -> bool:
    raw = source_text(mark)
    return bool(raw and all(char in "\"'“”‘’〃″′" for char in raw))


def _continuation_cell(circuit: dict, field: str) -> bool:
    raw = circuit.get(f"{field}_raw")
    return circuit.get(field) in (None, "") and (empty_breaker_cell(raw) or _ditto(raw))


def paired_position(circuit: dict, panel: dict, number: str) -> bool:
    if type(circuit.get("circuit_number")) is not int or circuit["circuit_number"] <= 0:
        return False
    read = panel.get("raster_panel_read")
    if not isinstance(read, dict) or read.get("status") != "agreed":
        return False
    printed_numbers = read.get("circuit_numbers")
    return (isinstance(printed_numbers, list) and [source_text(n) for n in printed_numbers].count(number) == 1
            and circuit.get("raster_circuit_membership") is True and circuit.get("source") == "crop_vision"
            and circuit.get("source_text") == "crop_vision" and source_text(circuit.get("circuit_number_raw")) == number)


def verified_phases(circuit: dict, *, shaded_marks=()) -> tuple[set[str], bool] | None:
    """Report printed numeric phases and whether they include positive load."""
    raw, status, loads = (circuit.get(key) for key in ("phase_load_cells", "phase_load_status", "phase_loads"))
    if not all(isinstance(data, dict) and set(data) == set(PHASES) for data in (raw, status, loads)):
        return None
    numeric = set()
    positive = False
    for phase in PHASES:
        if status[phase] == "blank" and raw[phase] == "" and loads[phase] in (None, ""):
            continue
        if (status[phase] == "mark" and source_text(raw[phase])
                and (empty_breaker_cell(raw[phase]) or (phase in shaded_marks and _ditto(raw[phase])))
                and loads[phase] in (None, "")):
            continue
        if status[phase] != "printed" or not source_text(raw[phase]) or not source_text(loads[phase]):
            return None
        try:
            value = quantity(raw[phase], phase)
            if value != quantity(loads[phase], phase):
                return None
        except ValueError:
            return None
        numeric.add(phase)
        positive |= value > 0
    return numeric, positive


def independent_position(circuit: dict, number: str) -> bool:
    return (circuit.get("continuation_state") in (None, "", "primary")
            and circuit.get("continuation_of") in (None, "") and not circuit.get("continuation_of_position_id")
            and circuit.get("printed_span") in (None, [], [number], [circuit.get("circuit_number")])
            and circuit.get("printed_breaker_span_position_ids") in (None, [], [circuit.get("circuit_position_id")]))


def _paired_group_positions(panel: dict, members: list[dict], numbers: list[str]) -> bool:
    primary = members[0]
    pole_count = primary.get("poles")
    span = primary.get("printed_span")
    return (type(pole_count) is int and 1 < pole_count <= 3 and len(members) == pole_count
            and source_text(primary.get("poles_raw")) == str(pole_count)
            and isinstance(span, list) and [str(n) for n in span] == numbers
            and all(row.get("printed_breaker_source") == "paired_raster" and paired_position(row, panel, n)
                    for row, n in zip(members, numbers)))


def paired_group(panel: dict, members: list[dict], numbers: list[str]) -> bool:
    return _paired_group_positions(panel, members, numbers) and all(verified_phases(row) is not None for row in members)


def _independent_ditto_phases(panel: dict, row: dict, number: str) -> set[str]:
    observations = fields(panel.get("raster_panel_observations"),
                          ("independent_cell_adjudication", "independent_cell_audit_evidence"))
    evidence = fields(observations.get("independent_cell_audit_evidence"), INDEPENDENT_EVIDENCE_KEYS)
    if not all(isinstance(evidence.get(key), str) and len(evidence[key]) == 64
               and all(c in "0123456789abcdef" for c in evidence[key]) for key in INDEPENDENT_EVIDENCE_KEYS):
        return set()
    cells = fields(row.get("phase_load_cells"), PHASES)
    read = fields(observations.get("independent_cell_adjudication"), (number,)).get(number)
    marks = set()
    for phase in PHASES:
        key = f"phase_{phase.lower()}"
        recovery = fields(row.get("printed_cell_recovery"), (key,)).get(key)
        decision = fields(read, (key,)).get(key)
        if (recovery == "independently_rechecked_literal" and _ditto(cells.get(phase)) and isinstance(decision, dict)
                and decision.get("verdict") == "restored_literal" and decision.get("prior") == ""
                and all(decision.get(reader) == cells[phase] for reader in ("independent", "primary", "verifier"))):
            marks.add(phase)
    return marks


def _paired_zero_with_shaded_marks(panel: dict, members: list[dict], numbers: list[str]) -> bool:
    if not _paired_group_positions(panel, members, numbers):
        return False
    marks, applicable = set(), set()
    for row, number in zip(members, numbers):
        shaded = _independent_ditto_phases(panel, row, number)
        evidence = verified_phases(row, shaded_marks=shaded)
        if (evidence is None or len(evidence[0]) != 1 or evidence[1] or applicable & evidence[0]
                or row.get("unverified_load_raw") not in (None, "")):
            return False
        applicable.update(evidence[0])
        marks.update(shaded)
    # A mark has to be in a column proven to have its own numeric cell on a
    # different member. It cannot be counted as a value or fill in a missing phase.
    return bool(marks and marks <= applicable)


def standalone_no_load(circuit: dict, panel: dict, number: str, unit: str) -> tuple[set[str], bool] | None:
    """Check a printed SPACE or SPARE against both source reads and its phase cells."""
    name = normalized_text(circuit.get("load_name"))
    raw_name = circuit.get("load_name_raw")
    placeholder = not name and bool(source_text(raw_name)) and empty_breaker_cell(raw_name)
    named_empty = name in ("space", "spare") and normalized_text(raw_name) == name
    if (not (named_empty or placeholder)
            or not paired_position(circuit, panel, number) or flags(circuit, calculation=True)
            or not empty_breaker_cell(circuit.get("load_name_mark_raw"))
            or circuit.get("unverified_load_raw") not in (None, "")
            or not independent_position(circuit, number)
            or any(circuit.get(key) not in (None, "", unit) for key in ("phase_load_unit", "load_unit"))):
        return None
    evidence = verified_phases(circuit)
    if evidence is None or evidence[1]:
        return None
    breaker_blank = (circuit.get("load_classification") in (None, "")
                     and circuit.get("printed_breaker_source") in (None, "")
                     and all(empty_breaker_cell(circuit.get(key)) for key in ("poles", "poles_raw", "trip", "trip_raw")))
    spare_breaker = (name == "spare" and type(circuit.get("poles")) is int and circuit["poles"] == 1)
    if not (breaker_blank or spare_breaker):
        return None
    return evidence[0], breaker_blank


def _verified_zero(circuit: dict) -> bool:
    evidence = verified_phases(circuit)
    return bool(evidence and evidence[0] and not evidence[1] and circuit.get("unverified_load_raw") in (None, ""))


def zero_omission_reason(panel: dict, members: list[dict], numbers: list[str], blockers: list[str], *, grouped=False) -> str | None:
    """Leave proved zero positions out of the calculation while retaining the original sources and flags."""
    if len(members) > 1:
        if not set(blockers) <= (OMITTABLE_ZERO_FLAGS | GROUP_DESCRIPTION_FLAGS):
            return None
        if not grouped:
            return "shaded_mark" if _paired_zero_with_shaded_marks(panel, members, numbers) else None
        if not all(_verified_zero(row) for row in members):
            return None
        primary, *continuations = members
        reserved = (normalized_text(primary.get("load_name")) == "space"
                    and normalized_text(primary.get("load_name_raw")) == "space"
                    and all(empty_breaker_cell(primary.get(key)) for key in ("trip", "trip_raw"))
                    and all(_continuation_cell(row, "trip") for row in continuations))
        return "reserved_space" if reserved else "unresolved_cells" if blockers else None
    if not set(blockers) <= OMITTABLE_ZERO_FLAGS or not _verified_zero(members[0]):
        return None
    circuit, number = members[0], numbers[0]
    if not (paired_position(circuit, panel, number) and independent_position(circuit, number)):
        return None
    poles = circuit.get("poles")
    if blockers and type(poles) is int and poles in (1, 2, 3):
        return "unresolved_cells"
    repeat = circuit.get("repeat_source")
    if not (isinstance(repeat, dict) and repeat.get("binding") == "paired_source_cells"
            and repeat.get("side") in ("left", "right", "single") and repeat["side"] == circuit.get("printed_side")
            and type(repeat.get("circuit_number")) is int and repeat["circuit_number"] > 0
            and repeat["circuit_number"] != circuit.get("circuit_number")
            and _ditto(circuit.get("poles_raw")) and isinstance(repeat.get("fields"), list) and "poles" in repeat["fields"]):
        return None
    raw_poles = fields(repeat.get("values"), ("poles",)).get("poles")
    if raw_poles not in ("1", "2", "3"):
        return None
    anchor_number = str(repeat["circuit_number"])
    anchors = [row for row in panel["circuits"] if isinstance(row, dict)
               and source_text(row.get("circuit_number")) == anchor_number and row.get("printed_side") == repeat["side"]]
    known_anchor = (len(anchors) == 1 and paired_position(anchors[0], panel, anchor_number)
            and independent_position(anchors[0], anchor_number) and verified_phases(anchors[0]) is not None
            and (raw_poles == "1" or _verified_zero(anchors[0]))
            and source_text(anchors[0].get("poles_raw")) == raw_poles and anchors[0].get("poles") == int(raw_poles))
    return "unresolved_cells" if known_anchor else None


def known_non_load_main(circuit: dict, panel: dict, members: list[dict], numbers: list[str]) -> bool:
    if (circuit.get("row_role") != "main_breaker" or circuit.get("row_role_source") != "paired_source_cells"
            or fields(circuit.get("printed_cell_recovery"), ("row_role",)).get("row_role") != "paired_literal"
            or type(circuit.get("poles")) is not int or circuit["poles"] not in (1, 2, 3)
            or not isinstance(circuit.get("printed_span"), list) or not all(numbers)
            or [str(n) for n in circuit["printed_span"]] != numbers or circuit.get("poles") != len(members)
            or not all(paired_position(row, panel, n) and not flags(row, calculation=True)
                       and verified_phases(row) == (set(), False) for row, n in zip(members, numbers))):
        return False
    return any("mark" in row["phase_load_status"].values() for row in members)


