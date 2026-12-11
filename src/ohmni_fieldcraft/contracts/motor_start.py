"""Sourced input for a preliminary transformer motor-start estimate."""

from decimal import Decimal

from pydantic import StrictStr, field_validator

from .base import StrictModel, Text
from .electrical import Number


class MotorStartInput(StrictModel):
    scenario_id: Text
    locked_rotor_current_a: Number
    transformer_secondary_rated_current_a: Number
    transformer_impedance_percent: Number
    locked_rotor_source_ref: Text
    transformer_source_ref: Text
    limit_percent: Number | None = None
    limit_source_ref: Text | None = None

    @field_validator("scenario_id", "locked_rotor_source_ref", "transformer_source_ref", "limit_source_ref")
    @classmethod
    def meaningful_source(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("labels and source references must not be blank")
        return value

    @field_validator("locked_rotor_current_a", "transformer_secondary_rated_current_a", "transformer_impedance_percent")
    @classmethod
    def positive(cls, value: str) -> str:
        if Decimal(value) <= 0:
            raise ValueError("locked-rotor current, rated current and impedance must be positive")
        return value

    @field_validator("limit_percent")
    @classmethod
    def limit_range(cls, value: str | None) -> str | None:
        if value is not None and not 0 < Decimal(value) <= 100:
            raise ValueError("supplied limit must be greater than zero and at most 100 percent")
        return value


class MotorStartOutput(StrictModel):
    values: dict
    record: dict
    markdown: StrictStr
