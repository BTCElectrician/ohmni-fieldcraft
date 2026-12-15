"""T01: capacity comparisons and nameplate arithmetic, never installation approval."""

from decimal import Decimal, localcontext

from ohmni_fieldcraft.calculations.electrical_power import (
    PRECISION,
    apparent_power,
    display,
    phase_factor,
    power_values,
)
from ohmni_fieldcraft.contracts.electrical import (
    TransformerInput,
    TransformerValues,
    calculation_context,
)


def calculate(request: TransformerInput) -> TransformerValues:
    with localcontext(calculation_context()) as context:
        context.prec = PRECISION
        reasons = [f"{name}: {'unknown' if value is None else 'unsupported condition present'}"
                   for name, value in request.application.model_dump().items() if value is not False]
        load = power_values(request.load) if request.load is not None else None
        kva = apparent_power(request.load) if request.load is not None else None
        result = TransformerValues(load=load, disposition="withheld", reasons=reasons)
        unbalanced_current = (
            request.system == "balanced_three_phase" and request.application.unbalanced_load is True
            and request.load is not None and request.load.basis == "current_a"
        )
        if unbalanced_current:
            result.load = None
            result.reasons.append("Cannot infer an unbalanced three-phase load from one line current. "
                                  "Check the individual phase loads and their connections.")
        if request.mode == "size_from_load":
            if unbalanced_current:
                return result
            if kva is None or request.reserve_fraction is None:
                raise ValueError("sizing requires load and explicit user reserve fraction")
            required = kva * (1 + Decimal(request.reserve_fraction))
            result.required_capacity_kva = display(required)
            if required == 0:
                result.reasons.append("zero load does not establish a useful transformer size")
            if request.candidates is None:
                result.reasons.append("manufacturer candidate ratings and their source are missing")
            if not result.reasons and request.candidates:
                candidates = sorted(Decimal(value) for value in request.candidates.ratings_kva)
                candidate = next((value for value in candidates if value >= required), None)
                if candidate is None:
                    result.reasons.append("no supplied candidate covers the calculated capacity")
                else:
                    result.candidate_kva = display(candidate)
                    result.disposition = "capacity_candidate_only"
            return result
        if request.rated_kva is None:
            raise ValueError("nameplate calculation requires rated_kva")
        rating = Decimal(request.rated_kva)
        factor = phase_factor(request.system)
        result.rated_kva = request.rated_kva
        result.rated_primary_current_a = display(rating * 1000 / (factor * Decimal(request.primary_voltage_v)))
        result.rated_secondary_current_a = display(rating * 1000 / (factor * Decimal(request.secondary_voltage_v)))
        if unbalanced_current:
            return result
        if kva is not None:
            result.loading_percent = display(kva / rating * 100)
            result.capacity_exceeded = kva > rating
        result.disposition = "nameplate_arithmetic_only"
        return result
