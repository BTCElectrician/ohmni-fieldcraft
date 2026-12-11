"""One-cable horizontal planar bend inputs; no geometry or product limits inferred."""

from decimal import Decimal
from typing import Annotated, Literal

from pydantic import Field, StrictBool, StrictStr, field_validator, model_validator

from .base import StrictModel, Text
from .electrical import CalculationRecord, Number


class CableBendInput(StrictModel):
    geometry: Literal["horizontal_planar_bend"]
    configuration: Literal["one_cable"]
    motion: Literal["continuous_dynamic_pull"]
    scenario_id: Text
    cable_description: Text
    incoming_tension_lbf: Number | None = None
    cable_weight_lbf_per_ft: Number | None = None
    dynamic_friction_coefficient: Number | None = None
    bend_angle_deg: Number | None = None
    bend_radius_ft: Number | None = None
    tension_source_ref: Text
    cable_weight_source_ref: Text
    friction_source_ref: Text
    geometry_source_ref: Text
    tension_limit_lbf: Number | None = None
    tension_limit_source_ref: Text | None = None
    pressure_limit_lbf_per_ft: Number | None = None
    pressure_limit_source_ref: Text | None = None
    source_refs: Annotated[list[Text], Field(min_length=1, max_length=50)]

    @field_validator("cable_weight_lbf_per_ft", "dynamic_friction_coefficient", "bend_angle_deg",
                     "bend_radius_ft", "tension_limit_lbf", "pressure_limit_lbf_per_ft")
    @classmethod
    def positive(cls, value: str | None) -> str | None:
        if value is not None and Decimal(value) <= 0:
            raise ValueError("weight, friction, angle, radius and any supplied limit must be positive")
        return value

    @field_validator("bend_angle_deg")
    @classmethod
    def angle_range(cls, value: str | None) -> str | None:
        if value is not None and Decimal(value) > 180:
            raise ValueError("this method supports bend turns greater than 0 and at most 180 degrees")
        return value

    @field_validator("dynamic_friction_coefficient")
    @classmethod
    def friction_range(cls, value: str | None) -> str | None:
        if value is not None and Decimal(value) > 10:
            raise ValueError("software numerical domain requires a supplied friction coefficient at most 10; this is not product guidance")
        return value

    @model_validator(mode="after")
    def sourced_inputs(self):
        for key, value in self.model_dump().items():
            if isinstance(value, str) and not value.strip():
                raise ValueError(f"{key} cannot be blank")
        if any(not value.strip() for value in self.source_refs):
            raise ValueError("source notes cannot be blank")
        for field, source in [(self.tension_limit_lbf, self.tension_limit_source_ref),
                              (self.pressure_limit_lbf_per_ft, self.pressure_limit_source_ref)]:
            if (field is None) != (source is None):
                raise ValueError("each supplied limit needs both its value and source/applicability")
        return self


class CableBendValues(StrictModel):
    outgoing_tension_lbf: StrictStr
    added_tension_lbf: StrictStr
    sidewall_pressure_lbf_per_ft: StrictStr
    exceeds_supplied_tension_limit: StrictBool | None
    exceeds_supplied_pressure_limit: StrictBool | None
    disposition: Literal["horizontal_bend_arithmetic_only"] = "horizontal_bend_arithmetic_only"
    sidewall_method_id: Literal["P02.cable-sidewall-single.v1"] = "P02.cable-sidewall-single.v1"
    missing_information: list[StrictStr]


class CableBendOutput(StrictModel):
    values: CableBendValues
    record: CalculationRecord
    markdown: StrictStr
