"""The load-side busbar check shared by pv-interconnection and ess-interconnection.

One implementation of the bus arithmetic both calculators work: every source counted at 125 percent of its
continuous output current (a power control system setting counted the same way, in place of the inverters it
holds), added to the device that protects the bus, against 100 percent of the bus, against 120 percent where the
120 percent rule is open, and the sum of the breakers against the bus. The ways out (a smaller main, the most a
power control system may let through, the smallest bus) are worked on the option the board allows. Each
calculator keeps its own inputs, its own worksheet wording and its own parts (the solar breaker, the kW estimate and
the supply side for solar; the source rows and the backup panel for the battery).

The factors live in one table and the section pointers, by edition, in another. Both are keyed from memory and are
unverified; every worksheet lists them under "What to confirm on this job".
"""
from __future__ import annotations

from dataclasses import dataclass

from . import tables

FACTORS = "interconnection_busbar_factors"
SECTIONS = "interconnection_code_sections"

tables.TABLES.setdefault(FACTORS, {
    "basis": "rule",
    "believed_to_match": "The load-side bus rules of Article 705: every power source on the load side counts at 125 "
                         "percent of its continuous (rated) output current, added to the device that protects the "
                         "bus, against the bus rating; 120 percent of the bus is allowed with the source breakers at "
                         "the opposite end from the main, and on a center-fed board only in a dwelling, with the "
                         "source at either end. The section "
                         "for each edition is in interconnection_code_sections. Believed to match; check your book",
    "values": {"source output current multiplier": 1.25, "bus multiplier, sources at the opposite end": 1.2},
})
tables.TABLES.setdefault(SECTIONS, {
    "basis": "rule",
    "believed_to_match": "Section pointers by NEC edition for solar and storage connections, Articles 230, 408, 705, "
                         "706 and 710. 705.12 was renumbered twice: 2017 (B)(2)(3)(a) to (e), 2020 (B)(3)(1) to (6), "
                         "2023 (B)(1) to (6) with feeders and taps at (A). The center-fed dwelling panelboard rule (the "
                         "120 percent rule with the source at either end) is believed to be in all three: 2017 "
                         "(B)(2)(3)(d), which adds not both ends; 2020 (B)(3)(4) and 2023 (B)(4), which drop that. "
                         "The power control system rule, 705.13, is new in 2020 (2023 names it energy management "
                         "systems, a power control system being one kind). Backfed breakers: suitable for backfeed "
                         "and the fastener exemption at 705.12(D) and (E) in 2020, 705.30(D) and (E) in 2023. "
                         "Pointers only, never the code's words. Check your book",
    "values": {
        "2017": {"load side": "705.12(B)(2)(3)", "100 percent": "705.12(B)(2)(3)(a)",
                 "120 percent": "705.12(B)(2)(3)(b)", "sum": "705.12(B)(2)(3)(c)",
                 "center fed": "705.12(B)(2)(3)(d)", "center fed ends": "either end, not both",
                 "feeders and taps": "705.12(B)(2)(1) and (2)",
                 "supply side": "705.12(A)", "output current": "705.60(B)", "source breaker": "690.9(B)",
                 "power control": "none (power control systems first appear in NEC 2020, 705.13)",
                 "ess disconnect": "706.7", "backfed breaker": "705.12(B)(5) and 408.36(D)",
                 "stand-alone output": "710.15",
                 "load-side rules": "705.12(B): feeders (B)(2)(1), taps (B)(2)(2), busbars (B)(2)(3)(a) to (c), "
                                    "the center-fed dwelling rule at (B)(2)(3)(d), engineering supervision at "
                                    "(B)(2)(3)(e)",
                 "supply-side rule": "705.12(A): the source devices no more than the service rating; 230.82(6)",
                 "power control rule": "not in this edition"},
        "2020": {"load side": "705.12(B)(3)", "100 percent": "705.12(B)(3)(1)",
                 "120 percent": "705.12(B)(3)(2)", "sum": "705.12(B)(3)(3)",
                 "center fed": "705.12(B)(3)(4)", "center fed ends": "either end",
                 "feeders and taps": "705.12(B)(1) and (2)",
                 "supply side": "705.11", "output current": "705.28", "source breaker": "705.30",
                 "power control": "705.13", "ess disconnect": "706.15",
                 "backfed breaker": "705.12(D) and (E), 408.36(D)", "stand-alone output": "710.15",
                 "load-side rules": "705.12(B): feeders (B)(1), taps (B)(2), six busbar methods (B)(3)(1) to (6), "
                                    "the 120 percent rule at (B)(3)(2), the center-fed dwelling rule at (B)(3)(4)",
                 "supply-side rule": "705.11: the sources' continuous current no more than the service conductors; "
                                     "230.82(6)",
                 "power control rule": "705.13"},
        "2023": {"load side": "705.12(B)", "100 percent": "705.12(B)(1)",
                 "120 percent": "705.12(B)(2)", "sum": "705.12(B)(3)",
                 "center fed": "705.12(B)(4)", "center fed ends": "either end", "feeders and taps": "705.12(A)",
                 "supply side": "705.11", "output current": "705.28", "source breaker": "705.30",
                 "power control": "705.13", "ess disconnect": "706.15",
                 "backfed breaker": "705.30(D) and (E), 408.36(D)", "stand-alone output": "710.15",
                 "load-side rules": "705.12: feeders and taps (A), six busbar methods (B)(1) to (6), the 120 percent "
                                    "rule at (B)(2), the center-fed dwelling rule at (B)(4)",
                 "supply-side rule": "705.11, as in 2020; 230.82(6)",
                 "power control rule": "705.13"},
    },
})

