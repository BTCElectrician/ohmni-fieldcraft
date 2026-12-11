"""Explicit same-voltage office load inventory and an independently confirmed feeder split."""
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import Field, StrictBool, StrictStr, field_validator, model_validator

from .electrical import CalculationRecord, Number
from .feeder_ampacity import FeederAmpacityInput, FeederAmpacityOutput
from .lighting_load import LightingLoadInput, LightingLoadOutput
from .receptacle_demand import NonblankModel, ReceptacleDemandInput, ReceptacleDemandOutput

InventoryCategory = Literal["hvac", "motors", "space_heating", "water_heating", "commercial_kitchen", "evse", "sign_show_window_track", "other_ordinary_equipment"]
INVENTORY_CATEGORIES = ("hvac", "motors", "space_heating", "water_heating", "commercial_kitchen", "evse", "sign_show_window_track", "other_ordinary_equipment")


class ServedLoadInventory(NonblankModel):
    category: InventoryCategory
    status: Literal["not_served", "ordinary_sourced_load", "unknown_or_special"]
    source_ref: StrictStr
    other_load_ids: Annotated[list[StrictStr], Field(max_length=100)] = Field(default_factory=list)


class OrdinaryOtherLoad(NonblankModel):
    load_id: StrictStr
    current_a: Number
    balanced_line_current_scope_confirmed: StrictBool | None = None
    classification: Literal["continuous", "noncontinuous", "unknown"]
    current_and_classification_source_ref: StrictStr
    demand_treatment_source_ref: StrictStr
    ordinary_article220_current_basis_confirmed: StrictBool | None = None
    demand_treatment_established_confirmed: StrictBool | None = None
    already_continuous_factored: StrictBool | None = None
    special_load_rule_applies: StrictBool | None = None


class CommercialFeederInput(NonblankModel):
    scenario_id: StrictStr
    system: Literal["single_phase", "balanced_three_phase"] = "single_phase"
    voltage_basis: Literal["across_single_phase_load", "line_to_line", "line_to_neutral"] = "across_single_phase_load"
    voltage_v: Number
    voltage_and_same_single_phase_ac_scope_source_ref: StrictStr | None = None
    balanced_voltage_and_component_balance_source_ref: StrictStr | None = None
    balanced_three_phase_scope_confirmed: StrictBool | None = None
    actual_lighting_component_balance_and_whole_system_basis_confirmed: StrictBool | None = None
    office_receptacle_whole_system_va_and_balance_confirmed: StrictBool | None = None
    calculated_balanced_split_display_and_parent_basis_confirmed: StrictBool | None = None
    unbalanced_neutral_or_special_analysis_required: StrictBool | None = None
    same_single_phase_ac_voltage_scope_confirmed: StrictBool | None = None
    all_served_lighting_receptacles_and_other_loads_accounted_for_confirmed: StrictBool | None = None
    lighting_and_receptacles_same_whole_office_scope_confirmed: StrictBool | None = None
    served_load_inventory: Annotated[list[ServedLoadInventory], Field(max_length=8)]
    other_ordinary_loads: Annotated[list[OrdinaryOtherLoad], Field(max_length=100)]
    minimum_lighting: LightingLoadInput
    office_receptacles: ReceptacleDemandInput
    actual_lighting_basis: Literal["current_a", "whole_system_va"] = "current_a"
    actual_lighting_current_a: Number | None = None
    actual_lighting_total_va: Number | None = None
    actual_lighting_classification: Literal["continuous", "noncontinuous", "unknown"]
    actual_driver_luminaire_current_and_classification_source_ref: StrictStr
    actual_driver_ratings_and_classification_confirmed: StrictBool | None = None
    all_actual_luminaires_and_drivers_accounted_for_confirmed: StrictBool | None = None
    actual_lighting_current_not_continuous_factored_confirmed: StrictBool | None = None
    receptacle_component_as_noncontinuous_maximum_load_confirmed: StrictBool | None = None
    receptacle_maximum_load_and_classification_source_ref: StrictStr
    feeder: FeederAmpacityInput

    @field_validator("voltage_v")
    @classmethod
    def positive_voltage(cls, value: str) -> str:
        if not 0 < Decimal(value) <= 1000:
            raise ValueError("this composition supports voltage greater than0 and at most1000Vac")
        return value

    @model_validator(mode="after")
    def explicit_power_and_system_basis(self):
        if self.actual_lighting_basis == "current_a":
            if self.actual_lighting_current_a is None or self.actual_lighting_total_va is not None:
                raise ValueError("current basis requires sourced actual current and no competing whole-system VA")
        elif self.system != "balanced_three_phase" or self.actual_lighting_total_va is None or self.actual_lighting_current_a is not None:
            raise ValueError("whole-system VA requires balanced_three_phase and no competing current value")
        if self.system == "single_phase":
            if self.voltage_and_same_single_phase_ac_scope_source_ref is None:
                raise ValueError("single-phase requests retain their required voltage/scope source")
        elif self.balanced_voltage_and_component_balance_source_ref is None:
            raise ValueError("balanced three-phase requires its own voltage/whole-system/balance source")
        return self

    @model_validator(mode="after")
    def unique_inventory(self):
        categories = [item.category for item in self.served_load_inventory]
        ids = [item.load_id for item in self.other_ordinary_loads]
        if len(set(categories)) != len(categories) or len(set(ids)) != len(ids):
            raise ValueError("inventory categories and other-load IDs must be unique")
        return self


class CommercialFeederValues(NonblankModel):
    minimum_lighting_gate_va: StrictStr | None = None
    actual_unfactored_lighting_va: StrictStr | None = None
    actual_lighting_meets_strict_minimum_gate: StrictBool | None = None
    calculated_continuous_a: StrictStr | None = None
    calculated_noncontinuous_a: StrictStr | None = None
    exact_confirmed_split_matches: StrictBool | None = None
    handoff_system: Literal["single_phase", "balanced_three_phase"] = "single_phase"
    current_confirmation_policy: Literal["exact_single_phase", "upward_display_raw_three_phase"] = "exact_single_phase"
    raw_continuous_a: StrictStr | None = None
    raw_noncontinuous_a: StrictStr | None = None
    feeder_called: StrictBool = False
    disposition: Literal["withheld_handoff", "ordinary_feeder_consumer_exercised"]
    reasons: list[StrictStr]
    service_sizing_determined: Literal[False] = False
    installation_approved: Literal[False] = False


class CommercialFeederOutput(NonblankModel):
    values: CommercialFeederValues
    minimum_lighting_output: LightingLoadOutput
    office_receptacles_output: ReceptacleDemandOutput
    feeder_output: FeederAmpacityOutput | None = None
    record: CalculationRecord
    markdown: StrictStr
