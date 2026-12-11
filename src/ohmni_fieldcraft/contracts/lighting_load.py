"""Bounded ordinary 2023 office minimum-lighting component, with private table values."""

from decimal import Decimal
from typing import Literal

from pydantic import StrictBool, StrictStr, field_validator, model_validator

from .base import StrictModel, Text
from .electrical import CalculationRecord, Number


class LightingLoadInput(StrictModel):
    reference_edition: Literal["2023"]
    occupancy_family: Literal["office_type"]
    demand_basis: Literal["entire_component_single_factor"]
    supplied_demand_category: Literal["all_other_occupancies"]
    scenario_id: Text
    occupancy_description: Text
    floor_area_ft2: Number
    supplied_unit_load_va_per_ft2: Number
    supplied_demand_percent: Number
    floor_area_source_ref: Text
    unit_load_source_ref: Text
    demand_source_ref: Text
    ordinary_table_path_selected: StrictBool
    office_classification_confirmed: StrictBool | None = None
    floor_area_2205C_basis_confirmed: StrictBool | None = None
    source_values_and_footnotes_confirmed: StrictBool | None = None
    whole_component_all_other_demand_category_confirmed: StrictBool | None = None
    general_lighting_minimum_component_only_confirmed: StrictBool | None = None
    mixed_or_other_occupancy_present: StrictBool | None = None
    energy_code_alternative_requested: StrictBool | None = None
    tiered_or_exceptional_demand_requested: StrictBool | None = None
    show_window_track_or_special_load_included: StrictBool | None = None
    actual_connected_load_aggregation_requested: StrictBool | None = None
    apply_additional_continuous_multiplier: StrictBool | None = None
    edition_adoption_confirmed: StrictBool | None = None

    @field_validator("floor_area_ft2", "supplied_unit_load_va_per_ft2", "supplied_demand_percent")
    @classmethod
    def positive(cls, value: str) -> str:
        if Decimal(value) <= 0:
            raise ValueError("area, privately supplied unit load and demand percentage must be positive")
        return value

    @field_validator("supplied_demand_percent")
    @classmethod
    def percent_range(cls, value: str) -> str:
        if Decimal(value) > 100:
            raise ValueError("supplied demand percentage must be at most 100")
        return value

    @model_validator(mode="after")
    def meaningful_sources(self):
        for key, value in self.model_dump().items():
            if isinstance(value, str) and not value.strip():
                raise ValueError(f"{key} cannot be blank")
        return self


class LightingLoadValues(StrictModel):
    source_minimum_lighting_va: StrictStr | None = None
    after_supplied_demand_va: StrictStr | None = None
    after_supplied_demand_kva: StrictStr | None = None
    source_continuous_multiplier_already_included: Literal[True] = True
    additional_continuous_multiplier_applied: Literal[False] = False
    ready_as_unfactored_ampacity_input: Literal[False] = False
    unfactored_continuous_split_established_here: Literal[False] = False
    complete_lighting_or_service_sizing: Literal[False] = False
    disposition: Literal["ordinary_office_minimum_study_only", "withheld_unsupported_or_unknown"]
    reasons: list[StrictStr]


class LightingLoadOutput(StrictModel):
    values: LightingLoadValues
    record: CalculationRecord
    markdown: StrictStr
