"""Pair equipment by tag and check the complete occupied position set on each panel."""

from collections import defaultdict

from ohmni_fieldcraft.contracts.circuit_crosscheck import (
    Assignment,
    CircuitCrosscheckInput,
    CircuitList,
    CircuitPair,
    CircuitValues,
    identity,
)


def _basis(request: CircuitCrosscheckInput) -> list[str]:
    reasons = [
        f"Confirm the same {name} on both lists."
        for name, field in (("work scope", "scope"), ("area", "area_id"), ("issue", "issue_id"))
        if getattr(request.plan, field) != getattr(request.schedule, field)
    ]
    issues = {}
    citations = set()
    for row in request.plan.entries + request.schedule.entries:
        source = row.source
        sheet = identity(source.sheet)
        version = (identity(source.document), identity(source.revision))
        if issues.setdefault(sheet, version) != version:
            reasons.append(f"Resolve competing versions of {source.sheet}.")
        key = (sheet, identity(source.locator))
        if key in citations:
            reasons.append(f"Give each reading its own locator on {source.sheet}.")
        citations.add(key)
    return list(dict.fromkeys(reasons))


def _collisions(side: str, readings: CircuitList, conflicts: list[str]) -> set[str]:
    occupied = defaultdict(list)
    for row in readings.entries:
        for position in row.positions:
            occupied[identity(row.panel_id), position].append(row)
    ambiguous = set()
    for (_, position), rows in occupied.items():
        if len(rows) > 1:
            tags = [row.tag for row in rows]
            ambiguous.update(tags)
            conflicts.append(
                f"{side} assigns {rows[0].panel_id} position {position} to {', '.join(tags)}"
            )
    return ambiguous


def _address(row: Assignment) -> tuple[str, frozenset[int]]:
    return row.panel_id, frozenset(row.positions)


def _label(row: Assignment) -> str:
    return f"{row.panel_id} positions {', '.join(map(str, row.positions))}"


def calculate(request: CircuitCrosscheckInput) -> CircuitValues:
    if reasons := _basis(request):
        return CircuitValues(disposition="withheld", pairs=[], reasons=reasons, source_conflicts=[])

    conflicts = []
    ambiguous = _collisions("Plan", request.plan, conflicts)
    ambiguous.update(_collisions("Schedule", request.schedule, conflicts))
    plan = {row.tag: row for row in request.plan.entries}
    schedule = {row.tag: row for row in request.schedule.entries}
    at_plan = {_address(row): tag for tag, row in plan.items() if tag not in ambiguous}
    pairs = []
    for tag in plan | schedule:
        left, right = plan.get(tag), schedule.get(tag)
        partner = None
        if left is None or right is None:
            status = "plan_only" if left else "schedule_only"
            side = "plan" if left else "schedule"
            conflicts.append(f"{tag} appears only in the supplied {side} list")
        elif _address(left) == _address(right):
            status = "collision" if tag in ambiguous else "matches"
        else:
            status = "collision" if tag in ambiguous else "different"
            other = at_plan.get(_address(right))
            if (
                status == "different"
                and other in schedule
                and _address(schedule[other]) == _address(left)
            ):
                status = "swapped"
                partner = other
            note = f" (swapped with {partner})" if partner else ""
            conflicts.append(f"{tag} plan {_label(left)}, schedule {_label(right)}{note}")
        pairs.append(CircuitPair(tag=tag, status=status, swapped_with=partner))

    return CircuitValues(
        disposition="different" if conflicts else "matches",
        pairs=pairs,
        reasons=[],
        source_conflicts=conflicts,
    )
