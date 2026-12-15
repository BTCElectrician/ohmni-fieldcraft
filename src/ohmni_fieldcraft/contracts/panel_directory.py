"""One like-layout family. The host establishes the roster before reading cells."""

from typing import Annotated, Literal

from pydantic import Field, StrictBool, StrictStr, model_validator

from .base import StrictModel
from .circuit_crosscheck import CircuitSource, Label, Position, identity

State = Literal["loaded", "spare", "unused", "continuation", "unreadable", "unknown"]
Cell = tuple[Position, State, Annotated[StrictStr, Field(max_length=300)]]


class Scope(StrictModel):
    scope_id: Label
    issue_id: Label


class Roster(Scope):
    independent_confirmed: StrictBool
    panel_ids: list[Label] = Field(min_length=1, max_length=500)
    positions: list[Position] = Field(min_length=1, max_length=250)
    source: CircuitSource | Annotated[list[CircuitSource], Field(min_length=1)]


class Panel(StrictModel):
    panel_id: Label
    source: CircuitSource
    cells: list[Cell] = Field(
        max_length=250,
        description="Each row is [position, state, printed description]. Use an empty string "
        "for a visible blank. Mark a load only from explicit evidence on this row.",
    )


class Readings(Scope):
    panels: list[Panel] = Field(max_length=500)


class PanelDirectoryInput(StrictModel):
    scenario_id: Label
    roster: Roster
    readings: Readings

    @model_validator(mode="after")
    def unique_addresses(self):
        for names in (self.roster.panel_ids, [p.panel_id for p in self.readings.panels]):
            if len(set(map(identity, names))) != len(names):
                raise ValueError("List each panel once per pass. Resolve ambiguous IDs first.")
        positions = self.roster.positions
        if len(set(positions)) != len(positions):
            raise ValueError("List each expected position once.")
        for panel in self.readings.panels:
            if len({cell[0] for cell in panel.cells}) != len(panel.cells):
                raise ValueError(f"Resolve repeated positions on {panel.panel_id}.")
            if any(not text.isprintable() for _, _, text in panel.cells):
                raise ValueError("Use printable descriptions.")
        return self

    def citations(self):
        source = self.roster.source
        for src in source if isinstance(source, list) else [source]:
            yield "Roster", src
        for panel in self.readings.panels:
            yield panel.panel_id, panel.source


class PositionReview(StrictModel):
    position: Position
    named: list[str] = Field(default_factory=list)
    loaded_blank: list[str] = Field(default_factory=list)
    spare: list[str] = Field(default_factory=list)
    unused: list[str] = Field(default_factory=list)
    continuation: list[str] = Field(default_factory=list)
    unreadable: list[str] = Field(default_factory=list)
    unknown: list[str] = Field(default_factory=list)
    omitted: list[str] = Field(default_factory=list)


class Repeat(StrictModel):
    panel_id: Label
    description: str
    positions: list[Position]


class DirectoryValues(StrictModel):
    disposition: Literal["withheld", "checked"]
    reasons: list[str]
    missing_panels: list[str]
    unexpected_panels: list[str]
    by_position: list[PositionReview]
    repeated_descriptions: list[Repeat]


class PanelDirectoryOutput(StrictModel):
    values: DirectoryValues
    record: dict
    markdown: str
