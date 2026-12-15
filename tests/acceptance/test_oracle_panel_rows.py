"""An Oracle export's panel rows are copied as read, never marked or invented, and feed panel-schedule-loads."""

import copy
import json
from pathlib import Path

import pytest

import ohmni_calc
from ohmni_calc.calc_panel_schedule_loads import EXAMPLE as PANEL_EXAMPLE
from ohmni_fieldcraft.services.tools import TOOLS, run

ROOT = Path(__file__).resolve().parents[2]
EXPORT = ROOT / "examples" / "oracle-export"
SHEET = EXPORT / "sheets" / "Electrical" / "fictional-e601" / "fictional-e601_structured.json"


def request(**changes):
    base = copy.deepcopy(TOOLS["oracle-panel-rows"].example)
    base["export_directory"] = str(EXPORT)
    base.update(changes)
    return base


def export_copy(tmp_path, edit):
    """A private copy of the fictional export with one change, so the shipped fixture stays as is."""
    document = json.loads(SHEET.read_text(encoding="utf-8"))
    edit(document["ELECTRICAL"]["PANELS"][0]["circuits"], document)
    target = tmp_path / "export" / "sheets" / "Electrical" / "e601" / "e601_structured.json"
    target.parent.mkdir(parents=True)
    target.write_text(json.dumps(document), encoding="utf-8")
    return str(tmp_path / "export")


def circuit(circuits, number):
    return next(c for c in circuits if c["circuit_number"] == number)


def refused(result, *phrases):
    assert result.status == "invalid_input"
    message = result.errors[0].message
    assert "Nothing was written" in message or "not in this export" in message or "appears" in message
    for phrase in phrases:
        assert phrase in message, message
    return message


def test_rows_are_copied_with_multipole_positions_joined_and_marks_left_blank():
    result = run("oracle-panel-rows", request())
    assert result.status == "completed"
    skeleton = result.data["panel_schedule_loads_input"]
    rows = {row["circuit_number"]: row for row in skeleton["panel_circuits"]}
    assert list(rows) == ["1", "2", "3,5", "7,9,11"]
    assert rows["3,5"]["phase_c"] == "2250" and rows["3,5"]["phase_a"] == "2250" and rows["3,5"]["poles"] == 2
    assert {rows["7,9,11"][f"phase_{p}"] for p in "abc"} == {"3000"}
    for row in rows.values():
        assert row["continuous"] is None and row["nonlinear"] is None and row["demand_category"] is None
        assert "E-601" in row["source"] and "confirm on the printed sheet" in row["source"]
    assert skeleton["phase_load_unit"] == "VA"
    assert "nec_edition" not in skeleton and "line_to_line_voltage_v" not in skeleton
    assert result.data["record"]["engineering_use_approved"] is False
    assert len(result.data["record"]["source_sha256"]) == 64


def test_skeleton_refuses_in_panel_schedule_loads_until_the_rows_are_marked():
    skeleton = run("oracle-panel-rows", request()).data["panel_schedule_loads_input"]
    unmarked = dict(skeleton, nec_edition=2023, line_to_line_voltage_v="208", line_to_neutral_voltage_v="120",
                    system_basis="ABC four-wire wye")
    try:
        ohmni_calc.run("panel-schedule-loads", unmarked)
    except ValueError as error:
        assert "does not guess these from the load name" in str(error)
    else:
        raise AssertionError("an unmarked skeleton must not calculate")


