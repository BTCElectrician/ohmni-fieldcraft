"""A private, no-account worksheet for supplied counts and optional rates."""

from ohmni_fieldcraft.calculations.count_gap import calculate
from ohmni_fieldcraft.contracts.count_gap import CountGapInput, CountGapOutput
from ohmni_fieldcraft.documents.electrical import literal


def count_gap(request: CountGapInput) -> CountGapOutput:
    values = calculate(request)
    lines = ["# Did the count carry over?", ""]
    for name, line in (("Takeoff", request.takeoff), ("Estimate", request.estimate)):
        lines.append(
            f"- {name} · **{line.count} each** · {literal(line.item)} · {literal(line.area)} · "
            f"{literal(line.issue)} · {literal(line.source)}"
        )
    lines += ["", *values.reasons]
    if values.difference_each is not None:
        lines += [f"**Takeoff minus estimate: {values.difference_each:+d} each.**", ""]
        if values.material_difference_usd is not None:
            lines.append(f"- Material at {request.material_usd_per_each} USD each: "
                         f"{values.material_difference_usd} USD.")
        if values.labor_difference_hours is not None:
            lines.append(f"- Labor at {request.hours_per_each} hours each: "
                         f"{values.labor_difference_hours} hours.")
        if values.difference_each:
            lines += ["", "Did the quantity move to another line or change scope?"]
    lines += ["", ("One supplied pair only. No saved estimate was opened or edited. "
              "A difference does not establish an omission, bid price or savings.")]
    return CountGapOutput(
        values=values,
        record={"input_snapshot": request.model_dump(mode="json", exclude_unset=True),
                "method_id": "count-gap.v1", "saved_estimate_checked": False},
        markdown="\n".join(lines) + "\n",
    )
