"""Keep the repeated views visible beside the takeoff."""

from ohmni_fieldcraft.calculations.match_line import calculate
from ohmni_fieldcraft.contracts.match_line import MatchLineInput, MatchLineOutput
from ohmni_fieldcraft.documents.electrical import literal


def match_line(request: MatchLineInput) -> MatchLineOutput:
    values = calculate(request)
    lines = [
        "# Did we count the same item on adjoining sheets?",
        "",
        f"{literal(request.item)} · {literal(request.area)} · {literal(request.issue)}",
        f"Claimed quantity: {request.claimed_each} each.",
    ]
    if values.distinct_each is None:
        lines.append("**Count withheld.**")
    else:
        lines.append(
            f"**{values.distinct_each} distinct marks.** {values.repeated_views} repeated views."
        )
    lines.extend(literal(r) for r in values.reasons + values.source_conflicts)
    for mark in request.marks:
        s = mark.source
        ref = literal(f"{s.document}, {s.sheet}, Rev {s.revision}, {s.locator}")
        lines.append(f"- {literal(mark.mark_id)} · {mark.role} · {ref}")
    lines += [
        "",
        "Only the listed marks were checked. Verify missed or misidentified symbols on the plans.",
    ]
    return MatchLineOutput(
        values=values,
        record={
            "input_snapshot": request.model_dump(mode="json"),
            "method_id": "match-line-count.v1",
            "engineering_use_approved": False,
        },
        markdown="\n".join(lines) + "\n",
    )
