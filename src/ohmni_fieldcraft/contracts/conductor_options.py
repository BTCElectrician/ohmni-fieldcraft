"""Supplied conductor-option constraints; no code-table lookup."""

from decimal import Decimal
from typing import Annotated

from pydantic import Field, StrictBool, StrictStr, field_validator, model_validator

from .base import StrictModel, Text
from .electrical import Number
from .voltage_drop import VoltageDropInput


class ConductorOption(StrictModel):
    label: Text
    allowable_ampacity_a: Number
    ampacity_source_ref: Text
    voltage_drop: VoltageDropInput

    @field_validator("label", "ampacity_source_ref")
    @classmethod
    def meaningful_source(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("labels and source references must not be blank")
        return value

    @field_validator("allowable_ampacity_a")
    @classmethod
    def positive_ampacity(cls, value: str) -> str:
        if Decimal(value) <= 0:
            raise ValueError("supplied allowable ampacity must be positive")
        return value


class ConductorOptionsInput(StrictModel):
    scenario_id: Text
    required_ampacity_a: Number
    required_ampacity_source_ref: Text
    confirmed_distinct_circuit_scenarios: StrictBool = False
    options: Annotated[list[ConductorOption], Field(min_length=1, max_length=20)]

    @field_validator("scenario_id", "required_ampacity_source_ref")
    @classmethod
    def meaningful_source(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("labels and source references must not be blank")
        return value

    @field_validator("required_ampacity_a")
    @classmethod
    def positive_required(cls, value: str) -> str:
        if Decimal(value) <= 0:
            raise ValueError("required ampacity must be positive")
        return value

    @model_validator(mode="after")
    def confirm_scenario_changes(self):
        differences = circuit_differences(self.options)
        if differences and not self.confirmed_distinct_circuit_scenarios:
            raise ValueError("options differ in circuit assumptions (" + ", ".join(differences)
                             + "); confirm distinct scenarios explicitly or use shared values")
        return self


def circuit_differences(options: list[ConductorOption]) -> list[str]:
    """Identify scenario changes; conductor impedance is intentionally option-specific."""
    fields = ("system", "source_voltage_v", "current_a", "one_way_length_ft",
              "power_factor_lagging", "limit_percent")
    first = options[0].voltage_drop
    differences = []
    for field in fields:
        reference = getattr(first, field)
        for option in options[1:]:
            value = getattr(option.voltage_drop, field)
            if field != "system" and reference is not None and value is not None:
                different = Decimal(reference) != Decimal(value)
            else:
                different = reference != value
            if different:
                differences.append(field)
                break
    return differences


class ConductorOptionsOutput(StrictModel):
    values: list[dict]
    record: dict
    markdown: StrictStr
