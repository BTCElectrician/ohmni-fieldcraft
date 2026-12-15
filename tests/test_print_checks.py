import json
from copy import deepcopy
from pathlib import Path

import pytest
from pydantic import ValidationError

from ohmni_fieldcraft.services.print_checks import PrintReview, run_review
from ohmni_fieldcraft.services.tools import TOOLS, run

SOURCE = {
    "kind": "drawing", "document": "fictional-electrical.pdf", "sheet": "E-601", "revision": "2",
    "locator": "Feeder schedule, DP-1 row",
}


def confirmed(calculator, **changes):
    inputs = {**TOOLS[calculator].example, **changes}
    inputs.pop("source_refs", None)
    return {
        "label": f"DP-1 {calculator}", "calculator": calculator, "basis": "confirmed",
        "sources": [SOURCE], "inputs": inputs,
    }


def test_review_keeps_a_valid_study_with_conflicting_and_unknown_studies():
    complete = confirmed("voltage-drop")
    late_revision = {**SOURCE, "revision": "3", "locator": "Feeder schedule, replacement note"}
    conflict = {
        "label": "DP-1 pull route", "calculator": "pulling-tension", "basis": "conflict",
        "sources": [SOURCE, late_revision], "reason": "The revisions show different routes.",
    }
    unknown = {
        "label": "DP-1 equipment fault rating", "calculator": "fault-current", "basis": "incomplete",
        "reason": "Obtain maximum source fault data.",
    }
    unsupported = {**complete, "label": "Unregistered calculation", "calculator": "no-such-study"}
    outside_scope = {
        "label": "Arc-flash labeling", "calculator": "arc-flash-prep", "basis": "unsupported",
        "reason": "Incident energy and labels require a separate study.",
    }
    result = run_review(PrintReview.model_validate({
        "checks": [complete, conflict, unknown, unsupported, outside_scope],
    }))

    assert result["status"] == "conflict"
    assert result["release_authorized"] is False
    one, two, three, four, five = result["checks"]
    assert one["status"] == "completed"
    assert one["inputs"] == complete["inputs"]
    assert one["sources"] == [SOURCE]
    assert one["result"]["data"]["record"]["input_snapshot"] == complete["inputs"]
    assert two["status"] == "conflict"
    assert two["sources"] == [SOURCE, late_revision]
    assert two["result"] is None
    assert three["status"] == "incomplete"
    assert three["reason"] == unknown["reason"]
    assert three["result"] is None
    assert four["status"] == "unsupported"
    assert four["result"]["errors"][0]["code"] == "unknown_tool"
    assert five["status"] == "unsupported"
    assert five["result"] is None
    json.dumps(result, allow_nan=False)


def test_calculator_result_keeps_an_established_failure_and_an_independent_hold():
    check = confirmed("commercial-service-study", service_device_a="90")
    del check["inputs"]["fault"]
    result = run_review(PrintReview.model_validate({"checks": [check]}))
    row = result["checks"][0]

    assert result["status"] == row["status"] == "failed"
    assert "Direct service protection" in row["reason"]
    assert "Available fault current" in row["reason"]
    assert row["result"]["status"] == "completed"
    assert row["result"]["data"]["edition_basis"]["state"] == "hold"
    assert {item["state"] for item in row["result"]["data"]["checks"]} >= {"fail", "hold"}


@pytest.mark.parametrize(("check", "status", "evidence"), [
    (confirmed("conduit-fill"), "incomplete", "circle_packing_ratio"),
    (confirmed("voltage-drop-given-impedance", limit_percent="1", limit_source_ref="Fictional limit"),
     "failed", "Voltage drop exceeds the supplied limit (5.358532185916% versus 1%)"),
    (confirmed("branch-ampacity-2023", supplied_31014_ampacity_a="36"), "incomplete", "Confirm the edition"),
    (confirmed("feeder-ampacity", edition_adoption_confirmed=None), "incomplete", "Confirm that the edition"),
    (confirmed("commercial-feeder-2023", actual_lighting_current_a="0.1"),
     "failed", "below the already-factored minimum-lighting gate"),
    (confirmed("conduit-fill-2023", raceway_inner_diameter_in="0.05"), "failed",
     "Individual conductor does not fit the raceway inner diameter (0.1 in versus 0.05 in)"),
    (confirmed("conduit-fill-picture", allowed_fill_percent="1", rule_source_ref="Fictional limit"),
     "failed", "Raceway fill exceeds the supplied limit (10.264869% versus 1%)"),
])
def test_calculator_output_can_hold_or_fail_a_confirmed_check(check, status, evidence):
    result = run_review(PrintReview.model_validate({"checks": [check]}))
    row = result["checks"][0]

    assert result["status"] == row["status"] == status
    assert evidence in row["reason"]
    assert row["result"]["status"] == "completed"


