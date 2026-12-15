"""One item and issue across adjoining plans. The host identifies each physical mark."""

from typing import Annotated, Literal

from pydantic import Field, StrictInt

from .base import StrictModel
from .circuit_crosscheck import CircuitSource, Label


class Mark(StrictModel):
    mark_id: Label = Field(description="Physical location ID, unique within the item and area.")
    role: Literal["owner", "repeat", "uncertain"]
    source: CircuitSource


class MatchLineInput(StrictModel):
    item: Label
    area: Label
    issue: Label
    marks: list[Mark] = Field(min_length=1, max_length=5000)
    claimed_each: Annotated[StrictInt, Field(ge=0)]


class MatchLineValues(StrictModel):
    disposition: Literal["matches", "different", "withheld"]
    distinct_each: int | None = None
    repeated_views: int | None = None
    reasons: list[str]
    source_conflicts: list[str]


class MatchLineOutput(StrictModel):
    values: MatchLineValues
    record: dict
    markdown: str
