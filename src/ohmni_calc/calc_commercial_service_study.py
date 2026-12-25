"""Ordinary three-phase commercial service with edition-checked inputs."""

import re
from dataclasses import dataclass
from decimal import (
    ROUND_CEILING,
    ROUND_HALF_EVEN,
    Context,
    Decimal,
    DivisionByZero,
    InvalidOperation,
    Overflow,
    localcontext,
)
from fractions import Fraction
from math import ceil

from . import tables
from .commercial_edition_sources import COPPER_SIZES, SUPPORTED_EDITIONS, reviewed_rules, reviewed_table
from .commercial_phasors import CONTINUOUS_FACTOR, add, magnitude, weighted_class_current, wye_currents
from .core import Result, register
from .service_rating_math import direct_service_current_comparison

PHASES = ("A", "B", "C")
CONNECTIONS = ("A-N", "B-N", "C-N", "A-B", "B-C", "C-A")
D = Decimal
ORDINARY_SERVICE_MINIMUM_A = D(60)
METHOD_ID = "commercial-service-study-v7"
# Recognize explicit citations in the schedule source text, never a bare year.
LOAD_BASIS_EDITION_CITATION = re.compile(
    r"\b(?:(\d{4})\s+(?:NEC|Article\s+220)|NEC\s+(\d{4}))\b", re.IGNORECASE,
)
REQUIRED_RULES = (
    "Service load and rating",
    "Neutral sizing",
    "Current-carrying conductor count",
    "Direct service protection",
    "Equipment comparison",
)
STUDY_CONTEXT = Context(
    prec=80, rounding=ROUND_HALF_EVEN, Emin=-999999, Emax=999999, capitals=1, clamp=0,
    flags=[], traps=[InvalidOperation, DivisionByZero, Overflow],
)

EXAMPLE = {
    "nec_edition": 2023,
    "line_to_line_voltage_v": "208",
    "line_to_neutral_voltage_v": "120",
    "system_basis": "ABC four-wire wye",
    "load_basis": "Fictional complete 2023 Article 220 service load schedule L-01, per-phase demand before continuous multiplier",
    "load_basis_edition": 2023,
    "load_basis_established": True,
    "loads": [
        {"connection": "A-N", "apparent_va": "3600", "power_factor": "1", "reactive_direction": "unity",
         "classification": "continuous", "source": "Fictional retail lighting, L-01 row 1"},
        {"connection": "B-N", "apparent_va": "2400", "power_factor": "1", "reactive_direction": "unity",
         "classification": "noncontinuous", "source": "Fictional receptacle demand, L-01 row 2"},
        {"connection": "C-A", "apparent_va": "2080", "power_factor": "1", "reactive_direction": "unity",
         "classification": "noncontinuous", "source": "Fictional equipment, L-01 row 3"},
    ],
    "phase_harmonic_bound_a": {"A": "0", "B": "0", "C": "0"},
    "neutral_harmonic_bound_a": "0",
    "harmonic_basis": "Fictional study establishes these conservative RMS bounds",
    "installation_basis": "Fictional one ordinary service under 230.79(D), one copper set in raceway, 90 C listed conductors, 75 C listed terminals, applicable local amendments and direct protection checked",
    "ordinary_installation_confirmed": True,
    "phase_conductor_size": "4",
    "neutral_conductor_size": "6",
    "ambient_c": 30,
    "current_carrying_conductors": 4,
    "neutral_minimum_a": "50",
    "neutral_minimum_basis": "Fictional independently established unreduced neutral and service grounded-conductor minimum confirmed for this conductor",
    "service_device_a": "70",
    "service_equipment_limit_a": "100",
    "device_basis": "Fictional listed fixed-trip device and equipment at actual voltage, direct 230.90(A), no next-size or other exception",
    "fault": {
        "available_a": "10000",
        "interrupting_a": "22000",
        "equipment_sccr_a": "25000",
        "complete_terminal_basis_confirmed": True,
        "source": "Fictional complete maximum fault study at device and equipment terminals, with independently confirmed actual-voltage nameplate ratings",
    },
}


@dataclass(frozen=True)
class Load:
    connection: str
    apparent_va: str
    power_factor: str
    reactive_direction: str
    classification: str


