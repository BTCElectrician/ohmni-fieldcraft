"""Whole-service scope and privately confirmed current ratings; no source lookup."""
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import Field, StrictBool, StrictInt, StrictStr, field_validator, model_validator

from .commercial_feeder import CommercialFeederInput, ServedLoadInventory
from .electrical import CalculationRecord, Number, conductor_count_factor
from .receptacle_demand import NonblankModel


class CommercialServiceInput(NonblankModel):
    scenario_id: StrictStr
    established_office_loads: CommercialFeederInput
    whole_service_inventory: Annotated[list[ServedLoadInventory], Field(max_length=8)]
    whole_service_inventory_source_ref: StrictStr
    whole_service_inventory_and_classified_load_basis_confirmed: StrictBool | None = None
    one_same_voltage_single_phase_ac_office_service_confirmed: StrictBool | None = None
    balanced_three_phase_service_inventory_and_equipment_scope_confirmed: StrictBool | None = None
    service_category: Literal["all_others_23079d"]
    branch_circuit_count: Annotated[StrictInt, Field(ge=0, le=10000)]
    non_dwelling_more_than_two_circuits_category_confirmed: StrictBool | None = None
    supplied_23079d_minimum_a: Number
    service_minimum_source_ref: StrictStr
    selected_2023_service_minimum_confirmed: StrictBool | None = None
    supplied_service_conductor_base_ampacity_a: Number
    service_adjustment_base_ampacity_a: Number
    service_temperature_factor: Number
    service_conductor_count_factor: Number
    service_conductor_ampacity_source_ref: StrictStr
    service_adjustment_source_ref: StrictStr
    same_service_conductor_and_adjustment_scope_confirmed: StrictBool | None = None
    service_terminal_basis_11014c_confirmed: StrictBool | None = None
    supplied_disconnect_rating_a: Number
    supplied_bus_rating_a: Number
    disconnect_rating_source_ref: StrictStr
    bus_rating_source_ref: StrictStr
    equipment_rating_voltage_and_ordinary_use_confirmed: StrictBool | None = None
    parallel_service_conductors_present: StrictBool | None = None
    grounded_conductor_sizing_requested: StrictBool | None = None
    multiple_disconnects_or_special_service_systems_present: StrictBool | None = None
    busway_or_other_unmodeled_capacity_basis_present: StrictBool | None = None
    rely_on_grounded_conductor_exception: StrictBool | None = None
    rely_on_100_percent_assembly_exception: StrictBool | None = None
    edition_adoption_confirmed: StrictBool | None = None

    @field_validator("supplied_23079d_minimum_a", "supplied_service_conductor_base_ampacity_a", "service_adjustment_base_ampacity_a",
                     "service_temperature_factor", "service_conductor_count_factor", "supplied_disconnect_rating_a", "supplied_bus_rating_a")
    @classmethod
    def positive_sources(cls, value: str) -> str:
        if Decimal(value) <= 0:
            raise ValueError("supplied ratings/minimum/factors must be positive")
        return value

    @field_validator("service_conductor_count_factor")
    @classmethod
    def count_factor_not_percentage(cls, value: str) -> str | None:
        return conductor_count_factor(value)

    @model_validator(mode="after")
    def unique_service_inventory(self):
        categories = [item.category for item in self.whole_service_inventory]
        if len(categories) != len(set(categories)):
            raise ValueError("whole-service inventory categories must be unique")
        return self


class CommercialServiceValues(NonblankModel):
    disposition: Literal["withheld_scope_or_source", "ordinary_service_capacity_study_only"]
    reasons: list[StrictStr]
    load_basis_established: StrictBool = False
    system: Literal["single_phase", "balanced_three_phase"] = "single_phase"
    raw_continuous_load_a: StrictStr | None = None
    raw_noncontinuous_load_a: StrictStr | None = None
    continuous_load_a: StrictStr | None = None
    noncontinuous_load_a: StrictStr | None = None
    maximum_load_a: StrictStr | None = None
    maximum_load_kva: StrictStr | None = None
    ordinary_continuous_load_floor_a: StrictStr | None = None
    service_pre_correction_threshold_a: StrictStr | None = None
    service_post_adjustment_threshold_a: StrictStr | None = None
    supplied_service_minimum_a: StrictStr | None = None
    service_base_below_threshold: StrictBool | None = None
    service_adjusted_ampacity_a: StrictStr | None = None
    service_adjusted_below_threshold: StrictBool | None = None
    conservative_equipment_threshold_a: StrictStr | None = None
    disconnect_below_threshold: StrictBool | None = None
    bus_below_threshold: StrictBool | None = None
    limiting_supplied_equipment_rating_a: StrictStr | None = None
    limiting_supplied_equipment_rating_kva: StrictStr | None = None
    supplied_ratings_numerically_adequate: StrictBool | None = None
    separate_feeder_conductor_pass_required: Literal[False] = False
    utility_deliverable_capacity_verified: Literal[False] = False
    protection_grounding_or_installation_approved: Literal[False] = False


class CommercialServiceOutput(NonblankModel):
    values: CommercialServiceValues
    record: CalculationRecord
    markdown: StrictStr
