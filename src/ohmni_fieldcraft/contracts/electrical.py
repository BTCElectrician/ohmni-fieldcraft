"""Explicit, bounded inputs and results for preliminary electrical arithmetic."""

from decimal import ROUND_HALF_EVEN, Context, Decimal, DivisionByZero, InvalidOperation, Overflow
from typing import Annotated, Literal

from pydantic import Field, StrictBool, StrictStr, field_validator, model_validator

from .base import StrictModel, Text

# Plain decimal strings: no binary floats, exponents, NaN or ambiguous units.
Number = Annotated[StrictStr, Field(pattern=r"^(?:0|[1-9][0-9]{0,11})(?:\.[0-9]{1,12})?$")]
System = Literal["single_phase", "balanced_three_phase"]
VoltageBasis = Literal["across_single_phase_load", "line_to_line"]
CALCULATION_PRECISION = 80


def calculation_context() -> Context:
    """Fresh predictable context; retain normal invalid/divide-by-zero/overflow traps."""
    return Context(prec=CALCULATION_PRECISION, rounding=ROUND_HALF_EVEN,
                   Emin=-999999, Emax=999999, capitals=1, clamp=0, flags=[],
                   traps=[InvalidOperation, DivisionByZero, Overflow])


def conductor_count_factor(value: str | None) -> str | None:
    """Reject a percentage entered as a multiplier; applicability remains sourced."""
    if value is not None and Decimal(value) > 1:
        raise ValueError("conductor-count factor must be a decimal no greater than 1; enter 80% as 0.80")
    return value


class PowerInput(StrictModel):
    system: System
    voltage_basis: VoltageBasis
    voltage_v: Number
    basis: Literal["current_a", "apparent_power_kva", "real_power_kw"]
    value: Number | None = None
    power_factor: Number | None = None

    @field_validator("voltage_v")
    @classmethod
    def voltage_range(cls, value: str) -> str:
        if not 0 < Decimal(value) <= 1000:
            raise ValueError("supported voltage is greater than 0 and at most 1000 V")
        return value

    @field_validator("power_factor")
    @classmethod
    def pf_range(cls, value: str | None) -> str | None:
        if value is not None and not 0 < Decimal(value) <= 1:
            raise ValueError("power factor must be greater than 0 and at most 1")
        return value

    @model_validator(mode="after")
    def compatible_voltage(self):
        expected = "line_to_line" if self.system == "balanced_three_phase" else "across_single_phase_load"
        if self.voltage_basis != expected:
            raise ValueError(f"{self.system} requires voltage_basis={expected}")
        return self


class PowerRequest(PowerInput):
    scenario_id: Text
    source_refs: Annotated[list[Text], Field(min_length=1, max_length=50)]


class ApplicationScreen(StrictModel):
    unbalanced_load: StrictBool | None = None
    motor_starting: StrictBool | None = None
    nonlinear_load: StrictBool | None = None
    special_requirements: StrictBool | None = None


class CandidateRatings(StrictModel):
    manufacturer: Text
    product_family: Text
    source_ref: Text
    ratings_kva: Annotated[list[Number], Field(min_length=1, max_length=100)]

    @field_validator("ratings_kva")
    @classmethod
    def positive_unique(cls, values: list[str]) -> list[str]:
        numbers = [Decimal(value) for value in values]
        if min(numbers) <= 0 or len(set(numbers)) != len(numbers):
            raise ValueError("candidate ratings must be positive and numerically unique")
        return values


class TransformerInput(StrictModel):
    mode: Literal["size_from_load", "check_nameplate"]
    system: System
    voltage_basis: VoltageBasis
    primary_voltage_v: Number
    secondary_voltage_v: Number
    load: PowerInput | None = None
    rated_kva: Number | None = None
    reserve_fraction: Number | None = None
    candidates: CandidateRatings | None = None
    application: ApplicationScreen = Field(default_factory=ApplicationScreen)
    scenario_id: Text
    source_refs: Annotated[list[Text], Field(min_length=1, max_length=50)]

    @field_validator("primary_voltage_v", "secondary_voltage_v")
    @classmethod
    def voltage_range(cls, value: str) -> str:
        return PowerInput.voltage_range(value)

    @field_validator("rated_kva")
    @classmethod
    def positive_rating(cls, value: str | None) -> str | None:
        if value is not None and Decimal(value) <= 0:
            raise ValueError("rated_kva must be positive")
        return value

    @field_validator("reserve_fraction")
    @classmethod
    def reserve_range(cls, value: str | None) -> str | None:
        if value is not None and Decimal(value) > 1:
            raise ValueError("supported user reserve fraction is between 0 and 1")
        return value

    @model_validator(mode="after")
    def coherent_inputs(self):
        PowerInput(system=self.system, voltage_basis=self.voltage_basis,
                   voltage_v=self.secondary_voltage_v, basis="apparent_power_kva")
        if self.load and (self.load.system != self.system or
                          Decimal(self.load.voltage_v) != Decimal(self.secondary_voltage_v)):
            raise ValueError("load system and voltage must match transformer secondary")
        if self.mode == "size_from_load" and self.rated_kva is not None:
            raise ValueError("rated_kva belongs to check_nameplate mode")
        if self.mode == "check_nameplate" and (self.reserve_fraction is not None or self.candidates is not None):
            raise ValueError("reserve and candidates belong to size_from_load mode")
        return self


class PowerValues(StrictModel):
    apparent_power_kva: StrictStr
    current_a: StrictStr
    real_power_kw: StrictStr | None


class TransformerValues(StrictModel):
    load: PowerValues | None
    required_capacity_kva: StrictStr | None = None
    candidate_kva: StrictStr | None = None
    rated_kva: StrictStr | None = None
    rated_primary_current_a: StrictStr | None = None
    rated_secondary_current_a: StrictStr | None = None
    loading_percent: StrictStr | None = None
    capacity_exceeded: StrictBool | None = None
    disposition: Literal["capacity_candidate_only", "nameplate_arithmetic_only", "withheld"]
    reasons: list[StrictStr] = Field(default_factory=list)


class CalculationRecord(StrictModel):
    method_id: StrictStr
    reference_version: StrictStr
    reference_sha256: StrictStr
    input_sha256: StrictStr
    input_snapshot: dict
    source_refs: list[StrictStr]
    method_sources: list[StrictStr]
    assumptions: list[StrictStr]
    limitations: list[StrictStr]
    precision: StrictStr
    engineering_use_approved: Literal[False] = False
    verification_state: Literal["implementation_tested_technical_review_pending"] = "implementation_tested_technical_review_pending"


class PowerOutput(StrictModel):
    values: PowerValues
    record: CalculationRecord
    markdown: StrictStr


class TransformerOutput(StrictModel):
    values: TransformerValues
    record: CalculationRecord
    markdown: StrictStr
