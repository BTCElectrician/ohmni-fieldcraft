"""Keep both transcriptions beside the question and the reason for any hold."""

from ohmni_fieldcraft.contracts.reading_check import Reading, ReadingCheckInput, ReadingValues
from ohmni_fieldcraft.documents.electrical import literal


def _entry(label: str, reading: Reading) -> list[str]:
    return [
        (f"- **{label}** · {literal(reading.object)} · {literal(reading.quantity)} · "
         f"**{literal(reading.value)} {literal(reading.unit)}**"),
        (f"  - {literal(reading.file)} · p. {reading.page} · {literal(reading.sheet)} · "
         f"Rev {literal(reading.revision)} · {literal(reading.location)}"),
        f"  - “{literal(reading.phrase)}”",
    ]


def render(request: ReadingCheckInput, values: ReadingValues, limitations: list[str]) -> str:
    lines = [f"# Do the readings agree? · {values.status}", "", *limitations, ""]
    for pair, finding in zip(request.checks, values.checks, strict=True):
        lines.extend([f"## {literal(pair.question)} · {finding.status}", ""])
        if target := pair.target:
            lines.append(
                f"- **Requested** · {literal(target.object)} · {literal(target.quantity)} · "
                f"{literal(target.unit)}"
            )
        lines.extend(_entry("First", pair.first))
        if pair.second:
            lines.extend(_entry("Second", pair.second))
        for reason in finding.reasons:
            lines.append(f"- **Recheck** · {literal(reason)}")
        lines.append("")
    return "\n".join(lines)
