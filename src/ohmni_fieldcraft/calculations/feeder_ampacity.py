"""2023 feeder-specific gates around the same pure ordinary-load math used by branch studies."""

from decimal import ROUND_HALF_EVEN, Decimal, localcontext

from ohmni_fieldcraft.calculations.ampacity_math import (
    adjusted_ampacity,
    ordinary_load_requirements,
)
from ohmni_fieldcraft.calculations.electrical_power import (
    PRECISION,
    display,
    upward_current_display,
)
from ohmni_fieldcraft.contracts.electrical import calculation_context
from ohmni_fieldcraft.contracts.feeder_ampacity import FeederAmpacityInput, FeederAmpacityValues


def calculate(request: FeederAmpacityInput) -> FeederAmpacityValues:
    reasons = []
    for value, label in [(request.ordinary_path_selected, "Ordinary feeder path"),
                         (request.load_basis_confirmed, "Maximum calculated-load split for the studied ungrounded conductor"),
                         (request.article220_calculated_loads_confirmed, "Applicable external Article 220 load calculation"),
                         (request.loads_not_already_continuous_factored_confirmed, "Loads have not already received the continuous-load multiplier"),
                         (request.same_conductor_confirmed, "Both ampacity bases refer to the same conductor"),
                         (request.adjustment_scope_confirmed, "Adjustment/correction scope and sourced factors")]:
        if value is not True:
            reasons.append(f"{label} is not confirmed.")
    if request.feeder_conductor_role != "ungrounded":
        reasons.append("Only ungrounded feeder conductors are supported; grounded/neutral and equipment-ground sizing are outside this slice.")
    for value, label in [(request.special_load_rule, "Special-load rule"),
                         (request.parallel_conductors_present, "Parallel conductors"),
                         (request.service_conductor_minimum_2152C_applies, "Additional service-conductor minimum under 215.2(C)")]:
        if value is not False:
            reasons.append(f"{label}: {'unknown' if value is None else 'unsupported in this slice'}.")
    for value, label in [(request.rely_on_100_percent_exception, "100%-listed assembly exception"),
                         (request.rely_on_pressure_connector_exception, "Qualifying pressure-connector portion exception"),
                         (request.rely_on_grounded_conductor_exception, "Grounded-conductor exception")]:
        if value is True:
            reasons.append(f"Reliance on the {label} is not implemented; no exceptional comparison is returned.")
    supported = not reasons
    with localcontext(calculation_context()) as context:
        context.prec = PRECISION
        context.rounding = ROUND_HALF_EVEN
        continuous, noncontinuous, handoff_reasons, raw_used = load_currents(request)
        reasons += handoff_reasons
        supported = not reasons
        floor, total = ordinary_load_requirements(continuous, noncontinuous)
        adjusted = adjusted_ampacity(request.supplied_adjusted_ampacity_a, request.adjustment_base_ampacity_a,
                                    request.temperature_correction_factor, request.conductor_count_adjustment_factor)
        return FeederAmpacityValues(
            raw_load_handoff_used=raw_used,
            raw_continuous_load_a=format(continuous, "f") if raw_used else None,
            raw_noncontinuous_load_a=format(noncontinuous, "f") if raw_used else None,
            ordinary_load_floor_a=display(floor) if floor is not None else None,
            supplied_base_ampacity_below_floor=(Decimal(request.supplied_31014_ampacity_a) < floor if supported and floor is not None else None),
            post_adjustment_load_requirement_a=display(total), adjusted_ampacity_used_a=display(adjusted),
            adjusted_ampacity_below_requirement=adjusted < total if supported else None,
            ordinary_path_supported_by_inputs=supported, adoption_confirmed_by_input=request.edition_adoption_confirmed,
            disposition="ordinary_feeder_study_only" if supported else "withheld_unsupported_or_unknown", reasons=reasons,
        )


def load_currents(request: FeederAmpacityInput) -> tuple[Decimal, Decimal, list[str], bool]:
    """Explicit source-confirmed canonical handoff; otherwise retain legacy operands and HOLD overrides."""
    continuous, noncontinuous = Decimal(request.continuous_load_a), Decimal(request.noncontinuous_load_a)
    handoff = request.canonical_unrounded_load_handoff
    if handoff is None:
        return continuous, noncontinuous, [], False
    reasons = []
    if request.system != "ac" or Decimal(request.nominal_voltage_v) != Decimal(handoff.line_to_line_voltage_v):
        reasons.append("Canonical balanced raw handoff AC/line-to-line voltage differs from the legacy feeder system/voltage; no raw override applied.")
    if handoff.parent_source_and_balanced_load_basis_confirmed is not True:
        reasons.append("Canonical raw-current parent source and balanced-load basis is not confirmed; no raw override applied.")
    with localcontext(calculation_context()) as context:
        context.prec = PRECISION
        context.rounding = ROUND_HALF_EVEN
        raw_c, raw_n = Decimal(handoff.raw_continuous_a), Decimal(handoff.raw_noncontinuous_a)
        if Decimal(upward_current_display(raw_c)) != continuous or Decimal(upward_current_display(raw_n)) != noncontinuous:
            reasons.append("Canonical raw currents do not reconcile exactly to BOTH upward-rounded12-place user-confirmed legacy fields; no raw override applied.")
    if reasons:
        return continuous, noncontinuous, reasons, False
    return raw_c, raw_n, [], True
