"""Source-confirmed unbalanced commercial wye load and neutral study."""
from decimal import ROUND_HALF_EVEN, Decimal, localcontext
from typing import Annotated, Literal

from pydantic import Field, StrictBool, StrictStr, field_validator, model_validator

from .base import StrictModel, Text
from .electrical import CalculationRecord, Number, calculation_context, conductor_count_factor


class CommercialPhaseLoad(StrictModel):
    label: Text
    category: Literal['lighting', 'receptacles', 'equipment', 'unknown']
    connection: Literal['A-N', 'B-N', 'C-N', 'A-B', 'B-C', 'C-A'] | None = None
    apparent_va: Number | None = None
    power_factor: Number | None = None
    reactive_direction: Literal['lagging', 'leading', 'unity'] | None = None
    classification: Literal['continuous', 'noncontinuous', 'unknown']
    source_ref: Text
    demand_basis_source_ref: Text | None = None
    demand_already_established_confirmed: StrictBool | None = None
    not_continuous_factored_confirmed: StrictBool | None = None
    connection_and_power_factor_confirmed: StrictBool | None = None
    power_factor_is_fundamental_displacement_confirmed: StrictBool | None = None

    @model_validator(mode='after')
    def valid_pf(self):
        if self.power_factor is None:
            return self
        pf = Decimal(self.power_factor)
        if not 0 < pf <= 1:
            raise ValueError('power factor must be greater than zero and at most one')
        if self.reactive_direction is not None and (pf == 1) != (self.reactive_direction == 'unity'):
            raise ValueError('unity direction requires PF 1; non-unity PF requires leading or lagging')
        return self


class NeutralReduction(StrictModel):
    article_22061a_established_load_a: Number
    eligible_portion_above_200_a: Number
    source_ref: Text
    established_neutral_load_and_eligible_portion_confirmed: StrictBool | None = None
    prohibited_portions_and_all_22061c_exclusions_verified: StrictBool | None = None

    @model_validator(mode='after')
    def eligible_range(self):
        baseline = Decimal(self.article_22061a_established_load_a)
        eligible = Decimal(self.eligible_portion_above_200_a)
        with localcontext(calculation_context()) as context:
            context.prec = 80
            context.rounding = ROUND_HALF_EVEN
            if eligible > max(Decimal(0), baseline - Decimal(200)):
                raise ValueError('eligible amount cannot exceed the established neutral load above 200 A')
        if not self.source_ref.strip():
            raise ValueError('neutral reduction source cannot be blank')
        return self


class NeutralCandidate(StrictModel):
    candidate_label: Text
    source_ref: Text
    code_minimum_required_a: Number
    code_minimum_source_ref: Text
    code_minimum_including_all_applicable_requirements_confirmed: StrictBool | None = None
    harmonic_allowance_a: Number
    harmonic_source_ref: Text
    harmonic_allowance_and_method_confirmed: StrictBool | None = None
    base_ampacity_a: Number
    adjustment_base_ampacity_a: Number
    temperature_factor: Number
    conductor_count_factor: Number
    ampacity_and_factors_source_ref: Text
    neutral_count_and_corrections_confirmed: StrictBool | None = None
    terminal_rating_and_other_minimums_confirmed: StrictBool | None = None
    separately_confirmed_22061b2_reduction: NeutralReduction | None = None

    @field_validator('base_ampacity_a', 'adjustment_base_ampacity_a', 'temperature_factor', 'conductor_count_factor')
    @classmethod
    def positive(cls, value: str) -> str:
        if Decimal(value) <= 0:
            raise ValueError('ampacities and factors must be positive')
        return value

    @field_validator('conductor_count_factor')
    @classmethod
    def count_factor_not_percentage(cls, value: str) -> str | None:
        return conductor_count_factor(value)


class CommercialUnbalancedInput(StrictModel):
    scenario_id: Text
    system: Literal['three_phase_four_wire_wye']
    phase_sequence: Literal['ABC'] | None = None
    line_to_line_voltage_v: Number
    line_to_neutral_voltage_v: Number
    voltage_source_ref: Text
    topology_phase_sequence_and_voltages_confirmed: StrictBool | None = None
    all_served_loads_and_demands_accounted_for_confirmed: StrictBool | None = None
    source_loads_are_simultaneous_design_basis_confirmed: StrictBool | None = None
    other_unmodeled_or_special_loads_present: StrictBool | None = None
    phase_harmonic_allowance_a: dict[Literal['A', 'B', 'C'], Number] | None = None
    phase_harmonic_allowance_source_ref: Text | None = None
    phase_harmonic_allowance_and_scope_confirmed: StrictBool | None = None
    loads: Annotated[list[CommercialPhaseLoad], Field(min_length=1, max_length=200)]
    neutral_candidate: NeutralCandidate | None = None
    source_refs: Annotated[list[Text], Field(min_length=1, max_length=50)]

    @field_validator('voltage_source_ref')
    @classmethod
    def nonblank_voltage_source(cls, value: str) -> str:
        if not value.strip():
            raise ValueError('voltage source cannot be blank')
        return value

    @model_validator(mode='after')
    def voltage_geometry(self):
        ll, ln = Decimal(self.line_to_line_voltage_v), Decimal(self.line_to_neutral_voltage_v)
        if not (0 < ll <= 1000 and 0 < ln <= 1000):
            raise ValueError('voltages must be positive and no more than 1000 V')
        # Typical rounded nameplate values are allowed; inconsistent wye values are not.
        with localcontext(calculation_context()) as context:
            context.prec = 80
            context.rounding = ROUND_HALF_EVEN
            if abs(ll - Decimal(3).sqrt() * ln) > ll * Decimal('0.02'):
                raise ValueError('LL and LN voltages are inconsistent with an ordinary wye system')
        for load in self.loads:
            if (not load.label.strip() or not load.source_ref.strip()
                    or (load.demand_basis_source_ref is not None and not load.demand_basis_source_ref.strip())):
                raise ValueError('load labels and supplied source references cannot be blank')
        return self


class CommercialUnbalancedValues(StrictModel):
    disposition: Literal['fundamental_study_only', 'withheld_scope_or_source']
    reasons: list[StrictStr]
    line_current_a: dict[str, StrictStr] = Field(default_factory=dict)
    phase_floor_reasons: list[StrictStr] = Field(default_factory=list)
    phase_conservative_feeder_floor_a: dict[str, StrictStr] = Field(default_factory=dict)
    neutral_fundamental_current_a: StrictStr | None = None
    neutral_unreduced_ln_load_bound_a: StrictStr | None = None
    neutral_comparison_required_a: StrictStr | None = None
    neutral_base_below_requirement: StrictBool | None = None
    neutral_adjusted_ampacity_a: StrictStr | None = None
    neutral_adjusted_below_requirement: StrictBool | None = None
    neutral_sizing_reasons: list[StrictStr] = Field(default_factory=list)
    neutral_reduction_22061b2_a: StrictStr | None = None
    code_reductions_inferred: Literal[False] = False
    service_or_installation_approved: Literal[False] = False


class CommercialUnbalancedOutput(StrictModel):
    values: CommercialUnbalancedValues
    record: CalculationRecord
    markdown: StrictStr
