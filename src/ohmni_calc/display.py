"""How a figure is printed for people. One place, so every calculator rounds the same way.

Electricians round a half up: 356.25 A is 356.3 A. Python's own formatting rounds the stored binary value to even,
which prints 356.2, so figures go through `half_up` instead.

A comparison is printed so it never looks like it says the opposite of its verdict: 84 A against a derated
83.984 A prints as 84 A against 83.98 A, not 84 A against 84.0 A, and a gap of 0.04 A prints as 0.04, not 0.0.
"""
from __future__ import annotations

from decimal import ROUND_FLOOR, ROUND_HALF_UP, Context, Decimal

MAX_PLACES = 9          # as far as figures are settled (SETTLE_PLACES)


# Binary arithmetic leaves a worked half a hair under or over (125 x 1.25 + 20 can come out 176.24999999999997).
# A figure is first settled to this many decimals, so a half that the arithmetic meant is rounded as a half.
SETTLE_PLACES = 9
# Room for every digit of any finite float to SETTLE_PLACES decimals: the default 28 digits would refuse 1e19.
_WIDE = Context(prec=400)


def _settled(x: float) -> Decimal:
    return Decimal(repr(float(x))).quantize(Decimal(1).scaleb(-SETTLE_PLACES), context=_WIDE)


def half_up(x: float, places: int = 1, commas: bool = True) -> str:
    """x to `places` decimals, a half rounded up (away from zero), with thousands commas."""
    d = _settled(x).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP, context=_WIDE)
    if d == 0:
        d = abs(d)          # never print -0.0
    return f"{d:,}" if commas else f"{d}"


def places_apart(a: float, b: float, places: int = 1) -> int:
    """The fewest decimals, from `places` up to MAX_PLACES, at which two different figures print differently.
    Figures that differ only past SETTLE_PLACES are binary noise: they print the same, at `places`."""
    p = places
    while _settled(a) != _settled(b) and half_up(a, p) == half_up(b, p) and p < MAX_PLACES:
        p += 1
    return p


def pair(a: float, b: float, places: int = 1) -> tuple:
    """Both figures of a comparison, at the same decimals, enough that unequal figures never print equal."""
    p = places_apart(a, b, places)
    return half_up(a, p), half_up(b, p)


def side_by_side(a: float, b: float, shown_a: str, shown_b: str) -> tuple:
    """Two figures of a failed comparison as the calculator prints them, unless that prints them equal, or in the
    wrong order: then both at the decimals that tell them apart (`pair`). 960.03 A over 960 A prints as 960.03 A
    against 960.00 A, not 960 A against 960 A. A passed comparison never needs it: rounding keeps a figure at or
    under its limit at or under it."""
    pa, pb = float(shown_a.replace(",", "")), float(shown_b.replace(",", ""))
    if (pa > pb) == (a > b) and (pa < pb) == (a < b):
        return shown_a, shown_b
    return pair(a, b)


def operands(compute, values, shown: str, places: int = 1, show=None) -> list:
    """The figures of a worked line printed so a person can redo it: each at `places` decimals, raised together
    (never past a figure's own decimals) until `compute` on the printed figures, printed by `show` (the tenth, a
    half up, by default), gives the printed result `shown`. 460.04 x 1.25 prints as 460.04 x 1.25 = 575.1 A, not
    460.0 x 1.25 = 575.1 A."""
    show = show or (lambda x: half_up(x, 1))

    def own(x):
        exponent = _settled(x).normalize(context=_WIDE).as_tuple().exponent
        return max(places, -exponent if isinstance(exponent, int) else places)

    for p in range(places, MAX_PLACES + 1):
        texts = [half_up(x, min(p, own(x))) for x in values]
        if show(compute(*(float(t.replace(",", "")) for t in texts))) == shown:
            return texts
    return [half_up(x, min(MAX_PLACES, own(x))) for x in values]


def gap(x: float, places: int = 1) -> str:
    """A difference such as 'over by' or 'under by': a figure that is not zero never prints as zero."""
    return half_up(x, places_apart(x, 0.0, places))


def at_most(x: float, places: int = 1, commas: bool = True) -> str:
    """A ceiling, such as the largest setting allowed, cut down to `places` decimals: rounding a maximum up would
    print a setting over the maximum. 147.958 A at most prints as 147.9 A."""
    d = _settled(x).quantize(Decimal(1).scaleb(-places), rounding=ROUND_FLOOR, context=_WIDE)
    if d == 0:
        d = abs(d)
    return f"{d:,}" if commas else f"{d}"


def never_zero(x: float, text: str) -> str:
    """A difference already formatted the calculator's own way (`text`), unless that reads as zero for a figure
    that is not: then the decimals that show it. Over by 0.04, not over by 0."""
    if x != 0 and float(text.replace(",", "")) == 0:
        return gap(abs(x)) if x > 0 else gap(x)
    return text
