"""Single shared CSV formula-injection guard for punchlist.py and panel_schedule.py.

Deliberately not `renderers.register_content.literal_cell`: that helper's
`display()` step turns an empty value into the literal text "Unknown", which
would corrupt the blank/unassigned states these two modules exist to
preserve exactly (an empty owner, an empty panel-circuit description on a
`blank`/`space` row, and so on). The escaping predicate below matches
`literal_cell`'s (leading-whitespace-tolerant) check so the two stay
behaviorally consistent; only the "coerce blank to a display string" step is
intentionally not reused.
"""

_FORMULA_TRIGGER = ("=", "+", "-", "@", "\t", "\r")


def escape_formula_cell(value: str) -> str:
    """Neutralize a spreadsheet formula-injection payload; a leading trigger character gets a text-marking prefix."""
    return f"'{value}" if value and value.lstrip().startswith(_FORMULA_TRIGGER) else value
