"""A supplied load list with explicit apparent power and demand factors."""

from decimal import Decimal
from typing import Annotated, Literal

from pydantic import Field, StrictStr, field_validator

from .base import StrictModel, Text
from .electrical import Number


class LoadEntry(StrictModel):
    label: Text
    connected_va: Number
    demand_factor: Number
    source_ref: Text
    demand_source_ref: Text
    continuous_treatment: Literal["already_included", "not_included", "unknown"] = "unknown"

    @field_validator("label", "source_ref", "demand_source_ref")
    @classmethod
    def meaningful_source(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("labels and source references must not be blank")
        return value

    @field_validator("demand_factor")
    @classmethod
    def factor_range(cls, value: str) -> str:
        if Decimal(value) > 1:
            raise ValueError("supplied demand factor must be between 0 and 1")
        return value


class LoadScheduleInput(StrictModel):
    scenario_id: Text
    entries: Annotated[list[LoadEntry], Field(min_length=1, max_length=200)]


class LoadScheduleOutput(StrictModel):
    values: dict
    record: dict
    markdown: StrictStr
