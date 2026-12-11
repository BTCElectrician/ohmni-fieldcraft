"""Explicit inputs for one continuously moving cable in a straight horizontal conduit."""

from decimal import Decimal
from typing import Annotated, Literal

from pydantic import Field, StrictBool, StrictStr, field_validator, model_validator

from .base import StrictModel, Text
from .electrical import CalculationRecord, Number


class CablePullInput(StrictModel):
    section_kind: Literal["horizontal_straight_conduit"]
    configuration: Literal["one_cable"]
    motion: Literal["continuous_dynamic_pull"]
    scenario_id: Text
    cable_description: Text
    length_ft: Number | None = None
    cable_weight_lbf_per_ft: Number | None = None
    dynamic_friction_coefficient: Number | None = None
    incoming_tension_lbf: Number | None = None
    length_source_ref: Text
    cable_weight_source_ref: Text
    friction_source_ref: Text
    incoming_tension_source_ref: Text
    tension_limit_lbf: Number | None = None
    tension_limit_source_ref: Text | None = None
    source_refs: Annotated[list[Text], Field(min_length=1, max_length=50)]

    @field_validator("scenario_id", "cable_description", "length_source_ref", "cable_weight_source_ref",
                     "friction_source_ref", "incoming_tension_source_ref", "tension_limit_source_ref")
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

    @field_validator("length_ft", "cable_weight_lbf_per_ft", "dynamic_friction_coefficient", "tension_limit_lbf")
    @classmethod
    def positive(cls, value: str | None) -> str | None:
        if value is not None and Decimal(value) <= 0:
            raise ValueError("length, weight, friction and any tension limit must be greater than zero")
        return value

    @model_validator(mode="after")
    def sourced_limit(self):
        if self.tension_limit_lbf is not None and self.tension_limit_source_ref is None:
            raise ValueError("a supplied tension limit requires its source and applicability")
        if self.tension_limit_lbf is None and self.tension_limit_source_ref is not None:
            raise ValueError("a tension limit source requires an explicit tension_limit_lbf")
        return self


class CablePullValues(StrictModel):
    friction_tension_lbf: StrictStr
    outgoing_tension_lbf: StrictStr
    exceeds_supplied_tension_limit: StrictBool | None
    disposition: Literal["section_arithmetic_only"] = "section_arithmetic_only"
    missing_information: list[StrictStr]


class CablePullOutput(StrictModel):
    values: CablePullValues
    record: CalculationRecord
    markdown: StrictStr