def amount(inputs, key, optional=False, label=None):
    """A nonnegative plain decimal. `label` names the value in a refusal when the key alone would not say where it is."""
    label = label or key
    value = inputs.get(key)
    if value is None and optional:
        return None
    if type(value) not in (int, float, str):
        raise ValueError(f"Supply {label} as a nonnegative number.")
    if not re.fullmatch(r"(?:0|[1-9][0-9]{0,9})(?:\.[0-9]{1,12})?", str(value)):
        raise ValueError(f"Supply {label} as a plain decimal with at most 12 fractional digits.")
    try:
        amount_value = D(str(value))
    except ArithmeticError:
        raise ValueError(f"Supply {label} as a nonnegative number.") from None
    if not amount_value.is_finite() or not 0 <= amount_value <= 10**9:
        raise ValueError(f"Supply {label} as a nonnegative number within the supported range.")
    return amount_value


def rating(inputs, key, label=None):
    """An optional rating or fault current. Zero is never a real value: it is a typo or a stand-in for unknown."""
    value = amount(inputs, key, optional=True, label=label)
    if value == 0:
        raise ValueError(f"{label or key} is zero. A zero rating or fault current is a typo or a stand-in for "
                         f"unknown: read it back from its source, or leave {label or key} out if it is not known yet.")
    return value


def trace(inputs, key):
    value = inputs.get(key)
    return value.strip() if isinstance(value, str) and value.strip() else None


def load_rows(inputs):
    entries = inputs.get("loads")
    # An empty list records that no established schedule is in hand yet; the demand basis then holds.
    least = 1 if inputs.get("load_basis_established") is True else 0
    if not isinstance(entries, list) or not least <= len(entries) <= 200:
        raise ValueError("Supply one to 200 phase-assigned commercial loads.")
    for row, entry in enumerate(entries, 1):
        if not isinstance(entry, dict):
            raise ValueError(f"Load row {row} must be a named set of facts.")
        connection = entry.get("connection")
        direction = entry.get("reactive_direction")
        classification = entry.get("classification")
        if connection not in CONNECTIONS or classification not in ("continuous", "noncontinuous"):
            raise ValueError(f"Load row {row} needs a supported phase connection and its continuous classification.")
        va = amount(entry, "apparent_va", label=f"apparent_va for load row {row}")
        pf = amount(entry, "power_factor", label=f"power_factor for load row {row}")
        if not 0 < pf <= 1 or direction not in ("unity", "leading", "lagging") or (pf == 1) != (direction == "unity"):
            raise ValueError(f"Load row {row}: use fundamental displacement PF. PF 1 needs unity and PF below 1 "
                             "needs leading or lagging.")
        yield Load(connection, str(va), str(pf), direction, classification), trace(entry, "source")


def show(value, upward=False):
    if isinstance(value, Fraction):
        if upward:
            # Round the exact current up to the worksheet's twelve decimal places.
            return format(D(ceil(value * 10**12)).scaleb(-12).normalize(), "f")
        value = D(value.numerator) / D(value.denominator)
    rounding = ROUND_CEILING if upward else None
    return format(value.quantize(D("0.000000000001"), rounding=rounding).normalize(), "f")


def _exact(value) -> Fraction:
    return value if isinstance(value, Fraction) else Fraction(value if isinstance(value, float) else D(value))


def said(value, places=2):
    """A current for people to read, to the hundredth of an amp with a half rounded up, as the worked examples print
    it (99.11 A, 171.28 A). The answer fields keep `show`'s twelve places."""
    n = (_exact(value) * 10**places + Fraction(1, 2)).__floor__()
    return format(D(n).scaleb(-places).normalize(), "f")


def said_pair(have, need):
    """Both sides of a 'have at least need' check, at the fewest decimals (from the hundredth) whose printed figures
    agree with the verdict: never 136 A against 136 A for a check that fails by a hair."""
    ok = _exact(have) >= _exact(need)
    for places in range(2, 13):
        a, b = said(have, places), said(need, places)
        if (D(a) >= D(b)) == ok:
            return a, b
    return show(have), show(need, upward=True)


