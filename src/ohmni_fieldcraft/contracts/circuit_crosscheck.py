"""Two independently transcribed lists of named, dedicated equipment circuits."""

import re
from typing import Annotated, Literal

from pydantic import AfterValidator, Field, StrictInt, StrictStr, field_validator

from .base import StrictModel


def _known(value: str) -> str:
    if not value.isprintable() or value.strip().casefold() in {
        "",
        "?",
        "-",
        "—",
        "unknown",
        "tbd",
        "n/a",
        "missing",
        "unreadable",
        "unconfirmed",
        "unresolved",
        "conflicting",
        "not shown",
        "blank",
        "none",
    }:
        raise ValueError("Identify the equipment, scope and source without placeholders.")
    return value


Label = Annotated[StrictStr, Field(max_length=300), AfterValidator(_known)]
Position = Annotated[StrictInt, Field(gt=0)]


def identity(value: str) -> str:
    return " ".join(value.split()).casefold()


class CircuitSource(StrictModel):
    document: Label
    sheet: Label
    revision: Label
    locator: Label = Field(description="Precise plan callout or panel row for this equipment.")


class Assignment(StrictModel):
    tag: Label = Field(description="Unique dedicated equipment tag. Exclude spares and spaces.")
    panel_id: Label
    positions: list[Position] = Field(
        min_length=1, max_length=3, description="Every printed position. Never expand a range."
    )
    source: CircuitSource

    @field_validator("tag", "panel_id")
    @classmethod
    def equipment_only(cls, value: str) -> str:
        if re.match(r"^(spares?|spaces?|blanks?|unused|vacant|future)\b", identity(value)):
            raise ValueError(
                "Use only named dedicated loads. Exclude blank, spare and future rows."
            )
        return value

    @field_validator("positions")
    @classmethod
    def distinct_positions(cls, values: list[int]) -> list[int]:
        if len(set(values)) != len(values):
            raise ValueError("Enter each printed position once per load.")
        return values


class CircuitList(StrictModel):
    scope: Literal["new", "existing"]
    area_id: Label
    issue_id: Label = Field(description="Governing issue of the set, separate from sheet revision.")
    entries: list[Assignment] = Field(min_length=1, max_length=500)

    @field_validator("entries")
    @classmethod
    def unique_tags(cls, rows: list[Assignment]) -> list[Assignment]:
        if len({identity(row.tag) for row in rows}) != len(rows):
            raise ValueError("Each dedicated equipment tag must be unique within a list.")
        return rows


class CircuitCrosscheckInput(StrictModel):
    scenario_id: Label
    plan: CircuitList
    schedule: CircuitList


class CircuitPair(StrictModel):
    tag: Label
    status: Literal["matches", "different", "plan_only", "schedule_only", "swapped", "collision"]
    swapped_with: Label | None = None


class CircuitValues(StrictModel):
    disposition: Literal["withheld", "matches", "different"]
    pairs: list[CircuitPair]
    reasons: list[str]
    source_conflicts: list[str]


class CircuitCrosscheckOutput(StrictModel):
    values: CircuitValues
    record: dict
    markdown: StrictStr