@pytest.mark.parametrize("agreed_roster", [False, True])
def test_marked_skeleton_reproduces_the_hand_written_schedule(tmp_path, agreed_roster):
    def add_roster(circuits, document):
        numbers = [str(c["circuit_number"]) for c in reversed(circuits)]
        document["ELECTRICAL"]["PANELS"][0]["raster_panel_read"] = {"status": "agreed", "circuit_numbers": numbers}

    path = export_copy(tmp_path, add_roster) if agreed_roster else str(EXPORT)
    skeleton = run("oracle-panel-rows", request(export_directory=path)).data["panel_schedule_loads_input"]
    marks = {row["circuit_number"]: row for row in PANEL_EXAMPLE["panel_circuits"]}
    for row in skeleton["panel_circuits"]:
        for key in ("continuous", "nonlinear", "demand_category"):
            row[key] = marks[row["circuit_number"]][key]
    filled = dict(skeleton, **{key: PANEL_EXAMPLE[key] for key in
                               ("nec_edition", "line_to_line_voltage_v", "line_to_neutral_voltage_v", "system_basis")})
    from_export = ohmni_calc.run("panel-schedule-loads", filled).answer["commercial_service_study_input"]
    by_hand = ohmni_calc.run("panel-schedule-loads", PANEL_EXAMPLE).answer["commercial_service_study_input"]
    strip = lambda block: [{k: v for k, v in load.items() if k not in ("source", "label")}
                           for load in block["loads"]]
    assert strip(from_export) == strip(by_hand)
    assert len(from_export["loads"]) == 6
    assert from_export["current_carrying_conductors"] == by_hand["current_carrying_conductors"]


@pytest.mark.parametrize("footer_flag", [False, True])
def test_export_missing_a_whole_multipole_load_on_the_agreed_roster_holds_before_marking(tmp_path, footer_flag):
    def drop(circuits, document):
        panel = document["ELECTRICAL"]["PANELS"][0]
        panel["raster_panel_read"] = {"status": "agreed", "circuit_numbers": [1, 2, 3, 4, 5, 6, 7, 8, 9, 11]}
        circuits[:] = [c for c in circuits if c["circuit_number"] not in (7, 9, 11)]
        if footer_flag:
            panel["printed_panel_details"] = {
                "summary": {"connected": {"amount": "16.740", "unit": "kVA"}},
                "second_reader_reasons": ["printed_totals_disagree_with_rows"],
            }

    path = export_copy(tmp_path, drop)
    result = run("oracle-panel-rows", request(export_directory=path, purpose="transcription"))
    assert result.status == "completed"
    assert result.data["calculation_status"] == "held"
    assert result.data["panel_schedule_loads_input"] is None
    assert any("missing" in hold and "7, 9, 11" in hold for hold in result.data["calculation_holds"])
    transcript = result.data["panel_transcription"]
    assert [row["circuit_number"] for row in transcript["rows"]] == [1, 2, 3, 4, 5, 6, 8]
    if footer_flag:
        assert transcript["printed_summary"]["connected"]["amount"] == "16.740"
    refused(run("oracle-panel-rows", request(export_directory=path)), "missing", "7, 9, 11")


@pytest.mark.parametrize(("numbers", "reason"), [
    ([1, 2, 3, 5, 6, 7, 8, 9, 11], "unexpected position 4"),
    ([1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 11], "missing position 11"),
    ("1,2,3", "unreadable"),
])
def test_agreed_roster_checks_physical_positions_including_confirmed_spares(tmp_path, numbers, reason):
    def edit(_, document):
        document["ELECTRICAL"]["PANELS"][0]["raster_panel_read"] = {"status": "agreed", "circuit_numbers": numbers}

    refused(run("oracle-panel-rows", request(export_directory=export_copy(tmp_path, edit))), reason)


def test_a_named_row_with_no_load_refuses_until_confirmed_on_the_sheet():
    message = refused(run("oracle-panel-rows", request(confirmed_no_load_circuits=[])), "ckt 4 (SPARE)",
                      "confirmed_no_load_circuits")
    assert "SALES LTG" not in message


def test_missing_load_is_never_invented(tmp_path):
    def drop(circuits, _):
        circuit(circuits, 1)["phase_loads"] = {"A": None, "B": None, "C": None}
    message = refused(run("oracle-panel-rows", request(export_directory=export_copy(tmp_path, drop))),
                      "ckt 1 (SALES LTG) has no phase load")
    assert "1800" not in message


