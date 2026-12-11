"""Independently established service phase requirements and actual protection evidence."""
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import Field, StrictBool, StrictStr, field_validator, model_validator

from .electrical import CalculationRecord, Number
from .receptacle_demand import NonblankModel


class ServiceProtectionPhase(NonblankModel):
    phase_id: Literal["L1", "L2", "L3"]
    required_device_minimum_a: Number
    service_requirement_source_ref: StrictStr
    service_specific_load_and_minimum_confirmed: StrictBool | None = None
    conductor_base_ampacity_a: Number
    conductor_adjusted_ampacity_a: Number
    actual_conductor_source_ref: StrictStr
    actual_conductor_terminal_and_adjustment_basis_confirmed: StrictBool | None = None

    @field_validator("required_device_minimum_a", "conductor_base_ampacity_a", "conductor_adjusted_ampacity_a")
    @classmethod
    def positive(cls, value: str) -> str:
        if Decimal(value) <= 0:
            raise ValueError("service requirements and ampacities must be positive")
        return value


class ServiceProtectionInput(NonblankModel):
    scenario_id: StrictStr
    system: Literal["single_phase", "three_phase"]
    phase_conductors: Annotated[list[ServiceProtectionPhase], Field(min_length=1, max_length=3)]
    nominal_voltage_v: Number
    voltage_source_ref: StrictStr
    candidate_kind: Literal["fixed_trip_breaker", "fuse"]
    candidate_rating_a: Number
    candidate_rating_source_ref: StrictStr
    actual_device_standard_rating_voltage_poles_and_listing_confirmed: StrictBool | None = None
    equipment_maximum_ocpd_a: Number
    equipment_protection_limit_source_ref: StrictStr
    actual_equipment_protection_limit_confirmed: StrictBool | None = None
    original_2023_rule_and_no_exception_applicability_source_ref: StrictStr
    original_23090a_direct_path_independently_confirmed: StrictBool | None = None
    single_service_ocpd_in_series_with_each_ungrounded_conductor_confirmed: StrictBool | None = None
    installation_location_access_and_manufacturer_constraints_source_ref: StrictStr
    installation_constraints_independently_confirmed: StrictBool | None = None
    special_loads_multiple_disconnects_parallel_or_exception_reliance_present: StrictBool | None = None
    adjustable_setting_series_rating_or_current_limiting_credit_requested: StrictBool | None = None
    available_fault_current_a: Number | None = None
    available_fault_source_ref: StrictStr | None = None
    available_fault_at_device_and_equipment_line_terminals_confirmed: StrictBool | None = None
    available_fault_complete_maximum_study_confirmed: StrictBool | None = None
    interrupting_rating_a: Number | None = None
    interrupting_rating_source_ref: StrictStr | None = None
    interrupting_rating_at_actual_voltage_and_application_confirmed: StrictBool | None = None
    equipment_sccr_a: Number | None = None
    equipment_sccr_source_ref: StrictStr | None = None
    equipment_sccr_at_actual_voltage_and_configuration_confirmed: StrictBool | None = None
    edition_adoption_confirmed: StrictBool | None = None

    @field_validator("nominal_voltage_v", "candidate_rating_a", "equipment_maximum_ocpd_a", "available_fault_current_a", "interrupting_rating_a", "equipment_sccr_a")
    @classmethod
    def positive(cls, value: str | None) -> str | None:
        if value is not None and Decimal(value) <= 0:
            raise ValueError("ratings/fault current must be positive")
        return value

    @model_validator(mode="after")
    def phases(self):
        ids = [item.phase_id for item in self.phase_conductors]
        expected = {"L1", "L2", "L3"} if self.system == "three_phase" else {"L1", "L2"}
        if len(ids) != len(set(ids)) or set(ids) != expected:
            raise ValueError("supply exactly L1/L2 for single phase or L1/L2/L3 for three phase")
        return self


class ServiceProtectionValues(NonblankModel):
    disposition: Literal["direct_service_envelope_study_only", "withheld_scope_or_source"]
    reasons: list[StrictStr]
    required_device_minimum_a: StrictStr | None = None
    direct_conductor_upper_a: StrictStr | None = None
    equipment_maximum_ocpd_a: StrictStr | None = None
    candidate_within_direct_current_envelope: StrictBool | None = None
    interrupting_rating_not_below_available_fault: StrictBool | None = None
    equipment_sccr_not_below_available_fault: StrictBool | None = None
    fault_comparison_reasons: list[StrictStr] = Field(default_factory=list)
    automatic_device_selected: Literal[False] = False
    installation_approved: Literal[False] = False


class ServiceProtectionOutput(NonblankModel):
    values: ServiceProtectionValues
    record: CalculationRecord
    markdown: StrictStr