def said_against(have, *needs):
    """`have` and each need at the fewest decimals (from the hundredth) whose printed figures agree with every
    'have at least need' verdict."""
    for places in range(2, 13):
        texts = [said(have, places)] + [said(n, places) for n in needs]
        if all((D(texts[0]) >= D(t)) == (_exact(have) >= _exact(n)) for t, n in zip(texts[1:], needs)):
            return texts
    return [show(have)] + [show(n, upward=True) for n in needs]


@dataclass(frozen=True)
class PhaseNeed:
    """A phase requirement worked two ways. `angled` adds each load's current at its phase angle, the way a panel
    schedule counts a phase. `straight` adds every current as if they were in line, the safe bound when loads may
    not run together at their stated power factors. Each is the heaviest phase, or the ordinary service minimum."""
    angled: Fraction
    straight: Fraction
    angled_phase: str
    straight_phase: str

    @classmethod
    def heaviest(cls, angled, straight):
        pa, ps = max(PHASES, key=lambda p: angled[p]), max(PHASES, key=lambda p: straight[p])
        return cls(_exact(angled[pa]), _exact(straight[ps]), pa, ps)

    @property
    def minimum(self):
        return self.straight <= ORDINARY_SERVICE_MINIMUM_A

    def need(self, which):
        return max(getattr(self, which), _exact(ORDINARY_SERVICE_MINIMUM_A))

    def state(self, have, ceiling=None):
        """pass when the straight sum fits, fail when the figure with the angles does not, else marginal."""
        def fits(which):
            return self.need(which) <= _exact(have) and (ceiling is None or _exact(have) <= _exact(ceiling))
        return "pass" if fits("straight") else "marginal" if fits("angled") else "fail"

    def words(self, have, marginal=False):
        """`have` and what it is compared with, in figures that agree with the verdict."""
        if self.minimum:
            have_text, need_text = said_against(have, self.need("straight"))
            return have_text, f"the {need_text} A ordinary service minimum"
        have_text, angled, straight = said_against(have, self.angled, self.straight)
        if angled == straight:
            return have_text, f"{straight} A on phase {self.straight_phase}, the same with the phase angles or added straight"
        where = (f"phase {self.straight_phase}" if self.angled_phase == self.straight_phase
                 else f"phase {self.angled_phase} with the angles, phase {self.straight_phase} straight")
        joined = "but not" if marginal else "and"
        return have_text, f"{angled} A with the phase angles {joined} {straight} A added straight ({where})"

    def settles(self):
        return (f" What settles it: the engineer's demand for phase {self.straight_phase}. With the phase angles "
                "is how a panel schedule counts a phase; added straight is this method's safe bound for loads that "
                "may not run together at their stated power factors.")


def phase_check(result, name, have, need):
    state = need.state(have)
    have_text, need_text = need.words(have, marginal=state == "marginal")
    if state == "marginal":
        result.check(name, True, f"MARGINAL: {have_text} A covers {need_text}." + need.settles())
    else:
        result.check(name, state == "pass", f"{have_text} A compared with {need_text}")


@dataclass(frozen=True)
class NeutralNeed:
    """The neutral requirement worked two ways. `straight` adds every line-to-neutral current on all three phases,
    with the 125 percent and the harmonic bound: safe, and far over a balanced board's real neutral. `floor` is the
    least the neutral has to carry: the heaviest one phase's line-to-neutral current (the maximum unbalance of
    220.61), or the supplied minimum. A neutral passes only on the first and fails only on the second."""
    floor: Fraction
    straight: Fraction
    floor_is_minimum: bool

    def check(self, result, name, have):
        if _exact(have) >= self.straight:
            result.check(name, True, "{} A compared with {} A".format(*said_pair(have, self.straight)))
            return
        have_text, floor, straight = said_against(have, self.floor, self.straight)
        what = "as the supplied minimum" if self.floor_is_minimum else "on the heaviest phase"
        if _exact(have) >= self.floor:
            result.check(name, True, f"MARGINAL: {have_text} A covers {floor} A {what} but not {straight} A added "
                                     "straight over all three phases. What settles it: the engineer's maximum unbalanced "
                                     "load (220.61), with the harmonics, for this load schedule.")
        else:
            result.check(name, False, f"{have_text} A compared with {floor} A {what} and {straight} A added straight")


