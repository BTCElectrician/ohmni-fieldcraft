"""One comparable pair supplied by the user. No estimate access."""

from typing import Annotated, Literal

from pydantic import Field, StrictInt, StrictStr, field_validator

from .base import StrictModel
from .electrical import Number

Identifier = Annotated[StrictStr, Field(min_length=1, max_length=300)]


class CountLine(StrictModel):
    item: Identifier
    area: Identifier
    issue: Identifier
    source: Identifier
    unit: Literal["each"]
    count: Annotated[StrictInt, Field(ge=0, le=999_999_999)]

    @field_validator("item", "area", "issue", "source")
    @classmethod
    def known(cls, value: str) -> str:
        if not value.isprintable() or value.strip().casefold() in {
            "", "?", "-", "unknown", "tbd", "n/a", "missing", "unconfirmed",
        }:
            raise ValueError("Identify the item, area, issue and source before comparing quantities.")
        return value.strip()


class CountGapInput(StrictModel):
    takeoff: CountLine
    estimate: CountLine
    material_usd_per_each: Number | None = None
    hours_per_each: Number | None = None


class CountGapValues(StrictModel):
    disposition: Literal["withheld", "matches", "different"]
    difference_each: int | None = None
    material_difference_usd: str | None = None
    labor_difference_hours: str | None = None
    reasons: list[str]
    source_conflicts: list[str]


class CountGapOutput(StrictModel):
    values: CountGapValues
    record: dict
    markdown: str
