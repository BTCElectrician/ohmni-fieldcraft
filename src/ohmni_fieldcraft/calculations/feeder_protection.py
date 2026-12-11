"""Direct ordinary feeder load minimum versus conductor ampacity, with no next-size rule."""
from decimal import ROUND_HALF_EVEN, Decimal, localcontext

from ohmni_fieldcraft.calculations.ampacity_math import (
    adjusted_ampacity,
    ordinary_load_requirements,
)
from ohmni_fieldcraft.calculations.electrical_power import PRECISION, display
from ohmni_fieldcraft.calculations.feeder_ampacity import calculate as feeder_values
from ohmni_fieldcraft.calculations.feeder_ampacity import load_currents
from ohmni_fieldcraft.contracts.electrical import calculation_context
from ohmni_fieldcraft.contracts.feeder_protection import (
    FeederProtectionInput,
    FeederProtectionValues,
)

REQUIRED = ("candidate_device_and_standard_rating_confirmed", "voltage_poles_and_ordinary_inverse_time_application_confirmed",
            "interrupting_and_shortcircuit_applicability_independently_confirmed", "copper_8awg_or_larger_not_2404d_confirmed")
EXCLUDED = ("next_size_2404b_reliance_requested", "adjustable_trip_or_nonstandard_device_present",
            "service_or_grounded_conductor_protection_requested", "power_loss_hazard_or_emergency_special_scope_present",
            "tap_secondary_cord_fixture_or_other_2403_2404_special_application_present")


def calculate(request: FeederProtectionInput) -> FeederProtectionValues:
    reasons = []
    basis = feeder_values(request.feeder_basis)
    if not basis.ordinary_path_supported_by_inputs:
        reasons += ["Established feeder basis held: " + item for item in basis.reasons]
    if request.feeder_basis.system != "ac":
        reasons.append("Only the source-confirmed ordinary AC feeder scope is implemented.")
    if not request.direct_no_next_size_path_selected:
        reasons.append("Direct no-next-size protection path not selected.")
    for field in REQUIRED:
        if getattr(request, field) is not True:
            reasons.append(f"{field}: not confirmed.")
    for field in EXCLUDED:
        if getattr(request, field) is not False:
            reasons.append(f"{field}: present or unknown; unsupported.")
    if Decimal(request.candidate_rating_a) > 800:
        reasons.append("Candidate is outside the implemented800A-or-less scope; no other category is inferred.")
    if reasons:
        return FeederProtectionValues(disposition="withheld_unsupported_or_unknown", reasons=reasons)
    with localcontext(calculation_context()) as context:
        context.prec = PRECISION
        context.rounding = ROUND_HALF_EVEN
        feeder = request.feeder_basis
        continuous, noncontinuous, _, _ = load_currents(feeder)
        floor, maximum = ordinary_load_requirements(continuous, noncontinuous)
        lower = floor if floor is not None else maximum
        base = Decimal(feeder.supplied_31014_ampacity_a)
        adjusted = adjusted_ampacity(feeder.supplied_adjusted_ampacity_a, feeder.adjustment_base_ampacity_a,
                                    feeder.temperature_correction_factor, feeder.conductor_count_adjustment_factor)
        upper, candidate = min(base, adjusted), Decimal(request.candidate_rating_a)
        below, above = candidate < lower, candidate > upper
        return FeederProtectionValues(disposition="strict_ordinary_thermal_envelope_study_only", reasons=[],
                                      ordinary_load_minimum_device_rating_a=display(lower), conductor_base_ampacity_a=display(base),
                                      conductor_adjusted_ampacity_a=display(adjusted), direct_conductor_protection_upper_a=display(upper),
                                      candidate_below_load_minimum=below, candidate_above_direct_conductor_upper=above,
                                      candidate_within_strict_envelope=not below and not above)