def test_agreed_roster_cannot_hide_an_unnamed_load_with_unverified_text(tmp_path):
    def edit(circuits, document):
        panel = document["ELECTRICAL"]["PANELS"][0]
        panel["raster_panel_read"] = {"status": "agreed", "circuit_numbers": [c["circuit_number"] for c in circuits]}
        circuit(circuits, 1).update(load_name=None, load_name_raw="", load_name_norm="",
                                    phase_loads=dict.fromkeys("ABC"), unverified_load_raw="1800")

    path = export_copy(tmp_path, edit)
    result = run("oracle-panel-rows", request(export_directory=path, purpose="transcription"))
    assert result.data["calculation_status"] == "held"
    assert result.data["panel_schedule_loads_input"] is None
    rows = result.data["panel_transcription"]["rows"]
    assert len(rows) == 10 and rows[0]["unverified_load_raw"] == "1800"
    assert rows[0]["phase_loads"] == dict.fromkeys("ABC")
    assert len(result.data["calculation_holds"]) == 1
    refused(run("oracle-panel-rows", request(export_directory=path)), "ckt 1", "no phase load")


@pytest.mark.parametrize(("field", "value"), [
    ("trip", 20), ("poles", 1), ("trip_raw", "20 A"), ("poles_raw", "1"), ("load_classification", "L"),
    ("unverified_load_raw", "1800"), ("load_value_raw", "1800"), ("load_value", 1800),
])
def test_unnamed_position_with_evidence_is_not_a_blank_space(tmp_path, field, value):
    def edit(circuits, _):
        circuit(circuits, 6)[field] = value

    path = export_copy(tmp_path, edit)
    refused(run("oracle-panel-rows", request(export_directory=path)), "ckt 6", "no phase load")


def test_targeted_no_load_confirmation_and_blank_dashed_position_can_still_be_omitted(tmp_path):
    def edit(circuits, _):
        circuit(circuits, 6).update(trip=20, poles=1)
        circuit(circuits, 8).update(trip_raw="—", poles_raw="-")

    path = export_copy(tmp_path, edit)
    result = run("oracle-panel-rows", request(export_directory=path, confirmed_no_load_circuits=["4", "6"]))
    assert result.data["calculation_status"] == "ready_for_marks"
    rows = result.data["panel_schedule_loads_input"]["panel_circuits"]
    assert [row["circuit_number"] for row in rows] == ["1", "2", "3,5", "7,9,11"]


def test_missing_poles_unreadable_value_and_broken_chain_refuse(tmp_path):
    def damage(circuits, _):
        circuit(circuits, 1)["poles"] = None
        circuit(circuits, 2)["phase_loads"]["B"] = "1.4 kVA"
        circuits.remove(circuit(circuits, 11))
    refused(run("oracle-panel-rows", request(export_directory=export_copy(tmp_path, damage))),
            "ckt 1 (SALES LTG) has no pole count", "ckt 2 phase B reads '1.4 kVA'",
            "ckt 7 is 3-pole but the export links 2")


def add_confirmed_space(circuits, document, breaker_mark="-"):
    panel = document["ELECTRICAL"]["PANELS"][0]
    panel["raster_panel_read"] = {"status": "agreed", "circuit_numbers": [c["circuit_number"] for c in circuits] + [10]}
    space = {
        "circuit_number": 10, "circuit_number_raw": "10", "load_name": "SPACE", "load_name_raw": "SPACE",
        "poles": None, "poles_raw": breaker_mark, "trip": None, "trip_raw": breaker_mark,
        "source": "crop_vision", "source_text": "crop_vision", "raster_circuit_membership": True,
        "phase_loads": {"A": None, "B": None, "C": "0.00"},
        "phase_load_cells": {"A": "", "B": "", "C": "0.00"},
        "phase_load_status": {"A": "blank", "B": "blank", "C": "printed"},
    }
    circuits.append(space)
    return space


