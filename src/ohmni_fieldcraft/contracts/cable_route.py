"""A bounded route whose sections share explicitly confirmed supported geometry."""

from decimal import Decimal
from typing import Annotated, Literal

from pydantic import Field, StrictBool, StrictStr, field_validator, model_validator

from .base import StrictModel, Text
from .electrical import CalculationRecord, Number


class RouteStraight(StrictModel):
    kind: Literal["straight"]
    label: Text
    length_ft: Number
    geometry_source_ref: Text

    @field_validator("length_ft")
    @classmethod
    def positive(cls, value: str) -> str:
        if Decimal(value) <= 0:
            raise ValueError("section length must be positive")
        return value


class RouteBend(StrictModel):
    kind: Literal["horizontal_bend"]
    label: Text
    bend_angle_deg: Number
    bend_radius_ft: Number
    geometry_source_ref: Text

    @model_validator(mode="after")
    def positive_geometry(self):
        if not 0 < Decimal(self.bend_angle_deg) <= 180 or Decimal(self.bend_radius_ft) <= 0:
            raise ValueError("bend turn must be greater than 0 and at most 180 degrees; radius must be positive")
        return self


RouteSection = Annotated[RouteStraight | RouteBend, Field(discriminator="kind")]


class CableRouteInput(StrictModel):
    geometry: Literal["horizontal_planar_route", "collinear_straight_slope"]
    configuration: Literal["one_cable"]
    motion: Literal["continuous_dynamic_pull"]
    direction: Literal["forward", "reverse"]
    forward_slope_direction: Literal["up_slope", "down_slope"] | None = None
    slope_angle_deg: Literal["0", "30", "45", "60", "90"] | None = None
    reverse_geometry_confirmed: StrictBool | None = None
    forward_starting_tension_lbf: Number | None = None
    forward_starting_tension_source_ref: Text | None = None
    reverse_starting_tension_lbf: Number | None = None
    reverse_starting_tension_source_ref: Text | None = None
    cable_weight_lbf_per_ft: Number | None = None
    dynamic_friction_coefficient: Number | None = None
    cable_weight_source_ref: Text
    friction_source_ref: Text
    geometry_source_ref: Text
    scenario_id: Text
    cable_description: Text
    sections: Annotated[list[RouteSection], Field(min_length=1, max_length=20)]
    tension_limit_lbf: Number | None = None
    tension_limit_source_ref: Text | None = None
    pressure_limit_lbf_per_ft: Number | None = None
    pressure_limit_source_ref: Text | None = None
    source_refs: Annotated[list[Text], Field(min_length=1, max_length=50)]

    @field_validator("cable_weight_lbf_per_ft", "dynamic_friction_coefficient", "tension_limit_lbf", "pressure_limit_lbf_per_ft")
    @classmethod
    def positive(cls, value: str | None) -> str | None:
        if value is not None and Decimal(value) <= 0:
            raise ValueError("weight, friction and any supplied limit must be positive")
        return value

    @field_validator("dynamic_friction_coefficient")
    @classmethod
    def bounded_friction(cls, value: str | None) -> str | None:
        if value is not None and Decimal(value) > 10:
            raise ValueError("software numerical domain requires friction at most 10; not product guidance")
        return value

    @model_validator(mode="after")
    def supported_geometry_and_sources(self):
        if self.geometry == "horizontal_planar_route":
            if self.slope_angle_deg is not None or self.forward_slope_direction is not None:
                raise ValueError("horizontal planar routes do not accept slope fields")
        elif self.slope_angle_deg is None or self.forward_slope_direction is None or any(isinstance(section, RouteBend) for section in self.sections):
            raise ValueError("constant-slope routes require explicit slope/direction and only collinear straight sections")
        for value, source in [(self.forward_starting_tension_lbf, self.forward_starting_tension_source_ref),
                              (self.reverse_starting_tension_lbf, self.reverse_starting_tension_source_ref),
                              (self.tension_limit_lbf, self.tension_limit_source_ref),
                              (self.pressure_limit_lbf_per_ft, self.pressure_limit_source_ref)]:
            if (value is None) != (source is None):
                raise ValueError("each supplied starting tension or limit requires its own source/applicability")
        for key, value in self.model_dump().items():
            if isinstance(value, str) and not value.strip():
                raise ValueError(f"{key} cannot be blank")
        if any(not value.strip() for value in self.source_refs):
            raise ValueError("source notes cannot be blank")
        for section in self.sections:
            if not section.label.strip() or not section.geometry_source_ref.strip():
                raise ValueError("section labels and geometry sources cannot be blank")
        return self


class CableRouteStep(StrictModel):
    original_section_index: int
    label: StrictStr
    kind: StrictStr
    incoming_tension_lbf: StrictStr
    outgoing_tension_lbf: StrictStr | None
    diagnostic_equation_outgoing_lbf: StrictStr
    maximum_endpoint_tension_lbf: StrictStr | None
    sidewall_pressure_lbf_per_ft: StrictStr | None
    exceeds_supplied_tension_limit: StrictBool | None
    exceeds_supplied_pressure_limit: StrictBool | None


class CableRouteValues(StrictModel):
    steps: list[CableRouteStep]
    final_tension_lbf: StrictStr | None
    sections_evaluated: int
    sections_total: int
    disposition: Literal["route_arithmetic_only", "halted_nonpositive_tension", "halted_supplied_limit_exceeded", "halted_numeric_domain", "withheld_reverse_geometry"]
    reasons: list[StrictStr]
    missing_information: list[StrictStr]


class CableRouteOutput(StrictModel):
    values: CableRouteValues
    record: CalculationRecord
    markdown: StrictStr