def neutral_need(items, ln, upper, minimum):
    """The least and the safe-bound neutral requirement, in the caller's Decimal context."""
    heaviest = max(_exact(magnitude(wye_currents((load for load, _ in items if load.connection == f"{p}-N"),
                                                 str(D(3).sqrt() * ln), str(ln)).neutral)) for p in PHASES)
    straight, least = max(_exact(minimum), _exact(upper)), _exact(minimum)
    return NeutralNeed(min(max(heaviest, least), straight), straight, least >= heaviest)


def demand_basis_gap(edition, load_basis, load_basis_edition, load_confirmed, items, system):
    """What the load schedule still needs before the study can use it, or None."""
    if type(load_basis_edition) is not int or load_basis_edition not in SUPPORTED_EDITIONS:
        return ("Confirm the schedule's edition from its source and enter that integer year in load_basis_edition. "
                f"This study uses NEC {edition} and requires a matching schedule.")
    if load_basis_edition != edition:
        return (f"The supplied load_basis_edition is NEC {load_basis_edition}, but the study uses NEC {edition}. "
                "Confirm a complete schedule for the study edition.")
    cited_editions = {int(before or after) for before, after in LOAD_BASIS_EDITION_CITATION.findall(load_basis or "")}
    conflicting_editions = sorted(cited_editions - {load_basis_edition})
    if conflicting_editions:
        citations = ", ".join(f"NEC {year}" for year in conflicting_editions)
        return (f"The load schedule source cites {citations} and load_basis_edition says NEC {load_basis_edition}. "
                "Resolve the discrepancy against the original schedule.")
    missing = []
    if not load_confirmed:
        missing.append("load_basis_established, once the engineer's phase-assigned demand schedule is in hand")
    if not load_basis:
        missing.append("load_basis citing that schedule")
    if not items:
        missing.append("loads, each phase-assigned row of that schedule")
    unsourced = [str(row) for row, (_, source) in enumerate(items, 1) if not source]
    if unsourced:
        missing.append("a source for load rows " + ", ".join(unsourced))
    if not system or system.lower() != "abc four-wire wye":
        missing.append("system_basis confirming an ABC four-wire wye")
    if missing:
        return (f"Confirm the complete NEC {edition} load schedule, topology and each load source. "
                "Still needed: " + "; ".join(missing) + ".")
    return None


def applicability_gap(harmonic_basis, phase_harmonics, neutral_harmonics, neutral_minimum, neutral_source,
                      ordinary, installation):
    """What the sizing comparisons still need beyond the load schedule, or None."""
    missing = []
    if not harmonic_basis or len(phase_harmonics) != 3 or None in phase_harmonics.values() or neutral_harmonics is None:
        missing.append("harmonic_basis with phase_harmonic_bound_a for A, B and C and neutral_harmonic_bound_a "
                       "(the engineer's harmonic basis)")
    if neutral_minimum is None or not neutral_source:
        missing.append("neutral_minimum_a with neutral_minimum_basis (the engineer's neutral calculation)")
    if not ordinary or not installation:
        missing.append("ordinary_installation_confirmed with installation_basis (insulation, design ambient, "
                       "current-carrying conductor count, terminal ratings and local amendments)")
    if missing:
        return ("Confirm harmonic bounds, the independent neutral minimum and the ordinary installation and amendment "
                "scope. Still needed: " + "; ".join(missing) + ".")
    return None


def fault_checks(result, available, interrupting, sccr, source, confirmed):
    """Compare the ratings with the available fault current only on a complete, confirmed terminal record."""
    stated = ((available, "available", "fault.available_a, the maximum available fault current at the studied terminals"),
              (interrupting, "device interrupting rating",
               "fault.interrupting_a, the device interrupting rating at actual voltage from the approved equipment"),
              (sccr, "equipment SCCR",
               "fault.equipment_sccr_a, the equipment short-circuit current rating at actual voltage from the approved equipment"))
    missing = [need for value, _, need in stated if value is None]
    if not source:
        missing.append("fault.source naming the utility or engineering record for these values")
    if not confirmed:
        missing.append("fault.complete_terminal_basis_confirmed, after confirming the maximum applies at these terminals "
                       "and the ratings apply to this device and equipment")
    if missing:
        given = [f"{said(value)} A {label}" for value, label, _ in stated if value is not None]
        detail = ("Supply the complete maximum fault current at the studied terminals, the applicable actual-voltage "
                  "ratings, and their source. Set fault.complete_terminal_basis_confirmed when those facts have been "
                  "confirmed. Still needed: " + "; ".join(missing) + ".")
        if given:
            detail += " Stated so far, not compared: " + ", ".join(given) + "."
        result.check("Available fault current and equipment ratings", False, detail, state="hold")
        return
    result.check("Device interrupting rating", interrupting >= available,
                 "{} A versus {} A".format(*said_pair(interrupting, available)))
    result.check("Equipment SCCR threshold", sccr >= available, "{} A versus {} A".format(*said_pair(sccr, available)))