@pytest.mark.parametrize("breaker_mark", ["-", "—", None])
def test_confirmed_empty_space_keeps_its_printed_zero_without_adding_load(tmp_path, breaker_mark):
    def add(circuits, document):
        add_confirmed_space(circuits, document, breaker_mark)

    result = run("oracle-panel-rows", request(export_directory=export_copy(tmp_path, add)))
    assert result.status == "completed", result.errors
    skeleton = result.data["panel_schedule_loads_input"]
    rows = skeleton["panel_circuits"]
    empty = rows[-1]
    bits = {"circuit_number": "10", "load_name": "SPACE", "poles": None, "trip": None,
            "phase_c": "0.00", "poles_printed": breaker_mark, "trip_printed": breaker_mark}
    assert empty == dict(bits, source=empty["source"], empty_position=True,
                         continuous=None, nonlinear=None, demand_category=None)
    assert "E-601" in empty["source"] and "ckt 10" in empty["source"]
    shown = r"\-" if breaker_mark == "-" else breaker_mark or ""
    assert rf"| 10 | SPACE | {shown} | {shown} |  |  | 0\.00 |" in result.data["markdown"]
    assert result.data["record"]["rows_copied"] == len(rows) == 5

    marks = {row["circuit_number"]: row for row in PANEL_EXAMPLE["panel_circuits"]}
    for row in rows[:-1]:
        for key in ("continuous", "nonlinear", "demand_category"):
            row[key] = marks[row["circuit_number"]][key]
    filled = dict(skeleton, nec_edition=2023, line_to_line_voltage_v="208", line_to_neutral_voltage_v="120",
                  system_basis="ABC four-wire wye")
    answer = ohmni_calc.run("panel-schedule-loads", filled).answer
    assert answer.pop("empty_panel_positions") == [dict(bits, source=empty["source"])]
    assert answer == ohmni_calc.run("panel-schedule-loads", dict(filled, panel_circuits=rows[:-1])).answer


@pytest.mark.parametrize("changes", [
    {"load_name": "PUMP", "load_name_raw": "PUMP"},
    {"load_name_raw": "EQUIPMENT"},
    {"poles": 2},
    {"poles_raw": "1"},
    {"trip": 20},
    {"trip_raw": "20 A"},
    {"phase_loads": {"A": None, "B": None, "C": "1"}},
    {"phase_load_cells": {"A": "", "B": "", "C": "1"}},
    {"phase_load_status": {"A": "unknown", "B": "blank", "C": "printed"}},
    {"phase_load_cells": {"A": "", "B": None, "C": "0.00"}},
    {"review_flags": [{"field": "poles", "reason": "raster_reads_disagree"}]},
    {"arbitration_flags": [{"field": "trip", "reason": "disagreement"}]},
    {"source_text": "inferred"},
    {"raster_circuit_membership": False},
    {"circuit_number_raw": "8"},
    {"phase_load_unit": "kVA"},
    {"printed_span": [10, 12]},
    {"continuation_state": "continuation", "continuation_of": 2},
])
def test_zero_space_with_missing_or_conflicting_evidence_still_refuses(tmp_path, changes):
    def add(circuits, document):
        add_confirmed_space(circuits, document).update(changes)

    refused(run("oracle-panel-rows", request(export_directory=export_copy(tmp_path, add))), "ckt 10")


@pytest.mark.parametrize("changes", [
    {"poles": 1}, {"poles_printed": "1"}, {"load_name": "PUMP"}, {"phase_a": "5"},
    {"phase_c": None}, {"phase_b": False}, {"source": None}, {"circuit_number": "6,8"},
])
def test_study_revalidates_empty_space_rows(changes):
    row = {"circuit_number": "6", "load_name": "SPACE", "empty_position": True, "phase_c": "0",
           "poles": None, "trip": None, "source": "Fictional sheet E-601, panel LP, ckt 6"}
    row.update(changes)
    filled = dict(PANEL_EXAMPLE, panel_circuits=[*PANEL_EXAMPLE["panel_circuits"], row])
    with pytest.raises(ValueError, match=r"ckt (6|6,8)"):
        ohmni_calc.run("panel-schedule-loads", filled)


