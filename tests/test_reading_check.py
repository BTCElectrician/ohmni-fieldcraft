"""Fictional transcriptions. No drawing, model call or account is needed."""

import json
from pathlib import Path

import pytest

from ohmni_fieldcraft.cli.main import dispatch, parser
from ohmni_fieldcraft.services.print_checks import PrintReview, run_review
from ohmni_fieldcraft.services.tools import TOOLS, run

TROUGH = {
    "object": "trough", "quantity": "depth", "value": "12", "unit": "in",
    "file": "Practice.pdf", "page": 2, "sheet": "P-2", "revision": "1",
    "location": "Note 3", "phrase": "Trough depth 12 in",
}


def pair(first=TROUGH, **changes):
    return {"question": "How deep is the trough?",
            "target": {"object": "trough", "quantity": "depth", "unit": first["unit"]},
            "first": first, "second": {**first, **changes}}


def compare(*checks):
    body = {"checks": list(checks)}
    result = run("reading-check", body)
    assert result.status == "completed", result.explanation
    assert result.data["record"]["input_snapshot"] == body
    return result.data


def test_registered_example_saves_both_conflicting_transcriptions(tmp_path, capsys):
    example = TOOLS["reading-check"].describe("reading-check")["example"]
    request = tmp_path / "example.json"
    request.write_text(json.dumps(example), encoding="utf-8")
    args = parser().parse_args([
        "calculate", "reading-check", "--input", str(request), "--output-directory", str(tmp_path),
    ])
    assert dispatch(args) == 0
    output = json.loads(capsys.readouterr().out)
    saved = {Path(p).name: Path(p).read_text(encoding="utf-8") for p in output["artifact_refs"]}
    assert json.loads(saved["input.json"]) == example
    assert json.loads(saved["result.json"]) == output["data"]
    assert output["data"]["values"]["status"] == "HOLD"
    assert saved["sheet.md"] == output["data"]["markdown"]
    for fact in ("trough", "12 in", "trap seal", "3 in", "object", "value", "HOLD"):
        assert fact in saved["sheet.md"]


def test_one_hold_cannot_disappear_among_agreements_or_hide_another_discrepancy():
    source = {"file": "Set.pdf", "page": 4, "sheet": "E4", "revision": "A"}
    counts = {
        "question": "How many physical lighting rows?",
        "target": {"object": "Shop lighting", "quantity": "physical rows", "unit": "rows"},
        "first": {**source, "location": "Note 7", "object": "Shop lighting",
                  "quantity": "physical rows", "value": "3", "unit": "rows", "phrase": "3 rows"},
        "second": {**source, "location": "Note 8", "object": "Shop lighting",
                   "quantity": "control groups", "value": "4", "unit": "groups",
                   "phrase": "Control scheme uses 4 groups"},
    }
    load = {
        "question": "What is the scheduled load on LP circuit 7?",
        "target": {"object": "LP-7", "quantity": "load", "unit": "VA"},
        "first": {**source, "location": "Row 7", "object": "LP-7", "quantity": "load",
                  "value": "1000", "unit": "VA", "phrase": "LP-7 1000 VA"},
        "second": {**source, "location": "Row 9", "object": "LP-9", "quantity": "load",
                   "value": "600", "unit": "VA", "phrase": "LP-9 600 VA"},
    }
    data = compare(pair(), counts, load)
    assert data["values"]["status"] == "HOLD"
    findings = data["values"]["checks"]
    assert [row["status"] for row in findings] == ["AGREE", "HOLD", "HOLD"]
    assert "quantity" in findings[1]["reasons"][0]
    assert "object" in findings[2]["reasons"][0]
    assert "location" in findings[2]["reasons"][0]
    assert "600 VA" in data["markdown"] and "1000 VA" in data["markdown"]


@pytest.mark.parametrize("changes", [
    {"object": "trap seal"}, {"quantity": "width"}, {"page": 3}, {"sheet": "P-3"},
    {"file": "Alternate.pdf"}, {"revision": "2"}, {"location": "Note 4"},
    {"phrase": "Trap seal depth 12 in"}, {"unit": "ft", "phrase": "Trough depth 12 ft"},
])
def test_same_number_changed_meaning_or_source_holds(changes):
    finding = compare(pair(**changes))["values"]["checks"][0]
    assert finding["status"] == "HOLD"
    assert next(iter(changes)) in " ".join(finding["reasons"])