def read_fault(inputs):
    fault = inputs.get("fault")
    if fault is None:
        return None, None, None, None, False
    if not isinstance(fault, dict):
        raise ValueError("Fault evidence must be a named set of facts.")
    return (
        rating(fault, "available_a", "fault.available_a"),
        rating(fault, "interrupting_a", "fault.interrupting_a"),
        rating(fault, "equipment_sccr_a", "fault.equipment_sccr_a"),
        trace(fault, "source"),
        fault.get("complete_terminal_basis_confirmed") is True,
    )


def adjustment_factor(result, edition, ambient, count, neutral_exclusion_basis, neutral_harmonics):
    """The conductor-count factor for the after-adjustment comparisons, or None with the reason held.
    The terminal comparisons use the 75°C column alone and never wait on this."""
    gaps = []
    if ambient is None:
        gaps.append("Supply ambient_c, the 30°C design ambient including any applicable rooftop adder.")
    elif ambient != 30:
        gaps.append(f"The {ambient}°C design ambient needs a temperature correction this method does not apply. "
                    "It covers a 30°C design ambient including any applicable rooftop adder.")
    if type(count) is not int or count not in (3, 4):
        gaps.append("Supply three or four current-carrying conductors in the one set.")
    if gaps:
        result.check("Conductor adjustment", False,
                     " ".join(gaps) + " The terminal comparisons stand; the after-adjustment comparisons wait on this.",
                     state="hold")
        return None
    if count == 3 and (not neutral_exclusion_basis or neutral_harmonics != 0):
        result.check("Neutral exclusion from conductor count", False,
                     "To use three current-carrying conductors, supply a neutral_exclusion_basis confirming "
                     "the neutral carries only imbalance and nonlinear loads are not predominant. "
                     "This study also requires a zero neutral harmonic bound to exclude the neutral.",
                     state="hold")
        return None
    if count == 3:
        return D(1)
    if not reviewed_table(result, edition, "bundling_adjustment"):
        return None
    return D(str(tables.lookup("bundling_adjustment", "4-6", "factor")))