def test_a_phase_printed_twice_across_poles_refuses(tmp_path):
    def twice(circuits, _):
        circuit(circuits, 5)["phase_loads"] = {"A": None, "B": None, "C": "2250"}
    refused(run("oracle-panel-rows", request(export_directory=export_copy(tmp_path, twice))),
            "ckt 3 prints a load on phase C twice")


def test_critical_flags_hold_study_but_transcription_keeps_them(tmp_path):
    def flag(circuits, _):
        circuit(circuits, 1)["arbitration_flags"] = [{"field": "load_name", "reason": "disagreement",
                                                       "model": "SOMETHING ELSE"}]
    export = export_copy(tmp_path, flag)
    refused(run("oracle-panel-rows", request(export_directory=export)), "unresolved source evidence")
    result = run("oracle-panel-rows", request(export_directory=export, purpose="transcription"))
    assert result.status == "completed"
    assert result.data["calculation_status"] == "held"
    assert result.data["panel_schedule_loads_input"] is None
    assert result.data["panel_transcription"]["rows"][0]["arbitration_flags"][0]["model"] == "SOMETHING ELSE"
    notes = " ".join(result.data["to_confirm"])
    assert "ckt 1: Oracle flagged it (load_name disagreement)" in notes
    assert "unit_not_proven" not in notes and "SOMETHING ELSE" not in notes


def test_aggregate_totals_keep_printed_quantity_and_are_never_branch_loads(tmp_path):
    def aggregate(circuits, document):
        panel = document["ELECTRICAL"]["PANELS"][0]
        panel["printed_panel_details"] = {
            "phase_column_status": "absent", "roster_status": "agreed",
            "summary": {"connected_load": {"status": "printed", "label": "CONNECTED LOAD", "amount": "52.50",
                                          "unit": "kVA"}},
        }
        for row in circuits:
            row.pop("phase_loads", None)
        circuits[0]["load_value_raw"] = "11.25"

    export = export_copy(tmp_path, aggregate)
    refused(run("oracle-panel-rows", request(export_directory=export)), "no printed branch phase columns")
    result = run("oracle-panel-rows", request(export_directory=export, purpose="transcription",
                                             phase_load_unit=None, phase_load_unit_source=None))
    assert result.status == "completed"
    assert result.data["calculation_status"] == "aggregate_only"
    assert result.data["panel_schedule_loads_input"] is None
    transcription = result.data["panel_transcription"]
    assert transcription["printed_summary"]["connected_load"]["amount"] == "52.50"
    assert transcription["schedule_kind"] == "aggregate_only"
    assert len(transcription["rows"]) == 10 and all("phase_loads" not in row for row in transcription["rows"])
    assert transcription["rows"][0]["load_value_raw"] == "11.25"
    assert r"11\.25" in result.data["markdown"]


def test_same_sheet_versions_require_an_occurrence_and_repeat_positions_stay_separate(tmp_path):
    def variants(circuits, document):
        first = document["ELECTRICAL"]["PANELS"][0]
        first.update(panel_occurrence_id="raster-first", source_bbox=[0.1, 0.1, 0.3, 0.4])
        second = copy.deepcopy(first)
        second.update(panel_occurrence_id="raster-second", source_bbox=[0.4, 0.1, 0.7, 0.4],
                      circuit_address_status="non_unique_printed_labels")
        second["circuits"][:2] = [
            dict(c, circuit_number=1, circuit_number_raw="1", circuit_position_id=f"raster-second:left:{i}",
                 printed_side="left", printed_row_index=i, load_name=f"RECEPTACLE {i}")
            for i, c in enumerate(circuits[:2], 1)
        ]
        document["ELECTRICAL"]["PANELS"].append(second)

    export = export_copy(tmp_path, variants)
    refused(run("oracle-panel-rows", request(export_directory=export)), "raster-first", "raster-second")
    first = run("oracle-panel-rows", request(export_directory=export, panel_occurrence_id="raster-first",
                                            purpose="transcription"))
    assert first.data["calculation_status"] == "held"
    assert any("Same-name versions" in hold for hold in first.data["calculation_holds"])
    second = run("oracle-panel-rows", request(export_directory=export, panel_occurrence_id="raster-second",
                                             purpose="transcription"))
    rows = second.data["panel_transcription"]["rows"]
    assert [row["circuit_number_raw"] for row in rows[:2]] == ["1", "1"]
    assert [row["circuit_position_id"] for row in rows[:2]] == ["raster-second:left:1", "raster-second:left:2"]
    assert second.data["panel_schedule_loads_input"] is None
    assert any("labels repeat" in hold for hold in second.data["calculation_holds"])