def test_equipment_rating_comparison_holds_for_unconfirmed_fault_basis():
    check = deepcopy(confirmed("commercial-addition", branch={
        "source_ref": "Fictional equipment schedule", "candidate_interrupting_a": "22000",
    }))
    check["inputs"]["alternatives"][0]["boundaries"][0]["capacity_limit_va"] = "100000"
    result = run_review(PrintReview.model_validate({"checks": [check]}))
    row = result["checks"][0]

    assert result["status"] == row["status"] == "incomplete"
    assert "sourced maximum available fault current" in row["reason"]
    assert row["result"]["data"]["values"]["interrupting_rating_meets_supplied_fault"] is None


def test_failed_phase_comparisons_keep_alternative_feeder_and_phase_identity():
    check = deepcopy(confirmed("commercial-addition"))
    alternative = check["inputs"]["alternatives"][0]
    alternative["label"] = "Motor group A"
    boundary = alternative["boundaries"][0]
    boundary["label"] = "Feeder DP-1"
    boundary["capacity_limit_va"] = "100000"
    boundary["phase_capacity"] = [{
        "phase": phase, "baseline_required_a": "100", "added_required_a": "15",
        "candidate_base_ampacity_a": "105", "candidate_adjusted_ampacity_a": "90",
        "source_ref": "Fictional feeder phase-current schedule",
        "same_conductor_voltage_and_all_required_treatment_confirmed": True,
    } for phase in ("A", "B")]
    row = run_review(PrintReview.model_validate({"checks": [check]}))["checks"][0]

    assert row["status"] == "failed"
    for phase in ("A", "B"):
        assert (f"Motor group A / Feeder DP-1 / Phase {phase} / Conductor ampacity is below "
                "the required phase current (90 A versus 115 A)") in row["reason"]


def test_failed_fault_ratings_describe_each_shortfall():
    check = confirmed("service-protection-2023", interrupting_rating_a="5000", equipment_sccr_a="6000")
    row = run_review(PrintReview.model_validate({"checks": [check]}))["checks"][0]

    assert row["status"] == "failed"
    assert "Device interrupting rating is below available fault current (5000 A versus 18000 A)" in row["reason"]
    assert ("Equipment short-circuit current rating is below available fault current "
            "(6000 A versus 18000 A)") in row["reason"]


def test_local_code_hold_survives_edition_independent_calculator(monkeypatch):
    example = Path(__file__).resolve().parents[1] / "examples/calculations/commerce-city-underground-fill.json"
    job_code = json.loads(example.read_text(encoding="utf-8"))["job_code"]
    del job_code["underground_inspection"]
    check = confirmed("power", job_code=job_code)
    review = PrintReview.model_validate({"checks": [check]})
    actual = run_review(review)["checks"][0]

    assert actual["status"] == "incomplete"
    assert "Overall local code review is open" in actual["reason"]
    assert actual["result"]["status"] == "completed"
    assert actual["result"]["data"]["edition_basis"]["state"] == "hold"
    assert actual["result"]["data"]["unverified_tables"] == []

    # Exercise the adapter boundary separately from the engine's current state assignment.
    alternate = run("power", check["inputs"])
    alternate.data["edition_basis"].update(state="edition_independent", reasons=[])
    alternate.data["checks"] = []
    monkeypatch.setattr("ohmni_fieldcraft.services.print_checks.run", lambda *args: alternate)
    boundary = run_review(review)["checks"][0]

    assert boundary["status"] == "incomplete"
    assert "Overall local code review remains on hold" in boundary["reason"]


def test_review_refuses_calculator_file_paths_and_preserves_unconfirmed_revision(monkeypatch):
    def unexpected(*args, **kwargs):
        pytest.fail("This review must hold these rows before running a calculator.")

    monkeypatch.setattr("ohmni_fieldcraft.services.print_checks.run", unexpected)
    checks = [
        confirmed("oracle-panel-rows", export_directory="private-job"),
        confirmed("load-study", csv_path="private-meter.csv"),
        {**confirmed("power"), "sources": [{**SOURCE, "revision": None}]},
    ]
    rows = run_review(PrintReview.model_validate({"checks": checks}))["checks"]

    assert [row["status"] for row in rows] == ["unsupported", "unsupported", "incomplete"]
    assert all(row["result"] is None for row in rows)
    assert rows[2]["sources"][0]["revision"] is None


