"""Bounded inputs and outputs for the three preliminary visual lessons."""

from decimal import Decimal
from typing import Annotated, Literal

from pydantic import Field, StrictStr, field_validator, model_validator

from .base import StrictModel, Text
from .electrical import Number

Positive = Annotated[Number, Field()]


class CircleGroup(StrictModel):
    label: Annotated[StrictStr, Field(min_length=1, max_length=60)]
    count: Annotated[int, Field(strict=True, ge=1, le=200)]
    diameter_in: Positive | None = None
    product_id: Text | None = None
    source_ref: Text | None = None

    @model_validator(mode="after")
    def one_dimension_source(self):
        if (self.diameter_in is None) == (self.product_id is None):
            raise ValueError("supply exactly one of diameter_in or product_id")
        if self.diameter_in is not None and self.source_ref is None:
            raise ValueError("a supplied diameter needs its source_ref")
        if self.diameter_in is not None and Decimal(self.diameter_in) <= 0:
            raise ValueError("diameter must be positive")
        return self


class ConduitVisualInput(StrictModel):
    scenario_id: Text
    raceway_label: Text
    raceway_inner_diameter_in: Positive
    raceway_source_ref: Text
    groups: Annotated[list[CircleGroup], Field(min_length=1, max_length=4)]
    allowed_fill_percent: Number | None = None
    rule_source_ref: Text | None = None

    @field_validator("raceway_inner_diameter_in")
    @classmethod
    def positive_raceway(cls, value: str) -> str:
        if Decimal(value) <= 0:
            raise ValueError("inner diameter must be positive")
        return value

    @model_validator(mode="after")
    def limit_has_source(self):
        if self.allowed_fill_percent is not None:
            if not 0 < Decimal(self.allowed_fill_percent) <= 100 or self.rule_source_ref is None:
                raise ValueError("allowed fill needs a percent in (0,100] and its rule source")
        elif self.rule_source_ref is not None:
            raise ValueError("rule source needs an allowed fill percent")
        return self


class RollingVisualInput(StrictModel):
    scenario_id: Text
    rise_in: Positive
    lateral_in: Positive
    bend_angle_deg: Literal[15, 22.5, 30, 45]
    dimension_source_ref: Text

    @field_validator("rise_in", "lateral_in")
    @classmethod
    def nonnegative(cls, value: str) -> str:
        if Decimal(value) < 0:
            raise ValueError("rise and lateral must be nonnegative")
        return value

    @model_validator(mode="after")
    def nonzero_offset(self):
        if Decimal(self.rise_in) == Decimal(self.lateral_in) == 0:
            raise ValueError("at least one offset direction must be nonzero")
        return self


class VisualEvidence(StrictModel):
    method_id: StrictStr
    method_version: StrictStr
    reference_versions: dict[str, str]
    input_sha256: StrictStr
    input_snapshot: dict
    source_refs: list[StrictStr]
    limitations: list[StrictStr]
    precision: StrictStr = "40-digit Decimal HALF_EVEN; numeric results rounded to six decimal places; decisions use unrounded arithmetic."
    engineering_use_approved: Literal[False] = False


class VisualOutput(StrictModel):
    values: dict[str, str | bool | None]
    evidence: VisualEvidence
    svg: StrictStr
    markdown: StrictStr
    viewer_html: StrictStr | None = None