@pytest.mark.parametrize("name, zero", [("SPARE", True), ("SPACE", False)])
def test_confirmed_zero_spare_and_dashed_space_stay_in_transcription(tmp_path, name, zero):
    def add(circuits, document):
        row = add_confirmed_space(circuits, document)
        row.update(load_name=name, load_name_raw=name)
        if not zero:
            row["phase_loads"]["C"] = None
            row["phase_load_cells"]["C"] = "-"
            row["phase_load_status"]["C"] = "mark"

    result = run("oracle-panel-rows", request(export_directory=export_copy(tmp_path, add), purpose="transcription"))
    assert result.status == "completed"
    assert result.data["calculation_status"] == "ready_for_marks"
    assert result.data["panel_transcription"]["rows"][-1]["phase_load_cells"]["C"] == ("0.00" if zero else "-")
    assert not any(row["circuit_number"] == "10" for row in result.data["panel_schedule_loads_input"]["panel_circuits"])


@pytest.mark.parametrize("bad_phase", [False, True])
def test_non_load_main_requires_confirmed_role_span_and_dashes(tmp_path, bad_phase):
    def add(circuits, document):
        row = add_confirmed_space(circuits, document)
        row.update(load_name="MAIN CIRCUIT BREAKER", load_name_raw="MAIN CIRCUIT BREAKER", poles=1, poles_raw="1",
                   printed_span=[10], row_role="main_breaker", row_role_source="paired_source_cells",
                   printed_cell_recovery={"row_role": "paired_literal"})
        row["phase_load_status"]["C"] = "printed" if bad_phase else "mark"
        row["phase_load_cells"]["C"] = "9" if bad_phase else "-"
        row["phase_loads"]["C"] = "9" if bad_phase else None

    result = run("oracle-panel-rows", request(export_directory=export_copy(tmp_path, add), purpose="transcription"))
    assert result.status == "completed"
    assert result.data["panel_transcription"]["rows"][-1]["row_role"] == "main_breaker"
    if bad_phase:
        assert result.data["panel_schedule_loads_input"] is None
        assert any("main breaker" in hold for hold in result.data["calculation_holds"])
    else:
        assert result.data["calculation_status"] == "ready_for_marks"
        assert not any(row["circuit_number"] == "10" for row in result.data["panel_schedule_loads_input"]["panel_circuits"])


@pytest.mark.parametrize("positive", [False, True])
def test_literal_one_pole_repeat_stays_separate_without_guessing_breaker_topology(tmp_path, positive):
    def add(circuits, document):
        row = add_confirmed_space(circuits, document)
        anchor = circuit(circuits, 2)
        confirm_position(anchor, side="right")
        anchor["poles_raw"] = "1"
        row.update(load_name="RECEPTACLE", load_name_raw="RECEPTACLE", poles_raw='"', trip_raw='"', printed_side="right",
                   review_flags=[{"field": "continuation_state", "reason": "printed_breaker_link_unresolved"}],
                   repeat_source={"circuit_number": 2, "side": "right", "fields": ["poles", "trip"],
                                  "values": {"poles": "1", "trip": "20 A"}, "binding": "paired_source_cells"})
        if positive:
            row["phase_load_cells"]["C"] = row["phase_loads"]["C"] = "12"
            row["poles"] = 1  # The inferred numeric projection cannot upgrade a ditto to a separate breaker.

    result = run("oracle-panel-rows", request(export_directory=export_copy(tmp_path, add), purpose="transcription"))
    assert result.status == "completed"
    row = result.data["panel_transcription"]["rows"][-1]
    assert row["repeat_source"]["circuit_number"] == 2 and row["poles_raw"] == '"'
    assert row.get("continuation_of") is None
    skeleton = result.data["panel_schedule_loads_input"]
    if positive:
        assert skeleton is None
        assert any("multi-pole relationship" in issue for issue in result.data["calculation_holds"])
    else:
        assert not any(row["circuit_number"] == "10" for row in skeleton["panel_circuits"])


