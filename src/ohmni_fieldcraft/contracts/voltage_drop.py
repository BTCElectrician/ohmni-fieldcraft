"""Inputs and output for the bounded AC voltage-drop estimate."""

from decimal import Decimal
from typing import Annotated, Literal

from pydantic import Field, StrictStr, field_validator, model_validator

from .base import StrictModel, Text
from .electrical import Number


class VoltageDropInput(StrictModel):
    system: Literal["single_phase_two_wire", "balanced_three_phase"]
    source_voltage_v: Number
    current_a: Number
    one_way_length_ft: Number
    resistance_ohm_per_1000ft: Number
    reactance_ohm_per_1000ft: Number
    power_factor_lagging: Number
    limit_percent: Number | None = None
    limit_source_ref: Text | None = None
    scenario_id: Text
    impedance_source_ref: Text
    source_refs: Annotated[list[Text], Field(min_length=1, max_length=50)]

    @field_validator("scenario_id", "impedance_source_ref", "limit_source_ref")
    @classmethod
    def meaningful_source(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("labels and source references must not be blank")
        return value

    @field_validator("source_refs")
    @classmethod
    def meaningful_sources(cls, values: list[str]) -> list[str]:
        if any(not value.strip() for value in values):
            raise ValueError("source references must not be blank")
        return values

    @field_validator("source_voltage_v")
    @classmethod
    def voltage_range(cls, value: str) -> str:
        if not 0 < Decimal(value) <= 1000:
            raise ValueError("source voltage must be greater than zero and at most 1000 V")
        return value

    @field_validator("power_factor_lagging")
    @classmethod
    def pf_range(cls, value: str) -> str:
        if not 0 < Decimal(value) <= 1:
            raise ValueError("lagging power factor must be greater than zero and at most 1")
        return value

    @field_validator("limit_percent")
    @classmethod
    def limit_range(cls, value: str | None) -> str | None:
        if value is not None and not 0 < Decimal(value) <= 100:
            raise ValueError("supplied limit must be greater than zero and at most 100 percent")
        return value

    @model_validator(mode="after")
    def sourced_limit(self):
        if (self.limit_percent is None) != (self.limit_source_ref is None):
            raise ValueError("a supplied limit requires both its value and source")
        return self


class VoltageDropValues(StrictModel):
    effective_impedance_ohm_per_1000ft: StrictStr
    drop_v: StrictStr
    drop_percent_of_source: StrictStr
    estimated_load_voltage_v: StrictStr | None
    exceeds_supplied_limit: bool | None


class VoltageDropOutput(StrictModel):
    values: VoltageDropValues
    record: dict
    markdown: StrictStr