TABLE_NAMES = (FACTORS, SECTIONS)
_EPS = 1e-9


def factors() -> tuple[float, float]:
    """(1.25, 1.2): the source output current multiplier and the bus multiplier with the sources at the far end."""
    values = tables.TABLES[FACTORS]["values"]
    return (float(values["source output current multiplier"]),
            float(values["bus multiplier, sources at the opposite end"]))


def sections(edition: int) -> dict:
    """Section pointers for the keyed edition a run reads: the 2017 numbering below 2020, else the 2023 numbering."""
    return tables.TABLES[SECTIONS]["values"]["2017" if edition < 2020 else "2023"]


def all_sections() -> tuple[dict, dict, dict]:
    """The 2017, 2020 and 2023 pointers, for a worksheet line that names every edition."""
    values = tables.TABLES[SECTIONS]["values"]
    return values["2017"], values["2020"], values["2023"]


def fits(amps: float, limit: float) -> bool:
    """Equal to the line is a fit: the code's "shall not exceed"."""
    return amps <= limit + _EPS


def allows_120(at_far_end, center_fed, dwelling) -> bool:
    """Whether the 120 percent rule is open. A center-fed board: only in a dwelling, and there with the source at
    either end (not both in 2017) (believed 705.12(B)(2)(3)(d) in 2017, (B)(3)(4) in 2020, (B)(4) in 2023; the
    pointer is in interconnection_code_sections). Any other board: with the source breakers at the far end from the main."""
    if center_fed:
        return bool(dwelling)
    return bool(at_far_end)


def counted(uncontrolled: float, pcs: float | None = None) -> float:
    """What the bus rules count: 125 percent of the uncontrolled output current, plus 125 percent of a power control
    system setting in place of the inverters it holds."""
    k125, _ = factors()
    return k125 * uncontrolled + (k125 * pcs if pcs is not None else 0.0)


def pcs_over_output(pcs: float, output: float) -> bool:
    """A power control setting over the output of the inverters it controls limits nothing; both tools refuse it."""
    return pcs > output + _EPS


@dataclass
class Busbar:
    """main + counted against the bus, and against 1.2 x bus where the 120 percent rule is open."""
    bus: float
    main: float
    counted: float
    allow120: bool
    lim100: float
    lim120: float
    total: float
    fit100: bool
    fit120: bool

    @property
    def fits(self) -> bool:
        return self.fit100 or self.fit120

    @property
    def limit(self) -> float:
        """The line the board is held to: 1.2 x bus where the 120 percent rule is open, else the bus."""
        return self.lim120 if self.allow120 else self.lim100


def busbar(bus: float, main: float, counted_amps: float, allow120: bool) -> Busbar:
    _, k120 = factors()
    total = main + counted_amps
    lim120 = bus * k120
    return Busbar(bus, main, counted_amps, bool(allow120), bus, lim120, total, fits(total, bus),
                  bool(allow120) and fits(total, lim120))


def sum_fits(sum_of_breakers: float, bus: float) -> bool:
    """The sum-of-breakers rule: every breaker but the main, the source breakers included, against the bus."""
    return fits(sum_of_breakers, bus)


@dataclass
class WaysOut:
    """The numbers behind the ways out on one option (120 percent where it is open, else 100 percent)."""
    limit: float
    smaller_main: int | None
    max_source_amps: float
    min_bus: float


def ways_out(bus: float, main: float, counted_amps: float, allow120: bool) -> WaysOut:
    """The largest standard main at or under limit - counted; the most source current (a power control setting) the
    bus takes with this main, (limit - main) / 1.25, which can be negative; and the smallest bus that carries
    main + counted, (main + counted) / 1.2 on the 120 percent option or main + counted on the 100 percent option."""
    k125, k120 = factors()
    limit = bus * k120 if allow120 else bus
    return WaysOut(limit, tables.prev_standard_ocpd(limit - counted_amps), (limit - main) / k125,
                   (main + counted_amps) / (k120 if allow120 else 1.0))
