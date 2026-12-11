"""Fieldcraft's view of one calc-engine run: the job facts in, the engine's own result out.

The engine (`ohmni_calc`) checks every key itself and refuses misspelled or unused ones, so the
request stays an open object here. Its skill file says what to ask.
"""

from typing import Any

from pydantic import Field, RootModel

from .base import StrictModel, Text


class EngineRequest(RootModel[dict[str, Any]]):
    """The job facts, named exactly as the engine's skill and example name them."""


class EngineRecord(StrictModel):
    engine: Text
    engine_source: Text
    calculator: Text
    input_snapshot: dict[str, Any]


class EngineOutput(StrictModel):
    calculator: Text
    title: Text
    code_basis: Text
    answer: dict[str, Any]
    checks: list[dict[str, Any]]
    warnings: list[str]
    tables_used: list[str]
    unverified_tables: list[str]
    machine_checked_tables: dict[str, str]
    edition_basis: dict[str, Any]
    edition_table_evidence: dict[str, dict[str, Any]]
    edition_rule_evidence: dict[str, dict[str, Any]] = Field(default_factory=dict)
    worksheet: Text
    markdown: Text
    svg: str
    result: dict[str, Any]
    record: EngineRecord
