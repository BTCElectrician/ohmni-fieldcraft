"""Private fixed-trip breaker evidence and an established ordinary feeder basis."""
from decimal import Decimal
from typing import Literal

from pydantic import StrictBool, StrictStr, field_validator

from .base import StrictModel, Text
from .electrical import CalculationRecord, Number
from .feeder_ampacity import FeederAmpacityInput


class FeederProtectionInput(StrictModel):
    scenario_id: Text
    feeder_basis: FeederAmpacityInput
    candidate_device_kind: Literal["fixed_trip_inverse_time_breaker"]
    candidate_rating_a: Number
    candidate_device_rating_source_ref: Text
    selected_2406a_standard_rating_source_ref: Text
    candidate_device_and_standard_rating_confirmed: StrictBool | None = None
    voltage_poles_listing_application_source_ref: Text
    voltage_poles_and_ordinary_inverse_time_application_confirmed: StrictBool | None = None
    interrupting_shortcircuit_assessment_source_ref: Text
    interrupting_and_shortcircuit_applicability_independently_confirmed: StrictBool | None = None
    copper_8awg_or_larger_not_2404d_confirmed: StrictBool | None = None
    direct_no_next_size_path_selected: StrictBool
    next_size_2404b_reliance_requested: StrictBool | None = None
    adjustable_trip_or_nonstandard_device_present: StrictBool | None = None
    service_or_grounded_conductor_protection_requested: StrictBool | None = None
    power_loss_hazard_or_emergency_special_scope_present: StrictBool | None = None
    tap_secondary_cord_fixture_or_other_2403_2404_special_application_present: StrictBool | None = None
    edition_adoption_confirmed: StrictBool | None = None

    @field_validator("candidate_rating_a")
    @classmethod
    def positive_rating(cls, value: str) -> str:
        if Decimal(value) <= 0:
            raise ValueError("candidate rating must be positive")
        return value

    @field_validator("*")
    @classmethod
    def nonblank(cls, value):
        if isinstance(value, str) and not value.strip():
            raise ValueError("source notes/labels cannot be blank")
        return value


class FeederProtectionValues(StrictModel):
    disposition: Literal["strict_ordinary_thermal_envelope_study_only", "withheld_unsupported_or_unknown"]
    reasons: list[StrictStr]
    ordinary_load_minimum_device_rating_a: StrictStr | None = None
    conductor_base_ampacity_a: StrictStr | None = None
    conductor_adjusted_ampacity_a: StrictStr | None = None
    direct_conductor_protection_upper_a: StrictStr | None = None
    candidate_below_load_minimum: StrictBool | None = None
    candidate_above_direct_conductor_upper: StrictBool | None = None
    candidate_within_strict_envelope: StrictBool | None = None
    automatic_device_selected: Literal[False] = False
    next_standard_size_rule_applied: Literal[False] = False
    shortcircuit_interrupting_performance_verified: Literal[False] = False
    installation_approved: Literal[False] = False


class FeederProtectionOutput(StrictModel):
    values: FeederProtectionValues
    record: CalculationRecord
    markdown: StrictStr