def test_nested_csv_and_invalid_calculator_facts_leave_other_studies_intact(monkeypatch):
    def no_csv_reads(*args, **kwargs):
        pytest.fail("Print review must never read a job's CSV file.")

    monkeypatch.setattr("ohmni_calc.calc_load_study._read_csv", no_csv_reads)
    nested_path = {
        "label": "Nested CSV", "calculator": "load-study", "basis": "confirmed",
        "sources": [SOURCE], "inputs": {"meter": {"csv_path": "private-meter.csv"}},
    }
    valid = confirmed("power")
    wrong_value = {**confirmed("power", volts="unknown"), "label": "Bad voltage"}
    result = run_review(PrintReview.model_validate({"checks": [nested_path, wrong_value, valid]}))

    assert result["status"] == "invalid_input"
    nested, invalid, complete = result["checks"]
    assert nested["status"] == invalid["status"] == "invalid_input"
    assert complete["status"] == "completed"
    assert nested["inputs"] == nested_path["inputs"]
    assert invalid["inputs"] == wrong_value["inputs"]


@pytest.mark.parametrize("overrides", [
    {"basis": "probably confirmed"}, {"sources": []}, {"inputs": None}, {"label": "   "},
    {"label": 12}, {"basis": "incomplete"}, {"extra": True},
])
def test_review_validation_refuses_malformed_or_unsubstantiated_checks(overrides):
    with pytest.raises(ValidationError):
        PrintReview.model_validate({"checks": [{**confirmed("power"), **overrides}]})


def test_review_validation_requires_unique_check_labels():
    check = confirmed("power")
    with pytest.raises(ValidationError, match="distinct label"):
        PrintReview.model_validate({"checks": [check, {**check, "label": check["label"].lower()}]})


def test_ambiguous_sheet_revisions_are_held_but_independent_studies_run():
    check = confirmed("power")
    mixed = {**check, "label": "Mixed issues", "sources": [
        SOURCE, {**SOURCE, "document": "bulletin.pdf", "sheet": "e-601", "revision": "3"},
    ]}
    unknown = {**check, "label": "Unidentified issue", "sources": [{**SOURCE, "revision": "Unknown"}]}
    separate = {**check, "label": "Second issue", "sources": [{**SOURCE, "revision": "3"}]}
    output = run_review(PrintReview.model_validate({"checks": [mixed, unknown, check, separate]}))
    assert [c["status"] for c in output["checks"]] == ["conflict", "incomplete", "completed", "completed"]
    assert all(c["result"] is None for c in output["checks"][:2])


def test_saved_check_index_carries_the_engine_warnings():
    from ohmni_fieldcraft.documents.electrical import literal
    from ohmni_fieldcraft.documents.print_checks import review_files

    request = {"checks": [confirmed("voltage-drop")]}
    result = run_review(PrintReview.model_validate(request))
    warnings = result["checks"][0]["result"]["data"]["warnings"]
    assert warnings

    assert literal(warnings[0]) in review_files(json.dumps(request).encode(), result)["review.md"].decode()


def test_unbalanced_application_does_not_infer_loading_from_one_current():
    row = json.loads(Path("examples/print-review/checks.json").read_text())["checks"][1]
    row["inputs"]["application"]["unbalanced_load"] = True
    check = run_review(PrintReview.model_validate({"checks": [row]}))["checks"][0]
    assert check["status"] == "incomplete"
    values = check["result"]["data"]["values"]
    assert float(values["rated_secondary_current_a"]) == pytest.approx(208.18, abs=0.01)
    assert values["loading_percent"] is values["capacity_exceeded"] is values["load"] is None
    assert "one line current" in check["reason"]


def test_withheld_phase_is_visible_alongside_established_total_demand():
    row = deepcopy(confirmed("commercial-addition", branch=None, source_conflicts=[]))
    row["inputs"]["alternatives"][0]["boundaries"][0].update(capacity_limit_va="85000", phase_capacity=[{
        "phase": "A", "baseline_required_a": "30", "delta_basis": "motor_group_delta",
        "candidate_base_ampacity_a": "100", "candidate_adjusted_ampacity_a": "90",
        "source_ref": "Fictional service A",
        "same_conductor_voltage_and_all_required_treatment_confirmed": True,
    }])
    check = run_review(PrintReview.model_validate({"checks": [row]}))["checks"][0]
    assert check["status"] == "incomplete"
    assert "Phase A" in check["reason"] and "withheld" in check["reason"]


