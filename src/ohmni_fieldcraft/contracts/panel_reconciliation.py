"""Printed panel load summaries. Every row carries both VA columns and its source."""

from typing import Annotated, Literal

from pydantic import AfterValidator, Field, StrictBool, StrictStr, field_validator

from .base import StrictModel, Text
from .electrical import Number


def _identified(value: str) -> str:
    if not value.isprintable() or value.strip().casefold() in {
        "", "?", "-", "tbd", "unknown", "unreadable", "missing", "n/a",
    }:
        raise ValueError("Give a readable identifier or source instead of a placeholder.")
    return value


Identified = Annotated[Text, AfterValidator(_identified)]


def _distinct(ids: list[str], kind: str) -> None:
    if len({" ".join(name.split()).casefold() for name in ids}) != len(ids):
        raise ValueError(f"Each {kind} must have a distinct ID.")


class PrintedRow(StrictModel):
    connected_va: Number
    demand_va: Number
    source_ref: Identified = Field(description="Sheet, revision, panel and row or total locator.")


class Category(PrintedRow):
    category_id: Identified


class Panel(StrictModel):
    panel_id: Identified
    categories: Annotated[list[Category], Field(min_length=1, max_length=200)]
    printed_total: PrintedRow

    @field_validator("categories")
    @classmethod
    def unique_categories(cls, rows: list[Category]) -> list[Category]:
        _distinct([row.category_id for row in rows], "category on a panel")
        return rows


class PanelReconciliationInput(StrictModel):
    scenario_id: Identified
    panels: Annotated[list[Panel], Field(min_length=1, max_length=200)]

    @field_validator("panels")
    @classmethod
    def unique_panels(cls, panels: list[Panel]) -> list[Panel]:
        _distinct([panel.panel_id for panel in panels], "panel")
        return panels


Column = Literal["connected", "demand"]


class ColumnComparison(StrictModel):
    category_sum_va: Text
    printed_total_va: Number
    gap_va: Text
    matches: StrictBool


class PanelResult(StrictModel):
    panel_id: Text
    connected: ColumnComparison
    demand: ColumnComparison


class RepeatedGap(StrictModel):
    column: Column
    gap_va: Text
    panel_ids: list[Text]


class PanelReconciliationValues(StrictModel):
    panels: list[PanelResult]
    repeated_gaps: list[RepeatedGap]
    source_conflicts: list[Text]


class PanelReconciliationOutput(StrictModel):
    values: PanelReconciliationValues
    record: dict
    markdown: StrictStr
