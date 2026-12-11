"""Edition-specific source review for the bounded commercial service method."""

from . import tables

SOURCES = {
    2017: "https://link.nfpa.org/free-access/publications/70/2017",
    2023: "https://link.nfpa.org/free-access/publications/70/2023",
}
SUPPORTED_EDITIONS = tuple(SOURCES)
# Canonical sizes ordered from smallest to largest copper section.
COPPER_SIZES = ("8", "6", "4", "3", "2", "1", "1/0", "2/0", "3/0", "4/0")
# The data hash and heading order pin the existing backing data. The accepted
# evidence only covers the stated selections, even when an entire table is pinned.
# A table whose printed values differ by edition pins one hash per edition: Table 240.6(A)
# adds 10 A in 2023, below the 60 through 200 A selection this study relies on.
TABLE_DATA = {
    "ampacity_cu": ("4876d64111e8", ["60C", "75C", "90C"]),
    "bundling_adjustment": ("d186afe55de9", ["from", "to", "factor"]),
    "standard_ocpd": ({2017: "5a4664f47a37", 2023: "ad67d8cc74cb"}, None),
    "supply_side_bonding_jumper": ("5edc914cd26a", ["copper phase up to", "aluminum phase up to",
                                                  "copper jumper", "aluminum jumper"]),
}
TABLE_SCOPE = {
    2017: {
        "ampacity_cu": "Table 310.15(B)(16), copper #8 through 4/0, 75°C and 90°C, NFPA viewer p. 153",
        "bundling_adjustment": "Table 310.15(B)(3)(a), 4–6 conductor row for a count of four, NFPA viewer p. 151",
        "standard_ocpd": "Table 240.6(A), fixed-trip ratings from 60 through 200 A, NFPA viewer p. 98",
        "supply_side_bonding_jumper": "Table 250.102(C)(1), copper columns of rows 1–4, NFPA viewer p. 122",
    },
    2023: {
        "ampacity_cu": "Table 310.16, copper #8 through 4/0, 75°C and 90°C, printed 70-187",
        "bundling_adjustment": "Table 310.15(C)(1), 4–6 conductor row for a count of four, printed 70-186",
        "standard_ocpd": "Table 240.6(A), fixed-trip ratings from 60 through 200 A, printed 70-124",
        "supply_side_bonding_jumper": "Table 250.102(C)(1), copper columns of rows 1–4, printed 70-152",
    },
}
RULES = {
    "Service load and rating": (
        "Sourced demands, continuous load, adjusted ampacity and the ordinary service minimum.",
        {2017: ("Article 220, 230.42(A) and (B), 230.79(D)", "Printed 70-87 and 70-90"),
         2023: ("Article 220, 230.42(A) and (B), 230.79(D)", "Printed 70-110 and 70-113")},
    ),
    "Neutral sizing": (
        "Conservative unreduced load and a separate minimum conductor size. No neutral reduction.",
        {2017: ("220.61(A), 230.42(C), 250.24(C)(1)", "Printed 70-73, 70-88 and 70-107"),
         2023: ("220.61(A), 230.42(C), 250.24(D)(1)", "Printed 70-98, 70-110 and 70-140")},
    ),
    "Current-carrying conductor count": (
        "Confirm the design ambient and whether the neutral counts for the actual load and wiring arrangement.",
        {2017: ("310.15(B)(3)(a) and (c), 310.15(B)(5)(a) and (c)", "Article 310"),
         2023: ("310.15(B)(2), 310.15(C)(1), 310.15(E)(1) and (3)", "Printed 70-184 through 70-186")},
    ),
    "Direct service protection": (
        "Direct protection of each ungrounded conductor within its ampacity. Exceptions excluded.",
        {2017: ("230.90(A)", "Printed 70-90 and 70-91"),
         2023: ("230.90(A)", "Printed 70-115")},
    ),
    "Equipment comparison": (
        "Actual-voltage interrupting and SCCR thresholds. Confirm listed 75°C terminations independently.",
        {2017: ("110.9, 110.10, 110.14(C)", "Printed 70-44 and 70-45"),
         2023: ("110.9, 110.10, 110.14(C)", "Printed 70-64 and 70-65")},
    ),
}
SOURCE_COPY_SHA256 = "9273516532adc31474eae7710988422d400e8ff6cdf82df4f38850190bcfd221"


def documented(*fields):
    return all(isinstance(field, str) and field.strip() for field in fields)


def reviewed_rules(result, edition, required):
    """Require an edition-specific source record for every rule in this method."""
    source = SOURCES.get(edition)
    for name in required:
        scope, refs = RULES.get(name, (None, {}))
        sections, locator = refs.get(edition, (None, None))
        if not documented(source, scope, sections, locator):
            result.check(name, False, f"Missing NEC {edition} rule evidence for {name.lower()}.", state="hold")
            continue
        entry = {
            "edition": edition, "sections": sections, "status": "reviewed",
            "source": source, "locator": locator, "scope": scope,
            "checked_on": "2026-11-23",
        }
        if edition == 2023:
            entry["source_copy_sha256"] = SOURCE_COPY_SHA256
            if name == "Neutral sizing":
                entry["errata"] = "https://docinfofiles.nfpa.org/files/AboutTheCodes/70/Errata%2070_23_5.pdf"
        result.edition_rule_evidence[name] = entry
    return len(result.edition_rule_evidence) == len(required)


def reviewed_table(result, edition, key):
    """Mark only the selected, edition-checked values that the method uses."""
    expected, columns = TABLE_DATA.get(key, (None, None))
    if isinstance(expected, dict):
        expected = expected.get(edition)
    source = SOURCES.get(edition)
    scope = TABLE_SCOPE.get(edition, {}).get(key)
    result.use_table(key, edition=edition)
    table = tables.TABLES.get(key, {})
    if not documented(source, expected, scope) or table.get("values") is None:
        if key in tables.TABLES:
            result.edition_table_evidence[key] = {"edition": edition, "status": "unverified"}
        result.check(key, False, f"The reviewed NEC {edition} table is missing.", state="hold")
        return False
    if tables.table_hash(key, edition if edition in tables.EDITIONS else None) != expected \
            or table.get("columns") != columns:
        result.edition_table_evidence[key] = {"edition": edition, "status": "unverified"}
        result.check(scope, False, f"The stored values have changed since the NEC {edition} comparison.", state="hold")
        return False
    checked_on = "2026-11-20" if edition == 2017 else "2026-11-23"
    entry = {"edition": edition, "status": "verified", "source": source, "scope": scope, "hash": expected,
             "checked_on": checked_on,
             "verification": f"Selected entries checked against the printed {edition} NEC on {checked_on}"}
    if edition == 2023:
        entry["source_copy_sha256"] = SOURCE_COPY_SHA256
    result.edition_table_evidence[key] = entry
    return True
