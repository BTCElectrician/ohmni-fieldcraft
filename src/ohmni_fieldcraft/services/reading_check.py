"""Compare transcribed numbers and their context. Never open the cited files."""

import re

from ohmni_fieldcraft.contracts.reading_check import (
    Reading,
    ReadingCheckInput,
    ReadingCheckOutput,
    ReadingFinding,
    ReadingPair,
    ReadingTarget,
    ReadingValues,
)
from ohmni_fieldcraft.documents.reading_check import render

_UNRESOLVED = {
    "?", "-", "unknown", "tbd", "n/a", "unconfirmed", "missing", "unreadable", "conflicting",
    "unresolved", "not supplied", "not shown",
}


def _quoted(reading: Reading) -> bool:
    """Require one whole, literal number-unit pair. No scale, conversion or guess."""
    boundary = r"(?:^|[\s(=:])"
    pattern = (
        boundary + r"([0-9]+(?:\.[0-9]+)?)\s*"
        + re.escape(reading.unit)
        + r"(?=$|[\s,;:)]|\.(?:\s|$))(?!\s*/)"
    )
    matches = list(re.finditer(pattern, reading.phrase))
    if len(matches) != 1 or matches[0].group(1) != reading.value:
        return False
    # A separated sign, range or fraction still changes the meaning of the number.
    prefix = reading.phrase[:matches[0].start(1)].rstrip()
    if prefix.endswith(("+", "-", "−", "–", "±", "/", "⁄")):
        return False
    # A space can group thousands. Keep "1 600 VA" open for a claim of 600 VA.
    digits = reading.value.partition(".")[0]
    return not (len(digits) == 3 and re.search(boundary + r"\d+$", prefix))


def _compare(pair: ReadingPair) -> ReadingFinding:
    reasons = []
    for label, reading in (("First", pair.first), ("Second", pair.second)):
        if reading is None:
            reasons.append("Read the same item again on the original sheet.")
            continue
        unresolved = [
            field for field, text in reading.model_dump().items()
            if isinstance(text, str) and text.strip().casefold() in _UNRESOLVED
        ]
        if unresolved:
            reasons.append(f"{label} reading needs confirmation of {', '.join(unresolved)}.")
        if not _quoted(reading):
            reasons.append(
                f"{label} reading needs one clear occurrence of the exact value and unit "
                "together in the quoted phrase."
            )

    if pair.second:
        differences = [
            field for field in Reading.model_fields
            if getattr(pair.first, field) != getattr(pair.second, field)
        ]
        if differences:
            reasons.append(f"These fields differ on the two readings — {', '.join(differences)}.")

    if pair.target is None:
        reasons.append("Name the requested object, quantity and unit separately from the readings.")
    else:
        for label, reading in (("First", pair.first), ("Second", pair.second)):
            if reading is None:
                continue
            wrong_target = [
                field for field in ReadingTarget.model_fields
                if getattr(reading, field) != getattr(pair.target, field)
            ]
            if wrong_target:
                reasons.append(f"{label} reading differs from the requested {', '.join(wrong_target)}.")

    return ReadingFinding(
        question=pair.question,
        status="HOLD" if reasons else "AGREE",
        disposition="withheld" if reasons else "compared",
        reasons=reasons,
    )


def reading_check(request: ReadingCheckInput) -> ReadingCheckOutput:
    findings = [_compare(pair) for pair in request.checks]
    values = ReadingValues(
        status="HOLD" if any(row.status == "HOLD" for row in findings) else "AGREE",
        checks=findings,
    )
    limitations = [
        "Fieldcraft compared the supplied readings only. It did not inspect the original sheets.",
        "Two wrong readings can agree. Verify the source and current revision before using a value.",
        "This comparison gives no approval to order or install.",
    ]
    record = {
        "method_id": "reading-check.v1",
        "input_snapshot": request.model_dump(mode="json", exclude_unset=True),
        "source_verified": False,
        "engineering_use_approved": False,
        "limitations": limitations,
    }
    return ReadingCheckOutput(
        values=values, record=record, markdown=render(request, values, limitations)
    )
