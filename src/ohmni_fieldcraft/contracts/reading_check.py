"""Two supplied transcriptions of the same fact, with a source for each."""

from typing import Annotated, Literal

from pydantic import Field, StrictInt, StrictStr

from .base import StrictModel
from .electrical import Number

Label = Annotated[StrictStr, Field(pattern=r"\S", max_length=500)]
ReadingStatus = Literal["HOLD", "AGREE"]


class ReadingTarget(StrictModel):
    """The requested fact, recorded before either observation."""

    object: Label = Field(description="The exact equipment, circuit, area or item.")
    quantity: Label = Field(description="What the number measures or counts.")
    unit: StrictStr = Field(
        pattern=r"""^[A-Za-zµΩ°%'"′″](?:[\w°%²³/ -]*[\w°%²³])?$""",
        max_length=40,
        description="Unit as printed, including case. Use the count noun for counts.",
    )


class Reading(ReadingTarget):
    value: Number
    file: Label
    page: StrictInt = Field(ge=1, description="One-based page in the cited file.")
    sheet: Label
    revision: Label
    location: Label = Field(description="Precise row, note, detail or grid on this sheet.")
    phrase: Label = Field(description="Copy the short phrase showing the number and unit together.")


class ReadingPair(StrictModel):
    question: Label
    target: ReadingTarget | None = None
    first: Reading
    second: Reading | None = None


class ReadingCheckInput(StrictModel):
    checks: list[ReadingPair] = Field(min_length=1, max_length=100)


class ReadingFinding(StrictModel):
    question: Label
    status: ReadingStatus
    disposition: Literal["withheld", "compared"]
    reasons: list[StrictStr]


class ReadingValues(StrictModel):
    status: ReadingStatus
    checks: list[ReadingFinding]


class ReadingCheckOutput(StrictModel):
    values: ReadingValues
    record: dict
    markdown: StrictStr
