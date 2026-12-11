"""Sourced connected load and private two-band demand data; no table lookup."""
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import Field, StrictBool, StrictInt, StrictStr, field_validator, model_validator

from .base import StrictModel
from .electrical import CalculationRecord, Number


class NonblankModel(StrictModel):
    @model_validator(mode="after")
    def nonblank(self):
        for key, value in self.model_dump().items():
            if isinstance(value, str) and not value.strip():
                raise ValueError(f"{key} cannot be blank")
        return self


class ReceptacleDemandInput(NonblankModel):
    scenario_id: StrictStr
    edition: Literal["2023"]
    occupancy_path: Literal["nonoffice", "office_22043"] = "nonoffice"
    office_floor_area_ft2: Number | None = None
    supplied_office_floor_va_per_ft2: Number | None = None
    office_floor_area_source_ref: StrictStr | None = None
    office_floor_unit_source_ref: StrictStr | None = None
    whole_office_building_inventory_and_area_confirmed: StrictBool | None = None
    office_gross_floor_area_2205c_basis_confirmed: StrictBool | None = None
    supplied_office_2023_floor_rate_applicability_confirmed: StrictBool | None = None
    office_floor_not_previously_factored_confirmed: StrictBool | None = None
    mixed_occupancy_or_partial_office_scope_present: StrictBool | None = None
    connected_load_basis: Literal["220.14(H)", "220.14(I)"]
    connected_load_mode: Literal["supplied_connected_va", "ordinary_yoke_count"] = "supplied_connected_va"
    connected_load_va: Number | None = None
    ordinary_single_duplex_yoke_count: Annotated[StrictInt, Field(ge=0, le=100000)] | None = None
    supplied_va_per_yoke: Number | None = None
    per_yoke_value_source_ref: StrictStr | None = None
    ordinary_single_duplex_inventory_confirmed: StrictBool | None = None
    supplied_per_yoke_2023_value_and_applicability_confirmed: StrictBool | None = None
    special_or_multi_receptacle_equipment_present: StrictBool | None = None
    fixed_multioutlet_assemblies_present: StrictBool | None = None
    connected_load_source_ref: StrictStr
    supplied_breakpoint_va: Number
    supplied_first_band_percent: Number
    supplied_remainder_percent: Number
    breakpoint_source_ref: StrictStr
    first_factor_source_ref: StrictStr
    remainder_factor_source_ref: StrictStr
    noncontinuous_classification_source_ref: StrictStr
    ordinary_table_220_47_path_selected: StrictBool
    feeder_service_component_only_confirmed: StrictBool | None = None
    connected_basis_independently_established_confirmed: StrictBool | None = None
    supplied_2023_values_and_applicability_confirmed: StrictBool | None = None
    noncontinuous_load_independently_confirmed: StrictBool | None = None
    loads_not_previously_demand_factored_confirmed: StrictBool | None = None
    loads_not_already_continuous_factored_confirmed: StrictBool | None = None
    dwelling_or_hotel_guest_scope_present: StrictBool | None = None
    office_building_scope_present: StrictBool | None = None
    continuous_or_mixed_classification_present: StrictBool | None = None
    specific_equipment_or_other_special_loads_present: StrictBool | None = None
    alternative_table_or_other_demand_treatment_requested: StrictBool | None = None
    other_unmodeled_requirements_present: StrictBool | None = None
    edition_adoption_confirmed: StrictBool | None = None

    @model_validator(mode="after")
    def selected_connected_mode(self):
        count_fields = ("ordinary_single_duplex_yoke_count", "supplied_va_per_yoke", "per_yoke_value_source_ref",
                        "ordinary_single_duplex_inventory_confirmed", "supplied_per_yoke_2023_value_and_applicability_confirmed",
                        "special_or_multi_receptacle_equipment_present", "fixed_multioutlet_assemblies_present")
        if self.connected_load_mode == "supplied_connected_va":
            if self.connected_load_va is None:
                raise ValueError("supplied_connected_va requires the externally established connected load")
            if any(getattr(self, key) is not None for key in count_fields):
                raise ValueError("yoke inputs require ordinary_yoke_count mode; no supplied values are silently ignored")
        else:
            if self.connected_load_basis != "220.14(I)" or self.connected_load_va is not None:
                raise ValueError("ordinary_yoke_count requires220.14(I) and no supplied connected VA")
            if self.ordinary_single_duplex_yoke_count is None or self.supplied_va_per_yoke is None or self.per_yoke_value_source_ref is None:
                raise ValueError("ordinary_yoke_count requires count, private per-yoke VA and its source")
            if Decimal(self.supplied_va_per_yoke) <= 0:
                raise ValueError("private per-yoke VA must be positive")
        return self

    @model_validator(mode="after")
    def selected_office_mode(self):
        office_fields = ("office_floor_area_ft2", "supplied_office_floor_va_per_ft2", "office_floor_area_source_ref",
                         "office_floor_unit_source_ref", "whole_office_building_inventory_and_area_confirmed",
                         "office_gross_floor_area_2205c_basis_confirmed", "supplied_office_2023_floor_rate_applicability_confirmed",
                         "office_floor_not_previously_factored_confirmed", "mixed_occupancy_or_partial_office_scope_present")
        if self.occupancy_path == "nonoffice":
            if any(getattr(self, key) is not None for key in office_fields):
                raise ValueError("office inputs require office_22043 path; no supplied floor data is ignored")
        else:
            if self.connected_load_basis != "220.14(I)":
                raise ValueError("office220.43 requires the220.14(I) basis, not H")
            for key in office_fields[:4]:
                if getattr(self, key) is None:
                    raise ValueError("office220.43 requires privately sourced floor area and unit rate")
            if Decimal(self.office_floor_area_ft2) <= 0 or Decimal(self.supplied_office_floor_va_per_ft2) <= 0:
                raise ValueError("office floor area and supplied unit rate must be positive")
        return self

    @field_validator("supplied_breakpoint_va")
    @classmethod
    def positive_breakpoint(cls, value: str) -> str:
        if Decimal(value) <= 0:
            raise ValueError("the sourced breakpoint must be positive")
        return value

    @field_validator("supplied_first_band_percent", "supplied_remainder_percent")
    @classmethod
    def percentage(cls, value: str) -> str:
        if Decimal(value) > 100:
            raise ValueError("supplied percentage must be between zero and 100")
        return value


class ReceptacleDemandValues(NonblankModel):
    connected_load_va_used: StrictStr | None = None
    connected_load_calculated_from_yokes: StrictBool = False
    first_band_connected_va: StrictStr | None = None
    remainder_connected_va: StrictStr | None = None
    first_band_demand_va: StrictStr | None = None
    remainder_demand_va: StrictStr | None = None
    band_demand_before_office_floor_va: StrictStr | None = None
    office_area_floor_va: StrictStr | None = None
    office_controlling_basis: Literal["band_demand", "area_floor", "equal"] | None = None
    demand_component_va: StrictStr | None = None
    demand_component_kva: StrictStr | None = None
    demand_applied_here: StrictBool
    continuous_multiplier_applied_here: StrictBool = False
    ready_as_unfactored_ampacity_input: StrictBool = False
    independent_downstream_classification_required: StrictBool = True
    complete_feeder_service_sizing: StrictBool = False
    disposition: Literal["component_study_only", "withheld_unsupported_or_unknown"]
    reasons: list[StrictStr]


class ReceptacleDemandOutput(NonblankModel):
    values: ReceptacleDemandValues
    record: CalculationRecord
    markdown: StrictStr
