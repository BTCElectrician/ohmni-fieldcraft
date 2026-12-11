"""One-cable inclined/vertical straight section with explicit slope and pull direction."""

from decimal import Decimal
from typing import Annotated, Literal

from pydantic import Field, StrictBool, StrictStr, field_validator, model_validator

from .base import StrictModel, Text
from .electrical import CalculationRecord, Number


class CableInclineInput(StrictModel):
    section_kind: Literal["straight_conduit"]
    configuration: Literal["one_cable"]
    motion: Literal["continuous_dynamic_pull"]
    pull_direction: Literal["up_slope", "down_slope"]
    slope_angle_deg: Literal["0", "30", "45", "60", "90"]
    scenario_id: Text
    cable_description: Text
    incoming_tension_lbf: Number | None = None
    cable_weight_lbf_per_ft: Number | None = None
    dynamic_friction_coefficient: Number | None = None
    section_length_ft: Number | None = None
    tension_source_ref: Text
    cable_weight_source_ref: Text
    friction_source_ref: Text
    geometry_source_ref: Text
    tension_limit_lbf: Number | None = None
    tension_limit_source_ref: Text | None = None
    source_refs: Annotated[list[Text], Field(min_length=1, max_length=50)]

    @field_validator("cable_weight_lbf_per_ft", "dynamic_friction_coefficient", "section_length_ft", "tension_limit_lbf")
    @classmethod
    def positive(cls, value: str | None) -> str | None:
        if value is not None and Decimal(value) <= 0:
            raise ValueError("weight, dynamic friction, length and any tension ceiling must be positive")
        return value

    @model_validator(mode="after")
    def sourced_inputs(self):
        for key, value in self.model_dump().items():
            if isinstance(value, str) and not value.strip():
                raise ValueError(f"{key} cannot be blank")
        if any(not value.strip() for value in self.source_refs):
            raise ValueError("source notes cannot be blank")
        if (self.tension_limit_lbf is None) != (self.tension_limit_source_ref is None):
            raise ValueError("a tension ceiling requires both its value and source/applicability")
        return self


class CableInclineValues(StrictModel):
    friction_tension_lbf: StrictStr
    signed_gravity_tension_lbf: StrictStr
    diagnostic_equation_outgoing_lbf: StrictStr
    outgoing_tension_lbf: StrictStr | None
    maximum_endpoint_tension_lbf: StrictStr | None
    exceeds_supplied_endpoint_tension_limit: StrictBool | None
    disposition: Literal["straight_section_arithmetic_only", "withheld_nonpositive_tension"]
    reasons: list[StrictStr]
    missing_information: list[StrictStr]


class CableInclineOutput(StrictModel):
    values: CableInclineValues
    record: CalculationRecord
    markdown: StrictStr
