"""Exact weighted boundaries and vector cancellation for two load classes."""
from copy import deepcopy

import pytest

from ohmni_fieldcraft.services.tools import TOOLS, run

TOOL = "commercial-unbalanced-2023"


def boundary(limit, noncontinuous):
    job = deepcopy(TOOLS[TOOL].example)
    job["phase_harmonic_allowance_a"] = dict.fromkeys("ABC", "0")
    job["neutral_candidate"].update(
        harmonic_allowance_a="0", code_minimum_required_a="0", temperature_factor="1",
        conductor_count_factor="1", base_ampacity_a=limit, adjustment_base_ampacity_a=limit,
    )
    job["loads"] = [
        dict(job["loads"][1], connection="A-N", classification=kind, label=kind, apparent_va=va)
        for kind, va in (("continuous", "3200"), ("noncontinuous", noncontinuous))
    ]
    return job


@pytest.mark.parametrize("limit, noncontinuous", [("60", "3200"), ("80", "5600")])
def test_exact_mixed_class_requirement_at_limit_and_above(limit, noncontinuous):
    job = boundary(limit, noncontinuous)
    # (1.25 x 3200 + 3200 or 5600) / 120 = 60 or 80 exactly.
    result = run(TOOL, job)
    assert result.status == "completed"
    values = result.data["values"]
    assert values["phase_conservative_feeder_floor_a"]["A"] == limit
    assert values["neutral_unreduced_ln_load_bound_a"] == limit
    assert values["neutral_comparison_required_a"] == limit
    assert values["neutral_base_below_requirement"] is False
    assert values["neutral_adjusted_below_requirement"] is False
    job["loads"][0]["apparent_va"] = "3200.01"
    above = run(TOOL, job).data["values"]
    assert above["neutral_comparison_required_a"] == limit + ".000104166667"
    assert above["neutral_base_below_requirement"] is True
    assert above["neutral_adjusted_below_requirement"] is True


def test_smallest_input_increment_must_still_fail():
    values = run(TOOL, boundary("80", "5600.000000000001")).data["values"]
    assert values["neutral_comparison_required_a"] == "80.000000000001"
    assert values["neutral_base_below_requirement"] is True
    assert values["neutral_adjusted_below_requirement"] is True


def test_vector_cancellation_is_kept_within_each_class_only():
    job = boundary("22.5", "1200")
    continuous, other = job["loads"]
    continuous.update(connection="C-N", apparent_va="1200")
    job["loads"].append(dict(other, label="second receptacle", connection="B-N"))
    # Three 10 A, 120-degree vectors cancel. A+B has magnitude 10 A and C separately counts at 12.5 A.
    values = run(TOOL, job).data["values"]
    assert values["neutral_fundamental_current_a"] == "0"
    assert values["neutral_unreduced_ln_load_bound_a"] == "12.5"
    assert values["neutral_comparison_required_a"] == "22.5"
    assert values["neutral_adjusted_below_requirement"] is False
