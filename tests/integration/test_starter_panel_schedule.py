from pathlib import Path

import pytest

from ohmni_fieldcraft.starter.panel_schedule import (
    PanelScheduleError,
    escape_formula_cell,
    parse_panel_schedule,
    render_csv,
    render_markdown_preview,
    write_new_schedule,
)

FIXTURE = """# panel_id: LP-2
# location: Electrical room
# voltage_system: 208Y/120V, 3-phase, 4-wire (as supplied; not verified)
# bus_rating_amps: unknown
# main_type: MLO
#
circuit_number,description,state,poles,multipole_group,breaker_amps,va,phase,source_ref,notes
1,Receptacles - office,value,1,,20,,,,
2,,blank,,,,,,,
3,Spare,spare,1,,20,,,,
4,,space,,,,,,,
5,Panel label unreadable,unreadable,,,,,,photo-lp2-01,corroded label
6,RTU-1 compressor,value,3,G1,50,,,,
8,RTU-1 compressor,value,3,G1,50,,,,
10,RTU-1 compressor,value,3,G1,50,,,,
12.1,Split receptacle A,value,1,,20,,,,
12.2,Split receptacle B,value,1,,20,,,,
"""


def test_parse_preserves_all_states_and_decimal_tags_and_multipole_group():
    schedule = parse_panel_schedule(FIXTURE)
    by_number = {circuit.circuit_number: circuit for circuit in schedule.circuits}
    assert by_number["2"].state == "blank"
    assert by_number["3"].state == "spare"
    assert by_number["4"].state == "space"
    assert by_number["5"].state == "unreadable"
    assert by_number["5"].description  # unreadable still carries a note, not fabricated content
    assert by_number["12.1"].circuit_number == "12.1"
    assert by_number["12.2"].circuit_number == "12.2"
    tied = {by_number["6"].multipole_group, by_number["8"].multipole_group, by_number["10"].multipole_group}
    assert tied == {"G1"}


def test_parse_never_infers_phase():
    schedule = parse_panel_schedule(FIXTURE)
    for circuit in schedule.circuits:
        assert circuit.phase == ""  # nothing in the fixture states a phase; nothing was derived


def test_parse_rejects_unrecognized_state():
    bad = "circuit_number,description,state\n1,Office,mystery\n"
    with pytest.raises(PanelScheduleError, match="unrecognized state"):
        parse_panel_schedule(bad)


def test_parse_requires_circuit_number():
    bad = "circuit_number,description,state\n,Office,value\n"
    with pytest.raises(PanelScheduleError, match="circuit_number"):
        parse_panel_schedule(bad)


def test_conflicting_duplicate_reading_is_flagged_not_merged():
    conflicting = (
        "circuit_number,description,state,poles,multipole_group,breaker_amps,va,phase,source_ref,notes\n"
        "7,Receptacles - break room,value,1,,20,,,,\n"
        "7,Lighting - break room,value,1,,20,,,,\n"
    )
    schedule = parse_panel_schedule(conflicting)
    assert schedule.conflicts == ("7",)
    descriptions = {circuit.description for circuit in schedule.circuits if circuit.circuit_number == "7"}
    assert descriptions == {"Receptacles - break room", "Lighting - break room"}  # both preserved


def test_escape_formula_cell_neutralizes_injection_payloads():
    assert escape_formula_cell("=CMD|'/c calc'!A1") == "'=CMD|'/c calc'!A1"
    assert escape_formula_cell("+1+1") == "'+1+1"
    assert escape_formula_cell("Normal description") == "Normal description"
    assert escape_formula_cell("") == ""


def test_render_csv_escapes_formula_like_description_and_round_trips():
    unsafe = "circuit_number,description,state\n99,=SUM(A1:A9),value\n"
    injected = parse_panel_schedule(unsafe)
    rendered = render_csv(injected)
    assert "'=SUM(A1:A9)" in rendered
    reparsed = parse_panel_schedule(rendered)
    assert reparsed.circuits[0].description == "'=SUM(A1:A9)"


def test_render_markdown_preview_shows_states_and_conflicts():
    schedule = parse_panel_schedule(FIXTURE)
    markdown = render_markdown_preview(schedule)
    assert "**blank**" in markdown
    assert "**spare**" in markdown
    assert "**space**" in markdown
    assert "**unreadable**" in markdown
    assert "unknown" in markdown  # blank phase rendered as unknown, not guessed


def test_render_markdown_preview_escapes_pipe_in_description():
    import re

    schedule = parse_panel_schedule("circuit_number,description,state\n1,Feeder | 200A | UNVERIFIED,value\n")
    markdown = render_markdown_preview(schedule)
    data_line = next(line for line in markdown.splitlines() if line.startswith("| 1 "))
    assert r"Feeder \| 200A \| UNVERIFIED" in data_line
    # a backslash-aware split (what a real Markdown table renderer honors) still sees exactly
    # 9 logical columns; the description's own pipes did not leak into new columns
    logical_cells = [cell for cell in re.split(r"(?<!\\)\|", data_line) if cell != ""]
    assert len(logical_cells) == 9
    assert logical_cells[7].strip() == "unknown"  # phase column unaffected by the shift this would otherwise cause


def test_escape_formula_cell_handles_leading_whitespace_like_the_reviewed_helper():
    assert escape_formula_cell(" =cmd|'/C calc'!A0") == "' =cmd|'/C calc'!A0"


def test_render_csv_escapes_each_comma_segment_of_a_meta_value_and_uses_lf():
    # The shipped example already has a comma-bearing meta value
    # ("208Y/120V, 3-phase, 4-wire"); simulate the injection variant of that shape.
    schedule = parse_panel_schedule("# panel_id: LP-2,=cmd|'/C calc'!A0\n#\ncircuit_number,state\n1,value\n")
    rendered = render_csv(schedule)
    meta_line = next(line for line in rendered.splitlines() if line.startswith("# panel_id"))
    assert meta_line == "# panel_id: LP-2,'=cmd|'/C calc'!A0"
    # so a spreadsheet app splitting this unquoted line on commas never lands a
    # formula-triggering character at the start of the resulting second cell
    second_cell = meta_line.split(",", 1)[1]
    assert not second_cell.lstrip().startswith(("=", "+", "-", "@"))
    assert "\r" not in rendered


def test_write_new_schedule_refuses_to_overwrite_an_edited_export(tmp_path: Path):
    target = tmp_path / "panel-schedule.csv"
    target.write_text("a previously edited export", encoding="utf-8")
    schedule = parse_panel_schedule(FIXTURE)
    with pytest.raises(PanelScheduleError, match="refusing to overwrite"):
        write_new_schedule(target, schedule)
    assert target.read_text(encoding="utf-8") == "a previously edited export"
