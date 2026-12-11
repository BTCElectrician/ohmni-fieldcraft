"""2023 actual-count area study, with private limits and strictly bounded round dimensions."""

from decimal import Decimal
from typing import Annotated, Literal

from pydantic import Field, StrictBool, StrictInt, StrictStr, field_validator, model_validator

from .base import StrictModel, Text
from .electrical import CalculationRecord, Number

Dimension = Annotated[StrictStr, Field(pattern=r"^(?:0|[1-9][0-9]{0,5})(?:\.[0-9]{1,6})?$")]
Count = Annotated[StrictInt, Field(ge=0, le=200)]
CountCategory = Literal["one", "two", "over_two"]


class RoundConductorGroup(StrictModel):
    group_id: Text
    ordinary_insulated_count: Count
    equipment_grounding_count: Count
    bonding_conductor_count: Count
    insulated_outer_diameter_in: Dimension
    dimension_source_ref: Text
    round_insulated_dimension_applicability_confirmed: StrictBool | None = None

    @model_validator(mode="after")
    def complete_group(self):
        if Decimal(self.insulated_outer_diameter_in) <= 0:
            raise ValueError("group diameter must be positive")
        if self.ordinary_insulated_count + self.equipment_grounding_count + self.bonding_conductor_count < 1:
            raise ValueError("each group needs at least one physical entry")
        if not self.group_id.strip() or not self.dimension_source_ref.strip():
            raise ValueError("group ID and dimension source cannot be blank")
        return self


class ConduitFillStudyInput(StrictModel):
    mode: Literal["category_and_geometry_only", "confirmed_limit_comparison"]
    reference_edition: Literal["2023"]
    scenario_id: Text
    raceway_description: Text
    conductor_description: Text
    ordinary_insulated_count: Count
    equipment_grounding_count: Count
    bonding_conductor_count: Count
    geometry_basis: Literal["common_diameter", "grouped_diameters"] = "common_diameter"
    common_insulated_outer_diameter_in: Dimension | None = None
    conductor_groups: Annotated[list[RoundConductorGroup], Field(min_length=1, max_length=200)] | None = None
    all_groups_round_individual_insulated_conductors_confirmed: StrictBool | None = None
    raceway_inner_diameter_in: Dimension
    conductor_dimension_source_ref: Text
    raceway_dimension_source_ref: Text
    inventory_source_ref: Text
    ordinary_actual_count_path_selected: StrictBool
    complete_raceway_system_confirmed: StrictBool | None = None
    all_physical_entries_counted_confirmed: StrictBool | None = None
    identical_round_individual_insulated_conductors_confirmed: StrictBool | None = None
    dimensions_source_basis_confirmed: StrictBool | None = None
    cable_or_bundled_assembly_present: StrictBool | None = None
    nipple_case_present: StrictBool | None = None
    elliptical_or_nonround_present: StrictBool | None = None
    protective_sleeve_only_present: StrictBool | None = None
    bare_or_other_special_conductor_rule_present: StrictBool | None = None
    other_special_fill_rule_present: StrictBool | None = None
    rely_on_maximum_count_rounding: StrictBool | None = None
    supplied_fill_percent: Number | None = None
    supplied_limit_category: CountCategory | None = None
    limit_source_ref: Text | None = None
    selected_limit_lookup_confirmed: StrictBool | None = None
    edition_adoption_confirmed: StrictBool | None = None
    source_refs: Annotated[list[Text], Field(min_length=1, max_length=50)]

    @field_validator("common_insulated_outer_diameter_in", "raceway_inner_diameter_in")
    @classmethod
    def positive_dimension(cls, value: str | None) -> str | None:
        if value is not None and Decimal(value) <= 0:
            raise ValueError("inner and insulated outer diameters must be positive")
        return value

    @field_validator("supplied_fill_percent")
    @classmethod
    def percent_range(cls, value: str | None) -> str | None:
        if value is not None and not 0 < Decimal(value) <= 100:
            raise ValueError("a supplied percentage must be greater than 0 and at most 100")
        return value

    @model_validator(mode="after")
    def complete_source_basis(self):
        if self.geometry_basis == "common_diameter":
            if self.common_insulated_outer_diameter_in is None:
                raise ValueError("common_diameter mode requires its sourced common OD")
            if self.conductor_groups is not None or self.all_groups_round_individual_insulated_conductors_confirmed is not None:
                raise ValueError("group data requires grouped_diameters mode; no supplied groups are ignored")
        else:
            if not self.conductor_groups or self.common_insulated_outer_diameter_in is not None:
                raise ValueError("grouped_diameters requires group inventory and no common OD")
            if len({group.group_id for group in self.conductor_groups}) != len(self.conductor_groups):
                raise ValueError("group IDs must be unique")
            if self.identical_round_individual_insulated_conductors_confirmed is True and len({Decimal(group.insulated_outer_diameter_in) for group in self.conductor_groups}) > 1:
                raise ValueError("mixed diameters cannot also assert identical conductor dimensions")
        total = self.ordinary_insulated_count + self.equipment_grounding_count + self.bonding_conductor_count
        if not 1 <= total <= 200:
            raise ValueError("this study requires 1 through 200 total physical conductor entries")
        for key, value in self.model_dump().items():
            if isinstance(value, str) and not value.strip():
                raise ValueError(f"{key} cannot be blank")
        if any(not value.strip() for value in self.source_refs):
            raise ValueError("source notes cannot be blank")
        supplied = [self.supplied_fill_percent, self.supplied_limit_category, self.limit_source_ref]
        if any(value is not None for value in supplied) and not all(value is not None for value in supplied):
            raise ValueError("a supplied percentage needs its exact count category and source/applicability")
        if self.mode == "category_and_geometry_only" and any(value is not None for value in supplied):
            raise ValueError("choose confirmed_limit_comparison to use a private selected percentage")
        return self


class ConduitFillStudyValues(StrictModel):
    total_physical_conductor_count: StrictInt
    count_category: CountCategory
    occupied_area_in2: StrictStr | None = None
    raceway_area_in2: StrictStr | None = None
    fill_percent: StrictStr | None = None
    individual_fits_inner_diameter: StrictBool | None = None
    supplied_fill_percent: StrictStr | None = None
    within_supplied_percentage: StrictBool | None = None
    disposition: Literal["category_geometry_study_only", "supplied_percentage_study_only", "withheld_unsupported_or_unknown"]
    reasons: list[StrictStr]
    maximum_permitted_count_determined: Literal[False] = False
    code_compliance_determined: Literal[False] = False


class ConduitFillStudyOutput(StrictModel):
    values: ConduitFillStudyValues
    record: CalculationRecord
    markdown: StrictStr
