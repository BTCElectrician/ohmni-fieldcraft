"""Zero evidence can omit a group without choosing the meaning of unresolved printed cells."""

import pytest
from test_oracle_panel_rows import circuit, confirm_position, export_copy, request

from ohmni_fieldcraft.services.tools import run


def paired_three_pole(circuits, document, *, positive=False):
    panel = document["ELECTRICAL"]["PANELS"][0]
    panel["raster_panel_read"] = {"status": "agreed", "circuit_numbers": [row["circuit_number"] for row in circuits]}
    group = [circuit(circuits, n) for n in (7, 9, 11)]
    for row in group:
        row["phase_loads"] = {p: ("0" if v is not None else None) for p, v in row["phase_loads"].items()}
        if positive and row is group[0]:
            phase = next(p for p, v in row["phase_loads"].items() if v is not None)
            row["phase_loads"][phase] = "300"
        confirm_position(row)
        row["printed_breaker_source"] = "paired_raster"
    group[0].update(poles_raw="3", printed_span=[7, 9, 11])
    return panel, group


@pytest.mark.parametrize("defect", [None, "positive", "unknown", "missing_bound_source", "disagreement"])
def test_independently_recovered_off_phase_mark_preserves_only_confirmed_zero_group(tmp_path, defect):
    def edit(circuits, document):
        panel, (_, member, last) = paired_three_pole(circuits, document, positive=defect == "positive")
        phase = next(p for p, v in last["phase_loads"].items() if v is not None)
        field = f"phase_{phase.lower()}"
        mark = '""'
        assert member["phase_loads"][phase] is None
        member["phase_load_cells"][phase] = mark
        member["phase_load_status"][phase] = "mark"
        member["printed_cell_recovery"] = {field: "independently_rechecked_literal"}
        if defect == "unknown":
            last["phase_load_status"][phase] = "held"
        panel["raster_panel_observations"] = {
            "independent_cell_adjudication": {"9": {field: {
                "prior": "", "independent": mark, "primary": mark,
                "verifier": "-" if defect == "disagreement" else mark, "verdict": "restored_literal",
            }}},
            "independent_cell_audit_evidence": {
                "source_pdf_sha256": "a" * 64, "independent_observation_sha256": "b" * 64,
                "paired_source_readings_sha256": "c" * 64,
            } if defect != "missing_bound_source" else {},
        }

    data = run("oracle-panel-rows", request(export_directory=export_copy(tmp_path, edit),
                                          purpose="transcription")).data
    assert '""' in circuit(data["panel_transcription"]["rows"], 9)["phase_load_cells"].values()
    if defect:
        assert data["calculation_status"] == "held" and data["panel_schedule_loads_input"] is None
        assert any("unconfirmed or conflicting printed phase" in hold for hold in data["calculation_holds"])
    else:
        assert data["calculation_status"] == "ready_for_marks"
        assert not any(row["circuit_number"] == "7,9,11" for row in data["panel_schedule_loads_input"]["panel_circuits"])
        assert any("printed ditto mark in a separate phase column" in note for note in data["to_confirm"])


@pytest.mark.parametrize("reason", ["independent_printed_cell_unresolved", "printed_description_truncated"])
@pytest.mark.parametrize("positive", [False, True])
def test_disputed_primary_description_only_stays_out_of_proven_zero_group(tmp_path, reason, positive):
    def edit(circuits, document):
        _, (lead, _, _) = paired_three_pole(circuits, document, positive=positive)
        lead["review_flags"] = [{"field": "load_name", "reason": reason}]

    data = run("oracle-panel-rows", request(export_directory=export_copy(tmp_path, edit),
                                          purpose="transcription")).data
    assert any(reason in note for note in data["to_confirm"])
    assert circuit(data["panel_transcription"]["rows"], 7)["review_flags"][0]["reason"] == reason
    if positive:
        assert data["calculation_status"] == "held" and data["panel_schedule_loads_input"] is None
    else:
        assert data["calculation_status"] == "ready_for_marks"
        assert not any(row["circuit_number"] == "7,9,11" for row in data["panel_schedule_loads_input"]["panel_circuits"])
