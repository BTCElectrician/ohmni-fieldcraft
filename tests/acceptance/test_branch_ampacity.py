"""Independent cases for the ordinary 2023 branch comparisons."""

from copy import deepcopy

from ohmni_fieldcraft.services.tools import TOOLS, run


def example():
    return deepcopy(TOOLS["branch-ampacity-2023"].example)


def test_separate_bases_and_unconfirmed_adoption():
    result = run("branch-ampacity-2023", example())
    assert result.status == "completed"
    values = result.data["values"]
    assert values["ordinary_31014_load_floor_a"] == "35"
    assert values["adjusted_maximum_load_requirement_a"] == "30"
    assert values["supplied_31014_ampacity_below_floor"] is True
    assert values["adjusted_ampacity_below_requirement"] is False
    assert values["edition_and_ordinary_path_confirmed_by_inputs"] is False
    assert "Job applicability is not confirmed" in result.data["markdown"]


def test_equal_boundaries_and_no_continuous_load():
    request = example()
    request.update(supplied_31014_ampacity_a="35", supplied_adjusted_ampacity_a="30", edition_adoption_confirmed=True)
    values = run("branch-ampacity-2023", request).data["values"]
    assert values["supplied_31014_ampacity_below_floor"] is False
    assert values["adjusted_ampacity_below_requirement"] is False
    request["continuous_load_a"] = "0"
    values = run("branch-ampacity-2023", request).data["values"]
    assert values["ordinary_31014_load_floor_a"] is None
    assert values["supplied_31014_ampacity_below_floor"] is None


def test_unknown_exception_eligibility_does_not_block_selected_ordinary_path():
    request = example()
    request.update(rely_on_100_percent_exception=None, rely_on_pressure_connector_exception=None)
    assert run("branch-ampacity-2023", request).data["values"]["ordinary_path_supported_by_inputs"] is True


def test_exception_or_missing_scope_withholds_comparisons():
    for update in ({"rely_on_100_percent_exception": True}, {"rely_on_pressure_connector_exception": True},
                   {"special_load_rule": None}, {"special_load_rule": True},
                   {"load_basis_confirmed": False}, {"loads_not_already_continuous_factored_confirmed": None},
                   {"loads_not_already_continuous_factored_confirmed": False}, {"same_conductor_confirmed": False},
                   {"adjustment_scope_confirmed": None}, {"ordinary_path_selected": False}):
        request = example()
        request.update(update)
        values = run("branch-ampacity-2023", request).data["values"]
        assert values["ordinary_path_supported_by_inputs"] is False
        assert values["supplied_31014_ampacity_below_floor"] is None
        assert values["adjusted_ampacity_below_requirement"] is None


def test_no_zero_or_missing_candidate_ampacity():
    request = example()
    request["supplied_31014_ampacity_a"] = "0"
    assert run("branch-ampacity-2023", request).status != "completed"
    request = example()
    del request["supplied_adjusted_ampacity_a"]
    assert run("branch-ampacity-2023", request).status != "completed"


def test_floor_comparison_uses_unrounded_value():
    request = example()
    request.update(continuous_load_a="0.000000000002", noncontinuous_load_a="0",
                   supplied_31014_ampacity_a="0.000000000002", supplied_adjusted_ampacity_a="0.000000000002")
    values = run("branch-ampacity-2023", request).data["values"]
    assert values["ordinary_31014_load_floor_a"] == "0.000000000003"
    assert values["supplied_31014_ampacity_below_floor"] is True
    assert values["adjusted_ampacity_below_requirement"] is False


def test_user_sourced_adjustment_factors_are_applied_without_guessing():
    request = example()
    request.pop("supplied_adjusted_ampacity_a")
    request.update(adjustment_base_ampacity_a="50", temperature_correction_factor="0.8",
                   conductor_count_adjustment_factor="0.8", adjustment_factors_source_ref="fictional factors")
    result = run("branch-ampacity-2023", request)
    assert result.status == "completed"
    assert result.data["values"]["adjusted_ampacity_used_a"] == "32"
    assert result.data["values"]["adjusted_ampacity_below_requirement"] is False
    request["conductor_count_adjustment_factor"] = "0.7"
    assert run("branch-ampacity-2023", request).data["values"]["adjusted_ampacity_below_requirement"] is True
    request["supplied_adjusted_ampacity_a"] = "31"
    assert run("branch-ampacity-2023", request).status != "completed"
    request.pop("supplied_adjusted_ampacity_a")
    request.pop("adjustment_factors_source_ref")
    assert run("branch-ampacity-2023", request).status != "completed"