def confirm_position(row, *, side="left"):
    row.update(source="crop_vision", source_text="crop_vision", raster_circuit_membership=True,
               circuit_number_raw=str(row["circuit_number"]), printed_side=side)
    loads = row["phase_loads"]
    row["phase_load_cells"] = {p: loads.get(p) or "" for p in "ABC"}
    row["phase_load_status"] = {p: "printed" if loads.get(p) is not None else "blank" for p in "ABC"}


@pytest.mark.parametrize("variant", ["unused_continuation", "optional_trip", "contradictory_cell", "all_zero", "reserved"])
def test_paired_group_keeps_math_separate_from_unused_unresolved_cells(tmp_path, variant):
    def edit(circuits, document):
        panel = document["ELECTRICAL"]["PANELS"][0]
        panel["raster_panel_read"] = {"status": "agreed", "circuit_numbers": [c["circuit_number"] for c in circuits]}
        lead, member = circuit(circuits, 3), circuit(circuits, 5)
        if variant in ("all_zero", "reserved"):
            lead["phase_loads"]["C"] = "0"
            member["phase_loads"]["A"] = "0"
        if variant == "all_zero":
            lead.update(load_name=None, load_name_raw="",
                        review_flags=[{"field": "load_name", "reason": "raster_reads_disagree"}])
        elif variant == "reserved":
            lead.update(load_name="SPACE", load_name_raw="SPACE", trip=None, trip_raw="-")
        for row in (lead, member):
            confirm_position(row)
            row["printed_breaker_source"] = "paired_raster"
        lead["printed_span"] = [3, 5]
        lead["poles_raw"] = "2"
        member["trip_raw"] = "20 A" if variant == "contradictory_cell" else '"'
        member["review_flags"] = [] if variant == "reserved" else [{"field": "trip", "reason": "raster_reads_disagree"}]
        if variant == "optional_trip":
            lead["review_flags"] = [{"field": "trip", "reason": "raster_reads_disagree"}]

    result = run("oracle-panel-rows", request(export_directory=export_copy(tmp_path, edit), purpose="transcription"))
    assert result.status == "completed"
    if variant != "reserved":
        assert any("raster_reads_disagree" in note for note in result.data["to_confirm"])
    skeleton = result.data["panel_schedule_loads_input"]
    if variant == "contradictory_cell":
        assert skeleton is None and result.data["calculation_status"] == "held"
        return
    assert result.data["calculation_status"] == "ready_for_marks"
    copied = {row["circuit_number"]: row for row in skeleton["panel_circuits"]}
    if variant in ("all_zero", "reserved"):
        assert "3,5" not in copied
        if variant == "reserved":
            assert any(row.get("printed_span") == [3, 5] for row in result.data["panel_transcription"]["rows"])
            assert any("printed SPACE positions for a 2-pole device" in note for note in result.data["to_confirm"])
    elif variant == "optional_trip":
        assert copied["3,5"]["trip"] is None
    else:
        assert copied["3,5"]["trip"] == "30"


def test_printed_footer_review_does_not_block_or_replace_branch_rows(tmp_path):
    def edit(_, document):
        panel = document["ELECTRICAL"]["PANELS"][0]
        panel["printed_panel_details"] = {"phase_column_status": "printed", "summary": {"phase_a": {"amount": "990"}},
                                          "second_reader_reasons": ["printed_totals_disagree_with_rows"]}

    result = run("oracle-panel-rows", request(export_directory=export_copy(tmp_path, edit), purpose="transcription"))
    assert result.data["calculation_status"] == "ready_for_marks"
    assert result.data["panel_transcription"]["printed_summary"]["phase_a"]["amount"] == "990"
    assert result.data["panel_schedule_loads_input"]["panel_circuits"][0]["phase_a"] == "1800"
    assert any("printed-total comparison" in note for note in result.data["to_confirm"])