@pytest.mark.parametrize("phrase", [
    "112 in", "12.0 in", "0.12 in", "1/12 in", "−12 in", "6 - 12 in", "12 inches",
    "12 in²", "12 in/ft", "12 in / ft", "12 IN", "12", "12 ft (3 in)", "3 in and 12 in",
    "Item-12 in", "12 in3", "12 in-line", "12,000 in",
])
def test_same_unsupported_or_ambiguous_phrase_cannot_validate_both_readings(phrase):
    finding = compare(pair({**TROUGH, "phrase": phrase}))["values"]["checks"][0]
    assert finding["status"] == "HOLD"
    assert len(finding["reasons"]) == 2


@pytest.mark.parametrize("separator", [" ", "\u2009", "\u00a0", ",", "."])
def test_grouped_or_decimal_number_is_not_its_final_digits(separator):
    load = {
        **TROUGH, "object": "LP-7", "quantity": "load", "unit": "VA",
        "value": "600", "phrase": f"Load 1{separator}600 VA",
    }
    result = compare({"question": "What is the load?", "first": load, "second": load,
                      "target": {"object": "LP-7", "quantity": "load", "unit": "VA"}})
    assert result["values"]["status"] == "HOLD"


@pytest.mark.parametrize("value, unit, phrase", [
    ("12", "in", "Trough 12in deep."), ("12", '"', 'Depth 12"'),
    ("12.25", "in", "Depth (12.25 in)"), ("0", "in", "Depth=0 in."),
])
def test_agree_is_limited_to_the_transcriptions_even_if_both_were_wrong(value, unit, phrase):
    data = compare(pair({**TROUGH, "value": value, "unit": unit, "phrase": phrase}))
    assert data["values"]["status"] == "AGREE"
    assert data["record"]["engineering_use_approved"] is False
    assert data["record"]["source_verified"] is False
    assert "Two wrong readings can agree" in data["markdown"]


def test_single_reading_or_unknown_issue_keeps_question_open():
    single = {"question": "Check <note> [link](unsafe)", "first": TROUGH}
    data = compare(single, pair({**TROUGH, "revision": "TBD"}))
    assert [row["status"] for row in data["values"]["checks"]] == ["HOLD", "HOLD"]
    assert "<note>" not in data["markdown"] and "[link](" not in data["markdown"]
    assert "again" in data["markdown"] and "revision" in data["markdown"]


@pytest.mark.parametrize("changes", [
    {"value": 12}, {"value": "-12"}, {"value": "1e2"}, {"value": "NaN"},
    {"unit": "2 in"}, {"page": True}, {"page": "2"}, {"page": 0},
    {"location": "  "}, {"object": ""}, {"phrase": None}, {"approved": True},
])
def test_invalid_readings_do_not_produce_an_agreement(changes):
    result = run("reading-check", {"checks": [pair(**changes)]})
    assert result.status == "invalid_input"
    assert result.errors[0].field == f"checks.0.second.{next(iter(changes))}"


@pytest.mark.parametrize("reading, expected", [
    (pair(), "completed"),
    (pair(object="trap seal", value="3", phrase="Trap seal depth 3 in"), "incomplete"),
    (pair(location="Note 4"), "conflict"),
    (pair({**TROUGH, "revision": "0"}), "conflict"),
])
def test_print_review_respects_the_result_of_the_comparison(reading, expected):
    source = {"document": "Practice.pdf", "sheet": "P-2", "revision": "1"}
    review = PrintReview.model_validate({
        "sheets": [{**source, "state": "current"}],
        "checks": [{
            "label": "Trough check", "calculator": "reading-check", "basis": "printed",
            "recheck": "Separate practice transcriptions", "inputs": {"checks": [reading]},
            "sources": [{**source, "locator": "p. 2, Note 3"}],
        }],
    })
    result = run_review(review)
    assert result["status"] == expected
    assert result["release_authorized"] is False


@pytest.mark.parametrize("field, wrong", [
    ("object", "trap seal"), ("quantity", "width"), ("unit", "ft"),
])
def test_identical_readings_of_the_wrong_target_are_held(field, wrong):
    same = pair()
    for key in ("first", "second"):
        same[key] = {**same[key], field: wrong, "phrase": "12 ft" if field == "unit" else "12 in"}
    data = compare(same)
    assert data["values"]["status"] == "HOLD"
    assert f"requested {field}" in data["markdown"]


def test_missing_target_blocks_matching_numbers_and_target_cannot_supply_an_answer():
    same = pair()
    del same["target"]
    assert compare(same)["values"]["status"] == "HOLD"
    same["target"] = {**pair()["target"], "value": "12"}
    assert run("reading-check", {"checks": [same]}).status == "invalid_input"
