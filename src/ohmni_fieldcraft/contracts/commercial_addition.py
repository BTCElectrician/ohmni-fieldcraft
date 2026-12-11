"""Explicit alternatives for a commercial load addition; no inferred applicability."""
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import Field, StrictBool, StrictStr, field_validator, model_validator

from .base import StrictModel, Text
from .electrical import CalculationRecord, Number


class SourcedModel(StrictModel):
    @field_validator('*')
    @classmethod
    def nonblank(cls, value):
        if isinstance(value, str) and not value.strip():
            raise ValueError('labels and source references must not be blank')
        return value


class MotorGroup(SourcedModel):
    existing_rating_current_a: Annotated[list[Number], Field(max_length=1000)]
    added_rating_current_a: Annotated[list[Number], Field(min_length=1, max_length=1000)]
    source_ref: Text
    bypass_factory_combination_special_duty_or_demand_exception_present: StrictBool | None = None
    ordinary_43024_same_voltage_balanced_group_confirmed: StrictBool | None = None
    complete_group_currents_and_4306_or_430122d_basis_confirmed: StrictBool | None = None

    @field_validator('existing_rating_current_a', 'added_rating_current_a')
    @classmethod
    def positive_currents(cls, values):
        if any(Decimal(value) <= 0 for value in values):
            raise ValueError('motor full-load currents must be positive')
        return values


class PhaseCapacity(SourcedModel):
    @field_validator('candidate_base_ampacity_a', 'candidate_adjusted_ampacity_a')
    @classmethod
    def positive_ampacities(cls, value):
        if Decimal(value) <= 0:
            raise ValueError('physical conductor candidate ampacities must be positive')
        return value

    phase: Literal['A', 'B', 'C']
    baseline_required_a: Number
    added_required_a: Number | None = None
    delta_basis: Literal['supplied', 'motor_group_delta'] = 'supplied'
    candidate_base_ampacity_a: Number
    candidate_adjusted_ampacity_a: Number
    source_ref: Text
    same_conductor_voltage_and_all_required_treatment_confirmed: StrictBool | None = None


class Boundary(SourcedModel):
    label: Text
    phase_capacity: Annotated[list[PhaseCapacity], Field(max_length=3)] = Field(default_factory=list)
    voltage_ll_v: Number
    source_ref: Text
    baseline_connected_va: Number | None = None
    baseline_demand_va: Number | None = None
    baseline_demand_includes_existing_group_and_other_loads_unchanged_confirmed: StrictBool | None = None
    delta_method: Literal['supplied', 'ordinary_motor_group'] = 'supplied'
    supplied_demand_delta_va: Number | None = None
    demand_delta_source_ref: Text | None = None
    demand_delta_applicability_confirmed: StrictBool | None = None
    supplied_delta_balanced_three_phase_at_boundary_confirmed: StrictBool | None = None
    motor_group: MotorGroup | None = None
    capacity_limit_va: Number | None = None
    capacity_source_ref: Text | None = None
    capacity_is_independently_established_permissible_demand_confirmed: StrictBool | None = None

    @field_validator('voltage_ll_v')
    @classmethod
    def voltage(cls, value):
        if not 0 < Decimal(value) <= 1000:
            raise ValueError('voltage must be greater than zero and at most 1000 V')
        return value

    @model_validator(mode='after')
    def one_method(self):
        if len({item.phase for item in self.phase_capacity}) != len(self.phase_capacity):
            raise ValueError("phase capacity entries must be unique")
        for item in self.phase_capacity:
            if item.delta_basis == "motor_group_delta" and (self.delta_method != "ordinary_motor_group" or item.added_required_a is not None):
                raise ValueError("motor group phase delta requires motor method and no supplied delta")
        if self.delta_method == 'ordinary_motor_group' and self.supplied_demand_delta_va is not None:
            raise ValueError('choose one demand delta method, not both')
        if self.delta_method == 'supplied' and self.motor_group is not None:
            raise ValueError('motor group requires ordinary_motor_group method')
        return self


class LoadAlternative(SourcedModel):
    label: Text
    source_ref: Text
    added_connected_va: Number | None = None
    connected_basis_applicable_at_all_boundaries_confirmed: StrictBool | None = None
    boundaries: Annotated[list[Boundary], Field(min_length=1, max_length=100)]