def test_unit_and_its_source_are_required():
    for missing in ("phase_load_unit", "phase_load_unit_source"):
        bare = request()
        del bare[missing]
        assert run("oracle-panel-rows", bare).status == "invalid_input"
    assert run("oracle-panel-rows", request(phase_load_unit="W")).status == "invalid_input"


def test_unknown_panel_wrong_folder_and_ambiguous_panel_refuse(tmp_path):
    refused(run("oracle-panel-rows", request(panel_name="LQ")), "Panel LQ on sheet E-601 is not in this export",
            "Panels it read: LP")
    empty = tmp_path / "empty"
    empty.mkdir()
    assert "does not look like an Ohmni Oracle export" in run(
        "oracle-panel-rows", request(export_directory=str(empty))).errors[0].message
    def second_sheet(_, document):
        pass
    folder = Path(export_copy(tmp_path, second_sheet))
    duplicate = folder / "sheets" / "Electrical" / "e602" / "e602_structured.json"
    duplicate.parent.mkdir(parents=True)
    duplicate.write_text(SHEET.read_text(encoding="utf-8").replace("E-601", "E-602"), encoding="utf-8")
    refused(run("oracle-panel-rows", request(export_directory=str(folder), sheet_number=None)),
            "Panel LP appears 2 times", "sheet E-601", "sheet E-602")
    picked = run("oracle-panel-rows", request(export_directory=str(folder), sheet_number="e-602"))
    assert picked.status == "completed" and picked.data["record"]["sheet_number"] == "E-602"
    picked = run("oracle-panel-rows", request(export_directory=str(folder), sheet_number=None,
                                            source_file=duplicate.relative_to(folder).as_posix()))
    assert picked.status == "completed" and picked.data["record"]["sheet_number"] == "E-602"
    refused(run("oracle-panel-rows", request(export_directory=str(folder), source_file="../wrong")),
            "selected source file or occurrence")


def test_cli_saves_the_skeleton_beside_its_input(tmp_path, capsys):
    from ohmni_fieldcraft.cli.main import dispatch, parser

    path = tmp_path / "rows.json"
    path.write_text(json.dumps(request()), encoding="utf-8")
    args = parser().parse_args(["calculate", "oracle-panel-rows", "--input", str(path),
                                "--output-directory", str(tmp_path / "saved")])
    assert dispatch(args) == 0
    output = json.loads(capsys.readouterr().out)
    assert {Path(ref).name for ref in output["artifact_refs"]} == {"input.json", "result.json", "sheet.md"}


def test_cli_saves_held_transcription_without_calc_input(tmp_path, capsys):
    from ohmni_fieldcraft.cli.main import dispatch, parser

    def damage(circuits, _):
        circuit(circuits, 1)["poles"] = None

    path = tmp_path / "rows.json"
    path.write_text(json.dumps(request(export_directory=export_copy(tmp_path, damage), purpose="transcription")),
                    encoding="utf-8")
    args = parser().parse_args(["calculate", "oracle-panel-rows", "--input", str(path),
                                "--output-directory", str(tmp_path / "saved")])
    assert dispatch(args) == 0
    output = json.loads(capsys.readouterr().out)
    saved = {Path(ref).name: Path(ref) for ref in output["artifact_refs"]}
    assert saved.keys() == {"input.json", "result.json", "sheet.md"}
    result = json.loads(saved["result.json"].read_text(encoding="utf-8"))
    assert result["panel_schedule_loads_input"] is None
    assert result["calculation_status"] == "held" and len(result["panel_transcription"]["rows"]) == 10
    assert "Calculation held" in saved["sheet.md"].read_text(encoding="utf-8")