def conductor_checks(
    result, edition, pre, post, neutral_required, size, neutral_size, ambient, count,
    *, neutral_exclusion_basis, neutral_harmonics,
):
    """Return the phase conductor's ampacity ceiling for the protection check and whether it includes the adjusted
    ampacity, or (None, False). An open adjustment holds only the after-adjustment comparisons: a terminal failure
    does not depend on the ambient or the conductor count and stays visible."""
    if (not isinstance(size, str) or size not in COPPER_SIZES
            or not isinstance(neutral_size, str) or neutral_size not in COPPER_SIZES):
        result.check("Conductor ampacity", False,
                     "Supply reviewed copper sizes for the phase and neutral conductors.", state="hold")
        return None, False
    if not reviewed_table(result, edition, "ampacity_cu"):
        return None, False
    factor = adjustment_factor(result, edition, ambient, count, neutral_exclusion_basis, neutral_harmonics)
    phase_base, neutral_base = terminal_ampacity(size), terminal_ampacity(neutral_size)
    if factor is None:
        result.answer.update({
            "phase_terminal_ampacity_a": show(phase_base),
            "neutral_terminal_ampacity_a": show(neutral_base),
        })
        waits = "Waits on the conductor adjustment above."
        phase_check(result, "Phase conductor at terminals", phase_base, pre)
        result.check("Phase conductor after adjustment", False, waits, state="hold")
        neutral_required.check(result, "Neutral conductor at terminals", neutral_base)
        result.check("Neutral conductor after adjustment", False, waits, state="hold")
    else:
        phase_adjusted, neutral_adjusted = adjusted_ampacity(size, factor), adjusted_ampacity(neutral_size, factor)
        result.answer.update({
            "current_carrying_conductors": count,
            "phase_terminal_ampacity_a": show(phase_base),
            "phase_adjusted_ampacity_a": show(phase_adjusted),
            "neutral_terminal_ampacity_a": show(neutral_base),
            "neutral_adjusted_ampacity_a": show(neutral_adjusted),
        })
        count_basis = ("Three phase conductors with source-confirmed eligibility to exclude the neutral." if count == 3
                       else "Three phase conductors and the neutral counted for adjustment.")
        result.step("Apply the confirmed conductor count", count_basis, f"{count} current-carrying conductors")
        result.step("Apply conductor adjustment", "90°C ampacity × conductor-count factor", str(factor))
        phase_check(result, "Phase conductor at terminals", phase_base, pre)
        phase_check(result, "Phase conductor after adjustment", phase_adjusted, post)
        neutral_required.check(result, "Neutral conductor at terminals and after adjustment",
                               min(neutral_base, neutral_adjusted))
    if reviewed_table(result, edition, "supply_side_bonding_jumper"):
        check_grounded_conductor(result, size, neutral_size)
    if factor is None:
        return phase_base, False
    return min(phase_base, phase_adjusted), True


def terminal_ampacity(size):
    return D(tables.lookup("ampacity_cu", size, "75C"))


def adjusted_ampacity(size, factor):
    return D(tables.lookup("ampacity_cu", size, "90C")) * factor


def copper_size_order(size: str) -> tuple[int, int]:
    # The pinned thresholds are either supported AWG sizes or larger kcmil sizes.
    if size in COPPER_SIZES:
        return 0, COPPER_SIZES.index(size)
    return 1, int(size)


def check_grounded_conductor(result, phase_size, neutral_size):
    for row in ("row 1", "row 2", "row 3", "row 4"):
        largest = tables.lookup("supply_side_bonding_jumper", row, "copper phase up to")
        if copper_size_order(phase_size) <= copper_size_order(largest):
            minimum = tables.lookup("supply_side_bonding_jumper", row, "copper jumper")
            result.answer["grounded_conductor_minimum_size"] = minimum
            result.check("Grounded conductor minimum size", copper_size_order(neutral_size) >= copper_size_order(minimum),
                         f"{neutral_size} AWG copper compared with {minimum} AWG copper minimum from Table 250.102(C)(1)")
            return
    result.check("Grounded conductor minimum size", False, "The phase conductor is outside the reviewed rows.", state="hold")


def load_currents(result, items, ll, ln):
    """Fundamental phase and neutral currents from the established, phase-assigned schedule."""
    if not 0 < ln <= ll <= 1000 or abs(ll - D(3).sqrt() * ln) > ll * D("0.02"):
        raise ValueError("The supplied voltages do not fit an ordinary ABC four-wire wye within this method's limits.")
    raw = wye_currents((load for load, _ in items), str(ll), str(ln))
    result.answer.update({
        "phase_fundamental_a": {p: show(magnitude(add(raw.phase[p]["continuous"], raw.phase[p]["noncontinuous"]))) for p in PHASES},
        "neutral_fundamental_a": show(magnitude(raw.neutral)),
    })
    return raw


@register("commercial-service-study", "Ordinary commercial wye load, neutral, ampacity and service protection.",
          EXAMPLE, contract=True, method_edition=2023, supported_editions=SUPPORTED_EDITIONS, independent_checks=True)
