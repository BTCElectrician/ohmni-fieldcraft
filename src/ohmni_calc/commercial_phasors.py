"""Shared fundamental RMS phasors for source-confirmed ABC wye loads."""
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from typing import Iterable, Protocol

D = Decimal
Phasor = tuple[Decimal, Decimal]
CONTINUOUS_FACTOR = D("1.25")


class WyeLoad(Protocol):
    connection: str
    apparent_va: str
    power_factor: str
    reactive_direction: str
    classification: str


@dataclass(frozen=True)
class WyeCurrents:
    phase: dict[str, dict[str, Phasor]]
    neutral: Phasor
    neutral_by_class: dict[str, Phasor]
    neutral_phase_bound: dict[str, Decimal]
    phase_magnitude_sums: dict[str, dict[str, Fraction]]
    neutral_magnitude_sums: dict[str, Fraction]


def add(x, y):
    return x[0] + y[0], x[1] + y[1]


def multiply(x, y):
    return x[0] * y[0] - x[1] * y[1], x[0] * y[1] + x[1] * y[0]


def magnitude(x):
    return (x[0] * x[0] + x[1] * x[1]).sqrt()


def weighted_class_current(vectors: dict[str, Phasor], sums: dict[str, Fraction], harmonic: Decimal) -> Decimal:
    """Weight class magnitudes separately, preserving cancellation within each class."""
    weighted = magnitude(vectors["noncontinuous"]) + CONTINUOUS_FACTOR * (
        magnitude(vectors["continuous"]) + harmonic
    )
    # The triangle inequality bounds each vector magnitude by its exact sum of load magnitudes.
    # Aligned rows attain that bound. Dividing the two classes separately can round above it.
    bound = sums["noncontinuous"] + Fraction(CONTINUOUS_FACTOR) * (sums["continuous"] + Fraction(harmonic))
    return min(weighted, D(bound.numerator) / D(bound.denominator))


def wye_currents(loads: Iterable[WyeLoad], line_to_line_voltage_v: str,
                 line_to_neutral_voltage_v: str) -> WyeCurrents:
    """Evaluate previously validated loads in the caller's Decimal context."""
    half, root = D('0.5'), D(3).sqrt() / 2
    v = {'A': (D(1), D(0)), 'B': (-half, -root), 'C': (-half, root)}
    currents = {p: {'continuous': (D(0), D(0)), 'noncontinuous': (D(0), D(0))} for p in v}
    neutral = (D(0), D(0))
    neutral_by_class = {'continuous': (D(0), D(0)), 'noncontinuous': (D(0), D(0))}
    neutral_ln_va = {p: Fraction(0) for p in v}
    phase_magnitude_sums = {p: {'continuous': Fraction(0), 'noncontinuous': Fraction(0)} for p in v}
    neutral_magnitude_sums = {'continuous': Fraction(0), 'noncontinuous': Fraction(0)}
    # Combine collinear loads before division. Three 3200 VA rows at 120 V
    # must give exactly the same boundary decision as one 9600 VA row.
    groups = {}
    for item in loads:
        key = (item.connection, D(item.power_factor), item.reactive_direction, item.classification)
        groups[key] = groups.get(key, Fraction(0)) + Fraction(D(item.apparent_va))
    for (connection, pf, reactive_direction, classification), group_va in groups.items():
        first, second = connection.split('-')
        reactive = (D(1) - pf * pf).sqrt()
        q = -reactive if reactive_direction == 'lagging' else reactive
        if reactive_direction == 'unity':
            q = D(0)
        if second == 'N':
            direction = v[first]
            voltage = D(line_to_neutral_voltage_v)
        else:
            difference = (v[first][0] - v[second][0], v[first][1] - v[second][1])
            scale = D(3).sqrt()
            direction = (difference[0] / scale, difference[1] / scale)
            voltage = D(line_to_line_voltage_v)
        exact_amp = group_va / Fraction(voltage)
        amp = D(exact_amp.numerator) / D(exact_amp.denominator)
        phasor = multiply(direction, (amp * pf, amp * q))
        phase_magnitude_sums[first][classification] += exact_amp
        currents[first][classification] = add(currents[first][classification], phasor)
        if second == 'N':
            neutral = add(neutral, phasor)
            neutral_by_class[classification] = add(neutral_by_class[classification], phasor)
            neutral_ln_va[first] += group_va * (Fraction(CONTINUOUS_FACTOR) if classification == 'continuous' else 1)
            neutral_magnitude_sums[classification] += exact_amp
        else:
            phase_magnitude_sums[second][classification] += exact_amp
            currents[second][classification] = add(currents[second][classification], (-phasor[0], -phasor[1]))
    neutral_ln_bound = {p: D(va.numerator) / D(va.denominator) / D(line_to_neutral_voltage_v)
                        for p, va in neutral_ln_va.items()}
    return WyeCurrents(currents, neutral, neutral_by_class, neutral_ln_bound, phase_magnitude_sums, neutral_magnitude_sums)
