"""Machine-readable operation outcomes shared by every adapter."""

from typing import Any, Literal
from uuid import uuid4

from pydantic import Field

from .base import StrictModel, Text


class OperationError(StrictModel):
    code: Text
    field: str | None = None
    message: Text
    next_action: Text


class Question(StrictModel):
    field_path: Text
    prompt: Text
    expected_type: Text
    unit: str | None = None
    choices: list[str] = Field(default_factory=list)
    reason: Text


class ResultEnvelope(StrictModel):
    schema_version: Literal["result.v1"] = "result.v1"
    request_id: str = Field(default_factory=lambda: str(uuid4()))
    status: Literal["completed", "invalid_input", "incomplete", "unsupported", "conflict", "failed"]
    data: dict[str, Any] = Field(default_factory=dict)
    explanation: str = ""
    warnings: list[str] = Field(default_factory=list)
    errors: list[OperationError] = Field(default_factory=list)
    questions: list[Question] = Field(default_factory=list)
    artifact_refs: list[str] = Field(default_factory=list)
    input_revision: str | None = None
    toolkit_version: str = "0.1.0"


def error_result(code, field, message, next_action, status="invalid_input"):
    return ResultEnvelope(status=status, explanation=message, errors=[OperationError(code=code, field=field, message=message, next_action=next_action)])


class IncompleteInput(ValueError):
    """A missing input the calculator will not guess; adapters expose it in questions[]."""

    def __init__(self, field_path: str, prompt: str, expected_type: str, unit: str | None = None):
        super().__init__(prompt)
        self.field_path = field_path
        self.prompt = prompt
        self.expected_type = expected_type
        self.unit = unit