class BranchConstraints(SourcedModel):
    @field_validator('minimum_circuit_ampacity_a', 'maximum_overcurrent_protection_a',
                     'candidate_adjusted_and_terminal_limited_ampacity_a', 'candidate_ocpd_a',
                     'available_fault_a', 'candidate_interrupting_a', 'equipment_sccr_a')
    @classmethod
    def positive_ratings(cls, value):
        if value is not None and Decimal(value) <= 0:
            raise ValueError('physical ratings and available energized fault current must be positive')
        return value

    source_ref: Text
    minimum_circuit_ampacity_a: Number | None = None
    maximum_overcurrent_protection_a: Number | None = None
    candidate_adjusted_and_terminal_limited_ampacity_a: Number | None = None
    candidate_ocpd_a: Number | None = None
    equipment_requirements_and_candidate_basis_confirmed: StrictBool | None = None
    available_fault_a: Number | None = None
    available_fault_source_ref: Text | None = None
    available_fault_at_relevant_terminals_confirmed: StrictBool | None = Field(default=None, description='Confirm the supplied fault value applies at every terminal being compared.')
    available_fault_complete_maximum_study_confirmed: StrictBool | None = Field(default=None, description='Confirm the available-fault value comes from a complete applicable maximum study, not an idealized transformer-only estimate.')
    candidate_interrupting_a: Number | None = None
    candidate_interrupting_source_ref: Text | None = None
    candidate_interrupting_at_actual_voltage_confirmed: StrictBool | None = None
    equipment_sccr_a: Number | None = None
    equipment_sccr_source_ref: Text | None = None
    equipment_sccr_at_actual_configuration_confirmed: StrictBool | None = None
    fault_ratings_source_ref: Text | None = Field(default=None, description='Legacy general note only; each rating requires its own source and confirmation.')
    same_location_voltage_and_rating_applicability_confirmed: StrictBool | None = Field(default=None, description='Shared location, voltage and application basis for the requested fault comparisons is independently confirmed.')


class CommercialAdditionInput(SourcedModel):
    scenario_id: Text
    alternatives: Annotated[list[LoadAlternative], Field(min_length=1, max_length=20)]
    source_conflicts: Annotated[list[Text], Field(max_length=100)] = Field(default_factory=list)
    addition_is_three_wire_no_neutral_confirmed: StrictBool | None = Field(default=None, description='Applies to the addition in every alternative; use separate studies for different neutral connections.')
    connection_source_ref: Text | None = None
    branch: BranchConstraints | None = Field(default=None, description='Shared branch and fault facts must apply to every alternative; use separate studies when equipment or ratings differ.')


class MotorGroupValues(StrictModel):
    before_required_a: StrictStr
    after_required_a: StrictStr
    delta_required_a: StrictStr
    before_largest_motor_a: StrictStr
    after_largest_motor_a: StrictStr


class PhaseCapacityValues(StrictModel):
    phase: Literal['A', 'B', 'C']
    required_after_a: StrictStr | None
    candidate_limited_ampacity_a: StrictStr
    candidate_meets_required_current: StrictBool | None


class BoundaryValues(StrictModel):
    label: StrictStr
    connected_after_va: StrictStr | None
    demand_delta_va: StrictStr | None
    demand_after_or_sensitivity_va: StrictStr | None
    demand_disposition: Literal['established_incremental_study', 'unresolved_or_sensitivity_only']
    balanced_addition_equivalent_line_current_a: StrictStr | None
    motor_group: MotorGroupValues | None
    phase_capacity: list[PhaseCapacityValues]
    exceeds_established_demand_capacity: StrictBool | None
    capacity_margin_va: StrictStr | None
    reasons: list[StrictStr]


class AlternativeValues(StrictModel):
    label: StrictStr
    boundaries: list[BoundaryValues]


class CommercialAdditionValues(StrictModel):
    alternatives: list[AlternativeValues]
    source_conflicts: list[StrictStr]
    separate_comparisons_conditional_on_recorded_conflicts: StrictBool
    direct_neutral_connected_load_delta_va: StrictStr | None
    existing_neutral_adequacy_verified: Literal[False] = False
    branch_candidate_meets_supplied_mca: StrictBool | None
    branch_candidate_at_or_below_supplied_mocp: StrictBool | None
    interrupting_rating_meets_supplied_fault: StrictBool | None
    sccr_meets_supplied_fault: StrictBool | None
    automatic_source_resolution: Literal[False] = False
    installation_approved: Literal[False] = False


class CommercialAdditionOutput(StrictModel):
    values: CommercialAdditionValues
    record: CalculationRecord
    markdown: StrictStr
