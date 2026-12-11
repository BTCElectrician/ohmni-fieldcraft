"""Shared validation conventions for versioned, inert records."""

from datetime import timedelta
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, StrictStr, model_validator
from pydantic_core import PydanticCustomError

Text = Annotated[StrictStr, Field(min_length=1)]
Digest = Annotated[StrictStr, Field(pattern=r"^[0-9a-f]{64}$")]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, validate_default=True)

    @model_validator(mode="before")
    @classmethod
    def supported_version(cls, value: Any) -> Any:
        field = cls.model_fields.get("schema_version")
        if field and isinstance(value, dict) and "schema_version" in value and value["schema_version"] != field.default:
            raise PydanticCustomError("unsupported_schema_major", "Unsupported schema version; expected {expected}. Upgrade the toolkit or supply that version.", {"expected": field.default})
        return value


def utc_timestamp(value):
    if value is not None and (value.tzinfo is None or value.utcoffset() != timedelta(0)):
        raise ValueError("timestamp must include the UTC offset; normalize to UTC and preserve source timezone separately")
    return value
