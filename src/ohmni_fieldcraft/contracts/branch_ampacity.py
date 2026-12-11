"""Bounded 2023 branch-circuit ampacity comparisons using supplied ratings."""

from decimal import Decimal

from pydantic import StrictBool, StrictStr, field_validator, model_validator

from .base import StrictModel, Text
from .electrical import Number, conductor_count_factor


class BranchAmpacityInput(StrictModel):
    scenario_id: Text
    conductor_description: Text
    continuous_load_a: Number
    noncontinuous_load_a: Number
    supplied_31014_ampacity_a: Number
    supplied_adjusted_ampacity_a: Number | None = None
    adjustment_base_ampacity_a: Number | None = None
    temperature_correction_factor: Number | None = None
    conductor_count_adjustment_factor: Number | None = None
    adjustment_factors_source_ref: Text | None = None
    load_source_ref: Text
    ampacity_source_ref: Text
    load_basis_confirmed: StrictBool | None
    loads_not_already_continuous_factored_confirmed: StrictBool | None = None
    same_conductor_confirmed: StrictBool | None
    adjustment_scope_confirmed: StrictBool | None
    edition_adoption_confirmed: StrictBool | None
    ordinary_path_selected: StrictBool
    rely_on_100_percent_exception: StrictBool | None
    rely_on_pressure_connector_exception: StrictBool | None
    special_load_rule: StrictBool | None

    @field_validator("scenario_id", "conductor_description", "load_source_ref", "ampacity_source_ref", "adjustment_factors_source_ref")
    @classmethod
    def meaningful_source(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("labels and source references must not be blank")
        return value

    @field_validator("supplied_31014_ampacity_a", "supplied_adjusted_ampacity_a")
    @classmethod
    def positive_ampacity(cls, value: str | None) -> str | None:
        if value is not None and Decimal(value) <= 0:
            raise ValueError("supplied conductor ampacities must be positive")
        return value

    @field_validator("adjustment_base_ampacity_a", "temperature_correction_factor", "conductor_count_adjustment_factor")
    @classmethod
    def positive_adjustment_values(cls, value: str | None) -> str | None:
        if value is not None and Decimal(value) <= 0:
            raise ValueError("adjustment base and factors must be positive")
        return value

    @field_validator("conductor_count_adjustment_factor")
    @classmethod
    def count_factor_not_percentage(cls, value: str | None) -> str | None:
        return conductor_count_factor(value)

    @model_validator(mode="after")
    def one_adjustment_basis(self):
        fields = [self.adjustment_base_ampacity_a, self.temperature_correction_factor,
                  self.conductor_count_adjustment_factor, self.adjustment_factors_source_ref]
        if self.supplied_adjusted_ampacity_a is None and not all(value is not None for value in fields):
            raise ValueError("supply adjusted ampacity or the adjustment base, both factors and their source")
        if self.supplied_adjusted_ampacity_a is not None and any(value is not None for value in fields):
            raise ValueError("use either supplied adjusted ampacity or a sourced base and factors, not both")
        return self

class BranchAmpacityOutput(StrictModel):
    values: dict
    record: dict
    markdown: StrictStr
