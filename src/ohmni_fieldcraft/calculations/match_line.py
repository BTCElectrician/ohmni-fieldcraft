"""Reconcile mutually exclusive symbol ownership before comparing a quantity."""

from ohmni_fieldcraft.contracts.circuit_crosscheck import identity
from ohmni_fieldcraft.contracts.match_line import MatchLineInput, MatchLineValues


def calculate(request: MatchLineInput) -> MatchLineValues:
    owners: dict[str, int] = {}
    sheets: dict[str, tuple[str, str]] = {}
    locators: set[tuple[str, str]] = set()
    seen: set[tuple[str, str]] = set()
    reasons = set()
    for mark in request.marks:
        src = mark.source
        sheet = identity(src.sheet)
        issue = identity(src.document), identity(src.revision)
        if sheets.setdefault(sheet, issue) != issue:
            reasons.add(f"Resolve competing copies of {sheet}.")
        loc = sheet, identity(src.locator)
        key = identity(mark.mark_id)
        if loc in locators or (sheet, key) in seen:
            reasons.add(f"Resolve repeated mark or location on {sheet} for {key}.")
        seen.add((sheet, key))
        locators.add(loc)
        if mark.role == "uncertain":
            reasons.add(f"Resolve ownership of {key}.")
        owners[key] = owners.get(key, 0) + int(mark.role == "owner")
    if len(sheets) < 2:
        reasons.add("Supply both sides of the match line.")
    for key, n in owners.items():
        if n != 1:
            reasons.add(f"Identify exactly one owning view for {key}.")
    if reasons:
        return MatchLineValues(disposition="withheld", reasons=sorted(reasons), source_conflicts=[])

    count = len(owners)
    conflict = count != request.claimed_each
    return MatchLineValues(
        disposition="different" if conflict else "matches",
        distinct_each=count,
        repeated_views=len(request.marks) - count,
        reasons=[],
        source_conflicts=[f"Counted {count} distinct marks against {request.claimed_each} claimed."]
        if conflict
        else [],
    )
