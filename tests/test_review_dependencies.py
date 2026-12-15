"""A source hold stops its downstream work without hiding unrelated checks."""

import json
from copy import deepcopy
from pathlib import Path

import pytest
from pydantic import ValidationError

from ohmni_fieldcraft.cli.main import dispatch, parser
from ohmni_fieldcraft.services.print_checks import PrintReview, run_review
from ohmni_fieldcraft.services.tools import TOOLS


def example():
    source = {"document": "Practice.pdf", "sheet": "P-2", "revision": "1"}

    def entry(label, calculator, **fields):
        inputs = deepcopy(TOOLS[calculator].example)
        inputs.pop("source_refs", None)
        return {
            "label": label, "calculator": calculator, "basis": "printed",
            "sources": [{**source, "locator": "p. 2, Note 3"}],
            "inputs": inputs, "recheck": "Read original twice.",
            **fields,
        }

    return {
        "sheets": [{**source, "state": "current"}],
        "checks": [
            entry("Depth", "reading-check", next_action="Check which item has this depth."),
            entry("Depth in feet", "unit-convert", depends_on=["Depth"],
                  inputs={"value": "12", "source_unit": "in", "target_unit": "ft"}),
            entry("Volume", "concrete-volume", depends_on=["Depth", "Depth in feet"]),
            entry("Unrelated", "electrical-power"),
        ],
    }


def test_downstream_checks_held_in_saved_packet(tmp_path, capsys):
    request = tmp_path / "in.json"
    data = example()
    request.write_text(json.dumps(data), encoding="utf-8")
    args = parser().parse_args(["review", "--input", str(request),
                                "--output-directory", str(tmp_path / "out")])
    assert dispatch(args) == 3
    result = json.loads(capsys.readouterr().out)
    rows = result["checks"]
    assert [r["status"] for r in rows] == ["incomplete"] * 3 + ["completed"]
    assert all(q["result"] is None for q in rows[1:3])
    assert "Depth (incomplete)" in rows[2]["reason"]
    assert "Depth in feet (incomplete)" in rows[2]["reason"]
    assert not result["release_authorized"]
    files = {Path(path).name: Path(path) for path in result["artifact_refs"]}
    assert "check-01.md" in files and "check-04.md" in files
    assert not {"check-02.md", "check-03.md"} & files.keys()
    assert files["checks.json"].read_bytes() == request.read_bytes()
    index = files["review.md"].read_text(encoding="utf-8")
    assert index.index("Decisions still open") < index.index("Drawing issues")
    assert "Resolve these checks first" in index


def test_resolved_rereading_keeps_explicit_study_inputs():
    data = example()
    pair = data["checks"][0]["inputs"]["checks"][0]
    pair["second"] = deepcopy(pair["first"])
    data["checks"][2]["inputs"]["height_ft"] = "1"
    result = run_review(PrintReview.model_validate(data))
    assert result["status"] == "completed"
    assert result["checks"][2]["inputs"]["height_ft"] == "1"
    assert result["release_authorized"] is False


@pytest.mark.parametrize("required", [["missing"], ["Volume"], ["Depth in feet"],
                                      ["depth"], ["Depth", "Depth"], [" "]])
def test_only_distinct_exact_earlier_labels_can_gate_a_row(required):
    data = example()
    data["checks"][1]["depends_on"] = required
    with pytest.raises(ValidationError):
        PrintReview.model_validate(data)


@pytest.mark.parametrize("basis", ["unsupported", "incomplete", "conflict"])
def test_prior_issue_does_not_replace_an_existing_hold(basis):
    data = example()
    data["checks"][1].update(basis=basis, reason="Check revised note 3.")
    output = run_review(PrintReview.model_validate(data))["checks"]
    assert output[1]["status"] == basis
    assert output[1]["reason"] == "Check revised note 3."
    assert output[2]["result"] is None
    assert "depends_on" not in output[3]


def test_unverified_earlier_source_stops_only_dependents():
    data = example()
    data["checks"][0]["inputs"]["checks"][0]["first"]["revision"] = "0"
    results = run_review(PrintReview.model_validate(data))["checks"]
    assert [r["status"] for r in results] == ["conflict", "incomplete", "incomplete", "completed"]
    assert all(r["result"] is None for r in results[:3])
