"""Code selects a count category; canonical conduit geometry owns every area/comparison formula."""

from decimal import Decimal

from ohmni_fieldcraft.calculations.visual import conduit_values
from ohmni_fieldcraft.contracts.conduit_fill_study import (
    ConduitFillStudyInput,
    ConduitFillStudyValues,
    CountCategory,
)


def count_category(count: int) -> CountCategory:
    if count < 1:
        raise ValueError("a positive physical conductor count is required")
    return "one" if count == 1 else "two" if count == 2 else "over_two"


def screen_reasons(request: ConduitFillStudyInput, category: CountCategory) -> list[str]:
    reasons = []
    if request.ordinary_actual_count_path_selected is not True:
        reasons.append("The ordinary actual-count area path was not selected.")
    for field, label in [("complete_raceway_system_confirmed", "Complete conduit/tubing system"),
                         ("all_physical_entries_counted_confirmed", "All physical ordinary, neutral/spare, grounding and bonding entries are counted without duplication"),
                         ("dimensions_source_basis_confirmed", "Applicable insulated outer diameter basis and raceway inner diameter")]:
        if getattr(request, field) is not True:
            reasons.append(f"{label} is not confirmed.")
    if request.geometry_basis == "common_diameter":
        if request.identical_round_individual_insulated_conductors_confirmed is not True:
            reasons.append("Every installed entry is an identical round individual insulated conductor, including grounds/bonding: not confirmed.")
    else:
        if request.all_groups_round_individual_insulated_conductors_confirmed is not True:
            reasons.append("All groups are round individual insulated conductors: not confirmed.")
        for field in ("ordinary_insulated_count", "equipment_grounding_count", "bonding_conductor_count"):
            if sum(getattr(group, field) for group in request.conductor_groups) != getattr(request, field):
                reasons.append(f"Group inventory does not reconcile supplied total {field}; complete geometry withheld.")
        for group in request.conductor_groups:
            if group.round_insulated_dimension_applicability_confirmed is not True:
                reasons.append(f"Group {group.group_id}: Round insulated OD/source applicability not confirmed.")
    for field, label in [("cable_or_bundled_assembly_present", "Cable or bundled/tied conductor assembly"),
                         ("nipple_case_present", "Nipple case or nipple exception"),
                         ("elliptical_or_nonround_present", "Elliptical/nonround geometry"),
                         ("protective_sleeve_only_present", "Protective sleeve instead of a complete raceway system"),
                         ("bare_or_other_special_conductor_rule_present", "Bare conductor or another special conductor basis"),
                         ("other_special_fill_rule_present", "Other special fill rule/exception")]:
        value = getattr(request, field)
        if value is not False:
            reasons.append(f"{label}: {'unknown' if value is None else 'unsupported in this slice'}.")
    if request.rely_on_maximum_count_rounding is True:
        reasons.append("Chapter 9 Table 1 Note 7 maximum-count rounding is not implemented. No maximum-count or round-up determination is returned.")
    if request.mode == "confirmed_limit_comparison":
        if request.selected_limit_lookup_confirmed is not True:
            reasons.append("The privately looked-up 2023 percentage and selected category are not confirmed.")
        if request.supplied_limit_category is not None and request.supplied_limit_category != category:
            reasons.append(f"The code-selected numeric count category is {category}; the supplied reference category is {request.supplied_limit_category}. Look up and confirm the new applicable row rather than reusing a different count limit.")
    return reasons


def geometry_groups(request: ConduitFillStudyInput) -> list[tuple[int, Decimal]]:
    if request.geometry_basis == "common_diameter":
        count = request.ordinary_insulated_count + request.equipment_grounding_count + request.bonding_conductor_count
        return [(count, Decimal(request.common_insulated_outer_diameter_in))]
    return [(group.ordinary_insulated_count + group.equipment_grounding_count + group.bonding_conductor_count,
             Decimal(group.insulated_outer_diameter_in)) for group in request.conductor_groups]


def calculate(request: ConduitFillStudyInput) -> ConduitFillStudyValues:
    count = request.ordinary_insulated_count + request.equipment_grounding_count + request.bonding_conductor_count
    category = count_category(count)
    reasons = screen_reasons(request, category)
    if reasons:
        return ConduitFillStudyValues(total_physical_conductor_count=count, count_category=category,
                                      disposition="withheld_unsupported_or_unknown", reasons=reasons)
    if request.mode == "confirmed_limit_comparison" and request.supplied_fill_percent is None:
        raise ValueError("the selected comparison requires a privately sourced percentage")
    geometry = conduit_values(Decimal(request.raceway_inner_diameter_in),
                              geometry_groups(request),
                              Decimal(request.supplied_fill_percent) if request.supplied_fill_percent is not None else None)
    return ConduitFillStudyValues(
        total_physical_conductor_count=count, count_category=category,
        occupied_area_in2=geometry["occupied_area_in2"], raceway_area_in2=geometry["raceway_area_in2"],
        fill_percent=geometry["fill_percent"], individual_fits_inner_diameter=geometry["individual_fits_inner_diameter"],
        supplied_fill_percent=request.supplied_fill_percent, within_supplied_percentage=geometry["within_supplied_limit"],
        disposition="supplied_percentage_study_only" if request.mode == "confirmed_limit_comparison" else "category_geometry_study_only",
        reasons=[],
    )
