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


def wye_currents(loads: Iterable[WyeLoad], line_to_line_voltage_v: str,
                 line_to_neutral_voltage_v: str) -> WyeCurrents:
    """Evaluate previously validated loads in the caller's Decimal context."""
    half, root = D('0.5'), D(3).sqrt() / 2
    v = {'A': (D(1), D(0)), 'B': (-half, -root), 'C': (-half, root)}
    currents = {p: {'continuous': (D(0), D(0)), 'noncontinuous': (D(0), D(0))} for p in v}
    neutral = (D(0), D(0))
    neutral_by_class = {'continuous': (D(0), D(0)), 'noncontinuous': (D(0), D(0))}
    neutral_ln_bound = {p: D(0) for p in v}
    phase_magnitude_sums = {p: {'continuous': Fraction(0), 'noncontinuous': Fraction(0)} for p in v}
    neutral_magnitude_sums = {'continuous': Fraction(0), 'noncontinuous': Fraction(0)}
    for item in loads:
        first, second = item.connection.split('-')
        pf = D(item.power_factor)
        reactive = (D(1) - pf * pf).sqrt()
        q = -reactive if item.reactive_direction == 'lagging' else reactive
        if item.reactive_direction == 'unity':
            q = D(0)
        if second == 'N':
            direction = v[first]
            voltage = D(line_to_neutral_voltage_v)
        else:
            difference = (v[first][0] - v[second][0], v[first][1] - v[second][1])
            scale = D(3).sqrt()
            direction = (difference[0] / scale, difference[1] / scale)
            voltage = D(line_to_line_voltage_v)
        va = D(item.apparent_va)
        amp = va / voltage
        exact_amp = Fraction(va) / Fraction(voltage)
        phasor = multiply(direction, (amp * pf, amp * q))
        phase_magnitude_sums[first][item.classification] += exact_amp
        currents[first][item.classification] = add(currents[first][item.classification], phasor)
        if second == 'N':
            neutral = add(neutral, phasor)
            neutral_by_class[item.classification] = add(neutral_by_class[item.classification], phasor)
            neutral_ln_bound[first] += amp * (CONTINUOUS_FACTOR if item.classification == 'continuous' else D(1))
            neutral_magnitude_sums[item.classification] += exact_amp
        else:
            phase_magnitude_sums[second][item.classification] += exact_amp
            currents[second][item.classification] = add(currents[second][item.classification], (-phasor[0], -phasor[1]))
    return WyeCurrents(currents, neutral, neutral_by_class, neutral_ln_bound, phase_magnitude_sums, neutral_magnitude_sums)
