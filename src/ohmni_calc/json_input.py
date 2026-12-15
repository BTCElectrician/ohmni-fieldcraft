"""Read calculation requests without losing conflicting fields or exact study quantities."""

import json
import math
from decimal import Decimal, InvalidOperation
from pathlib import Path


# Fields that the commercial method accepts as either numbers or exact decimal strings.
# Text evidence, edition selections, booleans and integer-only ratings must retain their types.
_STUDY_QUANTITIES = {
    "line_to_line_voltage_v", "line_to_neutral_voltage_v", "apparent_va", "power_factor",
    "A", "B", "C", "neutral_harmonic_bound_a", "ambient_c", "neutral_minimum_a",
    "service_device_a", "service_equipment_limit_a", "available_a", "interrupting_a",
    "equipment_sccr_a", "utility_demand_kw", "raceway_length_in_building_ft",
}


class _ExactNumber(str):
    """A JSON numeric token that would change value if loaded as a Python float."""


def _study_float(token: str) -> float | _ExactNumber:
    number = float(token)
    if not math.isfinite(number):
        raise ValueError("Supply a finite number within the commercial study's supported range.")
    try:
        exact = Decimal(token)
        rendered = str(number)
        if exact == Decimal(rendered) and "e" not in rendered:
            return number
    except InvalidOperation as error:
        raise ValueError("Commercial study number is outside the supported range.") from error
    # The study accepts plain decimal quantities through twelve places. Keep
    # tiny valid inputs readable and avoid expanding unbounded JSON exponents.
    if -12 <= exact.as_tuple().exponent <= 9:
        token = format(exact, "f")
    return _ExactNumber(token)


def _object(pairs: list) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON field {key!r}. Give one value from the governing source.")
        if isinstance(value, _ExactNumber):
            if key not in _STUDY_QUANTITIES:
                raise ValueError(f"Field {key!r} cannot represent this numeric input exactly.")
            value = str(value)
        result[key] = value
    return result


def _invalid_constant(token: str):
    raise ValueError(f"{token} is not a finite JSON value; use null for unknown")


def read_number_tokens(text: str):
    """Defer decimal conversion until the calculator for a JSON object is known."""
    try:
        return json.loads(text, parse_float=Decimal, object_pairs_hook=_object,
                          parse_constant=_invalid_constant)
    except InvalidOperation as error:
        raise ValueError("A JSON number is outside the supported decimal range.") from error


def convert_number_tokens(value, calculator: str = ""):
    """Apply the standalone reader's rules to one part of a mixed request."""
    if isinstance(value, Decimal):
        if calculator == "commercial-service-study":
            return _study_float(str(value))
        number = float(value)
        if not math.isfinite(number) or (number == 0 and not value.is_zero()):
            raise ValueError("A JSON number is outside the supported numeric range.")
        return number
    if isinstance(value, list):
        return [convert_number_tokens(item, calculator) for item in value]
    if isinstance(value, dict):
        return _object([(key, convert_number_tokens(item, calculator)) for key, item in value.items()])
    return value


def load_json(path, calculator: str = ""):
    parse_float = _study_float if calculator == "commercial-service-study" else float
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=_object,
                      parse_float=parse_float, parse_constant=_invalid_constant)
