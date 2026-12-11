"""Read one panel's rows from an Ohmni Oracle export into a panel-schedule-loads skeleton."""

from typing import Annotated, Literal

from pydantic import Field, StrictStr, model_validator

from .base import StrictModel, Text


class OraclePanelRowsInput(StrictModel):
    export_directory: Text
    panel_name: Text
    sheet_number: Text | None = None
    source_file: Text | None = None
    panel_occurrence_id: Text | None = None
    purpose: Literal["load_study", "transcription"] = "load_study"
    phase_load_unit: Literal["VA", "kVA"] | None = None
    phase_load_unit_source: Text | None = None
    confirmed_no_load_circuits: Annotated[list[Text], Field(default_factory=list, max_length=200)]

    @model_validator(mode="after")
    def check_load_unit_evidence(self):
        if (self.phase_load_unit is None) != (self.phase_load_unit_source is None):
            raise ValueError("Give the phase load unit and where it is printed together.")
        if self.purpose == "load_study" and self.phase_load_unit is None:
            raise ValueError("Read the phase load unit and its source from the printed sheet.")
        return self


class OraclePanelRowsOutput(StrictModel):
    panel_schedule_loads_input: dict | None
    panel_transcription: dict
    calculation_status: Literal["ready_for_marks", "aggregate_only", "held"]
    calculation_holds: list[str]
    still_needed: list[str]
    to_confirm: list[str]
    oracle_panel_header: dict
    record: dict
    markdown: StrictStr
