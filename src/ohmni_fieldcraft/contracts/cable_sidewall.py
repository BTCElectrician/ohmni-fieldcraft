"""Single-cable bend bearing pressure from sourced outgoing tension and radius."""

from decimal import Decimal
from typing import Annotated, Literal

from pydantic import Field, StrictBool, StrictStr, field_validator, model_validator

from .base import StrictModel, Text
from .electrical import CalculationRecord, Number


class CableSidewallInput(StrictModel):
    configuration: Literal["one_cable_or_common_jacket"]
    tension_basis: Literal["outgoing_bend_tension"]
    scenario_id: Text
    cable_description: Text
    outgoing_tension_lbf: Number | None = None
    bend_radius_ft: Number | None = None
    tension_source_ref: Text
    radius_source_ref: Text
    pressure_limit_lbf_per_ft: Number | None = None
    pressure_limit_source_ref: Text | None = None
    source_refs: Annotated[list[Text], Field(min_length=1, max_length=50)]

    @field_validator("bend_radius_ft", "pressure_limit_lbf_per_ft")
    @classmethod
    def positive(cls, value: str | None) -> str | None:
        if value is not None and Decimal(value) <= 0:
            raise ValueError("bend radius and any pressure limit must be greater than zero")
        return value

    @field_validator("scenario_id", "cable_description", "tension_source_ref", "radius_source_ref", "pressure_limit_source_ref")
    @classmethod
    def meaningful_text(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("supplied labels and source notes cannot be blank")
        return value

    @field_validator("source_refs")
    @classmethod
    def meaningful_sources(cls, values: list[str]) -> list[str]:
        if any(not value.strip() for value in values):
            raise ValueError("source notes cannot be blank")
        return values

    @model_validator(mode="after")
    def sourced_limit(self):
        if (self.pressure_limit_lbf_per_ft is None) != (self.pressure_limit_source_ref is None):
            raise ValueError("a pressure limit requires both a value and its source/applicability")
        return self


class CableSidewallValues(StrictModel):
    sidewall_pressure_lbf_per_ft: StrictStr
    exceeds_supplied_pressure_limit: StrictBool | None
    disposition: Literal["bend_sidewall_arithmetic_only"] = "bend_sidewall_arithmetic_only"
    missing_information: list[StrictStr]


class CableSidewallOutput(StrictModel):
    values: CableSidewallValues
    record: CalculationRecord
    markdown: StrictStr