def test_total_drop_retains_arithmetic_and_withholds_load_voltage():
    row = confirmed("voltage-drop-given-impedance")
    row["inputs"] = {
        "scenario_id": "VD-1", "system": "single_phase_two_wire", "source_voltage_v": "120",
        "current_a": "60", "one_way_length_ft": "1000", "resistance_ohm_per_1000ft": "1",
        "reactance_ohm_per_1000ft": "0", "power_factor_lagging": "1",
        "impedance_source_ref": "Fictional study row 1",
    }
    check = run_review(PrintReview.model_validate({"checks": [row]}))["checks"][0]
    assert check["status"] == "incomplete"
    assert "load voltage" in check["reason"]
    assert check["result"]["data"]["values"]["estimated_load_voltage_v"] is None


@pytest.mark.parametrize("unknown", ["?", "TBD", "unknown", "N/A"])
def test_unidentified_sheet_never_bypasses_revision_check(unknown):
    row = confirmed("voltage-drop")
    row["sources"] = [{**SOURCE, "sheet": unknown}]
    check = run_review(PrintReview.model_validate({"checks": [row]}))["checks"][0]
    assert check["status"] == "incomplete"
    assert check["result"] is None


def test_printed_study_uses_governing_issue_and_carries_evidence_into_each_sheet():
    from ohmni_fieldcraft.documents.print_checks import review_files

    current = {**SOURCE, "state": "current"}
    del current["locator"], current["kind"]
    old = {**current, "revision": "1", "state": "superseded"}
    fresh = {**confirmed("power"), "basis": "printed", "recheck": "Reread on schedule and compared totals."}
    stale = {**fresh, "label": "Earlier schedule", "sources": [{**SOURCE, "revision": "1"}],
             "next_action": "Verify the revised panel row before pricing."}
    review = PrintReview.model_validate({"sheets": [current, old], "checks": [fresh, stale]})
    result = run_review(review)
    good, bad = result["checks"]
    assert good["status"] == "completed" and bad["status"] == "conflict"
    assert bad["result"] is None and "Rev 2" in bad["reason"]
    files = review_files(review.model_dump_json().encode(), result)
    for name in ("review.md", "check-01.md"):
        assert b"Drawing study only" in files[name] and b"compared totals" in files[name]
    assert b"selected for this study" in files["review.md"] and b"superseded" in files["review.md"]
    assert rb"DP\-1 power" in files["check-01.md"]
    assert b"before pricing" in files["review.md"] and "check-02.md" not in files
    assert files["check-01.md"].endswith(good["result"]["data"]["markdown"].encode())


@pytest.mark.parametrize(("states", "status"), [
    ([], "incomplete"), (["current", "current"], "conflict"), (["unresolved"], "conflict"),
    (["missing"], "incomplete"), (["unreadable"], "incomplete"), (["superseded"], "incomplete"),
    (["current", "superseded"], "conflict"),
])
def test_printed_checks_hold_without_one_readable_issue(states, status):
    sheets = [{"document": SOURCE["document"], "sheet": "E-601", "revision": "2", "state": s} for s in states]
    check = {**confirmed("power"), "basis": "printed", "recheck": "Matched the printed schedule total."}
    row = run_review(PrintReview.model_validate({"checks": [check], "sheets": sheets}))["checks"][0]
    assert row["status"] == status and row["result"] is None


def test_printed_study_needs_a_second_reading_and_a_drawing():
    sheet = {"document": SOURCE["document"], "sheet": "E-601", "revision": "2", "state": "current"}
    row = {**confirmed("power"), "basis": "printed"}
    other = {**row, "label": "record", "recheck": "Read twice.",
             "sources": [{"kind": "record", "document": "Email", "locator": "1"}]}
    result = run_review(PrintReview.model_validate({"checks": [row, other], "sheets": [sheet]}))
    assert all(x["status"] == "incomplete" and x["result"] is None for x in result["checks"])


RECORD = {"kind": "record", "document": "Submittal 26 24 16", "locator": "p. 3, schedule row 1"}
ISSUE = {"document": RECORD["document"], "revision": "2", "state": "current"}


