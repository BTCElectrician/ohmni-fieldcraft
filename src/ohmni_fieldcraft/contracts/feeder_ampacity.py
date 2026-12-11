"""2023 ordinary ungrounded-feeder study with externally calculated Article 220 loads."""

from decimal import Decimal
from typing import Annotated, Literal

from pydantic import Field, StrictBool, StrictStr, field_validator, model_validator

from .base import Digest, StrictModel, Text
from .branch_ampacity import BranchAmpacityInput
from .electrical import CalculationRecord, Number

RawCurrent = Annotated[StrictStr, Field(pattern=r"^(?:0|[1-9][0-9]{0,11})(?:\.[0-9]{1,160})?$")]


class CanonicalRawLoadHandoff(StrictModel):
    system: Literal["balanced_three_phase"] = "balanced_three_phase"
    voltage_basis: Literal["line_to_line"] = "line_to_line"
    line_to_line_voltage_v: Number
    raw_continuous_a: RawCurrent
    raw_noncontinuous_a: RawCurrent
    source_method_id: Literal["CF02.balanced-three-phase-current.v1"]
    parent_input_sha256: Digest
    source_ref: Text
    parent_source_and_balanced_load_basis_confirmed: StrictBool | None = None

    @field_validator("raw_continuous_a", "raw_noncontinuous_a")
    @classmethod
    def canonical_precision_bound(cls, value: str) -> str:
        if len(Decimal(value).as_tuple().digits) > 80:
            raise ValueError("canonical raw currents are bounded to80 significant decimal digits")
        return value

    @field_validator("line_to_line_voltage_v")
    @classmethod
    def voltage_scope(cls, value: str) -> str:
        if not 0 < Decimal(value) <= 1000:
            raise ValueError("balanced handoff voltage must be greater than0 and at most1000Vac")
        return value

    @field_validator("source_ref")
    @classmethod
    def nonblank_source(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("canonical parent source cannot be blank")
        return value


class FeederAmpacityInput(BranchAmpacityInput):
    canonical_unrounded_load_handoff: CanonicalRawLoadHandoff | None = None
    system: Literal["ac", "dc"]
    nominal_voltage_v: Number
    feeder_conductor_role: Literal["ungrounded", "grounded", "equipment_ground"] | None
    article220_calculation_source_ref: Text
    article220_calculated_loads_confirmed: StrictBool | None
    parallel_conductors_present: StrictBool | None
    service_conductor_minimum_2152C_applies: StrictBool | None
    rely_on_grounded_conductor_exception: StrictBool | None

    @field_validator("article220_calculation_source_ref")
    @classmethod
    def meaningful_calculation_source(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("the external Article 220 calculation source cannot be blank")
        return value

    @model_validator(mode="after")
    def voltage_scope(self):
        maximum = 1000 if self.system == "ac" else 1500
        if not 0 < Decimal(self.nominal_voltage_v) <= maximum:
            raise ValueError("this 2023 Article 215 slice requires voltage greater than 0 and at most 1000 V ac or 1500 V dc")
        return self


class FeederAmpacityValues(StrictModel):
    raw_load_handoff_used: StrictBool = False
    raw_continuous_load_a: StrictStr | None = None
    raw_noncontinuous_load_a: StrictStr | None = None
    ordinary_load_floor_a: StrictStr | None
    supplied_base_ampacity_below_floor: StrictBool | None
    post_adjustment_load_requirement_a: StrictStr
    adjusted_ampacity_used_a: StrictStr
    adjusted_ampacity_below_requirement: StrictBool | None
    ordinary_path_supported_by_inputs: StrictBool
    adoption_confirmed_by_input: StrictBool | None
    disposition: Literal["ordinary_feeder_study_only", "withheld_unsupported_or_unknown"]
    reasons: list[StrictStr]
    complete_feeder_sizing: Literal[False] = False


class FeederAmpacityOutput(StrictModel):
    values: FeederAmpacityValues
    record: CalculationRecord
    markdown: StrictStr
