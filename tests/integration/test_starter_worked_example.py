"""FC2-08: representative fresh-session checks against the checked-in Warehouse Phase 1 fixtures."""

from pathlib import Path

from ohmni_fieldcraft.starter.organize import build_source_index
from ohmni_fieldcraft.starter.panel_schedule import parse_panel_schedule
from ohmni_fieldcraft.starter.punchlist import parse_punch_list

EXAMPLE = Path(__file__).resolve().parents[2] / "examples" / "warehouse"


def test_worked_example_inbox_index_matches_checked_in_source_index():
    index = build_source_index(EXAMPLE / "inbox")
    assert index.conflicts == ("A1.0.txt",)
    unknown = next(entry for entry in index.entries if entry.display_name == "unclear-file.dat")
    assert unknown.proposed_destination is None
    checked_in = (EXAMPLE / "source-index.md").read_text(encoding="utf-8")
    assert "unclear-file.dat" in checked_in
    assert "A1.0.txt" in checked_in


def test_worked_example_punch_list_preserves_dedup_and_correction():
    items = parse_punch_list((EXAMPLE / "punch-list.csv").read_text(encoding="utf-8"))
    assert len(items) == 3  # the repeated observation did not become a fourth row
    strap = next(item for item in items if "conduit strap" in item.observation)
    assert "dictation-2026-09-09-am" in strap.source_ref and "dictation-2026-09-09-pm" in strap.source_ref
    cover = next(item for item in items if "LP-2 cover" in item.observation)
    assert cover.status == "complete"  # an explicit, sourced correction — not an inferred completion
    open_question_item = next(item for item in items if item.open_question)
    assert "Sam Lee" in open_question_item.open_question


def test_worked_example_panel_schedule_preserves_all_states():
    schedule = parse_panel_schedule((EXAMPLE / "panel-schedule-input.csv").read_text(encoding="utf-8"))
    states = {circuit.circuit_number: circuit.state for circuit in schedule.circuits}
    assert states["2"] == "blank"
    assert states["3"] == "spare"
    assert states["4"] == "space"
    assert states["5"] == "unreadable"
    tied = {circuit.multipole_group for circuit in schedule.circuits if circuit.circuit_number in {"6", "8", "10"}}
    assert tied == {"G1"}
    assert {circuit.circuit_number for circuit in schedule.circuits if "." in circuit.circuit_number} == {"12.1", "12.2"}
    assert all(circuit.phase == "" for circuit in schedule.circuits)  # nothing in the mock stated a phase
