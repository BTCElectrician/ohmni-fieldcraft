"""Check supplied symbol ownership across adjoining views and grouped review holds."""

from copy import deepcopy

import pytest

from ohmni_fieldcraft.services.print_checks import PrintReview, run_review
from ohmni_fieldcraft.services.tools import TOOLS, run

TOOL = "match-line-count"


@pytest.fixture
def job():
    return deepcopy(TOOLS[TOOL].example)


def values(job):
    return run(TOOL, job).data["values"]


@pytest.mark.parametrize("claimed", [0, 1, 2, 3, 14])
def test_the_same_light_on_two_sheets_counts_once(job, claimed):
    job["claimed_each"] = claimed
    v = values(job)
    assert (v["distinct_each"], v["repeated_views"]) == (2, 1)
    assert bool(v["source_conflicts"]) == (claimed != 2)
    assert v["disposition"] == ("matches" if claimed == 2 else "different")
    job["marks"].reverse()
    assert values(job) == v


@pytest.mark.parametrize(
    "error",
    [
        "two owners",
        "unknown",
        "orphan",
        "same locator",
        "same sheet",
        "one sheet",
        "revision",
        "copy",
    ],
)
def test_ambiguous_evidence_never_carries_a_total(job, error):
    own, repeat, other = job["marks"]
    if error == "two owners":
        repeat.update(role="owner", mark_id=" WeSt-1 ")
    if error == "unknown":
        repeat["role"] = "uncertain"
    if error == "orphan":
        job["marks"].remove(own)
    if error == "same locator":
        repeat["source"] = other["source"]
    if error == "same sheet":
        repeat["source"]["sheet"] = " L1 "
    if error == "one sheet":
        job["marks"] = [own]
    if error == "revision":
        other["source"]["revision"] = "A"
    if error == "copy":
        other["source"]["document"] = "Another.pdf"
    v = values(job)
    assert v["disposition"] == "withheld" and v["reasons"]
    assert v["distinct_each"] is None and v["repeated_views"] is None


@pytest.mark.parametrize("change", [{"mark_id": "?"}, {"role": "guess"}, {"source": {}}])
def test_missing_ids_and_bad_inputs(job, change):
    job["marks"][0].update(change)
    assert run(TOOL, job).status == "invalid_input"


@pytest.mark.parametrize("status", ["incomplete", "conflict", "uncited", "completed"])
def test_holds_block_estimate_and_each_mark_needs_a_source(job, status):
    sources = [m["source"].copy() for m in job["marks"]]
    if status == "incomplete":
        job["marks"][1]["role"] = "uncertain"
    if status == "uncited":
        sources.pop()
    if status == "completed":
        job["claimed_each"] = 2
    check = {
        "label": "Light count",
        "calculator": TOOL,
        "basis": "printed",
        "sources": sources,
        "recheck": "Recounted by grid.",
        "inputs": job,
    }
    packet = {
        "sheets": [
            {
                "document": s["document"],
                "sheet": s["sheet"],
                "revision": s["revision"],
                "state": "current",
            }
            for s in sources[:2]
        ],
        "checks": [check, dict(check, label="Carry", depends_on=["Light count"])],
    }
    a, b = run_review(PrintReview.model_validate(packet))["checks"]
    assert a["status"] == ("conflict" if status == "uncited" else status)
    assert b["status"] == ("completed" if status == "completed" else "incomplete")
    if status == "uncited":
        assert a["result"] is None