@pytest.mark.parametrize(("sources", "status"), [
    ([RECORD], "completed"),
    ([{**RECORD, "revision": "2"}], "completed"),
    ([{**RECORD, "document": "?"}], "incomplete"),
    ([{**RECORD, "locator": "unknown"}], "incomplete"),
    ([{**RECORD, "revision": "TBD"}], "incomplete"),
    ([{**RECORD, "revision": "1"}, {**RECORD, "revision": "2"}], "conflict"),
    ([{**RECORD, "revision": "1"}, RECORD], "incomplete"),
])
def test_record_without_issue_list_preserves_simple_citations_and_holds_uncertainty(sources, status):
    check = {**confirmed("power"), "sources": sources}
    result = run_review(PrintReview.model_validate({"checks": [check]}))
    assert result["status"] == status
    assert "records" not in result
    assert (result["checks"][0]["result"] is None) == (status != "completed")
    assert result["release_authorized"] is False


@pytest.mark.parametrize("basis", ["confirmed", "printed"])
@pytest.mark.parametrize(("records", "revision", "status"), [
    ([ISSUE], "2", "completed"),
    ([ISSUE, {**ISSUE, "revision": "1", "state": "superseded"}], "2", "completed"),
    ([], "2", "incomplete"),
    ([ISSUE], None, "incomplete"),
    ([ISSUE], "1", "conflict"),
    ([{**ISSUE, "document": "Another record"}], "2", "incomplete"),
    ([{**ISSUE, "state": "unresolved"}], "2", "conflict"),
    ([{**ISSUE, "state": "missing"}], "2", "incomplete"),
    ([{**ISSUE, "state": "unreadable"}], "2", "incomplete"),
    ([ISSUE, {**ISSUE, "revision": "3"}], "2", "conflict"),
    ([ISSUE, {**ISSUE, "state": "superseded"}], "2", "conflict"),
])
def test_record_issue_list_applies_even_with_a_valid_printed_drawing(basis, records, revision, status):
    sheet = {"document": SOURCE["document"], "sheet": "E-601", "revision": "2", "state": "current"}
    check = {**confirmed("power"), "basis": basis, "recheck": "Reread schedule.",
             "sources": [SOURCE, {**RECORD, "revision": revision}]}
    result = run_review(PrintReview.model_validate({"checks": [check], "records": records, "sheets": [sheet]}))
    row = result["checks"][0]
    assert result["records"] == records
    assert row["status"] == status and row["sources"][1]["revision"] == revision
    assert (row["result"] is None) == (status != "completed")
    assert result["release_authorized"] is False


def test_current_record_does_not_replace_drawing_or_grant_approval():
    from ohmni_fieldcraft.documents.print_checks import review_files

    check = {**confirmed("power"), "sources": [{**RECORD, "revision": "2"}]}
    printed = {**check, "basis": "printed", "label": "No print", "recheck": "Read twice."}
    request = {"checks": [check, printed], "records": [ISSUE]}
    original = json.dumps(request, indent=4).encode()
    result = run_review(PrintReview.model_validate(request))
    assert [row["status"] for row in result["checks"]] == ["completed", "incomplete"]
    files = review_files(original, result)
    assert files["checks.json"] == original and json.loads(files["result.json"])["records"] == [ISSUE]
    assert b"selected for this study" in files["review.md"]
    for filename in ("review.md", "check-01.md"):
        assert b"Submittal 26 24 16" in files[filename] and b"approval" in files[filename]


def test_local_inspection_failure_and_protection_hold_both_reach_review():
    job = json.loads(Path("examples/calculations/commerce-city-underground-fill.json").read_text())
    obs = job["job_code"]["underground_inspection"]
    obs["backfill_in_place"] = True
    del obs["protection_provided"], obs["protection_ref"]
    check = {**confirmed("conduit-fill"), "inputs": job}
    row = run_review(PrintReview.model_validate({"checks": [check]}))["checks"][0]
    assert row["status"] == "failed"
    assert "Inspection stage" in row["reason"] and "protection" in row["reason"].lower()


def test_established_addition_does_not_clear_an_unconfirmed_demand_ceiling():
    row = deepcopy(confirmed("commercial-addition"))
    boundary = row["inputs"]["alternatives"][0]["boundaries"][0]
    boundary["capacity_is_independently_established_permissible_demand_confirmed"] = None
    check = run_review(PrintReview.model_validate({"checks": [row]}))["checks"][0]
    assert check["status"] == "incomplete"
    assert "capacity" in check["reason"].lower()