def calculate(inputs, *, edition):
    ll, ln = amount(inputs, "line_to_line_voltage_v"), amount(inputs, "line_to_neutral_voltage_v")
    load_basis = trace(inputs, "load_basis")
    load_basis_edition = inputs.get("load_basis_edition")
    system = trace(inputs, "system_basis")
    load_confirmed = inputs.get("load_basis_established") is True
    items = list(load_rows(inputs))
    harmonics = inputs.get("phase_harmonic_bound_a")
    if harmonics is not None and (not isinstance(harmonics, dict) or set(harmonics) != set(PHASES)):
        raise ValueError("Supply a conservative RMS harmonic bound for each phase A, B and C.")
    phase_harmonics = ({p: amount(harmonics, p, optional=True, label=f"phase_harmonic_bound_a {p}") for p in PHASES}
                       if harmonics is not None else {})
    neutral_harmonics = amount(inputs, "neutral_harmonic_bound_a", optional=True)
    harmonic_basis = trace(inputs, "harmonic_basis")
    installation = trace(inputs, "installation_basis")
    ordinary = inputs.get("ordinary_installation_confirmed") is True
    phase_size, neutral_size = inputs.get("phase_conductor_size"), inputs.get("neutral_conductor_size")
    ambient, count = amount(inputs, "ambient_c", optional=True), inputs.get("current_carrying_conductors")
    neutral_exclusion_basis = trace(inputs, "neutral_exclusion_basis")
    neutral_minimum = amount(inputs, "neutral_minimum_a", optional=True)
    neutral_source = trace(inputs, "neutral_minimum_basis")
    device = amount(inputs, "service_device_a", optional=True)
    equipment_limit = rating(inputs, "service_equipment_limit_a")
    device_source = trace(inputs, "device_basis")
    available, interrupting, sccr, fault_source, fault_confirmed = read_fault(inputs)
    title = f"{edition} ordinary commercial service study" if edition is not None else "Ordinary commercial service study"
    result = Result("commercial-service-study", title, {}, {"method_id": METHOD_ID})
    result.warn("Scope: one ordinary ABC wye service. Separate utility, equipment and installation review is required.")
    if edition is None:
        result.check("Commercial service code basis", False,
                     "Establish a supported NEC edition before making this code comparison.", state="hold")
        return result
    result.answer["study edition"] = f"NEC {edition}"
    if not reviewed_rules(result, edition, REQUIRED_RULES):
        return result
    result.warn("The Article 220 demands and neutral minimum are independently supplied. Each phase is worked two "
                "ways: with the phase angles, the way a panel schedule counts a phase, and with every load's current "
                "added straight, a safe bound. A phase comparison passes only on the straight sum and fails on the "
                "figure with the angles; between the two it is MARGINAL and goes to the engineer. The neutral passes only "
                "on the straight sum over all three phases, fails only when it cannot carry the heaviest one phase or "
                "the supplied minimum, and takes no allowed neutral reduction. Next-size and series-rating exceptions are "
                "outside this method.")
    # Each gate holds only the checks that depend on it. The fault comparison depends on none of them.
    demand_gap = demand_basis_gap(edition, load_basis, load_basis_edition, load_confirmed, items, system)
    if demand_gap:
        result.check("Commercial service demand basis", False,
                     demand_gap + " The load, conductor and protection comparisons wait on this.", state="hold")
    sizing_gap = applicability_gap(harmonic_basis, phase_harmonics, neutral_harmonics, neutral_minimum,
                                   neutral_source, ordinary, installation)
    if sizing_gap:
        result.check("Ampacity and protection applicability", False,
                     sizing_gap + " The conductor and protection comparisons wait on this.", state="hold")
    with localcontext(STUDY_CONTEXT):
        raw = load_currents(result, items, ll, ln) if demand_gap is None else None
        if raw is not None and sizing_gap is None:
            # The study cannot assume that different loads switch together or cancel at maximum demand.
            phase_harmonic = {p: Fraction(phase_harmonics[p]) for p in PHASES}
            continuous_weight = Fraction(CONTINUOUS_FACTOR)
            phase_loads = {p: sum(raw.phase_magnitude_sums[p].values()) + phase_harmonic[p] for p in PHASES}
            phase_floors = {
                p: raw.phase_magnitude_sums[p]["noncontinuous"]
                + continuous_weight * (raw.phase_magnitude_sums[p]["continuous"] + phase_harmonic[p])
                for p in PHASES
            }
            # The same phases with each class's currents added at their angles. Never above the straight sums.
            angled_floors = {p: weighted_class_current(raw.phase[p], raw.phase_magnitude_sums[p], phase_harmonics[p])
                             for p in PHASES}
            angled_loads = {p: min(_exact(magnitude(raw.phase[p]["continuous"]))
                                   + _exact(magnitude(raw.phase[p]["noncontinuous"])) + phase_harmonic[p],
                                   phase_loads[p]) for p in PHASES}
            pre = PhaseNeed.heaviest(angled_floors, phase_floors)
            post = PhaseNeed.heaviest(angled_loads, phase_loads)
            neutral_upper = (raw.neutral_magnitude_sums["noncontinuous"]
                             + continuous_weight * (raw.neutral_magnitude_sums["continuous"] + Fraction(neutral_harmonics)))
            neutral = max(neutral_minimum, neutral_upper)
            result.step("Conservative neutral sizing bound",
                        "Sum line-to-neutral current magnitudes with continuous and harmonic allowances, then compare with the sourced minimum",
                        f"{said(neutral_upper)} A versus {said(neutral_minimum)} A",
                        f"{said(neutral)} A")
            result.step("Phase currents, two ways",
                        "With the phase angles: 1.25 x (|continuous phasor sum| + harmonic) + |noncontinuous phasor "
                        "sum| at the terminals, and |continuous| + |noncontinuous| + harmonic after adjustment. "
                        "Added straight: the same with every load's current magnitude summed, the safe bound.",
                        f"phase {pre.straight_phase}: {said(pre.angled)} A with the angles, {said(pre.straight)} A "
                        f"straight; after adjustment {said(post.angled)} A and {said(post.straight)} A")
            result.answer.update({
                "phase_pre_adjustment_floors_a": {p: show(v, upward=True) for p, v in phase_floors.items()},
                "phase_post_adjustment_loads_a": {p: show(v, upward=True) for p, v in phase_loads.items()},
                "phase_pre_adjustment_with_angles_a": {p: show(_exact(v), upward=True) for p, v in angled_floors.items()},
                "phase_post_adjustment_with_angles_a": {p: show(v, upward=True) for p, v in angled_loads.items()},
                "conservative_neutral_requirement_a": show(neutral, upward=True),
            })
            upper, adjusted = conductor_checks(
                result, edition, pre, post, neutral_need(items, ln, neutral_upper, neutral_minimum), phase_size, neutral_size, ambient, count,
                neutral_exclusion_basis=neutral_exclusion_basis, neutral_harmonics=neutral_harmonics,
            )
            if upper is None or not device_source or device is None or not 60 <= device <= 200 or equipment_limit is None:
                detail = "Supply a supported fixed-trip candidate and separately verified installation and equipment limits."
                if upper is None:
                    detail += " This comparison waits on the conductor checks above."
                result.check("Direct service protection", False, detail, state="hold")
            elif reviewed_table(result, edition, "standard_ocpd"):
                if device not in tables.lookup("standard_ocpd", "ratings"):
                    result.check("Direct service protection", False, "This method only checks standard fixed-trip ratings.", state="hold")
                else:
                    ceiling = direct_service_current_comparison(device, pre.need("straight"), upper, equipment_limit)[1]
                    state = pre.state(device, ceiling)
                    device_text, need_text = pre.words(device, marginal=state == "marginal")
                    detail = (f"{device_text} A candidate covers {need_text}; " if state == "marginal"
                              else f"{device_text} A candidate; needs {need_text}; ")
                    settles = pre.settles() if state == "marginal" else ""
                    if adjusted:
                        detail += f"{said_pair(ceiling, device)[0]} A conductor/equipment ceiling"
                        if state == "marginal":
                            result.check("Direct service protection", True, "MARGINAL: " + detail + "." + settles)
                        else:
                            result.check("Direct service protection", state == "pass", detail)
                    elif state == "fail":
                        # The adjusted ampacity can only lower this ceiling, so the failure stands without it.
                        result.check("Direct service protection", False,
                                     detail + f"{said_pair(ceiling, device)[0]} A terminal/equipment ceiling "
                                     "before any conductor adjustment")
                    else:
                        result.check("Direct service protection", False,
                                     detail + f"{said_pair(ceiling, device)[0]} A terminal/equipment ceiling. "
                                     "The adjusted conductor ampacity can lower that ceiling, so this comparison "
                                     "waits on the conductor adjustment above.", state="hold")
        fault_checks(result, available, interrupting, sccr, fault_source, fault_confirmed)
    return result
