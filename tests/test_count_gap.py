import json
from copy import deepcopy
from pathlib import Path

import pytest

from ohmni_fieldcraft.cli.main import dispatch, parser
from ohmni_fieldcraft.services.print_checks import PrintReview, run_review
from ohmni_fieldcraft.services.tools import TOOLS, run


def sample():
    return deepcopy(TOOLS["count-gap"].example)


def test_free_entry_with_clean_home(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("HOME", str(tmp_path))
    request = tmp_path / "sample.json"
    request.write_text(json.dumps(sample()), encoding="utf-8")
    command = parser().parse_args([
        "calculate", "count-gap", "--input", str(request), "--output-directory", str(tmp_path),
    ])
    assert dispatch(command) == 0
    result = json.loads(capsys.readouterr().out)
    values = result["data"]["values"]
    assert values["difference_each"] == 6
    assert values["material_difference_usd"] == "510"
    assert values["labor_difference_hours"] == "3.0"
    assert result["data"]["record"]["saved_estimate_checked"] is False
    assert {Path(p).name for p in result["artifact_refs"]} == {"sheet.md", "result.json", "input.json"}


@pytest.mark.parametrize("field", ["area", "item", "issue", "source"])
def test_different_scope_or_duplicate_source_withholds_money(field):
    data = sample()
    data["estimate"][field] = data["takeoff"][field] if field == "source" else "Different"
    values = run("count-gap", data).data["values"]
    assert values["disposition"] == "withheld"
    assert all(values[k] is None for k in
               ("difference_each", "material_difference_usd", "labor_difference_hours"))


@pytest.mark.parametrize("bad", [None, "", 1.5, True, -2, "6", "2e1", 1_000_000_000])
def test_requires_whole_nonnegative_each_counts(bad):
    data = sample()
    data["takeoff"]["count"] = bad
    assert run("count-gap", data).status == "invalid_input"


@pytest.mark.parametrize("count, difference", [(0, 24), (27, -3), (24, 0)])
def test_signed_quantity_never_defaults_cost(count, difference):
    data = sample()
    del data["material_usd_per_each"]
    data["estimate"]["count"] = count
    values = run("count-gap", data).data["values"]
    assert values["difference_each"] == difference
    assert values["material_difference_usd"] is None
    assert float(values["labor_difference_hours"]) == difference / 2
    assert bool(values["source_conflicts"]) == bool(difference)


def test_count_sources_and_conflict_survive_grouped_review():
    data = sample()
    sources = []
    for name in ("takeoff", "estimate"):
        sources.append({"document": name, "locator": "Room 104", "kind": "record"})
        data[name]["source"] = f"{name}, Room 104"
    row = {"basis": "confirmed", "label": "Fixtures", "calculator": "count-gap",
           "sources": sources, "inputs": data}
    output = run_review(PrintReview.model_validate({"checks": [row]}))
    assert output["status"] == "conflict" and output["checks"][0]["result"] is not None
    data["estimate"]["source"] = "Another estimate"
    again = run_review(PrintReview.model_validate({"checks": [row]}))
    assert again["status"] == "conflict" and again["checks"][0]["result"] is None
